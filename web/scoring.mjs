// TPS, CPS and the immune-cell (IC) score. Same rules as src/pdl1score/{cells,scoring,cutoffs}.py;
// tests/golden.json holds answers both languages must give.

export const TUMOUR = 0, IMMUNE = 1, OTHER = 2;
export const TYPE_NAMES = ["Tumour cell", "Immune cell", "Other cell"];
export const MIN_TUMOUR_CELLS = 100;

/** Tally cells. `keep` limits the count to some indices. */
export function countCells(type, pos, keep = null) {
  const c = { tumourPos: 0, tumourNeg: 0, immunePos: 0, immuneNeg: 0, other: 0 };
  const add = (i) => {
    if (type[i] === TUMOUR) pos[i] ? c.tumourPos++ : c.tumourNeg++;
    else if (type[i] === IMMUNE) pos[i] ? c.immunePos++ : c.immuneNeg++;
    else c.other++;
  };
  if (keep) for (const i of keep) add(i);
  else for (let i = 0; i < type.length; i++) add(i);
  return c;
}

export const tumourCells = (c) => c.tumourPos + c.tumourNeg;
export const tps = (c) => (tumourCells(c) ? (100 * c.tumourPos) / tumourCells(c) : null);
export const cpsRaw = (c) => (tumourCells(c) ? (100 * (c.tumourPos + c.immunePos)) / tumourCells(c) : null);
export const cps = (c) => (tumourCells(c) ? Math.min(cpsRaw(c), 100) : null);

/** Percent of the tumour area covered by stained immune cells, or null without areas. */
export function icArea(immunePosArea, tumourArea) {
  if (immunePosArea == null || !tumourArea) return null;
  return (100 * immunePosArea) / tumourArea;
}

export function scoreCounts(c, immunePosArea = null, tumourArea = null) {
  return {
    tps: tps(c), cps: cps(c), cpsUncapped: cpsRaw(c), ic: icArea(immunePosArea, tumourArea),
    tumourCells: tumourCells(c), adequate: tumourCells(c) >= MIN_TUMOUR_CELLS,
  };
}

/** true, false, or null when the score this cut-off needs is missing. */
export function isPositive(cutoff, s) {
  const over = (v, t) => (v == null ? null : v >= t);
  if (cutoff.score !== "tps_or_ic") return over(s[cutoff.score], cutoff.threshold);
  const tc = over(s.tps, cutoff.threshold), ic = over(s.ic, cutoff.threshold_ic);
  if (tc || ic) return true;
  return tc == null || ic == null ? null : false;
}
