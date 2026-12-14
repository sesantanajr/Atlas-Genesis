// Client of the Atlas Lab JSON API. Every request carries the X-Atlas-Lab
// header, which the server requires (other web sites cannot add it).

const HEADERS = { 'X-Atlas-Lab': '1' };

export class ApiError extends Error {
  constructor(status, code, message) {
    super(message || code);
    this.status = status;
    this.code = code;
  }
}

async function parse(response) {
  let data = null;
  try { data = await response.json(); } catch (_) { data = null; }
  if (!response.ok) {
    const e = (data && data.error) || {};
    throw new ApiError(response.status, e.code || `http_${response.status}`, e.message || response.statusText);
  }
  return data;
}

export async function get(path) {
  let response;
  try {
    response = await fetch(path, { headers: HEADERS, cache: 'no-store' });
  } catch (_) {
    throw new ApiError(0, 'offline', 'offline');
  }
  return parse(response);
}

export async function post(path, body = {}) {
  let response;
  try {
    response = await fetch(path, {
      method: 'POST',
      headers: { ...HEADERS, 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
  } catch (_) {
    throw new ApiError(0, 'offline', 'offline');
  }
  return parse(response);
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const ACTIVE = new Set(['queued', 'running']);

/** Follow a job until it ends. `onUpdate(job, newLogEntries)` is called on
 *  every poll. Aborting `signal` only stops following: the job keeps running
 *  on the server and can be followed again later. */
export async function followJob(job, { onUpdate, signal } = {}) {
  let since = job.log_size || 0;
  if (onUpdate) onUpdate(job, job.log || []);
  let delay = 200;
  while (ACTIVE.has(job.state)) {
    await sleep(delay);
    if (signal && signal.aborted) throw new ApiError(0, 'aborted', 'aborted');
    delay = Math.min(900, delay + 100);
    const next = await get(`/api/jobs/${job.id}?since=${since}`);
    job = next.job;
    since = job.log_size;
    if (onUpdate) onUpdate(job, job.log || []);
  }
  if (job.state === 'done') return job.result;
  if (job.state === 'cancelled') throw new ApiError(0, 'cancelled', job.error || 'cancelled');
  throw new ApiError(0, 'job_failed', job.error || 'error');
}

/** POST to an endpoint that starts a job, then follow the job to its end. */
export async function runJob(path, body, options = {}) {
  const first = await post(path, body);
  if (options.onStart) options.onStart(first.job);
  return followJob(first.job, options);
}

/** Load a job by id (with its full log) and follow it. */
export async function attachJob(id, options = {}) {
  const { job } = await get(`/api/jobs/${id}?since=0`);
  return followJob(job, options);
}
