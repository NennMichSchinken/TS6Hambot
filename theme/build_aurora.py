"""Builds the colour files and preview images of the Hambot Aurora theme.

For every colour variant it writes:
- <Name>.css: the accent colours plus the aurora band, a small SVG (a soft glow
  rising from the bottom left whose top edge sinks in a flat curve to the right
  while it fades out), embedded as a data URI so the theme loads nothing from
  outside.
- <Name>.svg: the preview shown in TeamSpeak's theme picker, drawn with the same
  colours, dots and aurora as the theme, with the version's name in the colour.
Each package also gets package.svg, its own picture, with the version's name in white.

There are three packages, each a folder that goes into TeamSpeak's extensions:
- de.hambot.aurora ("Hambot Aurora", Default): dots and aurora behind the chat.
- de.hambot.aurora.full ("Hambot Aurora Fullscreen"): the channel tree and the chat as
  one surface. Its own part is full.css.
- de.hambot.aurora.everywhere ("Hambot Aurora Everywhere"): the whole window, side bar
  and top bar too. Its own part is everywhere.css, on top of full.css.
Edit hambot.css in de.hambot.aurora and full.css in de.hambot.aurora.full; the copies
in the other folders are written by this script. Names and descriptions of the
packages are in PACKAGES below; from de.hambot.aurora/package.json only the version,
author, license and repository are taken, the rest of every package.json is written.

Run after changing the shape, the colours or hambot.css:  python build_aurora.py
Then reinstall with install.ps1 and restart TeamSpeak.

python build_aurora.py --zip  also writes hambot-aurora-theme.zip for a release:
only the three theme folders, ready to copy into extensions, each with a copy of LICENSE. The guide,
pictures and scripts stay in the repository. A private build (folder or theme names with "priv") never goes in."""
import base64
import json
import sys
import zipfile
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).parent
HERE = ROOT / "de.hambot.aurora"
FULL = ROOT / "de.hambot.aurora.full"
EVERY = ROOT / "de.hambot.aurora.everywhere"
ZIP = ROOT / "hambot-aurora-theme.zip"
BOM = bytes([0xEF, 0xBB, 0xBF])
# name: (accent, accent dark, accent rgb, text on accent)
VARIANTS = {
    "Mint":   ("#6ff0c3", "#2bb88d", "111, 240, 195", "#04211a"),
    "Pink":   ("#ff8fcf", "#d9479b", "255, 143, 207", "#3a0a26"),
    "Violet": ("#b58cff", "#7c4fe0", "181, 140, 255", "#1d0a3d"),
    "Blue":   ("#6fb6ff", "#2f7fd9", "111, 182, 255", "#04192e"),
    "Orange": ("#ff8c33", "#d96614", "255, 140, 51", "#2b1300"),
    "Green":  ("#8fe36f", "#4fae2f", "143, 227, 111", "#0d2604"),
    "Red":       ("#ff4747", "#cc2b2b", "255, 71, 71", "#2a0505"),
    "DarkGreen": ("#3fb56b", "#25804a", "63, 181, 107", "#03180b"),
    "Yellow":    ("#ffd84d", "#d9ad1f", "255, 216, 77", "#2e2400"),
    "White":     ("#f2f2f5", "#b8b8c0", "242, 242, 245", "#111114"),
    "Gold":      ("#e0b45a", "#b3862b", "224, 180, 90", "#261a03"),
    "Grey":      ("#a8a8b3", "#74747e", "168, 168, 179", "#121215"),
    "Turquoise": ("#3fd0e6", "#1c9fb3", "63, 208, 230", "#021d22"),
}
# How a colour is written where people read it (file names have no spaces)
DISPLAY = {"DarkGreen": "Dark Green"}


def band_svg(color: str) -> str:
    # A soft glow rising from the bottom edge: high in the left corner, its top
    # edge sinking in a flat curve towards the right while it grows fainter, so it
    # fades out slowly across the whole width instead of dropping off near the corner.
    glow = "M0,300 L0,40 C260,70 640,170 1200,270 L1200,300 Z"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 300" preserveAspectRatio="none">
<defs>
<linearGradient id="up" x1="0" y1="1" x2="0" y2="0">
<stop offset="0" stop-color="{color}" stop-opacity=".9"/>
<stop offset=".45" stop-color="{color}" stop-opacity=".35"/>
<stop offset="1" stop-color="{color}" stop-opacity="0"/>
</linearGradient>
<linearGradient id="fade" x1="0" y1="0" x2="1" y2="0">
<stop offset="0" stop-color="#fff" stop-opacity="1"/>
<stop offset=".35" stop-color="#fff" stop-opacity=".7"/>
<stop offset=".7" stop-color="#fff" stop-opacity=".35"/>
<stop offset="1" stop-color="#fff" stop-opacity=".08"/>
</linearGradient>
<mask id="m-fade"><rect width="1200" height="300" fill="url(#fade)"/></mask>
<filter id="soft" x="-10%" y="-50%" width="120%" height="200%"><feGaussianBlur stdDeviation="28"/></filter>
</defs>
<g mask="url(#m-fade)" opacity=".2">
<path d="{glow}" fill="url(#up)" filter="url(#soft)"/>
</g>
</svg>"""


def data_uri(svg: str) -> str:
    compact = " ".join(svg.split())
    return "url(\"data:image/svg+xml," + quote(compact, safe=" =:/,.-#'()") .replace("#", "%23") + "\")"


def preview_svg(name: str, acc: str, rgb: str, on: str, level: str = "default", folder: bool = False) -> str:
    """Preview for the theme picker: side bar, channel tree and the chat with dots and aurora.
    level "fullscreen": tree and chat are one dark surface with the dots, the bottom glow
    rises in the tree and fades out across the chat, and an accent line stands between them.
    level "everywhere": the side bar joins that surface too, the aurora spans the whole
    picture, and the tree stands between two accent lines."""
    full = level != "default"
    every = level == "everywhere"
    a = f"rgb({rgb})"
    band = "data:image/svg+xml;base64," + base64.b64encode(band_svg(acc).encode("utf-8")).decode("ascii")
    # Chat surface, where the dots and the aurora live
    cx, cw, h = 424, 600, 768

    def row(y, label, selected=False):
        # On the dark surface of the "Fullscreen" package the rows are darker, as in full.css
        fill, stroke, so = ("#151518" if full else "#202024", "#ffffff", ".08" if full else ".1")
        tint = f'<rect x="84" y="{y}" width="320" height="34" rx="8" fill="{a}" fill-opacity=".12"/>' if selected else ""
        if selected:
            stroke, so = a, ".35"
        return (f'<rect x="84" y="{y}" width="320" height="34" rx="8" fill="{fill}" stroke="{stroke}" stroke-opacity="{so}"/>{tint}'
                f'<circle cx="104" cy="{y + 17}" r="6" fill="#85858b"/>'
                f'<text x="122" y="{y + 22}" fill="#ededed" font-size="15">{label}</text>')

    def client(y, label, talking=False):
        ring = f'<circle cx="124" cy="{y + 13}" r="10" fill="none" stroke="{a}" stroke-width="2"/>' if talking else ""
        return (f'<circle cx="124" cy="{y + 13}" r="7" fill="#3a3a40"/>{ring}'
                f'<text x="142" y="{y + 18}" fill="#a1a1a6" font-size="14">{label}</text>')

    def spacer(y, label):
        return (f'<line x1="84" y1="{y}" x2="196" y2="{y}" stroke="#fff" stroke-opacity=".12"/>'
                f'<line x1="292" y1="{y}" x2="404" y2="{y}" stroke="#fff" stroke-opacity=".12"/>'
                f'<text x="244" y="{y + 5}" text-anchor="middle" fill="#a1a1a6" font-size="14" font-weight="500">{label}</text>')

    def bubble(y, w, text, mention=False):
        if mention:
            box = f'<rect x="496" y="{y}" width="{w}" height="40" rx="10" fill="{a}" fill-opacity=".12" stroke="{a}" stroke-opacity=".4"/>'
        else:
            box = f'<rect x="496" y="{y}" width="{w}" height="40" rx="10" fill="#1b1b1e"/>'
        return (f'<circle cx="468" cy="{y + 20}" r="14" fill="#2e2e33"/>{box}'
                f'<text x="512" y="{y + 25}" fill="#ededed" font-size="15">{text}</text>')

    tree = "".join([
        row(92, "Spawn"), row(134, "Bots"), spacer(196, "Voice"),
        row(220, "Lounge", selected=True), client(262, "Alex", talking=True), client(292, "Sam"),
        row(330, "Gaming"), spacer(392, "Public"), row(416, "AFK"),
    ])
    rail = "".join(f'<rect x="18" y="{y}" width="28" height="28" rx="8" fill="#232327"/>' for y in (28, 76, 124, 172))
    chat = "".join([
        bubble(88, 236, "Welcome to the server"),
        bubble(144, 300, "@you see you in Lounge", mention=True),
        bubble(200, 196, "Stream starts at 8"),
        bubble(256, 236, "Plan on the website"),
    ])
    # The link: text colour with a thin accent underline, as in the theme
    chat += f'<rect x="566" y="285" width="76" height="1" fill="{a}"/>'
    def glow_bottom(x, w):
        """The bottom left part of the aurora: band, corner glow and the two rims."""
        return (f'<image href="{band}" x="{x}" y="{h * 0.45:.0f}" width="{w}" height="{h * 0.55:.0f}" preserveAspectRatio="none"/>'
                f'<rect x="{x}" width="{w}" height="{h}" fill="url(#corner)"/>'
                f'<rect x="{x}" y="{h - 1}" width="{w}" height="1" fill="url(#rim-bottom)"/>'
                f'<rect x="{x}" y="0" width="1" height="{h}" fill="url(#rim-left)"/>')

    def glow_top(x, w):
        return (f'<rect x="{x}" width="{w}" height="{h}" fill="url(#top)"/>'
                f'<rect x="{x}" y="0" width="{w}" height="1" fill="url(#rim-top)"/>')

    chat_surface = (f'<rect x="{cx}" width="{cw}" height="{h}" fill="url(#dots)"/>'
                    f'<rect x="{cx}" width="{cw}" height="{h}" fill="url(#calm)"/>'
                    + ("" if every else glow_top(cx, cw)) + ("" if full else glow_bottom(cx, cw)) + "\n")
    if every:
        # The side bar is part of the surface, set apart from the tree by an accent line
        side_bar = (f'<rect x="0" y="0" width="64" height="{h}" fill="#0a0a0c"/>'
                    f'<rect x="0" y="0" width="64" height="{h}" fill="url(#dots)"/>\n')
    else:
        side_bar = (f'<rect x="0" y="0" width="64" height="{h}" fill="#0d0d0f"/>\n'
                    f'<rect x="63" y="0" width="1" height="{h}" fill="url(#rail-line)"/>\n')
    if full:
        # One surface: the chat's colour in the tree, the dot pattern in page units so it
        # runs straight on, and the bottom glow drawn once across tree and chat
        gx = 0 if every else 64
        tw = 1024 - gx
        tree_surface = (f'<rect x="64" y="0" width="360" height="{h}" fill="#0a0a0c"/>'
                        f'<rect x="64" width="360" height="{h}" fill="url(#dots)"/>'
                        f'<rect x="64" width="360" height="{h}" fill="url(#calm)"/>'
                        f'<image href="{band}" x="{gx}" y="{h * 0.45:.0f}" width="{tw}" height="{h * 0.55:.0f}" preserveAspectRatio="none"/>'
                        f'<rect x="{gx}" width="{tw}" height="{h}" fill="url(#corner)"/>'
                        f'<rect x="64" y="{h - 1}" width="360" height="1" fill="url(#rim-bottom)"/>'
                        + (glow_top(0, 1024) + f'<rect x="63" y="0" width="1" height="{h}" fill="url(#divider)"/>'
                           if every else f'<rect x="64" y="0" width="1" height="{h}" fill="url(#rim-left)"/>')
                        + f'<rect x="{cx - 1}" y="0" width="1" height="{h}" fill="url(#divider)"/>\n')
    else:
        tree_surface = f'<rect x="64" y="0" width="360" height="{h}" fill="#121215"/>\n'
    # The label in the middle, so the version can be read in the small picture of the theme
    # picker: a dark card with a quiet accent edge and the version's name. In a colour's
    # preview the name is in that colour; on the package's own picture (folder=True) it is
    # white, since the package holds all colours.
    version = {"default": "Default", "fullscreen": "Fullscreen", "everywhere": "Everywhere"}[level]
    ink = "#ededed" if folder else a
    label = (f'<rect x="252" y="309" width="520" height="150" rx="28" fill="#0a0a0c" fill-opacity=".88" stroke="{ink}" stroke-opacity=".4" stroke-width="2"/>'
             f'<text x="512" y="415" text-anchor="middle" fill="{ink}" font-size="84" font-weight="700">{version}</text>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="{h}" viewBox="0 0 1024 {h}" font-family="Segoe UI, sans-serif">
<defs>
<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="12" cy="12" r="1.2" fill="#a8a8b0" fill-opacity=".22"/></pattern>
<radialGradient id="calm" cx=".55" cy=".48" r=".75" gradientTransform="translate(.55 .48) scale(1 .9333) translate(-.55 -.48)">
<stop offset=".3" stop-color="#0a0a0c" stop-opacity=".88"/><stop offset="1" stop-color="#0a0a0c" stop-opacity="0"/></radialGradient>
<radialGradient id="top" cx=".84" cy="-.04" r=".6" gradientTransform="translate(.84 -.04) scale(1 .5) translate(-.84 .04)">
<stop offset="0" stop-color="{a}" stop-opacity=".15"/><stop offset=".72" stop-color="{a}" stop-opacity="0"/></radialGradient>
<radialGradient id="corner" cx=".04" cy="1.06" r=".45" gradientTransform="translate(.04 1.06) scale(1 .6667) translate(-.04 -1.06)">
<stop offset="0" stop-color="{a}" stop-opacity=".06"/><stop offset=".7" stop-color="{a}" stop-opacity="0"/></radialGradient>
<linearGradient id="rim-top"><stop offset=".45" stop-color="{a}" stop-opacity="0"/><stop offset=".9" stop-color="{a}" stop-opacity=".45"/><stop offset="1" stop-color="{a}" stop-opacity=".25"/></linearGradient>
<linearGradient id="rim-bottom"><stop offset="0" stop-color="{a}" stop-opacity=".25"/><stop offset=".1" stop-color="{a}" stop-opacity=".45"/><stop offset=".5" stop-color="{a}" stop-opacity=".12"/><stop offset=".8" stop-color="{a}" stop-opacity="0"/></linearGradient>
<linearGradient id="rim-left" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{a}" stop-opacity=".45"/><stop offset=".18" stop-color="{a}" stop-opacity=".2"/><stop offset=".45" stop-color="{a}" stop-opacity="0"/></linearGradient>
<linearGradient id="divider" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}" stop-opacity="0"/><stop offset=".3" stop-color="{a}" stop-opacity=".55"/><stop offset=".7" stop-color="{a}" stop-opacity=".55"/><stop offset="1" stop-color="{a}" stop-opacity="0"/></linearGradient>
<linearGradient id="rail-line" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".3" stop-color="#fff" stop-opacity=".08"/><stop offset=".7" stop-color="#fff" stop-opacity=".08"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
</defs>
<rect width="1024" height="{h}" fill="#0a0a0c"/>
{chat_surface}{side_bar}{rail}<rect x="0" y="81" width="3" height="18" rx="1.5" fill="{a}"/>
<rect x="16" y="{h - 60}" width="32" height="32" rx="10" fill="{a}"/>
{tree_surface}<text x="84" y="52" fill="#ededed" font-size="17" font-weight="600">TeamSpeak 6 Server</text>
{tree}
<rect x="84" y="{h - 64}" width="160" height="36" rx="10" fill="{a}"/>
<text x="164" y="{h - 40}" text-anchor="middle" fill="{on}" font-size="15" font-weight="500">+ Create channel</text>
<text x="452" y="52" fill="#ededed" font-size="17" font-weight="600">Lounge</text>
{chat}
<rect x="452" y="{h - 72}" width="544" height="44" rx="10" fill="#1b1b1e" stroke="#ffffff" stroke-opacity=".12"/>
<text x="472" y="{h - 44}" fill="#85858b" font-size="15">Send message</text>
{label}
</svg>
"""


def variant_css(imports: str, acc: str, dark: str, rgb: str, on: str) -> str:
    return f"""{imports}
:root,
::after,
::before {{
  --hb-accent: {acc};
  --hb-accent-dark: {dark};
  --hb-accent-rgb: {rgb};
  --hb-on-accent: {on};
  /* Generated by build_aurora.py */
  --hb-aurora-band: {data_uri(band_svg(acc))};
}}
"""


# The three packages: folder, name, the label in the preview, the own files on top of
# hambot.css (each package imports the ones before it), and the description
PACKAGES = [
    (HERE, "Hambot Aurora", "default", [],
     "Dark theme matching the Hambot dashboard: quiet obsidian surfaces, a fine dot grid and a soft aurora "
     "behind the chat, and accent buttons, in {n} colours."),
    (FULL, "Hambot Aurora Fullscreen", "fullscreen", ["full.css"],
     "Hambot Aurora with the channel tree and the chat as one surface: the dot grid and the aurora run across "
     "both, split by an accent line. {n} colours."),
    (EVERY, "Hambot Aurora Everywhere", "everywhere", ["full.css", "everywhere.css"],
     "Hambot Aurora across the whole window: the dot grid and the aurora also behind the side bar and the top "
     "bar, the channel tree between two accent lines. {n} colours."),
]
SUFFIX = {"default": "", "fullscreen": " Fullscreen", "everywhere": " Everywhere"}


def write_json(path: Path, data: dict):
    # JSON without BOM, TeamSpeak does not read it otherwise
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


# TeamSpeak skips a whole package, without any message, as soon as one theme name is
# longer than this, or when package.json has no "repository" (tested with TeamSpeak 6)
MAX_THEME_NAME = 30


def theme_name(colour: str, level: str) -> str:
    return f"Hambot {DISPLAY.get(colour, colour)}{SUFFIX[level]}"


def write_package(folder: Path, name: str, level: str, own: list, description: str):
    """Colour files, previews and package.json of one package. The packages after the first
    get copies of hambot.css (and full.css for Everywhere), so each folder works on its own."""
    note = ("/* Copy of {src}, written by build_aurora.py.\n"
            "   Change the original, then run build_aurora.py again. */\n\n")
    if folder != HERE:
        (folder / "hambot.css").write_text(note.format(src="de.hambot.aurora/hambot.css")
                                           + (HERE / "hambot.css").read_text(encoding="utf-8"),
                                           encoding="utf-8", newline="\n")
    if folder == EVERY:
        (folder / "full.css").write_text(note.format(src="de.hambot.aurora.full/full.css")
                                         + (FULL / "full.css").read_text(encoding="utf-8"),
                                         encoding="utf-8", newline="\n")
    imports = "".join(f"@import url({f});\n" for f in ["hambot.css"] + own)
    for colour, (acc, dark, rgb, on) in VARIANTS.items():
        (folder / f"{colour}.css").write_text(variant_css(imports, acc, dark, rgb, on), encoding="utf-8", newline="\n")
        (folder / f"{colour}.svg").write_text(preview_svg(colour, acc, rgb, on, level), encoding="utf-8", newline="\n")
    # The package's own picture: neutral (drawn in White) with the version's name in white
    acc, _, rgb, on = VARIANTS["White"]
    (folder / "package.svg").write_text(preview_svg("White", acc, rgb, on, level, folder=True),
                                        encoding="utf-8", newline="\n")

    pkg = json.loads((HERE / "package.json").read_text(encoding="utf-8"))
    pkg["name"] = name
    pkg["identifier"] = folder.name
    pkg["description"] = description.format(n=len(VARIANTS))
    pkg["image"] = "package.svg"
    pkg["content"]["themes"] = [
        {"name": theme_name(c, level), "source": f"{c}.css", "image": f"{c}.svg", "apiVersion": 1}
        for c in VARIANTS
    ]
    write_json(folder / "package.json", pkg)
    print(f"{folder.name}: {len(VARIANTS)} colours written")


def check_sources():
    """Stop before writing anything if a source is missing or a package.json has a BOM
    (TeamSpeak cannot read a package.json with a BOM)."""
    for path in (HERE / "hambot.css", HERE / "package.json", FULL / "full.css", EVERY / "everywhere.css"):
        if not path.is_file():
            raise SystemExit(f"{path} is missing")
    if (HERE / "package.json").read_bytes().startswith(BOM):
        raise SystemExit(f"{HERE / 'package.json'} starts with a BOM: save it as UTF-8 without BOM")
    if not json.loads((HERE / "package.json").read_text(encoding="utf-8")).get("repository"):
        raise SystemExit(f"{HERE / 'package.json'} has no \"repository\": TeamSpeak would skip the packages")
    too_long = [n for _, _, level, _, _ in PACKAGES for c in VARIANTS
                if len(n := theme_name(c, level)) > MAX_THEME_NAME]
    if too_long:
        raise SystemExit(f"Theme names longer than {MAX_THEME_NAME} characters, TeamSpeak would skip "
                         "the whole package: " + ", ".join(too_long))


def main():
    check_sources()
    for package in PACKAGES:
        write_package(*package)


def build_zip():
    """The release download: only the three theme folders, so unzipping gives exactly what goes into extensions.
    Only the files the build knows go in; anything else in the folders (an old colour, a backup,
    Thumbs.db, "Mint - Copy.css", ...) stops the build."""
    expected = {f"{c}{ext}" for c in VARIANTS for ext in (".css", ".svg")} | {"package.json", "package.svg", "hambot.css"}
    files, stray = [], []
    for folder, _, _, own, _ in PACKAGES:
        for f in sorted(folder.iterdir()):
            if f.is_file():
                (files if f.name in expected | set(own) else stray).append(f)
    if stray:
        raise SystemExit("Not a theme file, remove it first: " + ", ".join(str(f) for f in stray))
    # The private version (own client only) must never end up in the public download
    private = [f for f in files if "priv" in f.relative_to(ROOT).as_posix().lower()
               or (f.name == "package.json" and "priv" in f.read_text(encoding="utf-8").lower())]
    if private:
        raise SystemExit("Private theme files, not for the public zip: " + ", ".join(str(f) for f in private))
    licence = ROOT / "LICENSE"
    if not licence.is_file():
        raise SystemExit(f"{licence} is missing: the zip carries the license with every folder")
    for f in files:
        if f.name == "package.json" and f.read_bytes().startswith(b"\xef\xbb\xbf"):
            raise SystemExit(f"{f} starts with a BOM: save it as UTF-8 without BOM")
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, f.relative_to(ROOT).as_posix())
        for folder, *_ in PACKAGES:   # the license travels with every package, also when only one folder is copied
            z.write(licence, f"{folder.name}/LICENSE")
    print(f"{ZIP.name} written ({len(files) + len(PACKAGES)} files)")


if __name__ == "__main__":
    main()
    if "--zip" in sys.argv[1:]:
        build_zip()
