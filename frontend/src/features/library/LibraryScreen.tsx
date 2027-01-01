/** The library: a pile of books, or a desk of documents. One at a time, never mixed. */
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { listBooks, listShelves } from "../../api/library";
import type { Space } from "../../api/types";
import { SPACES } from "../../core/spaces";
import { Button, Field, Problem } from "../../design/controls";
import { FromDrive } from "../drive/FromDrive";
import { SettingsDialog } from "../settings/SettingsDialog";
import { AddBooks, useAddBooks } from "./AddBooks";
import { Bench } from "./Bench";
import { BookCard } from "./BookCard";
import { EmptyDesk } from "./EmptyDesk";
import { LibrarySearch } from "./LibrarySearch";
import styles from "./LibraryScreen.module.css";
import { Pile } from "./Pile";
import { Sheets } from "./Sheets";
import { Shelves } from "./Shelves";
import { SpaceSwitch } from "./SpaceSwitch";
import { ThreadLegend } from "./ThreadLegend";

export function LibraryScreen({ space }: { space: Space }) {
  const words = SPACES[space];
  const books = useQuery({ queryKey: ["books"], queryFn: listBooks });
  const shelves = useQuery({ queryKey: ["shelves"], queryFn: listShelves });
  const adding = useAddBooks(space);
  const [query, setQuery] = useState("");
  const [shelfId, setShelfId] = useState<string | null>(null);
  const [openCard, setOpenCard] = useState<string | null>(null);

  const [showsSettings, setShowsSettings] = useState(false);

  const all = (books.data ?? []).filter((book) => book.space === space);
  const places = (shelves.data ?? []).filter((shelf) => shelf.space === space);
  const shelf = places.find((candidate) => candidate.id === shelfId);
  const shown = shelf ? all.filter((book) => shelf.book_ids.includes(book.id)) : all;
  const onCard = all.find((book) => book.id === openCard);
  const isSearching = query.trim().length >= 2;

  return (
    <div
      className={styles.screen}
      {...adding.dropTarget}
      data-dropping={adding.isDropping ? words.drop : undefined}
    >
      <header className={styles.header}>
        <h1 className={styles.name}>Local Reader</h1>
        <SpaceSwitch current={space} />
        <div className={styles.search} role="search">
          <Field
            label={words.search}
            hideLabel
            type="search"
            placeholder={words.search}
            value={query}
            onChange={(event) => setQuery(event.target.value)}
          />
        </div>
        <div className={styles.actions}>
          <Button look="plain" onClick={() => setShowsSettings(true)}>
            Settings
          </Button>
          <FromDrive space={space} />
          <AddBooks adding={adding} space={space} />
        </div>
      </header>

      {books.isError && <Problem error={books.error} />}
      {adding.problems.map((problem) => (
        <Problem key={problem} error={problem} />
      ))}

      {isSearching ? (
        <LibrarySearch query={query.trim()} space={space} />
      ) : (
        books.isSuccess && (
          <main className={space === "books" ? styles.workshop : undefined}>
            {space === "books" && <Bench book={all[0]} adding={adding} />}
            {all.length > 0 && (
              <section className={styles.pile} aria-label={words.list}>
                <Shelves space={space} shelves={places} current={shelfId} onChange={setShelfId} />
                {shown.length === 0 ? (
                  <p className={styles.emptyShelf}>{words.emptyShelf}</p>
                ) : space === "books" ? (
                  <Pile books={shown} onDetails={setOpenCard} />
                ) : (
                  <Sheets documents={shown} onDetails={setOpenCard} />
                )}
              </section>
            )}
            {all.length === 0 &&
              (space === "books" ? <ThreadLegend /> : <EmptyDesk adding={adding} />)}
          </main>
        )
      )}

      {showsSettings && <SettingsDialog onClose={() => setShowsSettings(false)} />}
      {onCard && (
        <BookCard
          key={onCard.id}
          book={onCard}
          shelves={places}
          onClose={() => setOpenCard(null)}
        />
      )}
    </div>
  );
}
