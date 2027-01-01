/** Natural voices and translation. All optional: the engine may be off, or have nothing installed. */
import { request } from "./http";
import type { Engine, Pack } from "./types";

export type Language = "en" | "fr";

export const readEngine = () => request<Engine>("GET", "/engine");
export const installPack = (pack: string) => request<Pack>("POST", `/engine/packs/${pack}/install`);
export const removePack = (pack: string) => request<Pack>("DELETE", `/engine/packs/${pack}`);

export const makeSpeech = (voice: string, text: string) =>
  request<Blob>("POST", `/engine/voices/${voice}/speech`, { body: { text }, expect: "blob" });

export const translate = (book: string, target: Language, sentences: string[]) =>
  request<{ sentences: string[] }>("POST", `/books/${book}/translations`, {
    body: { target, sentences },
  });
