/** What the engine can do right now. Watched closely only while something is being installed. */
import { useQuery } from "@tanstack/react-query";
import { type Language, readEngine } from "../../api/engine";
import type { Pack } from "../../api/types";
import { setNaturalVoices } from "../../platform/voices";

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

/** How a book in this language can be translated, or null when no pack could ever do it. */
export function useTranslator(language: string): Translator | null {
  const { packs } = useEngine();
  const pack = packs.find((p) => p.kind === "translation" && p.language === language);
  return pack ? { target: pack.target as Language, isReady: pack.state === "ready" } : null;
}

export const languageName = (code: string) =>
  new Intl.DisplayNames("en", { type: "language" }).of(code) ?? code;
