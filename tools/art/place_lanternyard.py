"""연등 마당(lanternyard)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_lanternyard.py [미리보기 폴더]
- 출력: public/assets/의 tiles_lanternyard·props_lanternyard(png, json)와 bg_lanternyard.png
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
from place_pinepass import braid, over, strewn
from region_goblin import cell, shade_oval
from world import (BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ground_uv, ink, lay, mesh, paste_in, rng, spots, tube)

STEEL, IVORY, NIGHT, BLUE, ROCK = PAL["steel"], PAL["ivory"], PAL["night"], PAL["blue"], PAL["rock"]
HAIR, DIRT, PAPER, BRASS, RED = PAL["hair"], PAL["dirt"], PAL["paper"], PAL["brass"], PAL["red"]
FIRE, FOX, ROSE, HEAL, LEAF = PAL["fire"], PAL["fox"], PAL["rose"], PAL["heal"], PAL["leaf"]
TEAL, PURPLE, LACQ, FOXF, GRASS = PAL["teal"], PAL["purple"], PAL["lacquer"], PAL["foxfire"], PAL["grass"]
VOID, GLOW = PAL["void"], PAL["glow"][0]

ID = "lanternyard"
SEAT = (158, 144)

# 어두운 색에서 밝은 색 순서. 돌의 그늘은 쪽빛을, 밝은 쪽은 등불의 누런 기운을 머금는다
STONE = [NIGHT[2], STEEL[1], IVORY[0], IVORY[1], IVORY[2], IVORY[3]]
DUSK = [BLUE[0], NIGHT[2], NIGHT[3], STEEL[2], IVORY[1], IVORY[2]]
WOOD = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
STRAW = [DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
# 연등의 네 빛깔: 분홍, 노랑, 연두, 하늘
PINK = [ROSE[0], ROSE[1], ROSE[2], GLOW, FIRE[4]]
GOLD = [FOX[1], BRASS[2], FIRE[3], BRASS[3], FIRE[4]]
LIME = [HEAL[0], HEAL[1], LEAF[4], HEAL[2], HEAL[3]]
AQUA = [BLUE[2], BLUE[3], BLUE[4], FOXF[3], "#ffffff"]
HUES = [PINK, GOLD, LIME, AQUA]

Pt = tuple[float, float]


# ---------------------------------------------------------------- 붓

def like(cv: Cv) -> Cv:
    return Cv(cv.w, cv.h)


def paint(cv: Cv, lev: np.ndarray, ramp: Sequence[str], m: np.ndarray, line: str | None = INK) -> np.ndarray:
    """단계를 다듬어 칠하고, 이미 있는 그림과 겹치는 자리에 테두리를 두른다"""
    one = like(cv)
    lay(one, clean(np.clip(np.floor(lev), 0, len(ramp) - 1), 2), list(ramp), m)
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)
    return m


def ball(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: Sequence[str] = STONE, bias: float = 0.0, seed: int = 1, rough: float = 0.8,
         power: float = 2.0, line: str | None = INK) -> np.ndarray:
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    d = np.abs(nx) ** power + np.abs(ny) ** power
    nz = np.sqrt(np.clip(1 - d, 0, 1))
    lev = (0.42 - nx * 0.28 - ny * 0.34 + nz * 0.22) * len(ramp) + (fbm(x, y, 5, 4, seed, 2) - 0.5) * rough * 2 + bias
    return paint(cv, lev, ramp, d < 1, line)


def hewn(x: np.ndarray, y: np.ndarray, seed: int) -> np.ndarray:
    """정으로 다듬은 돌의 얼룩과 알갱이"""
    speck = rng(seed, 3).random((97, 89))[y.astype(int) % 97, x.astype(int) % 89]
    return (fbm(x, y, 9, 6, seed, 3) - 0.5) * 2.2 + (speck > 0.955) * 0.9 - (speck < 0.04) * 0.9


def block(cv: Cv, cx: float, y0: float, y1: float, w0: float, w1: float, seed: int, side: float = 0.2, lev: float = 3.6, ramp: Sequence[str] = STONE,
          line: str | None = INK, lip: bool = True, fade: float = 0.9) -> None:
    """돌 한 단. w0, w1은 위와 아래의 반폭, side는 오른쪽 그늘진 면이 차지하는 비율"""
    x, y = mesh(cv.w, cv.h)
    t = np.clip((y - y0) / max(1, y1 - y0), 0, 1)
    half = w0 + (w1 - w0) * t
    m = (y >= y0) & (y <= y1) & (np.abs(x - cx) <= half)
    corner = cx + half * (1 - 2 * side)
    front = x <= corner
    s = lev - t * fade + hewn(x, y, seed) * 0.62 + np.where(front, 0, -1.7)
    if lip:
        s = np.where(y < y0 + 1, np.where(front, lev + 1.2, lev - 0.6), s)
    s = np.where((np.abs(x - corner) < 0.8) & front, s + 0.8, s)
    paint(cv, s, ramp, m, line)


def roof(cv: Cv, cx: float, y0: float, y1: float, wt: float, wb: float, up: float, seed: int, side: float = 0.2, lev: float = 3.4,
         ramp: Sequence[str] = STONE, line: str | None = INK, even: bool = False) -> None:
    """지붕돌. 낙수면이 오목하게 흘러 처마 끝에서 들린다. even은 좌우를 똑같이 든다"""
    x, y = mesh(cv.w, cv.h)
    corner = cx + wb * (1 - 2 * side)
    u = np.where(x <= corner, (x - (cx - wb + corner) / 2) / ((corner - cx + wb) / 2), (x - (cx + wb + corner) / 2) / max(1, (cx + wb - corner) / 2))
    u = np.clip(np.abs(u), 0, 1)
    # 좁게 보이는 옆면은 처마가 조금만 처져야 귀가 가시처럼 솟지 않는다
    lift = up * np.where(x <= corner, u**3, 0.72 + 0.28 * u**2)
    if even:
        # 작은 지붕은 모서리를 따로 들면 옆면이 지느러미처럼 튀어나온다
        lift = up * np.clip(np.abs(x - cx) / wb, 0, 1) ** 2.4
    ty = np.clip((y + lift - y0) / (y1 - y0), 0, 1.0)
    half = wt + (wb - wt) * ty ** 1.7
    eave = 2.4 if y1 - y0 < 14 else 3.4
    m = (y >= y0) & (y + lift <= y1) & (np.abs(x - cx) <= half)
    ridge = cx + half * (1 - 2 * side)
    front = x <= ridge
    low = y + lift > y1 - eave
    s = lev + 0.5 - ty * 1.3 + hewn(x, y, seed) * 0.6 + np.where(front, 0, -1.5)
    s = np.where(low, np.where(front, lev + 0.2, lev - 1.9), s)
    s = np.where(low & (y + lift <= y1 - eave + 1), np.where(front, lev + 1.8, lev - 0.2), s)
    s = np.where((np.abs(x - ridge) < 0.9) & front, lev + 1.6, s)
    paint(cv, s, ramp, m, line)


def moss(cv: Cv, seed: int, items: Sequence[tuple[float, float, float, float]]) -> None:
    """돌 위에 앉은 이끼 (가운데 x, y, 반폭, 반높이)"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 3.2, 2.2, seed, 2) - 0.5
    for cx, cy, rx, ry in items:
        d = np.hypot((x - cx) / rx, (y - cy) / ry) + n * 1.3
        lay(cv, np.where(y + x * 0.3 < cy + cx * 0.3 - ry * 0.2, 2, np.where(d > 0.7, 0, 1)), [LEAF[1], LEAF[2], LEAF[3]], (d < 1) & alpha(cv) & (np.array(cv.im)[:, :, 0] > 0x40))


FLAMES = [["..f..", "..f..", ".fFf.", ".fFf.", "fFWFf", "fFWFf", ".FWF."], [".f...", ".ff..", ".fFf.", "fFFf.", "fFWFf", "fFWFf", ".FWF."],
          ["...f.", "..ff.", ".fFf.", ".fFFf", "fFWFf", "fFWFf", ".FWF."]]


def flame(cv: Cv, x: int, foot: int, k: int = 0, small: bool = False) -> None:
    """촛불. (x, foot)은 심지 바로 위"""
    rows = FLAMES[k % 3]
    if small:
        rows = [["..f..", ".fFf.", ".FWF.", ".FWF."], [".f...", ".fFf.", ".FWF.", ".FWF."], ["...f.", ".fFf.", ".FWF.", ".FWF."]][k % 3]
    cv.grid(x - 2, foot - len(rows) + 1, rows, {"f": FIRE[2], "F": FIRE[3], "W": FIRE[4]})


def lantern(rad: int, hue: int, seed: int = 0, tail: int | None = None) -> Cv:
    """매단 연등. 끝이 뾰족한 종이 꽃잎을 층층이 붙인 공 모양이고 속에서 빛이 난다. 줄에 거는 자리는 (rad + 2, 0)"""
    ramp = HUES[hue % 4]
    tail = round(rad * 1.1) if tail is None else tail
    ry = rad * 0.88
    cap = max(1, round(rad * 0.22))
    w, h = rad * 2 + 5, cap + round(ry * 2) + 3 + tail
    cv = Cv(w, h)
    cx, cy = rad + 2, cap + ry + 0.5
    x, y = mesh(w, h)
    nx, ny = (x - cx) / (rad + 0.4), (y - cy) / (ry + 0.4)
    m = nx**2 + ny**2 < 1
    core = 1 - np.hypot(nx * 0.95, (ny - 0.18))
    lev = 1.0 + core * 3.6 - nx * 0.5
    if rad >= 6:
        lon = np.arcsin(np.clip(nx / np.sqrt(np.clip(1 - ny**2, 0.02, 1)), -1, 1)) / math.pi
        v = np.arcsin(np.clip(ny, -1, 1)) / math.pi + 0.5
        cols, rows = max(4, round(rad * 0.46)), max(3, round(rad * 0.32))
        for j in range(rows + 1):
            f = np.abs((lon * cols + 0.5 * (j % 2)) % 1 - 0.5) * 2
            edge = v * rows - j + 0.55 - f**1.5 * 0.95
            on = edge > 0
            lev = np.where(on, 1.4 + core * 2.6 - nx * 0.6 + np.clip(0.55 - edge, 0, 1) * 1.7 - (f > 0.80) * 0.9, lev)
            lev = np.where(on & (edge < 0.14), lev + 0.7, lev)
            lev = np.where((edge <= 0) & (edge > -0.26), lev - 1.2, lev)
    lay(cv, np.clip(np.floor(lev), 0, 4), ramp, m)
    # 꼭지와 밑받침의 푸른 잎
    lf = (HEAL[0], HEAL[1]) if hue % 4 != 2 else (TEAL[0], TEAL[1])
    half = max(1, round(rad * 0.42))
    if rad >= 4:
        for q in range(cap):
            cv.rect(round(cx - half * (q + 1) / cap), 1 + q, 2 * round(half * (q + 1) / cap) + 1, 1, lf[1])
        cv.rect(round(cx - half), round(cy + ry) - 1, half * 2 + 1, 2, lf[0]).rect(round(cx - half), round(cy + ry) - 1, half, 1, lf[1])
    # 꼬리 술
    if tail > 1:
        ty = round(cy + ry) + (1 if rad >= 4 else 0)
        for q in range(tail):
            t = q / tail
            cv.px(round(cx), ty + q, ramp[2])
            if rad >= 6:
                cv.px(round(cx) - 1 - (t > 0.6), ty + q, ramp[3]).px(round(cx) + 1 + (t > 0.6 and seed % 2), ty + q, ramp[1])
    return cv


def petal(cv: Cv, x: float, y: float, deg: float, ln: float, wd: float, ramp: Sequence[str], lit: float = 0.0, line: str | None = None) -> None:
    """밑동 (x, y)에서 deg 쪽으로 솟은 꽃잎 하나. 0이 위쪽, 끝이 뾰족하다"""
    gx, gy = mesh(cv.w, cv.h)
    a = math.radians(deg - 90)
    dx, dy = gx - x, gy - y
    t = (dx * math.cos(a) + dy * math.sin(a)) / ln
    s = -dx * math.sin(a) + dy * math.cos(a)
    half = wd * np.sin(np.clip(t, 0, 1) ** 0.75 * math.pi) ** 0.85 + 0.35
    m = (t >= 0) & (t <= 1) & (np.abs(s) <= half)
    lev = 2.5 + lit - np.abs(s) / np.maximum(half, 1) * 0.9 - (s > 0) * 0.5 + (0.45 - t) * 1.6 + (t > 0.86) * 1.2
    one = like(cv)
    lay(one, np.clip(np.floor(lev), 0, len(ramp) - 1), list(ramp), m)
    over(cv, one, line or ramp[0])


def paw(cv: Cv, x: int, y: int, c: str, lit: str | None = None) -> None:
    rows = [".k.k.", "k.k.k", ".kkk.", ".kkk."]
    if lit:
        cv.grid(x, y + 1, rows, {"k": lit})
    cv.grid(x, y, rows, {"k": c})


# ---------------------------------------------------------------- 타일

COURSES = [0, 8, 17, 24]


def worn(r: np.random.Generator, n: int, broken: float) -> list[bool]:
    """줄눈이 닳아 흐려진 자리. 점점이 끊으면 바느질 자국으로 보여 몇 픽셀씩 이어서 끊는다. 양 끝은 늘 흐리다"""
    out: list[bool] = []
    while len(out) < n:
        out += [True] * int(r.integers(2, 4 + round(broken * 12))) + [False] * int(r.integers(2, 4 + round((1 - broken) * 12)))
    return [True] + out[:n - 2] + [True]


def paving(var: int, seed: int, courses: Sequence[int], ramp: dict[str, str], tones: Sequence[str], joints: tuple[int, int], broken: float) -> Cv:
    """고르게 깐 박석. 칸의 양옆에 걸친 돌은 어느 번호나 같은 빛이고, 안쪽 돌만 폭과 빛이 달라진다"""
    cv = Cv(T, T).rect(0, 0, T, T, ramp["base"])
    r = rng(seed, var)
    # 줄눈의 굽이는 번호마다 다르다. 위로 굽으면 칸을 넘으므로 아래로만 굽는다
    wob = [round(math.sin(i / (T - 1) * math.pi) * (0, 1, 0.7)[var % 3]) for i in range(T)]
    for q, (a, b) in enumerate(zip(courses, courses[1:])):
        n = joints[0] + int(r.random() < 0.5) * (joints[1] - joints[0])
        cuts = sorted(int(v) for v in r.permutation(np.arange(3, 22, 6))[:n] + r.integers(-1, 2, n))
        cuts = [c for k, c in enumerate(cuts) if k == 0 or c - cuts[k - 1] >= 8]
        for k, (c0, c1) in enumerate(zip(cuts, cuts[1:])):
            tone = tones[int(r.integers(len(tones)))]
            for i in range(c0 + 1, c1):
                for j in range(a + 1, b):
                    cv.px(i, (j + wob[i]) % T, tone)
        for c in cuts:
            lean = int(r.integers(-1, 2))
            # 가로 줄눈이 흐린 바닥에서 세로만 짙으면 긁힌 자국으로 보인다
            faint = r.random() < broken or broken > 0.5
            for j in range(a + 1, b):
                i = c + (lean if j > (a + b) / 2 else 0)
                cv.px(i, (j + wob[c]) % T, ramp["soft"] if faint else ramp["gap"])
                if not faint and j == a + 2:
                    cv.px(i + 1, (j + wob[c]) % T, ramp["lit"])
        gone = worn(r, T, broken)
        # 두 켜를 한 돌로 이은 자리. 켜가 끝없이 나란하면 벽돌담으로 보인다
        big = (0, 0) if q == 0 or (var + q) % 2 else (4 + var % 3 * 2, 17 + var % 3)
        for i in range(T):
            y = (a + wob[i]) % T
            if big[0] < i < big[1]:
                cv.px(i, y, cv.im.getpixel((i, (y - 2) % T)))
                continue
            cv.px(i, y, ramp["soft"] if gone[i] else ramp["gap"])
            if not gone[i] and gone[i - 1]:
                cv.px(i, (y + 1) % T, ramp["lit"])
    for _ in range(4):
        x, y = int(r.integers(1, T - 1)), int(r.integers(1, T - 1))
        cv.px(x, y, ramp["soft"] if r.random() < 0.6 else ramp["lit"])
    return cv


def fallen(cv: Cv, x: int, y: int, k: int) -> None:
    """바닥에 떨어진 작은 꽃잎"""
    rows = [["wp.", ".pr"], [".wp", "pr."], ["pp.", ".pr"]][k % 3]
    cv.grid(x, y, rows, {"w": GLOW, "p": ROSE[2], "r": ROSE[1]})


FLOOR = {"base": STEEL[2], "gap": STEEL[1], "soft": NIGHT[4], "lit": IVORY[1]}
LANE = {"base": ROCK[5], "gap": ROCK[4], "soft": ROCK[5], "lit": IVORY[2]}


def court(var: int, plain: bool = False) -> Cv:
    """쪽빛 밤에 젖은 마당의 박석"""
    # 푸른 돌이 번호마다 있으면 24px마다 웅덩이처럼 되풀이돼 두 번호에만 둔다
    cv = paving(var, 9101, COURSES, FLOOR, (NIGHT[4], STEEL[2]) if var in (1, 4) else (STEEL[2],), (1, 2), 0.82)
    if not plain and var == 2:
        x, y = spots(9120 + var, 1, 5, T - 7, 1)[0]
        fallen(cv, x, y, var)
    return cv


def extra(var: int) -> Cv:
    cv = court(6 + var, plain=True)
    if var == 0:
        # 연꽃에서 떨어진 꽃잎 셋
        for x, y, deg, ln in ((10, 12, -62, 8), (12, 20, 38, 8), (14, 8, 82, 7)):
            one = like(cv)
            petal(one, x, y, deg, ln, 2.7, [ROSE[0], ROSE[1], ROSE[2], ROSE[2], GLOW], 0.9)
            over(cv, one, NIGHT[3])
        cv.dots([(19, 13), (3, 18), (9, 4)], ROSE[2])
        return cv
    # 타다 남은 초 토막과 굳은 촛농
    wax = {"w": IVORY[3], "i": PAPER[3], "d": PAPER[1], "k": NIGHT[3], "h": INK, "r": FIRE[2]}
    cv.grid(5, 6, [
        "....h.......",
        "...khk......",
        "..kwwik.....",
        "..kiwdk.....",
        "..kwidk.....",
        ".kkwidkkk...",
        "kwwwwiwwik..",
        "kiwwwwwidkk.",
        ".kdiiiiddwik",
        "..kkkkkkkdk.",
        ".........k..",
    ], wax)
    for x, y in ((3, 4), (17, 6), (4, 19), (15, 19)):
        cv.grid(x, y, ["wi", "id"], wax)
    cv.px(19, 10, PAPER[3]).px(8, 20, PAPER[3])
    return cv


def lane(var: int, plain: bool = False) -> Cv:
    """탑을 도는 길. 오래 밟혀 반질반질한 너른 돌에 발자국이 남았다"""
    cv = paving(var, 9201, (0, 12, 24), LANE, (ROCK[5],), (1, 2), 0.25)
    if not plain and var == 1:
        for x, y in ((6, 4), (12, 15)):
            paw(cv, x, y, ROCK[3], IVORY[2])
    return cv


def lane_edge(mask: int) -> Cv:
    """길가의 장대석. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽"""
    path, ground = lane(mask % 4, plain=True), court(mask % 6, plain=True)
    x, y = mesh(T, T)
    near = np.full(x.shape, 99.0)
    for bit, d in ((1, y), (2, T - 1 - x), (4, T - 1 - y), (8, x)):
        if mask & bit:
            near = np.minimum(near, d)
    for bits, (cx, cy) in ((3, (15, 8)), (6, (15, 15)), (12, (8, 15)), (9, (8, 8))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 8 - np.hypot(x - cx, y - cy)), near)
    near = np.round(near)
    arr = np.where((near < 2)[:, :, None], np.array(ground.im), np.array(path.im)).astype(np.uint8)
    cv = Cv(T, T).paste(Image.fromarray(arr, "RGBA"), 0, 0)
    curb = (near >= 2) & (near < 5)
    lay(cv, near - 2, [IVORY[2], IVORY[1], IVORY[1]], curb)
    # 장대석의 이음매. 가로 변은 x로, 세로 변은 y로 나눈다
    flat = np.minimum(y, T - 1 - y) <= np.minimum(x, T - 1 - x)
    along = np.where(flat, x, y)
    lay(cv, x * 0, [IVORY[0]], curb & (along % 12 == 5))
    lay(cv, x * 0, [ROCK[3]], near == 5)
    lay(cv, x * 0, [NIGHT[3]], near == 1)
    return cv


BULB = [
    "....kdk....",
    ".kdmmmmmdk.",
    ".mhmdmdmmd.",
    "mhmdmmmdmmd",
    "mhmdmmmdmmd",
    "mmmdmmmdmdd",
    "dmmdmmmdmdd",
    ".dmmdmdmdd.",
    "..kdddddk..",
    ".....m.....",
]
# 불 낮춘 등의 빛깔 (그늘, 바탕, 볼). 칸을 넘는 등은 모두 쪽빛이라 되풀이가 눈에 띄지 않는다
CALM = [(BLUE[0], BLUE[1], NIGHT[2]), (BLUE[0], BLUE[1], BLUE[1]), (BLUE[0], NIGHT[2], BLUE[1])]
FADED = {(0, 1): (BLUE[0], VOID[2], BLUE[1]), (1, 0): (PURPLE[0], PURPLE[1], PURPLE[1]), (1, 1): (NIGHT[1], TEAL[0], TEAL[0])}


def wall_top(var: int) -> Cv:
    """마당을 덮고 겹겹이 걸린 연등의 지붕. 멀어서 불빛이 어둑하게 가라앉았다"""
    cv = Cv(T, T).rect(0, 0, T, T, NIGHT[1])
    inside = lambda q: q[0] + 11 <= T and q[1] + 10 <= T
    # 빛깔 있는 등을 맨 앞에 두어 온전한 동그라미로 보이게 한다
    order = sorted(strewn(9323, var,7.6, 11, 10, 1.1), key=lambda q: (inside(q), q[1]))
    # 한 장에만 빛깔을 넣는다. 두 장 다 넣으면 24px마다 하나씩 떠서 격자로 보인다
    first = sum(not inside(q) for q in order)
    for n, (x, y, i) in enumerate(order):
        legend = dict(zip("dmhk", (*FADED.get((var, n - first), CALM[i % 3]), NIGHT[1])))
        for dy, row in enumerate(BULB):
            for dx, ch in enumerate(row):
                if ch != ".":
                    cv.px((x + dx) % T, (y + dy) % T, legend[ch])
    return cv


CUB = [
    "...kkkkkkkkkk...",
    "..kmmdmmmmdmmk..",
    ".kmdmmdmmdmmdmk.",
    ".kmmdLLLLLLdmmk.",
    "kmdmddLLLLddmdmk",
    "kmmdLeeLLeeLdmmk",
    "kdmmLeeLLeeLmmdk",
    "kmmdLLnnnnLLdmmk",
    ".kdmLkLnnLkLmdk.",
    ".kmmdLkkkkLdmmk.",
    "..kkmmLttLmmkk..",
    "...krrrrrrrrk...",
    "...kLLkyykLLk...",
    "..kLLLkybkLLLk..",
    "...kkkkkkkkkk...",
]
CUBC = {"k": INK, "L": IVORY[2], "m": IVORY[1], "d": STEEL[1], "e": INK, "n": HAIR[2], "t": ROSE[2], "r": RED[2], "y": BRASS[3], "b": BRASS[1]}


def wall_column(var: int) -> tuple[Cv, Cv]:
    """줄에 매단 연등과 돌난간 두 칸(24x48)"""
    h = T * 2
    cv = Cv(T, h).rect(0, 0, T, h, BLUE[0])
    x, y = mesh(T, h)
    # 등불이 번진 밤공기
    glow = np.zeros(x.shape)
    hang = {0: [(6, 5, 0), (18, 8, 1)], 1: [(5, 3, 3), (19, 4, 2)], 2: [(6, 8, 2), (18, 5, 0)]}[var]
    for lx, ly, _ in hang:
        glow = np.maximum(glow, 1 - np.hypot(x - lx, (y - ly - 6) * 0.9) / 13)
    glow = np.where((x < 2) | (x > T - 3), 0.35, glow) * (y < 26)
    lay(cv, clean(np.floor(np.clip(glow, 0, 1) * 3.2), 2), [BLUE[0], BLUE[1], PURPLE[1], PURPLE[1]], y < 26)
    # 뒤쪽 멀리 걸린 작은 등
    for i, (px, py, hue) in enumerate(((12, 16, 1), (1, 18, 0), (23, 17, 3), (12, 4, 3))):
        if var == 1 and i in (0, 3):
            continue
        ramp = HUES[(hue + var * (0 < px < 23)) % 4]
        cv.rect(px - 1, py, 3, 3, ramp[1]).px(px, py + 1, ramp[3]).px(px, py + 3, ramp[0])
    # 줄은 칸 끝에서 늘 같은 높이로 만난다
    for i in range(T):
        cv.px(i, 1 + round(math.sin(i / (T - 1) * math.pi) * 1.4), PAPER[0])
    for n, (lx, ly, hue) in enumerate(hang):
        for q in range(2, ly):
            cv.px(lx, q, PAPER[0])
        one = lantern(5 if var != 1 else 4, hue, n, 4 if var != 1 else 3)
        over(cv, like(cv).paste(one, lx - (one.w - 1) // 2, ly - 1), BLUE[0])

    # 난간의 돌받침 사이로 보이는 어둠과 바깥 마당의 등불
    lay(cv, (y > 38).astype(float), [BLUE[0], NIGHT[1]], y >= 24)
    # 엄지기둥과 연봉오리. 폭 24마다 하나씩, 어느 번호나 같은 자리다
    ramp = [NIGHT[2], STEEL[1], IVORY[0], IVORY[1], IVORY[2], IVORY[3]]
    grain_ = hewn(x + var * 31, y, 9401) * 0.55
    # 돌난간대
    rail = (y >= 25) & (y <= 29)
    lay(cv, clean(np.clip(np.floor(np.select([y == 25, y <= 27, y == 28], [4.6, 3.4, 2.4], 1.2) + grain_ * (y < 28)), 0, 5)), ramp, rail)
    lay(cv, x * 0, [INK], (y == 24) | (y == 30))
    # 아래 지대석
    sill = (y >= 40) & (y <= 45)
    lay(cv, clean(np.clip(np.floor(np.select([y == 40, y <= 43], [4.4, 3.0], 1.8) + grain_ * (y > 40)), 0, 5)), ramp, sill)
    lay(cv, x * 0, [INK], (y == 39) | (y == 46))
    lay(cv, x * 0, [NIGHT[3]], y == 47)
    joint = (5, 14, 19)[var]
    cv.rect(joint, 41, 1, 5, STEEL[1]).rect(joint + 1, 41, 1, 3, IVORY[2])
    if var == 0:
        # 구름 모양으로 뚫은 청판
        cv.rect(0, 31, T, 8, IVORY[0]).rect(0, 31, T, 1, IVORY[1])
        cv.grid(3, 32, ["...kkkk..k..kkkk..", "..kddddkkdkkddddk.", ".kddddddddddddddwk", "kdddddddddddddddwk", ".kddddddddddddddk.", "..kwwwwwwwwwwwwk.."], {"k": STEEL[1], "d": BLUE[0], "w": IVORY[2]})
        cv.rect(0, 31, 1, 8, IVORY[2]).rect(23, 31, 1, 8, STEEL[1])
    else:
        # 연잎 모양 받침 둘
        for ox in (2, 13):
            cv.grid(ox, 31, ["kwmmmmmdk", ".kwmmmdk.", "..kwmdk..", "..kwmdk..", ".kwmmmdk.", "kwmmmmmdk", "kwmmmmmdk", "kwmmmmmdk"],
                    {"k": INK, "w": IVORY[2], "m": IVORY[1], "d": IVORY[0]})
        if var == 2:
            # 난간 밑에 켜 둔 작은 등 하나
            cv.grid(10, 33, ["..f..", ".fFf.", "pwYwp", "rpwpr", ".rpr."], {"f": FIRE[2], "F": FIRE[4], "p": ROSE[2], "r": ROSE[1], "w": GLOW, "Y": FIRE[4]})
    if var == 1:
        cv.grid(4, 10, CUB, CUBC)
    for i, px in enumerate(((2, 9), (17, 21), (7, 12))[var]):
        cv.rect(px, 45, 3, 1, LEAF[2]).px(px + 1, 44, LEAF[3]).px(px + 2, 46, LEAF[1])
    up_, dn_ = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn_.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn_


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": court(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": lane(i) for i in range(4)} | {f"edge{i}": lane_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

def jewel(cv: Cv, cx: float, foot: float, s: float, ramp: Sequence[str] = STONE, seed: int = 5) -> None:
    """꼭대기의 연봉오리 구슬"""
    x, y = mesh(cv.w, cv.h)
    t = (foot - y) / (s * 2.4)
    half = s * np.where(t < 0.55, np.sqrt(np.clip(1 - ((t - 0.4) / 0.42) ** 2, 0, 1)), np.clip(1.05 - t, 0, 1) * 1.75)
    m = (t >= 0) & (t <= 1) & (np.abs(x - cx) <= half + 0.2)
    paint(cv, 3.8 - (x - cx) / s * 1.5 - (0.6 - t) * 1.2, ramp, m)


def bells(cv: Cv, spots_: Sequence[tuple[int, int]]) -> None:
    """처마 끝의 풍경"""
    for x, y in spots_:
        cv.px(x, y, BRASS[1]).rect(x - 1, y + 1, 3, 2, BRASS[2]).px(x - 1, y + 1, BRASS[3]).px(x, y + 3, BRASS[1])


def pagoda_body(cv: Cv, cx: float, foot: float, wide: float, floors: Sequence[tuple[float, float, float, float]], seed: int, ramp: Sequence[str] = STONE,
                line: str = INK, lit: bool = True) -> float:
    """아래에서 위로 쌓은 돌탑. floors는 (몸돌 높이, 몸돌 반폭, 지붕 높이, 지붕 반폭). 꼭대기의 y를 돌려준다"""
    y = foot
    for k, (hh, w) in enumerate(((wide * 0.18, wide), (wide * 0.30, wide * 0.80))):
        hh = max(4, round(hh))
        block(cv, cx, y - hh, y, w - 0.5, w, seed + k, lev=3.7 - 0.2 * k, ramp=ramp, line=line)
        block(cv, cx, y - hh, y - hh + max(1, round(hh * 0.25)), w + 0.5, w + 0.5, seed + 9 + k, lev=4.6, ramp=ramp, line=None)
        y -= hh
    for k, (bh, bw, rh, rw) in enumerate(floors):
        top = y - bh
        block(cv, cx, top, y, bw, bw + 0.4, seed + 20 + k, ramp=ramp, line=line, lip=False)
        # 모서리 기둥 돋을새김
        cor = cx + bw * 0.6
        for px, c in ((cx - bw + 1, 5), (cor - 2, 4)):
            cv.rect(round(px), round(top + 1), max(1, round(bw * 0.09)), round(bh - 1), ramp[c])
        if lit and k == 0 and bh > 8:
            # 감실에 켠 촛불
            nx, nw = (cx - bw + cor) / 2, max(3, round(bw * 0.42))
            cv.rect(round(nx - nw / 2) - 1, round(y - bh * 0.80) - 1, nw + 2, round(bh * 0.8), ramp[1])
            cv.rect(round(nx - nw / 2), round(y - bh * 0.80), nw, round(bh * 0.8) - 2, FIRE[2]).rect(round(nx - nw / 2) + 1, round(y - bh * 0.68), max(1, nw - 2), round(bh * 0.68) - 2, FIRE[3])
            cv.rect(round(nx) - (nw > 5), round(y - bh * 0.5), 1 + (nw > 5), round(bh * 0.5) - 2, FIRE[4])
        # 처마 밑의 층급받침
        for q in range(2):
            block(cv, cx, top - 2 + q, top - 1 + q, rw * 0.80 - q * rw * 0.12, rw * 0.80 - q * rw * 0.12, seed + 40 + k, lev=1.6 + q * 0.7, ramp=ramp, line=line if q == 0 else None, lip=False)
        roof(cv, cx, top - 2 - rh, top - 2, floors[k + 1][1] + 1 if k + 1 < len(floors) else rw * 0.26, rw, rh * 0.42, seed + 60 + k, ramp=ramp, line=line)
        y = top - 2 - rh + 1
    return y


def spire(cv: Cv, cx: float, foot: float, s: float, ramp: Sequence[str] = STONE, line: str = INK) -> None:
    """탑 꼭대기의 상륜. 쇠 심에 둥근 바퀴를 층층이 꿰었다"""
    block(cv, cx, foot - 3 * s, foot, 3.6 * s, 3.0 * s, 9501, ramp=ramp, line=line)
    y = foot - 3 * s
    cv.rect(round(cx), round(y - 8 * s), max(1, round(s)), round(8 * s), ramp[1])
    for k in range(3):
        hw = (2.8 - k * 0.6) * s
        block(cv, cx, y - (2 + k * 2.4) * s, y - (1 + k * 2.4) * s, hw, hw, 9510 + k, lev=4.2, ramp=ramp, line=line)
    one = like(cv)
    jewel(one, cx, y - 7.4 * s, 1.9 * s, [BRASS[0], BRASS[1], BRASS[2], BRASS[2], BRASS[3], FIRE[4]])
    over(cv, one, line)


def pagoda() -> Cv:
    """작은 삼층 돌탑. 감실에 촛불을 켰고 둘레에 작은 돌을 얹어 소원을 빌었다"""
    cv = Cv(56, 88)
    cx = 27
    y = pagoda_body(cv, cx, 82, 23, [(17, 14, 9, 25), (8, 11, 8, 20), (6, 8.5, 7, 15.5)], 9520)
    spire(cv, cx, y + 1, 0.85)
    bells(cv, [(4, 52), (50, 52), (9, 33), (45, 33)])
    moss(cv, 9530, [(12, 45, 6, 2.5), (39, 27, 5, 2.4), (45, 79, 7, 3.5), (10, 72, 5, 3)])
    # 발치에 쌓은 소원 돌과 작은 초
    for bx, by, rx, ry in ((7, 83.5, 5, 2.6), (7.5, 79, 3.4, 2.2), (7, 75.6, 2.2, 1.8), (48, 84, 4.6, 2.4), (48, 80.4, 3, 2)):
        ball(cv, bx, by, rx, ry, STONE, 0.5, round(bx * by))
    one = like(cv)
    one.rect(35, 79, 3, 6, IVORY[3]).rect(37, 79, 1, 6, PAPER[1])
    flame(one, 36, 78, 0, True)
    over(cv, one)
    return ink(cv)


def stonelamp(k: int) -> Cv:
    """석등. 화사석의 창으로 불빛이 샌다. 두 장은 불꽃의 기울기와 밝기가 다르다"""
    cv = Cv(38, 66)
    cx = 18
    x, y = mesh(38, 66)
    block(cv, cx, 57, 63, 13, 14, 9601)
    # 엎은 연꽃 받침, 기둥, 받든 연꽃 받침
    for y0, y1, w0, w1, sd in ((52, 57, 6, 12, 1), (37, 52, 3.6, 4.4, 2), (31, 37, 12, 5, 3)):
        block(cv, cx, y0, y1, w0, w1, 9610 + sd, side=0.22)
    # 연꽃잎의 골. 받침의 기울기를 따라 가운데로 모이고 옆선을 넘지 않는다
    for q in (-2, -1, 0, 1):
        cv.line([(cx + q * 5 + 2, 56), (cx + q * 3 + 1, 54)], IVORY[0]).line([(cx + q * 5 + 2, 32), (cx + q * 3 + 1, 35)], IVORY[0])
    cv.rect(13, 44, 11, 2, IVORY[0]).rect(13, 43, 8, 1, IVORY[3])
    # 화사석과 불 켠 창
    block(cv, cx, 18, 31, 9.4, 9.4, 9620, side=0.2)
    one = like(cv)
    one.rect(11, 19, 11, 12, FIRE[2]).rect(12, 20 - k, 9, 11 + k, FIRE[3]).rect(11, 19, 11, 1, FIRE[1])
    one.rect(24, 20, 3, 10, FIRE[1]).rect(24, 21, 2, 8, FIRE[2 + k])
    over(cv, one, HAIR[1])
    # 창 안의 불꽃. 테두리를 두르면 창살 무늬처럼 보여 밝은 덩어리로만 그린다
    cv.grid(13, 21, [["...W...", "..WW...", "..WwW..", ".WwwW..", ".WwwwW.", ".WwwwW.", ".WwwwW.", "..WwW..", "...d..."],
                     ["....W..", "...WW..", "..WwW..", "..WwwW.", ".WwwwW.", ".WwwwW.", ".WwwwW.", "..WwW..", "...d..."]][k], {"W": FIRE[4], "w": "#ffffff", "d": FOX[0]})
    # 지붕돌과 보주
    roof(cv, cx, 8, 18, 5, 16.5, 3.4, 9630, even=True)
    # 처마 밑에 어린 불빛
    cv.rect(10, 17, 13, 1, FOX[2 + k])
    block(cv, cx, 5, 8, 3, 4, 9640)
    jewel(cv, cx, 5, 2.2, [STEEL[1], IVORY[0], IVORY[1], IVORY[2], IVORY[3], IVORY[3]])
    moss(cv, 9650, [(9, 14, 5, 2.4), (27, 60, 6, 3), (7, 54, 3, 2)])
    out = ink(cv)
    # 흩어지는 불티
    for px, py in ((2, 25), (34, 22), (4, 33)) if k == 0 else ((3, 22), (33, 27), (1, 30)):
        out.px(px, py, FIRE[3])
    return out


def lotus(k: int) -> Cv:
    """바닥에 놓인 연등. 벌어진 종이 꽃잎 속에 촛불이 탄다. 몹(연등아기)이 분홍이라 노란 종이로 가른다"""
    cv = Cv(42, 38)
    x, y = mesh(42, 38)
    cx, foot = 20, 32
    # 물결진 연잎 받침
    q = np.hypot((x - cx) / 18.5, (y - foot) / 4.6) + np.sin(np.arctan2(y - foot, (x - cx) / 4) * 7) * 0.06
    paint(cv, 2.2 - (x - cx) / 14 - (y - foot) / 3, [HEAL[0], LEAF[2], HEAL[1], LEAF[4]], q <= 1)
    paper = [FOX[1], BRASS[2], BRASS[3], FIRE[4], IVORY[3]]
    back = like(cv)
    for deg, ln, wd in ((-58, 18, 3.6), (58, 18, 3.6), (-33, 20, 4.0), (33, 20, 4.0)):
        petal(back, cx + math.sin(math.radians(deg)) * 4, foot - 2, deg, ln, wd, paper, -0.3 + 0.3 * (k == 1))
    over(cv, back)
    # 꽃 속에 고인 불빛
    d = np.hypot((x - cx) / 8.8, (y - foot + 8) / 8.0)
    paint(cv, (1 - d) * 3.2 + 0.3 * (k == 1), [FIRE[2], FIRE[3], FIRE[4]], (d < 1) & (y < foot), FOX[1])
    one = like(cv)
    one.rect(cx - 1, foot - 12, 3, 12, IVORY[3]).rect(cx + 1, foot - 12, 1, 12, PAPER[1])
    over(cv, one, FOX[1])
    one = like(cv)
    one.grid(cx - 3, foot - 23, [["...f...", "..ff...", "..fFf..", ".fFFf..", ".fFWFf.", "fFWWFf.", "fFWWWFf", "fFWWWFf", ".fFWFf.", "..fff.."],
                                 ["....f..", "...ff..", "..fFf..", "..fFFf.", ".fFWFf.", ".fFWWFf", "fFWWWFf", "fFWWWFf", ".fFWFf.", "..fff.."],
                                 [".......", "...f...", "...ff..", "..fFf..", ".fFFFf.", ".fFWFf.", "fFWWWFf", "fFWWWFf", ".fFWFf.", "..fff.."]][k], {"f": FIRE[2], "F": FIRE[3], "W": "#ffffff"})
    over(cv, one, LACQ[1])
    # 앞쪽 꽃잎. 낮게 벌어져 속불이 보인다
    front = like(cv)
    for deg, ln, wd in ((-78, 17, 3.2), (78, 17, 3.2), (-50, 15, 4.0), (50, 15, 4.0), (-19, 11.5, 4.4), (19, 11.5, 4.4)):
        petal(front, cx + math.sin(math.radians(deg)) * 3.6, foot + 1, deg, ln, wd, paper, 0.8)
    over(cv, front)
    return ink(cv)


TAGS = [(IVORY[1], IVORY[3], "#ffffff"), (ROSE[1], ROSE[2], GLOW), (BRASS[1], BRASS[3], FIRE[4]), (HEAL[1], HEAL[2], HEAL[3]), (BLUE[2], BLUE[4], FOXF[3])]


def tag(cv: Cv, x: int, y: int, k: int, tilt: int, ln: int = 9, line: str = INK) -> None:
    """소원을 적어 매단 종이. 글자 대신 접은 금만 있다"""
    lo, md, hi = TAGS[k % 5]
    one = like(cv)
    one.px(x, y, PAPER[0])
    for j in range(ln):
        dx = round(tilt * j / ln)
        one.rect(x - 2 + dx, y + 1 + j, 5, 1, md).px(x - 2 + dx, y + 1 + j, hi).px(x + 2 + dx, y + 1 + j, lo)
    mid = y + 1 + ln // 2
    one.rect(x - 1 + round(tilt / 2), mid, 3, 1, lo).px(x + round(tilt / 4), y + 1, RED[2])
    over(cv, one, line)


def tassel(cv: Cv, x: int, y: int, line: str = INK) -> None:
    """금줄에 끼운 솔가지"""
    one = like(cv)
    for dx, ln in ((-2, 5), (-1, 7), (0, 8), (1, 7), (2, 5)):
        for j in range(ln):
            one.px(x + dx + round(dx * j * 0.18), y + j, LEAF[3] if (j + dx) % 3 else HEAL[1])
    over(cv, one, line)


def rope() -> Cv:
    """소원 종이를 매단 금줄. 해태가 줄을 세우려고 쳤다"""
    cv = Cv(60, 40)
    for px in (7, 52):
        block(cv, px, 32, 37, 5.4, 6, 9701 + px)
        block(cv, px, 9, 32, 2.8, 3.2, 9705 + px, side=0.25)
        jewel(cv, px, 9, 3.0)
        cv.rect(px - 3, 12, 6, 1, IVORY[0])
    pts = [(8 + i, 15 + 26 * (i / 43) * (1 - i / 43) * 1.05) for i in range(0, 44, 3)] + [(51, 15)]
    for i, (x, k, tilt, ln) in enumerate(((14, 0, -1, 10), (22, 1, 1, 9), (30, 2, 0, 11), (38, 4, -1, 9), (46, 3, 1, 10))):
        t = (x - 8) / 43
        tag(cv, x, round(17 + 27 * t * (1 - t)), k, tilt, ln)
    braid(cv, pts, 1.9, ramp=STRAW, twist=5)
    for px in (7, 52):
        one = like(cv)
        one.rect(px - 4, 13, 8, 4, PAPER[1]).rect(px - 4, 13, 8, 1, PAPER[3]).rect(px - 4, 16, 8, 1, PAPER[0]).rect(px - 1, 17, 2, 5, PAPER[1])
        over(cv, one)
    return ink(cv)


def basin() -> Cv:
    """물 담긴 돌확. 연꽃 한 송이와 작은 촛불을 띄웠다"""
    cv = Cv(48, 36)
    x, y = mesh(48, 36)
    cx = 23
    # 넓은 돌 그릇. 옆면이 아래로 좁아진다
    t = np.clip((y - 13) / 19, 0, 1)
    half = 21 * np.sqrt(np.clip(1 - (t * 0.80) ** 2.6, 0, 1))
    lev = 4.1 - (x - cx) / 21 * 1.6 - t * 1.9 + hewn(x, y, 9801) * 0.7
    paint(cv, lev, STONE, (y >= 13) & (y <= 32) & (np.abs(x - cx) <= half))
    block(cv, cx, 31, 33, 13, 14, 9802, lev=2.8)
    # 옆면에 새긴 연꽃잎 다섯 장. 끝이 뾰족하고 왼쪽 가장자리가 빛을 받는다
    for px in (11, 17, 23, 29, 35):
        q = (px - cx) / 21
        yt = 22 - round(abs(q) * 3)
        lo, hi = (STEEL[1], IVORY[3]) if q < 0.2 else (NIGHT[2], IVORY[2])
        cv.grid(px - 3, yt, ["...k...", "..khk..", ".khhmk.", "khhmmmk", "khmmmmk", "khmmmmk", ".k.m.k."], {"k": lo, "h": hi, "m": IVORY[2] if q < 0.2 else IVORY[1]})
    rim_ = np.hypot((x - cx) / 21.4, (y - 12) / 7.4)
    paint(cv, 4.6 - (x - cx) / 21 * 0.9 + (y - 12) / 7 * 0.5 + hewn(x, y, 9803) * 0.4, STONE, rim_ <= 1)
    pool = np.hypot((x - cx) / 17.6, (y - 12) / 5.2)
    ripple = fbm(x, y, 7, 1.3, 9804, 2)
    lay(cv, np.where(pool > 0.90, 0, np.clip(np.floor(1.0 + (ripple - 0.5) * 3.6 + (y > 13) * 0.8), 0, 3)), [BLUE[1], BLUE[2], FOXF[1], FOXF[2]], pool <= 1)
    cv.rect(10, 11, 5, 1, FOXF[2]).rect(29, 15, 5, 1, FOXF[3]).rect(17, 16, 3, 1, FIRE[3])
    # 띄운 꽃과 잎
    one = like(cv)
    one.oval(27, 10, 10, 4, HEAL[1]).rect(28, 10, 5, 1, HEAL[2]).px(32, 13, HEAL[0])
    over(cv, one, BLUE[1])
    one = like(cv)
    for deg, ln in ((-66, 8), (66, 8), (-34, 9), (34, 9), (0, 9)):
        petal(one, 19 + deg / 40, 13, deg, ln, 2.2, PINK, 0.6)
    one.rect(18, 10, 3, 2, FIRE[3]).px(19, 10, FIRE[4])
    over(cv, one)
    moss(cv, 9805, [(38, 25, 5, 4), (8, 21, 4, 3)])
    return ink(cv)


def stool() -> Cv:
    """탑을 돌려고 벗어 놓은 짚신 한 켤레와 방석"""
    cv = Cv(54, 28)
    x, y = mesh(54, 28)
    # 도톰하게 부푼 방석. 가운데 단추에서 골이 퍼지고 가장자리가 올록볼록하다
    cx = 37
    for k, (cy, ry) in enumerate(((16.5, 8.2), (12, 8.6))):
        nx, ny = (x - cx) / 14.6, (y - cy) / ry
        d, ang = np.hypot(nx, ny), np.arctan2(ny, nx)
        puff = np.abs(np.cos(ang * 5))
        lev = (3.0 if k else 1.6) - nx * 1.0 - ny * 0.9 + (puff - 0.75) * 1.8 * np.clip(d * 1.5, 0, 1) - np.exp(-(d / 0.24) ** 2) * 1.5 - (d > 0.86) * 0.8 * k
        paint(cv, lev, [PURPLE[0], PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]], d < 0.93 + 0.07 * puff)
    cv.rect(cx - 1, 11, 3, 3, BRASS[2]).rect(cx - 1, 11, 2, 1, BRASS[3]).rect(cx - 1, 14, 3, 1, PURPLE[0])
    # 나란히 벗어 놓은 짚신. 코에 붉은 실을 넣었다
    for ox, oy in ((2, 9), (12, 11)):
        one = like(cv)
        one.grid(ox, oy, [
            "..sssss..",
            ".shhhhhb.",
            ".hdddddb.",
            "shdooodsb",
            "shdooodsb",
            "sddooodsb",
            "sddooodsb",
            "shsdodsab",
            "srssdssrb",
            "sshrsrhab",
            "shshrhsab",
            ".shshsab.",
            "..saaab..",
        ], {"s": PAPER[1], "h": PAPER[3], "a": PAPER[0], "b": DIRT[2], "d": DIRT[1], "o": DIRT[0], "r": RED[2]})
        over(cv, one)
    return ink(cv)


def curl(cv: Cv, x: float, y: float, r: float, ramp: Sequence[str], seed: int) -> None:
    """갈기의 소용돌이 하나"""
    ball(cv, x, y, r, r, ramp, 0.3, seed, 0.3)
    a0 = seed * 1.7
    for q in range(round(r * 5)):
        a = a0 + q * 0.75
        rad = r * 0.62 * (1 - q / (r * 5.5))
        cv.px(round(x + math.cos(a) * rad), round(y + math.sin(a) * rad), ramp[1])


FACES = [
    # 눈을 질끈 감고 이를 악물었다
    [".bbb...........bbb.", "bbbbbb.......bbbbbb", "...bbbb.....bbbb...", ".kk.............kk.", "...kkk.......kkk...", ".kk...hnnnnnd...kk.", ".....hnnnnnnnd.....",
     "......nk.n.kn......", "..kkkkkkkkkkkkkkk..", "..ktttktttktttktk..", "..ktttktttktttktk..", "..kkkkkkkkkkkkkkk.."],
    # 눈을 부릅뜨고 버틴다
    [".bbb...........bbb.", "bbbbbb.......bbbbbb", ".wwbbbb.....bbbbww.", ".wwwwww.....wwwwww.", ".wwwkkw.....wkkwww.", "..wwkkhnnnnndkkww..", ".....hnnnnnnnd.....",
     "......nk.n.kn......", ".kktkkkkkkkkkkktkk.", ".ktttktttktttkttk..", "..kkkkrrRRRrkkkk...", "......kkkkkk......."],
    # 콧노래를 부르며 눈을 감았다
    ["...................", "..bbbb.......bbbb..", ".bbbbbb.....bbbbbb.", "...................", "..kkkk.......kkkk..", ".k....k.....k....k.", "......hnnnnnd......",
     ".....hnnnnnnnd.....", ".pp...nk.n.kn...pp.", ".pp.k....k....k.pp.", ".....kkkk.kkkk.....", "..................."],
    # 혀를 빼물었다
    ["bbbb...........bbbb", ".bbbbb.......bbbbb.", "..wwww.......wwww..", ".wwwwww.....wwwwww.", ".wwkkww.....wwkkww.", "..wwwwhnnnnndwwww..", ".....hnnnnnnnd.....",
     "......nk.n.kn......", "..kkkkkkkkkkkkkkk..", "..ktkrrrrrrrrrktk..", "...kkrrRRRRrrrkk...", ".....krrRRrrrk....."],
]


def lion(mood: int, seed: int, ramp: Sequence[str] = STONE) -> Cv:
    """머리로 탑을 인 돌사자. 정면을 보고 앉았다. 40x58, 머리 꼭대기는 y=5"""
    cv = Cv(40, 58)
    cx = 19.5
    for w in (-1, 1):
        ball(cv, cx + w * 11, 46, 8, 9.5, ramp, -0.5 - w * 0.3, seed + w + 2)
    ball(cv, cx, 38, 11.5, 15, ramp, -0.2, seed + 5)
    for w in (-1, 1):
        one = like(cv)
        tube(one, [(cx + w * 7, 32, 4.4), (cx + w * 7.6, 50, 4.0)], list(ramp[1:]), seed + 7 + w, 0.5)
        over(cv, one)
        ball(cv, cx + w * 8, 53, 5.6, 3.4, ramp, 0.5, seed + 9 + w)
        for q in (-2, 1):
            cv.rect(round(cx + w * 8 + q), 53, 1, 3, ramp[1])
    # 가슴의 방울과 붉은 끈
    one = like(cv)
    one.poly([(9, 30), (30, 30), (25, 35), (14, 35)], RED[2]).rect(10, 30, 9, 1, RED[3])
    over(cv, one)
    one = like(cv)
    one.oval(16, 33, 7, 7, BRASS[2]).rect(17, 34, 2, 2, BRASS[3]).rect(17, 37, 5, 1, BRASS[0]).px(19, 38, BRASS[0])
    over(cv, one)
    # 소용돌이 갈기가 머리를 두른다
    for q, deg in enumerate((200, -20, 170, 10, 148, 32, 226, -46, 252, -72)):
        a = math.radians(deg)
        curl(cv, cx + math.cos(a) * 14, 20 + math.sin(a) * 11.5, 4.4, ramp, seed + 20 + q)
    ball(cv, cx, 20, 11.8, 11.4, ramp, 0.1, seed + 40, power=2.6)
    cv.grid(10, 12, FACES[mood % 4], {"b": ramp[1], "k": INK, "w": "#ffffff", "n": ramp[2], "h": ramp[5], "d": ramp[1], "t": IVORY[3], "r": RED[2], "R": RED[3], "p": ROSE[2]})
    if mood % 4 == 0:
        # 식은땀
        cv.grid(31, 8, [".w.", "wbw", ".b."], {"w": FOXF[3], "b": BLUE[3]})
    # 머리에 얹은 똬리
    one = like(cv)
    one.oval(10, 4, 20, 7, PAPER[1]).rect(12, 5, 14, 1, PAPER[3])
    for px in range(12, 29, 4):
        one.line([(px, 9), (px + 2, 5)], PAPER[0])
    over(cv, one)
    return cv


def seat() -> Cv:
    """네 마리 돌사자가 인 큰 석탑의 아랫단. 왕이 가운데를 가리므로 볼 것은 양옆과 머리 위에 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    mid = (w - 1) / 2
    # 바닥돌 두 단
    block(cv, mid, 131, 141, 76, 77, 9901, side=0.06, lev=3.4)
    block(cv, mid, 120, 131, 70, 71, 9902, side=0.06, lev=3.8)
    for px in range(16, 143, 14):
        cv.grid(px - 4, 123, [".kkk.kkk.", "k...k...k", "k.......k", ".k.....k.", "..kkkkk.."], {"k": IVORY[0]})
        cv.rect(px + 7, 121, 1, 10, STEEL[1])
    # 사자 사이의 어둠. 안쪽 등불이 붉게 번진다
    lay(cv, x * 0, [BLUE[0]], (np.abs(x - mid) < 60) & (y >= 62) & (y < 120))
    glow = 1 - np.hypot((x - mid) / 40, (y - 92) / 34) + (fbm(x, y, 6, 5, 9906, 2) - 0.5) * 0.3
    lay(cv, clean(np.floor(np.clip(glow, 0, 1) * 3.6), 2), [BLUE[0], PURPLE[0], PURPLE[1], ROSE[0]], (np.abs(x - mid) < 60) & (y >= 64) & (y < 120))
    cv.rect(79, 66, 1, 9, PAPER[0])
    over(cv, like(cv).paste(lantern(8, 1, 3, 11), 69, 74))
    # 안쪽 두 마리는 한 걸음 뒤에 서서 그늘졌다
    for px, mood in ((52, 1), (106, 3)):
        over(cv, like(cv).paste(lion(mood, 9920 + px, DUSK), round(px - 20), 62))
    for px, mood in ((22, 0), (136, 2)):
        over(cv, like(cv).paste(lion(mood, 9930 + px), round(px - 20), 64))
    # 사자들이 인 갑석. 아랫면에 받든 연꽃잎을 새겼다
    block(cv, mid, 58, 68, 74, 66, 9903, side=0.07, lev=3.0)
    for i, px in enumerate(range(14, 146, 10)):
        cv.line([(px - 4, 60), (px - 3, 65), (px, 67), (px + 3, 65), (px + 4, 60)], STEEL[1]).rect(px - 2, 60, 3, 3, IVORY[2] if px < 130 else IVORY[1])
    block(cv, mid, 50, 58, 76, 76, 9904, side=0.06, lev=4.0)
    # 일층 몸돌. 가운데 감실에 촛불을 밝혔다
    block(cv, mid, 24, 50, 46, 47, 9905, side=0.12, lev=3.7, lip=False)
    for px in (35, 111):
        cv.rect(px, 26, 5, 24, IVORY[2]).rect(px, 26, 1, 24, IVORY[3]).rect(px + 5, 26, 1, 24, IVORY[0])
    for px in (54, 94):
        # 돋을새김한 연꽃
        one = like(cv)
        for deg in (-60, 60, -30, 30, 0):
            petal(one, px + 0.5, 44, deg, 13, 3.0, [IVORY[0], IVORY[1], IVORY[2], IVORY[3], IVORY[3]], 0.3)
        one.rect(px - 7, 44, 16, 2, IVORY[1])
        over(cv, one, IVORY[0])
    one = like(cv)
    one.rect(66, 28, 18, 22, FIRE[1]).rect(67, 29, 16, 21, FIRE[2]).oval(68, 30, 14, 24, FIRE[3])
    one.rect(66, 28, 1, 1, None).rect(83, 28, 1, 1, None).rect(66, 50, 18, 5, None)
    over(cv, one)
    for px, hh, k in ((70, 9, 0), (75, 13, 1), (80, 8, 2)):
        cv.rect(px - 1, 50 - hh, 3, hh, IVORY[3]).rect(px + 1, 50 - hh, 1, hh, PAPER[1])
        flame(cv, px, 49 - hh, k, k != 1)
    # 층급받침과 지붕돌
    for q, hw in enumerate((62, 56, 50)):
        block(cv, mid, 21 + q, 22 + q, hw, hw, 9907 + q, side=0.1, lev=1.8 + q * 0.6, lip=False, line=INK if q == 0 else None)
    roof(cv, mid, 5, 22, 28, 72, 9, 9910, side=0.10, lev=3.6)
    block(cv, mid, 1, 5, 24, 25, 9911, side=0.12, lev=4.2)
    moss(cv, 9912, [(30, 14, 12, 4), (112, 9, 14, 3.6), (18, 55, 10, 3), (139, 134, 12, 4), (10, 137, 8, 4), (142, 54, 9, 3)])
    # 갑석을 두른 금줄. 흰 종이와 솔가지가 번갈아 달렸다
    ends = [(4, 53), (52, 53), (105, 53), (153, 53)]
    for (ax, ay), (bx, by) in zip(ends, ends[1:]):
        n = bx - ax
        at = lambda i: ay + 26 * (i / n) * (1 - i / n)
        for j, i in enumerate((round(n * 0.18), round(n * 0.42), round(n * 0.62), round(n * 0.84))):
            if j % 2:
                tassel(cv, ax + i, round(at(i)) + 1)
            else:
                tag(cv, ax + i, round(at(i)) + 1, 0 if j else 1, (-1) ** j, 9)
        braid(cv, [(ax + i, at(i)) for i in range(0, n + 1, 4)] + [(bx, by)], 2.0, ramp=STRAW, twist=5)
    # 처마 끝의 큰 연등
    for px, hue in ((11, 0), (146, 3)):
        cv.rect(px, 15, 1, 6, PAPER[0])
        over(cv, like(cv).paste(lantern(9, hue, px, 9), px - 11, 19))
    # 발치에 줄 맞춰 놓은 작은 연등
    for i, px in enumerate((8, 26, 44, 113, 131, 149)):
        over(cv, like(cv).paste(lotus_small(HUES[(i + 1) % 4]), px - 8, 129))
    return ink(cv)


def lotus_small(ramp: Sequence[str]) -> Cv:
    """작은 바닥 연등. 테두리 자리까지 17x15"""
    cv = Cv(17, 15)
    for deg, ln in ((-40, 9), (40, 9), (0, 9)):
        petal(cv, 8 + deg / 30, 12, deg, ln, 2.2, ramp, 0.0)
    cv.oval(5, 5, 7, 6, FIRE[3]).oval(6, 6, 5, 5, FIRE[4])
    for deg, ln in ((-76, 7), (76, 7), (-34, 7), (34, 7), (0, 5)):
        petal(cv, 8 + deg / 36, 12, deg, ln, 2.0, ramp, 0.9)
    cv.rect(5, 12, 7, 1, HEAL[1])
    return cv


def props() -> dict[str, Cv]:
    out = {"pagoda": pagoda(), "rope": rope(), "basin": basin(), "stool": stool(), "seat": seat()}
    out |= {f"stonelamp{i}": stonelamp(i) for i in range(2)} | {f"lotus{i}": lotus(i) for i in range(3)}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

MID = 240
# 탑돌이 길의 바깥 둘레와 안쪽 둘레 (가운데 x, y, 반지름). 뒤쪽은 탑 뒤로 돌아가고, 멀수록 폭이 좁다
RING = (240, 151, 212, 41)
INNER = (240, 148, 166, 31)


def sky(cv: Cv) -> None:
    """등불이 번진 쪽빛 밤하늘"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 70, 9, 10001, 3) - 0.5
    halo = 1 - np.hypot((x - MID) / 250, (y - 84) / 92)
    lev = np.clip(halo, 0, 1) * 6.2 + n * 1.4
    lay(cv, clean(np.where(y < 4, 0, np.clip(np.floor(lev), 0, 4)), 3), [BLUE[0], BLUE[1], VOID[2], PURPLE[1], PURPLE[2]])
    r = rng(10002)
    for _ in range(60):
        cv.px(int(r.integers(0, BW)), int(r.integers(5, 66)), [BLUE[3], BLUE[4], IVORY[2]][int(r.integers(3))])


def hills(cv: Cv) -> None:
    x, y = mesh(BW, BH)
    for base, amp, c, hi, seed in ((66, 12, VOID[2], BLUE[2], 10011), (78, 9, BLUE[0], BLUE[1], 10012)):
        top = np.round(base - amp * np.sin(x * 0.021 + seed) - 5 * np.sin(x * 0.057 + seed) + (fbm(x, x * 0, 6, 9, seed, 2) - 0.5) * 5)
        lay(cv, np.where(y - top < 1, 1, 0), [c, hi], (y >= top) & (y < 130))


def hall(cv: Cv, cx: float, foot: float, half: float, bays: int, seed: int) -> None:
    """먼 법당. 기와지붕 아래 창호마다 불을 켰다"""
    x, y = mesh(BW, BH)
    wall = half * 0.40
    top = foot - wall
    body = half * 0.80
    # 붉은 벽과 창호
    paint(cv, x * 0, [LACQ[0]], (np.abs(x - cx) <= body) & (y >= top) & (y <= foot), BLUE[0])
    step = body * 2 / bays
    for b in range(bays):
        x0 = cx - body + b * step
        px0, pw = round(x0 + step * 0.20), max(3, round(step * 0.66))
        y0, ph = round(top + wall * 0.22), max(4, round(wall * 0.66))
        cv.rect(px0, y0, pw, ph, FOX[2]).rect(px0 + 1, y0 + 1, pw - 2, ph - 2, FIRE[3])
        for i in range(px0 + 2, px0 + pw - 1, 3):
            cv.rect(i, y0, 1, ph, LACQ[2])
        cv.rect(px0, y0 + ph // 2, pw, 1, LACQ[2])
        cv.rect(round(x0), round(top), max(1, round(step * 0.11)), round(wall) + 1, LACQ[3])
    cv.rect(round(cx - body), round(top), round(body * 2), 2, TEAL[1])
    for i in range(round(cx - body) + 1, round(cx + body), 5):
        cv.rect(i, round(top), 2, 1, BRASS[2])
    # 지붕
    u = (x - cx) / half
    lift = half * 0.13 * np.clip(np.abs(u), 0, 1.0) ** 3
    rt = foot - wall - half * 0.42
    t = np.clip((y + lift - rt) / (top + 2 - rt), 0, 1)
    wide = half * (0.60 + 0.40 * t**1.6)
    m = (y >= rt - lift * 0.4) & (y + lift <= top + 2) & (np.abs(x - cx) <= wide)
    rib = np.floor((x - cx) / (0.7 + 0.3 * t) / 3) % 2
    lev = 1.2 + rib * 0.9 - t * 0.6 + (y - rt < 2) * 1.6 + (t > 0.9) * 1.0
    paint(cv, lev, [BLUE[0], NIGHT[2], NIGHT[3], STEEL[2]], m, BLUE[0])


def rail(cv: Cv, y0: int, gap: tuple[int, int]) -> None:
    """마당 끝의 낮은 돌난간"""
    x, y = mesh(BW, BH)
    keep = (x < gap[0]) | (x > gap[1])
    near = 1 - np.clip(np.abs(x - MID) / 240, 0, 1)
    lay(cv, x * 0, [BLUE[0]], keep & (y >= y0) & (y < y0 + 13))
    lay(cv, np.clip(np.floor(3.0 + near * 1.4 - (y - y0) * 0.7), 0, 4), DUSK[1:], keep & (y >= y0) & (y < y0 + 4))
    lay(cv, np.clip(np.floor(3.0 + near * 1.2 - (y - y0 - 9) * 0.7), 0, 4), DUSK[1:], keep & (y >= y0 + 9) & (y < y0 + 13))
    for px in range(-4, BW + 12, 22):
        if gap[0] - 4 < px < gap[1] + 4:
            continue
        cv.rect(px - 3, y0 - 1, 7, 14, BLUE[0]).rect(px - 2, y0 - 2, 5, 15, DUSK[3]).rect(px - 2, y0 - 2, 2, 15, DUSK[4]).rect(px + 2, y0 - 2, 1, 15, DUSK[2])
        cv.grid(px - 3, y0 - 9, ["...k...", "..kwk..", ".kwwmk.", "kwwmmdk", "kwmmmdk", ".kmddk.", "kkkkkkk"], {"k": BLUE[0], "w": IVORY[2], "m": IVORY[1], "d": NIGHT[3]})
        cv.rect(px + 9, y0 + 4, 5, 5, DUSK[2]).rect(px + 9, y0 + 4, 2, 5, DUSK[3])


# 하늘을 덮은 연등의 줄 (꼭지 y, 반지름, 사이). 뒤에서 앞으로
ROWS = [(65, 1, 6), (60, 2, 9.5), (53, 3, 14), (44, 4, 20), (33, 6, 28), (19, 9, 40), (2, 13, 56)]
SAGS = [NIGHT[3], NIGHT[4], PAPER[0], PAPER[0], PAPER[0], PAPER[1]]


def canopy(cv: Cv, first: int, last: int) -> None:
    """줄지어 매단 연등. 세로줄은 모두 탑 너머의 한 점으로 모인다"""
    for k in range(first, last):
        y0, rad, gap = ROWS[k]
        n = math.ceil(BW / 2 / gap) + 1
        # 줄은 등과 등 사이에서 살짝 처진다
        if k:
            for i in range(BW):
                s = ((i - MID) / gap + 0.5) % 1
                cv.px(i, round(y0 + 1 + math.sin(s * math.pi) * gap * 0.07), SAGS[k - 1])
        for c in range(-n, n):
            lx = MID + (c + 0.5) * gap
            hue = (c if c >= 0 else -c - 1) % 4
            # 앞줄의 등은 탑을 가리지 않게 가운데를 비운다
            if not rad <= lx <= BW - rad or rad > 6 and abs(lx - MID) < 36:
                continue
            if rad == 1:
                cv.rect(round(lx) - 1, y0, 2, 2, HUES[hue][2]).px(round(lx) - 1, y0, HUES[hue][3])
                continue
            one = lantern(rad, hue, c + 50, [0, 1, 2, 3, 5, 9, 14][k])
            edged = Cv(one.w + 2, one.h + 2).paste(one, 1, 1).outline(BLUE[0] if rad < 8 else INK)
            paste_in(cv, edged, round(lx) - rad - 3, y0 + 2 + (c * 7 % 3 if rad > 4 else 0))


def trail(a: float, side: float) -> Pt:
    """탑돌이 길 위의 한 점. a는 각도(0이 오른쪽, 아래로 돈다), side는 안쪽 0에서 바깥쪽 1"""
    (x0, y0, rx0, ry0), (x1, y1, rx1, ry1) = INNER, RING
    return (x0 + (x1 - x0) * side + (rx0 + (rx1 - rx0) * side) * math.cos(a), y0 + (y1 - y0) * side + (ry0 + (ry1 - ry0) * side) * math.sin(a))


def ground(cv: Cv) -> None:
    """박석 마당. 탑을 도는 길만 등불에 따뜻하게 물들었다"""
    x, y = mesh(BW, BH)
    u, v, _ = ground_uv()
    outer, inner = (np.hypot((x - cx) / rx, (y - cy) / ry) for cx, cy, rx, ry in (RING, INNER))
    warm = np.zeros(x.shape)
    for fx, fy, a, b in ((MID, 112, 190, 26), (70, 132, 60, 24), (410, 132, 60, 24), (36, 214, 60, 26), (444, 214, 60, 26)):
        warm = np.maximum(warm, 1 - np.hypot((x - fx) / a, (y - fy) / b))
    warm = np.clip(warm, 0, 1)
    dark = np.clip((np.abs(x - MID) - 150) / 110, 0, 1) * 0.9 + np.clip((y - 206) / 40, 0, 1) * 0.7
    n = fbm(u, v, 30, 5, 10101, 3) - 0.5
    # 켜와 돌
    size = 9.0
    row = np.floor(v / size + (fbm(u, v * 0, 40, 9, 10102, 2) - 0.5) * 0.35).astype(int)
    r = rng(10103)
    off, wid = r.random(64) * 40, r.uniform(19, 26, 64)
    col = np.floor((u + off[row % 64]) / wid[row % 64]).astype(int)
    tone = r.random((64, 64))[row % 64, col % 64] - 0.5
    lev = 2.45 + tone * 0.7 + n * 0.9 + warm * 0.8 - dark * 1.3
    # 등불이 닿지 않는 자리의 누런 돌은 흙 얼룩으로 보인다
    lev = np.where(warm > 0, lev, np.minimum(lev, 2.9))
    lay(cv, clean(np.clip(np.floor(lev), 0, 3), 2), [NIGHT[3], NIGHT[4], STEEL[2], IVORY[1]], y >= 104)
    track = (outer < 1) & (inner > 1) & (y >= 104)
    lev = 1.7 + tone * 0.8 + n * 1.5 + warm * 0.9 - dark * 0.7
    lay(cv, clean(np.clip(np.floor(lev), 0, 3), 2), [ROCK[4], ROCK[5], ROCK[5], IVORY[2]], track)
    seam = (row != np.roll(row, 1, 0)) | ((col != np.roll(col, 1, 1)) & (row == np.roll(row, 1, 1)))
    keep = fbm(x, y, 9, 5, 10104, 2) > np.where(y < 128, 0.62, 0.44)
    seam &= keep & (y > 112)
    lay(cv, np.where(track, 2, np.where(dark > 0.75, 0, 1)), [NIGHT[3], NIGHT[4], ROCK[4]], seam)
    # 길의 안팎을 두른 얇은 장대석
    for d, (cx, cy, rx, ry) in ((outer, RING), (inner, INNER)):
        reach = np.hypot((x - cx) / rx * ry, y - cy) / np.maximum(d, 0.1)
        lay(cv, np.where(y > cy + ry * 0.5, 1, 0), [IVORY[1], IVORY[2]], (np.abs(d - 1) * reach < 0.8) & (y >= 106))
    # 같은 쪽으로 도는 발자국
    for i, a in enumerate(np.linspace(-0.04 * math.pi, 1.04 * math.pi, 38)):
        px, py = trail(a, 0.30 if i % 2 else 0.66)
        paw(cv, round(px) - 2, round(py) - 2, ROCK[4])


CROWD = {
    "rabbit": ["..bb.bb...", "..bB.bB...", "..bb.bb...", "..bbbbb...", ".bbbebbe..", ".bbbbbbb..", "..rrrrr...", ".rrRrrbbb.", ".rrRrrr...", ".rrrrrr...", ".rrrrrr...", "..bb.bb..."],
    "mouse": [".bb..bb...", "bBBbbBBb..", ".bbbbbb...", ".bbebbeb..", ".bbbbbbbn.", "..rrrrr...", ".rrRrrbbb.", ".rrRrrr...", ".rrrrrr...", "..bb.bb..."],
    "frog": [".ww..ww...", ".wewwew...", "bbbbbbbb..", "bbbbbbbbb.", ".bnnnnnb..", ".rrrrrr...", "rrRrrrbbb.", "rrRrrrr...", "rrrrrrr...", ".bb..bb..."],
    "cat": [".b....b...", ".bb..bb...", ".bbbbbb...", ".bebbeb...", ".bbbnbbb..", "..bbbb....", ".rrrrr....", ".rrRrrbbb.", ".rrRrrr...", ".rrrrrr...", ".rrrrrr...", "..bb.bb..."],
    "bird": ["..bbb.....", ".bbbbb....", ".bbbebb...", ".bbbbbnnn.", "..bbbbn...", ".rrrrr....", "rrRrrrbbb.", "rrRrrr....", "rrrrrr....", ".rrrr.....", "..n.n....."],
    "turtle": ["...bbb....", "..bbbbb...", "..bebbe...", "..bbbbb...", "sssbbb....", "sSssrrr...", "sSsSrrbbb.", "ssSsrrr...", "ssssrrr...", ".bb..bb..."],
}
PELT = {"rabbit": (IVORY[2], IVORY[3]), "mouse": (HAIR[3], ROSE[2]), "frog": (GRASS[5], LEAF[4]), "cat": (FOX[2], FOX[3]), "bird": (STEEL[2], STEEL[3]), "turtle": (LEAF[3], LEAF[4])}
ROBE = [(RED[1], RED[2]), (BLUE[2], BLUE[3]), (TEAL[1], TEAL[2]), (PURPLE[2], PURPLE[3]), (BRASS[1], BRASS[2]), (ROSE[1], ROSE[2])]
KINDS = ["rabbit", "mouse", "turtle", "cat", "frog", "bird"]


def pilgrim(k: int, way: int) -> Cv:
    """촛불을 들고 줄을 선 작은 이웃. way는 걷는 쪽(1 오른쪽)"""
    kind = KINDS[k % 6]
    rows = CROWD[kind]
    lo, hi = PELT[kind]
    rlo, rhi = ROBE[(k * 5 + k // 6) % 6]
    cv = Cv(16, 16)
    cv.grid(2, 15 - len(rows), rows, {"b": lo, "B": hi, "r": rlo, "R": rhi, "e": INK, "w": IVORY[3], "n": FOX[2], "s": ROCK[2], "S": ROCK[4]})
    hand = next(i for i, row in enumerate(rows) if "bbb." in row and i > 4) + 15 - len(rows)
    cv.rect(11, hand - 3, 1, 4, IVORY[3])
    cv.outline(BLUE[0])
    cv.px(11, hand - 4, FIRE[4]).px(11, hand - 5, FIRE[3]).px(11, hand - 6, FIRE[2]).px(10, hand - 4, FIRE[3]).px(12, hand - 4, FIRE[3])
    return cv if way > 0 else cv.flip()


def guardian(cv: Cv, cx: int, foot: int) -> None:
    """탑 곁에 앉아 줄을 살피는 해태. 등불을 등져 몸은 어둡고 눈과 방울만 빛난다"""
    one = Cv(84, 80)
    ox, oy = 40, 74
    body = [BLUE[0], BLUE[1], BLUE[1], BLUE[2], BLUE[3]]
    mane = [TEAL[0], BLUE[0], TEAL[0], TEAL[1], TEAL[2]]
    # 꼬리
    for i, (tx, ty, r_) in enumerate(((27, -10, 4.5), (31, -17, 4.5), (30, -25, 4.8), (26, -31, 4.0))):
        curl(one, ox + tx, oy + ty, r_, mane, 3 + i)
    ball(one, ox + 13, oy - 13, 14, 13, body, -0.2, 11)
    ball(one, ox + 2, oy - 24, 14, 18, body, 0.0, 12)
    for dx, bias in ((4, -0.8), (-8, 0.2)):
        limb = like(one)
        tube(limb, [(ox + dx, oy - 24, 5.4), (ox + dx - 1, oy - 5, 4.6)], body, 13 + dx, 0.4)
        over(one, limb)
        ball(one, ox + dx - 2, oy - 2.5, 6.4, 3.6, body, bias + 0.4, 15 + dx)
    ball(one, ox + 15, oy - 3, 8, 3.6, body, 0.1, 19)
    # 갈기와 머리
    for q, deg in enumerate((-100, -70, -42, -14, 14, 42, 70, 96)):
        a = math.radians(deg)
        curl(one, ox + 1 + math.cos(a) * 14, oy - 47 + math.sin(a) * 14, 5.4, mane, 30 + q)
    ball(one, ox - 6, oy - 45, 15.5, 13.5, body, 0.2, 21, power=2.5)
    # 앞으로 나온 둥근 주둥이. 없으면 얼굴이 네모난 상자로 보인다
    ball(one, ox - 10.5, oy - 40, 13, 8, [BLUE[1], BLUE[1], BLUE[2], BLUE[3], BLUE[3]], 0.3, 22, line=BLUE[0])
    one.grid(ox - 21, oy - 57, [
        ".TTT..............TTT...",
        "TTtttt..........ttttTT..",
        ".tttttt........tttttt...",
        "..kkkttt......tttkkk....",
        ".kwwwwktt....ttkwwwwk...",
        "kwyyywwwk....kwyyywwwk..",
        "kwykkwwwk....kwykkwwwk..",
        "kwykkwwwk....kwykkwwwk..",
        ".kwwwwwk.hhnn.kwwwwwk...",
        "..kkkkk.hhnnnn.kkkkk....",
        "........nnnnnnd.........",
        "........nkknkkd.........",
        ".........dddddd.........",
        ".kkkkkkkkkkkkkkkkkkk....",
        ".kwwkwwkwwkwwkwwkwwk....",
        ".kwwkwwkwwkwwkwwkwwk....",
        ".kwwkkkkkkkkkkkkkwwk....",
        "..ww.............ww.....",
        "..w...............w.....",
    ], {"t": TEAL[2], "T": TEAL[3], "k": INK, "y": FIRE[3], "n": BLUE[3], "h": BLUE[4], "d": BLUE[0], "w": IVORY[3]})
    # 엉덩이의 소용돌이와 드문드문 돋은 비늘
    for q in range(44):
        a, rad = q * 0.32, 7.5 * (1 - q / 48)
        one.px(round(ox + 17 + math.cos(a) * rad), round(oy - 14 + math.sin(a) * rad), TEAL[2])
    for px, py in ((-1, -30), (4, -27), (9, -30), (7, -23), (-10, -20), (-9, -14), (3, -18), (4, -11), (13, -26)):
        one.dots([(ox + px, oy + py), (ox + px + 1, oy + py + 1), (ox + px + 2, oy + py)], BLUE[3])
    for px in (-13, -9, -1, 3, 9, 13):
        one.rect(ox + px, oy - 2, 1, 3, INK)
    horn = like(one)
    tube(horn, [(ox - 9, oy - 58, 3.4), (ox - 11, oy - 65, 2.6), (ox - 8, oy - 71, 1.2)], [DIRT[2], PAPER[1], PAPER[2], PAPER[3]], 24, 0.5)
    over(one, horn)
    # 큰 방울
    strap = like(one)
    strap.line([(ox - 14, oy - 34), (ox - 5, oy - 31), (ox + 6, oy - 34)], RED[2], 3)
    over(one, strap)
    bell = like(one)
    bell.oval(ox - 9, oy - 33, 10, 10, BRASS[2]).oval(ox - 8, oy - 32, 5, 4, BRASS[3]).rect(ox - 8, oy - 28, 8, 1, BRASS[0]).rect(ox - 5, oy - 27, 1, 3, BRASS[0])
    over(one, bell)
    paste_in(cv, one.outline(INK), cx - ox, foot - oy)


def queue(cv: Cv) -> None:
    """한 치도 어긋나지 않게 줄을 서서 탑을 도는 이웃들"""
    for i, px in enumerate((67, 86, 105, 124, 299, 318, 337, 356, 375, 394, 413)):
        _, foot = trail(-math.acos((px - MID) / 189), 0.5)
        paste_in(cv, pilgrim(i, 1), px - 8, round(foot) - 14)


def pedestal(cv: Cv, cx: int, foot: int, seed: int) -> None:
    """돌사자의 받침"""
    one = Cv(64, 40)
    block(one, 31, 30, 38, 27, 28, seed, side=0.1)
    block(one, 31, 9, 30, 20, 21, seed + 1, side=0.12, lev=3.3)
    block(one, 31, 3, 9, 25, 23, seed + 2, side=0.1, lev=4.0)
    one.grid(18, 14, [".kkkk.kkkk.kkkk.", "k....k....k....k", "k..............k", "k..............k", ".k............k.", "..kkkk....kkkk..", "......kkkk......"], {"k": STEEL[1]})
    moss(one, seed + 3, [(12, 33, 8, 3), (45, 6, 6, 2.4)])
    paste_in(cv, ink(one), cx - 31, foot - 38)


def stamp(cv: Cv, one: Cv, cx: float, foot: float) -> None:
    paste_in(cv, one, round(cx - one.w / 2), round(foot - one.h + 1))


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    hills(cv)
    hall(cv, 128, 100, 46, 5, 10201)
    hall(cv, 352, 100, 46, 5, 10202)
    hall(cv, 34, 101, 56, 5, 10203)
    hall(cv, 446, 101, 56, 5, 10204)
    canopy(cv, 0, 5)
    rail(cv, 94, (208, 272))
    ground(cv)
    # 주인공인 석탑
    tower = Cv(120, 126)
    top = pagoda_body(tower, 59, 121, 42, [(18, 24, 8, 43), (8, 20, 7, 37), (7, 16.5, 6, 31), (6, 13, 5, 25)], 10301)
    spire(tower, 59, top + 1, 1.15)
    bells(tower, [(18, 78), (100, 78), (24, 61), (94, 61), (30, 47), (88, 47)])
    moss(tower, 10310, [(36, 72, 8, 3), (74, 56, 7, 2.6), (92, 116, 8, 3), (24, 104, 7, 3)])
    paste_in(cv, ink(tower), MID - 59, -3)
    canopy(cv, 5, 7)
    queue(cv)
    guardian(cv, 168, 123)
    # 탑 앞에 한 치도 어긋나지 않게 세운 초
    for i, px in enumerate(range(200, 281, 10)):
        cv.rect(px - 1, 117, 4, 7, INK).rect(px, 117, 2, 6, IVORY[3]).rect(px + 1, 118, 1, 5, PAPER[2])
        flame(cv, px, 116, i, True)
    # 길가의 연등. 싸움터를 비켜 양옆에만 놓는다
    for i, (px, foot) in enumerate(((462, 134), (66, 187), (92, 199), (414, 187), (388, 199))):
        stamp(cv, lotus_small(HUES[(i * 3 + 1) % 4]).outline(), px, foot)
    # 왼쪽 받침에는 돌사자가 앉았고, 오른쪽 사자는 똬리만 두고 마실을 나갔다
    pedestal(cv, 27, 182, 10410)
    stamp(cv, lion(2, 10420).outline(), 27, 148)
    pedestal(cv, 453, 182, 10430)
    one = Cv(26, 11)
    one.oval(2, 2, 22, 7, PAPER[1]).rect(5, 3, 14, 1, PAPER[3]).oval(8, 4, 10, 3, DIRT[1])
    for px in range(4, 22, 4):
        one.line([(px, 7), (px + 2, 3)], PAPER[0])
    stamp(cv, one.outline(), 453, 148)
    # 앞쪽 모서리
    for one, px, foot in ((stonelamp(0), 20, 238), (basin(), 58, 239), (stool(), 420, 239), (stonelamp(1), 460, 238)):
        stamp(cv, one, px, foot)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
WAY = {(5, 6), (5, 7), (5, 8), (6, 8), (6, 9), (5, 9), (6, 6), (6, 7), (6, 10), (6, 11), (6, 12), (5, 10), (5, 11), (5, 12)} | {(i, j) for i in range(7, 15) for j in (6, 9)} | {(13, 7), (13, 8), (14, 7), (14, 8), (14, 10), (14, 11), (14, 12)}


def mob(k: int) -> Image.Image:
    return cell(f"mobs_{ID}.png", 0, k % 4, 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리"""
    box = json.loads((SHEETS / "boss_haetae.json").read_text(encoding="utf-8"))
    return cell("boss_haetae.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(10900)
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
        ("seat", 11, 3), ("lotus0", 6, 2), ("lotus1", 15, 5), ("stonelamp0", 7, 3), ("stonelamp1", 16, 6), ("pagoda", 4, 5), ("basin", 15, 9), ("stool", 4, 7), ("rope", 15, 7),
        ("pagoda", 12, 9), ("rope", 8, 9), ("stonelamp0", 4, 9), ("basin", 13, 10), ("lotus2", 8, 10))]
    things.append((chest(False).im, 11, 7))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 5), (9, 7), (6, 6), (7, 8)))]
    things += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (15, 10), (12, 8), (4, 8)))]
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
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((1, 262, 150), (2, 254, 196), (0, 268, 230))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 길, 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 9), rng(10950)
    for j in range(9):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 11 else f"{ID}_path{r.integers(4)}" if i < 16 else f"{ID}_top{r.integers(2)}"], i * T, j * T)
    return cv


def wide_bg(back: Cv) -> Cv:
    """넓은 화면처럼 좌우로 뒤집어 이어 붙인 배경"""
    cv = Cv(BW * 2, BH)
    return cv.paste(back.flip(), -BW // 2, 0).paste(back, BW // 2, 0).paste(back.flip().im.crop((0, 0, BW // 2, BH)), BW * 3 // 2, 0)


def gather(out: Path) -> None:
    """미리보기를 한 장에 모은다"""
    ims = {n: Image.open(out / f"{n}.png") for n in ("map", "map_seat", "tiles", "battle", "battle_king", "props")}
    gap = 12
    left = max(ims[n].width for n in ("map", "map_seat", "tiles"))
    wide = left + gap + max(ims[n].width for n in ("battle", "battle_king", "props"))
    cols = (("map", "map_seat", "tiles"), 0), (("battle", "battle_king", "props"), left + gap)
    tall = max(sum(ims[n].height + gap for n in names) for names, _ in cols)
    big = Image.new("RGB", (wide, tall), NIGHT[0])
    for names, x0 in cols:
        at = 0
        for n in names:
            big.paste(ims[n], (x0, at))
            at += ims[n].height + gap
    big.save(out / "all.png")


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("path", 4)) for i in range(n)} | {f"{ID}_edge{i}" for i in range(1, 16)}
PROP_SIZES = {"pagoda": (56, 88), "stonelamp0": (38, 66), "stonelamp1": (38, 66), "lotus0": (42, 38), "lotus1": (42, 38), "lotus2": (42, 38),
              "rope": (60, 40), "basin": (48, 36), "stool": (54, 28), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=STEEL[2])
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_seat.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(wide_bg(back).im, out / "bg_wide.png", 2)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(plain_field(ts).im, out / "field.png", 3)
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
