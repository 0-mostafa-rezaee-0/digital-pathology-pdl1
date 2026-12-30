// Runs the small cell detector (src/pdl1score/detector.py) in plain JavaScript, no library.
// Load with loadModel(), then detect(). Slow but fine for a field of view; run it in detector-worker.mjs.

/** Read web/model/cellnet.json + cellnet.bin into plain float layers. */
export function unpack(meta, buffer) {
  const layers = {};
  for (const l of meta.layers) {
    const n = l.in * l.out * l.size * l.size;
    const q = new Int8Array(buffer, l.at, n);
    let at = l.at + n + ((4 - (n % 4)) % 4);
    const scale = new Float32Array(buffer.slice(at, at + 4 * l.out)); at += 4 * l.out;
    const bias = new Float32Array(buffer.slice(at, at + 4 * l.out));
    const w = new Float32Array(n), per = n / l.out;
    for (let o = 0; o < l.out; o++) for (let i = 0; i < per; i++) w[o * per + i] = q[o * per + i] * scale[o];
    layers[l.name] = { ...l, w, bias };
  }
  return { meta, layers };
}

export async function loadModel(base) {
  const [meta, bin] = await Promise.all([
    fetch(new URL("cellnet.json", base)).then((r) => r.json()),
    fetch(new URL("cellnet.bin", base)).then((r) => r.arrayBuffer()),
  ]);
  return unpack(meta, bin);
}

// A tensor is { c, h, w, d } with d in channel, row, column order.
function conv(x, l, relu = true) {
  const h = Math.ceil(x.h / l.stride), w = Math.ceil(x.w / l.stride), n = h * w, d = new Float32Array(l.out * n);
  for (let o = 0; o < l.out; o++) d.fill(l.bias[o], o * n, (o + 1) * n);
  (l.size === 3 ? conv3 : conv1)(x, l, d, h, w);
  if (relu) for (let i = 0; i < d.length; i++) if (d[i] < 0) d[i] = 0;
  return { c: l.out, h, w, d };
}

/** 3x3 with a border of zeros. All nine products of a kernel are added in one step, which is about
 * three times faster than one kernel weight at a time. */
function conv3(x, l, d, h, w) {
  const W = l.w, st = l.stride, pw = x.w + 2, ph = x.h + 2, p = new Float32Array(x.c * ph * pw);
  for (let c = 0; c < x.c; c++) for (let y = 0; y < x.h; y++) {
    const from = (c * x.h + y) * x.w;
    p.set(x.d.subarray(from, from + x.w), (c * ph + y + 1) * pw + 1);
  }
  for (let o = 0; o < l.out; o++) for (let i = 0; i < l.in; i++) {
    const k = (o * l.in + i) * 9;
    const a = W[k], b = W[k + 1], c = W[k + 2], e = W[k + 3], f = W[k + 4], g = W[k + 5], q = W[k + 6], r = W[k + 7], s = W[k + 8];
    for (let y = 0; y < h; y++) {
      let u = (i * ph + y * st) * pw, v = u + pw, z = v + pw, t = (o * h + y) * w;
      for (const end = t + w; t < end; t++, u += st, v += st, z += st)
        d[t] += a * p[u] + b * p[u + 1] + c * p[u + 2] + e * p[v] + f * p[v + 1] + g * p[v + 2] + q * p[z] + r * p[z + 1] + s * p[z + 2];
    }
  }
}

function conv1(x, l, d, h, w) {
  const W = l.w, n = h * w, p = x.d;
  for (let o = 0; o < l.out; o++) for (let i = 0; i < l.in; i++) {
    const k = W[o * l.in + i];
    for (let t = o * n, s = i * n, end = t + n; t < end; t++, s++) d[t] += k * p[s];
  }
}

function upsampleJoin(a, b) {
  const d = new Float32Array((a.c + b.c) * b.h * b.w);
  for (let c = 0; c < a.c; c++) for (let y = 0; y < b.h; y++) for (let x = 0; x < b.w; x++)
    d[(c * b.h + y) * b.w + x] = a.d[(c * a.h + (y >> 1)) * a.w + (x >> 1)];
  d.set(b.d, a.c * b.h * b.w);
  return { c: a.c + b.c, h: b.h, w: b.w, d };
}

/** Heat maps for an RGBA or RGB image. Returns { h, w, prob } with prob = 3 maps of h x w. */
export function heatmaps(model, pixels, width, height, channels = 4, progress = () => {}) {
  const { meta, layers } = model, up32 = (v) => Math.ceil(v / 32) * 32;
  const H = up32(height), W = up32(width);
  let x = { c: 3, h: H, w: W, d: new Float32Array(3 * H * W) };
  for (let c = 0; c < 3; c++) {
    x.d.fill((1 - meta.mean[c]) / meta.std, c * H * W, (c + 1) * H * W);       // white border
    for (let y = 0; y < height; y++) for (let i = 0; i < width; i++)
      x.d[(c * H + y) * W + i] = (pixels[(y * width + i) * channels + c] / 255 - meta.mean[c]) / meta.std;
  }
  let done = 0;
  const run = (name) => { x = conv(x, layers[name]); progress(++done / meta.layers.length); };
  const skips = [];
  for (let s = 0; s < 5; s++) {
    for (let b = 0; layers[`down.${s}.${b}`]; b++) run(`down.${s}.${b}`);
    skips.push(x);
  }
  for (let u = 0; u < 3; u++) {
    x = upsampleJoin(x, skips[3 - u]);
    run(`up.${u}.0`); run(`up.${u}.1`);
  }
  x = conv(x, layers.head, false);
  progress(1);
  const h = Math.ceil(height / meta.stride), w = Math.ceil(width / meta.stride), prob = new Float32Array(3 * h * w);
  for (let c = 0; c < 3; c++) for (let y = 0; y < h; y++) for (let i = 0; i < w; i++)
    prob[(c * h + y) * w + i] = 1 / (1 + Math.exp(-x.d[(c * x.h + y) * x.w + i]));
  return { h, w, prob };
}

/** Cells from heat maps: [{ x, y (pixels), cls, score }], one per spot, strongest first. */
export function peaks({ h, w, prob }, meta, threshold = meta.threshold) {
  const n = h * w, best = new Float32Array(n), cls = new Uint8Array(n), found = [];
  for (let i = 0; i < n; i++) for (let c = 0; c < 3; c++) if (prob[c * n + i] > best[i]) { best[i] = prob[c * n + i]; cls[i] = c; }
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const i = y * w + x, v = best[i];
    if (v < threshold) continue;
    let top = true;
    for (let dy = -1; dy <= 1 && top; dy++) for (let dx = -1; dx <= 1; dx++) {
      const yy = y + dy, xx = x + dx;
      if (yy >= 0 && yy < h && xx >= 0 && xx < w && best[yy * w + xx] > v) { top = false; break; }
    }
    if (top) found.push({ x: (x + 0.5) * meta.stride, y: (y + 0.5) * meta.stride, cls: cls[i], score: v });
  }
  found.sort((a, b) => b.score - a.score);
  const r = meta.nms_um / meta.um_per_px, cell = Math.max(r, 1), grid = new Map(), out = [];
  const key = (a, b) => a * 65536 + b;
  for (const p of found) {
    const gx = Math.floor(p.x / cell) + 1, gy = Math.floor(p.y / cell) + 1;
    let free = true;
    for (let a = gx - 1; a <= gx + 1 && free; a++) for (let b = gy - 1; b <= gy + 1 && free; b++)
      for (const q of grid.get(key(a, b)) ?? []) if (Math.hypot(p.x - q.x, p.y - q.y) <= r) { free = false; break; }
    if (!free) continue;
    out.push(p);
    const k = key(gx, gy);
    grid.has(k) ? grid.get(k).push(p) : grid.set(k, [p]);
  }
  return out;
}

export function detect(model, pixels, width, height, channels = 4, progress) {
  return peaks(heatmaps(model, pixels, width, height, channels, progress), model.meta);
}
