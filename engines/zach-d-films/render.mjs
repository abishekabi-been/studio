// Usage:
//   node render.mjs stills 0.5,3,7.2 out_dir [--episode induction-magnet]
//   node render.mjs shots tmp/shots tmp/stills [fps] [--episode induction-magnet]
//   node render.mjs video out.mp4 [fps] [from] [to] [--episode induction-magnet]
import { chromium } from 'playwright';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ENGINE_DIR = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(ENGINE_DIR, '..', '..');

const rawArgs = process.argv.slice(2);
let episode = process.env.EPISODE || '';
let shardIdx = 0;
let shardsTotal = 1;
const posArgs = [];
for (let i = 0; i < rawArgs.length; i += 1) {
  if (rawArgs[i] === '--episode' && rawArgs[i + 1]) {
    episode = rawArgs[i + 1];
    i += 1;
  } else if (rawArgs[i].startsWith('--episode=')) {
    episode = rawArgs[i].slice('--episode='.length);
  } else if (rawArgs[i] === '--shard' && rawArgs[i + 1]) {
    shardIdx = Number(rawArgs[++i]) || 0;
  } else if (rawArgs[i] === '--shards' && rawArgs[i + 1]) {
    shardsTotal = Math.max(1, Number(rawArgs[++i]) || 1);
  } else {
    posArgs.push(rawArgs[i]);
  }
}

const types = {
  '.html': 'text/html',
  '.js': 'text/javascript',
  '.mjs': 'text/javascript',
  '.woff2': 'font/woff2',
  '.m4a': 'audio/mp4',
  '.json': 'application/json',
};

const server = http.createServer((req, res) => {
  let reqPath;
  try {
    reqPath = path.posix.normalize('/' + decodeURIComponent(req.url.split('?')[0]));
  } catch {
    res.writeHead(400);
    res.end();
    return;
  }
  const resolved = path.resolve(REPO_ROOT, '.' + reqPath);
  if (resolved.includes('\0') || (resolved !== REPO_ROOT && !resolved.startsWith(REPO_ROOT + path.sep))) {
    res.writeHead(403);
    res.end();
    return;
  }
  fs.readFile(resolved, (err, data) => {
    if (err) {
      res.writeHead(404);
      res.end();
      return;
    }
    res.writeHead(200, { 'content-type': types[path.extname(resolved)] || 'application/octet-stream' });
    res.end(data);
  });
}).listen(0, '127.0.0.1');

if (!server.listening) {
  await new Promise((ok, fail) => {
    server.once('listening', ok);
    server.once('error', fail);
  });
}
const port = server.address().port;

const useSwiftshader = process.env.GL === 'swiftshader' || process.env.CI === 'true';
const GL = useSwiftshader
  ? [
      '--use-gl=angle',
      '--use-angle=swiftshader',
      '--enable-unsafe-swiftshader',
      '--enable-webgl',
      '--no-sandbox',
      '--disable-setuid-sandbox',
      '--disable-dev-shm-usage',
    ]
  : ['--enable-gpu'];
const BR = process.env.ANIM_BROWSER || (process.platform === 'win32' ? 'chrome' : 'bundled');
const launch = (br) =>
  chromium.launch({
    ...(br === 'bundled' ? {} : { channel: br }),
    args: [...GL, '--ignore-gpu-blocklist'],
  });

const browser = await launch(BR).catch((e) => {
  if (process.env.ANIM_BROWSER || BR === 'bundled') throw e;
  console.log(`[render] could not start ${BR}; using Playwright's Chromium`);
  return launch('bundled');
});

const page = await browser.newPage({ viewport: { width: 720, height: 1280 }, deviceScaleFactor: 1 });
const fatalErrors = [];
page.on('console', (m) => {
  if (m.type() === 'error' || m.type() === 'warning') console.log('[page]', m.text());
});
page.on('pageerror', (e) => {
  fatalErrors.push(e.message);
  console.error('[pageerror]', e.message);
});
page.on('requestfailed', (req) => {
  const msg = `${req.url()} -> ${req.failure()?.errorText || 'failed'}`;
  fatalErrors.push(msg);
  console.error('[requestfailed]', msg);
});

const [mode, a, b, c, d] = posArgs;
const nocapParam = mode === 'shots' ? '&nocap=1' : '';
const url = `http://127.0.0.1:${port}/engines/zach-d-films/index.html?render=1${nocapParam}${
  episode ? `&episode=${encodeURIComponent(episode)}` : ''
}`;
await page.goto(url, { waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => Boolean(window.renderAt && window.ready), { timeout: 20000 }).catch((err) => {
  const detail = fatalErrors.length ? ` | Page errors: ${fatalErrors.join(' ; ')}` : '';
  throw new Error(`${err.message}${detail}`);
});
await page.evaluate(() => window.ready);
const glInfo = await page.evaluate(() => {
  const cv = document.querySelector('canvas');
  const gl = cv && (cv.getContext('webgl2') || cv.getContext('webgl'));
  if (!gl) return 'no-webgl-context';
  const dbg = gl.getExtension('WEBGL_debug_renderer_info');
  return dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
});
console.log('[render] WebGL renderer:', glInfo);

const shotPng = () => page.screenshot({ clip: { x: 0, y: 0, width: 720, height: 1280 }, type: 'png' });
const shotJpeg = () => page.screenshot({ clip: { x: 0, y: 0, width: 720, height: 1280 }, type: 'jpeg', quality: 92 });

async function renderRangeToMp4(outMp4, fps, fromSec, toSec, label) {
  const n0 = Math.round(fromSec * fps);
  const n1 = Math.max(n0 + 1, Math.floor(toSec * fps));
  const totalFrames = Math.max(1, n1 - n0);
  fs.mkdirSync(path.dirname(path.resolve(outMp4)), { recursive: true });
  const ff = spawn(
    'ffmpeg',
    [
      '-y', '-v', 'error',
      '-f', 'image2pipe',
      '-framerate', String(fps),
      '-c:v', 'mjpeg',
      '-i', '-',
      '-c:v', 'libx264',
      '-preset', 'veryfast',
      '-crf', '16',
      '-pix_fmt', 'yuv420p',
      outMp4,
    ],
    { stdio: ['pipe', 'inherit', 'inherit'] }
  );

  const T0 = Date.now();
  for (let n = n0; n < n1; n += 1) {
    await page.evaluate((val) => window.renderAt(val), n / fps);
    const buf = await shotJpeg();
    if (!ff.stdin.write(buf)) await new Promise((r) => ff.stdin.once('drain', r));
    const done = n - n0 + 1;
    if (done % 100 === 0 || n === n1 - 1) {
      const elapsedSec = ((Date.now() - T0) / 1000).toFixed(1);
      const msPerFrame = ((Date.now() - T0) / done).toFixed(0);
      console.log(`[${label}] Rendered ${done}/${totalFrames} frames (${elapsedSec}s elapsed, ${msPerFrame} ms/frame)`);
    }
  }
  ff.stdin.end();
  const exitCode = await new Promise((r) => ff.on('close', r));
  if (exitCode !== 0) {
    throw new Error(`ffmpeg exited with code ${exitCode}`);
  }
}

if (mode === 'stills') {
  fs.mkdirSync(b, { recursive: true });
  const dur = await page.evaluate(() => window.DURATION);
  const times = a === 'auto'
    ? [0.05, 0.2, 0.36, 0.54, 0.74, 0.92].map((f) => Number((dur * f).toFixed(2)))
    : a.split(',').map(Number);
  for (const t of times) {
    const t0 = Date.now();
    await page.evaluate((val) => window.renderAt(val), t);
    const stamp = t.toFixed(2).padStart(6, '0');
    fs.writeFileSync(path.join(b, `t_${stamp}.png`), await shotPng());
    console.log('still', t.toFixed(2), `${Date.now() - t0} ms`);
  }
} else if (mode === 'shots' || mode === 'shots-stills') {
  const stillsOnly = mode === 'shots-stills';
  const shotsDir = stillsOnly ? '' : a;
  const stillsDir = stillsOnly ? a : b;
  const fps = Number((stillsOnly ? b : c) || 24);
  if (shotsDir) fs.mkdirSync(shotsDir, { recursive: true });
  fs.mkdirSync(stillsDir, { recursive: true });
  const meta = await page.evaluate(() => window.SHOTS_META || []);
  for (let i = 0; i < meta.length; i += 1) {
    if (!stillsOnly && i % shardsTotal !== shardIdx) continue;
    const m = meta[i];
    const overridePath = episode
      ? path.join(REPO_ROOT, 'episodes', episode, 'clips', `${m.id}.mp4`)
      : '';
    if (!stillsOnly && overridePath && fs.existsSync(overridePath)) {
      console.log(`[threejs] Skipping ${m.id} (Tier 2 clip override present)`);
      continue;
    }
    const midT = m.start + (m.end - m.start) * 0.55;
    await page.evaluate((val) => window.renderAt(val), midT);
    fs.writeFileSync(path.join(stillsDir, `${m.id}.png`), await shotPng());
    if (!stillsOnly) {
      await renderRangeToMp4(path.join(shotsDir, `${m.id}.mp4`), fps, m.start, m.end, m.id);
    }
  }
} else {
  const fps = Number(b || 24);
  const dur = await page.evaluate(() => window.DURATION);
  const from = Number(c || 0);
  const to = Math.min(Number(d || dur), dur);
  await renderRangeToMp4(a, fps, from, to, 'Stage B2');
}

await browser.close();
server.close();
