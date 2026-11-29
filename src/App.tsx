// src/App.tsx
import React, { useCallback, useMemo, useRef, useState } from 'react';
import { PhoenixEmblem } from './components/PhoenixEmblem';
import {
  BAND_MEMBERS,
  OPEN_GAPS,
  PHOENIX_LINES,
  PORTALS,
  SYSTEM_STATUS,
  VERIFIED_FACTS,
} from './data/groveData';
import {
  GroveScene,
  type FocusCommand,
  type SceneTarget,
  type VrReadoutContent,
} from './three/GroveScene';
import {
  isSpeechAvailable,
  playAcousticGuitarChord,
  speakPhoenixLine,
  stopPhoenixSpeech,
} from './utils/audioSpeech';

type ActivePanel =
  | { kind: 'portal'; id: string }
  | { kind: 'phoenix' }
  | { kind: 'band'; id: string }
  | { kind: 'guitar' }
  | { kind: 'mission-wall' }
  | { kind: 'network-status' }
  | { kind: 'vr-info' }
  | null;

export const App: React.FC = () => {
  const [activePanel, setActivePanel] = useState<ActivePanel>(null);
  const [focusCommand, setFocusCommand] = useState<FocusCommand | null>(null);
  const [lineIndex, setLineIndex] = useState<number>(0);
  const [isSpeaking, setIsSpeaking] = useState<boolean>(false);
  const [speechNotice, setSpeechNotice] = useState<string>('');
  const [xrSupported, setXrSupported] = useState<boolean | null>(null);
  const [vrPresenting, setVrPresenting] = useState<boolean>(false);
  const [vrError, setVrError] = useState<string>('');

  const enterVrFnRef = useRef<(() => Promise<void>) | null>(null);
  const nonceRef = useRef<number>(1);

  const issueFocus = useCallback((target: SceneTarget) => {
    nonceRef.current += 1;
    setFocusCommand({ target, nonce: nonceRef.current });
  }, []);

  const registerEnterVr = useCallback((fn: () => Promise<void>) => {
    enterVrFnRef.current = fn;
  }, []);

  const speakLineByIndex = useCallback((idx: number) => {
    const line = PHOENIX_LINES[idx];
    setLineIndex(idx);
    const mode = speakPhoenixLine(
      line.text,
      () => setIsSpeaking(true),
      () => setIsSpeaking(false)
    );
    setSpeechNotice(
      mode === 'speech'
        ? 'Playing recorded line locally via browser speech synthesis.'
        : 'Browser speech synthesis unavailable — showing text transcript.'
    );
  }, []);

  const openTalkWithPhoenix = useCallback(
    (advanceLine: boolean) => {
      issueFocus({ kind: 'phoenix' });
      setActivePanel({ kind: 'phoenix' });
      const nextIdx = advanceLine
        ? (lineIndex + 1) % PHOENIX_LINES.length
        : lineIndex;
      speakLineByIndex(nextIdx);
    },
    [issueFocus, lineIndex, speakLineByIndex]
  );

  const handleSceneSelect = useCallback(
    (target: Exclude<SceneTarget, { kind: 'home' }>) => {
      if (target.kind === 'phoenix') {
        openTalkWithPhoenix(activePanel?.kind === 'phoenix');
        return;
      }
      if (target.kind === 'guitar') {
        playAcousticGuitarChord();
        setActivePanel({ kind: 'guitar' });
        return;
      }
      setActivePanel(target);
    },
    [activePanel?.kind, openTalkWithPhoenix]
  );

  const handleHomeTap = useCallback(() => {
    stopPhoenixSpeech();
    setIsSpeaking(false);
    setActivePanel(null);
    issueFocus({ kind: 'home' });
  }, [issueFocus]);

  const handlePortalTap = useCallback(
    (portalId: string) => {
      issueFocus({ kind: 'portal', id: portalId });
      setActivePanel({ kind: 'portal', id: portalId });
    },
    [issueFocus]
  );

  const handleEnterVrTap = useCallback(async () => {
    setVrError('');
    if (!xrSupported || !enterVrFnRef.current) {
      setActivePanel({ kind: 'vr-info' });
      return;
    }
    try {
      await enterVrFnRef.current();
    } catch {
      setVrError('Could not start WebXR session — staying in flat 3D mode.');
      setActivePanel({ kind: 'vr-info' });
    }
  }, [xrSupported]);

  const activePortal = useMemo(() => {
    if (activePanel?.kind !== 'portal') return null;
    return PORTALS.find((p) => p.id === activePanel.id) ?? null;
  }, [activePanel]);

  const activeBandMember = useMemo(() => {
    if (activePanel?.kind !== 'band') return null;
    return BAND_MEMBERS.find((m) => m.id === activePanel.id) ?? null;
  }, [activePanel]);

  const vrReadout = useMemo<VrReadoutContent>(() => {
    if (activePortal) {
      return {
        heading: `${activePortal.name} (${activePortal.status})`,
        body: `${activePortal.description} ${activePortal.honestNote}`,
      };
    }
    if (activeBandMember) {
      return {
        heading: `${activeBandMember.name} — ${activeBandMember.seatLabel}`,
        body: activeBandMember.line,
      };
    }
    if (activePanel?.kind === 'phoenix') {
      return {
        heading: 'Phoenix — Tap to hear Phoenix speak',
        body: PHOENIX_LINES[lineIndex].text,
      };
    }
    if (activePanel?.kind === 'guitar') {
      return {
        heading: 'The Bench & Guitar',
        body: 'Resting beside the bench in the clearing. Soft acoustic chord played locally.',
      };
    }
    if (activePanel?.kind === 'mission-wall') {
      return {
        heading: 'Honest Mission Wall',
        body: `Network: ${SYSTEM_STATUS.networkState} (${SYSTEM_STATUS.networkSummary}) · Core Energy Systems: ${SYSTEM_STATUS.coreEnergyLabel}`,
      };
    }
    return {
      heading: 'Phoenix Grove — Arrival Hub',
      body: `Point and trigger on Phoenix, any of the 5 portals, the band, or the Honest Mission Wall. Network: ${SYSTEM_STATUS.networkState}.`,
    };
  }, [activeBandMember, activePanel?.kind, activePortal, lineIndex]);

  return (
    <div className="grove-shell">
      <GroveScene
        focusCommand={focusCommand}
        vrReadout={vrReadout}
        onSelectTarget={handleSceneSelect}
        onXrSupportChange={setXrSupported}
        onVrPresentingChange={setVrPresenting}
        onRegisterEnterVr={registerEnterVr}
      />

      {/* Top HUD */}
      <header className="hud-top">
        <div className="hud-brand">
          <PhoenixEmblem size={38} />
          <div>
            <h1 className="hud-brand-title">Phoenix Grove</h1>
            <p className="hud-brand-sub">
              Step 1 · Grove Arrival Hub + Honest Mission Wall
            </p>
          </div>
        </div>

        <div className="hud-top-actions">
          <button
            type="button"
            className={`tap-btn tap-btn-down ${
              activePanel?.kind === 'network-status' ? 'tap-btn-active' : ''
            }`}
            onClick={() => setActivePanel({ kind: 'network-status' })}
          >
            Network: {SYSTEM_STATUS.networkState} (9 ports down)
          </button>

          <button
            type="button"
            className="tap-btn"
            onClick={handleHomeTap}
          >
            Clearing Home
          </button>

          <button
            type="button"
            className={`tap-btn ${
              xrSupported ? 'tap-btn-vr' : 'tap-btn-vr-absent'
            }`}
            onClick={() => void handleEnterVrTap()}
          >
            {vrPresenting
              ? 'Exit VR'
              : xrSupported === null
                ? 'Checking VR...'
                : xrSupported
                  ? 'Enter VR'
                  : 'VR Unavailable (Flat 3D Active)'}
          </button>
        </div>
      </header>

      {/* Active One-Tap Detail Card */}
      {activePanel && (
        <section className="detail-card" aria-live="polite">
          {activePortal && (
            <>
              <div className="detail-header">
                <div>
                  <h2 className="detail-title">{activePortal.name}</h2>
                  <p className="detail-subtitle">Grove Clearing Portal</p>
                </div>
                <button
                  type="button"
                  className="tap-btn"
                  onClick={() => setActivePanel(null)}
                >
                  Close
                </button>
              </div>

              <div>
                <span
                  className={`status-badge ${
                    activePortal.status === 'LIVE'
                      ? 'status-live'
                      : activePortal.status === 'REFERENCE ONLY'
                        ? 'status-reference'
                        : 'status-unbuilt'
                  }`}
                >
                  {activePortal.status}
                </span>
              </div>

              <p className="detail-body">{activePortal.description}</p>
              <p className="detail-note">{activePortal.honestNote}</p>

              {activePortal.url && (
                <div className="talk-controls">
                  <a
                    className="tap-btn tap-btn-live"
                    href={activePortal.url}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    Open AeroForge Studio ↗
                  </a>
                </div>
              )}
            </>
          )}

          {activePanel.kind === 'phoenix' && (
            <>
              <div className="detail-header">
                <div>
                  <h2 className="detail-title">Phoenix — Talk Together</h2>
                  <p className="detail-subtitle">
                    Tap to hear Phoenix speak
                  </p>
                </div>
                <button
                  type="button"
                  className="tap-btn"
                  onClick={() => setActivePanel(null)}
                >
                  Close
                </button>
              </div>

              <p className="detail-note">
                <strong>Tap to hear Phoenix speak:</strong> pre-written local
                welcome lines using browser speech and text — not multi-person
                real-time voice.{' '}
                {speechNotice ||
                  (isSpeechAvailable()
                    ? 'Ready to play locally.'
                    : 'Transcript mode active.')}
              </p>

              <div className="talk-controls">
                <button
                  type="button"
                  className="tap-btn tap-btn-gold"
                  onClick={() =>
                    speakLineByIndex((lineIndex + 1) % PHOENIX_LINES.length)
                  }
                >
                  Tap to hear Phoenix speak (Next Line)
                </button>

                {isSpeaking && (
                  <button
                    type="button"
                    className="tap-btn"
                    onClick={() => {
                      stopPhoenixSpeech();
                      setIsSpeaking(false);
                    }}
                  >
                    Stop Voice
                  </button>
                )}
              </div>

              <div className="talk-line-list">
                {PHOENIX_LINES.map((line, idx) => (
                  <button
                    key={line.id}
                    type="button"
                    className={`tap-btn talk-line-btn ${
                      idx === lineIndex ? 'tap-btn-active' : ''
                    }`}
                    onClick={() => speakLineByIndex(idx)}
                  >
                    <span>
                      <strong>{line.topic}:</strong> {line.text}
                    </span>
                  </button>
                ))}
              </div>
            </>
          )}

          {activeBandMember && (
            <>
              <div className="detail-header">
                <div>
                  <h2 className="detail-title">{activeBandMember.name}</h2>
                  <p className="detail-subtitle">
                    {activeBandMember.seatLabel}
                  </p>
                </div>
                <button
                  type="button"
                  className="tap-btn"
                  onClick={() => setActivePanel(null)}
                >
                  Close
                </button>
              </div>

              <p className="detail-body">“{activeBandMember.line}”</p>

              <div className="ledger-section">
                <p className="ledger-heading">Band in the Clearing (10)</p>
                <div className="band-strip">
                  {BAND_MEMBERS.map((member) => (
                    <button
                      key={member.id}
                      type="button"
                      className={`tap-btn band-chip ${
                        member.id === activeBandMember.id ? 'tap-btn-active' : ''
                      }`}
                      onClick={() => {
                        issueFocus({ kind: 'band', id: member.id });
                        setActivePanel({ kind: 'band', id: member.id });
                      }}
                    >
                      {member.name}
                    </button>
                  ))}
                </div>
              </div>
            </>
          )}

          {activePanel.kind === 'guitar' && (
            <>
              <div className="detail-header">
                <div>
                  <h2 className="detail-title">The Bench &amp; Guitar</h2>
                  <p className="detail-subtitle">Clearing Home Base</p>
                </div>
                <button
                  type="button"
                  className="tap-btn"
                  onClick={() => setActivePanel(null)}
                >
                  Close
                </button>
              </div>

              <p className="detail-body">
                The wooden bench sits beside the clearing center with Ash and
                Wren, and the acoustic guitar rests right beside it for quiet
                gatherings.
              </p>

              <div className="talk-controls">
                <button
                  type="button"
                  className="tap-btn tap-btn-gold"
                  onClick={() => playAcousticGuitarChord()}
                >
                  Strum Guitar Chord
                </button>
                <button
                  type="button"
                  className="tap-btn"
                  onClick={() => handlePortalTap('grove-music-stage')}
                >
                  View Grove Music Stage Portal
                </button>
              </div>
            </>
          )}

          {activePanel.kind === 'mission-wall' && (
            <>
              <div className="detail-header">
                <div>
                  <h2 className="detail-title">What We Need to Accomplish</h2>
                  <p className="detail-subtitle">
                    Honest Mission Wall — Open Ledger
                  </p>
                </div>
                <button
                  type="button"
                  className="tap-btn"
                  onClick={() => setActivePanel(null)}
                >
                  Close
                </button>
              </div>

              <div className="ledger-section">
                <h3 className="ledger-heading">Verified Facts</h3>
                <ul className="ledger-list">
                  {VERIFIED_FACTS.map((fact) => (
                    <li key={fact.label}>
                      <strong>{fact.label}:</strong> {fact.detail}
                    </li>
                  ))}
                </ul>
              </div>

              <div className="ledger-section">
                <h3 className="ledger-heading">Open Gaps</h3>
                <ul className="ledger-list">
                  {OPEN_GAPS.map((gap) => (
                    <li key={gap.label}>
                      <strong>{gap.label}:</strong> {gap.detail}
                    </li>
                  ))}
                </ul>
              </div>
            </>
          )}

          {activePanel.kind === 'network-status' && (
            <>
              <div className="detail-header">
                <div>
                  <h2 className="detail-title">Network &amp; Core Energy</h2>
                  <p className="detail-subtitle">Honest Status Board</p>
                </div>
                <button
                  type="button"
                  className="tap-btn"
                  onClick={() => setActivePanel(null)}
                >
                  Close
                </button>
              </div>

              <div className="ledger-section">
                <span className="status-badge status-down">
                  NETWORK: {SYSTEM_STATUS.networkState}
                </span>
                <p className="detail-body">{SYSTEM_STATUS.networkSummary}</p>
              </div>

              <div className="ledger-section">
                <span className="status-badge status-reference">
                  CORE ENERGY SYSTEMS
                </span>
                <p className="detail-body">
                  <strong>{SYSTEM_STATUS.coreEnergyLabel}</strong>
                </p>
                <p className="detail-note">{SYSTEM_STATUS.coreEnergySummary}</p>
              </div>
            </>
          )}

          {activePanel.kind === 'vr-info' && (
            <>
              <div className="detail-header">
                <div>
                  <h2 className="detail-title">WebXR Status</h2>
                  <p className="detail-subtitle">Flat 3D Clearing Active</p>
                </div>
                <button
                  type="button"
                  className="tap-btn"
                  onClick={() => setActivePanel(null)}
                >
                  Close
                </button>
              </div>

              <p className="detail-body">
                {vrError ||
                  'WebXR immersive-vr is not offered by this browser right now. The flat 3D Phoenix Grove scene stays active and works with touch, mouse, or Quest browser pointer.'}
              </p>
            </>
          )}
        </section>
      )}

      {/* Always-visible One-Tap Navigation Dock */}
      <nav className="hud-bottom" aria-label="Phoenix Grove Navigation">
        <div className="hud-dock">
          <div className="dock-row">
            <span className="dock-label">Grove:</span>
            <button
              type="button"
              className={`tap-btn tap-btn-gold ${
                activePanel?.kind === 'phoenix' ? 'tap-btn-active' : ''
              }`}
              onClick={() => openTalkWithPhoenix(false)}
            >
              TALK (Phoenix)
            </button>

            <button
              type="button"
              className={`tap-btn ${
                activePanel?.kind === 'mission-wall' ? 'tap-btn-active' : ''
              }`}
              onClick={() => {
                issueFocus({ kind: 'mission-wall' });
                setActivePanel({ kind: 'mission-wall' });
              }}
            >
              Honest Mission Wall
            </button>

            <button
              type="button"
              className={`tap-btn ${
                activePanel?.kind === 'guitar' ? 'tap-btn-active' : ''
              }`}
              onClick={() => {
                playAcousticGuitarChord();
                issueFocus({ kind: 'guitar' });
                setActivePanel({ kind: 'guitar' });
              }}
            >
              Bench &amp; Guitar
            </button>

            <button
              type="button"
              className={`tap-btn ${
                activePanel?.kind === 'band' ? 'tap-btn-active' : ''
              }`}
              onClick={() => {
                const first = BAND_MEMBERS[0];
                issueFocus({ kind: 'band', id: first.id });
                setActivePanel({ kind: 'band', id: first.id });
              }}
            >
              Band (10)
            </button>

            <button
              type="button"
              className={`tap-btn ${
                activePanel?.kind === 'network-status' ? 'tap-btn-active' : ''
              }`}
              onClick={() => setActivePanel({ kind: 'network-status' })}
            >
              Core Energy &amp; Ports
            </button>
          </div>

          <div className="dock-row">
            <span className="dock-label">Portals:</span>
            {PORTALS.map((portal) => (
              <button
                key={portal.id}
                type="button"
                className={`tap-btn ${
                  portal.status === 'LIVE' ? 'tap-btn-live' : ''
                } ${
                  activePanel?.kind === 'portal' && activePanel.id === portal.id
                    ? 'tap-btn-active'
                    : ''
                }`}
                onClick={() => handlePortalTap(portal.id)}
              >
                <span>{portal.name}</span>
                <span className="mini-tag">{portal.shortTag}</span>
              </button>
            ))}
          </div>
        </div>
      </nav>
    </div>
  );
};

export default App;