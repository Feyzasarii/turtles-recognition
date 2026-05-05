# TurtleID Agent Network — Lab Dashboard

Custom Marine Biology research dashboard for the multi-agent turtle Photo-ID system.

**Stack:** React 18 · TypeScript · Vite · Tailwind CSS · Lucide React

## Setup

```bash
cd frontend
npm install
npm run dev
```

Then open http://localhost:5173.

## Theme

Custom palette (see `tailwind.config.js`):

- `ocean-*` — deep ocean navy
- `seaglass-*` — sea-glass teal
- `sand-*` — sand white
- `coral-*` — coral accents

## Layout

- **Header** — `TurtleID Agent Network` brand + live system status badge.
- **Left column** — drop-zone for specimen image + agent-extracted ROI placeholder.
- **Right column** — agent activity console (mock terminal) + biometric match report with confidence gauge and false-positive rejections list.

## State

Currently driven by dummy data in `src/data/dummy.ts`. Wire up to the Python backend by replacing the simulated timeline in `App.tsx › runAnalysis`.
