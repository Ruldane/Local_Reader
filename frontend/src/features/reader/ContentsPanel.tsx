/** The table of contents, with how much of each chapter is sewn. */
import type { Chapter, WordRange } from "../../api/types";
import { shareCovered } from "../../core/stitches";
import { SidePanel } from "../../design/SidePanel";
import styles from "./ContentsPanel.module.css";

interface Props {
  chapters: Chapter[];
  current: number;
  coverage: WordRange[];
  onGoTo(block: number): void;
  onClose(): void;
}

export function ContentsPanel({ chapters, current, coverage, onGoTo, onClose }: Props) {
  return (
    <SidePanel title="Contents" onClose={onClose}>
      <ol>
        {chapters.map((chapter) => {
          const read = Math.round(shareOf(chapter, coverage) * 100);
          return (
            <li key={chapter.number}>
              <button
                type="button"
                className={styles.chapter}
                aria-current={chapter.number === current ? "location" : undefined}
                onClick={() => onGoTo(chapter.first_block)}
              >
                <span>{chapter.title}</span>
                {read > 0 && <span className={styles.read}>{read}%</span>}
              </button>
            </li>
          );
        })}
      </ol>
    </SidePanel>
  );
}

function shareOf(chapter: Chapter, coverage: WordRange[]): number {
  const last = chapter.first_word + chapter.word_count;
  const inside = coverage
    .filter((range) => range.last_word > chapter.first_word && range.first_word < last)
    .map((range) => ({
      ...range,
      first_word: Math.max(range.first_word, chapter.first_word) - chapter.first_word,
      last_word: Math.min(range.last_word, last) - chapter.first_word,
    }));
  return shareCovered(chapter.word_count, inside);
}
