/** The card of one book: its details, its shelves, and the way out. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { moveBook, placeBook, removeBook, renameBook, takeBookOff } from "../../api/library";
import type { BookOnPile, Shelf } from "../../api/types";
import { otherSpace, SPACES } from "../../core/spaces";
import { Button, Field, Problem } from "../../design/controls";
import { Dialog } from "../../design/Dialog";
import styles from "./BookCard.module.css";
import { readingTime } from "./readingTime";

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

  const words = SPACES[book.space];
  const elsewhere = otherSpace(book.space);
  const moving = useMutation({
    mutationFn: () => moveBook(book.id, elsewhere),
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

  const problem = renaming.error ?? shelving.error ?? moving.error ?? removing.error;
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
          <legend>{book.space === "books" ? "Stands on" : "In the folders"}</legend>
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
            Remove this {words.one} with its bookmarks, highlights and notes? Your original file is
            not touched.
          </p>
          <Button look="danger" disabled={removing.isPending} onClick={() => removing.mutate()}>
            Remove {words.one}
          </Button>
          <Button look="plain" onClick={() => setConfirming(false)}>
            Keep it
          </Button>
        </div>
      ) : (
        <div className={styles.ways}>
          <Button look="plain" disabled={moving.isPending} onClick={() => moving.mutate()}>
            Move to {SPACES[elsewhere].name}
          </Button>
          <Button look="plain" className={styles.remove} onClick={() => setConfirming(true)}>
            Remove from the library
          </Button>
        </div>
      )}
    </Dialog>
  );
}
