// Builds the public copy of the demo in dist/. It leaves out what may not be used commercially:
// the three IGNITE brown-stain cases and the detector trained on them (CC BY-NC-SA 4.0).
import { cpSync, mkdirSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";

const SKIP = new Set(["dist", "model", "detector-worker.mjs", "build-public.mjs", "vercel.json"]);
rmSync("dist", { recursive: true, force: true });
mkdirSync("dist");
for (const name of readdirSync(".")) if (!SKIP.has(name)) cpSync(name, `dist/${name}`, { recursive: true });
rmSync("dist/data/ignite", { recursive: true, force: true });

function swap(file, from, to) {
  const text = readFileSync(file, "utf8");
  const out = text.replace(from, to);
  if (out === text) throw new Error(`${file}: nothing to replace for ${from}`);
  writeFileSync(file, out);
}

const cases = JSON.parse(readFileSync("dist/data/cases.json", "utf8")).filter((c) => c.folder !== "ignite");
writeFileSync("dist/data/cases.json", JSON.stringify(cases));
swap("dist/index.html", '<button id="open-image">', '<button id="open-image" hidden>');
swap(
  "dist/index.html",
  /<p>Cases E to G, and the training data of the detector:.*?<\/p>/,
  "<p>The brown-stain cases and the cell detector are not part of this public demo, because their data may only be used non-commercially.</p>",
);
swap("dist/index.html", /\s*<p><strong>Cases E to G<\/strong>.*?<\/p>/, "");
swap("dist/index.html", /\s*<h2>The detector<\/h2>\s*<p>.*?<\/p>/, "");
console.log(`dist/ is ready with ${cases.length} cases`);
