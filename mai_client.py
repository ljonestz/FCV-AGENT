"""LLM provider switch and the single Anthropic client factory.

FCV_LLM_PROVIDER unset or "anthropic": direct Anthropic API (Render build).
FCV_LLM_PROVIDER = "mai": Claude via the World Bank mAI Factory Bedrock route.
Tokens and keys are never logged or placed in error messages.

The mAI base URL, team name and Posit OAuth integration guid come only from the
environment (MAI_BASE_URL, MAI_TEAM_NAME, MAI_OAUTH_INTEGRATION_GUID); nothing
internal is hardcoded in this public repository.
"""
from __future__ import annotations

import logging
import os
import re
from collections.abc import Callable

import anthropic
import httpx

MAI_SETTING_NAMES = ("MAI_BASE_URL", "MAI_TEAM_NAME", "MAI_OAUTH_INTEGRATION_GUID")
_BEDROCK_PREFIX = "us.anthropic."

logger = logging.getLogger(__name__)
_TOKEN_SHAPED = re.compile(r"\S{40,}")


class _MaiBedrock(anthropic.AnthropicBedrock):
    """AnthropicBedrock whose copies keep the mAI httpx client.

    AnthropicBedrock.copy() (and so with_options()) passes http_client=None,
    which builds a fresh httpx client without the mAI request hook: no bearer
    token and a bare model path, so mAI answers 401. Per-request timeouts still
    apply, because the SDK sends the copy's timeout with every request.
    """

    def copy(self, *, http_client: httpx.Client | None = None, **kwargs):
        return super().copy(http_client=http_client or self._client, **kwargs)

    with_options = copy


def _mask_token_shaped(text: str) -> str:
    """Mask no-space runs of 40+ characters (bearer tokens, JWTs, keys)."""
    return _TOKEN_SHAPED.sub("[masked]", text)


def _http_status(exc: BaseException) -> int | None:
    for attr in ("http_status", "status_code"):
        value = getattr(exc, attr, None)
        if isinstance(value, int):
            return value
    response = getattr(exc, "response", None)
    value = getattr(response, "status_code", None)
    return value if isinstance(value, int) else None


class MaiUnavailable(RuntimeError):
    """mAI credentials are unavailable. Message never contains token text."""


def mai_setting(name: str) -> str:
    """One required mAI setting from the environment (stripped)."""
    value = (os.environ.get(name) or "").strip()
    if not value:
        raise MaiUnavailable(f"mAI is not configured: set {name}.")
    return value


def mai_settings() -> tuple[str, str, str]:
    """(base_url, team_name, oauth_guid) from the environment.

    Raises MaiUnavailable naming every missing variable (never any value).
    """
    values = {name: (os.environ.get(name) or "").strip() for name in MAI_SETTING_NAMES}
    missing = [name for name, value in values.items() if not value]
    if missing:
        raise MaiUnavailable("mAI is not configured: set " + ", ".join(missing) + ".")
    return (
        values["MAI_BASE_URL"].rstrip("/"),
        values["MAI_TEAM_NAME"],
        values["MAI_OAUTH_INTEGRATION_GUID"],
    )


def llm_provider() -> str:
    value = (os.environ.get("FCV_LLM_PROVIDER") or "anthropic").strip().lower()
    if value not in ("anthropic", "mai"):
        raise ValueError("FCV_LLM_PROVIDER must be unset, 'anthropic' or 'mai'")
    return value


def bedrock_model_id(model: str) -> str:
    if model.startswith(_BEDROCK_PREFIX):
        return model
    return _BEDROCK_PREFIX + model


def _desktop_token() -> str:
    try:
        from itsai.platform import DesktopToken  # type: ignore[import-not-found]

        token = DesktopToken().get_token(env="DEV")
    except Exception:  # noqa: BLE001
        raise MaiUnavailable("mAI desktop token is unavailable.") from None
    if not isinstance(token, str) or not token.strip():
        raise MaiUnavailable("mAI desktop token is missing.")
    return token.strip()


def _posit_token(guid: str) -> str:
    try:
        from posit.connect import Client

        # Keep the Client bound: posit-sdk's oauth resource holds only a weak
        # reference to it, so Client().oauth... raises ReferenceError.
        client = Client()
        credentials = client.oauth.get_content_credentials(audience=guid)
    except Exception as exc:  # noqa: BLE001
        # The httpx hook surfaces this to the Anthropic SDK only as a generic
        # "Connection error", so log the cause class and HTTP status here. The
        # exception message goes to DEBUG only, with token-shaped runs masked.
        logger.warning(
            "Posit OAuth credential exchange failed: %s http_status=%s "
            "(api_key_set=%s session_token_set=%s)",
            type(exc).__name__,
            _http_status(exc),
            bool(os.environ.get("CONNECT_API_KEY")),
            bool(
                os.environ.get("CONNECT_CONTENT_SESSION_TOKEN")
                or os.environ.get("CONNECT_CONTENT_SESSION_TOKEN_FILE")
            ),
        )
        logger.debug(
            "Posit OAuth credential exchange detail: %s",
            _mask_token_shaped(str(exc))[:300],
        )
        raise MaiUnavailable("Posit Connect mAI OAuth credentials are unavailable.") from None
    token = credentials.get("access_token") if isinstance(credentials, dict) else None
    if not isinstance(token, str) or not token.strip():
        raise MaiUnavailable("Posit Connect mAI OAuth token is missing.")
    return token.strip()


def mai_token_provider() -> Callable[[], str]:
    """Return a callable that fetches a fresh bearer token on each call."""
    guid = mai_setting("MAI_OAUTH_INTEGRATION_GUID")

    def fetch() -> str:
        if os.environ.get("MAI_LOCAL_DESKTOP_TOKEN") == "1":
            return _desktop_token()
        if os.environ.get("CONNECT_SERVER") or os.environ.get("POSIT_CONNECT_URL"):
            return _posit_token(guid)
        raise MaiUnavailable(
            "mAI credentials are unavailable: not running on Posit Connect and "
            "MAI_LOCAL_DESKTOP_TOKEN is not set."
        )

    return fetch


def make_anthropic_client(*, timeout: httpx.Timeout, max_retries: int | None = None):
    extra = {} if max_retries is None else {"max_retries": max_retries}
    if llm_provider() == "anthropic":
        from pilot_spend_guard import pilot_http_client

        return anthropic.Anthropic(
            api_key=os.environ.get("ANTHROPIC_API_KEY"),
            **pilot_http_client(),
            timeout=timeout,
            **extra,
        )

    base, team, _guid = mai_settings()
    get_token = mai_token_provider()

    def hook(request: httpx.Request) -> None:
        for name in list(request.headers.keys()):
            lowered = name.lower()
            if lowered.startswith("x-amz") or lowered == "authorization":
                del request.headers[name]
        request.headers["Authorization"] = "Bearer " + get_token()
        request.headers["x-source-type"] = "job"
        request.headers["x-team-name"] = team
        path = request.url.path
        if "/model/claude-" in path:
            request.url = request.url.copy_with(
                path=path.replace("/model/claude-", "/model/" + _BEDROCK_PREFIX + "claude-", 1)
            )

    return _MaiBedrock(
        base_url=f"{base}/bedrock",
        aws_region="us-east-1",
        aws_access_key="unused",
        aws_secret_key="unused",
        http_client=httpx.Client(event_hooks={"request": [hook]}, timeout=timeout),
        **extra,
    )
