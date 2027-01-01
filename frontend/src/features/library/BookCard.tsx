/** The card of one book: its details, its shelves, and the way out. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { placeBook, removeBook, renameBook, takeBookOff } from "../../api/library";
import type { BookOnPile, Shelf } from "../../api/types";
import { Button, Field, Problem } from "../../design/controls";
import { Dialog } from "../../design/Dialog";
import styles from "./BookCard.module.css";

interface Props {
  book: BookOnPile;
  shelves: Shelf[];
  onClose(): void;
}

export function BookCard({ book, shelves, onClose }: Props) {
  const queries = useQueryClient();
  const refresh = () =>
    Promise.all([
      queries.invalidateQueries({ queryKey: ["books"] }),
      queries.invalidateQueries({ queryKey: ["shelves"] }),
    ]);
  const [confirming, setConfirming] = useState(false);
  const renaming = useMutation({
    mutationFn: (names: { title: string; author: string }) =>
      renameBook(book.id, names.title, names.author),
    onSuccess: refresh,
  });
  const shelving = useMutation({
    mutationFn: ({ shelf, on }: { shelf: string; on: boolean }) =>
      on ? placeBook(shelf, book.id) : takeBookOff(shelf, book.id),
    onSettled: refresh,
  });
  const removing = useMutation({
    mutationFn: () => removeBook(book.id),
    onSuccess: async () => {
      onClose();
      await refresh();
    },
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    renaming.mutate({ title: String(values.get("title")), author: String(values.get("author")) });
  }

  const problem = renaming.error ?? shelving.error ?? removing.error;
  return (
    <Dialog title={book.title} onClose={onClose}>
      <p className={styles.facts}>
        {book.format.toUpperCase()}, {book.word_count.toLocaleString("en")} words
        {book.word_count > 0 && `, about ${readingTime(book.word_count)} to read`}
      </p>
      <form className={styles.form} onSubmit={submit}>
        <Field label="Title" name="title" defaultValue={book.title} required maxLength={300} />
        <Field label="Author" name="author" defaultValue={book.author} maxLength={300} />
        <Button type="submit" disabled={renaming.isPending}>
          {renaming.isSuccess ? "Saved" : "Save details"}
        </Button>
      </form>
      {shelves.length > 0 && (
        <fieldset className={styles.shelves}>
          <legend>Stands on</legend>
          {shelves.map((shelf) => (
            <label key={shelf.id}>
              <input
                type="checkbox"
                checked={shelf.book_ids.includes(book.id)}
                onChange={(event) => shelving.mutate({ shelf: shelf.id, on: event.target.checked })}
              />
              {shelf.name}
            </label>
          ))}
        </fieldset>
      )}
      {problem && <Problem error={problem} />}
      {confirming ? (
        <div className={styles.confirm}>
          <p>
            Remove this book with its bookmarks, highlights and notes? Your original file is not
            touched.
          </p>
          <Button look="danger" disabled={removing.isPending} onClick={() => removing.mutate()}>
            Remove book
          </Button>
          <Button look="plain" onClick={() => setConfirming(false)}>
            Keep it
          </Button>
        </div>
      ) : (
        <Button look="plain" className={styles.remove} onClick={() => setConfirming(true)}>
          Remove from the library
        </Button>
      )}
    </Dialog>
  );
}

const WORDS_PER_MINUTE = 240;

function readingTime(words: number): string {
  const minutes = Math.max(1, Math.round(words / WORDS_PER_MINUTE));
  return minutes < 90 ? `${minutes} min` : `${Math.round(minutes / 60)} hours`;
}
