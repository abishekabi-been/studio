import { readdir } from 'node:fs/promises';
import path from 'node:path';
import { loadStyleSheet } from './styleLoader.mjs';

const ALLOWED_CAMERA_MOVES = ['zoom-in', 'zoom-out', 'pan-left', 'pan-right', 'impact-shake'];
const ALLOWED_SFX = ['whoosh', 'thud', 'pop'];
const ALLOWED_MODES = ['flux-3d', 'hyperframes-motion', 'custom-clip'];

function extractJsonObject(rawText) {
  const cleaned = String(rawText || '').trim();
  // Strip optional markdown code fences
  const fenceMatch = cleaned.match(/```(?:json)?\s*([\s\S]*?)```/i);
  const candidate = fenceMatch ? fenceMatch[1].trim() : cleaned;

  try {
    return JSON.parse(candidate);
  } catch {
    const start = candidate.indexOf('{');
    const end = candidate.lastIndexOf('}');
    if (start !== -1 && end > start) {
      return JSON.parse(candidate.slice(start, end + 1));
    }
    throw new Error('Planner response did not contain valid JSON.');
  }
}

function normalizeCameraMove(move, index) {
  if (ALLOWED_CAMERA_MOVES.includes(move)) return move;
  return ALLOWED_CAMERA_MOVES[index % ALLOWED_CAMERA_MOVES.length];
}

function normalizeSfx(sfx, index) {
  if (ALLOWED_SFX.includes(sfx)) return sfx;
  return ALLOWED_SFX[index % ALLOWED_SFX.length];
}

function normalizeVisualMode(requestedMode, sceneMode, hasCustomClips) {
  if (requestedMode === 'hyperframes-motion') return 'hyperframes-motion';
  if (requestedMode === 'flux-3d') {
    return sceneMode === 'custom-clip' && hasCustomClips ? 'custom-clip' : 'flux-3d';
  }
  // hybrid mode allows mixing flux-3d, hyperframes-motion, and custom-clip
  if (ALLOWED_MODES.includes(sceneMode)) {
    if (sceneMode === 'custom-clip' && !hasCustomClips) return 'hyperframes-motion';
    return sceneMode;
  }
  return 'flux-3d';
}

function validateAndNormalizePlan(plan, { topic, styleName, mode, customClips }) {
  if (!plan || typeof plan !== 'object' || !Array.isArray(plan.scenes)) {
    throw new Error('Storyboard JSON missing required scenes array.');
  }

  let scenes = plan.scenes.slice(0, 12);
  while (scenes.length < 10 && scenes.length > 0) {
    const template = scenes[scenes.length - 1];
    scenes.push({
      ...template,
      id: scenes.length + 1,
      narration: template.narration,
      visualPrompt: `${template.visualPrompt}, dramatic close-up angle`,
    });
  }
  if (scenes.length < 10) {
    throw new Error(`Expected 10-12 scenes from planner, received ${scenes.length}.`);
  }

  const normalizedScenes = scenes.map((scene, idx) => {
    const num = idx + 1;
    const narration = String(scene.narration || '').trim();
    const visualPrompt = String(scene.visualPrompt || scene.visual_prompt || '').trim();
    const highlightText = String(scene.highlightText || scene.highlight_text || '')
      .trim()
      .split(/\s+/)
      .slice(0, 4)
      .join(' ');

    if (!narration || !visualPrompt) {
      throw new Error(`Scene ${num} missing narration or visualPrompt.`);
    }

    return {
      id: `scene-${String(num).padStart(2, '0')}`,
      index: num,
      narration,
      visualPrompt,
      visualMode: normalizeVisualMode(mode, scene.visualMode || scene.visual_mode, customClips.length > 0),
      cameraMove: normalizeCameraMove(scene.cameraMove || scene.camera_move, idx),
      sfx: normalizeSfx(scene.sfx, idx),
      highlightText: highlightText || narration.split(/\s+/).slice(0, 3).join(' ').toUpperCase(),
    };
  });

  const hashtags = Array.isArray(plan.hashtags)
    ? plan.hashtags.map((h) => (String(h).startsWith('#') ? String(h) : `#${String(h).replace(/^#+/, '')}`)).slice(0, 8)
    : ['#shorts', '#science', '#explained'];

  return {
    topic,
    style: styleName,
    mode,
    title: String(plan.title || topic).trim().slice(0, 100),
    description: String(plan.description || `What actually happens: ${topic}`).trim(),
    hashtags,
    hook: String(plan.hook || normalizedScenes[0].narration).trim(),
    scenes: normalizedScenes,
  };
}

function buildPlannerPrompts({ topic, styleSheet, mode, customClips }) {
  const modeGuidance =
    mode === 'hyperframes-motion'
      ? 'Set visualMode to "hyperframes-motion" for every scene and make visualPrompt describe a crisp animated 3D/SVG infographic diagram.'
      : mode === 'hybrid'
        ? `Mix "flux-3d" (primary 3D cutaways) and "hyperframes-motion" (data/callout cutaways)${
            customClips.length > 0 ? ', plus "custom-clip" where stock footage fits' : ''
          }.`
        : 'Set visualMode to "flux-3d" for every scene.';

  const systemPrompt = [
    'You are an elite YouTube Shorts viral science/engineering director specializing in @zackdfilms-style rapid cause-and-effect storytelling.',
    'Follow the attached Master Style Sheet strictly.',
    'Return ONLY a single valid JSON object (no markdown prose) with this exact schema:',
    '{',
    '  "title": "catchy <= 70 char title",',
    '  "description": "1-2 sentence YouTube Shorts description",',
    '  "hashtags": ["#shorts", "#science", "..."],',
    '  "hook": "the punchy opening 2-second hook line",',
    '  "scenes": [',
    '    {',
    '      "id": 1,',
    '      "narration": "7-10 punchy spoken words per scene (~3.0-3.8s each)",',
    '      "visualPrompt": "concrete 3D cutaway scene description without text overlays",',
    '      "visualMode": "flux-3d | hyperframes-motion | custom-clip",',
    '      "cameraMove": "zoom-in | zoom-out | pan-left | pan-right | impact-shake",',
    '      "sfx": "whoosh | thud | pop",',
    '      "highlightText": "2-3 WORD UPPERCASE PUNCH"',
    '    }',
    '  ]',
    '}',
    'Hard constraints:',
    '- Produce between 10 and 12 scenes (target 11 scenes).',
    '- Scene 1 MUST start mid-action immediately with zero greetings ("Hey guys", "Did you know", etc.).',
    '- Each of the 10-12 scenes MUST contain 7-10 punchy spoken words (80-110 words total across all scenes, targeting ~35-48 seconds of narration at 1.08x speed so the short stays well below 59s).',
    `- ${modeGuidance}`,
  ].join('\n');

  const userPrompt = [
    `Topic: ${topic}`,
    `Render Mode: ${mode}`,
    customClips.length > 0 ? `Available custom clips in clips/: ${customClips.join(', ')}` : 'Available custom clips: none',
    '',
    '=== MASTER STYLE SHEET ===',
    styleSheet.markdown,
  ].join('\n');

  return { systemPrompt, userPrompt };
}

async function callGeminiPlanner({ systemPrompt, userPrompt, apiKey }) {
  const model = process.env.GEMINI_MODEL || 'gemini-3.5-flash-lite';
  const endpoint = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`;

  const response = await fetch(endpoint, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'x-goog-api-key': apiKey,
    },
    body: JSON.stringify({
      systemInstruction: {
        parts: [{ text: systemPrompt }],
      },
      contents: [
        {
          role: 'user',
          parts: [{ text: userPrompt }],
        },
      ],
      generationConfig: {
        temperature: 0.7,
        responseMimeType: 'application/json',
      },
    }),
  });

  if (!response.ok) {
    const errText = await response.text();
    throw new Error(`Gemini API HTTP ${response.status}: ${errText.slice(0, 300)}`);
  }

  const data = await response.json();
  const text = data?.candidates?.[0]?.content?.parts?.map((p) => p.text || '').join('\n');
  if (!text) {
    throw new Error('Gemini API returned empty candidate text.');
  }
  return extractJsonObject(text);
}

async function callCloudflareLlamaPlanner({ systemPrompt, userPrompt, accountId, token }) {
  const models = [
    '@cf/meta/llama-3.3-70b-instruct-fp8-fast',
    '@cf/meta/llama-3.1-8b-instruct',
  ];

  let lastErr = null;
  for (const model of models) {
    try {
      const endpoint = `https://api.cloudflare.com/client/v4/accounts/${accountId}/ai/run/${model}`;
      const response = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          messages: [
            { role: 'system', content: systemPrompt },
            { role: 'user', content: userPrompt },
          ],
          max_tokens: 3072,
          temperature: 0.65,
        }),
      });

      if (!response.ok) {
        const errText = await response.text();
        throw new Error(`Cloudflare AI (${model}) HTTP ${response.status}: ${errText.slice(0, 300)}`);
      }

      const data = await response.json();
      const raw = data?.result?.response ?? data?.result?.choices?.[0]?.message?.content;
      const parsed = typeof raw === 'object' && raw !== null ? raw : extractJsonObject(raw);
      return { parsed, model };
    } catch (err) {
      lastErr = err;
      console.warn(`[Stage 1] Fallback model ${model} failed: ${err.message}`);
    }
  }

  throw lastErr || new Error('All Cloudflare Workers AI planner models failed.');
}

async function listCustomClips(rootDir) {
  try {
    const entries = await readdir(path.join(rootDir, 'clips'));
    return entries.filter((f) => f.toLowerCase().endsWith('.mp4')).sort();
  } catch {
    return [];
  }
}

/**
 * Stage 1: Plans the viral cause-and-effect storyboard using Gemini Free Tier
 * with automatic fallback to Cloudflare Workers AI Llama models.
 */
export async function planScript({ topic, style = 'zackdfilms-3d', mode = 'flux-3d', rootDir = process.cwd() }) {
  const styleSheet = await loadStyleSheet(style, rootDir);
  const customClips = await listCustomClips(rootDir);
  const { systemPrompt, userPrompt } = buildPlannerPrompts({ topic, styleSheet, mode, customClips });

  const geminiKey = (process.env.GEMINI_API_KEY || '').trim();
  const cfAccountId = (process.env.CF_ACCOUNT_ID || '').trim();
  const cfToken = (process.env.CF_AI_TOKEN || '').trim();

  let rawPlan = null;
  let plannerUsed = null;

  if (geminiKey) {
    try {
      rawPlan = await callGeminiPlanner({ systemPrompt, userPrompt, apiKey: geminiKey });
      plannerUsed = `gemini:${process.env.GEMINI_MODEL || 'gemini-3.5-flash-lite'}`;
    } catch (err) {
      console.warn(`[Stage 1] Gemini planner unavailable (${err.message}); falling back to Cloudflare Workers AI.`);
    }
  } else {
    console.warn('[Stage 1] GEMINI_API_KEY not set; using Cloudflare Workers AI fallback planner.');
  }

  if (!rawPlan && cfAccountId && cfToken) {
    const cfResult = await callCloudflareLlamaPlanner({
      systemPrompt,
      userPrompt,
      accountId: cfAccountId,
      token: cfToken,
    });
    rawPlan = cfResult.parsed;
    plannerUsed = `cloudflare:${cfResult.model}`;
  }

  if (!rawPlan) {
    throw new Error(
      'Stage 1 failed: neither Gemini (GEMINI_API_KEY) nor Cloudflare Workers AI (CF_ACCOUNT_ID + CF_AI_TOKEN) succeeded.'
    );
  }

  const normalized = validateAndNormalizePlan(rawPlan, {
    topic,
    styleName: styleSheet.name,
    mode,
    customClips,
  });

  return {
    ...normalized,
    plannerUsed,
    stylePalette: styleSheet.palette,
    visualStyleSuffix: styleSheet.visualStyleSuffix,
  };
}
