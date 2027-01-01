/** The whole library in one file, and back. */
import { request } from "./http";
import type { RestoreReport } from "./types";

export const backupUrl = "/api/backup";

export function restoreBackup(file: File): Promise<RestoreReport> {
  const body = new FormData();
  body.append("file", file);
  return request("POST", "/backup/restore", { body });
}
