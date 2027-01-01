/** One continuous column. Chapters are added below as the reader approaches them. */
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import type { Anchor, Chapter } from "../../api/types";
import { chapterAt, compare } from "../../core/places";
import { Button, Problem } from "../../design/controls";
import { BlockView, type Decorations } from "./BlockView";
import { firstPlaceAfter, rectAt } from "./domPlaces";
import { END_OF_BLOCK, type LayoutProps } from "./layout";
import styles from "./ScrollLayout.module.css";
import { useChapter } from "./useChapter";

const IDLE = 250;
const READING_LINE = 24; // pixels below the top edge
const LOAD_AHEAD = 1_200;

export function ScrollLayout({ details, command, decorations, onShown, onGoTo }: LayoutProps) {
  const scroller = useRef<HTMLDivElement>(null);
  const first = chapterAt(details.chapters, command.anchor.block);
  const [range, setRange] = useState({ key: command.key, from: first.number, to: first.number });
  const position = useRef<{ target: Anchor | null; start: Anchor }>({
    target: command.anchor,
    start: command.anchor,
  });

  // A command inside the loaded chapters only scrolls. Elsewhere, the column starts again.
  if (range.key !== command.key) {
    const isLoaded = first.number >= range.from && first.number <= range.to;
    setRange({
      key: command.key,
      from: isLoaded ? range.from : first.number,
      to: isLoaded ? range.to : first.number,
    });
  }

  const report = useCallback(
    (turned: boolean) => {
      const root = scroller.current;
      if (!root) return;
      const box = root.getBoundingClientRect();
      const top = firstPlaceAfter(root, (rect) => rect.bottom < box.top + READING_LINE);
      const bottom = firstPlaceAfter(root, (rect) => rect.bottom <= box.bottom);
      if (!top) return;
      position.current.start = top;
      const last = details.chapters[range.to]!;
      onShown(top, bottom ?? { block: last.last_block, offset: 0 }, turned);
    },
    [details.chapters, onShown, range.to],
  );

  /** Go to the commanded place once its text is there. */
  const settle = useCallback(() => {
    const root = scroller.current;
    const { target } = position.current;
    if (!root || !target) return;
    const rect = rectAt(root, target);
    if (!rect) return;
    position.current.target = null;
    position.current.start = target;
    root.scrollTop += rect.top - root.getBoundingClientRect().top - READING_LINE - 8;
    requestAnimationFrame(() => report(false));
  }, [report]);

  useLayoutEffect(() => {
    position.current.target = command.anchor;
    settle();
  }, [command, settle]);

  useEffect(() => {
    const root = scroller.current!;
    let idle: ReturnType<typeof setTimeout> | undefined;
    let seenBlock = position.current.start.block;
    let isReader = false;
    const byReader = () => {
      isReader = true;
    };
    function onScroll() {
      if (!isReader) return;
      const box = root.getBoundingClientRect();
      const top = firstPlaceAfter(root, (rect) => rect.bottom < box.top + READING_LINE);
      if (top && top.block !== seenBlock) {
        seenBlock = top.block;
        report(true);
      }
      clearTimeout(idle);
      idle = setTimeout(() => {
        if (top && compare(top, position.current.start) !== 0) report(true);
      }, IDLE);
      if (root.scrollHeight - root.scrollTop - root.clientHeight < LOAD_AHEAD) {
        setRange((r) => ({ ...r, to: Math.min(details.chapters.length - 1, r.to + 1) }));
      }
    }
    const inputs = ["wheel", "touchmove", "keydown", "pointerdown"] as const;
    for (const name of inputs) root.addEventListener(name, byReader, { passive: true });
    root.addEventListener("scroll", onScroll, { passive: true });
    root.focus({ preventScroll: true });
    return () => {
      clearTimeout(idle);
      for (const name of inputs) root.removeEventListener(name, byReader);
      root.removeEventListener("scroll", onScroll);
    };
  }, [details.chapters.length, report]);

  const previous = details.chapters[range.from - 1];
  const shown = details.chapters.slice(range.from, range.to + 1);
  const next = details.chapters[range.to + 1];
  return (
    <div
      ref={scroller}
      className={styles.scroller}
      tabIndex={0}
      role="region"
      aria-label="Book text"
    >
      <div className={styles.column} lang={details.book.language}>
        {previous && (
          <Button
            look="plain"
            onClick={() => onGoTo({ block: previous.last_block, offset: END_OF_BLOCK })}
          >
            Back to {previous.title}
          </Button>
        )}
        {shown.map((chapter) => (
          <ChapterText
            key={chapter.number}
            book={details.book.id}
            chapter={chapter}
            decorations={decorations}
            onReady={settle}
          />
        ))}
        {next && (
          <Button look="plain" onClick={() => setRange((r) => ({ ...r, to: r.to + 1 }))}>
            Continue with {next.title}
          </Button>
        )}
      </div>
    </div>
  );
}

interface ChapterTextProps {
  book: string;
  chapter: Chapter;
  decorations: Decorations;
  onReady(): void;
}

function ChapterText({ book, chapter, decorations, onReady }: ChapterTextProps) {
  const text = useChapter(book, chapter.number);
  useLayoutEffect(() => {
    if (text.data) onReady();
  }, [text.data, onReady]);
  if (text.isError) return <Problem error={text.error} />;
  return (
    <section className={styles.chapter} aria-label={chapter.title}>
      {text.data?.map((block) => (
        <BlockView key={block.number} book={book} block={block} decorations={decorations} />
      ))}
    </section>
  );
}
