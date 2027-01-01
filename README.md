<img src="docs/images/banner.svg" alt="Local Reader, a private reading room for long books. Every page you read, every page you hear, leaves a stitch in its binding." width="100%">

**Read, listen, highlight and take notes on your own books, on your own PC.**
No account, no cloud, no AI. EPUB, PDF and plain text.

[Start](#start) · [The thread](#the-thread) · [What you can do](#what-you-can-do) · [Without AI](#without-ai) · [Architecture](#architecture) · [Not there yet](#not-there-yet)

![The library: a pile of cloth bound books with their sewing exposed](docs/images/library.jpg)

## Start

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/), running, and [Node.js](https://nodejs.org) 24 for the short commands.

```powershell
git clone https://github.com/Ruldane/Local_Reader.git
cd Local_Reader
npm start
```

The first start downloads and builds everything, so give it a few minutes. Then open **http://127.0.0.1:4400**, drop a book on the page, or press **Try the sample story**.

`npm stop` stops it. Your books stay.

## The thread

A bookmark says where you stopped. It does not say what you read.

Local Reader shows every book lying on its side, spine to the left, sewing to the right. The sewing is real data:

| In the binding | What it means |
| --- | --- |
| Red stitches | Pages your **eyes** read |
| Blue stitches | Pages the **voice** read to you |
| Both, side by side | Pages you read and heard |
| Grey dots | Pages still open |
| A red or a blue tab | Where the eyes, or the voice, stopped |

Flipping fast through a chapter sews nothing. A page counts only when it stays on screen long enough to be read, at up to 720 words a minute. Time in a hidden window never counts.

Open a book and the same thread runs down the middle, where the pages are bound. Click it to jump anywhere.

![An open book with the thread in the gutter, a spoken sentence in blue and two highlights](docs/images/reading.jpg)

## What you can do

**Read your way.** Four layouts: an open book, a continuous scroll, one large sentence at a time, or the original pages of a PDF. Five color themes, four typefaces, and sliders for size, spacing and line length. A choice can apply to every book, to one shelf, or to this book only.

**Listen.** The voices installed on your PC read from any page, and the spoken sentence is marked as they go. The eyes and the voice keep separate places, so you can listen ahead and still come back to your page. Speed and a sleep timer are in the player.

![One sentence at a time, with the Lamp theme and the Look panel](docs/images/lamp.jpg)

**Mark.** Select text, pick one of four colors, write a note. Each color also has its own underline, so color is never the only clue.

**Find.** Search one book or the whole library. Results show the sentence, the chapter and the book, and open on the right page.

**Keep a trace.** Finish a session and get a Markdown note, ready for Obsidian: what you read, key sentences, your highlights, and where to resume.

<details>
<summary><b>See a real session note</b></summary>

```markdown
# The Last Ferry, reading session 1

## What was read

* **Chapter 1. The Ticket Window**, all of it
* **Chapter 2. The Harbor Log**, all of it

## Key sentences

Taken word for word from the book, chosen by word frequency. No AI was used.

### Chapter 2. The Harbor Log

* Every departure, every arrival, the wind, the tide, the number of passengers
  out and the number of passengers home.
* She took a pencil from the cup and reached out to mark the place, and then she
  stopped, because she saw that there was already a mark.

## Highlights

> She took down the book before this one, and the book before that.
>
> Chapter 2. The Harbor Log

**My note.** He checked forty books to find this.

## Where to resume

Eyes: Chapter 2. The Harbor Log, 19% of the book. Voice: Chapter 2. The Harbor Log,
22% of the book.
```

Shortened here. The real file also has Obsidian properties at the top.

</details>

![The Session panel with a finished note](docs/images/session.jpg)

### Everything from the keyboard

| Key | Action |
| --- | --- |
| <kbd>→</kbd> <kbd>Page Down</kbd> <kbd>Space</kbd> | Next page |
| <kbd>←</kbd> <kbd>Page Up</kbd> <kbd>Shift</kbd> <kbd>Space</kbd> | Previous page |
| <kbd>L</kbd> | Listen or pause |
| <kbd>C</kbd> | Contents |
| <kbd>/</kbd> | Search this book |
| <kbd>M</kbd> | Marks |
| <kbd>N</kbd> | Session and notes |
| <kbd>A</kbd> | Look |
| <kbd>Esc</kbd> | Close the panel |

## Without AI

Nothing here calls a model, local or remote. Each feature that looks clever is a plain rule you can read:

| Feature | How it works | Where |
| --- | --- | --- |
| Key sentences | Word frequency (TF IDF), near duplicates skipped | [`key_sentences.py`](backend/src/reader/domain/key_sentences.py) |
| What was really read | Time on screen compared with the number of words | [`coverage.py`](backend/src/reader/domain/coverage.py) |
| Language of a book | Counting common words | [`language.py`](backend/src/reader/domain/language.py) |
| Search | PostgreSQL full text search | [`search.py`](backend/src/reader/adapters/postgres/search.py) |
| Voice | Speech built into the PC, offline voices only | [`speech.ts`](frontend/src/platform/speech.ts) |
| Session note | A template filled with facts | [`session_note.py`](backend/src/reader/domain/session_note.py) |

## Your books stay yours

* The app answers on `127.0.0.1` only, so other devices on your network cannot open it.
* The page is not allowed to contact any other site. Fonts are included.
* Your original file is never changed. The library keeps its own copy.
* A lost connection or a closed window does not lose your page: it waits in the browser and is saved later.
* If two windows move the same book, the app asks which page to keep.

Books and notes live in two Docker volumes, `local-reader_library` and `local-reader_database`. There is no backup button yet. `docker compose down -v` erases both.

## Architecture

One idea: **reading rules know nothing about screens, files or databases.** Everything else is a detail plugged around them.

```mermaid
flowchart LR
  subgraph browser [Browser]
    features["features<br/>screens and panels"] --> core["core<br/>narrator, thread, saved places"]
    platform["platform<br/>voices, storage"] --> core
    features --> platform
    features --> api["api<br/>typed calls"]
  end
  subgraph server [Python]
    web["web<br/>HTTP routes"] --> cases["use_cases<br/>one file per action"]
    cases --> domain["domain<br/>the rules"]
    adapters["adapters<br/>EPUB, PDF, PostgreSQL"] --> domain
  end
  api --> web
  adapters --> db[(PostgreSQL)]
  adapters --> files[(Book files)]
```

```text
backend/src/reader/
  domain/       The rules. Standard Python, no library.
  use_cases/    Import a book, move a bookmark, finish a session...
  adapters/     Everything that reads a format or talks to PostgreSQL.
  web/          HTTP in, HTTP out.
frontend/src/
  core/         Logic without React: narration, sentences, thread, saving.
  platform/     What the browser provides: voices, storage, address bar.
  features/     One folder per thing you see: library, reader, narration, marks...
  design/       Colors, type and shared controls.
  api/          Calls to the server, with types generated from it.
```

A [test](backend/tests/unit/test_architecture.py) fails when a rule imports a detail, or when a Python file passes 400 lines. The longest file in the project today has 265.

To see where a change goes, read [docs/architecture.md](docs/architecture.md). It follows one page turn from the key press to the database.

## Work on it

```powershell
npm --prefix frontend ci
npm run dev
```

The interface is on http://127.0.0.1:4402 and reloads as you type. The API is on port 4401 and uses the same library as the app.

| Command | What it does |
| --- | --- |
| `npm test` | All tests. The API tests use a temporary database, never yours |
| `npm run check` | Types and style, both sides |
| `npm run contracts` | Regenerate the API types after changing a route (`npm run dev` must be on) |

Python runs in Docker, so you do not need to install it.

## If something is wrong

| You see | Do this |
| --- | --- |
| "No English voice" in the player | Your PC has no voice for the language of this book. In Windows: Settings, Time and language, Speech, Add voices. Then restart the browser |
| "No sound came out" | Some built in browsers list voices but play nothing. Use Chrome or Edge |
| Port 4400 is already used | Put `READER_PORT=4500` in a file named `.env`, then `npm start` |
| Docker says the network range overlaps | Put `READER_SUBNET=10.213.60.0/28` in `.env`, then `npm start` |
| A scanned PDF has no text to select or hear | Read it in the original layout. Text recognition is not there yet |

## Not there yet

This first version is everything that works without AI. Planned next, and **not** in the app today:

* Translation, and session notes in English for books in other languages
* Natural sounding voices that run on the PC
* Text recognition for scanned PDFs
* Import from Google Drive
* Gaming and Night modes
* A server for AI assistants (MCP), always optional

Also good to know: in the original PDF layout you can read and turn pages, while selecting and highlighting happen in the other layouts. Protected books (DRM) are refused.

The story in the screenshots, *The Last Ferry*, was written for this project and comes with the app. The other books are invented.
