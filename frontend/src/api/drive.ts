/** The books that wait in Google Drive on this PC. */
import { request } from "./http";
import type { Book, Drive, Space } from "./types";

export const lookInDrive = () => request<Drive>("POST", "/drive/look");
export const readDrive = () => request<Drive>("GET", "/drive");
export const addFromDrive = (file: string, space: Space) =>
  request<Book>("POST", `/drive/files/${file}/book`, { body: { space } });
