"""도트 그림 공용 도구.

- 모든 그림은 아래 PAL 색만 쓴다. 화면 전체의 색감을 맞추기 위한 제한이다.
- 외곽선은 INK 1px. 지형 타일에는 외곽선을 넣지 않는다.
- 다른 게임의 그림을 옮기거나 덧그리지 않는다. 전부 코드로 새로 그린다.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, Sequence

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "public" / "assets"
# 시트마다 이름과 자리를 적은 표. 게임은 pack.py가 묶은 src/atlas.json만 읽으므로 배포본에 넣지 않는다
SHEETS = Path(__file__).resolve().parent / "sheets"

INK = "#181010"

# 어두운 색에서 밝은 색 순서
PAL: dict[str, list[str]] = {
    "skin": ["#7c4830", "#a87050", "#d8a078", "#f0c8a0"],
    "hair": ["#241c1c", "#403434", "#645048", "#8c7060"],
    "grass": ["#2c3a1c", "#3c4c24", "#4c5c2c", "#606c34", "#788044", "#8c9454"],
    "leaf": ["#1c3020", "#2c4828", "#446430", "#64843c", "#8ca850"],
    "dirt": ["#4a3018", "#653c1c", "#83603c", "#a07c50", "#bc9c68", "#d4b884"],
    "rock": ["#2c2420", "#443830", "#5c4c40", "#786454", "#94806c", "#b0a08c"],
    "steel": ["#303840", "#505c68", "#7c8c98", "#acbcc4", "#dce8ec"],
    "lacquer": ["#3c1410", "#5c2018", "#80301c", "#a04824", "#c06c34"],
    "brass": ["#6c4c14", "#a07820", "#d0a838", "#f0d870"],
    "red": ["#601818", "#942420", "#c83c2c", "#e87848"],
    "blue": ["#182044", "#243468", "#38549c", "#5880c8", "#90b4e8"],
    "teal": ["#184840", "#2c7060", "#58a088", "#98d0b8"],
    "ivory": ["#686460", "#9c968c", "#ccc4b4", "#f0e8d8"],
    "purple": ["#2c1838", "#4c2c60", "#7c4c94", "#b084c8", "#e0c0f0"],
    "fox": ["#7c3410", "#b45818", "#dc8c34", "#f4c478"],
    "fire": ["#7c1c08", "#c83c10", "#f07c18", "#fcc038", "#fff0a0"],
    "foxfire": ["#104858", "#2088a0", "#60ccd8", "#c8f8f0"],
    "heal": ["#1c5028", "#38904c", "#78d080", "#d0f8c0"],
    "paper": ["#a08458", "#c0a474", "#d8c090", "#ecdcb4"],
    "night": ["#0c1020", "#182038", "#283858", "#40587c", "#7088a8"],
    "water": ["#0c2830", "#184858", "#2c7080", "#58a0a8", "#a8dcd4"],
    "void": ["#08060c", "#181028", "#30245c", "#38d8d0", "#f04890"],
    "rose": ["#7c3048", "#b45868", "#e09090"],
    "glow": ["#fce4c8"],
    "mono": ["#000000", INK, "#ffffff"],
}

ALL_COLORS = {c.lower() for ramp in PAL.values() for c in ramp}

Color = str | tuple[int, int, int] | tuple[int, int, int, int] | None


def rgba(c: Color, a: int = 255) -> tuple[int, int, int, int]:
    if c is None:
        return (0, 0, 0, 0)
    if isinstance(c, tuple):
        return c if len(c) == 4 else (*c, a)
    h = c.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


class Cv:
    """도트 캔버스. 좌표는 정수, 안티앨리어싱 없음."""

    def __init__(self, w: int, h: int):
        self.im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.d.fontmode = "1"
        self.w, self.h = w, h

    def px(self, x: int, y: int, c: Color) -> "Cv":
        if 0 <= x < self.w and 0 <= y < self.h:
            self.im.putpixel((x, y), rgba(c))
        return self

    def dots(self, pts: Iterable[tuple[int, int]], c: Color) -> "Cv":
        for x, y in pts:
            self.px(x, y, c)
        return self

    def rect(self, x: int, y: int, w: int, h: int, c: Color) -> "Cv":
        if w > 0 and h > 0:
            self.d.rectangle((x, y, x + w - 1, y + h - 1), fill=rgba(c))
        return self

    def line(self, pts: Sequence[tuple[int, int]], c: Color, width: int = 1) -> "Cv":
        self.d.line(list(pts), fill=rgba(c), width=width)
        return self

    def poly(self, pts: Sequence[tuple[int, int]], c: Color) -> "Cv":
        self.d.polygon(list(pts), fill=rgba(c))
        return self

    def oval(self, x: int, y: int, w: int, h: int, c: Color) -> "Cv":
        """왼쪽 위 좌표와 크기로 그리는 타원"""
        if w > 0 and h > 0:
            self.d.ellipse((x, y, x + w - 1, y + h - 1), fill=rgba(c))
        return self

    def grid(self, x: int, y: int, rows: Sequence[str], legend: dict[str, Color]) -> "Cv":
        """글자 지도로 찍기. legend에 없는 글자와 공백, '.'은 투명"""
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in legend:
                    self.px(x + i, y + j, legend[ch])
        return self

    def paste(self, other: "Cv | Image.Image", x: int, y: int) -> "Cv":
        im = other.im if isinstance(other, Cv) else other
        self.im.alpha_composite(im, (x, y)) if x >= 0 and y >= 0 else self._paste_clip(im, x, y)
        return self

    def _paste_clip(self, im: Image.Image, x: int, y: int) -> None:
        sx, sy = max(0, -x), max(0, -y)
        if sx < im.width and sy < im.height:
            self.im.alpha_composite(im.crop((sx, sy, im.width, im.height)), (max(0, x), max(0, y)))

    def copy(self) -> "Cv":
        c = Cv(self.w, self.h)
        c.im = self.im.copy()
        c.d = ImageDraw.Draw(c.im)
        return c

    def flip(self) -> "Cv":
        c = Cv(self.w, self.h)
        c.im = self.im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        c.d = ImageDraw.Draw(c.im)
        return c

    def shift(self, dx: int, dy: int) -> "Cv":
        c = Cv(self.w, self.h)
        c.paste(self.im, dx, dy)
        return c

    def outline(self, c: Color = INK, diagonal: bool = False) -> "Cv":
        """불투명 영역 바깥 1px에 외곽선을 두른다"""
        src = self.im.load()
        add = []
        near = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        if diagonal:
            near += [(1, 1), (-1, 1), (1, -1), (-1, -1)]
        for y in range(self.h):
            for x in range(self.w):
                if src[x, y][3] == 0 and any(
                    0 <= x + i < self.w and 0 <= y + j < self.h and src[x + i, y + j][3] == 255 for i, j in near
                ):
                    add.append((x, y))
        return self.dots(add, c)

    def recolor(self, mapping: dict[str, str]) -> "Cv":
        """색 바꾸기. 같은 모양의 변종을 만들 때 쓴다"""
        m = {rgba(k): rgba(v) for k, v in mapping.items()}
        c = self.copy()
        p = c.im.load()
        for y in range(c.h):
            for x in range(c.w):
                if p[x, y] in m:
                    p[x, y] = m[p[x, y]]
        return c


def sheet(rows: Sequence[Sequence[Cv]], fw: int, fh: int) -> Image.Image:
    """행렬로 받은 프레임을 한 장으로 붙인다"""
    cols = max(len(r) for r in rows)
    im = Image.new("RGBA", (fw * cols, fh * len(rows)), (0, 0, 0, 0))
    for j, row in enumerate(rows):
        for i, f in enumerate(row):
            assert (f.w, f.h) == (fw, fh), f"프레임 크기 불일치: {f.w}x{f.h}, 기대 {fw}x{fh}"
            im.alpha_composite(f.im, (i * fw, j * fh))
    return im


def atlas(items: dict[str, Cv], width: int = 512, pad: int = 1) -> tuple[Image.Image, dict[str, dict[str, int]]]:
    """크기가 다른 그림을 한 장에 배치하고 이름별 좌표를 돌려준다"""
    order = sorted(items.items(), key=lambda kv: (-kv[1].h, kv[0]))
    x = y = rowh = 0
    pos: dict[str, dict[str, int]] = {}
    for name, cv in order:
        if x + cv.w > width:
            x, y, rowh = 0, y + rowh + pad, 0
        pos[name] = {"x": x, "y": y, "w": cv.w, "h": cv.h}
        x += cv.w + pad
        rowh = max(rowh, cv.h)
    im = Image.new("RGBA", (width, y + rowh), (0, 0, 0, 0))
    for name, cv in items.items():
        im.alpha_composite(cv.im, (pos[name]["x"], pos[name]["y"]))
    return im, pos


def off_palette(im: Image.Image) -> dict[str, int]:
    """공용 색에 없는 불투명 색을 센다. 빈 dict이면 통과"""
    bad: dict[str, int] = {}
    for n, (r, g, b, a) in im.convert("RGBA").getcolors(maxcolors=1 << 24) or []:
        if a == 0:
            continue
        h = f"#{r:02x}{g:02x}{b:02x}"
        if h not in ALL_COLORS:
            bad[h] = bad.get(h, 0) + n
    return bad


def save(im: Image.Image, name: str, meta: dict | None = None) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    im.save(OUT / name, optimize=True)
    if meta is not None:
        SHEETS.mkdir(exist_ok=True)
        (SHEETS / name).with_suffix(".json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")


def preview(im: Image.Image, path: str | Path, scale: int = 4, bg: str = "#4c5c2c", cell: tuple[int, int] | None = None) -> None:
    """확대해서 눈으로 볼 때 쓰는 미리보기. cell을 주면 칸 경계선을 긋는다"""
    big = Image.new("RGBA", im.size, rgba(bg))
    big.alpha_composite(im.convert("RGBA"))
    big = big.resize((im.width * scale, im.height * scale), Image.Resampling.NEAREST)
    if cell:
        d = ImageDraw.Draw(big)
        for x in range(0, big.width, cell[0] * scale):
            d.line((x, 0, x, big.height), fill=(255, 255, 255, 90))
        for y in range(0, big.height, cell[1] * scale):
            d.line((0, y, big.width, y), fill=(255, 255, 255, 90))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    big.convert("RGB").save(path)
