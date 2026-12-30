import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { MotionConfig } from "framer-motion";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import App from "./App";
import { IS_DEMO } from "./api/client";
import { boot, onSignOut } from "./api/session";
import "./index.css";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 60_000, retry: 1, refetchOnWindowFocus: false },
  },
});

onSignOut.add(() => queryClient.clear());

// Restore a saved session before the first render so protected pages do not bounce a signed-in user to /login.
void (IS_DEMO ? Promise.resolve() : boot().catch(() => undefined)).then(() =>
  createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <MotionConfig reducedMotion="user">
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </QueryClientProvider>
    </MotionConfig>
  </StrictMode>,
),
);
