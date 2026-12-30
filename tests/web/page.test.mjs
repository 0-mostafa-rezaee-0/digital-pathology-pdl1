import test from "node:test";
import assert from "node:assert/strict";
import { existsSync } from "node:fs";

let openPage;
try { ({ openPage } = await import("./harness.mjs")); } catch { /* run "npm install" in this folder to include these */ }
const hasModel = existsSync(new URL("../../web/model/cellnet.bin", import.meta.url));
const opts = { skip: !openPage ? "jsdom is not installed" : !hasModel && "the non-commercial IGNITE files are not in this repository" };

test("the page scores, edits, undoes and counts", opts, async () => {
  const p = await openPage();
  assert.equal(p.text("tps"), "0.8%");
  assert.equal(p.text("cps"), "6.8");
  assert.match(p.text("split"), /Same cells, two answers/);
  assert.equal(p.$("verdicts").children.length, 10);
  assert.match(p.$("verdicts").textContent, /TPS ≥ 1%✕ negative/);

  // Correct cells from the keyboard: one more stained tumour cell, then back.
  const before = p.text("tps-sum");
  p.key("n"); p.key("t"); p.key("s");
  assert.notEqual(p.text("tps-sum") + p.text("cps-sum"), before);
  p.$("reset").click();
  assert.equal(p.text("tps-sum"), before);
  assert.ok(p.$("undo").disabled);

  // Unsure cells counted as stained: the published upper values.
  p.$("ambiguous").click();
  assert.equal(p.text("cps"), "12.1");
  p.$("ambiguous").click();
  assert.equal(p.text("cps"), "6.8");

  // Counting to the end reaches the whole-field score.
  p.$("tab-count").click();
  assert.ok(p.$("panel-score").hidden && !p.$("panel-count").hidden && !p.$("desk").hidden);
  p.$("c-ten").click();
  assert.match(p.text("c-say"), /^After 10 tumour cells: TPS/);
  p.$("c-true").click();
  for (let i = 0; i < 60 && !p.$("c-ten").disabled; i++) p.$("c-hundred").click();
  assert.match(p.text("c-say"), /After 5,572 tumour cells: TPS 0\.8%.*inside the interval/);
  assert.ok(p.$("c-chart").querySelector("svg path"));

  // Every shipped case opens; brown-stain cases admit that CPS is a lower limit.
  for (const o of [...p.$("case").options].map((q) => q.value).filter((v) => v !== "built")) {
    p.change(p.$("case"), o);
    await p.until(() => p.text("case-note").startsWith([...p.$("case").options].find((q) => q.value === o).textContent), o);
    if (o.startsWith("patient")) assert.match(p.text("cps"), /^≥ /);
  }

  // On brown stain CPS stays a lower limit, also after one immune cell is marked, and is never "negative".
  p.$("tab-score").click();
  p.change(p.$("case"), "patient120_pdl1_roi9");
  await p.until(() => p.text("case-note").includes("brown stain E"), "case E");
  p.key("n"); p.key("i"); p.key("s");
  assert.match(p.text("cps"), /^≥ /);
  const row = (re) => [...p.$("verdicts").children].find((q) => re.test(q.textContent)).children[2].textContent;
  assert.equal(row(/CPS ≥ 10.*/), "✓ positive");
  assert.match(p.$("verdicts").textContent, /Urothelial carcinoma, 22C3 \(no longer used in the US\)/);

  // In the counting section a click never edits.
  p.document.querySelector("[data-tool=stain]").click();
  p.$("tab-count").click(); p.$("c-hundred").click();
  const said = p.text("c-say"), sum = p.text("tps-sum");
  for (let x = 200; x < 700; x += 25) for (let y = 60; y < 540; y += 25) { p.pointer("pointerdown", x, y); p.pointer("pointerup", x, y); }
  assert.equal(p.text("c-say"), said); assert.equal(p.text("tps-sum"), sum);

  // Leaving a case stops a running detector.
  p.$("tab-score").click();
  p.$("try-here").click();
  assert.ok(!p.$("busy").hidden);
  p.change(p.$("case"), "built");
  await p.tick(50);
  assert.ok(p.$("busy").hidden && p.$("case").value === "built" && !p.$("builder").hidden);

  // A made-up case follows its sliders exactly.
  p.$("tab-score").click();
  p.change(p.$("case"), "built");
  await p.until(() => !p.$("builder").hidden, "builder");
  p.change(p.$("b-tps"), "12"); p.change(p.$("b-immune"), "30");
  assert.equal(p.text("tps"), "12%"); assert.equal(p.text("cps"), "42");
  p.change(p.$("b-tumour"), "50");
  assert.match(p.text("adequate"), /Only 50 tumour cells/);

  // Clicking a cell with a tool changes it.
  const drawn = p.snapshot("canvas").length;
  assert.ok(drawn > 1000);
  p.document.querySelector("[data-tool='2']").click();
  let hit = false;
  for (let x = 150; x < 750 && !hit; x += 6) for (let y = 40; y < 560 && !hit; y += 6) {
    p.pointer("pointerdown", x, y); p.pointer("pointerup", x, y);
    hit = !p.$("undo").disabled;
  }
  assert.ok(hit && /Changed\. Now: Other cell/.test(p.text("picked")));

  // The detector turns a picture into a new case.
  p.sendFile("image-file", { name: "bad.txt", bytes: new Uint8Array([1, 2, 3]) });
  await p.until(() => !p.$("fail").hidden, "refusal");
  assert.match(p.text("fail"), /could not be read as a picture/);
  p.sendFile("image-file", { name: "tile.png", bytes: p.picture(200, 160) });
  await p.until(() => p.$("case").value === "own", "detector");
  assert.match(p.text("case-note"), /My image: tile\.png.*cells found by the detector/);
  assert.ok(p.$("busy").hidden);

  // So does a cell table; a broken one is refused in words.
  p.sendFile("table-file", { name: "t.csv", text: async () => "x,y,type,pdl1\n1,1,tumour,1\n9,9,tumour,0\n5,5,immune,1\n" });
  await p.until(() => p.text("case-note").startsWith("My table"), "table");
  assert.equal(p.text("tps") + p.text("cps"), "50%100");
  assert.ok(p.$("builder").hidden);
  p.change(p.$("case"), "own");
  assert.ok(p.$("builder").hidden);
  p.sendFile("table-file", { name: "t.csv", text: async () => "a,b\n1,2\n" });
  await p.until(() => !p.$("fail").hidden, "refusal");
  assert.match(p.text("fail"), /Column "x" is missing/);
  p.change(p.$("case"), "built");
  await p.until(() => p.$("fail").hidden, "message cleared");

  p.$("tab-results").click();
  assert.ok(p.$("panel-results").querySelectorAll("article").length >= 4);
  assert.deepEqual(p.errors, []);
  assert.ok(p.$("fail").hidden, p.text("fail"));
});
