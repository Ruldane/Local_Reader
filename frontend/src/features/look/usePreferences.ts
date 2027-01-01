/** The look and sound of a book. Changes show at once, and are saved a moment later. */
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useRef, useState } from "react";
import { changePreferences, readPreferences, type Target } from "../../api/reading";
import type { PreferenceChange, Preferences } from "../../api/types";

const SAVE_AFTER = 300;

export function usePreferences(book: string) {
  const queries = useQueryClient();
  const query = useQuery({
    queryKey: ["preferences", book],
    queryFn: () => readPreferences(book),
    staleTime: 0,
  });
  const [error, setError] = useState<unknown>(null);
  const waiting = useRef<{ target: Target; change: PreferenceChange } | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);

  const save = useCallback(async () => {
    clearTimeout(timer.current);
    const next = waiting.current;
    waiting.current = null;
    if (!next) return;
    try {
      await changePreferences(next.target, next.change);
      setError(null);
    } catch (problem) {
      setError(problem);
    }
    if (!waiting.current) await queries.invalidateQueries({ queryKey: ["preferences"] });
  }, [queries]);

  const change = useCallback(
    (target: Target, next: PreferenceChange) => {
      queries.setQueryData<Preferences>(
        ["preferences", book],
        (known) =>
          known && {
            values: { ...known.values, ...withoutNulls(next) },
            origins: {
              ...known.origins,
              ...Object.fromEntries(Object.keys(next).map((name) => [name, target.scope])),
            },
          },
      );
      if (waiting.current && !sameTarget(waiting.current.target, target)) void save();
      waiting.current = { target, change: { ...waiting.current?.change, ...next } };
      clearTimeout(timer.current);
      timer.current = setTimeout(() => void save(), SAVE_AFTER);
    },
    [book, queries, save],
  );

  useEffect(() => () => void save(), [save]);
  return { data: query.data, error: query.error ?? error, change };
}

const sameTarget = (a: Target, b: Target) => JSON.stringify(a) === JSON.stringify(b);

function withoutNulls(change: PreferenceChange): Partial<Preferences["values"]> {
  return Object.fromEntries(Object.entries(change).filter(([, value]) => value !== null));
}
