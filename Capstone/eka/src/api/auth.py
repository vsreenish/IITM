"""auth.py — bearer-token authentication for the service.

A caller proves who it is by sending the header

    Authorization: Bearer <token>

The expected token is read from the environment variable EKA_API_TOKEN, never
from code. With no token set, the service refuses every request: it fails
closed instead of running open.
"""
from __future__ import annotations

import os
import secrets

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

TOKEN_NAME = "EKA_API_TOKEN"

# Reads the "Authorization: Bearer ..." header. With auto_error off, a missing
# header reaches require_token as None, so we choose the reply ourselves.
read_bearer_header = HTTPBearer(auto_error=False)


def require_token(sent: HTTPAuthorizationCredentials | None = Depends(read_bearer_header)) -> None:
    """Let the request through only if it carries the right token."""
    expected_token = os.environ.get(TOKEN_NAME)

    if not expected_token:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                            f"The server has no API token configured. Set {TOKEN_NAME}.")

    # compare_digest takes the same time whether the first or the last character
    # differs, so the time taken gives nothing away about the token.
    token_is_right = sent is not None and secrets.compare_digest(
        sent.credentials.encode(), expected_token.encode())

    if not token_is_right:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing or invalid bearer token.",
                            headers={"WWW-Authenticate": "Bearer"})
