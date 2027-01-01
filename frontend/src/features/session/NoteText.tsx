/** A session note, shown as a page rather than as Markdown. */
import { type ReactNode, useMemo } from "react";
import { type NoteBlock, type Piece, readNote } from "../../core/noteText";
import styles from "./NoteText.module.css";

export function NoteText({ markdown }: { markdown: string }) {
  const blocks = useMemo(() => readNote(markdown), [markdown]);
  return (
    <div className={styles.note}>
      {blocks.map((block, index) => (
        <Block key={index} block={block} />
      ))}
    </div>
  );
}

function Block({ block }: { block: NoteBlock }) {
  switch (block.kind) {
    case "title":
      return <h4>{write(block.pieces)}</h4>;
    case "subtitle":
      return <h5>{write(block.pieces)}</h5>;
    case "text":
      return <p>{write(block.pieces)}</p>;
    case "list":
      return (
        <ul>
          {block.lines.map((line, index) => (
            <li key={index}>{write(line)}</li>
          ))}
        </ul>
      );
    case "quote":
      return (
        <blockquote>
          {block.lines.map((line, index) => (
            <p key={index}>{write(line)}</p>
          ))}
        </blockquote>
      );
    case "question":
      return (
        <details className={styles.question}>
          <summary>{write(block.question)}</summary>
          <p>{write(block.answer)}</p>
        </details>
      );
  }
}

const write = (pieces: Piece[]): ReactNode =>
  pieces.map(({ style, text }, index) => {
    if (style === "plain") return text;
    const Tag = style;
    return <Tag key={index}>{text}</Tag>;
  });
