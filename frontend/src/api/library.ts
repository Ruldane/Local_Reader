/** Requests about books as objects: adding, shelving, searching. */
import { request } from "./http";
import type { Book, BookDetails, BookOnPile, SearchHit, Shelf } from "./types";

export const listBooks = () => request<BookOnPile[]>("GET", "/books");
export const openBook = (book: string) => request<BookDetails>("GET", `/books/${book}`);
export const removeBook = (book: string) => request<void>("DELETE", `/books/${book}`);
export const renameBook = (book: string, title: string, author: string) =>
  request<Book>("PATCH", `/books/${book}`, { body: { title, author } });

export function addBook(file: File): Promise<Book> {
  const body = new FormData();
  body.append("file", file);
  return request("POST", "/books", { body });
}

export const imageUrl = (book: string, name: string) => `/api/books/${book}/images/${name}`;
export const fileUrl = (book: string) => `/api/books/${book}/file`;

export const listShelves = () => request<Shelf[]>("GET", "/shelves");
export const addShelf = (name: string) => request<Shelf>("POST", "/shelves", { body: { name } });
export const removeShelf = (shelf: string) => request<void>("DELETE", `/shelves/${shelf}`);
export const placeBook = (shelf: string, book: string) =>
  request<void>("PUT", `/shelves/${shelf}/books/${book}`);
export const takeBookOff = (shelf: string, book: string) =>
  request<void>("DELETE", `/shelves/${shelf}/books/${book}`);

export function search(query: string, book?: string): Promise<SearchHit[]> {
  const parameters = new URLSearchParams({ q: query, ...(book && { book }) });
  return request("GET", `/search?${parameters}`);
}
