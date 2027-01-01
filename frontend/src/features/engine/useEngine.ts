/** What the engine can do right now. Watched closely only while something is being installed. */
import { useQuery } from "@tanstack/react-query";
import { type Language, readEngine } from "../../api/engine";
import type { Pack } from "../../api/types";
import { setNaturalVoices } from "../../platform/voices";
import { useWriter } from "../writing/useOptions";

export const isBusy = (pack: Pack) => pack.state === "downloading" || pack.state === "preparing";

export function useEngine() {
  const { data } = useQuery({
    queryKey: ["engine"],
    queryFn: async () => {
      const engine = await readEngine();
      setNaturalVoices(engine.packs);
      return engine;
    },
    refetchInterval: (query) => (query.state.data?.packs.some(isBusy) ? 1_000 : false),
  });
  return { isKnown: data !== undefined, isRunning: !!data?.is_running, packs: data?.packs ?? [] };
}

export interface Translator {
  target: Language;
  isReady: boolean;
}

const OTHER_SIDE: Record<string, Language> = { en: "fr", fr: "en" };

/** How a book in this language can be translated, or null when nobody here could ever do it. */
export function useTranslator(language: string): Translator | null {
  const { packs } = useEngine();
  const writer = useWriter("translate_with");
  const target = OTHER_SIDE[language.slice(0, 2)];
  if (!target) return null;
  const pack = packs.find((p) => p.kind === "translation" && p.language === language);
  if (!pack && !writer) return null;
  return { target, isReady: pack?.state === "ready" || writer !== null };
}

export const languageName = (code: string) =>
  new Intl.DisplayNames("en", { type: "language" }).of(code) ?? code;
