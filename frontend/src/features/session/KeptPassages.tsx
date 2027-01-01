/** The passages that wait for the next note: sent there, or highlighted. */
import type { Anchor, Highlight } from "../../api/types";
import { Button } from "../../design/controls";
import styles from "./KeptPassages.module.css";

interface Props {
  kept: Highlight[];
  onGoTo(place: Anchor): void;
  onRemove(id: string): void;
}

export function KeptPassages({ kept, onGoTo, onRemove }: Props) {
  return (
    <section className={styles.kept}>
      <h3>In your next note</h3>
      <ul>
        {kept.map((mark) => (
          <li key={mark.id}>
            <button type="button" onClick={() => onGoTo(mark.span.start)}>
              <span>{mark.quote}</span>
            </button>
            {mark.note && <p>{mark.note}</p>}
            <Button look="plain" onClick={() => onRemove(mark.id)}>
              Remove
            </Button>
          </li>
        ))}
      </ul>
    </section>
  );
}
