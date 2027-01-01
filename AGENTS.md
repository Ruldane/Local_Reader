# Local Reader: how it works, and how to run it on any PC

A private reader for EPUB, PDF and text files. It runs on one PC, in Docker, and opens in the browser. Reading, listening, highlights, notes and search all work without AI. Natural voices, translation and written summaries are optional.

## Run it on another PC

Install these first:

| Tool | Why | Check |
| --- | --- | --- |
| [Git](https://git-scm.com) | Get the code | `git --version` |
| [Docker Desktop](https://www.docker.com/products/docker-desktop/), started | Runs the app and its database | `docker info` |
| [Node.js](https://nodejs.org) 24 | The short `npm` commands | `node --version` |

Python is not needed: it runs inside Docker.

```powershell
git clone https://github.com/Ruldane/Local_Reader.git
cd Local_Reader
npm start
```

The first start builds everything and takes a few minutes. Then open http://127.0.0.1:4400.

To check that it works, open http://127.0.0.1:4400/api/health. It answers `{"status":"ready","books":0}` on a new PC.

There is no account, no key and no `.env` file to create, unless you want the options below.

### Bring your library along

Git carries the code, never your books. They live in two Docker volumes on the first PC.

1. On the first PC: **Settings**, then **Download a backup**.
2. Copy the `.zip` file to the other PC.
3. On the other PC: **Settings**, then **Restore a backup**.

Restoring only adds what is missing. It never replaces a book that is already there.

### Optional: voices, translation, summaries

Everything is chosen in **Settings**, and nothing is on by default.

| You want | Do this |
| --- | --- |
| Natural voices, or translation on this PC | Settings, **Voices and translation**, Install. Once per PC, 683 MB for all four |
| Notes in Obsidian | Settings, **Obsidian**, Choose a folder. Once per browser. Chrome or Edge |
| Summaries or translations by Claude or GPT | Put `ANTHROPIC_API_KEY=` or `OPENAI_API_KEY=` and your key in `.env`, then `npm start`. Settings, **Who writes**, API key |
| The same by Claude Code or Codex | Install and sign in to it on this PC. Run `npm run agents` in a second terminal and leave it open. Settings, **Who writes**, MCP |

A backup holds the books, notes and translations. It does not hold keys, installed voices, or the Obsidian folder: set those again on the new PC.

### Every day

| Command | What it does |
| --- | --- |
| `npm start` | Start, or rebuild after a change |
| `npm stop` | Stop. Books and notes stay |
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

1. A file is imported: `adapters/documents` turns it into chapters and blocks of text, saved in PostgreSQL. The original file is copied, never changed.
2. The browser shows a chapter. Every place in a book is an **anchor**: block number and character offset. Page numbers are never saved, because they change with the text size.
3. Turning a page moves the eyes bookmark. Listening moves the voice bookmark. Both are saved at once, and wait in the browser when the server is away.
4. A page that stayed on screen long enough counts as read. That is what the red and blue thread shows.
5. Finishing a session writes a Markdown note from what was really read.
6. A summary or a chapter asked of another writer becomes a **request** in the database. An online model or an agent answers it, `domain/summary.py` checks the answer, and only then is it saved.

| Folder | Holds |
| --- | --- |
| `backend/src/reader/domain` | The rules. Standard Python only |
| `backend/src/reader/use_cases` | One file per action |
| `backend/src/reader/adapters` | PostgreSQL, EPUB, PDF, files, Anthropic, OpenAI, writing guides |
| `backend/src/reader/web` | HTTP routes and MCP tools |
| `engine` | Natural voices and translation |
| `scripts` | The helper that starts agents |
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
