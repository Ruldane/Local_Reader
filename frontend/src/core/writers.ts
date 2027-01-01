/** Who writes, where a request stands, and prices in words. */
import type { Writer, WritingRequest } from "../api/types";

export type Way = "this_pc" | "key" | "agent";

/** Anthropic and OpenAI are the same way: both need a key, and both send a bill. */
export const wayOf = (writer: Writer): Way =>
  writer.service === "agent" || writer.service === "this_pc" ? writer.service : "key";

export const isOpen = (request: WritingRequest) =>
  request.state === "waiting" || request.state === "working";

/** "about $0.12", and never a false zero. */
export function price(dollars: number): string {
  if (dollars < 0.01) return "less than $0.01";
  return `about $${dollars.toFixed(2)}`;
}

/** Requests that were open the last time we looked, and are done now. */
export function justDone(before: WritingRequest[], now: WritingRequest[]): WritingRequest[] {
  const wasOpen = new Set(before.filter(isOpen).map((request) => request.id));
  return now.filter((request) => request.state === "done" && wasOpen.has(request.id));
}
