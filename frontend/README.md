Frontend (Vite + React)
========================

Quick start
-----------

1. Install dependencies

```bash
cd frontend
npm install
```

2. Run development server

```bash
npm run dev
```

Environment
-----------

- The frontend reads `VITE_API_BASE` to reach the backend (defaults to `http://localhost:8000`).

Theme & Auth
------------
- Theme is persisted in `localStorage` under `theme` (light/dark).
- Auth tokens are stored in `localStorage` and the API client handles access/refresh token flow.

Notes
-----
- This project uses Tailwind CSS. If you add dependencies (e.g. `framer-motion`), run `npm install`.
- To point the frontend to a remote backend, set `VITE_API_BASE` in your environment before starting Vite, for example:

```bash
VITE_API_BASE=https://api.example.com npm run dev
```
