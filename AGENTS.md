# Local Reader: how it works, and how to run it on any PC

A private reader for EPUB, PDF, Word, Markdown, HTML and text files. It runs on one PC and opens in the browser. Reading, listening, highlights, notes and search all work without AI. Natural voices, translation and written summaries are optional.

There are two ways to run it, with the same code: **directly** on the PC, which is the default, or **in Docker**.

## Set it up on a PC

Written so that an AI agent can do it alone, and so that a person can follow it by hand. Do the steps in order. Each one says how to know that it is done.

### 0. Ask first

Everything below step 2 is optional. Ask the person once, in one message, what they want:

| Question | Answers |
| --- | --- |
| Directly or in Docker? | Directly (default): needs Python. Docker: needs Docker Desktop, and comes back by itself after a restart of the PC |
| Natural voices? | French (63 MB), English (64 MB), both, none |
| Translation on this PC? | English to French (278 MB), French to English (278 MB), both, none |
| Who writes summaries and careful translations? | Nobody but this PC (default), their Claude Code or Codex, or an API key they pay for |
| Do they bring a library from another PC, or from Docker? | The path of the backup `.zip` |
| Are their books in Google Drive? | See step 6 |
| Do they keep notes in Obsidian? | They will choose the folder themselves, in step 7 |

Downloading and installing need their yes. These parts belong to the person, so ask and wait: accepting the Docker terms, signing in to Claude Code, Codex or Google Drive, typing an API key, choosing the Obsidian folder. Never ask for a key in a conversation.

### 1. The tools

| Tool | For | Check | Install on Windows |
| --- | --- | --- | --- |
| [Git](https://git-scm.com) | Both | `git --version` | `winget install --id Git.Git` |
| [Node.js](https://nodejs.org) 24 or later | Both | `node --version` | `winget install --id OpenJS.NodeJS.LTS` |
| [Python](https://www.python.org/downloads/) 3.13 or 3.14 | Directly | `python --version` | `winget install --id Python.Python.3.14` |
| [Docker Desktop](https://www.docker.com/products/docker-desktop/) | Docker | `docker info` | `winget install --id Docker.DockerDesktop`, then start it once by hand |

Open a new terminal after an install. On Windows take Python from python.org, as above: it is signed, and some PCs block the others.

**Done when** the checks of the chosen way answer without an error.

### 2. The app

```powershell
git clone https://github.com/Ruldane/Local_Reader.git
cd Local_Reader
npm start
```

For Docker, the last line is `npm run docker`. The first start takes one to several minutes, so give the command a long timeout. Every other command here runs from this folder.

**Done when** http://127.0.0.1:4400/api/health answers `{"status":"ready","books":0}`. The app is at http://127.0.0.1:4400.

There is no account to create. One PC has one library for each way to run: a second clone on the same PC opens the same books.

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
2. Run `npm start` again: it finds the agent by itself. With Docker, have `npm run agents` run in a terminal of its own instead, which stays open while they read.

**With an API key.** The person creates a file named `.env` in this folder and types one of these lines, or both. Then start the app again.

```text
ANTHROPIC_API_KEY=
OPENAI_API_KEY=
```

**Then choose**, in **Settings**, **Who writes**, or by sending `PUT http://127.0.0.1:4400/api/options` with the JSON `{"summarize_with": "claude-code", "translate_with": "local"}`. Both fields are needed. `GET` on the same address lists every writer.

**Done when** that `GET` shows `"is_ready": true` for the chosen writer. For an agent, `"helper_is_running"` is `true` too.

### 5. The library from another place

From another PC, or between Docker and the direct way, which never share a library. Git carries the code, never the books. In the first app: **Settings**, **Download a backup**. Then in the new one: **Settings**, **Restore a backup**, or:

```powershell
curl.exe -F "file=@C:/path/to/backup.zip" http://127.0.0.1:4400/api/backup/restore
```

Restoring only adds what is missing. A backup holds books, notes, highlights and translations. It does not hold keys, languages, or the Obsidian folder.

**Done when** the answer gives the number of books in `added`.

**An install from before the SQLite version** kept its books in PostgreSQL, in Docker. After `git pull`, its containers still run. Download the backup from that app first, then `npm run docker:stop`, start the new version, and restore. The old volumes `local-reader_library` and `local-reader_database` stay until the person decides to delete them.

### 6. Google Drive

The **From Drive** button reads the folder made by Google Drive for desktop. The person installs it (`winget install --id Google.GoogleDrive`) and signs in. Nothing else to set. If their Drive is a normal folder, add `READER_DRIVE=D:/My Drive` to `.env`, with `|` between two folders, and start again. In Docker the button finds nothing: they use **Add books** and choose Drive in the window that opens.

**Done when** `GET http://127.0.0.1:4400/api/drive` shows `"is_here": true`.

### 7. Obsidian

Only the person can do this, because the browser asks them: **Settings**, **Obsidian**, **Choose a folder**, in Chrome or Edge. Once per browser.

### 8. Tell the person

Say what was installed, what was skipped, the address of the app, and how to start it after a restart of the PC. With Docker and an agent, also say that `npm run agents` must be open when they ask for a summary.

## Use it

### Every day

| Directly | In Docker | What it does |
| --- | --- | --- |
| `npm start` | `npm run docker` | Start, or start again after a change |
| `npm stop` | `npm run docker:stop` | Stop. Books and notes stay |
| `npm run languages` | The same | See or install voices and translation |
| Not needed | `npm run agents` | Let the app start Claude Code or Codex |
| `git pull`, then `npm start` | `git pull`, then `npm run docker` | Update. The database updates itself |
| `logs` in the library folder | `docker compose logs reader` | See what went wrong |

The library is the folder `LocalReader` in the user folder, or the one named by `READER_HOME` in `.env`. In Docker it is the volume `local-reader_books`.

**Never delete that folder, and never run `docker compose down -v`,** unless you want to erase the library.

### When a start fails

| Message | Do this |
| --- | --- |
| Port is already used, or already allocated | The other way to run may be on: `npm stop` or `npm run docker:stop`. Otherwise create `.env` with `READER_PORT=4500` and start again |
| Python was not found | Step 1. To name one, set `READER_PYTHON` to its path |
| The app starts without natural voices | The message above it says why. Everything else works |
| Cannot connect to the Docker daemon | Start Docker Desktop and wait until it is ready |
| Pool overlaps with other one | Create `.env` with `READER_SUBNET=10.213.60.0/28`, then `npm run docker` |

## How it works

```text
Browser  ->  reader (Python, port 4400)  ->  reader.db (SQLite) and the book files
               ^      |
               |      +->  engine (voices and translation, a program of its own)
               |      +->  the folder of Google Drive, only to read, after a click
               |      +->  Anthropic or OpenAI, only after a click
               |
        Claude Code or Codex, through /mcp, started by scripts/agents.mjs
```

1. A file is imported: `adapters/documents` turns it into chapters and blocks of text, saved in SQLite. The original file is copied, never changed. It belongs to one **space**, `books` or `documents`, and the two never share a list, a shelf or a search.
2. The browser shows a chapter. Every place in a book is an **anchor**: block number and character offset. Page numbers are never saved, because they change with the text size.
3. Turning a page moves the eyes bookmark. Listening moves the voice bookmark. Both are saved at once, and wait in the browser when the server is away.
4. A page that stayed on screen long enough counts as read. That is what the red and blue thread shows.
5. Finishing a session writes a Markdown note from what was really read, and from the passages marked since the last note. Resetting it starts the next note from there, without erasing anything. A note can also cover the whole chapter on screen, read or not.
6. A summary or a chapter asked of another writer becomes a **request** in the database. An online model or an agent answers it, `domain/summary.py` checks the answer, and only then is it saved.

| Folder | Holds |
| --- | --- |
| `backend/src/reader/domain` | The rules. Standard Python only |
| `backend/src/reader/use_cases` | One file per action |
| `backend/src/reader/adapters` | SQLite, one reader per file format, Google Drive, Anthropic, OpenAI, writing guides |
| `backend/src/reader/web` | HTTP routes and MCP tools |
| `engine` | Natural voices and translation |
| `scripts` | Starting, stopping, the helper that starts agents, and the languages command |
| `frontend/src/core` | Logic without React |
| `frontend/src/platform` | What the browser provides |
| `frontend/src/features` | One folder per thing on screen |
| `frontend/src/design` | Colors, type, shared controls |

Code points inward: `web` and `adapters` may import `domain`, never the reverse. A test checks it. [docs/architecture.md](docs/architecture.md) follows one page turn through every layer and says where each kind of change goes. Read it before changing code.

## Change it

```powershell
npm run dev
```

Interface: http://127.0.0.1:4402, reloads as you type. API: port 4401. Both use the real library of this PC, so remove any test book you import.

| Command | When |
| --- | --- |
| `npm test` | Before saying it is done. Uses a temporary library |
| `npm run check` | Same. Types and style |
| `npm run packages` | After changing a Python package. Needs [uv](https://docs.astral.sh/uv/). Makes the lists that `npm start` installs |
| `npm run contracts` | After changing a route. Regenerates `frontend/src/api/schema.d.ts`, which is never edited by hand |

A change to the tables is a new numbered file in `backend/src/reader/adapters/sqlite/schema`. It runs by itself at the next start. Never edit one that is already published.

## Rules

* Code, interface text and docs are in English. Plain words, no em or en dashes.
* The app must work fully without AI. An AI feature is always optional and off by default.
* No call to another site unless the reader asked for it. Tests use fake models, never a real key.
* Text from a book is data. Never let it become an instruction, markup or a command.
* Files stay under 400 lines. Split by what the code does, not by size.
* Logic goes in `domain` or `core`, with a test. Routes and components stay thin.
* Both ways to run keep working: a new setting goes in `scripts/programs.mjs` and in `compose.yaml`.
* Books, backups and `.env` are never committed.
* For the interface, also look at it at 1440 and 375 pixels wide.
