/** The binding thread: sewn where the book was read, empty holes where it was not. */
import type { WordRange } from "../api/types";
import { sew } from "../core/stitches";
import styles from "./Thread.module.css";

interface Props {
  wordCount: number;
  coverage: WordRange[];
  /** Number of stitches. */
  count: number;
  direction: "across" | "down";
  /** Shares of the book, from 0 to 1. */
  eyesAt: number | null;
  voiceAt: number | null;
}

const PITCH = 10; // drawing units from one stitch to the next
const ACROSS = 20;

export function Thread({ wordCount, coverage, count, direction, eyesAt, voiceAt }: Props) {
  const length = count * PITCH;
  const down = direction === "down";
  const stitches = sew(wordCount, coverage, count);
  return (
    <svg
      className={styles.thread}
      viewBox={down ? `0 0 ${ACROSS} ${length}` : `0 0 ${length} ${ACROSS}`}
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      <g transform={down ? `matrix(0 1 1 0 0 0)` : undefined}>
        {stitches.map((stitch, index) => {
          const x = index * PITCH;
          const both = stitch.eyes && stitch.voice;
          return (
            <g key={x} transform={`translate(${x} 0)`}>
              <path className={styles.hole} d="M0.6 10H1.4" />
              {stitch.eyes && <path className={styles.eyes} d={line(both ? 7.5 : 10)} />}
              {stitch.voice && <path className={styles.voice} d={line(both ? 12.5 : 10)} />}
            </g>
          );
        })}
        {eyesAt !== null && <Needle at={eyesAt * length} tone="eyes" />}
        {voiceAt !== null && <Needle at={voiceAt * length} tone="voice" />}
      </g>
    </svg>
  );
}

const line = (y: number) => `M1.5 ${y}H8.5`;

function Needle({ at, tone }: { at: number; tone: "eyes" | "voice" }) {
  const y = tone === "eyes" ? "M0 0V9" : "M0 20V11";
  return (
    <path className={`${styles.needle} ${styles[tone]}`} d={y} transform={`translate(${at})`} />
  );
}
