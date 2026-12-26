"""곁 사냥터 "불탄 고개"(burntpass)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_burntpass.py [미리보기 폴더]
- 출력: public/assets/의 tiles_burntpass·props_burntpass(png, json)와 bg_burntpass.png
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
from region_goblin import cell, shade_oval
from region_haunt import turned
from world import (BH, BW, HORIZON, T, alpha, check, clean, clipped, fbm, flat_top, foliage, ground_uv, ink, lay, mesh,
                   paste_in, rng, rock_field, rock_levels, spots, stone, tile_noise, tube, worley)

HAIR, ROCK, DIRT, STEEL, IVORY = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["steel"], PAL["ivory"]
LACQ, FIRE, FOX, PAPER, NIGHT = PAL["lacquer"], PAL["fire"], PAL["fox"], PAL["paper"], PAL["night"]
PURPLE, LEAF, WATER, RED = PAL["purple"], PAL["leaf"], PAL["water"], PAL["red"]
ID = "burntpass"
Pt = tuple[float, float]

# 어두운 색에서 밝은 색 순서
CHAR = [INK, HAIR[0], HAIR[1], STEEL[0], STEEL[1], STEEL[2]]
SOOT = [HAIR[0], HAIR[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
ASH = [IVORY[0], IVORY[1], IVORY[2], IVORY[3]]
CLAY = [ROCK[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
POT = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
STRAW = [DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2]]
MELT = [INK, HAIR[0], HAIR[1], STEEL[0], STEEL[1], STEEL[2], STEEL[3]]


# ---------------------------------------------------------------- 함께 쓰는 붓

def over(cv: Cv, one: Cv, line: str = INK) -> Cv:
    """이미 있는 그림 위에 얹는다. 겹치는 자리에는 line 색 테두리를 두른다"""
    a = np.pad(alpha(one), 1)
    ring = (np.roll(a, 1, 0) | np.roll(a, -1, 0) | np.roll(a, 1, 1) | np.roll(a, -1, 1)) & ~a
    lay(cv, np.zeros((cv.h, cv.w)), [line], ring[1:-1, 1:-1] & alpha(cv))
    return cv.paste(one, 0, 0)


def like(cv: Cv) -> Cv:
    return Cv(cv.w, cv.h)


def veins(cv: Cv, seed: int, cx: float, cy: float, thin: float, amount: float, where: np.ndarray | None = None) -> None:
    """숯이 갈라진 틈으로 비치는 속불. 잡음의 등고선을 따라가므로 끊기지 않는 금이 된다"""
    x, y = mesh(cv.w, cv.h)
    n = np.abs(fbm(x, y, cx, cy, seed, 2) - 0.5)
    hot = fbm(x, y, cx * 2, cy * 2, seed + 1, 2)
    m = alpha(cv) & (hot > 1 - amount)
    if where is not None:
        m &= where
    lay(cv, x * 0, [LACQ[0]], m & (n < thin * 2.4))
    lay(cv, (hot > 1 - amount * 0.8).astype(float) + (hot > 1 - amount * 0.55), [FIRE[1], FIRE[2], FIRE[3]], m & (n < thin))


def flame(cv: Cv, tongues: Sequence[tuple[float, float, float, float]], base: float, sway: float = 0.0) -> None:
    """불꽃 혀 (밑동 x, 끝 x, 끝 y, 반폭)를 겹친 불"""
    x, y = mesh(cv.w, cv.h)
    heat = np.full(x.shape, -1.0)
    for i, (bx, tx, ty, half) in enumerate(tongues):
        t = np.clip((base - y) / (base - ty), 0, 1)
        mid = bx + (tx - bx) * t**1.6 + np.sin(t * 5 + sway + i) * 0.16 * half * t
        wide = half * np.interp(t, [0, 0.25, 0.6, 1], [0.7, 1.0, 0.55, 0.10])
        inner = 1 - np.abs(x - mid) / np.maximum(wide, 0.6)
        heat = np.maximum(heat, np.where((y <= base) & (y >= ty) & (inner > 0), inner * (1.25 - t), -1))
    lay(cv, clean((heat > 0.22) + (heat > 0.48) + (heat > 0.80).astype(float)), [FIRE[1], FIRE[2], FIRE[3], FIRE[4]], heat > 0)


def torch(cv: Cv, twig: Cv, fx: float, fy: float, tall: float, half: float, lean: float, sway: float) -> None:
    """가지 끝을 감싸고 타오르는 불. 밑이 둥글고, 그을린 가지(twig)가 불 속으로 비친다"""
    x, y = mesh(cv.w, cv.h)
    heat = np.full(x.shape, -1.0)
    # 가운데 혀, 왼쪽 혀, 오른쪽 혀. 옆의 혀는 조금 위에서 갈라져 나온다
    for i, (bx, by, tx, ty, r) in enumerate(((fx, fy, fx + lean, max(2, fy - tall), half), (fx - half * 0.4, fy - tall * 0.12, fx - half * 1.25 + lean * 0.4, fy - tall * 0.62, half * 0.55), (fx + half * 0.4, fy - tall * 0.16, fx + half * 1.2 + lean * 0.4, fy - tall * 0.5, half * 0.5))):
        t = (by - y) / (by - ty)
        mid = bx + (tx - bx) * np.clip(t, 0, 1)**1.5 + np.sin(t * 5 + sway + i) * 0.18 * r * np.clip(t, 0, 1)
        wide = r * np.interp(t, [0, 0.04, 0.12, 0.24, 0.42, 0.7, 1], [0, 0.45, 0.82, 1.0, 0.8, 0.34, 0.06])
        inner = 1 - np.abs(x - mid) / np.maximum(wide, 0.5)
        heat = np.maximum(heat, np.where((t >= 0) & (t <= 1) & (inner > 0), inner * (1.2 - t), -1))
    one = like(cv)
    lay(one, clean((heat > 0.24) + (heat > 0.50) + (heat > 0.78).astype(float)), [FIRE[1], FIRE[2], FIRE[3], FIRE[4]], heat > 0)
    over(cv, one)
    lay(cv, (y > fy - tall * 0.12).astype(float), [FIRE[0], HAIR[0]], alpha(twig) & (heat > 0) & (y > fy - tall * 0.26))


def spark(cv: Cv, x: int, y: int, k: int) -> None:
    """떠오르는 불티. k 0은 점, 1은 짧은 획, 2는 별처럼 번진 것"""
    if k == 2:
        cv.dots([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], FIRE[2]).px(x, y, FIRE[4])
    else:
        cv.px(x, y, FIRE[3] if k else FIRE[2])
        if k:
            cv.px(x, y + 1, FIRE[1])


GARLIC = {
    5: ["..s..", ".wpw.", "wwpwi", "wwpwi", ".wii."],
    7: ["...s...", "..wsw..", ".wwpww.", "wwpwwpi", "wwpwwpi", "wwpwpii", ".wwpii."],
    9: ["....s....", "....s....", "...wsw...", "..wwpww..", ".wwpwwpw.", "wwwpwwpwi", "wwpwwwpwi", "wwpwwwpii", ".wwpwpii.", "..iwiii.."],
}


def bulb(cv: Cv, x: int, y: int, size: int = 7, burnt: int = 0, line: str = INK) -> None:
    """마늘 한 통. (x, y)는 가운데 위. burnt가 클수록 아래부터 그을렸다"""
    one = like(cv)
    rows = GARLIC[size]
    one.grid(x - size // 2, y, rows, {"w": IVORY[3], "p": PURPLE[3], "i": IVORY[2], "s": PAPER[1]})
    if burnt:
        m = alpha(one)
        X, Y = mesh(cv.w, cv.h)
        d = (Y - y) + (X - x) * 0.8 - (len(rows) * (1.15 - burnt * 0.32)) + (fbm(X, Y, 2, 2, 7700 + x * 3 + y, 1) - 0.5) * 3
        lay(one, d * 0, [PAPER[0]], m & (d > -1.4))
        lay(one, (d > 1.6).astype(float), [HAIR[2], HAIR[1]], m & (d > 0))
    over(cv, one, line)


def ash_heap(cv: Cv, x0: int, x1: int, top: float, bottom: int, seed: int, big: float = 1.0) -> None:
    """발치에 쌓인 재. 가운데가 볼록하다. big은 결의 굵기"""
    x, y = mesh(cv.w, cv.h)
    s = (x - (x0 + x1) / 2) / ((x1 - x0) / 2)
    line = bottom - (bottom - top) * np.sqrt(np.clip(1 - s * s, 0, 1)) + (fbm(x, x * 0, 4 * big, 9, seed, 2) - 0.5) * 3 * big
    m = (y >= line) & (y <= bottom) & (np.abs(s) < 1)
    lev = 2.6 - (y - line) * 0.45 / big - s * 0.5 + (fbm(x, y, 4 * big, 1.6 * big, seed + 1, 2) - 0.5) * 2.4 * (1 + big * 0.2)
    one = like(cv)
    lay(one, clean(np.clip(np.floor(lev), 0, 3)), ASH, m)
    over(cv, one)


def coal(cv: Cv, cx: float, cy: float, rx: float, ry: float, seed: int, hot: float) -> None:
    """숯덩이 하나. 아랫면부터 달아오른다"""
    one = like(cv)
    stone(one, cx, cy, rx, ry, seed, CHAR, facet=4, bias=0.4, flat=0.85)
    m = alpha(one)
    x, y = mesh(cv.w, cv.h)
    d = (y - cy) / ry - (x - cx) / rx * 0.3 + (fbm(x, y, 2, 2, seed + 3, 1) - 0.5) * 0.9
    lay(one, clean((d > 1.2 - hot) + (d > 1.5 - hot).astype(float)), [FIRE[0], FIRE[1], FIRE[2]], m & (d > 0.95 - hot))
    over(cv, one)


# ---------------------------------------------------------------- 타일

# 재 위에 남은 자국. a 밝은 재, b 그늘
FLAKES = [["aaa..", ".bbb."], [".aa", "bb."], ["aaaa.", "..bbb"], ["aa", ".b"], [".aaa", "bbb."]]
# 타일의 경계를 걸치는 자국. 모든 변종이 같은 자리에 두므로 많으면 격자로 보인다
CROSSING = [(22, 6, 0), (8, 23, 1)]


def flake(cv: Cv, x: int, y: int, k: int, pale: bool) -> None:
    cv.grid(x, y, FLAKES[k % len(FLAKES)], {"a": IVORY[1] if pale else HAIR[3], "b": HAIR[2]})


def ashland(var: int, plain: bool = False) -> Cv:
    """재가 덮인 땅. 한 장에만 불씨가 비치는 틈이 있다"""
    cv = Cv(T, T)
    x, y = mesh(T, T)
    # 얼룩은 타일 안에서 끝낸다. 경계에 걸친 얼룩은 24px마다 세로줄로 되풀이된다
    away = np.minimum(np.minimum(x, T - 1 - x), np.minimum(y, T - 1 - y) * 2.5)
    n = fbm(x, y, 6, 2.0, 9011 + var * 7, 2) + 0.5 * np.clip(1 - away / 3, 0, 1)
    # 문턱을 장마다의 분포로 잡아 어느 장도 유난히 붉지 않다
    lay(cv, clean((n > np.quantile(n, 0.11)).astype(float), 2), [HAIR[2], IVORY[0]])
    for cx, cy, k in CROSSING:
        for i in (0, -T):
            for j in (0, -T):
                flake(cv, cx + i, cy + j, k, k % 2 == 0)
    free = [p for p in spots(9020 + var, 7, 0, T - 4, 6.5) if all(math.hypot((p[0] - q[0] + 12) % T - 12, (p[1] - q[1] + 12) % T - 12) > 5 for q in CROSSING)]
    for i, (px, py) in enumerate(free):
        if i == 0 and var in (0, 3):
            # 타다 만 잔가지
            cv.line([(px, py + 2), (px + 2, py + 1), (px + 5, py)] if var else [(px, py), (px + 2, py + 1), (px + 4, py + 1)], HAIR[1]).px(px + 3, py + 2, HAIR[1])
        else:
            flake(cv, px, py, i + var, i % 3 != 0)
    if not plain and var == 1:
        # 재가 꺼져 벌어진 틈
        pts = [(3, 13), (6, 15), (9, 12), (13, 14), (15, 11), (19, 12)]
        cv.line([(a, b + 1) for a, b in pts], HAIR[1]).line([(a, b - 1) for a, b in pts], IVORY[1]).line(pts, HAIR[0])
        cv.line(pts[1:4], LACQ[3]).line(pts[2:4], FIRE[2])
    return cv


def extra(var: int) -> Cv:
    cv = ashland(6 + var, plain=True)
    if var == 0:
        # 타다 남은 마늘 통과 떨어진 쪽
        cv.line([(6, 18), (17, 18)], HAIR[1]).line([(8, 19), (15, 19)], HAIR[1])
        bulb(cv, 11, 8, 9, 1, HAIR[0])
        cv.grid(17, 14, [".kk.", "kwwk", "kwik", ".kk."], {"k": HAIR[0], "w": IVORY[3], "i": PURPLE[3]})
        cv.dots([(4, 15), (5, 15), (4, 16)], HAIR[0])
        return cv
    # 재 위에 찍힌 큰 발자국. 바닥이 아직 뜨겁다
    paw = ["......aa...aa......", ".....akka.akka.....", "..aa.kkkk.kkkk.aa..", ".akkakkkk.kkkkakka.", ".kkkkkrrk.krrkkkkk.", ".kkkk.kk...kk.kkkk.", ".krrk..akkka..krrk.", "..kk..akkkkka..kk..",
           ".....akkkkkkka.....", "....akkkkkkkkka....", "....kkkrrrrrkkk....", "....kkrrooorrkk....", "....kkkrrrrrkkk....", ".....kkk...kkk....."]
    cv.grid(2, 5, paw, {"k": HAIR[1], "a": IVORY[1], "r": LACQ[1], "o": FIRE[1]})
    return cv


def lane(var: int, plain: bool = False) -> Cv:
    """재를 쓸어 낸 흙길. 비질한 자국이 비스듬히 남았다"""
    cv = Cv(T, T)
    X, Y = mesh(T, T)
    n = fbm(X, Y, 8, 2.6, 9101 + var * 7, 2) + 0.4 * np.clip(1 - np.minimum(np.minimum(X, T - 1 - X), np.minimum(Y, T - 1 - Y) * 2.5) / 3, 0, 1)
    lay(cv, clean((n > np.quantile(n, 0.24)).astype(float), 2), [DIRT[2], HAIR[3]])
    r = rng(9110 + var)
    marks = [(20, 6, 6), (20 - T, 6, 6), (21, 18, 5), (21 - T, 18, 5)]
    for row in r.permutation(6)[:4]:
        marks.append((int(r.integers(5, 12)), int(row) * 4 + int(r.integers(0, 2)), int(r.integers(4, 8))))
    for x, y, ln in marks:
        cv.line([(x, y), (x + ln, y)], ROCK[2]).line([(x + 1, y + 1), (x + ln + 1, y + 1)], DIRT[3])
    if not plain:
        x, y = spots(9120 + var, 1, 4, T - 8, 1)[0]
        if var % 2:
            cv.grid(x, y, [".lk.", "lkkk", ".kk."], {"l": STEEL[1], "k": HAIR[0]})
        else:
            flake(cv, x, y, var, True)
    return cv


def lane_edge(mask: int) -> Cv:
    """쓸어 낸 재가 가장자리에 둑처럼 쌓인 길. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽"""
    cv, g = lane(mask % 4, plain=True), ashland((0, 2, 3, 5)[mask % 4])
    x, y = mesh(T, T)
    wob = 3.4 + (tile_noise(6, 9133, mask) - 0.5) * 7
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
    bank = grown & (near > wob - 2.6)
    n = tile_noise(8, 9134, mask)
    lay(cv, clean((n > 0.42).astype(float)), [IVORY[0], IVORY[1]], bank)
    lay(cv, x * 0, [ROCK[1]], ~grown & (np.roll(grown, 1, 0) | np.roll(grown, 1, 1)) & (x > 0) & (y > 0))
    return cv


def thicket(var: int) -> Cv:
    """위에서 내려다본 탄 덤불. 검은 바탕에 휜 잔가지가 얽혔다"""
    cv = Cv(T, T).rect(0, 0, T, T, HAIR[0])
    r, own = rng(9216), rng(9211, var)
    pts: list[tuple[int, int]] = []
    # 맞은편 끝까지 셈한 거리로 자리를 골라 타일 이음에 빈 줄이 생기지 않는다
    for _ in range(3000):
        p = (int(r.integers(T)), int(r.integers(T)))
        if all(math.hypot(min(abs(p[0] - q[0]), T - abs(p[0] - q[0])), min(abs(p[1] - q[1]), T - abs(p[1] - q[1]))) >= 4.4 for q in pts):
            pts.append(p)
    turns = r.uniform(0, math.pi, len(pts))
    for i, (x, y) in enumerate(pts):
        a = float(turns[i])
        inner = 6 < x < T - 7 and 6 < y < T - 7
        lit = inner and own.random() < 0.55
        if inner:
            x, y = x + int(own.integers(-2, 3)), y + int(own.integers(-2, 3))
            a = float(own.uniform(0, math.pi))
        # 바로 눕거나 선 가지는 이어 붙였을 때 줄로 보여 비스듬히 돌린다
        a = a if 0.4 < abs(math.sin(a)) < 0.92 else a + 0.7
        for s in (-1, 1):
            px, py, b = float(x), float(y), a + (math.pi if s < 0 else 0)
            for k in range(5 if s > 0 else 3):
                cv.px((round(px) + 1) % T, (round(py) + 1) % T, INK).px(round(px) % T, round(py) % T, HAIR[1] if lit else ROCK[0])
                px, py, b = px + math.cos(b), py - math.sin(b), b + 0.16 * (1 if i % 2 else -1)
    return cv


EMBER_FACE = 1


def scorched(var: int) -> tuple[Cv, Cv]:
    """불길이 핥고 올라간 돌벼랑 두 칸(24x48). 그을음이 불꽃 모양으로 남았다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    tone, edge, dx, dy = rock_field(T, h, 12, 9.6, 9301, var, (2,))
    lev = rock_levels(tone, edge, dx, dy, spread=1.5, slope=2.0) + 0.5
    # 그을음의 혀. 타일의 양 끝에서 높이가 같아 이웃 칸과 이어진다
    knots = [[(0, 34), (4, 24), (7, 9), (9, 24), (13, 35), (16, 22), (18, 16), (20, 28), (24, 34)],
             [(0, 34), (3, 29), (5, 25), (8, 34), (13, 38), (17, 27), (19, 14), (21, 25), (24, 34)],
             [(0, 34), (3, 22), (5, 29), (9, 36), (12, 21), (14, 8), (16, 23), (20, 33), (24, 34)]][var]
    top = np.interp(x + np.sin(y * 0.5) * 0.9 * np.clip(np.minimum(x, T - 1 - x) / 4, 0, 1), *zip(*knots))
    deep = y - top
    dark = np.interp(deep, [-4, 0, 4, 18], [0, 0.9, 1.9, 2.4])
    fissure = [(10, 5), (12, 9), (9, 13), (12, 17), (10, 22)]
    if var == EMBER_FACE:
        # 틈의 둘레는 연기에 그을었다
        dark = dark + 2.4 * np.clip(1 - (np.abs(x - np.interp(y, [p[1] for p in fissure], [p[0] for p in fissure])) + np.clip(y - 22, 0, 99)) / 8, 0, 1)
    lev = np.where(edge < 0.09, 0.3, np.clip(lev - dark, 0.6, 5))
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), SOOT)
    if var == EMBER_FACE:
        # 아직 꺼지지 않은 틈
        cv.line(fissure, INK, 4).line(fissure, FIRE[0], 2).line([(12, 17), (16, 20)], FIRE[0]).line([(9, 13), (6, 11)], FIRE[0])
        cv.line(fissure[1:4], FIRE[1], 2).line(fissure[1:4], FIRE[2]).line([(10, 12), (9, 13), (10, 15)], FIRE[3]).px(16, 8, FIRE[2]).px(5, 8, FIRE[1])

    # 벼랑 끝에 엉킨 탄 덤불과 흘러내린 재
    r = rng(9302, var)
    lip = [4] + [int(v) for v in r.integers(3, 6, 7)] + [4]
    brow = np.round(np.interp(np.arange(T), np.linspace(0, T, 9), lip)).astype(int)
    for i in range(T):
        cv.rect(i, 0, 1, int(brow[i]), HAIR[0]).px(i, int(brow[i]), INK)
        if (i * 5 + var) % 7 < 4:
            cv.px(i, int(brow[i]) - 1, IVORY[1] if (i + var) % 3 else IVORY[0]).px(i, int(brow[i]) - 2, IVORY[0])
    for i, bx in enumerate((1, 6, 11, 16, 20)):
        cv.line([(bx, 3), (bx + 1 + i % 2, 0)], HAIR[2] if (i + var) % 2 else HAIR[1])

    # 발치에 쌓인 재와 숯 조각
    foot = [44] + [int(v) for v in r.integers(42, 46, 5)] + [44]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        b = int(bot[i])
        cv.px(i, b - 1, INK).px(i, b, IVORY[1] if (i + var) % 5 else IVORY[2]).rect(i, b + 1, 1, h - b - 1, IVORY[0])
        if (i * 7 + var) % 5 < 2:
            cv.px(i, h - 1, HAIR[2])
    for bx, k in ((int(r.integers(1, 9)), 0), (int(r.integers(12, 19)), 1)):
        cv.grid(bx, 42 + k, [".ll.", "lkkk", "kkkk", ".kk."] if k == 0 else ["lk", "kk"], {"l": STEEL[1], "k": INK})
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": ashland(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": thicket(i) for i in range(2)}
    out |= {f"path{i}": lane(i) for i in range(4)} | {f"edge{i}": lane_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = scorched(i)
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

SEAT = (160, 142)
SIZES = {"stump": (48, 64), "embers0": (34, 28), "embers1": (34, 28), "embers2": (34, 28), "garlic": (28, 38), "jar": (36, 34), "kiln": (56, 50),
         "sign": (30, 36), "seat": SEAT}


def stump() -> Cv:
    """타 버린 나무. 갈라진 줄기 속에 불씨가 남았다"""
    w, h = SIZES["stump"]
    cv = Cv(w, h)
    for pts, s in (([(22, 32, 3.2), (13, 24, 2.6), (8, 14, 1.6)], 1), ([(12, 22, 1.8), (4, 20, 1.0)], 2), ([(26, 28, 3.4), (35, 19, 2.6), (39, 9, 1.5)], 3), ([(35, 19, 1.8), (43, 18, 1.0)], 4)):
        one = like(cv)
        tube(one, pts, CHAR, 9400 + s, 1.0)
        over(cv, one)
    body = like(cv)
    for pts, s in (([(9, 60, 1.8), (16, 57, 3.2), (20, 50, 4)], 1), ([(40, 60, 1.8), (32, 57, 3.2), (28, 50, 4)], 2), ([(24, 61, 8.6), (24, 52, 7.4), (23, 40, 6.6), (24, 30, 6), (25, 20, 5), (24, 12, 3.6)], 3)):
        tube(body, pts, CHAR, 9410 + s, 1.6)
    veins(body, 9421, 5, 9, 0.045, 0.62)
    # 벼락처럼 갈라진 꼭대기
    body.poly([(20, 14), (20, 7), (22, 10), (24, 3), (26, 9), (28, 6), (29, 15)], HAIR[1]).line([(21, 9), (22, 13)], STEEL[1]).line([(24, 4), (24, 13)], IVORY[0]).line([(28, 8), (28, 14)], INK)
    over(cv, body)
    # 속이 타들어 간 구멍
    hole = like(cv)
    hole.poly([(20, 52), (19, 45), (22, 39), (25, 37), (28, 42), (28, 50), (25, 54)], INK)
    hole.poly([(21, 51), (21, 46), (23, 41), (25, 40), (27, 44), (26, 50), (24, 52)], FIRE[0]).poly([(22, 51), (22, 47), (24, 43), (26, 46), (25, 51)], FIRE[1])
    hole.poly([(23, 51), (23, 48), (24, 46), (25, 48), (25, 51)], FIRE[3]).px(24, 50, FIRE[4])
    over(cv, hole, HAIR[2])
    fl = like(cv)
    flame(fl, [(39, 41, 2, 2.4)], 11, 1)
    over(cv, fl)
    ash_heap(cv, 5, 43, 56, 62, 9430)
    for i, (cx, hot) in enumerate(((11, 0.4), (36, 0.7))):
        coal(cv, cx, 60, 3.4, 2.6, 9440 + i, hot)
    return ink(cv)


COALS = [(9, 18, 4.4, 3.4), (17, 16, 5, 3.8), (25, 18, 4.4, 3.4), (5.5, 22.5, 3.8, 3), (13, 22.5, 4.8, 3.4), (21, 22.5, 4.8, 3.4), (28.5, 22.5, 3.8, 3)]
LICKS = [[(10, 8, 9, 2.6), (17, 18, 3, 3.8), (24, 26, 8, 2.6)], [(10, 11, 7, 2.6), (17, 15, 5, 3.8), (24, 23, 10, 2.6)], [(10, 7, 11, 2.4), (17, 19, 6, 3.6), (24, 27, 6, 2.8)]]


def embers(k: int) -> Cv:
    """꺼질 듯 말 듯 숨 쉬는 불씨 더미. 장마다 달아오르는 숯이 다르다"""
    w, h = SIZES["embers0"]
    cv = Cv(w, h)
    ash_heap(cv, 1, 33, 17, 26, 9500)
    cv.oval(6, 15, 22, 9, FIRE[1]).oval(9, 16, 16, 6, FIRE[2 + (k == 1)])
    fl = like(cv)
    flame(fl, LICKS[k], 17, k * 2.0)
    over(cv, fl, FIRE[0])
    for i, c in enumerate(COALS):
        coal(cv, *c, 9510 + i, [0.35, 0.95, 0.65][(i + k) % 3])
    for i, (sx, sy) in enumerate(([(6, 7), (28, 4)], [(8, 3), (27, 7)], [(12, 4), (30, 9)])[k]):
        spark(cv, sx, sy, 1)
    return ink(cv)


def garlic() -> Cv:
    """그을린 마늘 타래. 타다 남은 말뚝에 걸렸다"""
    w, h = SIZES["garlic"]
    cv = Cv(w, h)
    tube(cv, [(6, 36, 2.2), (6, 20, 2.0), (7, 4, 1.7)], CHAR, 9601, 1.0)
    arm = like(cv)
    tube(arm, [(3, 8, 1.5), (14, 6, 1.7), (25, 5, 1.2)], CHAR, 9602, 1.0)
    over(cv, arm)
    cv.line([(4, 4), (9, 9)], STRAW[3]).line([(9, 4), (4, 9)], STRAW[2])
    veins(cv, 9604, 4, 6, 0.03, 0.4, mesh(w, h)[1] > 14)
    # 짚으로 땋은 타래
    braid = like(cv)
    for j in range(5, 31):
        o = round(math.sin(j * 0.25) * 0.8)
        braid.rect(17 + o, j, 4, 1, STRAW[2 + (j // 2) % 2]).px(17 + o + (j % 4), j, STRAW[4]).px(20 + o, j, STRAW[1])
    over(cv, braid)
    for i, (x, y, s, b) in enumerate(((14, 7, 7, 0), (23, 9, 7, 0), (14, 14, 7, 1), (23, 16, 7, 1), (14, 21, 7, 2), (23, 23, 7, 1), (18, 27, 9, 1))):
        bulb(cv, x, y, s, b)
    ash_heap(cv, 1, 13, 33, 36, 9610)
    return ink(cv)


def jar() -> Cv:
    """불을 끄려다 깨진 물독. 물이 쏟아졌고 바가지가 뒹군다"""
    w, h = SIZES["jar"]
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 쏟아진 물. 재 속에서 혼자 푸르러 물독임을 알려 준다
    pool = like(cv)
    m = np.hypot((x - 23) / 12.4, (y - 28.6) / 4.6) + (fbm(x, y, 5, 2, 9701, 2) - 0.5) * 0.4 < 1
    lay(pool, clean(1 + (fbm(x, y, 6, 1.3, 9702, 2) > 0.56).astype(float) - (y > 30)), [WATER[2], WATER[3], WATER[4]], m)
    over(cv, pool)
    pot = like(cv)
    turned(pot, 13, [(4, 7), (6, 6.4), (8, 8), (12, 10.6), (17, 11.6), (23, 10.4), (28, 8.2), (31, 7)], [LACQ[0], LACQ[1], LACQ[1], LACQ[2], LACQ[3]], 9710, 0.5, 0.4)
    # 위에서 들여다보이는 아가리
    pot.oval(5, 1, 17, 7, LACQ[3]).oval(6, 1, 13, 4, LACQ[4]).oval(7, 3, 13, 4, INK).line([(9, 3), (17, 3)], LACQ[0])
    pot.line([(3, 14), (6, 13), (9, 14), (12, 13)], LACQ[4]).line([(3, 15), (6, 14), (9, 15), (12, 14)], LACQ[0]).rect(5, 10, 2, 2, FOX[3]).px(4, 12, FOX[3])
    over(cv, pot)
    # 배에 뚫린 구멍과 거기서 새는 물
    hole = like(cv)
    hole.poly([(12, 18), (16, 15), (18, 11), (20, 15), (24, 15), (22, 20), (23, 24), (18, 23), (14, 25), (15, 20)], INK).line([(13, 18), (16, 16), (18, 12)], LACQ[0])
    over(cv, hole, LACQ[4])
    cv.line([(12, 18), (9, 20), (10, 23), (7, 26)], INK).line([(15, 24), (13, 28)], INK).line([(18, 11), (17, 8)], INK)
    cv.rect(16, 21, 6, 2, WATER[3]).rect(17, 21, 4, 1, WATER[4]).rect(18, 23, 4, 4, WATER[3]).rect(19, 22, 1, 6, WATER[4]).rect(21, 23, 1, 4, WATER[2])
    cv.line([(17, 28), (23, 28)], WATER[4]).px(24, 27, IVORY[3]).px(16, 27, IVORY[3])
    # 물이 보이도록 깨진 조각은 웅덩이의 양 끝에만 둔다
    for pts in ([(28, 23), (31, 19), (34, 22), (31, 25)], [(2, 32), (4, 29), (8, 32)]):
        one = like(cv)
        one.poly(pts, LACQ[2]).line(pts[:2], LACQ[4]).line([pts[1], pts[2]], LACQ[0])
        over(cv, one)
    return ink(cv)


def puff(cv: Cv, blobs: list[tuple[float, float, float, float, float]], seed: int, ramp: list[str] | None = None) -> None:
    foliage(cv, blobs, ramp or [IVORY[0], IVORY[1], IVORY[1], IVORY[2]], seed, ragged=0.35, cell=(3, 3), rough=0.3)


def kiln() -> Cv:
    """숯가마. 흙을 두껍게 바른 둥근 등에 불 든 아궁이가 났다"""
    w, h = SIZES["kiln"]
    cv = Cv(w, h)
    x, y = mesh(w, h)
    smoke = like(cv)
    puff(smoke, [(38, 4, 5, 3.4, 0.1), (34, 8, 4, 3, 0), (30, 11, 3, 2.4, -0.1)], 9800)
    over(cv, smoke)
    pipe = like(cv)
    turned(pipe, 28, [(11, 4.6), (13, 5), (14, 4), (22, 4.6)], CLAY, 9801, 0, 0.9)
    pipe.oval(24, 10, 8, 3, INK)
    over(cv, pipe)
    dome = like(cv)
    turned(dome, 25, [(16, 7), (18, 12), (22, 17), (28, 21), (36, 22.6), (46, 22)], CLAY, 9802, 0.1, 1.3)
    m = alpha(dome)
    # 흙이 갈라진 금과 불길에 그을린 등
    n = np.abs(fbm(x, y, 7, 6, 9803, 2) - 0.5)
    lay(dome, x * 0, [CLAY[1]], m & (n < 0.022) & (fbm(x, y, 9, 9, 9804, 1) > 0.42))
    d = np.hypot((x - 24) / 13, (y - 36) / 17) + (fbm(x, y, 4, 5, 9805, 2) - 0.5) * 0.5
    lay(dome, clean((d > 0.95).astype(float)), [HAIR[0], HAIR[1]], m & (d < 1.12) & (y < 38))
    over(cv, dome)
    # 돌을 두른 아궁이
    arch = lambda r, up: (np.where(y < 36, np.hypot(x - 24, (y - 36) * up), np.abs(x - 24)) < r) & (y < 47)
    ring = like(cv)
    ang = np.floor((np.arctan2(np.minimum(y - 36, 0), x - 24) + math.pi) / math.pi * 7) + np.where(y >= 36, np.floor((y - 36) / 4) + 8, 0) * np.sign(x - 24)
    lay(ring, 2.4 + (ang % 2) * 1.0 - (x - 24) / 14 - (np.roll(ang, 1, 1) != ang) * 2.5, SOOT, arch(12, 1.0))
    over(cv, ring)
    mouth = like(cv)
    lay(mouth, clean((np.hypot((x - 24) / 8, (y - 46) / 15) + (fbm(x, y, 3, 4, 9806, 2) - 0.5) * 0.4 < 1).astype(float)), [INK, FIRE[0]], arch(8.6, 1.0))
    flame(mouth, [(20, 19, 34, 3.4), (28, 29, 36, 3.2), (24, 25, 30, 4.4)], 46, 0.6)
    over(cv, mouth)
    for a, b in (((17, 45), (27, 41)), ((31, 45), (21, 42))):
        one = like(cv)
        one.line([a, b], HAIR[0], 3).line([(a[0], a[1] - 1), (b[0], b[1] - 1)], HAIR[2])
        over(cv, one, FIRE[0])
    # 짚으로 묶어 쌓은 숯단
    for bx, by in ((39, 45), (45, 45), (51, 45), (42, 40), (48, 40), (45, 35)):
        one = like(cv)
        one.oval(bx - 3, by - 3, 6, 6, STEEL[0]).oval(bx - 2, by - 2, 4, 4, STEEL[2]).rect(bx - 1, by - 1, 2, 2, HAIR[0]).line([(bx - 2, by - 3), (bx, by - 3)], STEEL[2])
        over(cv, one)
    cv.line([(41, 34), (39, 42)], STRAW[3]).line([(50, 34), (54, 42)], STRAW[2]).line([(42, 33), (49, 33)], STRAW[4])
    ash_heap(cv, 8, 40, 45, 48, 9810)
    for i, (cx, hot) in enumerate(((15, 0.8), (22, 0.5), (30, 0.9))):
        coal(cv, cx, 47, 2.8, 2.2, 9820 + i, hot)
    return ink(cv)


# 배경을 뒤집어 이어도 바로 보이게 글자 대신 불꽃을 그린다
FLAME = ["....#....", "....#....", ".#.###.#.", ".#######.", "####o####", "###ooo###", "##ooooo##", "##ooooo##", ".##ooo##.", "..#####.."]


def sign() -> Cv:
    """불조심 팻말. 하필 팻말이 타 버렸다"""
    w, h = SIZES["sign"]
    cv = Cv(w, h)
    x, y = mesh(w, h)
    tube(cv, [(13, 34, 2.2), (13, 20, 2.0)], CHAR, 9901, 0.9)
    board = like(cv)
    board.poly([(2, 5), (9, 4), (18, 5), (28, 4), (28, 21), (18, 22), (9, 21), (2, 22)], PAPER[1])
    board.line([(2, 5), (9, 4), (18, 5), (28, 4)], PAPER[3]).line([(3, 6), (3, 20)], PAPER[2]).line([(2, 22), (9, 21), (18, 22), (28, 21)], DIRT[2])
    board.line([(13, 19), (18, 19)], PAPER[0])
    board.grid(7, 8, FLAME, {"#": RED[1], "o": FIRE[3]})
    m = alpha(board)
    burn = x - 21 + (fbm(x, y, 3, 3, 9903, 2) - 0.5) * 9 - (y - 13) * 0.18
    lay(board, clean((burn > -1.4) + (burn > 0.2).astype(float)), [DIRT[2], DIRT[0], HAIR[0]], m & (burn > -3))
    glow = m & (burn > 3.4)
    a = np.array(board.im)
    a[glow] = 0
    board.im = Image.fromarray(a, "RGBA")
    lay(board, (fbm(x, y, 3, 3, 9904, 1) > 0.5).astype(float), [FIRE[1], FIRE[3]], m & ~glow & (burn > 2.2))
    over(cv, board)
    smoke = like(cv)
    puff(smoke, [(26, 3, 2.4, 1.8, 0), (24, 6, 1.6, 1.4, 0)], 9905)
    over(cv, smoke)
    ash_heap(cv, 4, 23, 30, 34, 9910)
    coal(cv, 20, 33, 2.8, 2.2, 9911, 0.7)
    return ink(cv)


def melted(cv: Cv, tops: Sequence[tuple[float, float]], floor_y: int, seed: int, wide: float, glow: bool = True) -> None:
    """촛농처럼 흘러내리다 굳은 바위. tops는 윗선 (x, y)"""
    x, y = mesh(cv.w, cv.h)
    r = rng(seed)
    xs, ys = zip(*tops)
    top = np.round(np.interp(x, xs, ys) + (fbm(x, x * 0, 6, 9, seed, 2) - 0.5) * 3)
    inside = (x >= xs[0]) & (x <= xs[-1]) & (y >= top) & (y <= floor_y)
    # 굵기가 제각각인 흘러내린 줄기
    cuts = [float(xs[0])]
    while cuts[-1] < xs[-1]:
        cuts.append(cuts[-1] + float(r.uniform(0.65, 1.4)) * wide)
    lean = x + np.sin(y * 0.07 + seed) * 2.2
    k = np.clip(np.searchsorted(np.array(cuts), lean, side="right") - 1, 0, len(cuts) - 2)
    lo, hi = np.array(cuts)[k], np.array(cuts)[np.minimum(k + 1, len(cuts) - 1)]
    s = (lean - lo) / (hi - lo) * 2 - 1
    tone = r.random(len(cuts) + 1)[k]
    depth = (y - top) / np.maximum(floor_y - top, 1)
    lev = 3.6 - s * 1.7 - depth * 1.5 + (tone - 0.5) * 1.2 + (fbm(x, y, 3, 8, seed + 2, 2) - 0.5) * 1.4
    # 줄기마다 끝이 둥글게 맺힌다
    drop = top + (floor_y - top) * (0.35 + 0.75 * r.random(len(cuts) + 1)[k]) - s * s * 4
    lev = np.where(np.abs(y - drop) < 1.2, 0.4, np.where((y > drop - 5) & (y < drop) & (s < 0.1) & (s > -0.7), lev + 1.3, lev))
    lev = np.where((y > drop + 1) & (y < drop + 4), lev - 1.0, lev)
    lev = np.where(np.abs(s) > 0.93, 0.4, lev)
    lev = np.where(y < top + 2, np.maximum(lev, 4.6), lev)
    one = like(cv)
    lay(one, clean(np.clip(np.floor(lev), 0, 6)), MELT, inside)
    if glow:
        hot = fbm(x, y, 14, 9, seed + 5, 2)
        seam = inside & (np.abs(s) > 0.88) & (y > top + 4) & (hot > 0.48) & (x > 8) & (x < cv.w - 9)
        lay(one, (hot > 0.55).astype(float) + (hot > 0.64), [FIRE[1], FIRE[2], FIRE[3]], seam)
    over(cv, one)


def seat() -> Cv:
    """녹아내린 바위와 꺼지지 않는 고목. 왕이 가운데 아래를 가리므로 나무는 위로 솟아 두 팔을 벌린다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    bark = CHAR
    limbs = [
        [(74, 76, 9), (58, 64, 7), (42, 60, 5.4), (27, 48, 4), (17, 47, 3), (8, 36, 1.6)], [(42, 58, 4), (32, 42, 3), (37, 28, 2.4), (32, 17, 1.4)], [(64, 66, 5.4), (54, 48, 4), (61, 34, 3), (56, 22, 1.6)],
        [(90, 76, 9), (108, 66, 7), (124, 63, 5.4), (138, 50, 4), (152, 46, 1.8)], [(124, 62, 4), (122, 44, 3.2), (131, 33, 2.4), (129, 24, 1.4)], [(98, 64, 5.4), (111, 49, 4), (104, 34, 3), (109, 20, 1.6)],
        [(27, 48, 2.4), (12, 54, 1.4)], [(138, 50, 2.4), (147, 59, 1.4)], [(61, 34, 2), (70, 28, 1.2)], [(104, 34, 2), (97, 24, 1.2)],
    ]
    for i, pts in enumerate(limbs):
        one = like(cv)
        tube(one, pts, bark, 10010 + i, 1.4)
        veins(one, 10030 + i, 8, 6, 0.035, 0.45)
        over(cv, one)
    # 가지 끝과 등줄기를 감싼 불. 크기를 달리해 촛대처럼 보이지 않게 한다
    twig = cv.copy()
    for i, (fx, fy, tall, half, lean) in enumerate(((9, 45, 28, 7, 3), (33, 30, 27, 6.5, -4), (57, 34, 31, 8.5, 4), (108, 32, 29, 8, -5), (129, 35, 24, 6, 4), (149, 55, 33, 7.5, -3), (146, 65, 11, 3, 2),
                                                    (44, 61, 14, 4, -2), (20, 49, 11, 3.2, 2), (117, 66, 15, 4.4, 3), (71, 31, 9, 2.6, 1), (97, 27, 9, 2.6, -1))):
        torch(cv, twig, fx, fy, tall, half, lean, i)
    trunk = like(cv)
    for i, pts in enumerate(([(80, 120, 24), (80, 104, 20), (82, 84, 17), (82, 66, 14), (80, 50, 11), (84, 36, 7), (82, 24, 4)], [(58, 124, 8), (64, 100, 10), (70, 80, 10)], [(104, 124, 8), (98, 100, 10), (94, 80, 10)])):
        tube(trunk, pts, bark, 10050 + i, 1.8)
    # 벼락 맞은 듯 쪼개진 꼭대기
    trunk.poly([(76, 32), (75, 20), (79, 24), (81, 12), (84, 21), (87, 15), (90, 30)], HAIR[1]).line([(76, 21), (77, 30)], STEEL[1]).line([(81, 13), (81, 28)], STEEL[2]).line([(87, 17), (88, 28)], INK)
    # 비틀려 올라간 결
    grainy = fbm(x + np.sin(y * 0.06) * 8, y, 3.4, 26, 10060, 2)
    m = alpha(trunk)
    lay(trunk, x * 0, [INK], m & (grainy > 0.66))
    lay(trunk, x * 0, [STEEL[1]], m & (np.roll(grainy, 1, 1) > 0.66) & (grainy <= 0.66) & (x < 84))
    veins(trunk, 10073, 7, 24, 0.022, 0.62, (y > 34) & ((y < 84) | (np.abs(x - 80) > 16)))
    trunk.rect(0, 122, w, h, None)
    over(cv, trunk)
    # 줄기 한가운데가 벌어져 속불이 비친다
    hole = like(cv)
    mid = 81 + np.sin(y * 0.13) * 2.5
    half = np.interp(y, [36, 44, 54, 66, 76, 86], [0, 4, 8, 7.5, 9, 5]) + (fbm(x, y, 3, 4, 10062, 2) - 0.5) * 3
    m = (np.abs(x - mid) < half) & (y > 36) & (y < 88)
    lay(hole, (np.abs(x - mid) < half - 2).astype(float), [INK, FIRE[0]], m)
    inner = like(cv)
    flame(inner, [(77, 76, 58, 4), (86, 88, 62, 4), (81, 82, 42, 6), (81, 80, 56, 5)], 87, 1.5)
    lay(hole, x * 0, [FIRE[1]], alpha(inner) & m)
    a = np.array(inner.im)
    a[~m | (np.abs(x - mid) > half - 1.5)] = 0
    inner.im = Image.fromarray(a, "RGBA")
    hole.paste(inner, 0, 0)
    over(cv, hole)
    for i, (cx, cy, hot) in enumerate(((76, 87, 0.9), (88, 88, 0.7), (82, 89.5, 0.95))):
        coal(cv, cx, cy, 5, 3.6, 10064 + i, hot)
    # 갈라져 말려 올라간 껍질의 빛
    lay(cv, x * 0, [STEEL[1]], np.roll(m, -2, 1) & ~np.roll(m, -1, 1) & ~m & (y % 7 < 5))
    # 왕이 간식으로 걸어 둔 마늘 타래
    for sx, sy, n in ((14, 54, 4), (44, 64, 3), (120, 68, 3), (142, 56, 4)):
        for j in range(n * 6):
            cv.px(sx, sy + j, STRAW[3] if j % 3 else STRAW[1]).px(sx - 1, sy + j, INK).px(sx + 1, sy + j, INK)
        for j in range(n):
            bulb(cv, sx - 3 + (j % 2) * 6, sy + 2 + j * 6, 7, 1 if j == n - 1 else 0)
        bulb(cv, sx, sy + 2 + n * 6, 7, 1)
    # 녹아 솟은 바위 어깨와 앉는 자리
    melted(cv, [(2, 112), (4, 98), (9, 96), (12, 88), (20, 89), (24, 100), (32, 103), (35, 112), (46, 115)], 139, 10100, 9)
    melted(cv, [(112, 115), (124, 111), (127, 102), (134, 100), (138, 89), (146, 88), (150, 98), (155, 101), (157, 113)], 139, 10110, 9)
    melted(cv, [(4, 126), (16, 118), (40, 113), (80, 111), (120, 113), (144, 118), (155, 126)], 139, 10120, 12)
    top = like(cv)
    d = np.hypot((x - 80) / 62, (y - 117) / 5.4) + (fbm(x, y, 9, 2, 10130, 2) - 0.5) * 0.5
    lay(top, clean((d < 0.95) + (d < 0.7).astype(float) * (fbm(x, y, 8, 1.6, 10131, 2) > 0.5)), [STEEL[3], STEEL[2], IVORY[1]], d < 1.05)
    over(cv, top, HAIR[0])
    for i, (cx, hot) in enumerate(((10, 0.9), (26, 0.5), (136, 0.6), (150, 0.95))):
        coal(cv, cx, 137, 4.4, 3.4, 10140 + i, hot)
    for sx, sy, s, b in ((34, 131, 9, 1), (122, 132, 7, 1)):
        bulb(cv, sx, sy, s, b)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"stump": stump(), "garlic": garlic(), "jar": jar(), "kiln": kiln(), "sign": sign(), "seat": seat()}
    out |= {f"embers{i}": embers(i) for i in range(3)}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

def smooth_line(pts: list[Pt], seed: int, rough: float, wide: float = 14) -> np.ndarray:
    px, py = zip(*pts)
    line = np.interp(np.arange(BW), px, py)
    k = np.hanning(15) / np.hanning(15).sum()
    line = np.convolve(np.pad(line, 7, mode="edge"), k, "valid")
    x = np.arange(BW, dtype=float)[None, :]
    return np.round(line + (fbm(x, x * 0, wide, 9, seed, 3)[0] - 0.5) * rough)


def sky(cv: Cv) -> None:
    """왼쪽은 불빛이 밴 연기 하늘, 오른쪽은 아직 맑은 밤하늘"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 70, 7, 11001, 3)
    east = np.clip((x - 300) / 70 + (n - 0.5) * 1.2, 0, 1)
    v = np.where(y < 3, 0, y / 100 + (n - 0.5) * 0.36 + np.clip(1 - np.abs(x - 150) / 190, 0, 1) * 0.16)
    warm = clean((v > 0.14) + (v > 0.34) + (v > 0.54) + (v > 0.72) + (v > 0.88).astype(float), 3)
    lay(cv, warm, [NIGHT[0], PURPLE[0], LACQ[0], LACQ[1], LACQ[2], LACQ[3]])
    cool = clean((v > 0.10) + (v > 0.30) + (v > 0.52) + (v > 0.80).astype(float), 3)
    lay(cv, cool, [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]], (clean((east > 0.5).astype(float), 3) > 0) & (y >= 3))
    r = rng(11002)
    for _ in range(46):
        sx, sy = int(r.integers(330, BW)), int(r.integers(5, 58))
        if east[sy, sx] > 0.7:
            cv.px(sx, sy, [NIGHT[4], STEEL[2], STEEL[3], STEEL[4]][int(r.integers(4))])
    for sx, sy in ((366, 16), (402, 8), (424, 26)):
        cv.dots([(sx - 1, sy), (sx + 1, sy), (sx, sy - 1), (sx, sy + 1)], STEEL[2]).px(sx, sy, IVORY[3])


def green_hill(cv: Cv) -> None:
    """고개 너머에 하나 남은 푸른 산. 달빛을 받아 이 그림에서 혼자 푸르다"""
    x, y = mesh(BW, BH)
    line = smooth_line([(290, 100), (318, 82), (340, 62), (358, 44), (372, 36), (384, 41), (402, 56), (424, 66), (450, 84), (480, 94)], 11101, 6, 9)
    depth = y - line[None, :]
    foot = 98 + (fbm(x, x * 0, 12, 9, 11102, 2) - 0.5) * 8
    m = (depth >= 0) & (y < 112) & (x > 286)
    ridge = 372 + (y - 36) * 0.22 + np.sin(y * 0.16) * 4
    # 우듬지 하나하나를 둥근 덩이로 쌓는다. 아래로 갈수록 가까워 굵다
    r = rng(11103)
    size = 5.0
    ci, cj, f1, f2, dx, dy = worley(x / size, y / (size * 0.72), (r.random((99, 99)) - 0.5) * 0.7, (r.random((99, 99)) - 0.5) * 0.6)
    n = fbm(x + depth * 0.6, y, 16, 12, 11104, 2)
    fold = np.sin((x - ridge) * 0.16 + depth * 0.05) * np.clip(np.abs(x - ridge) / 12, 0, 1)
    lev = np.where(x < ridge, 2.9, 1.3) + fold * 0.6 + (n - 0.5) * 1.8 - (dx + dy * 1.2) * 1.5 + (r.random((99, 99))[cj, ci] - 0.5) * 0.7
    lev = np.where(y > foot - 7, lev - 0.7, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, 4), 1), [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]], m)
    lay(cv, x * 0, [LEAF[4]], m & (depth < 1) & (x < 382))
    # 산허리를 타고 떨어지는 물줄기
    for j in range(24):
        px = 386 + round(math.sin(j * 0.35) * 1.4 + j * 0.2)
        cv.rect(px, 60 + j, 2 if j > 6 else 1, 1, WATER[4] if j % 4 else IVORY[3]).px(px + 2, 60 + j, LEAF[0])


def smoke_tiger(cv: Cv) -> None:
    """마늘 광에서 피어오른 연기가 호랑이가 되어 푸른 산을 노린다"""
    x, y = mesh(BW, BH)
    # 그늘을 하늘의 보라로 물들여야 바위가 아니라 연기로 보인다
    ramp = [PURPLE[1], HAIR[2], IVORY[0], IVORY[0], IVORY[1]]
    one = like(cv)
    # 몸에서 뒤로 끌리는 옅은 연기
    drift = like(cv)
    foliage(drift, [(206, 46, 26, 5, -0.2), (232, 60, 30, 4, -0.2), (196, 30, 16, 5, -0.2), (262, 66, 26, 3.4, -0.2), (236, 12, 30, 4, -0.1), (262, 9, 20, 3, -0.1)], [PURPLE[1], HAIR[1], ROCK[2]], 11190, ragged=1.1, cell=(9, 2.4), rough=0.5)
    cv.paste(drift, 0, 0)
    # 꼬리가 된 연기 기둥
    trail = [(170, 40, 9, 6), (180, 32, 9, 6), (188, 24, 9, 6), (192, 15, 8, 5), (200, 9, 8, 4.5), (210, 11, 7, 5), (217, 19, 7, 6)]
    blobs = [(a, b, c, d, -0.12) for a, b, c, d in trail]
    # 다리
    legs = [(228, 38, 9, 9), (222, 48, 6, 7), (215, 56, 6, 5), (240, 44, 7, 8), (244, 54, 5, 7), (249, 60, 6, 4), (270, 42, 8, 9), (268, 53, 5, 7), (272, 60, 6, 4), (284, 40, 8, 8), (291, 45, 8, 7), (299, 51, 8, 5)]
    blobs += [(a, b, c, d, 0.04) for a, b, c, d in legs]
    body = [(228, 28, 13, 12), (242, 27, 13, 11), (256, 27, 13, 11), (270, 27, 14, 13), (280, 25, 12, 12)]
    blobs += [(a, b, c, d, 0.02) for a, b, c, d in body]
    # 발끝에서 뒤로 풀리는 연기 꼬리
    wisps = like(cv)
    foliage(wisps, [(206, 60, 13, 2.2, 0), (240, 64, 13, 2.0, 0), (262, 64, 13, 2.0, 0), (292, 58, 13, 2.0, 0)], [PURPLE[1], HAIR[2]], 11195, ragged=0.8, cell=(8, 2), rough=0.4)
    cv.paste(wisps, 0, 0)
    foliage(one, blobs, ramp, 11200, ragged=0.24, cell=(5, 3), rough=0.34)
    m = alpha(one)
    # 등의 줄무늬
    for i, sx in enumerate((222, 231, 240, 249, 258, 267)):
        s = np.abs(x - sx - (y - 16) * 0.35 + np.sin(y * 0.5 + i) * 0.8) < np.interp(y, [14, 20, 34], [2.2, 1.8, 0.4])
        lay(one, x * 0, [HAIR[0]], m & s & (y < 33 - i % 2 * 4))
    # 아래에서 올려 비치는 불빛
    lick = fbm(x, y, 6, 3, 11210, 2) + np.clip((262 - x) / 160, -0.2, 0.2)
    lay(one, x * 0, [LACQ[3]], m & ~np.roll(m, -2, 0) & (lick > 0.40))
    lay(one, x * 0, [LACQ[4]], m & ~np.roll(m, -1, 0) & (lick > 0.5))
    cv.paste(one, 0, 0)
    head = like(cv)
    foliage(head, [(287, 13, 5, 5, 0.0), (305, 12, 5, 5, -0.05), (296, 25, 14, 13, 0.06), (300, 31, 10, 7, 0.16)], ramp, 11240, ragged=0.2, cell=(5, 4), rough=0.22)
    over(cv, head, HAIR[1])
    cv.oval(285, 11, 4, 4, HAIR[1]).oval(304, 10, 4, 4, HAIR[1])
    # 이마의 줄, 불씨가 박힌 눈, 이빨 사이로 새는 불
    cv.line([(293, 15), (301, 15)], HAIR[0]).line([(294, 18), (300, 18)], HAIR[0]).line([(297, 14), (297, 20)], HAIR[0])
    cv.poly([(287, 21), (294, 25), (289, 26)], INK).poly([(308, 21), (301, 25), (306, 26)], INK)
    cv.dots([(289, 23), (290, 24), (291, 24), (290, 25)], FIRE[3]).dots([(306, 23), (305, 24), (304, 24), (305, 25)], FIRE[3]).px(290, 24, FIRE[4]).px(305, 24, FIRE[4])
    cv.rect(296, 27, 5, 2, INK).px(298, 29, INK)
    cv.poly([(291, 32), (298, 31), (306, 32), (303, 36), (294, 36)], INK).poly([(294, 33), (303, 33), (301, 35), (296, 35)], FIRE[2]).rect(297, 33, 4, 1, FIRE[4])
    cv.dots([(293, 32), (293, 33), (304, 32), (304, 33)], IVORY[3])
    for sx, d in ((284, 1), (311, -1)):
        cv.line([(sx, 28), (sx + 4 * d, 29)], HAIR[1]).line([(sx, 32), (sx + 4 * d, 31)], HAIR[1])


def burnt_ridge(cv: Cv, line: np.ndarray, seed: int, cols: tuple[str, str, str], heat: float) -> None:
    """불탄 산 한 겹. cols는 등성이의 빛, 몸, 골짜기. heat만큼 속불이 줄지어 남았다"""
    x, y = mesh(BW, BH)
    depth = y - line[None, :]
    n = fbm(x + depth * 0.9, y, 10, 9, seed, 3)
    slope = np.gradient(np.convolve(np.pad(line, 6, mode="edge"), np.ones(13) / 13, "valid"))[None, :]
    lev = np.where(depth < 1.5, 0, np.where(n - depth * 0.006 - slope * 0.3 > 0.56, 0, np.where(n < 0.40, 2, 1)))
    lay(cv, clean(lev.astype(float), 2), list(cols), (depth >= 0) & (y < 112))
    if heat:
        q = np.abs(fbm(x + depth * 0.4, y * 1.5, 17, 11, seed + 1, 2) - 0.5)
        hot = fbm(x, y, 24, 14, seed + 2, 2)
        m = (depth > 3) & (y < 110) & (hot > 1 - heat)
        lay(cv, x * 0, [LACQ[1]], m & (q < 0.045))
        lay(cv, (hot > 1.06 - heat).astype(float) + (hot > 1.13 - heat), [FIRE[1], FIRE[2], FIRE[3]], m & (q < 0.017))


def deadwood(cv: Cv, line: np.ndarray, seed: int, gap: float, tall: float, body: str, lit: str | None, span: tuple[int, int] = (0, BW), sink: int = 2) -> None:
    """능선에 꼬챙이처럼 선 탄 나무들"""
    r = rng(seed)
    xx = float(span[0])
    while xx < span[1]:
        i = int(np.clip(xx, 0, BW - 1))
        hgt = tall * r.uniform(0.55, 1.2)
        y0, lean = line[i] + sink, r.uniform(-0.12, 0.12)
        for j in range(round(hgt)):
            px = round(xx + j * lean)
            wide = 2 if j < hgt * 0.45 and tall > 12 else 1
            cv.rect(px, round(y0 - j), wide, 1, body)
            if lit:
                cv.px(px, round(y0 - j), lit)
        for _ in range(int(2 + tall / 7)):
            j = r.uniform(0.4, 0.92) * hgt
            d, ln = (1 if r.random() < 0.5 else -1), r.uniform(0.12, 0.28) * tall
            bx, by = xx + j * lean, y0 - j
            cv.line([(round(bx), round(by)), (round(bx + d * ln), round(by - ln * 0.8))], body)
        xx += gap * r.uniform(0.5, 1.6)


def shed(cv: Cv, x0: int, y0: int) -> None:
    """서까래만 남은 마늘 광. (x0, y0)은 앞쪽 왼 기둥의 발치"""
    X, Y = mesh(BW, BH)
    P = lambda a, b, t=0.0: (round(x0 + a + 84 * t), round(y0 - b - 9 * t))
    eave, top, half = 40, 76, 27
    # 바닥에서 타는 속불
    tongue = np.abs(np.sin(X * 0.21 + np.sin(X * 0.07) * 2)) * 9 + fbm(X, Y, 5, 7, 11301, 2) * 14
    glow = (y0 - Y + 2) / np.maximum(4 + tongue * np.clip(1.25 - np.abs(X - x0 - 66) / 74, 0, 1) * 1.5, 1)
    lay(cv, clean((glow < 0.80) + (glow < 0.58) + (glow < 0.34).astype(float), 2), [LACQ[2], FIRE[1], FIRE[2], FIRE[3]], (glow < 1) & (Y < y0 + 1 - 9 * np.clip((X - x0 - 54) / 84, 0, 1)) & (X > x0 - 6) & (X < x0 + 142))

    def beam(a: tuple[int, int], b: tuple[int, int], wide: int, lit: bool = True, far: bool = False) -> None:
        one = like(cv)
        one.line([a, b], HAIR[1] if far else HAIR[0], wide)
        m = alpha(one)
        if lit:
            lay(one, X * 0, [LACQ[4] if not far else LACQ[3]], m & ~np.roll(m, -1, 0))
            lay(one, X * 0, [STEEL[1] if not far else HAIR[2]], m & ~np.roll(m, 1, 0))
        cv.paste(one, 0, 0)

    # 뒤쪽 지붕면의 서까래
    for t in (0.14, 0.42, 0.56, 0.84):
        beam(P(half, top, t), P(0, eave, t), 2, True, True)
    beam(P(0, eave), P(0, eave, 1), 2, True, True)
    for t in (0.5, 1.0):
        beam(P(0, 0, t), P(0, eave, t), 3, True, True)
    # 광 안에 쌓인 마늘
    r = rng(11302)
    for i in range(64):
        t = r.uniform(0.02, 0.98)
        a = r.uniform(8, 48)
        lift = max(0.0, 17 * (1 - abs(t - 0.45) * 1.9) - abs(a - 28) * 0.35)
        px, py = P(a, r.uniform(0, 1) * lift + 1, t)
        burnt = r.random() < 0.45
        cv.oval(px - 3, py - 4, 6, 5, HAIR[0]).oval(px - 2, py - 3, 4, 3, HAIR[2] if burnt else IVORY[2]).px(px - 2, py - 3, IVORY[0] if burnt else IVORY[3]).px(px, py - 5, HAIR[0])
    # 오른쪽 벽과 앞쪽 박공
    for t in (0, 0.34, 0.67, 1.0):
        beam(P(2 * half, 0, t), P(2 * half, eave, t), 4)
    beam(P(2 * half, eave), P(2 * half, eave, 1), 4)
    beam(P(2 * half, 20), P(2 * half, 20, 0.34), 2)
    beam(P(0, 0), P(0, eave), 5)
    beam(P(2 * half, 0), P(2 * half, eave), 5)
    beam(P(-4, eave), P(2 * half + 4, eave), 4)
    beam(P(half, eave), P(half, top - 6), 3)
    # 들보에 매달린 그을린 마늘 타래
    for a, n in ((9, 3), (19, 4), (36, 3), (46, 4)):
        px, py = P(a, eave - 2)
        for j in range(n):
            bulb(cv, px + (j % 2) * 2 - 1, py + j * 5, 5, int(j == n - 1), HAIR[0])
    # 앞쪽 지붕면. 몇 개는 부러졌다
    for t, cut in ((0.0, 1.0), (0.12, 1.0), (0.25, 0.45), (0.38, 1.0), (0.51, 1.0), (0.64, 0.6), (0.77, 1.0), (0.9, 0.3), (1.0, 1.0)):
        a, b = P(half, top, t), P(2 * half + 7, eave - 9, t)
        beam(a, (round(a[0] + (b[0] - a[0]) * cut), round(a[1] + (b[1] - a[1]) * cut)), 3)
    beam(P(half, top), P(-7, eave - 9), 4)
    beam(P(half, top), P(2 * half + 7, eave - 9), 4)
    beam(P(half - 3, top + 1), P(half + 4, top + 1, 1), 4)
    # 떨어져 비스듬히 걸린 서까래와 기둥 끝의 잔불
    beam(P(2 * half + 24, 4), P(2 * half + 6, 32), 3)
    for a, b, t, s in ((half, top + 1, 0.0, 9), (half, top + 1, 0.62, 7), (-6, eave - 8, 0, 6), (half, top + 1, 1.0, 10), (2 * half, eave, 1.0, 7)):
        px, py = P(a, b, t)
        fl = like(cv)
        flame(fl, [(px - 2, px - 3, py - s * 0.6, s * 0.26), (px + 1, px + 2, py - s, s * 0.34)], py + 1, a)
        over(cv, fl, FIRE[0])
    # 돌 기단
    for i in range(16):
        t = i / 15
        a, b = P(-8 + t * 72, -3), 4
        stone(cv, a[0], a[1], 4.4, 3.6, 11310 + i, SOOT, facet=5, bias=0.2, flat=0.7)
    for i in range(12):
        a = P(2 * half + 6, -3, i / 11)
        stone(cv, a[0], a[1], 4.4, 3.2, 11330 + i, SOOT, facet=5, bias=-0.4, flat=0.7)


def ground(cv: Cv) -> np.ndarray:
    """재가 내려앉은 싸움터. 둘레로 갈수록 숯처럼 검고 갈라진 틈에 불씨가 비친다"""
    x, y = mesh(BW, BH)
    u, v, _ = ground_uv()
    n = fbm(u, v, 18, 4, 11401, 3)
    seam = HORIZON + 6 + np.round(fbm(x, x * 0, 5, 9, 11400, 2) * 4)
    here = y >= seam
    wear = 1.0 - ((x - 240) / 212) ** 2 - ((y - 184) / 62) ** 2 + (n - 0.5) * 1.1
    g = fbm(u, v, 12, 3, 11402, 2)
    lay(cv, clean((g > 0.36) + (g > 0.62).astype(float), 2), [HAIR[0], HAIR[1], ROCK[1]], here)
    # 둘레의 갈라진 숯땅. 먼 곳까지 금을 그으면 점으로 부스러지므로 앞쪽에만 긋는다
    rr = rng(11403)
    ci, cj, f1, f2, dx, dy = worley(x / 25 + v * 0.02, y / 15, (rr.random((48, 48)) - 0.5) * 0.9, (rr.random((48, 48)) - 0.5) * 0.8)
    gap = f2 - f1
    outer = here & (wear < 0.12) & (y > 132)
    hot = fbm(x, y, 44, 26, 11404, 2)
    lay(cv, x * 0, [HAIR[2]], outer & (gap > 0.07) & (gap < 0.17) & (dy + dx > 0))
    lay(cv, x * 0, [INK], outer & (gap < 0.12))
    lay(cv, clean((hot > 0.50) + (hot > 0.58).astype(float)), [LACQ[1], FIRE[1], FIRE[2]], outer & (gap < 0.055) & (hot > 0.40))
    # 먼 자리는 가로로 누운 재와 드문 잔불 줄기로만 나눈다
    far = here & (y <= 134) & (wear < 0.12)
    lay(cv, x * 0, [HAIR[2]], clean((far & (fbm(x, y, 22, 2.2, 11408, 2) > 0.62)).astype(float), 2) > 0)
    lay(cv, (fbm(x, y, 9, 3, 11410, 1) > 0.5).astype(float), [LACQ[3], FIRE[2]], clean((far & (fbm(x, y, 20, 1.6, 11409, 2) > 0.76)).astype(float), 1) > 0)
    # 재를 쓸어 낸 길. 푸른 산이 보이는 고갯마루로 넘어간다
    t = np.clip((y - 101) / 40, 0, 1)
    way = np.abs(x - 318 + 34 * t**1.3 - np.sin(t * 4.2) * 11) / (5 + 26 * t) + (n - 0.5) * 0.7
    here_ = (y >= 101) & (y < 142)
    lay(cv, x * 0, [IVORY[0]], clean((here_ & (way < 1.28)).astype(float), 2) > 0)
    lay(cv, clean((fbm(u, v, 20, 2, 11412, 2) > 0.5).astype(float), 2), [DIRT[2], HAIR[3]], clean((here_ & (way < 1)).astype(float), 2) > 0)
    # 가운데 재밭. 명암 차를 줄여 사람이 묻히지 않게 한다
    field = clean((here & (wear > 0.10)).astype(float), 3) > 0
    d = fbm(u, v, 24, 3, 11405, 3)
    lay(cv, x * 0, [HAIR[2]], field)
    lay(cv, clean((d > 0.34).astype(float) + (d > 0.74), 2), [HAIR[2], IVORY[0], ROCK[3]], clean((here & (wear > 0.20)).astype(float), 3) > 0)
    rim_ = here & (wear > 0.10) & (wear < 0.17)
    lay(cv, x * 0, [IVORY[1]], clean((rim_ & (fbm(u, v, 9, 3, 11406, 2) > 0.44)).astype(float)) > 0)
    # 광에서 새어 나온 불빛
    beam = np.clip(1 - np.hypot((x - 150) / 120, (y - 106) / 26), 0, 1)
    lay(cv, x * 0, [ROCK[3]], clean((here & (fbm(u, v, 13, 1.5, 11407, 2) + beam * 0.34 > 0.80)).astype(float)) > 0)
    return wear


def scatter(cv: Cv, wear: np.ndarray) -> None:
    """재 위의 흩날림, 탄 풀 그루, 숯 부스러기. 싸우는 자리에는 드물다"""
    r = rng(11501)
    yy = 108.0
    while yy < BH + 6:
        s = (yy - 60) / 45
        gap = 6 + s * 7
        xx = r.uniform(-gap, 0)
        while xx < BW:
            px, py = int(xx), int(yy + r.uniform(-1.6, 1.6) * s)
            w = wear[min(max(py, 0), BH - 1), min(max(px, 0), BW - 1)]
            roll = r.random()
            if w > 0.3:
                if roll < 0.30:
                    ln = round(s * r.uniform(1.5, 3.4))
                    cv.rect(px, py, ln, 1, IVORY[1]).rect(px + 1, py + 1, ln, 1, HAIR[2])
                elif roll < 0.35:
                    cv.rect(px, py, 2, 2, HAIR[1]).px(px, py, STEEL[1])
            elif roll < 0.42:
                size = max(1, round(s * r.uniform(0.6, 1.1)))
                for k in range(-size, size + 1):
                    ln = max(2, round(size * 2.6 - abs(k) * 0.7 + r.uniform(-1.4, 1.0)))
                    cv.line([(px + k, py), (px + k + round(k * 0.8), py - ln)], (INK, HAIR[2], IVORY[0])[(k + size) % 3])
            elif roll < 0.55:
                k = max(1, round(s * 0.8))
                cv.oval(px, py, k * 2 + 2, k + 1, INK).oval(px, py - 1, k * 2 + 1, k + 1, STEEL[0]).rect(px + 1, py - 1, k, 1, STEEL[1])
            xx += gap * r.uniform(0.6, 1.4)
        yy += 2.8 + s * 3


def paw_prints(cv: Cv) -> None:
    """광에서 걸어 나온 큰 발자국. 푸른 산으로 가는 길을 따라간다"""
    for px, py, big in ((286, 131, True), (302, 125, True), (300, 118, True), (315, 113, False), (313, 107, False)):
        if big:
            cv.oval(px, py, 7, 4, HAIR[0]).rect(px + 2, py + 1, 3, 1, FIRE[1])
            cv.dots([(px - 1, py - 1), (px + 1, py - 2), (px + 2, py - 2), (px + 4, py - 2), (px + 5, py - 2), (px + 7, py - 1)], HAIR[0])
        else:
            cv.rect(px, py, 4, 2, HAIR[0]).dots([(px, py - 1), (px + 3, py - 1)], HAIR[0])


def near_tree(cv: Cv) -> None:
    """왼쪽 끝에 걸친 탄 고목. 껍질 틈이 아직 붉다"""
    x, y = mesh(BW, BH)
    limbs = [[(12, 60, 7), (34, 44, 5), (52, 26, 3.4), (62, 10, 1.8)], [(40, 38, 3), (60, 36, 2), (74, 28, 1.2)], [(8, 40, 6), (22, 22, 4), (28, 5, 2)], [(22, 22, 2.6), (38, 12, 1.4)], [(14, 80, 5), (36, 70, 3), (50, 58, 1.4)]]
    for i, pts in enumerate(limbs):
        one = like(cv)
        tube(one, pts, CHAR, 11600 + i, 1.4)
        veins(one, 11610 + i, 8, 6, 0.035, 0.42)
        over(cv, one)
    body = like(cv)
    for i, pts in enumerate(([(4, 140, 22), (6, 118, 17), (4, 90, 14), (6, 60, 12), (2, 30, 10), (0, 3, 8)], [(20, 134, 6), (36, 144, 4), (52, 149, 2)], [(0, 140, 8), (16, 150, 5), (30, 155, 2)])):
        tube(body, pts, CHAR, 11620 + i, 1.8)
    n = fbm(x + np.sin(y * 0.07) * 6, y, 3.2, 24, 11630, 2)
    m = alpha(body)
    lay(body, x * 0, [INK], m & (n > 0.64))
    lay(body, x * 0, [STEEL[1]], m & (np.roll(n, 1, 1) > 0.64) & (n <= 0.64))
    veins(body, 11631, 9, 15, 0.034, 0.60)
    over(cv, body)


def far_crag(cv: Cv) -> None:
    """오른쪽 끝의 그을린 벼랑. 타일의 벽과 같은 돌이다"""
    x, y = mesh(BW, BH)
    top = np.interp(x, [404, 416, 428, 440, 452, 466, 480], [118, 98, 84, 60, 46, 26, 20]) + (fbm(x, x * 0, 7, 9, 11700, 2) - 0.5) * 9
    foot = 128 + (x - 440) * 0.16 + (fbm(x, x * 0, 9, 9, 11701, 2) - 0.5) * 6
    m = (y >= top) & (y < foot) & (x > 400)
    r = rng(11702)
    ci, cj, f1, f2, dx, dy = worley(x / 17, y / 14, (r.random((16, 16)) - 0.5) * 0.9, (r.random((16, 16)) - 0.5) * 0.8)
    lev = rock_levels(r.random((16, 16))[cj, ci], f2 - f1, dx, dy, spread=1.6, slope=2.2) + 0.7
    lick = 96 - 26 * np.abs(np.sin(x * 0.13)) ** 3 - fbm(x, y, 5, 14, 11703, 2) * 16
    lev = np.where(f2 - f1 < 0.07, 0.3, np.clip(lev - np.interp(y - lick, [-4, 0, 8, 30], [0, 1.0, 1.9, 2.6]), 0.5, 5))
    lev = np.where((y - top < 1.6) & m, 5, lev)
    one = like(cv)
    lay(one, clean(np.clip(np.floor(lev), 0, 5)), SOOT, m)
    veins(one, 11710, 12, 9, 0.028, 0.46, y > 80 + (x - 440) * 0.2 + np.sin(x * 0.5) * 3)
    over(cv, one)
    line = top[0]
    deadwood(cv, line, 11720, 9, 24, INK, STEEL[1], (414, BW), 3)


def sparks(cv: Cv) -> None:
    """광에서 별처럼 떠오르는 불씨. 위로 갈수록 성기다"""
    r = rng(11801)
    for i in range(120):
        t = r.random() ** 1.3
        sx, sy = int(150 + r.normal(0, 40 + t * 60) + t * 30), int(100 - t * 94)
        if 4 < sy and 0 < sx < BW and not (280 < sx < 314 and 8 < sy < 40):
            spark(cv, sx, sy, 2 if i % 11 == 0 else 1 if i % 3 == 0 else 0)
    for sx, sy, k in ((72, 128, 1), (420, 140, 1), (62, 176, 2), (436, 176, 1), (30, 200, 1), (404, 122, 0), (452, 198, 2)):
        spark(cv, sx, sy, k)


def corner(cv: Cv) -> None:
    for one, px, py in ((garlic(), 52, 112), (jar(), 4, 164), (kiln(), 396, 90), (sign(), 448, 132), (embers(1), 440, 180)):
        paste_in(cv, one, px, py)
    # 앞쪽 모서리의 재 둔덕과 숯
    front = like(cv)
    ash_heap(front, -40, 74, 214, 246, 11900, 3.4)
    ash_heap(front, 402, 520, 214, 246, 11901, 3.4)
    for i, (cx, cy, rx, ry, hot) in enumerate(((10, 226, 11, 8, 0.7), (30, 233, 9, 7, 0.95), (48, 238, 7, 5, 0.5), (470, 226, 11, 8, 0.9), (450, 233, 9, 7, 0.6), (430, 238, 7, 5, 0.95))):
        coal(front, cx, cy, rx, ry, 11910 + i, hot)
    bulb(front, 22, 214, 9, 1)
    bulb(front, 440, 222, 9, 1)
    over(cv, front)


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    green_hill(cv)
    back = smooth_line([(0, 40), (40, 52), (80, 46), (120, 60), (170, 56), (220, 66), (262, 74), (300, 90), (330, 100), (480, 118)], 11011, 9)
    burnt_ridge(cv, back, 11012, (LACQ[2], LACQ[1], LACQ[0]), 0.40)
    deadwood(cv, back, 11013, 5, 9, LACQ[0], None, (0, 330))
    mid = smooth_line([(0, 66), (50, 76), (100, 82), (150, 84), (210, 84), (260, 90), (300, 98), (350, 104), (400, 100), (480, 92)], 11021, 7)
    smoke_tiger(cv)
    burnt_ridge(cv, mid, 11022, (HAIR[2], HAIR[1], HAIR[0]), 0.52)
    deadwood(cv, mid, 11023, 8, 17, INK, HAIR[2], (0, 316))
    far_crag(cv)
    wear = ground(cv)
    shed(cv, 104, 104)
    scatter(cv, wear)
    paw_prints(cv)
    near_tree(cv)
    corner(cv)
    sparks(cv)
    return cv.rect(0, 0, BW, 2, NIGHT[0])


# ---------------------------------------------------------------- 예시 지도와 검사

def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    """20x15칸 예시 지도. FieldScene.paintMap과 같은 순서로 깐다"""
    plan = ["####################", "####################", "####################", "#######......#######", "#####..........#####", "####............####", "###..............###", "##...............###",
            "##.......##.......##", "##......####......##", "##................##", "##.................#", "###.......##......##", "####.....####....###", "####################", "####################"]
    ch, cw = len(plan), len(plan[0])
    way = {(i + k, j) for i, j in ((9, 6), (9, 7), (8, 7), (7, 8), (6, 8), (6, 9), (6, 10), (7, 11), (7, 12), (7, 13)) for k in (0, 1)}
    way |= {(i, 11) for i in range(8, 16)} | {(15, 10), (15, 9), (16, 9), (15, 12), (15, 13)}
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or plan[j][i] == "#"
    way = {p for p in way if not solid(*p)}
    r = rng(5900)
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
        ("seat", 9.5, 5), ("stump", 4, 6), ("kiln", 15, 6), ("garlic", 14, 8), ("jar", 3, 8), ("sign", 12, 8), ("embers0", 12, 12), ("embers1", 4, 11), ("stump", 17, 11),
        ("embers2", 16, 8), ("garlic", 5, 13), ("jar", 14, 13), ("kiln", 3.5, 12))]
    field = Image.open(OUT / "heroes_field.png").convert("RGBA")
    put += [(field.crop((0, k * 144, 48, k * 144 + 48)), i, j) for k, (i, j) in enumerate(((9, 11), (7, 10), (6, 12), (10, 12)))]
    put += [(cell(f"mobs_{ID}.png", 0, k, 48, 48), i, j) for k, (i, j) in enumerate(((5, 10), (12, 10), (13, 9), (16, 12)))]
    for im, i, j in sorted(put, key=lambda q: q[2]):
        px, py = round(i * T + 12), j * T + 21
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    paste_in(cv, Cv(176, 144).paste(cell("boss_flametiger.png", 0, 0, 176, 144), 0, 0), round(9.5 * T + 12) - 88, 6 * T + 21 - 144 + 2)
    return cv


def battle(back: Cv, boss: bool) -> Cv:
    cv = back.copy()
    who = [("heroes_battle.png", 0, k, 64, 64, px, py) for k, (px, py) in enumerate(((198, 156), (206, 216), (140, 140), (148, 200)))]
    who += [("boss_flametiger.png", 0, 0, 176, 144, 324, 206)] if boss else [(f"mobs_{ID}.png", 0, k, 48, 48, px, py) for k, px, py in ((0, 280, 150), (1, 276, 214), (2, 340, 142), (3, 336, 196))]
    for file, i, j, fw, fh, px, py in sorted(who, key=lambda q: q[6]):
        shade_oval(cv, px, py, 26 if fw < 100 else 100, 8)
        paste_in(cv, Cv(fw, fh).paste(cell(file, i, j, fw, fh), 0, 0), px - fw // 2, py - fh + 3)
    return cv


def gather(out: Path) -> None:
    """마지막 미리보기를 한 장에 모은다"""
    ims = [Image.open(out / f"{n}.png") for n in ("map", "bg", "battle", "battle_king", "props", "tiles")]
    left, right = [ims[0], ims[4], ims[5]], [ims[1], ims[2], ims[3]]
    w = 1440
    big = Image.new("RGB", (w * 2 + 12, max(sum(i.height + 12 for i in left), sum(i.height + 12 for i in right))), (24, 16, 16))
    for x0, col in ((0, left), (w + 12, right)):
        at = 0
        for im in col:
            big.paste(im, (x0, at))
            at += im.height + 12
    big.save(out / "all.png")


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 5, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 6, bg="#58705c")
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
        gather(out)
    kinds = ("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("path", 4)
    want = {f"{ID}_{k}{i}" for k, n in kinds for i in range(n)} | {f"{ID}_edge{i}" for i in range(1, 16)}
    if want != set(ts):
        raise ValueError(f"타일 이름이 규격과 다름 {want ^ set(ts)}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"{ID}_{n}": size for n, size in SIZES.items()}:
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
