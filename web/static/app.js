/* LabForge v1.0 — Classic Windows Utility Desktop UI (100% Real Data, Zero Dummy Content) */
const ICONS = {
  radar: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><path d="m12 12 6-6"/>',
  hardDrive: '<line x1="22" x2="2" y1="12" y2="12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
  layers: '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
  disc: '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="3"/>',
  settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.604.852.997 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1Z"/>',
  shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10"/><path d="m9 12 2 2 4-4"/>',
  helpCircle: '<circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" x2="12.01" y1="17" y2="17"/>',
  rotateCw: '<path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/>',
  plus: '<path d="M5 12h14"/><path d="M12 5v14"/>',
  x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
  check: '<polyline points="20 6 9 17 4 12"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/>',
  trash: '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/>',
  lock: '<rect width="18" height="11" x="3" y="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
  zap: '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
  play: '<polygon points="6 3 20 12 6 21 6 3"/>',
  monitor: '<rect width="20" height="14" x="2" y="3" rx="2"/><line x1="8" x2="16" y1="21" y2="21"/><line x1="12" x2="12" y1="17" y2="21"/>',
  folder: '<path d="M4 20h16a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.93a2 2 0 0 1-1.66-.9l-.82-1.2A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>',
  wifi: '<path d="M5 12.55a11 11 0 0 1 14.08 0"/><path d="M1.42 9a16 16 0 0 1 21.16 0"/><path d="M8.53 16.11a6 6 0 0 1 6.95 0"/><line x1="12" x2="12.01" y1="20" y2="20"/>',
  cable: '<path d="M4 9a2 2 0 0 1-2-2V5h6v2a2 2 0 0 1-2 2Z"/><path d="M19 15V6.5a3.5 3.5 0 0 0-7 0v11a3.5 3.5 0 0 1-7 0V9"/>',
  copy: '<rect width="14" height="14" x="8" y="8" rx="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/>',
  info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>'
};

const ic = (n, sz = 16) => `<svg width="${sz}" height="${sz}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0">${ICONS[n] || ICONS.info}</svg>`;
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmtShort = b => b == null ? '—' : (b / 1024 ** 3 >= 1 ? `${(b / 1024 ** 3).toFixed(2)} GB` : `${(b / 1024 ** 2).toFixed(1)} MB`);
const fmtGb = b => b ? `${Math.round(b / 1024 ** 3)} GB` : '—';

const TABS = [
  { id: 'disks',    label: 'Local Disks' },
  { id: 'network',  label: 'Live Network' },
  { id: 'images',   label: 'ISO & Software' },
  { id: 'wizard',   label: 'Setup Wizard' },
  { id: 'services', label: 'PXE Services' },
  { id: 'audit',    label: 'Logs & Audit' },
  { id: 'settings', label: 'Settings' }
];

const TOUR_STEPS = [
  { tab: 'disks', title: '1. Welcome to LabForge', body: 'This desktop utility lets you clone your Master PC disks/partitions or install fresh Windows, Linux, and macOS setups across all connected LAN/Wi-Fi lab PCs. Zero dummy data is shown — only your real disks and real network devices.' },
  { tab: 'disks', title: '2. Visual Disk & Partition Selector', body: 'Under Local Disks, every physical drive and hidden partition (EFI, MSR, C:, Recovery, D:) is shown with exact start/end sectors. Click any block to view details in the left pane, click "Windows OS Only" to pick boot partitions, or click "Clone this disk..." to drag & drop partitions.' },
  { tab: 'network', title: '3. Real LAN / Wi-Fi Device Scanner', body: 'Click "Scan LAN" to ping-sweep your active subnet and list only real online/offline devices (virtual Hyper-V/VirtualBox adapters stay hidden unless checked). Master PC and routers stay locked in Exclusions so they cannot be wiped.' },
  { tab: 'images', title: '4. Select ISO / Clone Without Uploading', body: 'Click "Select ISO" to pick your 8.6 GB Windows ISO, Linux ISO, macOS DMG/IPSW, or 30–50 GB clone backup directly from disk in place (zero browser upload, zero extra copy). Original files are never deleted when removed from LabForge.' },
  { tab: 'wizard', title: '5. One-Time OS Configuration & Activation', body: 'In Setup Wizard, enter one hostname pattern (LAB-A-{01} -> LAB-A-01, LAB-A-02...), username, password, partition layout (C: or C:+D:), silent software installers, and legitimate licensed Windows/Office activation (OEM BIOS, MAK key, or your org KMS server).' },
  { tab: 'services', title: '6. PXE Services, Resume & Wipe Safety', body: 'Restart as Administrator to bind UDP 69 (TFTP) & UDP 4011 (ProxyDHCP) for live wired PXE labs. If a PC fails mid-transfer, use Continue from X% to resume from its saved checkpoint instead of restarting at 0%. Bulk wipes always require typing the exact lab name.' }
];

const state = {
  tab: 'disks',
  paneTab: 'tasks',
  sysInfo: null, auth: null, snap: null, settings: {},
  masterDisks: [], localFiles: [], labs: [], images: [], drivers: [], software: [],
  services: [], exclusions: [], audit: [],
  diskSel: {},
  selectedDetails: null, // { type: 'part'|'pc', title, subtitle, kv: [[k,v]] }
  includeVirtual: false, search: '', statusFilter: 'all', netView: 'table',
  ipxeSampleMac: '', ipxeText: '', cloneDlg: null, tourStep: null,
  wizard: {
    step: 1, mode: 'CLONE', labId: '', selectedIds: new Set(), imageId: '', transport: 'MULTICAST',
    wolAuto: true, wipeMethod: 'FAST_WIPEFS', wipeAck: false, wipeTypedName: '',
    hostnamePattern: 'LAB-PC-{01}', username: 'LabAdmin', password: '', timezone: 'India Standard Time',
    partitionLayout: 'single_os', dataPartGb: 100, windowsProductKey: '', kmsServer: '',
    activateOem: true, officeProductKey: '', activateOffice: false, softwareIds: new Set()
  },
  wifiForm: { ssid: '', psk: '' }
};

function toast(msg, isErr = false) {
  const el = document.createElement('div');
  el.className = 'toast';
  el.style.borderColor = isErr ? '#c50f1f' : '#8ebce6';
  el.innerHTML = `${ic(isErr ? 'x' : 'info', 14)}<span>${esc(msg)}</span>`;
  document.getElementById('toast-root').appendChild(el);
  setTimeout(() => el.remove(), 3200);
}

async function api(path, opts = {}) {
  const headers = opts.body instanceof FormData ? {} : { 'Content-Type': 'application/json', ...(opts.headers || {}) };
  const res = await fetch(path, { ...opts, headers });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401 && data.authRequired) { openLoginModal(); throw new Error('Sign in required'); }
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

function getDiskSel(d) {
  if (!state.diskSel[d.index]) state.diskSel[d.index] = new Set((d.partitions || []).map(p => p.number));
  return state.diskSel[d.index];
}

function setPartDetails(d, p) {
  state.selectedDetails = {
    title: `${p.role || p.displayLabel}`,
    subtitle: p.guid || d.guid || '',
    kv: [
      ['Disk:', `Disk ${d.index} (${d.partitionStyle})`],
      ['Partition:', p.displayLabel],
      ['File System:', p.fs || 'Unformatted'],
      ['Free Space:', p.freeBytes != null ? fmtShort(p.freeBytes) : '—'],
      ['Total Size:', fmtShort(p.sizeBytes)],
      ['Start Sector:', Number(p.startSector || 0).toLocaleString()],
      ['End Sector:', Number(p.endSector || 0).toLocaleString()]
    ]
  };
  renderDetailsPane();
}

function setPcDetails(m) {
  state.selectedDetails = {
    title: m.hostname,
    subtitle: m.mac,
    kv: [
      ['IP Address:', m.ip || '—'],
      ['Vendor:', m.vendor || 'Unknown'],
      ['Status:', `${m.powerState}${m.latencyMs ? ` (${m.latencyMs} ms)` : ''}`],
      ['Link:', m.linkType || '—'],
      ['Disk (Agent):', m.diskGb ? `${m.diskGb} GB` : 'Awaiting agent'],
      ['Progress:', m.protected ? 'Protected Lock' : `${Math.round(m.pct)}%`],
      ['Checkpoint:', `${((m.checkpointBytes || m.bytesDone || 0) / 1024 ** 3).toFixed(2)} GB`]
    ]
  };
  renderDetailsPane();
}

function renderStatusBar() {
  const hw = state.snap?.host || state.sysInfo?.hostHardware || {};
  const agg = state.snap?.aggregate || { online: 0, total: 0 };
  document.getElementById('sb-host').textContent = `Master: ${hw.hostname || 'Local'} (${hw.ip || '—'} • ${hw.wifiSsid ? 'Wi-Fi: ' + hw.wifiSsid : (hw.linkType || 'LAN')})`;
  document.getElementById('sb-net').textContent = `Devices: ${agg.online} Online / ${agg.total} Total`;
  document.getElementById('sb-locks').textContent = `Locks: ${state.exclusions.length}`;
  document.getElementById('sb-db').textContent = `DB: ${(state.sysInfo?.dbEngine || 'sqlite').toUpperCase()}`;
  document.getElementById('sb-ed').textContent = `LabForge v${state.sysInfo?.version || '1.0'} (${state.sysInfo?.edition || 'portable'})`;
}

function renderTabs() {
  document.getElementById('main-tabs').innerHTML = TABS.map(t =>
    `<button class="folder-tab ${state.tab === t.id ? 'active' : ''}" data-tab="${t.id}">${t.label}</button>`
  ).join('');
  document.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => switchTab(b.dataset.tab));
}

function renderTaskPane() {
  document.querySelectorAll('[data-ptab]').forEach(b => {
    b.classList.toggle('active', b.dataset.ptab === state.paneTab);
    b.onclick = () => { state.paneTab = b.dataset.ptab; renderTaskPane(); };
  });
  const body = document.getElementById('task-pane-body');
  if (state.paneTab === 'plans') {
    body.innerHTML = `<div class="task-group"><div class="task-group-hdr">▾ Saved Images &amp; Clone Plans</div>` +
      (state.images.length ? state.images.map(i => `<button class="task-link" data-jump="images">${ic('hardDrive', 14)}<span class="truncate">${esc(i.name)}</span></button>`).join('')
        : `<div class="muted" style="padding:6px">No saved ISO or clone plan yet.</div>`) + `</div>`;
  } else if (state.paneTab === 'logs') {
    body.innerHTML = `<div class="task-group"><div class="task-group-hdr">▾ Recent Audit Events</div>` +
      (state.audit.length ? state.audit.slice(0, 12).map(a => `<div style="padding:4px 2px;border-bottom:1px solid #eef0f4"><strong>${esc(a.id)}</strong> <span class="muted">${esc(a.time)}</span><div class="muted truncate">${esc(a.note)}</div></div>`).join('')
        : `<div class="muted" style="padding:6px">No deployment events recorded yet.</div>`) + `</div>`;
  } else {
    body.innerHTML = `
      <div class="task-group">
        <div class="task-group-hdr">▾ Disk &amp; Image Tasks</div>
        <button class="task-link" id="tk-clone">${ic('hardDrive', 14)}<span>Clone selected disk on this PC</span></button>
        <button class="task-link" id="tk-winonly">${ic('monitor', 14)}<span>Select partitions required for Windows OS</span></button>
        <button class="task-link" id="tk-iso">${ic('folder', 14)}<span>Select local ISO / clone backup</span></button>
      </div>
      <div class="task-group">
        <div class="task-group-hdr">▾ Lab Deployment Tasks</div>
        <button class="task-link" id="tk-scan">${ic('radar', 14)}<span>Scan connected LAN / Wi-Fi PCs</span></button>
        <button class="task-link" id="tk-wiz">${ic('layers', 14)}<span>Configure OS setup &amp; activation</span></button>
        <button class="task-link" id="tk-usb">${ic('disc', 14)}<span>Create Wi-Fi bootable USB bundle</span></button>
        <button class="task-link" id="tk-wipe">${ic('trash', 14)}<span>Wipe lab devices (guarded)</span></button>
      </div>
      <div class="task-group">
        <div class="task-group-hdr">▾ System &amp; Safety</div>
        <button class="task-link" id="tk-svc">${ic('shield', 14)}<span>PXE services &amp; firewall rules</span></button>
        <button class="task-link" id="tk-bak">${ic('download', 14)}<span>Backup SQLite database</span></button>
        <button class="task-link" id="tk-tour">${ic('helpCircle', 14)}<span>Open Beginner Tour Guide</span></button>
      </div>`;
    document.getElementById('tk-clone').onclick = () => { const osd = state.masterDisks.find(d => d.isOsDisk) || state.masterDisks[0]; if (osd) openCloneDialog(osd.index); else switchTab('disks'); };
    document.getElementById('tk-winonly').onclick = () => selectWindowsOsPartitions();
    document.getElementById('tk-iso').onclick = () => pickLocalIso();
    document.getElementById('tk-scan').onclick = () => triggerRealScan();
    document.getElementById('tk-wiz').onclick = () => switchTab('wizard');
    document.getElementById('tk-usb').onclick = () => openWifiUsbModal();
    document.getElementById('tk-wipe').onclick = () => { state.wizard.mode = 'WIPE'; state.wizard.step = 1; switchTab('wizard'); };
    document.getElementById('tk-svc').onclick = () => switchTab('services');
    document.getElementById('tk-bak').onclick = () => { window.location.href = '/api/system/backup-db'; };
    document.getElementById('tk-tour').onclick = () => openTour(0);
  }
  body.querySelectorAll('[data-jump]').forEach(b => b.onclick = () => switchTab(b.dataset.jump));
  renderDetailsPane();
}

function renderDetailsPane() {
  const el = document.getElementById('details-pane');
  const d = state.selectedDetails;
  if (!d) {
    el.innerHTML = `<div class="task-group-hdr">▾ Details</div><div class="muted">Click any partition block or network device to view its properties.</div>`;
    return;
  }
  el.innerHTML = `<div class="task-group-hdr">▾ Details</div>
    <div style="font-weight:700;margin-top:2px">${esc(d.title)}</div>
    ${d.subtitle ? `<div class="mono muted" style="font-size:11px;word-break:break-all">${esc(d.subtitle)}</div>` : ''}
    <div class="details-kv">${d.kv.map(([k, v]) => `<div class="k">${esc(k)}</div><div class="v">${esc(v)}</div>`).join('')}</div>`;
}

async function switchTab(tab) {
  state.tab = tab;
  renderTabs();
  if (tab === 'disks') {
    state.masterDisks = (await api('/api/system/disks')).disks || [];
    if (!state.selectedDetails && state.masterDisks[0]?.partitions?.[0]) setPartDetails(state.masterDisks[0], state.masterDisks[0].partitions[0]);
  } else if (tab === 'images') {
    [state.images, state.drivers, state.software] = await Promise.all([api('/api/images'), api('/api/drivers'), api('/api/software')]);
  } else if (tab === 'network') {
    state.snap = await api('/api/snapshot');
  } else if (tab === 'services') {
    state.services = await api('/api/network/services');
    if (!state.ipxeSampleMac && state.snap?.machines?.[0]) state.ipxeSampleMac = state.snap.machines[0].mac;
    if (!state.ipxeSampleMac && state.sysInfo?.hostMac) state.ipxeSampleMac = state.sysInfo.hostMac;
    state.ipxeText = state.ipxeSampleMac ? await fetch(`/api/boot?mac=${encodeURIComponent(state.ipxeSampleMac)}`).then(r => r.text()) : '';
  } else if (tab === 'audit') {
    [state.audit, state.exclusions] = await Promise.all([api('/api/audit'), api('/api/exclusions')]);
  } else if (tab === 'settings') {
    [state.settings, state.auth] = await Promise.all([api('/api/settings'), api('/api/auth/status')]);
  } else if (tab === 'wizard') {
    [state.labs, state.images, state.software] = await Promise.all([api('/api/labs'), api('/api/images'), api('/api/software')]);
    if (!state.wizard.labId && state.labs[0]) state.wizard.labId = state.labs[0].id;
    if (!state.wizard.imageId && state.images[0]) state.wizard.imageId = state.images[0].id;
  }
  renderTaskPane();
  renderMain();
  renderStatusBar();
}

async function triggerRealScan() {
  toast('Scanning active LAN / Wi-Fi subnet…');
  try {
    const r = await api('/api/network/scan', { method: 'POST', body: JSON.stringify({ includeVirtual: state.includeVirtual }) });
    [state.labs, state.exclusions, state.snap] = await Promise.all([api('/api/labs'), api('/api/exclusions'), api('/api/snapshot')]);
    toast(`Found ${r.count} real connected device(s).`);
    renderStatusBar();
    if (state.tab === 'network') renderMain();
  } catch (e) { toast(e.message, true); }
}

async function pickLocalIso() {
  toast('Opening file picker on Master PC…');
  const res = await api('/api/system/pick-file', { method: 'POST', body: JSON.stringify({ kind: 'image', title: 'Select Windows / Linux / macOS ISO or Clone Backup' }) });
  if (res.ok && res.path) {
    const r = await api('/api/images/select-local', { method: 'POST', body: JSON.stringify({ path: res.path }) });
    toast(`Selected ${r.osFamily} (${r.mode}) — ready in place.`);
    state.images = await api('/api/images');
    switchTab('images');
  }
}

function selectWindowsOsPartitions() {
  const d = state.masterDisks.find(x => x.isOsDisk) || state.masterDisks[0];
  if (!d) return;
  const sel = getDiskSel(d);
  sel.clear();
  (d.partitions || []).filter(p => p.isWindowsRequired).forEach(p => sel.add(p.number));
  toast(`Selected ${sel.size} Windows boot partition(s) (EFI / MSR / C: / Recovery).`);
  if (state.tab !== 'disks') switchTab('disks'); else renderMain();
}

/* -------------------- TAB 1: LOCAL DISKS & PARTITION MAP -------------------- */
function renderPartBox(d, p, checked, opts = {}) {
  const sz = p.sizeBytes || 1;
  const used = p.usedBytes;
  const usedPct = used != null ? Math.min(100, Math.round((used / sz) * 100)) : (p.isWindowsRequired ? 100 : 10);
  const fillCls = used != null && usedPct >= 85 ? 'fill-crit' : (p.isWindowsRequired ? 'fill-sys' : '');
  const grow = Math.max(1, Math.min(4.2, Math.sqrt(sz / (1024 ** 3)) * 0.35 + 1));
  const dragAttr = opts.draggable ? `draggable="true" data-dragpart="${d.index}:${p.number}"` : '';
  const idAttr = opts.inDrop ? `data-dropidx="${opts.dropIdx}"` : `data-dp="${d.index}:${p.number}"`;
  return `<div class="part-box ${checked ? 'selected' : ''}" style="flex:${grow} 1 130px" ${dragAttr} ${idAttr}>
    <div>
      <div class="row-flex" style="gap:4px">${ic(p.isWindowsRequired ? 'monitor' : 'hardDrive', 12)}<span class="part-title truncate">${esc(p.displayLabel)}</span></div>
      <div class="part-sub truncate">${esc(p.type || 'Primary')} - ${esc(p.fs || 'Unformatted')}</div>
    </div>
    <div class="part-meter"><div class="part-meter-fill ${fillCls}" style="width:${usedPct}%"></div></div>
    <div class="part-foot">
      <div><div>${used != null ? fmtShort(used) : 'Sys/Raw'}</div><div class="muted">${fmtShort(sz)}</div></div>
      ${opts.inDrop
        ? `<button class="btn btn-ghost btn-sm" style="padding:1px 4px" data-rmdrop="${opts.dropIdx}">${ic('x', 11)}</button>`
        : `<input type="checkbox" data-pchk="${d.index}:${p.number}" ${checked ? 'checked' : ''} />`}
    </div>
  </div>`;
}

function renderDisksTab() {
  const disks = state.masterDisks;
  document.getElementById('main-content').innerHTML = `
    <div class="row-flex" style="gap:12px">
      <button class="link-btn" id="dk-refresh">${ic('rotateCw', 13)} Refresh</button>
      <button class="link-btn" id="dk-scan-iso">${ic('search', 13)} Scan Downloads &amp; Desktop for ISOs</button>
      <span class="muted">Click any partition block to inspect sectors &amp; GUID in the left Details pane.</span>
    </div>
    ${disks.length ? disks.map(d => {
      const sel = getDiskSel(d);
      const parts = d.partitions || [];
      const allSel = parts.length > 0 && parts.every(p => sel.has(p.number));
      return `<div class="disk-panel">
        <div class="disk-head">
          <div class="row-flex">
            <input type="checkbox" data-dchk="${d.index}" ${allSel ? 'checked' : ''} />
            ${ic('hardDrive', 16)}
            <strong>Disk ${d.index} ${esc(d.partitionStyle)}</strong>
            ${d.guid ? `<span class="mono muted">${esc(d.guid.toUpperCase())}</span>` : ''}
            <span>- ${esc(d.model)}</span>
            <span class="mono">&lt;${fmtShort(d.sizeBytes)}&gt;</span>
            ${d.isOsDisk ? '<span class="badge tone-primary">OS Disk</span>' : ''}
          </div>
        </div>
        <div class="disk-strip">${parts.map(p => renderPartBox(d, p, sel.has(p.number))).join('')}</div>
        <div class="disk-actions-row">
          <button class="link-btn" data-clonedlg="${d.index}">${ic('copy', 13)} Clone this disk…</button>
          <button class="link-btn" data-saveparts="${d.index}">${ic('hardDrive', 13)} Image selected partitions (${sel.size})…</button>
          ${d.isOsDisk ? `<button class="link-btn" data-selwin="${d.index}">${ic('monitor', 13)} Select Windows OS partitions only</button>` : ''}
        </div>
      </div>`;
    }).join('') : `<div class="card muted">No physical disks found. Click Refresh.</div>`}
  `;
  document.getElementById('dk-refresh').onclick = async () => { state.masterDisks = (await api('/api/system/disks')).disks || []; renderDisksTab(); toast('Refreshed local disks.'); };
  document.getElementById('dk-scan-iso').onclick = async () => { state.localFiles = (await api('/api/images/scan-local')).files || []; switchTab('images'); toast(`Found ${state.localFiles.length} local image file(s).`); };
  document.querySelectorAll('[data-dchk]').forEach(cb => cb.onchange = () => {
    const d = disks.find(x => x.index === Number(cb.dataset.dchk)), sel = getDiskSel(d); sel.clear();
    if (cb.checked) (d.partitions || []).forEach(p => sel.add(p.number)); renderDisksTab();
  });
  document.querySelectorAll('[data-pchk]').forEach(cb => cb.onclick = e => {
    e.stopPropagation();
    const [di, pn] = cb.dataset.pchk.split(':').map(Number), d = disks.find(x => x.index === di), sel = getDiskSel(d);
    cb.checked ? sel.add(pn) : sel.delete(pn); renderDisksTab();
  });
  document.querySelectorAll('[data-dp]').forEach(el => el.onclick = () => {
    const [di, pn] = el.dataset.dp.split(':').map(Number), d = disks.find(x => x.index === di), p = (d.partitions || []).find(x => x.number === pn);
    setPartDetails(d, p);
  });
  document.querySelectorAll('[data-selwin]').forEach(b => b.onclick = () => selectWindowsOsPartitions());
  document.querySelectorAll('[data-clonedlg]').forEach(b => b.onclick = () => openCloneDialog(Number(b.dataset.clonedlg)));
  document.querySelectorAll('[data-saveparts]').forEach(b => b.onclick = async () => {
    const d = disks.find(x => x.index === Number(b.dataset.saveparts));
    try {
      const r = await api('/api/images/save-clone-plan', { method: 'POST', body: JSON.stringify({ sourceDiskIndex: d.index, partitionNumbers: [...getDiskSel(d)], destinationType: 'lab_slaves', shrinkToFit: true }) });
      toast(`Saved ${r.selectedCount}-partition plan (${r.sha256}).`);
      state.images = await api('/api/images'); renderTaskPane();
    } catch (e) { toast(e.message, true); }
  });
}

/* -------------------- TAB 2: LIVE REAL NETWORK -------------------- */
function renderNetworkTab() {
  const list = state.snap?.machines || [];
  const hw = state.snap?.host || {};
  const q = state.search.trim().toLowerCase();
  const filtered = list.filter(m => {
    if (state.statusFilter === 'online' && m.powerState !== 'ONLINE') return false;
    if (state.statusFilter === 'offline' && m.powerState === 'ONLINE') return false;
    if (state.statusFilter === 'protected' && !m.protected) return false;
    if (state.statusFilter === 'failed' && m.phase !== 'FAILED') return false;
    return !q || `${m.hostname} ${m.ip} ${m.mac} ${m.vendor || ''}`.toLowerCase().includes(q);
  });
  const on = list.filter(m => m.powerState === 'ONLINE').length;
  const off = list.length - on;
  const fail = list.filter(m => m.phase === 'FAILED').length;
  const prot = list.filter(m => m.protected).length;

  document.getElementById('main-content').innerHTML = `
    <div class="toolbar">
      <div class="toolbar-left">
        <button class="btn btn-primary btn-sm" id="net-scan">${ic('radar', 13)} Scan Network Now</button>
        <button class="btn btn-sm" id="net-add">${ic('plus', 13)} Add PC</button>
        <input id="net-q" class="input" style="width:210px" value="${esc(state.search)}" placeholder="Search IP, MAC, host…" />
        <label class="row-flex"><input id="net-virt" type="checkbox" ${state.includeVirtual ? 'checked' : ''} /> Show Virtual (Hyper-V/VBox)</label>
      </div>
      <div class="row-flex">
        ${fail > 0 ? `<button class="btn btn-primary btn-sm" id="net-res">Continue Failed (${fail})</button><button class="btn btn-sm" id="net-rst">Restart 0%</button>` : ''}
        <button class="link-btn" id="net-csv">${ic('download', 13)} Export CSV</button>
      </div>
    </div>
    <div class="soft daemon-row">
      <span><strong>Master PC:</strong> ${esc(hw.hostname || '—')} • <span class="mono">${esc(hw.ip || '—')}</span> (${esc(hw.wifiSsid ? 'Wi-Fi: ' + hw.wifiSsid : (hw.linkType || 'LAN'))}) • Subnet <span class="mono">${esc(hw.subnet || '—')}</span></span>
      <span class="muted">Last scan: ${state.snap?.lastScanAt ? state.snap.lastScanAt.slice(11, 19) : 'Scanning…'}</span>
    </div>
    <div class="kpi-grid">
      ${[['all','Total',list.length],['online','Online',on],['offline','Offline',off],['protected','Protected',prot],['failed','Failed',fail],['active','Throughput',`${state.snap?.aggregate?.wireThroughputMBs || 0} MB/s`]]
        .map(([k,l,v]) => `<button class="kpi-card ${state.statusFilter===k?'active':''}" data-kf="${k}"><div class="kpi-top"><span>${l}</span></div><div class="kpi-val tabular">${v}</div></button>`).join('')}
    </div>
    <div class="card card-flush"><div class="table-wrap"><table>
      <thead><tr><th>Device</th><th>IP Address</th><th>MAC Address</th><th>Vendor (OUI)</th><th>Status</th><th>Ping</th><th>Progress</th><th>Disk</th><th>Actions</th></tr></thead>
      <tbody>${filtered.length ? filtered.map(m => `
        <tr class="clickable" data-pc="${m.id}">
          <td><strong>${esc(m.hostname)}</strong>${m.isGateway ? ' <span class="badge tone-warning">Router</span>' : ''}</td>
          <td class="mono">${esc(m.ip || '—')}</td>
          <td class="mono muted">${esc(m.mac)}</td>
          <td>${esc(m.vendor || 'Unknown')}</td>
          <td><span class="badge ${m.protected ? 'tone-warning' : (m.powerState === 'ONLINE' ? 'tone-success' : 'tone-muted')}">${m.protected ? 'Protected' : m.powerState}</span></td>
          <td class="mono tabular">${m.latencyMs ? `${m.latencyMs} ms` : '—'}</td>
          <td class="mono tabular">${m.protected ? '—' : `${Math.round(m.pct)}%`}</td>
          <td>${m.diskGb ? `${m.diskGb} GB` : '<span class="muted">Awaiting agent</span>'}</td>
          <td>
            <button class="link-btn" data-wake="${m.id}">Wake</button>
            ${m.pct > 0 ? `<button class="link-btn" data-res="${m.id}">Resume</button>` : ''}
            <button class="link-btn" data-prot="${m.id}">${m.protected ? 'Unlock' : 'Lock'}</button>
          </td>
        </tr>`).join('') : `<tr><td colspan="9" class="muted" style="text-align:center;padding:22px">No real devices match. Click <strong>Scan Network Now</strong>.</td></tr>`}
      </tbody>
    </table></div></div>
  `;
  document.getElementById('net-scan').onclick = triggerRealScan;
  document.getElementById('net-add').onclick = openAddPcModal;
  document.getElementById('net-q').oninput = e => { state.search = e.target.value; renderNetworkTab(); };
  document.getElementById('net-virt').onchange = e => { state.includeVirtual = e.target.checked; triggerRealScan(); };
  document.getElementById('net-csv').onclick = () => { window.location.href = '/api/jobs/export'; };
  document.getElementById('net-res')?.addEventListener('click', async () => { await api('/api/jobs/batch-resume', { method: 'POST', body: '{}' }); toast('Resumed failed PCs from checkpoint.'); refreshSnap(); });
  document.getElementById('net-rst')?.addEventListener('click', async () => { await api('/api/jobs/batch-restart', { method: 'POST', body: '{}' }); toast('Restarted failed PCs from 0%.'); refreshSnap(); });
  document.querySelectorAll('[data-kf]').forEach(b => b.onclick = () => { if (b.dataset.kf !== 'active') { state.statusFilter = b.dataset.kf; renderNetworkTab(); } });
  document.querySelectorAll('[data-pc]').forEach(tr => tr.onclick = () => { const m = list.find(x => x.id === tr.dataset.pc); if (m) setPcDetails(m); });
  document.querySelectorAll('[data-wake]').forEach(b => b.onclick = async e => { e.stopPropagation(); try { await api(`/api/machines/${b.dataset.wake}/wake`, { method: 'POST' }); toast('WoL packet sent.'); } catch (err) { toast(err.message, true); } });
  document.querySelectorAll('[data-res]').forEach(b => b.onclick = async e => { e.stopPropagation(); await api(`/api/machines/${b.dataset.res}/resume`, { method: 'POST' }); toast('Resumed from checkpoint.'); refreshSnap(); });
  document.querySelectorAll('[data-prot]').forEach(b => b.onclick = async e => { e.stopPropagation(); try { await api(`/api/machines/${b.dataset.prot}/protect`, { method: 'POST' }); state.exclusions = await api('/api/exclusions'); await refreshSnap(); renderNetworkTab(); } catch (err) { toast(err.message, true); } });
}

/* -------------------- TAB 3: ISO & SOFTWARE (IN-PLACE SELECT) -------------------- */
function renderImagesTab() {
  document.getElementById('main-content').innerHTML = `
    <div class="card" style="display:flex;flex-direction:column;gap:8px">
      <div class="toolbar">
        <strong>Select Local OS Source (Zero Upload — Windows / Linux / macOS)</strong>
        <div class="row-flex">
          <button class="btn btn-primary btn-sm" id="im-pick">${ic('folder', 13)} Select ISO / Clone File…</button>
          <button class="btn btn-sm" id="im-scan">${ic('search', 13)} Scan Downloads &amp; Desktop</button>
        </div>
      </div>
      <div class="row-flex">
        <input id="im-path" class="input mono" style="flex:1" placeholder="Full path on Master PC e.g. C:\\ISOs\\Win11_24H2.iso or D:\\Backups\\Lab.zst" />
        <button class="btn btn-sm" id="im-addpath">Register</button>
      </div>
      ${state.localFiles.length ? `<div class="table-wrap"><table><thead><tr><th>Detected File</th><th>OS</th><th>Size</th><th>Path</th><th></th></tr></thead><tbody>${state.localFiles.map(f => `<tr><td><strong>${esc(f.filename)}</strong></td><td><span class="badge tone-primary">${f.osFamily}</span></td><td class="mono">${fmtShort(f.sizeBytes)}</td><td class="mono muted truncate" style="max-width:260px">${esc(f.path)}</td><td><button class="link-btn" data-use="${esc(f.path)}">Use This</button></td></tr>`).join('')}</tbody></table></div>` : ''}
    </div>

    <div class="card card-flush"><div style="padding:8px 12px;border-bottom:1px solid #c5cbd4;font-weight:700">Selected OS Images &amp; Saved Partition Clone Plans (${state.images.length})</div>
      <div class="table-wrap"><table><thead><tr><th>Name</th><th>OS</th><th>Mode</th><th>Size</th><th>Source Path</th><th>Actions</th></tr></thead><tbody>
        ${state.images.length ? state.images.map(i => `<tr><td><strong>${esc(i.name)}</strong></td><td>${esc(i.os_family)}</td><td>${esc(i.mode)}</td><td class="mono">${fmtShort(i.compressed_bytes)}</td><td class="mono muted truncate" style="max-width:240px">${esc(i.storage_path)}</td><td>${i.storage_path.startsWith('master-disk://') ? '' : `<button class="link-btn" data-mc="${i.id}">Multicast</button> `}<button class="link-btn" style="color:#c50f1f" data-di="${i.id}">Remove</button></td></tr>`).join('') : `<tr><td colspan="6" class="muted" style="text-align:center;padding:18px">No OS images or clone plans registered yet.</td></tr>`}
      </tbody></table></div>
    </div>

    <div class="card card-flush"><div style="padding:8px 12px;border-bottom:1px solid #c5cbd4;display:flex;justify-content:space-between;align-items:center"><strong>Post-Install Software Bundles (.EXE / .MSI / .DEB / .PKG)</strong><button class="btn btn-sm" id="sw-pick">${ic('plus', 13)} Select Installer…</button></div>
      <div class="table-wrap"><table><thead><tr><th>Name</th><th>Local Path</th><th>Silent Args</th><th></th></tr></thead><tbody>
        ${state.software.length ? state.software.map(s => `<tr><td><strong>${esc(s.name)}</strong></td><td class="mono muted">${esc(s.filename)}</td><td class="mono">${esc(s.silent_args)}</td><td><button class="link-btn" style="color:#c50f1f" data-ds="${s.id}">Remove</button></td></tr>`).join('') : `<tr><td colspan="4" class="muted" style="text-align:center;padding:16px">Select Chrome, VS Code, Python, etc. directly on disk.</td></tr>`}
      </tbody></table></div>
    </div>
  `;
  const reg = async p => {
    try { const r = await api('/api/images/select-local', { method: 'POST', body: JSON.stringify({ path: p }) }); toast(`Registered ${r.osFamily} (${r.mode}).`); state.images = await api('/api/images'); renderImagesTab(); renderTaskPane(); }
    catch (e) { toast(e.message, true); }
  };
  document.getElementById('im-pick').onclick = pickLocalIso;
  document.getElementById('im-scan').onclick = async () => { state.localFiles = (await api('/api/images/scan-local')).files || []; toast(`Found ${state.localFiles.length} local file(s).`); renderImagesTab(); };
  document.getElementById('im-addpath').onclick = () => { const v = document.getElementById('im-path').value.trim(); if (v) reg(v); };
  document.querySelectorAll('[data-use]').forEach(b => b.onclick = () => reg(b.dataset.use));
  document.querySelectorAll('[data-mc]').forEach(b => b.onclick = async () => { try { const r = await api(`/api/images/${b.dataset.mc}/stream-multicast`, { method: 'POST' }); toast(`Multicast started: ${r.group}`); } catch (e) { toast(e.message, true); } });
  document.querySelectorAll('[data-di]').forEach(b => b.onclick = async () => { await api(`/api/images/${b.dataset.di}`, { method: 'DELETE' }); toast('Removed from list (original file preserved).'); state.images = await api('/api/images'); renderImagesTab(); renderTaskPane(); });
  document.getElementById('sw-pick').onclick = async () => {
    const res = await api('/api/system/pick-file', { method: 'POST', body: JSON.stringify({ kind: 'software', title: 'Select Software Installer' }) });
    if (res.ok && res.path) { await api('/api/software/select-local', { method: 'POST', body: JSON.stringify({ path: res.path, name: res.name }) }); toast(`Added ${res.filename}.`); state.software = await api('/api/software'); renderImagesTab(); }
  };
  document.querySelectorAll('[data-ds]').forEach(b => b.onclick = async () => { await api(`/api/software/${b.dataset.ds}`, { method: 'DELETE' }); state.software = await api('/api/software'); renderImagesTab(); });
}

/* -------------------- TAB 4: SETUP WIZARD -------------------- */
function renderWizardTab() {
  const w = state.wizard, pcs = (state.snap?.machines || []).filter(m => !m.isVirtual);
  if (!state.labs.length || !pcs.length) {
    document.getElementById('main-content').innerHTML = `<div class="card"><strong>No Real Target Devices Available</strong><p class="muted">Scan your active LAN / Wi-Fi network first to register target lab PCs.</p><button class="btn btn-primary btn-sm" id="wz-sc">Scan Network Now</button></div>`;
    document.getElementById('wz-sc').onclick = async () => { await triggerRealScan(); switchTab('wizard'); }; return;
  }
  const lab = state.labs.find(l => l.id === w.labId) || state.labs[0]; w.labId = lab.id;
  const eligible = [...w.selectedIds].filter(id => pcs.some(m => m.id === id && !m.protected));
  const isWipe = w.mode === 'WIPE', typedOk = w.wipeTypedName.trim() === lab.name;

  let body = '';
  if (w.step === 1) {
    body = `<div class="grid-2">${[['CLONE','Clone Disk / Partitions','Deploy saved Master PC disk or clone backup (.zst/.img)'],['FRESH_INSTALL','Fresh OS ISO Install','Windows (Autounattend.xml), Linux (Preseed/Kickstart/Autoinstall), macOS'],['DUAL_BOOT','Dual Boot (Win + Linux)','Proportional GPT + efibootmgr / GRUB NVRAM repair'],['WIPE','Wipe Lab Devices (Guarded)','Fast wipefs or NVMe secure erase with typed confirmation']].map(([id,t,d]) => `<button class="opt-card ${id==='WIPE'?'danger':''} ${w.mode===id?'selected':''}" data-wm="${id}"><strong>${t}</strong><span class="muted">${d}</span></button>`).join('')}</div>`;
  } else if (w.step === 2) {
    body = `<div class="row-flex"><button class="btn btn-sm" id="ws-all">Select All Eligible</button><button class="btn btn-sm" id="ws-none">Clear</button></div><div class="grid-3">${pcs.map(m => `<label class="soft row-flex"><input type="checkbox" data-wpc="${m.id}" ${w.selectedIds.has(m.id)&&!m.protected?'checked':''} ${m.protected?'disabled':''} /><span><strong>${esc(m.hostname)}</strong> <span class="mono muted">${esc(m.ip)}</span>${m.protected?' (Locked)':''}</span></label>`).join('')}</div>`;
  } else if (w.step === 3) {
    body = isWipe ? `<div class="grid-3">${[['FAST_WIPEFS','Fast Wipe (~5s)','wipefs -a + sgdisk --zap-all'],['SECURE_SSD_NVME','Secure SSD/NVMe','nvme format / blkdiscard'],['SECURE_HDD_SHRED','Secure HDD Shred','shred -n 1 -z']].map(([id,t,d]) => `<button class="opt-card danger ${w.wipeMethod===id?'selected':''}" data-ww="${id}"><strong>${t}</strong><span class="muted">${d}</span></button>`).join('')}</div>`
      : `<div class="card"><strong>OS Source</strong>${state.images.length ? state.images.map(i => `<label class="row-flex" style="padding:4px 0"><input type="radio" name="wimg" value="${i.id}" ${w.imageId===i.id?'checked':''} /><strong>${esc(i.name)}</strong> <span class="badge">${i.os_family}</span></label>`).join('') : '<div class="muted">Select an ISO or clone plan under ISO &amp; Software first.</div>'}</div>
      <div class="card" style="display:flex;flex-direction:column;gap:8px"><strong>Unattended OS Setup &amp; Licensed Activation</strong>
        <div class="grid-3">
          <label>PC Hostname Pattern<br/><input class="input w-full mono" id="wp-host" value="${esc(w.hostnamePattern)}" /></label>
          <label>Username<br/><input class="input w-full" id="wp-user" value="${esc(w.username)}" /></label>
          <label>Password<br/><input class="input w-full" type="password" id="wp-pass" value="${esc(w.password)}" /></label>
          <label>Partition Layout<br/><select class="select w-full" id="wp-part"><option value="single_os" ${w.partitionLayout==='single_os'?'selected':''}>Wipe + Single OS (C:)</option><option value="os_plus_data" ${w.partitionLayout==='os_plus_data'?'selected':''}>Wipe + OS (C:) + Data (D:)</option></select></label>
          <label>Data D: GB<br/><input class="input w-full" type="number" id="wp-dgb" value="${w.dataPartGb}" /></label>
          <label>Timezone<br/><input class="input w-full" id="wp-tz" value="${esc(w.timezone)}" /></label>
          <label>Windows Key (MAK/Retail)<br/><input class="input w-full mono" id="wp-wkey" value="${esc(w.windowsProductKey)}" /></label>
          <label>Org KMS Server<br/><input class="input w-full mono" id="wp-kms" value="${esc(w.kmsServer)}" /></label>
          <label>Office Key<br/><input class="input w-full mono" id="wp-okey" value="${esc(w.officeProductKey)}" /></label>
        </div>
        <div class="row-flex" style="gap:14px"><label class="row-flex"><input type="checkbox" id="wp-oem" ${w.activateOem?'checked':''}/>OEM BIOS license</label><label class="row-flex"><input type="checkbox" id="wp-off" ${w.activateOffice?'checked':''}/>Office ospp.vbs /act</label><label class="row-flex"><input type="checkbox" id="wp-wol" ${w.wolAuto?'checked':''}/>Wake via WoL</label></div>
      </div>`;
  } else if (w.step === 4) {
    body = `<div class="grid-3">${[['MULTICAST','LFMC UDP Multicast (Wired LAN)'],['P2P','P2P Swarm'],['HTTP_UNICAST','HTTP Range (Wi-Fi / Resumable)']].map(([id,t]) => `<button class="opt-card ${w.transport===id?'selected':''}" data-wt="${id}"><strong>${t}</strong></button>`).join('')}</div>`;
  } else {
    body = `<div class="grid-4"><div class="soft">Mode: <strong>${w.mode}</strong></div><div class="soft">Lab: <strong>${esc(lab.name)}</strong></div><div class="soft">Targets: <strong>${eligible.length}</strong></div><div class="soft">Transfer: <strong>${w.transport}</strong></div></div>` +
      (isWipe ? `<div class="badge tone-error" style="display:flex;flex-direction:column;align-items:stretch;gap:8px;padding:10px;white-space:normal"><strong>3-Layer Wipe Confirmation</strong><label class="row-flex"><input type="checkbox" id="w-ack" ${w.wipeAck?'checked':''}/>I confirm permanent erasure of ${eligible.length} selected target(s).</label><input class="input mono" id="w-typed" value="${esc(w.wipeTypedName)}" placeholder="Type exactly: ${esc(lab.name)}" /></div>` : '');
  }

  document.getElementById('main-content').innerHTML = `
    <div class="stepper">${['Mode','Targets','OS Config','Transport','Launch'].map((l,i) => `<button class="step-btn ${i+1===w.step?'active':i+1<w.step?'done':''}" data-ws="${i+1}"><span class="step-num">${i+1}</span>${l}</button>`).join('<div class="step-line"></div>')}</div>
    ${body}
    <div style="padding-top:10px;border-top:1px solid #c5cbd4;display:flex;justify-content:space-between">
      <button class="btn" id="wp" ${w.step===1?'disabled':''}>&lt; Back</button>
      ${w.step<5 ? `<button class="btn btn-primary" id="wn">Next &gt;</button>` : `<button class="btn ${isWipe?'btn-danger':'btn-primary'}" id="wg" ${(!eligible.length||(isWipe&&!(w.wipeAck&&typedOk)))?'disabled':''}>${isWipe?'Execute Wipe':'Finish &amp; Launch'}</button>`}
    </div>`;

  document.querySelectorAll('[data-ws]').forEach(b => b.onclick = () => { w.step = Number(b.dataset.ws); renderWizardTab(); });
  document.querySelectorAll('[data-wm]').forEach(b => b.onclick = () => { w.mode = b.dataset.wm; renderWizardTab(); });
  document.querySelectorAll('[data-wpc]').forEach(c => c.onchange = () => { c.checked ? w.selectedIds.add(c.dataset.wpc) : w.selectedIds.delete(c.dataset.wpc); renderWizardTab(); });
  document.getElementById('ws-all')?.addEventListener('click', () => { pcs.filter(m => !m.protected).forEach(m => w.selectedIds.add(m.id)); renderWizardTab(); });
  document.getElementById('ws-none')?.addEventListener('click', () => { w.selectedIds.clear(); renderWizardTab(); });
  document.querySelectorAll('[data-ww]').forEach(b => b.onclick = () => { w.wipeMethod = b.dataset.ww; renderWizardTab(); });
  document.querySelectorAll('input[name="wimg"]').forEach(r => r.onchange = () => w.imageId = r.value);
  document.querySelectorAll('[data-wt]').forEach(b => b.onclick = () => { w.transport = b.dataset.wt; renderWizardTab(); });
  document.getElementById('wp-host')?.addEventListener('input', e => w.hostnamePattern = e.target.value);
  document.getElementById('wp-user')?.addEventListener('input', e => w.username = e.target.value);
  document.getElementById('wp-pass')?.addEventListener('input', e => w.password = e.target.value);
  document.getElementById('wp-part')?.addEventListener('change', e => w.partitionLayout = e.target.value);
  document.getElementById('wp-dgb')?.addEventListener('input', e => w.dataPartGb = Number(e.target.value) || 100);
  document.getElementById('wp-tz')?.addEventListener('input', e => w.timezone = e.target.value);
  document.getElementById('wp-wkey')?.addEventListener('input', e => w.windowsProductKey = e.target.value);
  document.getElementById('wp-kms')?.addEventListener('input', e => w.kmsServer = e.target.value);
  document.getElementById('wp-okey')?.addEventListener('input', e => w.officeProductKey = e.target.value);
  document.getElementById('wp-oem')?.addEventListener('change', e => w.activateOem = e.target.checked);
  document.getElementById('wp-off')?.addEventListener('change', e => w.activateOffice = e.target.checked);
  document.getElementById('wp-wol')?.addEventListener('change', e => w.wolAuto = e.target.checked);
  document.getElementById('w-ack')?.addEventListener('change', e => { w.wipeAck = e.target.checked; renderWizardTab(); });
  document.getElementById('w-typed')?.addEventListener('input', e => { w.wipeTypedName = e.target.value; const g = document.getElementById('wg'); if (g) g.disabled = !(w.wipeAck && e.target.value.trim()===lab.name && eligible.length); });
  document.getElementById('wp')?.addEventListener('click', () => { w.step--; renderWizardTab(); });
  document.getElementById('wn')?.addEventListener('click', () => { w.step++; renderWizardTab(); });
  document.getElementById('wg')?.addEventListener('click', async () => {
    try {
      if (isWipe) {
        const ch = await api('/api/jobs/wipe/challenge', { method: 'POST', body: JSON.stringify({ labId: lab.id, typedLabName: w.wipeTypedName, targetIds: eligible }) });
        await api('/api/jobs/wipe/execute', { method: 'POST', body: JSON.stringify({ labId: lab.id, challengeToken: ch.challengeToken, acknowledged: true, wipeMethod: w.wipeMethod, targetIds: eligible, transport: w.transport, wolAuto: w.wolAuto }) });
        toast('Guarded wipe job queued.');
      } else {
        const r = await api('/api/jobs', { method: 'POST', body: JSON.stringify({ mode: w.mode, labId: lab.id, imageId: w.imageId, targetIds: eligible, transport: w.transport, wolAuto: w.wolAuto, hostnamePattern: w.hostnamePattern, username: w.username, password: w.password, timezone: w.timezone, partitionLayout: w.partitionLayout, dataPartGb: w.dataPartGb, windowsProductKey: w.windowsProductKey, kmsServer: w.kmsServer, activateOem: w.activateOem, officeProductKey: w.officeProductKey, activateOffice: w.activateOffice, softwareIds: [...w.softwareIds] }) });
        toast(`Launched ${r.jobId} on ${r.targetsQueued} PC(s).`);
      }
      w.step = 1; await refreshSnap(); switchTab('network');
    } catch (e) { toast(e.message, true); }
  });
}

/* -------------------- TAB 5/6/7: SERVICES, AUDIT, SETTINGS -------------------- */
function renderServicesTab() {
  const needsAdmin = state.services.some(s => s.status === 'ELEVATION_REQ');
  document.getElementById('main-content').innerHTML = `
    ${needsAdmin ? `<div class="badge tone-warning" style="padding:8px 12px;display:flex;justify-content:space-between;align-items:center;white-space:normal"><span>Administrator privileges are required to bind UDP 69 (TFTP) and UDP 4011 (ProxyDHCP).</span><button class="btn btn-primary btn-sm" id="btn-uac">Restart as Administrator</button></div>` : ''}
    <div class="card card-flush"><table><thead><tr><th>Service</th><th>Port</th><th>Status</th><th>Detail</th></tr></thead><tbody>${state.services.map(s => `<tr><td><strong>${esc(s.name)}</strong></td><td class="mono">${esc(s.port)}</td><td><span class="badge ${s.status==='RUNNING'||s.status==='READY'?'tone-success':'tone-warning'}">${esc(s.status)}</span></td><td class="muted">${esc(s.stat)}</td></tr>`).join('')}</tbody></table></div>
    <div class="row-flex"><a class="btn btn-sm" href="/api/system/firewall-script?os=windows">${ic('download', 13)} Windows Firewall (.ps1)</a><a class="btn btn-sm" href="/api/system/firewall-script?os=linux">${ic('download', 13)} Linux UFW (.sh)</a></div>
    <div><strong>Dynamic iPXE Boot Script Preview</strong><pre class="code" style="margin-top:4px">${esc(state.ipxeText || '# No device selected')}</pre></div>`;
  document.getElementById('btn-uac')?.addEventListener('click', async () => { try { const r = await api('/api/system/relaunch-admin', { method: 'POST' }); toast(r.message); } catch (e) { toast(e.message, true); } });
}

function renderAuditTab() {
  document.getElementById('main-content').innerHTML = `
    <div class="card card-flush"><div style="padding:7px 10px;border-bottom:1px solid #c5cbd4;font-weight:700">Protected / Excluded MAC List (Master PC &amp; Router)</div><table><thead><tr><th>MAC Address</th><th>IP</th><th>Label</th><th>Lock Level</th></tr></thead><tbody>${state.exclusions.map(e => `<tr><td class="mono">${esc(e.mac_address)}</td><td class="mono">${esc(e.cidr_or_ip||'—')}</td><td>${esc(e.label)}</td><td><span class="badge ${e.locked_by_sys?'tone-error':'tone-warning'}">${e.locked_by_sys?'System Locked':'Admin Lock'}</span></td></tr>`).join('')}</tbody></table></div>
    <div class="card card-flush"><div style="padding:7px 10px;border-bottom:1px solid #c5cbd4;display:flex;justify-content:space-between"><strong>Job &amp; Audit History</strong><a class="link-btn" href="/api/jobs/export">Export CSV</a></div><table><thead><tr><th>ID</th><th>Time</th><th>Lab</th><th>Mode</th><th>Actor</th><th>Note</th></tr></thead><tbody>${state.audit.length ? state.audit.map(r => `<tr><td class="mono">${esc(r.id)}</td><td class="mono">${esc(r.time)}</td><td>${esc(r.lab)}</td><td>${esc(r.mode)}</td><td>${esc(r.by)}</td><td class="muted">${esc(r.note)}</td></tr>`).join('') : `<tr><td colspan="6" class="muted" style="text-align:center;padding:16px">No audit entries yet.</td></tr>`}</tbody></table></div>`;
}

function renderSettingsTab() {
  const st = state.settings, au = state.auth || {};
  document.getElementById('main-content').innerHTML = `
    <div class="grid-2">
      <div class="card" style="display:flex;flex-direction:column;gap:8px"><strong>Database &amp; Storage</strong><div class="soft mono">${esc((st.dbEngine||'sqlite').toUpperCase())} — ${esc(st.dataDir||'')}</div><div class="row-flex"><input id="pg-dsn" class="input mono" style="flex:1" placeholder="postgresql://user:pass@host:5432/labforge" /><button class="btn btn-sm" id="btn-pg">Test</button></div><div class="row-flex"><a class="btn btn-primary btn-sm" href="/api/system/backup-db">Backup SQLite DB</a><button class="btn btn-sm" id="btn-clr">Clear Inventory &amp; Rescan</button></div></div>
      <div class="card" style="display:flex;flex-direction:column;gap:8px"><strong>Admin Authentication (scrypt)</strong><div>Status: <strong>${au.authEnabled ? `Enabled (${esc(au.user||'Signed out')})` : 'Unlocked (Local Mode)'}</strong></div>${au.authEnabled ? `<div class="row-flex"><button class="btn btn-sm" id="btn-lo">Sign Out</button><button class="btn btn-sm" id="btn-ao">Disable Auth</button></div>` : `<form id="f-au" class="row-flex"><input class="input" name="username" value="admin" required /><input class="input" type="password" name="password" placeholder="Min 6 chars" required /><button class="btn btn-primary btn-sm">Enable</button></form>`}</div>
    </div>`;
  document.getElementById('btn-pg').onclick = async () => { try { const r = await api('/api/settings/test-postgres', { method: 'POST', body: JSON.stringify({ dsn: document.getElementById('pg-dsn').value }) }); toast(`Connected: ${r.version}`); } catch (e) { toast(e.message, true); } };
  document.getElementById('btn-clr').onclick = async () => { await api('/api/data/clear', { method: 'POST' }); await triggerRealScan(); };
  document.getElementById('f-au')?.addEventListener('submit', async e => { e.preventDefault(); try { await api('/api/auth/setup', { method: 'POST', body: JSON.stringify(Object.fromEntries(new FormData(e.target))) }); toast('Admin login enabled.'); state.auth = await api('/api/auth/status'); renderSettingsTab(); } catch (err) { toast(err.message, true); } });
  document.getElementById('btn-lo')?.addEventListener('click', async () => { await api('/api/auth/logout', { method: 'POST' }); openLoginModal(); });
  document.getElementById('btn-ao')?.addEventListener('click', async () => { await api('/api/auth/disable', { method: 'POST' }); state.auth = await api('/api/auth/status'); renderSettingsTab(); });
}

/* -------------------- DIALOGS: CLONE, ADD PC, WIFI USB, TOUR -------------------- */
function openCloneDialog(diskIndex) {
  const src = state.masterDisks.find(d => d.index === diskIndex); if (!src) return;
  const sel = getDiskSel(src);
  state.cloneDlg = { srcIdx: diskIndex, dstType: 'lab_slaves', dstIdx: (state.masterDisks.find(x => x.index !== diskIndex && !x.isOsDisk) || {}).index ?? null, copiedParts: (src.partitions || []).filter(p => sel.has(p.number)).map(p => p.number), shrinkToFit: true, align4k: true, verifySha256: true };
  renderCloneDialog();
}

function renderCloneDialog() {
  const cd = state.cloneDlg; if (!cd) return;
  const src = state.masterDisks.find(d => d.index === cd.srcIdx); if (!src) return;
  const sel = getDiskSel(src);
  const copied = cd.copiedParts.map(n => (src.partitions || []).find(p => p.number === n)).filter(Boolean);
  const nonOs = state.masterDisks.filter(d => d.index !== src.index && !d.isOsDisk);
  const m = document.getElementById('modal-overlay'), box = document.getElementById('modal-box');
  box.className = 'dlg-box clone-modal-wide';
  box.innerHTML = `<div class="modal-head"><strong>Clone — Drag partitions to destination disk or click 'Copy Selected Partitions'</strong><button class="btn btn-ghost btn-sm" id="cd-x">${ic('x', 13)}</button></div>
    <div class="modal-body">
      <div class="disk-panel">
        <div class="disk-head"><strong>Source: Disk ${src.index} ${esc(src.partitionStyle)} — ${esc(src.model)} &lt;${fmtShort(src.sizeBytes)}&gt;</strong><div class="row-flex"><select id="cd-src" class="select">${state.masterDisks.map(d => `<option value="${d.index}" ${d.index===src.index?'selected':''}>Disk ${d.index}: ${esc(d.model)}</option>`).join('')}</select><button class="btn btn-sm" id="cd-cp">Copy Selected Partitions</button></div></div>
        <div class="disk-strip">${(src.partitions||[]).map(p => renderPartBox(src, p, sel.has(p.number), { draggable: true })).join('')}</div>
      </div>
      <div class="disk-panel">
        <div class="disk-head"><strong>Destination</strong><div class="row-flex"><label class="row-flex"><input type="radio" name="cd-dt" value="lab_slaves" ${cd.dstType==='lab_slaves'?'checked':''}/> Lab Slave PCs</label><label class="row-flex"><input type="radio" name="cd-dt" value="local_disk" ${cd.dstType==='local_disk'?'checked':''}/> Local Disk</label>${cd.dstType==='local_disk'?`<select id="cd-dst" class="select">${nonOs.map(d=>`<option value="${d.index}" ${Number(cd.dstIdx)===d.index?'selected':''}>Disk ${d.index}: ${esc(d.model)}</option>`).join('')}</select>`:''}<button class="btn btn-sm" id="cd-clr">Clear</button></div></div>
        <div id="cd-dz" class="drop-zone">${copied.length ? `<div class="disk-strip">${copied.map((p,i)=>renderPartBox(src,p,true,{inDrop:true,dropIdx:i})).join('')}</div>` : `<div class="muted" style="text-align:center;padding:20px">Drag partitions here or click Copy Selected Partitions.</div>`}</div>
      </div>
      <div class="daemon-row" style="padding-top:6px;border-top:1px solid #c5cbd4"><div class="row-flex" style="gap:12px"><label class="row-flex"><input type="checkbox" id="cd-sh" ${cd.shrinkToFit?'checked':''}/>Shrink &amp; Fit smaller SSD</label><label class="row-flex"><input type="checkbox" id="cd-al" ${cd.align4k?'checked':''}/>4K Align</label><label class="row-flex"><input type="checkbox" id="cd-sha" ${cd.verifySha256?'checked':''}/>Verify SHA-256</label></div><div class="row-flex"><button class="btn" id="cd-c">Cancel</button><button class="btn btn-primary" id="cd-save" ${!copied.length?'disabled':''}>Finish &amp; Save Plan</button></div></div>
    </div>`;
  m.classList.remove('hidden');
  const close = () => { state.cloneDlg = null; box.className = 'dlg-box'; m.classList.add('hidden'); };
  document.getElementById('cd-x').onclick = close; document.getElementById('cd-c').onclick = close;
  document.getElementById('cd-src').onchange = e => openCloneDialog(Number(e.target.value));
  document.getElementById('cd-cp').onclick = () => { cd.copiedParts = (src.partitions||[]).filter(p => sel.has(p.number)).map(p => p.number); renderCloneDialog(); };
  document.getElementById('cd-clr').onclick = () => { cd.copiedParts = []; renderCloneDialog(); };
  document.querySelectorAll('input[name="cd-dt"]').forEach(r => r.onchange = () => { cd.dstType = r.value; renderCloneDialog(); });
  document.getElementById('cd-dst')?.addEventListener('change', e => { cd.dstIdx = Number(e.target.value); });
  document.getElementById('cd-sh').onchange = e => cd.shrinkToFit = e.target.checked;
  document.getElementById('cd-al').onchange = e => cd.align4k = e.target.checked;
  document.getElementById('cd-sha').onchange = e => cd.verifySha256 = e.target.checked;
  box.querySelectorAll('[data-rmdrop]').forEach(b => b.onclick = e => { e.stopPropagation(); cd.copiedParts.splice(Number(b.dataset.rmdrop), 1); renderCloneDialog(); });
  box.querySelectorAll('[data-dragpart]').forEach(el => el.addEventListener('dragstart', e => e.dataTransfer.setData('text/plain', el.dataset.dragpart)));
  const dz = document.getElementById('cd-dz');
  dz.addEventListener('dragover', e => { e.preventDefault(); dz.classList.add('drag-over'); });
  dz.addEventListener('dragleave', () => dz.classList.remove('drag-over'));
  dz.addEventListener('drop', e => { e.preventDefault(); dz.classList.remove('drag-over'); const raw = e.dataTransfer.getData('text/plain'); if (raw.includes(':')) { const pn = Number(raw.split(':')[1]); if (!cd.copiedParts.includes(pn)) cd.copiedParts.push(pn); renderCloneDialog(); } });
  document.getElementById('cd-save').onclick = async () => {
    try { const r = await api('/api/images/save-clone-plan', { method: 'POST', body: JSON.stringify({ sourceDiskIndex: cd.srcIdx, partitionNumbers: cd.copiedParts, destinationType: cd.dstType, destinationDiskIndex: cd.dstType==='local_disk'?Number(cd.dstIdx):null, shrinkToFit: cd.shrinkToFit, align4k: cd.align4k, verifySha256: cd.verifySha256 }) }); toast(`Saved Clone Plan (${r.selectedCount} part(s)).`); close(); state.images = await api('/api/images'); renderTaskPane(); }
    catch (err) { toast(err.message, true); }
  };
}

function openAddPcModal() {
  const m = document.getElementById('modal-overlay'), box = document.getElementById('modal-box'); box.className = 'dlg-box';
  box.innerHTML = `<div class="modal-head"><strong>Add Lab PC</strong><button class="btn btn-ghost btn-sm" id="mx">${ic('x',13)}</button></div><form id="fp" class="modal-body"><div class="grid-2"><label>Hostname<br/><input class="input w-full" name="hostname" required placeholder="LAB-PC-01"/></label><label>MAC<br/><input class="input w-full mono" name="mac" required placeholder="AA:BB:CC:DD:EE:FF"/></label><label>IP<br/><input class="input w-full mono" name="ip"/></label><label>Link<br/><select class="select w-full" name="linkType"><option value="LAN">Ethernet</option><option value="WIFI">Wi-Fi</option></select></label></div><div class="row-flex" style="justify-content:flex-end"><button type="submit" class="btn btn-primary">Save</button></div></form>`;
  m.classList.remove('hidden'); document.getElementById('mx').onclick = () => m.classList.add('hidden');
  document.getElementById('fp').onsubmit = async e => { e.preventDefault(); try { await api('/api/machines', { method: 'POST', body: JSON.stringify(Object.fromEntries(new FormData(e.target))) }); m.classList.add('hidden'); await refreshSnap(); renderNetworkTab(); } catch (err) { toast(err.message, true); } };
}

function openWifiUsbModal() {
  const m = document.getElementById('modal-overlay'), box = document.getElementById('modal-box'); box.className = 'dlg-box';
  box.innerHTML = `<div class="modal-head"><strong>Create Wi-Fi Bootable USB Bundle</strong><button class="btn btn-ghost btn-sm" id="mx">${ic('x',13)}</button></div><div class="modal-body"><label>Wi-Fi SSID<br/><input id="ws-s" class="input w-full" value="${esc(state.snap?.host?.wifiSsid||'')}"/></label><label>WPA2/WPA3 Password<br/><input id="ws-p" class="input w-full" type="password"/></label><div class="row-flex" style="justify-content:flex-end"><button class="btn btn-primary" id="ws-dl">Download .ZIP</button></div></div>`;
  m.classList.remove('hidden'); document.getElementById('mx').onclick = () => m.classList.add('hidden');
  document.getElementById('ws-dl').onclick = async () => { const res = await fetch('/api/packages/build-wifi-usb', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ssid: document.getElementById('ws-s').value, psk: document.getElementById('ws-p').value, fallbackMode: 'HTTP_UNICAST' }) }); const a = document.createElement('a'); a.href = URL.createObjectURL(await res.blob()); a.download = 'labforge-wifi-bootstrap-bundle.zip'; a.click(); m.classList.add('hidden'); toast('Downloaded Wi-Fi USB bundle.'); };
}

function openTour(i = 0) {
  state.tourStep = i; const st = TOUR_STEPS[i];
  if (state.tab !== st.tab) switchTab(st.tab);
  const m = document.getElementById('modal-overlay'), box = document.getElementById('modal-box'); box.className = 'dlg-box';
  box.innerHTML = `<div class="modal-head"><strong>LabForge Help — ${esc(st.title)}</strong><button class="btn btn-ghost btn-sm" id="ts">${ic('x',13)}</button></div><div class="modal-body"><p style="margin:0;line-height:1.55">${esc(st.body)}</p><div class="daemon-row" style="border-top:1px solid #d5dbe4;padding-top:10px"><span class="muted">Step ${i+1} of ${TOUR_STEPS.length}</span><div class="row-flex">${i>0?`<button class="btn" id="tp">&lt; Back</button>`:''}<button class="btn btn-primary" id="tn">${i<TOUR_STEPS.length-1?'Next &gt;':'Finish'}</button></div></div></div>`;
  m.classList.remove('hidden');
  const end = () => { localStorage.setItem('lf-tour-done', '1'); state.tourStep = null; m.classList.add('hidden'); };
  document.getElementById('ts').onclick = end;
  document.getElementById('tp')?.addEventListener('click', () => openTour(i - 1));
  document.getElementById('tn').onclick = () => i < TOUR_STEPS.length - 1 ? openTour(i + 1) : end();
}

function openAboutModal() {
  const m = document.getElementById('modal-overlay'), box = document.getElementById('modal-box'); box.className = 'dlg-box';
  const info = state.sysInfo || {};
  const repoUrl = info.releasesUrl || 'https://github.com/omkarnarveer/LabForge/releases';
  box.innerHTML = `<div class="modal-head"><strong>About LabForge</strong><button class="btn btn-ghost btn-sm" id="ab-x">${ic('x', 13)}</button></div>
    <div class="modal-body">
      <div class="row-flex" style="gap:12px">
        <img src="/static/labforge-logo.png" alt="LabForge" style="width:52px;height:52px;border:1px solid #c5cbd4" />
        <div>
          <div style="font-size:15px;font-weight:700">LabForge v${esc(info.version || '1.0.0')}</div>
          <div class="muted">Computer Lab OS Deployment &amp; Disk Cloning Suite</div>
          <div class="muted">Edition: <strong>${esc(info.edition || 'portable')}</strong> • DB: <strong>${esc((info.dbEngine || 'sqlite').toUpperCase())}</strong></div>
        </div>
      </div>
      <div class="soft details-kv" style="grid-template-columns:100px 1fr">
        <div class="k">Master Host:</div><div class="v">${esc(info.hostName || '—')} (${esc(info.hostIp || '—')})</div>
        <div class="k">Master MAC:</div><div class="v">${esc(info.hostMac || '—')}</div>
        <div class="k">Data Folder:</div><div class="v">${esc(info.dataDir || '—')}</div>
        <div class="k">License:</div><div class="v">MIT License — © 2026 Omkar Narveer</div>
        <div class="k">Repository:</div><div class="v"><a class="link-btn" style="padding:0" href="${esc(repoUrl)}" target="_blank" rel="noopener">github.com/omkarnarveer/LabForge</a></div>
      </div>
      <div class="daemon-row" style="border-top:1px solid #d5dbe4;padding-top:10px">
        <button class="btn btn-primary" id="ab-upd">${ic('rotateCw', 13)} Check for Updates…</button>
        <button class="btn" id="ab-ok">Close</button>
      </div>
    </div>`;
  m.classList.remove('hidden');
  document.getElementById('ab-x').onclick = () => m.classList.add('hidden');
  document.getElementById('ab-ok').onclick = () => m.classList.add('hidden');
  document.getElementById('ab-upd').onclick = () => checkForUpdatesModal();
}

async function checkForUpdatesModal() {
  const m = document.getElementById('modal-overlay'), box = document.getElementById('modal-box'); box.className = 'dlg-box';
  box.innerHTML = `<div class="modal-head"><strong>Check for Updates</strong><button class="btn btn-ghost btn-sm" id="up-x">${ic('x', 13)}</button></div>
    <div class="modal-body" id="up-body"><div class="row-flex">${ic('rotateCw', 16)}<span>Checking GitHub Releases for LabForge updates…</span></div></div>`;
  m.classList.remove('hidden');
  document.getElementById('up-x').onclick = () => m.classList.add('hidden');
  try {
    const r = await api('/api/system/check-updates');
    const body = document.getElementById('up-body');
    if (!body) return;
    if (!r.ok) {
      body.innerHTML = `<div class="badge tone-warning" style="padding:8px 10px;white-space:normal">${esc(r.error || 'Could not reach GitHub.')}</div>
        <div class="muted">Installed version: <strong>v${esc(r.currentVersion || '1.0.0')}</strong>. On offline/air-gapped labs, download updates manually from GitHub Releases.</div>
        <div class="daemon-row"><a class="link-btn" href="${esc(r.releaseUrl)}" target="_blank" rel="noopener">Open Releases Page</a><button class="btn" id="up-c">Close</button></div>`;
    } else if (r.updateAvailable) {
      const assetsHtml = (r.assets || []).map(a => `<div class="daemon-row" style="border-top:1px solid #e2e6ec;padding-top:5px"><span>${esc(a.name)} <span class="muted">(${fmtShort(a.sizeBytes)})</span></span><a class="link-btn" href="${esc(a.downloadUrl)}" target="_blank" rel="noopener">Download</a></div>`).join('');
      body.innerHTML = `<div class="badge tone-success" style="padding:8px 10px">Update Available: <strong>v${esc(r.latestVersion)}</strong> (current: v${esc(r.currentVersion)})</div>
        ${r.releaseNotes ? `<pre class="code" style="max-height:130px;overflow:auto">${esc(r.releaseNotes)}</pre>` : ''}
        ${assetsHtml ? `<div class="soft">${assetsHtml}</div>` : ''}
        <div class="daemon-row"><a class="btn btn-primary" href="${esc(r.releaseUrl)}" target="_blank" rel="noopener">Open Download Page</a><button class="btn" id="up-c">Close</button></div>`;
    } else {
      body.innerHTML = `<div class="badge tone-success" style="padding:8px 10px">You are running the latest version: <strong>v${esc(r.currentVersion)}</strong></div>
        <div class="muted">Checked GitHub Releases for <code>omkarnarveer/LabForge</code>${r.publishedAt ? ` (latest published ${esc(r.publishedAt.slice(0, 10))})` : ''}.</div>
        <div class="daemon-row"><a class="link-btn" href="${esc(r.releaseUrl)}" target="_blank" rel="noopener">View All Releases</a><button class="btn" id="up-c">Close</button></div>`;
    }
    document.getElementById('up-c').onclick = () => m.classList.add('hidden');
  } catch (err) {
    const body = document.getElementById('up-body');
    if (body) body.innerHTML = `<div class="badge tone-error">${esc(err.message)}</div>`;
  }
}

function openLoginModal() {
  const m = document.getElementById('modal-overlay'), box = document.getElementById('modal-box'); box.className = 'dlg-box';
  box.innerHTML = `<div class="modal-head"><strong>Sign in to LabForge</strong></div><form id="fl" class="modal-body"><input class="input w-full" name="username" value="admin" required/><input class="input w-full" type="password" name="password" placeholder="Password" required/><button type="submit" class="btn btn-primary">Sign In</button></form>`;
  m.classList.remove('hidden');
  document.getElementById('fl').onsubmit = async e => { e.preventDefault(); try { await api('/api/auth/login', { method: 'POST', body: JSON.stringify(Object.fromEntries(new FormData(e.target))) }); m.classList.add('hidden'); refreshSnap(); } catch (err) { toast(err.message, true); } };
}

function setupMenus() {
  const dd = document.getElementById('menu-dropdown');
  const items = {
    file: [['Select ISO / Clone…', pickLocalIso], ['Export Telemetry CSV', () => window.location.href='/api/jobs/export'], ['Backup SQLite DB', () => window.location.href='/api/system/backup-db']],
    view: [['Local Disks', () => switchTab('disks')], ['Live Network', () => switchTab('network')], ['ISO & Software', () => switchTab('images')], ['Logs & Audit', () => switchTab('audit')]],
    deploy: [['Open Setup Wizard', () => switchTab('wizard')], ['Select Windows OS Partitions', selectWindowsOsPartitions], ['Guarded Lab Wipe', () => { state.wizard.mode='WIPE'; switchTab('wizard'); }]],
    network: [['Scan LAN / Wi-Fi Now', triggerRealScan], ['PXE Services & Firewall', () => switchTab('services')]],
    tools: [['Wi-Fi Bootable USB Builder', openWifiUsbModal], ['Settings & Auth', () => switchTab('settings')]],
    help: [['Beginner Tour Guide', () => openTour(0)], ['Check for Updates…', checkForUpdatesModal], ['About LabForge…', openAboutModal]]
  };
  document.querySelectorAll('[data-menu]').forEach(btn => btn.onclick = e => {
    e.stopPropagation();
    const r = btn.getBoundingClientRect();
    dd.style.left = `${r.left}px`; dd.style.top = `${r.bottom}px`;
    dd.innerHTML = items[btn.dataset.menu].map(([lbl], i) => `<button class="menu-item" data-mi="${i}">${lbl}</button>`).join('');
    dd.classList.remove('hidden');
    dd.querySelectorAll('[data-mi]').forEach(mi => mi.onclick = () => { dd.classList.add('hidden'); items[btn.dataset.menu][Number(mi.dataset.mi)][1](); });
  });
  document.addEventListener('click', () => dd.classList.add('hidden'));
}

async function refreshSnap() {
  try { state.snap = await api('/api/snapshot'); renderStatusBar(); if (state.tab === 'network') renderNetworkTab(); } catch (_) {}
}

function renderMain() {
  ({ disks: renderDisksTab, network: renderNetworkTab, images: renderImagesTab, wizard: renderWizardTab, services: renderServicesTab, audit: renderAuditTab, settings: renderSettingsTab })[state.tab]();
}

async function boot() {
  document.querySelectorAll('[data-icon]').forEach(el => { el.innerHTML = ic(el.dataset.icon, 22); });
  setupMenus();
  document.getElementById('rib-scan').onclick = triggerRealScan;
  document.getElementById('rib-iso').onclick = pickLocalIso;
  document.getElementById('rib-deploy').onclick = () => switchTab('wizard');
  document.getElementById('rib-usb').onclick = openWifiUsbModal;
  document.getElementById('rib-defaults').onclick = () => switchTab('settings');
  document.getElementById('rib-updates').onclick = checkForUpdatesModal;
  document.getElementById('rib-admin').onclick = () => switchTab('services');
  document.getElementById('rib-help').onclick = () => openTour(0);
  document.getElementById('modal-overlay').onclick = e => { if (e.target.id === 'modal-overlay' && state.tourStep === null) { state.cloneDlg = null; document.getElementById('modal-box').className = 'dlg-box'; e.target.classList.add('hidden'); } };

  [state.sysInfo, state.auth, state.labs, state.exclusions, state.snap, state.images, state.audit] = await Promise.all([
    api('/api/system/info'), api('/api/auth/status'), api('/api/labs'), api('/api/exclusions'), api('/api/snapshot'), api('/api/images'), api('/api/audit')
  ]);
  await switchTab('disks');
  if (state.auth.authEnabled && !state.auth.authenticated) openLoginModal();
  else if (!localStorage.getItem('lf-tour-done')) openTour(0);
  setInterval(refreshSnap, 3500);
}
boot();
