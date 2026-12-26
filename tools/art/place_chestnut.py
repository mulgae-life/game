"""곁 사냥터 "밤나무 골"(chestnut)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_chestnut.py [미리보기 폴더]
- 출력: public/assets/의 tiles_chestnut·props_chestnut(png, json)과 bg_chestnut.png
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 싸움을 그곳에 저장
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, Cv, atlas, preview, save
from region_goblin import cell, grain, shade_oval
from world import (BH, BW, HORIZON, T, alpha, check, clean, clipped, fbm, flat_top, foliage, ground_uv, ink, lay, mesh,
                   paste_in, pebble, rng, rock_field, rock_levels, spots, tile_noise, tube)

GRASS, LEAF, DIRT, ROCK, HAIR = PAL["grass"], PAL["leaf"], PAL["dirt"], PAL["rock"], PAL["hair"]
BRASS, FIRE, FOX, LACQ, PAPER = PAL["brass"], PAL["fire"], PAL["fox"], PAL["lacquer"], PAL["paper"]
IVORY, ROSE, RED, PURPLE, STEEL = PAL["ivory"], PAL["rose"], PAL["red"], PAL["purple"], PAL["steel"]
NIGHT, TEAL = PAL["night"], PAL["teal"]
GLOW = PAL["glow"][0]
ID = "chestnut"
Pt = tuple[float, float]
Ramp = Sequence[str]

# 모두 어두운 색에서 밝은 색 순서
NUT = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
VELVET = [DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
# 왕의 밤송이가 금빛이라 소품의 밤송이는 풋빛으로 둔다
HUSK = [LEAF[0], GRASS[1], GRASS[3], GRASS[5], BRASS[3]]
FRESH = [GRASS[1], LEAF[2], LEAF[3], LEAF[4], BRASS[3]]
GOLDEN = [LACQ[1], FOX[0], BRASS[1], FOX[2], BRASS[2], BRASS[3]]
BARK = [HAIR[0], DIRT[0], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
ROOT = [ROCK[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
SLATE = [ROCK[0], HAIR[1], HAIR[2], HAIR[2], IVORY[0], IVORY[1]]


# ---------------------------------------------------------------- 함께 쓰는 붓

def over(cv: Cv, one: Cv, line: str = INK) -> Cv:
    """이미 있는 그림 위에 얹는다. 겹치는 자리에는 line 색 테두리를 두른다"""
    a = np.pad(alpha(one), 1)
    ring = (np.roll(a, 1, 0) | np.roll(a, -1, 0) | np.roll(a, 1, 1) | np.roll(a, -1, 1)) & ~a
    lay(cv, np.zeros((cv.h, cv.w)), [line], ring[1:-1, 1:-1] & alpha(cv))
    return cv.paste(one, 0, 0)


def like(cv: Cv) -> Cv:
    return Cv(cv.w, cv.h)


def thorn(cv: Cv, a: Pt, b: Pt, c: str, dark: str | None = None) -> None:
    """a에서 b로 돋은 가는 가시 하나. dark를 주면 밑동이 두 줄로 굵다"""
    p, q = (round(a[0]), round(a[1])), (round(b[0]), round(b[1]))
    if dark:
        dx, dy = q[0] - p[0], q[1] - p[1]
        off = (1, 0) if abs(dy) >= abs(dx) else (0, 1)
        m = (round(p[0] + dx * 0.6), round(p[1] + dy * 0.6))
        cv.line([(p[0] + off[0], p[1] + off[1]), (m[0] + off[0], m[1] + off[1])], dark)
    cv.line([p, q], c)


def spike(cv: Cv, x: float, y: float, nx: float, ny: float, ln: float, w: float, lev: int, ramp: Ramp) -> None:
    """커다란 밤송이의 굵은 가시. 왼쪽 위를 보는 면은 밝고 맞은편은 어둡다"""
    k = math.hypot(nx, ny)
    nx, ny = nx / k, ny / k
    px, py = -ny * w / 2, nx * w / 2
    if px * 0.6 + py * 0.8 > 0:
        px, py = -px, -py
    tip = (round(x + nx * ln), round(y + ny * ln))
    lit, shade = (round(x + px), round(y + py)), (round(x - px), round(y - py))
    cv.poly([lit, tip, shade], ramp[lev])
    cv.line([shade, tip], ramp[max(lev - 2, 0)]).line([lit, tip], ramp[min(lev + 1, len(ramp) - 1)])


def burr(cv: Cv, cx: float, cy: float, r: float, ln: float, seed: int, ramp: Ramp = HUSK, n: int = 40, squash: float = 1.0, bold: bool = False) -> None:
    """가시가 돋은 밤송이. 가장자리부터 가운데 차례로 심어 앞의 가시가 뒤의 가시를 덮는다"""
    cv.oval(round(cx - r), round(cy - r * squash), round(r * 2) + 1, round(r * squash * 2) + 1, ramp[0])
    j = rng(seed)
    quills = []
    for k in range(n):
        z = (k + 0.5) / n
        a = k * 2.399963 + j.uniform(-0.2, 0.2)
        s = math.sqrt(max(0, 1 - z * z))
        quills.append((z, math.cos(a) * s, math.sin(a) * s))
    for z, nx, ny in quills:
        bx, by = cx + nx * r * 0.82, cy + ny * r * 0.82 * squash
        l = ln * j.uniform(0.8, 1.2)
        lev = int(np.clip(round(2.4 - nx * 1.3 - ny * 1.5 + j.uniform(-0.4, 0.4)), 1, 4))
        thorn(cv, (bx, by), (bx + nx * l - z * l * 0.15, by + ny * l + z * l * 0.45), ramp[lev], ramp[max(lev - 2, 0)] if bold else None)


def nut(cv: Cv, cx: float, cy: float, rx: float, ry: float, rot: float = 0.0, ramp: Ramp = NUT, pale: bool = True) -> None:
    """알밤 한 톨. 위는 뾰족하고 밑동은 옅다. rot은 오른쪽으로 기운 각도(라디안)"""
    x, y = mesh(cv.w, cv.h)
    c, s = math.cos(rot), math.sin(rot)
    u, v = ((x - cx) * c + (y - cy) * s) / rx, (-(x - cx) * s + (y - cy) * c) / ry
    half = np.interp(v, [-1.25, -0.95, -0.55, 0.1, 0.6, 1.0], [0.0, 0.32, 0.80, 1.0, 0.88, 0.46])
    m = (np.abs(u) <= half) & (np.abs(v) <= 1.25) & (v <= 1.0)
    lay(cv, np.clip(np.floor(2.9 - (x - cx) / rx * 1.2 - (y - cy) / ry * 0.9), 0, len(ramp) - 1), ramp, m)
    if pale:
        lay(cv, np.clip(np.floor(2.6 - (x - cx) / rx * 1.4), 0, 2), [PAPER[0], PAPER[1], PAPER[3]], m & (v > 0.62))
    if rx >= 2.4:
        cv.px(round(cx - rx * 0.42), round(cy - ry * 0.28), FOX[3])
    if rx >= 4:
        cv.px(round(cx - rx * 0.42), round(cy - ry * 0.28) - 1, GLOW).px(round(cx - rx * 0.42) + 1, round(cy - ry * 0.28) - 1, FOX[3])


def split_burr(cv: Cv, cx: float, cy: float, r: float, ln: float, seed: int, nuts: int = 2, ramp: Ramp = HUSK, line: str = INK) -> None:
    """입을 벌려 알밤이 보이는 밤송이"""
    burr(cv, cx, cy, r, ln, seed, ramp, 46 if r > 6 else 30, 0.92, r > 7)
    w, h = r * 0.80, r * 0.62
    cv.oval(round(cx - w), round(cy - h * 0.7), round(w * 2) + 1, round(h * 1.7) + 1, PAPER[1])
    cv.oval(round(cx - w), round(cy - h * 0.7), round(w * 2), round(h * 1.6), PAPER[3])
    cv.oval(round(cx - w) + 1, round(cy - h * 0.7) + 1, round(w * 2) - 1, round(h * 1.7) - 1, LACQ[0])
    for k in range(nuts):
        one = like(cv)
        off = (k - (nuts - 1) / 2) * r * 0.66
        nut(one, cx + off, cy + h * 0.16, r * 0.40 if nuts > 1 else r * 0.52, r * 0.48, off / r * 0.5, pale=False)
        over(cv, one, line)


def whorl(cv: Cv, cx: float, cy: float, r: float, turn: float, cols: tuple[str, str, str], n: int = 6, wide: float = 0.24) -> None:
    """밤나무 잎차례. 길쭉한 잎이 한 점에서 부채꼴로 돈다. cols는 어두운 색부터"""
    x, y = mesh(cv.w, cv.h)
    for k in range(n):
        a = turn + k * 2 * math.pi / n
        ca, sa = math.cos(a), math.sin(a)
        u, v = ((x - cx) * ca + (y - cy) * sa) / r, (-(x - cx) * sa + (y - cy) * ca) / r
        m = (u > 0.08) & (u < 1) & (np.abs(v) < wide * np.sin(np.pi * np.clip(u, 0, 1) ** 1.25))
        lit = -ca * 0.6 - sa * 0.8
        lay(cv, x * 0, [cols[2] if lit > 0.35 else cols[1] if lit > -0.45 else cols[0]], m)


# ---------------------------------------------------------------- 타일

FALLEN = [["ab.", ".bc"], ["a.", "bb", ".c"], [".a", "bb", "c."], ["ab", "bc"], [".ab", "bc."], ["a.b", ".bc"]]
STEMS = [["l..", "ml.", ".md"], ["..l", ".lm", "dm."], ["l.l", "mlm", ".d."], [".l", "lm", "d."]]
LEAFY = [(BRASS[2], BRASS[1], DIRT[1]), (FOX[2], FOX[1], DIRT[0]), (BRASS[2], BRASS[1], BRASS[0]), (FOX[1], LACQ[3], DIRT[0])]
FLOOR = [DIRT[0], BRASS[0], DIRT[2]]
# 풀밭에 오래 누워 빛이 바랜 잎. 바닥과 밝기가 가깝다
LONG = [["...ab", ".abbc", "abbc.", "cc..."], ["ab...", "bbbc.", ".cbbc", "...cc"], [".aabb.", "abbbbc", ".cccc."]]
FADED = [(DIRT[2], DIRT[2], DIRT[0]), (BRASS[1], DIRT[2], DIRT[0]), (LACQ[3], LACQ[2], DIRT[0])]
# 타일의 경계를 걸치는 풀과 잎. 모든 변종이 같은 자리에 두어 가장자리가 비지 않는다
CROSSING = [(22, 4, 0), (23, 16, 2), (5, 22, 1), (15, 23, 3)]


def fallen(cv: Cv, x: int, y: int, k: int, cols: tuple[str, str, str]) -> None:
    cv.grid(x, y, FALLEN[k % len(FALLEN)], dict(zip("abc", cols)))


def blades(cv: Cv, x: int, y: int, k: int, dry: bool) -> None:
    cv.grid(x, y, STEMS[k % 4], {"l": BRASS[1] if dry else GRASS[3], "m": GRASS[2], "d": DIRT[0]})


def turf(var: int) -> Cv:
    """낙엽이 내려앉은 갈색 풀밭. 밝기가 비슷한 두 갈색을 섞어 칸이 드러나지 않게 한다"""
    cv = Cv(T, T)
    n = grain(4, 6, 8011, var) * 0.6 + grain(8, 12, 8012, var) * 0.4
    lay(cv, clean((n > 0.52).astype(float), 2), [BRASS[0], DIRT[1]])
    for cx, cy, k in CROSSING:
        for i in (0, -T):
            for j in (0, -T):
                blades(cv, cx + i, cy + j, k, k % 2 == 0)
    far = [p for p in spots(8100 + var, 12, 0, T - 5, 5.6) if all(math.hypot((p[0] - q[0] + 12) % T - 12, (p[1] - q[1] + 12) % T - 12) > 4 for q in CROSSING)]
    for i, (x, y) in enumerate(far):
        if i == 0:
            cv.grid(x, y, LONG[var % 3], dict(zip("abc", FADED[var % 3])))
        elif i in (1, 2):
            fallen(cv, x, y, i + var, LEAFY[(i * 2 + var) % 4] if i == 1 else FADED[(var + 1) % 3])
        else:
            blades(cv, x, y, i + var, i % 3 != 0)
    return cv


def extra(var: int) -> Cv:
    cv = turf(var + 6)
    if var == 0:
        # 벌어진 밤송이
        one = like(cv)
        split_burr(one, 11.5, 11.5, 6, 3.4, 8201, 2, FRESH, LACQ[0])
        over(cv, one, DIRT[0])
        cv.line([(7, 19), (16, 19)], DIRT[0])
    else:
        for x, y, r in ((8, 9, -0.5), (15, 14, 0.7)):
            one = like(cv)
            nut(one, x, y, 3.7, 3.7, r)
            cv.line([(x - 2, y + 5), (x + 4, y + 5)], DIRT[0])
            over(cv, one, LACQ[0])
        fallen(cv, 14, 5, 0, LEAFY[0])
        fallen(cv, 5, 17, 3, LEAFY[1])
    return cv


def lane(var: int, plain: bool = False) -> Cv:
    """낙엽을 쓸어 낸 흙길. 가로로 비질한 자국이 남았다"""
    cv = Cv(T, T)
    n = grain(3, 8, 8023, var)
    # 전투 배경의 마당과 같은 흙빛
    lay(cv, clean((n > 0.42).astype(float), 2), [DIRT[3], PAPER[0]])
    r = rng(8030 + var)
    # 옆 칸으로 넘어가는 자국 둘은 모든 변종이 함께 쓴다
    marks = [(20, 7, 6), (20 - T, 7, 6), (21, 18, 5), (21 - T, 18, 5)]
    for row in r.permutation(6)[:3]:
        x, ln = int(r.integers(5, 12)), int(r.integers(4, 8))
        marks.append((x, int(row) * 4 + int(r.integers(0, 2)), ln))
    for x, y, ln in marks:
        cv.line([(x, y), (x + ln, y)], DIRT[2]).line([(x + 1, y + 1), (x + ln + 1, y + 1)], DIRT[4])
    if not plain:
        x, y = spots(8050 + var, 1, 3, T - 8, 1)[0]
        if var % 2:
            pebble(cv, x, y, [DIRT[2], DIRT[3], DIRT[4], PAPER[2]], big=var == 1)
        else:
            fallen(cv, x, y, var, (FOX[2], FOX[1], DIRT[2]))
    return cv


EDGE_SEED = 8633


def lane_edge(mask: int) -> Cv:
    """풀밭과 닿는 쪽에 쓸린 낙엽이 쌓인 길. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽"""
    cv, g = lane(mask % 4, plain=True), turf((0, 3, 5)[mask % 3])
    x, y = mesh(T, T)
    n = tile_noise(6, EDGE_SEED, mask)
    wob = 3.4 + (n - 0.5) * 7
    near = np.full(x.shape, 99.0)
    for bit, d in ((1, y), (2, T - 1 - x), (4, T - 1 - y), (8, x)):
        if mask & bit:
            near = np.minimum(near, d)
    for bits, (cx, cy) in ((3, (16, 7)), (6, (16, 16)), (12, (7, 16)), (9, (7, 7))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 8 - np.hypot(x - cx, y - cy)), near)
    grown = clean((near < wob).astype(float), 2) > 0
    arr, top = np.array(cv.im), np.array(g.im)
    arr[grown] = top[grown]
    cv.im = Image.fromarray(arr, "RGBA")
    lip = ~grown & (np.roll(grown, 1, 0) | np.roll(grown, 1, 1)) & (x > 0) & (y > 0)
    lay(cv, x * 0, [DIRT[2]], lip)
    # 비질에 밀려 가장자리에 줄지은 낙엽
    r = rng(8640, mask)
    rows, cols = np.nonzero((near > wob - 2.5) & (near < wob + 1.0) & (x > 1) & (x < T - 4) & (y > 1) & (y < T - 4))
    at: list[tuple[int, int]] = []
    for k in r.permutation(len(rows)):
        p = (int(cols[k]) - 1, int(rows[k]) - 1)
        if all(abs(p[0] - q[0]) + abs(p[1] - q[1]) > 4 for q in at):
            at.append(p)
            fallen(cv, *p, len(at) + mask, LEAFY[(len(at) + mask) % 2])
    return cv


def crown_top(var: int) -> Cv:
    """위에서 내려다본 밤나무 숲. 가장자리에 걸치는 잎차례는 두 변종이 함께 쓴다"""
    big = Cv(T * 3, T * 3)
    big.rect(0, 0, big.w, big.h, DIRT[0])

    # 잎과 바탕의 색이 같아 잎차례 밑의 그늘만 드러난다. 넓게 깔아도 줄이 서지 않는다
    def layer(cx: float, cy: float, r: float, a: float) -> None:
        whorl(big, cx + 1, cy + 2, r, a, (LACQ[0],) * 3, 6, 0.24)
        whorl(big, cx, cy, r, a, (DIRT[0],) * 3, 6, 0.24)

    for cx, cy, r, a in ((1, 3, 8, 0.2), (13, 0, 7, 0.9), (22, 12, 8, 0.7), (6, 21, 7, 1.2), (17, 22, 7, 0.4)):
        for i in range(3):
            for j in range(3):
                layer(cx + i * T, cy + j * T, r, a)
    for cx, cy, r, a in (((8, 13, 7, 0.3), (15, 8, 6, 0.1)), ((11, 8, 6, 0.75), (13, 15, 7, 0.0)))[var]:
        layer(cx + T, cy + T, r, a)
    return Cv(T, T).paste(big.im.crop((T, T, T * 2, T * 2)), 0, 0)


# 뿌리는 y=24와 타일의 양 끝(y=10, 35)에서 모든 변종이 같은 자리를 지나야 아무 번호로나 이어진다
ROOTS: list[list[list[tuple[float, float, float]]]] = [
    [[(8, -3, 6.4), (8, 7, 5.6), (12, 16, 4.8), (11, 24, 4.4), (8, 31, 4.2), (6, 39, 3.0), (3, 47, 1.6)], [(9, 31, 3.2), (14, 38, 2.6), (15, 47, 1.4)],
     [(10, 12, 2.8), (17, 9, 2.4), (24, 10, 2.2), (28, 11, 2)], [(-4, 9, 2), (0, 10, 2.2), (6, 13, 2.4)],
     [(-4, 34, 2), (0, 35, 2.2), (5, 34, 2.6)], [(12, 27, 2.6), (19, 33, 2.4), (24, 35, 2.2), (28, 37, 2)]],
    [[(15, -3, 5.6), (15, 7, 5.2), (12, 16, 4.6), (11, 24, 4.4), (13, 32, 4.2), (17, 40, 2.8), (19, 47, 1.6)], [(12, 31, 3.0), (8, 39, 2.4), (8, 47, 1.4)],
     [(16, 6, 2.8), (21, 9, 2.4), (24, 10, 2.2), (28, 11, 2)], [(-4, 9, 2), (0, 10, 2.2), (5, 15, 2.2), (10, 19, 2.4)],
     [(-4, 34, 2), (0, 35, 2.2), (6, 32, 2.2), (11, 29, 2.6)], [(14, 32, 2.8), (20, 34, 2.4), (24, 35, 2.2), (28, 37, 2)]],
    [[(12, -3, 8.0), (12, 8, 9.0), (12, 17, 7.0), (11, 24, 4.4), (10, 32, 4.0), (12, 39, 2.8), (11, 47, 1.6)], [(9, 33, 2.8), (4, 40, 2.2), (3, 47, 1.2)],
     [(18, 10, 2.4), (24, 10, 2.2), (28, 11, 2)], [(-4, 9, 2), (0, 10, 2.2), (6, 11, 2.4)],
     [(-4, 34, 2), (0, 35, 2.2), (6, 33, 2.6)], [(12, 31, 2.8), (19, 36, 2.3), (24, 35, 2.2), (28, 37, 2)]],
]


def bank(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸(24x48)을 한 번에 그려 나눈다. 굵은 뿌리가 돌비탈을 움켜쥐었다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    tone, edge, dx, dy = rock_field(T, h, 12, 12, 8041, var, (2,))
    lev = rock_levels(tone, edge, dx, dy, spread=1.5, slope=1.9) + np.interp(y, [0, 8, 24, 40, 48], [0.5, 0.5, 0.2, -0.5, -1.0])
    lev = np.where(edge < 0.09, 0.4, np.clip(lev, 1, 5))
    lay(cv, clean(np.floor(lev)), SLATE)
    lay(cv, x * 0, [GRASS[2]], (edge < 0.15) & (edge >= 0.09) & (dy > 0) & (tone > 0.4))
    for k, pts in reversed(list(enumerate(ROOTS[var]))):
        one = like(cv)
        tube(one, pts, ROOT, 8060 + var * 7 + k, 1.2)
        over(cv, one, ROCK[0])
    if var == 2:
        # 뿌리 옹이구멍에 숨겨 둔 알밤
        cv.oval(7, 7, 11, 13, ROOT[4]).oval(8, 8, 10, 12, ROOT[1]).oval(8, 8, 9, 11, INK)
        for nx, ny, a in ((10.4, 15, -0.3), (14.4, 15.4, 0.4)):
            one = like(cv)
            nut(one, nx, ny, 2.4, 2.2, a, pale=False)
            over(cv, one, LACQ[0])
        cv.rect(10, 18, 6, 1, ROOT[4])

    # 처마처럼 늘어진 잎. 양 끝 높이를 고정해 이웃 칸과 이어진다
    r = rng(8042, var)
    lip = [4] + [int(v) for v in r.integers(3, 7, 7)] + [4]
    top = np.round(np.interp(np.arange(T), np.linspace(0, T, 9), lip)).astype(int)
    for i in range(T):
        cv.rect(i, 0, 1, int(top[i]), BRASS[0]).rect(i, int(top[i]), 1, 2, ROCK[0])
    for i, lx in enumerate((1, 5, 9, 13, 17, 20)):
        fallen(cv, lx, 0 + (i * 5 + var) % 3, i + var, (BRASS[2], BRASS[1], BRASS[0]) if (i + var) % 3 else (FOX[2], FOX[1], FOX[0]))
        cv.px(lx + 1, int(top[lx + 1]), BRASS[1 + i % 2])

    # 발치에 쌓인 낙엽
    foot = [43] + [int(v) for v in r.integers(41, 45, 5)] + [43]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        cv.rect(i, int(bot[i]), 1, h - int(bot[i]), DIRT[0])
        cv.rect(i, int(bot[i]) + 2, 1, h, BRASS[0])
    for i, lx in enumerate((0, 4, 8, 12, 16, 20)):
        fallen(cv, lx + (var + i) % 2, 43 + (i * 2 + var) % 3, i + var, LEAFY[(i + var) % 4])
    if var == 1:
        one = like(cv)
        nut(one, 19, 42, 2.6, 2.6, 0.3)
        over(cv, one, LACQ[0])
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"top{i}": crown_top(i) for i in range(2)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = bank(i)
    out |= {f"floor{i}": turf(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)}
    out |= {f"path{i}": lane(i) for i in range(4)} | {f"edge{i}": lane_edge(i) for i in range(1, 16)}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

SEAT = (132, 100)
SIZES = {"tree": (60, 68), "pile": (38, 28), "roast0": (28, 36), "roast1": (28, 36), "roast2": (28, 36), "sack": (28, 32), "mat": (48, 32), "hollow": (34, 46), "seat": SEAT}


# 넓은 화면에서는 배경을 뒤집어 양옆에 잇는다. 글자는 거꾸로 보이므로 좌우가 같은 그림만 쓴다
MARKS = {"nut": ["...#...", "..###..", ".#####.", "#######", "#######", "#.#.#.#", ".#####."], "fire": ["...#...", ".#.#.#.", ".#####.", "###o###", "##ooo##", "##ooo##", ".#####."]}


def fissure(cv: Cv, seed: int, wide: float, limit: float) -> None:
    """줄기를 따라 길게 갈라진 껍질. wide는 골 사이의 간격"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x + np.sin(y * 0.09 + seed) * wide, y, wide, wide * 7, seed, 2)
    m = alpha(cv)
    lay(cv, x * 0, [BARK[1]], m & (n > limit))
    lay(cv, x * 0, [BARK[5]], m & (np.roll(n, 1, 1) > limit) & (n <= limit) & (np.roll(m, 3, 1)) & (np.roll(m, -8, 1)))


def litter(cv: Cv, y: int, xs: Sequence[int], seed: int = 0) -> None:
    """발치에 떨어진 잎"""
    for i, x in enumerate(xs):
        fallen(cv, x, y - (i + seed) % 2, i + seed, LEAFY[(i + seed) % 4])


def tree() -> Cv:
    w, h = SIZES["tree"]
    cv = Cv(w, h)
    foliage(cv, [(30, 24, 24, 14, -0.3)], GOLDEN, 8301)
    body = like(cv)
    for pts, s in (([(17, 65, 2), (23, 61, 3.4), (28, 53, 4.6)], 1), ([(44, 65, 2), (38, 61, 3.4), (32, 53, 4.6)], 2), ([(30, 66, 7.6), (30, 57, 6), (30, 46, 5), (28, 36, 4.4), (27, 24, 3)], 3),
                   ([(30, 42, 3.6), (40, 33, 3), (46, 24, 2)], 4), ([(28, 42, 3.2), (18, 34, 2.6), (12, 26, 1.8)], 5)):
        tube(body, pts, BARK, 8310 + s, 1.3)
    fissure(body, 8318, 2.2, 0.62)
    over(cv, body)
    cv.oval(27, 47, 6, 7, BARK[0]).oval(28, 48, 4, 5, INK)
    crown = like(cv)
    foliage(crown, [(48, 26, 9, 8, -0.14), (11, 28, 9, 8, -0.06), (38, 30, 9, 6, -0.12), (21, 31, 9, 6, -0.08), (50, 17, 7, 8, -0.06), (9, 19, 7, 8, 0.02), (30, 24, 12, 8, -0.04),
                    (42, 14, 11, 8, 0.0), (18, 14, 11, 9, 0.08), (30, 9, 12, 7, 0.1), (28, 17, 10, 7, 0.06)], GOLDEN, 8320, cell=(2.0, 1.7), rough=0.8)
    over(cv, crown, LACQ[0])
    for cx, cy, r, a, k in ((14, 11, 7, 0.3, 1), (30, 8, 7, 0.9, 1), (44, 14, 7, 0.1, 0), (27, 19, 7, 0.6, 1), (9, 22, 6, 1.0, 0), (50, 23, 6, 0.4, 2), (38, 23, 6, 0.8, 0), (20, 28, 6, 0.2, 2), (47, 31, 6, 0.6, 2), (12, 31, 6, 0.7, 2),
                            (6, 16, 5, 0.5, 1), (19, 6, 5, 0.2, 1), (40, 6, 5, 0.6, 1), (53, 16, 5, 0.0, 0), (54, 27, 5, 0.3, 2), (6, 29, 5, 0.9, 0)):
        whorl(cv, cx, cy, r, a, ((FOX[1], FOX[2], FOX[3]), (BRASS[1], BRASS[2], BRASS[3]), (LACQ[2], FOX[1], FOX[2]))[k], 7, 0.2)
    for bx, by, r, s, opened in ((20, 21, 4.2, 1, False), (37, 14, 3.8, 2, False), (45, 28, 4.8, 3, True), (31, 33, 4, 4, False), (8, 32, 3.4, 5, False)):
        one = like(cv)
        if opened:
            split_burr(one, bx, by, r, 3, 8330 + s, 1, FRESH)
        else:
            burr(one, bx, by, r, 3, 8330 + s, FRESH, 26)
        over(cv, one)
    litter(cv, 64, (6, 12, 34, 44, 50))
    return ink(cv)


def pile() -> Cv:
    w, h = SIZES["pile"]
    cv = Cv(w, h)
    dry = [DIRT[0], DIRT[1], BRASS[1], BRASS[2], BRASS[3]]
    for bx, by, r, s, k, ramp in ((19, 9.5, 5.4, 1, 0, dry), (10, 13, 5.6, 2, 0, HUSK), (28, 13, 5.6, 3, 2, dry), (18.5, 17, 6.6, 4, 2, HUSK), (8, 20.5, 4.6, 5, 0, dry), (30, 20.5, 4.6, 6, 0, HUSK)):
        one = like(cv)
        if k:
            split_burr(one, bx, by, r, 3, 8340 + s, k, ramp)
        else:
            burr(one, bx, by, r, 3, 8340 + s, ramp, 34)
        over(cv, one)
    for nx, ny, a in ((15, 24, -0.4), (23, 24, 0.5)):
        one = like(cv)
        nut(one, nx, ny - 1, 2.8, 2.6, a)
        over(cv, one)
    return ink(cv)


def steam(cv: Cv, k: int, xs: Sequence[tuple[int, int, int]]) -> None:
    """화로에서 오르는 김. k에 따라 굽이가 위로 흐른다"""
    for i, (sx, y0, ln) in enumerate(xs):
        for j in range(ln):
            q = j / ln
            px = sx + round(math.sin(j * 0.62 - k * 2.09 + i * 1.7) * (0.6 + q * 1.8))
            cv.px(px, y0 - j, IVORY[3] if q < 0.65 else IVORY[2])
            if 0.15 < q < 0.7:
                cv.px(px + 1, y0 - j, IVORY[2])


def roast(k: int) -> Cv:
    """군밤 화로. 배 나온 쇠통 안에서 숯불이 타고 위의 철판에서 칼집 낸 밤이 익는다"""
    w, h = SIZES["roast0"]
    cv = Cv(w, h)
    x, y = mesh(w, h)
    iron = [NIGHT[0], STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
    for lx in (5, 20):
        cv.poly([(lx, 28), (lx + 3, 28), (lx + (0 if lx < 9 else 3), 34), (lx - (1 if lx < 9 else -2), 34)], iron[1])
    one = like(cv)
    half = np.interp(y, [16, 19, 24, 29, 31], [9.4, 10.4, 10.6, 9.2, 7.0])
    s = (x - 13.5) / half
    lay(one, np.clip(np.floor(2.7 - s * 1.9 - (y - 22) * 0.05), 0, 4), iron, (np.abs(s) <= 1) & (y >= 16) & (y <= 31))
    one.rect(5, 19, 18, 1, iron[1]).rect(4, 30, 19, 1, iron[1])
    over(cv, one)
    # 불문
    cv.oval(8, 20, 12, 10, iron[0]).oval(9, 21, 10, 9, FIRE[0]).rect(9, 27, 10, 3, FIRE[1])
    for i, hgt in enumerate(((4, 6, 5, 3), (3, 5, 7, 4), (5, 4, 6, 5))[k]):
        fx = 10 + i * 2
        cv.rect(fx, 29 - hgt, 2, hgt, FIRE[2]).rect(fx + (i + k) % 2, 30 - hgt + 1, 1, max(1, hgt - 2), FIRE[3])
    cv.rect(11 + k, 27, 4, 2, FIRE[4]).rect(8, 30, 12, 1, STEEL[2])
    for i in range(3):
        cv.px(9 + ((i * 4 + k * 3) % 10), 29, FIRE[4])
    # 철판과 밤
    pan = like(cv)
    pan.oval(1, 12, 26, 8, iron[1]).oval(1, 11, 26, 7, iron[3]).oval(2, 11, 25, 7, iron[2]).oval(3, 12, 22, 5, iron[0]).oval(6, 13, 16, 4, FIRE[1 if k != 1 else 2])
    over(cv, pan)
    for i, (nx, ny, a) in enumerate(((7, 13, -0.5), (13, 12, 0.1), (19.5, 13, 0.5), (10, 15, -0.2), (16.5, 15, 0.3))):
        one = like(cv)
        nut(one, nx, ny, 3.1, 2.9, a, NUT[1:] + [FOX[2]], pale=False)
        one.line([(round(nx) - 1, round(ny) + 1), (round(nx) + 1, round(ny) + 1)], FIRE[4]).px(round(nx), round(ny), FIRE[4])
        over(cv, one, LACQ[0])
    ink(cv)
    steam(cv, k, ((9, 9, 7), (15, 8, 7), (20, 9, 6)))
    return cv


def sack() -> Cv:
    w, h = SIZES["sack"]
    cv = Cv(w, h)
    x, y = mesh(w, h)
    cloth = [DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
    one = like(cv)
    half = np.interp(y, [9, 13, 20, 27, 30], [8.2, 9.4, 11.6, 11.8, 9.6])
    s = (x - 13.5) / half
    n = fbm(x, y, 3, 7, 8361, 2)
    fold = np.sin(s * 7 + (y - 9) * 0.05) * np.clip(1.2 - (y - 9) / 14, 0, 1)
    lev = 3.1 - s * 1.7 + fold * 0.8 + (n - 0.5) * 1.6 - np.clip(y - 24, 0, 9) * 0.2
    lay(one, clean(np.clip(np.floor(lev), 0, 5)), cloth, (np.abs(s) <= 1) & (y >= 9) & (y <= 30))
    # 성긴 삼베 결과 기운 자리
    for i in range(3, 25, 3):
        for j in range(15, 29, 3):
            if alpha(one)[j, i] and (i + j) % 2:
                one.px(i, j, cloth[1] if i > 14 else cloth[2])
    one.grid(10, 18, MARKS["nut"], {"#": LACQ[1]})
    over(cv, one)
    # 접어 내린 아가리
    lip = like(cv)
    lip.oval(3, 7, 22, 8, cloth[1]).oval(3, 6, 21, 8, cloth[4]).oval(5, 7, 17, 5, LACQ[0])
    over(cv, lip)
    for nx, ny, a in ((9, 6, -0.4), (18, 6, 0.4), (13.5, 4.5, 0), (7.5, 9, -0.6), (20, 9, 0.6), (11, 9, -0.1), (16, 9, 0.2)):
        nt = like(cv)
        nut(nt, nx, ny, 3.2, 3.0, a)
        over(cv, nt)
    nt = like(cv)
    nut(nt, 4.5, 28, 2.8, 2.6, -0.7)
    over(cv, nt)
    return ink(cv)


def mat() -> Cv:
    """짚으로 엮은 멍석에 턴 밤을 널었다. 밤 터는 장대가 가로질러 놓였다"""
    w, h = SIZES["mat"]
    cv = Cv(w, h)
    x, y = mesh(w, h)
    straw = [DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
    lean = (29 - y) * 0.42
    m = (y >= 12) & (y <= 28) & (x >= 2 + lean) & (x <= 38 + lean)
    knot = ((np.floor((x - lean) / 3) + np.floor(y / 2)) % 2 == 0)
    lay(cv, np.clip(np.floor(2.6 + knot * 1.0 - (x - 24) / 40 - (y - 12) / 30), 0, 5), straw, m)
    # 테두리를 두른 새끼줄
    edge = m & ((y <= 13) | (y >= 27) | (x < 4 + lean) | (x > 36 + lean))
    lay(cv, ((x + y) % 3 < 1).astype(float) * 2 + 1, straw, edge)
    lay(cv, x * 0, [straw[0]], np.roll(m, 1, 0) & ~m & (y < 31))
    for bx, by, r, s, k in ((12, 19, 4.2, 1, 0), (35, 17, 4.6, 2, 1)):
        one = like(cv)
        (split_burr(one, bx, by, r, 2.6, 8370 + s, k) if k else burr(one, bx, by, r, 2.6, 8370 + s, n=26))
        over(cv, one)
    for nx, ny, a in ((20, 17, -0.3), (26, 16, 0.4), (18, 23, 0.3), (24.5, 22, -0.1), (30.5, 23.5, 0.6)):
        one = like(cv)
        nut(one, nx, ny, 2.9, 2.7, a)
        over(cv, one)
    # 갈고리 달린 장대
    rod = like(cv)
    rod.line([(3, 29), (43, 5)], DIRT[4], 2).line([(3, 30), (43, 6)], DIRT[1])
    rod.line([(43, 5), (45, 2)], DIRT[4]).line([(42, 6), (38, 3)], DIRT[3]).rect(37, 7, 3, 3, RED[2]).px(39, 9, RED[1]).rect(11, 24, 2, 3, RED[2])
    over(cv, rod)
    return ink(cv)


def hollow() -> Cv:
    """밤을 가득 숨긴 고목. 꼭대기가 부러졌다"""
    w, h = SIZES["hollow"]
    cv = Cv(w, h)
    x, y = mesh(w, h)
    for pts, s in (([(3, 43, 1.4), (7, 39, 2.8), (12, 33, 4)], 1), ([(30, 43, 1.4), (27, 39, 2.8), (22, 33, 4)], 2)):
        one = like(cv)
        tube(one, pts, BARK, 8380 + s, 1.6)
        over(cv, one)
    one = like(cv)
    crack = 7 + (fbm(x, x * 0, 2.6, 9, 8383, 2) - 0.5) * 13 + np.abs(x - 13) * 0.25
    half = np.interp(y, [4, 14, 26, 36, 43], [8.0, 9.6, 11.4, 11.6, 13.4])
    s = (x - 16.5) / half
    n = fbm(x + np.sin(y * 0.2) * 1.4, y, 1.7, 13, 8384, 2)
    m = (np.abs(s) <= 1) & (y >= crack) & (y <= 43)
    lay(one, clean(np.clip(np.floor(3.1 - s * 1.7 + (n - 0.5) * 4.2), 0, 5)), BARK, m)
    lay(one, x * 0, [PAPER[1]], m & (y < crack + 2))
    lay(one, x * 0, [DIRT[3]], m & (y >= crack + 2) & (y < crack + 3))
    over(cv, one)
    # 구멍의 도톰한 테와 안
    cv.oval(7, 13, 20, 24, INK).oval(8, 14, 18, 22, BARK[4]).oval(9, 15, 17, 21, BARK[2]).oval(10, 16, 14, 19, INK)
    for nx, ny, a in ((13, 25, -0.3), (20, 25, 0.4), (16.5, 23.5, 0), (12.5, 29.5, 0.2), (17, 29, -0.2), (21.5, 29.5, 0.3), (14.5, 33, 0), (19.5, 33, 0.1)):
        nt = like(cv)
        nut(nt, nx, ny, 3.0, 2.8, a)
        over(cv, nt)
    for nx, ny, a in ((14, 39, -0.6), (22, 41, 0.5), (6, 42, 0.2)):
        nt = like(cv)
        nut(nt, nx, ny - 1, 2.8, 2.6, a)
        over(cv, nt)
    # 옆에 난 어린 가지
    tw = like(cv)
    tw.line([(25, 12), (28, 7)], BARK[3], 2)
    whorl(tw, 28, 7, 5.4, 0.5, (FOX[1], BRASS[2], BRASS[3]), 6, 0.3)
    over(cv, tw)
    return ink(cv)


def spine(pts: Sequence[tuple[float, float, float]], n: int = 60) -> np.ndarray:
    """(x, y, 반폭) 점을 부드럽게 이은 줄기. 열은 x, y, 반폭"""
    p = np.array(pts, dtype=float)
    t = np.linspace(0, len(p) - 1, n)
    q = np.stack([np.interp(t, np.arange(len(p)), p[:, k]) for k in range(3)], 1)
    k = np.array([1, 2, 3, 2, 1]) / 9
    for c in range(3):
        q[2:-2, c] = np.convolve(q[:, c], k, "valid")
    return q


def field(cv: Cv, sp: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """줄기까지의 거리(반폭 단위), 좌우 위치(-1~1), 길이 방향 위치(0~1)"""
    x, y = mesh(cv.w, cv.h)
    d = np.hypot(x[..., None] - sp[:, 0], y[..., None] - sp[:, 1]) / np.maximum(sp[:, 2], 0.3)
    i = d.argmin(-1)
    return d.min(-1), (x - sp[i, 0]) / np.maximum(sp[i, 2], 0.3), i / (len(sp) - 1)


def valve(cv: Cv, pts: Sequence[tuple[float, float, float]], ln: float, seed: int, bias: float = 0.0, ramp: Ramp = HUSK, line: str = INK, lip: float = 2.4) -> None:
    """벌어진 밤송이 한 쪽. 안은 우단처럼 보드라운 크림빛, 테두리와 바깥은 굵은 가시"""
    sp = spine(pts)
    r = rng(seed)
    one = like(cv)
    tan = np.gradient(sp[:, :2], axis=0)
    tan /= np.maximum(np.hypot(*tan.T), 1e-6)[:, None]
    for layer, (inset, reach, gap) in enumerate(((0.0, 1.15, 3.6), (1.0, 0.7, 4.4))):
        for sgn in (-1, 1):
            last = None
            for i in range(4, len(sp)):
                nx, ny = tan[i, 1] * sgn, -tan[i, 0] * sgn
                px, py = sp[i, 0] + nx * sp[i, 2], sp[i, 1] + ny * sp[i, 2]
                if last is not None and math.hypot(px - last[0], py - last[1]) < gap * r.uniform(0.8, 1.2):
                    continue
                last = (px, py)
                # 끝으로 갈수록 가시가 줄기 방향으로 눕는다
                bend = 0.25 + max(0.0, i / len(sp) - 0.5) * 1.5
                nx, ny = nx + tan[i, 0] * bend, ny + tan[i, 1] * bend
                k = math.hypot(nx, ny)
                nx, ny = nx / k + r.uniform(-0.2, 0.2), ny / k + r.uniform(-0.2, 0.2)
                lev = int(np.clip(round(2.3 + bias - nx * 0.8 - ny * 0.9 + layer * 0.3 + r.uniform(-0.4, 0.4)), 1, 4))
                spike(one, px - nx * (inset + 1.5), py - ny * (inset + 1.5), nx, ny, ln * reach * r.uniform(0.8, 1.25) + 1.5, 3.4, lev, ramp)
    d, s, t = field(one, sp)
    x, y = mesh(cv.w, cv.h)
    body = d <= 1
    lay(one, x * 0, [ramp[1]], body)
    inn = sp.copy()
    inn[:, 2] = np.maximum(sp[:, 2] - lip, 0.3)
    e, q, _ = field(one, inn)
    hole = (e <= 1) & body
    # 오목한 속이라 빛을 받는 쪽이 바깥면과 반대다. 보드라운 털은 길이 방향으로 눕는다
    n = fbm(s * 9 + 20, t * 30, 1.0, 7, seed + 1, 2)
    lev = 2.3 + bias + q * 1.5 + np.clip(e - 0.72, 0, 1) * 2.4 + (n - 0.5) * 1.0 - np.clip(0.55 - t, 0, 1) * 3.0 - (np.abs(q + 0.05) < 0.05) * 0.7
    lay(one, clean(np.clip(np.floor(lev), 0, 4), 2), VELVET, hole)
    edge = hole & ~(np.roll(hole, 1, 0) & np.roll(hole, -1, 0) & np.roll(hole, 1, 1) & np.roll(hole, -1, 1))
    lay(one, (q < 0.1).astype(float), [VELVET[3], IVORY[3]], edge)
    over(cv, one, line)


def cushion(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: Ramp, tassel: str) -> None:
    """가운데 단추를 눌러 박은 방석"""
    x, y = mesh(cv.w, cv.h)
    one = like(cv)
    u, v = (x - cx) / rx, (y - cy) / ry
    m = np.abs(u) ** 2.6 + np.abs(v) ** 2.2 <= 1
    dip = np.hypot(u * 1.6, v * 1.6)
    lay(one, np.clip(np.floor(2.5 - u * 0.9 - v * 1.3 - (dip < 0.45) * 0.7), 0, 3), ramp, m)
    for k in range(-1, 2, 2):
        one.line([(round(cx), round(cy)), (round(cx + k * rx * 0.6), round(cy - ry * 0.5))], ramp[1]).line([(round(cx), round(cy)), (round(cx + k * rx * 0.6), round(cy + ry * 0.6))], ramp[0])
    one.rect(round(cx) - 1, round(cy) - 1, 2, 2, BRASS[3]).px(round(cx), round(cy), BRASS[1])
    for k in (-1, 1):
        tx = round(cx + k * rx * 0.92)
        one.rect(tx, round(cy + ry * 0.5), 2, 4, tassel)
    over(cv, one)


def seat() -> Cv:
    """삼 형제의 자리. 세 쪽으로 벌어진 거대한 밤송이에 저마다의 방석이 놓였다.
    왕(약 100x100)이 앞에 서도 뒤쪽 껍데기와 양옆 껍데기가 둘레로 나오게 크다"""
    w, h = SEAT
    cv = Cv(w, h)
    # 뒤에 선 껍데기
    valve(cv, [(66, 84, 14), (66, 68, 27), (66, 49, 30), (66, 32, 20), (66, 17, 5)], 8, 8401, 0.1)
    # 양옆으로 벌어진 껍데기
    valve(cv, [(52, 88, 10), (40, 77, 17), (29, 62, 17), (20, 45, 10), (15, 32, 3)], 8, 8402, 0.3)
    valve(cv, [(80, 88, 10), (92, 77, 17), (103, 62, 17), (112, 45, 10), (117, 32, 3)], 8, 8403, -0.2)
    cushion(cv, 66, 72, 17, 7, [HAIR[0], HAIR[1], HAIR[2], HAIR[3]], TEAL[2])
    cushion(cv, 38, 76, 13, 6, RED, BRASS[2])
    cushion(cv, 94, 77, 11, 5, TEAL, BRASS[2])
    # 앞을 두른 가시 턱
    base = like(cv)
    x, y = mesh(w, h)
    lay(base, x * 0, [HUSK[1]], (np.hypot((x - 66) / 46, (y - 90) / 7.5) <= 1) & (y > 87))
    r = rng(8404)
    for row, (y0, ln, up) in enumerate(((89, 9, -1.0), (92, 8, -0.45), (94, 6, 0.1))):
        n = 24 - row * 2
        for i in sorted(range(n), key=lambda i: -abs(i - n / 2)):
            q = (i + 0.5) / n * 2 - 1
            by = y0 - abs(q) ** 2.4 * 8
            lev = int(np.clip(round(2.7 - q * 1.0 - row * 0.4 + r.uniform(-0.5, 0.5)), 1, 4))
            spike(base, 66 + q * 46, by, q * 1.3 + r.uniform(-0.25, 0.25), up, min(ln * r.uniform(0.8, 1.2), 97 - by if up > 0 else 99), 3.6, lev, HUSK)
    over(cv, base)
    for nx, ny, a in ((14, 95, -0.4), (22, 96, 0.5), (112, 95, 0.4)):
        one = like(cv)
        nut(one, nx, ny - 1, 3.8, 3.6, a)
        over(cv, one)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"tree": tree(), "pile": pile(), "sack": sack(), "mat": mat(), "hollow": hollow(), "seat": seat()} | {f"roast{k}": roast(k) for k in range(3)}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

SUN = (246, 58)
SKY = [NIGHT[2], PURPLE[1], ROSE[0], LACQ[3], LACQ[4], FOX[2], FOX[3], FIRE[4]]
# 노을을 등진 먼 숲에서 불빛이 닿는 가까운 숲까지. 저마다 세 가지 단풍
FAR_WOODS = [[ROSE[0], LACQ[2], LACQ[3], LACQ[4]], [PURPLE[1], ROSE[0], LACQ[2], LACQ[3]], [ROSE[0], LACQ[3], LACQ[4], FOX[2]]]
MID_WOODS = [[LACQ[0], LACQ[1], FOX[0], FOX[1], FOX[2]], [LACQ[0], DIRT[1], BRASS[1], FOX[2], BRASS[2]], [LACQ[0], LACQ[1], LACQ[2], RED[2], RED[3]]]
NEAR_WOODS = [[LACQ[0], LACQ[1], FOX[0], FOX[1], FOX[2], FOX[3]], GOLDEN, [LACQ[0], DIRT[1], BRASS[0], BRASS[1], BRASS[2], BRASS[3]]]


def smooth_line(pts: Sequence[Pt], seed: int, rough: float, wide: float = 14) -> np.ndarray:
    px, py = zip(*pts)
    line = np.interp(np.arange(BW), px, py)
    k = np.hanning(17) / np.hanning(17).sum()
    line = np.convolve(np.pad(line, 8, mode="edge"), k, "valid")
    x = np.arange(BW, dtype=float)[None, :]
    return np.round(line + (fbm(x, x * 0, wide, 9, seed, 3)[0] - 0.5) * rough)


def sky(cv: Cv) -> None:
    """해가 막 넘어간 하늘. 산 너머가 아직 밝고 위로는 밤이 내려온다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 90, 6, 8501, 3)
    d = np.hypot((x - SUN[0]) * 0.26, (y - SUN[1]) * 1.0)
    lev = 8.6 - d / 7.4 + (n - 0.5) * 1.5
    # 맨 위의 밤빛에서 노을까지 한 단계씩 넘어간다
    lev = np.minimum(lev, (y - 3) / 5.2 + (n - 0.5) * 1.6)
    lev = np.maximum(lev, 0.4 + y / 30 + (n - 0.5) * 1.2)
    lay(cv, clean(np.where(y < 4 + n * 3, 0, np.clip(np.floor(lev), 0, 7)), 3), SKY)
    r = rng(8502)
    for _ in range(46):
        sx, sy = int(r.integers(0, BW)), int(r.integers(4, 26))
        if lev[sy, sx] < 1.6:
            cv.px(sx, sy, [PURPLE[3], IVORY[2], PURPLE[2]][int(r.integers(3))])
    # 배가 노을빛으로 물든 긴 구름
    c = fbm(x, y, 40, 5, 8503, 3)
    for cx, cy, w, h in ((330, 26, 70, 4), (196, 18, 48, 3), (300, 45, 44, 3), (176, 40, 40, 3), (404, 40, 60, 4), (120, 56, 40, 3)):
        e = np.hypot((x - cx) / w, (y - cy) / h) + (c - 0.5) * 1.7
        m = clean((e < 0.85).astype(float), 3) > 0
        q = y - cy + (c - 0.5) * 7
        near = abs(cx - SUN[0]) < 90 and cy > 30
        lay(cv, clean((q > -0.8).astype(float) + (q > 1.2), 2), [LACQ[4], RED[3], FOX[3]] if near else [PURPLE[1], ROSE[1], RED[3]], m)


def ridge(cv: Cv, line: np.ndarray, seed: int, cols: tuple[str, str, str], mist: float) -> None:
    """먼 산 한 겹. cols는 노을 받은 비탈, 몸, 골짜기 안개"""
    x, y = mesh(BW, BH)
    depth = y - line[None, :]
    toward = np.sign(SUN[0] - x) * np.gradient(np.convolve(np.pad(line, 6, mode="edge"), np.ones(13) / 13, "valid"))[None, :]
    n = fbm(x + depth * 0.8, y, 8, 12, seed, 3)
    lit = (depth < 1.5) | (n - np.clip(depth, 0, 40) * 0.012 + toward * 0.4 > 0.60)
    lev = np.where(depth + (n - 0.5) * 14 > mist, 2, np.where(lit, 0, 1))
    lay(cv, clean(lev.astype(float), 3), list(cols), depth >= 0)


def canopy(cv: Cv, x: float, y: float, r: float, ramp: Ramp, seed: int, trunk: bool = False) -> None:
    """숲을 이루는 나무 한 그루의 머리"""
    w = int(r * 3) + 6
    one = Cv(w, w + 6)
    j = rng(seed)
    c = w / 2
    if trunk:
        one.rect(round(c) - 1, round(c), 2, round(r * 1.5), LACQ[0])
    foliage(one, [(c + r * 0.45, c + r * 0.15, r * 0.72, r * 0.6, -0.12), (c - r * 0.45, c + r * 0.1, r * 0.72, r * 0.62, 0.02), (c + j.uniform(-0.2, 0.2) * r, c - r * 0.3, r * 0.78, r * 0.66, 0.08)],
            list(ramp), seed, cell=(2.2, 1.8), rough=0.6)
    paste_in(cv, one, round(x - c), round(y - c))


def woods(cv: Cv, line: np.ndarray, size: float, kinds: Sequence[Ramp], seed: int, step: float, rows: int, drop: float, xs: tuple[int, int] = (-6, BW + 6), trunk: bool = False) -> None:
    """능선을 덮은 단풍 숲. 아래 줄로 갈수록 크고 앞에 선다"""
    r = rng(seed)
    for k in range(rows):
        s = size * (1 + k * 0.16)
        xx = xs[0] + r.uniform(0, step)
        while xx < xs[1]:
            at = int(np.clip(xx, 0, BW - 1))
            canopy(cv, xx, line[at] + k * drop + r.uniform(-1.5, 1.5) * s * 0.25, s * r.uniform(0.75, 1.2), kinds[int(r.choice(len(kinds), p=[0.45, 0.35, 0.2]))], int(r.integers(1 << 30)), trunk)
            xx += step * (1 + k * 0.16) * r.uniform(0.7, 1.3)


GILT = [LACQ[0], DIRT[1], BRASS[1], BRASS[2], BRASS[3]]


def nut_house(cv: Cv, cx: float, by: float, rx: float, ry: float, band: Ramp, door: int) -> None:
    """알밤으로 지은 집. 머리띠를 두른 처마 아래 창과 문에 불이 켜졌다"""
    one = like(cv)
    x, y = mesh(cv.w, cv.h)
    cy = by - ry
    nut(one, cx, cy, rx, ry, 0, NUT)
    m = alpha(one)
    # 결을 따라 흐르는 골
    u = (x - cx) / rx
    lay(one, x * 0, [LACQ[1]], m & (np.abs(np.abs(u) - 0.42 - (y - cy) / ry * 0.12) < 0.6 / rx) & (y < cy - ry * 0.28))
    t = y - (cy - ry * 0.30 + u**2 * 2.2)
    lay(one, np.clip(np.floor(1.9 - u * 0.9), 0, 2), band, m & (t >= 0) & (t < max(2, ry * 0.15)))
    for k in (-1, 0, 1):
        one.line([(round(cx), round(cy - ry * 1.22)), (round(cx + k * 3), round(cy - ry * 1.22 - 4))], PAPER[2])
    w, h = max(4, round(rx * 0.34)), max(6, round(ry * 0.62))
    dx = round(cx + door * rx * 0.36 - w / 2)
    one.rect(dx - 1, round(by) - h - 2, w + 2, h + 2, LACQ[0]).rect(dx, round(by) - h - 1, w, h + 1, FIRE[3]).rect(dx, round(by) - h - 1, w, 2, FIRE[2]).rect(dx + 1, round(by) - h + 2, max(1, w - 2), h - 2, FIRE[4])
    s = max(4, round(rx * 0.36))
    wx, wy = round(cx - door * rx * 0.42 - s / 2), round(cy + ry * 0.10)
    one.oval(wx - 1, wy - 1, s + 2, s + 2, LACQ[0]).oval(wx, wy, s, s, FIRE[3]).rect(wx + s // 2, wy, 1, s, FOX[0]).rect(wx, wy + s // 2, s, 1, FOX[0]).px(wx + 1, wy + 1, FIRE[4])
    over(cv, one, LACQ[0])


def brothers_house(cv: Cv) -> None:
    """언덕 위에 벌어진 거대한 밤송이와 그 안의 알밤 집 세 채. 이 배경의 주인공"""
    valve(cv, [(246, 100, 14), (246, 86, 34), (246, 66, 37), (246, 46, 24), (246, 28, 5)], 8, 8601, 0.2, GILT, LACQ[0])
    nut_house(cv, 246, 98, 18, 22, [HAIR[0], HAIR[1], HAIR[2]], 1)
    valve(cv, [(222, 106, 12), (202, 95, 18), (184, 79, 18), (172, 62, 10), (166, 48, 3)], 8, 8602, 0.0, GILT, LACQ[0])
    valve(cv, [(270, 106, 12), (290, 95, 18), (308, 79, 18), (320, 62, 10), (326, 48, 3)], 8, 8603, 0.4, GILT, LACQ[0])
    nut_house(cv, 208, 99, 13, 15, RED[:3], 1)
    nut_house(cv, 284, 98, 11, 12, TEAL[:3], -1)


def knoll(cv: Cv) -> None:
    """밤송이가 놓인 언덕과 거기 오르는 낙엽 길"""
    x, y = mesh(BW, BH)
    r = rng(8611)
    q = np.abs(x - 246) / 118
    line = 97 + q**2 * 12 + (fbm(x, x * 0, 4, 9, 8610, 2) - 0.5) * 4
    m = (y >= line) & (y < 118) & (q < 1.1)
    lay(cv, clean((fbm(x, y * 2, 6, 3, 8612, 2) > 0.45).astype(float) + (y - line < 1.6), 1), [DIRT[0], BRASS[0], BRASS[1]], m)
    for i in range(120):
        lx = int(r.integers(140, 352))
        ly = int(line[0, lx]) + int(r.integers(-1, 9))
        fallen(cv, lx, ly, i, LEAFY[i % 4])
    # 맏이의 문 앞에서 마당까지 내려오는 길. 아래 끝은 ground()의 길과 폭이 같다
    t = np.clip((y - 96) / 24, 0, 1)
    off = np.abs(x - 253 - np.sin(t * 2.4) * 4) / (3.6 + 17 * t**1.7) + (fbm(x, y, 5, 3, 8613, 2) - 0.5) * 0.7
    lay(cv, x * 0, [DIRT[2]], (off < 1.25) & (y >= line + 1) & (y < 120))
    lay(cv, clean((fbm(x, y * 2, 9, 4, 8614, 2) > 0.36).astype(float), 1), [DIRT[3], PAPER[0]], (off < 1) & (y >= line) & (y < 120))


def ground(cv: Cv) -> np.ndarray:
    """낙엽 덮인 풀밭과 비질해 둔 마당"""
    x, y = mesh(BW, BH)
    u, v, _ = ground_uv()
    n = fbm(u, v, 18, 4, 8702, 3)
    seam = HORIZON + 5 + np.round(fbm(x, x * 0, 3, 9, 8700, 1) * 3)
    g = fbm(u, v, 13, 3, 8701, 2)
    lev = 1 + (g > 0.60).astype(float) - (g < 0.33)
    lay(cv, clean(np.where(y < 108 + g * 8, np.minimum(lev, 1), lev), 2), FLOOR, y >= seam)
    yard = 1.0 - ((x - 240) / 206) ** 2 - ((y - 176) / 47) ** 2 + (n - 0.5) * 1.1
    t = np.clip((y - 100) / 46, 0, 1)
    trail = 1 - np.abs(x - 252 + 10 * t - np.sin(t * 3.3) * 9) / (10 + 110 * t**2.4) + (n - 0.5) * 0.6
    wear = np.where(y < 146, np.maximum(yard, np.minimum(trail, 1)), yard)
    dirt = clean(((wear > 0.24) & (y >= seam)).astype(float), 3) > 0
    d = fbm(u, v, 24, 3, 8703, 3)
    lay(cv, x * 0, [DIRT[2]], (y >= seam) & (wear > 0.14) & (wear <= 0.24))
    lay(cv, clean((d > 0.30) + (d > 0.72).astype(float), 2), [DIRT[3], PAPER[0], DIRT[4]], dirt)
    return wear


def big_leaf(cv: Cv, x: float, y: float, s: float, k: int, cols: tuple[str, str, str]) -> None:
    """땅에 누운 밤나무 잎. 멀면 두세 점, 가까우면 맥이 보인다"""
    if s < 1.6:
        fallen(cv, round(x), round(y), k, cols)
        return
    a = (k * 1.13) % math.pi - math.pi / 2
    dx, dy = math.cos(a) * s * 2.0, math.sin(a) * s * 0.8
    nx, ny = -dy * 0.36 - 0.2, abs(dx) * 0.24 + 0.6
    cv.poly([(round(x - dx), round(y - dy)), (round(x - nx), round(y - ny)), (round(x + dx), round(y + dy)), (round(x + nx), round(y + ny))], cols[1])
    cv.poly([(round(x - dx), round(y - dy)), (round(x - nx), round(y - ny)), (round(x + dx), round(y + dy))], cols[0])
    if s > 2:
        cv.line([(round(x - dx), round(y - dy)), (round(x + dx), round(y + dy))], cols[2])


def scatter(cv: Cv, wear: np.ndarray) -> None:
    """땅의 낙엽과 마른 풀. 마당 안에는 거의 없고 비질에 밀려 가장자리에 많다"""
    r = rng(8710)
    yy = 106.0
    while yy < BH + 6:
        s = (yy - 60) / 45
        gap = 4.5 + s * 4.5
        xx = r.uniform(-gap, 0)
        while xx < BW:
            px, py = int(xx), int(yy + r.uniform(-1.6, 1.6) * s)
            w = wear[min(max(py, 0), BH - 1), min(max(px, 0), BW - 1)]
            roll = r.random()
            keep = 0.03 if w > 0.36 else 0.85 if w > 0.05 else 0.6
            if roll < keep:
                big_leaf(cv, px, py, s * 0.55 * r.uniform(0.7, 1.2), int(r.integers(99)), LEAFY[int(r.integers(4))])
            elif w < 0.1 and roll < 0.75:
                size = max(1, round(s * r.uniform(0.6, 1.0)))
                for k in range(-size, size + 1):
                    ln = max(2, round(size * 2.3 - abs(k) * 0.6 + r.uniform(-1, 1)))
                    cv.line([(px + k, py), (px + k + round(k * 0.9), py - ln)], (BRASS[1], GRASS[4], GRASS[3])[(k + size) % 3])
            xx += gap * r.uniform(0.6, 1.4)
        yy += 2.4 + s * 2.4


def old_tree(cv: Cv) -> None:
    """왼쪽 앞에 선 아름드리 밤나무. 가지마다 풋밤송이가 늘어졌다"""
    foliage(cv, [(20, 24, 40, 19, -0.26), (74, 22, 40, 15, -0.26), (120, 24, 28, 11, -0.24)], GOLDEN, 8801, cell=(4, 3))
    one = like(cv)
    for k, pts in enumerate((([(-16, 126, 5), (2, 116, 8), (16, 98, 12)]), ([(82, 128, 3), (62, 118, 7), (42, 98, 12)]), ([(22, 132, 13), (26, 98, 17), (29, 72, 15), (34, 46, 13), (44, 26, 9)]),
                             ([(48, 130, 4), (38, 116, 7), (33, 98, 9)]), ([(32, 54, 11), (60, 38, 8), (94, 30, 6), (128, 27, 4), (146, 22, 2)]), ([(26, 60, 9), (8, 42, 7), (-6, 32, 6)]))):
        tube(one, pts, BARK, 8810 + k, 0.9)
    fissure(one, 8819, 3.0, 0.68)
    one.oval(19, 72, 13, 16, BARK[4]).oval(20, 73, 12, 15, BARK[1]).oval(21, 74, 10, 13, INK)
    for nx, ny, a in ((24, 83, -0.3), (28, 83, 0.4), (26, 80, 0)):
        nut(one, nx, ny, 2.6, 2.6, a, pale=False)
    # 밑동은 쌓인 낙엽에 묻힌다
    x, y = mesh(BW, BH)
    a = np.array(one.im)
    a[y > 119 + fbm(x, x * 0, 5, 9, 8818, 2) * 8] = 0
    over(cv, like(cv).paste(Image.fromarray(a, "RGBA"), 0, 0), LACQ[0])
    crown = like(cv)
    foliage(crown, [(10, 14, 30, 10, -0.02), (142, 21, 20, 9, -0.08), (112, 18, 24, 10, -0.02), (80, 20, 24, 10, 0.0), (50, 15, 28, 11, 0.06), (96, 13, 26, 9, 0.08), (22, 26, 24, 10, 0.0), (2, 40, 16, 11, -0.06)], GOLDEN, 8820, cell=(3, 2.4), rough=0.6)
    over(cv, crown, LACQ[0])
    r = rng(8821)
    for i in range(34):
        lx, ly = float(r.uniform(2, 154)), float(r.uniform(10, 34))
        if alpha(crown)[int(ly), int(lx)] and ly - 6 > 3:
            whorl(cv, lx, ly, 6.5, r.uniform(0, 1), ((FOX[1], FOX[2], FOX[3]), (BRASS[1], BRASS[2], BRASS[3]), (LACQ[2], FOX[1], FOX[2]))[int(r.integers(3))], 6)
    for bx, by, rad, s, k in ((62, 34, 6, 1, 0), (84, 38, 6.6, 2, 2), (108, 34, 5.4, 3, 0), (134, 32, 5, 4, 1), (8, 52, 6, 5, 0)):
        b = like(cv)
        (split_burr(b, bx, by, rad, 4, 8830 + s, k) if k else burr(b, bx, by, rad, 4, 8830 + s, n=40))
        over(cv, b, LACQ[0])


def stall(cv: Cv, x0: int, y0: int) -> None:
    """군밤 장수의 좌판. (x0, y0)는 차양의 왼쪽 위"""
    one = like(cv)
    wood = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
    for px in (x0 + 5, x0 + 57):
        one.rect(px, y0 + 6, 3, 52, wood[2]).rect(px, y0 + 6, 1, 52, wood[4])
    # 등불에 물든 안쪽
    one.rect(x0 + 8, y0 + 14, 49, 24, LACQ[1]).rect(x0 + 8, y0 + 16, 49, 22, LACQ[2])
    one.oval(x0 + 18, y0 + 14, 28, 26, FOX[0]).oval(x0 + 23, y0 + 16, 18, 20, FOX[1])
    one.rect(x0 + 8, y0 + 38, 49, 6, INK)
    # 차양
    for i in range(66):
        c = (RED[1], RED[2]) if (i // 6) % 2 == 0 else (PAPER[2], PAPER[3])
        lean = round((1 - i / 32.5) * 3)
        one.rect(x0 + i, y0 + 2, 1, 12, c[1])
        one.rect(x0 + i, y0 + 11, 1, 4 + (1 if i % 6 in (1, 2, 3, 4) else 0), c[0])
        one.px(x0 + i, y0 + 2, c[1] if i > 40 else GLOW)
    one.rect(x0, y0, 66, 2, wood[3]).rect(x0, y0, 66, 1, wood[4])
    over(cv, one)
    # 좌판
    desk = like(cv)
    desk.rect(x0 + 1, y0 + 38, 62, 4, wood[3]).rect(x0 + 1, y0 + 38, 62, 1, wood[4]).rect(x0 + 3, y0 + 42, 58, 15, wood[1])
    for i in range(6):
        desk.rect(x0 + 3 + i * 10, y0 + 42, 1, 15, wood[0]).rect(x0 + 4 + i * 10, y0 + 42, 1, 15, wood[2])
    over(cv, desk)
    for i, (nx, ny) in enumerate(((7, 35), (12, 35), (9.5, 32), (17, 35), (14.5, 32), (12, 29), (47, 35), (52, 35), (49.5, 32), (57, 35))):
        b = like(cv)
        nut(b, x0 + nx, y0 + ny, 2.8, 2.6, (i % 3 - 1) * 0.3, pale=False)
        over(cv, b, LACQ[0])
    # 종이 봉지
    for bx in (24, 31, 38):
        b = like(cv)
        b.poly([(x0 + bx, y0 + 30), (x0 + bx + 5, y0 + 30), (x0 + bx + 4, y0 + 37), (x0 + bx + 1, y0 + 37)], PAPER[2]).rect(x0 + bx, y0 + 30, 2, 5, PAPER[3])
        b.rect(x0 + bx + 1, y0 + 28, 4, 2, NUT[3]).px(x0 + bx + 1, y0 + 28, NUT[4])
        over(cv, b, LACQ[0])
    # 등롱
    for lx, ly in ((19, 16), (47, 16)):
        b = like(cv)
        b.line([(x0 + lx + 3, y0 + ly - 4), (x0 + lx + 3, y0 + ly)], wood[0])
        b.oval(x0 + lx, y0 + ly, 7, 9, FIRE[3]).oval(x0 + lx + 1, y0 + ly + 1, 4, 6, FIRE[4]).rect(x0 + lx + 1, y0 + ly, 5, 1, RED[2]).rect(x0 + lx + 1, y0 + ly + 8, 5, 1, RED[2])
        over(cv, b)
    # 군밤을 그린 깃발
    flag = like(cv)
    fx = x0 - 13
    flag.rect(fx + 11, y0 - 6, 2, 64, wood[2]).rect(fx + 11, y0 - 6, 1, 64, wood[4]).rect(fx - 1, y0 - 3, 13, 1, wood[3])
    flag.rect(fx, y0 - 2, 10, 23, PAPER[3]).rect(fx + 9, y0 - 2, 1, 23, PAPER[1]).rect(fx, y0 + 20, 10, 1, PAPER[1])
    flag.grid(fx + 1, y0 + 1, MARKS["nut"], {"#": LACQ[2]}).grid(fx + 1, y0 + 11, MARKS["fire"], {"#": RED[1], "o": FIRE[3]})
    over(cv, flag)


def right_grove(cv: Cv) -> None:
    """좌판 뒤에 선 밤나무 두 그루"""
    for x0, k in ((372, 0), (452, 1)):
        one = like(cv)
        tube(one, [(x0, 118, 7), (x0 + 2, 92, 6), (x0 - 1, 66, 5), (x0 + 3, 44, 3)], BARK, 8850 + k, 1.6)
        tube(one, [(x0, 74, 3.4), (x0 + 14, 58, 2.8), (x0 + 22, 46, 2)], BARK, 8852 + k, 1.4)
        over(cv, one, LACQ[0])
    one = like(cv)
    foliage(one, [(386, 50, 22, 12, -0.14), (466, 40, 24, 16, -0.14), (358, 46, 16, 11, -0.04), (430, 40, 22, 12, -0.1), (446, 26, 26, 13, 0.0), (384, 36, 22, 12, 0.05), (474, 18, 20, 12, 0.02), (416, 30, 22, 11, 0.06)], NEAR_WOODS[0], 8860, cell=(3, 2.4), rough=0.6)
    over(cv, one, LACQ[0])
    r = rng(8861)
    for _ in range(30):
        lx, ly = float(r.uniform(346, 478)), float(r.uniform(16, 56))
        if alpha(one)[int(ly), int(lx)]:
            whorl(cv, lx, ly, 6, r.uniform(0, 1), ((FOX[1], FOX[2], FOX[3]), (BRASS[1], BRASS[2], BRASS[3]), (LACQ[2], RED[2], RED[3]))[int(r.integers(3))], 6)
    for bx, by, rad, s in ((362, 56, 5, 1), (400, 50, 5, 2), (470, 54, 5.4, 3)):
        b = like(cv)
        burr(b, bx, by, rad, 3.6, 8870 + s, n=36)
        over(cv, b, LACQ[0])


def heap(cv: Cv, cx: float, foot: float, half: float, tall: float, seed: int) -> None:
    """앞쪽 귀퉁이에 긁어모은 낙엽 더미. 위는 볕을 받고 아래는 그늘진다"""
    r = rng(seed)
    cols = [(FOX[0], FOX[1], FOX[2]), (BRASS[0], BRASS[1], BRASS[2]), (LACQ[1], FOX[0], FOX[1]), (FOX[1], FOX[2], FOX[3]), (BRASS[1], BRASS[2], BRASS[3])]
    x, y = mesh(BW, BH)
    lay(cv, x * 0, [LACQ[1]], (np.abs(x - cx) < half) & (y > foot - tall * (1 - ((x - cx) / half) ** 2)))
    pts = []
    for _ in range(int(half * tall * 0.05)):
        q = r.uniform(-0.95, 0.95)
        up = r.uniform(0, 1)
        lx = cx + q * half
        if -8 < lx < BW + 8:
            pts.append((foot - up * tall * (1 - q * q), lx, up))
    for ly, lx, up in sorted(pts):
        c = cols[int(np.clip(up * 3 + r.uniform(0, 2), 0, 4))]
        one = Cv(24, 24)
        whorl(one, 12, 12, r.uniform(8, 10.5), r.uniform(0, 1), c, int(r.integers(5, 7)), 0.24)
        ring = one.copy().outline(LACQ[1] if up < 0.7 else FOX[0])
        paste_in(cv, ring, round(lx) - 12, round(ly) - 12)


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    ridge(cv, smooth_line([(0, 58), (60, 46), (120, 56), (180, 62), (240, 70), (300, 60), (360, 48), (420, 56), (480, 46)], 8510, 10), 8511, (LACQ[4], LACQ[3], FOX[2]), 26)
    a = smooth_line([(0, 58), (60, 62), (130, 70), (190, 80), (246, 86), (300, 80), (350, 68), (420, 62), (480, 56)], 8520, 7)
    woods(cv, a, 4.4, FAR_WOODS, 8521, 5.0, 6, 5.5)
    b = smooth_line([(0, 72), (70, 76), (130, 83), (190, 94), (246, 100), (304, 94), (350, 84), (420, 78), (480, 72)], 8530, 5)
    woods(cv, b, 6.6, MID_WOODS, 8531, 7.2, 5, 6.5)
    x, y = mesh(BW, BH)
    brothers_house(cv)
    wear = ground(cv)
    knoll(cv)
    # 숲 자락의 덤불. 땅과 숲이 한 줄로 갈리지 않게 한다
    r = rng(8540)
    lay(cv, x * 0, [DIRT[0]], (np.abs(x - 246) > 86) & (y > 100) & (y < 104 + fbm(x, x * 0, 6, 9, 8541, 2) * 5))
    for bx in np.arange(84, 420, 8.0):
        if abs(bx - 246) > 84:
            canopy(cv, bx + r.uniform(-3, 3), 101 + r.uniform(-3, 2), r.uniform(5, 8.5), NEAR_WOODS[int(r.integers(3))], int(r.integers(1 << 30)))
    scatter(cv, wear)
    right_grove(cv)
    stall(cv, 398, 64)
    old_tree(cv)
    r = rng(8905)
    for ly in np.linspace(118, 130, 230):
        big_leaf(cv, 40 + r.uniform(-1, 1) * (56 - abs(ly - 124) * 2), ly, r.uniform(1.6, 2.6), int(r.integers(99)), LEAFY[int(r.integers(4))])
    for one, px, py in ((roast(1), 366, 88), (sack(), 452, 98), (pile(), 58, 104)):
        paste_in(cv, one, px, py)
    heap(cv, -4, 242, 62, 34, 8901)
    heap(cv, 486, 242, 66, 32, 8902)
    for one, px, py in ((hollow(), 12, 184), (mat(), 422, 198)):
        paste_in(cv, one, px, py)
    # 바람에 지는 잎
    r = rng(8910)
    for i in range(30):
        lx, ly = int(r.integers(90, 440)), int(r.integers(16, 132))
        big_leaf(cv, lx, ly, r.uniform(1.0, 2.6), int(r.integers(99)), ((FOX[3], FOX[2], FOX[1]), (BRASS[3], BRASS[2], BRASS[1]), (RED[3], RED[2], RED[1]))[i % 3])
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

def king() -> tuple[str, int, int]:
    return ("boss_nutbros.png", 128, 112) if (OUT / "boss_nutbros.png").exists() else ("boss_bullfrog.png", 128, 112)


def mob(k: int) -> Image.Image:
    """이 사냥터의 몹이 아직 없으면 개미 둑의 몹을 빌려 세운다(미리보기 전용)"""
    own = (OUT / "mobs_chestnut.png").exists()
    return cell("mobs_chestnut.png" if own else "mobs_anthill.png", 0, k if own else k % 4, 48, 48)


PLAN = ["######################", "######################", "########......########", "######..........######", "#####............#####", "####..............####", "###...............####",
        "###.......##.......###", "###......####......###", "###................###", "##..................##", "####.......###......##", "#####.....####....####", "######################", "######################"]
LANE = [(10, 5), (10, 6), (9, 6), (8, 7), (7, 7), (7, 8), (7, 9), (8, 10), (8, 11), (8, 12)]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], boss: bool = True) -> Cv:
    """게임과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    way = {(i + k, j) for i, j in LANE for k in (0, 1)} | {(i, 10) for i in range(9, 17)} | {(16, 9), (16, 8), (17, 8), (16, 11), (16, 12)}
    way = {p for p in way if not solid(*p)}
    r = rng(8950)
    cv = Cv(cw * T, ch * T)
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            elif (i, j) in way:
                near = [(i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j)]
                mask = sum(1 << k for k, p in enumerate(near) if p not in way and not solid(*p))
                name = f"edge{mask}" if mask else f"path{r.integers(4)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
            if not solid(i, j):
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
    cv.im.alpha_composite(dark)
    put = [(ps[f"{ID}_{n}"].im, i, j) for n, i, j in (
        ("seat", 10.5, 4), ("tree", 6, 5), ("tree", 15, 5), ("hollow", 4, 7), ("sack", 14, 7), ("mat", 4, 9), ("roast0", 13, 11), ("roast1", 5, 11), ("pile", 17, 6),
        ("tree", 18, 11), ("pile", 9, 9), ("sack", 6, 12), ("hollow", 17, 12), ("roast2", 13, 6))]
    field_ = Image.open(OUT / "heroes_field.png").convert("RGBA")
    put += [(field_.crop((0, k * 144, 48, k * 144 + 48)), i, j) for k, (i, j) in enumerate(((10, 10), (8, 9), (7, 11), (11, 11)))]
    put += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 9), (14, 9), (15, 8), (17, 10), (12, 7), (7, 7)))]
    for im, i, j in sorted(put, key=lambda q: q[2]):
        px, py = round(i * T + 12), j * T + 21
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    if boss:
        name, kw, kh = king()
        px, py = round(10.5 * T + 12), 5 * T + 21
        shade_oval(cv, px, py, 84, 10)
        paste_in(cv, Cv(kw, kh).paste(cell(name, 0, 0, kw, kh), 0, 0), px - kw // 2, py - kh + 4)
    return cv


def battle(back: Cv, boss: bool) -> Cv:
    cv = back.copy()
    name, kw, kh = king()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), px, py) for k, (px, py) in enumerate(((198, 156), (206, 216), (140, 140), (148, 200)))]
    if boss:
        who += [(cell(name, 0, 0, kw, kh), 324, 206)]
    else:
        who += [(mob(k), px, py) for k, px, py in ((0, 280, 150), (1, 276, 214), (2, 340, 142), (3, 336, 196), (4, 392, 170), (5, 396, 220))]
    for im, px, py in sorted(who, key=lambda q: q[2]):
        shade_oval(cv, px, py, 26 if im.width < 100 else 90, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 3)
    return cv


def gather(out: Path) -> None:
    """마지막 미리보기를 한 장에 모은다"""
    w = 1440
    def load(n: str) -> Image.Image:
        im = Image.open(out / f"{n}.png")
        return im.resize((w, round(im.height * w / im.width)), Image.Resampling.NEAREST) if im.width > w else im
    cols = [[load(n) for n in ("map", "props", "tiles")], [load(n) for n in ("bg", "battle", "battle_king")]]
    big = Image.new("RGB", (w * 2 + 12, max(sum(i.height + 12 for i in c) for c in cols)), (24, 16, 16))
    for k, col in enumerate(cols):
        at = 0
        for im in col:
            big.paste(im, (k * (w + 12), at))
            at += im.height + 12
    big.save(out / "all.png")


def inspect(ts: dict[str, Cv], ps: dict[str, Cv], back: Cv) -> None:
    parts = (("top", range(2)), ("face", range(3)), ("base", range(3)), ("floor", range(6)), ("extra", range(2)), ("edge", range(1, 16)), ("path", range(4)))
    if set(ts) != {f"{ID}_{k}{i}" for k, n in parts for i in n}:
        raise ValueError("타일 이름이 규격과 다름")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"{ID}_{n}": s for n, s in SIZES.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError("bg_chestnut: 빈 픽셀 또는 크기 오류")
    flat_top(back, "bg_chestnut")


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 5, bg="#ffffff")
        preview(pim, out / "props.png", 6, bg=BRASS[0])
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_empty.png", 3)
        gather(out)
    inspect(ts, ps, back)
    for im, n in ((tim, "tiles_chestnut"), (pim, "props_chestnut"), (back.im, "bg_chestnut")):
        check(im, n)
    save(tim, "tiles_chestnut.png", tpos)
    save(pim, "props_chestnut.png", ppos)
    save(back.im, "bg_chestnut.png")


if __name__ == "__main__":
    main()
