/** Between what the browser drew and places in the book. Used by layouts and by selection. */
import type { Anchor, Span } from "../../api/types";
import { type Piece, sentenceEdge, toBook, toDrawn } from "../../core/pieces";
import { orderedSpan, toCodePoints, toUtf16 } from "../../core/places";

/** Which side of the visible area a rectangle is on, along the reading direction. */
export type Before = (rect: DOMRect) => boolean;

const blockNumber = (element: HTMLElement) => Number(element.dataset.block);

export const blocksIn = (root: HTMLElement) => [
  ...root.querySelectorAll<HTMLElement>("[data-block]"),
];

/** The sentences of a block drawn in translation. Empty when the book itself is drawn. */
function piecesOf(element: HTMLElement): Piece[] {
  let from = 0;
  return [...element.querySelectorAll<HTMLElement>("[data-source]")].map((sentence) => {
    const [start, end] = sentence.dataset.source!.split(":").map(Number) as [number, number];
    const piece = { start, end, from, to: from + sentence.textContent.length };
    from = piece.to;
    return piece;
  });
}

/** Where a place is drawn, or null when its block is not in this part of the page. */
export function rectAt(root: HTMLElement, place: Anchor): DOMRect | null {
  const element = root.querySelector<HTMLElement>(`[data-block="${place.block}"]`);
  if (!element) return null;
  const length = element.textContent.length;
  if (length === 0 || "empty" in element.dataset) return element.getClientRects()[0] ?? null;
  const pieces = piecesOf(element);
  const drawn = pieces.length
    ? toDrawn(pieces, place.offset)
    : toUtf16(element.textContent, place.offset);
  const offset = Math.min(drawn, length - 1);
  return characterRect(element, offset) ?? element.getClientRects()[0] ?? null;
}

/** The first place that is not before the visible area. */
export function firstPlaceAfter(root: HTMLElement, isBefore: Before): Anchor | null {
  for (const element of blocksIn(root)) {
    const rects = [...element.getClientRects()];
    const last = rects.at(-1);
    if (!last || isBefore(last)) continue;
    const text = element.textContent;
    const startsBefore = isBefore(rects[0]!) || isStartHidden(element, isBefore);
    if (!startsBefore || "empty" in element.dataset) {
      return { block: blockNumber(element), offset: 0 };
    }
    let low = 0;
    let high = text.length - 1;
    while (low < high) {
      const middle = (low + high) >> 1;
      const rect = characterRect(element, middle);
      if (rect && isBefore(rect)) low = middle + 1;
      else high = middle;
    }
    const wordStart = text.lastIndexOf(" ", low) + 1;
    const start = low - wordStart < 30 ? wordStart : low;
    const pieces = piecesOf(element);
    const offset = pieces.length ? toBook(pieces, start) : toCodePoints(text, start);
    return { block: blockNumber(element), offset };
  }
  return null;
}

function isStartHidden(element: HTMLElement, isBefore: Before): boolean {
  const first = element.textContent ? characterRect(element, 0) : null;
  return first !== null && isBefore(first);
}

function characterRect(element: HTMLElement, offset: number): DOMRect | null {
  const position = findPosition(element, offset);
  if (!position) return null;
  const range = document.createRange();
  range.setStart(position.node, position.offset);
  range.setEnd(position.node, Math.min(position.offset + 1, position.node.length));
  return range.getClientRects()[0] ?? null;
}

function findPosition(element: HTMLElement, offset: number): { node: Text; offset: number } | null {
  const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
  let left = offset;
  let node = walker.nextNode() as Text | null;
  while (node) {
    if (left < node.length) return { node, offset: left };
    left -= node.length;
    node = walker.nextNode() as Text | null;
  }
  return null;
}

/** The passage a browser selection covers, whichever way it was dragged. */
export function spanOfRange(root: HTMLElement, range: Range): Span | null {
  const touched = blocksIn(root).filter(
    (element) => range.intersectsNode(element) && !("empty" in element.dataset),
  );
  const first = touched[0];
  const last = touched.at(-1);
  if (!first || !last) return null;
  const start = first.contains(range.startContainer)
    ? placeIn(first, "start", range.startContainer, range.startOffset)
    : { block: blockNumber(first), offset: 0 };
  const end = last.contains(range.endContainer)
    ? placeIn(last, "end", range.endContainer, range.endOffset)
    : placeIn(last, "end", last, last.childNodes.length);
  return orderedSpan(start, end);
}

function placeIn(element: HTMLElement, edge: "start" | "end", node: Node, offset: number): Anchor {
  const before = document.createRange();
  before.selectNodeContents(element);
  before.setEnd(node, offset);
  const text = before.toString();
  const pieces = piecesOf(element);
  return {
    block: blockNumber(element),
    offset: pieces.length
      ? sentenceEdge(pieces, text.length, edge)
      : toCodePoints(text, text.length),
  };
}
