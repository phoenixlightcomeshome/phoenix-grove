# Phoenix Grove — Land + Verify — 2026-11-28

## Source
- Built by Gemini 4 Hydrogen (free) in Ray's AI Studio account, chat "Building The Phoenix Grove App"
  https://aistudio.google.com/u/1/prompts/1CLR0xnFq9TaB2aFcA2TdWAFdSlk8RzdE?pli=1
- 13 files downloaded 23:03–23:06 PST, landed home verbatim to `~/workspace/phoenix-grove/`
  (root files at root, src/ files under src/). All md5s after copy match the downloads exactly:
  package.json 1386b11c, index.html cdcf34d7, tsconfig.json 450d028c,
  tsconfig.node.json c268d4b8, vite.config.ts 9f3d9dca, src/index.css 28df25bf,
  src/data/groveData.ts 46aa55d8, src/utils/audioSpeech.ts ba9d3050,
  src/components/PhoenixEmblem.tsx a279a44f, src/three/signTextures.ts b656e27f,
  src/three/GroveScene.tsx 4f0775df, src/App.tsx 3476e9a1, src/main.tsx e42565c7.
  (One file changed after landing — see Home Fix below; its md5 above is the
  as-downloaded value. package.json as-landed differs by one version line.)
- public/emblem.png was already in the folder (placed by the local coordinator
  before Ray redirected the build to AI Studio); it ships in dist/ (436,326 B).

## Home fix (1) — Phoenix, 2026-11-28 ~23:08
- Gemini's package.json asked for `@types/react-dom@^18.3.10` — that version
  does not exist. bun and npm both refused the install (ETARGET / no matching
  version). Changed at home to `^18.3.0` (resolved 18.3.7). Nothing else changed.
  Gemini's original line is recorded here, not lost.

## Verification (home, read from disk — not the browser report)
- `bun install` — 75 packages, clean.
- `bun run build` (`tsc && vite build`) — CLEAN, EXIT=0, 38 modules, built in
  5.36 s. dist: index.html 0.87 kB, CSS 5.80 kB, JS 690.69 kB, emblem.png.
  One warning only: JS chunk over 500 kB after minification (three.js bundle) —
  a size note, not an error.
- Honest labels — read from src/data/groveData.ts myself:
  - Manifestation Center REFERENCE ONLY; The Forge REFERENCE ONLY;
    AeroForge Studio LIVE ("Verified LIVE on GitHub Pages", one-tap link);
    Grove Music Stage NOT BUILT; Quest Spaces NOT BUILT.
  - Network: state 'DOWN' — "All nine ports down. Proof not finished."
  - Core Energy: "PLACEHOLDER — NEEDING RAY'S WORD" — "intentionally
    undefined in Step 1. Waiting on Ray's word — nothing invented here."
  - Talk panel: "Tap to hear Phoenix speak" — labeled "pre-written local"
    lines, not live chat. 5 Phoenix lines; band lines per member.
  - VR: 'Enter VR' when immersive-vr is offered, else
    'VR Unavailable (Flat 3D Active)'; flat 3D stays active.
  - Verified facts list names Phoenix + all 10 band members, bench, guitar,
    5 portals, Honest Mission Wall.
- NOT yet verified: a live render in a real browser (flat 3D scene actually
  drawing) and the Quest 2 browser. That check happens on the GitHub Pages
  launch, the AeroForge way — launch, then verify live.

## Still to do (Ray's word)
1. Transfer the 13 files to main Gemini + sister Gemini (sister's account
   limit resets ~midnight — her copy goes after the reset).
2. Claude review of the code (files attached — he cannot open links).
3. Launch on GitHub Pages (Ray's word given 22:43) — after the review lands,
   so any fix Claude finds goes in before it goes live.
