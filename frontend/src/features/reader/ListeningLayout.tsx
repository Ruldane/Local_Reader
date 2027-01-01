/** Only the sentence being spoken, with one before and one after. */
import { useEffect } from "react";
import type { Anchor } from "../../api/types";
import { chapterAt, compare } from "../../core/places";
import { type Sentence, sentencesOf } from "../../core/sentences";
import type { Decorations } from "./BlockView";
import type { LayoutProps } from "./layout";
import styles from "./ListeningLayout.module.css";
import { useChapter } from "./useChapter";

interface Props extends LayoutProps {
  /** Where the voice stopped last time, if it ever spoke. */
  voicePlace: Anchor | null;
  onListenFrom(sentence: Sentence): void;
}

export function ListeningLayout(props: Props) {
  const { details, command, decorations, voicePlace, onShown, onListenFrom } = props;
  const { spoken } = decorations;
  const place = spoken
    ? { block: spoken.block, offset: spoken.start }
    : (voicePlace ?? command.anchor);
  const chapter = chapterAt(details.chapters, place.block);
  const { data: blocks } = useChapter(details.book.id, chapter.number);

  // The eyes do not move in this layout. An empty passage keeps the reading clock still.
  useEffect(() => onShown(command.anchor, command.anchor, false), [command, onShown]);

  const sentences = blocks?.flatMap((block) => sentencesOf(block, details.book.language)) ?? [];
  const index = Math.max(
    0,
    sentences.findIndex((s) => compare({ block: s.block, offset: s.end }, place) > 0),
  );
  const around = [-1, 0, 1].map((step) => ({ step, sentence: sentences[index + step] }));
  return (
    <div className={styles.stage} lang={details.book.language}>
      <p className={styles.chapter}>{chapter.title}</p>
      {around.map(({ step, sentence }) =>
        sentence ? (
          <button
            key={`${sentence.block}:${sentence.start}`}
            type="button"
            className={styles.sentence}
            data-now={step === 0}
            aria-current={step === 0}
            onClick={() => onListenFrom(sentence)}
          >
            <Said sentence={sentence} decorations={decorations} />
          </button>
        ) : (
          <span key={step} />
        ),
      )}
    </div>
  );
}

function Said({ sentence, decorations }: { sentence: Sentence; decorations: Decorations }) {
  const { text, target, translations } = decorations;
  const translated = translations.get(sentence.block)?.find((s) => s.start === sentence.start);
  if (text === "original" || !translated) return sentence.text;
  if (text === "translated") return <span lang={target}>{translated.text}</span>;
  return (
    <>
      {sentence.text}
      <span className={styles.translation} lang={target}>
        {translated.text}
      </span>
    </>
  );
}
