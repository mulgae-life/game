"""개미 둑(anthill)의 타일, 소품, 전투 배경을 그린다. 붉은 흙을 빚어 올린 땅속 개미 도시.

실행: python3 tools/art/place_anthill.py [미리보기 폴더]
- 출력: public/assets/의 tiles_anthill·props_anthill(png, json)과 bg_anthill.png
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pix import INK, PAL, Cv, atlas, preview, save
from region_goblin import cell, shade_oval
from region_lake import path_dist, smooth
from world import (BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, glow_at, ground_uv, ink, lay, lumps, mesh,
                   paste_in, rng, rock_field, spots, tube, worley)

LACQ, SKIN, DIRT, HAIR = PAL["lacquer"], PAL["skin"], PAL["dirt"], PAL["hair"]
FOX, FIRE, BRASS, PAPER, IVORY = PAL["fox"], PAL["fire"], PAL["brass"], PAL["paper"], PAL["ivory"]
LEAF, TEAL, PURPLE, RED, BLUE = PAL["leaf"], PAL["teal"], PAL["purple"], PAL["red"], PAL["blue"]
ROSE, GRASS = PAL["rose"], PAL["grass"]
WHITE = PAL["mono"][2]

# 붉은 흙. 어두운 색에서 밝은 색 순서
CLAY = [INK, LACQ[0], LACQ[1], LACQ[2], SKIN[0], SKIN[1]]
STRAW = [DIRT[1], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
RICE = [PAPER[0], PAPER[2], PAPER[3], IVORY[3], WHITE]
EGG = [PAPER[0], PAPER[2], PAPER[3], IVORY[3], WHITE]
BARK = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
LIGHT = [LACQ[2], LACQ[3], FOX[1], FOX[2], FIRE[3], FIRE[4]]
SEAM = 104


def daub(tone, edge, dx, dy, spread: float = 0.9, slope: float = 1.3, joint: float = 1.1) -> np.ndarray:
    """손으로 눌러 붙인 흙덩이. 돌처럼 갈라지지 않고 이음새만 한 단계 파인다"""
    lev = 2.9 + (tone - 0.5) * spread - (dx * 0.7 + dy * 1.5) * slope
    return lev - (edge < 0.10) * joint


def ball(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: list[str], bias: float = 0.0) -> np.ndarray:
    """왼쪽 위에서 빛을 받는 둥근 덩이"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    m = np.hypot(nx, ny) < 0.999
    lev = (0.56 - nx * 0.34 - ny * 0.42 + bias) * len(ramp)
    lay(cv, np.clip(np.floor(lev), 0, len(ramp) - 1), ramp, m)
    return m


def over(cv: Cv, one: Cv, edge: str = INK) -> None:
    """앞에 놓이는 것. 뒤와 겹치는 자리에만 테두리를 넣는다"""
    lay(cv, np.zeros((cv.h, cv.w)), [edge], alpha(one.copy().outline()) & alpha(cv))
    cv.paste(one, 0, 0)


def arch(w: int, h: int, cx: float, top: float, bot: float, r: float) -> np.ndarray:
    x, y = mesh(w, h)
    return (np.abs(x - cx) <= r) & (y <= bot) & ((y >= top + r) | (np.hypot(x - cx, y - top - r) <= r + 0.2))


# ---------------------------------------------------------------- 타일

def scatter(seed: int, n: int, gap: float) -> list[tuple[int, int]]:
    """이웃 칸까지 셈해 고르게 흩은 자리. 칸의 끝만 비거나 몰려 세로줄이 서는 것을 막는다"""
    r, out = rng(seed), []
    wrap = lambda d: (d + T // 2) % T - T // 2
    for _ in range(600):
        p = (int(r.integers(0, T)), int(r.integers(0, T)))
        if all(math.hypot(wrap(p[0] - q[0]), wrap(p[1] - q[1])) >= gap for q in out):
            out.append(p)
        if len(out) == n:
            break
    return out


def floor(var: int, plain: bool = False) -> Cv:
    """수없이 오가며 다져진 흙바닥. 밝기가 비슷한 두 흙빛만 섞어 그 위의 몹이 돋보이게 한다"""
    cv = Cv(T, T)
    lay(cv, np.zeros((T, T)), [SKIN[0]])
    r = rng(3100, var)

    def run(x: int, y: int, w: int, c: str) -> None:
        for i in range(w):
            cv.px((x + i) % T, y % T, c)

    # 발에 쓸린 자국. 칸의 끝에 걸린 것은 반대쪽 끝에서 이어진다
    for x, y in scatter(3130 + var, 5, 8.8):
        ln, s = int(r.integers(5, 10)), int(r.integers(-1, 2))
        # 끝에 한두 픽셀만 넘어가면 이웃 칸에서 티끌로 보인다
        x += max(0, 3 - (T - x)) if x + ln > T else 0
        ln -= x + ln - T if 0 < x + ln - T < 3 else 0
        run(x + 2 + s, y, ln - 3, FOX[0])
        run(x, y + 1, ln, FOX[0])
        if r.random() < 0.5:
            run(x + 1 - s, y + 2, ln - 3, FOX[0])
    for k, (x, y) in enumerate(scatter(3120 + var, 3, 9)):
        if k == 0 and not plain:
            # 굴리다 흘린 흙 알갱이
            run(x, y, 2, SKIN[1])
            run(x + 1, y + 1, 2, LACQ[1])
        else:
            run(x, y, 2 + k, DIRT[1])
    return cv


def extra(var: int) -> Cv:
    cv = floor(var * 3 + 1, plain=True)
    if var == 0:
        for i, (x, y) in enumerate([(5, 8), (9, 6), (13, 9), (8, 12), (12, 14), (17, 12), (16, 6), (5, 16), (18, 17), (10, 18)]):
            if i % 3 == 0:
                cv.line([(x, y + 1), (x + 1, y)], PAPER[3]).px(x + 2, y, WHITE).line([(x, y + 2), (x + 2, y + 1)], LACQ[1])
            elif i % 3 == 1:
                cv.rect(x, y, 3, 1, IVORY[3]).px(x, y, PAPER[2]).rect(x, y + 1, 3, 1, LACQ[1])
            else:
                cv.rect(x, y, 1, 2, IVORY[3]).px(x + 1, y + 1, PAPER[2]).px(x, y + 2, LACQ[1]).px(x + 1, y + 2, LACQ[1])
        return cv
    # 둥글게 잘라 낸 잎 조각
    a = [".mll.", "mmvll", "mvmm.", "dvd..", ".k..."]
    b = ["..lll", ".lvm.", "mmvm.", ".ddmm", "..kk."]
    for x, y, g in ((3, 5, a), (13, 3, b), (9, 11, b), (16, 14, a), (4, 16, b)):
        cv.grid(x + 1, y + 1, g, dict.fromkeys("lmvdk", LACQ[1]))
        cv.grid(x, y, g, {"l": LEAF[4], "m": LEAF[3], "v": LEAF[4], "d": LEAF[2], "k": LEAF[2]})
    return cv


def wall_top(var: int) -> Cv:
    cv = Cv(T, T)
    tone, edge, dx, dy = rock_field(T, T, 8, 6, 3201, var, (0,))
    return lay(cv, clean(np.clip(np.floor(daub(tone, edge, dx, dy, 1.2) - 0.9), 0, 4), 1), [INK, INK, HAIR[0], HAIR[0], LACQ[0]])


def rootlet(cv: Cv, x: int, y: int, ln: int, sway: float, thick: int = 1) -> None:
    """흙에서 비어져 나와 늘어진 잔뿌리"""
    for j in range(ln):
        o = x + round(math.sin(j * 0.33 + sway) * 1.3 * min(1, j / 5))
        w = thick if j < ln * 0.55 else 1
        cv.rect(o, y + j, w, 1, DIRT[3] if j < ln * 0.6 else DIRT[2]).px(o + w, y + j, LACQ[0] if j < ln * 0.8 else LACQ[1])


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸(24x48)을 한 번에 그려 위아래 칸으로 나눈다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    tone, edge, dx, dy = rock_field(T, h, 12, 8, 3210, var, (3,))
    lev = daub(tone, edge, dx, dy) + np.interp(y, [0, 6, 24, 40, 48], [0.7, 0.5, 0.1, -0.6, -1.3])
    if var == 1:
        lev = lev + np.clip(1 - np.hypot(x - 11, (y - 15) * 0.8) / 15, 0, 1) * 1.0
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), CLAY)
    r = rng(3220, var)
    # 흙에 섞어 넣은 지푸라기
    for sx, sy in spots(3230 + var, 3, 3, T - 5, 7):
        cv.line([(sx, sy + 8), (sx + 2, sy + 7)], SKIN[1] if var != 1 else SKIN[0])
    # 윗입술: 손으로 말아 붙인 흙 테. 양 끝 높이를 고정해 이웃 칸과 이어진다
    lip = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), [3] + [int(v) for v in r.integers(2, 6, 5)] + [3])).astype(int)
    for i in range(T):
        t = int(lip[i])
        cv.rect(i, 0, 1, t, SKIN[0]).px(i, 0, LACQ[1]).px(i, 1, SKIN[1] if (i + var) % 8 < 6 else SKIN[0])
        cv.px(i, t, LACQ[1]).px(i, t + 1, LACQ[0])
    if var == 1:
        door(cv, 8, 6, 20, 4)
        window(cv, 18, 11, 2)
    for sx, ln, sw, th in ([(5, 15, 0.4, 2), (8, 9, 1.7, 1), (18, 11, 2.6, 1)], [(20, 6, 0.6, 1)], [(14, 19, 2.2, 2), (17, 12, 0.2, 1), (4, 7, 1.0, 1)])[var]:
        rootlet(cv, sx, 1, ln, sw, th)
    # 발치: 파내다 떨어진 흙 알갱이
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), [44] + [int(v) for v in r.integers(42, 47, 5)] + [44])).astype(int)
    for i in range(T):
        for j in range(int(bot[i]), h):
            cv.px(i, j, LACQ[0] if j - bot[i] < 2 else LACQ[1])
    for bx, by, big in ((int(r.integers(1, 5)), 43, 1), (int(r.integers(8, 11)), 44, 0), (int(r.integers(14, 19)), 42, 1)):
        if big:
            cv.grid(bx, by, [".ll.", "lmmd", "mmdd", ".kk."], {"l": SKIN[1], "m": SKIN[0], "d": LACQ[2], "k": LACQ[0]})
        else:
            cv.grid(bx, by, ["lm", "md"], {"l": SKIN[1], "m": SKIN[0], "d": LACQ[1]})
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def door(cv: Cv, cx: int, top: int, bot: int, r: int) -> None:
    """불이 새는 작은 아치 문. 둘레에 흙 테를 두르고 문턱을 냈다"""
    x, y = mesh(cv.w, cv.h)
    ring = arch(cv.w, cv.h, cx, top - 2, bot, r + 2)
    hole = arch(cv.w, cv.h, cx, top, bot, r)
    lay(cv, x * 0, [LACQ[0]], arch(cv.w, cv.h, cx + 1, top - 2, bot + 1, r + 2))
    lay(cv, np.where((x - cx) + (y - top - r) < -1, 1, 0), [SKIN[0], SKIN[1]], ring)
    lay(cv, x * 0, [LACQ[0]], hole)
    inner = arch(cv.w, cv.h, cx, top + 1, bot, r - 1)
    lay(cv, np.clip(np.floor((y - top) / (bot - top) * 4.2 + 0.4), 0, 4), LIGHT, inner)
    cv.rect(cx - r - 2, bot + 1, r * 2 + 6, 1, SKIN[2]).rect(cx - r - 1, bot + 2, r * 2 + 5, 1, LACQ[2]).rect(cx - r, bot + 3, r * 2 + 4, 1, LACQ[0])


def window(cv: Cv, cx: int, cy: int, r: int) -> None:
    cv.oval(cx - r - 1, cy - r - 1, r * 2 + 4, r * 2 + 4, LACQ[0]).oval(cx - r - 1, cy - r - 1, r * 2 + 3, r * 2 + 3, SKIN[1])
    cv.oval(cx - r, cy - r, r * 2 + 1, r * 2 + 1, FOX[2]).rect(cx - r + 1, cy, r * 2 - 1, r, FIRE[3])
    cv.rect(cx, cy - r, 1, r * 2 + 1, LACQ[1]).rect(cx - r, cy, r * 2 + 1, 1, LACQ[1])


def tiles() -> dict[str, Cv]:
    out = {f"anthill_top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"anthill_face{i}"], out[f"anthill_base{i}"] = wall_column(i)
    return out | {f"anthill_floor{i}": floor(i) for i in range(6)} | {f"anthill_extra{i}": extra(i) for i in range(2)}


# ---------------------------------------------------------------- 소품

def heap(cv: Cv, cx: float, bot: float, rx: float, ry: float, seed: int) -> None:
    """쌀알 더미. 낟알이 하나하나 보이게 짧은 획을 얹는다"""
    x, y = mesh(cv.w, cv.h)
    nx = (x - cx) / rx
    top = bot - ry * np.clip(1 - np.abs(nx) ** 1.7, 0, 1)
    m = (np.abs(nx) < 1) & (y >= top) & (y <= bot)
    lev = 3.0 - nx * 1.0 - (y - top) / ry * 1.3
    lay(cv, np.clip(np.floor(lev), 0, 3), RICE, m)
    r = rng(seed)
    for _ in range(int(rx * ry * 0.5)):
        gx, gy = int(r.uniform(cx - rx, cx + rx)), int(r.uniform(bot - ry, bot))
        if 1 < gx < cv.w - 3 and m[gy, gx] and m[gy, gx + 1]:
            lit = lev[gy, gx] > 2
            cv.px(gx, gy, WHITE if lit else IVORY[3]).px(gx + 1, gy, IVORY[3] if lit else PAPER[3])
            if gy + 1 < cv.h and m[gy + 1, gx]:
                cv.px(gx, gy + 1, PAPER[1])


def sack(cv: Cv, x0: int, y0: int, w: int, h: int) -> None:
    """짚으로 짠 쌀가마"""
    x, y = mesh(cv.w, cv.h)
    u, v = (x - x0) / (w - 1), (y - y0) / (h - 1)
    half = 0.5 - 0.10 * np.abs(v - 0.55) ** 2 * 4 - np.clip(0.12 - v, 0, 1) * 1.2 - np.clip(v - 0.92, 0, 1) * 1.5
    m = (np.abs(u - 0.5) <= half) & (v >= 0) & (v <= 1)
    row = (y - y0).astype(int)
    weave = ((x.astype(int) + row % 2 * 2) % 4 == 0)
    lev = 3.7 - u * 2.4 - (row % 3 == 2) * 1.0 - weave * 0.6 - (v > 0.85) * 0.8
    lay(cv, np.clip(np.floor(lev), 0, 4), STRAW, m)
    for f in (0.28, 0.72):
        rx = x0 + round((w - 1) * f)
        for j in range(y0 + 1, y0 + h - 1):
            cv.px(rx, j, PAPER[3] if j % 3 else PAPER[1]).px(rx + 1, j, DIRT[1])


def grain_prop() -> Cv:
    cv = Cv(36, 32)
    sack(cv, 2, 3, 19, 27)
    # 벌어진 가마 아가리와 넘치는 쌀
    cv.poly([(5, 4), (16, 3), (19, 7), (16, 10), (6, 10), (3, 7)], DIRT[1]).poly([(6, 5), (15, 4), (17, 7), (6, 8)], PAPER[2])
    cv.oval(6, 2, 11, 7, PAPER[3]).oval(6, 2, 10, 6, IVORY[3]).rect(8, 3, 4, 1, WHITE).dots([(7, 5), (10, 5), (13, 4)], WHITE).dots([(11, 6), (14, 6), (8, 7)], PAPER[1])
    pile = Cv(36, 32)
    heap(pile, 21, 30, 13, 13, 3301)
    over(cv, pile)
    # 쌀을 되는 나무 되. 고봉으로 담았다
    box = Cv(36, 32)
    ball(box, 28.5, 20, 5, 4, RICE, 0.1)
    box.rect(23, 21, 11, 9, DIRT[3]).rect(23, 21, 11, 1, DIRT[5]).rect(23, 22, 1, 8, DIRT[4]).rect(32, 22, 2, 8, DIRT[2]).rect(23, 29, 11, 1, DIRT[1])
    box.rect(24, 25, 8, 1, DIRT[2]).rect(27, 23, 3, 1, DIRT[1]).dots([(24, 23), (24, 27), (31, 23), (31, 27)], DIRT[1])
    over(cv, box)
    return ink(cv)


LAMPS = [
    # 갓의 어두운 색부터, 주름, 대
    ([LACQ[2], LACQ[3], FOX[1], FOX[2], FOX[3]], [FOX[1], FOX[2], FIRE[3]], [DIRT[2], PAPER[1], PAPER[2]]),
    ([LACQ[3], FOX[2], FIRE[3], FOX[3], FIRE[4]], [FIRE[3], FIRE[4], WHITE], [PAPER[1], PAPER[3], FIRE[4]]),
]


def toadstool(cv: Cv, cx: float, top: float, rx: float, ry: float, bot: int, stem: float, kind: int) -> None:
    """빛나는 버섯 하나. 갓 아래 주름이 가장 밝다"""
    cap, gill, stalk = LAMPS[kind]
    x, y = mesh(cv.w, cv.h)
    cy = top + ry
    one = Cv(cv.w, cv.h)
    sway = np.sin((y - cy) / max(1, bot - cy) * 2.6) * 0.9
    m = (np.abs(x - cx - sway) <= stem + np.clip((y - bot + 4) / 4, 0, 1) * 0.9) & (y > cy) & (y <= bot)
    lay(one, np.clip(np.floor(1.6 - (x - cx - sway) / stem + (y < cy + 5) * 0.8), 0, 2), stalk, m)
    under = (np.hypot((x - cx) / (rx * 0.92), (y - cy) / (ry * 0.42)) <= 1) & (y >= cy)
    lay(one, np.where((x - round(cx)) % 2 == 0, 1 + (np.abs(x - cx) < rx * 0.5), 0), gill, under)
    dome = (np.hypot((x - cx) / rx, (y - cy) / ry) <= 1) & (y <= cy)
    lev = 2.7 - (x - cx) / rx * 1.5 - (y - cy + ry * 0.55) / ry * 1.6
    lay(one, np.clip(np.floor(lev), 0, 4), cap, dome)
    lay(one, x * 0, [cap[1]], dome & (y > cy - 1))
    if rx > 4:
        for px, py in ((-0.45, 0.52), (0.1, 0.30), (0.55, 0.62)):
            one.rect(round(cx + px * rx), round(top + py * ry), 2, 1, WHITE if kind else FIRE[4])
    over(cv, one)


def lamp(kind: int) -> Cv:
    cv = Cv(20, 28)
    toadstool(cv, 4.5, 12, 3.4, 3.4, 23, 0.9, kind)
    toadstool(cv, 10.5, 1.4, 7.6, 7.4, 23, 1.7, kind)
    toadstool(cv, 15.5, 14.5, 3.2, 3, 23, 0.9, kind)
    # 흙을 빚은 받침 접시
    pot = Cv(20, 28)
    x, y = mesh(20, 28)
    m = (y >= 21) & (y <= 26) & (np.abs(x - 9.5) <= 8.4 - np.clip(y - 22, 0, 9) * 0.8)
    lay(pot, np.clip(np.floor(3.4 - (x - 2) / 16 * 2.6 - (y - 21) * 0.15), 0, 4), CLAY[1:], m)
    lay(pot, x * 0, [SKIN[2 if kind else 1]], m & (y == 21) & (x < 14))
    over(cv, pot)
    return ink(cv)


def clay() -> Cv:
    """손으로 말아 올린 흙기둥. 마디마다 눌러 붙인 자국이 남았고 속에 작은 방이 있다"""
    cv = Cv(28, 56)
    x, y = mesh(28, 56)
    r = rng(3330)
    ks = np.array([1, 5, 9, 14, 20, 27, 34, 40, 45, 50, 55])
    half = np.interp(y, ks, [7.5, 11, 10, 7.2, 6.4, 6.8, 7.4, 8.2, 9.8, 11.8, 12.4])
    coil = 4.6
    k = np.floor((y + 1 + np.sin(x * 0.35) * 0.9) / coil)
    f = (y + 1 + np.sin(x * 0.35) * 0.9) / coil - k
    push = (r.random(20)[k.astype(int)] - 0.5) * 1.6
    half = half - np.abs(f - 0.5) ** 2 * 3.4 + 0.4
    s = (x - 13.5 - push) / half
    m = (np.abs(s) <= 1) & (y >= 1) & (y <= 54)
    lev = 3.5 - s * 1.5 - (f - 0.35) * 1.9 + (fbm(x, y, 3, 2.5, 3331, 1) - 0.5) * 0.8
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), CLAY, m)
    # 엄지로 누른 자국
    for px, py in ((8, 6), (12, 7), (16, 7), (20, 6), (6, 50), (11, 51), (17, 51)):
        cv.rect(px, py, 2, 2, LACQ[1]).px(px, py + 2, SKIN[1]).px(px + 1, py + 2, SKIN[1])
    # 속의 작은 방 둘. 하나에만 불이 켜졌다
    door(cv, 13, 20, 29, 3)
    hole = Cv(28, 56)
    hole.oval(14, 38, 6, 6, SKIN[1]).oval(15, 39, 5, 5, INK)
    cv.paste(hole, 0, 0)
    # 둘레를 도는 디딤돌과 발치의 흙 알갱이
    for px, py in ((8, 33), (10, 37), (8, 41)):
        cv.rect(px, py, 4, 1, SKIN[2]).rect(px, py + 1, 4, 1, LACQ[0])
    for px, py in ((2, 52), (22, 51), (24, 53)):
        cv.grid(px, py, ["lm", "md"], {"l": SKIN[2], "m": SKIN[0], "d": LACQ[1]})
    return ink(cv)


def nursery() -> Cv:
    """알을 재우는 바구니. 여왕의 알 바구니와 같은 짚으로 짰다"""
    cv = Cv(32, 24)
    x, y = mesh(32, 24)
    shell = [PAPER[1], PAPER[2], PAPER[3], IVORY[3], WHITE]
    for cx, cy, rx, ry in ((9, 8.5, 4.8, 6), (23, 8.5, 4.8, 6), (16, 7, 5.2, 6), (5.8, 13, 3.8, 5), (26.2, 13, 3.8, 5), (11.4, 13, 5, 6), (20.6, 13, 5, 6)):
        one = Cv(32, 24)
        ball(one, cx, cy, rx, ry, shell, -0.10)
        over(cv, one, DIRT[0])
    # 잠든 얼굴 둘
    for fx in (9, 18):
        cv.dots([(fx, 11), (fx + 1, 12), (fx + 2, 11)], INK).dots([(fx + 4, 11), (fx + 5, 12)], INK).dots([(fx - 1, 13), (fx + 5, 13)], ROSE[2]).px(fx + 3, 13, RED[1])
    # 몸통: 대오리를 어긋나게 엮은 자리
    bowl = Cv(32, 24)
    m = (y >= 15) & (y <= 22) & (np.abs(x - 15.5) <= 13.4 - np.clip(y - 16, 0, 9) * 0.75)
    lev = 3.6 - (x - 3) / 26 * 2.2 - (((x.astype(int) // 2 + y.astype(int) // 2) % 2) == 0) * 1.1
    lay(bowl, np.clip(np.floor(lev), 0, 4), STRAW, m)
    bowl.rect(2, 15, 28, 2, PAPER[2]).rect(2, 15, 20, 1, PAPER[3]).rect(3, 17, 26, 1, DIRT[1])
    bowl.dots([(i, 16) for i in range(3, 29, 3)], PAPER[0])
    over(cv, bowl)
    # 테에 걸친 색동 이불
    quilt = Cv(32, 24)
    for i, c in enumerate((TEAL[2], RED[2], IVORY[3], BLUE[3], BRASS[2])):
        quilt.rect(17 + i * 2, 14, 2, 6 - (i in (0, 4)), c)
    over(cv, quilt, DIRT[0])
    return ink(cv)


def cut_leaf(cv: Cv, x: float, y: float, rx: float, ry: float, rot: float, k: int) -> None:
    """반달로 베어 온 잎 한 장. 잎맥과 둥글게 잘린 자리"""
    gx, gy = mesh(cv.w, cv.h)
    c, s = math.cos(rot), math.sin(rot)
    u, v = ((gx - x) * c + (gy - y) * s) / rx, (-(gx - x) * s + (gy - y) * c) / ry
    m = (np.abs(v) <= np.clip(1 - np.abs(u) ** 2.4, 0, 1)) & (np.hypot((u - 0.75) * rx, (v + 0.9) * ry) > rx * 0.42)
    one = Cv(cv.w, cv.h)
    tone = [LEAF[2], LEAF[3], LEAF[4]] if k % 3 else [GRASS[3], GRASS[5], LEAF[4]]
    lay(one, np.clip(np.floor(1.5 - v * 0.9 - u * 0.4), 0, 2), tone, m)
    lay(one, gx * 0, [LEAF[1] if k % 3 else GRASS[2]], m & (np.abs(v * ry) < 0.5))
    over(cv, one, LEAF[0])


def cup(cv: Cv, cx: float, top: float, rx: float, ry: float, bot: int) -> None:
    """잎더미에서 자란 흰 버섯"""
    one = Cv(cv.w, cv.h)
    x, y = mesh(cv.w, cv.h)
    cy = top + ry
    lay(one, (x > cx).astype(float), [IVORY[3], PAPER[2]], (np.abs(x - cx) <= max(1, rx * 0.34)) & (y > cy) & (y <= bot))
    dome = (np.hypot((x - cx) / rx, (y - cy) / ry) <= 1) & (y <= cy + 0.6)
    lay(one, np.clip(np.floor(3.3 - (x - cx) / rx * 1.2 - (y - top) / ry * 1.1), 0, 4), [PAPER[0], PAPER[2], PAPER[3], IVORY[3], WHITE], dome)
    over(cv, one, LEAF[0])


def leafpile() -> Cv:
    cv = Cv(36, 28)
    x, y = mesh(36, 28)
    lay(cv, x * 0, [LEAF[1]], (np.hypot((x - 17.5) / 14.5, (y - 25) / 13) < 1) & (y < 26))
    for k, (cx, cy, rx, ry, rot) in enumerate(((13, 13, 7, 4, -0.5), (23, 13, 7, 4, 0.5), (18, 15, 7, 4, 0.1), (7, 18, 6.5, 4, -0.7), (28.5, 18, 6.5, 4, 0.7),
                                               (14, 19, 7, 4, 0.3), (23, 20, 7, 4, -0.3), (7, 23, 6.4, 3.4, 0.2), (28.5, 23, 6.4, 3.4, -0.2), (18, 24, 7.5, 3.2, 0.0))):
        cut_leaf(cv, cx, cy, rx, ry, rot, k)
    for cx, top, rx, ry, bot in ((9, 8, 4, 3.4, 16), (27, 7.5, 4, 3.4, 16), (17.5, 1.6, 6, 5, 14), (13, 15.5, 2.8, 2.4, 22), (24, 15.5, 3, 2.6, 22)):
        cup(cv, cx, top, rx, ry, bot)
    return ink(cv)


def root() -> Cv:
    """천장 흙덩이째 늘어진 뿌리. 굵은 둘은 바닥에 닿아 말리고 나머지는 허공에서 끝나 그루터기와 구별된다"""
    cv = Cv(28, 40)
    pale = [DIRT[0], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
    for k, pts in enumerate((
        [(4.6, 6, 1.8), (3.4, 14, 1.5), (5.6, 22, 1.2), (4.2, 30, 0.7)],
        [(24, 8.5, 1.2), (24.8, 13, 1.0), (24.2, 18, 0.6)],
        [(21, 6, 1.9), (22.8, 13, 1.6), (20.4, 20, 1.2), (22.4, 27, 0.7)],
        [(9.5, 6, 2.2), (9, 13, 1.9), (15, 20, 1.6), (17.8, 27, 1.4), (14, 33, 1.2), (8, 37.4, 1.0), (3.6, 37.6, 0.7)],
        [(15, 6, 3.4), (17.2, 14, 2.9), (12.6, 22, 2.4), (13.8, 30, 2.0), (12.6, 34.6, 1.6), (16, 37, 1.3), (21, 36.8, 1.1), (24, 34.6, 0.9), (22, 32.6, 0.6)],
    )):
        one = Cv(28, 40)
        tube(one, pts, pale, 3360 + k, 0.7)
        over(cv, one)
    # 곁에서 돋은 실뿌리
    for x0, y0, ln, d in ((10, 24, 7, -1), (19, 17, 5, 1), (7, 14, 6, -1), (16, 28, 5, 1)):
        for j in range(ln):
            cv.px(x0 + d * round(j * 0.4), y0 + j, DIRT[4] if j < ln - 2 else DIRT[3])
    # 뿌리가 움켜쥔 천장 흙. 위는 평평하게 떨어졌고 아래는 삐죽빼죽하다
    x, y = mesh(28, 40)
    n = fbm(x, y, 2.6, 2.6, 3365, 2)
    edge = fbm(x, y * 0, 2.2, 9, 3366, 1)
    clod = Cv(28, 40)
    s = np.abs(x - 13.5) / 12.6
    m = (s < 1) & (y >= 1 + np.abs((x - 10) / 15) ** 2 * 4.5 + edge * 2.2) & (y < 10.5 - s**2 * 3.0 + (edge - 0.5) * 8)
    lay(clod, clean(np.clip(np.floor(3.6 - (x - 13) / 13 * 1.0 - (y - 3) * 0.24 + (n - 0.5) * 2.6), 0, 4), 1), CLAY[1:], m)
    lay(clod, x * 0, [SKIN[1]], m & ~np.roll(m, 1, 0) & (x < 20))
    over(cv, clod)
    return ink(cv)


# 여물어 고개 숙인 벼 이삭
EAR = [
    "......yY.o...",
    "....yYoyYoyY.",
    "...yYoyYoyYo.",
    "..yYoyYo.oyY.",
    "..yo.oo..yYo.",
    "..s......oyY.",
    "..s.......y..",
    ".s........o..",
    ".s...........",
    ".s...........",
    "s............",
    "s............",
]


SEAT = (76, 68)


def seat() -> Cv:
    """여왕의 자리. 부채꼴로 빚은 흙 등받이, 보랏빛 보료와 옥빛 베개, 벼 이삭과 쌀알 장식"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 등받이 뒤에 꽂은 벼 이삭
    for ex, ey in ((60, 5), (49, 1)):
        one = Cv(w, h)
        one.grid(ex, ey, EAR, {"y": BRASS[3], "Y": BRASS[2], "o": BRASS[1], "s": BRASS[1]})
        cv.paste(one, 0, 0).paste(one.flip(), 0, 0)
    # 등받이: 가운데가 솟은 다섯 잎. 골마다 빛을 따로 받는다
    lobes = [(15, 30, 10.5, 15), (61, 30, 10.5, 15), (26, 24, 11, 17), (50, 24, 11, 17), (38, 19, 12, 16)]
    back = Cv(w, h)
    for k, (cx, cy, rx, ry) in enumerate(lobes):
        one = Cv(w, h)
        nx, ny = (x - cx) / rx, (y - cy) / ry
        m = ((np.hypot(nx, ny) <= 1) | ((np.abs(nx) <= 1) & (y > cy))) & (y < 50)
        d = np.where(y > cy, np.abs(nx), np.hypot(nx, ny))
        n = fbm(x, y, 4, 3, 3370 + k, 1) - 0.5
        lev = 3.5 - nx * 1.1 - np.clip(ny, -1, 0.6) * 0.7 + n * 1.0
        lev = np.where(d > 0.78, 4.7 - nx * 1.1 - ny * 0.7, np.where(d > 0.66, 1.2, lev))
        lay(one, clean(np.clip(np.floor(lev), 0, 5)), CLAY, m)
        # 테에 박은 쌀알
        for deg in range(-170, 0, 24):
            a = math.radians(deg)
            px, py = round(cx + math.cos(a) * rx * 0.88), round(cy + math.sin(a) * ry * 0.88)
            one.px(px, py, WHITE).px(px + 1, py, IVORY[3]).px(px, py + 1, PAPER[1])
        over(back, one)
    # 잎마다 낸 작은 감실. 가운데는 불이 밝고 양옆에는 알을 모셨다
    for cx, top, bot, r in ((14, 25, 34, 3), (61, 25, 34, 3)):
        hole = arch(w, h, cx, top, bot, r)
        lay(back, x * 0, [LACQ[0]], arch(w, h, cx, top - 1, bot, r + 1))
        lay(back, np.clip((y - top) / 3, 0, 3), [LACQ[1], LACQ[3], FOX[1], FOX[2]], hole)
        egg = Cv(w, h)
        ball(egg, cx, bot - 2.4, 2.6, 2.9, EGG)
        back.paste(egg, 0, 0)
        back.rect(cx - r - 1, bot + 1, r * 2 + 3, 1, SKIN[2])
    hole = arch(w, h, 38, 11, 24, 6)
    lay(back, x * 0, [LACQ[0]], arch(w, h, 38, 10, 24, 7))
    d = np.hypot(x - 38, y - 19)
    lay(back, np.clip(np.floor(5.4 - d / 2.0), 1, 5), LIGHT, hole)
    # 가운데 감실에 모신 황금 알
    gold = Cv(w, h)
    ball(gold, 38, 19.4, 3.6, 4.6, [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]])
    over(back, gold, LACQ[2])
    back.rect(31, 25, 15, 1, SKIN[2]).rect(32, 26, 14, 1, LACQ[0])
    over(cv, back)
    # 침상의 몸
    bed = Cv(w, h)
    body = (y >= 45) & (y <= 65) & (np.abs(x - 37.5) <= 33.4 + np.clip((y - 56) / 9, 0, 1) * 2)
    n = fbm(x, y, 7, 3, 3380, 2) - 0.5
    lev = 3.4 - (x - 38) / 38 * 0.9 - (y - 45) / 20 * 1.6 + n * 1.2
    lay(bed, clean(np.clip(np.floor(lev), 1, 4)), CLAY, body)
    # 앞면의 둥근 무늬: 쌀알을 이고 줄지어 가는 개미
    bed.rect(4, 54, 68, 7, SKIN[0]).rect(4, 60, 68, 1, LACQ[2])
    bed.rect(4, 52, 68, 1, SKIN[1]).rect(4, 53, 68, 1, LACQ[0]).rect(3, 62, 70, 1, LACQ[0]).rect(3, 61, 70, 1, SKIN[0])
    for k, px in enumerate(range(12, 62, 9)):
        bed.oval(px, 56, 3, 3, LACQ[0]).rect(px + 3, 57, 1, 1, LACQ[0]).oval(px + 4, 56, 4, 3, LACQ[0])
        bed.dots([(px, 59), (px + 3, 59), (px + 6, 59)], LACQ[0]).rect(px + 1, 54, 4, 2, IVORY[3]).px(px + 1, 55, PAPER[1])
    over(cv, bed)
    # 보료: 도톰한 비단 요
    mat = Cv(w, h)
    top = 41 + np.abs((x - 37.5) / 26) ** 4 * 1.5
    m = (np.abs(x - 37.5) <= 26.5) & (y >= top) & (y <= 50)
    lay(mat, np.where(y < 45, 3 - (x > 46), np.where(y < 46, 1, 2 - (x > 50))), PURPLE, m)
    lay(mat, x * 0, [PURPLE[3]], m & (y < top + 1) & (x < 52))
    mat.rect(11, 48, 54, 1, BRASS[2]).rect(12, 49, 52, 1, BRASS[1])
    for px in range(16, 62, 9):
        mat.dots([(px + 1, 46), (px, 47), (px + 2, 47)], BRASS[3])
    over(cv, mat)
    # 옥빛 베개(장침). 양 끝은 색동 마구리
    roll = Cv(w, h)
    roll.rect(24, 35, 28, 8, TEAL[1]).rect(24, 35, 28, 2, TEAL[2]).rect(25, 35, 20, 1, TEAL[3]).rect(24, 41, 28, 2, TEAL[0])
    for px in (30, 37, 44):
        roll.dots([(px, 37), (px - 1, 38), (px + 1, 38), (px, 39)], BRASS[3]).px(px, 38, RED[2])
    for px in (21, 50):
        roll.oval(px, 34, 6, 10, RED[2]).oval(px + 1, 36, 4, 6, BRASS[2]).oval(px + 2, 37, 2, 4, RED[1])
    over(cv, roll)
    # 둥글게 말아 올린 팔걸이
    for cx, flip in ((9, 1), (66, -1)):
        arm = Cv(w, h)
        m = (np.abs(x - cx) <= 7) & (y > 42) & (y <= 65)
        lay(arm, clean(np.clip(np.floor(3.6 - (x - cx) / 7 * 1.1 - (y - 42) / 23 * 1.3 + (fbm(x, y, 5, 3, 3390, 1) - 0.5)), 1, 5)), CLAY, m)
        ball(arm, cx, 41, 8, 8, CLAY[1:], 0.12)
        for i in range(170):
            a = i * 0.075 * flip + (0 if flip > 0 else math.pi)
            rad = 0.8 + i * 0.032
            arm.px(round(cx + math.cos(a) * rad), round(41 + math.sin(a) * rad), LACQ[0])
        for px, py in ((-4, 52), (0, 55), (3, 51), (-3, 59), (3, 60)):
            arm.rect(cx + px, py, 2, 1, IVORY[3]).rect(cx + px, py + 1, 2, 1, LACQ[1])
        over(cv, arm)
    # 앞 디딤단과 흩어진 쌀알
    step = Cv(w, h)
    step.rect(24, 62, 28, 5, LACQ[2]).rect(24, 62, 28, 2, SKIN[1]).rect(24, 62, 20, 1, SKIN[2]).rect(24, 66, 28, 1, LACQ[1])
    over(cv, step)
    for cx, rx in ((18, 5), (57, 6)):
        p = Cv(w, h)
        heap(p, cx, 66, rx, 5, 3395 + cx)
        over(cv, p)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"grain": grain_prop(), "lamp0": lamp(0), "lamp1": lamp(1), "clay": clay(), "nursery": nursery(), "leafpile": leafpile(), "root": root(), "seat": seat()}
    return {f"anthill_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

def relief(cv: Cv, mask: np.ndarray, ramp: list[str], seed: int, cw: float, ch: float, shade: np.ndarray | float = 0.0) -> None:
    """덩이를 눌러 붙인 큰 흙벽. 큰 덩이 위에 작은 덩이를 겹친다"""
    x, y = mesh(cv.w, cv.h)
    wx = x + (fbm(x, y, 13, 13, seed + 9, 2) - 0.5) * 9
    wy = y + (fbm(x, y, 21, 9, seed + 8, 2) - 0.5) * 9
    out = 0.0
    for k, (f, amp) in enumerate(((1.0, 0.95), (0.45, 0.22))):
        r = rng(seed, k)
        j = [(r.random((40, 40)) - 0.5) * 0.8 for _ in range(2)]
        ci, cj, f1, f2, dx, dy = worley(wx / (cw * f), wy / (ch * f), *j)
        tone = r.random((40, 40))[cj, ci] - 0.5
        out = out + amp * (tone * 0.9 - (dx * 0.7 + dy * 1.4) * 1.3) - (f2 - f1 < 0.08) * (0.8 if k == 0 else 0.0)
    lay(cv, clean(np.clip(np.floor(2.6 + out + shade), 0, len(ramp) - 1), 2), ramp, mask)


def ant(cv: Cv, x: int, y: int, c: str, load: str | None = None, left: bool = False) -> None:
    """멀리서 일하는 개미 한 마리. y는 발이 닿는 줄"""
    s = -1 if left else 1
    cv.dots([(x, y - 1), (x - s, y - 1), (x - s * 2, y - 2), (x - s * 3, y - 1), (x + s, y - 2), (x + s * 2, y - 2)], c)
    cv.dots([(x - s * 2, y - 1), (x - s * 2, y), (x, y), (x + s, y), (x + s * 3, y - 3)], c)
    if load:
        cv.rect(min(x - s, x + s), y - 4, 3, 1, load).rect(min(x, x + s), y - 5, 2, 1, load)


def ladder(cv: Cv, x: int, y0: int, y1: int, dark: bool = False) -> None:
    a, b = (DIRT[2], DIRT[0]) if dark else (DIRT[4], DIRT[1])
    for j in range(y0, y1):
        cv.px(x, j, a).px(x + 5, j, a).px(x + 1, j, b).px(x + 6, j, b)
    for j in range(y0 + 2, y1, 3):
        cv.rect(x + 1, j, 4, 1, a)


def lit_arch(cv: Cv, cx: float, top: float, bot: float, r: float, rimc: str, dim: int = 0) -> None:
    """멀리 보이는 불 켜진 창과 문"""
    x, y = mesh(BW, BH)
    lay(cv, x * 0, [LACQ[0]], arch(BW, BH, cx + 0.6, top - 1, bot + 1, r + 1))
    lay(cv, x * 0, [rimc], arch(BW, BH, cx - 0.4, top - 1, bot, r + 0.6) & ((x - cx) + (y - top - r) < 0))
    lay(cv, np.clip(np.floor((y - top) / max(1, bot - top) * 3.2 + 1.4 - dim), 0, 4), LIGHT, arch(BW, BH, cx, top, bot, r))


def spire(cv: Cv, cx: float, top: float, w: float, pw: float, seed: int, shade: float = 0.0) -> None:
    """흙을 물어다 쌓은 뾰족탑. 세로로 골이 지고 왼쪽에서 빛을 받는다"""
    x, y = mesh(BW, BH)
    t = np.clip((y - top) / (SEAM - top), 0, 1)
    lean = (fbm(x * 0 + seed % 97, y, 5, 22, seed, 1) - 0.5) * 8 * (1 - t)
    half = 2.4 + w * t**pw + (fbm(x * 0 + 9, y, 5, 5, seed + 1, 2) - 0.5) * 5 * np.clip(t * 4, 0, 1)
    s = (x - cx - lean) / half
    m = (np.abs(s) <= 1) & (y >= top) & (y <= SEAM + 1)
    arc = np.arcsin(np.clip(s, -1, 1))
    flute = fbm(arc * 9 + 40, y, 1.9, 34, seed + 2, 2) - 0.5
    lump = fbm(x, y, 7, 5, seed + 3, 2) - 0.5
    lev = 2.25 - s * 1.35 + flute * 2.6 + lump * 1.2 + shade * 0.8
    # 뒤 탑과 갈리는 그늘
    lay(cv, x * 0, [LACQ[1]], (np.abs(s) <= 1 + 1.6 / half) & (y >= top - 1) & (y <= SEAM))
    lay(cv, clean(np.clip(np.floor(lev), 0, 4), 2), [LACQ[0], LACQ[1], SKIN[0], SKIN[1], SKIN[2]], m)
    lay(cv, x * 0, [SKIN[2]], m & (np.abs(s + 0.93) < 1.0 / half) & (y < SEAM - 4))


def walkway(cv: Cv, cx: float, y0: float, half: float, sag: float, tilt: float) -> list[tuple[int, int]]:
    """탑을 휘감아 도는 길. 밝은 바닥과 그 아래 그늘. 개미를 올릴 자리를 돌려준다"""
    out = []
    for i in range(int(-half), int(half) + 1):
        u = i / half
        px, py = round(cx + i), round(y0 + sag * math.sqrt(max(0, 1 - u * u)) + tilt * u)
        cv.rect(px, py, 1, 2, SKIN[2] if u < 0.35 else SKIN[1]).rect(px, py + 2, 1, 1, LACQ[2]).rect(px, py + 3, 1, 1, LACQ[0])
        out.append((px, py))
    return out


def queen_shadow(cv: Cv, cx: int, bot: int) -> None:
    """창에 비친 여왕. 꺾인 더듬이, 장옷, 활처럼 휜 긴 배"""
    k = LACQ[0]
    cv.poly([(cx - 9, bot - 13), (cx - 3, bot - 13), (cx, bot), (cx - 12, bot)], k)
    cv.oval(cx - 10, bot - 19, 8, 7, k)
    cv.line([(cx - 8, bot - 18), (cx - 10, bot - 23), (cx - 13, bot - 21)], k).line([(cx - 5, bot - 18), (cx - 3, bot - 23), (cx, bot - 21)], k)
    pts = [(cx - 4, bot - 8), (cx + 1, bot - 12), (cx + 6, bot - 13), (cx + 10, bot - 10), (cx + 11, bot - 5), (cx + 7, bot - 1)]
    for a, b in zip(pts, pts[1:]):
        for t in np.arange(0, 1, 0.1):
            px, py = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            cv.oval(round(px) - 2, round(py) - 2, 6, 6, k)


def palace(cv: Cv) -> None:
    """한가운데 우뚝 선 여왕의 탑. 뾰족탑 여럿이 한 몸으로 엉겨 붙었다"""
    x, y = mesh(BW, BH)
    for k, (cx, top, w, pw, sh) in enumerate(((213, 27, 34, 1.0, -0.7), (270, 22, 36, 1.0, -0.7), (241, 7, 52, 0.85, 0.1), (182, 52, 26, 0.9, 0.1),
                                              (299, 50, 27, 0.9, -0.2), (205, 60, 26, 0.75, 0.35), (276, 62, 26, 0.75, 0.15))):
        spire(cv, cx, top, w, pw, 3510 + k * 11, sh)
    path = walkway(cv, 241, 32, 19, 3, -3) + walkway(cv, 241, 71, 37, 4, 2)
    # 크기와 높이가 제각각인 창
    for wx, top, tall, r, d in ((239, 15, 5, 1.4, 0), (243, 21, 6, 1.6, 0), (234, 24, 6, 1.6, 1), (247, 26, 4, 1.2, 1), (213, 38, 6, 1.6, 1), (269, 34, 6, 1.6, 1), (275, 43, 5, 1.4, 1), (208, 48, 5, 1.4, 1),
                                (182, 66, 7, 2, 0), (177, 80, 6, 1.6, 1), (187, 82, 8, 2.2, 0), (173, 92, 6, 1.6, 0), (299, 64, 7, 2, 0), (304, 78, 6, 1.6, 0), (294, 84, 8, 2.2, 1), (310, 90, 6, 1.6, 1),
                                (204, 72, 7, 2, 0), (199, 85, 9, 2.4, 0), (212, 87, 9, 2.4, 0), (277, 74, 7, 2, 0), (270, 87, 9, 2.4, 0), (283, 85, 9, 2.4, 0), (219, 78, 5, 1.4, 1), (263, 79, 5, 1.4, 1)):
        lit_arch(cv, wx, top, top + tall, r, SKIN[2], d)
    # 여왕의 방. 큰 창에 그림자가 비친다
    lit_arch(cv, 241, 39, 67, 16, SKIN[2])
    lay(cv, np.clip(np.floor(6.2 - np.hypot((x - 243) / 1.2, y - 58) / 4.2), 2, 5), LIGHT, arch(BW, BH, 241, 39, 67, 16))
    queen_shadow(cv, 241, 67)
    cv.rect(221, 68, 41, 2, SKIN[2]).rect(222, 70, 40, 1, LACQ[2]).rect(223, 71, 38, 1, LACQ[0])
    for px in range(222, 262, 4):
        cv.rect(px, 65, 1, 3, SKIN[1])
    cv.rect(221, 64, 41, 1, SKIN[2])
    # 큰 문과 디딤단
    lit_arch(cv, 241, 80, SEAM, 12, SKIN[2])
    lay(cv, np.clip(np.floor(5.8 - np.hypot(x - 241, (y - 102) * 0.9) / 5.0), 1, 5), LIGHT, arch(BW, BH, 241, 80, SEAM, 12))
    for k, sy in enumerate((SEAM - 2, SEAM, SEAM + 2)):
        cv.rect(229 - k * 3, sy, 25 + k * 6, 2, SKIN[2] if k == 0 else SKIN[1]).rect(229 - k * 3, sy + 1, 25 + k * 6, 1, LACQ[2])
    for i, load in ((6, IVORY[3]), (17, LEAF[4]), (36, IVORY[3]), (42, IVORY[3]), (54, LEAF[4]), (96, IVORY[3]), (106, LEAF[4])):
        ant(cv, path[i][0], path[i][1] - 1, LACQ[0], load, left=i % 2 == 0)


def room(cv: Cv, cx: int, cy: int, rx: int, ry: int, kind: str, seed: int) -> None:
    """벽을 파낸 방의 단면. 바닥은 평평하고 안쪽 등불에서 멀수록 어둡다"""
    x, y = mesh(BW, BH)
    wob = (fbm(x, y, 7, 7, seed, 2) - 0.5) * 0.35
    d = np.hypot((x - cx) / rx, (y - cy) / ry) + wob
    base = cy + round(ry * 0.62)
    lay(cv, x * 0, [LACQ[0]], (d < 1.16) & (y < base + 1))
    lay(cv, (x < cx + rx * 0.2).astype(float), [SKIN[0], SKIN[1]], (d < 1.16) & (y >= base) & (y < base + 2))
    m = (d < 1) & (y < base)
    lx = cx - round(rx * 0.35)
    far = np.hypot(x - lx, (y - base + 4) * 1.2) / rx
    lay(cv, clean(np.clip(np.floor(4.2 - far * 3.4), 0, 4), 1), [LACQ[1], LACQ[2], LACQ[3], FOX[1], FOX[2]], m)
    one = Cv(BW, BH)
    if kind == "grain":
        heap(one, cx + 2, base - 1, rx * 0.62, ry * 0.95, seed)
        ant(one, cx - round(rx * 0.55), base - 1, LACQ[0], IVORY[3])
    elif kind == "eggs":
        for row, n in ((0, 5), (1, 4), (2, 2)):
            for i in range(n):
                ex, ey = cx - n * 2.5 + i * 5 + 3, base - 3 - row * 4
                q = Cv(BW, BH)
                ball(q, ex, ey, 2.4, 2.9, EGG)
                over(one, q, DIRT[1])
    elif kind == "shroom":
        one.rect(cx - round(rx * 0.7), base - 3, round(rx * 1.4), 3, LEAF[2]).rect(cx - round(rx * 0.7), base - 3, round(rx * 1.4), 1, LEAF[3])
        for i, t in enumerate((-0.55, -0.28, 0.0, 0.28, 0.55)):
            px, tall = cx + round(rx * t), 4 + (i % 2) * 3
            one.rect(px, base - 3 - tall, 1, tall, PAPER[2]).rect(px - 2, base - 4 - tall, 5, 1, IVORY[3]).rect(px - 1, base - 5 - tall, 3, 1, WHITE)
    elif kind == "sleep":
        for k, by in enumerate((base - 1, base - 7)):
            one.rect(cx - round(rx * 0.5), by, round(rx * 1.1), 1, DIRT[3])
            one.rect(cx - 8, by - 2, 4, 2, IVORY[3]).oval(cx - 7, by - 4, 5, 4, LACQ[0]).rect(cx - 3, by - 3, 10, 3, (TEAL[2], RED[2])[k]).rect(cx - 3, by - 3, 10, 1, (TEAL[3], RED[3])[k])
    elif kind == "jars":
        for i, (px, r) in enumerate(((-0.45, 3), (0.0, 4), (0.45, 3))):
            ball(one, cx + rx * px, base - r - 0.5, r, r, [DIRT[0], DIRT[1], DIRT[2], DIRT[3]])
            one.rect(round(cx + rx * px) - 1, base - r * 2 - 2, 3, 1, FIRE[3] if i == 1 else DIRT[4])
    lay(cv, x * 0, [LACQ[1]], alpha(one.copy().outline()) & m)
    cv.paste(Image.fromarray(np.where((m | (y >= base - 1))[:, :, None], np.array(one.im), 0).astype(np.uint8), "RGBA"), 0, 0)


def burrow(cv: Cv, pts: list[tuple[float, float, float]]) -> None:
    """방과 방을 잇는 굴의 단면. 위는 그늘지고 아래쪽 턱에만 빛이 걸린다"""
    line = smooth(pts)
    q = path_dist(line)
    x, y = mesh(BW, BH)
    inside = q < 1
    lay(cv, x * 0, [LACQ[0]], q < 1.4)
    lay(cv, x * 0, [SKIN[0]], ~inside & np.roll(inside, 1, 0))
    lay(cv, x * 0, [LACQ[2]], inside)
    lay(cv, x * 0, [LACQ[1]], inside & ~np.roll(inside, 3, 0))
    lay(cv, x * 0, [LACQ[3]], inside & ~np.roll(inside, -2, 0))
    px, py, r = line[len(line) // 2]
    ant(cv, round(px), round(py + r - 1), INK, IVORY[3], left=px < 240)


def far_city(cv: Cv) -> None:
    """불빛 어린 넓은 굴과 먼 탑들"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 40, 8, 3520, 3) - 0.5
    d = np.hypot((x - 240) / 1.55, (y - 62) * 1.25)
    lay(cv, clean(np.clip(np.floor(5.0 - d / 30 + n * 2.0), 0, 3), 2), [LACQ[2], LACQ[3], LACQ[3], LACQ[4]])
    r = rng(3521)
    for k, (cx, top, w) in enumerate(((140, 50, 13), (160, 30, 12), (316, 34, 13), (338, 48, 12), (124, 66, 12), (356, 62, 13), (300, 60, 10), (180, 58, 10))):
        t = np.clip((y - top) / (SEAM - top), 0, 1)
        step = np.floor(t * 4) / 4
        half = 2.5 + w * (0.35 * t + 0.65 * step) + (fbm(x * 0 + k, y, 5, 5, 3522 + k, 1) - 0.5) * 2
        m = (np.abs(x - cx) <= half) & (y >= top)
        lay(cv, np.where(x < cx - half + 1.2, 2, np.where(x > cx + half * 0.3, 0, 1)), [LACQ[1], LACQ[2], LACQ[4]], m)
        for j in range(top + 5, SEAM - 6, 7):
            hw = half[j, 0]
            for wx in np.arange(cx - hw + 3, cx + hw - 2, 5):
                if r.random() < 0.62:
                    cv.rect(int(wx), j, 1, 3, FOX[2]).px(int(wx), j + 2, FIRE[3])
    # 탑 사이에 걸린 다리
    for x0, y0, x1, y1, sag in ((148, 56, 206, 62, 5), (276, 60, 330, 56, 5), (164, 42, 212, 40, 4), (268, 40, 314, 44, 4)):
        for i in range(x0, x1 + 1):
            t = (i - x0) / (x1 - x0)
            j = round(y0 + (y1 - y0) * t + sag * math.sin(math.pi * t))
            cv.px(i, j, DIRT[3]).px(i, j + 1, LACQ[0])
            if i % 5 == 0:
                cv.px(i, j - 1, DIRT[3]).px(i, j - 2, DIRT[3])


def ground(cv: Cv) -> None:
    """개미 떼가 다져 놓은 붉은 마당. 가운데는 두 흙빛만 쓰고 가장자리로 갈수록 어둡다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    n = fbm(u, v, 24, 4, 3601, 3)
    side = np.clip(np.hypot((x - 240) / 250, (y - 165) / 105), 0, 1.4)
    spill = glow_at([(240, 104, 60, 1.0), (60, 108, 60, 0.7), (420, 108, 60, 0.7)])
    lev = 3.25 + (n - 0.5) * (1.5 + side) - np.clip(side - 0.55, 0, 1) * 3.0 + spill
    seam = SEAM - 1 + np.round(fbm(x, x * 0, 4, 9, 3602, 1) * 3)
    lev = np.where(y < seam + 3, lev - 0.7, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, 4), 3), [LACQ[0], LACQ[1], FOX[0], SKIN[0], SKIN[1]], y >= seam)
    # 문에서 마당으로 난 발길. 살짝 밝은 결로만 보인다
    t = np.clip((y - SEAM) / 70, 0, 1)
    lane = np.abs(x - 240) < 15 + 120 * t**1.6 + (fbm(u, v, 12, 4, 3603, 2) - 0.5) * 60 * t
    streak = fbm(u, v, 15, 1.5, 3604, 2)
    lay(cv, x * 0, [SKIN[1]], clean((lane & (y > seam + 1) & (streak > 0.66 + t * 0.22)).astype(float)) > 0)
    lay(cv, x * 0, [DIRT[1]], clean(((y > seam + 6) & (fbm(u, v, 11, 1.6, 3605, 2) > 0.74)).astype(float)) > 0)
    # 흙 알갱이, 흘린 쌀알. 가운데는 비운다
    r = rng(3610)
    for k in range(120):
        px, py = int(r.integers(2, BW - 8)), int(r.integers(108, BH - 4))
        s = (py - 60) / 45
        mid = 70 < px < 410 and py > 112
        if mid and r.random() < 0.93:
            continue
        if k % 6 == 0 and not mid:
            cv.rect(px, py, round(1 + s), 1, IVORY[3]).rect(px, py + 1, round(1 + s), 1, LACQ[0])
        else:
            q = max(1, round(s * 0.9))
            cv.oval(px, py, q * 2 + 1, q + 1, LACQ[0]).oval(px, py - 1, q * 2, q + 1, SKIN[0]).rect(px + (q > 1), py - 1, q, 1, SKIN[1])


def bg() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    far_city(cv)
    palace(cv)
    # 양옆의 가까운 흙벽. 가운데는 큰 굴로 틔운다
    wob = (fbm(x, y, 15, 12, 3530, 3) - 0.5) * 30
    m = (np.hypot((x - 240 + wob) / 122, (y - 78 + wob * 0.4) / 78) > 1) & (y < SEAM + 2)
    # 벽 속에 외따로 뚫린 구멍을 메운다
    m |= (x < 147) & (y < 32)
    rooms = [(30, 28, 21, 13, "grain"), (86, 34, 19, 12, "sleep"), (22, 60, 17, 12, "jars"), (72, 66, 24, 14, "eggs"), (30, 90, 18, 11, "shroom"),
             (450, 28, 21, 13, "eggs"), (394, 34, 19, 12, "jars"), (458, 60, 17, 12, "sleep"), (408, 66, 24, 14, "shroom"), (450, 90, 18, 11, "grain")]
    glow = glow_at([(a, b, 40, 1.5) for a, b, *_ in rooms] + [(240, 74, 160, 1.6)])
    relief(cv, m, CLAY, 3531, 27, 15, -1.6 + glow - np.clip((24 - y) / 30, 0, 1))
    rimlit = m & (~np.roll(m, -1, 1) & (x < 240))
    lay(cv, x * 0, [SKIN[1]], rimlit | (m & ~np.roll(m, 1, 1) & (x > 240)))
    for pts in ([(48, 33, 4), (60, 26, 4), (70, 34, 4)], [(30, 38, 4), (36, 48, 4), (26, 54, 4)], [(36, 64, 4), (44, 72, 4), (52, 70, 4)],
                [(46, 92, 4), (62, 84, 4), (78, 92, 4), (98, 97, 5)], [(92, 62, 4), (102, 54, 4), (96, 42, 4)]):
        burrow(cv, pts)
        burrow(cv, [(BW - a, b, c) for a, b, c in pts])
    for k, (a, b, rx, ry, kind) in enumerate(rooms):
        room(cv, a, b, rx, ry, kind, 3540 + k * 7)
    # 방을 오르내리는 사다리
    for lx, y0, y1 in ((103, 40, 66), (8, 34, 66), (50, 74, 97), (371, 40, 66), (466, 34, 66), (424, 74, 97)):
        ladder(cv, lx, y0, y1)
    ground(cv)
    for px, load, left in ((150, IVORY[3], False), (164, LEAF[4], False), (178, IVORY[3], False), (192, IVORY[3], False), (292, IVORY[3], True), (306, LEAF[4], True), (324, IVORY[3], True)):
        ant(cv, px, SEAM + 2, INK, load, left)
    # 천장의 흙덩이와 늘어진 뿌리
    relief(cv, y < lumps(3550, 8, 24, 12), [INK, INK, LACQ[0], LACQ[1], LACQ[2]], 3551, 19, 9, -0.3)
    r = rng(3560)
    for k in range(20):
        px = 10 + k * 24.5 + r.uniform(-8, 8)
        mid = 160 < px < 320
        ln = r.uniform(8, 16) if mid else r.uniform(18, 46)
        rr = 1.4 if mid else r.uniform(1.6, 3.0)
        bend = r.uniform(-7, 7)
        tube(cv, [(px, 2, rr), (px + bend, ln * 0.5, rr * 0.75), (px + bend * 0.3, ln, 0.6)], [LACQ[0], DIRT[0], DIRT[1], DIRT[2]], 3570 + k, 0.8)
    lay(cv, x * 0, [LACQ[0]], y < lumps(3552, 6, 13, 6))
    lay(cv, x * 0, [INK], y < lumps(3553, 3, 11, 5))
    # 앞쪽 귀퉁이에 걸친 세간
    for one, px, py in ((clay(), -8, 172), (lamp(1), 20, 196), (grain_prop(), -9, 211), (root(), 458, 170), (lamp(1), 441, 199), (leafpile(), 452, 216)):
        cv.oval(px, py + one.h - 4, one.w, 6, LACQ[0])
        paste_in(cv, one, px, py)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "######........######", "####............####", "###..............###", "##......##........##",
        "##......##........##", "##................##", "###..............###", "###......###......##", "####....#####...####", "####################", "####################"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(3900)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
            cv.paste(ts[f"anthill_{name}"], i * T, j * T)
            if not solid(i, j):
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
    cv.im.alpha_composite(dark)
    p = lambda n: ps[f"anthill_{n}"].im
    put = [(p("lamp0"), 6, 2), (p("lamp1"), 13, 2), (p("grain"), 4, 3), (p("clay"), 3, 5), (p("nursery"), 14, 3), (p("leafpile"), 16, 5), (p("root"), 2, 7),
           (p("grain"), 15, 8), (p("clay"), 12, 9), (p("lamp1"), 3, 8), (p("nursery"), 5, 9), (p("root"), 16, 9), (chest(False).im, 12, 6), (p("seat"), 10, 2), (p("leafpile"), 5, 7)]
    items = [(im, i * T + 12, j * T + 21) for im, i, j in put]
    items += [(cell("mobs_anthill.png", 0, k, 48, 48), i * T + 12, j * T + 24) for k, (i, j) in enumerate(((6, 5), (14, 6), (11, 7), (7, 8), (13, 5)))]
    items += [(cell("heroes_field.png", 0, k * 3, 48, 48), i * T + 12, j * T + 24) for k, (i, j) in enumerate(((9, 7), (10, 8), (8, 9), (7, 7)))]
    queen = cell("boss_antqueen.png", 0, 0, 144, 112)
    for im, px, py in sorted(items + [(queen, 10 * T + 12, 4 * T + 22)], key=lambda q: q[2]):
        if im.width in (48, 144):
            shade_oval(cv, px, py - 3, 18 if im.width == 48 else 80, 6)
        off = 64 if im is queen else im.width // 2
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - off, py - im.height + (2 if im is queen else 1))
    return cv


def battle(back: Cv, king: bool) -> Cv:
    cv = back.copy()
    who = [("heroes_battle.png", 0, k, 64, 64, 32, 61, px, py) for k, (px, py) in enumerate(((198, 176), (196, 226), (132, 138), (128, 206)))]
    spots_ = ((276, 146), (270, 214), (334, 134), (338, 180), (330, 230))
    if king:
        who += [("boss_antqueen.png", 0, 0, 144, 112, 64, 110, 330, 200), ("mobs_anthill.png", 0, 4, 48, 48, 24, 45, 262, 160), ("mobs_anthill.png", 0, 4, 48, 48, 24, 45, 266, 224)]
    else:
        who += [("mobs_anthill.png", 0, k, 48, 48, 24, 45, px, py) for k, (px, py) in enumerate(spots_)]
    for name, i, j, fw, fh, ox, oy, px, py in sorted(who, key=lambda q: q[8]):
        shade_oval(cv, px, py, 90 if fw == 144 else 26, 8)
        cv.paste(cell(name, i, j, fw, fh), px - ox, py - oy)
    return cv


TILE_NAMES = {f"anthill_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2)) for i in range(n)}
PROP_SIZES = {"grain": (36, 32), "lamp0": (20, 28), "lamp1": (20, 28), "clay": (28, 56), "nursery": (32, 24), "leafpile": (36, 28), "root": (28, 40), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 6, bg=DIRT[1])
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
    if set(ts) != TILE_NAMES:
        raise ValueError(f"타일 이름이 규격과 다름: {set(ts) ^ TILE_NAMES}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"anthill_{k}": v for k, v in PROP_SIZES.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError("bg_anthill: 빈 픽셀 또는 크기 오류")
    flat_top(back, "bg_anthill")
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    for im, n in ((tim, "tiles_anthill"), (pim, "props_anthill"), (back.im, "bg_anthill")):
        check(im, n)
    save(tim, "tiles_anthill.png", tpos)
    save(pim, "props_anthill.png", ppos)
    save(back.im, "bg_anthill.png")


if __name__ == "__main__":
    main()
