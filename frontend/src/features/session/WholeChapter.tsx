/** Summarizing the chapter on screen, all of it, whatever was read. It starts a new session. */
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { readUnits } from "../../api/reading";
import type { Unit, Writer } from "../../api/types";
import { pagesOf, shareRead } from "../../core/units";
import { price } from "../../core/writers";
import { Button } from "../../design/controls";
import styles from "./SessionPanel.module.css";

interface Props {
  book: string;
  /** The section on screen. */
  section: number;
  writer: Writer | null;
  isBusy: boolean;
  onAsk(unit: Unit): void;
}

export function WholeChapter({ book, section, writer, isBusy, onAsk }: Props) {
  const units = useQuery({
    queryKey: ["units", book, section, writer?.id],
    queryFn: () => readUnits(book, section),
    staleTime: 0, // what was read changes all the time
  });
  const [chosen, setChosen] = useState<{ section: number; opening: number } | null>(null);
  if (!units.data) return null;
  const opening = chosen?.section === section ? chosen.opening : null;
  const unit =
    units.data.find((found) => found.opening === opening) ??
    units.data.find((found) => found.is_chapter);
  if (!unit) return null;
  return (
    <section className={styles.chapter}>
      <h3>Whole chapter</h3>
      {units.data.length > 1 ? (
        <label>
          What to summarize
          <select
            value={unit.opening}
            onChange={(event) => setChosen({ section, opening: Number(event.target.value) })}
          >
            {units.data.map((found) => (
              <option key={found.opening} value={found.opening}>
                {found.title}
              </option>
            ))}
          </select>
        </label>
      ) : (
        <p>{unit.title}</p>
      )}
      <p>
        {pagesOf(unit)}. {shareRead(unit.read)}
      </p>
      <Button look="outline" disabled={isBusy} onClick={() => onAsk(unit)}>
        {writer ? "Summarize all of it" : "Make a note on all of it"}
      </Button>
      <p className={styles.explain}>
        {writer
          ? `${writer.name} writes it, ${costOf(writer, unit)}.`
          : "Key sentences from each section, chosen on this PC without AI."}{" "}
        It ends this session, so your next note starts from here.
      </p>
    </section>
  );
}

const costOf = (writer: Writer, unit: Unit) =>
  writer.service === "agent" ? "inside your subscription" : `for ${price(unit.estimate)}`;
