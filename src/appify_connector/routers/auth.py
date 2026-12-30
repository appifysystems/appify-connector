import logging

from fastapi import APIRouter, Depends, Request, status

from ..access_log import client_ip

from ..appify.client import AppifyClient
from ..config import Settings, get_settings
from ..deps import AuthContext, get_appify_client, get_current_session, get_session_store
from ..models.auth import LoginRequest, LoginResponse
from ..security import issue_token
from ..session_store import SessionStore

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
logger = logging.getLogger("appify_connector.auth")


@router.post("/login", response_model=LoginResponse)
async def login(
    request: Request,
    body: LoginRequest,
    appify: AppifyClient = Depends(get_appify_client),
    store: SessionStore = Depends(get_session_store),
    settings: Settings = Depends(get_settings),
) -> LoginResponse:
    request.state.caller = f"{body.business_name}/{body.email}"
    try:
        session = await appify.login(body.business_name, body.email, body.password)
    except Exception as exc:
        logger.warning(
            "login failed ip=%s business=%s email=%s reason=%s",
            client_ip(request), body.business_name, body.email, type(exc).__name__,
        )
        raise
    logger.info(
        "login ok ip=%s business=%s email=%s ua=%r",
        client_ip(request), session.business_name, session.user_email,
        request.headers.get("user-agent", "-")[:200],
    )
    sid = await store.create(session)
    token, expires = issue_token(sid, settings)
    return LoginResponse(
        access_token=token,
        expires_at=expires,
        instance_url=session.instance_url,
        user_email=session.user_email,
        business_name=session.business_name,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    ctx: AuthContext = Depends(get_current_session),
    store: SessionStore = Depends(get_session_store),
) -> None:
    await store.delete(ctx.sid)
