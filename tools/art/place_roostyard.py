"""홰치는 마당(roostyard)의 타일, 소품, 전투 배경을 그린다. 동트기 직전, 서리 앉은 초가지붕마다 울지 못하는 닭이 서 있다.

실행: python3 tools/art/place_roostyard.py [미리보기 폴더]
- 출력: public/assets/의 tiles_roostyard·props_roostyard(png)와 bg_roostyard.png, tools/art/sheets/의 json
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 싸움을 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, save
from place_dunes import cloud, curve, drum_shape, scatter
from place_lanternyard import like, paint
from place_mudflat import ball, plankpoly, standing, wide_bg
from place_pinepass import braid, over
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ink, lay, mesh, paste_in, rng, tube

STEEL, IVORY, NIGHT, BLUE, ROCK = PAL["steel"], PAL["ivory"], PAL["night"], PAL["blue"], PAL["rock"]
HAIR, DIRT, PAPER, BRASS, RED = PAL["hair"], PAL["dirt"], PAL["paper"], PAL["brass"], PAL["red"]
FIRE, FOX, LACQ, SKIN, TEAL = PAL["fire"], PAL["fox"], PAL["lacquer"], PAL["skin"], PAL["teal"]
PURPLE, ROSE = PAL["purple"], PAL["rose"]
GLOW, WHITE = PAL["glow"][0], "#ffffff"

ID = "roostyard"
SEAT = (160, 150)

# 어두운 색에서 밝은 색 순서
STRAW = [HAIR[0], DIRT[0], HAIR[2], DIRT[2], PAPER[0], PAPER[1], PAPER[2]]
GOLD = [DIRT[0], DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
FROST = [NIGHT[4], STEEL[3], STEEL[4], WHITE]
WOOD = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
OLD = [HAIR[0], HAIR[1], HAIR[2], ROCK[3], ROCK[4], ROCK[5]]
TWIG = [HAIR[0], LACQ[0], DIRT[0], HAIR[2], HAIR[3], ROCK[4]]
BOARD = [DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5], PAPER[3]]
FADED = [HAIR[2], ROCK[3], ROCK[4], IVORY[1], ROCK[5], IVORY[2]]
CLAY = [LACQ[0],LACQ[1], SKIN[0], SKIN[1], SKIN[2]]
SOIL = STEEL[1]

Pt = tuple[float, float]


# ---------------------------------------------------------------- 붓

def thatch(cv: Cv, cx: float, ridge: float, eave: float, half: float, seed: int, straw: Sequence[str] = STRAW, frost: Sequence[str] = FROST, rime: float = 0.0,
           line: str = INK, net: str | None = DIRT[0], size: float = 1.0) -> np.ndarray:
    """서리 앉은 초가지붕. 서리는 용마루와 이엉의 층마다 윗면에 앉고 처마 끝은 짚이 드러난다. 돌려주는 값은 지붕이 덮은 자리"""
    one = like(cv)
    x, y = mesh(cv.w, cv.h)
    u = (x - cx) / half
    top = ridge + (eave - ridge) * np.abs(u) ** 2.2
    jag = (fbm(x + 40, x * 0, 1.4, 9, seed + 5, 1) - 0.5) * 5 * size
    low = eave + 6 * size - 3 * size * u * u + jag
    m = (np.abs(u) < 1.02) & (y >= top) & (y <= low)
    # 짚올은 용마루에서 처마로 부챗살로 흐른다
    fan = x - u * (y - ridge) * 0.55
    n = fbm(fan, y, 1.6 * size ** 0.4, 9 * size, seed, 2) - 0.5
    wide = fbm(x, y, 11 * size, 6 * size, seed + 2, 2) - 0.5
    step = 11 * size
    p = ((y - top + n * 5 * size + wide * 6 * size) % step) / step
    v = (y - top) / np.maximum(low - top, 1)
    k = len(straw)
    lev = k * 0.60 - u * 0.9 - v * 0.9 + n * 3.6 - (p < 0.14) * 1.5
    lay(one, clean(np.clip(np.floor(lev), 0, k - 1), 1), list(straw), m)
    cold = 1.02 + rime - v * 1.05 + n * 1.9 + wide * 1.1 - (p < 0.18) * 0.6 + (p > 0.6) * 0.12 - u * 0.12
    ice = clean((cold > 0.62) + 0.0, 1) > 0
    lay(one, clean(np.clip(np.floor((cold - 0.62) * 3.4 + 0.2 - u * 0.5), 0, len(frost) - 1), 1), list(frost), m & ice)
    lay(one, x * 0, [straw[1]], m & (y > low - 1.2))
    if net:
        for q in (-0.72, -0.42, -0.14, 0.14, 0.42, 0.72):
            at = cx + q * half * (0.55 + 0.5 * np.clip(v, 0, 1))
            lay(one, x * 0, [net], m & (np.abs(x - np.round(at)) < 0.6 * max(1, size * 0.8)) & (v < 0.92))
    over(cv, one, line)
    # 용마름
    one = like(cv)
    r = max(1.6, 3.2 * size)
    tube(one, smooth([(cx - half * 0.40, ridge + 2.0 * size, r * 0.8), (cx, ridge - 1.0 * size, r), (cx + half * 0.40, ridge + 2.0 * size, r * 0.8)], 6), list(straw[1:]), seed + 7, 1.0)
    a = alpha(one)
    lay(one, np.floor(fbm(x, y, 2, 2, seed + 8, 1) * 2), [frost[1], frost[2]], a & ~np.roll(a, 2, 0) & (fbm(x, y, 5, 3, seed + 9, 1) > 0.30))
    over(cv, one, line)
    return alpha(one) | m


def sign(cv: Cv, cx: float, cy: float, w: float, h: float, deg: float, down: float, seed: int, rows: int = 2, line: str = INK, ramp: Sequence[str] = BOARD, icy: bool = True, back: bool = False) -> None:
    """나무 팻말. 적을 자리에는 물결줄만 있다. down은 판 한가운데에서 말뚝 끝까지의 길이. back이면 뒤집힌 판이라 덧댄 나무만 보인다"""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if down:
        one = like(cv)
        tube(one, [(cx, cy, 1.5), (cx - s * down, cy + c * down, 1.8)], OLD, seed, 0.4)
        over(cv, one, line)
    x, y = mesh(cv.w, cv.h)
    u, v = (x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c
    r = fbm(u + 40, v + 40, 3, 3, seed, 1) - 0.5
    m = (np.abs(u) < w / 2 + r * 1.6) & (np.abs(v) < h / 2 + r * 1.2) & (np.abs(u) + np.abs(v) < (w + h) / 2 - 1.2)
    n = fbm(u + 60, v + 60, 9, 1.5, seed + 1, 2) - 0.5
    one = like(cv)
    lay(one, clean(np.clip(np.floor(3.5 + n * 2.6 - u / w * 1.0 - v / h * 1.2), 0, 5), 1), list(ramp), m)
    lay(one, x * 0, [ramp[1]], m & (v > h / 2 - 1.3))
    if back:
        lay(one, x * 0, [ramp[1]], m & (np.abs(u) < 2.6))
        lay(one, x * 0, [ramp[3]], m & (np.abs(u) < 1.6))
    else:
        for k in range(rows):
            at = (k - (rows - 1) / 2) * (h - 3) / rows + 0.4
            ln = w / 2 - 2.6 - (3 if k == rows - 1 and rows > 1 else 0)
            lay(one, x * 0, [LACQ[0]], m & (np.abs(v - at - np.sin(u * 1.25 + k * 2 + seed) * 1.0) < 0.75) & (u > -w / 2 + 2.4) & (u < ln))
    if icy:
        lay(one, x * 0, [STEEL[4]], m & (v < -h / 2 + 1.5) & (fbm(x, y, 3, 3, seed + 2, 1) > 0.36))
    over(cv, one, line)


# 부리를 벌리고도 울지 못하는 닭. 큰 것과 작은 것
CROW = ([
    ".......cc..............",
    "......cccc.............",
    ".....ccchh.............",
    "bb...hhhhh.............",
    ".bbbhhehhh.......tt....",
    "...bhhhhhh.....ttttttt.",
    ".bbbwhhhhh....tttttttt.",
    "bb..wwhhhhh..ttttt.tttt",
    ".....whhhhhhhtttt...ttt",
    "......hhhhhhhttttt...tt",
    "......hhhhhhhhttt.....t",
    "......hhhhhhhhhtt......",
    "......hhhhhhhhhh.......",
    ".......hhhhhhhh........",
    "........hhhhhh.........",
    "..........ff...........",
    "..........ff...........",
    ".........fff..........."], [
    "....cc......",
    "...cch......",
    "b..hhh......",
    ".bbhhh...tt.",
    "b..hhh..tttt",
    "...hhhhttt.t",
    "...hhhhhtt..",
    "....hhhhh...",
    ".....hhh....",
    "......f....."])


def crow(cv: Cv, x: int, foot: int, big: bool, flip: bool = False, body: str = NIGHT[0], lit: str = SKIN[2], tail: str = NIGHT[0]) -> None:
    """지붕 위의 닭 그림자. 먼동 쪽 가장자리만 살굿빛이다"""
    rows = CROW[0 if big else 1]
    one = Cv(len(rows[0]), len(rows)).grid(0, 0, rows, {"c": RED[1], "h": body, "t": tail, "b": FOX[1], "e": SKIN[2], "w": RED[1], "f": body})
    if flip:
        one = one.flip()
    a = alpha(one)
    lay(one, np.zeros(a.shape), [lit], a & ~np.vstack([np.zeros((1, a.shape[1]), bool), a[:-1]]) & (mesh(one.w, one.h)[0] % 5 > 0) & (mesh(one.w, one.h)[1] > 1))
    paste_in(cv, one, x - one.w // 2, foot - one.h + 1)


PLUMES = {
    "white": [NIGHT[4], IVORY[1], IVORY[2], IVORY[3], WHITE],
    "brown": [LACQ[0], LACQ[1], LACQ[2], LACQ[3], FOX[2]],
    "gold": [DIRT[0], DIRT[2], FOX[2], FOX[3], GLOW],
    "slate": [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]],
}


def hen(cv: Cv, cx: float, foot: float, r: float, kind: str, seed: int, way: int = 1, nod: float = 0.0, line: str = INK, tail: float = 1.0) -> None:
    """홰에 앉아 조는 닭. 깃을 부풀려 공처럼 둥글고 눈은 감았다. way 1이면 왼쪽을 본다"""
    ramp = PLUMES[kind]
    cy = foot - r * 0.92
    one = like(cv)
    # 꼬리
    for k, (dx, dy) in enumerate(((1.45, -0.95), (1.62, -0.55), (1.55, -0.15))):
        tube(one, [(cx + way * r * 0.6, cy, r * 0.42), (cx + way * r * dx * tail, cy + r * dy * tail, r * 0.18)], ramp[:4] if k % 2 else ramp, seed + k, 0.4)
    over(cv, one, line)
    ball(cv, cx, cy, r * 1.12, r * 0.95, ramp, seed + 3, 0.0, 0.5, line)
    hx, hy = cx - way * r * 0.62, cy - r * (0.82 - nod)
    one = like(cv)
    # 볏
    for k in (-1, 0, 1):
        one.oval(round(hx + k * r * 0.26 - 1), round(hy - r * 0.86 - (k == 0)), 3, 4, RED[2]).px(round(hx + k * r * 0.26 - 1), round(hy - r * 0.86 - (k == 0)), RED[3])
    over(cv, one, line)
    ball(cv, hx, hy, r * 0.58, r * 0.56, ramp, seed + 4, 0.7, 0.3, line)
    # 부리와 감은 눈, 볼
    bx = round(hx - way * r * 0.58)
    one = like(cv)
    one.rect(bx - (1 if way > 0 else 0), round(hy) + 1, 2, 2, FOX[2]).px(bx - (1 if way > 0 else -1), round(hy) + 1, FOX[3])
    over(cv, one, line)
    ex = round(hx - way * r * 0.12)
    dark = INK if kind != "slate" else STEEL[4]
    cv.px(ex - 1, round(hy) - 1, dark).px(ex, round(hy), dark).px(ex + 1, round(hy) - 1, dark)
    cv.rect(bx + (1 if way > 0 else -1), round(hy) + 3, 1, 2, RED[2])
    # 날개
    x, y = mesh(cv.w, cv.h)
    q = np.hypot((x - cx - way * r * 0.34) / (r * 0.62), (y - cy - r * 0.10) / (r * 0.46))
    lay(cv, x * 0, [ramp[1]], (q < 1) & (q > 0.74) & (y > cy))
    lay(cv, x * 0, [ramp[4]], (q < 0.9) & (q > 0.60) & (y < cy - r * 0.1))
    for k in (-1, 1):
        cv.rect(round(cx + k * r * 0.3) - 1, round(foot) - 1, 2, 2, FOX[2])


def eggs(cv: Cv, spots: Sequence[tuple[float, float, float]], seed: int) -> None:
    for i, (ax, ay, r) in enumerate(spots):
        ball(cv, ax, ay, r, r * 1.22, [SKIN[1], SKIN[2], SKIN[3], GLOW, WHITE], seed + i, 0.5, 0.15)


def strands(cv: Cv, spots: Sequence[tuple[float, float, float, float]], cols: Sequence[str] = (HAIR[2], PAPER[0], PAPER[1])) -> None:
    """바닥에 흩어진 짚 (x, y, 길이, 기울기)"""
    for i, (a, b, ln, k) in enumerate(spots):
        for q in range(int(ln)):
            cv.px(round(a + q), round(b + q * k), cols[1 + (i + q // 3) % 2])
        if i % 2:
            cv.px(round(a + ln / 2), round(b + ln / 2 * k) + 1, cols[0])


def strawbed(cv: Cv, cx: float, foot: float, rx: float, tall: float, seed: int) -> None:
    """소품 발치에 깔린 짚"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 1.8, 2.0, seed, 2) - 0.5
    d = np.hypot((x - cx) / rx, (y - foot + tall * 0.4) / (tall * 0.6)) + n * 0.7
    paint(cv, 4.0 - (y - foot + tall * 0.6) / tall * 2.0 - (x - cx) / rx * 0.8 + n * 4.0, GOLD, (d < 1) & (y <= foot))


def rime(cv: Cv, seed: int, limit: float = 0.42, cols: Sequence[str] = (STEEL[3], STEEL[4])) -> None:
    """소품의 윗면에 앉은 서리"""
    x, y = mesh(cv.w, cv.h)
    a = alpha(cv)
    up = a & ~np.roll(a, 1, 0)
    lay(cv, np.floor(fbm(x, y, 2, 2, seed, 1) * 2), list(cols), up & (fbm(x, y, 4, 3, seed + 1, 1) > limit) & (y > 1))


# ---------------------------------------------------------------- 타일

def soil(var: int, plain: bool = False) -> Cv:
    """서리가 내린 마당 흙"""
    cv = Cv(T, T).rect(0, 0, T, T, SOIL)
    # 옆 타일로 넘어가는 얼룩은 모든 번호가 같다. 없으면 타일 사이가 비어 줄이 선다
    for x, y, ln in ((20, 3, 8), (18, 13, 9), (21, 20, 6)):
        for k in range(ln):
            cv.px((x + k) % T, y, IVORY[0])
            if 1 < k < ln - 1:
                cv.px((x + k) % T, y + 1, IVORY[0])
    for x, y, i in scatter(31105, var, 5.4, 9, 3, 6 + var % 3):
        # 서리가 덜 앉아 드러난 흙
        ln = 4 + i % 5
        cv.rect(x, y + 1, ln, 1, IVORY[0])
        if i % 3:
            cv.rect(x + i % 4, y, ln - 3, 1, IVORY[0])
        if i % 4 == 0:
            cv.rect(x + 1 + i % 2, y + 2, ln - 3, 1, IVORY[0])
    for x, y, i in scatter(31107, var, 8.0, 5, 2, 2 + var % 2):
        # 흙덩이. 서리 앉은 윗면과 그늘이 붙어 다닌다
        ln = 2 + i % 3
        cv.rect(x, y, ln, 1, STEEL[2]).rect(x + 1, y + 1, ln - 1, 1, NIGHT[3])
    if not plain and var == 4:
        strands(cv, ((13, 6, 4, -0.4), (6, 16, 5, 0.3)), (STEEL[0], ROCK[3], ROCK[4]))
    return cv


def track(cv: Cv, x: int, y: int, way: int, c: str = NIGHT[1], lit: str = STEEL[2]) -> None:
    """닭 발자국. 세 갈래 발가락"""
    rows = (["k...k", "k.k.k", ".kkk.", "..k..", "..k.."], ["..kkk", ".k...", "kkkk.", ".k...", "..kkk"][::1])[way % 2]
    one = Cv(5, 5).grid(0, 0, rows, {"k": c})
    a = alpha(one)
    cv.paste(one, x, y)
    for j in range(5):
        for i in range(5):
            if a[j, i] and (j == 4 or not a[j + 1, i]) and y + j + 1 < cv.h and (j == 4 or not a[min(4, j + 1), i]):
                cv.px(x + i, y + j + 1, lit)


def grains(cv: Cv, spots: Sequence[tuple[int, int]]) -> None:
    """볍씨"""
    for i, (x, y) in enumerate(spots):
        cv.px(x, y, PAPER[3]).px(x + 1, y + (i % 2), PAPER[2]).px(x + 1, y + 1 + (i % 2), STEEL[0])


def extra(var: int) -> Cv:
    cv = soil(6 + var, plain=True)
    if var == 0:
        # 떨어진 깃털. 흰 깃대에 붉은 갈색 깃
        cv.grid(4, 5, [
            "............hh.",
            "..........hmmh.",
            "........hmmwmm.",
            "......hmmmwmmd.",
            "....hmmmmwmmd..",
            "...hmmmwwmmd...",
            "..hmmwwmmd.....",
            "...mwmmmd......",
            "..w.dddd.......",
            ".w.............",
            "w.............."], {"h": FOX[2], "m": LACQ[3], "d": LACQ[1], "w": GLOW})
        cv.dots([(6, 16), (9, 14), (13, 12), (16, 9)], NIGHT[2])
        grains(cv, ((16, 16), (13, 19)))
        return cv
    for x, y, way in ((3, 3, 0), (12, 8, 0), (5, 14, 0)):
        track(cv, x, y, way)
    grains(cv, ((16, 17), (19, 19), (14, 20), (19, 3)))
    return cv


def lane(var: int, plain: bool = False) -> Cv:
    """비질해 둔 흙길에 짚 부스러기. 푸른 마당과 갈리는 따뜻한 갈색"""
    cv = Cv(T, T).rect(0, 0, T, T, HAIR[3])
    for x, y, ln in ((19, 6, 8), (21, 16, 7)):
        for k in range(ln):
            cv.px((x + k) % T, y, ROCK[4])
            if 0 < k < ln - 1:
                cv.px((x + k) % T, y + 1, ROCK[4])
    for x, y, i in scatter(31201, var, 5.6, 9, 3, 6 + var % 2):
        ln = 4 + i % 5
        cv.rect(x, y + 1, ln, 1, ROCK[4]).rect(x + i % 4, y, ln - 3, 1, ROCK[4])
    for x, y, i in scatter(31203, var, 8.0, 4, 2, 2 + var % 2):
        cv.rect(x, y, 2 + i % 2, 1, DIRT[4]).rect(x + 1, y + 1, 2, 1, ROCK[3])
    if not plain:
        for x, y, i in scatter(31205, var, 9.0, 6, 4, 2):
            strands(cv, ((x, y + (2 if i % 2 else 0), 4 + i % 2, -0.4 if i % 2 else 0.4),), (ROCK[3], DIRT[4], PAPER[1]))
    return cv


def lane_edge(mask: int) -> Cv:
    """길의 가장자리. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽이 마당과 맞닿는다. 맞닿는 데마다 서리가 두껍다"""
    cv, top_ = soil(mask % 6, plain=True), lane(mask % 4, plain=True)
    x, y = mesh(T, T)
    near = np.full(x.shape, 99.0)
    for bit, d, along in ((1, y, x), (2, T - 1 - x, y), (4, T - 1 - y, x), (8, x, y)):
        if mask & bit:
            t = 2 * math.pi * along / T
            near = np.minimum(near, d - 3.2 - np.round(np.sin(t + bit) * 0.9 + np.sin(t * 3 + bit * 2) * 0.7))
    for bits, (cx, cy) in ((3, (16, 7)), (6, (16, 16)), (12, (7, 16)), (9, (7, 7))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 4.6 - np.hypot(x - cx, y - cy)), near)
    on = near >= 0
    lay(cv, ((x * 5 + y * 3 + mask) % 13 < 2) * 1.0, [STEEL[2], STEEL[3]], ~on & (near >= -1.4) & (fbm(x, y, 3, 3, 31210 + mask, 1) > 0.40))
    cv.paste(Image.fromarray(np.where(on[:, :, None], np.array(top_.im), 0).astype(np.uint8), "RGBA"), 0, 0)
    lay(cv, x * 0, [ROCK[3]], on & (near < 1) & ((x + y * 2) % 5 < 4))
    return cv


def wall_top(var: int) -> Cv:
    """위에서 내려다본 초가지붕. 그늘진 짚올 위에 서리가 앉았다"""
    cv = Cv(T, T).rect(0, 0, T, T, HAIR[0])

    def straw(a: float, b: int, ln: int, lean: float, c: str, tip: str | None = None) -> None:
        """올 한 가닥. 타일 끝을 넘으면 반대쪽으로 이어진다"""
        for k in range(ln):
            cv.px(round(a + k * lean) % T, (b + k) % T, tip if tip and k < 2 else c)

    # 끝에 걸치는 올은 두 번호가 같다. 눈에 띄면 24px마다 되풀이돼 보이므로 바탕과 가까운 빛깔만 쓴다
    for a, b, ln, lean in ((22, 2, 7, 0.4), (0, 12, 6, -0.4), (5, 20, 7, 0.3), (12, 21, 6, -0.3), (18, 20, 7, 0.4), (23, 17, 6, 0.3)):
        straw(a, b, ln, lean, HAIR[1])
    # 짧은 올을 촘촘히 흩는다. 몇 올에만 끝에 서리가 앉는다. 줌으로 뭉치면 같은 꼴이 줄지어 보인다
    for a, b, i in scatter(31402, var, 2.7, 4, 5, 34, 0.8):
        lean = (0.3, -0.3, 0.0, 0.5, -0.2)[i % 5]
        c = (HAIR[1], NIGHT[1], ROCK[0], HAIR[1], NIGHT[2], NIGHT[1], HAIR[1])[i % 7]
        straw(a + (2 if lean < 0 else 0), b, 3 + i % 3, lean, c, (NIGHT[3], NIGHT[2])[i % 2] if i % 5 == 0 else None)
    return cv


# 울타리의 싸리 가지. 굵기의 합이 24라 어느 번호와도 이어진다
RODS = (2, 3, 2, 2, 1, 3, 2, 3, 2, 1, 3)
SLEEPER = [".cc...", ".hhh..", "bheh..", ".hhhh.", "hhhhhh", "hhhhhh", "hhhhhh", ".hhhh."]


def wall_column(var: int) -> tuple[Cv, Cv]:
    """처마 밑의 싸리 울타리 두 칸(24x48). 가로로 엮은 새끼는 어느 번호나 같은 높이에서 만난다"""
    h = T * 2
    cv = Cv(T, h).rect(0, 0, T, h, LACQ[0])
    x, y = mesh(T, h)
    r = rng(31500)
    own = np.repeat(np.arange(len(RODS)), RODS)
    start = np.concatenate([[0], np.cumsum(RODS)[:-1]])
    tone = r.random(len(RODS)) * 1.8
    low_ = r.integers(41, 45, len(RODS))
    # 가지마다 조금씩 휘어 나란한 막대로 보이지 않게 한다
    sway = np.round(np.sin(y * 0.17 + 0.6) * 1.1 + np.sin(y * 0.41) * 0.5).astype(int)
    q = (x.astype(int) + sway) % T
    k, at = own[q], (q - start[own[q]])
    n = fbm(k * 9.0 + 3, y, 1, 5, 31501, 2) - 0.5
    lev = 2.2 + tone[k] - at * 0.95 + n * 2.4 - (y < 13) * 1.4 - np.clip((y - 34) / 12, 0, 1) * 0.6
    gone = (k == (4, 9, 4)[var]) & (y > 24)
    lay(cv, np.clip(np.floor(lev), 0, 5), TWIG, (y < low_[k]) & ~gone)
    # 가로로 엮은 새끼. 위아래로 번갈아 넘나든다
    for y0 in (18, 34):
        for i in range(T):
            up = (i // 3) % 2
            cv.px(i, y0 + up, PAPER[2] if (i % 3 == 0) else PAPER[1]).px(i, y0 + 1 + up, PAPER[0]).px(i, y0 + 2 + up, HAIR[0])
            if i % 8 in (2, 3):
                cv.px(i, y0 - 1 + up, STEEL[4])
    # 처마에서 늘어진 짚과 서리
    r = rng(31510, var)
    lip = np.interp(np.arange(T), np.linspace(0, T, 9), [6] + [int(a) for a in r.integers(5, 8, 7)] + [6]) + np.arange(T) * 7 % 3 * 0.9
    lip = np.round(lip).astype(int)
    lay(cv, x * 0, [HAIR[0]], (y >= lip) & (y < lip + 3))
    m = fbm(x + 30, y, 1.3, 7, 31511 + var, 1) - 0.5
    lay(cv, np.clip(np.floor(4.2 + m * 4 - (y > lip - 2) * 1.2), 1, 6), STRAW, y < lip)
    lay(cv, np.floor(1.6 + m * 2.2), FROST[:3], (y < 2 + m * 4) & (y < lip))
    # 발치의 언 흙과 짚
    foot = np.round(44 + np.sin(2 * math.pi * (x + 0.5) / T + 1) * 0.8)
    lay(cv, x * 0, [NIGHT[1]], (y >= foot - 1) & (y < foot))
    lay(cv, x * 0, [SOIL], y >= foot)
    lay(cv, x * 0, [STEEL[3]], (y == foot) & ((x * 5 + var) % 7 < 4))
    strands(cv, (((3, 45, 6, 0), (14, 44, 5, 0.2)), ((9, 45, 7, 0.1),), ((1, 44, 5, 0.2), (15, 45, 6, -0.1)))[var], (HAIR[1], PAPER[0], PAPER[1]))
    # 볼거리는 위 칸에서 끝낸다. 아래 칸에는 아무 번호나 온다
    if var == 1:
        # 닭장의 창. 등불을 등지고 홰에 앉은 닭 셋
        one = Cv(T, h).rect(1, 7, 22, 17, DIRT[1]).rect(1, 7, 22, 1, DIRT[3]).rect(1, 7, 1, 17, DIRT[2])
        over(cv, one, HAIR[0])
        lay(cv, np.floor(2.9 - np.hypot((x - 12) / 8, (y - 13) / 6)), [FOX[1], FOX[2], FOX[3]], (x >= 3) & (x < 21) & (y >= 9) & (y < 22))
        cv.rect(3, 20, 18, 1, HAIR[0])
        for a in (3, 9, 15):
            cv.grid(a, 12 - (a == 9), SLEEPER, {"c": RED[2], "h": HAIR[0], "b": LACQ[1], "e": FOX[3]})
        cv.rect(1, 22, 22, 2, DIRT[1]).rect(1, 22, 22, 1, DIRT[3]).rect(21, 8, 2, 15, DIRT[0])
        cv.dots([(2, 7), (3, 7), (9, 7), (10, 7), (11, 7), (18, 7)], STEEL[4])
    elif var == 2:
        # 알 하나가 놓인 짚 둥지
        one = Cv(T, h).rect(2, 8, 20, 15, DIRT[1]).rect(2, 8, 20, 1, DIRT[3]).rect(2, 8, 1, 15, DIRT[2])
        over(cv, one, HAIR[0])
        cv.rect(4, 10, 16, 11, HAIR[0]).rect(4, 10, 16, 2, INK)
        one = Cv(T, h)
        one.oval(9, 11, 7, 9, IVORY[3]).oval(9, 12, 4, 5, WHITE).rect(11, 18, 4, 1, IVORY[2]).px(15, 15, IVORY[2]).px(15, 16, IVORY[2])
        cv.paste(one, 0, 0)
        d = np.hypot((x - 12) / 8.6, (y - 20.5) / 4.2)
        s = fbm(x, y, 1.4, 1.6, 31520, 1) - 0.5
        lay(cv, np.clip(np.floor(4.2 + s * 5 - (y - 18) * 0.5), 1, 6), GOLD, (d < 1) & (y > 17 + s * 2) & (y < 23))
        cv.rect(2, 22, 20, 2, DIRT[1]).rect(2, 22, 20, 1, DIRT[3])
        cv.dots([(4, 8), (5, 8), (6, 8), (13, 8), (19, 8), (20, 8)], STEEL[4])
    up_, dn_ = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn_.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn_


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": soil(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": lane(i) for i in range(4)} | {f"edge{i}": lane_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

def post(cv: Cv, x0: float, y0: float, x1: float, y1: float, r: float, seed: int, ramp: Sequence[str] = OLD, line: str = INK) -> None:
    one = like(cv)
    tube(one, [(x0, y0, r), (x1, y1, r * 1.1)], list(ramp), seed, 0.6)
    over(cv, one, line)


def coop() -> Cv:
    """다리 위에 올린 닭장. 살창 안에서 암탉이 졸고, 앞에 오르내리는 널이 걸렸다"""
    cv = Cv(56, 54)
    strawbed(cv, 28, 52, 26, 6, 31600)
    for px in (9, 46):
        post(cv, px, 38, px - (1 if px < 20 else -1), 51, 2.0, 31601 + px, WOOD)
    # 몸통
    plankpoly(cv, [(6, 18), (49, 18), (49, 42), (6, 42)], WOOD, 31603, 0.2)
    one = like(cv)
    one.rect(10, 21, 26, 17, HAIR[0])
    over(cv, one)
    x, y = mesh(cv.w, cv.h)
    lay(cv, clean(np.clip(np.floor(3.2 - np.hypot((x - 23) / 8, (y - 28) / 6)), 0, 2), 1), [HAIR[0], LACQ[1], FOX[0]], (x >= 10) & (x < 36) & (y >= 21) & (y < 38))
    hen(cv, 26, 38, 7.0, "white", 31605, 1, 0.15)
    # 살창. 닭 얼굴이 가려지지 않게 성기게 세운다
    for px in (11, 15, 28, 33):
        cv.rect(px, 21, 2, 17, DIRT[3]).rect(px, 21, 1, 17, DIRT[4]).rect(px + 2, 21, 1, 17, HAIR[0])
    cv.rect(10, 36, 26, 2, DIRT[2]).rect(10, 36, 26, 1, DIRT[4])
    # 드나드는 문과 널
    one = like(cv)
    one.rect(39, 24, 8, 17, HAIR[0]).rect(40, 25, 6, 2, LACQ[0])
    over(cv, one, DIRT[4])
    one = like(cv)
    one.poly([(39, 40), (47, 40), (53, 51), (43, 51)], DIRT[3])
    for k in range(3):
        one.line([(41 + k * 1, 42 + k * 3), (48 + k * 2, 42 + k * 3)], DIRT[1])
    one.line([(39, 40), (43, 51)], DIRT[5])
    over(cv, one)
    thatch(cv, 28, 6, 18, 26, 31610, rime=-0.05, net=HAIR[2], size=0.8)
    return ink(cv)


def perch() -> Cv:
    """닭 셋이 조는 횃대. 둘은 붙어 앉고 하나는 아래 홰에서 존다"""
    cv = Cv(56, 56)
    for px, lean in ((8, -2), (47, 2)):
        post(cv, px, 10, px + lean, 53, 2.2, 31620 + px, WOOD)
        ball(cv, px + lean, 52, 5, 2.8, [ROCK[1], ROCK[3], ROCK[4], STEEL[4]], 31624 + px)
    post(cv, 3, 26, 53, 25, 1.8, 31626, WOOD)
    post(cv, 4, 45, 52, 44, 1.8, 31627, WOOD)
    hen(cv, 38, 25, 8.2, "brown", 31632, -1, 0.12, tail=0.5)
    hen(cv, 19, 25, 8.4, "white", 31630, 1, 0.3)
    hen(cv, 29, 44, 7.6, "gold", 31634, -1, 0.2)
    for px, yy in ((8, 25), (47, 25), (7, 44), (48, 44)):
        braid(cv, [(px - 3, yy - 2), (px + 3, yy + 2)], 1.2, twist=4)
    return ink(cv)


def nest() -> Cv:
    """알 셋이 든 짚 둥지"""
    cv = Cv(36, 28)
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 1.6, 1.8, 31640, 2) - 0.5
    d = np.hypot((x - 18) / 15.5, (y - 14) / 6.4) + n * 0.25
    paint(cv, 2.2 + n * 5, GOLD, d < 1)
    lay(cv, x * 0, [HAIR[0]], np.hypot((x - 18) / 11, (y - 14) / 4) < 1)
    eggs(cv, ((11, 11.5, 4.2), (25, 11.5, 4.2), (18, 10.5, 4.8)), 31642)
    # 앞 테. 짚올이 가로로 휘감긴다
    v = (y - 13 - np.sqrt(np.clip(1 - ((x - 18) / 16) ** 2, 0, 1)) * 3.6) / 8.5
    m = (np.abs(x - 18) < 16 - np.clip(v, 0, 1) * 4 + n * 2) & (v > -0.02 + n * 0.3) & (v < 1)
    paint(cv, 3.4 - (x - 18) / 16 * 0.8 - v * 1.6, GOLD, m)
    m = alpha(cv) & (v > 0.0) & (v < 0.98)
    r = rng(31646)
    for _ in range(34):
        # 엇갈려 감긴 올. 밝은 올 밑에 그늘이 붙는다
        a, b, ln, lean = float(r.uniform(2, 28)), float(r.uniform(15, 25)), int(r.integers(4, 9)), float(r.uniform(-0.55, 0.55))
        c = int(r.integers(3, 7)) - (a > 20)
        for k in range(ln):
            px, py = round(a + k), round(b + k * lean + ((a + k - 18) / 16) ** 2 * -3)
            if 0 <= px < cv.w and 0 <= py < cv.h - 1 and m[py, px]:
                cv.px(px, py, GOLD[c])
                if m[py + 1, px]:
                    cv.px(px, py + 1, GOLD[max(0, c - 3)])
    strands(cv, ((1, 21, 5, 0.6), (31, 20, 4, -0.7), (3, 14, 4, -0.8), (29, 13, 5, -0.5)), GOLD[3:])
    return ink(cv)


def trough() -> Cv:
    """모이통과 살얼음 낀 물그릇"""
    cv = Cv(46, 28)
    for px in (6, 26):
        post(cv, px, 18, px - 2, 26, 1.6, 31650, WOOD)
        post(cv, px + 2, 18, px + 4, 26, 1.6, 31651, WOOD)
    one = like(cv)
    one.poly([(2, 9), (32, 9), (30, 14), (4, 14)], HAIR[0])
    over(cv, one)
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 1.3, 1.3, 31652, 1) - 0.5
    heap = 9 - 5 * np.sin(np.clip((x - 4) / 27, 0, 1) * math.pi) ** 0.7 + n * 1.4
    paint(cv, 4.6 - (x - 16) / 18 + n * 5 - (y - heap) * 0.2, GOLD, (x >= 4) & (x <= 30) & (y >= heap) & (y < 14))
    for a, b, i in scatter(31654, 0, 2.6, 1, 1, 40, 1.0):
        # 낟알. 알마다 밝은 점과 그늘
        px, py = 4 + a, 3 + b % 11
        if alpha(cv)[py, px] and heap[py, px] + 1 < py < 11:
            cv.px(px, py, PAPER[3] if i % 3 else FOX[3]).px(px, py + 1, DIRT[2])
    plankpoly(cv, [(1, 11), (33, 11), (30, 21), (4, 21)], WOOD, 31653, 0.4)
    cv.rect(3, 11, 29, 1, DIRT[5])
    cv.dots([(4, 11), (5, 11), (13, 11), (14, 11), (15, 11), (27, 11)], STEEL[4])
    drum_shape(cv, 38, 17, 26, 6.6, 4.6, CLAY, 31655, 0.4)
    one = like(cv)
    one.oval(31, 13, 15, 7, SKIN[2]).oval(33, 14, 11, 5, BLUE[2]).rect(34, 15, 5, 1, STEEL[4]).rect(39, 17, 4, 1, BLUE[4]).px(41, 15, WHITE)
    over(cv, one)
    return ink(cv)


def gong_disc(cv: Cv, cx: float, cy: float, r: float, seed: int, line: str = INK) -> None:
    """징. 두꺼운 테와 볼록한 가운데"""
    x, y = mesh(cv.w, cv.h)
    metal = [LACQ[1], BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
    d = np.hypot((x - cx - 1.4) / r, (y - cy - 1) / r)
    paint(cv, x * 0 + 0.6, metal[:2], d < 1, line)
    d, lit = np.hypot(x - cx, y - cy) / r, ((x - cx) + (y - cy)) / r
    n = fbm(x, y, 5, 2, seed, 2) - 0.5
    lev = np.where(d > 0.84, 4.4 - lit * 1.3, np.where(d > 0.74, 1.6 + lit * 0.8, 3.1 - lit * 0.7 + n * 1.6))
    lev = np.where(d < 0.34, 4.2 - lit * 3.0, np.where(d < 0.42, 2.0 + lit * 1.6, lev))
    paint(cv, lev, metal, d < 1, line)


def gong() -> Cv:
    """붉은 틀에 매단 징. 새벽을 대신 알리려고 내다 걸었다"""
    cv = Cv(44, 54)
    red = [LACQ[0], RED[0], RED[1], RED[2], RED[3]]
    for px in (6, 37):
        post(cv, px, 9, px, 50, 2.2, 31660 + px, red)
        one = like(cv)
        one.poly([(px - 5, 52), (px + 5, 52), (px + 3, 47), (px - 3, 47)], LACQ[1]).line([(px - 3, 47), (px + 3, 47)], LACQ[3])
        over(cv, one)
    one = like(cv)
    one.poly([(1, 5), (42, 5), (39, 11), (4, 11)], RED[1]).rect(2, 5, 40, 2, RED[2]).rect(4, 10, 36, 1, RED[0])
    over(cv, one)
    for px in (2, 41):
        cv.rect(px - 1, 5, 2, 4, BRASS[2]).px(px - 1, 5, BRASS[3])
    cv.dots([(6, 5), (7, 5), (8, 5), (18, 5), (19, 5), (30, 5), (31, 5), (32, 5)], STEEL[4])
    for px in (15, 28):
        braid(cv, [(px, 10), (px + (1 if px < 20 else -1), 18)], 1.2, twist=4)
    gong_disc(cv, 21, 29, 12.5, 31665)
    # 틀에 걸어 둔 징채
    one = like(cv)
    one.line([(39, 24), (33, 42)], DIRT[4], 2)
    over(cv, one)
    ball(cv, 32, 44, 3.6, 4.0, [RED[0], RED[1], RED[2], RED[3]], 31666)
    return ink(cv)


def ladder() -> Cv:
    """지붕에 걸친 사다리와 짚단"""
    cv = Cv(48, 68)
    # 흙벽 모퉁이와 지붕
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 5, 4, 31670, 2) - 0.5
    paint(cv, 2.6 - (x - 24) / 24 + n * 1.8 - (y < 30) * 1.2, [HAIR[1], ROCK[2], ROCK[3], ROCK[4]], (x >= 10) & (x <= 42) & (y > 18) & (y < 64))
    for px in (11, 41):
        post(cv, px, 20, px, 63, 1.8, 31671 + px, WOOD)
    one = like(cv)
    one.rect(8, 61, 37, 5, ROCK[3]).rect(8, 61, 37, 1, STEEL[4]).rect(8, 64, 37, 2, ROCK[2])
    over(cv, one)
    thatch(cv, 25, 7, 20, 22, 31674, rime=0.0, net=HAIR[2], size=0.85)
    # 사다리
    for a, b in (((15, 12), (5, 65)), ((28, 12), (20, 65))):
        one = like(cv)
        tube(one, [(*a, 1.5), (*b, 1.7)], BOARD[1:], 31675, 0.3)
        over(cv, one)
    for k in range(7):
        t = 0.06 + k * 0.145
        ya = round(12 + 53 * t)
        one = like(cv)
        one.line([(round(14 - 10 * t), ya), (round(29 - 8 * t), ya)], DIRT[4], 2).line([(round(14 - 10 * t), ya + 1), (round(29 - 8 * t), ya + 1)], DIRT[2])
        over(cv, one)
        if k % 2 == 0:
            cv.rect(round(17 - 9 * t), ya, 3, 1, STEEL[4])
    # 짚단. 허리를 묶었다
    v = (y - 40) / 26
    half = 4.0 + 10.5 * np.abs(v - 0.42) ** 0.95 * (1.25 - 0.25 * (v > 0.42))
    s = (x - 35) / half
    m2 = fbm((x - 35) / (0.6 + np.abs(v - 0.42)) + 50, y, 1.3, 9, 31678, 1) - 0.5
    tip = 40 + fbm(x + 9, x * 0, 1.3, 9, 31679, 1) * 5
    paint(cv, 4.8 - s * 1.5 + m2 * 4.0, GOLD, (np.abs(s) < 1) & (y > tip) & (v < 1))
    braid(cv, [(30, 51), (40, 51)], 1.3, twist=4)
    return ink(cv)


def lamp(k: int) -> Cv:
    """꺼져 가는 호롱. 밤새 켜 두어 심지가 다 탔다. 두 장의 불꽃 키가 크게 다르다"""
    cv = Cv(26, 50)
    x, y = mesh(cv.w, cv.h)
    # 나무 등잔대
    one = like(cv)
    one.poly([(3, 48), (22, 48), (19, 43), (6, 43)], DIRT[1]).line([(6, 43), (19, 43)], DIRT[4]).rect(4, 47, 18, 1, DIRT[0])
    over(cv, one)
    post(cv, 12.5, 26, 12.5, 43, 1.8, 31680, WOOD)
    one = like(cv)
    one.rect(4, 25, 18, 3, DIRT[3]).rect(4, 25, 18, 1, DIRT[5]).rect(4, 27, 18, 1, DIRT[1])
    over(cv, one)
    # 흰 사기 호롱
    ball(cv, 12.5, 20.5, 6.6, 4.8, [NIGHT[4], IVORY[1], IVORY[2], IVORY[3], WHITE], 31682, 0.3, 0.2)
    cv.rect(8, 21, 9, 1, BLUE[2]).px(10, 20, BLUE[2]).px(14, 20, BLUE[2])
    one = like(cv)
    one.rect(10, 14, 5, 3, IVORY[2]).rect(10, 14, 5, 1, WHITE).rect(12, 12, 1, 2, HAIR[1])
    over(cv, one)
    # 불꽃
    tall, wide = (10.5, 3.6) if k == 0 else (6.0, 2.6)
    v = (13 - y) / tall
    sway = np.sin(v * 2.6 + k * 2) * 1.0
    q = np.abs(x - 12.4 - sway) / np.maximum(wide * np.clip(1 - v, 0, 1) ** 0.7 * (0.75 + 0.6 * np.clip(v, 0, 0.4)), 0.3)
    one = like(cv)
    lay(one, clean(np.clip(np.floor(3.9 - q * 1.7 - v * 1.6), 0, 3), 1), [FIRE[1], FIRE[2], FIRE[3], FIRE[4]], (v >= 0) & (v <= 1) & (q <= 1))
    over(cv, one, FIRE[0])
    ink(cv)
    # 불티와 그을음. 외곽선을 두르지 않는다
    if k:
        for a, b in ((13, 5), (14, 4), (13, 3), (12, 2)):
            cv.px(a, b, STEEL[2])
        cv.px(17, 8, FIRE[2])
    else:
        cv.px(7, 5, FIRE[3]).px(18, 3, FIRE[2])
    return cv


def seat() -> Cv:
    """왕의 자리: 가장 높은 지붕의 용마루에 세운 홰. 둘레에 나무 팻말이 빼곡하다. 왕이 가운데 아래를 가리므로 볼 것은 위와 양옆에 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    # 지붕 뒤에 꽂힌 팻말
    for cx, cy, bw, bh, deg, seed, rows in ((19, 71, 27, 18, -14, 1, 2), (56, 64, 24, 16, 6, 2, 2), (104, 66, 24, 16, -5, 3, 2), (141, 64, 27, 18, 13, 4, 2)):
        sign(cv, cx, cy, bw, bh, deg, 52, 31700 + seed, rows)
    # 홰를 받친 기둥. 위가 벌어진 갈래 나무
    for px, way in ((34, 1), (126, -1)):
        post(cv, px, 18, px + way * 6, 112, 3.0, 31710 + px, WOOD)
        post(cv, px + way * 1, 36, px - way * 9, 16, 1.8, 31712 + px, WOOD)
    thatch(cv, 80, 90, 137, 78, 31720, rime=0.12, net=HAIR[2], size=1.5)
    # 가장 높은 홰. 왕이 늘 앉던 가운데는 닳아 반들거린다
    post(cv, 12, 27, 148, 27, 3.4, 31722, WOOD)
    cv.rect(62, 25, 36, 1, DIRT[5]).rect(66, 26, 28, 1, DIRT[4])
    post(cv, 24, 46, 136, 46, 2.4, 31723, WOOD)
    for px in (35, 125):
        for d in (-3, 1):
            braid(cv, [(px - 6, 25 + d * 1.4), (px + 6, 30 + d * 1.4)], 1.6, twist=4)
        braid(cv, [(px - 5, 44), (px + 5, 48)], 1.5, twist=4)
    # 홰에 넌 흰 수건. 가운데에 두면 왕의 볏 뒤에서 흰 얼룩이 된다
    a = 133
    one = like(cv)
    one.poly([(a + 1, 23), (a + 14, 23), (a + 15, 44), (a + 10, 42), (a + 3, 45), (a, 41)], IVORY[3])
    one.poly([(a + 1, 23), (a + 5, 23), (a + 4, 44), (a, 41)], WHITE).line([(a + 10, 27), (a + 10, 41)], IVORY[2]).line([(a + 14, 24), (a + 15, 43)], NIGHT[4]).rect(a + 1, 36, 14, 1, BLUE[2]).rect(a + 1, 38, 14, 1, BLUE[2])
    over(cv, one)
    # 홰 끝에 매단 등. 이 자리의 빛. 왕이 서도 보이는 왼쪽 끝에 건다
    a = 11
    one = like(cv)
    one.rect(a + 6, 29, 2, 6, HAIR[0])
    cv.paste(one, 0, 0)
    one = like(cv)
    one.poly([(a, 39), (a + 13, 39), (a + 10, 35), (a + 3, 35)], DIRT[2]).line([(a + 3, 35), (a + 10, 35)], DIRT[5]).rect(a, 40, 14, 15, FIRE[3]).rect(a, 54, 14, 2, DIRT[2])
    x, y = mesh(w, h)
    lay(one, np.floor(np.hypot((x - a - 6.5) / 4.5, (y - 48) / 6)), [FIRE[4], FIRE[3], FIRE[2]], (x >= a) & (x < a + 14) & (y >= 40) & (y < 54))
    one.rect(a, 40, 1, 14, DIRT[2]).rect(a + 13, 40, 1, 14, DIRT[1]).rect(a + 6, 40, 1, 14, FOX[1]).rect(a, 47, 14, 1, FOX[1])
    over(cv, one)
    # 앞에 꽂힌 팻말. 자리마다 크기와 기울기가 다르다
    for cx, cy, bw, bh, deg, down, seed, rows in ((14, 96, 24, 17, 8, 30, 11, 2), (147, 97, 23, 17, -9, 30, 12, 2), (36, 112, 27, 18, -7, 26, 13, 2), (124, 113, 27, 18, 6, 26, 14, 2), (13, 125, 22, 15, -10, 20, 15, 2), (146, 126, 24, 15, 11, 19, 16, 2)):
        # 오래된 것은 나무가 바랬다
        sign(cv, cx, cy, bw, bh, deg, down, 31740 + seed, rows, ramp=FADED if seed in (11, 14) else BOARD)
    # 홰에 걸린 꼬리깃
    for cx, way in ((55, 1), (49, -1)):
        one = like(cv)
        tube(one, smooth([(cx - 1, 29, 0.8), (cx + way * 2, 36, 2.2), (cx + way * 6, 43, 0.8)]), [TEAL[0], TEAL[1], TEAL[2], TEAL[3]], 31755 + cx, 0.3)
        over(cv, one)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"coop": coop(), "perch": perch(), "nest": nest(), "trough": trough(), "gong": gong(), "ladder": ladder(), "lamp0": lamp(0), "lamp1": lamp(1), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

DAWN = (214, 88)


def sky(cv: Cv) -> None:
    """동트기 직전의 하늘. 위는 짙은 쪽빛이고 지평선 가까이만 살굿빛이다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 80, 5, 32001, 3) - 0.5
    v = y + n * 15 - (np.abs(x - DAWN[0]) / 240) ** 2 * 11
    cuts = (18, 32, 43, 50, 56, 63, 70)
    lev = np.where(y < 4, 0, sum((v > c) * 1.0 for c in cuts))
    lay(cv, clean(lev, 2), [BLUE[0], BLUE[1], BLUE[2], BLUE[3], BLUE[4], GLOW, FOX[3], FOX[2]], y < 112)
    # 새벽 구름. 아랫배에만 빛이 든다
    a = fbm(x, y, 46, 3.2, 32003, 3) - np.abs(y - 48) / 90
    m = clean((a > 0.52) + 0.0, 2) > 0
    under = m & ~np.roll(m, -1, 0)
    lay(cv, (y > 40) * 1.0, [BLUE[0], BLUE[1]], m & (y > 20) & (y < 60))
    lay(cv, x * 0, [SKIN[2]], under & (y > 36) & (y < 60))
    r = rng(32005)
    for _ in range(34):
        sx, sy = int(r.integers(4, BW - 4)), int(r.integers(6, 40))
        cv.px(sx, sy, STEEL[4] if sy < 24 else NIGHT[4])
    # 샛별
    for sx, sy in ((322, 20),):
        cv.rect(sx - 2, sy, 5, 1, STEEL[4]).rect(sx, sy - 2, 1, 5, STEEL[4]).px(sx, sy, WHITE)


# 웅크린 닭을 닮은 산의 등줄기. 부리는 왼쪽 벼랑, 볏은 둥근 네 봉우리, 꼬리는 오른쪽 능선이다
ROOSTER = [(96, 84), (110, 79), (121, 74), (128, 69), (127, 65), (129, 59), (125, 56), (114, 56), (110, 53), (118, 49), (128, 46), (131, 43), (131, 39), (130, 33), (132, 29), (136, 28), (139, 32), (140, 25), (143, 21), (148, 21),
           (150, 28), (153, 23), (158, 22), (161, 27), (160, 33), (164, 32), (167, 35), (165, 42), (169, 49), (177, 58), (188, 63), (200, 63), (210, 57), (217, 46), (223, 34), (231, 25), (241, 19), (251, 20), (244, 25), (255, 26), (264, 34), (255, 33), (263, 42), (268, 53), (260, 48), (266, 61), (282, 71), (300, 78), (320, 84)]


def mountains(cv: Cv) -> None:
    x, y = mesh(BW, BH)
    # 먼 능선
    ridge = 82 - (fbm(x, x * 0, 54, 9, 32010, 3) - 0.4) * 24
    lay(cv, (y > ridge + 5) * 1.0, [NIGHT[3], NIGHT[2]], (y >= ridge) & (y < 112))
    lay(cv, x * 0, [FIRE[4]], (y >= ridge - 1) & (y < ridge) & (np.abs(x - DAWN[0]) < 200))
    # 닭 모양의 산
    one = Cv(BW, BH)
    one.poly(ROOSTER + [(336, 112), (96, 112)], WHITE)
    m = alpha(one)
    n = fbm(x + y * 0.7, y, 13, 9, 32012, 3) - 0.5
    lev = 1.1 + n * 3.0 - (y - 40) / 90 + np.clip((y - 78) / 14, 0, 1) * 1.8
    lay(cv, clean(np.clip(np.floor(lev), 0, 2), 3), [NIGHT[1], NIGHT[2], NIGHT[3]], m)
    # 볏은 먼저 물든 봉우리, 턱볏은 그 빛을 받은 벼랑이다. 붉은 기가 없으면 왕관 쓴 짐승으로 보인다
    comb = m & (y < 39 + np.abs(x - 148) * 0.10) & (x > 128) & (x < 168)
    lay(cv, clean(np.clip(np.floor(1.9 + n * 2.4 - (y - 26) / 14), 0, 2), 2), [PURPLE[0], RED[0], ROSE[0]], comb)
    lay(cv, x * 0, [RED[0]], m & (np.hypot((x - 129) / 3.6, (y - 62) / 5.6) < 1))
    up = m & ~np.roll(m, 1, 0)
    right = m & ~np.roll(m, -1, 1)
    lay(cv, (y < 60) * 1.0, [FIRE[4], FOX[3]], up | (right & (y < 70)))
    lay(cv, x * 0, [SKIN[1]], m & np.roll(up, 1, 0) & (fbm(x, y, 5, 3, 32013, 1) > 0.36))
    # 꼬리깃과 날개처럼 흐르는 골
    for pts in ([(216, 62), (224, 46), (234, 34), (244, 29)], [(224, 66), (234, 50), (244, 41), (252, 38)], [(166, 74), (176, 80), (190, 81), (204, 76)]):
        line = [(round(a), round(b)) for a, b in curve(pts, 8)]
        cv.line(line, NIGHT[4]).line([(a, b + 1) for a, b in line], NIGHT[1])
    # 감은 눈처럼 보이는 골짜기의 눈밭
    cv.line([(139, 45), (142, 48), (147, 48), (150, 45)], GLOW).line([(140, 47), (142, 49), (147, 49), (149, 47)], SKIN[1])
    # 앞의 낮은 산
    low = 88 - (fbm(x, x * 0, 40, 9, 32015, 3) - 0.4) * 20 - (np.abs(x - 240) / 240) ** 2 * 12
    lay(cv, clean(np.clip(np.floor(1.0 + (fbm(x, y, 12, 5, 32016, 2) - 0.5) * 2.4), 0, 1), 2), [BLUE[0], NIGHT[1]], (y >= low) & (y < 114))
    lay(cv, x * 0, [NIGHT[3]], (y >= low) & (y < low + 1))


FAR = [NIGHT[0], NIGHT[1], NIGHT[2], STEEL[0], STEEL[1], HAIR[3]]
FAR_ICE = [NIGHT[3], NIGHT[4], STEEL[3], STEEL[4]]


def smoke(cv: Cv, x: float, y: float, tall: float, seed: int, lean: float = 0.5) -> None:
    """굴뚝 연기. 바람이 없어 곧게 오르다 위에서 눕는다"""
    r = rng(seed)
    blobs = []
    for k in range(int(tall / 3.2)):
        t = k * 3.2 / tall
        blobs.append((x + lean * tall * t ** 2.2 + float(r.uniform(-1.2, 1.2)), y - k * 3.2 * (1 - 0.25 * t), 1.3 + 2.6 * t))
    cloud(cv, blobs[::-1], y + 2, seed, (NIGHT[3], NIGHT[4], NIGHT[4], STEEL[3]))


def cottage(cv: Cv, cx: int, foot: int, half: int, seed: int, near: bool = False, lit: int = -1, pipe: int = 0) -> int:
    """먼 초가. 돌려주는 값은 용마루의 높이"""
    line = NIGHT[0] if not near else INK
    wall, hall = round(half * 0.78), round(half * 0.42)
    eave, ridge = foot - hall, foot - hall - round(half * 0.56)
    x, y = mesh(cv.w, cv.h)
    if pipe:
        one = like(cv).rect(cx + pipe - 1, ridge - 1, 4, eave - ridge, HAIR[1]).rect(cx + pipe - 1, ridge - 1, 1, eave - ridge, HAIR[3]).rect(cx + pipe - 2, ridge - 2, 6, 2, HAIR[2])
        smoke(cv, cx + pipe + 1, ridge - 3, 34 + half * 0.3, seed + 40, 0.35)
        over(cv, one, line)
    one = like(cv)
    n = fbm(x, y, 5, 3, seed, 2) - 0.5
    lay(one, np.clip(np.floor(1.9 - (x - cx) / wall * 0.7 - (y < eave + 4) * 1.0 + n), 0, 2), [HAIR[0], HAIR[1], HAIR[2]] if near else [NIGHT[0], NIGHT[1], NIGHT[2]], (np.abs(x - cx) <= wall) & (y >= eave - 2) & (y <= foot))
    for t in (-1, -0.33, 0.33, 1):
        one.rect(round(cx + wall * t) - 1, eave, 2, hall, DIRT[0] if near else NIGHT[0])
    for k, t in enumerate((-0.66, 0.0, 0.66)):
        a, w, tall = round(cx + wall * t), max(4, round(half * 0.26)), max(3, round(hall * 0.46))
        top = eave + max(3, round(hall * 0.34))
        on = k == lit
        one.rect(a - w // 2 - 1, top - 1, w + 2, tall + 2, HAIR[0]).rect(a - w // 2, top, w, tall, FIRE[3] if on else NIGHT[2])
        if w > 5:
            one.rect(a, top, 1, tall, FOX[1] if on else NIGHT[1]).rect(a - w // 2, top + tall // 2, w, 1, FOX[1] if on else NIGHT[1])
    over(cv, one, line)
    thatch(cv, cx, ridge, eave, half, seed + 3, STRAW if near else FAR, FROST if near else FAR_ICE, 0.05, line, None if half < 26 else (HAIR[2] if near else NIGHT[1]), max(0.5, half / 44))
    return ridge - max(1, round(half / 26))


def village(cv: Cv) -> None:
    """겹겹의 초가지붕. 지붕마다 닭이 하나씩 서서 부리만 벌린다"""
    for cx, foot, half, seed, lit, pipe in ((108, 97, 17, 1, 1, 0), (163, 97, 15, 2, -1, 6), (200, 98, 18, 3, 2, -8), (240, 97, 15, 4, -1, 0), (358, 96, 16, 5, 0, 7)):
        top = cottage(cv, cx, foot, half, 32100 + seed * 50, False, lit, pipe)
        crow(cv, cx - 3, top, False, seed % 3 == 0, NIGHT[0], SKIN[2])
    for cx, foot, half, seed, lit, pipe in ((136, 109, 26, 7, 0, 0), (386, 109, 27, 9, 2, -13)):
        top = cottage(cv, cx, foot, half, 32100 + seed * 50, True, lit, pipe)
        crow(cv, cx - 4, top, True, seed == 9, NIGHT[0], SKIN[2])


def high_roof(cv: Cv) -> None:
    """왕이 내려온 가장 높은 지붕. 홰는 비었고 둘레에 팻말만 꽂혀 있다"""
    cx, foot, half = 306, 110, 44
    for px, py, deg, seed in ((276, 54, -12, 1), (290, 47, 7, 2), (324, 48, -6, 3), (339, 55, 12, 4)):
        sign(cv, px, py, 13, 9, deg, 26, 32600 + seed, 1, NIGHT[0])
    for px in (297, 316):
        post(cv, px, 32, px, 72, 1.3, 32610 + px, WOOD, NIGHT[0])
    cottage(cv, cx, foot, half, 32620, True, 1, 0)
    post(cv, 287, 35, 326, 35, 1.5, 32611, WOOD, NIGHT[0])
    cv.rect(291, 33, 32, 1, FOX[3])
    # 홰에 걸어 둔 수건
    one = like(cv).rect(303, 33, 6, 9, IVORY[3]).rect(307, 33, 2, 8, NIGHT[4]).rect(303, 39, 6, 1, BLUE[2])
    over(cv, one, NIGHT[0])


def ground(cv: Cv) -> None:
    """서리 내린 마당. 가운데는 조용하고 호롱 둘레만 따뜻하다"""
    x, y = mesh(BW, BH)
    edge = (107 + (fbm(x, x * 0, 17, 5, 32301, 2) - 0.5) * 4)
    e = y - edge
    land = e >= 0
    d = np.maximum(y - 60, 1)
    u, v = (x - 240) / d * 100, 9000 / d
    far = np.hypot((x - 240) / 205, (y - 178) / 78)
    n = fbm(u, v, 30, 4.2, 32310, 3) - 0.5
    g = fbm(u, v, 13, 1.5, 32311, 2) - 0.5
    lay(cv, clean((n + g * 0.5 > 0.06) + 0.0, 3), [SOIL, IVORY[0]], land)
    # 가장자리로 갈수록 서리가 두껍다. 가운데까지 번지면 몹이 묻힌다
    rim_ = np.clip(far - 0.88, 0, 1) * 1.8 + (n * 1.2 + g * 0.9) * np.clip((far - 0.62) * 3, 0, 1)
    lay(cv, clean(np.clip(np.floor((rim_ - 0.22) * 5), 0, 2), 2), [NIGHT[4], STEEL[2], STEEL[3]], land & (clean((rim_ > 0.24) + 0.0, 3) > 0))
    # 먼동이 마당 끝에 비친다
    warm = e + n * 34 + g * 16 + np.abs(x - 226) * 0.11 + np.clip(e - 8, 0, 30) * 0.8
    lay(cv, clean(np.clip(np.floor((13 - warm) / 7), 0, 2), 1), [HAIR[3], ROCK[4], SKIN[2]], land & (clean((warm < 13) + 0.0, 2) > 0))
    # 호롱의 빛
    for px, py in LAMPS:
        q = np.hypot((x - px) / 46, (y - py) / 15) + n * 0.9 + g * 0.3
        lay(cv, clean(np.clip(np.floor((1 - q) * 3.0), 0, 2), 2), [HAIR[3], DIRT[3], DIRT[4]], land & (clean((q < 1) + 0.0, 2) > 0))
    lay(cv, x * 0, [NIGHT[0]], (e >= -1) & (e < 0.6))
    # 마당을 가로지른 닭 발자국. 양옆에만 남긴다
    for px, py, way in ((92, 214, 0), (106, 221, 0), (117, 211, 0), (131, 219, 0), (372, 224, 0), (386, 215, 0), (398, 226, 0)):
        track(cv, px, py, way, NIGHT[2])
    r = rng(32340)
    for _ in range(46):
        a, b = float(r.uniform(4, BW - 12)), float(r.uniform(128, 234))
        if np.hypot((a - 240) / 190, (b - 178) / 80) > 1.0:
            strands(cv, ((a, b, int(r.integers(4, 9)), float(r.uniform(-0.3, 0.3))),), (NIGHT[2], PAPER[0], PAPER[1]))


LAMPS = ((76, 172), (404, 170))


def bighouse(flip: bool) -> Cv:
    """화면 끝의 큰 닭장. 등불 켠 살창 안에 조는 닭이 비친다"""
    w, h = 118, 190
    cv = Cv(w, h)
    x, y = mesh(w, h)
    ridge, eave, foot, half = (44, 98, 158, 96) if not flip else (56, 104, 156, 90)
    n = fbm(x, y, 6, 4, 32400 + flip, 2) - 0.5
    wall = 74 if not flip else 68
    paint(cv, 2.8 - x / wall * 1.0 - (y < eave + 12) * 1.4 + n * 1.6, [HAIR[0], HAIR[1], ROCK[2], ROCK[3]], (x <= wall) & (y > eave - 4) & (y < foot))
    # 살창
    a, b = (8, 58) if not flip else (6, 52)
    t0, t1 = eave + 14, eave + 41
    one = like(cv).rect(a - 3, t0 - 3, b - a + 6, t1 - t0 + 6, DIRT[2]).rect(a - 3, t0 - 3, b - a + 6, 1, DIRT[4])
    over(cv, one)
    q = np.hypot((x - (a + b) / 2) / 22, (y - t0 - 9) / 13)
    lay(cv, clean(np.clip(np.floor(3.6 - q * 1.7), 0, 3), 1), [FOX[0], FOX[1], FOX[2], FOX[3]], (x >= a) & (x <= b) & (y >= t0) & (y <= t1))
    cv.rect(a, t1 - 5, b - a + 1, 2, HAIR[0])
    for i, px in enumerate(range(a + 9, b - 4, 16)):
        k = 7.0 - (i % 2) * 0.8
        dark = [HAIR[0], HAIR[0], HAIR[0], HAIR[1], LACQ[1]]
        ball(cv, px, t1 - 5 - k * 0.9, k * 1.05, k, dark, 1, line=None)
        ball(cv, px - 4, t1 - 5 - k * 1.75, 4.2, 4.0, dark, 1, line=None)
        cv.poly([(px + 5, t1 - 13), (px + 11, t1 - 18), (px + 9, t1 - 8)], HAIR[0]).rect(px - 6, round(t1 - 5 - k * 1.75) - 6, 4, 3, RED[1]).rect(px - 9, round(t1 - 4 - k * 1.75), 2, 1, HAIR[0])
        cv.rect(px - 6, round(t1 - 5 - k * 1.75), 3, 1, FOX[3])
    # 살은 닭과 닭 사이에만 세운다. 촘촘하면 닭이 토막 나 화덕처럼 보인다
    for px in range(a, b, 16):
        cv.rect(px, t0, 2, t1 - t0 + 1, DIRT[1]).rect(px, t0, 1, t1 - t0 + 1, DIRT[3])
    one = like(cv).rect(0, foot - 4, wall + 6, 6, ROCK[2]).rect(0, foot - 4, wall + 6, 1, STEEL[3]).rect(0, foot + 1, wall + 6, 1, HAIR[0])
    over(cv, one)
    post(cv, wall - 2, eave, wall - 2, foot - 4, 2.6, 32410 + flip, WOOD)
    thatch(cv, -2, ridge, eave, half, 32420 + flip, rime=0.08, net=HAIR[2], size=1.9)
    # 처마 끝 고드름
    a2 = alpha(cv)
    r = rng(32430, int(flip))
    for px in range(6, half - 10, 7):
        px += int(r.integers(0, 4))
        col = np.nonzero(a2[:, px] & (y[:, px] < eave + 14))[0]
        if len(col):
            yy = int(np.max(np.nonzero(np.array(cv.im)[: eave + 12, px, 3])[0])) if px > wall else eave + 9
            for q2 in range(int(r.integers(3, 7))):
                cv.px(px, yy + q2, STEEL[4] if q2 < 3 else NIGHT[4])
    return cv.flip() if flip else cv


def castshade(cv: Cv, cx: float, foot: float, rx: float, ry: float) -> None:
    x, y = mesh(BW, BH)
    d = np.hypot((x - cx) / (rx * 1.15), (y - foot) / ry) + (fbm(x, y, 9, 2, 32501, 2) - 0.5) * 0.3
    lay(cv, x * 0, [NIGHT[1]], clean((d < 1) + 0.0, 1) > 0)


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    mountains(cv)
    village(cv)
    high_roof(cv)
    ground(cv)
    left, right = bighouse(False), bighouse(True)
    castshade(cv, 40, 160, 56, 7)
    paste_in(cv, left, 0, 0)
    castshade(cv, 440, 158, 54, 7)
    paste_in(cv, right, BW - right.w, 0)
    crow(cv, 34, 47, True, False, NIGHT[0], SKIN[2])
    crow(cv, 449, 58, True, True, NIGHT[0], SKIN[2])
    for one, px, foot, rx in ((lamp(0), LAMPS[0][0], LAMPS[0][1], 12), (lamp(1), LAMPS[1][0], LAMPS[1][1], 12), (perch(), 30, 197, 26), (gong(), 441, 197, 21), (coop(), 34, 239, 26), (nest(), 86, 238, 16), (trough(), 397, 237, 21), (stack_signs(), 451, 239, 26)):
        castshade(cv, px, foot - 2, rx, 4)
        standing(cv, one, px, foot)
    return cv


def stack_signs() -> Cv:
    """앞쪽 모서리에 모아 꽂은 팻말"""
    cv = Cv(58, 52)
    sign(cv, 18, 14, 26, 16, -9, 34, 32700, 2)
    sign(cv, 42, 17, 24, 15, 8, 32, 32701, 2)
    sign(cv, 28, 32, 30, 18, 3, 18, 32702, 2)
    strawbed(cv, 29, 50, 24, 5, 32703)
    return ink(cv)


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
WAY = {(5, 6), (5, 7), (5, 8), (6, 8), (6, 9), (5, 9), (6, 6), (6, 7), (6, 10), (6, 11), (6, 12), (5, 10), (5, 11), (5, 12)} | {(i, j) for i in range(7, 15) for j in (6, 9)} | {(13, 7), (13, 8), (14, 7), (14, 8), (14, 10), (14, 11), (14, 12)}


def mob(k: int) -> Image.Image:
    """이 마당의 몹. 아직 그려지지 않았으면 앞 지역의 몹을 세워 본다"""
    own = (OUT / f"mobs_{ID}.png").exists()
    return cell(f"mobs_{ID}.png" if own else "mobs_yutfield.png", 0, k % (6 if own else 4), 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리"""
    name = "boss_dawncock" if (OUT / "boss_dawncock.png").exists() and (SHEETS / "boss_dawncock.json").exists() else "boss_yuthorse"
    box = json.loads((SHEETS / f"{name}.json").read_text(encoding="utf-8"))
    return cell(f"{name}.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king_: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(32900)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    way = set() if king_ else {p for p in WAY if not solid(*p)}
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
        ("seat", 11, 3), ("coop", 5, 3), ("lamp0", 7, 3), ("ladder", 15, 4), ("lamp1", 16, 7), ("nest", 4, 6), ("perch", 15, 9), ("trough", 4, 9), ("gong", 12, 9), ("coop", 8, 9), ("nest", 12, 10))]
    things.append((chest(False).im, 11, 7))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 6), (9, 7), (6, 6), (7, 8)))]
    folk = [(mob(k), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (15, 10), (12, 7), (4, 8)))]
    things += folk
    boss, ox, oy = lord()
    if king_:
        things.append((boss, 11, 4))
    live = {id(q[0]) for q in folk} | {id(q[0]) for q in things if q[0].size == (48, 48)}
    for im, i, j in sorted(things, key=lambda q: q[2]):
        px, py = i * T + 12, (j + 2) * T + 21
        if im is boss:
            shade_oval(cv, px, py, 60, 12)
            paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
            continue
        if id(im) in live:
            shade_oval(cv, px, py, 18, 6)
            py += 3
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(back: Cv, king_: bool) -> Cv:
    """king_이면 왕과 몹 셋, 아니면 몹 다섯"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), 32, 61, px, py) for k, (px, py) in enumerate(((198, 176), (196, 226), (132, 138), (128, 206)))]
    if king_:
        who.append((*lord(), 336, 200))
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((1, 262, 150), (3, 254, 196), (0, 268, 230))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 길, 벽 윗면, 벽을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 26, T * 8), rng(32950)
    for j in range(8):
        for i in range(26):
            name = f"floor{r.integers(6)}" if i < 9 else f"path{r.integers(4)}" if i < 13 else f"top{r.integers(2)}" if i < 19 or j % 4 < 2 else f"{('face', 'base')[j % 2]}{r.integers(3)}"
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    return cv


def gather(out: Path) -> None:
    """미리보기를 한 장에 모은다"""
    ims = {n: Image.open(out / f"{n}.png") for n in ("map", "map_seat", "tiles", "battle", "battle_king", "bg", "props")}
    gap = 12
    cols = ("map", "map_seat", "tiles"), ("battle", "battle_king", "bg", "props")
    left = max(ims[n].width for n in cols[0])
    big = Image.new("RGB", (left + gap + max(ims[n].width for n in cols[1]), max(sum(ims[n].height + gap for n in c) for c in cols)), "#7c8c98")
    for names, x0 in zip(cols, (0, left + gap)):
        at = 0
        for n in names:
            big.paste(ims[n], (x0, at))
            at += ims[n].height + gap
    big.save(out / "all.png")


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("path", 4)) for i in range(n)} | {f"{ID}_edge{i}" for i in range(1, 16)}
PROP_SIZES = {"coop": (56, 54), "perch": (56, 56), "nest": (36, 28), "trough": (46, 28), "gong": (44, 54), "ladder": (48, 68), "lamp0": (26, 50), "lamp1": (26, 50), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=SOIL)
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_seat.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(plain_field(ts).im, out / "field.png", 3)
        preview(wide_bg(back).im, out / "wide.png", 2)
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
    lum = np.concatenate([(np.array(ts[f"{ID}_floor{i}"].im)[:, :, :3] @ np.array([0.299, 0.587, 0.114])).ravel() for i in range(6)])
    print(f"바닥 밝기 평균 {lum.mean():.0f}, 표준편차 {lum.std():.1f}")
    save(tim, f"tiles_{ID}.png", tpos)
    save(pim, f"props_{ID}.png", ppos)
    save(back.im, f"bg_{ID}.png")


if __name__ == "__main__":
    main()
