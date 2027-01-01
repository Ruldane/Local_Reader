/** The only file that calls `fetch`. */

/** A refusal from the server, with a message that can be shown as is. */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
    readonly body: unknown,
  ) {
    super(message);
  }
}

type Method = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";

interface Options {
  body?: unknown;
  /** Let the request finish even when the page is closing. */
  keepalive?: boolean;
  /** What comes back when it is not JSON. */
  expect?: "blob";
}

export async function request<T>(method: Method, path: string, options: Options = {}): Promise<T> {
  const { body: sent } = options;
  const isFile = sent instanceof FormData;
  const reply = await fetch(`/api${path}`, {
    method,
    keepalive: options.keepalive,
    headers: sent !== undefined && !isFile ? { "Content-Type": "application/json" } : undefined,
    body: isFile ? sent : JSON.stringify(sent),
  });
  if (reply.ok && options.expect === "blob") return (await reply.blob()) as T;
  const text = await reply.text();
  const body = text && isJson(reply) ? JSON.parse(text) : null;
  if (!reply.ok) throw new ApiError(reply.status, explain(reply.status, body), body);
  return body as T;
}

function isJson(reply: Response): boolean {
  return reply.headers.get("content-type")?.includes("json") ?? false;
}

function explain(status: number, body: unknown): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  return status >= 500
    ? "Local Reader ran into a problem. Try again. The details are in: docker compose logs reader"
    : "Local Reader could not accept this.";
}
