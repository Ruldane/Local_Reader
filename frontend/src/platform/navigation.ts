/** The addresses: `/` for books, `/documents`, and `/book/<id>` for either one, open. */
import { useSyncExternalStore } from "react";
import type { Space } from "../api/types";

export type Route =
  { screen: "library"; space: Space } | { screen: "book"; id: string; block: number | null };

const CHANGED = "reader:navigate";

export function goTo(path: string): void {
  history.pushState(null, "", path);
  dispatchEvent(new Event(CHANGED));
}

export const bookPath = (id: string, block?: number) =>
  `/book/${id}${block === undefined ? "" : `?at=${block}`}`;

export function useRoute(): Route {
  const address = useSyncExternalStore(subscribe, () => location.pathname + location.search);
  return routeOf(new URL(address, location.origin));
}

export function routeOf({ pathname, searchParams }: URL): Route {
  const id = /^\/book\/([\w-]+)$/.exec(pathname)?.[1];
  if (!id) return { screen: "library", space: pathname === "/documents" ? "documents" : "books" };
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
