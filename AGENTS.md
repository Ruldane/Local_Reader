# Working on Local Reader

Read [docs/architecture.md](docs/architecture.md) before changing code: it says which layer a change belongs to.

* Code, interface text and docs are in English. Plain words, no em or en dashes.
* The app must work fully without AI. An AI feature is always optional and off by default.
* No call to another site, at run time, without the reader asking for it.
* Files stay under 400 lines. Split by what the code does, not by size.
* Logic goes in `backend/src/reader/domain` or `frontend/src/core`, with a test. Routes and components stay thin.
* `frontend/src/api/schema.d.ts` is generated. Run `npm run contracts` instead of editing it.
* Development uses the reader's real library. Import test books only if you remove them after.

Before you say it is done: `npm test` and `npm run check`. For the interface, also look at it at 1440 and 375 pixels wide.
