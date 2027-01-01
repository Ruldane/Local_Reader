/** Turning pages with the keyboard or a swipe. */
import { type PointerEvent, useEffect, useRef } from "react";

type Turn = (direction: -1 | 1) => void;

const KEYS: Record<string, -1 | 1> = {
  ArrowLeft: -1,
  PageUp: -1,
  ArrowRight: 1,
  PageDown: 1,
  " ": 1,
};
const SWIPE = 60;

export function usePageKeys(turn: Turn) {
  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const direction = KEYS[event.key];
      if (!direction || event.ctrlKey || event.metaKey || event.altKey) return;
      if (event.key !== " " && event.shiftKey) return; // shift with arrows extends a selection
      if (isTyping(event.target) || (event.key === " " && isPressable(event.target))) return;
      event.preventDefault();
      turn(event.key === " " && event.shiftKey ? -1 : direction);
    }
    addEventListener("keydown", onKey);
    return () => removeEventListener("keydown", onKey);
  }, [turn]);

  const start = useRef<{ x: number; y: number } | null>(null);
  return {
    onPointerDown(event: PointerEvent) {
      start.current = event.pointerType === "touch" ? { x: event.clientX, y: event.clientY } : null;
    },
    onPointerUp(event: PointerEvent) {
      const from = start.current;
      start.current = null;
      if (!from || !getSelection()?.isCollapsed) return;
      const across = event.clientX - from.x;
      if (Math.abs(across) > SWIPE && Math.abs(across) > 2 * Math.abs(event.clientY - from.y)) {
        turn(across < 0 ? 1 : -1);
      }
    },
  };
}

const TYPING = "textarea, select, dialog, [role='toolbar'], input:not([type='checkbox'])";

/** True when letters and arrows belong to a control rather than to the book. */
export function isTyping(target: EventTarget | null): boolean {
  return target instanceof HTMLElement && target.closest(TYPING) !== null;
}

/** The space bar presses these, so it must not turn the page. */
function isPressable(target: EventTarget | null): boolean {
  return target instanceof HTMLElement && target.closest("button, a, input, summary") !== null;
}
