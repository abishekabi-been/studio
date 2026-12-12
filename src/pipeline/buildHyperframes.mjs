import { access, copyFile, mkdir, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';

function escapeHtml(str) {
  return String(str || '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function groupWordsForPopCaptions(words, maxWordsPerGroup = 3) {
  const groups = [];
  let current = [];

  for (const w of words) {
    current.push(w);
    const endsSentence = /[.!?,;:]$/.test(w.word);
    if (current.length >= maxWordsPerGroup || endsSentence) {
      groups.push({
        start: current[0].start,
        end: current[current.length - 1].end,
        words: current,
      });
      current = [];
    }
  }
  if (current.length > 0) {
    groups.push({
      start: current[0].start,
      end: current[current.length - 1].end,
      words: current,
    });
  }
  return groups;
}

function buildMotionCardHtml(scene, palette) {
  const accent = palette.accent || '#ff3b30';
  const highlight = palette.highlight || '#ffd60a';
  const numLabel = String(scene.index).padStart(2, '0');
  const title = escapeHtml(scene.highlightText || `PHASE ${numLabel}`);
  const summary = escapeHtml(scene.narration);

  return `
    <div class="motion-card" data-scene="${escapeHtml(scene.id)}">
      <div class="motion-grid"></div>
      <div class="motion-orb" style="--accent: ${accent};"></div>
      <svg class="motion-svg" viewBox="0 0 600 600" aria-hidden="true">
        <defs>
          <radialGradient id="glow-${numLabel}" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stop-color="${accent}" stop-opacity="0.55" />
            <stop offset="100%" stop-color="${accent}" stop-opacity="0" />
          </radialGradient>
        </defs>
        <circle cx="300" cy="300" r="240" fill="url(#glow-${numLabel})" />
        <circle cx="300" cy="300" r="195" fill="none" stroke="${accent}" stroke-width="3" stroke-dasharray="18 12" opacity="0.75" />
        <circle cx="300" cy="300" r="135" fill="none" stroke="${highlight}" stroke-width="2.5" stroke-dasharray="8 10" opacity="0.85" />
        <polygon points="300,115 460,390 140,390" fill="none" stroke="#ffffff" stroke-width="2.5" opacity="0.35" />
        <circle cx="300" cy="300" r="26" fill="${accent}" />
      </svg>
      <div class="motion-badge">STEP ${numLabel}</div>
      <div class="motion-headline">${title}</div>
      <div class="motion-sub">${summary}</div>
    </div>
  `;
}

function buildSceneLayerHtml(scene, palette) {
  const start = scene.start.toFixed(4);
  const dur = scene.duration.toFixed(4);
  const move = escapeHtml(scene.cameraMove);

  let inner = '';
  if (scene.resolvedMode === 'flux-3d' && scene.assetPath) {
    const fileName = path.basename(scene.assetPath);
    inner = `<img class="scene-media" src="./assets/${escapeHtml(fileName)}" alt="${escapeHtml(scene.id)}" />`;
  } else if (scene.resolvedMode === 'custom-clip' && scene.assetPath) {
    const fileName = path.basename(scene.assetPath);
    inner = `<video class="scene-media" src="./assets/${escapeHtml(fileName)}" muted playsinline preload="auto"></video>`;
  } else {
    inner = buildMotionCardHtml(scene, palette);
  }

  return `
    <div id="${escapeHtml(scene.id)}"
         class="clip scene-clip"
         data-start="${start}"
         data-duration="${dur}"
         data-track-index="0"
         data-camera-move="${move}">
      <div class="camera-rig">
        ${inner}
      </div>
    </div>
  `;
}

function buildCaptionGroupsHtml(groups) {
  return groups
    .map((g, gIdx) => {
      const start = g.start.toFixed(3);
      const dur = Math.max(0.12, g.end - g.start).toFixed(3);
      const wordSpans = g.words
        .map(
          (w, wIdx) =>
            `<span class="cap-word" id="cw-${gIdx}-${wIdx}" data-wstart="${w.start.toFixed(3)}" data-wend="${w.end.toFixed(3)}">${escapeHtml(
              w.word.toUpperCase()
            )}</span>`
        )
        .join(' ');
      return `
        <div id="cg-${gIdx}"
             class="clip caption-group"
             data-start="${start}"
             data-duration="${dur}"
             data-track-index="1">
          ${wordSpans}
        </div>
      `;
    })
    .join('\n');
}

function buildHtmlDocument({ storyboard, timedScenes, words, totalDuration, hasLocalGsap }) {
  const palette = storyboard.stylePalette || {
    bg: '#0b0f17',
    accent: '#ff3b30',
    highlight: '#ffd60a',
    text: '#ffffff',
    vignette: 'rgba(5, 8, 14, 0.55)',
    noirGrid: false,
  };

  const captionGroups = groupWordsForPopCaptions(words, 3);
  const sceneLayersHtml = timedScenes.map((s) => buildSceneLayerHtml(s, palette)).join('\n');
  const captionsHtml = buildCaptionGroupsHtml(captionGroups);

  const timelineConfig = {
    totalDuration,
    scenes: timedScenes.map((s) => ({
      id: s.id,
      start: s.start,
      duration: s.duration,
      cameraMove: s.cameraMove,
    })),
    captionGroups: captionGroups.map((g, gIdx) => ({
      id: `cg-${gIdx}`,
      start: g.start,
      end: g.end,
      words: g.words.map((w, wIdx) => ({
        id: `cw-${gIdx}-${wIdx}`,
        start: w.start,
        end: w.end,
      })),
    })),
  };

  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=1080, initial-scale=1.0" />
  <title>${escapeHtml(storyboard.title)}</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      width: 100%;
      height: 100%;
      overflow: hidden;
      background: ${palette.bg};
      font-family: "Arial Black", "Impact", "Montserrat", system-ui, -apple-system, sans-serif;
      color: ${palette.text};
    }

    #stage {
      position: relative;
      width: 100%;
      height: 100%;
      overflow: hidden;
      background: ${palette.bg};
      perspective: 1400px;
    }

    .scene-clip {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      overflow: hidden;
      opacity: 0;
      will-change: transform, opacity;
    }

    .camera-rig {
      position: absolute;
      inset: -4%;
      width: 108%;
      height: 108%;
      transform-origin: center center;
      transform-style: preserve-3d;
      will-change: transform;
    }

    .scene-media {
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
    }

    /* Motion graphic cutaway fallback / hyperframes-motion mode */
    .motion-card {
      position: relative;
      width: 100%;
      height: 100%;
      background: radial-gradient(circle at 50% 42%, #182235 0%, ${palette.bg} 72%);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      padding: 260px 180px 380px 100px;
      text-align: center;
    }

    .motion-grid {
      position: absolute;
      inset: 0;
      background-image:
        linear-gradient(rgba(255,255,255,0.045) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255,255,255,0.045) 1px, transparent 1px);
      background-size: 64px 64px;
    }

    .motion-svg {
      width: 560px;
      height: 560px;
      margin-bottom: 24px;
      z-index: 2;
    }

    .motion-badge {
      z-index: 2;
      padding: 10px 26px;
      border-radius: 999px;
      background: ${palette.accent};
      color: #ffffff;
      font-size: 26px;
      font-weight: 900;
      letter-spacing: 3px;
      margin-bottom: 22px;
      box-shadow: 0 10px 28px rgba(0, 0, 0, 0.55);
    }

    .motion-headline {
      z-index: 2;
      font-size: 64px;
      line-height: 1.08;
      font-weight: 900;
      text-transform: uppercase;
      color: ${palette.highlight};
      text-shadow: 0 8px 24px rgba(0, 0, 0, 0.85);
      margin-bottom: 18px;
    }

    .motion-sub {
      z-index: 2;
      font-family: system-ui, -apple-system, sans-serif;
      font-size: 32px;
      line-height: 1.35;
      font-weight: 700;
      color: rgba(255, 255, 255, 0.88);
      max-width: 740px;
    }

    /* Polish vignette & optional noir scanlines */
    .vignette-overlay {
      position: absolute;
      inset: 0;
      pointer-events: none;
      z-index: 20;
      background: radial-gradient(circle at 50% 45%, transparent 48%, ${palette.vignette} 100%);
    }

    ${
      palette.noirGrid
        ? `.noir-scanlines {
      position: absolute;
      inset: 0;
      pointer-events: none;
      z-index: 21;
      background: repeating-linear-gradient(
        to bottom,
        rgba(255, 255, 255, 0.02) 0px,
        rgba(255, 255, 255, 0.02) 1px,
        transparent 1px,
        transparent 4px
      );
    }`
        : ''
    }

    /* YouTube Shorts Safe-Zone Captions:
       Clear of top 220px, bottom 320px, right 160px, left 80px */
    .captions-safe-zone {
      position: absolute;
      top: 220px;
      bottom: 340px;
      left: 80px;
      right: 160px;
      z-index: 30;
      pointer-events: none;
      display: flex;
      align-items: flex-end;
      justify-content: center;
      padding-bottom: 110px;
    }

    .caption-group {
      position: absolute;
      left: 0;
      right: 0;
      bottom: 110px;
      text-align: center;
      opacity: 0;
      transform: scale(0.92);
      will-change: transform, opacity;
      line-height: 1.15;
    }

    .cap-word {
      display: inline-block;
      margin: 0 8px;
      font-size: 68px;
      font-weight: 900;
      letter-spacing: 1px;
      color: #ffffff;
      -webkit-text-stroke: 3.5px #000000;
      paint-order: stroke fill;
      text-shadow:
        0 6px 0 #000000,
        0 10px 24px rgba(0, 0, 0, 0.92);
      transform-origin: center center;
      transition: none;
    }

    .cap-word.active {
      color: ${palette.highlight};
      transform: scale(1.12);
    }

    .progress-bar-track {
      position: absolute;
      top: 226px;
      left: 80px;
      right: 160px;
      height: 6px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.16);
      overflow: hidden;
      z-index: 32;
      pointer-events: none;
    }

    #progress-fill {
      width: 100%;
      height: 100%;
      background: ${palette.accent};
      transform-origin: left center;
      transform: scaleX(0);
    }
  </style>
</head>
<body>
  <div id="stage"
       data-composition-id="short"
       data-start="0"
       data-duration="${totalDuration.toFixed(4)}"
       data-width="1080"
       data-height="1920"
       data-fps="30">
    ${sceneLayersHtml}

    <div class="vignette-overlay"></div>
    ${palette.noirGrid ? '<div class="noir-scanlines"></div>' : ''}

    <div class="progress-bar-track">
      <div id="progress-fill"></div>
    </div>

    <div class="captions-safe-zone">
      ${captionsHtml}
    </div>
  </div>

  ${hasLocalGsap ? '<script src="./assets/gsap.min.js"></script>' : ''}
  <script>
    (function () {
      const CONFIG = ${JSON.stringify(timelineConfig)};
      const HIGHLIGHT_COLOR = ${JSON.stringify(palette.highlight)};

      function buildGsapTimeline() {
        const tl = gsap.timeline({ paused: true });

        tl.to('#progress-fill', {
          scaleX: 1,
          duration: CONFIG.totalDuration,
          ease: 'none'
        }, 0);

        for (const s of CONFIG.scenes) {
          const sceneSel = '#' + s.id;
          const rigSel = sceneSel + ' .camera-rig';
          const d = Math.max(0.2, s.duration);

          tl.set(sceneSel, { opacity: 1 }, s.start);
          tl.set(sceneSel, { opacity: 0 }, s.start + d);

          if (s.cameraMove === 'zoom-in') {
            tl.fromTo(rigSel, { scale: 1.0, xPercent: 0, yPercent: 0, rotateY: -1.5 }, { scale: 1.14, rotateY: 1.5, duration: d, ease: 'none' }, s.start);
          } else if (s.cameraMove === 'zoom-out') {
            tl.fromTo(rigSel, { scale: 1.15, xPercent: 0, yPercent: 0, rotateY: 1.5 }, { scale: 1.02, rotateY: -1.5, duration: d, ease: 'none' }, s.start);
          } else if (s.cameraMove === 'pan-left') {
            tl.fromTo(rigSel, { scale: 1.11, xPercent: 3.5, yPercent: 0 }, { xPercent: -3.5, duration: d, ease: 'none' }, s.start);
          } else if (s.cameraMove === 'pan-right') {
            tl.fromTo(rigSel, { scale: 1.11, xPercent: -3.5, yPercent: 0 }, { xPercent: 3.5, duration: d, ease: 'none' }, s.start);
          } else if (s.cameraMove === 'impact-shake') {
            const shakeDur = Math.min(0.45, d * 0.35);
            tl.fromTo(rigSel, { scale: 1.18, x: -14, y: 10 }, { scale: 1.14, x: 12, y: -10, duration: shakeDur * 0.25, ease: 'power1.out' }, s.start);
            tl.to(rigSel, { x: -9, y: -8, duration: shakeDur * 0.25, ease: 'power1.out' }, s.start + shakeDur * 0.25);
            tl.to(rigSel, { x: 6, y: 6, duration: shakeDur * 0.25, ease: 'power1.out' }, s.start + shakeDur * 0.5);
            tl.to(rigSel, { scale: 1.05, x: 0, y: 0, duration: Math.max(0.2, d - shakeDur * 0.75), ease: 'power2.out' }, s.start + shakeDur * 0.75);
          }
        }

        for (const g of CONFIG.captionGroups) {
          const gSel = '#' + g.id;
          const dur = Math.max(0.12, g.end - g.start);
          tl.set(gSel, { opacity: 1 }, g.start);
          tl.fromTo(gSel, { scale: 0.86 }, { scale: 1.0, duration: Math.min(0.1, dur * 0.4), ease: 'back.out(2)' }, g.start);
          tl.set(gSel, { opacity: 0 }, g.start + dur);

          for (const w of g.words) {
            const wSel = '#' + w.id;
            tl.set(wSel, { color: HIGHLIGHT_COLOR, scale: 1.12 }, w.start);
            tl.set(wSel, { color: '#ffffff', scale: 1.0 }, w.end);
          }
        }

        return tl;
      }

      function buildFallbackTimeline() {
        const progressEl = document.getElementById('progress-fill');
        function renderAt(t) {
          const clamped = Math.max(0, Math.min(CONFIG.totalDuration, t));
          if (progressEl) {
            progressEl.style.transform = 'scaleX(' + (clamped / Math.max(0.01, CONFIG.totalDuration)).toFixed(4) + ')';
          }
          for (const s of CONFIG.scenes) {
            const el = document.getElementById(s.id);
            if (!el) continue;
            const active = clamped >= s.start && clamped < s.start + s.duration;
            el.style.opacity = active ? '1' : '0';
            if (active) {
              const p = Math.max(0, Math.min(1, (clamped - s.start) / Math.max(0.01, s.duration)));
              const rig = el.querySelector('.camera-rig');
              if (rig) {
                if (s.cameraMove === 'zoom-in') {
                  rig.style.transform = 'scale(' + (1 + 0.14 * p).toFixed(4) + ')';
                } else if (s.cameraMove === 'zoom-out') {
                  rig.style.transform = 'scale(' + (1.15 - 0.13 * p).toFixed(4) + ')';
                } else if (s.cameraMove === 'pan-left') {
                  rig.style.transform = 'scale(1.11) translateX(' + (3.5 - 7 * p).toFixed(3) + '%)';
                } else if (s.cameraMove === 'pan-right') {
                  rig.style.transform = 'scale(1.11) translateX(' + (-3.5 + 7 * p).toFixed(3) + '%)';
                } else {
                  const jolt = p < 0.15 ? Math.sin(p * 120) * 10 * (1 - p / 0.15) : 0;
                  rig.style.transform = 'scale(' + (1.16 - 0.1 * p).toFixed(4) + ') translate(' + jolt.toFixed(1) + 'px, ' + (-jolt * 0.6).toFixed(1) + 'px)';
                }
              }
            }
          }
          for (const g of CONFIG.captionGroups) {
            const gEl = document.getElementById(g.id);
            if (!gEl) continue;
            const active = clamped >= g.start && clamped <= g.end;
            gEl.style.opacity = active ? '1' : '0';
            gEl.style.transform = active ? 'scale(1)' : 'scale(0.9)';
            for (const w of g.words) {
              const wEl = document.getElementById(w.id);
              if (!wEl) continue;
              if (clamped >= w.start && clamped <= w.end) {
                wEl.classList.add('active');
              } else {
                wEl.classList.remove('active');
              }
            }
          }
        }
        return {
          seek(t) { renderAt(t); return this; },
          time(t) { if (t !== undefined) renderAt(t); return this; },
          progress(p) { if (p !== undefined) renderAt(p * CONFIG.totalDuration); return 0; },
          pause() { return this; },
          duration() { return CONFIG.totalDuration; },
          totalDuration() { return CONFIG.totalDuration; }
        };
      }

      window.__timelines = window.__timelines || {};
      window.__timelines.short = typeof window.gsap !== 'undefined'
        ? buildGsapTimeline()
        : buildFallbackTimeline();
    })();
  </script>
</body>
</html>
`;
}

/**
 * Stage 4A: Builds the deterministic 1080x1920 HyperFrames composition in `tmp/composition/`.
 */
export async function buildHyperframes({ storyboard, captions, rootDir = process.cwd() }) {
  const compDir = path.join(rootDir, 'tmp', 'composition');
  const assetsDir = path.join(compDir, 'assets');
  const framesDir = path.join(rootDir, 'tmp', 'frames');

  await mkdir(assetsDir, { recursive: true });

  // Copy generated/custom visual assets into composition/assets so HTTP serving never misses them
  try {
    const frameFiles = await readdir(framesDir);
    for (const file of frameFiles) {
      if (file.startsWith('.')) continue;
      await copyFile(path.join(framesDir, file), path.join(assetsDir, file));
    }
  } catch {
    // No external frames needed in pure hyperframes-motion mode
  }

  // Bundle local GSAP into composition/assets/gsap.min.js so headless Chromium never hits external CDNs
  let hasLocalGsap = false;
  const gsapCandidates = [
    path.join(rootDir, 'node_modules', 'gsap', 'dist', 'gsap.min.js'),
    path.join(rootDir, 'node_modules', 'hyperframes', 'node_modules', 'gsap', 'dist', 'gsap.min.js'),
  ];
  for (const candidate of gsapCandidates) {
    try {
      await access(candidate);
      await copyFile(candidate, path.join(assetsDir, 'gsap.min.js'));
      hasLocalGsap = true;
      break;
    } catch {
      // Try next candidate
    }
  }

  const timingMap = new Map((captions.scenes || []).map((s) => [s.id, s]));
  const timedScenes = storyboard.scenes.map((scene, idx) => {
    const t = timingMap.get(scene.id);
    return {
      ...scene,
      start: t ? t.start : idx * 3.0,
      duration: t ? t.duration : 3.0,
    };
  });

  const totalDuration = Math.max(
    16,
    Number(captions.totalDuration) || timedScenes.reduce((acc, s) => Math.max(acc, s.start + s.duration), 0)
  );

  const html = buildHtmlDocument({
    storyboard,
    timedScenes,
    words: captions.words || [],
    totalDuration,
    hasLocalGsap,
  });

  const indexPath = path.join(compDir, 'index.html');
  await writeFile(indexPath, html, 'utf8');

  return {
    compDir,
    indexPath,
    totalDuration,
    timedScenes,
  };
}
