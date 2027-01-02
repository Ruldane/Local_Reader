/** Asking for the summary of a session: who, what is sent, about how much, then one click. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import type { Note, Writer, WritingRequest } from "../../api/types";
import { askSummary, readMaterial } from "../../api/writing";
import { isOpen, price } from "../../core/writers";
import { Button, Problem } from "../../design/controls";
import { RequestStatus } from "./RequestStatus";
import { useWriter } from "./useOptions";
import styles from "./writing.module.css";

interface Props {
  note: Note;
  request: WritingRequest | undefined;
}

export function SummaryCard({ note, request }: Props) {
  const writer = useWriter("summarize_with");
  if (request && isOpen(request)) return <RequestStatus request={request} what="the summary" />;
  return (
    <>
      {request && <RequestStatus request={request} what="the summary" />}
      {writer && <Ask key={writer.id} note={note} writer={writer} />}
    </>
  );
}

function Ask({ note, writer }: { note: Note; writer: Writer }) {
  const queries = useQueryClient();
  const [isShown, setIsShown] = useState(false);
  const material = useQuery({
    queryKey: ["material", note.id, writer.id],
    queryFn: () => readMaterial(note.id),
    retry: false,
  });
  const asking = useMutation({
    mutationFn: () => askSummary(note.id),
    onSettled: () => queries.invalidateQueries({ queryKey: ["requests"] }),
  });
  if (material.isError) return <Problem error={material.error} />;
  if (!material.data) return null;
  const { words, estimate, guide, text } = material.data;
  const receiver = { anthropic: "Anthropic", openai: "OpenAI" }[writer.service as string];
  return (
    <div className={styles.card}>
      <p>
        {note.written_by
          ? `Summary by ${note.written_by}. ${note.written_by === writer.name ? "It" : writer.name} can write it again.`
          : `${writer.name} can write a real summary of the ${words.toLocaleString("en")} words ${note.is_whole_chapter ? "of this chapter" : "you read"}.`}{" "}
        {receiver
          ? `The text goes to ${receiver}, for ${price(estimate)}.`
          : "It counts in your subscription, with no extra bill."}
      </p>
      <div className={styles.actions}>
        <Button
          look={note.written_by ? "outline" : "primary"}
          disabled={asking.isPending}
          onClick={() => asking.mutate()}
        >
          {note.written_by ? "Write it again" : "Write the summary"}
        </Button>
        <Button look="plain" aria-expanded={isShown} onClick={() => setIsShown(!isShown)}>
          See what is sent
        </Button>
      </div>
      {isShown && <pre tabIndex={0}>{`${guide}\n\n${text}`}</pre>}
      {asking.isError && <Problem error={asking.error} />}
    </div>
  );
}
