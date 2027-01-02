/** The reading session: what was covered, and the English note it ends with. */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { finishSession, listNotes, noteChapter, readSession } from "../../api/reading";
import type { Anchor, Note, WritingRequest } from "../../api/types";
import { Button, Problem } from "../../design/controls";
import { SidePanel } from "../../design/SidePanel";
import { type OpenFolder, openNotesFolder } from "../../platform/notesFolder";
import { askSummary } from "../../api/writing";
import type { Highlights } from "../marks/useHighlights";
import { useWriter } from "../writing/useOptions";
import { KeptPassages } from "./KeptPassages";
import { NoteView } from "./NoteView";
import { ResetSession } from "./ResetSession";
import { WholeChapter } from "./WholeChapter";
import styles from "./SessionPanel.module.css";

interface Props {
  book: string;
  /** The number of the section on screen. */
  section: number;
  requests: WritingRequest[];
  /** Count the page on screen before the note is written. */
  beforeFinish(): Promise<void>;
  highlights: Highlights;
  onGoTo(place: Anchor): void;
  onClose(): void;
}

interface Ending {
  withSummary: boolean;
  /** The first section of a whole chapter. Without it, the note is about what was read. */
  opening?: number;
}

export function SessionPanel(props: Props) {
  const { book, section, requests, beforeFinish, highlights, onGoTo, onClose } = props;
  const queries = useQueryClient();
  const session = useQuery({ queryKey: ["session", book], queryFn: () => readSession(book) });
  const notes = useQuery({ queryKey: ["notes", book], queryFn: () => listNotes(book) });
  const finishing = useMutation({
    mutationFn: async ({ withSummary, opening }: Ending) => {
      // The folder comes first, while the click still counts.
      const folder = await openNotesFolder().catch((refusal: Error) => refusal);
      await beforeFinish();
      const note = await (opening === undefined
        ? finishSession(book, localDay())
        : noteChapter(book, opening, localDay()));
      if (withSummary) {
        await askSummary(note.id);
        return folder && "The note goes to your folder once its summary is written.";
      }
      if (writer) return folder && "Ask for the summary below, or save the note as it is.";
      return folder && sendTo(folder, note);
    },
    onSettled: () =>
      Promise.all([
        queries.invalidateQueries({ queryKey: ["session", book] }),
        queries.invalidateQueries({ queryKey: ["notes", book] }),
        queries.invalidateQueries({ queryKey: ["requests", book] }),
      ]),
  });

  const writer = useWriter("summarize_with");
  const minutes = session.data?.minutes ?? 0;
  const kept = highlights.list.filter((mark) => session.data?.kept.includes(mark.id));
  return (
    <SidePanel title="Session" onClose={onClose}>
      <div className={styles.now}>
        <p>
          {session.data?.number
            ? `Session ${session.data.number}, ${minutes < 1 ? "less than a minute" : `${minutes} min`} so far.`
            : "A session starts with the first page you really read."}
        </p>
        <p className={styles.explain}>
          The note lists what you read and skipped, key sentences taken from those pages, your
          highlights, and where to resume. It is written by rules on this PC, without AI.
          {writer && ` ${writer.name} can then add a real summary of those pages.`}
        </p>
        {writer?.service === "agent" && (
          <Button
            look="primary"
            disabled={finishing.isPending}
            onClick={() => finishing.mutate({ withSummary: true })}
          >
            Finish, {writer.name} writes the summary
          </Button>
        )}
        <Button
          look={writer?.service === "agent" ? "outline" : "primary"}
          disabled={finishing.isPending}
          onClick={() => finishing.mutate({ withSummary: false })}
        >
          Finish and write the note
        </Button>
        <p role="status">{finishing.data}</p>
        {finishing.isError && <Problem error={finishing.error} />}
        {!!session.data?.passages && (
          <ResetSession book={book} minutes={minutes} beforeReset={beforeFinish} />
        )}
      </div>
      <WholeChapter
        book={book}
        section={section}
        writer={writer}
        isBusy={finishing.isPending}
        onAsk={({ opening }) => finishing.mutate({ withSummary: writer !== null, opening })}
      />
      {kept.length > 0 && (
        <KeptPassages kept={kept} onGoTo={onGoTo} onRemove={(id) => highlights.remove.mutate(id)} />
      )}
      {notes.data && notes.data.length > 0 && (
        <section className={styles.notes}>
          <h3>Notes</h3>
          {notes.data.map((note, index) => (
            <NoteView
              key={note.id}
              note={note}
              isOpen={index === 0 && finishing.isSuccess}
              request={requests.find((request) => request.note_id === note.id)}
            />
          ))}
        </section>
      )}
    </SidePanel>
  );
}

/** The note is already kept by the server, so a folder problem is told, not thrown. */
async function sendTo(folder: OpenFolder | Error, note: Note): Promise<string> {
  const again = "The note is written. Use Save to Obsidian below to send it.";
  if (folder instanceof Error) return `${folder.message} ${again}`;
  try {
    const { fileName } = await folder.keep(note);
    return `Saved in ${folder.name} as ${fileName}.`;
  } catch {
    return `${folder.name} could not be reached. ${again}`;
  }
}

/** The reader's own date, which can differ from the server's. */
function localDay(): string {
  const now = new Date();
  return new Date(now.getTime() - now.getTimezoneOffset() * 60_000).toISOString().slice(0, 10);
}
