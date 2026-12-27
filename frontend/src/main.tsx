import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { QueryClientProvider } from "@tanstack/react-query";

import App from "./App";
import { queryClient } from "./lib/queryClient";

import "./index.css";
import AccountPage from "./features/account/AccountPage";

createRoot(
  document.getElementById("root")!,
).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <AccountPage>
        <App />
      </AccountPage>
    </QueryClientProvider>
  </StrictMode>,
);
