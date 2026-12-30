// Keeps the page responsive while the detector works.
import { detect, loadModel } from "./detector.mjs";

let model;
onmessage = async ({ data }) => {
  try {
    model ??= await loadModel(new URL("model/", import.meta.url));
    const cells = detect(model, data.pixels, data.width, data.height, 4, (f) => postMessage({ progress: f }));
    postMessage({ cells });
  } catch (e) {
    postMessage({ error: String(e?.message ?? e) });
  }
};
