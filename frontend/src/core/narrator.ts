/**
 * Reads a book aloud, sentence by sentence, without knowing where the voice comes from.
 *
 * Every start or stop opens a new "take". Whatever an older take still has to say is ignored,
 * so a late answer can never restart the sound or move the bookmark.
 */
import type { Anchor, Span } from "../api/types";
import { toCodePoints } from "./places";
import { remainder, type Sentence } from "./sentences";

export interface SpeechSettings {
  voice: string;
  rate: number;
}

export interface SpeechEngine {
  speak(
    text: string,
    settings: SpeechSettings,
    events: { onWord(utf16Offset: number): void; onEnd(): void; onError(): void },
  ): void;
  stop(): void;
}

export interface SentenceSource {
  /** The sentence at this place, or the next one. Null after the end of the book. */
  at(place: Anchor): Promise<Sentence | null>;
  before(sentence: Sentence): Promise<Sentence | null>;
}

export type NarrationStatus = "silent" | "loading" | "playing" | "paused" | "finished" | "failed";

export interface NarrationState {
  status: NarrationStatus;
  sentence: Sentence | null;
  /** The last word that was really spoken. */
  place: Anchor | null;
  previewing: boolean;
}

interface Listeners {
  onState(state: NarrationState): void;
  /** The voice reached a new place worth saving. */
  onPlace(place: Anchor): void;
  /** A stretch of the book was spoken to its end, or up to a pause. */
  onSpoken(span: Span, seconds: number): void;
}

export class Narrator {
  private take = 0;
  private previewTake = 0;
  private startedAt = 0;
  private startedFrom: Anchor | null = null;
  private resumeAfterPreview = false;
  private state: NarrationState;

  constructor(
    private readonly engine: SpeechEngine,
    private readonly source: SentenceSource,
    private readonly listeners: Listeners,
    private settings: SpeechSettings,
    savedPlace: Anchor | null,
    private readonly now: () => number = () => performance.now(),
  ) {
    const status = savedPlace ? "paused" : "silent";
    this.state = { status, sentence: null, place: savedPlace, previewing: false };
  }

  async playFrom(place: Anchor): Promise<void> {
    const take = this.interrupt();
    this.update({ status: "loading", place, previewing: false });
    let sentence: Sentence | null;
    try {
      sentence = await this.source.at(place);
    } catch {
      if (take === this.take) this.update({ status: "failed" });
      return;
    }
    if (take !== this.take) return;
    if (!sentence) {
      this.update({ status: "finished", sentence: null });
      return;
    }
    this.speak(sentence, place, take);
  }

  pause(): void {
    this.resumeAfterPreview = false;
    if (this.state.status !== "playing" && this.state.status !== "loading") return;
    this.interrupt();
    this.update({ status: "paused" });
    if (this.state.place) this.listeners.onPlace(this.state.place);
  }

  async resume(): Promise<void> {
    if (this.state.place) await this.playFrom(this.state.place);
  }

  async skip(direction: "back" | "forward"): Promise<void> {
    const { sentence } = this.state;
    if (!sentence) return;
    if (direction === "forward") {
      await this.playFrom({ block: sentence.block, offset: sentence.end });
      return;
    }
    const take = this.take;
    const previous = (await this.source.before(sentence)) ?? sentence;
    if (take === this.take) await this.playFrom({ block: previous.block, offset: previous.start });
  }

  /** A new voice or speed continues from the last spoken word. */
  change(settings: SpeechSettings): void {
    const same = settings.voice === this.settings.voice && settings.rate === this.settings.rate;
    this.settings = settings;
    if (!same && this.state.status === "playing" && !this.state.previewing) void this.resume();
  }

  /** Speak a selection on its own. The main narration holds, then goes on if it was playing. */
  preview(text: string): void {
    const wasPlaying = this.state.status === "playing" || this.state.status === "loading";
    const goOn = this.state.previewing ? this.resumeAfterPreview : wasPlaying;
    this.interrupt();
    this.resumeAfterPreview = goOn;
    const preview = ++this.previewTake;
    const close = () => {
      if (preview === this.previewTake) this.closePreview();
    };
    this.update({ previewing: true, status: wasPlaying ? "paused" : this.state.status });
    this.engine.speak(text, this.settings, { onWord: () => {}, onEnd: close, onError: close });
  }

  closePreview(): void {
    if (!this.state.previewing) return;
    this.previewTake++;
    this.engine.stop();
    this.update({ previewing: false });
    if (this.resumeAfterPreview) void this.resume();
    this.resumeAfterPreview = false;
  }

  stop(): void {
    this.pause();
    this.interrupt();
  }

  private speak(sentence: Sentence, from: Anchor, take: number): void {
    const text = remainder(sentence, from);
    const offset = sentence.end - toCodePoints(text, text.length);
    const place = { block: sentence.block, offset };
    this.startedAt = this.now();
    this.startedFrom = place;
    this.update({ status: "playing", sentence, place });
    this.listeners.onPlace(place);
    this.engine.speak(text, this.settings, {
      onWord: (utf16) => {
        if (take !== this.take) return;
        this.update({
          place: { block: sentence.block, offset: offset + toCodePoints(text, utf16) },
        });
      },
      onEnd: () => {
        if (take !== this.take) return;
        const end = { block: sentence.block, offset: sentence.end };
        this.update({ place: end });
        void this.playFrom(end);
      },
      onError: () => {
        if (take !== this.take) return;
        this.interrupt();
        this.update({ status: "failed" });
      },
    });
  }

  /** Silence the current take, credit what it said, and open a new one. */
  private interrupt(): number {
    const { place } = this.state;
    const from = this.startedFrom;
    if (from && place && place.block === from.block && place.offset > from.offset) {
      this.listeners.onSpoken({ start: from, end: place }, (this.now() - this.startedAt) / 1000);
    }
    this.startedFrom = null;
    this.previewTake++;
    this.engine.stop();
    return ++this.take;
  }

  private update(change: Partial<NarrationState>): void {
    this.state = { ...this.state, ...change };
    this.listeners.onState(this.state);
  }
}
