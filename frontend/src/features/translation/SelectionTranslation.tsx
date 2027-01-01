/** The translation of selected words, under the toolbar. The words stay selected in the book. */
import { useQuery } from "@tanstack/react-query";
import { translate } from "../../api/engine";
import { splitSentences } from "../../core/sentences";
import { Button, Problem } from "../../design/controls";
import { languageName, type Translator } from "../engine/useEngine";
import styles from "./SelectionTranslation.module.css";

interface Props {
  book: string;
  language: string;
  text: string;
  translator: Translator;
  onListen: ((text: string) => void) | null;
}

export function SelectionTranslation({ book, language, text, translator, onListen }: Props) {
  const { target } = translator;
  const made = useQuery({
    queryKey: ["selection", book, target, text],
    queryFn: async () => {
      const { sentences } = await translate(book, target, splitSentences(text, language));
      if (sentences.includes(null))
        throw new Error("Install the translation in Settings to translate a few words at a time.");
      return sentences.join(" ");
    },
    retry: false,
    staleTime: Number.POSITIVE_INFINITY,
  });
  return (
    <div className={styles.card} aria-live="polite">
      <p className={styles.original} lang={language}>
        {text}
      </p>
      {made.isPending && <p className={styles.waiting}>Translating</p>}
      {made.isError && <Problem error={made.error} />}
      {made.data && (
        <>
          <p className={styles.translation} lang={target}>
            {made.data}
          </p>
          {onListen && (
            <Button look="plain" onClick={() => onListen(made.data)}>
              Listen in {languageName(target)}
            </Button>
          )}
        </>
      )}
    </div>
  );
}
