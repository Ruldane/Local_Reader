import { expect, test } from "vitest";
import { pickVoice, type Voice, wordAt } from "../src/core/voices";

const voice = (id: string, language: string, isNatural = false, isDefault = false): Voice => ({
  id,
  name: id,
  language,
  isNatural,
  isDefault,
});
const julie = voice("julie", "fr-FR", false, true);
const siwis = voice("siwis", "fr", true);
const lj = voice("lj", "en", true);

test("the voice follows the language, and a natural one comes first", () => {
  expect(pickVoice([julie, siwis, lj], "", "fr")).toBe(siwis);
  expect(pickVoice([julie, siwis, lj], "julie", "fr")).toBe(julie);
  expect(pickVoice([julie, siwis, lj], "julie", "en")).toBe(lj);
});

test("without a fitting voice, the chosen one speaks, then the default one", () => {
  expect(pickVoice([siwis, julie], "siwis", "en")).toBe(siwis);
  expect(pickVoice([siwis, julie], "", "en")).toBe(julie);
  expect(pickVoice([], "", "en")).toBeNull();
});

test("the place in a sound is the start of a word, never past the end", () => {
  const text = "She left the letter";
  expect(wordAt(text, 0)).toBe(0);
  expect(text.slice(wordAt(text, 0.5))).toBe("the letter");
  expect(text.slice(wordAt(text, 1))).toBe("letter");
  expect(text.slice(wordAt(text, 7))).toBe("letter");
});
