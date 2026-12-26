"""버섯 굴(mushroom)의 타일, 소품, 전투 배경을 그린다. 청록으로 빛나는 버섯과 보랏빛 어둠의 땅속 숲.

실행: python3 tools/art/place_mushroom.py [미리보기 폴더]
- 출력: public/assets/의 tiles_mushroom·props_mushroom(png)과 bg_mushroom.png, tools/art/sheets/의 json
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pix import INK, PAL, SHEETS, Cv, atlas, preview, save
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import (BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, glow_at, ground_uv, ink, lay, lumps, mesh,
                   paste_in, rng, spots, tube)

ID = "mushroom"
PURPLE, VOID, FOXF, TEAL, WATER = PAL["purple"], PAL["void"], PAL["foxfire"], PAL["teal"], PAL["water"]
HAIR, ROCK, DIRT, STEEL, IVORY = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["steel"], PAL["ivory"]
PAPER, FOX, FIRE, BRASS, RED = PAL["paper"], PAL["fox"], PAL["fire"], PAL["brass"], PAL["red"]
LACQ, ROSE, SKIN = PAL["lacquer"], PAL["rose"], PAL["skin"]
WHITE = PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
CYAN = [WATER[0], FOXF[0], FOXF[1], FOXF[2], FOXF[3]]
TANGLE = [PURPLE[0], PURPLE[0], PURPLE[1], PURPLE[1], HAIR[2]]
BARK = [INK, PURPLE[0], HAIR[1], HAIR[2], HAIR[3], ROCK[4]]
FLESH = [HAIR[2], IVORY[0], IVORY[1], IVORY[2], IVORY[3]]
SOIL, DAMP, MOSS = PURPLE[1], STEEL[0], TEAL[0]


def over(cv: Cv, one: Cv, edge: str = INK) -> None:
    """앞에 놓이는 것. 뒤와 겹치는 자리에만 테두리를 넣는다"""
    lay(cv, np.zeros((cv.h, cv.w)), [edge], alpha(one.copy().outline()) & alpha(cv))
    cv.paste(one, 0, 0)


def ball(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: list[str], bias: float = 0.0) -> np.ndarray:
    """왼쪽 위에서 빛을 받는 둥근 덩이"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    m = np.hypot(nx, ny) < 0.999
    lay(cv, np.clip(np.floor((1.02 - np.hypot(nx + 0.36, ny + 0.42) * 0.72 + bias) * len(ramp)), 0, len(ramp) - 1), ramp, m)
    return m


def shroom(cv: Cv, cx: float, top: float, rx: float, ry: float, bot: float, stem: float, cap: list[str], gill: list[str], stalk: list[str],
           under: float = 0.4, lean: float = 0.0, dots: str | None = None, seed: int = 0, edge: str = INK, ribs: float = 2.0, glow: float = 0.0,
           rough: float = 0.0) -> None:
    """버섯 하나. 갓은 둥글고 아래로 주름이 보인다. glow는 갓 끝이 속빛으로 밝아지는 정도"""
    x, y = mesh(cv.w, cv.h)
    cy = top + ry
    one = Cv(cv.w, cv.h)
    t = np.clip((y - cy) / max(1, bot - cy), 0, 1)
    mid = cx + lean * t**1.6 + np.sin(t * 3.0) * stem * 0.28
    half = stem * (1 + 0.45 * np.clip((t - 0.72) / 0.28, 0, 1) ** 2 + 0.25 * np.clip(1 - t * 5, 0, 1))
    s = (x - mid) / half
    n = fbm(x, y, max(1.2, stem * 0.45), max(4, stem * 2.6), seed + 1, 2) - 0.5
    m = (np.abs(s) <= 1) & (y > cy) & (y <= bot)
    k = len(stalk)
    lev = k * 0.52 - s * k * 0.30 + n * rough * k + np.clip(1 - (y - cy) / (ry + 3), 0, 1) * k * (0.24 if glow else -0.2)
    lay(one, np.clip(np.floor(lev), 0, k - 1), stalk, m)
    # 주름: 대에서 가장자리로 퍼지는 결
    ex, ey = (x - cx) / (rx * 0.95), (y - cy) / max(1.0, ry * under)
    d = np.hypot(ex, ey)
    m = (d <= 1) & (y >= cy)
    fan = np.floor((x - cx) / np.maximum(0.35, 0.3 + d * 0.7) / ribs)
    g = len(gill)
    lev = np.where(fan % 2 == 0, g - 1, g - 2) - (np.abs(ex) > 0.74) * 1.0
    lay(one, np.clip(lev, 0, g - 1), gill, m)
    # 갓
    nx, ny = (x - cx) / rx, (y - cy) / ry
    wob = (fbm(x, y, rx * 0.5, ry * 0.7, seed + 2, 2) - 0.5) * rough
    d = np.hypot(nx, ny) + wob * 0.18
    # 꼭대기에 한 픽셀만 솟지 않게 끝을 조금 깎는다
    m = (d < 0.995) & (y <= cy) & (np.abs(nx) <= 1)
    k = len(cap)
    lev = k * (1.0 - np.hypot(nx * 0.95 + 0.34, (ny + 0.80) * 1.05) * 0.70) + wob * k * 0.9 + np.clip((ny + 0.34) / 0.34, 0, 1) * glow
    lay(one, np.clip(np.floor(lev), 0, k - 1), cap, m)
    lay(one, x * 0, [cap[min(k - 1, 1 + int(glow > 0) * (k - 2))]], m & (y > cy - 1))
    if dots:
        r = rng(seed, 5)
        for px, py, q in ((-0.52, 0.60, 1.0), (-0.12, 0.30, 1.2), (0.34, 0.46, 0.9), (0.68, 0.76, 0.7), (0.06, 0.74, 0.8), (-0.78, 0.86, 0.6)):
            a, b = max(1, round(rx * 0.17 * q)), max(1, round(ry * 0.17 * q))
            one.oval(round(cx + px * rx), round(top + py * ry + r.uniform(-0.4, 0.4)), a + 1, b, dots)
    over(cv, one, edge)


def shelf(cv: Cv, cx: float, y0: float, rx: float, ry: float, ramp: list[str] = CYAN, edge: str = INK) -> None:
    """나무에 붙은 선반버섯 한 장. 부채꼴 윗면에 나이테가 돌고 도톰한 끝이 빛난다. y0은 끝의 아랫단"""
    x, y = mesh(cv.w, cv.h)
    one = Cv(cv.w, cv.h)
    # 뒤쪽 가운데가 나무에 붙는다. 앞으로 둥글게 나온 접시 모양이라야 줄무늬로 뭉개지지 않는다
    back = y0 - 1 - ry
    nx, ny = (x - cx) / rx, (y - back) / ry
    top = (np.hypot(nx, np.where(ny < 0, ny * 1.5, ny)) < 0.985)
    ring = np.hypot(nx, (ny + 0.15) / 1.15)
    lay(one, np.where(nx < 0.2, 4, 3), ramp, np.roll(top, 1, 0) | np.roll(top, 2, 0))
    # 가운데가 어두우면 오목한 그릇으로 보인다. 가운데를 밝히고 어두운 나이테 한 줄만 돌린다
    zone = np.where(ring < 0.56, 2, np.where(ring < 0.82, 1, 2))
    lay(one, zone + ((nx < 0.05) & (ring < 0.40)) + ((nx < -0.2) & (ring >= 0.82)), ramp, top)
    lay(cv, x * 0, [INK], np.roll(alpha(one), 1, 0) & (y > back))
    over(cv, one, edge)


DIM = [WATER[0], WATER[0], FOXF[0], WATER[2], WATER[3]]


def grain(cv: Cv, top: float, ramp: list[str], seed: int, limit: float = 0.60) -> None:
    """굵은 대에 세로 결을 넣는다. 결이 지나는 자리만 한 단계 어둡게 한다. top은 주름이 끝나는 높이"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x + np.sin(y / 17) * 2, y, 1.6, 22, seed, 2)
    px = cv.im.load()
    step = {tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)): ramp[max(0, k - 1)] for k, c in enumerate(ramp)}
    for j, i in zip(*np.nonzero(alpha(cv) & (y > top) & (n > limit))):
        c = step.get(px[int(i), int(j)][:3])
        if c:
            cv.px(int(i), int(j), c)


def tier(cv: Cv, cx: float, y0: float, rx: float, n: int, ramp: list[str] = CYAN, step: float = 5.2, sway: float = 1.6) -> None:
    """위에서 아래로 층층이 겹친 선반버섯. 가운데 층이 가장 넓다"""
    for k in range(n):
        q = rx * (1 - abs(k - (n - 1) * 0.55) / n * 0.6)
        shelf(cv, cx + (-1) ** k * sway, y0 + k * step, q, max(2.4, q * 0.58), ramp)


# ---------------------------------------------------------------- 타일

def scatter(seed: int, n: int, gap: float) -> list[tuple[int, int]]:
    """이웃 칸까지 셈해 고르게 흩은 자리. 가로로 긴 무늬라 가로 거리를 줄여 잰다"""
    r, out = rng(seed), []
    wrap = lambda d: (d + T // 2) % T - T // 2
    for _ in range(900):
        p = (int(r.integers(0, T)), int(r.integers(0, T)))
        if all(math.hypot(wrap(p[0] - q[0]) * 0.55, wrap(p[1] - q[1])) >= gap for q in out):
            out.append(p)
        if len(out) == n:
            break
    return out


def floor(var: int, plain: bool = False) -> Cv:
    """밝기가 같은 보랏빛 흙과 청록 이끼. 큰 얼룩은 칸마다 되풀이되어 보이므로 가로로 누운 잔 결만 고르게 깐다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, SOIL)
    r = rng(5100, var)

    def run(x: int, y: int, w: int, c: str) -> None:
        for i in range(w):
            cv.px((x + i) % T, y % T, c)

    for k, (x, y) in enumerate(scatter(5110 + var, 11, 3.9)):
        w, s = int(r.integers(6, 13)), int(r.integers(-1, 2))
        run(x + 1 + s, y - 1, w - 3, DAMP)
        run(x, y, w, DAMP if k % 3 == 2 else MOSS)
        run(x + 2 - s, y + 1, w - 3, MOSS if k % 3 == 0 else DAMP)
        if k % 3 == 0:
            run(x + 1 - s, y + 2, w - 5, DAMP)
    for k, (x, y) in enumerate(scatter(5130 + var, 4, 6)):
        if cv.im.getpixel((x, y))[:3] == (24, 72, 64):
            run(x, y, 2, TEAL[1])
        else:
            run(x, y, 2 + k % 2, PURPLE[0])
    if not plain:
        # 흰 균사. 갈래가 모인 모양은 넓게 깔면 도장처럼 되풀이되어 보이므로 이끼와 같은 방향의 실오라기로만 둔다
        x, y = scatter(5150 + var, 1, 9)[0]
        for i in range(5 + var % 3):
            cv.px((x + i) % T, (y + (i + var) // 3 % 2) % T, STEEL[1])
    return cv


def extra(var: int) -> Cv:
    cv = floor(var * 3, plain=True)
    if var == 0:
        for x, y, h in ((5, 9, 4), (10, 6, 6), (15, 11, 5), (9, 14, 4), (18, 7, 3)):
            cv.rect(x - 1, y + h, 5, 1, PURPLE[0]).rect(x + 1, y + 1, 1, h - 1, IVORY[2])
            if h > 3:
                cv.rect(x, y - 1, 3, 1, FOXF[2]).rect(x - 1, y, 5, 1, FOXF[1]).px(x, y - 1, FOXF[3]).px(x - 1, y, FOXF[2]).rect(x, y + 1, 3, 1, FOXF[0]).px(x + 1, y + 1, IVORY[3])
            else:
                cv.rect(x, y, 3, 1, FOXF[2]).px(x, y, FOXF[3])
        return cv
    # 포자가 앉은 자리: 동그랗게 번진 흰 가루
    x, y = mesh(T, T)
    r = rng(5160)
    d = np.hypot((x - 11.5) / 8.5, (y - 11.5) / 6)
    grain = r.random((T, T))
    lay(cv, x * 0, [STEEL[1]], (d < 1) & (d > 0.45) & (grain > 0.66))
    lay(cv, x * 0, [TEAL[1]], (d <= 0.45) & (grain > 0.4))
    cv.dots([(11, 11), (14, 12), (8, 12), (12, 9), (5, 9), (17, 14)], FOXF[2]).dots([(10, 13), (16, 8)], FOXF[3])
    return cv


def wall_top(var: int) -> Cv:
    """위에서 내려다본 버섯 갓의 숲. 넓게 덮이므로 거의 어둠에 묻는다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, INK)
    x, y = mesh(T, T)
    # 칸의 끝에 걸치는 갓은 두 칸이 같다
    caps = [(0, 3, 5.2), (12, 0, 4.6), (23, 13, 4.8), (5, 22, 4.4), (17, 21, 4.0)]
    caps += [[(11, 9, 4.6), (6, 13, 3.0), (15, 15, 3.6)], [(8, 11, 4.2), (15, 8, 3.2), (13, 15, 3.4)]][var]
    for a, b, q in sorted(caps, key=lambda c: c[1]):
        for oy in (-T, 0, T):
            for ox in (-T, 0, T):
                nx, ny = (x - a - ox) / q, (y - b - oy) / (q * 0.74)
                d = np.hypot(nx, ny)
                lay(cv, x * 0, [INK], d < 1.16)
                lay(cv, (nx * 0.7 + ny < -0.42).astype(float), [VOID[1], PURPLE[0]], d < 0.94)
    return cv


# 옆 칸, 위아래 칸과 이어지는 뿌리의 자리: (자리, 굵기, 기울기)
SIDE = [(9.0, 2.6, 0.6), (18.5, 2.0, -0.7), (29.0, 2.7, 0.5), (38.0, 2.2, -0.5)]
DOWN = [(6.0, 3.3, 0.25), (17.0, 2.7, -0.3)]


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸(24x48). 뒤엉킨 뿌리에 선반버섯이 층층이 붙었다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    lay(cv, clean((fbm(x, y, 3, 8, 5200 + var, 1) > 0.62) & (x > 2) & (x < T - 3)).astype(float), [INK, PURPLE[0]])

    def root(pts: list[tuple[float, float, float]], ramp: list[str], seed: int) -> None:
        one = Cv(T, h)
        tube(one, smooth(pts, 5), ramp, seed, 0.5)
        over(cv, one)

    r = rng(5210, var)
    # 가로로 얽힌 뿌리. 끝의 자리와 기울기를 고정하고 가운데에서만 갈래가 바뀐다
    order = [(0, 1, 2, 3), (1, 0, 3, 2), (0, 2, 1, 3)][var]
    for i, j in enumerate(order):
        (a, ra, sa), (b, rb, sb) = SIDE[i], SIDE[j]
        pts = [(q, a + sa * q, ra) for q in (-6, -3, 0, 3, 6)] + [(12, (a + b) / 2 + r.uniform(-2, 2), (ra + rb) / 2 + 0.3)] + [(T + q, b + sb * q, rb) for q in (-6, -3, 0, 3, 6)]
        root(pts, TANGLE, 5220 + var * 5 + i)
    # 세로로 내려오는 굵은 뿌리
    for i, (a, q, s) in enumerate(DOWN):
        up, dn = a + r.uniform(-2, 2), a + (r.uniform(-3, 0) if i == 0 else r.uniform(0, 3))
        pts = [(up, -3, q + 0.8), (up, 5, q + 0.4), (a - s * 8, 16, q), (a - s * 3, 21, q), (a, T, q), (a + s * 3, 27, q), (a + s * 8, 32, q), (dn, 40, q + 0.8), (dn + s * 6, 50, q + 2.2)]
        root(pts, BARK, 5240 + var * 5 + i)
    # 선반버섯. 빛나는 무리는 하나만 두고 나머지는 어둡게 물러난다
    # face와 base는 아무 번호나 이어 붙으므로 가운데(24줄)를 넘지 않는다
    for a, b, rx, n, lit in [[(14.4, 14, 7.0, 2, 1), (7.6, 34, 4.8, 2, 0)],
                             [(8, 13, 5.0, 2, 0), (15, 33, 5.6, 2, 0)],
                             [(7.4, 13, 4.8, 2, 0), (14.4, 33, 7.0, 2, 1)]][var]:
        tier(cv, a, b, rx, n, CYAN if lit else DIM)
    # 윗입술: 늘어진 이끼. 양 끝 높이를 고정한다
    lip = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), [3] + [int(v) for v in r.integers(2, 6, 5)] + [3])).astype(int)
    for i in range(T):
        t = int(lip[i]) + (i * 5 + var) % 3 % 2
        cv.rect(i, 0, 1, t, TEAL[0]).px(i, 0, TEAL[1]).px(i, t - 1, TEAL[1] if i % 3 else TEAL[2]).px(i, t, INK).px(i, t + 1, INK)
    # 발치: 이끼와 작은 버섯
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), [45] + [int(v) for v in r.integers(43, 47, 5)] + [45])).astype(int)
    for i in range(T):
        cv.px(i, int(bot[i]) - 1, INK)
        for j in range(int(bot[i]), h):
            cv.px(i, j, PURPLE[0] if j < h - 1 else MOSS)
        if (i * 7 + var) % 5 < 2:
            cv.px(i, int(bot[i]), TEAL[0])
    for a, q in ([(4, 5), (7, 3)], [(18, 5), (21, 3)], [(11, 4), (20, 3)])[var]:
        cv.rect(a, 47 - q, 1, q, IVORY[2]).rect(a - 1, 46 - q, 3, 1, FOXF[2]).px(a, 45 - q, FOXF[3]).px(a + 1, 46 - q, FOXF[1])
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"{ID}_top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{ID}_face{i}"], out[f"{ID}_base{i}"] = wall_column(i)
    return out | {f"{ID}_floor{i}": floor(i) for i in range(6)} | {f"{ID}_extra{i}": extra(i) for i in range(2)}


# ---------------------------------------------------------------- 소품

# 세 장의 밝기: 갓, 주름, 대
GLOWS = [
    ([WATER[0], FOXF[0], WATER[2], FOXF[1], WATER[3]], [FOXF[1], WATER[3], FOXF[2]], [HAIR[2], IVORY[0], IVORY[1], WATER[3]]),
    ([FOXF[0], WATER[2], FOXF[1], WATER[3], FOXF[2]], [FOXF[1], FOXF[2], FOXF[3]], [IVORY[0], IVORY[1], IVORY[2], WATER[4]]),
    ([FOXF[0], FOXF[1], WATER[3], FOXF[2], FOXF[3]], [FOXF[2], FOXF[3], WHITE], [IVORY[0], IVORY[1], WATER[4], FOXF[3]]),
]


def mossy(cv: Cv, cx: float, cy: float, rx: float, ry: float, seed: int) -> None:
    """소품이 돋아난 이끼 방석"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 2.4, 2, seed, 2) - 0.5
    one = Cv(cv.w, cv.h)
    m = (np.hypot((x - cx) / rx, (y - cy) / ry) + n * 0.25 < 1) & (y < cv.h - 1)
    lay(one, clean(np.clip(np.floor(1.9 - (x - cx) / rx * 0.7 - (y - cy) / ry * 1.1 + n * 1.6), 0, 3)), [WATER[0], TEAL[0], TEAL[1], TEAL[2]], m)
    over(cv, one)


def glow(k: int) -> Cv:
    cv = Cv(24, 40)
    cap, gill, stalk = GLOWS[k]
    shroom(cv, 18.5, 21, 3.6, 4.6, 36, 0.9, cap, gill, stalk, seed=5301, glow=1.4, ribs=1.3)
    shroom(cv, 10.5, 1.4, 8.6, 11.6, 36, 2.0, cap, gill, stalk, under=0.34, lean=0.6, dots=(WATER[3], FOXF[3], WHITE)[k], seed=5302, glow=1.6)
    shroom(cv, 4.2, 25, 2.9, 3.4, 36, 0.8, cap, gill, stalk, seed=5303, glow=1.4, ribs=1.3)
    mossy(cv, 11.5, 37, 9.8, 3.4, 5304)
    return ink(cv)


def cap() -> Cv:
    """갓이 평상만 한 버섯. 누가 찻상을 차려 두었다"""
    cv = Cv(48, 40)
    x, y = mesh(48, 40)
    # 대
    one = Cv(48, 40)
    s = (x - 23.5) / (7.0 + np.clip((y - 31) / 6, 0, 1) ** 2 * 3)
    n = fbm(x, y, 1.6, 9, 5311, 2) - 0.5
    lay(one, np.clip(np.floor(2.9 - s * 1.5 + n * 1.8 - (y < 26) * 1.3), 0, 4), FLESH, (np.abs(s) <= 1) & (y > 16) & (y < 38))
    # 치마처럼 드리운 턱받이
    lay(one, np.clip(np.floor(3.6 - (x - 23.5) / 9 * 1.4 - (x % 3 == 0) * 1.0), 0, 4), FLESH, (np.abs(x - 23.5) <= 9 - np.abs(y - 28) * 0.2) & (y >= 26) & (y <= 29 + (x % 4 < 2)))
    over(cv, one)
    # 넓적한 갓: 윗면은 평평하게 보이고 도톰한 테가 돈다
    one = Cv(48, 40)
    lay(one, np.where(np.floor((x - 23.5) / (0.4 + np.hypot((x - 23.5) / 21, (y - 18) / 7) * 0.6) / 2) % 2 == 0, 1, 0), [PURPLE[1], IVORY[1]], (np.hypot((x - 23.5) / 20, (y - 18) / 7.2) <= 1) & (y > 17))
    wob = fbm(x, y, 6, 5, 5312, 2) - 0.5
    body = np.hypot((x - 23.5) / 22, (y - 14) / 8.6) <= 1
    skirt = (np.hypot((x - 23.5) / 22, (y - 17.4) / 6.2) <= 1) & (y > 14)
    lay(one, np.clip(np.floor(1.7 - (x - 23.5) / 22 * 1.2), 0, 2), [PURPLE[1], PURPLE[2], PURPLE[3]], body | skirt)
    top = np.hypot((x - 23.5) / 20.6, (y - 12.4) / 7.4) <= 1
    lay(one, clean(np.clip(np.floor(2.4 - (x - 23.5) / 22 * 0.9 - (y - 12) / 8 * 0.9 + wob * 1.6), 1, 4)), [PURPLE[1], PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]], top)
    for a, b, w, q in ((6, 13, 4, 2), (11, 8, 5, 2), (33, 8, 4, 2), (37, 13, 4, 2), (9, 17, 3, 1), (31, 18, 5, 2), (18, 19, 4, 1)):
        one.oval(a, b, w, q + 1, IVORY[2]).rect(a + 1, b, w - 2, 1, IVORY[3])
    over(cv, one)
    # 방석과 찻잔
    one = Cv(48, 40)
    one.oval(14, 9, 13, 6, RED[1]).oval(14, 8, 13, 5, RED[2]).rect(17, 8, 6, 1, RED[3]).rect(19, 10, 3, 1, BRASS[3])
    over(cv, one)
    one = Cv(48, 40)
    one.rect(29, 7, 6, 4, TEAL[2]).rect(29, 7, 2, 3, TEAL[3]).rect(29, 7, 6, 1, IVORY[3]).rect(30, 11, 4, 1, TEAL[1]).rect(30, 8, 4, 1, PAPER[2])
    over(cv, one)
    # 대 밑의 어린 버섯과 이끼
    shroom(cv, 9.5, 27, 4.6, 4.2, 37, 1.1, *GLOWS[1], seed=5313, glow=1.4, ribs=1.4)
    shroom(cv, 37, 29.5, 3.6, 3.4, 37, 0.9, *GLOWS[1], seed=5314, glow=1.4, ribs=1.4)
    for a, w in ((23.5, 13), (9.5, 5), (37, 5)):
        mossy(cv, a, 38, w, 2.8, 5315 + int(a))
    return ink(cv)


def cluster() -> Cv:
    """꿀빛 버섯이 옹기종기"""
    cv = Cv(36, 28)
    honey = [FOX[0], FOX[1], FOX[2], FOX[3], PAPER[3]]
    stalk = [PAPER[0], PAPER[2], PAPER[3], IVORY[3]]
    gill = [FOX[0], PAPER[0], PAPER[2]]
    for k, (cx, top, rx, ry, bot, st, ln) in enumerate(((13, 3, 6.4, 6, 24, 1.4, 2), (24.5, 5.5, 5.8, 5.2, 24, 1.3, -2), (6.5, 11, 5, 4.6, 25, 1.2, 3), (30, 13.5, 4.4, 4, 25, 1.1, -3), (18.5, 11, 5.8, 5.2, 25, 1.4, 0), (12, 17, 3.6, 3.2, 25, 1.0, 1), (25, 17.5, 3.6, 3.2, 25, 1.0, 0))):
        shroom(cv, cx, top, rx, ry, bot, st, honey, gill, stalk, under=0.3, lean=ln, dots=IVORY[3] if rx > 4.5 else None, seed=5320 + k, ribs=1.4)
    mossy(cv, 17.5, 26, 14.5, 3.2, 5330)
    return ink(cv)


def bracket() -> Cv:
    """그루터기에 붙은 선반버섯"""
    cv = Cv(36, 36)
    x, y = mesh(36, 36)
    bark = [HAIR[0], HAIR[1], HAIR[2], HAIR[3], ROCK[4]]
    for k, pts in enumerate(([(8, 26, 3), (4.6, 31, 2.4), (2.6, 33.4, 1.4)], [(27, 26, 3), (31, 31, 2.4), (33, 33.4, 1.4)], [(20, 28, 3.4), (22, 33, 2.4)])):
        one = Cv(36, 36)
        tube(one, pts, bark, 5341 + k, 0.8)
        over(cv, one)
    one = Cv(36, 36)
    s = (x - 17.5) / (11.4 + np.clip((y - 24) / 10, 0, 1) ** 2 * 3.4 - np.clip((y - 8) / 20, 0, 1) * 0.8)
    rib = fbm(np.arcsin(np.clip(s, -1, 1)) * 9 + 30, y, 1.7, 16, 5345, 2) - 0.5
    crown = 6.5 + (fbm(x, y * 0, 2.3, 9, 5346, 1) - 0.5) * 6
    lay(one, clean(np.clip(np.floor(2.5 - s * 1.5 + rib * 3.6), 0, 4)), bark, (np.abs(s) <= 1) & (y >= crown) & (y < 34))
    over(cv, one)
    # 잘린 면과 나이테
    face = Cv(36, 36)
    d = np.hypot((x - 17.5) / 10.6, (y - 8.6) / 4.4)
    lay(face, np.where(d > 0.86, 1, np.where((d * 5.4 + 0.3) % 2 < 0.8, 2, 3)) - (x > 23), [DIRT[1], DIRT[2], PAPER[0], PAPER[1]], d <= 1)
    over(cv, face)
    for a, b, rx, ry in ((25, 19, 6.4, 4), (9.5, 23, 7.6, 4.6), (24, 27.5, 9, 5.4)):
        shelf(cv, a, b, rx, ry)
    shroom(cv, 13.5, 1.6, 3.4, 3.0, 9, 0.9, *GLOWS[1], seed=5348, glow=1.4, ribs=1.3)
    mossy(cv, 6, 33.4, 4.5, 2, 5349)
    mossy(cv, 27, 33.4, 5.5, 2, 5350)
    return ink(cv)


def medicine() -> Cv:
    """약탕관을 올린 화로. 한지 뚜껑을 덮고 부채질하던 참이다"""
    cv = Cv(28, 32)
    x, y = mesh(28, 32)
    clayc = [LACQ[0], LACQ[1], SKIN[0], SKIN[1], SKIN[2]]
    # 화로
    one = Cv(28, 32)
    s = (x - 13) / (9.6 - np.clip(y - 22, 0, 9) * 0.34)
    lay(one, np.clip(np.floor(2.4 - s * 1.7), 0, 4), [STEEL[0], STEEL[0], STEEL[1], STEEL[2], STEEL[3]], (np.abs(s) <= 1) & (y >= 18) & (y <= 28))
    one.rect(3, 18, 21, 2, STEEL[2]).rect(4, 18, 9, 1, STEEL[3]).rect(4, 20, 19, 1, STEEL[0])
    one.oval(8, 21, 11, 7, INK).oval(9, 22, 9, 5, FIRE[1]).rect(10, 23, 7, 3, FIRE[2]).rect(11, 24, 4, 2, FIRE[3]).rect(12, 25, 2, 1, FIRE[4])
    for a in (6, 18):
        one.rect(a, 28, 3, 3, STEEL[1]).rect(a, 28, 1, 3, STEEL[2])
    over(cv, one)
    # 손잡이가 옆으로 난 약탕관
    one = Cv(28, 32)
    one.poly([(18, 11), (25, 6), (26, 9), (20, 15)], clayc[2]).line([(19, 11), (25, 6)], clayc[4]).line([(20, 15), (26, 9)], clayc[1])
    over(cv, one)
    one = Cv(28, 32)
    m = (np.hypot((x - 12.5) / 9.2, (y - 12.6) / 7.4) < 1) & (y < 19)
    lay(one, np.clip(np.floor(2.9 - (x - 12.5) / 9.2 * 1.7 - (y - 12.6) / 7.4 * 0.9), 0, 4), clayc, m)
    lay(one, (x > 13).astype(float), [clayc[3], clayc[1]], m & (y == 13))
    over(cv, one)
    # 한지 뚜껑과 끈
    one = Cv(28, 32)
    one.poly([(6, 9), (7, 4), (12, 2), (18, 4), (19, 9), (16, 8), (12, 9), (9, 8)], PAPER[3]).line([(14, 3), (18, 5), (19, 9)], PAPER[1], 1).rect(8, 4, 5, 2, IVORY[3])
    one.rect(7, 7, 12, 1, RED[2]).dots([(16, 8), (17, 9)], RED[1])
    over(cv, one)
    return ink(cv)


def spore(k: int) -> Cv:
    """건드리면 포자를 뿜는 주머니버섯. 얼굴이 없고 여럿이 붙어 있어 몹과 헷갈리지 않는다"""
    cv = Cv(28, 28)
    x, y = mesh(28, 28)
    skin = [PURPLE[1], ROSE[0], ROSE[1], ROSE[2], PAPER[3]]
    big = (14, 17.8, 7.2, 7.0, 4) if k == 0 else (14, 19.4, 8.2, 5.4, 3)
    # 어린 것을 앞에 세운다. 뒤에 두면 큰 것의 팔처럼 보인다
    for cx, cy, rx, ry, neck in (big, (6, 21.8, 4.0, 3.8, 2), (22.4, 22.4, 3.4, 3.2, 2)):
        one = Cv(28, 28)
        tp = cy - ry - neck + 1.4
        # 서양배처럼 목이 솟은 주머니
        half = np.where(y >= cy, rx * np.sqrt(np.clip(1 - ((y - cy) / ry) ** 2, 0, 1)), rx * (0.24 + 0.76 * np.sqrt(np.clip(1 - ((y - cy) / (ry + neck)) ** 2, 0, 1)) ** 2.4))
        s = (x - cx) / np.maximum(half, 0.5)
        m = (np.abs(s) <= 1) & (y >= tp) & (y <= cy + ry)
        lay(one, np.clip(np.floor(4.9 - np.hypot(s + 0.42, (y - cy + ry * 0.25) / (ry + neck) * 1.1) * 2.9), 0, 4), skin, m)
        for a, b in ((-0.5, 0.35), (0.05, 0.05), (0.42, 0.35), (-0.1, 0.62), (0.3, -0.35)):
            one.px(round(cx + a * rx), round(cy + b * ry), ROSE[0]).px(round(cx + a * rx) - 1, round(cy + b * ry), ROSE[2])
        w = 2 if rx > 6 else 1
        t = math.ceil(tp)
        one.rect(round(cx) - w, t, w * 2 + 1, 1, INK).px(round(cx) - w - 1, t, PAPER[3]).px(round(cx) + w + 1, t, ROSE[1])
        over(cv, one)
    mossy(cv, 13.5, 26, 11.6, 2.6, 5360)
    ink(cv)
    # 포자는 외곽선 없이 떠 있다
    if k:
        cv.grid(6, 1, ["....c...c....", "..c..www..c..", ".c.wwwwww.c.c", "...wwcwwww...", "c.wwwwwwcw.c.", "...wcwwww....", ".c..wwww..c..", ".....ww......", ".....ww......", "......w......"], {"w": FOXF[3], "c": FOXF[2]})
    else:
        cv.dots([(12, 5), (16, 3), (15, 7)], FOXF[2]).px(13, 7, FOXF[3])
    return cv


# 왕의 몸이 너비 96, 키 101이라 양옆과 위로 비어져 나오는 크기로 잡는다
SEAT = (132, 116)
# 자줏빛 영지. 왕이 붉으므로 자리는 자줏빛으로 갈라 놓는다
JADE = [PURPLE[0], PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]]


def reishi(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: list[str] = JADE, seed: int = 0, thick: int = 3, rimc: tuple[str, str, str] = (FOX[2], FOX[3], PAPER[3])) -> None:
    """옻칠한 듯 윤이 나는 영지 한 장. 물결치는 가장자리, 둥근 나이테, 도톰한 테"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    ang = np.arctan2(ny, nx)
    wave = 1 + 0.045 * np.sin(ang * 7 + seed) + 0.03 * np.sin(ang * 4 + seed * 2)
    d = np.hypot(nx, ny) / wave
    m = d <= 1
    one = Cv(cv.w, cv.h)
    low = np.zeros_like(m)
    for k in range(1, thick + 1):
        low |= np.roll(m, k, 0)
    lay(one, np.where(nx < -0.3, 2, np.where(nx < 0.45, 1, 0)), [HAIR[2], PAPER[0], PAPER[2]], low)
    # 붙은 자리(뒤쪽 가운데)에서 번지는 나이테
    ring = np.hypot(nx, (ny + 0.55) / 1.45)
    k = len(ramp)
    lev = 2.3 - nx * 1.1 - ny * 0.5 + np.sin(ring * 15) * 0.75
    lay(one, clean(np.clip(np.floor(lev), 0, k - 2)), ramp, m)
    # 윤기
    lay(one, x * 0, [ramp[-1]], m & (np.abs(ring - 0.52) < 0.055) & (nx < 0.05) & (nx > -0.62))
    lay(one, np.where(nx < -0.25, 2, np.where(nx < 0.5, 1, 0)), list(rimc), m & (d > 1 - 1.9 / ry * 0.8) & (ny > -0.35))
    over(cv, one)


def seat() -> Cv:
    """신선의 자리. 자줏빛 영지가 구름처럼 층층이 솟고 맨 아래 한 장이 앉을 자리가 된다"""
    w, h = SEAT
    cv = Cv(w, h)
    # 뒤를 받치는 고목. 가지마다 영지가 앉는다
    bark = [PURPLE[0], HAIR[1], HAIR[2], HAIR[3], ROCK[4]]
    for k, pts in enumerate(([(66, 108, 24), (64, 78, 15), (68, 44, 10), (66, 14, 6)], [(60, 62, 7), (42, 50, 5), (26, 38, 3)], [(72, 62, 7), (90, 50, 5), (106, 38, 3)],
                             [(56, 88, 7), (36, 76, 5), (18, 64, 3)], [(76, 88, 7), (96, 76, 5), (114, 64, 3)])):
        one = Cv(w, h)
        tube(one, smooth(pts, 5), bark, 5400 + k, 0.8)
        over(cv, one)
    for k, (cx, cy, rx, ry, thick) in enumerate(((66, 13, 30, 10.5, 4), (27, 31, 22, 9, 4), (105, 31, 22, 9, 4), (66, 38, 25, 9, 4), (17, 57, 15, 7.4, 3), (115, 57, 15, 7.4, 3), (44, 60, 16, 7, 3), (88, 60, 16, 7, 3))):
        reishi(cv, cx, cy, rx, ry, seed=k + 1, thick=thick)
    # 가지에 걸어 둔 호리병과 약초 묶음
    one = Cv(w, h)
    one.rect(9, 66, 1, 5, BRASS[2])
    ball(one, 9, 74, 3.2, 3.2, [FOX[0], FOX[1], FOX[2], FOX[3]])
    ball(one, 9, 81, 5.2, 5, [FOX[0], FOX[1], FOX[2], FOX[3], PAPER[3]])
    one.rect(7, 76, 5, 1, RED[2]).rect(12, 77, 1, 5, RED[2]).rect(8, 70, 3, 1, RED[1])
    over(cv, one)
    one = Cv(w, h)
    one.rect(122, 66, 1, 5, BRASS[2])
    for i in range(-4, 5):
        ln = 13 - abs(i) // 2 - (i % 3 == 0) * 2
        for j in range(ln):
            one.px(122 + round(i * (0.35 + abs(j - 4) / 9 * 0.8)), 70 + j, (TEAL[0], TEAL[1], TEAL[2])[(i + j // 4) % 3 if j < 10 else 2])
    one.rect(120, 74, 5, 2, RED[2]).px(120, 74, RED[3]).dots([(119, 82), (125, 82), (122, 83)], ROSE[2])
    over(cv, one)
    # 앉는 자리
    reishi(cv, 66, 91, 57, 15, seed=9, thick=7)
    one = Cv(w, h)
    one.oval(32, 80, 68, 17, TEAL[0]).oval(32, 77, 68, 17, TEAL[1]).oval(35, 78, 60, 13, TEAL[2]).oval(41, 79, 34, 6, TEAL[3])
    for a, b in ((44, 86), (55, 88), (66, 89), (77, 88), (88, 86), (55, 82), (77, 82)):
        one.dots([(a, b - 1), (a - 1, b), (a + 1, b), (a, b + 1)], BRASS[3])
    over(cv, one)
    # 발치의 빛나는 버섯
    for k, (cx, top, rx, ry) in enumerate(((10, 87, 6.4, 7.4), (21, 99, 4, 4.2), (4.6, 102, 2.6, 2.8), (121, 86, 6.6, 7.8), (110, 99, 4, 4.2), (127, 102, 2.6, 2.8))):
        shroom(cv, cx, top, rx, ry, 112, 1.5 if rx > 5 else 0.9, *GLOWS[1], seed=5410 + k, glow=1.4, ribs=1.4, dots=FOXF[3] if rx > 5 else None)
    for k, (a, q) in enumerate(((14, 13), (118, 12.6), (66, 34), (40, 14), (92, 14))):
        mossy(cv, a, 113, q, 3.2, 5420 + k)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {f"glow{k}": glow(k) for k in range(3)} | {"cap": cap(), "cluster": cluster(), "bracket": bracket(), "medicine": medicine()}
    out |= {f"spore{k}": spore(k) for k in range(2)} | {"seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

SEAM = 104
HERO = (204, 38, 86, 24)
HAZE = [VOID[1], PURPLE[0], VOID[2], PURPLE[1], PURPLE[2]]
# 멀수록 안개 빛에 가깝고 가까울수록 어둡고 또렷하다: 갓, 주름, 대
FAR = ([VOID[2], PURPLE[1], PURPLE[1], PURPLE[2]], [PURPLE[2], WATER[2], WATER[3]], [VOID[2], PURPLE[1], PURPLE[2]])
MID = ([PURPLE[0], VOID[2], PURPLE[1], PURPLE[2], PURPLE[3]], [FOXF[0], FOXF[1], FOXF[2]], [PURPLE[0], VOID[2], STEEL[1], WATER[3]])
NEAR = ([VOID[1], VOID[1], PURPLE[0], PURPLE[1], PURPLE[2]], [WATER[0], FOXF[0], FOXF[1]], [INK, PURPLE[0], HAIR[1], HAIR[2], HAIR[3]])


def plant(cv: Cv, cx: float, top: float, rx: float, ry: float, bot: float, stem: float, kind: tuple[list[str], ...], edge: str, seed: int, **kw) -> None:
    """배경의 버섯. 제 크기만 한 칸에 그려 얹는다"""
    w, h = int(rx * 2 + 10), int(bot - top + 8)
    x0, y0 = int(cx - rx - 5), int(top - 3)
    one = Cv(w, h)
    shroom(one, cx - x0, top - y0, rx, ry, bot - y0, stem, *kind, seed=seed, **kw)
    if stem > 8:
        grain(one, top - y0 + ry * (1 + kw["under"]), kind[2], seed + 1)
    line = alpha(one.copy().outline()) & ~alpha(one)
    lay(one, np.zeros((h, w)), [edge], line)
    paste_in(cv, one, x0, y0)


def haze(cv: Cv) -> None:
    """큰 버섯의 빛이 번진 보랏빛 안개"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 46, 7, 5501, 3) - 0.5
    d = np.hypot((x - HERO[0]) / 1.7, (y - 74) * 1.15)
    lay(cv, clean(np.clip(np.floor(4.7 - d / 34 + n * 2.6), 0, 4), 2), HAZE)
    d = np.hypot((x - HERO[0]) / 1.55, (y - 92) * 1.3)
    lev = np.floor(2.6 - d / 24 + n * 2.4)
    lay(cv, clean(np.clip(lev, 0, 2), 2), [WATER[2], WATER[2], WATER[3]], clean((lev >= 1).astype(float), 2) > 0)


def clinic(cv: Cv, x0: int, y0: int) -> None:
    """갓 위의 약방. x0, y0은 집 바닥의 왼쪽 끝"""
    one = Cv(BW, BH)
    wood = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
    # 마루와 방 안의 불빛
    one.rect(x0 - 3, y0 - 2, 56, 3, wood[2]).rect(x0 - 3, y0 - 2, 56, 1, wood[3]).rect(x0 - 3, y0, 56, 1, wood[0])
    one.rect(x0, y0 - 17, 50, 15, FIRE[1]).rect(x0 + 3, y0 - 15, 44, 13, FOX[2]).rect(x0 + 9, y0 - 14, 26, 12, FIRE[3])
    # 약장: 서랍이 빼곡하다
    one.rect(x0 + 26, y0 - 14, 18, 12, wood[0]).rect(x0 + 27, y0 - 13, 16, 10, wood[2])
    for j in range(3):
        for i in range(4):
            one.rect(x0 + 27 + i * 4, y0 - 13 + j * 4 - (j > 1), 3, 2, wood[3]).px(x0 + 28 + i * 4, y0 - 12 + j * 4 - (j > 1), BRASS[3])
    # 상 위의 약탕관과 김
    one.rect(x0 + 8, y0 - 5, 12, 1, wood[1]).rect(x0 + 9, y0 - 4, 1, 2, wood[1]).rect(x0 + 18, y0 - 4, 1, 2, wood[1])
    one.oval(x0 + 11, y0 - 9, 6, 5, LACQ[1]).rect(x0 + 12, y0 - 10, 4, 1, PAPER[3]).px(x0 + 17, y0 - 9, LACQ[1])
    # 기둥
    for a in (0, 23, 48):
        one.rect(x0 + a, y0 - 17, 2, 15, wood[1]).rect(x0 + a, y0 - 17, 1, 15, wood[2])
    # 처마에 매단 약봉지
    for k, a in enumerate((4, 9, 14, 19, 31, 36, 41, 45)):
        ln = 1 + k * 3 % 3
        one.rect(x0 + a, y0 - 17, 1, ln, wood[0]).rect(x0 + a - 1, y0 - 17 + ln, 3, 3, PAPER[3]).rect(x0 + a - 1, y0 - 16 + ln, 3, 1, RED[2])
    # 짚을 얹은 둥근 지붕
    x, y = mesh(BW, BH)
    u = (x - x0 - 24.5) / 32
    top = y0 - 31 + 13.5 * np.abs(u) ** 2.2
    low = y0 - 17 + 2.5 * np.abs(u) ** 3 + (x % 3 == 0)
    n = fbm(x + np.sign(u) * y * 0.8, y, 1.7, 9, 5511, 2) - 0.5
    lev = 2.9 - u * 1.3 - (y - top) / 14 * 1.7 + n * 2.2
    m = (np.abs(u) <= 1) & (y >= top) & (y <= low)
    lay(one, clean(np.clip(np.floor(lev), 0, 4)), [DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2]], m)
    lay(one, x * 0, [DIRT[0]], m & (y > low - 1))
    one.rect(x0 + 15, y0 - 32, 20, 2, PAPER[1]).rect(x0 + 15, y0 - 32, 14, 1, PAPER[3]).rect(x0 + 15, y0 - 30, 20, 1, DIRT[1])
    lay(cv, x * 0, [VOID[1]], alpha(one.copy().outline()))
    cv.paste(one, 0, 0)


def lantern(cv: Cv, x: int, y: int, ln: int) -> None:
    """줄에 매단 종이 등"""
    cv.rect(x + 1, y - ln, 1, ln, PURPLE[0]).rect(x - 1, y - 1, 5, 7, VOID[1]).rect(x, y, 3, 5, FIRE[3]).rect(x, y + 1, 2, 2, FIRE[4]).rect(x, y, 3, 1, RED[1]).rect(x, y + 4, 3, 1, RED[1])


def banner(cv: Cv, x: int, y: int) -> None:
    """약방임을 알리는 깃발. x, y는 장대의 발치"""
    one = Cv(BW, BH)
    one.rect(x, y - 26, 1, 27, DIRT[3]).rect(x - 1, y - 27, 3, 1, BRASS[3]).rect(x + 1, y - 25, 14, 1, DIRT[2])
    one.rect(x + 2, y - 24, 13, 15, PAPER[3]).rect(x + 2, y - 24, 13, 1, RED[2]).rect(x + 2, y - 10, 13, 1, RED[2]).rect(x + 14, y - 23, 1, 13, PAPER[1])
    one.dots([(x + 3, y - 9), (x + 6, y - 9), (x + 10, y - 9), (x + 13, y - 9)], RED[1])
    one.grid(x + 4, y - 21, [".www...w.", "w...w..w.", "w...w..ww", "w...w..w.", ".www...ww", ".......w.", ".wwwwwww.", ".......w.", ".......w."], {"w": RED[0]})
    lay(cv, np.zeros((BH, BW)), [VOID[1]], alpha(one.copy().outline()))
    cv.paste(one, 0, 0)


def hero(cv: Cv) -> None:
    """집채만 한 버섯. 대를 감아 오르는 선반버섯 층계 끝에 약방이 있다"""
    cx, top, rx, ry = HERO
    x, y = mesh(BW, BH)
    kind = ([WATER[1], FOXF[0], WATER[2], FOXF[1], WATER[3], FOXF[2], WATER[4]], [FOXF[1], WATER[3], FOXF[2], FOXF[3]], [STEEL[1], IVORY[0], IVORY[1], IVORY[2], FOXF[3]])
    plant(cv, cx, top, rx, ry, SEAM + 3, 14, kind, VOID[1], 5520, under=0.52, dots=FOXF[3], glow=1.8, ribs=3.4, rough=0.7)
    # 대의 세로 결과 문
    door = (np.abs(x - cx - 1) <= 5) & (y <= SEAM + 1) & ((y >= 93) | (np.hypot(x - cx - 1, y - 93) <= 5.2))
    lay(cv, x * 0, [DIRT[0]], (np.abs(x - cx - 1) <= 6.4) & (y <= SEAM + 1) & ((y >= 93) | (np.hypot(x - cx - 1, y - 93) <= 6.6)))
    lay(cv, np.clip(np.floor((y - 88) / 5), 0, 3), [FOX[1], FOX[2], FIRE[3], FIRE[4]], door)
    cv.rect(cx + 1, 89, 1, SEAM - 88, DIRT[1])
    # 층계
    for k, (sx, sy, w) in enumerate(((22, 99, 7), (18, 92, 6.5), (-15, 88, 6.5), (16, 84, 6), (-14, 80, 6), (14, 77, 5.4))):
        one = Cv(BW, BH)
        shelf(one, cx + sx, sy, w, 3, [FOXF[0], FOXF[1], WATER[3], FOXF[2], FOXF[3]], VOID[1])
        lay(cv, x * 0, [VOID[1]], alpha(one.copy().outline()))
        cv.paste(one, 0, 0)
    clinic(cv, cx - 25, top + 3)
    banner(cv, cx + 50, top + 9)
    # 갓 끝에 매단 등
    for a, b in ((-66, 10), (-46, 7), (47, 7), (67, 10)):
        lantern(cv, cx + a, 67 + b, b)


def veil(cv: Cv, cx: int, top: int, bot: int, rx: int) -> None:
    """그물 치마를 두른 망태버섯"""
    one = Cv(BW, BH)
    x, y = mesh(BW, BH)
    lay(one, np.clip(np.floor(2.2 - (x - cx) / 3 * 1.4), 0, 3), [IVORY[0], IVORY[1], IVORY[2], IVORY[3]], (np.abs(x - cx) <= 3) & (y > top + 6) & (y <= bot))
    t = np.clip((y - top - 9) / (bot - top - 16), 0, 1)
    half = 5 + (rx - 5) * np.sqrt(t)
    net = (np.abs(x - cx) <= half) & (y >= top + 9) & (y <= bot - 7 + ((x + 1) % 4 < 2))
    mesh_ = ((x + y).astype(int) % 5 == 0) | ((x - y).astype(int) % 5 == 0) | (np.abs(np.abs(x - cx) - half) < 1.1) | (y >= bot - 8)
    lay(one, (x < cx + 2).astype(float), [IVORY[1], IVORY[3]], net & mesh_)
    ball(one, cx, top + 7, 6.4, 7.6, [PURPLE[1], ROSE[0], ROSE[1], ROSE[2], PAPER[3]])
    one.rect(cx - 1, top, 3, 1, IVORY[3])
    lay(cv, x * 0, [VOID[1]], alpha(one.copy().outline()))
    cv.paste(one, 0, 0)


def ground(cv: Cv) -> None:
    """폭신한 이끼땅. 가운데는 밝기가 같은 두 빛깔만 쓴다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    side = np.clip(np.hypot((x - 240) / 250, (y - 168) / 100), 0, 1.4)
    seam = SEAM - 1 + np.round(fbm(x, x * 0, 6, 9, 5601, 2) * 3)
    n = fbm(u, v, 26, 5, 5602, 3) - 0.5
    moss = fbm(u, v, 40, 5, 5603, 3) + np.clip(side - 0.5, 0, 1) * 0.12 - 0.02
    pool = glow_at([(HERO[0], 104, 120, 1.0), (24, 140, 70, 1.0), (458, 134, 66, 1.0)])
    # 앞쪽 귀퉁이의 어둠은 소품 뒤에만 둔다. 안쪽까지 번지면 구덩이처럼 보인다
    lev = 3.0 + n * (0.5 + side * 1.2) - np.clip(side - 0.80, 0, 1) * 4.2 + pool * 0.8
    lev = np.where(y < seam + 2, lev - 1, lev)
    lev = clean(np.clip(np.floor(lev), 0, 3), 3)
    pool = np.clip(1 - np.hypot((x - HERO[0]) / 104, (y - 104) / 30), 0, 1)
    lit = clean((fbm(u, v, 15, 1.3, 5604, 2) + pool * 0.40 > 0.81).astype(float), 2) > 0
    where = y >= seam
    lay(cv, lev, [VOID[1], PURPLE[0], PURPLE[1], PURPLE[1]], where)
    lay(cv, lev, [WATER[0], WATER[0], DAMP, DAMP], where & (clean((moss > 0.47).astype(float), 2) > 0))
    lay(cv, lev, [WATER[0], WATER[0], TEAL[0], TEAL[0]], where & (clean((moss > 0.54).astype(float), 2) > 0))
    lay(cv, (pool > 0.80).astype(float), [TEAL[1], WATER[2]], where & lit & (y > seam + 1) & (pool > 0.04))
    # 땅에 붙어 갈라지며 뻗는 균사. 가운데에는 두지 않는다
    r = rng(5610)

    def creep(px: float, py: float, a: float, ln: int, deep: int) -> None:
        for k in range(ln):
            px, py = px + math.cos(a), py + math.sin(a) * 0.5
            a += r.uniform(-0.3, 0.3)
            i, j = round(px), round(py)
            if not (0 <= i < BW and 107 < j < BH) or (100 < i < 380 and j > 116):
                return
            cv.px(i, j, IVORY[0] if deep == 0 and k < ln * 0.6 else STEEL[1])
            if deep < 2 and k % 9 == 6:
                creep(px, py, a + r.choice((-0.9, 0.9)), ln // 2, deep + 1)

    for px, py, a, ln in ((30, 152, 0.3, 46), (30, 152, 1.2, 30), (452, 146, 2.8, 46), (452, 146, 2.0, 30), (196, 107, 2.6, 34), (222, 107, 0.4, 34), (70, 196, 0.4, 26), (412, 200, 2.7, 26)):
        creep(px, py, a, ln, 0)
    # 이끼 봉오리
    for k in range(230):
        px, py = int(r.integers(2, BW - 8)), int(r.integers(108, BH - 4))
        mid = 70 < px < 410 and py > 112
        if mid and r.random() < 0.72:
            continue
        w = 2 + int((py - 70) / 50 + r.random())
        if moss[py, px] > 0.5:
            cv.rect(px + 1, py - 1, w - 1, 1, TEAL[1]).rect(px, py, w + 1, 1, TEAL[1] if not mid else TEAL[0]).rect(px, py + 1, w + 1, 1, WATER[0] if not mid else PURPLE[0])
        else:
            cv.rect(px, py, w + 1, 1, PURPLE[0])


def sprout(cv: Cv, x: int, y: int, h: int, lit: bool = True) -> None:
    """땅에 돋은 아주 작은 버섯"""
    c = (FOXF[2], FOXF[3], FOXF[1]) if lit else (PURPLE[3], PURPLE[4], PURPLE[2])
    w = 1 if h < 5 else 2
    cv.rect(x - w - 1, y + 1, w * 2 + 4, 1, VOID[1]).rect(x, y - h, 1 + (w > 1), h + 1, IVORY[2]).rect(x - w, y - h - 1, w * 2 + 1 + (w > 1), 2, c[0]).rect(x - w + 1, y - h - 2, w * 2 - 1 + (w > 1), 1, c[1]).rect(x + w, y - h, 1 + (w > 1), 1, c[2])


def bg() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    haze(cv)
    # 먼 숲
    for k, (cx, top, rx, ry, st) in enumerate(((300, 34, 17, 10, 2.6), (118, 38, 16, 9, 2.6), (352, 28, 21, 12, 3.2), (76, 30, 20, 12, 3.2), (322, 58, 15, 8, 2.4), (100, 62, 14, 8, 2.4),
                                               (284, 72, 12, 7, 2), (386, 56, 17, 9, 2.6), (134, 76, 11, 6, 1.8), (408, 36, 18, 11, 3))):
        plant(cv, cx, top, rx, ry, SEAM + 1, st, FAR, PURPLE[0] if k > 3 else VOID[2], 5530 + k * 3, under=0.45, ribs=1.8, glow=0.6)
    # 안개가 발치를 가린다
    n = fbm(x, y, 30, 5, 5540, 3)
    lay(cv, clean((n > 0.62).astype(float) + 0, 1), [PURPLE[1], PURPLE[2]], clean(((y > 88 + (n - 0.5) * 26) & (y < SEAM + 3)).astype(float), 2) > 0)
    # 중간 숲
    for k, (cx, top, rx, ry, st) in enumerate(((66, 58, 26, 13, 4.4), (344, 50, 30, 15, 5), (392, 74, 22, 11, 3.8), (108, 82, 15, 8, 2.8), (310, 84, 14, 8, 2.6))):
        plant(cv, cx, top, rx, ry, SEAM + 2, st, MID, VOID[1], 5550 + k * 3, under=0.45, ribs=2.4, glow=0.5, dots=PURPLE[4])
    hero(cv)
    veil(cv, 422, 68, SEAM + 4, 15)
    ground(cv)
    r = rng(5570)
    for k in range(26):
        px = int(r.integers(4, BW - 6))
        # 층계 아래에 돋으면 층계와 한 버섯으로 보인다
        if not -26 < px - HERO[0] < 34:
            sprout(cv, px, SEAM + int(r.integers(1, 6)), int(r.integers(2, 6)), k % 3 != 0)
    # 뿌리가 얽힌 천장
    lay(cv, x * 0, [VOID[1]], y < lumps(5580, 9, 26, 12))
    for k in range(26):
        px = 6 + k * 19 + r.uniform(-7, 7)
        mid = abs(px - HERO[0]) < 60
        ln = r.uniform(5, 10) if mid else r.uniform(16, 44)
        rr = r.uniform(1.4, 2.2) if mid else r.uniform(1.8, 3.6)
        bend = r.uniform(-14, 14)
        one = Cv(BW, 70)
        tube(one, smooth([(px, 0, rr), (px + bend, ln * 0.45, rr * 0.8), (px + bend * 0.4, ln, 0.6)], 5), [VOID[1], PURPLE[0], HAIR[1], HAIR[2]], 5590 + k, 0.8)
        over(cv_top := Cv(BW, 70).paste(cv.im.crop((0, 0, BW, 70)), 0, 0), one)
        cv.paste(cv_top, 0, 0)
        if k % 3 == 0 and not mid:
            cv.rect(round(px + bend * 0.4), round(ln), 1, 2, FOXF[2]).px(round(px + bend * 0.4), round(ln) + 2, FOXF[3])
    # 천장을 가로지르는 굵은 뿌리
    for k, pts in enumerate(([(-6, 20, 6), (60, 9, 5), (130, 13, 4), (196, 4, 2.4)], [(486, 24, 7), (430, 10, 5.4), (356, 14, 4), (286, 4, 2.4)], [(-6, 6, 5), (90, 16, 3), (150, 3, 2)], [(486, 8, 5), (396, 17, 3), (330, 3, 2)])):
        one = Cv(BW, 70)
        tube(one, smooth(pts), [INK, VOID[1], PURPLE[0], HAIR[1], HAIR[2]], 5620 + k, 0.9)
        over(cv_top := Cv(BW, 70).paste(cv.im.crop((0, 0, BW, 70)), 0, 0), one)
        cv.paste(cv_top, 0, 0)
    lay(cv, x * 0, [INK], y < lumps(5585, 3, 15, 6))
    # 양옆의 가까운 버섯
    plant(cv, 14, 26, 56, 30, 150, 13, NEAR, INK, 5630, under=0.36, ribs=3.2, glow=0.0, dots=PURPLE[2], lean=-6, rough=0.4)
    plant(cv, 470, 38, 46, 25, 142, 11, NEAR, INK, 5633, under=0.36, ribs=3.0, glow=0.0, dots=PURPLE[2], lean=6, rough=0.4)
    for cx, foot, st, seed in ((14, 150, 13, 5636), (470, 142, 11, 5637)):
        one = Cv(BW, BH)
        # 뿌리가 갈라지는 높이가 같으면 대와 발치 사이에 가로줄이 선다
        for a, b, q, up in ((-1.9, 2, 0.5, 12), (-1.0, 6, 0.55, 26), (0.3, 8, 0.5, 18), (1.3, 5, 0.55, 30), (2.2, 1, 0.45, 13)):
            toe = Cv(BW, BH)
            tube(toe, [(cx + a * st * 0.4, foot - up, st * 0.12), (cx + a * st * 0.42, foot - 13, st * 0.38), (cx + a * st * 0.8, foot - 3, st * q * 0.8), (cx + a * st * 1.35, foot + b, st * 0.16)], NEAR[2], seed + b, 0.8)
            over(one, toe)
        lay(cv, x * 0, [WATER[0]], np.roll(alpha(one), 3, 0) & ~alpha(one) & (y > foot - 4))
        # 대와 만나는 위쪽에는 테두리를 넣지 않아 한 몸으로 보이게 한다
        lay(cv, x * 0, [INK], alpha(one.copy().outline()) & ~alpha(one) & ((np.abs(x - cx) > st) | (y > foot - 2)))
        cv.paste(one, 0, 0)
        for a, b, w in ((-1.4, 7, 9), (0.1, 11, 12), (1.6, 7, 10)):
            tuft = Cv(BW, BH)
            n = fbm(x, y, 3, 2, seed + 40 + w, 2) - 0.5
            m = (np.hypot((x - cx - a * st) / w, (y - foot - b) / 4) + n * 0.4 < 1)
            lay(tuft, np.clip(np.floor(1.9 - (y - foot - b) / 4 * 1.2 + n * 2), 0, 2), [WATER[0], TEAL[0], TEAL[1]], m)
            over(cv, tuft, VOID[1])
        for a, h in ((-1.7, 4), (1.2, 7), (1.9, 5)):
            sprout(cv, round(cx + a * st), foot + 9, h)
    # 떠다니는 포자의 빛
    for k in range(120):
        px, py = int(r.integers(4, BW - 4)), int(r.triangular(14, 60, 150))
        if 70 < px < 410 and py > 108:
            continue
        cv.px(px, py, FOXF[3] if k % 3 == 0 else FOXF[2])
        if k % 9 == 0:
            cv.dots([(px - 1, py), (px + 1, py), (px, py - 1), (px, py + 1)], FOXF[2]).px(px, py, WHITE)
    # 앞쪽 귀퉁이
    for one, px, py in ((cap(), 1, 170), (glow(2), 52, 182), (cluster(), -7, 211), (spore(1), 30, 211), (bracket(), 440, 170), (glow(1), 414, 180), (glow(2), 459, 199), (cluster(), 425, 211)):
        cv.oval(px, py + one.h - 4, one.w, 6, WATER[0])
        paste_in(cv, one, px, py)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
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
    put = [(ps[f"{ID}_{n}"].im, i, j) for n, i, j in (
        ("seat", 11, 3), ("glow0", 5, 2), ("glow1", 15, 4), ("glow2", 3, 5), ("cap", 5, 4), ("cluster", 16, 5), ("bracket", 3, 8), ("medicine", 7, 3), ("spore0", 14, 7), ("spore1", 12, 9),
        ("cap", 15, 8), ("glow1", 6, 9), ("cluster", 8, 10), ("bracket", 13, 10), ("medicine", 5, 7), ("glow0", 16, 7))]
    put.append((chest(False).im, 11, 7))
    put += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 5), (9, 7), (6, 6), (7, 8)))]
    put += [(cell(f"mobs_{ID}.png", 0, k, 48, 48), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9)))]
    king, ox, oy = lord()
    put.append((king, 11, 4))
    for im, i, j in sorted(put, key=lambda q: q[2]):
        px, py = i * T + 12, (j + 2) * T + 21
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        elif im is king:
            shade_oval(cv, px, py, 60, 12)
            paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
            continue
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def lord() -> tuple[Image.Image, int, int]:
    """왕의 첫 장과 발이 닿는 자리"""
    box = json.loads((SHEETS / "boss_reishi.json").read_text(encoding="utf-8"))
    return cell("boss_reishi.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def battle(back: Cv, king: bool) -> Cv:
    cv = back.copy()
    name = f"mobs_{ID}.png"
    who = [(cell("heroes_battle.png", 0, k, 64, 64), 32, 61, px, py) for k, (px, py) in enumerate(((198, 176), (196, 226), (132, 138), (128, 206)))]
    if king:
        who += [(*lord(), 336, 200)]
        who += [(cell(name, 0, k, 48, 48), 24, 45, px, py) for k, px, py in ((0, 262, 160), (2, 266, 224))]
    else:
        who += [(cell(name, 0, k % 4, 48, 48), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        cv.paste(im, px - ox, py - oy)
    return cv


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2)) for i in range(n)}
PROP_SIZES = {"glow0": (24, 40), "glow1": (24, 40), "glow2": (24, 40), "cap": (48, 40), "cluster": (36, 28), "bracket": (36, 36), "medicine": (28, 32),
              "spore0": (28, 28), "spore1": (28, 28), "seat": SEAT}


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥과 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 9), rng(5950)
    for j in range(9):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 15 else f"{ID}_top{r.integers(2)}"], i * T, j * T)
    return cv


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 6, bg=PURPLE[1])
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(plain_field(ts).im, out / "field.png", 2)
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
    flat_top(back, f"bg_{ID}")
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    for im, n in ((tim, f"tiles_{ID}"), (pim, f"props_{ID}"), (back.im, f"bg_{ID}")):
        check(im, n)
    save(tim, f"tiles_{ID}.png", tpos)
    save(pim, f"props_{ID}.png", ppos)
    save(back.im, f"bg_{ID}.png")


if __name__ == "__main__":
    main()
