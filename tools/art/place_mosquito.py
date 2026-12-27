"""모기 늪(mosquito)의 타일, 소품, 전투 배경을 그린다. 탁한 황록 늪과 석류빛 등, 검은 버드나무 뿌리의 땅이다.

실행: python3 tools/art/place_mosquito.py [미리보기 폴더]
- 출력: public/assets/의 tiles_mosquito·props_mosquito(png)와 bg_mosquito.png, tools/art/sheets/의 json
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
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
from place_frogpond import cell, drape, over, shade_oval
from place_lanternyard import CROWD, KINDS, PELT, ROBE, ball,like, paint, petal
from place_silkhouse import pleats
from region_lake import smooth
from world import (BH, BW, T, alpha, blade, check, chest, clean, clipped, fbm, flat_top, ground_uv, ink, lay, mesh, paste_in, rng, spots,
                   tube)

ID = "mosquito"
HAIR, ROCK, DIRT, PAPER, IVORY, STEEL = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["paper"], PAL["ivory"], PAL["steel"]
GRASS, LEAF, TEAL, WATER, NIGHT, BLUE = PAL["grass"], PAL["leaf"], PAL["teal"], PAL["water"], PAL["night"], PAL["blue"]
RED, ROSE, FIRE, FOX, BRASS, LACQ = PAL["red"], PAL["rose"], PAL["fire"], PAL["fox"], PAL["brass"], PAL["lacquer"]
PURPLE = PAL["purple"]
GLOW, WHITE = PAL["glow"][0], PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
BARK = [HAIR[0], HAIR[1], ROCK[1], ROCK[2], ROCK[3], ROCK[4]]
ROT = [HAIR[0], DIRT[0], ROCK[2], DIRT[2], HAIR[3], PAPER[0]]
WOOD = [HAIR[0], LACQ[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
LACQUER = [HAIR[0], LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
# 석류 껍질과 속에서 새는 빛
POME = [RED[0], RED[1], RED[2], RED[3], FIRE[3], FIRE[4]]
SILK = [LACQ[0], RED[0], RED[1], RED[1], RED[2], ROSE[2]]
JUICE = [LACQ[0], RED[0], RED[1], RED[2], RED[3]]
GLASS = [TEAL[0], WATER[2], WATER[3], TEAL[3], WATER[4], WHITE]

Pt = tuple[float, float]


# ---------------------------------------------------------------- 타일

SOIL, WET, MAT, MATLIT = HAIR[2], ROCK[2], ROCK[3], HAIR[3]


def floor(var: int) -> Cv:
    """이끼 낀 젖은 흙에 부들 잎이 눌려 깔렸다. 엮은 자리는 여섯 가운데 한 장에만 조각으로 남았다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, SOIL)
    gx, gy = mesh(T, T)
    r = rng(11030, var)
    # 물기가 밴 자리. 칸 끝에 닿지 않게 하나씩만 두어 세로 이음매가 생기지 않는다
    px, py, rx = r.uniform(7, 16), r.uniform(6, 17), r.uniform(5, 7.5)
    lay(cv, gx * 0, [WET], clean((np.hypot((gx - px) / rx, (gy - py) / 3.4) + (fbm(gx, gy, 4, 3, 11020 + var, 2) - 0.5) * 0.9 < 0.9) + 0.0, 2) > 0)
    # 눌린 부들 잎. 칸 안에서 끝난다
    for x, y in spots(11031 + var, 7, 1, T - 3, 5.2):
        ln = int(r.integers(4, 8))
        x = min(x, T - 1 - ln)
        tilt = int(r.integers(-1, 2))
        cv.line([(x, y), (x + ln, y + tilt)], MAT)
        cv.line([(x + 1, y + 1), (x + ln, y + 1 + tilt)], WET)
    if var == 4:
        # 삭아서 가장자리가 풀린 자리 조각. 가로줄만 늘어놓으면 벽돌로 읽혀 가로세로로 엮는다
        x, y = mesh(T, T)
        d = np.hypot((x - 13) / 7.5, (y - 10) / 5.6) + (fbm(x, y * 2, 4, 4, 11040 + var, 2) - 0.5) * 0.9
        m = clean((d < 0.92) + 0.0, 2) > 0
        across = (np.floor(x / 4) + np.floor(y / 4)) % 2 == 0
        lay(cv, np.where(across, y % 4 < 3, x % 4 < 3) * 1.0 + np.where(across, y % 4 == 1, x % 4 == 1) * 1.0, [WET, SOIL, MAT], m)
    # 이끼
    for i, (x, y) in enumerate((((3, 17), (15, 5)), ((17, 19),), ((2, 3), (13, 12), (7, 19)), ((17, 9), (4, 11)), ((3, 2),), ((9, 6), (16, 15)))[var % 6]):
        cv.grid(x, y, ([".mmm..", "mmlmm.", ".mmmmd", "...dd."], [".mm.", "mlmm", ".mmd"], ["mmm..", ".mmmm"])[(i + var) % 3], {"m": GRASS[2], "l": GRASS[3], "d": GRASS[1]})
    return cv


def extra(var: int) -> Cv:
    cv = floor((2, 3)[var])
    if var == 0:
        # 누가 다 마시고 간 굽 달린 빈 잔. 붉은 자국이 조금 남았다
        cv.rect(6, 19, 13, 2, HAIR[1])
        cv.grid(5, 5, ["..kkkkkkkkk..", ".kwwwwwwwwwk.", "kwwdddddddwwk", "kwddhhhhhddwk", "kiwdhrRRrhwik", "kiiwwwwwwRiik", "kwiiiiiiiRik.", ".kiiiiiiirdk.", ".kwiiiiiirdk.","..kiiiiiidk..", "...kkiidkk...", "...kwiidk....", "..kwiiiidk...", "..kkkkkkkk..."],
                {"k": INK, "w": IVORY[3], "i": IVORY[2], "d": IVORY[1], "h": IVORY[0], "r": RED[1], "R": RED[2]})
        cv.rect(19, 16, 2, 1, RED[2]).px(20, 17, RED[1]).px(3, 20, RED[1])
        return cv
    # 떨어진 장부 쪽지. 글자 대신 셈한 금과 붉은 도장 자국이 있다
    cv.poly([(5, 8), (17, 5), (20, 16), (8, 19)], HAIR[1])
    cv.poly([(4, 6), (16, 3), (19, 14), (7, 17)], PAPER[3])
    cv.line([(4, 6), (16, 3)], WHITE).line([(19, 14), (7, 17)], PAPER[1]).line([(16, 3), (19, 14)], PAPER[2])
    for k in range(3):
        cv.line([(7 + k, 8 + k * 3), (12 + k, 7 + k * 3)], ROCK[2])
    cv.rect(14, 10, 3, 3, RED[2]).px(15, 11, PAPER[3])
    cv.px(18, 13, PAPER[1]).px(19, 14, None).px(18, 14, PAPER[0]).px(19, 14, HAIR[1])
    return cv


POND = [GRASS[0], GRASS[1], GRASS[2], GRASS[3], GRASS[5], LEAF[4]]
# 칸 끝을 넘는 물비늘 (x, y, 길이, 빛깔). 세 장이 같다
RUNS = ((19, 2, 8, 1), (21, 7, 7, 0), (18, 11, 9, 1), (20, 16, 8, 0), (22, 21, 6, 1))


def runs(frame: int) -> list[tuple[int, int, int, int]]:
    """물비늘의 자리. 위아래와 옆 칸까지 감아 거리를 재어 빈 띠나 몰린 자리가 생기지 않는다"""
    r, out = rng(11104, frame), list(RUNS)
    for _ in range(600):
        ln = int(r.integers(4, 10))
        px, py = int(r.integers(0, T - ln)), int(r.integers(0, T - 1))
        if all(min((py - b) % T, (b - py) % T) > 1 or not ((px - a) % T < n + 4 or (a - px) % T < ln + 4) for a, b, n, _k in out):
            out.append((px, py, ln, int(r.choice([0, 0, 1, 1, 1, 2]))))
    return out


def water(frame: int) -> Cv:
    """녹색 거품이 뜬 탁한 늪. 끝을 넘는 무늬는 세 장이 같아 섞어 깔아도, 차례로 넘겨도 이어진다"""
    cv = Cv(T, T)
    # 바탕을 땅보다 어둡게 깔고 가로로 누운 물비늘로만 채운다. 바탕이 밝거나 덩어리로 얼룩지면 풀밭으로 보인다
    cv.rect(0, 0, T, T, POND[1])
    for gx, gy, ln, k in runs(frame):
        for ox in (0, -T):
            cv.rect(gx + ox, gy, ln, 1, (TEAL[0], POND[2], GRASS[4])[k])
            if k == 0:
                cv.rect(gx + 2 + ox, gy + 1, ln - 1, 1, TEAL[0])
            elif k == 1:
                cv.rect(gx + 1 + ox, gy, ln - 3, 1, POND[3])
            else:
                cv.rect(gx + 1 + ox, gy, ln - 3, 1, POND[5]).rect(gx + 1 + ox, gy + 1, ln, 1, POND[0])
    # 거품이 맺히고, 터지고, 동그라미가 번진다. 자리는 장마다 달라 바둑판으로 늘어서지 않는다
    bead, ring, wide = [".hh.", "hg.k", "h..k", ".kk."], ["..hhhh..", "hh....hh", "..kkkk.."], ["...hh.hh..", ".h......h.", "h........k", ".k......k.", "...kk.kk.."]
    a, b = ((15, 5), (4, 9), (11, 15))[frame]
    cv.grid(a, b, (bead, ring, wide)[frame], {"h": POND[4], "g": GLOW, "k": POND[2], **({".": POND[3]} if frame == 0 else {})})
    # 석류 등이 늪에 떨군 붉은 조각
    if frame:
        a, b = ((0, 0), (15, 19), (4, 5))[frame]
        cv.rect(a, b, 4, 1, RED[1]).rect(a + 1, b, 2, 1, (RED[1], RED[3])[frame - 1]).rect(a + 2, b + 1, 3, 1, RED[0])
    return cv


def raft(cv: Cv, x: int, y: int, k: int) -> None:
    """둑 모서리에 몰린 거품과 개구리밥"""
    rows = (["..hh.h...", ".hmmhmhh.", "hmmdmmmmd", "mdmmmdmd.", ".ddmd.d.."], [".hh...", "hmmhh.", "mmdmmh", ".dmmdd", "..dd.."])[k % 2]
    cv.grid(x, y, rows, {"h": POND[5], "m": LEAF[3], "d": GRASS[1]})


# 말뚝의 간격은 24를 나누는 수라 이웃 칸과 이어진다
POSTS = (3, 9, 15, 21)


def stake(cv: Cv, cx: int, cy: int, body: int, tone: int, tuft: int = 0) -> None:
    """물가에 박은 썩은 말뚝 하나. body는 윗면 아래로 보이는 길이"""
    for i, c in enumerate((ROT[2], ROT[3], ROT[2], ROT[1], ROT[1], ROT[0])):
        cv.rect(cx - 3 + i, cy, 1, body + (1 if 0 < i < 5 else 0), c)
    if tone == 1:
        cv.rect(cx - 1, cy + 3, 1, max(0, body - 3), ROT[0])
    top, mid, low = ((ROT[5], ROT[4], ROT[3]), (ROT[4], ROT[4], ROT[3]), (PAPER[1], ROT[5], ROT[3]))[tone]
    cv.grid(cx - 3, cy - 2, [".tttt.", "tmmmml", "tmddml", ".llll."], {"t": top, "m": mid, "l": low, "d": ROT[2]})
    if tuft:
        cv.grid(cx - 3, cy - 3, [".gg...", "gGgg..", ".gg.g."] if tuft == 1 else ["...gg.", ".ggGgg", "..g.g."], {"g": GRASS[3], "G": LEAF[4]})


def shore(sides: int, nooks: int) -> Cv:
    """물 칸 가운데 땅과 맞닿은 칸. 썩은 나무 말뚝을 촘촘히 박은 둑이다.

    sides: 땅이 있는 변의 합(위 1, 오른쪽 2, 아래 4, 왼쪽 8)
    nooks: 양옆 변은 물인데 대각선만 땅인 모서리의 합(왼쪽 위 1, 오른쪽 위 2, 오른쪽 아래 4, 왼쪽 아래 8)
    """
    x, y = mesh(T, T)
    e = T - 1
    dist = [y, e - x, e - y, x]
    depth = np.full((T, T), 99.0)
    for k in range(4):
        if sides >> k & 1:
            both = 10 - np.hypot(np.maximum(10 - depth, 0), np.maximum(10 - dist[k], 0))
            depth = np.where((depth < 10) & (dist[k] < 10), both, np.minimum(depth, dist[k]))
    for k, (cx, cy) in enumerate(((0, 0), (e, 0), (e, e), (0, e))):
        if nooks >> k & 1:
            depth = np.minimum(depth, np.hypot(x - cx, y - cy))
    r = rng(11200, sides, nooks)
    # (가운데 x, 윗면 y, 앞면 길이). 땅이 아래에 있으면 앞면은 보이지 않는다
    up, right, down, left = (bool(sides >> k & 1) for k in range(4))
    at: list[tuple[int, int, int]] = []
    for s in POSTS:
        jig = int(r.integers(-1, 2)) if 3 < s < 21 else 0
        if up and not (left and s < 9 or right and s > 15):
            at.append((s, 3 + jig, 6))
        if down and not (left and s < 9 or right and s > 15):
            at.append((s, 20 + jig, 1))
        if left and not (up and s < 9 or down and s > 15):
            at.append((3, s, 5))
        if right and not (up and s < 9 or down and s > 15):
            at.append((20, s, 5))
    # 위 칸에서 내려온 말뚝의 앞면
    at += [(px, -3, 5) for on, px in ((left and not up, 3), (right and not up, 20)) if on]
    at += [p for on, p in ((up and left, (5, 5, 6)), (up and right, (18, 5, 6)), (down and left, (5, 18, 2)), (down and right, (18, 18, 2))) if on]
    at += [p for k, p in enumerate(((1, 1, 6), (22, 1, 6), (22, 22, 1), (1, 22, 1))) if nooks >> k & 1]
    posts = Cv(T, T)
    for i, (px, py, body) in enumerate(sorted(at, key=lambda q: q[1])):
        stake(posts, px, py, body, int(r.integers(3)) if py > 0 else 1, int(r.integers(1, 3)) if r.random() < 0.28 and 3 < px < 20 else 0)
    land = depth < 3
    solid = land | alpha(posts)
    cv = water((sides + nooks) % 3)
    if sides in (3, 6, 9, 12):
        raft(cv, 10 if left else 5, 13 if up else 6, sides)
    # 말뚝 그늘과 그 바깥에 모인 거품 띠. 어디까지가 땅인지 또렷이 가른다
    def grow(m: np.ndarray, down_: int = 0) -> np.ndarray:
        q = m.copy()
        q[1:] |= m[:-1]
        q[:-1] |= m[1:]
        q[:, 1:] |= m[:, :-1]
        q[:, :-1] |= m[:, 1:]
        for d in range(2, down_ + 1):
            q[d:] |= m[:-d]
        return q
    near = grow(solid)
    lay(cv, x * 0, [GRASS[0]], near & ~solid)
    froth = grow(near) & ~near
    lay(cv, np.where((x * 5 + y * 3) % 7 < 5, 1, 0), [POND[4], POND[5]], froth)
    outer = grow(grow(froth)) & ~grow(near) & ~near
    lay(cv, x * 0, [POND[3]], outer & ((x * 3 + y * 7) % 8 < 3))
    soil = np.array(floor(0).im)
    cv.paste(Image.fromarray(np.where(land[:, :, None], soil, 0).astype(np.uint8), "RGBA"), 0, 0)
    lay(cv, x * 0, [WET], land & (depth >= 1))
    lay(cv, x * 0, [HAIR[0]], alpha(posts.copy().outline()) & ~alpha(posts) & ~land)
    cv.paste(posts, 0, 0)
    return cv


def water_name(wet: Callable[[int, int], bool], pick: int) -> str:
    """물 칸에 깔 타일 이름. wet(dx, dy)는 그 방향 이웃이 물인지, pick은 water 번호"""
    n, e, s, w = wet(0, -1), wet(1, 0), wet(0, 1), wet(-1, 0)
    sides = sum(1 << k for k, v in enumerate((n, e, s, w)) if not v)
    pairs = ((n and w, -1, -1), (n and e, 1, -1), (s and e, 1, 1), (s and w, -1, 1))
    nooks = sum(1 << k for k, (open_, dx, dy) in enumerate(pairs) if open_ and not wet(dx, dy))
    return f"{ID}_shore{sides}_{nooks}" if sides or nooks else f"{ID}_water{pick}"


def shores() -> dict[str, Cv]:
    out = {}
    for m in range(16):
        free = [k for k in range(4) if not (m >> k & 1) and not (m >> ((k + 3) % 4) & 1)]
        for c in range(16):
            if (m or c) and all(k in free for k in range(4) if c >> k & 1):
                out[f"{ID}_shore{m}_{c}"] = shore(m, c)
    return out


def log(cv: Cv, x0: int, y0: int, ln: int, w: int, seed: int, upright: bool = False) -> None:
    """물에 뜬 통나무. 왼쪽(또는 아래) 끝에 나이테가 보인다"""
    one = Cv(max(ln, w), max(ln, w))
    x, y = mesh(one.w, one.h)
    m = (x < ln) & (y < w) & ~(((y == 0) | (y == w - 1)) & ((x == 0) | (x == ln - 1)))
    n = fbm(x, y, 7, 1.4, seed, 2) - 0.5
    lev = 4.3 - (y / (w - 1)) * 3.2 + n * 2.6
    lay(one, clean(np.clip(np.floor(lev), 0, 4)), [ROT[0], ROT[1], ROT[3], ROT[4], ROT[5]], m)
    # 이끼. 가장자리에 닿으면 물빛과 섞여 통나무가 파먹힌 듯 보인다
    lay(one, (n > 0.2) + 0.0, [LEAF[2], LEAF[3]], m & (y > 1) & (y < w * 0.6) & (fbm(x, y, 5, 5, seed + 1, 2) > 0.62) & (x > 7) & (x < ln - 2))
    d = np.hypot((x - 2.5) / 2.9, (y - (w - 1) / 2) / ((w - 0.4) / 2))
    lay(one, np.where(d > 0.72, 2, np.where(d > 0.36, 1, 0)), [ROT[3], PAPER[1], PAPER[0]], (d <= 1) & (x < 6))
    if upright:
        one.im = one.im.transpose(Image.Transpose.ROTATE_90)
        over(cv, Cv(cv.w, cv.h).paste(one.im.crop((0, 0, w, ln)), x0, y0), INK)
    else:
        over(cv, Cv(cv.w, cv.h).paste(one.im.crop((0, 0, ln, w)), x0, y0), INK)


def ford(var: int) -> Cv:
    """늪에 뜬 디딤: 가로로 뜬 통나무 둘, 뒤집힌 함지박, 세로로 뜬 통나무 둘"""
    cv = water(var)
    x, y = mesh(T, T)
    one = Cv(T, T)
    if var == 0:
        log(one, 1, 1, 21, 10, 11301)
        log(one, 2, 12, 21, 10, 11303)
    elif var == 2:
        log(one, 1, 1, 21, 10, 11307, True)
        log(one, 12, 2, 21, 10, 11309, True)
    else:
        # 엎은 함지박. 바닥 테가 볼록하고 옆면이 둥글게 돌아간다
        d = np.hypot((x - 11.5) / 11.2, (y - 12.0) / 10.2)
        g = fbm(x, y, 9, 1.6, 11311, 2) - 0.5
        lay(one, clean(np.clip(np.floor(3.4 - (x - 11) / 11 * 0.9 - (y - 11) / 10 * 1.6 + g * 2.0), 1, 4)), [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]], d <= 1)
        # 물에 닿은 전. 이것이 없으면 나무 그루터기로 보인다
        lay(one, np.where(x < 9, 2, np.where(x < 17, 1, 0)), [DIRT[1], DIRT[3], DIRT[4]], (d <= 1) & (d > 0.88) & (y > 13))
        lay(one, x * 0, [HAIR[0]], (d <= 0.88) & (d > 0.79) & (y > 13))
        q = np.hypot((x - 11.5) / 7.6, (y - 9.5) / 6.0)
        lay(one, x * 0, [DIRT[0]], (q <= 1.18) & (y > 9))
        lay(one, np.clip(np.floor(3.3 - (x - 11) / 16 + g * 2.4), 1, 4), [HAIR[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]], q <= 1)
        lay(one, x * 0, [DIRT[4]], (q <= 1) & (q > 0.84) & (x + y < 21))
        one.rect(8, 9, 7, 1, DIRT[1]).px(10, 7, DIRT[1])
        one.grid(3, 14, [".gg..", "gGgg.", ".gg.g"], {"g": GRASS[3], "G": LEAF[4]})
    m = alpha(one)
    lay(cv, x * 0, [GRASS[0]], alpha(one.copy().outline()) & ~m)
    cv.paste(one, 0, 0)
    return cv


def wall_top(var: int) -> Cv:
    """검은 둑 위로 늘어진 버들잎. 넓게 깔리므로 어둡고 조용하다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, HAIR[0])
    # 좁고 긴 잎을 저마다 다른 기울기로 흩는다. 가지를 세로로 그으면 넓게 깔릴 때 줄무늬가 선다.
    # 칸 끝을 넘는 잎은 두 장이 같아 어떻게 깔아도 이어진다
    r = rng(11410, var)
    leaves = [(22, 3, 1), (23, 13, -1), (5, 21, 1), (14, 20, -1)]
    for _ in range(900):
        a, b = int(r.integers(3, T - 6)), int(r.integers(1, T - 6))
        near = lambda q: math.hypot((a - q[0] + 12) % T - 12, ((b - q[1] + 12) % T - 12) * 0.8)
        if len(leaves) < 15 and min(map(near, leaves)) > 4.7:
            # 이웃한 잎끼리 기울기를 어긋내 줄기처럼 이어지지 않게 한다
            leaves.append((a, b, -min(leaves, key=near)[2]))
    for i, (px, py, way) in enumerate(leaves):
        lo, hi = ((LEAF[0], GRASS[0]), (LEAF[0], LEAF[0]), (GRASS[0], GRASS[1]), (LEAF[0], LEAF[0]))[i % 4]
        ln = 4 + i % 2
        for j in range(ln):
            qx = px + (round(way * j * 0.7) if way else j // 3)
            for ox in (0, -T, T):
                for oy in (0, -T):
                    cv.px(qx + ox, py + j + oy, hi if 0 < j < ln - 1 else lo)
                    if 0 < j < ln - 1:
                        cv.px(qx + 1 + ox, py + j + oy, lo)
    return cv


def hollow_lamp(cv: Cv, cx: int, cy: int) -> None:
    """뿌리 틈에 건 석류 등 하나와 둘레에 번진 빛"""
    x, y = mesh(cv.w, cv.h)
    d = np.hypot((x - cx) / 8.5, (y - cy) / 9.5) + (fbm(x, y, 3, 3, 11450, 1) - 0.5) * 0.25
    lay(cv, np.where(d < 0.62, 1, 0), [LACQ[0], RED[0]], d < 1.05)
    cv.rect(cx, cy - 9, 1, 4, BRASS[1])
    cv.grid(cx - 5, cy - 6, ["....kkk....", "..kkRRRkk..", ".kRRooRrrk.", "kRRoFFFork.", "kRoFWWWFok.", "kRoFWWWFok.", "krRoFFFork.", ".krRooork..", "..kkrrkk...", "..kGkGkG...", "..kkGkGk...", "....k.k...."],
            {"k": INK, "R": RED[2], "r": RED[1], "o": RED[3], "F": FIRE[3], "W": FIRE[4], "G": BRASS[2]})


# 뿌리의 길. 칸 끝을 넘는 자리(왼쪽·오른쪽의 y 12와 34, 두 칸 사이의 x 5와 16)는 번호가 달라도 같다
IN_F, OUT_F, IN_B, OUT_B = [(-6, 9), (0, 12)], [(24, 12), (30, 15)], [(-6, 32), (0, 34)], [(24, 34), (30, 36)]
FACE_ROOTS: list[list[tuple[list[Pt], float, float]]] = [
    [([(19, -4), (17, 5), *OUT_F], 2.2, 3.0), ([(8, -4), (9, 6), (14, 15), (16, 24), (16, 30)], 2.6, 3.0), ([*IN_F, (4, 17), (5, 24), (5, 30)], 3.0, 3.4)],
    [([(-2, -3), (10, 1), (19, 3), (22, 8), *OUT_F], 2.6, 3.0), ([(22, 2), (20, 13), (16, 24), (16, 30)], 2.0, 3.0), ([*IN_F, (3, 17), (5, 24), (5, 30)], 3.0, 3.4)],
    [([(3, -4), (2, 6), (5, 16), (5, 24), (5, 30)], 2.4, 3.4), ([(21, -4), (20, 6), *OUT_F], 2.0, 3.0), ([*IN_F, (9, 13), (15, 18), (16, 24), (16, 30)], 3.0, 3.0)],
]
BASE_ROOTS: list[list[tuple[list[Pt], float, float]]] = [
    [([(5, 18), (5, 24), (3, 34), (5, 44), (4, 50)], 3.4, 3.6), ([(16, 18), (16, 24), (18, 31), *OUT_B], 3.0, 3.0), ([*IN_B, (8, 37), (12, 44), (14, 50)], 3.0, 3.2)],
    [([(16, 18), (16, 24), (15, 30), (19, 33), *OUT_B], 3.0, 3.0), ([(17, 30), (19, 39), (18, 50)], 2.6, 3.4), ([*IN_B, (3, 40), (2, 50)], 3.0, 3.2), ([(5, 18), (5, 24), (9, 33), (10, 42), (11, 50)], 3.4, 3.4)],
    [([(16, 18), (16, 24), (12, 32), (6, 42), (5, 50)], 3.0, 3.6), ([(5, 18), (5, 24), (9, 31), (17, 34), *OUT_B], 3.4, 3.0), ([*IN_B, (5, 38), (13, 42), (18, 50)], 3.0, 3.0)],
]


def root(cv: Cv, pts: list[Pt], r0: float, r1: float, seed: int, ramp: Sequence[str] = BARK) -> None:
    path = smooth([(a, b, 1.0) for a, b in pts], 6)
    n = len(path) - 1
    one = like(cv)
    tube(one, [(a, b, r0 + (r1 - r0) * i / n) for i, (a, b, _) in enumerate(path)], list(ramp), seed, 1.1)
    over(cv, one, INK)


def wall_column(var: int) -> tuple[Cv, Cv]:
    """물에서 솟은 버드나무 뿌리가 얽힌 둑. 두 칸을 한 번에 그려 나눈다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    # 뿌리 사이의 어둠. 아래로 갈수록 늪의 푸른 기운이 비친다
    n = fbm(x, y, 4, 3, 11500, 2)
    lay(cv, clean((n + (y - 24) / 60 > 0.62) + 0.0, 2), [INK, GRASS[0]])
    if var == 1:
        hollow_lamp(cv, 11, 13)
    for k, (pts, r0, r1) in enumerate(BASE_ROOTS[var]):
        root(cv, pts, r0, r1, 11510 + k)
    low = cv.im.crop((0, T, T, h))
    for k, (pts, r0, r1) in enumerate(FACE_ROOTS[var]):
        root(cv, pts, r0, r1, 11520 + k)
    cv.im.paste(low, (0, T))
    # 뿌리 등에 앉은 이끼
    lit = (np.array(cv.im)[:, :, 0] >= 0x5c) & (np.array(cv.im)[:, :, 2] > 0x30)
    e = fbm(x, y, 3.0, 2.4, 11530 + var, 2)
    lay(cv, (e > 0.66) + 0.0, [GRASS[2], GRASS[3]], lit & (e > 0.55) & (x > 1) & (x < T - 2) & (np.abs(y - 24) > 2))
    # 늘어진 버들가지. 양 끝의 길이를 고정해 이웃 칸과 이어진다
    r = rng(11540, var)
    drop = [5, *(int(v) for v in r.integers(3, 9, 11)), 5]
    for i in range(T):
        ln = drop[i // 2] if i % 2 == 0 else max(2, drop[i // 2] - 2)
        for j in range(ln):
            c = GRASS[3] if j == ln - 1 else GRASS[4] if (i + j * 2) % 5 == 0 else GRASS[2] if (i + j) % 3 else GRASS[1]
            cv.px(i, j, c)
        cv.px(i, ln, INK if cv.im.getpixel((i, ln))[0] < 0xc0 else RED[0])
        cv.px(i, 0, GRASS[1])
    # 발치의 이끼와 진흙
    foot = [44, *(int(v) for v in r.integers(42, 46, 5)), 44]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        for j in range(int(bot[i]), h):
            k = j - int(bot[i])
            cv.px(i, j, GRASS[3] if k == 0 and i % 4 else GRASS[2] if k < 2 else GRASS[1] if j < h - 1 or i % 3 else WET)
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"top{i}": wall_top(i) for i in range(2)} | {f"floor{i}": floor(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)}
    out |= {f"water{i}": water(i) for i in range(3)} | {f"ford{i}": ford(i) for i in range(3)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    return {f"{ID}_{k}": v for k, v in out.items()} | shores()


# ---------------------------------------------------------------- 소품

def shape(cv: Cv, cx: float, prof: Sequence[tuple[float, float]], lev: Callable[[np.ndarray, np.ndarray, np.ndarray], np.ndarray], ramp: Sequence[str], line: str | None = INK) -> np.ndarray:
    """돌림판으로 빚은 꼴. prof는 (y, 반폭), lev는 (x, y, 가로 비율)로 밝기를 낸다"""
    x, y = mesh(cv.w, cv.h)
    ys, hs = zip(*prof)
    half = np.interp(y, ys, hs)
    m = (y >= ys[0]) & (y <= ys[-1]) & (np.abs(x - cx) <= half)
    return paint(cv, lev(x, y, (x - cx) / np.maximum(half, 1)), ramp, m, line)


def pome(cv: Cv, cx: int, cy: int, r: int, up: bool = False, k: int = 0, line: str = INK) -> None:
    """석류 모양 등. 껍질 한쪽이 벌어져 알알이 든 빛이 보인다. up이면 꼭지가 위로 선다"""
    one = like(cv)
    x, y = mesh(cv.w, cv.h)
    way = -1 if up else 1
    # 왕관 같은 꼭지
    h, b = max(2, round(r * 0.55)), cy + way * (r - 1)
    for q, lean in ((-1, -0.32), (1, 0.32), (0, 0.0)):
        w = max(1.0, r * 0.24)
        gx = cx + q * r * 0.30
        one.poly([(round(gx - w), b), (round(gx + w), b), (round(gx + lean * r), b + way * (h + (q == 0)))], (BRASS[1], BRASS[2], BRASS[2])[q + 1] if r > 4 else BRASS[2])
    if r > 6:
        one.rect(cx - round(r * 0.45), b - (0 if up else 1), round(r * 0.9) + 1, 2, BRASS[3])
    nx, ny = (x - cx) / (r + 0.35), (y - cy) / (r * 0.94 + 0.35)
    d = np.hypot(nx, ny)
    core = 1 - np.hypot(nx * 1.05 - 0.1, ny - 0.08)
    lev = 1.0 + core * (3.0 + 0.5 * k) - nx * 0.7 - ny * 0.4
    if r > 6:
        # 껍질의 여섯 모
        lev = lev + np.where(np.abs(np.sin(np.arcsin(np.clip(nx, -1, 1)) * 3.0 + 0.5)) < 0.16, -0.7, 0)
    body = like(cv)
    lay(body, clean(np.clip(np.floor(lev), 0, 3)), POME, d <= 1)
    over(one, body, line)
    if r > 6:
        # 벌어진 틈
        t = (y - cy) / (r * 0.74)
        gap = r * 0.46 * np.sqrt(np.clip(1 - t * t, 0, 1))
        mid = cx + r * 0.10 + t * r * 0.10
        m = (np.abs(t) < 1) & (np.abs(x - mid) <= gap)
        rim_ = (np.abs(t) < 1.12) & (np.abs(x - mid) <= gap + 1.2) & ~m
        lay(one, x * 0, [GLOW], rim_ & (d < 0.95))
        seed = (np.floor(x + (np.floor(y / 2) % 2)) % 2).astype(int)
        hot = 1 - np.hypot((x - mid) / (r * 0.5), t)
        lay(one, np.clip(np.floor(1.2 + hot * 2.4 + seed * 1.0 - (y % 2) * 0.6 + 0.4 * k), 0, 3), [FIRE[1], FIRE[2], FIRE[3], FIRE[4]], m)
    elif r >= 4:
        one.rect(cx - 1, cy - 1, 3, 3, FIRE[3]).rect(cx, cy - 1, 2, 2, FIRE[4])
    else:
        one.rect(cx, cy, 1, 1, FIRE[4])
    over(cv, one, line)


def lamp(k: int) -> Cv:
    """옻칠한 대 위에 꼭지를 세워 올린 석류 등"""
    cv = Cv(32, 56)
    cx = 15
    turned = lambda x, y, u: 3.0 - u * 1.8
    shape(cv, cx, [(47, 5), (50, 9), (53, 11)], lambda x, y, u: 3.6 - u * 1.6 - (y - 47) * 0.25, LACQUER)
    shape(cv, cx, [(33, 2.4), (37, 1.8), (41, 3.4), (44, 1.9), (47, 3)], turned, LACQUER)
    shape(cv, cx, [(39.6, 3.6), (41.4, 3.6)], lambda x, y, u: 2.6 - u * 1.6, GOLD)
    shape(cv, cx, [(30, 9), (31.5, 9), (33.5, 4)], lambda x, y, u: 3.0 - u * 1.4 - (y > 31), GOLD)
    # 잎 두 장
    for pts, c in (([(8, 30), (2, 27), (1, 23), (5, 24), (9, 28)], 0), ([(22, 30), (28, 28), (30, 24), (26, 24), (21, 28)], 1)):
        one = like(cv)
        one.poly(pts, LEAF[3 - c]).line([pts[0], pts[2]], LEAF[1])
        over(cv, one)
    pome(cv, cx, 19, 11, True, k)
    out = ink(cv)
    for px, py in ((1, 12), (29, 8), (28, 19)) if k == 0 else ((2, 8), (30, 14), (3, 18)):
        out.px(px, py, FIRE[3])
    return out


def smoke(k: int) -> Cv:
    """쑥을 태우는 모깃불. 질화로에 얹은 쑥 다발에서 연기가 구불구불 오른다"""
    cv = Cv(38, 50)
    cx = 18
    # 연기. 뭉게뭉게 부푼 덩이가 장마다 한 마디씩 오른다. 한 줄로 이으면 리본으로 보인다
    x, y = mesh(38, 50)
    lev, m = np.zeros(x.shape), np.zeros(x.shape, bool)
    for i in reversed(range(6)):
        t = (i + k / 3) / 6
        rad = 2.2 + 3.0 * math.sin(min(t * 1.5, 1) * math.pi / 2) - max(0, t - 0.7) * 9
        px, py = cx + math.sin(t * 8.5) * (1.5 + 5.5 * t), 24 - t * 21
        # 덩이마다 옆에 작은 덩이를 붙여 가장자리가 뭉게뭉게 울퉁불퉁하다
        for dx, dy, s in ((rad * 0.8, rad * 0.35, 0.62), (-rad * 0.75, rad * 0.2, 0.66), (0, 0, 1)):
            nx, ny = (x - px - dx) / (rad * s), (y - py - dy) / (rad * s * 0.9)
            on = np.hypot(nx, ny) <= 1
            lev = np.where(on, 2.3 - nx * 1.1 - ny * 1.5, lev)
            m |= on
    paint(cv, lev, [STEEL[1], STEEL[2], STEEL[3], STEEL[4]], m)
    # 새끼로 묶어 얹은 쑥 다발. 끝이 타들어 가 붉다. 잎을 세우면 화분으로 보인다
    herb = like(cv)
    d = np.hypot((x - cx) / 11.5, (y - 31) / 6.5)
    lay(herb, clean(np.clip(np.floor(2.9 - (x - cx) / 14 - (y - 26) * 0.22 + (fbm(x + y * 1.5, y, 3, 2.2, 11620, 2) - 0.5) * 3.4), 0, 3)), [GRASS[0], LEAF[1], LEAF[2], LEAF[3]], d <= 1)
    for a, b, ln in ((-14, 30, 5), (-13, 28, 4), (10, 29, 5), (9, 27, 4)):
        herb.line([(cx + a, b), (cx + a + ln, b + (1 if a < 0 else -1))], LEAF[3])
    herb.line([(cx - 5, 26), (cx - 6, 32)], PAPER[2], 2).line([(cx + 5, 26), (cx + 6, 32)], PAPER[1], 2)
    over(cv, herb)
    glow = like(cv)
    glow.oval(cx - 4, 24, 9, 5, FIRE[1]).oval(cx - 3, 25, 7, 3, FIRE[2]).rect(cx - 1 + k % 2, 25, 3, 1, FIRE[4])
    for i, a in enumerate((-10, -2, 2, 9)):
        glow.rect(cx + a, 31, 2, 1, (FIRE[2], FIRE[3], FIRE[1])[(i + k) % 3])
    cv.paste(glow, 0, 0)
    # 질화로
    clay = [HAIR[0], LACQ[1], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
    shape(cv, cx, [(33, 14), (35, 14.5), (40, 13), (45, 8.5), (48, 9.5)], lambda x, y, u: 3.7 - u * 1.7 - (y - 33) * 0.10, clay)
    shape(cv, cx, [(32, 15.5), (34.4, 15.5)], lambda x, y, u: 4.4 - u * 1.5 - (y > 33) * 1.4, clay)
    for a in (-8, -1, 6):
        cv.oval(cx + a, 38, 4, 4, INK).rect(cx + a + 1, 39, 2, 2, (FIRE[2], FIRE[3], FIRE[2])[(k + a) % 3])
    return ink(cv)


def glassjar(cv: Cv, cx: float, foot: float, w: float, h: float, fill: float, cloth: Sequence[str], seed: int) -> None:
    """붉은 즙이 든 유리 항아리. fill은 차오른 높이의 비율"""
    top = foot - h
    prof = [(top, w * 0.62), (top + h * 0.14, w * 0.58), (top + h * 0.34, w * 0.98), (top + h * 0.62, w), (top + h * 0.90, w * 0.82), (foot, w * 0.74)]
    level = foot - h * 0.94 * fill
    m = shape(cv, cx, prof, lambda x, y, u: 2.0 - u * 0.8 + (np.abs(u) > 0.80) * 1.3, GLASS)
    x, y = mesh(cv.w, cv.h)
    half = np.interp(y, *zip(*prof))
    u = (x - cx) / np.maximum(half, 1)
    juice = m & (np.abs(x - cx) <= half - 1.4) & (y >= level) & (y < foot - 1)
    n = fbm(x, y, 5, 4, seed, 2) - 0.5
    lay(cv, clean(np.clip(np.floor(2.9 - u * 1.3 - (y - level) / h * 1.0 + n * 1.6), 0, 4)), JUICE, juice)
    lay(cv, x * 0, [ROSE[2]], juice & (y < level + 1))
    lay(cv, x * 0, [RED[3]], juice & (y >= level + 1) & (y < level + 2))
    # 왼쪽 어깨에서 흐르는 유리의 빛
    lay(cv, x * 0, [WHITE], m & (np.abs(u + 0.62) < 0.10) & (y > top + h * 0.34) & (y < top + h * 0.70))
    lay(cv, x * 0, [GLOW], m & (np.abs(u - 0.60) < 0.08) & (y > top + h * 0.60) & (y < top + h * 0.82))
    # 천을 덮고 끈으로 맨 뚜껑
    shape(cv, cx, [(top - 4, w * 0.40), (top - 2, w * 0.66), (top + 1, w * 0.70), (top + 4, w * 0.84)], lambda a, b, q: 2.8 - q * 1.2 + np.sin(a * 1.9) * 0.6, cloth)
    lay(cv, x * 0, [BRASS[2]], (np.abs(y - top - 1) < 0.6) & (np.abs(x - cx) <= w * 0.68))


def jars() -> Cv:
    """붉은 즙을 담은 유리 항아리 셋과 터진 석류"""
    cv = Cv(58, 46)
    linen = [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IVORY[3]]
    green = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
    glassjar(cv, 29, 36, 11, 28, 0.80, linen, 11701)
    glassjar(cv, 13, 41, 9.5, 23, 0.62, green, 11702)
    glassjar(cv, 45, 41, 9.5, 21, 0.40, green, 11703)
    # 반으로 쪼갠 석류
    one = like(cv)
    one.oval(22, 34, 14, 10, RED[1]).oval(22, 34, 13, 9, RED[2]).oval(24, 35, 10, 7, GLOW)
    one.grid(25, 36, ["rRrRrRrR", "RorRorRr", "rRoRrRoR", ".RrRorR.", "..rRrR.."], {"r": RED[1], "R": RED[2], "o": ROSE[2]})
    one.poly([(20, 36), (23, 37), (23, 41), (19, 42)], BRASS[2]).px(19, 38, None)
    over(cv, one)
    return ink(cv)


def ledger(cv: Cv, x: int, y: int, w: int, hue: Sequence[str]) -> None:
    """누워 쌓인 장부 한 권. 등에 붉은 실로 꿰맨 자국이 있다"""
    one = like(cv)
    one.rect(x, y, w, 6, hue[1]).rect(x, y, w, 1, hue[2]).rect(x + 1, y + 1, w - 5, 4, IVORY[2]).rect(x + 1, y + 1, w - 5, 1, IVORY[3])
    one.rect(x + 1, y + 3, w - 5, 1, IVORY[1]).rect(x, y + 5, w, 1, hue[0]).rect(x + w - 4, y, 4, 6, hue[1]).rect(x + w - 4, y, 4, 1, hue[2]).rect(x + w - 2, y + 1, 1, 4, RED[3])
    over(cv, one)


INDIGO, WINE, OLIVE = [BLUE[0], BLUE[1], BLUE[2]], [LACQ[0], RED[0], RED[1]], [LEAF[0], LEAF[1], LEAF[2]]


def books() -> Cv:
    """장부 더미와 산가지. 맨 위 권은 펼쳐져 있고 셈하던 산가지가 통에 꽂혔다"""
    cv = Cv(50, 40)
    for y, x, w, hue in ((32, 3, 30, INDIGO), (26, 5, 28, WINE), (20, 2, 29, OLIVE), (14, 5, 27, INDIGO)):
        ledger(cv, x, y, w, hue)
    # 펼친 장부. 글자 대신 금과 붉은 도장
    one = like(cv)
    one.poly([(2, 6), (11, 4), (18, 7), (25, 4), (35, 6), (33, 14), (25, 12), (18, 15), (11, 12), (4, 14)], IVORY[3])
    one.poly([(18, 7), (25, 4), (35, 6), (33, 14), (25, 12), (18, 15)], PAPER[3])
    one.line([(18, 7), (18, 14)], IVORY[1]).line([(4, 14), (11, 12), (18, 15), (25, 12), (33, 14)], PAPER[1])
    for j in range(3):
        one.line([(7, 7 + j * 2), (14, 7 + j * 2)], ROCK[3]).line([(21, 8 + j * 2), (27, 7 + j * 2)], ROCK[3])
    one.rect(29, 8, 3, 3, RED[2])
    over(cv, one)
    # 산가지 통
    for i, (a, b, c) in enumerate(((37, 6, 0), (40, 3, 1), (43, 5, 0), (46, 8, 1), (41, 8, 1))):
        one = like(cv)
        one.line([(39 + i % 4, 26), (a, b)], (PAPER[2], PAPER[3])[c], 2).rect(a, b, 2, 3, RED[2])
        over(cv, one, DIRT[0])
    shape(cv, 41, [(22, 6), (37, 6)], lambda x, y, u: 3.2 - u * 1.9 - ((x + 1) % 4 < 1) * 0.8, [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]])
    cv.rect(35, 25, 13, 2, BRASS[2]).rect(35, 33, 13, 2, BRASS[1])
    # 셈하다 흩어진 산가지
    one = like(cv)
    one.line([(22, 37), (33, 34)], PAPER[3], 2).line([(27, 34), (36, 38)], PAPER[2], 2).rect(22, 36, 2, 2, RED[2]).rect(35, 37, 2, 2, RED[2])
    over(cv, one)
    return ink(cv)


def net() -> Cv:
    """모기장을 친 평상. 앞자락 한쪽을 걷어 베개와 이불이 보인다"""
    cv = Cv(70, 62)
    x, y = mesh(70, 62)
    # 모기장 속의 푸른 어둠
    room = (y >= 9) & (y < 46) & (np.abs(x - 34) <= 24 + (y - 9) * 0.18)
    lay(cv, (y > 26) + 0.0, [WATER[0], TEAL[0]], room)
    # 베개와 이불
    ball(cv, 24, 40, 8, 4.4, [ROSE[0], ROSE[1], ROSE[2], GLOW], 0.2, 11801)
    ball(cv, 42, 42, 17, 6, [BLUE[1], BLUE[2], BLUE[3], BLUE[4]], 0.3, 11802, power=3.0)
    cv.rect(33, 38, 3, 8, IVORY[3])
    # 성긴 그물. 올을 하나 건너 놓아 속이 비친다
    lit = (x + y * 0.5 < 34) + 0.0
    lay(cv, lit, [TEAL[1], TEAL[2]], room & ((np.floor(x) + np.floor(y)) % 4 == 0))
    lay(cv, lit, [TEAL[1], TEAL[2]], room & ((np.floor(x) - np.floor(y)) % 4 == 0))
    # 걷어 올려 모인 자락. 흰빛이 도는 천으로 모기장임을 알린다
    pale = [TEAL[1], TEAL[2], TEAL[3], WATER[4], STEEL[4], WHITE]
    for way in (-1, 1):
        t = np.clip((y - 9) / 40, 0, 1)
        far = 34 + way * (25 + t * 7)
        near = 34 + way * np.interp(t, [0, 0.25, 0.55, 0.75, 1], [3, 14, 22, 24, 21])
        lo, hi = np.minimum(far, near), np.maximum(far, near)
        s = (x - lo) / np.maximum(hi - lo, 1) * 13
        paint(cv, 0.6 + pleats(s, 11810 + way, 3.4) * 4.2 - way * 0.4, pale, (x >= lo) & (x <= hi) & (y >= 9) & (y < 50))
        one = like(cv)
        one.rect(round(34 + way * 27) - 5, 34, 10, 3, RED[2]).rect(round(34 + way * 27) - 5, 34, 10, 1, RED[3])
        over(cv, one)
    # 처마처럼 두른 윗단
    scallop = 13 + np.abs(np.sin((x - 34) / 9.6 * math.pi)) * 4
    paint(cv, 3.6 - (y - 5) * 0.25 + np.sin(x * 1.3) * 0.7 - (x - 34) / 40, pale, (y >= 5) & (y <= scallop) & (np.abs(x - 34) <= 27 + (y - 5) * 0.2))
    lay(cv, x * 0, [RED[2]], (np.abs(y - 6) < 1) & (np.abs(x - 34) <= 27))
    for px in (6, 62):
        shape(cv, px, [(3, 1.6), (50, 1.6)], lambda a, b, u: 3.4 - u * 1.6 - (b % 9 < 1) * 1.6, [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]])
    # 평상
    lay_wood = lambda a, b, u: 3.8 - (b > 51) * 1.4 - (a % 11 < 1) * 1.4 + (fbm(a, b, 8, 1.3, 11820, 2) - 0.5) * 1.8
    shape(cv, 34, [(47, 32), (55, 32)], lay_wood, WOOD)
    for px in (6, 24, 44, 62):
        shape(cv, px, [(55, 2.4), (59, 2.0)], lambda a, b, u: 2.6 - u, WOOD)
    # 벗어 둔 신
    one = like(cv)
    one.rect(29, 57, 6, 3, PAPER[1]).rect(30, 57, 3, 1, DIRT[0]).rect(37, 57, 6, 3, PAPER[1]).rect(38, 57, 3, 1, DIRT[0])
    over(cv, one)
    return ink(cv)


def padlock(cv: Cv, cx: int, cy: int, s: int, ramp: Sequence[str]) -> None:
    """붕어처럼 불룩한 자물쇠. 고리가 크고 열쇠 구멍이 또렷하다"""
    one = like(cv)
    one.oval(cx - s + 1, cy - s - 3, s * 2 - 1, s * 2, STEEL[2]).oval(cx - s + 2, cy - s - 2, s * 2 - 3, s * 2, None)
    body = like(cv)
    ball(body, cx, cy + 1, s + 1.0, s * 0.92, ramp, 0.6, 3, 0.2, power=3.0)
    over(one, body)
    # 가로획을 넣으면 글자로 읽힌다
    one.rect(cx, cy, 2, 2, INK).rect(cx, cy + 2, 1, 1, INK)
    over(cv, one)


def safe() -> Cv:
    """자물쇠 넷을 채운 나무 금고. 쇠띠를 두르고도 못 미더워 자물쇠를 모양마다 달았다"""
    cv = Cv(46, 46)
    x, y = mesh(46, 46)
    cx = 22
    for px in (7, 37):
        shape(cv, px, [(38, 3.4), (43, 2.6)], lambda a, b, u: 2.6 - u, WOOD)
    grain = lambda a, b: (fbm(a * 1.0, b, 9, 1.4, 11851, 2) - 0.5) * 2.2
    shape(cv, cx, [(9, 19), (39, 19)], lambda a, b, u: 3.2 - u * 0.8 - (b - 9) / 34 + grain(a, b), LACQUER)
    shape(cv, cx, [(4, 17), (9, 20.5)], lambda a, b, u: 4.5 - u * 0.8 + grain(a, b) * 0.6, LACQUER)
    # 쇠띠와 리벳
    iron = [NIGHT[0], STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
    for y0 in (10, 23, 36):
        paint(cv, 3.0 - (y - y0) * 0.9 - (x - cx) / 40, iron, (y >= y0) & (y < y0 + 3) & (np.abs(x - cx) <= 19.4))
        for px in range(5, 41, 7):
            cv.px(px, y0 + 1, STEEL[4])
    for px in (4, 38):
        paint(cv, 3.0 - (x - px) * 0.8, iron, (x >= px) & (x < px + 3) & (y >= 9) & (y <= 39))
    cv.rect(cx, 13, 1, 23, INK)
    for a, b, s, ramp in ((13, 19, 4, GOLD), (31, 19, 3, [RED[0], RED[1], RED[2], RED[3], GLOW]), (13, 32, 3, [TEAL[0], TEAL[1], TEAL[2], TEAL[3], WATER[4]]), (31, 32, 4, GOLD)):
        padlock(cv, a, b, s, ramp)
    return ink(cv)


SEAT = (158, 142)


def coins(cv: Cv, x: int, y: int, n: int) -> None:
    """꿰미로 쌓은 엽전"""
    one = like(cv)
    for k in range(n):
        one.rect(x, y - k * 2, 8, 2, BRASS[2 - k % 2]).rect(x, y - k * 2, 5, 1, BRASS[3]).rect(x + 7, y - k * 2, 1, 2, BRASS[0])
    over(cv, one, DIRT[0])


def abacus(cv: Cv, x0: int, y0: int, x1: int, y1: int) -> None:
    """침상 등받이 노릇을 하는 커다란 주판. 석류알을 꿰었다"""
    x, y = mesh(cv.w, cv.h)
    lay(cv, x * 0, [HAIR[0]], (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1))
    bar = y0 + round((y1 - y0) * 0.34)
    r = rng(11880)
    for px in range(x0 + 8, x1 - 4, 9):
        cv.rect(px, y0, 1, y1 - y0, PAPER[1])
        up = int(r.integers(0, 2))
        rows = [y0 + 7 + up * 5] + [bar + 8 + q * 6 + (4 if q >= int(r.integers(1, 4)) else 0) for q in range(4)]
        for q, by in enumerate(rows):
            if by < y1 - 2:
                cv.grid(px - 3, by - 2, ["..kkk..", ".kRRrk.", "kRorrrk", ".krrdk.", "..kkk.."], {"k": INK, "R": RED[3] if q else BRASS[3], "o": GLOW, "r": RED[2] if q else BRASS[2], "d": RED[1] if q else BRASS[1]})
    wood = lambda m, lev: paint(cv, lev + (fbm(x, y, 9, 2, 11881, 2) - 0.5) * 1.4, LACQUER, m)
    wood((x >= x0) & (x <= x1) & (np.abs(y - bar) <= 1.2), 4.0 - (y - bar))
    for a, b, c, d in ((x0 - 3, y0 - 3, x1 + 3, y0 + 1), (x0 - 3, y1 - 1, x1 + 3, y1 + 3)):
        wood((x >= a) & (x <= c) & (y >= b) & (y <= d), 4.6 - (y - b) * 0.6)
    for a in (x0 - 3, x1 - 1):
        wood((x >= a) & (x <= a + 4) & (y >= y0 - 3) & (y <= y1 + 3), 4.4 - (x - a) * 0.7)
        for b in (y0 - 3, y1 - 1):
            cv.rect(a, b, 5, 5, BRASS[1]).rect(a, b, 4, 1, BRASS[3]).rect(a, b, 1, 4, BRASS[3]).px(a + 2, b + 2, BRASS[0])


def seat() -> Cv:
    """피 부자의 자리: 붉은 비단 모기장을 드리운 침상과 돈궤.

    왕은 폭 100, 키 120쯤이고 앞에 선다. 휘장의 꼭대기는 머리 위로, 등과 돈궤와 장부는 양옆으로 나온다
    """
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    cx = 78
    # 휘장 속의 자줏빛 어둠. 붉은 치마를 입은 왕이 도드라지게 비단과 색을 가른다
    inside = (np.abs(x - cx) <= np.interp(y, [16, 40, 70, 120], [10, 44, 58, 60])) & (y >= 16) & (y < 122)
    d = np.hypot((x - cx) / 62, (y - 66) / 58) + (fbm(x, y, 16, 12, 11901, 2) - 0.5) * 0.3
    lay(cv, clean(np.where(d < 0.55, 2, np.where(d < 0.85, 1, 0)), 2), [INK, PURPLE[0], PURPLE[1]], inside)
    lay(cv, x * 0, [ROSE[0]], inside & (((x + y) % 6 == 0) | ((x - y) % 6 == 0)) & (y < 60) & (d > 0.3))
    abacus(cv, 34, 50, 122, 100)
    # 양쪽으로 걷은 비단 자락
    for way in (-1, 1):
        far = np.interp(y, [8, 20, 34, 50, 70, 84, 100, 126], [12, 30, 46, 58, 66, 67, 70, 73])
        near = np.interp(y, [8, 22, 36, 50, 66, 82, 88, 104, 126], [0, 3, 18, 33, 46, 53, 53, 50, 47])
        a, b = cx + way * near, cx + way * far
        lo, hi = np.minimum(a, b), np.maximum(a, b)
        u = (x - lo) / np.maximum(hi - lo, 1)
        fold = pleats(u * 24, 11910 + way, 7.0)
        lev = 0.4 + fold * 4.4 - way * 0.35 - np.clip((y - 90) / 40, 0, 1) * 0.6
        lev = np.where(np.abs(y - 84) < 5, lev - 0.6, lev)
        m = (x >= lo) & (x <= hi) & (y >= 9) & (y < 126)
        paint(cv, lev, SILK, m)
        # 안쪽 자락의 금실 단
        trim = m & (np.abs(x - a) < 2.6) & (y > 20)
        lay(cv, (np.floor(y) % 5 < 2) + 1.0, [BRASS[0], BRASS[1], BRASS[3]], trim)
        # 묶은 금줄과 술
        one = like(cv)
        tx = round(cx + way * 60)
        one.rect(tx - 9, 83, 18, 4, BRASS[1]).rect(tx - 9, 83, 18, 1, BRASS[3]).rect(tx - 9, 86, 18, 1, BRASS[0])
        one.rect(tx - way * 7 - 2, 87, 4, 3, BRASS[2]).rect(tx - way * 7 - 2, 90, 5, 8, BRASS[1]).rect(tx - way * 7 - 1, 90, 1, 8, BRASS[3]).rect(tx - way * 7 + 1, 90, 1, 8, BRASS[3])
        over(cv, one)
    # 테에서 퍼지는 겉자락. 끝이 물결치고 금술이 달렸다
    half = np.interp(y, [9, 16, 26, 38], [15, 24, 38, 47])
    q = (x - cx) / np.maximum(half, 1)
    hem = 31 + np.abs(np.sin(q * math.pi * 3)) * 5 + np.abs(q) * 3
    m = (y >= 9) & (np.abs(q) <= 1) & (y <= hem)
    paint(cv, 0.8 + pleats((q + 1) * 26, 11920, 5.4) * 4.6 - q * 0.5, SILK, m)
    lay(cv, x * 0, [BRASS[3]], m & (y > hem - 2.4) & (y <= hem - 1))
    lay(cv, x * 0, [BRASS[1]], m & (y > hem - 1))
    for k in range(7):
        tx = round(cx + (k - 3) / 3 * 44)
        ty = round(31 + abs((k - 3) / 3) * 3)
        one = like(cv)
        one.rect(tx - 1, ty - 1, 3, 2, BRASS[3]).rect(tx - 1, ty + 1, 3, 5, BRASS[1]).rect(tx, ty + 1, 1, 5, BRASS[2])
        over(cv, one)
    # 꼭대기의 금테와 석류
    shape(cv, cx, [(6, 13), (8, 16.5), (11, 16)], lambda a, b, u: 3.6 - u * 1.4 - (b > 9) * 1.2, GOLD)
    one = Cv(w, h)
    one.poly([(74, 2), (76, 4), (78, 1), (80, 4), (82, 2), (81, 7), (75, 7)], BRASS[3]).rect(75, 5, 7, 3, BRASS[2]).rect(80, 4, 1, 4, BRASS[1])
    over(cv, one)
    # 침상: 두툼한 요와 옻칠한 틀
    for way in (-1, 1):
        ball(cv, cx + way * 45, 110, 11, 7.5, [TEAL[0], TEAL[0], TEAL[1], TEAL[2], TEAL[3]], 0.2 - way * 0.3, 11930 + way, 0.4, power=2.6)
        one = like(cv)
        one.oval(round(cx + way * 53) - 4, 105, 8, 11, BRASS[1]).oval(round(cx + way * 53) - 3, 106, 6, 9, BRASS[2]).rect(round(cx + way * 53) - 1, 109, 2, 3, RED[2])
        over(cv, one)
    shape(cv, cx, [(110, 48), (113, 55), (120, 57)], lambda a, b, u: 3.6 - (b - 110) * 0.28 - u * 0.5 + np.sin(a * 0.5) * 0.35, [TEAL[0], TEAL[0], TEAL[1], TEAL[2], TEAL[3]])
    lay(cv, (np.floor(x) % 6 < 3) + 0.0, [BRASS[1], BRASS[3]], (np.abs(y - 118) < 1) & (np.abs(x - cx) <= 56))
    shape(cv, cx, [(121, 62), (134, 62)], lambda a, b, u: 3.8 - (b - 121) * 0.12 - u * 0.5 + (fbm(a, b, 11, 1.6, 11940, 2) - 0.5) * 1.6 + (b < 123) * 1.0, LACQUER)
    for k in range(7):
        px = cx - 48 + k * 16
        cv.rect(px - 6, 125, 13, 7, LACQ[0]).rect(px - 5, 126, 11, 5, RED[0])
        cv.grid(px - 3, 126, ["..y.y..", "..rRr..", ".rRwRr.", ".rRwRr.", "..rrr.."], {"y": BRASS[2], "r": RED[1], "R": RED[2], "w": GLOW})
    for px in (cx - 54, cx + 54):
        shape(cv, px, [(134, 5), (139, 4)], lambda a, b, u: 3.0 - u, LACQUER)
    # 왼쪽: 뚜껑이 열린 돈궤
    one = like(cv)
    shape(one, 20, [(92, 15), (103, 17)], lambda a, b, u: 2.4 - u * 0.6 + (b < 94) * 2, LACQUER)
    one.rect(8, 95, 24, 7, HAIR[0])
    over(cv, one)
    for i, (px, py, n) in enumerate(((6, 109, 6), (15, 109, 8), (24, 109, 5))):
        coins(cv, px, py, n)
    one = like(cv)
    shape(one, 20, [(110, 18), (138, 17)], lambda a, b, u: 3.4 - u * 0.9 - (b - 110) / 30 + (fbm(a, b, 9, 1.5, 11950, 2) - 0.5) * 1.8, WOOD)
    one.rect(2, 110, 36, 3, BRASS[1]).rect(2, 110, 36, 1, BRASS[3]).rect(2, 134, 36, 3, BRASS[1]).rect(2, 134, 36, 1, BRASS[2])
    for px in (2, 34):
        one.rect(px, 110, 4, 28, BRASS[1]).rect(px, 110, 1, 28, BRASS[3]).rect(px + 3, 111, 1, 27, BRASS[0])
    over(cv, one)
    padlock(cv, 20, 122, 5, GOLD)
    # 오른쪽: 높이 쌓은 장부와 즙 항아리, 잔에 꽂은 은 빨대
    glassjar(cv, 147, 126, 9, 26, 0.7, [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IVORY[3]], 11960)
    for y0, x0, ln, hue in ((132, 117, 38, INDIGO), (126, 120, 34, WINE), (120, 116, 26, OLIVE), (114, 119, 23, INDIGO), (108, 117, 24, WINE)):
        ledger(cv, x0, y0, ln, hue)
    one = like(cv)
    one.line([(130, 101), (137, 88)], STEEL[4], 2).line([(131, 101), (138, 88)], STEEL[2])
    over(cv, one)
    one = like(cv)
    one.grid(122, 97, ["wwwwwwwwwwww", "wrRRRRRRRrwi", "iwwwwwwwwwii", ".wiiiiiiiid.", ".wiiiiiiidd.", "..wiiiiidd..", "...wiiid....", "...wiiid....", "..wiiiidd..."], {"w": IVORY[3], "i": IVORY[2], "d": IVORY[1], "r": RED[1], "R": RED[2]})
    over(cv, one)
    # 휘장 양쪽에 건 석류 등
    for px in (13, 144):
        cv.rect(px, 40, 1, 12, BRASS[2])
        pome(cv, px, 60, 10)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {f"smoke{k}": smoke(k) for k in range(3)} | {f"lamp{k}": lamp(k) for k in range(2)}
    out |= {"jars": jars(), "books": books(), "net": net(), "safe": safe(), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

MID, POND_Y = 240, 77
HOUSE = (232, 104)


def bank_line() -> np.ndarray:
    """물가의 선. 가운데는 뒤로 물러나고 양옆은 앞으로 파고든다"""
    x, _ = mesh(BW, BH)
    side = np.clip((np.abs(x - MID) - 128) / 112, 0, 1)
    return np.round(114 + side**1.3 * 38 + (fbm(x, x * 0, 26, 9, 12001, 2) - 0.5) * 6)


def sky(cv: Cv) -> None:
    """비가 그친 뒤의 검푸른 밤. 누각 둘레만 석류빛으로 물들었다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 60, 8, 12010, 3) - 0.5
    lay(cv, clean(np.clip(np.floor(y / 34 + n * 2.0), 0, 2), 3), [WATER[0], LEAF[0], TEAL[0]])
    # 가로로 누운 구름결을 따라 번지게 한다. 결이 없으면 붉은 산으로 보인다
    halo = 1 - np.hypot((x - MID) / 206, (y - 62) / 70) + (fbm(x, y, 46, 3.2, 12012, 3) - 0.5) * 0.7
    lay(cv, clean(np.clip(np.floor(halo * 5), 0, 2), 3), [PURPLE[0], LACQ[0], RED[0]], halo > 0.0)
    r = rng(12011)
    for _ in range(46):
        px, py = int(r.integers(0, BW)), int(r.integers(6, 60))
        if halo[py, px] < 0:
            cv.px(px, py, (TEAL[2], WATER[4], GLOW)[int(r.integers(3))])


def far_wood(cv: Cv) -> None:
    """건너편의 버드나무 숲과 낮은 물안개"""
    x, y = mesh(BW, BH)
    r = rng(12020)
    for k, (base, tall, ramp) in enumerate(((74, 30, [WATER[0], WATER[0], LEAF[0]]), (78, 19, [HAIR[0], LEAF[0], LEAF[0], TEAL[0]]))):
        clumps = []
        for bx in range(-10, BW + 20, 24 if k == 0 else 19):
            away = min(1.0, abs(bx - MID) / 170)
            hgt = tall * (0.6 + 0.6 * away) * r.uniform(0.8, 1.15)
            clumps.append((bx + r.uniform(-4, 4), base - hgt, r.uniform(13, 19), hgt * 1.25, r.uniform(-0.1, 0.1)))
        one = Cv(BW, BH)
        drape(one, clumps, ramp, 12021 + k)
        lay(cv, x * 0, [ramp[0]], (y >= base - 5) & (y < 90))
        cv.paste(one, 0, 0)
        # 안개는 숲 사이를 갈라 겹겹이 보이게 한다
        n = fbm(x, y, 44, 3.4, 12030 + k, 3)
        e = np.abs(y - base + 2) / 5 + (0.5 - n) * 3.0
        lay(cv, x * 0, [(TEAL[0], TEAL[1])[k]], clean((e < (0.6, 0.1)[k]) + 0.0, 2) > 0)


def madam(cv: Cv, ox: int, oy: int) -> None:
    """장지문 앞에 앉은 피 부자. 등불을 등져 빛깔이 가라앉았고, 유리 배에 찬 즙만 환하다.

    보랏빛 두건과 흰 털, 금방울 더듬이, 노란 소매, 은 빨대는 왕의 그림과 같다
    """
    x, y = mesh(cv.w, cv.h)
    # 날개와 더듬이
    for deg, ln in ((74, 19), (42, 20)):
        petal(cv, ox + 7, oy - 32, deg, ln, 3.8, [STEEL[1], STEEL[2], STEEL[3], STEEL[4], WHITE], 0.2, INK)
    for way, pts in ((-1, [(-5, -47), (-9, -52), (-15, -52), (-18, -49)]), (1, [(1, -47), (5, -52), (11, -53), (15, -50)])):
        cv.line([(ox + a, oy + b) for a, b in pts], INK, 2)
        a, b = pts[-1]
        cv.grid(ox + a - 2, oy + b - 2, [".kkk.", "kyYyk", "kYyyk", "kyydk", ".kkk."], {"k": INK, "y": BRASS[2], "Y": BRASS[3], "d": BRASS[1]})
    # 치마
    half = np.interp(y, [oy - 12, oy], [17, 25])
    m = (y >= oy - 12) & (y <= oy) & (np.abs(x - ox) <= half)
    paint(cv, 0.6 + pleats((x - ox + half) / half * 14, 12071, 4.4) * 2.6 - (x - ox) / 40, [LACQ[0], RED[0], RED[1]], m)
    lay(cv, x * 0, [BRASS[1]], m & (y >= oy - 3) & (y < oy - 1))
    # 유리 배와 그 속의 즙
    paint(cv, x * 0, [TEAL[1]], np.hypot((x - ox) / 19.5, (y - oy + 18) / 13) <= 1)
    d = np.hypot((x - ox) / 18.5, (y - oy + 18) / 12)
    wave = oy - 23 + np.sin((x - ox) * 0.30) * 1.2
    lay(cv, clean(np.clip(np.floor(2.9 - (x - ox) / 18 * 1.0 - (y - oy + 16) / 12 * 0.9), 0, 3)), [RED[0], RED[1], RED[2], RED[3]], (d < 1) & (y >= wave))
    lay(cv, x * 0, [TEAL[3]], (d < 1) & (y < wave))
    lay(cv, x * 0, [ROSE[2]], (d < 1) & (np.abs(y - wave) < 0.8))
    cv.line([(ox - 11, oy - 25), (ox - 14, oy - 20), (ox - 14, oy - 15)], WHITE, 2)
    # 장부와 두 소매
    book = like(cv)
    book.poly([(ox + 20, oy - 31), (ox + 28, oy - 28), (ox + 36, oy - 32), (ox + 36, oy - 20), (ox + 28, oy - 16), (ox + 20, oy - 19)], IVORY[3])
    book.poly([(ox + 28, oy - 28), (ox + 36, oy - 32), (ox + 36, oy - 20), (ox + 28, oy - 16)], PAPER[2]).line([(ox + 28, oy - 28), (ox + 28, oy - 16)], PAPER[0])
    for j in range(2):
        book.line([(ox + 22, oy - 26 + j * 3), (ox + 26, oy - 25 + j * 3)], ROCK[3])
    book.rect(ox + 31, oy - 26, 3, 3, RED[2])
    over(cv, book)
    gold = [BRASS[0], BRASS[1], BRASS[1], BRASS[2]]
    for way, pts in ((-1, [(-8, -31, 4.5), (-18, -28, 5), (-22, -21, 4)]), (1, [(8, -31, 4.5), (18, -28, 5), (22, -21, 3.6)])):
        arm = like(cv)
        tube(arm, [(ox + a, oy + b, r_) for a, b, r_ in pts], gold, 12072 + way, 0.3)
        over(cv, arm)
        ball(cv, ox + way * 22.5, oy - 17.5, 3.6, 2.4, [IVORY[1], IVORY[2], IVORY[3]], 0.2, 12075, 0.2)
        ball(cv, ox + way * 22.5, oy - 14, 2.8, 2.4, [BLUE[1], NIGHT[4], NIGHT[4]], 0.2, 12076, 0.2)
    # 털 깃, 두건, 얼굴
    ball(cv, ox - 1, oy - 31, 11, 3.8, [IVORY[1], IVORY[2], IVORY[3]], 0.3, 12077, 0.6)
    ball(cv, ox - 1, oy - 41, 11, 9.5, [PURPLE[0], PURPLE[1], PURPLE[1], PURPLE[2], PURPLE[3]], 0.3, 12078, 0.3)
    ball(cv, ox - 3, oy - 38, 9, 6.6, [IVORY[1], IVORY[2], IVORY[3], IVORY[3]], 0.3, 12079, 0.4)
    ball(cv, ox - 4, oy - 37, 6.8, 4.8, [NIGHT[3], NIGHT[4], STEEL[2]], 0.2, 12080, 0.2, line=None)
    cv.grid(ox - 9, oy - 40, ["rrr..rrr", "wkk..wkk", "wkk..wkk"], {"r": RED[1], "w": WHITE, "k": INK})
    cv.rect(ox - 4, oy - 46, 3, 3, TEAL[2]).px(ox - 4, oy - 46, TEAL[3]).oval(ox - 4, oy - 53, 5, 4, INK).rect(ox - 3, oy - 52, 3, 2, RED[2])
    # 은 빨대. 잔까지 굽어 내려간다
    pipe = [(ox - 6, oy - 35), (ox - 15, oy - 33), (ox - 27, oy - 31), (ox - 32, oy - 26)]
    cv.line(pipe, INK, 4).line(pipe, STEEL[4], 2).rect(ox - 15, oy - 35, 2, 4, BRASS[2])
    # 커다란 잔
    cv.grid(ox - 40, oy - 27, ["kkkkkkkkkkkkkk", "kwRRRRRRRRRRwk", "kwwwwwwwwwwwik", ".kwwiiiiiiiik.", "..kwwiiiiiik..", "...kkwiidkk...", ".....kwik.....", "...kkwiidkk...", "...kkkkkkkk..."],
            {"k": INK, "w": IVORY[3], "i": IVORY[2], "d": IVORY[1], "R": RED[2]})
    cv.rect(ox - 42, oy - 18, 18, 3, INK).rect(ox - 41, oy - 15, 2, 15, INK).rect(ox - 27, oy - 15, 2, 15, INK)


def house() -> Cv:
    """늪 한가운데 선 부잣집 누각. 처마마다 석류 등을 주렁주렁 달았다"""
    w, h = HOUSE
    cv = Cv(w, h)
    x, y = mesh(w, h)
    cx = w // 2
    # 물에 박은 기둥과 그 사이의 어둠
    lay(cv, x * 0, [INK], (y >= 88) & (y < 96) & (np.abs(x - cx) < 88))
    for px in range(cx - 88, cx + 89, 22):
        cv.rect(px - 2, 88, 5, 16, HAIR[0]).rect(px - 2, 88, 2, 16, LACQ[2]).rect(px - 2, 88, 1, 16, LACQ[3])
    # 불 켠 장지. 가운데가 가장 밝다
    glow = 1 - np.hypot((x - cx) / 104, (y - 62) / 52)
    lay(cv, clean(np.clip(np.floor(0.4 + glow * 5.2), 0, 4), 2), [LACQ[2], FIRE[1], FIRE[2], FIRE[3], FIRE[4]], (np.abs(x - cx) <= 86) & (y >= 26) & (y <= 82))
    # 양쪽 방의 문살과 붉은 발
    for way in (-1, 1):
        for b in range(2):
            x0 = cx + way * (47 + b * 20) + (0 if way > 0 else -19)
            for i in range(x0 + 4, x0 + 19, 5):
                cv.rect(i, 30, 1, 40, LACQ[2])
            for j in range(36, 70, 7):
                cv.rect(x0, j, 19, 1, LACQ[2])
            cv.rect(x0, 62, 19, 20, LACQ[1]).rect(x0 + 2, 65, 15, 13, LACQ[2]).rect(x0 + 2, 65, 15, 1, LACQ[4])
            cv.grid(x0 + 6, 68, ["..y.y..", "..rRr..", ".rRwRr.", ".rRwRr.", "..rrr.."], {"y": BRASS[2], "r": RED[1], "R": RED[2], "w": GLOW})
    madam(cv, cx + 3, 82)
    # 가운데 방의 걷은 휘장
    for way in (-1, 1):
        t = np.clip((y - 26) / 56, 0, 1)
        near = np.interp(t, [0, 0.16, 0.5, 1], [16, 34, 42, 40])
        m = (way * (x - cx) >= near) & (way * (x - cx) <= 46) & (y >= 26) & (y <= 82)
        s = (way * (x - cx) - near) / np.maximum(46 - near, 1) * 14
        paint(cv, 0.8 + pleats(s, 12050 + way, 4.0) * 4.0, SILK, m)
    # 기둥, 마루, 난간
    for px in (-87, -67, -46, 46, 67, 87):
        cv.rect(cx + px - 2, 24, 5, 60, INK).rect(cx + px - 1, 24, 3, 60, LACQ[2]).rect(cx + px - 1, 24, 1, 60, LACQ[4])
    cv.rect(cx - 98, 82, 197, 7, INK).rect(cx - 97, 83, 195, 2, LACQ[4]).rect(cx - 97, 85, 195, 3, LACQ[1])
    for px in range(cx - 94, cx + 94, 9):
        cv.rect(px, 85, 1, 3, LACQ[0])
    for way in (-1, 1):
        a, b = sorted((cx + way * 97, cx + way * 48))
        cv.rect(a, 74, b - a + 1, 3, INK).rect(a, 74, b - a + 1, 1, LACQ[4])
        for px in range(a, b, 6):
            cv.rect(px, 76, 2, 7, INK).rect(px, 76, 1, 7, LACQ[3])
    # 추녀가 번쩍 들린 기와지붕
    q = np.abs(x - cx) / 113
    lift = 11 * np.clip(q, 0, 1) ** 3.2
    t = np.clip((y + lift - 4) / 19, 0, 1)
    half = 58 + (113 - 58) * t**1.5
    m = (y >= 4 - lift * 0.2) & (y + lift <= 24) & (np.abs(x - cx) <= half)
    rib = np.floor((x - cx) / (0.55 + 0.45 * t) / 3.4) % 2
    lev = 2.0 + rib * 1.2 - t * 1.1 + (fbm(x, y, 9, 5, 12060, 2) - 0.5) * 1.2
    lev = np.where(y + lift > 21.6, 3 + rib, np.where(t < 0.08, 4.2, lev))
    paint(cv, lev, [INK, NIGHT[1], STEEL[0], STEEL[1], STEEL[2]], m)
    lay(cv, x * 0, [LACQ[3]], (np.abs(y + lift - 25) < 1) & (np.abs(x - cx) <= 111))
    lay(cv, x * 0, [BRASS[1]], (np.abs(y + lift - 26.5) < 0.6) & (np.abs(x - cx) <= 108) & (x % 4 < 2))
    # 용마루와 금빛 석류 장식
    cv.rect(cx - 60, 2, 121, 4, INK).rect(cx - 59, 3, 119, 1, STEEL[2]).rect(cx - 59, 4, 119, 1, STEEL[0])
    for way in (-1, 1):
        one = Cv(w, h)
        one.oval(cx + way * 60 - 4, 0, 9, 8, BRASS[1]).oval(cx + way * 60 - 3, 1, 5, 4, BRASS[3])
        over(cv, one)
    # 처마에 매단 등. 크고 작은 것이 번갈아 달렸다
    for i, px in enumerate((-104, -88, -74, -58, 58, 74, 88, 104)):
        big = i % 2 == (0 if i < 4 else 1)
        top = round(25 - 11 * (abs(px) / 113) ** 3.2)
        ln = 4 if big else 8
        cv.rect(cx + px, top, 1, ln, BRASS[1])
        pome(cv, cx + px, top + ln + (6 if big else 4), 6 if big else 4)
    return cv


def swamp(cv: Cv, wet: np.ndarray, ghost: Cv, glints: Sequence[tuple[int, int]]) -> None:
    """늪의 물낯. 누각의 붉은 빛은 붉은 채로, 나머지는 황록으로 뒤집혀 비친다"""
    x, y = mesh(BW, BH)
    src = np.array(ghost.im)[:, :, :3].astype(float)
    k = np.maximum(y - POND_Y, 0)
    d = np.maximum(y - 60, 1)
    u, v = (x - MID) / d * 40, 1500 / d
    sway = np.round((fbm(u, v, 9, 1.6, 12101, 2) - 0.5) * (3 + k * 0.45)).astype(int)
    sy, sx = np.clip(POND_Y - 1 - k * 1.7, 6, BH - 1).astype(int), np.clip(x.astype(int) + sway, 0, BW - 1)
    pick = src[sy, sx]
    lum = pick @ np.array([0.30, 0.59, 0.11])
    warm = (pick[:, :, 0] > pick[:, :, 1] * 1.45) & (pick[:, :, 0] > 0x70) | (pick[:, :, 0] > 0xe0)
    g = fbm(u, v, 13, 1.3, 12102, 2)
    # 물빛은 가로줄로만 바뀐다. 덩어리로 얼룩지면 풀밭으로 보인다
    lev = np.interp(lum, [15, 40, 70, 140], [0.9, 1.4, 1.8, 2.2]) + (fbm(x, y, 22, 0.9, 12106, 2) - 0.5) * 3.0 + k / 90
    # 건너편 물가에는 하늘빛이 가늘게 걸린다
    lev = np.where((k < 3) & (g > 0.4), 4, lev)
    under = np.abs(x + sway - MID)
    warm &= under > 100
    lay(cv, np.clip(np.floor(lev), 0, 4), [TEAL[0], GRASS[1], GRASS[2], GRASS[3], GRASS[4]], wet)
    # 가로로 길게 번들거리는 물결
    s = fbm(u, v, 20, 0.62, 12103, 2)
    lay(cv, (s > 0.76) + 0.0, [GRASS[4], LEAF[4]], clean(((s > 0.68) & (k > 3)) + 0.0) > 0 & wet)
    # 붉은 빛은 물결마다 끊겨 비친다
    fade = np.clip(1.15 - k / 60, 0, 1)
    red = np.interp(lum, [40, 90, 150, 215], [0.6, 1.7, 2.8, 4.2]) * (0.55 + 0.45 * fade)
    lay(cv, clean(np.clip(np.floor(red), 0, 4), 1), [RED[0], RED[1], RED[2], RED[3], FIRE[3]], wet & warm & (g > 0.36 + (1 - fade) * 0.22))
    # 누각 아래는 가로줄로 끊어 비춘다. 불 켠 가운데 방은 금빛, 양쪽 방은 붉은빛
    streak = fbm(x, y, 15, 0.8, 12105, 2)
    lay(cv, (streak > 0.60) + 0.0, [RED[1], RED[2]], wet & (streak > 0.44) & (under < 92))
    lay(cv, (streak > 0.58) + 0.0, [FIRE[2], FIRE[3]], wet & (streak > 0.46 + np.clip(under - 24, 0, 40) / 60) & (under < 46))
    # 줄에 매단 등마다 물 위로 길게 늘어진 빛기둥
    r = rng(12104)
    for px, rad in glints:
        for py in range(POND_Y + 5, 146, 2):
            t = (py - POND_Y) / 60
            if r.random() < 0.84 - t * 0.5:
                w = max(1, round(rad * (0.9 + t * 0.7) * r.uniform(0.4, 1.0)))
                a = px + int(r.integers(-1 - round(t * 3), 2 + round(t * 3))) - w
                for i in range(a, a + w * 2):
                    if 0 <= i < BW and wet[py, i]:
                        cv.px(i, py, FIRE[3] if abs(i - px) < 2 and t < 0.35 else RED[3] if abs(i - px) < w * 0.5 else RED[2] if t < 0.55 else RED[1])


def shadows(cv: Cv) -> None:
    """널다리에 줄을 선 작은 이웃들. 왼쪽은 빈 잔을 들고 가고 오른쪽은 붉은 잔을 들고 나온다"""
    for way in (-1, 1):
        a, b = sorted((MID + way * 98, MID + way * 238))
        deck = lambda px: 95 + round((abs(px - MID) - 98) * 0.06)
        for px in range(a, b + 1, 17):
            cv.rect(px, deck(px), 4, 13, INK).rect(px, deck(px) + 2, 1, 10, DIRT[1])
        for px in range(a, b + 1):
            cv.rect(px, deck(px) - 1, 1, 5, INK).px(px, deck(px), DIRT[3] if px % 9 else HAIR[0]).px(px, deck(px) + 1, DIRT[2] if px % 9 else HAIR[0]).px(px, deck(px) + 2, DIRT[0])
        for i in range(7 if way < 0 else 5):
            px = MID + way * (108 + i * (17 if way < 0 else 25))
            rows = CROWD[KINDS[(i * 2 + (way > 0)) % 6]]
            one = Cv(16, 18)
            # 밤빛에 가라앉은 털과 옷. 새까맣게 두면 누구인지 모른다
            lo, hi = PELT[KINDS[(i * 2 + (way > 0)) % 6]]
            rlo, rhi = ROBE[(i * 5 + (way > 0)) % 6]
            one.grid(2, 17 - len(rows), rows, {"b": lo, "B": hi, "r": rlo, "R": rhi, "e": INK, "w": IVORY[3], "n": FOX[2], "s": ROCK[2], "S": ROCK[4]})
            one.outline(INK)
            hand = 17 - len(rows) + next(j for j, row in enumerate(rows) if row.rstrip(".").endswith("rbbb"))
            cup = Cv(16, 18)
            cup.grid(10, hand - 3, ["www", "#i#".replace("#", "r" if way > 0 else "w"), ".i."], {"w": IVORY[3], "i": IVORY[1], "r": RED[3]})
            one.paste(cup.outline(INK), 0, 0)
            paste_in(cv, one, px - 8, deck(px) - 17)


FLYER = [["..WW.WW.", "...WWW..", "kkkkkk..", "s..kRRR.", "...kRrR.", "..k.RR.."], [".........", "WWW.WWW.", "kkkkkk..", "s..kRRR.", "..k.kRr.", ".....RR."]]


def flyers(cv: Cv, at: Sequence[tuple[int, int, bool]]) -> None:
    """배를 채워 돌아가는 수금원들"""
    for i, (px, py, flip) in enumerate(at):
        one = Cv(10, 8)
        one.grid(1, 1, FLYER[i % 2], {"W": STEEL[4], "k": INK, "s": STEEL[3], "R": RED[2], "r": GLOW})
        paste_in(cv, one.flip() if flip else one, px, py)


def ground(cv: Cv, bank: np.ndarray) -> None:
    """부들이 눌려 깔린 젖은 흙. 가운데는 두 빛깔만 남기고 등불이 닿는 앞쪽 물가만 밝다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    where = y >= bank
    calm = np.clip(1.35 - ((x - MID) / 196) ** 2 - ((y - 172) / 62) ** 2, 0, 1)
    warm = np.clip(1 - np.hypot((x - MID) / 170, (y - 108) / 40), 0, 1)
    g, f = fbm(u, v, 30, 3.0, 12201, 3), fbm(u, v, 9, 0.9, 12202, 2)
    lev = 2.0 + (g - 0.5) * (2.6 - calm * 0.9) + (f - 0.5) * 1.2 + warm * 1.2 - (1 - calm) * 0.5
    lay(cv, clean(np.clip(np.floor(lev), 0, 3), 3), [ROCK[1], WET, SOIL, MAT], where)
    # 이끼는 가장자리에서만 두꺼워진다
    e = fbm(u, v, 16, 2.2, 12203, 3)
    m = clean((e > 0.56 + calm * 0.16) + 0.0, 3) > 0
    lay(cv, clean((e > 0.66 + calm * 0.10) + 0.0, 2), [GRASS[1], GRASS[2]], m & where & (y > bank + 6))
    # 석류 등이 비춘 따뜻한 자리
    for lx, ly in ((80, 172), (400, 172)):
        d = np.hypot((x - lx) / 46, (y - ly) / 15) + (f - 0.5) * 0.7
        lay(cv, clean((d < 0.55) + 0.0, 2), [MAT, MATLIT], where & (clean((d < 0.95) + 0.0, 2) > 0))
    # 비가 그치고 고인 웅덩이에도 붉은 빛이 비친다. 싸움터를 비켜 양옆에만 둔다
    for px, py, rx in ((94, 219, 27), (388, 222, 25)):
        ry = rx * (py - 60) / 620
        d = np.hypot((x - px) / rx, (y - py) / ry) + (fbm(x, y * 3, 9, 8, 12205, 2) - 0.5) * 0.7
        # 이끼 얼룩과 헷갈리지 않게 물은 밤하늘빛으로 어둡게 칠한다
        lay(cv, x * 0, [HAIR[1]], (d < 1.2) & (y < py + ry * 0.4))
        lay(cv, x * 0, [ROCK[4]], (d < 1.14) & (y >= py + ry * 0.4))
        lay(cv, clean((d < 0.62) + 0.0, 2), [WATER[0], WATER[1]], d < 1)
        for k in range(3):
            lay(cv, x * 0, [(RED[2], RED[3], RED[1])[k]], (d < 0.9) & (y == round(py - ry * 0.4 + k * ry * 0.4)) & (np.abs(x - px + 3 - k * 3) < rx * (0.36 - k * 0.07)))
    # 눌린 부들 잎
    r = rng(12210)
    yy = 116.0
    while yy < BH + 4:
        s = (yy - 60) / 45
        xx = r.uniform(-10, 0)
        while xx < BW:
            px, py = int(xx), int(yy + r.uniform(-1.6, 1.6) * s)
            ix, iy = min(max(px, 0), BW - 1), min(max(py, 0), BH - 1)
            if py > bank[iy, ix] + 5:
                c, t = calm[iy, ix], r.random()
                if t < 0.62:
                    ln = round(s * r.uniform(3, 7))
                    tilt = round(r.uniform(-1, 1) * s * 0.8)
                    cv.line([(px, py + 1), (px + ln, py + tilt + 1)], WET if c > 0.3 else ROCK[1])
                    cv.line([(px, py), (px + ln, py + tilt)], MAT if c > 0.3 else MATLIT)
                elif t < 0.80 and c < 0.35:
                    blade(cv, px, py, max(1, round(s * 0.8)), (GRASS[1], GRASS[3], GRASS[4]), int(r.integers(1 << 30)))
            xx += (9 + s * 9) * r.uniform(0.6, 1.4)
        yy += 3 + s * 3.0


def bulwark(cv: Cv, bank: np.ndarray) -> None:
    """물가에 박은 썩은 말뚝 줄. 땅 쪽에서 보므로 윗면이 줄지어 보인다"""
    r = rng(12220)
    px = -3.0
    while px < BW + 4:
        i = int(np.clip(px, 0, BW - 1))
        by = float(bank[0, i])
        s = (by - 60) / 45
        w = round(3.2 * s + 2)
        jig = int(r.integers(-1, 2))
        one = Cv(w + 4, w * 2 + 8)
        hgt = round(w * 0.9)
        tone = [(ROT[4], ROT[5]), (ROT[3], ROT[4]), (PAPER[0], PAPER[1])][int(r.integers(3))]
        one.rect(1, 3, w, hgt, ROT[1]).rect(1, 3, max(1, w // 3), hgt, ROT[3]).rect(w, 3, 1, hgt, ROT[0])
        one.oval(1, 1, w, max(3, round(w * 0.55)), tone[1]).oval(2, 2, w - 2, max(2, round(w * 0.55) - 1), tone[0]).rect(1 + w // 3, 2, max(1, w // 3), 1, ROT[2])
        one.outline(INK)
        paste_in(cv, one, round(px), round(by) - 4 + jig)
        px += w


def big_willow(cv: Cv, flip: bool) -> None:
    """물에 발을 담근 검은 버드나무. 뿌리가 거미 다리처럼 솟았다"""
    one = Cv(190, 176)
    s = 12300 + flip * 40
    dark, mid = [HAIR[0], GRASS[0], GRASS[0], GRASS[1]], [HAIR[0], GRASS[0], GRASS[1], GRASS[1], GRASS[2]]
    lite = [GRASS[0], GRASS[1], GRASS[2], GRASS[3], GRASS[4]]
    drape(one, [(16, -12, 32, 92, 0), (62, -14, 32, 74, 0), (104, -14, 30, 56, 0), (142, -14, 26, 42, 0)], dark, s)
    base = 34 if flip else 28
    trunk = like(one)
    tube(trunk, [(base, 122, 12), (base + 2, 96, 11), (base + 8, 66, 9), (base + 5, 36, 8), (base + 10, -6, 8)], BARK, s + 12, 1.5)
    over(one, trunk)
    # 뿌리는 줄기 앞으로 갈라져 내려온다. 뒤에 두면 줄기 끝이 둥근 자루로 보인다
    for k, (bx, by, mx, r1) in enumerate(((-30, 150, -18, 3.0), (34, 146, 20, 2.8), (-16, 162, -10, 3.6), (20, 158, 12, 3.4), (2, 166, 1, 4.0))):
        root(one, [(base + mx * 0.42, 100 + abs(mx) * 0.3), (base + mx * 0.8, 120), (base + mx * 1.1, 136), (base + bx, by)], 4.6, r1, s + 5 + k)
    for k, pts in enumerate(([(base + 8, 44, 6), (base + 34, 24, 4), (base + 66, 14, 2.8), (base + 96, 18, 1.6)], [(base + 6, 40, 5), (base - 16, 22, 4), (base - 40, 12, 3)])):
        limb = like(one)
        tube(limb, pts, BARK, s + 14 + k, 1.2)
        over(one, limb)
    # 옹이 구멍에 건 등
    one.oval(base - 4, 70, 15, 19, INK)
    pome(one, base + 3, 80, 5)
    # 이끼
    x, y = mesh(one.w, one.h)
    n = fbm(x, y, 5, 4, s + 20, 2)
    red = np.array(one.im)[:, :, 0]
    lay(one, (n > 0.70) + 0.0, [GRASS[1], GRASS[2]], alpha(one) & (n > 0.60) & (y > 40) & (red > 0x40) & (red < 0x9c) & (np.abs(x - base - 3) > 8))
    drape(one, [(4, -12, 26, 70, 0), (46, -14, 28, 50, 0), (86, -14, 26, 46, 0), (122, -14, 24, 36, 0), (156, -14, 20, 26, 0)], mid, s + 21)
    drape(one, [(20, -14, 20, 42, 0), (66, -14, 24, 36, 0), (106, -14, 20, 30, 0), (140, -14, 18, 22, 0), (0, -10, 14, 90, .02)], lite, s + 22)
    paste_in(cv, one.flip() if flip else one, BW - 184 if flip else -6, 0)


def lamp_ropes(cv: Cv) -> list[tuple[int, int]]:
    """누각 처마에서 버드나무까지 늘인 줄과 등. 등마다 (x, 반지름)을 돌려준다"""
    out = []
    for way in (-1, 1):
        pts = [(MID + way * (112 + 108 * t), 26 + 26 * math.sin(t * math.pi) ** 0.9 - 6 * t) for t in np.linspace(0, 1, 40)]
        cv.line([(round(a), round(b)) for a, b in pts], DIRT[1])
        for i, t in enumerate((6, 13, 20, 27, 34)):
            a, b = pts[t]
            rad = (4, 5, 6, 6, 5)[i]
            cv.rect(round(a), round(b), 1, 3, BRASS[1])
            pome(cv, round(a), round(b) + 2 + rad, rad)
            out.append((round(a), rad))
    return out


def scum(cv: Cv, wet: np.ndarray) -> None:
    """물낯에 뜬 거품과 개구리밥"""
    r = rng(12400)
    for _ in range(90):
        px, py = int(r.integers(4, BW - 12)), int(r.integers(POND_Y + 8, 150))
        s = (py - 70) / 34
        rx, ry = max(2, round(s * r.uniform(1.5, 4.0))), max(1, round(s * 0.9))
        if abs(px - MID) < 106 and r.random() < 0.7 or not wet[min(py + ry + 1, BH - 1), px] or not wet[py, px]:
            continue
        if r.random() < 0.6:
            cv.oval(px, py + 1, rx * 2, ry + 1, GRASS[1]).oval(px, py, rx * 2, ry + 1, LEAF[3]).rect(px + 1, py, max(1, rx - 1), 1, LEAF[4])
        else:
            cv.oval(px, py, ry + 3, ry + 2, LEAF[4]).oval(px + 1, py + 1, ry + 1, max(1, ry), GRASS[3]).px(px + 1, py + 1, GLOW)


def bg() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    cv.rect(0, 0, BW, BH, HAIR[0])
    sky(cv)
    far_wood(cv)
    glints = lamp_ropes(cv)
    tower = house()
    hx, hy = MID - HOUSE[0] // 2, 0
    ghost = cv.copy()
    # 물에 비칠 것을 모두 세운 그림에서 그림자를 뜬다
    paste_in(ghost, tower, hx, hy - 4)
    bank = bank_line()
    wet = (y >= POND_Y) & (y < bank + 2)
    swamp(cv, wet, ghost, glints)
    scum(cv, wet)
    paste_in(cv, tower, hx, hy)
    shadows(cv)
    ground(cv, bank)
    big_willow(cv, False)
    big_willow(cv, True)
    bulwark(cv, bank)
    flyers(cv, ((118, 68, False), (100, 84, True), (354, 62, False), (376, 80, True), (62, 64, False), (408, 66, True)))
    # 맨 위는 한 빛깔이라, 잎이 자로 자른 듯 끊기지 않게 들쭉날쭉한 그늘로 넘긴다
    n = fbm(x, x * 0, 5, 9, 12500, 3)
    away = np.clip((np.abs(x - MID) - 70) / 50, 0, 1)
    lay(cv, x * 0, [GRASS[0]], y < 2 + n * 26 * away)
    lay(cv, x * 0, [HAIR[0]], y < 2 + (n - 0.12) * 17 * away)
    lay(cv, x * 0, [HAIR[0]], y < 2)
    ps = props()

    def near(name: str, px: int, foot: int, flip: bool = False) -> None:
        one = ps[f"{ID}_{name}"]
        cv.oval(px - one.w // 2 + 1, foot - 5, one.w - 2, 8, HAIR[0])
        paste_in(cv, one.flip() if flip else one, px - one.w // 2, foot - one.h + 1)
    near("lamp0", 80, 172)
    near("lamp1", 400, 172, True)
    near("net", 30, 196)
    near("safe", 456, 190)
    near("smoke1", 24, 238)
    near("jars", 446, 238)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["######################", "######################", "######################", "######################", "######..........######", "####..............####", "###................###", "##......~~~~........##",
        "##....~~~~~~~~......##", "#....~~~~~~~~~~......#", "#....==========......#", "#....~~~~~~~~~~..#...#", "##....~~~=~~~~..###..#", "##......~=~~....###..#",
        "###..............#..##", "####..............####", "######..........######", "######################"]


def ground_map(ts: dict[str, Cv]) -> Cv:
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    r = rng(11900)
    at = lambda i, j: PLAN[j][i] if 0 <= i < cw and 0 <= j < ch else "#"
    solid = lambda i, j: at(i, j) == "#"
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"{ID}_" + (f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}")
            elif at(i, j) == "~":
                name = water_name(lambda a, b: at(i + a, j + b) in "~=", int(r.integers(3)))
            elif at(i, j) == "=":
                name = f"{ID}_ford{r.integers(3)}"
            else:
                name = f"{ID}_" + (f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}")
            cv.paste(ts[name], i * T, j * T)
            if not solid(i, j):
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
    cv.im.alpha_composite(dark)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 벽 윗면, 물을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 8), rng(11950)
    for j in range(8):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 9 else f"{ID}_top{r.integers(2)}" if i < 16 else f"{ID}_water{r.integers(3)}"], i * T, j * T)
    return cv


def mob(k: int) -> Image.Image:
    """이 늪의 몹. 아직 그려지지 않았으면 개구리 웅덩이의 몹을 세운다"""
    name = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_frogpond.png"
    rows = Image.open(OUT / name).height // 48
    return cell(name, 0, k % rows, 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리. 아직 없으면 크기가 비슷한 왕을 세운다"""
    who = "boss_bloodrich" if (SHEETS / "boss_bloodrich.json").exists() else "boss_silklady"
    box = json.loads((SHEETS / f"{who}.json").read_text(encoding="utf-8"))
    return cell(f"{who}.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    cv = ground_map(ts)
    things = [(ps[f"{ID}_{n}"].im, i, j) for n, i, j in (
        ("seat", 11, 5), ("smoke0", 7, 5), ("smoke1", 16, 10), ("smoke2", 5, 13), ("jars", 4, 8), ("jars", 15, 15), ("books", 16, 6), ("books", 8, 15), ("net", 17, 8), ("net", 6, 15),
        ("lamp0", 8, 5), ("lamp1", 15, 5), ("lamp0", 3, 11), ("lamp1", 13, 14), ("safe", 14, 6), ("safe", 2, 9))]
    things.append((chest(False).im, 11, 14))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((9, 10), (8, 10), (7, 10), (6, 10)))]
    things += [(mob(k), i, j) for k, (i, j) in enumerate(((8, 7), (6, 7), (17, 12), (10, 15), (3, 13), (19, 9), (12, 10)))]
    boss, ox, oy = lord()
    if king:
        things.append((boss, 11, 6))
    for im, i, j in sorted(things, key=lambda q: q[2]):
        px, py = i * T + 12, j * T + 21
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
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 140), (338, 184), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def wide_bg(back: Cv) -> Cv:
    """넓은 화면처럼 좌우로 뒤집어 이어 붙인 배경"""
    cv = Cv(BW * 2, BH)
    return cv.paste(back.flip(), -BW // 2, 0).paste(back, BW // 2, 0).paste(back.flip().im.crop((0, 0, BW // 2, BH)), BW * 3 // 2, 0)


def gather(out: Path) -> None:
    """미리보기를 한 장에 모은다"""
    cols = (("map", "map_seat", "tiles"), ("battle", "battle_king", "props"))
    ims = {n: Image.open(out / f"{n}.png") for names in cols for n in names}
    gap, at_x = 12, 0
    wides = [max(ims[n].width for n in names) for names in cols]
    big = Image.new("RGB", (sum(wides) + gap, max(sum(ims[n].height + gap for n in names) for names in cols)), NIGHT[0])
    for names, wide in zip(cols, wides):
        at_y = 0
        for n in names:
            big.paste(ims[n], (at_x, at_y))
            at_y += ims[n].height + gap
        at_x += wide + gap
    big.save(out / "all.png")


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("water", 3), ("ford", 3)) for i in range(n)}
PROP_SIZES = {"smoke0": (38, 50), "smoke1": (38, 50), "smoke2": (38, 50), "lamp0": (32, 56), "lamp1": (32, 56), "jars": (58, 46), "books": (50, 40), "net": (70, 62),
              "safe": (46, 46), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(back.im, out / "bg.png", 3)
        preview(wide_bg(back).im, out / "bg_wide.png", 2)
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=STEEL[2])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 5, bg="#ffffff")
        preview(demo(ts, ps, True).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_seat.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(plain_field(ts).im, out / "field.png", 3)
        gather(out)
    want = TILE_NAMES | set(shores())
    if set(ts) != want:
        raise ValueError(f"타일 이름이 규격과 다름: {set(ts) ^ want}")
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
