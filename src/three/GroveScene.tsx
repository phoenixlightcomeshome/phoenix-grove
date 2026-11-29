// src/three/GroveScene.tsx
import React, { useEffect, useRef } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import {
  BAND_MEMBERS,
  BENCH_POSITION,
  BENCH_YAW,
  GUITAR_POSITION,
  GUITAR_YAW,
  MISSION_WALL_POSITION,
  MISSION_WALL_YAW,
  PHOENIX_POSITION,
  PORTALS,
} from '../data/groveData';
import {
  createMissionWallTexture,
  createNameplateTexture,
  createPortalSignTexture,
  createVrReadoutTexture,
} from './signTextures';

export type SceneTarget =
  | { kind: 'home' }
  | { kind: 'phoenix' }
  | { kind: 'mission-wall' }
  | { kind: 'guitar' }
  | { kind: 'portal'; id: string }
  | { kind: 'band'; id: string };

export interface FocusCommand {
  target: SceneTarget;
  nonce: number;
}

export interface VrReadoutContent {
  heading: string;
  body: string;
}

interface GroveSceneProps {
  focusCommand: FocusCommand | null;
  vrReadout: VrReadoutContent;
  onSelectTarget: (target: Exclude<SceneTarget, { kind: 'home' }>) => void;
  onXrSupportChange: (supported: boolean) => void;
  onVrPresentingChange: (presenting: boolean) => void;
  onRegisterEnterVr: (enterFn: () => Promise<void>) => void;
}

interface XRSessionLike extends EventTarget {
  end(): Promise<void>;
}

interface XRSystemLike {
  isSessionSupported(mode: string): Promise<boolean>;
  requestSession(
    mode: string,
    init?: { optionalFeatures?: string[] }
  ): Promise<XRSessionLike>;
}

function makeNameplateSprite(
  label: string,
  accentHex: string,
  scaleX: number,
  scaleY: number
): THREE.Sprite {
  const tex = createNameplateTexture(label, accentHex);
  const mat = new THREE.SpriteMaterial({
    map: tex,
    transparent: true,
    depthWrite: false,
  });
  const sprite = new THREE.Sprite(mat);
  sprite.scale.set(scaleX, scaleY, 1);
  return sprite;
}

function makeContactShadow(radius: number): THREE.Mesh {
  const geo = new THREE.CircleGeometry(radius, 18);
  const mat = new THREE.MeshBasicMaterial({
    color: '#182418',
    transparent: true,
    opacity: 0.28,
    depthWrite: false,
  });
  const disc = new THREE.Mesh(geo, mat);
  disc.rotation.x = -Math.PI / 2;
  disc.position.y = 0.015;
  return disc;
}

function buildPhoenixEmblemMesh(): THREE.Group {
  const group = new THREE.Group();
  const goldMat = new THREE.MeshLambertMaterial({
    color: '#f5c542',
    emissive: '#6e4e0c',
    emissiveIntensity: 0.45,
  });

  const centerDiamond = new THREE.Mesh(
    new THREE.OctahedronGeometry(0.16, 0),
    goldMat
  );
  centerDiamond.scale.set(0.75, 1.35, 0.35);
  group.add(centerDiamond);

  const leftWing = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.08, 0.05), goldMat);
  leftWing.position.set(-0.22, 0.05, 0);
  leftWing.rotation.z = 0.42;
  group.add(leftWing);

  const rightWing = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.08, 0.05), goldMat);
  rightWing.position.set(0.22, 0.05, 0);
  rightWing.rotation.z = -0.42;
  group.add(rightWing);

  return group;
}

function getCameraPoseForTarget(
  target: SceneTarget,
  aspect: number
): { camPos: THREE.Vector3; lookAt: THREE.Vector3 } {
  if (target.kind === 'home') {
    const zPull = aspect < 1 ? 18.2 : 15.0;
    return {
      camPos: new THREE.Vector3(0, 4.1, zPull),
      lookAt: new THREE.Vector3(0, 1.3, -1.5),
    };
  }
  if (target.kind === 'phoenix') {
    return {
      camPos: new THREE.Vector3(0.4, 2.25, 4.3),
      lookAt: new THREE.Vector3(0, 1.35, -1.2),
    };
  }
  if (target.kind === 'mission-wall') {
    return {
      camPos: new THREE.Vector3(2.35, 2.15, 1.34),
      lookAt: new THREE.Vector3(
        MISSION_WALL_POSITION[0],
        1.85,
        MISSION_WALL_POSITION[2]
      ),
    };
  }
  if (target.kind === 'guitar') {
    return {
      camPos: new THREE.Vector3(-1.3, 1.9, 1.25),
      lookAt: new THREE.Vector3(-4.2, 0.85, 3.6),
    };
  }
  if (target.kind === 'portal') {
    const portal = PORTALS.find((p) => p.id === target.id);
    if (portal) {
      const [px, , pz] = portal.position;
      const dx = 0 - px;
      const dz = 0.5 - pz;
      const len = Math.hypot(dx, dz) || 1;
      return {
        camPos: new THREE.Vector3(
          px + (dx / len) * 5.0,
          2.25,
          pz + (dz / len) * 5.0
        ),
        lookAt: new THREE.Vector3(px, 2.0, pz),
      };
    }
  }
  if (target.kind === 'band') {
    const member = BAND_MEMBERS.find((m) => m.id === target.id);
    if (member) {
      const [mx, , mz] = member.position;
      const dx = 0 - mx;
      const dz = 0.2 - mz;
      const len = Math.hypot(dx, dz) || 1;
      return {
        camPos: new THREE.Vector3(
          mx + (dx / len) * 3.0,
          1.75,
          mz + (dz / len) * 3.0
        ),
        lookAt: new THREE.Vector3(mx, 1.05, mz),
      };
    }
  }
  return {
    camPos: new THREE.Vector3(0, 4.1, 15.0),
    lookAt: new THREE.Vector3(0, 1.3, -1.5),
  };
}

export const GroveScene: React.FC<GroveSceneProps> = ({
  focusCommand,
  vrReadout,
  onSelectTarget,
  onXrSupportChange,
  onVrPresentingChange,
  onRegisterEnterVr,
}) => {
  const hostRef = useRef<HTMLDivElement | null>(null);
  const onSelectRef = useRef(onSelectTarget);
  onSelectRef.current = onSelectTarget;

  const focusTriggerRef = useRef<((target: SceneTarget) => void) | null>(null);
  const vrReadoutMeshRef = useRef<THREE.Mesh | null>(null);

  useEffect(() => {
    if (focusCommand && focusTriggerRef.current) {
      focusTriggerRef.current(focusCommand.target);
    }
  }, [focusCommand]);

  useEffect(() => {
    const mesh = vrReadoutMeshRef.current;
    if (!mesh) return;
    const mat = mesh.material as THREE.MeshBasicMaterial;
    const prevMap = mat.map;
    mat.map = createVrReadoutTexture(vrReadout.heading, vrReadout.body);
    mat.needsUpdate = true;
    prevMap?.dispose();
  }, [vrReadout]);

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;

    const width = host.clientWidth || window.innerWidth;
    const height = host.clientHeight || window.innerHeight;
    const aspect = width / Math.max(1, height);

    // Scene & warm calm woodland sky
    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#c9d8c5');
    scene.fog = new THREE.FogExp2('#c9d8c5', 0.017);

    // VR Rig keeps camera cleanly positioned in both flat mode and WebXR
    const vrRig = new THREE.Group();
    scene.add(vrRig);

    const camera = new THREE.PerspectiveCamera(56, aspect, 0.1, 110);
    const initialPose = getCameraPoseForTarget({ kind: 'home' }, aspect);
    camera.position.copy(initialPose.camPos);
    vrRig.add(camera);

    const renderer = new THREE.WebGLRenderer({
      antialias: true,
      powerPreference: 'high-performance',
    });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    renderer.setSize(width, height);
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    renderer.xr.enabled = true;
    host.appendChild(renderer.domElement);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.enablePan = false;
    controls.minDistance = 3.2;
    controls.maxDistance = 21.5;
    controls.minPolarAngle = 0.28;
    controls.maxPolarAngle = 1.42;
    controls.target.copy(initialPose.lookAt);
    controls.update();

    // Gentle warm woodland lighting (lightweight for Quest 2 60-72 FPS)
    const hemiLight = new THREE.HemisphereLight('#fff4d8', '#42593e', 1.15);
    scene.add(hemiLight);

    const sunLight = new THREE.DirectionalLight('#ffdf9e', 1.15);
    sunLight.position.set(14, 22, 16);
    scene.add(sunLight);

    const hearthLight = new THREE.PointLight('#ffd075', 0.85, 15, 1.5);
    hearthLight.position.set(0, 2.8, 0);
    scene.add(hearthLight);

    // Ground clearing
    const outerGround = new THREE.Mesh(
      new THREE.CircleGeometry(42, 40),
      new THREE.MeshLambertMaterial({ color: '#4d6b47' })
    );
    outerGround.rotation.x = -Math.PI / 2;
    scene.add(outerGround);

    const clearingLawn = new THREE.Mesh(
      new THREE.CircleGeometry(13.8, 40),
      new THREE.MeshLambertMaterial({ color: '#618253' })
    );
    clearingLawn.rotation.x = -Math.PI / 2;
    clearingLawn.position.y = 0.005;
    scene.add(clearingLawn);

    const centerCircle = new THREE.Mesh(
      new THREE.CircleGeometry(3.4, 32),
      new THREE.MeshLambertMaterial({ color: '#759160' })
    );
    centerCircle.rotation.x = -Math.PI / 2;
    centerCircle.position.y = 0.01;
    scene.add(centerCircle);

    // Gentle stepping stones from south arrival toward center
    const stoneMat = new THREE.MeshLambertMaterial({ color: '#8d8c7f' });
    const stoneGeo = new THREE.CylinderGeometry(0.55, 0.6, 0.05, 10);
    for (let i = 0; i < 6; i++) {
      const stone = new THREE.Mesh(stoneGeo, stoneMat);
      const offsetSide = i % 2 === 0 ? -0.32 : 0.32;
      stone.position.set(offsetSide, 0.02, 11.4 - i * 1.45);
      scene.add(stone);
    }

    // Instanced low-poly woodland perimeter trees (2 draw calls total!)
    const treePositions: Array<{ x: number; z: number; scale: number }> = [];
    for (let i = 0; i < 42; i++) {
      const deg = -180 + (i / 42) * 360;
      // Leave clear south arrival corridor between +64 deg and +116 deg
      if (deg > 64 && deg < 116) continue;
      const rad = (deg * Math.PI) / 180;
      const ringRadius = 15.6 + (i % 3) * 2.6;
      const scale = 0.85 + ((i * 37) % 10) * 0.045;
      treePositions.push({
        x: Math.cos(rad) * ringRadius,
        z: Math.sin(rad) * ringRadius,
        scale,
      });
    }

    const trunkMesh = new THREE.InstancedMesh(
      new THREE.CylinderGeometry(0.22, 0.34, 2.2, 7),
      new THREE.MeshLambertMaterial({ color: '#5c4330' }),
      treePositions.length
    );
    const canopyMesh = new THREE.InstancedMesh(
      new THREE.ConeGeometry(1.75, 4.4, 7),
      new THREE.MeshLambertMaterial({ color: '#ffffff' }),
      treePositions.length
    );
    const dummy = new THREE.Object3D();
    const pineTones = [
      new THREE.Color('#355939'),
      new THREE.Color('#3e6840'),
      new THREE.Color('#477045'),
    ];
    treePositions.forEach((t, idx) => {
      dummy.position.set(t.x, 1.1 * t.scale, t.z);
      dummy.scale.set(t.scale, t.scale, t.scale);
      dummy.rotation.set(0, idx * 0.7, 0);
      dummy.updateMatrix();
      trunkMesh.setMatrixAt(idx, dummy.matrix);

      dummy.position.set(t.x, 3.6 * t.scale, t.z);
      dummy.updateMatrix();
      canopyMesh.setMatrixAt(idx, dummy.matrix);
      canopyMesh.setColorAt(idx, pineTones[idx % pineTones.length]);
    });
    trunkMesh.instanceMatrix.needsUpdate = true;
    canopyMesh.instanceMatrix.needsUpdate = true;
    if (canopyMesh.instanceColor) {
      canopyMesh.instanceColor.needsUpdate = true;
    }
    scene.add(trunkMesh, canopyMesh);

    const interactiveObjects: THREE.Object3D[] = [];

    // 1. Phoenix — standing calmly at the heart of the clearing (no invented face)
    const phoenixGroup = new THREE.Group();
    phoenixGroup.position.set(...PHOENIX_POSITION);
    phoenixGroup.add(makeContactShadow(0.55));

    const phoenixSkirt = new THREE.Mesh(
      new THREE.CylinderGeometry(0.24, 0.42, 0.95, 10),
      new THREE.MeshLambertMaterial({ color: '#d8b774' })
    );
    phoenixSkirt.position.y = 0.48;
    phoenixGroup.add(phoenixSkirt);

    const phoenixTorso = new THREE.Mesh(
      new THREE.CylinderGeometry(0.22, 0.25, 0.54, 10),
      new THREE.MeshLambertMaterial({ color: '#f2e8cf' })
    );
    phoenixTorso.position.y = 1.21;
    phoenixGroup.add(phoenixTorso);

    // Stylized featureless head
    const phoenixHead = new THREE.Mesh(
      new THREE.SphereGeometry(0.19, 14, 12),
      new THREE.MeshLambertMaterial({ color: '#e6c8a8' })
    );
    phoenixHead.position.y = 1.69;
    phoenixGroup.add(phoenixHead);

    const phoenixCrest = buildPhoenixEmblemMesh();
    phoenixCrest.position.set(0, 2.15, 0);
    phoenixGroup.add(phoenixCrest);

    const phoenixLabel = makeNameplateSprite('Phoenix', '#f5c542', 1.6, 0.4);
    phoenixLabel.position.set(0, 2.58, 0);
    phoenixGroup.add(phoenixLabel);

    const phoenixHitbox = new THREE.Mesh(
      new THREE.CylinderGeometry(0.75, 0.75, 2.4, 8),
      new THREE.MeshBasicMaterial({ visible: false })
    );
    phoenixHitbox.position.y = 1.2;
    phoenixHitbox.userData.groveTarget = { kind: 'phoenix' } satisfies SceneTarget;
    phoenixGroup.add(phoenixHitbox);
    interactiveObjects.push(phoenixHitbox);
    scene.add(phoenixGroup);

    // 2. The Bench & The Guitar
    const benchGroup = new THREE.Group();
    benchGroup.position.set(...BENCH_POSITION);
    benchGroup.rotation.y = BENCH_YAW;

    const woodMat = new THREE.MeshLambertMaterial({ color: '#8a5d3b' });
    const darkWoodMat = new THREE.MeshLambertMaterial({ color: '#5c3b23' });

    const benchSeat = new THREE.Mesh(
      new THREE.BoxGeometry(2.9, 0.12, 0.64),
      woodMat
    );
    benchSeat.position.y = 0.48;
    benchGroup.add(benchSeat);

    const benchBack = new THREE.Mesh(
      new THREE.BoxGeometry(2.9, 0.44, 0.1),
      woodMat
    );
    benchBack.position.set(0, 0.78, -0.27);
    benchBack.rotation.x = -0.14;
    benchGroup.add(benchBack);

    [-1.2, 1.2].forEach((lx) => {
      const legFront = new THREE.Mesh(
        new THREE.BoxGeometry(0.12, 0.48, 0.56),
        darkWoodMat
      );
      legFront.position.set(lx, 0.24, 0);
      benchGroup.add(legFront);

      const postBack = new THREE.Mesh(
        new THREE.BoxGeometry(0.1, 0.55, 0.1),
        darkWoodMat
      );
      postBack.position.set(lx, 0.72, -0.28);
      benchGroup.add(postBack);
    });
    scene.add(benchGroup);

    // Acoustic Guitar resting beside the bench
    const guitarGroup = new THREE.Group();
    guitarGroup.position.set(...GUITAR_POSITION);
    guitarGroup.rotation.y = GUITAR_YAW;
    guitarGroup.add(makeContactShadow(0.42));

    const guitarTilt = new THREE.Group();
    guitarTilt.rotation.x = -0.22;

    const spruceMat = new THREE.MeshLambertMaterial({ color: '#c48341' });
    const neckMat = new THREE.MeshLambertMaterial({ color: '#4d2e1b' });

    const lowerBout = new THREE.Mesh(
      new THREE.CylinderGeometry(0.24, 0.24, 0.11, 14),
      spruceMat
    );
    lowerBout.rotation.x = Math.PI / 2;
    lowerBout.position.set(0, 0.34, 0);
    guitarTilt.add(lowerBout);

    const upperBout = new THREE.Mesh(
      new THREE.CylinderGeometry(0.18, 0.18, 0.11, 14),
      spruceMat
    );
    upperBout.rotation.x = Math.PI / 2;
    upperBout.position.set(0, 0.62, 0);
    guitarTilt.add(upperBout);

    const soundHole = new THREE.Mesh(
      new THREE.CircleGeometry(0.075, 14),
      new THREE.MeshBasicMaterial({ color: '#24160e' })
    );
    soundHole.position.set(0, 0.52, 0.058);
    guitarTilt.add(soundHole);

    const guitarNeck = new THREE.Mesh(
      new THREE.BoxGeometry(0.07, 0.58, 0.045),
      neckMat
    );
    guitarNeck.position.set(0, 1.0, 0);
    guitarTilt.add(guitarNeck);

    const headstock = new THREE.Mesh(
      new THREE.BoxGeometry(0.11, 0.16, 0.04),
      neckMat
    );
    headstock.position.set(0, 1.33, -0.01);
    headstock.rotation.x = -0.15;
    guitarTilt.add(headstock);

    guitarGroup.add(guitarTilt);

    const guitarLabel = makeNameplateSprite('Guitar', '#f0b949', 1.25, 0.32);
    guitarLabel.position.set(0, 1.72, 0);
    guitarGroup.add(guitarLabel);

    const guitarHitbox = new THREE.Mesh(
      new THREE.BoxGeometry(0.75, 1.65, 0.7),
      new THREE.MeshBasicMaterial({ visible: false })
    );
    guitarHitbox.position.y = 0.82;
    guitarHitbox.userData.groveTarget = { kind: 'guitar' } satisfies SceneTarget;
    guitarGroup.add(guitarHitbox);
    interactiveObjects.push(guitarHitbox);
    scene.add(guitarGroup);

    // 3. The 10 Band Members — seated, simple stylized figures, no doubles, no invented faces
    const bandAnimatedNodes: Array<{
      group: THREE.Group;
      baseY: number;
      phase: number;
    }> = [];
    const logGeo = new THREE.CylinderGeometry(0.36, 0.4, 0.42, 9);
    const logMat = new THREE.MeshLambertMaterial({ color: '#6b4d33' });
    const pantsMat = new THREE.MeshLambertMaterial({ color: '#3b4340' });
    const headMat = new THREE.MeshLambertMaterial({ color: '#dec3a5' });

    BAND_MEMBERS.forEach((member, idx) => {
      const group = new THREE.Group();
      group.position.set(...member.position);
      group.rotation.y = member.yaw;

      if (member.seatType === 'log') {
        const logSeat = new THREE.Mesh(logGeo, logMat);
        logSeat.position.y = 0.21;
        group.add(logSeat);
        group.add(makeContactShadow(0.52));
      }

      // Seated thighs & lower legs
      const thighs = new THREE.Mesh(
        new THREE.BoxGeometry(0.34, 0.16, 0.38),
        pantsMat
      );
      thighs.position.set(0, 0.52, 0.12);
      group.add(thighs);

      const calves = new THREE.Mesh(
        new THREE.BoxGeometry(0.32, 0.44, 0.16),
        pantsMat
      );
      calves.position.set(0, 0.24, 0.28);
      group.add(calves);

      // Torso
      const torso = new THREE.Mesh(
        new THREE.CylinderGeometry(0.18, 0.21, 0.52, 8),
        new THREE.MeshLambertMaterial({ color: member.shirtColor })
      );
      torso.position.set(0, 0.82, -0.02);
      group.add(torso);

      // Smooth featureless head (no invented face)
      const head = new THREE.Mesh(
        new THREE.SphereGeometry(0.165, 12, 10),
        headMat
      );
      head.position.set(0, 1.24, -0.01);
      group.add(head);

      const nameplate = makeNameplateSprite(member.name, '#d7dfd2', 1.32, 0.34);
      nameplate.position.set(0, 1.72, 0);
      group.add(nameplate);

      const hitbox = new THREE.Mesh(
        new THREE.CylinderGeometry(0.6, 0.6, 1.75, 8),
        new THREE.MeshBasicMaterial({ visible: false })
      );
      hitbox.position.y = 0.88;
      hitbox.userData.groveTarget = {
        kind: 'band',
        id: member.id,
      } satisfies SceneTarget;
      group.add(hitbox);
      interactiveObjects.push(hitbox);

      bandAnimatedNodes.push({ group, baseY: 0, phase: idx * 0.65 });
      scene.add(group);
    });

    // 4. The Five Portals around the northern woodland rim
    const portalVeils: Array<{ mesh: THREE.Mesh; baseOpacity: number }> = [];
    const pillarMat = new THREE.MeshLambertMaterial({ color: '#6b706a' });
    const lintelMat = new THREE.MeshLambertMaterial({ color: '#5b4432' });

    PORTALS.forEach((portal) => {
      const group = new THREE.Group();
      group.position.set(...portal.position);
      group.rotation.y = portal.yaw;

      const leftPillar = new THREE.Mesh(
        new THREE.BoxGeometry(0.55, 3.25, 0.55),
        pillarMat
      );
      leftPillar.position.set(-1.35, 1.62, 0);
      group.add(leftPillar);

      const rightPillar = new THREE.Mesh(
        new THREE.BoxGeometry(0.55, 3.25, 0.55),
        pillarMat
      );
      rightPillar.position.set(1.35, 1.62, 0);
      group.add(rightPillar);

      const lintel = new THREE.Mesh(
        new THREE.BoxGeometry(3.45, 0.48, 0.66),
        lintelMat
      );
      lintel.position.set(0, 3.35, 0);
      group.add(lintel);

      const threshold = new THREE.Mesh(
        new THREE.BoxGeometry(3.3, 0.14, 0.9),
        new THREE.MeshLambertMaterial({
          color: portal.status === 'LIVE' ? '#367554' : '#5e645e',
        })
      );
      threshold.position.set(0, 0.07, 0);
      group.add(threshold);

      const isLive = portal.status === 'LIVE';
      const veilMat = new THREE.MeshBasicMaterial({
        color: portal.glowColor,
        transparent: true,
        opacity: isLive ? 0.44 : portal.status === 'REFERENCE ONLY' ? 0.22 : 0.14,
        side: THREE.DoubleSide,
      });
      const veil = new THREE.Mesh(new THREE.PlaneGeometry(2.15, 2.95), veilMat);
      veil.position.set(0, 1.62, 0);
      group.add(veil);
      portalVeils.push({ mesh: veil, baseOpacity: veilMat.opacity });

      // Crisp overhead portal sign board
      const signTex = createPortalSignTexture(portal);
      const signBoard = new THREE.Mesh(
        new THREE.PlaneGeometry(3.2, 1.2),
        new THREE.MeshBasicMaterial({ map: signTex })
      );
      signBoard.position.set(0, 4.22, 0.15);
      group.add(signBoard);

      const signBack = new THREE.Mesh(
        new THREE.BoxGeometry(3.26, 1.26, 0.12),
        lintelMat
      );
      signBack.position.set(0, 4.22, 0.08);
      group.add(signBack);

      // Generous invisible tap target covering the whole portal
      const hitbox = new THREE.Mesh(
        new THREE.BoxGeometry(3.5, 4.8, 1.0),
        new THREE.MeshBasicMaterial({ visible: false })
      );
      hitbox.position.set(0, 2.4, 0);
      hitbox.userData.groveTarget = {
        kind: 'portal',
        id: portal.id,
      } satisfies SceneTarget;
      group.add(hitbox);
      interactiveObjects.push(hitbox);

      scene.add(group);
    });

    // 5. The Honest Mission Wall ("What We Need to Accomplish")
    const wallGroup = new THREE.Group();
    wallGroup.position.set(...MISSION_WALL_POSITION);
    wallGroup.rotation.y = MISSION_WALL_YAW;

    const wallPostLeft = new THREE.Mesh(
      new THREE.BoxGeometry(0.24, 3.6, 0.24),
      lintelMat
    );
    wallPostLeft.position.set(-2.3, 1.8, 0);
    wallGroup.add(wallPostLeft);

    const wallPostRight = new THREE.Mesh(
      new THREE.BoxGeometry(0.24, 3.6, 0.24),
      lintelMat
    );
    wallPostRight.position.set(2.3, 1.8, 0);
    wallGroup.add(wallPostRight);

    const wallBacking = new THREE.Mesh(
      new THREE.BoxGeometry(4.76, 3.16, 0.18),
      lintelMat
    );
    wallBacking.position.set(0, 2.1, 0);
    wallGroup.add(wallBacking);

    const wallTex = createMissionWallTexture();
    const wallFront = new THREE.Mesh(
      new THREE.PlaneGeometry(4.6, 3.04),
      new THREE.MeshBasicMaterial({ map: wallTex })
    );
    wallFront.position.set(0, 2.1, 0.1);
    wallGroup.add(wallFront);

    const wallCrest = buildPhoenixEmblemMesh();
    wallCrest.position.set(0, 3.92, 0.05);
    wallCrest.scale.setScalar(1.25);
    wallGroup.add(wallCrest);

    const wallLabel = makeNameplateSprite(
      'Honest Mission Wall',
      '#f5c542',
      2.4,
      0.52
    );
    wallLabel.position.set(0, 4.55, 0);
    wallGroup.add(wallLabel);

    const wallHitbox = new THREE.Mesh(
      new THREE.BoxGeometry(4.9, 4.2, 0.8),
      new THREE.MeshBasicMaterial({ visible: false })
    );
    wallHitbox.position.set(0, 2.1, 0.1);
    wallHitbox.userData.groveTarget = {
      kind: 'mission-wall',
    } satisfies SceneTarget;
    wallGroup.add(wallHitbox);
    interactiveObjects.push(wallHitbox);

    scene.add(wallGroup);

    // Soft slow floating woodland light motes (minimal count, calm motion)
    const moteCount = 14;
    const motePositions = new Float32Array(moteCount * 3);
    for (let i = 0; i < moteCount; i++) {
      const ang = (i / moteCount) * Math.PI * 2;
      const rad = 2.0 + (i % 4) * 2.1;
      motePositions[i * 3] = Math.cos(ang) * rad;
      motePositions[i * 3 + 1] = 0.8 + (i % 5) * 0.55;
      motePositions[i * 3 + 2] = Math.sin(ang) * rad;
    }
    const moteGeo = new THREE.BufferGeometry();
    moteGeo.setAttribute('position', new THREE.BufferAttribute(motePositions, 3));
    const motePoints = new THREE.Points(
      moteGeo,
      new THREE.PointsMaterial({
        color: '#ffe394',
        size: 0.14,
        transparent: true,
        opacity: 0.72,
      })
    );
    scene.add(motePoints);

    // Floating VR Readout plaque (shown inside immersive VR sessions)
    const vrReadoutTex = createVrReadoutTexture(
      vrReadout.heading,
      vrReadout.body
    );
    const vrReadoutMesh = new THREE.Mesh(
      new THREE.PlaneGeometry(2.6, 1.08),
      new THREE.MeshBasicMaterial({
        map: vrReadoutTex,
        transparent: true,
        side: THREE.DoubleSide,
      })
    );
    vrReadoutMesh.position.set(0, 2.15, 2.6);
    vrReadoutMesh.visible = false;
    vrReadoutMeshRef.current = vrReadoutMesh;
    scene.add(vrReadoutMesh);

    // WebXR controllers (lightweight stylized rays — zero external GLB requests)
    const tempMatrix = new THREE.Matrix4();
    const raycaster = new THREE.Raycaster();
    const vrRayGeo = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(0, 0, 0),
      new THREE.Vector3(0, 0, -14),
    ]);
    const vrRayMat = new THREE.LineBasicMaterial({ color: '#f5c542' });

    const handleControllerSelect = (controller: THREE.Object3D): void => {
      tempMatrix.identity().extractRotation(controller.matrixWorld);
      raycaster.ray.origin.setFromMatrixPosition(controller.matrixWorld);
      raycaster.ray.direction.set(0, 0, -1).applyMatrix4(tempMatrix);
      const hits = raycaster.intersectObjects(interactiveObjects, false);
      if (hits.length > 0) {
        const target = hits[0].object.userData.groveTarget as
          | SceneTarget
          | undefined;
        if (target && target.kind !== 'home') {
          onSelectRef.current(target);
        }
      }
    };

    const controller0 = renderer.xr.getController(0);
    controller0.add(new THREE.Line(vrRayGeo, vrRayMat));
    const onSelect0 = () => handleControllerSelect(controller0);
    controller0.addEventListener('select', onSelect0);
    vrRig.add(controller0);

    const controller1 = renderer.xr.getController(1);
    controller1.add(new THREE.Line(vrRayGeo, vrRayMat));
    const onSelect1 = () => handleControllerSelect(controller1);
    controller1.addEventListener('select', onSelect1);
    vrRig.add(controller1);

    // Calm camera ease transition for flat mode
    let focusAnim: {
      active: boolean;
      progress: number;
      startPos: THREE.Vector3;
      endPos: THREE.Vector3;
      startLook: THREE.Vector3;
      endLook: THREE.Vector3;
    } | null = null;

    const triggerFocus = (target: SceneTarget): void => {
      if (renderer.xr.isPresenting) return;
      const curAspect =
        (host.clientWidth || 1) / Math.max(1, host.clientHeight || 1);
      const pose = getCameraPoseForTarget(target, curAspect);
      focusAnim = {
        active: true,
        progress: 0,
        startPos: camera.position.clone(),
        endPos: pose.camPos,
        startLook: controls.target.clone(),
        endLook: pose.lookAt,
      };
    };
    focusTriggerRef.current = triggerFocus;

    const cancelFocusAnim = (): void => {
      focusAnim = null;
    };
    controls.addEventListener('start', cancelFocusAnim);

    // Tap / Click handling (distinguish clean tap from orbit drag)
    let pointerDownX = 0;
    let pointerDownY = 0;
    const pointerNdc = new THREE.Vector2();

    const onPointerDown = (e: PointerEvent): void => {
      pointerDownX = e.clientX;
      pointerDownY = e.clientY;
    };

    const onPointerMove = (e: PointerEvent): void => {
      if (renderer.xr.isPresenting) return;
      const rect = renderer.domElement.getBoundingClientRect();
      pointerNdc.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointerNdc.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointerNdc, camera);
      const hits = raycaster.intersectObjects(interactiveObjects, false);
      renderer.domElement.style.cursor = hits.length > 0 ? 'pointer' : 'grab';
    };

    const onPointerUp = (e: PointerEvent): void => {
      const moveDist = Math.hypot(
        e.clientX - pointerDownX,
        e.clientY - pointerDownY
      );
      if (moveDist > 8) return;
      const rect = renderer.domElement.getBoundingClientRect();
      pointerNdc.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      pointerNdc.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointerNdc, camera);
      const hits = raycaster.intersectObjects(interactiveObjects, false);
      if (hits.length > 0) {
        const target = hits[0].object.userData.groveTarget as
          | SceneTarget
          | undefined;
        if (target && target.kind !== 'home') {
          triggerFocus(target);
          onSelectRef.current(target);
        }
      }
    };

    renderer.domElement.addEventListener('pointerdown', onPointerDown);
    renderer.domElement.addEventListener('pointermove', onPointerMove);
    renderer.domElement.addEventListener('pointerup', onPointerUp);

    // WebXR availability check & session handler
    const navXr = (navigator as Navigator & { xr?: XRSystemLike }).xr;
    let activeSession: XRSessionLike | null = null;
    let disposed = false;

    if (navXr) {
      navXr
        .isSessionSupported('immersive-vr')
        .then((supported) => {
          if (!disposed) onXrSupportChange(Boolean(supported));
        })
        .catch(() => {
          if (!disposed) onXrSupportChange(false);
        });
    } else {
      onXrSupportChange(false);
    }

    const onSessionStart = (): void => {
      onVrPresentingChange(true);
      vrReadoutMesh.visible = true;
      controls.enabled = false;
      vrRig.position.set(0, 0, 5.8);
      camera.position.set(0, 0, 0);
    };

    const onSessionEnd = (): void => {
      activeSession = null;
      onVrPresentingChange(false);
      vrReadoutMesh.visible = false;
      vrRig.position.set(0, 0, 0);
      controls.enabled = true;
      const curAspect =
        (host.clientWidth || 1) / Math.max(1, host.clientHeight || 1);
      const pose = getCameraPoseForTarget({ kind: 'home' }, curAspect);
      camera.position.copy(pose.camPos);
      controls.target.copy(pose.lookAt);
      controls.update();
    };

    renderer.xr.addEventListener('sessionstart', onSessionStart);
    renderer.xr.addEventListener('sessionend', onSessionEnd);

    onRegisterEnterVr(async () => {
      if (activeSession) {
        await activeSession.end();
        return;
      }
      if (!navXr) return;
      const session = await navXr.requestSession('immersive-vr', {
        optionalFeatures: ['local-floor', 'bounded-floor'],
      });
      activeSession = session;
      await renderer.xr.setSession(
        session as unknown as Parameters<typeof renderer.xr.setSession>[0]
      );
    });

    // Resize listener
    const onResize = (): void => {
      const w = host.clientWidth || window.innerWidth;
      const h = host.clientHeight || window.innerHeight;
      camera.aspect = w / Math.max(1, h);
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    };
    window.addEventListener('resize', onResize);

    // Gentle animation loop (target 60-72 FPS)
    let prevTime = performance.now();
    renderer.setAnimationLoop((now) => {
      const dt = Math.min(0.05, (now - prevTime) / 1000);
      prevTime = now;
      const sec = now * 0.001;

      // Calm breathing crest above Phoenix
      phoenixCrest.position.y = 2.15 + Math.sin(sec * 1.4) * 0.05;
      phoenixCrest.rotation.y = Math.sin(sec * 0.5) * 0.25;

      // Subtle slow sway on seated band members
      for (const node of bandAnimatedNodes) {
        node.group.position.y =
          node.baseY + Math.sin(sec * 1.2 + node.phase) * 0.012;
      }

      // Soft portal shimmer
      for (let i = 0; i < portalVeils.length; i++) {
        const mat = portalVeils[i].mesh.material as THREE.MeshBasicMaterial;
        mat.opacity =
          portalVeils[i].baseOpacity + Math.sin(sec * 1.3 + i) * 0.04;
      }

      // Gentle woodland motes
      const moteAttr = moteGeo.getAttribute('position') as THREE.BufferAttribute;
      for (let i = 0; i < moteCount; i++) {
        let my = moteAttr.getY(i) + dt * 0.16;
        if (my > 3.6) my = 0.6;
        moteAttr.setY(i, my);
      }
      moteAttr.needsUpdate = true;

      if (!renderer.xr.isPresenting) {
        if (focusAnim && focusAnim.active) {
          focusAnim.progress = Math.min(1, focusAnim.progress + dt / 0.85);
          const t = 1 - Math.pow(1 - focusAnim.progress, 3);
          camera.position.lerpVectors(focusAnim.startPos, focusAnim.endPos, t);
          controls.target.lerpVectors(
            focusAnim.startLook,
            focusAnim.endLook,
            t
          );
          if (focusAnim.progress >= 1) {
            focusAnim.active = false;
          }
        }
        controls.update();
      }

      renderer.render(scene, camera);
    });

    return () => {
      disposed = true;
      focusTriggerRef.current = null;
      vrReadoutMeshRef.current = null;
      renderer.setAnimationLoop(null);
      window.removeEventListener('resize', onResize);
      controls.removeEventListener('start', cancelFocusAnim);
      controls.dispose();

      renderer.domElement.removeEventListener('pointerdown', onPointerDown);
      renderer.domElement.removeEventListener('pointermove', onPointerMove);
      renderer.domElement.removeEventListener('pointerup', onPointerUp);

      controller0.removeEventListener('select', onSelect0);
      controller1.removeEventListener('select', onSelect1);
      renderer.xr.removeEventListener('sessionstart', onSessionStart);
      renderer.xr.removeEventListener('sessionend', onSessionEnd);

      scene.traverse((obj) => {
        if (
          obj instanceof THREE.Mesh ||
          obj instanceof THREE.Points ||
          obj instanceof THREE.Line
        ) {
          obj.geometry?.dispose();
          const mat = obj.material;
          if (Array.isArray(mat)) {
            mat.forEach((m) => m.dispose());
          } else if (mat) {
            const withMap = mat as THREE.Material & { map?: THREE.Texture | null };
            withMap.map?.dispose();
            mat.dispose();
          }
        } else if (obj instanceof THREE.Sprite) {
          obj.material.map?.dispose();
          obj.material.dispose();
        }
      });

      if (renderer.domElement.parentNode === host) {
        host.removeChild(renderer.domElement);
      }
      renderer.dispose();
    };
  }, [onRegisterEnterVr, onVrPresentingChange, onXrSupportChange]);

  return <div ref={hostRef} className="grove-canvas-host" />;
};