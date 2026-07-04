"""
User registration and profile endpoints.

Flow A from the spec:
  - JWT is validated (by API Gateway in prod, by auth.py locally).
  - If no DB user exists for the JWT sub → 403 registration_required.
  - POST /register creates the user profile.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from app.auth import get_current_user_sub
from app.database import get_pool
from app.schemas import (
    UserRegisterRequest,
    UserMeResponse,
    ErrorResponse,
)

router = APIRouter(prefix="/api/v1/users", tags=["users"])


# ── Dependency: resolve cognito_sub → DB user ───────────────────

async def get_current_user(sub: str = Depends(get_current_user_sub)) -> dict:
    """
    Fetch the DB user for the given Cognito sub.

    Returns the full user row as a dict.
    Raises 403 if the user has not completed registration yet.
    """
    pool = get_pool()
    row = await pool.fetchrow(
        "SELECT * FROM users WHERE cognito_sub = $1", sub
    )
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="registration_required",
        )
    return dict(row)


# ── POST /register ──────────────────────────────────────────────

@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=UserMeResponse,
    responses={
        409: {"model": ErrorResponse, "description": "Username or email taken"},
    },
)
async def register_user(
    body: UserRegisterRequest,
    sub: str = Depends(get_current_user_sub),
):
    """
    Complete profile registration for a newly authenticated user.

    The Cognito sub and email are pulled from the JWT / auth layer.
    The user supplies username, display_name, and social_link.
    """
    pool = get_pool()

    # Check if already registered
    existing = await pool.fetchrow(
        "SELECT id FROM users WHERE cognito_sub = $1", sub
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="USER_ALREADY_REGISTERED",
        )

    # In production the email comes from the Cognito JWT claims.
    # For dev-mode bypass, we construct a placeholder email.
    email = f"{sub}@dev.local"

    try:
        row = await pool.fetchrow(
            """
            INSERT INTO users (cognito_sub, email, username, display_name, social_link)
            VALUES ($1, $2, $3, $4, $5)
            RETURNING *
            """,
            sub,
            email,
            body.username,
            body.display_name,
            body.social_link,
        )
    except Exception as e:
        error_msg = str(e)
        if "users_username_key" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="USERNAME_TAKEN",
            )
        if "users_email_key" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="EMAIL_TAKEN",
            )
        raise

    return UserMeResponse(**dict(row))


# ── GET /me ─────────────────────────────────────────────────────

@router.get(
    "/me",
    response_model=UserMeResponse,
    responses={
        403: {"model": ErrorResponse, "description": "Registration required"},
    },
)
async def get_me(user: dict = Depends(get_current_user)):
    """Return the authenticated user's profile."""

    # Touch last_login timestamp
    pool = get_pool()
    await pool.execute(
        "UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = $1",
        user["id"],
    )

    return UserMeResponse(**user)
