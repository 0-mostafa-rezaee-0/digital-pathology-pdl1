// Small SVG charts. Every chart has a pointer read-out and, on the results page, a table beside it.
const NS = "http://www.w3.org/2000/svg";
export function el(name, attrs = {}, ...kids) {
  const e = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  e.append(...kids);
  return e;
}
const text = (x, y, s, attrs = {}) => el("text", { x, y, ...attrs }, String(s));

function frame(host, w, h, label) {
  host.replaceChildren();
  const svg = el("svg", { viewBox: `0 0 ${w} ${h}`, role: "img", "aria-label": label });
  host.append(svg);
  return svg;
}

function readout(host, svg, hits) {
  const tip = document.createElement("div");
  tip.className = "tip"; tip.hidden = true;
  host.append(tip);
  svg.addEventListener("pointermove", (e) => {
    const b = svg.getBoundingClientRect(), k = svg.viewBox.baseVal.width / b.width;
    const x = (e.clientX - b.left) * k, y = (e.clientY - b.top) * k;
    let best = null, d = Infinity;
    for (const q of hits) { const v = q.y == null ? Math.abs(q.x - x) : Math.hypot(q.x - x, q.y - y); if (v < d) { d = v; best = q; } }
    if (!best || d > 40) { tip.hidden = true; return; }
    tip.hidden = false;
    tip.textContent = best.say;
    const left = best.x / k;
    tip.style.left = `${Math.min(left + 12, Math.max(0, b.width - tip.offsetWidth - 4))}px`;
    tip.style.top = `${Math.max(0, (best.y ?? y) / k - tip.offsetHeight - 10)}px`;
  });
  svg.addEventListener("pointerleave", () => { tip.hidden = true; });
}

/** Lines over a shared x axis. series: [{ name, points: [[x, y]] }] */
export function lines(host, { label, series, xs, yMax = 100, yTicks, xLabel, refs = [], unit = "%" }) {
  const w = 640, h = 320, L = 44, R = 24, T = 16, B = 44, svg = frame(host, w, h, label);
  const X = (i) => L + ((w - L - R) * i) / (xs.length - 1), Y = (v) => T + (h - T - B) * (1 - v / yMax);
  for (const t of yTicks) svg.append(el("line", { x1: L, x2: w - R, y1: Y(t), y2: Y(t), class: "grid" }), text(L - 8, Y(t) + 4, t + unit, { "text-anchor": "end" }));
  xs.forEach((v, i) => svg.append(text(X(i), h - B + 20, v, { "text-anchor": "middle" })));
  svg.append(text((L + w - R) / 2, h - 6, xLabel, { "text-anchor": "middle" }));
  for (const r of refs) svg.append(el("line", { x1: L, x2: w - R, y1: Y(r.y), y2: Y(r.y), class: "ref" }), text(w - R, Y(r.y) + (r.below ? 16 : -6), r.name, { "text-anchor": "end" }));
  const hits = [];
  series.forEach((s, k) => {
    svg.append(el("path", { d: s.points.map((v, i) => `${i ? "L" : "M"}${X(i)} ${Y(v)}`).join(""), class: `l${k + 1}` }));
    s.points.forEach((v, i) => {
      svg.append(el("circle", { cx: X(i), cy: Y(v), r: 5, class: `s${k + 1} ringed` }));
      hits.push({ x: X(i), y: Y(v), say: `${s.name}\n${xs[i]} cells: ${v.toFixed(0)}${unit}` });
    });
  });
  readout(host, svg, hits);
}

/** Running score with its band. steps: [{ n, value, lo, hi }] */
export function running(host, { steps, cutoff, truth, unit, name, max }) {
  const w = 480, h = 260, L = 44, R = 14, T = 14, B = 40, svg = frame(host, w, h, `${name} after each ten tumour cells, with its 95% interval`);
  if (!steps.length) { svg.append(text(w / 2, h / 2, "Count some cells to start the line.", { "text-anchor": "middle" })); return; }
  const last = steps.at(-1), nMax = Math.max(50, last.n);
  const top = Math.min(max, niceTop(Math.max(cutoff * 1.6, last.hi * 1.15, (truth ?? 0) * 1.2, last.value * 1.3)));
  const X = (n) => L + ((w - L - R) * n) / nMax, Y = (v) => T + (h - T - B) * (1 - Math.min(v, top) / top);
  for (let i = 0; i <= 4; i++) { const t = (top * i) / 4; svg.append(el("line", { x1: L, x2: w - R, y1: Y(t), y2: Y(t), class: "grid" }), text(L - 6, Y(t) + 4, +t.toFixed(2) + unit, { "text-anchor": "end" })); }
  for (const f of [0, 0.5, 1]) svg.append(text(X(nMax * f), h - B + 18, Math.round(nMax * f), { "text-anchor": f === 1 ? "end" : "middle" }));
  svg.append(text((L + w) / 2, h - 4, "Tumour cells counted", { "text-anchor": "middle" }));
  svg.append(el("path", { d: steps.map((s, i) => `${i ? "L" : "M"}${X(s.n)} ${Y(s.hi)}`).join("") + [...steps].reverse().map((s) => `L${X(s.n)} ${Y(s.lo)}`).join("") + "Z", class: "w1" }));
  svg.append(el("path", { d: steps.map((s, i) => `${i ? "L" : "M"}${X(s.n)} ${Y(s.value)}`).join(""), class: "l1" }));
  svg.append(el("line", { x1: L, x2: w - R, y1: Y(cutoff), y2: Y(cutoff), class: "ref" }), text(w - R, Y(cutoff) - 5, `Cut-off ${cutoff}${unit}`, { "text-anchor": "end", class: "strong" }));
  if (truth != null) svg.append(el("line", { x1: L, x2: w - R, y1: Y(truth), y2: Y(truth), class: "l3" }), text(L + 6, Y(truth) + (truth < cutoff ? 15 : -5), `Whole field ${truth.toFixed(1)}${unit}`, { class: "strong" }));
  svg.append(el("circle", { cx: X(last.n), cy: Y(last.value), r: 5, class: "s1 ringed" }));
  readout(host, svg, steps.map((s) => ({ x: X(s.n), y: null, say: `${s.n} tumour cells\n${name} ${s.value.toFixed(1)}${unit} (${s.lo.toFixed(1)} to ${s.hi.toFixed(1)})` })));
}
const niceTop = (v) => { for (const t of [2, 4, 8, 12, 20, 40, 60, 100, 200, 400]) if (v <= t) return t; return v; };

/** One row per patient, dots on a 0 to 100 line. rows: [{ name, dots: [{ v, k, say }] }] */
export function dotRows(host, { label, rows, refs }) {
  const w = 640, L = 84, R = 20, T = 26, rowH = 21, h = T + rows.length * rowH + 34, svg = frame(host, w, h, label);
  const X = (v) => L + ((w - L - R) * v) / 100, hits = [];
  for (const t of [0, 25, 50, 75, 100]) svg.append(el("line", { x1: X(t), x2: X(t), y1: T - 6, y2: h - 30, class: "grid" }), text(X(t), h - 12, t + "%", { "text-anchor": "middle" }));
  for (const r of refs) svg.append(el("line", { x1: X(r.x), x2: X(r.x), y1: T - 6, y2: h - 30, class: "ref" }), text(X(r.x) + (r.x < 10 ? -2 : 0), T - 12, r.name, { "text-anchor": r.x < 10 ? "start" : "middle" }));
  rows.forEach((row, i) => {
    const y = T + i * rowH + 8, vs = row.dots.filter((d) => d.k === 1).map((d) => d.v);
    svg.append(text(L - 12, y + 4, row.name, { "text-anchor": "end" }), el("line", { x1: X(Math.min(...vs)), x2: X(Math.max(...vs)), y1: y, y2: y, class: "axis", "stroke-width": 3 }));
    for (const d of row.dots) {
      if (d.v == null) continue;
      svg.append(d.k === 1 ? el("circle", { cx: X(d.v), cy: y, r: 5, class: "s1 ringed" })
        : el("path", { d: `M${X(d.v)} ${y - 7}l7 7l-7 7l-7 -7z`, class: `s${d.k} ringed` }));
      hits.push({ x: X(d.v), y, say: `Patient ${row.name}\n${d.say}` });
    }
  });
  readout(host, svg, hits);
}

/** Grouped bars, 0 to 1. groups: [{ name, values }], names: series names */
export function bars(host, { label, groups, names }) {
  const w = 640, L = 150, R = 44, T = 6, bh = 15, gh = names.length * (bh + 2) + 16, h = T + groups.length * gh + 26, svg = frame(host, w, h, label);
  const X = (v) => L + (w - L - R) * v, hits = [];
  for (const t of [0, 0.25, 0.5, 0.75, 1]) svg.append(el("line", { x1: X(t), x2: X(t), y1: T, y2: h - 24, class: "grid" }), text(X(t), h - 6, t, { "text-anchor": "middle" }));
  groups.forEach((g, i) => {
    const y0 = T + i * gh + 6;
    svg.append(text(L - 10, y0 + (names.length * (bh + 2)) / 2 + 4, g.name, { "text-anchor": "end", class: "strong" }));
    g.values.forEach((v, k) => {
      const y = y0 + k * (bh + 2), x = X(v);
      svg.append(el("path", { d: `M${L} ${y}H${x - 4}a4 4 0 0 1 4 4v${bh - 8}a4 4 0 0 1 -4 4H${L}z`, class: `s${k + 1}` }), text(x + 6, y + bh - 3, v.toFixed(2)));
      hits.push({ x, y: y + bh / 2, say: `${names[k]}\n${g.name}: ${v.toFixed(2)}` });
    });
  });
  readout(host, svg, hits);
}

export function legend(names) {
  const ul = document.createElement("ul");
  ul.className = "legend";
  names.forEach((n, i) => {
    const li = document.createElement("li"), k = document.createElement("i");
    k.className = `s${i + 1}`;
    li.append(k, n);
    ul.append(li);
  });
  return ul;
}
