/** What can be done with selected words. Tab enters it, Escape leaves it. */
import { type ReactNode, useEffect, useLayoutEffect, useRef, useState } from "react";
import type { HighlightColor } from "../../api/types";
import { Button } from "../../design/controls";
import styles from "./SelectionToolbar.module.css";
import { COLORS } from "./useHighlights";
import type { Selected } from "./useSelection";

interface Props {
  selected: Selected;
  canListen: boolean;
  onHighlight(color: HighlightColor): void;
  onNote(): void;
  /** Put the passage in the next note, as it is. */
  onSend(): void;
  onListen(): void;
  onReadFromHere(): void;
  /** What the Translate button opens. Without it there is no such button. */
  translation?: ReactNode;
  onClose(): void;
}

const GAP = 12;

export function SelectionToolbar(props: Props) {
  const { selected, canListen, translation } = props;
  const { onHighlight, onNote, onSend, onListen, onReadFromHere, onClose } = props;
  const bar = useRef<HTMLDivElement>(null);
  const [place, setPlace] = useState({ left: 0, top: 0 });
  const [copied, setCopied] = useState(false);
  const [translates, setTranslates] = useState(false);

  useEffect(() => {
    setCopied(false);
    setTranslates(false);
  }, [selected.text]);

  useLayoutEffect(() => {
    const { box } = selected;
    function settle() {
      const { width, height } = bar.current!.getBoundingClientRect();
      const above = box.top - height - GAP;
      const left = box.left + box.width / 2 - width / 2;
      setPlace({
        left: Math.min(Math.max(GAP, left), innerWidth - width - GAP),
        top: above > GAP ? above : Math.min(box.bottom + GAP, innerHeight - height - GAP),
      });
    }
    settle();
    const observer = new ResizeObserver(settle); // a translation makes it taller
    observer.observe(bar.current!);
    return () => observer.disconnect();
  }, [selected]);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") onClose();
      if (event.key === "Tab" && !bar.current?.contains(document.activeElement)) {
        event.preventDefault();
        bar.current?.querySelector("button")?.focus();
      }
    }
    addEventListener("keydown", onKey);
    return () => removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div
      ref={bar}
      className={styles.toolbar}
      role="toolbar"
      aria-label="Selected text"
      style={place}
      // Pressing a tool must not drop the selection it works on.
      onPointerDown={(event) => event.preventDefault()}
    >
      <div className={styles.tools}>
        {COLORS.map((color) => (
          <button
            key={color}
            type="button"
            className={styles.color}
            data-color={color}
            onClick={() => onHighlight(color)}
            aria-label={`Highlight in ${color}`}
            title={`Highlight in ${color}`}
          >
            Aa
          </button>
        ))}
        <Button look="plain" onClick={onNote}>
          Note
        </Button>
        <Button look="plain" onClick={onSend}>
          Send to my notes
        </Button>
        <Button
          look="plain"
          onClick={() =>
            void navigator.clipboard.writeText(selected.text).then(() => setCopied(true))
          }
        >
          {copied ? "Copied" : "Copy"}
        </Button>
        {canListen && (
          <>
            <Button look="plain" onClick={onListen}>
              Listen
            </Button>
            <Button look="plain" onClick={onReadFromHere}>
              Read from here
            </Button>
          </>
        )}
        {translation && (
          <Button
            look="plain"
            aria-expanded={translates}
            onClick={() => setTranslates(!translates)}
          >
            Translate
          </Button>
        )}
      </div>
      {translates && translation}
    </div>
  );
}
