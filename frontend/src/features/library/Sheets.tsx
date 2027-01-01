/** Documents are loose sheets on the desk. Each one shows how it begins, and its thread. */
import type { CSSProperties } from "react";
import type { BookOnPile } from "../../api/types";
import { spineOf } from "../../core/spine";
import { shareCovered } from "../../core/stitches";
import { Thread } from "../../design/Thread";
import { bookPath, goTo } from "../../platform/navigation";
import { readingTime } from "./readingTime";
import styles from "./Sheets.module.css";

interface Props {
  documents: BookOnPile[];
  onDetails(document: string): void;
}

const STITCHES = 18;
const WORDS_PER_SHEET = 1_500;

export function Sheets({ documents, onDetails }: Props) {
  return (
    <ul className={styles.desk}>
      {documents.map((document, index) => (
        <Sheet key={document.id} document={document} order={index} onDetails={onDetails} />
      ))}
    </ul>
  );
}

interface SheetProps {
  document: BookOnPile;
  order: number;
  onDetails: Props["onDetails"];
}

function Sheet({ document, order, onDetails }: SheetProps) {
  const share = (words: number | null) =>
    words === null ? null : words / (document.word_count || 1);
  const sewn = Math.round(shareCovered(document.word_count, document.coverage) * 100);
  const style = {
    "--order": order,
    "--lean": `${(spineOf(document.id, document.word_count).shift % 3) * 0.35 - 0.35}deg`,
  } as CSSProperties;
  return (
    <li className={styles.sheet} style={style} data-sheets={sheetsOf(document.word_count)}>
      <a
        className={styles.paper}
        href={bookPath(document.id)}
        onClick={(event) => {
          if (event.ctrlKey || event.metaKey || event.shiftKey) return;
          event.preventDefault();
          goTo(bookPath(document.id));
        }}
      >
        <span className={styles.facts}>
          <span>{document.format.toUpperCase()}</span>
          {document.word_count > 0 && <span>{readingTime(document.word_count)}</span>}
        </span>
        <strong className={styles.title}>{document.title}</strong>
        <span className={styles.opening}>{document.opening}</span>
        <span className={styles.thread}>
          <Thread
            wordCount={document.word_count}
            coverage={document.coverage}
            count={STITCHES}
            direction="across"
            eyesAt={share(document.eyes_at)}
            voiceAt={share(document.voice_at)}
          />
        </span>
        <span className="visually-hidden">{sewn}% read</span>
      </a>
      <button
        type="button"
        className={styles.details}
        onClick={() => onDetails(document.id)}
        aria-label={`Card of ${document.title}`}
      >
        Card
      </button>
    </li>
  );
}

/** A long document shows the edges of the sheets below. */
const sheetsOf = (words: number) => Math.min(3, 1 + Math.floor(words / WORDS_PER_SHEET));
