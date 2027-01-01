# Architecture

For anyone about to change Local Reader. The [README](../README.md) says what the app does. This page says where things go and why.

## The rule

Code points inward. A file may import from its own layer or from a layer further in, never the reverse.

| Layer | Holds | May import |
| --- | --- | --- |
| `domain` | Decisions: is this page read, which bookmark wins, which sentence matters | Standard Python only |
| `use_cases` | The order of steps for one action | `domain`, and the ports it declares |
| `adapters` | EPUB, PDF, text, PostgreSQL, files | `domain`, and its library |
| `web` | HTTP requests and replies | Everything |

`use_cases/ports.py` says what a use case needs from storage, in reading words (`lock`, `save`, `last_finished_at`). The PostgreSQL adapters provide it. `web/dependencies.py` joins the two and opens one transaction per request, so an action is saved whole or not at all.

The interface follows the same rule. `core` has no React and no browser calls: it receives a clock, a voice or a sender. That is why narration and saving are tested without a page or a sound.

## One page turn

```mermaid
sequenceDiagram
  actor You
  participant Layout as SpreadLayout
  participant Outbox as core/progressOutbox
  participant Route as web/routes/progress
  participant Case as use_cases/move_bookmark
  participant Rule as domain/progress
  participant DB as PostgreSQL
  You->>Layout: right arrow
  Layout->>Outbox: moveTo(anchor)
  Outbox->>Outbox: write it in browser storage
  Outbox->>Route: PUT progress, expected revision 6
  Route->>Case: move_bookmark
  Case->>DB: lock the bookmark
  Case->>Rule: accept_write(current, write)
  Rule-->>Case: revision 7, or a conflict
  Case->>DB: save
  Route-->>Outbox: revision 7
  Outbox->>Outbox: clear browser storage
```

Meanwhile `core/readingClock` measures how long the page that just left was visible. The server compares that time with the number of words and decides whether to sew it.

## Ideas worth knowing

**Anchor.** A place in a book is a block number and a character offset, not a page number. Pages change with the text size, anchors do not. Bookmarks, highlights, search results and narration all use them.

**Two bookmarks.** `visual` and `audio` are separate. Moving one never moves the other, unless "Turn pages with the voice" is on. Turning a page by hand pauses that, and "Return to the voice" brings it back.

**Revision.** Every bookmark counts its moves. A window that saves with an old number gets a 409 and the current place, and the reader chooses. Each move also has its own id, so sending it twice is harmless.

**Coverage.** A bookmark says where you are. Coverage says what you read. The thread, the percentage sewn and the session note come from coverage.

**Preferences.** Three layers: everywhere, shelf, book. The narrowest wins, setting by setting. The server also returns where each value comes from, which is how the Look panel can offer "Only this book. Undo".

## Where does my change go?

| You want to | Touch |
| --- | --- |
| Open a new format | A new file in `adapters/documents`, and its entry where formats are listed |
| Change what counts as read | `domain/coverage.py` |
| Change the session note | `domain/session_note.py` |
| Add a setting | `SETTINGS` in `domain/preferences.py`, then `features/look` |
| Add a layout | A component in `features/reader`, `layout.ts`, and the `layout` setting |
| Add a color theme | `design/tokens.css`, and the `theme` setting |
| Use another voice engine | Implement `SpeechEngine` from `core/narrator.ts` in `platform` |
| Change the database | A new file in `backend/migrations/versions` |

After changing a route, run `npm run contracts`. The TypeScript types come from the API, so a mismatch fails the type check.

## Choices that differ from the plan

[`LISEUSE_LOCALE_PLAN.md`](../LISEUSE_LOCALE_PLAN.md) is the original plan, for the whole project. This version differs on a few points:

| Plan | Here | Why |
| --- | --- | --- |
| Offline voices with Piper | Voices already on the PC | No model to download, works at once |
| Waiting moves in IndexedDB | `localStorage` | At most a few small records |
| Several database roles | One role, no published port | One user on one PC |
| Nested shelves | One level of shelves | Simpler, until someone needs more |
| Notes always in English | Key sentences left out for other languages | There is no translation yet, and the note says so |
