"""새 기술·합격기·노리개·물건·상태·화면용 아이콘.

실행: python3 tools/art/icons_new.py [--preview 폴더]
결과: public/assets/icons2.png, icons2.json
"""
from __future__ import annotations

import json
import math
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from PIL import Image

from pix import INK, PAL, SHEETS, Cv, atlas, off_palette, preview, save
from ui import badge, ball, bar, drop, each, framed, lathe, layer, ramp_legend, ring_rect, sword

P = PAL
WHITE = P["steel"][4]
SHEET_W = 256
Pt = tuple[float, float]
ICONS: dict[str, Callable[[], Cv]] = {}


# ---------- 보조 함수 ----------

def icon(name: str) -> Callable[[Callable[[], Cv]], Callable[[], Cv]]:
    def reg(fn: Callable[[], Cv]) -> Callable[[], Cv]:
        ICONS[name] = fn
        return fn
    return reg


def put(c: Cv, x: int, y: int, rows: Sequence[str], legend: dict[str, str]) -> Cv:
    """Cv.grid와 같되 모르는 글자와 캔버스 밖을 막는다"""
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            assert ch in legend, f"모르는 글자 {ch!r}: {row}"
            assert 0 <= x + i < c.w and 0 <= y + j < c.h, f"캔버스 밖: {row}"
            c.px(x + i, y + j, legend[ch])
    return c


def taper(c: Cv, p0: Pt, p1: Pt, half: float, cols: Sequence[str], peak: float = 0.5) -> None:
    """양 끝이 뾰족한 빛줄기. cols는 가운데부터 바깥 순서, peak는 가장 두꺼운 자리(0~1)"""
    def at(t: float, s: float, n: float) -> str | None:
        k = t / n
        if not 0 <= k <= 1:
            return None
        w = half * (k / peak if k < peak else (1 - k) / (1 - peak)) ** 0.7 + 0.35
        if abs(s) > w:
            return None
        return cols[min(len(cols) - 1, int(abs(s) / (half + 0.35) * len(cols)))]

    bar(c, p0, p1, at)


def flash(c: Cv, cx: float, cy: float, r: float, cols: Sequence[str]) -> None:
    """네 갈래 섬광. cols는 가운데부터"""
    def at(x: int, y: int) -> str | None:
        k = (math.sqrt(abs(x - cx)) + math.sqrt(abs(y - cy))) / math.sqrt(r)
        return cols[min(len(cols) - 1, int(k * len(cols)))] if k <= 1 else None

    each(c, at)


def twinkle(c: Cv, x: int, y: int, core: str, arm: str) -> None:
    c.dots([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], arm).px(x, y, core)


def spike(c: Cv, p0: Pt, p1: Pt, half: float, ramp: Sequence[str]) -> None:
    """얼음 기둥. 왼쪽 면은 밝고 오른쪽 면은 어둡다"""
    def at(t: float, s: float, n: float) -> str | None:
        if not 0 <= t <= n:
            return None
        w = half if t < n * 0.3 else half * (n - t) / (n * 0.7) + 0.2
        if abs(s) > w:
            return None
        return ramp[3] if s < -w * 0.45 else ramp[2] if s < w * 0.15 else ramp[1] if s < w * 0.7 else ramp[0]

    bar(c, p0, p1, at)


def clouds(c: Cv, puffs: Sequence[tuple[float, float, float, float]], ramp: Sequence[str]) -> None:
    t = Cv(c.w, c.h)
    for cx, cy, rx, ry in puffs:
        ball(t, cx, cy, rx, ry, list(ramp))
    layer(c, t)


# ---------- 전사 기술 ----------

@icon("sk_roar")
def _() -> Cv:
    c = badge(P["lacquer"])
    f = P["fire"]
    for r, col in ((8.6, f[3]), (11.2, f[2])):
        def arc(x: int, y: int) -> str | None:
            dx, dy = x - 11.5, y - 12
            wide = 26 if r < 10 else 38
            if abs(math.hypot(dx, dy) - r) > 0.62 or abs(math.degrees(math.atan2(dy, abs(dx)))) > wide:
                return None
            return col
        each(c, arc)
    # 코와 송곳니가 보이게 벌린 삽살개 주둥이
    m = Cv(24, 24)
    put(m, 5, 2, [
        "....333222....",
        "...3#####2....",
        "..3##hh###22..",
        "..3#######22..",
        ".333#####2222.",
        "333333#322222.",
        "3333333#332222",
        "33333##3##2221",
        "33####33###221",
        "3#ww######wv#1",
        "3#ww######wv#1",
        "3##w######v##1",
        ".2###tttt###1.",
        ".2##tTTttt##1.",
        ".2#wtTtttsv#1.",
        ".22#wttttv#11.",
        "..22#wwvv#11..",
        "...22222211...",
        "....222111....",
    ], ramp_legend(P["paper"], w="#ffffff", v=P["ivory"][3], t=P["red"][2], T=P["red"][3], s=P["red"][1], h=P["hair"][3]))
    layer(c, m)
    return framed(c)


@icon("sk_quake")
def _() -> Cv:
    c = badge(P["lacquer"])
    d = P["dirt"]
    g = Cv(24, 24)
    # 앞으로 올수록 벌어지는 틈의 왼쪽 끝과 오른쪽 끝(y=8부터)
    gap = [(12, 12), (11, 12), (11, 13), (12, 14), (13, 15), (12, 15), (10, 14), (8, 13), (8, 13), (9, 15), (11, 17), (10, 17), (8, 16), (7, 16), (6, 17)]
    for j, (a, b) in enumerate(gap):
        y = 8 + j
        for x in range(1, 23):
            if a <= x <= b:
                continue
            # 오른쪽 땅이 한 뼘 내려앉았다
            k = j if x < a else j - 2
            if k < 0:
                continue
            col = d[5] if k == 0 else d[4] if k < 7 else d[3]
            g.px(x, y, d[1] if x == a - 1 else d[5] if x == b + 1 else col)
        if j:
            g.rect(a, y, b - a + 1, 1, INK)
    for pts in ([(10, 14), (7, 13), (5, 14), (2, 13)], [(8, 17), (5, 18), (4, 20), (1, 21)], [(15, 13), (18, 14), (20, 13), (22, 14)], [(17, 18), (19, 18), (21, 20)]):
        g.line(pts, d[0])
    layer(c, g)
    r = Cv(24, 24)
    lg = ramp_legend(d[2:6])
    put(r, 3, 2, [".33.", "3322", "3221", ".11."], lg)
    put(r, 16, 3, [".332.", "33322", "32221", ".211."], lg)
    put(r, 11, 1, ["33.", "322", ".21"], lg)
    layer(c, r)
    c.dots([(9, 5), (14, 6), (21, 2), (2, 7)], d[4])
    return framed(c)


@icon("sk_oath")
def _() -> Cv:
    c = badge(P["lacquer"])
    h = Cv(24, 24)
    r = P["red"]
    # 발가락에 피를 묻혀 치켜든 삽살개 앞발. a와 b가 피다
    put(h, 4, 2, [
        "....aaa.aaa....",
        "...aabbabbaa...",
        ".aaaabbabbabaa.",
        "aabbabbabbabbab",
        "aabbaaababaabbb",
        "aaaaa3a33a3aabb",
        "3a3333333332a21",
        "333333kkk332221",
        "3333kkkkkkk2221",
        ".33kkkkkkkkk21.",
        ".33kkkkkkkkk21.",
        ".333kkk3kkk221.",
        "..33333333222..",
        "..33333332221..",
        "...333332221...",
        "...333332221...",
        "..wwwwwwwvvu...",
        "..wwwwwwvvvu...",
    ], ramp_legend(P["paper"], k=P["rose"][1], a=r[2], b=r[0], w=P["lacquer"][3], v=P["lacquer"][2], u=P["lacquer"][1]))
    # 손목까지 흘러내린 두 줄기
    h.rect(6, 8, 1, 6, r[2]).px(6, 14, r[3]).rect(16, 8, 1, 3, r[2]).px(16, 11, r[3])
    h.dots([(8, 2), (7, 3), (12, 2), (5, 4), (4, 5), (16, 4)], r[3])
    layer(c, h)
    t = Cv(24, 24)
    put(t, 18, 17, [".3.", ".2.", "322", "221", ".1."], ramp_legend(r))
    put(t, 2, 17, ["3", "2", "1"], ramp_legend(r))
    layer(c, t)
    return framed(c)


@icon("sk_skysplit")
def _() -> Cv:
    c = badge(P["lacquer"])
    f = P["fire"]
    # 갈라진 구름 사이로 드러난 하늘
    b = P["blue"]
    for y in range(1, 15):
        w = 7.6 - y * 0.3
        for x in range(1, 23):
            k = abs(x - 11.5) / w
            if k < 1:
                c.px(x, y, b[4] if y < 4 else b[3] if y < 9 else b[2])
    taper(c, (11.5, -6), (11.5, 14), 3, ["#ffffff", WHITE, b[4]])
    iv = P["ivory"]
    clouds(c, [(2, 4, 4.4, 3.6), (5, 8, 3.4, 2.8), (1.5, 12, 4.2, 3)], iv)
    clouds(c, [(21, 4, 4.4, 3.6), (18, 8, 3.4, 2.8), (21.5, 12, 4.2, 3)], iv)
    s = Cv(24, 24)
    sword(s, (11.5, 22.6), (11.5, 4), half=1.7, grip=4, guard=5, tip=5, wrap=P["red"][0:3])
    layer(c, s)
    c.dots([(5, 18), (18, 18), (3, 20), (20, 20)], f[2])
    return framed(c)


# ---------- 도적 기술 ----------

@icon("sk_venom")
def _() -> Cv:
    c = badge(P["blue"])
    h = P["heal"]
    d = Cv(24, 24)
    sword(d, (2.5, 20.5), (21, 2), half=2.9, grip=5, guard=4.4, tip=7)
    st = P["steel"]
    swap = {st[4]: h[3], st[3]: h[2], st[2]: h[1], st[1]: h[1]}
    q = d.im.load()
    for y in range(24):
        for x in range(24):
            wave = (0, 1, 1, 0, -1, -1)[(x + y) % 6]
            if q[x, y][3] and x - y > -4 + wave:
                col = "#%02x%02x%02x" % q[x, y][:3]
                if col in swap:
                    d.px(x, y, swap[col])
    # 칼날에서 흘러내리는 독
    put(d, 13, 13, ["22", "21", "21", ".1"], ramp_legend(h))
    put(d, 18, 8, ["22", "21", "21", "21", ".1"], ramp_legend(h))
    layer(c, d)
    t = Cv(24, 24)
    put(t, 16, 15, ["..3..", "..3..", ".332.", "33221", "32221", ".211."], ramp_legend(h))
    put(t, 12, 19, [".3.", "322", ".2."], ramp_legend(h))
    layer(c, t)
    c.dots([(5, 5), (9, 4)], h[2]).dots([(6, 9), (12, 2)], h[1])
    return framed(c)


@icon("sk_smoke")
def _() -> Cv:
    c = badge(P["blue"])
    iv = P["ivory"]
    t = Cv(24, 24)
    for cx, cy, r in ((12, 5.5, 4), (5.5, 9, 4), (18, 8.5, 4.2), (11.5, 11, 6.4), (4.8, 16.5, 4.2), (18.6, 16, 4.4), (11.5, 18, 5)):
        ball(t, cx, cy, r, r * 0.95, iv)
    layer(c, t)
    # 연기 틈으로 귀와 두 눈만 보인다
    put(c, 6, 6, [
        "##........##",
        "#r#......#r#",
        "#rr#....#rr#",
        "############",
        "############",
        "##ywb##ywb##",
        "##yyb##yyb##",
        ".##########.",
    ], {"#": P["blue"][0], "r": P["rose"][1], "w": INK, "y": P["brass"][3], "b": P["brass"][2]})
    return framed(c)


@icon("sk_vital")
def _() -> Cv:
    c = badge(P["blue"])
    p, f = P["purple"], P["fire"]
    b = Cv(24, 24)
    lathe(b, 10.5, 10, [2.4, 4.6, 7.2, 8.6, 9.2, 9.4, 9.4, 9.4, 9.4, 9.4, 9.4, 9.4, 9.4], p[0:4], (-0.8, -0.45, 0.2, 0.7), (2, 3, 2, 1, 0))
    layer(c, b)
    b = Cv(24, 24)
    put(b, 6, 2, [
        "33......21",
        "333....221",
        "3333333221",
        "3333332221",
        "3333322211",
        "3333322211",
        ".33322211.",
        "..222211..",
    ], ramp_legend(p))
    layer(c, b)
    # 가슴 한가운데를 찌르는 비수
    s = Cv(24, 24)
    sword(s, (21.8, 21.8), (10.5, 13.5), half=1.6, grip=3.6, guard=3, tip=3, wrap=P["red"][0:3])
    layer(c, s)
    flash(c, 10, 14, 8.4, ["#ffffff", f[4], f[3], f[2]])
    c.rect(8, 13, 5, 3, f[4]).rect(9, 12, 3, 5, f[4]).rect(9, 13, 3, 3, "#ffffff")
    return framed(c)


HOOD = [
    "44........32",
    "4r4.4333.3r2",
    "4rr4333333r2",
    "443333333322",
    "443333333222",
    "433333333222",
    "43kkkkkkkk22",
    "43kwIkkwIk22",
    "433kkkkkk222",
    ".3333333222.",
    "..33333222..",
    ".hh333322gg.",
    "hhhh3322gggg",
    "hhhhh32ggggg",
]


@icon("sk_shadow")
def _() -> Cv:
    c = badge(P["blue"])
    b = P["blue"]
    # 뒤로 갈수록 어두운 잔상. 두 귀가 다 보이도록 계단처럼 올려 세우고, 앞사람보다 약하게 외곽선도 어둡게 두른다
    for x, y, hi, lo in ((2, 2, b[2], b[1]), (6, 5, b[3], b[2])):
        t = Cv(24, 24)
        put(t, x, y, HOOD, {"4": hi, "3": lo, "2": lo, "r": lo, "k": b[0], "w": b[0], "I": b[0], "h": b[1], "g": b[1]})
        t.rect(x, y + 14, 12, 23 - y - 14, b[1]).rect(x + 2, y + 7, 2, 1, b[4])
        layer(c, t.outline(b[0]), outline=False)
    t = Cv(24, 24)
    put(t, 10, 8, HOOD, {"4": b[4], "3": b[3], "2": b[2], "r": P["rose"][2], "k": P["rock"][4], "w": P["brass"][3], "I": INK,
                         "h": P["hair"][2], "g": P["hair"][1]})
    t.rect(10, 22, 6, 1, P["hair"][2]).rect(16, 22, 6, 1, P["hair"][1])
    layer(c, t)
    return framed(c)


# ---------- 주술사 기술 ----------

@icon("sk_thunder")
def _() -> Cv:
    c = badge(P["purple"])
    f = P["fire"]
    for x in range(1, 23):
        k = abs(x - 9) / 9
        if k < 1:
            c.rect(x, 21, 1, 2, f[4] if k < 0.35 else f[3] if k < 0.65 else f[2])
    b = Cv(24, 24)
    b.poly([(12, 4), (5, 13), (10, 13), (7, 22), (18, 10), (12, 10), (17, 4)], f[3])
    b.poly([(13, 5), (8, 12), (12, 12), (9, 18), (15, 11), (10, 11), (15, 5)], f[4])
    layer(c, b)
    clouds(c, [(4, 4, 4.4, 3.6), (19.5, 4, 4.4, 3.6), (9, 3.4, 4, 3.4), (14.5, 4, 4.4, 3.6)], P["purple"][1:5])
    c.line([(18, 13), (20, 16), (18, 17), (20, 20)], f[4]).line([(4, 11), (3, 14), (5, 15), (3, 18)], f[4])
    return framed(c)


@icon("sk_frost")
def _() -> Cv:
    c = badge(P["purple"])
    ice = [P["foxfire"][0], P["foxfire"][1], P["foxfire"][2], P["foxfire"][3]]
    # 한 뿌리에서 부챗살로 솟는다
    for p0, p1, h in (((8, 22), (1.5, 11), 2), ((15, 22), (21.5, 10), 2), ((9, 22), (5.6, 4), 2.6),
                      ((14, 22), (18, 5), 2.6), ((11.5, 23), (11.5, 1), 3.4)):
        t = Cv(24, 24)
        spike(t, p0, p1, h, ice)
        layer(c, t)
    t = Cv(24, 24)
    for cx in (3, 8, 14, 20):
        ball(t, cx, 22.4, 3.6, 2.4, [ice[1], ice[2], ice[3], WHITE], (-0.6, -0.1, 0.4))
    layer(c, t)
    c.rect(10, 9, 1, 6, "#ffffff")
    twinkle(c, 3, 5, "#ffffff", ice[2])
    c.dots([(20, 3), (15, 2)], ice[3])
    return framed(c)


@icon("sk_ember")
def _() -> Cv:
    c = badge(P["purple"])
    f, r = P["fire"], P["rock"]
    lg = ramp_legend(f)
    put(c, 8, 5, ["...1....", "...11...", "...121..", "1.1221..", "11223211", "12233221", "12334321", "12344321", "12344321"], lg)
    put(c, 3, 11, ["..1..", ".121.", ".1321", "12431", "12431"], lg)
    put(c, 16, 10, ["..1..", ".11..", ".121.", "1231.", "13421", "13421"], lg)
    coal = [INK, r[0], r[1], r[2]]
    t = Cv(24, 24)
    for cx, cy, rx in ((5, 18.5, 4.4), (18, 18.5, 4.6), (11.5, 17.5, 4.6), (8, 21, 4), (15, 21.3, 4.2)):
        o = Cv(24, 24)
        ball(o, cx, cy, rx, 3.4, coal)
        layer(t, o)
    c.paste(t, 0, 0)
    # 숯에 남은 불씨
    for pts in ([(3, 18), (5, 19), (6, 18)], [(10, 17), (12, 18), (13, 17)], [(17, 18), (18, 17), (20, 18)], [(7, 21), (9, 21)], [(14, 21), (16, 22)]):
        c.line(pts, f[2])
        c.px(*pts[1], f[4])
    c.dots([(5, 6), (17, 4), (19, 8)], f[3]).dots([(6, 3), (14, 2), (3, 9)], f[2])
    return framed(c)


@icon("sk_meteor")
def _() -> Cv:
    c = badge(P["purple"])
    f = P["fire"]
    for x, y in ((3, 4), (8, 2), (21, 14), (2, 9)):
        c.px(x, y, P["purple"][4])
    twinkle(c, 18, 19, P["purple"][4], P["purple"][2])
    taper(c, (6, 17), (23, 1), 4.6, [f[4], f[3], f[2], f[1]], 0.18)
    taper(c, (3, 12), (14, 2), 0.9, [f[2], f[1]], 0.3)
    taper(c, (13, 19), (22, 10), 0.9, [f[2], f[1]], 0.3)
    s = Cv(24, 24)
    put(s, 2, 8, [
        "......4......",
        ".....443.....",
        ".....443.....",
        "....44433....",
        "4444444333332",
        ".44444433332.",
        "..444443332..",
        "...4444332...",
        "...4443332...",
        "..444433332..",
        "..4443.3332..",
        ".444.....332.",
        ".4.........2.",
    ], ramp_legend(f))
    layer(c, s)
    c.rect(6, 13, 2, 2, "#ffffff")
    return framed(c)


# ---------- 도사 기술 ----------

def leaf(c: Cv, p0: Pt, p1: Pt, half: float, ramp: Sequence[str]) -> None:
    def at(t: float, s: float, n: float) -> str | None:
        k = t / n
        if not 0 <= k <= 1:
            return None
        w = half * math.sin(math.pi * k ** 0.8) ** 0.8
        if abs(s) > w + 0.3:
            return None
        if abs(s) < 0.5:
            return ramp[0]
        if int(t + abs(s) * 0.8) % 4 == 0:
            return ramp[1]
        return ramp[3] if s < 0 else ramp[2]

    bar(c, p0, p1, at)


@icon("sk_purify")
def _() -> Cv:
    c = badge(P["teal"])
    f, h = P["foxfire"], P["leaf"][1:5]
    # 두 잎 사이로 떨어지는 물방울
    t = Cv(24, 24)
    leaf(t, (11.5, 21.5), (1.5, 11), 4.6, h)
    layer(c, t)
    t = Cv(24, 24)
    leaf(t, (11.5, 21.5), (21.5, 11), 4.6, h)
    layer(c, t)
    t = Cv(24, 24)
    drop(t, 11.5, 2, 14, 4.2, [f[1], f[2], f[3], "#ffffff"])
    layer(c, t)
    twinkle(c, 4, 5, "#ffffff", f[2])
    twinkle(c, 19, 6, "#ffffff", f[2])
    c.dots([(6, 9), (17, 3)], h[2])
    return framed(c)


@icon("sk_revive")
def _() -> Cv:
    c = badge(P["teal"])
    h = P["heal"]
    for y in range(1, 23):
        w = 5 + y * 0.2
        for x in range(1, 23):
            k = abs(x - 11.5) / w
            if k < 1:
                c.px(x, y, h[3] if k < 0.42 else h[2] if k < 0.75 else h[1])
    t = Cv(24, 24)
    iv, x3 = P["ivory"], P["fox"]
    put(t, 3, 2, [
        ".FF............ff.",
        ".FFF.F......f.fff.",
        ".www.FF....ff.vvv.",
        ".www.FiF..fif.vvv.",
        ".www.FFFFFFff.vvv.",
        ".www.FFFFFFff.vvv.",
        ".www.FbFFFFbf.vvv.",
        ".www.Fbmmmmbf.vvv.",
        ".wwww.mmbbmd.vvvv.",
        "..wwww.mmmd.vvvv..",
        "...wwwwwrrvvvvv...",
        "....wwwwrrvvvv....",
        ".....wwwrrvvv.....",
        ".....gggggGGG.....",
        ".....wwwwvvvv.....",
        "....wwwwwvvvvu....",
        "....wwww..vvvu....",
        "....www....vvu....",
        "...hhh......hhh...",
    ], {"F": x3[3], "f": x3[2], "d": x3[1], "i": P["rose"][1], "m": iv[3], "b": INK, "h": P["hair"][1],
        "w": iv[3], "v": iv[2], "u": iv[1], "r": P["red"][2], "g": P["teal"][2], "G": P["teal"][1]})
    layer(c, t)
    for x, y in ((2, 13), (21, 9), (3, 18), (20, 17)):
        c.px(x, y - 1, h[3]).rect(x, y, 1, 2, h[2])
    return framed(c)


def slip(c: Cv, x: int, y: int, w: int, h: int, ramp: Sequence[str]) -> None:
    """부적 종이. ramp는 어두운 색부터 셋"""
    c.rect(x, y, w, h, ramp[1]).rect(x, y, w, 1, ramp[2]).rect(x, y, 1, h, ramp[2])
    c.rect(x + w - 1, y + 1, 1, h - 1, ramp[0]).rect(x + 1, y + h - 1, w - 1, 1, ramp[0])


@icon("sk_might")
def _() -> Cv:
    c = badge(P["teal"])
    f = P["fire"]
    aura = Cv(24, 24)
    put(aura, 1, 1, [
        "..........1...........",
        "...1......11.....1....",
        "...11....121.1..11....",
        "...121...1221..121....",
        ".1.1221.122221122..1..",
        ".11.22222222222221.11.",
        ".121222222222222222211",
        "..12222222222222222221",
        "1.1222333333333322221.",
        "11222333333333333222..",
        "122223333333333332221.",
        "1222333333333333332221",
        ".122333333333333332221",
        "..12333333333333332221",
        "1.1233333333333333221.",
        "111233333333333333221.",
        "1212333333333333332211",
        "1222333333333333332221",
        ".122233333333333322221",
        "..1222333333333322221.",
        "...11222333333222211..",
        ".....111222222111.....",
    ], ramp_legend(f))
    c.paste(aura, 0, 0)
    t = Cv(24, 24)
    slip(t, 6, 3, 12, 18, P["red"][1:4])
    layer(c, t)
    y3 = P["brass"][3]
    put(c, 8, 5, [
        "...yy...",
        "yyyyyyyy",
        "...yy...",
        ".yyyyyy.",
        ".y.yy.y.",
        ".yyyyyy.",
        "...yy...",
        "yyyyyyyy",
        "...yy...",
        "..yyyy..",
        ".yy..yy.",
        "yy....yy",
        "yy...yyy",
    ], {"y": y3})
    return framed(c)


@icon("sk_judge")
def _() -> Cv:
    c = badge(P["teal"])
    f = P["fire"]
    for y in range(1, 22):
        w = 4 + max(0, y - 16) * 0.5
        for x in range(1, 23):
            k = abs(x - 11.5) / w
            if k < 1:
                c.px(x, y, "#ffffff" if k < 0.4 else f[4] if k < 0.7 else f[3])
    for rx, ry, col in ((10, 2.6, f[2]), (8, 2, f[3]), (6, 1.4, f[4]), (3.4, 0.9, "#ffffff")):
        c.oval(round(11.5 - rx + 0.5), round(20.5 - ry), int(rx * 2), max(2, round(ry * 2)), col)
    # 땅에서 튀는 빛
    for i in (1, -1):
        for x, y, n in ((6, 13, 2), (3, 15, 2), (4, 11, 1)):
            c.rect(x if i > 0 else 23 - x, y, 1, n, f[4]).px(x if i > 0 else 23 - x, y + n, f[3])
    clouds(c, [(3, 3, 4.6, 3.6), (7, 5.2, 3, 2.6), (3, 7, 3.2, 2.2)], P["ivory"])
    clouds(c, [(20, 3, 4.6, 3.6), (16, 5.2, 3, 2.6), (20, 7, 3.2, 2.2)], P["ivory"])
    return framed(c)


# ---------- 합격기 ----------

def gilt(a: str, b: str) -> Cv:
    """금테 바탕. 짝이 되는 두 직업의 색을 비스듬히 나눠 깐다"""
    c = Cv(24, 24)
    c.rect(0, 0, 24, 24, INK)
    for y in range(2, 22):
        for x in range(2, 22):
            c.px(x, y, P[a][0] if x + y < 23 else P[b][0])
    return c


def gilded(c: Cv) -> Cv:
    br = P["brass"]
    ring_rect(c, 0, INK)
    ring_rect(c, 1, br[3], br[1])
    c.px(22, 1, br[2]).px(1, 22, br[2])
    for x, y in ((2, 2), (21, 2), (2, 21), (21, 21)):
        i, j = (1 if x < 12 else -1), (1 if y < 12 else -1)
        c.px(x, y, br[2]).px(x + i, y, br[1]).px(x, y + j, br[1])
    return c


@icon("cb_cross")
def _() -> Cv:
    c = gilt("lacquer", "blue")
    f, b = P["fire"], P["blue"]
    t = Cv(24, 24)
    taper(t, (20.5, 2.5), (2.5, 20.5), 2.3, [WHITE, b[4], b[3]])
    layer(c, t)
    t = Cv(24, 24)
    taper(t, (2.5, 2.5), (20.5, 20.5), 2.3, [f[4], f[3], f[2]])
    layer(c, t)
    flash(c, 11.5, 11.5, 8.5, ["#ffffff", "#ffffff", f[4], f[3]])
    c.dots([(11, 4), (12, 19), (4, 12), (19, 11)], f[3])
    return gilded(c)


@icon("cb_flamesword")
def _() -> Cv:
    c = gilt("lacquer", "purple")
    f = P["fire"]
    # 곧추세운 칼을 감싼 불길. y=2부터 왼쪽·오른쪽 너비
    left = [0, 2, 2, 3, 5, 4, 4, 6, 8, 7, 6, 8, 9, 8, 8, 7, 5]
    right = [2, 1, 3, 5, 4, 4, 6, 5, 6, 8, 9, 7, 8, 9, 8, 6, 5]
    for j, (a, b) in enumerate(zip(left, right)):
        for x in range(24):
            dx = x - 11.5
            w = (a if dx < 0 else b) + 0.6
            k = abs(dx) / w
            if k <= 1:
                c.px(x, 2 + j, f[4] if k < 0.5 else f[3] if k < 0.7 else f[2] if k < 0.92 else f[1])
    c.dots([(4, 5), (19, 4), (3, 8), (20, 8), (7, 3)], f[2])
    s = Cv(24, 24)
    sword(s, (11.5, 21), (11.5, 2.6), half=1.7, grip=3.4, guard=4.6, tip=4, wrap=P["red"][0:3])
    layer(c, s)
    return gilded(c)


@icon("cb_bulwark")
def _() -> Cv:
    c = gilt("lacquer", "teal")
    h, st = P["heal"], P["steel"]

    def dome(x: int, y: int) -> str | None:
        d = math.hypot(x - 11.5, (y - 13) * 1.02)
        if d > 10:
            return None
        return h[3] if d > 9 else h[2] if d > 8 else h[1] if d > 6.6 else P["heal"][0]

    each(c, dome)
    t = Cv(24, 24)
    put(t, 5, 8, [
        "43.2......43.2",
        "4332.4332.4332",
        "43324333324332",
        "40324333324032",
        "40324333324032",
        "43324444324332",
        "43324300324332",
        "43323000024332",
        "43323000024332",
        "43323000024332",
        "43323000024332",
        "43323000024332",
        "44444444444443",
    ], ramp_legend(st) | {"0": INK})
    layer(c, t)
    c.rect(11, 15, 2, 5, P["fire"][2]).rect(11, 16, 1, 4, P["fire"][3])
    return gilded(c)


def firework(c: Cv, cx: int, cy: int, r: float, cols: Sequence[str], n: int = 8, first: int = 2) -> None:
    """cols는 바깥부터 안쪽"""
    for i in range(n):
        a = 2 * math.pi * i / n
        for k in range(first, int(r) + 1):
            u = k / r
            c.px(round(cx + math.cos(a) * k), round(cy + math.sin(a) * k), cols[0 if u > 0.8 else 1 if u > 0.45 else 2])
    twinkle(c, cx, cy, "#ffffff", cols[2])


@icon("cb_firedance")
def _() -> Cv:
    c = gilt("blue", "purple")
    f, x, r = P["fire"], P["foxfire"], P["red"]
    # 쏘아 올린 꼬리
    c.dots([(8, 17), (8, 18), (7, 20), (7, 21)], f[1]).dots([(16, 21)], r[1])
    firework(c, 8, 9, 6.6, [f[2], f[3], f[4]], 12, first=4)
    c.rect(7, 7, 3, 5, f[4]).rect(6, 8, 5, 3, f[4]).rect(7, 8, 3, 3, "#ffffff")
    firework(c, 17, 6, 4.4, [x[1], x[2], x[3]], first=2)
    firework(c, 16, 16, 5.4, [r[3], f[3], f[4]], 8)
    c.dots([(13, 16), (19, 16), (16, 13), (16, 19)], r[2])
    return gilded(c)


@icon("cb_lifeline")
def _() -> Cv:
    c = gilt("blue", "teal")
    t = Cv(24, 24)
    put(t, 3, 3, [
        "..222....2211..",
        ".23332..222211.",
        "233322222222211",
        "233222222222211",
        "232222222222211",
        "222222222222111",
        ".2222222222211.",
        ".2222222222111.",
        "..22222222111..",
        "...222222111...",
        "....2222111....",
        ".....22111.....",
        "......211......",
        ".......1.......",
    ], ramp_legend(P["red"]))
    layer(c, t)
    w = "#ffffff"
    # 갈라진 자리를 꿰맨 실
    c.line([(11, 5), (9, 8), (11, 11), (10, 15)], INK)
    for x, y in ((8, 6), (7, 9), (8, 12)):
        c.line([(x, y + 1), (x + 5, y - 1)], w)
    # 바늘과 귀에 꿴 실
    st = P["steel"]
    n = Cv(24, 24)
    n.line([(12, 21), (19, 14)], st[4]).line([(13, 21), (20, 14)], st[3]).rect(19, 13, 2, 2, st[4])
    layer(c, n)
    c.line([(13, 11), (16, 10), (19, 8), (21, 10), (20, 13)], w)
    return gilded(c)


@icon("cb_stormcall")
def _() -> Cv:
    c = gilt("purple", "teal")
    f = P["fire"]
    b = Cv(24, 24)
    b.poly([(10, 5), (7, 13), (11, 13), (9, 21), (17, 10), (12, 10), (15, 5)], f[3])
    b.poly([(11, 6), (9, 12), (12, 12), (11, 17), (15, 11), (11, 11), (13, 6)], f[4])
    layer(c, b)
    # 하늘로 치켜든 두 앞발. 왼쪽은 너구리 주술사, 오른쪽은 토끼 도사
    paw = [
        "...33...",
        "3.3PP3.2",
        "P33PP32P",
        "PP3333PP",
        "33PPPP32",
        "3PPPPPP2",
        "33333322",
        ".333322.",
        ".aabbbb.",
        "aaabbbbb",
    ]
    t = Cv(24, 24)
    put(t, 1, 12, paw, {"3": P["rock"][5], "2": P["rock"][4], "P": P["hair"][1],
                        "a": P["purple"][3], "b": P["purple"][2]})
    layer(c, t)
    t = Cv(24, 24)
    put(t, 1, 12, paw, {"3": P["ivory"][3], "2": P["ivory"][2], "P": P["rose"][2],
                        "a": P["ivory"][1], "b": P["ivory"][2]})
    layer(c, t.flip())
    clouds(c, [(5, 4, 4, 2.6), (18, 4, 4, 2.6), (11.5, 3.6, 4.6, 2.4)], P["purple"][1:5])
    return gilded(c)


# ---------- 노리개 ----------

@icon("ch_tusk")
def _() -> Cv:
    c = Cv(24, 24)
    iv, d = P["ivory"], P["dirt"]

    def at(x: int, y: int) -> str | None:
        dx, dy = x - 2, y - 3
        d0, a = math.hypot(dx, dy), math.degrees(math.atan2(dy, dx))
        k = (96 - a) / 104
        side = d0 - 13.6
        w = 5 * (1 - k) ** 0.55 + 0.4 if k < 1 else 0
        if not 0 <= k <= 1 or abs(side) > w:
            return None
        # 부러져 들쭉날쭉한 뿌리. 안쪽 결이 드러난다
        end = (0.02, 0.1, 0.18, 0.1, 0.04, 0.14, 0.22, 0.12, 0.04, 0.1, 0.02)[round(side + 5) % 11]
        if k < end:
            return None
        if k < end + 0.08:
            return d[3] if abs(side) < w - 1.2 else d[2]
        if k < end + 0.13:
            return d[4]
        u = side / w
        return "#ffffff" if -0.65 < u < -0.2 and k < 0.85 else iv[3] if u < 0.15 else iv[2] if u < 0.6 else iv[1]

    each(c, at)
    # 뿌리에서 번진 금
    c.line([(6, 17), (9, 16), (10, 14), (13, 13)], iv[0])
    c.outline()
    k = Cv(24, 24)
    put(k, 1, 7, [".33", "332", "22."], ramp_legend(iv))
    put(k, 6, 6, ["3", "2"], ramp_legend(iv))
    layer(c, k)
    return c


@icon("ch_gat")
def _() -> Cv:
    c = Cv(24, 24)
    h = P["hair"]
    # 챙
    for y in range(24):
        for x in range(24):
            u, v = (x - 11.5) / 11, (y - 12.5) / 3.6
            d = u * u + v * v
            if d <= 1:
                c.px(x, y, h[3] if d > 0.78 and v < 0.4 and u < 0.4 else h[1] if (x + y) % 2 == 0 and d < 0.78 else h[2])
    t = Cv(24, 24)
    lathe(t, 11.5, 3, [3, 3.6, 3.6, 3.6, 3.6, 4, 4, 4, 4, 4.5], h, (-0.75, -0.3, 0.2, 0.65), (2, 3, 2, 1, 0))
    t.rect(9, 3, 6, 1, h[3]).rect(8, 11, 8, 1, h[0])
    layer(c, t)
    c.outline()
    # 갓끈 구슬
    k = Cv(24, 24)
    br, r = P["brass"], P["red"]
    for i, (x, y) in enumerate(((5, 16), (5, 17), (6, 18), (7, 19), (8, 20), (9, 21), (10, 21), (11, 22))):
        for xx in (x, 23 - x):
            k.px(xx, y, br[3] if i % 3 == 0 else r[3] if i % 3 == 1 else r[2])
    k.outline()
    k.paste(c, 0, 0)
    return k


@icon("ch_foxbead")
def _() -> Cv:
    c = Cv(24, 24)
    fx, ff, iv = P["fox"], P["foxfire"], P["ivory"]
    # 구슬을 감아 오르는 꼬리의 등뼈: (x, y, 반지름)
    spine = [(3.5, 16.5, 1), (6, 19, 2), (10.5, 20, 2.6), (15, 18.6, 3.4), (18.2, 15, 3.6), (19, 10.5, 3.2), (18.4, 6.5, 2.4), (16.5, 3.6, 1.4), (14, 2, 0.6)]
    n = len(spine) - 1

    def tail(x: int, y: int) -> str | None:
        hit = None
        for i in range(n):
            for s in range(8):
                u = s / 8
                a, b = spine[i], spine[i + 1]
                sx, sy, r = (a[q] + (b[q] - a[q]) * u for q in range(3))
                d = math.hypot(x - sx, y - sy)
                if d <= r and (hit is None or d / r < hit[0]):
                    hit = (d / r, (i + u) / n, (x - sx) + (y - sy))
        if hit is None:
            return None
        _, k, lit = hit
        if k > 0.62 + (0.06 if x % 2 else 0):
            return "#ffffff" if lit < -0.6 else iv[3] if lit < 1.6 else iv[2]
        return fx[3] if lit < -1.4 else fx[2] if lit < 1.6 else fx[1]

    each(c, tail)
    c.outline()
    o = Cv(24, 24)
    ball(o, 9, 10.5, 6.4, 6.4, ff, (-0.35, 0.2, 0.85))
    o.rect(6, 7, 2, 2, "#ffffff")
    o.line([(11, 13), (8, 12), (8, 10), (10, 9)], ff[3])
    layer(c, o)
    return c


@icon("ch_gamtu")
def _() -> Cv:
    """겨울잠 이불. 별무늬 솜이불을 뒤집어쓰고 잠든 곰"""
    c = Cv(24, 24)
    r, n, y, iv, pp = P["red"], P["night"], P["brass"][3], P["ivory"], P["paper"]
    # 이불 밖으로 나온 두 귀
    t = Cv(24, 24)
    for x in (6, 17):
        ball(t, x, 4, 3.2, 3.2, n[1:5], (-0.3, 0.3, 0.8))
        ball(t, x, 4.5, 1.5, 1.5, [P["rose"][1]] * 4)
    layer(c, t)
    t = Cv(24, 24)
    lathe(t, 11.5, 4, [4, 6, 7, 7.6, 8, 8.4, 8.6, 8.8, 8.8, 8.8, 8.8, 9, 9.2, 9.6, 10, 10.4, 10.4, 10], r, (-0.95, -0.35, 0.85), (2, 2, 1, 0))
    layer(c, t)
    # 이불깃은 턱 밑에서 여며진다
    ball(c, 11.5, 11.6, 7, 6, [iv[2], iv[3], iv[3], iv[3]])
    ball(c, 11.5, 12, 6, 5.2, n[0:4], (-0.4, 0.1, 0.75))
    ball(c, 11.5, 14, 3.4, 2.6, pp)
    c.rect(10, 12, 4, 2, INK).px(10, 12, n[4]).rect(11, 14, 2, 1, INK)
    c.dots([(6, 10), (7, 11), (8, 11), (9, 10), (14, 10), (15, 11), (16, 11), (17, 10)], pp[3])
    c.line([(12, 18), (11, 21)], r[0]).line([(11, 18), (10, 21)], r[3])
    for x, z in ((5, 16), (6, 20), (17, 20), (19, 16)):
        twinkle(c, x, z, "#ffffff", y)
    return c


def coin(cx: float, cy: float, r: float) -> Cv:
    c = Cv(24, 24)
    br = P["brass"]

    def at(x: int, y: int) -> str | None:
        dx, dy = x - cx, y - cy
        d = math.hypot(dx, dy)
        if d > r:
            return None
        if abs(dx) < 1.1 and abs(dy) < 1.1:
            return INK
        lit = -(dx + dy)
        if d > r - 1.2:
            return br[3] if lit > 0 else br[1]
        if abs(dx) < 2.1 and abs(dy) < 2.1:
            return br[1] if lit > 0 else br[3]
        return br[2]

    each(c, at)
    return c


@icon("ch_deathcoin")
def _() -> Cv:
    c = Cv(24, 24)
    r = P["red"]
    # 꿰미 끈
    c.line([(17, 5), (20, 2), (22, 4), (18, 7)], r[2])
    c.line([(6, 17), (3, 19), (2, 22)], r[2]).line([(6, 18), (6, 22)], r[2])
    c.outline()
    for cx, cy in ((16, 7), (11.5, 11.5), (7, 16)):
        layer(c, coin(cx, cy, 5.3))
    return c


@icon("ch_pearl")
def _() -> Cv:
    c = Cv(24, 24)
    w = [P["night"][1], P["water"][1], P["water"][2], P["water"][3], P["water"][4]]
    edge = {2: 9, 3: 11, 4: 13, 5: 12, 6: 11, 7: 13, 8: 15, 9: 14, 10: 12, 11: 13, 12: 15, 13: 17, 14: 16, 15: 15, 16: 17, 17: 19, 18: 18, 19: 17, 20: 16, 21: 15}
    f = P["fire"]

    def at(x: int, y: int) -> str | None:
        u, v = (x - 12) / 10.2, (y - 11.5) / 10.2
        d = u * u + v * v
        if d > 1 or y not in edge or x > edge[y]:
            return None
        k = edge[y] - x
        if k < 4:
            return f[4] if k == 0 or k == 1 else f[3] if k == 2 else P["brass"][2]
        lit = -0.55 * u - 0.65 * v + 0.45 * math.sqrt(1 - d)
        return w[sum(lit > q for q in (-0.1, 0.3, 0.72, 0.93))]

    each(c, at)
    c.rect(6, 6, 2, 2, "#ffffff")
    c.outline()
    for x, y in ((19, 5), (21, 10)):
        k = Cv(24, 24)
        put(k, x - 1, y - 1, [".4.", "433", ".3."] if x < 20 else ["4", "3"], ramp_legend(w))
        layer(c, k)
    return c


@icon("ch_ironscale")
def _() -> Cv:
    c = Cv(24, 24)
    st, f = P["steel"], P["fire"]

    # 끝이 뾰족하고 가운데 등줄기가 선 쇠 비늘 한 장
    def scale(cx: float, cy: float) -> Cv:
        t = Cv(24, 24)

        def at(x: int, y: int) -> str | None:
            dx, dy = x - cx, y - cy
            if abs(dy) > 6:
                return None
            w = 5.2 * (6.4 - dy) / 5.4 if dy >= 1 else 5.2 if dy >= -3 else 5.2 + (dy + 3) * 1.2
            if abs(dx) > w:
                return None
            if w - abs(dx) < 1.1:
                return st[3 if dx < 0 else 0]
            return st[4] if abs(dx) < 0.8 else st[2 if dx < 0 else 1]

        each(t, at)
        return t

    # 위 비늘 둘이 아래 비늘을 덮는다
    for cx, cy in ((11.5, 16), (6.5, 7.4), (16.5, 7.4)):
        layer(c, scale(cx, cy))
    # 달궈졌던 금
    c.line([(19, 4), (17, 7), (19, 9), (17, 11)], f[1]).dots([(18, 6), (17, 7), (18, 8), (18, 10)], f[3])
    c.line([(10, 16), (12, 18), (11, 20)], f[1]).dots([(11, 17), (12, 18)], f[3])
    return c


# ---------- 물건 ----------

@icon("ginseng")
def _() -> Cv:
    c = Cv(24, 24)
    put(c, 3, 1, [
        "......rR.r........",
        ".....rrrRrR.......",
        "...33.rrRr..33....",
        ".3333..rR..33322..",
        "3333322.g.3332222.",
        ".332222.g333222...",
        "...2222gg222......",
        "......2gg2........",
    ], {"r": P["red"][2], "R": P["red"][3], "3": P["leaf"][4], "2": P["leaf"][3], "g": P["leaf"][2]})
    put(c, 3, 9, [
        "......dddd........",
        ".....ddccccb......",
        ".....dbbbbbb......",
        "d...dddcccccb...c.",
        ".d.ddddcccccbb.c..",
        "..dd.dddccccb.cb..",
        ".....dddccccb.....",
        "....dddccccbb.....",
        "....dddcbcccb.....",
        "...dddc..cccbb....",
        "..ddcc....cccb....",
        ".ddcb......cccb...",
        "dd.c.......c.cb...",
        "d..c......c...bb..",
    ], {"d": P["dirt"][5], "c": P["dirt"][4], "b": P["dirt"][3]})
    return c.outline()


@icon("talisman")
def _() -> Cv:
    c = Cv(24, 24)
    slip(c, 6, 1, 12, 21, [P["brass"][2], P["brass"][3], P["fire"][4]])
    # 접힌 아래 귀
    c.rect(16, 20, 2, 2, None).px(16, 20, P["fire"][4]).px(16, 19, P["fire"][4]).px(17, 19, P["fire"][4])
    put(c, 8, 3, [
        ".rrrrrr.",
        "...rr...",
        "rrrrrrrr",
        "r..rr..r",
        "rrrrrrrr",
        "...rr...",
        ".rrrrrr.",
        ".r.rr.r.",
        ".rrrrrr.",
        "...rr...",
        "rrrrrrrr",
        "...rr...",
        "..rrr...",
        ".rr.rr..",
        "rr...rr.",
        "r.....r.",
    ], {"r": P["red"][2]})
    return c.outline()


@icon("note")
def _() -> Cv:
    c = Cv(24, 24)
    iv, r = P["ivory"], P["rock"][2]
    # 반으로 접었다 편 종이. 아래 폭은 그늘진다
    for i in range(9):
        c.rect(6 - i // 3, 2 + i, 15, 1, iv[3])
        c.rect(3 + i // 3, 11 + i, 15, 1, iv[2])
    c.rect(4, 10, 15, 1, "#ffffff").rect(3, 11, 15, 1, iv[1])
    # 들린 아래 귀
    put(c, 16, 15, ["....", "...2", "..23", ".233"], {"2": iv[1], "3": iv[3]})
    c.dots([(19, 19), (18, 19), (19, 18)], None)
    for x, y, w in ((8, 4, 10), (7, 6, 7), (7, 8, 9), (6, 13, 9), (6, 15, 6), (7, 17, 5)):
        c.rect(x, y, w, 1, r)
        c.px(x + w // 2, y, iv[3] if y < 11 else iv[2])
    return c.outline()


@icon("letter")
def _() -> Cv:
    c = Cv(24, 24)
    iv = P["ivory"]
    c.rect(1, 5, 22, 15, iv[3]).rect(1, 19, 22, 1, iv[1]).rect(22, 5, 1, 15, iv[1])
    c.line([(2, 18), (9, 12)], iv[1]).line([(21, 18), (14, 12)], iv[1])
    c.poly([(1, 5), (22, 5), (12, 14), (11, 14)], iv[2])
    c.line([(1, 5), (11, 14)], iv[0]).line([(22, 5), (12, 14)], iv[0]).rect(1, 5, 22, 1, iv[3])
    c.outline()
    s = Cv(24, 24)
    ball(s, 11.5, 13, 3.7, 3.7, P["red"])
    s.rect(11, 12, 2, 2, P["red"][0])
    layer(c, s)
    return c


@icon("hammer")
def _() -> Cv:
    c = Cv(24, 24)
    d, st = P["dirt"], P["steel"]
    bar(c, (2.5, 21.5), (14, 10), lambda t, s, n: None if abs(s) > 1.5 or not 0 <= t <= n else
        P["lacquer"][3 if s < 0 else 2] if t < 5 else d[4 if s < -0.4 else 3 if s < 0.6 else 2])
    c.outline()
    h = Cv(24, 24)

    # 자루에 직각으로 꽂힌 쇠머리
    def block(t: float, s: float, n: float) -> str | None:
        if abs(s) > 4 or not -0.2 <= t <= n + 0.2:
            return None
        if t < 1.5:
            return WHITE
        if t > n - 1.5:
            return st[1]
        return st[4] if s < -2.7 else st[3] if s < 0 else st[2] if s < 2.5 else st[1]

    bar(h, (8, 4), (19, 15), block)
    layer(c, h)
    return c


@icon("scroll")
def _() -> Cv:
    c = Cv(24, 24)
    p, lq, r = P["paper"], P["lacquer"], P["red"]

    def at(t: float, s: float, n: float) -> str | None:
        if not 0 <= t <= n:
            return None
        if t < 3 or t > n - 3:
            return (P["brass"][3 if s < 0 else 1] if t < 1.5 or t > n - 1.5 else lq[4 if s < -0.4 else 3 if s < 1 else 1]) if abs(s) <= 2.2 else None
        if abs(s) > 4.4:
            return None
        if abs(t - n / 2) < 1.5:
            return r[3 if s < -2 else 2 if s < 2 else 1]
        return p[3] if s < -1 else p[2] if s < 1.6 else p[1] if s < 3.2 else p[0]

    bar(c, (2.5, 20.5), (20.5, 2.5), at)
    # 묶은 끈의 매듭
    put(c, 12, 12, ["33..22", "3233.2", ".2322.", "..22..", ".2.22.", "2...2."], ramp_legend(r))
    return c.outline()


@icon("map")
def _() -> Cv:
    c = Cv(24, 24)
    p = P["paper"]
    # 세 폭으로 접힌 종이
    for x0, y0, y1, col in ((1, 5, 2, p[3]), (8, 2, 5, p[2]), (15, 5, 2, p[3])):
        for i in range(7):
            top = round(y0 + (y1 - y0) * i / 6)
            c.rect(x0 + i, top, 1, 17, col).px(x0 + i, top + 16, p[1]).px(x0 + i, top, p[3])
    lf, wt = P["leaf"], P["water"]
    c.line([(21, 6), (17, 7), (14, 10), (10, 8), (7, 9)], wt[2]).line([(21, 7), (17, 8), (14, 11), (10, 9), (7, 10)], wt[3])
    put(c, 2, 7, [".33..", "3332.", "33222", ".g...", ".g..."], ramp_legend([lf[1], lf[2], lf[3], lf[4]], g=P["dirt"][1]))
    c.rect(8, 3, 1, 16, p[1]).rect(15, 6, 1, 15, p[1])
    r = P["red"][2]
    c.dots([(3, 18), (5, 17), (7, 16), (9, 17), (11, 18), (13, 18)], r)
    put(c, 16, 12, ["r...r", ".r.r.", "..r..", ".r.r.", "r...r"], {"r": r})
    return c.outline()


@icon("book")
def _() -> Cv:
    c = Cv(24, 24)
    b, iv = P["blue"], P["ivory"]
    c.poly([(6, 20), (20, 20), (21, 18), (21, 4), (19, 4)], iv[2])
    c.rect(4, 19, 17, 3, iv[3]).rect(5, 20, 16, 1, iv[1]).rect(19, 3, 2, 18, iv[2]).rect(20, 3, 1, 18, iv[1])
    c.rect(4, 21, 17, 1, b[1])
    c.rect(3, 1, 16, 19, b[2]).rect(3, 1, 16, 1, b[3]).rect(3, 1, 1, 19, b[3]).rect(18, 2, 1, 18, b[1]).rect(4, 19, 15, 1, b[1])
    # 꿰맨 실
    c.rect(15, 2, 1, 17, WHITE)
    for y in (4, 8, 12, 16):
        c.rect(15, y, 4, 1, WHITE)
    # 제목 종이
    c.rect(5, 3, 5, 12, iv[3]).rect(9, 3, 1, 12, iv[2])
    for y, w in ((5, 3), (7, 2), (9, 3), (11, 3), (13, 2)):
        c.rect(6, y, w, 1, INK)
    return c.outline()


@icon("crown")
def _() -> Cv:
    """세움 장식에 곱은옥을 단 금관"""
    c = Cv(24, 24)
    br, tl = P["brass"], P["teal"]
    side = [
        "..33..",
        "..32..",
        "3.32.2",
        "333222",
        "..32..",
        "3.32.2",
        "333222",
        "..32..",
        "..32..",
    ]
    put(c, 1, 7, side, ramp_legend(br)).grid(17, 7, side, ramp_legend(br))
    put(c, 8, 2, [
        "...33...",
        "..3332..",
        "...32...",
        "3..32..2",
        "3..32..2",
        "33333222",
        "...32...",
        "3..32..2",
        "3..32..2",
        "33333222",
        "...32...",
        "...32...",
        "...32...",
        "...32...",
    ], ramp_legend(br))
    # 앞으로 둥근 관테
    for x in range(1, 23):
        dip = round(2 * math.sqrt(max(0, 1 - ((x - 11.5) / 11) ** 2)))
        for j in range(6):
            c.px(x, 14 + dip + j, br[3] if j == 0 or (j < 5 and x < 5) else br[1] if j == 5 or x > 19 else br[2])
    for x, y in ((3, 17), (7, 18), (11, 18), (15, 18), (19, 17)):
        c.rect(x, y, 2, 2, tl[2]).px(x, y, tl[3]).px(x + 1, y + 1, tl[1])
    return c.outline()


@icon("stone")
def _() -> Cv:
    c = Cv(24, 24)
    iv, st, rk = P["ivory"], P["steel"], P["rock"]
    gray = [iv[0], iv[1], iv[2], iv[3]]
    # 납작하고 모난 돌. 위로 갈수록 작고 둥글다
    for cx, cy, rx, ry, e, ramp in ((11.5, 19, 9.8, 3.4, 3, gray), (13.2, 13.6, 6.9, 3, 3, st[0:4]),
                                    (9.8, 8.8, 5.6, 2.8, 3, gray), (11.5, 3.9, 3.6, 2.8, 2, rk[2:6])):
        t = Cv(24, 24)

        def slab(x: int, y: int) -> str | None:
            u, v = (x - cx) / rx, (y - cy) / ry
            if abs(u) ** e + abs(v) ** e > 1:
                return None
            lit = -0.35 * u - 0.95 * v
            return ramp[3 if lit > 0.62 else 2 if lit > -0.1 else 1 if lit > -0.72 else 0]

        each(t, slab)
        layer(c, t)
    c.line([(16, 18), (17, 20), (19, 20)], iv[0]).line([(11, 13), (12, 15)], st[0])
    # 이끼
    lf = P["leaf"]
    c.dots([(4, 17), (5, 17), (6, 17), (5, 18), (7, 16), (17, 12), (18, 12), (18, 13)], lf[3]).dots([(4, 18), (5, 16), (17, 11)], lf[4])
    return c


@icon("spring")
def _() -> Cv:
    c = Cv(24, 24)
    fx, w = P["fox"], P["blue"]
    # 바가지 손잡이
    bar(c, (12, 14), (21, 5), lambda t, s, n: None if abs(s) > 1.6 or not 0 <= t <= n else fx[3 if s < -0.4 else 2 if s < 0.7 else 1])
    c.outline()
    b = Cv(24, 24)

    def bowl(x: int, y: int) -> str | None:
        u, v = (x - 10) / 9, (y - 13) / (8.8 if y > 13 else 3.4)
        d = u * u + v * v
        if d > 1:
            return None
        lit = -0.6 * u - 0.5 * v + 0.45 * math.sqrt(1 - d)
        return fx[3 if lit > 0.55 else 2 if lit > -0.05 else 1 if lit > -0.5 else 0]

    each(b, bowl)
    for y in range(24):
        for x in range(24):
            u, v = (x - 10) / 7.8, (y - 13) / 2.6
            d = u * u + v * v
            if d <= 1:
                b.px(x, y, "#ffffff" if 0.08 < d < 0.2 and v > 0 else w[4] if d < 0.2 or (0.5 < d < 0.75 and u < 0) else w[3] if v > -0.3 else w[2])
    layer(c, b)
    d = Cv(24, 24)
    put(d, 7, 1, ["..4..", "..4..", ".443.", "44332", "43332", "33322", ".222."], {"4": w[4], "3": w[3], "2": w[2]})
    layer(c, d)
    return c


# ---------- 화면의 단추 ----------

@icon("mn_hero")
def _() -> Cv:
    """호패. 이름과 신분을 새겨 차고 다니던 나무패"""
    c = Cv(24, 24)
    d, br, r = P["dirt"], P["brass"], P["red"]
    # 매듭진 끈
    c.line([(12, 6), (9, 3), (10, 1), (14, 1), (15, 3), (12, 6)], r[2]).dots([(10, 1), (9, 2)], r[3])
    c.rect(11, 6, 2, 2, br[2]).px(11, 6, br[3])
    plate = {(x, y) for y in range(7, 23) for x in range(5, 19)} - {(5, 7), (6, 7), (5, 8), (18, 7), (17, 7), (18, 8), (5, 22), (18, 22)}
    for x, y in plate:
        c.px(x, y, d[4] if x < 7 or y == 7 else d[2] if x > 16 or y > 20 else d[3])
    c.dots([(9, 11), (9, 12), (15, 17), (15, 18), (8, 19)], d[2])
    # 새긴 글씨
    put(c, 8, 10, ["i..i...", "iiiiii.", "i..i...", ".......", ".iiii..", "i....i.", ".iiii..", ".......", "..ii...", "..ii..."], {"i": INK})
    return c.outline()


@icon("mn_skill")
def _() -> Cv:
    """벤 자리에서 빛이 튀는 칼"""
    c = Cv(24, 24)
    sword(c, (3, 20), (20, 3), half=1.7, grip=6, guard=3.4)
    top = Cv(24, 24)
    flash(top, 7.0, 7.0, 6.2, ["#ffffff", P["fire"][4], P["fire"][3], P["fire"][2]])
    flash(top, 18.0, 17.0, 4.6, ["#ffffff", P["foxfire"][3], P["foxfire"][2], P["foxfire"][1]])
    c.outline()
    layer(c, top)
    return c


@icon("mn_gear")
def _() -> Cv:
    c = Cv(24, 24)
    s, br = P["steel"], P["brass"]

    def at(x: int, y: int) -> str | None:
        dx, dy = x - 11.5, y - 11.5
        r = math.hypot(dx, dy)
        tooth = math.cos(math.atan2(dy, dx) * 8) > 0.05
        if r > (10.3 if tooth else 7.9) or r < 2.9:
            return None
        lit = (-dx - dy) / max(r, 0.1)
        if r < 4.3:
            return br[3 if lit > 0.5 else 1 if lit < -0.5 else 2]
        if 4.3 <= r < 5.3:
            return s[1]
        return s[4] if lit > 0.95 else s[3] if lit > 0 else s[2] if lit > -0.95 else s[1]

    each(c, at)
    return c.outline()


@icon("mn_guide")
def _() -> Cv:
    """갈피끈을 끼운 펼친 책"""
    c = Cv(24, 24)
    p, iv, b, r = P["paper"], P["ivory"], P["blue"], P["red"]
    c.rect(1, 6, 22, 14, b[2]).rect(1, 19, 22, 1, b[1]).rect(1, 6, 1, 14, b[3])
    for x in range(2, 22):
        side = x - 2 if x < 12 else 21 - x
        top = 5 - round(2.2 * math.sin(min(1, side / 9) * math.pi * 0.62))
        col = iv[3] if x < 11 else iv[2] if x in (11, 12) else p[3]
        c.rect(x, top, 1, 17 - (5 - top) // 2 - top + 1, col)
    c.rect(11, 4, 1, 15, iv[1]).rect(12, 4, 1, 15, iv[1])
    for y, w in ((7, 6), (10, 5), (13, 6)):
        c.rect(4, y, w, 1, P["hair"][2])
    # 오른쪽 쪽에는 물음표
    put(c, 14, 7, [".22.", "2..2", "...2", "..2.", "..2.", "....", "..2."], ramp_legend(r))
    c.rect(19, 3, 2, 8, b[3]).rect(19, 3, 1, 8, b[4])
    return c.outline()


@icon("cmd_rest")
def _() -> Cv:
    """초승달과 졸음"""
    c = Cv(24, 24)
    g = [P["brass"][1], P["brass"][2], P["brass"][3], P["fire"][4]]

    def at(x: int, y: int) -> str | None:
        d = math.hypot(x - 9.5, y - 13)
        if d > 8.6 or math.hypot(x - 14.2, y - 9.8) < 7.6:
            return None
        return g[3] if d > 7.4 and x < 8 else g[2] if x < 5 or d > 6.6 else g[1] if x < 9 else g[0]

    each(c, at)
    f = P["foxfire"]
    put(c, 12, 9, ["33333", "...3.", "..3..", ".3...", "22222"], ramp_legend(f))
    put(c, 17, 2, ["3333", "..3.", ".3..", "2222"], ramp_legend(f))
    return c.outline()


@icon("cmd_fast")
def _() -> Cv:
    c = Cv(24, 24)
    f = P["fire"]
    for x0, ramp in ((2, (f[2], f[1], f[0])), (11, (f[4], f[3], f[2]))):
        for j in range(16):
            k = j if j < 8 else 15 - j
            c.rect(x0 + k, 4 + j, 4, 1, ramp[0] if j < 6 else ramp[1] if j < 11 else ramp[2])
    return c.outline()


@icon("cmd_lead")
def _() -> Cv:
    """군사를 부리던 깃발"""
    c = Cv(24, 24)
    r, br, d = P["red"], P["brass"], P["dirt"]
    for j in range(13):
        for i in range(max(0, round(16 - abs(j - 5) * 1.9))):
            fold = math.sin(i * 0.62 + j * 0.25)
            c.px(6 + i, 4 + j, r[3] if fold > 0.55 else r[1] if fold < -0.6 else r[2])
    put(c, 9, 7, [".333.", "3...3", "3.3.3", "3...3", ".333."], ramp_legend(br))
    c.rect(4, 3, 2, 20, d[2]).rect(4, 3, 1, 20, d[4])
    c.rect(3, 1, 4, 3, br[2]).rect(3, 1, 2, 1, br[3]).rect(6, 2, 1, 2, br[1])
    return c.outline()


@icon("cmd_leave")
def _() -> Cv:
    """말아서 묶어 둔 깃발. 이번에는 지휘하지 않는다"""
    c = Cv(24, 24)
    r, br, d = P["red"], P["brass"], P["dirt"]
    for i in range(19):
        c.rect(3 + i, 20 - i, 2, 2, d[2]).px(3 + i, 20 - i, d[4])
    for i in range(12):
        wide = 3 if i in (0, 11) else 4
        for k in range(-wide, wide + 1):
            c.px(8 + i + (k + 1) // 2, 15 - i + k // 2, r[3] if k < -1 else r[2] if k < 2 else r[1])
    for at in (3, 8):
        for k in range(-4, 5):
            c.px(8 + at + (k + 1) // 2, 15 - at + k // 2, br[3] if k < 0 else br[2])
    c.rect(20, 1, 3, 3, br[2]).rect(20, 1, 2, 1, br[3])
    return c.outline()


@icon("cmd_undo")
def _() -> Cv:
    """되돌아가는 화살표"""
    c = Cv(24, 24)
    t = [P["teal"][1], P["teal"][2], P["teal"][3], P["heal"][3]]

    def at(x: int, y: int) -> str | None:
        d = math.hypot(x - 13, y - 13)
        ring = x >= 13 and 4.5 < d < 8.6
        top = 8 <= x < 13 and 4.4 < y < 8.6
        low = 6 <= x < 13 and 17.4 < y < 21.6
        head = 2 <= x < 9 and abs(y - 6.5) <= (x - 2) * 0.85 + 0.3
        if not (ring or top or low or head):
            return None
        return t[3] if (y < 6 and not ring) or (ring and d > 7.5 and y < 11) else t[2] if y < 12 else t[1] if y < 19 else t[0]

    each(c, at)
    return c.outline()


# ---------- 상태와 화면용(12x12) ----------

def small(rows: list[str], legend: dict[str, str]) -> Cv:
    assert len(rows) <= 10 and all(len(r) <= 10 for r in rows), f"12x12에 넘친다: {rows}"
    return put(Cv(12, 12), 1, 1, rows, legend).outline()


PAGE = {"3": P["ivory"][3], "2": P["ivory"][2], "1": P["ivory"][1], "#": INK, "r": P["red"][2], "q": P["red"][1]}

SMALL: dict[str, tuple[list[str], dict[str, str]]] = {
    "s_frost": ([
        "....44....",
        ".4..43..3.",
        "..4.43.3..",
        "...4433...",
        "4444433333",
        "4433322222",
        "...3322...",
        "..3.32.2..",
        ".3..32..2.",
        "....22....",
    ], {"4": "#ffffff", "3": P["foxfire"][3], "2": P["foxfire"][2]}),
    "s_taunt": ([
        ".33333333.",
        "3333rr3332",
        "3333rr3332",
        "3333rr3332",
        "3333rr3332",
        "3333333332",
        "3333rr3332",
        ".32222222.",
        "...322....",
        "...32.....",
    ], PAGE),
    "s_dodge": ([
        ".......44.",
        "..44...43.",
        ".4443.44..",
        ".44434443.",
        "4443344433",
        "4434443332",
        "3344433322",
        ".32.332.2.",
    ], ramp_legend(P["ivory"], **{"4": "#ffffff"})),
    "s_vamp": ([
        "....33....",
        "....32....",
        "...3322...",
        "..333222..",
        ".333ww222.",
        ".333ww222.",
        "33wwwwww22",
        "33wwwwww21",
        ".332ww221.",
        "..22ww11..",
    ], ramp_legend(P["red"], w="#ffffff")),
    "s_venom": ([
        "........33",
        ".......332",
        "......332.",
        ".....332..",
        "bb..332...",
        ".bb332..3.",
        "..bb2..32.",
        ".rrbb..21.",
        "rr..bb....",
        "r.........",
    ], ramp_legend(P["heal"], b=P["brass"][2], r=P["red"][2])),
    "s_echo": ([
        "2..2#4...3",
        "2222#44433",
        "2ww2#kykyk",
        "2222#kkkkk",
        ".22#.4433.",
        "222#444433",
        "222#4r4433",
        "222#444433",
        ".22#.44.33",
        ".22#.44.33",
    ], ramp_legend(P["blue"], k=P["rock"][4], y=P["brass"][3], w=P["blue"][4], r=P["red"][2])),
    "s_might": ([
        "....33....",
        "...3322...",
        "..333222..",
        ".33332222.",
        "3333322222",
        "...3322...",
        "...3322...",
        "...3322...",
        "...bbaa...",
        "...bbaa...",
    ], ramp_legend(P["red"], b=P["brass"][3], a=P["brass"][2])),
    "s_fear": ([
        "44......33",
        "4443443333",
        ".44444433.",
        "4ww44ww433",
        "4w#44w#333",
        "4444444333",
        "4#w#w#w#33",
        "4w#w#w#w33",
        ".43333332.",
        "..333322..",
    ], ramp_legend(P["blue"], w="#ffffff")),
    "s_dragged": ([
        "F..f......",
        "FFff...4..",
        "FbFb...44.",
        "FmmF.44443",
        ".mf..33332",
        "wwvv...32.",
        "wwvv...2..",
        "wwvv......",
        "gg.gg.....",
        "gg.gg.....",
    ], ramp_legend(P["fire"], F=P["fox"][3], f=P["fox"][2], b=INK, m=P["ivory"][3], w=P["ivory"][3], v=P["ivory"][2], g=P["rock"][3])),
    "s_eaten": ([
        "........44",
        ".......443",
        "......443.",
        "...4...3..",
        "..444.....",
        "b.4433....",
        "bb433.....",
        ".bb3......",
        "rrbb......",
        "rr.bb.....",
    ], ramp_legend(P["steel"], b=P["brass"][2], r=P["red"][2])),
    "s_ward": ([
        "44..43..32",
        "44..43..32",
        "4444433332",
        "4333333322",
        ".43333322.",
        ".433##322.",
        ".43####22.",
        ".43####22.",
        "443####332",
        "433####322",
    ], ramp_legend(P["steel"])),
    "s_broken": ([
        "bbbbb.....",
        "b444b.bbba",
        "b444.b33ra",
        "b4444.33ra",
        "b44444.3ra",
        "b4444.33ra",
        ".b44.333ra",
        ".b444.3ra.",
        "..bbb.3ra.",
        "....b..a..",
    ], {"4": P["lacquer"][4], "3": P["lacquer"][3], "r": P["lacquer"][2], "b": P["brass"][3], "a": P["brass"][1]}),
    # 눈썹을 세우고 이를 악문 얼굴
    "s_grit": ([
        "33......22",
        "333....222",
        "3#333322#2",
        "33##32##22",
        "3333332222",
        "3########2",
        "3ww#ww#ww2",
        "3########2",
        "3ww#ww#ww2",
        ".3######2.",
    ], {"3": P["fox"][3], "2": P["fox"][2], "w": "#ffffff", "#": INK}),
    "s_named1": ([
        "q333333332",
        "r333333332",
        "q333333332",
        "r33333##32",
        "q3#######2",
        "r3######32",
        "q333333332",
        "r333333332",
        "q333333332",
        "r222222221",
    ], PAGE),
    "s_named2": ([
        "q333333332",
        "r33333##32",
        "q33#####32",
        "r333333332",
        "q333333332",
        "r33333##32",
        "q3#######2",
        "r3######32",
        "q333333332",
        "r222222221",
    ], PAGE),
    "ui_sound": ([
        "...33...b.",
        "..333....b",
        ".3333.b..b",
        "33333..b.b",
        "33332..b.b",
        "33322..b.b",
        ".3322.b..b",
        "..222....b",
        "...22...b.",
    ], ramp_legend(P["ivory"], b=P["fire"][3])),
    "ui_mute": ([
        "...33.....",
        "..333.....",
        ".3333r...r",
        "33333.r.r.",
        "33332..r..",
        "33322.r.r.",
        ".3322r...r",
        "..222.....",
        "...22.....",
    ], ramp_legend(P["ivory"], r=P["red"][3])),
    "ui_gear": ([
        "...4433...",
        ".4.4433.3.",
        ".44443333.",
        "4443..3332",
        "443....332",
        "433....322",
        "4333..3322",
        ".33333222.",
        ".3.3322.2.",
        "...3322...",
    ], ramp_legend(P["steel"])),
    "ui_user": ([
        "FF......ff",
        "FiF....fif",
        "FiFFFFffif",
        "FFFFFFFfff",
        "FFbFFFFbff",
        "FFbmmmmbff",
        ".FmmbbmMf.",
        "..FmmmMf..",
        ".wwwrrvvv.",
        "wwwwwrvvvv",
    ], {"F": P["fox"][3], "f": P["fox"][2], "i": P["rose"][1], "b": INK, "m": P["ivory"][3], "M": P["ivory"][2], "w": P["ivory"][3], "v": P["ivory"][2], "r": P["red"][2]}),
    "ui_heart": ([
        ".333..222.",
        "3ww3322221",
        "3w33322221",
        "3333322221",
        "3333222211",
        ".33222211.",
        "..322211..",
        "...2211...",
        "....11....",
    ], ramp_legend(P["red"], w="#ffffff")),
    "ui_star": ([
        "....44....",
        "....43....",
        "...4433...",
        "4444433332",
        ".44443332.",
        "..444332..",
        "..443332..",
        ".44433332.",
        ".443..332.",
        ".4......2.",
    ], ramp_legend(P["fire"])),
    "ui_lock": ([
        "...4433...",
        "..44..33..",
        "..43..32..",
        "..43..32..",
        ".bbbbbbba.",
        ".bcccccca.",
        ".bcc##cca.",
        ".bcc##cca.",
        ".bcccccca.",
        ".aaaaaaaa.",
    ], ramp_legend(P["steel"], b=P["brass"][3], c=P["brass"][2], a=P["brass"][1])),
    "ui_check": ([
        ".........3",
        "........33",
        ".......332",
        "3.....332.",
        "33...332..",
        "332.332...",
        ".33332....",
        "..332.....",
        "...2......",
    ], ramp_legend(P["heal"])),
    "ui_save": ([
        "444www3443",
        "433wws3432",
        "433wws3432",
        "433wwww332",
        "4333333332",
        "43iiiiii32",
        "43i####i32",
        "43iiiiii32",
        "43i###ii32",
        "3222222222",
    ], ramp_legend(P["blue"], w=P["steel"][3], s=P["steel"][0], i=P["ivory"][3])),
    # 맞물린 고리 둘. 연계
    "ui_link": ([
        ".4444.....",
        "44..33....",
        "4....3....",
        "4..5553...",
        "33.5..55..",
        ".333..35..",
        "..5...35..",
        "..5....6..",
        "..55..66..",
        "...6666...",
    ], {"4": P["foxfire"][3], "3": P["foxfire"][2], "5": P["fire"][3], "6": P["fire"][2]}),
    # 적의 자세 예고. 풍경 위에서 한순간에 읽히도록 색과 윤곽을 서로 멀리 둔다
    "tell_assault": ([
        "...e...w32",
        "...ee.w322",
        "e.eoew322.",
        "eeoow322..",
        "eoow322...",
        "how322....",
        ".h322.....",
        ".ghh......",
        "gg.hh.....",
        "g...h.....",
    ], {"w": "#ffffff", "3": P["red"][3], "2": P["red"][2], "e": P["fire"][1], "o": P["fire"][2], "h": P["brass"][3], "g": P["lacquer"][3]}),
    "tell_guard": ([
        "3333333332",
        "3eeddddcc2",
        "3eed33ccb2",
        "3ed3322cb2",
        "3dd3221cb2",
        "3ddc21cbb1",
        ".3dcccbb1.",
        ".2dccbbb1.",
        "..2dcb1...",
        "...221....",
    ], ramp_legend(P["brass"], e=P["blue"][4], d=P["blue"][3], c=P["blue"][2], b=P["blue"][1])),
    "tell_first": ([
        "...w44433.",
        "..w44433..",
        "..w4433...",
        ".w44433...",
        ".w44444433",
        "....44433.",
        "...44332..",
        "..4433....",
        ".443......",
        "43........",
    ], ramp_legend(P["fire"], w="#ffffff")),
    "tell_counter": ([
        "...4......",
        "..44......",
        ".44444333.",
        "4444433333",
        ".4443..333",
        "..43....32",
        "...3....32",
        ".......332",
        ".33333332.",
        ".3332222..",
    ], ramp_legend(P["purple"])),
}


# ---------- 내보내기 ----------

NAMES24 = (
    [f"sk_{n}" for n in ("roar quake oath skysplit venom smoke vital shadow thunder frost ember meteor purify revive might judge").split()]
    + [f"cb_{n}" for n in "cross flamesword bulwark firedance lifeline stormcall".split()]
    + [f"ch_{n}" for n in "tusk gat foxbead gamtu deathcoin pearl ironscale".split()]
    + "ginseng talisman note letter hammer scroll map book crown stone spring".split()
    + "mn_hero mn_skill mn_gear mn_guide cmd_rest cmd_fast cmd_lead cmd_undo cmd_leave".split()
)
NAMES12 = (
    [f"s_{n}" for n in "frost taunt dodge vamp venom echo might fear dragged eaten ward broken grit named1 named2".split()]
    + [f"ui_{n}" for n in "sound mute gear user star lock check save link heart".split()]
    + [f"tell_{n}" for n in "assault guard first counter".split()]
)


def check(name: str, c: Cv) -> None:
    size = 24 if name in NAMES24 else 12
    assert (c.w, c.h) == (size, size), f"{name}: 크기 {c.w}x{c.h}"
    assert not (bad := off_palette(c.im)), f"{name}: 공용 색이 아니다 {bad}"
    assert {a for _, a in c.im.getchannel("A").getcolors()} <= {0, 255}, f"{name}: 반투명 픽셀"
    q = c.im.load()
    ink = tuple(int(INK[i:i + 2], 16) for i in (1, 3, 5))
    boxed = name.startswith(("sk_", "cb_"))
    for i in range(size):
        for x, y in ((i, 0), (i, size - 1), (0, i), (size - 1, i)):
            r, g, b, a = q[x, y]
            assert (a == 255 if boxed else True) and (a == 0 or (r, g, b) == ink), f"{name}: 가장자리에서 잘렸다 ({x},{y})"


def main() -> None:
    items = {n: fn() for n, fn in ICONS.items()} | {n: small(rows, lg) for n, (rows, lg) in SMALL.items()}
    names = {*NAMES24, *NAMES12}
    assert set(items) == names, f"이름이 어긋난다: {set(items) ^ names}"
    old = json.loads((SHEETS / "icons.json").read_text(encoding="utf-8"))
    assert not (dup := set(items) & set(old)), f"icons.json에 이미 있다: {dup}"
    if "--preview" in sys.argv:
        show(items, Path(sys.argv[sys.argv.index("--preview") + 1]))
    for n, c in items.items():
        check(n, c)
    im, pos = atlas({n: items[n] for n in NAMES24 + NAMES12}, SHEET_W)
    save(im, "icons2.png", pos)


def show(items: dict[str, Cv], out: Path) -> None:
    """이름 순서대로 늘어놓은 미리보기. 풀밭, 어두운 바탕, 한지 위에서 본다"""
    def lay(names: list[str], cols: int, cell: int) -> Image.Image:
        im = Image.new("RGBA", (cols * cell, -(-len(names) // cols) * cell), (0, 0, 0, 0))
        for i, n in enumerate(names):
            im.alpha_composite(items[n].im, (i % cols * cell + 1, i // cols * cell + 1))
        return im

    big, tiny = lay(NAMES24, 8, 26), lay(NAMES12, 11, 14)
    for i in range(0, len(NAMES24), 20):
        preview(lay(NAMES24[i:i + 20], 5, 26), out / f"big{i // 20}.png", 10)
    preview(tiny, out / "tiny.png", 11)
    for tag, bg in (("grass", "#4c5c2c"), ("dark", "#2c2420"), ("paper", "#d8c090")):
        board = Image.new("RGBA", (big.width, big.height + tiny.height + 2), (0, 0, 0, 0))
        board.alpha_composite(big, (0, 0))
        board.alpha_composite(tiny, (0, big.height + 2))
        preview(board, out / f"real_{tag}.png", 2, bg)


if __name__ == "__main__":
    main()
