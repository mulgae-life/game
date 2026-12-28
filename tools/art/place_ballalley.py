"""짚공 골목(ballalley)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_ballalley.py [미리보기 폴더]
- 출력: public/assets/의 tiles_ballalley·props_ballalley(png)와 bg_ballalley.png, tools/art/sheets/의 json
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
from place_dunes import curve, scatter
from place_granary import turned
from place_lanternyard import like, paint
from place_mudflat import plankpoly, wide_bg
from place_pinepass import braid, over
from region_goblin import cell, shade_oval
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ink, lay, mesh, paste_in, rng, tube, worley

STEEL, IVORY, NIGHT, BLUE, ROCK = PAL["steel"], PAL["ivory"], PAL["night"], PAL["blue"], PAL["rock"]
HAIR, DIRT, PAPER, BRASS, RED = PAL["hair"], PAL["dirt"], PAL["paper"], PAL["brass"], PAL["red"]
FIRE, FOX, LACQ, SKIN, ROSE = PAL["fire"], PAL["fox"], PAL["lacquer"], PAL["skin"], PAL["rose"]
TEAL, PURPLE, LEAF, GRASS = PAL["teal"], PAL["purple"], PAL["leaf"], PAL["grass"]
GLOW, WHITE = PAL["glow"][0], "#ffffff"

ID = "ballalley"
SEAT = (160, 146)

# 어두운 색에서 밝은 색 순서
GOLD = [DIRT[0], SKIN[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
WOOD = [LACQ[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
OLDWOOD = [HAIR[0], HAIR[1], HAIR[2], HAIR[3], ROCK[4], ROCK[5]]
GIWA = [NIGHT[1], STEEL[0], NIGHT[2], STEEL[1], STEEL[2], STEEL[3]]
ONGGI = [LACQ[0], LACQ[1], SKIN[0], SKIN[1], SKIN[2]]
# 흙담. 볕 받은 쪽은 누렇고 그늘진 쪽은 보랏빛으로 식는다
CLAY = [SKIN[0], DIRT[2], DIRT[3], DIRT[4], DIRT[5], FOX[3]]
CLAY_SH = [HAIR[1], HAIR[2], HAIR[2], HAIR[3], HAIR[3], IVORY[0]]
COB = [ROCK[2], IVORY[0], IVORY[1], ROCK[5], IVORY[2]]
# 그늘의 돌까지 짙은 보라로 쓰면 담이 얼룩무늬로 읽힌다
COB_SH = [ROCK[2], HAIR[2], IVORY[0], IVORY[0], IVORY[1]]
GROUND = ROCK[4]
SAEK = [(RED[1], RED[2], RED[3]), (BRASS[1], BRASS[2], BRASS[3]), (BLUE[1], BLUE[2], BLUE[3]), (STEEL[4], IVORY[3], WHITE), (TEAL[0], TEAL[1], TEAL[2])]

Pt = tuple[float, float]


# ---------------------------------------------------------------- 붓

def strawball(cv: Cv, cx: float, cy: float, r: float, seed: int, line: str | None = INK) -> None:
    """새끼를 이리저리 감아 만든 짚공. 감긴 새끼가 공의 둥근 면을 따라 휜다"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / r, (y - cy) / r
    d = np.hypot(nx, ny)
    m = d < 1
    nz = np.sqrt(np.clip(1 - d * d, 0, 1))
    lit = -0.50 * nx - 0.62 * ny + 0.60 * nz
    lev = 1.5 + lit * 2.9 + (fbm(x + y, y, 2.2, 1.4, seed, 1) - 0.5) * 1.0
    q = rng(seed)
    turn = q.random() * math.pi
    if r >= 5:
        # 작은 공에 여러 가닥을 감으면 얼룩덜룩한 돌로 보인다
        w = min(0.36, 2.7 / r)
        n = 3 if r < 9 else 5 if r < 15 else 7
        gap = 0.7 if r < 9 else 1.4
        for k in range(n):
            # 새끼 한 바퀴가 도는 축. 앞쪽에서 서로 엇갈리게 고루 돌려 놓는다
            a = turn + k * math.pi * 0.618 * 1.3
            tilt = (0.10, 0.42, -0.34, 0.62, -0.58, 0.24, -0.16)[k]
            ax = np.array([math.cos(a) * math.cos(tilt), math.sin(a) * math.cos(tilt), math.sin(tilt)])
            e1 = np.cross(ax, [0.3, 0.2, 0.93])
            e1 /= np.linalg.norm(e1)
            e2 = np.cross(ax, e1)
            t = (nx * ax[0] + ny * ax[1] + nz * ax[2]) / w
            along = np.arctan2(nx * e2[0] + ny * e2[1] + nz * e2[2], nx * e1[0] + ny * e1[1] + nz * e1[2]) * r
            on = m & (np.abs(t) < 1)
            ph = (along / 3.6 + t * 0.42) % 1
            lev = np.where(on, 2.5 + lit * 2.6 - (ph < 0.24) * 1.3 + (ph > 0.6) * 0.4, lev)
            rim_ = m & (np.abs(t) >= 1) & (np.abs(t) < 1 + 1.0 / (w * r))
            lev = np.where(rim_, np.minimum(lev - gap, 2.4 + (r < 9)), lev)
    one = like(cv)
    lay(one, np.clip(np.floor(lev), 0, 5), GOLD, m)
    # 삐져나온 짚올
    if r >= 7:
        for _ in range(round(r * 0.6)):
            a = q.random() * 2 * math.pi
            for s in range(2 + int(q.integers(0, 2))):
                one.px(round(cx + math.cos(a) * (r - 1 + s) + s * 0.6), round(cy + math.sin(a) * (r - 1 + s)), GOLD[4] if math.sin(a) < 0.2 else GOLD[2])
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def paw(cv: Cv, x: int, y: int, c: str, big: bool = False) -> None:
    """개 발자국"""
    if big:
        cv.grid(x, y, [".oo..oo..", ".oo..oo..", "o......oo", "oo.oo..oo", "..oooo...", ".oooooo..", ".oo..oo.."], {"o": c})
    else:
        cv.grid(x, y, [".o.o.", "o...o", "..o..", ".ooo."], {"o": c})


def persimmon(cv: Cv, x: int, y: int, r: int = 3, line: str | None = INK) -> None:
    """감 하나. 꼭지가 위에 있다"""
    one = like(cv)
    if r >= 3:
        one.grid(x - 3, y - 3, ["..lgl..", ".ohloo.", "ohyoood", "ohooood", "oooooddd"[:7], ".ooddd."], {"o": FIRE[2], "h": FIRE[3], "y": FIRE[4], "d": FIRE[1], "l": LEAF[2], "g": LEAF[1]})
    elif r == 2:
        one.grid(x - 2, y - 2, [".l..", "ohoo", "oood", ".dd."], {"o": FIRE[2], "h": FIRE[3], "d": FIRE[1], "l": LEAF[2]})
    else:
        one.grid(x - 1, y - 1, ["ho", "od"], {"o": FIRE[2], "h": FIRE[3], "d": FIRE[1]})
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def roof(cv: Cv, cx: float, top: float, eave: float, ht: float, hb: float, lift: float, pitch: float, seed: int, line: str | None = INK, shade: float = 0.0,
         ridge: float = 3.0, ramp: Sequence[str] = GIWA) -> None:
    """앞에서 본 기와지붕. 수키와의 골이 부챗살로 퍼지고 양 끝이 들렸다. 용마루에는 흰 회를 발랐다"""
    x, y = mesh(cv.w, cv.h)
    s0 = (x - cx) / hb
    up = lift * np.abs(np.clip(s0, -1, 1)) ** 2.6
    y0, y1 = top - lift * 0.28 * np.abs(np.clip((x - cx) / ht, -1, 1)) ** 2, eave - up
    v = (y - y0) / np.maximum(y1 - y0, 1)
    half = ht + (hb - ht) * np.clip(v, 0, 1) ** 1.35
    m = (np.abs(x - cx) <= half) & (v >= 0) & (v <= 1)
    n = max(3, round(hb / pitch))
    u = (x - cx) / half * n + 0.5
    c = u - np.floor(u)
    col = np.floor(u).astype(int)
    tone = rng(seed).random(256)[(col + 128) % 256] - 0.5
    wide = half / n
    # 굵은 수키와는 왼쪽이 밝고, 사이의 골에는 암키와가 층층이 겹친다
    round_ = c < 0.56
    row = (v * (eave - top) / 5.0 + tone * 2.0) % 1
    lev = np.where(round_, 3.9 - c * 4.2, 0.9 + (row > 0.55) * 0.9) + tone * 0.7 - v * 0.3 - shade - np.clip((x - cx) / hb, 0, 1) * 0.6
    lev = np.where(round_ & (row < 0.14) & (wide > 2.4), lev - 1.0, lev)
    one = like(cv)
    lay(one, np.clip(np.floor(lev), 0, 5), list(ramp), m)
    # 용마루
    if ridge:
        rm = (np.abs(x - cx) <= ht + 1) & (y >= y0 - ridge) & (y < y0 + ridge * 0.5)
        lay(one, np.clip(np.floor((y - y0 + ridge) / (ridge * 1.5) * 3.2), 0, 2), [ramp[4], ramp[2], ramp[1]], rm)
        if ridge >= 3:
            lay(one, x * 0, [IVORY[2] if not shade else IVORY[1]], rm & (np.round(y - y0 + ridge * 0.4) == 0))
    # 처마 끝의 막새
    if pitch >= 4:
        for k in range(-n, n + 1):
            for q in (0.28,):
                a = cx + (k - 0.5 + q) / n * hb
                if abs(a - cx) > hb - 1:
                    continue
                b = eave - lift * abs((a - cx) / hb) ** 2.6
                rr = 1.6 if pitch < 7 else 2.3
                dd = np.hypot(x - a, y - b)
                lay(one, (dd < rr * 0.5) + 0.0, [ramp[3], ramp[5]], dd < rr)
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def rubble(cv: Cv, m: np.ndarray, seed: int, shade: np.ndarray | bool = False, size: float = 8.0, bias: np.ndarray | float = 0.0, u: np.ndarray | None = None, v: np.ndarray | None = None,
           fill: float = 0.8, foot: float | None = None, bare: np.ndarray | None = None) -> None:
    """돌을 박은 흙담의 면. u, v는 담 위의 좌표이고 foot 아래는 굵은 주춧돌이다"""
    ys, xs = np.nonzero(m)
    if len(ys) == 0:
        return
    box = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    x, y = mesh(cv.w, cv.h)
    u, v = (x if u is None else u)[box], (y if v is None else v)[box]
    mb, dark = m[box], (np.zeros(m.shape, bool) if shade is False else shade)[box]
    bb = (np.zeros(m.shape) + bias)[box]
    r = rng(seed)
    n = fbm(u + 90, v + 40, size * 1.6, size * 0.45, seed + 1, 2) - 0.5
    clay = 3.35 + n * 2.3 + bb
    stone, sl = np.zeros(u.shape, bool), np.zeros(u.shape)
    layers = [(size * 1.15, size * 0.82, 0.0, np.ones(u.shape, bool))]
    if foot is not None:
        low = v >= foot
        layers = [(size * 1.15, size * 0.82, 0.0, ~low), (size * 1.7, size * 1.25, foot, low)]
    for k, (cw, ch, off, zone) in enumerate(layers):
        jx, jy = (r.random((32, 32)) - 0.5) * 0.5, (r.random((32, 32)) - 0.5) * 0.4
        have, tone = r.random((32, 32)) < (fill if k == 0 else 0.96), r.random((32, 32)) - 0.5
        rad = (0.32 + r.random((32, 32)) * 0.16) * (1.0 if k == 0 else 1.18)
        ci, cj, f1, _, dx, dy = worley(u / cw, (v - off) / ch, jx, jy)
        at = zone & have[cj, ci]
        if bare is not None:
            at &= ~bare[box]
        rr = rad[cj, ci]
        on = at & (f1 < rr)
        sl = np.where(on, 2.5 - dx * 2.6 - dy * 3.6 + tone[cj, ci] * 1.7 + bb * 0.8, sl)
        stone |= on
        clay = np.where(at & (f1 >= rr) & (f1 < rr + 0.13) & (dx + dy > 0.05), clay - 1.5, clay)
        clay = np.where(at & (f1 >= rr) & (f1 < rr + 0.09) & (dx + dy < -0.2), clay + 0.5, clay)
        if k == 1:
            # 흙만 바른 자리까지 낮추면 그림자 속에 네모난 얼룩이 남는다
            clay = np.where(zone & ~on & (True if bare is None else ~bare[box]), clay - 0.7, clay)
    if bare is not None:
        clay = np.where(bare[box] & dark, np.maximum(clay, 2.8), clay)
    whole = np.zeros(m.shape, bool)

    def put(lev: np.ndarray, ramp: Sequence[str], where: np.ndarray, soft: bool) -> None:
        full, w2 = np.zeros(m.shape), whole.copy()
        full[box], w2[box] = clean(np.clip(np.floor(lev), 0, len(ramp) - 1)) if soft else np.clip(np.floor(lev), 0, len(ramp) - 1), where & mb
        lay(cv, full, list(ramp), w2)
    put(clay, CLAY, ~stone & ~dark, True)
    put(sl, COB, stone & ~dark, True)
    # 그늘에서는 흙과 돌의 차이를 줄인다. 그래야 담에 비친 그림자가 한 덩어리로 읽힌다
    put(3.4 + (clay - 3.4) * 0.6, CLAY_SH, ~stone & dark, True)
    put(sl, COB_SH, stone & dark, True)


# ---------------------------------------------------------------- 타일

def soil(var: int, plain: bool = False) -> Cv:
    """아이들과 개가 다져 놓은 고른 흙 골목. 누렁이와 부침개가 묻히지 않게 잿빛이 도는 흙이다"""
    cv = Cv(T, T).rect(0, 0, T, T, GROUND)
    # 옆 타일로 넘어가는 얼룩은 모든 번호가 같다. 없으면 타일 사이가 비어 줄이 선다
    for x, y, ln in ((20, 3, 7), (21, 11, 6), (19, 18, 8)):
        for k in range(ln):
            cv.px((x + k) % T, y, DIRT[3])
            if 1 < k < ln - 2:
                cv.px((x + k) % T, y + 1, DIRT[3])
    for x, y, i in scatter(31005, var, 5.2, 9, 3, 7 + var % 3):
        ln = 4 + i % 5
        cv.rect(x, y + 1, ln, 1, DIRT[3])
        if i % 3:
            cv.rect(x + 1, y, ln - 2, 1, DIRT[3])
    for x, y, i in scatter(31007, var, 7.4, 6, 2, 3 + var % 3):
        # 눌린 흙덩이. 밝은 윗면과 그늘이 붙어 다닌다
        ln = 3 + i % 3
        cv.rect(x, y, ln, 1, ROCK[5] if i % 2 else HAIR[3]).rect(x + 1, y + 1, ln - 1, 1, HAIR[3])
    if not plain and var == 3:
        cv.grid(14, 13, [".h.", "hmd", ".d."], {"h": ROCK[5], "m": IVORY[1], "d": ROCK[3]})
    if not plain and var == 5:
        for k in range(6):
            cv.px(5 + k, 9 + k // 2, DIRT[4] if k % 3 else DIRT[5])
    return cv


def extra(var: int) -> Cv:
    cv = soil(6 + var, plain=True)
    if var == 0:
        # 개 발자국 셋. 비스듬히 걸어간다
        for a, b in ((2, 15), (12, 9), (5, 1)):
            paw(cv, a + 1, b + 1, ROCK[5], True)
            paw(cv, a, b, HAIR[2], True)
        return cv
    # 분필로 그은 동그라미와 그 안에 굴러든 짚공 하나
    x, y = mesh(T, T)
    d = np.hypot((x - 11.5) / 10.6, (y - 12.5) / 8.8)
    worn = fbm(x, y, 3, 3, 31020, 2) > 0.36
    lay(cv, (worn > 0) + 0.0, [IVORY[2], IVORY[3]], (np.abs(d - 0.92) < 0.085) & (worn | (x > 14)))
    cv.oval(9, 14, 11, 5, HAIR[2])
    strawball(cv, 12.5, 11.5, 5.4, 31022)
    return cv


def wall_top(var: int) -> Cv:
    """담 위에 얹은 기와. 넓은 암키와가 엇갈려 겹치고 이끼와 감잎이 앉았다. 골을 곧게 그으면 배관으로 보인다"""
    cv = Cv(T, T).rect(0, 0, T, T, STEEL[0])
    r = rng(31100, var)
    # 끝에 걸치는 기와의 빛깔은 두 번호가 같다
    com = rng(31101)
    for row in range(4):
        for c in range(2):
            x0, y0 = c * 12 + (row % 2) * 6, row * 6
            q = (com if x0 + 12 > T else r).random()
            body = STEEL[0]
            for j in range(6):
                pad = (0, 0, 0, 0, 1, 3)[j]
                cv.rect(x0 + pad, y0 + j, 12 - pad * 2, 1, body)
                if x0 + 12 > T:
                    cv.rect(x0 + pad - T, y0 + j, 12 - pad * 2, 1, body)
            # 이 빠진 기와는 옆 테가 없다. 옆 테를 모두 빼면 물결로 보인다
            for i, j in ((0, 1), (0, 2), (0, 3), (1, 4), (2, 5), (3, 5), (8, 5), (9, 5), (10, 4), (11, 3))[3 if q < 0.25 else 0:]:
                cv.px((x0 + i) % T, y0 + j, NIGHT[1])
            if q > 0.4:
                for i in range(4, 8 if q > 0.7 else 7):
                    cv.px((x0 + i) % T, y0 + 4, STEEL[1] if q > 0.6 else NIGHT[2])
            if 0.4 < q < 0.62:
                cv.rect(x0 + 3, y0 + 1, 5, 2, NIGHT[2])
    if var:
        cv.dots([(15, 9), (16, 9), (17, 10), (15, 10), (14, 10), (16, 11)], LEAF[1]).px(15, 9, LEAF[2])
    return cv


EAVE = 11
# 두 번호가 같이 쓰는 돌. 타일의 옆과 위아래에 걸친다 (x, y, 반너비, 반높이, 빛깔)
EDGE_STONES = [(23.5, 16, 4.2, 2.6, 0), (0.5, 28.5, 3.6, 2.5, 1), (11, 24, 4.6, 2.7, 0), (22.5, 35, 4.4, 2.6, 1)]
# 번호마다 다른 안쪽 돌
INNER = [
    [(6.5, 16.5, 3.8, 2.4, 1), (14.5, 17.2, 2.7, 2.0, 0), (17.5, 29.5, 3.6, 2.5, 1), (8.5, 32, 3.4, 2.3, 0), (14.5, 35.5, 2.5, 1.9, 1)],
    [(12, 30.5, 4.0, 2.6, 0), (6, 34.8, 3.0, 2.2, 1), (18, 29, 2.4, 1.9, 1), (4.5, 22.5, 2.2, 1.7, 0)],
    [(8, 18.4, 2.6, 1.9, 0), (6.5, 32.5, 3.8, 2.5, 1), (15, 31, 3.4, 2.4, 0), (13, 36, 2.4, 1.8, 1)],
]


def cobble(cv: Cv, cx: float, cy: float, rx: float, ry: float, kind: int) -> None:
    """담에 박힌 둥근 돌 하나. 옆으로 넘친 부분은 반대쪽에 이어 그린다"""
    ramp = COB if kind else [STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[3]]
    for j in range(math.floor(cy - ry - 2), math.ceil(cy + ry + 3)):
        for i in range(math.floor(cx - rx - 2), math.ceil(cx + rx + 3)):
            a, b = (i - cx) / rx, (j - cy) / ry
            d = abs(a) ** 2.5 + abs(b) ** 2.5
            if d < 1:
                cv.px(i % T, j, ramp[int(np.clip(math.floor(2.6 - a * 0.9 - b * 1.5), 0, 4))])
            elif abs((i - cx - 0.8) / rx) ** 2.5 + abs((j - cy - 1.0) / ry) ** 2.5 < 1.05:
                cv.px(i % T, j, CLAY[1])


def wall_column(var: int) -> tuple[Cv, Cv]:
    """돌을 박은 흙담 두 칸. 기와와 주춧돌의 높이가 모든 번호에서 같아 아무 번호나 이어진다"""
    h = T * 2
    cv = Cv(T, h).rect(0, 0, T, h, CLAY[4])
    # 짚을 섞어 바른 흙의 결. 위아래로 넘어가는 자리는 비워 둔다
    for x, y, ln in ((20, 14, 7), (21, 21, 6), (19, 31, 8), (20, 38, 7)):
        for k in range(ln):
            cv.px((x + k) % T, y, CLAY[3])
    for part, seed in ((0, 31210), (24, 31211)):
        for x, y, i in scatter(seed, var, 4.6, 8, 3, 9):
            cv.rect(x, y + part, 4 + i % 4, 1, CLAY[3])
            if i % 3 == 0:
                cv.rect(x + 1, y + part + 1, 4, 1, CLAY[5])
            if i % 5 == 0:
                cv.rect(x + 2, y + part + 2, 3, 1, CLAY[2])
    for s in EDGE_STONES[:2] + EDGE_STONES[2:][(0 if var != 1 else 1):] + INNER[var]:
        cobble(cv, *s)
    # 주춧돌. 너비가 저마다 다르고 옆으로 이어진다
    cv.rect(0, 38, T, 10, CLAY[1]).rect(0, 38, T, 1, CLAY[2])
    for cx, cy, rx, ry, k in ((0, 43.4, 6.2, 4.4, 1), *([(11.6, 43.2, 5.2, 4.2, 0), (18.4, 46, 2, 1.6, 1)], [(10.4, 44, 4.0, 3.6, 0), (16, 42.8, 2.6, 3.0, 1)], [(11.8, 43.6, 5.4, 4.0, 0)])[var]):
        cobble(cv, cx, cy, rx, ry, k)
    cv.rect(0, 47, T, 1, HAIR[2])
    if var == 1:
        # 담 밑에 난 풀
        for a, b, c in ((3, 5, 0), (5, 7, 1), (7, 4, 2), (17, 4, 0), (19, 6, 1), (21, 3, 2)):
            cv.line([(a, 47), (a + (c - 1) * 2, 47 - b)], (LEAF[2], LEAF[3], LEAF[1])[c])
        cv.dots([(5, 39), (4, 40), (6, 40), (5, 41)], BRASS[3]).px(5, 40, FIRE[2])
    if var == 2:
        # 개구멍. 드나든 배에 쓸려 반들반들하다
        x, y = mesh(T, h)
        # 셋 가운데 하나꼴로 나오므로 작고 옅게 둔다. 검게 파면 줄지어 선 아궁이로 보인다
        hole = np.hypot((x - 12) / 5.0, (y - 48) / 6.2)
        lay(cv, (x + y > 54) + 0.0, [CLAY[3], CLAY[2]], hole < 1.22)
        lay(cv, (hole < 0.7) + 0.0, [HAIR[2], HAIR[1]], hole < 1)
        cv.rect(9, 46, 7, 2, CLAY[1]).rect(10, 47, 5, 1, CLAY[3])
    # 담 위의 기와. 막새 셋이 한 칸
    cv.rect(0, 0, T, EAVE, GIWA[1])
    for a in range(0, T, 8):
        cv.grid(a, 0, [
            "55444322",
            "11111111",
            "24432111",
            "24432100",
            "24432110",
            "24432111",
            "24432100",
            "03330110",
            "35543122",
            "34543011",
            "03430000",
        ], {str(k): GIWA[k] for k in range(6)})
    r = rng(31240, var)
    for a in range(3):
        if r.random() < 0.5:
            cv.rect(a * 8 + 5, int(r.integers(3, 6)), 2, 1, GIWA[3])
    for i in range(T):
        cv.px(i, EAVE, HAIR[1] if i % 8 not in (1, 2, 3) else INK).px(i, EAVE + 1, CLAY[2])
    if var == 1:
        # 나무 쪽문. 기와 밑에 넣으면 납작해져 들창으로 보이므로 처마를 끊고 세로로 길게 세운다
        cv.rect(4, 5, 16, 19, HAIR[0]).rect(5, 5, 2, 19, WOOD[4]).rect(5, 5, 1, 19, WOOD[5]).rect(17, 5, 2, 19, WOOD[2]).rect(17, 5, 1, 19, WOOD[3])
        for a, c in ((8, LACQ[3]), (12, LACQ[2])):
            cv.rect(a, 7, 4, 16, c).rect(a, 7, 1, 16, LACQ[4] if a == 8 else LACQ[3]).rect(a + 3, 7, 1, 16, LACQ[1])
        for b in (9, 19):
            cv.rect(8, b, 8, 1, NIGHT[2]).px(8, b, STEEL[1]).px(12, b, STEEL[1])
        cv.rect(10, 13, 1, 2, BRASS[3]).rect(13, 13, 1, 2, BRASS[2]).px(10, 15, BRASS[1]).px(13, 15, BRASS[1])
        cv.rect(3, 4, 18, 3, WOOD[3]).rect(3, 4, 18, 1, WOOD[5]).rect(3, 6, 18, 1, WOOD[1]).rect(2, 4, 1, 3, HAIR[0]).rect(21, 4, 1, 3, HAIR[0]).rect(3, 3, 18, 1, INK)
        cv.rect(4, 22, 16, 2, IVORY[1]).rect(4, 22, 16, 1, IVORY[2])
    if var == 2:
        # 담을 넘어온 감나무 가지. 붉은 감이 기와 앞으로 늘어졌다
        one = like(cv)
        one.line([(15, 0), (14, 5), (9, 10), (5, 13)], HAIR[1], 2).line([(14, 5), (18, 11), (19, 14)], HAIR[1]).line([(9, 10), (11, 15)], HAIR[1]).line([(14, 1), (13, 5), (8, 9)], HAIR[3])
        for a, b, c in ((8, 5, 2), (18, 5, 1), (3, 10, 2), (13, 9, 3)):
            one.grid(a, b, [".oo", "ooo", "oo."], {"o": (0, LACQ[3], FOX[1], LACQ[4])[c]}).px(a + 1, b + 1, FOX[2])
        over(cv, one, HAIR[0])
        for a, b in ((6, 15), (18, 18)):
            persimmon(cv, a, b)
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"{ID}_top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{ID}_face{i}"], out[f"{ID}_base{i}"] = wall_column(i)
    return out | {f"{ID}_floor{i}": soil(i) for i in range(6)} | {f"{ID}_extra{i}": extra(i) for i in range(2)}


# ---------------------------------------------------------------- 소품

def litter(cv: Cv, x0: int, x1: int, foot: int, seed: int, tall: int = 4) -> None:
    """발치에 흩어진 짚"""
    r = rng(seed)
    one = like(cv)
    for _ in range((x1 - x0) * 2 // 3):
        a, ln, k = r.uniform(x0, x1), r.uniform(3, 7), r.uniform(-0.7, 0.7)
        b = foot - r.uniform(0, tall)
        for q in range(int(ln)):
            yy = round(b + q * k)
            if yy <= foot and x0 <= a + q <= x1:
                one.px(round(a + q), yy, GOLD[int(r.integers(2, 5))])
    over(cv, one)


def straw(cv: Cv, lev: np.ndarray, m: np.ndarray) -> None:
    """짚으로 이은 면. 다듬으면 올이 뭉개지므로 그대로 얹는다"""
    one = like(cv)
    lay(one, np.clip(np.floor(lev), 0, 5), GOLD, m)
    over(cv, one)


def balls() -> Cv:
    """짚공이 가득한 싸리 광주리. 하나는 굴러 나왔다"""
    w, h = 42, 38
    cv = Cv(w, h)
    x, y = mesh(w, h)
    for k, (a, b, r) in enumerate(((13, 12, 6.6), (27, 11, 6.8), (20, 7, 6.2), (8, 17, 5.6), (31, 17, 5.8), (20, 16, 6.8))):
        strawball(cv, a, b, r, 31300 + k)
    # 광주리. 싸리를 엇갈려 엮었다
    t = np.clip((y - 18) / 17, 0, 1)
    half = 17.5 - t * 4.5
    s = (x - 19) / half
    sag = np.sqrt(np.clip(1 - s * s, 0, 1)) * 2.4
    m = (np.abs(s) <= 1) & (y >= 18 + sag) & (y <= 33 + sag)
    a, b = np.floor((x + (y // 3 % 2) * 2) / 4), np.floor((y - sag) / 3)
    weft = ((x + (b % 2) * 2) % 4 < 1)
    lev = 2.9 - s * 1.5 - weft * 1.4 - ((y - np.round(sag)) % 3 == 0) * 0.9 - t * 0.5
    one = like(cv)
    lay(one, np.clip(np.floor(lev), 0, 4), [LACQ[0], LACQ[1], SKIN[0], SKIN[1], SKIN[2]], m)
    over(cv, one)
    one = like(cv)
    for i in range(1, 38):
        q = (i - 19) / 18.4
        if abs(q) <= 1:
            b = 17.5 + math.sqrt(1 - q * q) * 2.6
            for j in range(3):
                one.px(i, round(b) + j, (SKIN[3], SKIN[2], SKIN[0])[j] if (i + j) % 4 else SKIN[0])
    over(cv, one)
    strawball(cv, 35.4, 31.6, 5.0, 31310)
    return ink(cv)


def kennel() -> Cv:
    """짚을 깐 개집. 초가를 얹었고 문 위에 뼈다귀를 걸었다"""
    w, h = 50, 48
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 옆벽과 앞벽
    plankpoly(cv, [(28, 23), (45, 20), (45, 42), (28, 45)], WOOD[:4], 31320, -0.4)
    for b in (27, 34, 40):
        cv.line([(29, b + 1), (44, b - 2)], WOOD[0])
    one = like(cv)
    one.poly([(4, 24), (16, 10), (28, 24), (28, 45), (4, 45)], WHITE)
    m = alpha(one)
    n = fbm(x, y, 1.6, 9, 31321, 2) - 0.5
    paint(cv, 3.6 - (x - 16) / 14 + n * 2.0 - (x % 6 == 4) * 1.8, WOOD, m)
    cv.rect(5, 43, 23, 1, WOOD[1])
    # 둥근 문
    d = np.where(y < 31, np.hypot((x - 16) / 7.6, (y - 31) / 7.6), np.abs((x - 16) / 7.6))
    lay(cv, (x + y > 48) + 0.0, [WOOD[5], WOOD[2]], (d < 1.2) & (y < 45) & (y > 20))
    lay(cv, (d < 0.80) + 0.0, [LACQ[0], INK], (d < 1) & (y < 45))
    # 속에 깐 짚
    one = like(cv)
    k = fbm(x, y, 1.4, 3, 31322, 2) - 0.5
    paint(one, 3.4 - (x - 16) / 9 + k * 4, GOLD[1:], (np.hypot((x - 16) / 8.4, (y - 45.4) / 6.8) + k * 0.4 < 1) & (y <= 45), None)
    over(cv, one)
    # 초가지붕. 옆 지붕과 앞 처마
    one = like(cv)
    one.poly([(15, 3), (34, 1), (48, 21), (46, 25), (30, 27)], WHITE)
    m = alpha(one)
    u = x - y * 0.62
    k = fbm(u + 60, y, 1.5, 12, 31323, 2) - 0.5
    straw(cv, 3.4 + k * 3.0 - (y - 4) / 26 - (np.abs((y + x * 0.12) - 11) < 0.7) * 1.5 - (np.abs((y + x * 0.12) - 19) < 0.7) * 1.5 - (y + x * 0.1 > 26) * 1.0, m)
    for s in (-1, 1):
        one = like(cv)
        one.poly([(16, 1), (16 + s * 2, 1), (16 + s * 15, 24), (16 + s * 13, 28), (16 + s * 9, 25), (16, 9)], WHITE)
        m = alpha(one)
        u = x - s * y * 0.6
        k = fbm(u + 30, y, 1.3, 9, 31324 + s, 2) - 0.5
        straw(cv, 3.7 - s * 0.6 + k * 3.0 - (y > 22) * 0.9, m)
    # 용마름과 새끼
    braid(cv, [(14, 3), (35, 1)], 1.6, twist=4)
    braid(cv, [(8, 14), (12, 17)], 1.0, twist=3)
    braid(cv, [(24, 14), (20, 17)], 1.0, twist=3)
    # 뼈다귀 문패
    one = like(cv)
    one.grid(11, 17, ["ww.....ww", "wwwwwwwwd", ".wwwwwwd.", "wwwddddwd", "wd.....dd"], {"w": IVORY[3], "d": IVORY[1]})
    over(cv, one)
    litter(cv, 2, 34, 46, 31326, 3)
    return ink(cv)


def bowl() -> Cv:
    """개밥그릇과 뼈다귀. 옹기 그릇에 밥과 고기가 수북하다"""
    w, h = 34, 23
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 수북한 밥
    n = fbm(x, y, 1.8, 1.8, 31330, 1) - 0.5
    paint(cv, 3.3 - (x - 13) / 8 - (y - 6) / 6 + n * 2.6, [IVORY[1], IVORY[2], IVORY[3], WHITE], (np.hypot((x - 13) / 9.6, (y - 9.5) / 8) < 1) & (y < 12))
    for a, b in ((7, 6), (14, 3), (17, 7)):
        one = like(cv)
        one.grid(a, b, [".rrr.", "rhrrd", ".ddd."], {"r": LACQ[3], "h": LACQ[4], "d": LACQ[1]})
        over(cv, one, LACQ[0])
    one = like(cv)
    turned(one, 13, [(10, 11.4), (12, 12), (14, 11.4), (18, 9), (21, 7.4)], ONGGI, 31331, 0.6, 0.3, gloss=0.8)
    over(cv, one)
    cv.rect(3, 11, 19, 1, SKIN[2])
    paw(cv, 11, 14, FOX[3])
    # 뼈다귀. 그릇에 비스듬히 기댔다
    one = like(cv)
    for a, b in ((18.5, 19), (21.5, 20.4), (29.5, 9.6), (31, 12.4)):
        dd = np.hypot(x - a, y - b)
        lay(one, np.clip(np.floor(2.9 - (x - a + y - b) * 0.5), 0, 3), [IVORY[1], IVORY[2], IVORY[3], WHITE], dd < 2.5)
    tube(one, [(20.5, 19, 1.7), (29.6, 11.4, 1.7)], [IVORY[1], IVORY[2], IVORY[3], WHITE], 31333, 0.1)
    over(cv, one)
    return ink(cv)


def onggi(cv: Cv, cx: float, top: float, foot: float, r: float, seed: int, lid: bool = True) -> None:
    """장독 하나. 배가 부르고 유약이 번들거린다. 어깨에 손가락으로 그은 물결이 있다"""
    x, y = mesh(cv.w, cv.h)
    tall = foot - top
    one = like(cv)
    prof = [(top, r * 0.62), (top + tall * 0.08, r * 0.60), (top + tall * 0.22, r * 0.88), (top + tall * 0.42, r), (top + tall * 0.68, r * 0.88), (top + tall * 0.92, r * 0.64), (foot, r * 0.62)]
    m = turned(one, cx, prof, ONGGI, seed, 0.2, 0.7, gloss=0.9)
    b = top + tall * 0.40
    wave = np.abs(y - b - np.sin((x - cx) * 1.1) * 1.3 - ((x - cx) / r) ** 2 * -1.6) < 0.6
    lay(one, x * 0, [LACQ[1]], m & wave)
    over(cv, one)
    if lid:
        one = like(cv)
        lr = r * 0.80
        t = tall * 0.10
        turned(one, cx, [(top - t - 2, 1.5), (top - t - 1.2, 2.2), (top - t, lr * 0.62), (top + 0.5, lr), (top + 2.2, lr)], ONGGI, seed + 1, 0.8, 0.3)
        over(cv, one)


def jars() -> Cv:
    """장독 셋. 큰 독에는 새끼에 고추를 꿴 금줄을 둘렀다"""
    w, h = 50, 44
    cv = Cv(w, h)
    onggi(cv, 34.5, 9, 40, 12.4, 31340)
    onggi(cv, 14.5, 14, 41, 11.4, 31343)
    rope = curve([(24, 21.5), (30, 24), (38, 24), (45.5, 21)], 5)
    braid(cv, rope, 1.0, LACQ[0], 3.4)
    for a, c in ((28, RED), (34, IVORY), (40, RED)):
        one = like(cv)
        if c is RED:
            one.grid(a, 25, ["rr", "rh", "rr", "dr", ".d"], {"r": RED[2], "h": RED[3], "d": RED[1]})
        else:
            one.grid(a, 25, ["www", "wwd", "www", "w.w"], {"w": IVORY[3], "d": IVORY[2]})
        over(cv, one)
    onggi(cv, 25.5, 28, 42, 7.0, 31346)
    return ink(cv)


def sled() -> Cv:
    """아이들이 두고 간 앉은뱅이 썰매와 팽이. 얼음을 찍는 송곳 둘이 썰매에 놓였다"""
    w, h = 46, 34
    cv = Cv(w, h)
    # 뒤쪽과 앞쪽 날. 코가 높이 말려 올라가야 썰매로 읽힌다
    for dx, dy in ((9, -7), (0, 0)):
        one = like(cv)
        one.rect(9 + dx, 18 + dy, 3, 6, WOOD[2]).rect(9 + dx, 18 + dy, 1, 6, WOOD[4]).rect(24 + dx, 18 + dy, 3, 6, WOOD[2]).rect(24 + dx, 18 + dy, 1, 6, WOOD[4])
        over(cv, one)
        one = like(cv)
        tube(one, [(6 + dx, 14 + dy, 1.5), (3 + dx, 14 + dy, 1.5), (1.8 + dx, 17 + dy, 1.5), (2.6 + dx, 20.6 + dy, 1.5), (6 + dx, 23 + dy, 1.5), (31 + dx, 23 + dy, 1.5)], [LACQ[1], LACQ[2], LACQ[3], LACQ[4]], 31340, 0.2)
        one.line([(6 + dx, 25 + dy), (31 + dx, 25 + dy)], STEEL[3]).px(4 + dx, 24 + dy, STEEL[3])
        over(cv, one)
    # 앉는 널. 앞의 볕 받는 옆면이 두께를 알려 준다
    one = like(cv)
    one.poly([(5, 17), (29, 17), (37, 10), (13, 10)], WOOD[4]).line([(13, 10), (36, 10)], WOOD[5]).rect(5, 18, 25, 2, WOOD[2])
    for a in (11, 17, 23):
        one.line([(a, 17), (a + 8, 10)], WOOD[2]).line([(a + 1, 17), (a + 9, 10)], WOOD[5]).rect(a, 18, 1, 2, WOOD[0])
    over(cv, one)
    # 얼음을 찍는 송곳 둘. 엇갈리면 널이 가려져 나란히 눕힌다
    for a, b in (((13, 5), (38, 8)), ((10, 9), (35, 12))):
        one = like(cv)
        ux, uy = b[0] - a[0], b[1] - a[1]
        q = (round(a[0] + ux * 0.74), round(a[1] + uy * 0.74))
        one.line([a, q], WOOD[4], 2).line([a, q], WOOD[5]).line([q, b], STEEL[3])
        one.rect(a[0] - 2, a[1] - 1, 3, 4, RED[2]).rect(a[0] - 2, a[1] - 1, 3, 1, RED[3])
        over(cv, one)
    # 팽이. 색동 띠를 두른 몸이 비스듬히 넘어져 있다
    x, y = mesh(w, h)
    cx, cy, ang = 37.5, 24.5, 0.42
    u, v = (x - cx) * math.cos(ang) + (y - cy) * math.sin(ang), -(x - cx) * math.sin(ang) + (y - cy) * math.cos(ang)
    half = np.interp(v, [-6, -1, 7.2], [6.6, 6.6, 0.8])
    m = (np.abs(u) <= half) & (v >= -6) & (v <= 7.2)
    s = u / np.maximum(half, 0.5)
    band = np.clip(np.floor((v + 6 - np.sqrt(np.clip(1 - s * s, 0, 1)) * 1.6 + 0.6) / 2.5), 0, 4).astype(int)
    one = like(cv)
    for k, c in enumerate((SAEK[0], SAEK[1], SAEK[2], SAEK[3], (WOOD[2], WOOD[3], WOOD[4]))):
        lay(one, np.clip(np.floor(1.9 - s * 1.5), 0, 2), list(c), m & (band == k))
    d = np.hypot(u / 6.8, (v + 6) / 2.5)
    lay(one, (d < 0.66) + (d < 0.3) * 1.0, [WOOD[5], RED[2], BRASS[3]], d < 1)
    over(cv, one)
    # 팽이채
    one = like(cv)
    one.line([(18, 32), (31, 28)], WOOD[4], 2).line([(18, 32), (31, 28)], WOOD[5])
    over(cv, one)
    one = like(cv)
    one.line([(18, 32), (13, 30), (9, 32), (4, 30)], IVORY[3])
    over(cv, one)
    return ink(cv)


def wheel(cv: Cv, cx: float, cy: float, rad: float) -> None:
    """바큇살 여덟의 나무 바퀴"""
    x, y = mesh(cv.w, cv.h)
    d, a = np.hypot(x - cx, y - cy), np.arctan2(y - cy, x - cx)
    one = like(cv)
    lit = -((x - cx) + (y - cy)) / rad
    spoke = (np.abs(((a / math.pi * 4 + 0.35) % 1) - 0.5) * d * math.pi / 4 < 1.0) & (d < rad - 2)
    lay(one, np.clip(np.floor(3.0 + lit), 1, 4), WOOD, spoke)
    lay(one, np.clip(np.floor(3.0 + lit * 1.2), 1, 5), WOOD, (d <= rad) & (d > rad - 3.2))
    lay(one, np.clip(np.floor(1.6 + lit), 0, 3), [STEEL[0], STEEL[1], STEEL[2], STEEL[3]], (d <= rad) & (d > rad - 1.1))
    lay(one, np.clip(np.floor(3.2 + lit * 2), 2, 5), WOOD, d < 3.2)
    lay(one, x * 0, [STEEL[3]], d < 1.2)
    over(cv, one)


def cart() -> Cv:
    """손수레와 이불 보따리. 설을 쇠러 온 집의 짐이 그대로 실렸다"""
    w, h = 58, 46
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 개어 쌓은 이불 셋
    for k, (a, b, wd, c) in enumerate(((29, 21, 24, SAEK[2]), (30, 15, 22, SAEK[1]), (28, 9, 23, SAEK[0]))):
        u, v = (x - a) / wd, (y - b) / 6.5
        m = (np.abs(u - 0.5) ** 5 * 32 + np.abs(v - 0.5) ** 4 * 16 < 1)
        paint(cv, 2.7 - v * 1.7 - u * 0.5, c, m)
        lay(cv, x * 0, [IVORY[3]], m & (np.abs(v - 0.55) < 0.10) & (u > 0.05) & (u < 0.95))
        for i in range(3):
            cv.px(a + 5 + i * 6, b + 2, WHITE if k != 1 else RED[2]).px(a + 6 + i * 6, b + 1, WHITE if k != 1 else RED[2])
    # 색동 베갯모가 보이는 베개
    u, v = (x - 29) / 22, (y - 3) / 7
    m = (np.abs(u - 0.5) ** 4 * 16 + np.abs(v - 0.5) ** 4 * 16 < 1)
    paint(cv, 2.9 - v * 2 - u * 0.6, [IVORY[1], IVORY[2], IVORY[3], WHITE], m)
    for i, c in enumerate((RED[2], BRASS[3], BLUE[3], TEAL[2])):
        lay(cv, x * 0, [c], m & (np.floor((x - 29) / 1.5) == i))
        lay(cv, x * 0, [c], m & (np.floor((50 - x) / 1.5) == i))
    # 분홍 보자기에 싼 보따리
    n = fbm(x, y, 5, 5, 31362, 2) - 0.5
    d = np.hypot((x - 19) / 10.6, (y - 18.5) / 9.4)
    fold = np.abs(((np.arctan2(y - 11, x - 19) / math.pi * 6) % 1) - 0.5)
    paint(cv, 3.0 - (x - 19) / 9 - (y - 18) / 10 - (fold < 0.13) * 0.9 + n * 0.8, [PURPLE[1], ROSE[0], ROSE[1], ROSE[2], GLOW], (d < 1) & (y < 28))
    one = like(cv)
    one.poly([(18, 11), (10, 4), (14, 11)], ROSE[1]).poly([(20, 11), (27, 3), (25, 11)], ROSE[1]).line([(18, 10), (11, 5)], ROSE[2]).line([(20, 10), (26, 4)], ROSE[2]).oval(16, 9, 7, 5, ROSE[2]).rect(17, 12, 5, 1, ROSE[0])
    over(cv, one)
    # 수레의 바닥 널과 손잡이
    one = like(cv)
    tube(one, [(1.6, 21.5, 1.5), (9, 28, 1.7), (54, 30, 1.9)], WOOD, 31365, 0.5)
    over(cv, one)
    plankpoly(cv, [(9, 27), (55, 27), (55, 34), (11, 34)], WOOD[1:], 31366, 0.2)
    for a in (17, 31, 46):
        one = like(cv)
        one.rect(a, 25, 3, 10, WOOD[3]).rect(a, 25, 1, 10, WOOD[5]).rect(a + 2, 25, 1, 10, WOOD[1])
        over(cv, one)
    # 버팀목
    one = like(cv)
    tube(one, [(13, 34, 1.4), (11, 43.4, 1.6)], WOOD, 31367, 0.3)
    over(cv, one)
    wheel(cv, 36, 34, 10.2)
    braid(cv, [(48, 26), (49, 32), (52, 38)], 0.9, twist=3)
    return ink(cv)


def lamp(k: int) -> Cv:
    """대문의 등. 기와를 얹은 담 기둥의 까치발에 종이등을 걸었다. 장마다 불의 밝기가 다르다"""
    w, h = 32, 52
    cv = Cv(w, h)
    x, y = mesh(w, h)
    one = like(cv)
    m = (x >= 3) & (x < 14) & (y >= 12) & (y <= 50)
    rubble(one, m, 31372, bias=0.4 - (x - 3) / 9, size=6.2, foot=43, fill=0.9)
    over(cv, one)
    one = like(cv)
    one.rect(1, 48, 15, 3, IVORY[0]).rect(1, 48, 15, 1, IVORY[2]).rect(12, 49, 4, 2, ROCK[2])
    over(cv, one)
    roof(cv, 8.5, 5, 12, 4.5, 8.2, 1.6, 4, 31373, ridge=2.4)
    # 까치발
    one = like(cv)
    tube(one, [(13, 17, 1.5), (28, 15, 1.4)], WOOD, 31374, 0.3)
    tube(one, [(13, 25, 1.2), (20, 17, 1.2)], WOOD, 31375, 0.3)
    over(cv, one)
    one = like(cv)
    one.line([(23, 17), (23, 20)], BRASS[2])
    over(cv, one)
    # 여섯모 종이등
    one = like(cv)
    lit = np.hypot((x - 23) / 6.5, (y - 28.5 + k) / 8)
    paper = (np.abs(x - 23) <= 6 - (np.abs(y - 28.5) > 6)) & (y >= 22) & (y <= 35)
    lay(one, np.clip(np.floor(4.4 + k * 0.6 - lit * 3.4), 0, 4), [FIRE[2], FIRE[3], BRASS[3], FIRE[4], WHITE], paper)
    for a in (17, 20, 26, 29):
        one.rect(a, 22, 1, 14, LACQ[2] if a > 23 else LACQ[3])
    one.rect(16, 20, 15, 2, LACQ[1]).rect(18, 19, 11, 1, LACQ[2]).rect(16, 20, 15, 1, LACQ[3]).rect(16, 35, 15, 2, LACQ[1]).rect(16, 35, 15, 1, LACQ[3]).rect(17, 28, 13, 1, LACQ[3])
    # 종이에 비친 불꽃
    one.grid(21, 28 - k, ["..w..", ".wow.", ".wow.", "wooow", ".www."], {"w": WHITE, "o": FIRE[3]})
    over(cv, one)
    one = like(cv)
    one.rect(22, 37, 3, 2, BRASS[2]).rect(22, 39, 3, 5, RED[2]).rect(22, 39, 1, 5, RED[3]).rect(24, 40, 1, 4, RED[1])
    if k:
        one = one.shift(1, 0)
    over(cv, one)
    return ink(cv)


def pile(cv: Cv, spots_: Sequence[tuple[float, float, float]], seed: int, line: str | None = INK) -> None:
    """쌓인 짚공. 뒤의 것부터 적는다"""
    for k, (a, b, r) in enumerate(spots_):
        strawball(cv, a, b, r, seed + k, line)


def seat() -> Cv:
    """왕의 자리: 골목 끝의 커다란 대문. 열린 문으로 볕이 쏟아지고, 물어다 놓은 짚공이 양옆에 산처럼 쌓였다.
    왕이 가운데 아래를 가리므로 볼 것은 지붕과 양옆에 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 문 앞의 디딤돌. 발자국으로 반들반들하다
    one = like(cv)
    one.poly([(20, 128), (140, 128), (152, 143), (8, 143)], WHITE)
    m = alpha(one)
    shine = np.hypot((x - 80) / 52, (y - 135) / 6.5)
    n = fbm(x, y, 9, 2, 31400, 2) - 0.5
    paint(cv, 1.6 + n * 1.2 + np.clip(1.25 - shine, 0, 1) * 2.4, [STEEL[1], IVORY[1], ROCK[5], IVORY[2], IVORY[3]], m)
    cv.rect(9, 142, 142, 2, STEEL[1])
    # 양옆의 담
    for x0, x1, s in ((3, 34, 0), (126, 157, 1)):
        one = like(cv)
        rubble(one, (x >= x0) & (x < x1) & (y >= 60) & (y < 136), 31402 + s, bias=0.5 - s * 0.9, size=9.5, foot=124)
        over(cv, one)
    roof(cv, 18, 53, 63, 14, 17, 2, 6, 31404, ridge=3)
    roof(cv, 142, 53, 63, 14, 17, 2, 6, 31405, ridge=3, shade=0.4)
    # 문 안의 볕. 마당이 눈부시다
    inside = (x >= 42) & (x < 118) & (y >= 50) & (y < 130)
    g = np.hypot((x - 80) / 44, (y - 96) / 52)
    lay(cv, clean(np.clip(np.floor(4.7 - np.hypot((x - 80) / 44, (y - 78) / 46) * 3.2), 0, 4), 1), [FOX[2], FOX[3], BRASS[3], FIRE[4], WHITE], inside)
    # 볕에 바랜 안마당. 멀리 초가 한 채가 어렴풋하고 마당 가운데로 볕길이 났다
    lay(cv, x * 0, [BRASS[3]], inside & (np.hypot((x - 80) / 19, (y - 88) / 13) < 1) & (y < 88))
    lay(cv, (x % 4 < 1) + 0.0, [BRASS[3], FOX[3]], inside & (np.hypot((x - 80) / 19, (y - 88) / 13) < 1) & (y < 88) & (np.hypot((x - 80) / 19, (y - 88) / 13) > 0.5))
    lay(cv, x * 0, [IVORY[3]], inside & (np.abs(x - 80) < 14) & (y >= 88) & (y < 99))
    lay(cv, x * 0, [FOX[2]], inside & (((np.abs(x - 80) < 20) & (np.abs(y - 88) < 0.6)) | ((np.abs(np.abs(x - 80) - 13) < 1) & (y >= 88) & (y < 99)) | ((np.abs(x - 80) < 4) & (y >= 91) & (y < 99))))
    lay(cv, (np.abs(x - 80) < 5 + (y - 99) * 0.45) + 0.0, [FOX[3], FIRE[4]], inside & (y >= 99))
    lay(cv, x * 0, [FOX[2]], inside & (y >= 99) & (y < 100))
    # 안으로 밀어 연 문짝. 발톱에 긁힌 자국이 있다
    for s in (0, 1):
        one = like(cv)
        pts = [(42, 52), (58, 60), (58, 122), (42, 131)] if not s else [(118, 52), (102, 60), (102, 122), (118, 131)]
        one.poly(pts, WHITE)
        m = alpha(one)
        k = fbm(x, y, 1.6, 14, 31410 + s, 2) - 0.5
        paint(cv, 2.6 + k * 2.2 - (np.floor(x) % 5 == 2) * 1.5 + (0.6 if s else -0.3), LACQ, m)
        for b in (68, 92, 114):
            slope = 0.5 if not s else -0.5
            yy = b + (np.abs(x - 80) - 30) * (0.35 if b > 91 else -0.35)
            band = m & (np.abs(y - yy) < 2)
            lay(cv, (y > yy) + 0.0, [NIGHT[3], NIGHT[1]], band)
            lay(cv, x * 0, [STEEL[3]], band & (np.floor(x + b * slope) % 5 == 0) & (np.abs(y - yy + 0.5) < 0.7))
    for a, b in ((47, 104), (108, 104)):
        for q in range(3):
            cv.line([(a + q * 2, b), (a + q * 2 - 1, b + 8)], LACQ[4])
    # 기둥과 문지방, 들보
    for a in (38, 116):
        one = like(cv)
        tube(one, [(a + 3, 44, 4.6), (a + 3, 132, 5.0)], LACQ, 31420 + a, 0.5)
        over(cv, one)
        one = like(cv)
        lay(one, np.clip(np.floor(3.2 - (x - a) / 5), 0, 4), COB, (np.hypot((x - a - 3) / 8, (y - 132) / 4.4) < 1))
        over(cv, one)
    one = like(cv)
    tube(one, [(30, 47, 4.2), (130, 47, 4.2)], LACQ, 31425, 0.6)
    over(cv, one)
    # 들보에 칠한 색동 끝동과 공포
    for a in (32, 122):
        for i, c in enumerate((TEAL[1], IVORY[3], RED[2])):
            cv.rect(a + i * 2, 44, 2, 7, c)
    for a in (52, 72, 88, 108):
        one = like(cv)
        one.poly([(a - 5, 37), (a + 5, 37), (a + 2, 44), (a - 2, 44)], TEAL[1]).rect(a - 5, 37, 11, 2, TEAL[2]).rect(a - 1, 39, 3, 4, RED[2])
        over(cv, one)
    # 지붕
    roof(cv, 80, 9, 38, 48, 71, 9, 7, 31430, ridge=4)
    for s in (-1, 1):
        # 용마루 끝의 치미
        one = like(cv)
        a = 80 + s * 48
        one.poly([(a - s * 5, 9), (a - s * 4, 4), (a + s * 1, 1), (a + s * 4, 2), (a + s * 2, 5), (a + s * 3, 9)], GIWA[3]).line([(a - s * 4, 4), (a + s * 1, 1)], GIWA[5])
        over(cv, one)
    # 지붕에 올라간 공. 아이들이 못 내린 것
    strawball(cv, 57, 11.5, 7.4, 31440)
    strawball(cv, 108, 21, 6.4, 31441)
    # 처마에 건 등 둘
    for a in (24, 136):
        one = like(cv)
        one.line([(a, 32), (a, 40)], BRASS[1])
        over(cv, one)
        one = like(cv)
        d = np.hypot((x - a) / 7, (y - 47) / 8)
        lay(one, np.clip(np.floor(4.6 - d * 3.4), 0, 4), [FIRE[2], FIRE[3], BRASS[3], FIRE[4], WHITE], d < 1)
        one.rect(a - 4, 38, 9, 2, LACQ[2]).rect(a - 4, 54, 9, 2, LACQ[2]).rect(a - 1, 56, 2, 6, RED[2])
        for q in (-3, 3):
            one.line([(a + q, 40), (a + round(q * 1.4), 47), (a + q, 53)], FIRE[2])
        over(cv, one)
    # 산처럼 쌓인 짚공
    pile(cv, [(10, 88, 8), (24, 84, 9), (8, 103, 9), (33, 98, 8.6), (20, 101, 9.6), (12, 118, 10.4), (43, 114, 8), (29, 116, 10.8), (47, 131, 8), (15, 134, 9.6), (33, 133, 10.4)], 31450)
    pile(cv, [(150, 92, 7.6), (137, 87, 8.8), (151, 106, 8), (127, 101, 8.4), (140, 103, 10), (117, 117, 7.6), (148, 120, 10), (131, 117, 10.6), (112, 132, 7.4), (145, 134, 9.8), (127, 133, 10.4)], 31470)
    litter(cv, 50, 108, 143, 31490, 3)
    for a, b in ((66, 131), (80, 136), (92, 130)):
        paw(cv, a, b, IVORY[0])
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"balls": balls(), "kennel": kennel(), "bowl": bowl(), "jars": jars(), "sled": sled(), "cart": cart(), "lamp0": lamp(0), "lamp1": lamp(1), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

# 언덕을 굽이굽이 오르는 골목. 먼 데서 가까운 데로 (왼쪽 담 x, 오른쪽 담 x, 바닥 y, 담 높이). 가까운 담이 먼 길을 다 가리면 문이 안 보인다
LANE = [(232, 258, 46, 12), (221, 257, 52, 13), (204, 252, 58, 15), (191, 254, 65, 18), (189, 268, 73, 23), (200, 291, 82, 29), (211, 307, 91, 36), (204, 309, 100, 44), (186, 306, 109, 51)]
GATE = (245, 46)
# 멀어질수록 옅어지는 그늘진 기와
GIWA_SH = [PURPLE[0], NIGHT[1], NIGHT[1], NIGHT[2], STEEL[1], NIGHT[3]]
GIWA_FAR = [NIGHT[2], NIGHT[3], STEEL[1], NIGHT[4], NIGHT[4], STEEL[3]]


def sky(cv: Cv) -> None:
    """해가 막 오른 아침 하늘. 대문 너머가 가장 환하다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 60, 4, 32001, 3) - 0.5
    d = np.hypot((x - GATE[0]) / 2.3, (y - 44) * 1.25) + n * 30
    lev = np.where(y < 3, 0, np.clip(np.floor(4.7 - d / 15.0), 0, 4))
    lay(cv, clean(lev, 2), [BLUE[4], STEEL[4], IVORY[3], GLOW, FIRE[4]], y < 62)
    a = fbm(x, y - x * 0.05, 40, 2.6, 32002, 3)
    lay(cv, x * 0, [WHITE], (clean((a > 0.66) + 0.0, 2) > 0) & (y > 4) & (y < 34) & (d > 40))


def far_hills(cv: Cv) -> None:
    x, y = mesh(BW, BH)
    for base, amp, lam, ramp, seed in ((38, 26, 58, [PURPLE[4], IVORY[3]], 32010), (46, 18, 34, [BLUE[4], TEAL[3]], 32011)):
        ridge = base - (fbm(x, x * 0, lam, 9, seed, 3) - 0.2) * amp + np.exp(-(((x - 246) / 40) ** 2)) * 9
        slope = fbm(x + 4, x * 0, lam, 9, seed, 3) - fbm(x - 4, x * 0, lam, 9, seed, 3)
        n = fbm(x + y, y, 12, 4, seed + 5, 2) - 0.5
        lay(cv, clean(np.clip(np.floor(1.0 + slope * 8 + n * 1.4), 0, 1), 2), ramp, (y >= ridge) & (y < 70))


def yards(cv: Cv) -> None:
    """담 안쪽 마당의 어둑한 덤불. 담과 지붕 사이의 빈 데를 메운다"""
    x, y = mesh(BW, BH)
    top = 46 - np.clip(np.abs(x - 240) - 60, 0, 60) * 0.02 + (fbm(x, x * 0, 9, 9, 32020, 2) - 0.5) * 10
    n = fbm(x, y, 4, 3, 32021, 2) - 0.5
    lay(cv, clean(np.clip(np.floor(2.2 - (y - top) * 0.10 + n * 3.2), 0, 3), 1), [LEAF[0], LEAF[1], LEAF[2], GRASS[4]], (y >= top) & (y < 112))


def smoke(cv: Cv, x0: float, y0: float, tall: float, seed: int) -> None:
    """굴뚝 연기. 오를수록 벌어지고 옅어진다"""
    x, y = mesh(cv.w, cv.h)
    t = np.clip((y0 - y) / tall, 0, 1)
    mid = x0 + np.sin(t * 5.4 + seed) * (1 + t * 6) + t * 13
    half = 1.4 + t * 5.4
    n = fbm(x, y, 4, 4, seed + 32030, 2) - 0.5
    s = (x - mid) / half
    m = (np.abs(s) + n * 0.9 < 0.95) & (y < y0) & (y > y0 - tall) & (y > 3)
    lay(cv, clean(np.clip(np.floor(1.9 - s * 1.2 - t * 0.2 + n), 0, 2), 2), [BLUE[4], STEEL[4], WHITE], clean(m + 0.0, 2) > 0)


def thatch(cv: Cv, cx: float, top: float, eave: float, hw: float, seed: int, line: str = INK, dim: float = 0.0) -> None:
    """초가지붕. 둥글게 부푼 이엉에 새끼를 얽었다"""
    x, y = mesh(cv.w, cv.h)
    s = (x - cx) / hw
    y0 = eave - (eave - top) * np.sqrt(np.clip(1 - np.abs(s) ** 2.3, 0, 1))
    sag = eave + (1 - s * s) * (eave - top) * 0.10 + (fbm(x, x * 0, 1.6, 9, seed, 1) - 0.5) * 3
    m = (np.abs(s) <= 1) & (y >= y0) & (y <= sag)
    v = (y - y0) / np.maximum(sag - y0, 1)
    k = fbm((x - cx) / (0.4 + 0.6 * np.clip((y - top) / (eave - top), 0, 1)) + 90, y, 1.5, 6, seed + 1, 2) - 0.5
    net = (np.abs(((x - cx) * 0.5 + (y - top)) % 9 - 4) < 0.5) | (np.abs(((x - cx) * -0.5 + (y - top)) % 9 - 4) < 0.5)
    lev = 4.5 - s * 1.3 - v * 2.0 + k * 2.6 - (net & (hw > 16)) * 0.9 - dim
    one = like(cv)
    lay(one, np.clip(np.floor(lev), 0, 5), [SKIN[0], DIRT[2], DIRT[3], DIRT[4], DIRT[5], PAPER[3]], m)
    # 꼭대기의 용마름. 없으면 빵처럼 보인다
    ridge = m & (np.abs(s) < 0.46) & (y < y0 + max(2.4, hw * 0.12))
    lay(one, (np.floor(x + y) % 3 < 1) + 0.0, [PAPER[3], DIRT[3]], ridge)
    lay(one, x * 0, [DIRT[2]], m & (np.abs(s) < 0.46) & ~ridge & (y < y0 + max(2.4, hw * 0.12) + 1))
    over(cv.paste(one.copy().outline(line), 0, 0), one, line)


def room(cv: Cv, x0: int, x1: int, y0: int, y1: int, seed: int, line: str = INK, dark: bool = False) -> None:
    """지붕 아래로 조금 보이는 회벽과 기둥, 띠살창"""
    one = like(cv)
    ramp = (IVORY[2], IVORY[3], WOOD[2]) if not dark else (IVORY[0], IVORY[1], WOOD[1])
    one.rect(x0, y0, x1 - x0, y1 - y0, ramp[1]).rect(x0, y0, x1 - x0, 3, ramp[0])
    for a in range(x0, x1, 12):
        one.rect(a, y0, 2, y1 - y0, ramp[2])
    r = rng(seed)
    for a in range(x0 + 4, x1 - 7, 12):
        if r.random() < 0.75:
            one.rect(a, y0 + 3, 7, 8, WOOD[1]).rect(a + 1, y0 + 4, 5, 6, FIRE[4] if r.random() < 0.4 else PAPER[3]).rect(a + 3, y0 + 4, 1, 6, WOOD[2]).rect(a + 1, y0 + 6, 5, 1, WOOD[2])
    over(cv, one, line)


def persimmon_tree(cv: Cv, x0: float, foot: float, tall: float, lean: float, seed: int, reach: float = 1.0, fruit: int = 2) -> None:
    """잎을 거의 떨군 감나무. 가지 끝마다 감이 등불처럼 달렸다"""
    r = rng(seed)
    # 가지를 하나씩 다듬으므로 큰 캔버스에 바로 그리면 아주 느리다
    ox, oy = round(x0) - 64, round(foot) - 96
    one, tips = Cv(128, 100), []
    x0, foot = x0 - ox, foot - oy

    def grow(a: float, b: float, ang: float, ln: float, rad: float, left: int) -> None:
        pts = [(a, b, rad)]
        for k in range(3):
            ang += r.uniform(-0.26, 0.26)
            a, b = a + math.cos(ang) * ln / 3, b - math.sin(ang) * ln / 3
            pts.append((a, b, max(0.55, rad * (0.92 - k * 0.12))))
        tube(one, pts, [HAIR[0], HAIR[1], HAIR[2], HAIR[3], ROCK[4]], seed + left, 0.7)
        if left == 0:
            tips.append((a, b))
            return
        for s in (-1, 1) if left < 3 else (-1, 0.1, 1):
            grow(a, b, ang + s * r.uniform(0.42, 0.78) + (0.12 if math.cos(ang) < 0 else -0.12), ln * r.uniform(0.62, 0.80) * reach, rad * 0.62, left - 1)
        if left < 3:
            tips.append((a + r.uniform(-3, 3), b + 4))
    grow(x0, foot, math.pi / 2 + lean, tall * 0.40, tall / 17, 3)
    paste_in(cv, one.outline(HAIR[0]), ox, oy)
    for i, (a, b) in enumerate(sorted(tips, key=lambda q: q[1])):
        a, b = round(a) + ox, round(b) + 2 + oy
        if not (4 < a < cv.w - 5 and 6 < b < foot + oy):
            continue
        if i % 4 == 3:
            cv.grid(a - 1, b - 2, [".oo", "ood", "od."], {"o": LACQ[4], "d": LACQ[3]})
        else:
            persimmon(cv, a, b, fruit, LACQ[1] if fruit < 3 else HAIR[0])


def run(cv: Cv, a: tuple[float, float, float], b: tuple[float, float, float], seed: int, lit: bool, shadow: np.ndarray | None = None, fill: float = 0.66,
        bare: np.ndarray | None = None) -> None:
    """a(먼 쪽)에서 b(가까운 쪽)까지 이어진 담 한 자락. 끝은 (x, 바닥 y, 높이). 돌과 기와가 가까울수록 커진다. bare는 돌 없이 흙만 바른 자리"""
    x, y = mesh(BW, BH)
    if a[0] == b[0]:
        b = (b[0] + 1, b[1], b[2])
    t = (x + 0.5 - a[0]) / (b[0] - a[0])
    t2 = np.clip(t, 0, 1)
    bot, h = a[1] + (b[1] - a[1]) * t2, a[2] + (b[2] - a[2]) * t2
    v = (y + 0.5 - bot + h) / h * 48
    ln = math.hypot((b[0] - a[0]) / (a[2] + b[2]) * 96, 11520 / a[2] - 11520 / b[2])
    # 비스듬한 담을 제 비율대로 좁히면 돌과 기와가 1~2px 세로줄로 부서진다
    ln = min(ln, abs(b[0] - a[0]) * 1.5)
    u = ln * t2 * b[2] / h + seed * 7.3
    on = (t >= -0.001) & (t <= 1.001)
    big = min(a[2], b[2])
    wall = on & (v >= 4) & (v <= 48)
    dark = np.full(x.shape, not lit) if shadow is None else shadow
    rubble(cv, wall, 32100 + seed, dark, 8.0 * max(1.0, 30 / big), (v < 9) * -1.1 + 0.2, u, v, fill, 38.5, bare)
    lay(cv, x * 0, [HAIR[1] if not lit else SKIN[0]], on & (v > 48) & (y <= bot + 1))
    # 담 위의 기와. 앞으로 흘러내린 면과 용마루
    c = u / 8 % 1
    tone = rng(seed + 7).random(512)[np.floor(u / 8).astype(int) % 512] - 0.5
    cop = on & (v > -7) & (v < 6.5 + np.where(c < 0.5, 1.4, -0.6))
    lev = np.where(c < 0.5, 4.6 - c * 5, 1.1) + tone * 0.8
    if big < 24:
        lev = 2.6 - (v > 2) * 1.0 + tone * 1.6
    lev = np.where(v < -3.5, 4.6, np.where(v < -2, 1.2, lev))
    tip = (np.abs(v - 6) < 2) & (c < 0.5)
    lev = np.where(tip & (big >= 24), np.where(np.abs(c - 0.25) < 0.14, 5, 3), lev)
    for ramp, w in ((GIWA, ~dark), (GIWA_SH, dark)):
        lay(cv, np.clip(np.floor(lev), 0, 5), ramp, cop & w)
    lay(cv, x * 0, [INK], on & (v <= -7) & (v > -7 - 48 / h * 1.01))


def path_up(cv: Cv) -> None:
    """언덕을 오르는 골목 바닥. 왼쪽 담의 그늘과 볕이 길을 반씩 나눈다"""
    x, y = mesh(BW, BH)
    ys = np.array([p[2] for p in LANE], float)
    lf, rt = (np.interp(y, ys, [p[k] for p in LANE]) for k in (0, 1))
    s = (x - (lf + rt) / 2) / (rt - lf) * 2
    n = fbm(x, y, 9, 1.6, 32050, 2) - 0.5
    on = (y >= ys[0] - 1) & (y <= ys[-1] + 3) & (np.abs(s) < 1.25)
    sun = s + n * 0.35 > -0.48
    near = np.hypot((x - GATE[0]) / 26, (y - GATE[1]) / 12)
    lay(cv, clean(np.clip(np.floor(2.5 + n * 1.8 - (y - 60) / 34 + np.clip(1.2 - near, 0, 1) * 2.2), 0, 4), 1), [DIRT[3], DIRT[4], DIRT[5], FOX[3], FIRE[4]], on & sun)
    lay(cv, clean((n > 0.05) + 0.0, 1), [HAIR[2], HAIR[3]], on & ~sun)


def far_gate(cv: Cv) -> None:
    """골목 끝에 열린 문 하나. 안에서 볕이 쏟아지고 그 앞에 짚공이 하나 놓였다"""
    x, y = mesh(BW, BH)
    cx, foot = GATE
    top = foot - 26
    one = like(cv)
    one.rect(cx - 15, top + 2, 31, foot - top - 1, LACQ[1])
    over(cv.paste(one.copy().outline(), 0, 0), one)
    d = np.hypot((x - cx) / 11, (y - foot + 9) / 15)
    lay(cv, np.clip(np.floor(3.6 - d * 2.4), 0, 2), [BRASS[3], FIRE[4], WHITE], (np.abs(x - cx) <= 9) & (y >= top + 5) & (y <= foot))
    for s in (-1, 1):
        cv.poly([(cx + s * 9, top + 5), (cx + s * 6, top + 7), (cx + s * 6, foot - 2), (cx + s * 9, foot)], LACQ[2] if s < 0 else LACQ[3])
        cv.rect(cx + s * 11 - 1, top + 3, 3, foot - top - 2, LACQ[3]).rect(cx + s * 11 - 1, top + 3, 1, foot - top - 2, LACQ[4]).rect(cx + s * 14 - 1, top + 5, 3, foot - top - 4, CLAY[4])
        cv.rect(cx + s * 11 - 1, foot - 1, 3, 2, IVORY[1])
    cv.rect(cx - 13, top + 2, 27, 2, LACQ[3])
    roof(cv, cx, top - 10, top + 1, 15, 24, 4, 4, 32061, ridge=2.4)


def sweep(pts: Sequence[tuple[float, float, float]]) -> np.ndarray:
    """굵기가 변하는 줄기가 덮는 자리"""
    x, y = mesh(BW, BH)
    out = np.zeros(x.shape, bool)
    for (x0, y0, r0), (x1, y1, r1) in zip(pts, pts[1:]):
        vx, vy = x1 - x0, y1 - y0
        t = np.clip(((x - x0) * vx + (y - y0) * vy) / max(vx * vx + vy * vy, 1e-6), 0, 1)
        out |= np.hypot(x - x0 - vx * t, y - y0 - vy * t) < r0 + (r1 - r0) * t
    return out


def dog_shadow() -> np.ndarray:
    """볕 든 담에 비친 개의 그림자. 앉아서 골목 끝을 바라보며 기다린다. 앞발 앞에 공 하나"""
    x, y = mesh(BW, BH)

    def oval(a: float, b: float, rx: float, ry: float) -> np.ndarray:
        return np.hypot((x - a) / rx, (y - b) / ry) < 1

    def tri(p: Pt, q: Pt, s: Pt) -> np.ndarray:
        """세 점을 시계 방향으로 적는다"""
        side = [(b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) >= 0 for a, b in ((p, q), (q, s), (s, p))]
        return side[0] & side[1] & side[2]

    out = oval(363, 77, 9.6, 7.8) | oval(353, 80, 7.6, 4.4) | oval(346.4, 78.6, 2.6, 2.4)
    out |= tri((357, 73), (359, 60), (366, 71)) | tri((364, 72), (370, 60), (373, 75))
    out |= sweep([(367, 82, 7.4), (371, 92, 9), (378, 101, 9)]) | oval(384, 100, 12.5, 10.5)
    out |= sweep([(365, 92, 4.2), (362, 110, 2.8)]) | sweep([(373, 100, 4), (372, 110, 2.8)])
    out |= sweep([(393, 101, 4), (403, 95, 4), (407, 86, 4.2), (401, 78, 3.8), (394, 80, 2.8), (394, 85, 1.6)])
    out |= oval(344, 103, 6.6, 6.6)
    # 처마 밑에 귀까지 들어오게 위아래로 누른다
    src = np.clip(np.round(110 - (110 - np.arange(BH)) / 0.88), 0, BH - 1).astype(int)
    return out[src]


def tree_shadow() -> np.ndarray:
    """왼쪽 담에 어린 감나무 가지의 그림자와 담 모퉁이의 그늘"""
    x, y = mesh(BW, BH)
    m = sweep([(136, 112, 3.8), (131, 90, 3.2), (138, 70, 2.6), (150, 58, 1.8)])
    for pts in ([(132, 88, 2.6), (118, 76, 2.0), (112, 62, 1.5)], [(134, 80, 2.2), (150, 80, 1.7), (162, 72, 1.3)], [(122, 79, 1.7), (108, 84, 1.3)]):
        m = m | sweep(pts)
    for a, b in ((162, 75), (151, 84), (108, 88), (113, 67), (125, 73), (144, 67)):
        m = m | (np.hypot(x - a, y - b) < 3.6)
    return m | (x < 60 + (y - 56) * 0.22)


def floor_edge(x: np.ndarray) -> np.ndarray:
    """앞마당이 담과 만나는 줄. 양 끝은 가까운 담을 따라 내려온다"""
    out = np.interp(x, [0, 38, 186, 306, 442, 480], [172, 113, 109, 109, 113, 172])
    return out


def ground(cv: Cv) -> None:
    """골목 어귀의 너른 흙바닥. 왼쪽에 담 그늘이 지고 가운데는 볕이 고르다"""
    x, y = mesh(BW, BH)
    # 담이 나중에 덮으므로 그 밑까지 깐다. 딱 맞추면 비스듬한 담 밑으로 하늘빛이 샌다
    on = y >= floor_edge(x) - 4
    d = np.maximum(y - 60, 1)
    u, v = (x - 240) / d * 100, 9000 / d
    n, g = fbm(u, v, 32, 4.4, 32200, 3) - 0.5, fbm(u, v, 12, 1.4, 32201, 2) - 0.5
    far = np.hypot((x - 240) / 210, (y - 178) / 76)
    lay(cv, clean((n + g * 0.7 > 0.13 + np.clip(0.95 - far, 0, 1) * 0.22) + 0.0, 3), [GROUND, DIRT[3]], on)
    # 골목에서 흘러나온 볕. 아래로 갈수록 흩어진다
    beam = 1.18 - np.abs(x - 240 + (y - 109) * 0.1) / (74 + (y - 109) * 0.9) - (y - 109) / 62 + n * 0.9 + g * 0.8
    lay(cv, x * 0, [DIRT[4]], on & (clean((beam > 0.18) + 0.0, 3) > 0))
    lay(cv, x * 0, [DIRT[5]], on & (clean((beam > 0.72) + 0.0, 3) > 0))
    # 눌린 자국은 가장자리에만 둔다. 가운데는 몹이 서는 자리다
    lay(cv, x * 0, [HAIR[3]], on & (clean((g - n * 0.4 > 0.17) + 0.0, 2) > 0) & (far > 0.80))
    lay(cv, x * 0, [ROCK[5]], on & (clean((-g - n * 0.3 > 0.20) + 0.0, 2) > 0) & (far > 0.62))
    # 담 그늘. 기와의 굴곡이 그대로 비친다
    edge = 56 + (y - 112) * 0.30 + np.where((y - (y - 112) * 0.2) % 9 < 4.5, 2.2, 0) + np.clip(y - 200, 0, 40) * 0.2
    sh = on & (x < edge)
    lay(cv, clean(np.clip(np.floor(1.5 + n * 2.4 + g * 1.4), 0, 2), 2), [HAIR[2], ROCK[3], HAIR[3]], sh)
    lay(cv, x * 0, [IVORY[0]], sh & (clean((g > 0.13) + 0.0, 2) > 0) & (x < edge - 5))
    # 담 밑의 가는 그늘
    lay(cv, x * 0, [HAIR[3]], on & (y < floor_edge(x) + 2) & ((x < LANE[-1][0]) | (x > LANE[-1][1])))
    # 공을 던지고 받던 분필 동그라미. 많이 닳았다
    q = np.hypot((x - 240) / 156, (y - 178) / 46)
    wide_ = 0.010 + 0.006 * (y - 130) / 100
    lay(cv, x * 0, [ROCK[5]], on & (np.abs(q - 1) < wide_) & (fbm(x, y, 9, 4, 32210, 2) > 0.40))


def bg() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    cv.rect(0, 0, BW, BH, BLUE[4])
    sky(cv)
    far_hills(cv)
    # 언덕 위의 먼 집들
    for cx, top, eave, hb, sd in ((196, 22, 31, 17, 1), (290, 21, 30, 18, 2)):
        room(cv, round(cx - hb * 0.7), round(cx + hb * 0.7), eave - 2, eave + 12, sd, NIGHT[2])
        roof(cv, cx, top, eave, hb * 0.6, hb, 3, 4, 32300 + sd, NIGHT[2], ridge=2, ramp=GIWA_FAR)
    yards(cv)
    path_up(cv)
    far_gate(cv)
    homes = {
        1: lambda: (smoke(cv, 197, 32, 28, 1), thatch(cv, 200, 31, 43, 17, 32311, HAIR[0])),
        2: lambda: thatch(cv, 277, 31, 44, 17, 32312, HAIR[0]),
        4: lambda: (smoke(cv, 322, 34, 30, 3), thatch(cv, 308, 32, 50, 28, 32313)),
        6: lambda: (room(cv, 134, 192, 46, 62, 5), thatch(cv, 163, 27, 48, 34, 32314)),
    }
    for i, (p, q) in enumerate(zip(LANE, LANE[1:])):
        if i in homes:
            homes[i]()
        for s in (0, 1):
            a, b = (p[s], p[2], p[3]), (q[s], q[2], q[3])
            # 해가 왼쪽에 있다. 왼쪽을 보는 면만 볕을 받는다
            run(cv, a, b, i * 2 + s, s == 1 if a[0] == b[0] else b[0] > a[0], fill=0.42 if i < 5 else 0.6)
    # 앞줄의 큰 기와집 둘과 감나무
    room(cv, 14, 104, 42, 64, 11)
    roof(cv, 56, 15, 43, 38, 62, 7, 7, 32320, ridge=4)
    room(cv, 352, 436, 44, 64, 12)
    roof(cv, 396, 21, 45, 32, 54, 7, 7, 32321, ridge=4)
    persimmon_tree(cv, 452, 70, 58, 0.12, 32330, 1.0, 3)
    persimmon_tree(cv, 122, 66, 50, -0.05, 32331, 1.0, 2)
    ground(cv)
    left, right = LANE[-1][0], LANE[-1][1]
    branch = tree_shadow()
    run(cv, (left, 109, 51), (38, 113, 54), 21, True, branch, 0.52, branch & (x > 84))
    # 돌 사이에서는 그림자가 조각나므로 그 자리만 흙으로 고쳐 바른 담이다
    run(cv, (right, 109, 51), (442, 113, 54), 22, True, dog_shadow(), 0.6, np.hypot((x - 376) / 47, (y - 92) / 34) < 1 + (fbm(x, y, 9, 9, 32345, 2) - 0.5) * 0.5)
    # 모퉁이의 가까운 담
    run(cv, (38, 113, 54), (-1, 172, 112), 23, False)
    run(cv, (442, 113, 54), (481, 172, 112), 24, True)
    # 골목 어귀의 돌기둥
    for a, lit in ((left, 0.3), (right, 0.8)):
        one = like(cv)
        rubble(one, (np.abs(x - a) <= 6) & (y >= 55) & (y <= 111), 32340 + a, bias=lit - (x - a) / 9, size=8, foot=100, fill=0.95)
        over(cv.paste(one.copy().outline(), 0, 0), one)
        roof(cv, a, 46, 56, 6, 11, 2, 5, 32342 + a, ridge=3)
    cv.rect(0, 0, BW, 2, BLUE[4])

    def near(one: Cv, px: int, py: int, dark: bool = False) -> None:
        cv.oval(px + 2, py + one.h - 6, one.w + 2, 8, HAIR[2] if not dark else HAIR[1])
        paste_in(cv, one, px, py)
    # 문까지 백 번을 오간 발자국. 멀수록 작다
    for k, (a, b) in enumerate(((150, 122), (163, 116), (181, 119), (196, 113), (212, 112), (226, 106), (238, 107), (251, 101), (262, 98), (268, 92), (261, 89), (254, 84), (243, 82), (236, 77), (226, 74), (222, 69), (225, 64))):
        if b > 95:
            paw(cv, a, b, HAIR[3])
        else:
            cv.rect(a, b, 2, 1, HAIR[3])
    for a, b in ((322, 121), (338, 115), (356, 120), (372, 114), (105, 132), (118, 126), (90, 141), (389, 118)):
        paw(cv, a, b, HAIR[3])
    # 담 밑에 굴러와 멎은 공과 담 위에 얹힌 공
    for a, b, r in ((112, 111, 6), (124, 113, 4.6), (330, 112, 5.4), (152, 45.5, 5), (418, 45.5, 5.4)):
        if b > 60:
            cv.oval(round(a - r), round(b + r - 2), round(r * 2 + 5), 4, HAIR[2])
        strawball(cv, a, b, r, 32360 + a)
    cv.oval(GATE[0] - 9, GATE[1] + 7, 11, 4, HAIR[3])
    strawball(cv, GATE[0] - 5, GATE[1] + 5, 4.4, 32350)
    ps = props()
    near(ps[f"{ID}_lamp0"], 50, 80, True)
    near(ps[f"{ID}_kennel"], 4, 128, True)
    near(ps[f"{ID}_jars"], 426, 104)
    near(ps[f"{ID}_cart"], 418, 150)
    near(ps[f"{ID}_balls"], 6, 198, True)
    near(ps[f"{ID}_sled"], 430, 202)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["##################", "##################", "##################", "########...#######", "####..........####", "###............###", "#...............##", "#.......##.......#",
        "#......###.......#", "#................#", "##..............##", "##.......##....###", "####....####..####", "##################", "##################"]


def mob(k: int) -> Image.Image:
    """이 사냥터의 몹. 아직 그림이 없으면 있는 몹으로 대신 본다"""
    name = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_yutfield.png"
    rows = Image.open(OUT / name).height // 48
    return cell(name, 0, k % rows, 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    name = "boss_balldog" if (OUT / "boss_balldog.png").exists() and (SHEETS / "boss_balldog.json").exists() else "boss_yuthorse"
    d = json.loads((SHEETS / f"{name}.json").read_text(encoding="utf-8"))
    return cell(f"{name}.png", 0, 0, d["fw"], d["fh"]), d["ox"], d["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king_: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(31900)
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
    things = [(ps[f"{ID}_{n}"].im, i, j) for n, i, j in (
        ("seat", 11, 3), ("kennel", 5, 3), ("lamp0", 7, 3), ("jars", 15, 5), ("lamp1", 16, 7), ("balls", 4, 6), ("cart", 15, 9), ("sled", 4, 9), ("bowl", 8, 9), ("jars", 11, 9), ("balls", 13, 10), ("bowl", 3, 5))]
    things.append((chest(False).im, 11, 7))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 6), (9, 7), (6, 6), (6, 8)))]
    things += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (14, 8), (12, 7)))]
    boss, ox, oy = lord()
    if king_:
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


def battle(back: Cv, king_: bool) -> Cv:
    """king_이면 왕과 몹 셋, 아니면 몹 다섯"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), 32, 61, px, py) for k, (px, py) in enumerate(((198, 176), (196, 226), (132, 138), (128, 206)))]
    if king_:
        who.append((*lord(), 336, 200))
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((1, 262, 150), (2, 254, 196), (0, 268, 230))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230), (392, 158)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def spread(ts: dict[str, Cv]) -> Cv:
    """바닥, 벽 윗면, 벽 앞면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 20, T * 8), rng(31950)
    for j in range(8):
        for i in range(20):
            name = f"floor{r.integers(6)}" if i < 10 else f"top{r.integers(2)}" if j < 6 else f"{('face', 'base')[j - 6]}{r.integers(3)}"
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    return cv


def gather(out: Path) -> None:
    """미리보기를 한 장에 모은다"""
    ims = {n: Image.open(out / f"{n}.png") for n in ("map", "map_seat", "tiles", "spread", "battle", "battle_king", "bg", "props")}
    gap = 12
    cols = ("map", "map_seat", "tiles"), ("battle", "battle_king", "bg"), ("props", "spread")
    wide_ = [max(ims[n].width for n in c) for c in cols]
    big = Image.new("RGB", (sum(wide_) + gap * 2, max(sum(ims[n].height + gap for n in c) for c in cols)), NIGHT[0])
    x0 = 0
    for names, wd in zip(cols, wide_):
        at = 0
        for n in names:
            big.paste(ims[n], (x0, at))
            at += ims[n].height + gap
        x0 += wd + gap
    big.save(out / "all.png")


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2)) for i in range(n)}
PROP_SIZES = {"balls": (42, 38), "kennel": (50, 48), "bowl": (34, 23), "jars": (50, 44), "sled": (46, 34), "cart": (58, 46), "lamp0": (32, 52), "lamp1": (32, 52), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 5, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=GROUND)
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_seat.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(spread(ts).im, out / "spread.png", 3)
        preview(wide_bg(back).im, out / "wide.png", 2)
        gather(out)
        print("바닥 밝기의 표준편차", [round(float(np.array(ts[f"{ID}_floor{i}"].im.convert("L")).std()), 1) for i in range(6)])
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
