"""Stands for Anthropic and OpenAI. Cites the first line it was given, and costs one cent."""

from dataclasses import replace

from reader.domain.summary import Part, Point, Summary

ONE_POINT = Point("Something happened.", ("s1",))
GOOD = Summary(
    kind="story",
    gist=(ONE_POINT,),
    parts=(Part("It happened", (ONE_POINT,)),),
    names=(),
    quotes=(),
    open_questions=(),
    recall=(),
    leaves_off=ONE_POINT,
)
INVENTED = replace(GOOD, leaves_off=Point("An invention.", ("s999",)))


class FakeModels:
    def __init__(self) -> None:
        self.received: list[str] = []
        self.summaries: list[Summary] = []  # what to answer, in order, before GOOD

    def summarize(self, writer, content: str):
        self.received.append(content)
        return (self.summaries.pop(0) if self.summaries else GOOD), 0.01

    def translate(self, writer, content: str):
        self.received.append(content)
        lines = content.split("<sentences>")[1].split("</sentences>")[0].strip().splitlines()
        found = (line.split("] ", 1) for line in lines)
        return {int(number[1:]): f"Online: {text}" for number, text in found}, 0.01
