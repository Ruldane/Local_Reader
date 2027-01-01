/** The translation of the chapter on screen, growing as it is made, then of the next one. */
import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import type { Language } from "../../api/engine";
import type { BookDetails } from "../../api/types";
import { chapterAt } from "../../core/places";
import { nextChunk, type Translations } from "../../core/translation";
import { chapterChunks, translateChunk } from "./translateChunk";

const NOTHING: Translations = new Map();

/**
 * `target` is null when the reader wants the original. `block` is where the eyes are.
 * `version` changes when a better translation has arrived.
 */
export function useTranslation(
  details: BookDetails,
  target: Language | null,
  block: number,
  version: number,
) {
  const queries = useQueryClient();
  const [translations, setTranslations] = useState(NOTHING);
  const [problem, setProblem] = useState<unknown>(null);
  const here = useRef(block);
  here.current = block;
  const chapter = chapterAt(details.chapters, block).number;

  useEffect(() => {
    if (!target) return;
    let isOver = false;
    async function run(to: Language) {
      for (const number of [chapter, chapter + 1]) {
        if (!details.chapters[number]) return;
        const chunks = await chapterChunks(queries, details, number);
        const done = new Set<number>();
        while (!isOver) {
          const next = nextChunk(chunks, (chunk) => done.has(chunk.firstBlock), here.current);
          if (!next) break;
          const found = await translateChunk(queries, details.book.id, to, next);
          if (isOver) return;
          done.add(next.firstBlock);
          setTranslations((known) => new Map([...known, ...found]));
        }
      }
    }
    setProblem(null);
    run(target).catch((error: unknown) => !isOver && setProblem(error));
    return () => {
      isOver = true;
    };
  }, [queries, details, target, chapter, version]);

  return { translations: target ? translations : NOTHING, problem: target ? problem : null };
}
