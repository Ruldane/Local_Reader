"""What writers are told to do. The same guides serve the online models and the agents."""

from functools import cache
from importlib.resources import files


@cache
def read_guide(name: str) -> str:
    return files(__name__).joinpath(f"{name}.md").read_text(encoding="utf-8")
