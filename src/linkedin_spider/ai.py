"""Claude calls for the job search, CV and Easy Apply features."""

from typing import Any, List, Optional, Type, TypeVar

from pydantic import BaseModel

from linkedin_spider.utils import config

T = TypeVar("T", bound=BaseModel)

_client: Any = None


class AIError(Exception):
    """Claude couldn't give a usable answer."""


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
    """
    import anthropic

    global _client
    try:
        if _client is None:
            _client = anthropic.Anthropic()

        response = _client.beta.messages.parse(
            model=config.ai_model,
            max_tokens=16000,
            system=[
                {"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}
            ],
            messages=messages,
            output_format=schema,
            output_config={"effort": effort},
            # If the model declines, the API retries on its default fallback model
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except anthropic.AuthenticationError as e:
        raise AIError(
            "Claude rejected the credentials. Set ANTHROPIC_API_KEY in .env "
            "or run `ant auth login`."
        ) from e
    except anthropic.RateLimitError as e:
        raise AIError("Claude's rate limit was reached. Try again in a minute.") from e
    except anthropic.APIStatusError as e:
        raise AIError(f"Claude API error {e.status_code}: {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise AIError("Couldn't reach the Claude API. Check your connection.") from e
    except anthropic.AnthropicError as e:
        # Raised before any request, e.g. when no credentials are set at all
        raise AIError(
            f"{e}\nSet ANTHROPIC_API_KEY in .env or run `ant auth login`."
        ) from e

    messages.append({"role": "assistant", "content": response.content})

    if response.stop_reason == "refusal":
        raise AIError("Claude declined this request.")
    if response.stop_reason == "max_tokens":
        raise AIError("Claude's answer was cut off before it finished.")

    parsed: Optional[T] = response.parsed_output
    if parsed is None:
        raise AIError("Claude's answer didn't have the expected shape.")
    return parsed
