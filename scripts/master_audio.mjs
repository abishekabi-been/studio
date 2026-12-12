import { execFile } from 'node:child_process';
import { mkdir } from 'node:fs/promises';
import path from 'node:path';
import { promisify } from 'node:util';

const execFileAsync = promisify(execFile);

async function runFfmpeg(args) {
  await execFileAsync('ffmpeg', ['-y', ...args], { maxBuffer: 10 * 1024 * 1024 });
}

async function generateProceduralSfx(sfxDir) {
  await mkdir(sfxDir, { recursive: true });
  const whooshPath = path.join(sfxDir, 'whoosh.wav');
  const thudPath = path.join(sfxDir, 'thud.wav');
  const popPath = path.join(sfxDir, 'pop.wav');

  // Procedural whoosh (filtered pink noise swell)
  await runFfmpeg([
    '-f', 'lavfi',
    '-i', 'anoisesrc=d=0.28:c=pink:r=48000',
    '-af', 'bandpass=f=900:width_type=h:w=1200,afade=t=in:st=0:d=0.08,afade=t=out:st=0.10:d=0.18,volume=0.30',
    '-ac', '1',
    '-ar', '48000',
    whooshPath,
  ]);

  // Procedural thud (low-frequency impact pulse)
  await runFfmpeg([
    '-f', 'lavfi',
    '-i', 'sine=f=92:d=0.22:r=48000',
    '-af', 'lowpass=f=180,afade=t=in:st=0:d=0.01,afade=t=out:st=0.04:d=0.18,volume=0.45',
    '-ac', '1',
    '-ar', '48000',
    thudPath,
  ]);

  // Procedural pop (tight transient click)
  await runFfmpeg([
    '-f', 'lavfi',
    '-i', 'sine=f=680:d=0.09:r=48000',
    '-af', 'afade=t=in:st=0:d=0.005,afade=t=out:st=0.02:d=0.07,volume=0.28',
    '-ac', '1',
    '-ar', '48000',
    popPath,
  ]);

  return { whoosh: whooshPath, thud: thudPath, pop: popPath };
}

/**
 * Stage 4B: Synthesizes procedural cut SFX (`whoosh`, `thud`, `pop`), mixes
 * them under the voiceover at scene cuts, and normalizes to -14 LUFS.
 */
export async function masterAudio({
  voiceoverPath,
  timedScenes,
  outAudioPath,
  workDir,
}) {
  const sfxDir = path.join(workDir, 'sfx');
  const sfxFiles = await generateProceduralSfx(sfxDir);

  const cutEvents = timedScenes
    .slice(1)
    .map((s) => ({
      ms: Math.max(0, Math.round(s.start * 1000)),
      type: sfxFiles[s.sfx] ? s.sfx : 'whoosh',
    }));

  if (cutEvents.length === 0) {
    await runFfmpeg([
      '-i', voiceoverPath,
      '-af', 'aresample=48000,loudnorm=I=-14:TP=-1.5:LRA=11',
      '-ac', '2',
      '-ar', '48000',
      outAudioPath,
    ]);
    return;
  }

  const inputs = ['-i', voiceoverPath];
  const filterParts = ['[0:a]aresample=48000,aformat=channel_layouts=mono[vo]'];
  const mixLabels = ['[vo]'];

  cutEvents.forEach((evt, idx) => {
    const inputIndex = idx + 1;
    inputs.push('-i', sfxFiles[evt.type]);
    const label = `s${idx}`;
    filterParts.push(`[${inputIndex}:a]adelay=${evt.ms}|${evt.ms}[${label}]`);
    mixLabels.push(`[${label}]`);
  });

  filterParts.push(
    `${mixLabels.join('')}amix=inputs=${mixLabels.length}:duration=first:dropout_transition=0:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[out]`
  );

  await runFfmpeg([
    ...inputs,
    '-filter_complex', filterParts.join(';'),
    '-map', '[out]',
    '-ac', '2',
    '-ar', '48000',
    outAudioPath,
  ]);
}
