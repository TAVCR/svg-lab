"""Recover subpixel coverage for disconnected, solid artwork."""

import cv2
import numpy as np
from xml.etree import ElementTree as ET


def ring(weight, scale, color):
    """Fit two ellipses only when both contours agree to subpixel precision."""
    contours, _ = cv2.findContours(
        (weight >= 0.5).astype("uint8"), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE
    )
    if len(contours) != 2 or min(map(len, contours)) < 100:
        return None
    paths = []
    centers = []
    for index, c in enumerate(sorted(contours, key=cv2.contourArea, reverse=True)):
        (x, y), (w, h), angle = cv2.fitEllipse(c)
        if min(w, h) < 40 or abs(w - h) > max(w, h) * 0.015:
            return None
        radius = (w + h) / 4
        residual = np.abs(np.linalg.norm(c[:, 0] - [x, y], axis=1) - radius)
        if residual.max() > 1.25 or residual.mean() > 0.42:
            return None
        centers.append(np.array([x, y]))
        # Outer pixel centers lie inside the boundary, hole contours outside.
        r = (radius + (0.45 if index == 0 else -0.45)) * scale
        a, b = (x + 2.5) * scale, (y + 2.5) * scale
        paths.append(
            f"M{a - r:.3f} {b:.3f}a{r:.3f} {r:.3f} 0 1 0 {2 * r:.3f} 0a{r:.3f} {r:.3f} 0 1 0 {-2 * r:.3f} 0Z"
        )
    if np.linalg.norm(centers[0] - centers[1]) > 0.75:
        return None
    return ET.Element(
        "{http://www.w3.org/2000/svg}path",
        {
            "fill": "#%02x%02x%02x" % tuple(color.astype(int)),
            "fill-rule": "evenodd",
            "d": " ".join(paths),
        },
    )


def isolated_layers(rgb, mask, palette, original):
    if original is None:
        return
    src = np.asarray(original)
    if src.shape[:2] != mask.shape or src.shape[-1] != 4:
        return
    count, ids, stats, _ = cv2.connectedComponentsWithStats(mask.astype("uint8"))
    if not 2 <= count - 1 <= 16 or stats[1:, 4].min() < 40:
        return
    kernel = np.ones((3, 3), "uint8")
    outside = src[~mask]
    if not len(outside):
        return
    matte = np.median(outside, axis=0)
    if (
        matte[3] > 245
        and np.mean(np.linalg.norm(outside[:, :3] - matte[:3], axis=1) < 18) < 0.8
    ):
        return
    if 10 < matte[3] <= 245:
        return
    layers = []
    claimed = np.zeros_like(mask)
    for i in range(1, count):
        component = ids == i
        core = (
            cv2.erode(
                component.astype("uint8"),
                kernel,
                iterations=2,
                borderType=cv2.BORDER_CONSTANT,
                borderValue=0,
            )
            > 0
        )
        if core.sum() < 12:
            return
        pixels = rgb[core]
        color = np.median(pixels, axis=0).round()
        if np.percentile(np.linalg.norm(pixels - color, axis=1), 99) > 30:
            return
        # A second supported ink anywhere inside a component is intentional.
        for other in palette:
            if np.linalg.norm(color - other) > 35 and np.sum(
                np.linalg.norm(rgb[component] - other, axis=1) < 15
            ) > max(3, component.sum() * 0.002):
                return
        fringe = cv2.dilate(component.astype("uint8"), kernel) > 0
        if (claimed & fringe).any():
            return
        claimed |= fringe
        if matte[3] <= 10:
            weight = src[:, :, 3] / 255.0
        else:
            delta = color - matte[:3]
            if np.linalg.norm(delta) < 45:
                return
            weight = ((src[:, :, :3] - matte[:3]) @ delta) / (delta @ delta)
        weight = np.clip(weight, 0, 1) * fringe
        if np.mean(weight[core] > 0.9) < 0.97:
            return
        layers.append((color, weight))
    return layers
