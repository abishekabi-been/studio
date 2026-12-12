#!/usr/bin/env node
/**
 * Gatekeeper: Multimodal Visual Critic (`gemini-3.5-flash-lite`)
 * Compares each rendered shot still against `styles/zackdfilms-master-rubric.md`
 * and any reference keyframes in `style-reference/ref-keyframes/`.
 * Emits `export/<episode>-critic.json` with per-shot scores and verdicts:
 *   PASS (>= 8.5), RETRY_TIER1, or ESCALATE_TIER2.
 */

import { execFile } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdir, readdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { promisify } from 'node:util';

const execFileAsync = promisify(execFile);

function resolveStyle(styleArg, episode) {
  if (styleArg && styleArg !== 'auto') return styleArg;
  if (/everest|mega/i.test(episode)) return 'mega-engineering-3d';
  if (/ring|town|blocky/i.test(episode)) return 'blocky-3d-story';
  return 'zackdfilms-3d';
}

function parseArgs(argv) {
  const opts = {
    episode: 'induction-magnet',
    style: 'auto',
    stillsDir: 'tmp/stills',
    out: '',
    threshold: 8.5,
    finalPass: false,
  };
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === '--episode' && argv[i + 1]) opts.episode = argv[++i];
    else if (a === '--style' && argv[i + 1]) opts.style = argv[++i];
    else if (a === '--stills-dir' && argv[i + 1]) opts.stillsDir = argv[++i];
    else if (a === '--out' && argv[i + 1]) opts.out = argv[++i];
    else if (a === '--threshold' && argv[i + 1]) opts.threshold = Number(argv[++i]) || 8.5;
    else if (a === '--final-pass') opts.finalPass = true;
  }
  opts.style = resolveStyle(opts.style, opts.episode);
  if (!opts.out) opts.out = path.join('export', `${opts.episode}-critic.json`);
  return opts;
}

function mimeFromExt(filePath) {
  const ext = path.extname(filePath).toLowerCase();
  if (ext === '.jpg' || ext === '.jpeg') return 'image/jpeg';
  return 'image/png';
}

function extractJsonObject(raw) {
  const cleaned = String(raw || '').trim();
  const fence = cleaned.match(/```(?:json)?\s*([\s\S]*?)```/i);
  const candidate = fence ? fence[1].trim() : cleaned;
  try {
    return JSON.parse(candidate);
  } catch {
    const s = candidate.indexOf('{');
    const e = candidate.lastIndexOf('}');
    if (s !== -1 && e > s) return JSON.parse(candidate.slice(s, e + 1));
    throw new Error('Critic response did not contain valid JSON.');
  }
}

async function loadReferenceKeyframes(rootDir, styleName) {
  const candidates = [
    path.join(rootDir, 'style-reference', 'ref-keyframes', styleName),
    path.join(rootDir, 'style-reference', 'ref-keyframes'),
  ];
  for (const refDir of candidates) {
    try {
      const files = (await readdir(refDir))
        .filter((f) => /\.(png|jpe?g)$/i.test(f))
        .sort()
        .slice(0, 6);
      if (files.length === 0) continue;
      const parts = [];
      for (const f of files) {
        const full = path.join(refDir, f);
        const buf = await readFile(full);
        parts.push({
          name: f,
          mimeType: mimeFromExt(full),
          data: buf.toString('base64'),
        });
      }
      return parts;
    } catch {
      // Try fallback folder
    }
  }
  return [];
}

async function ensureTier2Still(epDir, stillsDir, shotId) {
  const outStill = path.join(stillsDir, `${shotId}.png`);
  if (existsSync(outStill)) return outStill;
  const clipPath = path.join(epDir, 'clips', `${shotId}.mp4`);
  if (!existsSync(clipPath)) return null;
  await mkdir(stillsDir, { recursive: true });
  await execFileAsync('ffmpeg', [
    '-y', '-v', 'error',
    '-ss', '1.0',
    '-i', clipPath,
    '-frames:v', '1',
    outStill,
  ]);
  return existsSync(outStill) ? outStill : null;
}

async function gradeShotWithGemini({
  apiKey,
  model,
  styleName,
  styleSheetText,
  rubricText,
  refFrames,
  shotId,
  narration,
  stillPath,
  threshold,
  finalPass,
}) {
  const stillBuf = await readFile(stillPath);
  const parts = [
    {
      text: [
        `You are a strict 3D Animation Visual Critic grading a YouTube Shorts frame for style track "${styleName}".`,
        finalPass
          ? 'This is the FINAL ASSEMBLED pass (evaluate all 6 dimensions including Lower-Third Caption Legibility).'
          : 'This is a PRE-CAPTION raw 3D shot render (score captions=9.0 placeholder unless hero geometry blocks the lower-third caption band y=76-82%).',
        `Shot ID: ${shotId}`,
        narration ? `Spoken narration during this shot: "${narration}"` : '',
        `Passing score threshold: ${threshold}/10`,
        '',
        `=== STYLE BENCHMARK (${styleName}) ===`,
        styleSheetText,
        '',
        '=== MASTER RUBRIC ===',
        rubricText,
        '',
        refFrames.length > 0
          ? `Below are ${refFrames.length} reference keyframes followed by the candidate rendered shot still.`
          : 'Below is the candidate rendered shot still.',
        'Return ONLY strict JSON with this schema:',
        '{',
        '  "score": 8.4,',
        '  "scores_breakdown": { "lighting": 8.5, "pbr": 8.0, "detail": 8.0, "camera": 9.0, "hud": 8.5, "captions": 9.0 },',
        '  "defects": ["specific visual flaw 1", "..."],',
        '  "verdict": "PASS | RETRY_TIER1 | ESCALATE_TIER2",',
        '  "suggested_fix": "concrete Blender/Three.js shader/lighting/geometry fix or Google Flow escalation note"',
        '}',
      ].join('\n'),
    },
  ];

  for (const rf of refFrames) {
    parts.push({ inlineData: { mimeType: rf.mimeType, data: rf.data } });
  }
  parts.push({ inlineData: { mimeType: mimeFromExt(stillPath), data: stillBuf.toString('base64') } });

  const endpoint = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`;
  let lastErr = null;
  for (let attempt = 0; attempt < 2; attempt += 1) {
    try {
      const res = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'x-goog-api-key': apiKey,
        },
        body: JSON.stringify({
          contents: [{ role: 'user', parts }],
          generationConfig: {
            temperature: 0.2,
            responseMimeType: 'application/json',
          },
        }),
      });
      if (!res.ok) {
        const errTxt = await res.text();
        throw new Error(`Gemini HTTP ${res.status}: ${errTxt.slice(0, 240)}`);
      }
      const data = await res.json();
      const text = data?.candidates?.[0]?.content?.parts?.map((p) => p.text || '').join('\n');
      const parsed = extractJsonObject(text);
      const score = Number(parsed.score) || 0;
      const verdict =
        parsed.verdict && ['PASS', 'RETRY_TIER1', 'ESCALATE_TIER2'].includes(parsed.verdict)
          ? parsed.verdict
          : score >= threshold
            ? 'PASS'
            : score >= 6.0
              ? 'RETRY_TIER1'
              : 'ESCALATE_TIER2';

      return {
        shot_id: shotId,
        score: Number(score.toFixed(2)),
        scores_breakdown: parsed.scores_breakdown || {},
        defects: Array.isArray(parsed.defects) ? parsed.defects : [],
        verdict: score >= threshold ? 'PASS' : verdict === 'PASS' ? 'RETRY_TIER1' : verdict,
        suggested_fix: String(parsed.suggested_fix || ''),
      };
    } catch (err) {
      lastErr = err;
      await new Promise((r) => setTimeout(r, 2000));
    }
  }
  throw lastErr;
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const rootDir = process.cwd();
  const epDir = path.join(rootDir, 'episodes', opts.episode);
  const stillsDir = path.resolve(rootDir, opts.stillsDir);
  const outPath = path.resolve(rootDir, opts.out);

  await mkdir(path.dirname(outPath), { recursive: true });
  const rubricText = await readFile(path.join(rootDir, 'styles', 'zackdfilms-master-rubric.md'), 'utf8');
  let styleSheetText = '';
  try {
    styleSheetText = await readFile(path.join(rootDir, 'styles', `${opts.style}.md`), 'utf8');
  } catch {
    styleSheetText = '';
  }
  const refFrames = await loadReferenceKeyframes(rootDir, opts.style);

  let scriptSentences = [];
  try {
    scriptSentences = JSON.parse(await readFile(path.join(epDir, 'script.json'), 'utf8'));
  } catch {
    scriptSentences = [];
  }

  let timelineShots = [];
  try {
    const tl = JSON.parse(await readFile(path.join(epDir, 'audio', 'timeline.json'), 'utf8'));
    timelineShots = tl.shots || [];
  } catch {
    timelineShots = [];
  }

  const stillFiles = existsSync(stillsDir)
    ? (await readdir(stillsDir)).filter((f) => /^shot-\d+\.(png|jpe?g)$/i.test(f)).sort()
    : [];

  const totalShots = Math.max(timelineShots.length, scriptSentences.length, stillFiles.length);
  const shotIds = [];
  for (let i = 0; i < totalShots; i += 1) {
    shotIds.push(`shot-${String(i + 1).padStart(2, '0')}`);
  }

  const apiKey = (process.env.GEMINI_API_KEY || '').trim();
  const model = process.env.GEMINI_MODEL || 'gemini-3.5-flash-lite';

  const results = [];
  let criticError = null;

  if (!apiKey) {
    criticError = 'GEMINI_API_KEY not configured; visual critic skipped.';
    console.warn(`[VisualCritic] ${criticError}`);
  } else {
    for (let i = 0; i < shotIds.length; i += 1) {
      const shotId = shotIds[i];
      const stillPath = await ensureTier2Still(epDir, stillsDir, shotId);
      if (!stillPath) {
        results.push({
          shot_id: shotId,
          score: 0,
          scores_breakdown: {},
          defects: ['Missing rendered still'],
          verdict: 'ESCALATE_TIER2',
          suggested_fix: 'Render missing shot still or supply Tier 2 clip.',
        });
        continue;
      }

      const narration = scriptSentences[i] || '';
      try {
        const graded = await gradeShotWithGemini({
          apiKey,
          model,
          styleName: opts.style,
          styleSheetText,
          rubricText,
          refFrames,
          shotId,
          narration,
          stillPath,
          threshold: opts.threshold,
          finalPass: opts.finalPass,
        });
        results.push(graded);
        console.log(`[VisualCritic] ${shotId}: ${graded.score}/10 -> ${graded.verdict}`);
      } catch (err) {
        criticError = err.message;
        console.warn(`[VisualCritic] ${shotId} grading failed (${err.message}); flagging RETRY_TIER1.`);
        results.push({
          shot_id: shotId,
          score: 7.0,
          scores_breakdown: {},
          defects: [`Critic API error: ${err.message}`],
          verdict: 'RETRY_TIER1',
          suggested_fix: 'Re-run critic when Gemini quota recovers.',
        });
      }
      await new Promise((r) => setTimeout(r, 900));
    }
  }

  const scoredCount = results.length;
  const avg = scoredCount
    ? Number((results.reduce((acc, r) => acc + r.score, 0) / scoredCount).toFixed(2))
    : 0;
  const failing = results.filter((r) => r.score < opts.threshold || r.verdict !== 'PASS');

  const report = {
    episode: opts.episode,
    style: opts.style,
    model,
    threshold: opts.threshold,
    final_pass: opts.finalPass,
    reference_keyframes_used: refFrames.length,
    critic_status: apiKey ? (criticError && scoredCount === 0 ? 'error' : 'completed') : 'skipped',
    critic_note: criticError,
    overall_average: avg,
    all_passed: apiKey ? failing.length === 0 && scoredCount > 0 : false,
    failing_shots: failing.map((f) => f.shot_id),
    shots: results,
    created_at: new Date().toISOString(),
  };

  await writeFile(outPath, JSON.stringify(report, null, 2), 'utf8');
  console.log(
    `[VisualCritic] Saved ${opts.out} | avg=${avg}/10 | passed=${results.length - failing.length}/${results.length}`
  );
}

main().catch((err) => {
  console.error('[VisualCritic] Fatal error:', err?.message || err);
  process.exit(1);
});
