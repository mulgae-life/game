"""심마니 골(ginsengvale)의 타일, 소품, 전투 배경을 그린다. 깊은 초록 숲, 붉은 산삼 열매, 반딧불의 금빛.

실행: python3 tools/art/place_ginsengvale.py [미리보기 폴더]
- 출력: public/assets/의 tiles_ginsengvale·props_ginsengvale(png)과 bg_ginsengvale.png, tools/art/sheets/의 json
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

from pix import INK, PAL, SHEETS, Cv, atlas, preview, save
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, foliage, ground_uv, ink, lay, lumps, mesh, paste_in, peaks, rng

ID = "ginsengvale"
LEAF, GRASS, HEAL, ROCK, DIRT = PAL["leaf"], PAL["grass"], PAL["heal"], PAL["rock"], PAL["dirt"]
HAIR, PAPER, IVORY, STEEL, RED = PAL["hair"], PAL["paper"], PAL["ivory"], PAL["steel"], PAL["red"]
BRASS, FIRE, FOX, LACQ = PAL["brass"], PAL["fire"], PAL["fox"], PAL["lacquer"]
WATER, TEAL, PURPLE = PAL["water"], PAL["teal"], PAL["purple"]
GLOW, WHITE = PAL["glow"][0], PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
OAK = [ROCK[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4]]
MOSS = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
SANG = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
STRAW = [DIRT[0], DIRT[2], DIRT[3], PAPER[1], PAPER[2]]
ROOT = [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IVORY[3]]
STONE = [STEEL[0], ROCK[2], IVORY[0], ROCK[4], IVORY[1], IVORY[2]]


# ---------------------------------------------------------------- 함께 쓰는 붓

def rim(m: np.ndarray) -> np.ndarray:
    """덩이를 두르는 한 픽셀"""
    out = np.zeros_like(m)
    out[1:] |= m[:-1]
    out[:-1] |= m[1:]
    out[:, 1:] |= m[:, :-1]
    out[:, :-1] |= m[:, 1:]
    return out & ~m


def over(cv: Cv, one: Cv, edge: str = INK, full: bool = False) -> None:
    """앞에 놓이는 것. 뒤와 겹치는 자리에만 테두리를 넣고, full이면 온 둘레에 넣는다"""
    lay(cv, np.zeros((cv.h, cv.w)), [edge], rim(alpha(one)) & (full | alpha(cv)))
    cv.paste(one, 0, 0)


def within(cv: Cv, x0: int, y0: int, w: int, h: int, draw: Callable[[Cv], None]) -> None:
    """넓은 그림의 한 칸만 떼어 그리고 되붙인다. draw의 좌표는 칸의 왼쪽 위가 0이다"""
    part = Cv(w, h)
    paste_in(part, cv, -x0, -y0)
    draw(part)
    paste_in(cv, part, x0, y0)


def wood(cv: Cv, pts: list[tuple[float, float, float]], ramp: list[str], seed: int, grain: float = 1.0, moss: float = 0.0,
         edge: str | None = INK, mramp: list[str] = MOSS, bend: int = 6, dark: float = 0.0) -> None:
    """굵은 줄기나 뿌리. 껍질의 골이 휜 방향을 따라 흐르고, moss가 크면 위를 보는 면에 이끼가 앉는다"""
    pts = smooth(pts, bend)
    x0, y0 = (max(0, math.floor(min(p[i] - p[2] for p in pts)) - 2) for i in (0, 1))
    x1, y1 = (min(n, math.ceil(max(p[i] + p[2] for p in pts)) + 3) for i, n in ((0, cv.w), (1, cv.h)))
    if x1 <= x0 or y1 <= y0:
        return
    w, h = x1 - x0, y1 - y0
    x, y = mesh(w, h)
    x, y = x + x0, y + y0
    best, light, across, along, up = (np.full(x.shape, 9.0), *(np.zeros(x.shape) for _ in range(4)))
    run = 0.0
    for (ax, ay, ar), (bx, by, br) in zip(pts, pts[1:]):
        vx, vy = bx - ax, by - ay
        ln = max(math.hypot(vx, vy), 1e-3)
        t = np.clip(((x - ax) * vx + (y - ay) * vy) / ln**2, 0, 1)
        ex, ey, rad = x - (ax + vx * t), y - (ay + vy * t), ar + (br - ar) * t
        d = np.hypot(ex, ey) / rad
        near = d < best
        best = np.where(near, d, best)
        light = np.where(near, (ex * 0.85 + ey * 0.5) / rad, light)
        across = np.where(near, (ex * vy - ey * vx) / ln, across)
        along = np.where(near, run + t * ln, along)
        up = np.where(near, -ey / rad, up)
        run += ln
    m = best < 1
    big = max(p[2] for p in pts)
    k = len(ramp)
    # 폭을 따라서는 촘촘하고 길이를 따라서는 긴 골
    q = min(3.4, 1.3 + big * 0.06)
    n = fbm(across + 40 + np.sin(along / 11) * q * 0.7, along + 9, q, q * 6, seed, 2) - 0.5
    lev = k * (0.47 - light * 0.52) + n * grain * 2.6 - dark - (n < -0.17) * grain * 0.9
    one = Cv(w, h)
    lay(one, clean(np.clip(np.floor(lev), 0, k - 1)), ramp, m)
    if moss:
        g = fbm(x, y, 2.0 + big * 0.18, 1.6 + big * 0.12, seed + 7, 3) - 0.5
        where = m & (up * 0.55 + g * 1.7 - light * 0.25 > 1.0 - moss)
        lay(one, clean(np.clip(np.floor(2.4 - light * 1.7 + g * 3.0 - dark), 0, len(mramp) - 1)), mramp, clean(where.astype(float)) > 0)
    if edge:
        part = Cv(w, h).paste(cv.im.crop((x0, y0, x1, y1)), 0, 0)
        lay(cv, np.zeros((h, w)), [edge], rim(alpha(one)) & alpha(part), x0, y0)
    cv.paste(one, x0, y0)


def ball(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: list[str], bias: float = 0.0) -> np.ndarray:
    """왼쪽 위에서 빛을 받는 둥근 덩이"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    m = np.hypot(nx, ny) < 0.999
    lay(cv, np.clip(np.floor((1.02 - np.hypot(nx + 0.36, ny + 0.42) * 0.72 + bias) * len(ramp)), 0, len(ramp) - 1), ramp, m)
    return m


def blade(cv: Cv, x0: float, y0: float, deg: float, ln: float, wid: float, ramp: list[str], edge: str = LEAF[0], full: bool = False) -> None:
    """산삼의 작은 잎 한 장. 잎맥을 사이에 두고 한쪽이 밝다"""
    x, y = mesh(cv.w, cv.h)
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    t, p = ((x - x0) * c + (y - y0) * s) / ln, -(x - x0) * s + (y - y0) * c
    half = wid * np.sin(np.pi * np.clip(t, 0, 1) ** 0.85) + 0.3
    m = (t >= 0) & (t <= 1) & (np.abs(p) <= half)
    lit = np.sign(p) * (s * 0.6 - c * 0.8) > 0
    lev = np.where(lit, 2, 1) - (t < 0.15)
    if wid > 2.2:
        lev = np.where((np.abs(p) < 0.55) & (t < 0.9), 3, lev)
        lev = np.where(~lit & (np.abs(p) > half - 1.1), 0, lev)
    elif wid > 1.2:
        lev = np.where(lit & (t > 0.3) & (t < 0.75), 3, lev)
    one = Cv(cv.w, cv.h)
    lay(one, lev, ramp, m)
    over(cv, one, edge, full)


def palm(cv: Cv, x: float, y: float, size: float, tilt: float = 0.0, ramp: list[str] = SANG, edge: str = LEAF[0], wide: float = 0.24, crown: bool = True) -> None:
    """손바닥처럼 다섯 갈래로 펼친 산삼 잎. 양 끝 잎은 처진다. 열매가 위로 솟는 자리에서는 crown을 꺼 가운데 잎을 뺀다"""
    for deg, q in ((172, 0.72), (8, 0.72), (-142, 0.95), (-38, 0.95), (-90, 1.0))[: 5 if crown else 4]:
        blade(cv, x, y, deg + tilt, size * q, max(0.9, size * wide * (0.8 + q * 0.2)), ramp, edge)


def berry(cv: Cv, x: int, y: int, big: bool = False, edge: str = INK) -> None:
    """붉은 열매 한 알. big이면 3px, 아니면 2px"""
    one = Cv(cv.w, cv.h)
    if big:
        one.rect(x - 1, y - 1, 3, 3, RED[2]).px(x - 1, y - 1, RED[3]).px(x, y - 1, RED[3]).px(x + 1, y + 1, RED[1]).px(x, y + 1, RED[1]).px(x + 1, y, RED[1])
    else:
        one.rect(x, y, 2, 2, RED[2]).px(x, y, RED[3]).px(x + 1, y + 1, RED[1])
    over(cv, one, edge)


def bunch(cv: Cv, x: float, y: float, r: float) -> None:
    """꽃대 끝에 뭉친 열매. 가운데가 가장 나중에 얹힌다"""
    one = Cv(cv.w, cv.h)
    ball(one, x, y, r + 0.7, r * 0.9 + 0.7, [RED[0], RED[0], RED[1], RED[1]])
    n = max(3, round(r * r * 0.9))
    for k in range(n):
        d, a = r * 0.86 * math.sqrt((n - k - 0.5) / n), k * 2.4
        px, py = round(x + math.cos(a) * d), round(y + math.sin(a) * d * 0.9)
        one.rect(px - 1, py - 1, 2, 2, RED[2]).px(px - 1, py - 1, GLOW if k % 3 == 2 else RED[3]).px(px, py, RED[1] if py > y else RED[2])
    over(cv, one)


def firefly(cv: Cv, x: int, y: int, k: int) -> None:
    """반딧불. k는 0(꺼짐)부터 3(가장 밝음)"""
    if k >= 2:
        cv.dots([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], BRASS[3] if k == 3 else BRASS[2])
    if k == 3:
        cv.dots([(x - 2, y), (x + 2, y), (x, y - 2), (x, y + 2)], BRASS[1]).dots([(x - 1, y - 1), (x + 1, y - 1), (x - 1, y + 1), (x + 1, y + 1)], BRASS[2])
    cv.px(x, y, (BRASS[1], BRASS[3], FIRE[4], WHITE)[k])


def mossbed(cv: Cv, cx: float, cy: float, rx: float, ry: float, seed: int, ramp: list[str] = MOSS) -> None:
    """소품이 놓인 이끼 방석"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 2.4, 2, seed, 2) - 0.5
    one = Cv(cv.w, cv.h)
    m = (np.hypot((x - cx) / rx, (y - cy) / ry) + n * 0.25 < 1) & (y < cv.h - 1)
    lay(one, clean(np.clip(np.floor(2.6 - (x - cx) / rx * 0.8 - (y - cy) / ry * 1.3 + n * 2), 0, len(ramp) - 1)), ramp, m)
    over(cv, one)


def boulder(cv: Cv, cx: float, cy: float, rx: float, ry: float, seed: int, moss: float = 0.5, ramp: list[str] = STONE) -> None:
    """이끼가 얹힌 바위. 넓은 면 셋으로 꺾인다"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    n = fbm(x, y, max(2.2, rx * 0.5), max(2, ry * 0.45), seed, 2) - 0.5
    d = (np.abs(nx) ** 2.5 + np.abs(ny) ** 2.5) ** (1 / 2.5) + n * 0.24
    m = d < 1
    lev = np.where(ny + nx * 0.35 < -0.30 + n * 0.5, 4.2, np.where(nx - ny * 0.35 < 0.18 + n * 0.8, 3.0, 1.5)) + n * 1.3 - (ny > 0.72)
    one = Cv(cv.w, cv.h)
    lay(one, clean(np.clip(np.floor(lev), 0, 5), 2), ramp, m)
    if moss:
        lay(one, clean(np.clip(np.floor(3.1 - nx * 1.2 - ny * 0.6 + n * 3), 0, 4)), MOSS, m & (ny < -0.62 + moss + n * 1.5))
    over(cv, one)


def fern(cv: Cv, x: float, y: float, reach: float, rise: float, ramp: tuple[str, str, str], leafy: float = 3.0) -> None:
    """고사리 한 잎"""
    one = Cv(cv.w, cv.h)
    n = max(6, round(math.hypot(reach, rise)))
    pts = [(x + reach * t, y - rise * math.sin(t * 2.3)) for t in np.linspace(0, 1, n)]
    for k in range(n // 5, n):
        ln = leafy * (1 - k / (n - 1)) ** 0.75 + 0.6
        for way in (-1, 1):
            if (k + (way > 0)) % 2:
                one.line([(round(pts[k][0]), round(pts[k][1])), (round(pts[k][0] + math.copysign(ln * 0.55, reach)), round(pts[k][1] + way * ln))], ramp[1] if way < 0 else ramp[0])
    one.dots([(round(a), round(b)) for a, b in pts], ramp[2])
    over(cv, one, LEAF[0])


def frond(cv: Cv, x: float, y: float, reach: float, rise: float, ramp: tuple[str, str, str], leafy: float = 7.0) -> None:
    """가까이에서 본 고사리 한 잎. 작은 잎을 두 픽셀 두께로 띄워 그려 격자처럼 뭉개지지 않는다"""
    one = Cv(cv.w, cv.h)
    at = lambda t: (x + reach * t, y - rise * math.sin(t * 2.3))
    n = max(5, round(math.hypot(reach, rise) / 3))
    for way in (1, -1):
        for k in range(2, n):
            t = k / n
            (px, py), (qx, qy) = at(t), at(t + 0.04)
            ln, vx, vy = leafy * (1 - t) ** 0.6 * min(1, t * 3.4), qx - px, qy - py
            d = math.hypot(vx, vy)
            vx, vy = vx / d, vy / d
            side = way * (1 if reach > 0 else -1)
            ex, ey = px + (vx * 0.55 + vy * side) * ln, py + (vy * 0.55 - vx * side) * ln
            one.line([(round(px), round(py) + 1), (round(ex), round(ey) + 1)], ramp[0]).line([(round(px), round(py)), (round(ex), round(ey))], ramp[1 if way < 0 else 2])
    one.dots([(round(a), round(b)) for a, b in (at(t) for t in np.linspace(0, 1, n * 4))], ramp[2])
    over(cv, one, LEAF[0], True)


# ---------------------------------------------------------------- 타일

def scatter(seed: int, n: int, gap: float, squash: float = 0.7) -> list[tuple[int, int]]:
    """이웃 칸까지 셈해 고르게 흩은 자리"""
    r, out = rng(seed), []
    wrap = lambda d: (d + T // 2) % T - T // 2
    for _ in range(900):
        p = (int(r.integers(0, T)), int(r.integers(0, T)))
        if all(math.hypot(wrap(p[0] - q[0]) * squash, wrap(p[1] - q[1])) >= gap for q in out):
            out.append(p)
        if len(out) == n:
            break
    return out


SOIL, DAMP, TURF, LUSH = ROCK[2], ROCK[1], LEAF[2], LEAF[3]


def floor(var: int, plain: bool = False) -> Cv:
    """검은 부엽토 위에 밝기가 비슷한 이끼 방석이 흩어졌다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, SOIL)
    r = rng(7100, var)

    def run(x: int, y: int, w: int, c: str) -> None:
        for i in range(w):
            cv.px((x + i) % T, y % T, c)

    # 젖은 흙과 부스러진 잎
    for k, (x, y) in enumerate(scatter(7130 + var, 6, 5.6)):
        run(x, y, 2 + k % 3, DAMP if k % 3 else ROCK[3])
        if k % 3 == 1:
            run(x + 1, y + 1, 2, DAMP)
    # 방석은 칸 안에서 끝난다. 이웃 칸으로 넘기면 번호가 다른 칸과 만나 잘린 자리가 보인다
    # 자리와 크기를 번호마다 크게 달리해 점무늬나 줄로 보이지 않게 한다
    r = rng(7120, var)
    beds = (((1, 1, 15, 4), (9, 4, 14, 4), (3, 17, 7, 3), (17, 14, 5, 2)), ((12, 15, 11, 4), (8, 18, 8, 3), (2, 5, 6, 3), (16, 3, 5, 2)), ((1, 11, 17, 4), (8, 14, 14, 4), (12, 2, 8, 3)),
            ((0, 0, 9, 4), (13, 7, 11, 4), (10, 10, 7, 3), (2, 14, 8, 3), (15, 19, 6, 2)), ((7, 6, 16, 4), (2, 9, 13, 5), (14, 20, 8, 3), (2, 1, 5, 2)), ((3, 20, 11, 3), (14, 10, 7, 3), (5, 5, 5, 2)))[var]
    for k, (x, y, w, n) in enumerate(beds):
        for j in range(n):
            t = (j + 0.5) / n * 2 - 1
            b = max(3, round(w * math.sqrt(1 - t * t * 0.8)) - int(r.integers(0, 3)))
            run(x + int(r.integers(0, w - b + 1)), y + j, b, TURF)
        # 볼록한 등에 앉은 빛과 밑의 그늘
        if k % 2:
            run(x + 2 + k % 3, y + 1, 3, LUSH)
        run(x + w // 2, y + n - 1, 3, LEAF[1])
    if not plain:
        # 삭은 참나무 잎
        x, y = scatter(7150 + var, 1, 9)[0]
        a, b = ((DIRT[2], DIRT[1]), (GRASS[4], GRASS[2]))[var % 2]
        run(x, y, 3, a)
        run(x + 1, y + 1, 3, b)
    return cv


def extra(var: int) -> Cv:
    cv = floor(var * 3 + 1, plain=True)
    if var == 0:
        # 떨어진 산삼 열매 세 알과 잎 한 장
        palm(cv, 9, 12, 6.4, -20, SANG)
        for x, y in ((13, 13), (17, 10), (14, 18)):
            cv.rect(x - 1, y + 2, 4, 1, LEAF[0])
            berry(cv, x, y, True, RED[0])
        return cv
    # 호미가 긁고 간 자국 셋과 파헤친 흙
    for x, y in ((4, 8), (9, 6), (14, 5)):
        for j in range(9):
            q = round(math.sin(j / 9 * 1.6) * 3)
            cv.rect(x + q, y + j, 3, 1, ROCK[1]).px(x + q, y + j, ROCK[0]).px(x + q + 2, y + j, DIRT[2])
    for x, y, c in ((6, 18, DIRT[2]), (10, 17, DIRT[1]), (13, 18, DIRT[2]), (16, 16, DIRT[1]), (19, 15, DIRT[2]), (9, 20, DIRT[1])):
        cv.rect(x, y, 2, 2, c).px(x, y, DIRT[3]).rect(x, y + 2, 2, 1, ROCK[1])
    return cv


# 참나무 잎 도장. l 밝은 면, d 그늘
OAKLEAF = [[".l.l.", "lllld", ".lldd", "..d.."], ["l.l..", "llll.", ".lldd", "..d.d"], [".ll.", "lldl", ".ldd"], ["l.l", "lll", ".ld"]]


def stamp(cv: Cv, x: int, y: int, k: int, lit: str, dim: str, wrap: bool = False) -> None:
    for j, row in enumerate(OAKLEAF[k % len(OAKLEAF)]):
        for i, ch in enumerate(row):
            if ch != ".":
                px, py = x + i, y + j
                cv.px(px % cv.w if wrap else px, py % cv.h if wrap else py, lit if ch == "l" else dim)


def wall_top(var: int) -> Cv:
    """위에서 내려다본 짙은 참나무 잎. 넓게 덮이므로 두 단계의 어둠으로만 그린다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, INK)
    for k, (x, y) in enumerate(scatter(7200 + var, 20, 3.9, 0.85)):
        stamp(cv, x, y, k, LEAF[0], WATER[0], True)
    for k, (x, y) in enumerate(scatter(7210 + var, 3, 9, 1)):
        stamp(cv, x, y, k + 1, LEAF[1], LEAF[0], True)
    return cv


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸(24x48). 아름드리 참나무가 어깨를 맞대고 그 사이는 숲의 어둠이다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    r = rng(7310, var)
    cv.rect(0, 0, T, h, INK)
    # 어둠 속의 먼 줄기. 칸의 끝에 걸치므로 모든 번호가 같다
    for ox in (0, T):
        lay(cv, (x - ox < -0.4).astype(float), [ROCK[0], LEAF[0]], (np.abs(x - ox + 0.5) < 1.6))
    # 큰 줄기. 24줄에서 모든 번호의 자리와 굵기가 같고, 그 위는 번호마다 기울거나 갈라져 길게 이어도 울타리로 보이지 않는다
    dn = (0.8, -0.6, 0.4)[var]
    head = ([(6.4, -4, 5.2), (7.8, 8, 6.0), (11, 18, 8.0)], [(12.8, -4, 8.6), (12.6, 8, 8.4), (12, 21, 8.4)], [(17.6, -4, 4.2), (17.2, 6, 4.6), (13.4, 17, 7.4)])[var]
    trunk = Cv(T, h)
    if var == 2:
        wood(trunk, [(3.6, -4, 3.4), (5.6, 7, 4.0), (9.4, 18, 6.4), (11, 24, 6)], OAK, 7322, 1.1, 0.7, bend=4)
    elif var == 0:
        # 부러진 가지
        wood(trunk, [(13, 18, 3.0), (17.4, 13, 2.4), (20, 11, 2.0)], OAK, 7323, 0.8, 0.8, bend=3)
    wood(trunk, head + [(12, 24, 8.4), (12, 27, 8.4), (12 + dn * 0.7, 38, 8.8), (12 + dn, 52, 10.5)], OAK, 7320, 1.1, 0.62, bend=4)
    over(cv, trunk, INK, True)
    # 발치에 뻗은 뿌리
    for k, pts in enumerate(([(6, 34, 2.4), (4, 40, 2.6), (2, 45, 2.2)], [(18, 34, 2.4), (20, 40, 2.6), (22, 45, 2.0)], [(12 + dn, 36, 2.0), (12 + dn * 3, 42, 2.8), (12 + dn * 5, 46, 2.4)])):
        wood(cv, pts, OAK, 7330 + var * 5 + k, 0.9, 0.55)
    if var == 1:
        # 밑동에 올려 지은 심마니의 움막. 작은 창살문에 불이 비친다
        one = Cv(T, h)
        for i in range(4, 20):
            one.rect(i, 9, 1, 13, (DIRT[2], DIRT[1], DIRT[0])[(i > 11) + (i % 4 == 3)])
        # 테두리가 아래 칸으로 넘어가면 움막 없는 번호와 이어질 때 줄이 남는다
        one.rect(4, 9, 1, 13, DIRT[3]).rect(2, 21, 20, 2, DIRT[2]).rect(2, 21, 20, 1, DIRT[3])
        one.rect(7, 11, 9, 10, INK).rect(8, 12, 7, 8, FIRE[3]).rect(9, 14, 4, 4, FIRE[4]).rect(8, 19, 7, 1, FOX[2])
        one.rect(11, 12, 1, 8, DIRT[1]).rect(8, 15, 7, 1, DIRT[1])
        over(cv, one, INK, True)
        one = Cv(T, h)
        for i in range(-10, 11):
            t = abs(i) / 10
            for j in range(round(3 + t**1.4 * 6), round(10 + t * 2.4) + (i % 3 == 0)):
                one.px(12 + i, j, STRAW[max(0, min(4, 3 - (i > 3) - (i > 7) - (j > 8 + t * 2) + ((i * 5 + j * 3) % 7 == 0)))])
        over(cv, one, INK, True)
    elif var == 2:
        # 갈라진 줄기 사이로 늘어진 열매와 옹이
        ball(cv, 13.5, 21, 2.6, 3.4, [ROCK[0], ROCK[1], ROCK[3]])
        ball(cv, 13.9, 21.4, 1.6, 2.3, [INK, INK])
        cv.line([(11, 5), (11, 9)], LEAF[3])
        berry(cv, 11, 10, True)
    else:
        # 줄기를 감고 오른 담쟁이
        for k, (a, b) in enumerate(((13, 21), (9, 19), (5, 16), (4, 12), (8, 10))):
            stamp(cv, a, b, k + 1, LEAF[3], LEAF[1])
        cv.line([(19, 13), (19, 16)], LEAF[3])
        berry(cv, 19, 17, True)
    # 늘어진 잎. 맨 위는 윗면과 같은 어둠이라 숲 지붕과 이어지고, 양 끝 높이는 고정한다
    lip = np.interp(np.arange(T), np.linspace(0, T, 7), [6] + [int(v) for v in r.integers(4, 9, 5)] + [6])
    if var == 1:
        lip = np.minimum(lip, 6)
    crown = np.interp(np.arange(T), np.linspace(0, T, 6), [2] + [int(v) for v in r.integers(0, 4, 4)] + [2])
    for i in range(T):
        t, c = int(round(lip[i])) + (i * 5 + var) % 3 % 2, int(round(crown[i]))
        cv.rect(i, 0, 1, c, INK).rect(i, c, 1, t - c, LEAF[0]).px(i, t, INK)
    for k, a in enumerate((1, 8, 15, 20)):
        stamp(cv, a, int(r.integers(-1, 1)), k + var, LEAF[0], WATER[0])
    for k, a in enumerate((0, 5, 10, 15, 19)):
        stamp(cv, a, int(crown[min(a + 2, T - 1)]) + int(r.integers(0, 2)), k + var, LEAF[2], LEAF[1])
    for k, (a, b) in enumerate(((2, 4), (8, 5), (13, 4), (18, 4))):
        stamp(cv, a, min(b + int(r.integers(0, 2)), 3 if var == 1 else 9), k + 5 + var, LEAF[3], LEAF[1])
    # 바위와 덤불
    if var == 1:
        boulder(cv, 8, 40.5, 7.6, 7, 7350, 0.12)
    foot = np.interp(np.arange(T), np.linspace(0, T, 7), [43] + [int(v) for v in r.integers(41, 46, 5)] + [43])
    for i in range(T):
        b = int(round(foot[i])) + ((i * 5 % 11 < 4) if var == 1 else (i * 7 + var) % 4 % 2)
        cv.px(i, b - 1, INK).rect(i, b, 1, h - b, LEAF[1]).px(i, b, LEAF[3] if (i + var) % 3 else LEAF[2]).px(i, 47, LEAF[1] if (i * 5 + var) % 7 < 4 else ROCK[1])
    if var != 1:
        a = 5 if var == 0 else 18
        for q in (-8, 8, -5, 5):
            fern(cv, a, 46, q * 0.9, 9 - abs(q) * 0.4, (LEAF[1], LEAF[2], LEAF[4]), 2.4)
    if var == 0:
        cv.rect(17, 39, 1, 7, LEAF[3])
        palm(cv, 17, 40, 5, 0, SANG)
        berry(cv, 16, 36, True)
    elif var == 1:
        for q in (-5, 5, -2.5):
            fern(cv, 12, 47, q, 6, (LEAF[1], LEAF[2], LEAF[4]), 1.8)
        for a, b in ((17, 42), (20, 44)):
            berry(cv, a, b)
    top, low = Cv(T, T), Cv(T, T)
    top.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    low.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return top, low


def tiles() -> dict[str, Cv]:
    out = {f"{ID}_top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{ID}_face{i}"], out[f"{ID}_base{i}"] = wall_column(i)
    return out | {f"{ID}_floor{i}": floor(i) for i in range(6)} | {f"{ID}_extra{i}": extra(i) for i in range(2)}


# ---------------------------------------------------------------- 소품

def hut() -> Cv:
    """통나무를 세모로 세우고 나무껍질과 풀을 덮은 심마니의 움막"""
    cv = Cv(52, 48)
    x, y = mesh(52, 48)
    n = fbm(x, y, 2.2, 3, 7401, 2) - 0.5
    # 옆면: 뒤로 물러나는 비탈에 껍질을 층층이 덮었다
    one = Cv(52, 48)
    m = (y >= 7 + (x - 19) * 0.12) & (y <= 44 - (x - 34) * 0.12) & (x - 19 >= (y - 6) * 0.40) & (x <= 39 + (y - 9) * 0.32)
    row = (y - 7 + np.sin(x * 0.9) * 0.8) / 6.2
    lev = 2.7 - (row % 1) * 1.9 + n * 2.0 - (x - 30) * 0.03
    lay(one, clean(np.clip(np.floor(lev), 0, 4)), [ROCK[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]], m)
    lay(one, clean(np.clip(np.floor(2.6 - (y - 8) * 0.05 + n * 4), 0, 4)), MOSS, m & (y < 13 + n * 22 + (x - 30) * 0.2))
    over(cv, one)
    # 앞면의 어둠과 불빛
    one = Cv(52, 48)
    half = (y - 6) * 0.41
    face = (np.abs(x - 18) <= half) & (y >= 6) & (y <= 44)
    lay(one, np.clip(np.floor(4.8 - np.hypot(x - 18, (y - 38) * 0.72) * 0.34), 0, 4), [LACQ[0], FOX[0], FOX[1], FOX[2], FIRE[3]], face)
    # 안의 모닥불과 걸어 둔 솥
    one.rect(18, 20, 1, 10, INK).oval(14, 29, 9, 7, INK).rect(15, 30, 3, 1, STEEL[2]).rect(13, 30, 11, 1, STEEL[1])
    one.rect(16, 39, 5, 3, FIRE[2]).rect(17, 37, 3, 4, FIRE[3]).rect(18, 38, 1, 4, FIRE[4]).rect(13, 42, 11, 2, DIRT[1]).rect(13, 42, 5, 1, DIRT[3])
    over(cv, one)
    # 앞 테두리의 통나무와 덮은 풀
    for side in (-1, 1):
        wood(cv, [(18 - side * 4, 2.4, 1.6), (18 + side * 6, 22, 2.4), (18 + side * 15.4, 43, 2.6)], [ROCK[0], DIRT[0], DIRT[2], DIRT[3], DIRT[4]], 7410 + side, 0.8, bend=3)
    one = Cv(52, 48)
    for k in range(15):
        t = k / 14
        for side in (-1, 1):
            a, b = 18 + side * (1.6 + t * 13.4), 7 + t * 31
            ln = 5 + (k * 5) % 3
            for j in range(ln):
                one.px(round(a + side * j * 0.55), round(b + j), (LEAF[4], LEAF[3], LEAF[2], LEAF[1])[min(3, j // 2 + (side > 0))])
                one.px(round(a + side * j * 0.55) + side, round(b + j), (LEAF[3], LEAF[2], LEAF[1], LEAF[1])[min(3, j // 2 + (side > 0))])
    over(cv, one)
    # 들어가지 말라고 맨 붉은 끈과 열매
    one = Cv(52, 48)
    one.rect(14, 8, 9, 2, RED[2]).rect(14, 8, 3, 1, RED[3]).rect(21, 10, 2, 7, RED[2]).rect(22, 10, 1, 7, RED[1]).rect(18, 10, 2, 5, RED[2])
    over(cv, one)
    mossbed(cv, 6, 45, 5, 2, 7415)
    mossbed(cv, 41, 44.6, 8, 2.6, 7416)
    palm(cv, 44, 42, 6, 0)
    berry(cv, 43, 37, True)
    return ink(cv)


def rootlet(cv: Cv, x: float, y: float, s: float, seed: int) -> None:
    """거꾸로 매단 산삼 한 뿌리. 다리처럼 갈라지고 잔뿌리가 난다"""
    one = Cv(cv.w, cv.h)
    r = rng(seed)
    for side in (-1, 1):
        wood(one, [(x, y + s * 0.5, s * 0.20), (x + side * s * 0.22, y + s * 0.8, s * 0.15), (x + side * s * 0.30, y + s * 1.25, 0.6)], ROOT, seed, 0.3, edge=None, bend=3)
    wood(one, [(x, y, s * 0.14), (x, y + s * 0.3, s * 0.24), (x, y + s * 0.62, s * 0.20)], ROOT, seed + 1, 0.3, edge=None, bend=3)
    for side in (-1, 1):
        one.line([(round(x + side * s * 0.2), round(y + s * 0.4)), (round(x + side * s * 0.42), round(y + s * (0.5 + r.uniform(0, 0.15))))], ROOT[1])
    over(cv, one)


def bundle(cv: Cv, x: int, y: int, ln: int, cols: tuple[str, str, str], wide: float) -> None:
    """거꾸로 매단 풀 한 단. 묶은 자리가 잘록하다"""
    one = Cv(cv.w, cv.h)
    for i in range(-math.ceil(wide), math.ceil(wide) + 1):
        for j in range(ln - abs(i) - (i % 2)):
            q = 0.5 + min(1.0, j / ln * 1.5) * 0.6
            one.px(x + round(i * q), y + j, cols[2 if i < 0 else 1] if (i + j // 3) % 3 else cols[0])
    one.rect(x - 1, y + 2, 3, 1, RED[2])
    over(cv, one)


def herbs() -> Cv:
    """약초를 말리는 시렁. 위에는 채반, 아래 가로대에는 산삼과 풀 묶음"""
    cv = Cv(48, 40)
    pole = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
    for a, b, lean in ((7, 5, -2), (41, 5, 2)):
        wood(cv, [(a, b, 1.5), (a + lean * 0.5, 22, 1.6), (a + lean, 37, 1.8)], pole, 7420 + a, 0.6, bend=2)
    wood(cv, [(2, 13, 1.4), (24, 14, 1.4), (46, 13, 1.4)], pole, 7424, 0.5, bend=3)
    # 채반 둘
    for a, w, stuff in ((14, 9, (RED[2], RED[3], RED[1])), (33, 9, (PAPER[3], IVORY[3], PAPER[1]))):
        one = Cv(48, 40)
        one.oval(a - w, 7, w * 2 + 1, 6, DIRT[2]).oval(a - w, 6, w * 2 + 1, 6, DIRT[4]).oval(a - w + 1, 7, w * 2 - 1, 4, DIRT[1])
        r = rng(7430 + a)
        for _ in range(15):
            t = r.uniform(0, 2 * math.pi)
            d = math.sqrt(r.random()) * 0.8
            px, py = round(a + math.cos(t) * d * w), round(7.4 + math.sin(t) * d * 2)
            one.rect(px - 1, py - 1, 2, 2, stuff[0]).px(px - 1, py - 1, stuff[1]).px(px, py, stuff[2])
        over(cv, one)
    bundle(cv, 11, 15, 15, (LEAF[1], LEAF[2], LEAF[4]), 3.2)
    rootlet(cv, 19, 17, 11, 7440)
    bundle(cv, 26, 15, 13, (PURPLE[1], PURPLE[2], PURPLE[3]), 2.6)
    rootlet(cv, 32, 17, 11, 7445)
    bundle(cv, 38, 15, 14, (GRASS[2], GRASS[4], PAPER[1]), 2.6)
    mossbed(cv, 6, 37, 5, 2, 7450)
    mossbed(cv, 42, 37, 5, 2, 7451)
    return ink(cv)


def basket(cv: Cv, cx: float, top: float, rx: float, ht: float, lean: float = 0.0) -> None:
    """새끼로 엮은 망태. 마름모 짜임과 도톰한 아가리, 그 위로 산삼 머리가 수북이 올라온다"""
    x, y = mesh(cv.w, cv.h)
    one = Cv(cv.w, cv.h)
    t = (y - top) / ht
    c = cx + lean * t
    s = (x - c) / (rx * (0.92 + 0.22 * np.sin(np.clip(t, 0, 1) * 2.7)))
    m = (np.abs(s) <= 1) & (t >= 0) & (t <= 1 - 0.18 * s**2)
    u = np.arcsin(np.clip(s, -1, 1)) * rx
    weave = ((np.floor((u + y) / 2) % 3 == 0) | (np.floor((u - y) / 2) % 3 == 0))
    lay(one, np.clip(np.floor(3.3 - s * 1.5 - weave * 1.2 - (t > 0.85)), 0, 4), STRAW, m)
    over(cv, one)
    one = Cv(cv.w, cv.h)
    one.oval(round(cx - rx), round(top - 2.4), round(rx * 2) + 1, 6, STRAW[3]).oval(round(cx - rx) + 1, round(top - 1.4), round(rx * 2) - 1, 4, INK)
    one.rect(round(cx - rx) + 2, round(top - 2.4), round(rx), 1, STRAW[4])
    over(cv, one)
    for a, b, q in ((-0.42, -1.2, 0.30), (0.46, -1.0, 0.30), (0.02, -0.4, 0.34)):
        one = Cv(cv.w, cv.h)
        ball(one, cx + a * rx, top + b, q * rx, q * rx * 1.35, ROOT[1:])
        one.rect(round(cx + a * rx) - 1, round(top + b), 3, 1, ROOT[0])
        over(cv, one)
    # 산삼 앞을 가리는 아가리의 앞쪽 테
    one = Cv(cv.w, cv.h)
    lay(one, np.clip(np.floor((x - cx) / rx * 1.2 + 1), 0, 1), [STRAW[4], STRAW[3]], (np.abs(np.hypot((x - cx) / rx, (y - top - 0.4) / 3.2) - 0.92) < 0.2) & (y > top + 0.6))
    over(cv, one)


def homi(cv: Cv, x: float, y: float, deg: float, s: float = 1.0) -> None:
    """호미. x, y는 자루의 끝이고 deg는 자루가 뻗는 방향이다"""
    c, d = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    at = lambda a, b: (x + (a * c - b * d) * s, y + (a * d + b * c) * s)
    one = Cv(cv.w, cv.h)
    (ax, ay), (bx, by) = at(0, 0), at(9, 0)
    wood(one, [(ax, ay, 1.7 * s), (bx, by, 1.4 * s)], [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]], 7460, 0.4, edge=None, bend=2)
    neck = [tuple(round(v) for v in at(*p)) for p in ((9, 0), (14, 0), (16.5, 2))]
    one.line(neck, STEEL[2], 2 if s > 0.8 else 1)
    one.poly([tuple(round(v) for v in at(*p)) for p in ((15, 1), (19, 2), (17.5, 7), (13, 12), (13.5, 6))], STEEL[3])
    one.line([tuple(round(v) for v in at(*p)) for p in ((19, 2), (17.5, 7), (13, 12))], STEEL[4]).line([tuple(round(v) for v in at(*p)) for p in ((15, 1), (13.5, 6), (13, 11))], STEEL[1])
    over(cv, one)


def hoe() -> Cv:
    """급히 달아나며 버린 호미와 망태"""
    cv = Cv(34, 28)
    # 망태에서 삐져나온 산삼
    cv.rect(23, 6, 1, 7, LEAF[3])
    palm(cv, 23, 8, 7.4, 6, [LEAF[2], LEAF[3], LEAF[4], HEAL[2]])
    berry(cv, 23, 2, True)
    basket(cv, 22.5, 12, 8.6, 14, 0.5)
    # 멜빵
    one = Cv(34, 28)
    one.line([(30, 14), (32, 19), (30, 24), (25, 25)], STRAW[4], 1).line([(30, 15), (31, 19), (29, 23)], STRAW[2], 1)
    over(cv, one)
    homi(cv, 17, 25, -138, 0.95)
    mossbed(cv, 9, 25.6, 6.4, 1.6, 7472)
    mossbed(cv, 25, 25.8, 6, 1.4, 7473)
    return ink(cv)


# 반딧불 자리와 세 장의 밝기
FLIES = [(8, 9, (3, 1, 2)), (20, 6, (1, 3, 1)), (24, 15, (2, 1, 3)), (13, 16, (1, 2, 3)), (6, 20, (2, 3, 1)), (18, 21, (3, 2, 1)), (15, 4, (1, 1, 2))]


def glow(k: int) -> Cv:
    """반딧불이 앉은 덤불. 불빛 둘레의 잎이 함께 밝아진다"""
    cv = Cv(30, 30)
    x, y = mesh(30, 30)
    bush = Cv(30, 30)
    foliage(bush, [(15, 18, 12, 9, -0.16), (8, 19, 6.4, 7, -0.04), (22, 18, 6.6, 8, -0.12), (15, 11, 8, 7, 0.06), (14, 21, 7, 5, -0.04)], [LEAF[0], LEAF[1], LEAF[1], LEAF[2], LEAF[3]], 7480, 0.34, flat=0.86)
    warm = np.zeros((30, 30))
    for a, b, lit in FLIES:
        warm = np.maximum(warm, (0, 2.6, 4.4, 6.4)[lit[k]] - np.hypot(x - a, y - b))
    m = alpha(bush)
    n = fbm(x, y, 1.7, 1.5, 7481, 1)
    lay(bush, np.floor(np.clip(warm * 0.75 + n * 1.8 - 0.9, 0, 3)), [LEAF[2], LEAF[3], LEAF[4], BRASS[2]], m & (warm > 0.8) & (n > 0.34))
    over(cv, bush)
    for a, b in ((11, 23), (21, 24), (25, 21)):
        berry(cv, a, b)
    mossbed(cv, 15, 27, 11, 1.8, 7482)
    ink(cv)
    for a, b, lit in FLIES:
        firefly(cv, a, b, lit[k])
    # 덤불 위로 날아오른 한 마리는 장마다 자리가 다르다
    firefly(cv, (25, 26, 4)[k], (6, 4, 4)[k], (1, 2, 1)[k])
    return cv


def altar() -> Cv:
    """산신에게 올린 떡과 술상. 너럭바위에 소반을 놓고 촛불을 켰다"""
    cv = Cv(40, 36)
    boulder(cv, 19.5, 29.6, 18, 5.6, 7490, -0.1)
    # 소반
    one = Cv(40, 36)
    for a in (8, 28):
        one.poly([(a, 21), (a + 3, 21), (a + 4 if a > 20 else a + 1, 29), (a + 1 if a > 20 else a - 2, 29)], LACQ[2]).line([(a, 21), (a + 1 if a > 20 else a - 2, 28)], LACQ[3])
    one.rect(4, 18, 32, 3, LACQ[2]).rect(4, 18, 32, 1, LACQ[4]).rect(5, 20, 30, 1, LACQ[0]).rect(4, 17, 32, 1, LACQ[3])
    over(cv, one)
    # 켜켜이 쌓은 팥시루떡
    one = Cv(40, 36)
    one.rect(13, 14, 14, 3, IVORY[2]).rect(13, 14, 14, 1, IVORY[3]).rect(15, 16, 10, 1, IVORY[0])
    for j, w in enumerate((12, 12, 10)):
        a, b = 20 - w // 2, 11 - j * 4
        one.rect(a, b, w, 3, IVORY[3]).rect(a + w - 3, b, 3, 3, IVORY[2]).rect(a, b - 1, w, 1, LACQ[2])
        one.dots([(a + i, b - 1) for i in range(1, w, 3)], LACQ[4])
    berry(one, 20, 0, True)
    over(cv, one)
    # 술병과 잔, 산삼 한 뿌리
    one = Cv(40, 36)
    ball(one, 8.5, 13.4, 3.6, 4.2, [TEAL[0], TEAL[1], TEAL[2], TEAL[3]])
    one.rect(7, 5, 3, 5, TEAL[2]).rect(7, 5, 1, 5, TEAL[3]).rect(6, 5, 5, 1, TEAL[3]).rect(7, 4, 3, 1, RED[2])
    over(cv, one)
    # 초
    one = Cv(40, 36)
    one.rect(30, 9, 3, 8, IVORY[3]).rect(32, 9, 1, 8, IVORY[1]).rect(29, 16, 5, 1, BRASS[2]).rect(31, 5, 1, 3, FIRE[3]).px(31, 4, FIRE[2]).px(31, 7, WHITE).px(30, 7, FIRE[2]).px(32, 7, FIRE[2]).px(31, 8, HAIR[1])
    over(cv, one)
    mossbed(cv, 5, 32.4, 4.6, 1.8, 7495)
    mossbed(cv, 34, 32.6, 5, 1.8, 7496)
    return ink(cv)


def mark() -> Cv:
    """먼저 본 사람이 붉은 끈을 매어 둔 어린 산삼. 돌을 둘러 몹(산삼 잎)과 헷갈리지 않게 한다"""
    cv = Cv(24, 28)
    one = Cv(24, 28)
    one.rect(11, 10, 2, 14, LEAF[3]).rect(11, 10, 1, 14, LEAF[4])
    over(cv, one)
    palm(cv, 11.5, 11, 10, 0, [LEAF[2], LEAF[3], LEAF[4], HEAL[2]], wide=0.2)
    berry(cv, 10, 5, True)
    berry(cv, 13, 5, True)
    berry(cv, 11, 2, True)
    # 금줄처럼 두 말뚝에 건 붉은 끈
    for a in (3, 20):
        one = Cv(24, 28)
        one.rect(a - 1, 12, 2, 13, DIRT[3]).rect(a, 12, 1, 13, DIRT[1]).px(a - 1, 12, DIRT[5])
        over(cv, one)
    one = Cv(24, 28)
    for i in range(3, 21):
        one.px(i, round(15 + (1 - ((i - 11.5) / 8.5) ** 2) * 3), RED[2] if i % 3 else RED[3])
    one.rect(9, 17, 2, 2, RED[3]).rect(13, 17, 2, 2, RED[2]).rect(11, 17, 2, 2, BRASS[3]).rect(10, 19, 1, 4, RED[2]).rect(13, 19, 1, 3, RED[1])
    for a in (6, 17):
        one.rect(a, 17, 2, 3, IVORY[3]).px(a + 1, 19, IVORY[1])
    over(cv, one)
    for k, (a, b, w) in enumerate(((5, 25, 4), (18.6, 25, 4), (11.6, 25.6, 4))):
        boulder(cv, a, b, w, 2.6, 7500 + k, 0.35)
    return ink(cv)


# 왕의 몸이 너비 95, 키 110이라 양옆과 위로 비어져 나오는 크기로 잡는다
SEAT = (160, 138)


def seat() -> Cv:
    """천 년 묵은 뿌리가 둥글게 감싼 잠자리. 붉은 열매를 꿰어 발을 치고 흙 이불을 깔았다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    n = fbm(x, y, 7, 5, 7601, 3) - 0.5
    # 뿌리 안쪽의 흙벽
    d = np.hypot((x - 80) / 56, (y - 82) / 60)
    lay(cv, clean(np.clip(np.floor(3.3 - d * 2.6 + n * 2.4 + (y - 68) / 60), 0, 3), 2), [INK, ROCK[0], LACQ[0], DIRT[0]], (d < 1) & (y < 128))
    r = rng(7602)
    # 흙벽에 드리운 잔뿌리
    for k in range(13):
        a = 36 + k * 7 + r.uniform(-2, 2)
        wood(cv, [(a, 28, 1.5), (a + r.uniform(-4, 4), 48, 1.0), (a + r.uniform(-6, 6), r.uniform(58, 84), 0.6)], [ROCK[1], ROCK[2], ROCK[3]], 7610 + k, 0.4, edge=None, bend=3)
    # 붉은 열매 발. 양옆은 길고 가운데는 짧게 걷혔다
    for k in range(17):
        a = 32 + k * 6
        bow = abs(k - 8) / 8
        end = 46 + bow**1.4 * 54 + (k % 2) * 4
        b, i = 32.0, 0
        while b < end:
            px = round(a + math.sin(b / 16 + k) * 0.8)
            cv.rect(px, round(b) - 3, 1, 3, BRASS[1])
            if i % 4 == 3:
                cv.rect(px - 1, round(b), 3, 2, BRASS[2]).px(px - 1, round(b), BRASS[3])
            else:
                cv.rect(px - 1, round(b), 3, 3, RED[2]).px(px - 1, round(b), RED[3]).px(px + 1, round(b) + 2, RED[0]).px(px, round(b) + 2, RED[1]).px(px + 1, round(b) + 1, RED[1])
            b, i = b + 5, i + 1
        px = round(a + math.sin(b / 16 + k) * 0.8)
        blade(cv, px, b - 3, 90, 7, 1.8, SANG)
    # 감싸는 뿌리. 뒤에서 앞으로. 바깥으로 삐친 가지가 매끈한 반원을 깬다
    for k, (pts, dk, mo) in enumerate((
            ([(30, 40, 5), (16, 28, 3.6), (9, 17, 2.2)], 0.4, 0.5), ([(134, 46, 5), (147, 34, 3.4), (151, 22, 2)], 0.7, 0.4), ([(18, 78, 4), (8, 72, 3), (4, 63, 1.6)], 0.4, 0.5),
            ([(56, 38, 7), (36, 52, 6), (22, 74, 5), (17, 98, 5), (12, 124, 3)], 0.8, 0.4), ([(104, 38, 7), (126, 54, 6), (138, 76, 5), (144, 100, 5), (148, 124, 3)], 0.8, 0.4),
            ([(84, 25, 12), (54, 24, 12), (30, 41, 11), (19, 70, 10), (24, 102, 11), (17, 133, 14)], 0.0, 0.72), ([(76, 25, 12), (106, 23, 11), (130, 40, 12), (141, 72, 10), (135, 104, 12), (143, 133, 14)], 0.25, 0.72),
            ([(68, 20, 7), (46, 32, 5.5), (34, 56, 5), (33, 86, 5), (39, 112, 5), (34, 132, 6)], 0.0, 0.72), ([(92, 20, 7), (114, 33, 5.5), (126, 58, 5), (126, 86, 4.5), (121, 112, 5), (128, 132, 6)], 0.25, 0.72),
            ([(58, 33, 5), (70, 27, 6.4), (88, 28, 7), (102, 34, 5)], 0.0, 0.72))):
        wood(cv, pts, OAK, 7630 + k, 1.2, mo, dark=dk, bend=8)
    # 뿌리의 옹이
    for a, b in ((18, 78), (143, 82), (28, 110)):
        ball(cv, a, b, 3.2, 4.2, [ROCK[0], ROCK[1], ROCK[2]])
        ball(cv, a + 0.6, b + 0.6, 1.9, 2.7, [INK, INK])
    # 흙 이불: 두툼한 흙을 이끼로 단을 대고 조각보처럼 누볐다
    one = Cv(w, h)
    top = 106 + ((x - 80) / 50) ** 2 * 9 + np.sin(x / 9) * 1.1
    m = (np.abs(x - 80) <= 53) & (y >= top) & (y <= 134 - ((x - 80) / 53) ** 4 * 5)
    lev = 3.2 - (y - top) / 26 * 2.2 - (x - 80) / 60 * 0.9 + n * 2.2
    lay(one, clean(np.clip(np.floor(lev), 0, 4), 2), [DIRT[0], DIRT[1], DIRT[1], DIRT[2], DIRT[3]], m)
    q = (x - 80) / (1 + (np.maximum(y, 96) - 106) / 90)
    seam = m & ((np.abs(q % 17 - 8.5) < 0.6) | (np.abs((y - top) % 10 - 9.4) < 0.6)) & ((x + y) % 3 != 0)
    lay(one, x * 0, [PAPER[1]], seam & (y > top + 5))
    lay(one, clean(np.clip(np.floor(3.9 - (y - top) * 0.55 - (x - 80) / 60 + n * 2), 0, 4)), MOSS, m & (y < top + 5.4 + n * 3))
    over(cv, one)
    # 머리맡에 세운 산삼 잎
    for a in range(50, 114, 9):
        blade(cv, a, 110, -90 + (a - 80) * 0.9, 9, 2.6, SANG)
    # 꼭대기와 가지 끝의 산삼 잎과 열매
    lit = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
    for a, b, s, t in ((52, 19, 12, -16), (108, 18, 12, 16), (80, 20, 17, 0), (9, 17, 8, -12), (151, 22, 8, 12), (5, 63, 5, 0)):
        palm(cv, a, b, s, t, lit, wide=0.24, crown=s < 10)
    for a, b, q in ((80, 10, 4.4), (52, 12, 3), (108, 11, 3)):
        bunch(cv, a, b, q)
    for a, b in ((9, 14), (151, 19)):
        berry(cv, a, b, True)
    # 심마니들이 버리고 간 것
    palm(cv, 137, 107, 8, -10, lit)
    basket(cv, 141, 113, 9, 18, 1)
    homi(cv, 10, 132, -70, 1.1)
    homi(cv, 34, 131, -34, 0.9)
    for k, (a, q) in enumerate(((16, 13), (144, 13), (62, 14), (102, 15))):
        mossbed(cv, a, 134, q, 3, 7660 + k)
    for a, b in ((50, 131), (54, 133), (110, 132)):
        berry(cv, a, b, True)
    ink(cv)
    for a, b, k in ((34, 34, 3), (129, 34, 2), (13, 56, 2), (148, 60, 3), (42, 68, 2), (119, 72, 3), (68, 32, 1), (94, 34, 2)):
        firefly(cv, a, b, k)
    return cv


def props() -> dict[str, Cv]:
    out = {"hut": hut(), "herbs": herbs(), "hoe": hoe(), "altar": altar(), "mark": mark(), "seat": seat()} | {f"glow{k}": glow(k) for k in range(3)}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

SEAM = 104
MOON = (112, 38)
HOLLOW = (250, 86)


def sky(cv: Cv) -> None:
    """달무리가 번진 청록 밤하늘과 금빛 달"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 60, 7, 7701, 3) - 0.5
    d = np.hypot(x - MOON[0], (y - MOON[1]) * 1.25)
    lay(cv, clean(np.clip(np.floor(4.6 - d / 34 + n * 2.6), 0, 4), 2), [WATER[0], WATER[1], WATER[1], WATER[2], WATER[3]])
    d = np.hypot(x - MOON[0], y - MOON[1])
    lay(cv, x * 0, [WATER[4]], d < 21 + n * 3)
    lay(cv, np.clip(np.floor(2.0 - (x - MOON[0] + y - MOON[1]) / 26), 0, 2), [PAPER[3], FIRE[4], FIRE[4]], d < 18.5)
    n = fbm(x, y, 9, 6, 7706, 2)
    lay(cv, x * 0, [BRASS[3]], (d < 16) & (clean((n > 0.58).astype(float), 2) > 0))
    r = rng(7703)
    for _ in range(90):
        px, py = int(r.integers(4, BW - 4)), int(r.integers(8, 52))
        if math.hypot(px - MOON[0], py - MOON[1]) > 40:
            cv.px(px, py, WATER[4] if r.random() < 0.5 else WATER[3])


def mist(cv: Cv, y0: float, seed: int, cols: list[str], thick: float) -> None:
    """골짜기에 누운 안개 띠"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 34, 5, seed, 3) - 0.5
    lev = 1 - np.abs(y - y0 - n * 12) / thick + n * 1.2
    lay(cv, clean((lev > 0.55).astype(float), 2), cols, clean((lev > 0.1).astype(float), 2) > 0)


def torches(cv: Cv, pts: list[tuple[int, int]], gap: tuple[float, float]) -> None:
    """산길을 따라 오르는 심마니들의 횃불 줄. pts는 가까운 쪽부터이고 멀수록 촘촘하고 작다"""
    for q in (0, 1):
        cv.line([(a, b + q) for a, b in pts], WATER[2 - q], 1)
    total = sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))
    at, run, k = [], 0.0, 0
    while run < total:
        left = run
        for p, q in zip(pts, pts[1:]):
            ln = math.dist(p, q)
            if left <= ln:
                at.append((round(p[0] + (q[0] - p[0]) * left / ln), round(p[1] + (q[1] - p[1]) * left / ln), run / total))
                break
            left -= ln
        run += gap[0] + (gap[1] - gap[0]) * run / total + (k % 3 - 1)
        k += 1
    for a, b, t in reversed(at):
        if t < 0.6:
            cv.dots([(a - 1, b - 2), (a + 2, b - 2), (a, b - 4), (a + 1, b), (a, b)], FOX[0]).rect(a, b, 1, 3, INK).rect(a, b - 3, 2, 3, FIRE[2]).rect(a, b - 2, 2, 1, FIRE[4]).px(a + 1, b, FIRE[1])
        else:
            cv.px(a, b - 2, FIRE[2]).px(a, b - 1, FIRE[3]).px(a, b, INK)


def woods(cv: Cv, y0: float, size: float, ramp: list[str], seed: int, step: int, keep: Callable[[float], bool] = lambda a: True) -> None:
    r, blobs = rng(seed), []
    for bx in range(-6, BW + 10, step):
        s = size * r.uniform(0.7, 1.3)
        a = bx + r.uniform(-4, 4)
        if keep(a):
            blobs.append((a, y0 + r.uniform(-6, 4), s, s * r.uniform(0.85, 1.15), r.uniform(-0.14, 0.05)))
    foliage(cv, sorted(blobs, key=lambda b: b[1]), ramp, seed)


def eyes(cv: Cv, x: int, y: int, c: str = BRASS[3], wide: int = 4, tall: int = 2) -> None:
    """잎 사이로 숨어 보는 눈 한 쌍"""
    cv.oval(x - 3, y - 2, wide + 8, tall + 4, INK)
    for a in (x, x + wide):
        cv.rect(a, y, 2, tall, c).px(a + 1, y + tall - 1, INK)


def cottage(cv: Cv, x0: int, y0: int) -> None:
    """비탈에 선 심마니의 움막. x0, y0은 바닥의 왼쪽 끝"""
    one = Cv(BW, BH)
    x, y = mesh(BW, BH)
    one.rect(x0, y0 - 17, 40, 18, DIRT[1])
    for i in range(0, 40, 4):
        one.rect(x0 + i, y0 - 17, 3, 18, DIRT[2] if i < 20 else DIRT[1]).rect(x0 + i, y0 - 17, 1, 18, DIRT[3] if i < 20 else DIRT[2])
    one.rect(x0 + 5, y0 - 14, 12, 15, DIRT[0]).rect(x0 + 6, y0 - 13, 10, 13, FIRE[3]).rect(x0 + 8, y0 - 10, 5, 7, FIRE[4])
    for a in (9, 12):
        one.rect(x0 + a, y0 - 13, 1, 13, DIRT[1])
    one.rect(x0 + 6, y0 - 8, 10, 1, DIRT[1])
    one.rect(x0 + 23, y0 - 13, 11, 8, DIRT[0]).rect(x0 + 24, y0 - 12, 9, 6, FOX[2]).rect(x0 + 28, y0 - 12, 1, 6, DIRT[0]).rect(x0 + 24, y0 - 9, 9, 1, DIRT[0])
    u = (x - x0 - 19.5) / 28
    top, low = y0 - 33 + 14 * np.abs(u) ** 1.9, y0 - 16 + 3 * np.abs(u) ** 3 + (x % 3 == 0)
    n = fbm(x + np.sign(u) * y * 0.8, y, 1.8, 8, 7711, 2) - 0.5
    m = (np.abs(u) <= 1) & (y >= top) & (y <= low)
    lay(one, clean(np.clip(np.floor(3.2 - u * 1.3 - (y - top) / 14 * 1.6 + n * 2.4), 0, 4)), STRAW, m)
    lay(one, clean(np.clip(np.floor(2.6 - u + n * 3), 0, 3)), MOSS[1:], m & (n + (top - y) / 26 > -0.02))
    lay(one, x * 0, [DIRT[0]], m & (y > low - 1))
    over(cv, one, INK, True)
    # 처마에 매단 산삼 묶음
    for a in (2, 19, 36):
        cv.rect(x0 + a, y0 - 15, 1, 2, RED[2]).rect(x0 + a - 1, y0 - 13, 3, 4, PAPER[3]).px(x0 + a + 1, y0 - 12, PAPER[1]).px(x0 + a - 1, y0 - 9, PAPER[2]).px(x0 + a + 1, y0 - 8, PAPER[1])


def elder(cv: Cv) -> None:
    """천 년 묵은 나무. 들린 뿌리 밑의 굴에 산삼이 숨어 잎과 눈만 내놓았다"""
    cx, cy = HOLLOW
    one = Cv(BW, 128)
    bark = [ROCK[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4]]
    # 줄기는 위로 뻗어 잎 지붕 속으로 사라진다
    wood(one, [(cx + 4, -20, 36), (cx + 2, 20, 34), (cx, 44, 38), (cx, 60, 46)], bark, 7720, 1.5, 0.45, bend=6)
    # 뒤쪽 뿌리와 앞쪽 뿌리
    for k, (pts, dk) in enumerate((
            ([(cx - 34, 56, 14), (cx - 62, 70, 10), (cx - 84, 90, 8), (cx - 112, 106, 4)], 0.5), ([(cx + 34, 56, 14), (cx + 64, 72, 10), (cx + 88, 90, 8), (cx + 118, 106, 4)], 0.8),
            ([(cx - 17, -14, 14), (cx - 21, 30, 14), (cx - 37, 58, 13), (cx - 44, 84, 12), (cx - 60, 108, 9), (cx - 78, 114, 4)], 0.0), ([(cx + 21, -14, 13), (cx + 22, 30, 13), (cx + 38, 58, 13), (cx + 46, 84, 12), (cx + 62, 108, 9), (cx + 82, 114, 4)], 0.3))):
        wood(one, pts, bark, 7730 + k, 1.4, 0.62, bend=7, dark=dk)
    # 뿌리 밑의 굴
    x, y = mesh(BW, 128)
    n = fbm(x, y, 7, 6, 7740, 2) - 0.5
    hole = np.where(y < cy - 4, np.hypot((x - cx) / 33, (y - cy + 4) / 27), np.abs(x - cx) / (33 + (y - cy + 4) * 0.10)) + n * 0.10
    lay(one, x * 0, [ROCK[0]], (hole < 1.10) & (y < 108))
    lay(one, clean(np.clip(np.floor(3.5 - np.hypot((x - cx) / 13, (y - cy - 10) / 11) + n * 1.3), 0, 3), 2), [INK, LACQ[0], FOX[0], FOX[1]], (hole < 1) & (y < 108))
    wood(one, [(cx - 36, 74, 5), (cx - 22, 57, 5.4), (cx, 52, 6), (cx + 22, 57, 5.4), (cx + 36, 74, 5)], bark, 7736, 1.1, 0.72)
    # 굴 앞에 친 열매 발
    for k, a in enumerate(range(cx - 29, cx + 30, 5)):
        end = 62 + round((abs(a - cx) / 29) ** 1.5 * 24) + k % 2 * 3
        for b in range(59, end, 4):
            one.rect(a, b - 1, 1, 4, BRASS[1]).rect(a, b, 2, 2, RED[2]).px(a, b, RED[3]).px(a + 1, b + 1, RED[1])
    lay(cv, np.zeros((128, BW)), [LEAF[0]], rim(alpha(one)))
    cv.paste(one, 0, 0)

    def hider(p: Cv) -> None:
        # 흙무더기 위로 이마와 눈만 내놓은 왕. 앞에 선 왕과 둘로 보이지 않게 그늘에 묻는다
        ball(p, 36, 47, 14, 17, [LACQ[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]], -0.12)
        for j, q in ((33, 7), (36, 12)):
            p.rect(37 - q // 2, j, q, 1, DIRT[0])
        for a in (27, 39):
            p.rect(a - 1, 41, 8, 6, INK).rect(a, 42, 6, 4, FIRE[3]).rect(a, 42, 6, 1, FIRE[4]).rect(a + 1, 42, 2, 4, INK)
        p.line([(25, 38), (33, 41)], INK, 2).line([(39, 41), (47, 38)], INK, 2)
        # 흙무더기
        px, py = mesh(p.w, p.h)
        mound = py > 50 + ((px - 36) / 17) ** 2 * 4 + np.sin(px / 3.1) * 0.9
        one = Cv(p.w, p.h)
        g = fbm(px, py, 4, 2, 7745, 2) - 0.5
        lay(one, clean(np.clip(np.floor(3.4 - (py - 50) / 9 * 2 + g * 3), 0, 3)), [DIRT[0], DIRT[1], DIRT[2], DIRT[3]], mound & (py < 60) & (np.abs(px - 36) < 32))
        over(p, one)
        p.rect(35, 22, 3, 10, LEAF[3]).rect(35, 22, 1, 10, LEAF[4])
        palm(p, 36, 27, 22, 0, SANG, INK, 0.27, False)
        bunch(p, 36, 17, 5)

    within(cv, cx - 36, 49, 73, 60, hider)
    # 붉은 끈을 두른 줄기
    band = Cv(BW, 128)
    for i in range(-36, 38):
        b = 34 + (1 - (i / 37) ** 2) * 6
        band.rect(cx + 1 + i, round(b), 1, 3, PAPER[2] if (i // 3) % 2 else PAPER[0]).px(cx + 1 + i, round(b) + 3, DIRT[1])
    for k, i in enumerate(range(-30, 34, 12)):
        b = round(38 + (1 - (i / 37) ** 2) * 6)
        c = (RED[2], RED[3], RED[1]) if k % 2 else (IVORY[3], WHITE, IVORY[1])
        band.rect(cx + i, b, 4, 9, c[0]).rect(cx + i, b, 1, 9, c[1]).rect(cx + i + 3, b, 1, 9, c[2]).rect(cx + i + 1, b + 9, 3, 1, c[0])
    lay(cv, np.zeros((128, BW)), [ROCK[0]], rim(alpha(band)))
    cv.paste(band, 0, 0)


def ground(cv: Cv) -> None:
    """이끼와 부엽토의 숲 바닥. 가운데는 밝기가 같은 두 빛깔만 쓴다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    side = np.clip(np.hypot((x - 240) / 250, (y - 168) / 100), 0, 1.4)
    seam = SEAM - 1 + np.round(fbm(x, x * 0, 6, 9, 7801, 2) * 3)
    n = fbm(u, v, 26, 5, 7802, 3) - 0.5
    soil = fbm(u, v, 30, 2.6, 7803, 3) + 0.05 - np.clip(side - 0.55, 0, 1) * 0.10
    lev = 2.6 + n * (0.4 + side * 1.4) - np.clip(side - 0.82, 0, 1) * 0.6
    lev = np.where(y < seam + 2, lev - 1, lev)
    lev = clean(np.clip(np.floor(lev), 0, 3), 3)
    where = y >= seam
    lay(cv, lev, [LEAF[0], LEAF[1], TURF, LEAF[2]], where)
    lay(cv, lev, [ROCK[0], ROCK[1], SOIL, SOIL], where & (clean((soil > 0.53).astype(float), 2) > 0))
    # 달빛이 이끼에 앉은 자리
    lit = fbm(u, v, 17, 1.5, 7804, 2) + np.clip(1 - np.hypot((x - 130) / 150, (y - 128) / 40), 0, 1) * 0.16
    lay(cv, x * 0, [LUSH], where & (soil <= 0.51) & (lev >= 2) & (clean((lit > 0.70).astype(float), 2) > 0))
    # 굴에서 새어 나온 불빛
    warm = np.clip(1 - np.hypot((x - HOLLOW[0]) / 62, (y - 106) / 13), 0, 1) + (lit - 0.5) * 0.5
    lay(cv, clean((warm > 0.62).astype(float), 1), [DIRT[1], DIRT[2]], where & (clean((warm > 0.36).astype(float), 2) > 0))
    r = rng(7810)
    for k in range(300):
        px, py = int(r.integers(2, BW - 8)), int(r.integers(109, BH - 4))
        mid = 70 < px < 410 and py > 112
        if mid and r.random() < 0.68:
            continue
        w = 2 + int((py - 70) / 50 + r.random())
        if soil[py, px] > 0.53:
            # 삭은 잎
            a, b = ((ROCK[3], ROCK[1]), (DIRT[2], DIRT[0]), (ROCK[1], ROCK[1]))[k % 3]
            cv.rect(px, py, w, 1, a).rect(px + 1, py + 1, w, 1, b)
        else:
            cv.rect(px + 1, py - 1, w - 1, 1, LUSH if k % 2 else TURF).rect(px, py, w + 1, 1, LUSH if not mid else TURF).rect(px, py + 1, w + 1, 1, LEAF[1])


def canopy(cv: Cv) -> None:
    """위를 덮은 참나무 잎. 맨 위는 한 빛깔의 어둠이다"""
    x, y = mesh(BW, BH)
    r = rng(7820)
    blobs = []
    for bx in range(-8, BW + 14, 15):
        gap = math.exp(-(((bx - MOON[0]) / 46) ** 2)) + 0.6 * math.exp(-(((bx - 392) / 40) ** 2))
        edge = abs(bx - 240) / 240
        s = r.uniform(12, 18) * (1 - gap * 0.45)
        blobs.append((bx, 4 + edge**2 * 13 - gap * 7 + r.uniform(-3, 5), s, s * 0.8, r.uniform(-0.12, 0.05)))
    part = Cv(BW, 60)
    foliage(part, blobs, [LEAF[0], LEAF[0], LEAF[1], LEAF[2]], 7821, 0.36, (3.4, 2.6))
    lay(cv, np.zeros((60, BW)), [INK], rim(alpha(part)))
    cv.paste(part, 0, 0)
    # 달을 등진 잎끝에 금빛이 묻는다
    a = alpha(part)
    low = np.where(a.any(0), 59 - a[::-1].argmax(0), 0)
    for i in range(6, BW - 6, 7):
        j = int(low[i])
        if j > 6:
            stamp(cv, i - 2, j - 3, i, LEAF[3] if abs(i - MOON[0]) < 90 else LEAF[2], LEAF[1])
    # 늘어진 덩굴과 열매
    for k, (a0, ln) in enumerate(((40, 22), (66, 13), (176, 14), (192, 24), (318, 26), (336, 14), (430, 20), (450, 12))):
        b0 = int(low[a0]) - 2
        for j in range(ln):
            q = a0 + round(math.sin(j / 6 + k) * 1.4)
            cv.px(q, b0 + j, LEAF[2])
            if j % 5 == 3:
                cv.rect(q + (1 if j % 2 else -2), b0 + j, 2, 1, LEAF[3]).px(q + (1 if j % 2 else -2), b0 + j + 1, LEAF[1])
        berry(cv, q - 1, b0 + ln, True)


def side_oak(cv: Cv, cx: int, foot: int, rad: float, way: int, seed: int) -> None:
    """화면 끝을 막아 선 가까운 참나무"""
    bark = [INK, ROCK[0], ROCK[1], ROCK[2], ROCK[3]]
    one = Cv(BW, BH)
    wood(one, [(cx - way * 4, -20, rad), (cx, 40, rad * 0.92), (cx, foot - 34, rad), (cx + way * 2, foot, rad * 1.3)], bark, seed, 1.5, 0.55)
    for k, (a, b, q) in enumerate(((-1.1, 0, 0.30), (0.35, 7, 0.36), (1.35, 3, 0.30))):
        wood(one, [(cx + a * rad * 0.45, foot - 30, rad * 0.24), (cx + a * rad * 0.8, foot - 10, rad * q), (cx + a * rad * 1.5, foot + b, rad * 0.14)], bark, seed + 3 + k, 1.2, 0.6, edge=None)
    lay(cv, np.zeros((BH, BW)), [INK], rim(alpha(one)))
    cv.paste(one, 0, 0)


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    # 겹겹의 산. 멀수록 달빛 안개에 가깝다
    # 달무리 앞의 봉우리는 그늘이 하늘빛과 같아 반쪽만 남으므로 낮은 것만 둔다
    peaks(cv, [(30, 62, 0.8), (76, 66, 0.7), (330, 30, 0.9), (376, 48, 0.8), (418, 26, 0.9), (470, 40, 0.8)], [WATER[1], WATER[2], WATER[2]], 7750)
    mist(cv, 78, 7751, [WATER[2], WATER[3]], 12)
    peaks(cv, [(4, 54, 0.7), (66, 66, 0.5), (170, 42, 0.62), (344, 52, 0.7), (404, 64, 0.6), (468, 46, 0.8)], [WATER[0], LEAF[0], WATER[1]], 7753)
    torches(cv, [(106, 84), (152, 75), (128, 66), (162, 58), (150, 52), (169, 45)], (9, 4.2))
    mist(cv, 95, 7755, [WATER[1], WATER[2]], 6)
    woods(cv, 94, 11, [LEAF[0], LEAF[0], LEAF[1], LEAF[1], LEAF[2]], 7760, 11)
    cottage(cv, 384, 100)
    woods(cv, 102, 8, [LEAF[0], LEAF[1], LEAF[1], LEAF[2], LEAF[3]], 7770, 11, lambda a: not 380 < a < 430)
    ground(cv)
    elder(cv)
    woods(cv, 107, 5, [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]], 7780, 9, lambda a: a < 134 or 160 < a < 206 or 294 < a < 330 or a > 366 and not 384 < a < 408)
    for a, b, c in ((52, 97, BRASS[3]), (88, 101, HEAL[3]), (122, 97, BRASS[3]), (372, 101, HEAL[3]), (440, 99, BRASS[3])):
        eyes(cv, a, b, c, tall=3 if c == BRASS[3] else 2)
    canopy(cv)
    side_oak(cv, 6, 146, 21, 1, 7790)
    side_oak(cv, 478, 140, 18, -1, 7795)
    # 가까운 나무의 잎과 앞쪽 귀퉁이의 고사리
    near = Cv(BW, BH)
    foliage(near, [(-2, 8, 26, 15, -0.1), (22, 6, 20, 12, -0.02), (484, 8, 24, 15, -0.12), (458, 5, 20, 11, -0.04)], [LEAF[0], LEAF[1], LEAF[2], LEAF[3]], 7798, 0.4, (3.4, 2.6))
    over(cv, near, INK, True)
    for x0, y0, way in ((-6, 206, 1), (486, 178, -1), (30, 240, 1), (450, 242, -1)):
        within(cv, x0 - 60, max(0, y0 - 60), 120, 90, lambda q: [frond(q, 60, y0 - max(0, y0 - 60), way * a, b, c) for a, b, c in
               ((14, 36, (LEAF[0], LEAF[1], LEAF[2])), (46, 22, (LEAF[0], LEAF[1], LEAF[2])), (32, 32, (LEAF[1], LEAF[2], LEAF[3])), (-16, 30, (LEAF[1], LEAF[2], LEAF[3])))])
    # 맨 위는 한 빛깔이라야 화면이 높을 때 위로 이어진다
    lay(cv, mesh(BW, BH)[1] * 0, [LEAF[0]], mesh(BW, BH)[1] < lumps(7822, 3, 14, 6))
    # 양옆의 덤불과 앞쪽 귀퉁이
    p = props()
    for name, px, py in (("mark", 43, 125), ("herbs", 428, 122), ("altar", 2, 160), ("glow1", 446, 172), ("glow0", -8, 206), ("hoe", 20, 212), ("glow2", 456, 208), ("mark", 432, 211)):
        one = p[f"{ID}_{name}"]
        cv.oval(px, py + one.h - 4, one.w, 6, LEAF[0])
        paste_in(cv, one, px, py)
    # 떠다니는 반딧불. 싸움터 한가운데에는 두지 않는다
    r = rng(7830)
    for k in range(70):
        px, py = int(r.integers(8, BW - 8)), int(r.triangular(30, 84, 200))
        # 횃불 줄에 섞이면 횃불의 줄이 흐트러진다
        if 66 < px < 414 and py > 110 or abs(px - HOLLOW[0]) < 36 and py > 50 or 98 < px < 178 and 38 < py < 90:
            continue
        firefly(cv, px, py, (1, 0, 2, 1, 3)[k % 5])
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(7900)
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
        ("seat", 11, 3), ("hut", 5, 3), ("glow0", 15, 4), ("glow1", 3, 5), ("herbs", 15, 6), ("hoe", 6, 5), ("mark", 7, 3), ("altar", 3, 8), ("glow2", 12, 9), ("mark", 14, 8),
        ("hoe", 15, 8), ("altar", 13, 10), ("glow0", 6, 9), ("herbs", 6, 10), ("hut", 4, 7), ("mark", 8, 10))]
    put.append((chest(False).im, 11, 7))
    put += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 5), (9, 7), (6, 6), (7, 8)))]
    put += [(cell(f"mobs_{ID}.png", 0, k, 48, 48), i, j) for k, (i, j) in enumerate(((5, 5), (14, 5), (13, 6), (10, 9), (16, 9)))]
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
    box = json.loads((SHEETS / "boss_oldginseng.json").read_text(encoding="utf-8"))
    return cell("boss_oldginseng.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def battle(back: Cv, king: bool) -> Cv:
    cv = back.copy()
    name = f"mobs_{ID}.png"
    who = [(cell("heroes_battle.png", 0, k, 64, 64), 32, 61, px, py) for k, (px, py) in enumerate(((198, 176), (196, 226), (132, 138), (128, 206)))]
    if king:
        who += [(*lord(), 336, 200)]
        who += [(cell(name, 0, k, 48, 48), 24, 45, px, py) for k, px, py in ((4, 262, 160), (4, 266, 224), (4, 400, 226))]
    else:
        who += [(cell(name, 0, k, 48, 48), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        cv.paste(im, px - ox, py - oy)
    return cv


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2)) for i in range(n)}
PROP_SIZES = {"hut": (52, 48), "herbs": (48, 40), "hoe": (34, 28), "glow0": (30, 30), "glow1": (30, 30), "glow2": (30, 30), "altar": (40, 36), "mark": (24, 28), "seat": SEAT}


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥과 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 9), rng(7950)
    for j in range(9):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 15 else f"{ID}_top{r.integers(2)}"], i * T, j * T)
    return cv


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 6, bg=LEAF[2])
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
