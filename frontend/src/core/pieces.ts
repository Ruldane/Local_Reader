/**
 * When a translation is drawn instead of the book, a character on screen is not a character of
 * the book. Each drawn sentence knows the sentence it stands for. Inside it, places are matched
 * in proportion. Both conversions round up, so a page that starts inside a sentence is still
 * the page that opens when the reader comes back.
 */
export interface Piece {
  /** In the book, in code points. */
  start: number;
  end: number;
  /** On screen, in UTF-16 units. */
  from: number;
  to: number;
}

export function toDrawn(pieces: Piece[], offset: number): number {
  const piece = pieces.find((p) => offset < p.end) ?? pieces.at(-1)!;
  const inside = Math.max(0, offset - piece.start) / (piece.end - piece.start);
  return Math.min(piece.to - 1, piece.from + Math.ceil(inside * (piece.to - piece.from)));
}

export function toBook(pieces: Piece[], drawn: number): number {
  const piece = pieces.find((p) => drawn < p.to) ?? pieces.at(-1)!;
  const inside = Math.max(0, drawn - piece.from) / (piece.to - piece.from);
  return Math.min(piece.end - 1, piece.start + Math.ceil(inside * (piece.end - piece.start)));
}

/** A selection in a translation takes whole sentences: no word has its exact place. */
export function sentenceEdge(pieces: Piece[], drawn: number, edge: "start" | "end"): number {
  const piece =
    edge === "start"
      ? pieces.find((p) => drawn < p.to)
      : (pieces.findLast((p) => drawn > p.from) ?? pieces[0]);
  return (piece ?? pieces.at(-1)!)[edge];
}
