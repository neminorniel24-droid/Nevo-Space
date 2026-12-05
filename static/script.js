const $ = id => document.getElementById(id);
const CHUNK = 8 * 1024 * 1024;
let state, drives = [], current = null, chain = Promise.resolve(), pending = 0, listing = 0;

async function api(url, method = 'GET', body) {
  const opts = { method, headers: { 'X-Nevo': '1' } };
  if (body instanceof Blob) opts.body = body;
  else if (body) { opts.body = JSON.stringify(body); opts.headers['Content-Type'] = 'application/json'; }
  const res = await fetch(url, opts);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw Object.assign(new Error(typeof data.detail === 'string' ? data.detail
    : res.status === 422 ? 'Check the fields. New passwords need at least 10 characters.' : 'Request failed (' + res.status + ')'), { status: res.status });
  return data;
}
function size(value) {
  let n = Number(value), i = 0;
  const units = ['B', 'KB', 'MB', 'GB', 'TB', 'PB', 'EB', 'ZB', 'YB'];
  while (n >= 1024 && i < units.length - 1) { n /= 1024; i++; }
  return (i ? n.toFixed(1) : n) + ' ' + units[i];
}
function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}
const guard = fn => async (...args) => {
  $('message').textContent = '';
  try { await fn(...args); } catch (e) { $('message').textContent = e.message; }
};

function showAuth() {
  $('auth').hidden = false; $('app').hidden = true; $('signin').hidden = true;
  $('codeRow').hidden = !state.setup;
  $('authTitle').textContent = state.setup ? 'Create your password' : 'Sign in';
}
async function start() {
  state = await api('/api/state');
  drives = await api('/api/drives');
  if (state.setup || (!state.signedIn && !drives.length)) return showAuth();
  $('auth').hidden = true; $('app').hidden = false;
  $('signin').hidden = state.signedIn; $('signout').hidden = !state.signedIn;
  $('addBox').hidden = !state.signedIn;
  await render();
}
async function render() {
  if (!drives.some(d => d.id === current)) current = drives[0]?.id ?? null;
  $('drives').replaceChildren(...drives.map(d => {
    const b = el('button', { className: 'drive' + (d.id === current ? ' on' : ''), onclick: guard(async () => { current = d.id; $('search').value = ''; await render(); }) },
      d.name, el('small', {}, (d.public ? 'Public' : 'Private') + (d.online ? '' : ' · Offline')));
    if (d.total) b.append(el('progress', { max: Number(d.total), value: Number(d.used) }), el('small', {}, `${size(d.free)} free of ${size(d.total)}`), el('small', {}, d.path));
    return b;
  }));
  const d = drives.find(x => x.id === current);
  $('welcome').hidden = !!d; $('driveView').hidden = !d;
  if (!d) return;
  $('driveName').textContent = d.name;
  $('driveActions').hidden = $('drop').hidden = !state.signedIn;
  $('visibility').textContent = d.public ? 'Make private' : 'Make public';
  await loadFiles();
}
async function refresh() { drives = await api('/api/drives'); await render(); }
async function loadFiles() {
  const id = current, ticket = ++listing;
  $('files').replaceChildren();
  const list = await api(`/api/drives/${id}/files?q=${encodeURIComponent($('search').value)}`);
  if (ticket !== listing) return;
  $('files').replaceChildren(...list.map(f => {
    const url = `/api/drives/${id}/download?name=${encodeURIComponent(f.name)}`;
    const actions = el('div', {}, el('a', { className: 'btn', href: url, download: f.name }, 'Download'));
    if (state.signedIn) actions.append(el('button', { className: 'ghost', onclick: guard(async () => {
      if (!confirm(`Permanently delete "${f.name}"?`)) return;
      await api(`/api/drives/${id}/files?name=${encodeURIComponent(f.name)}`, 'DELETE'); await refresh();
    }) }, 'Delete'));
    const ext = f.name.includes('.') ? f.name.split('.').pop().slice(0, 6).toUpperCase() : 'FILE';
    return el('article', { className: 'card' }, el('span', { className: 'type' }, ext), el('strong', {}, f.name),
      el('small', {}, `${size(f.size)} · ${new Date(f.modified * 1000).toLocaleDateString()}`), actions);
  }));
  if (!list.length) $('files').append(el('p', {}, $('search').value ? 'No files match your search.' : 'No files yet.'));
}

function addUpload(file, drive) {
  const status = el('div', {}, 'Waiting'), bar = el('progress', { max: file.size || 1, value: 0 });
  const toggle = el('button', {}, 'Pause'), stop = el('button', { className: 'ghost' }, 'Cancel');
  const job = el('div', { className: 'job' }, el('strong', {}, `${file.name} (${size(file.size)})`), bar, status, toggle, stop);
  $('queue').append(job);
  let paused = false, cancelled = false, id = null, running = false;
  const run = async () => {
    if (paused || cancelled) return;
    running = true;
    try {
      let info = await api('/api/uploads', 'POST', { drive, name: file.name, size: file.size, fingerprint: String(file.lastModified) });
      id = info.id;
      let offset = info.offset, done = info.done, failures = 0;
      while (!done && !paused && !cancelled) {
        const began = performance.now();
        try {
          info = await api(`/api/uploads/${id}?offset=${offset}`, 'PUT', file.slice(offset, offset + CHUNK));
          const speed = (info.offset - offset) / ((performance.now() - began) / 1000);
          offset = info.offset; done = info.done; failures = 0; bar.value = offset;
          status.textContent = `${Math.floor(offset / file.size * 100)}% · ${size(Math.round(speed))}/s`;
        } catch (e) {
          if (++failures > 5 || [401, 404, 413, 503, 507].includes(e.status)) throw e;
          status.textContent = 'Connection problem. Retrying…';
          await new Promise(r => setTimeout(r, failures * 1500));
          info = await api('/api/uploads', 'POST', { drive, name: file.name, size: file.size, fingerprint: String(file.lastModified) });
          id = info.id; offset = info.offset; done = info.done;
        }
      }
      if (done) { bar.value = bar.max; status.textContent = 'Uploaded'; toggle.remove(); stop.remove(); await refresh(); }
      else if (paused) status.textContent = 'Paused';
    } catch (e) {
      paused = true; toggle.textContent = 'Resume'; status.textContent = e.message;
    } finally {
      running = false;
      if (cancelled) await discard();
    }
  };
  const discard = guard(async () => { if (id) await api('/api/uploads/' + id, 'DELETE').catch(e => { if (e.status !== 404) throw e; }); job.remove(); await refresh(); });
  const queue = () => { pending++; chain = chain.then(run).catch(() => {}).finally(() => pending--); };
  toggle.onclick = () => {
    paused = !paused; toggle.textContent = paused ? 'Resume' : 'Pause';
    status.textContent = paused ? 'Paused' : 'Waiting';
    if (!paused) queue();
  };
  stop.onclick = () => { cancelled = true; status.textContent = 'Cancelling…'; if (!running) discard(); };
  queue();
}

$('authForm').onsubmit = async e => {
  e.preventDefault(); $('authError').textContent = '';
  try {
    await api(state.setup ? '/api/setup' : '/api/login', 'POST', { password: $('password').value, code: $('code').value });
    $('password').value = ''; await start();
  } catch (err) { $('authError').textContent = err.message; }
};
$('signin').onclick = showAuth;
$('signout').onclick = guard(async () => { await api('/api/logout', 'POST'); location.reload(); });
$('addForm').onsubmit = e => { e.preventDefault(); guard(async () => {
  await api('/api/drives', 'POST', { name: $('dName').value, path: $('dPath').value, public: $('dPublic').checked });
  $('addForm').reset(); $('addBox').open = false; await refresh();
})(); };
$('visibility').onclick = guard(async () => {
  const d = drives.find(x => x.id === current);
  if (!d.public && !confirm('Anyone who can reach this site will be able to download every file on this drive. Make it public?')) return;
  await api('/api/drives/' + d.id, 'PATCH', { public: !d.public }); await refresh();
});
$('disconnect').onclick = guard(async () => {
  if (!confirm('Disconnect this drive? Your files stay on the disk.')) return;
  await api('/api/drives/' + current, 'DELETE'); await refresh();
});
$('search').oninput = guard(loadFiles);
const take = list => { for (const f of list) addUpload(f, current); };
$('picker').onchange = e => { take(e.target.files); e.target.value = ''; };
for (const type of ['dragover', 'dragleave', 'drop']) $('drop').addEventListener(type, e => {
  e.preventDefault(); $('drop').classList.toggle('over', type === 'dragover');
  if (type === 'drop') take(e.dataTransfer.files);
});
window.onbeforeunload = () => pending ? true : undefined;
guard(start)();
