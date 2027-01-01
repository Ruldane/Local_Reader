/** Short messages over the book. Each says what happened and what can be done. */
import { useEffect } from "react";
import { Button } from "../../design/controls";
import styles from "./Notices.module.css";

export function SaveProblem() {
  return (
    <p role="status" className={styles.notice}>
      Your place is kept on this PC and will be saved as soon as the library answers.
    </p>
  );
}

export function MovedElsewhere({ onStay, onGo }: { onStay(): void; onGo(): void }) {
  return (
    <div role="alert" className={styles.notice}>
      <p>This book was moved to another page in a different window.</p>
      <Button look="primary" onClick={onStay}>
        Stay on this page
      </Button>
      <Button onClick={onGo}>Go to the other page</Button>
    </div>
  );
}

const UNDO_TIME = 6_000;

interface UndoProps {
  said: string;
  /** Where to see what was just saved. */
  onSee?: () => void;
  onUndo(): void;
  onDone(): void;
}

export function UndoHighlight({ said, onSee, onUndo, onDone }: UndoProps) {
  useEffect(() => {
    const timer = setTimeout(onDone, UNDO_TIME);
    return () => clearTimeout(timer);
    // The countdown belongs to this highlight, not to each new callback.
  }, []);
  return (
    <div role="status" className={styles.notice}>
      <p>{said}</p>
      {onSee && (
        <Button
          look="plain"
          onClick={() => {
            onSee();
            onDone();
          }}
        >
          See my notes
        </Button>
      )}
      <Button
        look="plain"
        onClick={() => {
          onUndo();
          onDone();
        }}
      >
        Undo
      </Button>
    </div>
  );
}
