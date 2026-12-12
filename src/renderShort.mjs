import { execFile, spawn } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { promisify } from 'node:util';
import { planScript } from './pipeline/planScript.mjs';
import { generateVisuals } from './pipeline/generateVisuals.mjs';
import { buildHyperframes } from './pipeline/buildHyperframes.mjs';
import { masterAudio } from '../scripts/master_audio.mjs';
import { probeAndValidateMp4 } from '../scripts/qa_probe.mjs';

const execFileAsync = promisify(execFile);

function parseArgs(argv) {
  const args = {
    topic: 'What Actually Happens Inside Your Stomach If You Swallow Gum',
    style: 'zackdfilms-3d',
    mode: 'flux-3d',
    jobId: `short-${Date.now()}`,
  };

  for (let i = 0; i < argv.length; i += 1) {
    const token = argv[i];
    if (!token.startsWith('--')) continue;
    const eqIdx = token.indexOf('=');
    const key = eqIdx !== -1 ? token.slice(2, eqIdx) : token.slice(2);
    const val = eqIdx !== -1 ? token.slice(eqIdx + 1) : argv[i + 1];
    if (eqIdx === -1 && val !== undefined && !val.startsWith('--')) {
      i += 1;
    }
    if (key === 'topic' && val) args.topic = val;
    if (key === 'style' && val) args.style = val;
    if (key === 'mode' && val) args.mode = val;
    if (key === 'job-id' && val) args.jobId = val;
  }

  return args;
}

function runCommand(cmd, args, cwd, extraEnv = {}) {
  return new Promise((resolve, reject) => {
    const child = spawn(cmd, args, {
      cwd,
      stdio: 'inherit',
      shell: process.platform === 'win32',
      env: { ...process.env, ...extraEnv },
    });
    child.on('error', reject);
    child.on('close', (code) => {
      if (code === 0) resolve();
      else reject(new Error(`${cmd} ${args.join(' ')} exited with code ${code}`));
    });
  });
}

async function runHyperframesCheck(compIndexPath, cwd) {
  try {
    const { stdout, stderr } = await execFileAsync(
      process.platform === 'win32' ? 'npx.cmd' : 'npx',
      ['--no-install', 'hyperframes', 'check', compIndexPath],
      {
        cwd,
        env: { ...process.env, HYPERFRAMES_TELEMETRY: '0' },
        maxBuffer: 5 * 1024 * 1024,
      }
    );
    const combined = `${stdout || ''}\n${stderr || ''}`.trim();
    if (combined) {
      console.log(`[Stage 4] hyperframes check output:\n${combined}`);
    }
  } catch (err) {
    const output = `${err.stdout || ''}\n${err.stderr || ''}`.trim();
    console.warn(`[Stage 4] hyperframes check warning (${err.message})${output ? `:\n${output}` : ''}`);
  }
}

async function runPythonStage3({ rootDir, storyboardPath, voiceoverPath, captionsPath }) {
  const candidates = process.platform === 'win32' ? ['python', 'python3'] : ['python3', 'python'];
  let lastErr = null;
  for (const pyBin of candidates) {
    try {
      await runCommand(
        pyBin,
        [
          path.join('scripts', 'tts_and_align.py'),
          '--storyboard', storyboardPath,
          '--out-audio', voiceoverPath,
          '--out-captions', captionsPath,
        ],
        rootDir
      );
      return;
    } catch (err) {
      lastErr = err;
    }
  }
  throw lastErr || new Error('Failed to execute Stage 3 Python TTS & alignment.');
}

async function main() {
  const rootDir = process.cwd();
  const opts = parseArgs(process.argv.slice(2));
  const tmpDir = path.join(rootDir, 'tmp');
  const exportDir = path.join(rootDir, 'export');

  await mkdir(tmpDir, { recursive: true });
  await mkdir(exportDir, { recursive: true });

  console.log(`[AutoShorts] Starting job=${opts.jobId} style=${opts.style} mode=${opts.mode}`);
  console.log(`[AutoShorts] Topic: "${opts.topic}"`);

  // Stage 1: Cloud Script & Storyboard Planner
  console.log('[Stage 1] Planning viral storyboard...');
  const initialPlan = await planScript({
    topic: opts.topic,
    style: opts.style,
    mode: opts.mode,
    rootDir,
  });
  const storyboardPath = path.join(tmpDir, 'storyboard.json');
  await writeFile(storyboardPath, JSON.stringify(initialPlan, null, 2), 'utf8');
  console.log(`[Stage 1] Planned ${initialPlan.scenes.length} scenes via ${initialPlan.plannerUsed}`);

  // Stage 2: Pluggable Visual Generator
  console.log('[Stage 2] Generating / mapping visuals...');
  const enrichedStoryboard = await generateVisuals({
    storyboard: initialPlan,
    jobId: opts.jobId,
    rootDir,
  });
  await writeFile(storyboardPath, JSON.stringify(enrichedStoryboard, null, 2), 'utf8');

  // Stage 3: Cloud Voiceover & Word Timestamps
  console.log('[Stage 3] Synthesizing TTS & aligning word timestamps...');
  const voiceoverPath = path.join(tmpDir, 'voiceover.wav');
  const captionsPath = path.join(tmpDir, 'captions.json');
  await runPythonStage3({ rootDir, storyboardPath, voiceoverPath, captionsPath });
  const captions = JSON.parse(await readFile(captionsPath, 'utf8'));

  // Stage 4: HyperFrames Composition + Audio Mastering + Final Mux
  console.log('[Stage 4] Building 1080x1920 HyperFrames composition...');
  const comp = await buildHyperframes({
    storyboard: enrichedStoryboard,
    captions,
    rootDir,
  });

  const masterAudioPath = path.join(tmpDir, 'master_audio.wav');
  console.log('[Stage 4] Synthesizing procedural cut SFX & normalizing to -14 LUFS...');
  await masterAudio({
    voiceoverPath,
    timedScenes: comp.timedScenes,
    outAudioPath: masterAudioPath,
    workDir: tmpDir,
  });

  const silentVideoPath = path.join(tmpDir, 'video_silent.mp4');
  console.log('[Stage 4] Running HyperFrames pre-render check...');
  await runHyperframesCheck(comp.indexPath, rootDir);

  console.log('[Stage 4] Rendering HyperFrames composition via headless Chromium...');
  await runCommand(
    'npx',
    [
      '--no-install',
      'hyperframes',
      'render',
      comp.indexPath,
      '--output',
      silentVideoPath,
      '--fps',
      '30',
      '--quiet',
    ],
    rootDir,
    { HYPERFRAMES_TELEMETRY: '0' }
  );

  const finalMp4Path = path.join(exportDir, `${opts.jobId}.mp4`);
  const finalMetaPath = path.join(exportDir, `${opts.jobId}.json`);
  console.log(`[Stage 4] Muxing final Short into ${path.relative(rootDir, finalMp4Path)}...`);
  await execFileAsync('ffmpeg', [
    '-y',
    '-i', silentVideoPath,
    '-i', masterAudioPath,
    '-map', '0:v:0',
    '-map', '1:a:0',
    '-c:v', 'libx264',
    '-preset', 'veryfast',
    '-crf', '18',
    '-pix_fmt', 'yuv420p',
    '-r', '30',
    '-c:a', 'aac',
    '-b:a', '192k',
    '-movflags', '+faststart',
    '-shortest',
    finalMp4Path,
  ]);

  // Stage 5: Deterministic QA Gate
  console.log('[Stage 5] Running ffprobe QA gate...');
  const qa = await probeAndValidateMp4(finalMp4Path);

  const metadata = {
    job_id: opts.jobId,
    topic: opts.topic,
    title: enrichedStoryboard.title,
    description: enrichedStoryboard.description,
    hashtags: enrichedStoryboard.hashtags,
    style: opts.style,
    mode: opts.mode,
    duration_seconds: qa.durationSeconds,
    resolution: qa.resolution,
    fps: qa.fps,
    created_at: new Date().toISOString(),
  };
  await writeFile(finalMetaPath, JSON.stringify(metadata, null, 2), 'utf8');

  console.log('[AutoShorts] Render complete & QA passed:', JSON.stringify(qa));
}

main().catch((err) => {
  console.error('[AutoShorts] Fatal pipeline error:', err?.message || err);
  process.exit(1);
});
