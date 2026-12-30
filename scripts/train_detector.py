"""Train the small detector on IGNITE training patients (CPU is enough: about 45 minutes on 4 cores).

Every 500 steps it is scored on validation patients; the best step is kept. The test patients are
not opened here. Writes data/work/cellnet.pt and results/training_log.json.
"""

import argparse
import time

import numpy as np
import torch
from _common import IGNITE, WORK, r, save
from PIL import Image

from pdl1score.agreement import detection_counts, f1
from pdl1score.detector import STRIDE, CellNet, peaks, predict
from pdl1score.ignite import UM_PER_PX, load_regions

ap = argparse.ArgumentParser()
ap.add_argument("--steps", type=int, default=5000)
ap.add_argument("--batch", type=int, default=20)
ap.add_argument("--minutes", type=float, default=50)
args = ap.parse_args()
CROP, SIGMA = 256, 1.3
rng = np.random.default_rng(7)
torch.manual_seed(7)
Image.MAX_IMAGE_PIXELS = None
WORK.mkdir(parents=True, exist_ok=True)


def image(g):
    f = WORK / "npy" / f"{g.name}.npy"
    if not f.exists():
        f.parent.mkdir(exist_ok=True)
        np.save(f, np.asarray(Image.open(IGNITE / f"images/pdl1/pdl1/{g.name}.png").convert("RGB")))
    return np.load(f, mmap_mode="r")


regions = [g for g in load_regions(IGNITE) if len(g.cls)]
train = [g for g in regions if g.split == "train" and min(g.size_px) >= CROP]
val = [g for g in regions if g.split == "validation" and min(g.size_px) >= CROP]
imgs = {g.name: image(g) for g in train + val}
print(len(train), "training regions,", len(val), "validation regions", flush=True)
by_class = [{} for _ in range(3)]        # class -> patient -> regions that hold it
for g in train:
    for c in np.unique(g.cls):
        by_class[c].setdefault(g.patient, []).append(g)
yy, xx = np.mgrid[0:CROP // STRIDE, 0:CROP // STRIDE]


def sample():
    c = rng.integers(3)                                   # class first, then patient, then region:
    patient = rng.choice(list(by_class[c]))               # rare classes and small patients get a say
    g = by_class[c][patient][rng.integers(len(by_class[c][patient]))]
    px = g.xy_um / UM_PER_PX
    ids = np.nonzero(g.cls == c)[0]
    centre = px[rng.choice(ids)] + rng.uniform(-90, 90, 2)
    w, h = g.size_px
    x0 = int(np.clip(centre[0] - CROP / 2, 0, w - CROP))
    y0 = int(np.clip(centre[1] - CROP / 2, 0, h - CROP))
    a = np.asarray(imgs[g.name][y0:y0 + CROP, x0:x0 + CROP], np.float32) / 255
    q = px - (x0, y0)
    near = np.all((q > -8) & (q < CROP + 8), axis=1)
    q, k = q[near] / STRIDE - 0.5, g.cls[near]
    t = np.zeros((3, CROP // STRIDE, CROP // STRIDE), np.float32)
    for (x, y), kk in zip(q, k):
        xi, yi = int(round(x)), int(round(y))
        ys, xs = slice(max(0, yi - 4), yi + 5), slice(max(0, xi - 4), xi + 5)
        d = np.exp(-((xx[ys, xs] - xi) ** 2 + (yy[ys, xs] - yi) ** 2) / (2 * SIGMA ** 2))
        t[kk, ys, xs] = np.maximum(t[kk, ys, xs], d)
    bx0, by0, bx1, by1 = g.box_px                          # nothing outside the annotated box counts
    m = ((xx * STRIDE + x0 >= bx0) & (xx * STRIDE + x0 < bx1) & (yy * STRIDE + y0 >= by0) & (yy * STRIDE + y0 < by1))
    # Colour: scale and shift each channel's optical density, as scanners and labs do.
    od = -np.log(np.clip(a, 1 / 255, 1))
    a = np.exp(-(od * rng.uniform(0.8, 1.25, 3) * rng.uniform(0.75, 1.3) + rng.uniform(-0.02, 0.04, 3)))
    if rng.random() < 0.5:
        a, t, m = a[:, ::-1], t[:, :, ::-1], m[:, ::-1]
    n = rng.integers(4)
    a, t, m = np.rot90(a, n), np.rot90(t, n, (1, 2)), np.rot90(m, n)
    return np.clip(a, 0, 1).transpose(2, 0, 1).astype(np.float32), t.copy(), m.astype(np.float32).copy()


def focal(logits, t, m):
    """CenterNet focal loss: full weight on cell centres, less near them, easy background fades."""
    p = torch.sigmoid(logits).clamp(1e-4, 1 - 1e-4)
    pos = (t > 0.999).float()
    loss = -(pos * (1 - p) ** 2 * torch.log(p) + (1 - pos) * (1 - t) ** 4 * p ** 2 * torch.log(1 - p))
    return (loss * m[:, None]).sum() / pos.sum().clamp(min=1)


def validate(net, thresholds=(0.2, 0.25, 0.3, 0.35, 0.4)):
    """Mean class F1 on validation. At most one 1024-pixel window per region keeps this short."""
    tot = {t: np.zeros((3, 3)) for t in thresholds}
    for g in val:
        w, h = g.size_px
        bx0, by0, bx1, by1 = g.box_px
        x0, y0 = max(bx0, (bx0 + bx1) // 2 - 512), max(by0, (by0 + by1) // 2 - 512)
        x1, y1 = min(bx1, x0 + 1024), min(by1, y0 + 1024)
        prob = predict(net, np.asarray(imgs[g.name][y0:y1, x0:x1]))
        lo, hi = np.array([x0, y0]) * UM_PER_PX, np.array([x1, y1]) * UM_PER_PX
        inside = np.all((g.xy_um >= lo) & (g.xy_um < hi), axis=1)
        for t in thresholds:
            xy, c, _ = peaks(prob, t)
            tot[t] += detection_counts(g.xy_um[inside] - lo, g.cls[inside], xy, c, 10, 3)
    s = {t: [f1(*row) for row in v] for t, v in tot.items()}
    t = max(s, key=lambda k: np.mean(s[k]))
    return t, s[t]


net = CellNet()
print(sum(p.numel() for p in net.parameters()), "weights", flush=True)
opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=1e-3)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, 3e-3, total_steps=args.steps, pct_start=0.1)
log, best, start, run = [], -1.0, time.time(), []
for step in range(1, args.steps + 1):
    net.train()
    a, t, m = (torch.from_numpy(np.stack(v)) for v in zip(*(sample() for _ in range(args.batch))))
    loss = focal(net(a), t, m)
    opt.zero_grad()
    loss.backward()
    torch.nn.utils.clip_grad_norm_(net.parameters(), 5.0)
    opt.step()
    sched.step()
    run.append(float(loss.detach()))
    late = time.time() - start > args.minutes * 60
    if step % 500 == 0 or step == args.steps or late:
        thr, s = validate(net)
        log.append({"step": step, "loss": r(np.mean(run)), "threshold": thr, "f1_negative": r(s[0]), "f1_positive": r(s[1]),
                    "f1_non_tumour": r(s[2]), "minutes": r((time.time() - start) / 60, 1)})
        print(log[-1], flush=True)
        run = []
        if np.mean(s) > best:
            best = float(np.mean(s))
            torch.save({"net": net.state_dict(), "threshold": thr, "step": step}, WORK / "cellnet.pt")
    elif step in (20, 100):
        print(step, "loss", np.mean(run), f"{(time.time() - start) / step:.2f} s/step", flush=True)
    if late:
        break
save("training_log.json", {"train_regions": len(train), "validation_regions": len(val), "batch": args.batch,
                           "planned_steps": args.steps, "log": log, "best_mean_f1": r(best)})
