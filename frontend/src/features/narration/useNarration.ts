/** The narrator of an open book, in its language or in translation. */
import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import type { Language } from "../../api/engine";
import type { Anchor, BookDetails, Span } from "../../api/types";
import { type NarrationState, Narrator, type SpeechSettings } from "../../core/narrator";
import { speech } from "../../platform/voices";
import { translatedText } from "../translation/translateChunk";
import { sentenceSource } from "./sentenceSource";

interface Options {
  details: BookDetails;
  settings: Omit<SpeechSettings, "language">;
  /** The language to listen to, or null for the one of the book. */
  translateTo: Language | null;
  savedPlace: Anchor | null;
  onPlace(place: Anchor): void;
  onSpoken(span: Span, seconds: number): void;
}

export interface Narration extends NarrationState {
  narrator: Narrator;
  isActive: boolean;
}

export function useNarration(options: Options): Narration {
  const { details, translateTo, savedPlace, ...events } = options;
  const { voice, rate } = options.settings;
  const language = translateTo ?? details.book.language;
  const queries = useQueryClient();
  const listeners = useRef(events);
  listeners.current = events;
  const target = useRef(translateTo);
  target.current = translateTo;

  const [state, setState] = useState<NarrationState>({
    status: savedPlace ? "paused" : "silent",
    sentence: null,
    place: savedPlace,
    previewing: false,
  });
  const [narrator] = useState(
    () =>
      new Narrator(
        speech(),
        sentenceSource(
          queries,
          details,
          (sentence) =>
            target.current && translatedText(queries, details, target.current, sentence),
        ),
        {
          onState: setState,
          onPlace: (place) => listeners.current.onPlace(place),
          onSpoken: (span, seconds) => listeners.current.onSpoken(span, seconds),
        },
        { voice, rate, language },
        savedPlace,
      ),
  );

  useEffect(() => narrator.change({ voice, rate, language }), [narrator, voice, rate, language]);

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
