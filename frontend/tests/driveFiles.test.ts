import { describe, expect, it } from "vitest";
import type { DriveFile } from "../src/api/types";
import { chooseFiles, sizeOf } from "../src/core/driveFiles";

const file = (name: string, folder: string, format: DriveFile["format"]): DriveFile => ({
  id: name,
  name,
  folder,
  format,
  size: 1,
  changed_at: "2026-12-30T10:00:00Z",
});
const FILES = [
  file("L'été à la mer.epub", "Mon Drive/Romans", "epub"),
  file("report.docx", "Mon Drive/Work", "docx"),
  file("atlas.pdf", "Mon Drive", "pdf"),
];
const names = (query: string, space: "books" | "documents", showsAll = false) =>
  chooseFiles(FILES, { query, space, showsAll }).map(({ name }) => name);

describe("the files of Google Drive", () => {
  it("show the usual kinds of each space first", () => {
    expect(names("", "books")).toEqual(["L'été à la mer.epub", "atlas.pdf"]);
    expect(names("", "documents")).toEqual(["report.docx", "atlas.pdf"]);
    expect(names("", "books", true)).toHaveLength(3);
  });

  it("put real books before PDF files in the books space", () => {
    const files = [...FILES].reverse();
    const found = chooseFiles(files, { query: "", space: "books", showsAll: false });
    expect(found.map(({ format }) => format)).toEqual(["epub", "pdf"]);
  });

  it("are found by name and by folder, without accents", () => {
    expect(names("mer ROMANS ete", "books")).toEqual(["L'été à la mer.epub"]);
    expect(names("montagne", "books")).toEqual([]);
  });

  it("say how large they are", () => {
    expect(sizeOf(12)).toBe("1 KB");
    expect(sizeOf(48_600_000)).toBe("49 MB");
  });
});
