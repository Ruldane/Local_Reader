import { expect, test } from "vitest";
import { keepNote } from "../src/core/noteKeeper";

function folderWith(files: Record<string, string>) {
  return {
    files,
    read: async (name: string) => files[name] ?? null,
    create: async (name: string, text: string) => {
      if (name in files) throw new Error(`${name} would be replaced`);
      files[name] = text;
    },
  };
}

const note = { file_name: "Ferry, session 1.md", markdown: "# Ferry" };

test("a note arrives once", async () => {
  const folder = folderWith({});
  expect(await keepNote(folder, note)).toEqual({ fileName: note.file_name, isNew: true });
  expect(await keepNote(folder, note)).toEqual({ fileName: note.file_name, isNew: false });
  expect(Object.keys(folder.files)).toHaveLength(1);
});

test("a file edited by hand is kept, and the note is not written again", async () => {
  const folder = folderWith({ [note.file_name]: "# Ferry, with my own words" });
  expect((await keepNote(folder, note, note.file_name)).isNew).toBe(false);
  expect(folder.files).toEqual({ [note.file_name]: "# Ferry, with my own words" });
});

test("another note with the same name gets its own file", async () => {
  const folder = folderWith({ [note.file_name]: "# Something else" });
  expect((await keepNote(folder, note)).fileName).toBe("Ferry, session 1 2.md");
  expect(folder.files[note.file_name]).toBe("# Something else");
});

test("a note deleted from the folder can be sent again", async () => {
  const folder = folderWith({});
  expect((await keepNote(folder, note, note.file_name)).isNew).toBe(true);
});
