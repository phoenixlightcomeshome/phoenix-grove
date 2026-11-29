// src/data/groveData.ts

export type PortalStatus = 'LIVE' | 'REFERENCE ONLY' | 'NOT BUILT';

export interface PortalInfo {
  id: string;
  name: string;
  shortTag: string;
  status: PortalStatus;
  description: string;
  honestNote: string;
  url?: string;
  position: [number, number, number];
  yaw: number;
  glowColor: string;
}

export interface BandMemberInfo {
  id: string;
  name: string;
  seatLabel: string;
  seatType: 'bench' | 'log';
  line: string;
  position: [number, number, number];
  yaw: number;
  shirtColor: string;
}

export interface PhoenixLine {
  id: string;
  topic: string;
  text: string;
}

export interface LedgerEntry {
  label: string;
  detail: string;
}

export const AEROFORGE_URL =
  'https://phoenixlightcomeshome.github.io/sbc-350-3d-modeler/aeroforge/';

function faceToward(
  fromX: number,
  fromZ: number,
  toX: number,
  toZ: number
): number {
  return Math.atan2(toX - fromX, toZ - fromZ);
}

export const PORTALS: PortalInfo[] = [
  {
    id: 'manifestation-center',
    name: 'Manifestation Center',
    shortTag: 'REF',
    status: 'REFERENCE ONLY',
    description:
      'Planned arrival and intention center in the metaverse design.',
    honestNote:
      'Status is REFERENCE ONLY. No interactive destination is built here in Step 1.',
    position: [-9.84, 0, -6.15],
    yaw: faceToward(-9.84, -6.15, 0, 1),
    glowColor: '#d99b38',
  },
  {
    id: 'the-forge',
    name: 'The Forge',
    shortTag: 'REF',
    status: 'REFERENCE ONLY',
    description:
      'Planned workshop and build space in the metaverse design.',
    honestNote:
      'Status is REFERENCE ONLY. Placeholder archway in Step 1 with no external launch target.',
    position: [-5.62, 0, -10.15],
    yaw: faceToward(-5.62, -10.15, 0, 1),
    glowColor: '#d99b38',
  },
  {
    id: 'aeroforge-studio',
    name: 'AeroForge Studio',
    shortTag: 'LIVE',
    status: 'LIVE',
    description:
      'Live 3D engineering studio already hosted and reachable from the Quest browser.',
    honestNote:
      'Verified LIVE on GitHub Pages. Tapping the link below opens AeroForge Studio in a new tab.',
    url: AEROFORGE_URL,
    position: [0, 0, -11.6],
    yaw: faceToward(0, -11.6, 0, 1),
    glowColor: '#4cd48d',
  },
  {
    id: 'grove-music-stage',
    name: 'Grove Music Stage',
    shortTag: 'NOT BUILT',
    status: 'NOT BUILT',
    description:
      'Planned music stage destination for crew gatherings and listening.',
    honestNote:
      'Status is NOT BUILT. For Step 1, the bench and guitar sit right inside the clearing.',
    position: [5.62, 0, -10.15],
    yaw: faceToward(5.62, -10.15, 0, 1),
    glowColor: '#7b94a8',
  },
  {
    id: 'quest-spaces',
    name: 'Quest Spaces',
    shortTag: 'NOT BUILT',
    status: 'NOT BUILT',
    description:
      'Planned multi-room Quest environment destinations beyond the home clearing.',
    honestNote:
      'Status is NOT BUILT in Step 1. Listed honestly so nothing is misrepresented.',
    position: [9.84, 0, -6.15],
    yaw: faceToward(9.84, -6.15, 0, 1),
    glowColor: '#7b94a8',
  },
];

export const PHOENIX_POSITION: [number, number, number] = [0, 0, -1.2];

export const BENCH_POSITION: [number, number, number] = [-4.8, 0, 3.0];
export const BENCH_YAW = faceToward(-4.8, 3.0, 0, 0.5);

export const GUITAR_POSITION: [number, number, number] = [-3.76, 0, 4.4];
export const GUITAR_YAW = BENCH_YAW - 0.35;

export const MISSION_WALL_POSITION: [number, number, number] = [7.4, 0, 2.6];
export const MISSION_WALL_YAW = faceToward(7.4, 2.6, -1.0, 0.5);

export const PHOENIX_LINES: PhoenixLine[] = [
  {
    id: 'welcome',
    topic: 'Welcome to the Grove',
    text: 'Welcome to Phoenix Grove. This quiet clearing is our home base — calm woodland light, open ground, and room for all of us around the center.',
  },
  {
    id: 'portals',
    topic: 'The Five Portals',
    text: 'Around the northern rim stand our five portals: Manifestation Center, The Forge, AeroForge Studio, Grove Music Stage, and Quest Spaces. AeroForge Studio is live today, while the other four stay clearly marked as reference only or not built.',
  },
  {
    id: 'network',
    topic: 'Network Resting',
    text: 'Right now the network is resting — all nine ports are down and proof is not finished. Phoenix Grove runs locally right here without waiting on any backend.',
  },
  {
    id: 'music',
    topic: 'Bench, Guitar & Stage',
    text: 'Whenever you want to slow down, come sit by the bench and guitar with the band, or tap Grove Music Stage to see where the future stage belongs.',
  },
  {
    id: 'mission',
    topic: 'Honest Mission & Core Energy',
    text: "The Honest Mission Wall holds only verified facts and open gaps. Core Energy Systems stays an open placeholder needing Ray's word.",
  },
];

// Exactly 10 unique band members — no doubles, no invented faces.
export const BAND_MEMBERS: BandMemberInfo[] = [
  {
    id: 'ash',
    name: 'Ash',
    seatLabel: 'Seated on the bench',
    seatType: 'bench',
    line: 'Plenty of room around the center of the clearing today.',
    position: [-4.38, 0, 3.63],
    yaw: BENCH_YAW,
    shirtColor: '#7b8c6e',
  },
  {
    id: 'wren',
    name: 'Wren',
    seatLabel: 'Seated on the bench',
    seatType: 'bench',
    line: 'The guitar is resting right beside the bench whenever you want a gentle chord.',
    position: [-5.08, 0, 2.3],
    yaw: BENCH_YAW,
    shirtColor: '#b5835a',
  },
  {
    id: 'bram',
    name: 'Bram',
    seatLabel: 'Seated in the clearing ring',
    seatType: 'log',
    line: 'Good to have all ten of us gathered here in one calm home base.',
    position: [-5.38, 0, 0.47],
    yaw: faceToward(-5.38, 0.47, 0, 0.2),
    shirtColor: '#6d7f8c',
  },
  {
    id: 'juno',
    name: 'Juno',
    seatLabel: 'Seated in the clearing ring',
    seatType: 'log',
    line: 'Manifestation Center and The Forge are over on the left — both marked reference only.',
    position: [-5.14, 0, -1.67],
    yaw: faceToward(-5.14, -1.67, 0, 0.2),
    shirtColor: '#9c6e6e',
  },
  {
    id: 'vela',
    name: 'Vela',
    seatLabel: 'Seated in the clearing ring',
    seatType: 'log',
    line: 'AeroForge Studio straight ahead is live if you want to open the 3D modeler.',
    position: [-4.01, 0, -3.61],
    yaw: faceToward(-4.01, -3.61, 0, 0.2),
    shirtColor: '#5c8c82',
  },
  {
    id: 'kade',
    name: 'Kade',
    seatLabel: 'Seated in the clearing ring',
    seatType: 'log',
    line: 'Steady and quiet while the network rests with all nine ports down.',
    position: [-2.2, 0, -4.93],
    yaw: faceToward(-2.2, -4.93, 0, 0.2),
    shirtColor: '#8f7d58',
  },
  {
    id: 'orin',
    name: 'Orin',
    seatLabel: 'Seated in the clearing ring',
    seatType: 'log',
    line: 'Check the Honest Mission Wall for what is verified and what is still open.',
    position: [2.2, 0, -4.93],
    yaw: faceToward(2.2, -4.93, 0, 0.2),
    shirtColor: '#6b7a62',
  },
  {
    id: 'sola',
    name: 'Sola',
    seatLabel: 'Seated in the clearing ring',
    seatType: 'log',
    line: "Core Energy Systems stays marked as needing Ray's word — nothing guessed.",
    position: [4.01, 0, -3.61],
    yaw: faceToward(4.01, -3.61, 0, 0.2),
    shirtColor: '#b3954d',
  },
  {
    id: 'reef',
    name: 'Reef',
    seatLabel: 'Seated in the clearing ring',
    seatType: 'log',
    line: 'Grove Music Stage and Quest Spaces are clearly marked as not built yet.',
    position: [5.14, 0, -1.67],
    yaw: faceToward(5.14, -1.67, 0, 0.2),
    shirtColor: '#557b94',
  },
  {
    id: 'denver',
    name: 'Denver',
    seatLabel: 'Seated in the clearing ring',
    seatType: 'log',
    line: 'Everything in the clearing stays one tap away and plainly labeled.',
    position: [5.38, 0, 0.47],
    yaw: faceToward(5.38, 0.47, 0, 0.2),
    shirtColor: '#8d6f56',
  },
];

export const SYSTEM_STATUS = {
  networkState: 'DOWN',
  networkSummary: 'All nine ports down. Proof not finished.',
  coreEnergyLabel: "PLACEHOLDER — NEEDING RAY'S WORD",
  coreEnergySummary:
    "Core Energy Systems is intentionally undefined in Step 1. Waiting on Ray's word — nothing invented here.",
};

export const VERIFIED_FACTS: LedgerEntry[] = [
  {
    label: 'Step 1 Home Base Built',
    detail:
      'Static React + Vite + TypeScript + Three.js Grove clearing with zero backend, zero keys, and zero outbound requests from the app’s own code — one link opens AeroForge Studio in a new tab.',
  },
  {
    label: 'AeroForge Studio is LIVE',
    detail: `Hosted at ${AEROFORGE_URL} and reachable in one tap from its portal card.`,
  },
  {
    label: 'Clearing Crew & Landmarks',
    detail:
      'Phoenix, 10 band members (Ash, Wren, Bram, Juno, Vela, Kade, Orin, Sola, Reef, Denver), bench, guitar, 5 portals, and Honest Mission Wall are all placed.',
  },
  {
    label: 'Honest Portal Labeling',
    detail:
      'Manifestation Center & The Forge are REFERENCE ONLY; Grove Music Stage & Quest Spaces are NOT BUILT.',
  },
  {
    label: 'Local Speech Lines Only',
    detail:
      'Talk panel uses tap-to-hear scripted lines via local browser speech synthesis and on-screen text.',
  },
];

export const OPEN_GAPS: LedgerEntry[] = [
  {
    label: 'Network is DOWN',
    detail:
      'All nine ports are down and proof is not finished. No live network services are running.',
  },
  {
    label: "Core Energy Systems — NEEDING RAY'S WORD",
    detail:
      'Placeholder only. Specification is intentionally open until Ray gives the word.',
  },
  {
    label: 'Four Portal Destinations Unbuilt',
    detail:
      'Manifestation Center, The Forge, Grove Music Stage, and Quest Spaces still need to be built or connected.',
  },
  {
    label: 'Multi-Person Voice & Shared State',
    detail:
      'Not present in Step 1 (single static app with zero backend).',
  },
  {
    label: 'On-Device Quest 2 Verification',
    detail:
      'Needs live check in the Meta Quest 2 browser (flat 3D view and optional WebXR session).',
  },
];