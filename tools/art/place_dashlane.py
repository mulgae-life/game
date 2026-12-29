"""줄달음 길(dashlane)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_dashlane.py [미리보기 폴더]
- 출력: public/assets/의 tiles_dashlane·props_dashlane(png)와 bg_dashlane.png, tools/art/sheets/의 json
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
from place_cloudsea import billow
from place_dunes import curve, scatter
from place_fortuneyard import sang
from place_kitehill import cottage, range_
from place_lanternyard import like, paint
from place_mudflat import ball, standing, wide_bg
from place_pinepass import braid, over, strewn
from place_roostyard import thatch
from place_yutfield import flames
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ink, lay, mesh, paste_in, rng, tube

STEEL, IVORY, NIGHT, BLUE, ROCK = PAL["steel"], PAL["ivory"], PAL["night"], PAL["blue"], PAL["rock"]
DIRT, PAPER, BRASS, RED = PAL["dirt"], PAL["paper"], PAL["brass"], PAL["red"]
FIRE, FOX, LACQ, SKIN, ROSE = PAL["fire"], PAL["fox"], PAL["lacquer"], PAL["skin"], PAL["rose"]
TEAL, LEAF, GRASS, WATER = PAL["teal"], PAL["leaf"], PAL["grass"], PAL["water"]
GLOW, WHITE = PAL["glow"][0], "#ffffff"

ID = "dashlane"
SEAT = (160, 155)

# 어두운 색에서 밝은 색 순서
WOOD = [LACQ[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
CANE = [DIRT[1], DIRT[2], DIRT[4], PAPER[2], PAPER[3]]
STRAWS = [DIRT[1], PAPER[0], DIRT[4], PAPER[2], BRASS[3], PAPER[3]]
CRIMSON = [RED[0], RED[1], RED[2], RED[3]]
OCHRE = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
INDIGO = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
MUSLIN = [STEEL[2], IVORY[2], IVORY[3], WHITE]
JADE = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
FIVE = (CRIMSON, OCHRE, INDIGO, MUSLIN, JADE)
GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
STONE = [ROCK[1], ROCK[2], IVORY[0], IVORY[1], IVORY[2]]
IRON = [NIGHT[0], STEEL[0], STEEL[1], STEEL[2]]
# 이슬 앉은 흙둑
BANK = [ROCK[0], DIRT[0], DIRT[1], SKIN[0], DIRT[2], DIRT[3], DIRT[4]]
TURF = [LEAF[0], LEAF[1], TEAL[1], LEAF[3], LEAF[4]]
EARTH, LANE = DIRT[4], DIRT[5]

Pt = tuple[float, float]


# ---------------------------------------------------------------- 붓

def pennon(cv: Cv, x0: float, y0: float, w: int, h: float, ph: float, bands: Sequence[Sequence[str]], wave: float = 2.0, rim: Sequence[str] | None = None, line: str | None = INK, way: int = 1, fall: float = 0.0) -> None:
    """바람을 받아 뒤로 뻗은 세모 깃발. bands는 위에서 아래로 놓인 띠의 빛깔"""
    one = like(cv)
    for i in range(w):
        t = i / (w - 1)
        half = h / 2 * (1 - t) ** 0.86
        mid = y0 + h / 2 + math.sin(t * 5.4 + ph) * wave * t ** 0.7 + fall * t * h
        lit = 1.7 + math.sin(t * 5.4 + ph + 1.2) * 1.1
        for j in range(round(mid - half), round(mid + half) + 1):
            v = min(0.999, max(0.0, (j - mid + half) / max(1e-6, half * 2)))
            ramp = bands[int(v * len(bands))]
            if rim and (j - mid + half < 1.6 or mid + half - j < 1.6 or w - i < 5):
                ramp = rim
            one.px(round(x0 + way * i), j, ramp[int(min(3, max(0, lit + (0.6 if v < 0.2 else 0))))])
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def bunting(cv: Cv, pts: Sequence[Pt], n: int, w: int, h: int, line: str = INK, start: int = 0, cols: Sequence[Sequence[str]] = FIVE) -> None:
    """줄에 매단 세모 깃발 n장"""
    path = curve(pts, 12)
    for k in range(n):
        at = (k + 0.5) / n * (len(path) - 1)
        a, b = path[int(at)]
        ramp, one = cols[(k + start) % len(cols)], like(cv)
        for j in range(h):
            half = w / 2 * (1 - j / h)
            for i in range(round(a - half), round(a + half) + 1):
                one.px(i + round(j * 0.14), round(b) + j, ramp[2 if i < a + half * 0.2 else 1] if j else ramp[3])
        over(cv, one, line)
    braid(cv, path, 1.0, line, 4)


def sack(cv: Cv, cx: float, foot: float, w: float, h: float, seed: int, line: str = INK) -> None:
    """누인 쌀가마. 짚으로 엮은 몸에 새끼 두 줄을 감고, 앞쪽 마구리를 동그랗게 여몄다"""
    x, y = mesh(cv.w, cv.h)
    cy = foot - h / 2
    u, v = (x - cx) / (w / 2), (y - cy) / (h / 2)
    m = np.abs(u) ** 3.4 + np.abs(v) ** 2.6 < 1
    n = fbm(x, y, 2.0, 1.4, seed, 2) - 0.5
    paint(cv, 3.5 - v * 1.8 - u * 0.5 + n * 1.8 - (np.round(y - x * 0.0) % 3 == 0) * 0.6, STRAWS, m, line)
    for q in (-0.42, 0.30):
        at = cx + q * w / 2 + (1 - np.clip(v, -1, 1) ** 2) * 1.2
        near = np.abs(x - at) < 1.1
        lay(cv, 1.0 + (y % 3 < 1.5) - (v > 0.3), [DIRT[0], DIRT[1], DIRT[2]], m & near)
    one = like(cv)
    ex = cx - w / 2 + h * 0.20
    d = np.hypot((x - ex) / (h * 0.27), v / 0.92)
    lay(one, np.clip(np.floor(4.4 - d * 1.6 - v * 0.8), 0, 5), STRAWS, d < 1)
    lay(one, x * 0, [DIRT[2]], (np.abs(d - 0.52) < 0.16))
    over(cv, one, line if line != INK else DIRT[1])


def runner(x: np.ndarray, y: np.ndarray, cx: float, cy: float, s: float = 1.0) -> np.ndarray:
    """왼쪽으로 내닫는 쥐의 옆모습. 뾰족한 주둥이와 둥근 귀, 물결치는 긴 꼬리로 쥐임을 안다"""
    px, py = (x - cx) / s, (y - cy) / s
    on = np.hypot((px - 5) / 16.5, (py + 1) / 9.6) < 1
    on |= np.hypot((px + 12) / 9.5, (py + 1.5) / 7.8) < 1
    on |= (np.hypot(px + 11, py + 13) < 5.2) | (np.hypot(px - 0.5, py + 12.6) < 4.6)
    for pts in ([(-14, -1, 6.6), (-22, 1.5, 3.8), (-28, 3, 1.7)],
                # 앞발을 주둥이와 나란히 뻗으면 벌린 아래턱으로 보인다. 아래로 꺾어 내린다
                [(-6, 5, 4), (-13, 11, 2.6), (-20, 13.5, 2.0)], [(-1, 6, 3.6), (-4, 13, 2.4), (-9, 17, 1.8)],
                [(14, 4, 5.2), (22, 10, 3.0), (29, 9.5, 2.0)], [(11, 6, 4.4), (15, 13, 2.6), (21, 15, 1.8)],
                [(18, -3, 3.0), (27, -9, 2.0), (36, -6, 1.8), (44, -12, 1.5), (50, -11, 1.1)]):
        for a, b, r in smooth(list(pts), 8):
            on |= np.hypot(px - a, py - b) < r
    return on


def tuft(cv: Cv, x: int, foot: int, s: int, seed: int, cols: Sequence[str] = (LEAF[1], TEAL[1], LEAF[3], LEAF[4]), line: str | None = None, dew: bool = True) -> None:
    """이슬 맺힌 풀포기"""
    one, r = like(cv), rng(seed)
    for k in range(-s, s + 1):
        ln = max(2, round(s * 2.2 - abs(k) * 1.3 + r.uniform(-1, 1)))
        for j in range(ln):
            c = cols[min(len(cols) - 1, int(j / ln * len(cols)))]
            one.px(x + k + round(k * j * 0.14), foot - j, c)
        if dew and k % 3 == 0 and ln > 3:
            one.px(x + k + round(k * (ln - 1) * 0.14), foot - ln, STEEL[4])
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


# ---------------------------------------------------------------- 타일

def soil(var: int, plain: bool = False) -> Cv:
    """고르게 다진 황토. 밝기가 같고 빛깔만 다른 흙으로 얼룩을 만들어 멀리서 한 빛깔로 보인다"""
    cv = Cv(T, T).rect(0, 0, T, T, EARTH)
    # 타일 끝에 걸치는 얼룩은 모든 번호가 같다
    for x, y, ln in ((20, 2, 6), (21, 13, 6), (18, 20, 8)):
        for k in range(ln):
            cv.px((x + k) % T, y, PAPER[1])
            if 0 < k < ln - 2:
                cv.px((x + k) % T, y + 1, PAPER[1])
    # 푸른 잿빛은 서늘한 아침 기운을 내지만 많으면 가로줄로 이어진다. 타일마다 두셋만 둔다
    for x, y, i in scatter(41105, var, 6.2, 9, 3, 5 + var % 2):
        ln, c = 3 + i % 6, (ROCK[5], PAPER[1])[(i + var) % 2]
        cv.rect(x, y, ln, 1, c).rect(x + 1, y + 1, ln - 1, 1, c)
        if i % 3 == 0:
            cv.rect(x + 2, y + 2, max(1, ln - 4), 1, c)
    for x, y, i in scatter(41107, var, 8.0, 6, 2, 2 + var % 3):
        cv.rect(x, y, 2 + i % 4, 1, (DIRT[3], PAPER[0])[i % 2])
        if i % 2:
            cv.rect(x + 1, y - 1 if y else 0, 2, 1, PAPER[2])
    if plain:
        return cv
    if var == 4:
        cv.dots([(7, 14), (8, 14)], DIRT[5]).dots([(7, 15), (8, 15)], DIRT[3])
    return cv


def pawprint(cv: Cv, x: int, y: int, c: str, lit: str) -> None:
    """작은 앞발자국. 위로 내닫느라 뒤꿈치 쪽 흙이 밀렸다"""
    # 발가락을 발바닥에 붙이거나 나란히 세우면 쇠스랑으로 보인다. 점 넷을 부챗살로 띄운다
    cv.grid(x, y, [".c.c..", "......", "c...c.", "..c...", ".ccc..", ".ccc..", "..l..."], {"c": c, "l": lit})


def extra(var: int) -> Cv:
    cv = soil(6 + var, plain=True)
    if var == 0:
        # 가로지르는 짧은 횟가루 선. 끝이 밟혀 흩어졌다
        x, y = mesh(T, T)
        worn = fbm(x, y, 3, 2, 41150, 2)
        m = (np.abs(y - 12 + (worn - 0.5) * 2) < 2.6) & (x > 2) & (x < 21)
        lay(cv, x * 0, [PAPER[3]], m & (worn > 0.24))
        lay(cv, x * 0, [IVORY[3]], m & (worn > 0.36))
        lay(cv, x * 0, [WHITE], m & (worn > 0.56) & (np.abs(y - 11.5) < 1.6))
        for a, b in ((4, 17), (9, 18), (15, 16), (19, 18), (6, 7), (17, 7)):
            cv.px(a, b, IVORY[3])
        return cv
    for a, b in ((4, 14), (13, 9), (6, 2)):
        pawprint(cv, a, b, DIRT[2], PAPER[2])
    return cv


def lane(var: int, plain: bool = False) -> Cv:
    """달리는 길. 비질한 밝은 황토"""
    cv = Cv(T, T).rect(0, 0, T, T, LANE)
    for x, y, i in scatter(41205, var, 6.0, 9, 2, 5 + var % 2):
        ln = 4 + i % 5
        cv.rect(x, y, ln, 1, PAPER[2]).rect(x + 1, y + 1, ln - 1, 1, PAPER[2])
    for x, y, i in scatter(41207, var, 8.0, 6, 1, 2 + var % 2):
        cv.rect(x, y, 3 + i % 3, 1, PAPER[1] if i % 2 else PAPER[3])
    if var == 2 and not plain:
        cv.dots([(15, 8), (16, 8)], IVORY[3]).dots([(15, 9), (16, 9)], DIRT[3])
    return cv


def lane_edge(mask: int) -> Cv:
    """횟가루로 금을 그은 길의 끝. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽이 마당과 맞닿는다"""
    cv, g = lane(mask % 4, plain=True), soil(mask % 6, plain=True)
    x, y = mesh(T, T)
    near = np.full(x.shape, 99.0)
    for bit, d in ((1, y), (2, T - 1 - x), (4, T - 1 - y), (8, x)):
        if mask & bit:
            near = np.minimum(near, d)
    for bits, (cx, cy) in ((3, (14, 9)), (6, (14, 14)), (12, (9, 14)), (9, (9, 9))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 9.4 - np.hypot(x - cx, y - cy)), near)
    # 금은 타일 안에서만 흔들린다. 끝에서는 모든 번호가 같은 자리라 이어진다
    inner = np.clip(np.minimum(np.minimum(x, T - 1 - x), np.minimum(y, T - 1 - y)) / 3, 0, 1)
    n = fbm(x, y, 4, 4, 41230 + mask, 2)
    near = near + (n - 0.5) * 1.5 * np.clip(np.maximum(np.minimum(x, T - 1 - x), np.minimum(y, T - 1 - y)) / 3, 0, 1) * ((x > 1) & (x < T - 2) | (y > 1) & (y < T - 2))
    off = near < 0
    cv.im = Image.fromarray(np.where(off[:, :, None], np.array(g.im), np.array(cv.im)).astype(np.uint8), "RGBA")
    lay(cv, x * 0, [IVORY[3]], (near >= 0) & (near < 2.0))
    # 밟혀 옅어진 자리와 길로 번진 가루. 금이 끊긴 데 없이 희면 배관처럼 두드러진다
    lay(cv, x * 0, [PAPER[3]], (near >= 0) & (near < 2.0) & (n * inner > 0.50))
    lay(cv, x * 0, [PAPER[3]], (near >= 2.0) & (near < 4.0) & (n * inner > 0.55))
    return cv


def wall_top(var: int) -> Cv:
    """둑 위를 덮은 이슬 풀. 지도의 절반을 덮으므로 밝기가 가까운 풀빛만 쓴다"""
    cv = Cv(T, T).rect(0, 0, T, T, LEAF[1])
    # 큰 얼룩이나 짙은 점을 넣으면 24px마다 되풀이되는 무늬로 보인다. 밝기가 가까운 잎만 빈틈없이 엇갈려 눕힌다
    for x, y, i in strewn(41301, var, 2.7, 5, 6, 1.0):
        seam = x + 5 > T or y + 6 > T
        c = (TEAL[0], GRASS[1], TEAL[0], GRASS[1], GRASS[1], LEAF[2], TEAL[0], LEAF[2])[i % (4 if seam else 8)]
        ln, way = 3 + i % 4, (1, -1, 0)[i % 3]
        for k in range(ln):
            cv.px((x + 2 + round(way * k * 0.45)) % T, (y + 5 - k) % T, c)
    # 이슬은 한 장에만 맺힌다. 많으면 별밭이 된다
    if var:
        cv.px(9, 7, TEAL[1])
    return cv


def peek(cv: Cv, cx: int, cy: int, kind: int) -> None:
    """둑의 쥐구멍. 0은 코끝, 1은 꼬리 끝, 2는 흘린 낟알"""
    x, y = mesh(cv.w, cv.h)
    d = np.hypot((x - cx) / 5.2, (y - cy) / 4.4)
    lay(cv, x * 0, [BANK[6]], (np.hypot((x - cx) / 6.4, (y - cy) / 5.6) < 1) & (y > cy))
    lay(cv, x * 0, [BANK[2]], (np.hypot((x - cx) / 6.2, (y - cy) / 5.4) < 1) & (y <= cy))
    lay(cv, x * 0, [INK], d < 1)
    if kind == 0:
        cv.grid(cx - 4, cy - 1, ["..mhhm...", ".mhpphm..", "wmhpPhmw.", ".miiiim..", "w.iiii.w."], {"m": ROCK[3], "h": ROCK[4], "i": IVORY[2], "p": ROSE[2], "P": ROSE[1], "w": IVORY[3]})
    elif kind == 1:
        path = [(cx + 1, cy + 1), (cx - 1, cy + 3), (cx - 2, cy + 5), (cx, cy + 6), (cx + 3, cy + 5), (cx + 5, cy + 4), (cx + 6, cy + 2), (cx + 5, cy + 1)]
        cv.line([(a, b + 1) for a, b in path], ROSE[0]).line(path, ROSE[2], 2).line(path[4:], ROSE[1])
    else:
        for a, b in ((-3, 3), (0, 3), (2, 4), (-1, 5), (4, 5), (-4, 5), (1, 6)):
            cv.rect(cx + a, cy + b, 2, 1, FIRE[4] if a % 2 else PAPER[3])


def wall_column(var: int) -> tuple[Cv, Cv]:
    """길가의 흙둑 두 칸(24x48). 앞에 말뚝을 박고 새끼줄을 쳤다. 위 칸마다 쥐구멍이 하나씩 있다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    env = np.clip(np.minimum(x, T - 1 - x) / 4, 0, 1)
    n = (fbm(x, y, 5, 3, 41500 + var, 3) - 0.5) * env
    wave = np.sin(2 * math.pi * x / T)
    # 켜켜이 다진 흙. 켜마다 윗면이 볕을 받는다
    lev = np.interp(y, [0, 7, 16, 32, 48], [3.0, 5.6, 5.2, 4.0, 2.2]) + n * 3.4
    for k, b in enumerate((12, 21, 30, 38)):
        d = y - b - wave * (1.2 if k % 2 else -1.4) - n * 5 * (k != 1)
        lev += np.where((d >= 0) & (d < 1.2), -1.5, np.where((d >= 1.2) & (d < 2.6), 0.9, 0))
    lay(cv, clean(np.clip(np.floor(lev), 0, 6), 2), BANK)
    # 박힌 돌. 아무 번호나 위아래로 만나므로 칸 안에서 끝낸다
    for i, (a, b, r) in enumerate((((9, 32, 3.4), (18, 39, 3.0)), ((14, 36, 4.2),), ((10, 40, 3.0), (19, 32, 2.8)))[var]):
        ball(cv, a, b, r, r * 0.72, STONE, 41520 + var * 7 + i, 0.3, 0.5, BANK[1])
    # 구멍의 자리는 번호마다 다르다. 같은 높이에 줄지으면 아궁이로 보인다
    peek(cv, *((15, 17), (11, 16), (17, 18))[var], var)
    # 새끼줄은 모든 번호가 타일 끝에서 같은 자리를 지난다
    wide = Cv(T * 3, h)
    for k in range(-1, 4):
        path = [(4 + k * T + i * 2, 8 + 3.0 * math.sin(math.pi * i / 12)) for i in range(13)]
        braid(wide, path, 1.3, BANK[0], 4, STRAWS)
    cv.paste(wide.im.crop((T, 0, T * 2, h)), 0, 0)
    if var == 0:
        # 새끼줄에 끼운 헝겊
        cv.grid(9, 9, ["krrk", "krRk", "krrk", "kr.k", ".kk."], {"r": RED[2], "R": RED[3], "k": BANK[0]})
    elif var == 2:
        cv.grid(18, 9, ["kyyk", "kyYk", "kyyk", "k.yk", ".kk."], {"y": BRASS[2], "Y": BRASS[3], "k": BANK[0]})
    # 둑에서 넘어온 이슬 풀. 양 끝 높이가 같다
    r = rng(41540, var)
    hang = [4] + [int(v) for v in r.integers(2, 7, 7)] + [4]
    low = np.round(np.interp(np.arange(T), np.linspace(0, T, 9), hang)).astype(int)
    for i in range(T):
        jag = int(low[i]) + (i * 7 % 5 < 2)
        cv.rect(i, 0, 1, jag, LEAF[1]).px(i, jag, BANK[0]).px(i, jag - 1, LEAF[3] if i % 3 else LEAF[4])
        if i % 4 == 1:
            cv.rect(i, max(0, jag - 3), 1, 2, TEAL[1])
        if i % 9 == 4:
            cv.px(i, jag - 1, STEEL[4])
    # 둑에 박은 짧은 말뚝. 아래 칸까지 내리면 칸마다 창살이 서고, 모든 번호에 두면 우리로 보인다
    if var != 1:
        one = Cv(T, h)
        for i, c in enumerate((DIRT[2], PAPER[2], DIRT[4], DIRT[2])):
            one.rect(2 + i, 2, 1, 20 - (i in (0, 3)) * 2, c)
        one.rect(2, 1, 4, 2, PAPER[3]).rect(4, 2, 2, 1, DIRT[4]).px(4, 16, DIRT[2]).px(4, 17, DIRT[2])
        over(cv, one, ROCK[0])
        for yy, c in ((6, STRAWS[4]), (7, STRAWS[1]), (8, STRAWS[4]), (9, STRAWS[2]), (10, STRAWS[0])):
            cv.rect(2, yy, 4, 1, c)
        cv.rect(1, 6, 1, 5, ROCK[0]).rect(6, 6, 1, 5, ROCK[0])
    # 발치. 흘러내린 흙과 풀
    foot = np.round(43 + wave * 0.8 + n * 3).astype(int)
    lay(cv, x * 0, [ROCK[0]], y == foot)
    lay(cv, 0 + (y > foot + 1) * 1.0, [DIRT[3], EARTH], y > foot)
    lay(cv, x * 0, [ROCK[5]], (y > foot + 2) & (n > 0.05))
    for i, (a, s) in enumerate((((1, 2), (21, 1)), ((1, 2), (12, 2)), ((1, 2), (16, 2)))[var]):
        tuft(cv, a, 45, s, 41560 + i + var * 3, dew=i > 0)
    if var == 1:
        for a, b in ((18, 45), (20, 46), (16, 46)):
            cv.rect(a, b, 2, 1, FIRE[4])
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": soil(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": lane(i) for i in range(4)} | {f"edge{i}": lane_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

def stones(cv: Cv, cx: float, foot: float, w: float, seed: int) -> None:
    """장대를 고인 돌"""
    for i, (dx, r) in enumerate(((-0.6, 0.42), (0.6, 0.40), (0.0, 0.50))):
        ball(cv, cx + dx * w, foot - r * w * 0.62, r * w, r * w * 0.72, STONE, seed + i, 0.2, 0.5)


def flagpole(cv: Cv, x: float, top: float, foot: float, r: float, seed: int, lean: float = 0.0) -> None:
    one = like(cv)
    m = tube(one, [(x + lean, top, r), (x, foot, r * 1.2)], CANE, seed, 0.2)
    _, y = mesh(cv.w, cv.h)
    lay(one, y * 0, [DIRT[2]], m & (np.round(y - top) % 11 == 8))
    over(cv, one)


def flags() -> Cv:
    """오색 세모 깃발을 단 장대. 아래에 노란 작은 깃발을 하나 더 달았다"""
    cv = Cv(50, 74)
    flagpole(cv, 10, 6, 66, 1.8, 41601)
    pennon(cv, 13, 9, 34, 25, 0.4, FIVE, 2.4)
    pennon(cv, 13, 37, 25, 15, 1.6, (OCHRE,), 1.8, CRIMSON)
    for yy in (11, 31, 39, 49):
        cv.rect(8, yy, 5, 2, RED[2]).rect(8, yy, 3, 1, RED[3])
    # 꼭대기의 놋쇠 구슬과 꿩 깃
    one = like(cv)
    one.line([(10, 5), (5, 1)], LACQ[3], 2).line([(11, 5), (15, 1)], DIRT[2], 2).px(5, 1, IVORY[3]).px(15, 1, IVORY[3])
    over(cv, one)
    ball(cv, 10, 6, 3.4, 3.2, GOLD, 41602)
    stones(cv, 10, 71, 7, 41603)
    tuft(cv, 21, 71, 3, 41604, line=INK)
    return ink(cv)


def drum() -> Cv:
    """출발을 알리는 북. 쥐가 오르내리는 작은 사다리가 기대어 있다"""
    cv = Cv(54, 58)
    x, y = mesh(cv.w, cv.h)
    # 받침
    for a, b in (((12, 14), (7, 53)), ((40, 14), (45, 53))):
        one = like(cv)
        tube(one, [(*a, 2.4), (*b, 2.8)], WOOD, 41611 + a[0], 0.4)
        over(cv, one)
    one = like(cv)
    tube(one, [(5, 47, 2.2), (47, 47, 2.2)], WOOD, 41613, 0.4)
    over(cv, one)
    # 북통의 두께가 오른쪽 아래로 비친다
    d2 = np.hypot((x - 28.5) / 20, (y - 25) / 20)
    paint(cv, 3.0 - (x - 26) / 20 * 1.2 - (y - 24) / 20 * 1.0, [LACQ[0], RED[0], RED[1], RED[2]], d2 < 1)
    d, a = np.hypot(x - 25, y - 23), np.arctan2(y - 23, x - 25)
    paint(cv, 2.8 - (x - 25) / 20 - (y - 23) / 20 * 1.2, CRIMSON, d < 20)
    lay(cv, x * 0, [BRASS[3]], (d > 17) & (d < 19) & (np.abs(((a / (2 * math.pi) * 14) % 1) - 0.5) < 0.17))
    paint(cv, 3.3 - (x - 25) / 16 * 0.7 - (y - 23) / 16 * 1.0 + (fbm(x, y, 6, 6, 41614, 2) - 0.5), [PAPER[1], PAPER[2], PAPER[3], IVORY[3]], d < 16, LACQ[0])
    # 세 빛깔이 맴도는 무늬. 치면 달리라는 북이라 바람개비처럼 돈다
    w = ((a / (2 * math.pi) + d * 0.045) * 3) % 3
    for k, ramp in enumerate((CRIMSON, OCHRE, INDIGO)):
        lay(cv, (d < 6) * 0.0 + 1 + ((x + y) < 47), ramp, (d < 9.4) & (np.floor(w) == k))
    lay(cv, x * 0, [LACQ[0]], (d >= 9.4) & (d < 10.4))
    # 쥐가 오르는 사다리
    one = like(cv)
    one.line([(3, 54), (13, 34)], DIRT[3], 2).line([(9, 55), (19, 35)], DIRT[2], 2)
    for i in range(5):
        one.line([(5 + i * 2, 52 - i * 4), (10 + i * 2, 53 - i * 4)], DIRT[4])
    over(cv, one)
    # 북채 한 쌍
    for p, q in (((33, 53), (47, 29)), ((49, 53), (37, 31))):
        one = like(cv)
        one.line([p, q], DIRT[4], 2).line([(p[0] + 1, p[1]), (q[0] + 1, q[1])], DIRT[2])
        over(cv, one)
        ball(cv, q[0] + 0.5, q[1], 3.4, 3.4, [RED[1], RED[2], RED[3], SKIN[3]], 41616 + q[0])
    return ink(cv)


def gable(cv: Cv, cx: int, top: int, foot: int, half: int, seed: int, line: str = INK, bags: bool = True) -> None:
    """곳간의 몸. 널벽 가운데에 문을 열어 쌀가마가 보인다"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 1.6, 12, seed, 2) - 0.5
    m = (np.abs(x - cx) <= half) & (y >= top) & (y <= foot)
    paint(cv, 3.6 - (x - cx) / half * 1.0 + n * 1.8 - (np.round(x - cx) % 6 == 0) * 1.4 - np.clip(6 - (y - top), 0, 6) * 0.35, WOOD, m, line)
    dw = round(half * 0.52)
    lay(cv, 0 + (y > foot - 6) * 1.0, [INK, LACQ[0]], (np.abs(x - cx) <= dw) & (y >= top + 4) & (y <= foot))
    if bags:
        for a, b in ((-dw * 0.45, 0), (dw * 0.45, 0), (0, -7)):
            sack(cv, cx + a, foot + b, dw * 1.05, 8, seed + int(b) + 20, line)
    for s in (-1, 1):
        cv.rect(cx + s * (dw + 1) - (s < 0), top + 3, 2, foot - top - 2, DIRT[4] if s < 0 else DIRT[2])
    cv.rect(cx - dw - 2, top + 2, dw * 2 + 5, 2, DIRT[4]).rect(cx - dw - 2, top + 4, dw * 2 + 5, 1, LACQ[0])


def barn() -> Cv:
    """쌀가마를 쌓은 작은 곳간. 벽 아래를 갉아 낸 구멍에서 쌀이 샌다"""
    cv = Cv(62, 62)
    for px in (14, 31, 48):
        ball(cv, px, 55, 5, 4, STONE, 41630 + px)
    gable(cv, 31, 24, 53, 21, 41631)
    # 쥐구멍과 샌 쌀
    x, y = mesh(cv.w, cv.h)
    lay(cv, x * 0, [INK], np.hypot((x - 47) / 3.6, (y - 48) / 4.4) < 1)
    one = like(cv)
    lay(one, np.clip(np.floor(3.4 - (x - 47) / 9 - (y - 52) / 4), 0, 3), [PAPER[1], PAPER[3], IVORY[3], WHITE], (np.hypot((x - 48) / 9, (y - 57) / 5.6) < 1) & (y < 58))
    # 낟알이 보이지 않으면 눈더미로 읽힌다
    lay(one, x * 0, [PAPER[1]], alpha(one) & ((np.round(x) * 2 + np.round(y) * 3) % 7 == 0))
    over(cv, one)
    thatch(cv, 31, 9, 24, 28, 41640, [DIRT[1], DIRT[2], PAPER[0], DIRT[4], PAPER[2]], [PAPER[2], BRASS[3], PAPER[3]], -0.12)
    # 처마에 말리는 붉은 고추 한 줄과 수수 이삭
    one = like(cv)
    for k in range(4):
        for s in (-1, 1):
            a, b = 14 + s, 29 + k * 3 + (s > 0)
            one.line([(a, b), (a + s * 2, b + 2)], CRIMSON[3 if s < 0 else 2]).px(a + s * 2, b + 3, CRIMSON[2 if s < 0 else 1])
        one.px(14, 29 + k * 3, LEAF[4])
    over(cv, one)
    one = like(cv)
    for s, ln in ((-1, 8), (1, 7), (0, 10)):
        for k in range(ln):
            a, b = 48 + round(s * (k / ln) ** 0.6 * 3), 29 + k
            one.px(a, b, GOLD[3 if (k + s) % 2 else 2]).px(a + 1, b, GOLD[2 if (k + s) % 2 else 1])
    one.rect(47, 29, 4, 2, CRIMSON[2])
    over(cv, one)
    sack(cv, 13, 59, 21, 12, 41650)
    return ink(cv)


def sweet(cv: Cv, cx: float, cy: float, w: float, h: float, deg: float, seed: int, cut: bool = False) -> None:
    """고구마. cut이면 반으로 갈라 노란 속이 보인다"""
    x, y = mesh(cv.w, cv.h)
    a = math.radians(deg)
    u, v = ((x - cx) * math.cos(a) + (y - cy) * math.sin(a)) / w, ((y - cy) * math.cos(a) - (x - cx) * math.sin(a)) / h
    q = np.abs(u) ** 1.7 + np.abs(v) ** 2 / np.clip(1.1 - np.abs(u) * 0.3, 0.3, 2)
    n = fbm(x, y, 3, 2, seed, 2) - 0.5
    paint(cv, 2.5 - (x - cx) / w * 0.7 - (y - cy) / h * 1.1 + n * 1.6, [ROSE[0], ROSE[0], ROSE[1], ROSE[2]], q < 1)
    if cut:
        lay(cv, 1.0 + (v < 0.1), [FOX[2], FIRE[3], FIRE[4]], np.abs(u) ** 1.7 + np.abs(v + 0.25) ** 2 / 0.35 < 0.72)


def cheese() -> Cv:
    """이긴 사람의 상. 구멍 숭숭한 노란 콩메주와 고구마"""
    cv = Cv(52, 48)
    sang(cv, 26, 32, 23, 45, WOOD, 41660, BRASS[2])
    x, y = mesh(cv.w, cv.h)
    # 메주 덩이. 윗면과 앞면이 갈려 상자처럼 선다
    one = like(cv)
    one.poly([(5, 14), (13, 7), (36, 7), (31, 14)], FIRE[4]).poly([(5, 14), (31, 14), (31, 31), (5, 31)], BRASS[3]).poly([(31, 14), (36, 7), (36, 24), (31, 31)], BRASS[2])
    one.rect(5, 28, 26, 3, BRASS[2]).rect(5, 14, 26, 1, WHITE).rect(5, 15, 1, 15, FIRE[4]).line([(32, 30), (36, 25)], BRASS[1])
    over(cv, one)
    for a, b, rx, ry in ((11, 20, 3.4, 3.0), (20, 25, 2.6, 2.4), (25, 18, 2.2, 2.0), (12, 27, 1.7, 1.5)):
        d = np.hypot((x - a) / rx, (y - b) / ry)
        lay(cv, 0 + (np.hypot((x - a - 0.8) / rx, (y - b - 1) / ry) < 0.9) * 1.0, [BRASS[0], BRASS[1]], d < 1)
    for a, b in ((18, 10), (27, 11)):
        cv.oval(a, b - 1, 4, 2, BRASS[1])
    cv.rect(33, 16, 2, 3, BRASS[1])
    # 이긴 사람에게 매어 줄 붉은 끈
    one = like(cv)
    one.poly([(16, 14), (19, 14), (19, 31), (16, 31)], RED[2]).rect(16, 14, 1, 17, RED[3]).poly([(22, 7), (25, 7), (19, 14), (16, 14)], RED[3])
    cv.paste(one, 0, 0)
    one = like(cv)
    one.oval(10, 3, 8, 6, RED[2]).oval(20, 3, 8, 6, RED[2]).oval(11, 4, 4, 2, RED[3]).oval(21, 4, 4, 2, RED[3]).rect(17, 4, 4, 5, RED[3]).rect(20, 5, 1, 4, RED[1])
    over(cv, one)
    sweet(cv, 42, 28, 7.5, 4.0, -24, 41664)
    sweet(cv, 34, 29, 7.5, 3.8, 8, 41665, True)
    return ink(cv)


def jipsin(cv: Cv, cx: float, top: float, deg: float, band: Sequence[str], slim: float = 1.0) -> None:
    """뒤축을 꿰어 코가 아래로 가게 매단 짚신 한 짝"""
    x, y = mesh(cv.w, cv.h)
    a = math.radians(deg)
    dx, dy = x - cx, y - top - 8
    u, v = dx * math.cos(a) + dy * math.sin(a), dy * math.cos(a) - dx * math.sin(a)
    half = (3.9 + v * 0.10) * slim
    m = np.abs(u / half) ** 2.4 + np.abs(v / 8.4) ** 2.8 < 1
    one = like(cv)
    lay(one, np.clip(np.floor(3.3 - u * 0.36 - (np.round(v) % 2 == 0) * 0.9), 0, 5), STRAWS, m)
    # 신 속의 그늘과 앞총
    lay(one, x * 0, [LACQ[0]], (np.hypot(u / (2.3 * slim), (v + 2.2) / 4.4) < 1))
    lay(one, 1.0 + (np.round(u) % 2), band, m & (v > 2.0) & (v < 3.8))
    over(cv, one)


def shoes() -> Cv:
    """달리다 벗어 놓은 짚신. 말뚝 사이 새끼줄에 줄줄이 달렸다"""
    cv = Cv(54, 46)
    for px in (5, 48):
        one = like(cv)
        tube(one, [(px, 5, 2.2), (px, 41, 2.6)], WOOD, 41670 + px, 0.5)
        one.rect(px - 2, 3, 4, 2, PAPER[2])
        over(cv, one)
    path = curve([(5, 9), (16, 12), (27, 13), (38, 12), (48, 9)], 6)
    braid(cv, path, 1.3, INK, 4, STRAWS)
    # 세 켤레가 붙으면 한 덩이로 뭉친다. 켤레 사이를 띄우고 높이를 달리한다
    for i, (px, band) in enumerate(((14.5, CRIMSON), (27, INDIGO), (39.5, OCHRE))):
        top = 15 + (i == 1) * 3
        for s in (-1, 1):
            cv.line([(round(px), 13), (round(px + s * 2), top)], PAPER[3])
        jipsin(cv, px + 2.6, top + (i % 2), 0, band, 0.72)
        jipsin(cv, px - 2.6, top + 1 - (i % 2), 0, band, 0.72)
    # 말뚝에 감은 새끼
    for px in (5, 48):
        for yy in (8, 11):
            braid(cv, [(px - 3, yy), (px + 3, yy + 1)], 1.2, INK, 3, STRAWS)
    tuft(cv, 6, 43, 3, 41680, line=INK)
    tuft(cv, 47, 43, 3, 41681, line=INK)
    # 떨어진 한 짝
    x, y = mesh(cv.w, cv.h)
    one = like(cv)
    d = np.hypot((x - 26) / 9, (y - 41) / 3.6)
    lay(one, np.clip(np.floor(3.8 - (y - 41) * 0.5 - (np.round(x) % 2) * 0.7), 0, 5), STRAWS, d < 1)
    lay(one, x * 0, [LACQ[0]], np.hypot((x - 23) / 4.4, (y - 40.4) / 1.6) < 1)
    lay(one, x * 0, [RED[2]], (d < 1) & (np.abs(x - 29) < 0.9))
    over(cv, one)
    return ink(cv)


def hurdle() -> Cv:
    """넘어 달리는 낮은 나무 틀. 붉은 천과 흰 천을 번갈아 감아 멀리서도 보인다"""
    cv = Cv(52, 38)
    x, y = mesh(cv.w, cv.h)
    for px in (9, 42):
        one = like(cv)
        tube(one, [(px, 7, 2.0), (px, 33, 2.2)], WOOD, 41690 + px, 0.4)
        over(cv, one)
        one = like(cv)
        one.poly([(px - 7, 35), (px + 7, 35), (px + 4, 31), (px - 4, 31)], DIRT[2]).line([(px - 4, 31), (px + 4, 31)], DIRT[4])
        over(cv, one)
    one = like(cv)
    tube(one, [(7, 23, 1.5), (44, 23, 1.5)], WOOD[1:], 41694, 0.3)
    over(cv, one)
    # 비스듬히 감은 띠. 곧게 끊으면 책등으로 보인다
    m = (x >= 3) & (x <= 48) & (np.abs(y - 10.5) < 4.2)
    p = np.floor((x + y * 0.8) / 7) % 2
    lev = 3.2 - (y - 6) * 0.36
    one = like(cv)
    lay(one, np.clip(np.floor(lev), 0, 3), CRIMSON, m & (p == 0))
    lay(one, np.clip(np.floor(lev), 0, 3), MUSLIN, m & (p == 1))
    over(cv, one)
    for px in (9, 42):
        braid(cv, [(px - 3, 8), (px + 3, 13)], 1.2, INK, 3, STRAWS)
        braid(cv, [(px + 3, 8), (px - 3, 13)], 1.2, INK, 3, STRAWS)
    # 가운데 매단 방울
    ball(cv, 26, 18, 3.2, 3.2, GOLD, 41696)
    cv.rect(24, 19, 4, 1, BRASS[0]).px(26, 20, INK)
    return ink(cv)


def lamp(k: int) -> Cv:
    """길가의 횃불. 장마다 불꽃이 너울거린다"""
    cv = Cv(30, 60)
    one = like(cv)
    tube(one, [(15, 27, 2.6), (15, 55, 2.2)], WOOD, 41701, 0.5)
    over(cv, one)
    for yy in (40, 43):
        braid(cv, [(11.5, yy), (18.5, yy + 1)], 1.3, INK, 3, STRAWS)
    flames(cv, 15, 23, 9, 20, k, 2)
    # 쇠 바구니
    one = like(cv)
    one.poly([(6, 20), (24, 20), (20, 31), (10, 31)], IRON[1])
    a = alpha(one)
    x, y = mesh(cv.w, cv.h)
    lay(one, 1.0 + (y > 25), [FIRE[3], FIRE[2], FIRE[1]], a & (np.round(x) % 4 < 2) & (y > 22) & (y < 29))
    one.rect(5, 19, 20, 3, IRON[2]).rect(5, 19, 13, 1, STEEL[3]).rect(9, 30, 12, 2, IRON[1]).rect(9, 30, 6, 1, IRON[3])
    over(cv, one)
    stones(cv, 15, 57, 7, 41705)
    ink(cv)
    # 튀는 불티
    for a_, b_ in (((5, 9), (24, 5)), ((8, 4), (26, 11)))[k]:
        cv.px(a_, b_, FIRE[3])
    return cv


def gatepost(cv: Cv, px: int, top: int, foot: int, seed: int) -> None:
    """결승문의 기둥. 붉은 칠을 하고 위아래에 색동 천을 둘렀다. 붉고 흰 나선은 사탕으로 보인다"""
    x, y = mesh(cv.w, cv.h)
    m = (np.abs(x - px) <= 6) & (y >= top) & (y <= foot)
    u = (x - px) / 6
    lev = 2.6 - u * 1.5 + (fbm(x, y, 1.5, 9, seed, 2) - 0.5) * 1.0
    one = like(cv)
    lay(one, np.clip(np.floor(lev), 0, 3), CRIMSON, m)
    bow = np.sqrt(np.clip(1 - u**2, 0, 1)) * 2
    for y0, cols in ((50, (JADE, MUSLIN, INDIGO, OCHRE)), (87, (OCHRE, INDIGO, MUSLIN, JADE))):
        for i, ramp in enumerate(cols):
            lay(one, np.clip(np.floor(lev + 0.3), 0, 3), ramp, m & (y - bow >= y0 + i * 3) & (y - bow < y0 + i * 3 + 3))
    over(cv, one)
    # 주춧돌과 밑동의 놋쇠 테
    one = like(cv)
    one.rect(px - 7, foot - 9, 15, 4, BRASS[2]).rect(px - 7, foot - 9, 9, 1, FIRE[4]).rect(px - 7, foot - 6, 15, 1, BRASS[0])
    over(cv, one)
    ball(cv, px, foot + 1, 11, 6.4, STONE, seed + 3, 0.2, 0.6)


def torn(cv: Cv, hole: np.ndarray, cloth: np.ndarray, seed: int) -> None:
    """뚫린 구멍 둘레로 말려 나온 천 조각과 갈라진 금"""
    x, y = mesh(cv.w, cv.h)
    ys, xs = np.nonzero(hole)
    cx, cy = xs.mean(), ys.mean()
    rim = hole & ~(np.roll(hole, 1, 0) & np.roll(hole, -1, 0) & np.roll(hole, 1, 1) & np.roll(hole, -1, 1))
    ry, rx = np.nonzero(rim)
    ang = np.arctan2(ry - cy, (rx - cx) * 0.6)
    r = rng(seed)
    # 천이 찢어진 금. 구멍에서 바깥으로 뻗는다
    for a, ln in ((-2.75, 8), (3.05, 9), (-0.95, 7), (0.75, 8), (2.35, 7), (1.57, 6)):
        i = int(np.argmin(np.abs(ang - a)))
        px, py = int(rx[i]), int(ry[i])
        dx, dy = px - cx, (py - cy) * 1.8
        q = math.hypot(dx, dy)
        path = [(round(px + dx / q * k), round(py + dy / q * k + (k // 3 % 2))) for k in range(ln)]
        for p in path:
            if cloth[p[1], p[0]] and not hole[p[1], p[0]]:
                cv.px(*p, STEEL[1]).px(p[0], p[1] + 1, WHITE)
    # 귀, 주둥이, 꼬리의 윤곽은 비워 두고 등과 엉덩이에만 둔다
    for a in (-1.15, 0.45):
        i = int(np.argmin(np.abs(ang - a)))
        px, py = int(rx[i]), int(ry[i])
        dx, dy = px - cx, (py - cy) * 1.8
        ln = math.hypot(dx, dy)
        dx, dy = dx / ln, dy / ln
        s = r.uniform(2.6, 3.8)
        # 앞으로 튀어나온 천 조각. 쥐가 이쪽으로 뚫고 나왔다
        one = like(cv)
        one.poly([(round(px - dy * s * 0.6), round(py + dx * s * 0.6)), (round(px + dy * s * 0.6), round(py - dx * s * 0.6)), (round(px + dx * s * 1.3), round(py + dy * s * 1.3 + 1))], WHITE)
        one.im = Image.fromarray(np.where((cloth | hole)[:, :, None], np.array(one.im), 0).astype(np.uint8), "RGBA")
        over(cv, one, STEEL[1])


def melt(cv: Cv, soil: Cv, c: str) -> Cv:
    """외곽선을 두르되 드러난 땅의 가장자리는 땅빛 c로 둔다. 땅까지 검게 두르면 널판 위에 선 것으로 보인다. soil은 땅만 그렸을 때의 그림"""
    open_ = alpha(soil) & (np.array(cv.im) == np.array(soil.im)).all(2)
    bare = np.zeros((cv.h, cv.w), bool)
    bare[1:-1, 1:-1] = alpha(cv)[1:-1, 1:-1]
    ink(cv)
    near = np.roll(open_, 1, 0) | np.roll(open_, -1, 0) | np.roll(open_, 1, 1) | np.roll(open_, -1, 1)
    lay(cv, np.zeros((cv.h, cv.w)), [c], alpha(cv) & ~bare & near)
    return cv


def seat() -> Cv:
    """왕의 자리: 결승선의 커다란 문. 흰 천 한가운데가 달려 나간 쥐의 모양대로 벌써 뚫렸고 아침 해가 그리로 비친다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 왕의 머리 위로 구멍이 보이도록 천은 높이 두고 기둥만 늘인다
    dip = h - 146
    # 결승선의 다진 흙과 횟가루 선
    n = fbm(x, y, 12, 3, 41710, 2) - 0.5
    rim = np.hypot((x - 80) / 78, (y - 136 - dip) / 9) + n * 0.5
    paint(cv, 3.2 - (y - 130 - dip) * 0.13 + n * 1.6, [DIRT[2], DIRT[3], DIRT[4], DIRT[4], DIRT[5]], (rim < 1) & (np.abs(x - 80) < 76) & (y < 144 + dip - (n > 0.05)))
    lay(cv, 1.0 + (y < 137 + dip) + (n > 0.1), [PAPER[2], IVORY[2], IVORY[3], WHITE], (np.abs(y - 137.0 - dip) < 2.7) & (np.abs(x - 80) < 66 + n * 8) & (n > -0.22))
    soil_ = cv.copy()
    # 흰 천
    u = (x - 24) / 112
    arc = np.sin(np.clip(u, 0, 1) * math.pi)
    side = 0.055 * (1 - ((y - 70) / 32) ** 2)
    top, low = 41 + arc * 4, 103 - arc * 5 + np.sin(x * 0.42) * 1.2
    m = (u >= side) & (u <= 1 - side) & (y >= top) & (y <= low)
    pull = np.zeros(x.shape)
    for px, py in ((24, 41), (136, 41), (24, 103), (136, 103)):
        reach = np.hypot(x - px, y - py)
        a = np.degrees(np.arctan2(np.abs(y - py), np.abs(x - px)))
        pull += np.where((np.abs(a - 12) < 3) | (np.abs(a - 36) < 3) | (np.abs(a - 60) < 3), np.clip(1 - reach / 42, 0, 1) * 1.9, 0)
    hole = runner(x, y, 74, 67, 1.12) & m
    shine = np.exp(-(np.hypot((x - 78) / 52, (y - 70) / 30) ** 2))
    lev = 2.5 + shine * 1.9 - pull + (fbm(x, y, 9, 14, 41720, 2) - 0.5) * 1.3 - (u - 0.4) * 0.6
    paint(cv, lev, [STEEL[2], STEEL[3], STEEL[4], IVORY[3], WHITE], m)
    # 위아래에 두른 붉은 단
    for a, b in ((top + 2, top + 6), (low - 7, low - 2)):
        lay(cv, np.clip(np.floor(2.5 - pull * 0.8 - (u - 0.3) * 0.8), 0, 3), CRIMSON, m & (y >= a) & (y < b))
    lay(cv, x * 0, [BRASS[3]], m & (np.abs(y - low + 9) < 0.6))
    # 구멍 너머의 아침 하늘과 들. 해가 한가운데서 비친다
    # 들까지 넣으면 빛깔이 갈려 쥐의 윤곽이 끊긴다. 천과 가장 다른 하늘빛 하나로 채우고 몸 한가운데에만 해를 둔다
    sun = np.hypot((x - 79) / 1.25, y - 66)
    lay(cv, clean(np.clip(np.floor((sun - 6) / 3.2 + n * 1.2), 0, 3), 1), [FIRE[4], GLOW, BLUE[4], BLUE[3]], hole)
    lay(cv, x * 0, [WHITE], hole & (np.hypot(x - 79, y - 66) < 5.4))
    # 천의 두께가 드리운 그늘
    lay(cv, x * 0, [BLUE[2]], hole & (~np.roll(hole, 1, 0) | ~np.roll(hole, 2, 0) | ~np.roll(hole, 1, 1)))
    lay(cv, x * 0, [INK], m & ~hole & (np.roll(hole, 1, 0) | np.roll(hole, -1, 0) | np.roll(hole, 1, 1) | np.roll(hole, -1, 1)))
    torn(cv, hole, m, 41731)
    # 기둥과 들보
    for px in (16, 144):
        gatepost(cv, px, 20, 132 + dip, 41740 + px)
        for yy in (43, 101):
            k = 1 if px < 80 else -1
            braid(cv, [(px - 6, yy - 2), (px + 6, yy + 1)], 1.6, INK, 4, STRAWS)
            braid(cv, [(px + k * 5, yy), (px + k * 13, yy + (2 if yy < 80 else -1))], 1.2, INK, 4, STRAWS)
    for yy, r_, x0 in ((33, 2.6, 6), (23, 4.2, 3)):
        one = like(cv)
        tube(one, [(x0, yy, r_), (w - 1 - x0, yy, r_)], [LACQ[0], RED[0], RED[1], RED[2], RED[3]], 41750 + yy, 0.3)
        over(cv, one)
    for px in (4, 155):
        cv.rect(px - 1, 19, 3, 9, BRASS[2]).rect(px - 1, 19, 1, 9, FIRE[4])
    # 들보 위의 해 장식과 바람에 뻗은 깃발
    for i, px in enumerate((30, 48, 112, 130)):
        one = like(cv)
        one.rect(px, 4, 2, 16, DIRT[2]).rect(px, 4, 1, 16, PAPER[2])
        over(cv, one)
        pennon(cv, px + 2, 3, 15, 10, i * 1.3, ((OCHRE,), (CRIMSON,), (OCHRE,), (CRIMSON,))[i], 1.2, (CRIMSON, OCHRE, CRIMSON, OCHRE)[i])
    # 이긴 사람에게 달아 줄 종이꽃. 톱니를 세우면 태엽으로 보이므로 꽃잎을 둥글게 접는다
    for k in (-1, 1):
        one = like(cv)
        one.poly([(80 + k * 2, 22), (80 + k * 9, 21), (80 + k * 15, 40), (80 + k * 10, 38), (80 + k * 8, 42)], BRASS[2]).line([(80 + k * 4, 24), (80 + k * 10, 38)], BRASS[3])
        over(cv, one)
    ds, a = np.hypot(x - 80, y - 16), np.arctan2(y - 16, x - 80)
    for r_, ph, ramp in ((13.4, 0.0, CRIMSON), (9.4, 0.39, MUSLIN)):
        petal = np.abs(np.cos(a * 4 + ph * 4))
        paint(cv, 2.7 - (x - 80) / 13 - (y - 16) / 13 + (petal - 0.6) * 1.6, ramp, ds < r_ * (0.80 + 0.20 * petal ** 0.6), INK if r_ > 10 else LACQ[0])
    paint(cv, 3.4 - (x - 80) / 5 - (y - 16) / 5, GOLD, ds < 4.6, LACQ[0])
    bunting(cv, [(16, 32), (48, 38), (80, 34)], 5, 9, 10, start=0)
    bunting(cv, [(80, 34), (112, 38), (144, 32)], 5, 9, 10, start=2)
    # 왼쪽에는 상으로 받은 쌀가마, 오른쪽에는 닳아 버린 짚신 더미
    sack(cv, 20, 142 + dip, 32, 14, 41760)
    sack(cv, 40, 143 + dip, 27, 12, 41761)
    sack(cv, 27, 130 + dip, 28, 13, 41762)
    for i, (a_, b_, dg) in enumerate(((128, 129, 74), (146, 128, 104), (137, 124, 88), (124, 122, 60), (147, 121, 118))):
        jipsin(cv, a_, b_ + dip, dg, FIVE[(i * 2) % 5])
    tuft(cv, 60, 143 + dip, 3, 41770, line=INK)
    tuft(cv, 108, 143 + dip, 3, 41771, line=INK)
    return melt(cv, soil_, EARTH)


def props() -> dict[str, Cv]:
    out = {"flags": flags(), "drum": drum(), "barn": barn(), "cheese": cheese(), "shoes": shoes(), "hurdle": hurdle(), "lamp0": lamp(0), "lamp1": lamp(1), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

# 길이 한 점으로 모이는 자리와 길가가 벌어지는 기울기
VP = (240, 92)
WIDE = 3.2
SUN = (240, 47)
HILL = 97


def sky(cv: Cv) -> None:
    """이른 아침의 옅은 하늘. 높은 구름이 길 끝에서 부챗살로 퍼져 바람과 빠르기가 느껴진다"""
    x, y = mesh(BW, BH)
    dx, dy = (x - SUN[0]) / 1.35, y - SUN[1] - 14
    d, a = np.hypot(dx, dy), np.arctan2(dy, dx)
    n = fbm(x, y, 70, 7, 42001, 3) - 0.5
    # 화면 맨 위로 갈수록 푸르게 되돌려 위 두 줄에서 잘린 자국이 남지 않게 한다
    v = d + n * 16 + np.clip(26 - y, 0, 26) * 4.2
    # 해무리는 해를 둥글게 두른다. 위에서 누르면 네모난 판으로 보인다
    halo = np.hypot((x - SUN[0]) / 1.5, y - SUN[1] - 8) + n * 13 + np.clip(12 - y, 0, 12) * 2
    lay(cv, clean(np.where(y < 4, 0, np.maximum((v < 88) * 1.0, (halo < 45) * 2.0)), 3), [BLUE[4], STEEL[4], GLOW], y < 118)
    # 새털구름. 해에서 멀수록 길고 굵다
    streak = fbm((a + math.pi) * 15, np.log(np.maximum(d, 4)) * 7, 1, 3.2, 42010, 3)
    # 해 바로 위의 짧은 토막은 속눈썹처럼 보여 비운다
    keep = (y > 5 + n * 6) & (d > 44) & (y < 92) & (np.abs(x - SUN[0]) > 84 + n * 30)
    lay(cv, x * 0, [WHITE], clean((keep & (streak > 0.60)) + 0.0, 3) > 0)
    lay(cv, x * 0, [STEEL[4]], clean((keep & (d > 90) & (streak > 0.53) & (streak <= 0.60)) + 0.0, 2) > 0)
    r = np.hypot(x - SUN[0], y - SUN[1])
    lay(cv, x * 0, [FIRE[4]], clean((r + n * 8 < 32) + 0.0, 2) > 0)
    lay(cv, x * 0, [BRASS[3]], r < 24.5)
    lay(cv, x * 0, [WHITE], r < 23)


def hills(cv: Cv) -> None:
    """안개에 잠긴 먼 산과 들"""
    range_(cv, [(0, 66), (50, 58), (100, 72), (150, 66), (200, 82), (240, 88), (290, 80), (340, 64), (400, 72), (440, 58), (480, 64)], 42020, 5, (STEEL[4], BLUE[4], STEEL[4]), 20)
    range_(cv, [(0, 80), (60, 84), (110, 76), (170, 86), (240, 92), (310, 86), (370, 78), (430, 86), (480, 78)], 42030, 4, (WATER[4], STEEL[3], STEEL[4]), 11)


def fields(cv: Cv) -> None:
    """길 끝으로 모이는 밭고랑. 멀수록 안개에 옅어진다"""
    x, y = mesh(BW, BH)
    d = np.maximum(y - VP[1], 0.8)
    k = (x - VP[0]) / d
    n = fbm(k * 3, 900 / d, 9, 8, 42101, 3) - 0.5
    m = y >= HILL + (fbm(x, x * 0, 24, 1, 42102, 2) - 0.5) * 3
    plot = np.floor(np.abs(k) / 5.2 + n * 0.3).astype(int) + np.floor(np.log(d) * 2.2 + n).astype(int) * 3
    row = np.sin(k * 6.2) * 0.5 + n * 1.6
    for i, (lo, hi) in enumerate(((TEAL[2], LEAF[4]), (GRASS[5], PAPER[2]), (TEAL[2], TEAL[3]), (LEAF[4], PAPER[2]))):
        lay(cv, clean((row > 0.05) + 0.0, 2), [lo, hi], m & (plot % 4 == i))
    mist = (y - HILL) / 9 + n * 1.1 + (fbm(x, y, 26, 2, 42103, 2) - 0.5) * 1.4
    lay(cv, clean((mist < 0.25) + 0.0, 2), [TEAL[3], STEEL[4]], m & (clean((mist < 0.62) + 0.0, 3) > 0))


def farlife(cv: Cv) -> None:
    """들 건너의 집과 짚가리. 짚가리 위에서 고양이 하나가 하품하며 잔다"""
    for px, foot, s in ((66, 99, 0), (84, 101, 1), (52, 103, 0), (408, 100, 0), (424, 103, 1)):
        cottage(cv, px, foot, s)
    x, y = mesh(BW, BH)
    for cx, foot, r in ((38, 103, 9), (120, 103, 9), (101, 105, 17)):
        u, v = (x - cx) / r, np.minimum((y - foot) / (r * 1.75), 0)
        m = (np.abs(u) < np.clip(1.10 - (-v) ** 2.2 * 0.8, 0, 1)) & (y <= foot) & (v > -1)
        n = fbm(x, y, 1.4, 5, 42140 + cx, 2) - 0.5
        lay(cv, np.clip(np.floor(2.4 - u * 1.9 + n * 1.8), 0, 3), [PAPER[0], DIRT[4], PAPER[2], BRASS[3]], m)
        lay(cv, x * 0, [DIRT[2]], m & (np.abs(v + 0.62) < 0.04))
    cat = Cv(20, 13)
    cat.grid(1, 1, [".h...h..........", ".hh.hh....hhh...", ".hhhhhh.hhhhmhh.", "hkkhkkhhhmhhhmhh", "hhpphhhhhhmhhhmh", ".wwwwhhhhhhhhhhh", "..wwhhhhhhhhhhdt", "ttttttttttttttt."], {"h": ROCK[4], "m": ROCK[3], "d": ROCK[3], "k": ROCK[1], "p": ROSE[2], "w": IVORY[3], "t": ROCK[3]})
    # 가까운 깃발에 가리지 않게 가장 높은 짚가리에 올린다
    paste_in(cv, cat.outline(ROCK[1]), 92, 68)


def dust(cv: Cv) -> None:
    """앞질러 달려가는 먼지구름. 쥐의 모양으로 뭉쳤고 뒤로 갈수록 흩어진다. 윤곽을 두르지 않아 적으로 보이지 않는다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 5, 4, 42160, 2) - 0.5
    body = runner(x + n * 1.4, y + n * 1.4, 336, 69, 1.12)
    cloudy = [PAPER[1], PAPER[2], PAPER[3], GLOW, WHITE]
    # 뒤로 끌리는 먼지. 꼬리에서 화면 끝까지 부풀며 옅어진다
    tail = like(cv)
    r = rng(42161)
    puffs = [(362 + i * 9.5, 88 - i * 0.7 + float(r.uniform(-3, 2)), 5.0 + i * 0.75 + float(r.uniform(-1, 1.6))) for i in range(14)]
    billow(tail, puffs, cloudy, 42162, 0.04, 0.72, 99)
    cv.paste(tail, 0, 0)
    foot = like(cv)
    billow(foot, [(312 + i * 9, 93 + (i % 2), 4.6 + i % 3) for i in range(7)], cloudy, 42163, 0.06, 0.6, 98)
    cv.paste(foot, 0, 0)
    lev = 3.3 - (y - 69) / 12 * 1.6 - (x - 330) / 60 + n * 2.6
    one = like(cv)
    lay(one, clean(np.clip(np.floor(lev), 0, 4), 2), cloudy, body)
    # 귀 속은 넓고 옅게, 눈은 작고 짙게. 귀 속을 짙은 점으로 찍으면 그것이 눈으로 보인다
    for a, b, r_ in ((323.2, 54.8, 3.4), (336.2, 55.2, 2.6)):
        lay(one, x * 0, [SKIN[3]], np.hypot(x - a, y - b) < r_)
    one.rect(316, 65, 2, 3, DIRT[2]).px(316, 65, WHITE).rect(305, 71, 2, 2, SKIN[2])
    lay(cv, x * 0, [PAPER[1]], alpha(one.copy().outline()) & ~alpha(one))
    cv.paste(one, 0, 0)


def farbarn(cv: Cv) -> None:
    """길 끝의 곳간. 해를 등지고 섰고 열린 문에서 금빛이 샌다"""
    one = Cv(96, 60)
    x, y = mesh(96, 60)
    gable(one, 48, 24, 48, 27, 42180, LACQ[0], False)
    door = (np.abs(x - 48) <= 13) & (y >= 29) & (y <= 48)
    lay(one, np.clip(np.floor((48 - y) / 5.5 + np.abs(x - 48) / 9), 0, 3), [FIRE[4], BRASS[3], FIRE[3], FOX[2]], door)
    # 문 안에 쌓인 가마. 뭉갠 타원 셋은 입술로 보이므로 문간의 것과 같은 가마를 쌓는다
    for a, b in ((43, 48), (54, 48), (48, 43)):
        sack(one, a, b, 11, 6, 42190 + a, LACQ[1])
    thatch(one, 48, 9, 26, 38, 42181, [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]], [PAPER[2], BRASS[3], FIRE[4]], 0.06, LACQ[0])
    for a, b in ((22, 48), (32, 49), (27, 42), (68, 49), (77, 48), (72, 42)):
        sack(one, a, b, 12, 7, 42185 + a, LACQ[0])
    paste_in(cv, one, VP[0] - 48, 51)


def edge(foot: float) -> float:
    """길가의 가로 자리. foot은 땅의 세로 자리"""
    return WIDE * (foot - VP[1])


def ground(cv: Cv) -> None:
    """앞으로 곧게 뻗은 달리기 길. 가운데는 밝기가 같은 흙빛만 써서 조용하다"""
    x, y = mesh(BW, BH)
    d = np.maximum(y - VP[1], 1)
    k = (x - VP[0]) / d
    land = (y >= 99) & (np.abs(k) < WIDE)
    u, v = k * 100, 9000 / d
    # 땅의 좌표를 흔들어 잡음의 네모난 칸이 드러나지 않게 한다
    bend = fbm(u + 300, v + 40, 40, 9, 42200, 2) - 0.5
    n = fbm(u + bend * 60, v + bend * 9, 26, 3.4, 42201, 3) - 0.5
    g = fbm(u + bend * 50, v + bend * 12, 60, 1.5, 42202, 2) - 0.5
    lay(cv, clean((n + g * 0.6 > 0.04) + 0.0, 3), [EARTH, PAPER[1]], land)
    lay(cv, x * 0, [ROCK[5]], land & (clean((n - g * 0.7 < -0.19) + 0.0, 3) > 0))
    # 먼 길은 아침 해를 받아 밝다
    far = (y - 99) / 34 + n * 1.0 + np.abs(k) / WIDE * 0.25
    lay(cv, clean(np.clip(np.floor(far * 3.2), 0, 2), 2), [FIRE[4], PAPER[3], DIRT[5]], land & (clean((far < 0.86) + 0.0, 3) > 0))
    # 둑의 그늘
    rim = np.abs(k) / WIDE + n * 0.10
    lay(cv, x * 0, [DIRT[3]], land & (clean((rim > 0.93) + 0.0, 2) > 0) & (y > 106))
    # 칸을 가르는 횟가루 선. 가운데로 갈수록 닳아 옅다
    worn = fbm(x, y, 7, 4, 42210, 2)
    for q, c, keep in ((0.84, IVORY[3], 0.34), (0.42, PAPER[2], 0.50)):
        w = 0.020 if q > 0.5 else 0.012
        lay(cv, x * 0, [c], land & (np.abs(np.abs(k) / WIDE - q) < w) & (worn > keep) & (y > 103))
    # 앞쪽의 출발선
    line = (np.abs(y - 219 + (worn - 0.5) * 1.6) < 3.6) & land
    lay(cv, x * 0, [PAPER[3]], line & (worn > 0.30))
    lay(cv, x * 0, [IVORY[3]], line & (worn > 0.42) & (np.abs(y - 219) < 3))


def bank(cv: Cv) -> None:
    """길을 따라 멀어지는 낮은 흙둑. 위에는 이슬 풀이 덮이고 구멍마다 누가 내다본다"""
    x, y = mesh(BW, BH)
    side = np.abs(x - VP[0])
    foot = VP[1] + side / WIDE
    d = foot - VP[1]
    along = np.log(np.maximum(d, 1)) * 30 * np.sign(x - VP[0])
    lump = fbm(along + 500, x * 0, 5, 1, 42301, 2) - 0.5
    tall = d * (0.50 + lump * 0.14)
    v = (foot - y) / np.maximum(tall, 1)
    m = (v >= 0) & (v <= 1) & (d > 8)
    n = fbm(along * 2 + 500, v * 9, 5, 3, 42302, 3) - 0.5
    # 켜를 곧게 그으면 널빤지로 보인다. 덩이진 흙 위에 끊긴 금만 하나 둔다
    clod = fbm(along * 1.6 + 500, v * 9, 5, 2.4, 42305, 2) - 0.5
    lev = 2.4 + v * 3.2 + n * 3.0 + clod * 4.0
    q = v - 0.42 - lump * 0.5 - n * 0.4
    lev += np.where((np.abs(q) < 0.03) & (clod > -0.06), -1.8, 0)
    lay(cv, clean(np.clip(np.floor(lev), 0, 6), 3), BANK, m)
    for px, up, r_ in ((14, 0.16, 4.4), (36, 0.52, 3.4), (60, 0.30, 3.8), (134, 0.25, 2.2), (466, 0.50, 4.0), (424, 0.30, 3.8), (362, 0.55, 2.2), (344, 0.22, 2.2)):
        dd = abs(px - VP[0]) / WIDE
        ball(cv, px, VP[1] + dd - dd * 0.5 * up, r_, r_ * 0.72, STONE, 42320 + px, 0.2, 0.5, BANK[1])
    lay(cv, x * 0, [BANK[0]], (np.abs(foot - y) < 1.0) & (d > 14))
    # 풀. 앞으로 넘어온 끝이 들쭉날쭉하다
    jag = fbm(along * 3 + 500, x * 0, 1.4, 1, 42303, 2) - 0.5
    turf = (v > 0.76 + jag * 0.30) & (v <= 1.10 + jag * 0.20) & (d > 6)
    t = fbm(x + (y - foot) * 0.5, y, 2.2, 3.4, 42304, 2) - 0.5
    lay(cv, clean(np.clip(np.floor(1.0 + (v - 0.76) * 7 + t * 3.0), 0, 4), 1), TURF, turf)
    lay(cv, x * 0, [BANK[1]], (np.roll(turf, 1, 0)) & ~turf & m)
    r = rng(42310)
    for _ in range(64):
        a = int(r.integers(2, 150))
        px = a if r.random() < 0.5 else BW - 1 - a
        dd = abs(px - VP[0]) / WIDE
        py = VP[1] + dd - dd * 0.52 + float(r.uniform(0, 3))
        cv.px(px, round(py), WHITE if r.random() < 0.6 else STEEL[4])
    # 등불과 깃대 사이에 두어야 코끝과 꼬리가 가리지 않는다
    for px, kind in ((104, 0), (376, 1), (146, 1), (333, 0)):
        dd = abs(px - VP[0]) / WIDE
        one = Cv(28, 28)
        if dd > 40:
            peek(one, 14, 12, kind)
        else:
            lay(one, np.zeros((28, 28)), [INK], np.hypot(*(q - 12 for q in mesh(28, 28))) < 3.4)
            one.rect(11, 12, 3, 2, ROSE[2] if kind else ROCK[4]).px(12, 12, ROSE[2])
        paste_in(cv, one, px - 14, round(VP[1] + dd - dd * 0.22) - 12)


def racers(cv: Cv) -> None:
    """길 양옆으로 멀어지는 깃발 열두 장과 새끼줄. 가까울수록 크다"""
    for way in (-1, 1):
        spots = []
        for i, foot in enumerate((105.5, 108.5, 113, 120, 131, 149)):
            d = foot - VP[1]
            spots.append((VP[0] + way * edge(foot) * 0.93, foot, d))
        for i, (px, foot, d) in enumerate(spots):
            tall, r = d * 1.12, max(0.5, d * 0.030)
            line = LACQ[0] if d > 20 else DIRT[1]
            if i < 5:
                qx, qf, qd = spots[i + 1]
                a, b = (px, foot - d * 0.42), (qx, qf - qd * 0.42)
            else:
                a, b = (px, foot - d * 0.42), (px + way * 100, foot + 31 - (d + 31) * 0.42)
            mid = ((a[0] * 0.55 + b[0] * 0.45), (a[1] * 0.55 + b[1] * 0.45) + d * 0.04)
            if d > 18:
                braid(cv, curve([a, mid, b], 8), max(0.6, d * 0.022), line, 4, STRAWS)
            else:
                cv.line([(round(p), round(q)) for p, q in curve([a, mid, b], 6)], DIRT[2])
            one = like(cv)
            tube(one, [(px, foot - tall, r), (px, foot, r * 1.2)], CANE, 42350 + i, 0.2)
            over(cv, one, line)
            pennon(cv, px + r + 1, foot - tall + 1, max(5, round(d * 0.66)), max(3, d * 0.36), i * 1.7 + (way > 0), (((CRIMSON,), (OCHRE,), (INDIGO,), (OCHRE,), (CRIMSON,), FIVE)[(i + (way > 0) * (i < 5)) % 6]), max(0.4, d * 0.045), None if d < 26 or i == 5 else (OCHRE if (i + (way > 0)) % 2 == 0 else CRIMSON), line)


def castshade(cv: Cv, cx: float, foot: float, rx: float, ry: float) -> None:
    """해가 길 끝에 있어 그림자가 이쪽으로 길게 눕는다"""
    x, y = mesh(BW, BH)
    lean = (cx - VP[0]) / (foot - VP[1])
    t = (y - foot) / (ry * 2.0)
    d = np.hypot((x - cx - (y - foot) * lean) / rx, t - 0.5) + (fbm(x, y, 9, 2, 42390, 2) - 0.5) * 0.3
    lay(cv, x * 0, [DIRT[2]], clean((d < 0.95) + 0.0, 1) > 0)


def bg(ps: dict[str, Cv]) -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    hills(cv)
    fields(cv)
    farlife(cv)
    dust(cv)
    ground(cv)
    farbarn(cv)
    bank(cv)
    racers(cv)
    x, y = mesh(BW, BH)
    for name, px, foot, rx in (("lamp1", 72, 176, 9), ("lamp0", 406, 176, 9), ("drum", 28, 190, 20), ("barn", 448, 189, 24),("shoes", 30, 236, 22), ("cheese", 452, 236, 20)):
        castshade(cv, px, foot - 3, rx, 5)
        if name.startswith("lamp"):
            glow = np.hypot((x - px) / 30, (y - foot + 1) / 8) + (fbm(x, y, 12, 2.4, 42395, 2) - 0.5) * 0.8
            lay(cv, clean((glow < 0.5) + 0.0, 2), [PAPER[2], PAPER[3]], clean(((glow < 0.95) & (y > 160)) + 0.0, 2) > 0)
        standing(cv, ps[f"{ID}_{name}"], px, foot)
    for i, (px, foot, s) in enumerate(((66, 239, 5), (76, 240, 4), (414, 239, 5), (403, 240, 4), (3, 239, 6), (476, 239, 6))):
        tuft(cv, px, foot, s, 42400 + i, line=LEAF[0])
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
WAY = {(i, 9) for i in range(4, 17)} | {(i, 6) for i in range(4, 15)} | {(5, j) for j in range(6, 10)} | {(6, j) for j in range(6, 13)} | {(14, j) for j in range(5, 13)} | {(13, j) for j in range(6, 10)} | {(8, 12), (9, 12), (10, 12), (10, 11)}

# 밝은 몹, 어두운 몹, 누런 몹을 고루 세운다. (시트, 칸, 줄)
STAND_INS = (("mobs_trickfair", 0, 0), ("mobs_fortuneyard", 0, 0), ("mobs_roostyard", 0, 1), ("mobs_ballalley", 0, 0), ("mobs_ballalley", 0, 3), ("mobs_trickfair", 0, 1), ("mobs_fortuneyard", 0, 4))


def mob(k: int) -> Image.Image:
    """이 사냥터의 몹. 아직 그려지지 않았으면 다른 곳의 몹을 세워 본다"""
    if (OUT / f"mobs_{ID}.png").exists():
        return cell(f"mobs_{ID}.png", 0, k % 4, 48, 48)
    name, i, j = STAND_INS[k % len(STAND_INS)]
    return cell(f"{name}.png", i, j, 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리. 이 마당의 왕이 아직 없으면 다른 쥐를 세운다"""
    who = "dashrat" if (SHEETS / "boss_dashrat.json").exists() and (OUT / "boss_dashrat.png").exists() else "ratlord"
    box = json.loads((SHEETS / f"boss_{who}.json").read_text(encoding="utf-8"))
    return cell(f"boss_{who}.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king_: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(42500)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    way = {p for p in WAY if not solid(*p)}
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            else:
                if (i, j) in way:
                    near = [(i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j)]
                    code = sum(1 << k for k, p in enumerate(near) if p not in way and not solid(*p))
                    name = f"edge{code}" if code else f"path{r.integers(4)}"
                else:
                    name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    cv.im.alpha_composite(dark)
    things = [(ps[f"{ID}_{n}"].im, i, j) for n, i, j in (
        ("seat", 11, 3), ("barn", 5, 3), ("lamp0", 7, 3), ("flags", 15, 4), ("lamp1", 16, 7), ("drum", 4, 6), ("hurdle", 15, 9), ("shoes", 4, 9), ("cheese", 12, 9), ("hurdle", 8, 9), ("flags", 12, 10))]
    things.append((chest(False).im, 11, 7))
    folk = [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 6), (9, 7), (6, 6), (7, 8)))]
    folk += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (15, 10), (12, 7), (4, 8)))]
    walkers = {id(im) for im, _, _ in folk}
    things += folk
    boss, ox, oy = lord()
    if king_:
        things.append((boss, 11, 4))
    for im, i, j in sorted(things, key=lambda q: q[2]):
        px, py = i * T + 12, (j + 2) * T + 21
        if im is boss:
            shade_oval(cv, px, py, 60, 12)
            paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
            continue
        if id(im) in walkers:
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
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((1, 262, 150), (2, 254, 196), (5, 268, 230))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 길, 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 8), rng(42550)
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
PROP_SIZES = {"flags": (50, 74), "drum": (54, 58), "barn": (62, 62), "cheese": (52, 48), "shoes": (54, 46), "hurdle": (52, 38), "lamp0": (30, 60), "lamp1": (30, 60), "seat": SEAT}


def main() -> None:
    ts, ps = tiles(), props()
    back = bg(ps)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=EARTH)
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_seat.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(plain_field(ts).im, out / "field.png", 3)
        preview(wide_bg(back).im, out / "wide.png", 2)
        gather(out)
        grey = np.concatenate([np.array(ts[f"{ID}_floor{i}"].im.convert("L")) for i in range(6)])
        print(f"바닥 밝기 {grey.mean():.0f}, 표준편차 {grey.std():.1f}")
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
