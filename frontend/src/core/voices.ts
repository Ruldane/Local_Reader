/** Choosing a voice among those of the PC and the natural ones the reader installed. */

export interface Voice {
  id: string;
  name: string;
  language: string;
  isNatural: boolean;
  isDefault: boolean;
}

export const speaks = (voice: Voice, language: string) =>
  voice.language.toLowerCase().startsWith(language);

/** The chosen voice if it speaks the language, then a natural one, then whatever can speak. */
export function pickVoice(voices: Voice[], chosen: string, language: string): Voice | null {
  const mine = voices.find((voice) => voice.id === chosen);
  if (mine && (speaks(mine, language) || language === "und")) return mine;
  const fitting = voices.filter((voice) => speaks(voice, language));
  return (
    fitting.find((voice) => voice.isNatural) ??
    fitting[0] ??
    mine ??
    voices.find((voice) => voice.isDefault) ??
    voices[0] ??
    null
  );
}

/**
 * The word being said after this share of the sound, as an offset in the text. Natural voices
 * do not tell where they are. Words have about the same pace, and being a word early is better
 * than skipping one, so this always answers with the start of a word.
 */
export function wordAt(text: string, share: number): number {
  const reached = Math.floor(text.length * Math.min(1, Math.max(0, share)));
  return text.lastIndexOf(" ", reached - 1) + 1;
}
