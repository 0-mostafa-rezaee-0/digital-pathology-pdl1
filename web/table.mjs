// Cell tables in and out as CSV: x, y, type, pdl1 (and area when known).
import { TUMOUR, IMMUNE, OTHER } from "./scoring.mjs";

const NAMES = ["tumour", "immune", "other"];
const CODES = { tumour: TUMOUR, tumor: TUMOUR, immune: IMMUNE, lymphocyte: IMMUNE, macrophage: IMMUNE, other: OTHER, "non-tumour": OTHER, "non-tumor": OTHER };
const YES = new Set(["1", "true", "yes", "positive", "pos", "+"]), NO = new Set(["0", "false", "no", "negative", "neg", "-", ""]);

export function toCsv(c) {
  const area = c.area ? ",area" : "";
  return `x,y,type,pdl1${area}\n` + (c.rawX ?? c.x).map((x, i) =>
    `${x},${(c.rawY ?? c.y)[i]},${NAMES[c.type[i]]},${c.pos[i] ? 1 : 0}${area ? "," + c.area[i] : ""}`).join("\n") + "\n";
}

/** Read a cell table. Throws with the row number when something is wrong. */
export function fromCsv(textIn) {
  const rows = textIn.replace(/^\uFEFF/, "").split(/\r?\n/).filter((l) => l.trim());
  if (rows.length < 2) throw new Error("The table has no cells.");
  const sep = rows[0].includes(";") ? ";" : rows[0].includes("\t") ? "\t" : ",";
  const cut = (l) => l.split(sep).map((v) => v.trim().replace(/^"|"$/g, ""));
  const head = cut(rows[0]).map((v) => v.toLowerCase()), at = (n) => head.indexOf(n);
  for (const n of ["x", "y", "type", "pdl1"]) if (at(n) < 0) throw new Error(`Column "${n}" is missing. Needed: x, y, type, pdl1. Optional: area.`);
  if (rows.length > 200001) throw new Error("Too many cells: 200,000 is the limit.");
  const c = { x: [], y: [], type: [], pos: [] }, hasArea = at("area") >= 0;
  if (hasArea) c.area = [];
  rows.slice(1).forEach((l, i) => {
    const v = cut(l), row = `Row ${i + 2}`, x = Number(v[at("x")]), y = Number(v[at("y")]);
    if (v[at("x")] === "" || v[at("y")] === "" || !Number.isFinite(x) || !Number.isFinite(y)) throw new Error(`${row}: x and y must be numbers.`);
    const type = CODES[(v[at("type")] ?? "").toLowerCase()], p = (v[at("pdl1")] ?? "").toLowerCase();
    if (type === undefined) throw new Error(`${row}: type must be tumour, immune or other.`);
    if (!YES.has(p) && !NO.has(p)) throw new Error(`${row}: pdl1 must be 1 or 0.`);
    c.x.push(x); c.y.push(y); c.type.push(type); c.pos.push(YES.has(p) ? 1 : 0);
    if (hasArea) {
      const a = Number(v[at("area")]);
      if (!(a >= 0)) throw new Error(`${row}: area must be a number that is not negative.`);
      c.area.push(a);
    }
  });
  const min = (a) => a.reduce((m, v) => Math.min(m, v), Infinity), max = (a) => a.reduce((m, v) => Math.max(m, v), -Infinity);
  const x0 = min(c.x), y0 = min(c.y), span = Math.max(max(c.x) - x0, max(c.y) - y0, 1), k = 1000 / span;
  const pad = 15;
  c.rawX = c.x; c.rawY = c.y;                       // what the file said, for saving
  c.x = c.x.map((v) => (v - x0) * k + pad); c.y = c.y.map((v) => (v - y0) * k + pad);
  return { ...c, width: max(c.x) + pad, height: max(c.y) + pad, um_per_px: 1, noScale: true };
}
