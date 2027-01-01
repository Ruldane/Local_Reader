/** `npm stop`: books and notes stay. */
import { homeOf, readSettings } from "./app.mjs";
import { stopRun } from "./running.mjs";

const wasRunning = await stopRun(homeOf(readSettings()));
console.log(wasRunning ? "Local Reader is stopped." : "Local Reader was not running.");
