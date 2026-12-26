"""지네 굴(centden)의 타일, 소품, 전투 배경을 그린다. 푸른 구들돌이 켜켜이 쌓인 골짜기에 짚신 가게가 들어선 저잣거리.

실행: python3 tools/art/place_centden.py [미리보기 폴더]
- 출력: public/assets/의 tiles_centden·props_centden(png, json)과 bg_centden.png
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, Cv, atlas, preview, save
from place_molehill import OIL, ball, over
from region_goblin import cell, shade_oval
from world import (BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, gate, glow_at, ground_uv, ink, lay, lumps, mesh,
                   paste_in, rng, rock_field, spots, tile_noise)

ID = "centden"
ROCK, HAIR, DIRT, LACQ, FOX = PAL["rock"], PAL["hair"], PAL["dirt"], PAL["lacquer"], PAL["fox"]
STEEL, NIGHT, LEAF, TEAL = PAL["steel"], PAL["night"], PAL["leaf"], PAL["teal"]
PAPER, IVORY, BRASS, FIRE, RED, BLUE = PAL["paper"], PAL["ivory"], PAL["brass"], PAL["fire"], PAL["red"], PAL["blue"]

# 구들돌. 잿빛 돌과 푸른 돌을 섞어 쌓는다. 어두운 색에서 밝은 색 순서
GREY = [NIGHT[0], NIGHT[1], STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
AZURE = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4], STEEL[3]]
MOSS = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
WOOD = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
STRAW = [DIRT[1], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
WORN = [DIRT[0], DIRT[2], DIRT[3], DIRT[4], PAPER[2]]


# ---------------------------------------------------------------- 돌판과 짚신

def slab(cv: Cv, x0: int, y0: int, w: int, h: int, tone: float, seed: int, ramp: list[str] = GREY, ends: tuple[bool, bool] = (True, True),
         quiet: tuple[int, int] | None = None, wear: float = 1.0) -> None:
    """옆에서 본 넓적한 돌판. 윗모서리가 빛을 받고 밑은 그늘진다. ends는 양 끝을 깎을지, quiet는 결을 넣지 않을 칸의 범위 밖"""
    r = rng(seed, 77)
    lo, hi = quiet or (x0, x0 + w)
    nick = np.repeat(r.random(w // 3 + 2), 3)[:w] * wear
    for i in range(w):
        px = x0 + i
        calm = not lo <= px < hi
        a, b = y0, y0 + h
        if not calm:
            a += nick[i] > 0.86
            b -= nick[(i * 5 + 3) % w] > 0.80
        if ends[0]:
            a, b = a + (i == 0) + (i == 0 and h > 5), b - (i == 0)
        if ends[1]:
            a, b = a + (i == w - 1), b - (i == w - 1) - (i == w - 1 and h > 5)
        for j in range(a, b):
            k = j - a
            lev = 3.0 + tone - 0.9 * k / max(1, h - 1)
            lev += 1.25 if k == 0 else 0.35 if k == 1 and h > 4 else 0
            lev -= 1.2 if j == b - 1 and h > 3 else 0
            if ends[1]:
                lev -= 0.9 if i >= w - 2 else 0
            if ends[0] and i <= 1 and k:
                lev += 0.5
            cv.px(px, j, ramp[int(np.clip(math.floor(lev), 0, 5))])
    # 켜를 따라 난 결과 금
    for _ in range(max(1, w * h // 60)):
        a, ln = int(r.integers(lo + 1, max(lo + 2, hi - 5))), int(r.integers(3, 8))
        j = y0 + int(r.integers(2, max(3, h - 1)))
        if h > 4:
            cv.rect(a, j, min(ln, hi - 1 - a), 1, ramp[int(np.clip(2 + tone, 1, 4))])
    if h > 6 and hi - lo > 14:
        a = int(r.integers(lo + 4, hi - 5))
        cv.line([(a, y0 + 1), (a + 1, y0 + 3), (a, y0 + h - 2)], ramp[1])


def mossy(cv: Cv, x0: int, x1: int, y: int, seed: int, thick: float = 3.0, keep: float = 0.4, drip: float = 0.12) -> None:
    """돌판 윗모서리를 덮고 흘러내린 이끼"""
    x = np.arange(x0, x1)
    n = fbm(x[None, :].astype(float), x[None, :] * 0.0, 5, 9, seed, 2)[0]
    r = rng(seed, 5)
    for i, px in enumerate(x):
        d = round((n[i] - keep) * thick * 3)
        if d <= 0:
            continue
        d = min(d, round(thick)) + (int(r.integers(1, 4)) if r.random() < drip else 0)
        for j in range(d):
            cv.px(int(px), y + j, MOSS[3] if j == 0 and px % 4 else MOSS[2] if j < d * 0.6 else MOSS[1])


# 옆으로 누인 짚신. b는 코를 묶은 끈, k와 o는 신 안쪽의 그늘과 바닥. 코의 총은 결로, 끈은 끝까지 그어야 빵으로 보이지 않는다
SIDE = [
    "..lllbllllll..",
    ".lldlbkkkkkkl.",
    "lldldbkokokkml",
    "lldldbkkokokmd",
    ".mdmdbkokokkd.",
    "..mmmbmmmmmd..",
    "....dddddd....",
]
# 매달린 짚신. 코가 아래로 간다
HANG = [
    "..mlm..",
    ".lkkkm.",
    ".lkokd.",
    ".lokod.",
    "llkokmd",
    "lmokomd",
    "lbbbbbd",
    "lmdmdmd",
    "lldmdmd",
    ".lmdmd.",
    "..mmd..",
]
BANDS = [RED[2], IVORY[3], BLUE[3], RED[2], TEAL[2], PAPER[3]]
# 삼으로 삼은 미투리와 물들인 신을 섞어 짚빛만 되풀이되지 않게 한다
HEMP = [ROCK[1], IVORY[0], IVORY[1], IVORY[2], IVORY[3]]
DYED = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
# 가게 안쪽 그늘에 걸린 신
DIM = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
STRAWS = [STRAW, WORN, STRAW, HEMP, WORN, STRAW, DYED]


def shoe(cv: Cv, x: int, y: int, k: int, face: int = -1, hang: bool = False, ramp: list[str] | None = None, line: str = INK) -> None:
    """짚신 한 짝. face가 0보다 작으면 코가 왼쪽"""
    c = ramp or STRAWS[k % len(STRAWS)]
    rows = HANG if hang else SIDE
    if face > 0:
        rows = [row[::-1] for row in rows]
    one = Cv(cv.w, cv.h)
    one.grid(x, y, rows, {"l": c[4], "m": c[3], "d": c[1], "k": DIRT[0], "o": DIRT[2], "b": BANDS[k % len(BANDS)]})
    over(cv, one, line)


def big_shoe(cv: Cv, cx: float, cy: float, rx: float, ry: float) -> None:
    """간판만 한 짚신을 위에서 본 모습. 새끼를 가로로 엮은 바닥, 부챗살처럼 편 총, 붉은 코끈"""
    x, y = mesh(cv.w, cv.h)
    one = Cv(cv.w, cv.h)
    t = (y - cy) / ry
    wide = rx * np.sqrt(np.clip(1 - np.abs(t) ** 2.6, 0, 1)) * (1 - 0.16 * np.exp(-((t - 0.05) / 0.3) ** 2) + 0.05 * (t > 0.2))
    s = (x - cx) / np.maximum(wide, 0.1)
    body = (np.abs(s) < 1) & (np.abs(t) < 1)
    weave = ((np.floor(y) + (np.floor(x / 2) % 2)) % 3 == 0)
    lev = 3.3 - s * 0.9 - weave * 1.2
    lay(one, np.clip(lev, 0, 4), STRAW, body)
    # 발이 들어가는 자리
    hole = (np.abs(s) < 0.62) & (t > -0.72) & (t < 0.22)
    lay(one, np.where(weave, 0, 1), [DIRT[0], DIRT[1]], hole)
    # 코에서 갈라져 나온 총
    toe = (np.abs(s) < 0.7) & (t >= 0.10) & (t < 0.80)
    fan = np.floor((np.arctan2(x - cx, (cy + ry * 1.15) - y) + 2) * 9) % 2
    lay(one, np.where(fan > 0, 4, 1), STRAW, toe)
    lay(one, x * 0 + (s > 0.1), [RED[2], RED[1]], (np.abs(s) < 0.78) & (np.abs(t - 0.14) < 1.6 / ry))
    lay(one, x * 0, [RED[3]], (np.abs(s) < 0.3) & (np.abs(t - 0.14) < 0.8 / ry) & (s < 0))
    over(cv, one)


def bundle(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: list[str], dots: str | None = None, flat: float = 0.86) -> None:
    """보자기로 싸서 꼭대기를 묶은 봇짐"""
    one = Cv(cv.w, cv.h)
    x, y = mesh(cv.w, cv.h)
    ball(one, cx, cy, rx, ry, ramp, 0.06, flat)
    m = alpha(one)
    # 매듭에서 퍼지는 주름
    a = np.arctan2(x - cx, y - (cy - ry * 1.25))
    fold = (np.floor((a + 3) * 7) % 3 == 0) & (y < cy + ry * 0.25) & (y > cy - ry * 0.85)
    lay(one, x * 0, [ramp[max(0, len(ramp) // 2 - 1)]], m & fold)
    if dots:
        lay(one, x * 0, [dots], m & (np.floor(x) % 5 == 1) & ((np.floor(y) + np.floor(x / 5) % 2 * 2) % 5 == 2) & (y > cy - ry * 0.4) & (np.hypot((x - cx) / rx, (y - cy) / ry) < 0.85))
    over(cv, one)
    ears = Cv(cv.w, cv.h)
    if rx < 7.5:
        # 작은 봇짐에 귀를 세우면 새의 볏이나 불꽃으로 보인다. 매듭과 짧게 벌어진 두 끝만 둔다
        c, ty = round(cx), round(cy - ry)
        ears.rect(c - 3, ty - 2, 2, 1, ramp[-1]).rect(c - 3, ty - 1, 3, 1, ramp[-1]).rect(c + 2, ty - 2, 2, 1, ramp[-2]).rect(c + 1, ty - 1, 3, 1, ramp[-2]).rect(c - 1, ty, 3, 1, ramp[-1]).px(c, ty + 1, ramp[1])
        over(cv, ears)
        return
    ty = round(cy - ry)
    c = round(cx)
    e = max(3, round(rx * 0.55))
    # 두 귀가 똑같이 서면 짐승의 귀로 보인다. 하나는 세우고 하나는 옆으로 늘어뜨린다
    ears.poly([(c, ty), (c - e, ty - 1), (c - e - 2, ty + 2), (c - e, ty + 3), (c - 2, ty + 1)], ramp[-1]).poly([(c, ty), (c + 1, ty - 4), (c + e, ty - 5), (c + e, ty - 2), (c + 2, ty + 1)], ramp[-2])
    ears.rect(c - 1, ty - 1, 3, 3, ramp[-1]).px(c + 1, ty + 1, ramp[0])
    over(cv, ears)


# ---------------------------------------------------------------- 타일

# 떨어진 잎. l 밝은 쪽, m 몸, d 그늘, s 잎자루
FALLEN = [
    [".ll..", "lmmmd", "..dds"],
    ["l..", "mm.", "mmd", ".ds"],
    ["..ll", "lmmd", "sd.."],
    ["s.l.", ".mml", ".mmd", "..d."],
    [".lm", "lmd", "d.."],
    ["s....", ".lmm.", "..mmd"],
]
# 가까이 보이는 큰 잎. v 잎맥
BROAD = [
    ["...ll...", "..llmm..", ".llvmmm.", "llmvmmd.", ".mmmvmd.", "..mddvs.", "......s."],
    ["s.......", ".vlll...", ".lvlmmm.", ".llvmmmd", "..mmvmd.", "...mdd.."],
    ["..l..l..", "..ll.lm.", "lllvmmmm", ".lmvmmd.", "..mvmd..", "...s....", "...s...."],
    ["....ll.", "..llmmd", ".llvmmd", ".lvmmd.", "sv.dd.."],
]
# 바닥에 눌린 잎. 넓게 깔리므로 바닥과 가까운 어두운 색만 쓴다
DULL = [(LACQ[1], LACQ[1], LACQ[0]), (DIRT[1], DIRT[0], ROCK[0]), (LACQ[1], LACQ[0], LACQ[0]), (DIRT[0], DIRT[0], ROCK[0])]
# 흙에 거의 묻힌 잎. 위에 놓인 잎 사이를 메워 낙엽이 켜켜이 쌓인 깊이를 낸다
SUNK = [(LACQ[0], LACQ[0], LACQ[0]), (HAIR[0], HAIR[0], HAIR[0]), (LACQ[0], LACQ[0], HAIR[0]), (DIRT[0], LACQ[0], LACQ[0])]
# 타일 끝을 넘는 잎. 모든 변종이 같은 자리에 두어 이웃과 이어진다. 늘 되풀이되므로 묻힌 색으로만 둔다
SEAM = [(-2, 4), (-3, 15), (7, -2), (18, -1), (-2, 21)]


def litter(cv: Cv, x: int, y: int, k: int, cols: tuple[str, str, str]) -> None:
    cv.grid(x, y, FALLEN[k % len(FALLEN)], {"l": cols[0], "m": cols[1], "d": cols[2], "s": cols[2]})


def broad(cv: Cv, x: int, y: int, k: int, cols: tuple[str, str, str], line: str | None = None) -> None:
    rows = BROAD[k % len(BROAD)]
    if k // 4 % 2:
        rows = [row[::-1] for row in rows]
    if line:
        for ox, oy in ((1, 1), (0, 1), (1, 0)):
            cv.grid(x + ox, y + oy, rows, dict.fromkeys("lmdvs", line))
    cv.grid(x, y, rows, {"l": cols[0], "m": cols[1], "d": cols[2], "v": cols[2], "s": cols[2]})


def floor(var: int) -> Cv:
    """삭은 낙엽이 켜켜이 눌린 검은 흙"""
    cv = Cv(T, T)
    n = tile_noise(4, 5011, var)
    lay(cv, clean((n < 0.40).astype(float), 2), [ROCK[0], HAIR[0]])
    # 묻힌 잎은 타일 끝까지 고르게 두어 칸마다 빈 줄이 생기지 않게 한다
    for i, (x, y) in enumerate(spots(5015 + var, 9, 0, T - 3, 4.6)):
        litter(cv, min(x, T - 5), min(y, T - 4) if i % 2 else y, i + var, SUNK[(i + var) % 4])
    for k, (x, y) in enumerate(SEAM):
        for q in (0, T):
            for w in (0, T):
                litter(cv, x + q, y + w, k, SUNK[k % 4])
    # 위에 놓인 잎의 수를 변종마다 달리해 24px 간격이 드러나지 않게 한다
    for i, (x, y) in enumerate(spots(5120 + var, (4, 2, 5, 3, 3, 4, 3, 3)[var], 0, T - 5, 6.0)):
        # 6번부터는 장식이 놓이는 바닥이다. 큰 잎이 장식과 엉기지 않게 비운다
        if i < 1 + var % 2 and var < 6:
            broad(cv, min(x, T - 8), min(y, T - 7), var * 3 + i, [(LACQ[1], LACQ[0], ROCK[0]), (DIRT[1], DIRT[0], ROCK[0]), (LACQ[1], LACQ[1], LACQ[0])][(var + i) % 3], HAIR[0])
        else:
            litter(cv, x, y + i % 2, i * 5 + var, DULL[(i * 3 + var) % 4])
    return cv


MAPLE = [
    "....l....",
    "..l.l.l..",
    "..lmlml..",
    "lmmmlmmml",
    ".mmmlmmd.",
    "..mmlmd..",
    ".mmdsdmd.",
    "....s....",
    "....s....",
]


def extra(var: int) -> Cv:
    cv = floor(var + 6)
    if var == 0:
        # 끈이 풀린 짚신 한 짝. 집을 수 있는 물건으로 보이지 않게 빛깔을 눌러 둔다
        old = [ROCK[0], DIRT[1], DIRT[1], DIRT[2], DIRT[3]]
        cv.rect(6, 15, 13, 2, ROCK[0])
        cv.grid(6, 9, SIDE, {"l": old[4], "m": old[3], "d": old[1], "k": INK, "o": ROCK[0], "b": RED[0]})
        cv.line([(9, 9), (7, 7), (4, 8), (3, 11)], DIRT[2])
        return cv
    cv.grid(9, 8, MAPLE, dict.fromkeys("lmds", LACQ[0]))
    cv.grid(8, 7, MAPLE, {"l": LACQ[4], "m": LACQ[3], "d": LACQ[2], "s": LACQ[2]})
    cv.grid(2, 15, FALLEN[0], {"l": FOX[1], "m": FOX[0], "d": LACQ[1], "s": LACQ[1]})
    return cv


def wall_top(var: int) -> Cv:
    """이끼 낀 돌 위. 넓게 깔리므로 어둡게 두고, 돌은 빛 받은 모서리만 보인다"""
    cv = Cv(T, T)
    tone, edge, dx, dy = rock_field(T, T, 8, 8, 5163, var, (0,))
    lit = (dy < -0.15) & (edge > 0.12) & (edge < 0.34) & (tone < 0.38)
    lay(cv, clean(np.where(edge < 0.12, 0.0, np.where(lit, 2.0, 1.0)), 2), [INK, NIGHT[0], NIGHT[1]])
    # 이끼는 모양이 없는 덩이로 둔다. 돌의 윤곽을 따라 앉히면 되풀이될 때 글자처럼 보인다
    for x, y, rows in (((13, 9, ["..gg...", ".ggggg.", "ggg.gg.", "..g...g"]), (3, 18, ["gg.", ".gg"])), ((5, 4, [".ggg..", "gggg.g", ".g...."]), (15, 15, ["..g", "gg.", ".g."])))[var]:
        cv.grid(x, y, rows, {"g": LEAF[0]})
    return cv


# 벽 한 칸에 쌓인 돌판의 (위, 두께). 모든 변종이 같은 켜를 써서 옆으로도 위아래로도 이어진다
COURSES = [(3, 6), (10, 5), (16, 7), (24, 6), (31, 5), (37, 7)]


def wall_column(var: int) -> tuple[Cv, Cv]:
    h = T * 2
    cv = Cv(T, h)
    cv.rect(0, 0, T, h, INK)
    r = rng(5071, var)
    for k, (y0, th) in enumerate(COURSES):
        common = rng(5072, k)
        tone, ramp = (common.random() - 0.5) * 0.7 - 0.12 * max(0, k - 3), AZURE if k in (1, 4) else GREY
        a = int(r.integers(4, 9))
        b = a + int(r.integers(9, 13))
        if (k + var) % 3 == 0:
            b = a
        slab(cv, -20, y0, 20 + a, th, tone, 5080 + k * 7 + var, ramp, (False, True), (2, a))
        if b > a:
            slab(cv, a + 1, y0 + int(r.integers(0, 2)), b - a - 1, th - int(r.integers(0, 2)), tone + r.uniform(-0.9, 0.7), 5082 + k * 7 + var, GREY if r.random() < 0.5 else AZURE)
        slab(cv, b + 1, y0, T + 20 - b, th, tone, 5084 + k * 7 + var, ramp, (True, False), (b + 1, T - 2))
        # 틈마다 새어 나온 이끼
        if (k * 2 + var) % 5 in (1, 3):
            mossy(cv, 3, T - 3, y0, 5090 + k * 5 + var, 2.4, 0.52)
    if var == 2:
        nook(cv)
    # 윗입술의 이끼. 양 끝의 두께를 고정해 이웃 칸과 이어진다
    lip = [4] + [int(v) for v in r.integers(2, 7, 7)] + [4]
    top = np.round(np.interp(np.arange(T), np.linspace(0, T, 9), lip)).astype(int)
    for i in range(T):
        t = int(top[i])
        for j in range(t):
            cv.px(i, j, MOSS[0] if j == 0 else MOSS[3] if j == 1 and (i + var) % 5 else MOSS[2] if j < t - 1 else MOSS[1])
        cv.px(i, t, INK)
    # 발치에 쓸려 온 낙엽
    foot = [44] + [int(v) for v in r.integers(41, 46, 5)] + [44]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        for j in range(int(bot[i]), h):
            cv.px(i, j, INK if j == bot[i] else LACQ[0] if (i + j * 2 + var) % 5 < 3 else ROCK[0])
    for i, bx in enumerate((1, 6, 11, 16)):
        litter(cv, bx + int(r.integers(0, 3)), 43 + (i + var) % 2, i + var, [(FOX[0], LACQ[2], LACQ[0]), (DIRT[2], DIRT[1], DIRT[0]), (LACQ[3], LACQ[2], LACQ[0])][(i + var) % 3])
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def nook(cv: Cv) -> None:
    """돌 틈의 살림. 불 켜진 틈으로 더듬이 달린 아이가 내다본다"""
    cv.rect(4, 9, 16, 8, INK).rect(5, 10, 14, 6, LACQ[1])
    cv.rect(6, 10, 12, 6, FOX[1]).rect(8, 11, 9, 5, FOX[2]).rect(10, 12, 6, 4, FIRE[3])
    # 내다보는 머리
    cv.rect(7, 13, 5, 3, INK).rect(8, 12, 3, 1, INK).dots([(7, 11), (6, 10), (11, 11), (12, 10)], INK).dots([(8, 14), (10, 14)], FIRE[4])
    # 줄에 걸린 작은 짚신
    cv.rect(14, 10, 1, 2, DIRT[0]).rect(13, 12, 3, 3, PAPER[1]).px(14, 13, DIRT[0]).rect(17, 10, 1, 5, DIRT[1])
    # 문턱 돌
    cv.rect(4, 16, 16, 1, STEEL[2]).rect(5, 17, 14, 1, STEEL[1])


def tiles() -> dict[str, Cv]:
    out = {f"{ID}_top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{ID}_face{i}"], out[f"{ID}_base{i}"] = wall_column(i)
    return out | {f"{ID}_floor{i}": floor(i) for i in range(6)} | {f"{ID}_extra{i}": extra(i) for i in range(2)}


# ---------------------------------------------------------------- 소품

def pole(cv: Cv, x: int, y0: int, y1: int, w: int = 3) -> None:
    one = Cv(cv.w, cv.h)
    one.rect(x, y0, w, y1 - y0, WOOD[3]).rect(x, y0, 1, y1 - y0, WOOD[5]).rect(x + w - 1, y0, 1, y1 - y0, WOOD[1])
    for j in range(y0 + 5, y1 - 2, 9):
        one.rect(x, j, w, 1, WOOD[2])
    over(cv, one)


def beam(cv: Cv, x0: int, x1: int, y: int, h: int = 3) -> None:
    one = Cv(cv.w, cv.h)
    one.rect(x0, y, x1 - x0, h, WOOD[3]).rect(x0, y, x1 - x0, 1, WOOD[5]).rect(x0, y + h - 1, x1 - x0, 1, WOOD[1])
    over(cv, one)


def rope_tie(cv: Cv, x: int, y: int) -> None:
    cv.grid(x, y, ["pdpdp", "dpdpd", "pdpdp"], {"p": PAPER[2], "d": DIRT[1]})


def shoerack() -> Cv:
    """짚신 장대. 두 줄에 켤레로 꿰어 건다"""
    cv = Cv(46, 46)
    pole(cv, 5, 3, 44)
    pole(cv, 38, 3, 44)
    for px in (6, 39):
        one = Cv(46, 46)
        one.line([(px - 4, 43), (px, 36), (px + 4, 43)], WOOD[2], 2)
        over(cv, one)
    for row, y in enumerate((6, 24)):
        for i in range(4):
            x = 9 + i * 7
            cv.rect(x + 3, y + 2, 1, 4, PAPER[2])
            shoe(cv, x, y + 5 + (i + row) % 2, i + row * 3, hang=True)
        beam(cv, 2, 44, y)
        for px in (4, 37):
            rope_tie(cv, px, y)
    return ink(cv)


def shoepile() -> Cv:
    """짝 잃은 짚신 더미. 앞의 두 짝은 가리지 않고 통째로 보여 무엇인지 알린다"""
    cv = Cv(38, 26)
    for x, y, k, how in ((16, 1, 6, "up"), (8, 4, 3, "up"), (23, 5, 1, "up"), (2, 11, 0, "r"), (22, 11, 3, "l"), (13, 8, 1, "l"),
                         (1, 18, 4, "l"), (23, 18, 2, "r"), (12, 14, 5, "up"), (19, 14, 0, "up")):
        shoe(cv, x, y, k, 1 if how == "r" else -1, how == "up")
    return ink(cv)


def leaf_at(cv: Cv, x: int, y: int, k: int, cols: tuple[str, str, str]) -> None:
    one = Cv(cv.w, cv.h)
    litter(one, x, y, k, cols)
    cv.paste(one, 0, 0)


WARM = [(FIRE[2], FOX[1], FOX[0]), (RED[3], RED[2], RED[0]), (BRASS[2], BRASS[1], BRASS[0]), (FOX[2], LACQ[3], LACQ[1]), (LACQ[4], LACQ[2], LACQ[0]), (DIRT[3], DIRT[1], DIRT[0])]
# 더미에 쌓인 잎의 빛깔. 어두운 색에서 밝은 색 순서. 불씨로 보이지 않게 붉은빛을 누른다
HEAPED = [[LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]], [LACQ[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]], [LACQ[0], LACQ[1], RED[1], RED[1], RED[2]],
          [DIRT[0], BRASS[0], BRASS[0], BRASS[1], BRASS[2]], [LACQ[0], LACQ[1], FOX[0], FOX[1], FOX[2]]]


def leafheap(cv: Cv, cx: float, foot: int, half: float, tall: float, seed: int, big: bool = True) -> None:
    """낙엽 더미. 어두운 속을 깔고 위에서 아래로 잎을 덮는다. 밝기는 더미의 둥근 모양을 따르고 빛깔만 섞는다"""
    x, y = mesh(cv.w, cv.h)
    s = np.clip(np.abs(x - cx) / half, 0, 1)
    top = foot - tall * (1 - s**2.2) + (fbm(x, x * 0, 4, 9, seed, 2) - 0.5) * 3 * (1 - s)
    m = (y >= top) & (y < foot) & (np.abs(x - cx) < half)
    lay(cv, (x - cx) / half * 0.8 + (y - foot + tall) / tall + 0.4, [LACQ[1], LACQ[0], LACQ[0]], m)
    r = rng(seed, 3)
    line = top[0]
    w, h = (8, 7) if big else (5, 3)
    row = 0
    for py in np.arange(foot - tall - 1, foot - h + 2, h * (0.56 if big else 0.8)):
        row += 1
        for px in np.arange(cx - half + (row % 2) * w * 0.5, cx + half - w * 0.6, w * (0.80 if big else 1.0)):
            qx, qy = int(px + r.uniform(-1, 1)), int(py + r.uniform(-1, 1))
            mid = qx + w // 2
            if not 0 <= mid < cv.w or qy < line[mid] - 2 or qy > foot - h + 1:
                continue
            lit = (mid - cx) / half * 0.7 + (qy - foot + tall) / tall
            ramp = HEAPED[int(r.integers(len(HEAPED)))]
            k = int(np.clip(4.1 - lit * 1.9 + r.uniform(-0.4, 0.4), 1, 3))
            c = (ramp[k + 1], ramp[k], ramp[k - 1])
            if big:
                broad(cv, qx, qy, int(r.integers(8)), c, LACQ[0])
            else:
                j = int(r.integers(6))
                litter(cv, qx, qy + 1, j, (LACQ[0],) * 3)
                litter(cv, qx, qy, j, c)


def leaves() -> Cv:
    cv = Cv(38, 22)
    leafheap(cv, 19, 21, 17.5, 17, 5301)
    # 앞의 세 장은 잎맥까지 보여 낙엽임을 알린다
    for x, y, c in ((22, 9, (BRASS[2], BRASS[1], BRASS[0])), (6, 10, (LACQ[4], RED[1], RED[0])), (14, 5, (FOX[2], FOX[1], FOX[0]))):
        for ox, oy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            cv.grid(x + ox, y + oy, MAPLE, dict.fromkeys("lmds", LACQ[0]))
        cv.grid(x, y, MAPLE, {"l": c[0], "m": c[1], "d": c[2], "s": LACQ[0]})
    return ink(cv)


def log() -> Cv:
    """속이 썩어 빈 통나무. 왼쪽 마구리가 이쪽을 본다"""
    cv = Cv(50, 30)
    x, y = mesh(50, 30)
    one = Cv(50, 30)
    n = fbm(x, y * 3.2, 13, 5, 5320, 2) - 0.5
    t = (y - 7) / 20
    m = (x > 11) & (x < 47 + np.round(n * 6)) & (y >= 7) & (y < 27)
    lev = 5.0 - t * 4.8 + n * 3.4
    lay(one, clean(np.clip(np.floor(lev), 0, 5)), WOOD, m)
    # 껍질이 벗겨진 자리와 옹이
    lay(one, clean(np.clip(np.floor(4.5 + n * 3), 3, 5)), [WOOD[0], WOOD[1], WOOD[2], WOOD[3], PAPER[0], PAPER[1]], m & (np.hypot((x - 33) / 9, (y - 16) / 3.4) + n * 0.7 < 1))
    one.oval(24, 10, 6, 5, WOOD[1]).oval(25, 11, 4, 3, WOOD[4]).px(26, 12, WOOD[0])
    over(cv, one)
    # 마구리: 테, 썩은 속, 새까만 구멍
    one = Cv(50, 30)
    for rx, ry, c in ((9, 10.5, WOOD[2]), (8, 9.5, PAPER[1]), (7, 8.4, PAPER[0]), (6.2, 7.4, WOOD[3]), (5.2, 6.4, WOOD[1])):
        one.oval(round(12 - rx), round(17 - ry), round(rx * 2), round(ry * 2), c)
    d = np.hypot((x - 12.5) / 4.6, (y - 18) / 5.6) + n * 0.6
    lay(one, x * 0, [INK], d < 1)
    one.line([(6, 10), (8, 13)], WOOD[2]).line([(17, 11), (15, 13)], WOOD[2]).line([(4, 19), (7, 19)], WOOD[2])
    over(cv, one)
    # 구멍에서 내다보는 눈
    cv.rect(10, 18, 2, 2, FIRE[3]).rect(14, 18, 2, 2, FIRE[3]).dots([(10, 18), (14, 18)], FIRE[4])
    mossy(cv, 16, 47, 7, 5324, 5.0, 0.28, 0.3)
    # 옆구리에 층층이 난 선반버섯
    for bx, by, w in ((38, 13, 8), (41, 17, 6), (36, 20, 5)):
        s = Cv(50, 30)
        s.oval(bx, by, w, 5, FOX[2]).rect(bx, by + 3, w, 3, None).rect(bx + 1, by, w - 3, 1, FOX[3]).rect(bx, by + 2, w, 1, IVORY[3])
        over(cv, s)
    for lx, ly, k in ((18, 24, 0), (27, 25, 1), (3, 25, 3), (42, 25, 0), (21, 5, 1)):
        leaf_at(cv, lx, ly, k, WARM[k])
    return ink(cv)


def lamp(i: int) -> Cv:
    """구들돌을 괸 틈에 넣은 등잔"""
    cv = Cv(20, 28)
    slab(cv, 1, 22, 18, 5, 0.1, 5340, GREY)
    # 불빛이 어린 틈
    cv.rect(4, 9, 12, 13, LACQ[0]).rect(5, 10, 10, 12, LACQ[1]).rect(6, 11, 8, 10, LACQ[2])
    if i != 1:
        cv.rect(7, 12, 6, 8, LACQ[3])
    else:
        cv.rect(6, 11, 8, 9, LACQ[3]).rect(8, 12, 4, 7, FOX[1])
    for sx, ramp, q in ((1, GREY, 0), (14, AZURE, 1)):
        slab(cv, sx, 17, 5, 5, 0.3 - q, 5342 + q, ramp)
        slab(cv, sx + (1 - q), 13, 4, 4, 0.5 - q, 5344 + q, AZURE if q == 0 else GREY)
        slab(cv, sx, 9, 5, 4, 0.2 - q, 5346 + q, ramp)
    cv.rect(5, 19, 10, 3, INK).rect(5, 19, 10, 1, BRASS[3]).rect(6, 20, 8, 1, BRASS[2]).rect(8, 21, 4, 1, BRASS[1]).rect(12, 19, 3, 1, BRASS[2])
    cv.grid(7, 12, OIL[i], {"r": FIRE[1], "o": FIRE[2], "y": FIRE[3], "w": FIRE[4]})
    slab(cv, 0, 4, 20, 5, 0.3, 5348, GREY)
    slab(cv, 4, 1, 11, 3, 0.2, 5349, AZURE)
    mossy(cv, 1, 19, 4, 5350, 2.6, 0.44, 0.2)
    out = Cv(20, 28)
    out.paste(cv, 0, 0)
    return ink(out)


def signpost() -> Cv:
    """갈림길의 이정표. 이수를 새긴 돌과 방향을 가리키는 나무 판"""
    cv = Cv(28, 42)
    x, y = mesh(28, 42)
    one = Cv(28, 42)
    m = (np.abs(x - 13.5) < 7.6 - (y < 12) * 0.4) & (y >= 3) & (y < 40) & (y > 3 + (np.abs(x - 13.5) / 7.5) ** 2 * 4)
    n = fbm(x, y, 5, 7, 5360, 2) - 0.5
    lev = 3.9 - (x - 7) / 14 * 1.7 + n * 1.5 - (y > 34) * 0.7 + (y < 8)
    lay(one, clean(np.clip(np.floor(lev), 1, 5)), GREY, m)
    over(cv, one)
    # 새긴 글자: 千里
    for gy, g in ((15, ["....###", ".###...", "...#...", "...#...", "#######", "...#...", "...#...", "...#..."]),
                  (25, ["#######", "#..#..#", "#######", "#..#..#", "#######", "...#...", "#######", "...#...", "#######"])):
        cv.grid(10, gy, g, {"#": NIGHT[0]})
    # 화살 판
    one = Cv(28, 42)
    one.poly([(6, 6), (25, 6), (25, 12), (6, 12), (2, 9)], WOOD[4]).line([(6, 6), (25, 6)], WOOD[5]).line([(6, 12), (25, 12)], WOOD[2])
    one.rect(9, 8, 2, 3, WOOD[1]).rect(13, 8, 2, 3, WOOD[1]).rect(17, 8, 5, 1, WOOD[1]).rect(17, 10, 5, 1, WOOD[1])
    over(cv, one)
    mossy(cv, 10, 18, 5, 5361, 2.0, 0.30, 0.0)
    slab(cv, 3, 37, 22, 4, -0.2, 5362, AZURE)
    mossy(cv, 4, 13, 37, 5363, 2.0, 0.4)
    leaf_at(cv, 17, 38, 0, WARM[0])
    leaf_at(cv, 5, 38, 2, WARM[1])
    return ink(cv)


def awning(cv: Cv, x0: int, x1: int, y0: int, h: int) -> None:
    """조각보를 이은 차일. 가운데가 처지고 아랫단은 물결친다"""
    one = Cv(cv.w, cv.h)
    pairs = [(TEAL[0], TEAL[1], TEAL[2]), (IVORY[1], IVORY[2], IVORY[3])]
    n = (x1 - x0) / 9
    for px in range(x0, x1):
        u = (px - x0) / (x1 - x0 - 1)
        sag = round(4 * math.sin(math.pi * u))
        k = int((px - x0) / n)
        q = ((px - x0) / n) % 1
        lo = y0 + sag + h + round(math.sin(math.pi * q) * 3)
        d, m, l = pairs[k % 2]
        for j in range(y0 + sag, lo):
            t = j - y0 - sag
            c = l if t < 2 else m if q < 0.72 else d
            if t in (h - 4,):
                c = BRASS[2]
            if t >= h - 3 and q > 0.5:
                c = d
            one.px(px, j, c)
    over(cv, one)


def tower(cv: Cv, cx: int, foot: int, tiers: list[tuple[int, int]], seed: int) -> int:
    """짚신을 쌓은 탑. tiers는 아래부터 (한 줄의 켤레 수, 줄 수). 층마다 널을 지붕돌처럼 물린다"""
    y, k = foot, seed
    for n, rows in tiers:
        half = 5 * n + 3
        beam(cv, cx - half - 1, cx + half + 1, y - 3, 3)
        y -= 3
        for row in range(rows):
            y -= 6
            for i in range(n):
                k += 1
                shoe(cv, cx - half + 1 + i * 10 - (row % 2), y, k * 5 + row, -1 if (row + seed) % 2 else 1)
    return y


def seat() -> Cv:
    """신기료장수의 좌판. 왕의 몸이 가운데를 덮으므로 짚신 탑 둘과 봇짐은 양 끝에, 간판은 위에 둔다"""
    cv = Cv(124, 108)
    # 삿갓 위로 간판이 보이게 차일만 높이 치고, 아래 세간은 낮은 판에 그려 내려 붙인다
    low = Cv(124, 100)
    drop = lambda one: over(cv, Cv(124, 108).paste(one, 0, 8))
    # 바닥에 깐 멍석
    low.poly([(10, 90), (114, 90), (121, 98), (3, 98)], PAPER[1]).line([(10, 90), (114, 90)], PAPER[2])
    for k in range(6, 120, 5):
        low.line([(k + 2, 91), (k, 97)], PAPER[0])
    low.line([(5, 95), (118, 95)], PAPER[0]).line([(3, 98), (121, 98)], DIRT[1])
    drop(low)
    # 차일을 받친 장대와 뒤에 두른 거적
    x, y = mesh(124, 108)
    one = Cv(124, 108)
    weave = (np.floor(x / 3) + np.floor(y / 2)) % 2
    lay(one, 1.2 + weave - (y < 34), [DIRT[0], DIRT[1], DIRT[2]], (x >= 24) & (x < 100) & (y >= 22) & (y < 90))
    over(cv, one)
    pole(cv, 21, 8, 100)
    pole(cv, 100, 8, 100)
    # 거적 앞에 줄줄이 건 짚신
    low = Cv(124, 100)
    for row, ly in enumerate((37, 54)):
        beam(low, 24, 100, ly, 2)
        for i in range(8):
            sx = 28 + i * 9 - row * 1
            low.rect(sx + 3, ly + 2, 1, 3, DIRT[3])
            shoe(low, sx, ly + 3 + (i + row) % 2, i * 3 + row, hang=True, ramp=DIM)
    drop(low)
    awning(cv, 12, 112, 12, 13)
    for px in (20, 99):
        rope_tie(cv, px, 11)
        one = Cv(124, 108)
        one.rect(px, 5, 5, 4, BRASS[1]).rect(px, 5, 4, 1, BRASS[3]).rect(px + 1, 3, 3, 2, BRASS[2])
        over(cv, one)
    # 지붕 위의 커다란 짚신 간판
    one = Cv(124, 108)
    big_shoe(one, 62, 19, 10, 17.5)
    over(cv, one)
    # 좌판
    low = Cv(124, 100)
    one = Cv(124, 100)
    one.rect(28, 76, 68, 5, WOOD[4]).rect(28, 76, 68, 1, WOOD[5]).rect(28, 80, 68, 1, WOOD[1])
    for lx in (32, 60, 88):
        one.rect(lx, 81, 4, 12, WOOD[3]).rect(lx, 81, 1, 12, WOOD[5]).rect(lx + 3, 81, 1, 12, WOOD[1])
    over(low, one)
    for i in range(5):
        shoe(low, 31 + i * 13, 70, i * 2 + 1, -1)
    # 양 끝의 짚신 탑
    lt = tower(low, 17, 97, [(2, 3), (2, 2), (1, 3)], 1)
    rt = tower(low, 106, 97, [(2, 3), (2, 3), (1, 2)], 2)
    for cx, ty, c in ((17, lt, RED), (106, rt, BLUE)):
        one = Cv(124, 100)
        one.rect(cx - 5, ty - 3, 11, 3, WOOD[4]).rect(cx - 5, ty - 3, 11, 1, WOOD[5])
        over(low, one)
        bundle(low, cx, ty - 7, 5, 5, c[:4])
    # 앞에 부린 봇짐
    bundle(low, 38, 89, 10, 9, [RED[0], RED[1], RED[2], RED[3]], BRASS[3], 0.95)
    bundle(low, 86, 88, 11, 10, [BLUE[0], BLUE[1], BLUE[2], BLUE[3], BLUE[4]], IVORY[3], 0.95)
    bundle(low, 70, 91, 7, 7, [LEAF[1], LEAF[2], LEAF[3], LEAF[4]], None, 0.95)
    # 짚단과 나무 망치
    one = Cv(124, 100)
    for i in range(7):
        one.line([(50 + i, 97), (48 + i * 2 - 2, 84)], STRAW[2 + (i * 3) % 3])
    one.rect(49, 90, 9, 2, RED[1])
    over(low, one)
    drop(low)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"shoerack": shoerack(), "shoepile": shoepile(), "log": log(), "leaves": leaves(), "signpost": signpost(), "seat": seat()}
    out |= {f"lamp{i}": lamp(i) for i in range(3)}
    return {f"{ID}_{n}": c for n, c in out.items()}


# ---------------------------------------------------------------- 전투 배경

FLOOR_Y = 102
FAR = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4], STEEL[3], IVORY[2]]


def haze(cv: Cv) -> None:
    """골짜기 안쪽에 고인 푸른 안개. 길 끝이 가장 밝다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 46, 7, 5400, 3) - 0.5
    d = np.hypot((x - 240) / 1.25, (y - 48) * 1.1)
    lay(cv, clean(np.clip(np.floor(5.0 - d / 20 + n * 1.7), 0, 4), 2), FAR)


def stack(cv: Cv, cx: float, top: int, half: float, seed: int, ramp: tuple[str, str, str, str], lights: float, foot: int = FLOOR_Y + 2) -> None:
    """멀리 선 돌탑. 넓적한 돌이 들쭉날쭉 쌓이고 틈에서 불빛이 샌다"""
    r = rng(seed)
    y = top
    while y < foot:
        h = int(r.integers(3, 7))
        t = (y - top) / (foot - top)
        w = half * (0.55 + 0.5 * t) * r.uniform(0.75, 1.15)
        a, b = round(cx - w + r.uniform(-2, 2)), round(cx + w + r.uniform(-2, 2))
        cv.rect(a, y, b - a, h, ramp[1]).rect(a, y, b - a, 1, ramp[2]).rect(a, y, max(1, (b - a) // 3), 1, ramp[3]).rect(a + 1, y + h - 1, b - a - 2, 1, ramp[0])
        cv.rect(b - max(2, (b - a) // 5), y + 1, max(2, (b - a) // 5), h - 1, ramp[0])
        # 불빛은 드문드문, 크기를 달리해 둔다. 줄을 맞추면 요즘 도시의 창문으로 보인다
        if h >= 4 and b - a > 9 and r.random() < lights:
            px, wide = int(r.integers(a + 3, b - 5)), int(r.integers(2, 4))
            cv.rect(px - 1, y + 1, wide + 2, h - 2, NIGHT[0]).rect(px, y + 2, wide, h - 3, FOX[2]).rect(px, y + 2, wide - 1, h - 3, FIRE[3])
        y += h


def patron(cv: Cv, x: int, foot: int, k: int, c: str = NIGHT[0]) -> None:
    """가게를 보는 벌레 그림자. 더듬이로 알아본다"""
    cv.oval(x, foot - 5, 7, 6, c).oval(x + 1, foot - 9, 5, 5, c)
    cv.dots([(x + 1, foot - 10), (x, foot - 11), (x - 1, foot - 12), (x + 5, foot - 10), (x + 6, foot - 11), (x + 6 + k % 2, foot - 12)], c)
    if k % 3 == 0:
        cv.rect(x - 1, foot - 9, 9, 1, DIRT[2]).rect(x + 1, foot - 10, 5, 1, DIRT[3])


def tiny_shoe(cv: Cv, x: int, y: int, k: int) -> None:
    a, b = ((PAPER[2], PAPER[0]), (DIRT[4], DIRT[2]), (PAPER[3], PAPER[1]))[k % 3]
    cv.grid(x, y, [".ab.", "akkb", "akkb", "rrrr", "aabb", ".bb."], {"a": a, "b": b, "k": DIRT[1], "r": (RED[2], b, TEAL[2], b)[k % 4]})


def paperlamp(cv: Cv, x: int, y: int, big: bool = False) -> None:
    """처마 밑에 건 종이 등"""
    w, h = (9, 11) if big else (7, 8)
    one = Cv(BW, BH)
    one.oval(x - w // 2, y + 2, w, h, FOX[2]).oval(x - w // 2 + 1, y + 3, w - 2, h - 2, FIRE[3]).rect(x - 1, y + 4, 2, h - 4, FIRE[4])
    one.rect(x - 1, y + 1, 3, 1, DIRT[1]).rect(x - 1, y + h + 2, 3, 1, RED[1]).px(x, y + h + 3, RED[2])
    over(cv, one, LACQ[1])
    cv.rect(x, y - 1, 1, 2, DIRT[1])


def shop(cv: Cv, x0: int, x1: int, y0: int, y1: int, kind: int, seed: int) -> None:
    """돌판 사이에 들인 짚신 가게 한 칸"""
    x, y = mesh(BW, BH)
    m = (x >= x0) & (x < x1) & (y >= y0) & (y < y1)
    lx = x0 + (x1 - x0) * (0.32 if kind % 2 else 0.66)
    d = np.hypot(x - lx, (y - y0 - 6) * 1.3) / ((x1 - x0) * 0.55)
    lay(cv, clean(np.clip(np.floor(4.4 - d * 3.6), 0, 4)), [LACQ[0], LACQ[1], LACQ[2], LACQ[3], FOX[1]], m)
    lay(cv, x * 0, [INK], m & (y < y0 + 1))
    r = rng(seed)
    if kind % 3 == 0:
        # 두 줄로 건 짚신
        for ly in (y0 + 2, y0 + 9)[: 1 + (y1 - y0 > 15)]:
            cv.rect(x0 + 1, ly, x1 - x0 - 2, 1, DIRT[2])
            for i, px in enumerate(range(x0 + 3, x1 - 5, 6)):
                if abs(px + 1.5 - lx) > 5:
                    tiny_shoe(cv, px, ly + 1, i + seed)
    elif kind % 3 == 1:
        # 선반과 좌판에 쌓은 짚신
        base = y1 - 4
        cv.rect(x0 + 2, base, x1 - x0 - 6, 1, DIRT[4]).rect(x0 + 2, base + 1, x1 - x0 - 6, 1, DIRT[1])
        for row in range(2):
            for i, px in enumerate(range(x0 + 4 + row * 2, x1 - 12 - row * 3, 6)):
                q = base - 3 - row * 3
                cv.rect(px, q + 1, 5, 2, PAPER[2] if (i + row) % 2 else DIRT[4]).rect(px, q, 2, 1, PAPER[3]).px(px + 3, q + 1, DIRT[0]).rect(px, q + 2, 5, 1, DIRT[1])
    else:
        # 발을 반쯤 걷은 문
        for px in range(x0 + 2, x0 + (x1 - x0) // 2):
            c = (TEAL[0], TEAL[1], TEAL[1], TEAL[2])[(px - x0) % 4]
            cv.rect(px, y0 + 1, 1, 7 + (px // 4) % 2, c)
        cv.rect(x0 + 2, y0 + 5, (x1 - x0) // 2 - 2, 1, IVORY[2])
    patron(cv, int(x0 + (x1 - x0) * (0.62 if kind % 2 else 0.24)), y1, seed + kind)
    paperlamp(cv, round(lx), y0 + 1 + seed % 3)


def cliff(cv: Cv, side: int, seed: int, glow: np.ndarray, plan: list[tuple[str, int, int]]) -> None:
    """한쪽 벼랑. plan은 위에서부터 (종류, 두께, 안쪽 끝). 종류 s는 돌판, g는 가게가 든 틈"""
    r = rng(seed)
    y = 12
    flip = (lambda a, b: (a, b)) if side < 0 else (lambda a, b: (BW - b, BW - a))
    count = 0
    for what, h, reach in plan:
        if what == "g":
            a, b = flip(0, reach)
            cv.rect(a, y, b - a, h, INK)
            # 칸을 나누는 괸 돌
            walls = [-6, *[int(v) for v in np.linspace(0, reach, 3 if reach < 130 else 4)[1:-1]], reach - 7]
            for k, (p, q) in enumerate(zip(walls, walls[1:])):
                a, b = flip(p + 6, q)
                shop(cv, max(a, 0), min(b, BW), y, y + h, count + y // 20, seed + count * 7)
                count += 1
            for p in walls[1:]:
                yy = y
                while yy < y + h:
                    th = min(int(r.integers(3, 6)), y + h - yy)
                    o = int(r.integers(-1, 2))
                    a, b = flip(p + o, p + 7 + o)
                    slab(cv, a, yy, b - a, th, -0.5 if side < 0 else -0.2, seed + yy + p, GREY if r.random() < 0.6 else AZURE)
                    yy += th
        else:
            at = -4
            first = True
            while at < reach:
                w = int(r.integers(26, 58))
                end = reach + int(r.integers(-3, 4)) if at + w > reach - 16 else at + w
                a, b = flip(at, end)
                mid = min(max((a + b) // 2, 0), BW - 1)
                tone = -0.75 + glow[min(y + 2, 239), mid] * 1.0 + r.uniform(-0.45, 0.45) - (y < 26) * 0.7
                slab(cv, a, y, b - a, h, tone, seed + y * 3 + at, AZURE if r.random() < 0.42 else GREY)
                at, first = end + 1, False
            a, b = flip(0, reach)
            mossy(cv, max(a, 1), min(b, BW - 1), y, seed + y, 3.4, 0.45, 0.14)
        y += h


def walker(cv: Cv, x0: int, y: int) -> None:
    """돌다리를 건너는 천 년 지네. 삿갓을 쓰고 마디마다 짐을 졌다. 빛을 등져 몸은 어둡고 신은 짚신만 밝다"""
    dark = NIGHT[0]
    n, gap = 15, 8
    pts = [(x0 + 18 + i * gap, round(y - 12 - 2.4 * math.sin(i * 0.75))) for i in range(n)]
    for i, (px, py) in enumerate(pts):
        # 뒤쪽 다리는 안개에 묻히고 앞쪽 다리만 신이 보인다
        cv.line([(px + 3, py + 3), (px + 5, y - 5), (px + 3, y - 1)], NIGHT[2])
        step = (i % 3) - 1
        cv.line([(px, py + 3), (px + step + 1, y - 5), (px + step, y - 2)], dark, 2)
        cv.rect(px + step - 3, y - 2, 5, 2, PAPER[2]).rect(px + step - 3, y - 2, 2, 1, PAPER[3]).rect(px + step - 1, y - 1, 3, 1, DIRT[3])
    for i, (px, py) in reversed(list(enumerate(pts))):
        q = 5 - (i > 11) - (i > 13)
        cv.oval(px - q, py - q, q * 2 + 1, q * 2 + 1, dark).oval(px - q + 1, py - q + 1, q * 2 - 1, q + 1, LACQ[1]).rect(px - q + 2, py - q + 1, q, 1, LACQ[3])
    # 등짐. 봇짐, 짚신을 쌓은 지게, 돌돌 만 멍석이 섞인다
    for i, what in ((2, BLUE), (4, "shoes"), (6, RED), (8, "mat"), (10, TEAL), (12, BRASS)):
        px, py = pts[i]
        if what == "shoes":
            for row, m in enumerate((3, 3, 2, 1)):
                for j in range(m):
                    sx, sy = px - m * 3 + j * 6, py - 7 - row * 3
                    cv.rect(sx - 1, sy - 1, 7, 4, INK).rect(sx, sy, 5, 2, PAPER[2] if (row + j) % 2 else DIRT[4]).rect(sx, sy, 2, 1, PAPER[3]).px(sx + 3, sy, DIRT[0]).px(sx + 2, sy, (RED[2], TEAL[2])[j % 2])
        elif what == "mat":
            one = Cv(BW, BH)
            one.rect(px - 8, py - 11, 16, 6, PAPER[1]).rect(px - 8, py - 11, 16, 2, PAPER[2]).rect(px - 8, py - 6, 16, 1, PAPER[0]).oval(px - 10, py - 11, 5, 6, PAPER[0]).px(px - 8, py - 9, DIRT[0])
            one.rect(px - 2, py - 11, 2, 6, RED[2]).rect(px + 4, py - 11, 2, 6, RED[1])
            over(cv, one)
        else:
            w = 11 if i == 6 else 9
            bundle(cv, px, py - w * 0.5 - 2, w * 0.62, w * 0.5, what[:4], None, 0.8)
    # 치켜든 윗몸
    for t in np.linspace(0, 1, 6):
        cx, cy = round(x0 + 18 - 9 * t), round(y - 13 - 13 * t)
        cv.oval(cx - 5, cy - 5, 11, 10, dark)
    for t in np.linspace(0, 0.9, 5):
        cx, cy = round(x0 + 18 - 9 * t), round(y - 13 - 13 * t)
        cv.rect(cx - 4, cy - 2, 8, 2, LACQ[1]).rect(cx - 4, cy - 2, 3, 1, LACQ[3])
    for k in range(3):
        cv.line([(x0 + 10 + k * 3, y - 24 + k * 5), (x0 + 3 + k * 3, y - 20 + k * 5), (x0 + 1 + k * 3, y - 16 + k * 5)], dark, 2)
    # 머리, 수염, 삿갓, 더듬이
    hx, hy = x0 + 8, y - 31
    cv.oval(hx - 7, hy - 3, 12, 10, dark).oval(hx - 6, hy - 1, 9, 6, LACQ[1]).rect(hx - 5, hy + 1, 2, 2, FIRE[3]).rect(hx, hy + 1, 2, 2, FIRE[3])
    cv.line([(hx - 5, hy + 5), (hx - 8, hy + 12)], IVORY[2]).line([(hx - 1, hy + 5), (hx, hy + 12)], IVORY[2])
    cv.line([(hx - 6, hy - 4), (hx - 13, hy - 10), (hx - 20, hy - 8)], LACQ[3]).line([(hx + 2, hy - 5), (hx + 8, hy - 13), (hx + 17, hy - 14), (hx + 22, hy - 10)], LACQ[3])
    hat = Cv(BW, BH)
    hat.poly([(hx - 14, hy), (hx - 2, hy - 10), (hx + 11, hy)], DIRT[3]).poly([(hx - 2, hy - 10), (hx + 11, hy), (hx + 2, hy)], DIRT[1]).line([(hx - 13, hy), (hx - 2, hy - 10)], PAPER[2]).line([(hx - 12, hy), (hx + 9, hy)], DIRT[0])
    hat.line([(hx - 8, hy - 2), (hx - 3, hy - 8)], DIRT[4])
    cv.paste(hat.outline(dark), 0, 0)
    # 앞장세운 등불
    cv.line([(hx + 2, hy + 14), (hx - 20, hy + 4)], DIRT[2])
    paperlamp(cv, hx - 20, hy + 5, True)


def bridge(cv: Cv, x0: int, x1: int, y: int) -> None:
    for k, (a, b, h, tone) in enumerate(((x0, x0 + 44, 5, 0.1), (x0 + 40, x1 - 46, 6, 0.4), (x1 - 50, x1, 5, 0.0))):
        slab(cv, a, y - (k == 1), b - a, h, tone, 5450 + k, GREY if k == 1 else AZURE)
    mossy(cv, x0, x1, y, 5455, 3.0, 0.5, 0.3)
    # 다리 밑에 줄줄이 매단 짚신
    for i, px in enumerate(range(x0 + 14, x1 - 10, 12)):
        ln = 3 + (i * 5) % 4
        cv.rect(px + 1, y + 5, 1, ln, PAPER[0])
        tiny_shoe(cv, px, y + 5 + ln, i)


def flag(cv: Cv, px: int, py: int, w: int, h: int, seed: int) -> None:
    """땅에 누운 구들돌. 윗면이 넓고 앞쪽 모서리만 두께가 보인다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 7, 4, seed, 2) - 0.5
    d = np.maximum(np.abs(x - px - w / 2) / (w / 2), np.abs(y - py - h / 2) / (h / 2)) ** 3 + (np.abs(x - px - w / 2) / (w / 2) * np.abs(y - py - h / 2) / (h / 2)) * 0.5 + n * 0.5
    m = d < 0.9
    m &= x < BW - 1  # 옆으로 민 그늘이 반대쪽 끝에 되돌아 찍히지 않게 한다
    lay(cv, x * 0, [INK], np.roll(m, 3, 0) | np.roll(m, 1, 1))
    lay(cv, x * 0, [NIGHT[1]], np.roll(m, 2, 0))
    lay(cv, clean((n > -0.12) + (n > 0.16).astype(float), 2), [STEEL[0], STEEL[0], STEEL[1]], m)
    lay(cv, x * 0, [STEEL[2]], m & ~np.roll(m, 1, 0))
    lay(cv, x * 0, [LEAF[1]], m & (fbm(x, y, 6, 3, seed + 50, 2) > 0.62))


def ground(cv: Cv) -> None:
    """낙엽이 눌린 검은 흙. 가운데는 발길에 다져져 조용하고 가장자리에 잎이 쌓인다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    calm = np.clip(1.35 - ((x - 240) / 215) ** 2 - ((y - 174) / 72) ** 2, 0, 1)
    glow = glow_at([(240, 104, 130, 1.3), (60, 106, 90, 0.8), (420, 106, 90, 0.8)])
    n = fbm(u, v, 21, 3.6, 5501, 3) - 0.5
    lev = 2.3 + n * (3.0 - calm * 1.4) + glow + calm * 0.85
    seam = FLOOR_Y + np.round(fbm(x, x * 0, 4, 9, 5502, 1) * 3)
    lev = np.where(y < seam + 3, lev - 1, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, 4), 3), [INK, LACQ[0], ROCK[0], DIRT[0], DIRT[0]], y >= seam)
    # 등불이 번진 자리
    spill = glow_at([(px, 106, 46, 1.0) for px in (30, 80, 132, 348, 400, 452, 240)])
    lay(cv, x * 0, [DIRT[1]], clean(((spill + n * 1.6 > 0.62) & (y > seam + 3)).astype(float), 3) > 0)
    # 흙에 반쯤 묻힌 구들돌. 가장자리에만 둔다
    for k, (px, py, w, h) in enumerate(((58, 168, 40, 9), (4, 186, 50, 11), (96, 226, 54, 12), (420, 176, 42, 9), (452, 194, 48, 11), (330, 229, 56, 12))):
        flag(cv, px, py, w, h, 5520 + k)
    # 골짜기에서 나온 짚신 발자국 두 줄이 갈라져 양옆으로 끝없이 간다
    for side, start, bend in ((-1, 232, 150), (1, 248, 150)):
        for i in range(30):
            t = i / 29
            py = 108 + 126 * t**1.35
            s = (py - 60) / 45
            px = start + side * (6 + bend * t**1.5 + 14 * math.sin(t * 5)) + (1 if i % 2 else -1) * 2.6 * s
            w, h = max(2, round(s * 1.9)), max(1, round(s * 1.1))
            c = ROCK[0] if calm[int(py), int(px)] > 0.2 else INK
            cv.oval(round(px), round(py), w + 1, h + 1, c).oval(round(px + w * 0.8 * side), round(py + h * 1.0), max(2, w - 1), max(1, h), c)
    # 낙엽. 가까울수록 크고 가운데에는 어둡고 드물게
    r = rng(5510)
    for _ in range(620):
        px, py = int(r.integers(-3, BW)), int(r.integers(FLOOR_Y + 3, BH - 2))
        c = calm[min(py, BH - 1), min(max(px, 0), BW - 1)]
        if r.random() < c * 0.8:
            continue
        s = (py - 60) / 45
        cols = (LACQ[1], LACQ[1], LACQ[0]) if c > 0.35 else DULL[int(r.integers(4))] if r.random() < 0.55 + c * 0.45 else (FOX[0], LACQ[2], LACQ[0]) if r.random() < 0.7 else (LACQ[3], LACQ[2], LACQ[0])
        if s < 1.5:
            cv.rect(px, py, 2 + (px % 2), 1, cols[0]).px(px + 1, py + 1, cols[2])
        else:
            litter(cv, px, py, int(r.integers(6)), cols)


def drifts(cv: Cv) -> None:
    """벼랑 밑에 쓸려 쌓인 낙엽"""
    for k, (cx, half, tall) in enumerate(((10, 30, 11), (62, 26, 7), (118, 24, 9), (158, 18, 6), (326, 20, 6), (366, 26, 9), (424, 28, 7), (470, 28, 11))):
        one = Cv(BW, BH)
        leafheap(one, cx, FLOOR_Y + 5 + k % 2, half, tall, 5530 + k, False)
        # 멀리 있으니 한 단계 어둡게
        one = one.recolor({FIRE[2]: LACQ[4], RED[3]: LACQ[4], RED[2]: LACQ[3], BRASS[2]: FOX[1], BRASS[1]: FOX[0], FOX[2]: LACQ[3], DIRT[3]: DIRT[2], LACQ[4]: LACQ[3], FOX[1]: FOX[0]})
        cv.paste(one, 0, 0)


def ceiling(cv: Cv) -> None:
    """머리 위를 덮은 돌판의 밑면과 그 틈의 이끼. 맨 위는 한 빛깔이다"""
    r = rng(5560)
    for y0, tone, seed in ((8, -1.3, 1), (3, -2.0, 2)):
        at = -6
        while at < BW:
            w = int(r.integers(34, 80))
            d = abs(at + w / 2 - 240) / 240
            h = 6 + round(d * 2) + int(r.integers(0, 3))
            if y0 == 3 or d > 0.45 or r.random() < 0.75:
                slab(cv, at, y0, w, h, tone, 5561 + at + seed * 999, AZURE if r.random() < 0.5 else GREY)
                # 밑으로 늘어진 이끼와 실뿌리
                for _ in range(3):
                    px = at + int(r.integers(4, w - 4))
                    ln = int(r.integers(2, 5 + round(d * 3)))
                    for j in range(ln):
                        cv.px(px + (j // 3) % 2, y0 + h - 1 + j, LEAF[1] if j < ln - 2 else LEAF[2])
            at += w + 1
    x, y = mesh(BW, BH)
    lay(cv, x * 0, [INK], y < lumps(5570, 3, 14, 3))


def bg() -> Cv:
    cv = Cv(BW, BH)
    haze(cv)
    # 안개 속의 돌탑들. 멀수록 안개 빛에 가깝다
    for k, (cx, top, half) in enumerate(((212, 66, 9), (268, 64, 9), (228, 72, 6), (254, 74, 5))):
        stack(cv, cx, top, half, 5410 + k, (NIGHT[3], NIGHT[3], NIGHT[4], STEEL[3]), 0.35)
    for k, (cx, top, half) in enumerate(((182, 30, 15), (314, 22, 17), (200, 72, 11), (284, 70, 12))):
        stack(cv, cx, top, half, 5420 + k, (NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]), 0.55)
    # 골짜기 안쪽으로 올라가는 돌계단과 길 끝의 불 켜진 문
    cv.rect(231, 71, 19, 14, NIGHT[1]).rect(229, 69, 23, 3, NIGHT[3]).rect(229, 69, 23, 1, NIGHT[4])
    cv.rect(234, 73, 13, 12, FOX[1]).rect(235, 74, 11, 11, FOX[2]).rect(237, 76, 7, 9, FIRE[3]).rect(239, 78, 3, 7, FIRE[4])
    for k in range(7):
        h, w = (2, 2, 3, 3, 3, 4, 5)[k], 9 + k * 4 + k * k // 3
        sy = 84 + (0, 2, 4, 7, 10, 13, 17)[k]
        cv.rect(240 - w, sy, w * 2 + 1, h, NIGHT[2]).rect(240 - w, sy, w * 2 + 1, 1, STEEL[1] if k > 1 else FOX[1])
        cv.rect(240 - w // 2, sy, w, 1, FOX[2] if k < 2 else IVORY[0] if k < 5 else STEEL[2])
        cv.rect(240 - w, sy + h - 1, w * 2 + 1, 1, NIGHT[1])
    for px, py in ((224, 82), (256, 82), (217, 87), (263, 87), (206, 92), (274, 92)):
        cv.rect(px, py, 1, 13, NIGHT[0]).rect(px - 1, py - 4, 3, 5, FIRE[3]).rect(px, py - 3, 1, 3, FIRE[4]).rect(px - 2, py - 5, 5, 1, NIGHT[0])
    glow = glow_at([(170, 60, 110, 1.6), (310, 60, 110, 1.6), (60, 60, 90, 1.0), (420, 60, 90, 1.0)])
    left = [("s", 9, 144), ("g", 18, 130), ("s", 6, 156), ("s", 8, 142), ("g", 19, 134), ("s", 8, 164), ("g", 17, 146), ("s", 8, 174)]
    right = [("s", 8, 146), ("g", 17, 126), ("s", 8, 158), ("g", 18, 138), ("s", 6, 150), ("s", 8, 166), ("g", 17, 148), ("s", 9, 172)]
    cliff(cv, -1, 5600, glow, left)
    cliff(cv, 1, 5700, glow, right)
    bridge(cv, 140, 340, 59)
    walker(cv, 178, 59)
    ground(cv)
    drifts(cv)
    ceiling(cv)
    # 흩날리는 잎
    r = rng(5590)
    for k in range(16):
        px, py = int(r.integers(165, 315)), int(r.integers(18, 98))
        cv.rect(px, py, 2, 1, (LACQ[3], FOX[1], RED[2])[k % 3]).px(px + 1, py + 1, LACQ[1])
    # 앞쪽 귀퉁이
    ps = props()

    def near(name: str, px: int, py: int) -> None:
        one = ps[f"{ID}_{name}"]
        cv.oval(px + 2, py + one.h - 3, one.w - 4, 4, INK)
        paste_in(cv, one, px, py)
    near("shoerack", 6, 112)
    near("signpost", 444, 110)
    for px, half, tall, seed in ((-2, 62, 34, 5595), (482, 62, 34, 5596)):
        one = Cv(BW, BH + 6)
        leafheap(one, px, BH + 4, half, tall, seed)
        one.outline()
        cv.paste(one.im.crop((0, 0, BW, BH)), 0, 0)
    near("lamp1", 44, 206)
    near("shoepile", 404, 212)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["####################", "####################", "####################", "####............####", "###..............###", "###..............###", "#.................##",
        "#......####.......##", "#......####.......##", "#.................##", "##...............###", "###......##.....####", "####################", "####################"]
KING = "boss_centking.png"


def sprite(name: str, i: int, j: int, w: int, h: int, spare: str) -> Image.Image:
    """미리보기용. 몹과 왕의 그림이 아직 없으면 다른 사냥터의 것을 세운다"""
    return cell(name if (OUT / name).exists() else spare, i, j, w, h)


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(5900)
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
        ("seat", 13, 3), ("shoerack", 4, 3), ("lamp0", 7, 2), ("lamp1", 10, 8), ("lamp2", 1, 6), ("shoepile", 5, 5), ("log", 2.5, 8), ("signpost", 8, 3),
        ("leaves", 16.5, 7), ("log", 13.5, 9), ("shoepile", 6, 9), ("signpost", 12, 10), ("shoerack", 5, 10), ("leaves", 3, 5))]
    put += [(gate().im, 6, 2), (chest(False).im, 11, 9)]
    put += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((9, 4), (9, 5), (3, 7), (8, 9)))]
    put += [(sprite(f"mobs_{ID}.png", 0, k, 48, 48, "mobs_anthill.png"), i, j) for k, (i, j) in enumerate(((5, 7), (6, 4), (14, 8), (10, 10)))]
    king = sprite(KING, 0, 0, 144, 112, "boss_antqueen.png")
    put.append((king, 13, 4))
    for im, i, j in sorted(put, key=lambda q: q[2]):
        px, py = round(i * T) + 12, (j + 1) * T + 21
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        elif im is king:
            shade_oval(cv, px, py, 80, 12)
            px, py = px + 8, py + 2
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(back: Cv, king: int) -> Cv:
    """king이 0보다 작으면 몹 다섯, 아니면 그 줄의 왕"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), px, py, 32, 61) for k, (px, py) in enumerate(((190, 150), (198, 212), (128, 134), (136, 194)))]
    if king < 0:
        who += [(sprite(f"mobs_{ID}.png", 0, k % 4, 48, 48, "mobs_anthill.png"), px, py, 24, 45) for k, (px, py) in enumerate(((280, 150), (272, 212), (336, 136), (332, 178), (376, 220)))]
    else:
        who.append((sprite(KING, 0, king, 144, 112, "boss_antqueen.png"), 330, 200, 64, 110))
    for im, px, py, ox, oy in sorted(who, key=lambda q: q[2]):
        shade_oval(cv, px, py, 90 if ox == 64 else 26, 14 if ox == 64 else 8)
        cv.paste(im, px - ox, py - oy)
    return cv


SIZES = {"shoerack": (46, 46), "shoepile": (38, 26), "log": (50, 30), "leaves": (38, 22), "lamp0": (20, 28), "lamp1": (20, 28), "lamp2": (20, 28),
         "signpost": (28, 42), "seat": (124, 108)}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 4, bg="#ffffff")
        preview(pim, out / "props.png", 6, bg=HAIR[2])
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, -1).im, out / "battle.png", 3)
        preview(battle(back, 0).im, out / "battle_king.png", 3)
        field = demo(ts, ps)
        preview(field.im, out / "map.png", 3)
        # 한 장에 모은 것
        fights = [battle(back, -1), battle(back, 0)]
        one = Cv(BW * 2 + 6, BH + 6 + max(field.h, tim.height + pim.height + 6))
        one.rect(0, 0, one.w, one.h, HAIR[2])
        for k, f in enumerate(fights):
            one.paste(f, k * (BW + 6), 0)
        one.paste(field, 0, BH + 6).paste(tim, BW + 6, BH + 6).paste(pim, BW + 6, BH + 12 + tim.height)
        preview(one.im, out / "all.png", 2)
    want = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2)) for i in range(n)}
    if want != set(ts):
        raise ValueError(f"타일 이름이 규격과 다름 {want ^ set(ts)}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"{ID}_{n}": s for n, s in SIZES.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError(f"bg_{ID}: 빈 픽셀 또는 크기 오류")
    flat_top(back, f"bg_{ID}")
    for im, n in ((tim, "tiles"), (pim, "props"), (back.im, "bg")):
        check(im, f"{n}_{ID}")
    save(tim, f"tiles_{ID}.png", tpos)
    save(pim, f"props_{ID}.png", ppos)
    save(back.im, f"bg_{ID}.png")


if __name__ == "__main__":
    main()
