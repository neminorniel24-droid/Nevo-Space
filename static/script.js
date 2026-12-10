const $ = id => document.getElementById(id);
const CHUNK = 8 * 1024 * 1024;
let state, drives = [], current = null, here = '', refreshTimer = 0, chain = Promise.resolve(), pending = 0, listing = 0;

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
const ICONS = [
  [/^(MP4|MKV|MOV|AVI|WEBM)$/, 'M3 5h18v14H3zM10 9l5 3-5 3z'],
  [/^(JPG|JPEG|PNG|GIF|WEBP|SVG|HEIC)$/, 'M3 4h18v16H3zM3 17l5-6 4 4 3-3 6 6M15 8h.01'],
  [/^(MP3|WAV|FLAC|OGG|M4A|AAC)$/, 'M9 18V5l11-2v13M9 18a3 2.5 0 1 1-6 0 3 2.5 0 0 1 6 0M20 16a3 2.5 0 1 1-6 0 3 2.5 0 0 1 6 0'],
  [/^(ZIP|RAR|7Z|TAR|GZ|ISO)$/, 'M4 3h16v18H4zM12 3v3M12 8v2M12 12v2M10 16h4v3h-4z'],
  [/./, 'M5 3h9l5 5v13H5zM14 3v5h5M8 13h8M8 17h6'],
];
function icon(ext) {
  const ns = 'http://www.w3.org/2000/svg', svg = document.createElementNS(ns, 'svg'), path = document.createElementNS(ns, 'path');
  svg.setAttribute('viewBox', '0 0 24 24'); svg.setAttribute('aria-hidden', 'true');
  path.setAttribute('d', ICONS.find(i => i[0].test(ext))[1]); svg.append(path);
  return svg;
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
  $('otpRow').hidden = state.setup || !state.twoStep;
  $('authTitle').textContent = state.setup ? 'Create your password' : 'Sign in';
}
async function start() {
  state = await api('/api/state');
  drives = await api('/api/drives');
  if (state.setup || (!state.signedIn && !drives.length)) return showAuth();
  $('auth').hidden = true; $('app').hidden = false;
  $('security').hidden = !state.signedIn;
  $('signin').hidden = state.signedIn; $('signout').hidden = !state.signedIn;
  $('addBox').hidden = !state.signedIn; $('connect').hidden = !state.signedIn;
  await render();
}
async function render() {
  if (!drives.some(d => d.id === current)) current = drives[0]?.id ?? null;
  $('drives').replaceChildren(...drives.map(d => {
    const b = el('button', { className: 'drive' + (d.id === current ? ' on' : ''), onclick: guard(async () => { current = d.id; here = ''; $('search').value = ''; await render(); }) },
      d.name, el('small', {}, (d.public ? 'Public' : 'Private') + (d.online ? '' : ' · Offline')));
    if (d.total) b.append(el('progress', { max: Number(d.total), value: Number(d.used) }), el('small', {}, `${size(d.free)} free of ${size(d.total)}`), el('small', {}, d.path));
    return b;
  }));
  const d = drives.find(x => x.id === current);
  $('welcome').hidden = !!d; $('driveView').hidden = !d;
  if (!d) return;
  $('driveName').textContent = d.name;
  $('driveSpace').textContent = d.total ? `${size(d.free)} free of ${size(d.total)}` : d.public ? 'Public drive' : 'Private drive';
  $('driveActions').hidden = !state.signedIn;
  $('drop').hidden = $('tools').hidden = !state.signedIn || !d.online;
  if (!d.online) $('driveSpace').textContent = 'Offline. Plug the drive in (in WSL, mount it), then refresh.';
  $('visibility').textContent = d.public ? 'Make private' : 'Make public';
  await loadFiles();
}
async function refresh() { drives = await api('/api/drives'); await render(); }
function refreshSoon() { clearTimeout(refreshTimer); refreshTimer = setTimeout(guard(refresh), 600); }
const join = (...p) => p.filter(Boolean).join('/');
const enc = encodeURIComponent;
function crumbs() {
  const parts = here ? here.split('/') : [], searching = !!$('search').value;
  const link = (text, to) => el('button', { className: 'crumb', onclick: guard(async () => { here = to; $('search').value = ''; await loadFiles(); }) }, text);
  $('crumbs').replaceChildren(link('All files', ''), ...parts.flatMap((p, i) => ['/', link(p, parts.slice(0, i + 1).join('/'))]));
  $('crumbs').hidden = !parts.length && !searching;
}
async function loadFiles() {
  const id = current, ticket = ++listing, query = $('search').value;
  $('files').replaceChildren();
  let list;
  try { list = await api(`/api/drives/${id}/files?q=${enc(query)}&path=${enc(here)}`); }
  catch (e) { if (e.status === 404 && here) { here = ''; return loadFiles(); } throw e; }
  if (ticket !== listing) return;
  crumbs();
  $('files').replaceChildren(...list.map(f => {
    const full = join(f.path, f.name), isDir = f.type === 'folder';
    const actions = el('div', { className: 'actions' });
    if (isDir) actions.append(el('button', { onclick: guard(async () => { here = full; $('search').value = ''; await loadFiles(); }) }, 'Open'));
    else actions.append(el('a', { className: 'btn', href: `/api/drives/${id}/download?name=${enc(full)}`, download: f.name }, 'Download'));
    if (state.signedIn) actions.append(el('button', { className: 'ghost', onclick: guard(async () => {
      const text = isDir ? `Permanently delete the folder "${f.name}" and everything inside it?` : `Permanently delete "${f.name}"?`;
      if (!confirm(text)) return;
      await api(`/api/drives/${id}/files?name=${enc(full)}`, 'DELETE'); await refresh();
    }) }, 'Delete'));
    const ext = f.name.includes('.') ? f.name.split('.').pop().slice(0, 5).toUpperCase() : 'FILE';
    const where = query && f.path ? 'In ' + f.path + ', ' : '';
    const art = isDir ? el('div', { className: 'art folder' }, folderIcon(), 'FOLDER') : el('div', { className: 'art' }, icon(ext), ext);
    return el('article', { className: 'card' + (isDir ? ' dir' : '') }, art,
      el('div', { className: 'body' }, el('strong', {}, f.name),
        el('small', {}, isDir ? where + 'Folder' : `${where}${size(f.size)}, ${new Date(f.modified * 1000).toLocaleDateString()}`), actions));
  }));
  if (!list.length) $('files').append(el('p', {}, query ? 'No files or folders match your search.' : here ? 'This folder is empty. Drop files here to add some.' : 'No files yet.'));
}
function folderIcon() {
  const ns = 'http://www.w3.org/2000/svg', svg = document.createElementNS(ns, 'svg'), path = document.createElementNS(ns, 'path');
  svg.setAttribute('viewBox', '0 0 24 24'); svg.setAttribute('aria-hidden', 'true');
  path.setAttribute('d', 'M3 6h7l2 2h9v11H3z'); svg.append(path);
  return svg;
}

function addUpload(file, drive, folder = '') {
  const status = el('div', {}, 'Waiting'), bar = el('progress', { max: file.size || 1, value: 0 });
  const toggle = el('button', {}, 'Pause'), stop = el('button', { className: 'ghost' }, 'Cancel');
  const job = el('div', { className: 'job' }, el('strong', {}, `${join(folder, file.name)} (${size(file.size)})`), bar, status, toggle, stop);
  $('queue').append(job);
  let paused = false, cancelled = false, id = null, running = false;
  const run = async () => {
    if (paused || cancelled) return;
    running = true;
    try {
      let info = await api('/api/uploads', 'POST', { drive, name: file.name, size: file.size, fingerprint: String(file.lastModified), folder });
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
          info = await api('/api/uploads', 'POST', { drive, name: file.name, size: file.size, fingerprint: String(file.lastModified), folder });
          id = info.id; offset = info.offset; done = info.done;
        }
      }
      if (done) { bar.value = bar.max; status.textContent = 'Uploaded'; toggle.remove(); stop.remove(); refreshSoon(); setTimeout(() => job.remove(), 6000); }
      else if (paused) status.textContent = 'Paused';
    } catch (e) {
      paused = true; toggle.textContent = 'Resume'; status.textContent = e.message;
    } finally {
      running = false;
      if (cancelled) await discard();
    }
  };
  const discard = guard(async () => { if (id) await api('/api/uploads/' + id, 'DELETE').catch(e => { if (e.status !== 404) throw e; }); job.remove(); refreshSoon(); });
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
    await api(state.setup ? '/api/setup' : '/api/login', 'POST', { password: $('password').value, code: state.setup ? $('code').value : $('otp').value });
    $('password').value = $('otp').value = ''; await start();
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
const target = () => current;
function take(list) {
  for (const f of list) {
    const rel = f.webkitRelativePath ? f.webkitRelativePath.split('/').slice(0, -1).join('/') : '';
    addUpload(f, target(), join(here, rel));
  }
}
async function entries(item, prefix = '') {      // folders dropped from the file manager
  const out = [];
  if (item.isFile) out.push(await new Promise((ok, no) => item.file(f => ok({ file: f, folder: prefix }), no)));
  else if (item.isDirectory) {
    const reader = item.createReader(), dir = join(prefix, item.name);
    for (;;) {
      const batch = await new Promise((ok, no) => reader.readEntries(ok, no));
      if (!batch.length) break;
      for (const child of batch) out.push(...await entries(child, dir));
    }
    if (!out.length) out.push({ empty: dir });
  }
  return out;
}
$('picker').onchange = e => { take(e.target.files); e.target.value = ''; };
$('folderBtn').onclick = () => $('folderPicker').click();
$('folderPicker').onchange = e => { take(e.target.files); e.target.value = ''; };
$('newFolder').onclick = guard(async () => {
  const name = prompt('Name of the new folder' + (here ? ` inside ${here}` : ''));
  if (!name || !name.trim()) return;
  await api(`/api/drives/${current}/folders`, 'POST', { path: join(here, name.trim()) }); await loadFiles();
});
for (const type of ['dragover', 'dragleave', 'drop']) $('drop').addEventListener(type, e => {
  e.preventDefault(); $('drop').classList.toggle('over', type === 'dragover');
  if (type !== 'drop') return;
  const items = [...(e.dataTransfer.items || [])].map(i => i.webkitGetAsEntry?.()).filter(Boolean);
  if (!items.length) return take(e.dataTransfer.files);
  guard(async () => {
    for (const item of items) for (const found of await entries(item)) {
      if (found.empty) await api(`/api/drives/${current}/folders`, 'POST', { path: join(here, found.empty) });
      else addUpload(found.file, target(), join(here, found.folder));
    }
    refreshSoon();
  })();
});
// Connect a device: links and QR codes
async function showConnect() {
  const info = await api('/api/connect');
  $('customUrl').value = info.custom || '';
  $('links').replaceChildren(...info.links.map(l => el('div', { className: 'link' },
    el('img', { className: 'qr', alt: 'QR code for ' + l.url, width: 168, height: 168, src: '/api/connect/qr.svg?url=' + enc(l.url) }),
    el('div', {}, el('strong', {}, l.label), el('code', {}, l.url),
      el('small', {}, l.mode === 'public' ? 'Public. Anyone with this address sees the sign-in page.' : l.mode === 'private' ? 'Private. Only devices signed in to your Tailscale account.' : l.kind === 'network' ? 'Only devices on the same Wi-Fi or network. Plain http.' : ''),
      el('button', { type: 'button', onclick: async e => { try { await navigator.clipboard.writeText(l.url); e.target.textContent = 'Copied'; } catch { e.target.textContent = 'Select and copy it'; } } }, 'Copy link')))));
  $('conHint').textContent = info.links.length ? '' : info.tailscale
    ? 'No address yet. Sign in to Tailscale and turn on sharing, or start Nevo Space with --lan for your Wi-Fi, or save your own address below.'
    : 'No address yet. Install Tailscale (see the README), start with --lan for your Wi-Fi, or save your own address below.';
}
$('connect').onclick = guard(async () => { await showConnect(); $('connectBox').showModal(); });
$('closeCon').onclick = () => $('connectBox').close();
$('customForm').onsubmit = async e => { e.preventDefault(); try { await api('/api/connect/custom', 'PUT', { url: $('customUrl').value }); await showConnect(); } catch (err) { $('conHint').textContent = err.message; } };
async function showSecurity() {
  state = await api('/api/state');
  $('twoTitle').textContent = state.twoStep ? 'Two-step sign-in is on' : 'Two-step sign-in is off';
  $('twoButton').textContent = state.twoStep ? 'Turn off two-step sign-in' : 'Set up two-step sign-in';
  $('twoCodeRow').hidden = $('passCodeRow').hidden = !state.twoStep;
  $('twoForm').hidden = false; $('confirmForm').hidden = true; $('secret').textContent = '';
  const events = await api('/api/activity');
  $('activity').replaceChildren(...events.map(a => el('li', {}, el('strong', {}, a.event), el('small', {}, `${new Date(a.at * 1000).toLocaleString()} from ${a.client}`))));
}
const secure = fn => async e => {
  e?.preventDefault(); $('secMessage').textContent = ''; $('secMessage').className = '';
  try { await fn(); } catch (err) { $('secMessage').textContent = err.message; $('secMessage').className = 'error'; $('securityBox').scrollTop = 0; }
};
const done = async text => { for (const f of $('securityBox').querySelectorAll('form')) f.reset(); await showSecurity(); $('secMessage').textContent = text; $('securityBox').scrollTop = 0; };
$('security').onclick = guard(async () => { $('secMessage').textContent = ''; await showSecurity(); $('securityBox').showModal(); });
$('closeSec').onclick = () => { for (const f of $('securityBox').querySelectorAll('form')) f.reset(); $('secret').textContent = ''; $('securityBox').close(); };
$('twoForm').onsubmit = secure(async () => {
  const body = { password: $('twoPass').value, code: $('twoCode').value };
  if (state.twoStep) { await api('/api/two-step/off', 'POST', body); return done('Two-step sign-in turned off.'); }
  const { secret } = await api('/api/two-step/start', 'POST', body);
  $('secret').textContent = secret.match(/.{1,4}/g).join(' '); $('twoForm').hidden = true; $('confirmForm').hidden = false;
});
$('confirmForm').onsubmit = secure(async () => { await api('/api/two-step/confirm', 'POST', { code: $('confirmCode').value }); await done('Two-step sign-in is on. Other devices were signed out.'); });
$('passForm').onsubmit = secure(async () => { await api('/api/password', 'POST', { password: $('oldPass').value, new_password: $('newPass').value, code: $('passCode').value }); await done('Password changed. Other devices were signed out.'); });
$('logoutAll').onclick = secure(async () => { await api('/api/logout-all', 'POST'); location.reload(); });
window.onbeforeunload = () => pending ? true : undefined;
guard(start)();
