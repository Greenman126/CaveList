/* CaveList – one small app for all rankings (no build step, no dependencies).
   Views live in the URL hash:  #/world/longest?type=lava&q=kentucky&units=imperial  */
(() => {
  'use strict';

  const $ = (s, el = document) => el.querySelector(s);
  const FT = 3.28084, MI = 0.000621371, FT2 = 10.7639, FT3 = 35.3147;
  const isUSA = c => c === 'USA' || c === 'United States';

  const TYPES = [
    ['all', 'All'], ['limestone', 'Limestone'], ['gypsum', 'Gypsum'], ['lava', 'Lava'], ['underwater', 'Underwater'],
    ['sea', 'Sea'], ['salt', 'Salt'], ['sandstone_quartzite', 'Sandstone/Quartzite'], ['piping', 'Piping'],
    ['conglomerate_schist', 'Conglomerate/Schist'], ['talus', 'Talus'], ['chalk_tufa', 'Chalk/Tufa'], ['ice', 'Ice']
  ];
  const TYPE_LABEL = Object.fromEntries(TYPES);

  // ---------- view definitions ----------
  const VIEWS = {
    'world/longest': { title: 'Longest Caves', scope: 'world', set: 'caves', rank: 'length', types: true },
    'world/deepest': { title: 'Deepest Caves', scope: 'world', set: 'caves', rank: 'depth', types: true },
    'world/pits': { title: 'Deepest Pits', scope: 'world', set: 'pits', minDepth: 250, note: 'Pits and climbs of 250 m or more.' },
    'world/speleothems': { title: 'Longest Cave Formations', scope: 'world', set: 'features', note: 'Speleothems · compiled by Dave Bunnell · updated 3 Oct 2026' },
    'world/chambers': { title: 'Largest Chambers (by area)', scope: 'world', set: 'chambers', group: 'chambers', dtype: 'Chamber (Area Rank)', rankKey: 'area_m2' },
    'world/volume': { title: 'Largest Chambers (by volume)', scope: 'world', set: 'chambers', group: 'chambers', dtype: 'Chamber (Volume Rank)', rankKey: 'volume_million_m3' },
    'world/passages': { title: 'Largest Trunk Passages', scope: 'world', set: 'chambers', group: 'chambers', dtype: 'Trunk', rankKey: 'volume_million_m3' },
    'usa/longest': { title: 'Longest Caves', scope: 'usa', set: 'caves', rank: 'length', types: true },
    'usa/deepest': { title: 'Deepest Caves', scope: 'usa', set: 'caves', rank: 'depth', types: true },
    'usa/pits': { title: 'Pits & Dome Climbs', scope: 'usa', set: 'pits' }
  };

  // ---------- columns ----------
  // kind: text | len | dep | area | vol | height | num ; sort = key used for sorting
  const COLS = {
    caves: [
      { id: 'rank', label: '#', kind: 'rank', sort: 'rank', always: true },
      { id: 'cave_name', label: 'Name', sort: 'cave_name', always: true },
      { id: 'country', label: 'Country', sort: 'country', scope: 'world' },
      { id: 'state', label: 'State / Province', sort: 'state' },
      { id: 'county', label: 'County', sort: 'county', hide: true },
      { id: 'length_meters', label: 'Length', kind: 'len', sort: 'length_meters', num: true },
      { id: 'depth_meters', label: 'Depth', kind: 'dep', sort: 'depth_meters', num: true },
      { id: 'type', label: 'Type', kind: 'type', sort: 'type' },
      { id: 'source', label: 'Source', sort: 'source', hide: true },
      { id: 'date', label: 'Date', sort: 'date', hide: true },
      { id: 'comment', label: 'Comment', sort: 'comment', hide: true }
    ],
    pits: [
      { id: 'rank', label: '#', kind: 'rank', sort: 'rank', always: true },
      { id: 'Cave', label: 'Cave', sort: 'Cave', always: true },
      { id: 'Name', label: 'Pit / Climb', sort: 'Name' },
      { id: 'Meters', label: 'Depth', kind: 'dep', sort: 'Meters', num: true },
      { id: 'Freefall', label: 'Freefall', kind: 'dep', sort: 'Freefall', num: true },
      { id: 'Country', label: 'Country', sort: 'Country', scope: 'world' },
      { id: 'State', label: 'State / Province', sort: 'State' },
      { id: 'County', label: 'County', sort: 'County', hide: true },
      { id: 'Source', label: 'Source', sort: 'Source', hide: true },
      { id: 'Updated', label: 'Updated', sort: 'Updated', hide: true },
      { id: 'Comment', label: 'Comment', sort: 'Comment', hide: true }
    ],
    features: [
      { id: 'feature', label: 'Feature', sort: 'feature', always: true },
      { id: 'measure', label: 'Length', sort: 'meters', num: true },
      { id: 'location', label: 'Location', sort: 'location' },
      { id: 'note', label: 'Note', sort: 'note', hide: true }
    ],
    chambers: [
      { id: 'rank', label: '#', kind: 'rank', sort: 'rank', always: true },
      { id: 'cave_name', label: 'Cave / Chamber', sort: 'cave_name', always: true },
      { id: 'country', label: 'Country', sort: 'country' },
      { id: 'area_m2', label: 'Area', kind: 'area', sort: 'area_m2', num: true },
      { id: 'volume_million_m3', label: 'Volume', kind: 'vol', sort: 'volume_million_m3', num: true },
      { id: 'height_m', label: 'Height', kind: 'height', sort: 'height_m', num: true },
      { id: 'dimensions_str', label: 'L × W × H (m)', sort: 'dimensions_str' },
      { id: 'data_type', label: 'Kind', sort: 'data_type', hide: true },
      { id: 'source', label: 'Source', sort: 'source', hide: true },
      { id: 'date', label: 'Date', sort: 'date', hide: true }
    ]
  };
  // fields that count as the "headline" (bold) metric per view
  const PRIMARY = { 'world/longest': 'length_meters', 'usa/longest': 'length_meters', 'world/deepest': 'depth_meters', 'usa/deepest': 'depth_meters', 'world/pits': 'Meters', 'usa/pits': 'Meters', 'world/chambers': 'area_m2', 'world/volume': 'volume_million_m3', 'world/passages': 'volume_million_m3' };

  // ---------- state ----------
  const store = { caves: null, pits: null, chambers: null, features: null, meta: null };
  let view = 'world/longest';
  let S = {};               // per-view state from the URL
  // localStorage can throw (private mode, blocked cookies) or hold junk; never let that kill the page
  const lsGet = k => { try { return localStorage.getItem(k); } catch { return null; } };
  const lsSet = (k, v) => { try { localStorage.setItem(k, v); } catch { /* ignore */ } };
  let units = lsGet('cl-units') === 'imperial' ? 'imperial' : 'metric';
  let shownCols = (() => { try { const o = JSON.parse(lsGet('cl-cols')); return o && typeof o === 'object' && !Array.isArray(o) ? o : {}; } catch { return {}; } })();

  // ---------- helpers ----------
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const norm = s => String(s ?? '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  const toNum = v => { const n = parseFloat(v); return Number.isFinite(n) && n !== 0 ? n : null; };
  const fmt = (n, d = 2) => n.toLocaleString(undefined, { maximumFractionDigits: d });

  function cell(col, rec) {
    const v = rec[col.id];
    switch (col.kind) {
      case 'len': { const n = toNum(v); return n == null ? '<span class="na">–</span>' : units === 'metric' ? (n >= 10000 ? `${fmt(n / 1000, 2)} km` : `${fmt(n, 1)} m`) : `${fmt(n * MI, n * MI >= 10 ? 1 : 2)} mi`; }
      case 'dep': { const n = toNum(v); return n == null ? '<span class="na">–</span>' : units === 'metric' ? `${fmt(n, 1)} m` : `${fmt(Math.round(n * FT), 0)} ft`; }
      case 'area': { const n = toNum(v); return n == null ? '<span class="na">–</span>' : units === 'metric' ? `${fmt(n, 0)} m²` : `${fmt(Math.round(n * FT2), 0)} ft²`; }
      case 'vol': { const n = toNum(v); return n == null ? '<span class="na">–</span>' : units === 'metric' ? `${fmt(n, 2)} M m³` : `${fmt(n * FT3, 1)} M ft³`; }
      case 'height': { const n = toNum(v); return n == null ? '<span class="na">–</span>' : units === 'metric' ? `${fmt(n, 0)} m` : `${fmt(Math.round(n * FT), 0)} ft`; }
      case 'type': return v ? `<span class="badge t-${esc(v)}">${esc(TYPE_LABEL[v] || v)}</span>` : '<span class="na">limestone</span>';
      case 'rank': return `<strong>${rec.rank}</strong>`;
      default: return v ? esc(v) : '<span class="na">–</span>';
    }
  }

  // plain-text value for CSV
  function plain(col, rec) {
    const v = rec[col.id];
    if (col.kind === 'rank') return rec.rank;
    if (['len', 'dep', 'area', 'vol', 'height'].includes(col.kind)) return toNum(v) ?? '';
    return v ?? '';
  }

  // ---------- URL state ----------
  function parseHash() {
    const h = location.hash.replace(/^#\/?/, '');
    const [path, qs] = h.split('?');
    const v = VIEWS[path] ? path : 'world/longest';
    const p = new URLSearchParams(qs || '');
    const set = VIEWS[v].set;
    const type = p.get('type') || 'all';
    const sort = p.get('sort') || '';
    const per = p.get('per') || '100';
    const min = parseFloat(p.get('min'));
    return {
      view: v,
      s: {
        q: p.get('q') || '',
        type: TYPES.some(([k]) => k === type) ? type : 'all',
        country: p.get('country') || '', state: p.get('state') || '',
        min: Number.isFinite(min) && min > 0 ? String(min) : '',
        sort: COLS[set].some(c => c.sort === sort) ? sort : '',
        dir: p.get('dir') === 'asc' || p.get('dir') === 'desc' ? p.get('dir') : '',
        page: Math.max(1, parseInt(p.get('page') || '1', 10) || 1),
        per: ['50', '100', '250', '500', 'all'].includes(per) ? per : '100'
      }
    };
  }
  function writeHash(replace = true) {
    const p = new URLSearchParams();
    for (const k of ['q', 'type', 'country', 'state', 'min', 'sort', 'dir']) if (S[k] && !(k === 'type' && S[k] === 'all')) p.set(k, S[k]);
    if (S.page > 1) p.set('page', S.page);
    if (S.per !== '100') p.set('per', S.per);
    const url = `#/${view}${p.toString() ? '?' + p : ''}`;
    if (replace) history.replaceState(null, '', url); else location.hash = url;
  }

  // ---------- data pipeline ----------
  function baseRows() {
    const def = VIEWS[view];
    let rows = store[def.set];
    if (def.scope === 'usa') rows = rows.filter(r => isUSA(r.country ?? r.Country));
    return rows;
  }

  function compute() {
    const def = VIEWS[view];
    const set = def.set;
    const f = set === 'caves' ? { country: 'country', state: 'state', type: 'type' } : set === 'pits' ? { country: 'Country', state: 'State' } : { country: 'country' };
    const rankKey = set === 'caves' ? (def.rank === 'depth' ? 'depth_meters' : 'length_meters') : set === 'pits' ? 'Meters' : set === 'features' ? 'meters' : def.rankKey;
    let rows = baseRows().slice();

    if (def.dtype) rows = rows.filter(r => r.data_type === def.dtype);
    if (def.minDepth) rows = rows.filter(r => (toNum(r.Meters) ?? 0) >= def.minDepth);
    // a depth (or length) ranking only lists records that actually have that measurement
    rows = rows.filter(r => toNum(r[rankKey]) != null);
    if (def.types && S.type !== 'all') {
      rows = rows.filter(r => { const t = r.type || 'limestone'; return t === S.type; });
    }
    if (S.country && f.country) rows = rows.filter(r => r[f.country] === S.country);
    if (S.state && f.state) rows = rows.filter(r => r[f.state] === S.state);
    const min = parseFloat(S.min);
    if (Number.isFinite(min) && min > 0) {
      const factor = (set === 'caves' && def.rank === 'length') ? (units === 'metric' ? 1000 : 1 / MI) : (set === 'chambers' ? (def.rankKey === 'area_m2' ? 1000 : 1) : units === 'metric' ? 1 : 1 / FT);
      rows = rows.filter(r => (toNum(r[rankKey]) ?? -1) >= min * factor);
    }

    // rank = position after category filters but before text search (same as the old site)
    rows.sort((a, b) => (toNum(b[rankKey]) ?? -Infinity) - (toNum(a[rankKey]) ?? -Infinity));
    rows.forEach((r, i) => { r.rank = i + 1; });

    const q = norm(S.q).trim();
    if (q) {
      const keys = set === 'features' ? ['feature', 'location', 'measure', 'note'] : set === 'caves' ? ['cave_name', 'country', 'state', 'county', 'source'] : set === 'pits' ? ['Cave', 'Name', 'Country', 'State', 'County', 'Source'] : ['cave_name', 'country', 'source'];
      rows = rows.filter(r => keys.some(k => norm(r[k]).includes(q)));
    }

    const sk = S.sort || 'rank';
    const dir = S.dir === 'asc' ? 1 : S.dir === 'desc' ? -1 : (sk === 'rank' ? 1 : (COLS[set].find(c => c.sort === sk)?.num ? -1 : 1));
    if (!(sk === 'rank' && dir === 1)) {
      const numeric = COLS[set].find(c => c.sort === sk)?.num;
      rows.sort((a, b) => {
        if (sk === 'rank') return (a.rank - b.rank) * dir;
        if (numeric) { const x = toNum(a[sk]), y = toNum(b[sk]); if (x == null && y == null) return 0; if (x == null) return 1; if (y == null) return -1; return (x - y) * dir; }
        return String(a[sk] ?? '').localeCompare(String(b[sk] ?? ''), undefined, { sensitivity: 'base', numeric: true }) * dir;
      });
    }
    return rows;
  }

  // ---------- render ----------
  function visibleCols() {
    const set = VIEWS[view].set, def = VIEWS[view];
    return COLS[set].filter(c => {
      if (c.scope === 'world' && def.scope === 'usa') return false;
      if (set === 'caves' && c.id === 'depth_meters' && def.rank === 'length' && false) return false;
      if (c.always) return true;
      const k = `${set}.${c.id}`;
      return k in shownCols ? shownCols[k] : !c.hide;
    });
  }

  function render() {
    const def = VIEWS[view];
    const rows = compute();
    const cols = visibleCols();
    const prim = PRIMARY[view];
    const per = S.per === 'all' ? rows.length || 1 : parseInt(S.per, 10);
    const pages = Math.max(1, Math.ceil(rows.length / per));
    if (S.page > pages) S.page = pages;
    const slice = S.per === 'all' ? rows : rows.slice((S.page - 1) * per, S.page * per);
    const sk = S.sort || 'rank';
    const dirNow = S.dir || (sk === 'rank' ? 'asc' : (COLS[def.set].find(c => c.sort === sk)?.num ? 'desc' : 'asc'));

    $('#thead').innerHTML = '<tr>' + cols.map(c => {
      const active = sk === c.sort;
      return `<th scope="col" aria-sort="${active ? (dirNow === 'asc' ? 'ascending' : 'descending') : 'none'}" class="${c.num || c.kind === 'rank' ? 'num' : ''}">
        <button type="button" data-sort="${c.sort}" class="sortbtn${active ? ' on ' + dirNow : ''}">${esc(c.label)}</button></th>`;
    }).join('') + '</tr>';

    $('#tbody').innerHTML = slice.length ? slice.map(r =>
      '<tr>' + cols.map(c => `<td data-label="${esc(c.label)}" class="${c.num || c.kind === 'rank' ? 'num' : ''}${c.id === prim ? ' primary' : ''}${c.id === 'cave_name' || c.id === 'Cave' ? ' name' : ''}">${cell(c, r)}</td>`).join('') + '</tr>'
    ).join('') : `<tr><td colspan="${cols.length}" class="empty">No matches. Try clearing a filter.</td></tr>`;

    const from = rows.length ? (S.per === 'all' ? 1 : (S.page - 1) * per + 1) : 0;
    const to = S.per === 'all' ? rows.length : Math.min(rows.length, S.page * per);
    $('#count').textContent = `${rows.length.toLocaleString()} ${rows.length === 1 ? 'result' : 'results'}` + (rows.length ? ` · showing ${from.toLocaleString()}–${to.toLocaleString()}` : '');

    // pager
    const pg = $('#pager');
    pg.innerHTML = '';
    if (pages > 1) {
      const mk = (t, p, dis) => { const b = document.createElement('button'); b.textContent = t; b.disabled = dis; b.className = 'btn'; b.onclick = () => { S.page = p; writeHash(); render(); window.scrollTo({ top: $('#results').offsetTop - 10, behavior: 'smooth' }); }; return b; };
      pg.append(mk('« First', 1, S.page === 1), mk('‹ Prev', S.page - 1, S.page === 1));
      const info = document.createElement('span'); info.className = 'pageinfo'; info.textContent = `Page ${S.page} of ${pages}`; pg.append(info);
      pg.append(mk('Next ›', S.page + 1, S.page === pages), mk('Last »', pages, S.page === pages));
    }
    writeHash();
  }

  function buildControls() {
    const def = VIEWS[view], set = def.set;
    $('#viewtitle').textContent = `${def.scope === 'usa' ? 'USA' : 'Worldwide'} · ${def.title}`;
    document.title = `${def.scope === 'usa' ? 'USA' : 'World'} ${def.title} · long.caves`;
    $('#viewnote').textContent = def.note || '';
    const scope = def.scope, cat = def.group || view.split('/')[1];
    document.querySelectorAll('[data-cat]').forEach(a => {
      const v = `${scope}/${a.dataset.cat}`;
      a.hidden = !VIEWS[v]; a.href = `#/${v}`; a.tabIndex = VIEWS[v] ? 0 : -1; a.setAttribute('aria-hidden', VIEWS[v] ? 'false' : 'true');
      a.classList.toggle('active', a.dataset.cat === cat);
      if (a.dataset.cat === cat) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    });
    document.querySelectorAll('[data-scope]').forEach(a => {
      const v = VIEWS[`${a.dataset.scope}/${cat}`] ? `${a.dataset.scope}/${cat}` : `${a.dataset.scope}/longest`;
      a.href = `#/${v}`; a.classList.toggle('on', a.dataset.scope === scope);
    });

    // chamber ranking switcher (area / volume / trunk passages)
    const rw = $('#rankwrap');
    rw.hidden = def.group !== 'chambers';
    if (def.group === 'chambers') {
      $('#rank').innerHTML = Object.entries(VIEWS).filter(([, v]) => v.group === 'chambers')
        .map(([k, v]) => `<option value="${k}"${k === view ? ' selected' : ''}>${esc(v.title)}</option>`).join('');
    }
    // cave type dropdown
    const tw = $('#typewrap');
    tw.hidden = !def.types;
    if (def.types) {
      const base = store.caves.filter(r => def.scope !== 'usa' || isUSA(r.country));
      const have = new Set(base.map(r => r.type || 'limestone'));
      $('#type').innerHTML = TYPES.filter(([k]) => k === 'all' || have.has(k)).map(([k, l]) =>
        `<option value="${k}"${S.type === k ? ' selected' : ''}>${l === 'All' ? 'All types' : l}</option>`).join('');
    }

    // country / state selects
    const rows = baseRows();
    const key = { country: set === 'caves' ? 'country' : set === 'pits' ? 'Country' : 'country', state: set === 'caves' ? 'state' : 'State' };
    const cSel = $('#country'), sSel = $('#state');
    const hasCountry = def.scope === 'world' && set !== 'features';
    const hasState = set !== 'chambers' && set !== 'features';
    cSel.parentElement.hidden = !hasCountry;
    sSel.parentElement.hidden = !hasState;
    if (hasCountry) {
      const cs = [...new Set(rows.map(r => r[key.country]).filter(Boolean))].sort((a, b) => a.localeCompare(b));
      cSel.innerHTML = '<option value="">All countries</option>' + cs.map(c => `<option${S.country === c ? ' selected' : ''}>${esc(c)}</option>`).join('');
    }
    if (hasState) {
      const src = S.country ? rows.filter(r => r[key.country] === S.country) : rows;
      const ss = [...new Set(src.map(r => r[key.state]).filter(Boolean))].sort((a, b) => a.localeCompare(b));
      sSel.innerHTML = `<option value="">All ${def.scope === 'usa' ? 'states' : 'states / provinces'}</option>` + ss.map(c => `<option${S.state === c ? ' selected' : ''}>${esc(c)}</option>`).join('');
      if (S.state && !ss.includes(S.state)) { S.state = ''; }
    }
    $('#q').value = S.q;
    $('#minlabel').textContent = set === 'caves' && def.rank === 'length' ? (units === 'metric' ? 'Min length (km)' : 'Min length (mi)') : set === 'chambers' ? (def.rankKey === 'area_m2' ? 'Min area (thousand m²)' : 'Min volume (million m³)') : (units === 'metric' ? 'Min depth (m)' : 'Min depth (ft)');
    $('#min').value = S.min;
    $('#min').parentElement.hidden = set === 'features';   // nothing to threshold on in the formations list
    $('#per').value = S.per;
    $('#unitbtn').textContent = units === 'metric' ? 'Show imperial (mi / ft)' : 'Show metric (m)';

    // column picker
    $('#colmenu').innerHTML = COLS[set].filter(c => !c.always && !(c.scope === 'world' && def.scope === 'usa')).map(c => {
      const k = `${set}.${c.id}`; const on = k in shownCols ? shownCols[k] : !c.hide;
      return `<label><input type="checkbox" data-col="${k}"${on ? ' checked' : ''}> ${esc(c.label)}</label>`;
    }).join('');
  }

  function route() {
    const r = parseHash();
    view = r.view; S = r.s;
    if (!store[VIEWS[view].set]) return;
    buildControls();
    render();
  }

  // ---------- events ----------
  function bind() {
    window.addEventListener('hashchange', route);
    const cp = $('.colpicker');
    document.addEventListener('click', e => { if (cp.open && !cp.contains(e.target)) cp.open = false; });
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && cp.open) { cp.open = false; cp.querySelector('summary').focus(); } });
    let t;
    $('#q').addEventListener('input', e => { clearTimeout(t); t = setTimeout(() => { S.q = e.target.value; S.page = 1; render(); }, 120); });
    $('#min').addEventListener('input', e => { clearTimeout(t); t = setTimeout(() => { S.min = e.target.value; S.page = 1; render(); }, 200); });
    $('#country').addEventListener('change', e => { S.country = e.target.value; S.state = ''; S.page = 1; buildControls(); render(); });
    $('#state').addEventListener('change', e => { S.state = e.target.value; S.page = 1; render(); });
    $('#per').addEventListener('change', e => { S.per = e.target.value; S.page = 1; render(); });
    $('#rank').addEventListener('change', e => { location.hash = '#/' + e.target.value; });
    $('#type').addEventListener('change', e => { S.type = e.target.value; S.page = 1; render(); });
    $('#thead').addEventListener('click', e => {
      const b = e.target.closest('[data-sort]'); if (!b) return;
      const k = b.dataset.sort; const col = COLS[VIEWS[view].set].find(c => c.sort === k);
      const curKey = S.sort || 'rank'; const curDir = S.dir || (curKey === 'rank' ? 'asc' : (COLS[VIEWS[view].set].find(c => c.sort === curKey)?.num ? 'desc' : 'asc'));
      if (curKey === k) S.dir = curDir === 'asc' ? 'desc' : 'asc'; else { S.sort = k; S.dir = col?.num ? 'desc' : 'asc'; }
      if (k === 'rank' && S.dir === 'asc') { S.sort = ''; S.dir = ''; }
      S.page = 1; render();
    });
    $('#unitbtn').addEventListener('click', () => {
      const m = parseFloat(S.min), d = VIEWS[view], isLen = d.set === 'caves' && d.rank === 'length';
      const to = units === 'metric' ? 'imperial' : 'metric';
      if (Number.isFinite(m) && d.set !== 'chambers') {   // keep the user's threshold, convert it (km<->mi, m<->ft)
        const f = isLen ? (to === 'imperial' ? 0.621371 : 1 / 0.621371) : (to === 'imperial' ? FT : 1 / FT);
        S.min = String(Math.round(m * f * 100) / 100);
      }
      units = to; lsSet('cl-units', units); buildControls(); render();
    });
    $('#reset').addEventListener('click', () => { S = { q: '', type: 'all', country: '', state: '', min: '', sort: '', dir: '', page: 1, per: '100' }; buildControls(); render(); });
    $('#colmenu').addEventListener('change', e => { const c = e.target.closest('[data-col]'); if (!c) return; shownCols[c.dataset.col] = c.checked; lsSet('cl-cols', JSON.stringify(shownCols)); render(); });
    $('#csv').addEventListener('click', () => {
      const rows = compute(), cols = visibleCols();
      const q = v => { v = String(v ?? ''); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
      const csv = [cols.map(c => q(c.label + (['len', 'dep', 'height'].includes(c.kind) ? ' (m)' : c.kind === 'area' ? ' (m2)' : c.kind === 'vol' ? ' (million m3)' : ''))).join(',')]
        .concat(rows.map(r => cols.map(c => q(plain(c, r))).join(','))).join('\n');
      const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\ufeff' + csv], { type: 'text/csv' }));
      a.download = `cavelist-${view.replace('/', '-')}.csv`; a.click(); URL.revokeObjectURL(a.href);
    });
    $('#copylink').addEventListener('click', async e => {
      try { await navigator.clipboard.writeText(location.href); e.target.textContent = 'Link copied'; setTimeout(() => e.target.textContent = 'Copy link', 1500); } catch { prompt('Copy this link', location.href); }
    });
  }

  async function init() {
    bind();
    const get = f => fetch(f).then(r => { if (!r.ok) throw new Error(f); return r.json(); });
    try {
      const [c, p, ch, sp, meta] = await Promise.all([get('caves_data.json'), get('pits_data.json'), get('chambers_data.json'), get('speleothems_data.json'), get('meta.json').catch(() => null)]);
      // superseded = renamed/stale rows kept in the data file but never ranked
      store.caves = c.data.filter(r => r.status !== 'superseded'); store.pits = p.data; store.chambers = ch.data; store.features = sp.data; store.meta = meta;
    } catch (e) {
      $('#tbody').innerHTML = '<tr><td class="empty">Could not load the data files. If you opened this page straight from disk, serve it over http instead.</td></tr>';
      return;
    }
    if (store.meta) { const m = $('#meta'); m.hidden = false; m.textContent = `Data refreshed ${store.meta.updated} · ${store.caves.length.toLocaleString()} caves · ${store.pits.length.toLocaleString()} pits and climbs`; }
    route();
  }
  document.addEventListener('DOMContentLoaded', init);
})();
