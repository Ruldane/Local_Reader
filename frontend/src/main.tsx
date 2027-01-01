import "@fontsource/grenze/500.css";
import "@fontsource/grenze/600.css";
import "@fontsource-variable/schibsted-grotesk/index.css";
import "./design/tokens.css";
import "./design/base.css";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";

// The server is on this PC, so requests must go out even when the browser says "offline".
const networkMode = "always";

const queries = new QueryClient({
  defaultOptions: {
    queries: { networkMode, retry: 1, staleTime: 10_000, refetchOnWindowFocus: false },
    mutations: { networkMode },
  },
});

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queries}>
      <App />
    </QueryClientProvider>
  </StrictMode>,
);
