"""갯벌(mudflat)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_mudflat.py [미리보기 폴더]
- 출력: public/assets/의 tiles_mudflat·props_mudflat(png, json)와 bg_mudflat.png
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
from place_lanternyard import like, paint
from place_pinepass import braid, over, strewn
from region_goblin import cell, shade_oval
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ink, lay, mesh, paste_in, rng, rock_field, rock_levels, spots, tube, worley

STEEL, IVORY, NIGHT, BLUE, ROCK = PAL["steel"], PAL["ivory"], PAL["night"], PAL["blue"], PAL["rock"]
HAIR, DIRT, PAPER, BRASS, RED = PAL["hair"], PAL["dirt"], PAL["paper"], PAL["brass"], PAL["red"]
FIRE, FOX, ROSE, LACQ, GRASS = PAL["fire"], PAL["fox"], PAL["rose"], PAL["lacquer"], PAL["grass"]
TEAL, PURPLE, LEAF = PAL["teal"], PAL["purple"], PAL["leaf"]
GLOW, WHITE = PAL["glow"][0], "#ffffff"

ID = "mudflat"
SEAT = (158, 142)

# 어두운 색에서 밝은 색 순서
MUD = [PURPLE[1], STEEL[1], IVORY[0], STEEL[2], STEEL[3]]
CLIFF = [INK, NIGHT[0], NIGHT[1], STEEL[0], STEEL[1], NIGHT[4]]
WOOD = [HAIR[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
SHELL = [PURPLE[1], IVORY[0], IVORY[1], IVORY[2], IVORY[3], WHITE]
WEED = [LEAF[0], GRASS[0], GRASS[1], GRASS[3]]
CONCH = [LACQ[1], FOX[0], DIRT[3], PAPER[1], PAPER[3], IVORY[3]]
SLATE = [NIGHT[0], NIGHT[1], STEEL[0], STEEL[1], STEEL[2], STEEL[3]]

Pt = tuple[float, float]


# ---------------------------------------------------------------- 붓

def ball(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: Sequence[str], seed: int, bias: float = 0.0, rough: float = 0.6, line: str | None = INK) -> None:
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    d = nx**2 + ny**2
    lev = (0.42 - nx * 0.28 - ny * 0.34 + np.sqrt(np.clip(1 - d, 0, 1)) * 0.22) * len(ramp) + (fbm(x, y, 5, 4, seed, 2) - 0.5) * rough * 2 + bias
    paint(cv, lev, ramp, d < 1, line)


def oyster(cv: Cv, cx: float, cy: float, r: float, seed: int, dim: float = 0.0, line: str = INK) -> None:
    """바위에 붙은 굴 하나. 나이테 같은 겹 테두리가 있고 끝이 물결친다"""
    g = rng(seed, 7)
    a = g.uniform(0, 2 * math.pi)
    x, y = mesh(cv.w, cv.h)
    dx, dy = x - cx, y - cy
    u, v = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
    ang = np.arctan2(v, u)
    # 이음매 쪽이 뾰족하고 끝이 넓게 벌어진 물방울꼴
    d = np.hypot(u, v / (0.66 + 0.16 * np.clip(u / r, -1, 1))) / (r * (1 + 0.09 * np.sin(ang * 5 + g.uniform(0, 6))))
    # 나이테는 껍데기의 가운데가 아니라 이음매에서 퍼진다. 가운데에서 퍼지면 마늘이나 돌로 보인다
    grow = np.hypot(u + r * 0.8, v * 1.15) + 0.5 * np.sin(ang * 5)
    # 작은 굴에 나이테를 진하게 넣으면 줄무늬만 남는다
    lev = np.maximum(3.7 - (dx + dy) / r * 0.7 - (grow % 2.8 < 0.9) * np.clip((r - 2.4) / 3, 0.3, 1.1) - (u < -r * 0.6) * 0.8 - dim, 1)
    # 벌어진 속은 진줏빛 보라
    if g.random() < 0.28 and r > 3:
        core = np.hypot(u - r * 0.12, v / 0.7) < r * 0.56
        lev = np.where(core, 9, lev)
    one = like(cv)
    m = d < 1
    lay(one, clean(np.clip(np.floor(np.minimum(lev, 5)), 0, 5), 1), SHELL, m)
    lay(one, (dx + dy < 0).astype(float), [PURPLE[2], PURPLE[3]], m & (lev > 6))
    over(cv, one, line)


def frond(cv: Cv, x: float, y: float, ln: float, lean: float, k: int, ramp: Sequence[str] = WEED) -> None:
    """늘어진 해초 한 가닥. 마디마다 볼록하다"""
    for j in range(round(ln)):
        q = j / max(1, ln)
        px = round(x + lean * j + math.sin(j * 0.8 + k) * 0.9)
        c = ramp[3 if q < 0.25 else 2 if q < 0.7 else 1]
        cv.px(px, round(y + j), c)
        if (j + k) % 3 != 2:
            cv.px(px + 1, round(y + j), ramp[1 if q > 0.4 else 2])


def star(cv: Cv, x: int, y: int, c: tuple[str, str], line: str = INK) -> None:
    """불가사리. 9x8"""
    one = like(cv)
    one.grid(x, y, ["....a....", "...aab...", "aaaabbbbb", ".aabaabb.", "..abbab..", ".aab.abb.", ".ab...bb."], {"a": c[1], "b": c[0]})
    over(cv, one, line)


# ---------------------------------------------------------------- 타일

RIPPLES = [["..aaaa..", "aabbbbaa", "bb....bb"], ["aaa....", "bbbaaaa", "...bbbb"], [".aaaaa", "abbbbb"]]


def mud(var: int, plain: bool = False) -> Cv:
    """비에 젖어 반들거리는 펄. 보랏빛은 바탕과 밝기가 같아 물들기만 하고 도드라지지 않는다"""
    cv = Cv(T, T).rect(0, 0, T, T, IVORY[0])
    # 물기를 머금은 넓은 결 위에 보랏빛 결을 드문드문 눕힌다. 보랏빛이 촘촘하면 펄이 아니라 헝겊으로 보인다
    for x, y, i in strewn(15105, var, 6.6, 11, 2, 1.9):
        ln = 6 + i % 5
        for k in range(ln):
            cv.px((x + k) % T, y % T, STEEL[1])
            if 1 < k < ln - 2 + i % 2:
                cv.px((x + k + 1) % T, (y + 1) % T, STEEL[1])
    for x, y, i in strewn(15101, var, 8.6, 8, 2, 2.1):
        ln = 4 + i % 4
        for k in range(ln):
            cv.px((x + k) % T, (y + (k > ln * 0.55 and i % 2)) % T, PURPLE[2])
    if plain:
        return cv
    if var in (1, 4):
        # 물이 빠지며 남긴 결. 타일 안에서 끝난다
        x, y = spots(15120 + var, 1, 5, T - 12, 1)[0]
        cv.grid(x, y, RIPPLES[var % 3], {"a": STEEL[2], "b": STEEL[1]})
    if var == 0:
        # 밤하늘이 비친 얇은 물기
        cv.grid(5, 11, ["....nnnnnn......", "..nnnssssnnnn...", ".nnnnnnnssssnnn.", "nnssnnnnnnnnnnn.", "...nnnnnssnn....", ".....nnnn......."], {"n": STEEL[1], "s": NIGHT[4]}).rect(11, 12, 2, 1, STEEL[3])
    return cv


def burrow(cv: Cv, x: int, y: int) -> None:
    """게 구멍과 둘레에 동글동글 뭉쳐 놓은 펄"""
    cv.grid(x, y, [
        "..lllm..",
        ".lmmmmd.",
        "lmkkkkmd",
        "lkkkkkkd",
        "mdkkkkdd",
        ".mddddd.",
    ], {"l": STEEL[3], "m": STEEL[2], "d": STEEL[1], "k": NIGHT[0]})


def extra(var: int) -> Cv:
    cv = mud(6 + var, plain=True)
    if var == 0:
        for x, y in ((3, 4), (13, 8), (6, 15)):
            burrow(cv, x, y)
        for x, y in ((13, 4), (15, 6), (2, 12), (16, 17), (18, 16), (4, 21), (21, 6)):
            cv.rect(x, y, 2, 2, STEEL[1]).px(x, y, STEEL[2])
        # 가운데 구멍에서 내다보는 눈
        cv.rect(15, 9, 1, 2, IVORY[3]).rect(18, 9, 1, 2, IVORY[3])
        return cv
    # 가리비와 고둥
    cv.grid(4, 6, [
        "...kkkkk....",
        ".kkwpwpwkk..",
        "kwpwpwpwpwk.",
        "kwpwpwpwprk.",
        "kpwpwpwpwrk.",
        ".krwpwpwrk..",
        "..krwpwrk...",
        "...krrrk....",
        "...kwwrk....",
        "....kkk.....",
    ], {"w": GLOW, "p": ROSE[2], "r": ROSE[1], "k": PURPLE[0]})
    cv.grid(14, 14, [
        ".....kk",
        "...kkwk",
        ".kkwbwk",
        "kwbwbdk",
        "kwwbdk.",
        "kppdk..",
        ".kkk...",
    ], {"w": PAPER[3], "b": FOX[1], "d": PAPER[0], "p": ROSE[2], "k": PURPLE[0]})
    cv.dots([(17, 6), (18, 6), (3, 19)], STEEL[3]).dots([(18, 7), (4, 19)], STEEL[1])
    return cv


PLANK = 8


def boards(var: int) -> Cv:
    """펄 위에 놓은 널길. 널은 언제나 가로로 눕는다"""
    cv = Cv(T, T)
    r = rng(15201, var)
    for q in range(T // PLANK):
        y0 = q * PLANK
        cv.rect(0, y0, T, PLANK - 1, ROCK[4]).rect(0, y0 + PLANK - 1, T, 1, ROCK[2])
        # 윗날의 빛과 틈이 끝까지 이어지면 줄무늬가 사람보다 먼저 보여 군데군데 끊는다
        for _ in range(2):
            cv.rect(int(r.integers(1, 14)), y0, int(r.integers(5, 10)), 1, ROCK[5])
        x = 2 + int(r.integers(0, 12))
        cv.rect(x, y0 + PLANK - 1, int(r.integers(4, 9)), 1, ROCK[1])
        for _ in range(3):
            x, y, ln = int(r.integers(1, 13)), y0 + int(r.integers(2, 5)), int(r.integers(4, 10))
            cv.rect(x, y, ln, 1, [DIRT[3], ROCK[3], DIRT[3]][int(r.integers(3))])
        # 널과 널을 잇는 자리. 널마다 어긋나고, 이음이 없는 널이 더 많다
        if (q + var) % 3 == 0:
            x = 5 + int(r.integers(0, 13))
            cv.rect(x, y0, 1, PLANK - 1, ROCK[1]).rect(x + 1, y0, 1, PLANK - 2, ROCK[5])
            for dx in (-3, 3):
                cv.px(x + dx, y0 + 2, HAIR[1]).px(x + dx, y0 + 5, HAIR[1])
    if var == 3:
        cv.oval(9, 10, 7, 4, ROCK[3]).oval(10, 11, 4, 2, ROCK[2])
    return cv


def boards_edge(mask: int) -> Cv:
    """널길의 끝. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽이 펄과 맞닿는다"""
    top_, ground = boards(mask % 3), mud(mask % 6, plain=True)
    r = rng(15301, mask)
    x, y = mesh(T, T)
    row = np.clip(y // PLANK, 0, 2).astype(int)
    lo, hi = np.zeros(3), np.full(3, T - 1.0)
    if mask & 8:
        lo = np.array([4, 2, 3])[r.permutation(3)]
    if mask & 2:
        hi = T - 1 - np.array([4, 2, 3])[r.permutation(3)]
    y0, y1 = 3 if mask & 1 else 0, T - 6 if mask & 4 else T - 1
    wood = (x >= lo[row]) & (x <= hi[row]) & (y >= y0) & (y <= y1)
    cv = ground
    # 널 밑의 그늘과 아래쪽 옆면
    down = np.zeros((T, T), bool)
    if mask & 4:
        side = (x >= lo[2]) & (x <= hi[2]) & (y > y1) & (y <= y1 + 2)
        lay(cv, y - y1 - 1, [ROCK[2], ROCK[1]], side)
        down = (x >= lo[2]) & (x <= hi[2] + 1) & (y == y1 + 3)
        for px in ((6, 17) if mask & 10 == 0 else (6,) if mask & 8 else (17,)):
            # 널을 받치는 말뚝
            cv.rect(px, y1 + 1, 3, 4, ROCK[0]).rect(px, y1 + 1, 1, 3, ROCK[3])
    right = (x > hi[row]) & (x <= hi[row] + 1) & (y >= y0 + 1) & (y <= y1 + 1) if mask & 2 else down * False
    left = (x < lo[row]) & (x >= lo[row] - 1) & (y >= y0) & (y <= y1) if mask & 8 else down * False
    lay(cv, x * 0, [HAIR[0]], (down | right) & ~wood)
    lay(cv, x * 0, [PURPLE[1]], left & ~wood)
    if mask & 1:
        lay(cv, x * 0, [PURPLE[1]], (y == y0 - 1) & (x >= lo[0]) & (x <= hi[0]))
    cv.paste(Image.fromarray(np.where(wood[:, :, None], np.array(top_.im), 0).astype(np.uint8), "RGBA"), 0, 0)
    if mask & 1:
        lay(cv, x * 0, [ROCK[5]], wood & (y == y0))
    # 마구리의 밝은 나이테
    for q in range(3):
        for bit, at in ((8, lo[q]), (2, hi[q])):
            if mask & bit:
                a, b = max(q * PLANK, y0), min(q * PLANK + PLANK - 2, y1)
                cv.rect(int(at), a, 1, b - a + 1, PAPER[1] if bit == 8 else ROCK[2]).px(int(at), (a + b) // 2, ROCK[3])
                cv.px(int(at) + (3 if bit == 8 else -3), a + 2, HAIR[1])
    return cv


def wall_top(var: int) -> Cv:
    """해초가 덮인 갯바위. 가닥이 물 빠진 쪽으로 쓸려 눕는다"""
    cv = Cv(T, T).rect(0, 0, T, T, NIGHT[0])
    # 짧은 토막을 흩으면 얼룩무늬 천으로 보인다. 휘어 늘어진 가닥이 서로 덮게 놓는다
    for x, y, i in strewn(15402, var, 3.7, 6, 7, 0.9):
        c = (NIGHT[1], LEAF[0], NIGHT[1], NIGHT[1], LEAF[0], NIGHT[1], LEAF[0])[i % 7]
        # 한쪽으로만 누우면 빗금이 된다
        ln, way = 4 + i % 4, (0.7, -0.35, 0.5, 0.1, 0.85)[i % 5]
        for k in range(ln):
            px = x + round(k * way - math.sin(k * 0.55 + i) * 0.8)
            cv.px(px % T, (y + k) % T, c).px((px + 1) % T, (y + k) % T, c if k < ln - 2 else NIGHT[0])
            cv.px((px - 1) % T, (y + k) % T, NIGHT[0])
    x, y = ((13, 7), (6, 13))[var]
    cv.dots([(x, y), (x, y + 1), (x + 1, y + 2)], GRASS[0])
    return cv


def ink_octopus(cv: Cv, x: int, y: int) -> None:
    """물에 갈려 매끈한 바위 면에 먹으로 그린 문어. 19x23"""
    one = like(cv)
    # 모서리가 반듯하면 붙인 종이로 보인다
    one.poly([(x + 3, y + 2), (x + 8, y), (x + 15, y + 1), (x + 18, y + 6), (x + 17, y + 13), (x + 18, y + 18), (x + 13, y + 22), (x + 5, y + 21), (x, y + 17), (x + 1, y + 11), (x, y + 6)], IVORY[2])
    gx, gy = mesh(cv.w, cv.h)
    n = fbm(gx, gy, 6, 4, 15560, 2)
    m = alpha(one)
    lay(one, x * 0 + gx * 0, [IVORY[1]], m & ((n > 0.62) | (gx + gy > x + y + 34)))
    one.line([(x + 3, y + 2), (x + 8, y), (x + 14, y + 1)], IVORY[3]).line([(x + 1, y + 7), (x + 2, y + 11), (x + 1, y + 16)], IVORY[3])
    over(cv, one)
    cv.grid(x + 2, y + 3, [
        "....kkkkk....",
        "...kkkkkkk...",
        "..kkkkkkkkg..",
        "..kkkkkkkkg..",
        "..kwwkkwwkg..",
        "..kwkkkwkkg..",
        "..kkkkkkkk...",
        "...kkkkkkg...",
        "..kkkkkkkkk..",
        ".kk.kkkkk.kk.",
        "kk.kkk.kk..kk",
        "k..kg.kkgk..k",
        "kk.k..k..kk.k",
        ".g.kk.kk..k..",
        "....g..kg.kk.",
    ], {"k": NIGHT[1], "g": NIGHT[4], "w": IVORY[3]})
    # 붓을 턴 자국
    cv.dots([(x + 15, y + 5), (x + 16, y + 8), (x + 3, y + 6)], NIGHT[3])


def wall_column(var: int) -> tuple[Cv, Cv]:
    """굴이 다닥다닥 붙은 검은 갯바위 두 칸(24x48). 물에 잠기는 아래쪽에 굴이 몰린다"""
    h = T * 2
    tone, edge, dx, dy = rock_field(T, h, 8, 12, 15501, var, (2,))
    x, y = mesh(T, h)
    lev = rock_levels(tone, edge, dx, dy, slope=1.7, spread=1.6) + np.interp(y, [0, 10, 30, 48], [0.7, 0.4, 0.0, -0.5])
    lev = np.where(edge < 0.08, np.minimum(lev, 0.9), np.maximum(lev, 1))
    base = Cv(T, h)
    lay(base, clean(np.clip(np.floor(lev), 0, 4)), CLIFF)
    wide = Cv(T * 3, h)
    for k in range(3):
        wide.paste(base, k * T, 0)
    r = rng(15510, var)
    # 칸의 경계를 넘는 굴은 어느 번호나 같고, 안쪽 굴만 번호마다 다르다
    shared = [(1, 20, 3.4, 2), (23, 25, 4.4, 3), (14, 24, 3.6, 4), (18, 27, 3.2, 6), (0, 39, 4.6, 7)]
    own = []
    if var != 1:
        own += [(6, 16, 3.0, 11), (9, 13, 3.4, 12), (12, 17, 2.8, 13)] if var == 0 else [(15, 13, 3.6, 14), (18, 17, 3.0, 15), (8, 10, 2.6, 16)]
    # 한데 뭉친 무리와 맨 바위가 번갈아야 자갈밭으로 보이지 않는다
    own += [[(8, 33, 4.4, 21), (12, 37, 3.6, 22), (7, 40, 3.8, 23), (17, 41, 3.0, 24)], [(13, 33, 3.4, 25), (17, 35, 4.6, 26), (13, 40, 4.0, 27), (7, 41, 2.8, 28)], [(6, 34, 3.0, 29), (10, 39, 4.8, 30), (16, 39, 3.6, 31), (17, 33, 2.8, 32)]][var]
    for k in range(3):
        for ox, oy, rad, s in sorted(shared + own, key=lambda q: q[1]):
            oyster(wide, ox + k * T, oy, rad, 15520 + s, dim=1.2 if (ox * 7 + oy) % 3 == 0 else 0.4)
    cv = Cv(T, h).paste(wide.im.crop((T, 0, T * 2, h)), 0, 0)
    if var == 1:
        ink_octopus(cv, 2, 1)
    # 위에서 늘어진 해초
    lip = np.interp(np.arange(T), np.linspace(0, T, 7), [3] + [int(q) for q in r.integers(1, 4, 5)] + [3])
    for i in range(T):
        n = round(float(lip[i]))
        cv.rect(i, 0, 1, n, WEED[1]).px(i, max(0, n - 1), WEED[2] if i % 3 else WEED[3]).px(i, n, NIGHT[0])
    for i, px in enumerate((2, 7, 12, 17, 20)):
        if var == 1 and 3 < px < 20:
            continue
        if (i + var) % 2 == 0 or i == 0:
            frond(cv, px, 1, (8, 6, 9, 6, 7)[(i + var) % 5], 0.0, i + var)
    # 발치에 고인 물과 펄
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), [45] + [int(q) for q in r.integers(44, 47, 5)] + [45])).astype(int)
    for i in range(T):
        b = int(bot[i])
        cv.px(i, b, NIGHT[0]).rect(i, b + 1, 1, h - b - 1, IVORY[0])
        if (i + var * 5) % 9 < 5:
            cv.px(i, b + 1, STEEL[3] if (i + var) % 9 == 2 else STEEL[2])
    up_, dn_ = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn_.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn_


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": mud(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": boards(i) for i in range(4)} | {f"edge{i}": boards_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

def mudbed(cv: Cv, cx: float, foot: float, rx: float, tall: float, seed: int, line: str = PURPLE[0]) -> None:
    """소품 발치에 눌린 펄. 가장자리에 물기가 반짝인다"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 5, 3, seed, 2) - 0.5
    d = np.hypot((x - cx) / rx, (y - foot + tall * 0.5) / (tall * 0.55)) + n * 0.4
    one = like(cv)
    lay(one, clean(np.where(y > foot - tall * 0.3, 1, 2) + (n > 0.18) * 1.0, 2), MUD, (d < 1) & (y <= foot))
    over(cv, one, line)
    cv.im.alpha_composite(one.copy().outline(line).im)


def plankpoly(cv: Cv, pts: Sequence[Pt], ramp: Sequence[str], seed: int, bias: float = 0.0, slope: float = 0.0, line: str | None = INK) -> None:
    """나뭇결이 가로로 흐르는 널 조각"""
    one = like(cv)
    one.poly([(round(a), round(b)) for a, b in pts], WHITE)
    m = alpha(one)
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y - x * slope + seed % 50, 12, 1.5, seed, 2)
    top = np.argmax(m, 0)[None, :]
    lev = len(ramp) * 0.62 + (n - 0.5) * 2.6 + bias + (y == top) * 1.4
    paint(cv, lev, ramp, m, line)


def sled() -> Cv:
    """널배. 코가 들린 긴 널에 무릎 받침과 밧줄, 조개 바구니를 실었다"""
    cv = Cv(48, 26)
    mudbed(cv, 25, 24, 21, 7, 16010)
    # 윗면과 앞 옆면
    plankpoly(cv, [(10, 13), (42, 13), (45, 17), (12, 18), (7, 13)], WOOD, 16001, 0.3)
    one = like(cv)
    tube(one, [(3, 4, 1.6), (4, 9, 2.0), (8, 15, 2.2), (14, 19, 2.0), (30, 19.4, 1.9), (45, 18.4, 1.7)], [ROCK[1], DIRT[1], DIRT[2], DIRT[3], DIRT[4]], 16002, 0.8)
    over(cv, one)
    cv.line([(3, 3), (5, 9), (9, 14)], PAPER[2])
    # 코에 맨 끈
    cv.line([(5, 6), (12, 8), (18, 12)], PAPER[0]).line([(5, 5), (12, 7), (18, 11)], PAPER[2])
    # 짚 무릎 받침
    one = like(cv)
    one.poly([(16, 11), (26, 11), (27, 14), (15, 14)], PAPER[1]).rect(16, 10, 10, 1, PAPER[3]).rect(15, 14, 13, 2, DIRT[2])
    for px in range(17, 27, 3):
        one.rect(px, 11, 1, 4, DIRT[3])
    over(cv, one)
    # 조개 바구니
    one = like(cv)
    one.poly([(30, 7), (42, 7), (41, 15), (31, 15)], DIRT[2]).rect(30, 7, 13, 2, PAPER[1])
    for j in range(9, 15, 2):
        for i in range(31 + j // 2 % 2, 42, 3):
            one.rect(i, j, 2, 1, PAPER[1])
    over(cv, one)
    for px, py, c in ((31, 3, ROSE[2]), (36, 1, IVORY[2]), (38, 4, ROSE[2]), (34, 4, IVORY[3])):
        one = like(cv)
        one.oval(px, py, 5, 4, c).rect(px + 1, py, 2, 1, WHITE).px(px + 2, py + 2, ROSE[1])
        over(cv, one)
    return ink(cv)


def pot(cv: Cv, x0: int, cy: int, ln: int, r0: float, seed: int, eyes: bool = False) -> None:
    """눕혀 놓은 대오리 통발. 왼쪽이 넓은 입이고 오른쪽 꽁지를 끈으로 묶었다"""
    x, y = mesh(cv.w, cv.h)
    t = (x - x0) / ln
    half = np.interp(t, [0, 0.12, 0.5, 0.80, 0.88, 1.0], [r0, r0 * 0.96, r0 * 0.9, r0 * 0.34, r0 * 0.26, r0 * 0.6])
    v = (y - cy) / np.maximum(half, 0.5)
    m = (t >= 0) & (t <= 1) & (np.abs(v) <= 1)
    ring = (x - x0) % 5
    lev = 3.2 - v * 1.8 + (np.round(np.arcsin(np.clip(v, -1, 1)) * 5) % 2) * 0.9 - (ring < 1) * 1.8 + (ring == 1) * 0.6
    paint(cv, lev, [DIRT[0], DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[3]], m)
    # 꽁지를 묶은 끈
    k = x0 + round(ln * 0.84)
    cv.rect(k, cy - round(r0 * 0.4), 2, round(r0 * 0.8) + 1, RED[2]).px(k, cy - round(r0 * 0.4), RED[3])
    # 입. 안으로 오므라드는 대오리가 들어온 것을 못 나가게 막는다
    one = like(cv)
    rx = max(3, round(r0 * 0.5))
    h = round(r0 * 2) + 1
    one.oval(x0 - rx, cy - h // 2, rx * 2 + 1, h, PAPER[2]).oval(x0 - rx + 1, cy - h // 2 + 1, rx * 2 - 1, h - 2, HAIR[0])
    for dy in (-3, -1, 1, 3):
        one.line([(x0 - rx + 1 + abs(dy) // 2, cy + dy), (x0 + 1, cy + round(dy * 0.4))], DIRT[2])
    if eyes:
        one.rect(x0 - 2, cy - 3, 5, 6, HAIR[0]).rect(x0 - 2, cy - 2, 2, 3, IVORY[3]).rect(x0 + 1, cy - 2, 2, 3, IVORY[3]).px(x0 - 2, cy, INK).px(x0 + 1, cy, INK)
    over(cv, one)


def buoy(cv: Cv, cx: float, cy: float, r: float, seed: int) -> None:
    """주황 부표"""
    ball(cv, cx, cy, r, r, [FIRE[0], FIRE[1], FIRE[2], FOX[3]], seed, 0.2, 0.2)
    cv.px(round(cx - r * 0.4), round(cy - r * 0.5), WHITE)


def traps() -> Cv:
    """통발 더미"""
    cv = Cv(50, 40)
    mudbed(cv, 26, 38, 23, 7, 16110)
    pot(cv, 12, 20, 34, 6.4, 16103)
    pot(cv, 15, 11, 30, 5.6, 16101)
    pot(cv, 8, 30, 38, 6.8, 16102, True)
    braid(cv, [(38, 20), (44, 25), (43, 33)], 1.3, twist=4)
    buoy(cv, 43, 34, 3.8, 16104)
    buoy(cv, 36, 36, 2.8, 16105)
    return ink(cv)


def netting(cv: Cv, x0: int, y0: int, x1: int, y1: int, sag: float, drop: float) -> np.ndarray:
    """장대 사이에 널어 말리는 그물. 그물눈 사이로 뒤가 비쳐야 천이 아니라 그물로 보인다. 아랫단의 y를 돌려준다"""
    x, y = mesh(cv.w, cv.h)
    q = np.clip((x - x0) / (x1 - x0), 0, 1)
    top = y0 + (y1 - y0) * q + sag * 4 * q * (1 - q)
    low = np.round(top + drop * (0.72 + 0.28 * np.abs(np.sin(q * math.pi * 2))))
    m = (x >= x0) & (x <= x1) & (y >= top) & (y <= low)
    v = np.round(y - top)
    a, b = (x + v) % 6 < 1, (x - v) % 6 < 1
    lay(cv, b.astype(float), [TEAL[2], TEAL[3]], m & (a | b))
    lay(cv, x * 0, [PAPER[1]], m & (y >= low - 0.5))
    return low[0]


def nets() -> Cv:
    """그물을 말리는 장대"""
    cv = Cv(54, 52)
    mudbed(cv, 7, 50, 6, 5, 16210)
    mudbed(cv, 46, 50, 6, 5, 16211)
    one = like(cv)
    for px, top in ((7, 3), (46, 6)):
        tube(one, [(px, top, 1.8), (px + 0.6, 26, 2.1), (px, 47, 2.3)], [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]], 16201 + px, 0.6)
    over(cv, one)
    braid(cv, [(3, 8), (8, 9), (17, 12), (27, 14), (37, 13), (45, 11), (50, 9)], 1.2, twist=4)
    for i, px in enumerate((12, 20, 28, 36, 42)):
        buoy(cv, px, 11 + (0, 2.4, 3.2, 2.6, 1)[i], 2.6, 16220 + i)
    # 그물에 걸린 불가사리와 작은 물고기
    star(cv, 13, 24, (FIRE[1], FIRE[2]))
    one = like(cv)
    one.grid(29, 27, [".aaaa..a", "awkaabba", "aaabbbb.", ".bbbb.bb"], {"a": STEEL[4], "b": STEEL[3], "w": WHITE, "k": INK})
    over(cv, one)
    ink(cv)
    # 그물눈마다 외곽선이 둘리면 까맣게 뭉치므로 선을 두른 뒤에 맨 뒤로 깐다
    back = like(cv)
    low = netting(back, 9, 9, 45, 11, 4, 29)
    for px in (13, 22, 31, 40):
        back.rect(px - 1, int(low[px]), 3, 4, INK).rect(px - 1, int(low[px]), 2, 3, STEEL[2]).px(px - 1, int(low[px]), STEEL[4])
    return back.paste(cv, 0, 0)


def openbook(cv: Cv, cx: int, y: int, hw: int, line: str = INK) -> None:
    """펼쳐 놓은 책. 글자 대신 흐린 줄만 있다"""
    one = like(cv)
    one.poly([(cx - hw, y + 1), (cx - 1, y), (cx - 1, y + 5), (cx - hw - 1, y + 6)], IVORY[3]).poly([(cx + 1, y), (cx + hw, y + 1), (cx + hw + 1, y + 6), (cx + 1, y + 5)], IVORY[3])
    one.rect(cx, y + 1, 1, 5, IVORY[1]).line([(cx - hw - 1, y + 7), (cx - 1, y + 6), (cx + 1, y + 6), (cx + hw + 1, y + 7)], BLUE[2])
    for k in range(2, hw, 2):
        one.rect(cx - k - 1, y + 2, 1, 3, STEEL[2]).rect(cx + k + 1, y + 2, 1, 3, STEEL[2])
    over(cv, one, line)


def cushion(cv: Cv, cx: int, cy: int, rx: int, ry: int, c: Sequence[str]) -> None:
    one = like(cv)
    one.oval(cx - rx, cy - ry + 2, rx * 2, ry * 2, c[0]).oval(cx - rx, cy - ry, rx * 2, ry * 2, c[1]).oval(cx - rx + 2, cy - ry + 1, rx * 2 - 6, ry * 2 - 3, c[2])
    one.rect(cx - 1, cy - 1, 2, 1, BRASS[2])
    over(cv, one)


def desk(cv: Cv, x0: int, y0: int, w: int) -> None:
    """앉은뱅이책상"""
    one = like(cv)
    one.poly([(x0 + 2, y0), (x0 + w - 3, y0), (x0 + w - 1, y0 + 6), (x0, y0 + 6)], LACQ[3]).line([(x0 + 2, y0), (x0 + w - 3, y0)], LACQ[4])
    one.rect(x0, y0 + 7, w, 3, LACQ[1]).rect(x0, y0 + 7, w, 1, LACQ[4])
    for px in (x0 + 1, x0 + w - 4):
        one.rect(px, y0 + 10, 3, 4, LACQ[1]).rect(px, y0 + 10, 1, 4, LACQ[2])
    over(cv, one)


def desks() -> Cv:
    """갯벌 위의 낮은 책상 둘과 방석. 하나는 붓과 벼루, 하나는 졸다 엎은 먹"""
    cv = Cv(54, 30)
    mudbed(cv, 27, 28, 25, 9, 16310)
    for px, w in ((3, 22), (29, 22)):
        desk(cv, px, 8, w)
    openbook(cv, 12, 5, 6)
    # 붓과 붓꽂이
    cv.line([(21, 1), (21, 6)], DIRT[3]).line([(23, 2), (22, 6)], LACQ[4]).rect(21, 0, 1, 2, NIGHT[1])
    one = like(cv)
    one.rect(19, 5, 5, 6, TEAL[2]).rect(19, 5, 2, 6, TEAL[3]).rect(23, 6, 1, 5, TEAL[1])
    over(cv, one)
    # 엎어진 먹물이 책상을 타고 흐른다
    openbook(cv, 38, 5, 6)
    one = like(cv)
    one.oval(43, 9, 7, 5, NIGHT[0]).rect(45, 13, 2, 6, NIGHT[0]).rect(48, 12, 1, 4, NIGHT[0]).px(45, 10, NIGHT[4]).px(46, 10, NIGHT[4]).px(45, 15, NIGHT[3])
    cv.paste(one, 0, 0)
    cushion(cv, 14, 24, 8, 3, (BLUE[1], BLUE[2], BLUE[3]))
    cushion(cv, 40, 24, 8, 3, (RED[0], RED[1], RED[2]))
    return ink(cv)


def floatlamp(cv: Cv, cx: float, cy: float, r: float, k: int, line: str | None = INK) -> None:
    """그물을 씌운 유리 부표 속에 불을 켠 집어등"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / r, (y - cy) / r
    d = np.hypot(nx, ny)
    core = np.hypot(nx * 0.9 + (0.10 if k else -0.05), ny - 0.12)
    lev = 5.0 - core * (3.3 if k else 4.9) - nx * 0.5
    one = like(cv)
    lay(one, np.clip(np.floor(lev), 0, 4), [FOX[1], BRASS[2], FIRE[3], FIRE[4], WHITE], d < 1)
    # 둥근 면을 감싼 그물코
    lon, lat = np.arcsin(np.clip(nx / np.sqrt(np.clip(1 - ny**2, 0.02, 1)), -1, 1)), np.arcsin(np.clip(ny, -1, 1))
    a, b = (lon + lat) * 1.45, (lon - lat) * 1.45
    knot = (np.abs(a - np.round(a)) < 0.8 / r) | (np.abs(b - np.round(b)) < 0.8 / r)
    lay(one, (d < 0.62).astype(float), [DIRT[1], FOX[1]], (d < 1) & knot)
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def lamp(k: int) -> Cv:
    """장대 끝에 매단 집어등"""
    cv = Cv(24, 54)
    mudbed(cv, 8, 52, 7, 5, 16410)
    one = like(cv)
    tube(one, [(9, 8, 1.6), (8, 30, 1.8), (7, 49, 2.0)], [DIRT[0], DIRT[1], DIRT[3], DIRT[4], PAPER[2]], 16401, 0.4)
    for yy in (18, 29, 40):
        one.rect(6, yy, 5, 1, DIRT[1]).rect(6, yy + 1, 3, 1, PAPER[2])
    over(cv, one)
    one = like(cv)
    tube(one, [(3, 10, 1.2), (9, 7, 1.5), (17, 5, 1.2)], [DIRT[0], DIRT[1], DIRT[3], DIRT[4]], 16402, 0.4)
    over(cv, one)
    sway = k
    cv.line([(16, 6), (15 + sway, 11)], PAPER[1])
    floatlamp(cv, 15 + sway, 18, 6.6, k)
    one = like(cv)
    one.rect(13 + sway, 10, 5, 2, BRASS[1]).rect(13 + sway, 10, 2, 1, BRASS[3])
    over(cv, one)
    for j, (dx, c) in enumerate(((0, PAPER[2]), (0, PAPER[1]), (1 - 2 * k, PAPER[2]), (1 - 2 * k, PAPER[0]))):
        cv.px(15 + sway + dx, 26 + j, c)
    return ink(cv)


def inkpot() -> Cv:
    """솥만 한 벼루. 먹물에 별이 비친다"""
    cv = Cv(46, 32)
    mudbed(cv, 23, 30, 21, 6, 16510)
    # 벼루의 몸
    x, y = mesh(cv.w, cv.h)
    one = like(cv)
    one.poly([(7, 12), (35, 12), (40, 21), (3, 21)], SLATE[3]).rect(3, 21, 38, 6, SLATE[2]).rect(3, 21, 38, 1, SLATE[4]).rect(4, 26, 36, 1, SLATE[1])
    one.line([(7, 12), (35, 12)], SLATE[5]).line([(7, 13), (3, 20)], SLATE[4]).rect(33, 22, 8, 5, SLATE[1])
    for px in (8, 32):
        one.rect(px, 27, 5, 2, SLATE[1])
    over(cv, one)
    one = like(cv)
    one.poly([(10, 14), (32, 14), (36, 19), (7, 19)], NIGHT[0])
    lay(one, x * 0, [BLUE[1]], alpha(one) & (y > 17))
    cv.paste(one, 0, 0)
    cv.rect(11, 16, 6, 1, NIGHT[4]).rect(13, 17, 3, 1, NIGHT[3]).px(22, 17, WHITE).dots([(27, 16), (18, 18), (24, 15)], STEEL[3])
    # 벼루 옆면에 새긴 물결
    for px in range(7, 31, 6):
        cv.line([(px, 24), (px + 1, 23), (px + 3, 24), (px + 4, 23)], SLATE[4])
    # 굵은 먹 토막과 걸쳐 놓은 큰 붓
    one = like(cv)
    one.poly([(24, 3), (29, 1), (36, 14), (31, 17)], HAIR[1]).poly([(29, 1), (31, 2), (38, 14), (36, 15)], HAIR[0]).line([(24, 3), (31, 16)], HAIR[3])
    one.line([(27, 6), (31, 13)], BRASS[2], 2).poly([(24, 3), (29, 1), (31, 2), (26, 4)], HAIR[2])
    over(cv, one)
    one = like(cv)
    tube(one, [(3, 4, 1.3), (13, 13, 1.5)], [LACQ[1], LACQ[2], LACQ[3], LACQ[4]], 16501, 0.2)
    tube(one, [(13, 13, 1.8), (17, 16, 2.4), (20, 18, 0.8)], [NIGHT[0], NIGHT[1], NIGHT[3]], 16502, 0.2)
    one.rect(2, 3, 2, 2, BRASS[2])
    over(cv, one)
    # 먹이 튄 자국
    cv.dots([(41, 19), (42, 19), (43, 23)], NIGHT[0])
    return ink(cv)


COVERS = [(BLUE[1], BLUE[2], BLUE[3]), (TEAL[0], TEAL[1], TEAL[2]), (RED[0], RED[1], RED[2]), (DIRT[1], PAPER[0], PAPER[2]), (PURPLE[1], PURPLE[2], PURPLE[3]), (NIGHT[2], NIGHT[3], NIGHT[4])]


def bookpile(cv: Cv, cx: float, foot: int, w: int, n: int, seed: int) -> int:
    """높이 쌓은 책. 권마다 비뚤고 두께가 다르다. 맨 위의 y를 돌려준다"""
    r = rng(seed)
    y = foot
    last = -1
    for i in range(n):
        k = int(r.integers(len(COVERS)))
        k = (k + 1) % len(COVERS) if k == last else k
        last = k
        lo, md, hi = COVERS[k]
        tall, half = int(r.integers(5, 8)), w / 2 + r.uniform(-2.5, 1.5)
        mid = cx + r.uniform(-2.0, 2.0)
        a, b = round(mid - half), round(mid + half)
        y -= tall
        one = like(cv)
        one.rect(a, y, b - a, tall, IVORY[2]).rect(a, y, b - a, 2, md).rect(a, y, b - a - 4, 1, hi).rect(a, y + tall - 1, b - a, 1, lo)
        for q in range(y + 3, y + tall - 1, 2):
            one.rect(a, q, b - a, 1, IVORY[1])
        if r.random() < 0.5:
            # 책등이 보이는 권. 다섯 군데를 꿰맨 실
            one.rect(a, y + 1, b - a, tall - 2, md).rect(a, y, b - a, 1, hi)
            for px in range(a + 3, b - 2, max(4, (b - a) // 5)):
                one.rect(px, y + 1, 1, tall - 2, IVORY[3])
            one.rect(b - 3, y + 1, 3, tall - 1, lo)
        over(cv, one)
    return y


def bucket(cv: Cv, cx: float, foot: float, hw: float, tall: float, drip: bool = True) -> None:
    """엎어 놓은 나무 물동이. 바닥이 위로 왔다"""
    x, y = mesh(cv.w, cv.h)
    q = np.clip((foot - y) / tall, 0, 1)
    half = hw * (1 - 0.20 * q)
    s = (x - cx) / half
    m = (np.abs(s) <= 1) & (y <= foot + np.sqrt(np.clip(1 - s**2, 0, 1)) * 2) & (y >= foot - tall)
    stave = np.floor((np.arcsin(np.clip(s, -1, 1)) / math.pi + 0.5) * 7)
    lev = 3.0 - s * 1.7 + (stave % 2) * 0.5 - (np.roll(stave, 1, 1) != stave) * 1.4
    paint(cv, lev, [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4], PAPER[2]], m)
    for at in (0.14, 0.74):
        band = m & (np.abs(q - at) < 1.3 / tall)
        lay(cv, np.clip(np.floor(2 - s * 1.4), 0, 3), [HAIR[0], STEEL[1], STEEL[2], STEEL[3]], band)
    one = like(cv)
    one.oval(round(cx - hw * 0.8), round(foot - tall - 2), round(hw * 1.6) + 1, 5, DIRT[4]).oval(round(cx - hw * 0.55), round(foot - tall - 1), round(hw * 1.1) + 1, 3, DIRT[3])
    over(cv, one)
    if drip:
        for dx, j in ((-0.5, 3), (0.35, 5)):
            px = round(cx + hw * dx)
            cv.rect(px, round(foot) + 1, 1, j - 1, BLUE[4]).px(px, round(foot) + j, WHITE)


def conch(cv: Cv, cx: float, top: float, foot: float, wide: float, seed: int) -> None:
    """등받이가 된 커다란 소라. 나선 층마다 어깨에 혹이 돋았다"""
    x, y = mesh(cv.w, cv.h)
    # 층이 기울어야 양파나 종이 아니라 소라로 보인다
    ty = y + (x - cx) * 0.17
    ends = [0.0, 0.07, 0.15, 0.25, 0.38, 1.0]
    rad = [0.02, 0.13, 0.24, 0.40, 0.62, 1.0]
    t = np.clip((ty - top) / (foot - top), 0, 1)
    k = np.clip(np.searchsorted(ends, t, side="right") - 1, 0, 4)
    e, rr = np.array(ends), np.array(rad)
    w = (t - e[k]) / (e[k + 1] - e[k])
    # 층마다 어깨가 벌어졌다가 이음매에서 잘록해진다
    belly = np.where(k < 4, np.interp(w, [0, 0.45, 0.8, 1], [0.0, 0.8, 1.06, 0.96]), np.interp(w, [0, 0.16, 0.4, 0.75, 1], [0.0, 0.86, 1.0, 0.86, 0.55]))
    half = wide * (rr[k] + (rr[k + 1] - rr[k]) * belly)
    s = (x - cx) / np.maximum(half, 1)
    m = (np.abs(s) <= 1) & (ty >= top) & (y <= foot)
    n = fbm(x, y, 6, 5, seed, 3) - 0.5
    ridge = np.sin(w * np.where(k < 4, 9, 46)) * 0.45
    lev = 3.9 - s * 1.5 - np.abs(s) ** 3 * 0.8 + ridge + n * 1.4 - np.exp(-((w - 0.0) * np.where(k < 4, 5, 18)) ** 2) * 2.2
    # 세로로 번진 밤색 불꽃무늬
    flame = np.sin(np.arcsin(np.clip(s, -1, 1)) * 6.5 + k * 1.7 + w * 1.3) + n * 1.6
    lev = np.where(flame > 0.72, lev - 1.7, lev)
    paint(cv, lev, CONCH, m)
    # 어깨의 혹
    for q in range(1, 5):
        at = e[q] + (e[q + 1] - e[q]) * (0.55 if q < 4 else 0.17)
        hw = wide * (rad[q] + (rad[q + 1] - rad[q]) * (0.9 if q < 4 else 0.88))
        cnt = 3 + q
        for i in range(cnt):
            a = (-0.94 + 1.88 * i / (cnt - 1)) * math.pi / 2
            px = cx + math.sin(a) * hw
            py = top + at * (foot - top) - (px - cx) * 0.17
            r_ = (1.3 + q * 0.95) * (0.62 + 0.38 * math.cos(a))
            ball(cv, px, py - 1, r_ * 1.15, r_, CONCH[1:], seed + q * 10 + i, 0.3 - math.sin(a) * 1.2, 0.2, DIRT[2])


def seat() -> Cv:
    """소라 서안. 왕이 가운데 아래를 거의 다 가리므로 볼 것은 위와 양옆 높은 데에 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    mid = 79
    mudbed(cv, mid, 140, 76, 12, 16610)
    conch(cv, mid, 3, 126, 60, 16601)
    # 소라의 입. 속에 켠 등불이 진줏빛 벽에 번진다
    mx, my, rx, ry = 82, 86, 43, 40
    n = fbm(x, y, 10, 8, 16602, 2) - 0.5
    lipd = np.hypot((x - mx) / rx, (y - my) / ry) + n * 0.05
    one = like(cv)
    # 테를 같은 폭으로 나누면 구명 튜브로 보인다. 안으로 말리는 매끈한 입술에 주름은 드문드문 가늘게만 둔다
    ang = np.arctan2(y - my, x - mx)
    fold = np.exp(-((((ang * 9 / math.pi + n * 0.9) % 1) - 0.5) * 9) ** 2) * (lipd < 0.97)
    lay(one, clean(np.clip(np.floor(3.3 - (x - mx) / rx * 1.1 - (y - my) / ry * 0.9 - np.abs(lipd - 0.93) * 6 - fold * 1.3), 0, 4), 1), [ROSE[1], ROSE[2], GLOW, IVORY[3], WHITE], lipd < 1)
    over(cv, one, LACQ[0])
    core = np.hypot((x - mx) / (rx * 0.84), (y - my) / (ry * 0.84)) + n * 0.05
    # 안쪽 벽은 왼쪽 아래의 등불로 말려 들어간다. 속으로 갈수록 중심이 옮겨 가야 과녁이 아니라 굴로 보인다
    lev = np.full(x.shape, 0.0)
    for k in range(5):
        s = 1 - k * 0.19
        cx_, cy_ = mx - (1 - s) * 20, my + (1 - s) * 14
        a2 = np.arctan2(y - cy_, x - cx_)
        ring = np.hypot((x - cx_) / (rx * 0.84 * s), (y - cy_) / (ry * 0.84 * s)) + n * 0.10
        # 겹마다 오른쪽 위 턱이 빛을 받고 그 바로 안은 그늘진다
        lit = np.clip(np.cos(a2 + 0.75), 0, 1)
        lev = np.where(ring < 1, 1.3 + k * 0.85 + lit * np.clip((ring - 0.72) * 4.5, 0, 1.1) - (1 - lit) * np.clip((ring - 0.8) * 5, 0, 1.0), lev)
    lay(cv, clean(np.clip(np.floor(lev + n * 0.9), 0, 5), 3), [LACQ[1], FOX[0], FOX[1], FOX[2], FIRE[3], BRASS[3]], core < 1)
    # 불빛의 까닭이 되는 집어등을 줄에 매달아 둔다
    cv.rect(65, 58, 1, 25, LACQ[0]).rect(66, 57, 1, 26, PAPER[2])
    floatlamp(cv, 66, 93, 9, 1, LACQ[0])
    cv.rect(63, 82, 7, 3, LACQ[0]).rect(64, 82, 5, 2, BRASS[1]).rect(64, 82, 2, 1, BRASS[3])
    # 낮고 긴 서안
    one = like(cv)
    one.poly([(12, 112), (145, 112), (154, 122), (3, 122)], LACQ[2]).poly([(12, 112), (145, 112), (147, 114), (10, 114)], LACQ[3]).rect(3, 122, 152, 9, LACQ[1]).rect(3, 122, 152, 1, LACQ[4]).rect(3, 130, 152, 1, LACQ[0])
    for px in (6, 40, 108, 142):
        one.poly([(px, 131), (px + 10, 131), (px + 8, 138), (px + 2, 138)], LACQ[1]).rect(px + 1, 131, 2, 6, LACQ[2])
    over(cv, one)
    for px in range(12, 146, 12):
        # 자개로 박은 물결
        cv.grid(px, 124, ["..ab....", ".a..b..a", "a....bb."], {"a": TEAL[3], "b": PURPLE[4]})
    for px in (3, 151):
        cv.rect(px, 122, 4, 4, BRASS[2]).rect(px, 122, 2, 1, BRASS[3])
    # 양옆의 책 더미. 오른쪽이 낮고 그 위에 물동이가 엎어져 있다
    a = bookpile(cv, 19, 120, 27, 14, 16620)
    b = bookpile(cv, 139, 120, 27, 11, 16631)
    bucket(cv, 139, b - 1, 12, 17)
    # 왼쪽 더미 위의 벼루와 붓
    one = like(cv)
    one.poly([(9, a - 5), (26, a - 5), (29, a - 1), (6, a - 1)], SLATE[3]).rect(6, a - 2, 24, 2, SLATE[1]).line([(9, a - 5), (26, a - 5)], SLATE[5]).poly([(11, a - 4), (24, a - 4), (25, a - 2), (10, a - 2)], NIGHT[0])
    over(cv, one)
    one = like(cv)
    tube(one, [(27, a - 21, 1.3), (20, a - 8, 1.5)], [LACQ[1], LACQ[2], LACQ[3], LACQ[4]], 16640, 0.2)
    tube(one, [(20, a - 9, 2.0), (18, a - 6, 2.3), (17, a - 3, 0.8)], [NIGHT[0], NIGHT[1], NIGHT[3]], 16641, 0.2)
    over(cv, one)
    # 벌서는 자리에 엎어 둔 물동이와 흘린 물
    for px, foot, hw, tall in ((14, 135, 11, 15), (146, 135, 10, 14)):
        one = like(cv)
        one.oval(px - 13, foot - 1, 26, 7, NIGHT[4]).oval(px - 9, foot + 1, 16, 4, STEEL[3])
        over(cv, one, PURPLE[1])
        bucket(cv, px, foot, hw, tall, False)
    star(cv, 61, 39, (FIRE[1], FIRE[2]))
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"sled": sled(), "traps": traps(), "nets": nets(), "desks": desks(), "lamp0": lamp(0), "lamp1": lamp(1), "inkpot": inkpot(), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

SEA = 78   # 수평선
FLAT = 88  # 물 빠진 갯벌이 시작되는 줄
BOATS = [(14, 9), (58, 12), (96, 8), (132, 11), (164, 7), (314, 7), (350, 12), (388, 8), (424, 11), (466, 9)]


def sky(cv: Cv) -> None:
    """비가 막 그친 하늘. 은하수가 비스듬히 흐르고 수평선에 집어등 불빛이 번진다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 70, 7, 17001, 3) - 0.5
    v = y + n * 16
    lay(cv, clean(np.where(y < 4, 0, sum((v > c).astype(float) for c in (12, 28, 46, 60, 69))), 3), [NIGHT[0], NIGHT[1], BLUE[0], BLUE[1], PURPLE[1], PURPLE[2]], y < SEA + 2)
    # 은하수
    axis = 64 - x * 0.16 + 9 * np.sin(x * 0.017 + 0.6)
    band = 1 - np.abs(y - axis) / (12 + 5 * np.sin(x * 0.03)) + (fbm(x, y, 22, 9, 17002, 3) - 0.5) * 2.0 - np.clip((17 - y) / 12, 0, 1) * 1.5
    lay(cv, clean((band > 0.62).astype(float) + (band > 0.98), 3), [BLUE[1], NIGHT[3], NIGHT[4]], clean(((band > 0.30) & (y > 5) & (y < SEA - 6)).astype(float), 3) > 0)
    r = rng(17003)
    for _ in range(190):
        sx, sy = int(r.integers(0, BW)), int(r.integers(4, SEA - 8))
        c = [NIGHT[4], BLUE[3], STEEL[3], STEEL[4], PURPLE[3]][int(r.integers(5))]
        if band[sy, sx] > 0.2 or r.random() < 0.45:
            cv.px(sx, sy, c)
    for sx, sy in ((34, 14), (92, 26), (128, 9), (352, 14), (398, 30), (446, 11), (326, 34), (66, 44)):
        cv.dots([(sx - 1, sy), (sx + 1, sy), (sx, sy - 1), (sx, sy + 1)], BLUE[3]).px(sx, sy, WHITE)


def sea(cv: Cv) -> None:
    """먼 바다와 집어등을 켠 배들의 줄"""
    x, y = mesh(BW, BH)
    glow = np.zeros(x.shape)
    for bx, s in BOATS:
        glow = np.maximum(glow, 1 - np.hypot((x - bx) / (s * 3.6), (y - SEA + 5) / (s * 1.5)))
    glow += (fbm(x, y, 18, 2.2, 17011, 3) - 0.5) * np.minimum(0.7, glow * 2)
    up = (y < SEA) & (y > 20)
    lay(cv, clean((glow > 0.46).astype(float) + (glow > 0.70), 3), [PURPLE[2], ROSE[0], ROSE[1]], clean((up & (glow > 0.18)).astype(float), 3) > 0)
    n = fbm(x, y, 16, 1.4, 17012, 2)
    lay(cv, clean(np.clip(np.floor(1.2 + (n - 0.5) * 3.2), 0, 2), 1), [BLUE[0], NIGHT[2], NIGHT[3]], (y >= SEA) & (y < FLAT + 4))
    cv.rect(0, SEA, BW, 1, NIGHT[4])
    r = rng(17013)
    for bx, s in BOATS:
        # 물에 비친 불빛은 아래로 갈수록 흐트러진다
        for j in range(SEA + 1, FLAT + 3):
            half = s * (0.75 - (j - SEA) * 0.03) * r.uniform(0.35, 1.0)
            cv.rect(round(bx - half + r.uniform(-1, 1)), j, max(2, round(half * 2)), 1, [FIRE[4], FIRE[3], FOX[2]][min(2, (j - SEA) // 4)])
        one = Cv(s * 2 + 5, 15)
        c = s + 2
        one.poly([(c - s, 9), (c + s, 9), (c + s - 3, 13), (c - s + 3, 13)], NIGHT[0]).rect(c - 2, 5, 5, 4, NIGHT[1]).rect(c, 1, 1, 8, NIGHT[0])
        one.line([(c - s + 1, 6), (c, 2), (c + s - 1, 6)], HAIR[1])
        for q in range(-s + 2, s, 3):
            yy = 6 - round((1 - abs(q) / s) * 3) + 1
            one.rect(c + q, yy, 2, 2, WHITE).px(c + q, yy + 2, FIRE[3]).px(c + q + 1, yy + 2, FIRE[3])
        paste_in(cv, one, bx - c, SEA - 12)


def creek(x: np.ndarray, y: np.ndarray, base: float, amp: float, freq: float, ph: float, wide: float) -> np.ndarray:
    """굽이치며 먼 바다로 이어지는 물골. 물 안이면 음수이고 값은 물가에서 떨어진 거리다"""
    d = np.maximum(y - (SEA + 5), 0.5)
    lg = np.log(d)
    mid = 240 + d * (base + amp * np.sin(freq * lg + ph)) + base * 26
    slope = np.abs(amp * np.sin(freq * lg + ph) + amp * freq * np.cos(freq * lg + ph) + base)
    # 옆으로 누워 흐르는 자리는 물골의 폭이 세로로 재어진다
    return np.abs(x - mid) / np.sqrt(1 + slope**2) - np.maximum(d * wide, 1.2)


def waters() -> np.ndarray:
    x, y = mesh(BW, BH)
    wob = (fbm(x, y, 14, 5, 17021, 3) - 0.5) * 5
    out = np.full(x.shape, 99.0)
    for q in ((-1.55, 0.40, 3.4, 0.4, 0.125), (1.52, 0.42, 3.2, 2.6, 0.125), (-3.6, 0.9, 3.6, 1.8, 0.11), (3.5, 0.9, 3.5, 0.2, 0.11), (-0.75, 0.9, 4.2, 3.4, 0.05), (0.8, 0.9, 4.0, 5.2, 0.05)):
        w = creek(x, y, *q)
        # 가운데로 드는 가는 물골은 싸움터에 닿기 전에 스민다
        if abs(q[0]) < 1:
            w = w + np.clip(y - 104, 0, 99) * 0.5
        out = np.minimum(out, w + wob * np.clip((y - 84) / 60, 0.1, 1))
    # 멀리 겹겹이 누운 물웅덩이. 가까워질수록, 가운데로 올수록 드물다
    d = np.maximum(y - 74, 1)
    n = fbm((x - 240) / d * 30, 900 / d, 58, 10, 17022, 2)
    lie = n + np.clip((116 - y) / 40, -1, 0.75) * 0.15 - np.clip(1 - np.abs(x - 240) / 130, 0, 1) * 0.10
    return np.minimum(out, (0.70 - lie) * 34)


def ground(cv: Cv) -> np.ndarray:
    """물 빠진 갯벌. 물골마다 하늘이 비친다"""
    x, y = mesh(BW, BH)
    wet = waters()
    land = y >= FLAT + np.round((fbm(x, x * 0, 26, 9, 17031, 2) - 0.5) * 3)
    d = np.maximum(y - 60, 1)
    u, v = (x - 240) / d * 100, 9000 / d
    n = fbm(u, v, 26, 3.4, 17032, 3)
    m2 = fbm(u, v, 17, 1.7, 17033, 3)
    far = np.clip((112 - y) / 24, 0, 1)
    # 싸우는 가운데는 조용히 두고, 보랏빛은 덩어리가 아니라 가는 결로만 눕힌다
    mid_ = np.clip(1.25 - np.hypot((x - 240) / 190, (y - 172) / 70), 0, 1)
    lay(cv, clean((n + far * 0.10 > 0.615).astype(float), 3), [IVORY[0], STEEL[1]], land)
    streak = fbm(u, v, 13, 0.9, 17037, 2)
    lay(cv, x * 0, [PURPLE[2]], clean((land & (streak + far * 0.05 - mid_ * 0.05 > 0.72)).astype(float), 1) > 0)
    lay(cv, x * 0, [STEEL[1]], clean((land & (m2 - mid_ * 0.03 > 0.70)).astype(float), 2) > 0)
    # 양옆과 앞자락은 한 단계 어둡다
    side = np.clip(np.abs(x - 240) / 240, 0, 1) ** 3 * 0.8 + np.clip((y - 214) / 26, 0, 1) * 0.35 + (n - 0.5) * 0.9
    lay(cv, clean((side > 0.72).astype(float), 3), [STEEL[1], STEEL[0]], clean((land & (side > 0.42)).astype(float), 3) > 0)
    # 젖은 윤기. 멀수록 늘고 싸우는 가운데는 준다
    sheen = fbm(u, v, 21, 1.5, 17034, 3) + far * 0.07 - mid_ * 0.05
    lay(cv, x * 0, [NIGHT[4]], clean((land & (sheen > 0.725) & (wet > 3)).astype(float), 2) > 0)
    near = np.clip((y - 84) / 50, 0.25, 2.2)
    pool = land & (wet < 0)
    # 물골의 둑: 물 위쪽은 깎인 벽이 어둡고, 아래쪽 턱은 물기를 머금어 빛난다
    # 한 빛깔로 두르면 띠를 두른 것처럼 보여 둑의 높이를 흔들고 두 단으로 나눈다
    bank = 0.45 + fbm(x, y, 9, 40, 17038, 2) * 1.1
    for deep_, c in ((6, STEEL[2]), (5, HAIR[2]), (3, PURPLE[1])):
        for k in range(1, deep_ + 1):
            up_ = np.zeros_like(pool)
            up_[:-k] = pool[k:]
            lay(cv, x * 0, [c], land & up_ & ~pool & (k <= deep_ * bank * np.clip((y - 84) / 90, 0.15, 1)))
    for k in range(1, 3):
        dn = np.zeros_like(pool)
        dn[k:] = pool[:-k]
        lay(cv, x * 0, [STEEL[2] if k == 1 else STEEL[1]], land & dn & ~pool & (n > 0.40))
    rip = fbm(x, y, 16, 1.8, 17035, 2)
    # 물가는 밝고 깊은 가운데는 밤하늘을 담는다
    lev = 2.2 - np.clip(-wet / (3.4 * near), 0, 1.6) + (rip - 0.5) * 1.4 + far * 1.2
    lay(cv, clean(np.clip(np.floor(lev + 0.35), 0, 3), 2), [BLUE[1], NIGHT[3], NIGHT[4], STEEL[3]], pool)
    lay(cv, x * 0, [STEEL[3]], pool & (wet > -1.1 * np.clip(near, 0.7, 1.4)) & (rip > 0.36))
    # 비친 집어등과 별
    r = rng(17036)
    for bx, s in BOATS:
        for j in range(FLAT, 132):
            q = round(bx + r.uniform(-1.5, 1.5) * (1 + (j - FLAT) * 0.05))
            wd = int(r.integers(2, 6))
            if r.random() < 0.72 - (j - FLAT) * 0.010 and 0 <= q < BW - wd and pool[j, q:q + wd].all():
                cv.rect(q, j, wd, 1, FIRE[3] if j < 108 else BRASS[2])
    deep = wet < -2.6 * near
    for _ in range(900):
        sx, sy = int(r.integers(2, BW - 2)), int(r.integers(94, BH - 2))
        if pool[sy, sx] and deep[sy, sx] and r.random() < 0.55:
            big = sy > 130 and r.random() < 0.3
            if big:
                cv.rect(sx - 1, sy, 3, 1, BLUE[4]).px(sx, sy - 1, BLUE[3]).px(sx, sy + 1, BLUE[3])
            cv.px(sx, sy, WHITE if big else STEEL[4])
    return wet


def teacher() -> Cv:
    """창호지에 비친 먹물 선생. 다리마다 책과 붓을 들고 회초리로 짚는다"""
    cv = Cv(74, 50)
    c, lit = PURPLE[0], ROSE[0]
    # 다리
    for pts in ([(37, 38, 5), (24, 42, 4), (14, 34, 3.4), (13, 24, 2.6)], [(37, 38, 5), (50, 42, 4), (60, 34, 3.4), (62, 25, 2.6)], [(36, 40, 5), (22, 48, 4), (10, 45, 3), (6, 40, 2.2)],
                [(38, 40, 5), (52, 48, 4), (64, 45, 3), (68, 40, 2.2)], [(34, 42, 5), (28, 49, 4)], [(40, 42, 5), (46, 49, 4)]):
        tube(cv, pts, [c, c], 1, 0)
    cv.oval(23, 9, 28, 27, c).rect(28, 30, 18, 12, c)
    # 유건
    cv.poly([(22, 15), (26, 5), (33, 1), (42, 1), (48, 5), (52, 15), (56, 20), (50, 18), (37, 16), (24, 18), (18, 20)], c)
    # 돋보기. 등불이 되비쳐 둥글게 빛난다
    for px in (29, 39):
        cv.oval(px, 20, 8, 8, BRASS[3]).oval(px + 1, 21, 6, 6, c).rect(px + 2, 22, 2, 2, FIRE[4])
    cv.rect(37, 23, 2, 1, BRASS[3]).line([(33, 31), (41, 31)], lit)
    # 회초리, 붓, 책
    cv.line([(13, 25), (3, 3)], c, 2).line([(62, 27), (66, 8)], c, 2).poly([(64, 8), (69, 8), (68, 1), (66, 0)], c)
    cv.poly([(0, 34), (6, 36), (12, 34), (12, 41), (6, 43), (0, 41)], c).line([(6, 36), (6, 42)], FIRE[3])
    cv.poly([(64, 36), (71, 36), (72, 41), (64, 41)], c)
    return cv


def pupil(cv: Cv, cx: int, foot: int, kind: int, c: str) -> None:
    """창에 비친 글동무의 뒤통수. 낙지, 짱뚱어, 농게, 소라게"""
    rows = [["..kkk..", ".kkkkk.", ".kkkkk.", ".kkkkk.", "kkkkkkk", "kkkkkkk"], ["kk...kk", "kkk.kkk", ".kkkkk.", "kkkkkkk", "kkkkkkk", "kkkkkkk"],
            ["k.....k", "k..k..k", ".k.k.k.", "kkkkkkk", "kkkkkkk", ".kkkkk."], ["...k...", "..kkk..", ".kkkkk.", "kkkkkkk", "kkkkkkk", "kkkkkkk"]][kind % 4]
    cv.grid(cx - 3, foot - 5, rows, {"k": c})


def scolded(cv: Cv, x: int, foot: int, kind: int) -> None:
    """마루 끝에서 물동이를 머리 위로 들고 벌서는 아이. 13x19"""
    body = [(BLUE[1], BLUE[2], BLUE[3]), (PURPLE[1], PURPLE[2], PURPLE[4]), (TEAL[0], TEAL[1], TEAL[2]), (ROSE[0], ROSE[1], ROSE[2])][kind % 4]
    one = Cv(15, 21)
    lo, md, hi = body
    # 두 팔을 번쩍 들었고 머리와 몸 사이가 잘록하다
    one.rect(1, 6, 2, 5, md).rect(12, 6, 2, 5, lo).rect(2, 10, 2, 2, md).rect(11, 10, 2, 2, lo)
    one.oval(3, 7, 9, 8, md).oval(3, 7, 7, 5, hi).rect(4, 14, 7, 4, IVORY[2]).rect(8, 14, 3, 4, IVORY[1]).rect(4, 16, 7, 1, RED[2]).rect(4, 18, 2, 1, lo).rect(9, 18, 2, 1, lo)
    if kind == 0:
        one.rect(12, 12, 2, 4, BLUE[3]).px(13, 11, BLUE[3])
    elif kind == 2:
        one.rect(12, 5, 2, 3, RED[2]).rect(0, 5, 3, 4, RED[2]).px(0, 5, RED[3])
    one.outline()
    one.rect(4, 9, 3, 3, WHITE).rect(8, 9, 3, 3, WHITE).px(5, 11, INK).px(9, 11, INK).rect(6, 13, 3, 1, INK)
    pail = like(one)
    pail.rect(2, 1, 11, 5, DIRT[2]).rect(2, 1, 11, 1, BLUE[4]).rect(2, 2, 4, 4, DIRT[3]).rect(2, 4, 11, 1, STEEL[2])
    over(one, pail)
    one.paste(pail.outline(), 0, 0)
    one.px(1, 7, BLUE[4]).px(0, 9, WHITE)
    paste_in(cv, one, x - 7, foot - 19)


def school(cv: Cv) -> None:
    """말뚝 위에 선 작은 서당. 창마다 불을 밝혔다"""
    cx, deck = 240, 98
    x, y = mesh(BW, BH)
    # 말뚝과 엇댄 버팀목
    one = like(cv)
    for px in (-86, -58, -30, 30, 58, 86):
        tube(one, [(cx + px, deck, 2.6), (cx + px, 116 - abs(px) * 0.03, 2.8)], WOOD[:5], 17100 + px, 0.6)
    for a, b in ((-86, -58), (58, 86)):
        one.line([(cx + a, 113), (cx + b, 102)], ROCK[2], 2)
    over(cv, one)
    # 벽과 창
    wall = like(cv)
    wall.rect(cx - 70, 40, 141, 54, DIRT[1])
    n = fbm(x, y, 9, 2, 17110, 2)
    lay(wall, (n > 0.55).astype(float), [DIRT[1], DIRT[2]], alpha(wall))
    over(cv, wall)
    # 가운데 큰 창과 왕의 그림자
    glow = 1 - np.hypot((x - cx) / 44, (y - 72) / 30) + (fbm(x, y, 10, 6, 17111, 2) - 0.5) * 0.25
    big = (np.abs(x - cx) <= 37) & (y >= 41) & (y <= 93)
    lay(cv, clean(np.clip(np.floor(glow * 4 + 0.6), 0, 3), 3), [FOX[2], FIRE[3], BRASS[3], FIRE[4]], big)
    for px in (-25, -12, 12, 25):
        cv.rect(cx + px, 41, 1, 53, FOX[2])
    for yy in (47, 58, 70, 82):
        cv.rect(cx - 37, yy, 75, 1, FOX[2])
    cv.paste(teacher(), cx - 37, 45)
    for px in (cx - 40, cx + 38):
        cv.rect(px, 40, 3, 55, DIRT[3]).rect(px + 2, 40, 1, 55, DIRT[0]).rect(px - 1, 40, 1, 55, INK)
    # 양옆 창으로 글 읽는 아이들
    for side in (-1, 1):
        a = cx + side * 55 - 13
        lay(cv, clean(np.clip(np.floor(2.6 - np.abs(x - a - 13) / 12 - np.abs(y - 72) / 14), 0, 2), 2), [FOX[2], FIRE[3], BRASS[3]], (x >= a) & (x < a + 27) & (y >= 54) & (y < 86))
        for k in range(1, 4):
            cv.rect(a + k * 7 - 1, 54, 1, 32, DIRT[2])
        for yy in (62, 70, 78):
            cv.rect(a, yy, 27, 1, DIRT[2])
        for k, px in enumerate((5, 13, 21)):
            pupil(cv, a + px, 85, k + (side > 0) * 2, PURPLE[0])
        cv.d.rectangle((a - 1, 53, a + 27, 86), outline=INK)
        cv.d.rectangle((a - 2, 52, a + 28, 87), outline=DIRT[3])
    for px in (cx - 72, cx + 70):
        cv.rect(px, 40, 4, 55, DIRT[2]).rect(px, 40, 1, 55, DIRT[4]).rect(px + 3, 40, 1, 55, DIRT[0])
    # 마루
    one = like(cv)
    one.poly([(cx - 88, 93), (cx + 88, 93), (cx + 95, 98), (cx - 95, 98)], DIRT[3]).line([(cx - 88, 93), (cx + 88, 93)], DIRT[4]).rect(cx - 95, 98, 191, 4, DIRT[1]).rect(cx - 95, 98, 191, 1, PAPER[1])
    for k in range(-90, 91, 12):
        one.line([(cx + k * 0.94, 94), (cx + k, 97)], DIRT[2])
    over(cv, one)
    # 창에서 마루로 쏟아진 빛
    lay(cv, (y > 95).astype(float), [BRASS[3], BRASS[2]], (np.abs(x - cx) < 34 + (y - 93)) & (y >= 94) & (y < 98) & ((x + y) % 12 > 0))
    thatch(cv, cx)
    # 처마에 건 집어등
    for px, k in ((-84, 0), (84, 1)):
        cv.rect(cx + px, 40, 1, 7, PAPER[0])
        floatlamp(cv, cx + px, 52, 5.6, k)
    # 벌서는 아이들
    for px, k in ((-80, 0), (-64, 1), (66, 2), (81, 3)):
        scolded(cv, cx + px, 97, k)
    # 사다리
    one = like(cv)
    for px in (-9, 9):
        one.line([(cx + px, 99), (cx + round(px * 1.35), 117)], DIRT[3], 2)
    for j, yy in enumerate((103, 108, 113)):
        one.rect(cx - 9 - j, yy, 19 + j * 2, 2, DIRT[4]).rect(cx - 9 - j, yy + 1, 19 + j * 2, 1, DIRT[2])
    over(cv, one)


def thatch(cv: Cv, cx: int) -> None:
    """이엉을 얹은 지붕. 바닷바람에 날리지 않게 그물을 씌우고 돌을 매달았다"""
    x, y = mesh(BW, BH)
    top, foot = 14, 43
    s = (x - cx) / 100
    crest = top + np.abs(s) ** 3.2 * 26 + 2 * np.sin(x * 0.12)
    eave = foot - np.abs(s) ** 2 * 5 + (np.round(x) * 7 % 5) * 0.5
    t = np.clip((y - crest) / np.maximum(eave - crest, 1), 0, 1)
    m = (np.abs(s) <= 0.98) & (y >= crest) & (y <= eave)
    n = fbm(x + s * y * 0.6, y, 2.4, 9, 17120, 3) - 0.5
    lev = 3.4 - s * 1.0 - t * 1.6 + n * 3.0 - ((t * 3.4) % 1 > 0.86) * 1.3 + (t < 0.08) * 1.2
    paint(cv, lev, [HAIR[1], DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[3]], m)
    # 추녀 밑에 비친 창의 불빛
    lay(cv, x * 0, [FOX[2]], m & (y > eave - 1.6) & (np.abs(x - cx) < 74))
    for k in range(-7, 8):
        for q in range(foot - top + 1):
            yy = top + q
            px = cx + k * 13 * (0.86 + 0.14 * q / (foot - top))
            i = round(px)
            if 0 <= i < BW and m[yy, i]:
                cv.px(i, yy, PAPER[3] if q % 4 else DIRT[1])
    for q, w in ((0.34, 1), (0.68, 1)):
        band = m & (np.abs(t - q) < 0.018 * w)
        lay(cv, (np.round(x) % 5 == 0).astype(float), [PAPER[3], DIRT[1]], band)
    # 용마름의 소라
    one = Cv(26, 18)
    conch(one, 13, 2, 15, 8, 17125)
    over(cv, like(cv).paste(one, cx - 13, 2))


def outcrop(cv: Cv, flip: bool) -> None:
    """화면 양 끝의 굴 붙은 갯바위"""
    one = Cv(96, 176)
    w, h = one.w, one.h
    x, y = mesh(w, h)
    # 끝(x=0)에서 높고 안쪽으로 층층이 낮아진다
    seed = 17200 + flip * 50
    edge = np.interp(np.arange(w), [0, 14, 26, 34, 50, 58, 74, 88, 95], [26, 30, 40, 66, 78, 104, 120, 142, 175]) + (fbm(np.arange(w, dtype=float), np.zeros(w), 5, 5, seed, 2) - 0.5) * 9
    low = 146 + x * 0.10 + (fbm(x, x * 0, 9, 5, seed + 1, 2) - 0.5) * 7
    m = (y >= edge[None, :]) & (y <= low)
    r = rng(seed)
    _, _, f1, f2, dx, dy = worley(x / 21 + (fbm(x, y, 12, 12, seed + 2) - 0.5) * 0.6, y / 25 + (fbm(x, y, 12, 12, seed + 3) - 0.5) * 0.6, (r.random((9, 6)) - 0.5) * 0.8, (r.random((9, 6)) - 0.5) * 0.8)
    n = fbm(x, y, 8, 5, seed + 4, 3) - 0.5
    lev = 2.9 - dy * 3.4 + dx * 2.2 + n * 2.2 - (f2 - f1 < 0.07) * 2.7 + (y - edge[None, :] < 2) * 1.4
    lev = clean(np.clip(np.floor(lev), 0, 5), 2)
    lay(one, lev, CLIFF, m)
    # 앞에 선 집어등(81, 122)이 가까운 바위 면을 데운다
    warm = np.hypot((x - 81) / 30, (y - 124) / 36) + n * 0.7
    lay(one, np.clip(lev - 1 + (warm < 0.5), 0, 3), [HAIR[1], ROCK[1], ROCK[2], ROCK[3]], m & (warm < 0.95) & (lev > 0))
    # 굴은 물때 선 아래로 몰리고 무리를 짓는다. 고르게 흩으면 자갈을 박은 담으로 보인다
    herd = fbm(x, y, 20, 13, seed + 5, 2)
    pts: list[tuple[float, float, float]] = []
    for _ in range(1500):
        # 뒤집어 이은 자리에서 굴이 마주 보면 얼굴처럼 보이므로 화면 끝은 비우고 해초로 덮는다
        px, py = r.uniform(12, 90), r.uniform(60, 146)
        rad = r.uniform(3.4, 5.4) + (py - 60) / 86 * r.uniform(0, 2.6)
        i, j = int(px), int(py)
        if not m[j, i] or py - rad < edge[i] + 3 or py + rad > low[j, i] or herd[j, i] < 0.68 - (py - 60) / 86 * 0.24:
            continue
        if all(math.hypot(px - a, py - b) > (rad + c) * 0.70 for a, b, c in pts):
            pts.append((px, py, rad))
    for k, (px, py, rad) in enumerate(sorted(pts, key=lambda q: q[1])):
        oyster(one, px, py, rad, seed + 60 + k, 0.4 + 0.6 * (k % 3 == 0))
    # 바위 등에 늘어진 해초
    for i in range(0, 84, 2):
        t = float(edge[i])
        ln = r.uniform(5, 17) * (1 - i / 130)
        if r.random() < 0.82:
            frond(one, i, t - 1, ln, r.uniform(-0.05, 0.12), i, [LEAF[0], LEAF[1], GRASS[2], GRASS[4]])
    for k in range(26):
        ty = 44 + k * 3.4
        frond(one, r.uniform(-1, 11 + 3 * math.sin(k * 0.9)), ty, r.uniform(9, 17), r.uniform(-0.12, 0.1), k, [LEAF[0], LEAF[1], GRASS[2], GRASS[3]])
    one.outline()
    paste_in(cv, one.flip() if flip else one, BW - w if flip else 0, 14)


def standing(cv: Cv, one: Cv, x: int, foot: int) -> None:
    paste_in(cv, one, x - one.w // 2, foot - one.h + 1)


def lampglow(cv: Cv, pts: Sequence[tuple[int, int, float]]) -> None:
    """등불 아래 젖은 펄에 번진 빛"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 13, 2.2, 17301, 3) - 0.5
    d = np.full(x.shape, 9.0)
    for gx, gy, r in pts:
        d = np.minimum(d, np.hypot((x - gx) / r, (y - gy) / (r * 0.34)))
    d = d + n * 1.1
    lay(cv, clean((d < 0.55).astype(float) + (d < 0.22), 2), [HAIR[3], PAPER[0], BRASS[2]], clean(((d < 0.95) & (y > 104)).astype(float), 3) > 0)


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    sea(cv)
    ground(cv)
    lampglow(cv, [(240, 120, 70), (74, 168, 34), (408, 172, 34)])
    school(cv)
    outcrop(cv, False)
    outcrop(cv, True)
    for one, px, foot in ((inkpot(), 26, 183), (lamp(0), 74, 170), (nets(), 30, 237), (lamp(1).flip(), 407, 174), (traps(), 450, 190), (sled(), 446, 234)):
        standing(cv, one, px, foot)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
WAY = {(5, 6), (5, 7), (5, 8), (6, 8), (6, 9), (5, 9), (6, 6), (6, 7), (6, 10), (6, 11), (6, 12), (5, 10), (5, 11), (5, 12)} | {(i, j) for i in range(7, 15) for j in (6, 9)} | {(13, 7), (13, 8), (14, 7), (14, 8), (14, 10), (14, 11), (14, 12)}


def mob(k: int) -> Image.Image:
    # 이 사냥터의 몹이 아직 없으면 있는 몹을 세운다
    if (OUT / f"mobs_{ID}.png").exists():
        return cell(f"mobs_{ID}.png", 0, (0, 1, 4, 6, 5)[k % 5], 48, 48)
    return cell("mobs_frogpond.png", 0, k % 4, 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리"""
    who = "inkmaster" if (SHEETS / "boss_inkmaster.json").exists() and (OUT / "boss_inkmaster.png").exists() else "imugi"
    box = json.loads((SHEETS / f"boss_{who}.json").read_text(encoding="utf-8"))
    return cell(f"boss_{who}.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(17900)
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
        ("seat", 11, 3), ("nets", 5, 3), ("lamp0", 7, 3), ("traps", 15, 5), ("lamp1", 16, 7), ("desks", 4, 6), ("inkpot", 15, 9), ("sled", 4, 9), ("desks", 12, 9), ("traps", 8, 9), ("lamp0", 8, 5), ("sled", 12, 10))]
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
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((1, 262, 150), (2, 254, 196), (0, 268, 230))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 길, 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 8), rng(17950)
    for j in range(8):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 11 else f"{ID}_path{r.integers(4)}" if i < 16 else f"{ID}_top{r.integers(2)}"], i * T, j * T)
    return cv


def wide_bg(back: Cv) -> Cv:
    """넓은 화면에서 좌우로 뒤집어 이어 붙인 모습"""
    cv, half, q = Cv(BW * 2, BH), back.flip(), BW // 2
    cv.paste(half.im.crop((q, 0, BW, BH)), 0, 0).paste(back, q, 0).paste(half.im.crop((0, 0, q, BH)), q + BW, 0)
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
PROP_SIZES = {"sled": (48, 26), "traps": (50, 40), "nets": (54, 52), "desks": (54, 30), "lamp0": (24, 54), "lamp1": (24, 54), "inkpot": (46, 32), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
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
