"""Claude calls for the job search, CV and Easy Apply features."""

import threading
from contextlib import contextmanager
from typing import Any, Iterator, List, Optional, Type, TypeVar

from pydantic import BaseModel

from linkedin_spider.utils import config

T = TypeVar("T", bound=BaseModel)

_client: Any = None
# Worker threads start together: each client would refresh an expired sign-in
# itself, and all but the first would spend an already used refresh token
_client_lock = threading.Lock()

# A worker thread's stop signal (see core/workers.py)
_thread = threading.local()

LOGIN_HINT = (
    "Run `linkedin-spider login` (/login in the chat) to sign in or save an API key."
)


class AIError(Exception):
    """Claude couldn't give a usable answer."""


def client() -> Any:
    """The shared Claude client, created on first use."""
    import anthropic

    global _client
    with _client_lock:
        if _client is None:
            # Passing the key itself skips the SDK's profile discovery and its
            # "key takes precedence" notice when an `ant` profile also exists
            key = config.anthropic_api_key
            _client = anthropic.Anthropic(api_key=key) if key else anthropic.Anthropic()
    return _client


@contextmanager
def errors() -> Iterator[None]:
    """Turn Claude API failures into an AIError a person can act on."""
    import anthropic

    try:
        yield
    except anthropic.AuthenticationError as e:
        raise AIError(f"Claude rejected the credentials. {LOGIN_HINT}") from e
    except anthropic.RateLimitError as e:
        raise AIError("Claude's rate limit was reached. Try again in a minute.") from e
    except anthropic.APIStatusError as e:
        raise AIError(f"Claude API error {e.status_code}: {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise AIError("Couldn't reach the Claude API. Check your connection.") from e
    except anthropic.AnthropicError as e:
        # Raised before any request, e.g. when no credentials are set at all
        raise AIError(f"{e}\n{LOGIN_HINT}") from e


def stop_with(event: threading.Event) -> None:
    """Make this thread's next Claude call stop it, like Ctrl+C, once event is set."""
    _thread.stop = event


# Sent with every request: if the model declines, the API retries on its default
# fallback model
FALLBACK = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}


def ask(schema: Type[T], system: str, messages: List[Any], effort: str = "medium") -> T:
    """
    Ask Claude for an answer shaped like `schema`.

    Claude's reply is appended to `messages`, so a caller can add the next user
    turn and ask again. Thinking blocks go back unchanged, as the API requires.

    Args:
        schema: Pydantic model the answer must match
        system: System prompt. It's cached, so put what's shared across calls here.
        messages: The conversation so far. Claude's reply is appended to it.
        effort: Claude's effort level (low, medium, high, xhigh, max)

    Returns:
        The validated answer

    Raises:
        AIError: With a message a person can act on
        KeyboardInterrupt: If this thread's work was stopped (see stop_with)
    """
    stop = getattr(_thread, "stop", None)
    if stop is not None and stop.is_set():
        raise KeyboardInterrupt
    with errors():
        response = client().beta.messages.parse(
            model=config.ai_model,
            max_tokens=16000,
            system=[
                {"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}
            ],
            messages=messages,
            output_format=schema,
            output_config={"effort": effort},
            **FALLBACK,
        )

    messages.append({"role": "assistant", "content": response.content})

    if response.stop_reason == "refusal":
        raise AIError("Claude declined this request.")
    if response.stop_reason == "max_tokens":
        raise AIError("Claude's answer was cut off before it finished.")

    parsed: Optional[T] = response.parsed_output
    if parsed is None:
        raise AIError("Claude's answer didn't have the expected shape.")
    return parsed
