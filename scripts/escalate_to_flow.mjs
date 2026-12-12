#!/usr/bin/env node
/**
 * Tier 2 Escalation Pack Generator (`scripts/escalate_to_flow.mjs`)
 * Reads `export/<episode>-critic.json`, `episodes/<episode>/script.json`,
 * `episodes/<episode>/audio/timeline.json`, and `styles/zackdfilms-3d.md`.
 * Generates:
 *   - `export/<episode>-escalation.json`
 *   - `export/<episode>-flow-prompts.md` (ready-to-paste Google Flow / Veo prompts)
 */

import { existsSync } from 'node:fs';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';

function parseArgs(argv) {
  const opts = {
    episode: 'induction-magnet',
    critic: '',
    outJson: '',
    outMd: '',
  };
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === '--episode' && argv[i + 1]) opts.episode = argv[++i];
    else if (a === '--critic' && argv[i + 1]) opts.critic = argv[++i];
    else if (a === '--out-json' && argv[i + 1]) opts.outJson = argv[++i];
    else if (a === '--out-md' && argv[i + 1]) opts.outMd = argv[++i];
  }
  if (!opts.critic) opts.critic = path.join('export', `${opts.episode}-critic.json`);
  if (!opts.outJson) opts.outJson = path.join('export', `${opts.episode}-escalation.json`);
  if (!opts.outMd) opts.outMd = path.join('export', `${opts.episode}-flow-prompts.md`);
  return opts;
}

function buildFlowPrompt({ shotId, narration, targetDuration, defects, suggestedFix }) {
  const durRounded = Math.max(2, Math.min(8, Math.round(targetDuration)));
  return [
    `Vertical 9:16 stylized 3D scientific cutaway animation (@zackdfilms studio look), ${durRounded}s continuous smooth camera push-in.`,
    `Bright studio sky blue gradient backdrop (#59B8FF to #8ED6FF), clean softbox key lighting with subtle cool rim light and grounded table contact shadows.`,
    `Scene depicts literally: "${narration}".`,
    `Tactile PBR materials (brushed cast iron, warm oak wood grain, glossy ceramic glass, glowing cyan electromagnetic rings, crisp subsurface skin if character appears).`,
    defects?.length ? `Fix specifically compared to Tier 1 render: ${defects.join('; ')}.` : '',
    suggestedFix ? `Art direction note: ${suggestedFix}.` : '',
    `Keep upper-center framing clear of the lower-third 22% caption zone. Zero baked-in text, zero subtitles, zero watermarks, 30fps smooth cinematic 3D.`,
  ]
    .filter(Boolean)
    .join(' ');
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const rootDir = process.cwd();
  const epDir = path.join(rootDir, 'episodes', opts.episode);
  const criticPath = path.resolve(rootDir, opts.critic);

  if (!existsSync(criticPath)) {
    console.log(`[Escalation] No critic report at ${opts.critic}; skipping.`);
    return;
  }

  const critic = JSON.parse(await readFile(criticPath, 'utf8'));
  const threshold = Number(critic.threshold || 8.5);
  const failing = (critic.shots || []).filter(
    (s) => Number(s.score) < threshold || s.verdict !== 'PASS'
  );

  if (failing.length === 0) {
    console.log('[Escalation] All shots passed Visual Critic >= 8.5/10! No Tier 2 escalation needed.');
    return;
  }

  let sentences = [];
  try {
    sentences = JSON.parse(await readFile(path.join(epDir, 'script.json'), 'utf8'));
  } catch {
    sentences = [];
  }

  let timelineShots = [];
  try {
    const tl = JSON.parse(await readFile(path.join(epDir, 'audio', 'timeline.json'), 'utf8'));
    timelineShots = tl.shots || [];
  } catch {
    timelineShots = [];
  }

  const escalatedEntries = failing.map((f) => {
    const idxMatch = String(f.shot_id).match(/(\d+)/);
    const idx = idxMatch ? Number(idxMatch[1]) - 1 : 0;
    const tInfo = timelineShots[idx];
    const targetDuration = tInfo
      ? Number((Number(tInfo.end) - Number(tInfo.start)).toFixed(2))
      : 3.5;
    const narration = sentences[idx] || '';
    const prompt = buildFlowPrompt({
      shotId: f.shot_id,
      narration,
      targetDuration,
      defects: f.defects,
      suggestedFix: f.suggested_fix,
    });

    return {
      shot_id: f.shot_id,
      score: f.score,
      verdict: f.verdict,
      target_duration_seconds: targetDuration,
      narration,
      defects: f.defects || [],
      suggested_fix: f.suggested_fix || '',
      drop_in_path: `episodes/${opts.episode}/clips/${f.shot_id}.mp4`,
      google_flow_prompt: prompt,
    };
  });

  const outJsonPath = path.resolve(rootDir, opts.outJson);
  const outMdPath = path.resolve(rootDir, opts.outMd);
  await mkdir(path.dirname(outJsonPath), { recursive: true });

  await writeFile(
    outJsonPath,
    JSON.stringify(
      {
        episode: opts.episode,
        threshold,
        escalated_count: escalatedEntries.length,
        shots: escalatedEntries,
        created_at: new Date().toISOString(),
      },
      null,
      2
    ),
    'utf8'
  );

  const mdLines = [
    `# Tier 2 Google Flow / Veo Escalation Pack — \`${opts.episode}\``,
    '',
    `Visual Critic flagged **${escalatedEntries.length}** shot(s) below **${threshold}/10**.`,
    'Generate each clip below in **Google Flow / Veo (9:16 portrait)** using your Google AI Pro subscription,',
    `save it to the exact drop-in path under \`episodes/${opts.episode}/clips/\`, push to \`main\`, and re-run **Render 3D Episode**.`,
    'The hybrid assembler will automatically swap only these shots while preserving all passing Tier 1 3D shots and exact Kokoro/Whisper caption sync.',
    '',
  ];

  for (const item of escalatedEntries) {
    mdLines.push(`## ${item.shot_id} (Score: ${item.score}/10 — \`${item.verdict}\`)`);
    mdLines.push(`- **Target Duration:** \`${item.target_duration_seconds}s\``);
    mdLines.push(`- **Spoken Narration:** "${item.narration}"`);
    if (item.defects.length) {
      mdLines.push(`- **Critic Defects:** ${item.defects.join('; ')}`);
    }
    mdLines.push(`- **Drop-In Path:** \`${item.drop_in_path}\``);
    mdLines.push('');
    mdLines.push('```text');
    mdLines.push(item.google_flow_prompt);
    mdLines.push('```');
    mdLines.push('');
  }

  await writeFile(outMdPath, mdLines.join('\n'), 'utf8');
  console.log(`[Escalation] Generated ${opts.outJson} and ${opts.outMd} for ${escalatedEntries.length} shot(s).`);
}

main().catch((err) => {
  console.error('[Escalation] Fatal error:', err?.message || err);
  process.exit(1);
});
