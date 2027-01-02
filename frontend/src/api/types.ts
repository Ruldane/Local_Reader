/** Short names for the generated contracts. */
import type { components } from "./schema";

type Schemas = components["schemas"];

export type Anchor = Schemas["AnchorJson"];
export type Span = Schemas["SpanJson"];
export type Progress = Schemas["ProgressOut"];
export type Book = Schemas["BookOut"];
export type BookOnPile = Schemas["BookOnPileOut"];
export type BookDetails = Schemas["BookDetailsOut"];
export type Chapter = Schemas["ChapterOut"];
export type Block = Schemas["BlockOut"];
export type Highlight = Schemas["HighlightOut"];
export type HighlightColor = Schemas["HighlightColor"];
export type WordRange = Schemas["WordRangeOut"];
export type Channel = Schemas["Channel"];
export type Space = Schemas["Space"];
export type Shelf = Schemas["ShelfOut"];
export type Note = Schemas["NoteOut"];
/** A section, its chapter or the part that holds it, as something to summarize. */
export type Unit = Schemas["UnitOut"];
export type Session = Schemas["SessionOut"];
export type SearchHit = Schemas["SearchHitOut"];
export type Preferences = Schemas["PreferencesOut"];
export type PreferenceValues = Schemas["ResolvedValues"];
export type PreferenceChange = Schemas["PreferenceValues"];
export type Scope = Schemas["Scope"];
export type RestoreReport = Schemas["RestoreOut"];
export type Pack = Schemas["PackOut"];
export type Engine = Schemas["EngineOut"];
export type Writer = Schemas["WriterOut"];
export type WriterChoice = Schemas["OptionsIn"];
export type WriterOptions = Schemas["OptionsOut"];
export type WritingRequest = Schemas["RequestOut"];
export type Material = Schemas["MaterialOut"];
export type DriveFile = Schemas["DriveFileOut"];
export type Drive = Schemas["DriveOut"];
