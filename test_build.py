import io
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

from PIL import Image

import build

MAIN, MOON, DAWN = (build.PALETTES[v] for v in ("main", "moon", "dawn"))


def contrast(a, b):
    def rel(c):
        out = []
        for v in c:
            v /= 255
            out.append(v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4)
        return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]

    hi, lo = sorted((rel(a), rel(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


class PaletteTest(unittest.TestCase):
    def test_matches_bloom(self):
        self.assertEqual(MAIN["base"], (25, 23, 36))
        self.assertEqual(MAIN["text"], (224, 222, 244))
        self.assertEqual(MAIN["love"], (235, 111, 146))
        self.assertEqual(MOON["base"], (35, 33, 54))
        self.assertEqual(MOON["rose"], (234, 154, 151))
        self.assertEqual(DAWN["base"], (250, 244, 237))
        self.assertEqual(DAWN["text"], (70, 66, 97))
        self.assertEqual(DAWN["love"], (180, 99, 122))


class MappingTest(unittest.TestCase):
    def test_bright_accent_glyphs_darken_in_light_variants(self):
        bright_red = (255, 80, 100)  # Default 7's mute glyph, drawn bright for dark buttons
        self.assertGreater(build.lum(build.map_color(bright_red, MAIN)), build.lum(MAIN["love"]))
        self.assertLess(build.lum(build.map_color(bright_red, DAWN)), build.lum(DAWN["love"]))

    def test_neutrals_monotonic(self):
        greys = [(g, g, g) for g in range(0, 256, 5)]
        for pal, rising in ((MAIN, True), (MOON, True), (DAWN, False)):
            lums = [build.lum(build.map_color(g, pal)) for g in greys]
            pairs = list(zip(lums, lums[1:]))
            if rising:
                self.assertTrue(all(b >= a for a, b in pairs))
            else:
                self.assertTrue(all(b <= a for a, b in pairs))

    def test_absolute_mapping_never_reverses(self):
        for pal in (MAIN, MOON, DAWN):
            dark = build.map_color((38, 38, 38), pal, absolute=True)
            light = build.map_color((220, 220, 220), pal, absolute=True)
            self.assertLess(build.lum(dark), build.lum(light))

    def test_endpoints(self):
        self.assertEqual(build.map_color((51, 51, 51), MAIN), MAIN["base"])
        self.assertEqual(build.map_color((51, 51, 51), DAWN), DAWN["base"])
        self.assertLess(build.lum(build.map_color((0, 0, 0), MAIN)), build.lum(MAIN["base"]))
        self.assertGreater(build.lum(build.map_color((255, 255, 255), MAIN)), build.lum(MAIN["subtle"]))

    def test_hue_nearest_accent(self):
        def closest(rgb, pal):
            # by hue: lightness shifts on purpose (light variants darken bright glyphs)
            def gap(a):
                d = abs(build.hue(rgb) - build.hue(pal[a]))
                return min(d, 1 - d)
            return min(("love", "gold", "rose", "pine", "foam", "iris"), key=gap)

        self.assertEqual(closest(build.map_color((200, 20, 60), MAIN), MAIN), "love")  # record red
        self.assertEqual(closest(build.map_color((16, 192, 144), MAIN), MAIN), "foam")  # active teal
        self.assertEqual(closest(build.map_color((30, 110, 160), MAIN), MAIN), "pine")  # mid blue
        self.assertEqual(closest(build.map_color((200, 180, 40), DAWN), DAWN), "gold")  # solo yellow

    def test_markers_untouched(self):
        for pal in (MAIN, DAWN):
            self.assertEqual(build.map_color((255, 0, 255), pal), (255, 0, 255))
            self.assertEqual(build.map_color((255, 255, 0), pal), (255, 255, 0))


SAMPLE_THEME = """[color theme]
col_main_bg=-2135838293
col_main_bg2=3355443
col_main_text=2236958
col_main_text2=9211020
genlist_bg=14606044
genlist_fg=2829092
col_tcp_text=1907218
col_mi_label=2894892
col_mi_bg=9013633
playcursor_color=5425391
timesel_drawmode=135424
col_gridlines2dm=180224
midi_griddm1=138752
col_nodarkmodemiscwnd=1
[REAPER]
lb_font=F5FF
ui_img=Default_7.0_unpacked
"""


def theme_values(text):
    out = {}
    for line in text.splitlines():
        k, sep, v = line.partition("=")
        if sep:
            out[k] = v
    return out


class ThemeFileTest(unittest.TestCase):
    def setUp(self):
        self.out = {n: theme_values(build.remap_theme(SAMPLE_THEME, build.PALETTES[n], "Default_7.0_x"))
                    for n in ("main", "moon", "dawn")}

    def test_flags_kept_and_signed(self):
        v = int(self.out["main"]["col_main_bg"])
        self.assertLess(v, 0)
        self.assertEqual(v & ~0xFFFFFF, -2135838293 & ~0xFFFFFF)
        self.assertNotEqual(v & 0xFFFFFF, -2135838293 & 0xFFFFFF)

    def test_bgr_roundtrip(self):
        self.assertEqual(build.from_bgr(0x0000FF), (255, 0, 0))
        self.assertEqual(build.to_bgr((255, 0, 0)), 0x0000FF)

    def test_non_colour_keys_untouched(self):
        for out in self.out.values():
            self.assertEqual(out["timesel_drawmode"], "135424")
            self.assertEqual(out["col_gridlines2dm"], "180224")
            self.assertEqual(out["midi_griddm1"], "138752")
            self.assertEqual(out["col_nodarkmodemiscwnd"], "1")
            self.assertEqual(out["lb_font"], "F5FF")
            self.assertEqual(out["ui_img"], "Default_7.0_x")

    def test_override_exact(self):
        self.assertEqual(build.from_bgr(int(self.out["main"]["playcursor_color"])), MAIN["rose"])

    def test_text_contrast(self):
        # primary text 4.5:1 (WCAG AA); secondary text 3:1, as in stock Default 7 (~4:1)
        pairs = [("col_main_text", "col_main_bg", 4.5), ("genlist_fg", "genlist_bg", 4.5),
                 ("col_mi_label", "col_mi_bg", 4.5), ("col_main_text2", "col_main_bg2", 3.0)]
        for name, out in self.out.items():
            for fg, bg, minimum in pairs:
                ratio = contrast(build.from_bgr(int(out[fg]) & 0xFFFFFF), build.from_bgr(int(out[bg]) & 0xFFFFFF))
                self.assertGreaterEqual(ratio, minimum, f"{name} {fg}/{bg}: {ratio:.2f}")


SAMPLE_RTCONFIG = """tcp_vol_zeroline FF666666
define_parameter tcpBgColR \t'TCP background colour' 129 0 255
define_parameter tcpBgColG \t'TCP background colour G' 137 0 255
define_parameter tcpBgColB \t'TCP background colour B' 137 0 255
set tcp.custom.indentInfill.color [0 0 0 0 51 51 51]
set tcp.pan.label.color * textBrightnessMult{0} tcpMainSecColBrightness{0}<150 [220 220 220] [38 38 38]
set tcp.custom.tcpDiv.color  * Scale [0 0 0 0 0 0 0 tcpDivOpacity{0}]
set tcp.custom.sectionMain.color ?visSections [0 0 0 0 50 50 255 100] [0]
set tcp.custom.tcpSelBox.color + * / selectStrength{0} 100 [0 0 0 0 0 0 0 255] [0 0 0 0 255 255 255]
\t\t* selectColRatio [255 255 255]
tcp_heights 4 25 54 64
"""


class RtconfigTest(unittest.TestCase):
    def test_only_colour_lines_change(self):
        for name in ("main", "moon", "dawn"):
            pal = build.PALETTES[name]
            src, out = SAMPLE_RTCONFIG.splitlines(), build.remap_rtconfig(SAMPLE_RTCONFIG, pal).splitlines()
            changed = {i for i, (a, b) in enumerate(zip(src, out)) if a != b}
            self.assertEqual(changed, {0, 1, 2, 3, 4, 5, 8, 9}, name)
            self.assertTrue(out[0].startswith("tcp_vol_zeroline FF"))  # alpha kept

    def test_label_literals_not_reversed(self):
        out = build.remap_rtconfig(SAMPLE_RTCONFIG, DAWN).splitlines()[5]
        light, dark = [tuple(map(int, s.split())) for s in out.split("[")[1:] for s in [s.split("]")[0]]]
        self.assertGreater(build.lum(light), build.lum(dark))

    def test_selection_ratio_matches_overlay(self):
        for pal in (MAIN, MOON, DAWN):
            out = build.remap_rtconfig(SAMPLE_RTCONFIG, pal).splitlines()
            overlay = out[8].split("[")[-1].split("]")[0].split()[4:7]
            ratio = out[9].split("[")[1].split("]")[0].split()
            self.assertEqual(ratio, overlay)

    def test_text_multiplier_is_not_a_brightness_test(self):
        line = "set trans.sel.color * textBrightnessMult{0} [160 160 160]\n"
        rgb = tuple(map(int, build.remap_rtconfig(line, DAWN).split("[")[1].split("]")[0].split()))
        self.assertLess(build.lum(rgb), 128)  # follows Dawn's reversal: dark text on the light transport

    def test_track_text_darkened_only_for_light_variants(self):
        line = ("set cColorTextOnDark cColorBrightness{0}<85 + [100 100 100] * 2 "
                "[trackcolor_r trackcolor_g trackcolor_b] [trackcolor_r trackcolor_g trackcolor_b]\n")
        self.assertEqual(build.remap_rtconfig(line, MAIN), line)
        out = build.remap_rtconfig(line, DAWN)
        self.assertIn("cColorBrightness{0}>130 * 0.5", out)
        self.assertTrue(out.endswith("\n"))

    def test_background_triplet(self):
        out = build.remap_rtconfig(SAMPLE_RTCONFIG, MAIN).splitlines()
        rgb = tuple(int(line.split("'")[2].split()[0]) for line in out[1:4])
        self.assertEqual(rgb, build.map_color((129, 137, 137), MAIN))


class ImageTest(unittest.TestCase):
    def test_recolour_keeps_size_mode_alpha_markers(self):
        im = Image.new("RGBA", (4, 2), (51, 51, 51, 128))
        im.putpixel((0, 0), (255, 0, 255, 255))
        im.putpixel((3, 1), (255, 255, 0, 255))
        out = build.recolour(im, MAIN, {})
        self.assertEqual((out.size, out.mode), (im.size, im.mode))
        self.assertEqual(out.getpixel((0, 0)), (255, 0, 255, 255))
        self.assertEqual(out.getpixel((3, 1)), (255, 255, 0, 255))
        self.assertEqual(out.getpixel((1, 0)), MAIN["base"] + (128,))
        rgb = build.recolour(Image.new("RGB", (1, 1), (51, 51, 51)), MAIN, {})
        self.assertEqual((rgb.mode, rgb.getpixel((0, 0))), ("RGB", MAIN["base"]))

    def test_glyph_on_accent_uses_on_colour(self):
        # a teal play button with a white glyph: foam takes dark glyphs in Main, light in Dawn
        im = Image.new("RGBA", (4, 4), (16, 192, 144, 255))
        im.putpixel((1, 1), (255, 255, 255, 255))
        for variant, role in (("main", "surface"), ("dawn", "surface")):
            pal = build.PALETTES[variant]
            out = build.recolour(im, pal, {}, build.ON_ACCENT[variant])
            self.assertEqual(out.getpixel((1, 1))[:3], pal[role])
        plain = build.recolour(Image.new("RGBA", (2, 1), (255, 255, 255, 255)), MAIN, {}, build.ON_ACCENT["main"])
        self.assertNotEqual(plain.getpixel((0, 0))[:3], MAIN["surface"])  # no accent: normal mapping


# CI points this at a pinned download; set but missing fails the build tests instead of skipping them.
STOCK = os.environ.get("REAPER_DEFAULT_THEME") or build.find_default_theme()


@unittest.skipUnless(STOCK, "REAPER Default_7.0.ReaperThemeZip not found")
class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.zips = build.build(STOCK, tmp.name)

    def test_zip_layout(self):
        with zipfile.ZipFile(STOCK) as z:
            stock_pngs = {n.split("/", 1)[1] for n in z.namelist() if n.endswith(".png")}
            stock_maps = {n: z.read(n) for n in z.namelist() if "colormap" in n}
        self.assertEqual(len(self.zips), 3)
        for path in self.zips:
            name = Path(path).name.removesuffix(".ReaperThemeZip")
            self.assertTrue(name.startswith("Default_7.0_"))
            with zipfile.ZipFile(path) as z:
                names = z.namelist()
                theme = z.read(f"{name}.ReaperTheme").decode()
                self.assertIn(f"ui_img={name}", theme)
                self.assertIn(f"{name}/rtconfig.txt", names)
                self.assertEqual({n.split("/", 1)[1] for n in names if n.endswith(".png")}, stock_pngs)
                self.assertTrue(any(n.startswith(f"{name}/150/") for n in names))
                self.assertTrue(any(n.startswith(f"{name}/200/") for n in names))
                for stock_name, data in stock_maps.items():
                    self.assertEqual(z.read(f"{name}/" + stock_name.split("/", 1)[1]), data)
                im = Image.open(io.BytesIO(z.read(f"{name}/track_mute_off.png")))
                self.assertIn(im.mode, ("RGB", "RGBA"))


class FindTest(unittest.TestCase):
    def test_missing_input_error(self):
        with self.assertRaises(SystemExit) as cm:
            build.main(["build.py", "/nonexistent/Default_7.0.ReaperThemeZip"])
        self.assertIn("Default_7.0.ReaperThemeZip", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
