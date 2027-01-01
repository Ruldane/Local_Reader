/** Loads a book and its look, then opens it. */
import "@fontsource-variable/literata/index.css";
import "@fontsource-variable/literata/wght-italic.css";
import "@fontsource/atkinson-hyperlegible/400.css";
import "@fontsource/atkinson-hyperlegible/400-italic.css";
import "@fontsource/atkinson-hyperlegible/700.css";
import "@fontsource/courier-prime/400.css";
import "@fontsource/courier-prime/400-italic.css";
import "@fontsource/courier-prime/700.css";
import { useQuery } from "@tanstack/react-query";
import { useEffect } from "react";
import { openBook } from "../../api/library";
import { Button, Problem } from "../../design/controls";
import { goTo } from "../../platform/navigation";
import { usePreferences } from "../look/usePreferences";
import { OpenBook } from "./OpenBook";

interface Props {
  id: string;
  /** A block to show first, for example a search result. */
  openAt: number | null;
}

export default function BookScreen({ id, openAt }: Props) {
  // Bookmarks move all the time, so an old copy of this reply must never be reused.
  const details = useQuery({
    queryKey: ["book", id],
    queryFn: () => openBook(id),
    gcTime: 0,
    staleTime: Number.POSITIVE_INFINITY,
  });
  const preferences = usePreferences(id);
  const theme = preferences.data?.values.theme;

  useEffect(() => {
    if (theme) document.documentElement.dataset.theme = theme;
  }, [theme]);
  useEffect(() => {
    if (details.data) document.title = `${details.data.book.title}, Local Reader`;
    return () => {
      document.title = "Local Reader";
    };
  }, [details.data]);

  const error = details.error ?? (preferences.data ? null : preferences.error);
  if (error) {
    return (
      <Problem error={error}>
        <Button look="plain" onClick={() => goTo("/")}>
          Back to the library
        </Button>
      </Problem>
    );
  }
  if (!details.data || !preferences.data) return null;
  return (
    <OpenBook
      details={details.data}
      preferences={preferences.data}
      preferencesError={preferences.error}
      onPreferences={preferences.change}
      openAt={openAt}
    />
  );
}
