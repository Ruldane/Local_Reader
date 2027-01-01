/** The text selected in the book, as a span that does not depend on the screen. */
import { type RefObject, useEffect, useState } from "react";
import type { Span } from "../../api/types";
import { spanOfRange } from "../reader/domPlaces";

export interface Selected {
  span: Span;
  text: string;
  box: DOMRect;
}

const SETTLE = 160;

export function useSelection(root: RefObject<HTMLElement | null>) {
  const [selected, setSelected] = useState<Selected | null>(null);

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout> | undefined;
    let isPressed = false;
    const read = () => {
      clearTimeout(timer);
      if (isPressed) return;
      timer = setTimeout(() => {
        const next = readSelection(root.current);
        // A click on the toolbar reads the same words again, which must change nothing.
        setSelected((known) => (known && next && isSame(known, next) ? known : next));
      }, SETTLE);
    };
    const press = () => {
      isPressed = true;
    };
    const release = () => {
      isPressed = false;
      read();
    };
    document.addEventListener("selectionchange", read);
    addEventListener("pointerdown", press);
    addEventListener("pointerup", release);
    addEventListener("pointercancel", release);
    addEventListener("resize", read);
    return () => {
      clearTimeout(timer);
      document.removeEventListener("selectionchange", read);
      removeEventListener("pointerdown", press);
      removeEventListener("pointerup", release);
      removeEventListener("pointercancel", release);
      removeEventListener("resize", read);
    };
  }, [root]);

  const clear = () => {
    getSelection()?.removeAllRanges();
    setSelected(null);
  };
  return { selected, clear };
}

function isSame(a: Selected, b: Selected): boolean {
  const words = (s: Selected) => JSON.stringify([s.span, s.text, s.box]);
  return words(a) === words(b);
}

function readSelection(root: HTMLElement | null): Selected | null {
  const selection = getSelection();
  if (!root || !selection || selection.isCollapsed || selection.rangeCount === 0) return null;
  const range = selection.getRangeAt(0);
  if (!range.intersectsNode(root) || !selection.toString().trim()) return null;
  const span = spanOfRange(root, range);
  const visible = root.getBoundingClientRect();
  const box = [...range.getClientRects()].find(
    (rect) => rect.width > 0 && rect.left >= visible.left - 1 && rect.right <= visible.right + 1,
  );
  return span && box ? { span, text: selection.toString(), box } : null;
}
