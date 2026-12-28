"""하늘문(void) 지역의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/region_void.py [미리보기 폴더]
- 출력: public/assets/의 tiles_void·props_void(png, json)와 bg_void.png
- 땅은 6px 네모로 떨어져 나가고, 빈자리에는 24px 격자와 별이 보인다
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 전투 장면을 그곳에 저장
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, Cv, atlas, preview, save
from world import (BH, BW, T, alpha, blade, check, clean, clipped, fbm, flat_top, grass, ground_uv, ink, lay, mesh, pebble,
                   peaks, pine_pads, rng, spots, tile_noise, tube, tuft, wall_column)

GRASS, LEAF, DIRT, ROCK = PAL["grass"], PAL["leaf"], PAL["dirt"], PAL["rock"]
STEEL, LACQ, BRASS, RED = PAL["steel"], PAL["lacquer"], PAL["brass"], PAL["red"]
TEAL, IVORY, PURPLE, HAIR = PAL["teal"], PAL["ivory"], PAL["purple"], PAL["hair"]
FOXF, NIGHT, VOID = PAL["foxfire"], PAL["night"], PAL["void"]
ROSE, GLOW = PAL["rose"], PAL["glow"][0]

C = 6  # 떨어져 나가는 칸의 크기
# 해가 진 뒤의 풀빛. 낮은 풀밭의 색 단계를 그대로 옮긴다
DUSK = [LEAF[0], GRASS[0], LEAF[1], GRASS[1], LEAF[2], LEAF[3]]
TO_DUSK = dict(zip(GRASS, DUSK))
# 색을 잃은 풀밭
TO_FADE = dict(zip(DUSK, [NIGHT[1], STEEL[0], STEEL[0], STEEL[0], STEEL[0], STEEL[1]]))
SOIL = [ROCK[0], DIRT[0], ROCK[1], ROCK[2], ROCK[3]]
# 어스름에 잠긴 옛 벼랑
TO_RUIN = dict(zip(ROCK, [INK, ROCK[0], ROCK[1], HAIR[1], ROCK[2], ROCK[3]]))
TO_COLD = dict(zip(ROCK, [VOID[0], VOID[1], NIGHT[1], NIGHT[2], STEEL[0], NIGHT[3]]))


# ---------------------------------------------------------------- 타일

def void_tile(var: int, stars: int = 3, bright: bool = False) -> Cv:
    """별이 드문 어둠. 격자선은 타일의 위와 왼쪽에만 그어 이웃과 이어지고, 변종마다 군데군데 끊긴다"""
    cv = Cv(T, T).rect(0, 0, T, T, VOID[0])
    r = rng(78, var)
    gap = [int(v) for v in r.integers(4, 14, 2)]
    ln = [int(v) for v in r.integers(3, 9, 2)]
    for i in range(T):
        if not gap[0] <= i < gap[0] + ln[0]:
            cv.px(i, 0, VOID[1])
        if not gap[1] <= i < gap[1] + ln[1]:
            cv.px(0, i, VOID[1])
    cv.dots([(0, 0), (1, 0), (0, 1), (T - 1, 0), (0, T - 1)], VOID[2])
    for i, (x, y) in enumerate(spots(780 + var, stars, 3, T - 3, 7)):
        if bright and i == 0:
            cv.dots([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], NIGHT[3]).px(x, y, FOXF[3])
        else:
            cv.px(x, y, [NIGHT[2], VOID[2], NIGHT[3], PURPLE[1]][int(r.integers(4))])
    return cv


def paste_cell(dst: Cv, src: Cv, i: int, j: int) -> None:
    dst.paste(src.im.crop((i * C, j * C, (i + 1) * C, (j + 1) * C)), i * C, j * C)


def land(src: Cv, plan: list[str], var: int) -> Cv:
    """plan대로 칸을 비운 땅. # 땅, f 바랜 땅, o 빈칸.
    맨 아랫줄은 비우지 않는다. 그래야 윗줄 빈칸의 위쪽이 언제나 땅이라 흙 단면을 그릴 수 있다"""
    assert "o" not in plan[3]
    cv = void_tile(var, 5)
    faded = src.recolor(TO_FADE)
    solid = lambda i, j: j < 0 or not (0 <= i < 4) or plan[j][i] in "#f"
    for j in range(4):
        for i in range(4):
            ch, x, y = plan[j][i], i * C, j * C
            if ch in "#f":
                paste_cell(cv, faded if ch == "f" else src, i, j)
                if j and not solid(i, j - 1):
                    cv.rect(x, y, C, 1, DUSK[5] if ch == "#" else NIGHT[4])
                continue
            if solid(i, j - 1):
                r = rng(79, var, i, j)
                for k in range(C):
                    ln = 2 + (int(r.integers(3)) > 0)
                    cv.rect(x + k, y, 1, ln, SOIL[2]).px(x + k, y, SOIL[3]).px(x + k, y + ln - 1, SOIL[0])
    return cv


# 0~5는 걷는 땅이라 조용하게 둔다(2와 4는 빛을 잃은 칸). 6은 들꽃, 7~10은 칸이 빠진 땅
FLOORS = [
    ["####", "####", "####", "####"],
    ["####", "####", "####", "####"],
    ["####", "####", "#f##", "####"],
    ["####", "####", "####", "####"],
    ["####", "#ff#", "##f#", "####"],
    ["####", "####", "####", "####"],
    ["####", "####", "####", "####"],
    ["####", "#ooo", "#ooo", "####"],
    ["####", "oo##", "ooo#", "####"],
    ["f###", "###o", "##oo", "####"],
    ["####", "#oo#", "##o#", "####"],
]


def bloom(cv: Cv, x: int, y: int) -> None:
    """(x, y)가 꽃술인 흰 들꽃"""
    cv.dots([(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)], IVORY[3]).px(x, y, BRASS[2]).dots([(x + 1, y + 2), (x + 1, y + 1)], LEAF[0])


def floor(var: int) -> Cv:
    src = grass(var % 6)
    if var == 5:
        for i, (x, y) in enumerate(((6, 5), (15, 15))):
            pebble(src, x, y, [GRASS[0], ROCK[1], ROCK[2], ROCK[3]], i == 0)
    cv = land(src.recolor(TO_DUSK), FLOORS[var], var)
    if var == 6:
        bloom(cv, 8, 14)
    if var == 7:
        # 구멍 너머로 보이는 밝은 별
        cv.dots([(17, 13), (19, 13), (18, 12), (18, 14)], NIGHT[3]).px(18, 13, FOXF[3])
    return cv


def extra(var: int) -> Cv:
    if var == 0:
        # 꽃 두 송이만 남은 땅
        cv = land(grass(0).recolor(TO_DUSK), ["oooo", "o##o", "o##o", "####"], 20)
        bloom(cv, 9, 10)
        bloom(cv, 14, 13)
        return cv
    # 아직 한낮인 채로 남은 풀밭
    cv = grass(3).recolor(TO_DUSK)
    day = grass(0).recolor(dict(zip(GRASS, GRASS[1:] + GRASS[5:])))
    for x, y, k in ((7, 7, 0), (13, 13, 2), (19, 14, 3)):
        tuft(day, x, y, k, 2, 5)
    bloom(day, 14, 9)
    bloom(day, 9, 14)
    for i, j in ((1, 1), (2, 1), (1, 2), (2, 2), (3, 2)):
        paste_cell(cv, day, i, j)
    cv.rect(6, 18, 18, 1, DUSK[0]).rect(18, 6, 1, 6, DUSK[0])
    return cv


# 벽 두 칸(4x8칸). R 남은 돌, w 돌이 빠지고 남은 그물, . 빈자리. 아래 두 줄은 이웃과 이어지게 언제나 돌이다
WALLS = [
    ["....", "..w.", ".ww.", "wwRw", "RwRR", "RRRR", "RRRR", "RRRR"],
    [".w..", ".ww.", "wRw.", "RRww", "RRRw", "RRRR", "RRRR", "RRRR"],
    ["....", "....", "...w", "w.ww", "wwwR", "RRwR", "RRRR", "RRRR"],
]


def ghost_wall(var: int) -> tuple[Cv, Cv]:
    """지워지는 벼랑. 발치에는 돌이 남았고, 위로 갈수록 그물 윤곽만 남다가 별 사이로 사라진다"""
    old = Cv(T, T * 2)
    up, dn = wall_column(var, "cliff")
    old.paste(up, 0, 0).paste(dn, 0, T)
    ruin, cold = old.recolor(TO_RUIN | TO_DUSK), old.recolor(TO_COLD | TO_DUSK)
    cv = Cv(T, T * 2)
    cv.paste(void_tile(30 + var, 3, var == 2), 0, 0).paste(void_tile(33 + var, 2), 0, T)
    at = lambda i, j: WALLS[var][j][i % 4] if 0 <= j < 8 else "."
    for j in range(8):
        for i in range(4):
            x, y = i * C, j * C
            if at(i, j) == "R":
                # 윗입술의 풀은 벼랑 꼭대기가 사라졌으므로 쓰지 않고 돌결은 아래 칸에서 빌린다
                a = (x, max(y, 12), x + C, max(y, 12) + C)
                cv.paste((cold if j < 5 else ruin).im.crop(a), x, y)
                if at(i, j - 1) != "R":
                    cv.rect(x, y, C, 1, STEEL[2] if j < 5 else ROCK[4])
                if i and at(i - 1, j) != "R":
                    cv.rect(x, y, 1, C, NIGHT[3] if j < 5 else ROCK[3])
            elif at(i, j) == "w":
                cv.rect(x, y, C, 1, VOID[2]).rect(x, y, 1, C, VOID[2])
                if i < 3 and at(i + 1, j) == ".":
                    cv.rect(x + C, y, 1, C, VOID[2])
                if at(i, j + 1) == ".":
                    cv.rect(x, y + C, C, 1, VOID[2])
    a, b = Cv(T, T), Cv(T, T)
    a.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    b.paste(cv.im.crop((0, T, T, T * 2)), 0, 0)
    return a, b


def edge(var: int) -> Cv:
    """땅 바로 아래 칸에 쓰는 흙 단면. 3px 기둥마다 길이가 다르고 끝은 네모로 떨어진다"""
    cv = void_tile(50 + var, 2)
    x, y = mesh(T, T)
    n = tile_noise(6, 81, var)
    r = rng(82, var)
    lens = [6 + 3 * int(v) for v in r.integers(0, 4, 8)]
    for i, ln in enumerate(lens):
        m = (x >= i * 3) & (x < i * 3 + 3) & (y < ln)
        lev = 3.2 - y / ln * 2.6 + (n - 0.5) * 2.2
        lay(cv, np.clip(np.floor(lev), 0, 3), SOIL, m)
        cv.rect(i * 3, 0, 3, 1 + (i + var) % 2, DUSK[2])
        if i % 3 == var % 3:
            q = ln + 2 + int(r.integers(0, 4))
            if q < T - 3:
                cv.rect(i * 3, q, 3, 3, SOIL[1]).rect(i * 3, q, 3, 1, SOIL[3])
    return cv


def side(right: bool, var: int) -> Cv:
    """땅의 옆 칸에 쓰는 어둠. right면 땅이 왼쪽에 있다. 땅끝이 3px 계단으로 들쭉날쭉 튀어나온다"""
    cv = void_tile(60 + var + 2 * right, 2)
    src = grass(var).recolor(TO_DUSK)
    r = rng(83, right, var)
    wide = [int(v) for v in r.choice([0, 3, 3, 6], 8)]
    for j, w in enumerate(wide):
        if not w:
            continue
        x, y = 0 if right else T - w, j * 3
        cv.paste(src.im.crop((x, y, x + w, y + 3)), x, y)
        # 튀어나온 만큼만 윗변의 빛과 아랫변의 흙을 그린다
        up, dn = wide[j - 1] if j else w, wide[j + 1] if j < 7 else w
        if up < w:
            cv.rect(up if right else x, y, w - up, 1, DUSK[5])
        if dn < w:
            a = dn if right else x
            cv.rect(a, y + 3, w - dn, 3, SOIL[2]).rect(a, y + 5, w - dn, 1, SOIL[0]).rect(a, y + 3, w - dn, 1, SOIL[3])
    return cv


def tiles() -> dict[str, Cv]:
    out = {f"vtop{i}": void_tile(i, 2 + i % 3, i == 5) for i in range(6)}
    for i in range(3):
        out[f"vface{i}"], out[f"vbase{i}"] = ghost_wall(i)
        out[f"vedge{i}"] = edge(i)
    for i in range(2):
        out[f"vleft{i}"], out[f"vright{i}"] = side(False, i), side(True, i)
    out |= {f"vfloor{i}": floor(i) for i in range(len(FLOORS))} | {f"vextra{i}": extra(i) for i in range(2)}
    return out


# ---------------------------------------------------------------- 소품

def chip(cv: Cv, x: int, y: int, s: int, ramp: tuple[str, str, str]) -> None:
    """떨어져 나온 네모 조각. ramp는 어두운 색부터"""
    cv.rect(x, y, s, s, ramp[1]).rect(x, y, s, 1, ramp[2])
    if s > 2:
        cv.rect(x, y, 1, s, ramp[2]).rect(x + 1, y + s - 1, s - 1, 1, ramp[0]).rect(x + s - 1, y + 1, 1, s - 1, ramp[0])


def bite(cv: Cv, cells: list[tuple[int, int]], s: int = 3) -> None:
    for x, y in cells:
        cv.rect(x, y, s, s, None)


def masonry(cv: Cv, x: int, y: int, w: int, h: int, seed: int, ramp: list[str] = ROCK, lift: float = 0.0) -> None:
    """빛을 왼쪽 위에서 받는 다듬은 돌"""
    px, py = mesh(cv.w, cv.h)
    n = fbm(px, py, 4, 4, seed, 2)
    m = (px >= x) & (px < x + w) & (py >= y) & (py < y + h)
    lev = 3.3 + lift - (px - x) / w * 1.9 - (py - y) / h * 0.5 + (n - 0.5) * 1.6
    lay(cv, clean(np.clip(np.floor(lev), 1, 4), 2), ramp, m)
    cv.rect(x, y, w, 1, ramp[5]).rect(x, y + 1, 1, h - 1, ramp[4]).rect(x, y + h - 1, w, 1, ramp[1]).rect(x + w - 1, y + 1, 1, h - 1, ramp[1])


def gatepiece() -> Cv:
    """하늘문의 왼쪽 기둥과 처마 한 토막"""
    cv = Cv(46, 58)
    masonry(cv, 3, 50, 25, 7, 400)
    masonry(cv, 6, 45, 19, 5, 401, lift=0.4)
    masonry(cv, 8, 24, 15, 21, 402)
    # 기둥에 새긴 태극. 칠이 바랬다
    x, y = mesh(cv.w, cv.h)
    ex, ey = x - 15, y - 34
    disc = np.hypot(ex, ey) <= 5.2
    red = (ey < np.where(ex < 0, 1, -1) * np.sqrt(np.maximum(0, 6.5 - (np.abs(ex) - 2.6) ** 2)))
    lay(cv, x * 0, [ROCK[0]], np.hypot(ex, ey) <= 6.2)
    lay(cv, np.where(red, 2, 0) + (ex + ey < -2), [NIGHT[2], NIGHT[3], RED[0], RED[1]], disc)
    cv.dots([(18, 36), (17, 37), (18, 37), (12, 31)], ROCK[2])
    cv.line([(21, 27), (19, 29), (20, 31)], ROCK[0]).line([(9, 41), (12, 42), (14, 44)], ROCK[0])
    # 공포와 들보. 단청이 바랬다
    cv.rect(6, 20, 20, 4, LACQ[1]).rect(6, 20, 20, 1, LACQ[3])
    for i in range(5):
        cv.rect(7 + i * 4, 21, 2, 3, TEAL[1]).px(7 + i * 4, 21, TEAL[2])
    cv.rect(4, 15, 34, 5, TEAL[0]).rect(4, 15, 34, 1, TEAL[1]).rect(4, 19, 34, 1, LACQ[0])
    for i in range(6):
        cv.rect(6 + i * 6, 16, 3, 3, LACQ[2]).px(6 + i * 6, 16, LACQ[4]).px(7 + i * 6, 17, BRASS[2])
    # 기와. 왼쪽으로 흘러내린 처마 끝이 들렸다
    for q in range(3, 15):
        left = round(9 * (1 - ((q - 3) / 11) ** 0.55)) + 1
        for x in range(left, 41):
            k = x % 4
            cv.px(x, q, STEEL[0] if k == 3 else STEEL[2] if k == 1 else STEEL[1])
            if k == 1 and q in (5, 9):
                cv.px(x, q, STEEL[1])
        cv.px(left, q, STEEL[3])
    cv.rect(1, 12, 5, 3, None).dots([(1, 9), (1, 10), (2, 11), (3, 12), (4, 13), (5, 13)], STEEL[3]).dots([(2, 12), (3, 13), (4, 14), (5, 14)], STEEL[0]).dots([(2, 10), (3, 11), (4, 12), (5, 12)], STEEL[1])
    for x in range(6, 41, 4):
        cv.rect(x - 1, 13, 3, 2, STEEL[3]).px(x + 1, 14, STEEL[1]).px(x, 13, STEEL[4])
    cv.rect(9, 2, 30, 3, STEEL[1]).rect(9, 2, 30, 1, STEEL[3]).rect(9, 4, 30, 1, STEEL[0]).rect(8, 1, 3, 4, STEEL[1]).rect(8, 1, 2, 1, STEEL[4]).rect(8, 2, 1, 3, STEEL[3])
    # 오른쪽은 네모나게 지워졌다
    bite(cv, [(x, y) for x in range(36, 46, 3) for y in range(0, 24, 3)])
    bite(cv, [(33, 0), (33, 3), (33, 9), (30, 0), (33, 18), (30, 18), (33, 15), (27, 0)])
    bite(cv, [(20, 42), (20, 39)])
    chip(cv, 37, 3, 4, (STEEL[0], STEEL[1], STEEL[3]))
    chip(cv, 38, 12, 5, (TEAL[0], TEAL[1], TEAL[2]))
    # 들보에 매달린 현판. '하'만 남고 뒤 글자는 지워졌다
    cv.rect(27, 20, 1, 3, BRASS[1]).rect(34, 20, 1, 3, BRASS[1])
    cv.rect(25, 22, 14, 15, BRASS[1]).rect(25, 22, 14, 1, BRASS[3]).rect(25, 22, 1, 15, BRASS[2]).rect(25, 36, 14, 1, BRASS[0]).rect(26, 23, 13, 13, VOID[0])
    cv.grid(27, 24, HANGUL[0], {"b": BRASS[3]})
    bite(cv, [(36, 31), (36, 34), (39, 34)])
    chip(cv, 40, 24, 3, (BRASS[0], BRASS[1], BRASS[3]))
    chip(cv, 40, 33, 3, (VOID[0], VOID[1], BRASS[2]))
    chip(cv, 37, 41, 4, (BRASS[0], BRASS[1], BRASS[3]))
    chip(cv, 30, 47, 3, (ROCK[1], ROCK[3], ROCK[5]))
    return ink(cv)


def clod(cv: Cv, x0: int, y0: int, lens: list[int], seed: int, deep: int = 9) -> None:
    """네모난 땅 한 칸. 윗면은 풀, 앞면은 3px 기둥으로 깎인 흙"""
    w = len(lens) * 3
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 4, 3, seed, 2)
    top = (x >= x0) & (x < x0 + w) & (y >= y0) & (y < y0 + deep)
    lay(cv, clean(2.2 + (n > 0.42) + (n > 0.62) * 1.0, 2), [LEAF[0], LEAF[1], LEAF[1], LEAF[2], LEAF[3]], top)
    cv.rect(x0, y0, w, 1, LEAF[3]).rect(x0, y0, 1, deep, LEAF[3])
    for i, ln in enumerate(lens):
        m = (x >= x0 + i * 3) & (x < x0 + i * 3 + 3) & (y >= y0 + deep) & (y < y0 + deep + ln)
        lev = 3.9 - i / len(lens) * 1.7 - (y - y0 - deep) / 16 * 1.6 + (n - 0.5) * 2.4
        lay(cv, clean(np.clip(np.floor(lev), 0, 4)), [ROCK[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]], m)
        cv.rect(x0 + i * 3, y0 + deep, 3, 1 + i % 2, LEAF[1]).px(x0 + i * 3 + i % 3, y0 + deep + 1 + i % 2, LEAF[2])


def floating(var: int) -> Cv:
    cv = Cv(32, 42)
    if var == 0:
        clod(cv, 4, 16, [5, 8, 11, 14, 11, 8, 6, 3], 410)
        # 어린 소나무
        tube(cv, [(15, 21, 1.6), (14, 14, 1.3), (16, 8, 1)], [LACQ[0], LACQ[1], LACQ[2], LACQ[3]], 411)
        pine_pads(cv, [(8, 13.5, 6.5, 4, 0.04), (23, 11.5, 6.5, 4, -0.02), (14, 6, 9, 5, 0.1)], 413, LEAF)
        cv.dots([(23, 20), (22, 21), (24, 21), (23, 22)], IVORY[3]).px(23, 21, BRASS[2]).px(23, 23, LEAF[0])
        chip(cv, 5, 35, 3, (DIRT[0], DIRT[2], DIRT[3]))
        chip(cv, 25, 36, 4, (DIRT[0], DIRT[1], DIRT[3]))
        chip(cv, 15, 38, 3, (DIRT[0], DIRT[1], DIRT[2]))
    else:
        clod(cv, 4, 14, [3, 7, 9, 12, 14, 11, 8, 5], 412)
        # 주인 없는 장독 둘
        for jx, jy, rw, rh in ((8, 4, 11, 15), (19, 10, 8, 10)):
            cv.oval(jx, jy + 2, rw, rh - 2, LACQ[1]).oval(jx, jy + 2, rw - 3, rh - 4, LACQ[2]).rect(jx + 2, jy + 5, 2, max(2, rh // 3), LACQ[4])
            cv.rect(jx + 2, jy, rw - 4, 3, LACQ[1]).rect(jx + 1, jy + 1, rw - 2, 1, LACQ[3]).rect(jx + 2, jy, rw - 5, 1, LACQ[4])
            cv.rect(jx + 2, jy + rh // 2 + 1, rw - 4, 1, LACQ[0]).rect(jx + 2, jy + rh, rw - 4, 1, LACQ[0])
        chip(cv, 7, 32, 4, (DIRT[0], DIRT[2], DIRT[3]))
        chip(cv, 24, 35, 3, (DIRT[0], DIRT[1], DIRT[3]))
        chip(cv, 15, 38, 3, (DIRT[0], DIRT[1], DIRT[2]))
    return ink(cv)


def lostsign() -> Cv:
    cv = Cv(28, 36)
    W = [HAIR[1], HAIR[2], ROCK[3], ROCK[4], ROCK[5]]
    cv.rect(11, 20, 4, 14, W[1]).rect(11, 20, 1, 14, W[3]).rect(14, 20, 1, 14, W[0])
    cv.poly([(1, 7), (22, 4), (24, 6), (23, 19), (2, 21), (1, 19)], W[2])
    cv.line([(1, 7), (22, 4)], W[4]).line([(1, 8), (1, 18)], W[3]).line([(2, 21), (23, 19)], W[0]).line([(23, 7), (23, 18)], W[1])
    cv.line([(4, 19), (13, 18)], W[1]).line([(6, 7), (11, 6)], W[3]).line([(15, 17), (20, 17)], W[3])
    # 글자는 사라지고 글자 자리를 알리는 빈 네모만 남았다
    for x, y in ((3, 10), (9, 9), (15, 9)):
        cv.rect(x, y, 5, 6, INK).rect(x + 1, y + 1, 3, 4, W[3]).px(x, y + 6, W[1])
    cv.dots([(4, 18), (5, 18), (8, 17), (10, 17), (11, 17)], W[0])
    bite(cv, [(21, 3), (21, 6), (24, 3), (24, 6), (18, 3), (21, 9), (24, 9)])
    chip(cv, 23, 1, 3, (W[1], W[2], W[4]))
    chip(cv, 22, 23, 3, (W[1], W[2], W[4]))
    cv.dots([(3, 8), (21, 18)], BRASS[1])
    cv.grid(7, 32, [".ll....l..", "lmml..lml.", "mmdd..mdd."], {"l": ROCK[4], "m": ROCK[3], "d": ROCK[1]})
    return ink(cv)


def cursor(i: int) -> Cv:
    """강산을 그리다 두고 간 붓. 붓끝에 남은 물감이 밝아졌다 어두워진다"""
    cv = Cv(12, 20)
    cv.rect(5, 1, 3, 9, BRASS[1]).rect(5, 1, 1, 9, BRASS[2]).rect(7, 1, 1, 9, BRASS[0]).px(6, 1, INK).rect(5, 4, 3, 1, BRASS[0])
    cv.rect(4, 10, 5, 2, ROCK[2]).rect(4, 10, 3, 1, ROCK[4])
    lit, mid, low = ((FOXF[4] if len(FOXF) > 4 else IVORY[3], FOXF[3], FOXF[2]), (FOXF[3], FOXF[2], FOXF[1]), (FOXF[1], FOXF[0], VOID[1]))[i]
    cv.rect(3, 12, 7, 3, mid).rect(4, 15, 5, 2, mid).rect(5, 17, 3, 1, low).px(6, 18, low)
    cv.rect(4, 12, 2, 4, lit).rect(9, 13, 1, 2, low).px(8, 16, low)
    if i == 0:
        cv.px(1, 15, FOXF[2]).px(10, 17, FOXF[2])
    return ink(cv)


# 비석에 새긴 5x5 글자
NAMES = {
    "나": ["d..d.", "d..d.", "d..dd", "dd.d.", "...d."],
    "비": ["d.d.d", "ddd.d", "d.d.d", "ddd.d", "....d"],
    "소": ["..d..", ".d.d.", "d...d", "..d..", "ddddd"],
    "리": ["ddd.d", "..d.d", "ddd.d", "d...d", "ddd.d"],
    "두": [".ddd.", ".d...", ".ddd.", "ddddd", "..d.."],
    "부": [".d.d.", ".ddd.", ".ddd.", "ddddd", "..d.."],
    "고": [".ddd.", "...d.", ".d.d.", ".d...", "ddddd"],
    "니": ["d...d", "d...d", "d...d", "ddd.d", "....d"],
    "가": ["dd.d.", ".d.d.", ".d.dd", "d..d.", "...d."],
    "도": [".ddd.", ".d...", ".ddd.", "..d..", "ddddd"],
}


def savestone() -> Cv:
    """떠난 사람들의 이름을 새긴 비석. 몇몇 이름에는 아직 불이 들어온다"""
    cv = Cv(36, 54)
    masonry(cv, 3, 46, 30, 7, 420)
    masonry(cv, 6, 42, 24, 4, 421, lift=0.4)
    masonry(cv, 7, 11, 22, 31, 422, [ROCK[0], ROCK[1], STEEL[1], IVORY[0], IVORY[1], IVORY[2]], 0.5)
    cv.rect(9, 13, 18, 27, IVORY[0]).rect(9, 13, 18, 1, STEEL[1]).rect(9, 13, 1, 27, STEEL[1])
    # 지붕돌
    cv.poly([(2, 10), (5, 7), (10, 5), (14, 2), (21, 2), (25, 5), (30, 7), (33, 10)], ROCK[3])
    cv.poly([(5, 7), (10, 5), (14, 2), (19, 2), (14, 6), (9, 8)], ROCK[4]).line([(14, 2), (20, 2)], ROCK[5])
    cv.rect(2, 9, 32, 2, ROCK[2]).rect(2, 9, 20, 1, ROCK[5]).rect(4, 11, 28, 1, ROCK[0])
    for c, col in enumerate(("나비소리", "두부고니", "가리비도")):
        for k, ch in enumerate(col):
            on = c == 0 or (c == 1 and k > 1)
            cv.grid(10 + c * 6, 15 + k * 6, NAMES[ch], {"d": FOXF[3] if on else ROCK[0]})
    cv.line([(27, 27), (28, 30), (26, 33)], ROCK[0])
    # 네모로 닳아 가는 모서리
    bite(cv, [(28, 5), (31, 5), (31, 8), (28, 2), (27, 14), (27, 17)])
    chip(cv, 31, 2, 3, (ROCK[1], ROCK[3], ROCK[5]))
    chip(cv, 31, 14, 3, (STEEL[1], IVORY[0], IVORY[2]))
    # 누가 놓고 간 국화
    cv.line([(8, 47), (13, 45)], LEAF[2]).line([(9, 49), (13, 46)], LEAF[1])
    for x, y in ((6, 45), (7, 48)):
        cv.rect(x, y, 3, 3, IVORY[3]).px(x + 1, y + 1, BRASS[2]).px(x + 2, y + 2, IVORY[2])
    for x in (3, 27, 30):
        cv.rect(x, 51, 3, 2, LEAF[1]).px(x, 50, LEAF[2]).px(x + 2, 51, LEAF[3])
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"gatepiece0": gatepiece(), "lostsign0": lostsign(), "savestone0": savestone()}
    return out | {f"floating{i}": floating(i) for i in range(2)} | {f"cursor{i}": cursor(i) for i in range(3)}


# ---------------------------------------------------------------- 전투 배경

def cells(seed: int, s: int, w: int = BW, h: int = BH) -> np.ndarray:
    """s픽셀 칸마다 하나씩 고른 0~1 난수"""
    x, y = mesh(w, h)
    return rng(seed).random((h // s + 1, w // s + 1))[(y // s).astype(int), (x // s).astype(int)]


def snap(a: np.ndarray, s: int) -> np.ndarray:
    """칸 가운데의 값으로 통일한다"""
    x, y = mesh(a.shape[1], a.shape[0])
    q = lambda v, n: np.minimum((v // s * s + s // 2).astype(int), n - 1)
    return a[q(y, a.shape[0]), q(x, a.shape[1])]


def paint_void(cv: Cv, m: np.ndarray) -> None:
    """뜯긴 자리. 지도의 어둠 타일과 같은 24px 격자가 비친다. 격자는 위 세 줄을 비워 그림 위로 어둠만 이어지게 한다"""
    x, y = mesh(BW, BH)
    lay(cv, x * 0, [VOID[0]], m)
    gx, gy = x % 24 == 0, (y - 8) % 24 == 0
    lay(cv, (gx & gy) * 1.0, [VOID[1], VOID[2]], m & (gx | gy) & (y > 2) & (fbm(x, y, 9, 9, 600, 1) > 0.36))


def torn_sky() -> np.ndarray:
    """하늘에서 떨어져 나간 칸. 왼쪽 하늘은 아직 온전하고 오른쪽 위로 갈수록 비어 간다"""
    x, y = mesh(BW, BH)
    s = np.where(cells(604, 24) < 0.4, 12, 6)
    xc, yc = np.where(s == 12, snap(x, 12), snap(x, 6)), np.where(s == 12, snap(y, 12), snap(y, 6))
    n = np.where(s == 12, snap(fbm(x, y, 40, 26, 603, 2), 12), snap(fbm(x, y, 40, 26, 603, 2), 6))
    pull = (xc - 262) / 230 * 0.75 + (34 - yc) / 60 * 0.6 + np.clip((15 - yc) / 12, 0, 1) + (n - 0.5) * 1.5
    m = pull + (cells(605, 6) - 0.5) * 0.36 > 0.34
    # 하늘을 가르는 금. 위에서 시작해 왼쪽 지평선으로 뻗는다
    way = [(166, -4, 7), (128, 12, 5), (137, 19, 4.6), (92, 34, 3.8), (101, 41, 3.4), (50, 58, 2.4), (57, 64, 2), (14, 80, 0.8)]
    for (x0, y0, a), (x1, y1, b) in zip(way, way[1:]):
        t = np.clip(((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
        m |= np.hypot(x - x0 - (x1 - x0) * t, (y - y0 - (y1 - y0) * t) * 1.5) < a + (b - a) * t
    # 맨 위 한 줄은 다 뜯겼고 그 아래 두 줄은 이가 빠진 듯 남았다
    m |= (y < 6) | (cells(606, 6) < np.where(y < 12, 0.62, np.where(y < 18, 0.3, 0)))
    return m & (y < 104)


def bg_sky(cv: Cv) -> None:
    """해가 막 넘어간 저녁 하늘"""
    x, y = mesh(BW, BH)
    cloud = fbm(x, y, 52, 5, 602, 3)
    t = y + (cloud - 0.5) * 24
    lev = np.interp(t, [4, 16, 30, 44, 62, 80, 94], [0, 1, 2, 3, 4, 5, 5.9])
    ramp = [NIGHT[0], NIGHT[1], VOID[2], PURPLE[1], ROSE[0], ROSE[1]]
    lev = clean(np.clip(np.floor(lev), 0, 5), 3)
    lay(cv, lev, ramp)
    # 아래에서 빛을 받은 구름 끝
    puff = clean(((cloud > 0.60) & (y > 34)).astype(float), 3) > 0
    lay(cv, lev, [NIGHT[1], NIGHT[2], PURPLE[1], ROSE[0], ROSE[1], ROSE[2]], puff & ~np.roll(puff, -1, 0) & np.roll(puff, 2, 0))
    m = torn_sky()
    paint_void(cv, m)
    r = rng(601)
    for _ in range(170):
        px, py = int(r.integers(BW)), int(r.integers(104))
        if m[py, px] or py < 26:
            c = [NIGHT[3], NIGHT[4], NIGHT[4], VOID[2], PURPLE[2], IVORY[2]][int(r.integers(6))]
            if py > 2:
                cv.px(px, py, c)
    # 뜯긴 자리의 아래 가장자리에 남은 빛
    lay(cv, lev, [NIGHT[2], NIGHT[3], PURPLE[1], PURPLE[2], ROSE[1], ROSE[2]], ~m & np.roll(m, 1, 0) & (y > 0) & (y < 100) & (cells(608, 6) < 0.7))
    for px, py in ((26, 12), (136, 8), (356, 14), (440, 22), (418, 60)):
        cv.dots([(px - 1, py), (px + 1, py), (px, py - 1), (px, py + 1)], NIGHT[4]).dots([(px - 2, py), (px + 2, py), (px, py - 2), (px, py + 2)], VOID[2]).px(px, py, "#ffffff")


# 현판 글씨 '하늘문'
HANGUL = [
    ["..b...b.", "bbbbb.b.", "......b.", ".bbb..b.", "b...b.bb", "b...b.b.", "b...b.b.", ".bbb..b.", "......b.", "......b."],
    [".b.....", ".b.....", ".bbbbb.", ".......", "bbbbbbb", ".......", ".bbbbb.", "...bbb.", ".bb....", ".bbbbb."],
    [".bbbbb.", ".b...b.", ".b...b.", ".bbbbb.", ".......", "bbbbbbb", "...b...", ".b.b...", ".b.....", ".bbbbb."],
]


def bg_gate() -> Cv:
    """거대한 하늘문. 왼쪽은 온전하고 오른쪽은 칸칸이 흩어진다"""
    w, h = 190, 100
    cv = Cv(w, h)
    x, y = mesh(w, h)
    mid = 88
    S = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
    # 기단과 계단
    cv.rect(22, 88, 132, 12, S[1]).rect(22, 88, 132, 1, S[3]).rect(26, 93, 124, 1, S[0])
    for i in range(12):
        cv.rect(30 + i * 11 + (i % 2) * 3, 89, 1, 4, S[0]).rect(26 + i * 11, 94, 1, 6, S[0])
    # 돌벽
    cv.rect(32, 44, 112, 44, S[1])
    r = rng(610)
    for j in range(7):
        for i in range(-1, 12):
            bx, by = 32 + i * 11 + (j % 2) * 5, 46 + j * 6
            a, b = max(bx, 32), min(bx + 10, 144)
            if b > a:
                cv.rect(a, by, b - a, 5, S[1 if r.random() < 0.75 else 2]).rect(a, by, b - a, 1, S[2 if r.random() < 0.7 else 3])
    # 문과 안쪽의 빛
    arch = (np.abs(x - mid) <= 25) & (y < 88) & ((y >= 66) | (np.hypot(x - mid, (y - 66)) <= 25))
    ring = (np.abs(x - mid) <= 30) & (y < 88) & ((y >= 66) | (np.hypot(x - mid, (y - 66)) <= 30))
    lay(cv, x * 0 + (np.floor(np.arctan2(y - 66, x - mid) * 7) % 2), [S[2], S[3]], ring)
    glow = np.hypot((x - mid) / 25, np.clip(64 - y, 0, 40) / 30)
    lay(cv, np.clip(np.floor(glow * 6), 0, 5), [GLOW, GLOW, ROSE[2], ROSE[1], ROSE[0], PURPLE[1]], arch)
    for side in (-1, 1):
        # 반쯤 열린 문짝
        x0, x1 = mid + side * 25, mid + side * 9
        dm = arch & ((x - x1) * side >= 0) & (y > 44 + (np.abs(x - x0)) * 0.35)
        lay(cv, (np.abs(x - x1) < 1.5) * 2.0 + ((np.abs(x - x0) % 6) < 1), [PURPLE[0], VOID[0], ROSE[2], ROSE[2]], dm)
        for sy in range(54, 88, 7):
            for k in (3, 9):
                sx = x0 - side * k
                if dm[sy, sx]:
                    cv.px(sx, sy, BRASS[1])
    # 두 겹 지붕
    def roof(yb: int, half: int, tall: int, ridge: int) -> None:
        for i in range(-half, half + 1):
            f = abs(i) / half
            low = yb - round(f**4 * 8)
            top = yb - tall + round(max(0, abs(i) - ridge) / max(1, half - ridge) * (tall - 4)) if abs(i) > ridge else yb - tall
            top = min(top - round(f**4 * 8), low - 3) if abs(i) > ridge else top
            for q in range(top, low):
                cv.px(mid + i, q, S[1] if i % 3 == 0 else S[2] if i % 3 == 1 or i > half * 0.3 else S[3])
            cv.px(mid + i, top, S[4] if i < half * 0.4 else S[3]).px(mid + i, low, S[4] if i % 3 == 1 else S[0])
        cv.rect(mid - ridge - 2, yb - tall - 3, ridge * 2 + 5, 3, S[1]).rect(mid - ridge - 2, yb - tall - 3, ridge * 2 + 5, 1, S[4])
        for s in (-1, 1):
            cv.rect(mid + s * (ridge + 2) - 1, yb - tall - 6, 3, 4, S[2]).px(mid + s * (ridge + 2) - 1, yb - tall - 6, S[4])
    def brackets(yt: int, half: int, tall: int) -> None:
        cv.rect(mid - half, yt, half * 2 + 1, tall, PURPLE[0])
        for i in range(mid - half + 1, mid + half - 2, 6):
            cv.rect(i, yt + 1, 4, 1, TEAL[1]).rect(i + 1, yt + 2, 2, tall - 3, TEAL[0]).px(i + 1, yt + tall - 2, RED[1])
        cv.rect(mid - half, yt + tall - 1, half * 2 + 1, 1, RED[0])
    brackets(38, 60, 8)
    roof(38, 82, 13, 52)
    cv.rect(mid - 42, 18, 85, 6, PURPLE[0])
    for i in range(8):
        cv.rect(mid - 40 + i * 11, 18, 2, 6, LACQ[1]).rect(mid - 36 + i * 11, 19, 5, 4, ROSE[0] if i in (1, 3, 4) else VOID[1])
    brackets(17, 46, 4)
    roof(17, 62, 9, 36)
    # 현판
    cv.rect(mid - 15, 30, 31, 16, BRASS[0]).rect(mid - 14, 31, 29, 14, VOID[0]).rect(mid - 15, 30, 31, 1, BRASS[2])
    for i, rows in enumerate(HANGUL):
        cv.grid(mid - 12 + i * 9 - (i == 2), 33, rows, {"b": BRASS[3]})
    # 오른쪽부터 지워진다. 지워진 자리에는 푸른 윤곽이 남는다
    a = alpha(cv)
    edge_ = a & ~(np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1))
    lost = cells(611, 6, w, h) < np.clip((snap(x + (h - y) * 0.25, 6) - 124) / 44, 0, 1) ** 0.8
    out = Cv(w, h)
    paint = Cv(BW, BH)
    paint_void(paint, np.ones((BH, BW), bool))
    hole = Image.fromarray(np.where((a & lost)[:, :, None], np.array(paint.im.crop((152, 6, 152 + w, 6 + h))), 0).astype(np.uint8), "RGBA")
    out.paste(hole, 0, 0)
    lay(out, (cells(614, 6, w, h) < 0.4) * 1.0, [FOXF[0], FOXF[1]], edge_ & lost & ((x + y) % 5 < 4))
    keep = Image.fromarray(np.where((a & ~lost)[:, :, None], np.array(cv.im), 0).astype(np.uint8), "RGBA")
    out.paste(keep, 0, 0)
    # 떨어져 나간 조각은 오른쪽 위로 떠오르며 작아진다
    fly = rng(612)
    for i, j in np.argwhere((lost & a)[3::6, 3::6]):
        if fly.random() < 0.6:
            sx, sy, far = j * 6, i * 6, fly.random()
            s = 5 - int(far * 3)
            ox, oy = int(sx + 4 + far * 30), int(sy - 3 - far * 20)
            if 0 <= ox < w - s and 0 <= oy < h - s:
                out.paste(cv.im.crop((sx, sy, sx + s, sy + s)), ox, oy).rect(ox, oy, s, 1, S[4])
    return out


def isle(cv: Cv, cx: int, cy: int, half: int, depth: int, seed: int) -> None:
    """떠 있는 땅덩이. 아래로 갈수록 네모 기둥이 짧아진다"""
    r = rng(seed)
    for i in range(-half, half, 3):
        f = 1 - (abs(i + 1.5) / half) ** 1.7
        ln = max(3, round((depth * f + r.uniform(-4, 4)) / 3) * 3)
        for q in range(ln):
            c = 2 if q < ln * 0.35 else 1 if q < ln * 0.7 else 0
            c = max(0, c - (i > half * 0.35))
            cv.rect(cx + i, cy + q, 3, 1, [NIGHT[1], ROCK[0], ROCK[1], ROCK[2]][c + (r.random() < 0.15)])
        cv.rect(cx + i, cy, 3, 2, LEAF[1]).rect(cx + i, cy, 3, 1, LEAF[2]).rect(cx + i, cy + 2, 3, 1 if i % 2 else 2, LEAF[0])
        if r.random() < 0.4:
            q = cy + ln + int(r.integers(3, 9))
            cv.rect(cx + i, q, 3, 3, ROCK[0]).rect(cx + i, q, 3, 1, ROCK[1])


def hut(cv: Cv, x: int, y: int, lit: bool = True) -> None:
    """y가 땅에 닿는 초가집. 창에 불이 켜져 있다"""
    cv.rect(x + 3, y - 10, 24, 10, ROCK[2]).rect(x + 3, y - 10, 8, 10, ROCK[3]).rect(x + 22, y - 10, 5, 10, ROCK[1])
    for q in (3, 12, 26):
        cv.rect(x + q, y - 10, 1, 10, DIRT[0])
    cv.rect(x + 14, y - 8, 5, 8, HAIR[0])
    if lit:
        cv.rect(x + 5, y - 7, 5, 4, BRASS[3]).rect(x + 7, y - 7, 1, 4, BRASS[0]).rect(x + 5, y - 5, 5, 1, BRASS[0])
        cv.rect(x + 21, y - 7, 4, 4, BRASS[2]).rect(x + 23, y - 7, 1, 4, BRASS[0])
    for j in range(9):
        a = round(9 * (1 - ((j + 1) / 9) ** 0.6))
        cv.rect(x + a, y - 18 + j, 30 - a * 2, 1, DIRT[2]).rect(x + a, y - 18 + j, max(2, 12 - a // 2), 1, DIRT[3]).rect(x + 22 - a // 3, y - 18 + j, 8 - a + a // 3, 1, DIRT[1])
    cv.rect(x, y - 10, 30, 1, DIRT[0]).rect(x + 8, y - 18, 10, 1, DIRT[4])
    for k in (6, 13, 20):
        cv.line([(x + k + 2, y - 17), (x + k, y - 11)], DIRT[1])


def bg_far(cv: Cv) -> None:
    """먼 산. 오른쪽 봉우리부터 칸칸이 빈다"""
    hill = Cv(BW, BH)
    peaks(hill, [(-10, 62, 0.45), (46, 74, 0.5), (104, 80, 0.45), (158, 86, 0.4), (330, 86, 0.4), (384, 78, 0.45), (436, 70, 0.5), (490, 62, 0.45)], [PURPLE[0], PURPLE[0], NIGHT[2]], 620)
    x, y = mesh(BW, BH)
    a = alpha(hill) & (y < 108)
    arr = np.array(hill.im)
    arr[~a] = 0
    cv.paste(Image.fromarray(arr, "RGBA"), 0, 0)
    gone = snap(fbm(x, y, 26, 14, 622, 2), 6) + (snap(x, 6) - 380) / 420 + (cells(621, 6) - 0.5) * 0.2 > 0.62
    paint_void(cv, a & gone)
    lay(cv, x * 0, [NIGHT[3]], a & ~gone & np.roll(a & gone, 1, 0))


def willow(cv: Cv, x: int, y: int) -> None:
    """마을에서 떨어져 나온 버드나무. y가 땅에 닿는다"""
    tube(cv, [(x - 2, y, 3), (x, y - 12, 2.4), (x - 2, y - 22, 1.8)], [HAIR[0], DIRT[0], DIRT[1], ROCK[3]], 632)
    r = rng(633)
    for i in range(-17, 18):
        top = y - 30 + round((i / 17) ** 2 * 9 + r.uniform(-1, 1))
        ln = round(10 + 9 * abs(i / 17) + r.uniform(-3, 4))
        for q in range(ln):
            c = LEAF[3] if q < 3 and i < 6 else LEAF[2] if (i % 3 and q < ln * 0.75) else LEAF[1]
            if q < 9 or i % 3 != 1:
                cv.px(x - 1 + i + (q > 8) * (i % 2), top + q, c)
    cv.rect(x + 11, y - 6, 1, 6, DIRT[1]).rect(x + 9, y - 9, 5, 4, RED[2]).px(x + 11, y - 8, BRASS[3])


def bg_isles(cv: Cv) -> None:
    """떨어져 나온 마을. 휴대폰에서는 x 122~358만 보이므로 집과 버드나무를 그 안에 둔다"""
    isle(cv, 136, 60, 21, 17, 630)
    hut(cv, 120, 60)
    isle(cv, 344, 48, 20, 18, 631)
    willow(cv, 344, 48)
    # 넓은 화면에서만 보이는 조각
    isle(cv, 62, 44, 24, 20, 637)
    hut(cv, 42, 44, False)
    cv.rect(72, 38, 5, 6, LACQ[1]).rect(72, 38, 2, 5, LACQ[2]).rect(78, 40, 4, 4, LACQ[1]).rect(73, 37, 3, 1, LACQ[3])
    isle(cv, 418, 44, 15, 14, 634)
    cv.rect(409, 37, 2, 7, DIRT[2]).rect(417, 38, 2, 6, DIRT[1]).rect(425, 37, 2, 7, DIRT[1]).rect(407, 39, 22, 1, DIRT[2]).rect(407, 41, 22, 1, DIRT[1])
    isle(cv, 456, 80, 12, 12, 635)
    isle(cv, 20, 84, 12, 10, 636)


def bg_ground(cv: Cv) -> None:
    """소실점이 하늘문에 모이는 풀밭. 가장자리로 갈수록 칸이 빠진다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    cu, cvv = 24.0, 12.0
    iu, iv = np.floor(u / cu + 0.5).astype(int), np.floor(v / cvv).astype(int)
    uc, vc = iu * cu, (iv + 0.5) * cvv
    d = 9000 / vc
    xc, yc = 240 + uc * d / 100, 52 + d
    q = np.sqrt(((xc - 240) / 200) ** 2 + ((np.minimum(yc, 200) - 176) / 74) ** 2)
    R = rng(640).random((40, 80))
    rnd = R[iv % 40, (iu + 40) % 80]
    clump = rng(641).random((20, 40))[(iv // 2) % 20, ((iu + 40) // 2) % 40]
    hole = (rnd * 0.55 + clump * 0.45) < np.clip((q - 0.72) * 1.15, 0, 0.8)
    walk = np.abs(xc - 240) < 26  # 문 앞길은 온전히 남긴다
    hole &= ~walk
    ok = (y >= 100) & ~hole
    g = fbm(u, v, 20, 4, 642, 3)
    lev = 2 + (g > 0.62).astype(float) - (g < 0.36)
    # 문틈에서 새어 나온 빛이 땅에 길게 누웠다
    beam = 1 - (np.abs(x - 240) / (15 + np.maximum(y - 100, 0) * 0.7)) ** 1.6 - np.clip((y - 100) / 72, 0, 9) + (g - 0.5) * 0.8
    void_ = (y >= 100) & hole
    # 빈칸으로 보이는 아래쪽 어둠과 이어지는 격자
    fu, fv = np.abs((u / cu + 0.5) % 1), v / cvv % 1
    tu, tv = 100 / np.maximum(y - 52, 1) / cu, 9000 / np.maximum(y - 52, 1) ** 2 / cvv
    lay(cv, x * 0, [VOID[0]], void_)
    lay(cv, x * 0, [VOID[2]], void_ & ((fu < tu) | (fv < tv)) & (y > 106))
    r = rng(646)
    for _ in range(260):
        px, py = int(r.integers(BW)), int(r.integers(108, BH))
        if void_[py, px]:
            cv.px(px, py, [NIGHT[3], NIGHT[4], PURPLE[2]][int(r.integers(3))])
    lay(cv, clean(lev, 2), DUSK_G, ok)
    # 색을 잃은 칸. 가장자리에만 둔다
    fade = (rng(644).random((40, 80))[iv % 40, (iu + 40) % 80] < np.clip((q - 0.62) * 0.8, 0, 0.4)) & ok & ~walk
    lay(cv, clean(lev, 2), FADED, fade)
    # 떨어지기 직전의 칸은 이음새가 먼저 벌어진다
    seam = ok & ((fu < tu) | (fv < tv)) & (y > 112) & (fbm(u, v, 9, 5, 647, 2) < np.clip((q - 0.35) * 0.9, 0, 0.62))
    lay(cv, x * 0, [LEAF[0]], seam)
    lay(cv, clean((beam > 0.34) + (beam > 0.68).astype(float), 3), [GRASS[2], GRASS[3], GRASS[4]], ok & (clean((beam > 0.1).astype(float), 3) > 0))
    # 풀포기와 들꽃. 가운데와 문 앞길은 비워 둔다
    yy = 106.0
    while yy < BH + 6:
        s = (yy - 60) / 45
        xx = r.uniform(-10, 0)
        while xx < BW:
            px, py = int(xx), int(yy + r.uniform(-1.6, 1.6) * s)
            if 0 <= px < BW and 104 < py < BH and ok[py, px] and not fade[py, px] and q[py, px] > 0.42 and beam[py, px] < 0 and r.random() < 0.55:
                blade(cv, px, py, max(1, round(s * r.uniform(0.6, 1.1))), (LEAF[0], LEAF[2], LEAF[3]), int(r.integers(1 << 30)))
                if py > 150 and r.random() < 0.2:
                    fx, fy = px + 1, py - round(s * 1.5)
                    cv.dots([(fx - 1, fy), (fx + 1, fy), (fx, fy - 1), (fx, fy + 1)], IVORY[2]).px(fx, fy, BRASS[2])
            xx += (7 + s * 8) * r.uniform(0.6, 1.4)
        yy += 3 + s * 4
    # 앞쪽을 향한 흙 단면. 가까울수록 두껍다
    run = np.full(BW, 99)
    n = fbm(x, y, 5, 4, 645, 2)
    for j in range(100, BH):
        run = np.where(ok[j], 0, run + 1)
        thick = 2 + (j - 100) / 140 * 13 + (n[j // 3 * 3] - 0.5) * 6
        for i in np.nonzero((run > 0) & (run <= thick))[0]:
            f = run[i] / thick[i]
            cv.px(int(i), j, LEAF[0] if run[i] <= 1 + (j > 150) else SOIL[3] if f < 0.4 and n[j, i] > 0.45 else SOIL[2] if f < 0.7 else SOIL[0])
    rimm = ok & ~np.roll(ok, 1, 0)
    lay(cv, x * 0, [LEAF[2]], rimm & (y > 104))


DUSK_G = [LEAF[0], GRASS[0], LEAF[1], GRASS[1], GRASS[2], GRASS[3]]
FADED = [NIGHT[1], NIGHT[1], STEEL[0], STEEL[0], STEEL[0]]


def bg_void() -> Cv:
    cv = Cv(BW, BH)
    bg_sky(cv)
    bg_far(cv)
    bg_isles(cv)
    cv.paste(bg_gate(), 240 - 88, 6)
    bg_ground(cv)
    return cv


# ---------------------------------------------------------------- 미리보기와 검사

def hash01(x: int, y: int) -> float:
    """FieldScene.ts의 hash와 같은 값"""
    m = 0xFFFFFFFF
    n = ((x * 374761393 + y * 668265263) & m) * 1274126177 & m
    return (n ^ (n >> 15)) / 4294967296


# 변종을 모두 쓸 때 권하는 바닥 목록. 온전한 땅을 여러 번 넣어 구멍의 비율을 낮춘다
RICH = [0, 1, 3, 4, 0, 6, 1, 10, 2, 3, 0, 1, 5, 3, 7, 0, 1, 2, 3, 0, 4, 1, 8, 3, 0, 2, 1, 6, 3, 0, 9, 1, 2, 3]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], full: bool) -> Cv:
    """FieldScene.paintMap과 같은 규칙으로 깐 20x15칸. full이면 규격 밖의 변종도 모두 쓴다"""
    plan = ["####################", "####################", "#####.....##########", "####.......####...##", "####.......###....##", "###...............##",
            "###......##.......##", "####.....##......###", "#####............###", "####............####", "###.......##.....###", "###......####....###",
            "####....######..####", "####################", "####################"]
    ch, cw = len(plan), len(plan[0])
    wall = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or plan[j][i] == "#"
    pick = lambda pre, n, i, j: f"{pre}{int(hash01(i, j) * n)}"
    cv = Cv(cw * T, ch * T)
    shade = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if wall(i, j):
                name = pick("vbase", 3, i, j) if not wall(i, j + 1) else pick("vface", 3, i, j) if not wall(i, j + 2) else pick("vtop", 6 if full else 2, i, j)
                if full and name.startswith("vtop"):
                    if not wall(i, j - 1):
                        name = pick("vedge", 3, i, j)
                    elif not wall(i - 1, j):
                        name = pick("vright", 2, i, j)
                    elif not wall(i + 1, j):
                        name = pick("vleft", 2, i, j)
            else:
                name = pick("vextra", 2, i, j) if hash01(j, i) < 0.07 else (f"vfloor{RICH[int(hash01(i, j) * len(RICH))]}" if full else pick("vfloor", 6, i, j))
                if not full:
                    if wall(i, j - 1):
                        shade.paste((24, 16, 16, 82), (i * T, j * T, i * T + T, j * T + 5))
                    if wall(i - 1, j):
                        shade.paste((24, 16, 16, 82), (i * T, j * T, i * T + 2, j * T + T))
            cv.paste(ts[name], i * T, j * T)
    cv.paste(shade, 0, 0)
    common = {n: Image.open(OUT / f"{n}.png").convert("RGBA") for n in ("heroes_field", "mobs")}
    things: list[tuple[Image.Image, int, int]] = [(ps[n].im, i * T + 12, j * T + 22) for n, i, j in [
        ("gatepiece0", 8, 2), ("savestone0", 15, 4), ("lostsign0", 5, 9), ("cursor0", 11, 5), ("cursor1", 4, 6), ("cursor2", 14, 10),
        ("floating0", 12, 2), ("floating1", 1, 8), ("floating0", 18, 11), ("floating1", 11, 13)]]
    for k, (i, j) in enumerate([(8, 7), (7, 7), (7, 8), (6, 8)]):
        things.append((common["heroes_field"].crop((0, k * 144, 48, k * 144 + 48)), i * T + 12, j * T + 24))
    things.append((common["mobs"].crop((0, 48 * 5, 48, 48 * 6)), 14 * T + 12, 8 * T + 24))
    for im, px, py in sorted(things, key=lambda q: q[2]):
        cv.paste(im, px - im.width // 2, py - im.height)
    return cv


def fight(bg: Cv) -> Cv:
    """BattleScene의 자리에 네 직업과 몹을 세운다"""
    cv = bg.copy()
    hero = Image.open(OUT / "heroes_battle.png").convert("RGBA")
    mob = Image.open(OUT / "mobs.png").convert("RGBA")
    put = [(hero.crop((0, r * 64, 64, r * 64 + 64)), x, y + 3) for r, x, y in ((0, 202, 140), (1, 194, 222), (2, 136, 128), (3, 128, 214))]
    put += [(mob.crop((0, r * 48, 48, r * 48 + 48)), x, y + 3) for r, x, y in ((5, 278, 140), (2, 286, 222), (6, 342, 150), (3, 350, 214))]
    for im, x, y in sorted(put, key=lambda q: q[2]):
        cv.paste(im, x - im.width // 2, y - im.height)
    return cv


def main() -> None:
    ts, ps, bg = tiles(), props(), bg_void()
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if (bg.w, bg.h) != (BW, BH) or not alpha(bg).all():
        raise ValueError("bg_void: 빈 픽셀 또는 크기 오류")
    flat_top(bg, "bg_void")
    tim, tpos = atlas(ts, width=199)
    pim, ppos = atlas(ps, width=256)
    for im, n in ((tim, "tiles_void"), (pim, "props_void"), (bg.im, "bg_void")):
        check(im, n)
    save(tim, "tiles_void.png", tpos)
    save(pim, "props_void.png", ppos)
    save(bg.im, "bg_void.png")
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 6, bg="#ffffff")
        preview(pim, out / "props.png", 6)
        preview(pim, out / "props_dark.png", 6, bg=VOID[0])
        preview(bg.im, out / "bg.png", 3)
        preview(bg.im.crop((130, 0, 350, 130)), out / "gate.png", 6)
        preview(fight(bg).im, out / "fight.png", 3)
        preview(demo(ts, ps, False).im, out / "map_base.png", 3)
        preview(demo(ts, ps, True).im, out / "map_full.png", 3)


if __name__ == "__main__":
    main()
