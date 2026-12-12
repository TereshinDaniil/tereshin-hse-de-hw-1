const countries = { BRA: 'Бразилия', CHN: 'Китай', IND: 'Индия' };
const colors = { BRA: '#297855', CHN: '#b04a38', IND: '#245a9c' };
const number = new Intl.NumberFormat('ru-RU');
const percent = new Intl.NumberFormat('ru-RU', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const node = id => document.getElementById(id);
const country = node('country');
const year = node('year');
const svg = node('trend');
let request;

for (let y = 2024; y >= 2015; y--) year.add(new Option(String(y), String(y)));

function draw(data, end) {
  svg.replaceChildren();
  const legend = node('legend');
  legend.replaceChildren();
  if (!data.length) return;
  const top = 20, bottom = 225, left = 74, right = 982;
  const start = 2015;
  const max = Math.max(...data.map(row => row.population / 1e6));
  const step = max > 500 ? 400 : 100;
  const ceiling = Math.max(step, Math.ceil(max / step) * step);
  const x = t => end === start ? (left + right) / 2 : left + (t - start) / (end - start) * (right - left);
  const y = v => bottom - v / ceiling * (bottom - top);
  function shape(tag, attrs, value) {
    const child = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [k, v] of Object.entries(attrs)) child.setAttribute(k, v);
    if (value !== undefined) child.textContent = value;
    svg.append(child);
    return child;
  }
  for (let tick = 0; tick <= ceiling; tick += step) {
    shape('line', { x1: left, x2: right, y1: y(tick), y2: y(tick), stroke: '#dce7e2' });
    shape('text', { x: left - 12, y: y(tick) + 4, 'text-anchor': 'end' }, number.format(tick));
  }
  for (let t = start; t <= end; t++) {
    shape('text', { x: x(t), y: bottom + 24, 'text-anchor': 'middle' }, String(t));
  }
  for (const code of Object.keys(countries)) {
    const series = data.filter(row => row.country_code === code);
    if (!series.length) continue;
    const label = document.createElement('span');
    const swatch = document.createElement('i');
    swatch.className = 'swatch';
    swatch.style.backgroundColor = colors[code];
    label.append(swatch, countries[code]);
    legend.append(label);
    let previous;
    for (const row of series) {
      const px = x(row.year), py = y(row.population / 1e6);
      if (previous && row.year === previous.year + 1) {
        shape('line', { x1: previous.x, y1: previous.y, x2: px, y2: py, stroke: colors[code], 'stroke-width': 3 });
      }
      const point = shape('circle', { cx: px, cy: py, r: 4, fill: colors[code], 'data-country': code });
      const title = document.createElementNS(svg.namespaceURI, 'title');
      title.textContent = `${countries[code]}, ${row.year}: ${number.format(row.population)} чел.`;
      point.append(title);
      previous = { year: row.year, x: px, y: py };
    }
  }
}

async function refresh() {
  request?.abort();
  request = new AbortController();
  const end = Number(year.value);
  const filter = country.value;
  node('status').textContent = 'Загрузка…';
  try {
    const response = await fetch('/api/population?' + new URLSearchParams({ country: filter, year: end }), { signal: request.signal });
    if (!response.ok) throw new Error('Витрина недоступна');
    const data = await response.json();
    node('kpi').textContent = data.kpi === null ? '—' : number.format(data.kpi) + ' чел.';
    const expected = filter === 'ALL' ? 3 : 1;
    node('coverage').textContent = `${end} год · данные по ${data.comparison.length} из ${expected} выбранных стран`;
    node('shown-year').textContent = end;
    const table = node('comparison');
    table.replaceChildren();
    for (const row of data.comparison) {
      const tr = table.insertRow();
      for (const value of [
        countries[row.country_code], number.format(row.population),
        row.change_people === null ? '—' : number.format(row.change_people),
        row.change_pct === null ? '—' : percent.format(row.change_pct),
      ]) tr.insertCell().textContent = value;
    }
    if (!data.comparison.length) {
      const cell = table.insertRow().insertCell();
      cell.colSpan = 4;
      cell.textContent = 'За выбранный год данных нет';
    }
    draw(data.trend, end);
    node('status').textContent = '';
    document.body.dataset.loaded = `${filter}/${end}`;
  } catch (error) {
    if (error.name !== 'AbortError') node('status').textContent = error.message;
  }
}
country.addEventListener('change', refresh);
year.addEventListener('change', refresh);
refresh();
