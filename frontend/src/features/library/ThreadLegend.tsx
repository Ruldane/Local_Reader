/** Shown before the first book: what the two threads of a book will mean. */
import type { WordRange } from "../../api/types";
import { Thread } from "../../design/Thread";
import styles from "./ThreadLegend.module.css";

const EXAMPLES: { text: string; coverage: WordRange[]; eyesAt?: number; voiceAt?: number }[] = [
  { text: "Pages you have not read stay open.", coverage: [] },
  {
    text: "Pages you hear are sewn in blue.",
    coverage: [{ channel: "voice", first_word: 20, last_word: 75 }],
    voiceAt: 0.75,
  },
  {
    text: "Pages you read are sewn in red.",
    coverage: [{ channel: "eyes", first_word: 0, last_word: 60 }],
    eyesAt: 0.6,
  },
];

export function ThreadLegend() {
  return (
    <ul className={styles.pile}>
      {EXAMPLES.map(({ text, coverage, eyesAt, voiceAt }) => (
        <li key={text} className={styles.book}>
          <p>{text}</p>
          <div className={styles.thread}>
            <Thread
              wordCount={100}
              coverage={coverage}
              count={20}
              direction="across"
              eyesAt={eyesAt ?? null}
              voiceAt={voiceAt ?? null}
            />
          </div>
        </li>
      ))}
    </ul>
  );
}
