/** Passages found across every book. */
import { useQuery } from "@tanstack/react-query";
import { useDeferredValue } from "react";
import { search } from "../../api/library";
import { Problem } from "../../design/controls";
import { bookPath, goTo } from "../../platform/navigation";
import { Excerpt } from "../search/Excerpt";
import styles from "./LibrarySearch.module.css";

export function LibrarySearch({ query }: { query: string }) {
  const settled = useDeferredValue(query);
  const hits = useQuery({ queryKey: ["search", settled], queryFn: () => search(settled) });
  if (hits.isError) return <Problem error={hits.error} />;
  if (!hits.data) return <p role="status">Searching</p>;
  return (
    <main className={styles.results}>
      <p role="status" className={styles.count}>
        {hits.data.length === 0
          ? `No passage matches “${settled}”. Try a single word.`
          : `${hits.data.length} ${hits.data.length === 1 ? "passage" : "passages"}, best first`}
      </p>
      <ol>
        {hits.data.map((hit) => (
          <li key={`${hit.book_id}:${hit.block}`}>
            <a
              href={bookPath(hit.book_id, hit.block)}
              onClick={(event) => {
                event.preventDefault();
                goTo(bookPath(hit.book_id, hit.block));
              }}
            >
              <span className={styles.source}>
                <strong>{hit.book_title}</strong> {hit.chapter_title}
              </span>
              <Excerpt text={hit.excerpt} />
            </a>
          </li>
        ))}
      </ol>
    </main>
  );
}
