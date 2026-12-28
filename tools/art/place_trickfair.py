"""재주 난전(trickfair)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_trickfair.py [미리보기 폴더]
- 출력: public/assets/의 tiles_trickfair·props_trickfair(png, json)와 bg_trickfair.png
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
from place_dunes import cloud, curve, scatter
from place_lanternyard import like, paint
from place_mudflat import ball, plankpoly, standing, wide_bg
from place_pinepass import braid, over
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ink, lay, mesh, paste_in, rng, tube

STEEL, IVORY, NIGHT, BLUE, ROCK = PAL["steel"], PAL["ivory"], PAL["night"], PAL["blue"], PAL["rock"]
HAIR, DIRT, PAPER, BRASS, RED = PAL["hair"], PAL["dirt"], PAL["paper"], PAL["brass"], PAL["red"]
FIRE, FOX, LACQ, SKIN, ROSE = PAL["fire"], PAL["fox"], PAL["lacquer"], PAL["skin"], PAL["rose"]
TEAL, PURPLE = PAL["teal"], PAL["purple"]
GLOW, WHITE = PAL["glow"][0], "#ffffff"

ID = "trickfair"
SEAT = (160, 146)

# 어두운 색에서 밝은 색 순서. 천은 네 단계로 맞춰 어느 빛깔이든 같은 붓을 쓴다
CRIMSON = [RED[0], RED[1], RED[2], RED[3]]
INDIGO = [BLUE[0], BLUE[1], BLUE[2], BLUE[3]]
MUSLIN = [IVORY[1], IVORY[2], IVORY[3], WHITE]
OCHRE = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
JADE = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
WOOD = [LACQ[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
CANE = [DIRT[1], DIRT[2], DIRT[4], PAPER[2], PAPER[3]]
# 나무 손. 왕이 낀 밝은 손 탈이 앞에서 또렷하도록 손때가 묻은 짙은 나무로 둔다
CARVED = [LACQ[0], DIRT[1], SKIN[0], DIRT[2], DIRT[3], PAPER[1]]
EARTH = PAPER[0]

Pt = tuple[float, float]


# ---------------------------------------------------------------- 붓

def pill(cv: Cv, a: Pt, b: Pt, r0: float, r1: float, ramp: Sequence[str], seed: int, bias: float = 0.0, line: str | None = INK, grain: float = 1.0) -> np.ndarray:
    """끝이 둥근 나무토막. 왼쪽 위가 밝고 결이 길이를 따라 흐른다"""
    x, y = mesh(cv.w, cv.h)
    vx, vy = b[0] - a[0], b[1] - a[1]
    ln = max(math.hypot(vx, vy), 1e-6)
    ux, uy = vx / ln, vy / ln
    s = (x - a[0]) * ux + (y - a[1]) * uy
    t = np.clip(s / ln, 0, 1)
    r = r0 + (r1 - r0) * t
    ex, ey = (x - a[0] - vx * t) / r, (y - a[1] - vy * t) / r
    d = np.hypot(ex, ey)
    side = -(x - a[0]) * uy + (y - a[1]) * ux
    n = fbm(side + 60, s + 60, 1.6, 9, seed, 2) - 0.5
    lev = (0.60 - ex * 0.30 - ey * 0.36) * len(ramp) + n * 1.7 * grain + bias
    m = d < 1
    paint(cv, lev, ramp, m, line)
    return m


def fan(cv: Cv, cx: float, cy: float, r: float, mid: float, spread: float, cols: Sequence[Sequence[str]], ribs: int = 9, line: str = INK) -> None:
    """활짝 편 접부채. mid는 펼친 한가운데의 방향(도), spread는 양쪽으로 벌어진 각"""
    x, y = mesh(cv.w, cv.h)
    a = np.degrees(np.arctan2(y - cy, x - cx)) - mid
    a = (a + 180) % 360 - 180
    d = np.hypot(x - cx, y - cy)
    p = (a + spread) / (2 * spread)
    one = like(cv)
    m = (np.abs(a) <= spread) & (d <= r - (np.floor(p * ribs * 2) % 2) * (r > 9))
    # 살
    lay(one, np.floor(p * ribs * 2) % 2, [DIRT[1], PAPER[2]], m & (d < r * 0.45))
    fold = np.floor(p * ribs * 2) % 2
    k = np.floor(np.clip(p, 0, 0.999) * len(cols)).astype(int)
    for i, ramp in enumerate(cols):
        lay(one, 1 + fold, ramp, m & (d >= r * 0.45) & (k == i))
    lay(one, x * 0, [PAPER[3]], m & (d >= r * 0.45) & (d < r * 0.45 + 1))
    over(cv, one, line)
    cv.px(round(cx), round(cy), BRASS[3])


def plate(cv: Cv, cx: float, cy: float, rx: float, ry: float, tilt: float, ramp: Sequence[str], line: str = INK) -> None:
    """장대 끝에서 도는 접시. 비스듬히 본 납작한 타원에 휘도는 무늬가 있다"""
    x, y = mesh(cv.w, cv.h)
    c, s = math.cos(tilt), math.sin(tilt)
    u, v = ((x - cx) * c + (y - cy) * s) / rx, (-(x - cx) * s + (y - cy) * c) / ry
    d = np.hypot(u, v)
    one = like(cv)
    # 두께
    lay(one, x * 0, [ramp[0]], np.hypot(u, v - 0.38) < 1)
    lay(one, x * 0 + 2, ramp, d < 1)
    lay(one, (u > 0.2) * 1.0, [WHITE, IVORY[2]], (d < 0.72) & (d > 0.42))
    lay(one, x * 0, [ramp[1]], d < 0.42)
    lay(one, x * 0, [ramp[3]], (d < 1) & (d > 0.80) & (v < 0) & (u < 0.3))
    over(cv, one, line)


def canopy(cv: Cv, top: tuple[float, float, float], low: tuple[float, float, float], hv: float, n: int, cols: Sequence[Sequence[str]], seed: int, line: str | None = INK, trim: str | None = BRASS[2], belly: float = 0.0) -> None:
    """앞에서 본 차일. (왼쪽 끝, 오른쪽 끝, 높이)로 위아래 변을 정한다. 볕에 부푼 천과 물결로 늘어진 앞단"""
    x, y = mesh(cv.w, cv.h)
    v = (y - top[2]) / (low[2] - top[2])
    w = np.clip(v, 0, 1)
    a, b = top[0] + (low[0] - top[0]) * w, top[1] + (low[1] - top[1]) * w
    u = (x - a) / (b - a)
    k = np.floor(np.clip(u, 0, 0.9999) * n).astype(int)
    f = np.clip(u, 0, 0.9999) * n % 1
    dip = np.sin(np.clip(u, 0, 1) * math.pi) * belly
    inside = (u >= 0) & (u < 1)
    roof = inside & (y >= top[2] + dip) & (y <= low[2] + dip)
    slump = fbm(u * 60, y, 8, 11, seed, 2) - 0.5
    lev = 2.55 + np.cos((f - 0.35) * 2 * math.pi) * 0.45 - (u - 0.35) * 0.9 - np.sin(w * math.pi) * 0.35 - w * 0.5 + (v < 0.18) * 0.7 + slump * 2.0
    hem = low[2] + dip + hv * (0.50 + 0.50 * np.sqrt(np.clip(1 - (f * 2 - 1) ** 2, 0, 1)))
    skirt = inside & (y > low[2] + dip) & (y <= hem)
    # 앞단은 지붕보다 그늘지고 주름마다 밝기가 갈린다
    lev2 = 1.7 + np.cos((f - 0.3) * 2 * math.pi) * 0.8 - (y < low[2] + dip + 2) * 1.0 + slump
    one = like(cv)
    for i, ramp in enumerate(cols):
        on = k % len(cols) == i
        lay(one, clean(np.clip(np.floor(lev), 0, 3), 1), ramp, roof & on)
        lay(one, np.clip(np.floor(lev2), 0, 3), ramp, skirt & on)
    if trim:
        lay(one, x * 0, [trim], skirt & (y > hem - 1.2))
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def bamboo(cv: Cv, a: Pt, b: Pt, r: float, seed: int, line: str = INK) -> None:
    """차일을 받친 대나무 기둥"""
    one = like(cv)
    m = tube(one, [(*a, r), (*b, r * 1.1)], CANE, seed, 0.2)
    x, y = mesh(cv.w, cv.h)
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    s = ((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / ln
    lay(one, x * 0, [DIRT[2]], m & (np.floor(s) % 13 == 6))
    over(cv, one, line)


def bowl(cv: Cv, cx: int, y: int, w: int, h: int, line: str = INK) -> None:
    """놋그릇"""
    one = like(cv)
    x, yy = mesh(cv.w, cv.h)
    u, v = (x - cx) / (w / 2), (yy - y) / h
    m = (v >= 0) & (v <= 1) & (np.abs(u) <= np.sqrt(np.clip(1 - np.clip(v, 0, 1) ** 2.4 * 0.75, 0, 1)))
    lay(one, np.clip(np.floor(3.2 - u * 1.7 - v * 1.2), 0, 4), GOLD, m)
    lay(one, (u > 0.1) * 1.0, [FIRE[4], BRASS[2]], m & (yy == y))
    one.rect(cx - max(1, w // 5), y + h, max(2, w // 5 * 2), 1, BRASS[1])
    over(cv, one, line)


def tassel(cv: Cv, x: int, y: int, ln: int, ramp: Sequence[str], sway: int = 0, line: str = INK) -> None:
    """매듭 아래의 술"""
    one = like(cv)
    one.rect(x - 1, y, 3, 2, BRASS[2]).px(x - 1, y, BRASS[3])
    for j in range(ln):
        o = round(sway * j / max(1, ln))
        one.px(x - 1 + o, y + 2 + j, ramp[3]).px(x + o, y + 2 + j, ramp[2]).px(x + 1 + o, y + 2 + j, ramp[1])
    over(cv, one, line)


def bow(cv: Cv, x: int, y: int, ln: int, ramp: Sequence[str], line: str = INK) -> None:
    """천을 질끈 묶은 매듭과 두 자락"""
    one = like(cv)
    one.poly([(x - 1, y + 2), (x - 5, y + ln - 1), (x - 2, y + ln)], ramp[2]).line([(x - 2, y + 3), (x - 5, y + ln - 1)], ramp[3])
    one.poly([(x + 1, y + 2), (x + 4, y + ln - 2), (x + 1, y + ln - 1)], ramp[1])
    one.oval(x - 6, y - 2, 6, 5, ramp[2]).oval(x + 1, y - 2, 6, 5, ramp[1]).rect(x - 4, y - 2, 2, 1, ramp[3]).rect(x + 2, y - 2, 2, 1, ramp[2]).rect(x - 1, y - 1, 3, 3, ramp[2]).px(x - 1, y - 1, ramp[3])
    over(cv, one, line)


# 탈. 토끼, 웃는 양반, 각시, 고양이
MASKS = [[
    "...ww.....wi...",
    "..wpw.....wpi..",
    "..wpw.....wpi..",
    "..wpww...wwpi..",
    "..wwpw...wpwi..",
    "...wwwwwwwwwi..",
    "..wwwwwwwwwwwi.",
    ".wwwwwwwwwwwwi.",
    ".wwkkwwwwwkkwi.",
    ".wwkkwwwwwkkwi.",
    ".wrrwwwpwwwrri.",
    ".wrrwwkwkwwrri.",
    "..wwwwwwwwwwi..",
    "...wwwwwwwii...",
    ".....iiiii.....",
], [
    "....hhhhhhh....",
    "..hhhhhhhhhhh..",
    ".hhllllllllmhh.",
    ".hlllllllllmmh.",
    ".llkkklllkkkmm.",
    ".lklllklklllkm.",
    ".llllllmlllmmm.",
    ".lrrlllmllrrmd.",
    ".lrrllmmmlrrmd.",
    ".lkllllllllkmd.",
    "..lkiiiiiikmd..",
    "..lmkiiiikmmd..",
    "...lmkkkkmmd...",
    "....hmmmmdh....",
    ".....hhhhh.....",
    "......hhh......",
], [
    ".....kkkkk.....",
    "...kkkkkkkkk...",
    "..kkkkwwwkkkk..",
    ".kkkwwwwwwwkkk.",
    ".kkwwwwrwwwwkk.",
    ".kkwwwwwwwwwkk.",
    ".kwwkkkwkkkwik.",
    ".kwwwwwwwwwwik.",
    ".kwwkkwwwkkwik.",
    "..wwwwwwwwwii..",
    "..wrrwwiwwrri..",
    "..wrrwwiwwrri..",
    "..wwwwrrrwwii..",
    "...wwwwrwwii...",
    "....wwwwiii....",
    ".....iiii......",
], [
    ".tt.........tg.",
    ".tpt.......tpg.",
    ".tppt.....tppg.",
    ".tttttgtgttttg.",
    ".tttttgtgttttg.",
    ".tttttttttttgg.",
    ".tyyyttttyyytg.",
    ".tyykyttykyytg.",
    ".tyyyttttyyytg.",
    ".gttwwwpwwwtgg.",
    ".tttwwkwkwwttg.",
    ".gttwkwwwkwtgg.",
    "..ttwwwwwwwtg..",
    "...ttwwwwwtg...",
    ".....ggggg.....",
]]
MASK_KEY = {"w": IVORY[3], "i": IVORY[2], "p": ROSE[2], "k": INK, "r": RED[2], "h": HAIR[1], "l": LACQ[4], "m": LACQ[3], "d": LACQ[2], "t": ROCK[5], "g": ROCK[3], "y": BRASS[3]}


def mask(cv: Cv, k: int, x: int, y: int, line: str = INK) -> None:
    one = like(cv)
    one.grid(x, y, MASKS[k], MASK_KEY)
    over(cv, one, line)


def hand(cv: Cv, cx: float, cy: float, s: float, kind: str, seed: int, flip: bool = False, foot: float = 2.6) -> None:
    """나무를 깎은 커다란 손. (cx, cy)는 손바닥 한가운데, s는 손바닥 폭의 절반. kind는 rock, scissors, paper"""
    k = -1 if flip else 1
    at = lambda u, v: (cx + u * s * k, cy + v * s)
    x, y = mesh(cv.w, cv.h)
    dark = LACQ[0]

    def finger(a: Pt, b: Pt, r: float, joints: Sequence[float], i: int, bias: float = 0.0) -> None:
        pa, pb = at(*a), at(*b)
        m = pill(cv, pa, pb, r * s, r * s * 0.90, CARVED, seed + i, bias, dark)
        # 마디를 이은 금
        ln = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        t = ((x - pa[0]) * (pb[0] - pa[0]) + (y - pa[1]) * (pb[1] - pa[1])) / ln
        for j in joints:
            lay(cv, x * 0, [CARVED[1]], m & (np.abs(t - j * ln) < 0.6))
            lay(cv, x * 0, [CARVED[5]], m & (np.abs(t - j * ln - 1) < 0.5))

    # 손목과 색동 끈
    pill(cv, at(0, 0.8), at(0, foot), s * 0.62, s * 0.66, CARVED, seed, -0.6, dark)
    if kind == "paper":
        for i, (a, b, r) in enumerate((((-0.74, -0.7), (-1.20, -2.05), 0.26), ((-0.26, -0.8), (-0.42, -2.45), 0.28), ((0.24, -0.8), (0.34, -2.42), 0.28), ((0.72, -0.7), (1.06, -1.98), 0.26))):
            finger(a, b, r, (0.42, 0.74), i)
        finger((0.70, 0.35), (1.62, -0.55), 0.30, (0.55,), 5)
    elif kind == "scissors":
        finger((-0.42, -0.6), (-1.06, -2.45), 0.30, (0.42, 0.74), 1)
        finger((0.10, -0.6), (0.72, -2.50), 0.30, (0.42, 0.74), 2)
    # 손바닥
    q = np.abs((x - cx) / (s * 1.04)) ** 3.2 + np.abs((y - cy) / (s * 1.06)) ** 3.2
    ring = np.hypot((x - cx + s * 0.2) / 1.0, (y - cy - s * 0.1) / 1.5)
    n = fbm(x, y, 2.4, 9, seed + 8, 2) - 0.5
    lev = 3.9 - (x - cx) / s * 0.9 - (y - cy) / s * 1.0 + n * 1.6 - ((ring + n * 3) % 4.2 < 1.0) * 1.0
    paint(cv, lev, CARVED, q < 1, dark)
    if kind == "rock":
        for i, u in enumerate((0.78, 0.27, -0.25, -0.76)):
            finger((u, -0.92 + abs(u) * 0.10), (u, -0.10 + abs(u) * 0.06), 0.34, (0.98,), i, 0.3)
        finger((-0.98, 0.42), (0.36, 0.30), 0.33, (0.55,), 6, 0.4)
    elif kind == "scissors":
        finger((0.42, -0.46), (0.40, 0.06), 0.31, (0.9,), 3, 0.2)
        finger((0.88, -0.30), (0.84, 0.10), 0.27, (0.9,), 4, 0.0)
        finger((-0.94, 0.45), (0.42, 0.22), 0.31, (0.55,), 6, 0.4)
    else:
        # 손바닥에 그린 붉은 해 무늬
        d = np.hypot((x - cx), (y - cy - s * 0.05)) / s
        lay(cv, x * 0, [RED[2]], (d < 0.52) & (d > 0.36))
        lay(cv, x * 0, [RED[2]], d < 0.17)
    # 손목에 두른 붉은 천과 놋쇠 테
    y0 = cy + s * 1.28
    w = np.abs(x - cx) <= s * 0.80
    for a, b, ramp in ((0, s * 0.42, CRIMSON), (s * 0.42, s * 0.42 + 2, OCHRE)):
        paint(cv, 2.6 - (x - cx) / s * 1.3, ramp, w & (y >= y0 + a) & (y < y0 + b), dark if a == 0 else None)


# ---------------------------------------------------------------- 타일

def soil(var: int, plain: bool = False) -> Cv:
    """사람이 많이 밟아 판판한 누런 흙. 밝기가 거의 같은 두 빛깔로만 얼룩을 만들어 멀리서 한 빛깔로 보인다"""
    cv = Cv(T, T).rect(0, 0, T, T, EARTH)
    # 타일 끝에 걸치는 얼룩은 모든 번호가 같다
    for x, y, ln in ((19, 3, 9), (21, 10, 6), (18, 17, 9), (22, 21, 5)):
        for k in range(ln):
            cv.px((x + k) % T, y, DIRT[3])
            if 0 < k < ln - 2:
                cv.px((x + k) % T, y + 1, DIRT[3])
    for x, y, i in scatter(31105, var, 5.6, 10, 3, 7 + var % 2):
        ln = 4 + i % 6
        cv.rect(x, y, ln, 1, DIRT[3]).rect(x + 1, y + 1, ln - 1, 1, DIRT[3])
        if i % 3 == 0:
            cv.rect(x + 2, y + 2, max(1, ln - 4), 1, DIRT[3])
    for x, y, i in scatter(31107, var, 7.4, 7, 2, 3 + var % 3):
        # 밟혀 벗겨진 자리의 밝은 결
        ln = 3 + i % 4
        cv.rect(x, y, ln, 1, DIRT[4])
        if i % 2:
            cv.rect(x + 1, y + 1, ln - 1, 1, DIRT[2])
    if plain:
        return cv
    if var == 2:
        cv.dots([(6, 8), (7, 8)], DIRT[5]).dots([(6, 9), (7, 9)], DIRT[2])
        cv.dots([(16, 15)], DIRT[5]).dots([(16, 16)], DIRT[2])
    return cv


COIN = [".mmmm.", "mhhhmd", "mhkkmd", "mhkkmd", "mmmmmd", ".dddd."]


def extra(var: int) -> Cv:
    cv = soil(6 + var, plain=True)
    if var == 0:
        # 엽전 둘과 색종이 조각 둘
        for x, y in ((5, 6), (13, 13)):
            cv.rect(x + 1, y + 6, 5, 1, DIRT[1])
            cv.grid(x, y, COIN, {"m": BRASS[2], "h": BRASS[3], "d": BRASS[0], "k": DIRT[0]})
        cv.poly([(15, 4), (19, 3), (18, 7)], RED[2]).px(16, 4, RED[3]).line([(15, 5), (18, 8)], DIRT[1])
        cv.poly([(4, 17), (8, 18), (6, 20)], BLUE[3]).px(5, 17, BLUE[4]).line([(5, 20), (8, 19)], DIRT[1])
        return cv
    # 부러진 부채. 반은 종이가 붙었고 반은 앙상한 살만 남았다
    x, y = mesh(T, T)
    # 붉은 띠를 가로로 두른다. 세로 줄무늬를 세우면 튀김 봉지로 보인다
    a, d = np.degrees(np.arctan2(19 - y, x - 12)), np.hypot(x - 12, y - 19)
    one = like(cv)
    paper = (a > 74) & (a < 158) & (d > 5.6) & (d < 12.6)
    lay(one, np.floor(a / 14) % 2, [IVORY[2], IVORY[3]], paper)
    lay(one, np.floor(a / 14) % 2, [RED[1], RED[2]], paper & (d > 9.4) & (d < 11.6))
    ribs = like(cv)
    for deg, ln in ((152, 6), (130, 6), (108, 6), (84, 6), (58, 13), (36, 8), (14, 11)):
        ribs.line([(12, 19), (round(12 + ln * math.cos(math.radians(deg))), round(19 - ln * math.sin(math.radians(deg))))], DIRT[0])
    # 종이에만 테를 두른다. 살까지 두르면 한 덩이로 뭉친다
    cv.paste(one.outline(DIRT[1]), 0, 0)
    cv.paste(ribs, 0, 0)
    cv.rect(11, 18, 2, 2, BRASS[2]).px(12, 19, BRASS[0])
    # 부러져 나간 살 끝
    cv.line([(20, 11), (22, 13)], DIRT[0])
    return cv


def rush(var: int) -> Cv:
    """길에 깐 왕골 돗자리. 가늘고 고른 올이 가로로 눕는다"""
    cv = Cv(T, T).rect(0, 0, T, T, PAPER[1])
    x, y = mesh(T, T)
    # 세로 날실에 눌린 자리. 줄마다 어긋나 격자가 서지 않는다
    lay(cv, x * 0, [DIRT[4]], ((x + np.floor(y / 2) * 5) % 12 < 5) & (y % 2 == 1))
    for a, b, i in scatter(31201, var, 6.0, 9, 1, 6 + var % 2):
        cv.rect(a, b, 3 + i % 4, 1, PAPER[2] if i % 3 == 0 else DIRT[4])
    if var == 2:
        cv.rect(8, 11, 5, 1, DIRT[3])
    return cv


def rush_edge(mask_: int) -> Cv:
    """돗자리의 끝. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽이 흙과 맞닿는다. 쪽빛 천으로 테를 둘렀다"""
    cv, top_ = soil(mask_ % 6, plain=True), rush(mask_ % 4)
    x, y = mesh(T, T)
    near = np.full(x.shape, 99.0)
    for bit, d in ((1, y), (2, T - 1 - x), (4, T - 1 - y), (8, x)):
        if mask_ & bit:
            near = np.minimum(near, d - 3.0)
    on = near >= 0
    lay(cv, x * 0, [DIRT[1]], ~on & ((np.roll(on, 1, 0) & (y > 0)) | (np.roll(on, 1, 1) & (x > 0))))
    cv.paste(Image.fromarray(np.where(on[:, :, None], np.array(top_.im), 0).astype(np.uint8), "RGBA"), 0, 0)
    # 흙먼지가 앉은 바랜 쪽빛. 또렷하면 안쪽 모서리에서 끊긴 자리와 함께 배관처럼 보인다
    hem = on & (near < 3)
    lay(cv, 1.0 - (near >= 2) * 1.0 + (near < 1) * 1.0, [STEEL[1], NIGHT[4], STEEL[2]], hem)
    # 테의 땀. 24의 약수 간격이라 어느 타일과도 이어진다
    lay(cv, x * 0, [PAPER[1]], hem & (near >= 1) & (near < 2) & ((x + y) % 6 < 2))
    lay(cv, x * 0, [DIRT[3]], on & (near >= 3) & (near < 4))
    return cv


def wall_top(var: int) -> Cv:
    """위에서 본 차일. 지도의 절반을 덮으므로 그늘진 빛깔만 쓴다. 처진 주름과 비뚤게 덧친 천, 색색 매듭으로 천임을 안다"""
    cv = Cv(T, T).rect(0, 0, T, T, LACQ[1])
    # 쪽빛 천을 넓게 넣으면 어디에 두어도 24px마다 줄지어 보인다. 밝기가 비슷한 붉은 천만 덧치고 다른 빛깔은 매듭에만 쓴다
    for args in (((8, 6, 12, 8, -24), (17, 16, 10, 9, 21)), ((17, 6, 10, 8, 28), (8, 16, 13, 8, -20)))[var]:
        awning(cv, *args)
    # 처진 주름. 끝에 걸치는 것만 두 번호가 같다
    lit = {LACQ[1]: LACQ[2], RED[0]: RED[1]}
    edge = [(20, 3, 8, 0.4), (21, 13, 6, -0.4), (5, 22, 7, 0.3), (15, 22, 6, -0.3)]
    for a, b, ln, k in edge + [(p, q, 4 + i % 5, (0.35, -0.3, 0.1)[i % 3]) for p, q, i in scatter(31301, var, 5.2, 8, 4, 9)]:
        for i in range(ln):
            at = (a + i) % T, round(b + i * k + math.sin(i / ln * math.pi) * 1.4) % T
            under = "#%02x%02x%02x" % cv.im.getpixel(at)[:3]
            if 0 < i < ln - 2 and ln > 5:
                cv.px(*at, lit.get(under, under))
            cv.px(at[0], (at[1] + 1) % T, LACQ[0])
    for a, b, c, d in (((5, 14, BLUE[1], BLUE[0]), (18, 10, DIRT[1], DIRT[0])), ((14, 11, DIRT[1], DIRT[0]), (4, 7, TEAL[0], NIGHT[1])))[var]:
        cv.rect(a, b, 2, 2, c).px(a + 1, b + 1, d).px(a - 1, b + 2, c).px(a + 2, b + 2, d).px(a - 1, b + 3, d)
    return cv


def awning(cv: Cv, cx: float, cy: float, w: float, h: float, deg: float) -> None:
    """차일에 덧친 천 한 장. 네 귀를 당겨 묶어 변이 안으로 휘었다. 타일 끝을 넘으면 반대쪽으로 이어진다"""
    big = Cv(T * 3, T * 3)
    x, y = mesh(T * 3, T * 3)
    a = math.radians(deg)
    dx, dy = x - cx - T, y - cy - T
    p, q = dx * math.cos(a) + dy * math.sin(a), dy * math.cos(a) - dx * math.sin(a)
    u, v = p / (w / 2), q / (h / 2)
    ex, ey = w / 2 - 1.5 * (1 - np.clip(v**2, 0, 1)) - np.abs(p), h / 2 - 1.5 * (1 - np.clip(u**2, 0, 1)) - np.abs(q)
    m = (ex > 0) & (ey > 0)
    # 그늘은 아래쪽 변의 절반에만 둔다. 끝까지 두르면 벽돌 줄눈이 된다
    lay(big, x * 0, [LACQ[0]], np.roll(m, 1, 0) & (u > -0.1))
    lay(big, x * 0, [RED[0]], m)
    # 볕 드는 위쪽 변은 끊어서만 넣는다. 네 변을 다 두르면 벽돌로 보인다
    lay(big, x * 0, [LACQ[2]], m & (ey < 1.1) & (q < 0) & (u < 0.2) & (u > -0.6))
    for j in range(3):
        for i in range(3):
            cv.paste(big.im.crop((i * T, j * T, i * T + T, j * T + T)), 0, 0)


# 벽에 거는 작은 탈
TINY = [["w...w..", "w...w..", ".wwwww.", "wkwwkwi", "wwwwwwi", "wrwkwri", ".wwwwi.", "..iii.."], ["..hhh..", ".hhhhh.", "lllllmm", "lkllkmm", "llmllmd", "lkwwkmd", ".lkkmd.", "..hhh.."], [".kkkkk.", "kkwwwkk", "kwwrwwk", "kkwwkik", "wwwwwwi", "wrwwwri", ".wwrwi.", "..wii.."]]


def wall_column(var: int) -> tuple[Cv, Cv]:
    """난전의 앞모습 두 칸(24x48). 앞단, 기둥, 좌판의 턱은 모든 번호가 같은 자리에서 만난다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    n = (fbm(x, y, 6, 5, 31500 + var, 2) - 0.5) * np.clip(np.minimum(x, T - 1 - x) / 3, 0, 1)
    # 그늘진 가게 안
    lay(cv, clean(np.clip(np.floor(1.3 + n * 2.0 - (y < 14) * 0.7), 0, 2)), [PURPLE[0], LACQ[0], LACQ[1]])
    if var == 0:
        # 선반에 얹은 놋그릇
        cv.rect(3, 16, 21, 2, DIRT[2]).rect(3, 16, 21, 1, DIRT[4]).rect(3, 18, 21, 1, INK)
        for px, w_ in ((7, 6), (14, 7), (20, 5)):
            bowl(cv, px, 12, w_, 3, INK)
        # 개어 쌓은 천. 말아 놓은 마구리는 주사위로 보인다
        for px, py, ramp in ((5, 22, INDIGO), (6, 20, CRIMSON), (14, 22, CRIMSON), (15, 20, MUSLIN)):
            cv.rect(px, py, 8 - px % 2, 2, ramp[2]).rect(px, py, 6, 1, ramp[3]).rect(px, py + 1, 8 - px % 2, 1, ramp[1])
    elif var == 1:
        # 걸어 놓은 탈 셋
        cv.rect(3, 9, 21, 1, DIRT[2])
        for k, (px, py) in enumerate(((3, 14), (10, 12), (17, 14))):
            cv.line([(px + 3, 9), (px + 3, py)], PAPER[1])
            one = Cv(T, h)
            one.grid(px, py, TINY[k], MASK_KEY)
            over(cv, one, INK)
    else:
        # 붉은 보자기를 덮은 물건 더미
        one = Cv(T, h)
        m = (np.hypot((x - 11) / 7.6, (y - 26) / 10.5) < 1) & (y < 24)
        fold = np.sin((x - 11) / np.maximum(y - 12, 2) * 7) * 0.7
        lay(one, clean(np.clip(np.floor(2.3 + fold - (x - 11) / 8 * 0.9 + (y < 18) * 0.5), 0, 3)), CRIMSON, m)
        over(cv, one, INK)
        # 매듭 자락은 한쪽으로 눕힌다. 양쪽으로 세우면 귀가 달린 짐승으로 보인다
        one = Cv(T, h)
        one.rect(10, 14, 3, 3, RED[2]).px(10, 14, RED[3]).poly([(13, 15), (17, 13), (16, 17)], RED[3]).poly([(12, 17), (15, 20), (12, 21)], RED[1])
        over(cv, one, INK)
        for py in (21, 18, 15):
            bowl(cv, 20, py, 6, 2, INK)
    # 색색 앞단. 물결 셋이 한 칸이다
    f = (x + 4) % 8 / 8
    k = np.floor((x + 4) / 8).astype(int) % 3
    hem = 4 + 4.4 * np.sqrt(np.clip(1 - ((f + 0.06) * 2 - 1) ** 2, 0, 1))
    lay(cv, x * 0, [INK], (y < hem + 1.4) & (y < T))
    lev = 2.7 - (y < 2) * 1.0 - np.abs(f - 0.35) * 1.6 - (y > hem - 2) * 0.4
    for i, ramp in enumerate((MUSLIN, CRIMSON, INDIGO)):
        lay(cv, np.clip(np.floor(lev + (i == 2) * 0.5), 0, 3), ramp, (k == i) & (y < hem) & (y >= 1))
    lay(cv, x * 0, [BRASS[2]], (y < hem) & (y >= hem - 1.2) & (y > 4))
    cv.rect(0, 0, T, 1, LACQ[0])
    # 좌판의 턱과 앞널
    b = T
    cv.rect(0, b, T, 1, DIRT[5]).rect(0, b + 1, T, 1, DIRT[4]).rect(0, b + 2, T, 1, DIRT[2]).rect(0, b + 3, T, 1, INK)
    low = (y >= b + 4) & (y < b + 19)
    if var == 1:
        # 쪽빛 무명을 드리운 앞자락
        w_ = np.sin(2 * math.pi * x / 8 + 0.6)
        lay(cv, np.clip(np.floor(1.9 + w_ * 1.1 - (y - b - 4) / 15 * 0.8), 0, 3), INDIGO, low)
        lay(cv, x * 0, [IVORY[2]], low & (np.abs(y - b - 14 - w_ * 0.6) < 0.8))
        lay(cv, x * 0, [IVORY[3]], low & ((x + 4 * (np.floor((y - b) / 4) % 2)) % 8 == 2) & (y % 4 == 1) & (y < b + 12))
    else:
        board = np.floor(x / 6).astype(int)
        lay(cv, np.clip(np.floor(1.7 + n * 2 + (board * 7 + var) % 3 * 0.4 - (x % 6 == 5) * 1.4 - (y > b + 15) * 0.6), 0, 3), [LACQ[0], DIRT[0], DIRT[1], DIRT[2]], low)
    if var == 0:
        # 앞널에 드리운 붉은 자락과 매듭
        one = Cv(T, h)
        dip = 6 + 5 * np.sin(np.clip((x - 4) / 17, 0, 1) * math.pi)
        lay(one, np.clip(np.floor(2.3 + np.sin((x - 4) * 1.1) * 0.8 - (y - b - 4) * 0.08), 0, 3), CRIMSON, (x >= 4) & (x < 22) & (y >= b + 3) & (y < b + 3 + dip))
        lay(one, x * 0, [BRASS[2]], (x >= 4) & (x < 22) & (y >= b + 2 + dip) & (y < b + 3 + dip))
        over(cv, one, INK)
    elif var == 2:
        # 좌판 밑의 광주리와 항아리
        one = Cv(T, h)
        ball(one, 9, b + 14, 5.4, 6.0, [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]], 31520, line=None)
        one.rect(6, b + 7, 7, 2, LACQ[3]).rect(6, b + 7, 5, 1, SKIN[2])
        over(cv, one, INK)
        one = Cv(T, h)
        one.poly([(14, b + 11), (23, b + 11), (21, b + 19), (16, b + 19)], PAPER[1])
        lay(one, x * 0, [DIRT[2]], alpha(one) & ((x + y) % 3 == 0))
        one.rect(14, b + 10, 10, 1, PAPER[3])
        for px, c in ((16, RED[2]), (19, BLUE[3]), (21, BRASS[3])):
            one.rect(px - 1, b + 8, 3, 2, c)
        over(cv, one, INK)
    # 기둥
    for i, c in enumerate((LACQ[0], PAPER[3], PAPER[1], DIRT[2], LACQ[0])):
        cv.rect(i, 8, 1, 35, c)
    for yy in (15, 31):
        cv.rect(1, yy, 3, 1, DIRT[1]).rect(1, yy + 1, 3, 1, PAPER[3])
    # 기둥에 맨 끈
    cv.rect(0, 10, 5, 2, RED[2]).rect(0, 10, 2, 1, RED[3]).rect(1, 12, 2, 4, RED[1]).px(1, 12, RED[2])
    # 발치의 흙
    lay(cv, x * 0, [EARTH], y >= b + 19)
    cv.rect(0, b + 19, T, 1, LACQ[0]).rect(0, b + 20, T, 1, DIRT[1])
    lay(cv, x * 0, [DIRT[3]], (y >= b + 21) & (n + np.sin(2 * math.pi * x / T) * 0.1 > 0.02))
    cv.rect(0, b + 18, 6, 3, ROCK[3]).rect(0, b + 18, 5, 1, ROCK[5]).rect(0, b + 21, 6, 1, DIRT[1])
    up_, dn_ = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn_.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn_


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": soil(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": rush(i) for i in range(4)} | {f"edge{i}": rush_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

def stall() -> Cv:
    """붉은 보자기를 덮은 좌판. 놋그릇과 주전자가 볕에 번쩍인다"""
    cv = Cv(56, 48)
    x, y = mesh(cv.w, cv.h)
    for px in (7, 47):
        one = like(cv)
        tube(one, [(px, 28, 2.2), (px, 45, 2.4)], WOOD, 31600 + px, 0.4)
        over(cv, one)
    # 좌판 밑의 짐
    ball(cv, 20, 40, 7, 6, [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]], 31603)
    ball(cv, 34, 41, 7, 5, [DIRT[1], DIRT[2], DIRT[4], PAPER[2]], 31604)
    # 윗면
    one = like(cv)
    one.poly([(7, 18), (48, 18), (54, 26), (1, 26)], WHITE)
    m = alpha(one)
    n = fbm(x, y, 9, 2.4, 31605, 2) - 0.5
    paint(cv, 2.9 + n * 1.6 - (x - 20) / 60, CRIMSON, m)
    # 앞으로 늘어진 자락. 가운데 귀가 뾰족하게 처진다
    dip = 7 + 7 * (1 - np.abs((x - 27) / 26)) + np.sin(x * 0.7) * 0.8
    m = (x >= 1) & (x <= 54) & (y >= 26) & (y < 26 + dip)
    fold = np.sin((x - 27) * 0.55 * (1 + (y - 26) * 0.01)) * 0.9
    paint(cv, 1.9 + fold - (x - 27) / 50 - (y - 26) * 0.03, CRIMSON, m)
    lay(cv, x * 0, [BRASS[2]], m & (y >= 24 + dip))
    lay(cv, x * 0, [BRASS[3]], m & (y >= 28) & (y < 24 + dip) & ((x + 5 * (np.floor(y / 5) % 2)) % 10 < 1.5) & (y % 5 < 2))
    # 놋그릇 더미
    for py, w_ in ((18, 13), (13, 12), (8, 11)):
        bowl(cv, 12, py, w_, 5)
    bowl(cv, 25, 18, 11, 5)
    ball(cv, 25, 17, 4.4, 2.6, [IVORY[1], IVORY[2], IVORY[3], WHITE], 31606)
    # 주전자
    one = like(cv)
    lay(one, x * 0, [BRASS[1]], (np.abs(np.hypot((x - 40) / 6.6, (y - 13) / 10) - 1) < 0.15) & (y < 13))
    over(cv, one)
    pill(cv, (35, 18), (31, 12), 1.8, 1.3, GOLD, 31608)
    ball(cv, 40, 17, 7.4, 6.0, GOLD, 31607)
    one = like(cv)
    one.rect(37, 10, 7, 2, BRASS[2]).rect(37, 10, 4, 1, FIRE[4]).rect(39, 8, 3, 2, BRASS[3])
    over(cv, one)
    return ink(cv)


def janggu(cv: Cv, x0: float, x1: float, cy: float, ry: float, seed: int) -> None:
    """허리가 잘록한 장구. 양쪽 가죽을 조임줄이 지그재그로 잇는다"""
    x, y = mesh(cv.w, cv.h)
    t = (x - x0) / (x1 - x0)
    half = ry * (0.36 + 0.60 * np.abs(2 * t - 1) ** 1.25)
    v = (y - cy) / half
    m = (t >= 0) & (t <= 1) & (np.abs(v) <= 1)
    n = fbm(x, y, 8, 2, seed, 2) - 0.5
    rx = ry * 0.46

    def head(px: float) -> None:
        one = like(cv)
        d = np.hypot((x - px) / rx, (y - cy) / ry)
        lay(one, np.clip(np.floor(3.4 - (x - px) / rx * 0.7 - (y - cy) / ry * 0.9), 0, 3), [PAPER[1], PAPER[3], IVORY[3], WHITE], d < 1)
        lay(one, x * 0, [DIRT[3]], (d < 1) & (d > 0.80))
        lay(one, x * 0, [PAPER[2]], np.hypot((x - px) / rx, (y - cy) / ry) < 0.28)
        over(cv, one)

    # 오른쪽 가죽은 몸통 뒤로 돌아가 테만 보인다. 두 면을 다 보이면 실패로 읽힌다
    head(x1)
    paint(cv, 2.7 - v * 1.5 + n - (np.abs(t - 0.5) < 0.05) * 0.8, [LACQ[1], RED[1], RED[2], RED[3]], m | ((np.hypot((x - x1) / rx, (y - cy) / (ry * 0.94)) < 1) & (x < x1 + rx * 0.45)))
    lay(cv, x * 0, [BRASS[2]], m & (np.abs(t - 0.5) < 0.05))
    head(x0)
    # 조임줄. 가죽 테에서 테로 건너간다
    a, b = x0 + rx * 0.7, x1 + rx * 0.2
    for i, (p, q) in enumerate(((-0.82, -0.45), (-0.45, -0.05), (-0.05, 0.40), (0.40, 0.80))):
        cv.line([(round(a), round(cy + p * ry)), (round((a + b) / 2), round(cy + (p + q) / 2 * ry * 0.42)), (round(b), round(cy + q * ry))], IVORY[3 if i < 2 else 2])
    for i, p in enumerate((-0.45, 0.0, 0.45)):
        cv.rect(round((x0 * 2 + x1) / 3) - 1, round(cy + p * ry * 0.62), 3, 2, BLUE[3] if i % 2 else BRASS[3])


def drums() -> Cv:
    """세워 둔 북과 그 앞의 장구"""
    cv = Cv(50, 46)
    barrel(cv, 12, 27, 17, 14, 8, 31611)
    janggu(cv, 14, 42, 32, 11.5, 31612)
    stick(cv, (31, 17), (46, 7))
    return ink(cv)


def poles() -> Cv:
    """접시를 돌리는 장대 셋"""
    cv = Cv(48, 68)
    x, y = mesh(cv.w, cv.h)
    # 나무 받침과 고임돌
    for i, (tx, ty) in enumerate(((9, 19), (39, 24), (24, 9))):
        bamboo(cv, (tx, ty), (18 + i % 2 * 12 - (i == 2) * -6, 60), 1.3, 31621 + i)
    one = like(cv)
    one.poly([(13, 55), (35, 55), (39, 64), (9, 64)], DIRT[2]).poly([(13, 55), (35, 55), (36, 57), (12, 57)], DIRT[4]).rect(10, 62, 28, 2, DIRT[1])
    over(cv, one)
    for px in (18, 24, 30):
        cv.oval(px - 2, 54, 5, 3, DIRT[0])
    lay(cv, x * 0, [RED[2]], (y >= 59) & (y < 61) & (x > 11) & (x < 37))
    plate(cv, 24, 8, 12, 4.6, -0.10, INDIGO)
    plate(cv, 9.5, 19, 8.4, 3.6, 0.22, CRIMSON)
    plate(cv, 38, 24, 8.8, 3.8, -0.24, OCHRE)
    # 장대에 맨 색동 끈
    bow(cv, 24, 32, 13, JADE)
    # 도는 자취
    ink(cv)
    return cv.dots([(8, 5), (9, 3), (10, 2), (40, 5), (39, 3), (38, 2)], WHITE)


def masks() -> Cv:
    """탈 넷을 건 나무 틀. 토끼와 고양이의 탈이 나란하다"""
    cv = Cv(46, 60)
    for px in (5, 40):
        one = like(cv)
        tube(one, [(px, 8, 2.2), (px, 54, 2.4)], WOOD, 31630 + px, 0.4)
        over(cv, one)
        one = like(cv)
        one.poly([(px - 4, 57), (px + 4, 57), (px + 2, 52), (px - 2, 52)], DIRT[2]).line([(px - 2, 52), (px + 2, 52)], DIRT[4])
        over(cv, one)
    for yy in (7, 31):
        one = like(cv)
        tube(one, [(2, yy, 2.0), (43, yy, 2.0)], WOOD[1:], 31635 + yy, 0.3)
        over(cv, one)
    for px in (2, 43):
        cv.rect(px - 1, 5, 3, 5, BRASS[2]).rect(px - 1, 5, 3, 1, BRASS[3])
    for k, px, py in ((0, 7, 11), (3, 24, 12), (2, 7, 35), (1, 24, 35)):
        cv.line([(px + 5, py - 4), (px + 7, py + 1)], PAPER[3]).line([(px + 9, py - 4), (px + 8, py + 1)], PAPER[3])
        mask(cv, k, px, py)
    return ink(cv)


def rope() -> Cv:
    """줄타기 줄. 엇건 기둥 둘 사이에 줄을 매고 펼친 부채를 걸어 두었다"""
    cv = Cv(62, 62)
    for i, (px, lean) in enumerate(((11, 1), (50, -1))):
        for a, b in ((-8, 4), (8, -4)):
            one = like(cv)
            tube(one, [(px + b, 9, 1.9), (px + a, 57, 2.2)], WOOD, 31641 + i * 2 + (a > 0), 0.5)
            over(cv, one)
        braid(cv, [(px - 4, 25), (px + 4, 26)], 1.5, twist=4)
        braid(cv, [(px - 4, 29), (px + 4, 28)], 1.5, twist=4)
    fan(cv, 31, 28, 20, -90, 72, (CRIMSON[1:], OCHRE[1:], INDIGO[1:]), 9)
    braid(cv, curve([(11, 22), (21, 27), (31, 29), (41, 27), (50, 22)], 6), 1.5, twist=5)
    bow(cv, 11, 32, 14, CRIMSON)
    bow(cv, 50, 32, 14, INDIGO)
    # 벗어 둔 버선 한 켤레
    for px, f in ((23, 0), (31, 1)):
        one = like(cv)
        one.grid(px, 49, ["wwwi....", "rrrr....", "wwwi....", "wwwii.w.", "wwwwwwwi", ".iiiiii."], {"w": WHITE, "i": IVORY[2], "r": RED[2]})
        over(cv, one)
    return ink(cv)


def crate() -> Cv:
    """재주꾼의 짐 궤짝. 뚜껑이 열려 공과 부채와 천이 비어져 나왔다"""
    cv = Cv(46, 44)
    x, y = mesh(cv.w, cv.h)
    plankpoly(cv, [(5, 5), (39, 3), (41, 18), (4, 18)], [LACQ[0], LACQ[1], LACQ[2], LACQ[3]], 31651, 0.0)
    for px in (9, 34):
        cv.line([(px, 4), (px, 17)], BRASS[1], 2)
    one = like(cv)
    one.rect(4, 18, 38, 5, LACQ[0])
    over(cv, one)
    # 안에서 비어져 나온 것
    fan(cv, 30, 22, 17, -78, 50, (MUSLIN[1:], CRIMSON[1:], MUSLIN[1:]), 6)
    ball(cv, 11, 16, 5.4, 5.4, CRIMSON, 31654)
    ball(cv, 20, 15, 5.4, 5.4, INDIGO, 31655)
    ball(cv, 15.5, 9, 5.2, 5.2, OCHRE, 31656)
    for cx, cy in ((11, 16), (20, 15), (15.5, 9)):
        # 오색 실을 감은 공
        lay(cv, x * 0, [BRASS[3] if cx != 15.5 else RED[2]], (np.hypot((x - cx) / 4.8, (y - cy) / 4.8) < 1) & (np.abs((x - cx) * 0.5 + (y - cy) - 0.4) < 0.75))
    plankpoly(cv, [(2, 21), (43, 21), (42, 40), (3, 40)], [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]], 31657, 0.2)
    cv.rect(4, 30, 37, 1, LACQ[1]).rect(4, 31, 37, 1, LACQ[4])
    for px in (3, 37):
        for py in (22, 35):
            cv.rect(px, py, 6, 4, BRASS[1]).rect(px, py, 6, 1, BRASS[3]).rect(px, py, 1, 4, BRASS[2]).px(px + 3, py + 2, BRASS[0])
    one = like(cv)
    one.rect(19, 21, 8, 9, BRASS[1]).rect(19, 21, 7, 8, BRASS[2]).rect(19, 21, 7, 1, FIRE[4]).rect(22, 24, 2, 3, INK)
    over(cv, one)
    # 앞으로 흘러내린 색동 천
    for i, ramp in enumerate((CRIMSON, OCHRE, INDIGO)):
        one = like(cv)
        lay(one, np.clip(np.floor(2.4 - (x - 30 - i * 3) * 0.5), 1, 3), ramp, (x >= 29 + i * 3) & (x < 32 + i * 3) & (y >= 19) & (y < 34 + (i % 2) * 3 - i))
        cv.paste(one, 0, 0)
    cv.rect(28, 19, 1, 14, INK).rect(38, 19, 1, 12, INK)
    return ink(cv)


def lantern(cv: Cv, cx: float, top: float, w: float, h: float, k: int, line: str = INK) -> None:
    """청사초롱. 위는 붉고 아래는 푸르며 가운데에서 촛불이 비친다"""
    x, y = mesh(cv.w, cv.h)
    v = (y - top) / h
    half = w / 2 * (0.86 + 0.16 * np.sin(np.clip(v, 0, 1) * math.pi))
    u = (x - cx) / half
    m = (np.abs(u) <= 1) & (v >= 0) & (v <= 1)
    d = np.hypot(u * 1.05, (v - 0.52) * 1.9)
    lev = (3.6 if k else 3.2) - d * 2.5 - u * 0.25
    one = like(cv)
    lay(one, np.clip(np.floor(lev), 0, 3), [RED[1], RED[2], RED[3], FIRE[3]], m & (v < 0.52))
    lay(one, np.clip(np.floor(lev), 0, 3), [BLUE[1], BLUE[2], BLUE[3], BLUE[4]], m & (v >= 0.52))
    lay(one, x * 0 + (d < (0.30 if k else 0.22)), [FIRE[3], FIRE[4]], m & (d < (0.48 if k else 0.40)))
    # 살
    for q in (-0.55, 0.55):
        lay(one, x * 0, [LACQ[1]], m & (np.abs(u - q) < 0.6 / half) & (d > 0.5))
    over(cv, one, line)
    for a, hh in ((top - 2, 3), (top + h - 1, 3)):
        one = like(cv)
        one.rect(round(cx - w * 0.44), round(a), round(w * 0.88) + 1, hh, BRASS[2]).rect(round(cx - w * 0.44), round(a), round(w * 0.6), 1, FIRE[4]).rect(round(cx - w * 0.44), round(a) + hh - 1, round(w * 0.88) + 1, 1, BRASS[0])
        over(cv, one, line)


def lamp(k: int) -> Cv:
    """대나무 장대에 매단 청사초롱. 장마다 술과 등이 흔들린다"""
    cv = Cv(32, 60)
    for i, (px, py, r) in enumerate(((4, 56, 3.4), (12, 56, 3.4), (8, 56, 3.8))):
        ball(cv, px, py, r, 3.0, [ROCK[1], ROCK[2], ROCK[4], IVORY[2]], 31661 + i)
    bamboo(cv, (8, 6), (8, 54), 1.8, 31664)
    bamboo(cv, (4, 7), (25, 5), 1.4, 31665)
    braid(cv, [(5, 8), (11, 7)], 1.2, twist=4)
    bow(cv, 8, 38, 12, OCHRE)
    cx = 20 + k
    cv.line([(21, 7), (cx, 12)], PAPER[3])
    lantern(cv, cx, 14, 15, 21, k)
    tassel(cv, cx, 37, 9, CRIMSON, 2 if k else -1)
    return ink(cv)


def seat() -> Cv:
    """왕의 자리: 붉은 천을 두른 재주판과 뒤에 병풍처럼 선 나무 손 셋. 왕이 가운데 아래를 가리므로 손은 양옆과 머리 위로 벌려 세운다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 손을 받친 뒤쪽 가로대와 늘어뜨린 색동 천
    for px in (54, 106):
        bamboo(cv, (px, 30), (px, 116), 2.2, 31700 + px)
        ball(cv, px, 28, 3.4, 3.4, GOLD, 31701 + px)
    for a, b, ramp in ((26, 54, INDIGO), (54, 106, OCHRE), (106, 134, INDIGO)):
        u = (x - a) / (b - a)
        dip = np.sin(np.clip(u, 0, 1) * math.pi)
        m = (u >= 0) & (u <= 1) & (y >= 44 + dip * 7) & (y <= 54 + dip * 13)
        paint(cv, 2.2 + np.sin((y - dip * 10) * 0.9) * 0.9 - (u - 0.4), ramp, m)
    # 나무 손 셋. 가위가 한가운데 가장 높다
    hand(cv, 80, 62, 17.5, "scissors", 31710, foot=3.2)
    hand(cv, 28, 56, 20, "rock", 31720, foot=3.2)
    hand(cv, 127, 64, 16.4, "paper", 31730, foot=3.0)
    # 재주판의 윗면
    one = like(cv)
    one.poly([(12, 108), (148, 108), (158, 122), (1, 122)], WHITE)
    m = alpha(one)
    n = fbm(x, y, 16, 2.6, 31740, 2) - 0.5
    paint(cv, 2.5 + n * 1.6 - np.abs(x - 80) / 160 + (y > 119) * 0.6, CRIMSON, m)
    lay(cv, x * 0, [BRASS[2]], m & (np.abs(np.hypot((x - 80) / 46, (y - 115) / 4.6) - 1) < 0.10))
    # 앞에 두른 천. 놋쇠 못으로 주름을 잡았다
    p = (x - 1) % 26 / 26
    dip = 13 + 5 * np.sin(p * math.pi)
    paint(cv, x * 0 + 1.4 - (y > 138) * 1.0, WOOD, (x >= 4) & (x <= 155) & (y >= 122) & (y < 144))
    fold = np.cos((p - 0.4) * 2 * math.pi) * 0.7 + np.sin(p * 6 * math.pi) * 0.5
    m = (x >= 1) & (x <= 158) & (y >= 123) & (y < 123 + dip)
    paint(cv, 2.0 + fold - (y - 123) * 0.04, CRIMSON, m)
    lay(cv, x * 0, [BRASS[2]], m & (y >= 121 + dip))
    lay(cv, x * 0, [BRASS[3]], m & (y >= 122 + dip) & (x % 2 == 0))
    for px in range(1, 160, 26):
        ball(cv, min(max(px, 4), 155), 125, 3.0, 3.0, GOLD, 31750 + px)
    # 색동 띠
    lay(cv, np.floor(x / 5) % 5, [IVORY[3], BLUE[3], BRASS[3], RED[3], TEAL[2]], m & (y >= 128) & (y < 131))
    # 양 끝의 볼거리: 놋접시 더미와 장구
    for i, w_ in enumerate((19, 18, 17, 16)):
        plate(cv, 17, 118 - i * 4, w_ / 2 + 2, 3.4, 0, OCHRE if i % 2 == 0 else INDIGO)
    janggu(cv, 126, 151, 112, 9, 31760)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"stall": stall(), "drums": drums(), "poles": poles(), "masks": masks(), "rope": rope(), "crate": crate(), "lamp0": lamp(0), "lamp1": lamp(1), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

SUN = (240, 35)
SAIL = (166, 314)
ROPE_Y = 70


def sky(cv: Cv) -> None:
    """맑은 쪽빛 한낮. 해는 가운데의 흰 차일 뒤에 있다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 60, 6, 31801, 3) - 0.5
    d = np.hypot((x - SUN[0]) / 1.5, y - SUN[1])
    v = y * 0.9 + n * 20 + np.clip(130 - d, 0, 130) * 0.22
    lev = np.where(y < 4, 0, 0.0 + (v > 15) + (v > 58) + (v > 84))
    lay(cv, clean(lev, 2), [BLUE[2], BLUE[3], BLUE[4], STEEL[4]], y < 120)
    cloud(cv, [(116, 40, 7), (127, 34, 10), (141, 32, 11), (154, 38, 8)], 44, 31810)
    cloud(cv, [(330, 32, 8), (343, 26, 10), (357, 28, 10), (369, 34, 7)], 39, 31811)


def tent(cv: Cv, cx: int, top: int, half: int, h: int, hv: int, n: int, cols: Sequence[Sequence[str]], seed: int, foot: int) -> None:
    """구경꾼 뒤로 겹겹이 늘어선 먼 차일. 뒤로 갈수록 엷다"""
    one = Cv(half * 2 + 12, foot - top + 14)
    c = half + 6
    for px in (c - half + 3, c + half - 3):
        one.rect(px, 8 + h, 2, foot - top - h + 2, DIRT[2]).rect(px, 8 + h, 1, foot - top - h + 2, DIRT[4])
    canopy(one, (c - half * 0.45, c + half * 0.45, 6), (c - half, c + half, 6 + h), hv, n, cols, seed, None, None)
    one.rect(c, 1, 1, 6, DIRT[1]).poly([(c + 1, 1), (c + 7, 3), (c + 1, 5)], cols[0][2])
    paste_in(cv, one.outline(PURPLE[1]), cx - c, top - 6)


# 먼 차일의 옅은 빛깔
PALE_R, PALE_B, PALE_W, PALE_O, PALE_T = [RED[1], ROSE[1], ROSE[2], SKIN[3]], [BLUE[1], BLUE[2], BLUE[3], BLUE[4]], [STEEL[3], IVORY[2], IVORY[3], WHITE], [BRASS[1], BRASS[2], FOX[3], BRASS[3]], [TEAL[1], TEAL[2], TEAL[3], PAL["heal"][3]]


def tents(cv: Cv) -> None:
    for i, (cx, top, half, h, hv, n, cols) in enumerate((
            (118, 58, 22, 10, 4, 6, (PALE_T, PALE_W)), (158, 62, 20, 9, 4, 5, (PALE_O, PALE_W)), (322, 61, 21, 9, 4, 5, (PALE_T, PALE_W)), (364, 57, 23, 10, 4, 6, (PALE_O, PALE_W)),
            (200, 66, 21, 9, 4, 6, (PALE_B, PALE_W)), (281, 66, 21, 9, 4, 6, (PALE_R, PALE_W)), (240, 68, 20, 8, 4, 5, (PALE_O, PALE_R)),
            (138, 66, 26, 12, 5, 7, (PALE_R, PALE_W)), (343, 66, 26, 12, 5, 7, (PALE_B, PALE_W)))):
        tent(cv, cx, top, half, h, hv, n, cols, 31820 + i, 104)


def spinners(cv: Cv) -> None:
    """구경꾼 뒤에서 돌리는 접시. 장대가 높아 머리 위로 솟는다"""
    for px, py, lean, ramp in ((139, 50, 4, CRIMSON), (149, 62, 1, OCHRE), (342, 48, -4, INDIGO), (331, 61, -1, CRIMSON)):
        cv.line([(px + 1, py), (px + lean + 1, 92)], LACQ[0], 2).line([(px, py), (px + lean, 92)], PAPER[2])
        one =Cv(24, 12)
        plate(one, 11, 5, 8, 2.8, 0.14 if lean > 0 else -0.14, ramp)
        paste_in(cv, one.outline(LACQ[0]), px - 11, py - 5)


def sail(cv: Cv) -> None:
    """두 장대 사이에 친 흰 차일. 뒤에서 해가 비쳐 줄 타는 왕의 그림자가 비친다. 천 위로는 부채가, 아래로는 버선발이 나온다"""
    x, y = mesh(BW, BH)
    u = (x - SAIL[0]) / (SAIL[1] - SAIL[0])
    arc = np.sin(np.clip(u, 0, 1) * math.pi)
    up, low = 11 + arc * 4, 61 - arc * 4
    side = 0.05 * (1 - ((y - 36) / 25) ** 2)
    m = (u >= side) & (u <= 1 - side) & (y >= up) & (y <= low)
    d = np.hypot((x - SUN[0]) / 1.55, y - SUN[1])
    # 네 귀에서 당겨진 주름. 귀에서 멀어지면 사라진다
    pull = np.zeros(x.shape)
    for px, py in ((SAIL[0], 11), (SAIL[1], 11), (SAIL[0], 61), (SAIL[1], 61)):
        reach = np.hypot(x - px, y - py)
        a = np.degrees(np.arctan2(np.abs(y - py), np.abs(x - px)))
        pull += np.where((np.abs(a - 14) < 2.4) | (np.abs(a - 34) < 2.4) | (np.abs(a - 58) < 2.6), np.clip(1 - reach / 44, 0, 1) * 1.5, 0)
    n = fbm(x, y, 26, 10, 31831, 2) - 0.5
    lev = 4.35 - d / 20 + n * 0.8 - pull
    body = king_shadow()
    one = Cv(BW, BH)
    lay(one, clean(np.clip(np.floor(lev), 0, 4), 2), [PURPLE[3], PURPLE[4], GLOW, FIRE[4], WHITE], m)
    # 그림자는 천에 번진 두 빛깔뿐이다. 윤곽을 두르면 싸우는 왕과 헷갈린다
    soft = clean((np.roll(body, 1, 0) | np.roll(body, -1, 0) | np.roll(body, 1, 1) | np.roll(body, -1, 1)) + 0.0) > 0
    lay(one, x * 0, [PURPLE[4]], m & soft)
    lay(one, x * 0, [PURPLE[3]], m & body)
    # 하트 꼴 얼굴과 귓속만 옅게 비친다. 없으면 버섯이나 곰의 머리로 보인다
    face = (np.hypot(np.abs(x - 239) - 3, y - 26) < 3.5) | (np.hypot((x - 239) / 5.4, (y - 31) / 3.4) < 1) | (np.hypot(np.abs(x - 239) - 11.5, y - 27.5) < 2.0)
    lay(one, x * 0, [PURPLE[4]], face)
    for dx in (-4, 3):
        one.rect(239 + dx, 25, 2, 3, PURPLE[3])
    one.rect(236, 32, 7, 1, PURPLE[3]).px(235, 31, PURPLE[3]).px(243, 31, PURPLE[3])
    lay(one, x * 0, [IVORY[2]], m & ((y > low - 2) | (y < up + 1)))
    # 장대
    pole_ = Cv(BW, BH)
    for i, px in enumerate((SAIL[0] - 3, SAIL[1] + 3)):
        tube(pole_, [(px, 7, 1.8), (px, 104, 2.4)], [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]], 31832 + i, 0.4)
    cv.paste(pole_.outline(LACQ[0]), 0, 0)
    for px, k in ((SAIL[0] - 3, -1), (SAIL[1] + 3, 1)):
        for yy in (12, 60):
            cv.line([(px, yy - 1), (px - k * 5, yy)], PAPER[2])
        pennant(cv, px, 6, -k)
    cv.paste(one.outline(PURPLE[2]), 0, 0)
    fan_at = Cv(BW, BH)
    fan(fan_at, 268, 17, 14, -78, 66, (CRIMSON[1:], OCHRE[1:], INDIGO[1:]), 8, LACQ[0])
    fan_at = fan_at.outline(LACQ[0])
    a = np.array(fan_at.im)
    a[m | (y < 2) | (y > low)] = 0
    cv.paste(Image.fromarray(a, "RGBA"), 0, 0)


def walker(cv: Cv) -> None:
    """줄과 줄을 디딘 버선발. 구경꾼의 머리 위로 지나간다"""
    tightrope(cv)
    for px in (225, 247):
        foot = Cv(14, 19)
        foot.grid(1, 1, ["..hmmmd.....", "..hmmmd.....", "..hmmmd.....", "..hmmmd.....", ".hmmmmmd....", ".bbbbbbb....", "..wwwi......", "..wwwi......", ".wwwwwi...w.", ".wwwwwwwwwwi", ".wwwwwwwwwi.", "..iiiiiiii.."], {"h": RED[3], "m": RED[2], "d": RED[1], "b": BLUE[3], "w": WHITE, "i": IVORY[2]})
        paste_in(cv, foot.outline(LACQ[0]), px, ROPE_Y - 13)


def pennant(cv: Cv, x: int, y: int, way: int) -> None:
    """장대 끝의 색동 깃발"""
    for i in range(20):
        off = round(math.sin(i * 0.5) * 1.2)
        ramp = (CRIMSON, OCHRE, INDIGO, MUSLIN, JADE)[i // 4]
        n = 7 - abs(i - 16) // 2 if i > 15 else 7
        cv.rect(x + way * (i + 3), y + off, 1, n, ramp[2 if math.sin(i * 0.5 + 1) > -0.2 else 1])
    cv.rect(x - 1, y - 2, 3, 3, BRASS[2]).px(x - 1, y - 2, BRASS[3])


def king_shadow() -> np.ndarray:
    """흰 천에 비친 줄꾼. 긴 꼬리와 둥근 귀로 원숭이임을 안다"""
    x, y = mesh(BW, BH)

    def limb(pts: Sequence[tuple[float, float, float]]) -> np.ndarray:
        on = np.zeros(x.shape, bool)
        for px, py, r in smooth(list(pts), 8):
            on |= np.hypot(x - px, y - py) < r
        return on

    body = limb([(243, 53, 7), (241, 47, 6.2), (240, 41, 6.6)])
    body |= limb([(239, 52, 5), (233, 57, 4.2), (231, 66, 3)]) | limb([(247, 52, 5), (252, 57, 4.2), (253, 66, 3)])
    # 머리: 앞을 보는 넓적한 얼굴, 양옆으로 튀어나온 둥근 귀, 정수리의 삐친 털
    body |= np.hypot((x - 239) / 8.6, (y - 26.5) / 7.4) < 1
    body |= np.hypot((x - 239) / 6.8, (y - 31) / 5.0) < 1
    body |= (np.hypot(x - 227.5, y - 27.5) < 4.1) | (np.hypot(x - 250.5, y - 27.5) < 4.1)
    body |= limb([(239, 20, 2.0), (240, 18, 1.4), (242, 17, 1)])
    # 부채를 치켜든 팔과 균형을 잡는 팔
    body |= limb([(245, 38, 4), (256, 38, 3.4), (264, 30, 3), (268, 14, 3)])
    body |= limb([(235, 38, 4), (222, 42, 3.4), (211, 38, 3), (203, 32, 3.4)])
    # 말린 꼬리
    body |= limb([(248, 53, 2.6), (263, 55, 2.3), (277, 51, 2.2), (285, 42, 2.1), (283, 33, 2), (276, 32, 1.8), (275, 38, 1.6)])
    return body


def tightrope(cv: Cv) -> None:
    """높이 맨 줄. 양 끝은 가까운 난전 뒤로 넘어간다"""
    for pts in ([(60, 92), (163, ROPE_Y - 5)], [(163, ROPE_Y - 5), (200, ROPE_Y - 2), (240, ROPE_Y), (280, ROPE_Y - 2), (317, ROPE_Y - 5)], [(317, ROPE_Y - 5), (420, 92)]):
        braid(cv, curve(pts, 10), 1.0, LACQ[0], 4)


FURS = [(DIRT[1], DIRT[3], DIRT[4]), (IVORY[1], IVORY[2], IVORY[3]), (ROCK[2], ROCK[3], ROCK[5]), (FOX[0], FOX[2], FOX[3]), (HAIR[1], HAIR[2], HAIR[3]), (ROSE[1], ROSE[2], SKIN[3]), (STEEL[1], STEEL[2], STEEL[3]), (PAPER[0], PAPER[2], PAPER[3])]
COATS = [CRIMSON, INDIGO, MUSLIN, OCHRE, JADE, [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]]]


def onlooker(cv: Cv, x: int, y: int, r: int, k: int, hat: int, line: str) -> None:
    """이쪽을 보는 구경꾼. (x, y)는 얼굴 한가운데. 귀로 짐승을, 모자로 차림을 가른다"""
    one = Cv(r * 4 + 6, r * 5 + 8)
    cx, cy = r * 2 + 3, r * 2 + 4
    d, m, h = FURS[k % len(FURS)]
    coat = COATS[(k * 5 + hat) % len(COATS)]
    one.oval(cx - r - 2, cy + r - 2, r * 2 + 5, r * 2 + 4, coat[1]).oval(cx - r - 2, cy + r - 2, r * 2 + 1, r * 2 + 2, coat[2])
    one.line([(cx - 2, cy + r - 1), (cx, cy + r + 2), (cx + 2, cy + r - 1)], IVORY[3])
    ear = k % 4
    for s in (-1, 1):
        if ear == 0:
            one.oval(cx + s * r - 2, cy - r - 1, 4, 4, m).px(cx + s * r, cy - r + 1, d)
        elif ear == 1:
            one.poly([(cx + s * 2, cy - r + 1), (cx + s * (r + 1), cy - r - 3), (cx + s * r, cy - 1)], m)
        elif ear == 2:
            one.rect(cx + s * (r - 2) - 1, cy - r * 2 - 1, 3, r + 4, m).rect(cx + s * (r - 2), cy - r * 2, 1, r + 1, ROSE[2])
        else:
            one.oval(cx + s * (r + 1) - 2, cy - r + 1, 4, r + 3, d)
    one.oval(cx - r, cy - r, r * 2 + 1, r * 2, m).oval(cx - r, cy - r, r + 2, r, h).oval(cx - r + 1, cy - r + 2, r * 2 - 1, r * 2 - 3, m)
    one.oval(cx - r // 2, cy, r + 1, r - 1, h).px(cx, cy + 1, INK)
    for s in (-1, 1):
        one.rect(cx + s * (r // 2 + 1), cy - 1, 1, 2 if r > 4 else 1, INK)
    if hat == 0:
        # 갓
        one.rect(cx - r - 3, cy - r + 1, r * 2 + 7, 2, HAIR[0]).rect(cx - r + 2, cy - r - 4, r * 2 - 3, 5, HAIR[0]).rect(cx - r + 2, cy - r - 4, 2, 4, HAIR[2])
    elif hat == 1:
        # 머릿수건
        one.oval(cx - r, cy - r - 2, r * 2 + 1, r + 1, IVORY[3]).oval(cx, cy - r - 1, r, r - 1, IVORY[2]).rect(cx - r, cy - r + 2, r * 2 + 1, 1, IVORY[1])
        one.poly([(cx + r - 1, cy - r + 1), (cx + r + 3, cy - r - 1), (cx + r + 2, cy - r + 4)], IVORY[2])
    elif hat == 2:
        # 패랭이
        one.oval(cx - r - 3, cy - r - 1, r * 2 + 7, 4, PAPER[1]).oval(cx - r + 1, cy - r - 4, r * 2 - 1, 5, PAPER[2]).rect(cx - r + 1, cy - r - 1, r * 2 - 1, 1, RED[2])
    elif hat == 3:
        one.rect(cx - r + 1, cy - r + 2, r * 2 - 1, 2, RED[2]).rect(cx - r + 1, cy - r + 2, 3, 1, RED[3])
    paste_in(cv, one.outline(line), x - cx, y - cy)


# 구경꾼이 치켜든 나무 손. 주먹, 가위, 보
PADS = [["..mmm..", ".hmdmdm", ".hmdmdm", ".mmmmmm", ".dmmmmd", "..dmmd.", "...kk..", "...kk..", "...kk..", "...kk.."],
        [".h...m.", ".hm..m.", "..m.mm.", "..mmmd.", ".hmmdmd", ".mdmmmd", "..mmmd.", "...kk..", "...kk..", "...kk.."],
        [".h.h.m.", "hh.h.mm", ".mhhmm.", "mmmmmmd", "hmmrmmd", ".mmmmd.", "..mmd..", "...kk..", "...kk..", "...kk.."]]


def crowd(cv: Cv) -> None:
    """놀이판을 에워싼 구경꾼 세 줄. 갓과 머릿수건이 물결처럼 이어진다"""
    r = rng(31850)
    x, y = mesh(BW, BH)
    # 사람들 사이로 하늘이 비치면 어수선하므로 그늘로 메운다
    lay(cv, x * 0, [PURPLE[1]], (y > 88 + np.sin(x * 0.5) * 1.5) & (y < 116) & (x > 70) & (x < 412))
    for row, (y0, size, gap, line) in enumerate(((85, 4, 11, PURPLE[1]), (92, 5, 14, PURPLE[1]), (101, 6, 17, LACQ[0]))):
        for i, px in enumerate(range(72 + row * 5, 412, gap)):
            wave = math.sin(px * 0.045 + row * 1.4) * 1.8 + ((px - 240) / 170) ** 2 * (4 + row)
            hat = (0, 0, 1, 1, 2, 3, 4)[int(r.integers(7))]
            onlooker(cv, px + int(r.integers(-2, 3)), round(y0 + wave), size, int(r.integers(32)), hat, line)
            if row < 2 and i % 5 == 2 + row:
                one = Cv(9, 12)
                one.grid(1, 1, PADS[(i // 5 + row) % 3], {"h": PAPER[3], "m": FOX[3], "d": DIRT[3], "k": DIRT[1], "r": RED[2]})
                paste_in(cv, one.outline(LACQ[0]), px + 5, round(y0 + wave) - 13)


def ground_shape() -> np.ndarray:
    x = np.arange(BW, dtype=float)
    return 108 + ((x - 240) / 240) ** 2 * 9 + (fbm(x, x * 0, 17, 5, 31901, 2) - 0.5) * 3


def ground(cv: Cv) -> None:
    """한낮의 볕이 쏟아지는 빈 놀이판. 가장자리에는 차일의 그늘이 진다"""
    x, y = mesh(BW, BH)
    e = y - ground_shape()[None, :]
    land = e >= 0
    d = np.maximum(y - 60, 1)
    u, v = (x - 240) / d * 100, 9000 / d
    n = fbm(u, v, 30, 4.2, 31910, 3) - 0.5
    g = fbm(u, v, 13, 1.5, 31911, 2) - 0.5
    far = np.hypot((x - 240) / 214, (y - 172) / 74)
    # 볕 든 가운데는 밝기가 같은 두 누런빛이라 조용하다
    lay(cv, clean((n + g * 0.5 > 0.03) + 0.0, 3), [DIRT[4], PAPER[1]], land)
    lay(cv, clean((n - g * 0.6 > 0.05) + 0.0, 3), [PAPER[0], DIRT[3]], land & (clean((far + n * 0.5 + g * 0.3 > 0.93) + 0.0, 3) > 0))
    lay(cv, x * 0, [PAPER[0]], land & (clean((g + n * 0.3 > 0.24) + 0.0, 2) > 0) & (far > 0.5))
    # 차일의 그늘
    shade = far + n * 0.35 + g * 0.2
    lay(cv, clean((n + g > 0.02) + 0.0, 2), [HAIR[3], DIRT[2]], land & (clean((shade > 1.16) + 0.0, 3) > 0))
    lay(cv, x * 0, [DIRT[1]], (e >= 0) & (e < 1.4))
    lay(cv, x * 0, [DIRT[2]], (e >= 1.4) & (e < 4 + n * 5))
    # 놀이판을 두른 회 줄. 닳아 군데군데 끊겼다
    ring = np.abs(np.hypot((x - 240) / 176, (y - 174) / 57) - 1)
    worn = fbm(x, y, 9, 3, 31920, 2)
    lay(cv, x * 0, [PAPER[2]], land & (ring < 0.013 + 0.012 * (y > 174)) & (worn > 0.42))
    # 흩날린 색종이. 줄 밖에만 떨어진다
    r = rng(31930)
    for _ in range(150):
        a, b = int(r.integers(4, 474)), int(r.integers(116, 236))
        c = (RED[2], BLUE[3], BRASS[3], IVORY[3], TEAL[2])[int(r.integers(5))]
        if math.hypot((a - 240) / 190, (b - 174) / 62) > 1:
            cv.rect(a, b, 2, 1, c)
            if b > 180:
                cv.px(a + 1, b + 1, c)


def booth(flip: bool) -> Cv:
    """화면 끝의 가까운 난전. 줄무늬 차일 아래 물건이 가득하다. flip이면 오른쪽 것"""
    w, h = 124, 178
    cv = Cv(w, h)
    x, y = mesh(w, h)
    n = fbm(x, y, 12, 9, 31950 + flip, 2) - 0.5
    # 그늘진 속
    lay(cv, 1.0 + (y > 80) - (y < 68), [PURPLE[0], LACQ[0], LACQ[0]], (x < 92) & (y > 40) & (y < 150))
    lay(cv, x * 0, [LACQ[1]], (x < 92) & (y > 68) & (y < 150) & (x % 15 == 4))
    # 선반
    for yy, x1 in ((94, 90),):
        plankpoly(cv, [(-2, yy), (x1, yy), (x1, yy + 4), (-2, yy + 4)], WOOD[1:], 31952, 0.2)
    if not flip:
        # 처마 밑에 건 탈과 선반의 놋그릇
        cv.rect(0, 64, 92, 2, DIRT[1])
        for k, px, py in ((1, 6, 70), (2, 26, 68), (0, 47, 70), (3, 68, 69)):
            cv.line([(px + 7, 64), (px + 7, py + 1)], PAPER[2])
            mask(cv, k, px, py)
        for px, w_, c in ((10, 15, 2), (28, 13, 3), (46, 15, 2), (64, 13, 1), (80, 13, 3)):
            for j in range(c):
                bowl(cv, px, 112 - j * 5, w_, 5)
    else:
        # 부채와 비단 두루마리
        for i, (px, cols) in enumerate(((16, (CRIMSON[1:], MUSLIN[1:])), (46, (OCHRE[1:], INDIGO[1:])), (75, (JADE[1:], MUSLIN[1:])))):
            fan(cv, px, 88, 17, -90, 64, cols, 7)
        for i, ramp in enumerate((INDIGO, CRIMSON, MUSLIN, OCHRE, JADE, CRIMSON, INDIGO)):
            px = 8 + i * 12
            paint(cv, 2.6 - (x - px) / 5 * 1.0, ramp, (np.abs(x - px) < 5) & (y >= 102 + i % 2 * 2) & (y < 120))
            ball(cv, px, 103 + i % 2 * 2, 5, 2.6, [ramp[0], ramp[3]], 31960 + i)
    # 좌판
    ramp = CRIMSON if not flip else INDIGO
    m = (x < 100) & (y >= 117) & (y < 124)
    paint(cv, 3.0 + n * 1.4, ramp, m & (x < 94 + (y - 117)))
    p = x % 25 / 25
    dip = 16 + 6 * np.sin(p * math.pi)
    slat = np.floor(x / 9) * 7 % 3 * 0.5
    paint(cv, 2.0 + slat - (x % 9 < 1) * 2 - (y < 150) * 0.5, WOOD, (x < 96) & (y >= 124) & (y < 160))
    m = (x < 101) & (y >= 124) & (y < 124 + dip)
    paint(cv, 1.8 + np.cos((p - 0.35) * 2 * math.pi) * 0.9 + np.sin(p * 6 * math.pi) * 0.3, ramp, m)
    lay(cv, x * 0, [BRASS[2]], m & (y >= 122 + dip))
    lay(cv, x * 0, [BRASS[3]], m & (y < 121 + dip) & (np.abs(p - 0.5) < 0.07) & (np.abs(y - 131) < 1.6))
    # 기둥
    bamboo(cv, (95, 44), (97, 164), 3.4, 31970 + flip)
    ball(cv, 97, 165, 8, 4, [ROCK[1], ROCK[2], ROCK[4], IVORY[2]], 31972)
    bow(cv, 96, 78, 20, OCHRE if not flip else CRIMSON)
    # 차일
    canopy(cv, (-40, 74, 16 if not flip else 22), (-30, 118, 50 if not flip else 54), 13, 9, (CRIMSON, MUSLIN) if not flip else (INDIGO, MUSLIN), 31980 + flip, belly=2.0)
    return cv.flip() if flip else cv


def castshade(cv: Cv, cx: float, foot: float, rx: float, ry: float) -> None:
    """한낮이라 그림자는 발밑에 짧게 고인다"""
    x, y = mesh(BW, BH)
    d = np.hypot((x - cx - 2) / rx, (y - foot) / ry) + (fbm(x, y, 9, 2, 31990, 2) - 0.5) * 0.3
    lay(cv, x * 0, [DIRT[1]], clean((d < 1) + 0.0, 1) > 0)


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    tents(cv)
    spinners(cv)
    sail(cv)
    crowd(cv)
    walker(cv)
    ground(cv)
    left, right = booth(False), booth(True)
    castshade(cv, 46, 163, 66, 9)
    paste_in(cv, left, 0, 0)
    castshade(cv, 434, 163, 66, 9)
    paste_in(cv, right, BW - right.w, 0)
    for one, px, foot, rx in ((lamp(1), 82, 177, 13), (lamp(0).flip(), 398, 177, 13), (drums(), 30, 196, 24), (poles(), 452, 198, 18), (crate(), 28, 238, 24), (rope(), 446, 238, 30)):
        castshade(cv, px, foot - 2, rx, 5)
        standing(cv, one, px, foot)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
WAY = {(i, 9) for i in range(4, 17)} | {(i, 6) for i in range(4, 15)} | {(5, j) for j in range(6, 10)} | {(6, j) for j in range(6, 13)} | {(14, j) for j in range(5, 13)} | {(13, j) for j in range(6, 10)} | {(8, 12), (9, 12), (10, 12), (10, 11)}


def mob(k: int, col: int = 0) -> Image.Image:
    """이 사냥터의 몹. 아직 그려지지 않았으면 다른 곳의 몹을 세워 본다"""
    name = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_yutfield.png"
    return cell(name, col, k % 4, 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리"""
    name = "boss_rpsmonkey" if (OUT / "boss_rpsmonkey.png").exists() and (SHEETS / "boss_rpsmonkey.json").exists() else "boss_yuthorse"
    box = json.loads((SHEETS / f"{name}.json").read_text(encoding="utf-8"))
    return cell(f"{name}.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king_: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(32000)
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
        ("seat", 11, 3), ("stall", 5, 3), ("lamp0", 7, 3), ("poles", 15, 4), ("lamp1", 16, 7), ("drums", 4, 6), ("rope", 15, 9), ("masks", 4, 9), ("crate", 12, 9), ("drums", 8, 9), ("stall", 12, 10))]
    things.append((chest(False).im, 11, 7))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 6), (9, 7), (6, 6), (7, 8)))]
    foes = [(mob(k, k % 5), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (15, 10), (12, 7), (4, 8)))]
    things += foes
    boss, ox, oy = lord()
    if king_:
        things.append((boss, 11, 4))
    walkers = [id(im) for im, _, _ in things if im.size == (48, 48)]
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
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((1, 262, 150), (2, 254, 196), (0, 268, 230))]
    else:
        who += [(mob(k, k % 3), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 길, 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 8), rng(32050)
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
PROP_SIZES = {"stall": (56, 48), "drums": (50, 46), "poles": (48, 68), "masks": (46, 60), "rope": (62, 62), "crate": (46, 44), "lamp0": (32, 60), "lamp1": (32, 60), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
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
