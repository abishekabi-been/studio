#!/usr/bin/env node
/**
 * Seamless Tier 1 + Tier 2 Hybrid Assembler (`scripts/assemble_hybrid.mjs`)
 * - Checks `episodes/<episode>/clips/shot-XX.mp4` for Tier 2 Google Flow / Veo overrides.
 * - Falls back to Tier 1 `tmp/shots/shot-XX.mp4` for every passing/non-overridden shot.
 * - Smart-trims / speed-matches every shot to Kokoro's exact measured shot duration.
 * - Burns Faster-Whisper synced lower-third bold white drop-shadow ASS captions.
 * - Mixes procedural cut SFX + ducked ambient bed, normalizes to -14 LUFS,
 *   builds `stills/contact-sheet.png`, and validates via `scripts/qa_probe.mjs`.
 */

import { execFile } from 'node:child_process';
import { existsSync } from 'node:fs';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { promisify } from 'node:util';
import { probeAndValidateMp4 } from './qa_probe.mjs';

const execFileAsync = promisify(execFile);

const SMALL_WORDS = new Set([
  'a', 'an', 'the', 'at', 'to', 'of', 'in', 'on', 'and', 'or',
  'but', 'for', 'with', 'by', 'it', 'is', 'like', 'as', 'so',
]);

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
    shotsDir: 'tmp/shots',
    outMp4: '',
    outJson: '',
    engine: 'hybrid-auto',
  };
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === '--episode' && argv[i + 1]) opts.episode = argv[++i];
    else if (a === '--style' && argv[i + 1]) opts.style = argv[++i];
    else if (a === '--shots-dir' && argv[i + 1]) opts.shotsDir = argv[++i];
    else if (a === '--out-mp4' && argv[i + 1]) opts.outMp4 = argv[++i];
    else if (a === '--out-json' && argv[i + 1]) opts.outJson = argv[++i];
    else if (a === '--engine' && argv[i + 1]) opts.engine = argv[++i];
  }
  opts.style = resolveStyle(opts.style, opts.episode);
  if (!opts.outMp4) opts.outMp4 = path.join('export', `${opts.episode}.mp4`);
  if (!opts.outJson) opts.outJson = path.join('export', `${opts.episode}.json`);
  return opts;
}

async function runFfmpeg(args) {
  await execFileAsync('ffmpeg', ['-y', ...args], { maxBuffer: 32 * 1024 * 1024 });
}

async function probeDuration(filePath) {
  const { stdout } = await execFileAsync('ffprobe', [
    '-v', 'error',
    '-show_entries', 'format=duration',
    '-of', 'default=noprint_wrappers=1:nokey=1',
    filePath,
  ]);
  const d = Number(String(stdout).trim());
  return Number.isFinite(d) && d > 0 ? d : 3.0;
}

function formatAssTime(sec) {
  const clamped = Math.max(0, sec);
  const h = Math.floor(clamped / 3600);
  const m = Math.floor((clamped % 3600) / 60);
  const s = Math.floor(clamped % 60);
  const cs = Math.floor((clamped - Math.floor(clamped)) * 100);
  return `${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}.${String(cs).padStart(2, '0')}`;
}

function groupWordsIntoCaptionBeats(words, maxw = 3, maxc = 18, allowDangling = true) {
  const groups = [];
  let cur = [];
  for (let i = 0; i < words.length; i += 1) {
    const w = words[i];
    cur.push(w);
    const txt = cur.map((x) => x.w).join(' ');
    const stop = /[.,?!;:]$/.test(w.w);
    const dangling = allowDangling && SMALL_WORDS.has(w.w.toLowerCase()) && i + 1 < words.length && cur.length < maxw + 1;
    if (stop || ((cur.length >= maxw || txt.length >= maxc) && !dangling)) {
      groups.push(cur);
      cur = [];
    }
  }
  if (cur.length) groups.push(cur);

  return groups.map((g, idx) => {
    const start = Number(g[0].s);
    const nextStart = idx + 1 < groups.length ? Number(groups[idx + 1][0].s) : Number(g[g.length - 1].e) + 0.25;
    const end = Math.max(start + 0.15, Math.min(nextStart, Number(g[g.length - 1].e) + 0.25));
    const text = g
      .map((x) => x.w)
      .join(' ')
      .replace(/[.,;:?!]+$/, '')
      .replace(/\{|\}/g, '');
    return { start, end, text };
  });
}

function buildAssSubtitles(words, styleName) {
  const isGoopie = styleName === 'goopie-town-v2';
  const isBlocky = styleName === 'blocky-3d-story';
  const isRoblox = styleName === 'roblox-3d-story';
  const beats = groupWordsIntoCaptionBeats(
    words,
    isGoopie || isBlocky || isRoblox ? 1 : 3,
    isGoopie || isBlocky || isRoblox ? 24 : 18,
    !(isGoopie || isRoblox)
  );
  const header = [
    '[Script Info]',
    'ScriptType: v4.00+',
    'PlayResX: 1080',
    'PlayResY: 1920',
    'WrapStyle: 2',
    'ScaledBorderAndShadow: yes',
    '',
    '[V4+ Styles]',
    'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
    isGoopie
      ? 'Style: ZackCap,DejaVu Sans,104,&H0035E1FF,&H0035E1FF,&H00000000,&HC0000000,-1,0,0,0,100,100,-0.5,0,1,7.2,2.6,2,96,165,365,1'
      : isRoblox
        ? 'Style: ZackCap,DejaVu Sans,88,&H00FFFFFF,&H00FFFFFF,&H00000000,&HB8000000,-1,0,0,0,100,100,-0.5,0,1,4.2,3.2,2,72,150,420,1'
        : isBlocky
          ? 'Style: ZackCap,DejaVu Sans,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&HD8000000,-1,0,0,0,100,100,-0.5,0,1,3.2,4.8,2,72,150,380,1'
          : 'Style: ZackCap,DejaVu Sans,72,&H00FFFFFF,&H00FFFFFF,&H55000000,&HD0000000,-1,0,0,0,100,100,-0.5,0,1,2.2,4.5,2,72,150,380,1',
    '',
    '[Events]',
    'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text',
  ];

  const events = beats.map((b, idx) => {
    const cleanText = isRoblox ? b.text.toLowerCase() : b.text;
    const isLongWord = cleanText.length >= 10;
    const text = isGoopie
      ? `${isLongWord ? '{\\fs90\\fscx106\\fscy106\\t(0,85,\\fscx100\\fscy100)}' : '{\\fscx106\\fscy106\\t(0,85,\\fscx100\\fscy100)}'}${cleanText}`
      : isBlocky && idx % 2 === 1
        ? `{\\c&H000AD6FF&}${cleanText}`
        : cleanText;
    return `Dialogue: 0,${formatAssTime(b.start)},${formatAssTime(b.end)},ZackCap,,0,0,0,,${text}`;
  });
  return [...header, ...events].join('\n');
}

async function generateSfxLibrary(sfxDir) {
  await mkdir(sfxDir, { recursive: true });
  const paths = {
    whoosh: path.join(sfxDir, 'whoosh.wav'),
    thud: path.join(sfxDir, 'thud.wav'),
    pop: path.join(sfxDir, 'pop.wav'),
    rise: path.join(sfxDir, 'rise.wav'),
  };
  await runFfmpeg([
    '-f', 'lavfi', '-i', 'anoisesrc=d=0.28:c=pink:r=48000',
    '-af', 'bandpass=f=950:width_type=h:w=1300,afade=t=in:st=0:d=0.07,afade=t=out:st=0.10:d=0.18,volume=0.34',
    '-ac', '1', '-ar', '48000', paths.whoosh,
  ]);
  await runFfmpeg([
    '-f', 'lavfi', '-i', 'sine=f=88:d=0.24:r=48000',
    '-af', 'lowpass=f=180,afade=t=in:st=0:d=0.01,afade=t=out:st=0.04:d=0.20,volume=0.48',
    '-ac', '1', '-ar', '48000', paths.thud,
  ]);
  await runFfmpeg([
    '-f', 'lavfi', '-i', 'sine=f=720:d=0.09:r=48000',
    '-af', 'afade=t=in:st=0:d=0.005,afade=t=out:st=0.02:d=0.07,volume=0.30',
    '-ac', '1', '-ar', '48000', paths.pop,
  ]);
  await runFfmpeg([
    '-f', 'lavfi', '-i', 'anoisesrc=d=0.45:c=pink:r=48000',
    '-af', 'bandpass=f=1400:width_type=h:w=900,afade=t=in:st=0:d=0.32,afade=t=out:st=0.35:d=0.10,volume=0.22',
    '-ac', '1', '-ar', '48000', paths.rise,
  ]);
  return paths;
}

async function buildMasterAudio({ voPath, timeline, audioDir }) {
  const sfxDir = path.join(audioDir, 'sfx');
  const sfxFiles = await generateSfxLibrary(sfxDir);
  const bedPath = path.join(audioDir, 'ambient_bed.wav');
  const dur = Math.max(10, Number(timeline.duration) || 35).toFixed(2);

  await runFfmpeg([
    '-f', 'lavfi', '-i', `sine=f=130.81:d=${dur}:r=48000`,
    '-f', 'lavfi', '-i', `sine=f=196.00:d=${dur}:r=48000`,
    '-f', 'lavfi', '-i', `sine=f=261.63:d=${dur}:r=48000`,
    '-f', 'lavfi', '-i', `anoisesrc=d=${dur}:c=pink:r=48000`,
    '-filter_complex',
    '[0:a][1:a][2:a]amix=inputs=3:normalize=0,lowpass=f=420,tremolo=f=2.4:d=0.35,volume=0.055[pad];[3:a]lowpass=f=280,volume=0.018[air];[pad][air]amix=inputs=2:normalize=0,afade=t=in:st=0:d=0.5[bed]',
    '-map', '[bed]', '-ac', '1', '-ar', '48000', bedPath,
  ]);

  const masterAudioPath = path.join(audioDir, 'master_audio.wav');
  const sfxEvents = (timeline.sfx || []).filter((e) => sfxFiles[e.type]);

  const inputs = ['-i', voPath, '-i', bedPath];
  const filters = [
    '[0:a]aresample=48000,aformat=channel_layouts=mono,asplit=2[vo_mix][vo_sc]',
    '[1:a][vo_sc]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=250[ducked_bed]',
  ];
  const mixLabels = ['[vo_mix]', '[ducked_bed]'];

  sfxEvents.forEach((evt, idx) => {
    const inputIdx = idx + 2;
    inputs.push('-i', sfxFiles[evt.type]);
    const ms = Math.max(0, Math.round(evt.time * 1000));
    const lbl = `sfx${idx}`;
    filters.push(`[${inputIdx}:a]adelay=${ms}|${ms}[${lbl}]`);
    mixLabels.push(`[${lbl}]`);
  });

  filters.push(
    `${mixLabels.join('')}amix=inputs=${mixLabels.length}:duration=first:dropout_transition=0:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]`
  );

  await runFfmpeg([
    ...inputs,
    '-filter_complex', filters.join(';'),
    '-map', '[out]',
    '-ac', '2',
    '-ar', '48000',
    masterAudioPath,
  ]);

  return masterAudioPath;
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const rootDir = process.cwd();
  const epDir = path.join(rootDir, 'episodes', opts.episode);
  const audioDir = path.join(epDir, 'audio');
  const clipsDir = path.join(epDir, 'clips');
  const shotsDir = path.resolve(rootDir, opts.shotsDir);
  const normDir = path.join(rootDir, 'tmp', 'norm');
  const finalStillsDir = path.join(rootDir, 'tmp', 'final_stills');
  const stillsDir = path.join(epDir, 'stills');

  await mkdir(normDir, { recursive: true });
  await mkdir(finalStillsDir, { recursive: true });
  await mkdir(stillsDir, { recursive: true });
  await mkdir(path.dirname(path.resolve(rootDir, opts.outMp4)), { recursive: true });

  const timeline = JSON.parse(await readFile(path.join(audioDir, 'timeline.json'), 'utf8'));
  const words = JSON.parse(await readFile(path.join(audioDir, 'vo.words.json'), 'utf8'));
  const voPath = path.join(audioDir, 'vo.wav');

  const shotList = timeline.shots || [];
  const tierSources = [];
  const concatLines = [];

  for (let i = 0; i < shotList.length; i += 1) {
    const shotId = `shot-${String(i + 1).padStart(2, '0')}`;
    const targetDur = Math.max(0.5, Number(shotList[i].end) - Number(shotList[i].start));
    const tier2Clip = path.join(clipsDir, `${shotId}.mp4`);
    const tier1Clip = path.join(shotsDir, `${shotId}.mp4`);

    let srcPath = '';
    let tierUsed = '';
    if (existsSync(tier2Clip)) {
      srcPath = tier2Clip;
      tierUsed = 'tier2-flow-veo';
    } else if (existsSync(tier1Clip)) {
      srcPath = tier1Clip;
      tierUsed = `tier1-${opts.engine}`;
    } else {
      throw new Error(`Missing video clip for ${shotId}: neither ${tier2Clip} nor ${tier1Clip} exists.`);
    }

    const srcDur = await probeDuration(srcPath);
    const outNorm = path.join(normDir, `${shotId}.mp4`);
    const ptsScale = (targetDur / srcDur).toFixed(6);

    // Normalize resolution (1080x1920), fps (30), pixel format (yuv420p), and exact target duration
    await runFfmpeg([
      '-i', srcPath,
      '-an',
      '-vf', `scale=1080:1920:flags=lanczos:force_original_aspect_ratio=increase,crop=1080:1920,setpts=${ptsScale}*PTS,fps=30,format=yuv420p`,
      '-t', targetDur.toFixed(3),
      '-c:v', 'libx264',
      '-preset', 'fast',
      '-crf', '17',
      outNorm,
    ]);

    tierSources.push({ shot_id: shotId, tier: tierUsed, target_duration: Number(targetDur.toFixed(2)) });
    concatLines.push(`file '${outNorm.replace(/\\/g, '/')}'`);
    console.log(`[Assemble] ${shotId}: ${tierUsed} (${srcDur.toFixed(2)}s -> ${targetDur.toFixed(2)}s)`);
  }

  const concatListPath = path.join(rootDir, 'tmp', 'concat.txt');
  await writeFile(concatListPath, concatLines.join('\n'), 'utf8');

  const rawVideoPath = path.join(rootDir, 'tmp', 'video_raw.mp4');
  await runFfmpeg([
    '-f', 'concat',
    '-safe', '0',
    '-i', concatListPath,
    '-c', 'copy',
    rawVideoPath,
  ]);

  const assPath = path.join(rootDir, 'tmp', 'captions.ass');
  await writeFile(assPath, buildAssSubtitles(words, opts.style), 'utf8');

  const masterAudioPath = await buildMasterAudio({ voPath, timeline, audioDir });
  const outMp4 = path.resolve(rootDir, opts.outMp4);
  const outJson = path.resolve(rootDir, opts.outJson);

  const assEscaped = path.relative(rootDir, assPath).replace(/\\/g, '/').replace(/:/g, '\\:');
  await runFfmpeg([
    '-i', rawVideoPath,
    '-i', masterAudioPath,
    '-map', '0:v:0',
    '-map', '1:a:0',
    '-vf', `ass=${assEscaped}`,
    '-c:v', 'libx264',
    '-preset', 'medium',
    '-crf', '17',
    '-pix_fmt', 'yuv420p',
    '-r', '30',
    '-c:a', 'aac',
    '-b:a', '192k',
    '-movflags', '+faststart',
    '-shortest',
    outMp4,
  ]);

  // Extract per-shot final stills (with captions) + 3x2 contact sheet from final MP4
  for (let i = 0; i < shotList.length; i += 1) {
    const shotId = `shot-${String(i + 1).padStart(2, '0')}`;
    const midT = (Number(shotList[i].start) + Number(shotList[i].end)) / 2;
    await runFfmpeg([
      '-ss', midT.toFixed(2),
      '-i', outMp4,
      '-frames:v', '1',
      path.join(finalStillsDir, `${shotId}.png`),
    ]);
  }

  const sheetStamps = [0.05, 0.2, 0.36, 0.54, 0.74, 0.92].map((f) => Number((timeline.duration * f).toFixed(2)));
  for (let idx = 0; idx < sheetStamps.length; idx += 1) {
    await runFfmpeg([
      '-ss', String(sheetStamps[idx]),
      '-i', outMp4,
      '-frames:v', '1',
      '-vf', 'scale=360:640',
      path.join(stillsDir, `final_${String(idx + 1).padStart(2, '0')}.png`),
    ]);
  }
  await runFfmpeg([
    '-pattern_type', 'glob',
    '-i', path.join(stillsDir, 'final_*.png').replace(/\\/g, '/'),
    '-vf', 'tile=3x2',
    path.join(stillsDir, 'contact-sheet.png'),
  ]);

  const maxDuration =
    opts.style === 'goopie-town-v2' || opts.style === 'blocky-3d-story' || opts.style === 'roblox-3d-story' || opts.engine === 'cinematic-2d'
      ? 178
      : 59;
  const qa = await probeAndValidateMp4(outMp4, { maxDuration });
  const metadata = {
    job_id: opts.episode,
    episode: opts.episode,
    style: opts.style,
    engine: opts.engine,
    tts_engine: timeline.ttsEngine,
    whisper_model: timeline.whisperModel,
    word_count: timeline.wordCount,
    caption_beats: timeline.captionBeats,
    tier_sources: tierSources,
    tier2_override_count: tierSources.filter((t) => t.tier === 'tier2-flow-veo').length,
    duration_seconds: qa.durationSeconds,
    resolution: qa.resolution,
    fps: qa.fps,
    created_at: new Date().toISOString(),
  };

  await writeFile(outJson, JSON.stringify(metadata, null, 2), 'utf8');
  console.log('[Assemble] Final hybrid MP4 & QA PASSED:', JSON.stringify(qa));
}

main().catch((err) => {
  console.error('[Assemble] Fatal error:', err?.message || err);
  process.exit(1);
});
