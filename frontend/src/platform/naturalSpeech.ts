/** Natural voices: the engine on this PC makes the sound of a sentence, the browser plays it. */
import { makeSpeech } from "../api/engine";
import type { SpeechEngine, SpeechSettings } from "../core/narrator";
import { wordAt } from "../core/voices";

const MOST_KEPT = 30;

export function naturalSpeech(): SpeechEngine {
  const sounds = new Map<string, Promise<string>>();
  let player: HTMLAudioElement | null = null;
  let take = 0;

  /** The speed is not part of the sound, so changing it makes nothing again. */
  function soundOf(text: string, { voice }: SpeechSettings): Promise<string> {
    const key = `${voice}\n${text}`;
    const known = sounds.get(key);
    if (known) return known;
    const made = makeSpeech(voice, text).then((sound) => URL.createObjectURL(sound));
    sounds.set(key, made);
    made.catch(() => sounds.delete(key));
    if (sounds.size > MOST_KEPT) {
      const [oldest, sound] = sounds.entries().next().value!;
      sounds.delete(oldest);
      void sound.then(URL.revokeObjectURL, () => {});
    }
    return made;
  }

  return {
    speak(text, settings, events) {
      const mine = ++take;
      const isOver = () => mine !== take;
      void soundOf(text, settings)
        .then(async (address) => {
          if (isOver()) return;
          const audio = new Audio(address);
          player = audio;
          audio.playbackRate = settings.rate;
          audio.ontimeupdate = () => {
            if (!isOver() && audio.duration > 0)
              events.onWord(wordAt(text, audio.currentTime / audio.duration));
          };
          audio.onended = () => !isOver() && events.onEnd();
          await audio.play();
        })
        .catch(() => !isOver() && events.onError());
    },
    prepare(text, settings) {
      void soundOf(text, settings).catch(() => {});
    },
    stop() {
      take++;
      player?.pause();
      player = null;
    },
  };
}
