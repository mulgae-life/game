"""도깨비 고개(보름달 밤 고갯길)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/region_goblin.py [미리보기 폴더]
- 출력: public/assets/의 tiles_goblin·props_goblin(png, json)과 bg_goblin.png
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, save
from world import (BH, BW, HORIZON, T, alpha, check, clean, clipped, fbm, flat_top, foliage, ground_uv, ink, lay, mesh,
                   paste_in, pebble, rim, rng, rock_field, rock_levels, spots, stone, tile_noise, tube, vnoise)

NIGHT, LEAF, TEAL, STEEL, HAIR = PAL["night"], PAL["leaf"], PAL["teal"], PAL["steel"], PAL["hair"]
IVORY, ROCK, DIRT, PAPER = PAL["ivory"], PAL["rock"], PAL["dirt"], PAL["paper"]
RED, BLUE, FOXF, BRASS, PURPLE = PAL["red"], PAL["blue"], PAL["foxfire"], PAL["brass"], PAL["purple"]

# 달빛 아래의 색 단계. 어두운 색부터
TURF = [LEAF[0], TEAL[0], LEAF[1], TEAL[1], TEAL[2]]
CLIFF_N = [NIGHT[0], NIGHT[1], STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
STONE_N = [STEEL[0], STEEL[1], IVORY[0], STEEL[2], IVORY[1], IVORY[2]]
ROAD = [STEEL[0], STEEL[1], HAIR[2], ROCK[3], IVORY[1]]
WOOD_N = [HAIR[0], HAIR[1], DIRT[0], HAIR[2], ROCK[3], ROCK[4]]


# ---------------------------------------------------------------- 타일

TUFTS = [
    ["l..", "ml.", ".md"],
    ["..l", ".lm", "dm."],
    ["l.l", "mlm", ".d."],
    [".l", "lm", "d."],
    ["l..l", ".lm.", ".md."],
]


def tuft(cv: Cv, x: int, y: int, k: int, bright: bool = False) -> None:
    c = {"l": TURF[4], "m": TURF[3], "d": TURF[0]} if bright else {"l": TURF[3], "m": TURF[3], "d": TURF[0]}
    cv.grid(x, y, TUFTS[k % len(TUFTS)], c)


def grain(cu: int, cv_: int, common: int, var: int) -> np.ndarray:
    """가로로 누운 얼룩. 가장자리는 모든 변종이 같은 값을 써서 이어진다"""
    x, y = mesh(T, T)
    a = vnoise(x * cu / T, y * cv_ / T, rng(common).random((cv_, cu)))
    b = vnoise(x * cu / T, y * cv_ / T, rng(common, var + 1).random((cv_, cu)))
    w = rim(reach=3)
    return a * (1 - w) + b * w


def turf(var: int) -> Cv:
    """달빛 풀밭. 밝기가 같은 두 초록을 잘게 섞어 칸마다 얼룩이 도드라지지 않게 한다"""
    cv = Cv(T, T)
    lay(cv, clean((grain(5, 8, 1011, var) > 0.56).astype(float), 2), [TEAL[0], LEAF[1]])
    # 결을 따라 누운 그늘
    lay(cv, np.zeros((T, T)), [LEAF[0]], clean((grain(6, 12, 1012, var) > 0.80).astype(float)) > 0)
    # 가장자리를 넘지 않는 풀잎만 찍는다
    for i, (x, y) in enumerate(spots(1100 + var, 9, 0, T - 3, 5.0)):
        tuft(cv, x, y, i + var, bright=i == 0 and var % 3 == 0)
    return cv


def extra(var: int) -> Cv:
    cv = turf(var + 6)
    if var == 0:
        # 달맞이꽃
        for i, (x, y) in enumerate([(4, 13), (9, 9), (10, 15), (16, 12), (15, 5)]):
            cv.dots([(x + 1, y + 3), (x + 1, y + 4), (x, y + 4)], TURF[0])
            if i in (1, 3):
                cv.dots([(x + 1, y), (x, y + 1), (x + 2, y + 1), (x + 1, y + 2)], BRASS[3]).px(x + 1, y + 1, BRASS[1])
            else:
                cv.dots([(x, y + 1), (x + 1, y)], BRASS[3]).px(x + 1, y + 1, BRASS[2])
    else:
        # 도라지꽃과 잔돌
        for i, (x, y) in enumerate([(7, 5), (12, 8), (6, 11), (17, 14)]):
            cv.dots([(x + 1, y + 3), (x + 1, y + 4), (x + 2, y + 4)], TURF[0])
            cv.dots([(x, y), (x + 2, y), (x + 1, y + 1), (x, y + 1), (x + 2, y + 1)], PURPLE[3]).dots([(x + 1, y + 2)], PURPLE[2])
        pebble(cv, 11, 16, [STEEL[0], STEEL[1], IVORY[0], STEEL[2]], big=True)
    return cv


def road(var: int, plain: bool = False) -> Cv:
    cv = Cv(T, T)
    lay(cv, clean((grain(4, 9, 1023, var) > 0.72).astype(float), 2), [HAIR[2], ROCK[3]])
    for i, (x, y) in enumerate(spots(1231 + var, 5, 1, T - 6, 6)):
        if i == 0 and not plain and var % 2 == 0:
            pebble(cv, x, y, [STEEL[0], ROCK[2], ROCK[4], IVORY[1]], big=var == 0)
        elif i == 1 and not plain:
            pebble(cv, x, y, [ROCK[2], HAIR[2], ROCK[3], ROCK[4]])
        else:
            cv.line([(x, y), (x + 2 + i % 3, y)], ROCK[2]).line([(x + 1, y + 1), (x + 2 + i % 2, y + 1)], ROCK[3])
    if var == 3 and not plain:
        tuft(cv, 15, 6, 2)
    return cv


def road_edge(mask: int) -> Cv:
    """풀밭과 닿는 쪽이 풀로 덮인 흙길. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽"""
    cv, g = road(mask % 4, plain=True), turf(mask % 6)
    x, y = mesh(T, T)
    n = tile_noise(6, 1033, mask)
    wob = 3.0 + (n - 0.5) * 9
    near = np.full(x.shape, 99.0)
    for bit, d in ((1, y), (2, T - 1 - x), (4, T - 1 - y), (8, x)):
        if mask & bit:
            near = np.minimum(near, d)
    # 두 변이 만나는 모서리는 둥글린다
    for bits, (cx, cy) in ((3, (16, 7)), (6, (16, 16)), (12, (7, 16)), (9, (7, 7))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 8 - np.hypot(x - cx, y - cy)), near)
    grass = clean((near < wob).astype(float)) > 0
    arr, top = np.array(cv.im), np.array(g.im)
    arr[grass] = top[grass]
    lip = ~grass & (np.roll(grass, 1, 0) | np.roll(grass, 1, 1)) & (x > 0) & (y > 0)
    cv.im = Image.fromarray(arr, "RGBA")
    return lay(cv, x * 0, [ROCK[1]], lip)


# 칸마다 되풀이되는 돌의 밝기가 고르게 나오는 시드
CLIFF_SEED = 2232


def moss_noise(h: int, common: int, var: int) -> np.ndarray:
    """좌우와 위아래로 이어지는 이끼 무늬"""
    x, y = mesh(T, h)
    q = h // 6
    a = vnoise(x / 6, y / 6, rng(common).random((q, 4)))
    b = vnoise(x / 6, y / 6, rng(common, var + 1).random((q, 4)))
    d = np.minimum(np.minimum(x, T - 1 - x), np.abs(y - h / 2) if h > T else np.minimum(y, h - 1 - y))
    w = np.clip(d / 4, 0, 1)
    return a * (1 - w) + b * w


def cliff_top(var: int) -> Cv:
    """벼랑 위 바위. 걸을 수 있는 풀밭과 헷갈리지 않게 돌결을 드러내고 틈에만 이끼를 둔다"""
    cv = Cv(T, T)
    tone, edge, dx, dy = rock_field(T, T, 8, 8, 1331, var, (0,))
    lay(cv, clean(rock_levels(tone, edge, dx, dy, spread=1.6)), [NIGHT[0], NIGHT[0], NIGHT[1], NIGHT[1], STEEL[0], STEEL[1]])
    n = tile_noise(3, 1335, var)
    m = (edge < 0.08 + tone * 0.18) | (n > 0.80)
    lay(cv, clean((n > 0.62).astype(float)), [LEAF[0], TEAL[0]], m)
    for i, (x, y) in enumerate(spots(1352 + var, 9, 0, T - 3, 4.2)):
        if m[y + 1, x + 1]:
            cv.grid(x, y, TUFTS[i % 5], {"l": TEAL[1] if i % 4 == 0 else TEAL[0], "m": TEAL[0], "d": NIGHT[0]})
    return cv


def cliff_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸(24x48)을 한 번에 그려 위아래 칸으로 나눈다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    tone, edge, dx, dy = rock_field(T, h, 12, 12, CLIFF_SEED, var, (2,))
    lev = rock_levels(tone, edge, dx, dy, spread=1.7, slope=1.9) + np.interp(y, [0, 8, 24, 40, 48], [1.0, 0.8, 0.4, -0.5, -1.1])
    lev = np.where(edge < 0.08, np.minimum(lev, 0.9), np.clip(lev, 1, 4.9))
    lay(cv, clean(np.floor(lev)), CLIFF_N)
    # 이끼: 돌 윗면과 틈에서 번진다
    n = moss_noise(h, 1045, var)
    m = clean(((n - dy * 0.35 + (edge < 0.2) * 0.10 > 0.72) & (y < 44)).astype(float), 2) > 0
    lay(cv, clean((lev > 2.2).astype(float) + (lev > 3.4)), [LEAF[0], TEAL[0], TEAL[1]], m)

    # 윗입술: 양 끝 높이를 고정해 이웃 칸과 이어진다
    r = rng(CLIFF_SEED, 7, var)
    lip = [4] + [int(v) for v in r.integers(2, 8, 7)] + [4]
    top = np.round(np.interp(np.arange(T), np.linspace(0, T, 9), lip)).astype(int)
    for i in range(T):
        jag = int(top[i]) + (1 if (i * 7 + var * 3) % 5 < 2 else 0)
        cv.rect(i, 0, 1, jag, TEAL[0]).px(i, 0, TEAL[1]).px(i, 1, TEAL[1] if (i + var) % 4 else TEAL[0])
        cv.px(i, jag - 1, TEAL[1] if i % 3 else TEAL[2]).rect(i, jag, 1, 2, NIGHT[0])

    foot = [42] + [int(v) for v in r.integers(40, 45, 5)] + [42]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        for j in range(int(bot[i]), h):
            cv.px(i, j, NIGHT[0] if j == bot[i] else LEAF[0] if j < 46 else TEAL[0])
    pebble(cv, int(r.integers(1, 9)), 41, [NIGHT[0], STEEL[0], STEEL[1], STEEL[2]], big=True)
    pebble(cv, int(r.integers(12, 20)), 43, [NIGHT[0], STEEL[0], STEEL[1], STEEL[2]])
    for i, bx in enumerate((1, 6, 11, 15, 20)):
        tuft(cv, bx + var % 2, 44 + (i + var) % 2, i % 4)
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"gfloor{i}": turf(i) for i in range(6)} | {f"gextra{i}": extra(i) for i in range(2)}
    out |= {f"gpath{i}": road(i) for i in range(4)} | {f"gedge{i}": road_edge(i) for i in range(1, 16)}
    out |= {f"gtop{i}": cliff_top(i) for i in range(2)}
    for i in range(3):
        out[f"gface{i}"], out[f"gbase{i}"] = cliff_column(i)
    return out


# ---------------------------------------------------------------- 소품

# 장승 몸에 쓴 글씨. 위에서 아래로 천하대장군, 지하여장군
GLYPHS = {
    "天": ["#####", "..#..", "#####", ".#.#.", "#...#"],
    "地": ["#..#.", "##.##", "#.###", "#..#.", "##.##"],
    "下": ["#####", "..#..", "..##.", "..#.#", "..#.."],
    "大": ["..#..", "#####", "..#..", ".#.#.", "#...#"],
    "女": [".#...", "#####", ".#.#.", "..#..", ".#.##"],
    "將": ["#.###", "###.#", "#.##.", "#####", "#..#."],
    "軍": ["#####", "..#..", ".###.", "#####", "..#.."],
}


def jangseung(who: int, line: bool = True) -> Cv:
    cv = Cv(24, 64)
    w = [DIRT[0], DIRT[1], HAIR[2], DIRT[2], DIRT[3], DIRT[4], PAPER[2]] if who == 0 else [HAIR[0], HAIR[1], HAIR[2], ROCK[3], ROCK[4], ROCK[5], PAPER[2]]
    # 통나무 몸
    cv.rect(5, 30, 14, 33, w[3]).rect(5, 30, 2, 33, w[4]).rect(16, 30, 2, 33, w[2]).rect(18, 30, 1, 33, w[1])
    cv.rect(8, 33, 7, 29, w[5]).rect(8, 33, 1, 29, w[6]).rect(15, 33, 1, 29, w[2]).rect(5, 62, 14, 1, w[0])
    for i, ch in enumerate("天下大將軍" if who == 0 else "地下女將軍"):
        cv.grid(9, 33 + i * 6, GLYPHS[ch], {"#": INK if who == 0 else RED[0]})
    # 머리: 몸보다 넓고 턱이 둥글다
    cv.poly([(4, 10), (19, 10), (21, 14), (21, 25), (18, 31), (5, 31), (2, 25), (2, 14)], w[3])
    cv.poly([(17, 10), (19, 10), (21, 14), (21, 25), (18, 31), (15, 31), (18, 26), (18, 14)], w[2])
    cv.line([(20, 14), (20, 26), (17, 31)], w[1]).line([(5, 11), (3, 14), (3, 25), (6, 30)], w[4])
    cv.line([(5, 32), (18, 32)], w[0])
    if who == 0:
        # 사모: 앞턱, 뒤로 솟은 봉우리, 양옆 뿔
        cv.rect(1, 5, 4, 3, HAIR[1]).rect(19, 5, 4, 3, HAIR[0]).rect(1, 5, 4, 1, HAIR[2]).rect(19, 5, 4, 1, HAIR[2])
        cv.poly([(8, 1), (15, 1), (17, 4), (17, 8), (6, 8), (6, 4)], HAIR[1]).line([(8, 1), (13, 1)], HAIR[3]).line([(7, 3), (7, 6)], HAIR[2]).rect(15, 3, 2, 5, HAIR[0])
        cv.rect(4, 7, 16, 4, HAIR[0]).rect(5, 7, 13, 1, HAIR[2]).rect(4, 8, 3, 3, HAIR[1])
        cv.rect(11, 8, 2, 2, BRASS[2]).px(11, 8, BRASS[3])
    else:
        # 가르마 탄 머리, 비녀, 족두리
        cv.poly([(4, 15), (3, 11), (6, 6), (10, 4), (13, 4), (17, 6), (20, 11), (19, 15), (16, 12), (12, 10), (11, 10), (7, 12)], HAIR[0])
        cv.line([(5, 10), (9, 5)], HAIR[2]).line([(5, 12), (10, 8)], HAIR[1]).line([(18, 11), (14, 8)], HAIR[1])
        cv.rect(8, 2, 8, 4, RED[1]).rect(8, 2, 7, 1, RED[2]).rect(9, 1, 6, 1, RED[2]).rect(15, 3, 1, 3, RED[0]).dots([(9, 4), (11, 3), (14, 4)], BRASS[3])
        cv.rect(1, 9, 3, 2, BRASS[2]).rect(20, 9, 3, 2, BRASS[1]).px(1, 9, BRASS[3])
    # 왕방울 눈. 눈동자는 가운데로 몰린다
    for ex, pu in ((4, 7), (13, 15)):
        cv.oval(ex, 13, 7, 7, INK).oval(ex + 1, 14, 5, 5, IVORY[3]).rect(ex + 1, 18, 5, 1, IVORY[2]).px(ex + 1, 18, INK).px(ex + 5, 18, INK)
        cv.rect(pu, 15, 2, 3, INK)
    if who == 0:
        cv.line([(3, 14), (6, 11), (9, 12), (10, 14)], w[0]).line([(20, 14), (17, 11), (14, 12), (13, 14)], w[0])
    # 미간에서 콧방울까지 내려오는 큰 코와 볼 주름
    cv.poly([(11, 13), (12, 13), (14, 20), (15, 22), (14, 23), (9, 23), (8, 22), (9, 20)], w[4]).line([(11, 13), (10, 20)], w[6]).rect(9, 21, 2, 1, w[6])
    cv.line([(13, 15), (14, 20), (15, 21), (15, 22)], w[1]).rect(12, 21, 2, 1, w[3]).line([(9, 24), (14, 24)], w[0]).dots([(10, 23), (13, 23)], w[0])
    if who == 0:
        cv.line([(4, 22), (6, 22), (7, 23)], w[1]).line([(19, 22), (17, 22), (16, 23)], w[1])
        cv.poly([(4, 24), (6, 25), (17, 25), (19, 24), (18, 29), (16, 30), (7, 30), (5, 29)], INK)
        cv.rect(6, 26, 12, 2, IVORY[3]).dots([(8, 26), (8, 27), (11, 26), (11, 27), (14, 26), (14, 27)], IVORY[0]).rect(8, 29, 8, 1, RED[1])
        cv.dots([(6, 28), (6, 29), (17, 28), (17, 29)], IVORY[3])
    else:
        cv.rect(3, 21, 4, 3, RED[2]).rect(17, 21, 4, 3, RED[1])
        cv.poly([(6, 25), (8, 26), (15, 26), (17, 25), (15, 30), (8, 30)], INK)
        cv.rect(8, 27, 8, 1, IVORY[3]).dots([(10, 27), (13, 27)], IVORY[1]).rect(9, 29, 6, 1, RED[2])
    # 갈라진 나뭇결, 밑동의 이끼와 풀
    cv.line([(6, 36), (6, 42)], w[2]).line([(7, 47), (7, 54)], w[2]).line([(17, 40), (17, 49)], w[1])
    for i, ln in enumerate((3, 5, 2, 4, 1, 2, 1, 1, 2, 1, 3, 2, 4, 3)):
        cv.rect(5 + i, 63 - ln, 1, ln, TEAL[0]).px(5 + i, 63 - ln, TEAL[1])
    for x, k in ((2, 1), (5, 2), (16, 2), (19, 0)):
        tuft(cv, x, 60, k)
    return ink(cv) if line else cv


PINES = [
    # 가지 순서: 줄기, 뿌리 둘, 곁가지 셋 / 뒤쪽 잎, 앞쪽 잎
    ([[(30, 69, 5.5), (31, 60, 4.2), (25, 50, 3.8), (18, 42, 3.4), (19, 32, 3), (26, 24, 2.5), (28, 12, 1.8)], [(23, 70, 1.6), (29, 64, 3)], [(38, 70, 1.6), (32, 64, 3)],
      [(22, 47, 2.4), (33, 43, 1.8), (42, 39, 1.5)], [(19, 38, 2.2), (11, 34, 1.5)], [(24, 27, 2), (38, 25, 1.4)]],
     [(27, 17, 14, 7, -0.3), (39, 30, 10, 5, -0.3)],
     [(43, 38, 11, 6, -0.02), (11, 32, 10, 6, 0.02), (40, 23, 13, 6.5, 0.0), (15, 18, 12, 6.5, 0.04), (30, 9, 15, 7.5, 0.06)]),
    ([[(20, 69, 5.5), (19, 58, 4.4), (24, 48, 3.8), (32, 38, 3.4), (34, 28, 3), (31, 14, 1.8)], [(13, 70, 1.6), (18, 64, 3)], [(29, 70, 1.6), (22, 64, 3)],
      [(27, 45, 2.4), (16, 40, 1.8), (10, 37, 1.5)], [(33, 34, 2.2), (44, 32, 1.5)], [(33, 24, 2), (20, 22, 1.4)]],
     [(30, 16, 15, 7, -0.3), (22, 32, 8, 5, -0.3)],
     [(12, 36, 11, 6, 0.0), (44, 31, 11, 6.5, -0.04), (18, 21, 13, 6.5, 0.04), (41, 17, 12, 6, -0.02), (29, 9, 14, 7.5, 0.06)]),
]


def pine(var: int, line: bool = True) -> Cv:
    """달밤 소나무. 0은 왼쪽으로 휘었다가 서고 1은 오른쪽으로 휜다"""
    cv = Cv(56, 72)
    bark = [HAIR[0], HAIR[1], ROCK[1], HAIR[2], ROCK[4]]
    needles = [NIGHT[1], LEAF[0], TEAL[0], TEAL[1], TEAL[2]]
    limbs, back, front = PINES[var]
    foliage(cv, back, needles, 1071, ragged=0.34, cell=(1.8, 3.2), rough=0.45, flat=0.62)
    for k, pts in enumerate(limbs):
        tube(cv, pts, bark, 1072 + k + var * 40, 1.2 if k == 0 else 0.9)
    foliage(cv, front, needles, 1078 + var * 40, ragged=0.34, cell=(1.8, 3.2), rough=0.45, flat=0.62)
    return ink(cv) if line else cv


def plume(cv: Cv, x: float, y: float, ln: float, lean: float, cols: tuple[str, str, str]) -> None:
    """멀리 보이는 억새 이삭. 활처럼 휜 등에서 가는 털이 아래로 흘러내린다. cols는 어두운 색부터"""
    px, py, ang, n = x, y, -math.pi / 2 + lean, round(ln * 1.15)
    for i in range(n):
        t = i / max(1, n - 1)
        hair = ln * 0.42 * math.sin(math.pi * (0.12 + 0.80 * t)) * (1 if i % 3 else 0.55)
        for k in range(round(hair), -1, -1):
            u = k / max(1, hair)
            c = cols[2] if k == 0 or (u < 0.4 and t > 0.45) else cols[1] if u < 0.75 else cols[0]
            cv.px(round(px + k * 0.72), round(py + k * (0.45 + t * 0.55)), c)
        px, py = px + math.cos(ang), py + math.sin(ang)
        ang += (0.5 + 1.6 * t) / n


def ear(cv: Cv, x: float, y: float, ln: float, lean: float, cols: tuple[str, str, str]) -> None:
    """가까이서 보는 억새 이삭. 바람에 깃발처럼 누운 등에서 가는 털이 흘러내린다. cols는 어두운 색부터"""
    px, py, ang, n = float(x), float(y), -math.pi / 2 + lean, round(ln * 2)
    for i in range(n):
        t = i / (n - 1)
        hair = 0.8 + ln * 0.25 * math.sin(math.pi * min(1.0, 0.12 + 0.9 * t)) * (1.0, 0.35, 1.15, 0.5)[i // 2 % 4]
        for k in range(round(hair), -1, -1):
            u = k / hair
            c = cols[2] if u < 0.4 else cols[1] if u < 0.75 else cols[0]
            cv.px(round(px + k * 0.45), round(py + k * 0.9), c)
        px, py = px + 0.5 * math.cos(ang), py + 0.5 * math.sin(ang)
        ang += 2.0 * t / n + 0.35 / n


def leaf(cv: Cv, x: float, y: float, out: float, ln: float, cols: tuple[str, str]) -> None:
    """밑동은 굵고 끝은 가늘게 처지는 억새 잎. cols는 어두운 색부터"""
    for i in range(41):
        t = i / 40
        px, py = x + out * (0.3 * t + 0.7 * t**1.8), y - ln * math.sin(t * 1.85)
        fat = 2 if t < 0.35 else 1
        cv.rect(round(px), round(py), fat, 1, cols[1]).px(round(px) + fat - 1, round(py), cols[0] if fat > 1 else cols[1])


REEDS = [
    # 앞쪽 잎 (벌어짐, 길이, 밝기), 이삭 (x, y, 기울기, 길이). 뒤에서 앞으로
    ([(-10, 12, 1), (13, 12, 1), (-6, 9, 2), (8, 10, 2), (2, 12, 2), (-11, 7, 2), (13, 7, 2)],
     [(12, 11, 0.05, 10), (5, 13, -0.15, 9), (18, 14, 0.4, 9), (8, 18, 0.1, 9), (14, 19, 0.35, 9)]),
    ([(-9, 13, 1), (13, 10, 1), (-7, 8, 2), (9, 11, 2), (3, 10, 2), (13, 6, 2)],
     [(8, 11, 0.0, 10), (15, 13, 0.3, 10), (3, 17, -0.2, 8), (12, 19, 0.3, 8)]),
]

# 뒤쪽 이삭 (x, y, 기울기, 길이)
DIM = [[(9, 9, 0.1, 7), (2, 17, -0.1, 7), (16, 10, 0.3, 7), (20, 19, 0.4, 7)], [(5, 11, 0.0, 7), (12, 9, 0.2, 7), (18, 17, 0.4, 8)]]


def reed(var: int, line: bool = True) -> Cv:
    """억새 한 포기. 촘촘한 잎 덤불 위로 이삭이 솟아 오른쪽으로 눕는다"""
    cv = Cv(28, 32)
    blades, ears = REEDS[var]
    tone = [(LEAF[0], TEAL[0]), (TEAL[0], TEAL[1]), (TEAL[1], TEAL[2])]
    # 뒤쪽 잎. 이삭 사이를 메워 손가락처럼 갈라져 보이지 않게 한다
    r = rng(1390, var)
    for k in range(17):
        out = -9 + k * 1.2
        leaf(cv, 11.5 + out * 0.3, 30, out, 17 - abs(out - 1) * 0.55 + r.uniform(-2.5, 2.5), tone[0 if k % 3 else 1])
    # 뒤에 선 흐린 이삭
    for sx, sy, lean, ln in DIM[var]:
        cv.line([(round(11 + (sx - 11) * 0.5), 24), (sx, sy)], TEAL[0])
        ear(cv, sx, sy, ln, lean, (STEEL[0], STEEL[1], STEEL[2]))
    for sx, sy, _, _ in ears:
        cv.line([(round(11 + (sx - 11) * 0.5), 24), (sx, sy)], PAPER[0])
    for out, ln, c in blades:
        leaf(cv, 11.5 + out * 0.25, 30, out, ln, tone[c])
    for sx, sy, lean, ln in ears:
        one = Cv(28, 32)
        ear(one, sx, sy, ln, lean, (IVORY[0], IVORY[2], IVORY[3]))
        # 겹친 이삭의 테두리는 먹선 대신 잎 그늘색으로 가른다
        lay(cv, np.zeros((32, 28)), [LEAF[0]], alpha(one.copy().outline()) & alpha(cv))
        cv.paste(one, 0, 0)
    return ink(cv) if line else cv


def stonetower(line: bool = True) -> Cv:
    cv = Cv(28, 36)
    for i, (cx, cy, rx, ry) in enumerate([(7, 30, 6, 4.4), (20, 30, 7, 4.6), (13.5, 30.5, 6, 4), (9.5, 23.5, 7, 4.2), (19, 24, 6, 4),
                                          (14, 18, 8, 3.8), (13, 12.6, 6, 3.3), (14.5, 8, 4.4, 2.8), (13.8, 4.2, 2.8, 2.4)]):
        one = Cv(28, 36)
        stone(one, cx, cy, rx, ry, 1400 + i, STONE_N, facet=5, bias=0.25, flat=0.85)
        lay(cv, np.zeros((36, 28)), [INK], alpha(one.copy().outline()) & alpha(cv))
        cv.paste(one, 0, 0)
    # 소원 쪽지 대신 끼워 둔 이끼
    cv.dots([(5, 27), (6, 27), (7, 27), (6, 28), (22, 27), (23, 27), (23, 28), (9, 15), (10, 15), (10, 16)], TEAL[1])
    cv.dots([(5, 26), (22, 26), (9, 14)], TEAL[2])
    return ink(cv) if line else cv


def wheel(cv: Cv, cx: float, cy: float, rad: float, gap: float) -> None:
    """바퀴. gap 각도 언저리의 테가 부서져 없다"""
    x, y = mesh(cv.w, cv.h)
    d = np.hypot(x - cx, y - cy) / rad
    ang = np.arctan2(y - cy, x - cx)
    whole = np.abs(np.angle(np.exp(1j * (ang - gap)))) > 0.36
    lay(cv, x * 0, [INK], (d < 0.84) & whole)
    for k in range(3):
        a = k * math.pi / 3 + 0.26
        ex, ey = rad * 0.8 * math.cos(a), rad * 0.8 * math.sin(a)
        cv.line([(round(cx - ex), round(cy - ey)), (round(cx + ex), round(cy + ey))], WOOD_N[5])
    lit = np.cos(ang + 2.3)
    lay(cv, 3 + (lit > -0.2) * 1.0 + (lit > 0.6) - (lit < -0.75), WOOD_N, (d < 1.03) & (d > 0.80) & whole)
    cv.oval(round(cx) - 2, round(cy) - 2, 5, 5, WOOD_N[2]).rect(round(cx) - 1, round(cy) - 1, 3, 3, WOOD_N[5]).px(round(cx) + 1, round(cy) + 1, WOOD_N[3])


def cart(line: bool = True) -> Cv:
    """끌채를 땅에 떨군 달구지. 바퀴 테가 부서졌고 짚단이 실려 있다"""
    cv = Cv(40, 32)
    tilt = lambda x: round(20 - (x - 10) * 0.20)
    # 짚단: 난간 위로 솟고 지푸라기가 삐져나온다
    foliage(cv, [(30, 9, 7, 4, -0.05), (17, 12, 7, 4, 0.0), (24, 9, 8, 4.5, 0.12)], [DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]], 1420, ragged=0.4, cell=(4.5, 1.4), rough=0.6, flat=1.0)
    for x0, y0, x1, y1 in ((13, 9, 11, 7), (19, 6, 17, 4), (28, 5, 30, 3), (35, 8, 37, 6)):
        cv.line([(x0, y0), (x1, y1)], PAPER[2])
    # 끌채 두 가닥과 멍에
    cv.line([(4, 25), (13, 19)], WOOD_N[2]).line([(1, 28), (12, 22)], WOOD_N[5], 1).line([(1, 29), (12, 23)], WOOD_N[3])
    cv.line([(2, 23), (5, 30)], WOOD_N[4]).line([(3, 23), (6, 30)], WOOD_N[2])
    # 널빤지 옆판. 널 사이는 어둡고 앞쪽 한 장은 떨어져 나갔다
    for i, px in enumerate(range(10, 38, 4)):
        top = tilt(px) - 7 + (3 if i == 2 else 0)
        if i != 1:
            cv.rect(px, top, 3, tilt(px) + 2 - top, WOOD_N[3]).rect(px, top, 1, tilt(px) + 2 - top, WOOD_N[4]).rect(px, top, 3, 1, WOOD_N[5])
        cv.rect(px + 3, tilt(px) - 5, 1, 7, WOOD_N[0])
    for px in (10, 36):
        cv.rect(px, tilt(px) - 9, 2, 11, WOOD_N[4]).rect(px + 1, tilt(px) - 8, 1, 10, WOOD_N[2]).px(px, tilt(px) - 9, WOOD_N[5])
    # 짐칸 바닥 들보
    cv.poly([(9, tilt(9) + 1), (38, tilt(38) + 1), (38, tilt(38) + 4), (9, tilt(9) + 4)], WOOD_N[3])
    cv.line([(9, tilt(9) + 1), (38, tilt(38) + 1)], WOOD_N[5]).line([(9, tilt(9) + 4), (38, tilt(38) + 4)], WOOD_N[1])
    one = Cv(40, 32)
    wheel(one, 26, 21.5, 8.6, 0.75)
    lay(cv, np.zeros((32, 40)), [INK], alpha(one.copy().outline()) & alpha(cv))
    cv.paste(one, 0, 0)
    # 떨어져 나온 바퀴 테와 널
    cv.line([(36, 30), (38, 28)], WOOD_N[5]).line([(9, 30), (15, 29)], WOOD_N[4])
    return ink(cv) if line else cv


FIRES = [[
    "......a.....",
    ".....aa.....",
    ".....ab..a..",
    "....abb.....",
    "....abba....",
    "...abbba....",
    "...abbbba...",
    "..abbcbbba..",
    ".abbccbbba..",
    ".abbcccbbba.",
    ".abcccwccba.",
    ".abccwwwcba.",
    ".abbcwwwcba.",
    "..abbcwcba..",
    "...aabbaa...",
], [
    ".....a......",
    "..a..aa.....",
    ".....aba....",
    ".....abba...",
    "....abbba...",
    "...abbbba...",
    "..aabbbbaa..",
    "..abbccbba..",
    "..abbcccbba.",
    ".abbccccbba.",
    ".abccwwccba.",
    ".abcwwwwcba.",
    ".abbcwwccba.",
    "..abbcccba..",
    "...aabbaa...",
], [
    ".......a....",
    ".......a....",
    "...a..aba...",
    "...aa.aba...",
    "...abaabba..",
    "..abbabbba..",
    "..abbbbbba..",
    "..abbbcbbba.",
    ".abbbccbbba.",
    ".abbcccccba.",
    ".abccwwccba.",
    ".abcwwwwcba.",
    ".abbcwwccba.",
    "..abbcccba..",
    "...aabbaa...",
]]


def dokfire(i: int, line: bool = True) -> Cv:
    cv = Cv(16, 24)
    cv.grid(2, 7, FIRES[i], {"a": BLUE[2], "b": BLUE[3], "c": FOXF[2], "w": FOXF[3]})
    # 위로 흩어지는 불티
    for x, y in ([(11, 6), (4, 3)], [(10, 3), (4, 6)], [(9, 1), (3, 4)])[i]:
        cv.px(x, y, BLUE[3])
    return cv


def props() -> dict[str, Cv]:
    out = {"jangseung0": jangseung(0), "jangseung1": jangseung(1), "pinenight0": pine(0), "pinenight1": pine(1), "reed0": reed(0), "reed1": reed(1),
           "stonetower0": stonetower(), "mooncart0": cart()}
    return out | {f"dokfire{i}": dokfire(i) for i in range(3)}


# ---------------------------------------------------------------- 전투 배경

MOON = (246, 37, 26)


def ridge(cv: Cv, pts: list[tuple[int, int]], seed: int, rough: float, cols: tuple[str, str, str], mist: float) -> np.ndarray:
    """산줄기 한 겹. cols는 능선의 달빛, 몸, 골짜기 안개"""
    x, y = mesh(BW, BH)
    px, py = zip(*pts)
    line = np.interp(np.arange(BW), px, py)
    k = np.hanning(15) / np.hanning(15).sum()
    line = np.convolve(np.pad(line, 7, mode="edge"), k, "valid")
    line = np.round(line + (fbm(x, x * 0, 13, 9, seed, 3)[0] - 0.5) * rough)[None, :]
    depth = y - line
    slope = np.gradient(line[0])[None, :]
    n = fbm(x + depth * 0.6, y, 9, 13, seed + 1, 3)
    # 달 쪽으로 기운 비탈에만 달빛이 얹힌다
    face = np.sign(MOON[0] - x) * slope
    lit = (depth < 1.6) | ((n - np.clip(depth, 0, 40) * 0.012 + np.clip(face, -0.4, 0.4) * 0.22) > 0.60)
    lev = np.where(lit, 0, 1)
    lev = np.where(depth + (n - 0.5) * 16 > mist, 2, lev)
    lay(cv, clean(lev.astype(float), 3), list(cols), depth >= 0)
    return line[0]


def sky(cv: Cv) -> None:
    x, y = mesh(BW, BH)
    n = fbm(x, y, 60, 5, 1500, 3)
    mx, my, mr = MOON
    d = np.hypot((x - mx) * 0.8, y - my)
    lay(cv, x * 0, [NIGHT[1]])
    # 달무리와 산 위의 뿌연 빛. 가로로 흩어진 가장자리. 위쪽은 눌러 그림 끝에 닿기 전에 끝낸다
    up = np.clip(my - y, 0, None)
    halo = np.hypot((x - mx) * 0.8, y - my - up) + (n - 0.5) * (44 - up * 0.9)
    lay(cv, x * 0, [NIGHT[2]], clean(((halo < 66) | (y + (n - 0.5) * 26 > 50)).astype(float), 3) > 0)
    lay(cv, x * 0, [NIGHT[3]], clean((np.hypot(x - mx, y - my - up * 0.3) + (n - 0.5) * 12 < mr + 11).astype(float), 3) > 0)
    r = rng(1501)
    for _ in range(90):
        sx, sy = int(r.integers(0, BW)), int(r.integers(0, 56))
        if sy > 2 and d[sy, sx] > 84 - sy * 0.2:
            cv.px(sx, sy, [NIGHT[4], NIGHT[4], STEEL[3], STEEL[4]][int(r.integers(4))])
    for sx, sy in ((40, 14), (122, 26), (158, 8), (372, 12), (438, 30), (404, 44)):
        cv.dots([(sx - 1, sy), (sx + 1, sy), (sx, sy - 1), (sx, sy + 1)], NIGHT[4]).px(sx, sy, IVORY[3])
    # 보름달
    inside = np.hypot(x - mx, y - my)
    m = fbm(x, y, 11, 10, 1503, 2)
    face = 2.0 - (m > 0.58) - ((x - mx) + (y - my) > mr * 1.05)
    face = np.where((x - mx) + (y - my) < -mr * 0.35, np.maximum(face, 2 - (m > 0.68)), face)
    lay(cv, clean(np.clip(face, 0, 2), 3), [IVORY[2], PAPER[3], IVORY[3]], inside < mr + 0.3)
    # 달 앞을 지나는 구름
    c = fbm(x, y, 70, 5, 1504, 3)
    for cx, cy, w, h in ((205, 50, 60, 5), (352, 27, 62, 4), (70, 34, 80, 5), (420, 20, 60, 4), (140, 15, 44, 3)):
        e = np.hypot((x - cx) / w, (y - cy) / h) + (c - 0.5) * 1.5
        lay(cv, clean((e < 0.62).astype(float), 2), [NIGHT[2], NIGHT[3]], clean((e < 0.95).astype(float), 2) > 0)
        near = (e < 0.72) & (y < cy) & (d < 74)
        lay(cv, x * 0, [NIGHT[4]], clean(near.astype(float), 2) > 0)


def far_pines(cv: Cv, line: np.ndarray, seed: int, body: str, lit: str, xs: range, keep: float) -> None:
    """능선 위에 선 먼 소나무"""
    r = rng(seed)
    for bx in xs:
        x0 = bx + int(r.integers(-4, 5))
        if not 6 < x0 < BW - 6 or r.random() > keep:
            continue
        y0, ht = int(line[x0]) + 3, int(r.integers(9, 17))
        cv.rect(x0, y0 - ht + 2, 1, ht, body)
        for k in range(int(r.integers(2, 4))):
            w = int(r.integers(4, 7)) + k * 2
            cx, cy = x0 + int(r.integers(-3, 4)), y0 - ht + k * 4
            cv.oval(cx - w // 2, cy, w + 1, 4, body).rect(cx - w // 2 + 1, cy, w // 2, 1, lit)


def reed_band(cv: Cv, y0: float, size: float, seed: int, gap: float, cols: tuple[str, str, str], stem: str, hole: float) -> None:
    """한 줄로 늘어선 억새. 가운데 고갯길은 비운다"""
    r = rng(seed)
    xx = -4.0
    while xx < BW + 4:
        if abs(xx - 240 + r.uniform(-8, 8)) > hole:
            h = size * r.uniform(0.8, 1.15) * (0.8 + 0.5 * math.sin(xx * 0.05 + seed) ** 2)
            by = y0 + r.uniform(-1.5, 1.5)
            ln = max(3, round(h * 0.45))
            sway = r.uniform(0.0, 0.4)
            cv.line([(round(xx - 1), round(by)), (round(xx), round(by - h + ln * 0.8))], stem)
            for _ in range(2):
                k = r.uniform(-0.45, 0.45)
                cv.line([(round(xx), round(by)), (round(xx + k * h * 0.5), round(by - h * 0.42))], stem if r.random() < 0.6 else TEAL[1])
            plume(cv, xx, by - h + ln * 0.8, ln, sway, cols)
        xx += gap * r.uniform(0.5, 1.5)


def ground(cv: Cv) -> np.ndarray:
    """달빛 풀밭과 고개를 넘어온 흙길"""
    x, y = mesh(BW, BH)
    u, v, _ = ground_uv()
    g = fbm(u, v, 22, 4, 1530, 3)
    seam = HORIZON + np.round(fbm(x, x * 0, 3, 9, 1533, 1) * 3)
    # 두 초록은 밝기가 같아 결만 남고, 그늘은 가장자리로 갈수록 짙다
    side = np.clip(np.abs(x - 240) / 240, 0, 1) ** 2
    lev = 1 + (fbm(u, v, 9, 2.2, 1534, 2) > 0.55).astype(float) - (g < 0.27 + side * 0.10)
    lay(cv, clean(np.where(y < 102 + g * 9, 0, lev), 2), TURF, y >= seam)
    # 달빛이 스친 풀결
    glint = fbm(u, v, 13, 1.4, 1535, 2) + 0.10 * np.exp(-(((x - 240) / 150) ** 2)) - np.clip((y - 105) / 135, 0, 1) * 0.06
    lay(cv, x * 0, [TURF[3]], clean(((glint > 0.79) & (y > 106)).astype(float)) > 0)
    # 길: 고개에서 좁게 내려와 앞마당에서 넓어진다
    t = np.clip((y - 90) / 62, 0, 1)
    mid = 240 + np.sin(t * 3.4) * 9 * (1 - t)
    half = 9 + 165 * t ** 2.1
    n = fbm(u, v, 16, 4, 1531, 3) - 0.5
    lane = 1 - np.abs(x - mid) / half + n * 0.75 * np.clip(t * 1.4, 0.25, 1)
    yard = 1.05 - ((x - 240) / 196) ** 2 - ((y - 178) / 41) ** 2 + n * 1.1
    wear = np.where(y < 150, np.maximum(np.minimum(lane, 1), yard), yard)
    d = fbm(u, v, 22, 3, 1532, 3)
    lay(cv, x * 0, [TURF[0]], (y >= seam) & (wear > 0.14) & (wear <= 0.28))
    dirt = clean(((wear > 0.28) & (y >= seam)).astype(float), 3) > 0
    lay(cv, clean((d > 0.27) + (d > 0.64).astype(float), 2), [ROCK[2], HAIR[2], ROCK[3]], dirt)
    return wear


def scatter(cv: Cv, wear: np.ndarray) -> None:
    """풀포기와 자갈. 가운데 닳은 자리에는 드물다"""
    r = rng(1540)
    yy = 101.0
    while yy < BH + 8:
        s = (yy - 60) / 45
        gap = 7 + s * 8
        xx = r.uniform(-gap, 0)
        while xx < BW:
            px, py = int(xx), int(yy + r.uniform(-1.6, 1.6) * s)
            w = wear[min(max(py, 0), BH - 1), min(max(px, 0), BW - 1)]
            if w < 0.1 and r.random() < 0.6:
                size = max(1, round(s * r.uniform(0.7, 1.3)))
                for k in range(-size, size + 1):
                    ln = max(1, round(size * 1.7 - abs(k) * 0.9 + r.uniform(-0.6, 0.6)))
                    for j in range(ln):
                        cv.px(px + k + round(k * j * 0.16), py - j, TURF[0] if j < ln * 0.35 else TURF[3])
            elif w > 0.45 and r.random() < 0.08:
                k = max(1, round(s * 0.8))
                cv.oval(px, py, k * 2 + 2, k + 1, ROAD[1]).oval(px, py - 1, k * 2, k + 1, ROAD[3]).rect(px + 1, py - 1, k, 1, IVORY[1])
            xx += gap * r.uniform(0.6, 1.4)
        yy += 2.4 + s * 3


def bg_goblin() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    sky(cv)
    ridge(cv, [(0, 52), (60, 40), (110, 56), (165, 42), (215, 62), (250, 66), (300, 58), (345, 40), (400, 52), (440, 38), (480, 48)], 1510, 10, (NIGHT[4], NIGHT[3], NIGHT[4]), 26)
    a = ridge(cv, [(0, 58), (50, 62), (105, 52), (150, 64), (200, 74), (240, 78), (290, 72), (330, 62), (380, 66), (430, 54), (480, 60)], 1520, 9, (NIGHT[3], NIGHT[2], NIGHT[3]), 24)
    b = ridge(cv, [(0, 66), (40, 62), (100, 72), (160, 76), (206, 86), (240, 93), (278, 86), (330, 75), (390, 70), (440, 64), (480, 68)], 1525, 6, (TEAL[0], NIGHT[1], NIGHT[1]), 99)
    far_pines(cv, b, 1526, NIGHT[1], TEAL[0], range(4, 200, 11), 0.8)
    far_pines(cv, b, 1527, NIGHT[1], TEAL[0], range(286, 480, 11), 0.8)
    wear = ground(cv)
    scatter(cv, wear)
    # 억새밭. 뒤쪽은 흐리고 앞쪽은 밝다
    reed_band(cv, 97, 12, 1551, 3.2, (NIGHT[3], NIGHT[4], STEEL[2]), TEAL[0], 26)
    reed_band(cv, 103, 17, 1552, 5.0, (NIGHT[4], STEEL[2], IVORY[1]), TEAL[0], 34)
    paste_in(cv, pine(0, line=False), 62, 38)
    paste_in(cv, pine(1, line=False), 378, 36)
    reed_band(cv, 111, 23, 1553, 8.5, (STEEL[2], IVORY[1], IVORY[2]), TEAL[0], 74)
    for who, jx in ((0, 174), (1, 292)):
        cv.oval(jx - 3, 105, 32, 6, TURF[0])
        cv.paste(jangseung(who), jx, 46)
        for k in range(8):
            tuft(cv, jx - 2 + k * 3 + k % 2, 106 + k % 2, k)
    # 앞쪽 양 귀퉁이의 억새 덤불. 화면 끝으로 갈수록 높다
    for seed, xs in ((1561, (56, 40, 24, 8, -4)), (1562, (424, 440, 456, 470, 482))):
        r = rng(seed)
        for k, rx in enumerate(xs):
            h = 20 + k * 7 + r.uniform(-3, 3)
            for j in range(9):
                q = -1 + j / 4
                leaf(cv, rx + q * 3, 243, q * h * 0.55, h * (0.72 - abs(q) * 0.2) * r.uniform(0.8, 1.1), (TEAL[0], TEAL[1]) if j % 3 == 1 else (LEAF[0], TEAL[0]))
            for off, tall in ((-2, 0.8), (4, 1.0))[k % 2:]:
                top = 243 - h * tall * 0.85
                cv.line([(rx, 243), (rx + off, round(top))], ROCK[4])
                ear(cv, rx + off, top, round(h * 0.36), r.uniform(0.0, 0.3), (STEEL[1], IVORY[1], IVORY[2]))
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

def cell(name: str, i: int, j: int, fw: int, fh: int) -> Image.Image:
    return Image.open(OUT / name).convert("RGBA").crop((i * fw, j * fh, (i + 1) * fw, (j + 1) * fh))


def shade_oval(cv: Cv, x: int, y: int, w: int, h: int) -> None:
    """게임이 까는 반투명 그림자를 흉내 낸다(미리보기 전용)"""
    im = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    tmp = Cv(cv.w, cv.h)
    tmp.oval(x - w // 2, y - h // 2, w, h, (24, 16, 16, 100))
    im.alpha_composite(tmp.im)
    cv.im.alpha_composite(im)


def demo(ts: dict[str, Cv], ps: dict[str, Cv], edges: bool) -> Cv:
    """18x13칸 예시 지도. FieldScene.paintMap과 같은 순서로 깐다"""
    plan = ["##################", "##################", "######......######", "####..........####", "###............###", "#...............##",
            "#.......##.......#", "#......###.......#", "#................#", "##..............##", "##.......##....###", "####....####..####", "##################"]
    ch, cw = len(plan), len(plan[0])
    lane = [(8, 2), (8, 3), (7, 4), (6, 5), (5, 6), (5, 7), (5, 8), (6, 9), (6, 10), (5, 11)]
    way = {(i + k, j) for i, j in lane for k in (0, 1)} | {(i, 8) for i in range(5, 14)} | {(13, 9), (13, 10), (12, 11), (13, 11), (12, 10)}
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or plan[j][i] == "#"
    way = {p for p in way if not solid(*p)}
    r = rng(1900)
    cv = Cv(cw * T, ch * T)
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"gbase{r.integers(3)}" if not solid(i, j + 1) else f"gface{r.integers(3)}" if not solid(i, j + 2) else f"gtop{r.integers(2)}"
            elif (i, j) in way:
                near = [(i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j)]
                mask = sum(1 << k for k, p in enumerate(near) if p not in way and not solid(*p))
                name = f"gedge{mask}" if edges and mask else f"gpath{r.integers(4)}"
            else:
                name = f"gextra{r.integers(2)}" if r.random() < 0.07 else f"gfloor{r.integers(6)}"
            cv.paste(ts[name], i * T, j * T)
            if not solid(i, j):
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
    cv.im.alpha_composite(dark)
    old, pos = Image.open(OUT / "props.png").convert("RGBA"), json.loads((SHEETS / "props.json").read_text())
    def world(n: str) -> Image.Image:
        p = pos[n]
        return old.crop((p["x"], p["y"], p["x"] + p["w"], p["y"] + p["h"]))
    put = [(ps["jangseung0"].im, 7, 3), (ps["jangseung1"].im, 10, 3), (ps["pinenight0"].im, 4, 5), (ps["pinenight1"].im, 14, 6), (ps["reed0"].im, 11, 4), (ps["reed1"].im, 12, 4),
           (ps["reed1"].im, 2, 6), (ps["reed0"].im, 3, 6), (ps["reed0"].im, 1, 8), (ps["stonetower0"].im, 12, 6), (ps["mooncart0"].im, 9, 9), (ps["dokfire0"].im, 3, 9), (ps["dokfire1"].im, 11, 9), (ps["dokfire2"].im, 15, 8),
           (ps["reed1"].im, 14, 10), (ps["reed0"].im, 2, 10), (world("shrinenight0"), 14, 9), (world("chest0"), 12, 5), (world("rock0"), 8, 10)]
    put += [(cell("heroes_field.png", 0, 0, 48, 48), 8, 6 - 1), (cell("heroes_field.png", 0, 3, 48, 48), 6, 7), (cell("heroes_field.png", 0, 6, 48, 48), 4, 8), (cell("heroes_field.png", 0, 9, 48, 48), 10, 8), (cell("heroes_field.png", 0, 3, 48, 48), 9, 4)]
    for im, i, j in sorted(put, key=lambda q: q[2]):
        px, py = i * T + 12, j * T + 21
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(bg: Cv) -> Cv:
    cv = bg.copy()
    who = [("heroes_battle.png", 0, 0, 64, 198, 150), ("heroes_battle.png", 0, 1, 64, 206, 212), ("heroes_battle.png", 0, 2, 64, 140, 138), ("heroes_battle.png", 0, 3, 64, 148, 196)]
    for k, (row, px, py) in enumerate([(4, 280, 150), (5, 272, 212), (1, 336, 140), (3, 332, 194)]):
        who.append(("mobs.png", 0, row, 48, px, py))
    for name, i, j, f, px, py in sorted(who, key=lambda q: q[5]):
        shade_oval(cv, px, py, 26, 8)
        cv.paste(cell(name, i, j, f, f), px - f // 2, py - (61 if f == 64 else 45))
    return cv


def main() -> None:
    ts, ps, bg = tiles(), props(), bg_goblin()
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(bg).all() or (bg.w, bg.h) != (BW, BH):
        raise ValueError("bg_goblin: 빈 픽셀 또는 크기 오류")
    flat_top(bg, "bg_goblin")
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=256, pad=1)
    for n, im in (("tiles_goblin", tim), ("props_goblin", pim), ("bg_goblin", bg.im)):
        check(im, n)
    save(tim, "tiles_goblin.png", tpos)
    save(pim, "props_goblin.png", ppos)
    save(bg.im, "bg_goblin.png")
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 5, bg="#ffffff")
        preview(pim, out / "props.png", 6, bg=TEAL[0])
        preview(pim, out / "props_green.png", 4)
        preview(bg.im, out / "bg.png", 3)
        preview(battle(bg).im, out / "battle.png", 3)
        preview(demo(ts, ps, False).im, out / "map_plain.png", 3)
        preview(demo(ts, ps, True).im, out / "map_edge.png", 3)


if __name__ == "__main__":
    main()
