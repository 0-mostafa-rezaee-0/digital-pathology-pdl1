import * as S from "./scoring.mjs";
import * as T from "./stats.mjs";
import { Viewer, paintPlanes } from "./viewer.mjs";
import { buildCase } from "./synthetic.mjs";
import { fromCsv, toCsv } from "./table.mjs";
import { bars, dotRows, legend, lines, running } from "./charts.mjs";

const $ = (id) => document.getElementById(id);
const fmt = (v, d = 1) => (v == null ? "–" : v.toFixed(v >= 99.95 || Number.isInteger(v) ? 0 : d));
const whole = (v) => Math.round(v).toLocaleString("en-US");
const getJson = async (p) => { const r = await fetch(p); if (!r.ok) throw new Error(`${p}: ${r.status}`); return r.json(); };
const fail = (m) => { $("fail").textContent = m; $("fail").hidden = !m; };

const SOURCES = [
  ["22C3 instructions for use, Agilent (US)", "https://www.agilent.com/cs/library/packageinsert/public/P03951E_23.pdf"],
  ["22C3 lung manual: TPS rules", "https://www.agilent.com/cs/library/usermanuals/public/29435-d66799-pd-l1-ihc22c3-nsclc-int-man-en.pdf"],
  ["22C3 bladder manual: CPS rules", "https://www.agilent.com/cs/library/usermanuals/public/29276_22C3_pharmdx_uc_interpretation_manual_us.pdf"],
  ["22C3 stomach manual: CPS rules", "https://www.agilent.com/cs/library/usermanuals/public/29613-d0039853-22c3-pharmdx-gastric-interpretation-manual-us.pdf"],
  ["SP142 label and lung guide, FDA", "https://www.accessdata.fda.gov/cdrh_docs/pdf16/P160002S012C.pdf"],
  ["SP142 in breast cancer withdrawn in the US, 2021", "https://gene.com/media/press-releases/14927/2021-08-27/genentech-provides-update-on-tecentriq-u"],
  ["SP142 in bladder cancer withdrawn in the US, 2022", "https://gene.com/media/statements/ps_112822"],
];

let cutoffs = [], results = {}, index = [], c = null, planes = null, look = "fluor";
let history = [], count = null, tab = "score", seed = 1, worker = null;

const viewer = new Viewer($("canvas"), { onPick: (i) => { if (tab === "score") pick(i, viewer.tool); } });
viewer.stained = (i) => c.pos[i] || (c.ambiguous?.[i] && $("ambiguous").checked ? 1 : 0);
const stainedList = () => (c.ambiguous && $("ambiguous").checked ? c.pos.map((p, i) => (p || c.ambiguous[i] ? 1 : 0)) : c.pos);

// ---------- cases ----------
async function openCase(id) {
  fail("");
  stopDetector();
  if (id === "built") return useCase(built(), null);
  const meta = index.find((q) => q.id === id);
  const data = await getJson(`data/${meta.folder}/${id}.json`);
  const img = new Image();
  img.src = `data/${meta.folder}/${data.image}`;
  await img.decode();
  if ($("case").value !== id) return;                     // another case was picked meanwhile
  useCase(data, img);
}

function useCase(data, img) {
  c = data;
  history = []; count = null;
  planes = null;
  if (img && c.kind === "multiplex") {
    const k = document.createElement("canvas");
    k.width = img.naturalWidth; k.height = img.naturalHeight;
    const g = k.getContext("2d", { willReadFrequently: true });
    g.drawImage(img, 0, 0);
    planes = g.getImageData(0, 0, k.width, k.height);
  }
  $("view-choice").hidden = !planes;
  $("marks").hidden = c.kind === "built";
  $("builder").hidden = c.id !== "built";
  $("try-here").hidden = c.kind !== "brown";
  $("amb-label").hidden = !c.ambiguous;
  $("ambiguous").checked = false;
  $("case-note").textContent = `${c.title}. ${c.note ?? ""}`;
  viewer.setCase(c, planes ? paint() : img);
  $("picked").textContent = "Pick a tool, then click a cell. With the picture in focus, N steps to the next cell, S flips its staining, and T, I or O set its type.";
  update();
  restart();
}

function paint() {
  const k = document.createElement("canvas");
  k.width = planes.width; k.height = planes.height;
  k.getContext("2d").putImageData(paintPlanes(planes, look), 0, 0);
  return k;
}

const slider = (id) => Number($(id).value);
const built = () => buildCase({ tumour: slider("b-tumour"), tps: slider("b-tps"), immunePer100: slider("b-immune"), patchy: slider("b-patchy") / 100 });

// ---------- scores ----------
function current() {
  const pos = stainedList(), n = S.countCells(c.type, pos);
  let stainedArea = null, allArea = null;
  if (c.area) {
    stainedArea = 0; allArea = 0;
    for (let i = 0; i < c.type.length; i++) { allArea += c.area[i]; if (c.type[i] === S.IMMUNE && pos[i]) stainedArea += c.area[i]; }
  }
  return { n, s: S.scoreCounts(n, stainedArea, allArea) };
}

/** Brown-stain cases come without calls for immune cells, so CPS can only be too low. */
const cpsIsLow = () => c.kind === "brown" || c.kind === "detected";

function update() {
  const { n, s } = current(), t = S.tumourCells(n);
  const low = cpsIsLow();
  const span = (ci, u) => (ci ? `95% interval ${fmt(ci[0])} to ${fmt(ci[1])}${u}` : "no tumour cells");
  $("tps").textContent = s.tps == null ? "–" : `${fmt(s.tps)}%`;
  $("tps-ci").textContent = span(T.tpsInterval(n), "%");
  $("tps-sum").textContent = `${whole(n.tumourPos)} of ${whole(t)} tumour cells`;
  $("cps").textContent = s.cps == null ? "–" : `${low ? "≥ " : ""}${fmt(s.cps)}`;
  $("cps-ci").textContent = low ? "lower limit: nobody has marked all stained immune cells" : span(T.cpsInterval(n), "");
  $("cps-sum").textContent = `(${whole(n.tumourPos)} tumour + ${whole(n.immunePos)} immune) per ${whole(t)} tumour cells${s.cpsUncapped > 100 ? `, ${fmt(s.cpsUncapped, 0)} before the cap` : ""}`;
  $("ic").textContent = s.ic == null || low ? "–" : `${fmt(s.ic, s.ic < 1 ? 2 : 1)}%`;
  $("ic-ci").textContent = c.area ? "stand-in for the SP142 score" : "needs cell areas";
  $("ic-sum").textContent = c.area ? "stained immune cell area out of all cell area" : "";
  // The headline: one case, two answers.
  const by = Object.fromEntries(cutoffs.map((k) => [k.key, S.isPositive(k, s)]));
  const split = by.nsclc_tps1 === false && by.hnscc_cps1 === true;
  $("split").hidden = !split;
  if (split) $("split").textContent = `Same cells, two answers: TPS ${fmt(s.tps, 2)}% is below 1, and CPS ${fmt(s.cps)} is not. The ${whole(n.immunePos)} stained immune cells make the difference.${T.tpsInterval(n)[1] >= 1 ? " TPS is close: its interval still holds 1%." : ""}`;
  $("adequate").hidden = s.adequate;
  $("adequate").textContent = `Only ${t} tumour cells. The 22C3 manuals ask for at least 100, so this case would not be scored.`;
  $("verdicts").replaceChildren(...cutoffs.map((k) => {
    const tr = document.createElement("tr"), v = by[k.key], unsure = v === false && low && k.score === "cps";
    const cells = [`${k.disease}, ${k.assay}`, k.label.replaceAll(">=", "≥"), v == null ? "not known" : unsure ? "not known" : v ? "✓ positive" : "✕ negative"];
    cells.forEach((q, i) => { const td = document.createElement("td"); td.textContent = q; if (i === 2) td.className = v ? "yes" : "no"; tr.append(td); });
    if (k.status !== "current") { tr.className = "old"; tr.children[0].append(" (no longer used in the US)"); }
    return tr;
  }));
  $("undo").disabled = $("reset").disabled = !history.length;
  viewer.draw();
}

// ---------- corrections ----------
const describe = (i) => `${S.TYPE_NAMES[c.type[i]]}, ${c.pos[i] ? "PD-L1 stained" : "unstained"}${c.ambiguous?.[i] ? " (the experts were unsure about this one)" : ""}.`;

function pick(i, tool) {
  viewer.selected = i;
  const before = [i, c.type[i], c.pos[i], c.ambiguous?.[i]];
  if (tool === "stain") { c.pos[i] = viewer.stained(i) ? 0 : 1; if (c.ambiguous) c.ambiguous[i] = 0; }
  else if (tool !== "move" && tool != null) c.type[i] = Number(tool);
  if (before[1] !== c.type[i] || before[2] !== c.pos[i] || before[3] !== c.ambiguous?.[i]) {
    history.push(before);
    $("picked").textContent = `Changed. Now: ${describe(i)}`;
    restart();
  } else $("picked").textContent = describe(i);
  update();
}

function undo(all = false) {
  do {
    const h = history.pop();
    if (!h) break;
    [, c.type[h[0]], c.pos[h[0]]] = h;
    if (c.ambiguous) c.ambiguous[h[0]] = h[3];
    viewer.selected = h[0];
  } while (all);
  $("picked").textContent = all ? "All changes undone." : "Last change undone.";
  update(); restart();
}

$("canvas").addEventListener("keydown", (e) => {
  if (!c || e.ctrlKey || e.metaKey || e.altKey) return;
  const k = e.key.toLowerCase(), i = viewer.selected, step = { arrowleft: [40, 0], arrowright: [-40, 0], arrowup: [0, 40], arrowdown: [0, -40] }[k];
  if (step) viewer.pan(...step);
  else if (k === "+" || k === "=") viewer.zoomAt(1.3);
  else if (k === "-") viewer.zoomAt(1 / 1.3);
  else if (k === "0") viewer.fit();
  else if (tab !== "score") return;
  else if (k === "n" || k === "p") {
    const m = c.x.length;
    if (!m) return;
    const j = (i + (k === "n" ? 1 : -1) + m) % m;
    viewer.focusCell(j); $("picked").textContent = `Cell ${j + 1} of ${m}. ${describe(j)}`;
  } else if (k === "u") { if (history.length) undo(); }
  else if (i >= 0 && k === "s") pick(i, "stain");
  else if (i >= 0 && "tio".includes(k)) pick(i, "tio".indexOf(k));
  else return;
  e.preventDefault();
});

// ---------- counting ----------
function restart() {
  if (!c) return;
  count = { steps: null, at: 0, line: [], seen: new Set() };
  viewer.counted = tab === "count" ? count.seen : null;
  viewer.draw(); drawCount();
}

function countMore(k) {
  if (!count.steps) count.steps = T.countingOrder({ ...c, pos: stainedList() }, document.querySelector("[name=plan]:checked").value, T.rng(seed * 7919));
  const pos = stainedList();
  for (let q = 0; q < k && count.at < count.steps.length; q++) {
    for (const i of count.steps[count.at++]) count.seen.add(i);
    const n = S.countCells(c.type, pos, count.seen);
    count.line.push({ n: S.tumourCells(n), counts: n });
  }
  viewer.counted = count.seen;
  viewer.draw(); drawCount();
}

function drawCount() {
  if (tab !== "count" || !c) return;
  const score = $("c-score").value, cut = Number($("c-cut").value), isT = score === "tps", unit = isT ? "%" : "", name = score.toUpperCase();
  const f = isT ? S.tps : S.cps, g = isT ? T.tpsInterval : T.cpsInterval;
  const steps = count.line.map((q) => { const [lo, hi] = g(q.counts); return { n: q.n, value: f(q.counts), lo, hi }; });
  const { n } = current(), truth = f(n), show = $("c-true").checked;
  running($("c-chart"), { steps, cutoff: cut, truth: show ? truth : null, unit, name, max: 100 });
  const done = count.steps && count.at >= count.steps.length;
  $("c-ten").disabled = $("c-hundred").disabled = done || !S.tumourCells(n);
  const last = steps.at(-1);
  if (!last) { $("c-say").textContent = S.tumourCells(n) ? `This field has ${whole(S.tumourCells(n))} tumour cells. How few would you dare to count?` : "This case has no tumour cells to count."; return; }
  const side = T.sideOfCutoff([last.lo, last.hi], cut), low = !isT && cpsIsLow();
  let say = `After ${whole(last.n)} tumour cells: ${name} ${fmt(last.value)}${unit}, interval ${fmt(last.lo)} to ${fmt(last.hi)}. `;
  say += side === "undecided" ? `The cut-off of ${cut} is still inside.` : `Clear of the cut-off: ${side} ${cut}.`;
  if (show) say += truth < last.lo || truth > last.hi ? ` The whole field says ${fmt(truth)}${unit}, outside the interval.` : ` The whole field says ${fmt(truth)}${unit}, inside the interval.`;
  if (low) say = say.replace(`Clear of the cut-off: below ${cut}.`, `Below ${cut} so far.`) + " Stained immune cells are not all marked here, so the real CPS may be higher.";
  $("c-say").textContent = say;
}

function drawNeeded() {
  const p = slider("n-true"), cut = slider("n-cut"), deff = slider("n-deff");
  const k = T.cellsNeeded(p, cut, { deff });
  $("n-say").textContent = k == null
    ? (p === cut ? "Never. When the real score sits exactly on the cut-off, no count can settle it." : "More than 200,000 cells. In practice, never.")
    : `${whole(k)} tumour cells, for a 9 in 10 chance that the interval clears the cut-off.`;
}

// ---------- results page ----------
function make(tag, content, cls) { const e = document.createElement(tag); if (cls) e.className = cls; if (content != null) e.append(...[content].flat()); return e; }
function tableOf(head, rows) {
  const d = make("details", make("summary", "Show the numbers")), box = make("div", null, "scroll"), t = make("table");
  t.append(make("thead", make("tr", head.map((h) => make("th", h)))), make("tbody", rows.map((q) => make("tr", q.map((v) => make("td", v == null ? "–" : String(v)))))));
  box.append(t); d.append(box);
  return d;
}

function drawResults() {
  const host = $("panel-results");
  if (host.childElementCount) return;
  const chart = () => make("div", null, "chart"), art = (...k) => { const a = make("article"); a.append(...k); host.append(a); };
  const { counting: q, readers: rd, detector: dt, marker_calls: mc, real_fields: rf } = results;
  if (q) {
    const ns = Object.keys(q.by_n).map(Number), plans = [["1", "One spot"], ["5", "Five spots"], ["random", "Scattered"]];
    const series = plans.map(([k, name]) => ({ name, points: ns.map((n) => 100 * q.same_large_regions.coverage[n][k]) })), box = chart();
    const m = q.same_large_regions;
    art(make("h2", "Counting in one spot makes the interval a false promise"),
      make("p", `A 95% interval should hold the real score 95 times in 100. We counted tumour cells on real lung cancer cell maps, ${whole(q.draws_per_region)} times per region. Scattered counting keeps the promise. Counting neighbours breaks it, and counting more of them does not mend it.`),
      legend(plans.map((v) => v[1])), box,
      make("p", `The chart follows the same ${m.regions} large regions of ${m.patients} patients at every count. With 100 cells, ${q.by_n[100].plans["1"].tps5to95.regions} regions of ${q.by_n[100].plans["1"].tps5to95.patients} patients could be tested, and one spot held the truth ${(100 * q.by_n[100].plans["1"].tps5to95.mean_coverage).toFixed(0)}% of the time. All have a mixed pattern, with a TPS from 5 to 95%. In nearly uniform tumours one spot does less harm.`, "muted"),
      tableOf(["Tumour cells", ...plans.map((v) => v[1]), "One spot, all regions that fit", "Regions (patients)"], ns.map((n, i) => { const all = q.by_n[n].plans["1"].tps5to95; return [n, ...series.map((s) => `${s.points[i].toFixed(0)}%`), `${(100 * all.mean_coverage).toFixed(0)}%`, `${all.regions} (${all.patients})`]; })));
    lines(box, { label: "Share of intervals that hold the region's real TPS, by number of cells counted", series, xs: ns, yTicks: [0, 25, 50, 75, 100], xLabel: "Tumour cells counted", refs: [{ y: 95, name: "Promised: 95%", below: true }] });
  }
  if (rd) {
    const box = chart(), s = rd.summary, small = Object.fromEntries((dt?.patients ?? []).map((p) => [p.patient, p.small_model]));
    const rows = rd.patients.map((p) => ({ name: String(p.patient), dots: [
      ...Object.entries(p.tps).filter(([w, v]) => w !== "model" && v != null).map(([w, v]) => ({ v, k: 1, say: `Reader ${w}: ${v}%` })),
      ...(small[p.patient] == null ? [] : [{ v: small[p.patient], k: 2, say: `Our detector: ${small[p.patient]}%` }])] }));
    art(make("h2", `Three readers, one patient: ${s.readers_split_any} of ${s.patients} cases change category`),
      make("p", `Each blue dot is one trained reader's TPS on the same small regions. Six people read in two teams of three. In ${s.readers_split_at_1} patients the readers fall on both sides of 1%, in ${s.readers_split_at_50} on both sides of 50%. The orange diamond is the detector in this app.`),
      legend(["One reader", "Our detector"]), box,
      tableOf(["Patient", "Readers", "Our detector", "Authors' model"], rd.patients.map((p) => [p.patient, Object.entries(p.tps).filter(([w]) => w !== "model").map(([, v]) => v).join(", "), small[p.patient], p.tps.model])));
    dotRows(box, { label: "TPS per patient by three readers and the detector", rows, refs: [{ x: 1, name: "1%" }, { x: 50, name: "50%" }] });
  }
  if (dt) {
    const mean = (v) => v.mean_f1, box = chart(), names = ["Reader against reader", "Our detector against readers", "Dataset authors' model against readers"];
    const who = [dt.reader_vs_reader, dt.small_model_vs_reader, dt.authors_model_vs_reader];
    const groups = [["Unstained tumour", "f1_negative"], ["Stained tumour", "f1_positive"], ["Not tumour", "f1_non_tumour"]].map(([name, k]) => ({ name, values: who.map((w) => w[k]) }));
    art(make("h2", mean(dt.small_model_vs_reader) < mean(dt.reader_vs_reader) ? "The detector is not as good as a person" : "The detector agrees with people about as well as they do with each other"),
      make("p", `F1 runs from 0 to 1 and joins two questions: how many real cells were found, and how many finds were real. People agree with each other only so far, which sets the bar. The detector has ${(dt.weights / 1e6).toFixed(1)} million weights and saw no test patient before this measurement.`),
      legend(names), box,
      make("p", `On ${dt.patient_summary.patients} test patients the detector lands in the same category as the middle reader in ${dt.patient_summary.same_category_as_median_reader}. Its TPS is typically ${dt.patient_summary.median_abs_difference_from_median_reader} points away.`),
      tableOf(["F1", ...names], groups.map((g) => [g.name, ...g.values.map((v) => v.toFixed(2))])));
    bars(box, { label: "F1 per cell class", groups, names });
  }
  if (rf) art(make("h2", "Six expert-labelled fields: TPS and CPS part ways"),
    make("p", "Unsure cells count as unstained in the first pair of columns. The last column counts them as stained."),
    openTable(["Field", "Tumour cells", "TPS", "CPS", "CPS if unsure cells are stained"], rf.fields.map((f) => { const a = f.ambiguous_negative, n = a.counts; return [f.field, whole(n.tumour_pos + n.tumour_neg), `${a.tps.toFixed(2)}%`, a.cps.toFixed(1), f.ambiguous_positive.cps.toFixed(1)]; })));
  if (mc) art(make("h2", "Move the stain threshold, move the score"),
    make("p", "One brightness threshold per dye was set on two fields and used on the third. The scores can move several-fold, enough to cross a cut-off. Nimbus, a published neural network, does better; it was developed on this dataset, so expect less elsewhere."),
    openTable(["Field", "CPS, experts", "CPS, borrowed threshold", "CPS, Nimbus"], mc.fields.map((f) => [f.field, f.gold.cps, f.threshold.cps, f.nimbus.cps])));
  if (!host.childElementCount) host.append(make("p", "No results file was found."));
}
function openTable(h, r) { const d = tableOf(h, r); d.open = true; return d.querySelector(".scroll"); }

// ---------- own images and tables ----------
function stopDetector() { worker?.terminate(); worker = null; $("busy").hidden = true; }

const LIMIT = 1280;     // pixels per side: a few seconds of work for the detector

async function readPicture(file) {
  fail("");
  let bmp;
  try { bmp = await createImageBitmap(file); } catch { return fail("That file could not be read as a picture. Use PNG or JPEG."); }
  if (bmp.width < 64 || bmp.height < 64) return fail("The picture is too small. It should be at least 64 pixels on each side.");
  detectIn(bmp, bmp.width, bmp.height, `My image: ${file.name}`, "");
}

/** Run the detector on a picture (its middle part when large) and open the result as a case. */
function detectIn(source, fullW, fullH, title, extra) {
  const w = Math.min(fullW, LIMIT), h = Math.min(fullH, LIMIT), k = document.createElement("canvas");
  k.width = w; k.height = h;
  const g = k.getContext("2d", { willReadFrequently: true });
  g.fillStyle = "#fff"; g.fillRect(0, 0, w, h);
  g.drawImage(source, (fullW - w) / 2, (fullH - h) / 2, w, h, 0, 0, w, h);
  stopDetector();
  $("busy").hidden = false; $("busy").textContent = "Finding cells…";
  worker = new Worker("detector-worker.mjs", { type: "module" });
  const stop = (m) => { stopDetector(); if (m) fail(m); };
  worker.onerror = () => stop("The detector could not start in this browser.");
  worker.onmessage = ({ data }) => {
    if (data.progress != null) { $("busy").textContent = `Finding cells… ${Math.round(100 * data.progress)}%`; return; }
    if (data.error) return stop(`The detector stopped: ${data.error}`);
    stop();
    const q = data.cells;
    addOwn({ id: "detected", kind: "detected", title, width: w, height: h, um_per_px: 0.5,
      note: `${whole(q.length)} cells found by the detector${fullW > w || fullH > h ? `, in the middle ${LIMIT} pixels` : ""}. It makes mistakes, so check its work. ${extra}`,
      x: q.map((p) => p.x), y: q.map((p) => p.y), type: q.map((p) => (p.cls === 2 ? S.OTHER : S.TUMOUR)), pos: q.map((p) => (p.cls === 1 ? 1 : 0)) }, k);
  };
  worker.postMessage({ pixels: g.getImageData(0, 0, w, h).data, width: w, height: h });
}

$("try-here").onclick = () => {
  const { n } = current();
  detectIn(viewer.picture, c.width, c.height, `Detector on ${c.title}`,
    `The labels of this picture gave a TPS of ${fmt(S.tps(n))}%. It was among those used to choose the detector's settings, so this is not a fair test. The fair one is under "What we measured".`);
};

let own = null;
function addOwn(data, picture) {
  own = { data, picture };
  let o = $("case").querySelector("[value=own]");
  if (!o) { o = new Option("", "own"); $("case").append(o); }
  o.textContent = data.title;
  $("case").value = "own";
  useCase(data, picture);
  if (tab !== "score" && tab !== "count") show("score");
}

$("open-image").onclick = () => $("image-file").click();
$("open-table").onclick = () => $("table-file").click();
$("image-file").onchange = (e) => { const f = e.target.files[0]; e.target.value = ""; if (f) readPicture(f); };
$("table-file").onchange = async (e) => {
  const f = e.target.files[0];
  e.target.value = "";
  if (!f) return;
  stopDetector();
  try { addOwn({ ...fromCsv(await f.text()), id: "table", kind: "built", title: `My table: ${f.name}`, note: "Read from your file. It stays in this browser." }, null); fail(""); }
  catch (err) { fail(err.message); }
};

// ---------- wiring ----------
function show(name) {
  tab = name;
  for (const b of document.querySelectorAll("[role=tab]")) {
    const on = b.id === `tab-${name}`;
    b.setAttribute("aria-selected", on); b.tabIndex = on ? 0 : -1;
    $(b.getAttribute("aria-controls")).hidden = !on;
  }
  $("desk").hidden = name !== "score" && name !== "count";
  viewer.counted = name === "count" ? count?.seen ?? null : null;
  if (name === "results") drawResults();
  if (name === "count") drawCount();
  viewer.draw();
}
const tabs = [...document.querySelectorAll("[role=tab]")];
tabs.forEach((b, i) => {
  b.onclick = () => { show(b.id.slice(4)); window.history.replaceState(null, "", `#${b.id.slice(4)}`); };
  b.onkeydown = (e) => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (d) { const n = tabs[(i + d + tabs.length) % tabs.length]; n.focus(); n.click(); } };
});
$("case").onchange = (e) => (e.target.value === "own" ? (stopDetector(), useCase(own.data, own.picture)) : openCase(e.target.value).catch((err) => fail(`This case did not load. ${err.message}`)));
for (const b of $("view-choice").children) b.onclick = () => {
  look = b.dataset.view;
  for (const q of $("view-choice").children) q.setAttribute("aria-pressed", q === b);
  viewer.setPicture(paint());
};
for (const b of $("tools").children) b.onclick = () => {
  viewer.tool = b.dataset.tool;
  for (const q of $("tools").children) q.setAttribute("aria-pressed", q === b);
  if (c.kind !== "built" && b.dataset.tool !== "move") {         // one must see the cells one corrects
    for (const m of ["negative", "other"]) { viewer.marks[m] = true; document.querySelector(`[data-mark=${m}]`).checked = true; }
    viewer.draw();
  }
};
for (const m of document.querySelectorAll("[data-mark]")) m.onchange = () => { viewer.marks[m.dataset.mark] = m.checked; viewer.draw(); };
$("ambiguous").onchange = () => { update(); restart(); };
$("undo").onclick = () => undo(); $("reset").onclick = () => undo(true);
$("save").onclick = () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([toCsv({ ...c, pos: stainedList() })], { type: "text/csv" }));
  a.download = `${c.id}-cells.csv`; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
$("zoom-in").onclick = () => viewer.zoomAt(1.5); $("zoom-out").onclick = () => viewer.zoomAt(1 / 1.5); $("zoom-fit").onclick = () => viewer.fit();
$("c-ten").onclick = () => countMore(1); $("c-hundred").onclick = () => countMore(10);
$("c-again").onclick = () => { seed++; restart(); };
for (const r of document.querySelectorAll("[name=plan]")) r.onchange = restart;
$("c-score").onchange = $("c-cut").onchange = $("c-true").onchange = drawCount;
const outputs = { "b-tumour": whole, "b-tps": (v) => `${v}%`, "b-immune": whole, "b-patchy": (v) => `${v}%`, "n-true": (v) => `${v}%`, "n-cut": (v) => `${v}%`, "n-deff": whole };
for (const [id, f] of Object.entries(outputs)) {
  const say = () => { $(id).parentElement.querySelector("output").textContent = f(slider(id)); };
  say();
  $(id).addEventListener("input", () => {
    say();
    if (id[0] === "n") drawNeeded(); else useCase(built(), null);
  });
}

async function start() {
  [cutoffs, results, index] = await Promise.all(["data/cutoffs.json", "data/results.json", "data/cases.json"].map(getJson));
  $("case").replaceChildren(...index.map((q) => new Option(q.title, q.id)), new Option("Build a case (computer made)", "built"));
  $("sources").replaceChildren(...SOURCES.map(([t, u]) => { const a = make("a", t); a.href = u; return make("li", a); }));
  const d = results.counting?.by_n["100"]?.plans["1"].tps5to95;
  if (d) $("n-note").textContent = `On real lung cancer maps, 100 cells counted in one spot had a middle design effect of ${d.median_deff}. That is like having counted about ${Math.round(100 / d.median_deff)} independent cells.`;
  drawNeeded();
  const want = location.hash.slice(1);
  if (tabs.some((b) => b.id === `tab-${want}`)) show(want);
  await openCase(index[0]?.id ?? "built");
}
start().catch((e) => fail(`The demo data did not load. If you opened the file directly, serve the folder instead: python3 -m http.server. (${e.message})`));
