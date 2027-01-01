import { describe, expect, it } from "vitest";
import type { Writer, WritingRequest } from "../src/api/types";
import { alignChunk } from "../src/core/translation";
import { justDone, price, wayOf } from "../src/core/writers";

const request = (id: string, state: string) => ({ id, state }) as WritingRequest;

describe("writers", () => {
  it("groups both services under the key", () => {
    const ways = ["this_pc", "anthropic", "openai", "agent"].map((service) =>
      wayOf({ service } as Writer),
    );
    expect(ways).toEqual(["this_pc", "key", "key", "agent"]);
  });

  it("never shows a price of zero for something paid", () => {
    expect(price(0.004)).toBe("less than $0.01");
    expect(price(0.1234)).toBe("about $0.12");
  });

  it("tells what has just been done, once, and not what was already done", () => {
    const before = [request("a", "working"), request("b", "done"), request("c", "waiting")];
    const now = [request("a", "done"), request("b", "done"), request("c", "failed")];
    expect(justDone(before, now).map(({ id }) => id)).toEqual(["a"]);
    expect(justDone(now, now)).toEqual([]);
  });
});

describe("a chapter translated in part", () => {
  it("keeps the original of a block with a missing sentence", () => {
    const sentence = (block: number, start: number) => ({
      block,
      start,
      end: start + 1,
      text: "x",
    });
    const chunk = { firstBlock: 1, sentences: [sentence(1, 0), sentence(1, 2), sentence(2, 0)] };
    expect([...alignChunk(chunk, ["Un.", null, "Deux."]).keys()]).toEqual([2]);
  });
});
