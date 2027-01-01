/** The thread of the whole book, in the fold of the pages. Click it to move. */
import { useEffect, useRef, useState } from "react";
import type { Chapter, WordRange } from "../../api/types";
import { Thread } from "../../design/Thread";
import styles from "./Rail.module.css";

interface Props {
  wordCount: number;
  chapters: Chapter[];
  coverage: WordRange[];
  eyesAt: number | null;
  voiceAt: number | null;
  onGoToWord(word: number): void;
}

const STITCH = 15; // pixels

export function Rail({ wordCount, chapters, coverage, eyesAt, voiceAt, onGoToWord }: Props) {
  const rail = useRef<HTMLDivElement>(null);
  const [height, setHeight] = useState(0);
  const [hovered, setHovered] = useState<{ y: number; title: string } | null>(null);

  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => setHeight(entry!.contentRect.height));
    observer.observe(rail.current!);
    return () => observer.disconnect();
  }, []);

  const wordAt = (clientY: number) => {
    const box = rail.current!.getBoundingClientRect();
    return Math.round(Math.min(1, Math.max(0, (clientY - box.top) / box.height)) * wordCount);
  };
  const share = (word: number | null) => (word === null ? null : word / (wordCount || 1));

  return (
    // The Contents panel offers the same moves to keyboards and screen readers.
    <div
      ref={rail}
      className={styles.rail}
      aria-hidden="true"
      onClick={(event) => onGoToWord(wordAt(event.clientY))}
      onPointerMove={(event) => {
        const word = wordAt(event.clientY);
        const chapter = chapters.findLast((c) => c.first_word <= word);
        const y = event.clientY - rail.current!.getBoundingClientRect().top;
        setHovered(chapter ? { y, title: chapter.title } : null);
      }}
      onPointerLeave={() => setHovered(null)}
    >
      {height > 0 && (
        <Thread
          wordCount={wordCount}
          coverage={coverage}
          count={Math.max(8, Math.floor(height / STITCH))}
          direction="down"
          eyesAt={share(eyesAt)}
          voiceAt={share(voiceAt)}
        />
      )}
      {chapters.slice(1).map((chapter) => (
        <i
          key={chapter.number}
          className={styles.knot}
          style={{ top: `${(100 * chapter.first_word) / (wordCount || 1)}%` }}
        />
      ))}
      {hovered && (
        <span className={styles.label} style={{ top: hovered.y }}>
          {hovered.title}
        </span>
      )}
    </div>
  );
}
