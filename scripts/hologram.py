#!/usr/bin/env python3
"""Makes the Hologram face's frames from the larger source set: picks 45 frames evenly, scales them to
256 by 256 and tints them amber. Usage: hologram.py SOURCE_DIR OUT_DIR"""
import sys, os
import numpy as np
from PIL import Image

src, out = sys.argv[1], sys.argv[2]
PICK = {"listening": ("listen", 10, True), "thinking": ("think", 10, True), "replying": ("reply", 6, True),
        "mouth": ("mouth", 8, False), "done": ("done", 6, False), "failed": ("failed", 5, False)}

def amber(im):
    a = np.asarray(im.convert("RGBA")).astype(np.float32) / 255
    v = a[..., :3].max(-1)                      # the source is blue: its brightest channel is its tone
    v = np.clip((v - 0.02) / 0.98, 0, 1)
    rgb = np.stack([v ** 0.75, 0.80 * v ** 1.35, 0.42 * v ** 2.6], -1)
    return Image.fromarray((np.dstack([np.clip(rgb, 0, 1), a[..., 3]]) * 255 + 0.5).astype(np.uint8), "RGBA")

os.makedirs(out, exist_ok=True)
for folder, (name, n, loop) in PICK.items():
    files = sorted(os.listdir(os.path.join(src, folder)))
    m = len(files)
    # A loop is sampled round its whole length; a run played once keeps its first and last frame.
    idx = [int(i * m / n) for i in range(n)] if loop else [round(i * (m - 1) / (n - 1)) for i in range(n)]
    for i, k in enumerate(idx):
        im = Image.open(os.path.join(src, folder, files[k])).convert("RGBA").resize((256, 256), Image.LANCZOS)
        amber(im).save(os.path.join(out, f"{name}_{i}.png"), optimize=True)
