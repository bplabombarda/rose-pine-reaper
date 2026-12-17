<p align="center">
    <img src="https://github.com/rose-pine/rose-pine-theme/raw/main/assets/icon.png" width="80" />
    <h2 align="center">Rosé Pine for REAPER</h2>
</p>

<p align="center">All natural pine, faux fur and a bit of soho vibes for the classy minimalist</p>

## Usage

1. Download a theme from the [latest release](https://github.com/bplabombarda/rose-pine-reaper/releases/latest):
   - `Default_7.0_rose-pine.ReaperThemeZip`: Rosé Pine
   - `Default_7.0_rose-pine-moon.ReaperThemeZip`: Rosé Pine Moon
   - `Default_7.0_rose-pine-dawn.ReaperThemeZip`: Rosé Pine Dawn
2. In REAPER 7, open `Options > Themes > Load theme...` and select the file, or drag it onto the REAPER window
3. Optionally, open `Options > Themes > Theme adjuster` to change layouts and colours, just as with the stock theme

The themes are recoloured versions of REAPER's Default 7 theme, so they keep its layouts and its theme adjuster. The `Default_7.0_` prefix in the file names is what makes the Default 7 theme adjuster show all of its pages.

## Gallery

### Rosé Pine

![Rosé Pine REAPER theme](screenshots/rose-pine.png)

### Rosé Pine Moon

![Rosé Pine Moon REAPER theme](screenshots/rose-pine-moon.png)

### Rosé Pine Dawn

![Rosé Pine Dawn REAPER theme](screenshots/rose-pine-dawn.png)

## Thanks to

- [Cockos](https://www.reaper.fm) for REAPER and its Default 7 theme

## Contributing

The themes are generated from the `Default_7.0.ReaperThemeZip` that ships with REAPER 7. The build script remaps its colour keys, recolours its images (including the hidpi sets), and remaps the colours in its `rtconfig.txt`, using the palette from [bloom](https://github.com/rose-pine/rose-pine-bloom).

```sh
pip install -r requirements.txt
python build.py                     # finds Default_7.0.ReaperThemeZip in your REAPER install
python build.py /path/to/Default_7.0.ReaperThemeZip
python -m unittest test_build
```

### Releasing

Push a tag starting with `v` to publish a release:

```sh
git tag v1.0.0
git push origin v1.0.0
```

The [release workflow](.github/workflows/release.yml) downloads a pinned REAPER build, checks the checksum of its `Default_7.0.ReaperThemeZip`, runs the tests, builds the three themes and attaches them to a new GitHub release. To build from a newer Default 7, bump `REAPER_VERSION` and `DEFAULT_THEME_SHA256` in that workflow.

## License

The build script is MIT licensed (see [LICENSE](LICENSE)). The generated themes are derived from REAPER's Default 7 theme, Copyright (C) 2015 and onward Cockos Inc, and are distributed under the [LGPL v2 or later](https://www.gnu.org/licenses/lgpl.html), the Default 7 theme's own license.
