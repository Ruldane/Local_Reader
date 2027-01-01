/** The voices of this PC, through the browser. Online voices are never used. */
import type { SpeechEngine } from "../core/narrator";
import type { Voice } from "../core/voices";

const isSupported = () => "speechSynthesis" in window;

export function deviceVoices(): Voice[] {
  return localVoices().map((voice) => ({
    id: voice.voiceURI,
    name: voice.name.replace(/^Microsoft /, "").replace(/ - .*$/, ""),
    language: voice.lang,
    isNatural: false,
    isDefault: voice.default,
  }));
}

/** Browsers load voices late, so callers are told when the list changes. */
export function onDeviceVoicesChanged(listener: () => void): () => void {
  if (!isSupported()) return () => {};
  speechSynthesis.addEventListener("voiceschanged", listener);
  return () => speechSynthesis.removeEventListener("voiceschanged", listener);
}

/** `settings.voice` must be the id of a voice of this list. */
export function deviceSpeech(): SpeechEngine {
  let current: SpeechSynthesisUtterance | null = null;
  return {
    speak(text, settings, events) {
      const voice = localVoices().find((known) => known.voiceURI === settings.voice);
      if (!voice) {
        events.onError();
        return;
      }
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.voice = voice;
      utterance.lang = voice.lang;
      utterance.rate = settings.rate;
      utterance.onboundary = (event) => event.name === "word" && events.onWord(event.charIndex);
      // Some browsers list voices but play nothing: they end a sentence that never started.
      let hasStarted = false;
      utterance.onstart = () => {
        hasStarted = true;
      };
      utterance.onend = () => (hasStarted ? events.onEnd() : events.onError());
      utterance.onerror = (event) => {
        if (event.error !== "canceled" && event.error !== "interrupted") events.onError();
      };
      current = utterance; // browsers drop events of an utterance nobody holds
      speechSynthesis.speak(utterance);
    },
    stop() {
      if (!current) return;
      current.onend = current.onerror = current.onboundary = null;
      current = null;
      speechSynthesis.cancel();
    },
  };
}

function localVoices(): SpeechSynthesisVoice[] {
  if (!isSupported()) return [];
  return speechSynthesis.getVoices().filter((voice) => voice.localService);
}
