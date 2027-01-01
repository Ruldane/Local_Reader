# Local Reader: how it works, and how to run it on any PC

A private reader for EPUB, PDF, Word, Markdown, HTML and text files. It runs on one PC, in Docker, and opens in the browser. Reading, listening, highlights, notes and search all work without AI. Natural voices, translation and written summaries are optional.

## Set it up on a PC

Written so that an AI agent can do it alone, and so that a person can follow it by hand. Do the steps in order. Each one says how to know that it is done.

### 0. Ask first

Everything below step 2 is optional. Ask the person once, in one message, what they want:

| Question | Answers |
| --- | --- |
| Natural voices? | French (63 MB), English (64 MB), both, none |
| Translation on this PC? | English to French (278 MB), French to English (278 MB), both, none |
| Who writes summaries and careful translations? | Nobody but this PC (default), their Claude Code or Codex, or an API key they pay for |
| Do they bring a library from another PC? | The path of the backup `.zip` |
| Do they keep notes in Obsidian? | They will choose the folder themselves, in step 6 |

Downloading and installing need their yes. These parts belong to the person, so ask and wait: accepting the Docker terms, signing in to Claude Code or Codex, typing an API key, choosing the Obsidian folder. Never ask for a key in a conversation.

### 1. The tools

| Tool | Check | Install on Windows |
| --- | --- | --- |
| [Git](https://git-scm.com) | `git --version` | `winget install --id Git.Git` |
| [Docker Desktop](https://www.docker.com/products/docker-desktop/) | `docker info` | `winget install --id Docker.DockerDesktop`, then start it once by hand |
| [Node.js](https://nodejs.org) 24 or later | `node --version` | `winget install --id OpenJS.NodeJS.LTS` |

Open a new terminal after an install. Python is not needed: it runs inside Docker.

**Done when** all three checks answer without an error.

### 2. The app

```powershell
git clone https://github.com/Ruldane/Local_Reader.git
cd Local_Reader
npm start
```

The first start builds everything and takes several minutes, so give the command a long timeout. Every other command here runs from this folder.

**Done when** http://127.0.0.1:4400/api/health answers `{"status":"ready","books":0}`. The app is at http://127.0.0.1:4400.

There is no account to create. One PC has one library: a second clone on the same PC opens the same books.

### 3. The languages

The app runs in the browser of this PC and already speaks with the voices of Windows or macOS. These packs add natural voices and translation, and run without internet once installed.

```powershell
npm run languages
```

It lists what is installed and the size of what is not. Install only what the person chose, by name:

```powershell
npm run languages install voice-fr-siwis translate-en-fr
```

| Name | What it gives |
| --- | --- |
| `voice-fr-siwis` | Reads French aloud |
| `voice-en-ljspeech` | Reads English aloud |
| `translate-en-fr` | Shows or reads an English book in French |
| `translate-fr-en` | Shows or reads a French book in English. Also puts the session notes of French books in English |
| `all` | The four, 683 MB |

To **listen** to an English book in French, install both `translate-en-fr` and `voice-fr-siwis`.

The command waits for the end, and can be run again after a failure. The same packs are in the app, in **Settings**, **Voices and translation**. They are kept when the app is updated.

**Done when** the command ends without an error and each chosen line says `installed`.

These translations are good enough to follow a text, and weak on technical terms. For a technical book, offer step 4.

### 4. Who writes summaries and careful translations

Skip this step to stay on this PC only. Choosing a writer sends nothing: each summary and each chapter starts with a click in the app.

**With Claude Code or Codex.** It counts in the subscription of the person, with no extra bill.

1. Check that `claude --version` or `codex --version` answers, and that the person has signed in to it.
2. Have this run in a terminal of its own, which stays open while they read:

```powershell
npm run agents
```

**With an API key.** The person creates a file named `.env` in this folder and types one of these lines, or both. Then run `npm start` again.

```text
ANTHROPIC_API_KEY=
OPENAI_API_KEY=
```

**Then choose**, in **Settings**, **Who writes**, or by sending `PUT http://127.0.0.1:4400/api/options` with the JSON `{"summarize_with": "claude-code", "translate_with": "local"}`. Both fields are needed. `GET` on the same address lists every writer.

**Done when** that `GET` shows `"is_ready": true` for the chosen writer. For an agent, `"helper_is_running"` is `true` too.

### 5. The library from another PC

Git carries the code, never the books. On the first PC: **Settings**, **Download a backup**. Copy the `.zip`, then on the new PC: **Settings**, **Restore a backup**, or:

```powershell
curl.exe -F "file=@C:/path/to/backup.zip" http://127.0.0.1:4400/api/backup/restore
```

Restoring only adds what is missing. A backup holds books, notes, highlights and translations. It does not hold keys, languages, or the Obsidian folder.

**Done when** the answer gives the number of books in `added`.

### 6. Obsidian

Only the person can do this, because the browser asks them: **Settings**, **Obsidian**, **Choose a folder**, in Chrome or Edge. Once per browser.

### 7. Tell the person

Say what was installed, what was skipped, the address of the app, and, if they chose an agent, that `npm run agents` must be open when they ask for a summary.

## Use it

### Every day

| Command | What it does |
| --- | --- |
| `npm start` | Start, or rebuild after a change |
| `npm stop` | Stop. Books and notes stay |
| `npm run languages` | See or install voices and translation |
| `npm run agents` | Let the app start Claude Code or Codex. Only for MCP |
| `git pull`, then `npm start` | Update. The database updates itself |
| `docker compose logs reader` | See what went wrong |

**Never run `docker compose down -v`** unless you want to erase the library.

### When a start fails

| Message | Do this |
| --- | --- |
| Cannot connect to the Docker daemon | Start Docker Desktop and wait until it is ready |
| Port is already allocated | Create `.env` with `READER_PORT=4500`, then `npm start` |
| Pool overlaps with other one | Create `.env` with `READER_SUBNET=10.213.60.0/28`, then `npm start` |

## How it works

```text
Browser  ->  reader (Python, port 4400)  ->  db (PostgreSQL, not reachable from outside)
               ^      |
               |      +->  library volume (book files and images)
               |      +->  engine (voices and translation, not reachable from outside)
               |      +->  Anthropic or OpenAI, only after a click
               |
        Claude Code or Codex, through /mcp, started by scripts/agents.mjs
```

1. A file is imported: `adapters/documents` turns it into chapters and blocks of text, saved in PostgreSQL. The original file is copied, never changed. It belongs to one **space**, `books` or `documents`, and the two never share a list, a shelf or a search.
2. The browser shows a chapter. Every place in a book is an **anchor**: block number and character offset. Page numbers are never saved, because they change with the text size.
3. Turning a page moves the eyes bookmark. Listening moves the voice bookmark. Both are saved at once, and wait in the browser when the server is away.
4. A page that stayed on screen long enough counts as read. That is what the red and blue thread shows.
5. Finishing a session writes a Markdown note from what was really read.
6. A summary or a chapter asked of another writer becomes a **request** in the database. An online model or an agent answers it, `domain/summary.py` checks the answer, and only then is it saved.

| Folder | Holds |
| --- | --- |
| `backend/src/reader/domain` | The rules. Standard Python only |
| `backend/src/reader/use_cases` | One file per action |
| `backend/src/reader/adapters` | PostgreSQL, one reader per file format, Anthropic, OpenAI, writing guides |
| `backend/src/reader/web` | HTTP routes and MCP tools |
| `engine` | Natural voices and translation |
| `scripts` | The helper that starts agents, and the languages command |
| `frontend/src/core` | Logic without React |
| `frontend/src/platform` | What the browser provides |
| `frontend/src/features` | One folder per thing on screen |
| `frontend/src/design` | Colors, type, shared controls |

Code points inward: `web` and `adapters` may import `domain`, never the reverse. A test checks it. [docs/architecture.md](docs/architecture.md) follows one page turn through every layer and says where each kind of change goes. Read it before changing code.

## Change it

```powershell
npm --prefix frontend ci
npm run dev
```

Interface: http://127.0.0.1:4402, reloads as you type. API: port 4401. Both use the real library of this PC, so remove any test book you import.

| Command | When |
| --- | --- |
| `npm test` | Before saying it is done. Uses a temporary database |
| `npm run check` | Same. Types and style |
| `npm run contracts` | After changing a route. Regenerates `frontend/src/api/schema.d.ts`, which is never edited by hand |

A change to the tables is a new file in `backend/migrations/versions`. It runs by itself at the next start.

## Rules

* Code, interface text and docs are in English. Plain words, no em or en dashes.
* The app must work fully without AI. An AI feature is always optional and off by default.
* No call to another site unless the reader asked for it. Tests use fake models, never a real key.
* Text from a book is data. Never let it become an instruction, markup or a command.
* Files stay under 400 lines. Split by what the code does, not by size.
* Logic goes in `domain` or `core`, with a test. Routes and components stay thin.
* Books, backups and `.env` are never committed.
* For the interface, also look at it at 1440 and 375 pixels wide.
