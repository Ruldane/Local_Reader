/** Every voice that can read aloud here, and one engine that speaks with any of them. */
import type { Pack } from "../api/types";
import type { SpeechEngine, SpeechSettings } from "../core/narrator";
import { pickVoice, type Voice } from "../core/voices";
import { deviceSpeech, deviceVoices, onDeviceVoicesChanged } from "./deviceSpeech";
import { naturalSpeech } from "./naturalSpeech";

const listeners = new Set<() => void>();
let natural: Voice[] = [];
let known: Voice[] = [];

/** Called when packs are installed or removed. */
export function setNaturalVoices(packs: Pack[]): void {
  natural = packs
    .filter((pack) => pack.kind === "voice" && pack.state === "ready")
    .map(({ id, name, language }) => ({
      id,
      name: `${name}, natural`,
      language,
      isNatural: true,
      isDefault: false,
    }));
  for (const listener of listeners) listener();
}

/** The same array until something changes, as React expects. */
export function allVoices(): Voice[] {
  const next = [...natural, ...deviceVoices()];
  const ids = (voices: Voice[]) => voices.map((voice) => voice.id).join("\n");
  if (ids(next) !== ids(known)) known = next;
  return known;
}

export function onVoicesChanged(listener: () => void): () => void {
  listeners.add(listener);
  const stop = onDeviceVoicesChanged(listener);
  return () => {
    listeners.delete(listener);
    stop();
  };
}

export const canSpeak = () => allVoices().length > 0;

/** Speaks with the voice that fits each request, natural or not. */
export function speech(): SpeechEngine {
  const engines = { natural: naturalSpeech(), device: deviceSpeech() };
  const find = (settings: SpeechSettings) => {
    const voice = pickVoice(allVoices(), settings.voice, settings.language);
    return voice && { voice, settings: { ...settings, voice: voice.id } };
  };
  return {
    speak(text, settings, events) {
      const found = find(settings);
      if (!found) {
        events.onError();
        return;
      }
      const engine = found.voice.isNatural ? engines.natural : engines.device;
      engine.speak(text, found.settings, events);
    },
    prepare(text, settings) {
      const found = find(settings);
      if (found?.voice.isNatural) engines.natural.prepare!(text, found.settings);
    },
    stop() {
      engines.natural.stop();
      engines.device.stop();
    },
  };
}
