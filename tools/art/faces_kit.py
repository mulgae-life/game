"""네 주인공의 얼굴을 함께 그리는 붓. face_warrior.py, face_rogue.py, face_mage.py, face_taoist.py가 쓴다

- 몸과 머리는 곡선 도형으로 쌓고, 눈과 입은 글자 지도로 한 점씩 찍는다
- 빛은 왼쪽 위. 모두 오른쪽을 살짝 본다
"""
from __future__ import annotations

import math
import re
from typing import Sequence

import numpy as np
from PIL import Image, ImageDraw

from pix import INK, PAL, Cv, rgba

N = 72
SS = 8  # 도형 가장자리를 고르게 하려고 크게 그려 절반 넘게 덮인 칸만 칠한다
MOODS = ["normal", "smile", "laugh", "surprise", "sad", "angry"]
TIERS = {1: "", 2: "2", 3: "3", 4: "4"}  # 승급 단계와 파일 이름 끝

Pts = Sequence[Sequence[float]]
Mask = np.ndarray

SKIN, HAIR, STEEL, LACQ = PAL["skin"], PAL["hair"], PAL["steel"], PAL["lacquer"]
BRASS, RED, BLUE, TEAL = PAL["brass"], PAL["red"], PAL["blue"], PAL["teal"]
IVORY, PURPLE, FOX, ROSE = PAL["ivory"], PAL["purple"], PAL["fox"], PAL["rose"]
NIGHT, VOID, FIRE, DIRT = PAL["night"], PAL["void"], PAL["fire"], PAL["dirt"]
GLOW, WHITE = PAL["glow"][0], "#ffffff"
# 넷째 옷(설빔)의 색동. 줄마다 그늘·바탕·밝음·윤기
SAEK = [[RED[1], RED[2], RED[3], RED[3]], [BRASS[1], BRASS[2], BRASS[3], BRASS[3]], [TEAL[0], TEAL[1], TEAL[2], TEAL[3]],
        [BLUE[1], BLUE[2], BLUE[3], BLUE[4]], [IVORY[2], IVORY[3], WHITE, WHITE]]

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


def saekdong(lay: Lay, pts: Pts, w: Sequence[float], n: float, start: int = 0, clip: Mask | None = None) -> Lay:
    """길이를 n칸으로 나눈 색동 띠. start는 첫 줄의 색"""
    m, t, s = along(pts, w)
    if clip is not None:
        m &= clip
    k = (np.floor(np.minimum(t, 0.999) * n).astype(int) + start) % len(SAEK)
    for i, ramp in enumerate(SAEK):
        c = m & (k == i)
        lay.fill(c, ramp[1]).fill(c & (s < -0.45), ramp[0]).fill(c & (s > 0.42), ramp[2])
    return lay


def dye(lay: Lay, ramp: Sequence[str], pos: np.ndarray) -> Lay:
    """ramp로 그린 천을 색동으로 물들인다. 줄은 pos의 정수마다 바뀌고 명암과 주름은 남는다"""
    old = lay.a.copy()
    k = np.floor(pos).astype(int) % len(SAEK)
    for i, c in enumerate(ramp):
        on = (old == rgba(c)).all(axis=2)
        for j, dyed in enumerate(SAEK):
            lay.fill(on & (k == j), dyed[i])
    return lay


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
