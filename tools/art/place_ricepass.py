"""떡고개 마루(ricepass)의 타일, 소품, 전투 배경을 그린다. 눈 쌓인 밤의 고갯마루에 떡시루의 불빛만 따뜻하다.

실행: python3 tools/art/place_ricepass.py [미리보기 폴더]
- 출력: public/assets/의 tiles_ricepass·props_ricepass(png)와 bg_ricepass.png, tools/art/sheets/의 json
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
from place_dunes import drum_shape, scatter
from place_lanternyard import like, paint
from place_mudflat import ball, plankpoly, standing, wide_bg
from place_pinepass import braid, burst, over, pads, strewn
from place_snowfield import cap
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ink, lay, mesh, paste_in, rng, rock_field, tile_noise, tube

STEEL, IVORY, NIGHT, BLUE, ROCK = PAL["steel"], PAL["ivory"], PAL["night"], PAL["blue"], PAL["rock"]
HAIR, DIRT, PAPER, BRASS, RED = PAL["hair"], PAL["dirt"], PAL["paper"], PAL["brass"], PAL["red"]
FIRE, FOX, LACQ, SKIN, TEAL = PAL["fire"], PAL["fox"], PAL["lacquer"], PAL["skin"], PAL["teal"]
LEAF, ROSE, WATER = PAL["leaf"], PAL["rose"], PAL["water"]
GLOW, WHITE = PAL["glow"][0], "#ffffff"

ID = "ricepass"
SEAT = (160, 150)

# 어두운 색에서 밝은 색 순서
SNOW = [NIGHT[4], BLUE[4], STEEL[4], WHITE]
# 달빛에 푸른 눈밭과 달리 바위와 흙은 따뜻한 갈색으로 둔다. 휴대폰에서도 벽과 바닥이 갈린다
CRAG = [INK, HAIR[0], HAIR[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
SLOPE = [HAIR[0], HAIR[1], HAIR[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
NEEDLE = [NIGHT[0], LEAF[0], LEAF[0], TEAL[0], LEAF[2], TEAL[2]]
BARK = [HAIR[0], LACQ[0], LACQ[1], SKIN[0], SKIN[1], SKIN[2]]
WOOD = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
STRAW = [DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
CLAY = [LACQ[0], DIRT[0], SKIN[0], SKIN[1], DIRT[3], SKIN[2]]
POT = [HAIR[0], LACQ[0], LACQ[0], LACQ[1], SKIN[0], SKIN[1]]
STEAM = [SKIN[2], SKIN[3], GLOW, WHITE]
REDS, GOLD, BLUES, GREEN, WHITES = [RED[1], RED[2], RED[3]], [BRASS[1], BRASS[2], BRASS[3]], [BLUE[1], BLUE[2], BLUE[3]], [TEAL[0], TEAL[1], TEAL[2]], [IVORY[2], IVORY[3], WHITE]
FIVE = (REDS, BLUES, GOLD, WHITES, GREEN)

SOIL, FIELD = HAIR[3], NIGHT[4]

Pt = tuple[float, float]


# ---------------------------------------------------------------- 붓

def snowpads(cv: Cv, blobs: Sequence[tuple[float, float, float, float]], seed: int, thick: float = 0.62, line: str = INK, ln: float = 4, gap: float = 3.0, ramp: Sequence[str] = NEEDLE, snow: Sequence[str] = SNOW) -> None:
    """눈을 인 솔잎 층. blobs는 (가운데 x, 밑면 y, 반폭, 높이). 눈이 무거워 양 끝이 처지고 아래로 솔잎 끝이 삐져나온다"""
    x, y = mesh(cv.w, cv.h)
    for i, (cx, foot, rx, tall) in enumerate(blobs):
        one = like(cv)
        pads(one, [(cx, foot, rx, tall)], seed + i * 7, ramp, ln, gap, 0.2, None)
        a = alpha(one)
        q = np.clip((x - cx) / (rx * 0.94), -1, 1)
        # 양 끝이 얇아져야 두부를 얹은 것으로 보이지 않는다
        half = np.sqrt(np.clip(1 - np.abs(q) ** 2.4, 0, 1))
        n = fbm(x, x * 0, max(3.0, rx * 0.30), 1, seed + 40 + i, 2) - 0.5
        mid = foot - tall * 0.40 + np.abs(q) ** 3 * tall * 0.10
        up_ = mid - (tall * 0.66 + n * 3) * half
        dn = mid + (tall * (thick - 0.52) + n * tall * 0.9) * half
        m = (np.abs(q) < 1) & (y >= up_) & (y <= np.maximum(dn, up_ + 1.0))
        t = (y - up_) / np.maximum(dn - up_, 1)
        lev = 3.75 - t * 1.9 - (q + 0.1) * 0.9 + (fbm(x, y, 5, 3, seed + 60 + i, 2) - 0.5) * 1.6
        paint(one, lev, snow, m, None)
        # 눈 덩이 밑의 짙은 그늘
        under = np.roll(m, 1, 0) & ~m & a
        lay(one, x * 0, [ramp[0]], under)
        over(cv, one, line)


def fur_trunk(cv: Cv, pts: Sequence[tuple[float, float, float]], seed: int, line: str = INK, snow: bool = True, ramp: Sequence[str] = BARK, limbs: Sequence[Sequence[tuple[float, float, float]]] = ()) -> None:
    """거북 등처럼 갈라진 붉은 소나무 줄기. 바람 맞은 왼쪽 위에 눈이 붙는다"""
    one = like(cv)
    for i, limb in enumerate(limbs):
        tube(one, smooth(list(limb), 6), list(ramp), seed + 10 + i, 1.0)
    m = tube(one, smooth(list(pts), 8), list(ramp), seed, 0.8)
    x, y = mesh(cv.w, cv.h)
    big = max(p[2] for p in pts)
    if big > 3:
        # 껍질의 금. 세로로 긴 조각이 어긋난다
        n = fbm(x, y, 4, 4, seed + 3, 2) * 3
        row = np.floor((y + n) / 6)
        crack = (np.abs(((x + n + row * 2.7) / 5.0) % 1 - 0.5) < 0.10) | (((y + n) / 6) % 1 < 0.13)
        lay(one, x * 0, [ramp[0]], m & crack & (fbm(x, y, 6, 5, seed + 4, 2) > 0.36))
    a = alpha(one)
    if snow:
        top = a & ~np.roll(a, 1, 0)
        lay(one, x * 0, [STEEL[4]], top & (fbm(x, y, 7, 7, seed + 5, 2) > 0.40))
        lay(one, x * 0, [BLUE[4]], np.roll(top, 1, 0) & a & (fbm(x, y, 7, 7, seed + 5, 2) > 0.52))
    over(cv, one, line)


def drift(cv: Cv, cx: float, foot: float, rx: float, tall: float, seed: int, line: str | None = NIGHT[2]) -> None:
    """물건 발치에 쌓인 눈"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, x * 0, max(4, rx * 0.35), 1, seed, 2) - 0.5
    q = (x - cx) / rx
    up_ = foot - tall * np.sqrt(np.clip(1 - q**2, 0, 1)) * (1 + n * 1.1)
    paint(cv, 3.6 - (y - up_) / tall * 1.9 - q * 0.8, SNOW, (np.abs(q) < 1) & (y >= up_) & (y <= foot), line)


def flame(cv: Cv, cx: float, foot: float, half: float, tall: float, seed: int, line: str | None = FIRE[0]) -> None:
    """세 갈래로 솟는 아궁이 불"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 2.4, 3.4, seed, 2) - 0.5
    q = (x - cx) / half
    top = tall * (0.62 + 0.38 * np.cos(q * 5.2)) * np.sqrt(np.clip(1 - q**2, 0, 1))
    v = (foot - y) / np.maximum(top, 0.5)
    paint(cv, 4.9 - v * 2.8 - np.abs(q) * 1.6 + n * 2.0, [FIRE[1], FIRE[2], FIRE[3], FIRE[4], FIRE[4]], (np.abs(q) < 1) & (v >= 0) & (v <= 1), line)


def siru(cv: Cv, cx: float, foot: float, s: float, seed: int, line: str = INK, hearth: bool = True) -> float:
    """떡시루. 돌과 흙으로 쌓은 아궁이에 솥을 걸고 그 위에 입이 넓은 질그릇 시루를 얹었다. 돌려주는 값은 떡의 윗면"""
    x, y = mesh(cv.w, cv.h)
    base = foot
    if hearth:
        base = foot - 17 * s
        n = fbm(x, y, 5, 4, seed, 2) - 0.5
        m = np.abs((x - cx) / (21 * s)) ** 5 + np.abs((y - foot + 8 * s) / (9.6 * s)) ** 5 < 1
        paint(cv, 3.0 - (x - cx) / (21 * s) * 1.1 - (y - foot + 9 * s) / (9 * s) * 0.8 + n * 1.8, CLAY, m & (y <= foot), line)
        # 흙에 박은 돌. 가지런하면 벽돌로 보여 크기를 달리한다
        for dx, dy, r in ((-16, -5, 3.6), (-14, -12, 3.0), (15, -4, 3.8), (16, -11, 2.8)):
            ball(cv, cx + dx * s, foot + dy * s, r * s * 1.1, r * s * 0.86, CRAG[1:], seed + 5 + dx, 0.3, 0.6, HAIR[0])
        mouth = (np.hypot((x - cx) / (9 * s), (y - foot + 3 * s) / (9.5 * s)) < 1) & (y <= foot)
        paint(cv, x * 0, [LACQ[0]], mouth, line)
        paint(cv, 1.7 - np.hypot((x - cx) / (9 * s), (y - foot + 1) / (9 * s)) * 1.7, [LACQ[0], FIRE[0], FIRE[1]], mouth, None)
        flame(cv, cx, foot, 7.6 * s, 10.5 * s, seed + 9, None)
        for a, b in ((-6, 5), (5, -6)):
            one = like(cv)
            tube(one, [(cx + a * s, foot - 1, 1.3 * s), (cx + b * s, foot - 2.6 * s, 1.3 * s)], WOOD, seed + 12, 0.3)
            over(cv, one, LACQ[0])
        # 솥전
        one = like(cv)
        one.oval(round(cx - 17 * s), round(base - 3.4 * s), round(34 * s) + 1, round(7 * s), STEEL[0]).oval(round(cx - 17 * s), round(base - 3.4 * s), round(34 * s) + 1, round(5 * s), STEEL[2])
        over(cv, one, line)
        # 시룻번. 김이 새지 않게 둘러 붙인 흰 반죽
        one = like(cv)
        one.oval(round(cx - 13.4 * s), round(base - 4.4 * s), round(26.8 * s) + 1, round(6 * s), IVORY[2]).oval(round(cx - 13.4 * s), round(base - 4.8 * s), round(20 * s), round(4 * s), IVORY[3])
        over(cv, one, line)
    top = base - 21 * s
    drum_shape(cv, cx, top, base + 0.5 * s, 17.5 * s, 12.4 * s, POT, seed + 20, 0.5, ((0.30, 0.36, [LACQ[0], LACQ[1], SKIN[0]]), (0.36, 0.42, [SKIN[0], SKIN[1], SKIN[2]])), line)
    # 귀. 질그릇 손잡이
    for way in (-1, 1):
        ball(cv, cx + way * 17 * s, top + 8.5 * s, 2.8 * s, 2.2 * s, POT[1:], seed + 22, 0.4, 0.2, line)
    # 넓은 입과 켜켜이 앉힌 떡
    one = like(cv)
    one.oval(round(cx - 18.4 * s), round(top - 3.6 * s), round(36.8 * s) + 1, round(8.4 * s), SKIN[1]).oval(round(cx - 18.4 * s), round(top - 4.2 * s), round(30 * s), round(6 * s), SKIN[2])
    over(cv, one, line)
    q = (x - cx) / (14.6 * s)
    bow = np.sqrt(np.clip(1 - q**2, 0, 1)) * 3.2 * s
    v = top + bow - y
    # 켜마다 흰 떡 두 줄에 팥 한 줄. 작은 시루에서도 줄이 끊기지 않게 픽셀로 센다
    white, tall = (2, 9) if s > 0.8 else (2, 6)
    cake = (np.abs(q) < 1) & (v >= 0) & (y >= top - tall - bow * 0.9)
    side = cake & (v < tall)
    one = like(cv)
    lay(one, np.clip(np.floor(1.9 - q * 1.5), 0, 2), [IVORY[1], IVORY[2], IVORY[3]], cake)
    lay(one, np.where(q > 0.3, 0.0, 1.0), [RED[0], ROSE[0]], side & (np.floor(v) % (white + 1) == white))
    # 윗면. 고물을 드문드문 뿌린 흰 떡
    face = cake & ~side
    lay(one, x * 0, [WHITE], face)
    lay(one, x * 0, [ROSE[0]], face & (fbm(x, y, 1.5, 1.2, seed + 30, 1) > 0.72))
    over(cv, one, line)
    # 떡 앞을 감싼 시루의 전
    qr = (x - cx) / (18.4 * s)
    lip = top + np.sqrt(np.clip(1 - qr**2, 0, 1)) * 4.4 * s - 0.5
    paint(cv, 2.6 - qr * 1.4 - (y > lip + 1.4 * s) * 1.0, [LACQ[1], SKIN[0], SKIN[1], SKIN[2]], (np.abs(qr) <= 1) & (y > lip - 1) & (y <= lip + 2.6 * s), line)
    return top - tall - 1


def steam(cv: Cv, x0: float, y0: float, tall: float, seed: int, lean: float = 0.25, big: float = 1.0, ramp: Sequence[str] = STEAM) -> None:
    """떡에서 오르는 김 한 가닥. 덩이로 뭉치면 크림으로 보이므로 가늘게 굽이치다 끝이 끊어진다"""
    ph = seed * 1.7
    n = round(tall * 3)
    for k in range(n):
        t = k / n
        # 끝에서는 두어 번 끊긴다
        if 0.80 < t < 0.86:
            continue
        a = x0 + math.sin(t * tall * 0.36 + ph) * (0.8 + 2.2 * t) * big + lean * tall * t * t
        half = (0.7 + 1.5 * math.sin(math.pi * min(1, t * 0.92 + 0.10))) * big
        lo, hi = round(a - half), round(a + half)
        yy = round(y0 - tall * t)
        for px in range(lo, hi + 1):
            q = (px - lo) / max(1, hi - lo)
            c = 1 if px == hi and hi > lo + 1 else 3 if q < 0.45 and t < 0.72 else 2
            cv.px(px, yy, ramp[c if t < 0.9 else min(c, 2)])


def rag(cv: Cv, x: float, y: float, ln: float, w: float, cols: Sequence[str], way: float, seed: int, line: str = INK) -> None:
    """매어 놓은 헝겊 한 가닥. 끝이 바람에 들린다"""
    one = like(cv)
    r = rng(seed)
    ph = float(r.uniform(0, 3))
    for k in range(round(ln * 2) + 1):
        t = k / (ln * 2)
        a, b = x + way * t * t * ln * 0.7 + math.sin(t * 5 + ph) * 0.8, y + ln * t * (1 - abs(way) * 0.25 * t)
        ww = max(2, round(w * (0.75 + 0.35 * t)))
        for q in range(ww):
            one.px(round(a) + q, round(b), cols[2] if q == 0 else cols[0] if q == ww - 1 and ww > 2 else cols[1])
    over(cv, one, line)


def lantern(cv: Cv, cx: float, cy: float, rx: float, ry: float, k: int = 0, line: str = INK, ramp: Sequence[str] = (FOX[1], FIRE[2], FIRE[3], FIRE[4], WHITE)) -> None:
    """솔가지에 건 종이등. 위가 넓은 감 모양이고 갓과 술이 달렸다"""
    x, y = mesh(cv.w, cv.h)
    sy = (y - cy) / ry
    wide = rx * (1.0 - 0.14 * sy - 0.30 * np.clip(np.abs(sy) - 0.45, 0, 1) ** 1.3)
    sx = (x - cx) / wide
    m = (np.abs(sx) < 1) & (np.abs(sy) < 1)
    g = 1 - np.hypot(sx * 0.95, sy * 0.80 - 0.18)
    lev = 0.6 + g * (5.0 if k else 4.2)
    if rx >= 5:
        a = np.arcsin(np.clip(sx, -1, 1)) / math.pi * 5
        lev = lev - (np.abs(a - np.round(a)) < 0.12) * 1.0
    paint(cv, lev, ramp, m, line)
    one = like(cv)
    w, t, b = round(rx * 0.9), round(cy - ry), round(cy + ry)
    one.poly([(round(cx) - w - 2, t + 1), (round(cx) + w + 2, t + 1), (round(cx) + 2, t - 3), (round(cx) - 2, t - 3)], LACQ[1]).line([(round(cx) - w - 1, t), (round(cx), t - 3)], LACQ[3])
    one.rect(round(cx - rx * 0.6), b, round(rx * 1.2) + 1, 2, LACQ[1]).rect(round(cx - rx * 0.6), b, round(rx * 0.7), 1, BRASS[2])
    over(cv, one, line)


# ---------------------------------------------------------------- 타일


def streaks(cv: Cv, seed: int, var: int, c: str, many: int, shared: Sequence[tuple[int, int, int]] = ()) -> None:
    """가로로 누운 납작한 얼룩. 안쪽 것은 번호마다 자리가 다르다. shared는 타일을 넘는 (x, y, 길이)로 모든 번호가 같다. 없으면 타일 사이가 비어 줄이 선다"""
    for x, y, ln in [*shared, *((x, y, (4, 6, 9, 13)[i % 4]) for x, y, i in scatter(seed, var, 6.8, 13, 3, many, 1.9))]:
        for j, (a, b) in enumerate(((2, 1 + ln % 3), (0, 0), (1 + ln % 2, 2))):
            for k in range(a, ln - b):
                cv.px((x + k) % T, (y + j) % T, c)


def snow(var: int, plain: bool = False) -> Cv:
    """사람이 밟아 다져진 얇은 눈. 푸른 잿빛 두 빛깔은 밝기가 같아 조용하다"""
    cv = Cv(T, T).rect(0, 0, T, T, FIELD)
    streaks(cv, 41001, var, STEEL[2], 5 + var % 3, ((19, 4, 8), (20, 14, 9), (8, 22, 7)))
    if plain:
        return cv
    if var == 1:
        # 달빛이 맺힌 얇은 턱
        cv.rect(8, 15, 5, 1, STEEL[3]).rect(6, 16, 4, 1, STEEL[3])
    elif var == 3:
        cv.rect(14, 6, 4, 1, STEEL[3])
    elif var == 5:
        # 눈이 닳아 드러난 흙
        cv.grid(7, 10, ["..aaa....", "aaaaaa...", "..aaaaaa."], {"a": IVORY[0]})
    return cv


PAW = [
    "......aa...aa......",
    ".....aaaa.aaaa.....",
    ".....aaaa.aaaa.....",
    ".aa..aaaa.aaaa..aa.",
    "aaaa.aaaa.aaaa.aaaa",
    "aaaa..aa...aa..aaaa",
    "aaaa...........aaaa",
    ".aa....aaaaa....aa.",
    ".....aaaaaaaaa.....",
    "....aaaaaaaaaaa....",
    "...aaaaaaaaaaaaa...",
    "...aaaaaaaaaaaaa...",
    "...aaaaaaaaaaaaa...",
    "....aaaa...aaaa....",
]


def extra(var: int) -> Cv:
    cv = snow(var * 3, plain=True)
    if var == 0:
        # 커다란 호랑이 발자국 하나. 눈이 눌려 오른쪽 아래 턱이 달빛을 받는다
        cv.grid(3, 6, PAW, {"a": STEEL[3]}).grid(2, 5, PAW, {"a": NIGHT[3]})
        for j, row in enumerate(PAW):
            for i, ch in enumerate(row):
                if ch == "a" and (j == 0 or PAW[j - 1][i] != "a"):
                    cv.px(2 + i, 5 + j, NIGHT[2])
        return cv
    # 떨어진 떡 한 점과 팥고물
    cv.grid(5, 7, ["..kkkkkkk...", ".kwwwwwwik..", "kwwwwwwiiik.", "krRrrRrriik.", "kwwwwwwirik.", "krrRrrRrik..", ".kkkkkkkk..."], {"k": HAIR[1], "w": WHITE, "i": IVORY[2], "r": RED[0], "R": ROSE[0]})
    cv.dots([(4, 15), (8, 16), (11, 15), (15, 16), (18, 13), (17, 9), (13, 18), (19, 17), (3, 11), (7, 19)], RED[0])
    cv.dots([(5, 15), (9, 16), (12, 15), (16, 16), (19, 13), (14, 18)], ROSE[0])
    return cv


def lane(var: int, plain: bool = False) -> Cv:
    """눈이 치워져 드러난 고갯길의 흙"""
    cv = Cv(T, T).rect(0, 0, T, T, SOIL)
    streaks(cv, 41104, var, ROCK[4], 3, ((20, 9, 7),))
    streaks(cv, 41106, var, ROCK[3], 2, ((9, 22, 6),))
    if plain:
        return cv
    if var == 1:
        # 밟히고 남은 눈
        cv.grid(6, 6, ["..aaaa...", "aaaaaaaa.", "...aaa..."], {"a": STEEL[2]})
    elif var == 3:
        cv.grid(13, 14, [".lm.", "lmmd", ".dd."], {"l": IVORY[2], "m": ROCK[4], "d": HAIR[2]})
    return cv


def lane_edge(mask: int) -> Cv:
    """길가로 밀어 놓은 눈이 도톰한 턱을 이룬다. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽이 눈밭과 맞닿는다"""
    cv, g = lane(mask % 4, plain=True), snow(mask % 6, plain=True)
    x, y = mesh(T, T)
    wob = 4.6 + (tile_noise(4, 41201, mask) - 0.5) * 4.4
    near = np.full(x.shape, 99.0)
    for bit, d in ((1, y), (2, T - 1 - x), (4, T - 1 - y), (8, x)):
        if mask & bit:
            near = np.minimum(near, d)
    for bits, (cx, cy) in ((3, (15, 8)), (6, (15, 15)), (12, (8, 15)), (9, (8, 8))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 9 - np.hypot(x - cx, y - cy)), near)
    bank = clean((near < wob).astype(float), 2) > 0
    arr = np.where(bank[:, :, None], np.array(g.im), np.array(cv.im)).astype(np.uint8)
    cv.im = Image.fromarray(arr, "RGBA")
    pad = np.pad(bank, 3, mode="edge")
    at = lambda dx, dy: pad[3 + dy:3 + dy + T, 3 + dx:3 + dx + T]
    rim1 = bank & ~(at(0, 1) & at(1, 0) & at(-1, 0) & at(0, -1))
    rim2 = bank & ~rim1 & ~(at(0, 2) & at(2, 0) & at(-2, 0) & at(0, -2))
    # 달이 왼쪽 위에 있어 길의 오른쪽과 아래 턱이 밝고, 위와 왼쪽 턱은 길에 그늘을 떨어뜨린다
    lay(cv, x * 0, [STEEL[3]], rim2 & (fbm(x, y, 4, 3, 41210 + mask, 2) > 0.40))
    lay(cv, x * 0, [STEEL[4]], rim1)
    lay(cv, x * 0, [HAIR[2]], ~bank & (at(0, -1) | at(-1, 0)))
    lay(cv, x * 0, [ROCK[3]], ~bank & at(0, -2) & ~at(0, -1))
    return cv


def wall_top(var: int) -> Cv:
    """위에서 내려다본 솔숲. 나무마다 가지가 바퀴살로 벌어지고 가지 위에만 눈이 얹혔다"""
    cv = Cv(T, T).rect(0, 0, T, T, NIGHT[1])
    for x, y, i in sorted(strewn(41311, var, 7.6, 16, 13, 1.15), key=lambda q: (q[1], q[0])):
        rad = 6.0 + i % 3 * 0.8
        put_ = lambda a, s, c: cv.px(round(x + 8 + math.cos(a) * s) % T, round(y + 6.5 + math.sin(a) * s * 0.82) % T, c)
        # 나무 밑의 그늘. 둥근 덩이로 칠하면 자갈로 보이므로 테를 두르지 않는다
        for deg in range(0, 360, 6):
            for s in np.arange(0, rad + (deg // 6 % 3 == 0) * 1.0, 0.6):
                put_(math.radians(deg), s, LEAF[0])
        n = 7 + i % 2
        for k in range(n):
            a = (k + (i % 5) / 5) / n * 2 * math.pi
            ln = rad * (0.82 + 0.26 * ((k * 5 + i) % 4) / 3)
            for s in np.arange(1.2, ln, 0.5):
                put_(a, s, NIGHT[1] if s < ln * 0.4 else WATER[0])
    # 가지에 얹힌 눈. 나무에 맞춰 칠하면 24px마다 같은 무늬가 서므로 번호마다 다른 자리에 흩는다
    for x, y, i in scatter(41320, var, 4.6, 6, 4, 15, 1.3):
        cv.grid(x, y, ((".aaa..", "aaaaa.", "..aa.."), ("aaa...", ".aaaa.", "......"), (".aa...", "aaaa..", ".aa..."))[i % 3], {"a": NIGHT[2]})
        if i % 5 == 0:
            cv.rect(x + 1, y, 2, 1, NIGHT[3])
    return cv


def bough(wide: Cv, x: float, y: float, ln: float, way: int, seed: int, load: bool = True) -> None:
    """벽 위에서 넘어온 솔가지 하나. 눈에 눌려 끝이 처진다"""
    r = rng(seed)
    one = like(wide)
    pts = [(x + way * ln * t, y + 5.5 * t * t) for t in np.linspace(0, 1, 7)]
    one.line([(round(a), round(b)) for a, b in pts], LACQ[1])
    for i, (a, b) in enumerate(pts[1:]):
        burst(one, a, b + 2, 4.4, 2.6 - i * 0.05, NEEDLE, r, 78)
        # 아래로 처진 솔잎
        for d in (-2, 0, 2):
            for q in range(3 + (i + d) % 2):
                one.px(round(a + d * 0.6 + d * q * 0.25), round(b + 2 + q), (TEAL[0], LEAF[2], TEAL[0])[(i + d) % 3] if q else LEAF[0])
    if load:
        a, b = pts[3]
        x_, y_ = mesh(wide.w, wide.h)
        m = np.hypot((x_ - a) / (ln * 0.46), (y_ - b + 0.6) / 2.9) < 1
        paint(one, 3.2 - (x_ - a) / ln * 1.2 - (y_ - b + 1) * 0.42, SNOW, m, None)
    over(wide, one, NIGHT[0])


LEDGES = (["...wwww....", ".wwwwwwww..", "wwwwwwwwwb.", "bwwwbbwwbbn", "nbbnkkbbnnk", ".kkk..kkk.."], ["..www...", "wwwwwww.", "bwwwbbbn", "nbbnkkn.", ".kk....."])


def wall_column(var: int) -> tuple[Cv, Cv]:
    """바위 비탈 두 칸(24x48). 모난 바위마다 눈이 얹혔고 위에서 눈을 인 솔가지가 넘어온다"""
    h = T * 2
    x, y = mesh(T, h)
    # face와 base가 만나는 가운데 줄의 바위는 모든 번호가 같아야 이어진다
    tone, edge, dx, dy = rock_field(T, h, 12, 16, 41406, var, (1,))
    lev = 3.3 + (tone - 0.5) * 1.4 - (dx * 1.7 + dy * 1.9) * 1.6
    lev += np.interp(y, [0, 8, 30, 48], [-1.0, 0.0, 0.0, -0.8])
    lev = np.where(edge < 0.07, np.minimum(lev, 0.8), lev)
    cv = Cv(T, h)
    lay(cv, clean(np.clip(np.floor(lev), 0, 6), 2), SLOPE)
    # 바위 어깨에 얹힌 눈
    # 바위의 모서리를 따라 칠하면 세모꼴 이빨로 보인다. 자리를 골라 소복한 덩이로 얹는다
    for px, py, k in (((3, 27, 0), (14, 34, 1), (2, 14, 1)), ((12, 28, 0), (1, 33, 1)), ((3, 31, 1), (13, 26, 1)))[var]:
        cv.grid(px, py, LEDGES[k], {"w": STEEL[4], "b": BLUE[4], "n": NIGHT[4], "k": HAIR[0]})
    if var == 1:
        # 돌틈에 쌓은 작은 돌탑. 곁에 촛불 하나. 아래에는 아무 번호의 base나 오므로 위 칸을 넘지 않는다
        hole = (np.abs((x - 11.5) / 9.6) ** 2.6 + np.abs((y - 15) / 9.0) ** 2.6 < 1) & (y < 23)
        lay(cv, x * 0, [HAIR[0]], hole)
        lay(cv, clean(np.clip(np.floor(3.3 - np.hypot((x - 17) / 4.4, (y - 17) / 4.6)), 0, 2)), [NIGHT[0], LACQ[0], LACQ[2]], hole & (np.abs((x - 11.5) / 8.6) ** 2.6 + np.abs((y - 15) / 8.0) ** 2.6 < 1))
        lay(cv, x * 0, [BLUE[4]], hole & (y > 21))
        for cx, cy, rx, ry in ((9, 20.4, 5.2, 2.3), (9.4, 16.8, 4.0, 2.1), (8.8, 13.6, 2.9, 1.9), (9.2, 10.8, 1.8, 1.5)):
            ball(cv, cx, cy, rx, ry, [ROCK[3], ROCK[4], ROCK[5], IVORY[2], IVORY[3]], 41430, 0.4, 0.2, INK)
        cv.rect(16, 18, 2, 4, IVORY[3]).rect(17, 19, 1, 3, IVORY[1]).rect(16, 15, 2, 2, FIRE[3]).px(16, 14, FIRE[2]).px(17, 16, FIRE[4]).px(16, 13, FIRE[1])
    wide = Cv(T * 3, h)
    for k in range(3):
        wide.paste(cv, k * T, 0)
    # 윗단의 눈과 솔가지. 타일 끝에 걸치는 것은 모든 번호가 같다
    for i in range(wide.w):
        j = i % T
        n = 3 + round(1.2 + 1.2 * math.sin(2 * math.pi * j / T) + 0.9 * math.sin(4 * math.pi * j / T + 1))
        wide.rect(i, 0, 1, 1, NIGHT[4]).rect(i, 1, 1, n - 1, BLUE[4]).rect(i, 1, 1, max(1, n - 3), STEEL[4]).px(i, n, NIGHT[3]).px(i, n + 1, HAIR[0])
    for k in range(3):
        if var == 0:
            bough(wide, 21 + k * T, 3, 15, -1, 41451)
        elif var == 2:
            # 바위틈에서 뻗은 마른 가지와 거기에 맨 붉은 헝겊
            one = like(wide)
            ox = k * T
            tube(one, [(ox + 2, 20, 1.5), (ox + 7, 13, 1.2), (ox + 13, 10, 0.9), (ox + 20, 9, 0.7)], BARK[1:], 41460, 0.4)
            tube(one, [(ox + 7, 13, 0.8), (ox + 4, 8, 0.6)], BARK[1:], 41461, 0.4)
            one.line([(ox + 9, 10), (ox + 13, 9)], STEEL[4]).line([(ox + 16, 8), (ox + 19, 8)], STEEL[4])
            over(wide, one, INK)
            # 두 가닥을 아래로 늘어뜨리면 글자로 읽힌다. 넓은 한 폭이 바람에 옆으로 날리고 짧은 끝 하나만 처진다
            one = like(wide)
            one.poly([(ox + 8, 12), (ox + 11, 13), (ox + 12, 18), (ox + 11, 21), (ox + 9, 19)], RED[1]).line([(ox + 8, 13), (ox + 9, 18)], RED[2])
            over(wide, one, INK)
            one = like(wide)
            one.poly([(ox + 9, 10), (ox + 13, 12), (ox + 17, 12), (ox + 22, 9), (ox + 21, 12), (ox + 22, 15), (ox + 17, 18), (ox + 13, 17), (ox + 9, 14)], RED[2])
            one.line([(ox + 10, 10), (ox + 13, 12), (ox + 17, 12), (ox + 21, 10)], RED[3]).line([(ox + 12, 16), (ox + 14, 17), (ox + 17, 17), (ox + 20, 15)], RED[1]).line([(ox + 15, 14), (ox + 18, 14)], RED[1])
            over(wide, one, INK)
            one = like(wide)
            one.rect(ox + 7, 9, 4, 5, RED[2]).rect(ox + 7, 9, 2, 3, RED[3]).px(ox + 10, 13, RED[1])
            over(wide, one, INK)
    cv = Cv(T, h).paste(wide.im.crop((T, 0, T * 2, h)), 0, 0)
    # 발치로 흘러내린 눈
    r = rng(41470, var)
    foot = [43] + [int(q) for q in r.integers(40, 45, 3)] + [43]
    lip = np.interp(np.arange(T + 1), np.linspace(0, T, 5), foot)
    for i in range(T):
        b = round(float(lip[i]))
        cv.px(i, b - 1, HAIR[0]).rect(i, b, 1, h - b, FIELD).rect(i, b, 1, 2, STEEL[4]).px(i, b + 2, BLUE[4])
    up_, dn_ = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn_.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn_


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": snow(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": lane(i) for i in range(4)} | {f"edge{i}": lane_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

STONE = [HAIR[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5], IVORY[2]]


def cairn() -> Cv:
    """고개를 넘는 이마다 하나씩 얹은 돌무더기. 새끼줄에 오색 헝겊을 매었다"""
    cv = Cv(54, 60)
    drift(cv, 27, 58, 25, 6, 42001)
    rows = (((9, 52, 7, 5), (21, 53, 8, 5), (34, 53, 8, 5.4), (45, 52, 6.4, 4.8)), ((13, 45, 6.6, 4.8), (26, 45, 8, 5), (39, 45, 7, 4.8)),
            ((17, 37.5, 6, 4.4), (29, 37, 7.2, 4.8), (39, 38.5, 4.6, 4)), ((21, 30, 6, 4.4), (32, 30, 6, 4.4)), ((26, 23, 6.8, 4.2),), ((25.5, 16, 5.2, 3.6),), ((26.5, 9.6, 3.8, 3.4),), ((25.8, 4.6, 2.4, 2.2),))
    for j, row in enumerate(rows):
        for i, (cx, cy, rx, ry) in enumerate(row):
            ball(cv, cx, cy, rx, ry, STONE if (i + j) % 3 else [HAIR[1], STEEL[1], STEEL[2], ROCK[4], STEEL[3], IVORY[2]], 42010 + j * 9 + i, 0.25, 0.9)
    # 돌 위의 눈
    for cx, cy, rx in ((8, 47, 5), (44, 47.5, 5), (13, 40.6, 4), (40.5, 34.8, 3.4), (17.4, 33.6, 3.4), (34, 26, 3.6)):
        ball(cv, cx, cy, rx, 1.9, SNOW[1:], 42050 + round(cx), 0.8, 0.3, None)
    # 허리에 두른 새끼줄과 헝겊
    rope = [(8 + 38 * t, 32 + 6.5 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 16)]
    braid(cv, rope, 1.5, twist=5, ramp=STRAW)
    for i, (t, ln, way) in enumerate(((0.06, 12, -0.10), (0.27, 13, 0.04), (0.48, 12, 0.10), (0.69, 14, 0.06), (0.91, 12, 0.16))):
        rag(cv, 7 + 38 * t, 33 + 6.5 * math.sin(math.pi * t), ln, 5, FIVE[i], way, 42060 + i)
    return ink(cv)


def steamer() -> Cv:
    """김이 오르는 떡시루와 아궁이. 이 마당의 불빛이다"""
    cv = Cv(52, 64)
    top = siru(cv, 25.5, 61, 1.0, 42100)
    # 시루 전에 걸쳐 둔 베보자기
    one = like(cv)
    one.poly([(33, 22), (43, 23), (45, 36), (40, 34), (36, 37), (34, 30)], IVORY[2]).poly([(33, 22), (38, 22), (38, 34), (36, 37), (34, 30)], IVORY[3]).line([(41, 25), (42, 33)], IVORY[1])
    over(cv, one)
    ink(cv)
    steam(cv, 20, top + 1, 12, 42120, 0.1, 1.0)
    steam(cv, 30, top + 1, 9, 42125, 0.2, 0.8)
    return cv


def cakes_on(cv: Cv, items: Sequence[tuple[float, float, str]], seed: int) -> None:
    """광주리에 담은 떡. w 흰 떡, g 쑥떡, y 콩고물 인절미, p 분홍 꿀떡"""
    ramps = {"w": [IVORY[1], IVORY[2], IVORY[3], WHITE], "g": [LEAF[1], LEAF[2], LEAF[3], LEAF[4]], "y": [DIRT[3], PAPER[1], BRASS[3], PAPER[3]], "p": [ROSE[0], ROSE[1], ROSE[2], SKIN[3]]}
    for i, (cx, cy, k) in enumerate(items):
        ball(cv, cx, cy, 5.0, 3.9, ramps[k], seed + i, 0.4, 0.15)
        cv.px(round(cx) - 2, round(cy) - 2, WHITE)


def basket() -> Cv:
    """떡을 담은 광주리와 벗어 둔 머릿수건"""
    cv = Cv(44, 36)
    x, y = mesh(cv.w, cv.h)
    one = like(cv)
    one.oval(3, 11, 34, 9, DIRT[0])
    over(cv, one)
    cakes_on(cv, ((11, 11, "g"), (20, 9, "w"), (29, 11, "p"), (15.5, 7, "p"), (24.5, 6.6, "y"), (8, 14, "w"), (17, 13.6, "y"), (26, 13.6, "g"), (33, 14.4, "w")), 42201)
    q = (x - 20) / np.interp(y, [15, 33], [18.4, 13.5])
    bow = np.sqrt(np.clip(1 - q**2, 0, 1)) * 3.6
    m = (np.abs(q) < 1) & (y > 13.5 + bow) & (y < 30 + bow)
    # 엇갈려 짠 싸리
    a = np.floor((np.arcsin(np.clip(q, -1, 1)) * 5.4) + 40)
    b = np.floor((y - bow) / 2.6)
    paint(cv, 3.0 - q * 1.5 + np.where((a + b) % 2 == 0, 0.9, -0.7) - (y > 28 + bow) * 0.8, STRAW, m)
    rim_ = m & (y < 16.6 + bow)
    paint(cv, 4.6 - q * 1.6 + np.sin((x + y) * 1.5) * 0.5, STRAW, rim_)
    # 광주리 전에 걸쳐 늘어진 흰 수건
    one = like(cv)
    one.poly([(27, 17), (36, 14), (41, 18), (42, 32), (36, 30), (32, 33), (29, 26)], IVORY[2]).poly([(27, 17), (34, 15), (35, 29), (32, 33), (29, 26)], IVORY[3])
    one.poly([(28, 17), (32, 16), (32, 24), (30, 26)], WHITE).line([(38, 18), (39, 30)], IVORY[1]).line([(30, 29), (35, 27), (41, 29)], RED[2])
    over(cv, one)
    return ink(cv)


def mat() -> Cv:
    """둘둘 만 돗자리와 목침. 오래 섰던 이가 쉬던 것"""
    cv = Cv(52, 32)
    x, y = mesh(cv.w, cv.h)
    drift(cv, 26, 30, 24, 5, 42301)
    # 비스듬히 누운 두루마리
    mid = 13.5 - (x - 24) * 0.10
    v = (y - mid) / 9.0
    m = (np.abs(v) < 1) & (x > 4) & (x < 42)
    lev = 4.6 - (v + 0.8) * 1.9 - ((x + np.round(v * 3) * 2) % 5 < 1) * 0.7 - (np.abs(v - 0.28) < 0.07) * 2.0
    paint(cv, lev, STRAW, m)
    for px, ramp in ((9, REDS), (13, BLUES), (34, REDS)):
        paint(cv, 2.7 - (v + 0.7) * 1.3, ramp, m & (np.abs(x - px) < 1.6), None)
    # 말린 끝의 소용돌이
    d = np.hypot((x - 42) / 5.4, (y - 11.7) / 9.0)
    paint(cv, x * 0 + 4.4 - (y - 11) * 0.12, STRAW, d < 1)
    for r_ in (0.70, 0.34):
        lay(cv, x * 0, [DIRT[1]], np.abs(d - r_) < 0.085)
    cv.rect(41, 11, 2, 2, HAIR[0])
    # 앞에 놓은 목침. 머리 자리가 닳아 옴폭하다
    plankpoly(cv, [(9, 18), (14, 17), (21, 20), (28, 17), (33, 18), (34, 29), (8, 29)], LACQ, 42310, 0.4)
    cv.line([(10, 18), (14, 18), (21, 21), (28, 18), (32, 18)], FOX[2]).line([(14, 19), (21, 22), (28, 19)], LACQ[4])
    cv.oval(18, 24, 7, 4, INK).rect(19, 27, 5, 1, LACQ[4])
    return ink(cv)


def grin(cv: Cv, cx: int, top: int, foot: int, half: int, ramp: Sequence[str], seed: int, lady: bool) -> None:
    """이가 빠져 웃는 장승 하나"""
    x, y = mesh(cv.w, cv.h)
    q = (x - cx) / half
    n = fbm(x, y, 1.6, 9, seed, 2) - 0.5
    paint(cv, 3.5 - q * 1.7 + n * 2.2, ramp, (np.abs(q) < 0.86) & (y > top + 26) & (y < foot))
    head = np.abs(q / 1.12) ** 3 + np.abs((y - top - 17) / 14.5) ** 3 < 1
    paint(cv, 4.0 - q * 1.6 + n * 1.6 - np.clip((y - top - 24) / 8, 0, 1), ramp, head)
    # 툭 불거진 눈을 두꺼운 눈꺼풀이 반쯤 덮었다. 동그란 눈을 다 드러내면 장승이 아니라 만화 인물로 보인다
    for way in (-1, 1):
        ex = cx + way * 5
        one = like(cv)
        one.oval(ex - 3, top + 11, 7, 6, IVORY[3]).rect(ex - 3, top + 11, 7, 2, ramp[3]).rect(ex - 2, top + 11, 4, 1, ramp[4])
        over(cv, one)
        cv.rect(ex - 3, top + 13, 7, 1, INK).rect(ex - 1, top + 14, 2, 2, INK)
        # 바깥이 치켜 올라간 굵은 눈썹
        for k in range(8):
            cv.rect(ex + way * (k - 4), top + 9 - (k + (not lady) * 2) // 3, 1, 1 + (not lady), HAIR[0] if lady else INK)
    # 왕코와 볼
    one = like(cv)
    one.poly([(cx - 1, top + 12), (cx + 1, top + 12), (cx + 4, top + 19), (cx + 2, top + 20), (cx - 2, top + 20), (cx - 4, top + 19)], ramp[3]).line([(cx - 1, top + 12), (cx - 3, top + 18)], ramp[5]).line([(cx, top + 13), (cx, top + 18)], ramp[4]).line([(cx + 2, top + 15), (cx + 3, top + 19)], ramp[2])
    over(cv, one, ramp[0])
    if lady:
        cv.rect(cx - 9, top + 18, 3, 2, ROSE[1]).rect(cx + 7, top + 18, 3, 2, ROSE[1])
    # 귀밑까지 찢어진 입. 윗니와 아랫니가 군데군데 빠졌다
    one = like(cv)
    one.poly([(cx - 8, top + 20), (cx - 5, top + 22), (cx + 5, top + 22), (cx + 8, top + 20), (cx + 6, top + 26), (cx + 2, top + 28), (cx - 2, top + 28), (cx - 6, top + 26)], LACQ[0]).rect(cx - 2, top + 26, 5, 2, RED[1])
    over(cv, one)
    for tx in ((-5, -2, 4) if lady else (-5, 1, 4)):
        cv.rect(cx + tx, top + 22, 2, 2, IVORY[3])
    cv.rect(cx + (-4 if lady else 3), top + 25, 2, 2, IVORY[2])
    if not lady:
        # 턱 밑의 수염
        one = like(cv)
        for k, ln in ((-4, 4), (-2, 7), (0, 9), (2, 7), (4, 4)):
            one.rect(cx + k, top + 30, 2, ln, IVORY[3] if k < 1 else IVORY[2]).px(cx + k + 1, top + 29 + ln, IVORY[1])
        over(cv, one)


def signpost() -> Cv:
    """고갯마루의 장승 둘. 이가 빠져 웃는다"""
    cv = Cv(50, 70)
    drift(cv, 25, 68, 23, 5, 42401)
    grin(cv, 36, 13, 66, 10, [HAIR[1], HAIR[2], HAIR[3], ROCK[4], ROCK[5], IVORY[2]], 42420, True)
    grin(cv, 13, 6, 67, 11, [LACQ[0], LACQ[1], SKIN[0], DIRT[2], SKIN[1], SKIN[2]], 42410, False)
    # 벙거지와 쪽 찐 머리
    one = like(cv)
    one.rect(1, 9, 25, 3, HAIR[1]).rect(1, 9, 18, 1, HAIR[3]).poly([(6, 9), (8, 3), (18, 3), (20, 9)], HAIR[1]).line([(8, 4), (7, 8)], HAIR[3]).rect(6, 7, 15, 2, RED[2])
    over(cv, one)
    one = like(cv)
    one.poly([(26, 25), (27, 17), (32, 13), (40, 13), (45, 17), (47, 25), (43, 19), (36, 17), (30, 19)], HAIR[0]).line([(28, 18), (33, 14)], HAIR[2]).rect(42, 11, 6, 3, BRASS[2]).rect(33, 11, 8, 3, RED[2]).rect(33, 11, 5, 1, RED[3])
    over(cv, one)
    # 몸에 두른 금줄과 새긴 물결
    for cx, half, yy, c in ((13, 9, 42, LACQ[0]), (36, 8, 49, HAIR[1])):
        braid(cv, [(cx - half, yy), (cx, yy + 2), (cx + half, yy)], 1.4, twist=4, ramp=STRAW)
        for k in range(2 if cx > 20 else 3):
            a = yy + 8 + k * 5
            if a < 63:
                cv.line([(cx - 5, a), (cx - 2, a + 2), (cx + 1, a), (cx + 4, a + 2)], c)
    rag(cv, 15, 44, 9, 4, WHITES, 0.2, 42430)
    rag(cv, 33, 51, 8, 4, REDS, -0.2, 42431)
    cap(cv, 6, 20, 3, 42440, 1.5)
    cap(cv, 32, 42, 2.4, 42441, 1.2)
    drift(cv, 25, 68, 23, 3.4, 42402)
    return ink(cv)


def wood() -> Cv:
    """눈 쌓인 장작더미"""
    cv = Cv(52, 42)
    x, y = mesh(cv.w, cv.h)
    drift(cv, 26, 40, 24, 4, 42501)
    r = rng(42502)
    spots_ = [(8, 34), (18.5, 34.5), (29.5, 34), (40, 34.5), (13, 25), (24, 25.5), (35, 25), (18.5, 16.5), (29.5, 17)]
    # 틈새를 먼저 메운다. 뒤가 비치면 흩어진 토막으로 보인다
    one = like(cv)
    one.poly([(4, 37), (44, 37), (37, 20), (30, 12), (18, 12), (10, 21)], HAIR[0])
    cv.paste(one, 0, 0)
    for i, (cx, cy) in enumerate(spots_):
        rad = 5.2 + float(r.uniform(-0.3, 0.6))
        # 쪼갠 장작은 세모지고 통나무는 둥글다. 섞어야 술통으로 보이지 않는다
        if i in (1, 4, 6, 8):
            one = like(cv)
            a = float(r.uniform(-0.3, 0.3)) + (math.pi if i in (4, 8) else 0)
            pts = [(cx + math.sin(a + t) * rad * 1.12, cy - math.cos(a + t) * rad * 0.98) for t in (0, 2.1, 4.2)]
            one.poly([(round(p), round(q)) for p, q in pts], DIRT[4])
            m = alpha(one)
            n = fbm(x + y * 0.4, y, 1.5, 7, 42510 + i, 2) - 0.5
            paint(cv, 3.8 + n * 4.0 - (y - cy) * 0.14, [DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5], PAPER[3]], m)
        else:
            d = np.hypot(x - cx, y - cy) / rad
            paint(cv, 1.6 - (x - cx + y - cy) * 0.16, BARK[1:], d < 1)
            paint(cv, 4.2 - ((d * 3.1) % 1 < 0.30) * 1.4 - (x - cx) * 0.10, [DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]], d < 0.76, None)
    # 맨 위와 어깨에 앉은 눈
    for a, b, rx, ry in ((9.5, 21, 5.0, 2.6), (38.5, 21, 5.0, 2.6), (24, 11, 12, 4.4)):
        ball(cv, a, b, rx, ry, SNOW, 42540 + round(a), 0.9, 0.5, NIGHT[2])
    # 더미에 기대 세운 도끼
    one = like(cv)
    tube(one, [(47, 38, 1.3), (42, 11, 1.2)], [DIRT[1], DIRT[3], DIRT[4], DIRT[5]], 42550, 0.2)
    over(cv, one)
    one = like(cv)
    one.poly([(35, 9), (44, 6), (46, 13), (38, 18)], STEEL[2]).poly([(35, 9), (38, 8), (40, 16), (38, 18)], STEEL[4]).rect(43, 7, 4, 6, STEEL[1])
    over(cv, one)
    drift(cv, 26, 40, 23, 3, 42502)
    return ink(cv)


def lamp(k: int) -> Cv:
    """눈을 인 솔가지에 건 등. 두 장 사이에 불빛이 숨 쉬고 등이 조금 흔들린다"""
    cv = Cv(38, 62)
    drift(cv, 14, 60, 13, 5, 42601)
    fur_trunk(cv, [(12, 59, 3.0), (10, 46, 2.5), (12, 33, 2.1), (11, 20, 1.8), (17, 11, 1.5), (27, 9, 1.1)], 42610, limbs=([(11, 34, 1.5), (5, 28, 1.0)],))
    s = 1 if k else 0
    one = like(cv)
    one.line([(26, 10), (25 + s, 22)], HAIR[0])
    cv.paste(one, 0, 0)
    lantern(cv, 25 + s, 33, 8.0, 9.0, k)
    one = like(cv)
    one.rect(24 + s * 2, 44, 2, 7, RED[2]).rect(25 + s * 2, 44, 1, 7, RED[1]).rect(24 + s * 2, 44, 2, 1, BRASS[2])
    over(cv, one)
    snowpads(cv, [(6, 29, 5, 5), (27, 11, 9, 7), (13, 11, 10, 8)], 42620, 0.66)
    drift(cv, 13, 60, 11, 3.4, 42602)
    return ink(cv)


def seat() -> Cv:
    """왕의 자리: 넓은 바위 위의 돗자리. 백엿새를 앉아 한쪽이 닳았다. 왕이 가운데를 가리므로 굽은 노송은 위로, 떡시루는 양옆으로 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 뒤로 돌아 나간 가지의 솔잎
    snowpads(cv, [(138, 46, 15, 11), (34, 47, 14, 10)], 42700, 0.55)
    trunk = [(124, 116, 9.5), (126, 100, 8.6), (121, 86, 7.8), (108, 76, 7.2), (97, 65, 6.6), (98, 52, 5.8), (108, 41, 5.0), (106, 29, 4.0), (92, 21, 3.0)]
    limbs = ([(98, 60, 4.0), (82, 56, 3.2), (66, 50, 2.7), (50, 49, 2.0), (38, 43, 1.4)], [(108, 42, 3.4), (122, 42, 2.6), (134, 37, 1.8), (142, 40, 1.2)], [(106, 30, 2.8), (118, 22, 2.0), (132, 20, 1.4)], [(94, 23, 2.4), (78, 25, 1.8), (62, 27, 1.2)])
    fur_trunk(cv, trunk, 42710, limbs=limbs)
    # 옹이
    one = like(cv)
    one.oval(118, 86, 9, 8, LACQ[0]).oval(120, 88, 5, 4, INK)
    over(cv, one, HAIR[0])
    snowpads(cv, [(118, 38, 13, 9), (143, 38, 12, 9), (52, 31, 15, 10), (27, 42, 17, 12), (134, 22, 18, 12), (76, 25, 20, 13), (104, 17, 20, 13), (54, 50, 14, 9)], 42720, 0.62)
    # 가지에 건 등
    one = like(cv)
    one.line([(17, 42), (17, 52)], HAIR[0])
    cv.paste(one, 0, 0)
    lantern(cv, 17, 62, 7.4, 8.4, 0)
    one = like(cv)
    one.rect(16, 72, 2, 6, RED[2]).rect(17, 72, 1, 6, RED[1])
    over(cv, one)
    # 너럭바위. 윗면은 넓고 앞이 뚝 떨어진다
    n = fbm(x, y, 12, 6, 42740, 3) - 0.5
    lip = 118 + 7 * np.sqrt(np.clip(1 - ((x - 80) / 79) ** 2, 0, 1)) + n * 4
    back = 104 - 8 * np.sqrt(np.clip(1 - ((x - 80) / 77) ** 2, 0, 1)) + n * 3
    side = np.abs(x - 80) < 77 - np.clip((back + 8 - y) / 8, 0, 1) * 10 - np.clip((y - 122) / 24, 0, 1) * 7 + n * 5
    front = side & (y >= lip) & (y <= 147 + n * 3)
    r = rng(42741)
    x, y = mesh(w, h)
    tone, edge, dx, dy = rock_field(w, h, 27, 25, 42742, 0, ())
    lev = 3.4 + (tone - 0.5) * 2.2 - dx * 1.8 - (y - lip) / 28 * 2.2 + (fbm(x, y, 5, 3, 42743, 2) - 0.5) * 1.8
    lev = np.where(edge < 0.05, 0.8, lev)
    paint(cv, lev, SLOPE, front)
    face = side & (y >= back) & (y < lip)
    warm = np.maximum(1 - np.hypot((x - 24) / 46, (y - 122) / 20), 1 - np.hypot((x - 136) / 46, (y - 122) / 20))
    paint(cv, 3.6 + n * 2.4 + np.clip(warm, 0, 1) * 1.6, [HAIR[2], ROCK[2], ROCK[3], ROCK[4], ROCK[5], SKIN[2]], face)
    lay(cv, x * 0, [ROCK[5]], face & (y > lip - 1.4))
    # 바위 뒤쪽과 모서리에 남은 눈
    sn = face & ((y < back + 6 + n * 12) | (np.abs(x - 80) > 71 + n * 14)) & (warm < 0.42)
    lay(cv, clean(np.clip(np.floor(3.4 - (y - back) * 0.16 + n * 2), 0, 3), 2), SNOW, clean(sn + 0.0, 2) > 0)
    # 돗자리
    # 앞 모서리에 풀린 올. 늘 앉던 자리 앞이 더 길게 풀렸다
    for px in range(39, 122, 3):
        cv.rect(px, 120, 1, 3 + int(r.integers(0, 3)) + (86 < px < 108) * 2, PAPER[2] if px % 2 else PAPER[1])
    one = like(cv)
    one.poly([(46, 101), (113, 101), (123, 121), (37, 121)], WHITE)
    m = alpha(one)
    t = (y - 101) / 20
    u = (x - (46 - 9 * t)) / (67 + 19 * t)
    weave = (np.floor(u * 34) + np.floor(t * 9)) % 2
    lev = 3.3 + weave * 0.7 - t * 0.4 + n * 1.4
    # 늘 앉던 오른쪽은 결이 뭉개져 허옇게 닳고 가운데가 해어졌다
    worn = np.hypot((u - 0.66) / 0.24, (t - 0.52) / 0.42) + n * 0.5
    # 하얗게 칠하면 떡을 엎지른 것으로 보인다. 짚 빛 안에서만 밝히고 결은 남긴다
    lev = np.where(worn < 0.72, 5.2 - (np.floor(t * 9) % 3 == 1) * 0.7, np.where(worn < 1, 4.2, lev))
    paint(cv, lev, STRAW, m, None)
    # 해어져 끊긴 올
    for px, py, ln in ((90, 109, 4), (87, 112, 3), (92, 114, 3), (108, 110, 3), (111, 113, 4), (100, 116, 3)):
        cv.rect(px, py, ln, 1, DIRT[1])
    for a, b in ((0.0, 0.055), (0.945, 1.0)):
        lay(cv, np.clip(np.floor(1.6 - t), 0, 1), [RED[1], RED[2]], m & (u >= a) & (u <= b))
    lay(cv, x * 0, [BLUE[2]], m & ((np.abs(u - 0.09) < 0.012) | (np.abs(u - 0.91) < 0.012)))
    # 떡시루 셋
    top0 = siru(cv, 107, 112, 0.62, 42760, hearth=False)
    top1 = siru(cv, 24, 143, 1.04, 42770)
    top2 = siru(cv, 136, 143, 1.04, 42780)
    # 바위 앞의 눈
    for a, rx, tall in ((58, 17, 5), (102, 19, 6), (80, 14, 4)):
        drift(cv, a, 148, rx, tall, 42790 + a)
    ink(cv)
    for a, b, tall, lean, big in ((18, top1 + 1, 15, 0.12, 1.0), (29, top1 + 2, 20, 0.10, 1.1), (131, top2 + 1, 22, -0.05, 1.1), (143, top2 + 2, 15, 0.15, 1.0), (106, top0 + 1, 11, -0.2, 0.8)):
        steam(cv, a, b, tall, 42800 + a, lean, big)
    return cv


def props() -> dict[str, Cv]:
    out = {"cairn": cairn(), "steamer": steamer(), "basket": basket(), "mat": mat(), "signpost": signpost(), "wood": wood(), "lamp0": lamp(0), "lamp1": lamp(1), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

MOON = (214, 41, 34)
# 마루의 떡시루 자리. 배경의 가장 따뜻한 한 점
CAMP = (258, 113)


def sky(cv: Cv) -> None:
    """짙은 남색 밤하늘과 커다란 보름달. 달 속에 떡 찧는 그림자가 아주 흐리다"""
    x, y = mesh(BW, BH)
    mx, my, mr = MOON
    n = fbm(x, y, 70, 6, 43001, 3) - 0.5
    d = np.hypot((x - mx) * 0.72, y - my) + n * 34
    lev = np.where(d < 46, 2.0, np.where(d < 92, 1.0, 0.0))
    lev = np.maximum(lev, (y + n * 30 > 62) * 1.0)
    # 맨 위 두 줄은 한 빛깔이라 달무리가 위로 갈수록 사그라든다
    lev = np.minimum(lev, np.clip((y - 3 + n * 6) / 4, 0, 2))
    lay(cv, clean(np.floor(np.where(y < 3, 0, lev)), 3), [BLUE[0], BLUE[1], BLUE[2]])
    r = rng(43002)
    for _ in range(80):
        a, b = int(r.integers(4, BW - 4)), int(r.integers(5, 62))
        if math.hypot((a - mx) * 0.72, b - my) > 62:
            cv.px(a, b, (BLUE[3], BLUE[4], BLUE[3], STEEL[4])[int(r.integers(4))])
    for a, b in ((104, 22), (318, 14), (366, 34), (142, 12)):
        cv.dots([(a - 1, b), (a + 1, b), (a, b - 1), (a, b + 1)], BLUE[3]).px(a, b, WHITE)
    q = np.hypot(x - mx, y - my)
    lay(cv, x * 0, [BLUE[4]], q < mr + 2.2)
    lay(cv, x * 0, [IVORY[3]], q < mr)
    lay(cv, x * 0, [WHITE], clean(((q < mr) & (np.hypot(x - mx - 7, y - my - 7) > mr - 1 + n * 8)) + 0.0, 2) > 0)
    # 옥토끼. 빛깔 차이를 한 단계만 두어 얼룩처럼 보인다
    rab = Cv(BW, BH)
    for a, b, rx, ry in ((225, 52, 8.4, 10), (219, 38, 6.4, 5.4), (228, 60, 8, 4.4), (234, 56, 3, 3)):
        lay(rab, x * 0, [PAPER[3]], np.hypot((x - a) / rx, (y - b) / ry) < 1)
    # 두 귀는 뒤로 젖혀졌다
    for pts in ([(219, 36, 2.0), (223, 27, 2.6), (229, 20, 1.6)], [(222, 37, 1.8), (229, 30, 2.4), (236, 26, 1.4)]):
        tube(rab, pts, [PAPER[3]], 1)
    rab.line([(219, 46), (204, 42)], PAPER[3], 4).line([(202, 24), (202, 52)], PAPER[3], 2).rect(199, 22, 7, 9, PAPER[3]).rect(199, 45, 7, 8, PAPER[3])
    rab.poly([(193, 55), (211, 55), (207, 61), (209, 67), (195, 67), (197, 61)], PAPER[3])
    # 달의 얼룩에 섞여 가장자리가 삭는다. 또렷하면 달에 붙인 종이로 보인다
    stain = fbm(x, y, 5, 4, 43003, 2)
    m = alpha(rab) & (stain > 0.25)
    m |= (np.hypot((x - 237) / 7, (y - 34) / 4.5) + (stain - 0.5) * 1.4 < 0.8) | (np.hypot((x - 206) / 9, (y - 69) / 4) + (stain - 0.5) * 1.4 < 0.8)
    lay(cv, x * 0, [PAPER[3]], clean((m & (q < mr - 2)) + 0.0, 2) > 0)
    # 달 아래를 지나는 얇은 구름
    for a, b, w_, h_ in ((140, 60, 62, 4), (330, 44, 46, 3), (96, 44, 44, 3)):
        e = np.hypot((x - a) / w_, (y - b) / h_) + (fbm(x, y, 40, 4, 43005 + a, 3) - 0.5) * 1.5
        lay(cv, (y < b) * 1.0, [BLUE[2], BLUE[3]], clean((e < 0.8) + 0.0, 2) > 0)


def spine(pts: Sequence[Pt], seed: int, rough: float) -> np.ndarray:
    a, b = zip(*pts)
    line = np.interp(np.arange(BW), a, b)
    k = np.hanning(13) / np.hanning(13).sum()
    line = np.convolve(np.pad(line, 6, mode="edge"), k, "valid")
    xs = np.arange(BW, dtype=float)
    return np.round(line + (fbm(xs, xs * 0, 11, 1, seed, 3) - 0.5) * rough)


def snowridge(cv: Cv, pts: Sequence[Pt], seed: int, rough: float, cols: Sequence[str], mist: float, wave: float = 0.15) -> np.ndarray:
    """눈 덮인 산줄기 한 겹. cols는 골짜기 그늘, 몸, 달빛 받은 눈, 능선, 발치의 안개"""
    x, y = mesh(BW, BH)
    line = spine(pts, seed, rough)
    dep = y - line[None, :]
    slope = np.gradient(line)[None, :] * np.sign(MOON[0] - x)
    spur = np.sin((x + dep * 0.75 * np.sign(x - MOON[0])) * wave + fbm(x, y, 26, 30, seed + 1, 2) * 8) + (fbm(x + dep * 0.6, y, 6, 9, seed + 2, 2) - 0.5) * 1.8 - slope * 0.5
    lev = np.where(spur > 0.42, 2, np.where(spur > -0.45, 1, 0))
    lev = np.where(dep < 1.5, 3, lev)
    lev = np.where(dep + (fbm(x, y, 24, 4, seed + 3, 2) - 0.5) * 14 > mist, 4, lev)
    lay(cv, clean(lev.astype(float), 3), list(cols), dep >= 0)
    return line


def firs(cv: Cv, line: np.ndarray, x0: int, x1: int, seed: int, step: float, tall: tuple[float, float], cols: tuple[str, str, str], deep: float = 3) -> None:
    """먼 산비탈의 눈 덮인 전나무 무리"""
    r = rng(seed)
    a = float(x0)
    while a < x1:
        ln = float(r.uniform(*tall))
        px, foot = round(a), round(float(line[min(BW - 1, max(0, round(a)))]) + float(r.uniform(0, deep)))
        for k in range(round(ln)):
            hw = (k % 3 + 1) * 0.5 + k * 0.20
            yy = foot - round(ln) + k
            cv.rect(round(px - hw), yy, max(1, round(hw * 2)), 1, cols[0])
            if k % 3 == 0 or k < 2:
                cv.px(round(px - hw * 0.5), yy, cols[1]).px(px, yy, cols[2] if k < 2 else cols[1])
        # 서넛씩 모여 선다. 고르게 세우면 울타리로 보인다
        a += step * (float(r.uniform(0.4, 1.1)) if r.random() < 0.72 else float(r.uniform(2.6, 5.0)))


# 엎드린 호랑이의 등처럼 이어지는 능선. 귀 같은 봉우리 둘, 처진 허리, 솟은 엉덩이, 끝이 들린 꼬리
TIGER = [(286, 92), (294, 80), (299, 71), (302, 65), (305, 61), (309, 59), (313, 61), (317, 65), (322, 66), (328, 66), (333, 64), (337, 60), (341, 58), (345, 60), (348, 65), (352, 71), (360, 73), (372, 67), (386, 59), (402, 54), (418, 55), (434, 62), (446, 71), (456, 74), (466, 70), (474, 62), (480, 58)]


def tigerback(cv: Cv) -> None:
    x, y = mesh(BW, BH)
    a, b = zip(*TIGER)
    line = np.round(np.interp(np.arange(BW), a, b, left=130) + (fbm(np.arange(BW, dtype=float), np.zeros(BW), 9, 1, 43101, 2) - 0.5) * 2.4)
    dep = y - line[None, :]
    m = (dep >= 0) & (x >= 286)
    n = fbm(x, y, 14, 9, 43102, 3) - 0.5
    lay(cv, clean(np.clip(np.floor(2.0 - dep / 16 + n * 2.6), 0, 2), 3), [NIGHT[3], NIGHT[4], BLUE[4]], m)
    # 골짜기의 그늘이 등에서 흘러내린 줄무늬로 보인다. 끝으로 갈수록 가늘다
    for px, ln, lean, w_ in ((360, 20, -5, 3.2), (372, 26, -6, 4.0), (385, 27, -5, 4.4), (398, 30, -3, 4.6), (411, 29, 1, 4.4), (424, 27, 4, 4.2), (436, 22, 6, 3.6), (448, 15, 6, 3.0), (322, 10, 0, 2.2), (330, 9, 1, 2.0), (326, 14, 0, 1.6), (305, 15, 7, 2.4), (346, 14, -6, 2.4), (464, 9, 3, 2.2), (474, 9, 3, 2.2)):
        base = float(line[min(BW - 1, px)])
        t = (y - base) / ln
        mid = px + lean * np.clip(t, 0, None) ** 1.4 + np.sin(t * 5 + px) * 1.3 + n * 5
        lay(cv, x * 0, [BLUE[1]], m & (t >= 0) & (t <= 1) & (np.abs(x - mid) < w_ * np.clip(1 - t, 0, 1) ** 0.7 * (0.65 + 0.7 * np.sin(np.pi * np.clip(t + 0.25, 0, 1)))))
    # 능선의 빛은 군데군데 끊는다. 한 줄로 이으면 산이 아니라 짐승의 윤곽이 된다
    lay(cv, x * 0, [STEEL[4]], m & (dep < 1.2) & (fbm(x, x * 0, 9, 1, 43103, 2) > 0.40))
    # 발치의 안개
    lay(cv, x * 0, [NIGHT[3]], clean((m & (y + n * 16 > 91)) + 0.0, 2) > 0)


def hamlet(cv: Cv) -> None:
    """골짜기 아래의 버들골. 눈 덮인 지붕과 불 켜진 창"""
    for a, b in ((99, 88), (112, 91), (125, 88), (106, 95), (120, 96), (136, 93)):
        cv.grid(a - 1, b - 1, ["...www...", "..wwwwb..", ".wwwwwbb.", "wwwwwwbbb", ".kkkkkkk.", ".kffkffk.", ".gggggg.."], {"w": STEEL[4], "b": BLUE[4], "k": NIGHT[1], "f": FIRE[3], "g": SKIN[1]})
        if a % 2 == 0:
            # 저녁밥 짓는 연기
            for k in range(9):
                cv.px(a + 5 + round(math.sin(k * 0.8)), b - 2 - k, STEEL[2] if k < 6 else NIGHT[4])


def valley(cv: Cv) -> None:
    """굽이굽이 올라온 산길. 발아래 골짜기에서 마루까지 눈 비탈을 갈지자로 오른다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 18, 5, 43201, 3) - 0.5
    # 마을이 앉은 골짜기 바닥의 안개
    lay(cv, clean(np.clip(np.floor(1.6 + n * 3.4), 0, 2), 3), [NIGHT[3], NIGHT[3], NIGHT[4]], (y > 86 + n * 8) & (y < 116) & (x > 60) & (x < 300))
    hamlet(cv)
    # 앞 비탈. 오른쪽이 높아 마루로 이어진다
    line = np.interp(np.arange(BW), [130, 156, 180, 206, 236, 300], [118, 103, 93, 87, 90, 100]) + (fbm(np.arange(BW, dtype=float), np.zeros(BW), 13, 1, 43202, 2) - 0.5) * 3
    dep = y - line[None, :]
    m = (dep >= 0) & (y < 116) & (x < 300) & (x > 130)
    lay(cv, clean(np.clip(np.floor(1.7 + n * 3.0 - dep * 0.03), 0, 2), 3), [NIGHT[3], NIGHT[4], BLUE[4]], m)
    lay(cv, x * 0, [STEEL[4]], m & (dep < 1.2))
    # 갈지자 길. 가까울수록 넓다
    path = smooth([(180, 113, 2.8), (170, 109, 2.2), (182, 105, 1.7), (204, 102, 1.4), (207, 99, 1.2), (190, 97.5, 1.0), (184, 95, 0.9), (198, 91.5, 0.8), (212, 89, 0.7)], 12)
    for (a, b, w_) in path:
        cv.rect(round(a - w_), round(b) + 1, round(w_ * 2) + 1, 1, NIGHT[2])
        cv.rect(round(a - w_), round(b), round(w_ * 2) + 1, 1, SKIN[1])
    for a, b in ((163, 107), (211, 100), (180, 95)):
        cv.rect(a, b - 3, 1, 3, NIGHT[1]).rect(a - 1, b - 5, 2, 2, FIRE[3]).px(a, b - 5, FIRE[4])


def ledge() -> np.ndarray:
    """고갯마루의 끝선. 가운데 왼쪽이 옴폭해 길이 넘어온다"""
    xs = np.arange(BW, dtype=float)
    return np.round(108 + 3.5 * np.exp(-(((xs - 176) / 34) ** 2)) - 3 * np.exp(-(((xs - 290) / 70) ** 2)) + (fbm(xs, xs * 0, 22, 1, 43301, 2) - 0.5) * 3)


LAMPS = ((84, 168), (398, 170))


def ground(cv: Cv) -> None:
    """밟혀 다져진 고갯마루. 가운데는 푸른 잿빛으로 조용하고 불 둘레만 살굿빛이다"""
    x, y = mesh(BW, BH)
    e = y - ledge()[None, :]
    land = e >= 0
    d = np.maximum(y - 60, 1)
    u, v = (x - 240) / d * 100, 9000 / d
    n = fbm(u, v, 30, 4.2, 43310, 3) - 0.5
    g = fbm(u, v, 12, 1.5, 43311, 2) - 0.5
    far = np.hypot((x - 240) / 200, (y - 176) / 70)
    # 가운데: 밝기가 같은 두 푸른 잿빛에 드러난 흙이 옅게 비친다
    lay(cv, clean((n + g * 0.5 > 0.03) + 0.0, 3), [NIGHT[4], STEEL[2]], land)
    bare = (n * 1.1 - g * 0.5 - np.abs(far - 0.62) * 0.40 > 0.24) & (far < 0.95)
    lay(cv, x * 0, [IVORY[0]], land & (clean(bare + 0.0, 3) > 0))
    # 가장자리의 밟지 않은 눈
    q = np.clip(far - 0.86, 0, 1) * 2.0 + (n * 1.1 + g * 0.8) * np.clip((far - 0.60) * 3, 0, 1)
    lay(cv, clean(np.clip(np.floor((q - 0.20) * 5), 0, 2), 2), [STEEL[3], STEEL[3], STEEL[4]], land & (clean((q > 0.20) + 0.0, 3) > 0))
    lay(cv, x * 0, [BLUE[4]], land & (clean(((q > 0.14) & (q <= 0.20)) + 0.0, 2) > 0))
    # 마루 끝에 쌓인 눈
    lay(cv, clean(np.clip(np.floor(2.9 - (e + n * 10) / 2.6), 0, 2), 2), [BLUE[4], STEEL[4], WHITE], land & (e + n * 10 + g * 5 < 7) & (np.abs(x - 186) > 13 + n * 20))
    # 불빛이 닿은 눈
    for px, py, rx, ry in ((*LAMPS[0], 54, 16), (*LAMPS[1], 54, 16), (CAMP[0], CAMP[1] + 2, 58, 12), (30, 236, 62, 20)):
        z = np.hypot((x - px) / rx, (y - py) / ry) + n * 0.8 + g * 0.4
        lay(cv, clean(np.clip(np.floor((1 - z) * 3.4), 0, 2), 2), [ROCK[5], SKIN[2], SKIN[3]], land & (clean((z < 1) + 0.0, 2) > 0))
    lay(cv, x * 0, [NIGHT[1]], (e >= -1) & (e < 0))
    # 양옆 눈밭에 찍힌 커다란 발자국
    for px, py, s in ((104, 222, 1), (124, 206, 0), (380, 208, 0), (366, 226, 1)):
        paw(cv, px, py, 1.0 + s * 0.15)


def paw(cv: Cv, cx: int, cy: int, s: float) -> None:
    """납작하게 누운 호랑이 발자국"""
    x, y = mesh(BW, BH)
    m = np.hypot((x - cx) / (6.2 * s), (y - cy) / (2.9 * s)) < 1
    for dx, dy in ((-7.4, -3.0), (-2.8, -5.0), (2.8, -5.0), (7.4, -3.0)):
        m |= np.hypot((x - cx - dx * s) / (2.1 * s), (y - cy - dy * s) / (1.5 * s)) < 1
    lay(cv, x * 0, [STEEL[3]], np.roll(m, (1, 1), (0, 1)))
    lay(cv, x * 0, [NIGHT[3]], m)


def castshade(cv: Cv, cx: float, foot: float, rx: float, ry: float) -> None:
    x, y = mesh(BW, BH)
    d = np.hypot((x - cx) / (rx * 1.15), (y - foot) / ry) + (fbm(x, y, 9, 2, 43401, 2) - 0.5) * 0.3
    lay(cv, x * 0, [NIGHT[3]], clean((d < 1) + 0.0, 1) > 0)


def camp(cv: Cv) -> None:
    """마루 끝의 너럭바위. 돗자리는 비었고 떡시루에서만 김이 오른다"""
    cx, foot = CAMP
    x, y = mesh(BW, BH)
    n = fbm(x, y, 9, 5, 43501, 2) - 0.5
    # 바위 뒤로 번지는 불빛
    z = np.hypot((x - cx) / 52, (y - foot + 14) / 24) + n * 0.5
    body = like(cv)
    m = (np.hypot((x - cx) / 46, (y - foot + 5) / 9.5) < 1 + n * 0.3) & (y <= foot + 2)
    paint(body, 6.4 - (y - foot + 10) * 0.24 + n * 2.6 - np.abs(x - cx) / 60, SLOPE, m)
    paint(body, 4.0 + n * 2.2 - np.abs(x - cx) / 40, [ROCK[2], ROCK[3], ROCK[4], ROCK[5], SKIN[2]], m & (y < foot - 6 + n * 2), None)
    lay(body, x * 0, [STEEL[4]], m & (np.abs(x - cx) > 33 + n * 9) & (y < foot - 3))
    body.poly([(cx - 20, foot - 12), (cx + 14, foot - 12), (cx + 18, foot - 6), (cx - 25, foot - 6)], PAPER[2]).line([(cx - 20, foot - 12), (cx + 14, foot - 12)], PAPER[3])
    for px in range(cx - 21, cx + 16, 3):
        body.rect(px, foot - 9, 2, 1, PAPER[1])
    body.line([(cx - 20, foot - 12), (cx - 25, foot - 6)], RED[2]).line([(cx + 14, foot - 12), (cx + 18, foot - 6)], RED[2])
    over(cv, body, NIGHT[0])
    a = siru(cv, cx + 30, foot, 0.62, 43510, NIGHT[0])
    b = siru(cv, cx - 34, foot + 1, 0.62, 43520, NIGHT[0])
    for px, yy, tall, lean, big in ((cx + 27, a + 1, 30, 0.16, 1.0), (cx + 34, a + 2, 21, 0.20, 0.8), (cx - 37, b + 1, 26, 0.14, 0.9), (cx - 30, b + 2, 18, 0.24, 0.8)):
        steam(cv, px, yy, tall, 43530 + px, lean, big)


def oldpine(flip: bool) -> Cv:
    """화면 끝에서 하늘로 휘어 오른 노송. 가지마다 눈이 소복하다"""
    w, h = 128, 176
    cv = Cv(w, h)
    if not flip:
        fur_trunk(cv, [(20, 172, 15), (22, 150, 12.5), (16, 128, 11), (10, 106, 10), (14, 84, 9), (24, 64, 7.6), (26, 44, 6), (16, 26, 4.6)], 43610, NIGHT[0],
                  limbs=([(18, 80, 6), (38, 70, 4.6), (58, 66, 3.4), (78, 70, 2.2), (92, 68, 1.4)], [(25, 52, 5), (42, 40, 3.6), (62, 34, 2.6), (84, 36, 1.6)], [(12, 108, 4), (30, 104, 3), (46, 108, 1.8)], [(16, 170, 7), (44, 173, 2.4)]))
        snowpads(cv, [(88, 72, 17, 11), (44, 110, 15, 10), (62, 68, 19, 13), (30, 74, 16, 10), (84, 38, 20, 13), (54, 38, 22, 15), (20, 28, 26, 17), (66, 20, 24, 14), (2, 54, 16, 13)], 43620, 0.62, NIGHT[0], 5, 3.4)
    else:
        fur_trunk(cv, [(16, 172, 13), (12, 150, 11), (18, 130, 10), (24, 112, 9), (18, 92, 8), (8, 74, 7), (12, 52, 5.6), (24, 36, 4)], 43650, NIGHT[0],
                  limbs=([(20, 104, 5), (34, 100, 3.4), (46, 104, 1.8)], [(10, 60, 4.6), (30, 58, 3.4), (52, 60, 2.2), (68, 56, 1.4)], [(18, 170, 6), (42, 173, 2.2)]))
        snowpads(cv, [(42, 106, 14, 9), (62, 56, 16, 11), (38, 58, 18, 12), (8, 80, 14, 10), (70, 34, 14, 9), (46, 32, 22, 14), (14, 40, 22, 15), (28, 16, 24, 13)], 43660, 0.62, NIGHT[0], 5, 3.4)
    return cv.flip() if flip else cv


def bg(ps: dict[str, Cv]) -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    sky(cv)
    snowridge(cv, [(0, 66), (40, 58), (74, 72), (112, 62), (150, 76), (196, 82), (236, 72), (262, 64), (292, 78), (330, 80), (480, 80)], 43010, 7, (BLUE[1], NIGHT[2], NIGHT[3], NIGHT[4], NIGHT[2]), 26, 0.17)
    tigerback(cv)
    line = snowridge(cv, [(0, 78), (40, 84), (80, 78), (110, 86), (150, 90), (200, 88), (240, 84), (276, 92), (330, 94), (400, 92), (480, 88)], 43020, 5, (NIGHT[2], NIGHT[3], NIGHT[4], BLUE[4], NIGHT[3]), 14, 0.20)
    firs(cv, line, 56, 100, 43030, 5, (6, 11), (NIGHT[1], NIGHT[4], STEEL[4]))
    firs(cv, line, 300, 440, 43031, 6, (6, 12), (NIGHT[1], NIGHT[4], STEEL[4]), 9)
    valley(cv)
    ground(cv)
    camp(cv)
    for px, foot, rx in ((26, 171, 30), (460, 171, 28)):
        castshade(cv, px, foot, rx, 7)
    paste_in(cv, oldpine(False), 0, 0)
    paste_in(cv, oldpine(True), BW - 128, 0)
    for name, px, foot in (("lamp0", *LAMPS[0]), ("lamp1", *LAMPS[1]), ("signpost", 30, 186), ("cairn", 448, 190), ("steamer", 30, 238), ("basket", 74, 237), ("wood", 452, 238), ("mat", 402, 237)):
        one = ps[f"{ID}_{name}"]
        castshade(cv, px, foot - 2, one.w * 0.46, 4)
        standing(cv, one, px, foot)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
WAY = {(5, 6), (5, 7), (5, 8), (6, 8), (6, 9), (5, 9), (6, 6), (6, 7), (6, 10), (6, 11), (6, 12), (5, 10), (5, 11), (5, 12)} | {(i, j) for i in range(7, 15) for j in (6, 9)} | {(13, 7), (13, 8), (14, 7), (14, 8), (14, 10), (14, 11), (14, 12)}
# 이 마당의 몹이 없을 때 세울 밝은 몹, 어두운 몹, 누런 몹, 붉은 몹
GUESTS = (("snowfield", 0), ("roostyard", 1), ("trickfair", 0), ("fortuneyard", 1), ("trickfair", 2), ("roostyard", 2), ("snowfield", 1), ("fortuneyard", 4))


def mob(k: int) -> Image.Image:
    if (OUT / f"mobs_{ID}.png").exists():
        return cell(f"mobs_{ID}.png", 0, k % 4, 48, 48)
    who, row = GUESTS[k % len(GUESTS)]
    return cell(f"mobs_{who}.png", 0, row, 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리. 이 마당의 왕이 아직 없으면 다른 호랑이를 세운다"""
    who = "tolltiger" if (OUT / "boss_tolltiger.png").exists() and (SHEETS / "boss_tolltiger.json").exists() else "flametiger"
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
        ("seat", 11, 3), ("signpost", 5, 3), ("lamp0", 7, 3), ("steamer", 15, 5), ("lamp1", 16, 7), ("cairn", 4, 6), ("wood", 15, 9), ("basket", 3, 9), ("mat", 12, 9), ("cairn", 8, 9), ("lamp1", 8, 5), ("steamer", 12, 10))]
    things.append((chest(False).im, 11, 7))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 6), (9, 7), (6, 6), (7, 8)))]
    things += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (15, 10), (12, 7), (4, 8), (3, 7)))]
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


def battle(back: Cv, king: bool = False) -> Cv:
    """king이 있으면 왕과 몹 셋, 없으면 몹 다섯"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), 32, 61, px, py) for k, (px, py) in enumerate(((198, 176), (196, 226), (132, 138), (128, 206)))]
    if king:
        who.append((*lord(), 336, 200))
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((1, 262, 150), (2, 254, 196), (0, 268, 230))]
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
    cols = ("map", "map_seat", "tiles"), ("battle", "battle_king", "bg", "props")
    ims = {n: Image.open(out / f"{n}.png") for c in cols for n in c}
    gap = 12
    left = max(ims[n].width for n in cols[0])
    big = Image.new("RGB", (left + gap + max(ims[n].width for n in cols[1]), max(sum(ims[n].height + gap for n in c) for c in cols)), NIGHT[0])
    for names, x0 in zip(cols, (0, left + gap)):
        at = 0
        for n in names:
            big.paste(ims[n], (x0, at))
            at += ims[n].height + gap
    big.save(out / "all.png")


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("path", 4)) for i in range(n)} | {f"{ID}_edge{i}" for i in range(1, 16)}
PROP_SIZES = {"cairn": (54, 60), "steamer": (52, 64), "basket": (44, 36), "mat": (52, 32), "signpost": (50, 70), "wood": (52, 42), "lamp0": (38, 62), "lamp1": (38, 62), "seat": SEAT}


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
        preview(battle(back).im, out / "battle.png", 3)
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
