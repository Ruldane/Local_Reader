/** Find words in the open book. Results stay in reading order. */
import { useQuery } from "@tanstack/react-query";
import { useDeferredValue, useState } from "react";
import { search } from "../../api/library";
import { Field, Problem } from "../../design/controls";
import { SidePanel } from "../../design/SidePanel";
import { Excerpt } from "./Excerpt";
import styles from "./SearchPanel.module.css";

interface Props {
  book: string;
  onGoTo(block: number): void;
  onClose(): void;
}

export function SearchPanel({ book, onGoTo, onClose }: Props) {
  const [query, setQuery] = useState("");
  const settled = useDeferredValue(query.trim());
  const hits = useQuery({
    queryKey: ["search", settled, book],
    queryFn: () => search(settled, { book }),
    enabled: settled.length >= 2,
  });
  return (
    <SidePanel title="Search" onClose={onClose}>
      <Field
        label="Words in this book"
        type="search"
        value={query}
        autoFocus
        onChange={(event) => setQuery(event.target.value)}
      />
      {hits.isError && <Problem error={hits.error} />}
      <p role="status" className={styles.count}>
        {hits.data &&
          (hits.data.length
            ? `${hits.data.length} ${hits.data.length === 1 ? "passage" : "passages"}`
            : "No passage matches. Try a single word.")}
      </p>
      <ol>
        {hits.data?.map((hit) => (
          <li key={hit.block}>
            <button type="button" className={styles.hit} onClick={() => onGoTo(hit.block)}>
              <span>{hit.chapter_title}</span>
              <Excerpt text={hit.excerpt} />
            </button>
          </li>
        ))}
      </ol>
    </SidePanel>
  );
}
