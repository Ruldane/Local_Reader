import { expect, test } from "vitest";
import { pagesOf, shareRead } from "../src/core/units";

test("the length of a chapter is said in pages", () => {
  expect(pagesOf({ sections: 1, words: 40 })).toBe("About 1 page");
  expect(pagesOf({ sections: 11, words: 6_242 })).toBe("About 25 pages in 11 sections");
});

test("the reader is told when a summary goes further than they did", () => {
  expect(shareRead(1)).toBe("You have read all of it.");
  expect(shareRead(0.421)).toContain("You have read 42% of it. The summary also tells");
  expect(shareRead(0)).toContain("You have not read it yet.");
});
