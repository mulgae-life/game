"""윷판 벌판(yutfield)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_yutfield.py [미리보기 폴더]
- 출력: public/assets/의 tiles_yutfield·props_yutfield(png, json)와 bg_yutfield.png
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
from place_cicadavale import barrel, stick
from place_dunes import cloud, curve, drum_shape, scatter
from place_lanternyard import like, paint
from place_mudflat import ball, plankpoly, standing, wide_bg
from place_pinepass import braid, over
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ink, lay, mesh, paste_in, rng, tube, vnoise

STEEL, IVORY, NIGHT, BLUE, ROCK = PAL["steel"], PAL["ivory"], PAL["night"], PAL["blue"], PAL["rock"]
HAIR, DIRT, PAPER, BRASS, RED = PAL["hair"], PAL["dirt"], PAL["paper"], PAL["brass"], PAL["red"]
FIRE, FOX, LACQ, SKIN = PAL["fire"], PAL["fox"], PAL["lacquer"], PAL["skin"]
TEAL, PURPLE, LEAF = PAL["teal"], PAL["purple"], PAL["leaf"]
GLOW, WHITE = PAL["glow"][0], "#ffffff"

ID = "yutfield"
SEAT = (160, 146)

# 어두운 색에서 밝은 색 순서
GOLD = [DIRT[0], SKIN[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
WOOD = [LACQ[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
BARK = [PURPLE[0], LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
BELLY = [DIRT[3], PAPER[2], PAPER[3], IVORY[3], WHITE]
IRON = [NIGHT[0], NIGHT[1], NIGHT[2], STEEL[1], STEEL[2]]
CLAY = SKIN[1]
MAT = [DIRT[2], DIRT[3], PAPER[1], PAPER[2], PAPER[3]]
# 색동의 다섯 빛깔. 저마다 그늘, 바탕, 빛
SAEK = [(RED[1], RED[2], RED[3]), (BRASS[1], BRASS[2], BRASS[3]), (BLUE[1], BLUE[2], BLUE[3]), (STEEL[4], IVORY[3], WHITE), (TEAL[0], TEAL[1], TEAL[2])]

Pt = tuple[float, float]


# ---------------------------------------------------------------- 붓

def yut(cv: Cv, cx: float, cy: float, ang: float, ln: float, w: float, flat: bool, seed: int, line: str | None = INK) -> None:
    """반 가른 윷가락. flat이면 젖혀져 흰 배와 지진 무늬 셋이 보이고, 아니면 둥근 껍질 등이 보인다"""
    x, y = mesh(cv.w, cv.h)
    c, s = math.cos(ang), math.sin(ang)
    u, v = ((x - cx) * c + (y - cy) * s) / (ln / 2), (-(x - cx) * s + (y - cy) * c) / w
    m = np.abs(u) ** 7 + np.abs(v) ** 2.4 < 1
    n = fbm(u * ln / 2 + 90, v * w + 90, 7, 1.3, seed, 2) - 0.5
    lit = v * (s * 0.6 - c * 0.8)
    one = like(cv)
    if flat:
        # 두께가 보이는 쪽은 늘 아래다
        under = v * (1 if c >= 0 else -1) > 0.52
        lay(one, clean(np.clip(np.floor(2.9 + lit * 0.9 + n * 1.5), 0, 4), 1), BELLY, m)
        lay(one, clean(np.clip(np.floor(2.4 + n * 2), 0, 5), 1), BARK, m & under)
        a, b = u * ln / 2, (v + 0.22 * (1 if c >= 0 else -1)) * w
        size = max(1.6, w * 0.42)
        for k in (-0.52, 0.0, 0.52):
            da = a - k * ln / 2
            lay(one, x * 0, [LACQ[1]], m & ~under & (np.abs(np.abs(da) - np.abs(b)) < max(0.6, w * 0.13)) & (np.abs(da) < size))
    else:
        lay(one, clean(np.clip(np.floor(3.0 + lit * 2.4 + n * 2.0), 0, 5), 1), BARK, m)
        # 벤 끝의 흰 속살
        lay(one, x * 0, [PAPER[3]], m & (np.abs(u) > 0.93))
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def saekflag(cv: Cv, x0: float, y0: float, w: int, h: int, ph: float, start: int = 0, band: int = 4, wave: float = 2.2, way: int = 1, fall: float = 0.1, line: str | None = INK) -> None:
    """바람에 나부끼는 색동 깃발. 색동 저고리의 소매처럼 띠가 세로로 이어진다. 끝은 제비 꼬리다"""
    one = like(cv)
    for i in range(w):
        t = i / (w - 1)
        up = y0 + math.sin(t * 5.2 + ph) * wave * t ** 0.6 + t * h * fall
        fold = math.sin(t * 5.2 + ph + 1.3)
        cols = SAEK[(start + i // band) % 5]
        for j in range(h):
            if abs(j - h / 2 + 0.5) < (t - 0.76) * h * 1.5:
                continue
            lv = 1 + (fold > 0.45) - (fold < -0.55)
            lv = 2 if j == 0 else 0 if j == h - 1 else lv
            one.px(round(x0 + way * i), round(up + j), cols[lv])
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def pole(cv: Cv, x: float, top: float, foot: float, r: float, seed: int, lean: float = 0.0) -> None:
    one = like(cv)
    tube(one, [(x + lean, top, r), (x, foot, r * 1.15)], WOOD, seed, 0.4)
    over(cv, one)


def ribbon(cv: Cv, x: int, y: int, cols: Sequence[str], ln: int = 9) -> None:
    """묶어 늘어뜨린 댕기"""
    one = like(cv)
    one.poly([(x - 1, y + 2), (x + 2, y + 2), (x + 4, y + ln - 1), (x + 1, y + ln)], cols[1]).line([(x + 2, y + 3), (x + 4, y + ln - 1)], cols[0])
    one.poly([(x - 1, y + 2), (x - 3, y + ln - 2), (x, y + ln - 3)], cols[1])
    one.rect(x - 3, y, 3, 3, cols[1]).rect(x + 1, y, 3, 3, cols[1]).rect(x - 3, y, 3, 1, cols[2]).rect(x + 1, y, 3, 1, cols[2]).rect(x, y, 1, 3, cols[0])
    over(cv, one)


def bell(cv: Cv, cx: int, y: int, r: int = 3) -> None:
    """말방울"""
    one = like(cv)
    one.oval(cx - r, y, r * 2, r * 2, BRASS[2]).oval(cx - r, y, max(2, r), max(2, r), BRASS[3]).rect(cx - r + 1, y + r, r * 2 - 2, 1, BRASS[0]).px(cx - 1, y + r + 1, INK).px(cx, y + r + 1, INK)
    over(cv, one)


def strewn_straw(cv: Cv, spots_: Sequence[tuple[float, float, float, float]], cols: Sequence[str] = (BRASS[1], BRASS[2], BRASS[3])) -> None:
    """바닥에 흩어진 짚 (x, y, 길이, 기울기)"""
    for i, (a, b, ln, k) in enumerate(spots_):
        for q in range(int(ln)):
            cv.px(round(a + q), round(b + q * k), cols[1 + (i + q // 3) % 2])
        if i % 2:
            cv.px(round(a + ln / 2), round(b + ln / 2 * k) + 1, cols[0])


def strawfoot(cv: Cv, cx: float, foot: float, rx: float, tall: float, seed: int) -> None:
    """소품 발치에 깔린 짚"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 1.6, 2.4, seed, 2) - 0.5
    d = np.hypot((x - cx) / rx, (y - foot + tall * 0.4) / (tall * 0.6)) + n * 0.7
    paint(cv, 3.4 - (y - foot + tall * 0.6) / tall * 2.0 - (x - cx) / rx * 0.8 + n * 3.2, GOLD[1:], (d < 1) & (y <= foot), SKIN[0])


def stack(cv: Cv, cx: float, top: float, foot: float, hw: float, tiers: int, seed: int, line: str | None = INK, brim: float = 0.44) -> None:
    """짚가리. 볏단을 층층이 돌려 쌓은 둥근 몸에 짚을 엮은 지붕을 덮고 꼭지를 묶었다"""
    x, y = mesh(cv.w, cv.h)
    tall = foot - top
    eave = top + tall * brim
    big = hw / 22
    # 몸
    v = np.clip((y - eave) / (foot - eave), 0, 1)
    ragged = (fbm(x * 0 + 30, y, 9, 1.6 * big, seed, 2) - 0.5) * 3.4 * big
    half = hw * (0.86 + 0.12 * np.sin(np.clip(v, 0, 1) * math.pi * 0.9)) + ragged
    s = (x - cx) / half
    sag = np.sqrt(np.clip(1 - s**2, 0, 1)) * hw * 0.16
    m = (np.abs(s) <= 1) & (y >= eave - 4) & (y <= foot - hw * 0.16 + sag)
    n = fbm(x + 40, y, 1.3 * big**0.5, 6 * big**0.5, seed + 1, 2) - 0.5
    step = (foot - eave) / tiers
    at = (y - eave - sag + (fbm(x, y, 7 * big, 4 * big, seed + 2, 2) - 0.5) * step * 0.8) / step
    p = at % 1
    lev = 3.5 - s * 1.5 - np.clip(s - 0.45, 0, 1) * 1.6 + n * 3.0 - (p < 0.20) * 1.5 + (p > 0.62) * 0.6 - v * 0.7
    one = like(cv)
    lay(one, clean(np.clip(np.floor(lev), 0, 5), 1), GOLD, m)
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)
    # 지붕. 짚올이 꼭지에서 부챗살로 퍼져 내려온다
    v = np.clip((y - top) / (eave - top), 0, 1.4)
    half = 1.5 * big + (hw * 1.10 - 1.5 * big) * np.clip(v, 0, 1) ** 0.62
    s = (x - cx) / half
    u = (x - cx) / (0.18 + 0.82 * v)
    jag = (fbm(x, x * 0, 1.7 * big**0.5, 9, seed + 3, 2) - 0.5) * 9 * big**0.7 + np.sqrt(np.clip(1 - s**2, 0, 1)) * hw * 0.18
    m = (np.abs(s) <= 1) & (y >= top) & (y < eave + jag)
    n = fbm(u + 90, y, 1.5 * big**0.5, 10 * big, seed + 4, 2) - 0.5
    lev = 3.7 - s * 1.5 - np.clip(s - 0.5, 0, 1) * 1.5 + n * 3.4 - np.clip((v - 0.86) * 5, 0, 1) * 0.9
    for vv in (0.40, 0.74):
        d = y - (top + (eave - top) * vv + np.sqrt(np.clip(1 - s**2, 0, 1)) * hw * 0.13)
        lev = np.where((d >= 0) & (d < big), lev - 1.8, np.where((d >= -2 * big) & (d < 0), lev + 0.5, lev))
    one = like(cv)
    lay(one, clean(np.clip(np.floor(lev), 0, 5), 1), GOLD, m)
    if line:
        over(cv, one, line)
    else:
        # 지붕 아래의 그늘
        lay(cv, x * 0, [GOLD[1]], (np.roll(alpha(one), max(1, round(2 * big)), 0)) & ~alpha(one) & alpha(cv) & (y > top + 3))
        cv.paste(one, 0, 0)
    # 묶은 꼭지. 올이 굵고 몇 가닥 안 되면 과자 봉지로 보이므로 한 덩이로 벌어지게 한다
    k = max(1.0, big * 0.8)
    t = np.clip((top + 2 - y) / (7 * k), 0, 1)
    half = k * (1.7 + 2.6 * t ** 1.3)
    s = (x - cx) / half
    tips = top + 2 - 7 * k * (0.62 + 0.5 * fbm((x - cx) + 70, x * 0, 1.3, 9, seed + 6, 1)) + np.abs(s) * 1.6 * k
    m = (np.abs(s) <= 1) & (y >= tips) & (y <= top + 3)
    n = fbm((x - cx) / (0.4 + 0.6 * t) + 50, y, 1.2, 12, seed + 7, 1) - 0.5
    one = like(cv)
    lay(one, np.clip(np.floor(3.4 - s * 1.4 + n * 3.4 + t * 0.6), 0, 5), GOLD, m)
    for q in range(max(2, round(1.7 * k))):
        lay(one, np.floor(((x + q) % 3) / 2), [PAPER[2], DIRT[2]], m & (np.round(y) == round(top) + q))
    over(cv, one, line or GOLD[1])


def weave(cv: Cv, m: np.ndarray, seed: int, bias: np.ndarray | float = 0.0) -> None:
    """멍석의 짚결. 비스듬한 올이 줄마다 엇갈린다. 다듬으면 올이 지워지므로 그대로 얹는다"""
    x, y = mesh(cv.w, cv.h)
    slant = np.where(np.floor(y / 4) % 2 == 0, x + y % 4, x - y % 4) % 5
    lev = 3.3 - (slant < 1) * 1.0 - (y % 4 == 3) * 0.4 + (fbm(x, y, 16, 5, seed, 2) - 0.5) * 1.6 + bias
    lay(cv, np.clip(np.floor(lev), 0, 4), MAT, m)


def dot(cv: Cv, px: int, py: int, r: int, line: str = DIRT[1]) -> None:
    """윷판의 점. 큰 점은 속에 붉은 동그라미가 하나 더 있다"""
    one = like(cv)
    one.oval(px - r, py - r + 1, r * 2 + 1, r * 2 - 1, IVORY[3])
    if r > 4:
        one.oval(px - r + 2, py - r + 3, r * 2 - 3, r * 2 - 5, RED[2]).oval(px - 2, py - 1, 5, 3, IVORY[3])
    cv.paste(one.outline(line), 0, 0)


# ---------------------------------------------------------------- 타일

def clay(var: int, plain: bool = False) -> Cv:
    """말굽에 다져진 붉은 흙"""
    cv = Cv(T, T).rect(0, 0, T, T, CLAY)
    # 옆 타일로 넘어가는 얼룩은 모든 번호가 같다. 없으면 타일 사이가 비어 줄이 선다
    for x, y, ln in ((20, 4, 7), (19, 12, 8), (21, 19, 6)):
        for k in range(ln):
            cv.px((x + k) % T, y, DIRT[3])
            if 1 < k < ln - 1:
                cv.px((x + k) % T, y + 1, DIRT[3])
    for x, y, i in scatter(28105, var, 5.4, 9, 3, 7 + var % 3):
        ln = 4 + i % 5
        cv.rect(x, y + 1, ln, 1, DIRT[3])
        if i % 3:
            cv.rect(x + 1, y, ln - 2, 1, DIRT[3])
        if i % 4 == 0:
            cv.rect(x + 2, y + 2, ln - 3, 1, DIRT[3])
    for x, y, i in scatter(28107, var, 7.0, 6, 2, 4 + var % 3):
        # 눌린 흙덩이. 밝은 윗면과 그늘이 붙어 다닌다
        ln = 3 + i % 3
        cv.rect(x, y, ln, 1, LACQ[4] if i % 2 else DIRT[4]).rect(x + 1, y + 1, ln - 1, 1, HAIR[3])
    if plain:
        return cv
    if var in (1, 4):
        strewn_straw(cv, ((5, 7, 5, 0.4), (13, 15, 6, -0.3)) if var == 1 else ((12, 5, 5, -0.4), (4, 17, 4, 0.3), (15, 19, 5, 0.2)), (HAIR[3], DIRT[4], DIRT[4]))
    if var == 5:
        # 다져져 얕아진 말굽 자국. 여섯에 하나꼴로 나오므로 또렷하면 같은 고리가 되풀이돼 보인다
        cv.grid(12, 9, HOOF, {"k": DIRT[3]})
    return cv


HOOF = ["..kkkk..", ".kkddkk.", "kkd..dkk", "kk....kk", "kk....kk", "lkk..kkl", ".l....l."]


def extra(var: int) -> Cv:
    cv = clay(6 + var, plain=True)
    if var == 0:
        for x, y in ((3, 3), (13, 12)):
            cv.grid(x, y, HOOF, {"k": SKIN[0], "d": HAIR[2], "l": DIRT[4]})
        strewn_straw(cv, ((12, 5, 7, 0.3), (2, 16, 6, -0.4), (4, 19, 7, 0.1), (15, 21, 5, -0.2)))
        return cv
    # 윷판의 점. 큰 동그라미 속에 작은 동그라미
    x, y = mesh(T, T)
    d = np.hypot((x - 11.5) / 8.4, (y - 11.5) / 7)
    worn = fbm(x, y, 3, 3, 28120, 2) > 0.26
    lay(cv, x * 0, [SKIN[0]], (np.hypot((x - 11.5) / 8.4, (y - 12.5) / 7) < 1.02) & (d > 0.98))
    lay(cv, (worn > 0) * 1.0, [PAPER[2], IVORY[3]], (d < 1) & (d > 0.72))
    lay(cv, (worn > 0) * 1.0, [PAPER[2], IVORY[3]], d < 0.38)
    strewn_straw(cv, ((1, 20, 6, -0.3), (17, 3, 5, 0.4)))
    return cv


def matting(var: int) -> Cv:
    """길에 깐 멍석. 비스듬한 올이 줄마다 엇갈린다"""
    cv = Cv(T, T).rect(0, 0, T, T, PAPER[1])
    x, y = mesh(T, T)
    row = np.floor(y / 4)
    slant = np.where(row % 2 == 0, x + y % 4, x - y % 4) % 6
    lay(cv, x * 0, [DIRT[4]], (slant < 2) | (y % 4 == 3))
    for a, b, i in scatter(28201, var, 7.0, 8, 2, 4 + var % 2):
        for k in range(3 + i % 5):
            cv.px(a + k, b + (k // 3 if i % 2 else 0), PAPER[2] if i % 3 else DIRT[3])
    if var == 2:
        strewn_straw(cv, ((6, 9, 6, 0.4), (12, 15, 5, -0.4)), (DIRT[3], BRASS[2], BRASS[3]))
    return cv


def matting_edge(mask: int) -> Cv:
    """멍석의 끝. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽이 흙과 맞닿는다. 새끼로 마무른 테가 돈다"""
    cv, top_ = clay(mask % 6, plain=True), matting(mask % 4)
    x, y = mesh(T, T)
    near = np.full(x.shape, 99.0)
    sides = ((1, y, x), (2, T - 1 - x, y), (4, T - 1 - y, x), (8, x, y))
    for bit, d, along in sides:
        if mask & bit:
            near = np.minimum(near, d - 2.5 - np.round(np.sin(2 * math.pi * along / T) * 0.8))
    for bits, (cx, cy) in ((3, (17, 6)), (6, (17, 17)), (12, (6, 17)), (9, (6, 6))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 4.0 - np.hypot(x - cx, y - cy)), near)
    on = near >= 0
    # 풀린 짚과 두께의 그늘
    lay(cv, x * 0, [SKIN[0]], ~on & (np.roll(on, 1, 0) & (y > 0) | np.roll(on, 1, 1) & (x > 0)))
    lay(cv, x * 0, [DIRT[4]], ~on & (near >= -2) & ((x * 7 + y * 5 + mask) % 11 < 2))
    cv.paste(Image.fromarray(np.where(on[:, :, None], np.array(top_.im), 0).astype(np.uint8), "RGBA"), 0, 0)
    hem = on & (near < 3)
    lay(cv, np.floor(((x + y) % 4) / 2) + (near < 1) * 0, [DIRT[3], PAPER[2]], hem)
    lay(cv, x * 0, [DIRT[2]], on & (near >= 3) & (near < 4))
    return cv


def wall_top(var: int) -> Cv:
    """위에서 내려다본 짚가리의 지붕. 그늘진 짚올이 처마 쪽으로 겹겹이 흘러내린다"""
    cv = Cv(T, T).rect(0, 0, T, T, BRASS[0])

    def straw(a: float, b: int, ln: int, lean: float, lit: bool, tip: bool) -> None:
        """올 한 가닥. 볕 받은 올은 오른쪽에 그늘이 붙는다. 타일 끝을 넘으면 반대쪽으로 이어진다"""
        for k in range(ln):
            xx, yy = round(a + k * lean), (b + k) % T
            cv.px((xx + 1) % T, yy, DIRT[0] if tip and k >= ln - 3 else DIRT[1])
            if lit:
                cv.px(xx % T, yy, DIRT[2])

    # 끝에 걸치는 올은 두 번호가 같다. 없으면 타일 사이가 비어 줄이 선다
    for a, b, ln, lean, lit in ((22, 3, 7, 0.4, True), (1, 13, 6, -0.45, False), (5, 21, 7, 0.3, True), (12, 20, 6, -0.4, False), (18, 21, 7, 0.45, False), (23, 17, 5, 0.3, False)):
        straw(a, b, ln, lean, lit, lit)
    for a, b, i in scatter(28402, var, 4.0, 6, 7, 17, 0.7):
        lean = (0.45, -0.4, 0.2, -0.25, 0.6, -0.6)[i % 6]
        # 볕 받은 올은 한쪽으로만 눕힌다. 양쪽이면 짝을 지어 산 모양으로 보인다
        straw(a + (4 if lean < 0 else 1), b, 4 + i % 4, lean, lean > 0 and i % 7 < 5, i % 3 == 0)
    return cv


RAIL = [LACQ[0], LACQ[1], DIRT[1], DIRT[2], DIRT[4]]


def wall_column(var: int) -> tuple[Cv, Cv]:
    """짚가리와 그 앞의 말목 울타리 두 칸(24x48). 말뚝과 가로대는 어느 번호나 같은 자리에서 만난다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    w = np.clip(np.minimum(x, T - 1 - x) / 4, 0, 1) * np.clip(np.abs(y - T + 0.5) / 4, 0.1, 1)
    tab = lambda *k: rng(*k).random((6, 16))
    n = (vnoise(x / 1.5, y / 8, tab(28501)) * (1 - w) + vnoise(x / 1.5, y / 8, tab(28502, var)) * w) - 0.5
    bump = np.sin(math.pi * (x + 0.5) / T) ** 2
    # 볏단을 쌓은 층
    layer = (y - 6 - np.sin(2 * math.pi * (x + 0.5) / T) * 1.2 + bump * (1.6, -1.4, 0.8)[var]) / 11
    p = layer % 1
    lev = 3.7 + n * 2.7 - (p < 0.18) * 1.5 + (p > 0.6) * 0.3 - np.clip((y - 20) / 26, 0, 1) * 1.1 + (bump - 0.4) * 0.5
    if var == 2:
        # 짚가리 둘이 맞닿은 골
        gap = np.abs(x - 17 + np.sin(y * 0.2) * 1.2) - np.clip((22 - y) / 9, 0, 2.0)
        lev = np.where(gap < 0, 0.5, np.where(gap < 2, lev - 1.2, lev))
    lay(cv, clean(np.clip(np.floor(lev), 1 - (y < 24), 5), 2), GOLD)
    # 지붕 끝에서 처진 짚. 양 끝 높이는 같다
    r = rng(28510, var)
    lip = np.interp(np.arange(T), np.linspace(0, T, 9), [5] + [int(k) for k in r.integers(4, 9, 7)] + [5])
    lip = np.round(lip + (np.arange(T) * 7 % 3)).astype(int)
    lay(cv, x * 0, [GOLD[1]], (y >= lip) & (y < lip + 2))
    lay(cv, clean(np.clip(np.floor(4.4 + n * 2.8 - (y < 2) * 1.6), 0, 5), 1), GOLD, y < lip)
    lay(cv, x * 0, [BRASS[0]], y < np.round(0.8 + (np.sin(x * 1.9) > 0.2)))

    # 발치의 흙과 흘러내린 짚
    foot = np.round(43 + np.sin(2 * math.pi * (x + 0.5) / T + 1) * 0.8 - bump * (0.6, 1.6, 0.2)[var])
    lay(cv, x * 0, [SKIN[0]], y >= foot)
    lay(cv, x * 0, [CLAY], y >= foot + 2 + (n > 0.05))
    # 가로대와 말뚝
    for y0 in (17, 33):
        off = np.round(np.sin(2 * math.pi * (x + 0.5) / T) * 0.7)
        q = y - y0 - off
        lay(cv, np.clip(3.9 - q * 0.9 + n * 1.2, 1, 4), RAIL, (q >= 0) & (q < 4))
        lay(cv, x * 0, [RAIL[0]], (q >= 4) & (q < 5))
    px, top = 9, (11, 12, 10)[var]
    q = x - px
    post = (q >= 0) & (q < 5) & (y >= top) & (y < 46)
    lay(cv, x * 0, [RAIL[0]], (q >= -1) & (q < 6) & (y >= top - 1) & (y < 46))
    lay(cv, np.clip(3.8 - q * 0.75 + n * 1.0, 1, 4), RAIL, post)
    cv.rect(px, top, 5, 2, DIRT[5]).rect(px + 3, top, 2, 2, DIRT[4])
    # 가로대를 동여맨 새끼줄
    for y0 in (17, 33):
        for k in range(4):
            cv.rect(px - 1, y0 + k, 7, 1, (PAPER[3], DIRT[3], PAPER[2], DIRT[2])[k])
    if var == 1:
        # 말뚝에 걸어 둔 고삐와 방울
        # 이웃 칸으로 넘어가지 않게 위 칸 안에서 끝낸다. 방울이 둘이면 눈으로 보이므로 셋을 건다
        one = Cv(T, h)
        strap = [(round(a), round(b)) for a, b in curve([(2, 10), (7, 13), (12, 14), (17, 13), (21, 10)], 5)]
        one.line(strap, RED[2], 2).line([(a, b - 1) for a, b in strap[:14]], RED[3])
        over(cv, one, LACQ[0])
        for bx, by in ((5, 13), (11, 16), (18, 13)):
            bell(cv, bx, by, 3)
    elif var == 2:
        one = Cv(T, h)
        one.poly([(8, 14), (4, 17), (4, 22), (7, 19)], BLUE[3]).poly([(12, 14), (14, 18), (13, 22), (10, 18)], BLUE[2]).rect(8, 13, 7, 3, BLUE[3]).rect(8, 13, 7, 1, BLUE[4])
        over(cv, one, NIGHT[1])
    # 바닥에 흩어진 짚
    strewn_straw(cv, (((2, 45, 5, 0.2), (15, 44, 6, -0.1)), ((4, 46, 6, -0.2), (16, 46, 4, 0)), ((1, 44, 5, 0.3), (16, 45, 5, 0.2)))[var])
    up_, dn_ = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn_.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn_


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": clay(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": matting(i) for i in range(4)} | {f"edge{i}": matting_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

def hay() -> Cv:
    """짚가리와 기대어 둔 쇠스랑"""
    cv = Cv(52, 58)
    strawfoot(cv, 25, 56, 24, 8, 28601)
    stack(cv, 24, 9, 54, 20, 3, 28600)
    one = like(cv)
    tube(one, [(47, 18, 1.2), (40, 53, 1.3)], WOOD[1:], 28605, 0.3)
    one.rect(43, 14, 9, 2, STEEL[2]).rect(43, 7, 2, 8, STEEL[3]).rect(46, 6, 2, 9, STEEL[3]).rect(50, 7, 1, 8, STEEL[2])
    over(cv, one)
    braid(cv, curve([(5, 40), (14, 45), (30, 46), (42, 41)], 8), 1.0, twist=4)
    ribbon(cv, 17, 43, SAEK[0], 11)
    return ink(cv)


def trough() -> Cv:
    """통나무를 파낸 말구유와 물통. 구유에 여물과 당근이 담겼다"""
    cv = Cv(54, 38)
    strawfoot(cv, 25, 36, 24, 6, 28611)
    for px in (7, 29):
        one = like(cv)
        tube(one, [(px, 22, 2.2), (px - 2, 34, 2.2)], WOOD, 28612, 0.3)
        tube(one, [(px + 2, 22, 2.2), (px + 5, 34, 2.2)], WOOD, 28613, 0.3)
        over(cv, one)
    # 안쪽과 여물
    x, y = mesh(cv.w, cv.h)
    one = like(cv)
    one.poly([(2, 13), (36, 13), (34, 18), (4, 18)], DIRT[0])
    over(cv, one)
    n = fbm(x, y, 1.6, 3, 28614, 2) - 0.5
    heap = 12 - 6 * np.sin(np.clip((x - 4) / 31, 0, 1) * math.pi) ** 0.7 + n * 3
    paint(cv, 3.8 - (x - 18) / 22 + n * 4 - (y - heap) * 0.16, GOLD[1:], (x >= 4) & (x <= 34) & (y >= heap) & (y < 17))
    for a, b in ((12, 7), (22, 6)):
        one = like(cv)
        tube(one, [(a, b - 1, 1.9), (a + 6, b + 5, 0.9)], [FOX[1], FOX[2], FIRE[2]], 28615, 0.1)
        one.line([(a - 1, b - 2), (a - 3, b - 5)], LEAF[3], 2).line([(a, b - 2), (a + 1, b - 5)], LEAF[4])
        over(cv, one)
    plankpoly(cv, [(1, 15), (37, 15), (35, 28), (4, 28)], WOOD[1:], 28616, 0.2)
    cv.rect(3, 15, 33, 1, DIRT[5])
    for px in (9, 28):
        cv.rect(px, 16, 3, 12, STEEL[1]).rect(px, 16, 1, 12, STEEL[2]).rect(px + 1, 18, 1, 1, STEEL[4]).rect(px + 1, 25, 1, 1, STEEL[4])
    # 물통
    drum_shape(cv, 45, 18, 36, 7.4, 6.2, WOOD[1:], 28617, 0.5, [(0.16, 0.28, [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]), (0.66, 0.78, [STEEL[0], STEEL[1], STEEL[2], STEEL[3]])])
    for px in (41, 45, 49):
        cv.rect(px, 23, 1, 7, DIRT[1])
    one = like(cv)
    one.oval(37, 15, 16, 7, DIRT[4]).oval(39, 16, 12, 5, BLUE[2]).rect(40, 17, 5, 1, BLUE[4]).rect(45, 19, 4, 1, BLUE[3])
    over(cv, one)
    one = like(cv)
    one.line([(38, 17), (39, 8), (45, 5), (51, 8), (52, 17)], PAPER[1], 2)
    over(cv, one)
    return ink(cv)


def posts() -> Cv:
    """고삐를 맨 말뚝 셋"""
    cv = Cv(50, 52)
    for i, (px, top, foot) in enumerate(((26, 5, 42), (8, 13, 48), (40, 11, 48))):
        one = like(cv)
        tube(one, [(px, top + 3, 4.0), (px, foot, 4.6)], WOOD, 28622 + i, 0.7)
        over(cv, one)
        one = like(cv)
        one.oval(px - 4, top, 9, 6, DIRT[5]).oval(px - 2, top + 1, 5, 3, DIRT[3]).px(px, top + 2, DIRT[1])
        over(cv, one)
        # 밑동에 북돋운 흙
        ball(cv, px, foot, 7.4, 3.4, [LACQ[1], SKIN[0], CLAY, DIRT[4]], 28625 + i)
    # 말뚝 사이에 늘어진 고삐
    for pts in ([(8, 22), (13, 34), (20, 32), (26, 14)], [(26, 14), (31, 26), (36, 27), (40, 20)]):
        braid(cv, curve(pts, 6), 1.2, twist=4)
    for px, yy in ((8, 21), (26, 13), (40, 19)):
        braid(cv, [(px - 5, yy), (px + 5, yy + 1)], 1.2, twist=4)
        braid(cv, [(px - 5, yy + 3), (px + 5, yy + 4)], 1.2, twist=4)
    # 말에서 벗겨 걸어 둔 굴레와 방울
    one = like(cv)
    one.line([(round(a), round(b)) for a, b in curve([(38, 22), (32, 30), (33, 39), (40, 43), (46, 38), (46, 29), (42, 22)], 6)], RED[2], 2)
    one.line([(33, 33), (46, 33)], RED[3], 2)
    over(cv, one)
    for bx, by in ((34, 38), (40, 41), (46, 37)):
        bell(cv, bx, by, 3)
    ribbon(cv, 8, 28, SAEK[0], 13)
    return ink(cv)


def roll(cv: Cv, x0: float, x1: float, cy: float, r: float, seed: int, cols: Sequence[str]) -> None:
    """둘둘 만 멍석 한 개. 왼쪽 마구리에 말린 켜가 보인다"""
    x, y = mesh(cv.w, cv.h)
    v = (y - cy) / r
    end = r * 0.66
    bow = end * np.sqrt(np.clip(1 - v**2, 0, 1))
    m = (np.abs(v) <= 1) & (x >= x0) & (x <= x1 + bow + ((np.floor(y) * 5 + seed) % 3))
    one = like(cv)
    weave(one, m, seed, 0.2 - v * 1.5)
    # 묶은 끈
    for q in (0.30, 0.74):
        band = m & (np.abs(x - x0 - (x1 - x0) * q - bow) < 1.6)
        lay(one, np.clip(np.floor(1.6 - v * 1.2), 0, 2), cols, band)
    over(cv, one)
    one = like(cv)
    d = np.hypot((x - x0) / end, v)
    a = np.arctan2(v, (x - x0) / end)
    coil = (d * 2.7 + a / (2 * math.pi)) % 1
    lay(one, (coil < 0.40) * 1.0, [PAPER[3], DIRT[2]], d <= 1)
    lay(one, x * 0, [PAPER[3]], (d <= 1) & (d > 0.86) & (v < 0.1))
    over(cv, one)


def mats() -> Cv:
    """둘둘 만 멍석 더미. 하나는 풀려 윷판의 점이 드러났다"""
    cv = Cv(54, 46)
    x, y = mesh(cv.w, cv.h)
    roll(cv, 9, 42, 11, 8.6, 28633, SAEK[0])
    roll(cv, 7, 44, 26, 8.6, 28632, SAEK[2])
    # 아래 것에서 풀려 나온 자락
    one = like(cv)
    one.poly([(9, 33), (48, 33), (52, 43), (3, 43)], WHITE)
    m = alpha(one)
    one = like(cv)
    weave(one, m, 28634, (y < 35) * -1.4)
    lay(one, np.floor(((x + y) % 4) / 2), [RED[1], RED[2]], m & (y >= 42))
    over(cv, one)
    for px in range(4, 52, 3):
        cv.rect(px, 44, 1, 1, PAPER[2])
    for k, px in enumerate((11, 19, 27, 35, 44)):
        cv.oval(px - 3, 36, 7, 4, IVORY[3])
        if k in (0, 4):
            cv.rect(px - 1, 37, 3, 2, RED[2])
    return ink(cv)


def flags() -> Cv:
    """색동 깃발을 단 장대"""
    cv = Cv(40, 68)
    pole(cv, 8, 6, 62, 1.7, 28641)
    saekflag(cv, 11, 9, 27, 21, 0.4, 0, 4, 2.4)
    one = like(cv)
    # 아래에 단 작은 붉은 깃발
    for i in range(16):
        t = i / 15
        up = 36 + math.sin(t * 5 + 2) * 1.6 * t + t * 4
        for j in range(max(1, round(9 * (1 - t)))):
            one.px(11 + i, round(up + j), SAEK[2][2 if j == 0 else 1 if math.sin(t * 5 + 3) > -0.3 else 0])
    over(cv, one)
    # 붉은 술을 단 놋쇠 꼭지
    one = like(cv)
    one.poly([(6, 7), (10, 7), (12, 12), (4, 12)], RED[2]).line([(6, 7), (4, 12)], RED[3]).line([(9, 8), (10, 12)], RED[1])
    over(cv, one)
    one = like(cv)
    one.oval(5, 1, 7, 7, BRASS[2]).oval(6, 2, 3, 3, BRASS[3]).rect(6, 7, 5, 1, BRASS[1])
    over(cv, one)
    ribbon(cv, 8, 48, SAEK[0], 9)
    for i, (px, py, r) in enumerate(((4, 63, 3.6), (14, 63, 4.0), (9, 64, 3.6))):
        ball(cv, px + 1, py, r, 2.9, [ROCK[1], ROCK[2], ROCK[4], IVORY[2]], 28643 + i)
    return ink(cv)


def yuts() -> Cv:
    """던져진 커다란 윷가락 넷. 셋은 젖혀지고 하나는 엎어졌다"""
    cv = Cv(54, 34)
    x, y = mesh(cv.w, cv.h)
    strewn_straw(cv, ((3, 30, 9, 0), (40, 29, 8, 0.1)))
    yut(cv, 28, 9, -0.12, 44, 5.0, False, 28651)
    yut(cv, 16, 18, 0.42, 30, 4.8, True, 28652)
    yut(cv, 39, 20, -0.62, 32, 4.8, True, 28653)
    yut(cv, 25, 26, 0.06, 44, 5.0, True, 28654)
    return ink(cv)


def flames(cv: Cv, cx: float, foot: float, w: float, tall: float, k: int, seed: int) -> None:
    """솥 밑의 불. 장마다 혀의 키가 다르다"""
    x, y = mesh(cv.w, cv.h)
    best = np.full(x.shape, -9.0)
    for i, (at, h, r) in enumerate(((-0.72, 0.62, 0.38), (-0.38, 0.94, 0.42), (0.02, 0.86, 0.50), (0.40, 1.0, 0.42), (0.74, 0.60, 0.36))):
        hh = tall * h * (1.0 if (i + k) % 2 else 0.80)
        v = (foot - y) / hh
        sway = np.sin(v * 3.2 + k * 2.6 + i) * 1.6 * np.clip(v, 0, 1)
        half = w * r * np.clip(1 - v, 0, 1) ** 0.75 * (0.72 + 0.5 * np.clip(v, 0, 0.5))
        q = np.abs(x - cx - at * w - sway) / np.maximum(half, 0.3)
        best = np.maximum(best, np.where((v >= 0) & (v <= 1) & (q <= 1), 3.9 - q * 1.7 - v * 2.0, -9))
    one = like(cv)
    lay(one, clean(np.clip(np.floor(best), 0, 3), 1), [FIRE[1], FIRE[2], FIRE[3], FIRE[4]], best > -5)
    over(cv, one, FIRE[0])


def lamp(k: int) -> Cv:
    """떡국 솥을 건 솥불. 불이 너울거리고 김이 오른다"""
    cv = Cv(38, 56)
    top_ = Cv(38, 46)
    pot(top_, k)
    # 솥 밑에 불이 넉넉히 보이도록 솥을 먼저 그려 위로 올리고 불은 그 앞에 피운다
    cv.paste(top_, 0, 1)
    flames(cv, 19, 51, 13, 19, k, 1)
    for a, b in (((5, 52), (26, 49)), ((33, 52), (12, 49))):
        one = like(cv)
        tube(one, [(*a, 1.9), (*b, 1.9)], WOOD, 28661, 0.4)
        one.oval(a[0] - 2, a[1] - 2, 4, 4, PAPER[2])
        over(cv, one)
    for i, (px, py) in enumerate(((5, 46), (33, 46))):
        ball(cv, px, py, 4.6, 6.6, [ROCK[1], ROCK[2], ROCK[4], IVORY[2]], 28663 + i)
    ink(cv)
    # 김에는 외곽선을 두르지 않는다. 양쪽에 하나씩 세우면 뿔로 보이므로 한 줄기로 뭉쳐 비스듬히 올린다
    for i, (a, b, r) in enumerate(((25, 10, 2.2), (28, 7, 3.0), (32, 4, 2.6)) if k else ((24, 10, 2.0), (27, 8, 2.6), (30, 5, 3.4))):
        cloud(cv, [(a, b, r)], 11, 28667 + i, (STEEL[3], STEEL[4], WHITE, WHITE))
    return cv


def pot(cv: Cv, k: int) -> None:
    """나무 뚜껑을 덮은 무쇠솥. 밑이 불빛에 달았다"""
    x, y = mesh(cv.w, cv.h)
    d = np.hypot((x - 19) / 13, (y - 21) / 14)
    paint(cv, 3.2 - (x - 19) / 13 * 1.8 - (y - 21) / 14 * 1.4, IRON, (d < 1) & (y > 17))
    lay(cv, clean((y > 32) * 1.0 + (y > 34 - k), 1), [LACQ[1], LACQ[2], FIRE[1]], (d < 0.96) & (y > 30))
    one = like(cv)
    one.rect(3, 17, 32, 4, IRON[2]).rect(3, 17, 22, 1, STEEL[2]).rect(4, 20, 30, 1, IRON[1])
    over(cv, one)
    # 나무 뚜껑. 끓어 한쪽이 들썩인다
    lift = 1 if k else 0
    one = like(cv)
    one.poly([(6, 16 - lift), (10, 12 - lift), (28, 12), (32, 16)], DIRT[3]).line([(10, 12 - lift), (28, 12)], DIRT[5]).line([(6, 16 - lift), (32, 16)], DIRT[1]).rect(15, 12, 1, 4, DIRT[2]).rect(23, 12, 1, 4, DIRT[2]).rect(17, 9 - lift, 5, 3, DIRT[2]).rect(17, 9 - lift, 5, 1, DIRT[4])
    over(cv, one)


def board_points() -> list[tuple[float, float, bool]]:
    """윷판의 스물아홉 점 (가로, 세로 0~1, 큰 점인가)"""
    out = []
    for i in range(6):
        t = i / 5
        for p in ((t, 0.0), (t, 1.0), (0.0, t), (1.0, t)):
            if (*p, i in (0, 5)) not in out:
                out.append((*p, i in (0, 5)))
    for t in (1 / 6, 2 / 6, 4 / 6, 5 / 6):
        out += [(t, t, False), (1 - t, t, False)]
    return out + [(0.5, 0.5, True)]


def token(cv: Cv, x: int, y: int, cols: Sequence[str]) -> None:
    """윷말. 나무를 깎은 작은 말. 13x12"""
    one = like(cv)
    one.grid(x, y, [
        "...h.h.......",
        "..hhmmd......",
        ".hhkmmdd.....",
        "hhmmmmmd.....",
        "hmm.mmmmhhhmd",
        "....hmmmmmmmd",
        "....hmmmmmmdd",
        "....hmmmmmmd.",
        "....hmd..hmd.",
        "....hmd..hmd.",
        "....hmd..hmd.",
    ], {"h": cols[2], "m": cols[1], "d": cols[0], "k": INK})
    over(cv, one)


def seat() -> Cv:
    """왕의 자리: 넓게 편 멍석, 세워 건 커다란 윷판, 북, 줄지은 색동 깃발. 왕이 가운데 아래를 가리므로 볼 것은 위와 양옆에 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    strawfoot(cv, 80, 144, 78, 10, 28701)
    # 뒤에 줄지은 깃발. 가운데가 높다
    for i, (px, top) in enumerate(((8, 26), (31, 14), (54, 6), (77, 3), (100, 7))):
        pole(cv, px, top, 112, 1.6, 28702 + i)
        saekflag(cv, px + 3, top + 3, 19, 17, 0.5 + i * 1.3, i * 2, 4, 1.8)
        one = like(cv)
        one.rect(px - 1, top - 2, 3, 3, BRASS[2]).px(px - 1, top - 2, BRASS[3])
        over(cv, one)
    # 바닥에 편 멍석
    one = like(cv)
    one.poly([(12, 106), (148, 106), (158, 140), (2, 140)], WHITE)
    m = alpha(one)
    one = like(cv)
    weave(one, m, 28710, -(x - 60) / 130 - (y < 118) * 0.6)
    over(cv, one)
    inner = np.roll(m, 4, 0) & np.roll(m, -4, 0) & np.roll(m, 4, 1) & np.roll(m, -4, 1)
    lay(cv, np.floor(((x + y) % 6) / 3), [RED[1], RED[2]], m & ~inner)
    lay(cv, x * 0, [LACQ[1]], m & ~np.roll(m, -1, 0))
    for px in range(3, 158, 4):
        cv.rect(px, 141, 2, 3, PAPER[2]).px(px + 1, 143, DIRT[3])
    # 세워 건 윷판
    for px in (30, 124):
        one = like(cv)
        tube(one, [(px, 30, 3.4), (px, 118, 4.0)], WOOD, 28720 + px, 0.6)
        over(cv, one)
    one = like(cv)
    tube(one, [(22, 36, 2.8), (132, 36, 2.8)], WOOD, 28725, 0.6)
    over(cv, one)
    one = like(cv)
    one.rect(36, 42, 83, 72, WHITE)
    m = alpha(one)
    one = like(cv)
    weave(one, m, 28711, -(x - 60) / 110)
    over(cv, one)
    edge = m & ((x < 39) | (x > 115) | (y < 45) | (y > 110))
    lay(cv, np.floor(((x + y) % 6) / 3), [BLUE[1], BLUE[2]], edge)
    for px in range(40, 118, 12):
        braid(cv, [(px, 34), (px + 1, 44)], 1.0, twist=4)
    for u, v, big in board_points():
        dot(cv, round(47 + u * 61), round(52 + v * 51), 6 if big else 3)
    # 흰 말 하나만 벌써 다 돌아 붉은 방석을 차지했다. 나머지는 첫 밭 언저리에 모여 있다
    one = like(cv)
    one.rect(96, 48, 20, 6, RED[2]).rect(97, 47, 18, 8, RED[2]).rect(97, 47, 17, 2, RED[3]).rect(97, 54, 18, 1, RED[1])
    for px in (96, 114):
        one.rect(px, 49, 2, 3, BRASS[2])
    over(cv, one)
    token(cv, 99, 38, (STEEL[2], IVORY[3], WHITE))
    for px, py, c in ((86, 95, SAEK[0]), (99, 86, SAEK[2]), (100, 98, SAEK[4])):
        token(cv, px, py, c)
    # 북. 바닥에 두면 왕의 엉덩이에 다 가려 기둥에 높이 꿰어 세운다
    for a, b in (((123, 138), (139, 116)), ((155, 138), (141, 116))):
        one = like(cv)
        tube(one, [(*a, 2.6), (*b, 2.4)], LACQ, 28730, 0.3)
        over(cv, one)
    one = like(cv)
    tube(one, [(140, 6, 2.0), (140, 134, 3.0)], LACQ, 28732, 0.4)
    over(cv, one)
    for yy in (113, 117):
        braid(cv, [(135, yy), (146, yy + 1)], 1.4, twist=4)
    barrel(cv, 133, 147, 28, 18, 9, 28731)
    one = like(cv)
    one.oval(137, 1, 7, 7, BRASS[2]).oval(138, 2, 3, 3, BRASS[3])
    over(cv, one)
    # 북 밑에 드리운 색동 자락과 걸어 둔 북채
    for px, c, ln in ((136, SAEK[2], 26), (145, SAEK[0], 32)):
        ribbon(cv, px, 50, c, ln)
    stick(cv, (131, 96), (149, 88))
    # 윷가락 넷을 꽂은 통
    for i, (px, lean) in enumerate(((9, -0.10), (17, 0.04), (25, 0.14))):
        yut(cv, px + 2, 96, math.pi / 2 + lean, 44, 4.4, i != 1, 28740 + i)
    drum_shape(cv, 18, 108, 137, 14, 12, WOOD[1:], 28745, 0.5, [(0.14, 0.26, SAEK[0]), (0.74, 0.86, SAEK[2])])
    one = like(cv)
    one.line([(6, 109), (30, 109)], DIRT[5])
    cv.paste(one, 0, 0)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"hay": hay(), "trough": trough(), "posts": posts(), "mats": mats(), "flags": flags(), "yuts": yuts(), "lamp0": lamp(0), "lamp1": lamp(1), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

SKYLINE = 78
SUN = (268, 34)


def sky(cv: Cv) -> None:
    """높고 푸른 오후 하늘. 해 둘레가 가장 밝다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 70, 5, 29001, 3) - 0.5
    v = y + n * 16
    lev = np.where(y < 4, 0, 0.0 + (v > 13) + (v > 46) + (v > 66))
    d = np.hypot((x - SUN[0]) / 1.25, (y - SUN[1]) * 1.1) + (fbm(x, y, 26, 4, 29004, 2) - 0.5) * 34
    lev = np.maximum(lev, np.where(y < 4, 0, (d < 92) * 1.0 + (d < 60) + (d < 36)))
    lay(cv, clean(lev, 2), [BLUE[2], BLUE[3], BLUE[4], STEEL[4]], y < SKYLINE + 2)
    r = np.hypot(x - SUN[0], y - SUN[1])
    lay(cv, np.clip(np.floor((25 - r) / 4), 0, 3), [GLOW, FIRE[4], FIRE[4], WHITE], (r < 25) & (y > 3))
    # 높이 뜬 새털구름. 바람을 따라 한쪽으로 빗겨 흐른다
    a = fbm(x + y * 2.6, y - x * 0.10, 34, 2.6, 29002, 3)
    band = np.exp(-(((y - 20 + x * 0.02) / 13) ** 2)) * 0.16 + fbm(x, y, 90, 30, 29003, 2) * 0.24
    lay(cv, clean((a + band > 0.90) + 0.0, 1), [STEEL[4], WHITE], (clean((a + band > 0.85) + 0.0, 2) > 0) & (y > 4) & (r > 30) & (y < 50))


def clouds(cv: Cv) -> None:
    cloud(cv, [(70, 70, 10), (84, 62, 13), (102, 54, 15), (121, 58, 13), (138, 66, 11), (152, 72, 8), (112, 68, 14)], 77, 29010)
    cloud(cv, [(352, 72, 8), (366, 64, 12), (384, 55, 15), (404, 58, 14), (420, 66, 12), (394, 68, 15)], 77, 29011)


def hills(cv: Cv) -> None:
    x, y = mesh(BW, BH)
    for base, amp, lam, ramp, seed in ((74, 26, 62, [BLUE[4], PURPLE[4], STEEL[4]], 29020), (80, 20, 40, [NIGHT[4], PURPLE[3], BLUE[4]], 29021)):
        ridge = base - (fbm(x, x * 0, lam, 9, seed, 3) - 0.15) * amp
        # 능선마다 왼쪽 비탈이 볕을 받는다
        slope = fbm(x + 5, x * 0, lam, 9, seed, 3) - fbm(x - 5, x * 0, lam, 9, seed, 3)
        n = fbm(x + y, y, 16, 5, seed + 5, 2) - 0.5
        lay(cv, clean(np.clip(np.floor(1.4 + slope * 9 + n * 1.6 - (y - ridge) * 0.03), 0, 2), 2), ramp, (y >= ridge) & (y < SKYLINE + 8))


# 달리는 말. 다리를 뻗은 꼴과 모은 꼴
RUNNERS = [[
    "....d......................",
    "...hmd.....................",
    "..hhmmdd...................",
    ".hhmmmmddd.............ddd.",
    "hhhm.mmmmdhhhhhhhhhm.ddddd.",
    "hh....mmmmmmmmmmmmmmddd.dd.",
    "......mmmmmmmmmmmmmmm...d..",
    "......mmmmmmmmmmmmmmm......",
    ".....mmmdd.......mmmdd.....",
    "...mmm.dd.......dd..mmm....",
    ".mmm..dd.........dd...mmm..",
    "mm...dd...........dd....mm.",
], [
    "....d......................",
    "...hmd.....................",
    "..hhmmdd...............dd..",
    ".hhmmmmddd...........dddd..",
    "hhhm.mmmmdhhhhhhhhhmddd.d..",
    "hh....mmmmmmmmmmmmmmd...d..",
    "......mmmmmmmmmmmmmmm......",
    "......mmmmmmmmmmmmmmm......",
    ".......mmm.dd..dd.mmm......",
    "........mmmd....dmmm.......",
    ".........mmdd..ddmm........",
    "..........mm....mm.........",
]]
COATS = [(LACQ[0], LACQ[1], LACQ[3]), (DIRT[0], DIRT[2], DIRT[4]), (HAIR[0], HAIR[1], HAIR[3]), (FOX[0], FOX[1], FOX[2]), (IVORY[0], IVORY[2], IVORY[3])]


def herd(cv: Cv) -> None:
    """지평선을 달려오는 말 떼와 흙먼지. 왕은 벌써 도착했는데 이들은 아직 멀다"""
    dust = [PURPLE[3], SKIN[2], SKIN[3], GLOW]
    cloud(cv, [(322, 82, 6), (336, 76, 8), (350, 70, 10), (366, 64, 12), (384, 59, 14), (404, 56, 16), (426, 60, 15), (448, 68, 13), (470, 76, 12), (416, 76, 16), (380, 78, 13), (352, 82, 10)], 92, 29030, dust)
    r = rng(29031)
    for i, (px, py) in enumerate(((364, 70), (333, 74), (374, 83), (342, 88), (308, 84))):
        d, m, h = COATS[(1, 4, 2, 0, 3)[i]]
        # 흙먼지는 꽁무니 뒤에만 깐다. 발치까지 덮으면 말이 구름에 묻힌다
        cloud(cv, [(px + 29 + int(r.integers(0, 3)), py + 9, 4.4), (px + 36, py + 7, 5.4)], py + 13, 29040 + i, dust[1:] + [WHITE])
        one = like(cv)
        one.grid(px, py, RUNNERS[i % 2], {"d": d, "m": m, "h": h})
        over(cv.paste(one.copy().outline(PURPLE[1]), 0, 0), one)


def plain(cv: Cv) -> None:
    """먼 들판. 벼를 벤 그루터기 밭이 띠처럼 겹치고 짚가리가 점점이 섰다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 40, 1.8, 29050, 3) - 0.5
    d = np.maximum(y - 70, 1)
    # 그루터기 줄은 먼 데로 모이고 볕과 구름 그늘이 번갈아 진다
    row = np.abs(((x - 240) / d * 3 + 40) % 1 - 0.5)
    lev = 1.7 + n * 3.0 - (row < 0.13) * 0.8 * (y > 86) + (y < 82) * 0.8
    lay(cv, clean(np.clip(np.floor(lev), 0, 3), 1), [DIRT[3], DIRT[4], BRASS[2], BRASS[3]], (y >= SKYLINE) & (y < 122))
    lay(cv, x * 0, [BRASS[1]], (y >= SKYLINE) & (y < SKYLINE + 1))
    for i, (px, py, k) in enumerate(((92, 85, 5), (104, 90, 7), (204, 84, 4), (216, 88, 6), (234, 93, 8), (268, 85, 4), (292, 97, 8))):
        lay(cv, x * 0, [SKIN[0]], np.hypot((x - px - k * 0.8) / (k * 1.5), (y - py) / (k * 0.36)) < 1)
        rick(cv, px, py, k, 29080 + i)


def rick(cv: Cv, cx: float, foot: float, r: float, seed: int) -> None:
    """멀리 보이는 작은 짚가리"""
    x, y = mesh(cv.w, cv.h)
    v = (foot - y) / (r * 1.9)
    half = r * np.where(v < 0.48, 0.86, np.clip(1 - (v - 0.48) / 0.56, 0, 1) ** 0.6 * 1.12)
    s = (x - cx) / np.maximum(half, 0.4)
    m = (v >= 0) & (v <= 1.04) & (np.abs(s) <= 1)
    lev = 3.5 - s * 1.6 + (fbm(x, y, 1.6, 3, seed, 1) - 0.5) * 1.6 - (np.abs(v - 0.45) < 0.07) * 1.6
    lay(cv, clean(np.clip(np.floor(lev), 0, 5), 1), [LACQ[2], *GOLD[1:]], m)
    lay(cv, x * 0, [SKIN[0]], (np.roll(m, 1, 1) | np.roll(m, -1, 0)) & ~m & (y <= foot))


def king(cv: Cv) -> None:
    """앞발을 든 왕의 모습으로 피어오른 흙먼지. 들판보다 먼저 그려 지평선 너머에 둔다"""
    cv.paste(horse(), 0, 0)


def horse() -> Cv:
    """앞발을 든 말 모양의 흙먼지 구름. 싸우는 왕과 헷갈리지 않게 윤곽선 없이 세 빛깔로만 그린다. 해가 있는 오른쪽 위가 밝다"""
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    edge, soft = fbm(x, y, 7, 6, 29101, 2) - 0.5, fbm(x, y, 11, 8, 29102, 2) - 0.5
    lev, on = np.zeros(x.shape), np.zeros(x.shape, bool)

    def puff(blobs: Sequence[tuple[float, float, float]], bias: float, rough: float = 0.6) -> None:
        """이어진 먼지 덩이. 앞서 그린 덩이 위에 겹친다"""
        nonlocal lev, on
        best, lit = np.full(x.shape, 9.0), np.zeros(x.shape)
        for bx, by, r in blobs:
            nx, ny = (x - bx) / r, (y - by) / r
            d = np.hypot(nx, ny) + edge * rough
            lit = np.where(d < best, nx * 0.75 - ny * 0.95, lit)
            best = np.minimum(best, d)
        lev, on = np.where(best < 1, 1.45 + bias + lit + soft * 2.0, lev), on | (best < 1)

    # 지평선에 깔린 먼지와 뒤로 날리는 꼬리
    puff([(82, 70, 9), (92, 73, 8), (104, 75, 8), (116, 76, 8), (128, 78, 9), (146, 79, 9), (161, 80, 7), (174, 81, 6), (187, 81, 5), (199, 81, 4)], -0.35)
    puff([(95, 61, 2.6), (99, 54, 4.4), (106, 48, 5.6), (115, 46, 6.4), (124, 51, 7)], -0.2)
    # 먼 앞다리
    puff(smooth([(174, 46, 7), (187, 40, 5.6), (198, 40, 4.6), (204, 46, 3.4), (205, 51, 3.4)]), -0.9)
    puff([(204, 54, 3.4), (209, 54, 3.8)], -0.7)
    # 등과 배에 뭉친 먼지, 그 앞의 몸
    puff([(126, 62, 8), (134, 54, 7), (143, 49, 7), (152, 44, 6.4)], 0.1)
    puff([(150, 72, 7), (160, 67, 6.4), (170, 62, 6)], -0.7)
    puff(smooth([(137, 69, 13.5), (151, 59, 13), (168, 49, 13)]), -0.3)
    # 목, 귀, 머리
    puff(smooth([(172, 43, 12.5), (180, 32, 10.5), (187, 22, 9.4)]), -0.1, 0.4)
    puff(smooth([(183, 15, 3.4), (183, 10, 2.6), (184, 6, 1.4)]), -0.2, 0.1)
    puff(smooth([(190, 14, 3.6), (191, 9, 2.8), (193, 5, 1.4)]), 0.1, 0.1)
    puff(smooth([(190, 20, 9.6), (201, 25, 7.4), (213, 31, 7)]), -0.15, 0.35)
    # 바람에 쓸린 갈기. 뒤로 갈수록 잘게 흩어진다
    puff([(183, 14, 5.4), (175, 12, 5), (167, 14, 3.8), (160, 13, 2.6), (154, 15, 1.6)], 0.1)
    puff([(177, 25, 6.4), (168, 23, 5.4), (159, 25, 4), (152, 24, 2.6), (146, 26, 1.6)], 0.0)
    puff([(170, 37, 7), (160, 34, 6), (150, 36, 4.4), (142, 35, 2.8), (135, 37, 1.6)], -0.1)
    # 가까운 앞다리
    puff(smooth([(170, 56, 8.6), (185, 55, 6.4), (195, 55, 5), (198, 62, 3.8), (197, 66, 3.8)]), -0.05)
    puff([(194, 69, 3.6), (200, 69, 4.4)], 0.0)
    lay(cv, clean(np.clip(np.floor(lev), 0, 2), 3), [SKIN[3], GLOW, WHITE], clean(on + 0.0, 2) > 0)
    # 웃느라 감은 눈
    return cv.line([(196, 22), (199, 20), (203, 23)], SKIN[2])


def thrown(cv: Cv) -> None:
    """해를 가로질러 날아가는 윷가락 넷"""
    for i, (cx, cy, a, flat) in enumerate(((236, 26, -0.9, True), (262, 44, 0.35, False), (282, 20, 0.95, True), (306, 40, -0.30, True))):
        yut(cv, cx, cy, a, 31, 5.0, flat, 29200 + i)
        for k in (-1, 1):
            # 도는 자취
            q = a + math.pi / 2
            ex, ey = cx + math.cos(a) * 17 * k, cy + math.sin(a) * 17 * k
            for s in range(3, 9):
                cv.px(round(ex + math.cos(q) * s * k), round(ey + math.sin(q) * s * k + 0.05 * s * s), WHITE)


def ground_shape() -> np.ndarray:
    x = np.arange(BW, dtype=float)
    return 106 + ((x - 240) / 240) ** 2 * 8 + (fbm(x, x * 0, 17, 5, 29301, 2) - 0.5) * 4


def onfield(u: float, v: float) -> tuple[float, float, float]:
    """윷판의 자리(0~1)를 화면의 자리로 옮긴다. 셋째 값은 원근의 크기"""
    # 먼 변은 y 117, 가까운 변은 y 228
    depth = 1 / (1 + (1 - v) * 1.6)
    # 폭이 더 넓으면 가까운 두 귀의 큰 점이 앞쪽 소품에 가려 판으로 읽히지 않는다
    return 240 + (u - 0.5) * 314 * depth, 48 + 180 * depth, depth


def ground(cv: Cv) -> None:
    """싸우는 붉은 흙마당. 커다란 윷판의 점을 희게 그려 놓았다. 가운데 점은 닳아 희미하다"""
    x, y = mesh(BW, BH)
    edge = ground_shape()[None, :]
    e = y - edge
    land = e >= 0
    d = np.maximum(y - 60, 1)
    u, v = (x - 240) / d * 100, 9000 / d
    far = np.hypot((x - 240) / 205, (y - 176) / 78)
    n = fbm(u, v, 30, 4.2, 29310, 3) - 0.5
    g = fbm(u, v, 13, 1.5, 29311, 2) - 0.5
    lay(cv, clean((n + g * 0.5 > 0.10) + 0.0, 3), [CLAY, DIRT[3]], land)
    lay(cv, x * 0, [LACQ[4]], land & (clean((g - n * 0.4 > 0.20) + 0.0, 2) > 0) & (far > 0.72))
    # 가장자리로 갈수록 짚이 깔린다. 가운데까지 번지면 몹이 묻힌다
    rim_ = np.clip(far - 0.92, 0, 1) * 2.2 + (n * 1.3 + g * 0.8) * np.clip((far - 0.70) * 3, 0, 1)
    lay(cv, clean(np.clip(np.floor((rim_ - 0.22) * 4), 0, 2), 2), [DIRT[4], BRASS[2], BRASS[3]], land & (clean((rim_ > 0.24) + 0.0, 3) > 0))
    lay(cv, x * 0, [SKIN[0]], (e >= -1) & (e < 0.6))
    lay(cv, x * 0, [DIRT[4]], (e >= 0.6) & (e < 2.4 + n * 5))
    # 윷판
    worn = fbm(x, y, 4, 2, 29320, 2)
    # 점을 잇는 줄. 흩어진 흰 돌이 아니라 한 판으로 보이게 한다. 몹이 서는 자리라 흙과 가까운 빛깔로 군데군데 끊는다
    line = Cv(BW, BH)
    for p, q in (((0, 0), (1, 0)), ((1, 0), (1, 1)), ((1, 1), (0, 1)), ((0, 1), (0, 0)), ((0, 0), (1, 1)), ((1, 0), (0, 1))):
        rim_line = 0 in (p[0] - q[0], p[1] - q[1])
        pts = [onfield(p[0] + (q[0] - p[0]) * i / 40, p[1] + (q[1] - p[1]) * i / 40)[:2] for i in range(41)]
        line.line([(round(a), round(b)) for a, b in pts], WHITE, 2 if rim_line else 1)
    lay(cv, x * 0, [DIRT[4]], alpha(line) & (fbm(x, y, 9, 4, 29321, 2) > 0.42))
    for a, b, big in board_points():
        cx, cy, k = onfield(a, b)
        rx, ry = (21 if big else 13) * k, (8.0 if big else 5.0) * k
        q = np.hypot((x - cx) / rx, (y - cy) / ry)
        mid = 0 < a < 1 and 0 < b < 1
        if mid:
            lay(cv, x * 0, [DIRT[4]], land & (q < 1) & (q > (0.66 if big else 0.45)) & (worn > 0.40))
            continue
        lay(cv, x * 0, [SKIN[0]], land & (np.hypot((x - cx) / rx, (y - cy - 1.2) / ry) < 1.03) & (q >= 1))
        lay(cv, (worn > 0.36) * 1.0, [PAPER[2], IVORY[3]], land & (q < 1))
        if big:
            lay(cv, x * 0, [LACQ[3]], land & (q < 0.70) & (q > 0.42))


def bigstack(flip: bool) -> Cv:
    """화면 끝에 솟은 짚가리와 말목 울타리"""
    w, h = 116, 190
    cv = Cv(w, h)
    x, y = mesh(w, h)
    stack(cv, 28 if not flip else 22, 22 if not flip else 36, 164, 56 if not flip else 52, 6, 29401 + flip)
    braid(cv, curve([(-4, 74), (20, 84), (46, 82), (78, 66)], 8), 1.6, twist=6)
    # 앞의 말목 울타리
    for a, b in (((-4, 128), (104, 132)), ((-4, 146), (106, 151))):
        one = like(cv)
        tube(one, [(*a, 3.0), (*b, 2.6)], WOOD, 29405 + a[1], 0.6)
        over(cv, one)
    for i, px in enumerate((12, 54, 96)):
        one = like(cv)
        tube(one, [(px, 114 + i, 4.0), (px, 166 + i * 2, 4.4)], WOOD, 29410 + i, 0.7)
        over(cv, one)
        one = like(cv)
        one.oval(px - 4, 111 + i, 9, 6, DIRT[5]).oval(px - 2, 112 + i, 5, 3, DIRT[3])
        over(cv, one)
        for yy in (129, 147):
            braid(cv, [(px - 5, yy + i), (px + 5, yy + 1 + i)], 1.4, twist=4)
    ribbon(cv, 54, 134, SAEK[0 if not flip else 2], 13)
    strawfoot(cv, 50, 176, 60, 16, 29420 + flip)
    return cv.flip() if flip else cv


def castshade(cv: Cv, cx: float, foot: float, rx: float, ry: float) -> None:
    """오른쪽으로 길게 눕는 오후의 그림자"""
    x, y = mesh(BW, BH)
    d = np.hypot((x - cx - rx * 0.35) / (rx * 1.15), (y - foot) / ry) + (fbm(x, y, 9, 2, 29501, 2) - 0.5) * 0.3
    lay(cv, x * 0, [SKIN[0]], clean((d < 1) + 0.0, 1) > 0)


def finish(cv: Cv) -> None:
    """왕 뒤로 줄지은 색동 깃발과 결승 줄"""
    for i, (px, top) in enumerate(((214, 60), (238, 63), (261, 66), (283, 69))):
        k = 1 - i * 0.10
        one = like(cv)
        one.line([(px, top), (px, 104)], DIRT[1], 2).line([(px, top), (px, 104)], DIRT[3])
        over(cv, one)
        saekflag(cv, px + 2, top + 1, round(17 * k), round(13 * k), i * 1.4, i * 2, 3, 1.6)


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    clouds(cv)
    hills(cv)
    king(cv)
    plain(cv)
    herd(cv)
    finish(cv)
    thrown(cv)
    ground(cv)
    left, right = bigstack(False), bigstack(True)
    castshade(cv, 60, 172, 50, 9)
    paste_in(cv, left, 0, 0)
    castshade(cv, 420, 172, 50, 9)
    paste_in(cv, right, BW - right.w, 0)
    for one, px, foot, rx in ((flags(), 26, 200, 14), (lamp(1), 66, 182, 15), (trough(), 30, 237, 26), (lamp(0), 405, 180, 15), (yuts(), 451, 194, 24), (mats(), 450, 238, 25)):
        castshade(cv, px, foot - 2, rx, 5)
        standing(cv, one, px, foot)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
# 이 사냥터에는 길이 없지만 규격의 타일을 확인하려고 왕이 없는 지도에만 깐다
WAY = {(5, 6), (5, 7), (5, 8), (6, 8), (6, 9), (5, 9), (6, 6), (6, 7), (6, 10), (6, 11), (6, 12), (5, 10), (5, 11), (5, 12)} | {(i, j) for i in range(7, 15) for j in (6, 9)} | {(13, 7), (13, 8), (14, 7), (14, 8), (14, 10), (14, 11), (14, 12)}


def mob(k: int) -> Image.Image:
    """이 사냥터의 몹. 아직 그려지지 않았으면 다른 곳의 몹을 세워 본다"""
    name = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_watermill.png"
    return cell(name, 0, (0, 1, 2, 3, 4, 0)[k % 6], 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리"""
    name = "boss_yuthorse" if (OUT / "boss_yuthorse.png").exists() and (SHEETS / "boss_yuthorse.json").exists() else "boss_mammoth"
    box = json.loads((SHEETS / f"{name}.json").read_text(encoding="utf-8"))
    return cell(f"{name}.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king_: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(29900)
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
        ("seat", 11, 3), ("hay", 5, 3), ("lamp0", 7, 3), ("flags", 15, 5), ("lamp1", 16, 7), ("yuts", 4, 6), ("posts", 15, 9), ("trough", 4, 9), ("mats", 12, 9), ("hay", 8, 9), ("yuts", 12, 10))]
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
        if im.size == (48, 48) and im is not ps[f"{ID}_posts"].im:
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
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 길, 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 8), rng(29950)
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
PROP_SIZES = {"hay": (52, 58), "trough": (54, 38), "posts": (50, 52), "mats": (54, 46), "flags": (40, 68), "yuts": (54, 34), "lamp0": (38, 56), "lamp1": (38, 56), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=CLAY)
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
