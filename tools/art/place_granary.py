"""벌레 먹은 쌀독(바퀴 대왕의 곳간 안쪽)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_granary.py [미리보기 폴더]
- 출력: public/assets/의 tiles_granary·props_granary(png)와 bg_granary.png, tools/art/sheets/의 json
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
from place_molehill import ball, over
from region_goblin import cell, shade_oval
from world import (BH, BW, T, alpha, chest as coffer, check, clean, clipped, fbm, flat_top, gate, glow_at, ground_uv, ink, lay, mesh,
                   paste_in, rng, spots, tile_noise)

ID = "granary"
HAIR, ROCK, DIRT, PAPER, IVORY = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["paper"], PAL["ivory"]
LACQ, SKIN, RED, BLUE, BRASS, FIRE = PAL["lacquer"], PAL["skin"], PAL["red"], PAL["blue"], PAL["brass"], PAL["fire"]
FOX = PAL["fox"]
WHITE = PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
JAR = [HAIR[0], LACQ[0], LACQ[1], SKIN[0], SKIN[1], SKIN[2]]
# 뒤쪽 그늘에 선 독
DIM_JAR = [INK, HAIR[0], LACQ[0], LACQ[0], LACQ[1], SKIN[0]]
WOOD = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
RICE = [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IVORY[3], WHITE]
STRAW = [DIRT[1], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]


# ---------------------------------------------------------------- 부품

def turned(cv: Cv, cx: float, pts: list[tuple[float, float]], ramp: list[str], seed: int = 0, bias: float = 0.0, grain: float = 0.7,
           gloss: float = 0.0) -> np.ndarray:
    """물레로 빚은 것. (y, 반폭) 점을 이은 옆모습을 돌려 왼쪽 위의 빛을 받는다. gloss는 유약의 번들거림"""
    x, y = mesh(cv.w, cv.h)
    ys, hs = np.array([p[0] for p in pts], float), np.array([p[1] for p in pts], float)
    half = np.interp(y, ys, hs)
    tilt = np.interp(y + 0.8, ys, hs) - np.interp(y - 0.8, ys, hs)
    m = (y >= ys[0]) & (y <= ys[-1]) & (np.abs(x - cx) <= half)
    s = np.clip((x - cx) / np.maximum(half, 0.5), -1, 1)
    q = np.hypot(1, tilt / 1.6)
    ny, nx, nz = -tilt / 1.6 / q, s / q, np.sqrt(1 - s * s) / q
    n = fbm(x, y, 3 + hs.max() * 0.10, 4 + hs.max() * 0.22, seed, 2) - 0.5
    lev = 0.30 + 0.40 * np.clip(-0.62 * nx - 0.62 * ny + 0.48 * nz, -0.6, 1) + bias * 0.17
    lev = lev * len(ramp) + n * grain
    if gloss:
        # 왼쪽 어깨에 세로로 길게 맺힌 빛
        lev += gloss * np.clip(1 - np.hypot((s + 0.52) / 0.16, (ny + 0.38) / 0.40), 0, 1) * 3
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1)), ramp, m)
    return m


def belly(top: float, bot: float, rx: float, neck: float = 0.62, foot: float = 0.56, wide: float = 0.42, steps: int = 24) -> list[tuple[float, float]]:
    """옹기의 옆모습. 목에서 어깨로 벌어졌다가 배에서 가장 넓고 굽으로 좁아진다"""
    out = []
    for k in range(steps + 1):
        t = k / steps
        if t < 0.05:
            w = neck
        elif t < wide:
            w = neck + (1 - neck) * math.sin(math.pi / 2 * (t - 0.05) / (wide - 0.05)) ** 0.85
        else:
            w = foot + (1 - foot) * math.cos(math.pi / 2 * ((t - wide) / (1 - wide)) ** 1.25)
        out.append((top + (bot - top) * t, rx * w))
    return out


def width_at(pts: list[tuple[float, float]], y: float) -> float:
    return float(np.interp(y, [p[0] for p in pts], [p[1] for p in pts]))


def hoop(cv: Cv, cx: float, pts: list[tuple[float, float]], y: float, sag: float, c: str, mask: np.ndarray, x0: float = -1, x1: float = 1) -> None:
    """몸통을 두른 줄. 배가 부른 만큼 아래로 처진다"""
    w = width_at(pts, y)
    for i in range(math.ceil(cx - w), math.floor(cx + w) + 1):
        s = (i - cx) / w
        j = round(y + sag * math.sqrt(max(0, 1 - s * s)))
        if x0 <= s <= x1 and 0 <= i < cv.w and 0 <= j < cv.h and mask[j, i]:
            cv.px(i, j, c)


def lid(cv: Cv, cx: float, y: float, w: float, h: float, ramp: list[str], seed: int, bias: float = 0.0) -> None:
    """옹기 뚜껑. 꼭지, 얕은 등, 밖으로 벌어진 전"""
    k = max(1.0, w * 0.16)
    one = Cv(cv.w, cv.h)
    turned(one, cx, [(y, k), (y + h * 0.26, k), (y + h * 0.30, w * 0.62), (y + h * 0.66, w * 0.9), (y + h * 0.68, w), (y + h, w)], ramp, seed, bias + 0.4)
    over(cv, one)


def rice(cv: Cv, cx: float, foot: float, half: float, tall: float, seed: int, ramp: list[str] = RICE, bias: float = 0.0, sharp: float = 1.35) -> np.ndarray:
    """쏟아진 쌀 더미. 비탈은 매끈하고 낟알만 점점이 도드라진다"""
    x, y = mesh(cv.w, cv.h)
    s = (x - cx) / half
    n = fbm(x, y, 5, 3, seed, 2) - 0.5
    lip = foot - tall * np.clip(1 - np.abs(s) ** sharp, 0, 1) ** 1.15 - (fbm(x, x * 0, 3, 9, seed + 1, 1) - 0.5) * 1.6
    m = (np.abs(s) < 1) & (y >= lip) & (y < foot)
    depth = (y - lip) / max(tall, 1)
    # 단계가 바뀌는 자리를 낟알 크기로 흩뜨린다. 매끈하게 두면 대리석 무늬로 보인다
    speck = rng(seed, 6).random((cv.h, cv.w // 2 + 2))
    speck = np.take_along_axis(speck, ((x + y % 2) // 2).astype(int), 1) - 0.5
    lev = 3.95 - s * 1.35 - depth * 1.6 + n * 0.8 + speck * 0.55 + bias
    r = rng(seed, 5)
    lev = np.clip(np.floor(lev), 0, len(ramp) - 1)
    for _ in range(int(half * tall * 0.10)):
        i, j = int(r.integers(0, cv.w - 1)), int(r.integers(0, cv.h))
        if m[j, i] and m[j, i + 1]:
            lev[j, i:i + 2] = np.clip(lev[j, i:i + 2] + r.choice([-1, 1, 1]), 0, len(ramp) - 1)
    lay(cv, lev, ramp, m)
    return m


def grains(cv: Cv, pts: list[tuple[int, int]], dark: str = PAPER[0], seed: int = 0) -> None:
    """흩어진 낟알"""
    for i, (x, y) in enumerate(pts):
        k = (i * 5 + seed) % 4
        if k == 0:
            cv.rect(x, y, 3, 1, IVORY[3]).px(x + 1, y, WHITE).rect(x, y + 1, 3, 1, dark)
        elif k == 1:
            cv.px(x, y + 1, IVORY[3]).px(x + 1, y, WHITE).px(x + 1, y + 1, dark).px(x, y + 2, dark)
        elif k == 2:
            cv.px(x, y, WHITE).px(x + 1, y + 1, IVORY[3]).px(x, y + 1, dark).px(x + 1, y + 2, dark)
        else:
            cv.rect(x, y, 2, 1, IVORY[3]).rect(x, y + 1, 2, 1, dark)


def plank(cv: Cv, x0: int, y0: int, w: int, h: int, seed: int, ramp: list[str] = WOOD, bias: float = 0.0, stand: bool = False) -> None:
    """널 한 장. 결을 따라 어두운 줄이 가고 빛 받는 모서리가 밝다"""
    x, y = mesh(cv.w, cv.h)
    a, b = (x, y) if stand else (y, x)
    n = fbm(a, b, 1.3, 9, seed, 2) - 0.5
    m = (x >= x0) & (x < x0 + w) & (y >= y0) & (y < y0 + h)
    lev = 2.9 + bias + n * 2.2 - (x - x0) / max(w, 1) * 0.5 - (y - y0) / max(h, 1) * 0.4
    lev = np.where((y == y0) | (stand & (x == x0)), np.maximum(lev + 0.9, 3 + bias), lev)
    lev = np.where((y == y0 + h - 1) | (stand & (x == x0 + w - 1)), np.minimum(lev - 1, 1.9 + bias), lev)
    lay(cv, np.clip(np.floor(lev), 0, len(ramp) - 1), ramp, m)


def eyes(cv: Cv, x: int, y: int, wide: int = 3) -> None:
    """어둠 속에서 반짝이는 새끼들의 눈"""
    cv.rect(x, y, 2, 2, BRASS[3]).rect(x + wide, y, 2, 2, BRASS[3]).px(x, y, WHITE).px(x + wide, y, WHITE).px(x + 1, y + 1, INK).px(x + wide + 1, y + 1, INK)


# 독에 붙이는 '복'. 한자 미(米)는 이 크기에서 별표로 보인다
BOK = ["#...#", "#####", "#...#", "#####", "..#..", "#####", "....#", "....#"]
# 임금 왕(王)
WANG = ["#####", "..#..", "..#..", "#####", "..#..", "..#..", "#####"]


# ---------------------------------------------------------------- 타일

# 왕겨 조각. l 밝은 면, k 밑그늘
HUSK = [["ll", ".k"], [".l", "lk"], ["l.", "kl"], ["lll", ".k."], ["k"], ["l"], ["kk"]]
# 모든 변종이 같은 자리에 두어 타일 끝에서 이웃과 이어진다
SEAM = [(-1, 4, 0), (-1, 15, 6), (7, -1, 3), (17, -1, 1)]


def bran(var: int) -> Cv:
    """왕겨가 깔린 바닥. 거의 같은 두 베이지로 얼룩을 만들어 그 위의 인물이 묻히지 않게 한다"""
    cv = Cv(T, T)
    n = tile_noise(5, 5011, var)
    lay(cv, clean((n > 0.52).astype(float), 2), [PAPER[1], DIRT[4]])
    # 발에 쓸려 결이 진 잿빛 겨. 모든 변종이 나누어 가지면 24px마다 줄이 서므로 안쪽에만 둔다
    q = rng(5015, var)
    for x, y in spots(5016 + var, 4, 1, T - 7, 6):
        ln = int(q.integers(3, 7))
        cv.rect(x, y, ln, 1, ROCK[5]).rect(x + 2, y + 1, ln - 3, 1, ROCK[5])
    put = list(SEAM) + [(x, y, i * 3 + var) for i, (x, y) in enumerate(spots(5020 + var, 11, 1, T - 4, 4.8))]
    for i, (x, y, k) in enumerate(put):
        for q in (0, T):
            for w in (0, T):
                cv.grid(x + q, y + w, HUSK[k % len(HUSK)], {"l": PAPER[2], "k": ROCK[5] if i % 3 else PAPER[0]})
    return cv


def extra(var: int) -> Cv:
    cv = bran(var + 6)
    if var == 0:
        # 흩어진 낟알 무더기. 가운데는 소복하다
        cv.oval(7, 8, 9, 6, PAPER[0]).oval(7, 7, 9, 6, PAPER[3]).oval(8, 7, 6, 4, IVORY[3])
        grains(cv, [(4, 6), (8, 5), (6, 9), (10, 8), (13, 6), (9, 11), (13, 10), (17, 9), (12, 13), (16, 13), (10, 15), (15, 16), (19, 14), (18, 18), (4, 13), (19, 5)], PAPER[0])
        return cv
    # 벌레 먹은 콩. 붉은팥, 검정콩, 누런 콩마다 구멍이 났다
    for x, y, c in ((5, 6, RED[:3]), (13, 4, [HAIR[0], HAIR[1], HAIR[3]]), (15, 13, [DIRT[1], DIRT[3], DIRT[5]]), (7, 15, [HAIR[0], HAIR[1], HAIR[3]]), (3, 12, [DIRT[1], DIRT[3], DIRT[5]])):
        cv.grid(x, y, [".mm..", "mlmm.", "mmkmd", ".mmd.", "..ss."], {"l": c[2], "m": c[1], "d": c[0], "k": INK, "s": PAPER[0]})
    # 갉은 가루
    cv.dots([(9, 11), (11, 10), (12, 12), (11, 20), (19, 9), (20, 19), (18, 20)], PAPER[3])
    return cv


def cap(cv: Cv, cx: float, cy: float, r: float, kind: int, red: bool = True) -> None:
    """위에서 본 독. 0 뚜껑, 1 뚜껑이 열려 쌀이 보인다. red는 테두리에 비친 붉은 빛"""
    x, y = mesh(cv.w, cv.h)
    d, side = np.hypot(x - cx, y - cy), (x - cx + y - cy) / r
    lay(cv, x * 0, [HAIR[0]], d < r)
    lay(cv, x * 0, [ROCK[0]], (d < r) & (d >= r - 1.3) & (side < -0.2))
    if red:
        lay(cv, x * 0, [LACQ[0]], (d < r) & (d >= r - 1.3) & (side < -0.95))
    if kind == 0:
        lay(cv, x * 0, [INK], (np.abs(d - r * 0.62) < 0.6) & (side > 0))
        lay(cv, x * 0, [ROCK[0]], (np.abs(d - r * 0.55) < 0.6) & (side < -0.4))
        lay(cv, x * 0, [ROCK[0]], (d < 2) & (side < 0.2))
    else:
        lay(cv, x * 0, [INK], d < r - 2)
        lay(cv, x * 0, [HAIR[0]], d < r - 3)
        for i, (a, b) in enumerate(((-2, -2), (1, -3), (-3, 1), (2, 0), (0, 2), (-1, 0))):
            cv.rect(round(cx) + a, round(cy) + b, 2, 1, ROCK[0] if i % 2 else ROCK[1])


def wall_top(var: int) -> Cv:
    """빼곡히 들어찬 독을 위에서 본 모습. 네 귀의 독은 모든 변종이 같아 이웃 타일과 한 개로 이어진다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, INK)
    for a in (0, T):
        for b in (0, T):
            cap(cv, a - 0.5, b - 0.5, 8.4, 0, red=False)
    cap(cv, 11.5, 11.5, (8.0, 7.2)[var], var)
    cv.dots([(11, 1), (13, 2), (12, 22)] if var else [(11, 0), (1, 11), (22, 13)], HAIR[0])
    return cv


SHELF = 22


def shelf_jar(cv: Cv, var: int) -> None:
    """시렁 위의 독. 타일마다 하나씩이라 크기와 뚜껑, 무늬를 달리해 줄 세운 티를 던다"""
    top, rx, wide = ((5, 11.4, 0.44), (7, 11.0, 0.40), (5, 11.6, 0.48))[var]
    pts = belly(top, 26, rx, 0.60, 0.66, wide)
    one = Cv(T, T * 2)
    m = turned(one, 11.5, pts, JAR, 5101 + var, 0.1, 0.5, gloss=0.75)
    if var == 0:
        # 손가락으로 유약을 훑어 낸 물결 무늬
        for i in range(T):
            s = (i - 11.5) / rx
            if abs(s) < 0.97:
                j = round(14 + math.sin(math.asin(s) * 5.2) * 1.8 + 1.5 * math.sqrt(1 - s * s))
                if m[j, i]:
                    one.px(i, j, SKIN[1] if s < 0.25 else SKIN[0])
        hoop(one, 11.5, pts, 9, 1, LACQ[0], m)
    elif var == 1:
        hoop(one, 11.5, pts, 11, 1.4, LACQ[0], m)
        # 마름모로 붙인 붉은 종이
        one.poly([(12, 7), (20, 15), (12, 23), (4, 15)], RED[1]).line([(12, 7), (4, 15), (12, 23)], RED[2])
        one.grid(10, 11, BOK, {"#": BRASS[3]})
    else:
        hoop(one, 11.5, pts, 9, 1, LACQ[0], m)
    over(cv, one)
    if var == 1:
        lid(cv, 11.5, 2, 8.6, 6, JAR, 5110, 0.3)
    elif var == 0:
        lid(cv, 11.5, 0, 8.4, 6, JAR, 5111, 0.1)
    else:
        # 금 간 독. 벌어진 틈으로 쌀이 흘러 시렁에 쌓인다
        lid(cv, 10.5, 1, 8.4, 5, JAR, 5112, 0.0)
        cv.line([(16, 7), (14, 9), (15, 11), (12, 13)], INK).line([(12, 13), (8, 12), (6, 14)], INK).line([(17, 8), (15, 10)], SKIN[1])
        cv.poly([(11, 12), (15, 11), (14, 15), (11, 15)], INK)
        cv.rect(12, 13, 3, 7, PAPER[3]).rect(12, 13, 1, 7, WHITE).rect(14, 14, 1, 5, PAPER[2]).dots([(13, 15), (13, 18)], IVORY[3]).px(16, 17, PAPER[3]).px(10, 16, PAPER[3])
        rice(cv, 13, SHELF, 9.5, 5.5, 5120, RICE[1:], 0.1)


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸을 한 번에 그려 나눈다. 두 칸의 경계에 시렁 널이 지나 어느 변종과도 이어진다"""
    h = T * 2
    cv = Cv(T, h)
    cv.rect(0, 0, T, h, INK)
    # 독 뒤의 판벽
    for k, bx in enumerate((0, 6, 18)):
        cv.rect(bx, 0, 5, SHELF, HAIR[0])
    cv.rect(0, 0, T, 2, INK)
    # 뒷줄의 독은 타일의 경계에 걸쳐 앞줄이 한 칸에 하나씩 끊겨 보이지 않게 한다
    for bx in (-0.5, T - 0.5):
        one = Cv(T, h)
        turned(one, bx, belly(5, SHELF, 9, 0.62, 0.7), DIM_JAR, 5105, 0.1, 0.0)
        over(cv, one)
        one = Cv(T, h)
        lid(one, bx, 2, 6.6, 5, DIM_JAR, 5106, 0.2)
        over(cv, one)
    shelf_jar(cv, var)
    # 시렁 널. 윗면, 앞면, 밑그늘
    for j, c in enumerate((DIRT[4], DIRT[3], DIRT[2], DIRT[2], DIRT[1], DIRT[0], INK)):
        cv.rect(0, SHELF + j, T, 1, c)
    r = rng(5130, var)
    for _ in range(4):
        a, j = int(r.integers(1, T - 7)), int(r.integers(2, 5))
        cv.rect(a, SHELF + j, int(r.integers(3, 7)), 1, DIRT[1] if j < 4 else DIRT[0])
    if var == 2:
        # 시렁 턱에 걸린 낟알
        cv.rect(5, SHELF, 15, 1, PAPER[3]).dots([(8, SHELF + 1), (12, SHELF + 1), (15, SHELF + 1), (16, SHELF + 1)], IVORY[3])
    # 아래 칸은 뒤주의 앞판. 기둥은 타일의 끝에 걸쳐 이웃과 한 개가 된다
    y0 = SHELF + 7
    for x0 in (0, 21):
        cv.rect(x0, y0, 3, h - y0, DIRT[2] if x0 else DIRT[1])
    cv.rect(21, y0, 1, h - y0, DIRT[3]).rect(0, y0, 1, h - y0, DIRT[2]).rect(2, y0, 1, h - y0, DIRT[0]).rect(3, y0, 1, 15, INK).rect(20, y0, 1, 15, INK)
    if var == 1:
        # 뒤주가 빠진 칸. 어둠 속에 작은 단지 둘
        cv.rect(4, y0, 16, 15, INK)
        for px, top, rx in ((8, y0 + 4, 4.4), (16, y0 + 2, 4.0)):
            one = Cv(T, h)
            turned(one, px, belly(top, y0 + 14, rx, 0.62, 0.62), JAR[:5], 5140 + px, -0.2, 0.5, gloss=0.5)
            over(cv, one)
            one = Cv(T, h)
            one.rect(px - 3, top - 1, 7, 2, PAPER[1] if px == 8 else LACQ[2]).rect(px - 3, top - 1, 4, 1, PAPER[3] if px == 8 else LACQ[4]).rect(px - 2, top + 1, 5, 1, PAPER[0] if px == 8 else LACQ[1])
            over(cv, one)
    else:
        for k in range(2):
            plank(cv, 4, y0 + k * 7, 16, 7, 5150 + var * 3 + k, bias=-0.35 - k * 0.3)
            cv.rect(4, y0 + 6 + k * 7, 16, 1, DIRT[0])
        if var == 0:
            # 놋쇠 자물쇠와 고리
            cv.rect(9, y0 + 2, 6, 7, INK).rect(10, y0 + 2, 5, 6, BRASS[1]).rect(10, y0 + 2, 4, 1, BRASS[3]).rect(10, y0 + 2, 1, 5, BRASS[2]).rect(12, y0 + 4, 1, 3, INK)
            for q in (5, 18):
                cv.px(q, y0 + 2, BRASS[2]).px(q, y0 + 9, BRASS[1])
        else:
            # 갉아 낸 구멍. 안에서 눈이 반짝이고 쌀이 샌다
            cv.poly([(6, y0 + 4), (8, y0 + 2), (12, y0 + 3), (15, y0 + 1), (18, y0 + 4), (17, y0 + 8), (18, y0 + 11), (14, y0 + 13), (8, y0 + 12), (6, y0 + 9)], INK)
            cv.dots([(6, y0 + 3), (9, y0 + 2), (13, y0 + 2), (16, y0 + 1), (5, y0 + 7), (19, y0 + 9)], DIRT[4])
            eyes(cv, 9, y0 + 5, 4)
            rice(cv, 12, y0 + 14, 7, 5, 5160, RICE[1:], -0.2)
    # 아래 가로대와 발치에 쓸려 쌓인 왕겨
    for j, c in enumerate((INK, DIRT[2], DIRT[1], DIRT[0])):
        cv.rect(0, h - 5 + j, T, 1, c)
    foot = [45] + [int(v) for v in r.integers(43, 47, 5)] + [45]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T - 1, 7), foot)).astype(int)
    for i in range(T):
        for j in range(int(bot[i]), h):
            k = j - int(bot[i])
            cv.px(i, j, PAPER[2] if k == 0 and (i + var) % 3 else PAPER[0] if (i * 3 + j) % 7 == 0 else PAPER[1])
    if var == 2:
        grains(cv, [(9, 44), (13, 45), (16, 43)], PAPER[0])
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"{ID}_top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{ID}_face{i}"], out[f"{ID}_base{i}"] = wall_column(i)
    return out | {f"{ID}_floor{i}": bran(i) for i in range(6)} | {f"{ID}_extra{i}": extra(i) for i in range(2)}


# ---------------------------------------------------------------- 소품

def cut(one: Cv, away: np.ndarray) -> Cv:
    """그림에서 떨어져 나간 자리를 비운다"""
    arr = np.array(one.im)
    arr[away] = 0
    out = Cv(one.w, one.h)
    return out.paste(Image.fromarray(arr, "RGBA"), 0, 0)


def brokenjar() -> Cv:
    """깨진 쌀독. 앞이 크게 떨어져 나가 안의 쌀이 쏟아진다"""
    w, h = 40, 36
    cv = Cv(w, h)
    x, y = mesh(w, h)
    pts = belly(4, 34, 14.5, 0.74, 0.60, 0.42)
    # 안쪽 벽
    back = Cv(w, h)
    back.oval(8, 3, 23, 8, LACQ[1]).oval(10, 5, 19, 6, INK).rect(11, 8, 19, 18, INK)
    cv.paste(back, 0, 0)
    one = Cv(w, h)
    m = turned(one, 19, pts, JAR, 5201, 0.15, 0.6, gloss=0.9)
    hoop(one, 19, pts, 13, 2, LACQ[0], m)
    hoop(one, 19, pts, 14, 2, SKIN[1], m, -0.9, -0.1)
    rimy = np.interp(x, [3, 7, 9, 12, 15, 18, 22, 25, 28, 31, 35], [7, 6, 9, 7, 14, 23, 26, 20, 11, 8, 8])
    one = cut(one, y < rimy)
    over(cv, one)
    # 깨진 단면은 밝은 속흙이다
    lay(cv, x * 0, [SKIN[2]], alpha(one) & (y < rimy + 1.2) & (x < 21))
    lay(cv, x * 0, [SKIN[1]], alpha(one) & (y < rimy + 1.2) & (x >= 21))
    cv.line([(15, 15), (12, 19), (13, 22), (9, 26)], INK).line([(26, 19), (29, 22), (28, 26)], INK)
    # 독 안에 찬 쌀과 앞으로 쏟아진 쌀
    fill = Cv(w, h)
    rice(fill, 21, 34, 15, 24, 5210, RICE, 0.2, 1.8)
    cv.paste(cut(fill, ~m | (y < 11 + np.abs(x - 21) * 0.35) | (y >= rimy)), 0, 0)
    spill = Cv(w, h)
    rice(spill, 24, 35, 14, 15, 5211, RICE, 0.3, 1.15)
    over(cv, spill, PAPER[1])
    # 떨어진 조각
    for px, py, g in ((3, 28, ["..kk..", ".lmmk.", "lmmmmd", ".mmdd."]), (31, 26, [".kk..", "lmmd.", "mmmdd", ".mdd."])):
        s = Cv(w, h)
        s.grid(px, py, g, {"k": SKIN[2], "l": LACQ[4], "m": SKIN[0], "d": LACQ[1]})
        over(cv, s)
    return ink(cv)


def ricehill() -> Cv:
    """쏟아진 쌀 더미에 꽂힌 바가지"""
    w, h = 40, 24
    cv = Cv(w, h)
    rice(cv, 19, 23, 18.5, 18, 5220, RICE, 0.15, 1.5)
    # 박을 갈라 만든 바가지
    one = Cv(w, h)
    one.poly([(29, 7), (35, 1), (37, 3), (32, 11)], FOX[2]).line([(29, 6), (35, 1)], FOX[3]).line([(32, 11), (37, 3)], FOX[1])
    ball(one, 23.5, 12, 9.5, 8, [FOX[0], FOX[1], FOX[2], FOX[2], FOX[3]], 0.05)
    over(cv, one)
    # 이쪽으로 벌어진 아가리. 안이 어두워야 그릇으로 읽힌다
    cv.oval(15, 6, 15, 10, FOX[3]).oval(16, 7, 13, 8, FOX[0]).oval(17, 7, 11, 5, LACQ[0])
    cv.poly([(18, 13), (21, 10), (25, 10), (28, 12), (26, 14), (20, 14)], IVORY[3]).rect(21, 10, 3, 1, WHITE).dots([(20, 12), (24, 12), (26, 13)], PAPER[2])
    front = Cv(w, h)
    rice(front, 22, 23, 12, 6, 5221, RICE, 0.4, 1.6)
    cv.paste(front, 0, 0)
    grains(cv, [(3, 20), (9, 14), (14, 18), (32, 19)], PAPER[1])
    return ink(cv)


def measure() -> Cv:
    """됫박과 말통"""
    w, h = 28, 24
    cv = Cv(w, h)
    # 말통: 널을 돌려 짜고 대나무 테를 둘렀다
    one = Cv(w, h)
    m = turned(one, 17, [(4, 8.6), (21, 8.0)], WOOD[1:], 5231, 0.5, 0.3)
    for px in (11, 14, 18, 21, 24):
        one.rect(px, 6, 1, 16, DIRT[1])
    for y in (8, 17):
        hoop(one, 17, [(4, 8.6), (21, 8.2)], y, 1.5, BRASS[2], m)
        hoop(one, 17, [(4, 8.6), (21, 8.2)], y + 1, 1.5, BRASS[0], m)
    over(cv, one)
    top = Cv(w, h)
    top.oval(8, 2, 19, 6, DIRT[4]).oval(10, 3, 15, 4, DIRT[0])
    over(cv, top)
    rice(cv, 17, 7, 7.5, 5.8, 5232, RICE[1:], 0.7)
    # 됫박: 네모난 나무 그릇. 위에서 비스듬히 보인다
    one = Cv(w, h)
    one.poly([(2, 13), (13, 13), (15, 16), (1, 16)], DIRT[4]).rect(1, 16, 15, 7, DIRT[3]).rect(1, 16, 15, 1, DIRT[5]).rect(1, 22, 15, 1, DIRT[1]).rect(14, 17, 2, 5, DIRT[2])
    one.rect(3, 19, 5, 1, DIRT[2]).rect(9, 21, 4, 1, DIRT[2]).rect(2, 18, 1, 4, DIRT[4])
    over(cv, one)
    rice(cv, 8, 16, 6.4, 6, 5233, RICE[1:], 0.5)
    # 됫박에 새긴 글자(升)
    cv.grid(5, 17, ["..#.#", "###.#", ".####", ".#..#"], {"#": LACQ[0]})
    return ink(cv)


def ricechest(line: bool = True) -> Cv:
    """갉아 먹힌 뒤주. 네 발과 두꺼운 뚜껑, 놋쇠 장석. 모서리가 뜯겨 쌀이 샌다"""
    w, h = 46, 38
    cv = Cv(w, h)
    # 다리
    for lx in (4, 36):
        plank(cv, lx, 28, 6, 9, 5240 + lx, bias=-0.5, stand=True)
    # 몸통: 널 넉 장과 기둥
    one = Cv(w, h)
    for k in range(3):
        plank(one, 8, 13 + k * 6, 30, 6, 5245 + k, bias=0.1 - k * 0.25)
        one.rect(8, 18 + k * 6, 30, 1, DIRT[0])
    for lx in (3, 36):
        plank(one, lx, 12, 6, 20, 5250 + lx, bias=0.5 if lx < 9 else 0.0, stand=True)
    one.rect(9, 13, 1, 18, INK).rect(3, 30, 39, 2, DIRT[1]).rect(3, 30, 39, 1, DIRT[3])
    over(cv, one)
    # 두꺼운 뚜껑. 윗면이 조금 보인다
    one = Cv(w, h)
    one.poly([(5, 3), (40, 3), (43, 7), (2, 7)], DIRT[4]).line([(5, 3), (40, 3)], DIRT[5])
    for a, b, n in ((9, 5, 9), (22, 4, 11), (30, 6, 8)):
        one.rect(a, b, n, 1, DIRT[3])
    plank(one, 2, 7, 42, 5, 5255, bias=0.35)
    over(cv, one)
    # 뚜껑도 귀퉁이를 갉아 먹었다
    for px, py, n in ((3, 3, 4), (3, 4, 3), (2, 5, 3), (2, 6, 2), (1, 7, 3), (1, 8, 2), (30, 3, 5), (31, 4, 3), (32, 5, 1)):
        cv.rect(px, py, n, 1, None if py < 7 and px > 3 or px < 4 else INK)
    # 장석: 자물쇠, 귀장식
    one = Cv(w, h)
    one.rect(16, 9, 9, 12, BRASS[1]).rect(16, 9, 9, 1, BRASS[3]).rect(16, 9, 1, 11, BRASS[2]).rect(24, 10, 1, 11, BRASS[0]).rect(16, 20, 9, 1, BRASS[0])
    one.rect(18, 13, 5, 5, BRASS[2]).rect(18, 13, 5, 1, BRASS[3]).rect(20, 15, 1, 3, INK).rect(17, 11, 7, 1, BRASS[3])
    over(cv, one)
    for lx in (4, 37):
        cv.rect(lx, 14, 4, 4, BRASS[1]).rect(lx, 14, 4, 1, BRASS[3]).px(lx + 1, 16, BRASS[0]).rect(lx, 26, 4, 3, BRASS[1]).rect(lx, 26, 4, 1, BRASS[2])
    # 갉은 구멍. 가장자리에 뜯긴 속나무가 밝다
    hole = [(27, 19), (29, 16), (32, 17), (35, 14), (38, 17), (41, 18), (40, 23), (42, 27), (37, 30), (32, 29), (28, 30), (26, 25)]
    big = Cv(w, h).poly([(a + (a - 34) * 0.12, b + (b - 23) * 0.16) for a, b in hole], DIRT[5])
    cv.paste(big, 0, 0)
    cv.poly(hole, INK)
    cv.dots([(28, 21), (33, 17), (39, 20), (27, 27)], DIRT[4])
    eyes(cv, 31, 21, 4)
    one = Cv(w, h)
    rice(one, 34, 37, 11, 11, 5260, RICE, 0.3, 1.2)
    over(cv, one, PAPER[0])
    return ink(cv) if line else cv


def lamp(i: int) -> Cv:
    """엎어 놓은 사발 위의 접시 등잔. 심지가 접시 끝에서 탄다"""
    w, h = 18, 28
    cv = Cv(w, h)
    turned(cv, 8.5, [(18, 2.6), (19, 3.2), (20, 5.2), (25, 7.2), (27, 7.4)], [IVORY[0], IVORY[1], IVORY[2], IVORY[3], WHITE], 5270, 0.0, 0.2)
    cv.rect(2, 25, 13, 1, BLUE[2]).rect(2, 25, 5, 1, BLUE[3]).dots([(6, 22), (9, 21), (11, 23)], BLUE[2]).line([(12, 20), (11, 22), (13, 24)], HAIR[1])
    one = Cv(w, h)
    turned(one, 8.5, [(12, 7), (13, 7), (15, 5.5), (17, 2.6), (18, 2.6)], JAR, 5271, 0.4, 0.2)
    one.rect(2, 12, 14, 1, SKIN[2]).rect(4, 12, 9, 1, FOX[2])
    over(cv, one)
    # 접시 턱으로 흘러내린 기름과 심지
    cv.rect(4, 11, 2, 2, IVORY[2]).px(4, 13, FOX[2]).px(4, 14, FOX[1])
    flame = [["...r..", "..ro..", "..oor.", ".royo.", ".oyyo.", "royyyo", "oywwyo", ".oywo."],
             ["....r.", "...ro.", "..roo.", "..oyor", ".oyyo.", "royyyo", "oywwyo", ".oywo."],
             ["......", "..r...", ".ro.r.", ".ooro.", "royyo.", "oyyyyo", "oywwyo", ".oywo."]][i]
    cv.grid(2, 3, flame, {"r": FIRE[1], "o": FIRE[2], "y": FIRE[3], "w": FIRE[4]})
    return ink(cv)


def book(cv: Cv, x0: int, y0: int, w: int, h: int, c: list[str], left: bool = True) -> None:
    """눕힌 헌 책. 책등을 붉은 실로 다섯 번 꿰맸다"""
    one = Cv(cv.w, cv.h)
    one.rect(x0, y0, w, h, c[1]).rect(x0, y0, w, 1, c[2]).rect(x0, y0 + h - 1, w, 1, c[0])
    a = x0 + (5 if left else 0)
    one.rect(a, y0 + 1, w - 5, h - 2, PAPER[2]).rect(a, y0 + 1, w - 5, 1, PAPER[3])
    for j in range(y0 + 2, y0 + h - 1, 2):
        one.rect(a, j, w - 5, 1, PAPER[1])
    s = x0 + 1 if left else x0 + w - 4
    one.rect(s, y0 + 1, 1, h - 2, RED[2]).rect(s + 2, y0 + 1, 1, h - 2, RED[1])
    over(cv, one)


def books() -> Cv:
    """좀먹은 책 더미"""
    w, h = 30, 24
    cv = Cv(w, h)
    book(cv, 3, 17, 24, 6, [BLUE[0], BLUE[1], BLUE[2]])
    book(cv, 5, 12, 21, 5, [BRASS[0], BRASS[1], BRASS[2]], False)
    # 귀퉁이를 갉아 먹은 자리
    cv.rect(24, 18, 4, 2, None).rect(26, 20, 2, 1, None).px(23, 18, PAPER[3]).px(25, 20, PAPER[3])
    # 맨 위에 펼친 책. 세로로 쓴 글줄 사이를 좀이 뚫었다
    one = Cv(w, h)
    one.poly([(3, 4), (9, 2), (15, 4), (15, 11), (9, 9), (3, 11)], PAPER[3]).poly([(15, 4), (21, 2), (27, 4), (27, 11), (21, 9), (15, 11)], PAPER[2])
    one.line([(3, 12), (9, 10), (15, 12), (21, 10), (27, 12)], BLUE[2]).line([(3, 4), (9, 2), (15, 4)], IVORY[3]).line([(15, 4), (15, 11)], PAPER[0]).line([(16, 4), (16, 10)], PAPER[1])
    for a, b in ((5, 5), (7, 5), (9, 4), (11, 5), (13, 5), (18, 5), (20, 5), (22, 4)):
        one.rect(a, b, 1, 2, ROCK[4]).rect(a, b + 3, 1, 2, ROCK[4])
    for a, b in ((7, 7), (20, 5)):
        one.rect(a, b, 2, 2, INK)
    # 갉아 먹힌 귀퉁이
    one = cut(one, alpha(Cv(w, h).poly([(24, 1), (28, 1), (28, 8), (26, 7), (26, 5), (24, 5)], INK)))
    over(cv, one)
    return ink(cv)


SEAT = (134, 104)


def bowls(cv: Cv, cx: int, foot: int, n: int, seed: int) -> None:
    """포개 놓은 사발"""
    for k in range(n):
        one = Cv(cv.w, cv.h)
        y, c = foot - 6 - k * 5, cx + (k * 7 + seed) % 3 - 1
        turned(one, c, [(y - 1, 8.4), (y, 8.4), (y + 3, 6.4), (y + 5, 3.4), (y + 6, 3.4)], [IVORY[0], IVORY[1], IVORY[2], IVORY[3], WHITE], seed + k, -0.1, 0.0)
        one.rect(c - 8, y - 1, 17, 1, WHITE).rect(c - 7, y + 2, 14, 1, BLUE[2]).rect(c - 7, y + 2, 5, 1, BLUE[3])
        over(cv, one)


def straw_mat(cv: Cv, x0: int, x1: int, y0: int, y1: int, lean: int = 8) -> None:
    """거적. 짚을 가로로 엮고 날실로 묶었다. 양 끝은 풀려 있다"""
    x, y = mesh(cv.w, cv.h)
    r = rng(5290)
    for j in range(y0, y1):
        t = (j - y0) / (y1 - y0)
        a, b = round(x0 - lean * t), round(x1 + lean * t)
        a, b = a + int(r.integers(-2, 3)), b + int(r.integers(-2, 3))
        for i in range(a, b):
            k = 2 + ((i // 3 + j * 2) % 5 == 0) - ((i + j * 3) % 7 == 0) - (j % 3 == 2)
            cv.px(i, j, STRAW[max(0, min(4, k + (t < 0.15)))])
    for k in range(9):
        t = k / 8
        a, b = x0 + 5 + (x1 - x0 - 10) * t, x0 - lean + 6 + (x1 - x0 + lean * 2 - 12) * t
        for j in range(y0, y1):
            q = (j - y0) / (y1 - y0)
            if j % 3:
                cv.px(round(a + (b - a) * q), j, DIRT[1])


def lying(cv: Cv, mx: float, my: float, r: float, long: float, rise: float, seed: int, shade: float = 0.0, ramp: list[str] = JAR) -> tuple[np.ndarray, np.ndarray]:
    """입을 이쪽으로 하고 누운 독. 뒤에서 앞으로 고리를 겹쳐 몸통을 만든다. 테두리와 구멍의 자리를 돌려준다"""
    x, y = mesh(cv.w, cv.h)
    lev, body = np.zeros(x.shape), np.zeros(x.shape, bool)
    n = fbm(x, y, 4 + r * 0.12, 4 + r * 0.12, seed, 2) - 0.5
    steps = max(24, round(long * 1.5))
    prof = lambda t: float(np.interp(t, [0, 0.06, 0.12, 0.28, 0.45, 0.62, 0.8, 0.92, 1.0], [0.90, 0.90, 0.99, 1.10, 1.13, 1.08, 0.92, 0.74, 0.60]))
    for k in range(steps, -1, -1):
        t = k / steps
        q = r * prof(t)
        cx, cy = mx + long * t, my - rise * t
        nx, ny = (x - cx) / (q * 0.93), (y - cy) / q
        m = np.hypot(nx, ny) < 1
        slope = (prof(min(1, t + 0.02)) - prof(max(0, t - 0.02))) * 9
        v = 2.7 - ny * 1.75 - nx * 0.55 - slope * 0.35 + n * 0.7 + shade
        # 물레 자국
        v = v - 0.9 * (k in (round(steps * 0.30), round(steps * 0.34)))
        # 등에 맺힌 유약의 빛
        v = v + 2.2 * np.clip(1 - np.hypot((ny + 0.74) / 0.12, (t - 0.42) / 0.26), 0, 1)
        lev, body = np.where(m, v, lev), body | m
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1)), ramp, body)
    # 테두리와 구멍
    d = np.hypot((x - mx) / (r * 0.93), (y - my) / r)
    lip, hole = d < 1.0, d < 0.84
    s = (x - mx + (y - my) * 1.2) / r
    lay(cv, x * 0, [INK], (d < 1.0 + 1.3 / r) & body)
    lay(cv, np.clip(np.floor(3.2 - s * 1.1 + n * 0.8 + shade), 1, 5), ramp, lip)
    lay(cv, x * 0, [INK], (d < 0.84 + 1.2 / r))
    return lip & ~hole, hole


def seat() -> Cv:
    """뉘어 놓은 거대한 쌀독 왕좌. 왕이 앞에 앉아도 가려지지 않게 볼거리를 테두리와 양 끝에 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 부른 배가 캔버스 위로 넘지 않는 가장 큰 크기
    mx, my, r = 59, 52, 43
    rim, hole = lying(cv, mx, my, r, 26, 5, 5301, 0.35)
    # 안쪽 벽: 왕과 더듬이가 붉은 갈색이라 뒤를 어둡게 비워 둔다
    d = np.hypot((x - mx) / 0.93, y - my) / r
    n = fbm(x, y, 7, 5, 5302, 2) - 0.5
    lev = 0.2 + (y - my + r) / r * 1.9 + (d > 0.72) * (y - my) / r * 0.8 + n * 0.4
    lay(cv, clean(np.clip(np.floor(lev), 0, 4), 2), [INK, HAIR[0], LACQ[0], LACQ[0], LACQ[1]], hole)
    for k, f in enumerate((0.70, 0.55)):
        lay(cv, x * 0, [ROCK[0] if k else LACQ[0]], hole & (np.abs(d - f) < 0.010) & (y < my + 14))
    # 안쪽 어둠에 숨은 새끼들
    for ex, ey, q in ((30, 32, 3), (81, 28, 3), (40, 20, 3), (69, 17, 3), (24, 46, 3), (88, 44, 4)):
        eyes(cv, ex, ey, q)
    # 위쪽 테두리가 크게 이 빠졌다. 깨진 단면은 밝은 속흙
    away = alpha(Cv(w, h).poly([(22, -2), (62, -2), (56, 9), (50, 8), (47, 15), (41, 13), (37, 20), (31, 19), (27, 25), (20, 24), (14, 20)], INK))
    lost = away & (d > 0.80)
    solid = alpha(cv)
    keep = solid & ~lost
    edge = keep & (np.roll(lost, 1, 0) | np.roll(lost, 1, 1) | np.roll(lost, 2, 0)) & (d > 0.80)
    cv = cut(cv, lost)
    lay(cv, x * 0, [SKIN[2]], edge)
    # 금 간 자리를 놋쇠 꺾쇠로 기웠다
    for pts in ([(97, 28), (101, 38), (96, 46), (103, 56)], [(92, 14), (98, 21), (107, 22)]):
        cv.line(pts, INK)
    for a, b in ((95, 33), (94, 43), (96, 52)):
        cv.rect(a, b, 9, 3, INK).rect(a, b, 9, 2, BRASS[2]).rect(a, b, 4, 1, BRASS[3]).px(a, b + 2, BRASS[1]).px(a + 8, b + 2, BRASS[1])
    # 거적 깔개
    mat = Cv(w, h)
    straw_mat(mat, 14, 119, 88, 103, 8)
    over(cv, mat)
    # 입에서 쏟아진 쌀이 왕의 방석이다
    heap = Cv(w, h)
    rice(heap, mx + 1, 95, 49, 27, 5310, RICE, 0.1, 1.9)
    over(cv, heap, PAPER[0])
    grains(cv, [(22, 88), (33, 80), (46, 74), (60, 78), (74, 74), (86, 82), (95, 90), (52, 90), (70, 92)], PAPER[1])
    # 왼쪽: 꽂아 세운 놋숟가락 깃대와 사발 등잔
    one = Cv(w, h)
    one.rect(8, 26, 3, 68, BRASS[2]).rect(8, 26, 1, 68, BRASS[3]).rect(10, 26, 1, 68, BRASS[0])
    # 술잎. 오목해서 왼쪽 위가 어둡고 오른쪽 아래가 밝다. 볼록하게 칠하면 풍선으로 보인다
    half = np.where(y < 15, 7.6 * np.sqrt(np.clip(1 - ((y - 15) / 10) ** 2, 0, 1)), 1.4 + 6.2 * np.cos(np.clip((y - 15) / 14, 0, 1) * math.pi / 2) ** 0.8)
    leaf = (np.abs(x - 9) <= half) & (y >= 6) & (y < 29)
    dish = (np.abs(x - 9) <= half - 1.6) & (y >= 8) & (y < 24)
    lay(one, np.where(x + y * 0.6 < 21, 1, 0), [BRASS[2], BRASS[3]], leaf)
    lay(one, np.clip(np.floor(0.9 + (x - 9) / 6 * 0.9 + (y - 15) / 8 * 0.9), 0, 2), BRASS, dish)
    one.rect(4, 11, 1, 4, WHITE)
    # 붉은 천
    for k in range(17):
        q = round(math.sin(k * 0.5) * 1.2)
        one.rect(11 + q, 30 + k, 9 - (k > 13) * (k - 13) * 2, 1, RED[2]).rect(17 + q, 30 + k, 3 - (k > 13), 1, RED[1])
    one.rect(8, 29, 14, 2, DIRT[3]).rect(8, 29, 14, 1, DIRT[5])
    one.grid(13, 34, WANG, {"#": BRASS[3]})
    over(cv, one)
    # 오른쪽: 사발 더미와 꽂힌 나무 주걱
    one = Cv(w, h)
    one.rect(121, 36, 4, 58, DIRT[3]).rect(121, 36, 1, 58, DIRT[5]).rect(124, 36, 1, 58, DIRT[1])
    x2, y2 = x - 122.5, y - 24
    paddle = (np.hypot(x2 / 8.5, y2 / 14) < 1) & (y < 40)
    lay(one, np.clip(np.floor(3.4 - x2 / 8 * 1.2 - y2 / 14 * 0.5 + (fbm(x, y, 1.6, 9, 5320, 2) - 0.5) * 1.6), 1, 5), WOOD, paddle)
    lay(one, x * 0, [DIRT[5]], paddle & ~np.roll(paddle, 1, 1))
    for a, b in ((118, 14), (125, 17), (121, 30), (127, 27)):
        one.rect(a, b, 2, 1, IVORY[3]).px(a, b + 1, PAPER[1])
    over(cv, one)
    bowls(cv, 109, 100, 4, 5330)
    pile = Cv(w, h)
    rice(pile, 123, 102, 9, 7, 5331, RICE, 0.0)
    over(cv, pile, PAPER[0])
    pile = Cv(w, h)
    rice(pile, 10, 102, 8, 8, 5332, RICE, 0.2)
    over(cv, pile, PAPER[0])
    cv.paste(lamp(0), 18, 74)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"brokenjar": brokenjar(), "ricehill": ricehill(), "measure": measure(), "chest": ricechest(), "books": books(), "seat": seat()}
    out |= {f"lamp{i}": lamp(i) for i in range(3)}
    return {f"{ID}_{n}": c for n, c in out.items()}


# ---------------------------------------------------------------- 전투 배경

FLOOR_Y = 102
HUSKS = [ROCK[2], ROCK[3], DIRT[2], PAPER[0], DIRT[4], PAPER[1]]
# 빛줄기에 든 자리와 그늘에 잠긴 자리에서 한 단계씩 오르내리는 색
STAIRS = ([INK, HAIR[0], ROCK[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4]], WOOD[1:], [LACQ[0], LACQ[1], SKIN[0], SKIN[1], SKIN[2], SKIN[3]], RICE)
LIFT = {a: b for q in STAIRS for a, b in zip(q, q[1:])}
DUSK = {b: a for q in STAIRS for a, b in zip(q, q[1:])} | {LACQ[0]: HAIR[0], DIRT[0]: ROCK[0], PAPER[0]: ROCK[3], BRASS[3]: BRASS[2], BRASS[2]: BRASS[1], BRASS[1]: BRASS[0], BRASS[0]: DIRT[0]}
LAMPS = [(356, 96), (429, 97)]
# 창살로 든 빛이 떨어지는 자리
BEAM = [(104, 18), (148, 18), (288, 118), (196, 118)]
# 빛줄기에 든 빈 공기. 뒷벽은 먼지가 빛나 더 밝다
DUST = {INK: ROCK[1], HAIR[0]: ROCK[2], ROCK[0]: ROCK[3], ROCK[1]: ROCK[4], ROCK[2]: ROCK[5]}


def shift(cv: Cv, mask: np.ndarray, steps: dict[str, str]) -> None:
    cv.paste(Image.fromarray(np.where(mask[:, :, None], np.array(cv.recolor(steps).im), 0).astype(np.uint8), "RGBA"), 0, 0)


def walls(cv: Cv, glow: np.ndarray) -> None:
    """세로 널을 댄 안벽과 가로 띳장"""
    x, y = mesh(BW, BH)
    r = rng(5400)
    lev = np.zeros((BH, BW))
    px = 0
    while px < BW:
        w = int(r.integers(9, 16))
        tone = r.random() - 0.5
        m = (x >= px) & (x < px + w)
        n = fbm(x, y, 1.4, 22, 5401 + px, 2) - 0.5
        lev = np.where(m, 1.9 + tone * 0.9 + n * 1.5 - (x == px + w - 1) * 2 + (x == px) * 0.5, lev)
        px += w
    lev = lev + glow
    lay(cv, np.clip(np.floor(lev), 0, 4), [INK, HAIR[0], ROCK[0], ROCK[1], ROCK[2]], y < FLOOR_Y + 6)
    for by in (30, 78):
        for j, q in enumerate((3.2, 2.4, 2.0, 1.4, 0)):
            lay(cv, np.clip(np.floor(q + glow + (fbm(x, y, 14, 2, 5410 + by, 2) - 0.5) * 1.4), 0, 4), [INK, HAIR[0], ROCK[0], ROCK[1], ROCK[2]], y == by + j)


def window(cv: Cv, x0: int, y0: int, w: int, h: int) -> None:
    """높은 살창. 바깥은 환하다"""
    one = Cv(BW, BH)
    one.rect(x0 - 4, y0 - 4, w + 8, h + 8, WOOD[2]).rect(x0 - 4, y0 - 4, w + 8, 1, WOOD[4]).rect(x0 - 4, y0 - 4, 1, h + 8, WOOD[4]).rect(x0 - 4, y0 + h + 2, w + 8, 2, WOOD[1]).rect(x0 + w + 3, y0 - 4, 1, h + 8, WOOD[1])
    x, y = mesh(BW, BH)
    n = fbm(x, y, 12, 5, 5420, 2)
    lay(one, clean(1 + (n > 0.42) + (n > 0.62).astype(float) + (y > y0 + h * 0.6)), [PAPER[2], PAPER[3], IVORY[3], WHITE], (x >= x0) & (x < x0 + w) & (y >= y0) & (y < y0 + h))
    for i in range(x0 + 5, x0 + w - 1, 7):
        one.rect(i, y0, 3, h, WOOD[2]).rect(i, y0, 1, h, WOOD[4])
    one.rect(x0, y0 + h // 2, w, 2, WOOD[2]).rect(x0, y0 + h // 2, w, 1, WOOD[4])
    over(cv, one)


def big_jar(cv: Cv, cx: float, top: float, bot: float, rx: float, seed: int, bias: float = 0.0, cap: bool = True, wave: bool = True, ramp: list[str] = JAR) -> np.ndarray:
    """사람 키의 몇 배는 되는 독"""
    pts = belly(top, bot, rx, 0.62, 0.54, 0.44, 60)
    one = Cv(BW, BH)
    m = turned(one, cx, pts, ramp, seed, bias, 0.55, gloss=1.0)
    ht = bot - top
    # 목의 전과 어깨의 띠
    neck = rx * 0.66
    lay(one, np.zeros((BH, BW)), [ramp[1]], m & (np.abs(mesh(BW, BH)[1] - top - ht * 0.055) < 1))
    for q, s in ((0.17, ht * 0.05), (0.20, ht * 0.05)):
        hoop(one, cx, pts, top + ht * q, s, ramp[1], m)
        hoop(one, cx, pts, top + ht * q + 1, s, ramp[4], m, -0.85, -0.1)
    if wave:
        # 손가락 세 개로 훑은 유약 무늬
        for f in (0, 3):
            for i in range(round(cx - rx), round(cx + rx) + 1):
                s = (i - cx) / rx
                if abs(s) < 0.98:
                    a = math.asin(s)
                    j = round(top + ht * 0.40 + f + abs(math.sin(a * 4.2 + 0.6)) * -ht * 0.09 + math.sqrt(1 - s * s) * ht * 0.06)
                    if 0 <= i < BW and m[j, i]:
                        one.px(i, j, ramp[4] if s < -0.1 else ramp[3] if s < 0.4 else ramp[2])
    if cap:
        lid(one, cx, top - ht * 0.13, neck * 1.12, ht * 0.16, ramp, seed + 1, bias)
    over(cv, one)
    return m


def cascade(cv: Cv, pts: list[tuple[float, float, float]], seed: int) -> None:
    """금에서 쏟아지는 쌀 폭포. (가운데 x, y, 반폭)"""
    x, y = mesh(BW, BH)
    c = np.interp(y, [p[1] for p in pts], [p[0] for p in pts])
    w = np.interp(y, [p[1] for p in pts], [p[2] for p in pts])
    w = w + (fbm(x * 0 + 3, y, 5, 3, seed, 2) - 0.5) * 3
    s = (x - c) / w
    m = (np.abs(s) < 1) & (y >= pts[0][1]) & (y <= pts[-1][1])
    n = fbm(s * 8 + 30, y, 1.0, 11, seed + 1, 2) - 0.5
    lay(cv, x * 0, [LACQ[0]], (np.abs(s) < 1 + 1.4 / w) & (y >= pts[0][1]) & (y <= pts[-1][1] - 6))
    lay(cv, np.clip(np.floor(3.9 - s * 1.2 + n * 3.4), 1, 5), RICE, m)
    r = rng(seed, 3)
    for _ in range(46):
        j = float(r.uniform(pts[0][1] + 4, pts[-1][1]))
        a = int(np.interp(j, [p[1] for p in pts], [p[0] for p in pts]) + r.choice([-1, 1]) * (np.interp(j, [p[1] for p in pts], [p[2] for p in pts]) + r.uniform(1, 7)))
        cv.rect(a, int(j), 1, 2, IVORY[3] if r.random() < 0.6 else PAPER[2])


def ladder(cv: Cv, a: tuple[int, int], b: tuple[int, int]) -> None:
    """큰 독에 기대어 놓은 사다리. 독이 얼마나 큰지 알려 준다"""
    one = Cv(BW, BH)
    n = a[1] - b[1]
    for k in range(n):
        px, py = round(a[0] + (b[0] - a[0]) * k / n), a[1] - k
        w = 11 - round(k / n * 2)
        if k % 6 == 3:
            one.rect(px, py, w, 1, DIRT[4]).rect(px, py + 1, w, 1, DIRT[1])
        one.rect(px, py, 2, 1, DIRT[4]).px(px + 1, py, DIRT[3]).rect(px + w, py, 2, 1, DIRT[3]).px(px + w + 1, py, DIRT[1])
    over(cv, one)


def bug(cv: Cv, x: int, y: int, left: bool = False, load: bool = True) -> None:
    """낟알을 나르는 새끼 바퀴. y는 발이 닿는 줄"""
    s = -1 if left else 1
    one = Cv(BW, BH)
    one.rect(x - 2, y - 4, 5, 3, LACQ[1]).rect(x - 1, y - 5, 3, 1, LACQ[2]).px(x - s, y - 4, SKIN[1]).dots([(x - 2, y - 1), (x, y - 1), (x + 2, y - 1)], INK)
    one.px(x + 2 * s, y - 4, BRASS[3]).dots([(x + 3 * s, y - 6), (x + 4 * s, y - 7), (x + 2 * s, y - 5)], INK)
    if load:
        one.rect(x - 2, y - 8, 5, 2, WHITE).rect(x - 1, y - 9, 3, 1, WHITE).rect(x - 1, y - 7, 4, 1, PAPER[3]).rect(x - 2, y - 6, 5, 1, INK)
    cv.paste(one, 0, 0)


def crew(cv: Cv) -> None:
    """왕의 독으로 쌀을 나르는 새끼들"""
    for px, py, load in ((290, 112, True), (304, 113, True), (332, 114, True), (376, 112, True), (214, 114, False)):
        bug(cv, px, py, load=load)
    bug(cv, 312, 78, True, False)


def soybrick(cv: Cv, x: int, y: int, k: int) -> None:
    """새끼줄로 묶어 매단 메주"""
    one = Cv(BW, BH)
    one.rect(x, 2, 1, y - 2, PAPER[0])
    one.rect(x - 6, y, 13, 11, DIRT[2]).rect(x - 6, y, 13, 1, DIRT[4]).rect(x - 6, y, 1, 10, DIRT[3]).rect(x - 5, y + 1, 7, 4, DIRT[3]).rect(x + 5, y + 1, 2, 10, DIRT[1]).rect(x - 6, y + 10, 13, 1, DIRT[1])
    one.dots([(x - 3, y + 7), (x + 2, y + 3), (x + 3, y + 8)], DIRT[1]).dots([(x - 2, y + 2), (x + 1, y + 6)], PAPER[2])
    one.rect(x, y, 1, 11, PAPER[2]).rect(x - 6, y + 5, 13, 1, PAPER[2]).rect(x + 1, y, 1, 11, DIRT[0]).rect(x - 6, y + 6, 13, 1, DIRT[0])
    if k % 2:
        one.px(x - 1, y + 11, PAPER[1]).px(x + 1, y + 11, PAPER[1]).px(x - 2, y + 12, PAPER[1]).px(x + 2, y + 12, PAPER[1])
    over(cv, one)


def gourd(cv: Cv, x: int, y: int) -> None:
    """매달아 말린 조롱박"""
    one = Cv(BW, BH)
    one.rect(x, 2, 1, y, PAPER[0])
    ball(one, x + 0.5, y + 4, 3.6, 4, FOX + [PAPER[3]], 0.05)
    ball(one, x + 0.5, y + 12, 6, 6, FOX + [PAPER[3]], 0.05)
    over(cv, one)


def sieve(cv: Cv, x: int, y: int, r: float) -> None:
    """벽에 건 체"""
    gx, gy = mesh(BW, BH)
    d, s = np.hypot(gx - x, gy - y), (gx - x + gy - y) / r
    one = Cv(BW, BH)
    lay(one, np.where(s < 0, 1, 0), [DIRT[2], DIRT[4]], d < r)
    lay(one, gx * 0, [DIRT[0]], d < r - 2)
    lay(one, ((gx + gy) % 3 == 0) | ((gx - gy) % 3 == 0), [ROCK[1], PAPER[0]], d < r - 3)
    over(cv, one)


def stack_chest(cv: Cv, x0: int, y0: int, w: int, h: int, seed: int, bias: float = 0.0) -> None:
    """집채만 한 뒤주"""
    one = Cv(BW, BH)
    for lx in (x0 + 4, x0 + w - 14):
        plank(one, lx, y0 + h - 8, 10, 8, seed + lx, bias=bias - 0.8, stand=True)
    n = 4
    ph = (h - 22) // n
    for k in range(n):
        plank(one, x0 + 8, y0 + 14 + k * ph, w - 16, ph, seed + k, bias=bias - 0.1 - k * 0.22)
        one.rect(x0 + 8, y0 + 13 + (k + 1) * ph, w - 16, 1, DIRT[0])
    low = y0 + 14 + n * ph
    for lx in (x0 + 2, x0 + w - 11):
        plank(one, lx, y0 + 14, 9, n * ph, seed + 40 + lx, bias=bias + (0.5 if lx < x0 + 20 else 0), stand=True)
    plank(one, x0 + 1, low, w - 2, 4, seed + 60, bias=bias - 0.2)
    over(cv, one)
    one = Cv(BW, BH)
    one.poly([(x0 + 5, y0), (x0 + w - 6, y0), (x0 + w - 1, y0 + 6), (x0, y0 + 6)], DIRT[3]).line([(x0 + 5, y0), (x0 + w - 6, y0)], DIRT[5])
    for a, b, q in ((14, 2, 18), (40, 4, 22), (58, 1, 14)):
        one.rect(x0 + a, y0 + b, q, 1, DIRT[2])
    plank(one, x0 - 1, y0 + 6, w + 2, 9, seed + 61, bias=bias + 0.3)
    over(cv, one)
    cx = x0 + w // 2
    one = Cv(BW, BH)
    one.rect(cx - 8, y0 + 9, 17, 21, BRASS[1]).rect(cx - 8, y0 + 9, 17, 1, BRASS[3]).rect(cx - 8, y0 + 9, 1, 20, BRASS[2]).rect(cx + 7, y0 + 10, 2, 20, BRASS[0]).rect(cx - 8, y0 + 29, 17, 1, BRASS[0])
    one.oval(cx - 4, y0 + 15, 9, 11, BRASS[2]).oval(cx - 4, y0 + 15, 8, 9, BRASS[3]).oval(cx - 3, y0 + 16, 8, 9, BRASS[2]).rect(cx, y0 + 18, 2, 5, INK)
    over(cv, one)
    for lx in (x0 + 2, x0 + w - 11):
        for ly in (y0 + 17, low - 9):
            cv.rect(lx, ly, 9, 6, BRASS[1]).rect(lx, ly, 9, 1, BRASS[3]).rect(lx, ly + 5, 9, 1, BRASS[0]).px(lx + 2, ly + 3, BRASS[3]).px(lx + 6, ly + 3, BRASS[3])


def far_throne(cv: Cv) -> None:
    """낟알 언덕 위에 뉘어 놓은 왕의 독. 안에 불이 켜져 있고 새끼들의 눈이 반짝인다"""
    x, y = mesh(BW, BH)
    one = Cv(BW, BH)
    mx, my, r = 384, 66, 24
    _, hole = lying(one, mx, my, r, 26, 4, 5501, 0.2)
    d = np.hypot(x - mx, (y - my - 14) * 1.1)
    lay(one, clean(np.clip(np.floor(4.8 - d / 6.2), 0, 4)), [LACQ[0], LACQ[1], LACQ[3], FOX[2], FIRE[3]], hole)
    # 안에 앉은 임자의 그림자. 긴 더듬이와 사발 관
    k = LACQ[0]
    one.oval(mx - 9, my - 5, 18, 28, k).oval(mx - 6, my - 10, 12, 10, k).poly([(mx - 7, my - 9), (mx + 7, my - 9), (mx + 4, my - 13), (mx - 4, my - 13)], k)
    one.line([(mx - 3, my - 12), (mx - 8, my - 17), (mx - 15, my - 13)], k).line([(mx + 3, my - 12), (mx + 8, my - 17), (mx + 15, my - 13)], k)
    one.rect(mx - 4, my - 6, 3, 2, BRASS[3]).rect(mx + 2, my - 6, 3, 2, BRASS[3])
    lost = alpha(Cv(BW, BH).poly([(360, 40), (386, 38), (380, 45), (376, 44), (372, 50), (367, 50), (362, 58), (356, 50)], INK))
    dd = np.hypot((x - mx) / (r * 0.93), (y - my) / r)
    keep = alpha(one) & ~(lost & (dd > 0.8))
    edge = keep & (np.roll(lost, 1, 0) | np.roll(lost, 1, 1)) & (dd > 0.8)
    one = cut(one, lost & (dd > 0.8))
    lay(one, x * 0, [SKIN[2]], edge)
    over(cv, one)


def ground(cv: Cv) -> None:
    """왕겨가 두껍게 깔린 바닥. 가운데는 두 베이지만 쓰고 가장자리로 갈수록 그늘진다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    n = fbm(u, v, 22, 4, 5601, 3) - 0.5
    side = np.clip(np.hypot((x - 240) / 250, (y - 168) / 100), 0, 1.4)
    pool = glow_at([(226, 128, 96, 0.9), (390, 112, 60, 0.6)])
    lev = 4.75 + n * (1.7 + side * 1.6) - np.clip(side - 0.5, 0, 1) * 3.4 + pool * 0.4
    seam = FLOOR_Y + np.round(fbm(x, x * 0, 5, 9, 5602, 2) * 3)
    lev = np.where(y < seam + 3, lev - 1, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, 5), 3), HUSKS, y >= seam)
    # 왕겨가 쓸린 결
    streak = fbm(u, v, 13, 1.5, 5603, 2)
    lay(cv, x * 0, [ROCK[5]], clean(((y > seam + 5) & (streak > 0.77) & (side < 0.95)).astype(float)) > 0)
    r = rng(5610)
    for k in range(420):
        px, py = int(r.integers(2, BW - 8)), int(r.integers(108, BH - 4))
        s = (py - 60) / 45
        mid = 70 < px < 410 and py > 112
        if mid and r.random() < 0.55:
            continue
        q = max(1, round(s * 0.8))
        cv.rect(px, py, q + 1, 1, PAPER[2] if k % 2 else ROCK[4] if mid else ROCK[3])
        if not mid and k % 5 == 0:
            cv.rect(px, py, q + 1, max(1, q - 1), IVORY[3]).rect(px, py + max(1, q - 1), q + 1, 1, ROCK[3])


def bg() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    glow = glow_at([(118, 34, 90, 1.6), (240, 80, 150, 0.9), (384, 66, 80, 1.5)]) - np.clip((20 - y) / 14, 0, 1.5)
    walls(cv, glow)
    # 맨 뒤 시렁에 늘어선 작은 독들
    dim = [INK, HAIR[0], LACQ[0], LACQ[1], SKIN[0], SKIN[1]]
    for k, (cx, top, bot, rx) in enumerate(((196, 44, 74, 13), (170, 48, 74, 11), (322, 42, 74, 14), (351, 47, 74, 11), (438, 38, 74, 15), (468, 44, 74, 13))):
        big_jar(cv, cx, top, bot, rx, 5510 + k, -0.4, wave=False, ramp=dim)
    for a, b in ((156, 212), (304, 366), (420, 480)):
        plank(cv, a, 74, b - a, 5, 5520 + a, bias=-0.9)
        cv.rect(a, 79, b - a, 2, INK)
    ray = alpha(Cv(BW, BH).poly(BEAM, INK)) & ~((x < 152) & (y < 43))
    shift(cv, ray & (y < FLOOR_Y), DUST)
    window(cv, 104, 18, 43, 20)
    sieve(cv, 187, 26, 8)
    ground(cv)
    for px, py, half in ((180, 111, 28), (462, 112, 38), (6, 112, 36), (88, 110, 52)):
        cv.oval(px - half, py - 5, half * 2, 9, ROCK[2])
    # 뒤쪽에 선 독 둘과 뒤주
    big_jar(cv, 178, 60, 112, 24, 5530, -0.3)
    big_jar(cv, 462, 34, 112, 36, 5532, -0.2)
    big_jar(cv, 4, 24, 112, 36, 5531, -0.5)
    stack_chest(cv, 40, 48, 92, 62, 5540, -0.1)
    # 뒤주 위의 헌 책과 됫박
    for one, px, py in ((books(), 46, 27), (measure(), 73, 26)):
        paste_in(cv, one, px, py)
    # 한가운데의 쌀독. 금이 가 쌀이 폭포처럼 쏟아진다
    big_jar(cv, 256, 27, 114, 54, 5550, 0.1)
    crack = Cv(BW, BH).poly([(238, 54), (248, 47), (254, 52), (263, 46), (270, 55), (281, 57), (275, 66), (270, 78), (262, 74), (252, 79), (245, 69), (235, 64)], INK)
    hole = alpha(crack)
    lay(cv, x * 0, [SKIN[2]], alpha(crack.copy().outline()) & ~hole & ((y > 60) | (x < 246)))
    cv.paste(crack, 0, 0)
    # 독 속에 가득한 쌀이 금 사이로 비친다
    inside = Cv(BW, BH)
    rice(inside, 257, 92, 30, 34, 5551, RICE, -0.3, 1.6)
    cv.paste(cut(inside, ~hole), 0, 0)
    for pts in ([(248, 47), (244, 40), (248, 34), (243, 29)], [(281, 57), (290, 53), (296, 59), (304, 56)], [(235, 64), (226, 67), (222, 76), (212, 79)], [(270, 78), (277, 84), (275, 92), (283, 100)], [(290, 53), (292, 45)], [(222, 76), (226, 83)]):
        cv.line([(a - 1, b + 1) for a, b in pts], JAR[1]).line(pts, INK)
    # 터지지 말라고 두른 새끼줄
    pts = belly(27, 114, 54, 0.62, 0.54, 0.44, 60)
    for j in range(4):
        w = width_at(pts, 88 + j)
        for i in range(math.ceil(256 - w), math.floor(256 + w) + 1):
            q = round(88 + j + 6 * math.sqrt(max(0, 1 - ((i - 256) / w) ** 2)))
            cv.px(i, q, (PAPER[2], PAPER[1], PAPER[0], DIRT[1])[(i + j * 2) % 5 // 2 + (j > 2)] if i < 280 else (PAPER[0], DIRT[2], DIRT[1], DIRT[0])[(i + j * 2) % 5 // 2 + (j > 2)])
    ladder(cv, (320, 106), (298, 36))
    cascade(cv, [(258, 66, 11), (260, 74, 10), (259, 90, 11), (256, 106, 16)], 5560)
    # 낟알 언덕
    for cx, foot, half, tall, seed, b in ((322, 112, 50, 20, 5570, -0.9), (200, 112, 46, 17, 5571, -0.7), (420, 116, 92, 32, 5572, -0.3)):
        rice(cv, cx, foot, half, tall, seed, RICE, b, 1.5)
    far_throne(cv)
    rice(cv, 392, 118, 70, 24, 5573, RICE, 0.0, 1.8)
    rice(cv, 252, 117, 72, 27, 5574, RICE, 0.1, 1.25)
    crew(cv)
    # 언덕 자락이 바닥으로 풀린다
    for k, (px, py, half, tall) in enumerate(((346, 119, 26, 6), (444, 121, 44, 9), (394, 122, 30, 5), (206, 118, 24, 5), (276, 121, 34, 6), (474, 126, 30, 8), (322, 121, 12, 3))):
        rice(cv, px, py, half, tall, 5585 + k, RICE, -0.1, 1.5)
    # 언덕의 밑동이 한 줄로 끊기지 않게 들쭉날쭉한 자락을 덧댄다
    reach = (fbm(x, x * 0, 13, 9, 5583, 3) - 0.28) * 16 * np.clip(np.minimum(x - 180, 40) / 40, 0, 1)
    low = 116 + np.round(reach)
    lay(cv, np.where(y > low - 1, 0, np.where(y > low - 3, 1, 2)), [PAPER[1], PAPER[2], PAPER[3]], (y >= 116) & (y <= low) & (x > 180))
    r = rng(5580)
    for k in range(330):
        a, b = int(r.normal(262, 56) if k % 2 else r.uniform(330, 476)), int(118 + abs(r.normal(0, 3.4)))
        cv.rect(a, b, int(r.integers(1, 4)), 1, IVORY[3] if r.random() < 0.5 else PAPER[3])
    for i, (a, b) in enumerate(LAMPS):
        paste_in(cv, lamp(i), a - 9, b - 13)
    # 빛 한 줄기. 앞에 놓인 것은 한 단계만 밝아진다
    shift(cv, ray & ((y > 47) | (x > 196)), LIFT)
    for k in range(60):
        t = r.random()
        px, py = round(126 + 116 * t + r.uniform(-1, 1) * (20 + 24 * t)), round(40 + 74 * t)
        if ray[py, px]:
            cv.px(px, py, PAPER[3] if k % 3 else WHITE)
    # 천장의 들보와 매달린 것들
    for k, (px, py) in enumerate(((22, 14), (40, 20), (212, 12), (330, 16), (348, 22), (414, 14), (432, 20))):
        soybrick(cv, px, py, k)
    gourd(cv, 304, 14)
    gourd(cv, 66, 9)
    gourd(cv, 398, 9)
    for j in range(13):
        lay(cv, np.clip(np.floor((0, 0, 0, 0, 1.4, 2.6, 2.4, 2.0, 1.8, 1.4, 1.0, 0, 0)[j] + (fbm(x, y, 18, 2, 5590, 2) - 0.5) * (1.6 if 3 < j < 11 else 0)), 0, 3), [INK, HAIR[0], DIRT[0], DIRT[1]], y == j)
    # 앞쪽 귀퉁이
    shade = lambda a, b, n: cv.oval(a, b, n, 6, ROCK[2])
    for one, px, py in ((brokenjar(), 440, 128), (ricechest(), -8, 130)):
        shade(px, py + one.h - 4, one.w)
        paste_in(cv, one, px, py)
    for cx, half, tall, s in ((-2, 62, 34, 5595), (486, 66, 36, 5596)):
        one = Cv(BW, BH + 4)
        rice(one, cx, BH + 3, half, tall, s, RICE, 0.0, 1.4)
        one.outline(PAPER[0])
        cv.paste(one.im.crop((0, 0, BW, BH)), 0, 0)
    for one, px, py in ((measure(), 30, 212), (lamp(2), 8, 196), (books(), 424, 213), (lamp(1), 456, 194)):
        paste_in(cv, one, px, py)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["####################", "####################", "####............####", "###..............###", "###..............###", "#.................##",
        "#......####.......##", "#......####.......##", "#.................##", "##...............###", "###......##.....####", "####################", "####################"]


def mobs() -> list[Image.Image]:
    """이 사냥터의 몹. 아직 그림이 없으면 빛깔이 비슷한 첫 지역의 몹으로 대신 본다"""
    name = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_anthill.png"
    return [cell(name, 0, k, 48, 48) for k in range(5)]


def king() -> tuple[Image.Image, int, int]:
    name = "boss_roachking" if (OUT / "boss_roachking.png").exists() and (SHEETS / "boss_roachking.json").exists() else "boss_moleking"
    d = json.loads((SHEETS / f"{name}.json").read_text(encoding="utf-8"))
    return cell(f"{name}.png", 0, 0, d["fw"], d["fh"]), d["ox"], d["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(5900)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    cv.im.alpha_composite(dark)
    put = [(ps[f"{ID}_{n}"].im, i, j, None) for n, i, j in (
        ("seat", 13.5, 3), ("brokenjar", 4, 3), ("lamp0", 7, 2), ("lamp1", 10, 8), ("lamp2", 1, 6), ("ricehill", 5, 5), ("measure", 2, 8), ("books", 8, 3), ("chest", 16, 7),
        ("ricehill", 14, 9), ("measure", 6, 9), ("books", 12, 10), ("brokenjar", 5, 10), ("chest", 3, 5))]
    put += [(gate().im, 6, 2, None), (coffer(False).im, 11, 9, None)]
    put += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j, (24, 45)) for k, (i, j) in enumerate(((9, 4), (9, 5), (3, 7), (8, 9)))]
    put += [(im, i, j, (24, 45)) for im, (i, j) in zip(mobs(), ((5, 7), (6, 4), (14, 7), (10, 10), (12, 8)))]
    im, ox, oy = king()
    put.append((im, 13.5, 4, (ox, oy)))
    for im, i, j, o in sorted(put, key=lambda q: q[2]):
        px, py = round(i * T) + 12, j * T + 21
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
        who += [(ms[k], px, py, 24, 45) for k, (px, py) in enumerate(((280, 150), (272, 212), (336, 136), (332, 178), (376, 220)))]
    for im, px, py, ox, oy in sorted(who, key=lambda q: q[2]):
        shade_oval(cv, px, py, 60 if im.width > 64 else 26, 14 if im.width > 64 else 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


SIZES = {"brokenjar": (40, 36), "ricehill": (40, 24), "measure": (28, 24), "chest": (46, 38), "lamp0": (18, 28), "lamp1": (18, 28), "lamp2": (18, 28), "books": (30, 24),
         "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 4, bg="#ffffff")
        preview(pim, out / "props.png", 6, bg=PAPER[1])
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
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
