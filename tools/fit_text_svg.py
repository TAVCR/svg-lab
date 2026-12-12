"""Fit one literal line to a region using installed outline fonts."""
import os
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
from PIL import Image, ImageFont
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen


def reference(image):
    rgba = image.convert("RGBA")
    rgb = np.asarray(rgba.convert("RGB"), dtype=float)
    alpha = np.asarray(rgba.getchannel("A"), dtype=float) / 255
    if np.mean(alpha < .1) > .1:
        coverage = alpha
    else:
        background = np.median(np.concatenate((rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1])), axis=0)
        coverage = np.max(abs(rgb - background), axis=2)
    peak = coverage.max()
    if peak < .05:
        raise ValueError("Recorte sin tinta visible")
    coverage /= peak
    color = np.median(rgb[coverage > .9], axis=0).round().astype(int)
    mask = Image.fromarray((coverage * 255).astype('uint8'))
    box = mask.point(lambda x: 255 if x > 70 else 0).getbbox()
    return mask.crop(box), box, '#%02x%02x%02x' % tuple(color)


def match(mask, text, spans):
    width = min(1200, max(64, round(60 * mask.width / mask.height)))
    target = np.asarray(mask.resize((width, 60)), dtype=np.float32) / 255
    best = None
    folder = Path(os.environ['WINDIR']) / 'Fonts'
    families = 'arial arialbd arialbi ariali aribl calibri calibrib verdana verdanab segoeui segoeuib seguisb seguibl tahoma tahomabd trebuc trebucbd times timesbd georgia georgiab bahnschrift corbel corbelb candara candarab'
    for name in families.split():
        path = folder / (name + '.ttf')
        if not path.exists():
            continue
        font = ImageFont.truetype(str(path), 96, layout_engine=ImageFont.Layout.BASIC)
        glyphs = {}
        for char in set(text):
            bitmap, offset = font.getmask2(char, mode='L', anchor='ls')
            glyphs[char] = (Image.frombytes('L', bitmap.size, bytes(bitmap)), offset, font.getlength(char))
        for tracking in ([0] if spans else (0, -2, 2, -4, 4, 7)):
            sample = Image.new('L', (int(sum(glyphs[c][2] + 7 for c in text)) + 100, 240))
            x = 40
            for char in text:
                bitmap, (dx, dy), advance = glyphs[char]
                sample.paste(255, (round(x)+dx, 160+dy, round(x)+dx+bitmap.width, 160+dy+bitmap.height), bitmap)
                x += advance + tracking
            if not sample.getbbox():
                continue
            sample = sample.crop(sample.getbbox())
            if spans:
                aligned = Image.new('L', (mask.width, 240))
                for char, (start, end) in zip(text.replace(' ', ''), spans):
                    bitmap, offset, _ = glyphs[char]
                    if not bitmap.getbbox():
                        break
                    glyph = bitmap.crop(bitmap.getbbox())
                    top = 160 + offset[1] + bitmap.getbbox()[1]
                    aligned.paste(glyph.resize((end-start, glyph.height)), (start, top))
                aligned = aligned.crop((0, aligned.getbbox()[1], mask.width, aligned.getbbox()[3])) if aligned.getbbox() else sample
                sample = aligned
            ratio = mask.width * sample.height / (mask.height * sample.width)
            predicted = np.asarray(sample.resize(target.shape[::-1]), dtype=np.float32) / 255
            score = np.minimum(target, predicted).sum() / np.maximum(target, predicted).sum()
            rank = score - .12 * abs(np.log(ratio)) - .002 * abs(tracking)
            if best is None or rank > best[0]:
                with TTFont(path) as face:
                    cmap = face.getBestCmap()
                    if all(ord(c) in cmap for c in text):
                        best = rank, path, tracking, score
    if best is None:
        raise ValueError('No hay una fuente compatible con todos los caracteres')
    return best[1:]


def fit(source, text, destination):
    if not text.strip() or len(text) > 400 or len(text.splitlines()) != 1:
        raise ValueError('Escribe una línea de texto exacto')
    with Image.open(source) as image:
        mask, (left, top, right, bottom), color = reference(image)
        width, height = image.size
    columns = np.asarray(mask).max(axis=0) > 100
    spans = np.flatnonzero(np.diff(np.r_[False, columns, False])).reshape(-1, 2).tolist()
    if len(spans) != len(text.replace(' ', '')):
        spans = []
    path, tracking, score = match(mask, text, spans)
    root = ET.Element('svg', xmlns='http://www.w3.org/2000/svg', width=str(width),
                      height=str(height), viewBox=f'0 0 {width} {height}')
    with TTFont(path) as face:
        glyphs = face.getGlyphSet()
        cmap = face.getBestCmap()
        bounds = BoundsPen(glyphs)
        runs = []
        x = 0
        for char in text:
            glyph = glyphs[cmap[ord(char)]]
            glyph.draw(TransformPen(bounds, (1, 0, 0, 1, x, 0)))
            runs.append((glyph, x))
            x += glyph.width + tracking * face['head'].unitsPerEm / 96
        xmin, ymin, xmax, ymax = bounds.bounds
        sx = (right-left)/(xmax-xmin)
        sy = (bottom-top)/(ymax-ymin)
        positions = iter(spans)
        for glyph, x in runs:
            origin = left + (x-xmin)*sx
            if spans:
                ink = BoundsPen(glyphs)
                glyph.draw(ink)
                if not ink.bounds:
                    continue
                start, end = next(positions)
                sx = (end-start)/(ink.bounds[2]-ink.bounds[0])
                origin = left + start - sx*ink.bounds[0]
            pen = SVGPathPen(glyphs, ntos=lambda v: str(round(v, 4)))
            glyph.draw(TransformPen(pen, (sx, 0, 0, -sy, origin, top+ymax*sy)))
            if pen.getCommands():
                ET.SubElement(root, 'path', fill=color, d=pen.getCommands())
    ET.ElementTree(root).write(destination, encoding='utf-8')
    print(f'{path.stem} · ajuste estimado {score:.1%}')


if __name__ == '__main__':
    fit(sys.argv[1], sys.stdin.buffer.read().decode('utf-8').strip(), sys.argv[2])
