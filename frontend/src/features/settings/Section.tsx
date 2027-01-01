/** One subject of the settings: a title, what it is for, and its controls. */
import type { ReactNode } from "react";
import styles from "./Section.module.css";

export function Section({
  title,
  about,
  children,
}: {
  title: string;
  about: string;
  children?: ReactNode;
}) {
  return (
    <section className={styles.section}>
      <h3>{title}</h3>
      <p className={styles.about}>{about}</p>
      {children}
    </section>
  );
}

export const actionsClass = styles.actions!;
