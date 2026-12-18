#!/usr/bin/env node
/**
 * Gatekeeper: Multimodal Visual Critic (`gemini-3.5-flash-lite`)
 * Modes:
 *   1. `shots` (default): Grades pre-caption stills in `tmp/stills`.
 *   2. `final-video-compare`: Mandatory side-by-side comparison of finished
 *      `export/<episode>.mp4` against reference keyframes in
 *      `style-reference/ref-keyframes/<style>/`. Generates:
 *        - `export/<episode>-vs-reference.png` (Example Left | Generated Right)
 *        - `export/<episode>-critic.json`
 *        - `export/<episode>-fix-report.json` (`publish_ready: true|false`)
 *        - `export/<episode>-flow-prompts.md` (when escalation is needed)
 */

import { execFile } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdir, readdir, readFile, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { promisify } from 'node:util';
import { probeAndValidateMp4 } from './qa_probe.mjs';

const execFileAsync = promisify(execFile);

function resolveStyle(styleArg, episode) {
  if (styleArg && styleArg !== 'auto') return styleArg;
  if (/goopie|pilot|lookdev/i.test(episode)) return 'goopie-town-v2';
  if (/silo|roblox/i.test(episode)) return 'roblox-3d-story';
  if (/everest|mega/i.test(episode)) return 'mega-engineering-3d';
  if (/ring|town|blocky/i.test(episode)) return 'blocky-3d-story';
  return 'zackdfilms-3d';
}

function parseArgs(argv) {
  const opts = {
    episode: 'induction-magnet',
    style: 'auto',
    mode: 'shots',
    stillsDir: 'tmp/stills',
    video: '',
    refKeyframesDir: '',
    out: '',
    fixReport: '',
    diffImage: '',
    threshold: 8.5,
    minShot: 8.0,
    finalPass: false,
    requireRefs: false,
  };
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === '--episode' && argv[i + 1]) opts.episode = argv[++i];
    else if (a === '--style' && argv[i + 1]) opts.style = argv[++i];
    else if (a === '--mode' && argv[i + 1]) opts.mode = argv[++i];
    else if (a === '--stills-dir' && argv[i + 1]) opts.stillsDir = argv[++i];
    else if (a === '--video' && argv[i + 1]) opts.video = argv[++i];
    else if (a === '--ref-keyframes-dir' && argv[i + 1]) opts.refKeyframesDir = argv[++i];
    else if (a === '--out' && argv[i + 1]) opts.out = argv[++i];
    else if (a === '--fix-report' && argv[i + 1]) opts.fixReport = argv[++i];
    else if (a === '--diff-image' && argv[i + 1]) opts.diffImage = argv[++i];
    else if (a === '--score-strip' && argv[i + 1]) opts.scoreStrip = argv[++i];
    else if (a === '--threshold' && argv[i + 1]) opts.threshold = Number(argv[++i]) || 8.5;
    else if (a === '--min-shot' && argv[i + 1]) opts.minShot = Number(argv[++i]) || 8.0;
    else if (a === '--final-pass') opts.finalPass = true;
    else if (a === '--require-refs') opts.requireRefs = true;
  }
  opts.style = resolveStyle(opts.style, opts.episode);
  if (opts.mode === 'final-video-compare') {
    opts.finalPass = true;
    opts.requireRefs = true;
  }
  if (!opts.video) opts.video = path.join('export', `${opts.episode}.mp4`);
  if (!opts.out) opts.out = path.join('export', `${opts.episode}-critic.json`);
  if (!opts.fixReport) opts.fixReport = path.join('export', `${opts.episode}-fix-report.json`);
  if (!opts.diffImage) opts.diffImage = path.join('export', `${opts.episode}-vs-reference.png`);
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

async function runFfmpeg(args) {
  await execFileAsync('ffmpeg', ['-y', '-v', 'error', ...args], { maxBuffer: 32 * 1024 * 1024 });
}

async function probeDuration(filePath) {
  const { stdout } = await execFileAsync('ffprobe', [
    '-v', 'error',
    '-show_entries', 'format=duration',
    '-of', 'default=noprint_wrappers=1:nokey=1',
    filePath,
  ]);
  const d = Number(String(stdout).trim());
  if (!Number.isFinite(d) || d <= 0) {
    throw new Error(`Unable to read video duration for ${filePath}`);
  }
  return d;
}

async function loadReferenceKeyframes(rootDir, styleName, overrideDir) {
  const candidates = [
    overrideDir ? path.resolve(rootDir, overrideDir) : null,
    path.join(rootDir, 'style-reference', 'ref-keyframes', styleName),
    path.join(rootDir, 'style-reference', 'ref-keyframes'),
  ].filter(Boolean);

  for (const refDir of candidates) {
    try {
      const files = (await readdir(refDir))
        .filter((f) => /\.(png|jpe?g)$/i.test(f))
        .sort()
        .slice(0, 8);
      if (files.length === 0) continue;
      const parts = [];
      for (const f of files) {
        const full = path.join(refDir, f);
        const buf = await readFile(full);
        parts.push({
          name: f,
          path: full,
          mimeType: mimeFromExt(full),
          data: buf.toString('base64'),
        });
      }
      return parts;
    } catch {
      // Try next candidate
    }
  }
  return [];
}

async function extractFinalVideoFrames(videoPath, outDir, count) {
  await rm(outDir, { recursive: true, force: true });
  await mkdir(outDir, { recursive: true });
  const dur = await probeDuration(videoPath);
  const n = Math.max(6, Math.min(8, count || 8));
  const frames = [];
  for (let i = 0; i < n; i += 1) {
    const frac = (i + 0.5) / n;
    const ts = Math.max(0.25, Math.min(dur - 0.25, dur * (0.06 + 0.88 * frac)));
    const outJpg = path.join(outDir, `gen-${String(i + 1).padStart(2, '0')}.jpg`);
    await runFfmpeg([
      '-ss', ts.toFixed(2),
      '-i', videoPath,
      '-frames:v', '1',
      '-vf', 'scale=540:960:force_original_aspect_ratio=increase,crop=540:960',
      '-q:v', '3',
      outJpg,
    ]);
    const buf = await readFile(outJpg);
    frames.push({
      name: path.basename(outJpg),
      path: outJpg,
      timestamp: Number(ts.toFixed(2)),
      mimeType: 'image/jpeg',
      data: buf.toString('base64'),
    });
  }
  return { dur, frames };
}

async function buildSideBySideDiffSheet(refFrames, genFrames, outPngPath, workDir) {
  await mkdir(path.dirname(outPngPath), { recursive: true });
  const pairPaths = [];
  for (let i = 0; i < genFrames.length; i += 1) {
    const rf = refFrames[i % refFrames.length];
    const gf = genFrames[i];
    const pairOut = path.join(workDir, `pair-${String(i + 1).padStart(2, '0')}.png`);
    await runFfmpeg([
      '-i', rf.path,
      '-i', gf.path,
      '-filter_complex',
      '[0:v]scale=360:640,pad=372:656:6:8:color=0x111827[left];[1:v]scale=360:640,pad=372:656:6:8:color=0x111827[right];[left][right]hstack=inputs=2',
      '-frames:v', '1',
      pairOut,
    ]);
    pairPaths.push(pairOut);
  }

  const cols = 2;
  const rows = Math.ceil(pairPaths.length / cols);
  await runFfmpeg([
    '-pattern_type', 'glob',
    '-i', path.join(workDir, 'pair-*.png').replace(/\\/g, '/'),
    '-vf', `tile=${cols}x${rows}:padding=8:color=0x0B1120`,
    outPngPath,
  ]);
  return pairPaths;
}

async function ensureTier2Still(epDir, stillsDir, shotId) {
  const outStill = path.join(stillsDir, `${shotId}.png`);
  if (existsSync(outStill)) return outStill;
  const clipPath = path.join(epDir, 'clips', `${shotId}.mp4`);
  if (!existsSync(clipPath)) return null;
  await mkdir(stillsDir, { recursive: true });
  await runFfmpeg([
    '-ss', '1.0',
    '-i', clipPath,
    '-frames:v', '1',
    outStill,
  ]);
  return existsSync(outStill) ? outStill : null;
}

async function callGeminiCritic({ apiKey, model, parts }) {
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
      return extractJsonObject(text);
    } catch (err) {
      lastErr = err;
      await new Promise((r) => setTimeout(r, 2000));
    }
  }
  throw lastErr;
}

function normalizeVerdict(parsed, score, threshold, minShot) {
  const validVerdicts = new Set(['PASS', 'RETRY_TIER1', 'ESCALATE_TIER2']);
  let verdict = validVerdicts.has(parsed.verdict) ? parsed.verdict : 'RETRY_TIER1';
  if (score >= minShot && verdict === 'PASS') return 'PASS';
  if (score >= threshold) return 'PASS';
  if (verdict === 'PASS') return score < 6.0 ? 'ESCALATE_TIER2' : 'RETRY_TIER1';
  return verdict;
}

async function runFinalVideoCompare({ opts, rootDir, epDir, rubricText, styleSheetText, refFrames, apiKey, model }) {
  const videoPath = path.resolve(rootDir, opts.video);
  const outPath = path.resolve(rootDir, opts.out);
  const fixPath = path.resolve(rootDir, opts.fixReport);
  const diffPath = path.resolve(rootDir, opts.diffImage);

  await mkdir(path.dirname(outPath), { recursive: true });

  if (refFrames.length === 0) {
    const missingReport = {
      episode: opts.episode,
      style: opts.style,
      mode: opts.mode,
      publish_ready: false,
      status: 'MISSING_REFERENCE_VIDEOS',
      reference_keyframes_used: 0,
      error: `No reference keyframes found for style "${opts.style}". Add example .mp4 clips to style-reference/videos/${opts.style}/ (or Drive references/${opts.style}/) and run scripts/extract_ref_keyframes.py first.`,
      created_at: new Date().toISOString(),
    };
    await writeFile(outPath, JSON.stringify(missingReport, null, 2), 'utf8');
    await writeFile(fixPath, JSON.stringify(missingReport, null, 2), 'utf8');
    console.error(`[VisualCritic] MISSING_REFERENCE_VIDEOS: ${missingReport.error}`);
    process.exit(2);
  }

  if (!existsSync(videoPath)) {
    throw new Error(`Final MP4 not found for verification: ${videoPath}`);
  }

  const maxDuration = opts.style === 'goopie-town-v2' || opts.style === 'blocky-3d-story' || opts.style === 'roblox-3d-story' ? 178 : 59;
  let qaPassed = false;
  let qaResult = null;
  let qaError = null;
  try {
    qaResult = await probeAndValidateMp4(videoPath, { maxDuration });
    qaPassed = Boolean(qaResult.passed);
  } catch (err) {
    qaError = err?.message || String(err);
    qaPassed = false;
  }

  const compareDir = path.join(rootDir, 'tmp', 'final_compare', opts.episode);
  const { dur, frames: genFrames } = await extractFinalVideoFrames(videoPath, compareDir, refFrames.length);
  const pairPaths = await buildSideBySideDiffSheet(refFrames, genFrames, diffPath, compareDir);
  console.log(`[VisualCritic] Built side-by-side reference sheet: ${opts.diffImage} (${pairPaths.length} pairs)`);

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

  const results = [];
  let criticError = null;

  if (!apiKey) {
    criticError = 'GEMINI_API_KEY not configured; side-by-side comparison could not run.';
    console.error(`[VisualCritic] ${criticError}`);
  } else {
    for (let i = 0; i < genFrames.length; i += 1) {
      const gf = genFrames[i];
      const rf = refFrames[i % refFrames.length];
      const shotIdx = timelineShots.findIndex((s) => gf.timestamp >= Number(s.start) && gf.timestamp <= Number(s.end));
      const resolvedShotNum = (shotIdx >= 0 ? shotIdx : Math.min(i, Math.max(0, scriptSentences.length - 1))) + 1;
      const shotId = `shot-${String(resolvedShotNum).padStart(2, '0')}`;
      const narration = scriptSentences[resolvedShotNum - 1] || '';
      const pairBuf = await readFile(pairPaths[i]);

      const parts = [
        {
          text: [
            `You are a ruthless 3D Animation Visual Critic comparing a FINISHED YouTube Short against a REAL REFERENCE VIDEO for style "${opts.style}".`,
            `Image 1 is the Example Reference Keyframe (${rf.name}).`,
            `Image 2 is the Generated Final MP4 Frame (${gf.name} at ${gf.timestamp}s / ${dur.toFixed(2)}s, mapped to ${shotId}).`,
            `Image 3 is the side-by-side composite (LEFT = Reference Example, RIGHT = Generated Video).`,
            narration ? `Narration at this timestamp: "${narration}"` : '',
            `Passing thresholds: overall episode >= ${opts.threshold}/10, every single frame >= ${opts.minShot}/10.`,
            '',
            `=== STYLE BENCHMARK (${opts.style}) ===`,
            styleSheetText,
            '',
            '=== MASTER RUBRIC ===',
            rubricText,
            '',
            'Compare RIGHT (Generated) directly against LEFT (Reference) across all 5 dimensions:',
            '1) visual_parity_vs_reference, 2) lighting_shaders, 3) prop_character_realism, 4) framing_composition, 5) caption_hud_accuracy.',
            'Be harsh on toy-like flat primitives, zoomed/cropped framing, blurry textures, missing 3D props/HUDs, or poorly placed captions.',
            'Return ONLY strict JSON matching this schema:',
            '{',
            '  "score": 8.1,',
            '  "scores_breakdown": { "visual_parity_vs_reference": 7.8, "lighting_shaders": 8.2, "prop_character_realism": 7.9, "framing_composition": 8.4, "caption_hud_accuracy": 8.5 },',
            '  "defects": ["specific visual flaw vs reference left image"],',
            '  "verdict": "PASS | RETRY_TIER1 | ESCALATE_TIER2",',
            '  "target_file": "episodes/<episode>/blender_shots.py or engines/blender-studio/...",',
            '  "suggested_fix": "concrete Blender bpy shader/lighting/geometry fix"',
            '}',
          ].join('\n'),
        },
        { inlineData: { mimeType: rf.mimeType, data: rf.data } },
        { inlineData: { mimeType: gf.mimeType, data: gf.data } },
        { inlineData: { mimeType: 'image/png', data: pairBuf.toString('base64') } },
      ];

      try {
        const parsed = await callGeminiCritic({ apiKey, model, parts });
        const score = Number(parsed.score) || 0;
        const verdict = normalizeVerdict(parsed, score, opts.threshold, opts.minShot);
        results.push({
          beat_id: `beat-${String(i + 1).padStart(2, '0')}`,
          shot_id: shotId,
          timestamp: gf.timestamp,
          reference_frame: rf.name,
          score: Number(score.toFixed(2)),
          scores_breakdown: parsed.scores_breakdown || {},
          defects: Array.isArray(parsed.defects) ? parsed.defects : [],
          verdict,
          target_file: String(parsed.target_file || `episodes/${opts.episode}/blender_shots.py`),
          suggested_fix: String(parsed.suggested_fix || ''),
        });
        console.log(`[VisualCritic] ${shotId} (@ ${gf.timestamp}s vs ${rf.name}): ${score.toFixed(2)}/10 -> ${verdict}`);
      } catch (err) {
        criticError = err.message;
        console.warn(`[VisualCritic] ${shotId} comparison failed (${err.message}); flagging RETRY_TIER1.`);
        results.push({
          beat_id: `beat-${String(i + 1).padStart(2, '0')}`,
          shot_id: shotId,
          timestamp: gf.timestamp,
          reference_frame: rf.name,
          score: 7.0,
          scores_breakdown: {},
          defects: [`Critic API error: ${err.message}`],
          verdict: 'RETRY_TIER1',
          target_file: `episodes/${opts.episode}/blender_shots.py`,
          suggested_fix: 'Re-run side-by-side comparison once Gemini quota resets.',
        });
      }
      await new Promise((r) => setTimeout(r, 900));
    }
  }

  const avg = results.length
    ? Number((results.reduce((acc, r) => acc + r.score, 0) / results.length).toFixed(2))
    : 0;
  const minScore = results.length
    ? Number(Math.min(...results.map((r) => r.score)).toFixed(2))
    : 0;
  const failingBeats = results.filter((r) => r.score < opts.minShot || r.verdict !== 'PASS');
  const escalateShots = results.filter((r) => r.verdict === 'ESCALATE_TIER2');

  const publishReady = Boolean(
    apiKey &&
    results.length > 0 &&
    refFrames.length > 0 &&
    qaPassed &&
    avg >= opts.threshold &&
    minScore >= opts.minShot &&
    escalateShots.length === 0
  );

  const criticReport = {
    episode: opts.episode,
    style: opts.style,
    mode: opts.mode,
    model,
    threshold: opts.threshold,
    min_shot_threshold: opts.minShot,
    final_pass: true,
    publish_ready: publishReady,
    qa_passed: qaPassed,
    qa_error: qaError,
    qa_metrics: qaResult,
    reference_keyframes_used: refFrames.length,
    vs_reference_image: opts.diffImage,
    critic_status: apiKey ? (criticError && results.length === 0 ? 'error' : 'completed') : 'missing_api_key',
    critic_note: criticError,
    overall_average: avg,
    min_shot_score: minScore,
    all_passed: publishReady,
    failing_shots: [...new Set(failingBeats.map((f) => f.shot_id))],
    shots: results,
    created_at: new Date().toISOString(),
  };

  await writeFile(outPath, JSON.stringify(criticReport, null, 2), 'utf8');

  const fixReport = {
    episode: opts.episode,
    style: opts.style,
    publish_ready: publishReady,
    status: publishReady ? 'APPROVED_MATCHED_REFERENCE' : 'HELD_DID_NOT_MATCH_REFERENCE',
    overall_average: avg,
    min_shot_score: minScore,
    threshold_required: opts.threshold,
    min_shot_required: opts.minShot,
    qa_passed: qaPassed,
    qa_error: qaError,
    reference_keyframes_used: refFrames.length,
    vs_reference_image: opts.diffImage,
    failing_beats: failingBeats,
    code_fix_instructions: failingBeats.map((f) => ({
      beat_id: f.beat_id,
      shot_id: f.shot_id,
      score: f.score,
      verdict: f.verdict,
      target_file: f.target_file,
      defects: f.defects,
      suggested_fix: f.suggested_fix,
    })),
    escalated_shots: escalateShots.map((e) => e.shot_id),
    next_action: publishReady
      ? 'Ready to copy to READY_TO_PUBLISH.'
      : `Hand ${opts.fixReport} and ${opts.diffImage} to Antigravity to patch Blender bpy code and re-render on Colab T4 GPU.`,
    created_at: new Date().toISOString(),
  };

  await writeFile(fixPath, JSON.stringify(fixReport, null, 2), 'utf8');

  if (!publishReady) {
    try {
      await execFileAsync('node', [
        path.join(rootDir, 'scripts', 'escalate_to_flow.mjs'),
        '--episode', opts.episode,
        '--style', opts.style,
        '--critic', outPath,
      ]);
    } catch (err) {
      console.warn(`[VisualCritic] escalate_to_flow warning: ${err.message}`);
    }
  }

  console.log(
    `[VisualCritic] FinalVideoCompare: publish_ready=${publishReady} avg=${avg}/10 min=${minScore}/10 qa=${qaPassed} refs=${refFrames.length}`
  );
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const rootDir = process.cwd();
  const epDir = path.join(rootDir, 'episodes', opts.episode);
  const stillsDir = path.resolve(rootDir, opts.stillsDir);
  const outPath = path.resolve(rootDir, opts.out);

  const rubricText = await readFile(path.join(rootDir, 'styles', 'zackdfilms-master-rubric.md'), 'utf8');
  let styleSheetText = '';
  try {
    styleSheetText = await readFile(path.join(rootDir, 'styles', `${opts.style}.md`), 'utf8');
  } catch {
    styleSheetText = '';
  }

  const refFrames = await loadReferenceKeyframes(rootDir, opts.style, opts.refKeyframesDir);
  const apiKey = (process.env.GEMINI_API_KEY || '').trim();
  const model = process.env.GEMINI_MODEL || 'gemini-3.5-flash-lite';

  if (opts.scoreStrip) {
    if (!apiKey) {
      throw new Error('GEMINI_API_KEY is required for --score-strip');
    }
    const stripPath = path.resolve(rootDir, opts.scoreStrip);
    const stripBuf = await readFile(stripPath);
    const parts = [
      {
        text: [
          `You are a strict 3D animation art director comparing generated ${opts.style} frames (RIGHT of each pair) against @goopie_yt reference frames (LEFT of each pair).`,
          `Grade strictly against the 10-point bar across: character_appeal, world_detail, lighting_color, diegetic_ui_gags, captions.`,
          `Respond ONLY with valid JSON:`,
          `{`,
          `  "overall_average": 8.6,`,
          `  "min_shot_score": 8.1,`,
          `  "publish_ready": true,`,
          `  "scores_breakdown": { "character_appeal": 8.5, "world_detail": 8.7, "lighting_color": 8.8, "diegetic_ui_gags": 8.5, "captions": 9.0 },`,
          `  "strengths": ["..."],`,
          `  "defects": ["specific visual gap vs reference..."],`,
          `  "suggested_fixes": ["concrete bpy/skia fix..."]`,
          `}`,
        ].join('\n'),
      },
      { inlineData: { mimeType: mimeFromExt(stripPath), data: stripBuf.toString('base64') } },
    ];
    const parsed = await callGeminiCritic({ apiKey, model, parts });
    await mkdir(path.dirname(outPath), { recursive: true });
    await writeFile(outPath, JSON.stringify({ episode: opts.episode, style: opts.style, model, ...parsed }, null, 2), 'utf8');
    console.log(`[VisualCritic] Strip scored -> avg=${parsed.overall_average}/10 publish_ready=${parsed.publish_ready}`);
    return;
  }

  if (opts.mode === 'final-video-compare') {
    await runFinalVideoCompare({
      opts,
      rootDir,
      epDir,
      rubricText,
      styleSheetText,
      refFrames,
      apiKey,
      model,
    });
    return;
  }

  if (opts.requireRefs && refFrames.length === 0) {
    console.error(`[VisualCritic] MISSING_REFERENCE_VIDEOS for style "${opts.style}".`);
    process.exit(2);
  }

  await mkdir(path.dirname(outPath), { recursive: true });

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
      const stillBuf = await readFile(stillPath);
      const parts = [
        {
          text: [
            `You are a strict 3D Animation Visual Critic grading a YouTube Shorts frame for style track "${opts.style}".`,
            opts.finalPass
              ? 'This is the FINAL ASSEMBLED pass (evaluate all 6 dimensions including Lower-Third Caption Legibility).'
              : 'This is a PRE-CAPTION raw 3D shot render (score captions=9.0 placeholder unless hero geometry blocks the lower-third caption band y=76-82%).',
            `Shot ID: ${shotId}`,
            narration ? `Spoken narration during this shot: "${narration}"` : '',
            `Passing score threshold: ${opts.threshold}/10`,
            '',
            `=== STYLE BENCHMARK (${opts.style}) ===`,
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
        ...refFrames.map((rf) => ({ inlineData: { mimeType: rf.mimeType, data: rf.data } })),
        { inlineData: { mimeType: mimeFromExt(stillPath), data: stillBuf.toString('base64') } },
      ];

      try {
        const parsed = await callGeminiCritic({ apiKey, model, parts });
        const score = Number(parsed.score) || 0;
        const verdict = normalizeVerdict(parsed, score, opts.threshold, opts.threshold);
        results.push({
          shot_id: shotId,
          score: Number(score.toFixed(2)),
          scores_breakdown: parsed.scores_breakdown || {},
          defects: Array.isArray(parsed.defects) ? parsed.defects : [],
          verdict,
          suggested_fix: String(parsed.suggested_fix || ''),
        });
        console.log(`[VisualCritic] ${shotId}: ${score.toFixed(2)}/10 -> ${verdict}`);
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
