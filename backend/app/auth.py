"""
JWT authentication via AWS Cognito.

In production, API Gateway validates the JWT before it reaches FastAPI.
This module provides a secondary validation layer for:
  - Local development (where there is no API Gateway)
  - Defense-in-depth in production

The dependency `get_current_user_sub` extracts the Cognito `sub` claim
from the Authorization header.
"""

import httpx
from jose import jwt, JWTError, jwk
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from functools import lru_cache
from app.config import get_settings, Settings

security = HTTPBearer()

# Cached JWKS keys (fetched once per process lifetime)
_jwks_cache: dict | None = None


async def _fetch_jwks(settings: Settings) -> dict:
    """Fetch the JSON Web Key Set from Cognito."""
    global _jwks_cache
    if _jwks_cache is not None:
        return _jwks_cache

    async with httpx.AsyncClient() as client:
        response = await client.get(settings.cognito_jwks_url)
        response.raise_for_status()
        _jwks_cache = response.json()
        return _jwks_cache


def _get_signing_key(token: str, jwks: dict) -> dict:
    """Match the token's kid to a key in the JWKS."""
    unverified_header = jwt.get_unverified_header(token)
    kid = unverified_header.get("kid")

    for key in jwks.get("keys", []):
        if key["kid"] == kid:
            return key

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="INVALID_TOKEN_KEY",
    )


async def get_current_user_sub(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    settings: Settings = Depends(get_settings),
) -> str:
    """
    Validate the JWT and return the Cognito `sub` claim.

    In development mode with an empty user_pool_id, this skips
    real JWT validation and uses a dev-mode bypass.
    """
    token = credentials.credentials

    # ── Dev-mode bypass ──────────────────────────────────────────
    # When cognito_user_pool_id is not configured, allow a raw sub
    # value as the bearer token for local testing.
    if settings.environment == "development" and not settings.cognito_user_pool_id:
        return token  # Treat the token itself as the sub

    # ── Production JWT validation ────────────────────────────────
    try:
        jwks = await _fetch_jwks(settings)
        signing_key = _get_signing_key(token, jwks)
        public_key = jwk.construct(signing_key)

        payload = jwt.decode(
            token,
            public_key,
            algorithms=["RS256"],
            audience=settings.cognito_app_client_id,
            issuer=settings.cognito_issuer,
        )

        sub: str | None = payload.get("sub")
        if sub is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="MISSING_SUB_CLAIM",
            )
        return sub

    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="INVALID_OR_EXPIRED_TOKEN",
        ) from e
