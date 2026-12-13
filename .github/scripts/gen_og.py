#!/usr/bin/env python3
"""Generate per-post OpenGraph preview images (1200x630) for Hugo posts."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

WIDTH = 1200
HEIGHT = 630

BG_COLOR = (246, 247, 246)        # #F6F7F6
BAR_COLOR = (35, 75, 63)          # #234B3F
CIRCLE_COLOR = (233, 236, 235)    # #E9ECEB
PILL_BG = (227, 232, 229)         # #E3E8E5
PILL_TEXT_COLOR = (44, 94, 80)    # #2C5E50
TITLE_COLOR = (26, 29, 28)        # #1A1D1C
DIVIDER_COLOR = (204, 211, 208)   # #CCD3D0
DOMAIN_COLOR = (85, 85, 85)       # #555555

DEFAULT_BOLD_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
]
DEFAULT_REG_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
]

FM_RE = re.compile(r"^(---\r?\n)(.*?)(\r?\n---(?:\r?\n|$))", re.DOTALL)
TITLE_RE = re.compile(r"^title:\s*(.+?)\s*$", re.MULTILINE)
IMAGES_RE = re.compile(r"^images:\s*", re.MULTILINE)
TOKEN_RE = re.compile(r"[A-Za-z0-9'’\-\.]+|\s+|.")
KINSOKU = set("，。、：；！？」』）,.!?:;)")


def find_existing_path(candidates: list[str]) -> str | None:
    for p in candidates:
        if Path(p).is_file():
            return p
    return None


def pick_tc_face_index(font_path: str) -> int:
    for idx in range(16):
        try:
            f = ImageFont.truetype(font_path, 32, index=idx)
            name = f.getname()[0]
            if "TC" in name:
                return idx
        except OSError:
            break
    return 0


def load_font(font_path: str, size: int, index: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(font_path, size, index=index)


def extract_title(fm: str) -> str | None:
    m = TITLE_RE.search(fm)
    if not m:
        return None
    val = m.group(1).strip()
    if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
        quote = val[0]
        val = val[1:-1]
        if quote == '"':
            val = val.replace('\\"', '"')
    return val.strip() or None


def wrap_title(title: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    tokens = TOKEN_RE.findall(title)
    lines: list[str] = []
    current = ""

    for token in tokens:
        if not current and token.isspace():
            continue
        if current and token in KINSOKU:
            current += token
            continue
        candidate = current + token
        if font.getlength(candidate) <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current.rstrip())
                current = "" if token.isspace() else token
            else:
                # Single token wider than max_width: split by character
                for ch in token:
                    if current and font.getlength(current + ch) > max_width:
                        lines.append(current)
                        current = ch
                    else:
                        current += ch

    if current.strip():
        lines.append(current.rstrip())
    return lines


def fit_title(
    title: str, font_path: str, font_index: int, max_width: int
) -> tuple[ImageFont.FreeTypeFont, int, list[str]]:
    sizes = (68, 60, 54, 48)
    for size in sizes:
        font = load_font(font_path, size, font_index)
        lines = wrap_title(title, font, max_width)
        if len(lines) <= 3:
            return font, size, lines

    # Still > 3 lines at smallest size: truncate to 3 lines with ellipsis
    size = sizes[-1]
    font = load_font(font_path, size, font_index)
    lines = wrap_title(title, font, max_width)[:3]
    last = lines[2].rstrip()
    while last and font.getlength(last + "…") > max_width:
        last = last[:-1].rstrip()
    lines[2] = last + "…"
    return font, size, lines


def render_card(
    title: str,
    bold_path: str,
    bold_idx: int,
    reg_path: str,
    reg_idx: int,
    out_file: Path,
) -> None:
    img = Image.new("RGB", (WIDTH, HEIGHT), BG_COLOR)
    draw = ImageDraw.Draw(img)

    # Left dark-green accent bar
    draw.rectangle((0, 0, 24, HEIGHT), fill=BAR_COLOR)

    # Top-right decorative circle
    draw.ellipse((860, -120, 1360, 380), fill=CIRCLE_COLOR)

    # Brand pill
    pill_font = load_font(reg_path, 26, reg_idx)
    pill_text = "謙虛的馬 · HumbleHorseOne"
    bbox = draw.textbbox((0, 0), pill_text, font=pill_font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    px, py = 20, 10
    pill_x, pill_y = 96, 96
    pill_w = tw + px * 2
    pill_h = th + py * 2
    draw.rounded_rectangle(
        (pill_x, pill_y, pill_x + pill_w, pill_y + pill_h),
        radius=pill_h // 2,
        fill=PILL_BG,
    )
    draw.text(
        (pill_x + px - bbox[0], pill_y + py - bbox[1]),
        pill_text,
        font=pill_font,
        fill=PILL_TEXT_COLOR,
    )

    # Post title
    title_font, title_size, lines = fit_title(title, bold_path, bold_idx, 984)
    line_height = int(title_size * 1.3)
    y = 180
    for line in lines:
        draw.text((96, y), line, font=title_font, fill=TITLE_COLOR)
        y += line_height

    # Divider line
    draw.line((96, 490, 216, 490), fill=DIVIDER_COLOR, width=3)

    # Domain footer
    domain_font = load_font(reg_path, 26, reg_idx)
    draw.text((96, 512), "humblehorseone.github.io", font=domain_font, fill=DOMAIN_COLOR)

    out_file.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_file, format="PNG", optimize=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate per-post OG images.")
    parser.add_argument("--content", required=True, help="Path to Hugo content directory")
    parser.add_argument("--out", required=True, help="Output directory for generated PNGs")
    parser.add_argument("--font", help="Path to bold/main CJK font")
    parser.add_argument("--font-regular", help="Path to regular CJK font")
    parser.add_argument("--inject", action="store_true", help="Inject images front matter into posts")
    args = parser.parse_args()

    content_dir = Path(args.content)
    posts_dir = content_dir / "posts"
    out_dir = Path(args.out)

    bold_path = args.font or find_existing_path(DEFAULT_BOLD_CANDIDATES)
    if not bold_path or not Path(bold_path).is_file():
        print("Error: CJK bold font not found. Specify --font or install Noto Sans CJK.", file=sys.stderr)
        return 1

    if args.font_regular:
        reg_path = args.font_regular
        if not Path(reg_path).is_file():
            print(f"Error: regular font not found: {reg_path}", file=sys.stderr)
            return 1
    elif args.font:
        reg_path = bold_path
    else:
        reg_path = find_existing_path(DEFAULT_REG_CANDIDATES) or bold_path

    bold_idx = pick_tc_face_index(bold_path)
    reg_idx = pick_tc_face_index(reg_path)

    if not posts_dir.is_dir():
        print(f"Error: posts directory not found: {posts_dir}", file=sys.stderr)
        return 1

    generated = 0
    for md_path in sorted(posts_dir.rglob("*.md")):
        if md_path.name == "_index.md":
            continue

        text = md_path.read_text(encoding="utf-8")
        m = FM_RE.match(text)
        if not m:
            continue
        fm = m.group(2)

        if IMAGES_RE.search(fm):
            continue

        title = extract_title(fm)
        if not title:
            continue

        rel = md_path.relative_to(content_dir).with_suffix(".png")
        out_file = out_dir / rel
        url = "/og/" + rel.as_posix()

        render_card(title, bold_path, bold_idx, reg_path, reg_idx, out_file)
        print(f"Generated {out_file} -> {url}")
        generated += 1

        if args.inject and out_file.is_file():
            nl = "\r\n" if "\r\n" in m.group(1) else "\n"
            new_fm = fm.rstrip("\r\n") + f'{nl}images: ["{url}"]'
            new_text = m.group(1) + new_fm + m.group(3) + text[m.end():]
            md_path.write_text(new_text, encoding="utf-8")

    print(f"Done: {generated} OG image(s) generated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
