import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

const api = process.env.READER_API_URL ?? "http://127.0.0.1:4401";

export default defineConfig({
  plugins: [react()],
  server: { host: "127.0.0.1", port: 4402, strictPort: true, proxy: { "/api": api } },
  build: { chunkSizeWarningLimit: 700 },
  test: { include: ["tests/**/*.test.ts"] },
});
