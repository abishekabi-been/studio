import { copyFile, mkdir, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';

const FLUX_KLEIN_MODEL = '@cf/black-forest-labs/flux-2-klein-4b';
const FLUX_SCHNELL_MODEL = '@cf/black-forest-labs/flux-1-schnell';

function computeSharedJobSeed(jobId) {
  let hash = 2166136261;
  const input = String(jobId || 'autoshorts-seed');
  for (let i = 0; i < input.length; i += 1) {
    hash ^= input.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  return Math.abs(hash % 2147483647) || 424242;
}

function decodeBase64Image(base64Payload) {
  const stripped = String(base64Payload || '').replace(/^data:image\/[a-zA-Z0-9+.-]+;base64,/, '');
  if (!stripped) {
    throw new Error('Empty base64 image payload from Workers AI.');
  }
  return Buffer.from(stripped, 'base64');
}

async function generateFluxKlein({ prompt, seed, accountId, token }) {
  const endpoint = `https://api.cloudflare.com/client/v4/accounts/${accountId}/ai/run/${FLUX_KLEIN_MODEL}`;
  const form = new FormData();
  form.append('prompt', prompt);
  form.append('width', '768');
  form.append('height', '1344');
  form.append('seed', String(seed));
  // Intentionally NO 'steps' field for flux-2-klein-4b multipart requests.

  const response = await fetch(endpoint, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
    },
    body: form,
  });

  if (!response.ok) {
    const errText = await response.text();
    throw new Error(`flux-2-klein-4b HTTP ${response.status}: ${errText.slice(0, 260)}`);
  }

  const data = await response.json();
  const base64 = data?.result?.image ?? data?.image;
  return decodeBase64Image(base64);
}

async function generateFluxSchnell({ prompt, seed, accountId, token }) {
  const endpoint = `https://api.cloudflare.com/client/v4/accounts/${accountId}/ai/run/${FLUX_SCHNELL_MODEL}`;
  const response = await fetch(endpoint, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      prompt,
      num_steps: 4,
      width: 768,
      height: 1344,
      seed,
    }),
  });

  if (!response.ok) {
    const errText = await response.text();
    throw new Error(`flux-1-schnell HTTP ${response.status}: ${errText.slice(0, 260)}`);
  }

  const data = await response.json();
  const base64 = data?.result?.image ?? data?.image;
  return decodeBase64Image(base64);
}

async function listCustomClips(rootDir) {
  try {
    const clipsDir = path.join(rootDir, 'clips');
    const files = await readdir(clipsDir);
    return files
      .filter((f) => f.toLowerCase().endsWith('.mp4'))
      .sort()
      .map((f) => path.join(clipsDir, f));
  } catch {
    return [];
  }
}

/**
 * Stage 2: Generates or maps per-scene visuals into `tmp/frames/` and returns
 * enriched scene asset descriptors for HyperFrames composition.
 */
export async function generateVisuals({ storyboard, jobId, rootDir = process.cwd() }) {
  const framesDir = path.join(rootDir, 'tmp', 'frames');
  await mkdir(framesDir, { recursive: true });

  const cfAccountId = (process.env.CF_ACCOUNT_ID || '').trim();
  const cfToken = (process.env.CF_AI_TOKEN || '').trim();
  const sharedJobSeed = computeSharedJobSeed(jobId);
  const customClips = await listCustomClips(rootDir);
  let clipCursor = 0;

  const enrichedScenes = [];

  for (const scene of storyboard.scenes) {
    const fullPrompt = `${scene.visualPrompt}, ${storyboard.visualStyleSuffix}`;

    if (scene.visualMode === 'custom-clip' && customClips.length > 0) {
      const srcClip = customClips[clipCursor % customClips.length];
      clipCursor += 1;
      const destClip = path.join(framesDir, `${scene.id}.mp4`);
      await copyFile(srcClip, destClip);
      enrichedScenes.push({
        ...scene,
        resolvedMode: 'custom-clip',
        assetPath: `frames/${scene.id}.mp4`,
        generatorUsed: path.basename(srcClip),
      });
      continue;
    }

    if (scene.visualMode === 'hyperframes-motion') {
      enrichedScenes.push({
        ...scene,
        resolvedMode: 'hyperframes-motion',
        assetPath: null,
        generatorUsed: 'hyperframes-motion-card',
      });
      continue;
    }

    // Default: flux-3d via Cloudflare Workers AI (flux-2-klein-4b -> flux-1-schnell -> motion fallback)
    if (!cfAccountId || !cfToken) {
      console.warn(`[Stage 2] CF credentials missing for ${scene.id}; falling back to hyperframes-motion card.`);
      enrichedScenes.push({
        ...scene,
        resolvedMode: 'hyperframes-motion',
        assetPath: null,
        generatorUsed: 'hyperframes-motion-fallback',
      });
      continue;
    }

    const outPath = path.join(framesDir, `${scene.id}.png`);
    let imageBuffer = null;
    let generatorUsed = FLUX_KLEIN_MODEL;

    try {
      imageBuffer = await generateFluxKlein({
        prompt: fullPrompt,
        seed: sharedJobSeed,
        accountId: cfAccountId,
        token: cfToken,
      });
    } catch (kleinErr) {
      console.warn(`[Stage 2] ${scene.id} flux-2-klein-4b failed (${kleinErr.message}); retrying with flux-1-schnell.`);
      try {
        imageBuffer = await generateFluxSchnell({
          prompt: fullPrompt,
          seed: sharedJobSeed,
          accountId: cfAccountId,
          token: cfToken,
        });
        generatorUsed = FLUX_SCHNELL_MODEL;
      } catch (schnellErr) {
        console.warn(
          `[Stage 2] ${scene.id} flux-1-schnell failed (${schnellErr.message}); falling back cleanly to hyperframes-motion card.`
        );
      }
    }

    if (imageBuffer) {
      await writeFile(outPath, imageBuffer);
      enrichedScenes.push({
        ...scene,
        resolvedMode: 'flux-3d',
        assetPath: `frames/${scene.id}.png`,
        generatorUsed,
      });
    } else {
      enrichedScenes.push({
        ...scene,
        resolvedMode: 'hyperframes-motion',
        assetPath: null,
        generatorUsed: 'hyperframes-motion-fallback',
      });
    }
  }

  return {
    ...storyboard,
    sharedJobSeed,
    scenes: enrichedScenes,
  };
}
