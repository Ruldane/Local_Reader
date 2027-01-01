/** A drawer beside the book on wide screens, above it on narrow ones. */
import { type ReactNode, useEffect, useRef } from "react";
import { Button } from "./controls";
import styles from "./SidePanel.module.css";

export function SidePanel({
  title,
  onClose,
  children,
}: {
  title: string;
  onClose(): void;
  children: ReactNode;
}) {
  const panel = useRef<HTMLElement>(null);
  useEffect(() => {
    const before = document.activeElement;
    panel.current?.focus({ preventScroll: true });
    return () => {
      if (before instanceof HTMLElement && before.isConnected)
        before.focus({ preventScroll: true });
    };
  }, []);
  return (
    <aside
      ref={panel}
      className={styles.panel}
      tabIndex={-1}
      aria-label={title}
      onKeyDown={(event) => event.key === "Escape" && onClose()}
    >
      <header className={styles.header}>
        <h2>{title}</h2>
        <Button look="plain" onClick={onClose}>
          Close
        </Button>
      </header>
      <div className={styles.content}>{children}</div>
    </aside>
  );
}
