/** Reads the Markdown that Local Reader writes itself, so a note can be shown as a page. */

export interface Piece {
  style: "plain" | "strong" | "em" | "code";
  text: string;
}

export type NoteBlock =
  | { kind: "title" | "subtitle" | "text"; pieces: Piece[] }
  | { kind: "list" | "quote"; lines: Piece[][] }
  | { kind: "question"; question: Piece[]; answer: Piece[] };

/** The details at the top and the title are left out: the panel already shows the title. */
export function readNote(markdown: string): NoteBlock[] {
  const body = markdown.replace(/^---\n[\s\S]*?\n---\n/, "").replace(/^\s*# .*\n/, "");
  return body
    .split(/\n{2,}/)
    .map((block) => block.trim())
    .filter(Boolean)
    .map(readBlock);
}

function readBlock(block: string): NoteBlock {
  const lines = block.split("\n");
  const first = lines[0]!;
  if (first.startsWith("### ")) return { kind: "subtitle", pieces: readLine(first.slice(4)) };
  if (first.startsWith("## ")) return { kind: "title", pieces: readLine(first.slice(3)) };
  if (first.startsWith("* ")) return { kind: "list", lines: items(lines).map(readLine) };
  if (first.startsWith(">")) {
    const said = lines.map((line) => line.replace(/^>\s?/, ""));
    const question = said[0]!.match(/^\[!question\]-\s*(.*)/)?.[1];
    if (question !== undefined)
      return {
        kind: "question",
        question: readLine(question),
        answer: readLine(said.slice(1).join(" ")),
      };
    return { kind: "quote", lines: said.filter(Boolean).map(readLine) };
  }
  return { kind: "text", pieces: readLine(lines.join(" ")) };
}

/** A line that does not start with a star continues the one before. */
function items(lines: string[]): string[] {
  const found: string[] = [];
  for (const line of lines) {
    if (line.startsWith("* ")) found.push(line.slice(2));
    else found[found.length - 1] += ` ${line.trim()}`;
  }
  return found;
}

const MARKS =
  /`([^`]+)`|\*\*((?:\\.|[^\\*])+)\*\*|\*((?:\\.|[^\\*])+)\*|((?:\\.|[^\\`*])+|[\s\S])/g;

function readLine(line: string): Piece[] {
  const pieces: Piece[] = [];
  for (const [, code, strong, em, rest] of line.matchAll(MARKS)) {
    if (code !== undefined) pieces.push({ style: "code", text: code });
    else if (strong !== undefined) pieces.push({ style: "strong", text: bare(strong) });
    else if (em !== undefined) pieces.push({ style: "em", text: bare(em) });
    else pieces.push({ style: "plain", text: bare(rest!) });
  }
  return pieces;
}

const bare = (text: string) => text.replace(/\\(.)/g, "$1");
