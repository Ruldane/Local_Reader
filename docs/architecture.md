# Architecture

For anyone about to change Local Reader. The [README](../README.md) says what the app does. This page says where things go and why.

## The rule

Code points inward. A file may import from its own layer or from a layer further in, never the reverse.

| Layer | Holds | May import |
| --- | --- | --- |
| `domain` | Decisions: is this page read, which bookmark wins, which sentence matters | Standard Python only |
| `use_cases` | The order of steps for one action | `domain`, and the ports it declares |
| `adapters` | One reader per file format, SQLite, files, Google Drive | `domain`, and its library |
| `web` | HTTP requests and replies | Everything |

`use_cases/ports.py` says what a use case needs from storage, in reading words (`lock`, `save`, `last_finished_at`). The SQLite adapters provide it. `web/dependencies.py` joins the two and opens one transaction per request, so an action is saved whole or not at all.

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
  participant DB as SQLite
  You->>Layout: right arrow
  Layout->>Outbox: moveTo(anchor)
  Outbox->>Outbox: write it in browser storage
  Outbox->>Route: PUT progress, expected revision 6
  Route->>Case: move_bookmark
  Case->>DB: read the bookmark
  Case->>Rule: accept_write(current, write)
  Rule-->>Case: revision 7, or a conflict
  Case->>DB: save
  Route-->>Outbox: revision 7
  Outbox->>Outbox: clear browser storage
```

Meanwhile `core/readingClock` measures how long the page that just left was visible. The server compares that time with the number of words and decides whether to sew it.

## One summary by an agent

```mermaid
sequenceDiagram
  actor You
  participant App as Local Reader
  participant Helper as scripts/agents.mjs
  participant Agent as Claude Code or Codex
  You->>App: Write the summary
  App->>App: save a request, waiting
  Helper->>App: anything for me?
  App-->>Helper: this request
  Helper->>Agent: start, with this one task
  Agent->>App: reader_read_request (MCP)
  App-->>Agent: the guide, and the lines that were read
  Agent->>App: reader_submit_summary
  App->>App: check_summary
  App-->>Agent: what to correct, or saved
  App-->>You: the note
```

With an API key the path is the same, without the helper: `use_cases/write_online.py` takes the request and calls the service. Both end in `use_cases/keep_writing.py`, so **one door checks everything**, whoever wrote it.

## Two ways to start, one app

```mermaid
flowchart LR
  start["npm start"] --> keeper["scripts/keep-running.mjs<br/>in the background"]
  keeper --> reader["reader<br/>port 4400"]
  keeper --> engine["engine<br/>a free port"]
  keeper --> agents["scripts/agents.mjs"]
  docker["npm run docker"] --> containers["the same reader and engine,<br/>in two containers"]
  reader --> home[("LocalReader<br/>reader.db, books, packs, logs")]
  containers --> volumes[("Docker volumes")]
```

The Python code is the same and does not know where it runs. Only the environment changes: where the library is, where the engine answers.

**The keeper.** It starts a program again when it stops, and ends everything when `running.json` goes away or names another run. Each program also ends when its line to the keeper closes, so nothing stays behind if the keeper itself disappears.

**The engine key.** Outside Docker the engine listens on a port of the PC, which any web page could call. `npm start` invents a word for each run, and the engine answers nobody without it.

**Packages.** `uv.lock` is the source. Docker installs from it. `npm start` uses pip, with the exact lists made from it by `npm run packages`, fingerprints included. A test checks that they agree.

## Ideas worth knowing

**Anchor.** A place in a book is a block number and a character offset, not a page number. Pages change with the text size, anchors do not. Bookmarks, highlights, search results and narration all use them.

**Space.** `books` or `documents`, chosen by the reader and never guessed from the format, because a PDF can be either. Shelves belong to one space, so moving a file takes it off its shelves. Everything else ignores the space: a document is read, heard and noted exactly like a book.

**Blocks.** Every format ends as the same few kinds of block: title, paragraph, item, quote, code, picture. Word and Markdown first become plain markup and then pass through `markup.py`, the only door, which drops scripts and every unknown tag. For a PDF, `domain/page_text.py` finds titles, lists and paragraphs from the size and the spacing of the lines.

**Short chapters.** A chapter opens on a fresh page, so `gather_short_parts` in `domain/headings.py` keeps short sections together. Otherwise a one page note would take ten.

**Two bookmarks.** `visual` and `audio` are separate. Moving one never moves the other, unless "Turn pages with the voice" is on. Turning a page by hand pauses that, and "Return to the voice" brings it back.

**Revision.** Every bookmark counts its moves. A window that saves with an old number gets a 409 and the current place, and the reader chooses. Each move also has its own id, so sending it twice is harmless.

**One writer at a time.** SQLite lets many read while one writes. A route that changes nothing asks for `ReadingDep` and never waits. The others take `StoresDep`, which holds the turn until the reply, so nothing slow goes inside: parse, translate or call a model first, then save.

**Roots.** Search compares roots, so "signing" finds "signed". `domain/search.py` has the rules for English and French. The index holds roots only, and the excerpt is made from the text. After a change of these rules, the index has to be made again in a new schema file.

**Google Drive.** `adapters/drive.py` lists the folder of Google Drive for desktop. The browser receives an id for each file, never a path, and only a listed file can be added.

**Coverage.** A bookmark says where you are. Coverage says what you read. The thread, the percentage sewn and the session note come from coverage.

**Session.** What was read between two notes. A reset ends it without a note: coverage keeps everything, the next note starts empty. Highlights do not belong to a session. They go in the next note made after them, reset or not, because the reader chose each one. `use_cases/kept_passages.py` has the rule.

**Whole chapter.** A chapter in the library is a section: one entry of the table of contents. `domain/whole_chapter.py` puts sections back together, from the nesting of the table of contents (`chapters.level`), then from the numbers in the titles, and otherwise leaves each one alone. The reader can always choose another size. Books added before levels were kept are read again once, in the background (`use_cases/learn_levels.py`). A note on a whole chapter keeps its first and last block, and ends the session.

**Length.** `summary_length` in `domain/material.py` says how many words the gist and the parts should have. A summary with less than three quarters of it is sent back once.

**Material.** `domain/material.py` turns what was read into numbered lines, `s1`, `s2`. A writer sees nothing else, and must cite them. Skipped pages are counted, never shown, so a summary cannot spoil them. When the reader asks for a whole chapter, all of it is there, and each section says how much was read.

**Request.** A summary or a chapter asked of another writer is a row in `requests`. It is the approval of the reader: one row, one writer, one piece of text. A failed request is never sent again without a new click.

**Two versions of a note.** The note made by rules is always written first and never replaced. The summary is kept beside it, so a failure loses nothing.

**Preferences.** Three layers: everywhere, shelf, book. The narrowest wins, setting by setting. The server also returns where each value comes from, which is how the Look panel can offer "Only this book. Undo".

## Where does my change go?

| You want to | Touch |
| --- | --- |
| Open a new format | A new file in `adapters/documents`, its entry in `__init__.py` there and in `BookFormat`, `ACCEPTED` in `frontend/src/core/spaces.ts`, and the `CHECK` on `books.format` in a new schema file |
| Change how the two spaces look or what they say | `frontend/src/core/spaces.ts`, then `Pile` or `Sheets` in `features/library` |
| Change what counts as read | `domain/coverage.py` |
| Change the session note made by rules | `domain/session_note.py` |
| Change how summaries are written | `adapters/guides/summary.md`, the instructions every writer gets |
| Change what a summary must pass | `domain/summary.py` |
| Add a model, or correct a price | `WRITERS` in `domain/writers.py` |
| Change what an agent can do | `web/agent_tools.py` |
| Change how an agent is started | `scripts/agents.mjs` |
| Add a natural voice or a translation | `engine/src/engine/catalog.py` |
| Add a setting | `SETTINGS` in `domain/preferences.py`, then `features/look` |
| Add a layout | A component in `features/reader`, `layout.ts`, and the `layout` setting |
| Add a color theme | `design/tokens.css`, and the `theme` setting |
| Use another voice engine | Implement `SpeechEngine` from `core/narrator.ts` in `platform` |
| Change the database | A new numbered file in `adapters/sqlite/schema`. It runs once, at the next start |
| Add or update a Python package | `pyproject.toml`, then `npm run packages` |
| Change how the app starts | `scripts/programs.mjs`, and `compose.yaml` for Docker |
| Find files in another place | `adapters/drive.py` |

After changing a route, run `npm run contracts`. The TypeScript types come from the API, so a mismatch fails the type check.

### Add a language

A **voice** is one entry in `engine/src/engine/catalog.py`, for any language that Piper speaks. Give the address at a fixed version, the exact size and the SHA 256 of each file: a file that does not match is refused. Write the license in `credit`. Nothing else changes: the player offers a voice when its language is the language of the book.

A **translation** touches more, because the app knows one pair today, English and French:

1. The pack, in `catalog.py`. `engine/src/engine/preparation.py` expects the OPUS MT format.
2. The languages accepted: `target` in `web/schemas.py` and `web/schemas_writing.py`, `_LANGUAGES` in `domain/requests.py`, then `npm run contracts`.
3. The pair offered for each book: `Language` in `frontend/src/api/engine.ts` and `OTHER_SIDE` in `features/engine/useEngine.ts`.

`npm run languages` reads the catalog, so it needs no change. Add the new name to step 3 of `AGENTS.md`.

## Choices that differ from the plan

[`LISEUSE_LOCALE_PLAN.md`](../LISEUSE_LOCALE_PLAN.md) is the original plan, for the whole project. This version differs on a few points:

| Plan | Here | Why |
| --- | --- | --- |
| Piper voices only | Voices already on the PC too | Nothing to download, works at once |
| Waiting moves in IndexedDB | `localStorage` | At most a few small records |
| PostgreSQL in Docker | SQLite, one file | Nothing to install, and the app runs without Docker |
| Nested shelves | One level of shelves | Simpler, until someone needs more |
| Notes always in English | Key sentences left out for other languages | The rules cannot translate. A written summary is always in English |
| Keys in secret files | The `.env` file, or a file named by `ANTHROPIC_API_KEY_FILE` | One file to edit for one person |
| A token for MCP | No token, and the door opens only when an agent is chosen | Any program on this PC can already reach the same address |
| An agent picks up work by itself | A helper starts it on a click | The reader asked for a button that calls the agent at once |
| A literary draft to approve | The chapter replaces the local translation at once | One click less. The original is always there |
