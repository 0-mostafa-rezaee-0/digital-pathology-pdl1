"""Turn data/work/cellnet.pt into the file the browser loads, and score exactly that file.

Batch norm is folded into the convolutions and weights are stored as 8-bit integers with one scale
per output channel. The rounded weights are loaded back into the torch model and saved as
data/work/cellnet_web.pt, so run_detector.py measures what the browser runs, not a better cousin.

Also writes tests/web/detector_fixture.json: a drawn (not real) picture and the torch answer to it.
"""

import json

import numpy as np
import torch
from _common import ROOT, WORK
from torch import nn

from pdl1score.detector import MEAN, STD, STRIDE, CellNet, peaks, predict


def plain_layers(net):
    """(name, conv) in running order, with batch norm folded in."""
    out = []
    for name, m in net.named_modules():
        if isinstance(m, nn.Sequential) and len(m) == 3 and isinstance(m[1], nn.BatchNorm2d):
            c, b = m[0], m[1]
            s = b.weight / torch.sqrt(b.running_var + b.eps)
            out.append((name, c, (c.weight * s[:, None, None, None]).detach(), (b.bias - b.running_mean * s).detach()))
    out.append(("head", net.head, net.head.weight.detach(), net.head.bias.detach()))
    return out


ck = torch.load(WORK / "cellnet.pt", weights_only=True)
net = CellNet().eval()
net.load_state_dict(ck["net"])
blob, layers, at = [], [], 0
state = {}
for name, conv, w, b in plain_layers(net):
    scale = (w.abs().amax(dim=(1, 2, 3)).clamp(min=1e-8) / 127).float()
    q = torch.round(w / scale[:, None, None, None]).clamp(-127, 127).to(torch.int8)
    layers.append({"name": name, "in": conv.in_channels, "out": conv.out_channels, "size": conv.kernel_size[0],
                   "stride": conv.stride[0], "at": at})
    raw = q.numpy().tobytes()
    raw += b"\0" * (-len(raw) % 4)
    raw += scale.numpy().astype("<f4").tobytes() + b.float().numpy().astype("<f4").tobytes()
    blob.append(raw)
    at += len(raw)
    state[name] = (q.float() * scale[:, None, None, None], b)

# The same rounded weights back in torch: batch norm becomes the identity plus a bias.
web = CellNet().eval()
mods = dict(web.named_modules())
with torch.no_grad():
    for name, (w, b) in state.items():
        if name == "head":
            web.head.weight.copy_(w)
            web.head.bias.copy_(b)
            continue
        m = mods[name]
        m[0].weight.copy_(w)
        m[1].weight.fill_((1 + m[1].eps) ** 0.5)
        m[1].bias.copy_(b)
        m[1].running_mean.zero_()
        m[1].running_var.fill_(1)
torch.save({"net": web.state_dict(), "threshold": ck["threshold"], "step": ck["step"]}, WORK / "cellnet_web.pt")

folder = ROOT / "web" / "model"
folder.mkdir(exist_ok=True)
(folder / "cellnet.bin").write_bytes(b"".join(blob))
meta = {"layers": layers, "mean": MEAN, "std": STD, "stride": STRIDE, "um_per_px": 0.5, "threshold": ck["threshold"],
        "nms_um": 5.0, "classes": ["PD-L1 negative tumour cell", "PD-L1 positive tumour cell", "Non-tumour cell"], "step": ck["step"]}
(folder / "cellnet.json").write_text(json.dumps(meta, indent=1) + "\n")

# A drawn picture: blobs in blue and brown on a pale ground.
rng = np.random.default_rng(3)
size = 96
yy, xx = np.mgrid[0:size, 0:size]
img = np.full((size, size, 3), 236.0)
for _ in range(14):
    cx, cy, rad = rng.uniform(6, 90), rng.uniform(6, 90), rng.uniform(5, 9)
    d = np.hypot(xx - cx, yy - cy)
    if rng.random() < 0.5:
        img[np.abs(d - rad - 3) < 2] = (140, 90, 55)
    img[d < rad] = (105, 115, 165)
img = np.clip(img + rng.normal(0, 4, img.shape), 0, 255).astype(np.uint8)
prob = predict(web, img)
xy, c, s = peaks(prob, 0.05)
(ROOT / "tests/web/detector_fixture.json").write_text(json.dumps({
    "width": size, "height": size, "rgb": img.ravel().tolist(), "prob": [round(float(v), 6) for v in prob.ravel()],
    "threshold": 0.05, "cells": [[float(a), float(b), int(k)] for (a, b), k in zip(xy, c)]}, separators=(",", ":")))
a = torch.rand(1, 3, 256, 256)
with torch.no_grad():
    print("largest change from 8-bit rounding:", float((torch.sigmoid(net(a)) - torch.sigmoid(web(a))).abs().max()))
print(at, "bytes,", len(layers), "layers, step", ck["step"], "threshold", ck["threshold"], "fixture cells", len(xy))
