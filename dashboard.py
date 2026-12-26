import pandas as pd

df = pd.read_csv('data/sales_clean.csv')
data = df.to_json(orient='records')

page = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Saanjh pharmacy dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<style>
body{font-family:Arial;margin:16px;background:#fff;color:#222}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px}
.cards{display:flex;flex-wrap:wrap;gap:12px;margin:12px 0}
.cards div{border:1px solid #ccc;border-radius:8px;padding:10px 18px}
b{display:block;font-size:22px} td,th{border-bottom:1px solid #ddd;padding:4px 8px;text-align:left}
</style>
<h2>Saanjh pharmacy performance (Sep 2025 - Oct 2026)</h2>
Branch <select id="branch"></select> Category <select id="category"></select> Type <select id="type"></select>
<div class="cards"><div>Revenue<b id="rev"></b></div><div>Gross margin<b id="mar"></b></div>
<div>Oct 2026 vs Oct 2025<b id="gro"></b></div><div>Stockout days<b id="out"></b></div></div>
<div class="grid">
<div><h3>Revenue and margin by month (Rs)</h3><canvas id="c1"></canvas></div>
<div><h3>Generic vs branded: units</h3><canvas id="c2"></canvas></div>
<div><h3>Generic vs branded: margin (Rs)</h3><canvas id="c5"></canvas></div>
<div><h3>Top 10 products by revenue (Rs)</h3><canvas id="c3"></canvas></div>
<div><h3>Category revenue (Rs)</h3><canvas id="c4"></canvas></div>
<div><h3>Stock priorities</h3><table id="tab"></table></div>
</div>
<script>
const data = __DATA__;
const filters = ['branch','category','type'];
const charts = {};
const sum = (rows, key) => rows.reduce((t, r) => t + r[key], 0);
function group(rows, key) {
  const g = {};
  rows.forEach(r => (g[r[key]] = g[r[key]] || []).push(r));
  return g;
}
function draw(id, type, labels, sets, options = {}) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart(document.getElementById(id), {type, data: {labels, datasets: sets}, options});
}
function update() {
  const rows = data.filter(r => filters.every(f => {
    const v = document.getElementById(f).value;
    return v === 'All' || r[f] === v;
  }));
  const revenue = sum(rows, 'revenue_inr');
  const months = group(rows, 'month');
  const now = sum(months['2026-10'] || [], 'revenue_inr');
  const before = sum(months['2025-10'] || [], 'revenue_inr');
  rev.textContent = 'Rs ' + Math.round(revenue).toLocaleString('en-IN');
  mar.textContent = revenue ? (sum(rows, 'margin') / revenue * 100).toFixed(1) + '%' : '-';
  gro.textContent = before ? ((now / before - 1) * 100).toFixed(1) + '%' : '-';
  out.textContent = sum(rows, 'stockout_days');

  const m = Object.keys(months).sort();
  draw('c1', 'line', m, [{label: 'Revenue', data: m.map(x => sum(months[x], 'revenue_inr'))},
                         {label: 'Margin', data: m.map(x => sum(months[x], 'margin'))}]);
  const types = group(rows, 'type'), t = Object.keys(types);
  draw('c2', 'bar', t, [{label: 'Units', data: t.map(x => sum(types[x], 'units_sold'))}]);
  draw('c5', 'bar', t, [{label: 'Margin', data: t.map(x => sum(types[x], 'margin'))}]);

  const products = Object.entries(group(rows, 'product')).map(([name, r]) => ({
    name, revenue: sum(r, 'revenue_inr'), days: sum(r, 'stockout_days'), units: sum(r, 'units_sold')}));
  const top = [...products].sort((a, b) => b.revenue - a.revenue).slice(0, 10);
  draw('c3', 'bar', top.map(p => p.name), [{label: 'Revenue', data: top.map(p => p.revenue)}], {indexAxis: 'y'});
  const cats = group(rows, 'category'), c = Object.keys(cats);
  draw('c4', 'bar', c, [{label: 'Revenue', data: c.map(x => sum(cats[x], 'revenue_inr'))}], {indexAxis: 'y'});

  const need = [...products].sort((a, b) => b.days - a.days || b.units - a.units).slice(0, 5);
  tab.innerHTML = '<tr><th>Product</th><th>Stockout days</th><th>Units sold</th></tr>' +
    need.map(p => `<tr><td>${p.name}</td><td>${p.days}</td><td>${p.units}</td></tr>`).join('');
}
filters.forEach(f => {
  const box = document.getElementById(f);
  ['All', ...new Set(data.map(r => r[f]))].forEach(v => box.add(new Option(v)));
  box.onchange = update;
});
update();
</script>"""

open('index.html', 'w').write(page.replace('__DATA__', data))
