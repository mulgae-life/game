"""네 주인공의 대화창 얼굴.

실행: python3 tools/art/faces_heroes.py [--preview 폴더]
결과: public/assets/face_{warrior,rogue,mage,taoist}.png (72x72 여섯 칸), faces_heroes.json
- 몸과 머리는 곡선 도형으로 쌓고, 눈과 입은 글자 지도로 한 점씩 찍는다
- 빛은 왼쪽 위. 모두 오른쪽을 살짝 본다
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image, ImageDraw

from pix import INK, PAL, SHEETS, Cv, off_palette, preview, rgba, save, sheet

N = 72
SS = 8  # 도형 가장자리를 고르게 하려고 크게 그려 절반 넘게 덮인 칸만 칠한다
MOODS = ["normal", "smile", "laugh", "surprise", "sad", "angry"]

Pts = Sequence[Sequence[float]]
Mask = np.ndarray

SKIN, HAIR, STEEL, LACQ = PAL["skin"], PAL["hair"], PAL["steel"], PAL["lacquer"]
BRASS, RED, BLUE, TEAL = PAL["brass"], PAL["red"], PAL["blue"], PAL["teal"]
IVORY, PURPLE, FOX, ROSE = PAL["ivory"], PAL["purple"], PAL["fox"], PAL["rose"]
GLOW, WHITE = PAL["glow"][0], "#ffffff"

YY, XX = np.mgrid[0:N, 0:N].astype(float)


# ---------------------------------------------------------------- 도형

def spline(pts: Pts, closed: bool = False, n: int = 12) -> np.ndarray:
    """점을 지나는 부드러운 곡선. 세 번째 값이 1인 점은 뾰족한 모서리"""
    p = [(q[0], q[1]) for q in pts]
    hard = [len(q) > 2 and q[2] == 1 for q in pts]
    m = len(p)
    out = []
    for i in range(m if closed else m - 1):
        a, b = p[i], p[(i + 1) % m]
        first, last = not closed and i == 0, not closed and i == m - 2
        z = a if hard[i] or first else p[i - 1]
        c = b if hard[(i + 1) % m] or last else p[(i + 2) % m]
        for k in range(n):
            t = k / n
            out.append([0.5 * (2 * a[j] + (b[j] - z[j]) * t + (2 * z[j] - 5 * a[j] + 4 * b[j] - c[j]) * t * t
                               + (3 * a[j] - z[j] - 3 * b[j] + c[j]) * t ** 3) for j in (0, 1)])
    if not closed:
        out.append(list(p[-1]))
    return np.array(out)


def area(pts: Pts) -> Mask:
    big = Image.new("L", (N * SS, N * SS))
    ImageDraw.Draw(big).polygon([(x * SS, y * SS) for x, y in spline(pts, True)], fill=1)
    a = np.array(big).reshape(N, SS, N, SS).sum(axis=(1, 3))
    return a * 2 >= SS * SS


def along(pts: Pts, w: Sequence[float]) -> tuple[Mask, np.ndarray, np.ndarray]:
    """굵기가 변하는 띠. 덮인 칸, 길이 위치(0~1), 빛 쪽 치우침(-1~1)"""
    p = spline(pts)
    seg = np.hypot(*np.diff(p, axis=0).T)
    pos = np.concatenate([[0], np.cumsum(seg)]) / max(seg.sum(), 0.01)
    rad = np.interp(pos, np.linspace(0, 1, len(w)), w)
    best = np.full((N, N), 1e9)
    t, lit = np.zeros((N, N)), np.zeros((N, N))
    for i in range(len(p) - 1):
        (ax, ay), (bx, by) = p[i], p[i + 1]
        ln = math.hypot(bx - ax, by - ay) or 0.01
        ux, uy = (bx - ax) / ln, (by - ay) / ln
        rx, ry = XX + 0.5 - ax, YY + 0.5 - ay
        s = np.clip(rx * ux + ry * uy, 0, ln)
        ox, oy = rx - ux * s, ry - uy * s
        d = np.hypot(ox, oy)
        k = s / ln
        r = rad[i] * (1 - k) + rad[i + 1] * k
        q = d / np.maximum(r, 0.05)
        hit = q < best
        best = np.where(hit, q, best)
        t = np.where(hit, pos[i] * (1 - k) + pos[i + 1] * k, t)
        lit = np.where(hit, (ox * -0.62 + oy * -0.78) / np.maximum(r, 0.05), lit)
    return best <= 1, t, lit


def grow(m: Mask) -> Mask:
    p = np.pad(m, 1)
    r = p.copy()
    for j, i in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        r |= np.roll(p, (j, i), (0, 1))
    return r[1:-1, 1:-1]


class Lay:
    """그림 한 겹"""

    def __init__(self) -> None:
        self.a = np.zeros((N, N, 4), np.uint8)

    @property
    def on(self) -> Mask:
        return self.a[:, :, 3] > 0

    def fill(self, m: Mask, c: str | None, clip: Mask | None = None) -> "Lay":
        self.a[m if clip is None else m & clip] = rgba(c)
        return self

    def blob(self, pts: Pts, c: str | None, clip: Mask | None = None) -> "Lay":
        return self.fill(area(pts), c, clip)

    def inn(self, pts: Pts, c: str) -> "Lay":
        """이미 칠한 곳 안에만"""
        return self.fill(area(pts), c, self.on)

    def band(self, pts: Pts, w: Sequence[float], c: str, clip: Mask | None = None) -> "Lay":
        return self.fill(along(pts, w)[0], c, clip)

    def line(self, pts: Pts, c: str, clip: Mask | None = None) -> "Lay":
        """1px 곡선. 계단 모서리의 겹점은 뺀다"""
        path: list[tuple[int, int]] = []
        for x, y in spline(pts, n=24):
            q = (math.floor(x), math.floor(y))
            if not path or q != path[-1]:
                path.append(q)
        i = 1
        while i < len(path) - 1:
            a, b, d = path[i - 1], path[i], path[i + 1]
            if abs(a[0] - d[0]) == 1 and abs(a[1] - d[1]) == 1 and (b[0] in (a[0], d[0])) and (b[1] in (a[1], d[1])):
                path.pop(i)
            else:
                i += 1
        for x, y in path:
            if 0 <= x < N and 0 <= y < N and (clip is None or clip[y, x]):
                self.a[y, x] = rgba(c)
        return self

    def lock(self, pts: Pts, w: Sequence[float], ramp: Sequence[str], shine: Sequence[float] = (), edge: str | None = None,
             clip: Mask | None = None) -> "Lay":
        """머리카락 한 가닥. ramp는 그늘·바탕·밝음·윤기, shine은 윤기가 도는 길이 위치와 폭"""
        m, t, s = along(pts, w)
        if clip is not None:
            m &= clip
        if edge:
            self.fill(grow(m) & ~m & self.on, edge)
        self.fill(m, ramp[1])
        self.fill(m & (s < -0.45), ramp[0])
        self.fill(m & (s > 0.42) & (t < 0.85), ramp[2])
        for k in range(0, len(shine), 2):
            self.fill(m & (abs(t - shine[k] - s * 0.04) < shine[k + 1]) & (s > -0.4), ramp[2])
            self.fill(m & (abs(t - shine[k]) < shine[k + 1] * 0.6) & (s > 0.0), ramp[3])
        return self

    def dots(self, pts: Sequence[tuple[int, int]], c: str) -> "Lay":
        for x, y in pts:
            self.a[y, x] = rgba(c)
        return self

    def map(self, x: int, y: int, rows: Sequence[str], lg: dict[str, str], clip: Mask | None = None) -> "Lay":
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch in lg and 0 <= x + i < N and 0 <= y + j < N and (clip is None or clip[y + j, x + i]):
                    self.a[y + j, x + i] = rgba(lg[ch])
        return self

    def tidy(self) -> "Lay":
        """윤곽에 혼자 튀어나온 점을 지우고 겹 사이의 작은 구멍을 외곽선 색으로 메운다"""
        n = sum(np.roll(np.pad(self.on, 1), k, (0, 1)).astype(int) for k in ((1, 0), (-1, 0), (0, 1), (0, -1)))[1:-1, 1:-1]
        inner = np.zeros((N, N), bool)
        inner[1:-1, 1:-1] = True
        self.fill(self.on & (n <= 1) & inner, None)
        left = ~self.on
        while left.any():
            hole = np.zeros((N, N), bool)
            hole[tuple(np.argwhere(left)[0])] = True
            while (more := grow(hole) & left).sum() > hole.sum():
                hole = more
            left &= ~hole
            if hole.sum() <= 8:
                self.fill(hole, INK)
        return self

    def rim(self, c: str = INK) -> "Lay":
        """겉 테두리 1px"""
        return self.fill(grow(self.on) & ~self.on, c)

    def put(self, o: "Lay", dx: int = 0, dy: int = 0) -> "Lay":
        a = np.zeros_like(o.a)
        ys, xs = max(0, dy), max(0, dx)
        a[ys:N + min(0, dy), xs:N + min(0, dx)] = o.a[max(0, -dy):N - ys, max(0, -dx):N - xs]
        m = a[:, :, 3] > 0
        self.a[m] = a[m]
        return self

    def cv(self) -> Cv:
        c = Cv(N, N)
        c.im = Image.fromarray(self.a, "RGBA")
        c.d = ImageDraw.Draw(c.im)
        return c


FACE = {"a": SKIN[0], "b": SKIN[1], "c": SKIN[2], "d": SKIN[3], "e": GLOW, "k": INK, "h": HAIR[0], "H": HAIR[1],
        "w": WHITE, "v": IVORY[3], "V": IVORY[2], "r": ROSE[2], "R": ROSE[1], "Q": ROSE[0], "m": RED[0], "M": RED[1], "T": RED[2]}


Rows = Sequence[str]
# 표정에 따라 머리를 위아래로 1px 움직인다
NOD = {"normal": 0, "smile": 0, "laugh": -1, "surprise": -1, "sad": 1, "angry": 1}


def shade(lay: Lay, m: Mask, c: tuple[float, float], r: tuple[float, float], ramp: Sequence[str], cuts: Sequence[float]) -> None:
    """둥근 덩어리 명암. cuts는 ramp보다 하나 적다"""
    x, y = (XX + 0.5 - c[0]) / r[0], (YY + 0.5 - c[1]) / r[1]
    z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
    lum = x * -0.52 + y * -0.62 + z * 0.58
    k = sum((lum > q).astype(int) for q in cuts)
    for i, col in enumerate(ramp):
        lay.fill(m & (k == i), col)


def eyes(face: Lay, y: int, near: tuple[int, Rows], far: tuple[int, Rows], lg: dict[str, str]) -> None:
    """눈 찍기. 흰자 가운데 눈꺼풀 바로 밑과 빛 반대쪽은 그늘지게 바꾼다"""
    for x, rows in (near, far):
        g = [list(q) for q in rows]
        for j, row in enumerate(rows):
            for m in re.finditer("w+", row):
                a, b = m.span()
                left, right = row[a - 1:a] in ("", "."), row[b:b + 1] in ("", ".")
                for i in range(a, b):
                    if (left or right) and j and rows[j - 1][i] in "kh":
                        g[j][i] = "V"
                    elif right:
                        g[j][i] = "v"
        face.map(x, y, ["".join(q) for q in g], lg)


def brows(art: Lay, pair: Sequence[tuple[Pts, Sequence[float]]], c: str) -> None:
    for pts, w in pair:
        art.band(pts, w, c)


def drop(art: Lay, x: int, y: int) -> None:
    """땀방울"""
    art.map(x, y, ["...k...", "..kLk..", "..kLk..", ".kLwLk.", "kLwwLLk", "kLwLLlk", "kLLLllk", ".kLllk.", "..kkk.."],
            {"k": INK, "L": BLUE[4], "l": BLUE[3], "w": WHITE})


# ---------------------------------------------------------------- 주술사

MAGE_LG = {**FACE, "i": FOX[0], "I": FOX[1], "j": FOX[2], "J": FOX[3], "L": BLUE[4], "l": BLUE[3]}
# 가까운 눈(12칸)과 먼 눈(10칸)
MAGE_EYES: dict[str, tuple[Rows, Rows]] = {
    "normal": ([
        "...kkkkkk...",
        ".kkkkkkkkkk.",
        "kkkkhhhhhkkk",
        "k.whkkkkkhwk",
        "..wkwwkkkkw.",
        "..wkwwwkkkw.",
        "..wkkwkkkkw.",
        "..whikkkihw.",
        "..vhijjjihv.",
        "...hIjJIh...",
        "....kkkk....",
    ], [
        "...kkkkk..",
        ".kkkkkkkkk",
        ".kkhhhhkkk",
        ".whkkkkhk.",
        ".wkwwkkkw.",
        ".wkwwkkkw.",
        ".wkkwkkkw.",
        ".whikkihw.",
        ".vhijjihv.",
        "..hIjJh...",
        "...kkk....",
    ]),
    "smile": ([
        "....kkkkk...",
        "..kkkkkkkkk.",
        ".kkkhhhhhkkk",
        "kkwhkkkkkhwk",
        "k.wkwwkkkkw.",
        "..wkwwwkkkw.",
        "..whkwkkkhw.",
        "...hijjjih..",
        "..kkIjJIkk..",
        "....kkkk....",
    ], [
        "...kkkkk..",
        "..kkkkkkk.",
        ".kkhhhhkkk",
        ".whkkkkhkk",
        ".wkwwkkkw.",
        ".wkwwkkkw.",
        ".whkwkkhw.",
        "..hijjih..",
        ".kkIjJkk..",
        "...kkk....",
    ]),
    "laugh": ([
        "............",
        "............",
        "............",
        "....kkkk....",
        "..kkkkkkkk..",
        ".kkkkcckkkk.",
        "kkkc....ckkk",
        "kkc......ckk",
        "k..........k",
    ], [
        "..........",
        "..........",
        "..........",
        "...kkkk...",
        ".kkkkkkkk.",
        ".kkcccckkk",
        "kkc....ckk",
        "kk......kk",
        "k........k",
    ]),
    "surprise": ([
        "....kkkkk...",
        "..kkkkkkkkk.",
        ".kkvvvvvvvkk",
        ".kwwkkkkwwwk",
        "..wkwwkkkww.",
        "..wkwwkkkww.",
        "..wkkkwkkww.",
        "..wkhhhhkww.",
        "..wwijjiwww.",
        "...wwiiwww..",
        "....wwwww...",
        "....kkkkk...",
    ], [
        "...kkkk...",
        ".kkkkkkkk.",
        ".kvvvvvvkk",
        ".wwkkkkwwk",
        ".wkwwkkkw.",
        ".wkwwkkkw.",
        ".wkkkwkkw.",
        ".wkhhhhkw.",
        ".wwijjiww.",
        "..wwiiww..",
        "...wwww...",
        "...kkkk...",
    ]),
    "sad": ([
        ".......kk...",
        "....kkkkkkk.",
        "..kkkkkkkkkk",
        "kkkkhhhhhwkk",
        "kkkhkkkkkhw.",
        "k.wkwwkkkkw.",
        "..wkwwkkwkw.",
        "..whikkkihw.",
        "..LhijjwihL.",
        "..LLhIJIhLL.",
        "...LkkkkkL..",
    ], [
        "..kk......",
        ".kkkkkk...",
        "kkkkkkkkk.",
        ".whhhhkkkk",
        ".wkkkkhkkk",
        ".wkwwkkkw.",
        ".wkwwkwkw.",
        ".whikkihw.",
        ".LhijwihL.",
        ".LLhJIhLL.",
        "..Lkkkk...",
    ]),
    "angry": ([
        "............",
        "kk..........",
        "kkkkk.......",
        "kkkkkkkk....",
        "k.whkkkkkkk.",
        "..wkwwkkkkkk",
        "..wkwwkkkkkk",
        "..whikkkkhw.",
        "..vhijjjihv.",
        "...hIjJIh...",
        "....kkkk....",
    ], [
        "..........",
        "........kk",
        "......kkkk",
        "...kkkkkkk",
        ".kkkkkkhkk",
        "kkkwwkkkw.",
        "kkkwwkkkw.",
        ".whkkkihw.",
        ".vhijjihv.",
        "..hIjJh...",
        "...kkk....",
    ]),
}
MAGE_MOUTH: dict[str, tuple[int, int, Rows]] = {
    "normal": (38, 45, ["a......a", ".akMMka.", "...bb..."]),
    "smile": (37, 44, ["k.........k", ".kkkkkkkkk.", ".kwwwwwwwk.", "..kmTTTmk..", "...kkkkk..."]),
    "laugh": (36, 43, ["kkkkkkkkkkk", "kwwwwwwwwwk", "kvwwwwwwwvk", ".kmmmmmmmk.", ".kmmTTTTmk.", "..kTTTTTk..", "...kkkkk..."]),
    "surprise": (39, 44, ["..kkk..", ".kmmmk.", ".kmmmk.", ".kmTTk.", "..kkk.."]),
    "sad": (38, 46, ["...kkk..", ".kk...k.", "k......k"]),
    "angry": (37, 44, ["..kkkkkk..", ".kwwwwwwk.", ".kmmmmmmk.", "kmmTTTTmmk", "kkkkkkkkkk"]),
}
MAGE_BROWS = {
    "normal": ([(26, 28), (30, 26), (35.5, 26.5)], [(45, 26.5), (47.5, 25.8), (50, 25.8), (52.5, 27.5)]),
    "smile": ([(26, 26.5), (30, 24.5), (35.5, 25)], [(45, 25), (47.5, 24), (50, 24), (52.5, 26)]),
    "laugh": ([(26, 28.5), (30, 26), (35.5, 26.5)], [(45, 26.5), (47.5, 25.5), (50, 25.5), (52.5, 27.5)]),
    "surprise": ([(26, 27.3), (30, 25.3), (35.5, 25.8)], [(45, 24.5), (47.5, 23.5), (50, 23.5), (52.5, 25.5)]),
    "sad": ([(26, 28), (31, 26.5), (36, 23)], [(45, 23), (49, 26), (52.5, 28)]),
    "angry": ([(25, 24.5), (31, 27), (37, 31)], [(44, 31), (48, 27.5), (53, 24.5)]),
}


def mage_back() -> Lay:
    back = Lay()
    back.blob([(15, 30), (17, 16), (27, 7), (42, 5), (54, 11), (59, 24), (58, 38), (55, 49), (48, 57), (24, 59), (17, 48)], HAIR[0])
    back.lock([(56, 34), (55, 44), (50, 54)], [2, 2.6, 0.6], HAIR, clip=back.on)
    return back.rim()


def mage_body() -> Lay:
    body = Lay()
    body.blob([(12, 78), (13, 67), (17, 61), (26, 57), (36, 55), (47, 57), (57, 60), (64, 65), (67, 78)], PURPLE[2])
    body.inn([(52, 58), (66, 64), (70, 78), (52, 78), (56, 68)], PURPLE[1])
    body.band([(24, 74), (25, 68), (27, 64)], [1, 0.8, 0.4], PURPLE[1])
    body.band([(60, 73), (58, 68), (54, 63)], [1, 0.8, 0.4], PURPLE[0])
    nk = Lay()
    nk.blob([(31, 44), (47, 44), (46, 55), (50, 59), (41, 69), (35, 65), (28, 59), (32, 54)], SKIN[2])
    nk.inn([(31, 44), (48, 44), (46, 56), (40, 58), (33, 54)], SKIN[1])
    body.put(nk)
    body.band([(28, 57), (33, 65), (42, 74)], [2.4, 2.8, 3], PURPLE[0])
    body.band([(50, 57), (45, 65), (34, 76)], [2.4, 3, 3.4], PURPLE[0])
    body.band([(47.5, 58), (43, 65), (32.5, 75)], [0.6, 0.6, 0.6], IVORY[3])
    body.band([(30, 57), (34, 63), (39, 68)], [0.6, 0.6, 0.6], IVORY[2])
    return body.rim()


def mage_braid() -> Lay:
    """어깨로 내려온 땋은 머리와 붉은 댕기"""
    b = Lay()
    for k, y in enumerate((58, 62, 66, 70, 74)):
        g = 1 if k % 2 else -1
        b.lock([(17 + g * 5, y - 3), (17 + g * 3, y + 1), (17 - g * 2, y + 4)], [1.4, 3, 1.4], HAIR, [0.4, 0.2], INK)
    b.rim()
    # 늘어진 자락
    b.blob([(14, 54), (9, 60), (3, 65), (4, 68), (7, 67), (9, 70), (15, 62), (18, 55)], RED[1])
    b.inn([(14, 54), (9, 60), (3, 65), (6, 65), (13, 59)], RED[2])
    bow = Lay()
    bow.blob([(16, 53), (11, 46), (5, 45), (3.5, 51), (6, 57), (12, 56.5)], RED[1])
    bow.blob([(17, 53), (20, 47), (26, 46), (27, 51), (25, 57), (20, 57)], RED[1])
    bow.inn([(14, 52), (11, 46), (5, 45), (3.5, 50), (9, 49.5)], RED[2])
    bow.inn([(19, 51), (21, 47), (26, 46), (26, 49), (22, 49)], RED[2])
    bow.dots([(6, 47), (7, 46), (8, 46), (22, 47), (23, 47)], RED[3])
    bow.line([(9, 53), (14, 53)], RED[0])
    bow.line([(20, 53), (24, 52)], RED[0])
    bow.blob([(14, 50), (18.5, 50), (19.5, 56), (14, 57)], RED[2])
    bow.dots([(15, 51), (16, 51), (15, 52)], RED[3])
    bow.line([(18, 51), (18, 56)], RED[0])
    b.rim()
    return b.put(bow.rim())


def mage(mood: str) -> Lay:
    f = Lay()
    f.blob([(22, 24), (38, 14), (53, 24), (54.5, 34), (53, 42), (48, 48.5), (43, 52, 1), (38, 51.5), (29, 47), (23, 39)], SKIN[3])
    f.inn([(54, 22), (57, 36), (53, 46), (43, 54), (38, 53), (46, 48), (51, 42), (52, 34)], SKIN[2])
    f.inn([(22, 18), (56, 18), (56, 27), (48, 25), (43, 20), (38, 23), (33, 28), (26, 30), (24, 40), (20, 40)], SKIN[2])
    near, far = MAGE_EYES[mood]
    eyes(f, 29, (25, near), (42, far), MAGE_LG)
    f.map(42, 41, ["..c", ".cb"], FACE)
    if mood in ("smile", "laugh"):
        f.map(26, 41, [".rrrr.", "rrrrr.", ".rr..."], FACE)
        f.map(48, 41, [".rrr", "rrr.", ".r.."], FACE)
    else:
        f.map(27, 42, ["r.r.", ".r.r"], FACE)
        f.map(49, 42, ["r.r", ".r."], FACE)
    f.map(*MAGE_MOUTH[mood], FACE)
    f.rim()
    h = Lay()
    h.blob([(16, 30), (18, 16), (28, 7.5), (42, 6), (53, 11), (58, 24), (56, 32), (50, 17), (43, 11), (30, 18), (24, 30), (20, 40)], HAIR[1])
    h.lock([(43, 7.5), (30, 8.5), (20, 18), (17.5, 32), (18, 44), (15, 53)], [2, 4, 5, 5, 4, 1.5], HAIR, [0.38, 0.05], HAIR[0])
    h.lock([(43, 8), (34, 10), (25.5, 19), (22.5, 31), (24.5, 41), (22, 48)], [2, 4, 5, 4, 2.4, 0.3], HAIR, [0.33, 0.055], HAIR[0])
    h.lock([(43, 9), (36, 13), (30, 18), (28.5, 23.8)], [2, 4.6, 4.2, 0.3], HAIR, [0.42, 0.075], HAIR[0])
    h.lock([(43, 9), (40, 14), (37, 17.5), (35.5, 22)], [1.6, 2.8, 2.4, 0.3], HAIR, [0.45, 0.08], HAIR[0])
    h.lock([(44, 7.5), (53, 12), (56, 24), (55.8, 36), (55, 48)], [2, 4, 3.4, 2.6, 0.5], HAIR, [0.3, 0.055], HAIR[0])
    h.lock([(44, 9), (49.5, 13), (52, 18), (52.5, 23)], [2, 3.8, 3.4, 0.3], HAIR, [0.42, 0.075], HAIR[0])
    f.put(h.rim())
    near, far = MAGE_BROWS[mood]
    brows(f, [(near, [0.6, 1.1, 0.9]), (far, [0.9, 1.0, 0.5])], HAIR[0])
    dy = NOD[mood]
    return Lay().put(mage_back(), 0, dy).put(mage_body()).put(f, 0, dy).put(mage_braid())


# ---------------------------------------------------------------- 도사

TAO_LG = {**FACE, "i": HAIR[2], "j": TEAL[1], "J": TEAL[2], "L": BLUE[4]}
TAO_EYES: dict[str, tuple[Rows, Rows]] = {
    "normal": ([
        "............",
        "...kkkkkkk..",
        ".kkkkkkkkkk.",
        "kkkhkkkkhkkk",
        "...wkwwkkwk.",
        "...wkwkkkv..",
        "...vhjjJhv..",
        "....bbbbb...",
    ], [
        "..........",
        "..kkkkkk..",
        ".kkkkkkkkk",
        "kkhkkkhkkk",
        ".wkwwkkw..",
        ".wkwkkkv..",
        ".vhjJhv...",
        "..bbbb....",
    ]),
    "smile": ([
        "............",
        "............",
        "....kkkkk...",
        "..kkkkkkkkk.",
        ".kkkbbbbkkkk",
        "kkkb.....bkk",
        ".kb.......bk",
        "............",
    ], [
        "..........",
        "..........",
        "...kkkk...",
        ".kkkkkkkk.",
        ".kkbbbbkkk",
        "kkb....bkk",
        "kb......k.",
        "..........",
    ]),
    "surprise": ([
        "...kkkkkkk..",
        ".kkkkkkkkkk.",
        "kkvvvvvvvvkk",
        "..wwkkkkwwk.",
        "..wkwwkkkw..",
        "..wkwkkkkw..",
        "..wkhjjhkw..",
        "...wjJJjw...",
        "....kkkk....",
    ], [
        "..kkkkkk..",
        ".kkkkkkkk.",
        "kkvvvvvvkk",
        ".wwkkkwwk.",
        ".wkwwkkw..",
        ".wkwkkkw..",
        ".wkjjhkw..",
        "..wJJjw...",
        "...kkkk...",
    ]),
    "sad": ([
        "............",
        "......kkkkk.",
        "...kkkkkkkkk",
        ".kkkkhhhhkkk",
        "kkkwkkkkkkw.",
        "kk.wkwwkkkw.",
        "...LhjjJhL..",
        "....bbbbbL..",
    ], [
        "..........",
        ".kkkkk....",
        "kkkkkkkk..",
        "kkhhhhkkk.",
        ".wkkkkkwkk",
        ".wkwwkkwk.",
        ".LhjJhL...",
        "..bbbb....",
    ]),
    "angry": ([
        "............",
        "kkk.........",
        "kkkkkkk.....",
        ".kkkkkkkkk..",
        "...wkwwkkkkk",
        "...wkwkkkkk.",
        "...vhjjJhv..",
        "....kkkkk...",
    ], [
        "..........",
        "........kk",
        "....kkkkkk",
        ".kkkkkkkk.",
        "kkkwwkkw..",
        ".kkwkkkw..",
        ".vhjJhv...",
        "..kkkk....",
    ]),
}
TAO_EYES["laugh"] = TAO_EYES["smile"]
TAO_MOUTH: dict[str, tuple[int, int, Rows]] = {
    "normal": (36, 46, ["a.........a", ".ka.....ak.", "..kkkkkkk..", "....bbb...."]),
    "smile": (36, 46, ["k.........k", "kk.......kk", ".kkkkkkkkk.", "...........", "....bbb...."]),
    "laugh": (36, 45, ["kkkkkkkkkkk", "kwwwwwwwwwk", ".kvwwwwwvk.", ".kmmmmmmmk.", "..kmTTTmk..", "...kkkkk..."]),
    "surprise": (39, 45, ["..kkk..", ".kmmmk.", "kmmmmmk", "kmmTTmk", ".kkkkk."]),
    "sad": (37, 47, ["...kkkk...", ".kkk..kkk.", "kk......kk", "....bb...."]),
    "angry": (37, 47, [".kkkkkkkk.", "kk......kk", "..........", "...bbbb..."]),
}
TAO_BROWS = {
    "normal": ([(24, 30.2), (30, 28.6), (36.5, 29.6)], [(43.5, 29.6), (47.5, 28.6), (50.5, 28.6), (53.5, 30.2)]),
    "smile": ([(24, 30), (30, 27.6), (36.5, 28.6)], [(43.5, 28.6), (47.5, 27.6), (50.5, 27.6), (53.5, 30)]),
    "laugh": ([(24, 29.6), (30, 27), (36.5, 28)], [(43.5, 28), (47.5, 27), (50.5, 27), (53.5, 29.6)]),
    "surprise": ([(24, 29), (30, 26.6), (36.5, 27.8)], [(43.5, 27.8), (47.5, 26.6), (50.5, 26.6), (53.5, 29)]),
    "sad": ([(23.5, 32.5), (30, 30.4), (36.5, 26.8)], [(43.5, 26.8), (49, 30.4), (54, 32.5)]),
    "angry": ([(23, 27.5), (30, 30), (37.5, 34)], [(43.5, 34), (49, 30), (54, 27.5)]),
}


def tao_body() -> Lay:
    b = Lay()
    b.blob([(4, 78), (6, 68), (14, 62), (26, 58), (38, 56), (48, 58), (58, 61), (65, 66), (68, 78)], IVORY[2])
    b.inn([(4, 78), (6, 68), (14, 62), (28, 58), (26, 64), (17, 69), (15, 78)], IVORY[3])
    b.inn([(54, 59), (66, 65), (70, 78), (56, 78), (59, 69)], IVORY[1])
    b.band([(12, 75), (14, 70), (19, 66)], [1, 0.8, 0.4], IVORY[1])
    b.band([(23, 75), (25, 69), (28, 65)], [1, 0.8, 0.4], IVORY[1])
    b.band([(61, 74), (59, 69), (55, 65)], [1, 0.8, 0.4], IVORY[0])
    nk = Lay()
    nk.blob([(31, 46), (48, 46), (47, 57), (50, 60), (42, 69), (35, 66), (28, 60), (32, 56)], SKIN[2])
    nk.inn([(31, 46), (49, 46), (47, 58), (41, 60), (33, 56)], SKIN[1])
    b.put(nk)
    b.band([(47.5, 58), (43.5, 65), (32, 78)], [1.6, 1.6, 1.6], TEAL[2])
    b.band([(30, 58), (34, 64), (39, 69)], [1.4, 1.4, 1.4], TEAL[1])
    b.band([(27.5, 58), (32.5, 66), (42, 76)], [2.6, 3, 3], HAIR[0])
    b.band([(51, 58), (46.5, 66), (36, 79)], [2.6, 3.2, 3.6], HAIR[0])
    b.band([(50.5, 58), (46, 66), (35, 79)], [0.5, 0.6, 0.6], HAIR[2])
    b.band([(26, 59), (31, 67), (40, 77)], [0.5, 0.6, 0.6], HAIR[2])
    return b.rim()


def taoist(mood: str) -> Lay:
    f = Lay()
    # 목덜미까지 덮는 뒷머리
    f.blob([(17, 18), (30, 18), (34, 44), (33, 55), (25, 55), (18.5, 49), (16, 36)], HAIR[1])
    f.band([(18.5, 27), (18.5, 38), (21.5, 50)], [1, 1, 0.5], HAIR[2], f.on)
    f.band([(23, 42), (26, 50), (30, 56)], [1.6, 2, 2], HAIR[0], f.on)
    f.rim()
    face = Lay()
    face.blob([(23, 22), (38, 16), (54, 22), (55, 34), (54, 43), (50, 50.5), (44, 55, 1), (38, 54.5), (29.5, 49.5), (24, 41)], SKIN[3])
    face.inn([(54, 20), (57, 36), (54, 48), (44, 58), (38, 56), (46.5, 51.5), (52, 43), (52.7, 34)], SKIN[2])
    face.inn([(21, 18), (57, 18), (57, 24), (46, 25.6), (36, 25.6), (27.5, 27), (25.5, 34), (26, 44), (20, 40)], SKIN[2])
    near, far = TAO_EYES[mood]
    eyes(face, 32, (24, near), (43, far), TAO_LG)
    face.map(41, 38, ["..c.", "..c.", "..c.", ".ccb", ".bb."], FACE)
    if mood in ("smile", "laugh"):
        face.map(27, 40, [".rrrr", "rrrr."], FACE)
        face.map(49, 40, [".rrr", "rrr."], FACE)
    if mood == "angry":
        face.line([(40, 32), (40, 34)], SKIN[1])
    face.map(*TAO_MOUTH[mood], FACE)
    face.rim()
    f.put(face)
    ear = Lay().blob([(20, 32), (24, 32), (25.5, 37), (25, 43), (22, 44), (19.5, 38)], SKIN[2])
    ear.map(20, 33, [".dd..", "dbb..", "db.b.", "dcb..", ".db..", ".cb.."], FACE)
    f.put(ear.rim())
    f.blob([(20, 20, 1), (28, 20, 1), (26.5, 28), (25.5, 37, 1), (24, 32), (20, 32, 1)], HAIR[0])
    f.band([(22, 22), (22, 31)], [0.8, 0.4], HAIR[1])
    f.blob([(52.5, 20, 1), (57, 20, 1), (56.5, 30), (55.5, 37, 1), (54.5, 30)], HAIR[0])
    # 검은 두건: 뒤로 솟은 봉우리를 앞자락이 비스듬히 감싼다
    dark = [INK, HAIR[0], HAIR[1], HAIR[2]]
    hat = Lay()
    hat.blob([(17, 22, 1), (17, 15), (20, 6.5), (27, 2.6), (36, 3), (42, 7.5), (45, 15), (46, 22, 1)], dark[2])
    hat.inn([(17, 25), (17, 15), (20, 6), (27, 2), (33, 2.5), (26, 7), (22.5, 14), (21.5, 25)], dark[3])
    hat.inn([(36, 2), (44, 7), (47, 16), (38, 16), (39, 9)], dark[1])
    hat.band([(20.5, 11), (23, 6.8), (28, 4.4)], [0.4, 0.8, 0.4], HAIR[3], hat.on)
    hat.band([(30, 5), (28, 11), (24, 17)], [0.4, 0.8, 0.4], dark[1], hat.on)
    hat.rim()
    fold = Lay()
    fold.blob([(17, 22, 1), (19, 21.5), (27, 15), (37, 10.5), (47, 10), (54, 14), (57, 19), (57, 22, 1)], dark[2])
    fold.inn([(17, 27), (19, 21.5), (27, 15), (37, 10), (45, 9.5), (37, 14.5), (29, 20), (25, 27)], dark[3])
    fold.inn([(49, 9), (60, 18), (60, 28), (49, 28), (53, 20)], dark[1])
    fold.band([(22, 19.5), (29, 15), (38, 11.8), (44, 11.4)], [0.4, 0.8, 0.8, 0.4], HAIR[3], fold.on)
    fold.band([(28, 24), (37, 18), (50, 14.5)], [0.4, 0.9, 0.4], dark[1], fold.on)
    fold.band([(40, 24), (46, 20), (54, 18.5)], [0.4, 0.8, 0.4], dark[1], fold.on)
    hat.put(fold.rim())
    belt = Lay()
    belt.blob([(16, 18.5, 1), (30, 20.4), (46, 20.4), (57.8, 18.5, 1), (57.8, 22, 1), (46, 23.9), (30, 23.9), (16, 22, 1)], dark[1])
    belt.band([(17, 19.8), (30, 21.7), (46, 21.7), (54, 20.6)], [0.5, 0.7, 0.6, 0.4], dark[3], belt.on)
    hat.put(belt.rim())
    gem = Lay().map(38, 20, [".zzy.", "zeJjy", "zJjjy", "yjiix", ".yyx."],
                    {"z": BRASS[3], "y": BRASS[1], "x": BRASS[0], "e": TEAL[3], "J": TEAL[2], "j": TEAL[1], "i": TEAL[0]})
    hat.put(gem.rim())
    f.put(hat)
    near, far = TAO_BROWS[mood]
    brows(f, [(near, [0.7, 1.3, 1.1]), (far, [1.1, 1.1, 0.6])], HAIR[0])
    return Lay().put(tao_body()).put(f, 0, NOD[mood])


# ---------------------------------------------------------------- 도적

ROG_LG = {**FACE, "i": TEAL[0], "j": TEAL[1], "J": TEAL[2], "L": BLUE[4]}
ROG_EYES: dict[str, tuple[Rows, Rows]] = {
    "normal": ([
        "kk..........",
        ".kkkkkkkkkk.",
        "kkkkkkkkkkkk",
        "..wwkwwkkwwk",
        "..wwkwkkkww.",
        "...vkjJkvv..",
        "....bkkbb...",
    ], [
        "........kk",
        "..kkkkkkk.",
        ".kkkkkkkkk",
        "kwkwwkkww.",
        ".wkwkkkww.",
        ".vvkjJkv..",
        "..bbkkb...",
    ]),
    "smile": ([
        "............",
        "kkkkkkkkk...",
        ".kkkkkkkkkk.",
        "..wwkwwkkwkk",
        "...wkjJkkwk.",
        "...bkkkkkb..",
        "............",
    ], [
        "..........",
        "...kkkkkkk",
        ".kkkkkkkk.",
        "kkwkwwkkw.",
        ".kwkjJkw..",
        "..bkkkkb..",
        "..........",
    ]),
    "laugh": ([
        "............",
        "....kkkkk...",
        "..kkkkkkkkk.",
        "kkkkbbbbkkkk",
        ".kkb.....kkk",
        "kk........kk",
        "............",
    ], [
        "..........",
        "...kkkk...",
        ".kkkkkkkk.",
        "kkkbbbbkkk",
        "kkb....kk.",
        "kk......kk",
        "..........",
    ]),
    "surprise": ([
        "....kkkkk...",
        ".kkkkkkkkkk.",
        "kkvvvvvvvvkk",
        "..wwkkkkwwwk",
        "..wkwwkkkww.",
        "..wkwkkkkww.",
        "..wkkjJkkww.",
        "..vwkkkkwwv.",
        "...vwwwwwv..",
        "....kkkkk...",
    ], [
        "...kkkk...",
        ".kkkkkkkk.",
        "kkvvvvvvkk",
        "kwwkkkkww.",
        ".wkwwkkkw.",
        ".wkwkkkkw.",
        ".wkkjJkkw.",
        ".vwkkkkwv.",
        "..vwwwwv..",
        "...kkkk...",
    ]),
    "sad": ([
        ".......kkk..",
        "....kkkkkkkk",
        "..kkkkkkkkkk",
        ".kkkwkkkkwwk",
        "kkwwkwwkkkw.",
        "..wwkwkkkkw.",
        "..LwkkjJkLL.",
        "..LLLkkLLL..",
        "...bbbbbb...",
    ], [
        ".kkk......",
        "kkkkkkk...",
        "kkkkkkkkk.",
        "kwwkkkkwkk",
        ".wkwwkkwwk",
        ".wkwkkkww.",
        ".LkkjJkwL.",
        "..LLkkLLL.",
        "..bbbbbb..",
    ]),
    "angry": ([
        "kk..........",
        "kkkkk.......",
        ".kkkkkkkk...",
        "..kkkkkkkkk.",
        "..wwkwkkkkkk",
        "...wkkJkkkk.",
        "....kkkkk...",
    ], [
        "........kk",
        ".....kkkkk",
        "...kkkkkk.",
        ".kkkkkkkk.",
        "kkkkwkkw..",
        ".kkkkJkw..",
        "...kkkk...",
    ]),
}
ROG_BROWS = {
    "normal": ([(24, 28.6), (30, 27.4), (37, 29.2)], [(43, 29.2), (49, 27.4), (54, 28.6)]),
    "smile": ([(24, 28.8), (30, 27.6), (37, 29.4)], [(43, 28), (49, 25.3), (54, 27)]),
    "laugh": ([(24, 28.8), (30, 26.6), (37, 28.4)], [(43, 28.4), (49, 26.6), (54, 28.8)]),
    "surprise": ([(24, 28.5), (30, 26.8), (37, 27.8)], [(43, 27.8), (49, 26.8), (54, 28.5)]),
    "sad": ([(23.5, 31), (30, 29), (37, 25.3)], [(43, 25.3), (49, 29), (54.5, 31)]),
    "angry": ([(23, 26), (30, 29), (38, 33.5)], [(43, 33.5), (49, 29), (55, 26)]),
}
ROG_MOUTH: dict[str, tuple[int, int, Rows]] = {
    "smile": (37, 45, ["........kk", "k.....kkka", ".kkkkkk...", "...bbb...."]),
    "laugh": (36, 44, ["........kkk", "kkkkkkkkkwk", "kwwwwwwwwwk", ".kwwwwwwwk.", ".kmmTTTmk..", "..kkkkkk..."]),
}


def rogue(mood: str) -> Lay:
    bare = mood in ("smile", "laugh")
    dy = NOD[mood]
    art = Lay()
    # 뒤로 날리는 목수건
    tail = Lay()
    tail.lock([(22, 60), (12, 55), (6, 58), (2.5, 52)], [3, 4, 3.4, 0.5], [BLUE[0], BLUE[1], BLUE[2], BLUE[3]], [0.3, 0.1])
    tail.lock([(22, 62), (13, 61), (7, 66), (2, 64)], [3, 3.6, 3, 0.5], [BLUE[0], BLUE[0], BLUE[1], BLUE[2]], [0.3, 0.1], BLUE[0])
    art.put(tail.rim())
    # 웃옷과 가죽끈
    b = Lay()
    b.blob([(7, 78), (9, 69), (16, 63), (28, 59), (48, 59), (58, 62), (64, 67), (66, 78)], HAIR[1])
    b.inn([(7, 78), (9, 69), (16, 63), (28, 60), (18, 66), (13, 72), (12, 78)], HAIR[2])
    b.inn([(55, 61), (68, 68), (68, 78), (54, 78), (58, 70)], HAIR[0])
    b.band([(23, 76), (24, 70)], [0.9, 0.5], HAIR[0])
    b.band([(18, 62), (34, 69), (46, 80)], [2, 2, 2], PAL["dirt"][1])
    b.band([(18, 61), (34, 68), (46, 79)], [0.6, 0.6, 0.6], PAL["dirt"][3])
    art.put(b.rim())
    art.blob([(24, 46), (54, 46), (52, 62), (28, 62)], BLUE[0])
    # 두건 뒷면
    f = Lay()
    f.blob([(17, 44), (16, 24), (22, 12), (34, 5), (47, 7), (55, 16), (57, 28), (56, 44), (50, 54), (26, 56)], BLUE[0])
    f.rim()
    face = Lay()
    face.blob([(23, 22), (38, 16), (54, 22), (55, 34), (53.5, 43), (49, 50), (43.5, 54.5, 1), (37.5, 53.5), (29, 48), (24, 40)], SKIN[3])
    face.inn([(54, 20), (57, 36), (53, 48), (43, 58), (37, 56), (46, 51), (51.5, 43), (52, 34)], SKIN[2])
    face.inn([(21, 18), (57, 18), (57, 27), (46, 27), (36, 27), (28, 28.5), (26.5, 35), (27, 44), (20, 40)], SKIN[2])
    near, far = ROG_EYES[mood]
    eyes(face, 31, (25, near), (43, far), ROG_LG)
    face.map(41, 38, ["..c.", "..c.", ".dcb", "..bb"], FACE)
    if bare:
        face.map(*ROG_MOUTH[mood], FACE)
        face.map(27, 41, ["..r.r", ".r.r."], FACE)
        face.map(49, 41, [".r.r", "r.r."], FACE)
    f.put(face.rim())
    if not bare:
        k = Lay()
        k.blob([(22, 40), (31, 42.5), (38, 41.5), (43, 38.5), (47, 41.5), (56, 40), (56, 46), (51, 52), (45, 57), (36, 57), (27, 52), (22, 46)], BLUE[1])
        k.inn([(22, 40), (31, 42.5), (38, 41.5), (43, 38.5), (43, 42), (36, 47), (29, 50), (22, 47)], BLUE[2])
        k.inn([(50, 38), (58, 38), (58, 46), (46, 58), (40, 58), (48, 50)], BLUE[0])
        k.band([(39, 42), (43, 40), (43.5, 43)], [0.5, 0.8, 0.5], BLUE[3], k.on)
        k.band([(26, 45), (33, 45.5), (40, 47)], [0.4, 0.7, 0.3], BLUE[1], k.on)
        k.band([(28, 50), (36, 49), (43, 46)], [0.4, 0.8, 0.3], BLUE[1], k.on)
        k.band([(34, 55), (41, 52), (47, 47)], [0.4, 0.8, 0.3], BLUE[0], k.on)
        f.put(k.rim())
    # 두건 앞면
    h = Lay()
    cap = area([(15, 46), (14, 24), (20, 10), (34, 3), (47, 5), (56, 14), (59, 28), (57.5, 44), (54, 50), (55, 40), (55.5, 23.5), (46, 23.8), (35, 23.8), (25, 23.5), (25, 42), (27, 51), (21, 54)])
    h.fill(cap, BLUE[1])
    h.inn([(13, 46), (13, 24), (20, 9), (33, 2), (41, 4), (28, 10), (20, 20), (18, 34), (18, 48)], BLUE[2])
    h.inn([(18, 18), (23, 10), (33, 5), (27, 10), (21, 17)], BLUE[3])
    h.inn([(49, 4), (62, 20), (60, 48), (55, 48), (56, 28), (53, 14)], BLUE[0])
    for pts in ([(47, 5), (38, 9), (27, 17), (18, 22)], [(52, 9), (43, 13), (33, 19)], [(20, 28), (20.5, 38), (23, 50)]):
        h.band(pts, [0.4, 0.9, 0.4], BLUE[0], h.on)
    h.band([(44, 5.5), (36, 8.5), (27, 14.5)], [0.3, 0.7, 0.3], BLUE[3], h.on)
    h.band([(15, 17.5), (28, 20.5), (46, 20.5), (59, 16.5)], [2.6, 3, 3, 2.6], BLUE[1], h.on)
    h.band([(14, 15), (28, 18), (46, 18), (59, 14)], [0.6, 0.6, 0.6, 0.6], INK, h.on)
    h.band([(16, 16.8), (28, 19.4), (42, 19.4)], [0.5, 0.7, 0.3], BLUE[3], h.on)
    h.band([(48, 23), (60, 19)], [1, 1.4], BLUE[0], h.on)
    f.put(h.rim())
    near, far = ROG_BROWS[mood]
    brows(f, [(near, [0.7, 1.3, 1.1]), (far, [1.1, 1.2, 0.6])], HAIR[0])
    art.put(f, 0, dy)
    # 목에 두른 수건. 복면을 내리면 턱 밑에 뭉친다
    c = Lay()
    if bare:
        c.lock([(18, 51), (28, 56), (40, 58), (52, 54), (56, 49)], [2, 3, 3.4, 3, 2], [BLUE[0], BLUE[1], BLUE[2], BLUE[2]])
        c.band([(24, 53), (30, 55), (36, 55.8)], [0.3, 0.8, 0.3], BLUE[3], c.on)
    c.lock([(16, 56), (28, 62), (42, 63), (57, 57)], [3, 4.4, 4.4, 3], [BLUE[0], BLUE[1], BLUE[2], BLUE[2]], [], BLUE[0])
    c.band([(21, 57.5), (28, 59.5), (37, 60.5)], [0.3, 0.9, 0.3], BLUE[3], c.on)
    c.band([(26, 63), (36, 65), (48, 63)], [0.3, 0.8, 0.3], BLUE[0], c.on)
    art.put(c.rim())
    return art


# ---------------------------------------------------------------- 전사

WAR_LG = {**FACE, "i": FOX[0], "L": BLUE[4]}
WAR_EYES: dict[str, tuple[Rows, Rows]] = {
    "normal": ([
        "..kkkkkkk..",
        ".kkkkkkkkk.",
        "kkwwkkkwwkk",
        "..wkwwkkw..",
        "..wkwkkkw..",
        "..vwkikwv..",
        "...bbbbb...",
    ], [
        "..kkkkkk.",
        ".kkkkkkkk",
        "kwwkkkwkk",
        ".wkwwkkw.",
        ".wkwkkkw.",
        ".vwkikwv.",
        "..bbbbb..",
    ]),
    "smile": ([
        "...........",
        "...kkkkk...",
        ".kkkkkkkkk.",
        "kkkwwkkkkkk",
        "kk.kwkkk.kk",
        "..bbbbbbb..",
        "...........",
    ], [
        ".........",
        "..kkkkk..",
        ".kkkkkkk.",
        "kkkwwkkkk",
        "kk.wkkk.k",
        "..bbbbbb.",
        ".........",
    ]),
    "laugh": ([
        "...........",
        "....kkkk...",
        "..kkkkkkkk.",
        ".kkkbbbkkkk",
        "kkkb....kkk",
        "kk.......kk",
        "...........",
    ], [
        ".........",
        "...kkk...",
        ".kkkkkkk.",
        "kkkbbbkkk",
        "kkb...bkk",
        "kk.....kk",
        ".........",
    ]),
    "surprise": ([
        "...kkkkkk..",
        ".kkkkkkkkk.",
        "kkvvvvvvvkk",
        "..wwkkkwww.",
        "..wkwwkkww.",
        "..wkwkkkww.",
        "..wwkkkwww.",
        "...vwwwwv..",
        "....kkkk...",
    ], [
        "..kkkkk..",
        ".kkkkkkk.",
        "kkvvvvvkk",
        ".wwkkkww.",
        ".wkwwkkw.",
        ".wkwkkkw.",
        ".wwkkkww.",
        "..vwwwv..",
        "...kkk...",
    ]),
    "sad": ([
        ".......kk..",
        "....kkkkkk.",
        "..kkkkkkkkk",
        "kkkkkkkkwwk",
        "kkkwwkkkww.",
        "..LkwkkkwL.",
        "..LLkiikLL.",
        "...bbbbbb..",
    ], [
        "..kk.....",
        ".kkkkkk..",
        "kkkkkkkk.",
        "kwkkkkkkk",
        ".wkwwkkwk",
        ".Lkwkkkw.",
        ".LLkiLLL.",
        "..bbbbb..",
    ]),
    "angry": ([
        "kk.........",
        "kkkkk......",
        ".kkkkkkkk..",
        "..wkwkkkkkk",
        "..wkkkkwkk.",
        "...vkkkvv..",
        "...kkkkkk..",
    ], [
        ".......kk",
        ".....kkkk",
        "..kkkkkk.",
        "kkkkwkkw.",
        ".kkkkkww.",
        "..vkkkv..",
        "..kkkkk..",
    ]),
}
WAR_MOUTH: dict[str, tuple[int, int, Rows]] = {
    "normal": (36, 48, ["a..........k", "kk........kk", ".akkkkkkkka.", "....bbbb...."]),
    "smile": (36, 48, ["k...........k", "kkkkkkkkkkkkk", ".kwwwvwwvwwk.", "..kwwvwwvwk..", "...kkkkkkk..."]),
    "laugh": (36, 46, ["kkkkkkkkkkkkk", "kwwwvwwvwwwwk", "kvwwvwwvwwvmk", ".kmmmmmmmmmk.", ".kmmTTTTTmmk.", "..kmTTTTTmk..", "...kkkkkkk..."]),
    "surprise": (39, 47, ["..kkkk..", ".kmmmmk.", "kmmmmmmk", "kmmTTmmk", ".kmTTmk.", "..kkkk.."]),
    "sad": (37, 49, ["...kkkkk...", ".kk.....kk.", "k..bbbbb..k"]),
    "angry": (36, 47, [".kkkkkkkkkk.", "kwwwkwwkwwwk", "kwwwkwwkwwwk", "kkkkkkkkkkkk", "kvwwkwwkwwvk", ".kkkkkkkkkk."]),
}
WAR_BROWS = {
    "normal": ([(24, 32.8), (30, 31.3), (37, 32.6)], [(44, 32.6), (50, 31.3), (55, 32.8)]),
    "smile": ([(24, 32.6), (30, 30), (37, 31.6)], [(44, 31.6), (50, 30), (55, 32.6)]),
    "laugh": ([(24, 32.8), (30, 30.6), (37, 32.4)], [(44, 32.4), (50, 30.6), (55, 32.8)]),
    "surprise": ([(24, 32.4), (30, 30.7), (37, 31.6)], [(44, 31.6), (50, 30.7), (55, 32.4)]),
    "sad": ([(23.5, 35), (30, 33), (37, 29.6)], [(44, 29.6), (50, 33), (55.5, 35)]),
    "angry": ([(23.5, 30), (30, 33), (38, 37.5)], [(43.5, 37.5), (50, 33), (56, 30)]),
}


def pauldron(cx: float, cy: float, rx: float, far: bool) -> Lay:
    """찰갑을 단으로 겹친 어깨 보호대"""
    p = Lay()
    ramp = LACQ[0:4] if far else LACQ[1:5]
    m = ((XX + 0.5 - cx) / rx) ** 2 + ((YY + 0.5 - cy) / 13) ** 2 <= 1
    shade(p, m, (cx, cy), (rx, 13), ramp, (-0.05, 0.42, 0.78))
    for k in (4.5, 9.5):
        y = cy - 13 + k
        p.band([(cx - rx - 1, y + 3), (cx, y), (cx + rx + 1, y + 3)], [0.8, 0.8, 0.8], ramp[0], p.on)
        p.band([(cx - rx * 0.7, y + 3), (cx - 1, y + 1.4)], [0.5, 0.5], ramp[3], p.on)
    y = cy + 1.5
    p.band([(cx - rx - 1, y + 3), (cx, y), (cx + rx + 1, y + 3)], [1.4, 1.4, 1.4], BRASS[1], p.on)
    p.band([(cx - rx, y + 2), (cx, y - 1)], [0.6, 0.6], BRASS[2 if far else 3], p.on)
    return p.rim()


def warrior(mood: str) -> Lay:
    dy = NOD[mood]
    art = Lay()
    # 갑옷 몸통
    b = Lay()
    b.blob([(10, 78), (12, 66), (24, 61), (50, 61), (62, 66), (64, 78)], LACQ[2])
    b.inn([(44, 60), (66, 64), (66, 78), (46, 78)], LACQ[1])
    for y in (64, 69):
        b.band([(10, y), (38, y + 3), (64, y)], [0.5, 0.5, 0.5], LACQ[0], b.on)
        b.band([(12, y + 1), (30, y + 3.6)], [0.5, 0.5], LACQ[3], b.on)
    for k in range(16, 62, 5):
        b.band([(k, 62), (k, 74)], [0.5, 0.5], LACQ[0], b.on)
    art.put(b.rim())
    # 목과 속깃
    nk = Lay().blob([(29, 48), (50, 48), (50, 62), (40, 68), (29, 62)], SKIN[1])
    art.put(nk)
    c = Lay()
    c.lock([(23, 57), (31, 64), (41, 67)], [2.4, 3, 2.4], IVORY, [], INK)
    c.lock([(57, 57), (50, 64), (39, 68)], [2.4, 3, 2.6], [IVORY[0], IVORY[1], IVORY[2], IVORY[3]], [], INK)
    art.put(c.rim())
    art.put(pauldron(13.5, 69, 12, False)).put(pauldron(60.5, 70, 9.5, True))
    # 투구 술
    f = Lay()
    f.lock([(39, 6.5), (28, 4.5), (16, 7), (7.5, 15), (4.5, 28)], [1.2, 2.4, 4.2, 4, 0.5], RED, [0.36, 0.12])
    f.band([(34, 6.5), (24, 6), (14, 11.5), (7.5, 21)], [0.3, 0.6, 0.7, 0.3], RED[0], f.on)
    f.rim()
    # 얼굴
    face = Lay()
    face.blob([(20, 26), (38, 20), (55, 26), (57, 36), (56, 45), (52, 52), (45.5, 57), (36.5, 57), (27.5, 52.5), (21, 44)], SKIN[3])
    face.inn([(55, 20), (59, 36), (56, 50), (46, 60), (36, 59), (26, 52), (24, 46), (31, 49), (37, 47), (46, 47), (52, 47), (54, 38)], SKIN[2])
    face.inn([(18, 18), (59, 18), (59, 29), (46, 30), (36, 30), (27, 31), (25, 40), (25, 48), (18, 44)], SKIN[2])
    near, far = WAR_EYES[mood]
    eyes(face, 35, (26, near), (45, far), WAR_LG)
    face.map(39, 38, ["...cc.", "...cb.", "..ddcb", ".dedcb", ".cddcb", ".bcccb", "..bbb."], FACE)
    # 수염 자국
    beard = area([(26, 47), (33, 50), (36, 46.5), (47, 46.5), (50, 49), (55, 46), (54, 54), (45, 60), (36, 60), (27, 54)]) & face.on
    face.fill(beard, SKIN[2])
    face.fill(beard & (YY % 2 == 0) & ((XX + YY) % 4 == 0), SKIN[1])
    face.inn([(28, 53), (36, 56), (45, 56), (53, 51), (52, 56), (45, 61), (34, 61)], SKIN[1])
    if mood in ("smile", "laugh"):
        face.map(27, 42, [".rrrr", "rrrr."], FACE)
        face.map(50, 42, [".rrr", "rrr."], FACE)
        face.line([(35.5, 45), (34.5, 48)], SKIN[1])
        face.dots([(24, 37), (23, 36), (24, 39), (23, 40)], SKIN[1])
    face.map(*WAR_MOUTH[mood], FACE)
    f.put(face.rim())
    # 볼 가리개
    for pts, far_side in (([(12, 23), (22, 24), (24, 38), (27, 50), (24, 56), (16, 53), (12, 42)], False), ([(55, 23), (61, 23), (60.5, 42), (57, 51), (54.5, 50), (56.5, 40)], True)):
        g = Lay().blob(pts, STEEL[1] if far_side else STEEL[2])
        if not far_side:
            g.inn([(11, 22), (16, 22), (16, 42), (19, 54), (14, 54), (11, 42)], STEEL[3])
            g.inn([(20, 22), (25, 24), (26, 40), (29, 50), (26, 57), (22, 56), (23, 48)], STEEL[1])
            for y in (35, 43):
                g.band([(11, y), (27, y + 1.5)], [0.6, 0.6], STEEL[0], g.on)
                g.band([(12, y + 1.4), (19, y + 2)], [0.5, 0.5], STEEL[4], g.on)
            g.dots([(17, 31), (18, 31), (17, 32)], BRASS[3])
            g.dots([(18, 32)], BRASS[1])
        f.put(g.rim())
    # 투구
    h = Lay()
    dome = area([(13, 25, 1), (13, 17), (19, 9), (31, 5), (42, 4.8), (52, 8.5), (58.5, 17), (59, 25, 1)])
    shade(h, dome, (36.5, 28), (25, 24), STEEL, (0.02, 0.3, 0.62, 0.86))
    for pts in ([(38, 5), (28, 11), (24, 28)], [(40, 5), (43, 13), (43, 28)], [(43, 5), (53, 12), (55.5, 28)]):
        if pts[-1][0] < 50:
            h.line([(x + 1, y) for x, y in pts], STEEL[4], h.on)
        h.line(pts, STEEL[1] if pts[-1][0] < 50 else STEEL[0], h.on)
    h.rim()
    band = Lay()
    band.blob([(11, 20, 1), (30, 22.8), (46, 22.8), (61, 20, 1), (61, 24.6, 1), (46, 27.4), (30, 27.4), (11, 24.6, 1)], BRASS[1])
    band.band([(11, 21.4), (30, 24.1), (44, 24.1), (54, 22.7)], [0.8, 0.9, 0.8, 0.4], BRASS[2], band.on)
    band.band([(12, 21), (28, 23.5)], [0.5, 0.5], BRASS[3], band.on)
    band.band([(30, 27.2), (46, 27.2), (63, 24.2)], [0.5, 0.6, 0.8], BRASS[0], band.on)
    for x, y in ((17, 22), (30, 24), (52, 23)):
        band.dots([(x, y)], BRASS[3])
        band.dots([(x + 1, y + 1), (x, y + 1), (x + 1, y)], BRASS[0])
    h.put(band.rim())
    knob = Lay().map(38, 2, [".zz.", "zyyx", "yyxx", "zyyx"], {"z": BRASS[3], "y": BRASS[2], "x": BRASS[1]})
    h.put(knob.rim())
    f.put(h)
    near, far = WAR_BROWS[mood]
    brows(f, [(near, [0.8, 1.5, 1.4]), (far, [1.4, 1.5, 0.7])], HAIR[0])
    return art.put(f, 0, dy)


PAINT: dict[str, Callable[[str], Lay]] = {"warrior": warrior, "rogue": rogue, "mage": mage, "taoist": taoist}


# 놀란 얼굴의 땀방울 자리(왼쪽 위 좌표)
DROP = {"warrior": (62, 27), "rogue": (60, 23), "mage": (60, 18), "taoist": (59, 24)}


def portrait(who: str, mood: str) -> Cv:
    art = PAINT[who](mood).tidy()
    if mood == "surprise":
        drop(art, *DROP[who])
    return art.cv()


def check(im: Image.Image, who: str) -> None:
    """크기, 공용 색, 반투명, 잘림 검사"""
    assert im.size == (N * len(MOODS), N), f"{who}: 크기 {im.size}"
    bad = off_palette(im)
    assert not bad, f"{who}: 공용 색에 없는 색 {bad}"
    a = np.array(im)
    assert set(np.unique(a[:, :, 3])) <= {0, 255}, f"{who}: 반투명 픽셀"
    ink = np.array(rgba(INK))
    for k, mood in enumerate(MOODS):
        f = a[:, k * N:(k + 1) * N]
        # 아래쪽만 화면 밖으로 이어진다. 나머지 세 변에 색이 닿으면 외곽선이 잘린 것이다
        for side in (f[0], f[:, 0], f[:, -1]):
            cut = (side[:, 3] == 255) & (side != ink).any(axis=1)
            assert not cut.any(), f"{who}/{mood}: 가장자리에서 {int(cut.sum())}점 잘림"


def look(im: Image.Image, folder: Path, who: str) -> None:
    """6배는 세 칸씩 두 줄, 1.5배는 한 줄"""
    two = Image.new("RGBA", (N * 3, N * 2), (0, 0, 0, 0))
    two.paste(im.crop((0, 0, N * 3, N)), (0, 0))
    two.paste(im.crop((N * 3, 0, N * 6, N)), (0, N))
    preview(two, folder / f"{who}_6x.png", 6, "#4c5c2c", (N, N))
    small = Image.new("RGBA", im.size, rgba("#182038"))
    small.alpha_composite(im)
    small.resize((N * 9, N * 3 // 2), Image.Resampling.NEAREST).convert("RGB").save(folder / f"{who}_1x.png")


def main() -> None:
    folder = Path(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1] == "--preview" else None
    for who in PAINT:
        im = sheet([[portrait(who, m) for m in MOODS]], N, N)
        check(im, who)
        save(im, f"face_{who}.png")
        if folder:
            look(im, folder, who)
    names = {who: MOODS for who in PAINT}
    (SHEETS / "faces_heroes.json").write_text(json.dumps(names, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
