<img src="docs/images/banner.svg" alt="Local Reader, a private reading room for long books. Every page you read, every page you hear, leaves a stitch in its binding." width="100%">

**Read, listen, highlight and take notes on your own books and documents, on your own PC.**
No account and no cloud. Everything works without AI, and AI is there if you ask for it. EPUB, PDF, Word, Markdown, web pages and plain text.

[Start](#start) · [The thread](#the-thread) · [Books and documents](#books-and-documents) · [What you can do](#what-you-can-do) · [Who writes](#who-writes-this-pc-a-key-or-your-agent) · [Without AI](#without-ai) · [Architecture](#architecture) · [Not there yet](#not-there-yet)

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

**Voices and translation** are optional. Install them in the app, in Settings, or with `npm run languages`, which lists them with their size.

**Rather have an AI agent do it?** Open this folder in Claude Code or Codex and say "set this up for me". [`AGENTS.md`](AGENTS.md) tells it each step, what to ask you, and how to check its work.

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

## Books and documents

Two spaces that never mix. A novel does not sit between a report and a shopping list.

![The documents: sheets of paper on a desk, each one showing how it begins](docs/images/documents.jpg)

| | Books | Documents |
| --- | --- | --- |
| Looks like | A pile of bound books | Sheets on a desk, each showing its first lines |
| Sorted in | Shelves | Folders |
| Search | Books only | Documents only |

A file goes to the space you are in when you add it. A PDF can be either, so its card has a button to move it to the other side. Reading, listening, notes and translation are the same in both.

| File | What is read |
| --- | --- |
| EPUB | The whole book, with its chapters and pictures |
| PDF | The text, with titles, lists and paragraphs found from the print. The original pages stay one click away |
| Word, `.docx` | Titles, lists, quotes, tables, bold, italics and pictures. Headers and footnotes are left out |
| Markdown, `.md` | All of it, and what Obsidian adds: properties, callouts, `[[links]]`, tasks |
| Web page, `.html` | The article, without its menus, forms and scripts |
| Text, `.txt` | As it is |

A picture that is not inside the file is named and never fetched, because fetching it would tell another site what you read. An old `.doc` file has to be saved again as `.docx`.

## What you can do

**Read your way.** Four layouts: an open book, a continuous scroll, one large sentence at a time, or the original pages of a PDF. Five color themes, four typefaces, and sliders for size, spacing and line length. A choice can apply to every book, to one shelf, or to this book only.

**Listen.** A voice reads from any page, and the spoken sentence is marked as it goes. Use the voices of your PC, or install a natural one in Settings. The eyes and the voice keep separate places, so you can listen ahead and still come back to your page. Speed and a sleep timer are in the player.

![One sentence at a time, with the Lamp theme and the Look panel](docs/images/lamp.jpg)

**Read in two languages.** See an English book in French, a French book in English, or both at once, sentence by sentence. Read one language and listen to the other. Select a few words to translate only those.

![A technical book in English with its French translation under each paragraph](docs/images/bilingual.jpg)

**Mark.** Select text, pick one of four colors, write a note. Each color also has its own underline, so color is never the only clue.

**Find.** Search one book, all your books, or all your documents. Results show the sentence, the chapter and the book, and open on the right page.

**Keep a trace.** Finish a session and get a note: what you read, key sentences, your highlights, and where to resume. Choose a folder of your Obsidian vault once, and each note lands there by itself.

**Remember what you read.** Ask for a real summary of the pages of that session, even when it starts and stops in the middle of a chapter. It says what happened or what was explained, what stays open, and asks you two or three questions to check yourself.

![The Session panel with a summary written from the pages that were read](docs/images/summary.jpg)

**Back it up.** One button puts the books, notes, highlights and translations in one file. Another brings back what is missing.

<details>
<summary><b>See a session note made without AI</b></summary>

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

## Who writes: this PC, a key, or your agent

Settings has one choice for summaries and another for translations. **This PC** is the default for both.

| Choice | Summaries | Translations | Costs | What leaves the PC |
| --- | --- | --- | --- | --- |
| **This PC** | Key sentences picked by rules | A small model. Fine to follow a text, weak on technical terms and style | Nothing | Nothing |
| **API key** | Claude or GPT | Claude or GPT, chapter by chapter | Shown before each click | The passages you read, or the chapter |
| **MCP** | Your Claude Code or Codex | The same, chapter by chapter | Counts in your subscription | The same, through your agent |

![The Settings window, with the choice of who writes](docs/images/writers.jpg)

**Choosing sends nothing.** Each summary and each chapter starts with its own click. "See what is sent" shows the exact text first.

**With an API key.** Create a file named `.env` in this folder, add one line or both, then run `npm start`:

```text
ANTHROPIC_API_KEY=your key
OPENAI_API_KEY=your key
```

The key stays in that file. It is never shown in the app, saved in the library, or put in a backup. Claude Sonnet 5.6 comes first in the list: it costs half the price of Claude Opus 5.6, which also requires Anthropic to keep requests for 30 days.

**With Claude Code or Codex.** An app in Docker cannot start a program on your PC, so a small helper does it. Open a second terminal and leave it open:

```powershell
npm run agents
```

From then on, one click in the app starts your agent. It gets this one task, the tools of Local Reader, and no others: it cannot read your files. You can also connect an agent by hand and ask it to "do the requests waiting in Local Reader":

```powershell
claude mcp add --transport http local-reader http://127.0.0.1:4400/mcp
```

```powershell
codex mcp add local-reader --url http://127.0.0.1:4400/mcp
```

**How a summary stays honest.** The writer only receives what you read in that session, never what you skipped. It must name the lines behind each sentence. The app refuses a source that does not exist or a quote that is not word for word, and lists any number or name it could not find under "To check in the book". It can still be wrong, and each note says so.

## Without AI

Everything in this table works with no model at all, local or remote. Each feature that looks clever is a plain rule you can read:

| Feature | How it works | Where |
| --- | --- | --- |
| Key sentences | Word frequency (TF IDF), near duplicates skipped | [`key_sentences.py`](backend/src/reader/domain/key_sentences.py) |
| What was really read | Time on screen compared with the number of words | [`coverage.py`](backend/src/reader/domain/coverage.py) |
| Language of a book | Counting common words | [`language.py`](backend/src/reader/domain/language.py) |
| Search | PostgreSQL full text search | [`search.py`](backend/src/reader/adapters/postgres/search.py) |
| Voice | Speech built into the PC, offline voices only | [`deviceSpeech.ts`](frontend/src/platform/deviceSpeech.ts) |
| Session note | A template filled with facts | [`session_note.py`](backend/src/reader/domain/session_note.py) |

## Your books stay yours

* The app answers on `127.0.0.1` only, so other devices on your network cannot open it.
* The page is not allowed to contact any other site. Fonts are included.
* The app contacts another site in two cases only, each after a click: to install a voice or a translation, and to ask the writer you chose.
* Your original file is never changed. The library keeps its own copy.
* A lost connection or a closed window does not lose your page: it waits in the browser and is saved later.
* If two windows move the same book, the app asks which page to keep.

Books and notes live in two Docker volumes, `local-reader_library` and `local-reader_database`. Save them with **Settings**, then **Download a backup**. `docker compose down -v` erases both.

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
    adapters["adapters<br/>file formats, PostgreSQL, online models"] --> domain
  end
  engine["engine<br/>natural voices, translation"]
  agent["Claude Code or Codex<br/>optional"]
  api --> web
  adapters --> db[(PostgreSQL)]
  adapters --> files[(Book files)]
  adapters --> engine
  agent -->|MCP| web
```

```text
backend/src/reader/
  domain/       The rules. Standard Python, no library.
  use_cases/    Import a book, move a bookmark, finish a session...
  adapters/     Everything that reads a format or talks to something else.
  web/          HTTP in, HTTP out. The MCP tools too.
engine/         Natural voices and translation, in a container of their own.
scripts/        The helper that starts Claude Code or Codex.
frontend/src/
  core/         Logic without React: narration, sentences, thread, saving.
  platform/     What the browser provides: voices, storage, address bar.
  features/     One folder per thing you see: library, reader, narration, marks...
  design/       Colors, type and shared controls.
  api/          Calls to the server, with types generated from it.
```

A [test](backend/tests/unit/test_architecture.py) fails when a rule imports a detail, or when a Python file passes 400 lines. The longest file in the project today has 320.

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
| `npm run contracts` | Regenerate the API types after changing a route |

Python runs in Docker, so you do not need to install it.

## If something is wrong

| You see | Do this |
| --- | --- |
| "No English voice" in the player | Your PC has no voice for the language of this book. In Windows: Settings, Time and language, Speech, Add voices. Then restart the browser |
| "No sound came out" | Some built in browsers list voices but play nothing. Use Chrome or Edge |
| Port 4400 is already used | Put `READER_PORT=4500` in a file named `.env`, then `npm start` |
| Docker says the network range overlaps | Put `READER_SUBNET=10.213.60.0/28` in `.env`, then `npm start` |
| "The helper is not running" | Run `npm run agents` in this folder and leave the window open |
| "Refused the key" | Check the line in `.env`, then run `npm start` again |
| The agent "ended without handing over its work" | Start `claude` or `codex` in a terminal once, to check that you are signed in and have not reached your limit |
| "Cannot save files in its library" | Free some disk space. If there is enough, give the folder back to the app: `docker compose exec -u 0 reader chown -R reader /data/library` |
| A scanned PDF has no text to select or hear | Read it in the original layout. Text recognition is not there yet |

## Not there yet

Planned, and **not** in the app today:

* Translation between other languages than English and French
* Text recognition for scanned PDFs
* Import from Google Drive
* Gaming and Night modes

Also good to know: in the original PDF layout you can read and turn pages, while selecting and highlighting happen in the other layouts. Protected books (DRM) are refused.

The story in the screenshots, *The Last Ferry*, was written for this project and comes with the app. The other books and the documents are invented.

## Credits

Nothing below is in this repository. Each one is downloaded from its author when you press Install.

| What | From | License |
| --- | --- | --- |
| French voice | Piper, trained on the SIWIS French Speech Synthesis Database | CC BY 4.0 |
| English voice | Piper, trained on LJ Speech | Public domain |
| Translation, both ways | OPUS MT, by the Helsinki NLP group | CC BY 4.0 |

The Piper program is under the GPL. It lives in the `engine` container only, and the app talks to it over HTTP.
