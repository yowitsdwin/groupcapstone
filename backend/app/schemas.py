"""
Pydantic schemas for API request/response validation.
"""

from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime


# ── User Schemas ─────────────────────────────────────────────────

class UserRegisterRequest(BaseModel):
    username: str = Field(
        ..., min_length=3, max_length=50,
        pattern=r"^[a-zA-Z0-9_]+$",
        description="Alphanumeric username (3-50 chars)",
    )
    display_name: str = Field(
        ..., min_length=1, max_length=100,
        description="Public display name",
    )
    social_link: str = Field(
        ..., min_length=1,
        description="Social media or contact link",
    )


class UserResponse(BaseModel):
    id: UUID
    username: str
    display_name: str
    social_link: str
    lobby_id: UUID | None
    is_locked_in: bool
    created_at: datetime


class UserMeResponse(UserResponse):
    email: str


# ── Lobby Schemas ────────────────────────────────────────────────

class LobbyCreateRequest(BaseModel):
    sdg_track: int = Field(..., ge=1, le=17)


class LobbyJoinRequest(BaseModel):
    lobby_id: UUID


class LobbyTrackUpdateRequest(BaseModel):
    sdg_track: int = Field(..., ge=1, le=17)


class LobbyKickRequest(BaseModel):
    user_id: UUID


class LobbyMemberResponse(BaseModel):
    id: UUID
    username: str
    display_name: str
    social_link: str
    is_locked_in: bool


class LobbyListItem(BaseModel):
    lobby_id: UUID
    host_name: str
    sdg_track: int
    current_member_count: int
    slots_remaining: int
    created_at: datetime


class LobbyDetailResponse(BaseModel):
    lobby_id: UUID
    host_id: UUID
    sdg_track: int
    status: str
    members: list[LobbyMemberResponse]
    created_at: datetime


# ── Generic Schemas ──────────────────────────────────────────────

class StatusResponse(BaseModel):
    status: str
    lobby_id: UUID | None = None


class ErrorResponse(BaseModel):
    detail: str
