#!/usr/bin/env node
/**
 * Zero-dependency GitHub Actions watcher & failure log fetcher.
 * Usage:
 *   node scripts/ci_watch.mjs [--workflow render-3d-episode.yml] [--wait] [--poll 10]
 *   GITHUB_TOKEN=... node scripts/ci_watch.mjs --workflow render-3d-episode.yml --trigger --wait
 */

function parseArgs(argv) {
  const opts = {
    repo: 'abishekaruchamy-oss/autoshorts-studio',
    workflow: 'render-3d-episode.yml',
    ref: 'main',
    pollSeconds: 10,
    wait: false,
    trigger: false,
    episode: 'induction-magnet',
  };
  for (let i = 0; i < argv.length; i += 1) {
    const a = argv[i];
    if (a === '--repo' && argv[i + 1]) opts.repo = argv[++i];
    else if (a === '--workflow' && argv[i + 1]) opts.workflow = argv[++i];
    else if (a === '--ref' && argv[i + 1]) opts.ref = argv[++i];
    else if (a === '--poll' && argv[i + 1]) opts.pollSeconds = Math.max(3, Number(argv[++i]) || 10);
    else if (a === '--episode' && argv[i + 1]) opts.episode = argv[++i];
    else if (a === '--wait') opts.wait = true;
    else if (a === '--trigger') opts.trigger = true;
  }
  return opts;
}

function buildHeaders() {
  const headers = {
    'User-Agent': 'autoshorts-ci-watch',
    Accept: 'application/vnd.github+json',
  };
  const token = (process.env.GITHUB_TOKEN || process.env.GH_TOKEN || '').trim();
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
    throw new Error('Cannot trigger workflow without GITHUB_TOKEN or GH_TOKEN in environment.');
  }
  const url = `https://api.github.com/repos/${opts.repo}/actions/workflows/${opts.workflow}/dispatches`;
  const inputs = opts.workflow === 'render-3d-episode.yml' ? { episode: opts.episode } : {};
  const res = await fetch(url, {
    method: 'POST',
    headers: { ...headers, 'Content-Type': 'application/json' },
    body: JSON.stringify({ ref: opts.ref, inputs }),
  });
  if (!res.ok) {
    throw new Error(`Dispatch failed HTTP ${res.status}: ${(await res.text()).slice(0, 200)}`);
  }
  console.log(`[ci_watch] Dispatched ${opts.workflow} on ${opts.ref}.`);
  await new Promise((r) => setTimeout(r, 3000));
}

async function printFailedJobLogs(opts, run, headers) {
  const jobsData = await fetchJson(run.jobs_url, headers);
  for (const job of jobsData.jobs || []) {
    console.log(`\n[ci_watch] Job "${job.name}" (${job.id}) -> ${job.conclusion}`);
    for (const step of job.steps || []) {
      if (step.conclusion === 'failure') {
        console.log(`  FAILED STEP #${step.number}: ${step.name}`);
      }
    }
    if (job.conclusion === 'failure') {
      const logUrl = `https://api.github.com/repos/${opts.repo}/actions/jobs/${job.id}/logs`;
      const res = await fetch(logUrl, { headers, redirect: 'follow' });
      if (!res.ok) {
        console.log(`[ci_watch] Log download returned HTTP ${res.status} (set GITHUB_TOKEN to read raw job logs).`);
        continue;
      }
      const text = await res.text();
      const tail = text.split(/\r?\n/).slice(-120).join('\n');
      console.log(`\n--- Tail of logs for job ${job.id} ---\n${tail}`);
    }
  }
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  const headers = buildHeaders();

  if (opts.trigger) {
    await triggerWorkflow(opts, headers);
  }

  const runsUrl = `https://api.github.com/repos/${opts.repo}/actions/workflows/${opts.workflow}/runs?per_page=1`;
  let run = null;

  while (true) {
    const data = await fetchJson(runsUrl, headers);
    run = data.workflow_runs?.[0];
    if (!run) {
      console.log(`[ci_watch] No runs found for ${opts.workflow}.`);
      return;
    }

    console.log(
      `[ci_watch] Run #${run.run_number} (${run.id}) | status=${run.status} | conclusion=${run.conclusion || 'pending'} | sha=${run.head_sha.slice(0, 7)}`
    );
    if (!opts.wait || run.status === 'completed') break;
    await new Promise((r) => setTimeout(r, opts.pollSeconds * 1000));
  }

  console.log(`[ci_watch] Run URL: ${run.html_url}`);
  if (run.conclusion === 'failure') {
    await printFailedJobLogs(opts, run, headers);
    process.exitCode = 1;
  } else if (run.conclusion === 'success') {
    const arts = await fetchJson(run.artifacts_url, headers);
    for (const art of arts.artifacts || []) {
      console.log(`[ci_watch] Artifact: ${art.name} (${(art.size_in_bytes / 1024 / 1024).toFixed(2)} MB)`);
    }
  }
}

main().catch((err) => {
  console.error('[ci_watch] Error:', err?.message || err);
  process.exit(1);
});
