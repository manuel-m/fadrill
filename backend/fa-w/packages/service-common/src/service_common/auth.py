from __future__ import annotations

import logging
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2AuthorizationCodeBearer
from pydantic import BaseModel

from .config import Settings, get_settings
from .context import session_id_var, user_id_var, username_var

logger = logging.getLogger(__name__)

_jwks_client: jwt.PyJWKClient | None = None


def _get_jwks_client(settings: Settings) -> jwt.PyJWKClient:
    global _jwks_client
    if _jwks_client is None:
        _jwks_client = jwt.PyJWKClient(settings.keycloak_jwks_url, cache_keys=True)
    return _jwks_client


def clear_jwks_client() -> None:
    global _jwks_client
    _jwks_client = None


class TokenPayload(BaseModel):
    sub: str
    preferred_username: str | None = None
    email: str | None = None
    realm_roles: list[str] = []


def _build_oauth2_scheme() -> OAuth2AuthorizationCodeBearer:
    settings = get_settings()
    return OAuth2AuthorizationCodeBearer(
        authorizationUrl=settings.keycloak_authorization_url,
        tokenUrl=settings.keycloak_token_url,
        auto_error=True,
    )


def _decode_token(token: str, settings: Settings) -> dict:
    client = _get_jwks_client(settings)
    try:
        signing_key = client.get_signing_key_from_jwt(token)
    except (jwt.exceptions.PyJWKClientError, jwt.exceptions.DecodeError) as e:
        logger.warning("Failed to fetch signing key: %s", e)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            issuer=settings.keycloak_issuer,
            audience=settings.keycloak_client_id,
            options={"verify_aud": True},
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError as e:
        logger.warning("Invalid token: %s", e)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return payload


def _extract_realm_roles(payload: dict) -> list[str]:
    realm_access = payload.get("realm_access", {})
    return realm_access.get("roles", [])


def get_current_user(
    token: Annotated[str, Depends(_build_oauth2_scheme())],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TokenPayload:
    payload = _decode_token(token, settings)
    logger.debug("JWT payload keys: %s", list(payload.keys()))
    sub = payload.get("sub")
    if not sub:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing 'sub' claim",
            headers={"WWW-Authenticate": "Bearer"},
        )
    session_id_var.set(payload.get("sid", "anonymous"))
    user_id_var.set(sub)
    username_var.set(payload.get("preferred_username", sub))

    return TokenPayload(
        sub=sub,
        preferred_username=payload.get("preferred_username"),
        email=payload.get("email"),
        realm_roles=_extract_realm_roles(payload),
    )


CurrentUser = Annotated[TokenPayload, Depends(get_current_user)]


class _RequireRoles:
    def __init__(self, roles: set[str]):
        self.roles = roles

    def __call__(self, user: CurrentUser) -> TokenPayload:
        if not self.roles.intersection(user.realm_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return user


def RequireRoles(*roles: str) -> Depends:
    return Depends(_RequireRoles(set(roles)))
