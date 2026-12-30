import test from "node:test";
import assert from "node:assert/strict";
import { fromCsv, toCsv } from "../../web/table.mjs";
import { buildCase } from "../../web/synthetic.mjs";
import * as S from "../../web/scoring.mjs";

test("a saved table reads back to the same scores", () => {
  const c = buildCase({ tumour: 400, tps: 7.5, immunePer100: 9, patchy: 0.5 }), d = fromCsv(toCsv(c));
  assert.deepEqual(S.countCells(d.type, d.pos), S.countCells(c.type, c.pos));
  assert.deepEqual(d.area, c.area);
  assert.equal(toCsv(d), toCsv(c));                 // positions as given, not as drawn
});

test("made-up cases hit their numbers exactly and stay inside the picture", () => {
  for (const q of [{ tumour: 50, tps: 0, immunePer100: 0, patchy: 0 }, { tumour: 3000, tps: 100, immunePer100: 80, patchy: 1 }, { tumour: 1000, tps: 45, immunePer100: 12, patchy: 0.7 }]) {
    const c = buildCase(q), n = S.countCells(c.type, c.pos);
    assert.equal(S.tumourCells(n), q.tumour); assert.equal(S.tps(n), q.tps); assert.equal(n.immunePos, (q.tumour * q.immunePer100) / 100);
    assert.ok(c.x.every((x) => x > 0 && x < c.width) && c.y.every((y) => y > 0 && y < c.height));
  }
});

test("bad tables are refused with a reason", () => {
  const bad = { "x,y,type\n1,2,tumour": /pdl1/, "x,y,type,pdl1": /no cells/, "x,y,type,pdl1\n1,,tumour,1": /Row 2/,
    "x,y,type,pdl1\n1,2,tumour,1\n1,2,alien,1": /Row 3: type/, "x,y,type,pdl1\n1,2,immune,maybe": /pdl1 must/, "x,y,type,pdl1,area\n1,2,immune,1,-4": /area/ };
  for (const [t, re] of Object.entries(bad)) assert.throws(() => fromCsv(t), re, t);
  assert.equal(fromCsv("x;y;type;pdl1\r\n1;2;Tumor;Positive\r\n5;9;lymphocyte;no\r\n").type.length, 2);
});
