import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App.jsx";
import "./index.css";

const CACHE_RESET_VERSION = "cache_reset_2026_02_19_v1";

if (typeof window !== "undefined") {
  const alreadyReset = localStorage.getItem(CACHE_RESET_VERSION) === "done";
  if (!alreadyReset) {
    const theme = localStorage.getItem("theme");
    localStorage.clear();
    sessionStorage.clear();
    if (theme) localStorage.setItem("theme", theme);
    localStorage.setItem(CACHE_RESET_VERSION, "done");
  }
}

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
