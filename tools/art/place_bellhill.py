"""워낭 언덕(bellhill)의 타일, 소품, 전투 배경을 그린다. 볕이 늘어진 오후, 늙은 느티나무에 워낭이 가득 달린 풀 언덕이다.

실행: python3 tools/art/place_bellhill.py [미리보기 폴더]
- 출력: public/assets/의 tiles_bellhill·props_bellhill(png)와 bg_bellhill.png, tools/art/sheets/의 json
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
from place_dashlane import melt
from place_dunes import curve, scatter
from place_kitehill import clump
from place_lanternyard import like, paint
from place_mudflat import ball, standing, wide_bg
from place_pinepass import braid, over, pads, strewn
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, foliage, ink, lay, mesh, paste_in, rng, tube

STEEL, IVORY, NIGHT, BLUE, ROCK = PAL["steel"], PAL["ivory"], PAL["night"], PAL["blue"], PAL["rock"]
HAIR, DIRT, PAPER, BRASS, RED = PAL["hair"], PAL["dirt"], PAL["paper"], PAL["brass"], PAL["red"]
FIRE, FOX, LACQ, SKIN, ROSE = PAL["fire"], PAL["fox"], PAL["lacquer"], PAL["skin"], PAL["rose"]
TEAL, LEAF, GRASS, HEAL = PAL["teal"], PAL["leaf"], PAL["grass"], PAL["heal"]
GLOW, WHITE = PAL["glow"][0], "#ffffff"

ID = "bellhill"
SEAT = (160, 150)

# 어두운 색에서 밝은 색 순서
MEAD = GRASS[5]
BELL = [DIRT[0], BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
# 푸른 녹이 앉은 워낭과 무쇠 워낭
VERD = [LEAF[0], TEAL[0], TEAL[1], TEAL[1], TEAL[2], TEAL[3]]
IRON = [NIGHT[0], STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
WOOD = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
OLD = [HAIR[0], HAIR[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
BARK = [HAIR[0], ROCK[1], HAIR[2], ROCK[3], ROCK[4], PAPER[1]]
REDBARK = [LACQ[0], LACQ[1], SKIN[0], LACQ[3], SKIN[1], FOX[2]]
STONE = [HAIR[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5], PAPER[2]]
CROWN = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4], BRASS[2]]
PINE = [LEAF[0], TEAL[0], TEAL[0], TEAL[1], TEAL[2], HEAL[2]]
GOLD = [DIRT[0], DIRT[2], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
ROPE = [DIRT[0], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
SPRIG = (GRASS[2], LEAF[2], LEAF[3], LEAF[4])
# 눌려 마른 풀
PRESSED = [GRASS[3], DIRT[3], DIRT[4], PAPER[2], PAPER[3]]

Pt = tuple[float, float]


# ---------------------------------------------------------------- 붓

def bell(cv: Cv, cx: float, top: float, w: float, h: float, deg: float = 0.0, ramp: Sequence[str] = BELL, line: str = INK) -> None:
    """워낭. 어깨가 둥글고 아래가 벌어진 납작한 놋방울. (cx, top)은 고리 바로 아래, w는 절반 너비, deg만큼 아래가 오른쪽으로 흔들린다"""
    x, y = mesh(cv.w, cv.h)
    a = math.radians(deg)
    dx, dy = x - cx, y - top
    u, v = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
    t = v / h
    big = w >= 6
    # 방울추. 몸보다 먼저 그려 아래로 빠져나온 끝만 보인다
    k = max(1.2, w * 0.24)
    paint(cv, 3.4 - (u + v - h) / k, [ramp[0], ramp[1], ramp[2], ramp[4]], np.hypot(u + w * 0.12 * np.sign(deg), v - h - k * 0.55) < k, line)
    one = like(cv)
    one.oval(round(cx - 1.5), round(top) - 3, 4, 4, ramp[3]).px(round(cx - 0.5), round(top) - 2, line)
    over(cv, one, line)
    half = w * np.where(t < 0.34, 0.42 + 0.40 * np.sqrt(np.clip(1 - ((0.34 - t) / 0.34) ** 2, 0, 1)), 0.82 + 0.06 * (t - 0.34) / 0.66)
    half = np.where(t > 0.84, w, half)
    s = u / half
    m = (t >= 0) & (t <= 1.0) & (np.abs(s) <= 1)
    lev = 3.3 - s * 1.7 - t * 0.5 + np.clip(1 - np.abs(s + 0.42) / 0.24, 0, 1) * 1.7
    if big:
        lev = lev - ((np.abs(t - 0.36) < 0.5 / h) | (np.abs(t - 0.80) < 0.6 / h)) * 1.7 + (np.abs(t - 0.92) < 0.06) * 0.7
        # 이마의 돋을무늬
        d = np.abs(u) / (w * 0.30) + np.abs(t - 0.57) / 0.15
        lev = np.where(np.abs(d - 0.9) < 0.32, lev - 1.4, lev)
    paint(cv, lev, ramp, m, line)
    if big:
        # 비스듬히 올려다본 입
        lay(cv, x * 0, [ramp[0]], (np.abs(u) < w * 0.78) & (t > 0.955) & (t <= 1.0))


TINY = ["..k..", ".kHk.", "kHmdk", "kHmdk", "HHmmd", "kkkkk", "..m.."]


def tinybell(cv: Cv, x: int, y: int, ramp: Sequence[str] = BELL, small: bool = False, k: str = INK) -> None:
    """멀거나 작은 워낭. (x, y)는 매달린 자리"""
    rows = [".H.", "Hmd", "Hmd", ".k."] if small else TINY
    cv.grid(x - len(rows[0]) // 2, y, rows, {"k": k, "H": ramp[4], "m": ramp[3], "d": ramp[2]})


def cord(cv: Cv, pts: Sequence[Pt], c: str = PAPER[1], line: str | None = INK) -> None:
    """워낭을 매단 가는 끈"""
    one = like(cv)
    one.line([(round(a), round(b)) for a, b in pts], c)
    if line:
        over(cv, one, line)
        lay(cv, np.zeros((cv.h, cv.w)), [line], alpha(one.copy().outline()) & ~alpha(one) & alpha(cv))
    else:
        cv.paste(one, 0, 0)


def log(cv: Cv, pts: Sequence[tuple[float, float, float]], ramp: Sequence[str], seed: int, bark: float = 0.5, line: str = INK) -> None:
    one = like(cv)
    tube(one, list(pts), list(ramp), seed, bark)
    over(cv, one, line)


def hoof(cv: Cv, x: int, y: int, k: str = GRASS[3], lit: str = DIRT[4], small: bool = False) -> None:
    """소 발자국. 두 쪽으로 갈라진 발굽이 풀을 눌렀다"""
    rows = ["k.k", "k.k"] if small else ["..k..k..", ".kk..kk.", "kkk..kkk", "kkk..kkk", "kkk..kkk", ".kk..kk."]
    one = Cv(len(rows[0]), len(rows)).grid(0, 0, rows, {"k": k})
    a = alpha(one)
    for j in range(one.h):
        for i in range(one.w):
            if a[j, i]:
                cv.px(x + i, y + j, k)
                if j + 1 == one.h or not a[j + 1, i]:
                    cv.px(x + i, y + j + 1, lit)


def clover(cv: Cv, x: int, y: int, four: bool = False) -> None:
    """토끼풀 한 잎"""
    c = {"l": LEAF[4], "m": LEAF[3], "d": GRASS[2], "w": HEAL[2]}
    cv.grid(x, y, ["lm.lm", "mwdwm", ".ddd.", "lwdwm", "mm.mm"] if four else [".lm..", ".wm..", "lmdlm", "mw.wm", "..d.."], c)


def pompon(cv: Cv, x: int, y: int) -> None:
    """토끼풀 꽃"""
    cv.grid(x, y, [".wW.", "wWww", "rwwr", ".rr.", ".d..", ".d.."], {"w": IVORY[3], "W": WHITE, "r": ROSE[2], "d": GRASS[3]})


def waves(cv: Cv, x: int, y: int, ln: int, c: str, phase: int = 0) -> None:
    """글 대신 긋는 물결줄"""
    for i in range(ln):
        cv.px(x + i, y + (0, 1, 1, 0)[(i + phase) % 4], c)


def tangle(cv: Cv, cx: float, foot: float, rx: float, tall: float, seed: int, ramp: Sequence[str] = GOLD, line: str | None = INK) -> None:
    """수북이 담기거나 흩어진 여물"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 2.6, 1.5, seed, 2) - 0.5
    d = np.hypot((x - cx) / rx, (y - foot + tall * 0.34) / (tall * 0.66)) + (fbm(x, y, 1.6, 1.6, seed + 1, 1) - 0.5) * 0.44
    one = like(cv)
    lay(one, np.clip(np.floor(3.4 - (x - cx) / rx * 1.0 - (y - foot + tall * 0.5) / tall * 2.4 + n * 4.4), 0, len(ramp) - 1), list(ramp), (d < 1) & (y <= foot))
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


# 느티나무의 잎 덩이 (x, y, 반폭, 반높이, 밝기). 뿌리가 (0, 0)이고 위가 음수다
BACKLEAF = [(-46, -84, 26, 14, -0.30), (48, -86, 26, 14, -0.32), (0, -92, 34, 18, -0.28), (-24, -76, 20, 10, -0.36), (26, -74, 20, 10, -0.36)]
FORELEAF = [(-60, -80, 17, 12, -0.10), (62, -82, 16, 12, -0.18), (-40, -100, 24, 15, -0.05), (40, -102, 25, 15, -0.13), (0, -116, 30, 17, -0.03), (-54, -92, 13, 8, -0.04), (-16, -98, 20, 12, -0.05), (22, -93, 21, 12, -0.11), (56, -93, 13, 8, -0.14), (12, -108, 14, 8, -0.05), (-46, -82, 16, 9, -0.08), (48, -82, 16, 9, -0.16), (-4, -84, 14, 8, -0.12)]
LIMBS = (
    [(-1, -34, 7.0), (-9, -52, 6.0), (-24, -68, 4.4), (-44, -79, 2.6), (-60, -82, 1.2)],
    [(1, -30, 7.0), (10, -50, 6.0), (26, -67, 4.2), (46, -79, 2.6), (62, -84, 1.2)],
    [(-22, -66, 2.8), (-30, -84, 1.8), (-38, -96, 1.0)],
    [(22, -63, 2.8), (28, -84, 1.8), (38, -98, 1.0)],
)
ROOTS = ([(-7, -14, 6.0), (-17, -4, 3.8), (-31, 1, 1.4)], [(7, -14, 6.0), (18, -4, 3.8), (33, 1, 1.4)], [(-3, -10, 5.4), (-8, 3, 2.0)], [(4, -10, 5.4), (10, 3, 2.0)])


def zelkova(cv: Cv, cx: float, foot: float, s: float, seed: int, line: str = INK, crown: Sequence[str] = CROWN, bark: Sequence[str] = BARK) -> None:
    """늙은 느티나무. 굵은 줄기가 낮게 세 갈래로 벌어지고 잎이 옆으로 넓게 퍼졌다"""
    at = lambda pts: [(cx + a * s, foot + b * s, r * s) for a, b, r in pts]
    grow = lambda leafs: [(cx + a * s, foot + b * s, rx * s, ry * s, q) for a, b, rx, ry, q in leafs]
    back = like(cv)
    foliage(back, grow(BACKLEAF), list(crown), seed, 0.36, (3.0 * s ** 0.5, 2.4 * s ** 0.5), 0.40)
    over(cv, back, line)
    x, y = mesh(cv.w, cv.h)
    one = like(cv)
    # 가지는 줄기 속에서 갈라져 나온다. 줄기 위에 얹으면 잘린 통나무로 보인다
    for i, pts in enumerate((*reversed(LIMBS), *ROOTS)):
        part = like(cv)
        tube(part, smooth(at(pts), 5), list(bark[:5] if i < 2 else bark), seed + 10 + i, 1.0)
        over(one, part, bark[0])
    part = like(cv)
    m = tube(part, smooth(at([(0, -3, 15.0), (0, -8, 13.6), (0, -22, 10.4), (0, -38, 9.0), (-1, -52, 7.2), (-3, -68, 5.2), (3, -88, 3.4), (2, -106, 1.6)]), 5), list(bark), seed + 30, 0.9)
    # 세로로 길게 팬 골
    n = fbm(x + (y - foot) * 0.08, y, 1.7 * s ** 0.5, 13 * s, seed + 31, 2)
    lay(part, x * 0, [bark[1]], m & (n < 0.40))
    lay(part, x * 0, [bark[0]], m & (n < 0.31))
    over(one, part, bark[0])
    over(cv, one, line)
    if s > 0.8:
        # 오래된 옹이구멍
        cv.oval(round(cx + 1), round(foot - 32 * s), round(7 * s), round(9 * s), bark[0]).oval(round(cx + 2), round(foot - 30 * s), round(4 * s), round(6 * s), INK).line([(round(cx), round(foot - 30 * s)), (round(cx + 2), round(foot - 33 * s))], bark[4])
    fore = like(cv)
    foliage(fore, grow(FORELEAF), list(crown), seed + 40, 0.38, (3.0 * s ** 0.5, 2.4 * s ** 0.5), 0.42)
    over(cv, fore, line)


# ---------------------------------------------------------------- 타일

def blade(cv: Cv, x: int, y: int, k: int, lo: str, hi: str) -> None:
    """뜯어 먹힌 짧은 풀 한 포기"""
    cv.grid(x, y, (["h.h", "lhl"], [".h", "hl"], ["h..", "lhh"], ["h.", "lh"])[k % 4], {"l": lo, "h": hi})


def turf(var: int, plain: bool = False) -> Cv:
    """소가 짧게 뜯어 먹은 풀밭. 볕의 꿀빛은 바탕과 밝기가 같은 색으로만 섞는다"""
    cv = Cv(T, T).rect(0, 0, T, T, MEAD)
    # 이웃 타일로 넘어가는 얼룩은 바탕과 거의 같은 풀빛만 쓴다
    for x, y, i in strewn(41103, var, 6.2, 8, 3, 1.6):
        seam = x + 8 > T or y + 3 > T
        c = LEAF[4] if seam or i % 4 else PAPER[0]
        ln = 3 + i % 4
        for q in range(ln):
            cv.px((x + q) % T, (y + 1) % T, c)
        for q in range(1, ln - 1):
            cv.px((x + q) % T, y % T, c)
    # 마른 풀의 짚빛. 흙빛을 쓰면 풀 위에서 분홍으로 보인다
    for x, y, i in scatter(41105, var, 6.0, 7, 2, 5):
        c = (PAPER[0], PAPER[1], PAPER[0], DIRT[4])[i % 4]
        cv.rect(x, y + 1, 3 + i % 4, 1, c)
        if i % 4 != 1:
            cv.rect(x + 1, y, 1 + i % 3, 1, c)
    for x, y, i in scatter(41107, var, 7.4, 3, 2, 3):
        blade(cv, x, y, i, GRASS[4], LEAF[4])
    if not plain and var == 5:
        # 흰 꽃을 두면 칸마다 되풀이되는 점이 도드라진다. 뜯기고 남은 조금 긴 풀만 둔다
        blade(cv, 14, 8, 0, GRASS[4], BRASS[2])
    return cv


def extra(var: int) -> Cv:
    cv = turf(1 + var * 3, plain=True)
    if var == 0:
        # 토끼풀 한 무더기와 소 발자국 하나
        for x, y, four in ((2, 4, False), (7, 2, False), (4, 9, True), (10, 7, False), (9, 12, False), (1, 13, False)):
            clover(cv, x, y, four)
        pompon(cv, 6, 5)
        pompon(cv, 12, 1)
        hoof(cv, 15, 14)
        return cv
    # 바람에 떨어진 책장 한 장
    one = Cv(T, T)
    one.poly([(4, 7), (17, 4), (20, 15), (7, 19)], IVORY[3]).line([(4, 7), (17, 4)], WHITE).line([(20, 15), (7, 19)], IVORY[2]).line([(17, 4), (20, 15)], IVORY[2])
    for k in range(3):
        for i in range(10):
            one.px(7 + k + i, round(9 + k * 3 - i * 0.25) + (0, 1, 1, 0)[(i + k) % 4], NIGHT[3])
    one.poly([(16, 4), (18, 9), (13, 5)], PAPER[2]).line([(13, 5), (18, 9)], PAPER[0])
    a = alpha(one)
    lay(cv, np.zeros((T, T)), [GRASS[3]], np.roll(np.roll(a, 1, 0), 1, 1) & ~a)
    cv.paste(one, 0, 0)
    return cv


def lane(var: int, plain: bool = False) -> Cv:
    """소가 느릿느릿 다녀 다져진 길. 마른 짚이 밟혀 깔렸다"""
    cv = Cv(T, T).rect(0, 0, T, T, DIRT[4])
    # 타일을 넘어가는 결은 바탕과 거의 같은 색이라 줄이 서지 않고, 위아래 끝이 비지도 않는다
    for x, y, i in strewn(41203, var, 5.0, 8, 2, 1.5):
        for q in range(4 + i % 4):
            cv.px((x + q) % T, (y + 1) % T, PAPER[1])
            if 0 < q < 3 + i % 3:
                cv.px((x + q) % T, y % T, PAPER[1])
    for x, y, i in scatter(41207, var, 7.0, 6, 4, var % 3):
        for q in range(4 + i % 3):
            cv.px(x + q, y + (q // 2 if i % 2 else 3 - q // 2), PAPER[2])
    if not plain and var == 1:
        hoof(cv, 6, 14, DIRT[3], PAPER[2], True)
        hoof(cv, 13, 7, DIRT[3], PAPER[2], True)
    return cv


def lane_edge(mask: int) -> Cv:
    """길가의 풀. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽이 풀밭과 맞닿는다"""
    cv, g = lane(mask % 4, plain=True), turf(mask % 6, plain=True)
    x, y = mesh(T, T)
    near = np.full(x.shape, 99.0)
    for bit, d, along in ((1, y, x), (2, T - 1 - x, y), (4, T - 1 - y, x), (8, x, y)):
        if mask & bit:
            t = 2 * math.pi * along / T
            near = np.minimum(near, d - 3.6 - np.round(np.sin(t + bit) * 0.9 + np.sin(t * 3 + bit * 2) * 0.8))
    for bits, (cx, cy) in ((3, (16, 7)), (6, (16, 16)), (12, (7, 16)), (9, (7, 7))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 4.4 - np.hypot(x - cx, y - cy)), near)
    rest = near < 0
    cv.paste(Image.fromarray(np.where(rest[:, :, None], np.array(g.im), 0).astype(np.uint8), "RGBA"), 0, 0)
    pad = np.pad(rest, 1, mode="edge")
    at = lambda dx, dy: pad[1 + dy:1 + dy + T, 1 + dx:1 + dx + T]
    # 위와 왼쪽의 풀은 길에 그늘을 떨어뜨리고, 아래와 오른쪽의 풀은 끝이 볕을 받는다
    lay(cv, x * 0, [DIRT[2]], ~rest & (at(0, -1) | at(-1, 0)))
    lay(cv, x * 0, [GRASS[3]], rest & (~at(0, 1) | ~at(1, 0)))
    lay(cv, x * 0, [LEAF[4]], rest & (~at(0, -1) | ~at(-1, 0)) & ((x * 5 + y * 3) % 7 < 5))
    return cv


def wall_top(var: int) -> Cv:
    """이끼 앉은 볏짚 지붕을 위에서 본 것. 짚올이 엇갈려 누웠고 군데군데 이끼가 섞였다"""
    # 곧은 올을 세로로만 세우면 나무껍질로 보인다. 올마다 조금씩 눕히고 바탕을 묵은 짚빛으로 둔다
    cv = Cv(T, T).rect(0, 0, T, T, DIRT[0])
    for x, y, i in strewn(41301, var, 2.5, 5, 6, 1.0):
        # 타일 끝을 넘는 올은 모든 번호가 같으므로 바탕과 가까운 빛깔만 쓴다
        seam = x + 5 > T or y + 6 > T
        # 풀빛과 금빛이 몰리면 24px마다 꺾쇠가 보인다. 이끼는 안쪽에만 드물게 둔다
        c = (DIRT[1], ROCK[1], BRASS[0], DIRT[1], BRASS[0], ROCK[1], DIRT[1], HAIR[1], BRASS[0], GRASS[1])[i % (4 if seam else 10)]
        ln, way = 4 + i % 3, (1, -1, 0, 1, -1)[i % 5]
        for k in range(ln):
            cv.px((x + 2 + round(way * k * 0.4)) % T, (y + 5 - k) % T, c)
    return cv


def cobble(cv: Cv, cx: float, cy: float, rx: float, ry: float, tone: float = 0.0, moss: bool = False) -> None:
    """막쌓은 담의 돌 하나. 옆으로 넘친 부분은 반대쪽에 이어 그린다"""
    for j in range(math.floor(cy - ry - 1), math.ceil(cy + ry + 2)):
        for i in range(math.floor(cx - rx - 1), math.ceil(cx + rx + 2)):
            a, b = (i - cx) / rx, (j - cy) / ry
            if abs(a) ** 2.8 + abs(b) ** 2.8 < 1 and j < cv.h:
                lev = 2.9 + tone - a * 0.9 - b * 1.6
                if moss and b < -0.15 + 0.25 * math.sin(i * 1.7):
                    cv.px(i % T, j, (GRASS[2], GRASS[3], GRASS[4], GRASS[5])[int(np.clip(math.floor(1.0 - b * 2.2 - a * 0.6), 0, 3))])
                else:
                    cv.px(i % T, j, STONE[int(np.clip(math.floor(lev), 0, 5))])


EAVE = 8
# 번호마다 다른 안쪽 돌 (x, y, 반폭, 반높이, 밝기, 이끼). 타일 끝에 걸친 돌은 모든 번호가 같다
RIM = [(0, 29.5, 5.2, 3.6, 0.2, 0), (23, 36.8, 4.6, 3.6, -0.3, 1), (1, 43.4, 5.4, 3.4, 0.0, 0)]
CORE = (
    [(9.6, 29.0, 4.0, 3.4, -0.4, 0), (16.6, 29.6, 3.0, 3.8, 0.3, 1), (6.0, 36.6, 5.0, 3.2, 0.3, 0), (14.6, 37.0, 3.6, 3.4, -0.2, 0), (11.4, 43.6, 4.8, 3.4, 0.3, 1), (18.6, 43.8, 2.6, 2.8, -0.4, 0)],
    [(11.4, 28.8, 5.8, 3.4, 0.2, 1), (5.4, 36.4, 4.2, 3.4, -0.3, 0), (13.4, 37.2, 4.4, 4.0, 0.3, 0), (10.0, 44.4, 3.4, 2.6, -0.2, 0), (17.0, 44.0, 3.8, 3.0, 0.1, 0)],
    [(8.4, 29.6, 3.0, 4.0, 0.2, 0), (15.4, 29.0, 4.2, 3.4, -0.1, 0), (7.6, 37.4, 6.2, 3.8, 0.1, 1), (15.8, 36.8, 2.2, 3.0, -0.4, 0), (9.4, 44.2, 3.4, 2.6, 0.2, 0), (16.6, 43.6, 4.2, 3.2, 0.0, 0)],
)


def wall_column(var: int) -> tuple[Cv, Cv]:
    """외양간 벽 두 칸. 위는 짚 처마 아래의 널벽, 아래는 이끼 낀 돌담이다. 둘이 만나는 들보의 높이가 모든 번호에서 같다"""
    h = T * 2
    cv = Cv(T, h).rect(0, 0, T, 24, DIRT[2]).rect(0, 24, T, 24, HAIR[1])
    # 널벽. 널마다 이음매의 자리가 달라 사다리로 보이지 않는다
    r = rng(41400, var)
    for k, (b, tall) in enumerate(((EAVE, 5), (13, 5), (18, 4))):
        cv.rect(0, b, T, tall, (DIRT[2], DIRT[3], DIRT[2])[k]).rect(0, b, T, 1, (DIRT[3], DIRT[4], DIRT[3])[k]).rect(0, b + tall - 1, T, 1, DIRT[1])
        for _ in range(3):
            a, ln = int(r.integers(1, 14)), int(r.integers(4, 9))
            cv.rect(a, b + 1 + int(r.integers(1, max(2, tall - 2))), ln, 1, (DIRT[1], DIRT[2], DIRT[1])[k])
        at = ((7, 17, 4), (19, 5, 12), (11, 20, 6))[var][k]
        cv.rect(at, b, 1, tall, DIRT[0]).px(at + 2, b + 2, HAIR[1]).px(at - 2, b + 2, HAIR[1])
    # 들보
    cv.rect(0, 21, T, 3, DIRT[3]).rect(0, 21, T, 1, DIRT[5]).rect(0, 23, T, 1, DIRT[1]).rect(0, 24, T, 2, HAIR[0])
    cv.rect(int(r.integers(2, 8)), 22, 6, 1, DIRT[2]).rect(int(r.integers(12, 17)), 22, 5, 1, DIRT[4])
    for s in RIM + CORE[var]:
        cobble(cv, *s[:5], bool(s[5]))
    # 처마 그늘
    lay(cv, np.zeros((h, T)), [DIRT[1]], (mesh(T, h)[1] == EAVE) | (mesh(T, h)[1] == EAVE + 1))
    if var == 1:
        # 걸어 둔 코뚜레와 벽에 붙인 여물통
        one = like(cv)
        x, y = mesh(T, h)
        ring = np.hypot(x - 6.5, (y - 12.5) * 1.0)
        lay(one, (x + y < 19) + 0.0, [LACQ[3], FOX[2]], (np.abs(ring - 3.4) < 0.9))
        one.line([(6, 8), (6, 9)], PAPER[2]).line([(8, 16), (9, 19)], PAPER[2])
        over(cv, one, HAIR[0])
        one = like(cv)
        one.poly([(11, 15), (22, 15), (21, 22), (12, 22)], WOOD[3]).rect(11, 15, 12, 1, WOOD[5]).rect(12, 21, 10, 1, WOOD[1]).rect(12, 18, 9, 1, WOOD[2])
        over(cv, one, HAIR[0])
        one = like(cv)
        for a, b, c in ((12, 14, BRASS[2]), (13, 12, BRASS[3]), (15, 11, BRASS[2]), (16, 13, BRASS[3]), (18, 11, BRASS[3]), (19, 13, BRASS[2]), (21, 13, BRASS[1])):
            one.rect(a, b, 1, 15 - b, c)
        one.rect(12, 14, 10, 1, BRASS[2]).dots([(14, 13), (17, 12), (20, 13)], LEAF[3])
        over(cv, one, HAIR[0])
    elif var == 2:
        # 매달린 워낭 셋
        for a, b, w, tall, rp in ((5, 13, 3.0, 5.4, BELL), (12, 11, 4.0, 8.0, BELL), (19, 13, 3.0, 5.4, VERD)):
            cv.rect(a, EAVE - 1, 1, b - EAVE, PAPER[2])
            bell(cv, a, b, w, tall, 0, rp, HAIR[0])
    # 짚 처마. 타일 끝의 올은 모든 번호가 같다
    base = [6, 7, 7, 8, 7, 6, 7, 8, 8, 7, 8, 7, 6, 7, 8, 7, 7, 8, 7, 6, 7, 8, 7, 7]
    for i in range(T):
        n = base[i] + (0 if i < 3 or i > 20 else int(r.integers(-1, 2)))
        c = (GOLD[2], PAPER[1], GOLD[3], PAPER[0], GOLD[2], PAPER[2], DIRT[3])[(i * 5 + (var if 2 < i < 21 else 0)) % 7]
        cv.rect(i, 0, 1, n, c).px(i, n - 1, DIRT[1] if i % 3 else DIRT[2]).px(i, n, HAIR[0]).px(i, 0, DIRT[1] if i % 4 else DIRT[2])
        if i % 3 == 0:
            cv.rect(i, 2, 1, 3, DIRT[2])
    for a in ((4, 14), (9, 18), (6, 16))[var]:
        cv.rect(a, 1, 3, 2, GRASS[3]).px(a + 1, 1, GRASS[5]).px(a + 3, 2, GRASS[2])
    # 발치의 풀
    for i in range(T):
        top = 46 - (i * 5 % 7 < 2)
        cv.px(i, top - 1, GRASS[1]).rect(i, top, 1, h - top, GRASS[4] if i % 5 else LEAF[3])
    for a, b in (((3, 5), (13, 4), (19, 4)), ((7, 4), (16, 5)), ((4, 4), (10, 4), (17, 6)))[var]:
        for q in (-1, 0, 1):
            cv.line([(a + q, 46), (a + q * 2, 46 - b + abs(q))], (GRASS[4], LEAF[3], LEAF[4])[q + 1])
    if var == 2:
        pompon(cv, 9, 39)
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": turf(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": lane(i) for i in range(4)} | {f"edge{i}": lane_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

def trough() -> Cv:
    """통나무를 파낸 구유. 여물이 수북하고 콩과 토끼풀이 섞였다"""
    cv = Cv(56, 36)
    for a in (11, 43):
        log(cv, [(a, 24, 3.2), (a + (a > 20) * 2 - 1, 32, 3.4)], WOOD, 41500 + a, 0.6)
    tangle(cv, 27, 17, 21, 13, 41503)
    # 삐져나온 볏짚과 풀
    one = like(cv)
    for a, b, c, d, col in ((12, 11, 7, 5, BRASS[3]), (18, 8, 16, 2, BRASS[2]), (27, 7, 29, 1, BRASS[3]), (36, 8, 40, 3, BRASS[2]), (43, 11, 48, 7, BRASS[3])):
        one.line([(a, b), (c, d)], col)
    over(cv, one)
    for a, b in ((20, 6), (32, 5)):
        one = like(cv)
        clover(one, a, b)
        over(cv, one)
    x, y = mesh(cv.w, cv.h)
    # 통의 옆면
    top = 14 + 1.4 * np.sin((x - 4) / 46 * math.pi)
    low = 26 + 1.2 * np.sin((x - 4) / 46 * math.pi)
    ends = np.clip((y - top) / 13, 0, 1) * 2.4
    m = (y >= top) & (y <= low) & (x >= 3 + ends) & (x <= 51 - ends)
    n = fbm(x, y, 15, 1.5, 41510, 2) - 0.5
    paint(cv, 4.4 - (y - top) / 12 * 2.6 - np.clip((x - 36) / 16, 0, 1) * 0.9 + n * 2.6 + (y - top < 1.2) * 1.3, WOOD, m)
    # 도끼로 깎은 자국과 마구리의 나이테
    one = like(cv)
    one.oval(1, 13, 8, 13, DIRT[5]).oval(2, 15, 6, 9, DIRT[3]).oval(3, 17, 4, 5, DIRT[4]).px(4, 19, DIRT[2])
    over(cv, one)
    # 왼쪽에 매어 둔 고삐
    braid(cv, curve([(37, 15), (38, 20), (42, 24), (47, 21), (48, 15)], 6), 1.0, twist=4, ramp=ROPE)
    clump(cv, 4, 34, 4, 5, 41520, SPRIG)
    clump(cv, 49, 34, 5, 6, 41521, SPRIG)
    return ink(cv)


def plow() -> Cv:
    """비스듬히 세운 쟁기. 무쇠 보습이 갈다 만 흙에 박혔다"""
    cv = Cv(54, 54)
    x, y = mesh(cv.w, cv.h)
    # 갈다 만 흙덩이
    n = fbm(x, y, 4, 3, 41600, 2) - 0.5
    d = np.hypot((x - 17) / 16, (y - 51) / 9) + n * 0.6
    paint(cv, 2.8 - (x - 17) / 16 - (y - 47) / 5 + n * 3, [DIRT[0], DIRT[1], DIRT[2], DIRT[3]], (d < 1) & (y <= 51))
    # 성에. 소가 끄는 긴 채가 앞으로 뻗어 오른다
    log(cv, smooth([(33, 32, 2.6), (24, 25, 2.5), (14, 17, 2.3), (4, 12, 1.9)], 5), WOOD, 41601, 0.6)
    # 자부지와 술. 손잡이에서 보습까지 한 줄로 내려온다
    log(cv, smooth([(48, 7, 2.2), (44, 13, 2.5), (38, 24, 3.0), (30, 36, 3.4), (21, 45, 3.0)], 5), WOOD, 41602, 0.6)
    log(cv, [(40, 11, 1.7), (50, 15, 1.7)], WOOD, 41603, 0.4)
    # 한마루. 채와 몸을 세로로 잇는다
    log(cv, [(18, 17, 1.8), (27, 39, 2.0)], WOOD, 41604, 0.4)
    for pts in ([(15, 18), (22, 16)], [(29, 29), (36, 30)]):
        braid(cv, pts, 1.5, twist=4, ramp=ROPE)
    # 보습
    one = like(cv)
    one.poly([(28, 38), (24, 47), (10, 49), (19, 37)], STEEL[2]).poly([(28, 38), (19, 37), (10, 49), (21, 42)], STEEL[3]).line([(19, 37), (10, 49)], STEEL[4]).line([(24, 47), (10, 49)], STEEL[1]).line([(23, 40), (18, 45)], STEEL[4])
    over(cv, one)
    # 채 끝에 맨 줄과 작은 워낭
    braid(cv, curve([(6, 13), (5, 19), (8, 24)], 6), 0.9, twist=4, ramp=ROPE)
    bell(cv, 8, 27, 3.4, 6.4, -6)
    clump(cv, 40, 52, 5, 6, 41610, SPRIG)
    clump(cv, 3, 52, 3, 4, 41611, SPRIG)
    return ink(cv)


COVERS = ((BRASS[1], BRASS[2], BRASS[3]), (BLUE[1], BLUE[2], BLUE[3]), (LACQ[1], RED[1], RED[2]), (TEAL[0], TEAL[1], TEAL[2]), (DIRT[2], DIRT[4], DIRT[5]))


def tome(cv: Cv, x: int, y: int, w: int, h: int, c: Sequence[str], left: bool = False) -> None:
    """옆으로 누인 옛 책. 등을 붉은 실로 꿰맸고 옆면에 종이 켜가 보인다"""
    one = like(cv)
    one.rect(x, y, w, h, c[1]).rect(x, y, w, 1, c[2]).rect(x, y + h - 1, w, 1, c[0])
    a = x if left else x + 5
    one.rect(a, y + 1, w - 5, h - 2, IVORY[3])
    for k in range(2, h - 1, 2):
        one.rect(a, y + k, w - 5, 1, IVORY[2] if k % 4 else IVORY[1])
    spine = x + w - 3 if left else x + 2
    for k in range(1, h - 1, 2):
        one.px(spine, y + k, RED[3])
    over(cv, one)


def books() -> Cv:
    """솔가지 아래 쌓인 옛 책 더미. 한 권은 겉장을 보이게 기대섰다"""
    cv = Cv(46, 44)
    tome(cv, 13, 34, 29, 7, COVERS[1])
    tome(cv, 15, 28, 27, 6, COVERS[2], True)
    tome(cv, 12, 22, 28, 6, COVERS[4])
    tome(cv, 16, 17, 24, 5, COVERS[3], True)
    # 맨 위에 펼쳐 둔 책
    one = like(cv)
    one.poly([(15, 12), (28, 14), (28, 18), (14, 16)], IVORY[2]).poly([(15, 9), (22, 9), (28, 12), (28, 16), (22, 13), (14, 13)], IVORY[3])
    one.poly([(28, 12), (34, 8), (42, 9), (43, 13), (34, 12), (28, 16)], WHITE).line([(28, 12), (28, 17)], IVORY[1]).line([(14, 14), (22, 14), (28, 17), (34, 13), (43, 14)], BRASS[1])
    for i in range(6):
        one.px(17 + i, 11 + (i % 3 == 1) - (i < 2) * 0, NIGHT[3]).px(34 + i, 10 + (i % 3 == 1), NIGHT[3])
    over(cv, one)
    # 기대선 책. 겨자빛 겉장에 붉은 실 다섯 땀, 흰 제목 종이
    one = like(cv)
    quad = [(4, 21), (17, 17), (21, 38), (8, 41)]
    one.poly(quad, BRASS[2]).line([(4, 21), (17, 17)], BRASS[3]).line([(17, 17), (21, 38)], BRASS[1]).line([(8, 41), (21, 38)], BRASS[0]).line([(5, 21), (9, 40)], BRASS[3])
    for k in range(5):
        a, b = 15 + k * 0.75, 19 + k * 4.1
        one.line([(round(a), round(b)), (round(a) + 2, round(b) - 1)], RED[2])
    one.line([(15, 18), (18, 38)], RED[1])
    one.poly([(7, 23), (11, 22), (13, 33), (9, 34)], IVORY[3])
    for k in range(4):
        one.px(9 + k // 2, 24 + k * 2, NIGHT[1]).px(10 + k // 2, 25 + k * 2, NIGHT[1])
    over(cv, one)
    # 떨어져 얹힌 솔가지
    pads(cv, [(35, 7, 7, 4)], 41700, PINE, 3, 2.6)
    clump(cv, 40, 42, 4, 5, 41701, SPRIG)
    clump(cv, 4, 42, 3, 5, 41702, SPRIG)
    return ink(cv)


def hay() -> Cv:
    """낮잠 자기 좋은 짚가리. 누가 벗어 둔 밀짚모자가 걸렸다"""
    cv = Cv(56, 58)
    tangle(cv, 28, 56, 26, 9, 41800, GOLD[:5])
    x, y = mesh(cv.w, cv.h)
    # 볏단을 치마처럼 층층이 둘러 쌓았다. 지붕을 따로 얹으면 오두막으로 보인다
    for k, (top, low, a, b) in enumerate(((34, 54, 17, 23), (23, 43, 13, 21), (13, 31, 7, 17), (7, 20, 2, 11))):
        t = np.clip((y - top) / (low - top), 0, 1.3)
        half = a + (b - a) * np.clip(t, 0, 1) ** 0.7
        s = (x - 27) / half
        u = (x - 27) / (half / b)
        jag = (fbm(x + 9 * k, x * 0, 1.4, 9, 41810 + k, 1) - 0.5) * 7 + np.sqrt(np.clip(1 - s ** 2, 0, 1)) * 3
        n = fbm(u + 60, y, 1.4, 9, 41820 + k, 2) - 0.5
        paint(cv, 3.9 - s * 1.5 - np.clip(s - 0.5, 0, 1) * 1.4 - np.clip(t - 0.7, 0, 1) * 2.0 + n * 3.8, GOLD, (np.abs(s) <= 1) & (y >= top) & (y < low - 2 + jag))
    one = like(cv)
    for i, (a, b) in enumerate(((22, 3), (24, 1), (27, 2), (30, 1), (32, 4))):
        one.line([(27 + (i - 2) // 2, 9), (a, b)], GOLD[4 - i % 2], 2)
    one.rect(24, 8, 6, 2, DIRT[2]).rect(24, 8, 3, 1, PAPER[2])
    over(cv, one)
    # 모자
    one = like(cv)
    one.oval(30, 32, 21, 9, PAPER[2]).oval(31, 32, 18, 6, PAPER[3]).oval(35, 26, 11, 10, PAPER[2]).oval(36, 26, 7, 6, PAPER[3]).rect(35, 32, 11, 3, RED[1]).rect(35, 32, 6, 1, RED[2]).line([(33, 39), (45, 40), (50, 37)], PAPER[0])
    one.dots([(33, 35), (37, 37), (42, 38), (47, 36), (39, 28), (42, 30)], PAPER[0])
    over(cv, one)
    # 꽂아 둔 낫
    one = like(cv)
    for k in range(26):
        a = math.radians(200 + k * 5.4)
        px, py = 13 + math.cos(a) * 7, 34 + math.sin(a) * 6
        one.px(round(px), round(py), STEEL[4]).px(round(px), round(py) + 1, STEEL[2])
    over(cv, one)
    log(cv, [(6, 32, 1.4), (10, 46, 1.6)], WOOD, 41803, 0.3)
    clump(cv, 5, 56, 4, 6, 41804, SPRIG)
    clump(cv, 50, 56, 5, 6, 41805, SPRIG)
    return ink(cv)


def pine() -> Cv:
    """허리가 굽은 소나무. 언덕 아래로 가지를 길게 드리웠다"""
    cv = Cv(66, 78)
    pads(cv, [(44, 22, 13, 9), (24, 34, 10, 7)], 41900, PINE, bias=-1.0)
    for i, pts in enumerate(([(30, 73, 3.0), (17, 75, 1.4)], [(34, 73, 3.0), (47, 75, 1.4)], [(41, 43, 2.8), (52, 39, 2.0), (59, 40, 1.2)], [(33, 32, 2.6), (22, 34, 2.0), (12, 40, 1.2)], [(25, 21, 2.0), (38, 21, 1.6), (46, 20, 1.0)])):
        log(cv, pts, REDBARK[:5], 41901 + i, 1.0)
    one = like(cv)
    trunk = smooth([(32, 74, 6.2), (33, 64, 5.2), (39, 54, 4.7), (42, 45, 4.4), (37, 36, 4.0), (28, 28, 3.4), (24, 19, 2.6), (27, 10, 1.8)], 5)
    m = tube(one, trunk, REDBARK, 41910, 0.8)
    x, y = mesh(cv.w, cv.h)
    scale = (np.sin(x * 1.5 + np.floor(y / 4) * 2.2) > 0.72) | (np.round(y + np.sin(x * 0.9) * 1.2) % 5 == 0)
    lay(one, x * 0, [REDBARK[1]], m & scale & (y > 34) & (fbm(x, y, 3, 3, 41911, 1) > 0.34))
    over(cv, one)
    pads(cv, [(54, 43, 10, 8), (12, 44, 10, 8), (20, 36, 9, 6), (47, 24, 13, 9), (13, 25, 11, 8), (36, 15, 13, 9), (22, 13, 13, 9)], 41920, PINE)
    for a, b in ((13, 47), (52, 47)):
        tinybell(cv, a, b)
    ball(cv, 20, 73, 6, 4, STONE, 41930, 0.2)
    clump(cv, 44, 76, 6, 7, 41931, SPRIG)
    clump(cv, 12, 76, 4, 5, 41932, SPRIG)
    return ink(cv)


def yoke() -> Cv:
    """멍에와 짚신을 건 말뚝"""
    cv = Cv(44, 56)
    log(cv, [(22, 5, 2.8), (22, 52, 3.4)], OLD, 42000, 0.7)
    log(cv, [(7, 13, 1.8), (38, 12, 1.8)], OLD, 42001, 0.5)
    one = like(cv)
    one.oval(19, 1, 7, 5, ROCK[5]).oval(20, 2, 4, 2, ROCK[4])
    over(cv, one)
    # 멍에. 소의 목에 얹는 굽은 나무라 활처럼 휘었다
    # 끝이 바깥으로 들려야 둥근 바퀴로 보이지 않는다
    log(cv, smooth([(2, 27, 1.8), (6, 28, 2.4), (11, 22, 3.0), (17, 16, 3.5), (22, 15, 3.7), (27, 16, 3.5), (33, 22, 3.0), (37, 28, 2.4), (41, 27, 1.8)], 6), WOOD, 42002, 0.5)
    for a, b in ((12, 21), (32, 21)):
        braid(cv, [(a - 3, b - 1), (a + 3, b + 2)] if a < 20 else [(a - 3, b + 2), (a + 3, b - 1)], 1.3, twist=4, ramp=ROPE)
    # 늘어진 봇줄과 가운데의 워낭
    braid(cv, curve([(5, 30), (6, 40), (10, 44), (13, 38), (12, 26)], 6), 1.0, twist=4, ramp=ROPE)
    bell(cv, 22, 25, 5.0, 9.6)
    # 짚신 한 켤레
    for px, py in ((29, 34), (36, 37)):
        cord(cv, [(px + 3, 25 if px < 30 else 29), (px + 2, py + 2)], PAPER[1])
        one = like(cv)
        one.oval(px, py, 6, 13, PAPER[2]).oval(px + 1, py + 2, 4, 6, DIRT[1]).rect(px, py + 9, 6, 1, PAPER[0]).rect(px + 1, py + 11, 4, 1, PAPER[1]).rect(px, py + 3, 1, 7, PAPER[3]).px(px + 2, py + 8, RED[2]).px(px + 3, py + 8, RED[2])
        over(cv, one)
    ball(cv, 15, 51, 5, 3.6, STONE, 42010, 0.2)
    ball(cv, 28, 52, 4.4, 3, STONE, 42011, -0.2)
    clump(cv, 36, 54, 4, 5, 42012, SPRIG)
    clump(cv, 7, 54, 4, 6, 42013, SPRIG)
    return ink(cv)


def lamp(k: int) -> Cv:
    """처마 끝의 등과 그 밑에서 흔들리는 워낭"""
    cv = Cv(36, 60)
    s = 1 if k else -1
    log(cv, [(8, 12, 2.4), (8, 56, 2.8)], WOOD, 42100, 0.5)
    log(cv, [(6, 15, 1.9), (31, 14, 1.6)], WOOD, 42101, 0.4)
    log(cv, [(8, 26, 1.3), (16, 16, 1.3)], WOOD, 42102, 0.3)
    # 처마 한 자락
    x, y = mesh(cv.w, cv.h)
    u = (x - 17) / 17
    top, low = 3 + 5 * u * u, 11.5 - 1.0 * u * u + (fbm(x, x * 0, 1.3, 9, 42103, 1) - 0.5) * 5
    n = fbm(x - u * (y - 3) * 0.6, y, 1.4, 8, 42104, 2) - 0.5
    paint(cv, 3.6 - u * 0.9 - (y - top) * 0.20 + n * 3.4, GOLD, (np.abs(u) < 0.97) & (y >= top) & (y <= low))
    cv.rect(11, 4, 3, 2, GRASS[4]).rect(24, 6, 3, 1, GRASS[4])
    # 등
    cord(cv, [(23, 15), (23, 19)])
    one = like(cv)
    one.rect(19, 19, 9, 2, WOOD[2]).rect(19, 33, 9, 2, WOOD[2])
    over(cv, one)
    d = np.hypot((x - 23) / 6.6, (y - 26.5) / 7.2)
    paint(cv, 5.4 - d * (3.0 if k else 3.6), [FOX[1], FOX[2], FIRE[3], BRASS[3], FIRE[4], WHITE], (d < 1) & (y > 20) & (y < 33))
    for a in (19, 27):
        lay(cv, x * 0, [FOX[1]], (np.abs(x - a - (a - 23) * 0.35 * np.sqrt(np.clip(1 - ((y - 26.5) / 7) ** 2, 0, 1))) < 0.5) & (d < 1) & (y > 20) & (y < 33))
    cv.rect(18, 26, 11, 1, FOX[2])
    # 흔들리는 워낭
    cord(cv, [(23, 35), (23 + s, 39)])
    bell(cv, 23 + s, 41, 5.0, 9.4, s * 16)
    ball(cv, 7, 56, 5.4, 3.4, STONE, 42110, 0.2)
    clump(cv, 15, 58, 4, 5, 42111, SPRIG)
    ink(cv)
    # 딸랑이는 자국
    for j in range(3):
        cv.px((32 if k else 14) + s * (j == 1), 46 + j * 2, FIRE[4]).px((32 if k else 14) + s * (j == 1), 47 + j * 2, FIRE[4])
    return cv


# 느티나무에 매단 워낭 (x, 끈이 시작하는 높이, 워낭 높이, 절반 너비, 키, 기울기, 쇠). 왕이 가운데를 가리므로 큰 것은 양옆에 둔다
HUNG = ((57, 60, 76, 4.4, 8.4, -4, VERD), (103, 60, 78, 4.6, 8.6, 4, BELL), (41, 58, 70, 5.0, 9.4, 3, BELL), (118, 60, 71, 5.4, 10, -3, VERD), (12, 54, 68, 4.6, 8.8, -5, IRON), (149, 52, 67, 4.6, 8.8, 5, BELL), (26, 58, 80, 8.6, 16, 4, BELL), (134, 58, 81, 9.4, 17, -4, BELL), (70, 62, 70, 3.6, 6.6, 0, BELL), (91, 62, 69, 3.4, 6.4, 3, IRON))


def seat() -> Cv:
    """소가 날마다 눕는 풀자리와 늙은 느티나무. 큰 자리 옆에 고양이만 한 작은 자리가 하나 더 눌려 있다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 풀 언덕
    n = fbm(x, y, 9, 3, 42200, 3) - 0.5
    rise = 122 + ((x - 80) / 78) ** 2 * 15 + n * 5
    m = (y >= rise) & (y <= 147 - np.clip((np.abs(x - 80) - 60) / 18, 0, 1) ** 2 * 5) & (np.abs(x - 80) < 77)
    paint(cv, 3.8 - (y - rise) / 26 * 1.9 - (x - 80) / 90 + n * 3.0, [GRASS[3], GRASS[4], GRASS[4], GRASS[5], LEAF[4]], m)
    hill = cv.copy()
    for a, b, k in ((28, 125, 8), (54, 122, 7), (108, 122, 7), (134, 125, 8)):
        clump(cv, a, b, k, 11, 42210 + a, SPRIG)
    zelkova(cv, 80, 126, 0.98, 42220)
    # 납작하게 눌린 자리. 풀이 한 방향으로 돌아 누웠다
    for cx, cy, rx, ry, sd in ((82, 133, 55, 10.5, 1), (18, 137, 10, 4.4, 2)):
        nx, ny = (x - cx) / rx, (y - cy) / ry
        d, ang = np.hypot(nx, ny), np.arctan2(ny, nx)
        wob = d + (fbm(x, y, 5, 3, 42230 + sd, 2) - 0.5) * 0.16
        turn = fbm(ang * 9 + 40 + d * 5, d * 5 + 20, 1.1, 0.8, 42232 + sd, 2) - 0.5
        lay(cv, x * 0, [GRASS[2]], (wob < 1.10) & alpha(cv))
        lay(cv, np.clip(np.floor(2.3 + ny * 0.8 + turn * 2.4 - (wob > 0.86) * 0.9), 0, 4), PRESSED, wob < 1.0)
        # 자리를 따라 돌아 누운 풀잎
        r = rng(42236, sd)
        for i in range(round(rx * 1.5)):
            a, q = i * 2.399, math.sqrt(r.uniform(0.04, 0.96))
            c = (GRASS[4], PAPER[3], DIRT[3], PAPER[2], GRASS[5])[i % 5]
            for k in range(max(4, round(rx * 0.17))):
                th = a + k / (rx * q + 3)
                cv.px(round(cx + math.cos(th) * rx * q), round(cy + math.sin(th) * ry * q), c)
    # 자리 앞의 선 풀. 가운데는 왕이 앉으므로 낮다
    for a, b, k, ln in ((4, 147, 3, 7), (36, 147, 6, 7), (62, 148, 6, 5), (92, 148, 6, 5), (122, 147, 7, 8), (150, 146, 5, 9)):
        clump(cv, a, b, k, ln, 42240 + a, SPRIG)
    # 가지마다 매단 워낭
    for a, y0, b, bw, bh, deg, rp in HUNG:
        cord(cv, [(a, y0), (a, b - 3)], PAPER[2] if bw > 5 else PAPER[1])
        bell(cv, a, b, bw, bh, deg, rp)
    # 왕이 서면 아래에 매단 것은 가려지므로 잎 사이에도 알아볼 만한 크기로 단다
    for a, b, bw, bh, rp in ((21, 36, 4.0, 7.6, BELL), (47, 24, 4.6, 8.8, BELL), (81, 14, 4.2, 8.0, VERD), (113, 23, 4.6, 8.8, BELL), (139, 35, 4.0, 7.6, BELL)):
        bell(cv, a, b, bw, bh, 0, rp)
    for a, b, rp in ((33, 45, BELL), (64, 40, BELL), (96, 40, BELL), (126, 46, BELL), (65, 14, BELL), (98, 12, BELL)):
        one = like(cv)
        tinybell(one, a, b, rp)
        cv.paste(one, 0, 0)
    # 읽다 만 책 한 권
    one = like(cv)
    one.poly([(134, 136), (145, 134), (155, 137), (145, 141)], IVORY[3]).line([(134, 137), (145, 142), (155, 138)], BRASS[1]).line([(145, 134), (145, 141)], IVORY[1])
    for i in range(5):
        one.px(138 + i, 137 + i % 2, NIGHT[3]).px(147 + i, 137 + i % 2, NIGHT[3])
    over(cv, one)
    return melt(cv, hill, GRASS[3])


def props() -> dict[str, Cv]:
    out = {"trough": trough(), "plow": plow(), "books": books(), "hay": hay(), "pine": pine(), "yoke": yoke(), "lamp0": lamp(0), "lamp1": lamp(1), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

# 먼 산의 두 뿔 사이에 해가 걸린다
SUN = (134, 43)
OAK = (240, 103)


def sky(cv: Cv) -> None:
    """꿀빛으로 기운 하늘. 층이 느리게 눕는다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 110, 5, 43001, 3) - 0.5
    v = y + n * 22 + np.exp(-(((x - SUN[0]) / 130) ** 2)) * 14
    lay(cv, clean(np.where(y < 4, 0, sum((v > c).astype(float) for c in (22, 48))), 3), [FOX[3], BRASS[3], FIRE[4]], y < 120)
    d = np.hypot(x - SUN[0], (y - SUN[1]) * 1.05) + n * 12
    lay(cv, x * 0, [FIRE[4]], clean((d < 34) + 0.0, 2) > 0)
    lay(cv, x * 0, [GLOW], clean((d < 24) + 0.0, 2) > 0)
    lay(cv, x * 0, [WHITE], np.hypot(x - SUN[0], y - SUN[1]) < 13)


def clouds(cv: Cv) -> None:
    """느리게 흐르는 긴 구름. 아래가 살굿빛이다"""
    x, y = mesh(BW, BH)
    for i, (cx, cy, rx, ry) in enumerate(((58, 24, 54, 6), (104, 32, 40, 4), (196, 14, 46, 5), (318, 24, 60, 7), (372, 16, 38, 5), (300, 34, 34, 3.4), (424, 38, 44, 5))):
        n = fbm(x, y, 9, 4, 43020 + i, 2) - 0.5
        ny = (y - cy) / ry
        d = np.hypot((x - cx) / rx, np.where(ny > 0, ny * 1.8, ny)) + n * 0.7
        lay(cv, clean(np.clip(np.floor(1.9 - ny * 1.5 + n * 2.4), 0, 2), 2), [SKIN[3], GLOW, WHITE], clean(((d < 1) & (y > 3)) + 0.0, 2) > 0)


def cowback(cv: Cv) -> None:
    """누운 소처럼 보이는 완만한 먼 산. 왼쪽의 낮은 봉우리에 뿔 같은 바위 둘이 해를 받치고, 등은 느티나무 뒤로 길게 눕는다"""
    x, y = mesh(BW, BH)
    # 뒤로 물러선 옅은 산
    far = 70 + 9 * np.sin(x / 47 + 0.6) + (fbm(x, x * 0, 22, 1, 43101, 2) - 0.5) * 8
    lay(cv, clean((fbm(x + (y - far) * 0.7, y, 13, 18, 43102, 2) > 0.52) + 0.0, 3), [PAPER[2], DIRT[5]], y >= far)
    px, py = zip(*[(0, 96), (60, 92), (96, 86), (108, 74), (116, 64), (124, 59), (134, 58), (144, 59), (152, 64), (160, 66), (170, 58), (182, 46), (196, 40), (212, 42), (240, 50), (280, 52), (320, 47), (350, 41), (374, 40), (394, 46), (412, 58), (430, 72), (452, 82), (480, 88)])
    line = np.interp(np.arange(BW), px, py)
    k = np.hanning(17) / np.hanning(17).sum()
    line = (np.convolve(np.pad(line, 8, mode="edge"), k, "valid") + (fbm(x, x * 0, 14, 1, 43103, 2)[0] - 0.5) * 2.4)[None, :]
    body = y >= np.round(line)
    # 뿔 모양의 바위 봉우리
    for pts in ([(122, 62, 3.6), (114, 56, 3.2), (110, 47, 2.4), (113, 38, 1.6), (117, 34, 0.8)], [(146, 62, 3.6), (154, 56, 3.2), (158, 47, 2.4), (155, 38, 1.6), (151, 34, 0.8)]):
        one = like(cv)
        tube(one, smooth(pts, 6), [TEAL[2], TEAL[3]], 43105, 0.4)
        cv.paste(one, 0, 0)
    dep = y - line
    spur = np.sin((x + dep * 0.8) * 0.075 + fbm(x, y, 40, 50, 43106, 2) * 6) + (fbm(x + dep * 0.6, y, 10, 14, 43107, 2) - 0.5) * 1.5
    lev = np.where((spur > 0.30) | (dep < 1.6), 1, 0)
    lay(cv, clean(np.where(dep > 26 + (fbm(x, y, 30, 5, 43108, 2) - 0.5) * 14, 2, lev).astype(float), 3), [TEAL[2], TEAL[3], FIRE[4]], body)
    # 낮은 봉우리의 비탈. 늘어진 귀, 감은 눈, 내리뻗은 콧등으로 읽히되 산빛 두 가지로만 그린다
    head = np.hypot((x - 134) / np.interp(y, [58, 68, 88], [17, 18, 11]), (y - 72) / 17) < 1
    # 볕 받은 산등 둘과 골짜기 하나로 나눠 먼 산의 다른 비탈과 같은 결로 보이게 한다
    ridge = (fbm(x + (y - 58) * 0.35, y, 7, 15, 43109, 2) - 0.5) * 16
    lay(cv, clean(np.where((x + ridge < 128) | ((x + ridge > 133) & (x + ridge < 143)), 1.0, 0.0), 3), [TEAL[2], TEAL[3]], head)
    for s in (-1, 1):
        a, b = (x - 134) * s, y - 67
        lay(cv, x * 0, [TEAL[1] if s > 0 else TEAL[2]], np.hypot((a - 23) / 9.5, (b - (a - 23) * 0.35) / 3.4) < 1)
        cv.line([(134 + s * 5, 71), (134 + s * 7, 73), (134 + s * 10, 73), (134 + s * 12, 71)], TEAL[1])


def swell(cv: Cv, cx: float, top: float, rx: float, drop: float, seed: int, tones: Sequence[str], fan: float = 0.0, wide: float = 6.0) -> np.ndarray:
    """둥근 풀 언덕 하나. tones는 (볕 받은 마루, 이랑, 고랑, 그늘). fan이면 마루에서 고랑이 부챗살로 흘러내리고, 아니면 비탈을 가로질러 굽이친다"""
    x, y = mesh(BW, BH)
    u = (x - cx) / rx
    line = top + drop * u * u + (fbm(x, x * 0, 26, 1, seed, 2) - 0.5) * 3
    dep = y - line
    m = (np.abs(u) < 1.6) & (dep >= 0) & (y < 124)
    n = fbm(x, y, 18, 6, seed + 1, 2) - 0.5
    if fan:
        q = u * fan / (0.55 + dep / 34) + np.sin(dep / 9 + u * 2) * 0.55
    else:
        q = np.sqrt(np.maximum(dep, 0)) * 12 / wide + np.sin(x / 21 + seed) * 0.55
    row = np.sin(q * math.pi * 2 / 1.7)
    lev = np.where(row > 0.1, 1.0, 2.0)
    lev = np.where((u > 0.42 + n * 0.8) & (row < 0.1), 3.0, lev)
    lev = np.where(dep < 2.2 + n * 3 - u * 1.2, 0.0, lev)
    lay(cv, clean(lev, 2), list(tones), m)
    return m


def grove(cv: Cv, x0: float, foot: float, n: int, s: float, seed: int, ramp: Sequence[str] = (LEAF[0], TEAL[0], TEAL[1], TEAL[2])) -> None:
    """멀리 모여 선 솔숲"""
    r = rng(seed)
    blobs = [(x0 + i * s * 1.25 + r.uniform(-1, 1), foot - s * r.uniform(0.7, 1.3), s * r.uniform(0.8, 1.1), s * r.uniform(0.9, 1.3), r.uniform(-0.1, 0.1)) for i in range(n)]
    one = like(cv)
    for a, b, *_ in blobs:
        one.rect(round(a), round(b), 1, round(foot - b) + 1, LACQ[1])
    foliage(one, blobs, list(ramp), seed + 1, 0.4, (2.0, 1.8))
    cv.paste(one, 0, 0)


COTTAGE = {"l": BRASS[3], "t": PAPER[1], "m": PAPER[0], "d": DIRT[1], "w": PAPER[3], "a": DIRT[4], "k": LACQ[1], "b": DIRT[2]}


def cottage(cv: Cv, x: int, foot: int) -> None:
    cv.grid(x, foot - 9, ["....llll.....", "..lltttttm...", ".lttttttttmm.", "lttttttttttmm", ".ddddddddddd.", ".wwwkkwwkwwa.", ".wwwkkwwkwwa.", ".wwwkkwwwwwa.", ".bbbbbbbbbbb."], COTTAGE)


def fields(cv: Cv) -> None:
    """겹겹이 이어지는 둥근 언덕. 멀수록 노랗고 흐리다"""
    x, y = mesh(BW, BH)
    lay(cv, x * 0, [PAPER[2]], (y >= 84) & (y < 124))
    haze = (BRASS[3], PAPER[2], PAPER[1], GRASS[5])
    gold = (BRASS[3], BRASS[2], PAPER[1], GRASS[5])
    mid = (BRASS[3], LEAF[4], GRASS[5], LEAF[3])
    near = (LEAF[4], GRASS[5], LEAF[3], GRASS[3])
    swell(cv, 40, 80, 74, 16, 43201, gold, 0, 7)
    swell(cv, 190, 83, 80, 14, 43202, haze, 7)
    swell(cv, 326, 78, 66, 14, 43203, gold, 7)
    swell(cv, 448, 74, 78, 18, 43204, haze, 7)
    grove(cv, 160, 87, 6, 3.4, 43211)
    grove(cv, 312, 81, 5, 3.4, 43212)
    swell(cv, 112, 88, 84, 15, 43205, mid, 8)
    swell(cv, 372, 84, 84, 18, 43206, mid, 0, 7)
    for a, b in ((84, 92), (100, 91), (340, 90), (356, 88)):
        cottage(cv, a, b)
    grove(cv, 116, 94, 5, 4.0, 43213)
    grove(cv, 404, 92, 6, 4.4, 43214)
    swell(cv, 20, 90, 90, 14, 43207, near, 0, 7)
    swell(cv, 468, 92, 90, 14, 43208, near, 8)
    # 굴뚝 연기는 곧게 오르다 눕는다
    for a, b in ((84, 82), (350, 79)):
        for j, (dx, dy, q) in enumerate(((0, 0, 2), (0, -3, 2), (1, -6, 3), (2, -9, 3), (5, -11, 4), (9, -12, 4), (14, -13, 3))):
            cv.oval(a + dx, b + dy, q + (j > 3) * 2, max(2, q - 1), GLOW).px(a + dx, b + dy, WHITE)


def crest() -> np.ndarray:
    """앞 언덕의 마루. 느티나무 자리가 봉긋하다"""
    xs = np.arange(BW, dtype=float)
    return np.round(110 - 11 * np.exp(-(((xs - OAK[0]) / 88) ** 2)) + (fbm(xs, xs * 0, 34, 1, 43301, 2) - 0.5) * 3)


def track_at(t: float) -> Pt:
    """나무에서 마당으로 느리게 굽이치는 길"""
    return OAK[0] - 4 + 34 * math.sin(t * 5.0) * (0.35 + t), OAK[1] + 1 + t ** 1.25 * 44


def ground(cv: Cv) -> None:
    """짧게 뜯긴 풀 언덕. 낮은 해가 왼쪽에서 비스듬히 볕을 깐다"""
    x, y = mesh(BW, BH)
    top = crest()[None, :]
    land = y >= top
    d = np.maximum(y - 62, 1)
    u, v = (x - 240) / d * 100, 9000 / d
    n = fbm(u, v, 32, 5.0, 43311, 3) - 0.5
    fine = fbm(u + v * 0.5, v, 22, 1.5, 43312, 3) - 0.5
    ring = np.hypot((x - 240) / 198, (y - 178) / 60) + n * 0.42
    lay(cv, x * 0, [MEAD], land)
    out = land & (ring > 0.96)
    wave = np.sin(u * 0.030 - v * 0.40 + n * 7)
    lay(cv, x * 0, [LEAF[4]], clean((out & (wave + fine * 2.2 > 0.45)) + 0.0, 3) > 0)
    lay(cv, x * 0, [PAPER[1]], clean((out & (wave + fine * 2.4 > 1.35)) + 0.0, 2) > 0)
    lay(cv, x * 0, [LEAF[3]], clean((out & (wave + fine * 2.2 < -0.30)) + 0.0, 3) > 0)
    lay(cv, x * 0, [GRASS[3]], clean((out & (wave + fine * 2.4 < -1.0)) + 0.0, 2) > 0)
    # 마루의 볕
    lay(cv, x * 0, [BRASS[3]], land & (y < top + 1.5))
    lay(cv, x * 0, [LEAF[4]], land & (y >= top + 1.5) & (y < top + 5 + n * 9))
    # 가운데. 밝기가 비슷한 꿀빛 결만 옅게 눕힌다
    yard = clean((land & (ring <= 0.96)) + 0.0, 3) > 0
    lay(cv, x * 0, [MEAD], yard)
    # 얼룩은 크고 성기게 둔다. 잘고 긴 줄이 많으면 인물이 묻힌다
    slow = fbm(u, v, 46, 3.4, 43313, 2) - 0.5
    lay(cv, x * 0, [LEAF[4]], clean((yard & (slow + fine * 0.5 > 0.10)) + 0.0, 3) > 0)
    # 짚빛은 풀빛과 맞서 붉게 보인다. 드문드문만 둔다
    lay(cv, x * 0, [PAPER[0]], clean((yard & (slow * 0.7 + fine < -0.27)) + 0.0, 3) > 0)
    # 느티나무 그늘. 해 반대쪽으로 길게 눕는다
    shade = np.hypot((x - 286) / 84, (y - 110) / 8) + fine * 0.9
    lay(cv, (fine > 0.08) + 0.0, [GRASS[3], GRASS[4]], clean((land & (shade < 1)) + 0.0, 2) > 0)
    # 소가 다닌 길
    best = np.full(x.shape, 9.0)
    for i in range(60):
        px, py = track_at(i / 59)
        r = 4 + 12 * (i / 59)
        best = np.minimum(best, np.hypot((x - px) / r, (y - py) / (r * 0.36)))
    way = land & (best + fine * 1.5 < 1 - np.clip((y - 132) / 22, 0, 0.9))
    lay(cv, (fine > 0.02) + 0.0, [DIRT[4], PAPER[1]], clean(way + 0.0, 2) > 0)
    for i in range(3, 44, 4):
        px, py = track_at(i / 59)
        hoof(cv, round(px + (i % 8 < 4) * 4 - 3), round(py), DIRT[2], PAPER[2], True)
    # 풀포기
    r = rng(43320)
    for _ in range(620):
        px, py = int(r.integers(0, BW - 6)), int(r.integers(114, BH - 3))
        q, far = ring[py, px], (py - 104) / 136
        if q < 0.90 or not land[py, px]:
            continue
        ln = round(2 + far * 5)
        c = ((GRASS[3], LEAF[4]), (GRASS[4], BRASS[2]), (LEAF[2], LEAF[4]))[int(r.integers(3))]
        for k in (-1, 0, 1):
            cv.line([(px + k, py), (px + k * 2, py - ln + abs(k))], c[k == 0])
    for px, py in ((108, 226), (122, 230), (376, 228), (362, 234), (70, 150), (414, 148), (100, 158)):
        clover(cv, px, py)
        pompon(cv, px + 5, py - 4)


def napper(cv: Cv, x: int, foot: int, fur: Sequence[str], coat: Sequence[str], flip: bool) -> None:
    """나무 밑동에 기대앉아 조는 이웃. 밀짚모자를 눈까지 눌러썼다. 눕혀 두면 싸우다 쓰러진 사람으로 보인다"""
    one = Cv(18, 16).grid(1, 1, [
        "....hhh.........",
        "...hHHhh........",
        "...rrrrr........",
        ".hhHHHHhhh......",
        "...ffffww.......",
        "...fffwwww......",
        "..ccccfff.......",
        ".cCCcccc..pp....",
        ".cCccccccpPPp...",
        ".cCCcwwwpPp.pp..",
        ".ccCCccwPp..pPp.",
        ".bccccbpp....pp.",
        "..bbbbpppp...kkk",
    ], {"h": PAPER[1], "H": PAPER[3], "r": RED[2], "f": fur[0], "w": fur[1], "c": coat[1], "C": coat[2], "b": coat[0], "p": IVORY[2], "P": IVORY[3], "k": DIRT[1]})
    one.outline(HAIR[0])
    paste_in(cv, one.flip() if flip else one, x - 9, foot - 14)


def oak(cv: Cv) -> None:
    """언덕 꼭대기의 늙은 느티나무. 가지마다 워낭이 볕에 반짝인다"""
    cx, foot = OAK
    big = like(cv)
    # 더 키우면 잎이 하늘 끝에서 가로로 잘린다
    zelkova(big, cx, foot, 0.735, 43400, NIGHT[0])
    # 뿌리는 풀에 묻힌다
    for i, dx in enumerate((-26, -14, -5, 5, 14, 27)):
        for q in (-2, -1, 0, 1, 2):
            big.line([(cx + dx + q, foot + 4), (cx + dx + q * 2, foot - 3 - i % 2 * 2 + abs(q))], (GRASS[3], LEAF[3], LEAF[4])[(q + i) % 3])
    big.rect(0, foot + 4, BW, BH, None)
    # 위 두 줄은 하늘 한 빛깔로 둔다
    big.rect(0, 0, BW, 3, None)
    cv.paste(big, 0, 0)
    lay(cv, np.zeros((BH, BW)), [NIGHT[0]], alpha(big.copy().outline()) & ~alpha(big) & (mesh(BW, BH)[1] > 2) & (mesh(BW, BH)[1] < foot))
    r = rng(43410)
    for i, (dx, y0, ln) in enumerate(((-54, 45, 7), (-45, 48, 12), (-36, 48, 7), (-27, 50, 14), (-17, 49, 8), (17, 49, 9), (27, 49, 15), (36, 47, 8), (46, 47, 12), (55, 44, 7))):
        cv.line([(cx + dx, y0), (cx + dx, y0 + ln)], DIRT[1])
        if ln > 10:
            bell(cv, cx + dx, y0 + ln + 2, 4.2, 8.0, (-1) ** i * 5, BELL, NIGHT[0])
        else:
            tinybell(cv, cx + dx, y0 + ln, BELL if i % 3 else VERD, False, NIGHT[0])
    for _ in range(9):
        tinybell(cv, cx + int(r.integers(-50, 50)), int(r.integers(16, 38)), BELL, True, LEAF[0])
    for dx, dy, k in ((-28, 68, 0), (49, 62, 1)):
        a, b = cx + dx - 4, dy
        cv.dots([(a - 1, b), (a, b), (a + 1, b), (a, b - 1), (a, b + 1)], FIRE[4]).px(a, b, WHITE)


def drywall(cv: Cv) -> None:
    """왼쪽의 이끼 낀 돌담과 그 뒤의 굽은 소나무"""
    one = Cv(BW, BH)
    for i, pts in enumerate(([(34, 82, 5.0), (52, 72, 3.6), (68, 71, 2.0)], [(24, 52, 4.4), (46, 42, 3.0), (64, 44, 1.8)], [(20, 60, 4.0), (6, 54, 3.0), (-6, 54, 2.0)])):
        log(one, pts, REDBARK[:5], 43501 + i, 1.0, NIGHT[0])
    part = like(one)
    m = tube(part, smooth([(28, 170, 12), (30, 140, 10.6), (38, 112, 9.4), (38, 86, 8.4), (28, 64, 7.4), (20, 44, 6.2), (26, 22, 4.6), (34, 6, 3)], 6), REDBARK, 43510, 0.7)
    x, y = mesh(BW, BH)
    crack = (np.sin(x * 0.95 + np.floor((y + np.sin(x * 0.4) * 2) / 7) * 2.4) > 0.78) | (np.round(y + np.sin(x * 0.45) * 2.2) % 7 == 0)
    lay(part, x * 0, [REDBARK[0]], m & crack & (fbm(x, y, 5, 5, 43511, 1) > 0.30))
    over(one, part, NIGHT[0])
    pads(one, [(4, 24, 26, 14), (60, 22, 22, 12), (68, 75, 17, 10), (4, 58, 20, 12), (62, 48, 18, 11), (34, 14, 28, 9)], 43520, PINE, 6, 4.2, 0.0, NIGHT[0])
    one.rect(0, 0, BW, 4, None)
    cv.paste(one, 0, 0)
    # 돌담. 가까울수록 높고 돌이 굵다
    wall = Cv(BW, BH)
    reach = 96
    top = lambda px: 112 + 10 * (px / reach) ** 1.4
    foot = lambda px: 152 - 20 * (px / reach)
    for px in range(reach):
        wall.rect(px, round(top(px)) + 2, 1, round(foot(px) - top(px)) - 1, HAIR[0])
    r = rng(43530)
    for row in range(5):
        px = -4 - (row % 2) * 6
        while px < reach:
            s = 1.0 - max(px, 0) / reach * 0.45
            rx, t = r.uniform(5.6, 8.8) * s, (row + 0.5) / 5
            q = min(max(px + rx, 0), reach)
            cy = top(q) + (foot(q) - top(q)) * t
            ry = (foot(q) - top(q)) / 5 * 0.66
            if px + rx < reach:
                ball(wall, px + rx, cy + r.uniform(-0.8, 0.8), rx, ry, STONE, 43540 + row * 20 + int(px) % 17, r.uniform(-0.5, 0.6), 0.5, HAIR[0])
            px += rx * 1.86
    a = alpha(wall)
    head = np.where(a.any(0), a.argmax(0), 999)[None, :]
    n = fbm(x, y, 8, 4, 43560, 2)
    lay(wall, np.clip(np.floor(3.2 - (y - head) * 0.5), 0, 3), [GRASS[2], GRASS[3], GRASS[5], LEAF[4]], a & (y - head < (n - 0.36) * 17))
    lay(wall, x * 0, [GRASS[3]], a & (fbm(x, y, 7, 5, 43561, 2) > 0.66) & (n > 0.46))
    over(cv, wall, NIGHT[0])
    lay(cv, x * 0, [NIGHT[0]], alpha(wall.copy().outline()) & ~a)
    lay(cv, x * 0, [GRASS[3]], (np.abs(y - foot(np.minimum(x, reach)) - 3) < 2.6 + n * 2) & (x < reach + 8 * n) & ~a)
    for i in range(17):
        px = 3 + i * 6
        clump(cv, px, round(foot(min(px, reach))) + 4, 4, 5 + i % 3 * 2, 43570 + i, SPRIG)


def barn(cv: Cv) -> None:
    """오른쪽의 외양간. 짚 처마에 워낭이 줄지어 달리고 문 안은 어둑하다"""
    x, y = mesh(BW, BH)
    one = Cv(BW, BH)
    left = 398
    # 널벽
    m = (x >= left) & (y >= 66) & (y <= 134)
    n = fbm(x, y, 22, 1.8, 43601, 2) - 0.5
    plank = (y - 66) % 9
    lay(one, np.clip(np.floor(3.0 + n * 2.8 - (plank < 1) * 1.8 + ((plank >= 1) & (plank < 2)) * 0.9 - (y < 78) * 1.2), 0, 5), WOOD, m)
    for i, px in enumerate((421, 466, 436, 473, 414, 460)):
        one.rect(px, 66 + i * 9, 1, 9, WOOD[0])
    # 열린 문과 안쪽의 짚
    one.rect(430, 78, 34, 58, HAIR[0]).rect(432, 80, 30, 56, LACQ[0])
    tangle(one, 447, 135, 16, 22, 43610, [LACQ[0], DIRT[0], DIRT[1], DIRT[2], BRASS[1]], None)
    for a, b, c, d in ((428, 76, 38, 4), (428, 76, 4, 60), (462, 76, 4, 60)):
        one.rect(a, b, c, d, WOOD[3]).rect(a, b, c if c > 9 else 1, 1 if c > 9 else d, WOOD[5]).rect(a + (0 if c > 9 else c - 1), b + (d - 1 if c > 9 else 0), c if c > 9 else 1, 1 if c > 9 else d, WOOD[1])
    # 모서리 기둥
    log(one, [(left + 1, 60, 4), (left + 1, 138, 4.4)], WOOD, 43612, 0.7, NIGHT[0])
    over(cv, one, NIGHT[0])
    lay(cv, x * 0, [NIGHT[0]], alpha(one.copy().outline()) & ~alpha(one) & (y < 140))
    # 돌 기단
    base = Cv(BW, BH)
    base.rect(left - 4, 134, BW - left + 4, 15, HAIR[0])
    r = rng(43620)
    for row in range(2):
        px = left - 5 - row * 3.0
        while px < BW + 4:
            rx = r.uniform(5, 8)
            ball(base, px + rx, 138 + row * 7, rx, 4.4, STONE, 43630 + row * 30 + int(px) % 23, r.uniform(-0.4, 0.6), 0.5, HAIR[0])
            px += rx * 1.88
    lay(base, x * 0, [GRASS[3]], alpha(base) & (fbm(x, y, 7, 3, 43640, 2) > 0.62) & (y < 141))
    over(cv, base, NIGHT[0])
    # 초가지붕
    roof = Cv(BW, BH)
    u = (BW + 30 - x) / 128
    ridge = 22 + 44 * np.clip(u, 0, 1.2) ** 2.0
    low = 74 + 3 * u + (fbm(x, x * 0, 1.8, 9, 43650, 2) - 0.5) * 9
    rm = (y >= ridge) & (y <= low) & (u < 1.0)
    fan = x + (y - ridge) * 0.55 * u
    rn = fbm(fan, y, 2.0, 15, 43651, 2) - 0.5
    wide = fbm(x, y, 18, 9, 43652, 2) - 0.5
    layer = ((y - ridge) + wide * 10 + rn * 6) % 15
    lev = 4.0 - (1 - u) * 0.9 - (y - ridge) / 60 * 1.3 + rn * 3.6 - (layer < 1.8) * 1.4 + (layer > 11) * 0.5
    lay(roof, clean(np.clip(np.floor(lev), 0, 5), 1), GOLD, rm)
    lay(roof, clean(np.clip(np.floor(1.5 - rn * 3 - wide * 2), 0, 2), 1), [GRASS[3], GRASS[4], GRASS[5]], rm & (y - ridge < 5 + wide * 26))
    lay(roof, x * 0, [GOLD[1]], rm & (y > low - 1.4))
    over(cv, roof, NIGHT[0])
    lay(cv, x * 0, [NIGHT[0]], alpha(roof.copy().outline()) & ~alpha(roof))
    # 처마의 워낭. 크기와 높이를 흩어 줄이 서지 않게 한다
    for i, (a, b, w, h, rp) in enumerate(((392, 88, 4.6, 8.6, BELL), (408, 92, 5.6, 10.4, BELL), (421, 86, 4.0, 7.4, VERD), (447, 88, 6.4, 12, BELL), (472, 88, 5.0, 9.4, BELL))):
        cord(cv, [(a, 76), (a, b - 3)], PAPER[2], NIGHT[0])
        bell(cv, a, b, w, h, (-6, 5, 0, -4, 0)[i], rp, NIGHT[0])
    for i in range(10):
        px = left - 6 + i * 9
        clump(cv, px, 150 + i % 2, 4, 5 + i % 3 * 2, 43660 + i, SPRIG)


def castshade(cv: Cv, cx: float, foot: float, rx: float, ry: float) -> None:
    """낮은 해라 그림자가 오른쪽으로 길다"""
    x, y = mesh(BW, BH)
    d = np.hypot((x - cx - rx * 0.4) / (rx * 1.2), (y - foot) / ry) + (fbm(x, y, 9, 2, 43701, 2) - 0.5) * 0.3
    lay(cv, x * 0, [GRASS[3]], clean((d < 1) + 0.0, 1) > 0)


def warmth(cv: Cv, pts: Sequence[tuple[int, int, float]]) -> None:
    """등 아래 풀밭에 번진 불빛"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 13, 2.4, 43711, 3) - 0.5
    for gx, gy, r in pts:
        d = np.hypot((x - gx) / r, (y - gy) / (r * 0.30)) + n
        lay(cv, clean((d < 0.55) + 0.0, 2), [PAPER[1], PAPER[2]], clean((d < 1.0) + 0.0, 3) > 0)


def bg(ps: dict[str, Cv]) -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    clouds(cv)
    cowback(cv)
    fields(cv)
    ground(cv)
    oak(cv)
    napper(cv, 264, 109, (PAPER[1], IVORY[3]), (BLUE[1], BLUE[2], BLUE[3]), False)
    napper(cv, 215, 108, (FOX[2], IVORY[3]), (RED[0], RED[1], RED[2]), True)
    drywall(cv)
    barn(cv)
    warmth(cv, [(84, 176, 34), (398, 176, 34)])
    for name, px, foot in (("lamp0", 78, 176), ("lamp1", 398, 176), ("yoke", 26, 186), ("trough", 446, 178), ("books", 28, 236), ("plow", 450, 236)):
        one = ps[f"{ID}_{name}"]
        castshade(cv, px, foot - 1, one.w * 0.44, 4)
        standing(cv, one, px, foot)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
WAY = {(5, 6), (5, 7), (5, 8), (6, 8), (6, 9), (5, 9), (6, 6), (6, 7), (6, 10), (6, 11), (6, 12), (5, 10), (5, 11), (5, 12)} | {(i, j) for i in range(7, 15) for j in (6, 9)} | {(13, 7), (13, 8), (14, 7), (14, 8), (14, 10), (14, 11), (14, 12)}
# 이 마당의 몹이 아직 없을 때 세워 보는 앞 지역의 몹 (시트, 줄). 밝은 것, 어두운 것, 누런 것을 섞는다
STAND = (("trickfair", 0), ("fortuneyard", 1), ("yarnyard", 0), ("roostyard", 2), ("yutfield", 1), ("ballalley", 0), ("fortuneyard", 3))


def mob(k: int) -> Image.Image:
    if (OUT / f"mobs_{ID}.png").exists():
        return cell(f"mobs_{ID}.png", 0, k % 4, 48, 48)
    name, row = STAND[k % len(STAND)]
    return cell(f"mobs_{name}.png", 0, row, 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리. 이 마당의 왕이 아직 없으면 몸집이 비슷한 앞 지역의 왕을 세운다"""
    own = [n for n in ("deafox",) if (SHEETS / f"boss_{n}.json").exists() and (OUT / f"boss_{n}.png").exists()]
    who = own[0] if own else "lotpig"
    box = json.loads((SHEETS / f"boss_{who}.json").read_text(encoding="utf-8"))
    return cell(f"boss_{who}.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(43900)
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
        ("seat", 11, 3), ("yoke", 5, 3), ("lamp0", 7, 3), ("pine", 15, 5), ("lamp1", 16, 7), ("trough", 4, 6), ("books", 15, 9), ("hay", 3, 9), ("trough", 12, 9), ("plow", 8, 9), ("lamp1", 8, 5), ("hay", 12, 10))]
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
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((5, 262, 150), (4, 254, 196), (6, 268, 230))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 길, 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 8), rng(43950)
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
PROP_SIZES = {"trough": (56, 36), "plow": (54, 54), "books": (46, 44), "hay": (56, 58), "pine": (66, 78), "yoke": (44, 56), "lamp0": (36, 60), "lamp1": (36, 60), "seat": SEAT}


def main() -> None:
    ts, ps = tiles(), props()
    back = bg(ps)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=IVORY[0])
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
