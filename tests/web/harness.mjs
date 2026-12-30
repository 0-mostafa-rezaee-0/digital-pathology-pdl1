// Loads the real page in jsdom with a real canvas behind it. No browser is involved, so this checks
// behaviour and drawing, not layout.
import { readFileSync } from "node:fs";
import { createCanvas, loadImage, ImageData } from "@napi-rs/canvas";
import { JSDOM } from "jsdom";
import { detect, unpack } from "../../web/detector.mjs";

const WEB = new URL("../../web/", import.meta.url);
const tick = (ms = 0) => new Promise((r) => setTimeout(r, ms));

export async function openPage({ hash = "", width = 900, height = 600 } = {}) {
  const dom = new JSDOM(readFileSync(new URL("index.html", WEB), "utf8").replace(/<script[^>]*><\/script>/, ""),
    { url: `http://localhost/${hash}`, pretendToBeVisual: true });
  const { window } = dom, { document } = window, errors = [];
  Object.defineProperty(window.HTMLElement.prototype, "clientWidth", { get: () => width, configurable: true });
  Object.defineProperty(window.HTMLElement.prototype, "clientHeight", { get: () => height, configurable: true });
  window.HTMLElement.prototype.setPointerCapture = () => {};
  const backing = new WeakMap(), real = (el) => {
    let k = backing.get(el);
    if (!k || k.width !== el.width || k.height !== el.height) backing.set(el, k = createCanvas(el.width, el.height));
    return k;
  };
  const unwrap = (v) => (v instanceof window.HTMLCanvasElement ? real(v) : v?.picture ?? v);
  window.HTMLCanvasElement.prototype.getContext = function () {
    const el = this;
    return new Proxy({}, {
      get: (_, p) => { const g = real(el).getContext("2d"), v = g[p]; return typeof v === "function" ? (...a) => g[p](...a.map(unwrap)) : v; },
      set: (_, p, v) => { real(el).getContext("2d")[p] = v; return true; },
    });
  };
  const file = (u) => new URL(String(u).replace(/^http:\/\/localhost\//, ""), WEB);
  class FakeImage {
    async decode() { this.picture = await loadImage(readFileSync(file(this.src))); this.naturalWidth = this.picture.width; this.naturalHeight = this.picture.height; }
  }
  // The worker runs the same detector code, in this thread.
  const bin = readFileSync(new URL("model/cellnet.bin", WEB)), model = unpack(JSON.parse(readFileSync(new URL("model/cellnet.json", WEB))),
    bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.byteLength));
  class FakeWorker {
    postMessage(m) { setTimeout(() => this.stopped || this.onmessage({ data: { cells: detect(model, m.pixels, m.width, m.height) } }), 0); }
    terminate() { this.stopped = true; }
  }
  const globals = {
    Worker: FakeWorker, createImageBitmap: async (f) => { const picture = await loadImage(f.bytes); return { picture, width: picture.width, height: picture.height }; },
    window, document, location: window.location, ImageData, Image: FakeImage, Option: window.Option, Blob: window.Blob,
    getComputedStyle: () => ({ getPropertyValue: (n) => ({ "--tumour": "#257de0", "--immune": "#f47230", "--other": "#8b857e" })[n] ?? "" }),
    requestAnimationFrame: (f) => setTimeout(f, 0), ResizeObserver: class { observe() {} },
    fetch: async (u) => { try { const b = readFileSync(file(u)); return { ok: true, status: 200, json: async () => JSON.parse(b), arrayBuffer: async () => b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) }; } catch { return { ok: false, status: 404 }; } },
  };
  for (const [k, v] of Object.entries(globals)) Object.defineProperty(globalThis, k, { value: v, configurable: true, writable: true });
  window.addEventListener("error", (e) => errors.push(e.message));
  await import(new URL(`app.mjs?${Math.random()}`, WEB));
  const $ = (id) => document.getElementById(id);
  const until = async (f, what) => { for (let i = 0; i < 200; i++) { if (f()) return; await tick(20); } throw new Error(`timed out: ${what}; page says "${$("fail").textContent}"`); };
  await until(() => $("tps").textContent, "first case");
  return {
    dom, $, document, errors, tick, until, snapshot: (id) => real($(id)).toBuffer("image/png"),
    text: (id) => $(id).textContent,
    change: (el, v) => { el.value = v; el.dispatchEvent(new window.Event("input", { bubbles: true })); el.dispatchEvent(new window.Event("change", { bubbles: true })); },
    sendFile: (id, f) => { Object.defineProperty($(id), "files", { value: [f], configurable: true }); $(id).dispatchEvent(new window.Event("change")); },
    picture: (w, h) => { const k = createCanvas(w, h), g = k.getContext("2d"); g.fillStyle = "#eee"; g.fillRect(0, 0, w, h); g.fillStyle = "#6070a0"; for (let i = 0; i < 12; i++) { g.beginPath(); g.arc(20 + 45 * (i % 4), 25 + 50 * Math.floor(i / 4), 8, 0, 7); g.fill(); } return k.toBuffer("image/png"); },
    key: (k) => $("canvas").dispatchEvent(new window.KeyboardEvent("keydown", { key: k, bubbles: true, cancelable: true })),
    pointer: (type, x, y) => { const e = new window.MouseEvent(type, { bubbles: true, clientX: x, clientY: y }); Object.defineProperties(e, { pointerId: { value: 1 }, offsetX: { value: x }, offsetY: { value: y } }); $("canvas").dispatchEvent(e); },
  };
}
