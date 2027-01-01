import { describe, expect, it } from "vitest";
import { readNote } from "../src/core/noteText";

const NOTE = `---
title: "T"
---

# T

## In short

Set \`scale_factor\` to 1, not \\[\\[link\\]\\] or 2 \\* 3.

### A part

*Chapter 1, page 2*

* **Anna.** Opens
  the hive.
* Second

> [!question]- Why?
> Because.

> Word for word
>
> *Chapter 1*
`;

describe("a note shown as a page", () => {
  const blocks = readNote(NOTE);

  it("keeps every part in order, without the details at the top", () => {
    expect(blocks.map((block) => block.kind)).toEqual([
      "title",
      "text",
      "subtitle",
      "text",
      "list",
      "question",
      "quote",
    ]);
  });

  it("removes the marks and nothing else", () => {
    const [, text, , , list, question] = blocks;
    expect(text).toMatchObject({
      pieces: [
        { style: "plain", text: "Set " },
        { style: "code", text: "scale_factor" },
        { style: "plain", text: " to 1, not [[link]] or 2 * 3." },
      ],
    });
    expect(list).toMatchObject({
      lines: [
        [
          { style: "strong", text: "Anna." },
          { style: "plain", text: " Opens the hive." },
        ],
        [{ style: "plain", text: "Second" }],
      ],
    });
    expect(question).toMatchObject({ answer: [{ text: "Because." }] });
  });

  it("does not lose a mark left alone", () => {
    expect(readNote("2 * 3 ` x")).toMatchObject([{ kind: "text" }]);
    const [block] = readNote("2 * 3 ` x");
    const text = block!.kind === "text" ? block!.pieces.map((piece) => piece.text).join("") : "";
    expect(text).toBe("2 * 3 ` x");
  });
});
