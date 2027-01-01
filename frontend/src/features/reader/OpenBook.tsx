/** An open book: one layout, the thread, the voice, and the panels around them. */
import { useQueryClient } from "@tanstack/react-query";
import { type CSSProperties, lazy, Suspense, useMemo, useRef, useState } from "react";
import type { Target } from "../../api/reading";
import type { BookDetails, HighlightColor, PreferenceChange, Preferences } from "../../api/types";
import { chapterAt } from "../../core/places";
import { Problem } from "../../design/controls";
import { goTo as navigate } from "../../platform/navigation";
import { canSpeak } from "../../platform/voices";
import { useTranslator } from "../engine/useEngine";
import { SelectionToolbar } from "../marks/SelectionToolbar";
import { useHighlights } from "../marks/useHighlights";
import { useSelection } from "../marks/useSelection";
import { Player } from "../narration/Player";
import { useNarration } from "../narration/useNarration";
import { SelectionTranslation } from "../translation/SelectionTranslation";
import { useTranslation } from "../translation/useTranslation";
import { useRequests } from "../writing/useRequests";
import type { Decorations } from "./BlockView";
import type { LayoutProps } from "./layout";
import { ListeningLayout } from "./ListeningLayout";
import { MovedElsewhere, SaveProblem, UndoHighlight } from "./Notices";
import styles from "./OpenBook.module.css";
import { Panels } from "./Panels";
import { Rail } from "./Rail";
import { ScrollLayout } from "./ScrollLayout";
import { SPACES } from "../../core/spaces";
import { SpreadLayout } from "./SpreadLayout";
import { type PanelName, TopBar } from "./TopBar";
import { useBookmarks } from "./useBookmarks";
import { loadChapter, useNeighbors } from "./useChapter";
import { useCoverage } from "./useCoverage";
import { useFollowVoice } from "./useFollowVoice";
import { usePlace } from "./usePlace";
import { useShortcuts } from "./useShortcuts";
import { useWordPosition } from "./useWordPosition";

const OriginalLayout = lazy(() =>
  import("./OriginalLayout").then((module) => ({ default: module.OriginalLayout })),
);

const FONTS: Record<string, string> = {
  literata: '"Literata Variable", serif',
  atkinson: '"Atkinson Hyperlegible", sans-serif',
  courier: '"Courier Prime", monospace',
  system: "system-ui, sans-serif",
};

interface Props {
  details: BookDetails;
  preferences: Preferences;
  preferencesError: unknown;
  onPreferences(target: Target, change: PreferenceChange): void;
  openAt: number | null;
}

export function OpenBook({ details, preferences, preferencesError, onPreferences, openAt }: Props) {
  const { book, chapters } = details;
  const { values } = preferences;
  const queries = useQueryClient();
  const stage = useRef<HTMLDivElement>(null);

  const bookmarks = useBookmarks(details);
  const coverage = useCoverage(book.id);
  const highlights = useHighlights(book.id);
  const place = usePlace({
    start: openAt === null ? bookmarks.eyes : { block: openAt, offset: 0 },
    startIsChosen: openAt !== null,
    onMoved: bookmarks.moveEyes,
    onShown: coverage.show,
  });
  const writing = useRequests(book.id);
  const translator = useTranslator(book.language);
  const ready = translator?.isReady ? translator.target : null;
  const text =
    ready && values.layout !== "original" ? (values.text as Decorations["text"]) : "original";
  const translation = useTranslation(
    details,
    text === "original" ? null : ready,
    (place.shown?.start ?? place.place).block,
    writing.translationVersion,
  );
  const narration = useNarration({
    details,
    translateTo: values.listen === "translated" ? ready : null,
    settings: { voice: values.voice, rate: values.rate },
    savedPlace: bookmarks.voice,
    onPlace: bookmarks.moveVoice,
    onSpoken: coverage.heard,
  });
  const { selected, clear } = useSelection(stage);

  const [panel, setPanel] = useState<PanelName | null>(null);
  const [focus, setFocus] = useState<{ id: string; writing: boolean } | null>(null);
  const [undoable, setUndoable] = useState<{ id: string; isSent: boolean } | null>(null);

  const { narrator, sentence, isActive } = narration;
  const { shown } = place;
  const changeEverywhere = (change: PreferenceChange) =>
    onPreferences({ scope: "everywhere" }, change);
  const follow = useFollowVoice({
    narration,
    place,
    isOn: values.follow,
    turnOn: () => changeEverywhere({ follow: true }),
  });
  const { moveByHand } = follow;
  const toggle = (name: PanelName) => setPanel((open) => (open === name ? null : name));
  const highlight = async (color: HighlightColor, then: "offer undo" | "write" | "send") => {
    if (!selected) return;
    const { span } = selected;
    clear();
    const saved = await highlights.add.mutateAsync({ span, color });
    if (then === "write") {
      setFocus({ id: saved.id, writing: true });
      setPanel("marks");
    } else setUndoable({ id: saved.id, isSent: then === "send" });
  };
  const goToWord = async (word: number) => {
    const chapter = chapters.findLast((c) => c.first_word <= word) ?? chapters[0]!;
    const blocks = await loadChapter(queries, book.id, chapter.number);
    const block = blocks.findLast((b) => b.first_word <= word) ?? blocks[0]!;
    moveByHand({ block: block.number, offset: 0 });
  };

  useShortcuts({
    c: () => toggle("contents"),
    "/": () => toggle("search"),
    m: () => toggle("marks"),
    n: () => toggle("session"),
    a: () => toggle("look"),
    l: () => (isActive ? narrator.pause() : follow.play()),
    escape: () => setPanel(null),
  });

  const decorations = useMemo(
    () => ({
      highlights: highlights.list,
      spoken: isActive || narration.status === "paused" ? sentence : null,
      text,
      target: ready ?? book.language,
      translations: translation.translations,
    }),
    [
      highlights.list,
      isActive,
      narration.status,
      sentence,
      text,
      ready,
      book.language,
      translation.translations,
    ],
  );
  const layoutProps: LayoutProps = {
    details,
    command: place.command,
    decorations,
    onShown: follow.onShown,
    onGoTo: moveByHand,
  };
  const eyesAt = useWordPosition(details, place.place);
  const voiceAt = useWordPosition(details, narration.place);
  const chapter = chapterAt(chapters, (shown?.start ?? place.place).block);
  useNeighbors(book.id, chapter.number, chapters.length);
  const style = {
    "--reading": FONTS[values.font],
    "--size": `${values.font_size}px`,
    "--leading": values.line_height,
    "--measure": `calc(${values.measure} * 0.49 * ${values.font_size}px)`,
    "--align": values.justify ? "justify" : "start",
  } as CSSProperties;

  return (
    <div className={styles.screen} style={style}>
      <TopBar
        home={SPACES[book.space].name}
        title={book.title}
        chapter={chapter.title}
        share={eyesAt === null || !book.word_count ? 0 : eyesAt / book.word_count}
        open={panel}
        onToggle={toggle}
        onLeave={() => {
          void queries.invalidateQueries({ queryKey: ["books"] });
          navigate(SPACES[book.space].path);
        }}
      />
      <div className={styles.middle}>
        <div className={styles.desk}>
          <div className={styles.stage} data-layout={values.layout}>
            <div
              ref={stage}
              className={styles.pages}
              onClick={(event) => {
                const id = (event.target as HTMLElement).closest<HTMLElement>("[data-highlight]")
                  ?.dataset.highlight;
                if (!id || !getSelection()?.isCollapsed) return;
                setFocus({ id, writing: false });
                setPanel("marks");
              }}
            >
              <Suspense fallback={null}>
                {values.layout === "scroll" ? (
                  <ScrollLayout {...layoutProps} />
                ) : values.layout === "listening" ? (
                  <ListeningLayout
                    {...layoutProps}
                    voicePlace={narration.place}
                    onListenFrom={(s) =>
                      void narrator.playFrom({ block: s.block, offset: s.start })
                    }
                  />
                ) : values.layout === "original" && details.page_starts.length > 0 ? (
                  <OriginalLayout {...layoutProps} />
                ) : (
                  <SpreadLayout {...layoutProps} />
                )}
              </Suspense>
            </div>
            <div className={styles.rail}>
              <Rail
                wordCount={book.word_count}
                chapters={chapters}
                coverage={coverage.ranges}
                eyesAt={eyesAt}
                voiceAt={voiceAt}
                onGoToWord={(word) => void goToWord(word)}
              />
            </div>
          </div>
        </div>
        <Panels
          open={panel}
          details={details}
          chapter={chapter.number}
          requests={writing.requests}
          coverage={coverage}
          highlights={highlights}
          focus={focus}
          preferences={preferences}
          preferencesError={preferencesError}
          onPreferences={onPreferences}
          onGoTo={moveByHand}
          onClose={() => setPanel(null)}
        />
      </div>
      <footer className={styles.footer}>
        <Player
          narration={narration}
          language={book.language}
          translator={translator}
          values={values}
          isAway={follow.isAway && values.layout !== "listening"}
          onPlay={follow.play}
          onPlayHere={follow.playHere}
          onReturn={follow.returnToVoice}
          onChange={changeEverywhere}
          onListenTo={(listen) => onPreferences({ scope: "book", id: book.id }, { listen })}
        />
      </footer>

      {selected && (
        <SelectionToolbar
          selected={selected}
          canListen={canSpeak()}
          onHighlight={(color) => void highlight(color, "offer undo")}
          onNote={() => void highlight("saffron", "write")}
          onSend={() => void highlight("saffron", "send")}
          onListen={() =>
            narrator.preview(selected.text, text === "translated" ? ready! : book.language)
          }
          onReadFromHere={() => {
            const { start } = selected.span;
            clear();
            void narrator.playFrom(start);
          }}
          translation={
            translator &&
            text !== "translated" && (
              <SelectionTranslation
                book={book.id}
                language={book.language}
                text={selected.text}
                translator={translator}
                onListen={canSpeak() ? (words) => narrator.preview(words, translator.target) : null}
              />
            )
          }
          onClose={clear}
        />
      )}
      <div className={styles.notices}>
        {bookmarks.isWaiting && <SaveProblem />}
        {bookmarks.eyesSaving.status === "conflict" && (
          <MovedElsewhere
            onStay={() => bookmarks.resolve("mine")}
            onGo={() => {
              const theirs = bookmarks.resolve("theirs");
              if (theirs) place.goTo(theirs);
            }}
          />
        )}
        {undoable && (
          <UndoHighlight
            key={undoable.id}
            said={undoable.isSent ? "Sent to your notes" : "Highlighted"}
            onSee={undoable.isSent ? () => setPanel("session") : undefined}
            onUndo={() => highlights.remove.mutate(undoable.id)}
            onDone={() => setUndoable(null)}
          />
        )}
        {!!translation.problem && <Problem error={translation.problem} />}
        {highlights.add.isError && <Problem error={highlights.add.error} />}
      </div>
    </div>
  );
}
