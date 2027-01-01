"""The OpenAI Responses API, through its official SDK."""

import openai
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


def ask_openai[T: Shape](
    key: str,
    model: str,
    guide: str,
    content: str,
    shape: type[T],
    effort: Effort,
) -> tuple[T, int, int]:
    """Return the filled form, and the tokens read and written."""
    # No automatic retry: each one could be billed.
    client = openai.OpenAI(api_key=key, max_retries=0, timeout=PATIENCE)
    try:
        reply = client.responses.parse(
            model=model,
            instructions=guide,
            input=content,
            text_format=shape,
            reasoning={"effort": effort},
            max_output_tokens=LONGEST_ANSWER,
            store=False,
        )
    except openai.APIStatusError as error:
        raise WritingFailed(explain_status("OpenAI", error.status_code)) from error
    except openai.APIConnectionError as error:
        raise WritingFailed(unreachable("OpenAI")) from error
    except (ValidationError, ValueError) as error:
        raise WritingFailed(MALFORMED) from error
    if reply.status == "incomplete":
        raise WritingFailed(CUT_SHORT)
    if reply.output_parsed is None:
        raise WritingFailed(REFUSED)
    usage = reply.usage
    return (
        reply.output_parsed,
        usage.input_tokens if usage else 0,
        usage.output_tokens if usage else 0,
    )
