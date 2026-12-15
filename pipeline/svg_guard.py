"""Static SVG subset. Reject unsupported artwork instead of silently losing it."""
import re
from defusedxml import ElementTree as safe

TAGS = set("svg g defs symbol title desc path rect circle ellipse polygon polyline line linearGradient radialGradient stop clipPath mask pattern marker text tspan".split())
ATTRS = set("""id x y dx dy x1 y1 x2 y2 r rx ry cx cy fx fy fr width height viewBox
preserveAspectRatio transform d points fill fill-rule fill-opacity stroke stroke-width
stroke-dasharray stroke-dashoffset stroke-linejoin stroke-linecap stroke-miterlimit
stroke-opacity opacity clip-path clip-rule mask maskUnits maskContentUnits color
gradientUnits gradientTransform spreadMethod offset stop-color stop-opacity
patternUnits patternTransform patternContentUnits vector-effect font-family font-weight
font-size font-style text-anchor letter-spacing dominant-baseline shape-rendering""".split())


def parse(path):
    tree = safe.parse(path, forbid_dtd=True)
    if sum(1 for _ in tree.iter()) > 50000:
        raise ValueError("SVG demasiado complejo")
    ids = set()
    for element in tree.iter():
        ident = element.get("id")
        if ident and ident in ids:
            raise ValueError("ID duplicado en SVG")
        if ident:
            ids.add(ident)
    root = tree.getroot()
    ns = "{http://www.w3.org/2000/svg}"
    if root.tag != ns + "svg":
        raise ValueError("SVG inválido")
    allowed = {ns + name for name in TAGS}
    for node in root.iter():
        for child in list(node):
            if child.tag not in allowed:
                if child.tag in {ns + "image", ns + "use", ns + "style"}:
                    raise ValueError("Convierte imágenes, estilos y referencias en curvas SVG.")
                node.remove(child)
        attrs = dict(node.attrib)
        node.attrib.clear()
        for declaration in attrs.pop("style", "").split(";"):
            key, _, value = declaration.partition(":")
            if key.strip() in ATTRS:
                attrs[key.strip()] = value.strip()
        for key, value in attrs.items():
            if key not in ATTRS or any(c in value for c in ("\\", "/*", "@")):
                continue
            if "(" in value and key not in {"transform", "patternTransform", "gradientTransform"}:
                if not re.fullmatch(r"url\(#[\w.-]+\)|rgba?\([\d.,% ]+\)", value, re.I):
                    continue
            if key.endswith("Transform") or key == "transform":
                if not re.fullmatch(r"[\s,]*(?:(?:matrix|translate|scale|rotate|skewX|skewY)\s*\([\d.,eE+\s-]+\)[\s,]*)+", value):
                    continue
            node.set(key, value)
    return tree


def optimize(path):
    """Keep a smaller version only when both proof renders match."""
    import io
    import os
    import cairosvg
    from PIL import Image
    if os.getenv("SVG_LAB_OPTIMIZE", "1") != "1":
        return False
    tmp = path.with_suffix(".compact.svg")
    try:
        from scour.scour import scourString
        source = path.read_bytes()
        if len(source) > 1500000:
            return False
        tmp.write_text(scourString(source.decode("utf8")), encoding="utf8")
        tree = parse(tmp)
        tree.write(tmp, encoding="utf8")
        compact = tmp.read_bytes()
        if len(compact) >= len(source):
            return False
        before = parse(path).getroot()
        after = tree.getroot()
        if any(before.get(k) != after.get(k) for k in ("viewBox", "width", "height")):
            return False
        if {n.get("id") for n in before.iter()} != {n.get("id") for n in after.iter()}:
            return False
        def proof(data, size):
            png = cairosvg.svg2png(bytestring=data, output_width=size, output_height=size)
            return Image.open(io.BytesIO(png)).convert("RGBA").tobytes()
        if all(proof(source, n) == proof(compact, n) for n in (320, 1280)):
            tmp.replace(path)
            return True
    except Exception:
        return False
    finally:
        tmp.unlink(missing_ok=True)
    return False
