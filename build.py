#!/usr/bin/env python3
"""Build the Rosé Pine REAPER 7 themes from REAPER's stock Default 7 theme.

Usage: python build.py [path/to/Default_7.0.ReaperThemeZip]
"""
import colorsys
import io
import os
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

from PIL import Image

# RGB values from rose-pine/rose-pine-bloom color/palette.go
PALETTES = {
    "main": {
        "base": (25, 23, 36), "surface": (31, 29, 46), "overlay": (38, 35, 58),
        "muted": (110, 106, 134), "subtle": (144, 140, 170), "text": (224, 222, 244),
        "love": (235, 111, 146), "gold": (246, 193, 119), "rose": (235, 188, 186),
        "pine": (49, 116, 143), "foam": (156, 207, 216), "iris": (196, 167, 231),
        "highlightLow": (33, 32, 46), "highlightMed": (64, 61, 82), "highlightHigh": (82, 79, 103),
    },
    "moon": {
        "base": (35, 33, 54), "surface": (42, 39, 63), "overlay": (57, 53, 82),
        "muted": (110, 106, 134), "subtle": (144, 140, 170), "text": (224, 222, 244),
        "love": (235, 111, 146), "gold": (246, 193, 119), "rose": (234, 154, 151),
        "pine": (62, 143, 176), "foam": (156, 207, 216), "iris": (196, 167, 231),
        "highlightLow": (42, 40, 62), "highlightMed": (68, 65, 90), "highlightHigh": (86, 82, 110),
    },
    "dawn": {
        "base": (250, 244, 237), "surface": (255, 250, 243), "overlay": (242, 233, 225),
        "muted": (152, 147, 165), "subtle": (121, 117, 147), "text": (70, 66, 97),
        "love": (180, 99, 122), "gold": (234, 157, 52), "rose": (215, 130, 126),
        "pine": (40, 105, 131), "foam": (86, 148, 159), "iris": (144, 122, 169),
        "highlightLow": (244, 237, 232), "highlightMed": (223, 218, 217), "highlightHigh": (206, 202, 205),
    },
}
VARIANTS = {"rose-pine": "main", "rose-pine-moon": "moon", "rose-pine-dawn": "dawn"}
# The Default 7 theme adjuster only shows its full pages for theme names with this prefix.
NAME_PREFIX = "Default_7.0_"

ACCENTS = ("love", "gold", "rose", "pine", "foam", "iris")
MARKERS = {(255, 0, 255), (255, 255, 0)}  # WALTER stretch/extent markers
SKIP_IMAGES = {"midi_note_colormap.png", "midi_score_colormap.png"}  # functional colour scales

# Default 7 grey levels (0 black, 51 window bg, 69 arrange bg, ...) and the ramp slot each lands on.
SOURCE_STOPS = (0, 51, 69, 85, 105, 125, 150, 180, 225, 255)
CHROMA_MIN, CHROMA_FULL = 0.10, 0.30
# bloom's "On" colour: what text/glyphs use on top of each accent
ON_ACCENT = {
    "main": {"love": "text", "pine": "text", "gold": "surface", "rose": "surface", "foam": "surface", "iris": "surface"},
    "dawn": dict.fromkeys(ACCENTS, "surface"),
}
ON_ACCENT["moon"] = ON_ACCENT["main"]

# Theme keys whose meaning matters more than their stock grey level.
OVERRIDES = {
    "col_main_bg": "surface", "col_main_bg2": "base", "col_main_text": "text", "col_main_text2": "subtle",
    "col_main_editbk": "overlay", "col_main_textshadow": "base", "col_main_3dhl": "overlay", "col_main_3dsh": "base",
    "genlist_bg": "surface", "genlist_fg": "text", "genlist_grid": "highlightMed", "genlist_selbg": "highlightMed",
    "genlist_selfg": "text", "genlist_seliabg": "highlightLow", "genlist_seliafg": "subtle",
    "genlist_hilite": "iris", "genlist_hilite_sel": "iris",
    "col_tcp_text": "text", "col_tcp_textsel": "text", "col_seltrack": "highlightHigh", "col_seltrack2": "highlightHigh",
    "col_mi_label": "text", "col_mi_label_sel": "text", "col_mi_label_float": "text", "col_mi_label_float_sel": "text",
    "col_mi_bg": "overlay", "col_mi_bg2": "overlay", "col_tr1_itembgsel": "highlightHigh", "col_tr2_itembgsel": "highlightHigh",
    "col_cursor": "text", "col_cursor2": "text", "playcursor_color": "rose",
    "marker": "gold", "marker_edge": "gold", "marker_lane_text": "gold", "take_marker": "gold",
    "region": "iris", "region_edge": "iris", "region_lane_text": "iris",
}


def lum(rgb):
    r, g, b = rgb
    return 0.299 * r + 0.587 * g + 0.114 * b


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def ramp(pal):
    """Palette colours for SOURCE_STOPS: dark-to-light for Main/Moon, light-to-dark for Dawn."""
    if lum(pal["base"]) > 128:
        return [pal["surface"], pal["base"], pal["overlay"], pal["highlightMed"], pal["highlightHigh"],
                pal["muted"], pal["subtle"], pal["text"], mix(pal["text"], (0, 0, 0), 0.3), mix(pal["text"], (0, 0, 0), 0.55)]
    return [mix(pal["base"], (0, 0, 0), 0.4), pal["base"], pal["surface"], pal["overlay"], pal["highlightMed"],
            pal["highlightHigh"], pal["muted"], pal["subtle"], pal["text"], mix(pal["text"], (255, 255, 255), 0.5)]


def map_neutral(level, colours):
    for i in range(1, len(SOURCE_STOPS)):
        lo, hi = SOURCE_STOPS[i - 1], SOURCE_STOPS[i]
        if level <= hi:
            return mix(colours[i - 1], colours[i], (level - lo) / (hi - lo))
    return colours[-1]


def hls(rgb):
    return colorsys.rgb_to_hls(*(c / 255 for c in rgb))


def hue(rgb):
    return hls(rgb)[0]


def chroma(rgb):
    return (max(rgb) - min(rgb)) / 255


def nearest_accent(rgb, pal):
    h = hue(rgb)
    return min(ACCENTS, key=lambda a: min(abs(h - hue(pal[a])), 1 - abs(h - hue(pal[a]))))


def map_color(rgb, pal, absolute=False):
    """Map a stock colour into the palette.

    absolute=True keeps dark as dark even in Dawn, for WALTER labels that already
    pick light or dark text from the background brightness.
    """
    if rgb in MARKERS:
        return rgb
    colours = ramp(pal)
    if absolute:
        colours = sorted(colours, key=lum)
    neutral = map_neutral(lum(rgb), colours)
    c = chroma(rgb)
    if c < CHROMA_MIN:
        return neutral
    accent = pal[nearest_accent(rgb, pal)]
    weight = min(1.0, (c - CHROMA_MIN) / (CHROMA_FULL - CHROMA_MIN))
    if weight < 1.0:
        return mix(neutral, accent, weight)
    # keep part of the source's light/dark shading so gradients and hover states stay distinct;
    # light variants flip it like their neutrals, so glyphs drawn bright for dark buttons turn dark
    h, l, s = hls(accent)
    shade = 0.6 * (hls(rgb)[1] - 0.42)
    if lum(pal["base"]) > 128 and not absolute:
        # judge by perceived brightness too: pure yellow has HLS lightness 0.5 yet reads as very bright
        # (and push harder, so glyphs drawn bright for dark buttons reach text contrast on light ones)
        shade = -1.0 * (max(hls(rgb)[1], lum(rgb) / 255) - 0.42)
    l = min(1.0, max(0.0, l + shade))
    return tuple(round(c * 255) for c in colorsys.hls_to_rgb(h, l, s))


def from_bgr(v):
    return (v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF)


def to_bgr(rgb):
    r, g, b = rgb
    return r | (g << 8) | (b << 16)


def remap_theme(text, pal, name):
    """Remap a .ReaperTheme: colour keys get palette colours, flag bits and non-colour keys stay."""
    out, section = [], None
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        end = line[len(body):]
        key, sep, value = body.partition("=")
        if body.startswith("["):
            section = body.strip("[]")
        # "mode" and "dm" keys hold draw modes (blend/opacity), not colours.
        elif (section == "color theme" and sep and "mode" not in key
              and not re.search(r"dm\d*$", key) and re.fullmatch(r"-?\d+", value)):
            v = int(value)
            role = OVERRIDES.get(key)
            rgb = pal[role] if role else map_color(from_bgr(v), pal)
            # python ints are two's complement, so the signed high byte (flags) survives
            body = f"{key}={(v & ~0xFFFFFF) | to_bgr(rgb)}"
        elif section == "REAPER" and key == "ui_img":
            body = f"ui_img={name}"
        out.append(body + end)
    return "".join(out)


ZEROLINE = re.compile(r"^(\s*\w+_zeroline\s+)([0-9A-Fa-f]{2})([0-9A-Fa-f]{2})([0-9A-Fa-f]{2})([0-9A-Fa-f]{2})")
BG_PARAM = re.compile(r"^(define_parameter\s+(\w+(?:BgCol|StatusCol))([RGB])\s+'[^']*'\s+)(\d+)")
COLOR_SET = re.compile(r"^\s*set\s+\S+\.color")
LITERAL = re.compile(r"\[([\d\s]+)\]")
# The TCP/MCP label brightness tests blend in the selection overlay colour; keep it in step with *SelBox.color.
SELECT_RATIO = re.compile(r"^\s*\*\s*selectColRatio\s*\[")
# A label picked by comparing a background brightness keeps its light/dark sense (not mere textBrightnessMult).
BRIGHTNESS_TEST = re.compile(r"Brightness\{0\}\s*[<>]")
# Default 7 lightens dark track colours for labels on its dark name fields; light variants darken bright ones.
TRACK_TEXT = re.compile(r"^set cColorTextOnDark\b")
TRACK_TEXT_ON_LIGHT = ("set cColorTextOnDark\t\t\t\t\t\t\tcColorBrightness{0}>130 * 0.5 "
                       "[trackcolor_r trackcolor_g trackcolor_b] [trackcolor_r trackcolor_g trackcolor_b]")


def remap_literal(match, pal, absolute):
    nums = [int(n) for n in match.group(1).split()]
    for start in (0, 4):
        rgb = tuple(nums[start:start + 3])
        if len(rgb) == 3 and any(rgb):
            nums[start:start + 3] = map_color(rgb, pal, absolute)
    return "[" + " ".join(map(str, nums)) + "]"


def remap_rtconfig(text, pal):
    """Remap rtconfig.txt colour values only: zero lines, panel background defaults, .color literals."""
    lines = text.splitlines(keepends=True)
    triplets = {}
    for line in lines:
        m = BG_PARAM.match(line)
        if m:
            triplets.setdefault(m.group(2), {})[m.group(3)] = int(m.group(4))
    mapped = {k: dict(zip("RGB", map_color((v["R"], v["G"], v["B"]), pal))) for k, v in triplets.items()}

    out = []
    for line in lines:
        if m := ZEROLINE.match(line):
            a, b, g, r = m.group(2, 3, 4, 5)
            nr, ng, nb = map_color((int(r, 16), int(g, 16), int(b, 16)), pal)
            line = f"{m.group(1)}{a}{nb:02X}{ng:02X}{nr:02X}" + line[m.end():]
        elif m := BG_PARAM.match(line):
            line = m.group(1) + str(mapped[m.group(2)][m.group(3)]) + line[m.end():]
        elif COLOR_SET.match(line) and "visSections" not in line:
            absolute = bool(BRIGHTNESS_TEST.search(line))
            line = LITERAL.sub(lambda lm: remap_literal(lm, pal, absolute), line)
        elif TRACK_TEXT.match(line) and lum(pal["base"]) > 128:
            line = TRACK_TEXT_ON_LIGHT + line[len(line.rstrip("\r\n")):]
        elif SELECT_RATIO.match(line):
            line = LITERAL.sub(lambda lm: remap_literal(lm, pal, False), line)
        out.append(line)
    return "".join(out)


def glyph_colour(data, pal, on_accent):
    """Colour for light glyphs in an image dominated by one accent (e.g. a play button), else None."""
    visible = [px[:3] for px in data if len(px) == 3 or px[3]]
    accented = [rgb for rgb in visible if chroma(rgb) >= CHROMA_FULL and rgb not in MARKERS]
    if not visible or len(accented) < 0.15 * len(visible):
        return None
    top = Counter(nearest_accent(rgb, pal) for rgb in accented).most_common(1)[0][0]
    return pal[on_accent[top]]


def recolour(im, pal, cache, on_accent=None):
    """Recolour an RGB/RGBA image pixel by pixel; alpha and marker pixels are kept."""
    out = im.copy()
    data = list(out.get_flattened_data() if hasattr(out, "get_flattened_data") else out.getdata())
    glyph = glyph_colour(data, pal, on_accent) if on_accent else None
    pixels = []
    for px in data:
        rgb = px[:3]
        if rgb not in cache:
            cache[rgb] = map_color(rgb, pal)
        new = cache[rgb]
        if glyph and chroma(rgb) < CHROMA_MIN and lum(rgb) > 150:
            new = mix(new, glyph, min(1.0, (lum(rgb) - 150) / 60))
        pixels.append(new + px[3:])
    out.putdata(pixels)
    return out


def search_paths():
    home = Path.home()
    paths = [
        home / ".config/REAPER/ColorThemes",
        Path("/usr/lib/REAPER/InstallData/ColorThemes"),
        Path("/opt/REAPER/InstallData/ColorThemes"),
        home / "opt/REAPER/InstallData/ColorThemes",
        home / "Library/Application Support/REAPER/ColorThemes",
        Path("/Applications/REAPER.app/Contents/InstallFiles/ColorThemes"),
    ]
    for env in ("APPDATA", "ProgramFiles"):
        if os.environ.get(env):
            paths += [Path(os.environ[env]) / "REAPER/ColorThemes", Path(os.environ[env]) / "REAPER (x64)/ColorThemes"]
    return [p / "Default_7.0.ReaperThemeZip" for p in paths]


def find_default_theme():
    return next((p for p in search_paths() if p.is_file()), None)


REPRODUCIBLE_ZIP_DATE = (1980, 1, 1, 0, 0, 0)


def write(z, name, data):
    info = zipfile.ZipInfo(name, date_time=REPRODUCIBLE_ZIP_DATE)
    info.compress_type = zipfile.ZIP_DEFLATED
    z.writestr(info, data)


def build(stock, out_dir="dist"):
    Path(out_dir).mkdir(exist_ok=True)
    with zipfile.ZipFile(stock) as src:
        theme_entry = next(n for n in src.namelist() if n.endswith(".ReaperTheme"))
        theme_text = src.read(theme_entry).decode("latin-1")
        folder = re.search(r"^ui_img=(.+?)\s*$", theme_text, re.M).group(1)
        outputs = []
        for slug, variant in VARIANTS.items():
            pal, name, cache = PALETTES[variant], NAME_PREFIX + slug, {}
            path = Path(out_dir) / f"{name}.ReaperThemeZip"
            with zipfile.ZipFile(path, "w") as z:
                for entry in sorted(src.namelist()):
                    if entry.endswith("/"):
                        continue
                    if entry == theme_entry:
                        write(z, f"{name}.ReaperTheme", remap_theme(theme_text, pal, name).encode("latin-1"))
                        continue
                    data = src.read(entry)
                    rel = entry.split("/", 1)[1] if entry.startswith(folder + "/") else entry
                    if rel == "rtconfig.txt":
                        data = remap_rtconfig(data.decode("latin-1"), pal).encode("latin-1")
                    elif rel.endswith(".png") and Path(rel).name not in SKIP_IMAGES:
                        buf = io.BytesIO()
                        recolour(Image.open(io.BytesIO(data)), pal, cache, ON_ACCENT[variant]).save(buf, "PNG")
                        data = buf.getvalue()
                    write(z, f"{name}/{rel}", data)
            outputs.append(path)
    return outputs


def main(argv):
    stock = Path(argv[1]) if len(argv) > 1 else find_default_theme()
    if not stock or not stock.is_file():
        searched = [str(stock)] if len(argv) > 1 else [str(p) for p in search_paths()]
        raise SystemExit("Default_7.0.ReaperThemeZip not found. Searched:\n  " + "\n  ".join(searched)
                         + "\nPass its path as the first argument: python build.py /path/to/Default_7.0.ReaperThemeZip")
    for path in build(stock):
        print(path)


if __name__ == "__main__":
    main(sys.argv)
