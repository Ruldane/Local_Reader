/** The voices installed on this PC, through the browser. Online voices are never used. */
import type { SpeechEngine } from "../core/narrator";

export const canSpeak = () => "speechSynthesis" in window;

export interface Voice {
  id: string;
  name: string;
  language: string;
}

export function installedVoices(): Voice[] {
  if (!canSpeak()) return [];
  return localVoices().map((voice) => ({
    id: voice.voiceURI,
    name: voice.name.replace(/^Microsoft /, "").replace(/ - .*$/, ""),
    language: voice.lang,
  }));
}

/** Browsers load voices late, so callers are told when the list changes. */
export function onVoicesChanged(listener: () => void): () => void {
  if (!canSpeak()) return () => {};
  speechSynthesis.addEventListener("voiceschanged", listener);
  return () => speechSynthesis.removeEventListener("voiceschanged", listener);
}

/** The chosen voice, or the first one that speaks the language of the book. */
export function pickVoice(chosen: string, language: string): SpeechSynthesisVoice | null {
  const voices = localVoices();
  const speaks = (voice: SpeechSynthesisVoice) => voice.lang.toLowerCase().startsWith(language);
  return (
    voices.find((voice) => voice.voiceURI === chosen && (speaks(voice) || language === "und")) ??
    voices.find(speaks) ??
    voices.find((voice) => voice.voiceURI === chosen) ??
    voices.find((voice) => voice.default) ??
    voices[0] ??
    null
  );
}

export function deviceSpeech(language: string): SpeechEngine {
  let current: SpeechSynthesisUtterance | null = null;
  return {
    speak(text, settings, events) {
      const voice = pickVoice(settings.voice, language);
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
  return speechSynthesis.getVoices().filter((voice) => voice.localService);
}
