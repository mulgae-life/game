"""기술·물건 아이콘, 창 테두리.

실행: python3 tools/art/ui.py [--preview 폴더]
결과: public/assets/icons.png, icons.json, ui_*.png
"""
from __future__ import annotations

import math
import sys
from collections.abc import Callable
from pathlib import Path

from PIL import Image

from pix import INK, PAL, Cv, atlas, off_palette, preview, save

P = PAL
DIGITS = "0123456789"
ICONS: dict[str, Callable[[], Cv]] = {}


# ---------- 보조 함수 ----------

def ramp_legend(ramp: list[str], **extra: str) -> dict[str, str]:
    """글자 지도에서 숫자를 색 단계로 쓴다"""
    return {DIGITS[i]: c for i, c in enumerate(ramp)} | {"#": INK} | extra


def each(cv: Cv, fn: Callable[[int, int], str | None]) -> None:
    for y in range(cv.h):
        for x in range(cv.w):
            c = fn(x, y)
            if c:
                cv.px(x, y, c)


def bar(cv: Cv, p0: tuple[float, float], p1: tuple[float, float],
        fn: Callable[[float, float, float], str | None]) -> None:
    """p0에서 p1로 뻗은 물건. fn(축 방향 거리, 옆 거리, 전체 길이). 옆 거리는 아래·오른쪽이 양수"""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dy)
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux
    if nx + ny < 0:
        nx, ny = -nx, -ny

    def at(x: int, y: int) -> str | None:
        rx, ry = x - p0[0], y - p0[1]
        return fn(rx * ux + ry * uy, rx * nx + ry * ny, length)

    each(cv, at)


def ball(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: list[str],
         cuts: tuple[float, ...] = (-0.35, 0.25, 0.72)) -> None:
    """왼쪽 위에서 빛을 받는 덩어리. ramp는 어두운 색부터, cuts보다 하나 많다"""
    def at(x: int, y: int) -> str | None:
        u, v = (x - cx) / rx, (y - cy) / ry
        d = u * u + v * v
        if d > 1:
            return None
        lit = -0.55 * u - 0.65 * v + 0.45 * math.sqrt(1 - d)
        return ramp[sum(lit > c for c in cuts)]

    each(cv, at)


def lathe(cv: Cv, cx: float, y0: int, halves: list[float], ramp: list[str],
          cuts: tuple[float, ...] = (-0.72, -0.2, 0.35, 0.75), order: tuple[int, ...] = (2, 3, 2, 1, 0)) -> None:
    """줄마다 반너비를 주는 둥근 기둥꼴"""
    for j, hw in enumerate(halves):
        for x in range(cv.w):
            u = (x - cx) / hw
            if abs(u) <= 1:
                cv.px(x, y0 + j, ramp[order[sum(u > c for c in cuts)]])


def crescent(cv: Cv, cx: float, cy: float, r: float, thick: float, spread: float, ramp: list[str]) -> None:
    """칼이 지나간 자국. 오른쪽 위로 부풀고 좌우 spread도에서 뾰족하게 끝난다. 바깥 테두리가 가장 밝다"""
    far = thick / (1 - math.cos(math.radians(spread)))
    r2 = r + far - thick
    ox, oy = cx - far * math.sqrt(0.5), cy + far * math.sqrt(0.5)

    def at(x: int, y: int) -> str | None:
        d = math.hypot(x - cx, y - cy)
        if d > r or math.hypot(x - ox, y - oy) < r2:
            return None
        k = r - d
        return ramp[3] if k < 1.1 else ramp[2] if k < 2.1 else ramp[1] if k < 3.2 else ramp[0]

    each(cv, at)


def sword(cv: Cv, p0: tuple[float, float], p1: tuple[float, float], *, half: float = 1.2, grip: float = 6,
          guard: float = 2.9, tip: float = 4, ring: bool = False, wrap: list[str] | None = None,
          metal: list[str] = P["steel"]) -> None:
    """손잡이 끝 p0, 칼끝 p1"""
    wrap = wrap or P["lacquer"][1:4]

    def at(t: float, s: float, n: float) -> str | None:
        if t < -0.5 or t > n:
            return None
        if t < grip:
            if abs(s) > 1.1:
                return None
            if t < 1.4 and not ring:
                return P["brass"][3 if s < 0 else 1]
            return wrap[0] if int(t) % 3 == 2 else wrap[2] if s < -0.4 else wrap[1]
        if t < grip + 2:
            if abs(s) > guard:
                return None
            return P["brass"][3 if s < -1 else 2 if s < 1.2 else 1]
        w = half if t < n - tip else half * (n - t) / tip + 0.3
        if abs(s) > w:
            return None
        return metal[4] if s < -0.4 else metal[3] if s < 0.4 else metal[1 if half < 2 else 2]

    bar(cv, p0, p1, at)
    if ring:
        dx, dy = p0[0] - p1[0], p0[1] - p1[1]
        n = math.hypot(dx, dy)
        cx, cy = p0[0] + dx / n * 1.6, p0[1] + dy / n * 1.6

        def loop(x: int, y: int) -> str | None:
            d = math.hypot(x - cx, y - cy)
            if 1.2 < d <= 2.6:
                return P["brass"][3 if (x - cx) + (y - cy) < -0.5 else 2 if (x - cx) + (y - cy) < 1.5 else 1]
            return None

        each(cv, loop)


def badge(ramp: list[str]) -> Cv:
    """기술 아이콘 바탕"""
    c = Cv(24, 24)
    c.rect(0, 0, 24, 24, INK).rect(1, 1, 22, 22, ramp[0])
    c.rect(1, 1, 22, 1, ramp[1]).rect(1, 1, 1, 22, ramp[1])
    return c


def framed(c: Cv) -> Cv:
    """안쪽 그림이 테두리를 덮었으면 다시 긋는다"""
    c.rect(0, 0, 24, 1, INK).rect(0, 23, 24, 1, INK).rect(0, 0, 1, 24, INK).rect(23, 0, 1, 24, INK)
    return c


def layer(base: Cv, top: Cv, outline: bool = True) -> None:
    if outline:
        top.outline()
    base.paste(top, 0, 0)


def icon(name: str) -> Callable[[Callable[[], Cv]], Callable[[], Cv]]:
    def reg(fn: Callable[[], Cv]) -> Callable[[], Cv]:
        ICONS[name] = fn
        return fn
    return reg


# ---------- 전사 기술 ----------

@icon("sk_double")
def _() -> Cv:
    c = badge(P["lacquer"])
    crescent(c, 3, 20, 20.3, 4, 44, P["fire"][0:4])
    crescent(c, 3, 20, 14.8, 3.4, 48, P["steel"][1:5])
    s = Cv(24, 24)
    sword(s, (3, 20), (11, 12), grip=4, guard=2.3, tip=2)
    layer(c, s)
    return framed(c)


@icon("sk_taegeuk")
def _() -> Cv:
    c = badge(P["lacquer"])
    cx, cy, r = 11.5, 11.5, 9.2
    a = math.radians(18)
    t = Cv(24, 24)

    def at(x: int, y: int) -> str | None:
        dx, dy = x - cx, y - cy
        if math.hypot(dx, dy) > r:
            return None
        u, v = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
        red = v < 0
        if math.hypot(u + r / 2, v) < r / 2:
            red = True
        elif math.hypot(u - r / 2, v) < r / 2:
            red = False
        lit = -(dx + dy) / r
        if red:
            return P["red"][3 if lit > 1.05 else 2 if lit > -0.95 else 1]
        return P["blue"][4 if lit > 0.75 else 3 if lit > -0.6 else 2]

    each(t, at)
    layer(c, t)
    # 네 귀에서 도는 기운
    for x, y, i, j in ((2, 2, 1, 1), (21, 2, -1, 1), (2, 21, 1, -1), (21, 21, -1, -1)):
        c.line([(x, y + j * 3), (x, y), (x + i * 3, y)], P["brass"][2 if j > 0 else 1])
    return framed(c)


@icon("sk_pierce")
def _() -> Cv:
    c = badge(P["lacquer"])
    foe = Cv(24, 24)
    foe.grid(7, 4, [
        "..3......2.",
        "..33....22.",
        "..33333222.",
        "..43333221.",
        "..33333221.",
        "...333221..",
        "..3332221..",
        ".333333221.",
        "33333322211",
        "33.33322.21",
        "33.33322.21",
        ".3.33322.1.",
        "..333221...",
        "..33.221...",
        "..33..21...",
        "..33..21...",
        ".333..221..",
    ], ramp_legend(P["purple"]))
    src, slope = foe.im.load(), -0.62

    def off(x: int, y: int, mid: float) -> float:
        """왼쪽 아래에서 오른쪽 위로 지나간 칼에서 떨어진 거리"""
        return (y - (mid + slope * (x - 12))) / math.hypot(1, slope)

    # 칼이 지나간 자리에서 위아래 몸이 어긋난다
    for upper, dx, dy in ((True, 2, -1), (False, -2, 1)):
        half = Cv(24, 24)
        for y in range(24):
            for x in range(24):
                if src[x, y][3] and (off(x, y, 12.4) < 0) == upper:
                    half.px(x + dx, y + dy, src[x, y])
        layer(c, half)

    def blade(x: int, y: int) -> str | None:
        s, t = off(x, y, 11.9), min(x - 0.5, 23 - x) / 11.5
        w = 0.35 + 0.8 * max(0, min(1, t * 1.6))
        if abs(s) <= w * 0.62:
            return P["steel"][4]
        if abs(s) <= w:
            return P["steel"][3] if s < 0 else P["fire"][3]
        return P["fire"][2] if 0 < s <= w + 0.9 and t > 0.25 else None

    each(c, blade)
    return framed(c)


def burst(c: Cv, cx: float, cy: float, n: int, r0: float, r1: float, col: str, turn: float = 0) -> None:
    pts = []
    for i in range(n * 2):
        a = math.pi * i / n + turn
        r = r1 if i % 2 == 0 else r0
        pts.append((round(cx + math.cos(a) * r), round(cy + math.sin(a) * r)))
    c.poly(pts, col)


@icon("sk_last")
def _() -> Cv:
    c = badge(P["lacquer"])
    burst(c, 11.5, 11, 10, 7, 15, P["fire"][1], 0.31)
    burst(c, 11.5, 11, 10, 5, 12.6, P["fire"][3], 0.31)
    h = Cv(24, 24)
    h.grid(3, 4, [
        "..222.....2211..",
        ".23322...222211.",
        "2332222.22222111",
        "23322222.2222111",
        "2322222..2222111",
        "222222..22222111",
        ".222222..222111.",
        ".2222222.222111.",
        "..22222..22111..",
        "...222..22111...",
        "....222..111....",
        ".....22.111.....",
        "......2.11......",
        "........1.......",
    ], ramp_legend(P["red"]))
    layer(c, h)
    return framed(c)


# ---------- 도적 기술 ----------

def pawprint(c: Cv, x: int, y: int) -> None:
    c.grid(x, y, [
        "..a.a..",
        "a.a.a.b",
        "a.....b",
        "..aaa..",
        ".aaaab.",
        ".aabbb.",
    ], {"a": P["blue"][4], "b": P["blue"][3]})


@icon("sk_backstab")
def _() -> Cv:
    c = badge(P["blue"])
    pawprint(c, 2, 7)
    pawprint(c, 7, 15)
    d = Cv(24, 24)
    sword(d, (21, 2), (10, 13), half=2.1, grip=5, guard=3.4, tip=6)
    layer(c, d)
    return framed(c)


@icon("sk_hide")
def _() -> Cv:
    c = badge(P["blue"])
    # 두건 속은 어둡고 눈만 보인다
    ball(c, 11.5, 12.6, 8.6, 9.4, [P["blue"][1], P["blue"][1], P["blue"][2], P["blue"][2]], (-0.3, 0.5, 0.95))
    # 두건 위로 선 고양이 귀
    ear = ["33.....", "3333...", "3rr33..", "3rrr33.", "33rr333", "333r333"]
    c.grid(3, 2, ear, {"3": P["blue"][3], "r": P["rose"][1]})
    c.grid(14, 2, [r[::-1] for r in ear], {"3": P["blue"][2], "r": P["rose"][0]})
    ball(c, 11.5, 11.2, 6.9, 4.2, [INK] * 4)
    for j, row in enumerate(["33....", "4443..", ".4444.", "...44."]):
        for i, ch in enumerate(row):
            if ch != ".":
                c.dots([(5 + i, 9 + j), (18 - i, 9 + j)], P["fire"][int(ch)])
    bush = Cv(24, 24)
    for x, y, r in ((3, 20, 4.6), (20.5, 21, 4.2), (11.5, 21.5, 5.6)):
        ball(bush, x, y, r * 1.12, r, P["leaf"][0:4], (-0.2, 0.35, 0.85))
    for x, y in ((2, 15), (6, 17), (9, 15), (14, 16), (18, 17), (21, 16)):
        bush.dots([(x, y), (x, y - 1)], P["leaf"][3]).px(x + 1, y, P["leaf"][2])
    bush.dots([(4, 19), (10, 19), (13, 20), (20, 20), (7, 21), (17, 21)], P["leaf"][4])
    layer(c, bush)
    return framed(c)


@icon("sk_dance")
def _() -> Cv:
    c = badge(P["blue"])
    for p0, p1 in [((3, 20), (20, 3)), ((20, 20), (3, 3)), ((11, 2), (11, 21))]:
        s = Cv(24, 24)
        sword(s, p0, p1, half=1.2, grip=4, guard=2.3, tip=4, wrap=P["red"][0:3])
        layer(c, s)
    return framed(c)


@icon("sk_drain")
def _() -> Cv:
    c = badge(P["blue"])

    def at(x: int, y: int) -> str | None:
        dx, dy = x - 11.5, y - 11.5
        r = math.hypot(dx, dy)
        if r > 10.6:
            return None
        if r < 2:
            return P["fire"][4]
        ph = (math.atan2(dy, dx) - 2.6 * math.log(r)) * 2 % (2 * math.pi)
        if ph > 3.9:
            return None
        if r < 4:
            return P["red"][3]
        return P["red"][3 if ph < 0.9 else 2 if ph < 2.6 else 1]

    each(c, at)
    return framed(c)


# ---------- 주술사 기술 ----------

FLAME = [
    ".........1........",
    "........11........",
    "........121.......",
    "...1....1221......",
    "...11..12221...1..",
    "...121.122221..1..",
    "...12112232211211.",
    "..122122333221221.",
    "..12222333322221..",
    ".122323333332221..",
    ".1223333443332221.",
    ".1223334444333221.",
    ".1223344444433221.",
    ".1222344444432221.",
    "..12223444433221..",
    "..1122334433221...",
    "...11222332211....",
    ".....1111111......",
]


@icon("sk_fire")
def _() -> Cv:
    c = badge(P["purple"])
    c.grid(3, 3, FLAME, ramp_legend(P["fire"]))
    return framed(c)


@icon("sk_shock")
def _() -> Cv:
    c = badge(P["purple"])
    f = Cv(24, 24)
    f.grid(7, 3, [
        ".3.....2.",
        ".33...22.",
        ".3333222.",
        ".3433322.",
        ".3333322.",
        "..33322..",
        ".3333222.",
        "333333222",
        "33.332.22",
        "33.332.22",
        "33.332.22",
        ".3.332.2.",
        "...3322..",
        "..333222.",
        "..33.222.",
        "..33..22.",
        "..33..22.",
        ".333..222",
    ], ramp_legend(P["purple"]))
    layer(c, f)
    for pts in ([(2, 9), (6, 12), (9, 9), (13, 13), (16, 9), (21, 12)],
                [(2, 15), (7, 18), (10, 14), (14, 18), (17, 14), (21, 17)]):
        c.line([(x, y + 1) for x, y in pts], P["fire"][2])
        c.line(pts, P["fire"][4])
    c.line([(20, 1), (17, 4), (20, 5), (18, 8)], P["fire"][4])
    c.line([(3, 2), (5, 4), (2, 5), (4, 8)], P["fire"][4])
    return framed(c)


def drop(c: Cv, cx: float, top: int, bottom: int, r: float, ramp: list[str]) -> None:
    """물방울"""
    mid = (top + bottom) / 2
    cy = bottom - r

    def at(x: int, y: int) -> str | None:
        k = (y - mid) / ((bottom - top) / 2 + 0.3)
        if abs(k) > 1:
            return None
        t = math.acos(-k)
        half = max(0.5, r * 1.3 * math.sin(t) * math.sin(t / 2) ** 1.6)
        if abs(x - cx) > half:
            return None
        lit = (-(x - cx) * 0.75 - (y - cy) * 0.45) / r
        return ramp[3 if lit > 0.6 else 2 if lit > -0.1 else 1 if lit > -0.65 else 0]

    each(c, at)


@icon("sk_mana")
def _() -> Cv:
    c = badge(P["purple"])
    d = Cv(24, 24)
    drop(d, 11.5, 2, 17, 6.2, P["blue"][1:5])
    layer(c, d)
    c.rect(8, 11, 1, 3, P["steel"][4]).px(9, 10, P["steel"][4])
    # 아래에서 차오르는 물결
    for x in range(1, 23):
        y = 19 + (1 if x % 7 in (0, 1, 2) else 0)
        c.px(x, y, P["blue"][4]).rect(x, y + 1, 1, 22 - y, P["blue"][2])
    for x, y in ((3, 13), (19, 10), (20, 15), (4, 6)):
        c.px(x, y, P["blue"][4]).rect(x, y + 1, 1, 2, P["blue"][3])
    return framed(c)


@icon("sk_hell")
def _() -> Cv:
    c = badge(P["purple"])

    def at(x: int, y: int) -> str | None:
        if y < 1 or y > 21:
            return None
        sway = [0, 0, 1, 1, 1, 0, 0, -1, -1, -1][y % 10]
        left = 3.8 + (1.2 if y % 6 < 3 else 0) + max(0, 4 - y) * 0.8
        right = 3.8 + (1.2 if (y + 3) % 6 < 3 else 0) + max(0, 4 - y) * 0.8
        dx = x - 11.5 - sway * 0.8
        k = -dx / left if dx < 0 else dx / right
        if k > 1:
            return None
        return P["fire"][4 if k < 0.28 else 3 if k < 0.55 else 2 if k < 0.8 else 1]

    each(c, at)
    # 바닥에서 함께 솟는 작은 불꽃
    lg = ramp_legend(P["fire"])
    low = ["...1...", "..11...", "..121..", ".1221.1", "112321.", "1233221", "1233321", "1233321"]
    c.grid(1, 13, low, lg)
    c.grid(16, 13, [r[::-1] for r in low], lg)
    c.rect(1, 21, 22, 2, P["fire"][1]).rect(3, 21, 18, 1, P["fire"][2]).rect(7, 21, 10, 1, P["fire"][3])
    c.dots([(3, 9), (20, 7), (4, 4)], P["fire"][2])
    return framed(c)


# ---------- 도사 기술 ----------

def glow(c: Cv, cx: float, cy: float, r: float) -> None:
    h = P["heal"]

    def at(x: int, y: int) -> str | None:
        d = math.hypot(x - cx, y - cy)
        return None if d > r else h[3] if d < r * 0.45 else h[2] if d < r * 0.75 else h[1]

    each(c, at)


@icon("sk_heal")
def _() -> Cv:
    c = badge(P["teal"])
    glow(c, 11.5, 5.5, 4.3)
    for x, y in [(4, 7), (19, 5), (20, 18), (3, 18), (16, 2)]:
        c.px(x, y, P["heal"][3]).dots([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], P["heal"][1])
    # 기운을 받쳐 든 토끼 앞발
    paw = Cv(24, 24)
    paw.grid(4, 9, [
        "....33....32....",
        "...3PP3..3PP2...",
        ".3.3PP3..3PP2.3.",
        "3P33PP3333PP33P2",
        "3PP3333333333PP2",
        "3PP333PPPP333PP2",
        ".3333PPPPPP3332.",
        "..33PPPPPPPP32..",
        "..33PPP33PPP32..",
        "..333333333322..",
        "...3333333322...",
        "...ttttttttTT...",
        "..vvvvvvvvuuuu..",
        "..vvvvvvvvuuuu..",
    ], ramp_legend(P["ivory"], v=P["ivory"][2], u=P["ivory"][1], t=P["teal"][2], T=P["teal"][1], P=P["rose"][2]))
    layer(c, paw)
    return framed(c)


@icon("sk_healall")
def _() -> Cv:
    c = badge(P["teal"])
    h = P["heal"]
    for x, y in ((11.5, 1), (2.5, 7), (20.5, 7)):
        def ray(t: float, s: float, n: float) -> str | None:
            half = 0.8 + 0.7 * t / n if t < n - 6 else (n - t) * 0.62
            if t < 0 or abs(s) > half:
                return None
            return h[3] if abs(s) < half - 1.7 else h[2] if abs(s) < max(0.6, half - 0.9) else h[1]
        bar(c, (11.5, 19), (x, y), ray)
    glow(c, 11.5, 18.5, 3.7)
    for x, y in ((6, 3), (17, 3), (4, 16), (19, 16)):
        c.px(x, y, h[3]).dots([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], h[1])
    return framed(c)


@icon("sk_curse")
def _() -> Cv:
    c = badge(P["teal"])
    t = Cv(24, 24)
    t.rect(6, 2, 12, 19, P["purple"][3]).rect(6, 2, 12, 1, P["purple"][4]).rect(6, 2, 1, 19, P["purple"][4])
    t.rect(17, 3, 1, 18, P["purple"][2]).rect(7, 20, 11, 1, P["purple"][2])
    t.rect(16, 19, 2, 2, None).px(16, 19, P["purple"][4]).px(15, 20, P["purple"][4])
    layer(c, t)
    # 뜻 없는 부적 획
    c.grid(8, 4, [
        "...##...",
        "########",
        "#..##..#",
        ".######.",
        "...##...",
        ".##..##.",
        "#.####.#",
        "...##...",
        ".#####..",
        ".....##.",
        "..###...",
        ".##.....",
        "..####..",
    ], {"#": P["purple"][0]})
    return framed(c)


@icon("sk_vajra")
def _() -> Cv:
    c = badge(P["teal"])
    b = Cv(24, 24)
    lathe(b, 11.5, 6, [3.6, 5, 5.6, 6, 6, 6.5, 6.5, 6.5, 6.5, 7, 7, 7.5, 8, 8], P["brass"])
    b.grid(9, 2, [".3322.", "33..21", "33..21", ".3221."], ramp_legend(P["brass"]))
    b.rect(5, 10, 14, 1, P["brass"][0]).rect(5, 16, 14, 1, P["brass"][0])
    for x in (8, 11, 14):
        b.px(x, 12, P["brass"][0]).px(x, 14, P["brass"][0])
    b.rect(10, 20, 4, 1, P["brass"][1])
    layer(c, b)
    for pts in ([(2, 8), (2, 12)], [(21, 8), (21, 12)]):
        c.line(pts, P["brass"][3])
    c.dots([(3, 6), (20, 6), (3, 14), (20, 14)], P["brass"][3])
    return framed(c)


# ---------- 명령 ----------

@icon("cmd_attack")
def _() -> Cv:
    c = Cv(24, 24)
    sword(c, (2.5, 20.5), (21.5, 1.5), half=2.5, grip=7, guard=5, tip=5, wrap=P["red"][0:3])
    return c.outline()


@icon("cmd_skill")
def _() -> Cv:
    c = Cv(24, 24)
    c.rect(5, 5, 14, 14, P["paper"][3]).rect(5, 5, 14, 1, P["paper"][1]).rect(17, 5, 2, 14, P["paper"][2])
    c.rect(5, 18, 14, 1, P["paper"][2])
    for y, w in ((8, 9), (10, 7), (12, 9), (14, 5), (16, 8)):
        c.rect(7, y, w, 1, P["rock"][2])
    for y in (1, 19):
        c.rect(4, y, 16, 1, P["lacquer"][4]).rect(4, y + 1, 16, 2, P["lacquer"][3]).rect(4, y + 3, 16, 1, P["lacquer"][1])
        c.rect(2, y + 1, 2, 2, P["brass"][3]).rect(20, y + 1, 2, 2, P["brass"][1])
        c.px(2, y + 2, P["brass"][2]).px(3, y + 2, P["brass"][2])
    return c.outline()


@icon("cmd_item")
def _() -> Cv:
    c = Cv(24, 24)
    b = P["blue"]
    ball(c, 11.5, 15, 9.6, 7.2, b[1:5], (-0.3, 0.35, 0.95))
    c.rect(4, 20, 16, 2, b[1]).rect(5, 21, 14, 1, b[1])
    c.line([(10, 9), (6, 13), (5, 17)], b[1]).line([(13, 9), (16, 13), (17, 17)], b[1]).line([(11, 10), (11, 14)], b[1])
    k = Cv(24, 24)
    k.grid(3, 1, [
        ".333..........33..",
        "343333......33322.",
        "3433332....333322.",
        ".333332333333322..",
        "...3323433223221..",
        "......34332.......",
        ".....2333221......",
        "......2221........",
    ], {"3": b[3], "4": b[4], "2": b[2], "1": b[1]})
    layer(c, k)
    return c.outline()


@icon("cmd_flee")
def _() -> Cv:
    c = Cv(24, 24)
    lg = ramp_legend(P["paper"], d=P["dirt"][0], e=P["dirt"][1], f=P["dirt"][2])
    c.grid(4, 4, [
        ".33...............",
        "3223..............",
        "32123......3333...",
        "32dd23...33212233.",
        "32ddd3333221221223",
        "322ddddde212212212",
        "3212ddeee122122112",
        "121212121212121210",
        ".0101010101010100.",
        "..eeeeeeeeeeeeee..",
    ], lg)
    c.outline()
    d = Cv(24, 24)
    d.grid(1, 14, [
        "...333.........",
        "..333322.......",
        ".33333322.33...",
        "3323332223332..",
        "33222323323322.",
        ".2332233232222.",
        "..22..22..22...",
    ], ramp_legend(P["ivory"]))
    d.outline()
    d.paste(c, 0, 0)
    return d


def arrow_ring(c: Cv, cx: float, cy: float, r0: float, r1: float, a0: float, a1: float, ramp: list[str]) -> None:
    """a0에서 a1(도, 시계 방향)로 도는 고리 화살표"""
    def at(x: int, y: int) -> str | None:
        dx, dy = x - cx, y - cy
        d = math.hypot(dx, dy)
        a = math.degrees(math.atan2(dy, dx)) % 360
        if not r0 <= d <= r1 or (a - a0) % 360 > a1 - a0:
            return None
        k = (d - r0) / (r1 - r0)
        lit = -(dx + dy) / d * (1 if k > 0.5 else -1)
        return ramp[2 if lit > 0.4 else 1 if lit > -0.7 else 0]

    each(c, at)


@icon("cmd_auto")
def _() -> Cv:
    c = Cv(24, 24)
    r = P["brass"][1:4]
    arrow_ring(c, 11.5, 11.5, 5.6, 9.1, 190, 325, r)
    arrow_ring(c, 11.5, 11.5, 5.6, 9.1, 10, 145, r)
    head = ["2222222", ".21111.", "..211..", "...1..."]
    lg = ramp_legend(P["brass"][1:4])
    c.grid(15, 8, head, lg)
    c.grid(2, 12, ["...2...", "..211..", ".21111.", "1111110"], lg)
    return c.outline()


# ---------- 자세 ----------
# 적의 머리 위에 뜨는 예고(icons_new.py의 tell_)와 같은 색을 쓴다. 맹공은 붉은 칼, 수비는 푸른 방패, 선공은 노란 번개, 반격은 보라 화살표

@icon("st_normal")
def _() -> Cv:
    c = Cv(24, 24)
    c.grid(4, 1, [
        "..Ff......fd.....",
        "..Fif....fid.....",
        "..FiFf..ffid.....",
        "..FFFFFFFFfd.....",
        "..FFFFFFFFfd.....",
        "..FFbFFFFbfd.....",
        "..FFbmmmmbfd.....",
        "..FFmmbbmmfd.....",
        "...FmmmmmMd......",
        "....fmmmMd.......",
        "..wwwrFfrvvv.....",
        ".wwwwwrrvvvuu.f..",
        ".wwwwwwrvvvvu.ff.",
        ".wwuwwwrvvuvu..fd",
        ".wwurrrrrRuvu..fd",
        ".FFuwwwrvvuff.ffd",
        ".FF.wwwrvvuffffd.",
        "....ppppqqo.dd...",
        "....ppp.qqo......",
        "....ppp.qqo......",
        "....ppo.qoo......",
        "...hhh..hhhh.....",
    ], {"F": P["fox"][3], "f": P["fox"][2], "d": P["fox"][1], "i": P["rose"][1], "m": P["ivory"][3], "M": P["ivory"][2],
        "h": P["hair"][1], "b": INK,
        "w": P["ivory"][3], "v": P["ivory"][2], "u": P["ivory"][1], "r": P["red"][2], "R": P["red"][1],
        "p": P["dirt"][3], "q": P["dirt"][2], "o": P["dirt"][1]})
    return c.outline()


@icon("st_assault")
def _() -> Cv:
    c = Cv(24, 24)
    for x, y, n in ((3, 4, 9), (1, 8, 6), (11, 18, 9), (6, 21, 8)):
        c.rect(x, y, n, 1, P["fire"][2]).rect(x, y, 3, 1, P["fire"][1]).rect(x + n - 3, y, 3, 1, P["fire"][3])
    c.outline()
    s = Cv(24, 24)
    sword(s, (2, 16.5), (22.5, 7.5), half=1.8, grip=6, guard=4, tip=5, metal=[*P["red"][0:4], "#ffffff"])
    layer(c, s)
    return c


@icon("st_guard")
def _() -> Cv:
    c = Cv(24, 24)
    blue, br = P["blue"], P["brass"]
    halves = [4, 6, 7, 8, 8.5, 8.5, 8.5, 8.5, 8.5, 8.5, 8.5, 8.5, 8.5, 8, 7.5, 7, 6, 5, 4, 2.6, 1]
    for j, hw in enumerate(halves):
        for x in range(24):
            u = x - 11.5
            if abs(u) > hw:
                continue
            y = 1 + j
            below = halves[j + 1] if j + 1 < len(halves) else 0
            above = halves[j - 1] if j else 0
            rim = abs(u) > hw - 2 or abs(u) > below or abs(u) > above
            if rim:
                c.px(x, y, br[3 if u < 0 and j < 12 else 2 if u < 4 and j < 16 else 1])
            else:
                c.px(x, y, blue[4 if u < -4 and j < 9 else 3 if u < 1 else 2])
    c.rect(11, 3, 2, 17, blue[1])
    ball(c, 11.5, 10.5, 3.8, 3.8, br, (-0.4, 0.15, 0.7))
    return c.outline()


@icon("st_first")
def _() -> Cv:
    c = Cv(24, 24)
    c.poly([(6, 1), (11, 1), (8, 8), (11, 8), (3, 21), (5, 12), (1, 12)], P["fire"][3])
    c.poly([(6, 2), (8, 2), (5, 10), (3, 10)], P["fire"][4])
    c.outline()
    b = Cv(24, 24)
    b.grid(9, 4, [
        ".wwwwvu.......",
        ".wwwwvu.......",
        ".wwwvvu.......",
        ".wwwvvu.......",
        ".wwwvvu.......",
        ".rrrrrR.......",
        ".hHHhhj.......",
        ".hHHhhj.......",
        ".hHHhhj.....j.",
        ".hHHHhhj...hj.",
        ".hHHHHhhhhhhj.",
        ".hHHHHHHhhhj..",
        ".hhhhhhhhhjj..",
        ".ppppppppp....",
    ], {"w": P["ivory"][3], "v": P["ivory"][2], "u": P["ivory"][1], "r": P["red"][2], "R": P["red"][1],
        "h": P["lacquer"][2], "H": P["lacquer"][3], "j": P["lacquer"][1], "p": P["rock"][4]})
    layer(c, b)
    return c


@icon("st_counter")
def _() -> Cv:
    c = Cv(24, 24)
    r = P["purple"][1:]

    def turn(x: int, y: int) -> str | None:
        d = math.hypot(x - 9.5, y - 11.5)
        if x > 9 or not 2.9 <= d <= 7.1:
            return None
        lit = -(x - 9.5 + y - 11.5) * (1 if d > 5 else -1)
        return r[3] if d > 6 and lit > 1 else r[1] if lit < -1 and not 3.9 < d < 6 else r[2]

    each(c, turn)
    c.rect(10, 5, 5, 4, r[2]).rect(10, 5, 5, 1, r[3]).rect(10, 8, 5, 1, r[1])
    c.rect(10, 15, 11, 4, r[2]).rect(10, 15, 11, 1, r[3]).rect(10, 18, 11, 1, r[1])
    c.poly([(15, 1), (15, 12), (21, 7), (21, 6)], r[2]).line([(15, 1), (21, 6)], r[3]).line([(15, 12), (21, 7)], r[1])
    return c.outline()


# ---------- 물건 ----------

@icon("it_coin")
def _() -> Cv:
    c = Cv(24, 24)
    br = P["brass"]
    c.oval(1, 1, 22, 22, br[1]).oval(1, 1, 21, 21, br[3]).oval(3, 3, 19, 19, br[1]).oval(4, 4, 17, 17, br[2])
    c.rect(8, 8, 8, 8, br[3]).rect(9, 9, 7, 7, br[0]).rect(9, 9, 6, 6, None)
    for x, y in ((11, 5), (11, 17), (5, 11), (17, 11)):
        c.rect(x, y, 2, 2, br[0])
    c.im.putpixel((8, 15), (*[int(br[1][i:i + 2], 16) for i in (1, 3, 5)], 255))
    return c.outline()


@icon("it_acorn")
def _() -> Cv:
    c = Cv(24, 24)
    fx, dt = P["fox"], P["dirt"]
    lathe(c, 11.5, 10, [7, 7, 7, 7, 6.6, 6, 5.5, 4.6, 3.6, 2.6, 1.2, 0.6], fx, (-0.6, -0.15, 0.4, 0.8), (2, 3, 2, 1, 0))
    k = Cv(24, 24)
    lathe(k, 11.5, 4, [4, 6.5, 8, 9, 9, 9, 8], dt[0:4], (-0.8, -0.1, 0.4, 0.8), (2, 3, 2, 1, 0))
    for y in range(5, 11):
        for x in range(24):
            if k.im.getpixel((x, y))[3] and (x + y * 2) % 4 == 0:
                k.px(x, y, dt[0] if x > 11 else dt[1])
    k.rect(11, 1, 2, 3, dt[2]).px(12, 3, dt[1]).px(13, 1, dt[2])
    layer(c, k)
    return c.outline()


@icon("it_meat")
def _() -> Cv:
    """나무 접시에 담은 삼색 송편"""
    c = Cv(24, 24)
    lq, lf = P["lacquer"], P["leaf"]
    # 굽이 달린 접시
    c.rect(1, 14, 22, 1, lq[4]).rect(1, 15, 22, 1, lq[3]).rect(16, 14, 7, 1, lq[3]).rect(16, 15, 7, 1, lq[2])
    c.rect(3, 16, 18, 1, lq[2]).rect(9, 17, 6, 2, lq[2]).rect(13, 17, 2, 2, lq[1]).rect(7, 19, 10, 2, lq[3]).rect(13, 19, 4, 2, lq[2])
    c.outline()

    def cake(x: int, y: int, ramp: list[str]) -> None:
        """둥근 등을 따라 손끝으로 꼭꼭 집은 자국이 있다"""
        t = Cv(24, 24)
        t.grid(x, y, [
            "...33.33....",
            ".3323323322.",
            "332332332322",
            "344433333222",
            "334333332222",
            ".3333332221.",
            "...222211...",
        ], ramp_legend([ramp[0], ramp[0], ramp[1], ramp[2], "#ffffff"]))
        layer(c, t)

    cake(6, 1, [P["ivory"][1], P["ivory"][2], P["ivory"][3]])
    cake(1, 7, [P["rose"][0], P["rose"][1], P["rose"][2]])
    cake(11, 7, [lf[2], lf[3], lf[4]])
    return c


@icon("it_wine")
def _() -> Cv:
    c = Cv(24, 24)
    st = P["steel"]
    # 흰 사발에 담긴 식혜. 밥알과 대추가 떠 있다
    for y in range(10, 21):
        half = 10.2 * math.sqrt(1 - ((y - 10) / 11.5) ** 2)
        for x in range(24):
            u = (x - 11.5) / half
            if abs(u) <= 1:
                c.px(x, y, st[4] if u < 0.2 else st[3] if u < 0.7 else st[2])
    c.rect(8, 20, 8, 2, st[2])
    ball(c, 11.5, 9.5, 10.4, 4, [st[3]] * 4)
    ball(c, 11.5, 9.5, 9, 2.9, [P["fox"][3]] * 4)
    c.dots([(5, 9), (6, 9), (8, 11), (9, 11), (14, 8), (15, 8), (17, 10), (18, 10), (12, 11), (9, 8), (10, 8)], P["ivory"][3])
    c.rect(11, 9, 3, 2, P["red"][2]).px(11, 9, P["red"][3])
    return c.outline()


@icon("it_sword")
def _() -> Cv:
    c = Cv(24, 24)
    sword(c, (5, 18), (21.5, 1.5), half=1.5, grip=6, guard=2.6, tip=3, ring=True, wrap=P["rock"][1:4])
    return c.outline()


@icon("it_dagger")
def _() -> Cv:
    c = Cv(24, 24)
    sword(c, (3.5, 19.5), (20.5, 2.5), half=3, grip=7, guard=5, tip=9, wrap=P["blue"][1:4])
    return c.outline()


def staff(c: Cv, p0: tuple[float, float], p1: tuple[float, float], half: float, r: float) -> None:
    dt = P["dirt"]
    bar(c, p0, p1, lambda t, s, n: None if abs(s) > half or not 0 <= t <= n else
        P["brass"][2 if s < 0 else 1] if t < 2 or n - 5 < t < n - 2.5 else dt[3 if s < -0.3 else 2 if s < half * 0.6 else 1])
    ball(c, p1[0], p1[1], r, r, P["red"], (-0.35, 0.2, 0.85))


@icon("it_staff")
def _() -> Cv:
    c = Cv(24, 24)
    staff(c, (2, 21), (16.5, 6.5), 1.2, 4.2)
    c.px(15, 4, P["ivory"][3])
    # 구슬을 받치는 놋쇠 발톱
    c.line([(12, 11), (10, 8), (11, 4), (13, 2)], P["brass"][3]).line([(12, 11), (15, 13), (19, 12), (21, 10)], P["brass"][1])
    c.rect(11, 11, 2, 2, P["brass"][2])
    return c.outline()


@icon("it_whisk")
def _() -> Cv:
    c = Cv(24, 24)
    bar(c, (21, 21), (11, 5), lambda t, s, n: None if abs(s) > 1.2 or not 0 <= t <= n else
        P["brass"][3 if s < 0 else 1] if t < 2 or t > n - 5 else P["lacquer"][4 if s < -0.3 else 3 if s < 0.6 else 1])
    c.grid(1, 1, [
        ".....33333...",
        "...333333322.",
        "..33323333322",
        ".333233322322",
        ".3323332221..",
        "33233322.1...",
        "33233322.....",
        "3233321......",
        "3233321......",
        "3323321......",
        "3323332......",
        ".3233321.....",
        ".33233321....",
        "..3323321....",
        "..33233221...",
        "...3323321...",
        "...3323321...",
        "...33.2321...",
        "....3..321...",
        "....3..32....",
        ".......3.....",
    ], ramp_legend(P["ivory"]))
    return c.outline()


@icon("it_armor")
def _() -> Cv:
    c = Cv(24, 24)
    st = P["steel"]
    rows = [(3, 8, 15, 20), (2, 9, 14, 21), (1, 22), (1, 22), (1, 22), (1, 22), (1, 22), (2, 21)]
    body = [(5, 18)] * 5 + [(4, 19)] * 3 + [(3, 20)] * 4 + [(3, 20)]
    mask: set[tuple[int, int]] = set()
    for j, r in enumerate(rows):
        for a, b in zip(r[::2], r[1::2]):
            mask |= {(x, 2 + j) for x in range(a, b + 1)}
    for j, (a, b) in enumerate(body):
        mask |= {(x, 9 + j) for x in range(a, b + 1)}
    for x, y in mask:
        k, m = (y - 2) % 3, (x + ((y - 2) // 3) * 2) % 4
        side = 1 if x > 15 else 0
        c.px(x, y, st[0] if m == 3 or (k == 2 and m != 1) else st[max(1, (4 if k == 0 else 3) - side - (1 if m == 2 else 0))])
    lq = P["red"]
    c.rect(5, 5, 1, 5, INK).rect(18, 5, 1, 5, INK)
    c.rect(3, 21, 18, 1, lq[1]).rect(3, 21, 10, 1, lq[2])
    c.rect(4, 13, 16, 2, lq[1]).rect(4, 13, 10, 1, lq[2]).rect(11, 13, 2, 2, P["brass"][3])
    for x, y in ((8, 2), (9, 3), (14, 3), (15, 2)):
        c.px(x, y, lq[2])
    c.rect(9, 4, 6, 1, lq[2])
    return c.outline()


@icon("it_robe")
def _() -> Cv:
    c = Cv(24, 24)
    c.grid(1, 2, [
        ".......333bb222.......",
        ".....33333bb22222.....",
        "...3333333bb2222222...",
        ".333333333bb222222222.",
        "33333333333bb222222221",
        "333333333333bb22222221",
        "3333233333333b22212221",
        "3333233333333b22212221",
        "33332333333333222.2221",
        "3332.33333333222.22221",
        "332..rrrrrrrrRRR..2221",
        "bb...333333r2222...bbb",
        ".....333233r2212......",
        ".....333233r2212......",
        "....3332333r22122.....",
        "....3332333r22122.....",
        "....3332333222122.....",
        "...333233332221222....",
        "...333233332221222....",
        "...bbbbbbbbbbbbbbb....",
    ], ramp_legend(P["ivory"], b=P["blue"][2], r=P["red"][2], R=P["red"][1]))
    return c.outline()


@icon("it_garb")
def _() -> Cv:
    c = Cv(24, 24)
    bl = P["blue"]
    c.grid(1, 2, [
        ".......rr2211rr.......",
        "......rrrrrrrRR.......",
        "....33.rrrrrRR.211....",
        "..33322.rrRR.211111...",
        ".3322222.22.21111111..",
        ".322222222b211111110..",
        "32222122222b211101110.",
        "32212222222b211110111.",
        "3221.222222b21111.1110",
        "3221.2222b221111..1110",
        "321..222b2211111...110",
        "321..22b22111111...110",
        "wwx..ddddddddeee...wxx",
        "wwx..dddYYyddeee...wxx",
        "wwx..22222111111...wxx",
        "22...222122111110...11",
        ".....222122110110.....",
        "....22221221101110....",
        "....11111111000000....",
    ], ramp_legend([bl[0], *bl[:3]], r=bl[3], R=bl[2], b=P["ivory"][2], w=P["ivory"][2], x=P["ivory"][1],
                   d=P["dirt"][3], e=P["dirt"][1], Y=P["brass"][3], y=P["brass"][1]))
    return c.outline()


# ---------- 상태(12x12) ----------

def small(rows: list[str], legend: dict[str, str], x: int = 1, y: int = 1) -> Cv:
    return Cv(12, 12).grid(x, y, rows, legend).outline()


SMALL: dict[str, tuple[list[str], dict[str, str]]] = {
    "s_poison": ([
        "....2.....",
        "....21....",
        "...221....",
        "...2211...",
        "..22211...",
        ".2322211..",
        ".2322211..",
        ".2222211..",
        "..22111...",
        "...111....",
    ], ramp_legend(P["heal"])),
    "s_stun": ([
        "....33....",
        "....32....",
        "...3322...",
        "3333222221",
        ".33322221.",
        "..332221..",
        "..332221..",
        ".33322221.",
        ".332..221.",
        ".3......1.",
    ], ramp_legend(P["brass"])),
    "s_charm": ([
        "..........",
        ".33...22..",
        "3433.2222.",
        "3432222221",
        "3322222221",
        ".32222221.",
        "..2222211.",
        "...22211..",
        "....211...",
        ".....1....",
    ], {"4": P["skin"][3], "3": P["red"][3], "2": P["red"][2], "1": P["red"][1]}),
    "s_curse": ([
        "..344433..",
        ".34443332.",
        ".34433332.",
        ".3##33##2.",
        ".3##33##2.",
        ".333##332.",
        "..333332..",
        "..3#3#2...",
        "..3#3#2...",
        "..........",
    ], ramp_legend(P["purple"])),
    "s_vajra": ([
        "....33....",
        "...3..1...",
        "...3321...",
        "..333221..",
        "..332221..",
        "..000000..",
        "..332221..",
        ".33322211.",
        ".33322211.",
        "....11....",
    ], ramp_legend(P["brass"])),
    "s_hide": ([
        "43......32",
        "4r3.33.3r2",
        "4rr33333r2",
        ".44333332.",
        ".43####32.",
        "43######32",
        "43#yy#yy#2",
        "43######32",
        ".44333322.",
        "4433333222",
    ], ramp_legend(P["blue"], y=P["brass"][3], r=P["rose"][1])),
    "s_double": ([
        "44......44",
        "443....443",
        ".443..443.",
        "..444443..",
        "...4443...",
        "..444343..",
        "bb43..43bb",
        ".bb....bb.",
        "rrbb..bbrr",
        "rr......rr",
    ], {"4": P["steel"][4], "3": P["steel"][3], "b": P["brass"][2], "r": P["red"][2]}),
    "s_burn": ([
        "....1.....",
        "....21....",
        "...121..1.",
        ".1.1221.1.",
        ".1123221..",
        ".12233221.",
        ".12344321.",
        ".12344321.",
        "..123321..",
        "...1111...",
    ], ramp_legend(P["fire"])),
}


# ---------- 창 테두리 ----------

def bevel(cv: Cv, mask: set[tuple[int, int]], hi: str, mid: str, lo: str) -> None:
    """왼쪽 위 모서리는 밝게, 오른쪽 아래 모서리는 어둡게 칠한 판"""
    for x, y in mask:
        if (x + 1, y) not in mask or (x, y + 1) not in mask:
            cv.px(x, y, lo)
        elif (x - 1, y) not in mask or (x, y - 1) not in mask:
            cv.px(x, y, hi)
        else:
            cv.px(x, y, mid)


def ring_rect(c: Cv, i: int, tl: str, br: str | None = None) -> None:
    """가장자리에서 i만큼 들어간 1px 네모 테두리"""
    w, h = c.w - 2 * i, c.h - 2 * i
    c.rect(i, i, w, 1, tl).rect(i, i, 1, h, tl)
    c.rect(i + 1, c.h - 1 - i, w - 1, 1, br or tl).rect(c.w - 1 - i, i + 1, 1, h - 1, br or tl)


def four(pts: set[tuple[int, int]], w: int, h: int) -> list[set[tuple[int, int]]]:
    """왼쪽 위 모서리 모양을 네 귀퉁이로 옮긴다"""
    return [
        set(pts),
        {(w - 1 - x, y) for x, y in pts},
        {(x, h - 1 - y) for x, y in pts},
        {(w - 1 - x, h - 1 - y) for x, y in pts},
    ]


def nail(c: Cv, x: int, y: int) -> None:
    c.rect(x, y, 3, 3, P["brass"][0]).rect(x, y, 2, 2, P["brass"][3]).px(x + 1, y + 1, P["brass"][2]).px(x + 2, y + 2, INK)


def ui_panel() -> Cv:
    """한지를 끼운 창틀. 휴대폰에서 자리를 덜 먹게 나무를 얇게 두른다"""
    c = Cv(32, 32)
    lq, br, pp = P["lacquer"], P["brass"], P["paper"]
    c.rect(0, 0, 32, 32, INK)
    ring_rect(c, 1, lq[4], lq[2])
    ring_rect(c, 2, lq[3], lq[1])
    ring_rect(c, 3, lq[2], lq[1])
    ring_rect(c, 4, INK)
    ring_rect(c, 5, br[2], br[1])
    ring_rect(c, 6, INK)
    c.rect(7, 7, 18, 18, pp[2])
    ring_rect(c, 7, pp[0], pp[2])
    ring_rect(c, 8, pp[1], pp[2])
    # 한지 섬유. 글자를 가리지 않게 드물게 둔다
    c.dots([(13, 14), (14, 14), (15, 13)], pp[3]).dots([(20, 20), (21, 21)], pp[3])
    plate = {(x, y) for y in range(1, 6) for x in range(1, 9)} | {(x, y) for y in range(1, 9) for x in range(1, 6)}
    plate -= {(8, 1), (8, 5), (1, 8), (5, 8), (7, 5), (5, 7)}
    plate |= {(6, 6)}
    for m in four(plate, 32, 32):
        c.dots({(x + i, y + j) for x, y in m for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))} - m, INK)
        bevel(c, m, br[3], br[2], br[1])
    for x, y in ((2, 2), (28, 2), (2, 28), (28, 28)):
        c.rect(x, y, 2, 2, br[0]).px(x, y, br[3])
    return c


def ui_dark() -> Cv:
    c = Cv(48, 48)
    lq, br, rk = P["lacquer"], P["brass"], P["rock"]
    c.rect(0, 0, 48, 48, INK)
    ring_rect(c, 1, lq[4], lq[2])
    ring_rect(c, 2, lq[3], lq[2])
    ring_rect(c, 3, lq[2], lq[1])
    ring_rect(c, 4, lq[1], lq[1])
    ring_rect(c, 5, INK)
    c.rect(6, 6, 36, 36, rk[0])
    ring_rect(c, 6, INK, rk[1])
    plate = {(x, y) for y in range(1, 5) for x in range(1, 10)} | {(x, y) for y in range(1, 10) for x in range(1, 5)}
    plate -= {(9, 1), (9, 4), (1, 9), (4, 9)}
    plate |= {(5, 5)}
    for m in four(plate, 48, 48):
        c.dots({(x + i, y + j) for x, y in m for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))} - m, INK)
        bevel(c, m, br[3], br[2], br[1])
    for x, y in ((2, 2), (44, 2), (2, 44), (44, 44)):
        c.rect(x, y, 2, 2, br[0]).px(x, y, br[3])
    return c


def button(state: str) -> Cv:
    c = Cv(24, 24)
    dt, br = P["dirt"], P["brass"]
    top = 1 if state == "down" else 0
    h = 24 - top
    c.rect(0, top, 24, h, INK)
    for x, y in ((0, top), (23, top), (0, 23), (23, 23)):
        c.px(x, y, None)
    if state == "down":
        c.rect(1, 2, 22, 21, dt[0]).rect(1, 2, 22, 2, INK).rect(1, 2, 1, 21, INK)
        c.rect(2, 22, 21, 1, dt[1])
    else:
        c.rect(1, 1, 22, 22, dt[1])
        c.rect(1, 1, 22, 1, dt[3]).rect(1, 2, 1, 20, dt[2]).rect(22, 2, 1, 20, dt[0])
        c.rect(1, 21, 22, 2, dt[0])
    if state == "on":
        for i, a, b in ((1, br[3], br[1]), (2, br[2], br[1])):
            ring_rect(c, i, a, b)
        ring_rect(c, 3, INK, dt[2])
    # 네 귀의 못
    if state != "on":
        for x, y in ((3, 4), (19, 4), (3, 18), (19, 18)):
            c.rect(x, y + top, 2, 2, br[0]).px(x, y + top, br[1 if state == "down" else 3])
    else:
        for x, y in ((1, 1), (20, 1), (1, 20), (20, 20)):
            c.rect(x, y, 3, 3, br[2]).px(x, y, br[3]).px(x + 2, y + 2, br[0]).px(x + 1, y + 1, P["fire"][4])
    return c


def ui_plate() -> Cv:
    c = Cv(72, 24)
    lq, br, rk = P["lacquer"], P["brass"], P["rock"]
    c.rect(0, 1, 72, 22, INK).rect(1, 0, 70, 24, INK)
    ring_rect(c, 1, lq[3], lq[1])
    ring_rect(c, 2, lq[2], lq[1])
    ring_rect(c, 3, INK)
    c.rect(4, 4, 64, 16, rk[0])
    ring_rect(c, 4, INK, rk[1])
    orn = ["111111111.....", "1111111111....", "11111111111...", "111111..1111..", "11111....111..", "11111....111..",
           "11111...111...", "111111........", "1111111.......", "11111111......", "111111111.....", "1111111111...."]
    half = {(1 + i, 1 + j) for j, row in enumerate(orn[:11]) for i, ch in enumerate(row) if ch == "1"}
    left = half | {(x, 23 - y) for x, y in half}
    for m in (left, {(71 - x, y) for x, y in left}):
        c.dots({(x + i, y + j) for x, y in m for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))} - m, INK)
        bevel(c, m, br[3], br[2], br[1])
    for x in (3, 66):
        nail(c, x, 10)
    return c


def ui_bar() -> Cv:
    c = Cv(24, 10)
    c.rect(0, 0, 24, 10, INK)
    ring_rect(c, 1, P["brass"][1], P["brass"][0])
    c.rect(2, 2, 20, 6, P["rock"][0])
    ring_rect(c, 2, INK, P["rock"][1])
    for x, y in ((0, 0), (23, 0), (0, 9), (23, 9)):
        c.px(x, y, None)
    return c


# ---------- 떠 있는 스틱 ----------

# 바탕의 너비(도트). src/scale.ts의 grip과 곱해 화면의 크기가 된다
STICK = 64


def ui_shut() -> Cv:
    """창 귀퉁이의 닫는 단추. 옻칠한 판에 놋쇠 가위표를 새긴다"""
    n = 20
    c, lq, br = Cv(n, n), P["lacquer"], P["brass"]
    c.rect(1, 0, n - 2, n, INK).rect(0, 1, n, n - 2, INK)
    for i, (lit, dim) in enumerate(((br[3], br[1]), (INK, INK), (lq[3], lq[1]))):
        ring_rect(c, i + 1, lit, dim)
    c.rect(4, 4, n - 8, n - 8, lq[2])
    for k in range(8):
        for x in (6 + k, n - 8 - k):
            c.rect(x, 6 + k, 2, 1, br[3] if k < 4 else br[2])
    return c


def fade(c: Cv, x: int, y: int, col: str, a: int) -> None:
    c.px(x, y, (*(int(col[i:i + 2], 16) for i in (1, 3, 5)), a))


def ui_stick() -> Cv:
    """스틱의 바탕. 지도가 비치는 먹빛 둥근 판에 놋쇠 테와 네 방향의 눈금을 둔다"""
    n = STICK
    c, mid, br = Cv(n, n), (n - 1) / 2, P["brass"]
    for y in range(n):
        for x in range(n):
            r = math.hypot(x - mid, y - mid)
            # 바깥에서부터 먹선, 놋쇠 테, 먹선, 속이 비치는 판
            deep = n / 2 - r
            if deep < -0.1:
                continue
            if deep < 1.1 or 2.6 <= deep < 3.6:
                fade(c, x, y, INK, 150)
            elif deep < 2.6:
                lit = (n - 1 - x - y) / n
                fade(c, x, y, br[3 if lit > 0.12 else 2 if lit > -0.2 else 1], 215)
            else:
                fade(c, x, y, INK, 86 if r > n / 4 else 58)
    for k in range(4):
        for d in range(-k, k + 2):
            for x, y in ((n // 2 - 1 + d, 6 + k), (n // 2 - 1 + d, n - 7 - k), (6 + k, n // 2 - 1 + d), (n - 7 - k, n // 2 - 1 + d)):
                fade(c, x, y, br[3], 225)
    return c


def ui_knob() -> Cv:
    """스틱의 손잡이. 가운데에 네모난 구멍이 난 엽전"""
    n = 30
    c, mid, br = Cv(n, n), (n - 1) / 2, P["brass"]
    for y in range(n):
        for x in range(n):
            r = math.hypot(x - mid, y - mid)
            lit = (n - 1 - x - y) / max(r, 0.1)
            if r > 14.7:
                continue
            if r > 13.6:
                c.px(x, y, INK)
            elif r > 11.2:
                c.px(x, y, br[3] if lit > 0.6 else br[1] if lit < -0.6 else br[2])
            elif r > 10.3:
                c.px(x, y, br[0] if lit > 0 else br[3])
            else:
                c.px(x, y, br[2])
    c.rect(10, 10, 10, 10, br[3]).rect(11, 11, 9, 9, br[1]).rect(11, 11, 8, 8, INK).rect(12, 12, 6, 6, P["rock"][0])
    # 네 쪽에 새긴 글자
    for x, y, rows in ((13, 5, ["####", ".##.", "####"]), (13, 22, ["#..#", ".##.", "#..#"]), (5, 13, ["#.#", "###", "#.#", "###"]), (22, 13, ["###", "#.#", "###", ".#."])):
        c.grid(x, y, rows, {"#": br[0]})
    return c


# ---------- 실행 ----------

def build() -> dict[str, tuple[Image.Image, dict | None]]:
    cells = {n: fn() for n, fn in ICONS.items()} | {n: small(*a) for n, a in SMALL.items()}
    im, pos = atlas(cells, width=264, pad=1)
    out: dict[str, tuple[Image.Image, dict | None]] = {"icons.png": (im, pos)}
    parts = {"ui_panel": ui_panel(), "ui_dark": ui_dark(), "ui_button": button("normal"), "ui_button_on": button("on"),
             "ui_button_down": button("down"), "ui_plate": ui_plate(), "ui_bar": ui_bar(), "ui_shut": ui_shut(), "ui_stick": ui_stick(), "ui_knob": ui_knob()}
    return out | {f"{n}.png": (cv.im, None) for n, cv in parts.items()}


def nine(im: Image.Image, w: int, h: int, bx: int, by: int) -> Image.Image:
    """CSS border-image repeat와 같은 방식으로 늘린다"""
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))

    def axis(v: int, size: int, full: int, b: int) -> int:
        if v < b:
            return v
        if v >= size - b:
            return full - (size - v)
        return b + (v - b) % (full - 2 * b)

    for y in range(h):
        for x in range(w):
            out.putpixel((x, y), im.getpixel((axis(x, w, im.width, bx), axis(y, h, im.height, by))))
    return out


def make_previews(done: dict[str, tuple[Image.Image, dict | None]], folder: Path) -> None:
    im, pos = done["icons.png"]
    preview(im, folder / "ui_icons_x4.png", 4)
    names = list(ICONS) + list(SMALL)
    for k in range(0, len(names), 12):
        row = Image.new("RGBA", (6 * 26, 2 * 26), (0, 0, 0, 0))
        for i, n in enumerate(names[k:k + 12]):
            p = pos[n]
            row.alpha_composite(im.crop((p["x"], p["y"], p["x"] + p["w"], p["y"] + p["h"])), (i % 6 * 26 + 1, i // 6 * 26 + 1))
        preview(row, folder / f"ui_icons_part{k // 12}.png", 9)
    preview(im, folder / "ui_icons_x1.png", 1)
    f = {n: done[f"{n}.png"][0] for n in ("ui_panel", "ui_dark", "ui_button", "ui_button_on", "ui_button_down", "ui_plate", "ui_bar")}
    s = Image.new("RGBA", (420, 252), (0, 0, 0, 0))
    s.alpha_composite(nine(f["ui_panel"], 200, 120, 10, 10), (4, 4))
    s.alpha_composite(nine(f["ui_dark"], 200, 120, 12, 12), (212, 4))
    for i, n in enumerate(("ui_button", "ui_button_on", "ui_button_down")):
        s.alpha_composite(nine(f[n], 72, 28, 8, 8), (4 + i * 80, 132))
    s.alpha_composite(nine(f["ui_plate"], 160, 24, 20, 8), (4, 168))
    s.alpha_composite(nine(f["ui_bar"], 120, 10, 3, 3), (180, 175))
    x = 4
    for n in f:
        s.alpha_composite(f[n], (x, 200))
        x += f[n].width + 4
    preview(s, folder / "ui_frames.png", 3)


# 뒤의 지도가 비쳐야 하는 그림
GLASS = {"ui_stick.png"}


def main() -> None:
    done = build()
    for name, (im, meta) in done.items():
        assert not off_palette(im), f"{name}: 공용 색에 없는 색 {off_palette(im)}"
        assert name in GLASS or set(im.getchannel("A").tobytes()) <= {0, 255}, f"{name}: 반투명 픽셀"
        save(im, name, meta)
    if "--preview" in sys.argv:
        make_previews(done, Path(sys.argv[sys.argv.index("--preview") + 1]))


if __name__ == "__main__":
    main()
