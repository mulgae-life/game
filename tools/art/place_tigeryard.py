"""산군의 뜰(tigeryard). 달빛 아래 비질한 마당의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_tigeryard.py [미리보기 폴더]
- 출력: public/assets/의 tiles_tigeryard·props_tigeryard(png)와 bg_tigeryard.png, tools/art/sheets/의 json
- 미리보기 폴더를 주면 확대 그림, 예시 방, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image

from mob_kit import Art, paint
from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, rgba, save
from place_granary import turned
from place_pinepass import braid, cone, dome, needle, over, pads, put, strewn
from place_snakepit import ball, timber
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import (BH, BW, T, alpha, check, chest as coffer, clean, clipped, crag, fbm, flat_top, ink, lay, mesh, paste_in, rng,
                   rock_field, rock_levels, tube)

ID = "tigeryard"
SEAT = (160, 146)
HAIR, ROCK, DIRT, PAPER, IVORY = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["paper"], PAL["ivory"]
STEEL, BRASS, RED, NIGHT, FIRE, BLUE = PAL["steel"], PAL["brass"], PAL["red"], PAL["night"], PAL["fire"], PAL["blue"]
LACQ, FOX, TEAL, ROSE, LEAF = PAL["lacquer"], PAL["fox"], PAL["teal"], PAL["rose"], PAL["leaf"]
GLOW, WHITE = PAL["glow"][0], PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
CRAG = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4], STEEL[3]]
BARK = [HAIR[0], HAIR[1], ROCK[2], HAIR[3], ROCK[5]]
NEEDLE = [NIGHT[0], LEAF[0], LEAF[0], TEAL[0], TEAL[1], TEAL[2]]
SNOW = [NIGHT[4], STEEL[3], STEEL[4], WHITE]
WOOD = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
STONE = [STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]]

Pt = tuple[float, float]


# ---------------------------------------------------------------- 함께 쓰는 붓

def frost(cv: Cv, seed: int, depth: float, spare: np.ndarray | None = None) -> Cv:
    """위를 보는 면에 쌓인 눈. 가파른 자리와 가는 것에는 쌓이지 않는다. spare는 눈을 치운 자리"""
    m = alpha(cv)
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y * 0, 4, 9, seed, 2)[0]
    edge = m & ~np.vstack([np.zeros((1, cv.w), bool), m[:-1]])
    for py, px in zip(*np.nonzero(edge)):
        if spare is not None and spare[py, px]:
            continue
        near = [any(0 <= px + s < cv.w and 0 <= py + j < cv.h and edge[py + j, px + s] for j in (-1, 0, 1)) for s in (-1, 1)]
        run = int(np.argmin(np.append(m[py:, px], False)))
        t = round(depth * (0.35 + n[px] * 1.2))
        if not all(near) or run <= t + 1 or t < 1:
            continue
        for j in range(-1, t):
            cv.px(px, py + j, SNOW[0 if j == t - 1 and t > 1 else 1 if j == t - 2 and t > 3 else 2 if j > 0 or n[px] < 0.45 else 3])
    return cv


def bough(cv: Cv, blobs: Sequence[tuple[float, float, float, float]], seed: int, snow: float = 0.55, ln: float = 4, gap: float = 3.0, bias: float = 0.0,
          line: str | None = INK) -> None:
    """눈을 인 솔잎 층. blobs는 (가운데 x, 밑면 y, 반폭, 높이)를 뒤에서 앞으로. snow는 눈이 덮은 몫"""
    x, _ = mesh(cv.w, 1)
    for k, b in enumerate(blobs):
        one = Cv(cv.w, cv.h)
        pads(one, [b], seed + k, NEEDLE, ln, gap, bias, None)
        m = alpha(one)
        n = fbm(x, x * 0, 5, 9, seed + 60 + k, 2)[0]
        for i in range(max(0, math.floor(b[0] - b[2])), min(cv.w, math.ceil(b[0] + b[2]))):
            near = [int(m[:, q].argmax()) for q in range(max(0, i - 1), min(cv.w, i + 2)) if m[:, q].any()]
            q = (i - b[0]) / b[2]
            full = (n[i] - (1 - snow) * 0.8) * 2.2
            t = round(b[3] * 0.62 * full * math.sqrt(max(0.0, 1 - q * q)))
            if not near or t < 1:
                continue
            top = sorted(near)[len(near) // 2]
            for j in range(t):
                one.px(i, top + j, SNOW[0 if j == t - 1 else 1 if j == t - 2 or q > 0.55 else 2 if q > -0.35 or j > 1 else 3])
        over(cv, one, line) if line else cv.paste(one, 0, 0)


def bell(cv: Cv, x: int, y: int, r: int = 3, line: str = INK) -> None:
    """놋방울. (x, y)는 꼭지의 자리"""
    one = Cv(cv.w, cv.h)
    if r <= 2:
        one.grid(x - 2, y, ["..m..", ".lmd.", "lwmmd", "lmkkd", ".mdd."], {"m": BRASS[2], "l": BRASS[3], "w": FIRE[4], "d": BRASS[1], "k": INK})
    elif r == 3:
        one.grid(x - 3, y, ["...m...", "..mmd..", ".lwmmd.", "lwmmmdd", "lmmmmdd", "mkkkkko", ".mdkdo.", "..ooo.."],
                 {"m": BRASS[2], "l": BRASS[3], "w": FIRE[4], "d": BRASS[1], "o": BRASS[0], "k": INK})
    else:
        ball(one, x, y + r + 1, r + 0.5, r + 0.5, [BRASS[0], BRASS[1], BRASS[2], BRASS[2], BRASS[3], FIRE[4]], 0.05)
        one.rect(x - 1, y, 3, 2, BRASS[1]).rect(x - r + 1, y + r + 2, r * 2 - 1, 1, INK).rect(x, y + r + 2, 1, r - 1, INK).px(x - r + 1, y + r + 3, BRASS[3])
    over(cv, one, line)


def tag(cv: Cv, x: int, y: int, tilt: int = 0, tone: int = 0, h: int = 10) -> None:
    """이름이 지워진 나무패. 붉은 끈으로 걸었다. (x, y)는 끈의 위 끝"""
    lo, md, hi = [(DIRT[2], DIRT[4], PAPER[3]), (DIRT[1], DIRT[3], DIRT[5]), (ROCK[2], ROCK[4], ROCK[5])][tone % 3]
    one = Cv(cv.w, cv.h)
    one.line([(x, y), (x + tilt // 2, y + 3)], RED[2])
    for j in range(h):
        o = x + round(tilt * (j + 3) / h) - 3
        a, b = (1, 5) if j == 0 else (0, 7)
        one.rect(o + a, y + 3 + j, b, 1, md).px(o + a, y + 3 + j, hi).px(o + a + b - 1, y + 3 + j, lo)
        # 이름이 있던 자리만 긁혀 옅다
        if 4 <= j < h - 2 and j % 2 == 0:
            one.rect(o + 2, y + 3 + j, 3, 1, hi if j % 4 else lo)
    one.px(x + round(tilt * 4 / h), y + 4, INK)
    over(cv, one)


# 짝 없는 신발. 모두 왼쪽을 본다. k 선, 나머지는 신마다의 빛깔
SHOES: dict[str, tuple[list[str], dict[str, str]]] = {
    # 짚신
    "straw": ([
        "......aaaaaaa.",
        "...aaakkkkkkka",
        ".aabcakkkkkkka",
        "abcbcaakkkkkba",
        "acbcbcakkkkbca",
        ".bcbcbcbcbcbd.",
        "..dbdbdbdbdd..",
    ], {"a": PAPER[2], "b": PAPER[1], "c": PAPER[3], "d": DIRT[2], "k": HAIR[0]}),
    # 코가 들린 고무신
    "rubber": ([
        "a.....aaaaaaa.",
        "ab..aakkkkkkka",
        "abaaabkkkkkkka",
        "abbbbbkkkkkkba",
        "abbbbbbkkkkbba",
        ".abbbbbbbbbbbc",
        "..cccccccccc..",
    ], {"a": WHITE, "b": STEEL[4], "c": STEEL[2], "k": NIGHT[2]}),
    # 꽃신
    "flower": ([
        "y.....rrrrrrr.",
        "yy..rrkkkkkkkr",
        "yyyrlrkkkkkkkr",
        "yglyrlkkkkkkrr",
        "yyyyrrrkkkkrlr",
        ".yyrgrrrgrrrrd",
        "..wwwwwwwwww..",
    ], {"y": BRASS[3], "g": TEAL[2], "r": RED[2], "l": RED[3], "d": RED[0], "w": IVORY[2], "k": INK}),
    # 굽 높은 나막신
    "clog": ([
        ".....aaaaaaa..",
        "a..aakkkkkkka.",
        "abbabkkkkkkka.",
        "abbbbbkkkkkba.",
        ".bbbbbbbbbbbc.",
        "..ccccccccccc.",
        "..bbc....bbc..",
        "..bbc....bbc..",
    ], {"a": DIRT[4], "b": DIRT[3], "c": DIRT[1], "k": DIRT[0]}),
    # 목이 긴 가죽신
    "boot": ([
        ".......bbbbbb.",
        ".......akkkkb.",
        ".......abbbbc.",
        ".......abbbbc.",
        "........abbbc.",
        "..aaa..aabbbc.",
        ".abbbaabbbbbbc",
        "abbbbbbbbbbbbc",
        "wwwwwwwwwwwwww",
    ], {"a": BLUE[3], "b": BLUE[2], "c": BLUE[0], "k": INK, "w": IVORY[2]}),
    # 아이의 털신
    "fur": ([
        "......wwwwww..",
        ".....wwwwwwww.",
        "......wvwvww..",
        "..aaa.abbbbc..",
        ".abbbaabbbbc..",
        "abybbbbbbbbc..",
        ".ccccccccccc..",
    ], {"a": ROSE[2], "b": ROSE[1], "c": ROSE[0], "w": IVORY[3], "v": IVORY[1], "y": BRASS[3]}),
}


def shoe(cv: Cv, name: str, x: int, foot: int, flip: bool = False, line: str = INK) -> None:
    """바닥이 foot 줄에 닿는 신 한 짝"""
    rows, legend = SHOES[name]
    one = Cv(cv.w, cv.h)
    one.grid(x, foot - len(rows) + 1, [q[::-1] for q in rows] if flip else rows, legend)
    over(cv, one, line)


PAW = [
    "....kk...kk....",
    "...kkk...kkk...",
    "...kkk...kkk...",
    "kk..kk...kk..kk",
    "kkk.........kkk",
    "kkk..kkkkk..kkk",
    ".kk.kkkkkkk.kk.",
    "...kkkkkkkkk...",
    "..kkkkkkkkkkk..",
    "..kkkkkkkkkkk..",
    "...kkkkkkkkk...",
]


# ---------------------------------------------------------------- 타일

# 달빛이 내린 푸른 땅에 비가 지나간 자리만 흙빛이 드러난다
SOIL, STROKE = STEEL[1], IVORY[0]


def floor(var: int, plain: bool = False) -> Cv:
    """비질한 흙마당. 결은 바탕과 밝기가 비슷해 가까이서만 보인다"""
    cv = Cv(T, T).rect(0, 0, T, T, SOIL)
    # 비질 한 번이 활처럼 휜 나란한 줄 넷을 남긴다. 줄은 본디 끊겨 있어 타일 끝에서 잘려도 티가 나지 않는다
    r, at = rng(9600, var), []
    for _ in range(900):
        x, y = int(r.integers(-3, T + 3)), int(r.integers(-3, T + 3))
        if all(abs(x - a) > 12 or abs(y - b) > 8 for a, b in at):
            at.append((x, y))
    for k, (x, y) in enumerate(at):
        # 줄마다 옆으로 어긋나야 쓸고 지나간 자리로 보인다. 가지런히 포개면 물결무늬 딱지가 된다
        bow, half, lean = (3.6, 2.6, -3.0)[(var + k) % 3], int(r.integers(7, 11)), (1.6, -1.6, 1.0)[(var * 2 + k) % 3]
        for j in range(4):
            a, b = -half + int(r.integers(0, 6)), half - int(r.integers(0, 6))
            for q in range(a, b):
                if (q + j * 5 + x) % 9 > 1:
                    cv.px(x + q + round((j - 1.5) * lean), y + round((j - 1.5) * 2.5 + bow * (q / half) ** 2 - bow / 2), STROKE)
    cv.px(int(r.integers(1, T - 1)), int(r.integers(1, T - 1)), STEEL[0])
    if not plain and var == 2:
        needle(cv, 13, 6, 1, LEAF[0])
    return cv


def extra(var: int) -> Cv:
    cv = floor(6 + var, plain=True)
    if var == 0:
        for k, (x, y) in enumerate(((13, 3), (3, 17), (15, 17), (2, 3))):
            needle(cv, x, y, k, (TEAL[0], LEAF[0])[k % 2])
        cv.oval(5, 11, 9, 4, STEEL[0]).oval(13, 13, 9, 4, STEEL[0])
        cone(cv, 5, 5, 0)
        cone(cv, 13, 8, 1)
        return cv
    # 끈이 떨어진 작은 방울
    cv.oval(7, 14, 11, 4, STEEL[0])
    for pts in ([(12, 8), (14, 5), (18, 5), (20, 8), (19, 10)], [(12, 8), (9, 6), (5, 7), (3, 11)]):
        cv.line([(a, b + 1) for a, b in pts], RED[0]).line(pts, RED[2])
    bell(cv, 12, 8, 3)
    return cv


def wall_top(var: int) -> Cv:
    """위에서 내려다본 솔숲의 우듬지. 납작한 솔잎 층이 겹친다. 층마다 둥근 테가 다 보이면 조약돌로 읽혀 위쪽 반달만 남긴다"""
    cv = Cv(T, T).rect(0, 0, T, T, NIGHT[0])
    x, y = mesh(T, T)
    for a, b, i in sorted(strewn(9631, var, 5.8, 10, 6, 1.7), key=lambda q: q[1]):
        # 솔잎 층 하나. 타일의 반대쪽 끝으로 이어진다
        rx, ry = 5.0 + i % 4 * 0.9, 3.6 + i % 3 * 0.5
        dx, dy = (x - a - 5 + T / 2) % T - T / 2, (y - b - 3 + T / 2) % T - T / 2
        # 아랫단은 솔잎 끝이 들쭉날쭉 처진다
        hem = 0.5 + (np.round(dx * 3 + i) % 4 < 2) * 1.2
        d = np.hypot(dx / rx, dy / ry)
        lay(cv, x * 0, [NIGHT[0]], (np.hypot(dx / (rx + 1), dy / (ry + 1)) < 1) & (dy < hem + 1))
        lay(cv, x * 0, [LEAF[0]], (d < 1) & (dy < hem) & ((dy < -1) | ((np.round(dx) + np.round(dy) * 2 + i) % 3 > 0)))
        # 달빛이 스친 잎은 한 번호의 칸 안쪽에만 둔다. 둘 다 두면 24px마다 점이 늘어선다
        if var == 1 and a + 10 <= T and b + 6 <= T and i % 2 == 0:
            lay(cv, x * 0, [TEAL[0]], (d < 0.9) & (dy < -1) & (dx < 1) & (np.round(dx) % 2 == 0))
    return cv


# 벽의 뿌리. 위 칸에서 아래 칸으로 넘어가는 자리(7, 24)는 모든 번호가 같다. 옆 칸으로 넘기면 사다리로 보여 잔뿌리는 칸 안에서 끝낸다.
# 넘어간 뒤 가는 쪽을 번호마다 갈라(0은 가운데, 1은 왼쪽, 2는 오른쪽) 넓은 벽에서 같은 기둥이 줄지어 서지 않게 한다
ROOTS = [
    [[(14, 6, 2.0), (18, 11, 1.8), (16, 17, 1.4), (20, 22, 0.8)], [(1, 5, 1.6), (4, 11, 1.5), (9, 16, 1.6)], [(12, 0, 4.0), (13, 7, 3.2), (10, 14, 2.6), (6, 19, 2.3), (7, 24, 2.2), (12, 30, 2.1), (13, 37, 1.8), (10, 47, 1.5)],
     [(12, 32, 1.4), (18, 36, 1.1), (19, 45, 0.7)]],
    [[(7, 21, 2.1), (7, 24, 2.2), (3, 30, 2.2), (2.5, 38, 1.9), (5, 47, 1.6)], [(3, 32, 1.4), (9, 37, 1.1), (10, 44, 0.6)]],
    [[(3, 0, 3.0), (2.5, 7, 2.5), (5, 14, 2.3), (7, 24, 2.2), (11, 30, 2.1), (18, 35, 2.0), (18, 41, 1.8), (21, 47, 1.4)], [(3, 8, 1.5), (9, 11, 1.1), (10, 17, 0.6)],
     [(8, 26, 1.5), (4, 32, 1.2), (6, 38, 0.9), (4, 45, 0.6)]],
]


def root(cv: Cv, pts: list[tuple[float, float, float]], seed: int) -> None:
    """바위를 움켜쥔 뿌리"""
    one = Cv(cv.w, cv.h)
    # 나무보다 한 단계 어둡다. 밝으면 벽 앞에 선 다리로 보인다
    tube(one, pts, [HAIR[0], HAIR[1], ROCK[2], HAIR[2], HAIR[3]], seed, 1.0)
    over(cv, one, NIGHT[0])


def wall_column(var: int) -> tuple[Cv, Cv]:
    """바위 벼랑 두 칸(24x48). 눈 덮인 위끝에서 늙은 소나무의 뿌리가 내려온다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    tone, edge, dx, dy = rock_field(T, h, 12, 12, 9640, var, (2,))
    lev = rock_levels(tone, edge, dx, dy, crack=0.07, spread=1.7, slope=1.7) + np.interp(y, [0, 10, 26, 48], [0.7, 0.5, 0.0, -0.7])
    lay(cv, clean(np.where(edge < 0.07, 0, np.clip(np.floor(lev), 1, 4)), 2), CRAG)

    for k, pts in enumerate(ROOTS[var]):
        root(cv, pts, 9660 + var * 10 + k)
    if var == 1:
        # 발자국을 새긴 너른 바위. 파인 자리의 오른쪽 아래 턱에 달빛이 걸린다
        put(cv, dome(11, 9.8, 9651, CRAG[:5], bias=0.4, cracks=0, power=4, rough=0.4, line=NIGHT[0]), 12.5, 13)
        cv.grid(5, 10, PAW, {"k": STEEL[3]}).grid(4, 9, PAW, {"k": NIGHT[1]})
    elif var == 2:
        # 벌어진 틈에 들이친 눈
        cv.poly([(12, 22), (13, 13), (17, 5), (18, 12), (21, 22)], NIGHT[0])
        for k, (a, b) in enumerate(((21, 4), (20, 4), (19, 3), (18, 3), (17, 2), (16, 1))):
            cv.rect(16 - b, a, b * 2 + 1, 1, SNOW[1 if k < 1 else 2]).px(16 - b, a, SNOW[3 if k > 2 else 2]).px(16 + b, a, SNOW[0])
    r = rng(9670, var)
    # 바위턱에 얹힌 눈
    for a, b, ln in [((14, 30, 6),), ((17, 29, 5), (1, 41, 3)), ((16, 31, 6), (15, 42, 4))][var]:
        cv.rect(a, b, ln, 1, SNOW[2]).rect(a + 1, b + 1, ln - 1, 1, SNOW[0]).px(a + 1, b, SNOW[3])
    # 위끝에 소복한 눈. 양 끝의 두께를 고정해 이웃 칸과 이어진다
    lip = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), [4] + ([3, 4, 3, 4, 3] if var == 1 else [int(v) for v in r.integers(2, 7, 5)]) + [4])).astype(int)
    for i in range(T):
        t = int(lip[i])
        cv.rect(i, 0, 1, t, SNOW[2]).px(i, t, SNOW[0]).px(i, t + 1, NIGHT[1])
        if t > 3:
            cv.px(i, t - 1, SNOW[1])
        if (i + var) % 9 < 6:
            cv.px(i, 1, SNOW[3])
    cv.rect(0, 0, T, 1, SNOW[1])
    for px in ((3, 15), (9, 20), (8, 21))[var]:
        n = int(lip[px])
        cv.rect(px, n, 1, 3, SNOW[2]).px(px, n + 3, SNOW[0])
    # 발치로 쓸어 모은 눈둑
    foot = np.round(np.interp(np.arange(T), np.linspace(0, T, 6), [45] + [int(v) for v in r.integers(42, 47, 4)] + [45])).astype(int)
    for i in range(T):
        b = int(foot[i])
        cv.px(i, b - 1, NIGHT[1])
        for j in range(b, h):
            cv.px(i, j, SNOW[0] if j == h - 1 else SNOW[3] if j == b and (i + var * 5) % 7 < 4 else SNOW[2] if j <= b + 1 else SNOW[1])
    a, b = Cv(T, T), Cv(T, T)
    a.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    b.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return a, b


def tiles() -> dict[str, Cv]:
    out = {f"top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    out |= {f"floor{i}": floor(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

def beam(cv: Cv, a: Pt, b: Pt, half: float, seed: int, bias: float = 0.0, ramp: list[str] = WOOD) -> None:
    one = Cv(cv.w, cv.h)
    timber(one, a, b, half, ramp, seed, bias, grain=0.6)
    over(cv, one)


def drift(cv: Cv, x0: int, x1: int, foot: int, tall: float, seed: int) -> None:
    """발치에 쌓인 눈 더미"""
    one = Cv(cv.w, cv.h)
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, x * 0, 6, 9, seed, 2)
    u = (x - x0) / max(1, x1 - x0)
    top = foot - tall * np.sqrt(np.clip(1 - (u * 2 - 1) ** 2, 0, 1)) * (0.55 + n * 0.8)
    d = y - top
    lay(one, np.where(d < 1, 3, np.where(d < 2.2, 2, 1)) - (u > 0.72) * 1.0 - (y > foot - 1), SNOW, (u >= 0) & (u <= 1) & (y >= top) & (y <= foot))
    over(cv, one)


def pine() -> Cv:
    """휘어진 소나무. 눈의 무게로 가지가 처졌다"""
    w, h = 48, 66
    cv = Cv(w, h)
    bough(cv, [(29, 21, 11, 9)], 9701, 0.2)
    one = Cv(w, h)
    for k, pts in enumerate(([(12, 65, 2.2), (16, 59, 3.6)], [(28, 65, 2.0), (22, 58, 3.6)], [(19, 62, 5.4), (17, 53, 4.4), (22, 44, 4.0), (30, 36, 3.6), (30, 27, 3.0), (23, 19, 2.4), (22, 11, 1.8)],
                             [(28, 38, 2.6), (36, 40, 2.0), (41, 38, 1.4)], [(20, 46, 2.4), (12, 39, 1.8), (8, 36, 1.4)])):
        tube(one, pts, BARK, 9702 + k, 1.2)
    # 송진이 흐른 옹이
    one.oval(17, 50, 4, 5, HAIR[0]).px(18, 52, HAIR[1])
    over(cv, one)
    bough(cv, [(11, 38, 9.5, 9), (38, 39, 8.5, 8), (34, 27, 11, 10), (13, 25, 11, 10), (24, 13, 13, 11)], 9710, 0.62)
    # 가지 끝에 매단 방울 하나
    cv.line([(38, 40), (38, 44)], RED[2])
    bell(cv, 38, 44, 3)
    drift(cv, 6, 36, 64, 5, 9720)
    return ink(cv)


def shoes() -> Cv:
    """짝 없는 신발을 가지런히 올린 선반"""
    w, h = 48, 38
    cv = Cv(w, h)
    # 두 칸의 뒤는 어둡게 막아 신이 떠 보이지 않게 한다
    cv.rect(4, 19, 40, 13, HAIR[0]).rect(4, 19, 40, 2, INK)
    for x in (5, 43):
        beam(cv, (x, 13), (x, 36), 1.6, 9730 + x)
    for y in (17, 34):
        one = Cv(w, h)
        one.rect(2, y - 1, 44, 3, DIRT[3]).rect(2, y - 1, 44, 1, DIRT[4]).rect(2, y + 1, 44, 1, DIRT[1])
        for a in (9, 21, 30, 40):
            one.rect(a, y, 4, 1, DIRT[2])
        over(cv, one)
    for name, x, flip in (("boot", 2, False), ("flower", 17, False), ("straw", 32, False)):
        shoe(cv, name, x, 15, flip)
    for name, x, flip in (("clog", 3, False), ("fur", 19, False), ("rubber", 31, False)):
        shoe(cv, name, x, 32, flip)
    return ink(cv)


def bells() -> Cv:
    """방울을 줄줄이 매단 장대"""
    w, h = 32, 58
    cv = Cv(w, h)
    beam(cv, (15.5, 5), (15.5, 54), 1.8, 9740, 0.2)
    beam(cv, (2, 12), (29, 11), 1.6, 9741, 0.4)
    braid(cv, [(13, 10), (18, 14)], 1.0)
    braid(cv, [(18, 9), (13, 14)], 1.0)
    for x, n in ((4, 2), (10, 4), (21, 3), (27, 2)):
        one = Cv(w, h)
        one.line([(x, 12), (x, 14 + n * 9)], RED[2]).px(x - 1, 14 + n * 9, RED[1]).px(x + 1, 15 + n * 9, RED[2])
        over(cv, one)
        for k in range(n):
            bell(cv, x, 14 + k * 9, 3)
    bell(cv, 15, 0, 4)
    put(cv, dome(6, 4, 9743, CRAG, cracks=0), 10, 52)
    put(cv, dome(6, 4.4, 9744, CRAG, cracks=0), 21, 52)
    drift(cv, 4, 28, 56, 4, 9745)
    return ink(cv)


def tags() -> Cv:
    """이름 없는 나무패가 걸린 울타리"""
    w, h = 48, 36
    cv = Cv(w, h)
    for x in (6, 41):
        beam(cv, (x, 3), (x, 34), 2.4, 9750 + x, 0.1)
    for y in (8, 20):
        beam(cv, (1, y + 1), (46, y), 1.6, 9753 + y, 0.2)
    for x, y in ((6, 8), (41, 8), (6, 20), (41, 20)):
        cv.line([(x - 2, y - 2), (x + 2, y + 2)], PAPER[2]).line([(x + 2, y - 2), (x - 2, y + 2)], PAPER[1])
    frost(cv, 9757, 2.6)
    for x, t, c in ((14, 0, 0), (23, 1, 1), (32, 0, 2)):
        tag(cv, x, 20, t, c)
    for x, t, c in ((11, -1, 2), (19, 0, 0), (28, 0, 0), (36, 2, 1)):
        tag(cv, x, 8, t, c)
    drift(cv, 1, 13, 35, 4, 9758)
    drift(cv, 34, 47, 35, 4, 9759)
    return ink(cv)


def stitch(cv: Cv, pts: Sequence[tuple[int, int]], c: str) -> None:
    """성큼성큼 기운 실밥"""
    for a, b in pts:
        cv.px(a, b, c).px(a + 1, b, c)


def shield_kite(cv: Cv, x: float, y: float, w: int, h: int, lean: float, top: tuple[str, str], line: str = INK) -> None:
    """가운데가 둥글게 뚫린 방패연. (x, y)는 왼쪽 위, lean은 아래가 오른쪽으로 밀린 거리"""
    one = Cv(cv.w, cv.h)
    mid, eye = (w - 1) / 2, h * 0.54
    for j in range(h):
        for i in range(w):
            c = IVORY[3] if i + j * 0.5 < w * 1.05 else IVORY[2]
            if j < h * 0.24:
                c = top[0] if i < w * 0.72 else top[1]
            # 이마에 붙인 반달과 아래쪽 치마의 두 빛깔
            if math.hypot(i - mid, j - h * 0.24) < w * 0.22 and j < h * 0.24:
                c = BRASS[3] if i <= mid else BRASS[2]
            if j > h * 0.82:
                c = BLUE[2] if i <= mid else RED[2]
            d = math.hypot(i - mid, j - eye)
            if d < w * 0.20:
                c = NIGHT[0]
            elif d < w * 0.20 + 1 and w > 14:
                c = IVORY[1]
            # 가운뎃살
            elif abs(i - mid) < 0.6 and h * 0.24 < j < h * 0.82:
                c = PAPER[1]
            # 기울이며 반올림한 틈이 비지 않게 두 점씩 내려 찍는다
            one.rect(round(x + i + lean * j / h), round(y + j + i * 0.08), 1, 1 + (j < h - 1), c)
    over(cv, one, line)


def ray_kite(cv: Cv, cx: float, cy: float, r: float, cols: tuple[str, str, str], line: str = INK, tail: Sequence[Pt] = ()) -> None:
    """꼬리가 긴 가오리연"""
    one = Cv(cv.w, cv.h)
    if tail:
        for k, (a, b, _) in enumerate(smooth([(p, q, 0) for p, q in tail], 10)):
            one.rect(round(a), round(b), 2, 2, (IVORY[3], RED[2])[k // 6 % 2])
    x, y = mesh(cv.w, cv.h)
    d = np.abs(x - cx) + np.abs(y - cy)
    lev = 1.0 + (x - cx + (y - cy) < 0) - (x - cx > r * 0.2) * (y - cy > 0)
    lay(one, lev, list(cols), d <= r)
    one.line([(round(cx), round(cy - r)), (round(cx), round(cy + r))], PAPER[0])
    over(cv, one, line)


def kites() -> Cv:
    """줄 끊긴 연을 기워 모은 더미"""
    w, h = 46, 40
    cv = Cv(w, h)
    ray_kite(cv, 33, 14, 12, (TEAL[0], TEAL[1], TEAL[2]))
    shield_kite(cv, 5, 3, 20, 26, 3, (RED[2], RED[1]))
    # 헝겊을 대고 기운 자리
    one = Cv(w, h)
    one.poly([(20, 6), (26, 7), (25, 12), (20, 11)], BLUE[3]).line([(20, 6), (26, 7)], BLUE[4])
    over(cv, one)
    stitch(cv, [(18, 8), (22, 13)], INK)
    one = Cv(w, h)
    one.poly([(6, 21), (11, 22), (11, 26), (7, 25)], FOX[3]).line([(7, 25), (11, 26)], FOX[2])
    over(cv, one)
    stitch(cv, [(7, 19), (12, 24)], RED[1])
    ray_kite(cv, 31, 26, 11, (FOX[1], FOX[2], FOX[3]), tail=[(31, 34), (24, 37), (17, 33), (9, 36), (3, 33)])
    # 웃는 얼굴을 그렸던 연
    cv.grid(27, 23, ["k.....k", "k.....k", ".......", ".k...k.", "..kkk.."], {"k": INK})
    # 실이 풀린 얼레
    one = Cv(w, h)
    one.rect(36, 30, 7, 6, IVORY[2]).rect(36, 31, 7, 1, IVORY[3]).rect(36, 33, 7, 1, IVORY[1]).rect(36, 35, 7, 1, IVORY[0]).rect(35, 28, 2, 10, DIRT[3]).rect(42, 28, 2, 10, DIRT[2])
    over(cv, one)
    drift(cv, 1, 20, 38, 3, 9771)
    return ink(cv)


def dried(cv: Cv, x: int, y: int, k: int = 0) -> None:
    """하얀 분이 핀 곶감 하나"""
    one = Cv(cv.w, cv.h)
    one.grid(x - 4, y, ["..gggg...", ".oogggoo.", "loooooorr", "lwoooooor", "lwwoooorr", ".owoorrr."] if k % 2 == 0 else
             ["...gggg..", ".ooggooo.", "loooooorr", "loooowoor", "loooowwrr", ".ooorwrr."],
             {"g": DIRT[0], "o": FOX[2], "l": FIRE[2], "w": GLOW, "r": FIRE[1]})
    over(cv, one)


def persimmons() -> Cv:
    """곶감을 꿰어 말리는 시렁. 짚으로 이은 처마에 눈이 쌓였다"""
    w, h = 46, 52
    cv = Cv(w, h)
    for x in (6, 39):
        beam(cv, (x, 12), (x, 50), 2, 9780 + x, 0.1)
    beam(cv, (3, 17), (42, 17), 1.5, 9782, 0.2)
    beam(cv, (5, 45), (40, 45), 1.4, 9783, -0.3)
    for k, (x, n, y) in enumerate(((13, 3, 17), (22, 3, 20), (32, 3, 18))):
        cv.rect(x, 17, 1, y - 16 + n * 9, PAPER[3]).px(x - 1, y + n * 9, PAPER[2]).px(x + 1, y + n * 9, PAPER[2])
        for j in range(n):
            dried(cv, x, y + 1 + j * 9, k + j)
    # 짚 처마
    one = Cv(w, h)
    x, y = mesh(w, h)
    slope = np.abs(x - 22.5) * 0.34
    n = fbm(x, y, 1.3, 9, 9784, 2)
    m = (y >= 3 + slope) & (y <= 12 + slope * 0.7 + (n > 0.5) * 2) & (np.abs(x - 22.5) < 21.5)
    lay(one, 2.2 + (n - 0.5) * 4 - (y - slope - 3) * 0.16, [DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2]], m)
    frost(one, 9785, 4.2)
    over(cv, one)
    drift(cv, 1, 12, 50, 4, 9786)
    drift(cv, 33, 45, 50, 4, 9787)
    return ink(cv)


def lamp(k: int) -> Cv:
    """석등. 지붕에 호랑이 귀가 섰고 불창은 발자국 모양이다. k가 바뀌면 불빛이 숨을 쉰다"""
    w, h = 28, 48
    cv = Cv(w, h)
    c = 13.5
    # 기단, 기둥, 받침
    for y, half, tall in ((43, 9, 3), (40, 6.5, 3)):
        one = Cv(w, h)
        turned(one, c, [(y, half), (y + tall, half + 0.6)], STONE, 9790 + y, -0.3, 0.5)
        over(cv, one)
    one = Cv(w, h)
    turned(one, c, [(28, 4.4), (31, 3.4), (37, 3.4), (40, 4.6)], STONE, 9791, 0, 0.6)
    over(cv, one)
    one = Cv(w, h)
    turned(one, c, [(24, 9), (26, 9), (28, 5.5)], STONE, 9792, 0.4, 0.4)
    over(cv, one)
    # 불집과 발자국 불창
    one = Cv(w, h)
    one.rect(6, 13, 16, 12, STONE[2]).rect(6, 13, 2, 12, STONE[3]).rect(20, 13, 2, 12, STONE[0]).rect(8, 13, 12, 12, LACQ[1])
    hot, mid = (FIRE[4], FIRE[3]) if k == 0 else (FIRE[3], FIRE[2])
    one.grid(8, 14, ["...cc.cc....", "...hh.hh....", ".c.hh.hh.c..", ".hh.....hh..", ".hh.hhh.hh..", "...hhhhh....", "..hhhhhhh...", "..hhhwhhh...", "..chh.hhc..."],
             {"h": hot, "c": mid, "w": WHITE if k == 0 else FIRE[4]})
    over(cv, one)
    # 지붕과 귀
    one = Cv(w, h)
    for s in (-1, 1):
        one.oval(round(c + s * 8 - 3.5), 1, 8, 9, STONE[3 if s < 0 else 2]).oval(round(c + s * 8 - 1.5), 3, 4, 5, ROSE[0]).rect(round(c + s * 8 - 1.5), 1, 4, 1, SNOW[2])
    over(cv, one)
    one = Cv(w, h)
    turned(one, c, [(6, 5), (8, 9.5), (10, 12.4), (13, 12.4)], STONE, 9793, 0.3, 0.5)
    lay(one, mesh(w, h)[0] * 0, [LACQ[2] if k else FOX[1]], alpha(one) & (mesh(w, h)[1] >= 13) & (np.abs(mesh(w, h)[0] - c) < 7))
    frost(one, 9794, 3.2)
    over(cv, one)
    drift(cv, 2, 26, 46, 3, 9795)
    return ink(cv)


def slab(cv: Cv) -> np.ndarray:
    """너럭바위. 윗면 가운데가 오래 앉은 자리라 움푹하고 반질반질하다. 눈을 치운 자리를 돌려준다"""
    w, h = cv.w, cv.h
    x, y = mesh(w, h)
    n = fbm(x, y * 0, 9, 9, 9801, 2)
    cx = 80
    u = (x - cx) / 74
    rim_top = 97 - 8 * np.sqrt(np.clip(1 - u * u, 0, 1)) + (n - 0.5) * 3
    lip = 108 + 7 * np.sqrt(np.clip(1 - u * u, 0, 1)) + (n - 0.5) * 4
    foot = 143 - np.clip(np.abs(u) - 0.82, 0, 1) * 40
    jag = (fbm(y, y * 0, 7, 9, 9802, 2) - 0.5) * 0.07
    side = np.abs(u) < 0.97 + jag - (np.clip(y - 108, 0, 40) / 35) ** 2 * 0.09
    top = side & (y >= rim_top) & (y < lip)
    front = side & (y >= lip) & (y < foot)
    one = Cv(w, h)
    # 앞면은 면이 크게 꺾인 바위다. 세로 금을 나란히 두면 궤짝으로 보인다
    crag(one, front, CRAG, 9803, 34, 19, -0.1 - (y - 116) * 0.035 - u * 0.4)
    # 윗면
    q = np.hypot((x - cx) / 46, (y - 101) / 8.5)
    lev = 3.4 + (fbm(x, y, 14, 3, 9805, 2) - 0.5) * 2 - u * 0.4
    lay(one, clean(np.clip(np.floor(lev), 2, 4), 2), CRAG, top)
    # 닳은 자리. 움푹해서 빛이 오는 쪽 턱이 어둡고 건너편 턱이 밝다. 테두리가 매끈하면 언 못으로 보인다
    worn = q + (fbm(x, y, 9, 3, 9807, 2) - 0.5) * 0.45
    lay(one, clean(np.clip(1.5 + (y - 100) * 0.13 + (x - cx) * 0.012, 0, 2).round(), 2), [NIGHT[4], STEEL[2], STEEL[3]], top & (worn < 0.92))
    # 앞발 둘이 늘 놓이던 자리
    for px in (58, 87):
        one.grid(px, 99, [q for k, q in enumerate(PAW) if k not in (1, 5, 8, 10)], {"k": STEEL[4]}).grid(px - 1, 98, [q for k, q in enumerate(PAW) if k not in (1, 5, 8, 10)], {"k": NIGHT[3]})
    lay(one, x * 0, [CRAG[5]], front & (y < lip + 1.2))
    over(cv, one)
    # 자리의 양옆에만 눈이 남았다
    lay(cv, np.clip(3.4 - (y - rim_top) * 0.22 - (u > 0.5) * 0.6, 0, 3), SNOW, top & (q > 1.18 + (fbm(x, y, 5, 3, 9806, 2) - 0.5) * 0.5))
    return top


def seat() -> Cv:
    """산군의 자리. 너럭바위와 늙은 소나무, 가지런히 놓인 주워 온 것들"""
    w, h = SEAT
    cv = Cv(w, h)
    # 뒤로 물러난 솔잎과 바위 뒤에서 솟은 줄기
    bough(cv, [(62, 40, 26, 14), (112, 38, 28, 14), (88, 26, 30, 14)], 9810, 0.15, bias=-0.7)
    one = Cv(w, h)
    for k, pts in enumerate(([(16, 104, 3), (22, 98, 6)], [(48, 108, 3), (38, 98, 6)],
                             [(30, 106, 11), (28, 90, 9), (22, 74, 8.2), (26, 58, 7.8), (40, 47, 7.4), (58, 44, 6.6), (74, 36, 5.8), (86, 24, 4.6), (90, 14, 3.4)],
                             [(24, 66, 5), (14, 56, 3.6), (10, 48, 2.6)], [(66, 41, 5), (88, 45, 4.4), (110, 41, 3.8), (130, 45, 3.0), (146, 42, 2.2)],
                             [(38, 48, 4), (36, 34, 3.4), (28, 24, 2.6)])):
        tube(one, pts, BARK, 9820 + k, 1.3)
    # 거북 등처럼 갈라진 껍질
    m = alpha(one)
    r = rng(9830)
    for _ in range(120):
        a, b = int(r.integers(8, 90)), int(r.integers(14, 108))
        if m[b, a] and m[min(h - 1, b + 3), a]:
            one.line([(a, b), (a + int(r.integers(-1, 2)), b + int(r.integers(2, 5)))], BARK[0 if r.random() < 0.6 else 1])
    over(cv, one)
    slab(cv)
    bough(cv, [(16, 54, 15, 13), (139, 46, 19, 14), (28, 32, 22, 16), (116, 38, 22, 15), (58, 27, 21, 15), (128, 24, 21, 14), (92, 18, 26, 15)], 9840, 0.62)
    # 줄기에 두른 금줄과 나무패
    for y in (74, 78):
        braid(cv, [(12, y - 2), (22, y + 2), (32, y - 2)], 1.4)
    for x, y, t, c in ((15, 78, -1, 0), (24, 81, 0, 2)):
        tag(cv, x, y, t, c, 11)
    # 오른쪽 가지에 걸린 연과 방울 줄
    shield_kite(cv, 134, 53, 18, 23, -2, (BLUE[2], BLUE[1]))
    one = Cv(w, h)
    one.line([(142, 53), (139, 44)], PAPER[3]).line([(146, 54), (149, 45)], PAPER[3])
    cv.paste(one, 0, 0)
    one = Cv(w, h)
    one.poly([(146, 58), (151, 58), (151, 63), (147, 63)], ROSE[2])
    over(cv, one)
    stitch(cv, [(144, 60), (147, 65)], INK)
    for x, y, n in ((112, 41, 2), (121, 42, 3), (129, 47, 2)):
        one = Cv(w, h)
        one.line([(x, y), (x, y + 3 + n * 9)], RED[2]).px(x - 1, y + 3 + n * 9, RED[1])
        over(cv, one)
        for k in range(n):
            bell(cv, x, y + 2 + k * 9, 3)
    # 바위 위의 양옆과 앞에 줄지어 놓인 신발
    shoe(cv, "boot", 8, 107)
    shoe(cv, "flower", 24, 110)
    shoe(cv, "straw", 122, 109, True)
    shoe(cv, "clog", 138, 106, True)
    for name, x in (("rubber", 6), ("fur", 22), ("straw", 38), ("flower", 54), ("clog", 70), ("boot", 88), ("rubber", 104), ("fur", 120)):
        shoe(cv, name, x, 142)
    paste_in(cv, lamp(0), 132, 97)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"pine": pine(), "shoes": shoes(), "bells": bells(), "tags": tags(), "kites": kites(), "persimmons": persimmons(), "lamp0": lamp(0), "lamp1": lamp(1), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

MOON = (240, 50, 42)
SKY = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4], STEEL[3]]


def sky(cv: Cv) -> None:
    """달무리가 번진 밤하늘과 커다란 달"""
    x, y = mesh(BW, BH)
    mx, my, mr = MOON
    d = np.hypot(x - mx, (y - my) * 1.05)
    n = fbm(x, y, 60, 5, 9901, 3) - 0.5
    lev = 0.9 + y / 74 + n * 1.5 + np.clip(1 - (d - mr) / 120, 0, 1) * 1.9
    lay(cv, clean(np.clip(np.floor(lev), 0, 4), 3), SKY, y < 112)
    halo = mr + 5 + (fbm(x, y, 14, 4, 9902, 2) - 0.5) * 5
    lay(cv, x * 0, [STEEL[3]], d < halo)
    # 달. 옅은 바다 자국
    sea = fbm(x, y, 15, 10, 9903, 3)
    lay(cv, clean(np.where(d > mr - 2, 1, np.where(sea > 0.60, 0, 1 + (sea < 0.52))).astype(float), 3), [IVORY[2], IVORY[3], WHITE], d < mr)
    # 가는 구름이 달을 스친다
    band = fbm(x + 30, y, 70, 3.4, 9904, 3)
    lay(cv, x * 0, [STEEL[3]], clean(((band > 0.68) & (y > 8) & (y < 40) & (d > mr + 3)) + 0.0, 2) > 0)
    r = rng(9905)
    arr = np.array(cv.im)
    dark = {rgba(NIGHT[0]), rgba(NIGHT[1]), rgba(NIGHT[2])}
    for k in range(70):
        a, b = int(r.integers(4, BW - 4)), int(r.integers(5, 58))
        if tuple(arr[b, a]) in dark:
            cv.px(a, b, WHITE if k % 3 == 0 else STEEL[3])
            if k % 11 == 0:
                cv.dots([(a - 1, b), (a + 1, b), (a, b - 1), (a, b + 1)], NIGHT[4])
    # 맨 위 두 줄은 게임이 위로 잇는 한 빛깔이다
    cv.rect(0, 0, BW, 3, NIGHT[1])


def spire(cv: Cv, cx: float, top: float, half: float, foot: float, seed: int, ramp: list[str], snow: float = 0.55) -> None:
    """하늘로 솟은 둥근 바위 봉우리. 세로 결을 따라 접히고 어깨마다 눈이 얹혔다"""
    x, y = mesh(BW, BH)
    t = np.clip((y - top) / (foot - top), 0, 1)
    wob = (fbm(x * 0 + seed % 7, y, 9, 9, seed, 2) - 0.5) * 5
    wide = half * (np.sqrt(np.clip(t * 9, 0, 1)) * 0.42 + 0.58 * t ** 0.85) * (0.9 + 0.2 * fbm(x * 0 + np.sign(x - cx) * 9 + 20, y, 9, 11, seed + 1, 2))
    s = (x - cx - wob * t) / np.maximum(wide, 0.6)
    m = (np.abs(s) < 1) & (y >= top) & (y < foot)
    # 결은 꼭대기에서 모여 아래로 벌어진다
    fold = fbm(s * 5.5 + 40, y + np.abs(s) * 16, 1.0, 34, seed + 2, 2) - 0.5
    lev = 2.5 - s * 1.4 + fold * 5.0 - t * 0.6
    ledge = fbm(x + 30, y - np.abs(s) * 7, 11, 5.2, seed + 3, 2)
    lev = np.where(ledge < 0.36, lev - 1.0, lev)
    n = len(ramp)
    one = Cv(BW, BH)
    lay(one, clean(np.clip(np.floor(lev), 0, n - 1), 2), ramp, m)
    # 눈
    cap = (ledge > 1 - snow * 0.72 + t * 0.10) | ((y - top) < 7 + fold * 12)
    lay(one, clean(np.clip(2.4 - s * 1.5 - fold * 2, 0, 2), 1), SNOW[:3], (clean((cap & m) + 0.0, 2) > 0) & m)
    cv.paste(one.outline(ramp[0]), 0, 0)


def falls(cv: Cv, x0: int, top: int, foot: int) -> None:
    """봉우리 사이로 떨어지는 폭포 한 줄기"""
    x, y = mesh(BW, BH)
    t = (y - top) / (foot - top)
    mid = x0 + np.sin(t * 3) * 1.6
    half = 3.4 + t * 2.8
    m = (np.abs(x - mid) < half) & (y >= top) & (y < foot)
    n = fbm(x, y, 1.2, 12, 9920, 2)
    dark = np.abs(x - mid) - half + (fbm(x, y, 3, 5, 9921, 2) - 0.5) * 5
    lay(cv, dark, [NIGHT[0], NIGHT[1], NIGHT[1]], (np.abs(x - mid) >= half) & (dark < 2.4) & (y >= top - 2) & (y < foot))
    lay(cv, 2.3 + (n - 0.5) * 5, [NIGHT[4], STEEL[3], STEEL[4], WHITE], m)


def splash(cv: Cv, x0: int, foot: int) -> None:
    """바닥에 부딪혀 피어오른 물보라"""
    for a, b, r in ((-9, 0, 5), (8, 1, 5), (-3, -3, 6), (3, 1, 6), (-15, 3, 3), (14, 3, 3)):
        cv.oval(x0 + a - r, foot + b - r, r * 2, r * 2, STEEL[3]).oval(x0 + a - r, foot + b - r, r * 2 - 1, r * 2 - 3, STEEL[4])
    for a, b, r in ((-4, -4, 4), (3, -1, 4)):
        cv.oval(x0 + a - r, foot + b - r, r * 2 - 1, r * 2 - 3, WHITE)


def grove(cv: Cv, pts: Sequence[Pt], seed: int, size: float = 1.0, line: str | None = None) -> None:
    """멀리 보이는 작은 소나무들. 산비탈에 줄지어 서면 호랑이의 줄무늬가 된다"""
    r = rng(seed)
    for a, b in pts:
        px, py, tall = round(a + r.uniform(-0.8, 0.8)), round(b + r.uniform(-0.6, 0.6)), max(3, round(size * r.uniform(4.4, 6.4)))
        for j in range(tall):
            half = (tall - 1 - j) * 0.42 + (0.5 if j % 2 == 0 else 0)
            q = round(half)
            cv.rect(px - q, py - j, q * 2 + 1, 1, LEAF[0] if j % 2 else NIGHT[1]).px(px - q, py - j, TEAL[0] if j else NIGHT[1])
        if r.random() < 0.6:
            cv.px(px, py - tall + 1, STEEL[4])


# 누운 호랑이를 닮은 봉우리의 왼쪽 위 자리
RIDGE = (112, 25)


def tiger_ridge(cv: Cv) -> None:
    """달을 등진 가운데 봉우리. 눈 덮인 능선은 엎드린 호랑이고 줄지어 선 소나무가 줄무늬다"""
    a = Art(262, 78)
    low = a.yy < 77
    ramp = [NIGHT[4], STEEL[3], STEEL[4], WHITE]
    sep = NIGHT[3]
    kw = {"sep": sep, "clip": low}
    a.limb([(200, 62), (226, 68), (244, 60), (246, 46), (236, 40)], [6, 6, 5.6, 5, 4], ramp, **kw)
    a.limb([(72, 56), (104, 44), (146, 48), (182, 46), (204, 62)], [17, 21, 21, 23, 14], ramp, bias=-0.05, **kw)
    a.ell(190, 58, 23, 22, ramp, bias=-0.08, full=True, sep=NIGHT[4], clip=low)
    a.limb([(188, 73), (166, 74), (152, 74)], [6, 5.4, 5], ramp, **kw)
    a.ell(90, 56, 19, 21, ramp, bias=-0.05, **kw)
    a.limb([(86, 71), (54, 73), (28, 73)], [7, 6, 5.6], ramp, **kw)
    # 배와 옆구리의 그늘진 자리에는 눈이 벗겨져 바위가 드러난다
    n = fbm(a.xx, a.yy, 7, 4, 9932, 3)
    shade = np.array(a.cv.im)[:, :, :3]
    paint(a, (shade == rgba(NIGHT[4])[:3]).all(2) & a._alpha() & (clean((n > 0.56) + 0.0, 2) > 0), NIGHT[3])
    paint(a, (shade == rgba(STEEL[3])[:3]).all(2) & a._alpha() & (clean((n > 0.64) + 0.0, 2) > 0), NIGHT[4])
    # 볼의 갈기는 바위턱처럼 뾰족하게 갈라진다
    a.poly([(60, 28), (74, 34), (72, 40), (80, 46), (74, 50), (81, 58), (73, 60), (74, 68), (62, 68), (50, 74), (44, 66)], ramp[1], sep=sep, full=True)
    a.poly([(60, 30), (69, 35), (68, 44), (72, 48), (66, 62), (52, 68), (46, 64)], ramp[2])
    # 귀는 눈 덮인 테 안이 검고 속털만 희다. 온통 희면 곰으로 보인다
    for x, y in ((36, 28), (63, 26)):
        a.ell(x, y, 7, 7.4, ramp, sep=NIGHT[2], full=True)
        a.ell(x + 0.3, y + 1.6, 4.8, 5.4, [NIGHT[1]])
        a.ell(x + 0.5, y + 4, 2.4, 3.4, [NIGHT[4], STEEL[3]])
    a.ell(50, 45, 20, 17.5, ramp, bias=0.1, sep=sep, full=False)
    # 주둥이는 짧고 두툼하다. 길면 개나 곰이 된다
    a.ell(41, 61, 10, 6, [NIGHT[4], STEEL[3]], sep=NIGHT[3], full=True)
    for x, rx in ((50, 9.5), (34, 9)):
        a.ell(x, 55, rx, 7, [STEEL[3], STEEL[4], WHITE], bias=0.15, sep=NIGHT[3], full=True)
    a.limb([(47, 36), (42, 46)], [3.6, 4.4], [STEEL[3], STEEL[4], WHITE])
    # 감은 눈, 코, 수염 자리
    for pts in ([(29, 41), (33, 44), (38, 42.5)], [(50, 41.5), (56, 44), (62, 40)]):
        a.limb(pts, [0.8, 1.5, 0.8], [NIGHT[1]])
    a.poly([(35, 47), (47, 46.5), (43.5, 52.5), (39, 52.5)], NIGHT[1])
    a.poly([(37, 48), (45, 47.6), (42.5, 51), (40, 51)], ROSE[1])
    a.line([(38, 48), (43, 48)], ROSE[2])
    a.px([(30, 54), (33, 57), (29, 58), (51, 54), (54, 57), (50, 58)], NIGHT[3])
    # 이마와 볼의 굽은 줄무늬. 끝이 얼굴 한가운데를 가리킨다
    for pts in ([(42, 31), (47, 29.2), (53, 31)], [(39, 35), (47, 32.6), (56, 35)], [(42, 38), (47, 36.2), (53, 38)]):
        a.limb(pts, [0.7, 1.5, 0.7], [LEAF[0]])
    for pts in ([(73, 40), (67, 42), (62, 46)], [(75, 48), (69, 50), (63, 51)], [(73, 58), (67, 58), (62, 56)]):
        a.limb(pts, [2.0, 1.4, 0.6], [LEAF[0]])
    one = a.cv
    # 줄무늬. 등마루에서 배로 흘러내리는 솔밭
    r = rng(9930)
    def row(x0: float, y0: float, x1: float, y1: float, bow: float, n: int, size: float = 1.0) -> None:
        pts = []
        for k in range(n):
            t = k / (n - 1)
            pts.append((x0 + (x1 - x0) * t + math.sin(t * math.pi) * bow, y0 + (y1 - y0) * t))
        grove(one, pts, int(r.integers(1 << 20)), size)
    for x0, y0, x1, y1, bow, n in ((106, 27, 112, 52, 4, 9), (122, 28, 126, 58, 5, 10), (139, 31, 141, 54, 5, 8), (156, 29, 156, 58, 5, 10), (174, 27, 172, 50, 5, 8), (191, 30, 188, 58, 6, 10), (205, 42, 202, 64, 4, 8),
                                   (86, 36, 84, 50, 3, 6), (92, 58, 80, 66, 2, 5), (178, 62, 170, 70, 1, 4)):
        row(x0, y0, x1, y1, bow, n)
    # 꼬리의 고리
    for x, y in ((222, 66), (233, 66), (242, 57), (244, 46), (237, 40)):
        row(x - 2, y - 2, x + 2, y + 4, 0, 3, 0.7)
    # 앞에 서는 흰 왕이 묻히지 않게 능선을 한 단계씩 푸른 밤빛으로 물리고, 달을 등진 등마루에만 빛을 남긴다
    m = alpha(one)
    crest = m & ~np.vstack([np.zeros((1, one.w), bool), m[:-1]]) & (np.array(one.im)[:, :, 0] > 100)
    one = one.recolor({WHITE: STEEL[4], STEEL[4]: STEEL[3], STEEL[3]: NIGHT[4], NIGHT[4]: NIGHT[3], NIGHT[3]: NIGHT[2], ROSE[2]: ROSE[1], ROSE[1]: ROSE[0]})
    lay(one, crest + 0.0, [WHITE], crest)
    one.outline(NIGHT[2])
    paste_in(cv, one, *RIDGE)


def mist(cv: Cv, y0: float, tall: float, seed: int, cols: list[str], keep: np.ndarray | None = None) -> None:
    """골짜기에 깔린 안개 띠"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 44, 4, seed, 3) - 0.5
    d = np.abs(y - y0 - np.sin(x / 47 + seed) * 2) / tall + n * 1.9
    m = clean((d < 0.6) + 0.0, 3) > 0
    if keep is not None:
        m &= keep
    lay(cv, clean((d < 0.15) + 0.0, 2), cols, m)


def woods(cv: Cv, foot: float, seed: int, step: float, size: float) -> None:
    """뒤뜰의 솔숲. 가운데는 능선이 보이게 낮고 양옆이 높다"""
    r = rng(seed)
    for k in range(int(BW / step) + 2):
        px = k * step + r.uniform(-2, 2)
        far = abs(px - 240) / 240
        s = size * (0.55 + far ** 1.6 * 1.0) * r.uniform(0.8, 1.25)
        tall = round(s * 13)
        b = round(foot + far * far * 9)
        cv.rect(round(px), b - tall // 2, 1, tall // 2 + 2, HAIR[0])
        for j in range(tall):
            t = j / max(1, tall - 1)
            tier = (j * 3 / tall) % 1
            half = (1 - t) * s * 3.4 + (1 - tier) * s * 1.6 + 0.4
            q0, q1 = round(px - half + r.uniform(-0.4, 0.4)), round(px + half)
            cv.rect(q0, b - 3 - j, q1 - q0 + 1, 1, LEAF[0] if tier < 0.55 else NIGHT[1]).px(q0, b - 3 - j, TEAL[0] if tier < 0.7 else NIGHT[1])
            if tier > 0.72 and r.random() < 0.75:
                cv.rect(q0 + 1, b - 3 - j, max(1, round(half)), 1, SNOW[1] if r.random() < 0.5 else SNOW[2])


def fence_y(px: float) -> float:
    """마당 끝 울타리의 발치. 양옆이 앞으로 굽어 나온다"""
    return 111 + ((px - 240) / 240) ** 2 * 13


def small_bell(cv: Cv, x: int, y: int) -> None:
    cv.line([(x, y), (x, y + 2)], RED[2])
    one = Cv(BW, BH)
    one.grid(x - 1, y + 3, [".m.", "lmd", "kkk"], {"m": BRASS[2], "l": BRASS[3], "d": BRASS[1], "k": BRASS[0]})
    over(cv, one, NIGHT[0])


def fence(cv: Cv) -> None:
    """주워 온 것들이 걸린 울타리"""
    step = 24
    posts = [round(12 + k * step) for k in range(20)]
    for a, b in zip([-12] + posts, posts + [BW + 12]):
        ya, yb = fence_y(a), fence_y(b)
        for up in (12, 6):
            one = Cv(BW, BH)
            timber(one, (a, ya - up), (b, yb - up), 1.3, WOOD[:5], 9940 + a + up, 0.0, grain=0.6)
            frost(one, 9945 + a + up, 1.7)
            over(cv, one, NIGHT[0])
    for a in posts:
        y = round(fence_y(a))
        one = Cv(BW, BH)
        one.rect(a - 1, y - 16, 4, 17, WOOD[3]).rect(a - 1, y - 16, 1, 17, WOOD[4]).rect(a + 2, y - 16, 1, 17, WOOD[1]).rect(a - 1, y - 17, 4, 2, SNOW[2]).rect(a, y - 18, 2, 1, SNOW[3])
        over(cv, one, NIGHT[0])
    # 걸린 것들. 가운데 셋째 칸까지는 비워 능선의 얼굴과 발이 보이게 한다
    names = list(SHOES)
    for k, a in enumerate(posts[:-1]):
        x, y = a + step // 2, round(fence_y(a + step / 2))
        kind = (k * 5 + 1) % 4
        # 앞에 선 소품과 겹치는 양 끝은 비운다
        if not 40 < x < 440:
            continue
        if kind == 0:
            for q in (-5, 1, 7):
                small_bell(cv, x + q, y - 11)
        elif kind == 1:
            cv.line([(x, y - 12), (x - 3, y - 8)], RED[2]).line([(x, y - 12), (x + 4, y - 8)], RED[2])
            shoe(cv, names[k % 6], x - 7, y - 1, k % 2 == 0, NIGHT[0])
        elif kind == 2:
            for q, t in ((-6, 0), (3, 1)):
                one = Cv(BW, BH)
                one.line([(x + q, y - 12), (x + q, y - 10)], RED[2]).rect(x + q - 2, y - 9, 5, 7, (DIRT[4], DIRT[3])[t]).rect(x + q - 2, y - 9, 1, 7, (PAPER[3], DIRT[5])[t]).rect(x + q - 2, y - 3, 5, 1, DIRT[1])
                over(cv, one, NIGHT[0])
        else:
            shield_kite(cv, x - 6, y - 15, 11, 14, 0, ((RED[2], RED[1]), (BLUE[2], BLUE[1]), (TEAL[1], TEAL[0]))[k % 3], NIGHT[0])


def helper(cv: Cv, x: int, foot: int, k: int) -> None:
    """마당 일을 돕는 작은 넋. 발이 연기처럼 흩어진다"""
    one = Cv(BW, BH)
    body = {"a": STEEL[4], "b": STEEL[3], "c": NIGHT[4], "k": INK, "s": FOX[2]}
    rows = [
        [".bb..bb.", ".abbbbc.", "aakaakbc", "aaacaabc", ".sssssc.", "aaaabbbc", "aaabbbbc", ".aabbbc.", "..abbc..", ".a.b.c..", "..b.c..."],
        ["b......b", "aabbbbbc", ".akaakc.", ".aaaaac.", "..ssss..", ".aaabbc.", "aaabbbbc", ".aabbbc.", "..abbc..", "..b.c...", ".c......"],
    ][k]
    one.grid(x, foot - len(rows), rows, body)
    over(cv, one, NIGHT[1])


def ground(cv: Cv) -> np.ndarray:
    """비질한 흙마당과 가장자리로 쓸어 모은 눈. 눈둑의 자리를 돌려준다"""
    x, y = mesh(BW, BH)
    edge = 104 + ((x - 240) / 240) ** 2 * 13
    land = y >= edge
    calm = np.clip(1.25 - ((x - 240) / 190) ** 2 - ((y - 172) / 66) ** 2, 0, 1)
    # 등불 둘레는 따뜻하고, 달빛은 뒤쪽 가운데로 떨어진다
    lay(cv, x * 0, [SOIL], land)
    # 달빛이 비켜 간 바깥쪽은 흙빛이 넓게 번진다
    dusk = np.hypot((x - 240) / 215, (y - 164) / 74) + (fbm(x, y, 46, 9, 9951, 3) - 0.5) * 1.0
    lay(cv, x * 0, [STROKE], land & (clean((dusk > 1.0) + 0.0, 3) > 0))
    # 비질 한 번마다 나란한 활 모양 결 몇 줄이 남는다. 가까울수록 크고 사람이 서는 가운데는 성기다
    r, py = rng(9952), 110.0
    while py < BH + 6:
        s = (py - 56) / 62
        px = r.uniform(-30, 0)
        while px < BW + 20:
            ln, bow, lean = s * r.uniform(13, 22), s * r.uniform(1.4, 3.0) * (1 if r.random() < 0.7 else -1), r.uniform(-0.10, 0.10)
            thin = calm[int(np.clip(py, 0, BH - 1)), int(np.clip(px, 0, BW - 1))]
            for j in range(0 if r.random() < thin * 0.45 else int(r.integers(3, 6))):
                a, b = r.uniform(-0.5, -0.25), r.uniform(0.2, 0.5)
                for q in np.arange(a * ln, b * ln):
                    t = q / ln * 2
                    qx, qy = round(px + q + j * s), round(py + j * s * 1.5 + bow * t * t + lean * q)
                    if 0 <= qx < BW and 0 <= qy < BH and land[qy, qx] and (q * 7 + j * 5) % 23 > 3:
                        # 흙빛이 드러난 자리에서는 결의 빛깔을 뒤바꾼다
                        cv.px(qx, qy, STROKE if cv.im.getpixel((qx, qy)) == rgba(SOIL) else SOIL)
            px += ln * r.uniform(0.9, 1.5)
        py += s * 5.2
    # 달빛은 땅의 결을 따라 가로로 부서진다. 한 덩이로 깔면 판석으로 보인다
    pool = np.hypot((x - 240) / 170, (y - 108) / 34) + (fbm(x, y, 15, 1.7, 9955, 2) - 0.5) * 2.6
    lay(cv, x * 0, [STEEL[2]], land & (clean((pool < 0.12) + 0.0, 2) > 0))
    # 달을 등진 울타리 기둥의 그림자가 마당으로 눕는다
    for a in range(12, BW, 24):
        for j in range(17):
            if j < 7 or j % 2:
                cv.rect(round(a + (a - 240) * j * 0.012), round(fence_y(a) + j), 3 if j < 7 else 2, 1, STEEL[0])
    for lx in LAMPS:
        q = np.hypot((x - lx) / 46, (y - 152) / 12) + (fbm(x, y, 12, 2.6, 9956, 2) - 0.5) * 0.6
        lay(cv, clean((q < 0.5) + 0.0, 2), [ROCK[3], DIRT[2]], land & (clean((q < 0.95) + 0.0, 3) > 0))
    # 눈둑. 울타리 밑과 양옆, 앞 모서리에 쌓였다
    wob = (fbm(x, y, 22, 7, 9957, 3) - 0.5)
    side = np.abs(x - 240)
    limit = 192 + np.clip((y - 112) / 128, 0, 1) * 26
    bank = (side - limit) / 26 + wob * 1.9
    back = (edge + 7 - y) / 5 + wob * 2.4
    front = (y - 233) / 6 + np.clip((side - 150) / 40, -2, 1) + wob * 2.0
    s = np.maximum(np.maximum(bank, back), front)
    m = land & (clean((s > 0) + 0.0, 3) > 0)
    lev = np.where(s < 0.18, 1.0, 2.0) + (fbm(x, y, 16, 3.5, 9958, 3) - 0.5) * 3.2 - 0.15
    lay(cv, clean(np.clip(np.floor(lev), 0, 3), 3), SNOW, m)
    # 눈둑의 아랫선에 앉은 그늘
    lip = land & ~m & np.vstack([np.zeros((2, BW), bool), m[:-2]])
    lay(cv, x * 0, [STEEL[0]], lip)
    return m


LAMPS = (92, 388)


def flank(cv: Cv, flip: bool) -> None:
    """화면 양옆의 벼랑과 거기 뿌리내린 늙은 소나무"""
    w, h = 150, 170
    one = Cv(w, h)
    x, y = mesh(w, h)
    # 벼랑. 바깥으로 갈수록 높다
    def rocks(forms: Sequence[tuple[float, float, float, float, int]]) -> None:
        rock = Cv(w, h)
        for cx, cy, rx, ry, s in forms:
            form = dome(rx, ry, 9960 + s + 20 * flip, CRAG, power=3.0, line=None)
            gx, gy = mesh(form.w, form.h)
            crag(form, alpha(form), CRAG, 9960 + s + 20 * flip, 21, 25, 0.2 - (gx / form.w - 0.4) * 1.2 - (gy / form.h - 0.4) * 1.6)
            put(rock, frost(form, 9966 + s, 5).outline(INK), cx, cy)
        one.paste(rock, 0, 0)
    rocks(((6, 40, 22, 36, 0), (4, 92, 22, 32, 2)))
    # 벼랑 틈에서 뻗은 한 줄기. 뿌리가 아래로 곧게 갈라지면 다리로 보이므로 밑동을 앞 바위로 가린다
    tree = Cv(w, h)
    lean = 4 if flip else 0
    for k, pts in enumerate(([(30, 118, 10), (27, 98, 8.6), (32 - lean, 78, 7.8), (25 + lean, 56, 7), (27, 40, 6.2), (36, 26, 5.4), (48, 19, 4.4), (62, 16, 3.2)], [(30, 100, 6), (41, 108, 4.4), (50, 117, 3)],
                             [(27, 52, 4.4), (44, 47, 3.2), (60, 48, 2.2)], [(28, 74, 4), (17, 66, 3), (10, 68, 1.8)])):
        tube(tree, pts, BARK, 9970 + k + 10 * flip, 1.3)
    # 옹이와 거북 등처럼 갈라진 껍질
    m, r = alpha(tree), rng(9990 + flip)
    for _ in range(90):
        a, b = int(r.integers(12, 60)), int(r.integers(14, 116))
        if m[b, a] and m[b + 3, a]:
            tree.line([(a, b), (a + int(r.integers(-1, 2)), b + int(r.integers(2, 5)))], BARK[0 if r.random() < 0.6 else 1])
    tree.oval(26, 82, 6, 8, BARK[0]).oval(27, 84, 3, 5, BARK[1])
    over(one, tree)
    rocks(((49, 128, 11, 15, 3), (16, 126, 22, 19, 4)))
    bough(one, [(64, 52, 20, 13), (10, 26, 22, 15), (88, 24, 22, 13), (40, 14, 26, 14), (68, 18, 24, 13)] if not flip else [(58, 54, 19, 13), (12, 24, 22, 15), (82, 28, 22, 13), (38, 15, 25, 14), (62, 17, 23, 13)],
          9980 + 10 * flip, 0.62)
    # 눈이 부서지지 않게 맨 위 석 줄은 비운다
    one.rect(0, 0, w, 3, None)
    paste_in(cv, one.flip() if flip else one, BW - w + 2 if flip else -2, 0)


def bg(ps: dict[str, Cv]) -> Cv:
    cv = Cv(BW, BH)
    cv.rect(0, 0, BW, BH, NIGHT[1])
    sky(cv)
    far = [NIGHT[2], NIGHT[2], NIGHT[3], NIGHT[3], NIGHT[4]]
    # 네 봉우리. 가운데의 다섯째가 호랑이다
    for q, ramp in (((62, 46, 26, 108, 9911), far), ((106, 27, 22, 108, 9912), far), ((374, 22, 27, 108, 9913), far), ((424, 42, 28, 108, 9914), far)):
        spire(cv, *q, ramp)
    for q in ((82, 70, 14, 108, 9915), (126, 76, 10, 108, 9916), (350, 74, 11, 108, 9917), (400, 66, 13, 108, 9918), (30, 66, 18, 108, 9919), (456, 66, 18, 108, 9921)):
        spire(cv, *q, [NIGHT[1], NIGHT[2], NIGHT[2], NIGHT[3], NIGHT[4]], 0.45)
    falls(cv, 380, 40, 102)
    mist(cv, 92, 9, 9925, [STEEL[2], STEEL[3]])
    tiger_ridge(cv)
    mist(cv, 101, 5, 9926, [STEEL[3], STEEL[4]])
    splash(cv, 382, 92)
    woods(cv, 103, 9927, 8.5, 1.0)
    flank(cv, False)
    flank(cv, True)
    ground(cv)
    fence(cv)
    # 작은 방울만 걸린 칸 앞에 세워 연이나 신과 겹치지 않게 한다
    helper(cv, 180, 122, 0)
    helper(cv, 286, 122, 1)
    # 싸리비를 쥔 넋
    cv.line([(189, 107), (193, 118)], INK, 3).line([(189, 107), (193, 118)], DIRT[4]).poly([(191, 117), (196, 117), (199, 123), (191, 123)], PAPER[1]).line([(192, 123), (199, 123)], DIRT[1])

    def near(n: str, px: int, foot: int) -> None:
        one = ps[f"{ID}_{n}"]
        cv.oval(px + 1, foot - 4, one.w - 2, 7, STEEL[0])
        paste_in(cv, one, px, foot - one.h + 1)
    near("lamp0", LAMPS[0] - 14, 152)
    near("lamp0", LAMPS[1] - 14, 152)
    near("bells", 8, 176)
    near("persimmons", 430, 176)
    near("shoes", 1, 232)
    near("kites", 432, 233)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

def mobs() -> list[Image.Image]:
    name = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_testroom.png"
    return [cell(name, 0, k % 4, 48, 48) for k in range(6)]


def king(col: int = 0) -> tuple[Image.Image, int, int]:
    who = "sangun" if (SHEETS / "boss_sangun.json").exists() else "flametiger"
    d = json.loads((SHEETS / f"boss_{who}.json").read_text(encoding="utf-8"))
    return cell(f"boss_{who}.png", col, 0, d["fw"], d["fh"]), d["ox"], d["oy"]


FORK = ["#############", "#############", "#...#...#...#", "#...#...#...#", "##.###.###.##", "##.###.###.##", "#...........#", "#...........#", "#############"]
HALL = ["#############", "#############"] + ["#...........#"] * 6 + ["#############"]


def room(ts: dict[str, Cv], ps: dict[str, Cv], nooks: tuple[str, str, str] | None) -> Cv:
    """굴의 방. core/room.ts와 같은 짜임이고, 둘레에 벽 윗면을 더 깐다. nooks는 벽 앞 세 자리의 소품이고, 없으면 왕의 방이다"""
    lord, more = nooks is None, 3
    plan = HALL if lord else FORK
    cw, ch = 13 + more * 2, 9 + more * 2
    cv, r = Cv(cw * T, ch * T), rng(9990 + lord)
    solid = lambda i, j: not (0 <= i < 13 and 0 <= j < 9) or plan[j][i] == "#"
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(-more, 9 + more):
        for i in range(-more, 13 + more):
            px, py = (i + more) * T, (j + more) * T
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (px, py, px + box[0], py + box[1]))
            cv.paste(ts[f"{ID}_{name}"], px, py)
    cv.im.alpha_composite(dark)
    cave = json.loads((SHEETS / "props_cave.json").read_text(encoding="utf-8"))
    sheet = Image.open(OUT / "props_cave.png").convert("RGBA")
    def lair(n: str) -> Image.Image:
        q = cave[n]
        return sheet.crop((q["x"], q["y"], q["x"] + q["w"], q["y"] + q["h"]))
    mine = lambda n: ps[f"{ID}_{n}"].im
    hero = lambda k: cell("heroes_field.png", 0, k * 3, 48, 48)
    ms = mobs()
    if lord:
        im, ox, oy = king()
        put_ = [(lair("maw2"), 6, 1, None), (mine("seat"), 9.2, 3, None), (im, 6, 5, (ox, oy)), (mine("lamp0"), 0.5, 3, None), (mine("pine"), 1.4, 2.2, None), (mine("tags"), 3.2, 2, None),
                (mine("persimmons"), 0.6, 6, None)]
        put_ += [(hero(k), i, j, (24, 45)) for k, (i, j) in enumerate(((3, 5), (4, 6), (3, 7), (5, 7)))]
    else:
        put_ = [(lair("maw0"), 2, 1, None), (lair("maw1"), 6, 1, None), (lair("maw2"), 10, 1, None), (lair("rope0"), 8, 7, None)]
        put_ += [(mine(n), i, j, None) for n, (i, j) in zip(nooks, ((4, 5), (0, 7), (12, 7)))]
        put_ += [(coffer(False).im, 7, 2, None), (ms[0], 2, 5, (24, 45)), (ms[1], 6, 5, (24, 45)), (ms[2], 10, 5, (24, 45)), (ms[3], 3, 6.6, (24, 45)), (hero(0), 6, 7, (24, 45)), (hero(1), 5, 7, (24, 45))]
    for im, i, j, o in sorted(put_, key=lambda q: q[2]):
        px, py = round((i + more) * T) + 12, round((j + more) * T) + 21 + (2 if im.width == 72 else 0)
        if o:
            shade_oval(cv, px, py, 56 if im.width > 48 else 18, 12 if im.width > 48 else 6)
        ox, oy = o or (im.width // 2, im.height - 1)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def battle(back: Cv, lord: bool) -> Cv:
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), px, py, 32, 61) for k, (px, py) in enumerate(((190, 150), (198, 212), (128, 134), (136, 194)))]
    if lord:
        im, ox, oy = king()
        who.append((im, 318, 196, ox, oy))
    else:
        ms = mobs()
        who += [(ms[k], px, py, 24, 45) for k, (px, py) in enumerate(((280, 150), (272, 212), (336, 136), (332, 178), (376, 220), (384, 160)))]
    for im, px, py, ox, oy in sorted(who, key=lambda q: q[2]):
        shade_oval(cv, px, py, 60 if im.width > 64 else 26, 14 if im.width > 64 else 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def spread(ts: dict[str, Cv]) -> Cv:
    """바닥, 벽 윗면, 벽 앞면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(20 * T, 8 * T), rng(9995)
    for j in range(8):
        for i in range(20):
            name = f"floor{r.integers(6)}" if i < 10 else f"top{r.integers(2)}" if j < 6 else f"{('face', 'base')[j - 6]}{r.integers(3)}"
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    return cv


def wide(back: Cv) -> Cv:
    """넓은 화면. 게임처럼 좌우로 뒤집어 양옆에 이어 붙인다"""
    cv = Cv(BW + 240, BH)
    side = back.flip().im
    cv.im.paste(side.crop((BW - 120, 0, BW, BH)), (0, 0))
    cv.im.paste(back.im, (120, 0))
    cv.im.paste(side.crop((0, 0, 120, BH)), (BW + 120, 0))
    return cv


def gather(out: Path, names: list[str]) -> None:
    """미리보기를 두 줄로 모아 한 장(all.png)에 담는다"""
    ims = [Image.open(out / f"{n}.png") for n in names]
    cols = [ims[0::2], ims[1::2]]
    big = Image.new("RGB", (sum(max(i.width for i in c) + 12 for c in cols), max(sum(i.height + 12 for i in c) for c in cols)), rgba(STEEL[0])[:3])
    x = 0
    for c in cols:
        y = 0
        for im in c:
            big.paste(im, (x, y))
            y += im.height + 12
        x += max(i.width for i in c) + 12
    big.save(out / "all.png")


SIZES = {"pine": (48, 66), "shoes": (48, 38), "bells": (32, 58), "tags": (48, 36), "kites": (46, 40), "persimmons": (46, 52), "lamp0": (28, 48), "lamp1": (28, 48), "seat": SEAT}


def main() -> None:
    ts, ps = tiles(), props()
    back = bg(ps)
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 5, bg="#ffffff")
        preview(pim, out / "props.png", 6, bg=IVORY[0])
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        for name, nooks in (("map", ("pine", "shoes", "bells")), ("map2", ("persimmons", "kites", "tags")), ("map3", ("lamp0", "pine", "lamp1")), ("map_king", None)):
            preview(room(ts, ps, nooks).im, out / f"{name}.png", 3)
        preview(spread(ts).im, out / "spread.png", 3)
        preview(wide(back).im, out / "wide.png", 2)
        gather(out, ["map", "map_king", "battle", "battle_king", "map2", "map3", "bg", "wide", "props", "spread", "tiles"])
    want = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2)) for i in range(n)}
    if want != set(ts):
        raise ValueError(f"타일 이름이 규격과 다름 {want ^ set(ts)}")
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
        raise ValueError(f"bg_{ID}: 빈 픽셀 또는 크기 오류")
    flat_top(back, f"bg_{ID}")
    for im, n in ((tim, "tiles"), (pim, "props"), (back.im, "bg")):
        check(im, f"{n}_{ID}")
    save(tim, f"tiles_{ID}.png", tpos)
    save(pim, f"props_{ID}.png", ppos)
    save(back.im, f"bg_{ID}.png")


if __name__ == "__main__":
    main()
