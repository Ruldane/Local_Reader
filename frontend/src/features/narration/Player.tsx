/** The transport bar. It lives below every layout, so turning pages never stops the voice. */
import { useEffect, useState, useSyncExternalStore } from "react";
import type { PreferenceChange, PreferenceValues } from "../../api/types";
import { START } from "../../core/places";
import { Button } from "../../design/controls";
import { canSpeak, installedVoices, onVoicesChanged, pickVoice } from "../../platform/speech";
import styles from "./Player.module.css";
import type { Narration } from "./useNarration";

interface Props {
  narration: Narration;
  language: string;
  values: PreferenceValues;
  isAway: boolean;
  onPlay(): void;
  onPlayHere(): void;
  onReturn(): void;
  onChange(change: PreferenceChange): void;
}

export function Player(props: Props) {
  const { narration, language, values, isAway, onPlay, onPlayHere, onReturn, onChange } = props;
  const { narrator, isActive, status, previewing } = narration;
  const voices = useVoices();
  const [showsSettings, setShowsSettings] = useState(false); // only matters on narrow screens

  if (!canSpeak() || voices.length === 0) {
    return (
      <p className={styles.notice}>
        No voice is installed on this PC. Add one in Windows, under Settings, Time and language,
        Speech.
      </p>
    );
  }

  const isOver = status === "finished";
  const main = isActive
    ? "Pause"
    : isOver
      ? "Listen again"
      : narration.place
        ? "Resume listening"
        : "Listen from here";
  return (
    <div className={styles.player} role="group" aria-label="Narration">
      <Button
        look="primary"
        className={styles.main}
        onClick={() => {
          if (isActive) narrator.pause();
          else if (isOver) void narrator.playFrom(START);
          else onPlay();
        }}
      >
        <Glyph name={isActive ? "pause" : "play"} />
        {main}
      </Button>
      {narration.sentence && (
        <>
          <Button
            look="plain"
            onClick={() => void narrator.skip("back")}
            aria-label="Previous sentence"
          >
            <Glyph name="back" />
          </Button>
          <Button
            look="plain"
            onClick={() => void narrator.skip("forward")}
            aria-label="Next sentence"
          >
            <Glyph name="forward" />
          </Button>
        </>
      )}
      {isAway && (
        <div className={styles.away}>
          <Button look="plain" onClick={onReturn}>
            Return to the voice
          </Button>
          <Button look="plain" onClick={onPlayHere}>
            Listen from this page
          </Button>
        </div>
      )}
      <Button
        look="plain"
        className={styles.more}
        aria-expanded={showsSettings}
        onClick={() => setShowsSettings(!showsSettings)}
      >
        Voice settings
      </Button>
      <div className={styles.settings} data-open={showsSettings}>
        <label className={styles.follow}>
          <input
            type="checkbox"
            checked={values.follow}
            onChange={(event) => onChange({ follow: event.target.checked })}
          />
          Turn pages with the voice
        </label>
        <VoiceSelect
          voices={voices}
          language={language}
          chosen={values.voice}
          onChange={(voice) => onChange({ voice })}
        />
        <label className={styles.select}>
          <span>Speed</span>
          <select
            value={values.rate}
            onChange={(event) => onChange({ rate: Number(event.target.value) })}
          >
            {SPEEDS.map((speed) => (
              <option key={speed} value={speed}>
                {speed}×
              </option>
            ))}
          </select>
        </label>
        <SleepTimer onSleep={() => narrator.pause()} isPlaying={isActive} />
      </div>
      <span role="status" className="visually-hidden">
        {previewing ? "Reading your selection" : STATUS[status]}
      </span>
      {status === "failed" && (
        <p role="alert">
          No sound came out. Try another voice, or open Local Reader in Chrome or Edge.
        </p>
      )}
    </div>
  );
}

const SPEEDS = [0.7, 0.8, 0.9, 1, 1.1, 1.2, 1.35, 1.5, 1.75, 2];
const STATUS = {
  silent: "",
  loading: "Preparing the voice",
  playing: "Listening",
  paused: "Paused",
  finished: "End of the book",
  failed: "The voice stopped",
};

type VoiceList = ReturnType<typeof installedVoices>;
let knownVoices: VoiceList = [];

function useVoices(): VoiceList {
  return useSyncExternalStore(onVoicesChanged, () => {
    const next = installedVoices();
    if (next.length !== knownVoices.length) knownVoices = next;
    return knownVoices;
  });
}

interface VoiceSelectProps {
  voices: VoiceList;
  language: string;
  chosen: string;
  onChange(voice: string): void;
}

function VoiceSelect({ voices, language, chosen, onChange }: VoiceSelectProps) {
  const active = pickVoice(chosen, language)?.voiceURI ?? "";
  const fitting = voices.filter((voice) => voice.language.toLowerCase().startsWith(language));
  const offered = fitting.length ? fitting : voices;
  return (
    <label className={styles.select}>
      <span>{fitting.length ? "Voice" : `No ${languageName(language)} voice`}</span>
      <select value={active} onChange={(event) => onChange(event.target.value)}>
        {offered.map((voice) => (
          <option key={voice.id} value={voice.id}>
            {voice.name} ({voice.language})
          </option>
        ))}
      </select>
    </label>
  );
}

function SleepTimer({ onSleep, isPlaying }: { onSleep(): void; isPlaying: boolean }) {
  const [minutes, setMinutes] = useState(0);
  useEffect(() => {
    if (!minutes || !isPlaying) return;
    const timer = setTimeout(() => {
      onSleep();
      setMinutes(0);
    }, minutes * 60_000);
    return () => clearTimeout(timer);
    // The timer starts when the choice or the play state changes, not on every sentence.
  }, [minutes, isPlaying]);
  return (
    <label className={styles.select}>
      <span>Stop after</span>
      <select value={minutes} onChange={(event) => setMinutes(Number(event.target.value))}>
        <option value={0}>Never</option>
        {[15, 30, 45, 60].map((choice) => (
          <option key={choice} value={choice}>
            {choice} min
          </option>
        ))}
      </select>
    </label>
  );
}

const languageName = (code: string) =>
  new Intl.DisplayNames("en", { type: "language" }).of(code) ?? code;

const SHAPES = {
  play: "M7 4v16l13-8z",
  pause: "M6 4h4v16H6zM14 4h4v16h-4z",
  back: "M18 5v14l-9-7zM6 5h2.5v14H6z",
  forward: "M6 5v14l9-7zM15.500 5H18v14h-2.500z",
};

function Glyph({ name }: { name: keyof typeof SHAPES }) {
  return (
    <svg viewBox="0 0 24 24" width="18" height="18" fill="currentColor" aria-hidden="true">
      <path d={SHAPES[name]} />
    </svg>
  );
}
