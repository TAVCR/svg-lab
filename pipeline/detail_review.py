"""Locate small visual features and changes for local review."""
import cv2
import numpy as np


def locate(reference, candidate, limit=6):
    a = np.asarray(reference.convert('RGB'))
    b = np.asarray(candidate.convert('RGB').resize(reference.size))
    h, w = a.shape[:2]
    difference = np.max(np.abs(a.astype('int16') - b.astype('int16')), axis=2)
    mask = (difference > 35).astype('uint8')
    mask = cv2.dilate(mask, np.ones((3, 3), 'uint8'), iterations=2)
    count, _, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    regions = []
    for x, y, bw, bh, area in stats[1:count]:
        if area < 3 or bw * bh > w * h * .18:
            continue
        pad = max(5, int(max(bw, bh) * .5))
        box = [max(0, int(x)-pad), max(0, int(y)-pad), min(w, int(x+bw)+pad), min(h, int(y+bh)+pad)]
        regions.append({'box': box, 'pixels': int(area), 'kind': 'diferencia localizada'})
    regions.sort(key=lambda r: r['pixels'], reverse=True)
    return regions[:limit]
