/** Where a request stands: on its way, waiting for the helper, or stopped. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import type { WritingRequest } from "../../api/types";
import { cancelRequest } from "../../api/writing";
import { isOpen } from "../../core/writers";
import { Button, Problem } from "../../design/controls";
import { useOptions } from "./useOptions";
import styles from "./writing.module.css";

interface Props {
  request: WritingRequest;
  /** "the summary", "this chapter" */
  what: string;
}

export function RequestStatus({ request, what }: Props) {
  const queries = useQueryClient();
  const options = useOptions();
  const cancelling = useMutation({
    mutationFn: () => cancelRequest(request.id),
    onSettled: () => queries.invalidateQueries({ queryKey: ["requests"] }),
  });
  if (request.state === "failed" && request.problem) return <Problem error={request.problem} />;
  if (!isOpen(request)) return null;
  const writer = options?.writers.find(({ id }) => id === request.writer);
  const needsHelper = writer?.service === "agent" && !options?.helper_is_running;
  return (
    <div className={styles.status} role="status">
      <p className={needsHelper ? undefined : styles.working}>
        {needsHelper ? (
          <>
            {writer.name} is waiting for the helper. Run <code>npm run agents</code> in the
            Local_Reader folder, and it starts by itself.
          </>
        ) : request.state === "waiting" ? (
          `Waiting for its turn with ${writer?.name ?? "the writer"}.`
        ) : (
          `${writer?.name ?? "The writer"} is working on ${what}. You can keep reading.`
        )}
      </p>
      <Button look="plain" disabled={cancelling.isPending} onClick={() => cancelling.mutate()}>
        Cancel
      </Button>
    </div>
  );
}
