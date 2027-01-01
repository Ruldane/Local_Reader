/** Where the eyes are: what was asked for, and what is on screen. */
import { useCallback, useEffect, useRef, useState } from "react";
import type { Anchor, Span } from "../../api/types";
import { orderedSpan } from "../../core/places";
import type { Command } from "./layout";

interface Options {
  start: Anchor;
  /** True when the book opens on a place the reader just chose. */
  startIsChosen: boolean;
  /** The reader moved: save this place. */
  onMoved(place: Anchor): void;
  /** A page is on screen, whatever the reason. */
  onShown(start: Anchor, end: Anchor): void;
}

export function usePlace({ start, startIsChosen, onMoved, onShown }: Options) {
  const [command, setCommand] = useState<Command>({ anchor: start, key: 0 });
  const [shown, setShown] = useState<Span | null>(null);
  const [place, setPlace] = useState(start);
  const isChosen = useRef(startIsChosen);
  const events = useRef({ onMoved, onShown });
  events.current = { onMoved, onShown };

  const goTo = useCallback((anchor: Anchor) => {
    isChosen.current = true;
    setCommand((known) => ({ anchor, key: known.key + 1 }));
  }, []);

  /** Restoring a page or changing a font also shows text, but only real moves are saved. */
  const report = useCallback((first: Anchor, end: Anchor, turned: boolean) => {
    setShown(orderedSpan(first, end));
    events.current.onShown(first, end);
    if (!turned && !isChosen.current) return;
    isChosen.current = false;
    setPlace(first);
    events.current.onMoved(first);
  }, []);

  useEffect(() => {
    if (location.search) history.replaceState(null, "", location.pathname);
  }, []);

  return { command, shown, place, goTo, report };
}
