// Intervals and counting plans. Mirrors src/pdl1score/{intervals,sampling}.py.
import { TUMOUR, IMMUNE, tumourCells } from "./scoring.mjs";

export const Z95 = 1.959963984540054;

export function wilson(k, n, z = Z95) {
  if (n <= 0) return [0, 1];
  const p = k / n, d = 1 + (z * z) / n, mid = (p + (z * z) / (2 * n)) / d;
  const half = (z / d) * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n));
  return [k === 0 ? 0 : Math.max(0, mid - half), k === n ? 1 : Math.min(1, mid + half)];
}

/** 95% interval for TPS in percent. deff > 1 says neighbouring cells are alike. */
export function tpsInterval(c, deff = 1) {
  const t = tumourCells(c);
  if (!t) return null;
  return wilson(c.tumourPos / deff, t / deff).map((v) => 100 * v);
}

/** 95% interval for CPS, 0 to 100: Wilson intervals for its two parts, joined with the MOVER rule. */
export function cpsInterval(c, deff = 1) {
  if (!tumourCells(c)) return null;
  const t = tumourCells(c) / deff, a = c.tumourPos / deff, b = c.immunePos / deff;
  const p = a / t, r = b / t;
  const [pl, ph] = wilson(a, t), [ql, qh] = wilson(b, b + t);
  const rl = ql / (1 - ql), rh = qh >= 1 ? Infinity : qh / (1 - qh);
  const lo = 100 * (p + r - Math.hypot(p - pl, r - rl)), hi = 100 * (p + r + Math.hypot(ph - p, rh - r));
  return [Math.min(100, Math.max(0, lo)), Math.min(100, hi)];
}

export function sideOfCutoff(ci, cutoff) {
  if (!ci) return "undecided";
  return ci[0] >= cutoff ? "above" : ci[1] < cutoff ? "below" : "undecided";
}

const LF = [0, 0];
function logFactorial(n) {
  for (let i = LF.length; i <= n; i++) LF.push(LF[i - 1] + Math.log(i));
  return LF[n];
}
function binomTail(n, p, from, to) {
  if (p === 0) return from <= 0 && to >= 0 ? 1 : 0;
  if (p === 1) return from <= n && to >= n ? 1 : 0;
  logFactorial(n);
  let s = 0;
  for (let k = Math.max(0, from); k <= Math.min(n, to); k++)
    s += Math.exp(LF[n] - LF[k] - LF[n - k] + k * Math.log(p) + (n - k) * Math.log1p(-p));
  return s;
}

/** Fewest tumour cells for the TPS interval to clear the cut-off with the given probability. */
export function cellsNeeded(truePct, cutoffPct, { power = 0.9, deff = 1, maxN = 200000 } = {}) {
  const p = truePct / 100, c = cutoffPct / 100;
  if (p === c) return null;
  const chance = (n) => {
    let lo, hi;
    if (p > c) {
      for (lo = 0, hi = n + 1; lo < hi;) {
        const k = (lo + hi) >> 1;
        if (k <= n && wilson(k, n)[0] < c) lo = k + 1; else hi = k;
      }
      return lo <= n ? 1 - binomTail(n, p, 0, lo - 1) : 0;
    }
    for (lo = -1, hi = n; lo < hi;) {
      const k = Math.floor((lo + hi + 1) / 2);
      if (wilson(k, n)[1] < c) lo = k; else hi = k - 1;
    }
    return lo >= 0 ? binomTail(n, p, 0, lo) : 0;
  };
  let lo = 1, hi = 1;
  while (chance(hi) < power) { lo = hi; hi *= 2; if (hi > maxN) return null; }
  while (lo < hi) { const m = (lo + hi) >> 1; if (chance(m) >= power) hi = m; else lo = m + 1; }
  // The chance is saw-toothed in n: step on until it holds for 25 sizes in a row.
  for (let n = lo; ;) {
    let bad = -1;
    for (let m = n + 25; m >= n; m--) if (chance(m) < power) { bad = m; break; }
    if (bad < 0) return Math.ceil(n * deff);
    n = bad + 1;
  }
}

/** Small seeded random number generator (mulberry32), so a run can be repeated. */
export function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * The order in which cells are looked at, as a list of steps of `step` tumour cells.
 * plan "random": tumour cells in random order; immune cells join in proportion (each immune cell is
 *   attached to a random step), as if the reader sampled the whole field evenly.
 * plan "patch": outward from one spot. plan "patches": outward from five spots in turn.
 * Immune cells are counted when they lie inside the area already covered.
 */
export function countingOrder(cells, plan, rand, step = 10) {
  const T = [], I = [];
  for (let i = 0; i < cells.type.length; i++) {
    if (cells.type[i] === TUMOUR) T.push(i); else if (cells.type[i] === IMMUNE) I.push(i);
  }
  const nSteps = Math.ceil(T.length / step);
  const steps = Array.from({ length: nSteps }, () => []);
  if (!T.length) return [];
  if (plan === "random") {
    for (let i = T.length - 1; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [T[i], T[j]] = [T[j], T[i]]; }
    T.forEach((c, i) => steps[Math.floor(i / step)].push(c));
    for (const c of I) steps[Math.floor(rand() * nSteps)].push(c);
    return steps;
  }
  const k = plan === "patches" ? 5 : 1;
  const seeds = Array.from({ length: k }, () => T[Math.floor(rand() * T.length)]);
  const d2 = (i, s) => (cells.x[i] - cells.x[s]) ** 2 + (cells.y[i] - cells.y[s]) ** 2;
  const byDistance = (list) => seeds.map((s) => list.map((i) => [d2(i, s), i]).sort((a, b) => a[0] - b[0] || a[1] - b[1]));
  const tq = byDistance(T), iq = byDistance(I);
  const at = seeds.map(() => 0), ai = seeds.map(() => 0), seen = new Set();
  let n = 0, turn = 0;
  while (n < T.length) {
    const q = turn++ % k;
    while (at[q] < tq[q].length && seen.has(tq[q][at[q]][1])) at[q]++;
    if (at[q] >= tq[q].length) continue;
    const [r2, c] = tq[q][at[q]++];
    const s = steps[Math.floor(n++ / step)];
    seen.add(c);
    s.push(c);
    for (; ai[q] < iq[q].length && iq[q][ai[q]][0] <= r2; ai[q]++) {
      const j = iq[q][ai[q]][1];
      if (!seen.has(j)) { seen.add(j); s.push(j); }
    }
  }
  return steps;
}
