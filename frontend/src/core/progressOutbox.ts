/**
 * Saves every place the reader stops at, in order, one request at a time per bookmark.
 *
 * Each move is written down in browser storage before it is sent, so a lost connection or a
 * closed window loses nothing. When the server is away, only the newest waiting move is kept.
 * When another window moved the same bookmark first, the outbox stops and lets the reader choose.
 */
import type { Anchor, Progress } from "../api/types";

export interface Move {
  anchor: Anchor;
  eventId: string;
}

export interface Waiting {
  revision: number;
  moves: Move[];
}

export type Outcome =
  | { kind: "saved"; revision: number }
  | { kind: "conflict"; current: Progress | null }
  | { kind: "unreachable" }
  | { kind: "refused" };

export type OutboxStatus = "saved" | "saving" | "waiting" | "conflict";

export interface OutboxPorts {
  send(move: Move, expectedRevision: number): Promise<Outcome>;
  store(waiting: Waiting | null): void;
  later(action: () => void, milliseconds: number): void;
  newId(): string;
  onStatus(status: OutboxStatus, theirs: Progress | null): void;
}

const FIRST_RETRY = 1_000;
const SLOWEST_RETRY = 15_000;

export class ProgressOutbox {
  private moves: Move[] = [];
  private sending = false;
  private theirs: Progress | null = null;
  private stopped = false;
  private retryDelay = FIRST_RETRY;

  constructor(
    private readonly ports: OutboxPorts,
    private revision: number,
  ) {}

  /** Send again what a previous window could not. */
  recover(waiting: Waiting): void {
    this.revision = waiting.revision;
    this.moves = [...waiting.moves];
    void this.pump();
  }

  moveTo(anchor: Anchor): void {
    this.moves.push({ anchor, eventId: this.ports.newId() });
    this.remember();
    void this.pump();
  }

  /** Settle a conflict: keep this window's place, or accept the other one. */
  resolve(keep: "mine" | "theirs"): void {
    if (!this.stopped) return;
    const mine = this.moves.at(-1);
    this.revision = this.theirs?.revision ?? 0;
    this.moves = keep === "mine" && mine ? [{ ...mine, eventId: this.ports.newId() }] : [];
    this.stopped = false;
    this.theirs = null;
    this.remember();
    if (this.moves.length) void this.pump();
    else this.ports.onStatus("saved", null);
  }

  private async pump(): Promise<void> {
    if (this.sending || this.stopped) return;
    const move = this.moves[0];
    if (!move) return;
    this.sending = true;
    this.ports.onStatus("saving", null);
    const outcome = await this.ports.send(move, this.revision);
    this.sending = false;

    switch (outcome.kind) {
      case "saved":
        this.revision = outcome.revision;
        this.retryDelay = FIRST_RETRY;
        this.moves.shift();
        break;
      case "refused": // the place no longer exists, so trying again cannot help
        this.moves.shift();
        break;
      case "conflict":
        this.stopped = true;
        this.theirs = outcome.current;
        this.ports.onStatus("conflict", outcome.current);
        return;
      case "unreachable":
        // The first move may have arrived with its reply lost. It must be retried as it is.
        if (this.moves.length > 2) this.moves = [this.moves[0]!, this.moves.at(-1)!];
        this.remember();
        this.ports.onStatus("waiting", null);
        this.ports.later(() => void this.pump(), this.retryDelay);
        this.retryDelay = Math.min(SLOWEST_RETRY, this.retryDelay * 2);
        return;
    }
    this.remember();
    if (this.moves.length) await this.pump();
    else this.ports.onStatus("saved", null);
  }

  private remember(): void {
    this.ports.store(this.moves.length ? { revision: this.revision, moves: this.moves } : null);
  }
}
