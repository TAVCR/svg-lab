"""Conservative local retracing of isolated flat details in sanitized SVGs."""

import io
import os
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import cairosvg
import cv2
import numpy as np
from PIL import Image, ImageOps, ImageColor
from . import svg_guard


def render(root, size):
    raw = cairosvg.svg2png(
        bytestring=ET.tostring(root), output_width=size[0], output_height=size[1]
    )
    return Image.open(io.BytesIO(raw)).convert("RGBA")


def trace(mask, home):
    with tempfile.TemporaryDirectory() as tmp:
        raster = Path(tmp) / "detail.pbm"
        Image.fromarray(np.where(mask, 0, 255).astype("uint8")).convert("1").save(
            raster
        )
        result = subprocess.run(
            [
                str(home / "potrace"),
                "-s",
                "-t",
                "0",
                "-O",
                "0.2",
                "-o",
                "-",
                str(raster),
            ],
            env={**os.environ, "LD_LIBRARY_PATH": str(home / "lib")},
            capture_output=True,
            check=True,
            timeout=5,
        )
        paths = ET.fromstring(result.stdout).findall(".//{*}path")
        if len(paths) == 1:
            return paths[0].get("d")


def refine(source, svg, home):
    """Return candidate bytes and source-space changes. Never overwrite the input."""
    if not (home / "potrace").is_file():
        return None, []
    root = svg_guard.parse(svg).getroot()
    nodes = list(root.iter())
    if len(nodes) > 90 or any(
        n.tag.split("}")[-1] not in ("svg", "g", "path")
        or set(n.attrib)
        - {"id", "fill", "fill-rule", "width", "height", "viewBox", "d"}
        for n in nodes
    ):
        return None, []
    with Image.open(source) as im:
        ref = ImageOps.exif_transpose(im).convert("RGBA")
    if min(ref.size) < 32 or max(ref.size) > 2400:
        return None, []
    corners = (
        np.asarray(ref)[:: ref.height - 1, :: ref.width - 1].reshape(-1, 4).astype(int)
    )
    if (corners[:, 3] < 10).all():
        matte = (128, 128, 128)
    elif (corners[:, 3] > 245).all() and np.ptp(corners, axis=0).max() < 12:
        matte = tuple(map(int, np.median(corners[:, :3], axis=0)))
    else:
        return None, []

    def composite(im):
        return np.asarray(Image.alpha_composite(Image.new("RGBA", im.size, matte), im))[
            :, :, :3
        ].astype(np.int16)

    rgb = composite(ref)
    x, y, w, h = map(float, root.attrib["viewBox"].split())
    size = round(w), round(h)
    if min(size) < 32 or max(size) > 1600 or (w, h) != size:
        return None, []
    base = render(root, size)

    def bounds(arr):
        return cv2.boundingRect(
            (abs(arr - np.array(matte)).max(2) > 35).astype("uint8")
        )

    sx, sy, sw, sh = bounds(rgb)
    bx, by, bw, bh = bounds(composite(base))
    if min(sw, sh, bw, bh) < 16 or abs(sw * bh / (sh * bw) - 1) > 0.025:
        return None, []
    target = np.full_like(composite(base), matte)
    target[by : by + bh, bx : bx + bw] = cv2.resize(
        rgb[sy : sy + sh, sx : sx + sw], (bw, bh), interpolation=cv2.INTER_AREA
    )
    changes = []
    parents = {n: p for p in nodes for n in p}
    for node in root.findall(".//{*}path")[:32]:
        color = node.get("fill", parents[node].get("fill", ""))
        if (
            not re.fullmatch("#(?:[0-9a-fA-F]{3}){1,2}", color)
            or len(re.findall("[mM]", node.get("d", ""))) != 1
        ):
            continue
        single = ET.Element(root.tag, root.attrib)
        single.append(node)
        alpha = np.asarray(render(single, size))[:, :, 3]
        left, t, r, b = cv2.boundingRect((alpha > 127).astype("uint8"))
        if (
            min(r, b) < 5
            or r * b > bw * bh * 0.045
            or min(left, t, size[0] - left - r, size[1] - t - b) < 5
        ):
            continue
        left, t, r, b = left - 5, t - 5, left + r + 5, t + b + 5
        roi = np.s_[t:b, left:r]
        old = alpha[roi] > 127
        if old.sum() > bw * bh * 0.008:
            continue
        ink = np.array(ImageColor.getrgb(color), float)
        patch = target[roi].astype(float)
        ring = (cv2.dilate(old.astype("uint8"), np.ones((7, 7), "uint8")) > 0) & ~old
        bg = np.median(patch[ring], axis=0)
        if np.linalg.norm(bg - ink) < 90:
            continue
        selected = np.linalg.norm(patch - ink, axis=2) < np.linalg.norm(
            patch - bg, axis=2
        )
        _, labels = cv2.connectedComponents(selected.astype("uint8"))
        counts = np.bincount(labels[old])
        if len(counts) < 2:
            continue
        mask = labels == (counts[1:].argmax() + 1)
        iou = np.sum(mask & old) / np.sum(mask | old)
        if not 0.55 < iou < 0.96 or mask[[0, -1]].any() or mask[:, [0, -1]].any():
            continue
        if (
            len(
                cv2.findContours(
                    mask.astype("uint8"), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE
                )[0]
            )
            != 1
        ):
            continue
        d = trace(mask, home)
        if not d:
            continue
        attrs = node.attrib.copy()
        node.set("d", d)
        node.set("transform", f"translate({x + left} {y + b}) scale(.1 -.1)")
        trial = render(root, size)
        delta = np.any(np.asarray(trial) != np.asarray(base), axis=2)
        delta[roi] = False
        before, after = [
            int(abs(composite(pic)[roi] - target[roi]).sum()) for pic in (base, trial)
        ]
        if delta.any() or after >= before * 0.88:
            node.attrib = attrs
            continue

        # Keep the number of visible components and holes consistent with the source.
        def topology(pixels):
            m = (
                np.linalg.norm(pixels - ink, axis=2)
                < np.linalg.norm(pixels - bg, axis=2)
            ).astype("uint8")
            contours, tree = cv2.findContours(
                m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE
            )
            if not contours:
                return (0, 0)
            return tuple(
                sum(
                    cv2.contourArea(c) >= 3 and (parent >= 0) == hole
                    for c, parent in zip(contours, tree[0, :, 3])
                )
                for hole in (False, True)
            )

        if topology(composite(trial)[roi]) != topology(patch):
            node.attrib = attrs
            continue
        base = trial
        changes.append(
            dict(
                box=[
                    round(sx + (i - bx) * sw / bw)
                    if k % 2 == 0
                    else round(sy + (i - by) * sh / bh)
                    for k, i in enumerate((left, t, r, b))
                ],
                reduction=round(100 * (1 - after / before)),
            )
        )
        if len(changes) == 6:
            break
    return (ET.tostring(root) if changes else None), changes
