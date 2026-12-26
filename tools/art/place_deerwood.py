"""사슴 숲(deerwood)의 타일, 소품, 전투 배경을 그린다. 안개 낀 연두 숲에 은빛 자작나무가 빽빽하고 분홍 매화가 흩날린다.

실행: python3 tools/art/place_deerwood.py [미리보기 폴더]
- 출력: public/assets/의 tiles_deerwood·props_deerwood(png)와 bg_deerwood.png, tools/art/sheets/의 json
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

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, rgba, save
from place_frogpond import dome, frond
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import (BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, foliage, ground_uv, ink, lay, mesh, paste_in, rng,
                   tube)

ID = "deerwood"
LEAF, GRASS, TEAL, HEAL, STEEL, IVORY = PAL["leaf"], PAL["grass"], PAL["teal"], PAL["heal"], PAL["steel"], PAL["ivory"]
HAIR, ROCK, DIRT, PAPER, BRASS, RED = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["paper"], PAL["brass"], PAL["red"]
ROSE, FIRE, FOX, LACQ = PAL["rose"], PAL["fire"], PAL["fox"], PAL["lacquer"]
GLOW, WHITE = PAL["glow"][0], PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
BIRCH = [STEEL[1], STEEL[2], STEEL[3], STEEL[4], IVORY[3]]
PINK = [ROSE[0], ROSE[1], ROSE[2], GLOW]
PALE = [ROSE[1], ROSE[2], GLOW, WHITE]
BONE = [DIRT[2], PAPER[0], PAPER[2], PAPER[3], IVORY[3]]
PLUM = [HAIR[0], HAIR[1], ROCK[2], ROCK[3], ROCK[4]]
MOSS = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
STONE = [STEEL[0], STEEL[1], IVORY[0], STEEL[2], IVORY[1], IVORY[2]]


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


def limb(cv: Cv, pts: list[tuple[float, float, float]], ramp: list[str], seed: int, bark: float = 0.4, edge: str | None = INK, bend: int = 6) -> None:
    """굽은 가지 하나. 배경이 넓으므로 가지를 두르는 작은 칸에서만 셈한다. edge가 None이면 테두리 없이 겹친다"""
    pts = smooth(pts, bend)
    x0, y0 = (max(0, math.floor(min(p[i] - p[2] for p in pts)) - 2) for i in (0, 1))
    x1, y1 = (min(n, math.ceil(max(p[i] + p[2] for p in pts)) + 3) for i, n in ((0, cv.w), (1, cv.h)))
    one = Cv(x1 - x0, y1 - y0)
    tube(one, [(a - x0, b - y0, q) for a, b, q in pts], ramp, seed, bark)
    if edge:
        part = Cv(one.w, one.h).paste(cv.im.crop((x0, y0, x1, y1)), 0, 0)
        lay(cv, np.zeros((one.h, one.w)), [edge], rim(alpha(one)) & alpha(part), x0, y0)
    cv.paste(one, x0, y0)


def within(cv: Cv, x0: int, y0: int, w: int, h: int, draw: Callable[[Cv], None]) -> None:
    """넓은 그림의 한 칸만 떼어 그리고 되붙인다. draw의 좌표는 칸의 왼쪽 위가 0이다"""
    part = Cv(w, h)
    paste_in(part, cv, -x0, -y0)
    draw(part)
    paste_in(cv, part, x0, y0)


def birch(cv: Cv, pts: list[tuple[float, float, float]], seed: int, ramp: list[str] = BIRCH, mark: str = HAIR[0], gap: float = 4.5, knots: int = 0,
          peel: str | None = None) -> np.ndarray:
    """자작나무 줄기. pts는 위에서 아래로 (가운데 x, y, 반지름). 껍질눈은 줄기의 둥근 면을 따라 휜다"""
    x, y = mesh(cv.w, cv.h)
    ys = [p[1] for p in pts]
    c, r = np.interp(y, ys, [p[0] for p in pts]), np.interp(y, ys, [p[2] for p in pts])
    s = (x - c) / r
    m = (np.abs(s) <= 1) & (y >= ys[0]) & (y <= ys[-1])
    n = fbm(x, y, 2.4, 8, seed, 2) - 0.5
    k = len(ramp)
    lay(cv, clean(np.clip(np.floor(k * (0.70 - s * 0.46 - np.clip(-s - 0.72, 0, 1) * 0.9) + n * 1.3), 0, k - 1)), ramp, m)
    g = rng(seed, 3)
    at = ys[0] + g.uniform(0, gap)
    while at < ys[-1]:
        cx, rad = float(np.interp(at, ys, [p[0] for p in pts])), float(np.interp(at, ys, [p[2] for p in pts]))
        a = g.choice((-1.0, 0.95)) if g.random() < 0.6 else g.uniform(-0.5, 0.5)
        ln = rad * g.uniform(0.5, 1.15)
        x0 = cx + a * rad if a < 0.9 else cx + a * rad - ln
        thick = 1 + (rad > 6 and g.random() < 0.5)
        for i in range(max(1, round(ln))):
            q = (x0 + i - cx) / rad
            if abs(q) <= 1:
                yy = round(at + (1 - q * q) * rad * 0.22)
                for t in range(thick - (i in (0, round(ln) - 1))):
                    if m[min(yy + t, cv.h - 1), min(max(round(x0 + i), 0), cv.w - 1)] and yy + t < cv.h:
                        cv.px(round(x0 + i), yy + t, mark)
                if thick == 1 and i in (0, round(ln) - 1) and rad > 2.5 and yy + 1 < cv.h and m[yy, min(max(round(x0 + i), 0), cv.w - 1)]:
                    cv.px(round(x0 + i), yy, ramp[1])
        at += g.uniform(0.55, 1.5) * gap
    # 가지가 떨어진 자리. 눈처럼 보이는 검은 마름모와 눈썹 주름
    for i in range(knots):
        ky = ys[0] + (ys[-1] - ys[0]) * (i + g.uniform(0.3, 0.7)) / knots
        cx, rad = float(np.interp(ky, ys, [p[0] for p in pts])), float(np.interp(ky, ys, [p[2] for p in pts]))
        kx, w = cx + g.uniform(-0.35, 0.25) * rad, rad * 0.42
        for j in range(-round(w * 0.8), round(w * 0.8) + 1):
            half = w * math.sqrt(max(0, 1 - (j / (w * 0.8 + 0.5)) ** 2))
            cv.rect(round(kx - half), round(ky + j), max(1, round(half * 2)), 1, mark)
        cv.px(round(kx - w * 0.3), round(ky - w * 0.2), ramp[1])
        for d in range(1, round(rad * 0.75)):
            for way in (-1, 1):
                if abs(kx + way * (d + w * 0.4) - cx) < rad:
                    cv.px(round(kx + way * (d + w * 0.4)), round(ky - w - 1 + d * 0.75), mark)
    if peel:
        # 벗겨진 껍질. 속살이 드러나고 끝이 말린다
        for i in range(max(1, round((ys[-1] - ys[0]) / 40))):
            py = ys[0] + (ys[-1] - ys[0]) * (i + g.uniform(0.15, 0.85)) / max(1, round((ys[-1] - ys[0]) / 40))
            cx, rad = float(np.interp(py, ys, [p[0] for p in pts])), float(np.interp(py, ys, [p[2] for p in pts]))
            a, w = round(cx + g.uniform(-0.5, 0.1) * rad), max(2, round(rad * 0.7))
            for j in range(round(rad * 0.7)):
                cv.rect(a + j // 3, round(py) + j, w - j // 2, 1, peel)
            cv.rect(a, round(py) - 1, w, 1, ramp[1]).rect(a + w, round(py), 1, max(2, round(rad * 0.4)), ramp[-1])
    return m


def blossom(cv: Cv, x: int, y: int, size: int, ramp: list[str] = PINK, core: str = BRASS[2]) -> None:
    """다섯 잎 매화. size는 1(봉오리), 2(5px), 3(7px), 4(9px)"""
    lo, mid, hi, top = ramp
    if size == 1:
        cv.grid(x - 1, y - 1, [".h.", "hmm", ".l."], {"h": hi, "m": mid, "l": lo})
    elif size == 2:
        cv.grid(x - 2, y - 2, ["..t..", "thhhm", "hhchm", ".hmm.", ".m.l."], {"t": top, "h": hi, "m": mid, "l": lo, "c": core})
    else:
        rad = 3.6 if size == 3 else 4.7
        for j in range(-5, 6):
            for i in range(-5, 6):
                d, a = math.hypot(i, j), math.atan2(j, i) + math.pi / 2
                if d <= rad * (0.70 + 0.30 * abs(math.cos(a * 2.5))):
                    v = 1.9 - (i + j) / rad * 1.0 + (d > rad * 0.55) * 0.35 - (abs(math.cos(a * 2.5)) < 0.35 and d > 1.4) * 1.0
                    cv.px(x + i, y + j, ramp[max(0, min(3, math.floor(v)))])
        cv.dots([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], core).px(x, y, BRASS[3])
        if size == 4:
            cv.dots([(x - 2, y - 1), (x + 2, y - 1), (x, y + 2)], core)


def petal(cv: Cv, x: int, y: int, k: int, dim: bool = False) -> None:
    """떨어진 꽃잎 한 장"""
    a, b = (ROSE[1], ROSE[2]) if dim else (ROSE[2], GLOW)
    cv.dots([[(x, y), (x + 1, y)], [(x, y), (x + 1, y + 1)], [(x, y + 1), (x + 1, y)], [(x, y)]][k % 4], a).px(x, y + (k % 4 == 2), b)


def sprinkle(cv: Cv, blobs: list[tuple[float, float, float, float]], seed: int, gap: float, sizes: tuple[int, ...], ramps: tuple[list[str], ...]) -> None:
    """꽃 덩어리. 타원 안에 꽃을 촘촘히 앉히고 아래쪽 꽃은 어둡게 한다"""
    g = rng(seed)
    pts: list[tuple[float, float, float]] = []
    for bx, by, rx, ry in blobs:
        for _ in range(int(rx * ry * 1.6) + 12):
            a, d = g.uniform(0, 2 * math.pi), math.sqrt(g.random())
            p = (bx + math.cos(a) * d * rx, by + math.sin(a) * d * ry)
            if all(math.hypot(p[0] - q[0], p[1] - q[1]) >= gap for q in pts):
                pts.append((*p, (p[1] - by) / ry + (p[0] - bx) / rx * 0.4))
    for i, (px, py, low) in enumerate(sorted(pts, key=lambda p: -p[2])):
        ramp = ramps[i % len(ramps)]
        blossom(cv, round(px), round(py), sizes[i % len(sizes)], [ROSE[0], ROSE[0], ROSE[1], ROSE[2]] if low > 0.55 else ramp)


# ---------------------------------------------------------------- 타일

def scatter(seed: int, n: int, gap: float, squash: float = 0.6) -> list[tuple[int, int]]:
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


def floor(var: int, plain: bool = False) -> Cv:
    """밝기가 거의 같은 두 연두 이끼. 낙엽은 한 칸에 두셋만 떨어뜨린다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, LEAF[3])
    r = rng(6100, var)

    def run(x: int, y: int, w: int, c: str) -> None:
        for i in range(w):
            cv.px((x + i) % T, y % T, c)

    for k, (x, y) in enumerate(scatter(6110 + var, 9, 4.2)):
        w, s = int(r.integers(5, 11)), int(r.integers(-1, 2))
        run(x + 1 + s, y - 1, w - 3, GRASS[4])
        run(x, y, w, GRASS[4])
        run(x + 2 - s, y + 1, w - 3, GRASS[4])
        if k % 3 == 0:
            run(x + 1, y - 1, 2, GRASS[5])
    # 이끼 봉오리의 그늘
    for k, (x, y) in enumerate(scatter(6130 + var, 6, 5)):
        run(x, y, 2 + k % 2, GRASS[3])
        if k % 2:
            run(x, y - 1, 2, LEAF[4])
    if not plain:
        # 자작나무 낙엽. 잎맥 쪽이 밝고 밑에 옅은 그늘이 진다
        for k, (x, y) in enumerate(scatter(6150 + var, 1 + var % 3, 9)):
            a, b = ((PAPER[0], DIRT[2]), (BRASS[1], DIRT[2]), (DIRT[3], DIRT[2]))[(k + var) % 3]
            for j, row in enumerate(((".aa", "aab", ".gg"), ("aa.", "baa", "gg."), ("a..", "aab", ".gg"))[(k * 2 + var) % 3]):
                for i, ch in enumerate(row):
                    if ch != ".":
                        cv.px((x + i) % T, (y + j) % T, {"a": a, "b": b, "g": GRASS[3]}[ch])
    return cv


def extra(var: int) -> Cv:
    cv = floor(var * 3 + 1, plain=True)
    if var == 0:
        for k, (x, y) in enumerate(((4, 6), (8, 4), (7, 9), (12, 7), (16, 4), (18, 10), (14, 13), (9, 15), (5, 17), (19, 17), (13, 19), (3, 12))):
            cv.rect(x, y + 1, 2, 1, GRASS[3])
            petal(cv, x, y, k, k % 4 == 3)
        blossom(cv, 11, 11, 2)
        cv.rect(9, 14, 4, 1, GRASS[3])
        return cv
    # 납작하게 펼친 어린 고사리와 끝이 말린 새순
    for x, y, rows in ((2, 5, ["..l...l..", "l.ml.lm.l", "lm.mlm.ml", ".lm.m.ml.", "l.mlmlm.l", ".ll.d.ll.", "...ddd..."]), (13, 10, ["...l.l...", ".l.mlm.l.", "lml.m.lml", ".mll.llm.", "ll.mmm.ll", "...ddd..."])):
        cv.grid(x, y, rows, {"l": LEAF[4], "m": LEAF[2], "d": LEAF[1]})
    cv.grid(15, 2, [".ll.", "l.dl", "ldll", ".d.l", "...l", "..dl", ".ddd"], {"l": LEAF[4], "d": LEAF[1]})
    return cv


# 잎 무더기의 잎사귀 도장. l 밝은 잎, d 그 밑 그늘
SPRAY = [["ll.", ".ld"], [".ll", "ld."], ["l..", "lld"], [".l", "ll", "d."], ["ll", ".d"]]


# 위에서 본 잎 뭉치 도장. h 달빛, b 몸, s 아래 그늘
CLUMP = [["...hhh....", ".hhbhhb...", "hhbhbbbb..", "hbhbbbbbs.", "bbbbbbbbss", ".bbbsbbbs.", "..ss.sss.."],
         ["..hhh.....", ".hhbhbb...", "hbhbbbbb..", "hhbbbbbbs.", ".bbbbbbbs.", "..bbsbbss.", "...ss.s..."]]


def leaves(cv: Cv, pts: list[tuple[int, int]], lit: str, dim: str, seed: int) -> None:
    for k, (x, y) in enumerate(pts):
        for j, row in enumerate(SPRAY[(k + seed) % len(SPRAY)]):
            for i, ch in enumerate(row):
                if ch != ".":
                    cv.px(x + i, y + j, lit if ch == "l" else dim)


def wall_top(var: int) -> Cv:
    """위에서 내려다본 나뭇잎 지붕. 잎 뭉치가 비늘처럼 겹치고 몇 뭉치만 왼쪽 위에 달빛을 받는다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, LEAF[1])
    # 위쪽 뭉치부터 덮어야 하므로 칸 밖의 이웃 줄까지 차례대로 찍는다
    for j in range(-2, 5):
        for i in range(-2, 5):
            jj, ii = j % 4, i % 3
            g = rng(6200, jj, ii)
            # 칸의 끝에 걸치지 않는 뭉치만 두 칸이 다르다
            own = var * (ii == 1 and jj in (1, 2))
            x, y = i * 8 + (jj % 2) * 4 + int(g.integers(-1, 2)) + own, j * 6 + int(g.integers(-1, 2)) - own
            # 밝은 뭉치가 서로 붙으면 가로줄이나 빗금으로 보인다. 이웃 줄과 반 칸씩 떼어 놓는다
            lit = (ii, jj) in ((0, 0), (1, 1), (1, 3)) and not own
            for b, row in enumerate(CLUMP[(ii + jj + own) % 2]):
                for a, ch in enumerate(row):
                    if ch != "." and 0 <= x + a < T and 0 <= y + b < T:
                        cv.px(x + a, y + b, {"h": LEAF[2] if lit else LEAF[1], "b": LEAF[1], "s": LEAF[0]}[ch])
    return cv


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸(24x48). 자작나무 줄기 사이는 안개 낀 어둠이고, 위는 늘어진 잎, 아래는 덤불이다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    n = fbm(x, y, 5, 9, 6300 + var, 1)
    lay(cv, np.where(y > 26 + n * 8, 1, 0) * ((x > 1) & (x < T - 2)), [LEAF[0], TEAL[0]])
    r = rng(6310, var)
    # 안개 속의 먼 줄기. 가운데 높이(24줄)에서는 모든 번호가 같은 자리를 지난다
    far = [STEEL[0], STEEL[1], STEEL[1]]
    for k, (a, q) in enumerate(((12.4, 1.3), (22.6, 0.9))):
        birch(cv, [(a + r.uniform(-1.6, 1.6) * (k == 0), 0, q), (a, 22, q), (a, 26, q), (a + r.uniform(-1.6, 1.6) * (k == 0), h, q)], 6320 + var * 5 + k, far, LEAF[0], 5)
    if var == 1:
        # 줄기 사이로 내다보는 사슴. 어둠 속이라 눈과 귀, 콧등만 비친다
        cv.rect(8, 10, 9, 11, LEAF[0])
        cv.grid(7, 9, ["b.........b", "rb.......br", ".rb.bbb.br.", "..bbbbbbb..", "...bbbbb...", "...yybyy...", "...ykbky...", "...bbbbb...", "....bmb....", "....mkm....", ".....m....."],
                {"b": DIRT[0], "k": INK, "y": BRASS[3], "m": DIRT[2], "r": ROSE[0]})
    # 가까운 두 줄기. 가운데 높이에서는 자리가 같아야 이어지므로 위아래로 기울여 간격을 흩는다
    lean = [(-1.6, 1.8, 2.6, -2.4), (-2.0, 2.2, -1.4, 1.6), (2.8, -1.8, 1.0, 2.4)][var]
    for k, (a, q, up, dn) in enumerate(((5.2, 3.3, lean[0], lean[2]), (18.0, 2.5, lean[1], lean[3]))):
        one = Cv(T, h)
        birch(one, [(a + up, 0, q - 0.3), (a, 21, q), (a, 27, q), (a + dn, 41, q + 0.4), (a + dn, h, q + 1.8)], 6340 + var * 7 + k, gap=2.9)
        lay(cv, x * 0, [INK], np.roll(alpha(one), 1, 1) & (x > 0))
        cv.paste(one, 0, 0)
    if var == 0:
        limb(cv, [(17.5, 20, 1.4), (14, 13, 1.2), (12.4, 4, 1.0)], BIRCH[1:4], 6360, 0.3)
    elif var == 2:
        limb(cv, [(6, 19, 1.4), (10, 12, 1.2), (12.6, 3, 0.9)], BIRCH[1:4], 6361, 0.3)
    # 늘어진 잎. 양 끝 높이를 고정한다
    lip = np.interp(np.arange(T), np.linspace(0, T, 7), [6, *((5, 8, 12, 15, 9), (9, 5, 4, 5, 7), (8, 13, 10, 5, 4))[var], 6])
    for i in range(T):
        t = int(round(lip[i])) + (i * 5 + var) % 3 % 2
        cv.rect(i, 0, 1, t, LEAF[1]).px(i, t, LEAF[0]).px(i, t + 1, LEAF[0])
        cv.px(i, t - 1, LEAF[3]).px(i, t - 2, LEAF[2])
    leaves(cv, [(int(a), int(b)) for a, b in zip(r.integers(0, T - 3, 6), (1, 3, 0, 2, 4, 1))], LEAF[2], LEAF[0], var)
    leaves(cv, [(3 + var * 2, round(lip[4]) - 2), (12 - var, round(lip[12]) - 1), (18 + var, round(lip[19]) - 2)], LEAF[4], LEAF[1], var + 2)
    if var == 2:
        for a, b, q in ((13, 5, 2), (9, 3, 1), (16, 8, 1)):
            blossom(cv, a, b, q)
    # 덤불. 양 끝 높이를 고정하고 아래로 갈수록 어둡다가 바닥과 만난다
    bush = np.interp(np.arange(T), np.linspace(0, T, 7), [39, *((41, 40, 38, 35, 37), (34, 31, 35, 40, 41), (40, 41, 37, 40, 41))[var], 39])
    for i in range(T):
        b = int(round(bush[i])) + (i * 7 + var) % 4 % 2
        cv.px(i, b - 1, LEAF[0]).rect(i, b, 1, h - b, LEAF[2]).px(i, b, LEAF[4] if (i + var) % 3 else LEAF[3]).px(i, b + 1, LEAF[3])
        cv.rect(i, 44, 1, 2, LEAF[1]).px(i, 46, LEAF[0]).px(i, 47, GRASS[3] if (i * 5 + var) % 7 < 4 else LEAF[2])
    leaves(cv, [(int(a), int(b)) for a, b in zip(r.integers(0, T - 3, 6), (41, 43, 40, 42, 41, 43))], LEAF[3], LEAF[1], var + 1)
    frond(cv, (3, 15, 9)[var], 46, -6 if var else 6, 9, (LEAF[1], LEAF[2], LEAF[4]), 2.4)
    frond(cv, (3, 15, 9)[var] + 1, 46, 7, 7, (LEAF[1], LEAF[2], LEAF[4]), 2.4)
    if var == 0:
        blossom(cv, 19, 41, 1)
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

def mossbed(cv: Cv, cx: float, cy: float, rx: float, ry: float, seed: int, ramp: list[str] = MOSS) -> None:
    """소품이 놓인 이끼 방석"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 2.4, 2, seed, 2) - 0.5
    one = Cv(cv.w, cv.h)
    m = (np.hypot((x - cx) / rx, (y - cy) / ry) + n * 0.25 < 1) & (y < cv.h - 1)
    lay(one, clean(np.clip(np.floor(2.6 - (x - cx) / rx * 0.8 - (y - cy) / ry * 1.3 + n * 2), 0, 4)), ramp, m)
    over(cv, one)


def leaflet(cv: Cv, x: int, y: int, right: bool = True, ramp: tuple[str, str] = (LEAF[4], LEAF[2])) -> None:
    rows = ["..ll", ".lld", "ldd."] if right else ["ll..", "dll.", ".ddl"]
    cv.grid(x if right else x - 3, y - 2, rows, {"l": ramp[0], "d": ramp[1]})


def antler() -> Cv:
    """떨어진 뿔. 이끼 위에 누웠고 가지에 꽃이 피었다"""
    cv = Cv(42, 36)
    for k, pts in enumerate(([(12, 25, 2.2), (5, 20, 1.8), (3, 11, 1.2), (5, 5, 0.6)], [(19, 21, 2.2), (14, 14, 1.8), (13, 7, 1.2), (15, 2, 0.6)], [(27, 18, 2.0), (24, 11, 1.7), (25, 5, 1.1), (28, 2, 0.6)],
                             [(32, 18, 1.8), (37, 14, 1.5), (38, 8, 0.9), (37, 5, 0.5)])):
        limb(cv, pts, BONE, 6400 + k)
    limb(cv, [(6, 31, 3.2), (11, 25, 2.9), (19, 21, 2.8), (28, 18.6, 2.3), (34, 20, 1.6), (38, 23, 0.8)], BONE, 6408, 0.6)
    one = Cv(42, 36)
    dome(one, 5.6, 30.4, 4.6, 3.8, BONE)
    one.dots([(3, 29), (5, 31), (7, 29), (5, 28), (8, 32)], PAPER[0])
    over(cv, one)
    mossbed(cv, 19, 33.2, 16, 2.6, 6410)
    for a, b, right in ((10, 22, False), (20, 16, True), (29, 15, True), (13, 28, True)):
        leaflet(cv, a, b, right)
    one = Cv(42, 36)
    for a, b, q, rp in ((4, 16, 2, PALE), (14, 8, 3, PINK), (22, 18, 3, PALE), (37, 9, 3, PINK), (12, 17, 1, PINK), (27, 26, 2, PINK), (34, 29, 1, PALE)):
        blossom(one, a, b, q, rp)
    over(cv, one)
    return ink(cv)


def bracken(cv: Cv, x: float, y: float, reach: float, rise: float, ramp: list[str], leafy: float = 5.0) -> None:
    """고사리 한 잎. 휜 잎줄기 양쪽의 작은 잎이 끝으로 갈수록 짧아져 세모꼴이 된다"""
    one = Cv(cv.w, cv.h)
    gx, gy = mesh(cv.w, cv.h)
    t = np.linspace(0, 1, 60)
    sx, sy = x + reach * t, y - rise * np.sin(t * 2.3)
    arc = np.concatenate([[0], np.cumsum(np.hypot(np.diff(sx), np.diff(sy)))])
    d = np.hypot(gx[..., None] - sx, gy[..., None] - sy)
    k = d.argmin(2)
    away, along = d.min(2), arc[k]
    tx, ty = np.gradient(sx)[k], np.gradient(sy)[k]
    # 잎줄기에서 어느 쪽인가. 위를 보는 쪽이 밝다
    lit = (tx * (gy - sy[k]) - ty * (gx - sx[k])) * (1 if reach >= 0 else -1) < 0
    # 작은 잎은 끝을 향해 비스듬히 눕고 사이마다 한 줄씩 벌어진다
    tooth = ((along - away * 0.8) % 3.4) < 1.9
    half = np.where(t[k] < 0.26, 0, leafy * np.clip((t[k] - 0.16) * 5, 0, 1) * (1 - t[k]) ** 0.7 + 0.5)
    lay(one, np.where(tooth, np.where(lit, 3, 2), np.where(lit, 1, 0)), ramp, away <= np.where(tooth, half, half * 0.34))
    one.dots([(round(a), round(b)) for a, b in zip(sx, sy)], ramp[4])
    over(cv, one, ramp[0] if ramp[0] != LEAF[1] else LEAF[0])


def fern() -> Cv:
    cv = Cv(40, 30)
    cx = 19
    for a, b in ((-10, 23), (11, 22)):
        bracken(cv, cx, 27, a, b, [LEAF[0], LEAF[0], LEAF[1], LEAF[2], LEAF[2]], 6.0)
    for a, b in ((-18, 14), (18, 14), (1, 23)):
        bracken(cv, cx, 27, a, b, [LEAF[0], LEAF[1], LEAF[2], LEAF[4], LEAF[3]], 6.0)
    for a, b in ((-14, 6), (14, 6)):
        bracken(cv, cx, 26, a, b, [LEAF[1], LEAF[1], LEAF[3], LEAF[4], LEAF[4]], 4.4)
    mossbed(cv, 19, 27.6, 9, 2, 6420)
    return ink(cv)


def teacup(cv: Cv, x: int, y: int) -> None:
    """옥빛 찻잔과 받침"""
    one = Cv(cv.w, cv.h)
    one.oval(x - 2, y + 4, 14, 4, IVORY[1]).oval(x - 1, y + 4, 12, 3, IVORY[3])
    one.rect(x, y, 10, 4, TEAL[2]).rect(x + 1, y + 4, 8, 1, TEAL[2]).rect(x + 2, y + 5, 6, 1, TEAL[1]).rect(x, y, 3, 4, TEAL[3]).rect(x + 8, y + 1, 2, 3, TEAL[1])
    one.rect(x, y, 10, 1, HEAL[3]).rect(x + 1, y, 8, 1, FOX[2]).dots([(x + 4, y + 2), (x + 3, y + 3), (x + 5, y + 3)], WHITE)
    over(cv, one)


def stump() -> Cv:
    """찻잔을 올려 둔 자작나무 그루터기"""
    cv = Cv(38, 42)
    x, y = mesh(38, 42)
    for k, pts in enumerate(([(10, 32, 3), (6, 37, 2.4), (3, 39.6, 1.2)], [(28, 32, 3), (32, 37, 2.4), (35, 39.6, 1.2)], [(21, 34, 3.2), (23, 39, 2.2)])):
        limb(cv, pts, BIRCH[:4], 6430 + k, 0.6)
    one = Cv(38, 42)
    birch(one, [(18.5, 20, 12), (18.5, 30, 11.4), (18.5, 36, 12.4), (18.5, 39.6, 14)], 6439, gap=3.4)
    lay(one, x * 0, [STEEL[2]], alpha(one) & (y > 37))
    over(cv, one)
    # 잘린 면과 나이테
    one = Cv(38, 42)
    d = np.hypot((x - 18.5) / 12.2, (y - 20) / 5.8)
    lay(one, np.where(d > 0.88, 4, np.where((d * 5.2 + 0.2) % 1.6 < 0.55, 1, 2 + (x < 18))), [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IVORY[3]], d <= 1)
    over(cv, one)
    teacup(cv, 14, 12)
    mossbed(cv, 7, 39, 6, 2.4, 6438)
    mossbed(cv, 30, 39.4, 5.6, 2, 6437)
    one = Cv(38, 42)
    blossom(one, 28, 21, 2)
    blossom(one, 5, 36, 2, PALE)
    over(cv, one)
    ink(cv)
    # 김은 외곽선 없이 피어오른다
    cv.grid(17, 2, ["..w...", ".ww...", ".w....", ".ww.w.", "..ww.w", "...w.w", "..ww.w", "..w.w."], {"w": IVORY[3]})
    return cv


def lamp(k: int) -> Cv:
    """길가에 꽂은 나뭇가지와 거기 건 꽃초롱. 두 장의 밝기가 다르다"""
    cv = Cv(26, 46)
    limb(cv, [(7, 43, 2.0), (7.4, 28, 1.8), (6, 14, 1.6), (9, 6, 1.4), (15, 4, 1.2), (19, 6, 0.9)], PLUM, 6440, 0.8)
    limb(cv, [(6.4, 18, 1.4), (3.4, 12, 1.0), (3.6, 7, 0.8)], PLUM, 6441, 0.8)
    cv.rect(17, 7, 1, 7, RED[2])
    one = Cv(26, 46)
    x, y = mesh(26, 46)
    lit = [FOX[1], FOX[2], FIRE[3], FIRE[4], WHITE] if k else [FOX[0], FOX[1], FOX[2], FIRE[3], FIRE[4]]
    m = np.hypot((x - 17) / 6.6, (y - 21) / 7.8) < 1
    lay(one, np.clip(np.floor(4.7 - np.hypot((x - 16) / 6.6, (y - 21.6) / 7.8) * 3.2), 0, 4), lit, m)
    # 초롱의 살과 매화 한 송이
    lay(one, x * 0, [lit[1]], m & (((x == 13) | (x == 21)) & (np.abs(y - 21) < 6)))
    one.dots([(17, 18), (15, 20), (19, 20), (16, 22), (18, 22)], RED[2]).dots([(17, 19), (16, 20), (18, 20), (17, 21)], ROSE[2] if k else ROSE[1]).px(17, 20, BRASS[3])
    one.rect(14, 12, 7, 2, TEAL[1]).rect(14, 12, 4, 1, TEAL[2]).rect(14, 28, 7, 2, TEAL[1]).rect(14, 28, 4, 1, TEAL[2])
    one.rect(16, 30, 3, 1, BRASS[2]).rect(16 - (k == 0), 31, 1, 5, RED[2]).rect(17, 31, 1, 6, RED[3]).rect(18 + k, 31, 1, 5, RED[1])
    over(cv, one)
    for a, b, right in ((3, 12, False), (9, 9, True), (7, 24, True)):
        leaflet(cv, a, b, right)
    one = Cv(26, 46)
    for a, b, q, rp in ((4, 6, 2, PINK), (12, 4, 2, PALE), (7, 31, 1, PINK)):
        blossom(one, a, b, q, rp)
    over(cv, one)
    mossbed(cv, 8, 42.4, 7, 2.6, 6445)
    return ink(cv)


def log() -> Cv:
    """이끼 낀 자작나무 통나무. 왼쪽이 잘린 면이다"""
    cv = Cv(50, 28)
    x, y = mesh(50, 28)
    limb(cv, [(34, 12, 2.4), (38, 6, 2.0), (39, 3, 1.8)], BIRCH, 6450, 0.5)
    one = Cv(50, 28)
    s = (y - 16) / 7.6
    n = fbm(x, y, 7, 2, 6451, 2) - 0.5
    body = (np.abs(s) <= 1) & (x >= 9) & (x <= 45 + 2.6 * np.sqrt(np.clip(1 - s * s, 0, 1)))
    lay(one, clean(np.clip(np.floor(3.1 - s * 2.0 + n * 1.6), 0, 4)), BIRCH, body)
    g = rng(6452)
    for a in range(14, 45, 4):
        b, ln = int(g.integers(12, 21)), int(g.integers(2, 5))
        cv_ = [(a + round((j / ln - 0.5) ** 2 * 3), b + j) for j in range(ln)]
        one.dots(cv_, HAIR[0])
    # 등에 덮인 이끼
    top = 8.6 + (fbm(x, y * 0, 4, 9, 6453, 2) - 0.5) * 3
    low = 13.4 + (fbm(x, y * 0, 3, 9, 6454, 2) - 0.5) * 8
    m = (y >= top - 1) & (y <= low) & (x > 12) & (x < 47)
    lay(one, clean(np.clip(np.floor(4.4 - (y - top) / 5 * 2.6 + (fbm(x, y, 2, 2, 6455, 2) - 0.5) * 2), 0, 4)), MOSS, m)
    over(cv, one)
    one = Cv(50, 28)
    d = np.hypot((x - 9.4) / 5.8, (y - 16) / 8)
    lay(one, np.where(d > 0.84, 4, np.where((d * 4.4) % 1.5 < 0.5, 1, 2 + (y < 15))), [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IVORY[3]], d <= 1)
    one.rect(8, 15, 3, 2, DIRT[1])
    over(cv, one)
    one = Cv(50, 28)
    for a, b, w in ((21, 17, 6), (25, 20, 5), (40, 18, 5)):
        one.rect(a, b, w, 1, FOX[3]).rect(a - 1, b + 1, w + 2, 1, FOX[2]).rect(a, b + 2, w, 1, FOX[1])
    over(cv, one)
    # 등에서 돋은 새싹과 꽃
    one = Cv(50, 28)
    one.rect(22, 3, 1, 7, LEAF[3]).grid(17, 1, ["ll...ll.", "dlll.lll", ".ddl.ldd"], {"l": HEAL[2], "d": LEAF[2]})
    one.rect(28, 6, 1, 4, LEAF[3]).grid(26, 4, ["ll.l", ".ll."], {"l": HEAL[2]})
    over(cv, one)
    mossbed(cv, 14, 25, 10, 2, 6456)
    mossbed(cv, 37, 25, 10, 2, 6457)
    one = Cv(50, 28)
    blossom(one, 39, 4, 2)
    blossom(one, 34, 9, 1, PALE)
    over(cv, one)
    return ink(cv)


def shrine() -> Cv:
    """작은 돌 사당. 감실에 촛불이 들고 지붕에 이끼가 앉았다"""
    cv = Cv(36, 44)
    x, y = mesh(36, 44)
    n = fbm(x, y, 3, 3, 6460, 2) - 0.5

    def slab(x0: int, y0: int, w: int, h: int, bias: float) -> None:
        one = Cv(36, 44)
        m = (x >= x0) & (x < x0 + w) & (y >= y0) & (y < y0 + h)
        lev = 3.0 + bias - (x - x0) / w * 1.7 + n * 1.6 + (y == y0) * 1.2 - (y == y0 + h - 1) * 1.2
        lay(one, clean(np.clip(np.floor(lev), 0, 5)), STONE, m)
        over(cv, one)

    slab(3, 37, 30, 5, 0.2)
    slab(6, 33, 24, 4, 0.6)
    slab(8, 17, 20, 16, 0.3)
    # 감실
    arch = (np.abs(x - 17.5) <= 5) & (y <= 31) & ((y >= 25) | (np.hypot(x - 17.5, y - 25) <= 5.2))
    lay(cv, x * 0, [STONE[0]], np.roll(arch, -1, 0) | np.roll(arch, 1, 1) | np.roll(arch, -1, 1))
    lay(cv, np.clip(np.floor(3.4 - np.hypot(x - 17.5, y - 28) * 0.42), 0, 3), [LACQ[0], FOX[0], FOX[1], FOX[2]], arch)
    cv.rect(17, 27, 2, 5, IVORY[3]).rect(17, 24, 2, 3, FIRE[3]).px(17, 23, FIRE[4]).px(17, 25, WHITE).rect(14, 31, 8, 1, STONE[4])
    # 팔작지붕. 처마 끝이 들린다
    one = Cv(36, 44)
    u = np.abs(x - 17.5) / 17
    top, low = 6 + 8.4 * u**0.8 - 1.6 * np.clip(u - 0.75, 0, 1) * 6, 15.5 - 3.4 * u**3
    m = (u <= 1) & (y >= top) & (y <= low + 1)
    lev = 3.6 - (x - 17.5) / 17 * 1.3 - (y - top) / 8 * 1.4 + n * 1.5
    lay(one, clean(np.clip(np.floor(lev), 1, 5)), STONE, m)
    lay(one, x * 0, [STONE[1]], m & (y > low))
    lay(one, x * 0, [STONE[1]], m & (np.abs((x - 17.5) / (0.4 + (y - 3) / 11)) % 6 < 1) & (y > 8))
    mo = m & (y < top + 2.6 + n * 7)
    lay(one, clean(np.clip(np.floor(3.9 - (y - top) * 0.9 - (x - 17) / 17 + n * 2), 0, 4)), MOSS, mo)
    over(cv, one)
    one = Cv(36, 44)
    dome(one, 17.5, 5, 3.4, 3.4, STONE)
    one.rect(16, 1, 3, 2, STONE[4])
    over(cv, one)
    # 올려 둔 도토리와 꽃
    one = Cv(36, 44)
    for a in (8, 25):
        one.rect(a, 34, 3, 3, FOX[1]).px(a, 34, FOX[3]).rect(a - 1, 32, 5, 2, DIRT[1]).px(a + 1, 31, DIRT[2])
    blossom(one, 30, 11, 2)
    blossom(one, 5, 38, 2, PALE)
    over(cv, one)
    mossbed(cv, 6, 41.4, 5.4, 2, 6466)
    mossbed(cv, 29, 41.4, 5.8, 2.2, 6467)
    return ink(cv)


SEAT = (150, 130)


def poem(cv: Cv, x: int, y: int, ln: int, sway: int = 0) -> None:
    """가지에 매단 시 쪽지"""
    one = Cv(cv.w, cv.h)
    one.rect(x + 3, y, 1, 4, RED[2]).rect(x, y + 4, 7, ln, PAPER[3]).rect(x, y + 4, 1, ln, IVORY[3]).rect(x + 6, y + 4, 1, ln, PAPER[1]).rect(x, y + 4, 7, 1, RED[2])
    for a in (2, 4):
        for j in range(y + 7, y + ln + 2 - (a == 2) * 3):
            if (j + a + sway) % 4:
                one.px(x + a + (j + sway) % 3 % 2 * (a == 4), j, HAIR[1])
    over(cv, one)


def seat() -> Cv:
    """꽃뿔 사슴의 자리. 늙은 매화나무가 뿔처럼 두 갈래로 벌어지고 발치에 이끼 방석이 깔렸다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    mid = w / 2
    # 뒤쪽 꽃구름
    sprinkle(cv, [(16, 40, 13, 9), (134, 40, 13, 9), (42, 14, 12, 8), (108, 14, 12, 8), (75, 20, 12, 7)], 6500, 4.6, (3, 3, 2), ([ROSE[0], ROSE[0], ROSE[1], ROSE[2]],))
    limb(cv, [(75, 84, 9), (73, 92, 13), (76, 106, 16), (75, 120, 21)], PLUM, 6535, 1.4)
    # 뿔처럼 좌우로 벌어진 두 가지. 가지마다 위로 뻗은 갈래가 난다
    for k, way in enumerate((-1, 1)):
        def at(dx: float) -> float:
            return mid + way * dx
        for i, pts in enumerate((
                [(at(14), 66, 5.0), (at(16), 44, 3.6), (at(20), 28, 2.6), (at(15), 14, 1.4)],
                [(at(32), 49, 4.0), (at(35), 30, 3.0), (at(40), 18, 2.2), (at(38), 8, 1.2)],
                [(at(50), 38, 3.4), (at(54), 28, 2.4), (at(54), 16, 1.3)],
                [(at(48), 42, 3.0), (at(60), 46, 2.4), (at(68), 42, 1.3)],
                [(at(28), 54, 3.2), (at(42), 62, 2.6), (at(54), 62, 1.8), (at(60), 68, 1.1)])):
            limb(cv, pts, PLUM, 6510 + k * 10 + i, 1.0)
        limb(cv, [(at(3), 100, 12), (at(6), 80, 9.5), (at(20), 57, 6.4), (at(36), 45, 5.0), (at(50), 38, 3.8), (at(60), 27, 2.4), (at(66), 18, 1.2)], PLUM, 6518 + k * 10, 1.2)
    # 뒤틀린 밑동과 뿌리
    for k, pts in enumerate(([(66, 100, 8), (48, 112, 6), (28, 118, 4), (12, 122, 2)], [(84, 100, 8), (102, 112, 6), (122, 118, 4), (138, 122, 2)])):
        limb(cv, pts, PLUM, 6530 + k, 1.2)
    # 옹이
    cv.oval(68, 86, 14, 15, INK).oval(70, 88, 10, 11, HAIR[0]).line([(67, 86), (71, 83), (78, 83), (82, 86)], ROCK[4])
    # 줄기에 감은 금줄
    for yy in (76, 78):
        for a in range(62, 90):
            yy2 = yy + round(3 * math.sin((a - 62) / 27 * math.pi))
            if cv.im.getpixel((a, yy2))[3]:
                cv.px(a, yy2, PAPER[2] if a % 3 else PAPER[0])
    # 앞쪽 꽃 무더기. 갈래 끝에 앉는다
    one = Cv(w, h)
    sprinkle(one, [(11, 20, 9, 8), (22, 12, 9, 8), (37, 9, 9, 7), (59, 12, 8, 7), (91, 12, 8, 7), (113, 9, 9, 7), (128, 12, 9, 8), (139, 20, 9, 8),
                   (9, 42, 8, 7), (141, 42, 8, 7), (17, 67, 8, 6), (133, 67, 8, 6), (30, 34, 7, 5), (120, 34, 7, 5), (52, 34, 6, 5), (98, 34, 6, 5)], 6540, 5.2, (3, 3, 4, 2), (PINK, PINK, PALE))
    over(cv, one)
    for a, b, ln, sw in ((24, 46, 17, 0), (119, 46, 19, 1), (41, 59, 14, 2), (102, 59, 13, 0)):
        poem(cv, a, b, ln, sw)
    # 이끼 방석
    one = Cv(w, h)
    n = fbm(x, y, 5, 3, 6550, 3) - 0.5
    for cy, rx, ry, lift in ((117, 62, 10, 0.0), (111, 50, 9, 0.7)):
        d = np.hypot((x - mid) / rx, (y - cy) / ry) + n * 0.22
        lev = 2.4 + lift - (x - mid) / rx * 0.9 - (y - cy) / ry * 1.5 + n * 2.4
        part = Cv(w, h)
        lay(part, clean(np.clip(np.floor(lev), 0, 4), 2), MOSS, d < 1)
        over(one, part, LEAF[0])
    over(cv, one)
    g = rng(6555)
    for k in range(26):
        a, b = g.uniform(-1, 1), g.uniform(-0.6, 0.8)
        if math.hypot(a, b) < 0.9:
            petal(cv, round(mid + a * 54), round(114 + b * 9), k)
    # 벼루와 붓, 찻잔
    one = Cv(w, h)
    one.poly([(14, 113), (27, 111), (30, 118), (16, 121)], STEEL[0]).poly([(17, 114), (25, 113), (27, 117), (18, 119)], INK).line([(14, 113), (27, 111)], STEEL[2])
    one.line([(28, 121), (38, 111)], FOX[2], 1).line([(29, 121), (39, 111)], FOX[0], 1).dots([(27, 122), (26, 123), (27, 123), (28, 122)], HAIR[1])
    over(cv, one)
    teacup(cv, 118, 112)
    for a, q, s in ((8, 7, 6560), (141, 7, 6561), (52, 13, 6562), (98, 13, 6563)):
        mossbed(cv, a, 126, q, 3, s)
    one = Cv(w, h)
    for a, b, q, rp in ((8, 122, 3, PINK), (143, 122, 3, PALE), (110, 124, 2, PINK), (47, 124, 2, PALE)):
        blossom(one, a, b, q, rp)
    over(cv, one)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"antler": antler(), "fern": fern(), "stump": stump(), "log": log(), "shrine": shrine(), "seat": seat()} | {f"lamp{k}": lamp(k) for k in range(2)}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

SEAM = 104
GLADE = (240, 74)
# 끝을 은빛으로 두어야 한낮의 볕이 아니라 달빛으로 읽힌다
HAZE = [LEAF[0], LEAF[1], LEAF[2], TEAL[1], TEAL[2], TEAL[3], STEEL[4]]
MOON = (240, 25, 14)


def haze(cv: Cv) -> None:
    """빈터에 고인 달빛과 안개. 가운데가 밝고 가장자리로 갈수록 숲의 어둠에 잠긴다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 44, 8, 6601, 3) - 0.5
    d = np.hypot((x - GLADE[0]) / 2.0, (y - GLADE[1]) * 1.05)
    lay(cv, clean(np.clip(np.floor(6.1 - d / 30 + n * 3.0), 1, 6), 2), HAZE)


def fade(cv: Cv, m: np.ndarray, step: int) -> None:
    """안개 색을 step만큼 옮긴다. 안개에 잠긴 나무의 그림자(-)와 빛줄기(+)에 쓴다"""
    arr = np.array(cv.im)
    out = np.zeros_like(arr)
    for i, c in enumerate(HAZE):
        hit = m & (arr[:, :, :3] == rgba(c)[:3]).all(2)
        out[hit] = rgba(HAZE[max(0, min(len(HAZE) - 1, i + step))])
    cv.paste(Image.fromarray(out, "RGBA"), 0, 0)


def far_woods(cv: Cv) -> None:
    """안개 속에 겹겹이 선 먼 자작나무. 뒤쪽일수록 가늘고 옅다"""
    x, y = mesh(BW, BH)
    g = rng(6610)
    foot = 84 + (fbm(x, y * 0, 18, 9, 6611, 3) - 0.5) * 34
    for step, gap, lo, hi, clear, low in ((-1, 13, 1.0, 2.0, 0, -10), (-1, 21, 2.0, 3.2, 30, 0), (-2, 34, 2.6, 4.0, 74, 10)):
        m, at = np.zeros(x.shape, bool), -4.0
        while at < BW:
            if abs(at - GLADE[0]) > clear:
                q, tilt = g.uniform(lo, hi), g.uniform(-0.05, 0.05)
                c = at + (y - 60) * tilt
                m |= np.abs(x - c) < q
                # 비스듬히 갈라진 가지
                for _ in range(2):
                    b, way, ln = g.uniform(14, 66), g.choice((-1, 1)), g.uniform(10, 24)
                    t = (x - c) * way
                    m |= (t > 0) & (t < ln) & (np.abs(y - (b - t * 0.9)) < q * 0.55 * (1 - t / ln) + 0.5)
            at += gap * g.uniform(0.6, 1.4)
        m &= y < foot + low
        # 밝은 안개 앞에서는 어둡게, 숲의 어둠 속에서는 희끄무레하게 보인다
        dark = (np.array(cv.im)[:, :, :3].astype(int).sum(2) < 260) & (step < -1 or gap > 13)
        fade(cv, m & ~dark, step)
        fade(cv, m & dark, 2 if gap > 21 else 1)


def moon(cv: Cv) -> None:
    """두 뿔 사이에 걸린 달"""
    x, y = mesh(BW, BH)
    d = np.hypot(x - MOON[0], y - MOON[1])
    n = fbm(x, y, 7, 5, 6632, 2)
    # 달무리는 달보다 한 단계 어두워야 달의 둥근 가장자리가 보인다
    lay(cv, (d < MOON[2] + 6 + (n - 0.5) * 3).astype(float), [TEAL[2], TEAL[3]], d < MOON[2] + 17 + (n - 0.5) * 7)
    lay(cv, clean((n < 0.58).astype(float), 2), [PAPER[3], IVORY[3]], d < MOON[2])


def moonbeams(cv: Cv) -> None:
    """잎 사이로 비스듬히 떨어지는 달빛"""
    x, y = mesh(BW, BH)
    for x0, x1, w in ((214, 150, 7), (244, 196, 4), (292, 262, 9), (330, 316, 5), (176, 96, 4)):
        t = (y - 6) / 100
        fade(cv, (t > 0) & (t < 1) & (np.abs(x - (x0 + (x1 - x0) * t)) <= w * (0.6 + 0.7 * t)), 1)


SHADE = [LEAF[0], LEAF[0], LEAF[1], LEAF[1], LEAF[2]]


def stag_body(cv: Cv) -> None:
    """앞을 보고 선 사슴의 긴 다리, 가슴 갈기, 머리"""
    x, y = mesh(cv.w, cv.h)
    cx = 40
    one = Cv(cv.w, cv.h)
    for a, b in ((-9, 72), (9, 72)):
        tube(one, [(cx + a * 0.8, 48, 4.0), (cx + a, 60, 1.8), (cx + a * 0.9, b, 1.7)], SHADE[:2], 6670 + a, 0.6)
    over(cv, one, LEAF[0], True)
    one = Cv(cv.w, cv.h)
    for a in (-5, 5):
        tube(one, [(cx + a, 50, 4.6), (cx + a, 62, 2.2), (cx + a * 0.94, 72, 1.8), (cx + a * 0.94, 76, 2.6)], SHADE, 6680 + a, 0.6)
    foliage(one, [(cx, 45, 13, 11, -0.12)], SHADE, 6672, ragged=0.16, cell=(1.6, 5))
    over(cv, one, LEAF[0], True)
    # 목에서 가슴으로 흘러내린 갈기
    one = Cv(cv.w, cv.h)
    half = np.interp(y, [18, 24, 31, 38, 46, 56], [6, 9, 11, 10.5, 7.4, 0.5]) + (fbm(x, y, 2, 4, 6674, 2) - 0.5) * 3
    lay(one, clean(np.clip(np.floor(3.4 - (x - cx) / half * 1.6 + (fbm(x, y, 1.5, 7, 6675, 2) - 0.5) * 3), 0, 4)), [LEAF[1], LEAF[2], LEAF[2], LEAF[3], LEAF[3]], (np.abs(x - cx) <= half) & (y >= 18) & (y <= 56))
    over(cv, one, LEAF[0], True)
    one = Cv(cv.w, cv.h)
    for way in (-1, 1):
        t = ((x - cx) * way - 5) / 15
        # 뿔 아래로 비스듬히 처져야 뿔과 따로 보인다
        mid = 15 + t * 2.5
        lay(one, (y > mid + 0.5).astype(float), [LEAF[2], LEAF[0]], (t > 0) & (t < 1) & (np.abs(y - mid) < 3.4 * np.sin(np.clip(t, 0, 1) ** 0.8 * math.pi) ** 0.8))
    half = np.interp(y, [7, 10, 16, 23, 29, 31], [3, 6.4, 6.4, 4, 3.4, 2.2])
    lay(one, np.clip(np.floor(3.0 - (x - cx) / half * 1.7), 0, 4), [LEAF[0], LEAF[0], LEAF[1], LEAF[1], LEAF[2]], (np.abs(x - cx) <= half) & (y >= 7) & (y <= 31))
    one.rect(cx - 2, 28, 5, 2, INK).rect(cx - 1, 30, 3, 1, INK)
    over(cv, one, LEAF[0], True)
    for a in (-5, 4):
        cv.rect(cx + a, 16, 2, 2, BRASS[3]).px(cx + a + (a < 0), 16, WHITE)


def great_stag(cv: Cv) -> None:
    """빈터에 선 사슴의 그림자. 뿔이 둘레의 나뭇가지와 얽혀 어디까지가 뿔인지 모른다"""
    cx = GLADE[0]
    # 양옆 나무에서 뻗어 와 뿔과 만나는 가지
    for k, way in enumerate((-1, 1)):
        for i, pts in enumerate(([(168, 44, 4.6), (136, 34, 3.6), (108, 34, 2.6), (90, 24, 1.8), (82, 12, 1.0)], [(128, 34, 2.4), (118, 22, 1.8), (120, 8, 1.2)], [(110, 34, 2.0), (98, 42, 1.4), (88, 42, 0.8)],
                                  [(150, 38, 2.6), (142, 54, 1.8), (128, 60, 0.9)])):
            limb(cv, [(cx + way * a + (way > 0) * (a > 84) * 6, b + (way > 0) * (a > 84) * 5, q) for a, b, q in pts], SHADE, 6640 + k * 5 + i, 0.8, None)
        # 뿔은 이마에서 바깥으로 휘어 오르고 갈래마다 위로 뻗는다
        for i, pts in enumerate(([(4, 39, 2.4), (12, 37, 2.6), (24, 35, 2.7), (37, 29, 2.5), (47, 19, 2.0), (50, 8, 0.9)], [(15, 37, 2.0), (20, 29, 1.7), (19, 18, 0.8)], [(28, 34, 2.1), (31, 22, 1.8), (28, 10, 0.8)],
                                 [(40, 27, 2.1), (54, 25, 1.7), (64, 15, 0.8)], [(33, 32, 2.0), (48, 37, 1.6), (62, 35, 1.2), (72, 28, 0.7)])):
            limb(cv, [(cx + way * a, b, q) for a, b, q in pts], SHADE, 6650 + k * 6 + i, 0.8, None)
    within(cv, cx - 40, 30, 80, 80, stag_body)
    # 뿔 끝에 핀 꽃
    for k, (a, b) in enumerate(((50, 9), (46, 20), (19, 18), (28, 11), (31, 23), (64, 15), (54, 26), (72, 28), (37, 30), (25, 35), (90, 24), (82, 13), (119, 9), (108, 33), (88, 42), (130, 33))):
        for way in (-1, 1):
            q = (3, 2, 2)[(k + (way > 0)) % 3]
            blossom(cv, cx + way * a, b + (way > 0) * (k % 3 - 1), q, PINK if (k + way) % 3 else PALE)


def mist(cv: Cv) -> None:
    """땅에 깔려 발치를 가리는 안개 뭉치. 가운데일수록 밝고 짙다"""
    x, y = mesh(BW, BH)
    g = rng(6625)
    puffs = [(float(a), g.uniform(92, 104), g.uniform(12, 26), g.uniform(3.0, 5.5)) for a in g.normal(GLADE[0], 92, 46)]
    # 사슴의 네 발은 모두 안개에 잠긴다
    puffs = sorted(puffs + [(224.0, 101.0, 24.0, 6.0), (258.0, 101.5, 26.0, 6.4), (240.0, 103.0, 30.0, 6.0)], key=lambda q: q[1])
    n = fbm(x, y, 5, 3, 6626, 2) - 0.5
    for a, b, rx, ry in puffs:
        d = np.hypot((x - a) / rx, (y - b) / ry) + n * 0.5
        near = abs(a - GLADE[0]) < 90
        lay(cv, ((y - b) / ry + (x - a) / rx * 0.4 + n < -0.1).astype(float), [TEAL[2], TEAL[3]] if not near else [TEAL[3], STEEL[4]], (d < 1) & (y < SEAM + 2))


def brush_line(cv: Cv) -> None:
    """빈터 가장자리의 고사리와 덤불. 가운데는 틔운다"""
    g = rng(6680)
    for y0, ramp in ((SEAM - 5, [LEAF[1], LEAF[1], LEAF[2], LEAF[2], LEAF[3]]), (SEAM, MOSS)):
        blobs = []
        for a in range(-6, BW + 10, 9):
            open_ = math.exp(-(((a - GLADE[0]) / 74) ** 2))
            s = g.uniform(5, 10) * (1 - open_ * 0.75)
            if s > 3:
                blobs.append((a + g.uniform(-3, 3), y0 + open_ * 5 + g.uniform(-2, 3), s * 1.25, s * 0.8, g.uniform(-0.12, 0.1)))
        within(cv, 0, 80, BW, 40, lambda c: foliage(c, [(a, b - 80, *q) for a, b, *q in blobs], ramp, 6681 + y0, flat=0.7))


def ground(cv: Cv) -> None:
    """달빛이 고인 이끼땅. 가운데는 밝기가 같은 두 빛깔만 쓴다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    side = np.clip(np.hypot((x - 240) / 250, (y - 168) / 100), 0, 1.4)
    seam = SEAM - 1 + np.round(fbm(x, x * 0, 6, 9, 6701, 2) * 3)
    n = fbm(u, v, 24, 5, 6702, 3) - 0.5
    moss = fbm(u, v, 34, 4, 6703, 3)
    lev = 2.9 + n * (0.5 + side * 1.6) - np.clip(side - 0.60, 0, 1) * 4.6
    lev = clean(np.clip(np.floor(np.where(y < seam + 2, lev - 1, lev)), 0, 2), 3)
    where = y >= seam
    lay(cv, lev, [LEAF[1], LEAF[2], LEAF[3]], where)
    lay(cv, lev, [LEAF[1], GRASS[3], GRASS[4]], where & (clean((moss > 0.58).astype(float), 2) > 0))
    pool = 1 - np.hypot((x - GLADE[0]) / 170, (y - 104) / 40)
    lit = clean((fbm(u, v, 14, 1.4, 6704, 2) * 0.9 + pool * 0.55 > 0.86).astype(float), 2) > 0
    lay(cv, x * 0, [LEAF[4]], where & lit & (pool > 0) & (y > seam + 1))
    lay(cv, x * 0, [TEAL[2]], where & (clean((fbm(u, v, 11, 1.1, 6705, 2) + pool * 0.4 > 0.98).astype(float), 2) > 0) & (pool > 0) & (y > seam + 1))
    g = rng(6710)
    for k in range(260):
        px, py = int(g.integers(2, BW - 8)), int(g.integers(109, BH - 4))
        mid = 70 < px < 410 and py > 112
        if mid and g.random() < 0.70:
            continue
        w = 2 + int((py - 70) / 50 + g.random())
        if k % 3:
            cv.rect(px + 1, py - 1, w - 1, 1, LEAF[4] if not mid else GRASS[5]).rect(px, py, w + 1, 1, GRASS[3])
        else:
            cv.rect(px, py, w, 1, PAPER[0] if k % 2 else BRASS[1]).rect(px + 1, py + 1, w - 1, 1, GRASS[3])
    # 꽃잎은 가장자리에 많고 가운데에는 드물다
    for k in range(210):
        px, py = int(g.integers(2, BW - 4)), int(g.integers(108, BH - 4))
        if 90 < px < 390 and py > 114 and g.random() < 0.82:
            continue
        cv.rect(px, py + 1, 2, 1, GRASS[3])
        petal(cv, px, py, k, k % 3 == 0)
        if py > 170 and k % 2:
            petal(cv, px + 1, py - 1, k + 1)


MISTY = [TEAL[1], TEAL[2], STEEL[2], TEAL[3], STEEL[3]]
COOL = [STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]]


def stand(cv: Cv, cx: float, foot: float, r: float, seed: int, ramp: list[str], mark: str, edge: str, lean: float = 0.0, **kw) -> None:
    """배경의 자작나무 한 그루. 뿌리가 땅을 움켜쥔다"""
    half = int(r * 2.2 + abs(lean) + 3)
    one = Cv(half * 2, int(foot) + 7)
    for a, b, q in ((-1.0, 2, 0.42), (1.0, 1, 0.42), (-0.2, 4, 0.46)):
        tube(one, [(half + a * r * 0.4, foot - r * 1.5, r * 0.5), (half + a * r * 1.1, foot - r * 0.3, r * q), (half + a * r * 1.9, foot + b, r * 0.14)], ramp[:4], seed + b, 0.6)
    birch(one, [(half + lean, 0, r * 0.86), (half + lean * 0.4, foot * 0.5, r * 0.94), (half, foot - r, r * 1.06), (half, foot + 1, r * 1.3)], seed, ramp, mark, **kw)
    # 발치는 껍질이 거칠고 어둡다
    x, y = mesh(one.w, one.h)
    n = fbm(x, y, 2, 7, seed + 9, 2)
    lay(one, (n > 0.6).astype(float), [mark, ramp[0]], alpha(one) & (y > foot - r * 1.6 * n - r * 0.1) & (n > 0.42))
    within(cv, int(cx) - half, 0, one.w, one.h, lambda c: over(c, one, edge, True))


def canopy(cv: Cv) -> None:
    """머리 위의 잎 지붕. 가운데는 얇게 틔우고 맨 위는 한 빛깔로 끝낸다"""
    g = rng(6720)
    for y0, deep, ramp in ((4, 50, [LEAF[0], LEAF[1], LEAF[1], LEAF[2], LEAF[2]]), (0, 34, [LEAF[0], LEAF[1], LEAF[2], LEAF[2], LEAF[3]])):
        blobs = []
        for a in range(-8, BW + 14, 12):
            out = np.clip((abs(a - GLADE[0]) - 60) / 180, 0, 1) ** 1.2
            for j in range(1 + int(out * 2.4)):
                s = g.uniform(8, 14)
                blobs.append((a + g.uniform(-5, 5), y0 - 5 + out * deep * (1 - j * 0.42) + g.uniform(-3, 3), s * 1.2, s * 0.8, g.uniform(-0.16, 0.06)))
        blobs.sort(key=lambda b: b[1])
        within(cv, 0, 0, BW, 72, lambda c: foliage(c, blobs, ramp, 6721 + deep, ragged=0.42, cell=(2.4, 2.0), rough=0.55))
    x, y = mesh(BW, BH)
    lay(cv, x * 0, [LEAF[0]], y < 2 + np.round(fbm(x, y * 0, 5, 9, 6725, 2) * 5))


def bough(cv: Cv, flip: bool) -> None:
    """앞으로 늘어진 매화 가지. 양옆이 거울처럼 같아 보이지 않게 모양을 달리한다"""
    one = Cv(BW, BH)
    limbs, blooms = ([
        ([(-6, 34, 6), (24, 42, 5), (58, 38, 4), (92, 46, 3), (124, 40, 2), (146, 46, 1)], [(40, 40, 3), (56, 54, 2.4), (76, 60, 1.6), (90, 70, 0.9)], [(78, 42, 2.4), (92, 30, 1.8), (110, 24, 1)],
         [(14, 40, 3), (20, 60, 2.2), (32, 72, 1.4), (34, 84, 0.8)]),
        [(146, 46, 8, 5), (124, 40, 9, 6), (110, 24, 10, 6), (90, 69, 7, 6), (74, 57, 8, 5), (98, 44, 9, 5), (58, 36, 10, 6), (34, 83, 6, 6), (28, 68, 7, 5), (22, 40, 10, 6), (44, 46, 7, 5), (4, 34, 9, 8)]],
        [([(-6, 58, 5.4), (18, 50, 4.6), (44, 32, 3.8), (70, 26, 2.8), (100, 32, 1.8), (118, 28, 0.9)], [(26, 46, 2.8), (46, 52, 2.2), (62, 48, 1.4), (74, 54, 0.8)], [(8, 52, 3), (14, 70, 2), (10, 86, 0.9)]),
         [(118, 28, 9, 6), (98, 32, 9, 5), (76, 26, 10, 7), (75, 54, 9, 6), (58, 49, 8, 5), (46, 32, 11, 7), (22, 48, 9, 6), (11, 86, 7, 7), (13, 70, 6, 5), (2, 56, 8, 7)]])[flip]
    for k, pts in enumerate(limbs):
        limb(one, pts, PLUM, 6730 + k + flip * 5, 1.0)
    sprinkle(one, blooms, 6740 + flip, 5.4, (3, 2, 3, 4), (PINK, PALE, PINK))
    if flip:
        one = one.flip()
    over(cv, one, INK, True)


def lantern(cv: Cv, x: int, y: int, ln: int) -> None:
    """가지에 건 꽃초롱"""
    one = Cv(BW, BH)
    one.rect(x, y - ln, 1, ln, RED[1]).rect(x - 2, y, 5, 1, TEAL[1]).oval(x - 4, y + 1, 9, 10, FOX[2]).oval(x - 3, y + 2, 7, 8, FIRE[3]).oval(x - 2, y + 3, 4, 5, FIRE[4]).rect(x - 2, y + 11, 5, 1, TEAL[1])
    one.dots([(x, y + 4), (x - 1, y + 6), (x + 1, y + 6)], RED[3]).rect(x, y + 12, 1, 4, RED[2]).px(x + 1, y + 13, RED[3])
    over(cv, one, INK, True)


def bg() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    haze(cv)
    far_woods(cv)
    # 빛줄기는 안개와 같은 색을 모두 옮기므로 사슴보다 먼저 긋는다
    moonbeams(cv)
    moon(cv)
    great_stag(cv)
    mist(cv)
    for cx, foot, r, lean in ((168, 99, 3.0, -3), (312, 99, 3.2, 3), (140, 101, 3.8, 2), (343, 101, 3.6, -3)):
        stand(cv, cx, foot, r, 6630 + int(cx), MISTY, TEAL[1], LEAF[2], lean, gap=6)
    brush_line(cv)
    ground(cv)
    for cx, foot, r, lean in ((116, 107, 6.0, -5), (361, 106, 5.2, 7), (402, 114, 8.2, -4), (82, 112, 7.2, 3)):
        stand(cv, cx, foot, r, 6630 + int(cx), COOL, HAIR[0], LEAF[0], lean, gap=6, knots=1)
    for cx, foot, r, lean in ((33, 142, 15, -8), (450, 138, 14, 7)):
        stand(cv, cx, foot, r, 6630 + int(cx), BIRCH, HAIR[0], INK, lean, gap=9, knots=3, peel=PAPER[2])
    canopy(cv)
    bough(cv, False)
    bough(cv, True)
    for a, b, ln in ((60, 60, 18), (106, 56, 10), (430, 70, 18), (388, 45, 12)):
        lantern(cv, a, b, ln)
    # 나무 발치의 이끼와 고사리
    for k, (a, b, q) in enumerate(((12, 144, 16), (52, 147, 14), (432, 143, 14), (470, 141, 14))):
        within(cv, a - 20, b - 8, 40, 16, lambda c: mossbed(c, 20, 8, q, 4.4, 6750 + k))
    for a, b in ((54, 148), (6, 150), (426, 145), (474, 146)):
        for q, h in ((-13, 9), (13, 9), (-6, 14), (7, 13)):
            within(cv, a - 24, b - 24, 48, 28, lambda c: bracken(c, 24, 24, q, h, [LEAF[1], LEAF[2], LEAF[3], LEAF[4], HEAL[2]], 3.8))
    # 흩날리는 꽃잎
    g = rng(6760)
    for k in range(90):
        px, py = int(g.integers(4, BW - 4)), int(g.triangular(16, 70, 150))
        if 70 < px < 410 and py > 108 or abs(px - GLADE[0]) < 12 and 34 < py < 64:
            continue
        petal(cv, px, py, k, k % 4 == 0)
    # 앞쪽 귀퉁이
    for one, px, py in ((shrine(), 8, 156), (lamp(1), 440, 148), (antler(), 432, 201), (fern(), -9, 211), (stump(), 26, 197), (fern(), 455, 214)):
        cv.oval(px, py + one.h - 4, one.w, 6, LEAF[1])
        paste_in(cv, one, px, py)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]


def mob(k: int) -> Image.Image:
    """이 사냥터의 몹. 아직 그려지지 않았으면 개미 둑의 몹을 세운다"""
    name = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_anthill.png"
    return cell(name, 0, k % (Image.open(OUT / name).height // 48), 48, 48)


def lord(row: int = 0) -> tuple[Image.Image, int, int]:
    """왕의 첫 장과 발이 닿는 자리"""
    name = "boss_flowerstag" if (SHEETS / "boss_flowerstag.json").exists() else "boss_reishi"
    box = json.loads((SHEETS / f"{name}.json").read_text(encoding="utf-8"))
    return cell(f"{name}.png", 0, row, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(6900)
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
        ("seat", 11, 3), ("lamp0", 5, 2), ("lamp1", 15, 5), ("lamp0", 3, 7), ("fern", 5, 4), ("log", 15, 8), ("antler", 3, 5), ("stump", 7, 3), ("shrine", 16, 6),
        ("fern", 12, 9), ("antler", 13, 10), ("stump", 6, 9), ("log", 5, 8), ("lamp1", 11, 10), ("fern", 14, 7))]
    put.append((chest(False).im, 11, 7))
    put += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 5), (9, 7), (6, 6), (7, 8)))]
    put += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (8, 10), (15, 9), (4, 7)))]
    boss, ox, oy = lord()
    if king:
        put.append((boss, 11, 4))
    for im, i, j in sorted(put, key=lambda q: q[2]):
        px, py = i * T + 12, (j + 2) * T + 21
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        elif im is boss:
            shade_oval(cv, px, py, 60, 12)
            paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
            continue
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(back: Cv, king: int) -> Cv:
    """king이 0보다 작으면 몹 다섯, 아니면 그 줄의 왕과 봉오리 셋"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), 32, 61, px, py) for k, (px, py) in enumerate(((198, 176), (196, 226), (132, 138), (128, 206)))]
    if king >= 0:
        who.append((*lord(king), 336, 200))
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((4, 262, 150), (5, 254, 196), (6, 268, 230))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2)) for i in range(n)}
PROP_SIZES = {"antler": (42, 36), "fern": (40, 30), "stump": (38, 42), "lamp0": (26, 46), "lamp1": (26, 46), "log": (50, 28), "shrine": (36, 44), "seat": SEAT}


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥과 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 9), rng(6950)
    for j in range(9):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 15 else f"{ID}_top{r.integers(2)}"], i * T, j * T)
    return cv


def gather(out: Path, names: list[str]) -> None:
    """미리보기를 두 줄로 모아 한 장(all.png)에 담는다"""
    ims = [Image.open(out / f"{n}.png") for n in names]
    cols = [ims[:len(ims) // 2], ims[len(ims) // 2:]]
    big = Image.new("RGB", (sum(max(i.width for i in c) + 12 for c in cols), max(sum(i.height + 12 for i in c) for c in cols)), rgba(LEAF[0])[:3])
    x = 0
    for c in cols:
        y = 0
        for im in c:
            big.paste(im, (x, y))
            y += im.height + 12
        x += max(i.width for i in c) + 12
    big.save(out / "all.png")


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=LEAF[3])
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_seat.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, -1).im, out / "battle.png", 3)
        preview(battle(back, 0).im, out / "battle_king.png", 3)
        preview(battle(back, 1).im, out / "battle_bare.png", 3)
        preview(plain_field(ts).im, out / "field.png", 2)
        gather(out, ["map", "map_seat", "tiles", "battle", "battle_king", "props"])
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
