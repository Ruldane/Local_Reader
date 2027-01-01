/** What was read in this book: the drawing data, and the clock that feeds it. */
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useState } from "react";
import { readCoverage, recordReading } from "../../api/reading";
import type { Anchor, Channel, Span, WordRange } from "../../api/types";
import { orderedSpan } from "../../core/places";
import { ReadingClock } from "../../core/readingClock";

const NOTHING: WordRange[] = [];

export interface Coverage {
  ranges: WordRange[];
  /** Start timing a page, and report the one before it. */
  show(start: Anchor, end: Anchor): void;
  /** Report the page on screen now, for example before writing a note. */
  flush(): Promise<void>;
  heard(span: Span, seconds: number): void;
}

export function useCoverage(book: string): Coverage {
  const queries = useQueryClient();
  const query = useQuery({ queryKey: ["coverage", book], queryFn: () => readCoverage(book) });
  const [pending] = useState(() => new Set<Promise<unknown>>());

  const record = useCallback(
    (span: Span, channel: Channel, seconds: number) => {
      const request = recordReading(book, span, channel, seconds)
        .then(({ counted }) => {
          if (!counted) return;
          void queries.invalidateQueries({ queryKey: ["coverage", book] });
          void queries.invalidateQueries({ queryKey: ["session", book] });
        })
        .catch(() => {}); // coverage is a record of the past: losing a page of it is harmless
      pending.add(request);
      void request.finally(() => pending.delete(request));
    },
    [book, queries, pending],
  );

  const [clock] = useState(() => new ReadingClock((span, s) => record(span, "eyes", s)));

  useEffect(() => {
    const onVisibility = () => clock.setVisible(document.visibilityState === "visible");
    const onLeave = () => clock.finish();
    document.addEventListener("visibilitychange", onVisibility);
    addEventListener("pagehide", onLeave);
    return () => {
      document.removeEventListener("visibilitychange", onVisibility);
      removeEventListener("pagehide", onLeave);
      clock.finish();
    };
  }, [clock]);

  return {
    ranges: query.data ?? NOTHING,
    show: useCallback(
      (start, end) => {
        const span = orderedSpan(start, end);
        if (span) clock.show(span);
        else clock.finish();
      },
      [clock],
    ),
    flush: useCallback(async () => {
      clock.finish();
      await Promise.all(pending);
    }, [clock, pending]),
    heard: useCallback((span, seconds) => record(span, "voice", seconds), [record]),
  };
}
