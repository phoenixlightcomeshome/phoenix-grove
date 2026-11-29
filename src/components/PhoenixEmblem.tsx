// src/components/PhoenixEmblem.tsx
import React from 'react';

interface PhoenixEmblemProps {
  size?: number;
}

export const PhoenixEmblem: React.FC<PhoenixEmblemProps> = ({ size = 34 }) => {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 64 64"
      fill="none"
      aria-label="Gold Phoenix Emblem"
      role="img"
    >
      <circle
        cx="32"
        cy="32"
        r="29"
        fill="#1a211c"
        stroke="#f5c542"
        strokeWidth="2.5"
      />
      {/* Stylized gold phoenix wings, crest, and tail */}
      <path
        d="M32 10 L36 21 L54 17 L43 29 L52 38 L37 36 L32 54 L27 36 L12 38 L21 29 L10 17 L28 21 Z"
        fill="#f5c542"
        stroke="#ffe89c"
        strokeWidth="1.2"
        strokeLinejoin="round"
      />
      <circle cx="32" cy="27" r="3.4" fill="#1a211c" />
    </svg>
  );
};