"""모래 언덕(dunes)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_dunes.py [미리보기 폴더]
- 출력: public/assets/의 tiles_dunes·props_dunes(png, json)와 bg_dunes.png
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
from place_lanternyard import like, paint
from place_mudflat import ball, plankpoly, standing, star, wide_bg
from place_pinepass import braid, over
from region_goblin import cell, shade_oval
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ink, lay, mesh, paste_in, rng, tube

STEEL, IVORY, NIGHT, BLUE, ROCK = PAL["steel"], PAL["ivory"], PAL["night"], PAL["blue"], PAL["rock"]
HAIR, DIRT, PAPER, BRASS, RED = PAL["hair"], PAL["dirt"], PAL["paper"], PAL["brass"], PAL["red"]
FIRE, FOX, ROSE, LACQ, LEAF = PAL["fire"], PAL["fox"], PAL["rose"], PAL["lacquer"], PAL["leaf"]
TEAL, FOXF = PAL["teal"], PAL["foxfire"]
GLOW, WHITE = PAL["glow"][0], "#ffffff"

ID = "dunes"
SEAT = (160, 144)

# 어두운 색에서 밝은 색 순서
SAND = [DIRT[2], DIRT[3], PAPER[1], PAPER[2], PAPER[3], GLOW]
REDS = [RED[0], RED[1], RED[2], RED[3]]
WHITES = [STEEL[1], STEEL[2], STEEL[3], IVORY[3], WHITE]
WOOD = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
HIDE = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4], STEEL[3]]
# 벼랑의 층. 층마다 그늘, 바탕, 빛
BEDS = [
    [FOX[1], FOX[2], FOX[3]],
    [PAPER[0], PAPER[1], PAPER[3]],
    [LACQ[3], LACQ[4], FOX[2]],
    [ROSE[0], ROSE[1], ROSE[2]],
    [DIRT[2], DIRT[3], DIRT[4]],
    [LACQ[2], LACQ[3], LACQ[4]],
]
LEAD = STEEL[1]

Pt = tuple[float, float]


# ---------------------------------------------------------------- 붓

def canopy(cv: Cv, cx: float, cy: float, rx: float, ry: float, lean: float, ribs: int = 7, line: str = INK) -> None:
    """붉고 흰 줄의 파라솔 갓. (cx, cy)는 아랫단의 가운데다"""
    x, y = mesh(cv.w, cv.h)
    c, s = math.cos(lean), math.sin(lean)
    u, v = (x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c
    wide = rx * np.sqrt(np.clip(1 - (np.minimum(v, 0) / ry) ** 2, 0, 1))
    q = np.clip(u / np.maximum(wide, 0.5), -1, 1)
    at = (np.arcsin(q) / math.pi + 0.5) * ribs
    hem = 0.5 + np.abs(np.sin((at % 1) * math.pi)) * ry * 0.16
    m = (np.abs(u) <= wide) & (v > -ry) & (v <= hem)
    lev = 2.7 - q * 1.5 - (v + ry * 0.5) / ry * 0.5 - (v > hem - 1.4) * 0.8 - ((at % 1) > 0.86) * 0.5
    odd = np.floor(at) % 2 == 0
    one = like(cv)
    lay(one, clean(np.clip(np.floor(lev), 0, 3), 1), REDS, m & odd)
    lay(one, clean(np.clip(np.floor(lev + 0.5), 0, 3), 1), [IVORY[1], IVORY[2], IVORY[3], WHITE], m & ~odd)
    over(cv, one, line)
    tx, ty = round(cx + ry * s), round(cy - ry * c)
    one = like(cv)
    one.rect(tx - 1, ty - 2, 2, 3, BRASS[2]).px(tx - 1, ty - 2, BRASS[3])
    over(cv, one, line)


def drum_shape(cv: Cv, cx: float, top: float, foot: float, a: float, b: float, ramp: Sequence[str], seed: int, rough: float = 0.3, bands: Sequence[tuple[float, float, Sequence[str]]] = (), line: str | None = INK) -> None:
    """위로 갈수록 반지름이 b에서 a로 바뀌는 둥근 탑. 아랫단은 둥글게 처진다. bands는 (시작 비율, 끝 비율, 색 단계)"""
    x, y = mesh(cv.w, cv.h)
    t = np.clip((y - top) / (foot - top), 0, 1)
    half = a + (b - a) * t
    s = (x - cx) / half
    sag = np.sqrt(np.clip(1 - s**2, 0, 1)) * b * 0.22
    m = (np.abs(s) <= 1) & (y >= top) & (y <= foot - b * 0.22 + sag)
    n = fbm(x, y, 4, 4, seed, 2) - 0.5
    lev = (0.60 - s * 0.36 - np.clip(s - 0.55, 0, 1) * 0.3) * len(ramp) + n * rough * 2
    one = like(cv)
    lay(one, clean(np.clip(np.floor(lev), 0, len(ramp) - 1), 1), list(ramp), m)
    dip = np.sqrt(np.clip(1 - s**2, 0, 1)) * half * 0.20 / (foot - top)
    for p, q, r in bands:
        k = m & (t - dip >= p) & (t - dip < q)
        lay(one, clean(np.clip(np.floor((0.60 - s * 0.36 - np.clip(s - 0.55, 0, 1) * 0.3) * len(r) + n * rough), 0, len(r) - 1), 1), list(r), k)
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def sandbed(cv: Cv, cx: float, foot: float, rx: float, tall: float, seed: int) -> None:
    """소품 발치에 쌓인 모래"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 6, 3, seed, 2) - 0.5
    d = np.hypot((x - cx) / rx, (y - foot + tall * 0.45) / (tall * 0.6)) + n * 0.35
    paint(cv, 3.0 - (y - foot + tall * 0.5) / tall * 2.0 - (x - cx) / rx * 0.8 + n * 1.6, [PAPER[0], PAPER[1], PAPER[2], PAPER[3], GLOW], (d < 1) & (y <= foot), DIRT[2])


def ring(cv: Cv, cx: float, cy: float, rx: float, ry: float, w: float, seed: int, parts: int = 4, ramps: tuple[Sequence[str], Sequence[str]] = (REDS, (IVORY[1], IVORY[2], IVORY[3], WHITE)), turn: float = 0.4) -> None:
    """누워 있는 튜브. 토막마다 빛깔이 번갈고 안쪽 구멍으로 뒤가 비친다"""
    x, y = mesh(cv.w, cv.h)
    k = ry / rx
    d = np.hypot(x - cx, (y - cy) / k)
    mid = rx - w
    off = (d - mid) / w
    # 누운 고리는 앞쪽 살이 더 두껍게 보인다
    m = np.abs(off) <= 1
    a = np.arctan2((y - cy) / k, x - cx)
    lit = -off * np.sin(a) * 0.9 - off * np.cos(a) * 0.7 + np.sqrt(np.clip(1 - off**2, 0, 1)) * 0.7 - (np.cos(a) + np.sin(a)) * 0.25
    odd = np.floor((a / (2 * math.pi) + turn) * parts * 2) % 2 == 0
    one = like(cv)
    for r, k_ in ((ramps[0], odd), (ramps[1], ~odd)):
        lay(one, clean(np.clip(np.floor(1.9 + lit * 1.5), 0, 3), 1), list(r), m & k_)
    over(cv, one)


def beachball(cv: Cv, cx: float, cy: float, r: float) -> None:
    """조각마다 빛깔이 다른 물놀이 공"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / r, (y - cy) / r
    m = np.hypot(nx, ny) < 1
    lit = 1.6 - nx * 0.9 - ny * 1.1
    # 꼭지가 왼쪽 위로 기운 공
    a = np.arctan2(ny + 0.42, nx + 0.32) + np.hypot(nx + 0.32, ny + 0.42) * 0.35
    k = np.floor((a / (2 * math.pi) + 0.5) * 6).astype(int) % 6
    one = like(cv)
    sets = [REDS[1:], [IVORY[1], IVORY[3], WHITE], [BLUE[1], BLUE[2], BLUE[3]], [IVORY[1], IVORY[3], WHITE], [BRASS[1], BRASS[2], BRASS[3]], [IVORY[1], IVORY[3], WHITE]]
    for i, r_ in enumerate(sets):
        lay(one, clean(np.clip(np.floor(lit), 0, 2), 1), r_, m & (k == i))
    one.rect(round(cx - r * 0.32) - 1, round(cy - r * 0.42) - 1, 2, 2, WHITE)
    over(cv, one)


def scallop(cv: Cv, x: int, y: int, line: str = DIRT[2]) -> None:
    """부채조개. 9x8"""
    cv.grid(x, y, [
        "...kkk...",
        ".kkwpwkk.",
        "kwpwpwprk",
        "kpwpwpwrk",
        "kwpwpwprk",
        ".kpwpwrk.",
        "..kprrk..",
        "...kkk...",
    ], {"w": WHITE, "p": ROSE[2], "r": ROSE[1], "k": line})


# ---------------------------------------------------------------- 타일

def ripple(cv: Cv, x: int, y: int, ln: int, k: int, c: str, hi: str | None = None) -> None:
    """바람이 새긴 물결 한 줄. 가운데가 살짝 솟고 끝이 가늘다"""
    for i in range(ln):
        yy = y - round(math.sin(math.pi * i / max(1, ln - 1)) * (1.4 if k % 2 else 0.7))
        cv.px((x + i) % T, yy % T, c)
        if hi and 1 < i < ln - 2:
            cv.px((x + i) % T, (yy + 1) % T, hi)


def scatter(seed: int, var: int, gap: float, w: int, h: int, many: int, squash: float = 1.6) -> list[tuple[int, int, int]]:
    """타일 안에서 끝나는 자리 (x, y, 차례). 번호마다 자리가 아주 달라야 넓게 깔아도 24px 간격의 줄이 서지 않는다"""
    r = rng(seed, var)
    pts: list[tuple[int, int]] = []
    for _ in range(600):
        p = (int(r.integers(T - w + 1)), int(r.integers(T - h + 1)))
        if len(pts) < many and all(math.hypot(p[0] - a, squash * (p[1] - b)) >= gap for a, b in pts):
            pts.append(p)
    return [(a, b, int(r.integers(100))) for a, b in pts]


def sand(var: int, plain: bool = False) -> Cv:
    """바람 자국이 난 고운 모래"""
    cv = Cv(T, T).rect(0, 0, T, T, FOX[3])
    # 밝기가 거의 같은 두 금빛을 섞어 평평해 보이지 않게 한다. 위아래 끝이 어긋난 납작한 얼룩이다
    # 옆 타일로 넘어가는 셋은 모든 번호가 같다. 없으면 타일 사이가 세로로 비어 보인다
    for x, y, ln in ((20, 3, 7), (18, 10, 9), (21, 17, 6)):
        for k in range(ln):
            cv.px((x + k) % T, y, PAPER[2])
            if 1 < k < ln - 1:
                cv.px((x + k) % T, y + 1, PAPER[2])
    for x, y, i in scatter(18105, var, 6.4, 9, 3, 5 + var % 3):
        ln = 5 + i % 5
        cv.rect(x, y + 1, ln, 1, PAPER[2])
        if i % 4:
            cv.rect(x + 1 + i % 2, y, ln - 3, 1, PAPER[2])
        if i % 3 == 0:
            cv.rect(x + 2, y + 2, ln - 3, 1, PAPER[2])
    for x, y, i in scatter(18107, var, 9.0, 9, 3, 2 + var % 2):
        ripple(cv, x, y + 1, 4 + i % 6, i, DIRT[5])
    if plain:
        return cv
    if var in (1, 4):
        # 나란히 인 바람 자국은 두 장에만 둔다
        x0, y0 = ((3, 6), (5, 11))[var == 4]
        for j, (dx, ln) in enumerate(((3, 11), (0, 15), (6, 9))):
            ripple(cv, x0 + dx - 1, y0 + j * 4, ln, 1, DIRT[5])
    if var == 2:
        cv.rect(15, 7, 2, 1, PAPER[3])
    return cv


def extra(var: int) -> Cv:
    cv = sand(6 + var, plain=True)
    if var == 0:
        cv.oval(4, 12, 9, 2, DIRT[4])
        scallop(cv, 3, 5)
        cv.rect(14, 20, 8, 1, DIRT[4])
        star(cv, 13, 12, (FIRE[1], FIRE[2]), LACQ[2])
        cv.dots([(17, 5), (6, 18)], WHITE).dots([(18, 5), (7, 18)], DIRT[4])
        return cv
    # 누가 앉았다 간 튜브 자국. 눌린 고리에 이음새가 가로질렀다
    x, y = mesh(T, T)
    d = np.hypot((x - 11.5) / 10, (y - 11.5) / 7.6)
    a = np.arctan2(y - 11.5, x - 11.5)
    m = (d < 1) & (d > 0.52)
    lay(cv, x * 0, [DIRT[4]], m)
    lay(cv, x * 0, [DIRT[3]], m & ((d > 0.88) & (a < -0.4) & (a > -2.9) | (d < 0.62) & (a > 0.4) & (a < 2.7)))
    lay(cv, x * 0, [PAPER[3]], (d >= 1) & (d < 1.13) & (a > 0.1) & (a < 3.0) | (d <= 0.52) & (d > 0.38) & (a < -0.2) & (a > -2.9))
    lay(cv, x * 0, [PAPER[1]], m & (((a / math.pi + 1) * 4) % 1 < 0.13))
    return cv


PLANK = 8
PAINT = [STEEL[2], STEEL[3], STEEL[4]]


def boards(var: int) -> Cv:
    """모래 위에 깐 해변 길. 하늘빛 칠이 벗겨져 나뭇결이 비친다"""
    cv = Cv(T, T)
    r = rng(18201, var)
    for q in range(T // PLANK):
        y0 = q * PLANK
        cv.rect(0, y0, T, PLANK - 1, PAINT[1]).rect(0, y0 + PLANK - 1, T, 1, ROCK[3])
        for _ in range(2):
            cv.rect(int(r.integers(1, 14)), y0, int(r.integers(5, 10)), 1, PAINT[2])
        for _ in range(2):
            cv.rect(int(r.integers(1, 14)), y0 + int(r.integers(2, 6)), int(r.integers(4, 9)), 1, PAINT[2] if r.random() < 0.4 else NIGHT[4])
        # 칠이 벗겨진 자리
        if (q * 2 + var) % 4 == 0:
            x, ln = int(r.integers(2, 12)), int(r.integers(5, 10))
            cv.rect(x, y0 + 3, ln, 1, DIRT[4]).rect(x + 1, y0 + 4, ln - 1, 1, PAPER[1]).rect(x + 2, y0 + 5, ln - 4, 1, DIRT[4])
        if (q + var) % 3 == 0:
            x = 6 + int(r.integers(0, 12))
            cv.rect(x, y0, 1, PLANK - 1, ROCK[2]).rect(x + 1, y0, 1, PLANK - 2, PAINT[2])
            for dx in (-3, 3):
                cv.px(x + dx, y0 + 2, STEEL[1]).px(x + dx, y0 + 5, STEEL[1])
    # 틈에 낀 모래
    for _ in range(2):
        cv.rect(int(r.integers(1, 14)), PLANK * int(r.integers(1, 4)) - 1, int(r.integers(4, 9)), 1, PAPER[2])
    if var == 2:
        cv.rect(7, 13, 9, 2, PAPER[2]).rect(9, 12, 5, 1, FOX[3]).rect(8, 15, 6, 1, PAPER[1])
    return cv


def boards_edge(mask: int) -> Cv:
    """해변 길의 끝. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽이 모래와 맞닿는다"""
    top_, cv = boards(mask % 3), sand(mask % 6, plain=True)
    r = rng(18301, mask)
    x, y = mesh(T, T)
    row = np.clip(y // PLANK, 0, 2).astype(int)
    lo, hi = np.zeros(3), np.full(3, T - 1.0)
    if mask & 8:
        lo = np.array([4, 2, 3])[r.permutation(3)]
    if mask & 2:
        hi = T - 1 - np.array([4, 2, 3])[r.permutation(3)]
    y0, y1 = 3 if mask & 1 else 0, T - 5 if mask & 4 else T - 1
    wood = (x >= lo[row]) & (x <= hi[row]) & (y >= y0) & (y <= y1)
    none = np.zeros((T, T), bool)
    if mask & 4:
        lay(cv, y - y1 - 1, [STEEL[1], ROCK[2]], (x >= lo[2]) & (x <= hi[2]) & (y > y1) & (y <= y1 + 2))
        lay(cv, x * 0, [DIRT[3]], (x >= lo[2]) & (x <= hi[2] + 1) & (y == y1 + 3))
    right = (x == hi[row] + 1) & (y >= y0 + 1) & (y <= y1 + 1) if mask & 2 else none
    left = (x == lo[row] - 1) & (y >= y0) & (y <= y1) if mask & 8 else none
    lay(cv, x * 0, [DIRT[3]], right & ~wood)
    lay(cv, x * 0, [DIRT[4]], left & ~wood)
    if mask & 1:
        lay(cv, x * 0, [DIRT[4]], (y == y0 - 1) & (x >= lo[0]) & (x <= hi[0]))
    cv.paste(Image.fromarray(np.where(wood[:, :, None], np.array(top_.im), 0).astype(np.uint8), "RGBA"), 0, 0)
    if mask & 1:
        lay(cv, x * 0, [PAINT[2]], wood & (y == y0))
    for q in range(3):
        for bit, at in ((8, lo[q]), (2, hi[q])):
            if mask & bit:
                a, b = max(q * PLANK, y0), min(q * PLANK + PLANK - 2, y1)
                cv.rect(int(at), a, 1, b - a + 1, PAPER[2] if bit == 8 else DIRT[3])
                cv.px(int(at) + (3 if bit == 8 else -3), a + 2, STEEL[1])
    # 바람에 밀려 널 위로 올라온 모래. 도톰하면 변을 따라 부채꼴 레이스가 서므로 얇고 길게 깐다
    spot = {1: (13, 2, 11, 2.6), 2: (22, 14, 3.4, 8), 4: (9, 20, 11, 2.4), 8: (1, 10, 3.4, 8)}
    hit = [spot[b] for b in (1, 2, 4, 8) if mask & b]
    for cx, cy, rx, ry in hit[mask % 2:: 2] or hit[:1]:
        d = np.hypot((x - cx) / rx, (y - cy) / ry) + (np.sin(x * 1.3 + mask) + np.sin(y * 1.1)) * 0.09
        lay(cv, x * 0, [PAPER[1]], (d < 1.2) & wood)
        lay(cv, x * 0, [FOX[3]], d < 1)
    return cv


def wall_top(var: int) -> Cv:
    """그늘진 모래 언덕의 능선. 길고 낮은 마루가 비스듬히 흐른다"""
    cv = Cv(T, T).rect(0, 0, T, T, DIRT[3])
    # 짧고 볼록하면 두더지가 판 흙무더기로, 또렷하면 긁힌 자국으로 보인다. 길고 옅게 둔다
    for x, y, ln, fall, rise in (((1, 8, 22, 4, 3), (4, 20, 12, -2, 1)), ((2, 18, 20, -4, 3), (8, 5, 14, 2, 1)))[var]:
        for k in range(ln):
            q = k / (ln - 1)
            yy = round(y + fall * q - rise * math.sin(math.pi * q))
            cv.px(x + k, yy, DIRT[4] if rise > 1 and 0.40 < q < 0.62 else PAPER[0])
            # 마루 너머의 그늘. 끝으로 갈수록 성글다
            if 0.1 < q < 0.95 and (0.3 < q < 0.8 or k % 2):
                cv.px(x + k, yy + 1, DIRT[2] if rise > 1 and 0.45 < q < 0.7 else HAIR[3])
            if rise > 1 and 0.35 < q < 0.85 and k % 2:
                cv.px(x + k, yy + 2, HAIR[3])
    for x, y, ln in (((3, 14, 7), (15, 2, 6), (17, 20, 5)), ((1, 10, 6), (14, 21, 8), (2, 1, 5)))[var]:
        cv.rect(x, y, ln, 1, PAPER[0])
    return cv


def anchor(cv: Cv, cx: int, y: int) -> None:
    """벼랑에 비스듬히 박힌 닻"""
    iron = [NIGHT[1], STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
    one = like(cv)
    tube(one, [(cx + 2, y + 5, 1.5), (cx - 1, y + 19, 1.7)], iron, 18560, 0.2)
    tube(one, [(cx - 4, y + 6, 1.3), (cx + 6, y + 8.5, 1.3)], iron, 18561, 0.2)
    tube(one, [(cx - 9, y + 11, 0.8), (cx - 7, y + 16, 1.6), (cx - 1, y + 19, 2.0), (cx + 5, y + 18.5, 1.6), (cx + 8, y + 14, 0.8)], iron, 18562, 0.2)
    one.poly([(cx - 10, y + 9), (cx - 6, y + 13), (cx - 10, y + 14)], STEEL[2]).poly([(cx + 9, y + 11), (cx + 9, y + 17), (cx + 5, y + 14)], STEEL[1])
    one.dots([(cx + 2, y + 2), (cx + 3, y + 2), (cx + 1, y + 3), (cx + 4, y + 3), (cx + 2, y + 4), (cx + 3, y + 4)], STEEL[3])
    over(cv, one)
    cv.dots([(cx, y + 12), (cx - 1, y + 16), (cx - 5, y + 17)], LACQ[4])


# 부서지다 만 채 굳은 물마루. 왼쪽에서 솟아 오른쪽으로 넘어온다. 속을 어둡게 막으면 아궁이로 보이므로 옅은 모래로 비워 둔다
BREAKER = [
    ".......wwwww.......",
    ".....wwggggwww.....",
    "....wggooogggww....",
    "...wggooooooggww...",
    "...wgoorrrroogggw..",
    "..wggorrddddrrogww.",
    "..wgoorddsssddrgwww",
    ".wggorddssssssdwwgw",
    ".wgoorddsssssswdw.w",
    ".wgoorddssssssw.w..",
    "wggoorrdssssss.....",
    "wggooorddsssss....w",
    "ggoooorrddssss.sssw",
    "gooooooorrdddsssrro",
]
RIPLET = [
    "....wwww....",
    "..wwggggww..",
    ".wggooooggw.",
    ".wgorrdddrww",
    "wggordsssdw.",
    "wgoorddss.w.",
    "ggooorrddsss",
]
BRINE = {"w": GLOW, "g": FOX[3], "o": FOX[2], "r": LACQ[4], "d": LACQ[2], "s": PAPER[1]}


def wall_column(var: int) -> tuple[Cv, Cv]:
    """파도 모양으로 굳은 모래 벼랑 두 칸(24x48). 칸의 양 끝은 어느 번호나 같은 높이에서 만난다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    bump = np.sin(math.pi * (x + 0.5) / T) ** 2
    wave = np.sin(2 * math.pi * (x + 0.5) / T + 0.5)
    r = rng(18501, var)
    n = fbm(x + var * 40 * (bump > 0.12), y, 5, 3, 18502, 2) - 0.5
    marks = [11, 17, 24, 28, 36]
    lines = [np.full(x.shape, -9.0)] + [c + wave * (1.5 - k * 0.12) + bump * r.uniform(-3.4, 3.4) for k, c in enumerate(marks)] + [np.full(x.shape, 99.0)]
    # 바람이 깎은 세로 골
    rib = np.sin(2 * math.pi * (x + 0.5) / T * 2 + y * 0.09 * bump + var * bump * 2)
    for k in range(6):
        a, b = lines[k], np.maximum(lines[k + 1], lines[k] + 2)
        lev = 1.5 + rib * 0.34 + n * 1.5 + (y - a < 1.6) * 0.9 - (b - y < 2.0) * 1.0
        lay(cv, clean(np.clip(np.floor(lev), 0, 2), 1), BEDS[k], (y >= a) & (y < b))
    if var == 0:
        cv.grid(3, 10, BREAKER, BRINE)
    elif var == 2:
        cv.grid(8, 17, RIPLET, BRINE)
        cv.grid(3, 32, [".kk.", "kwpk", "kprk", ".kk."], {"k": LACQ[1], "w": WHITE, "p": ROSE[2], "r": ROSE[1]})
    else:
        anchor(cv, 12, 2)
        # 닻 둘레로 부스러져 내린 모래
        cv.dots([(5, 23), (8, 24), (17, 23), (13, 25), (19, 26)], PAPER[3])
    # 넘어오는 마루. 흰 모래가 물거품처럼 앞으로 뭉친다
    lip = np.round(4.6 + wave * 0.9 + bump * (1.4, -1.6, 0.6)[var] + np.abs(np.sin(2 * math.pi * (x + 0.5) / 8)) * 1.8)
    lay(cv, x * 0, [LACQ[2]], (y >= lip) & (y < lip + 1.6))
    lay(cv, clean(np.clip(np.floor(3.2 - y * 0.42 + n * 1.2 + (y > lip - 2) * 0.9), 0, 3), 1), [PAPER[1], PAPER[2], PAPER[3], GLOW], y < lip)
    # 윗면과 만나는 줄이 자로 그은 듯하지 않게 마루를 굽힌다
    lay(cv, x * 0, [DIRT[3]], y < np.round(1.3 - wave * 0.9 - bump * (1.2, 0.2, 0.8)[var]))
    # 발치에 흘러내린 모래
    foot = np.round(43.5 - bump * (2.2, 0.4, 3.0)[var] + wave * 0.8)
    lay(cv, x * 0, [LACQ[1]], (y >= foot - 1) & (y < foot))
    lay(cv, clean(np.clip(np.floor((y - foot) * 0.6 + n + 0.3), 0, 2), 1), [PAPER[3], PAPER[2], FOX[3]], y >= foot)
    up_, dn_ = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn_.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn_


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": sand(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": boards(i) for i in range(4)} | {f"edge{i}": boards_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

def parasol() -> Cv:
    """편 파라솔과 줄무늬 돗자리"""
    cv = Cv(58, 56)
    one = like(cv)
    # 돗자리
    one.poly([(9, 42), (47, 42), (55, 52), (2, 52)], BLUE[3])
    for k in range(5):
        a = 9 + k * 8
        b = 2 + k * 11
        one.poly([(a, 42), (a + 3, 42), (b + 4, 52), (b, 52)], IVORY[3])
    one.line([(9, 42), (47, 42)], BLUE[4]).rect(2, 52, 54, 1, BLUE[1])
    for px in range(3, 55, 3):
        one.px(px, 53, IVORY[2])
    over(cv, one)
    # 마시다 둔 야자열매와 벗어 놓은 짚신
    sandbed(cv, 31, 48, 9, 5, 18601)
    one = like(cv)
    tube(one, [(33, 8, 1.4), (30, 45, 1.6)], WHITES, 18602, 0.1)
    over(cv, one)
    canopy(cv, 30, 24, 26, 19, 0.07)
    ball(cv, 44, 45, 4.4, 4.2, [LEAF[1], LEAF[2], LEAF[3], LEAF[4]], 18603)
    cv.rect(42, 41, 4, 2, IVORY[3]).line([(45, 41), (48, 36)], RED[2]).px(48, 36, RED[3])
    for px in (13, 18):
        one = like(cv)
        one.oval(px, 45, 4, 6, PAPER[1]).rect(px + 1, 46, 2, 3, DIRT[2]).px(px, 46, PAPER[3])
        over(cv, one)
    return ink(cv)


def floats() -> Cv:
    """물놀이 튜브와 공"""
    cv = Cv(46, 32)
    sandbed(cv, 22, 30, 20, 7, 18611)
    ring(cv, 17, 20, 15.5, 9.5, 4.6, 18610, 3)
    beachball(cv, 34, 15, 9.8)
    star(cv, 34, 23, (FIRE[1], FIRE[2]))
    return ink(cv)


def slat(cv: Cv, pts: Sequence[Pt], w: float, seed: int = 1) -> None:
    """흰 칠을 한 각목"""
    one = like(cv)
    tube(one, [(a, b, w) for a, b in pts], WHITES[1:], seed, 0.2)
    over(cv, one)


def tower() -> Cv:
    """구조원의 높은 의자. 앞에 사다리, 옆에 구명 튜브"""
    cv = Cv(42, 66)
    sandbed(cv, 21, 64, 19, 7, 18621)
    # 뒷다리와 엇댄 나무
    slat(cv, [(12, 28), (8, 58)], 1.4)
    slat(cv, [(30, 28), (34, 58)], 1.4)
    slat(cv, [(9, 52), (31, 37)], 1.1)
    slat(cv, [(33, 52), (11, 37)], 1.1)
    # 등받이
    one = like(cv)
    one.poly([(10, 9), (32, 9), (31, 27), (11, 27)], RED[2]).rect(10, 9, 22, 2, RED[3])
    for px in (15, 21, 27):
        one.rect(px, 9, 1, 18, RED[1])
    # 등받이의 흰 물결 두 줄. 붉은 바탕의 흰 십자는 실제 기관의 표장이라 쓰지 않는다
    for yy in (14, 19):
        one.grid(13, yy, ["..ww....ww......", ".wwww..wwww..ww.", "ww..wwww..wwwwww", "i....ii....iiii."], {"w": WHITE, "i": RED[1]})
    over(cv, one)
    # 앉는 널과 팔걸이
    one = like(cv)
    one.poly([(9, 27), (33, 27), (36, 32), (6, 32)], IVORY[3]).rect(6, 32, 31, 3, STEEL[3]).rect(6, 32, 31, 1, WHITE).rect(6, 34, 31, 1, STEEL[2])
    over(cv, one)
    for a in (7, 35):
        slat(cv, [(a, 21), (a, 31)], 1.2)
        slat(cv, [(a + (2 if a < 20 else -2), 19), (a, 21)], 1.4)
    # 앞다리와 사다리
    slat(cv, [(8, 35), (4, 62)], 1.6)
    slat(cv, [(34, 35), (38, 62)], 1.6)
    for px, d in ((15, -1), (27, 1)):
        slat(cv, [(px, 35), (px + d * 2, 62)], 1.2)
    for k, yy in enumerate((40, 46, 52, 58)):
        slat(cv, [(15, yy), (27, yy)], 1.2)
    # 구명 튜브
    x, y = mesh(cv.w, cv.h)
    ring(cv, 33, 42, 6.6, 7.0, 2.4, 18622, 2)
    # 의자에 두고 간 확성기
    one = like(cv)
    one.poly([(12, 24), (18, 21), (18, 28), (12, 26)], BRASS[2]).rect(10, 24, 2, 2, NIGHT[2]).rect(18, 21, 2, 8, BRASS[3]).line([(12, 26), (17, 28)], BRASS[1])
    over(cv, one)
    # 볕을 가리는 천
    one = like(cv)
    one.poly([(6, 4), (35, 4), (38, 9), (3, 9)], BLUE[3])
    for px in range(3, 38, 8):
        one.poly([(px + 3, 4), (px + 6, 4), (px + 5, 9), (px + 1, 9)], IVORY[3])
    for k, px in enumerate(range(3, 37, 4)):
        one.rect(px, 10, 3, 2, IVORY[3] if k % 2 == 0 else BLUE[3])
    one.line([(6, 4), (35, 4)], WHITE)
    over(cv, one)
    return ink(cv)


def boat() -> Cv:
    """모래에 얹힌 작은 배와 노"""
    cv = Cv(58, 36)
    sandbed(cv, 28, 34, 27, 8, 18631)
    x, y = mesh(cv.w, cv.h)
    t = np.clip((x - 3) / 50, 0, 1)
    rim = 8 + 9 * np.sin(math.pi * np.clip(t, 0, 1)) ** 0.9 - 3 * t + 2
    keel = rim + 3 + 13 * np.sin(math.pi * t) ** 0.5
    back = 8 - 3 * t + 2 - 3.4 * np.sin(math.pi * t)
    hull = (x >= 3) & (x <= 53) & (y >= rim) & (y <= keel)
    well = (x >= 4) & (x <= 52) & (y >= back) & (y < rim)
    n = fbm(x, y, 10, 1.6, 18632, 2) - 0.5
    # 안쪽
    paint(cv, 1.0 + n * 1.2 + (x - 28) / 40, [DIRT[0], DIRT[1], DIRT[2]], well)
    # 가로지른 앉을 널 둘. 검은 테를 두르면 벽돌로 보인다
    for px in (18, 38):
        k = np.abs(x - px + (y - 10) * 0.3)
        lay(cv, k, [PAPER[2], PAPER[2], PAPER[1], DIRT[0]], well & (k < 3.6) & (y > back + 1))
    # 겉. 흰 뱃전, 청록 몸, 붉은 밑
    q = (y - rim) / np.maximum(keel - rim, 1)
    one = like(cv)
    shade = -(t - 0.35) * 1.2 + n * 1.0
    lay(one, clean(np.clip(np.floor(2.2 + shade - (np.abs(q - 0.42) < 0.05) * 1.2), 0, 3), 1), [TEAL[0], TEAL[1], TEAL[2], TEAL[3]], hull)
    lay(one, clean(np.clip(np.floor(2.2 + shade), 0, 3), 1), REDS, hull & (q > 0.74))
    lay(one, np.clip(np.floor(2.6 + shade), 0, 3), [IVORY[1], IVORY[2], IVORY[3], WHITE], hull & (y < rim + 3))
    lay(one, x * 0, [TEAL[0]], hull & (y >= rim + 3) & (y < rim + 4))
    over(cv, one)
    # 벗겨진 칠
    cv.rect(20, 23, 4, 1, DIRT[4]).rect(21, 24, 2, 1, DIRT[3]).rect(37, 21, 3, 1, DIRT[4])
    # 노 하나는 배에 걸치고 하나는 앞에 내려놓았다. 둘을 엇걸면 배가 가려진다
    for a, b in (((13, 15), (45, 5)), ((48, 31), (13, 30))):
        one = like(cv)
        tube(one, [(*a, 1.2), (*b, 1.2)], WOOD[1:], 18640, 0.2)
        ux, uy = (b[0] - a[0]) / math.hypot(b[0] - a[0], b[1] - a[1]), (b[1] - a[1]) / math.hypot(b[0] - a[0], b[1] - a[1])
        tube(one, [(b[0] - ux * 2, b[1] - uy * 2, 1.6), (b[0] + ux * 3, b[1] + uy * 3, 3.0), (b[0] + ux * 8, b[1] + uy * 8, 2.2)], [PAPER[0], PAPER[1], PAPER[2], PAPER[3]], 18641, 0.3)
        tube(one, [(b[0] + ux * 6, b[1] + uy * 6, 2.4), (b[0] + ux * 8, b[1] + uy * 8, 2.0)], REDS, 18642, 0.2)
        over(cv, one)
    # 뱃머리의 밧줄
    braid(cv, [(4, 13), (2, 20), (6, 27), (3, 32)], 1.0, twist=4)
    return ink(cv)


def cactus() -> Cv:
    """꽃 핀 선인장. 누가 수영모와 물안경을 씌워 놓았다"""
    cv = Cv(36, 54)
    sandbed(cv, 18, 52, 16, 7, 18651)
    green = [TEAL[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
    x, y = mesh(cv.w, cv.h)

    def limb(pts: list[tuple[float, float, float]], seed: int) -> None:
        one = like(cv)
        tube(one, pts, green, seed, 0.2)
        over(cv, one, TEAL[0])

    limb([(6, 24, 3.4), (6, 32, 3.6), (10, 36, 3.4), (17, 37, 3.0)], 18652)
    limb([(29, 18, 3.2), (29, 28, 3.6), (25, 32, 3.2), (18, 33, 3.0)], 18653)
    limb([(18, 13, 6.8), (18, 30, 7.6), (18, 48, 6.8)], 18654)
    # 세로 골과 가시
    for px in (14, 19, 23):
        for yy in range(16, 48):
            if yy % 5 != 2:
                cv.px(px, yy, LEAF[1] if px < 23 else TEAL[0])
    for i, (px, yy) in enumerate(((16, 27), (21, 31), (16, 36), (21, 41), (16, 45), (12, 31), (12, 40), (25, 36), (5, 28), (29, 24), (8, 35))):
        cv.px(px, yy, IVORY[3]).px(px + (1 if i % 2 else -1), yy + 1, IVORY[2])
    # 꽃
    for px, yy in ((6, 19), (29, 13), (26, 44)):
        one = like(cv)
        one.grid(px - 3, yy - 2, [".p.p.p.", "pprprpp", ".prbrp.", "..rbr..", "...r..."], {"p": ROSE[2], "r": ROSE[1], "b": BRASS[3]})
        over(cv, one)
    # 수영모
    one = like(cv)
    d = np.hypot((x - 18) / 8.6, (y - 13) / 9.5)
    m = (d < 1) & (y <= 14)
    lay(one, clean(np.clip(np.floor(2.7 - (x - 18) / 8 * 1.3 - (y - 9) * 0.12), 0, 3), 1), [BLUE[1], BLUE[2], BLUE[3], BLUE[4]], m)
    lay(one, (x > 21).astype(float), [WHITE, IVORY[2]], m & (np.abs(y - 9 + np.abs(x - 18) * -0.12) < 1.4))
    one.rect(10, 13, 17, 2, BLUE[1]).rect(10, 13, 8, 1, BLUE[3])
    over(cv, one)
    # 물안경
    one = like(cv)
    one.rect(10, 18, 16, 2, NIGHT[1])
    for px in (12, 19):
        one.oval(px, 16, 6, 6, BRASS[2]).oval(px + 1, 17, 4, 4, FOXF[2]).px(px + 2, 18, WHITE)
    over(cv, one)
    cv.rect(16, 24, 5, 1, TEAL[0]).px(15, 23, TEAL[0]).px(21, 23, TEAL[0])
    return ink(cv)


def lighthouse(cv: Cv, cx: float, top: int, foot: int, a: float, b: float, k: int, seed: int, line: str = INK) -> None:
    """붉고 흰 등대. top은 등실 지붕의 꼭대기이고 a, b는 몸의 위아래 반지름이다"""
    x, y = mesh(cv.w, cv.h)
    s = a / 4.0
    room = round(8 * s)
    roof = round(6 * s)
    deck = top + roof + room
    redband = [RED[0], RED[1], RED[2], RED[2], RED[3]]
    drum_shape(cv, cx, deck + 1, foot, a, b, WHITES, seed, 0.25, [(p, p + 0.17, redband) for p in (0.10, 0.44, 0.78)], line)
    # 등실
    one = like(cv)
    hw = a * 0.92
    m = (np.abs(x - cx) <= hw) & (y >= top + roof - 1) & (y < deck)
    core = np.hypot((x - cx + (0.25 if k else -0.35) * a) / (a * 0.9), (y - deck + room * 0.5) / (room * 0.62))
    lay(one, clean(np.clip(np.floor(4.4 - core * (2.2 if k else 3.0)), 0, 4), 1), [FOX[2], FIRE[3], BRASS[3], FIRE[4], WHITE], m)
    for px in (-1, 1):
        q = round(cx + px * hw * 0.5)
        lay(one, x * 0, [FOX[1]], m & (np.round(x) == q))
    over(cv, one, line)
    # 지붕
    one = like(cv)
    m = (y >= top) & (y < top + roof) & (np.abs(x - cx) <= (y - top + 0.6) / roof * (a * 1.18))
    lay(one, np.clip(np.floor(2.3 - (x - cx) / a * 1.5), 0, 3), REDS, m)
    one.rect(round(cx), top - 2, 1, 2, BRASS[2])
    over(cv, one, line)
    # 난간
    one = like(cv)
    w = round(a * 1.45)
    one.rect(round(cx) - w, deck, w * 2 + 1, max(2, round(1.6 * s)), STEEL[2]).rect(round(cx) - w, deck, w + 2, 1, WHITE)
    over(cv, one, line)
    # 문과 창
    dw = max(3, round(b * 0.62))
    dh = round(dw * 1.7)
    px, py = round(cx - dw / 2 - b * 0.12), foot - dh + 1
    one = like(cv)
    one.rect(px, py + 1, dw, dh - 2, TEAL[1]).rect(px + 1, py, dw - 2, 1, TEAL[1]).rect(px, py + 1, 1, dh - 2, TEAL[2]).px(px + dw - 2, py + dh // 2, BRASS[3])
    over(cv, one, line)
    mid = round(deck + (foot - deck) * 0.38)
    cv.rect(round(cx) - 2, mid - 1, 4, 5, line).rect(round(cx) - 1, mid, 2, 3, FIRE[3]).px(round(cx) - 1, mid, FIRE[4])


def lamp(k: int) -> Cv:
    """작은 등대. 두 장이 번갈아 밝고 빛살이 좌우로 돈다"""
    cv = Cv(34, 64)
    sandbed(cv, 17, 62, 13, 8, 18661)
    lighthouse(cv, 17, 4, 59, 5.0, 8.2, k, 18660)
    for i, (px, py) in enumerate(((8, 57), (25, 58), (20, 60))):
        ball(cv, px, py, 3.6 - i * 0.6, 2.9, [ROCK[1], ROCK[2], ROCK[3], ROCK[5]], 18664 + i)
    ink(cv)
    # 빛살은 외곽선 없이 등실 옆에만 짧게 뻗는다
    for side in ((-1, 1) if k else (1,)):
        x0 = 17 + side * 8
        for j, (dy, a, b) in enumerate(((0, 0, 7), (-3, 1, 5), (3, 1, 5))):
            for q in range(a, b):
                if (q + j) % 4 != 3:
                    cv.px(x0 + side * q, 14 + dy + round(dy * q * 0.16), FIRE[4] if j == 0 else BRASS[3])
    return cv


def keep(cv: Cv, cx: float, top: int, foot: int, a: float, b: float, seed: int) -> None:
    """양동이로 찍어 낸 모래 탑. 꼭대기에 총안이 있다"""
    ramp = [DIRT[2], DIRT[3], DIRT[4], PAPER[2], PAPER[3]]
    drum_shape(cv, cx, top, foot, a, b, ramp, seed, 0.8)
    one = like(cv)
    w = round(a) + 1
    one.rect(round(cx) - w, top, w * 2 + 1, 3, DIRT[4]).rect(round(cx) - w, top, w + 1, 3, PAPER[3]).rect(round(cx) - w, top + 2, w * 2 + 1, 1, DIRT[3])
    for px in range(-w, w + 1, 4):
        one.rect(round(cx) + px, top - 3, 3, 3, PAPER[3] if px < 1 else DIRT[4])
    over(cv, one, DIRT[1])


def castle() -> Cv:
    """공들인 모래성. 문 앞에 조개를 깔고 옆에 양동이와 삽을 두었다"""
    cv = Cv(58, 50)
    x, y = mesh(cv.w, cv.h)
    sandbed(cv, 27, 48, 26, 11, 18671)
    keep(cv, 25, 15, 38, 7, 8, 18672)
    ramp = [DIRT[2], DIRT[3], DIRT[4], PAPER[2], PAPER[3]]
    n = fbm(x, y, 5, 3, 18673, 2) - 0.5
    # 성벽
    paint(cv, 2.8 - (x - 25) / 22 + n * 1.6 - (y - 34) * 0.05, ramp, (x >= 9) & (x <= 41) & (y >= 31) & (y <= 44))
    for px in range(9, 41, 6):
        one = like(cv)
        one.rect(px, 28, 4, 4, PAPER[3] if px < 26 else DIRT[4])
        cv.paste(one.copy().outline(DIRT[1]), 0, 0)
    keep(cv, 9, 23, 45, 5, 6, 18674)
    keep(cv, 41, 23, 45, 5, 6, 18675)
    # 문과 창
    one = like(cv)
    one.rect(21, 37, 8, 8, HAIR[1]).rect(22, 35, 6, 2, HAIR[1]).rect(23, 34, 4, 1, HAIR[1])
    cv.paste(one, 0, 0)
    cv.line([(20, 44), (20, 37), (22, 34), (27, 34), (29, 37), (29, 44)], PAPER[3])
    for px, py in ((24, 21), (8, 31), (40, 31)):
        cv.rect(px, py, 2, 4, HAIR[1]).px(px + 2, py + 1, PAPER[3])
    scallop(cv, 20, 25, DIRT[1])
    # 탑마다 꽂은 깃. 한쪽은 잎, 한쪽은 종이
    for px, py, c, d in ((25, 2, BLUE[3], BLUE[2]), (9, 11, ROSE[2], ROSE[1]), (41, 11, TEAL[3], TEAL[2])):
        one = like(cv)
        one.rect(px, py, 1, 10, DIRT[1]).poly([(px + 1, py), (px + 8, py + 2), (px + 1, py + 4)], c).line([(px + 1, py + 4), (px + 7, py + 2)], d)
        over(cv, one)
    # 양동이와 삽
    drum_shape(cv, 50, 36, 47, 5.4, 4.0, REDS, 18676, 0.1, [(0.42, 0.62, [IVORY[1], IVORY[2], IVORY[3], WHITE])])
    one = like(cv)
    one.oval(45, 34, 12, 5, RED[1]).oval(46, 35, 10, 3, PAPER[2]).rect(47, 34, 5, 2, PAPER[3])
    over(cv, one)
    one = like(cv)
    tube(one, [(53, 22, 1.1), (50, 35, 1.1)], [BLUE[1], BLUE[2], BLUE[3], BLUE[4]], 18677, 0.1)
    one.rect(51, 20, 5, 2, BLUE[3])
    over(cv, one)
    return ink(cv)


def curve(pts: Sequence[Pt], n: int = 10) -> list[Pt]:
    """점을 지나는 매끈한 곡선"""
    p = [pts[0], *pts, pts[-1]]
    out: list[Pt] = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * b[i] + (c[i] - a[i]) * t + (2 * a[i] - 5 * b[i] + 4 * c[i] - d[i]) * t * t + (3 * b[i] - a[i] - 3 * c[i] + d[i]) * t**3) for i in (0, 1)))
    return out + [pts[-1]]


def staff(cv: Cv, cx: int, top: int, foot: int, mark: int) -> None:
    """물 높이를 재는 눈금 말뚝. mark에 물이 찰 자리를 묶어 두었다"""
    drum_shape(cv, cx, top, foot, 4.0, 4.4, WHITES, 18700 + cx, 0.2)
    for j, yy in enumerate(range(top + 6, foot - 8, 6)):
        ln = 6 if j % 3 == 0 else 3
        cv.rect(cx - 3, yy, ln, 2, RED[2] if j % 3 == 0 else NIGHT[2]).px(cx - 3 + ln - 1, yy + 1, RED[1] if j % 3 == 0 else NIGHT[1])
    one = like(cv)
    one.poly([(cx - 5, top), (cx, top - 5), (cx + 5, top)], RED[2]).line([(cx - 5, top), (cx - 1, top - 4)], RED[3]).rect(cx - 5, top, 11, 2, RED[1])
    over(cv, one)
    # 바라는 물 높이
    one = like(cv)
    one.rect(cx - 5, mark, 11, 4, BLUE[3]).rect(cx - 5, mark, 6, 1, BLUE[4]).rect(cx - 5, mark + 3, 11, 1, BLUE[2])
    over(cv, one)


def bobber(cv: Cv, cx: float, cy: float, r: float, seed: int, tilt: float = 0.0) -> None:
    """붉고 흰 부표"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / r, (y - cy) / r
    v = ny * math.cos(tilt) - nx * math.sin(tilt)
    m = np.hypot(nx, ny) < 1
    lev = 2.2 - nx * 1.1 - ny * 1.2
    one = like(cv)
    lay(one, clean(np.clip(np.floor(lev), 0, 3), 1), [RED[1], RED[2], FIRE[2], FOX[3]], m)
    lay(one, clean(np.clip(np.floor(lev), 0, 3), 1), [IVORY[1], IVORY[2], IVORY[3], WHITE], m & (np.abs(v) < 0.30))
    over(cv, one)


def flat_sea(cv: Cv, x0: int, x1: int, foot: int, tall: float, split: int, seed: int) -> None:
    """합판을 물결꼴로 오려 세운 바다. 왼쪽만 파랗게 칠했고 split부터는 연필 밑그림이다"""
    x, y = mesh(cv.w, cv.h)
    lam = 25.0
    t = ((x - x0) / lam) % 1
    # 앞으로 기운 물마루
    crest = foot - tall + np.where(t < 0.66, 9 * (1 - np.clip(t / 0.66, 0, 1) ** 1.7), 9 * np.clip((t - 0.66) / 0.34, 0, 1) ** 0.45)
    m = (x >= x0) & (x <= x1) & (y >= crest) & (y <= foot)
    n = fbm(x, y, 7, 3, seed, 2) - 0.5
    d = y - crest
    # 붓이 지나간 끝은 들쭉날쭉하다
    done = x < split + (np.floor(y / 3) * 7 % 5) * 2.4 - 4
    one = like(cv)
    grain = fbm(x, y, 14, 1.5, seed + 1, 2) - 0.5
    lay(one, clean(np.clip(np.floor(2.4 + grain * 2.4 - (d < 1.2) * -0.8), 0, 3), 1), [PAPER[0], PAPER[1], PAPER[2], PAPER[3]], m & ~done)
    lev = 2.6 - d * 0.07 + n * 1.6
    lay(one, clean(np.clip(np.floor(lev), 0, 3), 2), [BLUE[2], BLUE[3], FOXF[2], FOXF[3]], m & done)
    lay(one, x * 0, [WHITE], m & done & (d < 3.0 + n * 3))
    for k, off in enumerate((10, 17, 24)):
        wav = np.abs(d - off - n * 2) < 0.6
        lay(one, x * 0, [WHITE if k == 0 else BLUE[4]], m & done & wav & ((x + k * 9) % 17 < 10))
        lay(one, x * 0, [LEAD], m & ~done & wav & ((x + k * 5) % 9 < 7))
    lay(one, x * 0, [LEAD], m & ~done & (d >= 2) & (d < 3))
    over(cv, one)
    # 이은 자리를 붙인 노란 종이테이프
    for px, py in ((x1 - 28, foot - 14), (x1 - 6, foot - 24)):
        one = like(cv)
        one.poly([(px - 6, py + 2), (px + 5, py - 3), (px + 7, py), (px - 4, py + 5)], BRASS[3]).line([(px - 4, py + 5), (px + 7, py)], BRASS[2])
        over(cv, one, DIRT[1])


def seat() -> Cv:
    """바다가 들어올 자리로 파 놓은 구덩이. 왕이 아래 앞쪽을 가리므로 볼 것은 위와 양옆에 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    cx = 80
    n = fbm(x, y, 12, 5, 18801, 3) - 0.5
    fine = fbm(x, y, 4, 2, 18802, 2) - 0.5
    # 뒤에 세운 합판 바다와 받침
    for px in (104, 128):
        slat_ = like(cv)
        tube(slat_, [(px, 42, 1.8), (px + 11, 66, 1.8)], WOOD, 18803, 0.4)
        over(cv, slat_)
    flat_sea(cv, 22, 138, 70, 36, 84, 18810)
    # 파낸 모래를 둘러 쌓은 둑
    ax, ay = (x - cx) / 78, (y - 98) / 43
    a = np.arctan2(ay, ax)
    lump = np.sin(a * 9) * 0.018 + np.sin(a * 5 + 1) * 0.02
    d = np.hypot(ax, ay) + n * 0.10 + lump
    paint(cv, 3.3 - ax * 1.0 - np.clip(ay, 0, 1) * 1.8 + n * 2.6 + fine * 1.0, SAND, d < 1)
    # 구덩이. 층층이 깎아 내려간다
    steps_ = [(62, 34, 88), (53, 27, 93), (43, 20, 98), (32, 13, 102)]
    for k, (rx, ry, cy) in enumerate(steps_):
        e = np.hypot((x - cx) / rx, (y - cy) / ry) + n * 0.05
        up = y < cy + (0 if k < 3 else 99)
        lo, md, hi = BEDS[(0, 2, 3, 5)[k]]
        # 뒤쪽 벽은 그늘, 앞쪽 턱은 볕을 받는다
        lev = np.where(up, 1.2 + fine * 1.6 - (e > 0.93) * 1.0 + (x - cx) / rx * 0.8, 1.9 + fine * 1.2)
        one = like(cv)
        lay(one, clean(np.clip(np.floor(lev), 0, 2), 1), [lo, md, hi], e < 1)
        lay(one, x * 0, [PAPER[3] if k < 2 else GLOW], (e < 1) & (e > 0.955) & ~up)
        over(cv, one, LACQ[1])
    # 바닥의 젖은 모래와 한 바가지쯤 되는 물
    e = np.hypot((x - cx) / 25, (y - 104) / 8.5) + n * 0.12
    lay(cv, clean((e < 0.94).astype(float) + (e < 0.62), 1), [LACQ[1], BLUE[2], BLUE[3]], e < 1.08)
    cv.rect(70, 101, 9, 1, WHITE).rect(74, 104, 14, 1, BLUE[4]).rect(86, 100, 5, 1, BLUE[4]).rect(67, 106, 7, 1, BLUE[4])
    # 물이 여기까지 찬다고 그어 둔 푸른 선
    for i in range(0, 200):
        q = math.pi + math.pi * i / 199
        if i % 10 < 6:
            px, py = round(cx + 57 * math.cos(q)), round(90 + 30 * math.sin(q))
            cv.rect(px, py, 1, 2, FOXF[2])
    # 둑에 내려놓은 사다리
    for a_, b_ in (((112, 62), (104, 96)), ((122, 64), (114, 98))):
        one = like(cv)
        tube(one, [(*a_, 1.5), (*b_, 1.5)], WOOD, 18820, 0.3)
        over(cv, one)
    for k in range(5):
        one = like(cv)
        tube(one, [(111 - k * 1.7, 69 + k * 6.2, 1.1), (121 - k * 1.7, 71 + k * 6.2, 1.1)], WOOD[1:], 18821, 0.2)
        over(cv, one)
    # 말뚝과 부표를 꿴 줄
    staff(cv, 13, 10, 112, 34)
    staff(cv, 147, 10, 112, 34)
    rope = curve([(17, 14), (48, 22), (80, 25), (112, 22), (143, 14)], 12)
    braid(cv, rope, 1.0, twist=4)
    for i, q in enumerate((6, 15, 24, 33, 42)):
        px, py = rope[q]
        bobber(cv, px, py + 1, 4.8, 18830 + i)
    # 물이 없어 모로 누운 큰 부표
    one = like(cv)
    tube(one, [(37, 78, 1.6), (30, 63, 1.4)], [STEEL[0], STEEL[1], STEEL[2], STEEL[3]], 18840, 0.2)
    one.rect(26, 59, 7, 5, BRASS[2]).rect(26, 59, 4, 2, BRASS[3])
    over(cv, one)
    bobber(cv, 40, 88, 11.5, 18841, 0.45)
    # 파다 꽂아 둔 삽과 양동이
    one = like(cv)
    tube(one, [(139, 74, 1.5), (134, 104, 1.5)], WOOD[1:], 18850, 0.3)
    one.rect(135, 71, 9, 3, WOOD[4]).rect(135, 71, 9, 1, WOOD[5]).poly([(130, 103), (139, 104), (137, 115), (131, 114)], STEEL[2]).line([(131, 104), (132, 113)], STEEL[4])
    over(cv, one)
    sandbed(cv, 134, 118, 9, 7, 18851)
    drum_shape(cv, 20, 116, 134, 8.4, 6.2, [BLUE[1], BLUE[2], BLUE[3], BLUE[4]], 18852, 0.2, [(0.40, 0.58, [IVORY[1], IVORY[2], IVORY[3], WHITE])])
    one = like(cv)
    one.oval(11, 113, 19, 7, BLUE[1]).oval(12, 114, 17, 5, NIGHT[1]).oval(14, 116, 12, 3, FOXF[1])
    over(cv, one)
    star(cv, 100, 128, (FIRE[1], FIRE[2]))
    scallop(cv, 52, 126, DIRT[1])
    scallop(cv, 122, 122, DIRT[1])
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"parasol": parasol(), "float": floats(), "tower": tower(), "boat": boat(), "cactus": cactus(), "lamp0": lamp(0), "lamp1": lamp(1), "castle": castle(), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

SKYLINE = 68  # 수평선
LIGHT = (240, 21)  # 등대의 불


def sky(cv: Cv) -> None:
    """한낮의 파란 하늘. 등대 불빛이 양쪽으로 뻗는다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 60, 6, 19001, 3) - 0.5
    v = y + n * 14
    lev = np.where(y < 4, 0, sum((v > c).astype(float) for c in (14, 50, 70)))
    lay(cv, clean(lev, 2), [BLUE[2], BLUE[3], BLUE[4], STEEL[4]], y < SKYLINE + 1)


def beams(cv: Cv) -> None:
    """등대에서 양쪽으로 뻗는 빛줄기. 멀수록 가로줄로 흩어진다"""
    x, y = mesh(BW, BH)
    dx = np.abs(x - LIGHT[0])
    n = fbm(x, y, 40, 1.2, 19005, 2) - 0.5
    off = np.abs(y - LIGHT[1] - dx * 0.10) / (2.4 + dx * 0.05)
    gone = dx / 175 + n * 0.55
    lay(cv, clean((off < 0.5) * (gone < 0.62) + 0.0, 1), [BLUE[4], STEEL[4]], clean(((off < 1) & (gone < 0.88) & (y > 3)) + 0.0, 1) > 0)


def cloud(cv: Cv, blobs: Sequence[tuple[float, float, float]], foot: float, seed: int, ramp: Sequence[str] = (BLUE[4], STEEL[4], IVORY[3], WHITE)) -> None:
    """뭉게구름. 덩이마다 왼쪽 위가 희고 아래는 하늘빛 그늘이다"""
    x, y = mesh(cv.w, cv.h)
    best, lit = np.full(x.shape, 9.0), np.zeros(x.shape)
    wob = (fbm(x, y, 7, 6, seed, 2) - 0.5) * 0.45
    for bx, by, r in sorted(blobs, key=lambda q: q[1]):
        nx, ny = (x - bx) / r, (y - by) / (r * 0.86)
        d = np.hypot(nx, ny) + wob
        near = d < 1
        best = np.where(near, np.minimum(best, d), best)
        lit = np.where(near, 3.2 - nx * 0.8 - np.clip(ny + 0.1, 0, 1) * 2.4 + wob * 2, lit)
    m = (best < 1) & (y <= foot)
    lay(cv, clean(np.clip(np.floor(lit - (y > foot - 4) * 1.0), 0, 3), 2), list(ramp), m)


def clouds(cv: Cv) -> None:
    cloud(cv, [(98, 58, 10), (112, 50, 13), (130, 42, 15), (150, 38, 13), (166, 46, 13), (184, 54, 11), (200, 60, 8), (146, 54, 15), (122, 58, 12)], 65, 19010)
    cloud(cv, [(290, 58, 9), (306, 49, 12), (324, 40, 15), (345, 38, 14), (364, 46, 13), (382, 54, 11), (398, 59, 8), (336, 54, 15), (358, 57, 12)], 65, 19011)
    cloud(cv, [(176, 14, 6), (187, 11, 7), (199, 14, 6)], 17, 19012)
    cloud(cv, [(282, 15, 5), (292, 12, 6), (303, 15, 5)], 18, 19013)


def paperband(cv: Cv) -> None:
    """수평선의 바다 띠. 붓이 지나간 데까지만 파랗고 나머지는 연필 물결이 그려진 종이다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 9, 2, 19020, 2) - 0.5
    band = (y >= SKYLINE) & (y < SKYLINE + 30)
    lay(cv, x * 0, [IVORY[3]], band)
    lay(cv, x * 0, [IVORY[2]], band & (n > 0.16))
    # 연필로 그은 물결. 모눈까지 그으면 담벼락으로 보인다
    for k, off in enumerate((5, 10, 15)):
        wave = np.abs(y - SKYLINE - off - np.round(1.6 * np.cos((x + k * 3) * math.pi / 8))) < 0.6
        lay(cv, x * 0, [STEEL[2]], band & wave & ((x + k * 17) % 47 < 33))
    done = (x > 296 + (np.floor((y - SKYLINE) / 2) * 11 % 7) * 3.2) & (x < 474)
    done |= x < 26 - (np.floor((y - SKYLINE) / 2) * 5 % 4) * 3
    lay(cv, clean(np.clip(np.floor(1.6 - (y - SKYLINE) * 0.04 + n * 2.6), 0, 2), 1), [BLUE[2], BLUE[3], FOXF[2]], band & done)
    lay(cv, x * 0, [WHITE], band & done & (np.abs(((y - SKYLINE) / 5 + np.sin(x * 0.25) * 0.12) % 1 - 0.5) < 0.12) & (fbm(x, y, 9, 2, 19021, 2) > 0.52))
    cv.rect(0, SKYLINE, BW, 1, LEAD)
    lay(cv, x * 0, [FOXF[3]], done & (y >= SKYLINE) & (y < SKYLINE + 1))


def dune(cv: Cv, base: float, amp: float, lam: float, ph: float, ramp: Sequence[str], seed: int, spray: int) -> np.ndarray:
    """물결처럼 앞으로 기운 언덕 한 겹. 볕 드는 비탈과 그늘진 비탈이 마루에서 갈라진다. 마루의 y를 돌려준다"""
    x, y = mesh(BW, BH)
    # 마루마다 폭과 높이를 흔들어 톱니처럼 보이지 않게 한다
    bend = (fbm(x, x * 0, 70, 9, seed, 2) - 0.5) * 1.3
    big = 0.55 + fbm(x, x * 0, 60, 9, seed + 1, 2) * 0.9
    t = (x / lam + ph + bend) % 1
    up = np.where(t < 0.70, np.sin(np.clip(t / 0.70, 0, 1) * math.pi / 2) ** 1.5, 1 - np.clip((t - 0.70) / 0.30, 0, 1) ** 0.75)
    ridge = np.round(base - amp * up * big)
    d = y - ridge
    m = d >= 0
    # 그늘의 경계는 마루에서 왼쪽 아래로 휘어 내려간다
    q = np.clip(d / (amp * 2.2), 0, 1)
    cut = 0.70 - 0.16 * np.sin(q * math.pi * 1.1) - q * 0.10 + (fbm(x, y, 18, 7, seed + 2, 2) - 0.5) * 0.06
    dark = (t > cut) & (t + q * 0.26 < 1)
    n = fbm(x, y, 26, 2.4, seed + 3, 2) - 0.5
    # 그늘은 마루에 붙은 한 덩어리로 둔다. 가늘게 풀리면 언덕이 아니라 떠 있는 얼룩으로 보인다
    lev = np.where(dark, 0.35 + (t - cut) * 1.9 + q * 0.75 + n * 0.5, 2.9 - q * 0.5 + n * 1.2 + (cut - t < 0.08) * 0.4)
    lay(cv, clean(np.clip(np.floor(lev), 0, 3), 2), list(ramp[:4]), m)
    lay(cv, x * 0, [ramp[4]], m & (d < 1 + (t > 0.45) * (t < 0.74)))
    # 마루에서 물보라처럼 날리는 흰 모래
    r = rng(seed + 4)
    tt, rr = t[0], ridge[0]
    for px in range(3, BW - 3):
        if tt[px] < 0.70 <= tt[(px + 1)] and big[0, px] > 0.6:
            for j in range(spray):
                a, yy = px - 5 + int(r.integers(0, 6)), int(rr[px]) - 1 - int(r.integers(0, 2 + spray // 2))
                ln = int(r.integers(5, 9 + spray * 2))
                for q in range(ln):
                    if r.random() < 1.05 - q / ln:
                        cv.px(a + q, yy - round(q * 0.16), WHITE if q < ln * 0.6 else GLOW)
    return ridge[0]


def whale() -> Cv:
    """모래바다를 헤엄치는 모래 고래. 등의 파라솔과 공, 붙임쪽지까지 왕과 같다. 왼쪽을 본다"""
    cv = Cv(138, 92)
    x, y = mesh(cv.w, cv.h)
    line = 82
    n = fbm(x, y, 9, 4, 19101, 2) - 0.5
    # 꼬리
    one = like(cv)
    tube(one, [(108, 88, 7), (116, 72, 4.6), (117, 60, 3.2)], HIDE, 19102, 0.4)
    over(cv, one)
    one = like(cv)
    one.poly([(round(a), round(b)) for a, b in curve([(117, 63), (110, 58), (101, 47), (103, 43), (112, 47), (118, 54), (125, 45), (134, 39), (136, 43), (130, 55), (121, 63)], 6)], WHITE)
    m = alpha(one)
    paint(cv, 3.2 - (x - 106) * 0.06 - (y - 46) * 0.05 + n * 1.2, HIDE, m)
    # 몸
    top = np.interp(x[0], *zip(*curve([(6, 84), (7, 66), (13, 55), (26, 47), (44, 42), (64, 44), (82, 53), (96, 66), (106, 82), (108, 86)], 8)))
    body = (x >= 6) & (x <= 107) & (y >= top[None, :]) & (y <= line + 4)
    q = (y - top[None, :]) / np.maximum(line + 4 - top[None, :], 1)
    paint(cv, 4.0 - q * 2.9 - np.clip((x - 60) / 50, 0, 1) * 0.9 + n * 1.3, HIDE, body)
    # 흰 턱과 주름, 웃는 입
    lip = np.interp(x[0], (6, 18, 30, 37, 40), (71, 72, 71, 68, 64))[None, :]
    # 흰 턱은 입꼬리에서 가슴으로 비스듬히 넓어진다
    jaw = body & (y > lip) & (x < 39 + np.clip((y - 66) / 16, 0, 1) ** 1.5 * 11)
    pleat = (y - lip - x * 0.10) % 4 < 1
    lay(cv, np.clip(np.floor(3.4 - (x - 6) * 0.035 - pleat * 1.5), 0, 3), [IVORY[1], IVORY[2], IVORY[3], WHITE], jaw)
    cv.line([(39, 66), (41, 71), (45, 77), (50, 84)], NIGHT[1])
    cv.line([(6, 71), (18, 72), (30, 71), (37, 68), (40, 64)], INK)
    # 눈과 볼, 모래 눈썹. 왕의 순한 눈처럼 윗눈꺼풀이 반쯤 내려왔다
    one = like(cv)
    one.oval(42, 56, 12, 11, NIGHT[2]).oval(44, 58, 9, 7, IVORY[3]).rect(44, 57, 9, 2, NIGHT[3]).rect(45, 59, 4, 5, NIGHT[0]).rect(46, 60, 2, 2, WHITE)
    over(cv, one, NIGHT[1])
    cv.line([(42, 53), (46, 51), (51, 51), (55, 54)], PAPER[3], 2).rect(44, 68, 6, 2, ROSE[1])
    # 등을 덮은 모래
    drip = top[None, :] + 4 + 4 * np.abs(np.sin(x * 0.26)) * (np.sin(x * 0.11) > -0.3) + n * 3
    paint(cv, 3.0 - (y - top[None, :]) * 0.28 + n * 1.4, [PAPER[1], PAPER[2], PAPER[3], GLOW], body & (x > 45) & (x < 92) & (y < drip), DIRT[2])
    # 붙임쪽지
    one = like(cv)
    one.poly([(72, 62), (81, 61), (82, 71), (73, 72)], BRASS[3]).line([(74, 66), (76, 65), (78, 66), (80, 65)], BLUE[2]).line([(74, 69), (76, 68), (78, 69), (80, 68)], BLUE[2])
    over(cv, one)
    # 파라솔과 공
    one = like(cv)
    tube(one, [(64, 24, 1.3), (62, 44, 1.4)], WHITES, 19103, 0.1)
    over(cv, one)
    canopy(cv, 63, 27, 18, 13, 0.08)
    beachball(cv, 86, 50, 6.4)
    # 숨구멍에서 뿜은 모래
    one = like(cv)
    # 위에서 뭉게뭉게 퍼진다. 방울을 떼어 두면 구슬로, 가는 갈래로 늘어뜨리면 야자수로 보인다
    puffs = [(24, 14, 7), (15, 17, 5.5), (32, 16, 5), (8, 22, 4), (37, 20, 3.4), (20, 20, 5), (28, 20, 5), (6, 27, 2.4)]
    puffs += [(24, yy, 2.4 + max(0, 32 - yy) * 0.22) for yy in range(24, 34, 2)]
    cloud(one, puffs, 48, 19104, (PAPER[1], PAPER[3], GLOW, WHITE))
    tube(one, [(24, 30, 3.0), (24, 47, 2.4)], [PAPER[1], PAPER[3], GLOW, WHITE], 19105, 0.3)
    over(cv, one)
    cv.outline()
    # 떨어지는 모래알은 테 없이 흩뿌린다
    for a, b in ((6, 41), (43, 40), (14, 33), (34, 34), (17, 5), (31, 6), (4, 30), (44, 29), (37, 11), (10, 12), (12, 43), (37, 44)):
        cv.rect(a, b, 2, 1, PAPER[3]).px(a + 1, b + 1, PAPER[1])
    # 왕과 같은 두 콧망울
    one = like(cv)
    one.oval(17, 45, 7, 5, NIGHT[2]).oval(24, 45, 7, 5, NIGHT[2]).rect(19, 45, 3, 1, NIGHT[4]).rect(26, 45, 3, 1, NIGHT[4])
    over(cv, one)
    # 모래에 잠긴 아래는 앞의 흰 모래가 덮는다
    return cv.rect(0, 87, cv.w, 5, None)


def surf(cv: Cv, cx: float, foot: float, rx: float, tall: float, seed: int) -> None:
    """물살을 가르듯 솟은 흰 모래. 코앞과 꼬리에서 높이 인다"""
    x, y = mesh(cv.w, cv.h)
    s = np.clip((x - cx) / rx, -1, 1)
    n = fbm(x, y, 8, 5, seed, 2) - 0.5
    slow = fbm(x, x * 0, 26, 9, seed + 1, 2)
    sandy = [DIRT[4], PAPER[2], PAPER[3], GLOW, WHITE]
    lift = 0.52 + 0.55 * np.exp(-(((s - 0.80) / 0.16) ** 2)) + 0.40 * np.exp(-(((s + 0.66) / 0.18) ** 2))
    top = foot - (1 - s**4) ** 0.8 * (tall * lift + np.sin(x * 0.19 + slow * 7) * 1.5)
    m = (np.abs((x - cx) / rx) < 1) & (y >= top) & (y <= foot + n * 2)
    d = y - top
    # 양 끝에서 말려 넘어오는 물마루. 뿌리는 뒤이어 칠하는 모래에 묻힌다
    for at, r, way in ((cx + rx * 0.85, 5.0, -1), (cx - rx * 0.72, 4.6, 1)):
        base = foot - tall * (0.98 if way < 0 else 0.74)
        hook = [(at - way * r * 1.9, base + 9), (at - way * r * 1.1, base - r * 0.3), (at - way * r * 0.1, base - r * 0.95), (at + way * r * 0.8, base - r * 0.5), (at + way * r * 0.75, base + r * 0.2)]
        line_ = curve(hook, 6)
        one = like(cv)
        tube(one, [(a, b, r * (0.80 - 0.60 * i / (len(line_) - 1))) for i, (a, b) in enumerate(line_)], sandy[1:], seed + 5 + way, 0.4)
        over(cv, one, DIRT[2])
    paint(cv, 3.9 - d * 0.18 + n * 1.8, sandy, m, DIRT[2])
    # 왕 앞의 모래처럼 가로로 흐르는 결
    for k, off in enumerate((4, 8)):
        run_ = np.abs(d - off - np.sin(x * 0.23 + k * 2) * 1.2) < 0.6
        lay(cv, x * 0, [DIRT[4]], m & run_ & ((x + k * 11) % 27 < 17))


def bather(cv: Cv, cx: int, foot: int, kind: int) -> None:
    """바다를 기다리는 아이. 튜브를 끼고 모자를 썼다. 15x20"""
    fur = [(IVORY[1], IVORY[3]), (FOX[1], FOX[2]), (STEEL[1], STEEL[2]), (DIRT[2], DIRT[4]), (LEAF[2], LEAF[4]), (HAIR[2], HAIR[3])][kind % 6]
    tint = [(RED[2], IVORY[3]), (BLUE[2], BLUE[4]), (BRASS[2], IVORY[3]), (TEAL[1], TEAL[3]), (ROSE[1], IVORY[3]), (FIRE[1], FOX[3])][kind % 6]
    one = Cv(17, 23)
    lo, hi = fur
    ears = [((5, 0, 2, 6), (10, 0, 2, 6)), ((4, 3, 3, 3), (10, 3, 3, 3)), ((3, 3, 4, 4), (10, 3, 4, 4)), ((4, 4, 3, 3), (10, 4, 3, 3)), ((4, 3, 4, 4), (9, 3, 4, 4)), ((3, 6, 3, 5), (11, 6, 3, 5))][kind % 6]
    for a, b, w, h in ears:
        one.rect(a, b, w, h, hi).rect(a + w - 1, b + 1, 1, h - 1, lo)
    one.oval(4, 5, 9, 8, hi).rect(11, 7, 2, 4, lo)
    # 수영모
    if kind % 2:
        one.rect(5, 4, 7, 3, tint[0]).rect(4, 6, 9, 1, tint[1])
    one.rect(5, 12, 7, 8, hi).rect(10, 13, 2, 7, lo).rect(5, 20, 2, 2, lo).rect(10, 20, 2, 2, lo)
    one.outline()
    tube_ = Cv(17, 23)
    tube_.oval(2, 13, 13, 6, tint[0])
    for a in (4, 9, 13):
        tube_.rect(a, 13, 2, 6, tint[1])
    m = alpha(like(tube_).oval(2, 13, 13, 6, WHITE))
    arr = np.array(tube_.im)
    arr[~m] = 0
    tube_.im = Image.fromarray(arr, "RGBA")
    one.paste(tube_.outline(), 0, 0)
    one.rect(6, 8, 1, 2, INK).rect(10, 8, 1, 2, INK).rect(8, 10, 1, 1, INK)
    paste_in(cv, one, cx - 8, foot - 21)


def bigbrush(cv: Cv) -> None:
    """칠하다 두고 간 큰 붓과 물감통. 띠의 파란 데가 여기서 끊긴다"""
    one = like(cv)
    tube(one, [(330, 42, 1.6), (314, 66, 2.8), (308, 75, 2.6)], [LACQ[1], LACQ[2], LACQ[3], LACQ[4], FOX[2]], 19201, 0.2)
    over(cv, one)
    one = like(cv)
    tube(one, [(309, 73, 3.2), (305, 79, 3.8)], [BRASS[0], BRASS[1], BRASS[2], BRASS[3]], 19202, 0.2)
    over(cv, one)
    one = like(cv)
    tube(one, [(304, 80, 4.2), (300, 87, 5.0), (296, 94, 1.4)], [BLUE[1], BLUE[2], BLUE[3], FOXF[2]], 19203, 0.6)
    over(cv, one)
    drum_shape(cv, 322, 84, 98, 7, 6, WHITES, 19204, 0.2, [(0.35, 0.8, [BLUE[1], BLUE[2], BLUE[3], BLUE[4]])])
    one = like(cv)
    one.oval(314, 81, 16, 6, STEEL[3]).oval(315, 82, 14, 4, BLUE[3]).rect(317, 83, 6, 1, FOXF[2])
    over(cv, one)
    cv.rect(328, 86, 2, 6, BLUE[3]).px(328, 92, BLUE[3])


def shore_line() -> np.ndarray:
    """모래바다가 밀려와 멈춘 자리"""
    x = np.arange(BW, dtype=float)
    s = np.abs(x - 240) / 240
    return 110 + s**2 * 10 + 3.0 * np.abs(np.sin(x * math.pi / 58 + 0.4)) * -1 + (fbm(x, x * 0, 13, 5, 19301, 2) - 0.5) * 4


def ground(cv: Cv) -> None:
    """싸우는 모래밭. 가운데는 조용하고 바람 자국은 양옆과 앞에 둔다"""
    x, y = mesh(BW, BH)
    edge = shore_line()[None, :]
    e = y - edge
    land = e >= 0
    d = np.maximum(y - 62, 1)
    u, v = (x - 240) / d * 100, 9000 / d
    far = np.hypot((x - 240) / 200, (y - 176) / 78)
    n = fbm(u, v, 30, 4.2, 19310, 3) - 0.5
    g = fbm(u, v, 15, 1.6, 19311, 2) - 0.5
    lay(cv, clean((n + g * 0.4 > 0.06).astype(float), 3), [FOX[3], PAPER[2]], land)
    rim = np.clip(far - 0.86, 0, 1) * 2.0 + n * 1.0
    lay(cv, clean((rim > 0.44).astype(float), 3), [DIRT[5], DIRT[4]], land & (clean((rim > 0.16) + 0.0, 3) > 0))
    # 바람 자국. 줄마다 군데군데 끊기고 마루 아래가 밝다
    ph = (v * 0.36 + n * 3.4 + np.sin(u / 22) * 0.45) % 1
    keep_ = g + np.clip(far - 0.55, 0, 0.6) * 0.42 > 0.12
    lay(cv, x * 0, [DIRT[4]], land & (clean((keep_ & (ph < 0.16) & (far > 0.80)) + 0.0, 2) > 0))
    lay(cv, x * 0, [DIRT[5]], land & (clean((keep_ & (ph < 0.14) & (far <= 0.80)) + 0.0, 2) > 0))
    lay(cv, x * 0, [PAPER[3]], land & (clean((keep_ & (ph >= 0.16) & (ph < 0.27) & (far > 0.62)) + 0.0, 2) > 0))
    # 밀려와 멈춘 모래의 끝. 물거품 대신 흰 모래가 쌓였다
    lay(cv, x * 0, [DIRT[4]], land & (e >= 3) & (e < 5 + g * 4))
    lay(cv, x * 0, [WHITE], (e >= -1) & (e < 1.6 + n * 2))
    lay(cv, x * 0, [PAPER[3]], (e >= 1.6 + n * 2) & (e < 3.4 + n * 3))
    lay(cv, x * 0, [DIRT[3]], (e >= -2) & (e < -1))


def sandwave(flip: bool) -> Cv:
    """화면 끝에서 넘어오다 굳은 큰 모래 파도. 안쪽 면을 따라 층이 휘어 오른다"""
    w, h = 124, 186
    cv = Cv(w, h)
    x, y = mesh(w, h)
    k = 0.80 if flip else 0.86
    tip = (100 * k, 62 if flip else 52)
    # 마루에서 발치까지의 안쪽 면
    face = curve([(tip[0], tip[1]), (84 * k, 47 if flip else 38), (64 * k, 50 if flip else 42), (47 * k, 68 if flip else 62), (39 * k, 92), (43 * k, 118), (58 * k, 140), (84 * k, 154), (116 * k, 160)], 8)
    back_ = curve([(tip[0], tip[1]), (97 * k, 36 if flip else 26), (76 * k, 19 if flip else 8), (48 * k, 14 if flip else 3), (20 * k, 20 if flip else 10), (-2, 34 if flip else 26)], 8)
    body = like(cv).poly([(round(a), round(b)) for a, b in back_ + [(-2, 168), (60 * k, 170), (116 * k, 163)] + face[::-1]], WHITE)
    m = alpha(body)
    # 안쪽 면까지의 거리로 층을 나눈다
    d = np.full(x.shape, 999.0)
    along = np.zeros(x.shape)
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(face, face[1:])):
        vx, vy = x1 - x0, y1 - y0
        t = np.clip(((x - x0) * vx + (y - y0) * vy) / max(vx * vx + vy * vy, 1e-6), 0, 1)
        e = np.hypot(x - x0 - vx * t, y - y0 - vy * t)
        near = e < d
        d, along = np.where(near, e, d), np.where(near, i + t, along)
    n = fbm(x, y, 16, 16, 19401 + flip, 3) - 0.5
    fine = fbm(along * 2.2, d, 4, 1.4, 19403 + flip, 2) - 0.5
    q = d + n * 7
    marks = [0, 6, 13, 18, 28, 33, 44, 52, 66, 72, 88, 999]
    kinds = [0, 2, 3, 1, 5, 0, 2, 4, 3, 2, 5]
    for i, kind in enumerate(kinds):
        a, b = marks[i], marks[i + 1]
        lev = 1.5 + fine * 1.7 + (q - a < 1.8) * 0.8 - (b - q < 2.0) * 0.9 - np.clip((y - 120) / 60, 0, 1) * 0.6 + np.clip((40 - y) / 40, 0, 1) * 0.6
        lay(cv, clean(np.clip(np.floor(lev), 0, 2), 1), BEDS[kind], m & (q >= a) & (q < b))
    lay(cv, x * 0, [BEDS[0][1]], m & (q < 0))
    # 말려 들어간 안쪽의 그늘
    lay(cv, x * 0, [LACQ[1]], m & (d < 1.6) & (along < 34))
    # 등성이에 쌓인 밝은 모래
    ridge = np.full(w, 999.0)
    for a, b in back_:
        i = int(np.clip(round(a), 0, w - 1))
        ridge[i] = min(ridge[i], b)
    known = np.nonzero(ridge < 999)[0]
    ridge = np.interp(np.arange(w), known, ridge[known])
    cap = y - ridge[None, :] - 5 - np.abs(np.sin(x * 0.21 + flip)) * 4 - n * 6
    paint(cv, 3.2 - (y - ridge[None, :]) * 0.25 + n * 1.5, [PAPER[1], PAPER[2], PAPER[3], GLOW, WHITE], m & (cap < 0) & (x < 92 * k), LACQ[3])
    cv.outline()
    # 부서지는 마루. 흰 모래가 갈퀴처럼 뭉쳐 앞으로 쏟아진다
    r = rng(19410 + flip)
    foam = like(cv)
    puffs: list[tuple[float, float, float]] = []
    for i in range(0, 30):
        a, b = back_[i]
        puffs.append((a + r.uniform(-3, 2), b + r.uniform(-1, 4), r.uniform(4.5, 8.0) * (1 - i / 46)))
    for i in range(0, 12, 2):
        a, b = face[i]
        puffs.append((a, b - 2, r.uniform(4, 6) * (1 - i / 26)))
    # 앞으로 굽은 갈퀴. 길이와 굵기가 저마다 다르다
    for i, (at, ln, bend) in enumerate(((0, 12, 4), (4, 9, 6), (9, 13, 8), (14, 7, 6), (19, 8, 7))):
        a, b = back_[at]
        for s in range(ln):
            q = s / ln
            puffs.append((a + bend * math.sin(q * 2.4), b + s * 1.15, 4.4 * (1 - q) ** 0.8 + 0.8))
    cloud(foam, puffs, 999, 19420 + flip, (PAPER[1], PAPER[3], GLOW, WHITE))
    foam.outline()
    cv.paste(foam, 0, 0)
    # 발치는 모래밭에 묻힌다
    n2 = fbm(x, y, 15, 5, 19450 + flip, 2) - 0.5
    # 파도의 발치가 가는 꼬리로 남지 않게, 안쪽 면이 땅과 만나는 데까지 모래를 쌓아 덮는다
    skirt = np.interp(x / k, (0, 30, 44, 56, 70, 84, 124), (148, 143, 130, 135, 143, 151, 163)) + n2 * 6
    a = np.array(cv.im)
    a[(y >= skirt) | (x > 92 * k) & (y > 125)] = 0
    cv.im = Image.fromarray(a, "RGBA")
    lay(cv, clean(np.clip(np.floor(2.6 - (y - skirt) * 0.10 + n2 * 2.4), 0, 3), 2), [DIRT[4], DIRT[5], PAPER[2], PAPER[3]], (y >= skirt) & (y < 177 - x * 0.16 + n2 * 10) & (x < 112 * k + n2 * 20))
    # 튀어 흩어지는 모래알
    for _ in range(26):
        a, b, s = tip[0] + r.uniform(-24, 20), tip[1] + r.uniform(2, 46), int(r.integers(1, 4))
        i, j = int(a), int(b)
        if i < w - 4 and np.array(cv.im)[j, i, 3] == 0:
            cv.rect(i, j, s, s, WHITE).px(i + s - 1, j + s - 1, PAPER[1])
    # 박힌 조개와 불가사리
    for i, (a, b) in enumerate(((14, 74), (22, 112), (8, 138))):
        if i % 2 == flip:
            star(cv, a, b, (FIRE[1], FIRE[2]), LACQ[1])
        else:
            scallop(cv, a, b, LACQ[1])
    return cv.flip() if flip else cv


def castshade(cv: Cv, cx: float, foot: float, rx: float, ry: float) -> None:
    """한낮의 짧은 그림자"""
    x, y = mesh(BW, BH)
    d = np.hypot((x - cx - rx * 0.12) / rx, (y - foot) / ry) + (fbm(x, y, 9, 2, 19501, 2) - 0.5) * 0.3
    lay(cv, (d < 0.86).astype(float), [DIRT[4], DIRT[3]], clean((d < 1) + 0.0, 1) > 0)


FARSAND = [DIRT[4], PAPER[2], PAPER[3], GLOW, WHITE]
MIDSAND = [LACQ[4], FOX[2], FOX[3], PAPER[3], WHITE]


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    clouds(cv)
    beams(cv)
    paperband(cv)
    # 바다 띠는 언덕 너머로 여남은 px만 보인다. 언덕이 겹겹이라야 모래바다로 읽힌다
    dune(cv, 87, 9, 62, 0.35, FARSAND, 19025, 3)
    dune(cv, 94, 11, 92, 0.10, [DIRT[4], FOX[3], PAPER[3], GLOW, WHITE], 19030, 4)
    # 등대가 선 언덕
    x, y = mesh(BW, BH)
    n = fbm(x, y, 14, 4, 19040, 2) - 0.5
    knoll = 92 + ((x - 240) / 58) ** 2 * 12 + n * 2
    paint(cv, 2.9 - (x - 240) / 34 - (y - knoll) * 0.04 + n * 1.8, MIDSAND, (np.abs(x - 240) < 62) & (y >= knoll) & (y < 116), None)
    lighthouse(cv, 240, 7, 95, 7.4, 13.5, 1, 19050)
    for i, (px, py, r) in enumerate(((222, 96, 6), (258, 97, 7), (230, 99, 4.5), (250, 100, 4.5))):
        ball(cv, px, py, r, r * 0.72, [ROCK[1], ROCK[2], ROCK[3], ROCK[5]], 19060 + i)
    dune(cv, 102, 13, 126, 0.52, MIDSAND, 19070, 5)
    bigbrush(cv)
    paste_in(cv, whale().flip(), 93, 17)
    surf(cv, 160, 106, 74, 14, 19080)
    for i, px in enumerate((342, 359, 377, 394)):
        bather(cv, px, 103 + (i % 2) * 2, i + 1)
    dune(cv, 116, 9, 160, 0.30, MIDSAND, 19090, 3)
    ground(cv)
    left, right = sandwave(False), sandwave(True)
    paste_in(cv, left, 0, 2)
    paste_in(cv, right, BW - right.w, 2)
    for one, px, foot, rx in ((tower(), 34, 190, 22), (lamp(1), 78, 168, 14), (castle(), 38, 236, 30), (cactus(), 408, 170, 17), (parasol(), 446, 192, 30), (boat(), 444, 235, 30)):
        castshade(cv, px, foot - 2, rx, 5)
        standing(cv, one, px, foot)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
# 이 사냥터에는 길이 없지만 규격의 타일을 확인하려고 왕이 없는 지도에만 깐다
WAY = {(5, 6), (5, 7), (5, 8), (6, 8), (6, 9), (5, 9), (6, 6), (6, 7), (6, 10), (6, 11), (6, 12), (5, 10), (5, 11), (5, 12)} | {(i, j) for i in range(7, 15) for j in (6, 9)} | {(13, 7), (13, 8), (14, 7), (14, 8), (14, 10), (14, 11), (14, 12)}


def mob(k: int) -> Image.Image:
    return cell(f"mobs_{ID}.png", 0, (0, 2, 3, 4, 5, 1)[k % 6], 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리"""
    box = json.loads((SHEETS / "boss_sandwhale.json").read_text(encoding="utf-8"))
    return cell("boss_sandwhale.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(19900)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    way = set() if king else {p for p in WAY if not solid(*p)}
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
        ("seat", 11, 3), ("parasol", 5, 3), ("lamp0", 7, 3), ("tower", 15, 5), ("lamp1", 16, 7), ("float", 4, 6), ("cactus", 15, 9), ("boat", 4, 9), ("castle", 12, 9), ("parasol", 8, 9), ("float", 12, 10))]
    things.append((chest(False).im, 11, 7))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 6), (9, 7), (6, 6), (7, 8)))]
    things += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (15, 10), (12, 7), (4, 8)))]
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
    cv, r = Cv(T * 24, T * 8), rng(19950)
    for j in range(8):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 11 else f"{ID}_path{r.integers(4)}" if i < 16 else f"{ID}_top{r.integers(2)}"], i * T, j * T)
    return cv


def gather(out: Path) -> None:
    """미리보기를 한 장에 모은다"""
    ims = {n: Image.open(out / f"{n}.png") for n in ("map", "map_seat", "tiles", "battle", "battle_king", "bg", "props")}
    gap = 12
    cols = ("map", "map_seat", "tiles"), ("battle", "battle_king", "bg", "props")
    left = max(ims[n].width for n in cols[0])
    big = Image.new("RGB", (left + gap + max(ims[n].width for n in cols[1]), max(sum(ims[n].height + gap for n in c) for c in cols)), NIGHT[0])
    for names, x0 in zip(cols, (0, left + gap)):
        at = 0
        for n in names:
            big.paste(ims[n], (x0, at))
            at += ims[n].height + gap
    big.save(out / "all.png")


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("path", 4)) for i in range(n)} | {f"{ID}_edge{i}" for i in range(1, 16)}
PROP_SIZES = {"parasol": (58, 56), "float": (46, 32), "tower": (42, 66), "boat": (58, 36), "cactus": (36, 54), "lamp0": (34, 64), "lamp1": (34, 64), "castle": (58, 50), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=FOX[3])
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
    save(tim, f"tiles_{ID}.png", tpos)
    save(pim, f"props_{ID}.png", ppos)
    save(back.im, f"bg_{ID}.png")


if __name__ == "__main__":
    main()
