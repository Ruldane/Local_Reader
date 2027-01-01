/** Search excerpts. The server surrounds each match with two private characters. */
import styles from "./Excerpt.module.css";

const MATCH = /\ue000(.*?)\ue001/su;

export function Excerpt({ text }: { text: string }) {
  return (
    <span className={styles.excerpt}>
      {text.split(MATCH).map((part, index) =>
        // A split on one capture group alternates plain text and matches.
        index % 2 ? <mark key={index}>{part}</mark> : part,
      )}
    </span>
  );
}
