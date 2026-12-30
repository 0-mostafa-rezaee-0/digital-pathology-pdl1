// A made-up case with chosen scores. It shows arithmetic and clustering, nothing about real tissue.
import { TUMOUR, IMMUNE, OTHER } from "./scoring.mjs";
import { rng } from "./stats.mjs";

/**
 * Tumour cells sit in round nests, immune and other cells between them. `patchy` 0 to 1 sets how
 * strongly stained tumour cells keep together: 0 is a coin toss per cell, 1 is one stained region.
 */
export function buildCase({ tumour, tps, immunePer100, patchy, seed = 11 }) {
  const rand = rng(seed), width = 1000, height = 750, c = { x: [], y: [], type: [], pos: [], area: [] };
  const gauss = () => Math.sqrt(-2 * Math.log(1 - rand())) * Math.cos(2 * Math.PI * rand());
  const nests = Array.from({ length: 9 }, (_, i) => ({
    x: 170 + 330 * (i % 3) + 40 * gauss(), y: 130 + 245 * Math.floor(i / 3) + 25 * gauss(), r: 95 + 25 * rand() }));
  const taken = new Map(), gap = Math.min(13, 620 / Math.sqrt(tumour + 1));
  const free = (x, y) => {
    const a = Math.floor(x / gap), b = Math.floor(y / gap);
    for (let i = a - 1; i <= a + 1; i++) for (let j = b - 1; j <= b + 1; j++)
      for (const [u, v] of taken.get(i * 9999 + j) ?? []) if (Math.hypot(u - x, v - y) < gap * 0.8) return false;
    const k = a * 9999 + b;
    taken.has(k) ? taken.get(k).push([x, y]) : taken.set(k, [[x, y]]);
    return true;
  };
  const place = (n, spot, type, area) => {
    for (let i = 0; i < n; i++) {
      let p = spot();
      for (let t = 0; t < 40 && !free(...p); t++) p = spot();
      c.x.push(p[0]); c.y.push(p[1]); c.type.push(type); c.pos.push(0); c.area.push(area);
    }
  };
  const inside = (x, y) => x > 6 && y > 6 && x < width - 6 && y < height - 6;
  const inNest = () => {
    for (;;) {
      const q = nests[Math.floor(rand() * 9)], a = 2 * Math.PI * rand(), r = q.r * Math.sqrt(rand());
      const x = q.x + r * Math.cos(a), y = q.y + r * Math.sin(a);
      if (inside(x, y)) return [x, y];
    }
  };
  const between = () => {
    for (let t = 0; ; t++) {
      const x = 7 + rand() * (width - 14), y = 7 + rand() * (height - 14);
      if (t > 60 || nests.every((q) => Math.hypot(q.x - x, q.y - y) > q.r + 4)) return [x, y];
    }
  };
  place(tumour, inNest, TUMOUR, 90);
  const stainedImmune = Math.round((tumour * immunePer100) / 100);
  const immune0 = c.x.length;
  place(stainedImmune * 2 + 60, between, IMMUNE, 45);
  place(Math.round(tumour * 0.25), between, OTHER, 60);
  // Stained tumour cells: rank by a mix of place and chance, stain the top share. The count is exact.
  const order = [...Array(tumour).keys()].map((i) => [
    patchy * (c.x[i] / width + 0.35 * Math.sin(c.y[i] / 120)) + (1 - patchy) * 1.4 * rand() + 1e-6 * rand(), i]);
  order.sort((a, b) => b[0] - a[0]).slice(0, Math.round((tumour * tps) / 100)).forEach(([, i]) => { c.pos[i] = 1; });
  for (let i = 0; i < stainedImmune; i++) c.pos[immune0 + i] = 1;
  return { ...c, id: "built", kind: "built", title: "Build a case (computer made)", width, height, um_per_px: 1,
    note: "Computer made. Set the sliders, then count cells to see how patchiness fools a small count." };
}
