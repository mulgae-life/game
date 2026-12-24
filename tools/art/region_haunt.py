"""달 없는 절(haunt)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/region_haunt.py [미리보기 폴더]
- 출력: public/assets/의 tiles_haunt·props_haunt(png, json)와 bg_haunt(png)
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 전투 장면을 그곳에 저장
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, Cv, atlas, preview, save
from world import (BH, BW, HORIZON, T, alpha, check, clean, clipped, fbm, flat_top, glow_at, ground_uv, ink, lay, mesh,
                   rng, spots, tube)

GRASS, LEAF, DIRT, ROCK = PAL["grass"], PAL["leaf"], PAL["dirt"], PAL["rock"]
STEEL, LACQ, BRASS, RED = PAL["steel"], PAL["lacquer"], PAL["brass"], PAL["red"]
TEAL, IVORY, FIRE, PAPER = PAL["teal"], PAL["ivory"], PAL["fire"], PAL["paper"]
HAIR, NIGHT = PAL["hair"], PAL["night"]

STONE = [ROCK[0], HAIR[1], HAIR[2], IVORY[0], IVORY[1], IVORY[2]]  # 비바람에 바랜 화강암
BOARD = [HAIR[1], ROCK[2], HAIR[2], IVORY[0]]  # 닳은 마루


# ---------------------------------------------------------------- 공통 부품

def ball(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: list[str], seed: int, bias: float = 0.0,
         rough: float = 0.9) -> None:
    """왼쪽 위에서 빛을 받는 둥근 덩이"""
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    d = nx**2 + ny**2
    nz = np.sqrt(np.clip(1 - np.clip(d, 0, 1), 0, 1))
    n = fbm(x, y, 3.5, 3.0, seed, 2) - 0.5
    lev = (0.42 - nx * 0.34 - ny * 0.42 + nz * 0.20) * (len(ramp) - 0.6) + n * rough + bias
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1)), ramp, d < 1)


def turned(cv: Cv, cx: float, prof: list[tuple[float, float]], ramp: list[str], seed: int, bias: float = 0.0, rough: float = 0.9) -> None:
    """물레로 깎은 듯한 덩이. prof는 (y, 반지름)"""
    x, y = mesh(cv.w, cv.h)
    ys, rs = [p[0] for p in prof], [p[1] for p in prof]
    r = np.interp(y, ys, rs)
    slope = np.interp(y + 0.6, ys, rs) - np.interp(y - 0.6, ys, rs)
    s = (x - cx) / np.maximum(r, 0.5)
    n = fbm(x, y, 3.5, 3.0, seed, 2) - 0.5
    lev = (0.52 - s * 0.36 + np.clip(slope, -1, 1) * 0.20) * len(ramp) + n * rough + bias
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1)), ramp, (np.abs(s) <= 1) & (y >= ys[0]) & (y <= ys[-1]))


def mossy(cv: Cv, seed: int, amount: float, deep: float) -> None:
    """윗면에서 흘러내린 이끼"""
    ramp = [LEAF[1], GRASS[2], GRASS[3], GRASS[4]]
    m = alpha(cv)
    x, y = mesh(cv.w, cv.h)
    top = np.where(m.any(0), m.argmax(0), 999)
    depth = y - top[None, :]
    n = fbm(x, y, 4, 9, seed, 2)
    where = m & (depth < (n - 1 + amount) * deep * 2.4) & (depth > 0)
    lay(cv, clean(1 + (depth < 3) + (depth < 2).astype(float) - (n < 0.5)), ramp, where)


def grain(cv: Cv, x0: int, y0: int, w: int, h: int, ramp: list[str], seed: int, upright: bool, bias: float = 0.0,
          shade: np.ndarray | None = None) -> None:
    """나뭇결이 있는 기둥(upright)이나 들보"""
    x, y = mesh(w, h)
    if upright:
        n = fbm(x + seed % 60, y, 1.6, 11, seed, 2)
        s = (x + 0.5) / w
    else:
        n = fbm(x, y + seed % 60, 13, 1.4, seed, 2)
        s = (y + 0.5) / h
    lev = (0.80 - s * 0.62) * len(ramp) + (n - 0.5) * 2.3 + bias
    if shade is not None:
        lev = lev + shade
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1)), ramp, None, x0, y0)


def charm(cv: Cv, x: int, y: int, k: int, old: bool = False) -> None:
    """부적. 바랜 누런 종이에 붉은 글씨. 6x11"""
    pale, mid, edge = (PAPER[1], PAPER[0], DIRT[2]) if old else (PAPER[3], PAPER[2], PAPER[0])
    r = RED[1]
    under = {p: cv.im.getpixel(p) for p in ((x + 5, y + 10), (x + 4, y + 10), (x + 5, y + 9))}
    cv.rect(x, y, 6, 11, mid).rect(x, y, 5, 10, pale).rect(x + 5, y + 1, 1, 10, edge).rect(x, y, 6, 1, mid)
    marks = [["rrrr", ".r..", "rrrr", "r..r", ".rr.", "..r.", ".rr.", "r..r"],
             [".rr.", "r..r", ".rr.", "rrrr", "..r.", ".r..", "rrr.", "..r."],
             ["r.r.", "rrrr", ".r..", "rrr.", "..r.", "rrrr", ".r..", ".r.."]][k % 3]
    cv.grid(x + 1, y + 1, marks, {"r": r if not old else LACQ[2]})
    # 떨어져 나간 귀퉁이
    if old:
        for p, c in under.items():
            cv.px(*p, c)


def weed(cv: Cv, x: int, y: int, k: int) -> None:
    """마루 틈에서 돋은 마른 풀. (x, y)는 뿌리"""
    shape = [["a...a", ".a.a.", ".bab.", "..b.."], ["..a..", "a.a.a", ".bab.", "..b.."], ["...a.", "a..a.", ".aba.", "..b.."]][k % 3]
    cv.grid(x - 2, y - 3, shape, {"a": GRASS[4], "b": GRASS[2]})


# ---------------------------------------------------------------- 타일

ROWS = [(0, 9), (9, 7), (16, 8)]  # 마루널의 (시작 y, 두께). 두께를 달리해 줄무늬 느낌을 줄인다
JOINTS = [{1: (13,)}, {0: (7,)}, {2: (5, 19), 0: (15,)}, {}, {2: (10,)}, {1: (4, 17)}]  # 널 이음매: 줄 번호와 x


def floor(var: int) -> Cv:
    cv = Cv(T, T)
    x, y = mesh(T, T)
    cv.rect(0, 0, T, T, BOARD[2])
    r = rng(610 + var)
    inner = np.clip(np.minimum(x, T - 1 - x) / 4, 0, 1)
    n = fbm(x, y, 9, 1.3, 612 + var, 2)
    lay(cv, x * 0, [BOARD[1]], clean((n * inner > 0.60).astype(float)) > 0)
    for k, (y0, h) in enumerate(ROWS):
        cuts = JOINTS[var].get(k, ())
        if len(cuts) == 2:
            # 나중에 갈아 끼운 짧은 널. 빛깔이 조금 다르다
            cv.rect(cuts[0], y0, cuts[1] - cuts[0], h - 1, BOARD[1])
            cv.rect(cuts[0] + 3, y0 + 3, cuts[1] - cuts[0] - 6, 1, BOARD[2])
        cv.rect(0, y0 + h - 1, T, 1, BOARD[0])
        # 꼭 맞물려 틈이 안 보이는 구간
        cv.rect(int(r.integers(2, 14)), y0 + h - 1, int(r.integers(3, 8)), 1, BOARD[1])
        if (k + var) % 3 == 1:
            cv.rect(int(r.integers(2, 16)), y0, int(r.integers(3, 6)), 1, ROCK[3])
        for jx in cuts:
            cv.rect(jx, y0, 1, h - 1, BOARD[0]).px(jx - 2, y0 + 2, BOARD[0]).px(jx + 2, y0 + h - 4, BOARD[0])
    if var == 3:
        # 옹이
        cv.rect(8, 11, 4, 3, BOARD[1]).rect(9, 12, 2, 1, BOARD[0]).px(8, 11, BOARD[2]).px(11, 13, BOARD[2])
    return cv


def extra(var: int) -> Cv:
    cv = floor(3 if var == 0 else 4)
    if var == 0:
        # 널 한 장이 꺼져 아래 멍에가 들여다보이는 구멍. 부러진 조각이 옆에 걸쳐 있다
        hole = [(3, 9), (20, 9), (18, 11), (21, 12), (19, 14), (4, 14), (6, 12), (2, 11)]
        cv.poly(hole, INK).rect(10, 11, 4, 4, ROCK[0]).rect(10, 11, 1, 4, ROCK[1])
        cv.rect(4, 9, 16, 1, HAIR[0]).rect(4, 15, 15, 1, ROCK[3])
        cv.dots([(2, 10), (2, 11), (3, 12), (5, 12), (4, 13), (19, 10), (19, 11), (21, 12), (20, 13)], ROCK[4])
        cv.poly([(7, 19), (17, 14), (19, 16), (9, 21)], BOARD[0])
        cv.poly([(6, 18), (16, 13), (18, 15), (8, 20)], ROCK[3]).line([(6, 18), (16, 13)], ROCK[4]).line([(9, 19), (17, 15)], BOARD[1])
    else:
        # 바람에 실려 온 마른 잎과 떨어진 부적 조각
        leaf = ["..a", "aab", ".bs"], ["a..", "baa", "sb."]
        for lx, ly, k, a, b in ((4, 4, 0, LACQ[3], LACQ[2]), (15, 8, 1, DIRT[3], DIRT[2]), (6, 17, 1, LACQ[2], LACQ[1])):
            cv.grid(lx, ly, leaf[k], {"a": a, "b": b, "s": BOARD[0]})
        cv.poly([(13, 17), (19, 16), (20, 20), (14, 21)], BOARD[0])
        cv.poly([(13, 16), (19, 15), (20, 19), (14, 20)], PAPER[1]).line([(13, 16), (19, 15)], PAPER[2]).line([(15, 18), (18, 17)], RED[1])
    return cv


def top(var: int) -> Cv:
    """위에서 본 기와지붕. 지도의 절반을 덮으므로 골이 줄무늬로 보이지 않게 아주 어둡게"""
    cv = Cv(T, T)
    r = rng(620 + var)
    cv.rect(0, 0, T, T, NIGHT[0])
    for c in range(3):
        x0 = c * 8
        cv.rect(x0 + 4, 0, 4, T, INK)
        for j in range(3):
            # 암키와 끝이 그리는 활꼴과 수키와 마디. 골마다 높이를 엇갈리게 둔다
            y0 = (j * 8 + (0, 5, 2)[c]) % T
            for i, d in ((4, 0), (5, 1), (6, 1), (7, 0)):
                cv.px(x0 + i, (y0 + d) % T, STEEL[0] if (c + j * 2 + var) % 5 == 0 else NIGHT[1])
            cv.rect(x0, y0, 4, 1, INK)
            for d in range(1, 6 if (c + j + var) % 3 else 3):
                cv.px(x0 + 1, (y0 + d) % T, NIGHT[1])
            if (c * 2 + j + var) % 4 == 0:
                cv.px(x0 + 1, (y0 + 1) % T, STEEL[0])
    # 깨져 나간 자리와 기와 틈의 마른 풀
    c, j = (1, 11) if var else (0, 9)
    cv.rect(c * 8, j, 4, 5, INK).px(c * 8, j + 4, NIGHT[1]).px(c * 8 + 2, j + 4, NIGHT[1])
    if var:
        cv.dots([(13, 5), (14, 5), (13, 6), (15, 6)], LEAF[0]).px(13, 4, LEAF[1])
    return cv


WALL = [HAIR[1], HAIR[2], IVORY[0], IVORY[1]]
EAVE = ["mhmskkkk", "hmmmskks", "hmdmsmss", "hdhmssss", "smmsksks", "kssk.kk."]  # 수막새와 암막새 한 벌


def lath(cv: Cv, poly: list[tuple[int, int]]) -> None:
    """회가 떨어져 흙과 엮은 외가 드러난 자리"""
    x, y = mesh(cv.w, cv.h)
    hole = alpha(Cv(cv.w, cv.h).poly(poly, INK))
    lay(cv, y * 0, [ROCK[1]], hole)
    lay(cv, y * 0, [ROCK[2]], hole & (y % 4 == 2))
    lay(cv, y * 0, [DIRT[0]], hole & (x % 5 == 3))
    lay(cv, y * 0, [HAIR[0]], hole & ~np.roll(hole, 1, 0))
    lay(cv, y * 0, [IVORY[1]], ~hole & np.roll(hole, 1, 0))


def stud(cv: Cv, x: int, y: int, h: int, seed: int) -> None:
    """벽 속에 세운 기둥. 아래가 썩어 들어갔다"""
    r = rng(seed)
    cv.rect(x - 1, y, 6, h, HAIR[1])
    for i, c in enumerate((LACQ[2], LACQ[1], LACQ[1], LACQ[0])):
        cv.rect(x + i, y, 1, h, c)
    cv.rect(x + 1, y + int(r.integers(1, 4)), 1, int(r.integers(3, 6)), LACQ[0]).rect(x + 2, y + h - 4, 1, 4, HAIR[0]).px(x + 1, y + h - 2, HAIR[0])


def wall_column(var: int) -> tuple[Cv, Cv]:
    """처마, 창방, 회벽, 중방, 회벽, 주춧돌. 위아래 칸이 따로 뽑히므로 중방이 이음매를 가린다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    inner = np.clip(np.minimum(x, T - 1 - x) / 5, 0, 1)
    n, s = fbm(x, y, 6, 6, 641 + var * 7, 2), fbm(x, y * 0, 2.4, 9, 645 + var * 7, 2)
    lev = 2.45 + ((n - 0.5) * 1.8 + (s - 0.5) * 1.1) * inner - np.interp(y, [12, 14, 31, 38], [0.6, 0, 0, 1.3])
    lay(cv, clean(np.clip(np.floor(lev), 0, 2), 2), WALL)
    r = rng(650 + var)

    # 위 칸: 금 간 벽, 부적, 기둥과 떨어진 회
    if var == 0:
        cv.line([(6, 12), (9, 14), (10, 17), (15, 19), (16, 21)], HAIR[1]).line([(10, 17), (7, 20)], HAIR[1]).dots([(10, 14), (11, 16)], IVORY[1])
    elif var == 1:
        cv.rect(10, 14, 7, 9, HAIR[2])
        charm(cv, 9, 12, 0)
    else:
        lath(cv, [(14, 12), (23, 12), (21, 15), (17, 18), (14, 17)])
        stud(cv, 9, 12, 10, 660)
    # 아래 칸: 금 간 벽, 빗물이 번진 벽, 기둥과 무너진 회
    if var == 0:
        cv.line([(16, 25), (14, 29), (17, 32), (15, 37)], HAIR[1]).line([(14, 29), (9, 32)], HAIR[1]).dots([(16, 29), (18, 32)], IVORY[1])
    elif var == 1:
        for bx, a, b in ((6, 25, 33), (7, 25, 36), (8, 27, 32), (15, 25, 30), (16, 25, 34)):
            cv.rect(bx, a, 1, b - a, HAIR[2])
    else:
        lath(cv, [(13, 38), (13, 31), (16, 30), (19, 33), (21, 38)])
        stud(cv, 9, 25, 14, 661)

    # 처마 끝 막새, 그늘, 바랜 단청을 입힌 창방
    cv.rect(0, 0, T, 7, INK)
    for c in range(3):
        cv.grid(c * 8, 0, EAVE, {"h": STEEL[2], "m": STEEL[1], "s": STEEL[0], "d": NIGHT[1], "k": NIGHT[0]})
    cv.rect(0, 7, T, 4, LACQ[1]).rect(0, 7, T, 1, LACQ[2]).rect(0, 10, T, 1, LACQ[0]).rect(0, 11, T, 1, HAIR[0])
    if var != 1:
        a = 7 + var
        cv.rect(a, 8, 9, 2, TEAL[0]).rect(a + 1, 8, 3, 1, TEAL[1]).rect(a + 4, 8, 1, 2, BRASS[0]).rect(a + 9, 8, 1, 2, BRASS[0])
    cv.rect(int(r.integers(2, 5)), 9, 3, 1, LACQ[0]).rect(int(r.integers(18, 20)), 8, 3, 1, HAIR[2])

    # 중방. 위아래 칸이 맞닿는 자리라 모든 변종이 같은 색. 회벽이 먼저 보이게 어둡고 가늘다
    cv.rect(0, 22, T, 2, LACQ[0]).rect(0, 22, T, 1, LACQ[1]).rect(0, 24, T, 1, HAIR[1])
    if var == 1:
        cv.rect(9, 22, 5, 1, PAPER[2]).rect(14, 22, 1, 1, PAPER[0])

    # 하방, 주춧돌과 바닥돌, 마루에 드리운 그늘
    cv.rect(0, 39, T, 3, LACQ[0]).rect(0, 39, T, 1, LACQ[1]).rect(int(r.integers(5, 12)), 40, 5, 1, ROCK[0])
    cv.rect(0, 42, T, 3, STONE[2]).rect(0, 42, T, 1, STONE[3])
    for a in ((5, 18), (11,), (3, 15))[var]:
        cv.rect(a, 42, 1, 3, STONE[1])
    cv.rect(0, 45, T, 1, HAIR[0]).rect(0, 46, T, 2, HAIR[1])
    for mx, _ in spots(655 + var, 1 + var % 2, 4, 18, 7):
        cv.rect(mx, 42, 3, 1, LEAF[2]).px(mx + 1, 43, LEAF[1])
    if var == 2:
        weed(cv, 17, 46, 0)
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"htop{i}": top(i) for i in range(2)}
    for i in range(3):
        out[f"hface{i}"], out[f"hbase{i}"] = wall_column(i)
    out |= {f"hfloor{i}": floor(i) for i in range(6)} | {f"hextra{i}": extra(i) for i in range(2)}
    return out


# ---------------------------------------------------------------- 소품

def petals(cv: Cv, cx: int, y: int, half: int, n: int, ramp: list[str], up: bool) -> None:
    """연꽃잎을 새긴 받침 한 단. 높이 5. up이면 위로 벌어진 앙련, 아니면 엎은 복련"""
    w = 2 * half / n
    one = Cv(cv.w, 5)
    for k in range(n):
        a, b = round(cx - half + k * w), round(cx - half + (k + 1) * w) - 2
        c = 4 - round(3 * (k + 0.5) / n)
        for j in range(5):
            pinch = (0, 0, 0, 1, 2)[j]
            one.rect(a + pinch, j, b - a + 1 - 2 * pinch, 1, ramp[max(1, c - (j > 2))])
            one.px(a + pinch, j, ramp[min(5, c + 1)])
        one.rect(b, 1, 1, 2, ramp[max(0, c - 2)])
    cv.rect(cx - half + 1, y, 2 * half - 3, 5, ramp[0])
    cv.paste(one if up else Cv.paste(Cv(cv.w, 5), one.im.transpose(Image.Transpose.FLIP_TOP_BOTTOM), 0, 0), 0, y)


def buddha(cv: Cv, cx: int, y: int, ramp: list[str], line: str) -> None:
    """눈을 감고 앉은 부처. (cx, y)는 앉은 자리 가운데, 높이 34"""
    ball(cv, cx + 9.5, y - 4, 7, 4.6, ramp, 71, -0.5, rough=0.5)
    ball(cv, cx - 9.5, y - 4, 7, 4.6, ramp, 72, 0.1, rough=0.5)
    ball(cv, cx, y - 13, 9.4, 9.5, ramp, 73, -0.2, rough=0.5)
    ball(cv, cx - 9, y - 12, 3.8, 7.5, ramp, 74, 0.3, rough=0.4)
    ball(cv, cx + 9, y - 12, 3.8, 7.5, ramp, 75, -0.5, rough=0.4)
    ball(cv, cx, y - 3.5, 12, 4.2, ramp, 76, 0.0, rough=0.5)
    # 드러난 가슴과 왼 어깨에서 흘러내린 가사
    cv.poly([(cx - 4, y - 19), (cx + 5, y - 19), (cx + 1, y - 11), (cx - 4, y - 9), (cx - 6, y - 13)], ramp[3])
    cv.line([(cx - 4, y - 18), (cx - 5, y - 13)], ramp[4]).line([(cx - 3, y - 14), (cx, y - 14)], ramp[2])
    cv.line([(cx + 6, y - 18), (cx + 2, y - 11), (cx - 4, y - 8)], ramp[1])
    cv.line([(cx + 7, y - 17), (cx + 3, y - 10), (cx - 1, y - 8)], ramp[4]).line([(cx + 9, y - 15), (cx + 5, y - 9)], ramp[1])
    cv.line([(cx - 6, y - 15), (cx - 6, y - 8)], ramp[1])
    cv.line([(cx - 13, y - 2), (cx - 6, y - 1), (cx + 6, y - 1), (cx + 13, y - 2)], ramp[1])
    cv.line([(cx - 11, y - 6), (cx - 6, y - 4)], ramp[1]).line([(cx + 6, y - 4), (cx + 11, y - 6)], ramp[0])
    # 포개 얹은 두 손
    cv.grid(cx - 4, y - 7, [".hhhhhm.", "hhmhhhmd", "dmmmmmdd", ".dddddd."], {"h": ramp[4], "m": ramp[3], "d": ramp[1]})
    # 머리. 귀가 길고 정수리가 솟았다
    cv.rect(cx - 3, y - 21, 7, 3, ramp[2]).rect(cx - 3, y - 20, 4, 1, ramp[3]).rect(cx + 2, y - 21, 2, 3, ramp[1])
    ball(cv, cx, y - 32, 3.6, 3.2, ramp, 77, -0.9)
    ball(cv, cx, y - 26.5, 6.6, 6.8, ramp, 78, 0.2, rough=0.4)
    cv.rect(cx - 7, y - 28, 2, 7, ramp[3]).px(cx - 7, y - 28, ramp[4]).rect(cx - 6, y - 26, 1, 4, ramp[1])
    cv.rect(cx + 6, y - 28, 2, 7, ramp[1]).rect(cx + 6, y - 27, 1, 5, ramp[2])
    for i in range(-5, 6):
        hy = y - 30 + (abs(i) > 3) + (abs(i) > 4)
        for j in range(y - 33, hy + 1):
            if (i / 6) ** 2 + ((j - (y - 27)) / 7) ** 2 < 1:
                cv.px(cx + i, j, ramp[1 if (i + j) % 2 else 2 if i < 1 else 1])
    # 눈을 내리감고 옅게 웃는 얼굴
    face = ["34445444332", "34444444332", "34444544332", "3L44L5L44L2", "34LL454LL32", "34444543332", "34444323332", ".34L444L32.", ".334LLL332.", "..3333322.."]
    cv.grid(cx - 5, y - 29, face, {"2": ramp[2], "3": ramp[3], "4": ramp[4], "5": ramp[5], "L": line})
    cv.px(cx, y - 28, BRASS[1])


def statue() -> Cv:
    cv = Cv(36, 48)
    buddha(cv, 18, 36, STONE, STONE[1])
    petals(cv, 18, 35, 15, 7, STONE, True)
    turned(cv, 17.5, [(40, 11), (42, 11), (43, 14), (46, 15)], STONE, 80, -0.3)
    # 떨어져 나간 어깨와 금
    cv.poly([(28, 19), (32, 20), (32, 26), (30, 25), (30, 22)], None)
    cv.line([(28, 20), (29, 23), (30, 26)], STONE[4])
    for x, y in ((12, 4), (13, 3), (12, 5), (13, 4), (11, 6), (14, 3), (6, 19), (7, 18), (8, 18), (6, 20), (7, 19), (9, 18), (8, 19), (7, 20), (3, 32), (4, 31), (5, 31), (5, 32), (6, 31), (28, 31), (29, 31), (30, 32), (29, 32), (31, 32), (30, 33), (7, 31), (8, 31), (9, 32), (27, 32), (28, 32), (6, 36), (7, 37), (14, 41), (15, 41), (15, 42)):
        cv.px(x, y, GRASS[3] if (x + y) % 2 else LEAF[2])
    # 누군가 놓고 간 들꽃
    cv.dots([(5, 45), (6, 44)], LEAF[2]).dots([(7, 43), (6, 42), (8, 42)], IVORY[3]).px(7, 42, BRASS[2])
    return ink(cv)


BRONZE = [HAIR[0], ROCK[0], ROCK[1], BRASS[0], BRASS[0], BRASS[1]]
PATINA = [LEAF[0], LEAF[0], TEAL[0], TEAL[0], TEAL[1], TEAL[2]]


def bell() -> Cv:
    """마루를 뚫고 떨어져 비스듬히 박힌 종"""
    w, h = 42, 42
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 축을 따라 t(위 0, 아가리 31), 가로로 s
    ang = math.radians(17)
    ax, ay = math.sin(ang), math.cos(ang)
    ox, oy = 15.5, 10.5
    t = (x - ox) * ax + (y - oy) * ay
    q = (x - ox) * ay - (y - oy) * ax
    prof_t, prof_r = [-3, -1.5, 1, 5, 12, 22, 28, 31], [4, 7.6, 9.8, 11.6, 13, 13.9, 14.4, 14]
    r = np.interp(t, prof_t, prof_r)
    s = q / r
    bend = 2.6 * np.sqrt(np.clip(1 - s * s, 0, 1))
    body = (np.abs(s) <= 1) & (t >= -2.6) & (t <= 34)
    n = fbm(x, y, 3, 8, 90, 2)
    lev = 3.0 - s * 1.9 + (n - 0.5) * 1.3 + np.clip(1.5 - t, 0, 3) * 0.6
    tt = t - bend
    edge = lambda a, b: (tt >= a) & (tt < b)
    # 위아래 띠와 띠를 두른 구슬
    lev = np.where(edge(1.2, 2.4) | edge(4.6, 5.8) | edge(23.4, 24.6), lev - 1.6, lev)
    lev = np.where(edge(2.4, 4.6) | edge(24.6, 28), lev + 0.7, lev)
    lev = np.clip(np.floor(lev), 0, 5)
    # 놋쇠 바탕에 푸른 녹이 위에서 흘러내렸다. 위아래 띠에는 놋빛이 남았다
    green = (fbm(q + 40, t + 9, 3.2, 11, 91, 2) > 0.40) & ~(edge(1.2, 5.8) | edge(23.4, 28))
    lay(cv, clean(lev), BRONZE, body)
    lay(cv, clean(lev), PATINA, body & green)

    def at(tv: float, sv: float) -> tuple[int, int]:
        """축 좌표를 화면 좌표로"""
        tv += 2.6 * math.sqrt(max(0.0, 1 - sv * sv))
        rr = float(np.interp(tv, prof_t, prof_r)) * sv
        return round(ox + tv * ax + rr * ay), round(oy + tv * ay - rr * ax)
    for i in range(9):
        cv.px(*at(3.4, -0.85 + i * 0.21), BRASS[2] if i < 5 else BRASS[1])
    # 유곽 둘과 종 젖꼭지 아홉씩
    for s0, on in ((-0.44, BRASS[3]), (0.46, BRASS[1])):
        cv.line([at(6.6, s0 - 0.33), at(6.6, s0 + 0.33), at(14.4, s0 + 0.33), at(14.4, s0 - 0.33), at(6.6, s0 - 0.33)], BRASS[1] if s0 < 0 else BRASS[0])
        for i in range(3):
            for j in range(3):
                a, b = at(8.2 + i * 2.3, s0 + (j - 1) * 0.2)
                cv.px(a, b, on).px(a, b + 1, HAIR[0])
    # 종 치는 자리의 연꽃
    fx, fy = at(18.8, -0.08)
    cv.grid(fx - 3, fy - 3, ["..yyy..", ".yoyoy.", "yowwwoy", "yywkwyy", "yowwwoy", ".yoyoy.", "..yyy.."], {"y": BRASS[1], "w": BRASS[2], "o": HAIR[0], "k": BRASS[0]})
    # 금
    cv.line([at(24, 0.30), at(21.5, 0.24), at(19.5, 0.38), at(17, 0.30)], INK)
    # 몸통에 붙은 용머리 고리
    cv.grid(9, 1, ["...wyyb..", "..wyyyyb.", ".wyb.kyyb", ".wy...kyb", ".wyb..kyb", "wyyyb.yyb", ".yyyyyybb"], {"b": BRASS[0], "y": BRASS[1], "w": BRASS[2], "k": ROCK[1]})
    # 부서져 치솟은 마루널
    cv.poly([(0, 42), (0, 38), (6, 35), (13, 38), (20, 37), (27, 39), (33, 34), (37, 36), (42, 35), (42, 42)], HAIR[0])
    for pts, c, hi in ([[(1, 40), (2, 31), (5, 34), (9, 40)], ROCK[3], DIRT[4]], [[(8, 40), (12, 35), (13, 37), (17, 40)], ROCK[2], DIRT[2]],
                       [[(16, 40), (22, 36), (22, 38), (26, 40)], ROCK[3], DIRT[4]], [[(29, 40), (36, 29), (36, 33), (38, 40)], ROCK[3], DIRT[4]],
                       [[(24, 40), (31, 36), (31, 38), (34, 40)], ROCK[2], DIRT[2]], [[(35, 40), (40, 34), (40, 37), (40, 40)], ROCK[2], DIRT[2]]):
        cv.poly(pts, c).line(pts[:2], hi).line([pts[2], pts[3]], HAIR[0])
    weed(cv, 12, 39, 0)
    weed(cv, 27, 39, 2)
    return ink(cv)


def pillar() -> Cv:
    cv = Cv(18, 48)
    grain(cv, 4, 3, 10, 40, [HAIR[0], LACQ[0], LACQ[1], LACQ[1], LACQ[2], HAIR[3]], 100, True)
    # 부러진 윗동
    for i, d in enumerate((4, 1, 3, 0, 2, 5, 2, 4, 6, 7)):
        cv.rect(4 + i, 0, 1, 3 + d, None).px(4 + i, 3 + d, DIRT[3] if i < 6 else DIRT[1]).px(4 + i, 4 + d, DIRT[2] if i < 6 else DIRT[0])
    cv.line([(11, 12), (11, 20), (12, 26)], HAIR[0]).line([(6, 33), (6, 40)], HAIR[0])
    turned(cv, 8.5, [(42, 6), (43, 7), (46, 7.6)], STONE, 101)
    cv.rect(2, 43, 9, 1, STONE[4])
    # 새끼줄
    for yy in (13, 15):
        cv.rect(3, yy, 12, 2, PAPER[1]).rect(3, yy + 1, 12, 1, PAPER[0])
        for i in range(3, 15, 3):
            cv.px(i, yy, DIRT[1]).px(i + 1, yy + 1, DIRT[1])
    cv.rect(13, 17, 1, 3, PAPER[0]).px(14, 20, PAPER[1])
    charm(cv, 2, 17, 0)
    charm(cv, 9, 21, 1)
    charm(cv, 5, 30, 2, old=True)
    cv.rect(3, 28, 5, 1, LACQ[0]).rect(10, 32, 4, 1, LACQ[0])
    cv.dots([(2, 44), (3, 45), (4, 45), (12, 44)], GRASS[3])
    return ink(cv)


def lantern(i: int) -> Cv:
    cv = Cv(26, 46)
    petals(cv, 13, 38, 9, 5, STONE, False)
    turned(cv, 12.5, [(42, 10), (44, 11)], STONE, 111)
    turned(cv, 12.5, [(27, 3.6), (31, 3.2), (36, 3.6), (38, 5)], STONE, 112)
    cv.rect(9, 31, 7, 1, STONE[4]).rect(14, 31, 3, 1, STONE[2]).rect(9, 32, 7, 1, STONE[1])
    petals(cv, 13, 23, 8, 5, STONE, True)
    # 불집
    turned(cv, 12.5, [(13, 6.4), (23, 6.4)], STONE, 113, -0.4)
    cv.rect(9, 14, 8, 9, STONE[1]).rect(10, 14, 6, 9, INK)
    glow = [(FIRE[2], FIRE[3], FIRE[4]), (FIRE[1], FIRE[2], FIRE[3]), (FIRE[0], FIRE[1], FIRE[2])][i]
    if i < 2:
        cv.rect(10, 14, 6, 9, FIRE[0]).rect(10, 17 - (i == 0), 6, 6, FIRE[1])
    else:
        cv.rect(10, 19, 6, 4, FIRE[0]).rect(10, 19, 1, 1, INK).rect(15, 19, 1, 1, INK)
    flame = [["..a...", "..aa..", ".abba.", ".abcb.", "abccba", ".bccb.", "..bb.."],
             ["......", "...a..", "..aa..", "..bba.", ".abcb.", ".bccb.", "..bb.."],
             ["......", "......", "......", "......", "...a..", "..ab..", "..ba.."]][i]
    cv.grid(10, 15, flame, dict(zip("abc", glow)))
    cv.rect(10, 22, 6, 1, STONE[0])
    # 옥개석. 모서리가 살짝 들렸다
    cv.poly([(12, 4), (14, 4), (17, 8), (24, 11), (24, 13), (2, 13), (2, 11), (9, 8)], STONE[2])
    cv.poly([(12, 4), (12, 11), (2, 12), (2, 11), (9, 8)], STONE[4])
    cv.poly([(12, 5), (14, 5), (14, 12), (11, 12)], STONE[3])
    cv.line([(2, 13), (24, 13)], STONE[1]).line([(11, 6), (8, 9), (2, 11)], STONE[5]).line([(24, 11), (24, 12)], STONE[3]).line([(14, 6), (15, 12)], STONE[1])
    cv.rect(11, 1, 4, 3, STONE[3]).rect(11, 1, 2, 2, STONE[5]).rect(10, 4, 6, 1, STONE[2])
    mossy(cv, 114, 0.60, 4)
    # 불빛이 닿는 돌
    if i < 2:
        lit = (PAPER[2], PAPER[1]) if i == 0 else (DIRT[3], DIRT[2])
        cv.rect(9, 23, 8, 1, lit[0]).rect(8, 15, 1, 7, lit[1]).rect(17, 15, 1, 7, lit[1])
        if i == 0:
            cv.rect(8, 24, 10, 1, lit[1]).rect(7, 13, 12, 1, DIRT[2])
    cv.dots([(4, 43), (5, 43), (6, 42), (5, 44), (19, 44), (9, 35), (9, 36)], GRASS[3])
    return ink(cv)


def coffin() -> Cv:
    """비스듬히 놓인 관. 삼베로 두 번 묶고 이름이 지워진 붉은 명정을 덮었다. 앞에 흰 국화가 놓였다"""
    w, h = 48, 30
    cv = Cv(w, h)
    x, y = mesh(w, h)

    def at(t: float, s: float, down: float = 0) -> tuple[int, int]:
        """t는 머리(앞)에서 발치(뒤)로, s는 왼쪽에서 오른쪽으로, down은 아래로"""
        return round(2 + 31 * t + (13 - 2 * t) * s), round(12 - 9 * t + 4 * s + down)
    n = fbm(x, y + x * 0.29, 15, 1.4, 122, 2)
    wood = [HAIR[0], LACQ[0], ROCK[1], DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
    for poly, base in (((at(0, 1), at(1, 1), at(1, 1, 9), at(0, 1, 12)), 1.7), ((at(0, 0), at(0, 1), at(0, 1, 12), at(0, 0, 12)), 3.0)):
        lay(cv, clean(np.clip(np.floor(base + 0.5 + (n - 0.5) * 1.5), 0, 6)), wood, alpha(Cv(w, h).poly(poly, INK)))
    cv.line([at(0, 1, 4), at(0, 1, 12)], DIRT[2]).line([at(0, 0, 12), at(0, 1, 12)], HAIR[0]).line([at(0, 1, 12), at(1, 1, 9)], HAIR[0])
    # 두꺼운 뚜껑
    cv.poly([at(0, 0), at(0, 1), at(1, 1), at(1, 1, 3), at(0, 1, 3), at(0, 0, 3)], DIRT[1])
    cv.line([at(0, 0, 1), at(0, 1, 1)], DIRT[3]).line([at(0, 1, 1), at(1, 1, 1)], DIRT[2])
    cv.line([at(0, 0, 4), at(0, 1, 4)], HAIR[0]).line([at(0, 1, 4), at(1, 1, 4)], HAIR[0])
    lay(cv, clean((n > 0.62).astype(float), 2), [DIRT[2], DIRT[3]], alpha(Cv(w, h).poly([at(0, 0), at(0, 1), at(1, 1), at(1, 0)], INK)))
    cv.line([at(0, 1), at(0, 0), at(1, 0)], DIRT[4])
    # 명정과 바랜 흰 글씨
    cv.poly([at(0.05, 0.28), at(0.05, 0.75), at(0.95, 0.75), at(0.95, 0.28)], RED[1]).line([at(0.05, 0.28), at(0.95, 0.28)], RED[2])
    for i, t in enumerate((0.16, 0.42, 0.55, 0.82)):
        a, b = at(t, 0.5)
        cv.rect(a - 1, b, 3, 1, IVORY[3 if i < 2 else 2]).px(a, b - 1, IVORY[2])
    # 삼베 끈
    for t in (0.28, 0.69):
        a, b, c = at(t, 0), at(t, 1), at(t, 1, 11 - t * 2)
        cv.line([a, b], PAPER[2], 2).line([(a[0] + 1, a[1] + 1), (b[0], b[1] + 1)], PAPER[0])
        cv.rect(b[0], b[1], 2, c[1] - b[1], PAPER[1]).rect(b[0] + 2, b[1] + 1, 1, c[1] - b[1] - 1, HAIR[0])
        for j in range(b[1] + 1, c[1], 3):
            cv.px(b[0] + j % 2, j, PAPER[0])
    # 시든 흰 국화 두 송이
    cv.line([(24, 27), (33, 25)], LEAF[2]).line([(29, 28), (36, 26)], LEAF[1])
    for a, b in ((19, 23), (25, 24)):
        cv.grid(a, b, [".w.w.", "wwyww", ".wyi.", "i.i.."], {"w": IVORY[3], "i": IVORY[2], "y": BRASS[2]})
    return ink(cv)


def drum() -> Cv:
    cv = Cv(40, 46)
    red = [LACQ[0], LACQ[1], LACQ[2], LACQ[3]]
    # 받침: 두 다리와 가로대
    for x0, x1, k in ((9, 6, 0), (30, 33, 1)):
        cv.poly([(x0 - 1, 24), (x0 + 3, 24), (x1 + 3, 43), (x1 - 1, 43)], red[2 - k])
        cv.line([(x0 - 1, 24), (x1 - 1, 43)], red[3 - k]).line([(x0 + 3, 24), (x1 + 3, 43)], red[0])
        cv.rect(x1 - 4, 42, 11, 3, red[1]).rect(x1 - 4, 42, 10, 1, red[3 - k]).rect(x1 - 4, 44, 11, 1, red[0])
        cv.rect(x1 - 1, 37, 4, 2, TEAL[1 - k]).px(x1 - 1, 37, TEAL[2 - k])
    cv.rect(8, 36, 24, 3, red[1]).rect(8, 36, 24, 1, red[2]).rect(8, 38, 24, 1, red[0])
    cv.poly([(16, 33), (24, 33), (22, 36), (18, 36)], red[2]).line([(16, 33), (24, 33)], TEAL[1])
    # 통. 오른쪽으로 옆면이 보인다
    x, y = mesh(40, 46)
    side = np.hypot((x - 23) / 14.6, (y - 17) / 15.4) < 1
    lay(cv, clean(np.clip(np.floor(2.6 - (y - 17) / 11 + (fbm(x, y, 9, 2, 131, 2) - 0.5) * 2), 0, 3)), red, side)
    cv.dots([(33, 6), (35, 10), (36, 14), (36, 19), (35, 24), (33, 28)], TEAL[1])
    face = np.hypot((x - 18) / 15, (y - 17) / 15.4)
    lay(cv, np.where(x + y < 35, 1, 0), [LACQ[1], LACQ[3]], face < 1)
    n = fbm(x, y, 7, 6, 132, 3)
    skin = face < 0.87
    lay(cv, clean(np.clip(np.floor(2.6 - (x - 18 + y - 17) / 17 + (n - 0.5) * 2.0), 0, 3)), PAPER, skin)
    for k in range(18):
        a = math.tau * k / 18
        px, py = round(18 + 13.9 * math.cos(a)), round(17 + 14.3 * math.sin(a))
        cv.px(px, py, BRASS[3] if px + py < 35 else BRASS[1])
    # 바랜 삼태극
    for k, (c0, c1) in enumerate(((LACQ[2], RED[1]), (TEAL[1], TEAL[0]), (BRASS[1], BRASS[1]))):
        dx, dy = x - 15.5, y - 15.5
        rad = np.hypot(dx, dy)
        turn = (np.arctan2(dy, dx) + rad * 0.30 + 0.5 + k * math.tau / 3) % math.tau
        lay(cv, np.where(n > 0.5, 1, 0), [c0, c1], (rad < 7.6) & (turn < math.tau / 3) & (n > 0.30))
    # 찢어진 자리와 말려 내려온 가죽
    cv.poly([(19, 19), (24, 16), (29, 14), (30, 19), (28, 25), (23, 29), (19, 28), (21, 23)], INK)
    cv.poly([(25, 21), (28, 20), (27, 25), (24, 27)], ROCK[0])
    cv.poly([(19, 19), (21, 23), (20, 28), (17, 34), (14, 32), (15, 26)], PAPER[0]).line([(19, 19), (15, 26), (14, 32)], PAPER[3]).line([(14, 32), (17, 34)], DIRT[1]).line([(18, 23), (16, 30)], PAPER[2])
    cv.line([(19, 19), (24, 16), (29, 14)], PAPER[3]).line([(24, 16), (25, 12), (23, 9)], DIRT[1])
    return ink(cv)


def web() -> Cv:
    """문짝이 빠진 낮은 문틀에 거미가 줄을 쳤다. 바닥에 서는 소품이라 어디 두어도 떠 보이지 않는다"""
    cv = Cv(38, 38)
    wood = [HAIR[0], ROCK[1], DIRT[0], DIRT[1], DIRT[2]]
    tube(cv, [(5, 35, 2.6), (6, 20, 2.3), (7, 4, 2.4)], wood, 140, 1.3)
    tube(cv, [(32, 35, 2.6), (31.5, 22, 2.3), (31, 11, 2.0)], wood, 141, 1.3)
    tube(cv, [(3, 5, 2.0), (18, 7.4, 2.0), (30, 9.4, 1.6)], wood, 142, 1.3)
    cv.dots([(30, 9), (31, 8), (32, 10)], DIRT[3]).line([(7, 2), (7, 4)], DIRT[3])
    turned(cv, 5, [(33, 3.4), (36, 4)], STONE, 143)
    turned(cv, 32, [(33, 3.4), (36, 4)], STONE, 144)
    cv.dots([(3, 34), (4, 34), (34, 35), (6, 4), (13, 5), (14, 5)], GRASS[3])
    ink(cv)
    # 줄은 가늘어야 하므로 외곽선을 두르지 않는다
    c = (18, 20)
    ends = [(9, 9), (18, 10), (28, 12), (29, 21), (29, 31), (18, 34), (8, 31), (8, 20)]
    for k, f in enumerate((0.30, 0.58, 0.86)):
        ring = [(c[0] + (a - c[0]) * f, c[1] + (b - c[1]) * f) for a, b in ends]
        for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
            if (k, i) in ((2, 4), (1, 4), (2, 3)):
                continue  # 뜯겨 나간 칸
            m = ((p[0] + q[0]) / 2 * 0.86 + c[0] * 0.14, (p[1] + q[1]) / 2 * 0.86 + c[1] * 0.14)
            cv.line([(round(a), round(b)) for a, b in (p, m, q)], IVORY[2 if k < 2 else 1])
    for i, e in enumerate(ends):
        if i != 4:
            cv.line([c, e], IVORY[2])
    cv.px(*c, IVORY[3])
    # 뜯긴 자리에 매달린 거미
    cv.line([(24, 15), (24, 22)], IVORY[1])
    return cv.grid(20, 21, ["k.k...k.k", ".k.kkk.k.", "..kbhbk..", "kkkbbbkkk", "..kbrbk..", ".k.kkk.k.", "k.k...k.k"], {"k": INK, "b": HAIR[1], "h": HAIR[3], "r": RED[2]})


def props() -> dict[str, Cv]:
    out = {"statue0": statue(), "bell0": bell(), "talisman0": pillar(), "coffin0": coffin(), "drum0": drum(), "web1": web()}
    return out | {f"lantern{i}": lantern(i) for i in range(3)}


# ---------------------------------------------------------------- 전투 배경

SKY = [NIGHT[0], NIGHT[1], NIGHT[2], STEEL[0]]


def hole_mask() -> np.ndarray:
    """지붕과 벽이 무너져 밖이 내다보이는 자리"""
    edge = [(268, 0), (274, 12), (286, 18), (292, 34), (299, 47), (312, 58), (330, 66), (352, 71), (376, 69), (398, 60), (414, 44), (424, 26), (438, 14), (446, 0)]
    m = alpha(Cv(BW, BH).poly(edge, INK))
    x, y = mesh(BW, BH)
    jx = np.round((fbm(y, y * 0, 4, 9, 900, 2) - 0.5) * 9).astype(int)
    jy = np.round((fbm(x, x * 0, 5, 9, 901, 2) - 0.5) * 9).astype(int)
    xi, yi = np.clip(x.astype(int) + jx, 0, BW - 1), np.clip(y.astype(int) + jy, 0, BH - 1)
    return m[yi, xi]


def fogbank(cv: Cv, base: float, amp: float, wide: float, colors: list[str], seed: int, floor_y: int) -> None:
    """둥근 봉우리가 겹친 안개 띠. 가로 물결로 그리면 호수처럼 보이므로 윗선을 부풀린다"""
    x, y = mesh(BW, BH)
    r = rng(seed)
    for k, c in enumerate(colors):
        line = np.full(BW, float(floor_y))
        at = 250.0
        while at < 470:
            rad = wide * r.uniform(0.6, 1.3)
            peak = base + k * 5 + r.uniform(-amp, amp)
            u = (np.arange(BW) - at) / rad
            line = np.where(np.abs(u) < 1, np.minimum(line, peak + (1 - np.sqrt(np.clip(1 - u * u, 0, 1))) * rad * 0.75), line)
            at += rad * r.uniform(0.7, 1.1)
        lay(cv, x * 0, [c], (y >= np.round(line)[None, :]) & (y < floor_y))


def outside() -> Cv:
    """달 없는 하늘, 먼 산, 안개, 홀로 남은 석탑과 마른 나무"""
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    n = fbm(x, y, 60, 7, 910, 3)
    lay(cv, clean(np.clip(np.floor(y / 24 + (n - 0.5) * 2.2 - 0.2 - np.clip((9 - y) / 4, 0, 2)), 0, 2), 2), SKY)
    for i, (a, b) in enumerate(spots(911, 60, 0, 200, 9)):
        px, py = 262 + a, b // 5
        if py > 2:
            cv.px(px, py, [NIGHT[4], NIGHT[3], NIGHT[3], IVORY[2]][i % 4])
    # 안개에 발이 잠긴 산등성이 두 겹
    for base, amp, cell, c, hi, k in ((44, 40, 34, NIGHT[1], NIGHT[2], 912), (60, 26, 22, NIGHT[1], NIGHT[2], 914)):
        ridge = np.round(base + (fbm(x, x * 0, cell, 9, k, 3) - 0.5) * amp)
        lay(cv, np.where(y < ridge + 1, 1, 0), [c, hi], (y >= ridge) & (y < 104))
        fogbank(cv, base + 9, 2.5, 20, [NIGHT[2], STEEL[0]], k + 1, 104)
    # 석탑
    for w, yy in ((12, 27), (17, 38), (22, 50)):
        cv.poly([(342 - w // 2, yy), (342 + w // 2, yy), (342 + w // 2 + 3, yy + 3), (342 - w // 2 - 3, yy + 3)], HAIR[2])
        cv.rect(342 - w // 2 - 3, yy + 3, w + 7, 1, NIGHT[0]).line([(342 - w // 2, yy), (342, yy)], IVORY[0])
        cv.rect(342 - w // 2 + 1, yy + 4, w - 1, 8, HAIR[1]).rect(342 - w // 2 + 1, yy + 4, 2, 8, HAIR[2]).rect(342 + w // 2 - 3, yy + 4, 3, 8, NIGHT[0])
    cv.rect(341, 18, 2, 9, HAIR[1]).rect(339, 23, 6, 1, HAIR[2]).rect(340, 20, 4, 1, HAIR[2])
    # 마른 나무
    def limb(ax: float, ay: float, deg: float, ln: float, wd: int, k: int) -> None:
        bx, by = ax + ln * math.cos(math.radians(deg)), ay - ln * math.sin(math.radians(deg))
        cv.line([(round(ax), round(ay)), (round(bx), round(by))], NIGHT[0], wd)
        if k:
            r = rng(915, k, int(ax), int(ay))
            limb(bx, by, deg + r.uniform(18, 42), ln * 0.72, max(1, wd - 1), k - 1)
            limb(bx, by, deg - r.uniform(14, 40), ln * 0.74, max(1, wd - 1), k - 1)
    limb(404, 74, 97, 19, 4, 4)
    limb(312, 78, 80, 11, 2, 3)
    # 발치를 덮은 안개
    fogbank(cv, 53, 3, 15, [NIGHT[2], STEEL[0], STEEL[1]], 916, 104)
    return cv


def eaves(cv: Cv) -> None:
    """밤하늘 아래 내려앉은 기와지붕의 끝자락과 서까래 마구리. 위 세 줄은 하늘만 남긴다"""
    cv.rect(0, 0, BW, 18, NIGHT[0])
    x, _ = mesh(BW, 1)
    ridge = np.round(4.6 + (fbm(x, x * 0, 34, 9, 975, 2)[0] - 0.5) * 4).clip(4, 6).astype(int)
    r = rng(976)
    # 기와가 빠져 흙이 드러난 줄
    bare = r.random(BW // 7 + 1) < 0.16
    for i in range(BW):
        p, top = i % 7, int(ridge[i])
        cv.rect(i, top, 1, 1, STEEL[1]).rect(i, top + 1, 1, 1, STEEL[0]).px(i, top + 2, INK)
        c = [STEEL[1], STEEL[0], STEEL[0], INK, NIGHT[1], NIGHT[1], INK][p]
        cv.rect(i, top + 3, 1, 10 - top, HAIR[0] if bare[i // 7] and p < 4 else c)
        if p in (4, 5):
            cv.px(i, 8, STEEL[0])
    cv.rect(0, 12, BW, 6, INK)
    for i in range(0, BW, 7):
        # 막새
        cv.rect(i + 3, 11, 4, 1, STEEL[0])
        if not bare[i // 7]:
            cv.rect(i - 1, 9, 4, 3, STEEL[0]).rect(i - 1, 9, 3, 2, STEEL[1]).px(i - 1, 9, STEEL[2])
    for _ in range(15):
        # 용마루에 돋은 풀
        i = int(r.integers(4, BW - 4))
        cv.line([(i, 6), (i + int(r.integers(-1, 2)), 3)], LEAF[1]).line([(i + 1, 6), (i + 2, 4)], LEAF[0])
    for i in range(-4, BW, 13):
        c = i + round((240 - i) * 0.02)
        cv.rect(c - 1, 12, 7, 5, HAIR[0]).oval(c, 12, 5, 5, LACQ[1]).rect(c + 1, 13, 3, 3, TEAL[0]).px(c + 1, 13, TEAL[1])


def post(cv: Cv, x: int, w: int, y0: int, y1: int, seed: int, warm: float) -> None:
    ramp = [HAIR[0], LACQ[0], LACQ[1], LACQ[2], LACQ[3]]
    grain(cv, x, y0, w, y1 - y0, ramp, seed, True, warm)
    cv.rect(x - 1, y0, 1, y1 - y0, INK).rect(x + w, y0, 1, y1 - y0, INK)
    cv.rect(x - 3, y1 - 4, w + 6, 5, STONE[1]).rect(x - 3, y1 - 4, w + 3, 1, STONE[3]).rect(x - 3, y1 - 3, 6, 3, STONE[2])


def lattice(cv: Cv, x: int, y: int, w: int, h: int, seed: int) -> None:
    """창호지가 찢긴 띠살문 한 짝"""
    r = rng(seed)
    cv.rect(x, y, w, h, LACQ[0]).rect(x, y, w, 1, LACQ[1]).rect(x, y, 1, h, LACQ[1])
    gx, gy = mesh(w - 4, h - 4)
    n = fbm(gx, gy, 5, 6, seed, 2)
    lay(cv, np.where(n > 0.55, 2, np.where(n > 0.42, 1, 0)), [HAIR[0], HAIR[2], IVORY[0]], None, x + 2, y + 2)
    for i in range(x + 4, x + w - 2, 4):
        cv.rect(i, y + 2, 1, h - 4, LACQ[0])
    for band in (0.12, 0.45, 0.8):
        yy = y + round(h * band)
        for k in range(3):
            cv.rect(x + 2, yy + k * 3, w - 4, 1, LACQ[0])
    for _ in range(2):
        i, j = int(r.integers(0, max(1, (w - 6) // 4))), int(r.integers(2, h - 12))
        cv.rect(x + 5 + i * 4, y + j, 3, int(r.integers(4, 9)), INK)


def candle(cv: Cv, x: int, y: int, h: int, lit: bool) -> None:
    """(x, y)는 초 밑동"""
    cv.rect(x - 2, y - 1, 6, 2, BRASS[0]).rect(x - 2, y - 1, 3, 1, BRASS[1])
    cv.rect(x, y - h, 3, h - 1, IVORY[2]).rect(x, y - h, 1, h - 1, IVORY[3]).rect(x + 2, y - h, 1, h - 1, IVORY[1])
    cv.px(x + 1, y - h - 1, INK)
    if lit:
        cv.grid(x - 1, y - h - 7, ["..a..", "..a..", ".ab..", ".aba.", ".bcb.", "..c.."], {"a": FIRE[2], "b": FIRE[3], "c": FIRE[4]})
    else:
        cv.dots([(x + 1, y - h - 2)], FIRE[1]).dots([(x + 1, y - h - 4), (x + 2, y - h - 6), (x + 1, y - h - 8), (x, y - h - 9)], HAIR[3])


def boards(cv: Cv, glow: np.ndarray) -> None:
    """원근으로 깔린 우물마루. 가운데는 틈과 결을 줄인다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    calm = np.clip(1.3 - ((x - 240) / 205) ** 2 - ((y - 182) / 78) ** 2, 0, 1)
    bay_w = 62.0
    bu = u + bay_w / 2
    bay = np.floor(bu / bay_w).astype(int)
    fu = bu - bay * bay_w
    r = rng(930)
    off = r.random(64)
    pl = 9.0
    vv = v + off[bay % 64] * pl
    row = np.floor(vv / pl).astype(int)
    fv = vv - row * pl
    px_v, px_u = (y - 52) ** 2 / 9000, (y - 52) / 100  # 한 단위가 차지하는 화면 픽셀
    tone = rng(931).random((64, 64))[row % 64, bay % 64]
    n = fbm(u, v * 1.0, 26, 2.2, 932, 3)
    # 그늘과 촛불은 널 단위로 떨어진다. 화소 단위로 섞으면 얼룩무늬가 된다
    mid = row * pl - off[bay % 64] * pl + pl / 2
    yc = np.clip(52 + 9000 / np.maximum(v + 9000 / (y - 52 + 1e-6) - mid, 1), HORIZON, BH - 1)
    sx = 240 + bay * bay_w * (yc - 52) / 100
    far = np.clip((np.abs(sx - 240) - 120) / 100, 0, 1.4)
    lit = glow[yc.astype(int), x.astype(int)]
    lev = 2.45 + (tone - 0.5) * (1.1 - calm * 0.75) - far * 0.9 + lit * (0.5 + tone)
    joist = fu * px_u < np.maximum(2.0, 5 * px_u)
    # 먼 가장자리의 비스듬한 선은 점선처럼 부서져 보이므로 지운다
    joist &= np.abs(x - 240) < (y - 84) * 3.4
    lev = np.where(joist, 2.3 - far * 0.9, lev)
    # 나뭇결: 바로 아래 색으로만 드문드문
    streak = np.where(n > 0.63, 1.0, 0.0) * (1 - calm * 0.35)
    thin = np.maximum(1.0, np.abs(x - 240) / np.maximum(y - 52, 1))  # 누운 선도 끊기지 않는 굵기
    gap_v = (fv * px_v < 1.0) & ~joist & (px_v > 0.42)
    gap_u = (np.abs(x - 240) < (y - 84) * 3.4) & ((fu * px_u < thin) | (np.abs(fu * px_u - np.maximum(2.0, 5 * px_u)) < thin / 2))
    lev = np.where(y < 99 + n * 4, lev - 1, lev)
    lev = np.clip(np.floor(np.minimum(lev, 3.9)), 1, 3)
    lev = np.where(gap_v | gap_u, lev - 1, lev)
    ramp = [HAIR[0], HAIR[1], HAIR[2], ROCK[3]]
    lay(cv, lev, ramp, y >= HORIZON)
    # 결은 그 자리 색보다 반 단계만 어둡다
    half = clean(np.where((streak > 0.7) & ~(gap_v | gap_u), 1, 0)) > 0
    lay(cv, clean(np.where(lev >= 2, 1, 0)), [HAIR[0], ROCK[2]], half & (y >= HORIZON) & (lev >= 2))


def left_behind(cv: Cv) -> None:
    """양쪽 마루에 버려진 방석, 꺼진 널, 부적 조각, 마른 잎. 인물이 서는 가운데는 비워 둔다"""
    # 빛바랜 방석
    for px, py, tilt in ((52, 116, 0), (84, 111, 1), (22, 128, 0)):
        cv.oval(px - 13, py - 2, 29, 8, HAIR[0]).oval(px - 14, py - 4, 28, 8, ROCK[1]).oval(px - 14, py - 6, 28, 8, HAIR[2])
        cv.oval(px - 11 + tilt, py - 5, 20, 5, IVORY[0]).rect(px - 2, py - 3, 3, 1, ROCK[1]).line([(px - 8, py - 3), (px - 4, py - 3)], HAIR[2]).line([(px + 3, py - 3), (px + 7, py - 3)], HAIR[2])
    # 꺼진 널 구멍
    for px, py, k in ((62, 211, 1), (418, 226, -1)):
        q = lambda pts: [(px + a * k, py + b) for a, b in pts]
        cv.poly(q([(-24, -6), (16, -6), (12, -3), (20, 0), (14, 5), (-20, 5), (-15, 1), (-27, -2)]), INK)
        cv.poly(q([(-6, -2), (3, -2), (4, 5), (-7, 5)]), ROCK[0]).line(q([(-20, 6), (14, 6)]), ROCK[2])
        cv.line(q([(16, -6), (12, -3), (20, 0), (14, 5)]), ROCK[3]).line(q([(-24, -6), (-27, -2)]), ROCK[3])
        cv.poly(q([(-14, 11), (10, 1), (14, 4), (-9, 15)]), HAIR[0]).poly(q([(-15, 9), (9, -1), (13, 2), (-10, 13)]), ROCK[2]).line(q([(-15, 9), (9, -1)]), ROCK[3])
    # 바닥에 떨어진 부적
    for px, py in ((110, 121), (398, 134), (442, 170), (30, 172)):
        cv.poly([(px, py + 1), (px + 9, py), (px + 11, py + 4), (px + 2, py + 5)], HAIR[0])
        cv.poly([(px, py), (px + 9, py - 1), (px + 11, py + 3), (px + 2, py + 4)], PAPER[0]).line([(px, py), (px + 9, py - 1)], PAPER[1])
        cv.line([(px + 3, py + 2), (px + 8, py + 1)], RED[0])
    r = rng(985)
    for _ in range(26):
        px, py = int(r.integers(6, 470)), int(r.integers(108, 236))
        if abs(px - 240) < 128 - (py - 108) * 0.15:
            continue
        c = [LACQ[2], DIRT[1], LACQ[1]][int(r.integers(0, 3))]
        cv.dots([(px, py), (px + 1, py), (px + 1, py - 1)], c).px(px + 2, py, HAIR[0])


def rubble(cv: Cv, x0: int, x1: int, y0: int, high: float, seed: int, n: int) -> None:
    """깨진 기와와 회벽 조각, 흙이 쌓인 더미"""
    x, y = mesh(BW, BH)
    c, half = (x0 + x1) / 2, (x1 - x0) / 2
    prof = high * np.clip(1 - np.abs((x - c) / half) ** 1.7, 0, 1) * (0.65 + fbm(x, x * 0, 11, 9, seed, 2) * 0.7)
    m = (y > y0 - prof) & (y < y0 + 2) & (np.abs(x - c) < half)
    lay(cv, clean(np.floor(0.4 + (y0 - y) / max(high, 1) + fbm(x, y, 5, 4, seed + 1, 2) * 1.6)), [HAIR[0], ROCK[0], ROCK[1]], m)
    r = rng(seed, 5)
    items = []
    for _ in range(n):
        px = int(r.uniform(x0 + 2, x1 - 8))
        rise = float(prof[0, px])
        items.append((round(y0 - rise * r.uniform(0.0, 1.0)), px, int(r.integers(0, 6))))
    for py, px, k in sorted(items):
        if k < 3:
            # 수키와 조각
            lean = [(8, -2), (9, 1), (7, 3)][k]
            cv.poly([(px, py - 3), (px + lean[0], py - 3 + lean[1]), (px + lean[0], py + lean[1]), (px, py)], STEEL[0])
            cv.line([(px, py - 3), (px + lean[0], py - 3 + lean[1])], STEEL[1]).line([(px, py), (px + lean[0], py + lean[1])], INK).px(px, py - 1, INK).px(px, py - 2, INK)
        elif k < 5:
            cv.poly([(px, py), (px + 2, py - 4), (px + 7, py - 3), (px + 8, py)], HAIR[2]).line([(px + 2, py - 4), (px + 6, py - 3)], IVORY[0]).line([(px, py), (px + 8, py)], INK)
        else:
            cv.line([(px, py), (px + 10, py - 5)], LACQ[0], 2).line([(px, py - 1), (px + 10, py - 6)], LACQ[2])


def bg() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    hole = hole_mask()
    glow = glow_at([(204, 66, 78, 1.7), (278, 72, 40, 0.5), (60, 60, 60, 0.2)])

    # 회벽
    n, s = fbm(x, y, 20, 14, 940, 3), fbm(x, y * 0.15, 5, 9, 941, 2)
    lev = 1.35 + (n - 0.5) * 2.0 + (s - 0.5) * 1.0 + glow - np.clip((34 - y) / 26, 0, 1) - np.clip((y - 78) / 20, 0, 1) * 0.8
    lay(cv, clean(np.clip(np.floor(lev), 0, 4), 3), [HAIR[0], HAIR[1], HAIR[2], IVORY[0], IVORY[1]], y < 102)
    # 금 간 자리
    for pts in ([(146, 40), (151, 47), (148, 54), (156, 61), (154, 68)], [(151, 47), (158, 45)], [(156, 61), (162, 63)],
                [(16, 36), (22, 45), (19, 54), (26, 62)], [(462, 38), (455, 47), (459, 57), (452, 66)], [(455, 47), (449, 50)]):
        cv.line(pts, HAIR[0])
    lattice(cv, 52, 38, 30, 60, 950)
    lattice(cv, 84, 38, 30, 60, 951)
    # 경첩이 빠져 기운 문짝 뒤 어둠
    cv.poly([(110, 38), (116, 38), (116, 98), (104, 98)], INK)
    for i, (px, py, old) in enumerate(((141, 71, True), (163, 44, False), (172, 47, True), (428, 60, False), (438, 64, True))):
        charm(cv, px, py, i, old)

    # 후불탱화: 색이 날아간 걸개그림
    cv.rect(203, 20, 74, 70, HAIR[0]).rect(205, 22, 70, 66, LACQ[0])
    pn = fbm(x, y, 9, 8, 942, 3)
    inside = (x >= 208) & (x < 272) & (y >= 25) & (y < 88)
    lay(cv, clean(np.floor(pn * 3.2 - 0.3 + glow * 0.5)), [HAIR[0], ROCK[0], ROCK[1], LACQ[1]], inside)
    for rad, c in ((30, BRASS[0]), (28, TEAL[0]), (20, BRASS[0])):
        ring = np.abs(np.hypot(x - 240, y - 58) - rad) < 0.7
        lay(cv, x * 0, [c], ring & inside & (pn > 0.4))
    cv.rect(203, 18, 74, 2, LACQ[2]).rect(201, 18, 2, 3, BRASS[1]).rect(277, 18, 2, 3, BRASS[1])
    # 불단
    for x0, y0, w, h in ((206, 80, 68, 9), (196, 88, 88, 11)):
        cv.rect(x0, y0, w, h, LACQ[1]).rect(x0, y0, w, 2, LACQ[3]).rect(x0, y0 + 2, w, 1, INK).rect(x0, y0 + h - 1, w, 1, INK)
        k = (w - 4) // 12
        for i in range(k):
            bx = x0 + 3 + i * 12
            cv.rect(bx, y0 + 4, 9, h - 6, LACQ[0]).rect(bx, y0 + 4, 9, 1, LACQ[2] if i < k / 2 else LACQ[1])
            cv.rect(bx + 3, y0 + 5 + (h > 9), 3, 2, TEAL[1] if i < k / 2 else TEAL[0]).px(bx + 4, y0 + 5 + (h > 9), BRASS[1])
    one = Cv(60, 48)
    buddha(one, 30, 40, [HAIR[0], ROCK[0], ROCK[1], BRASS[0], BRASS[1], BRASS[1]], HAIR[0])
    petals(one, 30, 40, 16, 7, [HAIR[0], LACQ[0], LACQ[1], BRASS[0], BRASS[1], BRASS[2]], True)
    cv.paste(one.outline(), 210, 36)
    candle(cv, 200, 89, 13, True)
    candle(cv, 212, 81, 7, True)
    candle(cv, 278, 89, 9, False)

    # 기둥, 창방, 서까래
    for px, w, seed, warm in ((22, 12, 960, -0.9), (116, 13, 961, -0.3), (182, 13, 962, 0.5), (454, 12, 964, -1.0)):
        post(cv, px, w, 24, 99, seed, warm)
    grain(cv, 0, 18, BW, 9, [HAIR[0], LACQ[0], LACQ[1], LACQ[1], LACQ[2]], 965, False, -0.2, glow[18:27] * 0.4)
    eaves(cv)
    cv.rect(0, 27, BW, 1, INK)
    for px in (22, 116, 182, 296, 384, 454):
        for d, c in ((-9, TEAL[0]), (13, TEAL[0]), (-5, TEAL[1]), (10, TEAL[1])):
            cv.rect(px + d, 19, 4, 7, c)
        cv.rect(px - 1, 19, 1, 7, BRASS[0]).rect(px + 14, 19, 1, 7, BRASS[0])

    # 무너진 자리: 밖을 얹고 벽 두께와 부러진 나무를 두른다
    out = outside()
    a = np.array(out.im)
    a[~hole] = 0
    cv.paste(Image.fromarray(a, "RGBA"), 0, 0)
    near = np.zeros_like(hole)
    for dx, dy in ((2, 0), (1, 1), (0, 2), (-1, 1), (-2, 0), (1, 0), (0, 1), (-1, 0)):
        near |= np.roll(np.roll(hole, dx, 1), dy, 0)
    rimm = near & ~hole & (y > 3) & (y < 99)
    lay(cv, np.where(np.roll(hole, 1, 0), 1, 0), [ROCK[1], IVORY[0]], rimm & (y > 26))
    lay(cv, x * 0, [DIRT[0]], rimm & (y <= 26))
    # 허물어진 벽 속의 외가지
    for i, px in enumerate((303, 318, 334, 366, 390, 408)):
        ty = int(np.nonzero(hole[:, px])[0].max()) if hole[:, px].any() else 40
        cv.line([(px, ty + 4), (px + (-1) ** i, ty - 4 - i % 3 * 3)], ROCK[1], 2).line([(px - 1, ty + 3), (px - 1 + (-1) ** i, ty - 4 - i % 3 * 3)], DIRT[1])
    # 부러진 기둥 둘
    for px, ty, seed in ((292, 41, 963), (384, 50, 966)):
        post(cv, px, 13, ty, 99, seed, -0.4)
        for i, d in enumerate((6, 3, 5, 0, 2, 7, 4, 1, 5, 8, 6, 9, 10)):
            cv.rect(px + i, ty - 1, 1, d + 1, None)
            src = out.im.getpixel((px + i, ty)) if hole[ty, px + i] else (36, 28, 28, 255)
            for j in range(ty - 1, ty + d):
                cv.px(px + i, j, out.im.getpixel((px + i, j)) if hole[j, px + i] else src)
            cv.px(px + i, ty + d, DIRT[2] if i < 7 else DIRT[0]).px(px + i, ty + d + 1, DIRT[1] if i < 7 else LACQ[0])
    # 끝이 부러져 하늘로 내민 서까래
    for (ax, ay), (bx, by) in (((262, 8), (281, 13)), ((262, 13), (276, 20)), ((268, 21), (296, 28)), ((452, 8), (430, 13)), ((452, 20), (420, 27))):
        cv.line([(ax, ay), (bx, by)], INK, 6).line([(ax, ay), (bx, by)], LACQ[1], 4).line([(ax, ay - 1), (bx, by - 1)], LACQ[2]).line([(bx, by - 1), (bx, by + 1)], DIRT[2])

    # 마루와 잔해
    boards(cv, glow_at([(212, 98, 62, 1.3)]))
    left_behind(cv)
    # 비껴 쓰러진 들보
    beam = Cv(BW, BH)
    beam.poly([(428, 38), (432, 41), (435, 39), (439, 44), (376, 101), (366, 97)], LACQ[0])
    beam.poly([(428, 38), (434, 42), (372, 99), (366, 97)], LACQ[1])
    for (a, b), ln in (((426, 41), 14), ((406, 60), 8), ((396, 69), 22)):
        beam.line([(a, b), (a - ln, b + round(ln * 0.92))], LACQ[2])
    beam.line([(420, 53), (402, 70)], ROCK[0]).line([(396, 78), (380, 93)], ROCK[0]).line([(414, 56), (408, 62)], HAIR[2])
    beam.line([(428, 38), (432, 41), (435, 39), (439, 44)], DIRT[2]).dots([(430, 41), (436, 43), (433, 44)], DIRT[1])
    beam.poly([(415, 50), (419, 46), (427, 54), (423, 58)], TEAL[0]).poly([(407, 57), (411, 53), (419, 61), (415, 65)], TEAL[0])
    cv.paste(beam.outline(), 0, 0)
    rubble(cv, 296, 452, 103, 15, 980, 46)
    rubble(cv, 4, 48, 102, 5, 982, 7)
    return cv


# ---------------------------------------------------------------- 예시 지도, 전투 장면, 검사

def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 18x13칸 지도"""
    plan = ["##################", "##################", "######......######", "#####........#####", "##..............##", "##...............#",
            "#......###.......#", "#......###.......#", "#................#", "##..............##", "###....##.....####", "####..###....#####", "##################"]
    ch, cw = len(plan), len(plan[0])
    cv = Cv(cw * T, ch * T)
    r = rng(995)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or plan[j][i] == "#"
    shade = Image.new("RGBA", (cv.w, cv.h), (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = "hbase" if not solid(i, j + 1) else "hface" if not solid(i, j + 2) else "htop"
                name += str(r.integers(2 if name == "htop" else 3))
            else:
                name = f"hextra{r.integers(2)}" if r.random() < 0.07 else f"hfloor{r.integers(6)}"
            cv.paste(ts[name], i * T, j * T)
            if not solid(i, j):
                if solid(i, j - 1):
                    shade.paste((24, 16, 16, 82), (i * T, j * T, i * T + T, j * T + 5))
                if solid(i - 1, j):
                    shade.paste((24, 16, 16, 82), (i * T, j * T, i * T + 2, j * T + T))
    cv.im.alpha_composite(shade)
    hero = Image.open(OUT / "heroes_field.png").convert("RGBA").crop((0, 0, 48, 48))
    old = Image.open(OUT / "props.png").convert("RGBA")
    put = [("statue0", 9, 3), ("lantern0", 7, 3), ("lantern1", 11, 3), ("talisman0", 4, 5), ("bell0", 14, 5), ("coffin0", 4, 9), ("drum0", 12, 7),
           ("web1", 2, 6), ("lantern2", 15, 9), ("shrine", 7, 9), ("hero", 11, 9), ("coffin0", 10, 11), ("talisman0", 13, 10)]
    for name, i, j in sorted(put, key=lambda q: q[2]):
        p = hero if name == "hero" else old.crop((0, 0, 96, 112)) if name == "shrine" else ps[name].im
        fy = j * T + T - 2 + (3 if name == "hero" else 0)
        cv.paste(p, i * T + T // 2 - p.width // 2, fy - p.height)
    return cv


def fight(back: Cv) -> Cv:
    """전투 장면처럼 인물을 세운 그림"""
    cv = back.copy()
    heroes = Image.open(OUT / "heroes_battle.png").convert("RGBA")
    for row, (fx, fy) in enumerate(((206, 176), (200, 222), (140, 166), (134, 212))):
        cv.paste(heroes.crop((0, row * 64, 64, row * 64 + 64)), fx - 32, fy - 60)
    names = ["mob_egg", "mob_maiden", "mob_shade", "mob_egg"]
    mobs = Image.open(OUT / "mobs.png").convert("RGBA")
    for i, (fx, fy) in enumerate(((276, 176), (336, 166), (284, 222), (346, 212))):
        f, h = OUT / f"{names[i]}.png", 72 if names[i] == "mob_shade" else 48
        one = Image.open(f).convert("RGBA").crop((0, 0, 48, h)) if f.exists() else mobs.crop((0, i * 48, 48, i * 48 + 48))
        cv.paste(one, fx - 24, fy + 3 - one.height)
    return cv


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError("bg_haunt: 빈 픽셀 또는 크기 오류")
    flat_top(back, "bg_haunt")
    tim, tpos = atlas(ts, width=199, pad=1)
    pim, ppos = atlas(ps, width=256, pad=1)
    for im, n in ((tim, "tiles_haunt"), (pim, "props_haunt"), (back.im, "bg_haunt")):
        check(im, n)
    save(tim, "tiles_haunt.png", tpos)
    save(pim, "props_haunt.png", ppos)
    save(back.im, "bg_haunt.png")
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles_haunt.png", 6, bg="#ffffff")
        preview(pim, out / "props_haunt.png", 6, bg=HAIR[2])
        preview(back.im, out / "bg_haunt.png", 3)
        preview(fight(back).im, out / "fight_haunt.png", 3)
        preview(demo(ts, ps).im, out / "map_haunt.png", 3)


if __name__ == "__main__":
    main()
