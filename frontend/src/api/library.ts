/** Requests about books as objects: adding, shelving, searching. */
import { request } from "./http";
import type { Book, BookDetails, BookOnPile, SearchHit, Shelf, Space } from "./types";

export const listBooks = () => request<BookOnPile[]>("GET", "/books");
export const openBook = (book: string) => request<BookDetails>("GET", `/books/${book}`);
export const removeBook = (book: string) => request<void>("DELETE", `/books/${book}`);
export const renameBook = (book: string, title: string, author: string) =>
  request<Book>("PATCH", `/books/${book}`, { body: { title, author } });

export const moveBook = (book: string, space: Space) =>
  request<Book>("PUT", `/books/${book}/space`, { body: { space } });

export function addBook(file: File, space: Space): Promise<Book> {
  const body = new FormData();
  body.append("space", space);
  body.append("file", file);
  return request("POST", "/books", { body });
}

export const imageUrl = (book: string, name: string) => `/api/books/${book}/images/${name}`;
export const fileUrl = (book: string) => `/api/books/${book}/file`;

export const listShelves = () => request<Shelf[]>("GET", "/shelves");
export const addShelf = (name: string, space: Space) =>
  request<Shelf>("POST", "/shelves", { body: { name, space } });
export const removeShelf = (shelf: string) => request<void>("DELETE", `/shelves/${shelf}`);
export const placeBook = (shelf: string, book: string) =>
  request<void>("PUT", `/shelves/${shelf}/books/${book}`);
export const takeBookOff = (shelf: string, book: string) =>
  request<void>("DELETE", `/shelves/${shelf}/books/${book}`);

export function search(
  query: string,
  within: { book: string } | { space: Space },
): Promise<SearchHit[]> {
  const parameters = new URLSearchParams({ q: query, ...within });
  return request("GET", `/search?${parameters}`);
}
