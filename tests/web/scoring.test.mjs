import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import * as S from "../../web/scoring.mjs";
import * as T from "../../web/stats.mjs";

const read = (p) => JSON.parse(readFileSync(new URL(p, import.meta.url)));
const golden = read("../golden.json"), cutoffs = read("../../web/data/cutoffs.json");
const near = (a, b, tol = 1e-9) => (a == null || b == null ? assert.equal(a, b) : assert.ok(Math.abs(a - b) <= tol, `${a} vs ${b}`));

test("scores, verdicts and intervals equal the Python ones", () => {
  for (const g of golden.cases) {
    const [tumourPos, tumourNeg, immunePos] = g.counts;
    const c = { tumourPos, tumourNeg, immunePos, immuneNeg: 0, other: 0 };
    const s = S.scoreCounts(c, ...g.ic_areas);
    near(s.tps, g.scores.tps); near(s.cps, g.scores.cps); near(s.cpsUncapped, g.scores.cps_uncapped); near(s.ic, g.scores.ic);
    assert.equal(s.adequate, g.scores.adequate);
    for (const k of cutoffs) assert.equal(S.isPositive(k, s), g.verdicts[k.key], k.key);
    for (const d of [1, 6.5]) for (const [name, f] of [["tps", T.tpsInterval], ["cps", T.cpsInterval]]) {
      const want = g[`${name}_ci_${d}`], got = f(c, d);
      if (want === null) assert.equal(got, null);
      else { near(got[0], want[0], 1e-7); near(got[1], want[1], 1e-7); }
    }
  }
  for (const [k, n, lo, hi] of golden.wilson) { const w = T.wilson(k, n); near(w[0], lo); near(w[1], hi); }
  for (const [p, c, deff, n] of golden.cells_needed) assert.equal(T.cellsNeeded(p, c, { deff }), n);
});

for (const id of read("../../web/data/cases.json")) {
  test(`case ${id.id} is complete and scores as published`, () => {
    const c = read(`../../web/data/${id.folder}/${id.id}.json`);
    for (const k of ["x", "y", "type", "pos"]) assert.equal(c[k].length, id.cells);
    assert.ok(c.x.every((v) => v >= -1 && v <= c.width + 1) && c.y.every((v) => v >= -1 && v <= c.height + 1));
    const real = read("../../results/real_fields.json").fields.find((f) => f.field === id.id);
    if (!real) return;
    const s = S.scoreCounts(S.countCells(c.type, c.pos));
    near(s.tps, real.ambiguous_negative.tps, 6e-4); near(s.cps, real.ambiguous_negative.cps, 6e-4);
  });
}

test("every counting plan looks at each tumour cell once and ends at the full score", () => {
  const rand = T.rng(3), n = 900;
  const cells = { x: [], y: [], type: [], pos: [] };
  for (let i = 0; i < n; i++) {
    cells.x.push(rand() * 500); cells.y.push(rand() * 500);
    cells.type.push(Math.floor(rand() * 3)); cells.pos.push(rand() < 0.3 ? 1 : 0);
  }
  const full = S.countCells(cells.type, cells.pos);
  for (const plan of ["random", "patch", "patches"]) {
    const steps = T.countingOrder(cells, plan, T.rng(5));
    const flat = steps.flat();
    assert.equal(new Set(flat).size, flat.length, plan);
    const c = S.countCells(cells.type, cells.pos, flat);
    assert.equal(c.tumourPos, full.tumourPos); assert.equal(c.tumourNeg, full.tumourNeg);
    assert.ok(steps.slice(0, -1).every((s) => s.filter((i) => cells.type[i] === S.TUMOUR).length === 10));
    if (plan === "random") assert.equal(c.immunePos, full.immunePos);
    else assert.ok(c.immunePos <= full.immunePos && c.immunePos >= full.immunePos - 5);
  }
});
