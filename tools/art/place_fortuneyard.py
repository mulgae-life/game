"""복점 마당(fortuneyard)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_fortuneyard.py [미리보기 폴더]
- 출력: public/assets/의 tiles_fortuneyard·props_fortuneyard(png, json)와 bg_fortuneyard.png
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 싸움을 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, save
from place_dunes import cloud, curve, scatter
from place_granary import belly, turned
from place_lanternyard import like, paint
from place_mudflat import ball, standing, wide_bg
from place_pinepass import braid, over
from region_goblin import cell, shade_oval
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ink, lay, mesh, paste_in, rng, tube

STEEL, IVORY, NIGHT, BLUE, ROCK = PAL["steel"], PAL["ivory"], PAL["night"], PAL["blue"], PAL["rock"]
HAIR, DIRT, PAPER, BRASS, RED = PAL["hair"], PAL["dirt"], PAL["paper"], PAL["brass"], PAL["red"]
FIRE, FOX, LACQ, SKIN, ROSE = PAL["fire"], PAL["fox"], PAL["lacquer"], PAL["skin"], PAL["rose"]
TEAL, PURPLE, LEAF, VOID = PAL["teal"], PAL["purple"], PAL["leaf"], PAL["void"]
GLOW, WHITE = PAL["glow"][0], "#ffffff"

ID = "fortuneyard"
SEAT = (160, 146)

# 어두운 색에서 밝은 색 순서
CLOTH = [LACQ[0], RED[0], RED[1], RED[2], RED[3]]
GOLD = [DIRT[0], BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
WOOD = [LACQ[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
BLACKWOOD = [INK, HAIR[0], HAIR[1], HAIR[2], HAIR[3]]
IRON = [NIGHT[0], NIGHT[1], NIGHT[2], STEEL[1], STEEL[2]]
CHINA = [STEEL[2], IVORY[1], IVORY[2], IVORY[3], WHITE]
ONGGI = [LACQ[0], DIRT[0], LACQ[1], SKIN[0], SKIN[1], SKIN[2]]
CLAY = [LACQ[1], SKIN[0], SKIN[1], DIRT[4], SKIN[2]]
STONE = [ROCK[1], ROCK[2], ROCK[4], IVORY[2]]
# 종이등의 빛. 가장자리에서 속으로
LIGHT = [LACQ[4], FIRE[2], FIRE[3], BRASS[3], FIRE[4], WHITE]
# 밤빛을 받은 기와
TILE = [PURPLE[0], VOID[2], PURPLE[1], NIGHT[3], NIGHT[4]]
# 음식의 켜. 저마다 틈, 그늘, 바탕, 밝은 곳
RICE = (IVORY[0], IVORY[2], IVORY[3], WHITE)
PINK = (ROSE[0], ROSE[1], ROSE[2], SKIN[3])
MUGWORT = (LEAF[0], LEAF[1], LEAF[3], LEAF[4])
YELLOW = (BRASS[0], BRASS[1], BRASS[2], BRASS[3])
PERSIMMON = (LACQ[1], FOX[1], FOX[2], FOX[3])
YAKGWA = (LACQ[0], LACQ[2], LACQ[3], FOX[2])
APPLE = (RED[0], RED[1], RED[2], RED[3])
CHESTNUT = (DIRT[1], DIRT[3], PAPER[2], PAPER[3])
VIOLET = (PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4])
# 과일의 꼭지와 그 둘레의 우묵한 자리. 검은 점으로 찍으면 사과가 딸기로 보인다
STEM = {APPLE: (LEAF[3], RED[0]), PERSIMMON: (LEAF[2], LEAF[2]), YELLOW: (DIRT[1], DIRT[1])}

Pt = tuple[float, float]


# ---------------------------------------------------------------- 붓

def lantern(cv: Cv, cx: float, cy: float, rx: float, ry: float, k: int = 0, line: str = INK, tail: int = 0, ribs: int = 7) -> None:
    """둥근 종이등. 살이 위아래로 모이고 속의 불이 아래쪽에서 가장 밝다. k가 바뀌면 불빛이 숨을 쉰다"""
    x, y = mesh(cv.w, cv.h)
    sx, sy = (x - cx) / rx, (y - cy) / ry
    m = np.abs(sx) ** 2.1 + np.abs(sy) ** 2.4 < 1
    g = 1 - np.hypot(sx * 0.95 + (0.10 if k else -0.06), sy * 0.85 - 0.16)
    lev = 0.5 + g * (5.8 if k else 5.0)
    if rx >= 6:
        a = np.arcsin(np.clip(sx / np.sqrt(np.clip(1 - np.abs(sy) ** 2.4, 0.05, 1)), -1, 1)) / math.pi * ribs
        lev = lev - (np.abs(a - np.round(a)) < 0.13) * 1.1
    one = like(cv)
    lay(one, clean(np.clip(np.floor(lev), 0, 5), 1) if rx >= 6 else np.clip(np.floor(lev), 0, 5), LIGHT, m)
    over(cv, one, line)
    # 위아래를 문 나무 테와 술
    w, t, b = max(1, round(rx * 0.42)), round(cy - ry), round(cy + ry)
    h = 2 if rx >= 6 else 1
    one = like(cv)
    for yy in (t - h, b - h + 1):
        one.rect(round(cx) - w, yy, w * 2 + 1, h, RED[1]).rect(round(cx) - w, yy, w, 1, BRASS[2])
    if tail:
        c = round(cx)
        one.rect(c, b + 1, 1, 2, BRASS[2]).rect(c - 1, b + 3, 3, tail - 2, RED[2]).rect(c + 1, b + 3, 1, tail - 2, RED[1]).px(c - 1, b + 3, BRASS[3])
    over(cv, one, line)


def garland(cv: Cv, pts: Sequence[Pt], at: Sequence[float], r: float, line: str, tail: int = 0, rope: str = PAPER[1]) -> None:
    """등을 매단 줄. at은 줄 위의 자리(0~1)"""
    way = curve(pts, 12)
    cv.line([(round(a), round(b) + 1) for a, b in way], line).line([(round(a), round(b)) for a, b in way], rope)
    for i, t in enumerate(at):
        a, b = way[round(t * (len(way) - 1))]
        lantern(cv, round(a), round(b) + r + 2, r, r * 0.98, i % 2, line, tail)


def pile(cv: Cv, cx: float, foot: float, half: float, rows: int, rh: float, n: float, pick: Callable[[int, int], Sequence[str]], slab: bool = False, taper: float = 0.0, line: str = INK, lid: Sequence[str] | None = None) -> float:
    """둥글게 돌려 쌓은 고임. n은 앞에 보이는 낱개 수, pick(켜, 차례)이 낱개의 빛깔을 정한다. 꼭대기의 y를 돌려준다"""
    x, y = mesh(cv.w, cv.h)
    dip = half * 0.17
    v0 = foot - y
    wide = (half + 0.5) * (1 - taper * np.clip(v0 / (rows * rh), 0, 1))
    s = np.clip((x - cx) / wide, -1, 1)
    v = v0 - dip + np.sqrt(1 - s * s) * dip
    row = np.floor(v / rh)
    m = (np.abs(x - cx) <= wide) & (row >= 0) & (row < rows)
    a = np.arcsin(s) / math.pi * n + (0.5 if not slab else 0.0) * (row % 2) + 40
    col = np.floor(a)
    f, g = a - col - 0.5, v / rh - row - 0.5
    if slab:
        lev = 2.5 - s * 1.2 + (g > 0.18) * 0.9 - (g < -0.24) * 1.3 - (np.abs(f) > 0.42) * 0.8
    else:
        # 낱개마다 왼쪽 위에 빛이 맺힌다. 틈이 얕으면 새끼를 꼰 것처럼 보인다
        lev = 2.4 - s * 0.7 - f * 1.5 + g * 1.7 + (np.hypot(f + 0.18, g - 0.16) < 0.17) * 1.0
        lev = np.where(np.hypot(f * 1.96, g * 1.96) > 0.99, 0, np.clip(lev, 1, 3))
    one = like(cv)
    lev = np.clip(np.floor(lev), 0, 3)
    for r_, c in {(int(p), int(q)) for p, q in zip(row[m], col[m])}:
        piece, ramp = m & (row == r_) & (col == c), pick(r_, c)
        lay(one, lev, list(ramp), piece)
        if not slab and rh > 5 and ramp in STEM:
            i, j = round(cx + half * math.sin(np.clip((c + 0.5 - 40 - 0.5 * (r_ % 2)) * math.pi / n, -1.5, 1.5))), round(foot - (r_ + 0.74) * rh)
            # 옆으로 돌아간 과일의 꼭지는 테두리에 묻힌다
            if abs(i - cx) < half * 0.8 and 0 <= j < cv.h and 0 < i < cv.w - 1 and piece[j, i]:
                one.px(i - 1, j, STEM[ramp][1]).px(i + 1, j, STEM[ramp][1]).px(i, j, STEM[ramp][0])
    top = foot - rows * rh
    if lid:
        q = np.hypot((x - cx) / (half * (1 - taper)), (y - top - 0.5) / (dip + 1.2))
        lay(one, (q < 0.72) + 0.0 - (y > top + 1) * 0 + 1, list(lid[1:]), (q < 1) & (y <= top + 1.6))
    over(cv, one, line)
    return top


def stand(cv: Cv, cx: int, foot: int, half: int, line: str = INK, ramp: Sequence[str] = GOLD) -> None:
    """굽 달린 굄새. 윗면은 foot-4에 있다"""
    one = like(cv)
    one.rect(cx - half, foot - 4, half * 2 + 1, 2, ramp[3]).rect(cx - half, foot - 4, half, 1, ramp[4]).rect(cx + half // 2, foot - 3, half - half // 2, 1, ramp[2])
    one.rect(cx - 2, foot - 2, 5, 2, ramp[2]).rect(cx - 2, foot - 2, 2, 2, ramp[3]).rect(cx - half // 2 - 1, foot, half // 2 * 2 + 3, 1, ramp[2])
    over(cv, one, line)


def blossom(cv: Cv, cx: int, foot: int, c: Sequence[str] = PINK, line: str = INK) -> None:
    """고임 꼭대기에 꽂는 종이꽃. 7x7"""
    one = like(cv)
    one.grid(cx - 3, foot - 6, [".hh.mm.", "hhmhmmm", "hmmymml", ".myyym.", "hmmymml", ".mm.ll.", "...g..."], {"h": c[3], "m": c[2], "l": c[1], "y": BRASS[3], "g": LEAF[2]})
    over(cv, one, line)


def bowl(cv: Cv, cx: float, foot: float, half: float, tall: float, ramp: Sequence[str] = CHINA, full: str | None = None, line: str = INK, band: str | None = None) -> None:
    """사발. full이 있으면 떡국이 담겼다"""
    one = like(cv)
    turned(one, cx, [(foot - tall, half), (foot - tall * 0.55, half * 0.92), (foot - 2, half * 0.5), (foot - 1, half * 0.46), (foot, half * 0.5)], list(ramp), 31001, 0.4, 0.2)
    t = round(foot - tall)
    if band:
        one.rect(round(cx - half * 0.93) + 1, t + 2, round(half * 1.7), 1, band)
    x, y = mesh(cv.w, cv.h)
    q = np.hypot((x - cx) / (half + 0.4), (y - t) / max(1.2, half * 0.26))
    lay(one, x * 0, [ramp[-1]], q <= 1)
    lay(one, x * 0, [full or ramp[1]], np.hypot((x - cx) / (half - 1), (y - t) / max(0.9, half * 0.26 - 0.8)) <= 1)
    if not full and half >= 6:
        lay(one, x * 0, [ramp[0]], (np.hypot((x - cx) / (half - 1.4), (y - t) / max(0.9, half * 0.26 - 0.8)) <= 1) & (x < cx - half * 0.1) & (y <= t))
    over(cv, one, line)


def sang(cv: Cv, cx: int, top: int, half: int, foot: int, ramp: Sequence[str], seed: int, trim: str | None = None) -> None:
    """개다리소반. 다리가 밖으로 휘었다가 발끝이 안으로 말린다"""
    n = len(ramp)
    for k in (-1, 1):
        one = like(cv)
        tube(one, [(cx + k * (half * 0.52), top + 4, 1.2), (cx + k * (half * 0.55), foot - 3, 1.2)], list(ramp[:3]), seed + 5, 0.2)
        over(cv, one)
    for k in (-1, 1):
        one = like(cv)
        hh = foot - top
        tube(one, [(cx + k * (half - 4), top + 4, 2.2), (cx + k * (half - 1.6), top + 3 + hh * 0.35, 1.9), (cx + k * (half - 3.6), foot - 3, 1.4), (cx + k * (half - 2), foot - 1, 1.6)], list(ramp), seed + k, 0.3)
        over(cv, one)
    one = like(cv)
    # 구름 모양으로 깎은 운각
    for i in range(cx - half + 3, cx + half - 2):
        h = 3 + round(1.4 * abs(math.sin((i - cx) * math.pi / max(6, half * 0.66))))
        one.rect(i, top + 3, 1, h, ramp[n - 3]).px(i, top + 2 + h, ramp[1])
    over(cv, one)
    one = like(cv)
    one.rect(cx - half, top, half * 2 + 1, 3, ramp[n - 2]).rect(cx - half + 1, top - 1, half * 2 - 1, 1, ramp[n - 1]).rect(cx - half, top + 2, half * 2 + 1, 1, ramp[n - 4 if n > 4 else 0]).rect(cx + half // 2, top, half - half // 2, 1, ramp[n - 3])
    if trim:
        for i in range(cx - half + 2, cx + half - 1, 4):
            one.px(i, top + 1, trim)
    over(cv, one)


def pouch(cv: Cv, cx: int, top: int, r: int, ramp: Sequence[str], line: str = INK) -> None:
    """복주머니. 조인 입구에 금실 매듭, 배에 엽전 무늬"""
    one = like(cv)
    w = max(2, round(r * 0.62))
    one.poly([(cx - w, top), (cx + w, top), (cx + w - 1, top + 4), (cx - w + 1, top + 4)], ramp[2]).rect(cx - w, top, w, 1, ramp[3])
    for i in range(cx - w + 1, cx + w, 2):
        one.rect(i, top + 1, 1, 3, ramp[1])
    x, y = mesh(cv.w, cv.h)
    cy = top + 4 + r * 0.95
    d = np.hypot((x - cx) / (r + 0.4), (y - cy) / (r * 0.95 + 0.4))
    lay(one, clean(np.clip(np.floor(2.6 - (x - cx) / r * 1.1 - (y - cy) / r * 1.0), 0, 4), 1), list(ramp), (d < 1) & (y > top + 2))
    one.rect(cx - w, top + 3, w * 2 + 1, 1, BRASS[2]).px(cx - w, top + 3, BRASS[3])
    if r >= 5:
        q = np.hypot(x - cx, y - cy - 0.5)
        lay(one, (x < cx) + 0.0, [BRASS[1], BRASS[2]], (q < r * 0.52) & (q > 0.9))
        one.px(cx, round(cy), ramp[0])
    over(cv, one, line)


# ---------------------------------------------------------------- 타일

def mat(var: int, plain: bool = False) -> Cv:
    """등불에 물든 멍석. 비스듬한 올이 줄마다 엇갈리고, 닳아 올이 흐려진 자리가 번호마다 다르다"""
    cv = Cv(T, T).rect(0, 0, T, T, DIRT[3])
    x, y = mesh(T, T)
    slant = np.where(np.floor(y / 4) % 2 == 0, x + y % 4, x - y % 4) % 6
    lay(cv, x * 0, [SKIN[1]], (slant >= 1) & (slant < 4))
    # 밝은 올은 번호마다 한둘만 둔다. 많으면 넓게 깔았을 때 24px마다 세로로 뭉쳐 보인다
    for j, (a, b, i) in enumerate(scatter(31101, var, 5.0, 7, 3, 9 + var % 3)):
        for k in range(4 + i % 4):
            cv.px(a + k, b + (k // 2 if (b // 4) % 2 else 2 - k // 3), DIRT[4] if j < 1 + var % 2 else PAPER[0])
    for a, b, i in scatter(31103, var, 7.0, 6, 3, 3 + var % 3):
        for k in range(3 + i % 3):
            cv.px(a + k, b + (k // 2 if i % 2 else 1 - k // 3), HAIR[3])
    if plain:
        return cv
    if var == 2:
        cv.dots([(9, 11), (10, 11), (11, 12), (12, 12), (13, 13), (14, 13)], PAPER[1]).dots([(10, 12), (12, 13)], DIRT[2])
    elif var == 4:
        cv.dots([(6, 16), (7, 16), (8, 15), (9, 15), (10, 14)], PAPER[1]).dots([(15, 6), (16, 7), (17, 7)], PAPER[1])
    return cv


def extra(var: int) -> Cv:
    cv = mat(6 + var, plain=True)
    if var == 0:
        # 쏟아진 콩 셋과 엎어질 뻔한 빈 종지
        for a, b in ((3, 14), (7, 19), (17, 18)):
            cv.grid(a, b, [".hh.", "hmmd", "mmkd", ".dd."], {"h": PAPER[3], "m": BRASS[2], "d": BRASS[0], "k": LACQ[1]})
            cv.rect(a + 1, b + 4, 3, 1, DIRT[1])
        cv.grid(8, 5, [
            "..hhhhhh..",
            ".hsssssdh.",
            "hssdddddsh",
            "wbhssssdbd",
            "wwhhbbhddd",
            ".wmmmmddd.",
            "..mmmddd..",
            "...kkkk...",
        ], {"h": WHITE, "s": IVORY[1], "w": IVORY[3], "m": IVORY[2], "d": STEEL[2], "b": BLUE[3], "k": DIRT[1]})
        cv.dots([(18, 8), (19, 9), (18, 10), (17, 12)], DIRT[1])
        return cv
    # 점괘 막대 하나. 끝을 붉게 칠했고 글자 대신 금만 셋
    for k in range(16):
        a, b = 4 + k, 15 - round(k * 0.45)
        cv.px(a, b + 3, DIRT[1])
        cv.rect(a, b, 1, 3, PAPER[3]).px(a, b + 2, DIRT[4])
        if k > 11:
            cv.rect(a, b, 1, 2, RED[2]).px(a, b + 2, RED[1])
        if k in (3, 6, 9):
            cv.px(a, b + 1, LACQ[1])
    return cv


def yard(var: int, plain: bool = False) -> Cv:
    """멍석 사이로 드러난 저녁 마당의 흙"""
    cv = Cv(T, T).rect(0, 0, T, T, HAIR[3])
    # 옆 타일로 넘어가는 자국은 모든 번호가 같다. 없으면 타일 사이가 비어 세로줄이 선다
    for a, b, ln in ((20, 4, 8), (21, 12, 6), (19, 19, 8)):
        for k in range(ln):
            cv.px((a + k) % T, b, ROCK[3])
    for a, b, i in scatter(31201, var, 6.0, 8, 2, 6 + var % 2):
        ln = 4 + i % 4
        cv.rect(a, b, ln, 1, ROCK[3])
        if i % 2:
            cv.rect(a + 1, b + 1, ln - 1, 1, ROCK[3])
    for a, b, i in scatter(31203, var, 8.0, 4, 2, 3):
        cv.rect(a, b, 2 + i % 2, 1, ROCK[4])
    if var == 2 and not plain:
        cv.rect(14, 8, 3, 2, IVORY[1]).rect(14, 10, 3, 1, HAIR[2])
    return cv


def yard_edge(mask: int) -> Cv:
    """멍석의 끝. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽이 멍석과 맞닿는다. 붉은 천으로 마무른 테가 돈다"""
    cv, over_ = yard(mask % 4, plain=True), mat(mask % 6, plain=True)
    x, y = mesh(T, T)
    near = np.full(x.shape, 99.0)
    for bit, d in ((1, y), (2, T - 1 - x), (4, T - 1 - y), (8, x)):
        if mask & bit:
            near = np.minimum(near, d)
    for bits, (cx, cy) in ((3, (T - 1, 0)), (6, (T - 1, T - 1)), (12, (0, T - 1)), (9, (0, 0))):
        if mask & bits == bits:
            near = np.minimum(near, np.maximum(0, np.hypot(x - cx, y - cy) - 3.6))
    on = near < 5
    lay(cv, x * 0, [HAIR[2]], ~on & ((np.roll(on, 1, 0) & (y > 0)) | (np.roll(on, 1, 1) & (x > 0))))
    cv.paste(Image.fromarray(np.where(on[:, :, None], np.array(over_.im), 0).astype(np.uint8), "RGBA"), 0, 0)
    lay(cv, np.floor(((x + y) % 6) / 5), [RED[1], BRASS[1]], on & (near >= 3))
    lay(cv, x * 0, [DIRT[2]], on & (near >= 2) & (near < 3))
    return cv


def wall_top(var: int) -> Cv:
    """위에서 내려다본 잔칫집의 처마. 배경의 큰 집과 같은 자줏빛 기와이고, 골의 간격은 앞면 맨 위의 막새와 맞는다"""
    cv = Cv(T, T).rect(0, 0, T, T, PURPLE[0])
    r = rng(31301, var)
    # 짧은 수키와의 이음매를 줄마다 어긋나게 둔다. 곧은 골이 길게 이어지면 배관으로 보인다
    for i, off in enumerate((0, 5, 2, 7)):
        a = i * 6
        for j in range(3):
            b, tone = off + j * 8, r.random()
            # 아래 타일로 넘어가는 기와는 두 번호의 빛깔이 같다
            tone = (0.3, 0.7, 0.3, 0.7)[i] if b + 8 > T else tone
            # 볕이 아니라 등불만 받는 저녁 지붕이라 절반은 어둠에 묻힌다. 모두 밝히면 줄무늬가 선다
            for k in range(1, 8):
                if tone > 0.42:
                    cv.px(a + 1, (b + k) % T, PURPLE[1] if tone > 0.8 and 1 < k < 5 else VOID[2]).px(a + 2, (b + k) % T, VOID[2])
                if tone > 0.42 or k < 3:
                    cv.px(a + 4, (b + k) % T, VOID[1])
            cv.rect(a + 1, b % T, 3, 1, VOID[1])
        cv.px(a + 5, (off + 3) % T, VOID[1]).px(a + 5, (off + 15) % T, VOID[1])
    return cv


def wall_column(var: int) -> tuple[Cv, Cv]:
    """잔칫집의 앞면 두 칸(24x48). 붉은 기둥은 칸의 양 끝에서 반씩 이어지고 휘장이 기둥마다 묶였다"""
    h = T * 2
    cv = Cv(T, h).rect(0, 0, T, h, LACQ[1])
    x, y = mesh(T, h)
    n = fbm(x, y, 5, 5, 31400 + var, 2) - 0.5
    inner = (x >= 3) & (x < 21)
    if var == 0:
        # 불을 환히 켠 띠살문
        d = np.hypot((x - 11.5) / 11, (y - 20) / 15)
        lay(cv, clean(np.clip(np.floor(3.6 - d * 2.6 + n), 0, 3), 1), [FOX[2], FIRE[3], BRASS[3], FIRE[4]], inner & (y >= 7) & (y < 29))
        for a in (3, 7, 11, 12, 16, 20):
            cv.rect(a, 7, 1, 22, LACQ[2])
        for b in (14, 16, 23, 25):
            cv.rect(3, b, 18, 1, LACQ[2])
    elif var == 1:
        # 회벽에 매단 곶감 두 줄과 메주 한 덩이
        lay(cv, clean(np.clip(np.floor(2.4 - (y - 8) / 16 + n * 1.4), 0, 2), 1), [PAPER[0], PAPER[1], PAPER[2]], inner & (y >= 7) & (y < 29))
        for a, top in ((5, 10), (10, 12)):
            cv.rect(a, 6, 1, 21, DIRT[0])
            for b in range(top, top + 14, 5):
                cv.grid(a - 2, b, [".lgl.", "hoood", "hoodd", "ooodd", ".ddd."], {"l": LEAF[1], "g": LEAF[2], "h": FOX[3], "o": FIRE[2], "d": FOX[1]})
        # 메주. 밝은 끈을 열십자로 두르면 창으로 보여 아랫도리만 감는다
        cv.line([(16, 15), (17, 10), (19, 15)], PAPER[3]).rect(13, 15, 8, 9, DIRT[0]).rect(13, 15, 7, 8, DIRT[1]).rect(13, 15, 7, 1, DIRT[3]).rect(13, 16, 1, 6, DIRT[2]).rect(14, 20, 6, 1, PAPER[1]).dots([(16, 17), (18, 18), (15, 22)], LACQ[0]).dots([(15, 16), (18, 16)], DIRT[3])
        cv.rect(14, 24, 6, 1, PAPER[0])
    else:
        # 금박 병풍에 단 복주머니
        for k, a in enumerate((3, 9, 15)):
            cv.rect(a, 7, 6, 22, BRASS[1] if k == 1 else BRASS[2]).rect(a + 5, 7, 1, 22, BRASS[0]).rect(a, 25, 6, 4, RED[1] if k != 1 else RED[0])
        cv.dots([(4, 11), (5, 10), (17, 21), (18, 22), (16, 12), (4, 22)], BRASS[3])
        cv.rect(11, 6, 1, 4, RED[3]).rect(12, 6, 1, 4, RED[1])
        one = Cv(T, h)
        pouch(one, 12, 9, 6, CLOTH, LACQ[0])
        cv.paste(one.outline(LACQ[0]), 0, 0)
        cv.rect(8, 23, 1, 3, BRASS[3]).rect(16, 23, 1, 3, BRASS[2])
    # 문지방과 툇마루
    cv.rect(0, 29, T, 1, DIRT[4]).rect(0, 30, T, 2, DIRT[2]).rect(0, 32, T, 1, LACQ[0])
    lay(cv, clean(np.clip(np.floor(1.6 + n * 1.6 - (y - 33) / 8), 0, 2), 1), [LACQ[0], LACQ[1], LACQ[2]], (y >= 33) & (y < 42))
    # 마루 밑에 놓인 것
    if var == 0:
        for a in (5, 14):
            cv.rect(a, 34, 6, 7, LACQ[2]).rect(a, 34, 6, 1, LACQ[4]).rect(a, 34, 1, 7, LACQ[3]).rect(a + 2, 36, 2, 3, LACQ[0])
    elif var == 1:
        for a, r_ in ((5, 7), (14, 6)):
            cv.rect(a + 1, 41 - r_, r_ - 1, r_, SKIN[0]).rect(a, 42 - r_, r_ + 1, r_ - 2, SKIN[0]).rect(a + 1, 42 - r_, 1, r_ - 2, SKIN[1]).rect(a + r_ - 1, 42 - r_, 2, r_ - 2, DIRT[0]).rect(a + 1, 40 - r_, r_ - 1, 1, SKIN[2])
    else:
        # 방석 두 채
        for b, c in ((38, (TEAL[0], TEAL[1], TEAL[2])), (34, (PURPLE[1], PURPLE[2], PURPLE[3]))):
            cv.rect(6, b, 13, 4, c[1]).rect(6, b, 12, 1, c[2]).rect(6, b + 3, 13, 1, c[0]).px(6, b + 1, BRASS[2]).px(18, b + 1, BRASS[2])
    # 댓돌
    for j, c in enumerate((IVORY[1], ROCK[4], ROCK[3], ROCK[3], ROCK[2], ROCK[1])):
        cv.rect(0, 42 + j, T, 1, c)
    cut = (15, 6, 11)[var]
    cv.rect(cut, 43, 1, 4, ROCK[1]).rect(cut + 1, 43, 1, 3, ROCK[4])
    # 기둥. 칸의 양 끝에 반씩
    for a, c in ((0, RED[2]), (1, RED[1]), (2, LACQ[0]), (21, LACQ[1]), (22, RED[3]), (23, RED[2])):
        cv.rect(a, 5, 1, 37, c)
    for a, c in ((0, BRASS[2]), (1, BRASS[1]), (22, BRASS[3]), (23, BRASS[2])):
        cv.rect(a, 27, 1, 2, c).rect(a, 40, 1, 2, ROCK[4])
    # 처마 끝과 휘장. 기둥에서 높고 가운데서 처진다
    t = np.abs(x - 11.5) / 11.5
    hem = np.round(9.6 + 2.4 * t ** 2.0) if var == 1 else np.round(12.4 - 6.2 * t ** 2.2)
    fold = np.sin((x - 11.5) * 1.05 + np.sign(x - 11.5) * (y - 3) * 0.35)
    lay(cv, x * 0, [LACQ[0]], (y >= 3) & (y <= hem + 2) & inner)
    lay(cv, np.clip(np.floor(2.3 + fold * 1.1 - (y < 5) * 1.0), 1, 4), CLOTH, (y >= 3) & (y <= hem))
    lay(cv, np.floor((x % 3) / 2), [BRASS[2], BRASS[1]], (y == hem + 1))
    # 기둥마다 묶은 금빛 매듭
    for a in (0, 1, 22, 23):
        cv.rect(a, 5, 1, 3, BRASS[3] if a in (22, 23) else BRASS[2]).px(a, 8, BRASS[0])
    cv.rect(0, 9, 1, 5, RED[3]).rect(23, 9, 1, 5, RED[3]).rect(1, 9, 1, 4, RED[1]).rect(22, 9, 1, 4, RED[1])
    for j, c in enumerate((PURPLE[1], VOID[2], INK)):
        cv.rect(0, j, T, 1, c)
    for a in range(1, T, 6):
        cv.rect(a, 0, 3, 1, NIGHT[4]).rect(a, 1, 3, 1, NIGHT[3])
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": mat(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": yard(i) for i in range(4)} | {f"edge{i}": yard_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

def tables() -> Cv:
    """상 위에 상을 쌓은 것. 상마다 먹다 남은 접시가 끼어 있고 맨 위에 주전자가 얹혔다"""
    cv = Cv(54, 66)
    sang(cv, 26, 43, 24, 64, LACQ, 31510, BRASS[2])
    sang(cv, 29, 27, 18, 42, BLACKWOOD, 31520, ROSE[2])
    bowl(cv, 29, 42, 5, 6, CHINA, FOX[2])
    bowl(cv, 6, 42, 4, 5, GOLD[1:], RED[2])
    sang(cv, 25, 14, 12, 26, WOOD, 31530)
    bowl(cv, 25, 26, 4, 5, CHINA, LEAF[3])
    bowl(cv, 42, 26, 4, 5, GOLD[1:], IVORY[3])
    # 놋주전자. 뚜껑이 비뚜름하다
    one = like(cv)
    turned(one, 25, [(5, 3), (7, 5), (10, 6), (13, 4.6)], GOLD, 31540, 0.3, 0.4, 0.6)
    one.line([(31, 9), (34, 6), (35, 5)], BRASS[2], 2).px(35, 5, BRASS[3])
    over(cv, one)
    one = like(cv)
    one.line([(20, 7), (21, 2), (28, 2), (30, 6)], BRASS[1]).rect(22, 4, 7, 1, BRASS[3]).rect(24, 3, 2, 1, RED[2])
    over(cv, one)
    return ink(cv)


def pots() -> Cv:
    """부뚜막에 건 가마솥 둘. 하나는 뚜껑을 덮었고 하나에서는 떡국이 끓는다"""
    cv = Cv(58, 52)
    x, y = mesh(cv.w, cv.h)
    # 흙으로 쌓은 부뚜막
    n = fbm(x, y, 5, 4, 31601, 2) - 0.5
    body = (np.abs((x - 28.5) / 27) ** 6 + np.abs((y - 38) / 12.5) ** 6 < 1)
    paint(cv, 2.6 - (x - 28) / 27 * 0.9 - (y - 34) / 12 * 0.7 + n * 1.8 + (y < 29) * 1.2, CLAY, body)
    for cx in (15, 42):
        m = (np.hypot((x - cx) / 7.4, (y - 44) / 9.4) < 1) & (y < 50)
        paint(cv, x * 0, [LACQ[0]], m)
        q = np.hypot((x - cx) / 6.2, (y - 48) / 9)
        paint(cv, 4.4 - q * 4.2 + (fbm(x, y, 2.4, 4, 31602 + cx, 2) - 0.5) * 2.4, [FIRE[0], FIRE[1], FIRE[2], FIRE[3], FIRE[4]], m & (q < 0.96), None)
        one = like(cv)
        tube(one, [(cx - 5, 48, 1.5), (cx + 6, 46, 1.5)], WOOD, 31604, 0.3)
        over(cv, one, LACQ[0])
    for cx, lid in ((15, True), (42, False)):
        one = like(cv)
        d = np.hypot((x - cx) / 11.6, (y - 22) / 11)
        lay(one, clean(np.clip(np.floor(3.0 - (x - cx) / 11 * 1.7 - (y - 23) / 11 * 1.2), 0, 4), 1), IRON, (d < 1) & (y >= 19) & (y < 32))
        over(cv, one)
        one = like(cv)
        one.rect(cx - 13, 20, 27, 3, IRON[2]).rect(cx - 13, 20, 18, 1, STEEL[2]).rect(cx - 12, 22, 25, 1, IRON[1])
        over(cv, one)
        one = like(cv)
        if lid:
            one.poly([(cx - 11, 19), (cx - 8, 15), (cx + 8, 15), (cx + 11, 19)], DIRT[3]).line([(cx - 8, 15), (cx + 8, 15)], DIRT[5]).line([(cx - 11, 19), (cx + 11, 19)], DIRT[1])
            for a in (cx - 4, cx + 3):
                one.rect(a, 16, 1, 3, DIRT[2])
            one.rect(cx - 3, 11, 7, 3, DIRT[2]).rect(cx - 3, 11, 7, 1, DIRT[4])
        else:
            one.oval(cx - 11, 16, 23, 6, IVORY[3]).rect(cx - 6, 20, 12, 1, IVORY[2])
            for a, b in ((-7, 18), (-2, 17), (4, 18), (0, 19)):
                one.rect(cx + a, b, 3, 1, WHITE).px(cx + a + 1, b + 1, IVORY[1])
            one.dots([(cx - 4, 19), (cx + 2, 18), (cx + 7, 19)], LEAF[2]).dots([(cx - 3, 18), (cx + 3, 20)], BRASS[2])
        over(cv, one)
    # 국자
    one = like(cv)
    tube(one, [(49, 18, 1.0), (54, 5, 1.2)], WOOD[1:], 31608, 0.2)
    over(cv, one)
    ink(cv)
    # 두 줄기를 나란히 세우면 볏 달린 닭으로 보이므로 한 줄기를 비스듬히 흘린다
    for i, (a, b, r_) in enumerate(((40, 14, 1.8), (38, 11, 2.2), (39, 8, 2.8), (43, 4, 3.0))):
        cloud(cv, [(a, b, r_)], 15, 31620 + i, (STEEL[3], STEEL[4], IVORY[3], WHITE))
    return cv


def bowls() -> Cv:
    """설거지할 그릇의 탑. 거품 인 함지에서 솟아 비뚤비뚤 기울었다"""
    cv = Cv(36, 62)
    x, y = mesh(cv.w, cv.h)
    foot = 50
    for i, (dx, r_, brass) in enumerate(((0, 10, 0), (-1, 9, 1), (1, 9, 0), (2, 8, 0), (0, 8, 1), (-2, 8, 0), (-1, 7, 0), (1, 7, 1), (2, 6, 0))):
        bowl(cv, 17 + dx, foot, r_, 7, GOLD[1:] if brass else CHINA, band=None if brass else (BLUE[3], TEAL[2], ROSE[1])[i % 3])
        foot -= 5
    # 꼭대기에 꽂힌 숟가락
    one = like(cv)
    one.line([(20, 5), (25, 1)], BRASS[2]).rect(24, 1, 3, 3, BRASS[3]).px(26, 3, BRASS[1])
    over(cv, one)
    # 나무 함지와 거품
    one = like(cv)
    turned(one, 17.5, [(46, 15.5), (53, 14.6), (60, 12)], WOOD[1:], 31701, 0.1, 0.9)
    lay(one, np.clip(2.4 - (x - 17) / 9, 0, 3), [STEEL[0], STEEL[1], STEEL[2], STEEL[3]], alpha(one) & (y >= 54) & (y < 56))
    over(cv, one)
    for i, (a, b, r_) in enumerate(((5, 46, 3.4), (10, 47, 3.0), (15, 48, 2.6), (21, 47, 3.2), (26, 46, 3.6), (30, 47, 2.6))):
        ball(cv, a, b, r_, r_ * 0.86, [STEEL[3], STEEL[4], WHITE, WHITE], 31710 + i, 0.4, 0.1, STEEL[2])
    return ink(cv)


def cakes() -> Cv:
    """떡과 과일을 괸 고임상"""
    cv = Cv(48, 58)
    x, y = mesh(cv.w, cv.h)
    # 붉은 상보를 덮은 상
    one = like(cv)
    one.poly([(3, 41), (44, 41), (46, 54), (1, 54)], WHITE)
    m = alpha(one)
    fold = np.sin((x - 24) * 0.62) * 1.0 + np.sin((x - 24) * 0.27 + 1) * 0.6
    paint(cv, 2.6 + fold * 0.9 - (x - 20) / 26 - (y - 44) / 12, CLOTH, m)
    lay(cv, np.floor((x % 4) / 2), [BRASS[1], BRASS[3]], m & (y >= 52))
    for k in (5, 41):
        cv.rect(k, 55, 3, 2, LACQ[2]).rect(k, 55, 1, 2, LACQ[3])
    one = like(cv)
    one.rect(2, 38, 44, 4, RED[2]).rect(2, 38, 30, 1, RED[3]).rect(2, 41, 44, 1, RED[0])
    over(cv, one)
    stand(cv, 24, 38, 9)
    top = pile(cv, 24, 33, 8, 6, 4, 3, lambda r_, c: (RICE, PINK, MUGWORT, YELLOW)[r_ % 4], True, lid=YELLOW)
    blossom(cv, 24, round(top) + 1, PINK)
    stand(cv, 10, 40, 7)
    top = pile(cv, 10, 35, 6.6, 3, 5.4, 3, lambda r_, c: APPLE, taper=0.3, lid=APPLE)
    blossom(cv, 10, round(top) + 1, YELLOW)
    stand(cv, 38, 40, 7)
    top = pile(cv, 38, 35, 6.6, 4, 5, 3, lambda r_, c: PERSIMMON, taper=0.2, lid=PERSIMMON)
    blossom(cv, 38, round(top) + 1, RICE)
    return ink(cv)


def jori(cv: Cv, cx: float, top: float, s: float, seed: int, cols: Sequence[str]) -> None:
    """복조리. 위에 자루, 아래로 벌어진 삼각 바구니. 엮은 결이 빗겨 엇갈린다"""
    x, y = mesh(cv.w, cv.h)
    one = like(cv)
    tube(one, [(cx, top, 1.3), (cx, top + 9 * s, 1.5)], [DIRT[1], PAPER[0], PAPER[2], PAPER[3]], seed, 0.3)
    over(cv, one)
    v = (y - top - 7 * s) / (15 * s)
    half = np.where(v < 0.72, 1.4 + 6.8 * s * np.clip(v / 0.72, 0, 1) ** 0.75, 8.2 * s * np.sqrt(np.clip(1 - ((v - 0.72) / 0.30) ** 2, 0, 1)))
    m = (v >= 0) & (v <= 1.02) & (np.abs(x - cx) <= half)
    # 가운데에서 갈비뼈처럼 빗겨 내려가는 댓살이 오목한 속으로 모인다
    ribs = np.floor((y + np.abs(x - cx) * 0.8) / 2) % 2
    lev = 2.9 - ribs * 1.4 - (x - cx) / (8 * s) * 0.8 + (np.abs(x - cx) < 0.6) * 1.2
    one = like(cv)
    lay(one, np.clip(np.floor(lev), 0, 4), [DIRT[1], DIRT[2], PAPER[1], PAPER[2], PAPER[3]], m)
    # 휘어 두른 굵은 테
    rim_ = m & ((np.abs(x - cx) > half - 2) | (v > 0.86))
    lay(one, ((x + y) % 4 < 2) + 0.0 + (x < cx), [DIRT[2], PAPER[1], PAPER[3]], rim_)
    lay(one, x * 0, [DIRT[0]], m & ~rim_ & (np.abs(x - cx) > half - 3) | (m & ~rim_ & (v > 0.80)))
    over(cv, one)
    one = like(cv)
    c, t = round(cx), round(top + 6 * s)
    one.rect(c - 2, t, 5, 3, cols[1]).rect(c - 2, t, 5, 1, cols[2]).line([(c - 2, t + 3), (c - 4, t + 9)], cols[1]).line([(c + 2, t + 3), (c + 4, t + 8)], cols[1])
    over(cv, one)


def sieves() -> Cv:
    """복조리를 단 기둥"""
    cv = Cv(48, 68)
    one = like(cv)
    tube(one, [(24, 6, 2.2), (24, 62, 2.6)], LACQ, 31801, 0.4)
    over(cv, one)
    one = like(cv)
    tube(one, [(3, 9, 1.8), (44, 9, 1.8)], LACQ, 31802, 0.4)
    over(cv, one)
    one = like(cv)
    one.oval(21, 1, 7, 7, BRASS[2]).oval(22, 2, 3, 3, BRASS[3]).rect(21, 7, 7, 1, BRASS[0])
    over(cv, one)
    for a in (3, 44):
        one = like(cv)
        one.rect(a - 1, 7, 3, 5, BRASS[2]).rect(a - 1, 7, 1, 5, BRASS[3])
        over(cv, one)
    jori(cv, 35, 9, 1.3, 31805, (LEAF[1], LEAF[3], LEAF[4]))
    jori(cv, 13, 9, 1.45, 31804, (RED[1], RED[2], RED[3]))
    # 기둥에 묶은 금빛 매듭과 색실 술. 두 갈래로 내리면 바지로 보인다
    one = like(cv)
    one.rect(21, 45, 7, 3, BRASS[2]).rect(21, 45, 4, 1, BRASS[3]).rect(21, 47, 7, 1, BRASS[0])
    one.poly([(22, 48), (26, 48), (28, 57), (21, 57)], BLUE[3]).rect(22, 49, 1, 8, BLUE[4]).rect(26, 50, 1, 7, BLUE[2]).rect(24, 50, 1, 7, BLUE[2])
    over(cv, one)
    for i, (a, b, r_) in enumerate(((17, 63, 4.4), (31, 63, 4.4), (24, 64, 4.6))):
        ball(cv, a, b, r_, 3.2, STONE, 31810 + i)
    return ink(cv)


def jars() -> Cv:
    """술독과 바가지. 붉은 보로 덮은 큰 독 옆에 뜨다 만 막걸리 독이 열려 있다"""
    cv = Cv(48, 44)
    x, y = mesh(cv.w, cv.h)
    one = like(cv)
    turned(one, 16, belly(8, 42, 13.5), ONGGI, 31901, 0.2, 0.6, 0.9)
    over(cv, one)
    # 독에 두른 물결 무늬
    for i in range(6, 27):
        cv.px(i, 24 + round(math.sin(i * 0.9)), SKIN[2] if i < 18 else SKIN[0])
    one = like(cv)
    one.poly([(6, 11), (9, 5), (23, 5), (26, 11), (28, 15), (23, 13), (18, 16), (13, 13), (8, 16), (4, 14)], RED[2]).poly([(18, 6), (23, 5), (28, 15), (23, 13), (18, 15)], RED[1]).line([(9, 5), (6, 11)], RED[3]).rect(10, 5, 10, 1, RED[3])
    over(cv, one)
    braid(cv, [(7, 11), (16, 12), (25, 11)], 1.2, twist=3.6)
    one = like(cv)
    turned(one, 35, belly(23, 42, 10), ONGGI, 31902, 0.4, 0.6, 0.8)
    one.oval(28, 21, 15, 5, ONGGI[4]).oval(29, 22, 13, 3, IVORY[3]).rect(34, 23, 6, 1, IVORY[2])
    over(cv, one)
    # 술에 띄운 바가지
    one = like(cv)
    one.oval(29, 11, 14, 11, PAPER[2]).oval(31, 13, 10, 8, DIRT[3]).oval(32, 15, 8, 6, IVORY[3]).line([(41, 13), (46, 8)], PAPER[2], 3).line([(41, 12), (45, 8)], PAPER[3])
    over(cv, one)
    return ink(cv)


def lamp(k: int) -> Cv:
    """마당을 밝히는 큰 등. 불빛이 숨을 쉬고 술이 흔들린다"""
    cv = Cv(36, 64)
    one = like(cv)
    tube(one, [(18, 34, 1.9), (18, 58, 2.3)], LACQ, 32001, 0.4)
    over(cv, one)
    # 발은 셋으로 벌어진다
    for a in (8, 28):
        one = like(cv)
        tube(one, [(18, 53, 1.8), (a, 60, 1.8)], LACQ, 32002 + a, 0.3)
        over(cv, one)
    one = like(cv)
    one.rect(15, 46, 7, 3, BRASS[2]).rect(15, 46, 3, 3, BRASS[3]).rect(15, 48, 7, 1, BRASS[1])
    over(cv, one)
    # 양옆에 늘어뜨린 색실
    for a, way in ((6, -1), (29, 1)):
        one = like(cv)
        sway = way if k else 0
        one.rect(a, 32, 2, 2, BRASS[2]).line([(a, 34), (a + sway, 43)], RED[2]).line([(a + 1, 34), (a + 1 + sway, 43)], RED[1])
        over(cv, one)
    lantern(cv, 18, 19, 14.4, 13.6, k, ribs=9)
    one = like(cv)
    one.rect(9, 31, 18, 3, LACQ[3]).rect(9, 31, 11, 1, BRASS[3]).rect(9, 33, 18, 1, LACQ[1]).rect(11, 3, 14, 3, LACQ[3]).rect(11, 3, 9, 1, BRASS[3]).rect(11, 5, 14, 1, LACQ[1]).rect(16, 1, 4, 2, BRASS[2])
    over(cv, one)
    return ink(cv)


def peony(cv: Cv, cx: float, cy: float, r: float, c: Sequence[str]) -> None:
    """병풍에 그린 모란 한 송이. 겹꽃잎이 가운데로 모인다"""
    x, y = mesh(cv.w, cv.h)
    a, d = np.arctan2(y - cy, x - cx), np.hypot(x - cx, (y - cy) * 1.12) / r
    rim_ = 0.86 + 0.14 * np.cos(a * 6 + 0.6)
    ring = d / rim_
    lev = 2.3 - (np.cos(a * 6 + 0.6 + (ring < 0.6) * 2.6) < -0.55) * 1.2 + (ring > 0.82) * 0.8 - (np.abs(ring - 0.58) < 0.09) * 1.4 - (x - cx) / r * 0.4 - (y - cy) / r * 0.4
    lay(cv, clean(np.clip(np.floor(lev), 0, 3), 1), list(c), ring < 1)
    lay(cv, x * 0, [BRASS[3]], d < 0.20)


def leaves(cv: Cv, items: Sequence[tuple[float, float, float, float]]) -> None:
    for a, b, ang, ln in items:
        c, s = math.cos(ang), math.sin(ang)
        p = [(a, b), (a + c * ln * 0.5 - s * ln * 0.28, b + s * ln * 0.5 + c * ln * 0.28), (a + c * ln, b + s * ln), (a + c * ln * 0.5 + s * ln * 0.28, b + s * ln * 0.5 - c * ln * 0.28)]
        cv.poly([(round(i), round(j)) for i, j in p], LEAF[2]).line([(round(a), round(b)), (round(a + c * ln), round(b + s * ln))], LEAF[0])


def goldscreen(cv: Cv, x0: int, y0: int, pw: int, ph: int, n: int) -> None:
    """금박 모란 병풍. 여섯 폭에 한 그림이 이어지고 폭마다 번갈아 그늘진다"""
    w = pw * n
    art = Cv(w, ph)
    x, y = mesh(w, ph)
    leafy = fbm(x, y, 9, 9, 32101, 2) - 0.5
    # 금박은 얼룩지면 곰팡이로 보이므로 네모난 박의 이음매만 옅게 둔다
    lay(art, x * 0, [BRASS[3]])
    lay(art, x * 0, [BRASS[2]], ((x % 11 == 5) | (y % 13 == 4)) & (fbm(x, y, 5, 5, 32102, 2) > 0.46))
    # 병풍 아래에 그린 괴석과 줄기
    lay(art, clean(np.clip(np.floor(1.8 - leafy * 4), 0, 2), 1), [TEAL[0], TEAL[1], TEAL[2]], y > ph - 26 - 10 * np.sin(x * 0.09) ** 2)
    for pts in ([(10, 80), (14, 54), (9, 34), (13, 20)], [(34, 80), (38, 52), (32, 26)], [(66, 80), (64, 48), (70, 20)], [(98, 80), (94, 52), (102, 28)], [(122, 80), (118, 58), (122, 42)]):
        art.line([(round(a), round(b)) for a, b in curve(pts, 8)], DIRT[1], 2)
    leaves(art, [(12, 40, -2.4, 11), (12, 38, 0.3, 12), (36, 44, 0.2, 12), (34, 40, 2.8, 11), (32, 16, -0.4, 11), (66, 34, 0.4, 13), (66, 36, 2.7, 13), (98, 44, 0.4, 11), (98, 42, 2.9, 11), (104, 22, -0.5, 10), (120, 60, 0.5, 9), (118, 58, 2.8, 10), (14, 60, 0.4, 10), (12, 62, 2.8, 10)])
    for a, b, r_, c in ((12, 22, 10, APPLE), (34, 29, 9, PINK), (9, 48, 8, PINK), (55, 16, 8, APPLE), (72, 24, 11, PINK), (102, 28, 10, APPLE), (90, 13, 7, PINK), (38, 54, 8, APPLE), (95, 52, 8, PINK)):
        peony(art, a, b, r_, c)
    dark = {BRASS[3]: BRASS[2], BRASS[2]: BRASS[1], BRASS[1]: BRASS[0], RED[3]: RED[2], RED[2]: RED[1], ROSE[2]: ROSE[1], SKIN[3]: ROSE[2], ROSE[1]: ROSE[0], LEAF[2]: LEAF[1], TEAL[2]: TEAL[1]}
    for k in range(n):
        lit = k % 2 == 0
        one = Cv(pw, ph)
        one.paste(art.im.crop((k * pw, 0, (k + 1) * pw, ph)), 0, 0)
        if not lit:
            one = one.recolor(dark)
        a, b, c = (RED[2], RED[3], RED[1]) if lit else (RED[1], RED[2], RED[0])
        one.rect(0, 0, pw, 5, a).rect(0, 0, pw, 1, b).rect(0, 4, pw, 1, BRASS[3 if lit else 2]).rect(0, 0, 2, ph, a).rect(1, 0, 1, ph, b).rect(pw - 2, 0, 2, ph, c).rect(0, ph - 9, pw, 9, a).rect(0, ph - 9, pw, 1, BRASS[2])
        for i in range(4, pw - 3, 6):
            one.rect(i, 2, 3, 1, BRASS[3 if lit else 2])
        one.rect(0, 0, 1, ph, INK if k else a)
        for i in range(pw):
            d = round((i if lit else pw - 1 - i) / pw * 4)
            paste_in(cv, Cv(1, ph).paste(one.im.crop((i, 0, i + 1, ph)), 0, 0), x0 + k * pw + i, y0 + d)


def oldbowl(cv: Cv, cx: int, foot: int) -> None:
    """상 끝에 따로 놓인 오래된 빈 그릇. 이가 빠지고 금이 갔지만 깨끗이 닦아 두었다. 21x15"""
    one = like(cv)
    one.grid(cx - 10, foot - 13, [
        "....hhhhhhh..hhhh....",
        "..hhsssssss.ssssshh..",
        ".hssdddddddddddsssph.",
        "hhssddddddddddddsspph",
        "hwhhssssddddssssphhpp",
        "hwwwhhhhhhhhhhhhhpppp",
        "hwwwwwwwwwwwwwwkppppd",
        ".wccwwwccwwwccwkpppd.",
        ".wwwccwwwccwwwckppcd.",
        "..wwwwwwwwwwwwwpkpd..",
        "...wwwwwwwwwwwpkpd...",
        "....pwwwwwwwppppd....",
        "......pppppddddd.....",
        "......wwwpppppdd.....",
    ], {"h": WHITE, "w": IVORY[3], "p": IVORY[2], "d": IVORY[1], "s": STEEL[3], "k": IVORY[0], "c": BLUE[3]})
    over(cv, one)


def seat() -> Cv:
    """왕의 자리: 금박 모란 병풍을 두른 큰 잔칫상. 왕이 가운데를 가리므로 음식은 왼쪽에 산처럼 쌓고 오른쪽 끝에는 빈 그릇 하나만 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    for a in (5, 154):
        one = like(cv)
        tube(one, [(a, 6, 2.0), (a, 142, 2.6)], LACQ, 32201 + a, 0.4)
        over(cv, one)
        one = like(cv)
        one.oval(a - 3, 1, 7, 7, BRASS[2]).oval(a - 2, 2, 3, 3, BRASS[3])
        over(cv, one)
    one = like(cv)
    goldscreen(one, 14, 20, 22, 92, 6)
    over(cv, one)
    # 상과 상보
    one = like(cv)
    one.poly([(5, 104), (154, 104), (157, 137), (2, 137)], WHITE)
    m = alpha(one)
    fold = np.sin((x - 80) * 0.42) + np.sin((x - 80) * 0.19 + 2) * 0.8
    paint(cv, 2.5 + fold * 0.75 - (x - 60) / 110 - (y - 106) / 26, CLOTH, m)
    # 상보 자락에 두른 금빛 물결과 술
    wave = 128 + np.round(np.sin((x - 80) * 0.30) * 1.6)
    lay(cv, x * 0, [BRASS[2]], m & (y >= wave) & (y < wave + 2))
    lay(cv, np.floor((x % 4) / 2), [BRASS[1], BRASS[3]], m & (y >= 135))
    for a in (20, 50, 80, 110, 140):
        q = np.hypot(x - a, y - 117)
        lay(cv, (x < a) + 0.0, [BRASS[1], BRASS[2]], m & (q < 6) & (q > 4))
        cv.rect(a - 1, 116, 3, 3, BRASS[2])
    for a in (6, 149):
        cv.rect(a, 138, 5, 6, LACQ[2]).rect(a, 138, 2, 6, LACQ[3])
    one = like(cv)
    one.rect(2, 99, 156, 6, RED[2]).rect(2, 99, 110, 1, RED[3]).rect(2, 103, 156, 2, RED[1]).rect(2, 104, 156, 1, RED[0])
    over(cv, one)
    # 산처럼 괸 음식. 왼쪽 끝이 가장 높다
    for cx, half, rows, rh, n, pick, slab, taper, lid, top in (
        (34, 10, 13, 4, 3, lambda r_, c: (RICE, PINK, MUGWORT, YELLOW)[r_ % 4], True, 0.0, RICE, PINK),
        (56, 9, 6, 5.4, 3, lambda r_, c: PERSIMMON, False, 0.2, PERSIMMON, YELLOW),
        (78, 9, 6, 4, 3, lambda r_, c: YAKGWA, True, 0.0, YAKGWA, RICE),
        (99, 9, 4, 6, 3, lambda r_, c: APPLE, False, 0.35, APPLE, YELLOW),
        (117, 7, 5, 4, 3, lambda r_, c: (VIOLET, RICE)[r_ % 2], True, 0.0, VIOLET, YELLOW),
        (15, 10, 7, 6.6, 3, lambda r_, c: APPLE if r_ % 4 < 2 else YELLOW, False, 0.15, YELLOW, PINK),
    ):
        stand(cv, cx, 101, half + 1)
        t = pile(cv, cx, 96, half, rows, rh, n, pick, slab, taper, lid=lid)
        blossom(cv, cx, round(t) + 1, top)
    # 상 끝의 작은 소반과 흰 보. 둘레를 비워 눈이 머물게 한다
    sang(cv, 141, 86, 14, 101, WOOD, 32240)
    one = like(cv)
    one.rect(130, 84, 23, 3, WHITE).poly([(131, 86), (151, 86), (147, 92), (141, 95), (135, 92)], IVORY[3]).line([(141, 95), (151, 86)], IVORY[1]).line([(131, 86), (141, 95)], IVORY[2])
    over(cv, one)
    oldbowl(cv, 141, 85)
    # 숟가락 하나
    one = like(cv)
    one.line([(127, 100), (118, 102)], BRASS[2])
    cv.paste(one, 0, 0)
    garland(cv, [(5, 8), (42, 14), (80, 16), (118, 14), (154, 8)], (0.13, 0.31, 0.5, 0.69, 0.87), 6.4, INK, 5)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"tables": tables(), "pots": pots(), "bowls": bowls(), "cakes": cakes(), "sieves": sieves(), "jars": jars(), "lamp0": lamp(0), "lamp1": lamp(1), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

MOON = (272, 33)


def sky(cv: Cv) -> None:
    """진한 자줏빛 저녁 하늘. 막 떠오른 노란 보름달 둘레가 장밋빛으로 물든다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 60, 5, 32301, 3) - 0.5
    # 달무리를 왼쪽으로 더 넓힌다. 하늘이 산과 같은 자줏빛이면 돼지의 머리가 묻힌다
    d = np.hypot((x - MOON[0]) / np.where(x < MOON[0], 2.5, 1.7), y - MOON[1])
    lev = 0.4 + np.clip((y - 6) / 34, 0, 1.6) + n * 1.8
    lev = np.maximum(lev, 5.0 - d / 17 + n * 1.6)
    # 맨 위 두 줄이 한 빛깔이어야 하므로 노을이 위로 갈수록 사그라든다
    lev = np.minimum(lev, (y - 1) / 4 + n * 1.2)
    lay(cv, clean(np.where(y < 4, 0, np.clip(np.floor(lev), 0, 4)), 3), [PURPLE[0], PURPLE[1], ROSE[0], ROSE[1], ROSE[2]])
    r = rng(32302)
    for _ in range(46):
        a, b = int(r.integers(0, BW)), int(r.integers(5, 52))
        if math.hypot((a - MOON[0]) / 1.5, b - MOON[1]) > 62:
            cv.px(a, b, (PURPLE[3], PURPLE[4], BRASS[3])[int(r.integers(3))])
    q = np.hypot(x - MOON[0], y - MOON[1])
    spot = fbm(x, y, 11, 9, 32303, 2)
    lay(cv, x * 0, [SKIN[3]], q < 27.5)
    lay(cv, clean((spot < 0.62) + 0.0 + (q < 17) * (spot < 0.5), 2), [BRASS[3], FIRE[4], FIRE[4]], q < 25)


def ridge(x: np.ndarray) -> np.ndarray:
    """배부르게 누운 돼지의 윗선을 닮은 앞산. 왼쪽이 들린 코와 머리, 가운데가 배, 오른쪽이 엉덩이다"""
    # 옆모습이라 귀는 하나만 뒤로 눕는다. 둘을 세우면 따로 선 봉우리로 보인다
    line = ((0, 84), (150, 80), (172, 76), (183, 73), (184, 53), (187, 51), (194, 53), (197, 57), (203, 53), (209, 49), (213, 48), (216, 42), (220, 39), (224, 43), (227, 49),
            (232, 48), (240, 43), (250, 39.5), (262, 37.5), (276, 37), (290, 38.5), (301, 42), (309, 47), (315, 54), (319, 63), (326, 70), (350, 76), (480, 84))
    return np.interp(x, [p[0] for p in line], [p[1] for p in line])


def mountain(cv: Cv) -> None:
    x, y = mesh(BW, BH)
    far = 78 - 12 * np.sin(x * 0.017 + 1.0) - 6 * np.sin(x * 0.05) + (fbm(x, x * 0, 8, 9, 32311, 2) - 0.5) * 6
    lay(cv, x * 0, [ROSE[0]], (y >= far) & (y < 110))
    e = y - np.round(ridge(x))
    m = (e >= 0) & (y < 112)
    # 달을 등진 산. 등줄기 아래만 옅게 밝고 속은 고르다. 숲을 얼룩으로 넣으면 돼지의 윤곽이 부서진다
    n = fbm(x, y, 14, 3, 32313, 2) - 0.5
    lay(cv, clean(np.clip(np.floor(1.55 + n * 1.5 - e * 0.07), 0, 1), 3), [PURPLE[0], PURPLE[1]], m)
    near = np.exp(-((x - MOON[0]) / 74) ** 2)
    rim_ = m & ~(np.roll(m, 1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    lay(cv, (near > 0.06) * 1.0 + (near > 0.5), [PURPLE[2], ROSE[1], ROSE[2]], rim_ & (x > 182) & (x < 332))
    lay(cv, x * 0, [PURPLE[2]], rim_ & ((x <= 182) | (x >= 332)))
    # 산길 몇 줄이 감은 눈, 코끝, 귀, 웃는 입으로 보인다
    cv.line([(202, 58), (204, 56), (207, 56), (209, 58)], ROSE[1]).line([(194, 55), (195, 58), (194, 62)], PURPLE[2]).rect(187, 56, 1, 3, ROSE[1]).rect(190, 56, 1, 3, ROSE[1])
    cv.line([(217, 46), (220, 50), (225, 50)], PURPLE[2]).line([(193, 66), (198, 68), (203, 66)], PURPLE[2])
    # 말린 꼬리
    cv.line([(305, 43), (306, 39), (309, 36), (312, 37), (313, 40), (310, 41), (309, 39)], PURPLE[0]).line([(304, 42), (305, 39), (308, 36)], PURPLE[1])


def guest(cv: Cv, x: int, foot: int, kind: int, c: str) -> None:
    """창호에 비친 손님. 귀만 보아도 누구인지 안다. 저마다 잔이나 숟가락을 들었다"""
    cv.oval(x - 5, foot - 9, 11, 14, c).oval(x - 4, foot - 17, 9, 9, c).rect(x - 5, foot, 11, 7, None)
    if kind == 0:
        cv.rect(x - 3, foot - 25, 2, 10, c).rect(x + 2, foot - 25, 2, 10, c)
    elif kind == 1:
        cv.rect(x - 5, foot - 18, 3, 3, c).rect(x + 3, foot - 18, 3, 3, c)
    else:
        cv.poly([(x - 4, foot - 13), (x - 4, foot - 20), (x, foot - 16)], c).poly([(x + 4, foot - 13), (x + 4, foot - 20), (x, foot - 16)], c)
    cv.line([(x - 4, foot - 5), (x - 8, foot - 8)], c, 2).rect(x - 10, foot - 11, 4, 3, c)


def hall(way: int) -> Cv:
    """화면 끝에서 들어온 잔칫집. 지붕은 바깥으로 이어지고 안쪽 추녀만 들린다. way가 1이면 오른쪽 집"""
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    tip, ridge_end, top, eave = (172, 116, 15, 53) if way < 0 else (160, 108, 21, 55)
    wall, foot = tip - 28, 104
    # 벽과 불 켠 창호
    lay(cv, x * 0, [LACQ[0]], (x <= wall) & (y >= eave - 6) & (y <= foot))
    bay = 38
    for k in range(4):
        x1 = wall - 6 - k * bay
        x0 = x1 - bay + 7
        d = np.hypot((x - (x0 + x1) / 2) / 26, (y - 80) / 24)
        n = fbm(x, y, 7, 6, 32330 + k, 2) - 0.5
        pane = (x >= x0) & (x <= x1) & (y >= 61) & (y <= 93)
        lay(cv, clean(np.clip(np.floor(3.5 - d * 2.4 + n), 0, 3), 1), [FOX[2], FIRE[3], BRASS[3], FIRE[4]], pane)
        shade = like(cv)
        guest(shade, x0 + 22, 93, (k + (way > 0)) % 3, LACQ[2])
        cv.paste(shade, 0, 0).rect(x0 + 5, 90, 12, 1, LACQ[2]).rect(x0 + 7, 91, 1, 2, LACQ[2]).rect(x0 + 14, 91, 1, 2, LACQ[2]).rect(x0 + 8, 87, 5, 3, LACQ[2])
        # 살이 촘촘하면 손님의 윤곽이 묻힌다
        for b in (61, 66, 93):
            cv.rect(x0, b, x1 - x0 + 1, 1, LACQ[3])
        for i in (x0 - 1, x1):
            cv.rect(i, 61, 2, 33, LACQ[2])
    # 툇마루와 댓돌
    cv.rect(0, 94, wall + 5, 2, FOX[2]).rect(0, 96, wall + 5, 3, LACQ[3]).rect(0, 99, wall + 5, 9, LACQ[0])
    for a in range(wall - 2, -20, -bay):
        cv.rect(a - 3, eave - 4, 7, foot - eave + 6, INK).rect(a - 2, eave - 4, 5, foot - eave + 5, RED[1]).rect(a - 2, eave - 4, 2, foot - eave + 5, RED[2]).rect(a + 2, eave - 4, 1, foot - eave + 5, RED[0])
        cv.rect(a - 3, foot - 1, 7, 4, ROCK[2]).rect(a - 3, foot - 1, 7, 1, ROCK[4])
        cv.rect(a - 2, 62, 5, 2, BRASS[2])
    # 기와지붕. 골은 처마로 벌어진다
    t = np.clip((x - 40) / (tip - 40), 0, 1)
    low = eave - 13 * t ** 2.8
    high = top - 4 * np.clip((x - 60) / (ridge_end - 60), 0, 1) ** 3
    v = np.clip((y - high) / np.maximum(low - high, 1), 0, 1.001)
    wide = ridge_end + (tip - ridge_end) * v ** 1.6
    m = (x <= wide) & (y >= high) & (y < low)
    u = np.where(x < 40, x, 40 + (x - 40) / np.maximum(wide - 40, 1) * (tip - 40)) / 6.0
    f = u - np.floor(u)
    n = fbm(x, y, 12, 6, 32340, 2) - 0.5
    rows = (v * 8) % 1
    lev = 1.8 + np.where(f < 0.55, 1.0 - np.abs(f - 0.26) * 2.4, -1.0) + n * 1.4 - (rows < 0.18) * 0.7 + (x / tip - 0.6) * 0.9
    paint(cv, lev, TILE, m)
    # 용마루
    one = like(cv)
    for i in range(ridge_end + 3):
        b = round(top - 4 * max(0.0, (i - 60) / (ridge_end - 60)) ** 3)
        one.rect(i, b - 4, 1, 5, TILE[2]).px(i, b - 4, TILE[4]).px(i, b - 1, IVORY[1] if i % 6 < 4 else TILE[1])
    one.rect(ridge_end - 1, top - 13, 5, 8, TILE[3]).rect(ridge_end - 1, top - 13, 2, 8, TILE[4]).px(ridge_end + 3, top - 13, None)
    over(cv, one)
    # 처마 끝의 막새. 아래는 등불을 받아 붉다
    for i in range(tip + 1):
        e = round(eave - 13 * max(0.0, (i - 40) / (tip - 40)) ** 2.8)
        cv.rect(i, e, 1, 3, INK).rect(i, e + 3, 1, 2, FOX[1] if i % 5 < 3 else LACQ[0]).px(i, e + 5, INK)
        if i % 6 in (1, 2, 3):
            cv.rect(i, e - 1, 1, 3, TILE[4] if i % 6 == 1 else TILE[3])
    # 처마 밑의 휘장과 등
    for a in range(wall - 2, -20, -bay):
        for i in range(bay - 3):
            xx = a - bay + 2 + i
            if xx < 0:
                continue
            s = abs(i / (bay - 4) * 2 - 1)
            hem = round(64 - 6 * s ** 2)
            cv.rect(xx, 58, 1, hem - 58, CLOTH[2 + (math.sin(i * 0.9) > 0.2) + (math.sin(i * 0.9) > 0.85)]).px(xx, hem, BRASS[2])
        if a - bay / 2 > -8:
            lantern(cv, a - bay + 10, 71, 6, 5.8, (a // bay) % 2, LACQ[0], 4)
    return cv if way < 0 else cv.flip()


def feast(cv: Cv) -> None:
    """담 앞의 긴 잔칫상. 김 오르는 그릇 열한 개가 다닥다닥 놓였고 왼쪽 끝에 빈 그릇 하나가 떨어져 있다"""
    x, y = mesh(BW, BH)
    # 기와를 인 낮은 담
    n = fbm(x, y, 10, 4, 32351, 2) - 0.5
    span = (x > 128) & (x < 352)
    lay(cv, clean(np.clip(np.floor(1.6 + n * 2.0), 0, 1), 2), [PURPLE[1], ROSE[0]], span & (y >= 84) & (y < 106))
    for a in range(126, 354, 7):
        cv.rect(a, 80, 7, 5, INK).rect(a, 80, 6, 4, TILE[2]).rect(a, 80, 4, 2, TILE[3]).rect(a + 1, 83, 4, 2, TILE[1])
    cv.rect(126, 79, 228, 1, INK).rect(126, 78, 228, 1, TILE[3])
    # 상
    x0, x1, t = 176, 304, 97
    one = like(cv)
    one.poly([(x0, t), (x1, t), (x1 + 3, t + 12), (x0 - 3, t + 12)], RED[1])
    m = alpha(one)
    paint(cv, 2.7 + np.sin(x * 0.55) * 0.8 - (y - t) / 9, CLOTH, m, LACQ[0])
    lay(cv, np.floor((x % 4) / 2), [BRASS[1], BRASS[3]], m & (y >= t + 10))
    one = like(cv)
    one.rect(x0 - 2, t - 2, x1 - x0 + 5, 3, RED[3]).rect(x0 - 2, t, x1 - x0 + 5, 1, RED[1])
    over(cv, one, LACQ[0])
    for i in range(11):
        a = 206 + i * 9
        bowl(cv, a, t - 1, 3.4, 5, GOLD[1:] if i % 3 == 1 else CHINA, IVORY[3] if i % 3 == 1 else FOX[3], LACQ[0])
    for i in range(0, 11, 2):
        a = 206 + i * 9
        for k in range(7):
            cv.px(round(a + math.sin(k * 0.9 + i) * 1.2), t - 9 - k, GLOW if k < 5 else ROSE[2])
    one = like(cv)
    one.rect(181, t - 3, 13, 2, WHITE).rect(181, t - 2, 13, 1, IVORY[1])
    cv.paste(one, 0, 0)
    bowl(cv, 187, t - 2, 5, 6, CHINA, None, LACQ[0], BLUE[3])


def heap(cv: Cv, cx: int, foot: int, way: int) -> None:
    """집 앞에 산처럼 쌓은 음식. way는 높은 쪽(-1이면 왼쪽이 높다)"""
    x, y = mesh(BW, BH)
    one = like(cv)
    one.poly([(cx - 40, foot - 14), (cx + 40, foot - 14), (cx + 43, foot), (cx - 43, foot)], WHITE)
    m = alpha(one)
    paint(cv, 2.8 + np.sin((x - cx) * 0.5) * 0.9 - (y - foot + 14) / 9, CLOTH, m, LACQ[0])
    lay(cv, np.floor((x % 4) / 2), [BRASS[1], BRASS[3]], m & (y >= foot - 2))
    one = like(cv)
    one.rect(cx - 42, foot - 17, 85, 4, RED[2]).rect(cx - 42, foot - 17, 85, 1, RED[3]).rect(cx - 42, foot - 14, 85, 1, RED[0])
    over(cv, one, LACQ[0])
    items = (
        (-28, 9, 13, 4, 3, lambda r_, c: (RICE, PINK, MUGWORT, YELLOW)[r_ % 4], True, 0.0, RICE, PINK),
        (-8, 9, 7, 5.6, 3, lambda r_, c: PERSIMMON, False, 0.15, PERSIMMON, YELLOW),
        (11, 8, 8, 4, 3, lambda r_, c: (YAKGWA, CHESTNUT)[r_ // 2 % 2], True, 0.0, YAKGWA, RICE),
        (29, 8, 4, 5.6, 3, lambda r_, c: APPLE, False, 0.4, APPLE, PINK),
    )
    for dx, half, rows, rh, n, pick, slab, taper, lid, top in items:
        a = cx - way * dx if way > 0 else cx + dx
        stand(cv, a, foot - 15, half + 1, LACQ[0])
        t = pile(cv, a, foot - 20, half, rows, rh, n, pick, slab, taper, LACQ[0], lid)
        blossom(cv, a, round(t) + 1, top, LACQ[0])


def ground_shape() -> np.ndarray:
    x = np.arange(BW, dtype=float)
    return 107 + (fbm(x, x * 0, 21, 5, 32401, 2) - 0.5) * 2


def ground(cv: Cv) -> None:
    """멍석을 넓게 이어 깐 마당. 이음매는 양옆에서만 또렷하고 싸우는 가운데는 짚결만 옅게 흐른다"""
    x, y = mesh(BW, BH)
    e = y - ground_shape()[None, :]
    land = e >= 0
    d = np.maximum(y - 62, 1)
    u, v = (x - 240) / d, 9000 / d
    n = fbm(u * 100, v, 26, 4.0, 32410, 3) - 0.5
    g = fbm(u * 100, v, 9, 1.4, 32411, 2) - 0.5
    far = np.hypot((x - 240) / 214, (y - 172) / 84)
    # 등과 집의 불빛이 닿는 자리
    glow = np.zeros(x.shape)
    for a, b, rx, ry in ((70, 178, 74, 26), (410, 178, 74, 26), (240, 112, 150, 20)):
        glow = np.maximum(glow, 1 - np.hypot((x - a) / rx, (y - b) / ry))
    lev = 3.1 + n * 1.6 + g * 0.9 + np.clip(glow, 0, 1) * 2.2 - np.clip(far - 0.92, 0, 1) * 5.0
    lev = clean(np.where(far < 0.92, np.clip(np.floor(lev), 2, 5), np.clip(np.floor(lev), 0, 5)), 2)
    lay(cv, lev, [LACQ[1], SKIN[0], SKIN[1], DIRT[3], PAPER[0], DIRT[4]], land)
    # 비스듬히 엇갈린 짚결. 가까울수록 올이 굵다
    tall = np.maximum(3.0, d[:, 0] / 34)
    at = np.cumsum(1 / tall)
    row, part = np.floor(at)[:, None], ((at % 1) * tall)[:, None]
    slant = (np.where(row % 2 == 0, x + part, x - part) / tall[:, None]) % 1.7
    one = like(cv)
    lay(one, np.clip(lev, 0, 5), [LACQ[1], DIRT[1], DIRT[3], SKIN[1], SKIN[1], PAPER[0]], land & (slant < 0.8))
    cv.paste(one, 0, 0)
    strand = fbm(u * 100, v, 5, 0.9, 32412, 2)
    lay(cv, x * 0, [HAIR[3]], land & (clean((strand > 0.72) + 0.0, 1) > 0) & (glow < 0.35) & (far < 1.0))
    # 멍석의 이음매. 줄마다 어긋나게 깐다
    rows = (0.0, 0.10, 0.23, 0.42, 0.68, 1.02)
    depth = (y - 107) / 133
    seam, hem, across = np.zeros(x.shape, bool), np.zeros(x.shape, bool), np.zeros(x.shape, bool)
    for i, a in enumerate(rows[:-1]):
        inside = (depth >= a) & (depth < rows[i + 1])
        px_ = (u / 1.05 + 0.5 * (i % 2) + 20) % 1
        off = np.abs(px_ - 0.5) * 1.05 * d
        seam |= inside & (off < 0.7)
        hem |= inside & (off >= 0.7) & (off < 2.2 + depth * 1.5)
        cut = np.abs(y - (107 + a * 133))
        if i:
            seam |= cut < 0.5
            across |= cut < 0.5
            hem |= (cut >= 0.5) & (cut < 1.6 + a * 1.4)
    # 가운데로 올수록 닳아 사라진다. 앞쪽의 세로 이음매는 잘린 막대로 보여 두지 않는다
    side = np.abs(x - 240) + (fbm(x, y, 8, 3, 32414, 2) - 0.5) * 50 > 172
    # 붉은 테를 밝게 두르면 소품 사이로 조각조각 보여 어지럽다
    lay(cv, np.floor(((x + y) % 6) / 4), [LACQ[2], SKIN[0]], land & hem & side)
    lay(cv, x * 0, [LACQ[1]], land & seam & side)
    worn = fbm(x, y, 9, 4, 32413, 2) > 0.46
    # 가운데에는 가로 이음매만 남긴다. 세로로 끊긴 선은 갈라진 틈으로 보인다
    lay(cv, x * 0, [HAIR[3]], land & across & ~side & worn)
    lay(cv, x * 0, [LACQ[0]], (e >= -1) & (e < 0.8))


def castshade(cv: Cv, cx: float, foot: float, rx: float, ry: float) -> None:
    x, y = mesh(BW, BH)
    d = np.hypot((x - cx) / rx, (y - foot) / ry) + (fbm(x, y, 9, 2, 32501, 2) - 0.5) * 0.3
    lay(cv, x * 0, [LACQ[1]], clean((d < 1) + 0.0, 1) > 0)


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    mountain(cv)
    feast(cv)
    ground(cv)
    cv.paste(hall(-1), 0, 0).paste(hall(1), 0, 0)
    # 앞산의 얼굴을 가리지 않게 왼쪽에서 빨리 처진다
    garland(cv, [(166, 44), (178, 64), (212, 73), (262, 71), (300, 60), (322, 48)], (0.34, 0.52, 0.69, 0.86), 5.4, LACQ[0], 3)
    for cx, way in ((128, -1), (352, 1)):
        castshade(cv, cx, 121, 48, 5)
        heap(cv, cx, 120, way)
    for one, px, foot, rx in ((tables(), 27, 172, 26), (lamp(1), 70, 180, 16), (bowls(), 20, 236, 18), (cakes(), 62, 238, 25), (lamp(0), 410, 180, 16), (sieves(), 455, 172, 18), (pots(), 448, 224, 30), (jars(), 404, 239, 24)):
        castshade(cv, px, foot - 1, rx, 4.5)
        standing(cv, one, px, foot)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
# 이 마당에는 길이 없지만 규격의 타일을 확인하려고 왕이 없는 지도에만 깐다
WAY = {(5, 6), (5, 7), (5, 8), (6, 8), (6, 9), (5, 9), (6, 6), (6, 7), (6, 10), (6, 11), (6, 12), (5, 10), (5, 11), (5, 12)} | {(i, j) for i in range(7, 15) for j in (6, 9)} | {(13, 7), (13, 8), (14, 7), (14, 8), (14, 10), (14, 11), (14, 12)}


def mob(k: int) -> Image.Image:
    """이 마당의 몹. 아직 그려지지 않았으면 다른 곳의 몹을 세워 본다"""
    if (OUT / f"mobs_{ID}.png").exists():
        return cell(f"mobs_{ID}.png", 0, k % 7, 48, 48)
    return cell("mobs_yutfield.png", 0, k % 4, 48, 48)


def lord(row: int = 0, col: int = 0) -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리"""
    name = "boss_lotpig" if (OUT / "boss_lotpig.png").exists() and (SHEETS / "boss_lotpig.json").exists() else "boss_mammoth"
    box = json.loads((SHEETS / f"{name}.json").read_text(encoding="utf-8"))
    return cell(f"{name}.png", col, row, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king_: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(32900)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    way = set() if king_ else {p for p in WAY if not solid(*p)}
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
        ("seat", 11, 3), ("tables", 5, 3), ("lamp0", 7, 3), ("sieves", 15, 5), ("lamp1", 16, 7), ("bowls", 4, 6), ("pots", 15, 9), ("jars", 4, 9), ("cakes", 12, 9), ("tables", 8, 9), ("jars", 12, 10))]
    things.append((chest(False).im, 11, 7))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 6), (9, 7), (6, 6), (7, 8)))]
    things += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (15, 10), (12, 7), (4, 8)))]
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
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((1, 262, 150), (2, 254, 196), (6, 268, 230))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((0, 276, 146), (2, 270, 214), (3, 334, 134), (5, 338, 180), (6, 330, 230))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 길, 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 8), rng(32950)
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
PROP_SIZES = {"tables": (54, 66), "pots": (58, 52), "bowls": (36, 62), "cakes": (48, 58), "sieves": (48, 68), "jars": (48, 44), "lamp0": (36, 64), "lamp1": (36, 64), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=DIRT[3])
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
