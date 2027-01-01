/** The book in hand: the last one opened, ready to continue. */
import { imageUrl } from "../../api/library";
import type { BookOnPile } from "../../api/types";
import { spineOf } from "../../core/spine";
import { shareCovered } from "../../core/stitches";
import { Button, buttonClass } from "../../design/controls";
import { bookPath, goTo } from "../../platform/navigation";
import { AddBooks, type Adding } from "./AddBooks";
import styles from "./Bench.module.css";

export function Bench({ book, adding }: { book: BookOnPile | undefined; adding: Adding }) {
  if (!book) return <EmptyBench adding={adding} />;
  const started = book.eyes_at !== null;
  const share = shareCovered(book.word_count, book.coverage);
  return (
    <section className={styles.bench} aria-label="On the bench">
      <Cover book={book} />
      <div className={styles.words}>
        <h2 className={styles.title}>{book.title}</h2>
        {book.author && <p className={styles.author}>{book.author}</p>}
        <dl className={styles.facts}>
          <Fact tone="eyes" name="Eyes" value={place(book.eyes_at, book.word_count)} />
          <Fact tone="voice" name="Voice" value={place(book.voice_at, book.word_count)} />
        </dl>
        <p className={styles.share}>
          {share > 0
            ? `${Math.max(1, Math.round(share * 100))}% sewn so far`
            : "The thread is waiting for the first page"}
        </p>
        <a
          className={buttonClass("primary")}
          href={bookPath(book.id)}
          onClick={(event) => {
            event.preventDefault();
            goTo(bookPath(book.id));
          }}
        >
          {started ? "Continue reading" : "Start reading"}
        </a>
      </div>
    </section>
  );
}

function Cover({ book }: { book: BookOnPile }) {
  if (book.cover) {
    return <img className={styles.cover} src={imageUrl(book.id, book.cover)} alt="" />;
  }
  const { cloth } = spineOf(book.id, book.word_count);
  return (
    <div
      className={styles.cloth}
      style={{ background: `var(--cloth-${cloth})` }}
      aria-hidden="true"
    >
      <span>{book.title}</span>
    </div>
  );
}

function Fact({ tone, name, value }: { tone: "eyes" | "voice"; name: string; value: string }) {
  return (
    <div className={styles.fact} data-tone={tone}>
      <dt>{name}</dt>
      <dd>{value}</dd>
    </div>
  );
}

function place(words: number | null, total: number): string {
  if (words === null) return "not started";
  return `at ${total ? Math.round((100 * words) / total) : 0}%`;
}

function EmptyBench({ adding }: { adding: Adding }) {
  return (
    <section className={styles.empty}>
      <h2 className={styles.title}>The bench is clear.</h2>
      <p>
        Drop an EPUB, a PDF or a text file here. It is copied into a private library on this PC and
        is never sent anywhere.
      </p>
      <div className={styles.actions}>
        <AddBooks adding={adding} space="books" />
        <Button disabled={!!adding.current} onClick={() => void adding.addSample()}>
          Try the sample story
        </Button>
      </div>
    </section>
  );
}
