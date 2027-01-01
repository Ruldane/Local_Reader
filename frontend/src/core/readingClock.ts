/** Measures how long a passage really stayed in front of the reader. */
import type { Span } from "../api/types";

export class ReadingClock {
  private span: Span | null = null;
  private shownAt = 0;
  private counted = 0;
  private running = true;

  constructor(
    private readonly report: (span: Span, seconds: number) => void,
    private readonly now: () => number = () => performance.now(),
  ) {}

  /** A new passage is on screen. Reports the one it replaces. */
  show(span: Span): void {
    this.finish();
    this.span = span;
    this.shownAt = this.now();
  }

  /** The window was hidden or came back. Hidden time never counts. */
  setVisible(visible: boolean): void {
    if (visible === this.running) return;
    if (visible) this.shownAt = this.now();
    else this.counted += this.now() - this.shownAt;
    this.running = visible;
  }

  /** Report what is on screen now and stop. */
  finish(): void {
    if (this.span) {
      const elapsed = this.counted + (this.running ? this.now() - this.shownAt : 0);
      this.report(this.span, elapsed / 1000);
    }
    this.span = null;
    this.counted = 0;
  }
}
