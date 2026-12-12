import { execFile } from 'node:child_process';
import { pathToFileURL } from 'node:url';
import { promisify } from 'node:util';

const execFileAsync = promisify(execFile);

function parseFps(rateStr) {
  if (!rateStr) return 0;
  if (rateStr.includes('/')) {
    const [num, den] = rateStr.split('/').map(Number);
    return den ? num / den : 0;
  }
  return Number(rateStr) || 0;
}

/**
 * Stage 5: Runs ffprobe on the final MP4 and enforces strict YouTube Shorts QA bounds.
 */
export async function probeAndValidateMp4(mp4Path, { maxDuration = 59 } = {}) {
  const { stdout } = await execFileAsync('ffprobe', [
    '-v', 'error',
    '-show_entries', 'format=duration:stream=codec_type,width,height,r_frame_rate,avg_frame_rate',
    '-of', 'json',
    mp4Path,
  ]);

  const probe = JSON.parse(stdout);
  const streams = Array.isArray(probe.streams) ? probe.streams : [];
  const videoStream = streams.find((s) => s.codec_type === 'video');
  const audioStream = streams.find((s) => s.codec_type === 'audio');
  const duration = Number(probe?.format?.duration || 0);

  const failures = [];
  if (!videoStream) {
    failures.push('Missing video stream');
  } else {
    if (videoStream.width !== 1080 || videoStream.height !== 1920) {
      failures.push(`Invalid resolution ${videoStream.width}x${videoStream.height} (expected 1080x1920)`);
    }
    const fps = parseFps(videoStream.avg_frame_rate || videoStream.r_frame_rate);
    if (fps < 29 || fps > 31) {
      failures.push(`Invalid FPS ${fps.toFixed(2)} (expected ~30)`);
    }
  }

  if (!audioStream) {
    failures.push('Missing audio stream');
  }

  if (!Number.isFinite(duration) || duration < 15 || duration > maxDuration) {
    failures.push(`Duration ${duration.toFixed(2)}s outside Shorts QA window (15s-${maxDuration}s)`);
  }

  const result = {
    file: mp4Path,
    resolution: videoStream ? `${videoStream.width}x${videoStream.height}` : 'none',
    fps: videoStream ? Number(parseFps(videoStream.avg_frame_rate || videoStream.r_frame_rate).toFixed(2)) : 0,
    hasAudio: Boolean(audioStream),
    durationSeconds: Number(duration.toFixed(3)),
    passed: failures.length === 0,
    failures,
  };

  if (!result.passed) {
    throw new Error(`QA Gate FAILED for ${mp4Path}: ${failures.join('; ')}`);
  }

  return result;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const fileIdx = process.argv.indexOf('--file');
  const maxIdx = process.argv.indexOf('--max-duration');
  const target = fileIdx !== -1 ? process.argv[fileIdx + 1] : process.argv[2];
  const maxDuration = maxIdx !== -1 ? Number(process.argv[maxIdx + 1]) || 59 : 59;
  if (!target) {
    console.error('Usage: node scripts/qa_probe.mjs --file export/<job_id>.mp4 [--max-duration 59|178]');
    process.exit(1);
  }
  const summary = await probeAndValidateMp4(target, { maxDuration });
  console.log('[Stage 5] QA PASSED:', JSON.stringify(summary));
}
