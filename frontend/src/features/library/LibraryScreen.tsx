/** The pile of books, and the one on the bench. */
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { listBooks, listShelves } from "../../api/library";
import { Button, Field, Problem } from "../../design/controls";
import { SettingsDialog } from "../settings/SettingsDialog";
import { AddBooks, useAddBooks } from "./AddBooks";
import { Bench } from "./Bench";
import { BookCard } from "./BookCard";
import { LibrarySearch } from "./LibrarySearch";
import styles from "./LibraryScreen.module.css";
import { Pile } from "./Pile";
import { Shelves } from "./Shelves";
import { ThreadLegend } from "./ThreadLegend";

export function LibraryScreen() {
  const books = useQuery({ queryKey: ["books"], queryFn: listBooks });
  const shelves = useQuery({ queryKey: ["shelves"], queryFn: listShelves });
  const adding = useAddBooks();
  const [query, setQuery] = useState("");
  const [shelfId, setShelfId] = useState<string | null>(null);
  const [openCard, setOpenCard] = useState<string | null>(null);

  const [showsSettings, setShowsSettings] = useState(false);

  const all = books.data ?? [];
  const shelf = shelves.data?.find((candidate) => candidate.id === shelfId);
  const shown = shelf ? all.filter((book) => shelf.book_ids.includes(book.id)) : all;
  const onCard = all.find((book) => book.id === openCard);
  const isSearching = query.trim().length >= 2;

  return (
    <div className={styles.screen} {...adding.dropTarget} data-dropping={adding.isDropping}>
      <header className={styles.header}>
        <h1 className={styles.name}>Local Reader</h1>
        <div className={styles.search} role="search">
          <Field
            label="Search inside your books"
            hideLabel
            type="search"
            placeholder="Search inside your books"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </div>
        <div className={styles.actions}>
          <Button look="plain" onClick={() => setShowsSettings(true)}>
            Settings
          </Button>
          <AddBooks adding={adding} />
        </div>
      </header>

      {books.isError && <Problem error={books.error} />}
      {adding.problems.map((problem) => (
        <Problem key={problem} error={problem} />
      ))}

      {isSearching ? (
        <LibrarySearch query={query.trim()} />
      ) : (
        books.isSuccess && (
          <main className={styles.workshop}>
            <Bench book={all[0]} adding={adding} />
            {all.length === 0 ? (
              <ThreadLegend />
            ) : (
              <section className={styles.pile} aria-label="Your books">
                <Shelves shelves={shelves.data ?? []} current={shelfId} onChange={setShelfId} />
                <Pile books={shown} onDetails={setOpenCard} />
              </section>
            )}
          </main>
        )
      )}

      {showsSettings && <SettingsDialog onClose={() => setShowsSettings(false)} />}
      {onCard && (
        <BookCard
          key={onCard.id}
          book={onCard}
          shelves={shelves.data ?? []}
          onClose={() => setOpenCard(null)}
        />
      )}
    </div>
  );
}
