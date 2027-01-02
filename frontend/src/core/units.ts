/** Saying how long a chapter is, and how much of it was read. */
const WORDS_PER_PAGE = 250;

export function pagesOf({ sections, words }: { sections: number; words: number }): string {
  const pages = Math.max(1, Math.round(words / WORDS_PER_PAGE));
  const length = `About ${pages} ${pages === 1 ? "page" : "pages"}`;
  return sections > 1 ? `${length} in ${sections} sections` : length;
}

export function shareRead(share: number): string {
  if (share >= 0.98) return "You have read all of it.";
  const read = share < 0.01 ? "You have not read it yet" : `You have read ${percent(share)}`;
  return `${read}. The summary also tells what you have not read.`;
}

const percent = (share: number) => `${Math.round(100 * share)}% of it`;
