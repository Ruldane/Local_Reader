/** What the documents space says before the first one. */
import { AddBooks, type Adding } from "./AddBooks";
import styles from "./Bench.module.css";

export function EmptyDesk({ adding }: { adding: Adding }) {
  return (
    <section className={styles.empty}>
      <h2 className={styles.title}>The desk is clear.</h2>
      <p>
        Drop a PDF, a Word file, a Markdown note or a web page here. Articles, reports and notes
        stay on this desk, apart from your books.
      </p>
      <div className={styles.actions}>
        <AddBooks adding={adding} space="documents" />
      </div>
    </section>
  );
}
