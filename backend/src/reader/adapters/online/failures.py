"""What both services can answer besides the work itself, in words for the reader."""

from typing import Literal

type Effort = Literal["medium", "high"]

LONGEST_ANSWER = 32_000  # tokens, thinking included
PATIENCE = 600  # seconds

REFUSED = "The model declined this text. The note made on this PC is unchanged."
CUT_SHORT = "The answer was too long and was cut. It was thrown away, and has been billed."
MALFORMED = "The answer could not be read. It was thrown away, and may have been billed."


def unreachable(service: str) -> str:
    return (
        f"{service} did not answer. If it had already started, it may have been billed. "
        "Nothing is tried again without you."
    )


def explain_status(service: str, status: int) -> str:
    match status:
        case 401 | 403:
            return f"{service} refused the key. Check the .env file, then start Local Reader again."
        case 402:
            return f"The {service} account has no credit left."
        case 404:
            return f"{service} does not offer this model to your account. Choose another one."
        case 413:
            return f"This is too long for {service}. Read shorter sessions, or use another writer."
        case 429:
            return f"{service} asks to slow down, or the account has no credit. Try again later."
        case _ if status >= 500:
            return f"{service} is having trouble. Try again later."
        case _:
            return f"{service} did not accept the request (error {status})."
