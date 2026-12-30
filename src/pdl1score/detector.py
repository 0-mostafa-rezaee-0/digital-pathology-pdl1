"""A small cell detector for PD-L1 brown-stain images (0.5 um per pixel).

A plain U-shaped network with about 0.7 million weights. It gives one heat map per class (PD-L1
negative tumour cell, PD-L1 positive tumour cell, non-tumour cell) on a grid of 2 um; peaks are
cells. It uses only 3x3 and 1x1 convolutions, ReLU, nearest-neighbour upsampling and joins, so that
web/detector.mjs can run the same weights in a browser without a library.

Needs torch, which the scoring part of the package does not.
"""

from __future__ import annotations

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

STRIDE = 4
MEAN = (0.80, 0.78, 0.80)
STD = 0.18


class Block(nn.Sequential):
    def __init__(self, a: int, b: int, stride: int = 1, size: int = 3):
        super().__init__(nn.Conv2d(a, b, size, stride, size // 2, bias=False), nn.BatchNorm2d(b), nn.ReLU())


class CellNet(nn.Module):
    """Input: N x 3 x H x W, RGB 0 to 1, H and W divisible by 32. Output: N x 3 x H/4 x W/4 logits."""

    widths = (16, 32, 64, 96, 128)

    def __init__(self) -> None:
        super().__init__()
        w = self.widths
        self.down = nn.ModuleList(
            [nn.Sequential(Block(3, w[0], 2), Block(w[0], w[0]))]
            + [nn.Sequential(Block(a, b, 2), Block(b, b), Block(b, b)) for a, b in zip(w, w[1:])])
        self.up = nn.ModuleList([nn.Sequential(Block(w[i] + w[i - 1], w[i - 1], size=1), Block(w[i - 1], w[i - 1]))
                                 for i in (4, 3)] + [nn.Sequential(Block(w[2] + w[1], 48, size=1), Block(48, 48))])
        self.head = nn.Conv2d(48, 3, 1)
        nn.init.constant_(self.head.bias, -4.0)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = (x - x.new_tensor(MEAN).view(1, 3, 1, 1)) / STD
        skips = []
        for d in self.down:
            x = d(x)
            skips.append(x)
        for u, s in zip(self.up, (skips[3], skips[2], skips[1])):
            x = u(torch.cat([F.interpolate(x, scale_factor=2, mode="nearest"), s], 1))
        return self.head(x)


def peaks(prob: np.ndarray, threshold, nms_um: float = 5.0, um_per_px: float = 0.5):
    """Cells from class heat maps (3 x h x w): (xy in um, class, score), strongest first.

    One cell per spot: peaks of all classes compete within ``nms_um``. ``threshold`` is one number
    or one per class.
    """
    from scipy.ndimage import maximum_filter
    from scipy.spatial import cKDTree

    thr = np.broadcast_to(np.asarray(threshold, float), (3,))
    best, cls = prob.max(0), prob.argmax(0)
    ys, xs = np.nonzero((best == maximum_filter(best, 3)) & (best >= thr[cls]))
    score, c = best[ys, xs], cls[ys, xs]
    xy = (np.stack([xs, ys], 1) + 0.5) * STRIDE * um_per_px
    order = np.argsort(-score, kind="stable")
    xy, c, score = xy[order], c[order], score[order]
    if len(xy) == 0:
        return xy, c, score
    keep = np.ones(len(xy), bool)
    for i, near in enumerate(cKDTree(xy).query_ball_point(xy, nms_um)):
        if keep[i]:
            keep[[j for j in near if j > i]] = False
    return xy[keep], c[keep], score[keep]


@torch.no_grad()
def predict(net: CellNet, rgb: np.ndarray, tile: int = 1024, margin: int = 64) -> np.ndarray:
    """Heat maps (3 x h/4 x w/4) for an H x W x 3 uint8 image, tile by tile with overlap."""
    net.eval()
    h, w = rgb.shape[:2]
    H, W = -(-h // 32) * 32, -(-w // 32) * 32
    img = np.pad(rgb, ((0, H - h), (0, W - w), (0, 0)), constant_values=255)
    out = np.zeros((3, H // STRIDE, W // STRIDE), np.float32)
    step = tile - 2 * margin
    for y in range(0, H, step):
        for x in range(0, W, step):
            y0, x0 = max(0, y - margin), max(0, x - margin)
            y1, x1 = min(H, y + step + margin), min(W, x + step + margin)
            t = torch.from_numpy(img[y0:y1, x0:x1].copy()).permute(2, 0, 1)[None].float() / 255
            p = torch.sigmoid(net(t))[0].numpy()
            ye, xe = min(H, y + step), min(W, x + step)
            out[:, y // STRIDE:ye // STRIDE, x // STRIDE:xe // STRIDE] = \
                p[:, (y - y0) // STRIDE:(ye - y0) // STRIDE, (x - x0) // STRIDE:(xe - x0) // STRIDE]
    return out[:, : -(-h // STRIDE), : -(-w // STRIDE)]
