"""지워진 들판(blankfield)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_blankfield.py [미리보기 폴더]
- 출력: public/assets/의 tiles_blankfield·props_blankfield(png, json)와 bg_blankfield.png
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 싸움을 그곳에 저장
- 칠한 그림과 연필 밑그림을 따로 그린 뒤 네모난 칸마다 하나를 골라 얹는다
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image

from pix import ALL_COLORS, INK, OUT, PAL, SHEETS, Cv, atlas, preview, rgba, save
from place_lanternyard import ball, like, paint
from place_pinepass import over, strewn
from region_goblin import cell, shade_oval
from world import (BH, BW, T, alpha, blade, check, chest, clean, clipped, fbm, flat_top, foliage, ground_uv, lay, mesh, paste_in, rng, rock_field,
                   rock_levels, spots, stone, tube, worley)

GRASS, LEAF, DIRT, ROCK, HAIR = PAL["grass"], PAL["leaf"], PAL["dirt"], PAL["rock"], PAL["hair"]
STEEL, IVORY, PAPER, BLUE, NIGHT = PAL["steel"], PAL["ivory"], PAL["paper"], PAL["blue"], PAL["night"]
BRASS, RED, FIRE, FOX, LACQ, ROSE = PAL["brass"], PAL["red"], PAL["fire"], PAL["fox"], PAL["lacquer"], PAL["rose"]
TEAL, GLOW, WHITE = PAL["teal"], PAL["glow"][0], "#ffffff"

ID = "blankfield"
SEAT = (160, 146)

# 어두운 색에서 밝은 색 순서
WALL = [ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5], IVORY[2]]
WOOD = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
BARE = [DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
GILT = [DIRT[0], BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
TREE = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
TAPE = (BLUE[2], BLUE[3], BLUE[4])
# 연필: 진한 선, 옅은 선, 빗금
LEAD, FAINT, HATCH = STEEL[1], STEEL[2], STEEL[3]
SHEET, RULE = PAPER[3], IVORY[2]
STEP = 6

Pt = tuple[float, float]


# ---------------------------------------------------------------- 모눈종이와 연필

def gridpaper(w: int, h: int, ox: int = 0, oy: int = 0) -> Cv:
    """크림빛 모눈종이. 네 칸마다 푸른 줄이 하나 지난다"""
    cv = Cv(w, h).rect(0, 0, w, h, SHEET)
    x, y = mesh(w, h)
    gx, gy = (x + ox) % T, (y + oy) % T
    lay(cv, x * 0, [RULE], (gx % STEP == 0) | (gy % STEP == 0))
    return lay(cv, x * 0, [HATCH], (gx == 0) | (gy == 0))


def pick(cv: Cv, one: Cv, m: np.ndarray) -> Cv:
    """m인 자리에만 one을 얹는다"""
    return cv.paste(Image.fromarray(np.where(m[:, :, None], np.array(one.im), 0).astype(np.uint8), "RGBA"), 0, 0)


def border(m: np.ndarray) -> np.ndarray:
    """모양 안쪽의 테두리 1px"""
    q = np.pad(m, 1)
    return m & ~(q[:-2, 1:-1] & q[2:, 1:-1] & q[1:-1, :-2] & q[1:-1, 2:])


def lum(cv: Cv) -> np.ndarray:
    a = np.array(cv.im).astype(float)
    return a[:, :, 0] * 0.299 + a[:, :, 1] * 0.587 + a[:, :, 2] * 0.114


PALE: dict[tuple[int, int, int], tuple[int, int, int]] = {}


def pale(c: tuple[int, int, int]) -> tuple[int, int, int]:
    """묽게 한 번 바른 빛깔. 종이와 섞은 색에 가장 가까운 공용 색을 고른다"""
    if c not in PALE:
        want = np.array(c) * 0.5 + np.array(rgba(SHEET)[:3]) * 0.5
        PALE[c] = min((rgba(h)[:3] for h in sorted(ALL_COLORS)), key=lambda p: float((((np.array(p) - want) * (0.9, 1.2, 0.8)) ** 2).sum()))
    return PALE[c]


def washed(cv: Cv) -> Cv:
    out = cv.copy()
    p = out.im.load()
    for y in range(cv.h):
        for x in range(cv.w):
            if p[x, y][3]:
                p[x, y] = (*pale(p[x, y][:3]), 255)
    return out


def sketch(one: Cv, fold: float = 0.0, line: str = LEAD) -> Cv:
    """칠한 그림에서 연필 선만 남긴다. fold를 주면 밝기가 그만큼 꺾이는 자리도 옅은 선으로 긋는다"""
    out, m, y = like(one), alpha(one), lum(one)
    if fold:
        turn = (np.abs(y - np.roll(y, 1, 1)) > fold) | (np.abs(y - np.roll(y, 1, 0)) > fold)
        lay(out, y * 0, [FAINT], turn & m)
    ink_ = (np.array(one.im)[:, :, :3] == rgba(INK)[:3]).all(2) & m
    return lay(out, y * 0, [line], ink_ | border(m))


class Pair:
    """칠한 그림(c)과 연필 선(s)을 나란히 쌓는다"""

    def __init__(self, w: int, h: int):
        self.w, self.h, self.c, self.s = w, h, Cv(w, h), Cv(w, h)

    def add(self, one: Cv, lines: Cv | None = None, edge: str | None = INK) -> "Pair":
        m = alpha(one)
        over(self.c, one, edge) if edge else self.c.paste(one, 0, 0)
        self.wipe(m)
        self.s.paste(lines or sketch(one), 0, 0)
        return self

    def wipe(self, m: np.ndarray) -> None:
        a = np.array(self.s.im)
        a[m] = 0
        self.s.im = Image.fromarray(a, "RGBA")

    def mix(self, stage: np.ndarray, under: Cv) -> Cv:
        """stage 0은 다 칠한 자리, 1은 묽게 바른 자리, 2는 밑그림"""
        m = alpha(self.c)
        cv = pick(like(self.c), under, m & (stage == 2))
        pick(cv, washed(self.c), m & (stage == 1))
        pick(cv, self.s, m & (stage > 0))
        return pick(cv, self.c, stage == 0)


def steps(w: int, h: int, s: int, seed: int, amp: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """네모난 칸의 가운데 좌표와 칸마다 다른 흔들림"""
    x, y = mesh(w, h)
    i, j = (x // s).astype(int), (y // s).astype(int)
    return (i + 0.5) * s, (j + 0.5) * s, (rng(seed).random((h // s + 1, w // s + 1))[j, i] - 0.5) * amp


def hatch(cv: Cv, m: np.ndarray, gap: int = 3, c: str = HATCH) -> Cv:
    x, y = mesh(cv.w, cv.h)
    return lay(cv, x * 0, [c], m & ((x + y) % gap == 0))


def tape(cv: Cv, cx: float, cy: float, deg: float, ln: float = 14, wd: float = 6, line: str = INK) -> None:
    """푸른 종이테이프. 양 끝이 톱니로 뜯겼다"""
    x, y = mesh(cv.w, cv.h)
    a = math.radians(deg)
    u, v = (x - cx) * math.cos(a) + (y - cy) * math.sin(a), -(x - cx) * math.sin(a) + (y - cy) * math.cos(a)
    m = (np.abs(v) <= wd / 2) & (np.abs(u) <= ln / 2 - (np.floor(v + 20) % 2) * 1.2)
    lev = 1.2 + (v < -wd / 2 + 1.3) * 1.0 - (v > wd / 2 - 1.4) * 1.0 + (np.floor(u / 4) % 3 == 0) * 0.6
    one = like(cv)
    lay(one, np.clip(lev, 0, 2), list(TAPE), m)
    over(cv, one, line)


# ---------------------------------------------------------------- 타일

BLADES = [["d..", ".d."], ["..d", ".d."], ["d.d", ".d."], [".d", "d."]]


def turf(var: int, plain: bool = False) -> Cv:
    """빛바랜 풀밭"""
    cv = Cv(T, T).rect(0, 0, T, T, LEAF[4])
    for x, y, i in strewn(17101, var, 5.4, 9, 2, 1.9):
        ln = 4 + i % 5
        for k in range(ln):
            cv.px((x + k) % T, y % T, GRASS[5])
            if 0 < k < ln - 2 + i % 2:
                cv.px((x + k + i % 2) % T, (y + 1) % T, GRASS[5])
    for i, (x, y) in enumerate(spots(17110 + var, 4, 2, T - 5, 7)):
        cv.grid(x, y, BLADES[(i + var) % 4], {"d": LEAF[3] if i % 2 == 0 else GRASS[4]})
    if plain:
        return cv
    # 드러난 자리가 크고 희거나 테가 짙으면 되풀이되는 상자로 읽힌다. 칸 몇 개만 옅게 비친다
    for i, j in {2: [(4, 4), (5, 4), (4, 5)], 5: [(1, 1), (2, 1)]}.get(var, []):
        cv.rect(i * 4, j * 4, 4, 4, PAPER[1]).rect(i * 4, j * 4, 4, 1, GRASS[4]).rect(i * 4 + 3, j * 4 + 1, 1, 3, ROCK[5])
    return cv


def squares(cells: Sequence[tuple[int, int]], s: int, x0: int, y0: int, n: int = T) -> np.ndarray:
    m = np.zeros((n, n), bool)
    for i, j in cells:
        m[y0 + j * s:y0 + j * s + s, x0 + i * s:x0 + i * s + s] = True
    return m


def bare(cv: Cv, m: np.ndarray, ox: int = 0, oy: int = 0) -> None:
    """풀밭 껍질이 네모나게 빠져 모눈종이가 드러난 자리. 위와 왼쪽에 껍질의 두께가 보인다"""
    q = np.pad(m, 1)
    up, left = m & ~q[:-2, 1:-1], m & ~q[1:-1, :-2]
    pick(cv, gridpaper(cv.w, cv.h, ox, oy), m)
    x = m * 0.0
    lay(cv, x, [PAPER[1]], m & (np.roll(up, 1, 0) | np.roll(left, 1, 1)))
    lay(cv, x, [LEAF[2]], up | left)
    # 아래와 오른쪽 가장자리에는 풀잎 끝이 빛을 받는다
    lay(cv, x, [LEAF[3]], ~m & (q[1:-1, :-2] | q[:-2, 1:-1]))


def extra(var: int) -> Cv:
    cv = turf(6 + var, plain=True)
    if var == 0:
        bare(cv, squares([(i, j) for j in range(4) for i in range(4) if (i, j) not in ((0, 0), (3, 3), (3, 2))], 4, 3, 3) | squares([(0, 0)], 3, 18, 18))
        # 떼어 낸 조각 하나가 옆에 비뚜름히 놓였다
        cv.rect(16, 13, 6, 1, LEAF[2]).rect(16, 14, 5, 3, LEAF[4]).rect(16, 17, 5, 1, DIRT[2]).rect(21, 14, 1, 4, LEAF[2]).px(17, 15, LEAF[3]).px(19, 14, GRASS[5])
        return cv
    # 왼쪽 반은 칠한 꽃, 오른쪽 반은 종이 위의 연필 꽃
    bare(cv, squares([(i, j) for j in range(4) for i in range(2)], 4, 12, 4) | squares([(0, 0)], 3, 20, 17))
    rows = [
        "....kkk|kkk....",
        "..kkrpp|...kk..",
        ".krppkp|.k...k.",
        ".kppppk|k....k.",
        "kkkppky|.k..kkk",
        "kpppkyy|..k...k",
        "kppppky|.k....k",
        ".kkppky|.k..kk.",
        "..kpprk|k....k.",
        "..krrpk|k...k..",
        "...kkkk|kkkk...",
        "......g|h......",
        "...gg.g|h.hh...",
        "...gggg|hh.h...",
        ".....gg|hhh....",
    ]
    for j, row in enumerate(rows):
        a, b = row.split("|")
        cv.grid(5, 4 + j, [a], {"k": ROSE[0], "r": ROSE[1], "p": ROSE[2], "y": BRASS[3], "g": LEAF[1]})
        cv.grid(12, 4 + j, [b], {"k": LEAD, "h": LEAD})
    return cv


def road(var: int) -> Cv:
    """밟아 다진 흙길. 풀밭보다 조금 밝다"""
    cv = Cv(T, T).rect(0, 0, T, T, PAPER[1])
    for x, y, i in strewn(17201, var, 6.2, 9, 2, 2.0):
        for k in range(3 + i % 6):
            cv.px((x + k) % T, y % T, DIRT[4])
    for i, (x, y) in enumerate(spots(17210 + var, 2, 3, T - 6, 8)):
        if i == 0 and var == 2:
            cv.grid(x, y, [".l.", "lmd", ".d."], {"l": PAPER[2], "m": DIRT[4], "d": DIRT[3]})
        elif (i + var) % 2:
            cv.rect(x, y, 3, 1, DIRT[3])
    return cv


# 길 가장자리에서 풀밭이 물고 들어온 깊이. 여섯 칸마다 한두 칸이 깊다
TEETH = [(1, 2, 1, 1, 1, 2), (1, 1, 2, 2, 1, 1), (2, 1, 1, 1, 2, 1), (1, 2, 2, 1, 2, 1), (1, 1, 1, 2, 1, 1)]


def road_edge(mask: int) -> Cv:
    """길의 가장자리. 풀밭이 네모난 톱니로 물고 든다"""
    s = 4
    n = T // s
    r = rng(17303, mask)
    green = np.zeros((n, n), bool)
    for bit, side in ((1, 0), (2, 1), (4, 2), (8, 3)):
        if not mask & bit:
            continue
        # 깊이를 그때그때 뽑으면 여섯 칸이 모두 같아 일직선이 되는 장이 생긴다
        for k, d in enumerate(TEETH[int(r.integers(len(TEETH)))]):
            for q in range(d):
                j, i = [(q, k), (k, n - 1 - q), (n - 1 - q, k), (k, q)][side]
                green[j, i] = True
    # 두 변의 톱니가 만나는 모서리에서 풀밭에 갇힌 흙 한 칸을 메운다
    p = np.pad(green, 1, mode="edge").astype(int)
    green |= p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] >= 3
    m = np.kron(green, np.ones((s, s), bool)) > 0
    cv = road(mask % 4)
    pick(cv, turf(mask % 6, plain=True), m)
    q = np.pad(m, 1, mode="edge")
    x = m * 0.0
    # 풀밭 껍질의 두께. 길 쪽으로 한 줄 그늘이 진다
    lay(cv, x, [DIRT[2]], ~m & (q[:-2, 1:-1] | q[1:-1, :-2]))
    lay(cv, x, [LEAF[2]], m & (~q[2:, 1:-1] | ~q[1:-1, 2:]))
    lay(cv, x, [LEAF[3]], m & (~q[:-2, 1:-1] | ~q[1:-1, :-2]))
    return cv


def wall_top(var: int) -> Cv:
    """담 위를 덮은 짙은 풀"""
    cv = Cv(T, T).rect(0, 0, T, T, LEAF[1])
    # 바탕과 밝기가 비슷한 풀빛만 겹쳐 넓게 깔려도 점무늬가 튀지 않는다
    for x, y, i in strewn(17401, var, 3.4, 7, 3, 1.3):
        c = (GRASS[1], GRASS[1], LEAF[1], GRASS[1], GRASS[2])[(i * 3 + y) % 5]
        for k in range(4 + i % 4):
            cv.px((x + k) % T, (y + (k * 3 + i) % 5 // 2) % T, c)
            cv.px((x + k) % T, (y + 1 + (k * 3 + i) % 5 // 2) % T, c)
    for x, y in spots(17410 + var, 2, 3, T - 5, 9):
        cv.dots([(x, y), (x + 1, y + 1), (x + 3, y), (x + 2, y + 1), (x + 2, y + 2)], LEAF[2])
    return cv


def masonry(w: int, h: int, tone: np.ndarray, edge: np.ndarray, dx: np.ndarray, dy: np.ndarray, lift: np.ndarray) -> Pair:
    """돌담의 칠한 그림과 밑그림"""
    pr = Pair(w, h)
    lev = rock_levels(tone, edge, dx, dy, slope=2.0, spread=1.9) + lift
    lev = np.where(edge < 0.10, np.minimum(lev, 0.9), np.maximum(lev, 1))
    lay(pr.c, clean(np.clip(np.floor(lev), 0, 5)), WALL)
    hatch(pr.s, (dx * 0.8 + dy > 0.22) & (edge > 0.16))
    lay(pr.s, tone * 0, [FAINT], edge < 0.13)
    lay(pr.s, tone * 0, [LEAD], clean((edge < 0.075).astype(float)) > 0)
    return pr


def wall_column(var: int) -> tuple[Cv, Cv]:
    """돌담 두 칸(24x48). 위는 다 칠했고 내려갈수록 묽어지다 연필 선만 남는다"""
    h = T * 2
    tone, edge, dx, dy = rock_field(T, h, 8, 9.6, 17501, var, (2, 3))
    x, y = mesh(T, h)
    pr = masonry(T, h, tone, edge, dx, dy, np.interp(y, [0, 8, 24, 48], [0.3, 0.6, 0.3, 0.2]))
    _, yc, wob = steps(T, h, 4, 17510 + var, 12)
    stage = (yc + wob > 25) * 1 + (yc + wob > 33)
    cv = pr.mix(stage, gridpaper(T, h))
    if var == 1:
        window(cv, 6, 8, 13, 13)
    r = rng(17520, var)
    for i in range(T):
        n = 3 + int(r.integers(0, 3)) if 0 < i < T - 1 else 4
        cv.rect(i, 0, 1, n, LEAF[2]).px(i, 0, LEAF[1]).px(i, n - 1, LEAF[4] if i % 3 else LEAF[3]).px(i, n, ROCK[0])
    # 발치는 연필로 그은 땅금과 풀밭
    for i in range(T):
        b = 45 + int(r.integers(0, 2)) if i % 4 else 45
        cv.px(i, 44, LEAD).rect(i, 45, 1, 3, LEAF[4])
        if i % 4 == 1:
            cv.px(i, b - 1, LEAF[3]).px(i, b, LEAF[3])
    up_, dn_ = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn_.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn_


def window(cv: Cv, x: int, y: int, w: int, h: int) -> None:
    """네모나게 뚫린 자리로 보이는 낮별"""
    cv.rect(x, y, w, h, BLUE[2]).rect(x, y + h // 2 - 1, w, h - h // 2 + 1, BLUE[3]).rect(x, y + h - 2, w, 2, BLUE[4])
    cv.rect(x + 2, y + h // 2 - 2, 4, 1, BLUE[3]).rect(x + 7, y + h // 2, 4, 1, BLUE[2]).rect(x + 3, y + h - 3, 5, 1, BLUE[4])
    cv.rect(x, y, w, 2, ROCK[0]).rect(x, y, 2, h, ROCK[1]).rect(x + 2, y + h, w - 2, 1, IVORY[2])
    sx, sy = x + 8, y + 6
    cv.dots([(sx, sy - 2), (sx, sy + 2), (sx - 2, sy), (sx + 2, sy)], BRASS[3]).dots([(sx, sy - 1), (sx, sy + 1), (sx - 1, sy), (sx + 1, sy)], FIRE[4]).px(sx, sy, WHITE)
    cv.px(x + 4, y + 4, WHITE).px(x + 4, y + 9, FIRE[4])


def tiles() -> dict[str, Cv]:
    out = {f"{ID}_top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{ID}_face{i}"], out[f"{ID}_base{i}"] = wall_column(i)
    out |= {f"{ID}_floor{i}": turf(i) for i in range(6)} | {f"{ID}_extra{i}": extra(i) for i in range(2)}
    return out | {f"{ID}_path{i}": road(i) for i in range(4)} | {f"{ID}_edge{i}": road_edge(i) for i in range(1, 16)}


# ---------------------------------------------------------------- 소품

def crown(pr: Pair, blobs: Sequence[tuple[float, float, float, float, float]], seed: int, ramp: Sequence[str] = TREE, edge: str | None = INK) -> None:
    """잎 덩어리. 밑그림에는 덩어리마다 물결진 테두리와 빗금을 남긴다"""
    one = like(pr.c)
    foliage(one, list(blobs), list(ramp), seed)
    lines = like(pr.c)
    x, y = mesh(pr.w, pr.h)
    full = np.zeros((pr.h, pr.w), bool)
    for i, (cx, cy, rx, ry, _) in enumerate(blobs):
        nx, ny = (x - cx) / rx, (y - cy) / ry
        m = np.hypot(nx, ny) + (fbm(x, y, 3.0, 2.6, seed + i, 2) - 0.5) * 0.3 < 1
        m = clean(m.astype(float), 2) > 0
        a = np.array(lines.im)
        a[m] = 0
        lines.im = Image.fromarray(a, "RGBA")
        hatch(lines, m & (nx * 0.7 + ny > 0.45))
        lay(lines, x * 0, [FAINT], border(m))
        full |= m
    lay(lines, x * 0, [LEAD], border(full))
    pr.add(one, lines, edge)


def trunk(pr: Pair, limbs: Sequence[Sequence[tuple[float, float, float]]], seed: int, edge: str | None = INK) -> None:
    for i, pts in enumerate(limbs):
        one = like(pr.c)
        tube(one, list(pts), WOOD[:5], seed + i, 1.0)
        lines = sketch(one)
        hatch(lines, alpha(one) & (mesh(pr.w, pr.h)[0] > pts[0][0] + 1), 4)
        pr.add(one, lines, edge)


def wrap(cv: Cv, pr: Pair, stage: np.ndarray) -> Cv:
    """칠한 쪽은 먹선, 밑그림 쪽은 연필 선으로 테두리를 두른다"""
    m = alpha(cv)
    q = np.pad(m, 1)
    rim_ = ~m & (q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:])
    lay(cv, stage * 0.0, [INK], rim_ & (stage == 0))
    return lay(cv, stage * 0.0, [NIGHT[2]], rim_ & (stage > 0))


def tree_pair(w: int, h: int, seed: int) -> Pair:
    pr = Pair(w, h)
    c, f = w / 2, h - 5
    crown(pr, [(c, 30, 27, 17, -0.3)], seed + 60)
    trunk(pr, [[(c - 7, f + 1, 2.2), (c - 2, f - 7, 4)], [(c + 8, f + 1, 2.2), (c + 2, f - 7, 4)], [(c, f, 6), (c - 1, f - 10, 4.6), (c, f - 26, 4.2), (c - 1, f - 36, 3.4)],
               [(c, f - 22, 3), (c - 13, f - 35, 1.8)], [(c + 1, f - 24, 3), (c + 13, f - 36, 1.8)]], seed)
    crown(pr, [(c + 18, 37, 12, 9, -0.14), (c - 18, 37, 12, 9, -0.06), (c, 38, 12, 7, -0.12), (c + 22, 25, 10, 10, -0.06), (c - 22, 26, 10, 10, 0.03), (c + 9, 28, 13, 10, -0.04),
               (c - 9, 29, 13, 10, 0.02), (c + 12, 14, 12, 10, 0.0), (c - 12, 15, 12, 10, 0.08), (c, 11, 12, 8, 0.1), (c - 1, 21, 11, 8, 0.07)], seed + 66)
    return pr


def halftree() -> Cv:
    """왼쪽 절반만 칠한 나무"""
    w, h = 72, 80
    pr = tree_pair(w, h, 17600)
    xc, _, wob = steps(w, h, 4, 17605, 9)
    stage = (xc + wob > 35) * 1 + (xc + wob > 40)
    # 연필 테두리는 먹선이 아니라서 캔버스 끝에 닿으면 잘린 그림으로 걸린다. 2px을 비운다
    cv = trim(trim(pr.mix(stage, gridpaper(w, h, 0, 2))).rect(0, h - 2, w, 1, None))
    # 칠한 자리의 끝에서 흘러내린 물감
    for x, y, ln in ((36, 20, 5), (39, 31, 6), (34, 40, 4)):
        cv.rect(x, y, 2, ln, LEAF[3]).px(x, y + ln, LEAF[3]).px(x, y + 1, LEAF[4])
    for x, k in ((22, 0), (28, 1)):
        sprig(cv, x, h - 3, 3, 17608 + k)
    return wrap(cv, pr, np.where(mesh(w, h)[0] < 36, 0, stage))


def trim(cv: Cv) -> Cv:
    for a in ((0, 0, cv.w, 1), (0, cv.h - 1, cv.w, 1), (0, 0, 1, cv.h), (cv.w - 1, 0, 1, cv.h)):
        cv.rect(*a, None)
    return cv


def sprig(cv: Cv, x: int, foot: int, s: int, seed: int) -> None:
    """소품 발치의 풀 한 줌. 속이 찬 덩어리라 먹선을 둘러도 가닥이 엉키지 않는다"""
    r = rng(seed)
    for i in range(-s, s + 1):
        n = max(1, round(s * 1.1 - abs(i) * 0.8 + (i % 2) * 1.6 + r.uniform(-0.4, 0.4)))
        cv.rect(x + i, foot - n + 1, 1, n, LEAF[3]).px(x + i, foot - n + 1, LEAF[4]).px(x + i, foot, LEAF[2])


def plank(cv: Cv, pts: Sequence[Pt], ramp: Sequence[str], seed: int, bias: float = 0.0, flat: bool = True, line: str | None = INK) -> np.ndarray:
    """다각형 널. flat이면 나뭇결이 가로, 아니면 세로로 흐른다"""
    m = Cv(cv.w, cv.h).poly([(round(a), round(b)) for a, b in pts], WHITE)
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 11, 1.6, seed, 2) if flat else fbm(x, y, 1.6, 11, seed, 2)
    mm = alpha(m)
    q = np.pad(mm, 1)
    lev = 3.2 + (n - 0.5) * 2.6 + bias + (mm & ~(q[:-2, 1:-1] & q[1:-1, :-2])) * 1.2 - (mm & ~(q[2:, 1:-1] & q[1:-1, 2:])) * 1.2
    return paint(cv, lev, ramp, mm, line)


def blanksign() -> Cv:
    """아무것도 적히지 않은 팻말. 쓰려고 매달아 둔 연필만 있다"""
    cv = Cv(44, 50)
    plank(cv, [(18, 20), (24, 20), (24, 47), (18, 47)], WOOD, 17701, flat=False)
    plank(cv, [(2, 7), (39, 3), (40, 28), (3, 31)], WOOD, 17702, 0.4)
    m = Cv(44, 50).poly([(5, 10), (36, 7), (37, 25), (6, 28)], WHITE)
    x, y = mesh(44, 50)
    paint(cv, 3.6 - (y - 8) * 0.03 - (x + y > 56) * 0.9 + (fbm(x, y, 9, 5, 17703, 2) - 0.5) * 0.9, [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IVORY[3]], alpha(m), DIRT[0])
    for px, py in ((8, 12), (34, 10), (35, 23), (9, 26)):
        cv.rect(px, py, 2, 2, STEEL[1]).px(px, py, STEEL[4])
    tape(cv, 5, 9, -38, 11, 5)
    # 끈에 매단 연필
    cv.line([(39, 28), (40, 32)], IVORY[2])
    cv.grid(37, 32, [".kkkk", ".krrk", ".krrk", ".kssk", ".kybk", ".kybk", ".kybk", ".kybk", ".kybk", ".kppk", "..kk.", "..k.."], {"k": INK, "r": ROSE[2], "s": STEEL[3], "y": BRASS[3], "b": BRASS[1], "p": GLOW})
    for px, k in ((15, 0), (27, 1)):
        sprig(cv, px, 48, 3, 17705 + k)
    return trim_ink(cv)


def trim_ink(cv: Cv) -> Cv:
    for a in ((0, 0, cv.w, 1), (0, cv.h - 1, cv.w, 1), (0, 0, 1, cv.h), (cv.w - 1, 0, 1, cv.h)):
        cv.rect(*a, None)
    return cv.outline()


def slab(cv: Cv, x0: int, y0: int, w: int, seed: int) -> None:
    """떠 놓은 풀밭 한 장. 윗면의 풀, 흙, 맨 밑의 모눈종이가 층으로 보인다"""
    one = like(cv)
    one.poly([(x0 + 4, y0), (x0 + w - 4, y0), (x0 + w, y0 + 8), (x0, y0 + 8)], LEAF[4])
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 4, 1.6, seed, 2)
    lay(one, (n > 0.42) + (n > 0.6).astype(float), [LEAF[3], LEAF[4], GRASS[5]], alpha(one))
    r = rng(seed)
    # 밑면이 곧고 흰 줄이 가지런하면 책장으로 읽힌다. 흙은 들쭉날쭉 부서지고 종이는 군데군데만 붙어 있다
    low = np.round(12.4 + (fbm(x[:1], x[:1] * 0, 3.2, 9, seed + 40, 2)[0] - 0.5) * 5).astype(int)
    for i in range(w + 1):
        px, b = x0 + i, int(low[x0 + i])
        one.rect(px, y0 + 9, 1, b - 8, DIRT[2]).px(px, y0 + b, DIRT[1])
        one.rect(px, y0 + 8, 1, 2 + int(r.integers(0, 3)), LEAF[3] if i % 3 else LEAF[2])
        if r.random() < 0.2:
            one.px(px, y0 + b - 1, DIRT[4])
        if (i + seed * 5) % 19 < 8:
            one.rect(px, y0 + b, 1, 2, SHEET if i % 6 else HATCH)
    over(cv, one)


def tiles_heap() -> Cv:
    """쓰고 남은 풀밭 조각 더미. 한 장은 세워 기대어 놓았다"""
    cv = Cv(62, 46)
    for x, y, w, s in ((2, 29, 36, 1), (8, 18, 32, 2), (3, 7, 33, 3)):
        slab(cv, x, y, w, 17800 + s)
    # 기대어 세운 조각: 풀밭이 정면으로 보이고 귀퉁이가 말려 뒷면의 모눈이 보인다
    m = Cv(62, 46).poly([(31, 16), (54, 13), (58, 41), (35, 44)], WHITE)
    x, y = mesh(62, 46)
    n = fbm(x, y, 5, 2.2, 17806, 2)
    paint(cv, 1 + (n > 0.3) + (n > 0.62).astype(float), [LEAF[2], LEAF[3], LEAF[4], GRASS[5]], alpha(m))
    cv.line([(58, 14), (60, 40)], DIRT[2]).line([(36, 45), (60, 42)], DIRT[2])
    curl_ = Cv(62, 46).poly([(43, 14), (55, 12), (57, 24)], WHITE)
    paint(cv, 2.6 - (x - 44 + y - 14) * 0.03, [PAPER[1], PAPER[2], SHEET, SHEET], alpha(curl_))
    hatch(cv, alpha(curl_) & (x > 46) & (y < 21) & (y > 14), 4, HATCH)
    for px, py, c in ((38, 25, WHITE), (47, 34, WHITE), (41, 37, BRASS[3])):
        cv.dots([(px - 1, py), (px + 1, py), (px, py - 1), (px, py + 1)], c).px(px, py, BRASS[2]).px(px, py + 2, LEAF[1])
    return trim_ink(cv)


def bucket(cv: Cv, cx: float, foot: float, rx: float, tall: float, ramp: Sequence[str], seed: int, drips: Sequence[tuple[int, int]]) -> None:
    """물감통. ramp는 어두운 색부터 셋"""
    x, y = mesh(cv.w, cv.h)
    ry, top = rx * 0.34, foot - tall
    nx = (x - cx) / rx
    # 가운데 한 점만 내려가면 바닥에 돌기가 난다. 같음을 빼서 평평하게 둔다
    body = (np.abs(nx) <= 1) & (y >= top) & (y < foot + 0.7 - ry * 0.8 + ry * 0.8 * np.sqrt(np.clip(1 - nx * nx, 0, 1)))
    lev = 2.6 - nx * 1.6 - (np.abs(nx + 0.45) < 0.14) * -1.4 + (np.abs(nx - 0.85) < 0.12) * 0.8
    lev = np.where(np.abs(y - (top + tall * 0.7)) < 1, lev - 1.0, lev)
    paint(cv, lev, STEEL, body)
    lip = np.hypot(nx, (y - top) / ry) < 1
    paint(cv, 3.4 - nx, STEEL, lip)
    inner = np.hypot((x - cx) / (rx - 1.8), (y - top) / (ry - 1.1)) < 1
    lay(cv, np.where(y < top - ry * 0.25, 0, np.where(nx < -0.2, 2, 1)), list(ramp), inner)
    for dx, ln in drips:
        px, y0 = round(cx + dx), round(top + ry * math.sqrt(max(0, 1 - (dx / rx) ** 2)) - 1)
        cv.rect(px, y0, 3, ln, ramp[1]).rect(px, y0, 1, ln, ramp[2]).rect(px, y0 + ln, 2, 1, ramp[0])


def paints() -> Cv:
    """물감통 셋과 큰 붓"""
    cv = Cv(60, 62)
    x, y = mesh(60, 62)
    # 바닥에 흘린 물감. 통 밑에서 흘러나온다
    cv.oval(16, 53, 27, 7, BLUE[3]).oval(20, 55, 15, 3, BLUE[4])
    bucket(cv, 29, 48, 9.5, 17, [BLUE[2], BLUE[3], BLUE[4]], 1, ((-4, 7), (4, 4)))
    # 통에 꽂힌 큰 붓. 자루가 보여야 화분의 풀로 읽히지 않는다
    one = like(cv)
    tube(one, [(31, 32, 1.6), (37, 19, 2.4)], [LACQ[1], LACQ[2], LACQ[3], LACQ[4]], 17901, 0.3)
    # 납작한 털은 끝이 가지런하다. 밑동은 마른 털빛이고 끝에만 풀빛 물감이 묻었다
    lean = (x - 40) + (y - 14) * 0.42
    hair_ = like(cv).poly([(34, 14), (45, 18), (51, 6), (47, 2), (39, 1), (37, 4)], WHITE)
    wet = y < 8 + np.round(np.sin(lean * 1.1) * 1.2)
    comb = np.where(np.round(lean) % 3 == 0, -1.0, 0.0)
    tuft_ = like(cv)
    paint(tuft_, np.where(wet, 5.6, 3.2) + comb - (lean > 4) * 1.0, [DIRT[1], DIRT[3], PAPER[2], PAPER[3], LEAF[2], LEAF[3], LEAF[4]], alpha(hair_), None)
    band = like(cv).poly([(33, 17), (43, 21), (45, 17), (35, 13)], STEEL[3]).line([(34, 15), (44, 19)], STEEL[1]).line([(33, 17), (35, 13)], STEEL[4])
    for part in (one, tuft_, band):
        over(cv, part)
    bucket(cv, 13, 55, 11, 19, [LEAF[2], LEAF[3], LEAF[4]], 2, ((-7, 6), (0, 10), (5, 5)))
    bucket(cv, 46, 55, 10, 16, [FOX[1], FOX[2], FOX[3]], 3, ((-5, 8), (3, 5)))
    return trim_ink(cv)


def lamp(k: int) -> Cv:
    """불빛이 제자리에서 한 박자씩 어긋나는 등"""
    cv = Cv(38, 60)
    plank(cv, [(16, 8), (20, 8), (21, 56), (15, 56)], WOOD, 18001, flat=False)
    plank(cv, [(11, 53), (25, 53), (27, 57), (9, 57)], WOOD, 18002)
    one = like(cv).poly([(12, 11), (18, 5), (24, 11), (26, 14), (10, 14)], WHITE)
    x, y = mesh(38, 60)
    paint(cv, 3.4 - (x - 10) * 0.13 + (y < 8), [NIGHT[1], NIGHT[2], NIGHT[3], STEEL[2], STEEL[3]], alpha(one))
    cv.rect(17, 2, 3, 3, BRASS[2]).px(17, 2, FIRE[4]).px(19, 4, BRASS[1])
    # 불이 빠져나간 등의 속
    cv.rect(11, 15, 15, 16, INK).rect(12, 15, 13, 15, STEEL[1]).rect(13, 16, 11, 13, NIGHT[2]).rect(18, 16, 1, 13, STEEL[1]).rect(13, 22, 11, 1, STEEL[1]).rect(11, 31, 15, 2, DIRT[1]).rect(11, 31, 9, 1, DIRT[3])
    cv.outline()
    dx, dy = ((-8, 5), (9, -3))[k]
    # 한 박자 전의 자리에 남은 잔상. 가로줄을 걸러 비운다
    ghost = like(cv).rect(13 + dx // 2, 16 + dy // 2, 11, 13, FOX[2])
    pick(cv, ghost, y % 3 == 0)
    gx, gy = 12 + dx, 15 + dy
    cv.rect(gx, gy, 13, 15, FOX[1]).rect(gx + 1, gy + 1, 11, 13, FIRE[3])
    cv.rect(gx + 2, gy + 2, 9, 10, FIRE[4]).rect(gx + 4, gy + 4, 5, 6, WHITE)
    cv.rect(gx + 6, gy + 1, 1, 13, FOX[2]).rect(gx + 1, gy + 7, 11, 1, FOX[2])
    # 떨어져 나온 빛 조각
    for px, py, s in (((3, 34, 2), (8, 39, 1), (17, 36, 1)), ((33, 28, 2), (30, 32, 1), (28, 8, 1)))[k]:
        cv.rect(px, py, s, s, FIRE[3])
    return trim(cv)


def floatrock() -> Cv:
    """바닥에서 떨어져 떠 있는 바위와, 연필로만 그려 둔 그림자 자리"""
    cv = Cv(54, 66)
    x, y = mesh(54, 66)
    # 그림자 자리
    d = np.hypot((x - 27) / 21, (y - 57) / 6.5)
    pick(cv, gridpaper(54, 66), d < 1)
    hatch(cv, d < 0.78, 3, FAINT)
    lay(cv, x * 0, [NIGHT[2]], border(d < 1))
    for px, y0 in ((9, 27), (45, 25)):
        for q in range(y0, 55, 4):
            cv.rect(px, q, 1, 2, NIGHT[2])
    one = like(cv)
    stone(one, 26, 22, 21, 17, 18102, [ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5], IVORY[2]], facet=9, bias=0.2, flat=0.9)
    # 뜯긴 밑동은 네모난 조각으로 끝난다
    xc, yc, wob = steps(54, 66, 4, 18103, 8)
    one = pick(like(cv), one, yc + wob * 0.6 + np.abs(xc - 27) * 0.95 < 38)
    n = fbm(x, y, 5, 3, 18104, 2)
    top = np.where(alpha(one).any(0), alpha(one).argmax(0), 99)[None, :]
    lay(one, np.where(y - top < 2, 2, np.where(y - top < 4, 1, 0)), [LEAF[2], LEAF[3], LEAF[4]], alpha(one) & (y - top < 4 + n * 7))
    cv.paste(one.outline(), 0, 0)
    for px, py, s, c in ((17, 41, 4, 3), (28, 43, 5, 2), (36, 38, 3, 3), (24, 50, 2, 3)):
        cv.rect(px - 1, py - 1, s + 2, s + 2, INK).rect(px, py, s, s, ROCK[c]).rect(px, py, s, 1, ROCK[c + 1]).rect(px, py, 1, s, ROCK[c + 1])
    for px, k in ((18, 0), (27, 1), (34, 2)):
        blade(cv, px, int(top[0, px]) + 1, 2, (LEAF[2], LEAF[3], LEAF[4]), 18110 + k)
    cv.dots([(23, 3), (25, 3), (24, 2), (24, 4)], WHITE).px(24, 3, BRASS[2]).px(24, 5, LEAF[1])
    return trim(cv)


# ---------------------------------------------------------------- 왕의 자리

def boar() -> Cv:
    """베껴 온 이야기의 첫 주인. 이미 있는 그림에서 떼어 온다"""
    im = cell("boss_tusk.png", 0, 0, 112, 96)
    return Cv(112, 96).paste(im, 0, 0)


def castle(pr: Pair, cx: int, foot: int, edge: str) -> None:
    """성문과 성벽"""
    w, h = pr.w, pr.h
    x, y = mesh(w, h)

    def put_(fn, fold: float = 0.0) -> None:
        one = Cv(w, h)
        fn(one)
        pr.add(one, sketch(one.copy().recolor({edge: INK}) if edge != INK else one, fold), edge)

    def curtain(one: Cv) -> None:
        for i in range(-52, 53):
            top = foot - 15 + abs(i) // 13
            one.rect(cx + i, top - (3 if i % 8 < 5 else 0), 1, foot - top + 4, IVORY[1])
        lay(one, (fbm(x, y, 7, 3, 18202, 2) > 0.5) * 1.0 + ((x + (y // 4) * 5) % 9 < 1) * -1 + (y % 4 == 0) * -1 + 1, [IVORY[0], IVORY[1], IVORY[2]], alpha(one))

    def base(one: Cv) -> None:
        one.poly([(cx - 17, foot + 2), (cx - 14, foot - 24), (cx + 14, foot - 24), (cx + 17, foot + 2)], IVORY[2])
        m = alpha(one)
        lay(one, 2.0 - (y % 5 == 0) - ((x + (y // 5) * 4) % 9 == 0) - (x > cx + 9) * 1.0, [IVORY[0], IVORY[1], IVORY[2]], m)
        one.rect(cx - 6, foot - 12, 13, 15, NIGHT[1]).oval(cx - 6, foot - 18, 13, 13, NIGHT[1]).rect(cx - 5, foot - 10, 2, 13, LACQ[2]).rect(cx + 4, foot - 10, 2, 13, LACQ[2])

    def hall(one: Cv) -> None:
        one.rect(cx - 13, foot - 33, 27, 10, LACQ[2])
        for i in range(-13, 14, 5):
            one.rect(cx + i, foot - 33, 2, 10, LACQ[4])
        one.rect(cx - 13, foot - 25, 27, 1, TEAL[1])

    def roof_(one: Cv) -> None:
        for i in range(-22, 23):
            u = abs(i) / 22
            lo = foot - 32 - round(3 * u ** 3)
            hi = foot - 44 + round(8 * max(0, (abs(i) - 11) / 11) ** 0.75)
            c = NIGHT[3] if i % 3 else NIGHT[4]
            one.rect(cx + i, min(hi, lo - 1), 1, max(2, lo - hi), c if i < 14 else NIGHT[2]).px(cx + i, lo - 1, STEEL[3] if i % 3 == 0 else NIGHT[1])
        one.rect(cx - 12, foot - 45, 25, 2, STEEL[2]).rect(cx - 12, foot - 45, 25, 1, STEEL[3])

    for fn in (curtain, base, hall, roof_):
        put_(fn)


def moulding(cv: Cv, box: tuple[int, int, int, int], wide: int, right: np.ndarray) -> None:
    """액자 틀. 왼쪽은 금칠을 했고 오른쪽은 맨 나무에 무늬를 연필로만 그려 두었다"""
    x0, y0, x1, y1 = box
    x, y = mesh(cv.w, cv.h)
    d = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(y - y0, y1 - y))
    m = (d >= 0) & (d < wide)
    near = np.stack([y - y0, x - x0, x1 - x, y1 - y]).argmin(0)
    along = np.where((near == 0) | (near == 3), x, y)
    lit = np.array([1.0, 0.7, -0.8, -0.6])[near]
    # 바깥 턱, 골, 구슬 줄, 안쪽 턱
    prof = np.interp(d, [0, 1, 3, 4, 7, 9, wide - 1], [4.2, 3.4, 1.6, 2.6, 3.8, 1.8, 2.8])
    bead = np.hypot((along % 7) - 3, d - 5.6)
    gold = prof + lit * 0.7 + np.where(bead < 2.6, 1.0 - bead * 0.3, 0) - (np.abs(bead - 3) < 0.5) * 1.4
    wood = prof * 0.6 + 1.5 + lit * 0.8 + (np.where((near == 0) | (near == 3), fbm(x, y, 14, 1.4, 18301, 2), fbm(x, y, 1.4, 14, 18302, 2)) - 0.5) * 2.4
    one = like(cv)
    lay(one, clean(np.clip(np.floor(gold), 0, 5)), GILT, m & ~right)
    lay(one, clean(np.clip(np.floor(wood), 0, 5), 2), BARE, m & right)
    lay(one, x * 0, [LEAD], m & right & (np.abs(bead - 2.6) < 0.45))
    lay(one, x * 0, [INK], m & (d < wide) & (d >= wide - 1))
    # 귀퉁이의 이음
    for (cx, cy), (sx, sy) in (((x0, y0), (1, 1)), ((x1, y0), (-1, 1)), ((x0, y1), (1, -1)), ((x1, y1), (-1, -1))):
        for q in range(wide):
            one.px(cx + sx * q, cy + sy * q, DIRT[0] if cx == x0 else DIRT[1])
    over(cv, one)


def boss_on(cv: Cv, cx: int, cy: int, r: int) -> None:
    """액자 귀퉁이의 금 장식"""
    x, y = mesh(cv.w, cv.h)
    a, d = np.arctan2(y - cy, x - cx), np.hypot(x - cx, y - cy)
    paint(cv, 3.2 - (x - cx + y - cy) * 0.14 + np.cos(a * 8) * 0.8, GILT, d < r * (0.86 + 0.14 * np.cos(a * 8)))
    ball(cv, cx, cy, r * 0.42, r * 0.42, [RED[0], RED[1], RED[2], RED[3], GLOW], 0.3, 3, 0.2)


def canvas_art(w: int, h: int) -> Cv:
    """액자 속의 들판. 왼쪽 절반만 칠했고 오른쪽은 모눈 위의 연필 선이다"""
    pr = Pair(w, h)
    x, y = mesh(w, h)
    n = fbm(x, y, 40, 5, 18401, 3)
    sky_ = like(pr.c)
    lay(sky_, clean(np.clip(np.floor(y / 16 + (n - 0.5) * 2.2), 0, 3), 2), [BLUE[3], BLUE[4], STEEL[4], PAPER[3]])
    pr.c.paste(sky_, 0, 0)
    sun(pr, w // 2 + 2, 30, 13)
    puff(pr, [(22, 20, 12, 6), (32, 16, 9, 7), (42, 21, 10, 5)], 18402)
    puff(pr, [(96, 22, 10, 5), (105, 17, 9, 7), (115, 22, 9, 5)], 18403)
    ridge(pr, np.array([46 + 7 * math.sin(i * 0.05 + 1) + 3 * math.sin(i * 0.13) for i in range(w)]), [LEAF[1], TEAL[1], LEAF[2]], 18404)
    castle(pr, 30, 60, NIGHT[0])
    ridge(pr, np.array([60 + 6 * math.sin(i * 0.035 + 3.6) for i in range(w)]), [LEAF[2], LEAF[3], LEAF[4]], 18405)
    ridge(pr, np.array([74 + 4 * math.sin(i * 0.045 + 0.5) for i in range(w)]), [LEAF[3], LEAF[4], GRASS[5]], 18406)
    for i, tx in enumerate((10, 58, 86, 112)):
        s = Pair(w, h)
        trunk(s, [[(tx, 76, 1.8), (tx, 66, 1.4)]], 18410 + i, NIGHT[0])
        crown(s, [(tx + 4, 62, 6, 5, -0.1), (tx - 4, 62, 6, 5, 0.04), (tx, 57, 7, 6, 0.08)], 18420 + i, edge=NIGHT[0])
        pr.add(s.c, s.s, NIGHT[0])
    xc, _, wob = steps(w, h, 6, 18430, 16)
    stage = (xc + wob > w * 0.50) * 1 + (xc + wob > w * 0.60)
    return pr.mix(stage, gridpaper(w, h, 3, 3))


def puff(pr: Pair, blobs: Sequence[tuple[float, float, float, float]], seed: int) -> np.ndarray:
    """뭉게구름. 밑면이 납작하다"""
    one = like(pr.c)
    x, y = mesh(pr.w, pr.h)
    low = max(b[1] + b[3] * 0.62 for b in blobs)
    m, lev = np.zeros((pr.h, pr.w), bool), np.zeros((pr.h, pr.w))
    for i, (cx, cy, rx, ry) in enumerate(blobs):
        d = np.hypot((x - cx) / rx, (y - cy) / ry) + (fbm(x, y, 4, 3, seed + i, 2) - 0.5) * 0.22
        q = (d < 1) & (y <= low)
        lev = np.where(q, 2.7 - (y - cy) / ry * 1.3 - (x - cx) / rx * 0.5, lev)
        m |= q
    m = clean(m.astype(float), 2) > 0
    lay(one, clean(np.clip(np.floor(lev), 0, 3), 2), [STEEL[3], STEEL[4], IVORY[3], WHITE], m)
    lines = like(one)
    hatch(lines, m & (y > low - 3), 4)
    lay(lines, x * 0, [LEAD], border(m))
    pr.add(one, lines, None)
    return m


def sun(pr: Pair, cx: int, cy: int, r: float) -> None:
    x, y = mesh(pr.w, pr.h)
    e = np.hypot(x - cx, y - cy)
    # 햇무리는 하늘의 결을 따라 가로로 풀린다
    d = e + (fbm(x, y, 26, 2.2, 18440, 3) - 0.5) * r * 0.9
    lay(pr.c, x * 0, [STEEL[4]], d < r * 2.2)
    lay(pr.c, x * 0, [IVORY[3]], d < r * 1.85)
    lay(pr.c, x * 0, [GLOW], d < r * 1.55)
    lay(pr.c, x * 0, [FIRE[4]], e + (d - e) * 0.4 < r * 1.24)
    lay(pr.c, np.where(e < r * 0.72, 1.0, 0.0), [BRASS[3], FIRE[4]], e < r)
    lay(pr.c, x * 0, [WHITE], np.hypot(x - cx + r * 0.15, y - cy + r * 0.15) < r * 0.45)
    lay(pr.s, x * 0, [LEAD], np.abs(e - r) < 0.55)
    lay(pr.s, x * 0, [HATCH], np.abs(e - r * 1.35) < 0.5)
    a = np.degrees(np.arctan2(y - cy, x - cx)) % 30
    lay(pr.s, x * 0, [FAINT], (np.minimum(a, 30 - a) < 60 / np.maximum(e, 1) / 2) & (e > r * 1.55) & (e < r * 2.1))


def ridge(pr: Pair, top: np.ndarray, ramp: Sequence[str], seed: int, low: int = 999, fine: float = 9) -> None:
    """둥근 언덕 하나. 등성이는 밝고 내려갈수록 짙다. 밑그림에는 등성이 선과 풀 자국만 남는다"""
    one = like(pr.c)
    x, y = mesh(pr.w, pr.h)
    t = np.round(top)[None, :]
    n = fbm(x, y, fine * 2, fine * 0.35, seed, 3)
    m = (y >= t) & (y < low)
    lay(one, clean(np.clip(np.floor(2.7 - (y - t) / 11 + (n - 0.5) * 2.2 - (np.gradient(top) > 0.12)[None, :] * 0.5), 0, 2), 2), list(ramp), m)
    lines = like(one)
    r = rng(seed)
    lay(lines, x * 0, [LEAD], m & (y == t))
    slope = np.abs(np.diff(np.round(top), prepend=np.round(top)[0])).astype(int)
    for i in range(pr.w):
        if slope[i] > 1:
            lines.rect(i, int(t[0, i]), 1, int(slope[i]), LEAD)
    for _ in range(pr.w // 9):
        i = int(r.integers(0, pr.w - 8))
        j = int(t[0, i] + 4 + r.integers(0, 22))
        lines.line([(i, j), (i + int(r.integers(2, 6)), j + (1 if np.gradient(top)[i] > 0 else -1))], HATCH)
    pr.add(one, pick(like(lines), lines, m), None)


def seat() -> Cv:
    """커다란 액자 틀. 들판 그림을 반만 걸고 테이프로 붙여 놓았다. 왕을 베낀 본이 위에 붙어 있다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 뒤에서 받친 각목
    for pts, s in (([(16, 20), (23, 20), (12, 142), (4, 142)], 1), ([(137, 20), (144, 20), (156, 142), (148, 142)], 2)):
        plank(cv, pts, WOOD, 18500 + s, flat=False)
    box = (10, 13, 149, 126)
    cv.rect(18, 20, 124, 100, SHEET)  # 그림과 틀 사이가 비지 않게 깐다
    cv.paste(canvas_art(121, 94), 20, 22)
    # 그림이 붙은 쪽의 끝이 말려 뒤의 모눈이 보인다
    fold = alpha(like(cv).poly([(20, 116), (20, 96), (46, 116)], WHITE))
    pick(cv, gridpaper(w, h), fold)
    flap = alpha(like(cv).poly([(20, 95), (47, 116), (40, 98)], WHITE))
    paint(cv, 3.4 - (x - 20) * 0.05, [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IVORY[3]], flap)
    xc, yc, wob = steps(w, h, 4, 18510, 18)
    moulding(cv, box, 11, xc + wob > 92)
    for cx, cy in ((16, 19), (16, 120)):
        boss_on(cv, cx, cy, 9)
    # 오른쪽 귀퉁이의 장식은 연필로만 그려 두었다
    for cx, cy in ((143, 19), (143, 120)):
        d, a = np.hypot(x - cx, y - cy), np.arctan2(y - cy, x - cx)
        m = d < 9 * (0.86 + 0.14 * np.cos(a * 8))
        lay(cv, x * 0, [PAPER[2]], m)
        hatch(cv, m & (x - cx + y - cy > 3), 3, PAPER[0])
        lay(cv, x * 0, [LEAD], border(m) | (np.abs(d - 4) < 0.5))
    for cx, cy, deg in ((44, 22, -8), (22, 62, 84), (138, 74, 95)):
        tape(cv, cx, cy, deg, 17, 7)
    portrait(cv, 78, 1)
    ledge(cv, w)
    return trim_ink(cv)


def portrait(cv: Cv, x0: int, y0: int) -> None:
    """베낄 때 보려고 붙여 둔 본: 이야기의 첫 주인의 얼굴"""
    w, h = 58, 45
    card = Cv(w, h).rect(0, 0, w, h, IVORY[3]).rect(2, 2, w - 4, h - 4, BLUE[4]).rect(2, 30, w - 4, h - 32, LEAF[4]).rect(0, h - 1, w, 1, IVORY[2])
    face = Cv(w - 4, h - 4)
    paste_in(face, boar(), 2, -28)
    card.paste(face, 2, 2)
    one = Cv(cv.w, cv.h)
    for i in range(w):
        # 카드가 살짝 기울었다
        one.paste(card.im.crop((i, 0, i + 1, h)), x0 + i, y0 + 2 + i // 20)
    over(cv, one)
    tape(cv, x0 + 28, y0 + 4, -6, 17, 7)


def ledge(cv: Cv, w: int) -> None:
    """액자를 얹은 턱과 그 위의 연장"""
    plank(cv, [(3, 127), (156, 127), (158, 136), (1, 136)], WOOD, 18601, 0.4)
    for px in (14, 52, 106, 145):
        cv.rect(px, 130, 2, 2, STEEL[1]).px(px, 130, STEEL[4])
    # 흘러내려 굳은 물감
    for px, ln, c in ((24, 7, LEAF[4]), (30, 4, LEAF[3]), (64, 6, BLUE[4]), (70, 9, BLUE[3]), (98, 5, FOX[2])):
        cv.rect(px - 1, 127, 5, ln + 1, INK).rect(px, 126, 3, ln, c).px(px + 1, 126 + ln, c)
    for px, s, k in ((9, 6, 0), (20, 4, 1), (143, 4, 2), (152, 5, 3)):
        sprig(cv, px, 144, s, 18610 + k)
    # 턱에 올려 둔 붓통과 몽당연필
    bucket(cv, 128, 127, 8, 13, [LEAF[2], LEAF[3], LEAF[4]], 5, ((-5, 6), (2, 4)))
    one = like(cv).poly([(33, 121), (52, 123), (52, 127), (33, 125)], BRASS[2]).line([(33, 121), (51, 123)], BRASS[3]).poly([(52, 123), (57, 126), (52, 127)], GLOW).px(57, 126, INK).rect(30, 121, 3, 5, ROSE[2])
    over(cv, one)


def props() -> dict[str, Cv]:
    out = {"halftree": halftree(), "blanksign": blanksign(), "tiles": tiles_heap(), "paints": paints(), "lamp0": lamp(0), "lamp1": lamp(1), "floatrock": floatrock(), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 배경

# 칠한 자리가 끝나는 x, 묽게 바른 자리가 끝나는 x, 연필 선이 끊기는 x
DONE, THIN, LAST = 262, 312, 436


def curve(pts: Sequence[Pt], seed: int, rough: float) -> np.ndarray:
    i = np.arange(BW, dtype=float)
    xs, ys = zip(*pts)
    base = np.interp(i, xs, ys)
    k = np.ones(25) / 25
    base = np.convolve(np.pad(base, 12, mode="edge"), k, "valid")
    return base + (fbm(i[None, :], i[None, :] * 0, 9, 9, seed, 2)[0] - 0.5) * rough


def far_view() -> Pair:
    """언덕과 하늘의 칠한 그림과 밑그림"""
    pr = Pair(BW, BH)
    x, y = mesh(BW, BH)
    n = fbm(x, y, 80, 7, 18701, 3)
    lay(pr.c, clean(np.clip(np.floor(y / 21 + (n - 0.5) * 2.6 - 0.1), 0, 3), 2), [BLUE[4], STEEL[3], STEEL[4], PAPER[3]])
    sun(pr, 244, 44, 30)
    puff(pr, [(52, 24, 15, 7), (66, 18, 13, 11), (82, 21, 14, 9), (97, 26, 13, 5)], 18702)
    puff(pr, [(140, 40, 11, 4), (152, 36, 10, 6), (164, 41, 10, 4)], 18703)
    ridge(pr, curve([(0, 62), (60, 56), (120, 66), (170, 60), (240, 70), (310, 58), (380, 66), (430, 57), (480, 62)], 18710, 5), [NIGHT[4], STEEL[2], STEEL[3]], 18711)
    ridge(pr, curve([(0, 74), (70, 78), (140, 70), (210, 82), (290, 74), (360, 80), (420, 70), (480, 78)], 18712, 4), [TEAL[1], LEAF[3], TEAL[2]], 18713)
    castle(pr, 116, 84, NIGHT[1])
    draft = like(pr.c)
    drafted_tower(draft, 371, 84)
    pr.add(draft, draft, None)
    ridge(pr, curve([(0, 84), (60, 82), (130, 87), (190, 92), (240, 88), (300, 90), (370, 82), (430, 86), (480, 82)], 18714, 3), [LEAF[2], LEAF[3], LEAF[4]], 18715)
    grove(pr, ((66, 92, 9), (82, 95, 11), (160, 96, 9), (174, 99, 11), (318, 98, 11), (334, 95, 9), (352, 92, 12), (372, 95, 9), (396, 90, 11)))
    ridge(pr, curve([(0, 98), (80, 99), (150, 101), (240, 100), (320, 101), (400, 98), (480, 98)], 18716, 3), [LEAF[3], LEAF[4], GRASS[5]], 18717)
    return pr


def grove(pr: Pair, items: Sequence[tuple[int, int, int]]) -> None:
    for i, (tx, foot, r) in enumerate(items):
        one = Pair(r * 4, r * 4)
        c, f = r * 2, r * 4 - 2
        trunk(one, [[(c, f, r * 0.2 + 0.6), (c, f - r, r * 0.16 + 0.5)]], 18800 + i, NIGHT[1])
        crown(one, [(c + r * 0.6, f - r * 1.2, r * 0.8, r * 0.7, -0.12), (c - r * 0.6, f - r * 1.2, r * 0.8, r * 0.7, 0.02), (c, f - r * 1.8, r * 0.9, r * 0.85, 0.06)], 18820 + i * 5, edge=LEAF[0])
        big = Pair(BW, BH)
        paste_in(big.c, one.c.outline(LEAF[0]), tx - c, foot - f)
        paste_in(big.s, one.s, tx - c, foot - f)
        pr.add(big.c, big.s, None)


def copy_of_king() -> Cv:
    """왕의 그림에서 몸만 떼어 온다. 바둑판 점의 그림자와 머리 위의 도는 점은 뺀다"""
    box = json.loads((SHEETS / "boss_xtusk.json").read_text(encoding="utf-8"))
    im = cell("boss_xtusk.png", 0, 0, box["fw"], box["fh"])
    a = np.array(im)
    m = a[:, :, 3] > 0
    # 그림자 점은 위아래와 양옆이 비어 있다. 속이 찬 자리에 붙은 것만 남긴다
    core = m.copy()
    for _ in range(3):
        q = np.pad(core, 1).astype(int)
        core &= q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:] >= 2
    # 가장 큰 덩어리(몸) 하나만 고른다
    left, best = core.copy(), np.zeros_like(core)
    while left.any():
        j, i = np.argwhere(left)[0]
        seen, todo = np.zeros_like(core), [(int(j), int(i))]
        while todo:
            y, x = todo.pop()
            if 0 <= y < core.shape[0] and 0 <= x < core.shape[1] and left[y, x]:
                left[y, x], seen[y, x] = False, True
                todo += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
        if seen.sum() > best.sum():
            best = seen
    a[~best] = 0
    foot, x0 = int(np.nonzero(best.any(1))[0][-1]), int(np.nonzero(best.any(0))[0][0])
    out = Cv(150, 100)
    paste_in(out, Cv(*im.size).paste(Image.fromarray(a, "RGBA"), 0, 0), 4 - x0, 96 - foot)
    return out


def copied(cv: Cv) -> None:
    """베끼다 만 왕. 앞몸은 다 칠했고 엉덩이는 밑그림뿐이다"""
    one = Pair(150, 100)
    body = copy_of_king()
    # 털 한 올마다 선을 그으면 엉킨다. 테두리만 남기고 그늘진 배와 허벅지에 빗금을 친다
    lines, m = sketch(body), alpha(body)
    y = mesh(150, 100)[1]
    under = m & ~border(m) & (((y > 62) & (y < 71)) | ((y > 44) & (y < 50)) | (y > 86))
    hatch(lines, under & (np.array(lines.im)[:, :, 3] == 0), 3, FAINT)
    one.add(body, lines, None)
    xc, yc, wob = steps(150, 100, 6, 18901, 14)
    stage = (xc + wob > 78) * 1 + (xc + wob > 98)
    # 모눈이 몸을 가로지르면 연필 선이 묻힌다. 몸은 흰 종이로 비워 둔다
    out = one.mix(stage, Cv(150, 100).rect(0, 0, 150, 100, IVORY[3]))
    paste_in(cv, out, 170, 7)
    # 빠진 조각은 엉덩이 뒤에 떠 있다
    for px, py, s, c in ((281, 24, 7, DIRT[2]), (316, 26, 5, DIRT[3])):
        cv.rect(px - 1, py - 1, s + 2, s + 2, INK).rect(px, py, s, s, c).rect(px, py, s, 1, DIRT[4]).rect(px, py + s - 1, s, 1, DIRT[1])


def ladder(cv: Cv, x0: int, y0: int, x1: int, y1: int) -> None:
    """엉덩이를 마저 칠하려고 기대 둔 사다리와 물감통"""
    one = like(cv)
    n = y1 - y0
    for q in range(n + 1):
        px = round(x0 + (x1 - x0) * q / n)
        wide = 9 + q // 14
        one.rect(px, y0 + q, 2, 1, DIRT[3]).rect(px + 1, y0 + q, 1, 1, DIRT[1]).rect(px + wide, y0 + q, 2, 1, DIRT[3]).rect(px + wide + 1, y0 + q, 1, 1, DIRT[1])
        if q % 8 == 5:
            one.rect(px + 2, y0 + q, wide - 2, 2, DIRT[4]).rect(px + 2, y0 + q + 1, wide - 2, 1, DIRT[2])
    cv.paste(one.outline(), 0, 0)
    pail = Cv(26, 26)
    bucket(pail, 12, 21, 6, 10, [DIRT[1], DIRT[2], DIRT[3]], 7, ((-3, 5), (2, 3)))
    paste_in(cv, pail, x0 + 1, y0 + 6)


def drafted_tower(cv: Cv, cx: int, foot: int) -> None:
    """아직 연필로만 세워 둔 삼층 누각. 가운데 축과 처마를 맞춘 선이 남아 있다"""
    one = like(cv)
    y0 = foot
    guides = []
    for half, tall, eave in ((11, 9, 17), (8, 7, 13), (5, 6, 10)):
        one.rect(cx - half, y0 - tall, half * 2 + 1, tall + 1, LEAD).rect(cx - half + 1, y0 - tall + 1, half * 2 - 1, tall - 1, IVORY[3])
        for q in range(-half + 4, half - 1, 4):
            one.rect(cx + q, y0 - tall + 1, 1, tall - 1, FAINT)
        # 오른쪽 그늘의 빗금
        for q in range(tall - 1):
            for p in range(half // 2 + 1, half):
                if (p + q) % 3 == 0:
                    one.px(cx + p, y0 - tall + 1 + q, FAINT)
        y0 -= tall
        guides.append((y0 - 1, eave))
        roof_ = like(cv).poly([(cx - eave, y0 - 2), (cx - eave + 5, y0 - 3), (cx - half + 3, y0 - 6), (cx + half - 3, y0 - 6), (cx + eave - 5, y0 - 3), (cx + eave, y0 - 2), (cx + eave - 3, y0), (cx - eave + 3, y0)], IVORY[3])
        m = alpha(roof_)
        x = mesh(cv.w, cv.h)[0]
        lay(roof_, x * 0, [FAINT], m & ((x - cx) % 3 == 0))
        lay(roof_, x * 0, [LEAD], border(m))
        one.paste(roof_, 0, 0)
        y0 -= 6
    one.rect(cx, y0 - 3, 1, 3, LEAD).rect(cx - 1, y0 - 2, 3, 1, LEAD)
    for gy, eave in guides:
        for p in (*range(cx - eave - 9, cx - eave - 1, 2), *range(cx + eave + 2, cx + eave + 10, 2)):
            one.px(p, gy, FAINT)
    for q in range(y0 - 10, y0 - 3, 2):
        one.px(cx, q, FAINT)
    cv.paste(one, 0, 0)


def cut_cloud(cv: Cv) -> None:
    """밑그림 하늘에 혼자 다 칠한 구름. 한 귀퉁이가 네모나게 잘려 옆으로 빠졌다"""
    pr = Pair(BW, BH)
    m = puff(pr, [(352, 32, 17, 8), (368, 24, 15, 13), (386, 27, 16, 11), (402, 33, 14, 7)], 18950)
    cv.paste(pr.c.outline(NIGHT[4]), 0, 0)
    hole = np.zeros((BH, BW), bool)
    hole[14:32, 374:392] = True
    keep = pick(like(cv), pr.c, hole)
    pick(cv, gridpaper(BW, BH), hole & m)
    lay(cv, m * 0.0, [LEAD], hole & m & (border(hole) & ((np.indices(m.shape).sum(0) % 4) < 3)))
    piece = Cv(20, 20).rect(0, 0, 20, 20, NIGHT[4]).rect(1, 1, 18, 18, BLUE[4]).paste(keep.im.crop((374, 14, 392, 32)), 1, 1)
    cv.paste(piece, 408, 44)


def sheet_edge(cv: Cv) -> None:
    """모눈종이 두 장을 이어 붙인 자리와, 잘린 구름 조각을 붙잡은 테이프"""
    x, y = mesh(BW, BH)
    seam = 432 + np.round((y - 60) * 0.03)
    for k, c in enumerate((PAPER[0], PAPER[1], PAPER[2])):
        lay(cv, x * 0, [c], (x == seam + k) & (y > 16) & (y < 106))
    for cx, cy, deg in ((433, 28, 4), (433, 66, -5), (409, 46, -42)):
        tape(cv, cx, cy, deg, 17, 7, NIGHT[1])


def ground(cv: Cv) -> None:
    """싸우는 풀밭. 가운데는 조용하고 오른쪽 끝에서만 네모나게 빠진다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    g = fbm(u, v, 24, 4, 19001, 3)
    turf_ = Cv(BW, BH)
    lev = 2 + (g > 0.60).astype(float) - (g < 0.37) - (y < 107 + g * 8)
    lay(turf_, clean(np.clip(lev, 0, 3), 3), [GRASS[4], LEAF[3], LEAF[4], GRASS[5]])
    cu, cw = 9.0, 4.2
    iu, iv = np.floor(u / cu).astype(int), np.floor(v / cw).astype(int)
    d = 9000 / ((iv + 0.5) * cw)
    xc, yc = 240 + (iu + 0.5) * cu * d / 100, 52 + d
    rnd = rng(19002).random((90, 150))[iv % 90, iu % 150]
    # 사람이 다녀 닳은 흙. 가장자리가 네모난 칸으로 끊기고, 바랜 풀빛 칸이 그 사이를 잇는다
    wear = 1 - (np.abs(xc - 236) / 184) ** 2.4 - (np.abs(yc - 178) / 56) ** 2.4 + (rnd - 0.5) * 0.62
    s = fbm(u, v, 26, 3, 19003, 3)
    lay(turf_, x * 0, [GRASS[5]], (wear > -0.16) & (y > 112))
    worn = wear > 0.14
    road_ = Cv(BW, BH)
    lay(road_, clean((s > 0.40).astype(float) + (s > 0.68), 3), [DIRT[4], PAPER[1], PAPER[1]])
    pick(turf_, road_, worn)
    # 흔들림이 크면 조각이 따로 떨어져 찢긴 자국으로 보인다. 한 덩어리로 이어지게 둔다
    gone = (xc + (rnd - 0.5) * 30 + (yc - 170) * 0.30 > 446) & (y >= 102)
    pick(cv, turf_, (y >= 104) & ~gone)
    # 드러난 종이의 모눈은 땅을 따라 눕는다
    sheet_ = Cv(BW, BH).rect(0, 0, BW, BH, SHEET)
    # 끝으로 갈수록 세로줄이 눕는다. 옆과 위의 칸 번호를 함께 견줘야 줄이 점으로 끊기지 않는다
    lay(sheet_, x * 0, [RULE], (iu != np.roll(iu, 1, 1)) | (iu != np.roll(iu, 1, 0)))
    lay(sheet_, x * 0, [HATCH], (iv != np.roll(iv, 1, 0)) & (iv % 2 == 0) | (iu % 4 == 0) & (iu != np.roll(iu, 1, 0)))
    pick(cv, sheet_, (y >= 104) & gone)
    under = gone & ~np.roll(gone, 1, 0) & (y > 105)
    for k, c in enumerate((LEAF[2], DIRT[2], PAPER[1])):
        lay(cv, x * 0, [c], np.roll(under, k, 0) & gone)
    side = gone & ~np.roll(gone, 1, 1) & (y > 105)
    lay(cv, x * 0, [LEAF[2]], side)
    r = rng(19010)
    yy = 110.0
    while yy < BH + 6:
        q = (yy - 60) / 45
        xx = r.uniform(-10, 0)
        while xx < BW:
            px, py = int(xx), int(yy + r.uniform(-1.6, 1.6) * q)
            if 0 <= px < BW and py < BH and not worn[py, px] and not gone[py, px] and r.random() < 0.42:
                blade(cv, px, py, max(1, round(q * r.uniform(0.5, 0.9))), (LEAF[2], LEAF[3], LEAF[3]), int(r.integers(1 << 30)))
            xx += (8 + q * 9) * r.uniform(0.6, 1.4)
        yy += 4 + q * 4


def side_wall(cv: Cv, flip: bool) -> None:
    """양옆에서 다가오는 돌담. 왼쪽은 다 칠했고 오른쪽은 밑그림만 있다"""
    w, h = 84, 74
    x, y = mesh(w, h)
    r = rng(19101)
    j = [(r.random((20, 20)) - 0.5) * 0.7 for _ in range(2)]
    ci, cj, f1, f2, dx, dy = worley(x / 15 + 3, y / 11 + 3, *j)
    pr = masonry(w, h, r.random((20, 20))[cj, ci], (f2 - f1) * 1.2, dx, dy, 0.6 - y / 90)
    top = np.interp(np.arange(w), [0, 30, 31, 56, 57, 84], [6, 9, 18, 20, 32, 34]) + (fbm(x, x * 0, 5, 5, 19102, 2)[0] - 0.5) * 4
    foot = 62 - np.arange(w) * 0.12
    m = (y >= top[None, :]) & (y < foot[None, :]) & (x < 74)
    xc, yc, wob = steps(w, h, 6, 19103, 26)
    stage = np.zeros((h, w), int) if not flip else (yc + (74 - xc) * 0.5 + wob > 34) * 1 + (yc + (74 - xc) * 0.5 + wob > 46)
    under = gridpaper(w, h)
    one = pick(Cv(w, h), pr.mix(stage, under), m)
    thick = 4 + fbm(x, x * 0, 3, 9, 19104, 1)[0] * 6
    tuft_ = m & (y < (top + thick)[None, :])
    lay(one, 3 - np.clip(np.floor((y - top[None, :]) / 1.8), 0, 3), [LEAF[1], LEAF[2], LEAF[3], LEAF[4]], tuft_)
    q = np.pad(alpha(one), 1)
    rim_ = ~alpha(one) & (q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:])
    lay(one, x * 0, [INK if not flip else NIGHT[2]], rim_)
    for px in range(4, 74, 7):
        blade(one, px, int(foot[px]) + 3, 4, (LEAF[1], LEAF[2], LEAF[3]), 19110 + px)
    paste_in(cv, one.flip() if flip else one, BW - w if flip else 0, 72)


def standing(cv: Cv, one: Cv, x: int, foot: int) -> None:
    shade_at(cv, x, foot - 1, round(one.w * 0.9), 7)
    paste_in(cv, one, x - one.w // 2, foot - one.h + 1)


def shade_at(cv: Cv, cx: int, cy: int, w: int, h: int) -> None:
    """소품 발치의 그늘. 반투명을 쓰지 않으므로 한 단계 짙은 색으로 바꾼다"""
    x, y = mesh(cv.w, cv.h)
    m = ((x - cx) / (w / 2)) ** 2 + ((y - cy) / (h / 2)) ** 2 < 1
    pick(cv, cv.recolor({LEAF[4]: LEAF[3], GRASS[5]: LEAF[3], LEAF[3]: LEAF[2], PAPER[1]: DIRT[3], DIRT[4]: DIRT[3], SHEET: PAPER[2], RULE: PAPER[1]}), m)


def warm(cv: Cv, cx: int, cy: int) -> None:
    """등 아래에 떨어진 빛. 불빛처럼 네모나게 어긋났다"""
    y = mesh(BW, BH)[1]
    xc, yc, wob = steps(BW, BH, 4, 19201, 0.22)
    d = np.hypot((xc - cx) / 34, (yc - cy) / 11) + wob
    pick(cv, cv.recolor({LEAF[4]: PAPER[1], GRASS[5]: PAPER[1], LEAF[3]: GRASS[5], PAPER[1]: PAPER[2], DIRT[4]: PAPER[2]}), (d < 0.95) & (y > 112))


def bg(ps: dict[str, Cv]) -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    pr = far_view()
    xc, yc, wob = steps(BW, BH, 8, 19301, 34)
    # 하늘은 위에서부터 칠해 내려와 윗단이 오른쪽 끝까지 이어진다
    p = xc + wob - np.clip(15 - yc, 0, 15) * 40
    stage = (p > DONE) * 1 + (p > THIN)
    pick(cv, pr.mix(stage, gridpaper(BW, BH)), y < 112)
    # 오른쪽 끝으로 갈수록 연필 선도 끊기고 모눈만 남는다
    pick(cv, gridpaper(BW, BH), (xc + wob * 1.6 > LAST) & (y < 112) & (yc > 15))
    cv.rect(0, 0, BW, 3, BLUE[4])
    copied(cv)
    ladder(cv, 297, 36, 314, 103)
    cut_cloud(cv)
    sheet_edge(cv)
    ground(cv)
    side_wall(cv, False)
    side_wall(cv, True)
    warm(cv, 78, 166)
    warm(cv, 404, 168)
    get = lambda n: ps[f"{ID}_{n}"]
    for n, px, foot in (("halftree", 32, 180), ("lamp0", 80, 166), ("tiles", 32, 236), ("lamp1", 402, 168), ("blanksign", 452, 172), ("paints", 446, 236)):
        standing(cv, get(n), px, foot)
    for px, s, k in ((2, 7, 0), (66, 5, 1), (74, 6, 2), (404, 6, 3), (412, 5, 4), (478, 7, 5)):
        blade(cv, px, 240, s, (LEAF[1], LEAF[2], LEAF[3]), 19310 + k)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
WAY = {(5, 6), (5, 7), (5, 8), (6, 8), (6, 9), (5, 9), (6, 6), (6, 7), (6, 10), (6, 11), (6, 12), (5, 10), (5, 11), (5, 12)} | {(i, j) for i in range(7, 15) for j in (6, 9)} | {(13, 7), (13, 8), (14, 7), (14, 8), (14, 10), (14, 11), (14, 12)}


def mob(k: int) -> Image.Image:
    """이 사냥터의 몹. 아직 없으면 본보기가 된 몹을 세운다"""
    name = f"mobs_{ID}.png"
    return cell(name if (OUT / name).exists() else "mobs_frogpond.png", 0, k % 4, 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리"""
    name = "boss_xtusk" if (OUT / "boss_xtusk.png").exists() and (SHEETS / "boss_xtusk.json").exists() else "boss_tusk"
    box = json.loads((SHEETS / f"{name}.json").read_text(encoding="utf-8"))
    return cell(f"{name}.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(10900)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    way = {p for p in WAY if not solid(*p)}
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            else:
                if (i, j) in way:
                    near = [(i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j)]
                    mask = sum(1 << k for k, p in enumerate(near) if p not in way and not solid(*p))
                    name = f"edge{mask}" if mask else f"path{r.integers(4)}"
                else:
                    name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    cv.im.alpha_composite(dark)
    things = [(ps[f"{ID}_{n}"].im, i, j) for n, i, j in (
        ("seat", 11, 3), ("lamp0", 7, 3), ("lamp1", 16, 6), ("halftree", 4, 5), ("floatrock", 15, 9), ("blanksign", 4, 7), ("paints", 15, 7),
        ("halftree", 12, 9), ("tiles", 8, 9), ("lamp0", 4, 9), ("paints", 13, 10), ("floatrock", 8, 10))]
    things.append((chest(False).im, 11, 7))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 5), (9, 7), (6, 6), (7, 8)))]
    things += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (15, 10), (12, 8), (4, 8)))]
    boss, ox, oy = lord()
    if king:
        things.append((boss, 11, 4))
    for im, i, j in sorted(things, key=lambda q: q[2]):
        px, py = i * T + 12, (j + 2) * T + 21
        if im is boss:
            shade_oval(cv, px, py, 60, 12)
            paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
            continue
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(back: Cv, king: bool) -> Cv:
    """king이면 왕과 몹 셋, 아니면 몹 다섯"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), 32, 61, px, py) for k, (px, py) in enumerate(((198, 176), (196, 226), (132, 138), (128, 206)))]
    if king:
        who.append((*lord(), 336, 200))
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((1, 262, 150), (2, 254, 196), (0, 268, 230))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 길, 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 9), rng(10950)
    for j in range(9):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 11 else f"{ID}_path{r.integers(4)}" if i < 16 else f"{ID}_top{r.integers(2)}"], i * T, j * T)
    return cv


def wide_bg(back: Cv) -> Cv:
    """넓은 화면처럼 좌우로 뒤집어 이어 붙인 배경"""
    cv = Cv(BW * 2, BH)
    return cv.paste(back.flip(), -BW // 2, 0).paste(back, BW // 2, 0).paste(back.flip().im.crop((0, 0, BW // 2, BH)), BW * 3 // 2, 0)


def gather(out: Path) -> None:
    """미리보기를 한 장에 모은다"""
    ims = {n: Image.open(out / f"{n}.png") for n in ("map", "map_seat", "tiles", "battle", "battle_king", "props")}
    gap = 12
    left = max(ims[n].width for n in ("map", "map_seat", "tiles"))
    wide = left + gap + max(ims[n].width for n in ("battle", "battle_king", "props"))
    cols = (("map", "map_seat", "tiles"), 0), (("battle", "battle_king", "props"), left + gap)
    tall = max(sum(ims[n].height + gap for n in names) for names, _ in cols)
    big = Image.new("RGB", (wide, tall), NIGHT[0])
    for names, x0 in cols:
        at = 0
        for n in names:
            big.paste(ims[n], (x0, at))
            at += ims[n].height + gap
    big.save(out / "all.png")


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("path", 4)) for i in range(n)} | {f"{ID}_edge{i}" for i in range(1, 16)}
PROP_SIZES = {"halftree": (72, 80), "blanksign": (44, 50), "tiles": (62, 46), "paints": (60, 62), "lamp0": (38, 60), "lamp1": (38, 60), "floatrock": (54, 66), "seat": SEAT}


def main() -> None:
    ts, ps = tiles(), props()
    back = bg(ps)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=PAPER[1])
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_seat.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(wide_bg(back).im, out / "bg_wide.png", 2)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(plain_field(ts).im, out / "field.png", 3)
        gather(out)
    if set(ts) != TILE_NAMES:
        raise ValueError(f"타일 이름이 규격과 다름: {set(ts) ^ TILE_NAMES}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"{ID}_{k}": v for k, v in PROP_SIZES.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError(f"bg_{ID}: 빈 픽셀 또는 크기 오류")
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    for im, n in ((tim, f"tiles_{ID}"), (pim, f"props_{ID}"), (back.im, f"bg_{ID}")):
        check(im, n)
    flat_top(back, f"bg_{ID}")
    save(tim, f"tiles_{ID}.png", tpos)
    save(pim, f"props_{ID}.png", ppos)
    save(back.im, f"bg_{ID}.png")


if __name__ == "__main__":
    main()
