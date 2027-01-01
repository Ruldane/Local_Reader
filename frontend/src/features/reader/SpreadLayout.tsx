/** The open book: two facing pages on wide screens, one on narrow ones. */
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import type { Block } from "../../api/types";
import { chapterAt, lengthOf } from "../../core/places";
import { Problem } from "../../design/controls";
import { BlockView } from "./BlockView";
import { type Before, firstPlaceAfter, rectAt } from "./domPlaces";
import { END_OF_BLOCK, lastPlaceOf, type LayoutProps } from "./layout";
import styles from "./SpreadLayout.module.css";
import { useChapter } from "./useChapter";
import { usePageKeys } from "./usePageKeys";

export function SpreadLayout(props: LayoutProps) {
  const { details, command } = props;
  const chapter = chapterAt(details.chapters, command.anchor.block);
  const text = useChapter(details.book.id, chapter.number);
  if (text.isError) return <Problem error={text.error} />;
  if (!text.data) return <div className={styles.window} />;
  return (
    <Pages key={chapter.number} {...props} blocks={text.data} chapterNumber={chapter.number} />
  );
}

interface PagesProps extends LayoutProps {
  blocks: Block[];
  chapterNumber: number;
}

function Pages(props: PagesProps) {
  const { blocks, chapterNumber, command, decorations, details, onGoTo, onShown } = props;
  const view = useRef<HTMLDivElement>(null);
  const columns = useRef<HTMLDivElement>(null);
  const [page, setPage] = useState(0);
  const [pageCount, setPageCount] = useState(1);
  const current = useRef({ page: 0, anchor: command.anchor });

  /** Distance from one page, or pair of pages, to the next. */
  const step = useCallback(
    () => view.current!.getBoundingClientRect().width + gapOf(columns.current!),
    [],
  );

  const show = useCallback(
    (next: number, turned: boolean) => {
      const root = columns.current!;
      const origin = root.getBoundingClientRect().left;
      const startsBefore =
        (index: number): Before =>
        (rect) =>
          rect.left - origin < index * step() - 2;
      const last = blocks.at(-1)!;
      const end = lastPlaceOf(last, lengthOf(last.text));
      const start = firstPlaceAfter(root, startsBefore(next)) ?? end;
      current.current = { page: next, anchor: turned ? start : current.current.anchor };
      setPage(next);
      onShown(start, firstPlaceAfter(root, startsBefore(next + 1)) ?? end, turned);
    },
    [blocks, onShown, step],
  );

  /** Count the pages again and stay on the same words. */
  const settle = useCallback(() => {
    const root = columns.current;
    if (!root) return; // the book is being closed
    const size = step();
    const count = Math.max(1, Math.ceil((root.scrollWidth + gapOf(root)) / size - 0.01));
    setPageCount(count);
    const rect = rectAt(root, current.current.anchor);
    const left = rect ? rect.left - root.getBoundingClientRect().left : 0;
    show(Math.min(count - 1, Math.max(0, Math.floor((left + 2) / size))), false);
  }, [show, step]);

  useLayoutEffect(() => {
    current.current.anchor = command.anchor;
    settle();
  }, [command, settle]);

  // Translated text arrives little by little, and changes where pages end.
  const { text, translations } = decorations;
  const translatedCount = blocks.filter((block) => translations.has(block.number)).length;
  const isFirstLook = useRef(true);
  useLayoutEffect(() => {
    if (!isFirstLook.current) settle();
    isFirstLook.current = false;
  }, [text, translatedCount, settle]);

  useEffect(() => {
    const observer = new ResizeObserver(() => settle());
    observer.observe(view.current!);
    const images = [...columns.current!.querySelectorAll("img")];
    for (const image of images) image.addEventListener("load", settle);
    void document.fonts.ready.then(() => columns.current && settle());
    return () => {
      observer.disconnect();
      for (const image of images) image.removeEventListener("load", settle);
    };
  }, [settle]);

  const turn = useCallback(
    (direction: -1 | 1) => {
      const next = current.current.page + direction;
      if (next >= 0 && next < pageCount) {
        show(next, true);
        return;
      }
      const other = details.chapters[chapterNumber + direction];
      if (!other) return;
      onGoTo(
        direction > 0
          ? { block: other.first_block, offset: 0 }
          : { block: other.last_block, offset: END_OF_BLOCK },
      );
    },
    [chapterNumber, details.chapters, onGoTo, pageCount, show],
  );
  const swipe = usePageKeys(turn);

  const isFirst = page === 0 && chapterNumber === 0;
  const isLast = page === pageCount - 1 && chapterNumber === details.chapters.length - 1;
  return (
    <div className={styles.book} {...swipe}>
      <button
        type="button"
        className={styles.turn}
        disabled={isFirst}
        onClick={() => turn(-1)}
        aria-label="Previous page"
      >
        <Arrow />
      </button>
      <div className={styles.sheets}>
        <div ref={view} className={styles.window}>
          <div
            ref={columns}
            className={styles.columns}
            lang={details.book.language}
            style={{ "--page": page } as React.CSSProperties}
          >
            {blocks.map((block) => (
              <BlockView
                key={block.number}
                book={details.book.id}
                block={block}
                decorations={decorations}
              />
            ))}
          </div>
        </div>
        <p className={styles.folio}>
          Page {page + 1} of {pageCount} in this chapter
        </p>
      </div>
      <button
        type="button"
        className={styles.turn}
        disabled={isLast}
        onClick={() => turn(1)}
        aria-label="Next page"
      >
        <Arrow forward />
      </button>
    </div>
  );
}

const gapOf = (columns: HTMLElement) => Number.parseFloat(getComputedStyle(columns).columnGap);

function Arrow({ forward }: { forward?: boolean }) {
  return (
    <svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true">
      <path
        d={forward ? "M9 4l7 8-7 8" : "M15 4l-7 8 7 8"}
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
      />
    </svg>
  );
}
