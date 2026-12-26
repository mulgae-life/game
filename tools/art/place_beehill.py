"""곁 사냥터 "벌집 언덕"(beehill)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_beehill.py [미리보기 폴더]
- 출력: public/assets/의 tiles_beehill·props_beehill(png, json)과 bg_beehill.png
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
from region_goblin import grain
from world import (BH, BW, T, alpha, check, clean, clipped, crag, fbm, flat_top, foliage, ground_uv, ink, lay, mesh,
                   paste_in, pebble, rim, rng, rock_field, rock_levels, spots, stone, tile_noise, tube)

GRASS, LEAF, DIRT, ROCK, HAIR = PAL["grass"], PAL["leaf"], PAL["dirt"], PAL["rock"], PAL["hair"]
BRASS, FIRE, FOX, LACQ, PAPER = PAL["brass"], PAL["fire"], PAL["fox"], PAL["lacquer"], PAL["paper"]
IVORY, ROSE, RED, PURPLE, STEEL = PAL["ivory"], PAL["rose"], PAL["red"], PAL["purple"], PAL["steel"]
GLOW, WHITE = PAL["glow"][0], PAL["mono"][2]

# 누런 흙벼랑. 어두운 색에서 밝은 색 순서
EARTH = [ROCK[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
STRAW = [DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
OLIVE = [LEAF[0], GRASS[0], GRASS[1], GRASS[2], GRASS[4], GRASS[5]]
HONEY = [FOX[1], FOX[2], FIRE[3], FIRE[4]]

# 벌집의 빛 단계(그늘, 보통, 볕). 벽 / 빈 방 셋 / 꿀 찬 방 넷 / 밀랍으로 덮은 방 셋
CELLS = [
    [BRASS[1], INK, HAIR[0], LACQ[0], LACQ[0], FOX[0], FOX[1], FOX[2], DIRT[0], BRASS[0], BRASS[0]],
    [BRASS[2], HAIR[0], LACQ[0], LACQ[1], FOX[0], FOX[1], FOX[2], FIRE[3], BRASS[0], BRASS[1], BRASS[1]],
    [BRASS[3], LACQ[0], LACQ[1], FOX[0], FOX[1], FOX[2], FIRE[3], FIRE[4], BRASS[1], BRASS[2], BRASS[2]],
]
EMPTY, FULL, SHUT = 0, 1, 2


# ---------------------------------------------------------------- 벌집과 꿀

def hexes(x: np.ndarray, y: np.ndarray, w: float, row: float, ox: float = 0, oy: float = 0):
    """꼭짓점이 위를 보는 육각 칸. 칸 번호, 벽까지의 틈, 중심에서의 변위"""
    j0 = np.floor((y - oy) / row).astype(int)
    f1, f2 = np.full(x.shape, 99.0), np.full(x.shape, 99.0)
    ci, cj = np.zeros(x.shape, int), np.zeros(x.shape, int)
    dx, dy = np.zeros(x.shape), np.zeros(x.shape)
    for dj in (-1, 0, 1, 2):
        j = j0 + dj
        off = ox + (j % 2) * w / 2
        i0 = np.floor((x - off) / w).astype(int)
        for di in (0, 1):
            i = i0 + di
            ex, ey = x - off - i * w, y - oy - j * row
            d = np.hypot(ex, ey)
            near = d < f1
            f2 = np.where(near, f1, np.minimum(f2, d))
            f1 = np.where(near, d, f1)
            ci, cj = np.where(near, i, ci), np.where(near, j, cj)
            dx, dy = np.where(near, ex, dx), np.where(near, ey, dy)
    return ci, cj, f2 - f1, dx, dy


def cell_index(kind: np.ndarray, gap: np.ndarray, dx: np.ndarray, dy: np.ndarray, wall: float, w: float) -> np.ndarray:
    """칸의 종류를 CELLS의 색 번호로 바꾼다. 빈 방은 왼쪽 위 안벽이 그늘, 오른쪽 아래 안벽이 볕이다"""
    s = (dx * 0.6 + dy * 0.8) / w
    k = 1 + (s > -0.08) + (s > 0.24)
    k = np.where(kind == FULL, 5 + (s < 0.16) * 1 - (s > 0.30) * 1, k)
    k = np.where((kind == FULL) & (np.hypot(dx + w * 0.17, dy + w * 0.20) < max(0.8, w * 0.09)), 7, k)
    k = np.where(kind == SHUT, 9 - (s > 0.20) * 1 + (s < -0.16) * 1, k)
    return np.where(gap < wall, 0, k)


def paint_cells(cv: Cv, idx: np.ndarray, light: np.ndarray, mask: np.ndarray) -> None:
    light = np.clip(light, 0, 2).astype(int)
    for n in range(3):
        lay(cv, idx.astype(float), CELLS[n], mask & (light == n))


def kinds(seed: int, ci: np.ndarray, cj: np.ndarray, full: float, shut: float) -> np.ndarray:
    v = rng(seed).random((64, 64))[cj % 64, ci % 64]
    return np.where(v < full, FULL, np.where(v < full + shut, SHUT, EMPTY))


def drip(cv: Cv, x: int, y: int, ln: int, w: int = 3, ramp: Sequence[str] = HONEY) -> None:
    """흘러내리는 꿀 한 줄기. 끝이 방울로 맺힌다"""
    for j in range(ln):
        end = ln - 1 - j
        a, b = 0, w
        if end > 3 and w > 2 and j > 2:
            b = w - 1
        if end == 0:
            a, b = (1, w - 1) if w > 2 else (0, 1)
        for i in range(a, b):
            cv.px(x + i, y + j, ramp[2] if i == a and end else ramp[0] if i == b - 1 or end == 0 else ramp[1])
    if ln > 4 and w > 2:
        cv.px(x, y + ln - 3, ramp[3]).px(x + 1, y + ln - 3, ramp[2])


def drips(cv: Cv, body: np.ndarray, at: Sequence[tuple[int, int, int]], ramp: Sequence[str] = HONEY) -> None:
    """덩어리의 아랫선에서 떨어지는 꿀. at은 (x, 길이, 굵기)"""
    for px, ln, w in at:
        drip(cv, px, int(np.nonzero(body[:, px + w // 2])[0][-1]) - 1, ln, w, ramp)


def bee(cv: Cv, x: int, y: int, left: bool = True, far: bool = False) -> None:
    """멀리 나는 벌 한 마리"""
    rows = [".ww.", "oyky", ".yk."] if not far else ["w.", "yk"]
    if not left:
        rows = [r[::-1] for r in rows]
    cv.grid(x, y, rows, {"w": IVORY[3], "o": INK, "y": FIRE[3], "k": INK})


# ---------------------------------------------------------------- 타일

TUFTS = [["l..", "ml.", ".md"], ["..l", ".lm", "dm."], ["l.l", "mlm", ".d."], [".l", "lm", "d."], ["l.", "m.", "dd"]]


def tuft(cv: Cv, x: int, y: int, k: int, lo: int = 2, hi: int = 4) -> None:
    cv.grid(x, y, TUFTS[k % len(TUFTS)], {"l": GRASS[hi], "m": GRASS[max(hi - 1, 0)], "d": GRASS[lo]})


def clover(cv: Cv, x: int, y: int, lit: bool = False) -> None:
    """토끼풀 잎 하나"""
    cv.grid(x, y, [".a.", "bab", ".d."] if not lit else [".a.", "aab", ".db"], {"a": LEAF[3], "b": LEAF[2], "d": GRASS[1]})


def sward(var: int) -> Cv:
    """토끼풀이 섞인 볕 든 풀밭"""
    cv = Cv(T, T)
    lay(cv, clean((grain(5, 9, 3011, var) > 0.30).astype(float), 2), [GRASS[2], GRASS[3]])
    for i, (x, y) in enumerate(spots(3100 + var, 12, 0, T - 3, 4.4)):
        if i % 3 == 1:
            clover(cv, x, y, i % 2 == 0)
            if i % 2 and x < T - 6 and y < T - 5:
                clover(cv, x + 3, y + 1, True)
        else:
            tuft(cv, x, y, i + var, hi=4)
    # 여러 변종에 두면 넓은 풀밭에서 점들이 줄을 선다
    if var == 1:
        cv.dots([(16, 5), (17, 5)], IVORY[2]).dots([(16, 6), (17, 6)], IVORY[1]).px(17, 7, GRASS[1])
    if var == 4:
        cv.px(6, 16, BRASS[3]).px(6, 17, BRASS[1])
    return cv


def posy(var: int) -> Cv:
    """들꽃 무더기"""
    cv = sward(var + 6)
    at = [(5, 7), (10, 4), (15, 8), (9, 11), (4, 14), (14, 14)] if var == 0 else [(11, 5), (6, 8), (16, 10), (11, 12), (5, 15)]
    for i, (x, y) in enumerate(at):
        cv.dots([(x + 1, y + 3), (x + 1, y + 4), (x + 2, y + 5)], GRASS[0]).px(x, y + 4, LEAF[3]).px(x + 2, y + 3, LEAF[3])
        pet, dim = ((IVORY[3], IVORY[1]), (ROSE[2], ROSE[1]))[i % 2] if var == 0 else ((PURPLE[3], PURPLE[2]), (BRASS[3], BRASS[1]))[i % 2]
        if i % 3 == 2:
            cv.dots([(x, y + 1), (x + 1, y)], pet).dots([(x + 1, y + 1), (x + 1, y + 2)], dim)
        else:
            cv.dots([(x + 1, y), (x, y + 1), (x + 2, y + 1)], pet).px(x + 1, y + 2, dim).px(x + 1, y + 1, FIRE[3] if pet != BRASS[3] else FOX[1])
    return cv


def lane(var: int, plain: bool = False) -> Cv:
    """꽃가루가 내려앉은 누런 흙길"""
    cv = Cv(T, T)
    n = grain(4, 9, 3023, var)
    # 모든 변종이 함께 쓰는 가장자리에 밝은 얼룩이 걸리면 한 칸마다 되풀이되어 보인다
    lay(cv, clean((n > 0.27) + ((n > (0.86 if plain else 0.83)) & (rim() > 0.6)).astype(float), 2), [DIRT[3], PAPER[0], DIRT[4]])
    r = rng(3030 + var)
    for i, (x, y) in enumerate(spots(3031 + var, 2 if plain else 3, 2, T - 7, 7)):
        if i == 0 and not plain and var % 2:
            pebble(cv, x, y, [DIRT[1], DIRT[2], DIRT[4], PAPER[2]], big=var == 1)
        else:
            ln = int(r.integers(3, 6))
            cv.line([(x, y), (x + ln, y)], DIRT[3]).line([(x + 1, y + 1), (x + ln - 1, y + 1)], DIRT[4])
    # 꽃가루
    for x, y in spots(3060 + var, 2 if plain else 4, 2, T - 4, 6):
        cv.px(x, y, BRASS[2])
        if (x + y) % 3 == 0:
            cv.px(x + 1, y, BRASS[3])
    return cv


EDGE_SEED = 3633


def lane_edge(mask: int) -> Cv:
    """풀밭과 닿는 쪽이 풀로 덮인 길. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽"""
    cv, g = lane(mask % 4, plain=True), sward((0, 3, 5)[mask % 3])
    x, y = mesh(T, T)
    n = tile_noise(6, EDGE_SEED, mask)
    wob = 3.0 + (n - 0.5) * 8
    near = np.full(x.shape, 99.0)
    for bit, d in ((1, y), (2, T - 1 - x), (4, T - 1 - y), (8, x)):
        if mask & bit:
            near = np.minimum(near, d)
    for bits, (cx, cy) in ((3, (16, 7)), (6, (16, 16)), (12, (7, 16)), (9, (7, 7))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 8 - np.hypot(x - cx, y - cy)), near)
    over = clean((near < wob).astype(float), 2) > 0
    arr, top = np.array(cv.im), np.array(g.im)
    arr[over] = top[over]
    lip = ~over & (np.roll(over, 1, 0) | np.roll(over, 1, 1)) & (x > 0) & (y > 0)
    cv.im = Image.fromarray(arr, "RGBA")
    return lay(cv, x * 0, [DIRT[2]], lip)


def bluff_top(var: int) -> Cv:
    """벼랑 위의 우거진 풀. 걸을 수 있는 풀밭보다 훨씬 어둡다"""
    cv = Cv(T, T)
    n = grain(6, 8, 3035, var)
    lay(cv, clean((n > 0.24) + (n > 0.80).astype(float), 2), [LEAF[0], GRASS[0], GRASS[1]])
    for i, (x, y) in enumerate(spots(3050 + var, 11, 0, T - 3, 4.6)):
        cv.grid(x, y, TUFTS[(i + var) % 5], {"l": GRASS[2] if i % 4 == 0 else GRASS[1], "m": GRASS[1], "d": LEAF[0]})
    return cv


# 벽에서 드러난 칸. 글자는 h 꿀, c 덮개, o 빈 방, . 흙. 줄마다 세 칸
# 홀수 줄의 첫 칸은 옆 타일에 걸치고 셋째 줄(0부터)은 아래 칸에 걸치므로 세 변종이 같다
VEINS = [
    ["...", "...", "o..", "coo", "hoo", ".o.", "..."],
    ["...", ".h.", "coo", "coo", "..c", "...", "..."],
    ["...", "...", "..o", "coo", "oc.", ".h.", "..."],
]


def bluff(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸(24x48)을 한 번에 그려 나눈다. 흙벼랑 가운데로 벌집 층이 지나간다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    tone, edge, dx, dy = rock_field(T, h, 12, 12, 3041, var, (2,))
    lev = rock_levels(tone, edge, dx, dy, spread=1.3, slope=1.5) + np.interp(y, [0, 8, 24, 40, 48], [0.7, 0.4, 0.0, -0.8, -1.3])
    lev = np.where(edge < 0.08, np.minimum(lev, 0.9), np.clip(lev, 1, 4.9))
    lay(cv, clean(np.floor(lev)), EARTH)

    ci, cj, gap, ex, ey = hexes(x, y, 8, 7, 4, 3)
    ci = (ci + (cj % 2)) % 3  # 홀수 줄은 0번 칸이 타일 경계에 걸친다
    cj = np.clip(cj, 0, 6)
    code = np.array([[".ohc".index(c) for c in row] for row in VEINS[var]])[cj, ci]
    open_ = code > 0
    kind = np.select([code == 2, code == 3], [FULL, SHUT], EMPTY)
    light = np.where(y < 26, 1, 0)
    paint_cells(cv, cell_index(kind, gap, ex, ey, 1.0, 8), light, open_)
    # 흙이 떨어져 나간 턱: 위쪽은 그늘지고 아래쪽은 빛을 받는다
    up = np.zeros_like(open_)
    up[1:] = open_[:-1]
    dn = np.zeros_like(open_)
    dn[:-1] = open_[1:]
    lay(cv, x * 0, [EARTH[0]], dn & ~open_)
    lay(cv, (y < 30) * 1.0, [EARTH[2], EARTH[4]], up & ~open_ & ~dn)

    r = rng(3042, var)
    lip = [4] + [int(v) for v in r.integers(3, 8, 7)] + [4]
    top = np.round(np.interp(np.arange(T), np.linspace(0, T, 9), lip)).astype(int)
    for i in range(T):
        jag = int(top[i]) + (1 if (i * 7 + var * 3) % 5 < 2 else 0)
        cv.rect(i, 0, 1, jag, GRASS[2]).px(i, 0, GRASS[1]).px(i, jag - 1, GRASS[3 if i % 3 else 4]).px(i, jag - 2, GRASS[3])
        cv.rect(i, jag, 1, 2, EARTH[0 if i % 4 else 1])

    # 꿀은 칸 하나 안에서 맺힌다. 위아래 칸을 아무 번호로나 이어 붙이기 때문이다
    dark = [FOX[0], FOX[1], FOX[2], FIRE[3]]
    for dx0, y0, ln, w, ramp in ([(6, 28, 13, 3, dark)], [(14, 7, 12, 3, [FOX[0], FOX[2], FIRE[3], BRASS[3]]), (18, 7, 7, 2, dark)], [(17, 35, 8, 3, dark), (10, 40, 5, 2, dark)])[var]:
        drip(cv, dx0, y0, ln, w, ramp)

    foot = [43] + [int(v) for v in r.integers(41, 45, 5)] + [43]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        for j in range(int(bot[i]), h):
            cv.px(i, j, EARTH[0] if j == bot[i] else GRASS[0] if j < 45 else GRASS[1] if j < 47 else GRASS[2])
    pebble(cv, int(r.integers(1, 8)), 42, EARTH, big=True)
    for i, bx in enumerate((1, 6, 11, 16, 20)):
        tuft(cv, bx + var % 2, 44 + (i + var) % 2, i + var, 0, 3)
    up_, dn_ = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn_.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn_


def tiles() -> dict[str, Cv]:
    out = {f"beehill_top{i}": bluff_top(i) for i in range(2)}
    for i in range(3):
        out[f"beehill_face{i}"], out[f"beehill_base{i}"] = bluff(i)
    out |= {f"beehill_floor{i}": sward(i) for i in range(6)} | {f"beehill_extra{i}": posy(i) for i in range(2)}
    return out | {f"beehill_path{i}": lane(i) for i in range(4)} | {f"beehill_edge{i}": lane_edge(i) for i in range(1, 16)}


# ---------------------------------------------------------------- 소품

def part(cv: Cv, one: Cv, sep: str = INK) -> None:
    """부품을 얹되, 먼저 그린 것과 만나는 자리에 선을 둘러 떼어 놓는다"""
    lay(cv, np.zeros((cv.h, cv.w)), [sep], alpha(one.copy().outline()) & alpha(cv))
    cv.paste(one, 0, 0)


def comb_lump(cv: Cv, inside: np.ndarray, bulge: np.ndarray, w: float, row: float, seed: int, ox: float = 0, oy: float = 0,
              full: float = 0.35, shut: float = 0.3) -> None:
    """벌집 덩어리. bulge는 0(그늘)~3(볕). 칸마다 한 가지 밝기를 쓴다"""
    x, y = mesh(cv.w, cv.h)
    ci, cj, gap, dx, dy = hexes(x, y, w, row, ox, oy)
    cx, cy = np.clip(np.round(x - dx), 0, cv.w - 1).astype(int), np.clip(np.round(y - dy), 0, cv.h - 1).astype(int)
    idx = cell_index(kinds(seed, ci, cj, full, shut), gap, dx, dy, 1.0, w)
    paint_cells(cv, idx, np.where(gap < 1.0, bulge, bulge[cy, cx]), inside)


def straw_cone(cv: Cv, cx: float, top: float, eave: float, hw: float, seed: int) -> None:
    """짚을 엮어 씌운 고깔"""
    x, y = mesh(cv.w, cv.h)
    v = np.clip((y - top) / (eave - top), 0, 1.3)
    half = 1.6 + (hw - 1.6) * v ** 0.82
    s = (x - cx) / half
    u = (x - cx) / (0.22 + 0.78 * v)
    jag = (fbm(x, x * 0, 1.4, 9, seed, 1) - 0.5) * 4 - 2.4 * s**2
    m = (np.abs(s) <= 1) & (y >= top) & (y < eave + jag)
    n = fbm(u + 60, y, 1.7, 9, seed + 1, 2)
    lev = 3.3 - s * 1.5 + (n - 0.5) * 3.2 - (v > 0.86) * 1.0
    for k, vv in enumerate((0.42, 0.72)):
        d = y - (top + (eave - top) * vv + 1.6 * s**2 + (fbm(x, x * 0, 1.8, 9, seed + 4 + k, 1) - 0.5) * 2.5)
        lev = np.where((d >= 0) & (d < 1), lev - 1.8, np.where((d >= -2) & (d < 0), lev + 0.6, lev))
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), STRAW, m)


def hive() -> Cv:
    cv = Cv(28, 40)
    # 받침돌
    stone(cv, 13.5, 35, 10.5, 4.6, 3201, facet=6, bias=0.2, flat=0.8)
    x, y = mesh(28, 40)
    one = Cv(28, 40)
    s = (x - 13.5) / 8.2
    n = fbm(x * 1.0, y, 1.8, 11, 3202, 2)
    body = (np.abs(s) <= 1) & (y >= 15) & (y <= 33.5 + np.sqrt(np.clip(1 - s**2, 0, 1)) * 1.4)
    bark = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
    lay(one, clean(np.clip(np.floor(3.2 - s * 1.7 + (n - 0.5) * 3.4), 0, 5)), bark, body)
    for yy in (22, 31):
        for i in range(28):
            b = yy + round(math.sqrt(max(0, 1 - ((i - 13.5) / 8.2) ** 2)) * 1.4)
            if body[b, i]:
                one.px(i, b, PAPER[2] if (i + b) % 3 else PAPER[0]).px(i, b + 1, bark[0])
    # 벌이 드나드는 문과 흘러나온 꿀
    one.oval(10, 25, 7, 4, INK).rect(10, 28, 7, 1, DIRT[4]).rect(11, 26, 5, 1, LACQ[0])
    drip(one, 14, 28, 7, 2)
    part(cv, one)
    cap = Cv(28, 40)
    straw_cone(cap, 13.5, 4, 20.5, 12, 3204)
    # 꼭대기를 묶은 매듭과 삐친 짚
    cap.line([(13, 5), (11, 1)], STRAW[4]).line([(14, 5), (14, 1)], STRAW[5]).line([(14, 5), (17, 2)], STRAW[3]).rect(12, 5, 4, 2, RED[1]).rect(12, 5, 3, 1, RED[2])
    part(cv, cap)
    ink(cv)
    bee(cv, 20, 27)
    bee(cv, 1, 23, left=False)
    return cv


def bark_ramp() -> list[str]:
    return [HAIR[0], DIRT[0], ROCK[2], ROCK[3], ROCK[4]]


def hung_comb(cv: Cv, cx: float, top: float, hw: float, ht: float, w: float, row: float, seed: int) -> None:
    """가지에 매달린 벌집 한 덩이. 위가 넓고 아래로 갈수록 좁다"""
    x, y = mesh(cv.w, cv.h)
    u, v = (x - cx) / hw, (y - top) / ht
    m = (np.abs(u) < np.interp(v, [0, 0.15, 0.4, 0.65, 0.88, 1.0], [0.66, 0.92, 1.0, 0.86, 0.46, 0.14])) & (v >= 0) & (v < 1)
    comb_lump(cv, m, np.clip(np.floor(2.5 - u * 1.2 - v * 1.1), 0, 2), w, row, seed, cx, top, 0.24, 0.10)
    # 오른쪽 아래의 도톰한 테
    far = m & ~(np.roll(m, -1, 0) & np.roll(m, -1, 1))
    lay(cv, x * 0, [BRASS[0]], far)


def combtree() -> Cv:
    cv = Cv(56, 76)
    b = bark_ramp()
    foliage(cv, [(26, 24, 22, 13, -0.25), (42, 26, 11, 8, -0.25)], OLIVE, 3210)
    tube(cv, [(17, 72, 6.6), (15, 60, 5.4), (15, 48, 5.0), (20, 36, 4.6), (25, 24, 3.6)], b, 3211, 1.3)
    tube(cv, [(7, 74, 1.8), (13, 67, 3.6)], b, 3212)
    tube(cv, [(27, 74, 1.8), (19, 67, 3.6)], b, 3213)
    tube(cv, [(18, 42, 3.8), (28, 33, 3.2), (40, 29, 2.6), (47, 26, 2)], b, 3214)
    tube(cv, [(17, 46, 3), (9, 36, 2.2), (6, 28, 1.6)], b, 3215)
    small, big = Cv(56, 76), Cv(56, 76)
    hung_comb(small, 47, 30, 8, 23, 7, 6, 3224)
    part(cv, small)
    hung_comb(big, 36.5, 28, 14, 35, 7, 6, 3227)
    part(cv, big)
    drips(cv, alpha(big), ((28, 6, 2), (35, 9, 3), (41, 6, 2)))
    drips(cv, alpha(small), ((49, 7, 2),))
    crown = Cv(56, 76)
    foliage(crown, [(45, 24, 9, 7, -0.12), (10, 29, 9, 8, -0.05), (49, 19, 6, 7, -0.12), (8, 20, 7, 8, 0.02), (36, 21, 11, 8, -0.05), (21, 25, 11, 8, -0.02),
                    (41, 13, 11, 8, 0.0), (17, 14, 11, 9, 0.08), (28, 10, 12, 8, 0.08), (28, 19, 10, 7, 0.06)], OLIVE, 3230)
    part(cv, crown, LEAF[0])
    # 꽃 핀 가지 끝
    for px, py in ((13, 11), (25, 7), (36, 12), (44, 17), (19, 22), (33, 21), (8, 24), (49, 24)):
        cv.dots([(px, py), (px + 1, py), (px, py + 1)], IVORY[3]).px(px + 1, py + 1, ROSE[2])
    ink(cv)
    bee(cv, 50, 44)
    bee(cv, 25, 65, left=False)
    return cv


def leafy(cv: Cv, x: float, y: float, ang: float, ln: float, wd: float, ramp: Sequence[str]) -> None:
    """가운데 맥이 있는 넓은 잎 한 장. (x, y)는 잎자루 자리"""
    gx, gy = mesh(cv.w, cv.h)
    c, s = math.cos(ang), math.sin(ang)
    u = ((gx - x) * c + (gy - y) * s) / ln
    v = (-(gx - x) * s + (gy - y) * c) / wd
    m = (u >= 0) & (u <= 1) & (np.abs(v) <= np.sin(np.pi * np.clip(u, 0, 1) ** 0.8))
    up = v * (1 if c >= 0 else -1) < 0
    lay(cv, np.where(up, 2, 1), ramp, m)
    lay(cv, gx * 0, [ramp[0]], m & (np.abs(v * wd) < 0.5) & (u < 0.8))


def rosette(cv: Cv, x: int, y: int, big: bool, ramp: Sequence[str], core: str) -> None:
    """접시꽃 한 송이. ramp는 어두운 색부터 셋"""
    rows = ([".hhm.", "hhmmm", "hmcmd", "mmmdd", ".mdd."] if big else [".hm.", "hmmd", "mcdd", ".dd."])
    cv.grid(x, y, rows, {"h": ramp[2], "m": ramp[1], "d": ramp[0], "c": core})


STALK = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]


def bloom0() -> Cv:
    """접시꽃. 곧은 대를 따라 꽃이 층층이 핀다"""
    cv = Cv(28, 32)
    for px, top in ((7, 10), (20, 7), (14, 2)):
        cv.line([(px, top), (px + (0 if px == 14 else (1 if px < 14 else -1)), 30)], STALK[2]).line([(px + 1, top + 3), (px + 1, 30)], STALK[1])
    for x, y, a, ln, wd in ((12, 27, 3.5, 11, 3.6), (16, 27, -0.35, 11, 3.6), (13, 30, 2.9, 12, 3.4), (15, 30, 0.2, 12, 3.4), (10, 22, 3.9, 8, 2.8), (19, 21, -0.75, 7, 2.6)):
        leafy(cv, x, y, a, ln, wd, [STALK[0], STALK[2], STALK[3]])
    pink, deep = [ROSE[0], ROSE[1], ROSE[2]], [RED[0], RED[1], RED[2]]
    for x, y, big, ramp in ((5, 9, False, pink), (18, 6, False, deep), (4, 13, True, pink), (18, 10, True, deep), (5, 19, True, pink), (17, 16, True, deep),
                            (13, 2, False, pink), (12, 6, True, pink), (11, 12, True, pink), (13, 18, True, pink)):
        one = Cv(28, 32)
        rosette(one, x, y, big, ramp, BRASS[3])
        part(cv, one, ramp[0] if ramp is pink else INK)
    cv.dots([(7, 7), (20, 4)], STALK[3])
    leafy(cv, 14, 30, -1.2, 8, 2.4, [STALK[0], STALK[2], STALK[4]])
    return ink(cv)


def globe(cv: Cv, cx: float, cy: float, r: float, ramp: Sequence[str]) -> None:
    """잔꽃이 공처럼 모인 꽃송이"""
    x, y = mesh(cv.w, cv.h)
    d = np.hypot(x - cx, y - cy)
    s = ((x - cx) * 0.6 + (y - cy) * 0.8) / r
    spark = ((x.astype(int) + y.astype(int) * 2) % 4 == 0) | ((x.astype(int) * 2 - y.astype(int)) % 5 == 0)
    lay(cv, np.clip(np.floor(2.0 - s * 1.5 + spark * 0.9), 0, len(ramp) - 1), ramp, d <= r + 0.25)


def bloom1() -> Cv:
    """자줏빛 공꽃과 흰 들국화가 섞인 덤불"""
    cv = Cv(28, 32)
    r = rng(3260)
    for k in range(15):
        a = -math.pi / 2 + (k - 7) * 0.17
        ln = 15 + r.uniform(-2, 4)
        tip = (round(14 + math.cos(a) * ln * 0.95), round(30 + math.sin(a) * ln))
        cv.line([(round(14 + (k - 7) * 0.6), 30), tip], STALK[1 + k % 3])
        cv.px(tip[0], tip[1], STALK[4])
    for x0, x1, top in ((13, 12, 9), (16, 21, 14), (11, 6, 15)):
        cv.line([(x0, 30), (x1, top)], STALK[3]).line([(x0 + 1, 30), (x1 + 1, top)], STALK[0])
    for cx, cy, rr in ((6.5, 12.5, 4.6), (21.5, 11, 4.9), (13, 5.8, 4.9)):
        one = Cv(28, 32)
        globe(one, cx, cy, rr, [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]])
        part(cv, one)
    for x, y in ((3, 20), (11, 17), (19, 19), (8, 23), (15, 24)):
        one = Cv(28, 32)
        one.grid(x, y, [".w.w.", "wwcww", ".cck.", "wwkwi", ".i.i."], {"w": IVORY[3], "i": IVORY[1], "c": FIRE[3], "k": FOX[1]})
        part(cv, one, LEAF[0])
    return ink(cv)


def honeypot() -> Cv:
    cv = Cv(28, 28)
    x, y = mesh(28, 28)
    # 바닥에 고인 꿀
    q = np.hypot((x - 14.5) / 12.2, (y - 23.6) / 2.9)
    lay(cv, np.clip(np.floor(2.6 - (y - 21.5) * 0.55), 0, 2), HONEY[:3], q <= 1)
    clay = [LACQ[0], LACQ[1], DIRT[1], LACQ[3], LACQ[4], FOX[3]]
    one = Cv(28, 28)
    t = (y - 8) / 16
    half = 9.4 * np.interp(t, [0, 0.15, 0.45, 0.8, 1], [0.70, 0.88, 1.0, 0.84, 0.62])
    s = (x - 13) / np.maximum(half, 1)
    m = (np.abs(s) <= 1) & (t >= 0) & (t <= 1)
    lay(one, np.clip(np.floor(3.3 - s * 1.9 - np.clip(t - 0.5, 0, 1) * 1.6), 0, 4), clay, m)
    one.rect(6, 13, 2, 4, clay[5]).px(6, 18, clay[5])
    # 육각 무늬 띠
    for px in (9, 14, 19):
        one.grid(px - 1, 17, [".a.", "a.a", "a.a", ".a."], {"a": BRASS[2] if px < 18 else BRASS[1]})
    part(cv, one)
    top = Cv(28, 28)
    top.oval(4, 4, 19, 7, clay[1]).oval(4, 4, 18, 6, clay[4]).oval(6, 5, 15, 4, HONEY[1]).oval(7, 5, 11, 3, HONEY[2]).rect(8, 5, 5, 1, HONEY[3])
    part(cv, top)
    # 아가리에서 넘친 꿀
    flow = Cv(28, 28)
    flow.poly([(7, 7), (20, 7), (21, 10), (6, 10)], HONEY[2])
    for dx, ln, w in ((6, 8, 3), (9, 13, 4), (13, 6, 3), (16, 10, 3), (19, 5, 2)):
        drip(flow, dx, 8, ln, w)
    lay(cv, x * 0, [LACQ[0]], alpha(flow.copy().outline()) & alpha(cv) & (y > 9))
    cv.paste(flow, 0, 0)
    # 꿀 뜨는 막대
    dip = Cv(28, 28)
    dip.line([(17, 6), (24, 1)], DIRT[3]).line([(18, 6), (25, 1)], DIRT[1])
    part(cv, dip)
    return ink(cv)


def waxrock() -> Cv:
    cv = Cv(36, 28)
    grey = [ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
    stone(cv, 16.5, 15.5, 15.5, 12.5, 3271, grey, facet=8, bias=0.2, flat=0.86)
    stone(cv, 29, 21, 6, 5.5, 3272, grey, facet=5, bias=0.1, flat=0.8)
    x, y = mesh(36, 28)
    # 돌 틈에 드러난 벌집
    face = Cv(36, 28)
    m = np.hypot((x - 21.5) / 8.5, (y - 16.5) / 6.5) < 1
    comb_lump(face, m, np.clip(np.floor(2.7 - (x - 21) / 9 - (y - 16) / 7), 0, 2), 7, 6, 3279, 3.5, 2.5, 0.42, 0.12)
    part(cv, face, LACQ[0])
    # 등에서 흘러 굳은 밀랍. 돌이 드러나게 줄기로만 길게 내려온다
    wax = Cv(36, 28)
    ends = [(3, 11), (5, 17), (7, 16), (8, 9), (11, 8), (12, 14), (14, 13), (15, 8), (20, 7), (22, 10), (24, 9), (25, 7), (28, 9)]
    low = np.interp(np.arange(36), [e[0] for e in ends], [e[1] for e in ends])
    roof = 2.5 + (np.abs(np.arange(36) - 15.5) / 13.5) ** 2.4 * 6
    body = (y >= roof[None, :]) & (y <= low[None, :]) & (x >= 3) & (x <= 28)
    dep = y - roof[None, :]
    lev = 3.4 - (x - 12) * 0.07 - dep * 0.2 - (low[None, :] - y < 1.2) * 0.8
    lay(wax, clean(np.clip(np.floor(lev), 0, 3)), [BRASS[1], BRASS[2], BRASS[3], FIRE[4]], body)
    part(cv, wax, ROCK[0])
    return ink(cv)


def hexdist(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """꼭짓점이 위를 보는 육각형의 중심에서 잰 거리(변까지)"""
    return np.maximum(np.abs(x), np.abs(x) * 0.5 + np.abs(y) * 0.8660254)


def bevel(cv: Cv, cx: float, cy: float, out: float, inn: float, ramp: Sequence[str], seed: int) -> None:
    """육각 테. 바깥으로 기운 여섯 면이 저마다 다른 밝기를 받는다"""
    x, y = mesh(cv.w, cv.h)
    dx, dy = x - cx, y - cy
    d = hexdist(dx, dy)
    side = np.abs(dx) >= np.abs(dx) * 0.5 + np.abs(dy) * 0.8660254
    # 왼쪽 위, 위 오른쪽, 오른쪽, 오른쪽 아래, 왼쪽 아래, 왼쪽
    lum = np.where(side, np.where(dx < 0, 3.2, 1.5), np.where(dy < 0, np.where(dx < 0, 4.2, 3.0), np.where(dx < 0, 1.7, 0.8)))
    mid = (out + inn) / 2
    lum = np.where(d < mid - 0.5, lum * -0.55 + 3.6, lum) + (fbm(x, y, 5, 3, seed, 2) - 0.5) * 1.1
    m = (d <= out) & (d > inn)
    lay(cv, clean(np.clip(np.floor(lum), 0, 4)), ramp, m)


SEAT = (96, 92)
WAXR = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]


def seat() -> Cv:
    """여왕의 자리. 육각 밀랍 등받이에 꿀이 흐르고, 양옆에 꿀 찬 육각 기둥이 팔걸이로 선다.
    여왕(약 106x100)의 뒤에서도 테와 자줏빛 등판이 보이게 크다. 등판은 여왕의 얼굴 높이다"""
    W, H = SEAT
    cv = Cv(W, H)
    x, y = mesh(W, H)
    cx, cy, R = 47.5, 52.0, 44.0
    d = hexdist(x - cx, y - cy)
    stand = y <= H - 4
    # 등받이 안쪽의 벌집. 가운데로 갈수록 볕이 든다
    back = Cv(W, H)
    comb_lump(back, (d <= 39) & stand, np.clip(np.floor(2.5 - (x - cx) / 36 - (y - cy) / 42), 0, 2), 8, 7, 3281, cx, cy, 0.42, 0.22)
    rim_ = Cv(W, H)
    bevel(rim_, cx, cy, R, 36.5, WAXR, 3282)
    lay(back, x * 0, [LACQ[0]], (d <= 36.5) & (d > 35.5) & stand)
    back.paste(Image.composite(rim_.im, Image.new("RGBA", (W, H)), Image.fromarray((stand * 255).astype(np.uint8))), 0, 0)
    cv.paste(back, 0, 0)
    # 가운데 자줏빛 비단 등판. 누빈 자리마다 금 단추
    pad = Cv(W, H)
    py = 48
    e = hexdist(x - cx, y - py)
    a, b = np.abs(((x - cx) + (y - py)) % 10 - 5), np.abs(((x - cx) - (y - py)) % 10 - 5)
    lay(pad, np.clip(np.floor(2.8 - (x - cx) / 24 - (y - py) / 24 - (np.minimum(a, b) < 0.6) * 1.1), 0, 3), [PURPLE[0], PURPLE[1], PURPLE[2], PURPLE[3]], e <= 22)
    lay(pad, x * 0, [BRASS[3]], (np.maximum(a, b) < 0.6) & (e <= 19))
    bevel(pad, cx, py, 25, 21, WAXR, 3283)
    part(cv, pad)
    # 위 테를 타고 흐르는 꿀
    flow = Cv(W, H)
    for dx in range(-33, 34):
        t = round(cy - R / 0.866 + abs(dx) * 0.577) + 1
        flow.rect(round(cx + dx), t, 1, 4 + (dx * dx + 3) % 3 // 2, HONEY[2] if dx < 10 else HONEY[1])
        flow.px(round(cx + dx), t + 1, HONEY[3] if dx % 9 < 6 and dx < 8 else HONEY[2])
    for dx, ln, w in ((-31, 30, 4), (-24, 12, 3), (-15, 8, 3), (6, 7, 3), (14, 9, 3), (22, 13, 3), (28, 34, 4)):
        drip(flow, round(cx + dx), round(cy - R / 0.866 + abs(dx + 1) * 0.577) + 4, ln, w)
    lay(cv, x * 0, [FOX[0]], alpha(flow.copy().outline()) & alpha(cv))
    cv.paste(flow, 0, 0)
    # 양옆 기둥: 육각 방을 쌓았다
    for px in (11, 84):
        for k, top in enumerate((52, 66, 80)):
            one = Cv(W, H)
            q = hexdist(x - px, y - top)
            lay(one, np.clip(np.floor(2.4 - (x - px) / 8 - (y - top) / 6), 0, 3), [FOX[1], FOX[2], FIRE[3], FIRE[4]], q <= 7)
            bevel(one, px, top, 8.6, 5.6, WAXR, 3290 + k)
            part(cv, one)
    # 앉는 자리: 방석과 밀랍 단
    base = Cv(W, H)
    base.rect(18, 77, 60, 13, BRASS[1]).rect(18, 77, 60, 1, BRASS[3]).rect(18, 89, 60, 1, BRASS[0])
    comb_lump(base, (x >= 18) & (x <= 77) & (y >= 79) & (y <= 88), np.where(x < 54, 1, 0).astype(float), 8, 7, 3285, 3.5, 83, 0.5, 0.2)
    part(cv, base)
    cush = Cv(W, H)
    c = np.hypot(np.abs((x - cx) / 28) ** 1.8, np.abs((y - 74) / 5.2) ** 1.8)
    lay(cush, np.clip(np.floor(3.3 - (x - cx) / 32 - (y - 70) / 3.6), 0, 3), [RED[0], RED[1], RED[2], RED[3]], c <= 1)
    cush.rect(23, 77, 50, 1, BRASS[2])
    for px in range(24, 72, 4):
        cush.px(px, 78, BRASS[3]).px(px, 79, BRASS[1])
    part(cv, cush)
    # 발치에 고인 꿀
    lay(cv, np.clip(np.floor(2.9 - (y - 88) * 0.9), 0, 2), HONEY[:3], (np.hypot((x - 44) / 36, (y - 89.2) / 1.9) <= 1) & (y < H - 1))
    # 꼭대기 장식: 붉은 구슬을 문 금꽃
    crest = Cv(W, H)
    crest.grid(40, 0, [
        "................",
        ".......yy.......",
        "..y...ywwy...y..",
        ".ywy..ywyo..ywy.",
        ".yoy.yyyyoo.yoy.",
        "..oyyyrrRyyyyo..",
        "...oyyrhRRyyo...",
        "....oyRRRRyo....",
        ".....oyRRyo.....",
        "......oooo......",
    ], {"y": BRASS[2], "w": FIRE[4], "o": BRASS[1], "r": RED[2], "R": RED[1], "h": RED[3]})
    part(cv, crest)
    return ink(cv)


def props() -> dict[str, Cv]:
    return {"beehill_hive": hive(), "beehill_combtree": combtree(), "beehill_bloom0": bloom0(), "beehill_bloom1": bloom1(),
            "beehill_honeypot": honeypot(), "beehill_waxrock": waxrock(), "beehill_seat": seat()}


# ---------------------------------------------------------------- 전투 배경

SUN = (280, 56, 11)


def sky(cv: Cv) -> None:
    """해가 낮게 걸린 꿀빛 하늘"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 90, 7, 3300, 3)
    d = np.hypot((x - SUN[0]) * 0.8, y - SUN[1])
    lev = np.clip(y / 21 + (n - 0.5) * 2.6 - 0.5, 0, 2)
    lay(cv, clean(np.where(y < 5 + n * 4, 0, np.floor(lev)), 2), [STEEL[3], IVORY[2], PAPER[3]])
    lay(cv, x * 0, [GLOW], clean((d + (n - 0.5) * 34 < 50).astype(float), 3) > 0)
    lay(cv, x * 0, [FIRE[4]], clean((d + (n - 0.5) * 9 < 19).astype(float), 3) > 0)
    lay(cv, x * 0, [WHITE], np.hypot(x - SUN[0], y - SUN[1]) < SUN[2])
    # 햇빛을 아래에서 받는 긴 구름
    c = fbm(x, y, 44, 6, 3302, 3)
    for cx, cy, w, h in ((196, 22, 46, 5), (352, 30, 62, 6), (432, 14, 50, 5), (246, 41, 32, 3), (446, 46, 40, 4)):
        e = np.hypot((x - cx) / w, (y - cy) / h) + (c - 0.5) * 1.7
        m = clean((e < 0.92).astype(float), 3) > 0
        lay(cv, clean((y - cy + (c - 0.5) * 9 > -0.5).astype(float) + (y - cy + (c - 0.5) * 9 > 2.6), 2), [IVORY[3], GLOW, PAPER[2]], m)


def dome(cv: Cv, cx: float, cy: float, w: float, h: float, seed: int, ramp: Sequence[str], beds: Sequence[tuple[str, str]],
         pitch: float, skew: float = 0.0) -> None:
    """둥근 꽃 언덕 하나. (cx, cy)는 꼭대기, w는 반폭, h는 꼭대기에서 자락까지. ramp는 그늘, 풀, 볕, 등선.
    꽃밭은 언덕의 둥근 등을 따라 이랑으로 휘어진다"""
    x, y = mesh(BW, BH)
    dx = (x - cx) / w
    rough = (fbm(x, x * 0, 7, 9, seed, 2) - 0.5) * 1.6
    line = np.round(cy + h * (1 - np.cos(np.pi * np.clip(np.abs(dx), 0, 1))) / 2 + rough)
    depth = y - line
    m = (depth >= 0) & (np.abs(dx) < 1) & (y < 101)
    face = dx * np.sign(SUN[0] - cx) if abs(SUN[0] - cx) > 30 else -np.abs(dx)
    n = fbm(x + depth, depth * 2, 16, 7, seed + 1, 2)
    lit = 1.35 + face * 1.5 + (n - 0.5) * 0.9 - np.clip(depth - 10, 0, 30) * 0.035
    if not beds:
        # 꽃밭이 없는 먼 언덕은 볕과 그늘의 주름으로 굴곡을 보인다
        fold = fbm(x - depth * 1.6 * np.sign(dx), depth * 1.4, 19, 13, seed + 5, 3)
        lit = lit + 0.35 + (fold - 0.5) * 3.4
    lev = np.where(depth < 1, 3, np.clip(np.floor(lit), 0, 2))
    lay(cv, clean(lev.astype(float), 2), ramp, m)
    if not beds:
        return
    # 꽃밭은 덩이로 심고, 그 안에 어두운 이랑이 지난다. 이랑은 멀어질수록(위로 갈수록) 촘촘하다
    furrow = np.sqrt(np.clip(depth, 0, None) * 6 + 4) / pitch * 1.5 + dx * skew
    row = np.floor(furrow)
    plot = fbm(x + depth * 0.7, depth * 2.2, 30, 11, seed + 2, 2)
    on = m & (depth > 2) & (y < 95) & (np.abs(dx) < 0.86) & (plot > 0.42)
    speck = fbm(x, y, 2.2, 1.4, seed + 3, 1)
    pick = fbm(x, depth * 2, 44, 16, seed + 4, 1) > 0.5
    ridge = (furrow - row > 0.70) & (depth > 6)
    for k, (hi, lo) in enumerate(beds[:2]):
        mine = on & ~ridge & (pick == (k == 0)) & (speck + (plot - 0.42) * 1.6 > 0.36)
        lay(cv, clean((speck + (lit - 1.3) * 0.35 > 0.50).astype(float)), [lo, hi], clean(mine.astype(float)) > 0)


def comb_bluff(cv: Cv) -> None:
    """오른쪽에 솟은 벌집 벼랑. 지도의 벽과 같은 흙과 벌집 층이다"""
    x, y = mesh(BW, BH)
    i = np.arange(BW, dtype=float)
    line = np.interp(i, [372, 384, 396, 404, 424, 432, 452, 460, 480], [100, 84, 74, 58, 52, 40, 36, 27, 24])
    line = np.round(line + (fbm(i[None], i[None] * 0, 6, 9, 3331, 2)[0] - 0.5) * 7)[None, :]
    m = (y >= line) & (x > 374) & (y < 102)
    crag(cv, m, EARTH, 3332, 20, 24, 0.2 - np.clip((y - 64) / 40, 0, 1) * 1.2)
    # 벼랑을 가로지르는 벌집 층
    vein = np.abs(y - line - 21 - (fbm(x, x * 0, 26, 9, 3333, 2) - 0.5) * 20) + (fbm(x, y, 7, 7, 3334, 2) - 0.5) * 9 < 9.5
    ci, cj, gap, dx, dy = hexes(x, y, 6, 5)
    at = np.clip(np.round(y - dy), 0, BH - 1).astype(int), np.clip(np.round(x - dx), 0, BW - 1).astype(int)
    open_ = vein[at] & m & (y > line + 4)
    paint_cells(cv, cell_index(kinds(3335, ci, cj, 0.35, 0.3), gap, dx, dy, 1.0, 6), np.where(y - line < 24, 1, 0), open_)
    rim_ = np.zeros_like(open_)
    rim_[:-1] = open_[1:]
    lay(cv, x * 0, [EARTH[0]], rim_ & ~open_ & m)
    thick = 3 + np.round(fbm(x, x * 0, 3, 9, 3336, 1) * 4)
    lay(cv, 4 - np.clip(np.floor((y - line) / 1.6), 0, 3), GRASS, m & (y < line + thick))
    r = rng(3337)
    for px in range(392, 478, 11):
        col = np.nonzero(open_[:, px])[0]
        if len(col):
            drip(cv, px, int(col[-1]) - 1, int(r.integers(5, 12)), 2 + int(r.integers(2)), [FOX[0], FOX[2], FIRE[3], BRASS[3]])


def old_tree(cv: Cv) -> None:
    """집채만 한 벌집이 매달린 고목"""
    b = [HAIR[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
    foliage(cv, [(18, 26, 40, 19, -0.28), (72, 24, 44, 16, -0.28), (126, 28, 32, 14, -0.28), (4, 48, 22, 14, -0.3)], OLIVE, 3340, cell=(4, 3))
    one = Cv(BW, BH)
    tube(one, [(26, 66, 8), (8, 48, 6), (-6, 40, 5)], b, 3345, 1.2)
    tube(one, [(-14, 112, 5), (2, 104, 7), (16, 92, 11)], b, 3342, 1.2)
    tube(one, [(78, 112, 3), (58, 104, 6), (38, 92, 11)], b, 3343, 1.2)
    tube(one, [(20, 122, 15), (24, 92, 16), (27, 70, 14), (36, 48, 13), (50, 32, 9)], b, 3341, 1.5)
    tube(one, [(44, 118, 5), (36, 104, 7), (32, 90, 9)], b, 3346, 1.2)
    tube(one, [(34, 52, 11), (62, 37, 9), (96, 30, 7), (134, 28, 5), (154, 22, 2)], b, 3344, 1.4)
    one.oval(18, 70, 10, 12, HAIR[0]).oval(20, 72, 7, 9, INK).line([(18, 73), (20, 70), (25, 70)], ROCK[4])
    # 밑동은 풀에 묻힌다
    a = np.array(one.im)
    a[109:] = 0
    cv.paste(Image.fromarray(a, "RGBA"), 0, 0)
    for k, px in enumerate(range(0, 84, 3)):
        tuft(cv, px, 106 + (k * 5) % 3, k, 0, 3 + k % 2)


def hive_palace(cv: Cv) -> None:
    """여왕벌이 사는 큰 벌집. 겹겹의 판과 문, 창마다 새는 불빛"""
    x, y = mesh(BW, BH)
    # 가지에 들러붙은 밀랍 뿌리
    root = Cv(BW, BH)
    root.poly([(78, 24), (134, 24), (128, 40), (84, 40)], ROCK[1]).poly([(80, 26), (112, 26), (108, 38), (86, 38)], ROCK[2])
    part(cv, root, HAIR[0])
    for k, (px, top, rx, ry) in enumerate(((81, 33, 19, 40), (131, 32, 18, 37), (106, 28, 27, 61))):
        one = Cv(BW, BH)
        u, v = (x - px) / rx, (y - top) / ry
        wide = np.interp(v, [0, 0.06, 0.18, 0.40, 0.62, 0.82, 0.95, 1.0], [0.42, 0.66, 0.90, 1.0, 0.92, 0.62, 0.26, 0.0])
        # 가로로 부푼 층이 켜켜이 쌓였다
        n_ply = 5 if k == 2 else 4
        ply = (v * n_ply + (u**2) * 0.35) % 1.0
        wide = wide * (0.90 + 0.13 * np.sin(np.pi * ((v * n_ply) % 1.0)))
        m = (np.abs(u) < wide) & (v >= 0) & (v < 1)
        light = 2.65 - u * 1.3 - v * 1.1 - (ply > 0.70) * 0.8 + (ply < 0.25) * 0.3 - (k < 2) * 0.5
        comb_lump(one, m, np.clip(np.floor(light), 0, 2), 6, 5, 3360 + k, px, top + 3, 0.40, 0.26)
        inner = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
        lay(one, np.clip(np.floor(3.4 - u * 1.2 - v * 1.4), 0, 3), [BRASS[0], BRASS[1], BRASS[2], BRASS[3]], m & ~inner)
        part(cv, one, LACQ[0])
    # 육각 문
    door = Cv(BW, BH)
    e = hexdist(x - 104, y - 62)
    lay(door, np.clip(np.floor((y - 52) / 6), 0, 2), [LACQ[0], FOX[0], FOX[1]], e <= 6)
    bevel(door, 104, 62, 9, 5.6, WAXR, 3370)
    part(cv, door, LACQ[0])
    for dx, y0, ln, w in ((94, 74, 9, 3), (104, 84, 14, 4), (113, 77, 8, 3), (79, 71, 10, 3), (132, 67, 11, 3)):
        drip(cv, dx, y0, ln, w)


def meadow(cv: Cv) -> np.ndarray:
    """볕 든 풀밭과 꽃가루 앉은 흙길"""
    x, y = mesh(BW, BH)
    u, v, _ = ground_uv()
    g = fbm(u, v, 20, 4, 3400, 3)
    seam = 98 + np.round(fbm(x, x * 0, 3, 9, 3401, 1) * 3)
    side = np.clip(np.abs(x - 240) / 240, 0, 1) ** 2
    lev = 2 + (g > 0.68 + side * 0.1).astype(float) - (g < 0.35 + side * 0.08)
    lev = np.where(y < 103 + g * 8, np.minimum(lev, 1), lev)
    lay(cv, clean(lev, 2), [GRASS[1], GRASS[2], GRASS[3], GRASS[4]], y >= seam)
    n = fbm(u, v, 16, 4, 3402, 3) - 0.5
    t = np.clip((y - 98) / 50, 0, 1)
    mid = 262 - 22 * t + np.sin(t * 3.4) * 10 * (1 - t)
    trail = 1 - np.abs(x - mid) / (7 + 150 * t**2.2) + n * 0.8 * np.clip(t * 1.4, 0.25, 1)
    yard = 1 - ((x - 240) / 186) ** 2 - ((y - 174) / 37) ** 2 + n * 1.4
    wear = np.where(y < 148, np.maximum(np.minimum(trail, 1), yard), yard)
    d = fbm(u, v, 22, 3, 3403, 3)
    lay(cv, x * 0, [GRASS[2]], (y >= seam) & (wear > 0.17) & (wear <= 0.30))
    lay(cv, clean((d > 0.36) + (d > 0.76).astype(float), 2), [DIRT[3], PAPER[0], DIRT[4]], clean(((wear > 0.30) & (y >= seam)).astype(float), 3) > 0)
    return wear


def sprinkle(cv: Cv, wear: np.ndarray) -> None:
    """풀포기와 잔꽃. 가까울수록 크고, 싸우는 자리에는 드물다"""
    r = rng(3410)
    yy = 103.0
    while yy < BH + 8:
        s = (yy - 60) / 45
        gap = 6 + s * 6
        xx = r.uniform(-gap, 0)
        while xx < BW:
            px, py = int(xx), int(yy + r.uniform(-1.6, 1.6) * s)
            w = wear[min(max(py, 0), BH - 1), min(max(px, 0), BW - 1)]
            calm = 70 < px < 410 and 112 < py < 236
            roll = r.random()
            if w < 0.2 and roll < 0.55:
                size = max(1, round(s * r.uniform(0.6, 1.2)))
                for k in range(-size, size + 1):
                    ln = max(1, round(size * 1.7 - abs(k) * 0.9 + r.uniform(-0.6, 0.6)))
                    for j in range(ln):
                        cv.px(px + k + round(k * j * 0.16), py - j, GRASS[1] if j < ln * 0.35 else GRASS[4] if k <= 0 else GRASS[3])
            elif w < 0.1 and roll < (0.60 if calm else 0.86):
                hi, lo = ((IVORY[3], IVORY[1]), (ROSE[2], ROSE[1]), (PURPLE[3], PURPLE[2]), (BRASS[3], BRASS[1]))[int(r.integers(4))]
                k = max(1, round(s * 0.8))
                cv.rect(px, py, 1, k + 1, GRASS[1])
                cv.rect(px - k + 1, py - k, k * 2 - 1, max(1, k), hi).rect(px - k + 1, py - 1, k * 2 - 1, 1, lo)
                if k > 1:
                    cv.px(px, py - k, FIRE[3])
            elif w > 0.45 and roll < 0.08:
                cv.px(px, py, BRASS[2]).px(px + 1, py, BRASS[2])
            xx += gap * r.uniform(0.6, 1.4)
        yy += 2.2 + s * 2.8


def corner(cv: Cv) -> None:
    """앞쪽 양 귀퉁이의 꽃 덤불. 화면 끝으로 갈수록 높다"""
    x0 = [(-10, 206, 0), (12, 214, 1), (34, 222, 0), (-14, 226, 1), (448, 212, 1), (464, 204, 0), (426, 222, 0), (468, 226, 1)]
    for px, py, k in sorted(x0, key=lambda q: q[1]):
        paste_in(cv, (bloom0, bloom1)[k](), px, py)


def bg_beehill() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    rose, milk, gold, plum = (ROSE[2], ROSE[1]), (IVORY[3], GRASS[5]), (BRASS[3], BRASS[2]), (PURPLE[3], PURPLE[2])
    dawn, far, mid, near = [GRASS[5], PAPER[0], PAPER[1], PAPER[3]], [GRASS[4], GRASS[5], PAPER[0], PAPER[1]], [GRASS[3], GRASS[4], GRASS[5], PAPER[0]], [GRASS[2], GRASS[3], GRASS[4], GRASS[5]]
    for k, (cx, cy, w, h) in enumerate(((200, 50, 110, 24), (372, 42, 120, 32), (90, 40, 120, 34), (290, 60, 90, 16), (-14, 54, 70, 40))):
        dome(cv, cx, cy, w, h, 3310 + k * 7, dawn, (), 2.6)
    dome(cv, 176, 58, 90, 36, 3410, far, [rose, gold], 2.7, 0.6)
    dome(cv, 346, 56, 86, 38, 3420, far, [rose, gold], 2.7, -0.6)
    dome(cv, 262, 69, 84, 28, 3430, mid, [plum, (PURPLE[4], PURPLE[3])], 2.8, 0.5)
    dome(cv, 120, 70, 100, 34, 3440, mid, [gold, milk], 3.0, -0.5)
    comb_bluff(cv)
    dome(cv, 350, 76, 84, 30, 3450, near, [rose, milk], 3.2, 0.7)
    dome(cv, 190, 80, 90, 26, 3460, near, [rose, plum], 3.3, -0.7)
    dome(cv, 440, 86, 80, 20, 3470, near, [gold, milk], 3.3, 0.6)
    # 벼랑 자락을 가리는 덤불
    foliage(cv, [(404, 95, 9, 6, -0.05), (420, 94, 11, 7, -0.1), (438, 92, 12, 8, 0.0), (456, 92, 12, 9, -0.08), (474, 90, 13, 10, 0.0)], OLIVE, 3480, cell=(3, 2.4))
    wear = meadow(cv)
    old_tree(cv)
    hive_palace(cv)
    foliage(cv, [(14, 14, 30, 11, -0.06), (150, 24, 20, 10, -0.1), (120, 17, 26, 11, -0.04), (84, 20, 24, 10, 0.0), (52, 14, 30, 11, 0.06), (92, 12, 24, 9, 0.08), (24, 26, 24, 10, 0.02), (4, 40, 16, 10, -0.08)],
            OLIVE, 3345, cell=(4, 3))
    sprinkle(cv, wear)
    for px, py in ((388, 70), (424, 78)):
        paste_in(cv, hive(), px, py)
    for px, py, left, far in ((164, 62, True, False), (178, 48, False, False), (152, 84, True, False), (206, 58, True, True), (222, 70, False, True), (318, 52, True, True), (372, 78, False, False), (60, 70, False, False)):
        bee(cv, px, py, left, far)
    corner(cv)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

def cell(name: str, i: int, j: int, f: int) -> Image.Image:
    return Image.open(OUT / name).convert("RGBA").crop((i * f, j * f, (i + 1) * f, (j + 1) * f))


def shadow(cv: Cv, x: int, y: int, w: int, h: int) -> None:
    """게임이 까는 반투명 그림자(미리보기 전용)"""
    tmp = Cv(cv.w, cv.h).oval(x - w // 2, y - h // 2, w, h, (24, 16, 16, 100))
    cv.im.alpha_composite(tmp.im)


PLAN = ["####################", "####################", "######........######", "####............####", "###..............###", "#................###",
        "#.......###.......##", "#......####........#", "#..................#", "##................##", "##.......##......###", "####....####....####", "####################"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    """게임과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    way = {(9 + k, j) for k in (0, 1) for j in (2, 3, 4)} | {(i, 4 + k) for i in range(5, 11) for k in (0, 1)} | {(5 + k, j) for k in (0, 1) for j in range(4, 11)} | {(i, 9) for i in range(5, 15)} | {(13, 10), (14, 10)}
    way = {p for p in way if not solid(*p)}
    r = rng(3900)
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
            cv.paste(ts[f"beehill_{name}"], i * T, j * T)
            if not solid(i, j):
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
    cv.im.alpha_composite(dark)
    p = lambda n: ps[f"beehill_{n}"].im
    put = [(p("seat"), 12, 3), (p("combtree"), 4, 4), (p("hive"), 7, 3), (p("hive"), 15, 5), (p("bloom0"), 15, 3), (p("bloom1"), 3, 5), (p("honeypot"), 14, 4),
           (p("waxrock"), 2, 7), (p("combtree"), 16, 8), (p("bloom1"), 13, 7), (p("bloom0"), 4, 10), (p("honeypot"), 11, 10), (p("hive"), 8, 9), (p("waxrock"), 16, 10), (p("bloom0"), 2, 9)]
    feet = [(cell("boss_beequeen.png", 0, 0, 112), 12, 4)]
    feet += [(cell("heroes_field.png", 0, k * 3, 48), i, j) for k, (i, j) in enumerate(((7, 5), (6, 7), (9, 8), (10, 6)))]
    feet += [(cell("mobs_beehill.png", 0, k, 48), i, j) for k, (i, j) in enumerate(((12, 6), (14, 8), (12, 8), (4, 8)))]
    for im, i, j, who in sorted([(*q, False) for q in put] + [(*q, True) for q in feet], key=lambda q: (q[2], q[3])):
        px, py = i * T + 12, j * T + 21
        if who:
            shadow(cv, px, py, 18 if im.width == 48 else 44, 6)
            py += 2
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + (3 if who and im.width == 48 else 1))
    return cv


def battle(back: Cv, boss: bool) -> Cv:
    cv = back.copy()
    who = [("heroes_battle.png", k, 64, hx, hy) for k, (hx, hy) in enumerate(((198, 150), (206, 212), (140, 138), (148, 196)))]
    foes = ((284, 150), (276, 212), (346, 140), (340, 196), (392, 172))
    who += [("mobs_beehill.png", k % 4, 48, hx, hy) for k, (hx, hy) in enumerate(foes)] if not boss else [("boss_beequeen.png", 0, 112, 316, 176), ("mobs_beehill.png", 0, 48, 268, 206), ("mobs_beehill.png", 3, 48, 376, 200)]
    for name, j, f, px, py in sorted(who, key=lambda q: q[4]):
        shadow(cv, px, py, 26 if f < 112 else 60, 8)
        cv.paste(cell(name, 0, j, f), px - f // 2, py - {64: 61, 48: 45, 112: 109}[f])
    return cv


SIZES = {"hive": (28, 40), "combtree": (56, 76), "bloom0": (28, 32), "bloom1": (28, 32), "honeypot": (28, 28), "waxrock": (36, 28), "seat": SEAT}


def inspect(ts: dict[str, Cv], ps: dict[str, Cv], back: Cv) -> None:
    parts = (("top", range(2)), ("face", range(3)), ("base", range(3)), ("floor", range(6)), ("extra", range(2)), ("edge", range(1, 16)), ("path", range(4)))
    if set(ts) != {f"beehill_{k}{i}" for k, n in parts for i in n}:
        raise ValueError("타일 이름이 규격과 다름")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"beehill_{n}": s for n, s in SIZES.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError("bg_beehill: 빈 픽셀 또는 크기 오류")
    flat_top(back, "bg_beehill")


def main() -> None:
    ts, ps, back = tiles(), props(), bg_beehill()
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 4, bg="#ffffff")
        preview(pim, out / "props.png", 6)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_boss.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
    inspect(ts, ps, back)
    for im, n in ((tim, "tiles_beehill"), (pim, "props_beehill"), (back.im, "bg_beehill")):
        check(im, n)
    save(tim, "tiles_beehill.png", tpos)
    save(pim, "props_beehill.png", ppos)
    save(back.im, "bg_beehill.png")


if __name__ == "__main__":
    main()
