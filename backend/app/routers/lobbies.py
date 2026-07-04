"""
Lobby management endpoints.

Implements Flows B (Atomic Join) and C (Lock-In / Finalize),
plus Track Change Cooldown, Leave / Kick, and Lobby Listing
with the Lazy Eviction strategy.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from uuid import UUID
from datetime import datetime, timezone

from app.auth import get_current_user_sub
from app.routers.users import get_current_user
from app.database import get_pool
from app.config import get_settings
from app.schemas import (
    LobbyCreateRequest,
    LobbyJoinRequest,
    LobbyTrackUpdateRequest,
    LobbyKickRequest,
    LobbyListItem,
    LobbyDetailResponse,
    LobbyMemberResponse,
    StatusResponse,
    ErrorResponse,
)

router = APIRouter(prefix="/api/v1/lobbies", tags=["lobbies"])
settings = get_settings()


# ═══════════════════════════════════════════════════════════════════
#  GET /api/v1/lobbies — List active public lobbies
# ═══════════════════════════════════════════════════════════════════

@router.get(
    "",
    response_model=list[LobbyListItem],
)
async def list_lobbies(
    sdg_track: int | None = Query(None, ge=1, le=17),
    lobby_id: UUID | None = Query(None),
    _user: dict = Depends(get_current_user),
):
    """
    Retrieve active public lobbies.

    Applies the Lazy Eviction strategy: lobbies whose host has been
    inactive for over 48 hours are excluded from results.

    Lobbies with 5 members are hidden from public search.
    """
    pool = get_pool()

    query = """
        SELECT
            l.id        AS lobby_id,
            u.display_name AS host_name,
            l.sdg_track,
            (SELECT COUNT(*) FROM users m WHERE m.lobby_id = l.id)
                AS current_member_count,
            $1 - (SELECT COUNT(*) FROM users m WHERE m.lobby_id = l.id)
                AS slots_remaining,
            l.created_at
        FROM lobbies l
        JOIN users u ON l.host_id = u.id
        WHERE
            l.status = 'active'
            AND u.last_login >= NOW() - INTERVAL '1 hour' * $2
            AND (SELECT COUNT(*) FROM users m WHERE m.lobby_id = l.id) < $1
    """
    params: list = [settings.max_lobby_members, settings.inactive_host_threshold_hours]
    idx = 3  # next parameter index

    if sdg_track is not None:
        query += f" AND l.sdg_track = ${idx}"
        params.append(sdg_track)
        idx += 1

    if lobby_id is not None:
        query += f" AND l.id = ${idx}"
        params.append(lobby_id)
        idx += 1

    query += " ORDER BY l.created_at DESC"

    rows = await pool.fetch(query, *params)
    return [LobbyListItem(**dict(r)) for r in rows]


# ═══════════════════════════════════════════════════════════════════
#  POST /api/v1/lobbies — Create a new lobby
# ═══════════════════════════════════════════════════════════════════

@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=StatusResponse,
    responses={
        409: {"model": ErrorResponse},
    },
)
async def create_lobby(
    body: LobbyCreateRequest,
    user: dict = Depends(get_current_user),
):
    """
    Create a new lobby. The authenticated user becomes the host
    and is automatically added to the lobby.

    A user cannot create a lobby if they are already in one.
    """
    pool = get_pool()

    if user["lobby_id"] is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="USER_ALREADY_IN_A_LOBBY",
        )

    async with pool.acquire() as conn:
        async with conn.transaction():
            lobby = await conn.fetchrow(
                """
                INSERT INTO lobbies (host_id, sdg_track)
                VALUES ($1, $2)
                RETURNING id
                """,
                user["id"],
                body.sdg_track,
            )

            await conn.execute(
                """
                UPDATE users
                SET lobby_id = $1, is_locked_in = FALSE
                WHERE id = $2
                """,
                lobby["id"],
                user["id"],
            )

    return StatusResponse(status="created", lobby_id=lobby["id"])


# ═══════════════════════════════════════════════════════════════════
#  POST /api/v1/lobbies/join — Atomic Lobby Join (Flow B)
# ═══════════════════════════════════════════════════════════════════

@router.post(
    "/join",
    response_model=StatusResponse,
    responses={
        400: {"model": ErrorResponse},
        409: {"model": ErrorResponse},
    },
)
async def join_lobby(
    body: LobbyJoinRequest,
    user: dict = Depends(get_current_user),
):
    """
    Join an existing lobby.

    This is executed entirely inside one database transaction
    with row-level locking (FOR UPDATE) to prevent race conditions.
    """
    pool = get_pool()

    if user["lobby_id"] is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="USER_ALREADY_IN_A_LOBBY",
        )

    async with pool.acquire() as conn:
        async with conn.transaction():
            # Lock the lobby row
            lobby = await conn.fetchrow(
                """
                SELECT status
                FROM lobbies
                WHERE id = $1
                FOR UPDATE
                """,
                body.lobby_id,
            )

            if lobby is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="LOBBY_FULL_OR_INACTIVE",
                )

            if lobby["status"] != "active":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="LOBBY_FULL_OR_INACTIVE",
                )

            # Count current members
            count = await conn.fetchval(
                "SELECT COUNT(*) FROM users WHERE lobby_id = $1",
                body.lobby_id,
            )

            if count >= settings.max_lobby_members:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="LOBBY_FULL_OR_INACTIVE",
                )

            # Add user to lobby
            await conn.execute(
                """
                UPDATE users
                SET lobby_id = $1, is_locked_in = FALSE
                WHERE id = $2
                """,
                body.lobby_id,
                user["id"],
            )

    return StatusResponse(status="joined", lobby_id=body.lobby_id)


# ═══════════════════════════════════════════════════════════════════
#  GET /api/v1/lobbies/my — Get the user's current lobby detail
# ═══════════════════════════════════════════════════════════════════

@router.get(
    "/my",
    response_model=LobbyDetailResponse,
    responses={
        404: {"model": ErrorResponse},
    },
)
async def get_my_lobby(user: dict = Depends(get_current_user)):
    """Return the full detail of the lobby the user is currently in."""
    pool = get_pool()

    if user["lobby_id"] is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="NOT_IN_A_LOBBY",
        )

    lobby = await pool.fetchrow(
        "SELECT * FROM lobbies WHERE id = $1", user["lobby_id"]
    )
    if lobby is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="LOBBY_NOT_FOUND",
        )

    members = await pool.fetch(
        """
        SELECT id, username, display_name, social_link, is_locked_in
        FROM users WHERE lobby_id = $1
        """,
        user["lobby_id"],
    )

    return LobbyDetailResponse(
        lobby_id=lobby["id"],
        host_id=lobby["host_id"],
        sdg_track=lobby["sdg_track"],
        status=lobby["status"],
        members=[LobbyMemberResponse(**dict(m)) for m in members],
        created_at=lobby["created_at"],
    )


# ═══════════════════════════════════════════════════════════════════
#  PATCH /api/v1/lobbies/track — Track Change (with cooldown)
# ═══════════════════════════════════════════════════════════════════

@router.patch(
    "/track",
    response_model=StatusResponse,
    responses={
        403: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
    },
)
async def update_lobby_track(
    body: LobbyTrackUpdateRequest,
    user: dict = Depends(get_current_user),
):
    """
    Update the SDG track for the user's lobby.

    Only the host can change the track.
    A 3-minute cooldown is enforced between track changes.
    """
    pool = get_pool()

    if user["lobby_id"] is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="NOT_IN_A_LOBBY",
        )

    lobby = await pool.fetchrow(
        "SELECT * FROM lobbies WHERE id = $1", user["lobby_id"]
    )

    if lobby is None or lobby["host_id"] != user["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="ONLY_HOST_CAN_CHANGE_TRACK",
        )

    # Enforce cooldown
    now = datetime.now(timezone.utc)
    elapsed = (now - lobby["track_updated_at"]).total_seconds()
    remaining = settings.track_change_cooldown_seconds - elapsed

    if remaining > 0:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"TRACK_COOLDOWN_ACTIVE",
            headers={"Retry-After": str(int(remaining))},
        )

    await pool.execute(
        """
        UPDATE lobbies
        SET sdg_track = $1, track_updated_at = CURRENT_TIMESTAMP
        WHERE id = $2
        """,
        body.sdg_track,
        user["lobby_id"],
    )

    return StatusResponse(status="track_updated", lobby_id=user["lobby_id"])


# ═══════════════════════════════════════════════════════════════════
#  POST /api/v1/lobbies/lock-in — Member lock-in toggle
# ═══════════════════════════════════════════════════════════════════

@router.post(
    "/lock-in",
    response_model=StatusResponse,
)
async def toggle_lock_in(user: dict = Depends(get_current_user)):
    """
    Toggle the lock-in state for the current user.

    Lock-in is only allowed when the lobby has exactly 5 members.
    """
    pool = get_pool()

    if user["lobby_id"] is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="NOT_IN_A_LOBBY",
        )

    lobby = await pool.fetchrow(
        "SELECT * FROM lobbies WHERE id = $1", user["lobby_id"]
    )

    if lobby is None or lobby["status"] != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="LOBBY_NOT_ACTIVE",
        )

    member_count = await pool.fetchval(
        "SELECT COUNT(*) FROM users WHERE lobby_id = $1",
        user["lobby_id"],
    )

    if member_count < settings.max_lobby_members:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="LOBBY_NOT_FULL",
        )

    new_state = not user["is_locked_in"]
    await pool.execute(
        "UPDATE users SET is_locked_in = $1 WHERE id = $2",
        new_state,
        user["id"],
    )

    return StatusResponse(
        status="locked_in" if new_state else "unlocked",
        lobby_id=user["lobby_id"],
    )


# ═══════════════════════════════════════════════════════════════════
#  POST /api/v1/lobbies/finalize — Host finalizes team (Flow C)
# ═══════════════════════════════════════════════════════════════════

@router.post(
    "/finalize",
    response_model=StatusResponse,
    responses={
        400: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
    },
)
async def finalize_lobby(user: dict = Depends(get_current_user)):
    """
    Finalize the lobby, locking the team permanently.

    Requirements:
    - Only the host can finalize.
    - Lobby must have exactly 5 members.
    - All 5 members must be locked in.
    """
    pool = get_pool()

    if user["lobby_id"] is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="NOT_IN_A_LOBBY",
        )

    lobby = await pool.fetchrow(
        "SELECT * FROM lobbies WHERE id = $1", user["lobby_id"]
    )

    if lobby is None or lobby["host_id"] != user["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="ONLY_HOST_CAN_FINALIZE",
        )

    if lobby["status"] != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="LOBBY_NOT_ACTIVE",
        )

    members = await pool.fetch(
        "SELECT id, is_locked_in FROM users WHERE lobby_id = $1",
        user["lobby_id"],
    )

    if len(members) != settings.max_lobby_members:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="LOBBY_NOT_FULL",
        )

    all_locked = all(m["is_locked_in"] for m in members)
    if not all_locked:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="NOT_ALL_MEMBERS_LOCKED_IN",
        )

    await pool.execute(
        "UPDATE lobbies SET status = 'completed' WHERE id = $1",
        user["lobby_id"],
    )

    return StatusResponse(status="completed", lobby_id=user["lobby_id"])


# ═══════════════════════════════════════════════════════════════════
#  POST /api/v1/lobbies/leave — Leave current lobby
# ═══════════════════════════════════════════════════════════════════

@router.post(
    "/leave",
    response_model=StatusResponse,
)
async def leave_lobby(user: dict = Depends(get_current_user)):
    """
    Leave the current lobby.

    If the host leaves, the lobby is dissolved entirely.
    If a non-host member leaves and the count drops below 5,
    the lobby becomes active and publicly searchable again.
    """
    pool = get_pool()

    if user["lobby_id"] is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="NOT_IN_A_LOBBY",
        )

    lobby_id = user["lobby_id"]

    lobby = await pool.fetchrow(
        "SELECT * FROM lobbies WHERE id = $1", lobby_id
    )

    async with pool.acquire() as conn:
        async with conn.transaction():
            if lobby is not None and lobby["host_id"] == user["id"]:
                # Host leaves → dissolve the lobby
                await conn.execute(
                    """
                    UPDATE users
                    SET lobby_id = NULL, is_locked_in = FALSE
                    WHERE lobby_id = $1
                    """,
                    lobby_id,
                )
                await conn.execute(
                    "DELETE FROM lobbies WHERE id = $1", lobby_id
                )
            else:
                # Member leaves
                await conn.execute(
                    """
                    UPDATE users
                    SET lobby_id = NULL, is_locked_in = FALSE
                    WHERE id = $1
                    """,
                    user["id"],
                )

                # Reset lock-in for remaining members and revert status
                remaining = await conn.fetchval(
                    "SELECT COUNT(*) FROM users WHERE lobby_id = $1",
                    lobby_id,
                )
                if remaining < settings.max_lobby_members:
                    await conn.execute(
                        """
                        UPDATE users
                        SET is_locked_in = FALSE
                        WHERE lobby_id = $1
                        """,
                        lobby_id,
                    )
                    await conn.execute(
                        """
                        UPDATE lobbies
                        SET status = 'active'
                        WHERE id = $1 AND status = 'locked'
                        """,
                        lobby_id,
                    )

    return StatusResponse(status="left")


# ═══════════════════════════════════════════════════════════════════
#  POST /api/v1/lobbies/kick — Host kicks a member
# ═══════════════════════════════════════════════════════════════════

@router.post(
    "/kick",
    response_model=StatusResponse,
    responses={
        403: {"model": ErrorResponse},
    },
)
async def kick_member(
    body: LobbyKickRequest,
    user: dict = Depends(get_current_user),
):
    """
    Kick a member from the lobby. Only the host can kick.

    Resets the kicked user's lobby_id and is_locked_in.
    If membership drops below 5, lobby reverts to active.
    """
    pool = get_pool()

    if user["lobby_id"] is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="NOT_IN_A_LOBBY",
        )

    lobby = await pool.fetchrow(
        "SELECT * FROM lobbies WHERE id = $1", user["lobby_id"]
    )

    if lobby is None or lobby["host_id"] != user["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="ONLY_HOST_CAN_KICK",
        )

    # Verify the target is in the same lobby and is not the host
    target = await pool.fetchrow(
        "SELECT id, lobby_id FROM users WHERE id = $1", body.user_id
    )

    if target is None or target["lobby_id"] != user["lobby_id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="USER_NOT_IN_THIS_LOBBY",
        )

    if target["id"] == user["id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CANNOT_KICK_SELF",
        )

    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute(
                """
                UPDATE users
                SET lobby_id = NULL, is_locked_in = FALSE
                WHERE id = $1
                """,
                body.user_id,
            )

            remaining = await conn.fetchval(
                "SELECT COUNT(*) FROM users WHERE lobby_id = $1",
                user["lobby_id"],
            )
            if remaining < settings.max_lobby_members:
                await conn.execute(
                    """
                    UPDATE users
                    SET is_locked_in = FALSE
                    WHERE lobby_id = $1
                    """,
                    user["lobby_id"],
                )
                await conn.execute(
                    """
                    UPDATE lobbies
                    SET status = 'active'
                    WHERE id = $1 AND status = 'locked'
                    """,
                    user["lobby_id"],
                )

    return StatusResponse(status="kicked", lobby_id=user["lobby_id"])
