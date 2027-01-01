/** Having this chapter, or the whole book, translated by the writer chosen in Settings. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import type { Language } from "../../api/engine";
import type { BookDetails, Chapter, WritingRequest } from "../../api/types";
import { askTranslation, cancelRequest } from "../../api/writing";
import { isOpen, price } from "../../core/writers";
import { Button, Problem } from "../../design/controls";
import { chapterChunks } from "../translation/translateChunk";
import { RequestStatus } from "./RequestStatus";
import { useOptions, useWriter } from "./useOptions";
import styles from "./writing.module.css";

interface Props {
  details: BookDetails;
  chapter: number;
  target: Language;
  requests: WritingRequest[];
}

const CHARACTERS_PER_WORD = 6;

export function ChapterTranslation({ details, chapter, target, requests }: Props) {
  const queries = useQueryClient();
  const writer = useWriter("translate_with");
  const options = useOptions();
  const nameOf = (id?: string) => options?.writers.find((known) => known.id === id)?.name;
  const [isWholeBook, setIsWholeBook] = useState(false);
  const { book, chapters } = details;
  const asked = requests.filter((r) => r.chapter !== null && r.target === target);
  const here = asked.find((request) => request.chapter === chapter);
  const open = asked.filter(isOpen);
  const doneBy = ({ number }: Chapter) =>
    asked.find((r) => r.chapter === number && r.state === "done")?.writer;
  /** Chapters another writer already did are left alone, so that nothing is paid twice. */
  const left = chapters.filter((c) => c.word_count > 0 && !doneBy(c));

  const refresh = () => queries.invalidateQueries({ queryKey: ["requests", book.id] });
  const asking = useMutation({
    mutationFn: async (wanted: Chapter[]) => {
      for (const { number } of wanted) {
        if (open.some((request) => request.chapter === number)) continue;
        const chunks = await chapterChunks(queries, details, number);
        const sentences = chunks.flatMap((chunk) => chunk.sentences.map(({ text }) => text));
        if (sentences.length) await askTranslation(book.id, number, target, sentences);
      }
    },
    onSettled: refresh,
  });
  const stopping = useMutation({
    mutationFn: () => Promise.all(open.map((request) => cancelRequest(request.id))),
    onSettled: refresh,
  });

  if (!writer && !open.length) return null;
  const words = (wanted: Chapter[]) => wanted.reduce((sum, c) => sum + c.word_count, 0);
  const cost = (wanted: Chapter[]) =>
    writer?.service === "agent"
      ? "in your subscription"
      : price((words(wanted) * CHARACTERS_PER_WORD * (writer?.translation_price ?? 0)) / 1_000_000);
  const current = chapters[chapter]!;
  const author = nameOf(doneBy(current));
  return (
    <div className={styles.card}>
      {here && <RequestStatus request={here} what="this chapter" />}
      {open.some((request) => request !== here) && (
        <div className={styles.status}>
          <p>
            {open.length === 1
              ? "1 chapter is on its way."
              : `${open.length} chapters are on their way.`}
          </p>
          <Button look="plain" disabled={stopping.isPending} onClick={() => stopping.mutate()}>
            Stop
          </Button>
        </div>
      )}
      {writer && !open.length && (
        <>
          <p>
            {author
              ? `This chapter is translated by ${author}.`
              : `${writer.name} translates more carefully than this PC.`}{" "}
            Each chapter is kept for good once translated.
          </p>
          <div className={styles.actions}>
            {author !== writer.name && current.word_count > 0 && (
              <Button disabled={asking.isPending} onClick={() => asking.mutate([current])}>
                {author ? `Again with ${writer.name}` : "This chapter"}, {cost([current])}
              </Button>
            )}
            {left.length > 1 && !isWholeBook && (
              <Button look="plain" onClick={() => setIsWholeBook(true)}>
                The whole book
              </Button>
            )}
          </div>
          {isWholeBook && left.length > 1 && (
            <div className={styles.confirm}>
              <p>
                {left.length} chapters, {words(left).toLocaleString("en")} words, {cost(left)}.
                {writer.service === "agent" && " A long book can use up your limit for hours."}
              </p>
              <div className={styles.actions}>
                <Button
                  look="primary"
                  disabled={asking.isPending}
                  onClick={() => asking.mutate(left, { onSuccess: () => setIsWholeBook(false) })}
                >
                  Translate them all
                </Button>
                <Button look="plain" onClick={() => setIsWholeBook(false)}>
                  Not now
                </Button>
              </div>
            </div>
          )}
        </>
      )}
      {asking.isError && <Problem error={asking.error} />}
    </div>
  );
}
