/** Every highlight of the book, by chapter, with its note. */
import { useEffect, useRef } from "react";
import type { Anchor, Chapter, Highlight } from "../../api/types";
import { chapterAt } from "../../core/places";
import { Button, inputClass, Problem } from "../../design/controls";
import { SidePanel } from "../../design/SidePanel";
import styles from "./MarksPanel.module.css";
import { COLORS, type Highlights } from "./useHighlights";

interface Props {
  highlights: Highlights;
  chapters: Chapter[];
  /** The highlight to bring into view, and whether its note should take the keyboard. */
  focus: { id: string; writing: boolean } | null;
  onGoTo(place: Anchor): void;
  onClose(): void;
}

export function MarksPanel({ highlights, chapters, focus, onGoTo, onClose }: Props) {
  const byChapter = Map.groupBy(highlights.list, (h) => chapterAt(chapters, h.span.start.block));
  return (
    <SidePanel title="Marks" onClose={onClose}>
      {highlights.error && <Problem error={highlights.error} />}
      {highlights.list.length === 0 && (
        <p>Select any passage in the book, then pick a color or write a note. It will wait here.</p>
      )}
      {[...byChapter].map(([chapter, marks]) => (
        <section key={chapter.number} className={styles.chapter}>
          <h3>{chapter.title}</h3>
          <ul>
            {marks.map((mark) => (
              <Mark
                key={mark.id}
                mark={mark}
                highlights={highlights}
                focus={focus?.id === mark.id ? focus : null}
                onGoTo={onGoTo}
              />
            ))}
          </ul>
        </section>
      ))}
    </SidePanel>
  );
}

interface MarkProps {
  mark: Highlight;
  highlights: Highlights;
  focus: Props["focus"];
  onGoTo(place: Anchor): void;
}

function Mark({ mark, highlights, focus, onGoTo }: MarkProps) {
  const item = useRef<HTMLLIElement>(null);
  const note = useRef<HTMLTextAreaElement>(null);
  useEffect(() => {
    if (!focus) return;
    item.current?.scrollIntoView({ block: "center" });
    if (focus.writing) note.current?.focus();
  }, [focus]);

  return (
    <li ref={item} className={styles.mark} data-focused={!!focus}>
      <button type="button" className={styles.quote} onClick={() => onGoTo(mark.span.start)}>
        <span data-color={mark.color}>{mark.quote}</span>
      </button>
      <label>
        <span className="visually-hidden">Note on this passage</span>
        <textarea
          ref={note}
          className={inputClass}
          rows={2}
          placeholder="Write a note"
          defaultValue={mark.note}
          onBlur={(event) => {
            if (event.target.value.trim() !== mark.note) {
              highlights.change.mutate({ ...mark, note: event.target.value });
            }
          }}
        />
      </label>
      <div className={styles.tools}>
        {COLORS.map((color) => (
          <button
            key={color}
            type="button"
            className={styles.swatch}
            data-color={color}
            aria-label={`Change to ${color}`}
            aria-pressed={mark.color === color}
            onClick={() => highlights.change.mutate({ ...mark, color })}
          />
        ))}
        <Button look="plain" onClick={() => highlights.remove.mutate(mark.id)}>
          Remove
        </Button>
      </div>
    </li>
  );
}
