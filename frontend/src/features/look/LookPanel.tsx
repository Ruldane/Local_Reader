/** Layout, type and color, for one book, its shelf, or every book. */
import { useQuery } from "@tanstack/react-query";
import { type ReactNode, useState } from "react";
import { listShelves } from "../../api/library";
import type { Target } from "../../api/reading";
import type {
  BookDetails,
  PreferenceChange,
  Preferences,
  PreferenceValues,
  WritingRequest,
} from "../../api/types";
import { Button, inputClass, Problem } from "../../design/controls";
import { SidePanel } from "../../design/SidePanel";
import { languageName, useTranslator } from "../engine/useEngine";
import { ChapterTranslation } from "../writing/ChapterTranslation";
import styles from "./LookPanel.module.css";

interface Props {
  details: BookDetails;
  chapter: number;
  requests: WritingRequest[];
  preferences: Preferences;
  error: unknown;
  onChange(target: Target, change: PreferenceChange): void;
  onClose(): void;
}

type Name = keyof PreferenceValues;

const LAYOUTS = { spread: "Open book", scroll: "Scroll", listening: "Listening" };
const THEMES = {
  paper: "Paper",
  linen: "Linen",
  lamp: "Lamp",
  night: "Night",
  contrast: "Contrast",
};
const FONTS = {
  literata: "Literata, made for long reading",
  atkinson: "Atkinson Hyperlegible, clearer letters",
  courier: "Courier Prime, typewriter",
  system: "The font of this PC",
};
const SLIDERS: { name: Name; label: string; low: number; high: number; step: number }[] = [
  { name: "font_size", label: "Text size", low: 14, high: 36, step: 1 },
  { name: "line_height", label: "Line spacing", low: 1.2, high: 2.2, step: 0.05 },
  { name: "measure", label: "Line length", low: 40, high: 90, step: 1 },
];

export function LookPanel(props: Props) {
  const { details, preferences, error, onChange, onClose } = props;
  const { book } = details;
  const { values, origins } = preferences;
  const shelves = useQuery({ queryKey: ["shelves"], queryFn: listShelves });
  const shelf = shelves.data?.find((candidate) => candidate.book_ids.includes(book.id));
  const [scope, setScope] = useState<Target["scope"]>("book");
  const target: Target =
    scope === "everywhere"
      ? { scope }
      : { scope, id: scope === "shelf" && shelf ? shelf.id : book.id };
  const set = (change: PreferenceChange) => onChange(target, change);
  const translator = useTranslator(book.language);
  const layouts = book.format === "pdf" ? { ...LAYOUTS, original: "Original pages" } : LAYOUTS;

  /** Where a value comes from, and the way back to the inherited one. */
  const origin = (name: Name) => {
    const from = origins[name];
    if (from === "book") {
      return (
        <button
          type="button"
          className={styles.reset}
          onClick={() => onChange({ scope: "book", id: book.id }, { [name]: null })}
        >
          Only this book. Undo
        </button>
      );
    }
    return from === "shelf" ? <span className={styles.origin}>From the shelf</span> : null;
  };

  return (
    <SidePanel title="Look" onClose={onClose}>
      <div className={styles.form}>
        {!!error && <Problem error={error} />}
        <label className={styles.scope}>
          <span>Changes apply to</span>
          <select
            className={inputClass}
            value={scope}
            onChange={(event) => setScope(event.target.value as Target["scope"])}
          >
            <option value="book">This book</option>
            {shelf && <option value="shelf">The shelf “{shelf.name}”</option>}
            <option value="everywhere">All books</option>
          </select>
        </label>

        <Group label="Layout" origin={origin("layout")}>
          <div className={styles.choices}>
            {Object.entries(layouts).map(([layout, label]) => (
              <Button
                key={layout}
                aria-pressed={values.layout === layout}
                className={styles.choice}
                onClick={() => set({ layout })}
              >
                {label}
              </Button>
            ))}
          </div>
        </Group>

        {translator && values.layout !== "original" && (
          <Group label="Language" origin={origin("text")}>
            {translator.isReady ? (
              <div className={styles.choices}>
                {Object.entries({
                  original: languageName(book.language),
                  both: "Both",
                  translated: languageName(translator.target),
                }).map(([text, label]) => (
                  <Button
                    key={text}
                    aria-pressed={values.text === text}
                    className={styles.choice}
                    onClick={() => set({ text })}
                  >
                    {label}
                  </Button>
                ))}
              </div>
            ) : (
              <p>
                To read this book in {languageName(translator.target)}, install the translation from
                the library, under Settings.
              </p>
            )}
            {translator.isReady && (
              <ChapterTranslation
                details={details}
                chapter={props.chapter}
                target={translator.target}
                requests={props.requests}
              />
            )}
          </Group>
        )}

        <Group label="Color" origin={origin("theme")}>
          <div className={styles.themes}>
            {Object.entries(THEMES).map(([theme, label]) => (
              <button
                key={theme}
                type="button"
                data-theme={theme}
                className={styles.theme}
                aria-pressed={values.theme === theme}
                onClick={() => set({ theme })}
              >
                <span aria-hidden="true">Aa</span>
                {label}
              </button>
            ))}
          </div>
        </Group>

        <Group label="Letters" origin={origin("font")}>
          <select
            className={inputClass}
            aria-label="Letters"
            value={values.font}
            onChange={(event) => set({ font: event.target.value })}
          >
            {Object.entries(FONTS).map(([font, label]) => (
              <option key={font} value={font}>
                {label}
              </option>
            ))}
          </select>
        </Group>

        {SLIDERS.map(({ name, label, low, high, step }) => (
          <Group key={name} label={`${label}, ${values[name]}`} origin={origin(name)}>
            <input
              type="range"
              aria-label={label}
              min={low}
              max={high}
              step={step}
              value={Number(values[name])}
              onChange={(event) => set({ [name]: Number(event.target.value) })}
            />
          </Group>
        ))}

        <Group label="Edges" origin={origin("justify")}>
          <label className={styles.check}>
            <input
              type="checkbox"
              checked={values.justify}
              onChange={(event) => set({ justify: event.target.checked })}
            />
            Align both sides of the text
          </label>
        </Group>
      </div>
    </SidePanel>
  );
}

function Group(props: { label: string; origin: ReactNode; children: ReactNode }) {
  return (
    <div className={styles.group}>
      <div className={styles.label}>
        <span>{props.label}</span>
        {props.origin}
      </div>
      {props.children}
    </div>
  );
}
