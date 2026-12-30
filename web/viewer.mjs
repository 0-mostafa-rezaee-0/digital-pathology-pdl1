// The canvas: picture, cell marks, zoom, and finding the cell under the pointer.
import { TUMOUR } from "./scoring.mjs";

const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

/** Fluorescence planes (red PD-L1, green keratin, blue nuclei) to a display picture. */
export function paintPlanes(src, look) {
  const out = new ImageData(src.width, src.height), a = src.data, b = out.data;
  for (let i = 0; i < a.length; i += 4) {
    const p = a[i] / 255, k = a[i + 1] / 255, n = a[i + 2] / 255;
    if (look === "brown") {
      // Light passing through a blue nuclear dye and a brown PD-L1 dye. Keratin is left out: a brown
      // stain slide does not show it.
      const h = 0.75 * n * n, d = 1.5 * p * p;
      b[i] = 245 * Math.exp(-(0.65 * h + 0.27 * d)); b[i + 1] = 243 * Math.exp(-(0.7 * h + 0.57 * d)); b[i + 2] = 243 * Math.exp(-(0.29 * h + 0.78 * d));
    } else {
      b[i] = 255 * p + 15 * n; b[i + 1] = 85 * p + 125 * k + 40 * n; b[i + 2] = 175 * p + 105 * k + 130 * n;
    }
    b[i + 3] = 255;
  }
  return out;
}

export class Viewer {
  constructor(canvas, { onPick }) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.onPick = onPick;
    this.marks = { tumour: true, immune: true, other: false, negative: false };
    this.view = { s: 1, x: 0, y: 0 };
    this.selected = -1;
    this.counted = null;
    this.tool = "move";
    this.fitted = true;
    const pts = new Map();
    let moved = 0;
    canvas.addEventListener("pointerdown", (e) => { canvas.setPointerCapture(e.pointerId); pts.set(e.pointerId, [e.offsetX, e.offsetY]); if (pts.size === 1) moved = 0; });
    canvas.addEventListener("pointermove", (e) => {
      if (!pts.has(e.pointerId)) return;
      const [ox, oy] = pts.get(e.pointerId), old = [...pts.values()];
      pts.set(e.pointerId, [e.offsetX, e.offsetY]);
      moved += Math.hypot(e.offsetX - ox, e.offsetY - oy);
      if (pts.size === 1) { if (moved > 4) this.pan(e.offsetX - ox, e.offsetY - oy); return; }
      const now = [...pts.values()], gap = (q) => Math.hypot(q[0][0] - q[1][0], q[0][1] - q[1][1]);
      this.zoomAt(gap(now) / Math.max(gap(old), 1), (now[0][0] + now[1][0]) / 2, (now[0][1] + now[1][1]) / 2);
    });
    const up = (e) => {
      if (e.type === "pointerup" && pts.size === 1 && moved <= 4) this.click(e.offsetX, e.offsetY);
      pts.delete(e.pointerId);
    };
    canvas.addEventListener("pointerup", up);
    canvas.addEventListener("pointercancel", up);
    canvas.addEventListener("wheel", (e) => { e.preventDefault(); this.zoomAt(Math.exp(-e.deltaY * 0.0015), e.offsetX, e.offsetY); }, { passive: false });
    new ResizeObserver(() => { if (this.fitted) this.fit(); else this.draw(); }).observe(canvas);
  }

  setCase(c, picture) { this.c = c; this.picture = picture; this.selected = -1; this.counted = null; this.fit(); }
  setPicture(picture) { this.picture = picture; this.draw(); }

  fit() {
    const { clientWidth: w, clientHeight: h } = this.canvas;
    if (!this.c || !w || !h) return;
    const s = Math.min(w / this.c.width, h / this.c.height);
    this.view = { s, x: (w - s * this.c.width) / 2, y: (h - s * this.c.height) / 2 };
    this.fitted = true;
    this.draw();
  }

  pan(dx, dy) { this.view.x += dx; this.view.y += dy; this.fitted = false; this.keepInSight(); this.draw(); }

  zoomAt(f, px = this.canvas.clientWidth / 2, py = this.canvas.clientHeight / 2) {
    const v = this.view, s = Math.min(12, Math.max(0.15, v.s * f)), g = s / v.s;
    this.view = { s, x: px - (px - v.x) * g, y: py - (py - v.y) * g };
    this.fitted = false;
    this.keepInSight();
    this.draw();
  }

  keepInSight() {
    const { clientWidth: w, clientHeight: h } = this.canvas, v = this.view;
    v.x = Math.min(w - 60, Math.max(60 - v.s * this.c.width, v.x));
    v.y = Math.min(h - 60, Math.max(60 - v.s * this.c.height, v.y));
  }

  /** Show cell i, zooming in when it would be too small to judge. */
  focusCell(i) {
    this.selected = i;
    const { clientWidth: w, clientHeight: h } = this.canvas, s = Math.max(this.view.s, 2.2 * this.c.um_per_px);
    this.view = { s, x: w / 2 - s * this.c.x[i], y: h / 2 - s * this.c.y[i] };
    this.fitted = false;
    this.draw();
  }

  click(px, py) {
    if (!this.c || this.tool === "move") return;
    const { s, x, y } = this.view, cx = (px - x) / s, cy = (py - y) / s, c = this.c;
    let best = -1, d = (14 / s) ** 2;
    for (let i = 0; i < c.x.length; i++) {
      const q = (c.x[i] - cx) ** 2 + (c.y[i] - cy) ** 2;
      if (q < d) { d = q; best = i; }
    }
    if (best >= 0) this.onPick(best);
  }

  draw() {
    if (this.queued) return;
    this.queued = true;
    requestAnimationFrame(() => { this.queued = false; this.paint(); });
  }

  paint() {
    const { canvas, ctx, c } = this, dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!c || !w || !h) return;
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) { canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = "#111";
    ctx.fillRect(0, 0, w, h);
    const { s, x, y } = this.view;
    ctx.imageSmoothingEnabled = s < 3;
    if (this.picture) ctx.drawImage(this.picture, x, y, s * c.width, s * c.height);
    else { ctx.fillStyle = "#f3eee8"; ctx.fillRect(x, y, s * c.width, s * c.height); }
    const color = [css("--tumour"), css("--immune"), css("--other")], names = ["tumour", "immune", "other"];
    const r = Math.min(7, Math.max(2.3, (3.2 * s) / c.um_per_px));
    const drawn = c.kind === "built";
    for (const pass of [0, 1]) for (let i = 0; i < c.x.length; i++) {
      const pos = this.stained(i);
      if ((pos ? 1 : 0) !== pass) continue;                      // stained cells on top
      const inCount = this.counted?.has(i);
      if (this.counted ? !inCount : !drawn && (!this.marks[names[c.type[i]]] || (!pos && !this.marks.negative))) {
        if (i !== this.selected) continue;
      }
      if (this.counted && !pos && c.type[i] !== TUMOUR) continue;
      const px = x + s * c.x[i], py = y + s * c.y[i];
      if (px < -9 || py < -9 || px > w + 9 || py > h + 9) continue;
      ctx.beginPath();
      ctx.arc(px, py, r, 0, 6.2832);
      if (pos) {
        ctx.fillStyle = color[c.type[i]]; ctx.fill();
        ctx.lineWidth = r > 3 ? 1.2 : 0.8; ctx.strokeStyle = "#fff"; ctx.stroke();
      } else {
        if (r > 2.4 && !drawn) { ctx.lineWidth = 3; ctx.strokeStyle = "rgba(255,255,255,.75)"; ctx.stroke(); }
        ctx.lineWidth = 1.6; ctx.strokeStyle = color[c.type[i]]; ctx.stroke();
      }
    }
    if (this.selected >= 0) {
      const px = x + s * c.x[this.selected], py = y + s * c.y[this.selected];
      for (const [lw, col] of [[5, "#000"], [2.5, "#fff"]]) { ctx.beginPath(); ctx.arc(px, py, r + 7, 0, 6.2832); ctx.lineWidth = lw; ctx.strokeStyle = col; ctx.stroke(); }
    }
    if (c.noScale || drawn) return;                   // no real size to show
    // Scale bar: 50 um.
    const bar = (50 / c.um_per_px) * s;
    ctx.fillStyle = "rgba(0,0,0,.65)"; ctx.fillRect(10, h - 34, bar + 16, 26);
    ctx.fillStyle = "#fff"; ctx.fillRect(18, h - 14, bar, 3);
    if (bar > 44) { ctx.font = "12px system-ui, sans-serif"; ctx.fillText("50 µm", 18, h - 19); }
  }

  stained(i) { return this.c.pos[i]; }
}

