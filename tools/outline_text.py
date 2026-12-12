"""Convert simple SVG text runs to outlines from an installed Windows font."""
import os
import re
import sys
import winreg
from pathlib import Path
from xml.etree import ElementTree as ET

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

NS = '{http://www.w3.org/2000/svg}'
ET.register_namespace('', NS[1:-1])


def find_font(families, weight, italic):
    generic = {'sans-serif': 'Arial', 'serif': 'Times New Roman', 'monospace': 'Courier New'}
    fonts = {}
    key_path = r'SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts'
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path) as key:
        for i in range(winreg.QueryInfoKey(key)[1]):
            name, filename, _ = winreg.EnumValue(key, i)
            fonts[name.split(' (')[0].casefold()] = filename
    suffix = (' Bold' if weight >= 600 else '') + (' Italic' if italic else '')
    for family in families.split(','):
        family = family.strip(" \"'")
        name = generic.get(family.casefold(), family) + suffix
        filename = fonts.get(name.casefold())
        if filename and filename.lower().endswith(('.ttf', '.otf')):
            return Path(os.environ['WINDIR']) / 'Fonts' / filename
    raise ValueError('No se encontró la familia y variante solicitadas entre las fuentes instaladas.')


def number(value):
    return float(re.sub(r'px$', '', value))


def outline(text):
    if len(text) or text.get('style') or text.get('rotate') or text.get('textLength'):
        raise ValueError('El texto generado requiere una composición tipográfica más compleja.')
    content = ' '.join((text.text or '').split())
    if not content:
        raise ValueError('La región no contiene texto.')
    weight = text.get('font-weight', '400')
    weight = {'normal': '400', 'bold': '700'}.get(weight, weight)
    font_path = find_font(text.get('font-family', 'sans-serif'), int(weight),
                          text.get('font-style') in {'italic', 'oblique'})
    x = number(text.get('x', '0')) + number(text.get('dx', '0'))
    y = number(text.get('y', '0')) + number(text.get('dy', '0'))
    spacing = number(text.get('letter-spacing', '0').replace('normal', '0'))
    attrs = {k: v for k, v in text.attrib.items() if k in {'fill','opacity','fill-opacity','transform','id'}}
    group = ET.Element(NS + 'g', attrs)
    with TTFont(font_path) as font:
        glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
        scale = number(text.get('font-size', '16')) / font['head'].unitsPerEm
        names = [cmap[ord(char)] for char in content]
        advance = sum(glyphs[name].width * scale for name in names) + spacing * (len(names) - 1)
        x -= advance * {'middle': .5, 'end': 1}.get(text.get('text-anchor'), 0)
        kern = {}
        if 'kern' in font:
            for table in font['kern'].kernTables:
                kern.update(table.kernTable)
        previous = None
        for name in names:
            x += kern.get((previous, name), 0) * scale
            pen = SVGPathPen(glyphs)
            glyphs[name].draw(pen)
            if pen.getCommands():
                ET.SubElement(group, NS+'path', d=pen.getCommands(),
                              transform=f'translate({x:g} {y:g}) scale({scale:g} {-scale:g})')
            x += glyphs[name].width * scale + spacing
            previous = name
    return group


if __name__ == '__main__':
    source, target = sys.argv[1:3]
    tree = ET.parse(source)
    for parent in list(tree.iter()):
        for index, element in enumerate(list(parent)):
            if element.tag == NS + 'text':
                group = outline(element)
                group.tail = element.tail
                parent.remove(element)
                parent.insert(index, group)
    tree.write(target, encoding='utf-8', xml_declaration=True)
