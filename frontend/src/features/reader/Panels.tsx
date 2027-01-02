/** Shows the panel that is open, if any. */
import type { Target } from "../../api/reading";
import type {
  Anchor,
  BookDetails,
  PreferenceChange,
  Preferences,
  WritingRequest,
} from "../../api/types";
import { LookPanel } from "../look/LookPanel";
import { MarksPanel } from "../marks/MarksPanel";
import type { Highlights } from "../marks/useHighlights";
import { SearchPanel } from "../search/SearchPanel";
import { SessionPanel } from "../session/SessionPanel";
import { ContentsPanel } from "./ContentsPanel";
import type { PanelName } from "./TopBar";
import type { Coverage } from "./useCoverage";

interface Props {
  open: PanelName | null;
  details: BookDetails;
  /** The number of the chapter on screen. */
  chapter: number;
  /** What was asked of another writer about this book. */
  requests: WritingRequest[];
  coverage: Coverage;
  highlights: Highlights;
  focus: { id: string; writing: boolean } | null;
  preferences: Preferences;
  preferencesError: unknown;
  onPreferences(target: Target, change: PreferenceChange): void;
  onGoTo(place: Anchor): void;
  onClose(): void;
}

export function Panels(props: Props) {
  const { details, coverage, onGoTo, onClose } = props;
  const { book, chapters } = details;
  const goToBlock = (block: number) => onGoTo({ block, offset: 0 });

  switch (props.open) {
    case "contents":
      return (
        <ContentsPanel
          chapters={chapters}
          current={props.chapter}
          coverage={coverage.ranges}
          onGoTo={goToBlock}
          onClose={onClose}
        />
      );
    case "search":
      return <SearchPanel book={book.id} onGoTo={goToBlock} onClose={onClose} />;
    case "marks":
      return (
        <MarksPanel
          highlights={props.highlights}
          chapters={chapters}
          focus={props.focus}
          onGoTo={onGoTo}
          onClose={onClose}
        />
      );
    case "session":
      return (
        <SessionPanel
          book={book.id}
          section={props.chapter}
          requests={props.requests}
          beforeFinish={coverage.flush}
          highlights={props.highlights}
          onGoTo={onGoTo}
          onClose={onClose}
        />
      );
    case "look":
      return (
        <LookPanel
          details={details}
          chapter={props.chapter}
          requests={props.requests}
          preferences={props.preferences}
          error={props.preferencesError}
          onChange={props.onPreferences}
          onClose={onClose}
        />
      );
    case null:
      return null;
  }
}
