"""두더지 굴(혼례를 차린 땅속 사랑방)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_molehill.py [미리보기 폴더]
- 출력: public/assets/의 tiles_molehill·props_molehill(png)과 bg_molehill.png, tools/art/sheets/의 json
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, Cv, atlas, preview, save
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import (BH, BW, T, alpha, chest as coffer, check, clean, clipped, fbm, flat_top, gate, glow_at, ground_uv, ink, lay, mesh,
                   paste_in, pebble, rng, rock_field, rock_levels, spots, stone, tile_noise, tube, vault, worley)

ID = "molehill"
HAIR, ROCK, DIRT, PAPER, IVORY = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["paper"], PAL["ivory"]
RED, BLUE, BRASS, FIRE, FOX = PAL["red"], PAL["blue"], PAL["brass"], PAL["fire"], PAL["fox"]
LEAF, GRASS, TEAL, STEEL, ROSE, LACQ = PAL["leaf"], PAL["grass"], PAL["teal"], PAL["steel"], PAL["rose"], PAL["lacquer"]
WHITE = PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
WALL_R = [INK, HAIR[0], ROCK[0], DIRT[0], ROCK[2], ROCK[3]]
WOOD = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
STONES = [HAIR[0], ROCK[1], IVORY[0], ROCK[4], IVORY[1], IVORY[2]]
HEAP = [HAIR[0], ROCK[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
RADISH = [GRASS[4], IVORY[1], IVORY[2], IVORY[3], WHITE]
CARROT = [FOX[0], FOX[1], FIRE[2], FOX[2], FOX[3]]


def over(cv: Cv, one: Cv, line: str = INK) -> Cv:
    """앞에 놓인 것. 뒤 그림과 겹치는 자리에만 선을 넣어 가른다"""
    lay(cv, np.zeros((cv.h, cv.w)), [line], alpha(one.copy().outline()) & alpha(cv))
    return cv.paste(one, 0, 0)


def ball(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: list[str], bias: float = 0.0, flat: float = 2.0, seed: int = 0) -> Cv:
    """왼쪽 위에서 빛을 받는 둥근 덩어리. flat은 아래를 자르는 자리"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    n = fbm(x, y, 3, 3, seed, 1) - 0.5 if seed else 0
    lev = (0.56 - nx * 0.34 - ny * 0.42 + bias + n * 0.3) * len(ramp)
    return lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1)), ramp, (np.hypot(nx, ny) < 1) & (ny < flat))


# ---------------------------------------------------------------- 타일

# 흙 부스러기. l 밝은 면, m 몸, k 밑그늘
CRUMBS = [["lm", "kk"], ["lm.", "mmk", ".kk"], [".l", "mk"], ["lmm", "mkk"], ["ll.", "mmk"], ["m"]]


# 타일 끝을 넘는 부스러기. 모든 변종이 같은 자리에 두어 이웃과 이어지고, 끝을 따라 빈 줄이 생기지 않는다
SEAM = [(-1, 3), (-1, 14), (5, -1), (16, -1)]


def soil(var: int) -> Cv:
    """부슬부슬한 검은흙. 붉은 갈색은 부스러기에만 쓴다. 얼룩에 쓰면 넓게 깔았을 때 무늬로 되풀이된다"""
    cv = Cv(T, T)
    n = tile_noise(6, 4011, var)
    lay(cv, clean((n > 0.42).astype(float), 2), [HAIR[1], ROCK[1]])
    put = [(x, y, k) for k, (x, y) in enumerate(SEAM)]
    put += [(x, y, i * 5 + var) for i, (x, y) in enumerate(spots(4020 + var, 10, 1, T - 4, 5.0))]
    for i, (x, y, k) in enumerate(put):
        seam = i < len(SEAM)
        lit = DIRT[1] if i % 5 == 1 else ROCK[1] if i % 3 == 0 else ROCK[2]
        for q in (0, T):
            for w in (0, T):
                cv.grid(x + q, y + w, CRUMBS[k % len(CRUMBS)], {"l": ROCK[1] if seam else lit, "m": DIRT[0] if i % 5 == 1 and not seam else HAIR[1], "k": HAIR[1] if seam else ROCK[0]})
    for x, y in spots(4040 + var, 1, 3, T - 7, 9) if var % 2 else ():
        pebble(cv, x, y, [ROCK[0], ROCK[1], ROCK[2], ROCK[3]], big=var == 5)
    return cv


def extra(var: int) -> Cv:
    cv = soil(var + 6)
    x, y = mesh(T, T)
    if var == 0:
        # 갓 파낸 자리: 파인 구멍 둘레에 속흙이 쌓이고 앞에 발톱 자국이 남았다
        n = fbm(x, y, 3, 3, 4050, 2)
        d = np.hypot((x - 12) / 9.5, (y - 9) / 6.6) + (n - 0.5) * 0.6
        lay(cv, clean(1 + (n > 0.40) + (n > 0.60).astype(float) + (y < 6) - (y > 12)), [DIRT[0], DIRT[1], DIRT[1], DIRT[2], DIRT[2]], d < 1)
        lay(cv, x * 0, [HAIR[0]], np.hypot((x - 12) / 5.6, (y - 9) / 3.4) < 1)
        lay(cv, x * 0, [INK], np.hypot((x - 12) / 4.6, (y - 8.6) / 2.4) < 1)
        for k in range(4):
            a, b = 5 + k * 4, 16 + (k in (1, 2))
            cv.line([(a + 1, b), (a, b + 4)], INK).line([(a + 2, b), (a + 1, b + 3)], DIRT[1])
        return cv
    # 영감의 조끼에서 떨어진 단추와 실밥
    # 집을 수 있는 물건으로 보이지 않게 작고 흐리게 둔다
    cv.oval(8, 9, 8, 8, ROCK[0]).oval(8, 8, 7, 7, BRASS[0]).oval(9, 9, 5, 5, BRASS[1]).dots([(9, 10), (9, 9), (10, 9)], BRASS[2])
    cv.dots([(10, 10), (12, 10), (10, 12), (12, 12)], HAIR[0]).line([(14, 13), (16, 14), (18, 13), (19, 15)], BLUE[2])
    return cv


def wall_top(var: int) -> Cv:
    """굴 위의 흙. 넓게 깔리므로 잔 부스러기만 고르게 흩어 무늬가 되풀이되어 보이지 않게 한다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, INK)
    for i, (x, y) in enumerate(spots(4061 + var, 12, 0, T - 2, 4.8)):
        cv.grid(x, y, CRUMBS[(i * 5 + var) % len(CRUMBS)], {"l": ROCK[0] if i % 5 == 0 else HAIR[0], "m": HAIR[0]})
    return cv


def drop_root(cv: Cv, x: float, top: int, ln: int, fat: float, ramp: list[str], seed: int, lean: float = 0.0) -> None:
    """천장에서 거꾸로 내려온 뿌리채소. 끝으로 갈수록 가늘고 실뿌리가 난다"""
    one = Cv(cv.w, cv.h)
    r = rng(seed)
    for j in range(ln):
        t = j / ln
        w = fat * (1 - t**1.5) ** 0.8 + 0.2
        c = x + lean * t
        a, b = round(c - w), round(c + w)
        for i in range(a, b + 1):
            s = (i - c) / max(w, 0.5)
            lev = 3 - (s > 0.05) - (s > 0.55) + (-0.75 < s < -0.25)
            if ramp is RADISH:
                lev = 0 if j < ln * 0.18 and s > -0.6 else max(1, lev)
            one.px(i, top + j, ramp[max(0, min(4, int(lev)))])
        if j % 4 == 2 and w > 1.2:
            one.rect(a, top + j, round(w * 0.9), 1, ramp[1])
    for _ in range(3):
        j = int(r.integers(ln // 3, ln - 2))
        s = int(r.choice([-1, 1]))
        w = round(fat * (1 - (j / ln) ** 1.5) ** 0.8) + 1
        cv.line([(round(x + lean * j / ln) + s * w, top + j), (round(x + lean * j / ln) + s * (w + 2), top + j + 2)], ROCK[3])
    cv.px(round(x + lean), top + ln, ramp[1]).px(round(x + lean), top + ln + 1, ROCK[3])
    lay(cv, np.zeros((cv.h, cv.w)), [INK], alpha(one.copy().outline()) & alpha(cv))
    cv.paste(one, 0, 0)


def post(cv: Cv, x: int, y0: int, y1: int, seed: int) -> None:
    """세로 버팀목"""
    r = rng(seed)
    cv.rect(x - 1, y0, 8, y1 - y0, INK)
    for i, c in enumerate((WOOD[4], WOOD[3], WOOD[3], WOOD[2], WOOD[2], WOOD[1])):
        cv.rect(x + i, y0, 1, y1 - y0, c)
    for _ in range(3):
        a, i = int(r.integers(y0 + 1, max(y0 + 2, y1 - 5))), int(r.integers(1, 5))
        cv.rect(x + i, a, 1, min(5, y1 - a), WOOD[1])


BEAM = 18


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸을 한 번에 그려 나눈다. 두 칸의 경계에 가로 버팀목이 지나 어느 변종과도 이어진다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    tone, edge, dx, dy = rock_field(T, h, 6, 6, 4071, var, (4,))
    lev = rock_levels(tone, edge, dx, dy, crack=0.07, spread=1.6, slope=1.5) - 0.1
    # 버팀목 바로 밑과 발치는 그늘지고, 등불을 받는 가운데가 밝다
    lev = lev + np.interp(y, [0, 6, 18, 25, 30, 40, 48], [0.5, 0.3, 0.0, -1.2, 0.1, -0.5, -1.1])
    lay(cv, clean(np.clip(np.floor(lev), 0, 4)), WALL_R)
    r = rng(4075, var)
    # 흙에 박힌 돌
    for k, (sx, sy, rx, ry) in enumerate([[(6, 11, 3.6, 3), (17, 9.5, 4.4, 3.4), (15, 34, 5, 3.8), (5, 38, 2.8, 2.4)],
                                          [(19.5, 11, 2.8, 2.6), (3.5, 9, 2.6, 2.4), (4, 33, 3, 2.8), (20, 36, 2.6, 2.6)],
                                          [(20, 13, 2.4, 2.2), (6.5, 33, 5, 3.8), (17, 32, 2.8, 2.4), (15.5, 38.5, 4, 2.8)]][var]):
        one = Cv(T, h)
        stone(one, sx, sy, rx, ry, 4080 + var * 9 + k, STONES[:5], facet=4, bias=-0.1, flat=2)
        lay(cv, x * 0, [INK], alpha(one.copy().outline()))
        cv.paste(one, 0, 0)
    # 윗입술: 양 끝 높이를 고정해 이웃 칸과 이어진다
    lip = [3] + [int(v) for v in r.integers(2, 5, 7)] + [3]
    top = np.round(np.interp(np.arange(T), np.linspace(0, T, 9), lip)).astype(int)
    if var == 1:
        post(cv, 9, 2, BEAM, 4090)
        post(cv, 9, BEAM + 6, 43, 4091)
    if var == 2:
        drop_root(cv, 6, 2, 14, 3.0, RADISH, 4092, 0.8)
        drop_root(cv, 15, 2, 12, 2.4, CARROT, 4093, -0.8)
    for i in range(T):
        t = int(top[i])
        cv.rect(i, 0, 1, max(1, t - 1), HAIR[0]).px(i, max(0, t - 2), DIRT[2] if (i + var) % 5 else ROCK[3]).px(i, t - 1, DIRT[0]).px(i, t, INK)
    # 입술에서 늘어진 실뿌리
    for rx in ((3, 20), (5, 18), (20,))[var]:
        ln = int(r.integers(4, 8))
        for j in range(ln):
            cv.px(rx + (j // 3) % 2, int(top[rx]) + j, ROCK[4] if j < 2 else ROCK[3])
    # 가로 버팀목. 나뭇결만 변종마다 다르고 테두리는 같다
    for j, c in enumerate((INK, WOOD[4], WOOD[3], WOOD[3], WOOD[2], WOOD[1], INK)):
        cv.rect(0, BEAM - 1 + j, T, 1, c)
    for _ in range(4):
        a, j = int(r.integers(1, T - 7)), int(r.integers(1, 4))
        cv.rect(a, BEAM + j, int(r.integers(3, 6)), 1, WOOD[1] if j > 1 else WOOD[2])
    if var == 1:
        # 기둥과 만나는 자리를 묶은 새끼줄
        for i in range(9, 15):
            cv.px(i, BEAM + (i - 9) % 5, PAPER[1]).px(i, BEAM + 1 + (i - 9) % 5, DIRT[0]).px(i, BEAM + 4 - (i - 9) % 5, PAPER[2])
    # 발치에 흘러내린 흙
    foot = [43] + [int(v) for v in r.integers(41, 46, 5)] + [43]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        for j in range(int(bot[i]), h):
            k = j - int(bot[i])
            cv.px(i, j, ROCK[1] if k == 0 and (i + var) % 4 else HAIR[1] if k < 2 else HAIR[0] if j < 47 else ROCK[0])
    for bx, big in ((int(r.integers(1, 8)), True), (int(r.integers(14, 20)), False)):
        pebble(cv, bx, 42 if big else 44, [HAIR[0], ROCK[1], ROCK[2], ROCK[3]], big=big)
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"{ID}_top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{ID}_face{i}"], out[f"{ID}_base{i}"] = wall_column(i)
    return out | {f"{ID}_floor{i}": soil(i) for i in range(6)} | {f"{ID}_extra{i}": extra(i) for i in range(2)}


# ---------------------------------------------------------------- 소품

def heap(cv: Cv, cx: float, foot: float, half: float, tall: float, seed: int, ramp: list[str] = HEAP, facet: float = 4.2) -> None:
    """부슬부슬한 흙더미. 덩이마다 한 가지 밝기를 쓴다"""
    x, y = mesh(cv.w, cv.h)
    s = np.clip(np.abs(x - cx) / half, 0, 1)
    n = fbm(x, x * 0, 4, 9, seed, 2) - 0.5
    top = foot - tall * (1 - s**1.7) - n * 3.2 * (1 - s)
    r = rng(seed, 1)
    j = [(r.random((30, 30)) - 0.5) * 0.9 for _ in range(2)]
    ci, cj, f1, f2, dx, dy = worley(x / facet, y / (facet * 0.85), *j)
    tone = r.random((30, 30))[cj, ci] - 0.5
    lev = 2.9 - (x - cx) / half * 1.35 - (y - foot + tall * 0.6) / tall * 1.1 + tone * 1.3 - (dx * 0.8 + dy) * 1.5
    lev = np.where(f2 - f1 < 0.09, lev - 1.1, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), ramp, (y >= top) & (y < foot) & (np.abs(x - cx) < half))


def mound() -> Cv:
    cv = Cv(32, 24)
    heap(cv, 15.5, 23, 15, 17, 4101)
    # 앞으로 난 굴 구멍과 파내다 나온 잔돌
    cv.oval(8, 9, 14, 14, HEAP[4]).oval(9, 10, 13, 13, HEAP[1]).oval(10, 11, 11, 13, INK).line([(10, 11), (13, 9), (17, 9)], HEAP[5])
    cv.rect(8, 20, 14, 3, HEAP[3]).rect(10, 20, 9, 1, HEAP[4]).dots([(9, 22), (13, 21), (19, 22)], HEAP[1])
    pebble(cv, 4, 17, [HAIR[0], ROCK[2], ROCK[4], ROCK[5]], big=True)
    pebble(cv, 24, 14, [HAIR[0], ROCK[2], ROCK[4], ROCK[5]])
    # 뽑혀 나온 새싹
    cv.line([(17, 7), (17, 4)], LEAF[3]).dots([(14, 2), (15, 2), (15, 3), (16, 3), (18, 3), (19, 2), (20, 2)], LEAF[4]).dots([(14, 3), (19, 3), (20, 3)], LEAF[2])
    return ink(cv)


def veg(cv: Cv, x: float, y: float, deg: float, ln: float, fat: float, ramp: list[str], leaves: int = 3, seed: int = 0) -> None:
    """누운 뿌리채소. (x, y)는 잎이 달린 어깨, deg는 뿌리 끝이 향하는 쪽"""
    a = math.radians(deg)
    ux, uy = math.cos(a), math.sin(a)
    r = rng(4200, seed)
    leafy = Cv(cv.w, cv.h)
    for k in range(leaves):
        q = a + math.pi + (k - (leaves - 1) / 2) * 0.62
        n = 7 + int(r.integers(0, 3))
        for wide, c in ((3, LEAF[2]), (2, LEAF[3]), (1, LEAF[4])):
            for i in range(n * 2):
                t = i / (n * 2)
                w = max(1, round(wide * math.sin(math.pi * (0.18 + 0.76 * t))))
                # 잎 가장자리의 톱니
                w -= wide == 3 and i % 4 == 0
                leafy.rect(round(x + math.cos(q) * i / 2 - w / 2), round(y + math.sin(q) * i / 2 - w / 2), max(1, w), max(1, w), c)
    over(cv, leafy)
    one = Cv(cv.w, cv.h)
    gx, gy = mesh(cv.w, cv.h)
    t = ((gx - x) * ux + (gy - y) * uy) / ln
    s = (gx - x) * -uy + (gy - y) * ux
    w = fat * np.clip(1 - np.clip(t, 0, 1) ** 2.4, 0, 1) ** 0.75 + 0.35
    w = np.where(t < 0.08, fat * 0.75, w)
    m = (t > -0.04) & (t < 1.02) & (np.abs(s) < w)
    # 빛은 언제나 위에서 온다
    lit = (s / w) * (1 if ux > 0 else -1)
    if abs(ux) < 0.4:
        lit = (gx - x - t * ln * ux) / w
    lev = 2.7 - lit * 1.7
    lay(one, np.clip(np.floor(lev), 1, 4), ramp, m)
    lay(one, gx * 0, [ramp[1]], m & (np.floor(t * ln) % 5 == 3) & (lit > -0.35) & (lit < 0.6))
    if ramp is RADISH:
        lay(one, (lit > 0).astype(float), [GRASS[5], GRASS[4]], m & (t < 0.12))
    over(cv, one)


def roots() -> Cv:
    cv = Cv(32, 28)
    # 뒤에 세운 무 둘과 당근, 앞에 누인 것
    veg(cv, 24, 11, 100, 14, 3.8, RADISH, 3, 1)
    veg(cv, 8, 11, 82, 14, 3.8, RADISH, 3, 3)
    veg(cv, 16, 10.5, 90, 14, 3.4, CARROT, 3, 2)
    veg(cv, 27, 22.5, 183, 16, 3.2, CARROT, 0, 4)
    veg(cv, 4.5, 23.5, 3, 17, 3.4, RADISH, 0, 5)
    return ink(cv)


def beam() -> Cv:
    """버팀목 틀. 두 기둥과 들보, 모서리 받침"""
    cv = Cv(40, 52)
    for px in (5, 29):
        one = Cv(40, 52)
        tube(one, [(px + 3, 8, 3.2), (px + 3, 49, 3.6)], WOOD, 4301 + px, 0.8)
        one.rect(px - 1, 49, 9, 3, None)
        over(cv, one)
    for a, b in (((10, 27), (17, 11)), ((29, 27), (22, 11))):
        one = Cv(40, 52)
        one.line([a, b], WOOD[3], 3).line([(a[0] - 1, a[1]), (b[0] - 1, b[1])], WOOD[4]).line([(a[0] + 1, a[1]), (b[0] + 1, b[1])], WOOD[1])
        over(cv, one)
    one = Cv(40, 52)
    x, y = mesh(40, 52)
    n = fbm(x, y * 3, 9, 4, 4310, 2)
    lev = 4.6 - (y - 4) * 0.55 + (n - 0.5) * 2
    lay(one, clean(np.clip(np.floor(lev), 1, 5)), WOOD, (y >= 4) & (y < 11) & (x >= 1) & (x < 39))
    # 들보의 자른 면
    one.oval(1, 4, 5, 7, WOOD[4]).oval(2, 5, 3, 5, WOOD[5]).px(3, 7, WOOD[2])
    over(cv, one)
    # 이음매를 감은 새끼줄
    for px in (4, 28):
        for k in range(3):
            cv.line([(px, 13 + k * 2), (px + 8, 12 + k * 2)], PAPER[2]).line([(px, 14 + k * 2), (px + 8, 13 + k * 2)], DIRT[1])
        cv.line([(px + 1, 4), (px + 7, 10)], PAPER[2]).line([(px + 7, 4), (px + 1, 10)], PAPER[1])
    # 들보에 매달아 말리는 당근과 무
    for sx, ln, c, w0 in ((18, 4, CARROT, 1.6), (22, 6, RADISH, 1.9)):
        cv.line([(sx, 11), (sx, 11 + ln)], PAPER[2])
        one = Cv(40, 52)
        for j in range(8):
            w = round(w0 * (1 - (j / 8) ** 2.4) ** 0.7)
            one.rect(sx - w, 12 + ln + j, w * 2 + 1, 1, c[2]).px(sx - w, 12 + ln + j, c[4]).px(sx + w, 12 + ln + j, c[1])
        one.rect(sx - 1, 11 + ln, 3, 1, LEAF[3])
        over(cv, one)
    # 발치에 다져 넣은 흙
    for px in (8, 32):
        for k, w in enumerate((7, 10, 12)):
            cv.rect(px - w // 2, 48 + k, w, 1, HEAP[(4, 3, 2)[k]])
        cv.dots([(px - 3, 48), (px + 2, 49), (px - 4, 50)], HEAP[1])
    return ink(cv)


OIL = [[
    "..r..",
    "..o..",
    ".roo.",
    ".oyo.",
    "royyo",
    "oywyo",
    ".owo.",
], [
    "...r.",
    "..ro.",
    "..oo.",
    ".oyyr",
    "royyo",
    "oywyo",
    ".owo.",
], [
    ".r...",
    ".or..",
    ".oo..",
    "royo.",
    "oyyyr",
    "oywyo",
    ".owo.",
]]


def lamp(i: int) -> Cv:
    """등잔걸이에 얹은 사기 호롱"""
    cv = Cv(16, 28)
    # 받침, 기둥, 접시
    cv.rect(3, 24, 11, 2, WOOD[2]).rect(3, 24, 8, 1, WOOD[4]).rect(2, 26, 13, 1, WOOD[1]).rect(2, 26, 6, 1, WOOD[3])
    cv.rect(7, 16, 3, 8, WOOD[2]).rect(7, 16, 1, 8, WOOD[4]).rect(9, 16, 1, 8, WOOD[1]).rect(6, 20, 5, 1, WOOD[3])
    cv.rect(3, 15, 11, 1, WOOD[4]).rect(4, 16, 9, 1, WOOD[1])
    # 호롱
    cv.oval(4, 9, 9, 7, IVORY[2]).rect(4, 14, 9, 1, IVORY[1]).rect(11, 11, 2, 3, IVORY[1]).rect(5, 10, 2, 3, IVORY[3])
    cv.rect(4, 14, 9, 1, IVORY[0]).rect(4, 12, 9, 1, FOX[1]).rect(4, 12, 3, 1, FOX[2])
    cv.rect(6, 8, 5, 1, IVORY[3]).rect(10, 8, 1, 1, IVORY[1]).rect(8, 7, 1, 1, HAIR[1])
    cv.grid(6, 1, OIL[i], {"r": FIRE[1], "o": FIRE[2], "y": FIRE[3], "w": FIRE[4]})
    return ink(cv)


def buddha(line: bool = True) -> Cv:
    """안경 낀 돌미륵. 영감이 둔갑할 때 본뜨는 것이라 갓과 안경이 같다"""
    cv = Cv(28, 40)
    st = [HAIR[1], IVORY[0], ROCK[4], IVORY[1], IVORY[2]]
    # 받침돌
    cv.rect(3, 34, 22, 5, st[1]).rect(3, 34, 22, 1, st[4]).rect(4, 35, 8, 3, st[3]).rect(21, 35, 4, 4, st[0]).rect(3, 38, 22, 1, st[0])
    one = Cv(28, 40)
    ball(one, 14, 32, 10.5, 9.5, st, 0.0, 0.3)
    ball(one, 14, 26, 9, 8, st, 0.04, 1.0)
    over(cv, one)
    # 옷 주름과 모은 두 손
    for k in range(3):
        cv.line([(7 + k, 25 + k * 3), (12, 28 + k * 2), (16, 28 + k * 2), (21 - k, 25 + k * 3)], st[1])
    one = Cv(28, 40)
    ball(one, 14, 28, 3.4, 3.4, st[1:], 0.12)
    one.line([(14, 25), (14, 30)], st[1])
    over(cv, one, st[0])
    # 머리와 긴 귀
    one = Cv(28, 40)
    one.rect(4, 13, 3, 9, st[3]).rect(21, 13, 2, 9, st[1]).rect(4, 13, 1, 8, st[4]).px(4, 21, None).px(22, 21, None)
    ball(one, 14, 15, 8, 8, st, 0.05, 2)
    over(cv, one)
    # 안경, 코, 콧수염, 빙긋한 입
    for ex in (6, 14):
        cv.oval(ex, 10, 8, 8, INK).oval(ex + 1, 11, 6, 6, BRASS[2]).rect(ex + 2, 12, 4, 4, WHITE)
        cv.line([(ex + 2, 14), (ex + 3, 13), (ex + 4, 13), (ex + 5, 14)], INK).px(ex + 2, 11, BRASS[3])
    cv.rect(13, 13, 2, 1, BRASS[3]).rect(13, 15, 2, 3, st[4]).dots([(12, 17), (15, 17)], st[1])
    cv.line([(8, 20), (10, 19), (12, 18)], IVORY[3]).line([(15, 18), (17, 19), (19, 20)], IVORY[3]).line([(9, 20), (12, 19), (15, 19), (18, 20)], st[4]).line([(12, 21), (15, 21)], INK)
    # 갓처럼 얹은 널돌과 이끼
    one = Cv(28, 40)
    one.rect(9, 1, 10, 4, st[2]).rect(9, 1, 7, 1, st[4]).rect(17, 2, 2, 3, st[1])
    one.rect(2, 5, 24, 3, st[2]).rect(2, 5, 20, 1, st[4]).rect(2, 7, 24, 1, st[1]).rect(22, 6, 4, 2, st[1])
    over(cv, one)
    for mx, my, w, d in ((3, 5, 5, 3), (13, 1, 4, 2), (20, 5, 4, 4), (5, 34, 4, 3), (18, 34, 5, 2), (5, 24, 3, 3)):
        cv.rect(mx, my, w, 1, GRASS[4])
        for k in range(w):
            cv.rect(mx + k, my + 1, 1, (k * 3 + mx) % d, GRASS[2])
    return ink(cv) if line else cv


def dowry(line: bool = True) -> Cv:
    """청홍 보자기로 싼 혼수 함. 꼭대기에서 묶고 앞에 봉한 종이를 붙였다"""
    cv = Cv(36, 28)
    x, y = mesh(36, 28)
    # 홍색 보로 감싼 상자. 모서리로 갈수록 어둡다
    body = (y >= 13) & (y < 27) & (x >= 3 - (y > 15)) & (x <= 32 + (y > 15))
    fold = np.sin((x - 18) * 0.55 + (y - 13) * 0.10 * np.sign(x - 18)) * 0.5
    lev = 2.35 - np.clip((x - 12) / 24, -0.4, 1) * 1.2 + fold * 0.7 - (y > 24)
    lay(cv, clean(np.clip(np.floor(lev), 0, 2)), RED[:3], body)
    # 위로 모아 올린 청색 보
    cap = (y >= 9) & (y < 21) & (np.abs(x - 17.5) < 2 + (y - 8) * 3.2) & (np.abs(x - 17.5) < 15) & (y < 20 - np.abs(x - 17.5) * 0.42)
    lev = 2.6 - (x - 14) / 16 + np.cos(np.arctan2(y - 8, x - 17.5) * 11) * 0.6
    one = lay(Cv(36, 28), clean(np.clip(np.floor(lev), 0, 3)), BLUE[1:], cap)
    over(cv, one)
    edge = alpha(one) & ~np.roll(alpha(one), -1, 0)
    lay(cv, x * 0, [BRASS[2]], edge)
    # 매듭과 나비처럼 벌어진 귀
    ears = Cv(36, 28)
    ears.poly([(17, 9), (8, 2), (5, 5), (6, 9), (11, 10)], RED[2]).poly([(17, 9), (6, 9), (11, 10)], RED[1]).line([(8, 2), (15, 8)], RED[3]).line([(6, 5), (13, 9)], RED[0])
    over(cv, ears)
    ears = Cv(36, 28)
    ears.poly([(18, 9), (27, 2), (30, 5), (29, 9), (24, 10)], BLUE[2]).poly([(18, 9), (29, 9), (24, 10)], BLUE[1]).line([(27, 2), (20, 8)], BLUE[4]).line([(29, 5), (22, 9)], BLUE[1])
    over(cv, ears)
    knot = ball(Cv(36, 28), 17.5, 9, 3.4, 3.2, RED, 0.05)
    over(cv, knot)
    # 봉한 종이와 술
    tag = Cv(36, 28)
    # 길할 길(吉)
    tag.rect(14, 14, 9, 11, IVORY[3]).rect(22, 14, 1, 11, IVORY[2]).rect(14, 24, 9, 1, IVORY[2])
    tag.grid(15, 15, ["...#...", "#######", "...#...", ".#####.", ".......", ".#####.", ".#...#.", ".#####."], {"#": INK})
    over(cv, tag)
    for tx, c in ((7, BLUE), (28, BRASS)):
        cv.rect(tx, 17, 1, 3, BRASS[2]).rect(tx - 1, 20, 3, 1, BRASS[3]).rect(tx - 1, 21, 3, 4, c[2]).rect(tx - 1, 21, 1, 4, c[3]).rect(tx + 1, 21, 1, 4, c[1])
    return ink(cv) if line else cv


def lantern(cv: Cv, x: int, y: int, tail: int = 6) -> None:
    """청사초롱. 위는 붉고 아래는 푸른 깁에 불빛이 비친다. (x, y)는 꼭대기 고리, 몸은 폭 11 높이 16"""
    one = Cv(cv.w, cv.h)
    one.rect(x - 3, y + 1, 7, 1, BRASS[2]).rect(x - 4, y + 2, 9, 1, BRASS[0])
    for j in range(13):
        w = 5 if 1 < j < 11 else 4
        r, g, b = (RED[2], RED[1], RED[3]) if j < 7 else (BLUE[2], BLUE[1], BLUE[3])
        one.rect(x - w, y + 3 + j, w * 2 + 1, 1, r).rect(x + w - 1, y + 3 + j, 2, 1, g).rect(x - w, y + 3 + j, 1, 1, g)
        if 2 < j < 11:
            one.rect(x - 2, y + 3 + j, 4, 1, b)
        if 3 < j < 9:
            one.rect(x - 1, y + 3 + j, 2, 1, FIRE[3] if j < 7 else BLUE[4])
    one.rect(x - 5, y + 9, 11, 1, BRASS[2]).rect(x - 4, y + 16, 9, 1, BRASS[0]).rect(x - 3, y + 17, 7, 1, BRASS[2])
    for j in range(tail):
        one.px(x, y + 18 + j, RED[2] if j > 1 else BRASS[3])
        if j > 2:
            one.px(x - 1, y + 18 + j, RED[1]).px(x + 1, y + 18 + j, RED[1])
    over(cv, one)
    cv.px(x, y, BRASS[2])


def peony(cv: Cv, x: int, y: int, k: int) -> None:
    c = [(ROSE[0], ROSE[1], ROSE[2]), (RED[1], RED[2], RED[3]), (IVORY[1], IVORY[2], IVORY[3])][k % 3]
    cv.grid(x - 3, y - 2, [".mlm..", "mllmmd", "lmymld", "mmlmmd", ".dmdd."], {"d": c[0], "m": c[1], "l": c[2], "y": BRASS[3]})


def screen(cv: Cv, x0: int, y0: int, n: int, w: int, h: int) -> None:
    """모란을 그린 병풍. 폭마다 번갈아 꺾여 밝기와 위아래 선이 다르다"""
    for k in range(n):
        lit = k % 2 == 0
        for i in range(w):
            # 꺾인 자리에서 앞으로 나온다
            drop = round((i if lit else w - 1 - i) / (w - 1) * 3)
            a, b = y0 + 3 - drop, y0 + h - 4 + drop
            px = x0 + k * w + i
            paper = PAPER[3] if lit else PAPER[2]
            cv.rect(px, a, 1, b - a + 1, LACQ[2] if lit else LACQ[1]).px(px, a, LACQ[4] if lit else LACQ[3])
            if 0 < i < w - 1:
                cv.rect(px, a + 2, 1, b - a - 4, BLUE[2] if lit else BLUE[1])
                if i % 4 == 1:
                    cv.px(px, a + 4, BRASS[2]).px(px, b - 5, BRASS[2])
            if 2 < i < w - 3:
                cv.rect(px, a + 7, 1, b - a - 21, paper)
                cv.px(px, a + 7, PAPER[1])
                cv.rect(px, b - 11, 1, 5, RED[1] if lit else RED[0])
        # 모란 가지, 괴석, 나비
        mx, top, low = x0 + k * w + w // 2, y0 + 9, y0 + h - 17
        r = rng(4500, k)
        s = 1 if k % 2 else -1
        cv.poly([(mx - 5, low), (mx - 4, low - 5), (mx - 1, low - 8), (mx + 2, low - 4), (mx + 5, low)], STEEL[2]).line([(mx - 4, low - 5), (mx - 1, low - 8)], STEEL[3]).line([(mx + 2, low - 4), (mx + 1, low)], STEEL[1])
        cv.line([(mx, low - 6), (mx + s * 2, low - 14), (mx - s, low - 22), (mx + s, top + 8)], DIRT[1])
        for j, (fx, fy) in enumerate(((s * 2, top + 6), (-s * 2, top + 15), (s * 2, low - 14))):
            for q in (-4, 3):
                cv.rect(mx + fx + q, fy + 2, 2, 2, LEAF[2]).px(mx + fx + q, fy + 2, LEAF[3])
            cv.rect(mx + fx - 1, fy + 3, 3, 2, LEAF[2])
            peony(cv, mx + fx, fy, k + j + int(r.integers(2)))
        if k % 3 == 1:
            cv.dots([(mx - 4, top + 1), (mx - 2, top + 1), (mx - 3, top + 2)], BLUE[2])


def goose(cv: Cv, x: int, y: int, c: list[str], face: int) -> None:
    """보에 싼 나무 기러기"""
    g = ["..kk.....", ".ykk.....", "..kw.....", "..ww...tt", ".wcccctt.", ".wccccc..", "..ddddd.."]
    g = [row if face > 0 else row[::-1] for row in g]
    cv.grid(x, y, g, {"k": TEAL[0], "w": IVORY[3], "y": BRASS[2], "t": DIRT[2], "c": c[2], "d": c[1]})


def feast(cv: Cv, x0: int, y0: int, w: int, h: int) -> None:
    """초례상. 청홍 보를 덮고 촛대, 솔과 대, 대추와 밤, 기러기를 올렸다"""
    x, y = mesh(cv.w, cv.h)
    # 상다리와 보자기
    one = Cv(cv.w, cv.h)
    for lx in (x0 + 3, x0 + w - 6):
        one.rect(lx, y0 + h - 8, 3, 8, LACQ[2]).rect(lx, y0 + h - 8, 1, 8, LACQ[4])
    over(cv, one)
    one = Cv(cv.w, cv.h)
    fold = np.sin((x - x0) * 0.62) * 0.55
    hem = y0 + h - 5 + np.round(np.sin((x - x0) * 0.62) * 0.8)
    cloth = (x >= x0) & (x < x0 + w) & (y >= y0 + 3) & (y < hem)
    lev = 1.9 - (x - x0 - w * 0.4) / w * 1.1 + fold - (y < y0 + 5) * 0.8
    lay(one, clean(np.clip(np.floor(lev), 0, 2)), RED[:3], cloth)
    mid = cloth & (np.abs(x - x0 - w / 2 + 0.5) < w * 0.22)
    lay(one, clean(np.clip(np.floor(lev + 0.3), 0, 2)), BLUE[1:4], mid)
    lay(one, x * 0, [BRASS[2]], cloth & (y >= hem - 2) & (y < hem - 1))
    lay(one, x * 0, [BRASS[1]], cloth & (np.abs(np.abs(x - x0 - w / 2 + 0.5) - w * 0.22) < 0.6))
    over(cv, one)
    # 앞에 수놓은 쌍희 자
    cx = x0 + w // 2
    cv.grid(cx - 6, y0 + 7, ["..#.....#..", "#####.#####", "..#.....#..", ".###...###.", ".#.#...#.#.", ".###...###.", "###########", ".###...###.", ".#.#...#.#.", ".###...###."], {"#": BRASS[3]})
    top = Cv(cv.w, cv.h)
    top.poly([(x0 + 2, y0), (x0 + w - 3, y0), (x0 + w - 1, y0 + 3), (x0, y0 + 3)], LACQ[3]).line([(x0 + 2, y0), (x0 + w - 3, y0)], LACQ[4]).rect(x0, y0 + 3, w, 1, LACQ[1])
    over(cv, top)
    # 솔가지와 대나무를 꽂은 병
    for side, vx in ((0, x0 + 6), (1, x0 + w - 7)):
        one = Cv(cv.w, cv.h)
        one.oval(vx - 3, y0 - 6, 7, 7, IVORY[2]).rect(vx - 1, y0 - 8, 3, 2, IVORY[3]).rect(vx - 2, y0 - 5, 1, 3, IVORY[3]).rect(vx + 2, y0 - 5, 1, 4, IVORY[1]).rect(vx - 1, y0 - 3, 3, 1, BLUE[2])
        over(cv, one)
        one = Cv(cv.w, cv.h)
        if side == 0:
            one.line([(vx, y0 - 9), (vx - 1, y0 - 14), (vx + 1, y0 - 18)], DIRT[1])
            for bx, by in ((-3, -13), (3, -15), (0, -20), (-2, -17)):
                one.oval(vx + bx - 3, y0 + by - 1, 7, 4, LEAF[1]).rect(vx + bx - 2, y0 + by - 1, 4, 1, LEAF[3]).px(vx + bx, y0 + by, LEAF[3])
        else:
            for bx, tall in ((-1, 17), (2, 22)):
                one.rect(vx + bx, y0 - tall, 1, tall - 8, LEAF[4])
                for j in range(y0 - tall + 3, y0 - 9, 5):
                    one.px(vx + bx, j, LEAF[1])
            for bx, by, dx, dy in ((2, -22, 4, 3), (2, -20, -4, 4), (2, -15, 4, 4), (-1, -16, -4, 3), (-1, -13, -3, 4)):
                one.line([(vx + bx, y0 + by), (vx + bx + dx, y0 + by + dy)], LEAF[3]).px(vx + bx + dx // 2, y0 + by + dy // 2 - 1, LEAF[4])
        over(cv, one, LEAF[0] if side else INK)
    # 청홍 초
    for q, c in ((x0 + 15, RED), (x0 + w - 16, BLUE)):
        one = Cv(cv.w, cv.h)
        one.rect(q - 1, y0 - 10, 3, 8, c[2]).rect(q - 1, y0 - 10, 1, 8, c[3]).rect(q - 2, y0 - 2, 5, 1, BRASS[2]).rect(q - 1, y0 - 1, 3, 2, BRASS[1])
        one.px(q, y0 - 11, HAIR[1]).grid(q - 1, y0 - 16, [".o.", ".y.", "oyo", "oyo", ".w."], {"o": FIRE[2], "y": FIRE[3], "w": FIRE[4]})
        over(cv, one)
    # 고임 음식과 기러기 한 쌍
    for q, a, b in ((cx - 9, RED[1], RED[2]), (cx + 9, DIRT[1], DIRT[3])):
        one = Cv(cv.w, cv.h)
        for j, m in enumerate((1, 2, 2, 3)):
            for i in range(-m, m + 1):
                one.px(q + i, y0 - 6 + j, b if (i + j) % 2 else a)
        one.rect(q - 4, y0 - 2, 9, 1, IVORY[3]).rect(q - 2, y0 - 1, 5, 2, IVORY[1])
        over(cv, one)
    one = Cv(cv.w, cv.h)
    goose(one, cx - 5, y0 - 6, BLUE, 1)
    over(cv, one)


def seat() -> Cv:
    """사윗감을 맞으려고 차린 초례청. 왕의 몸에 가리지 않게 청사초롱 둘을 양 끝에 세운다"""
    cv = Cv(120, 88)
    # 돗자리
    cv.poly([(8, 80), (110, 80), (115, 86), (3, 86)], PAPER[1]).line([(8, 80), (110, 80)], PAPER[2])
    for k in range(4, 114, 5):
        cv.line([(k + 2, 81), (k, 86)], PAPER[0])
    cv.line([(5, 84), (113, 84)], PAPER[0]).line([(3, 86), (115, 86)], RED[1])
    one = Cv(120, 88)
    screen(one, 12, 6, 6, 16, 77)
    over(cv, one)
    for px, s in ((6, 1), (113, -1)):
        one = Cv(120, 88)
        one.rect(px - 1, 6, 2, 79, WOOD[3]).rect(px, 6, 1, 79, WOOD[1]).rect(px - 3, 83, 6, 3, WOOD[2]).rect(px - 3, 83, 6, 1, WOOD[4])
        one.rect(px - 3, 5, 6, 2, WOOD[4]).rect(px - 3, 6, 6, 1, WOOD[2])
        over(cv, one)
        lantern(cv, px, 8, 8)
    feast(cv, 27, 58, 66, 27)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"mound": mound(), "beam": beam(), "roots": roots(), "buddha": buddha(), "chest": dowry(), "seat": seat()}
    out |= {f"lamp{i}": lamp(i) for i in range(3)}
    return {f"{ID}_{n}": c for n, c in out.items()}


# ---------------------------------------------------------------- 전투 배경

FLOOR_Y = 100
BG_WALL = [INK, HAIR[0], ROCK[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
BG_FLOOR = [INK, HAIR[0], ROCK[0], ROCK[1], DIRT[0], DIRT[1]]
# 어두운 천장으로 잠길 때 한 단계씩 내려가는 색
DUSK = ({b: a for r in (BG_WALL, WOOD, CARROT) for a, b in zip(r, r[1:])}
        | {HAIR[0]: INK, ROCK[0]: HAIR[0], DIRT[0]: ROCK[0], DIRT[1]: DIRT[0], WHITE: IVORY[2], IVORY[3]: IVORY[1], IVORY[2]: IVORY[0], IVORY[1]: HAIR[2],
           IVORY[0]: HAIR[1], GRASS[4]: GRASS[2], ROCK[3]: ROCK[1], FOX[0]: LACQ[0]})
LAMPS = [(82, 90), (398, 90)]
LANTERNS = [(158, 27), (322, 27), (120, 22), (360, 22)]


def earth(cv: Cv, glow: np.ndarray) -> None:
    """흙벽. 가로로 누운 켜마다 밝기가 다르고 덩이는 잘고 무르다"""
    x, y = mesh(BW, BH)
    r = rng(4650)
    j = [(r.random((60, 60)) - 0.5) * 0.9 for _ in range(2)]
    wx, wy = x + (fbm(x, y, 9, 9, 4651, 2) - 0.5) * 9, y + (fbm(x, y, 40, 9, 4652, 2) - 0.5) * 14
    ci, cj, f1, f2, dx, dy = worley(wx / 9, wy / 6, *j)
    tone = r.random((60, 60))[cj % 60, ci % 60] - 0.5
    bed = rng(4653).random(40)[np.clip(wy // 11, 0, 39).astype(int)] - 0.5
    big = fbm(x, y, 34, 20, 4654, 3) - 0.5
    lev = 1.15 + glow + bed * 1.3 + big * 2.2 + tone * 0.8 - (dx * 0.6 + dy) * 1.1 - (f2 - f1 < 0.08) * 0.7
    lay(cv, clean(np.clip(np.floor(lev), 0, len(BG_WALL) - 1), 2), BG_WALL, y < FLOOR_Y + 4)


def burrow(cv: Cv, cx: int) -> None:
    """안쪽으로 이어지는 굴. 멀리 등불 하나가 보인다"""
    x, y = mesh(BW, BH)
    wob = (fbm(x, y, 5, 5, 4655 + cx, 2) - 0.5) * 5
    def arch(rx: float, top: float, bot: float) -> np.ndarray:
        q = np.abs(x - cx + wob) / rx
        return (q < 1) & (y < bot) & (y > top + (1 - np.sqrt(np.clip(1 - q * q, 0, 1))) * rx)
    out = arch(17, 53, FLOOR_Y + 3)
    lay(cv, np.where((x < cx) & (y < 84) | (y < 58), 3, 1), [HAIR[0], ROCK[0], DIRT[1], DIRT[2]], out)
    lay(cv, x * 0, [INK], arch(14, 56, FLOOR_Y + 4))
    d = np.hypot(x - cx, (y - 84) * 1.1)
    deep = arch(8.5, 71, FLOOR_Y - 2)
    lay(cv, clean(np.clip(3.6 - d / 3.4, 0, 3)), [HAIR[0], ROCK[0], DIRT[0], DIRT[1]], deep)
    cv.rect(cx - 1, 82, 2, 4, FIRE[2]).rect(cx - 1, 83, 2, 2, FIRE[4]).rect(cx - 1, 86, 2, 3, DIRT[2])
    lay(cv, x * 0, [ROCK[0]], arch(14, 56, FLOOR_Y + 4) & ~deep & (y > 94 + np.abs(x - cx) * 0.2))


def ribs(cv: Cv) -> None:
    """뿌리 서까래. 천장 한가운데에서 갈라져 벽을 타고 내려온다"""
    bark = [HAIR[0], ROCK[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
    for k, foot in enumerate((2, 478, 69, 411, 138, 342)):
        s = 1 if foot > 240 else -1
        q = abs(foot - 240)
        pts = smooth([(foot, 104, 6.6), (foot + s, 66, 4.8), (foot - s * 4, 40, 4.4), (foot - s * q * 0.16, 21, 4.0), (foot - s * q * 0.42, 12, 3.6), (240 + s * 14, 7, 3.0)], 6)
        one = Cv(BW, BH)
        tube(one, pts, bark, 4600 + k, 0.6)
        # 곁뿌리
        for dy, ln, way in ((26, 22, -s), (44, 15, s), (84, 10, -s), (88, 9, s)):
            a = min(pts, key=lambda p: abs(p[1] - dy))
            down = 1 if dy > 60 else 0.55
            tube(one, [(a[0], a[1], 2.4), (a[0] + way * ln * 0.55, a[1] + ln * down * 0.7, 1.6), (a[0] + way * ln, a[1] + ln * down * 1.3, 0.9)], bark, 4620 + k * 5 + dy, 0.8)
        # 땅을 움켜쥔 밑동
        for i, (way, drop, fat) in enumerate(((-15, 5, 2.6), (14, 4, 2.6), (-8, 9, 2.8), (7, 9, 2.8))):
            tube(one, [(foot, 95, 4.6), (foot + way * 0.45, 101 + drop * 0.5, fat), (foot + way, 102 + drop, 1.0)], bark, 4640 + k * 4 + i, 0.6)
        cv.oval(foot - 15, 105, 32, 6, HAIR[0])
        lay(cv, np.zeros((BH, BW)), [INK], alpha(one.copy().outline()) & alpha(cv))
        cv.paste(one, 0, 0)


def scroll(kind: int) -> Cv:
    """족자. 해, 구름, 바람, 돌부처. 영감이 찾아다닌 사윗감 넷이다"""
    cv = Cv(36, 60)
    # 끈과 축, 비단 테
    cv.line([(18, 1), (6, 8)], PAPER[1]).line([(18, 1), (30, 8)], PAPER[1]).px(18, 0, BRASS[2])
    cv.rect(4, 9, 28, 46, BLUE[1]).rect(4, 9, 1, 46, BLUE[2]).rect(5, 11, 26, 1, BLUE[2]).rect(5, 52, 26, 1, BLUE[2])
    cv.rect(7, 14, 22, 34, PAPER[2]).rect(7, 14, 22, 1, PAPER[1]).rect(28, 14, 1, 34, PAPER[1]).rect(8, 15, 14, 20, PAPER[3])
    for y in (7, 54):
        cv.rect(2, y, 32, 3, WOOD[2]).rect(2, y, 32, 1, WOOD[4]).rect(1, y, 2, 3, BRASS[2]).rect(33, y, 2, 3, BRASS[1])
    if kind == 0:
        for k in range(12):
            a = k * math.pi / 6
            for d in (8, 9, 10) if k % 2 else (8, 9):
                cv.px(round(18 + math.cos(a) * d), round(26 + math.sin(a) * d), FIRE[2])
        ball(cv, 18, 26, 7, 7, [RED[1], RED[2], RED[2], RED[3]], 0.18)
        for y, o in ((40, 0), (43, 3), (46, 0)):
            for i in range(8, 28):
                cv.px(i, y + (0 if (i + o) % 6 < 3 else 1), BLUE[2]).px(i, y + 1 + (0 if (i + o) % 6 < 3 else 1), TEAL[2])
    elif kind == 1:
        for cx, cy, rx, ry in ((20, 22, 5, 5), (14, 24, 4.5, 4.5), (25, 27, 3.8, 3.8), (11, 29, 3.6, 3.4), (18, 29, 6, 4.4), (24, 31, 3.6, 2.8), (14, 31, 3.8, 2.8)):
            one = ball(Cv(36, 60), cx, cy, rx, ry, [STEEL[2], STEEL[3], STEEL[4], WHITE], 0.12)
            over(cv, one, STEEL[1])
        for i, (rx, ry) in enumerate(((11, 38), (16, 40), (21, 38), (25, 41), (13, 44), (19, 45))):
            cv.rect(rx, ry, 1, 3, BLUE[3] if i % 2 else BLUE[2])
    elif kind == 2:
        for y, x0, n, s in ((22, 9, 13, 4.0), (31, 11, 13, 3.4), (40, 8, 13, 3.0)):
            cv.rect(x0, y + 4, n, 2, TEAL[1]).rect(x0 + 1, y + 4, n - 2, 1, TEAL[2])
            for k in range(26):
                a = math.pi / 2 - k * 0.24
                d = s * (1 - k / 34)
                cv.rect(round(x0 + n + math.cos(a) * d), round(y + 4.4 - s + math.sin(a) * d), 1, 2, TEAL[1])
        cv.dots([(11, 19), (12, 18), (10, 37), (11, 36), (24, 45), (25, 44)], LEAF[3])
    else:
        im = buddha(line=False).im
        im = im.crop((1, 0, 27, 34)).resize((20, 27), Image.Resampling.NEAREST)
        one = Cv(36, 60).paste(im, 8, 18)
        cv.paste(one.outline(HAIR[1]), 0, 0)
        cv.rect(8, 45, 20, 2, GRASS[3]).rect(8, 45, 20, 1, GRASS[4])
    return cv


def ground(cv: Cv) -> None:
    """부슬부슬한 검은흙 바닥. 가운데는 다져져 잔잔하고 가장자리에는 덩이가 굴러다닌다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    calm = np.clip(1.3 - ((x - 240) / 200) ** 2 - ((y - 174) / 66) ** 2, 0, 1)
    glow = glow_at([(240, 100, 150, 2.1), (82, 110, 84, 2.0), (398, 110, 84, 2.0), (240, 172, 270, 1.35)])
    r = rng(4700)
    j = [(r.random((40, 40)) - 0.5) * 0.9 for _ in range(2)]
    wu = u + (fbm(u, v, 9, 5, 4701, 2) - 0.5) * 14
    ci, cj, f1, f2, dx, dy = worley(wu / 17 + 20, v / 6.5, *j)
    tone = r.random((40, 40))[cj, ci] - 0.5
    n = fbm(u, v, 17, 3.4, 4702, 3) - 0.5
    lev = 2.35 + n * (2.4 - calm * 1.3) + (tone * 1.5 - (dx * 0.5 + dy) * 1.2) * (1 - calm * 0.85) + glow
    lev = np.where((f2 - f1 < 0.10) & (calm < 0.35), lev - 0.8, lev)
    lev = np.where(y < 103 + n * 9, lev - 1, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, 5), 2), BG_FLOOR, y >= FLOOR_Y)
    # 두더지가 지나간 자리에 줄지어 솟은 흙
    for k, (px, py, half, tall) in enumerate(((46, 142, 13, 8), (22, 153, 17, 11), (438, 144, 13, 8), (462, 157, 18, 12))):
        one = Cv(BW, BH)
        heap(one, px, py, half, tall, 4710 + k, HEAP, 4.5)
        cv.oval(px - half + 1, py - 4, half * 2 + 6, 7, HAIR[0])
        cv.paste(one.outline(), 0, 0)
    # 굴러다니는 흙덩이와 잔돌
    for i in range(110):
        px, py = int(r.integers(0, BW)), int(r.integers(106, BH - 4))
        s = (py - 60) / 45
        if calm[py, px] > 0.5 and (r.random() < 0.8 or s > 2.6):
            continue
        k = 1 + s * r.uniform(0.35, 0.95)
        one = Cv(40, 30)
        ramp = STONES if i % 5 == 0 else [HAIR[0], ROCK[0], HAIR[1], ROCK[1], DIRT[1], ROCK[3]]
        stone(one, 18, 14, 1 + k, 0.8 + k * 0.7, int(r.integers(9999)), ramp, facet=2.4 + k * 0.6, bias=-0.35, flat=0.7)
        cv.oval(px + 18 - round(1 + k), py + 14, round(3 + k * 2), max(1, round(k * 0.7)), HAIR[0])
        paste_in(cv, one, px, py)


def bg() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    glow = glow_at([(240, 62, 140, 2.2), *((a, b, 64, 3.6) for a, b in LAMPS), *((a, b + 10, 50, 2.9) for a, b in LANTERNS)])
    earth(cv, glow - np.clip((26 - y) / 26, 0, 1))
    for cx in (160, 320):
        burrow(cv, cx)
    # 벽에 박힌 돌
    r = rng(4660)
    for k in range(34):
        px, py = int(r.integers(0, BW)), int(r.integers(26, 96))
        if 140 < px < 340:
            continue
        one = Cv(40, 30)
        q = r.uniform(2.5, 5.5)
        stone(one, 18, 14, q * 1.2, q, 4661 + k, [HAIR[0], ROCK[0], ROCK[1], ROCK[2], ROCK[3]], facet=4, bias=-0.5 + glow[py, px] * 0.35, flat=2)
        lay(one, np.zeros((30, 40)), [HAIR[0]], alpha(one.copy().outline()) & ~alpha(one))
        paste_in(cv, one, px - 18, py - 14)
    ground(cv)
    hang = rng(4670)

    caps: list[tuple[int, int, int]] = []

    def crop(to: Cv) -> None:
        ribs(to)
        # 천장 흙에 박힌 무와 당근. 두셋씩 모여 나고 가장자리로 갈수록 크다
        for k, cx in enumerate((14, 25, 48, 86, 97, 107, 126, 163, 173, 201, 226, 236, 262, 286, 297, 318, 351, 361, 390, 401, 424, 455, 467)):
            far = 0.62 + abs(cx - 240) / 240 * 0.55
            red = k * 7 % 5 in (0, 1, 3)
            ln = round((15 if red else 19) * far * hang.uniform(0.85, 1.35))
            top, fat = 5 + int(hang.integers(0, 4)), (2.6 if red else 3.8) * far * hang.uniform(0.9, 1.2)
            caps.append((cx, max(top, 7), round(fat) + 2))
            drop_root(to, cx, top, ln, fat, CARROT if red else [GRASS[2], IVORY[0], IVORY[1], IVORY[2], IVORY[3]], 4680 + k, hang.uniform(-2, 2))
    vault(cv, [INK, INK, HAIR[0], ROCK[0], DIRT[0]], DUSK, 4690, crop)
    # 채소가 박힌 자리에 비어져 나온 흙. 없으면 어깨가 자로 자른 듯 보인다
    for k, (cx, cy, w) in enumerate(caps):
        for i in range(-w, w + 1):
            low = cy + (1, 1, 2, 2, 1, 2, 2)[(i + k) % 7] - (abs(i) == w) - (abs(i) >= w - 1)
            cv.rect(cx + i, 2, 1, low - 2, INK).px(cx + i, low, ROCK[0] if (i + k) % 3 else HAIR[0])
    # 족자
    for k, px in enumerate((35, 104, 376, 445)):
        cv.paste(scroll(k).outline(), px - 18, 32)
    # 가운데 초례청. 돗자리가 앞으로 넓게 깔린다
    s = seat()
    cv.oval(170, 98, 140, 10, HAIR[0])
    cv.paste(s, 180, 18)
    # 천장에서 늘어뜨린 청사초롱
    for a, b in LANTERNS:
        cv.line([(a, 8), (a, b)], PAPER[0])
        lantern(cv, a, b, 7)
    # 뿌리 서까래 밑동 앞의 호롱
    for k, (a, b) in enumerate(LAMPS):
        cv.oval(a - 8, 110, 18, 5, HAIR[0])
        cv.paste(lamp(k), a - 8, 86)
    # 앞쪽 귀퉁이
    def near(one: Cv, px: int, py: int) -> None:
        cv.oval(px + 1, py + one.h - 4, one.w - 2, 6, HAIR[0])
        paste_in(cv, one, px, py)
    ps = props()
    near(ps[f"{ID}_mound"], 6, 108)
    near(ps[f"{ID}_chest"], 436, 106)
    for px, half, tall, seed in ((-4, 58, 42, 4695), (484, 58, 40, 4696)):
        one = Cv(BW, BH + 6)
        heap(one, px, BH + 4, half, tall, seed, HEAP, 7)
        one.outline()
        cv.paste(one.im.crop((0, 0, BW, BH)), 0, 0)
    near(ps[f"{ID}_roots"], 36, 209)
    near(ps[f"{ID}_buddha"], 420, 198)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["####################", "####################", "####............####", "###..............###", "###..............###", "#.................##",
        "#......####.......##", "#......####.......##", "#.................##", "##...............###", "###......##.....####", "####################", "####################"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(4900)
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
        ("seat", 13.5, 3), ("beam", 4, 3), ("lamp0", 7, 2), ("lamp1", 10, 8), ("lamp2", 1, 6), ("mound", 5, 5), ("roots", 2, 8), ("buddha", 8, 3), ("chest", 16, 7),
        ("mound", 14, 9), ("roots", 6, 9), ("buddha", 12, 10), ("beam", 5, 10), ("chest", 3, 5))]
    put += [(gate().im, 6, 2), (coffer(False).im, 11, 9)]
    put += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((9, 4), (9, 5), (3, 7), (8, 9)))]
    put += [(cell(f"mobs_{ID}.png", 0, k, 48, 48), i, j) for k, (i, j) in enumerate(((5, 7), (6, 4), (14, 7), (10, 10)))]
    king = Image.open(OUT / "boss_moleking.png").convert("RGBA").crop((0, 0, 112, 112))
    put.append((king, 13.5, 4))
    for im, i, j in sorted(put, key=lambda q: q[2]):
        px, py = round(i * T) + 12, j * T + 21
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        elif im is king:
            shade_oval(cv, px, py, 56, 12)
            px, py = px - 4, py + 2
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(back: Cv, king: int) -> Cv:
    """king이 0보다 작으면 몹 다섯, 아니면 그 모습의 왕"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), px, py, 32, 61) for k, (px, py) in enumerate(((190, 150), (198, 212), (128, 134), (136, 194)))]
    if king < 0:
        who += [(cell(f"mobs_{ID}.png", 0, k % 4, 48, 48), px, py, 24, 45) for k, (px, py) in enumerate(((280, 150), (272, 212), (336, 136), (332, 178), (376, 220)))]
    else:
        who.append((cell("boss_moleking.png", 0, king, 112, 112), 318, 196, 60, 110))
    for im, px, py, ox, oy in sorted(who, key=lambda q: q[2]):
        shade_oval(cv, px, py, 60 if ox == 60 else 26, 14 if ox == 60 else 8)
        cv.paste(im, px - ox, py - oy)
    return cv


SIZES = {"mound": (32, 24), "beam": (40, 52), "lamp0": (16, 28), "lamp1": (16, 28), "lamp2": (16, 28), "roots": (32, 28), "buddha": (28, 40),
         "chest": (36, 28), "seat": (120, 88)}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 4, bg="#ffffff")
        preview(pim, out / "props.png", 6)
        preview(pim, out / "props_dark.png", 4, bg=ROCK[0])
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, -1).im, out / "battle.png", 3)
        preview(battle(back, 0).im, out / "battle_king.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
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
