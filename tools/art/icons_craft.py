"""몹의 재료와, 그것으로 만든 버릇이 깃든 장비의 아이콘(icons6.png).

실행: python3 tools/art/icons_craft.py [--preview 폴더]
"""
from __future__ import annotations

import sys
from collections.abc import Callable, Sequence
from pathlib import Path

import numpy as np
from PIL import Image

from boss_kit import Big
from icons_tales import blob, check, close, part, slab
from mob_kit import WHITE, Pt, Ramp, along, paint
from pix import INK, PAL, Cv, atlas, preview, save
from ui import layer

P = PAL
IV, BRASS, RED, BLUE, ROSE, DIRT = P["ivory"], P["brass"], P["red"], P["blue"], P["rose"], P["dirt"]
STEEL, PAPER, HAIR, NIGHT = P["steel"], P["paper"], P["hair"], P["night"]
FOX, HEAL, FIRE, ROCK, TEAL, WATER, PURPLE = P["fox"], P["heal"], P["fire"], P["rock"], P["teal"], P["water"], P["purple"]
GLOW = P["glow"][0]

# 버릇마다 한 벌씩 쓰는 색
GOLD = [FOX[1], FOX[2], FIRE[3], BRASS[3]]
SOOT = [INK, HAIR[0], HAIR[1], HAIR[2]]
NEEDLE = [STEEL[2], STEEL[3], STEEL[4], WHITE]
WING = [STEEL[2], STEEL[3], STEEL[4], WHITE]
JET = [NIGHT[1], BLUE[0], BLUE[1], BLUE[2]]
SNOW = [STEEL[3], STEEL[4], WHITE]
PINK = [ROSE[0], ROSE[1], ROSE[2], GLOW]
SADDLE = [ROSE[2], GLOW, WHITE]
MUD = [ROCK[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
BARBEL = [BRASS[1], BRASS[2], BRASS[3]]
GORE = [PURPLE[0], PURPLE[1], RED[0], ROSE[0], ROSE[1]]
SHELL = [TEAL[0], HEAL[0], HEAL[1], HEAL[2], HEAL[3]]
PLATE = [TEAL[0], TEAL[0], HEAL[0], HEAL[1], HEAL[2]]  # 옷에 붙인 딱지. 짙어야 흰 윤기가 산다
AMBER = [FOX[0], FOX[1], FOX[2], FOX[3]]
WOOD = [DIRT[0], DIRT[1], DIRT[2], DIRT[4]]


# ---------- 함께 쓰는 붓 ----------

def tilt(deg: float = 45) -> Big:
    """무기는 (0, 0)을 가운데로 세워 그리고 통째로 기울인다. 위가 날끝이다"""
    a = Big(24, 24)
    a.pose(deg, (0, 0), (11.5, 11.5))
    return a


def striped(a: Big, pts: Sequence[Pt], rr: Sequence[float], one: Ramp, two: Ramp, cuts: Sequence[tuple[float, float]]) -> np.ndarray:
    """길이를 따라 두 색이 번갈아 도는 마디. cuts는 둘째 색의 구간(0~1)"""
    m = part(a, pts, rr, one)
    _, t = along(a, pts, rr)
    on = np.zeros_like(m)
    for lo, hi in cuts:
        on |= (t >= lo) & (t < hi)
    a.limb(pts, rr, two, clip=m & on)
    return m


def ringed(a: Big, pts: Sequence[Pt], rr: Sequence[float], ramp: Ramp, at: Sequence[float], c: str, w: float = 0.03) -> np.ndarray:
    """고리 골이 팬 마디"""
    m = part(a, pts, rr, ramp)
    _, t = along(a, pts, rr)
    for k in at:
        paint(a, m & (abs(t - k) < w), c)
    return m


def tipped(a: Big, pts: Sequence[Pt], rr: Sequence[float], ramp: Ramp, end: Ramp, cut: float) -> np.ndarray:
    """끝만 색이 다른 깃이나 털"""
    m = part(a, pts, rr, ramp)
    _, t = along(a, pts, rr)
    a.limb(pts, rr, end, clip=m & (t > cut))
    return m


def bead(a: Big, x: float, y: float, r: float = 2.4) -> None:
    """까치가 물어 온 놋쇠 구슬"""
    blob(a, x, y, r, r, BRASS, bias=0.1)
    i, j = a.ip(x, y)
    a.cv.px(i - 1, j - 1, WHITE)


def sucker(a: Big, x: float, y: float, r: float, ry: float | None = None) -> None:
    """거머리의 빨판. 도톰한 테 안쪽이 어둡게 꺼진다"""
    ry = ry or r
    blob(a, x, y, r, ry, [ROSE[0], ROSE[1], ROSE[2]], bias=0.1)
    a.ell(x, y, r * 0.62, ry * 0.62, [RED[0]])
    a.ell(x, y, r * 0.4, ry * 0.4, [PURPLE[0]])


def dimples(c: Cv, pts: Sequence[tuple[int, int]]) -> None:
    """작은 빨판 무늬. (x, y)는 왼쪽 위"""
    for x, y in pts:
        c.grid(x, y, ["RRr", "Rkr", "rrq"], {"R": ROSE[2], "r": ROSE[1], "q": ROSE[0], "k": INK})


def stitch(c: Cv, pts: Sequence[tuple[int, int]]) -> None:
    """꿰맨 실땀. (x, y)에서 오른쪽 위로 석 점"""
    for x, y in pts:
        c.dots([(x, y), (x + 1, y - 1), (x + 2, y - 2)], IV[3])


def scale_at(x: int, y: int) -> int | None:
    """끝이 뾰족한 딱지를 엇갈려 붙인 비늘. 색 단계를 돌려준다. 테는 None, 윤기는 5"""
    j, k = divmod(y, 4)
    m = (min(x, 23 - x) + (j % 2) * 3) % 6
    ch = ("344321", "354321", "k332k3", "4k2k33")[k][m]
    return None if ch == "k" else int(ch)


def coat(rows: Sequence[str], top: int, ramp: Ramp, **extra: str) -> Cv:
    """옷의 왼쪽 반을 받아 오른쪽까지 만든다. 숫자는 색 단계이고 오른쪽 반은 한 단계 그늘진다.
    s는 비늘, 대문자는 소문자의 그늘 색이다"""
    c = Cv(24, 24)
    for j, row in enumerate(rows):
        assert len(row) == 11, f"반쪽 너비가 11이 아니다: {row}"
        for i, ch in enumerate(row):
            for x, dark in ((1 + i, 0), (22 - i, 1)):
                y = top + j
                if ch == ".":
                    continue
                if ch == "k":
                    c.px(x, y, INK)
                elif ch == "s":
                    v = scale_at(x, y)
                    c.px(x, y, INK if v is None else WHITE if v == 5 else ramp[max(0, v - dark)])
                elif ch.isdigit():
                    c.px(x, y, ramp[max(0, int(ch) - dark)])
                else:
                    c.px(x, y, extra[ch.upper() if dark and ch.upper() in extra else ch])
    return c


def dress(c: Cv) -> Big:
    """글자 지도로 찍은 옷 위에 붓을 더 대려고 옮긴다"""
    a = Big(24, 24)
    a.cv.paste(c, 0, 0)
    return a


# ---------- 재료 ----------

def mat_sting() -> Cv:
    """말벌의 꽁무니와 침"""
    a = Big(24, 24)
    part(a, [(8.6, 15.4), (5, 18.6), (2, 21.6)], [1.9, 1.2, 0.4], NEEDLE)
    striped(a, [(18.6, 4.6), (16.4, 8.4), (12, 12.4), (8, 16)], [3.6, 5.4, 4.6, 2], GOLD, SOOT, [(0.12, 0.3), (0.48, 0.66), (0.84, 1.01)])
    return close(a)


def mat_steal() -> Cv:
    """까치의 꽁지깃"""
    a = tilt(40)
    m = a.shape([(0, 9), (-2.6, 6), (-4, 0), (-4, -6), (-2.4, -11), (0.6, -13.4), (3, -10.6), (4, -4), (3.4, 3), (2, 7)])
    a.puff(m, JET, 3.4, bias=0.05)
    tip = m & a.poly_mask([(-9, -5), (0, -8), (9, -5), (9, -20), (-9, -20)])
    a.puff(tip, SNOW, 3, bias=0.1)
    part(a, [(0, 13.4), (0, 8)], [0.8, 1], IV[1:])
    a.line([(0, 9), (0, -10)], IV[3])
    # 깃가지가 벌어진 틈
    for q in ([(-5, 1), (-2, 3)], [(5, -2), (2, 0.4)]):
        paint(a, a.wedge(q, 0.9) & m, INK)
    return close(a)


def mat_halve() -> Cv:
    """잘린 지렁이 토막. 꼬리 쪽은 뾰족하고 잘린 쪽은 속이 보인다"""
    a = Big(24, 24)
    ringed(a, [(2.6, 9.6), (4.4, 15.4), (9.4, 18), (14, 14.4), (17.4, 7.4)], [1.2, 3.4, 4.4, 4.7, 4.6], PINK, (0.2, 0.32, 0.44, 0.56, 0.68, 0.8), ROSE[0], 0.018)
    a.ell(17.8, 6.4, 4.8, 3, [ROSE[2]], rot=24, sep=INK, full=True)
    a.ell(17.8, 6.4, 3.4, 1.9, [RED[1]], rot=24)
    a.ell(17.8, 6.4, 1.6, 0.8, [RED[3]], rot=24)
    return close(a)


def drop(c: Cv, x: int, y: int) -> None:
    """물방울. (x, y)는 왼쪽 위"""
    c.grid(x, y, ["..k..", ".kwk.", ".kbk.", "kwbbk", "kwbdk", "kbddk", ".kkk."], {"k": INK, "w": WHITE, "b": WATER[4], "d": WATER[3]})


def mat_slick() -> Cv:
    """실로 묶은 미꾸라지 수염 두 가닥"""
    a = Big(24, 24)
    part(a, [(3, 20.6), (6, 15), (5.6, 8), (9.6, 2.8), (14, 4.4), (12.4, 7.4)], [1.6, 1.6, 1.4, 1.2, 0.9, 0.5], BARBEL)
    part(a, [(3.4, 21), (9, 17), (13.6, 12), (19, 11), (20.6, 15), (17.6, 15.6)], [1.6, 1.6, 1.4, 1.2, 0.9, 0.5], BARBEL)
    part(a, [(4.4, 16.6), (7.6, 19.4)], [1.1, 1.1], TEAL[1:])
    drop(a.cv, 8, 7)
    drop(a.cv, 12, 16)
    drop(a.cv, 17, 1)
    return close(a)


def mat_mend() -> Cv:
    """거머리의 빨판"""
    a = Big(24, 24)
    blob(a, 11.5, 11.5, 10.2, 10.2, [RED[0], ROSE[0], ROSE[1], ROSE[2]], bias=0.05)
    # 테를 도는 주름
    for i in range(14):
        t = np.pi * 2 * (i + 0.5) / 14
        x, y = np.cos(t), np.sin(t)
        a.line([(11.5 + x * 8, 11.5 + y * 8), (11.5 + x * 9.6, 11.5 + y * 9.6)], RED[0])
    blob(a, 11.5, 11.5, 6.4, 6.4, [RED[0], RED[1]], bias=-0.2)
    a.ell(12, 12, 3.6, 3.6, [INK])
    # 안쪽을 도는 잔이빨
    for i in range(8):
        t = np.pi * 2 * i / 8
        x, y = round(11.5 + np.cos(t) * 4.4), round(11.5 + np.sin(t) * 4.4)
        a.cv.px(x, y, IV[3])
    a.cv.rect(5, 5, 2, 1, WHITE).px(5, 6, WHITE)
    return close(a)


def mat_husk() -> Cv:
    """풍뎅이의 딱지날개 한 쪽. 밑으로 속날개가 비어져 나왔다"""
    a = tilt(24)
    w = slab(a, [(1, -5), (8, -3.4), (11.4, 1.6), (11.4, 7.4), (7, 8.4), (1, 4)], WING[1:], 4, bias=0.15)
    a.line([(2, -1), (6, 3), (8.6, 8)], STEEL[2], w)
    a.line([(5, -2), (10.4, 4)], STEEL[2], w)
    m = a.shape([(-6, -6), (-3.4, -10.4), (1, -11.4), (5.4, -9.4), (6.6, -4.6), (4.4, 1.4), (0, 7), (-4, 12.6), (-5.4, 6), (-6, 0)])
    a.puff(m, SHELL, 6, sep=INK, full=True, bias=-0.04)
    a.line([(-2, -11), (-3.6, 8)], HEAL[0], m)
    paint(a, m & a.wedge([(-6, -7), (-6.2, 0), (-5.4, 6), (-4, 12)], 0.8, 0.8), AMBER[2])
    a.limb([(3.4, -7.4), (3.6, -3)], [1.1, 0.8], [WHITE], clip=m)
    return close(a)


# ---------- 무기: 침 ----------

WINGLET = [
    ".s...",
    "sws..",
    "swts.",
    "swwt.",
    ".swts",
    ".swwt",
    "..sts",
    "...st",
]


def wings(a: Big, x: int, y: int) -> None:
    """코등이 자리에 펼친 말벌의 날개. (x, y)는 왼쪽 날개의 왼쪽 위이고, 오른쪽은 칼 축을 거울로 삼아 뒤집는다"""
    lg = {"s": STEEL[4], "w": WHITE, "t": STEEL[3]}
    for turn in (False, True):
        b = Cv(24, 24)
        for j, row in enumerate(WINGLET):
            for i, ch in enumerate(row):
                if ch in lg:
                    u, v = x + i, y + j
                    b.px(*((23 - v, 23 - u) if turn else (u, v)), lg[ch])
        layer(a.cv, b)


def grip(a: Big, v0: float, v1: float, ramp: Ramp, lace: str, r: float = 1.2) -> None:
    """끈을 감은 손잡이"""
    ringed(a, [(0, v0), (0, v1)], [r, r], ramp, (0.25, 0.55, 0.85), lace, 0.07)


def sting_sword() -> Cv:
    a = tilt()
    wings(a, 4, 9)
    grip(a, 13.4, 8.4, SOOT[1:], GOLD[1])
    part(a, [(0, 1), (0, -7), (0, -14)], [1.9, 1.6, 0.4], NEEDLE)
    a.line([(0, 0), (0, -11)], STEEL[2])
    striped(a, [(0, 8), (0, 4), (0, -2.4)], [2, 2.5, 1.9], GOLD, SOOT, [(0.18, 0.4), (0.62, 0.84)])
    return close(a)


def sting_dagger() -> Cv:
    a = tilt()
    grip(a, 12.8, 7, SOOT[1:], GOLD[1])
    # 다리 가시 둘로 된 코등이. 날개를 단 칼과 윤곽이 갈린다
    for s in (-1, 1):
        part(a, [(s * 1, 4.6), (s * 4.6, 4.8), (s * 6.8, 1)], [1.4, 1.4, 0.4], SOOT[1:])
    m = a.shape([(-2.4, 3), (-3.2, -1.4), (-3.2, -6), (-1.4, -13), (1.6, -8), (2.8, -2.4), (2.4, 3)])
    a.puff(m, NEEDLE, 2.8, sep=INK, full=True)
    a.line([(0, 2), (-0.4, -4), (-1, -9)], STEEL[2], m)
    striped(a, [(0, 7), (0, 2.4)], [1.9, 2.5], GOLD, SOOT, [(0.34, 0.68)])
    return close(a)


def sting_staff() -> Cv:
    a = tilt()
    ringed(a, [(0, 13.4), (0, 0)], [1.2, 1.2], WOOD, (0.7, 0.8), GOLD[2], 0.03)
    part(a, [(-5.4, -6), (-7.4, -3), (-7.4, 2)], [1.8, 1.4, 0.4], NEEDLE)
    striped(a, [(0, 1), (3, -4.4), (1, -8.8), (-3.4, -8.8), (-5.8, -6)], [1.8, 2.8, 3, 2.5, 1.8], GOLD, SOOT, [(0.16, 0.32), (0.5, 0.66), (0.84, 1.01)])
    return close(a)


def handle(a: Big, ramp: Ramp, cap: Ramp) -> None:
    """불진의 자루. 오른쪽 아래에서 왼쪽 위로 선다"""
    part(a, [(20.6, 21), (12, 6.4)], [1.3, 1.3], ramp)
    part(a, [(20.6, 21), (19.8, 19.6)], [1.4, 1.4], cap)


def sting_whisk() -> Cv:
    a = Big(24, 24)
    part(a, [(20.6, 21), (13, 7.6)], [1.3, 1.3], [HAIR[1], HAIR[2], HAIR[3]])
    part(a, [(20.6, 21), (19.8, 19.6)], [1.4, 1.4], GOLD)
    # 털 한 뭉치가 침 하나로 모인다
    part(a, [(4.8, 13), (5.2, 17), (7.6, 22)], [2.4, 2.1, 0.4], NEEDLE)
    m = a.shape([(13, 2.4), (8, 1.4), (3.4, 4), (1.4, 9), (2, 13), (4.8, 16), (7.8, 13), (9, 10), (13, 7)])
    a.puff(m, GOLD, 4, sep=INK, full=True)
    for q in ([(10, 3.4), (5.4, 6), (4, 11), (4.6, 17)], [(11, 5.4), (7.4, 8), (6.4, 12), (6, 17)]):
        a.line(q, SOOT[1], m)
    striped(a, [(14.6, 9.4), (12.8, 6), (10.6, 4)], [1.8, 2.5, 2.4], GOLD, SOOT, [(0.24, 0.46), (0.72, 0.92)])
    return close(a)


# ---------- 무기: 도둑 ----------

def plume(a: Big, pts: Sequence[Pt], r: float = 1.7) -> None:
    """코등이에 꽂은 흰 깃"""
    part(a, pts, [0.8, r, 0.5], SNOW)


def steal_sword() -> Cv:
    a = tilt()
    grip(a, 13.4, 9.6, NIGHT[2:], IV[2])
    # 배는 곧고 등은 깃가지처럼 두 군데가 벌어진다
    m = a.shape([(1.8, 8), (2.2, 0), (2, -7), (0.6, -14.4), (-1.6, -9), (-2.2, -4), (-2.2, 8)], False)
    a.puff(m, JET, 2.4, sep=INK, full=True)
    a.puff(m & a.poly_mask([(-9, -7), (9, -9), (9, -20), (-9, -20)]), SNOW, 2, bias=0.2)
    a.line([(1.6, 7), (1.8, 0), (1.4, -7)], BLUE[3], m)
    for v in (-2.6, 2.6):
        paint(a, a.wedge([(-3, v - 1.6), (0.2, v + 1)], 0.8) & m, INK)
    plume(a, [(-0.6, 8), (-3.6, 6.6), (-6, 8.6)], 1.5)
    plume(a, [(0.6, 8), (3.4, 7.2), (5, 9.2)], 1.3)
    bead(a, 0, 8.2, 1.9)
    return close(a)


def steal_dagger() -> Cv:
    a = tilt()
    grip(a, 12.6, 7, NIGHT[2:], IV[2])
    # 부리처럼 끝이 굽는다
    m = a.shape([(-2.2, 5), (3, 5), (4.8, 0.6), (3.8, -4.4), (0, -8), (-5, -8.8), (-2.2, -4.4), (-2.4, 1)])
    a.puff(m, JET, 3.4, sep=INK, full=True)
    a.puff(m & a.poly_mask([(-9, -2.4), (3, -8.4), (3, -20), (-12, -20)]), SNOW, 2, bias=0.2)
    a.line([(3, 4), (4.4, 0), (3.2, -4.6)], BLUE[3], m)
    plume(a, [(0.6, 5.6), (4, 4.6), (6.4, 6.4)])
    plume(a, [(-0.6, 5.6), (-4, 4.6), (-6.4, 6.4)])
    bead(a, 0, 5.6, 2.1)
    return close(a)


def steal_staff() -> Cv:
    a = tilt()
    part(a, [(0, 13.4), (0, -1)], [1.2, 1.2], NIGHT[2:])
    # 구슬을 감싸 쥔 두 날개
    for s in (-1, 1):
        tipped(a, [(s * 0.6, 1), (s * 5, 0), (s * 8.6, -3.4)], [1.2, 2, 0.6], JET, SNOW, 0.6)
        tipped(a, [(s * 0.6, 0), (s * 4.6, -3.6), (s * 5.4, -9)], [1.2, 2.2, 0.6], JET, SNOW, 0.6)
    bead(a, 0, -4.4, 2.9)
    return close(a)


def steal_whisk() -> Cv:
    a = Big(24, 24)
    handle(a, NIGHT[2:], IV[1:])
    for pts, r in (([(11, 4), (5.6, 3.4), (2.8, 9), (3, 21)], 2.2), ([(12, 6), (11.6, 9), (11.6, 13), (12.8, 18)], 1.8), ([(11, 5), (8, 7.4), (7, 13), (8, 21.6)], 2.2)):
        rr = [1.6, r, r, 0.6]
        m = tipped(a, pts, rr, JET, SNOW, 0.66)
        a.line(pts[1:3], BLUE[3], m)
    bead(a, 12, 5.4, 2.7)
    return close(a)


# ---------- 무기: 갈라짐 ----------

def saddle(a: Big, v: float, w: float = 2.8, r: float = 1.7) -> None:
    """지렁이의 흰 띠를 닮은 코등이"""
    part(a, [(-w, v), (w, v)], [r, r], SADDLE)


def halve_sword() -> Cv:
    a = tilt()
    ringed(a, [(0, 13.4), (0, 7)], [1.3, 1.3], PINK[:3], (0.2, 0.45, 0.7), ROSE[0], 0.06)
    prongs(a, [(0.9, 1), (1.7, -3), (2.7, -7), (2.1, -12.4)], [1.4, 1.6, 1.5, 0.4], 0.5)
    ringed(a, [(0, 6), (0, -0.6)], [2.2, 2.3], PINK, (0.35, 0.62, 0.9), ROSE[0], 0.06)
    saddle(a, 6.6, 2.6, 1.4)
    return close(a)


def prongs(a: Big, pts: Sequence[Pt], rr: Sequence[float], cut: float) -> None:
    """둘로 갈라진 날. 밑은 마디이고 끝은 벼려져 희다"""
    for s in (-1, 1):
        q = [(s * x, y) for x, y in pts]
        m = ringed(a, q, rr, PINK, (cut * 0.4, cut * 0.75), ROSE[0], 0.03)
        _, t = along(a, q, rr)
        a.limb(q, rr, NEEDLE[1:], clip=m & (t > cut))


def halve_dagger() -> Cv:
    a = tilt()
    ringed(a, [(0, 12.6), (0, 7)], [1.4, 1.4], PINK[:3], (0.2, 0.5, 0.8), ROSE[0], 0.07)
    prongs(a, [(1.6, 5), (4, 1), (3.8, -4), (1.8, -10)], [2, 2.4, 2.1, 0.4], 0.55)
    saddle(a, 5.6, 3.4, 1.8)
    return close(a)


def halve_staff() -> Cv:
    a = tilt()
    part(a, [(0, 13.4), (0, 4)], [1.2, 1.2], WOOD)
    for s in (-1, 1):
        q = [(0, 4), (s * 3.8, 1.4), (s * 4, -2.6), (s * 5.8, -5)]
        rr = [1.7, 1.7, 1.6, 2.1]
        m = ringed(a, q, rr, PINK, (0.24, 0.42, 0.6), ROSE[0], 0.025)
        _, t = along(a, q, rr)
        a.limb(q, rr, SADDLE[1:], clip=m & (t > 0.86))
    saddle(a, 4, 1.4, 1.6)
    blob(a, 0, -7.6, 2, 2, [BRASS[3], P["fire"][4], WHITE], bias=0.2)
    return close(a)


def halve_whisk() -> Cv:
    a = Big(24, 24)
    ringed(a, [(20.6, 21), (13, 8)], [1.4, 1.4], PINK[:3], (0.15, 0.32, 0.49, 0.66, 0.83), ROSE[0], 0.035)
    hair = [ROSE[2], GLOW, WHITE]
    for pts in ([(9, 3.6), (4.6, 4), (2.8, 10), (4, 21)], [(14, 8), (10.6, 9), (9.6, 13), (11, 20.6)]):
        rr = [1.8, 2.4, 2.6, 0.5]
        m = part(a, pts, rr, hair)
        a.line([(p[0] + 0.6, p[1]) for p in pts[1:]], ROSE[1], m)
    ringed(a, [(13, 8), (12, 4), (9, 3.4)], [1.5, 1.6, 1.8], PINK, (0.3, 0.6), ROSE[0], 0.05)
    blob(a, 13, 8, 2, 2, SADDLE)
    return close(a)


# ---------- 옷: 미끄러움 ----------

def slick_armor() -> Cv:
    """물결처럼 겹친 진흙빛 판. 깃에서 짧은 수염이 말려 오른다"""
    c = coat([
        "......344..",
        "..444.3443.",
        ".444444k343",
        "44www44k333",
        "4w44333k333",
        "44333330000",
        "3333222k444",
        "000000k3443",
        ".34433k3www",
        ".33322k3333",
        ".00000k3332",
        "......00000",
        ".....tttttt",
        ".....TTTTTT",
        ".....344433",
        "....34www33",
        "....3333322",
        "....0000000",
        "...34433443",
        "...333.0333",
    ], 2, MUD, w=WHITE, W=WATER[4], t=TEAL[2], T=TEAL[1])
    a = dress(c)
    for s in (-1, 1):
        x = 11.5
        part(a, [(x + s * 2.6, 5), (x + s * 4.4, 2.6), (x + s * 7, 1.6), (x + s * 9, 2.8)], [0.6, 0.7, 0.7, 0.5], BARBEL)
    # 술은 옷 위에 바로 찍는다. 테를 두르면 배에 구멍이 난 것처럼 보인다
    a.cv.rect(10, 14, 4, 2, BRASS[2]).rect(10, 14, 2, 1, BRASS[3])
    a.cv.rect(10, 16, 1, 4, BRASS[3]).rect(13, 16, 1, 4, BRASS[2])
    return close(a)


def slick_garb() -> Cv:
    """몸에 붙는 옷. 자락이 지느러미처럼 갈라지고, 목도리에서 수염 두 가닥이 날린다"""
    c = coat([
        "......44333",
        "....4443333",
        "...44433332",
        "..444k33333",
        "..4w3k3w332",
        ".44w3k3w322",
        ".433.k3w300",
        ".43..kk3443",
        "443...k3332",
        "4w3...ddddd",
        "433...DDDDD",
        "ttt...k3443",
        "TTT..k34w33",
        ".....34w433",
        ".....34w332",
        "....344w332",
        "....34333w2",
        "...344333w2",
        "...3a3.33a2",
        "....a....a.",
    ], 3, MUD, w=WHITE, W=WATER[4], t=TEAL[2], T=TEAL[1], d=PAPER[1], D=PAPER[0], a=WATER[4], A=WATER[3])
    a = dress(c)
    part(a, [(14, 6.8), (17.4, 7.2), (20, 9.4), (21.4, 13)], [0.8, 0.9, 0.9, 0.5], BARBEL)
    part(a, [(14, 4), (16.6, 2.2), (19.6, 2.2), (22, 4.6)], [0.8, 0.9, 0.9, 0.5], BARBEL)
    part(a, [(7.6, 3.6), (11.5, 5.4), (15.4, 3.6)], [1.6, 2, 1.6], TEAL)
    return close(a)


def slick_robe() -> Cv:
    """자락과 소매 끝에서 물이 듣는 도포"""
    c = coat([
        "......t33..",
        ".....4tt33.",
        "...3444tt33",
        "..344443tt3",
        ".34444333tt",
        ".34ww433333",
        "34444333333",
        "344433k3333",
        "34w43.k3ww3",
        "34443.k3333",
        "34433.yyyyy",
        "34433.k3443",
        "33330.34433",
        "aaaa..34w43",
        ".a....34w33",
        ".....344w30",
        ".....34w330",
        "....344w320",
        "....a0aa0a0",
        "....a.a..a.",
    ], 2, MUD, w=WHITE, W=WATER[4], t=TEAL[3], T=TEAL[2], a=WATER[4], A=WATER[3], y=BRASS[2], Y=BRASS[1])
    # 술은 옷 위에 바로 찍는다. 테를 두르면 배에 구멍이 난 것처럼 보인다
    c.rect(10, 12, 4, 2, BRASS[2]).rect(10, 12, 2, 1, BRASS[3])
    c.line([(10, 14), (10, 18)], BRASS[3]).line([(13, 14), (13, 17)], BRASS[2])
    return close(dress(c))


# ---------- 옷: 아묾 ----------

def mend_armor() -> Cv:
    """거머리 몸처럼 마디진 갑옷. 어깨가 빨판이다"""
    c = coat([
        "......344..",
        "......3443.",
        "......34433",
        "......33333",
        "......00000",
        "......34433",
        "......33332",
        ".444...0000",
        ".333...3443",
        ".222...3333",
        ".......0000",
        "......34443",
        "......33333",
        ".....000000",
        ".....344433",
        "....3443333",
        "....3333332",
        "....0000000",
        "....3444333",
        ".....33.333",
    ], 2, GORE)
    a = dress(c)
    for s in (-1, 1):
        sucker(a, 11.5 + s * 7, 6.5, 3.7)
    dimples(a.cv, [(6, 16), (10, 17), (14, 16)])
    stitch(a.cv, [(9, 11), (11, 9), (13, 7)])
    return close(a)


def mend_garb() -> Cv:
    """팔과 허리에 붕대를 감고 깃을 꿰맨 옷"""
    c = coat([
        "......34433",
        "....3443333",
        "...34433333",
        "..34433k333",
        "..3443k3333",
        ".3333.k3333",
        ".222..k3332",
        ".vvv..k3322",
        ".VVV...k333",
        "vvvv..vvvvv",
        "VVV...VVVVV",
        "vvv...vvvvv",
        "VVV..k34433",
        "vv...344333",
        ".....343333",
        "....3443332",
        "....3433322",
        "....3332222",
        ".....22.222",
    ], 3, GORE, v=IV[3], V=IV[1])
    a = dress(c)
    a.cv.line([(15, 4), (12, 7), (8, 11)], PURPLE[0])
    a.cv.dots([(13, 5), (14, 6), (11, 7), (12, 8), (9, 9), (10, 10)], IV[3])
    sucker(a, 5.5, 6.5, 3.7)
    dimples(a.cv, [(7, 17), (12, 18)])
    return close(a)


def mend_robe() -> Cv:
    """소매 끝이 빨판처럼 벌어진 도포"""
    c = coat([
        "......044..",
        ".....34044.",
        "....3443044",
        "...34433304",
        "..344433330",
        "..344k33333",
        ".3444k33333",
        ".3443k33333",
        ".3433k33332",
        ".333..k3333",
        "......vvvvv",
        "......VVVVV",
        "......k3443",
        "......34433",
        ".....344333",
        ".....343333",
        "....3443332",
        "....3433332",
        "...34433322",
        "...22222222",
    ], 2, GORE, v=IV[3], V=IV[1])
    a = dress(c)
    for s in (-1, 1):
        sucker(a, 11.5 + s * 7.5, 13, 2.7, 4.2)
    for y in (16, 18, 20):
        a.cv.rect(11, y, 2, 1, IV[3])
    dimples(a.cv, [(6, 18), (15, 18)])
    return close(a)


# ---------- 옷: 껍데기 ----------

def pauldron(a: Big, s: int, k: float = 1) -> None:
    """어깨에 얹은 딱지. s는 왼쪽 -1, 오른쪽 1이고 k는 크기"""
    def q(u: float, v: float) -> Pt:
        return (11.5 + s * (10.2 - (10.2 - u) * k), 1.4 + (v - 1.4) * k)
    m = slab(a, [q(9.9, 11), q(10.3, 5), q(8.1, 1.4), q(3.9, 2.6), q(2.6, 6), q(4.5, 9), q(7.5, 9)], PLATE[1:], 4 * k)
    a.line([q(7.5, 9), q(5.5, 2)], TEAL[0], m)
    i = 3 if s < 0 else 18
    a.cv.rect(i, 4, 1, 2, WHITE).px(i + 1, 3, WHITE)


def husk_armor() -> Cv:
    """등딱지 두 쪽을 가슴에 맞물린 갑옷"""
    c = coat([
        "......oo...",
        "......3oo..",
        ".....334oo0",
        ".....34w4oo",
        ".....34w430",
        ".....34w430",
        "....k344430",
        ".33.k344330",
        ".33..344330",
        ".22..k33330",
        ".oo...33320",
        ".OO....3320",
        "......oooyy",
        "......OOOyy",
        ".....ssssss",
        "....sssssss",
        "....sssssss",
        "...ssssssss",
        "...ssssssss",
        "...s.sss.ss",
    ], 2, PLATE, w=WHITE, W=HEAL[3], o=AMBER[2], O=AMBER[1], y=BRASS[3], Y=BRASS[2])
    a = dress(c)
    for s in (-1, 1):
        pauldron(a, s, 0.72)
    return close(a)


def husk_garb() -> Cv:
    """딱지를 이어 붙인 옷. 자락에 큰 비늘이 겹치고 한쪽 어깨에만 큰 딱지를 얹었다"""
    c = coat([
        "......4oo..",
        "....bb43oo.",
        "...bbbb43oo",
        "..bbbbk3444",
        "..bbbbk3444",
        ".bbbbk.3443",
        ".bbbb.k3443",
        ".bbb..k3433",
        "bbbb..k3333",
        "bbbb..ooooo",
        "oooo..OOOOO",
        "OOOO.333333",
    ], 3, PLATE, b=DIRT[2], B=DIRT[1], o=AMBER[2], O=AMBER[1])
    a = dress(c)
    a.cv.line([(14, 5), (9, 11)], AMBER[2])
    # 자락의 비늘. 아랫줄을 먼저 놓고 윗줄을 엇갈려 덮는다
    low, top = ["444433", "4w4332", "433332", "433322", "k3322k", ".kkkk."], ["4444433", "4w44332", "4333332", "k33332k", ".k332k.", "..kkk.."]
    for y, rows, xs in ((17, low, (3, 9, 15)), (14, top, (5, 12))):
        for x in xs:
            d = 0 if x < 9 else 1
            a.cv.grid(x, y, rows, {str(i): PLATE[max(0, i - d)] for i in range(5)} | {"k": INK, "w": WHITE})
    pauldron(a, -1)
    return close(a)


def husk_robe() -> Cv:
    """어깨에 딱지를 얹은 도포. 자락이 딱지날개 두 쪽으로 벌어지고 그 사이로 속자락이 보인다"""
    c = coat([
        "......opp..",
        ".....33opp.",
        "...3333oopp",
        "..333333opp",
        ".3443333oop",
        ".34433333op",
        "344333333oo",
        "34433k33333",
        "34433.k3333",
        "34433.k3332",
        "33433.ooooo",
        "33332.OOOOO",
        "33332.3444p",
        "ooooo.34w3k",
        ".OOO.344w3k",
        ".....34w3kp",
        "....344w3kp",
        "....34w3kPp",
        "...344w3kPp",
        "...34332kPp",
        "...3332kpPp",
        "...22kk.PPP",
    ], 2, PLATE, w=WHITE, W=HEAL[3], o=AMBER[2], O=AMBER[1], p=PAPER[3], P=PAPER[2])
    a = dress(c)
    for s in (-1, 1):
        pauldron(a, s, 0.7)
    return close(a)


ITEMS: dict[str, Callable[[], Cv]] = {
    "mat_sting": mat_sting, "mat_steal": mat_steal, "mat_halve": mat_halve, "mat_slick": mat_slick, "mat_mend": mat_mend, "mat_husk": mat_husk,
    "cr_sting_sword": sting_sword, "cr_sting_dagger": sting_dagger, "cr_sting_staff": sting_staff, "cr_sting_whisk": sting_whisk,
    "cr_steal_sword": steal_sword, "cr_steal_dagger": steal_dagger, "cr_steal_staff": steal_staff, "cr_steal_whisk": steal_whisk,
    "cr_halve_sword": halve_sword, "cr_halve_dagger": halve_dagger, "cr_halve_staff": halve_staff, "cr_halve_whisk": halve_whisk,
    "cr_slick_armor": slick_armor, "cr_slick_garb": slick_garb, "cr_slick_robe": slick_robe,
    "cr_mend_armor": mend_armor, "cr_mend_garb": mend_garb, "cr_mend_robe": mend_robe,
    "cr_husk_armor": husk_armor, "cr_husk_garb": husk_garb, "cr_husk_robe": husk_robe,
}


# ---------- 내보내기 ----------

def lineup(items: dict[str, Cv]) -> Image.Image:
    """버릇끼리 한 줄로 늘어놓는다. 식구로 보이는지와 다른 버릇과 갈리는지를 본다"""
    rows = [[f"mat_{t}", *(f"cr_{t}_{k}" for k in ks)] for t, ks in (
        *((t, ("sword", "dagger", "staff", "whisk")) for t in ("sting", "steal", "halve")),
        *((t, ("armor", "garb", "robe")) for t in ("slick", "mend", "husk")))]
    im = Image.new("RGBA", (26 * 5, 26 * len(rows)), (0, 0, 0, 0))
    for j, row in enumerate(rows):
        for i, n in enumerate(row):
            im.alpha_composite(items[n].im, (i * 26 + 1, j * 26 + 1))
    return im


def main() -> None:
    items = {n: draw() for n, draw in ITEMS.items()}
    for n, c in items.items():
        check(n, c, 24)
    im, pos = atlas(items, 124)
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        rows = lineup(items)
        for bg in ("#2c2420", "#d8c090"):
            preview(rows, out / f"icons6_{bg[1:]}_x8.png", 8, bg)
            preview(rows, out / f"icons6_{bg[1:]}_x2.png", 2, bg)
    save(im, "icons6.png", pos)


if __name__ == "__main__":
    main()
