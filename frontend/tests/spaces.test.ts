import { describe, expect, it } from "vitest";
import { otherSpace, SPACES } from "../src/core/spaces";
import { routeOf } from "../src/platform/navigation";

const at = (path: string) => routeOf(new URL(path, "http://127.0.0.1:4400"));

describe("the two spaces", () => {
  it("have addresses that lead back to them", () => {
    for (const space of ["books", "documents"] as const)
      expect(at(SPACES[space].path)).toEqual({ screen: "library", space });
  });

  it("fall back to books for an unknown address", () => {
    expect(at("/nowhere")).toEqual({ screen: "library", space: "books" });
  });

  it("do not change how a file is opened", () => {
    expect(at("/book/a1-b2?at=12")).toEqual({ screen: "book", id: "a1-b2", block: 12 });
  });

  it("are each other's way out", () => {
    expect(otherSpace("books")).toBe("documents");
    expect(otherSpace("documents")).toBe("books");
  });
});
