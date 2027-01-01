/** Choosing which shelf the pile shows, and making new ones. */
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { addShelf, removeShelf } from "../../api/library";
import type { Shelf, Space } from "../../api/types";
import { SPACES } from "../../core/spaces";
import { Button, Field, Problem } from "../../design/controls";
import styles from "./Shelves.module.css";

interface Props {
  space: Space;
  shelves: Shelf[];
  current: string | null;
  onChange(shelf: string | null): void;
}

export function Shelves({ space, shelves, current, onChange }: Props) {
  const words = SPACES[space];
  const queries = useQueryClient();
  const refresh = () => queries.invalidateQueries({ queryKey: ["shelves"] });
  const [isNaming, setNaming] = useState(false);
  const adding = useMutation({
    mutationFn: (name: string) => addShelf(name, space),
    onSuccess: async (shelf) => {
      await refresh();
      setNaming(false);
      onChange(shelf.id);
    },
  });
  const removing = useMutation({
    mutationFn: removeShelf,
    onSuccess: async () => {
      onChange(null);
      await refresh();
    },
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    adding.mutate(String(new FormData(event.currentTarget).get("name")));
  }

  return (
    <div className={styles.shelves}>
      <div className={styles.row} role="group" aria-label={words.list}>
        <Button look="plain" aria-pressed={current === null} onClick={() => onChange(null)}>
          {words.all}
        </Button>
        {shelves.map((shelf) => (
          <Button
            key={shelf.id}
            look="plain"
            aria-pressed={current === shelf.id}
            onClick={() => onChange(shelf.id)}
          >
            {shelf.name}
          </Button>
        ))}
        {!isNaming && (
          <Button look="plain" className={styles.quiet} onClick={() => setNaming(true)}>
            {words.newShelf}
          </Button>
        )}
        {current && (
          <Button
            look="plain"
            className={styles.quiet}
            onClick={() => removing.mutate(current)}
            title={`Every ${words.one} stays in the library`}
          >
            {words.takeDown}
          </Button>
        )}
      </div>
      {isNaming && (
        <form className={styles.form} onSubmit={submit}>
          <Field
            label={`${words.shelf} name`}
            hideLabel
            name="name"
            placeholder={`${words.shelf} name`}
            required
            autoFocus
          />
          <Button type="submit" look="primary" disabled={adding.isPending}>
            Create
          </Button>
          <Button look="plain" onClick={() => setNaming(false)}>
            Cancel
          </Button>
        </form>
      )}
      {adding.isError && <Problem error={adding.error} />}
    </div>
  );
}
