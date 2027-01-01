/** Bringing files in, by choosing them or by dropping them anywhere on the library. */
import { useQueryClient } from "@tanstack/react-query";
import { type DragEvent, useRef, useState } from "react";
import { addBook } from "../../api/library";
import type { Space } from "../../api/types";
import { ACCEPTED, SPACES } from "../../core/spaces";
import { Button } from "../../design/controls";

export interface Adding {
  add(files: Iterable<File>): Promise<void>;
  addSample(): Promise<void>;
  current: string | null;
  problems: string[];
  isDropping: boolean;
  dropTarget: {
    onDragOver(event: DragEvent): void;
    onDragLeave(event: DragEvent): void;
    onDrop(event: DragEvent): void;
  };
}

const SAMPLE = "the-last-ferry.txt";

export function useAddBooks(space: Space): Adding {
  const queries = useQueryClient();
  const [current, setCurrent] = useState<string | null>(null);
  const [problems, setProblems] = useState<string[]>([]);
  const [isDropping, setDropping] = useState(false);

  async function add(files: Iterable<File>) {
    setProblems([]);
    for (const file of files) {
      setCurrent(file.name);
      try {
        const book = await addBook(file, space);
        if (book.space !== space)
          setProblems((known) => [
            ...known,
            `${file.name} is already in ${SPACES[book.space].name}. Its card can move it here.`,
          ]);
      } catch (error) {
        setProblems((known) => [...known, `${file.name}: ${(error as Error).message}`]);
      }
      await queries.invalidateQueries({ queryKey: ["books"] });
    }
    setCurrent(null);
  }

  async function addSample() {
    const reply = await fetch(`/${SAMPLE}`);
    await add([new File([await reply.blob()], SAMPLE)]);
  }

  return {
    add,
    addSample,
    current,
    problems,
    isDropping,
    dropTarget: {
      onDragOver(event) {
        if (!event.dataTransfer.types.includes("Files")) return;
        event.preventDefault();
        setDropping(true);
      },
      onDragLeave(event) {
        if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setDropping(false);
      },
      onDrop(event) {
        event.preventDefault();
        setDropping(false);
        void add([...event.dataTransfer.files]);
      },
    },
  };
}

export function AddBooks({ adding, space }: { adding: Adding; space: Space }) {
  const input = useRef<HTMLInputElement>(null);
  return (
    <div aria-live="polite">
      <input
        ref={input}
        type="file"
        hidden
        multiple
        accept={ACCEPTED}
        onChange={(event) => {
          void adding.add([...(event.target.files ?? [])]);
          event.target.value = "";
        }}
      />
      <Button look="primary" disabled={!!adding.current} onClick={() => input.current?.click()}>
        {adding.current ? `Adding ${shorten(adding.current)}` : SPACES[space].add}
      </Button>
    </div>
  );
}

const shorten = (name: string) => (name.length > 24 ? `${name.slice(0, 22)}…` : name);
