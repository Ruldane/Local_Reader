"""The Anthropic Messages API, through its official SDK."""

import anthropic
from pydantic import ValidationError

from reader.adapters.online.failures import (
    CUT_SHORT,
    LONGEST_ANSWER,
    MALFORMED,
    PATIENCE,
    REFUSED,
    Effort,
    explain_status,
    unreachable,
)
from reader.adapters.online.shapes import Shape
from reader.domain.errors import WritingFailed


def ask_anthropic[T: Shape](
    key: str,
    model: str,
    guide: str,
    content: str,
    shape: type[T],
    effort: Effort,
) -> tuple[T, int, int]:
    """Return the filled form, and the tokens read and written."""
    # No automatic retry: each one could be billed.
    client = anthropic.Anthropic(api_key=key, max_retries=0, timeout=PATIENCE)
    try:
        with client.messages.stream(
            model=model,
            max_tokens=LONGEST_ANSWER,
            system=guide,
            output_config={"effort": effort},
            output_format=shape,
            messages=[{"role": "user", "content": content}],
        ) as stream:
            reply = stream.get_final_message()
    except anthropic.APIStatusError as error:
        raise WritingFailed(explain_status("Anthropic", error.status_code)) from error
    except anthropic.APIConnectionError as error:
        raise WritingFailed(unreachable("Anthropic")) from error
    except (ValidationError, ValueError) as error:
        raise WritingFailed(MALFORMED) from error
    if reply.stop_reason == "refusal":
        raise WritingFailed(REFUSED)
    if reply.stop_reason == "max_tokens":
        raise WritingFailed(CUT_SHORT)
    if reply.stop_reason != "end_turn" or reply.parsed_output is None:
        raise WritingFailed(MALFORMED)
    return reply.parsed_output, reply.usage.input_tokens, reply.usage.output_tokens
