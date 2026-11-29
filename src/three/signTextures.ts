// src/three/signTextures.ts
import * as THREE from 'three';
import type { PortalInfo } from '../data/groveData';
import { OPEN_GAPS, SYSTEM_STATUS, VERIFIED_FACTS } from '../data/groveData';

function drawRoundedRect(
  ctx: CanvasRenderingContext2D,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number
): void {
  const radius = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + radius, y);
  ctx.lineTo(x + w - radius, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + radius);
  ctx.lineTo(x + w, y + h - radius);
  ctx.quadraticCurveTo(x + w, y + h, x + w - radius, y + h);
  ctx.lineTo(x + radius, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - radius);
  ctx.lineTo(x, y + radius);
  ctx.quadraticCurveTo(x, y, x + radius, y);
  ctx.closePath();
}

function wrapLines(
  ctx: CanvasRenderingContext2D,
  text: string,
  maxWidth: number
): string[] {
  const words = text.split(' ');
  const lines: string[] = [];
  let current = '';

  for (const word of words) {
    const candidate = current ? `${current} ${word}` : word;
    if (ctx.measureText(candidate).width <= maxWidth) {
      current = candidate;
    } else {
      if (current) lines.push(current);
      current = word;
    }
  }
  if (current) lines.push(current);
  return lines;
}

export function createNameplateTexture(
  label: string,
  accentHex = '#f5c542'
): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 128;
  const ctx = canvas.getContext('2d');
  if (ctx) {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    drawRoundedRect(ctx, 16, 18, 480, 92, 46);
    ctx.fillStyle = 'rgba(18, 24, 20, 0.92)';
    ctx.fill();
    ctx.lineWidth = 5;
    ctx.strokeStyle = accentHex;
    ctx.stroke();

    ctx.fillStyle = '#f6f4eb';
    ctx.font = 'bold 44px system-ui, -apple-system, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(label, 256, 66);
  }
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function createPortalSignTexture(
  portal: PortalInfo
): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 640;
  canvas.height = 240;
  const ctx = canvas.getContext('2d');

  if (ctx) {
    ctx.fillStyle = '#19211b';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    const borderColor =
      portal.status === 'LIVE'
        ? '#4cd48d'
        : portal.status === 'REFERENCE ONLY'
          ? '#f0b949'
          : '#8fa3b3';

    drawRoundedRect(ctx, 10, 10, 620, 220, 22);
    ctx.fillStyle = '#151c17';
    ctx.fill();
    ctx.lineWidth = 7;
    ctx.strokeStyle = borderColor;
    ctx.stroke();

    // Portal name
    ctx.fillStyle = '#f8f5ea';
    ctx.font = 'bold 46px system-ui, -apple-system, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(portal.name, 320, 82);

    // Honest Status badge
    const badgeBg =
      portal.status === 'LIVE'
        ? '#174b32'
        : portal.status === 'REFERENCE ONLY'
          ? '#4c3b14'
          : '#2c353d';
    const badgeText =
      portal.status === 'LIVE'
        ? '#b7ffda'
        : portal.status === 'REFERENCE ONLY'
          ? '#ffe4a3'
          : '#dce6ee';

    drawRoundedRect(ctx, 130, 136, 380, 64, 32);
    ctx.fillStyle = badgeBg;
    ctx.fill();
    ctx.lineWidth = 4;
    ctx.strokeStyle = borderColor;
    ctx.stroke();

    ctx.fillStyle = badgeText;
    ctx.font = 'bold 34px system-ui, -apple-system, sans-serif';
    ctx.fillText(portal.status, 320, 170);
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function createMissionWallTexture(): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 1024;
  canvas.height = 680;
  const ctx = canvas.getContext('2d');

  if (ctx) {
    // Background slate
    ctx.fillStyle = '#141b16';
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    drawRoundedRect(ctx, 16, 16, 992, 648, 22);
    ctx.fillStyle = '#17201a';
    ctx.fill();
    ctx.lineWidth = 6;
    ctx.strokeStyle = '#f5c542';
    ctx.stroke();

    // Header band
    ctx.fillStyle = '#252113';
    ctx.fillRect(24, 24, 976, 100);

    ctx.fillStyle = '#ffe18c';
    ctx.font = 'bold 38px system-ui, -apple-system, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('WHAT WE NEED TO ACCOMPLISH', 512, 68);

    ctx.fillStyle = '#d3dacd';
    ctx.font = '600 22px system-ui, -apple-system, sans-serif';
    ctx.fillText(
      'Honest Mission Wall — Verified Facts & Open Gaps Only',
      512,
      104
    );

    // Status Banner inside wall
    drawRoundedRect(ctx, 40, 140, 456, 76, 12);
    ctx.fillStyle = '#541d1d';
    ctx.fill();
    ctx.lineWidth = 3;
    ctx.strokeStyle = '#f26c6c';
    ctx.stroke();

    ctx.textAlign = 'left';
    ctx.fillStyle = '#ffd6d6';
    ctx.font = 'bold 21px system-ui, -apple-system, sans-serif';
    ctx.fillText(`NETWORK: ${SYSTEM_STATUS.networkState}`, 58, 170);
    ctx.font = '600 18px system-ui, -apple-system, sans-serif';
    ctx.fillText('All 9 ports down · Proof not finished', 58, 198);

    drawRoundedRect(ctx, 528, 140, 456, 76, 12);
    ctx.fillStyle = '#3d3013';
    ctx.fill();
    ctx.strokeStyle = '#f0b949';
    ctx.stroke();

    ctx.fillStyle = '#ffe4a3';
    ctx.font = 'bold 20px system-ui, -apple-system, sans-serif';
    ctx.fillText('CORE ENERGY SYSTEMS', 546, 170);
    ctx.font = '600 18px system-ui, -apple-system, sans-serif';
    ctx.fillText("Placeholder — NEEDING RAY'S WORD", 546, 198);

    // Left column: Verified Facts
    ctx.fillStyle = '#8be4b1';
    ctx.font = 'bold 24px system-ui, -apple-system, sans-serif';
    ctx.fillText('VERIFIED FACTS', 44, 256);

    let yLeft = 290;
    ctx.font = '600 17px system-ui, -apple-system, sans-serif';
    for (const item of VERIFIED_FACTS) {
      ctx.fillStyle = '#f5f3ea';
      const lines = wrapLines(ctx, `• ${item.label}: ${item.detail}`, 445);
      for (const line of lines.slice(0, 3)) {
        ctx.fillText(line, 44, yLeft);
        yLeft += 22;
      }
      yLeft += 10;
    }

    // Center divider
    ctx.strokeStyle = 'rgba(245, 197, 66, 0.35)';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(512, 232);
    ctx.lineTo(512, 640);
    ctx.stroke();

    // Right column: Open Gaps
    ctx.fillStyle = '#ffd180';
    ctx.font = 'bold 24px system-ui, -apple-system, sans-serif';
    ctx.fillText('OPEN GAPS', 536, 256);

    let yRight = 290;
    ctx.font = '600 17px system-ui, -apple-system, sans-serif';
    for (const item of OPEN_GAPS) {
      ctx.fillStyle = '#e7ebe3';
      const lines = wrapLines(ctx, `• ${item.label}: ${item.detail}`, 445);
      for (const line of lines.slice(0, 3)) {
        ctx.fillText(line, 536, yRight);
        yRight += 22;
      }
      yRight += 10;
    }
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

export function createVrReadoutTexture(
  heading: string,
  body: string
): THREE.CanvasTexture {
  const canvas = document.createElement('canvas');
  canvas.width = 768;
  canvas.height = 320;
  const ctx = canvas.getContext('2d');

  if (ctx) {
    drawRoundedRect(ctx, 12, 12, 744, 296, 26);
    ctx.fillStyle = 'rgba(18, 24, 20, 0.94)';
    ctx.fill();
    ctx.lineWidth = 6;
    ctx.strokeStyle = '#f5c542';
    ctx.stroke();

    ctx.fillStyle = '#ffe18c';
    ctx.font = 'bold 34px system-ui, -apple-system, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(heading.slice(0, 42), 384, 66);

    ctx.fillStyle = '#f5f3ea';
    ctx.font = '600 26px system-ui, -apple-system, sans-serif';
    const lines = wrapLines(ctx, body, 680);
    let y = 128;
    for (const line of lines.slice(0, 5)) {
      ctx.fillText(line, 384, y);
      y += 38;
    }
  }

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}