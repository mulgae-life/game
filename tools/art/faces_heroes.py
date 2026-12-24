"""네 주인공의 대화창 얼굴.

실행: python3 tools/art/faces_heroes.py [--preview 폴더]
결과: public/assets/face_{warrior,rogue,mage,taoist}{,2,3}.png (72x72 여섯 칸), faces_heroes.json
- 2와 3은 승급한 옷이다. 얼굴은 그대로 두고 쓰개와 옷만 갈아입힌다. 색과 장식은 costumes.py를 따른다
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
TIERS = {1: "", 2: "2", 3: "3"}  # 승급 단계와 파일 이름 끝

Pts = Sequence[Sequence[float]]
Mask = np.ndarray

SKIN, HAIR, STEEL, LACQ = PAL["skin"], PAL["hair"], PAL["steel"], PAL["lacquer"]
BRASS, RED, BLUE, TEAL = PAL["brass"], PAL["red"], PAL["blue"], PAL["teal"]
IVORY, PURPLE, FOX, ROSE = PAL["ivory"], PAL["purple"], PAL["fox"], PAL["rose"]
NIGHT, VOID, FIRE, DIRT = PAL["night"], PAL["void"], PAL["fire"], PAL["dirt"]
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


def scatter(lay: Lay, clip: Mask, rows: Rows, lg: dict[str, str], o: tuple[int, int], gap: tuple[int, int]) -> None:
    """옷감 무늬를 엇갈려 놓는다"""
    for r in range(-1, N // gap[1] + 1):
        for c in range(-1, N // gap[0] + 1):
            lay.map(o[0] + c * gap[0] + (r % 2) * gap[0] // 2, o[1] + r * gap[1], rows, lg, clip)


# ---------------------------------------------------------------- 주술사

# robe는 깊은 그늘·그늘·바탕·밝음, collar는 깃 바탕과 양쪽 테두리
MAGE_WEAR = {
    1: dict(robe=[PURPLE[0], PURPLE[1], PURPLE[2], PURPLE[2]], collar=[PURPLE[0], IVORY[2], IVORY[3]], ribbon=RED),
    2: dict(robe=[BLUE[0], BLUE[0], BLUE[1], BLUE[2]], collar=[BRASS[2], BRASS[1], BRASS[3]], ribbon=RED,
            cape=[BLUE[1], BLUE[2], BLUE[3], BLUE[4]]),
    3: dict(robe=[RED[0], RED[0], RED[1], RED[2]], collar=[BRASS[2], BRASS[1], BRASS[3]], ribbon=BRASS,
            cape=[RED[0], RED[1], RED[2], RED[3]]),
}
STAR = ([".s.", "sWs", ".s."], {"s": BRASS[2], "W": BRASS[3]})
SPECK = (["s"], {"s": BLUE[4]})
THREAD = (["z.z", ".Z.", "z.z"], {"z": BRASS[2], "Z": BRASS[3]})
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


def mage_body(tier: int) -> Lay:
    st = MAGE_WEAR[tier]
    deep, dark, base, lit = st["robe"]
    body = Lay()
    if tier == 3:  # 목 뒤로 선 깃
        body.blob([(46, 66), (50, 57), (57, 51), (64.5, 45.5, 1), (67, 53), (64, 66)], RED[1])
        for x, y in ((59, 51), (63, 53)):
            body.band([(54, 64), (x, y)], [1, 0.8], RED[0], body.on)
        body.band([(50, 56), (57, 50.6), (65, 45)], [1.3, 1.3, 1.3], BRASS[2], body.on)
        body.band([(50, 55.4), (57, 50), (64, 45)], [0.6, 0.6, 0.6], BRASS[3], body.on)
        body.band([(65, 45), (67, 53), (64, 66)], [1.2, 1.2, 1.2], BRASS[1], body.on)
        body.rim()
    robe = Lay()
    robe.blob([(12, 78), (13, 67), (17, 61), (26, 57), (36, 55), (47, 57), (57, 60), (64, 65), (67, 78)], base)
    robe.inn([(52, 58), (66, 64), (70, 78), (52, 78), (56, 68)], dark)
    robe.band([(24, 74), (25, 68), (27, 64)], [1, 0.8, 0.4], dark if tier == 1 else lit)
    robe.band([(60, 73), (58, 68), (54, 63)], [1, 0.8, 0.4], deep)
    if tier == 2:
        scatter(robe, robe.on, *SPECK, (2, 1), (6, 5))
        scatter(robe, robe.on, *STAR, (1, 3), (13, 8))
    elif tier == 3:
        scatter(robe, robe.on, *THREAD, (2, 2), (7, 5))
    body.put(robe)
    if tier > 1:
        body.put(mage_cape(tier))
    nk = Lay()
    nk.blob([(31, 44), (47, 44), (46, 55), (50, 59), (41, 69), (35, 65), (28, 59), (32, 54)], SKIN[2])
    nk.inn([(31, 44), (48, 44), (46, 56), (40, 58), (33, 54)], SKIN[1])
    body.put(nk)
    band, near, far = st["collar"]
    if tier > 1:  # 밝은 깃은 옷과 목 사이에 선을 둔다
        body.band([(28, 57), (33, 65), (42, 74)], [3.2, 3.6, 3.8], INK)
        body.band([(50, 57), (45, 65), (34, 76)], [3.2, 3.8, 4.2], INK)
    body.band([(28, 57), (33, 65), (42, 74)], [2.4, 2.8, 3], band)
    body.band([(50, 57), (45, 65), (34, 76)], [2.4, 3, 3.4], band)
    body.band([(47.5, 58), (43, 65), (32.5, 75)], [0.6, 0.6, 0.6], far)
    body.band([(30, 57), (34, 63), (39, 68)], [0.6, 0.6, 0.6], near)
    return body.rim()


def mage_cape(tier: int) -> Lay:
    """어깨를 덮는 짧은 덧옷. 단 아래로 금술이 달린다"""
    ramp = MAGE_WEAR[tier]["cape"]
    c = Lay()
    for x in range(53, 70, 3):
        c.band([(x, 68), (x, 72)], [0.6, 0.6], BRASS[1])
    m = area([(50, 57), (57, 59.5), (65, 64), (69, 71, 1), (61, 69.5), (52, 70, 1), (52, 63)])
    c.fill(m, ramp[2])
    c.inn([(62, 60), (72, 66), (72, 74), (60, 72), (63, 67)], ramp[1])
    c.band([(54, 60), (59, 62.5), (63, 66)], [0.5, 0.9, 0.4], ramp[3], m)
    c.band([(51, 69.3), (61, 68.8), (69, 70.4)], [1.1, 1.1, 1.1], BRASS[2], c.on)
    c.band([(51, 68.6), (59, 68.2)], [0.5, 0.5], BRASS[3], c.on)
    return c.rim()


def mage_braid(ribbon: Sequence[str]) -> Lay:
    """어깨로 내려온 땋은 머리와 댕기"""
    b = Lay()
    for k, y in enumerate((58, 62, 66, 70, 74)):
        g = 1 if k % 2 else -1
        b.lock([(17 + g * 5, y - 3), (17 + g * 3, y + 1), (17 - g * 2, y + 4)], [1.4, 3, 1.4], HAIR, [0.4, 0.2], INK)
    b.rim()
    # 늘어진 자락
    b.blob([(14, 54), (9, 60), (3, 65), (4, 68), (7, 67), (9, 70), (15, 62), (18, 55)], ribbon[1])
    b.inn([(14, 54), (9, 60), (3, 65), (6, 65), (13, 59)], ribbon[2])
    bow = Lay()
    bow.blob([(16, 53), (11, 46), (5, 45), (3.5, 51), (6, 57), (12, 56.5)], ribbon[1])
    bow.blob([(17, 53), (20, 47), (26, 46), (27, 51), (25, 57), (20, 57)], ribbon[1])
    bow.inn([(14, 52), (11, 46), (5, 45), (3.5, 50), (9, 49.5)], ribbon[2])
    bow.inn([(19, 51), (21, 47), (26, 46), (26, 49), (22, 49)], ribbon[2])
    bow.dots([(6, 47), (7, 46), (8, 46), (22, 47), (23, 47)], ribbon[3])
    bow.line([(9, 53), (14, 53)], ribbon[0])
    bow.line([(20, 53), (24, 52)], ribbon[0])
    bow.blob([(14, 50), (18.5, 50), (19.5, 56), (14, 57)], ribbon[2])
    bow.dots([(15, 51), (16, 51), (15, 52)], ribbon[3])
    bow.line([(18, 51), (18, 56)], ribbon[0])
    b.rim()
    return b.put(bow.rim())


def star_pin() -> Lay:
    """2벌: 옆머리에 꽂은 별 머리핀"""
    p = Lay().map(21, 11, [
        "....Z....",
        "....Z....",
        "...ZWy...",
        "..ZWWWy..",
        "ZZWWWWWyy",
        "..zWWWy..",
        "...zWy...",
        "....y....",
        "....y....",
    ], {"Z": BRASS[3], "z": BRASS[2], "y": BRASS[2], "W": WHITE})
    return p.rim()


def coronet() -> Lay:
    """3벌: 불꽃 구슬을 박은 금관"""
    c = Lay()
    tips = [(22, 6.5), (30, 4.5), (39, 1.8), (48, 4.3), (55.5, 6)]
    dips = [(26, 11), (34, 10.4), (43.6, 10.4), (51.6, 10.8)]
    top = [p for pair in zip(tips, [*dips, (57.6, 12)]) for p in pair]
    c.blob([(x, y, 1) for x, y in [(19.4, 11.5), *top, (57.2, 14), (49, 16.4), (39, 17.4), (29, 16.6), (20, 14.4)]], BRASS[2])
    for x, y in tips:  # 뿔마다 왼쪽은 밝고 오른쪽은 어둡다
        w = 3 if x == 39 else 2
        c.inn([(x - w - 1, 13, 1), (x - 0.4, y - 1, 1), (x - 0.4, 13, 1)], BRASS[3])
        c.inn([(x + 1.2, 13, 1), (x + 0.8, y + 1.4, 1), (x + w + 1, 13, 1)], BRASS[1])
    c.band([(20, 12.4), (29, 14), (39, 14.8), (49, 14), (57, 12)], [1, 1.2, 1.2, 1.2, 1], BRASS[2], c.on)
    c.band([(20, 12), (29, 13.6), (39, 14.4), (46, 13.8)], [0.4, 0.6, 0.6, 0.4], BRASS[3], c.on)
    c.band([(20, 14.4), (29, 16.4), (39, 17.2), (49, 16.2), (58, 13.6)], [0.5, 0.6, 0.6, 0.6, 0.7], BRASS[0], c.on)
    c.map(37, 7, [".kkk.", "kROSk", "kROOk", "kRRQk", "kRRQk", ".kQk.", "..k.."], {"k": BRASS[0], "R": FIRE[1], "O": FIRE[2], "S": FIRE[4], "Q": FIRE[0]})
    for x, y in ((25, 13), (32, 14), (46, 14), (53, 13)):
        c.dots([(x, y), (x + 1, y)], FIRE[2])
        c.dots([(x, y + 1), (x + 1, y + 1)], FIRE[0])
    return c.rim()


def mage(mood: str, tier: int = 1) -> Lay:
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
    if tier > 1:
        f.put(star_pin() if tier == 2 else coronet())
    near, far = MAGE_BROWS[mood]
    brows(f, [(near, [0.6, 1.1, 0.9]), (far, [0.9, 1.0, 0.5])], HAIR[0])
    dy = NOD[mood]
    return Lay().put(mage_back(), 0, dy).put(mage_body(tier)).put(f, 0, dy).put(mage_braid(MAGE_WEAR[tier]["ribbon"]))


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


# robe는 깊은 그늘·그늘·바탕·밝음, collar는 깃 바탕과 테두리, inner는 속깃 먼 쪽과 가까운 쪽
TAO_WEAR = {
    1: dict(robe=[IVORY[0], IVORY[1], IVORY[2], IVORY[3]], collar=[HAIR[0], HAIR[2]], inner=[TEAL[1], TEAL[2]]),
    2: dict(robe=[TEAL[0], TEAL[1], TEAL[2], TEAL[3]], collar=[IVORY[3], IVORY[1]], inner=[TEAL[0], TEAL[1]]),
    3: dict(robe=[STEEL[3], STEEL[4], WHITE, WHITE], collar=[BRASS[2], BRASS[3]], inner=[BLUE[2], BLUE[3]]),
}
CLOUD = ([".bbb..", "bccbb.", "bcbccb", ".bbbbb"], {"b": BLUE[4], "c": STEEL[4]})


def tao_body(tier: int) -> Lay:
    st = TAO_WEAR[tier]
    deep, dark, base, lit = st["robe"]
    b = Lay()
    b.blob([(4, 78), (6, 68), (14, 62), (26, 58), (38, 56), (48, 58), (58, 61), (65, 66), (68, 78)], base)
    b.inn([(4, 78), (6, 68), (14, 62), (28, 58), (26, 64), (17, 69), (15, 78)], lit)
    b.inn([(54, 59), (66, 65), (70, 78), (56, 78), (59, 69)], dark)
    b.band([(12, 75), (14, 70), (19, 66)], [1, 0.8, 0.4], dark)
    b.band([(23, 75), (25, 69), (28, 65)], [1, 0.8, 0.4], dark)
    b.band([(61, 74), (59, 69), (55, 65)], [1, 0.8, 0.4], deep)
    if tier == 3:
        scatter(b, b.on, *CLOUD, (3, 1), (13, 6))
    if tier > 1:
        b.rim().put(tao_cape(tier))
    nk = Lay()
    nk.blob([(31, 46), (48, 46), (47, 57), (50, 60), (42, 69), (35, 66), (28, 60), (32, 56)], SKIN[2])
    nk.inn([(31, 46), (49, 46), (47, 58), (41, 60), (33, 56)], SKIN[1])
    b.put(nk)
    b.band([(47.5, 58), (43.5, 65), (32, 78)], [1.6, 1.6, 1.6], st["inner"][1])
    b.band([(30, 58), (34, 64), (39, 69)], [1.4, 1.4, 1.4], st["inner"][0])
    if tier > 1:  # 밝은 깃은 옷과 목 사이에 선을 둔다
        b.band([(27.5, 58), (32.5, 66), (42, 76)], [3.4, 3.8, 3.8], INK)
        b.band([(51, 58), (46.5, 66), (36, 79)], [3.4, 4, 4.4], INK)
    b.band([(27.5, 58), (32.5, 66), (42, 76)], [2.6, 3, 3], st["collar"][0])
    b.band([(51, 58), (46.5, 66), (36, 79)], [2.6, 3.2, 3.6], st["collar"][0])
    b.band([(50.5, 58), (46, 66), (35, 79)], [0.5, 0.6, 0.6], st["collar"][1])
    b.band([(26, 59), (31, 67), (40, 77)], [0.5, 0.6, 0.6], st["collar"][1])
    return b.rim()


def tao_cape(tier: int) -> Lay:
    """어깨 덧옷. 2벌은 짙은 청록에 흰 단, 3벌은 흰 바탕에 금단"""
    c = Lay()
    dark, base, lit = (TEAL[0], TEAL[0], TEAL[1]) if tier == 2 else (STEEL[4], WHITE, WHITE)
    trim = [IVORY[1], IVORY[2], IVORY[3]] if tier == 2 else BRASS[1:]
    c.blob([(2, 70, 1), (6, 65), (14, 61), (28, 57), (31, 64), (24, 67), (12, 69)], base)
    c.blob([(48, 57), (58, 60), (66, 65), (70, 71, 1), (60, 68), (48, 66)], base)
    c.inn([(4, 68), (14, 61), (28, 57), (22, 62), (10, 67)], lit)
    c.inn([(60, 58), (72, 66), (72, 74), (60, 70), (62, 66)], dark)
    hems = ([(1, 70), (12, 68.4), (24, 66.4), (32, 62.5)], [(46, 65.4), (60, 67.4), (71, 71)])
    for pts in hems:
        c.band(pts, [1.3, 1.3, 1.3], trim[1], c.on)
        c.band([(x, y - 0.8) for x, y in pts], [0.5, 0.5, 0.5], trim[2], c.on)
    if tier == 3:
        for x, y in ((15, 62), (55, 62)):
            c.map(x, y, *CLOUD, c.on)
        c.rim()
        for pts in ([(24, 57), (15, 64), (9, 76)], [(52, 57), (60, 64), (65, 76)]):  # 어깨에 걸친 비단 띠
            c.put(Lay().lock(pts, [1.6, 2, 2.2], [BLUE[2], BLUE[3], BLUE[4], STEEL[4]]).rim())
        return c
    return c.rim()


def tao_ribbons() -> Lay:
    """2벌: 관 뒤에서 흘러내리는 두 가닥 끈. 끝은 청록"""
    r = Lay()
    for pts in ([(20, 19), (12, 20), (6, 27), (3.5, 38)], [(20, 21), (14, 24), (10.5, 33), (9, 47)]):
        part = Lay().lock(pts, [1.6, 2, 2.2, 2.4], [IVORY[1], IVORY[2], IVORY[3], IVORY[3]])
        m, t, s = along(pts, [1.6, 2, 2.2, 2.4])
        part.fill(m & (t > 0.62), TEAL[2])
        part.fill(m & (t > 0.62) & (s < -0.3), TEAL[1])
        part.fill(m & (t > 0.62) & (s > 0.5), TEAL[3])
        r.put(part.rim())
    return r


def tao_feathers() -> Lay:
    """3벌: 관 옆에 꽂은 끝이 검은 학 깃 둘"""
    r = Lay()
    for pts in ([(21, 15), (14, 14.6), (8, 17), (2.5, 22.5)], [(22, 11), (16, 8.6), (10.5, 5.4), (4, 3)]):
        w = [1.4, 2.8, 3.2, 0.8]
        m, t, s = along(pts, w)
        part = Lay().fill(m, WHITE)
        part.fill(m & (s < -0.4), STEEL[3])
        part.fill(m & (abs(s) < 0.16) & (t < 0.7), STEEL[4])
        part.fill(m & (t > 0.7), HAIR[0])
        part.fill(m & (t > 0.7) & (s > 0.2), HAIR[2])
        r.put(part.rim())
    return r


def tao_streamer() -> Lay:
    """3벌: 어깨 뒤로 부푼 푸른 비단 띠. 끝이 제비꼬리로 갈라진다"""
    r = Lay()
    # 비틀려 뒷면이 보이는 위쪽
    r.band([(9.5, 41), (10, 34)], [2.4, 0.5], BLUE[2])
    r.band([(8.5, 41), (3, 36)], [2.4, 0.5], BLUE[2])
    r.lock([(4, 53), (9.5, 47.5), (9, 40)], [1, 3, 3], BLUE[1:5])
    r.rim()
    r.lock([(18, 67), (9, 63.5), (4.5, 57), (5, 50.5)], [3, 3.6, 2.8, 0.6], [BLUE[2], BLUE[3], BLUE[4], STEEL[4]], [0.42, 0.08])
    return r.rim()


# 관의 구슬. 2벌은 청록 구슬, 3벌은 붉은 구슬을 문 금불꽃
TAO_GEM: dict[int, tuple[tuple[int, int], Rows]] = {
    1: ((38, 20), [".zzy.", "zeJjy", "zJjjy", "yjiix", ".yyx."]),
    2: ((37, 12), ["....e....", "...eJe...", "..eJJJj..", ".ewwJJjj.", "eJwJJJjji", ".jJJJjji.", "..jJjji..", "...jji...", "....i...."]),
    3: ((36, 8), [
        ".....Z.....",
        ".....Z.....",
        "....ZZY....",
        "Z...ZrY...Y",
        "ZY.ZZrqY.Yy",
        "ZYZZorRqYYy",
        ".ZYZrrRqYy.",
        ".ZYYZRqyYy.",
        "..ZYYYYyy..",
        "...yyyyx...",
    ]),
}


def taoist(mood: str, tier: int = 1) -> Lay:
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
    strap, shine = (dark[1], dark[3]) if tier < 3 else (BRASS[2], BRASS[3])
    belt.blob([(16, 18.5, 1), (30, 20.4), (46, 20.4), (57.8, 18.5, 1), (57.8, 22, 1), (46, 23.9), (30, 23.9), (16, 22, 1)], strap)
    belt.band([(17, 19.8), (30, 21.7), (46, 21.7), (54, 20.6)], [0.5, 0.7, 0.6, 0.4], shine, belt.on)
    if tier == 3:
        belt.band([(16, 21.8), (30, 23.6), (46, 23.6), (60, 21.2)], [0.5, 0.5, 0.7, 1.1], BRASS[1], belt.on)
    hat.put(belt.rim())
    lg = {"Z": BRASS[3], "z": BRASS[3], "Y": BRASS[2], "y": BRASS[1], "x": BRASS[0], "w": WHITE, "e": TEAL[3], "J": TEAL[2], "j": TEAL[1],
          "i": TEAL[0], "R": RED[1], "r": RED[2], "o": RED[3], "q": RED[0]}
    at, rows = TAO_GEM[tier]
    hat.put(Lay().map(*at, rows, lg).rim())
    f.put(hat)
    near, far = TAO_BROWS[mood]
    brows(f, [(near, [0.7, 1.3, 1.1]), (far, [1.1, 1.1, 0.6])], HAIR[0])
    dy = NOD[mood]
    art = Lay()
    if tier == 2:
        art.put(tao_ribbons(), 0, dy)
    elif tier == 3:
        art.put(tao_streamer()).put(tao_feathers(), 0, dy)
    return art.put(tao_body(tier)).put(f, 0, dy)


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


# hood와 mask는 그늘·바탕·밝음·윤기, coat는 그늘·바탕·밝음, strap은 어깨끈
ROG_WEAR = {
    1: dict(hood=BLUE[0:4], mask=BLUE[0:4], coat=HAIR[0:3], strap=[DIRT[1], DIRT[3]]),
    2: dict(hood=NIGHT[1:5], mask=BLUE[1:5], coat=NIGHT[1:4], strap=[STEEL[1], STEEL[3]]),
    3: dict(hood=[VOID[1], PURPLE[0], PURPLE[1], PURPLE[2]], mask=PURPLE[1:5], coat=[VOID[1], PURPLE[0], PURPLE[1]], strap=[PURPLE[2], PURPLE[3]]),
}


def rogue_pad(cx: float, far: bool) -> Lay:
    """2벌: 끝이 솟은 은빛 견갑"""
    p = Lay()
    ramp = STEEL[0:4] if far else STEEL[1:5]
    m = ((XX + 0.5 - cx) / 10) ** 2 + ((YY + 0.5 - 73) / 10) ** 2 <= 1
    shade(p, m, (cx, 73), (10, 10), ramp, (-0.05, 0.35, 0.7))
    for y in (66.5, 71):
        p.band([(cx - 11, y + 2.4), (cx, y), (cx + 11, y + 2.4)], [0.9, 0.9, 0.9], BLUE[0] if far else BLUE[1], p.on)
    return p.rim()


def rogue_cloak() -> Lay:
    """3벌: 어깨에 걸친 해진 망토"""
    c = Lay()
    for pts, base, lit in (([(27, 60), (14, 61), (5, 68), (3, 78), (12, 74, 1), (14, 79, 1), (19, 70, 1), (23, 73, 1), (26, 66, 1)], PURPLE[1], PURPLE[2]),
                           ([(47, 60), (58, 61), (66, 66), (69, 78), (62, 74, 1), (60, 79, 1), (56, 70, 1), (52, 73, 1), (49, 66, 1)], PURPLE[0], PURPLE[1])):
        c.blob(pts, base)
        c.band([(x, y + 1.6) for x, y, *_ in pts[:4]], [0.9, 0.9, 0.9, 0.9], lit, c.on)
    c.band([(24, 62.8), (14, 64), (8, 70)], [0.4, 0.6, 0.4], PURPLE[3], c.on)
    return c.rim()


def brow_plate() -> Lay:
    """2벌: 이마에 댄 쇠판과 묶은 끈"""
    p = Lay()
    p.band([(17, 17.6), (28, 20.2), (40, 20.6), (50, 19.8), (58, 17.2)], [1.2, 1.2, 1.2, 1.2, 1.2], BLUE[2])
    p.rim()
    m = Lay()
    m.blob([(28, 16.8, 1), (41, 15.6, 1), (53, 16, 1), (52, 21.6, 1), (41, 24.2, 1), (29, 22.8, 1)], STEEL[3])
    m.inn([(43, 14, 1), (56, 14, 1), (56, 26, 1), (41, 26, 1)], STEEL[2])
    m.band([(28, 17.4), (41, 16.4)], [0.6, 0.6], WHITE, m.on)
    m.band([(29, 18.4), (39, 17.8), (36, 20.5)], [0.6, 1, 0.4], STEEL[4], m.on)
    m.band([(29, 22), (41, 23.6), (53, 21)], [0.6, 0.6, 0.6], STEEL[1], m.on)
    m.line([(41, 16), (41, 23)], STEEL[1])
    for x in (30, 50):
        m.dots([(x, 20)], BRASS[3])
        m.dots([(x + 1, 20), (x, 21)], BRASS[1])
    return p.put(m.rim())


def brow_star() -> Lay:
    """3벌: 이마의 별"""
    p = Lay()
    p.band([(17, 17.6), (28, 20.4), (40, 21), (50, 20), (58, 17.4)], [0.9, 1.1, 1.2, 1.1, 0.9], PURPLE[3])
    p.band([(17, 18.6), (28, 21.4), (40, 22), (50, 21), (58, 18.4)], [0.5, 0.5, 0.5, 0.5, 0.5], PURPLE[2], p.on)
    p.rim()
    star = Lay().map(36, 14, [
        ".....e.....",
        ".....e.....",
        "....eWp....",
        "....eWp....",
        "..eeWWWpp..",
        "eeWWWWWWWpp",
        "..ppWWWpp..",
        "....pWp....",
        "....pWp....",
        ".....p.....",
    ], {"e": PURPLE[4], "p": PURPLE[3], "W": WHITE})
    return p.put(star.rim())


def rogue(mood: str, tier: int = 1) -> Lay:
    st = ROG_WEAR[tier]
    hood, mask, coat = st["hood"], st["mask"], st["coat"]
    bare = mood in ("smile", "laugh")
    dy = NOD[mood]
    art = Lay()
    # 뒤로 날리는 목수건
    tail = Lay()
    tail.lock([(22, 60), (12, 55), (6, 58), (2.5, 52)], [3, 4, 3.4, 0.5], [mask[0], mask[1], mask[2], mask[3]], [0.3, 0.1])
    tail.lock([(22, 62), (13, 61), (7, 66), (2, 64)], [3, 3.6, 3, 0.5], [mask[0], mask[0], mask[1], mask[2]], [0.3, 0.1], mask[0])
    art.put(tail.rim())
    # 웃옷과 가죽끈
    b = Lay()
    b.blob([(7, 78), (9, 69), (16, 63), (28, 59), (48, 59), (58, 62), (64, 67), (66, 78)], coat[1])
    b.inn([(7, 78), (9, 69), (16, 63), (28, 60), (18, 66), (13, 72), (12, 78)], coat[2])
    b.inn([(55, 61), (68, 68), (68, 78), (54, 78), (58, 70)], coat[0])
    b.band([(23, 76), (24, 70)], [0.9, 0.5], coat[0])
    b.band([(18, 62), (34, 69), (46, 80)], [2, 2, 2], st["strap"][0])
    b.band([(18, 61), (34, 68), (46, 79)], [0.6, 0.6, 0.6], st["strap"][1])
    art.put(b.rim())
    if tier == 3:
        art.put(rogue_cloak())
    if tier == 2:
        art.put(rogue_pad(60, True)).put(rogue_pad(13, False))
    art.blob([(24, 46), (54, 46), (52, 62), (28, 62)], mask[0])
    # 두건 뒷면
    f = Lay()
    f.blob([(17, 44), (16, 24), (22, 12), (34, 5), (47, 7), (55, 16), (57, 28), (56, 44), (50, 54), (26, 56)], hood[0])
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
        k.blob([(22, 40), (31, 42.5), (38, 41.5), (43, 38.5), (47, 41.5), (56, 40), (56, 46), (51, 52), (45, 57), (36, 57), (27, 52), (22, 46)], mask[1])
        k.inn([(22, 40), (31, 42.5), (38, 41.5), (43, 38.5), (43, 42), (36, 47), (29, 50), (22, 47)], mask[2])
        k.inn([(50, 38), (58, 38), (58, 46), (46, 58), (40, 58), (48, 50)], mask[0])
        k.band([(39, 42), (43, 40), (43.5, 43)], [0.5, 0.8, 0.5], mask[3], k.on)
        k.band([(26, 45), (33, 45.5), (40, 47)], [0.4, 0.7, 0.3], mask[1], k.on)
        k.band([(28, 50), (36, 49), (43, 46)], [0.4, 0.8, 0.3], mask[1], k.on)
        k.band([(34, 55), (41, 52), (47, 47)], [0.4, 0.8, 0.3], mask[0], k.on)
        f.put(k.rim())
    # 두건 앞면
    h = Lay()
    cap = area([(15, 46), (14, 24), (20, 10), (34, 3), (47, 5), (56, 14), (59, 28), (57.5, 44), (54, 50), (55, 40), (55.5, 23.5), (46, 23.8), (35, 23.8), (25, 23.5), (25, 42), (27, 51), (21, 54)])
    h.fill(cap, hood[1])
    h.inn([(13, 46), (13, 24), (20, 9), (33, 2), (41, 4), (28, 10), (20, 20), (18, 34), (18, 48)], hood[2])
    h.inn([(18, 18), (23, 10), (33, 5), (27, 10), (21, 17)], hood[3])
    h.inn([(49, 4), (62, 20), (60, 48), (55, 48), (56, 28), (53, 14)], hood[0])
    for pts in ([(47, 5), (38, 9), (27, 17), (18, 22)], [(52, 9), (43, 13), (33, 19)], [(20, 28), (20.5, 38), (23, 50)]):
        h.band(pts, [0.4, 0.9, 0.4], hood[0], h.on)
    h.band([(44, 5.5), (36, 8.5), (27, 14.5)], [0.3, 0.7, 0.3], hood[3], h.on)
    h.band([(15, 17.5), (28, 20.5), (46, 20.5), (59, 16.5)], [2.6, 3, 3, 2.6], hood[1], h.on)
    h.band([(14, 15), (28, 18), (46, 18), (59, 14)], [0.6, 0.6, 0.6, 0.6], INK, h.on)
    h.band([(16, 16.8), (28, 19.4), (42, 19.4)], [0.5, 0.7, 0.3], hood[3], h.on)
    h.band([(48, 23), (60, 19)], [1, 1.4], hood[0], h.on)
    f.put(h.rim())
    if tier > 1:
        f.put(brow_plate() if tier == 2 else brow_star())
    near, far = ROG_BROWS[mood]
    brows(f, [(near, [0.7, 1.3, 1.1]), (far, [1.1, 1.2, 0.6])], HAIR[0])
    art.put(f, 0, dy)
    # 목에 두른 수건. 복면을 내리면 턱 밑에 뭉친다
    c = Lay()
    if bare:
        c.lock([(18, 51), (28, 56), (40, 58), (52, 54), (56, 49)], [2, 3, 3.4, 3, 2], [mask[0], mask[1], mask[2], mask[2]])
        c.band([(24, 53), (30, 55), (36, 55.8)], [0.3, 0.8, 0.3], mask[3], c.on)
    c.lock([(16, 56), (28, 62), (42, 63), (57, 57)], [3, 4.4, 4.4, 3], [mask[0], mask[1], mask[2], mask[2]], [], mask[0])
    c.band([(21, 57.5), (28, 59.5), (37, 60.5)], [0.3, 0.9, 0.3], mask[3], c.on)
    c.band([(26, 63), (36, 65), (48, 63)], [0.3, 0.8, 0.3], mask[0], c.on)
    if tier == 3:  # 수건을 여민 별 단추
        c.put(Lay().map(39, 60, ["..e..", ".eWp.", "eWWWp", ".pWp.", "..p.."], {"e": PURPLE[4], "p": PURPLE[3], "W": WHITE}).rim())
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


# 투구 장식. 처음 옷은 꼭지, 승급한 옷은 이마판
WAR_CREST: dict[int, tuple[tuple[int, int], Rows]] = {
    1: ((38, 2), [".zz.", "zyyx", "yyxx", "zyyx"]),
    2: ((36, 20), ["....w....", "..ww443..", "ww4bb4332", "w44bb3332", "..44332..", "....2...."]),
    3: ((36, 18), ["....z....", "...zyx...", "..zoRyx..", "zzyRRryxx", "yyyRrryxx", "..yrryx..", "...yyx...", "....x...."]),
}
# flap은 마디 선·그늘·바탕·밝음·윤기, pad는 어깨 갑옷, lace는 그 이음줄, hem은 끝단
WAR_WEAR = {
    1: dict(coat=LACQ[0:4], collar=IVORY, plume=RED, dome=STEEL, band=BRASS, rivet=BRASS[3], flap=STEEL,
            pad=LACQ[1:5], far=LACQ[0:4], hem=BRASS),
    2: dict(coat=STEEL[1:5], collar=BLUE[0:4], plume=BLUE[1:5], dome=STEEL, band=BLUE[0:4], rivet=STEEL[4], flap=[BLUE[0], *BLUE[0:4]],
            pad=STEEL[1:5], far=STEEL[0:4], hem=BLUE[0:4]),
    3: dict(coat=BRASS, collar=RED, plume=FIRE[1:5], dome=[BRASS[0], *BRASS], band=RED, rivet=BRASS[3], flap=[RED[0], *RED],
            pad=BRASS, far=[BRASS[0], BRASS[0], BRASS[1], BRASS[2]], hem=RED),
}


def pauldron(cx: float, cy: float, rx: float, far: bool, tier: int) -> Lay:
    """찰갑을 단으로 겹친 어깨 보호대"""
    p = Lay()
    st = WAR_WEAR[tier]
    ramp, hem = st["far" if far else "pad"], st["hem"]
    if tier == 3:  # 바깥으로 솟은 금빛 뿔과 안쪽의 작은 깃
        side = 1 if far else -1
        for pts, w in (([(2, -9), (3.5, -13), (2.6, -16)], [2.4, 1.6, 0.4]), ([(6.4, -6), (8.8, -11), (7.4, -17.5)], [3.4, 2.2, 0.5])):
            horn = [(cx + side * x * rx / 12, cy + y) for x, y in pts]
            m, _, s = along(horn, w)
            part = Lay().fill(m, ramp[2])
            part.fill(m & (s > 0.2), ramp[3])
            part.fill(m & (s < -0.6), ramp[1])
            p.put(part.rim())
    m = ((XX + 0.5 - cx) / rx) ** 2 + ((YY + 0.5 - cy) / 13) ** 2 <= 1
    shade(p, m, (cx, cy), (rx, 13), ramp, (-0.05, 0.42, 0.78))
    for k in (4.5, 9.5):
        y = cy - 13 + k
        p.band([(cx - rx - 1, y + 3), (cx, y), (cx + rx + 1, y + 3)], [0.8, 0.8, 0.8], ramp[0] if tier != 2 else hem[1], p.on)
        p.band([(cx - rx * 0.7, y + 3), (cx - 1, y + 1.4)], [0.5, 0.5], ramp[3], p.on)
    y = cy + 1.5
    p.band([(cx - rx - 1, y + 3), (cx, y), (cx + rx + 1, y + 3)], [1.4, 1.4, 1.4], hem[1], p.on)
    p.band([(cx - rx, y + 2), (cx, y - 1)], [0.6, 0.6], hem[2 if far else 3], p.on)
    return p.rim()


def phoenix() -> Lay:
    """3벌: 투구 위에 내려앉은 봉황. 꼬리깃이 술을 대신한다"""
    b = Lay()
    # 꼬리깃
    for pts, w in (([(35, 12), (25, 9.5), (14, 15), (9.5, 27)], [2, 2.6, 3, 0.5]), ([(35, 10), (24, 6), (11, 8.5), (3.5, 21)], [2, 3, 3.4, 0.5])):
        b.lock(pts, w, FIRE[1:5], [0.45, 0.14], FIRE[0])
    b.rim()
    # 날개
    w = Lay()
    for pts in ([(39, 14), (31, 10), (22.5, 2.6)], [(39.5, 13.5), (34, 8.5), (28.5, 2.4)], [(40.5, 13), (37.5, 8), (35, 2.4)]):
        w.lock(pts, [2, 3, 0.4], FIRE[1:5], [], FIRE[0])
    b.put(w.rim())
    # 몸과 목
    n = Lay()
    n.lock([(34, 13.5), (40, 15), (45.5, 12), (46, 6)], [1.4, 3.4, 2.8, 2], FIRE[1:5], [0.45, 0.16])
    n.map(43, 2, ["..Z.Z...", "..ZZ....", ".OZZO...", ".OZkZWW.", ".OOZZw..", "..OOO..."],
          {"Z": FIRE[3], "O": FIRE[2], "k": INK, "W": FIRE[4], "w": BRASS[2]})
    n.rim().dots([(42, 8), (42, 9)], INK)  # 날개와 목 사이로 비치는 투구를 막는다
    return b.put(n)


def warrior(mood: str, tier: int = 1) -> Lay:
    st = WAR_WEAR[tier]
    coat, collar, dome_c, band_c, flap = st["coat"], st["collar"], st["dome"], st["band"], st["flap"]
    dy = NOD[mood]
    art = Lay()
    if tier == 3:  # 등 뒤 망토
        art.put(Lay().blob([(14, 66), (22, 55), (56, 54), (64, 66)], RED[1]).rim())
    # 갑옷 몸통
    b = Lay()
    b.blob([(10, 78), (12, 66), (24, 61), (50, 61), (62, 66), (64, 78)], coat[2])
    b.inn([(44, 60), (66, 64), (66, 78), (46, 78)], coat[1])
    for y in (64, 69):
        b.band([(10, y), (38, y + 3), (64, y)], [0.5, 0.5, 0.5], coat[0], b.on)
        b.band([(12, y + 1), (30, y + 3.6)], [0.5, 0.5], coat[3], b.on)
    for k in range(16, 62, 5):
        b.band([(k, 62), (k, 74)], [0.5, 0.5], coat[0], b.on)
    art.put(b.rim())
    # 목과 속깃
    nk = Lay().blob([(29, 48), (50, 48), (50, 62), (40, 68), (29, 62)], SKIN[1])
    art.put(nk)
    c = Lay()
    c.lock([(23, 57), (31, 64), (41, 67)], [2.4, 3, 2.4], collar, [], INK)
    c.lock([(57, 57), (50, 64), (39, 68)], [2.4, 3, 2.6], collar, [], INK)
    art.put(c.rim())
    if tier == 3:  # 깃을 여민 호심경
        art.put(Lay().map(36, 63, ["..zZZz..", ".zZkkzy.", "zZkoRkzy", "zZkRrkzy", "zykRqkyy", ".zykkyy.", "..yyyx.."],
                          {"Z": BRASS[3], "z": BRASS[2], "y": BRASS[1], "x": BRASS[0], "k": RED[0], "o": FIRE[4], "R": FIRE[2], "r": FIRE[1],
                           "q": FIRE[1]}).rim())
    art.put(pauldron(13.5, 69, 12, False, tier)).put(pauldron(60.5, 70, 9.5, True, tier))
    # 투구 술
    f = Lay()
    if tier < 3:
        f.lock([(39, 6.5), (28, 4.5), (16, 7), (7.5, 15), (4.5, 28)], [1.2, 2.4, 4.2, 4, 0.5], st["plume"], [0.36, 0.12])
        f.band([(34, 6.5), (24, 6), (14, 11.5), (7.5, 21)], [0.3, 0.6, 0.7, 0.3], st["plume"][0], f.on)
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
    # 볼 가리개. 승급한 투구는 천 드림에 못을 박는다
    for pts, far_side in (([(12, 23), (22, 24), (24, 38), (27, 50), (24, 56), (16, 53), (12, 42)], False), ([(55, 23), (61, 23), (60.5, 42), (57, 51), (54.5, 50), (56.5, 40)], True)):
        g = Lay().blob(pts, flap[1] if far_side else flap[2])
        if not far_side:
            g.inn([(11, 22), (16, 22), (16, 42), (19, 54), (14, 54), (11, 42)], flap[3])
            g.inn([(20, 22), (25, 24), (26, 40), (29, 50), (26, 57), (22, 56), (23, 48)], flap[1])
            if tier == 1:
                for y in (35, 43):
                    g.band([(11, y), (27, y + 1.5)], [0.6, 0.6], flap[0], g.on)
                    g.band([(12, y + 1.4), (19, y + 2)], [0.5, 0.5], flap[4], g.on)
                g.dots([(17, 31), (18, 31), (17, 32)], BRASS[3])
                g.dots([(18, 32)], BRASS[1])
            else:
                for x, y in ((15, 29), (20, 34), (15, 39), (21, 44), (17, 49)):
                    g.dots([(x, y), (x + 1, y), (x, y + 1)], BRASS[3])
                    g.dots([(x + 1, y + 1)], BRASS[1])
        f.put(g.rim())
    # 투구
    h = Lay()
    low = 0 if tier == 1 else 3  # 꼭대기 장식이 들어갈 자리만큼 낮춘다
    dome = area([(13, 25, 1), (13, 17), (19, 9 + low * 0.7), (31, 5 + low), (42, 4.8 + low), (52, 8.5 + low * 0.7), (58.5, 17), (59, 25, 1)])
    shade(h, dome, (36.5, 28), (25, 24), dome_c, (0.02, 0.3, 0.62, 0.86))
    for pts in ([(38, 5), (28, 11), (24, 28)], [(40, 5), (43, 13), (43, 28)], [(43, 5), (53, 12), (55.5, 28)]):
        if pts[-1][0] < 50:
            h.line([(x + 1, y) for x, y in pts], dome_c[4], h.on)
        h.line(pts, dome_c[1] if pts[-1][0] < 50 else dome_c[0], h.on)
    h.rim()
    band = Lay()
    band.blob([(11, 20, 1), (30, 22.8), (46, 22.8), (61, 20, 1), (61, 24.6, 1), (46, 27.4), (30, 27.4), (11, 24.6, 1)], band_c[1])
    band.band([(11, 21.4), (30, 24.1), (44, 24.1), (54, 22.7)], [0.8, 0.9, 0.8, 0.4], band_c[2], band.on)
    band.band([(12, 21), (28, 23.5)], [0.5, 0.5], band_c[3], band.on)
    band.band([(30, 27.2), (46, 27.2), (63, 24.2)], [0.5, 0.6, 0.8], band_c[0], band.on)
    for x, y in ((17, 22), (30, 24), (52, 23)):
        band.dots([(x, y)], st["rivet"])
        band.dots([(x + 1, y + 1), (x, y + 1), (x + 1, y)], band_c[0])
    h.put(band.rim())
    lg = {"z": BRASS[3], "y": BRASS[2], "x": BRASS[1], "4": STEEL[4], "3": STEEL[3], "2": STEEL[1], "w": WHITE, "b": BLUE[3],
          "o": FIRE[4], "R": FIRE[2], "r": FIRE[1]}
    at, rows = WAR_CREST[tier]
    h.put(Lay().map(*at, rows, lg).rim())
    if tier == 2:
        h.put(Lay().map(38, 2, ["..4..", "..4..", ".442.", ".zzx.", "zyyyx", ".xxx."], lg).rim())
    elif tier == 3:
        h.put(phoenix())
    f.put(h)
    near, far = WAR_BROWS[mood]
    brows(f, [(near, [0.8, 1.5, 1.4]), (far, [1.4, 1.5, 0.7])], HAIR[0])
    return art.put(f, 0, dy)


PAINT: dict[str, Callable[[str, int], Lay]] = {"warrior": warrior, "rogue": rogue, "mage": mage, "taoist": taoist}


# 놀란 얼굴의 땀방울 자리(왼쪽 위 좌표)
DROP = {"warrior": (62, 27), "rogue": (60, 23), "mage": (60, 18), "taoist": (59, 24)}


def portrait(who: str, mood: str, tier: int = 1) -> Cv:
    art = PAINT[who](mood, tier).tidy()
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
        for tier, tail in TIERS.items():
            im = sheet([[portrait(who, m, tier) for m in MOODS]], N, N)
            check(im, who + tail)
            save(im, f"face_{who}{tail}.png")
            if folder:
                look(im, folder, who + tail)
    names = {who: MOODS for who in PAINT}
    (SHEETS / "faces_heroes.json").write_text(json.dumps(names, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
