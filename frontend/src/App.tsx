import { useQuery } from "@tanstack/react-query";
import { lazy, Suspense, useEffect } from "react";
import { readPreferences } from "./api/reading";
import { LibraryScreen } from "./features/library/LibraryScreen";
import { useRoute } from "./platform/navigation";

const BookScreen = lazy(() => import("./features/reader/BookScreen"));

export function App() {
  const route = useRoute();
  const everywhere = useQuery({ queryKey: ["preferences"], queryFn: () => readPreferences() });
  const theme = everywhere.data?.values.theme;

  useEffect(() => {
    if (route.screen === "library" && theme) document.documentElement.dataset.theme = theme;
  }, [route.screen, theme]);

  if (route.screen === "library") return <LibraryScreen key={route.space} space={route.space} />;
  return (
    <Suspense fallback={null}>
      <BookScreen key={route.id} id={route.id} openAt={route.block} />
    </Suspense>
  );
}
