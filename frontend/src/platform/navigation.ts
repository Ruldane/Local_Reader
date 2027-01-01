/** Two screens, two kinds of address: `/` and `/book/<id>`. */
import { useSyncExternalStore } from "react";

export type Route = { screen: "library" } | { screen: "book"; id: string; block: number | null };

const CHANGED = "reader:navigate";

export function goTo(path: string): void {
  history.pushState(null, "", path);
  dispatchEvent(new Event(CHANGED));
}

export const bookPath = (id: string, block?: number) =>
  `/book/${id}${block === undefined ? "" : `?at=${block}`}`;

export function useRoute(): Route {
  const address = useSyncExternalStore(subscribe, () => location.pathname + location.search);
  const { pathname, searchParams } = new URL(address, location.origin);
  const id = /^\/book\/([\w-]+)$/.exec(pathname)?.[1];
  if (!id) return { screen: "library" };
  const block = Number.parseInt(searchParams.get("at") ?? "", 10);
  return { screen: "book", id, block: Number.isNaN(block) ? null : block };
}

function subscribe(listener: () => void): () => void {
  addEventListener("popstate", listener);
  addEventListener(CHANGED, listener);
  return () => {
    removeEventListener("popstate", listener);
    removeEventListener(CHANGED, listener);
  };
}
