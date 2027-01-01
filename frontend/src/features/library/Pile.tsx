/** Books lying flat. Cloth on the left, the sewing left visible on the right. */
import type { CSSProperties } from "react";
import type { BookOnPile } from "../../api/types";
import { spineOf } from "../../core/spine";
import { shareCovered } from "../../core/stitches";
import { Thread } from "../../design/Thread";
import { bookPath, goTo } from "../../platform/navigation";
import styles from "./Pile.module.css";

interface Props {
  books: BookOnPile[];
  onDetails(book: string): void;
}

const STITCHES = 26;

export function Pile({ books, onDetails }: Props) {
  if (books.length === 0) {
    return (
      <p className={styles.empty}>
        No book on this shelf yet. Open a book's card to place it here.
      </p>
    );
  }
  return (
    <ul className={styles.pile}>
      {books.map((book, index) => (
        <Spine key={book.id} book={book} order={books.length - index} onDetails={onDetails} />
      ))}
    </ul>
  );
}

function Spine({
  book,
  order,
  onDetails,
}: {
  book: BookOnPile;
  order: number;
  onDetails: Props["onDetails"];
}) {
  const spine = spineOf(book.id, book.word_count);
  const share = (words: number | null) => (words === null ? null : words / (book.word_count || 1));
  const style = {
    "--cloth": `var(--cloth-${spine.cloth})`,
    "--thickness": `${spine.thickness}px`,
    "--width": `${spine.width}%`,
    "--shift": `${spine.shift}%`,
    "--order": order,
  } as CSSProperties;
  const sewn = Math.round(shareCovered(book.word_count, book.coverage) * 100);

  return (
    <li className={styles.book} style={style}>
      <a
        className={styles.spine}
        href={bookPath(book.id)}
        onClick={(event) => {
          if (event.ctrlKey || event.metaKey || event.shiftKey) return;
          event.preventDefault();
          goTo(bookPath(book.id));
        }}
      >
        <span className={styles.cloth}>
          <span className={styles.title}>{book.title}</span>
          {book.author && <span className={styles.author}>{book.author}</span>}
        </span>
        <span className={styles.sewing}>
          <span className={styles.thread}>
            <Thread
              wordCount={book.word_count}
              coverage={book.coverage}
              count={STITCHES}
              direction="across"
              eyesAt={share(book.eyes_at)}
              voiceAt={share(book.voice_at)}
            />
          </span>
          <span className="visually-hidden">{sewn}% read</span>
        </span>
      </a>
      <button
        type="button"
        className={styles.details}
        onClick={() => onDetails(book.id)}
        aria-label={`Card of ${book.title}`}
      >
        Card
      </button>
    </li>
  );
}
