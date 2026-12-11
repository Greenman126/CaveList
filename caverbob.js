/* "Caverbob style": the same data, laid out like the old caverbob.com Excel pages. */
(() => {
  'use strict';
  const MI = 0.000621371, FT = 3.28084;
  const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const TYPE = { lava: 'Lava Tube', underwater: 'Underwater', gypsum: 'Gypsum', sea: 'Sea Cave', salt: 'Salt', ice: 'Ice', piping: 'Piping', talus: 'Talus', chalk_tufa: 'Chalk/Tufa', sandstone_quartzite: 'Sandstone/Quartzite', conglomerate_schist: 'Conglomerate/Schist' };
  const isUSA = c => c === 'USA' || c === 'United States';
  const num = v => { const n = parseFloat(v); return Number.isFinite(n) && n !== 0 ? n : null; };
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const $ = s => document.querySelector(s);

  function fmtDate(d) {                     // "2026-08" -> "Aug-26", "8/15/2022" -> "Aug-22"
    if (!d) return '';
    let m = /^(\d{4})-(\d{1,2})/.exec(d);
    if (m) return `${MON[+m[2] - 1] || ''}-${m[1].slice(2)}`;
    m = /^(\d{1,2})\/\d{1,2}\/(\d{4})/.exec(d);
    return m ? `${MON[+m[1] - 1] || ''}-${m[2].slice(2)}` : d;
  }
  const name = r => r.cave_name + (TYPE[r.type] ? `   (${TYPE[r.type]})` : '');
  const int = n => n == null ? '' : Math.round(n).toLocaleString('en-US').replace(/,/g, '');
  const f = (n, d) => n == null ? '' : n.toFixed(d);

  // each list: banner lines + columns [header1, header2, cellFn, class, sortKey]
  const caveCols = world => [
    ['', '#', (r, i) => i + 1, 'c'],
    ['', 'CAVE NAME', r => name(r), 'l', 'cave_name'],
    ...(world ? [['', 'COUNTRY', r => r.country, 'l', 'country']] : []),
    ['', 'STATE', r => r.state, 'l', 'state'],
    ['', 'COUNTY', r => r.county, 'l', 'county'],
    ['LENGTH', 'MILES', r => f(num(r.length_meters) * MI || null, 3), 'c b', 'length_meters'],
    ['LENGTH', 'METERS', r => int(num(r.length_meters)), 'c', 'length_meters'],
    ['DEPTH', 'FEET', r => num(r.depth_meters) == null ? '0' : int(num(r.depth_meters) * FT), 'c', 'depth_meters'],
    ['DEPTH', 'METERS', r => num(r.depth_meters) == null ? '0.0' : f(num(r.depth_meters), 1), 'c', 'depth_meters'],
    ['', 'SOURCE', r => r.source, 'l', 'source'],
    ['', 'DATE', r => fmtDate(r.date), 'c', 'date']
  ];
  const LISTS = {
    'usa-long': { label: 'USA Longest', set: 'caves', filter: r => isUSA(r.country) && num(r.length_meters) >= 1609.344, key: 'length_meters', cols: caveCols(false),
      lines: [['title', 'USA LONGEST CAVES   Originally compiled by Bob Gulden'], ['title', 'Caves Mapped/Surveyed at 1 mile+ in length (5280 feet, 1609 meters)']] },
    'usa-deep': { label: 'USA Deepest', set: 'caves', filter: r => isUSA(r.country) && num(r.depth_meters), key: 'depth_meters', cols: caveCols(false),
      lines: [['title', 'USA DEEPEST CAVES   Originally compiled by Bob Gulden']] },
    'world-long': { label: 'World Longest', set: 'caves', filter: r => num(r.length_meters), key: 'length_meters', cols: caveCols(true),
      lines: [['title', 'WORLD LONGEST CAVES   Originally compiled by Bob Gulden']] },
    'world-deep': { label: 'World Deepest', set: 'caves', filter: r => num(r.depth_meters), key: 'depth_meters', cols: caveCols(true),
      lines: [['title', 'WORLD DEEPEST CAVES   Originally compiled by Bob Gulden']] },
    'pits': { label: 'Pits & Climbs', set: 'pits', filter: r => num(r.Meters), key: 'Meters',
      cols: [
        ['', '#', (r, i) => i + 1, 'c'], ['', 'CAVE', r => r.Cave, 'l', 'Cave'], ['', 'PIT / CLIMB', r => r.Name, 'l', 'Name'],
        ['', 'COUNTRY', r => r.Country, 'l', 'Country'], ['', 'STATE', r => r.State, 'l', 'State'], ['', 'COUNTY', r => r.County, 'l', 'County'],
        ['DEPTH', 'FEET', r => int(num(r.Meters) * FT), 'c b', 'Meters'], ['DEPTH', 'METERS', r => f(num(r.Meters), 1), 'c', 'Meters'],
        ['FREEFALL', 'METERS', r => f(num(r.Freefall), 1), 'c', 'Freefall'],
        ['', 'SOURCE', r => r.Source, 'l', 'Source'], ['', 'DATE', r => fmtDate(r.Updated), 'c', 'Updated']],
      lines: [['title', 'DEEPEST PITS AND DOME CLIMBS   Originally compiled by Bob Gulden']] },
    'chambers': { label: 'Chambers (area)', set: 'chambers', filter: r => r.data_type === 'Chamber (Area Rank)', key: 'area_m2',
      cols: [
        ['', '#', (r, i) => i + 1, 'c'], ['', 'CAVE / CHAMBER', r => r.cave_name, 'l', 'cave_name'], ['', 'COUNTRY', r => r.country, 'l', 'country'],
        ['', 'KIND', r => r.data_type, 'l', 'data_type'],
        ['AREA', 'SQ METERS', r => int(num(r.area_m2)), 'c b', 'area_m2'], ['VOLUME', 'MILLION M3', r => f(num(r.volume_million_m3), 2), 'c', 'volume_million_m3'],
        ['L x W x H', 'METERS', r => r.dimensions_str, 'c', 'dimensions_str'],
        ['', 'SOURCE', r => r.source, 'l', 'source'], ['', 'DATE', r => fmtDate(r.date), 'c', 'date']],
      lines: [['title', 'LARGEST CAVE CHAMBERS BY AREA   Originally compiled by Bob Gulden']] },
        'volume': { label: 'Chambers (volume)', set: 'chambers', filter: r => r.data_type === 'Chamber (Volume Rank)', key: 'volume_million_m3',
      cols: [
        ['', '#', (r, i) => i + 1, 'c'], ['', 'CAVE / CHAMBER', r => r.cave_name, 'l', 'cave_name'], ['', 'COUNTRY', r => r.country, 'l', 'country'],
        ['', 'KIND', r => r.data_type, 'l', 'data_type'],
        ['AREA', 'SQ METERS', r => int(num(r.area_m2)), 'c b', 'area_m2'], ['VOLUME', 'MILLION M3', r => f(num(r.volume_million_m3), 2), 'c', 'volume_million_m3'],
        ['L x W x H', 'METERS', r => r.dimensions_str, 'c', 'dimensions_str'],
        ['', 'SOURCE', r => r.source, 'l', 'source'], ['', 'DATE', r => fmtDate(r.date), 'c', 'date']],
      lines: [['title', 'LARGEST CAVE CHAMBERS BY VOLUME   Originally compiled by Bob Gulden']] },
        'passages': { label: 'Trunk Passages', set: 'chambers', filter: r => r.data_type === 'Trunk', key: 'volume_million_m3',
      cols: [
        ['', '#', (r, i) => i + 1, 'c'], ['', 'CAVE / CHAMBER', r => r.cave_name, 'l', 'cave_name'], ['', 'COUNTRY', r => r.country, 'l', 'country'],
        ['', 'KIND', r => r.data_type, 'l', 'data_type'],
        ['AREA', 'SQ METERS', r => int(num(r.area_m2)), 'c b', 'area_m2'], ['VOLUME', 'MILLION M3', r => f(num(r.volume_million_m3), 2), 'c', 'volume_million_m3'],
        ['L x W x H', 'METERS', r => r.dimensions_str, 'c', 'dimensions_str'],
        ['', 'SOURCE', r => r.source, 'l', 'source'], ['', 'DATE', r => fmtDate(r.date), 'c', 'date']],
      lines: [['title', 'LARGEST TRUNK PASSAGES   Originally compiled by Bob Gulden']] }
  };

  const store = {};
  let cur = 'usa-long', sortKey = null, sortDir = -1;

  function render() {
    const L = LISTS[cur];
    $('#top').innerHTML = '<b>long.caves · Caverbob style</b>' +
      Object.entries(LISTS).map(([k, v]) => k === cur ? `<b>[${esc(v.label)}]</b>` : `<a href="#${k}">${esc(v.label)}</a>`).join(' ') +
      ' &nbsp;|&nbsp; <a href="index.html">Back to the modern long.caves</a>';
    document.title = `${L.label} · Caverbob style · long.caves`;
    const key = sortKey || L.key;
    const dir = sortKey ? sortDir : -1;
    let rows = store[L.set].filter(L.filter);
    const numeric = rows.some(r => typeof r[key] === 'number') || ['length_meters', 'depth_meters', 'Meters', 'Freefall', 'area_m2', 'volume_million_m3'].includes(key);
    rows.sort((a, b) => numeric
      ? ((num(a[key]) ?? -Infinity) - (num(b[key]) ?? -Infinity)) * dir
      : String(a[key] ?? '').localeCompare(String(b[key] ?? ''), undefined, { numeric: true, sensitivity: 'base' }) * dir);
    const n = L.cols.length;
    $('#banner').innerHTML =
      '<tr><td colspan="' + n + '" class="nocell">&nbsp;</td></tr>' +
      L.lines.map(([c, t]) => `<tr><td colspan="${n}" class="${c}">${esc(t)}</td></tr>`).join('') +
      `<tr><td colspan="${n}" class="small">${rows.length.toLocaleString()} entries · send updates and corrections to the list maintainers at cave-exploring.com</td></tr>` +
      `<tr><td colspan="${n}" class="fine">Originally at http://www.caverbob.com</td></tr>` +
      `<tr><td colspan="${n}" class="fine">Do not ask for cave locations. They are not published here.</td></tr>`;
    const head1 = '<tr>' + L.cols.map(c => `<th class="top2">${esc(c[0])}</th>`).join('') + '</tr>';
    const head2 = '<tr>' + L.cols.map(c => `<th${c[4] ? ` data-k="${c[4]}"` : ''}>${esc(c[1])}${sortKey && c[4] === sortKey ? (sortDir > 0 ? ' ▲' : ' ▼') : ''}</th>`).join('') + '</tr>';
    $('#data').innerHTML = '<thead>' + head1 + head2 + '</thead><tbody>' +
      rows.map((r, i) => '<tr>' + L.cols.map(c => `<td class="${c[3]}">${esc(c[2](r, i))}</td>`).join('') + '</tr>').join('') + '</tbody>';
    $('#banner').style.width = $('#data').offsetWidth + 'px';   // banner spans the table, like the Excel original
  }

  function route() {
    const k = location.hash.replace('#', '');
    cur = LISTS[k] ? k : 'usa-long'; sortKey = null; sortDir = -1;
    if (store.caves) render();
  }

  async function init() {
    window.addEventListener('hashchange', route);
    $('#data').addEventListener('click', e => {
      const th = e.target.closest('th[data-k]'); if (!th) return;
      const k = th.dataset.k;
      if (sortKey === k) sortDir = -sortDir; else { sortKey = k; sortDir = ['cave_name', 'country', 'state', 'county', 'source', 'Cave', 'Name', 'Country', 'State', 'County', 'Source', 'data_type', 'dimensions_str'].includes(k) ? 1 : -1; }
      render();
    });
    try {
      const get = u => fetch(u).then(r => { if (!r.ok) throw 0; return r.json(); });
      const [c, p, ch] = await Promise.all([get('caves_data.json'), get('pits_data.json'), get('chambers_data.json')]);
      store.caves = c.data.filter(r => r.status !== 'superseded'); store.pits = p.data; store.chambers = ch.data;
    } catch { $('#top').textContent = 'Could not load the data files.'; return; }
    route();
  }
  init();
})();
