import { execFile } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { promisify } from 'node:util';
import { probeAndValidateMp4 } from './qa_probe.mjs';

const execFileAsync = promisify(execFile);

function parseArgs(argv) {
  const args = {
    episode: 'induction-magnet',
    silentVideo: '',
    outMp4: '',
    outJson: '',
  };
  for (let i = 0; i < argv.length; i += 1) {
    const t = argv[i];
    if (t === '--episode' && argv[i + 1]) args.episode = argv[++i];
    if (t === '--silent-video' && argv[i + 1]) args.silentVideo = argv[++i];
    if (t === '--out-mp4' && argv[i + 1]) args.outMp4 = argv[++i];
    if (t === '--out-json' && argv[i + 1]) args.outJson = argv[++i];
  }
  return args;
}

async function runFfmpeg(args) {
  await execFileAsync('ffmpeg', ['-y', ...args], { maxBuffer: 20 * 1024 * 1024 });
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

async function generateAmbientBed(outPath, durationSec) {
  const dur = Math.max(10, Number(durationSec) || 36).toFixed(2);
  await runFfmpeg([
    '-f', 'lavfi', '-i', `sine=f=110:d=${dur}:r=48000`,
    '-f', 'lavfi', '-i', `sine=f=165:d=${dur}:r=48000`,
    '-f', 'lavfi', '-i', `anoisesrc=d=${dur}:c=pink:r=48000`,
    '-filter_complex',
    '[0:a][1:a]amix=inputs=2:normalize=0,lowpass=f=240,volume=0.045[pad];[2:a]lowpass=f=260,volume=0.02[air];[pad][air]amix=inputs=2:normalize=0,afade=t=in:st=0:d=0.6[bed]',
    '-map', '[bed]', '-ac', '1', '-ar', '48000', outPath,
  ]);
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const epDir = path.join(process.cwd(), 'episodes', opts.episode);
  const audioDir = path.join(epDir, 'audio');
  const voPath = path.join(audioDir, 'vo.wav');
  const timeline = JSON.parse(await readFile(path.join(audioDir, 'timeline.json'), 'utf8'));

  const silentVideo = opts.silentVideo || path.join(epDir, 'silent.mp4');
  const outMp4 = opts.outMp4 || path.join(process.cwd(), 'export', `${opts.episode}.mp4`);
  const outJson = opts.outJson || path.join(process.cwd(), 'export', `${opts.episode}.json`);

  await mkdir(path.dirname(outMp4), { recursive: true });
  const sfxDir = path.join(audioDir, 'sfx');
  const sfxFiles = await generateSfxLibrary(sfxDir);
  const bedPath = path.join(audioDir, 'ambient_bed.wav');
  await generateAmbientBed(bedPath, timeline.duration);

  const masterAudioPath = path.join(audioDir, 'master_audio.wav');
  const sfxEvents = (timeline.sfx || []).filter((e) => sfxFiles[e.type]);

  // Mix voiceover + ducked ambient bed + timed cut SFX -> -14 LUFS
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

  // Upscale 720x1280 Three.js render cleanly to 1080x1920 30fps + mux mastered audio
  await runFfmpeg([
    '-i', silentVideo,
    '-i', masterAudioPath,
    '-map', '0:v:0',
    '-map', '1:a:0',
    '-vf', 'scale=1080:1920:flags=lanczos',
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

  const qa = await probeAndValidateMp4(outMp4);
  const metadata = {
    job_id: opts.episode,
    episode: opts.episode,
    engine: 'threejs-zach-d-films',
    tts_engine: timeline.ttsEngine,
    whisper_model: timeline.whisperModel,
    word_count: timeline.wordCount,
    caption_beats: timeline.captionBeats,
    duration_seconds: qa.durationSeconds,
    resolution: qa.resolution,
    fps: qa.fps,
    created_at: new Date().toISOString(),
  };
  await writeFile(outJson, JSON.stringify(metadata, null, 2), 'utf8');
  console.log('[Stage B] Mastered & QA PASSED:', JSON.stringify(qa));
}

main().catch((err) => {
  console.error('[Stage B] Audio master / mux error:', err?.message || err);
  process.exit(1);
});
