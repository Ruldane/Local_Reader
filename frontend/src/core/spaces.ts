/** Books and documents never mix. Each space has its own address, shelves and words. */
import type { Space } from "../api/types";

interface SpaceWords {
  name: string;
  path: string;
  one: string;
  add: string;
  list: string;
  search: string;
  drop: string;
  all: string;
  shelf: string;
  newShelf: string;
  takeDown: string;
  emptyShelf: string;
}

export const SPACES: Record<Space, SpaceWords> = {
  books: {
    name: "Books",
    path: "/",
    one: "book",
    add: "Add books",
    list: "Your books",
    search: "Search inside your books",
    drop: "Drop to add to the pile",
    all: "All books",
    shelf: "Shelf",
    newShelf: "New shelf",
    takeDown: "Take this shelf down",
    emptyShelf: "No book on this shelf yet. Open a book's card to place it here.",
  },
  documents: {
    name: "Documents",
    path: "/documents",
    one: "document",
    add: "Add documents",
    list: "Your documents",
    search: "Search inside your documents",
    drop: "Drop to lay on the desk",
    all: "All documents",
    shelf: "Folder",
    newShelf: "New folder",
    takeDown: "Remove this folder",
    emptyShelf: "No document in this folder yet. Open a document's card to put it here.",
  },
};

export const otherSpace = (space: Space): Space => (space === "books" ? "documents" : "books");

/** What the file picker offers, in both spaces: a PDF can be a book or a document. */
export const ACCEPTED = ".epub,.pdf,.docx,.md,.markdown,.html,.htm,.txt";
