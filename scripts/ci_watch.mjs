#!/usr/bin/env node
/**
 * Zero-dependency GitHub Actions trigger, watcher, artifact downloader & log fetcher.
 * Token is resolved strictly in memory via GITHUB_TOKEN / GH_TOKEN or `git credential fill`
 * and is NEVER printed or written to disk.
 */

import { execFileSync } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';

function parseArgs(argv) {
  const opts = {
    repo: 'abishekaruchamy-oss/autoshorts-studio',
    workflow: 'render-3d-episode.yml',
    ref: 'main',
    pollSeconds: 15,
    wait: false,
    trigger: false,
    episode: 'induction-magnet',
    style: 'auto',
    engine: 'hybrid-auto',
    strictCritic: 'true',
    downloadDir: '',
  };
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === '--repo' && argv[i + 1]) opts.repo = argv[++i];
    else if (a === '--workflow' && argv[i + 1]) opts.workflow = argv[++i];
    else if (a === '--ref' && argv[i + 1]) opts.ref = argv[++i];
    else if (a === '--poll' && argv[i + 1]) opts.pollSeconds = Math.max(5, Number(argv[++i]) || 15);
    else if (a === '--episode' && argv[i + 1]) opts.episode = argv[++i];
    else if (a === '--style' && argv[i + 1]) opts.style = argv[++i];
    else if (a === '--engine' && argv[i + 1]) opts.engine = argv[++i];
    else if (a === '--strict-critic' && argv[i + 1]) opts.strictCritic = argv[++i];
    else if (a === '--download-dir' && argv[i + 1]) opts.downloadDir = argv[++i];
    else if (a === '--wait') opts.wait = true;
    else if (a === '--trigger') opts.trigger = true;
  }
  return opts;
}

function resolveGitHubTokenInMemory() {
  const envTok = (process.env.GITHUB_TOKEN || process.env.GH_TOKEN || '').trim();
  if (envTok) return envTok;
  try {
    const out = execFileSync('git', ['credential', 'fill'], {
      input: 'protocol=https\nhost=github.com\n\n',
      encoding: 'utf8',
      stdio: ['pipe', 'pipe', 'ignore'],
    });
    const match = out.match(/^password=(.+)$/m);
    return match ? match[1].trim() : '';
  } catch {
    return '';
  }
}

function buildHeaders(token) {
  const headers = {
    'User-Agent': 'autoshorts-ci-watch',
    Accept: 'application/vnd.github+json',
  };
  if (token) headers.Authorization = `Bearer ${token}`;
  return headers;
}

async function fetchJson(url, headers) {
  const res = await fetch(url, { headers });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`HTTP ${res.status} from ${url}: ${body.slice(0, 200)}`);
  }
  return res.json();
}

async function triggerWorkflow(opts, headers) {
  if (!headers.Authorization) {
    throw new Error('Cannot trigger workflow: no GitHub token available in env or git credential store.');
  }
  const url = `https://api.github.com/repos/${opts.repo}/actions/workflows/${opts.workflow}/dispatches`;
  const inputs =
    opts.workflow === 'render-3d-episode.yml'
      ? {
          episode: opts.episode,
          style: opts.style,
          engine: opts.engine,
          strict_critic: opts.strictCritic,
        }
      : {};
  const res = await fetch(url, {
    method: 'POST',
    headers: { ...headers, 'Content-Type': 'application/json' },
    body: JSON.stringify({ ref: opts.ref, inputs }),
  });
  if (!res.ok) {
    throw new Error(`Dispatch failed HTTP ${res.status}: ${(await res.text()).slice(0, 240)}`);
  }
  console.log(`[ci_watch] Dispatched ${opts.workflow} on ${opts.ref} (episode=${opts.episode}, style=${opts.style}, engine=${opts.engine}).`);
  await new Promise((r) => setTimeout(r, 4000));
}

async function summarizeJobsAndLogs(opts, run, headers) {
  const jobsData = await fetchJson(run.jobs_url, headers);
  for (const job of jobsData.jobs || []) {
    const started = job.started_at ? new Date(job.started_at).getTime() : 0;
    const ended = job.completed_at ? new Date(job.completed_at).getTime() : 0;
    const durSec = started && ended ? `${((ended - started) / 1000).toFixed(1)}s` : 'n/a';
    console.log(`[ci_watch] Job "${job.name}" (${job.id}) -> ${job.conclusion || job.status} (${durSec})`);
    for (const step of job.steps || []) {
      if (step.conclusion === 'failure') {
        console.log(`  FAILED STEP #${step.number}: ${step.name}`);
      }
    }
    if (job.conclusion === 'failure') {
      const logUrl = `https://api.github.com/repos/${opts.repo}/actions/jobs/${job.id}/logs`;
      const res = await fetch(logUrl, { headers, redirect: 'follow' });
      if (!res.ok) {
        console.log(`[ci_watch] Log download returned HTTP ${res.status}.`);
        continue;
      }
      const text = await res.text();
      const tail = text.split(/\r?\n/).slice(-140).join('\n');
      console.log(`\n--- Tail of logs for job ${job.id} ---\n${tail}`);
    }
  }
}

async function downloadArtifacts(opts, run, headers) {
  const arts = await fetchJson(run.artifacts_url, headers);
  for (const art of arts.artifacts || []) {
    console.log(`[ci_watch] Artifact: ${art.name} (${(art.size_in_bytes / 1024 / 1024).toFixed(2)} MB)`);
  }
  if (!opts.downloadDir) return;
  const targetArt =
    (arts.artifacts || []).find((a) => a.name.startsWith('final-')) ||
    (arts.artifacts || [])[0];
  if (!targetArt) {
    console.warn('[ci_watch] No artifact found to download.');
    return;
  }
  mkdirSync(opts.downloadDir, { recursive: true });
  const res = await fetch(targetArt.archive_download_url, { headers, redirect: 'follow' });
  if (!res.ok) {
    throw new Error(`Artifact download failed HTTP ${res.status}`);
  }
  const buf = Buffer.from(await res.arrayBuffer());
  const outZip = path.join(opts.downloadDir, `${targetArt.name}.zip`);
  writeFileSync(outZip, buf);
  console.log(`[ci_watch] Downloaded ${outZip} (${(buf.length / 1024 / 1024).toFixed(2)} MB)`);
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const token = resolveGitHubTokenInMemory();
  const headers = buildHeaders(token);

  let prevRunId = null;
  const runsUrl = `https://api.github.com/repos/${opts.repo}/actions/workflows/${opts.workflow}/runs?per_page=1`;
  if (opts.trigger) {
    try {
      const pre = await fetchJson(runsUrl, headers);
      prevRunId = pre.workflow_runs?.[0]?.id || null;
    } catch {
      prevRunId = null;
    }
    await triggerWorkflow(opts, headers);
  }

  let run = null;
  for (let waitNew = 0; waitNew < 10; waitNew += 1) {
    const data = await fetchJson(runsUrl, headers);
    run = data.workflow_runs?.[0];
    if (run && (!opts.trigger || run.id !== prevRunId)) break;
    await new Promise((r) => setTimeout(r, 3000));
  }

  if (!run) {
    console.log(`[ci_watch] No runs found for ${opts.workflow}.`);
    return;
  }

  while (true) {
    const runData = await fetchJson(`https://api.github.com/repos/${opts.repo}/actions/runs/${run.id}`, headers);
    run = runData;
    console.log(
      `[ci_watch] Run #${run.run_number} (${run.id}) | status=${run.status} | conclusion=${run.conclusion || 'pending'} | sha=${run.head_sha.slice(0, 7)}`
    );
    if (!opts.wait || run.status === 'completed') break;
    await new Promise((r) => setTimeout(r, opts.pollSeconds * 1000));
  }

  console.log(`[ci_watch] Run URL: ${run.html_url}`);
  await summarizeJobsAndLogs(opts, run, headers);
  if (run.conclusion === 'failure') {
    process.exitCode = 1;
  } else if (run.conclusion === 'success') {
    await downloadArtifacts(opts, run, headers);
  }
}

main().catch((err) => {
  console.error('[ci_watch] Error:', err?.message || err);
  process.exit(1);
});
