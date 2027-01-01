/** Summaries and translations made by Claude, GPT, Claude Code or Codex. Off by default. */
import type { Language } from "./engine";
import { request } from "./http";
import type { Material, WriterChoice, WriterOptions, WritingRequest } from "./types";

export const readOptions = () => request<WriterOptions>("GET", "/options");
export const chooseWriters = (choice: WriterChoice) =>
  request<WriterOptions>("PUT", "/options", { body: choice });

/** Exactly what would be sent for this note, and about what it would cost. */
export const readMaterial = (note: string) => request<Material>("GET", `/notes/${note}/material`);

export const askSummary = (note: string) =>
  request<WritingRequest>("POST", `/notes/${note}/summary`);
export const askTranslation = (
  book: string,
  chapter: number,
  target: Language,
  sentences: string[],
) =>
  request<WritingRequest>("POST", `/books/${book}/chapters/${chapter}/translation`, {
    body: { target, sentences },
  });

export const listRequests = (book: string) =>
  request<WritingRequest[]>("GET", `/books/${book}/requests`);
export const cancelRequest = (id: string) => request<void>("DELETE", `/requests/${id}`);
