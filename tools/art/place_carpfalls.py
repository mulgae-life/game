"""잉어 폭포(carpfalls)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_carpfalls.py [미리보기 폴더]
- 출력: public/assets/의 tiles_carpfalls·props_carpfalls(png)와 bg_carpfalls.png, sheets/의 표 두 개
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, rgba, save
from place_frogpond import cell, dome, frond, over, shade_oval
from region_lake import smooth
from world import (BH, BW, T, alpha, check, clean, clipped, fbm, flat_top, foliage, ground_uv, ink, lay, mesh, paste_in, pebble, rim, rng,
                   spots, tile_noise, tube, worley)

P = "carpfalls_"
NIGHT, STEEL, BLUE, WATER, FOXF = PAL["night"], PAL["steel"], PAL["blue"], PAL["water"], PAL["foxfire"]
LEAF, TEAL, HEAL, PURPLE = PAL["leaf"], PAL["teal"], PAL["heal"], PAL["purple"]
DIRT, ROCK, HAIR, IVORY, PAPER = PAL["dirt"], PAL["rock"], PAL["hair"], PAL["ivory"], PAL["paper"]
BRASS, FIRE, RED, ROSE, LACQ, FOX = PAL["brass"], PAL["fire"], PAL["red"], PAL["rose"], PAL["lacquer"], PAL["fox"]
GLOW, WHITE = PAL["glow"][0], PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
JADE = [TEAL[0], TEAL[1], TEAL[2], TEAL[3], WATER[4], WHITE]
CLIFF = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4], STEEL[3]]
SLATE = [NIGHT[1], NIGHT[2], STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
HEWN = [NIGHT[1], STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
MOSS = [LEAF[0], TEAL[0], LEAF[2], LEAF[3], LEAF[4]]
# 달무지개. 바위 위의 옅은 빛과 물보라 위의 밝은 빛
BOW_DIM = [ROSE[1], FOX[2], BRASS[2], HEAL[1], FOXF[1], BLUE[2], PURPLE[2]]
BOW = [ROSE[2], FOX[3], BRASS[3], HEAL[2], FOXF[2], BLUE[4], PURPLE[3]]
BOW_PALE = [ROSE[2], GLOW, FIRE[4], HEAL[3], FOXF[3], BLUE[4], PURPLE[4]]


# ---------------------------------------------------------------- 함께 쓰는 붓

def like(cv: Cv) -> Cv:
    return Cv(cv.w, cv.h)


def paint(cv: Cv, lev: np.ndarray, ramp: Sequence[str], m: np.ndarray, passes: int = 1) -> None:
    """단계 값을 다듬어 얹는다"""
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1), passes), list(ramp), m)


def foam(cv: Cv, puffs: Sequence[tuple[float, float, float]], dark: str = TEAL[2]) -> None:
    """몽글몽글한 물거품. 아래쪽에만 옥빛 그늘이 진다"""
    x, y = mesh(cv.w, cv.h)
    for cx, cy, r in puffs:
        d = np.hypot(x - cx, y - cy)
        lay(cv, x * 0, [dark], (np.hypot(x - cx - 0.4, y - cy - 0.9) <= r) & (d > r))
        lay(cv, ((x - cx) * 0.4 + (y - cy) > r * 0.45) + 0.0, [WHITE, WATER[4]], d <= r)


def pour(cv: Cv, m: np.ndarray, s: np.ndarray, y: np.ndarray, seed: int, bright: np.ndarray | float = 0.0, wide: float = 2.4, ln: float = 26) -> None:
    """떨어지는 물. s는 물줄기를 가로지르는 좌표, 결은 아래로 길게 늘어진다"""
    n = fbm(s, y, wide, ln, seed, 3)
    n2 = fbm(s + 40, y, wide * 0.6, ln * 0.35, seed + 1, 2)
    paint(cv, 2.9 + (n - 0.5) * 5.2 + (n2 - 0.5) * 2.2 + bright, JADE, m)


def beds(x: np.ndarray, y: np.ndarray, seed: int, tall: float, wide: float, wob: float = 0.5) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """층층이 갈라진 바위의 밝기, 층 번호, 층 안의 높이(위 0, 아래 1)"""
    r = rng(seed)
    v = y / tall + (fbm(x, x * 0, wide * 1.6, 9, seed + 1, 3) - 0.5) * wob * 2
    row = np.floor(v)
    fr = v - row
    ri = row.astype(int) % 60
    # 층마다 돌의 폭과 시작이 다르다
    k = x / (wide * (0.7 + r.random(60)[ri] * 0.9)) + r.random(60)[ri] * 9 + (fbm(x, y, 9, 6, seed + 2, 2) - 0.5) * 0.35
    col = np.floor(k)
    fk = k - col
    tone = r.random((60, 80))[ri, col.astype(int) % 80] - 0.5
    lev = 2.6 + tone * 1.7 + (fr < 1.3 / tall) * 1.5 - (fr > 1 - 1.7 / tall) * 1.7 - (fr > 0.6) * 0.35 - (fk < 1.1 / wide) * 1.4 + (fk < 2.4 / wide) * (fk >= 1.1 / wide) * 0.4
    return lev + (fbm(x, y, 4, 2.4, seed + 3, 2) - 0.5) * 1.5, row, fr


# ---------------------------------------------------------------- 타일

SOIL, DAMP = STEEL[1], NIGHT[3]
# 얇게 벗겨진 너럭바위 한 겹. m 젖은 윗면, k 아래 끝의 그늘, l 위 끝에 미끄러진 빛
FLAKES = [
    ["...llll.....", ".mmmmmmmm...", "mmmmmmmmmmm.", "mmmmmmmmmmmm", ".mmmmmmmmmkk", "..kkmmmmkk..", "....kkkk...."],
    ["..lll....", ".mmmmmm..", "mmmmmmmmm", "mmmmmmmkk", "kkmmmkk..", "..kkk...."],
    [".....lll..", "..mmmmmmm.", "mmmmmmmmmm", "kmmmmmmmkk", ".kkkkmmk..", ".....kk..."],
    ["mmmmm..", ".mmmmmm", "...mmm."],
    ["..mmmmmm", "mmmmmm..", ".mmm...."],
]
# 번호마다 물이 밴 얼룩의 가운데와 반지름. 결을 따라 납작해야 물방울무늬로 보이지 않는다
STAINS = (((8, 9, 7.5, 2.8), (15, 13, 8.5, 3.2)), ((7, 18, 6.5, 2.2),), ((13, 6, 9, 1.9),), ((15, 4, 7.5, 2.2), (8, 20, 6.5, 1.9)), ((8, 5, 7, 2.3), (14, 19, 8, 2.6)), ((12, 17, 8, 1.7),))


def floor(var: int) -> Cv:
    """물기 어린 너럭바위. 밝기가 같은 잿빛과 남빛을 섞고, 벗겨진 겹은 칸 안에서 끝낸다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, SOIL)
    # 물이 밴 얼룩은 칸 안에서 끝내고 번호마다 크기를 달리한다. 칸을 넘기면 24px마다 줄이 선다
    x, y = mesh(T, T)
    for cx, cy, rx, ry in STAINS[var % 6]:
        d = np.hypot((x - cx) / rx, (y - cy) / ry) + (fbm(x, y, 5, 2.6, 8004 + var, 2) - 0.5) * 0.9
        lay(cv, x * 0, [DAMP], (clean((d < 0.95) + 0.0, 2) > 0) & (rim(reach=2) >= 0.5))
    # 갈라진 금은 둘에만 둔다. 갈래를 치면 나뭇가지로 보인다
    for pts in {1: [[(5, 8), (9, 9), (12, 12), (18, 13)]], 4: [[(17, 6), (13, 8), (11, 12)]]}.get(var, []):
        cv.line(pts, STEEL[0])
    # 번호마다 겹의 모양과 자리가 다르다. 또렷한 겹은 셋에만 둔다
    plan = (((0, 7, 3), (4, 2, 16)), ((3, 3, 4), (4, 13, 14)), ((1, 2, 13), (3, 14, 4)), ((4, 9, 9), (3, 1, 18)), ((2, 3, 6), (3, 14, 18)), ((3, 12, 11), (4, 3, 2)))[var % 6]
    for k, px, py in plan:
        rows = FLAKES[k]
        cv.grid(px, py, rows, {"m": DAMP, "k": STEEL[0], "l": STEEL[1] if var % 2 else STEEL[2]})
    r = rng(8010, var)
    for i, (px, py) in enumerate(spots(8020 + var, 3, 1, T - 4, 8)):
        if i == 0 and var in (0, 3):
            # 고인 물방울
            cv.rect(px, py, 2, 1, STEEL[3]).rect(px, py + 1, 3, 1, NIGHT[2])
        elif i == 1:
            cv.rect(px, py, 2 + int(r.integers(2)), 1, DAMP)
        else:
            cv.rect(px, py, 2, 1, STEEL[0] if var in (1, 4) else DAMP)
    return cv


def wad(cv: Cv, x: int, y: int, k: int = 0) -> None:
    """구겨 던진 시험지"""
    rows = (["..wwi..", ".wwiwwi", "wwiwwgi", "wiwwgwi", "iwggwig", ".iiigg."], [".wwi.", "wiwgi", "wwgwi", ".igg."])[k]
    cv.grid(x, y, rows, {"w": WHITE, "i": IVORY[2], "g": IVORY[1]})


def extra(var: int) -> Cv:
    cv = floor((3, 5)[var])
    x, y = mesh(T, T)
    if var == 0:
        # 물웅덩이에 달무지개 한 조각이 비친다
        d = np.hypot((x - 11.5) / 10.2, (y - 12) / 7.4) + (fbm(x, y, 6, 4, 8050, 2) - 0.5) * 0.6
        lay(cv, x * 0, [STEEL[0]], clean((d < 1.02) + 0.0) > 0)
        lay(cv, x * 0, [STEEL[2]], (d >= 1.02) & (d < 1.18) & (y > 13))
        lay(cv, clean((d < 0.62) + 0.0), [TEAL[1], TEAL[2]], clean((d < 0.88) + 0.0) > 0)
        a = np.hypot(x - 11.5, y - 16)
        for k, c in enumerate((BOW[0], BOW[2], BOW[4], BOW[6])):
            lay(cv, x * 0, [c], (a < 7.5 - k) & (a >= 6.5 - k) & (d < 0.78) & (y < 15))
        return cv.rect(6, 7, 3, 1, WHITE)
    # 버려진 시험지. 붓으로 그은 줄과 붉은 빗금만 있고 글자는 없다
    cv.poly([(4, 6), (13, 3), (17, 12), (8, 16)], STEEL[0]).poly([(4, 5), (13, 2), (17, 11), (8, 15)], IVORY[3]).line([(8, 15), (17, 11)], IVORY[1])
    for px, py in ((6, 6), (8, 5), (10, 4)):
        cv.line([(px, py), (px + 2, py + 5)], STEEL[2])
    cv.line([(8, 12), (14, 6)], RED[2], 1).line([(9, 12), (14, 7)], RED[2], 1)
    cv.rect(15, 20, 6, 1, STEEL[0])
    wad(cv, 14, 14, 0)
    return cv


# 물결 한 줄. h 등, k 그늘
WAVES = [["..hhhh..", "hhh..hhh"], ["hhh....", "..hhhh."], ["....hhhh", ".hhhh..."], ["hh"], ["..kkkk", "kkkk.."], [".kkk", "kk.."], ["kk"], ["hhhhh"]]
# 장마다 (y, x, 물결). 칸을 넘는 물결을 두면 셋이 같은 자리에서 만나 24px마다 줄을 선다
FLOWS = (
    ((2, 3, 2), (6, 14, 5), (10, 9, 0), (15, 1, 4), (19, 15, 1), (21, 6, 6)),
    ((0, 13, 1), (4, 2, 4), (8, 16, 7), (13, 4, 0), (17, 14, 5), (21, 1, 3)),
    ((3, 16, 6), (5, 7, 1), (11, 1, 5), (12, 15, 2), (17, 6, 7), (21, 14, 4)),
)


def water(frame: int) -> Cv:
    """맑은 옥빛 못. 흰 물비늘은 두 장에만 하나씩 둔다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, TEAL[2])
    for y, x, k in FLOWS[frame]:
        cv.grid(x, y, WAVES[k], {"h": TEAL[3], "k": TEAL[1]})
    if frame < 2:
        gx, gy = ((4, 12), (10, 19))[frame]
        cv.rect(gx, gy, 3, 1, WATER[4]).px(gx + 1, gy, WHITE)
    return cv


def shore(sides: int, nooks: int) -> Cv:
    """물 칸 가운데 땅과 맞닿은 칸. 모나게 깨진 바위 턱이 물 위로 내밀었다.

    sides: 땅이 있는 변의 합(위 1, 오른쪽 2, 아래 4, 왼쪽 8)
    nooks: 양옆 변은 물인데 대각선만 땅인 모서리의 합(왼쪽 위 1, 오른쪽 위 2, 오른쪽 아래 4, 왼쪽 아래 8)
    """
    x, y = mesh(T, T)
    e = T - 1
    dist = [y, e - x, e - y, x]
    depth, along = np.full((T, T), 99.0), x.copy()
    for k in range(4):
        if sides >> k & 1:
            both = 11 - np.hypot(np.maximum(11 - depth, 0), np.maximum(11 - dist[k], 0))
            near = dist[k] < depth
            depth = np.where((depth < 11) & (dist[k] < 11), both, np.minimum(depth, dist[k]))
            along = np.where(near, x if k % 2 == 0 else y, along)
    for k, (cx, cy) in enumerate(((0, 0), (e, 0), (e, e), (0, e))):
        if nooks >> k & 1:
            depth = np.minimum(depth, np.hypot(x - cx, y - cy))
    # 톱니처럼 깨진 턱. 칸 양 끝은 0이라 이웃과 이어진다
    r = rng(8200, sides, nooks)
    # 작은 조각 하나와 긴 덩이 둘. 폭이 고르면 성가퀴로 보인다
    knots = np.array([0, r.uniform(0.6, 1.7), r.uniform(-1.4, -0.4), 0])
    cut = np.searchsorted([(8, 13, 20), (5, 10, 17), (10, 17, 21)][(sides + nooks) % 3], along, side="right")
    depth = depth + knots[cut] * (rim(reach=3) > 0.6)
    land = depth < 5
    cv = water((sides + nooks) % 3)
    base = np.array(cv.im)
    calm = (base == np.array(rgba(TEAL[2]))).all(2) | (base == np.array(rgba(TEAL[1]))).all(2)
    # 물속으로 이어지는 바위가 비친다
    lay(cv, x * 0, [TEAL[1]], (depth < 10.5) & calm & ((x + y * 3) % 7 < 5))
    lay(cv, x * 0, [TEAL[1]], (depth < 8.6) & calm)
    face = np.zeros((T, T), bool)
    for k in range(1, 5):
        face[k:] |= land[:-k]
    face &= ~land & (depth < 10.5)
    foot = np.zeros((T, T), bool)
    foot[1:] = face[:-1]
    line = ~land & ~face & ((depth < 6.2) | (foot & (depth < 11)))
    lay(cv, ((along + 5) % 12 < 4) + 0.0, [WATER[4], WHITE], line)
    soil = np.array(floor(3).im)
    cv.paste(Image.fromarray(np.where(land[:, :, None], soil, 0).astype(np.uint8), "RGBA"), 0, 0)
    top_of = np.maximum.accumulate(np.where(land, y, -9), 0)
    fy = y - top_of
    crack = (cut != np.roll(cut, 1, 1)) & (along == x) & (rim(reach=2) > 0.5)
    lay(cv, np.where(crack, 0, np.where(fy < 2, 2, 1)), [NIGHT[0], NIGHT[1], NIGHT[2]], face)
    # 턱의 윗면: 물 쪽 모서리는 젖어 밝다
    lay(cv, x * 0, [STEEL[2]], land & (depth >= 1.6))
    lay(cv, x * 0, [STEEL[3]], land & (depth >= 3.6))
    lay(cv, x * 0, [STEEL[4]], land & (depth >= 3.9) & ((along + 9) % 12 < 5) & (rim(reach=2) > 0.5))
    lay(cv, x * 0, [STEEL[0]], land & (depth >= 1.0) & (depth < 1.6) & (cut % 2 == 1))
    lay(cv, x * 0, [STEEL[1]], land & (depth >= 1.6) & crack)
    n = tile_noise(5, 8210, 0)
    lay(cv, (n > 0.62) + 0.0, [LEAF[2], LEAF[3]], land & (depth >= 1.4) & (depth < 3.6) & (n > 0.56) & (rim(reach=3) > 0.6))
    return cv


def water_name(wet: Callable[[int, int], bool], pick: int) -> str:
    """물 칸에 깔 타일 이름. wet(dx, dy)는 그 방향 이웃이 물인지, pick은 water 번호"""
    n, e, s, w = wet(0, -1), wet(1, 0), wet(0, 1), wet(-1, 0)
    sides = sum(1 << k for k, v in enumerate((n, e, s, w)) if not v)
    pairs = ((n and w, -1, -1), (n and e, 1, -1), (s and e, 1, 1), (s and w, -1, 1))
    nooks = sum(1 << k for k, (open_, dx, dy) in enumerate(pairs) if open_ and not wet(dx, dy))
    return f"{P}shore{sides}_{nooks}" if sides or nooks else f"{P}water{pick}"


def shores() -> dict[str, Cv]:
    out = {}
    for m in range(16):
        free = [k for k in range(4) if not (m >> k & 1) and not (m >> ((k + 3) % 4) & 1)]
        for c in range(16):
            if (m or c) and all(k in free for k in range(4) if c >> k & 1):
                out[f"{P}shore{m}_{c}"] = shore(m, c)
    return out


def ford(var: int) -> Cv:
    """징검돌: 넓은 돌 하나, 크고 작은 돌 둘, 비늘무늬를 새긴 돌"""
    cv = water(var)
    x, y = mesh(T, T)
    stones = (
        [[(3, 3), (9, 1), (18, 1), (22, 5), (22, 13), (18, 18), (7, 18), (1, 13), (1, 7)]],
        [[(2, 2), (9, 0), (14, 2), (15, 11), (12, 18), (4, 18), (0, 12), (0, 6)], [(17, 5), (21, 4), (23, 8), (23, 15), (20, 18), (16, 17), (15, 12)]],
        [[(5, 1), (17, 0), (22, 4), (23, 11), (20, 17), (11, 19), (3, 17), (0, 11), (1, 5)]],
    )[var]
    for k, pts in enumerate(stones):
        side, top = like(cv), like(cv)
        for d in range(4):
            side.poly([(a, b + d) for a, b in pts], WHITE)
        top.poly(pts, WHITE)
        m, t = alpha(side), alpha(top)
        # 물에 잠긴 발치의 흰 테
        ring = alpha(side.copy().outline(diagonal=True)) & ~m
        lay(cv, (y > 12) + 0.0, [TEAL[1], WHITE], ring)
        lay(cv, np.where(y - np.maximum.accumulate(np.where(t, y, -9), 0) < 3, 1, 0), [NIGHT[1], NIGHT[2]], m)
        g = fbm(x, y, 6, 3, 8300 + var * 3 + k, 2) - 0.5
        paint(cv, 3.4 - (x + y * 1.4 - 24) / 40 + g * 1.6, SLATE[:5], t)
        lit = t & ~np.roll(np.roll(t, 1, 0), 1, 1)
        lay(cv, x * 0, [STEEL[3]], lit)
        low = t & ~np.roll(t, -1, 0)
        lay(cv, x * 0, [STEEL[0]], low)
    if var == 0:
        cv.line([(12, 3), (13, 7), (11, 10)], STEEL[0]).line([(13, 7), (17, 9)], STEEL[0]).rect(6, 5, 4, 1, STEEL[4])
        cv.grid(3, 12, [".ll.", "lmml", ".mm."], {"l": LEAF[3], "m": LEAF[2]})
    elif var == 1:
        cv.rect(4, 5, 4, 1, STEEL[4]).line([(4, 12), (8, 13)], STEEL[0]).grid(18, 7, [".l", "lm"], {"l": LEAF[3], "m": LEAF[2]})
    else:
        cv.rect(6, 3, 5, 1, STEEL[4]).line([(3, 9), (8, 11), (10, 15)], STEEL[0]).line([(8, 11), (13, 10)], STEEL[0])
        cv.grid(14, 3, [".lll..", "lmmmll", ".mmdmm", "..dd.."], {"l": LEAF[3], "m": LEAF[2], "d": LEAF[1]})
    return cv


def wall_top(var: int) -> Cv:
    """벼랑 위의 젖은 이끼와 고사리. 넓게 깔리므로 어둡고 조용하다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, WATER[0])
    for x, y in spots(8405 + var, 7, 0, T - 4, 6):
        cv.grid(x, y, ["lll.", ".lll"], {"l": NIGHT[1]})
    for i, (x, y) in enumerate(spots(8410 + var, 9, 0, T - 5, 5)):
        rows = [["..l..", "l.l.l", ".lll."], ["l....", ".l.l.", "l.ll.", ".l..l"], [".l.", "l.l"], ["...l", ".ll.", "l..."], ["l..", ".ll"]][(i + var * 2) % 5]
        cv.grid(x, y, rows, {"l": TEAL[0] if i % 3 else LEAF[0]})
    return cv


# 벽 두 칸에 걸친 바위 층의 경계
STRATA = (0, 5, 12, 19, 24, 32, 39, 48)


def spill(cv: Cv, x0: int, x1: int, y0: int, y1: int, seed: int, grow: int = 1, lean: int = 0) -> None:
    """층에서 층으로 떨어지는 물줄기. 아래로 갈수록 갈라지며 grow만큼 벌어지고 발치에 물거품이 인다"""
    r = rng(seed)
    x, y = mesh(cv.w, cv.h)
    t = np.clip((y - y0) / (y1 - y0), 0, 1)
    c0, half = (x0 + x1 - 1) / 2 + lean * t, (x1 - x0) / 2 + grow * t**1.5
    s = (x - c0) / half
    m = (np.abs(s) <= 1) & (y >= y0 - 1) & (y < y1)
    n, gap = fbm(x, y, 1.5, 9, seed, 2), fbm(x + 30, y, 2.2, 13, seed + 1, 1)
    m &= ~((t > 0.3) & (gap < 0.24) & (np.abs(s) < 0.85))
    lay(cv, x * 0, [NIGHT[0]], (np.abs(x - c0) <= half + 1) & (y >= y0) & (y < y1) & ~m)
    paint(cv, 2.6 + (n - 0.5) * 4.2 - np.abs(s) ** 3 * 1.3 + (y <= y0) * 1.6, JADE, m)
    end = c0[y1 - 1, 0], half[y1 - 1, 0]
    foam(cv, [(end[0] + q + r.uniform(-0.5, 0.5), y1 - 0.4 + r.uniform(-0.3, 0.7), r.uniform(1.1, 1.8)) for q in np.arange(-end[1] - 0.5, end[1] + 1, 2.7)], TEAL[1])


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸을 한 번에 그려 나눈다. 가운데 층의 젖은 턱은 모든 번호가 같아 위아래를 섞어도 이어진다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    r = rng(8500, var)
    bump = np.round(np.sin(x / (T - 1) * np.pi) * r.uniform(0.4, 1.6) * np.sign(r.uniform(-1, 1)))
    lev = np.zeros((h, T))
    for k, (y0, y1) in enumerate(zip(STRATA, STRATA[1:])):
        fix = k in (0, 3, 4)
        a, b = y0 + (0 if fix else bump), y1 + (0 if k in (2, 3, 6) else bump)
        m = (y >= a) & (y < b)
        cuts = sorted(int(v) for v in r.choice(np.arange(5, 20), 2, replace=False))
        seg = (x > cuts[0]).astype(int) + (x > cuts[1])
        # 칸 끝을 넘는 돌은 밝기가 같다
        tone = np.array([0.0, r.uniform(-0.7, 0.9), 0.0])[seg]
        v = 2.7 + tone + (y < a + 1) * 1.5 - (y >= b - 2) * 1.6 - ((x == cuts[0]) | (x == cuts[1])) * 1.4 - (y > 30) * 0.3
        lev = np.where(m, v, lev)
    w = np.clip(np.minimum(x, T - 1 - x) / 4, 0, 1)
    lev = lev + (fbm(x, y, 5, 1.8, 8510 + var, 2) - 0.5) * 1.8 * w
    paint(cv, lev, CLIFF, x >= 0)
    # 젖은 턱: 얇은 물이 옆으로 흐르고 아래는 깊게 패였다
    cv.rect(0, 19, T, 1, TEAL[1]).rect(0, 20, T, 1, NIGHT[4]).rect(0, 21, T, 2, NIGHT[3]).rect(0, 23, T, 1, NIGHT[2]).rect(0, 24, T, 2, NIGHT[0]).rect(0, 26, T, 1, NIGHT[1])
    # 턱은 군데군데 떨어져 나가 곧은 선반으로 보이지 않는다
    for i in range(2, T - 2):
        k = fbm(np.array([[i + var * 40.0]]), np.zeros((1, 1)), 3.5, 9, 8530, 2)[0, 0]
        if k > 0.62:
            cv.rect(i, 19, 1, 2, NIGHT[1]).rect(i, 21, 1, 1, NIGHT[4]).rect(i, 22, 1, 2, NIGHT[2])
        elif k < 0.40:
            cv.px(i, 19, TEAL[2]).px(i, 23, NIGHT[3]).px(i, 24, NIGHT[2])
        if (i * 3 + var) % 9 == 0:
            cv.rect(i, 21, 1, 3, NIGHT[1])
    if var == 0:
        spill(cv, 4, 8, 5, 19, 8520, 1, 1)
        spill(cv, 9, 18, 26, 44, 8521, 2)
        fern = [(18, 17, -5, 4), (18, 17, 5, 5)]
    elif var == 1:
        # 물줄기 뒤의 작은 등불. 물이 불빛을 나눠 비친다
        a = np.hypot((x - 11.5) / 7.2, (y - 13) / 7.4)
        lay(cv, x * 0, [NIGHT[0]], (a < 1) & (y < 18))
        lay(cv, np.clip(np.floor(3.4 - a * 4.2), 0, 2), [LACQ[1], LACQ[2], LACQ[4]], (a < 0.8) & (y < 18))
        # 이 번호가 이어 나와도 창문 줄로 보이지 않게 불빛은 가라앉히고 물은 여러 가닥으로 가린다
        cv.rect(9, 9, 6, 7, FIRE[2]).rect(10, 10, 4, 5, FIRE[3]).rect(11, 11, 2, 3, FIRE[4]).rect(9, 8, 6, 1, LACQ[1]).rect(9, 16, 6, 1, LACQ[1]).rect(11, 6, 2, 2, HAIR[0])
        for i, c in ((5, TEAL[1]), (6, TEAL[2]), (7, WATER[4]), (12, TEAL[3]), (16, WATER[4]), (17, TEAL[2]), (18, TEAL[1])):
            cv.rect(i, 5, 1, 13, c)
            for j in range(5, 18, 5) if c in (TEAL[3], WATER[4]) else ():
                cv.px(i, j + i % 3, WHITE)
        foam(cv, [(6.5, 18, 1.5), (12, 18.3, 1.2), (16.5, 18, 1.5)], TEAL[1])
        spill(cv, 4, 6, 26, 44, 8522, 1)
        fern = [(17, 38, -6, 5), (17, 38, 4, 4)]
    else:
        spill(cv, 7, 18, 5, 19, 8523, 1)
        fern = [(3, 17, 4, 5), (8, 43, -5, 5), (8, 43, 5, 6)]
        cv.rect(18, 27, 1, 14, TEAL[2]).dots([(18, 29), (18, 34), (18, 39)], WATER[4])
    green = like(cv)
    for fx, fy, reach, rise in fern:
        frond(green, fx, fy, reach, rise, (LEAF[1], LEAF[2], LEAF[3]), 2.2)
    over(cv, green, NIGHT[0])
    # 윗입술의 젖은 이끼
    lip = [4] + [int(v) for v in r.integers(3, 6, 7)] + [4]
    top = np.round(np.interp(np.arange(T), np.linspace(0, T, 9), lip)).astype(int)
    for i in range(T):
        jag = int(top[i]) + (2 if (i * 7 + var * 3) % 6 == 0 else (i * 3 + var) % 2)
        cv.rect(i, 0, 1, jag, LEAF[1]).px(i, 0, TEAL[0]).px(i, 1, LEAF[3] if (i * 5 + var * 7) % 12 < 5 else LEAF[2]).px(i, 2, LEAF[2])
        cv.px(i, jag, NIGHT[0])
        if (i * 5 + var * 7) % 12 in (1, 3):
            cv.px(i, 0, LEAF[2]).px(i, 2, LEAF[3])
    # 발치: 물이 고여 너럭바위로 번진다
    for i in range(T):
        cv.rect(i, 45, 1, 3, SOIL).px(i, 44, NIGHT[0] if i % 5 else NIGHT[1]).px(i, 45, STEEL[0] if i % 3 else SOIL)
    lo, hi = ((6, 21), (1, 10), (15, 21))[var]
    cv.rect(lo, 45, hi - lo, 1, TEAL[2]).rect(lo + 1, 46, hi - lo - 2, 1, TEAL[1])
    if var != 2:
        r2 = rng(8540 + var)
        foam(cv, [(q + r2.uniform(-0.4, 0.4), 44 + r2.uniform(-0.5, 0.6), r2.uniform(1.2, 1.9)) for q in np.arange(lo + 2, hi - 1, 2.6)], TEAL[1])
    for px in ((2,), (15,), (9, 12))[var]:
        pebble(cv, px, 43, [NIGHT[0], NIGHT[2], STEEL[1], STEEL[2]], big=px != 12)
    parts = []
    for y0 in (0, T):
        one = Cv(T, T)
        one.paste(cv.im.crop((0, y0, T, y0 + T)), 0, 0)
        parts.append(one)
    return parts[0], parts[1]


def tiles() -> dict[str, Cv]:
    out = {f"{P}top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{P}face{i}"], out[f"{P}base{i}"] = wall_column(i)
    out |= {f"{P}floor{i}": floor(i) for i in range(6)} | {f"{P}extra{i}": extra(i) for i in range(2)}
    out |= {f"{P}water{i}": water(i) for i in range(3)} | {f"{P}ford{i}": ford(i) for i in range(3)}
    return out | shores()


# ---------------------------------------------------------------- 소품

def spray(k: int) -> Cv:
    """바위에 부딪혀 솟는 물보라. 장마다 물기둥의 키와 흩어지는 방울이 다르다"""
    cv = Cv(44, 40)
    x, y = mesh(44, 40)
    tall = (15, 18, 11)[k]
    r = rng(8610 + k)
    # 물보라에 걸린 작은 달무지개. 물줄기가 오르내려도 제자리에 머문다
    a = np.hypot((x - 21.5) / 1.02, y - 30)
    for i, c in enumerate((BOW_PALE[0], BOW_PALE[2], BOW[4])):
        lay(cv, x * 0, [c], (a < 19 - i) & (a >= 18 - i) & (y < 19 + (x > 21)) & (((x * 3 + y) % 7 < 5) | (y < 15)))
    # 한 자리에서 솟아 사방으로 휘어 떨어지는 물줄기. 끝은 방울로 끊긴다
    jets = like(cv)
    for i, (vx, h) in enumerate(((-8.4, 0.62), (8.6, 0.60), (-5.4, 0.86), (5.8, 0.82), (-2.6, 1.0), (3, 0.97), (0.3, 1.08))):
        top = tall * h
        span = 1.62 if abs(vx) > 4 else 1.05
        for t in np.arange(0, span, 0.02):
            px, py = 21.5 + vx * t, 33 - top * (2 * t - t * t)
            if t > 1.25 and int(t * 16) % 3 == 0:
                continue
            w = 2 if t < 0.75 else 1
            jets.rect(round(px - w / 2), round(py), w, 1, WHITE if (i + int(t * 9)) % 3 else WATER[4]).px(round(px - w / 2) + (w if vx < 0 else -1), round(py) + 1, TEAL[3])
    core = np.hypot((x - 21.5) / 5.5, (y - 33) / (tall * 0.62)) < 1
    pour(jets, core & (y < 34), x, y, 8600 + k, 1.0, 1.6, 8)
    lay(cv, x * 0, [TEAL[1]], alpha(jets.copy().outline(TEAL[1])) & ~alpha(jets) & (y > 33 - tall * 0.55) & (np.abs(x - 21.5) < 9))
    cv.paste(jets, 0, 0)
    # 물에 젖은 둥근 바위
    one = like(cv)
    dome(one, 22, 34.5, 17, 5.4, [NIGHT[1], NIGHT[2], STEEL[0], STEEL[1], STEEL[2]], 0.05, 8605, 0.5)
    lay(one, x * 0, [None], y > 38)
    over(cv, ink(one))
    foam(cv, [(21.5 + q + r.uniform(-0.6, 0.6), 31 - (1 - abs(q) / 11) * 1.6 + r.uniform(-0.5, 0.5), 3.4 - abs(q) * 0.13) for q in (-9.5, 9.5, -6, 6, -2.6, 2.8, 0)], TEAL[1])
    cv.line([(11, 35), (10, 37)], WATER[4]).line([(28, 35), (29, 37)], WATER[4]).px(20, 36, WATER[4])
    for _ in range(5):
        px, py = int(r.integers(3, 41)), int(r.integers(2, 22))
        if cv.im.getpixel((px, py))[3] == 0:
            cv.px(px, py, WHITE).px(px, py + 1, WATER[4])
    return cv.rect(0, 0, 44, 1, None).rect(0, 0, 1, 40, None).rect(43, 0, 1, 40, None)


def pennant(cv: Cv, x0: float, y0: float, ln: int, tall: int, cols: Sequence[str], ph: float) -> None:
    """바람에 나부끼는 세모 깃발. cols는 어두운 색부터 셋"""
    for i in range(ln):
        t = i / (ln - 1)
        up = y0 + math.sin(t * 4.4 + ph) * 1.8 * t + t * tall * 0.42
        h = max(1.4, tall * (1 - t * 0.86))
        fold = math.sin(t * 4.4 + ph + 1.2)
        for j in range(int(round(h))):
            lv = 1 + (fold > 0.35) - (fold < -0.45)
            if j == 0:
                lv = min(2, lv + 1)
            cv.px(round(x0 + i), round(up + j), cols[max(0, lv)])


def flags() -> Cv:
    """돌 받침에 부채처럼 꽂은 시험장의 오색 깃발"""
    cv = Cv(68, 64)
    # 바람을 안는 쪽부터 뒤에 두어 깃발 다섯이 모두 온전히 보인다
    five = ((47, 16, (NIGHT[1], NIGHT[2], NIGHT[4]), 2.0), (38, 8, (IVORY[1], IVORY[3], WHITE), 0.0), (27, 3, (BRASS[1], BRASS[2], BRASS[3]), 2.6), (16, 11, (RED[0], RED[2], RED[3]), 1.2), (5, 22, (BLUE[1], BLUE[2], BLUE[3]), 0.4))
    for tx, ty, cols, ph in five:
        one = like(cv)
        one.line([(tx, ty), (28 + (tx - 27) * 0.18, 53)], DIRT[1], 2).line([(tx, ty), (28 + (tx - 27) * 0.18, 53)], DIRT[4], 1)
        pennant(one, tx + 2, ty + 2, 18, 13, cols, ph)
        one.rect(tx - 1, ty - 1, 3, 3, BRASS[2]).px(tx - 1, ty - 1, BRASS[3])
        over(cv, one)
    # 깃대를 묶은 새끼줄과 돌 받침
    one = like(cv)
    one.rect(22, 44, 13, 4, PAPER[0]).rect(22, 44, 13, 1, PAPER[2])
    for i in range(23, 35, 3):
        one.line([(i, 47), (i + 1, 44)], DIRT[1])
    over(cv, one)
    one = like(cv)
    one.poly([(17, 51), (39, 51), (44, 61), (12, 61)], HEWN[2]).poly([(33, 51), (39, 51), (44, 61), (35, 61)], HEWN[1]).rect(17, 51, 22, 2, HEWN[4]).rect(13, 60, 31, 2, HEWN[1])
    one.line([(17, 53), (14, 59)], HEWN[3]).line([(23, 55), (25, 59)], HEWN[1])
    one.dots([(18, 51), (19, 51), (20, 52), (14, 60), (15, 60), (16, 59), (38, 53), (39, 54)], LEAF[3]).dots([(18, 52), (19, 52), (15, 61), (39, 55)], LEAF[2])
    over(cv, one)
    return ink(cv)


def exam(cv: Cv, pts: Sequence[tuple[int, int]], fail: bool, lines: int = 4) -> None:
    """시험지 한 장. 세로로 내려 쓴 붓자국과 채점한 붉은 빗금. 네 점은 왼쪽 위부터 시계 방향"""
    one = like(cv)
    one.poly(list(pts), IVORY[3])
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = pts
    at = lambda u, v: (round((ax * (1 - u) + bx * u) * (1 - v) + (dx * (1 - u) + cx * u) * v), round((ay * (1 - u) + by * u) * (1 - v) + (dy * (1 - u) + cy * u) * v))
    one.line([at(1, 0), at(1, 1), at(0, 1)], IVORY[2])
    for i in range(lines):
        u = 0.16 + i * 0.68 / max(1, lines - 1)
        end = (0.80, 0.62, 0.84, 0.48, 0.7)[i % 5]
        for a, b in ((0.16, 0.36), (0.44, end)):
            if b > a:
                one.line([at(u, a), at(u, b)], STEEL[1])
    if fail:
        one.line([at(0.14, 0.86), at(0.86, 0.14)], RED[2], 2)
    over(cv, one)


def papers() -> Cv:
    """떨어진 시험지 더미. 빗금만 그어진 답안과 부러진 붓"""
    cv = Cv(48, 34)
    # 아래의 쌓인 묶음
    one = like(cv)
    one.poly([(7, 22), (33, 20), (41, 27), (13, 30)], IVORY[2]).poly([(13, 30), (41, 27), (41, 31), (13, 32)], IVORY[1]).poly([(7, 22), (13, 30), (13, 32), (7, 25)], IVORY[2])
    for j in (31, 29):
        one.line([(13, j), (41, j - 2)], IVORY[0])
    over(cv, one)
    exam(cv, [(3, 14), (20, 9), (28, 23), (9, 29)], True, 5)
    exam(cv, [(22, 5), (38, 8), (35, 25), (17, 21)], True, 5)
    one = like(cv)
    wad(one, 36, 22)
    over(cv, one)
    one = like(cv)
    wad(one, 40, 17, 1)
    over(cv, one)
    # 부러진 붓과 튄 먹
    one = like(cv)
    one.line([(27, 30), (37, 30)], DIRT[3], 2).line([(27, 30), (37, 30)], DIRT[5]).rect(24, 29, 3, 3, IVORY[1]).rect(21, 30, 3, 2, NIGHT[0]).px(20, 31, NIGHT[0])
    over(cv, one)
    return ink(cv)


def lucky() -> Cv:
    """엿과 떡을 차린 합격 기원 상"""
    cv = Cv(54, 46)
    # 상다리
    for px, lean in ((8, -1), (43, 1)):
        one = like(cv)
        one.poly([(px, 30), (px + 5, 30), (px + 4 + lean, 37), (px + 5 + lean * 2, 43), (px + 1 + lean * 2, 43), (px + 1 + lean, 37)], LACQ[2]).line([(px + 1, 30), (px + 1 + lean, 42)], LACQ[4])
        over(cv, one)
    one = like(cv)
    one.rect(12, 31, 31, 4, LACQ[1]).rect(12, 31, 31, 1, LACQ[2])
    for i in range(14, 42, 6):
        one.rect(i, 32, 4, 2, LACQ[0])
    over(cv, one)
    one = like(cv)
    one.poly([(6, 24), (48, 24), (52, 29), (2, 29)], LACQ[3]).rect(2, 29, 51, 3, LACQ[2]).rect(2, 29, 51, 1, LACQ[4]).line([(6, 24), (48, 24)], LACQ[4])
    over(cv, one)
    # 엿가락 다발. 흰 줄이 꼬인 갱엿을 붉은 끈으로 묶었다
    for i, (px, py, ln) in enumerate(((3, 22, 25), (5, 17, 21), (7, 12, 17))):
        one = like(cv)
        one.rect(px, py, ln, 5, PAPER[3]).rect(px, py, ln, 1, WHITE).rect(px, py + 4, ln, 1, PAPER[1])
        for q in range(px + 2, px + ln - 3, 5):
            one.line([(q, py + 4), (q + 3, py)], FOX[2]).line([(q + 1, py + 4), (q + 4, py)], FOX[3])
        one.rect(px, py + 1, 2, 3, FOX[1]).px(px, py + 2, FOX[0])
        over(cv, one)
    # 다발을 묶은 붉은 끈과 고를 낸 매듭
    one = like(cv)
    one.rect(14, 12, 2, 15, RED[2]).rect(14, 12, 1, 15, RED[3])
    one.oval(8, 7, 7, 5, RED[2]).oval(16, 7, 7, 5, RED[2]).rect(10, 9, 3, 1, RED[0]).rect(18, 9, 3, 1, RED[0]).rect(9, 7, 4, 1, RED[3]).rect(17, 7, 4, 1, RED[3]).rect(14, 8, 3, 4, RED[3])
    over(cv, one)
    # 놋접시에 괴어 올린 떡
    one = like(cv)
    one.poly([(29, 23), (49, 23), (45, 27), (33, 27)], BRASS[2]).rect(29, 23, 21, 1, BRASS[3]).rect(35, 27, 9, 1, BRASS[1]).poly([(42, 24), (49, 24), (45, 27)], BRASS[1])
    over(cv, one)
    rolls = ((33, 21, 0), (39.5, 21, 1), (46, 21, 2), (36, 16, 2), (42.5, 16, 0), (39.3, 11, 1))
    hues = ([IVORY[1], IVORY[2], IVORY[3], WHITE], [HEAL[0], HEAL[1], HEAL[2], HEAL[3]], [ROSE[0], ROSE[1], ROSE[2], GLOW])
    for px, py, c in rolls:
        one = like(cv)
        dome(one, px, py, 3.8, 3.2, hues[c], 0.16)
        over(cv, one)
        cv.px(round(px), round(py), (RED[2], WHITE, FIRE[4])[c])
    # 잣 대신 꽂은 솔잎과 합격을 비는 붉은 꽃종이
    one = like(cv)
    one.line([(39, 8), (39, 3)], DIRT[2]).poly([(40, 2), (47, 4), (40, 7)], RED[2]).line([(40, 2), (47, 4)], RED[3])
    over(cv, one)
    return ink(cv)


def lamp(k: int) -> Cv:
    """대나무 장대에 매단 잉어 등. 폭포를 오르듯 고개를 치켜들었다"""
    cv = Cv(34, 64)
    # 장대와 돌 받침
    one = like(cv)
    one.poly([(20, 56), (30, 56), (32, 62), (18, 62)], HEWN[2]).rect(20, 56, 10, 1, HEWN[4]).rect(27, 57, 4, 5, HEWN[1])
    over(cv, one)
    one = like(cv)
    path = smooth([(25, 58, 1), (26, 40, 1), (26, 20, 1), (24, 8, 1), (18, 3, 1), (12, 4, 1)], 8)
    one.line([(round(a), round(b)) for a, b, _ in path], LEAF[2], 3).line([(round(a - 1), round(b)) for a, b, _ in path if b > 9], LEAF[4])
    for j in (50, 38, 26, 15):
        one.rect(24, j, 4, 1, LEAF[0])
    over(cv, one)
    one = like(cv)
    one.line([(12, 4), (12, 9)], RED[1])
    over(cv, one)
    # 꼬리와 지느러미
    skin = ([FOX[1], FIRE[1], FIRE[2], FIRE[3], FIRE[4]], [FOX[0], FOX[1], FIRE[2], FOX[2], FIRE[3]])[k]
    sway = (0, 1)[k]
    one = like(cv)
    one.poly([(14, 32), (18, 32), (22, 38), (22 - sway, 46), (17, 42), (12, 47), (7 + sway, 45), (10, 38)], RED[2]).line([(14, 35), (9 + sway, 44)], RED[3]).line([(17, 35), (20 - sway, 43)], RED[1]).line([(15, 35), (14, 43)], RED[1])
    over(cv, one)
    one = like(cv)
    one.poly([(18, 17), (24, 22), (22, 30), (18, 29)], RED[2]).line([(19, 20), (23, 23)], RED[1]).line([(19, 24), (22, 27)], RED[1])
    one.poly([(6, 22), (2, 28), (7, 28)], RED[3])
    over(cv, one)
    # 몸통. 활처럼 휜 몸 안에서 불빛이 번진다
    x, y = mesh(34, 64)
    one = like(cv)
    t = np.clip((y - 8) / 27, 0, 1)
    c = 12.0 + np.sin(t * math.pi) * -1.4 + t * 4.2
    half = np.interp(t, [0, 0.10, 0.30, 0.55, 0.85, 1], [3.0, 5.6, 7.6, 7.2, 3.8, 2.2])
    body = (np.abs(x - c) <= half) & (y >= 8) & (y <= 35)
    core = 1 - np.hypot((x - c + 1) / 8, (y - 20) / 13)
    paint(one, 1.5 + core * 4.2, skin, body)
    # 비늘 무늬와 등의 붉은 얼룩
    row = np.floor((y - 17) / 4)
    sx = (x - c + 40 + (row % 2) * 2) % 4
    fy = (y - 17) % 4
    lay(one, x * 0, [skin[1]], body & (y >= 17) & (y < 33) & (((fy == 3) & (sx >= 1) & (sx < 3)) | ((fy == 2) & ((sx < 1) | (sx >= 3)))))
    lay(one, x * 0, [RED[2]], body & (np.hypot((x - c - 5) / 3.6, (y - 21) / 5) < 1))
    lay(one, x * 0, [RED[2]], body & (np.hypot((x - c - 2) / 4.2, (y - 10) / 3.2) < 1))
    # 아가미, 눈, 수염, 벌린 입
    one.line([(6, 17), (10, 18), (15, 16)], RED[1])
    one.rect(7, 12, 3, 3, WHITE).rect(7, 12, 2, 2, INK).rect(14, 12, 2, 2, INK).px(14, 12, WHITE)
    over(cv, one)
    cv.rect(10, 8, 4, 2, RED[0]).px(9, 9, FIRE[4]).dots([(6, 10), (5, 11), (5, 12)], RED[3])
    # 심지와 술
    one = like(cv)
    one.rect(12, 48, 1, 5, BRASS[2]).rect(11, 53 - sway, 3, 3, BRASS[3])
    over(cv, one)
    if k == 0:
        cv.dots([(2, 14), (3, 36), (29, 33), (23, 12)], FIRE[4])
    return ink(cv)


def rockpile() -> Cv:
    """소원 돌탑. 틈마다 접은 쪽지를 끼웠다"""
    cv = Cv(38, 54)
    x, y = mesh(38, 54)
    pile = ((19, 47, 16.5, 5.6, 0), (17.5, 39.5, 13, 4.8, 1), (20, 32.5, 11, 4.3, 2), (18, 26, 8.6, 3.9, 0), (19.5, 20, 6.6, 3.5, 3), (18.4, 14.6, 4.8, 3.1, 1), (19.2, 9.8, 3.4, 2.6, 2), (18.8, 6, 2.1, 1.8, 0))
    ramps = (HEWN[1:], SLATE[1:], [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4], STEEL[3]], [ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]])
    for i, (cx, cy, rx, ry, c) in enumerate(pile):
        one = like(cv)
        dome(one, cx, cy, rx, ry, ramps[c], 0.04, 8700 + i, 0.45)
        # 밑이 눌린 납작한 돌
        lay(one, x * 0, [ramps[c][0]], alpha(one) & (y > cy + ry * 0.62))
        over(cv, one)
    for px, py, f in ((6, 42, 0), (27, 35, 1), (9, 28, 0)):
        one = like(cv)
        one.poly([(px, py), (px + 6, py - 1), (px + 6, py + 2), (px + 1, py + 4)], IVORY[3]).line([(px + 1, py + 4), (px + 6, py + 2)], IVORY[1]).line([(px + 2, py + 1), (px + 4, py + 1)], RED[2] if f else STEEL[2])
        over(cv, one)
    cv.dots([(25, 44), (26, 44), (27, 45), (28, 45), (26, 45), (12, 36), (13, 36), (11, 37), (4, 46), (5, 45)], LEAF[3]).dots([(27, 46), (25, 45), (12, 37), (5, 46), (4, 47)], LEAF[2])
    # 곁의 조약돌
    one = like(cv)
    dome(one, 32.5, 50, 3.6, 2.4, ramps[2], 0.1)
    over(cv, one)
    return ink(cv)


def scaled(cv: Cv, cx: float, r: float, y0: int, y1: int, ramp: Sequence[str], seed: int) -> None:
    """용 비늘을 돋을새김한 둥근 돌기둥"""
    x, y = mesh(cv.w, cv.h)
    q = np.clip((x - cx) / r, -1, 1)
    phi = np.arcsin(q)
    m = (np.abs(x - cx) <= r) & (y >= y0) & (y < y1)
    cellh = 9
    row = np.floor((y - y0) / cellh)
    k = np.abs((phi / math.pi * 3 + 40 + (row % 2) * 0.5) % 1 - 0.5) * 2
    j = (y - y0) % cellh
    # 반달꼴 비늘. 배는 밝고 테두리는 패였으며 겹친 자리는 아래 비늘의 그늘이다
    lip = np.round(7.6 * np.sqrt(np.clip(1 - k**2.2, 0, 1)))
    lev = 3.4 - q * 1.6 - np.abs(q) ** 3 * 0.7 + (fbm(x, y, 5, 5, seed, 2) - 0.5) * 0.8
    lev = np.where(j < lip - 3, lev - 0.5, np.where(j < lip, lev + 0.6, np.where(j == lip, lev - 2.2, lev - 1.0)))
    lay(cv, np.clip(np.floor(lev), 0, len(ramp) - 1), list(ramp), m)


def chimi(cv: Cv, x0: float, y0: float, way: int) -> None:
    """용마루 끝에서 솟구친 잉어 모양 치미. 꼬리가 하늘로 휜다"""
    at = lambda a, b: (round(x0 + way * a), round(y0 + b))
    # 꼬리와 등지느러미
    one = like(cv)
    one.poly([at(6, -5), at(2, -11), at(-3, -16), at(4, -16), at(7, -13), at(11, -18), at(14, -14), at(12, -8), at(10, -4)], TEAL[2])
    one.line([at(8, -6), at(1, -14)], TEAL[0]).line([at(9, -6), at(11, -15)], TEAL[0]).line([at(6, -8), at(-1, -15)], TEAL[3])
    one.poly([at(10, 0), at(16, -2), at(16, 5), at(12, 10)], TEAL[2]).line([at(10, 2), at(16, 1)], TEAL[0]).line([at(11, 6), at(15, 5)], TEAL[0])
    over(cv, one)
    # 용마루를 문 머리와 휘어 솟은 몸
    one = like(cv)
    pts = smooth([(*at(-3, 9), 5.6), (*at(4, 8), 6.4), (*at(9, 2), 5.4), (*at(8, -6), 3.2)], 6)
    tube(one, pts, [NIGHT[1], TEAL[0], TEAL[1], TEAL[2], TEAL[3]], 8810, 0.4)
    over(cv, one)
    for a, b in ((4, 4), (7, 6), (6, 1), (9, 3), (8, -2), (10, 8)):
        cv.dots([at(a, b), at(a + 1, b + 1)], TEAL[0])
    ex, ey = at(0, 5)
    cv.rect(ex - 1, ey, 3, 3, BRASS[3]).px(ex, ey + 1, INK).line([at(-8, 10), at(-2, 11)], INK).dots([at(-7, 11), at(-5, 11), at(-3, 12)], WHITE).line([at(3, 9), at(4, 13)], TEAL[0])


# 문은 160 높이로 그린 뒤 치미가 설 자리만큼 내린다
SEAT_W, SEAT_H, DROP = 160, 168, 8


def seat() -> Cv:
    """폭포 아래에 선 돌문. 문 가운데로 물이 쏟아져 아무도 지나지 못했다.

    왕이 앞에 서므로 처마는 머리 위로, 기둥은 양옆으로 나오게 규격보다 크게 그린다
    """
    cv = Cv(SEAT_W, SEAT_H - DROP)
    new = lambda: like(cv)
    x, y = mesh(SEAT_W, SEAT_H - DROP)
    c = 79.5
    # 문 안쪽의 젖은 바위 벼랑
    back = new()
    lev, _, _ = beds(x, y, 8800, 9, 15, 0.4)
    paint(back, lev - 0.9, CLIFF, (np.abs(x - c) < 54) & (y > 50) & (y < 150))
    over(cv, back)
    # 쏟아지는 물. 아래로 갈수록 벌어지고 양 끝은 갈라져 벼랑이 보인다
    s = (x - c) / (1 + (y - 50) / 520)
    ragged = 43 + (fbm(x * 0, y, 9, 11, 8801, 2) - 0.5) * 7
    split = fbm(s, y, 5.5, 60, 8802, 2)
    m = (np.abs(s) < ragged) & (y >= 52) & (y < 150) & ~((np.abs(s) > 20) & (split < 0.40))
    pour(cv, m, s, y, 8803, 0.7 - np.abs(s) / 44 * 1.1 + np.clip((y - 120) / 24, 0, 1) * 0.8, 2.6, 40)
    lay(cv, x * 0, [TEAL[1]], (np.abs(s) < ragged) & (y >= 52) & (y < 150) & ~m & (split > 0.37))
    # 기둥
    for k, px in enumerate((22, 137)):
        one = new()
        scaled(one, px, 11, 58, 138, HEWN, 8820 + k)
        # 위아래의 띠
        for by, bh in ((56, 6), (132, 6)):
            one.rect(px - 13, by, 27, bh, HEWN[3]).rect(px - 13, by, 27, 1, HEWN[5]).rect(px + 5, by + 1, 9, bh - 1, HEWN[2]).rect(px - 13, by + bh - 1, 27, 1, HEWN[1])
        over(cv, one)
        # 주춧돌: 여덟모 연꽃
        one = new()
        one.poly([(px - 14, 138), (px + 14, 138), (px + 19, 146), (px + 19, 157), (px - 19, 157), (px - 19, 146)], HEWN[3]).rect(px - 14, 138, 28, 2, HEWN[5])
        one.poly([(px + 7, 140), (px + 14, 138), (px + 19, 146), (px + 19, 157), (px + 9, 157)], HEWN[2])
        for i in range(-2, 3):
            a = px + i * 7.4
            one.line([(a - 3, 154), (a - 3, 149), (a, 146), (a + 3, 149), (a + 3, 154)], HEWN[1]).px(round(a), 149, HEWN[4])
        one.rect(px - 19, 155, 39, 2, HEWN[1])
        over(cv, one)
        cv.dots([(px - 18 + i, 146 + (i * 3) % 2) for i in range(7)], LEAF[3]).dots([(px - 17 + i * 2, 148) for i in range(3)], LEAF[2]).dots([(px + 14, 143), (px + 15, 144), (px + 16, 145), (px + 17, 146)], LEAF[3])
    # 떨어질 때마다 기둥에 새긴 빗금. 다섯씩 다섯 묶음
    for px, py in ((14, 66), (14, 78), (14, 90), (133, 66), (133, 78)):
        plate = new()
        plate.rect(px, py, 16, 9, HEWN[4]).rect(px, py + 8, 16, 1, HEWN[2])
        cv.paste(plate, 0, 0)
        for i in range(4):
            cv.rect(px + 2 + i * 3, py + 1, 1, 6, NIGHT[1])
        cv.line([(px + 1, py + 6), (px + 14, py + 1)], RED[2])
    # 돌보와 물이 새어 넘치는 문턱
    one = new()
    one.rect(8, 45, 144, 12, HEWN[2]).rect(8, 45, 144, 2, HEWN[4]).rect(8, 55, 144, 2, HEWN[1])
    # 물결을 새긴 띠
    for i in range(12, 148, 10):
        one.line([(i, 53), (i, 50), (i + 3, 49), (i + 6, 50), (i + 6, 52), (i + 4, 52)], HEWN[1]).line([(i + 1, 51), (i + 3, 50)], HEWN[4])
    over(cv, one)
    # 기와지붕. 귀가 들리고 골이 부챗살로 벌어진다
    one = new()
    t = np.abs(x - c) / 79
    eave = 47 - 13 * t**3.2
    ridge = 20 + 2.5 * (1 - np.clip(t / 0.62, 0, 1) ** 2)
    slope = np.where(t > 0.62, ridge + (t - 0.62) / 0.38 * (31 - 20), ridge)
    hip = (y >= slope) & (y <= eave) & (t <= 1)
    f = np.clip((y - ridge) / np.maximum(eave - ridge, 1), 0, 1)
    k = (x - c) / (50 + 29 * f) * 11
    fk = k - np.floor(k)
    lev = 2.6 + np.cos((fk - 0.32) * 2 * math.pi) * 1.5 - (x - c) / 120 + (((y - ridge) % 5) < 1) * -0.7 + (fbm(x, y, 5, 3, 8830, 2) - 0.5) * 1.1
    paint(one, lev, [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4], STEEL[3]], hip)
    # 이끼가 앉은 골
    g = fbm(x, y, 9, 5, 8832, 2)
    paint(one, 1 + g * 4 - 1.2 + (fk < 0.4), MOSS, hip & (g > 0.62))
    over(cv, one)
    # 막새 줄
    one = new()
    for i in range(-11, 12):
        px = c + i / 11 * 77
        tt = abs(px - c) / 79
        py = 47 - 13 * tt**3.2
        one.oval(round(px) - 3, round(py) - 2, 6, 6, STEEL[2]).oval(round(px) - 2, round(py) - 1, 4, 4, STEEL[0]).px(round(px) - 1, round(py), STEEL[4]).px(round(px) - 3, round(py), STEEL[3])
    over(cv, one)
    # 용마루와 여의주, 양 끝의 치미
    one = new()
    one.rect(28, 17, 104, 6, HEWN[3]).rect(28, 17, 104, 2, HEWN[5]).rect(28, 22, 104, 1, HEWN[1])
    for i in range(34, 130, 9):
        one.rect(i, 19, 1, 3, HEWN[1])
    over(cv, one)
    # 현판. 글자 대신 금빛 용 비늘 하나를 박았다. 처마 앞으로 숙여 걸려 기와를 조금 가린다
    one = new()
    one.rect(59, 39, 42, 24, BRASS[1]).rect(59, 39, 42, 2, BRASS[3]).rect(59, 39, 2, 24, BRASS[2]).rect(61, 41, 38, 20, LACQ[0]).rect(62, 42, 36, 18, NIGHT[1])
    one.poly([(72, 43), (87, 43), (90, 49), (80, 59), (79, 59), (69, 49)], BRASS[2]).poly([(72, 43), (80, 43), (79, 57), (69, 49)], BRASS[3])
    one.line([(73, 47), (79, 51), (86, 47)], BRASS[1]).line([(75, 51), (79, 54), (84, 51)], BRASS[1]).rect(73, 44, 4, 1, WHITE)
    for px in (65, 93):
        one.oval(px, 49, 4, 4, FOXF[1]).px(px + 1, 50, FOXF[3])
    over(cv, one)
    one = new()
    dome(one, 79.5, 10.5, 6.4, 6.4, [FOXF[1], FOXF[2], WATER[4], FOXF[3], WHITE], 0.12)
    over(cv, one)
    one = new()
    one.poly([(71, 17), (68, 11), (72, 13), (72, 17)], BRASS[3]).poly([(88, 17), (91, 11), (87, 13), (87, 17)], BRASS[2]).rect(70, 16, 20, 2, BRASS[2]).rect(70, 16, 20, 1, BRASS[3])
    over(cv, one)
    # 처마 끝의 응원 등
    for px in (6, 153):
        one = new()
        one.rect(px, 38, 1, 8, RED[1])
        dome(one, px, 50, 5, 5.4, [FIRE[1], FIRE[2], FIRE[3], FIRE[4]], 0.24)
        one.rect(px - 2, 44, 5, 2, LACQ[2]).rect(px - 2, 55, 5, 1, LACQ[2]).rect(px, 56, 1, 6, RED[2]).rect(px - 1, 58, 1, 4, RED[2])
        over(cv, one)
        cv.rect(px - 1, 48, 2, 3, WHITE)
    # 문턱 아래에서 튀는 물거품
    r = rng(8840)
    puffs = [(44 + i * 6 + r.uniform(-1, 1), 149 + r.uniform(-2, 1.5), r.uniform(3.2, 5.2)) for i in range(13)]
    one = new()
    foam(one, puffs, TEAL[2])
    foam(one, [(46 + i * 7.4 + r.uniform(-1, 1), 154 + r.uniform(-0.6, 0.6), r.uniform(2.4, 3.4)) for i in range(11)], TEAL[2])
    lay(one, x * 0, [None], y > 157)
    over(cv, one, TEAL[0])
    whole = Cv(SEAT_W, SEAT_H).paste(cv, 0, DROP)
    chimi(whole, 28, 20, -1)
    chimi(whole, 131, 20, 1)
    return ink(whole)


def props() -> dict[str, Cv]:
    out = {"flags": flags(), "papers": papers(), "lucky": lucky(), "rockpile": rockpile(), "seat": seat()}
    out |= {f"lamp{i}": lamp(i) for i in range(2)} | {f"spray{i}": spray(i) for i in range(3)}
    return {P + n: c for n, c in out.items()}


# ---------------------------------------------------------------- 전투 배경

LIP, POOL = 28, 96


def bank_line() -> np.ndarray:
    """가까운 물가. 가운데는 뒤로 물러나고 양옆은 앞으로 파고든다. 층진 바위라 모나게 꺾인다"""
    x, _ = mesh(BW, BH)
    side = np.clip((np.abs(x - 240) - 70) / 170, 0, 1)
    step = np.floor(fbm(x, x * 0, 26, 9, 8901, 2) * 7) - 3
    return np.round(113 + side**1.2 * 13 + step)


def fall_half(y: np.ndarray) -> np.ndarray:
    """폭포의 반폭. 꼭대기가 좁고 발치가 넓어야 까마득히 높아 보인다"""
    return np.interp(y, [LIP, 42, 43.5, 64, 66, POOL + 6], [11, 14, 21, 29, 39, 58])


def sky(cv: Cv) -> None:
    """비가 갠 밤하늘. 문 뒤에서 번지는 빛이 별무리를 밝힌다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 40, 8, 8910, 3) - 0.5
    d = np.hypot((x - 240) / 1.7, y - 22) + n * 26
    paint(cv, np.interp(d, [0, 16, 28, 44, 66, 96], [5.4, 4.5, 3.4, 2.4, 1.4, 0.5]), [NIGHT[0], NIGHT[1], BLUE[0], BLUE[1], FOXF[0], FOXF[1]], y >= 0, 3)
    r = rng(8912)
    for _ in range(170):
        px, py = int(r.integers(2, BW - 2)), int(r.integers(4, 60))
        c = r.random()
        cv.px(px, py, STEEL[4] if c < 0.35 else BLUE[3] if c < 0.7 else FOXF[2])
        if c < 0.05:
            cv.dots([(px - 1, py), (px + 1, py), (px, py - 1), (px, py + 1)], BLUE[4]).px(px, py, WHITE)


def far_cliff(cv: Cv) -> None:
    """폭포가 떨어지는 먼 벼랑. 물안개에 옅게 씻겼다"""
    x, y = mesh(BW, BH)
    top = LIP + np.floor(np.abs(x - 240) / 24) * 3.5 + np.round((fbm(x, x * 0, 13, 9, 8920, 2) - 0.5) * 7) * (np.abs(x - 240) > 26)
    m = (y >= top) & (y < POOL + 4)
    lev, row, fr = beds(x, y, 8921, 8, 22, 0.5)
    mist = np.clip((y - 62) / 34, 0, 1) * 1.1 * np.exp(-(((x - 240) / 90) ** 2))
    paint(cv, lev - 0.3 + mist, [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[3], NIGHT[4], STEEL[3]], m, 2)
    paint(cv, 3.4 - (y - top) * 0.7, [LEAF[0], TEAL[0], TEAL[1], TEAL[1]], m & (y - top < 3 + fbm(x, x * 0, 3, 9, 8925, 1) * 3) & (np.abs(x - 240) > 18))


def gate(cv: Cv) -> None:
    """벼랑 꼭대기의 용문. 문 안에서 새벽 같은 빛이 새고 물이 문지방을 넘는다"""
    one = Cv(76, 36)
    x, y = mesh(76, 36)
    c = 37.5
    # 문 안의 빛
    d = np.hypot(x - c, (y - 25) * 1.2)
    paint(one, 4.4 - d / 3.6, [FOX[2], FIRE[3], FIRE[4], WHITE, WHITE], (np.abs(x - c) < 15) & (y >= 19) & (y < 31))
    for px in (19, 52):
        p = like(one)
        p.rect(px, 19, 5, 11, HEWN[2]).rect(px, 19, 2, 11, HEWN[4]).rect(px + 4, 19, 1, 11, HEWN[1]).rect(px - 1, 29, 7, 3, HEWN[3]).rect(px - 1, 29, 7, 1, HEWN[5])
        over(one, p)
    p = like(one)
    p.rect(16, 16, 44, 3, LACQ[3]).rect(16, 16, 44, 1, LACQ[4])
    for i in range(18, 58, 5):
        p.rect(i, 17, 2, 1, TEAL[2])
    p.rect(33, 15, 10, 5, BRASS[2]).rect(34, 16, 6, 2, BRASS[3])
    over(one, p)
    p = like(one)
    t = np.abs(x - c) / 30
    eave = 15 - 5.5 * t**2.6
    slope = np.where(t > 0.62, 8 + (t - 0.62) / 0.38 * 2, 8)
    k = (x - c) / (20 + 10 * np.clip((y - 8) / 7, 0, 1)) * 7
    paint(p, 2.4 + np.cos((k % 1 - 0.3) * 6.28) * 1.4 - (x - c) / 60, [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4], STEEL[3]], (y >= slope) & (y <= eave) & (t <= 1))
    over(one, p)
    # 안쪽 빛이 처마 밑을 비춘다
    lay(one, x * 0, [FOX[2]], (np.abs(y - np.round(eave)) < 1) & (t < 0.95) & alpha(one))
    p = like(one)
    p.rect(20, 7, 36, 2, HEWN[3]).rect(20, 7, 36, 1, HEWN[5])
    # 꼬리를 치켜든 잉어 치미
    for bx, w in ((18, -1), (57, 1)):
        p.poly([(bx - w * 2, 9), (bx - w * 2, 6), (bx + w * 1, 4), (bx, 1), (bx + w * 2, 2), (bx + w * 4, 1), (bx + w * 4, 5), (bx + w * 2, 9)], TEAL[2]).line([(bx + w * 2, 3), (bx + w * 2, 7)], TEAL[0])
    p.oval(35, 2, 6, 6, FOXF[2]).oval(36, 3, 3, 3, WHITE)
    over(one, p)
    # 맨 위 두 줄은 빛깔이 하나라야 하므로 치미가 잘리지 않게 그 아래에 둔다
    paste_in(cv, one.outline(), 240 - 38, 3)


def falls(cv: Cv) -> None:
    """세 번 꺾이는 큰 폭포. 턱마다 물거품이 일고 물결은 아래로 벌어진다"""
    x, y = mesh(BW, BH)
    half = fall_half(y)
    rag = (fbm(x, y, 7, 4, 8931, 2) - 0.5) * 6
    s = (x - 240) / half
    m = (np.abs(x - 240) < half + rag) & (y >= LIP + 3) & (y < POOL + 6)
    pour(cv, m, s * 26, y, 8932, 1.9 - np.abs(s) ** 3 * 2.8, 1.9, 44)
    # 갈라진 물 사이로 드러난 바위
    for px, py, w, h in ((264, 52, 4, 5), (200, 75, 7, 7), (274, 78, 7, 7)):
        one = Cv(w + 4, h + 6)
        dome(one, w / 2 + 1, h / 2 + 2, w / 2 + 1, h / 2 + 1, [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]], 0.1)
        paste_in(cv, one, px, py)
        cv.rect(px + 1, py + 1, w, 1, WHITE)
    # 턱의 물거품
    r = rng(8935)
    for ty, w in ((43, 20), (65, 37)):
        foam(cv, [(240 + q + r.uniform(-1.5, 1.5), ty + r.uniform(-1, 1.6), r.uniform(1.3, 2.6)) for q in np.arange(-w, w + 1, 4.4) if abs(q) > w * 0.45], TEAL[3])


def side_cliffs(cv: Cv) -> None:
    """양옆에서 다가선 가까운 벼랑. 층마다 이끼와 실폭포가 걸렸다"""
    x, y = mesh(BW, BH)
    out = np.abs(x - 240)
    wob = fbm(x * 0 + (x > 240) * 30, y, 9, 7, 8940, 2)
    # 위로 갈수록 벌어지는 골짜기. 층을 따라 모나게 물러선다
    bed = np.floor(y / 11)
    lim = np.interp(bed, [0, 2, 4, 6, 8, 10], [176, 160, 152, 134, 124, 112]) + rng(8941).uniform(-7, 7, 40)[(bed + (x > 240) * 15).astype(int)] + (wob - 0.5) * 6
    top = np.interp(out, [100, 150, 180, 212, 240], [70, 34, 22, 12, 8]) + np.floor(fbm(x, x * 0, 15, 9, 8942, 2) * 4) * 2
    m = (out > lim) & (y >= top) & (y < 132)
    lev, row, fr = beds(x, y, 8943, 11, 30, 0.22)
    glow = np.clip(1 - (out - lim) / 26, 0, 1)
    paint(cv, lev - 0.75 + glow * 1.3 - np.clip((y - 96) / 40, 0, 1) * 0.6, [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[2], NIGHT[3], NIGHT[4]], m, 2)
    rimline = m & ~np.roll(m, 1, 0)
    # 층턱마다 앉은 이끼
    g = fbm(x, y, 16, 8, 8946, 2)
    drop = fbm(x, x * 0 + row * 5, 2.6, 4, 8947, 2)
    paint(cv, 3.4 - fr * 9 + (g - 0.5) * 2 + glow, [LEAF[0], TEAL[0], LEAF[1], LEAF[2], LEAF[3]], m & (fr < 0.16 + drop * 0.34) & (g > 0.44), 2)
    lay(cv, x * 0, [LEAF[2]], rimline)
    # 실폭포
    for px, y0, w, way in ((42, 26, 2.4, 1), (436, 28, 2.2, -1), (106, 66, 1.4, 1), (376, 66, 1.4, -1)):
        r = rng(8960 + px)
        cx, ty = float(px), y0
        while ty < POOL + 6:
            # 턱마다 옆으로 비껴 새로 떨어지며 조금씩 굵어진다
            fall = int(r.integers(13, 25))
            t = np.clip((y - ty) / fall, 0, 1)
            half = w * (1 + 0.7 * t)
            split = fbm(x + ty, y, 2.0, 9, 8950 + px, 2)
            mm = (np.abs(x - cx) <= half) & (y >= ty) & (y < ty + fall) & ~((t > 0.35) & (split < 0.38))
            pour(cv, mm, x, y, 8951 + px, 0.4 - np.abs(x - cx) / half * 1.2, 1.4, 12)
            ty += fall
            foam(cv, [(cx + d + r.uniform(-0.8, 0.8), ty + r.uniform(-0.6, 0.8), r.uniform(1.0, 1.9)) for d in np.arange(-w * 1.7 - 1, w * 1.7 + 2, 2.8)], TEAL[1])
            cx += way * r.uniform(0.5, 4.5)
            w *= 1.22


def pines(cv: Cv) -> None:
    """벼랑 끝에 매달린 소나무"""
    for px, py, way, s in ((72, 32, 1, 1.0), (404, 30, -1, 1.0), (118, 68, 1, 0.62), (362, 70, -1, 0.62)):
        one = Cv(90, 60)
        q = lambda a, b: (45 + way * a * s, 46 + b * s)
        tube(one, [(*q(-8, 2), 3.0 * s), (*q(2, -6), 2.6 * s), (*q(10, -16), 2.0 * s), (*q(20, -20), 1.4 * s)], [HAIR[0], LACQ[0], DIRT[0], DIRT[1], DIRT[2]], 8970)
        foliage(one, [(*q(12, -26), 13 * s, 5.5 * s, -0.05), (*q(24, -20), 13 * s, 5 * s, 0.0), (*q(1, -14), 10 * s, 4.4 * s, -0.12)], [LEAF[0], LEAF[0], TEAL[0], LEAF[1], LEAF[2]], 8971, cell=(1.8, 3.2), rough=0.5, flat=0.6)
        paste_in(cv, one.outline(NIGHT[0]), round(px - 45), round(py - 46))


def moonbow(cv: Cv) -> None:
    """물보라에 걸린 달무지개. 흰 물 위에서는 옅고 어두운 바위 위에서는 짙다. 두 끝은 안개에 풀린다"""
    x, y = mesh(BW, BH)
    a = np.array(cv.im)[:, :, :3].astype(float) @ np.array([0.30, 0.59, 0.11])
    d = (1 - np.hypot((x - 240) / 156, (y - 108) / 62)) * 62
    band = np.floor(d / 1.7)
    fade = np.clip((y - 66) / 34, 0, 1)
    n = fbm(x, y, 7, 2.0, 8980, 2)
    # 안개가 엷은 자리에서는 무지개가 끊긴다
    m = (band >= 0) & (band < 7) & (n > fade * 0.85 + 0.16) & (y < 104)
    lay(cv, band, BOW_DIM, m & (a < 105) & ((n < 0.40 + fade * 0.4)))
    lay(cv, band, BOW, m & (a < 105) & (n >= 0.40 + fade * 0.4))
    lay(cv, band, BOW_PALE, m & (a >= 105))


def leaper() -> Cv:
    """폭포를 거슬러 뛰어오른 만년 수험생. 고개는 용문을 향하고 머리띠가 뒤로 날린다"""
    cv = Cv(64, 66)
    x, y = mesh(64, 66)
    # 곧추서서 활처럼 휜 몸이라야 작아도 폭포를 오르는 잉어로 읽힌다. 팔을 붙이면 새로 보인다
    spine = smooth([(21, 14, 7.2), (26, 23, 9.4), (32, 33, 9.0), (37, 43, 6.6), (36, 51, 4.0), (31, 56, 2.6)], 8)
    # 꼬리지느러미
    one = like(cv)
    one.poly([(34, 53), (28, 51), (20, 48), (10, 49), (17, 55), (12, 64), (22, 62), (29, 60), (34, 58)], RED[3])
    for a, b in (((29, 54), (14, 50)), ((29, 56), (19, 53)), ((29, 57), (16, 61)), ((30, 58), (23, 61))):
        one.line([a, b], RED[1])
    over(cv, one)
    # 등지느러미와 배지느러미
    one = like(cv)
    one.poly([(37, 27), (47, 25), (52, 31), (52, 40), (47, 47), (41, 44)], RED[3])
    for a, b in (((40, 30), (47, 27)), ((42, 34), (51, 33)), ((43, 39), (51, 40))):
        one.line([a, b], RED[1])
    one.poly([(32, 41), (27, 43), (25, 47), (32, 47)], RED[3])
    over(cv, one)
    # 몸: 붉은 등, 흰 배, 흰 얼룩
    one = like(cv)
    tube(one, spine, [RED[0], RED[1], RED[2], RED[2], RED[3]], 8990, 0.3)
    inside = alpha(one)
    low = np.zeros_like(inside)
    for sx, sy, sr in spine[2:]:
        low |= np.hypot(x - sx + sr * 0.88, y - sy - sr * 0.5) < sr * 0.72
    lay(one, ((y - x) % 5 < 1) + 0.0, [WHITE, IVORY[2]], inside & low)
    for cx, cy, rx, ry in ((36, 31, 3.4, 3.8), (40, 44, 2.4, 3)):
        lay(one, x * 0, [IVORY[3]], inside & (np.hypot((x - cx) / rx, (y - cy) / ry) < 1))
    row = np.floor((x + y) / 4)
    lay(one, x * 0, [RED[0]], inside & ~low & (y > 26) & ((x + y) % 4 < 1) & ((x - y + (row % 2) * 3) % 6 < 3))
    over(cv, one)
    # 가슴지느러미
    one = like(cv)
    one.poly([(24, 29), (14, 30), (5, 36), (12, 40), (22, 39), (29, 34)], RED[3])
    for a, b in (((24, 32), (8, 36)), ((25, 35), (13, 38))):
        one.line([a, b], RED[1])
    over(cv, one)
    # 앞에 선 왕과 빛깔이 섞이지 않게 역광의 짙은 자줏빛으로 가라앉힌다
    cv = cv.recolor({RED[0]: LACQ[0], RED[1]: LACQ[0], RED[2]: RED[0], RED[3]: RED[1], WHITE: STEEL[3], IVORY[2]: STEEL[2], IVORY[3]: STEEL[3]})
    # 이마를 질끈 맨 머리띠. 매듭 자락이 뒤로 날린다
    one = like(cv)
    one.line([(32, 13), (41, 13), (49, 18)], IVORY[3], 2).line([(32, 12), (40, 9), (47, 11)], IVORY[2], 2)
    over(cv, one)
    # 등에 멘 책 보따리
    one = like(cv)
    dome(one, 41, 23, 6.2, 5.8, [WATER[0], TEAL[0], TEAL[0], TEAL[1], TEAL[1]], 0.08)
    one.line([(41, 18), (38, 27)], WATER[0]).line([(41, 18), (45, 26)], WATER[0]).rect(40, 17, 3, 2, TEAL[2])
    over(cv, one)
    cv.line([(35, 23), (28, 29), (22, 31)], INK, 3).line([(35, 23), (28, 29), (22, 31)], TEAL[3], 1)
    one = like(cv)
    one.line([(32, 13), (24, 18), (16, 21)], IVORY[3], 3).line([(32, 15), (25, 20), (17, 23)], IVORY[1])
    over(cv, one)
    cv.rect(23, 17, 3, 3, RED[2])
    # 부릅뜬 눈, 위로 벌린 입과 수염
    cv.oval(18, 8, 8, 8, INK).oval(19, 9, 6, 6, BRASS[3]).rect(20, 10, 3, 3, INK).px(20, 10, WHITE)
    one = like(cv)
    one.poly([(12, 12), (13, 7), (16, 4), (19, 5), (18, 8), (15, 13)], ROSE[2]).poly([(13, 8), (15, 6), (16, 8), (14, 10)], RED[0]).px(17, 5, GLOW)
    over(cv, one)
    cv.line([(13, 13), (9, 16), (10, 21)], FOX[3], 1).line([(12, 9), (7, 10), (5, 14)], FOX[3], 1)
    return cv.outline()


def pool(cv: Cv, wet: np.ndarray) -> None:
    """벼랑 아래의 옥빛 못. 폭포와 달무지개가 부서져 비친다"""
    x, y = mesh(BW, BH)
    k = np.maximum(y - POOL, 0)
    g = fbm(x, y, 20, 1.5, 9001, 2) - 0.5
    near = np.exp(-(((x - 240) / 110) ** 2))
    paint(cv, 1.5 + near * 1.5 + g * 3.2, [TEAL[0], TEAL[1], TEAL[2], TEAL[3], WATER[4]], wet)
    sway = (fbm(x, y, 12, 1.3, 9003, 2) - 0.5) * 26
    # 흰 폭포의 그림자
    lay(cv, x * 0, [WHITE], wet & (np.abs(x - 240 + sway) < 30 - k * 0.7) & (g > 0.02))
    # 달무지개의 두 다리가 물에 일곱 빛으로 풀어진다
    for side in (-1, 1):
        band = np.floor((side * (x - 240) - 118 + sway * 0.35) / 4)
        lay(cv, 6 - band, BOW, wet & (band >= 0) & (band < 7) & (g > -0.07) & (k > 3))
    lay(cv, x * 0, [WATER[4]], wet & (g > 0.24))


def mist(cv: Cv) -> None:
    """폭포 발치에서 피어오르는 흰 물보라"""
    r = rng(9010)
    puffs = []
    for q in np.linspace(-78, 78, 40):
        lift = 15 * math.exp(-((q / 52) ** 2))
        puffs.append((240 + q + r.uniform(-3, 3), POOL + 4 - lift * r.uniform(0.0, 1.0), r.uniform(3.0, 6.4) * (1 - abs(q) / 150)))
    puffs.sort(key=lambda p: p[1])
    foam(cv, puffs, TEAL[3])
    for _ in range(90):
        a, d = r.uniform(-1, 1), r.uniform(20, 84)
        px, py = int(240 + a * d * 1.35), int(POOL - (1 - a * a) * r.uniform(6, 46))
        if 0 < py < POOL + 4 and abs(px - 240) > 34:
            cv.px(px, py, WHITE if r.random() < 0.5 else WATER[4])


def crowd(cv: Cv) -> None:
    """층턱에 모여 응원하는 이들. 저마다 작은 잉어 등을 들었다"""
    folk = (["..n.n..", ".nnnnn.", ".nennen", "nnnnnnn", ".nnnnn.", ".nnnnn."], [".nnn...", "nnnnn.n", "nennennn", "nnnnnnn", ".nnnn.n", ".nnnn.."], ["n.....n", ".nnnnn.", ".nenen.", "nnnnnnn", "..nnn..", ".nnnnn."])
    cols = (([NIGHT[0]], FIRE[4]), ([PURPLE[0]], BRASS[3]), ([LACQ[0]], WHITE))
    seats = ((14, 72), (26, 72), (60, 60), (72, 60), (84, 84), (72, 84), (96, 92), (394, 60), (408, 60), (386, 84), (398, 84), (456, 72), (466, 72), (370, 92))
    for i, (px, py) in enumerate(seats):
        (body,), eye = cols[i % 3]
        one = Cv(20, 20)
        one.grid(6, 11, folk[i % 3], {"n": body, "e": eye})
        # 발판이 되는 돌턱
        if i % 2 == 0:
            one.line([(14, 14), (15, 5)], DIRT[2])
            one.oval(13, 1, 5, 6, FIRE[2]).oval(14, 2, 3, 4, FIRE[4]).dots([(14, 7), (17, 7)], RED[2])
        else:
            c = (RED[2], BLUE[3], BRASS[2], WHITE)[i // 2 % 4]
            one.line([(4, 14), (3, 5)], DIRT[3])
            one.poly([(4, 4), (10, 6), (4, 9)], c)
        lay(one, np.zeros((20, 20)), [NIGHT[4]], alpha(one.copy().outline()) & ~alpha(one))
        cv.rect(px - 9, py + 1, 20, 2, NIGHT[4]).rect(px - 9, py + 1, 20, 1, LEAF[2]).rect(px - 8, py + 3, 18, 1, NIGHT[0])
        paste_in(cv, one, px - 9, py - 16)


def ground(cv: Cv, bank: np.ndarray) -> None:
    """물기 어린 너럭바위. 가운데는 폭포의 빛을 받아 조용하고 바깥은 금이 가고 물이 고였다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    where = y >= bank
    e = y - bank
    far = np.hypot((x - 240) / 215, (y - 172) / 74)
    r = rng(9020)
    j = [(r.random((40, 40)) - 0.5) * 0.85 for _ in range(2)]
    wu = u + (fbm(u, v, 30, 12, 9021, 2) - 0.5) * 26
    ci, cj, f1, f2, dx, dy = worley(wu / 74 + 20, v / 19 + 10, *j)
    tone = r.random((40, 40))[cj, ci] - 0.5
    g = fbm(u, v, 26, 3.4, 9022, 3) - 0.5
    calm = np.clip(1.25 - far, 0, 1)
    lev = 3.0 + calm * 0.45 + tone * (1.2 - calm * 0.3) + g * 2.2 - np.clip(far - 0.85, 0, 1) * 1.4
    paint(cv, lev, [NIGHT[1], NIGHT[2], NIGHT[3], STEEL[1], STEEL[1], STEEL[2]], where, 3)
    # 젖은 바위에 길게 비친 폭포의 흰빛. 물가에서 멀어지며 스러진다
    sheen = np.exp(-(((x - 240) / 92) ** 2)) * np.clip(1 - (y - 116) / 44, 0, 1)
    glint = fbm(x, y, 17, 1.4, 9024, 2)
    paint(cv, (glint + sheen * 0.42 > 0.94) + 0.0, [STEEL[2], STEEL[3]], where & (clean((glint + sheen * 0.42 > 0.80) + 0.0, 2) > 0) & (sheen > 0.05))
    gap = f2 - f1
    crack = gap < 0.05 + (y < 140) * 0.02
    lay(cv, (calm > 0.5) + 0.0, [NIGHT[1], STEEL[0]], where & crack & (fbm(u, v, 15, 6, 9023, 2) > 0.28 + calm * 0.16))
    # 돌 위쪽 모서리에 미끄러진 빛
    lay(cv, x * 0, [STEEL[2]], where & ~crack & (gap < 0.12) & (dy < -0.1) & (g > 0.0) & (far < 1.1))
    # 물가의 바위 턱과 흰 물거품
    bright = np.exp(-(((x - 240) / 150) ** 2))
    lay(cv, np.clip(np.floor(1.2 + bright * 1.2 + (e < 1.5) * 1.1 + (g > 0.1) - (e > 3)), 0, 4), [STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]], where & (e < 6))
    lay(cv, x * 0, [NIGHT[1]], where & (e >= 6) & (e < 7) & (g > -0.12))
    lay(cv, x * 0, [WHITE], (e >= -2) & (e < 0) & (g > -0.14))
    lay(cv, x * 0, [TEAL[1]], (e >= -3) & (e < -2))
    # 등불이 젖은 바위에 떨어뜨린 빛
    for lx, ly in ((62, 160), (418, 160)):
        q = np.hypot((x - lx) / 44, (y - ly) / 13) + g * 0.5
        lay(cv, clean((q < 0.55) + 0.0, 2), [HAIR[2], HAIR[3]], where & (clean((q < 0.92) + 0.0, 2) > 0) & ~crack)
    # 달무지개가 비친 웅덩이. 싸움터 밖에만 둔다
    for px, py, rx in ((30, 190, 30), (452, 190, 28), (112, 233, 30), (366, 234, 30)):
        ry = rx * (py - 60) / 620
        d = np.hypot((x - px) / rx, (y - py) / ry) + (fbm(x, y * 3, 9, 8, 9025, 2) - 0.5) * 0.7
        lay(cv, x * 0, [NIGHT[1]], (d < 1.14) & (y < py + ry * 0.3))
        lay(cv, x * 0, [STEEL[2]], (d < 1.14) & (y >= py + ry * 0.3))
        lay(cv, clean((d < 0.66) + 0.0, 2), [TEAL[1], TEAL[2]], d < 1)
        a = np.hypot((x - px) / 2.3, y - py - ry * 0.9)
        band = np.floor(ry * 1.42 - a)
        lay(cv, band, [BOW[0], BOW[2], BOW[4], BOW[6]], (d < 0.78) & (band >= 0) & (band < 4) & (y < py + 2))
        lay(cv, x * 0, [WHITE], (d < 0.8) & (y == round(py - ry * 0.5)) & (np.abs(x - px + rx * 0.5) < 3))


def front(cv: Cv) -> None:
    """양옆과 앞 모서리에 걸친 가까운 물건"""
    for one, px, py, f in ((lamp(0), 40, 166, False), (lamp(0), 402, 166, True), (rockpile(), 2, 186, False), (flags(), 436, 190, False),
                           (papers(), 2, 237, False), (lucky(), 426, 238, False)):
        cv.oval(px, py - 5, one.w, 7, NIGHT[1])
        paste_in(cv, one.flip() if f else one, px, py - one.h)
    for bx, by, way in ((-2, 214, 1), (482, 212, -1), (58, 246, 1), (420, 246, -1)):
        for reach, rise, cols in ((26, 16, (LEAF[0], LEAF[1], LEAF[2])), (18, 26, (LEAF[1], LEAF[2], LEAF[3])), (8, 28, (LEAF[1], LEAF[2], LEAF[3]))):
            one = like(cv)
            frond(one, bx, by, reach * way, rise, cols, 4.6)
            over(cv, one, LEAF[0])


def bg() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    sky(cv)
    far_cliff(cv)
    # 무지개가 폭포 앞을 지나면 뛰어오르는 잉어와 엉켜 둘 다 안 읽힌다
    moonbow(cv)
    falls(cv)
    gate(cv)
    side_cliffs(cv)
    pines(cv)
    crowd(cv)
    bank = bank_line()
    wet = (y >= POOL) & (y < bank)
    pool(cv, wet)
    mist(cv)
    paste_in(cv, leaper(), 203, 38)
    # 꼬리가 막 물을 찼다
    r = rng(9040)
    foam(cv, [(236 + q + r.uniform(-1, 1), 101 + abs(q) * 0.08 + r.uniform(-1.5, 1), r.uniform(2.2, 3.8)) for q in range(-22, 24, 5)], TEAL[3])
    ground(cv, bank)
    front(cv)
    lay(cv, x * 0, [NIGHT[0]], y < 2)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["##########################", "##########################", "##########################", "##########################", "######........############", "####............##########", "###..............#########", "##................########", "##......~~~~......~~~~~###", "##....~~~~~~~~~~~~~~~~~~##",
        "##....~~~~~~~~~~~~~~~~~~##", "#.....~~~~~....~~~...~~~##", "#.....=====....===....~~##", "#.....~~~~~....~~~...~~~##", "##....~~~~~~~=~~~~~=~~~###", "##.....~~~~~~=~~~~~=~~~.##", "###.....~~~..........~..##", "####....................##",
        "######......####....######", "##########################"]


def mob(k: int) -> Image.Image:
    name = "mobs_carpfalls.png" if (OUT / "mobs_carpfalls.png").exists() else "mobs_frogpond.png"
    return cell(name, 0, k, 48, 48)


def lord(row: int = 0) -> tuple[Image.Image, int, int]:
    """왕의 그림이 아직 없으면 이무기로 자리를 본다"""
    name = "carpking" if (OUT / "boss_carpking.png").exists() and (SHEETS / "boss_carpking.json").exists() else "imugi"
    m = json.loads((SHEETS / f"boss_{name}.json").read_text())
    return cell(f"boss_{name}.png", 0, row if name == "carpking" else 0, m["fw"], m["fh"]), m["ox"], m["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    r = rng(9099)
    at = lambda i, j: PLAN[j][i] if 0 <= i < cw and 0 <= j < ch else "#"
    solid = lambda i, j: at(i, j) == "#"
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            elif at(i, j) == "~":
                name = water_name(lambda a, b: at(i + a, j + b) in "~=", int(r.integers(3)))[len(P):]
            elif at(i, j) == "=":
                name = f"ford{r.integers(3)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
            cv.paste(ts[P + name], i * T, j * T)
            if not solid(i, j):
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
    cv.im.alpha_composite(dark)
    put = [("lamp0", 4, 5), ("lamp1", 14, 11), ("lamp0", 21, 11), ("flags", 15, 5), ("papers", 3, 10), ("lucky", 5, 8), ("rockpile", 3, 14), ("spray0", 9, 8), ("spray1", 16, 8), ("spray2", 20, 13), ("flags", 5, 15), ("lucky", 18, 15), ("papers", 13, 15),
           ("rockpile", 12, 9), ("seat", 10, 5)]
    put = [(n, i, j + 2) for n, i, j in put]
    items = [(ps[P + n].im, i * T + 12 - ps[P + n].w // 2, j * T + 22 - ps[P + n].h, j * T + 22) for n, i, j in put]
    if king:
        im, ox, oy = lord()
        items.append((im, 10 * T + 12 - ox, 7 * T + 23 - oy, 7 * T + 23))
    for k, (i, j) in enumerate(((13, 10), (12, 11), (11, 10), (4, 12))):
        items.append((cell("heroes_field.png", 0, k * 3, 48, 48), i * T + 12 - 24, (j + 2) * T + 20 - 45, (j + 2) * T + 20))
    for k, (i, j) in ((0, (8, 12)), (1, (19, 12)), (2, (3, 9)), (3, (16, 16)), (4, (22, 16)), (5, (10, 17))):
        items.append((mob(k), i * T + 12 - 24, j * T + 20 - 45, j * T + 20))
    for im, px, py, foot in sorted(items, key=lambda q: q[3]):
        if im.width == 48 and im.height == 48:
            shade_oval(cv, px + 24, foot, 20, 6)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px, py)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 물, 벽 윗면을 6x4칸씩 넓게 깔아 되풀이를 본다"""
    cv, r = Cv(T * 20, T * 4), rng(9098)
    for k, (name, n) in enumerate((("floor", 6), ("water", 3), ("top", 2))):
        for j in range(4):
            for i in range(6):
                cv.paste(ts[f"{P}{name}{r.integers(n)}"], (k * 7 + i) * T, j * T)
    return cv


def battle(back: Cv, king: int | None) -> Cv:
    """king은 왕의 줄 번호. 없으면 몹 다섯"""
    cv = back.copy()
    units = [(cell("heroes_battle.png", 0, k, 64, 64), hx - 32, hy - 61, hx, hy) for k, (hx, hy) in enumerate(((198, 150), (206, 212), (140, 138), (148, 196)))]
    if king is not None:
        im, ox, oy = lord(king)
        units.append((im, 316 - ox, 206 - oy, 316, 206))
    else:
        units += [(mob(k), hx - 24, hy - 45, hx, hy) for k, hx, hy in ((0, 280, 150), (1, 272, 212), (2, 336, 146), (3, 332, 200), (4, 388, 176))]
    for im, px, py, hx, hy in sorted(units, key=lambda q: q[4]):
        shade_oval(cv, hx, hy, 110 if im.width > 64 else 26, 8)
        cv.paste(im, px, py)
    return cv


def wide_bg(back: Cv) -> Cv:
    """넓은 화면에서 좌우로 뒤집어 이어 붙인 모습"""
    cv = Cv(BW * 2, BH)
    half = back.flip()
    cv.paste(half.im.crop((BW // 2, 0, BW, BH)), 0, 0).paste(back, BW // 2, 0).paste(half.im.crop((0, 0, BW // 2, BH)), BW // 2 + BW, 0)
    return cv


def gather(out: Path) -> None:
    """미리보기를 한 장에 모은다"""
    names = ("map", "bg", "battle", "battle_king", "wide", "props", "tiles", "plain")
    pics = [Image.open(out / f"{n}.png").convert("RGB") for n in names]
    pics = [im.resize((960, round(im.height * 960 / im.width)), Image.Resampling.LANCZOS if im.width > 960 else Image.Resampling.NEAREST) for im in pics]
    cols: list[list[Image.Image]] = [[], []]
    for im in pics:
        min(cols, key=lambda c: sum(q.height + 8 for q in c)).append(im)
    big = Image.new("RGB", (960 * 2 + 24, max(sum(q.height + 8 for q in c) for c in cols) + 8), "#303840")
    for k, col in enumerate(cols):
        y = 8
        for im in col:
            big.paste(im, (8 + k * 968, y))
            y += im.height + 8
    big.save(out / "all.png")


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 4, bg="#ffffff")
        preview(pim, out / "props.png", 5)
        preview(plain_field(ts).im, out / "plain.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, None).im, out / "battle.png", 3)
        preview(battle(back, 0).im, out / "battle_king.png", 3)
        preview(wide_bg(back).im, out / "wide.png", 2)
        preview(demo(ts, ps).im, out / "map.png", 3)
        gather(out)
    want = {f"{P}{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("water", 3), ("ford", 3)) for i in range(n)} | set(shores())
    if want != set(ts):
        raise ValueError(f"타일 이름이 규격과 다름 {want ^ set(ts)}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n[len(P):] for n in ps} != {"spray0", "spray1", "spray2", "flags", "papers", "lucky", "lamp0", "lamp1", "rockpile", "seat"}:
        raise ValueError("소품 이름이 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError("bg_carpfalls: 빈 픽셀 또는 크기 오류")
    flat_top(back, "bg_carpfalls")
    for im, n in ((tim, "tiles_carpfalls"), (pim, "props_carpfalls"), (back.im, "bg_carpfalls")):
        check(im, n)
    save(tim, "tiles_carpfalls.png", tpos)
    save(pim, "props_carpfalls.png", ppos)
    save(back.im, "bg_carpfalls.png")


if __name__ == "__main__":
    main()
