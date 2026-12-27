import "@fontsource-variable/inter";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import { StoreProvider } from "./state";
import "./styles.css";

const root = createRoot(document.getElementById("root")!);

async function start() {
  try {
    const { texts } = await (await fetch("/api/texts")).json();
    root.render(
      <StrictMode>
        <StoreProvider texts={texts}>
          <App />
        </StoreProvider>
      </StrictMode>,
    );
  } catch {
    // the dictionary itself did not load, so this one message is built in
    root.render(
      <p className="boot-error">
        The app did not load. <a href="/">Try again</a>
      </p>,
    );
  }
}

start();
