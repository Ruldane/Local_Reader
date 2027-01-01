const WORDS_PER_MINUTE = 240;

export function readingTime(words: number): string {
  const minutes = Math.max(1, Math.round(words / WORDS_PER_MINUTE));
  return minutes < 90 ? `${minutes} min` : `${Math.round(minutes / 60)} hours`;
}
