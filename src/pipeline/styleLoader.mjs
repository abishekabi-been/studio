import { readFile } from 'node:fs/promises';
import path from 'node:path';

const DEFAULT_STYLE_SUFFIX =
  'stylized 3D medical and mechanical cutaway animation, Blender Cycles render, Octane studio softbox lighting, subtle rim light, crisp tactile PBR materials, high contrast dark background, vertical 9:16 composition, no text, no watermark';

const STYLE_DEFAULTS = {
  'zackdfilms-3d': {
    bg: '#0b0f17',
    accent: '#ff3b30',
    highlight: '#ffd60a',
    text: '#ffffff',
    vignette: 'rgba(5, 8, 14, 0.55)',
    noirGrid: false,
  },
  'crimson-noir': {
    bg: '#060608',
    accent: '#e11d48',
    highlight: '#ff2e4c',
    text: '#f8fafc',
    vignette: 'rgba(0, 0, 0, 0.72)',
    noirGrid: true,
  },
};

/**
 * Loads and parses a master style sheet from `styles/<style>.md`.
 */
export async function loadStyleSheet(styleName, rootDir = process.cwd()) {
  const safeName = String(styleName || 'zackdfilms-3d').replace(/[^a-zA-Z0-9_-]/g, '');
  const stylePath = path.join(rootDir, 'styles', `${safeName}.md`);
  const raw = await readFile(stylePath, 'utf8');

  // Extract locked 3D visual style suffix from the ```text ... ``` block under section 2
  const suffixMatch = raw.match(/##\s*2\.\s*Locked[^\n]*\n+```[^\n]*\n([\s\S]*?)```/i);
  const visualStyleSuffix = suffixMatch
    ? suffixMatch[1].replace(/\s+/g, ' ').trim()
    : DEFAULT_STYLE_SUFFIX;

  const paletteDefaults = STYLE_DEFAULTS[safeName] || STYLE_DEFAULTS['zackdfilms-3d'];
  const extractHex = (label, fallback) => {
    const re = new RegExp(`\\*\\*${label}:\\*\\*\\s*\`?(#[0-9a-fA-F]{6})\`?`, 'i');
    const m = raw.match(re);
    return m ? m[1] : fallback;
  };

  return {
    name: safeName,
    path: stylePath,
    markdown: raw,
    visualStyleSuffix,
    palette: {
      bg: extractHex('Background', paletteDefaults.bg),
      accent: extractHex('Accent Primary', paletteDefaults.accent),
      highlight: extractHex('Accent Secondary', paletteDefaults.highlight),
      text: extractHex('Text Primary', paletteDefaults.text),
      vignette: paletteDefaults.vignette,
      noirGrid: paletteDefaults.noirGrid,
    },
  };
}
