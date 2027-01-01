/** The way back, where we are, and the five panels. */
import { Button } from "../../design/controls";
import styles from "./TopBar.module.css";

export type PanelName = "contents" | "search" | "marks" | "session" | "look";

const PANELS: { name: PanelName; label: string; key: string }[] = [
  { name: "contents", label: "Contents", key: "C" },
  { name: "search", label: "Search", key: "/" },
  { name: "marks", label: "Marks", key: "M" },
  { name: "session", label: "Session", key: "N" },
  { name: "look", label: "Look", key: "A" },
];

interface Props {
  /** Where the way out leads: Books or Documents. */
  home: string;
  title: string;
  chapter: string;
  /** From 0 to 1. */
  share: number;
  open: PanelName | null;
  onToggle(panel: PanelName): void;
  onLeave(): void;
}

export function TopBar({ home, title, chapter, share, open, onToggle, onLeave }: Props) {
  return (
    <header className={styles.bar}>
      <Button look="plain" onClick={onLeave}>
        {home}
      </Button>
      <div className={styles.where}>
        <h1>{title}</h1>
        <p>
          {chapter}, {Math.round(share * 100)}%
        </p>
      </div>
      <nav className={styles.panels} aria-label="Panels">
        {PANELS.map(({ name, label, key }) => (
          <Button
            key={name}
            look="plain"
            aria-expanded={open === name}
            title={`${label} (${key})`}
            onClick={() => onToggle(name)}
          >
            {label}
          </Button>
        ))}
      </nav>
    </header>
  );
}
