/** The narrator of an open book, connected to this PC's voices. */
import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import type { Anchor, BookDetails, Span } from "../../api/types";
import { type NarrationState, Narrator, type SpeechSettings } from "../../core/narrator";
import { deviceSpeech } from "../../platform/speech";
import { sentenceSource } from "./sentenceSource";

interface Options {
  details: BookDetails;
  settings: SpeechSettings;
  savedPlace: Anchor | null;
  onPlace(place: Anchor): void;
  onSpoken(span: Span, seconds: number): void;
}

export interface Narration extends NarrationState {
  narrator: Narrator;
  isActive: boolean;
}

export function useNarration({ details, settings, savedPlace, ...events }: Options): Narration {
  const queries = useQueryClient();
  const listeners = useRef(events);
  listeners.current = events;

  const [state, setState] = useState<NarrationState>({
    status: savedPlace ? "paused" : "silent",
    sentence: null,
    place: savedPlace,
    previewing: false,
  });
  const [narrator] = useState(
    () =>
      new Narrator(
        deviceSpeech(details.book.language),
        sentenceSource(queries, details),
        {
          onState: setState,
          onPlace: (place) => listeners.current.onPlace(place),
          onSpoken: (span, seconds) => listeners.current.onSpoken(span, seconds),
        },
        settings,
        savedPlace,
      ),
  );

  const { voice, rate } = settings;
  useEffect(() => narrator.change({ voice, rate }), [narrator, voice, rate]);

  useEffect(() => {
    const stop = () => narrator.stop();
    addEventListener("pagehide", stop);
    return () => {
      removeEventListener("pagehide", stop);
      stop();
    };
  }, [narrator]);

  const isActive = state.status === "playing" || state.status === "loading";
  return { ...state, narrator, isActive };
}
