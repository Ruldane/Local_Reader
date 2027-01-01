/** Starting the next note from here. It cannot be undone, so it asks once. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { resetSession } from "../../api/reading";
import { Button, Problem } from "../../design/controls";
import styles from "./SessionPanel.module.css";

interface Props {
  book: string;
  minutes: number;
  /** Save the page on screen first, so that it counts as read before the reset. */
  beforeReset(): Promise<void>;
}

export function ResetSession({ book, minutes, beforeReset }: Props) {
  const queries = useQueryClient();
  const [asks, setAsks] = useState(false);
  const resetting = useMutation({
    mutationFn: async () => {
      await beforeReset();
      await resetSession(book);
    },
    onSuccess: () => queries.invalidateQueries({ queryKey: ["session", book] }),
  });
  if (!asks)
    return (
      <Button look="plain" className={styles.reset} onClick={() => setAsks(true)}>
        Reset the session
      </Button>
    );
  return (
    <div className={styles.ask} role="group" aria-label="Reset the session">
      <p>
        {minutes > 0
          ? `The next note will leave out these ${minutes} min.`
          : "The next note will leave out what you read until now."}{" "}
        Your place, the thread and the passages you marked stay.
      </p>
      <div>
        <Button look="primary" disabled={resetting.isPending} onClick={() => resetting.mutate()}>
          Reset
        </Button>
        <Button disabled={resetting.isPending} onClick={() => setAsks(false)}>
          Cancel
        </Button>
      </div>
      {resetting.isError && <Problem error={resetting.error} />}
    </div>
  );
}
