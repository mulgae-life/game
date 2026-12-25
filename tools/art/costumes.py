"""승급 의상과 변형 그림.

- heroes_battle2/3.png: heroes_battle.png와 같은 규격. 1차·2차 승급 옷
- heroes_field2/3.png: heroes_field.png와 같은 규격. 같은 옷의 지도용 그림
- users.png/json: 마을로 돌아온 옛 이용자 여덟, 48x48 세 프레임(서기, 숨쉬기, 손 흔들기)
- mob_x*.png: 깨진 다람쥐·박쥐·여우, 48x48 다섯 프레임
- mob_lost*.png: 이름 없는 이용자, 64x64 다섯 프레임
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from PIL import Image

import heroes_battle as hb
import heroes_field as hf
from heroes_battle import (Body, Pose, Pt, add, boot, clip_line, digits, drape, hand, joint, lames, leg,
                           lie_boot, lie_shade, polar, scales, sleeve, stamp, tube)
from pix import INK, OUT, PAL, Cv, off_palette, rgba, save, sheet

FW = FH = 64
GROUND = hb.GROUND
WHITE = "#ffffff"

SKIN, HAIR, STEEL, LACQ = PAL["skin"], PAL["hair"], PAL["steel"], PAL["lacquer"]
BRASS, RED, BLUE, TEAL = PAL["brass"], PAL["red"], PAL["blue"], PAL["teal"]
IVORY, PURPLE, FIRE, DIRT = PAL["ivory"], PAL["purple"], PAL["fire"], PAL["dirt"]
NIGHT, VOID, FOXFIRE, WATER = PAL["night"], PAL["void"], PAL["foxfire"], PAL["water"]


# ---------------------------------------------------------------- 천과 끈

def smooth(pts: Sequence[Pt], n: int = 12) -> list[Pt]:
    """점들을 지나는 곡선"""
    out: list[Pt] = []
    last = len(pts) - 1
    for i in range(last):
        a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, last)]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3)
                             for p, q, r, s in zip(a, b, c, d)))
    return [*out, pts[-1]]


def along(path: Sequence[Pt], t: float) -> Pt:
    k = min(max(t, 0.0), 1.0) * (len(path) - 1)
    i = min(int(k), len(path) - 2)
    f = k - i
    return (path[i][0] + (path[i + 1][0] - path[i][0]) * f, path[i][1] + (path[i + 1][1] - path[i][1]) * f)


def cloth(back: Sequence[Pt], front: Sequence[Pt], ramp: Sequence[str], waves: float = 2.5, trim: str | None = None,
          rag: float = 0.0, phase: float = 0.0, size: int = FW) -> Cv:
    """두 모서리 사이에 펼친 천. 아래로 갈수록 주름이 깊다. rag는 끝이 해진 정도"""
    a, b = smooth(back), smooth(front)
    cv = Cv(size, size)
    for i in range(181):
        t = i / 180
        p, q = along(a, t), along(b, t)
        for j in range(141):
            u = j / 140
            if rag and t > 1 - rag * (0.5 + 0.5 * math.sin(u * 19 + phase * 3)) * (0.6 + 0.4 * math.sin(u * 7)):
                continue
            w = math.sin(math.tau * (u * waves + phase + 0.12 * math.sin(t * 5)))
            n = 1 + (w > 0.45) - (w < -0.55 + 0.4 * (1 - t)) + (u < 0.12)
            x, y = p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u
            cv.px(round(x), round(y), trim if trim and t > 0.93 else ramp[min(max(n, 0), len(ramp) - 1)])
    return cv


def stream(start: Pt, d0: float, d1: float, ln: float, wave: float = 0.0, n: int = 6) -> list[Pt]:
    """끈이 흐르는 길. 방향이 d0에서 d1로 바뀌고 wave만큼 물결친다"""
    out = [start]
    for i in range(n):
        k = i / (n - 1)
        out.append(polar(out[-1], d0 + (d1 - d0) * k + wave * math.sin(k * math.tau * 1.1), ln / n))
    return smooth(out, 4)


def band(path: Sequence[Pt], w: float, ramp: Sequence[str], tip: float = 0.8, end: Sequence[str] | None = None) -> Cv:
    """폭이 천천히 줄어드는 끈. end를 주면 끝부분 색이 바뀐다"""
    m = len(path) - 1
    cv = tube(path, [w + (tip - w) * (i / m) ** 2 for i in range(m + 1)], ramp)
    if end:
        k = int(m * 0.78)
        tube(path[k:], [w + (tip - w) * (i / m) ** 2 + 0.2 for i in range(k, m + 1)], end, into=cv)
    return cv


def silk(path: Sequence[Pt], w: float, ramp: Sequence[str], turns: float = 1.5, phase: float = 0.25) -> Cv:
    """비틀리며 흐르는 납작한 띠. 뒷면은 한 단계 어둡고 끝은 제비꼬리로 갈라진다"""
    m = len(path) - 1
    cv = Cv(FW, FH)
    for i in range(m):
        k = math.cos(math.pi * (turns * i / m + phase))
        wide = w * (0.5 + 0.5 * abs(k))
        tube([path[i], path[i + 1]], [wide, wide], ramp[1:] if k > 0 else ramp[:-1], into=cv)
    d = math.degrees(math.atan2(path[-1][1] - path[-3][1], path[-1][0] - path[-3][0]))
    for s in (-32, 32):
        tube([path[-1], polar(path[-1], d + s, w * 1.7)], [w * 0.6, 0.5], ramp[1:] if s < 0 else ramp[:-1], into=cv)
    return cv


def spots(cv: Cv, pts: Sequence[tuple[Pt, Sequence[str], dict[str, str]]]) -> Cv:
    """이미 칠한 곳 안에만 작은 무늬를 찍는다"""
    a = cv.im.load()
    for (x, y), rows, lg in pts:
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                xx, yy = round(x) + i, round(y) + j
                if ch in lg and 0 <= xx < FW and 0 <= yy < FH and a[xx, yy][3]:
                    a[xx, yy] = rgba(lg[ch])
    return cv


def studs(cv: Cv, o: Pt, c: str, step: int = 4) -> Cv:
    """두정(동그란 못머리)을 엇갈려 박는다. 가장자리에는 박지 않는다"""
    p = cv.im.load()
    ox, oy = round(o[0]), round(o[1])
    for y in range(1, FH - 1):
        for x in range(1, FW - 1):
            r, k = divmod(y - oy, step - 1)
            if k == 1 and (x - ox + (r % 2) * (step // 2)) % step == 0 and all(p[x + i, y + j][3] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                p[x, y] = rgba(c)
    return cv


def hem_line(cv: Cv, c: str, rows: int = 1, lined: bool = False) -> Cv:
    """옷자락 맨 아래 줄에 단을 두른다. lined면 외곽선은 건너뛴다"""
    p = cv.im.load()
    ink = rgba(INK)
    for x in range(cv.w):
        ys = [y for y in range(cv.h) if p[x, y][3] and not (lined and p[x, y] == ink)]
        for y in ys[-rows:]:
            p[x, y] = rgba(c)
    return cv


def swap_edge(cv: Cv, near: Sequence[str], to: str) -> Cv:
    """near 색에 닿은 외곽선만 빛나는 색으로 바꾼다"""
    p = cv.im.load()
    want, ink = {rgba(c) for c in near}, rgba(INK)
    hit = [(x, y) for y in range(cv.h) for x in range(cv.w) if p[x, y] == ink and any(
        0 <= x + i < cv.w and 0 <= y + j < cv.h and p[x + i, y + j] in want for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))]
    return cv.dots(hit, to)


# ---------------------------------------------------------------- 머리 장식

PAD = 8  # 머리 글자 지도 둘레의 여백. 장식이 들어갈 자리다
M_BRASS = dict(zip("xyzZ", BRASS))

PHOENIX = [
    "...........R.R.",
    "..o...o...ROOo.",
    ".oO..oO...OkOZZ",
    ".OO.oOO...OOO..",
    "oOZoOOZ..OOO...",
    "oOZOOZZ.ZOOo...",
    ".OOZOZZZZOOo...",
    "..OOZZZZOOo....",
    "...oOOOOOo.....",
    ".....ooo.......",
]
SPIKE = ["..4..", "..3..", "..3..", ".zZz.", "..y..", ".zZy."]
CORONET = [
    ".......R.......",
    "...Z..ZRZ..Z...",
    "...Z..zRz..Z...",
    ".Z.ZZ.zRz.ZZ.Z.",
    ".ZzzZzzRzzZzzZ.",
    ".zRzzzzZzzzzRz.",
    "yzzyyzzzzzyyzzy",
    "yy...yyyyy...yy",
]
STAR_PIN = ["..Z..", "..W..", "ZWWWZ", "..W..", "..Z.."]

# (직업, 단계) → 머리 색. 얼굴 색은 그대로 둔다
HEAD_COLORS: dict[tuple[str, int], dict[str, str]] = {
    ("warrior", 2): {**digits(STEEL), "x": BLUE[0], "y": BLUE[1], "z": BLUE[2], "Z": BLUE[3]},
    ("warrior", 3): {**digits([BRASS[0], BRASS[0], BRASS[1], BRASS[2], BRASS[3]]), "x": RED[0], "y": RED[1], "z": RED[2], "Z": RED[3]},
    ("rogue", 2): digits(NIGHT[1:]),
    ("rogue", 3): digits([VOID[1], PURPLE[0], PURPLE[1]]),
    ("mage", 2): digits(HAIR),
    ("mage", 3): digits(HAIR),
    ("taoist", 2): digits(HAIR),
    ("taoist", 3): digits(HAIR),
}


def head_im(who: str, tier: int, mood: str, ko: bool = False) -> Cv:
    """장식까지 단 머리. PAD만큼 여백이 있다"""
    rows = hb.head_rows(who, mood)
    lg = {**hb.FACE, **HEAD_COLORS[who, tier]}
    if who == "warrior":  # 투구 드림은 천이라 색이 다르다
        flap = str.maketrans("0123", "ABCD")
        rows = [r[:7].translate(flap) + r[7:] if j >= 10 else r for j, r in enumerate(rows)]
        lg |= dict(zip("ABCD", BLUE if tier == 2 else [RED[0], RED[0], RED[1], RED[2]]))
    cv = Cv(22 + PAD * 2, 21 + PAD * 2).grid(PAD, PAD, rows, lg)

    def deco(x: int, y: int, g: Sequence[str], extra: dict[str, str]) -> None:
        part = Cv(cv.w, cv.h).grid(PAD + x, PAD + y, g, {**M_BRASS, "k": INK, "W": WHITE, **extra})
        a, src = cv.im.load(), part.copy().outline().im.load()
        own = part.im.load()
        for yy in range(cv.h):
            for xx in range(cv.w):
                if src[xx, yy][3] and (own[xx, yy][3] or a[xx, yy][3]):
                    a[xx, yy] = src[xx, yy]

    if who == "warrior":
        pin = BRASS[3]
        for x, y in ((2, 12), (4, 14), (2, 16), (4, 18)):
            cv.px(PAD + x, PAD + y, pin)
        if tier == 2:
            deco(9, 8, ["ZWZ"], {"Z": STEEL[4]})
            if not ko:
                deco(9, -5, SPIKE, {"3": STEEL[2], "4": STEEL[4]})
        else:
            deco(12, 6, [".Z.", "ZOZ", ".Z."], {"O": FIRE[1]})
            if not ko:
                deco(4, -8, PHOENIX, {"o": FIRE[1], "O": FIRE[2], "Z": FIRE[3], "R": FIRE[1]})
    elif who == "rogue":
        if tier == 2:
            deco(8, 9, ["3444433332", "2333332221"], digits(STEEL))
        else:
            deco(7, 10, ["23333322221"], digits(PURPLE))
            deco(12, 9, [".4.", "343", ".3."], digits(PURPLE))
    elif who == "mage":
        if tier == 2:
            deco(3, 2, STAR_PIN, {})
        elif not ko:
            deco(3, -4, CORONET, {"R": FIRE[1]})
        else:
            deco(3, -2, CORONET[2:], {"R": FIRE[1]})
    elif tier == 2:
        deco(12, 6, [".3.", "343", "232", ".1."], {**digits(TEAL), "4": WHITE})
    else:
        deco(11, 5, ["..Z..", ".ZRZ.", "zZRZy", ".zzy."], {"R": RED[2]})
        deco(1, 10, ["yzZZZZZZZzzzzzzyyy"], {})
    return cv


def head(b: Body, who: str, tier: int, p: Pose) -> None:
    nx, ny = p["neck"]
    lay = Cv(FW, FH)
    lay.paste(head_im(who, tier, p["mood"]), round(nx - 10) - PAD, round(ny - 20) - PAD)
    b.put(lay)


def lie_head(who: str, tier: int, x: int, y: int) -> Cv:
    im = head_im(who, tier, "out", ko=True).im.transpose(Image.Transpose.ROTATE_90)
    lay = Cv(FW, FH)
    lay.paste(im, x - PAD, y - PAD)
    c = HEAD_COLORS[who, tier]
    ramp = [c["1"], c["2"], c["3"]] if who == "warrior" else [c["0"], c["1"], c["2"]]
    return lie_shade(lay, ramp, (x + 6, y + 11), 11)


# ---------------------------------------------------------------- 전사: 선봉장, 대장군

WAR_WEAR = {
    2: dict(coat=STEEL[1:], skirt=[STEEL[1], STEEL[2], STEEL[3], STEEL[3]], far=STEEL[0:3], arm=STEEL[1:4], sleeve=BLUE[0:3], pants=[NIGHT[0], NIGHT[1], NIGHT[2]], belt=BLUE[1:4], buckle=BRASS[1:],
            edge=STEEL[0], trim=BLUE[2], plume=BLUE[1:4], stud=BRASS[2]),
    3: dict(coat=BRASS, skirt=BRASS, far=BRASS[0:3], arm=BRASS[1:], sleeve=RED[0:3], pants=[RED[0], RED[0], RED[1]], belt=RED[0:3], buckle=[BRASS[1], BRASS[3], FIRE[4]],
            edge=BRASS[0], trim=RED[1], plume=[FIRE[1], FIRE[2], FIRE[3]], stud=FIRE[4]),
}
# 자세마다 봉황 꼬리깃이 흐르는 방향(시작, 끝)과 길이
PHOENIX_TAIL = [(205, 110, 20), (205, 118, 20), (205, 95, 18), (190, 172, 22), (195, 195, 19), (200, 75, 18), None, (205, 110, 20)]
# 자세마다 망토의 뒷모서리와 앞모서리. 목 기준
CAPE: list[tuple[list[Pt], list[Pt]] | None] = [
    ([(-9, 2), (-18, 13), (-24, 26)], [(4, 3), (3, 15), (1, 28)]),
    ([(-9, 2), (-19, 12), (-26, 24)], [(4, 3), (3, 15), (0, 27)]),
    ([(-8, 2), (-14, 13), (-20, 24)], [(5, 3), (4, 14), (2, 26)]),
    ([(-6, 1), (-20, 0), (-34, 5)], [(0, 6), (-14, 13), (-29, 20)]),
    ([(-8, 1), (-18, 4), (-25, 0)], [(3, 5), (-10, 18), (-23, 18)]),
    ([(-8, 2), (-14, 12), (-17, 23)], [(5, 3), (4, 14), (3, 25)]),
    None,
    ([(-9, 2), (-18, 13), (-25, 25)], [(4, 3), (3, 15), (0, 28)]),
]
SASH = [(150, 95, 18), (160, 100, 18), (120, 85, 17), (165, 180, 20), (190, 215, 19), (130, 80, 16), (0, 0, 0), (150, 95, 18)]

PAULDRON2 = [
    "....444....",
    "..3444332..",
    ".344433322.",
    "BCCCCBBBBBA",
    "34443333222",
    "34433332221",
    "BCCCCBBBBAA",
    "34433332221",
    ".223332211.",
]
PAULDRON3 = [
    ".Z.........",
    ".ZZ...ZZ...",
    "..zZZZzzzy.",
    ".zZZWZzzzyy",
    ".ZZWZzzzzyy",
    "xyyyyyyyxxx",
    "zZZZzzzzyyx",
    "zZZzzzzyyyx",
    "xyyyyyyyxxx",
    ".RrRrRrRrA.",
    ".r.r.r.r.A.",
]


def pauldron(p: Pt, tier: int) -> Cv:
    if tier == 2:
        return stamp(PAULDRON2, {**digits(STEEL), "A": BLUE[0], "B": BLUE[1], "C": BLUE[2]}, p[0] - 5, p[1] - 5)
    return stamp(PAULDRON3, {**M_BRASS, "W": FIRE[4], "R": RED[2], "r": RED[1], "A": RED[0]}, p[0] - 5, p[1] - 6)


def tassel(p: Pt, deg: float, ramp: Sequence[str], ln: float = 7) -> Cv:
    path = stream(p, deg, 95, ln)
    return tube([path[0], path[len(path) // 2], path[-1]], [0.9, 1.4, 1.5], ramp)


def blade(p: Pt, deg: float, ln: float, tier: int) -> Cv:
    """승급한 전사의 칼. 2단은 푸른 술, 3단은 금빛 날개 코등이와 붉은 술"""
    pommel = polar(p, deg + 180, 5.5)
    cv = tassel(pommel, 120, BLUE[1:4] if tier == 2 else RED[1:4])
    tube([polar(p, deg + 180, 4), p], [1.2, 1.2], [BLUE[0], BLUE[1], BLUE[2]] if tier == 2 else [RED[0], RED[1], RED[2]], into=cv)
    tube([pommel], [1.7], STEEL[2:] if tier == 2 else BRASS[1:], into=cv)
    guard = polar(p, deg, 3)
    w = 2.5 if tier == 2 else 3.0
    lit = 1 if math.cos(math.radians(deg + 90)) * hb.LIGHT[0] + math.sin(math.radians(deg + 90)) * hb.LIGHT[1] > 0 else -1
    ramp = [STEEL[2], STEEL[3], STEEL[4], WHITE] if tier == 2 else [BRASS[1], STEEL[3], STEEL[4], WHITE]

    def tex(t: float, s: float, _n: int) -> int:
        k = s * lit
        return 3 if k > 1.2 else 2 if k > 0.3 else 0 if abs(k) <= 0.45 and t < ln - 7 else 1

    tube([polar(guard, deg, 1), polar(guard, deg, ln - 4), polar(guard, deg, ln)], [w, w, 0.4], ramp, tex=tex, into=cv)
    r = 3.6 if tier == 2 else 4.6
    gold = STEEL[2:] if tier == 2 else BRASS[1:]
    for s in (-90, 90):
        tube([guard, polar(polar(guard, deg + s, r), deg, 0 if tier == 2 else 1.6)], [1.5, 1.0], gold, into=cv)
    return cv


def coat(p: Pose, st: dict, tier: int) -> Cv:
    """무릎까지 내려오는 갑옷 자락. 앞이 트여 다리가 보인다"""
    P = p["pelvis"]
    h0, h1 = p.get("hem", (-10, 10))
    low = P[1] + 10
    cv = drape([(P[1] - 1, P[0] - 7, P[0] + 7), (low, P[0] + h0 * 1.25, P[0] + h1 * 1.12)], st["skirt"],
               tex=scales if tier == 3 else None, folds=[(0.28, 0.3)] if tier == 2 else [], curve=1)
    if tier == 2:
        studs(cv, P, st["stud"])
    hem_line(cv, st["trim"], 2)
    slit = Cv(FW, FH).poly([(round(P[0] + 1), round(P[1] + 3)), (round(P[0] + 5), round(low + 2)), (round(P[0] - 2), round(low + 2))], WHITE)
    a, s = cv.im.load(), slit.im.load()
    for y in range(FH):
        for x in range(FW):
            if s[x, y][3]:
                a[x, y] = (0, 0, 0, 0)
    return cv


def draw_warrior(p: Pose, tier: int, i: int) -> Cv:
    st = WAR_WEAR[tier]
    b = Body()
    P, N = p["pelvis"], p["neck"]
    if tier == 3:
        back, front = CAPE[i]
        b.put(cloth([add(N, q) for q in back], [add(N, q) for q in front], RED[0:3], trim=BRASS[2], phase=i * 0.13))
    else:
        d0, d1, ln = SASH[i]
        b.put(band(stream(add(P, (-6, 0)), d0, d1, ln, 18), 1.7, BLUE[0:3], 1.6, BLUE[1:4]), BLUE[0])
    sf = add(N, (7, 6))
    e, h = joint(sf, p["far"], 8, 8, p.get("fbend", 1))
    b.put(tube([sf, e, h], [3.4, 3.2, 2.6], [st["sleeve"][0], st["sleeve"][0], st["sleeve"][1]]))
    b.put(tube([polar(h, math.degrees(math.atan2(e[1] - h[1], e[0] - h[0])), 4), h], [2.9, 2.6], st["far"], tex=lames))
    b.put(hand(h, 2.5))
    b.put(tube([add(N, (8, 5))], [4.6], st["far"]))
    for side, foot, kind, ramp in (("f", p["ffoot"], p.get("fkind", "flat"), 0), ("n", p["nfoot"], p.get("nkind", "flat"), 1)):
        hip = (P[0] + (4 if side == "f" else -4), P[1] + 2)
        k, a = leg(hip, foot, GROUND - 5, p.get("fcrouch", 1.12) if side == "f" else p.get("crouch", 1.12))
        b.put(tube([hip, k, a], [4.6, 4.2, 3.4], st["pants"] if side == "n" else [st["pants"][0], st["pants"][0], st["pants"][1]]))
        greave = st["arm"] if side == "n" else st["far"]
        b.put(tube([polar(a, -90, 4), a], [3.3, 3.2], greave, flat=True, tex=lames))
        b.put(boot(foot, hb.SHOE if side == "n" else hb.DARK_SHOE, kind))
    b.put(coat(p, st, tier))
    t = tube([add(N, (0, 1)), P], [9.5, 7.5], st["coat"], flat=True, tex=scales if tier == 3 else None)
    if tier == 2:
        studs(t, N, st["stud"])
        clip_line(t, [add(N, (4, 0)), add(P, (3, -2))], st["trim"], 2)
    b.put(t)
    if tier == 3:  # 호심경
        c = add(N, (3, 6))
        b.put(tube([c], [3.4], [BRASS[1], BRASS[3], FIRE[4]]), RED[0])
        b.put(tube([c], [1.4], [RED[1], RED[2], RED[3]]), BRASS[1])
    b.put(tube([add(P, (-7, -1)), add(P, (7, -1))], [1.6, 1.6], st["belt"]), st["edge"])
    b.put(tube([add(P, (3, -1))], [2.4], st["buckle"]), st["edge"])
    plume = [(N[0] + x, max(N[1] + y, 4.0)) for x, y in [(0, -20 - (3 if tier == 2 else 1)), *[(x, y - (3 if tier == 2 else 0)) for x, y in p["plume"]]]]
    if tier == 2:
        b.put(tube(plume, [1.4, 2.8, 2.8, 1.0], st["plume"]))
    else:
        d0, d1, ln = PHOENIX_TAIL[i]
        for spread, k, ramp in ((-13, 0.8, st["plume"][0:2]), (15, 0.72, st["plume"][0:2]), (0, 1.0, st["plume"])):
            path = stream(add(N, (-4, -21)), d0 + spread * 0.4, d1 + spread, ln * k)
            b.put(band(path, 1.5, ramp, 1.7, [RED[1], RED[2], FIRE[3]]))
    head(b, "warrior", tier, p)
    sn = add(N, (-8, 6))
    e, h = joint(sn, p["near"], 8.5, 8.5, p.get("nbend", 1))
    b.put(tube([sn, e, h], [3.8, 3.6, 3.0], st["sleeve"]))
    back = math.degrees(math.atan2(e[1] - h[1], e[0] - h[0]))
    b.put(tube([polar(h, back, 6), polar(h, back, 2)], [3.3, 3.0], st["arm"], flat=True, tex=lames), st["edge"])
    b.put(pauldron(add(sn, (-1, 0)), tier))
    b.put(blade(h, p["deg"], p.get("ln", 20) + (1 if tier == 3 and i != 3 else -0.5 if i == 3 else 0), tier))
    b.put(hand(h, 2.6))
    return b.done()


def ko_warrior(tier: int) -> Cv:
    st = WAR_WEAR[tier]
    b = Body()
    if tier == 3:
        b.put(cloth([(22, 50), (30, 56), (46, 57)], [(22, 60), (34, 61), (50, 61)], RED[0:3], waves=2, trim=BRASS[2]))
    else:
        b.put(tube([(9, 47), (4, 44), (2, 47)], [1.4, 2.4, 1.0], st["plume"]))
    b.put(tube([(38, 52), (45, 48), (52, 54)], [4.4, 4.0, 3.2], [st["pants"][0], st["pants"][0], st["pants"][1]]))
    b.put(lie_boot(53, 45, hb.DARK_SHOE))
    b.put(tube([(38, 55), (46, 55), (53, 56)], [4.0, 3.8, 3.0], st["pants"]))
    b.put(lie_boot(55, 49, hb.SHOE))
    t = tube([(24, 52), (36, 53), (46, 54)], [7.0, 6.4, 6.0], st["coat"], flat=True, tex=scales if tier == 3 else None)
    if tier == 2:
        studs(t, (24, 52), st["stud"])
    b.put(t)
    b.put(tube([(47, 49), (47, 59)], [1.0, 1.0], [st["trim"]] * 3), None)
    b.put(tube([(35, 47), (35, 59)], [1.4, 1.4], st["belt"]), st["edge"])
    b.put(lie_head("warrior", tier, 4, 38))
    b.put(tube([(26, 53), (32, 57), (39, 57)], [3.4, 3.0, 2.4], st["sleeve"]))
    b.put(tube([(35, 57), (39, 57)], [2.8, 2.6], st["arm"], flat=True, tex=lames), st["edge"])
    b.put(pauldron((27, 53), tier))
    b.put(hand((41, 57), 2.3))
    return b.done()


# ---------------------------------------------------------------- 도적: 의적, 무영객

ROG_WEAR = {
    2: dict(jacket=NIGHT[1:4], far=[NIGHT[0], NIGHT[1]], leg=[NIGHT[0], NIGHT[1], NIGHT[2]], scarf=[BLUE[1], BLUE[2], BLUE[3]], scarf2=BLUE[0:3],
            wrap=STEEL[1:4], wrap_far=STEEL[0:3], cuff=STEEL[2:], seam=STEEL[2], belt=STEEL[1:4]),
    3: dict(jacket=[INK, VOID[1], PURPLE[0], PURPLE[1]], far=[VOID[1], PURPLE[0]], leg=[VOID[1], PURPLE[0], PURPLE[1]], scarf=PURPLE[1:4], scarf2=PURPLE[0:3],
            wrap=[PURPLE[0], PURPLE[1], PURPLE[2]], wrap_far=[VOID[1], PURPLE[0], PURPLE[1]], cuff=PURPLE[1:4], seam=PURPLE[2], belt=PURPLE[1:4]),
}
PAULDRON_R = [
    "4.........",
    "34..333...",
    ".34433332.",
    ".344333322",
    "..11111110",
    "..34433322",
    "..11111110",
    "...CCBBBA.",
    "....BBBA..",
]
GLOW_BLADE = [FOXFIRE[2], FOXFIRE[3], WHITE]


def dagger(p: Pt, deg: float, ln: float, tier: int) -> Cv:
    """2단은 휜 은 비수, 3단은 푸르게 빛나는 칼날"""
    cv = tube([polar(p, deg + 180, 3.4), p], [1.0, 1.0], NIGHT[1:4] if tier == 2 else PURPLE[1:4])
    tube([polar(p, deg + 180, 4)], [1.3], STEEL[2:] if tier == 2 else PURPLE[2:5], into=cv)
    g = polar(p, deg, 3)
    lit = 1 if math.cos(math.radians(deg + 90)) * hb.LIGHT[0] + math.sin(math.radians(deg + 90)) * hb.LIGHT[1] > 0 else -1
    ramp = [STEEL[2], STEEL[4], WHITE] if tier == 2 else GLOW_BLADE
    bend = -4 if tier == 2 else 0
    a, m = polar(g, deg, 1), polar(g, deg, ln * 0.5)
    tube([a, m, polar(m, deg + bend * 3, ln * 0.45)], [1.6, 2.0, 0.4], ramp,
         tex=lambda _t, s, _n: 2 if s * lit > 0.5 else 1 if s * lit > -0.7 else 0, into=cv)
    tube([polar(g, deg - 90, 2.4), polar(g, deg + 90, 2.4)], [0.9, 0.9], STEEL[1:4] if tier == 2 else PURPLE[2:5], into=cv)
    return cv


def scarf_tail(p: Pose, k: float, drop: float) -> list[Pt]:
    """원래 목도리의 흐름을 k배로 늘이고 drop만큼 벌린다"""
    N = p["neck"]
    pts = [add(N, (-4, 1))]
    for j, (x, y) in enumerate(p["scarf"], 1):
        pts.append(add(N, (x * k, y * k + drop * j / 3)))
    return smooth(pts, 4)


def draw_rogue(p: Pose, tier: int, i: int) -> Cv:
    st = ROG_WEAR[tier]
    b = Body()
    P, N = p["pelvis"], p["neck"]
    if tier == 3:
        back, front = CAPE[i]
        s = 0.72
        b.put(cloth([add(N, (x * s, y * s + 1)) for x, y in back], [add(N, (x * s, y * s + 1)) for x, y in front],
                    [VOID[1], PURPLE[0], PURPLE[1]], waves=1.4, rag=0.34, phase=i * 0.2), PURPLE[1])
    room = 1.12 if tier == 3 and i != 3 else 1.0
    b.put(band(scarf_tail(p, 0.86, 9), 2.0, st["scarf2"], 1.4))
    b.put(band(scarf_tail(p, room, -1), 2.7, st["scarf"], 1.0))
    sf = add(N, (5, 5))
    e, h = joint(sf, p["far"], 8, 8, p.get("fbend", 1))
    b.put(tube([sf, e, h], [2.7, 2.5, 2.2], st["far"]))
    ln = p.get("ln", 13) + (0 if i in (2, 3) else 1.5)
    b.put(dagger(h, p["fdeg"], ln, tier))
    b.put(hand(h, 2.1))
    for side, foot, kind in (("f", p["ffoot"], p.get("fkind", "flat")), ("n", p["nfoot"], p.get("nkind", "flat"))):
        hip = (P[0] + (3 if side == "f" else -2), P[1] + 1)
        k, a = leg(hip, foot, GROUND - 5, p.get("fcrouch", 1.2) if side == "f" else p.get("crouch", 1.2))
        b.put(tube([hip, k], [3.9, 3.2], st["leg"] if side == "n" else [st["leg"][0], st["leg"][0], st["leg"][1]]))
        b.put(tube([k, a], [2.9, 2.4], st["wrap"] if side == "n" else st["wrap_far"], tex=lambda t, s, n: n - 1 if int(t + s * 0.5) % 3 == 0 else n))
        b.put(boot(foot, hb.DARK_SHOE, kind))
    # 옆이 트인 짧은 자락
    for x0, x1, y1 in ((-8, -1, 8), (0, 8, 7)):
        tail = drape([(P[1] - 2, P[0] + x0 * 0.7, P[0] + x1), (P[1] + y1, P[0] + x0, P[0] + x1 * 0.8)], st["jacket"], folds=[(0.6, 0.0)], curve=1)
        b.put(hem_line(tail, st["seam"]))
    t = tube([add(N, (0, 1)), P], [6.6, 5.4], st["jacket"], flat=True)
    clip_line(t, [add(N, (5, 1)), add(P, (-1, -2))], st["seam"])
    b.put(t)
    b.put(tube([add(P, (-5, -1)), add(P, (5, -1))], [1.4, 1.4], st["belt"]), INK)
    head(b, "rogue", tier, p)
    b.put(tube([add(N, (-5, 0)), add(N, (1, 2)), add(N, (6, 0))], [2.5, 3.1, 2.2], st["scarf"]))
    sn = add(N, (-5, 6))
    e, h = joint(sn, p["near"], 8.5, 8.5, p.get("nbend", 1))
    b.put(tube([sn, e, h], [3.3, 2.9, 2.4], st["jacket"]))
    if tier == 2:  # 은빛 견갑
        b.put(stamp(PAULDRON_R, {**digits(STEEL), "A": BLUE[0], "B": BLUE[1], "C": BLUE[2]}, sn[0] - 5, sn[1] - 5))
    b.put(tube([polar(h, math.degrees(math.atan2(e[1] - h[1], e[0] - h[0])), 3)], [2.5], st["cuff"]))
    b.put(dagger(h, p["ndeg"], ln, tier))
    b.put(hand(h, 2.2))
    cv = b.done()
    return swap_edge(cv, GLOW_BLADE[:2], FOXFIRE[1]) if tier == 3 else cv


def ko_rogue(tier: int) -> Cv:
    st = ROG_WEAR[tier]
    b = Body()
    b.put(tube([(22, 56), (14, 57), (7, 58), (2, 57)], [2.0, 2.4, 2.2, 1.0], st["scarf2"]))
    if tier == 3:
        b.put(cloth([(22, 50), (32, 55), (44, 57)], [(22, 60), (34, 61), (47, 61)], [INK, VOID[1], PURPLE[0]], waves=1.4, rag=0.2), PURPLE[1])
    b.put(tube([(38, 54), (45, 48)], [3.6, 3.0], [st["leg"][0], st["leg"][0], st["leg"][1]]))
    b.put(tube([(45, 48), (51, 54)], [2.8, 2.4], st["wrap_far"]))
    b.put(lie_boot(50, 47, hb.DARK_SHOE))
    b.put(tube([(38, 56), (46, 56)], [3.4, 3.0], st["leg"]))
    b.put(tube([(46, 56), (54, 57)], [2.8, 2.4], st["wrap"], tex=lambda t, s, n: n - 1 if int(t) % 3 == 0 else n))
    b.put(lie_boot(55, 49, hb.DARK_SHOE))
    b.put(tube([(24, 54), (40, 55)], [5.6, 4.8], st["jacket"], flat=True))
    b.put(tube([(36, 50), (36, 59)], [1.4, 1.4], st["belt"]))
    b.put(lie_head("rogue", tier, 4, 38))
    b.put(tube([(24, 50), (24, 57)], [2.4, 2.4], st["scarf"]))
    b.put(tube([(27, 55), (32, 57), (38, 57)], [2.8, 2.5, 2.2], st["jacket"]))
    b.put(dagger((40, 57), 0, 14, tier))
    b.put(hand((40, 57), 2.0))
    cv = b.done()
    return swap_edge(cv, GLOW_BLADE[:2], FOXFIRE[1]) if tier == 3 else cv


# ---------------------------------------------------------------- 주술사와 도사

ROBE_WEAR = {
    ("mage", 2): dict(ramp=[BLUE[0], BLUE[1], BLUE[1], BLUE[2]], far=[BLUE[0], BLUE[0], BLUE[0], BLUE[1]], edge=NIGHT[0], collar=BRASS[2],
                      sash=BRASS[0:3], hem=BRASS[2], ribbon=RED[0:3]),
    ("mage", 3): dict(ramp=[RED[0], RED[1], RED[1], RED[2]], far=[RED[0], RED[0], RED[0], RED[1]], edge="#3c1410", collar=BRASS[3],
                      sash=BRASS[1:], hem=BRASS[2], ribbon=BRASS[1:]),
    ("taoist", 2): dict(ramp=[TEAL[1], TEAL[2], TEAL[2], TEAL[3]], far=[TEAL[0], TEAL[1], TEAL[1], TEAL[2]], edge=TEAL[0], collar=IVORY[3],
                        sash=IVORY[1:], hem=TEAL[1], ribbon=IVORY[1:]),
    ("taoist", 3): dict(ramp=[IVORY[2], STEEL[4], WHITE, WHITE], far=[IVORY[1], IVORY[2], IVORY[2], IVORY[3]], edge=STEEL[2], collar=BRASS[2],
                        sash=BLUE[2:5], hem=BRASS[2], ribbon=BLUE[2:5]),
}
STAR = ([".s.", "sWs", ".s."], {"s": BRASS[2], "W": BRASS[3]})
SPECK = (["s"], {"s": BLUE[4]})
THREAD = (["z.z", ".Z.", "z.z"], M_BRASS)
CLOUD = ([".bbb..", "bccbb.", "bcbccb", ".bbbbb"], {"b": BLUE[4], "c": STEEL[4]})
LEAFLET = (["w.", ".w"], {"w": TEAL[3]})


def pattern(cv: Cv, who: str, tier: int, o: Pt, seed: int = 0) -> Cv:
    """도포 무늬. o를 기준으로 엇갈려 놓는다"""
    put = []
    for r in range(-3, 7):
        for c in range(-4, 5):
            if who == "mage" and tier == 2:
                mark = STAR if (r + c + seed) % 3 == 0 else SPECK
                gap = (5, 4)
            elif who == "mage":
                mark, gap = THREAD, (6, 5)
            elif tier == 3:
                mark, gap = CLOUD, (10, 6)
            else:
                continue
            put.append(((o[0] + c * gap[0] + (r % 2) * gap[0] / 2, o[1] + r * gap[1]), *mark))
    return spots(cv, put)


def staff(top: Pt, butt: Pt, glow: bool, tier: int) -> Cv:
    """2단은 초승달이 구슬을 안은 지팡이, 3단은 금테 두른 붉은 지팡이"""
    cv = tube([top, butt], [1.3, 1.3], [DIRT[0], DIRT[1], DIRT[2]] if tier == 2 else [LACQ[0], LACQ[1], LACQ[3]])
    d = math.degrees(math.atan2(top[1] - butt[1], top[0] - butt[0]))
    ln = math.hypot(top[0] - butt[0], top[1] - butt[1])
    for k in ((0.2, 0.92) if tier == 2 else (0.2, 0.55, 0.92)):
        tube([polar(top, d + 180, ln * k)], [1.8], BRASS[1:], into=cv)
    orb = polar(top, d, 2)
    r = 4.6 if tier == 2 else 5.0
    arc = [polar(orb, d + 180 + a, r) for a in ((-15, 15, 45, 75, 105, 135) if tier == 2 else (-130, -95, -60, -30, 0, 30, 60, 95, 130))]
    if tier == 2:
        arc = [polar(orb, d + 180 + a, r) for a in (-130, -95, -60, -25, 10, 45, 80)]
    m = len(arc) - 1
    tube(arc, [0.5 + 1.1 * math.sin(math.pi * i / m) for i in range(m + 1)], BRASS[1:], into=cv)
    rows = [".233.", "34432", "34432", "23321", ".222."] if glow or tier == 3 else [".122.", "13321", "23321", "12211", ".111."]
    return cv.grid(round(orb[0]) - 2, round(orb[1]) - 2, rows, digits(FIRE))


EMBER = [
    ["..2..", ".22..", ".2332", "23443", "23442", ".232."],
    [".2..", ".22.", "2342", "2443", ".32."],
    ["..2.", ".32.", "2432", ".32."],
]
# 자세마다 구슬에서 떨어진 자리. 대기 두 칸은 같은 궤도에서 조금 돈다
EMBER_AT: list[Sequence[Pt]] = [
    [(11, -3), (-3, -7), (9, 9)], [(11, 1), (0, -8), (6, 11)], [(10, -1), (6, 12), (-3, 13)], [(-3, -12), (-5, -30), (1, -21)],
    [(11, 2), (-9, 3), (8, 13)], [(4, -11), (-10, -3), (5, 12)], [], [(9, 1), (-8, 3), (-7, 14)],
]


def embers(cv: Cv, top: Pt, butt: Pt, i: int) -> Cv:
    """지팡이 머리 둘레를 떠도는 불씨 구슬"""
    d = math.degrees(math.atan2(top[1] - butt[1], top[0] - butt[0]))
    ox, oy = polar(top, d, 2)
    lay = Cv(FW, FH)
    for (dx, dy), rows in zip(EMBER_AT[i], EMBER):
        lay.paste(Cv(FW, FH).grid(round(ox + dx) - 2, round(oy + dy) - 3, rows, digits(FIRE)).outline(FIRE[0]), 0, 0)
    lay.paste(cv, 0, 0)  # 몸과 겹치면 뒤로 돈다
    return lay


def whisk(p: Pt, deg: float, hair: Sequence[Pt], spread: float, tier: int, ln: float = 8) -> Cv:
    cv = hb.whisk(p, deg, hair, spread * (1.15 if tier == 3 else 1.0), ln)
    tip = polar(p, deg, ln)
    grip = DIRT[1:4] if tier == 2 else BRASS[1:]
    tube([polar(p, deg + 180, 4), polar(tip, deg + 180, 1)], [1.2, 1.2], grip, into=cv)
    tube([tip], [2.1], BRASS[1:] if tier == 2 else [RED[1], RED[2], RED[3]], into=cv)
    return cv


# 자세마다 바람이 부는 방향(시작, 끝)과 길이
WIND = [(150, 100, 22), (158, 104, 22), (120, 80, 20), (185, 172, 26), (215, 235, 24), (140, 75, 18), None, (155, 100, 22)]


def feather(b: Body, root: Pt, d0: float, d1: float, ln: float) -> None:
    """끝이 검은 학 깃"""
    path = stream(root, d0, d1, ln)
    m = len(path) - 1
    k = int(m * 0.76)
    cv = tube(path[:k + 1], [0.8 + 1.2 * math.sin(math.pi * 0.6 * i / k) for i in range(k + 1)], [STEEL[3], WHITE, WHITE])
    tube(path[k:], [1.9 - 1.5 * (i / (m - k)) ** 2 for i in range(m - k + 1)], [HAIR[0], HAIR[0], HAIR[1]], into=cv)
    b.put(cv)


def draw_robe(p: Pose, who: str, tier: int, i: int) -> Cv:
    st = ROBE_WEAR[who, tier]
    b = Body()
    P, N = p["pelvis"], p["neck"]
    mage = who == "mage"
    ramp, edge = st["ramp"], st["edge"]
    d0, d1, wl = WIND[i]
    if mage and tier == 2:  # 등을 덮는 짧은 밤하늘 망토
        back, front = CAPE[i]
        cape = cloth([add(N, (x * 0.8 - 1, y * 0.74)) for x, y in back], [add(N, (x, y * 0.74)) for x, y in front], NIGHT[1:4], waves=2, trim=BRASS[2], phase=i * 0.1)
        b.put(cape, edge)
    if mage and tier == 3:  # 뒤로 끌리는 긴 자락
        back, front = CAPE[i]
        b.put(cloth([add(N, (x * 0.86, y)) for x, y in back], [add(N, q) for q in front], [RED[0], RED[0], RED[1]], waves=2, trim=BRASS[2], phase=i * 0.1), edge)
        b.put(stamp(["4.......4.", "43.....34.", "443...344.", ".4433344..", "..44444..."], {"4": BRASS[2], "3": RED[2]}, N[0] - 6, N[1] - 5), edge)
    if not mage:
        if tier == 3:  # 어깨 뒤로 부푼 긴 비단 띠
            a0, a1 = (185, 215) if i == 4 else (d0 + 30, d1 + 25)
            b.put(silk(stream(add(P, (-5, 0)), a0 - 25, a1 - 5, wl - 5, 20), 2.0, BLUE[1:4]), BLUE[1])
            b.put(silk(stream(add(N, (-3, 3)), a0, a1, wl + (0 if i == 4 else 5), 34), 2.6, [BLUE[2], BLUE[3], BLUE[4], STEEL[4]]), BLUE[1])
        else:
            for k, r in ((14, IVORY[0:3]), (0, IVORY[1:])):
                b.put(band(stream(add(N, (-6, -11)), d0 + k, d1 + k * (0.6 if i == 4 else 1.3), wl * (0.8 if i == 4 else 1.0), 16), 1.5, r, 1.9, TEAL[1:]), HAIR[1])
    if mage:
        tail = [add(N, (-7, -7)), *[add(N, q) for q in p["tail"]]]
        b.put(tube(tail, [2.2, 3.0, 2.8, 1.8], HAIR[0:3]))
        a, z = tail[-2], tail[-1]
        m = ((a[0] + z[0] * 2) / 3, (a[1] + z[1] * 2) / 3)
        d = math.degrees(math.atan2(z[1] - a[1], z[0] - a[0]))
        b.put(tube([m, polar(m, d, 6)], [2.6, 1.9], st["ribbon"]))
        b.put(tube([add(N, (-9, -5)), add(N, (-9, -2))], [2.2, 2.0], st["ribbon"]))
    tool = (lambda h: staff(p["top"], p["butt"], p.get("glow", False), tier)) if mage else (
        lambda h: whisk(h, p["deg"], p["hair"], p.get("spread", 1.6), tier))
    sf = add(N, (5, 6))
    e, h = joint(sf, p["far"], 8, 8, p.get("fbend", 1))
    b.put(hem_line(sleeve(sf, e, h, st["far"], p.get("fdrop", 6), p.get("fsway", -1)), st["hem"]), edge)
    if p.get("fsign"):
        b.put(tube([h, add(h, (1, -5))], [1.4, 1.0], SKIN[1:]))
    b.put(hand(h, 2.1))
    b.put(boot(p["ffoot"], hb.DARK_SHOE, p.get("fkind", "slip")))
    b.put(boot(p["nfoot"], hb.DARK_SHOE, p.get("nkind", "slip")))
    hl, hr = p.get("hem", (-11, 11))
    yb = GROUND - 2.5
    skirt = drape([(P[1] - 1, P[0] - 5, P[0] + 5.5), ((P[1] + yb) / 2, P[0] + hl * 0.76, P[0] + hr * 0.76), (yb, P[0] + hl * 1.06, P[0] + hr * 1.06)],
                  ramp, folds=[(0.3, 0.35), (0.55, 0.1), (0.8, 0.3)], curve=1.5)
    b.put(hem_line(pattern(skirt, who, tier, P), st["hem"], 1 if tier == 2 and mage else 2), edge)
    t = tube([add(N, (0, 1)), P], [7.0, 5.4], ramp, flat=True)
    b.put(t, edge)
    clip_line(b.cv, [add(N, (5, 1)), add(P, (0, -3))], st["collar"], 2 if mage else 3)
    clip_line(b.cv, [add(N, (-2, 1)), add(N, (2, 7))], st["collar"], 2)
    b.put(tube([add(P, (-5, -1)), add(P, (5, -1))], [1.8, 1.8], st["sash"]), edge)
    kx = p.get("knot", 0)
    b.put(tube([add(P, (3, 0)), add(P, (4 + kx * 0.5, 6)), add(P, (4 + kx, 12))], [1.2, 1.3, 1.6], st["sash"]), edge)
    if not mage and tier == 3:
        root = add(N, (-6, -15))
        lean = {3: -25, 4: 10, 5: 20}.get(i, 0)
        feather(b, add(root, (0, 1)), 218 + lean, 178 + lean, 13)
        feather(b, add(root, (2, -1)), 256 + lean, 208 + lean, 16)
    head(b, who, tier, p)
    sn = add(N, (-5, 6))
    e, h = joint(sn, p["near"], 8.5, 8.5, p.get("nbend", 1))
    sl = sleeve(sn, e, h, ramp, p.get("ndrop", 7), p.get("nsway", -1))
    b.put(hem_line(pattern(sl, who, tier, sn, 1), st["hem"]), edge)
    b.put(shoulder(who, tier, sn), edge)
    b.put(tool(h))
    b.put(hand(h, 2.2))
    cv = b.done()
    return embers(cv, p["top"], p["butt"], i) if mage and tier == 3 else cv


SHOULDER = {
    ("mage", 2): (["..233....", ".233333..", "2333W332.", "233WWW321", "zZzWzWzZz", ".z.z.z.z."], {"2": BLUE[2], "3": BLUE[3], "1": BLUE[1], "W": BRASS[3]}),
    ("mage", 3): (["z.........", "Zz..22....", ".Zz32222..", ".zZ2222211", "..zZZ22111", ".2..zZZzyy", ".2.21.1.1.", ".1.1..1..."], {"3": RED[3], "2": RED[2], "1": RED[1]}),
    ("taoist", 2): (["..3332...", ".333322..", "33332222.", "333222221", "wWwwwwwvv", ".........",], {"3": TEAL[1], "2": TEAL[0], "1": TEAL[0], "w": IVORY[2], "W": IVORY[3], "v": IVORY[1]}),
    ("taoist", 3): (["..www....", ".wwwwww..", "wwwwwwwi.", "bwwbwwbib", "zbbzbbzby", ".z..z..y."], {"w": WHITE, "i": IVORY[2], "b": BLUE[4]}),
}


def shoulder(who: str, tier: int, sn: Pt) -> Cv:
    rows, lg = SHOULDER[who, tier]
    return stamp(rows, {**M_BRASS, **lg}, sn[0] - 5, sn[1] - 5)


def ko_robe(who: str, tier: int) -> Cv:
    st = ROBE_WEAR[who, tier]
    b = Body()
    mage = who == "mage"
    ramp, edge = st["ramp"], st["edge"]
    if mage:
        b.put(tube([(12, 56), (6, 57), (3, 57)], [3.0, 2.6, 1.8], HAIR[0:3]))
        b.put(tube([(6, 57), (3, 57)], [2.3, 1.6], st["ribbon"]))
    else:
        b.put(tube([(20, 57), (10, 58), (3, 57)], [1.6, 1.6, 1.3], st["ribbon"]))
    b.put(lie_boot(52, 46, hb.DARK_SHOE))
    b.put(lie_boot(54, 49, hb.DARK_SHOE))

    def fold(t: float, s: float, n: int) -> int:
        return n - 1 if t > 5 and (abs(s + 1 - t * 0.1) < 0.6 or abs(s - 2 - t * 0.08) < 0.6) else n

    sk = tube([(36, 54), (53, 53)], [5.0, 6.6], ramp, flat=True, tex=fold)
    b.put(pattern(sk, who, tier, (36, 50)), edge)
    b.put(tube([(52, 47), (53, 59)], [0.9, 0.9], [st["hem"]] * 3), None)
    b.put(tube([(24, 53), (37, 54)], [6.2, 5.2], ramp, flat=True), edge)
    clip_line(b.cv, [(24, 49), (33, 53)], st["collar"], 2)
    b.put(tube([(36, 49), (36, 59)], [1.5, 1.5], st["sash"]), edge)
    b.put(lie_head(who, tier, 4, 38))
    b.put(sleeve((27, 54), (32, 56), (40, 57), ramp, 0, 0), edge)
    if mage:
        b.put(staff((55, 55), (24, 58), False, tier))
    else:
        b.put(whisk((43, 57), 0, [(55, 57), (61, 58)], 1.0, tier))
    b.put(hand((43, 57), 2.0))
    cv = b.done()
    if mage and tier == 3:  # 꺼져 가는 불씨
        for x, y, rows in ((57, 38, EMBER[2]), (52, 31, EMBER[2][:2])):
            cv.paste(Cv(FW, FH).grid(x, y, rows, digits(FIRE)).outline(FIRE[0]), 0, 0)
    return cv


def battle(tier: int) -> list[list[Cv]]:
    return [
        [draw_warrior(p, tier, i) if p else ko_warrior(tier) for i, p in enumerate(hb.WARRIOR)],
        [draw_rogue(p, tier, i) if p else ko_rogue(tier) for i, p in enumerate(hb.ROGUE)],
        [draw_robe(p, "mage", tier, i) if p else ko_robe("mage", tier) for i, p in enumerate(hb.MAGE)],
        [draw_robe(p, "taoist", tier, i) if p else ko_robe("taoist", tier) for i, p in enumerate(hb.TAOIST)],
    ]


# ---------------------------------------------------------------- 지도용 그림

N = hf.FW
Edit = Callable[[list[tuple[str, Cv]]], list[tuple[str, Cv]]]
STAND = hf.STAND

# heroes_field가 stack에 넘기는 층의 순서
ROLES: dict[str, str] = {
    "warrior_down": "hilt leg leg arm arm skirt torso belt pad pad tuft head",
    "warrior_up": "leg leg arm arm skirt torso belt pad pad blade hilt tuft head",
    "warrior_right": "leg leg skirt torso belt blade arm pad tuft head",
    "rogue_down": "tail leg leg dagger dagger torso arm arm knot head scarf",
    "rogue_up": "leg leg dagger dagger arm arm torso head scarf tail knot",
    "rogue_right": "tail leg leg torso dagger arm knot head scarf",
    "mage_down": "ribbon shoe shoe body sleeve sleeve staff hand head",
    "mage_up": "staff shoe shoe body sleeve sleeve head tail",
    "mage_right": "shoe shoe body sleeve staff hand tail head",
    "taoist_down": "shoe shoe body sleeve sleeve whisk hand head",
    "taoist_up": "shoe shoe whisk body sleeve sleeve head",
    "taoist_right": "shoe shoe body sleeve whisk hand head",
}
DRAW = dict(hf.ROWS)


def redraw(name: str, f: int, edit: Edit) -> Cv:
    """원래 그림의 층을 가로채 갈아입힌 뒤 다시 겹친다"""
    plain = hf.stack

    def dressed(*layers: Cv) -> Cv:
        roles = ROLES[name].split()
        assert len(roles) == len(layers), f"{name}: 층 {len(layers)}개"
        return plain(*[cv for _, cv in edit(list(zip(roles, layers)))])

    hf.stack = dressed
    try:
        return DRAW[name](f)
    finally:
        hf.stack = plain


def piece(rows: Sequence[str], x: int, y: int, lg: dict[str, str], line: str | None = INK) -> Cv:
    return hf.part(rows, x, y, lg, line)


def small(cv: Cv, line: str | None = INK) -> Cv:
    """64칸 도형을 지도 크기로 자른다"""
    out = Cv(N, N)
    out.im.paste(cv.im.crop((0, 0, N, N)), (0, 0))
    return out.outline(line) if line else out


def ramp_map(a: Sequence[str], b: Sequence[str]) -> dict[str, str]:
    return dict(zip(a, b))


def below(cv: Cv, y0: int, m: dict[str, str]) -> Cv:
    """y0 아래쪽만 색을 바꾼다"""
    low = cv.recolor(m)
    out = cv.copy()
    out.im.paste(low.im.crop((0, y0, cv.w, cv.h)), (0, y0))
    return out


def dot_studs(cv: Cv, c: str, y0: int) -> Cv:
    p, ink = cv.im.load(), rgba(INK)
    for y in range(1, cv.h - 1):
        for x in range(1, cv.w - 1):
            if (y - y0) % 3 == 1 and (x + (y - y0) // 3 * 2) % 4 == 0 and all(
                    p[x + i, y + j][3] and p[x + i, y + j] != ink for i, j in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))):
                p[x, y] = rgba(c)
    return cv


BIRD_F = [
    "o....yZ....o",
    "Oo...OO...oO",
    "OOo.OkkO.oOO",
    "zOOoOOOOoOOz",
    ".zOOOZZOOOz.",
    "..zoOOOOoz..",
]
BIRD_S = [
    ".........R.R",
    "..o..o..OOZ.",
    "OO.oOO..OkOZ",
    "ZOOoOOZ.OO..",
    ".ZOOOZZOOo..",
    "..ZZZOOOo...",
    "....ooo.....",
]
BIRD = {**M_BRASS, "o": FIRE[1], "O": FIRE[2], "Z": FIRE[3], "R": FIRE[1], "k": INK}
SPIKE_F = ["..4..", "..3..", ".zZz.", "BCDBB", "BCCBA", ".BBA."]
SWAY = {0: 0, 1: 1, 2: -1}


def long_skirt(cv: Cv, d: int) -> Cv:
    """두정갑 자락을 무릎까지 늘인다. 앞은 트여 있다"""
    out = Cv(N, N)
    out.im.paste(cv.im.crop((0, 0, N, 37 + d)), (0, 0))
    box = out.im.getbbox()
    a, b = box[0] + 1, box[2] - 1
    m = (a + b) // 2
    for x0, x1 in ((a, m), (m + 1, b)):
        out.rect(x0, 37 + d, x1 - x0, 2, STEEL[2]).rect(x0, 39 + d, x1 - x0, 1, BLUE[2])
    out.rect(a, 37 + d, 2, 2, STEEL[3]).rect(b - 3, 37 + d, 3, 2, STEEL[1]).rect(m + 1, 39 + d, b - m - 1, 1, BLUE[1])
    return out.outline()


def wear_warrior(tier: int, view: str, f: int) -> Edit:
    d = 0 if f == STAND else 1
    k = SWAY[f]
    gold = [BRASS[0], BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
    body = ramp_map(LACQ, STEEL if tier == 2 else gold)
    cloth_c = BLUE if tier == 2 else RED
    plate = {**ramp_map(BRASS, [cloth_c[0], cloth_c[1], cloth_c[2], cloth_c[3]])}
    if tier == 3:
        plate |= ramp_map(STEEL, gold)

    def edit(ls: list[tuple[str, Cv]]) -> list[tuple[str, Cv]]:
        out: list[tuple[str, Cv]] = []
        for role, cv in ls:
            if role in ("torso", "skirt"):
                cv = cv.recolor(body)
                if tier == 2:
                    # 비늘 무늬를 지우고 못머리를 박는다
                    cv = dot_studs(cv.recolor({STEEL[1]: STEEL[2]}), BRASS[3], 22 + d)
                if role == "skirt":
                    cv = long_skirt(cv, d) if tier == 2 else hem_line(cv, RED[1], 1, True)
            elif role == "arm":
                cv = cv.recolor({**ramp_map(STEEL, [cloth_c[0], cloth_c[0], cloth_c[1], cloth_c[2], cloth_c[3]]), **body})
            elif role == "belt":
                cv = cv.recolor(ramp_map(BRASS, cloth_c[0:4]))
            elif role == "pad":
                cv = cv.recolor(plate)
            elif role == "leg":
                cv = cv.recolor(ramp_map(DIRT[0:4], [NIGHT[1], NIGHT[2]] * 2 if tier == 2 else [RED[0], RED[1]] * 2))
            elif role in ("hilt", "blade") and tier == 2:
                cv = cv.recolor({**ramp_map(BRASS, STEEL[1:]), **ramp_map(DIRT, BLUE[:4])})
            elif role == "tuft":
                continue
            elif role == "head":
                cv = below(cv.recolor(plate), 17 + d, ramp_map(gold if tier == 3 else STEEL, [cloth_c[0], cloth_c[0], cloth_c[1], cloth_c[1], cloth_c[2]]))
            out.append((role, cv))
        top = 1 + d
        if tier == 2:
            lg = {**digits(STEEL), **M_BRASS, **dict(zip("ABCD", BLUE))}
            out.append(("spike", piece(SPIKE_F, 22, top + 1, lg)))
            tail = [(24, 6 + d), (17 - k, 6 + d), (13 - k, 12 + d)] if view == "right" else None
            if tail:
                out.insert(0, ("plume", small(tube(tail, [1.2, 2.2, 0.8], BLUE[1:4]))))
                out.insert(0, ("sash", small(tube([(19, 32 + d), (14 - k, 35 + d), (13 - k * 2, 41 + d)], [1.4, 1.6, 1.4], BLUE[1:4]))))
        else:
            side = view == "right"
            out.append(("bird", piece(BIRD_S if side else BIRD_F, 18, top + (1 if side else 2), BIRD)))
            if side:
                out.insert(0, ("tail", small(band(smooth([(20, 6 + d), (15 - k, 6 + d), (12 - k, 10 + d), (11 - k * 2, 15 + d)], 5), 1.4, FIRE[1:4], 1.6, [RED[1], RED[2], FIRE[3]]))))
            a, b = {"down": ([(15, 24), (12, 32), (10 + k, 40)], [(33, 24), (36, 32), (38 + k, 40)]),
                    "up": ([(18, 24), (15, 32), (12 + k, 40)], [(30, 24), (33, 32), (36 + k, 40)]),
                    "right": ([(17, 24), (12 - k, 32), (8 - k, 40)], [(25, 24), (25, 32), (23, 41)])}[view]
            cape = cloth([(x, y + d) for x, y in a], [(x, y + d) for x, y in b], RED[0:3], waves=2.5, trim=BRASS[2], phase=0.1 * k, size=N).outline()
            at = [r for r, _ in out].index("belt") + 1 if view == "up" else 0
            out.insert(at, ("cape", cape))
        return out

    return edit


def wear_rogue(tier: int, view: str, f: int) -> Edit:
    d = 0 if f == STAND else 1
    k = SWAY[f]
    dark = [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]] if tier == 2 else [VOID[1], PURPLE[0], PURPLE[1], PURPLE[1]]
    hood = [NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]] if tier == 2 else [VOID[1], PURPLE[0], PURPLE[1], PURPLE[2], PURPLE[3]]
    wool = [BLUE[0], BLUE[1], BLUE[2], BLUE[3], BLUE[4]] if tier == 2 else PURPLE

    def edit(ls: list[tuple[str, Cv]]) -> list[tuple[str, Cv]]:
        out: list[tuple[str, Cv]] = []
        for role, cv in ls:
            if role in ("torso", "arm", "leg"):
                cv = cv.recolor({**ramp_map(HAIR, dark), **ramp_map(IVORY, STEEL[1:] if tier == 2 else PURPLE[0:4])})
                if role == "torso":
                    cv = hem_line(cv, STEEL[2] if tier == 2 else PURPLE[2], 1, True)
            elif role in ("head", "knot"):
                cv = cv.recolor(ramp_map(BLUE, hood))
            elif role in ("scarf", "tail"):
                cv = cv.recolor(ramp_map(BLUE, wool))
            elif role == "dagger" and tier == 3:
                cv = swap_edge(cv.recolor({**ramp_map(STEEL, [FOXFIRE[1], FOXFIRE[2], FOXFIRE[2], FOXFIRE[3], WHITE]), **ramp_map(BRASS, PURPLE[1:])}), [FOXFIRE[2], FOXFIRE[3], WHITE], FOXFIRE[1])
            out.append((role, cv))
        if view != "up":
            x = 19 if view == "down" else 21
            if tier == 2:
                out.append(("plate", piece(["34444332", "23333221"], x + 2, 15 + d, digits(STEEL))))
            else:
                out.append(("plate", piece(["2333.4.33221"[:11]], x - 1, 15 + d, {**digits(PURPLE), ".": PURPLE[3]}, None)))
                out.append(("gem", piece([".4.", "4W4", ".3."], x + 3 if view == "down" else x + 5, 14 + d, {**digits(PURPLE), "W": WHITE}, None)))
        if tier == 2:
            pad = [".3443", "34432", "11110", "34432", "CCBBA"]
            spots_at = {"down": ((14, 25), (29, 25)), "up": ((14, 25), (29, 25)), "right": ((19, 25),)}[view]
            for i, (x, y) in enumerate(spots_at):
                g = pad if i == 0 else [r[::-1] for r in pad]
                out.append(("pad", piece(g, x, y - 1 + d, {**digits(STEEL), "A": BLUE[0], "B": BLUE[1], "C": BLUE[2]})))
            at = 0
            path = {"down": [(31, 25), (35, 28), (36 + k, 34)], "up": [(22, 27), (20 - k, 32), (18 - k, 37)], "right": [(19, 26), (13, 30 - k), (10, 34 + k)]}[view]
            if view == "up":
                at = [r for r, _ in out].index("tail")
            out.insert(at, ("tail2", small(tube([(x, y + d) for x, y in path], [1.5, 1.8, 1.0], BLUE[0:3]))))
        else:
            a, b = {"down": ([(16, 25), (13, 31), (12 + k, 37)], [(32, 25), (35, 31), (36 + k, 37)]),
                    "up": ([(17, 25), (15, 31), (14 + k, 37)], [(31, 25), (33, 31), (34 + k, 37)]),
                    "right": ([(17, 25), (13 - k, 31), (10 - k, 36)], [(24, 25), (23, 31), (20, 38)])}[view]
            cape = cloth([(x, y + d) for x, y in a], [(x, y + d) for x, y in b], [VOID[1], PURPLE[0], PURPLE[1]], waves=2, rag=0.3, size=N).outline()
            at = [r for r, _ in out].index("scarf") if view == "up" else 0
            out.insert(at, ("cape", cape))
            flows = {"down": [[(30, 25), (34, 27), (35 + k, 32), (38 + k, 37)]],
                     "up": [[(25, 26), (28 + k, 32), (31 + k, 39)], [(22, 26), (20 - k, 31), (17 - k, 36)]],
                     "right": [[(19, 26), (14, 24), (9, 27 - k), (4, 25 + k)], [(19, 27), (14, 29), (10, 33 + k)]]}[view]
            at = len(out) if view == "up" else 1
            for q, path in enumerate(flows):
                tint = PURPLE[1:4] if q == 0 else PURPLE[0:3]
                out.insert(at, ("tail2", small(band(smooth([(x, y + d) for x, y in path], 5), 1.7, tint, 0.8))))
        return out

    return edit


def field_marks(cv: Cv, who: str, tier: int, seed: int) -> Cv:
    """옷감 무늬. 외곽선과 띠는 건드리지 않는다"""
    p = cv.im.load()
    keep = {rgba(INK), *(rgba(c) for c in BRASS), *(rgba(c) for c in SKIN), *(rgba(c) for c in HAIR[:2])}
    for y in range(24, 42):
        for x in range(10, 38):
            if not p[x, y][3] or p[x, y] in keep:
                continue
            if who == "mage" and tier == 2:
                q = (x * 7 + y * 11 + seed) % 29
                c = BRASS[3] if q == 0 else BLUE[4] if q == 13 else None
            elif who == "mage":
                c = BRASS[2] if (x + y * 2 + seed) % 8 == 0 and (x - y) % 4 < 2 else None
            else:
                c = None
            if c:
                p[x, y] = rgba(c)
    return cv


CLOUD_F = [".bb..", "bccbb", ".bbb."]


def wear_robe(who: str, tier: int, view: str, f: int) -> Edit:
    d = 0 if f == STAND else 1
    k = SWAY[f]
    st = ROBE_WEAR[who, tier]
    mage = who == "mage"
    if mage:
        fabric = ramp_map(PURPLE[0:4], [BLUE[0], BLUE[0], BLUE[1], BLUE[2]] if tier == 2 else [RED[0], RED[0], RED[1], RED[2]])
    elif tier == 2:
        fabric = {**ramp_map(IVORY, TEAL), **ramp_map(TEAL, [IVORY[1], IVORY[2], IVORY[2], IVORY[3]]), HAIR[0]: IVORY[3]}
    else:
        fabric = {**ramp_map(IVORY, [STEEL[3], STEEL[4], WHITE, WHITE]), **ramp_map(TEAL, [BLUE[2], BLUE[2], BLUE[3], BLUE[4]]), HAIR[0]: BRASS[2]}

    def edit(ls: list[tuple[str, Cv]]) -> list[tuple[str, Cv]]:
        out: list[tuple[str, Cv]] = []
        for j, (role, cv) in enumerate(ls):
            if role in ("body", "sleeve"):
                cv = field_marks(cv.recolor(fabric), who, tier, j * 5)
                if not mage and tier == 3 and role == "body":
                    lg = {"b": BLUE[4], "c": STEEL[4]}
                    cv = field_cloud(cv, d, lg)
                cv = hem_line(cv, st["hem"], 1, True)
            elif role == "shoe" and mage:
                cv = cv.recolor(ramp_map(RED[0:2], [NIGHT[1], NIGHT[2]] if tier == 2 else [BRASS[0], BRASS[1]]))
            elif role in ("ribbon", "tail") and tier == 3:
                cv = cv.recolor(ramp_map(RED, [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]))
            elif role == "staff":
                cv = field_staff(cv, tier)
            elif role == "whisk":
                cv = cv.recolor(ramp_map(TEAL, [BRASS[1], BRASS[2], BRASS[3], BRASS[3]] if tier == 2 else [RED[0], RED[1], RED[2], RED[3]]))
            out.append((role, cv))
        roles = [r for r, _ in out]
        # 어깨 장식
        rows, lg = {
            ("mage", 2): ([".333.", "33W32", "zZzZz"], {"3": BLUE[3], "2": BLUE[2], "W": BRASS[3]}),
            ("mage", 3): (["Z....", ".333.", "33332", "zZzZz"], {"3": RED[3], "2": RED[2]}),
            ("taoist", 2): ([".222.", "22221", "wwwwv"], {"2": TEAL[0], "1": TEAL[0], "w": IVORY[3], "v": IVORY[2]}),
            ("taoist", 3): ([".www.", "wwwwb", "bwbwb", "z.z.z"], {"w": WHITE, "b": BLUE[4]}),
        }[who, tier]
        lg = {**M_BRASS, **lg}
        put = [("epaulet", piece(rows, 16, 24 + d - (len(rows) - 3), lg))]
        if view != "right":
            put.append(("epaulet", piece([r[::-1] for r in rows], 28, 24 + d - (len(rows) - 3), lg)))
        else:
            put = [("epaulet", piece(rows, 22, 24 + d - (len(rows) - 3), lg))]
        last = max(i for i, r in enumerate(roles) if r == "sleeve")
        out[last + 1:last + 1] = put
        # 머리와 등
        if mage and tier == 2:
            x = {"down": 18, "up": 27, "right": 19}[view]
            out.append(("pin", piece(STAR_PIN, x, 7 + d, {**M_BRASS, "W": WHITE}, None)))
            a, b = {"down": ([(18, 25), (13, 30), (11 + k, 36)], [(30, 25), (35, 30), (37 + k, 36)]),
                    "up": ([(18, 25), (15, 30), (13 + k, 36)], [(30, 25), (33, 30), (35 + k, 36)]),
                    "right": ([(17, 26), (13 - k, 31), (10 - k, 36)], [(25, 26), (24, 31), (22, 36)])}[view]
            cape = cloth([(x, y + d) for x, y in a], [(x, y + d) for x, y in b], NIGHT[1:4], waves=2, trim=BRASS[2], size=N).outline()
            out.insert([r for r, _ in out].index("epaulet") + 2 if view == "up" else 0, ("cape", cape))
        elif mage:
            rows = ["....R....", ".Z.ZRZ.Z.", "ZzZzRzZzZ", "yzzzzzzzy"]
            out.append(("crown", piece(rows, 20, 4 + d, {**M_BRASS, "R": FIRE[1]})))
            a, b = ([(17, 25), (13, 33), (11 + k, 42)], [(31, 25), (35, 33), (37 + k, 42)]) if view != "right" else ([(17, 26), (13 - k, 34), (9 - k, 42)], [(25, 26), (24, 34), (22, 42)])
            train = cloth([(x, y + (d if y < 42 else 0)) for x, y in a], [(x, y + (d if y < 42 else 0)) for x, y in b], RED[0:3], waves=2, trim=BRASS[2], size=N).outline()
            out.insert(0 if view != "up" else [r for r, _ in out].index("epaulet") + 2, ("train", train))
            sx = {"down": 13, "up": 35, "right": 35 + (1 if f == 1 else 0)}[view]
            orbs = {"down": ((-6, 1), (3, -8), (-5, 11)), "up": ((7, 0), (-1, -8), (6, 11)), "right": ((7, 0), (0, -8), (6, 11))}[view]
            for q, (x, y) in enumerate(orbs):
                yy = max(y + 11 + d + (k if q % 2 else -k), 2)
                out.append(("ember", piece([".2.", "232", "242", ".1."], sx + x - 1, yy, digits(FIRE), FIRE[0])))
        elif tier == 2:
            for q, dx in enumerate((0, 3)):
                path = {"down": [(31, 15), (35 + dx * 0.6, 18 + dx), (35 + dx + k, 26 + dx * 0.5)], "up": [(23 + dx, 17), (22 + dx + k, 24), (21 + dx * 2 + k * 2, 32)],
                        "right": [(18, 14), (12 - dx, 17), (11 - dx - k, 24 + dx * 0.5)]}[view]
                rib = small(band(smooth([(x, y + d) for x, y in path], 5), 1.0, IVORY[1:], 1.3, TEAL[1:]))
                out.insert(len(out) if view == "up" else 0, ("ribbon", rib))
            if view != "up":
                out.append(("jade", piece([".3.", "343", ".2."], 23 if view == "down" else 27, 11 + d, {**digits(TEAL), "4": WHITE}, None)))
        else:
            fs = {"down": [([(28, 9), (32, 5), (37, 3)]), ([(28, 11), (33, 9), (38, 9)])], "up": [([(20, 9), (16, 5), (11, 3)]), ([(20, 11), (15, 9), (10, 9)])],
                  "right": [([(21, 9), (17, 4), (11, 3)]), ([(20, 11), (15, 9), (9, 10)])]}[view]
            for path in fs:
                pp = smooth([(x, y + d) for x, y in path], 6)
                fe = tube(pp, [0.8 + 0.9 * math.sin(math.pi * min(i / 12 + 0.1, 1)) for i in range(len(pp))], [STEEL[3], WHITE, WHITE])
                tube(pp[-3:], [1.4, 1.2, 0.8], [HAIR[0], HAIR[0], HAIR[1]], into=fe)
                out.insert(0, ("feather", small(fe)))
            if view != "up":
                out.append(("jewel", piece([".Z.", "ZRZ", "zRz"], 23 if view == "down" else 27, 11 + d, {**M_BRASS, "R": RED[2]}, None)))
            out.append(("rim", piece(["zZZZZzzzzzy"], 19, 14 + d, M_BRASS, None)))
            paths = {"down": [[(16, 26), (10, 30), (11 + k, 37), (8 + k, 42)], [(32, 26), (38, 30), (36 + k, 37), (39 + k, 42)]],
                     "up": [[(18, 27), (24, 31), (30, 27)], [(18, 27), (12, 31), (13 + k, 41)], [(30, 27), (36, 31), (35 + k, 41)]],
                     "right": [[(20, 26), (13, 28), (10 - k, 34), (6 - k, 37)], [(19, 33), (14, 35), (12 - k, 41)]]}[view]
            for q, path in enumerate(paths):
                rib = small(band(smooth([(x, y + (d if y < 40 else 0)) for x, y in path], 5), 1.4, BLUE[2:5], 1.0))
                out.insert(len(out) if view == "up" and q == 0 else 0, ("silk", rib))
        return out

    return edit


def field_cloud(cv: Cv, d: int, lg: dict[str, str]) -> Cv:
    p, ink = cv.im.load(), rgba(INK)
    for x0, y0 in ((17, 35 + d), (26, 37 + d)):
        for j, row in enumerate(CLOUD_F):
            for i, ch in enumerate(row):
                if ch in lg and p[x0 + i, y0 + j][3] and p[x0 + i, y0 + j] != ink:
                    p[x0 + i, y0 + j] = rgba(lg[ch])
    return cv


def field_staff(cv: Cv, tier: int) -> Cv:
    """구슬을 감싼 가지를 금빛 초승달로 바꾸고 자루에 금테를 두른다"""
    x0, y0, x1, y1 = cv.im.getbbox()
    out = cv.copy() if tier == 2 else cv.recolor(ramp_map(DIRT[0:4], [LACQ[0], LACQ[1], LACQ[2], LACQ[3]]))
    moon = ["Z.....Z", "Z.....Z", "zZ...Zz", ".zZZZz.", "..yzy.."] if tier == 3 else ["......Z", "......Z", "z....Zz", ".zZZZz.", "..yzy.."]
    out.paste(Cv(N, N).grid(x0 + 1, y0 + 2, moon, M_BRASS).outline(), 0, 0)
    out.grid(x0 + 2, y0 + 1, [".232.", "23432", "23332", ".121."], digits(FIRE))
    for y in (y0 + 14, y1 - 5):
        out.rect(x0 + 3, y, 3, 1, BRASS[2]).rect(x0 + 3, y + 1, 3, 1, BRASS[1])
    return out


def field(tier: int) -> list[list[Cv]]:
    rows = []
    for name, _ in hf.ROWS:
        who, view = name.split("_")
        make = {"warrior": wear_warrior, "rogue": wear_rogue}.get(who)
        rows.append([redraw(name, f, make(tier, view, f) if make else wear_robe(who, tier, view, f)) for f in range(3)])
    return rows


# ---------------------------------------------------------------- 돌아온 이용자

FOX, LEAF, PAPER, ROSE, ROCK = PAL["fox"], PAL["leaf"], PAL["paper"], PAL["rose"], PAL["rock"]
IDLE, INHALE, WAVE = 0, 1, 2
FL = {**hf.SKIN, "K": INK, "W": WHITE, "h": RED[0], "i": RED[1], "o": "#e09090", "Q": HAIR[0], "q": HAIR[1], "e": HAIR[2], "r": HAIR[3]}

FACE_F = [
    "..23333333332..",
    ".2333444433332.",
    ".2344444444332.",
    ".234KK444KK432.",
    ".234KK444KK432.",
    ".23o4h444h4o32.",
    "..2344hhh4332..",
    "...244444332...",
]
FACE_GLAD = [
    "..23333333332..",
    ".2333444433332.",
    ".234K44444K432.",
    ".23K4K444K4K32.",
    ".2344444444432.",
    ".23ohWWWWho432.",
    "..234hiih332...",
    "...244444332...",
]
ARM_THIN = ["...3.4.4", "...34444", "...34443", "....333.", "...bbbc.", "...aabc.", "..aabc..", ".aabbc..", ".abbc...", "..cc...."]
# 갓과 모자 챙에 가리지 않게 바깥으로 뻗은 팔
ARM_OUT = [
    ".......4.4.4",
    ".......44444",
    ".......34443",
    "........333.",
    ".......bbbc.",
    "......aabbc.",
    ".....aabbc..",
    "...aaabbbc..",
    "..aabbbbc...",
    ".aabbbbc....",
    ".abbbcc.....",
    "..bbc.......",
]
ARM_WIDE = ["....4.4.4", "....44444", "....34443", ".....333.", "...aabbbb", "..aabbbcc", ".aaabbbc.", "aaabbbcc.", "aabbbcc..", "bbbcc....", "ccc......"]


def face(d: int, glad: bool, brow: Sequence[str] = (), extra: dict[str, str] | None = None) -> Cv:
    cv = piece(FACE_GLAD if glad else FACE_F, 17, 16 + d, FL)
    if brow and not glad:
        cv.grid(17, 18 + d, brow, {**FL, **(extra or {})})
    return cv


def folk(base: str, f: int, tint: dict[str, dict[str, str]], drop: Sequence[str], sleeve_c: Sequence[str],
         back: Sequence[Cv], top: Sequence[Cv], hold: Sequence[Cv] = (), brim: bool = False) -> Cv:
    """지도용 직업 그림에서 머리를 떼고 다른 사람의 머리와 물건을 얹는다. back과 top은 이미 숨쉬기가 반영된 층"""
    d = 1 if f == INHALE else 0
    wide = base in ("mage_down", "taoist_down")

    def edit(ls: list[tuple[str, Cv]]) -> list[tuple[str, Cv]]:
        out = [("back", b) for b in back]
        seen = 0
        for role, cv in ls:
            if role in ("arm", "sleeve"):
                seen += 1
                if f == WAVE and seen == (1 if wide else 2):
                    continue
            if role in drop or role == "head":
                continue
            m = tint.get(role) or (tint.get("arm") if role == "sleeve" else None) or tint.get("all", {})
            out.append((role, cv.recolor(m).shift(0, 0 if role in ("leg", "shoe") else d)))
        out += [("hold", h) for h in hold]
        lg = {**FL, **dict(zip("abc", sleeve_c))}
        if f == WAVE and brim:
            return out + [("top", t) for t in top] + [("wave", piece(ARM_OUT, 29, 15, lg))]
        if f == WAVE:
            out.append(("wave", piece(ARM_WIDE, 28, 15, lg) if wide else piece(ARM_THIN, 29, 15, lg)))
        return out + [("top", t) for t in top]

    return redraw(base, STAND, edit)


def user_stonefist(f: int) -> Cv:
    """돌주먹: 상투에 붉은 띠, 턱수염 자국, 풀빛 갑옷의 덩치"""
    d = 1 if f == INHALE else 0
    hair = piece([
        "......qeqQ.....",
        ".....qerqqQ....",
        "......iiiQ.....",
        "....qqeqqqQQ...",
        "..qqerqqqqqQQ..",
        ".qqerqqqqqqqQQ.",
        "qqeeqqqqqqqqqQQ",
        "qeqqqqqqqqqqqQQ",
        "UjjjjjjjjjiiiiH",
        "jjjjjjjjiiiiiHH",
        "qq...........QQ",
        "qQ...........QQ",
        "q.............Q",
    ], 17, 6 + d, {**FL, "U": RED[3], "j": RED[2], "H": RED[0]})
    knot = piece(["jj..", "ijjj", "..ij", ".ij.", "ij.."], 31, 14 + d, {"i": RED[1], "j": RED[2]})
    beard = Cv(N, N).grid(17, 16 + d, [".", ".", ".", ".", ".", "...a.......a...", "...aa.....aa...", "....aaaaaa....."], {"a": SKIN[1]})
    armor = ramp_map(LACQ, LEAF)
    fist = [piece(["788", "777", "667"], 14, 31 + d, dict(zip("678", IVORY[1:])))]
    if f != WAVE:
        fist.append(piece(["887", "777", "766"], 31, 31 + d, dict(zip("678", IVORY[1:]))))
    return folk("warrior_down", f, {"torso": armor, "skirt": armor, "arm": armor, "pad": ramp_map(STEEL, [ROCK[0], ROCK[1], ROCK[2], ROCK[4], ROCK[5]])}, ["hilt", "tuft"], [LEAF[3], LEAF[2], LEAF[1]],
                [knot], [face(d, f == WAVE, ["..eeee..eeee..."]), beard, hair], fist)


def user_sprout(f: int) -> Cv:
    """콩나물국밥: 노란 두건에 콩나물 한 줄기, 손에는 뚝배기"""
    d = 1 if f == INHALE else 0
    cap = piece([
        ".....zzzzy.....",
        "...zzZZzzzyy...",
        "..zZZzzzzzzyy..",
        ".zZZzzzzzzzyyx.",
        ".zZzzzzzzzzyyx.",
        "zzzzzzzzzzzyyyx",
        "xxyyyyyyyyyxxxx",
        "zzZZzzzzzzzzyyx",
        "yzzzzzzzzzzyyxx",
        "ee...........QQ",
        "qQ...........QQ",
    ], 17, 8 + d, {**FL, **M_BRASS})
    sprout = piece(["ZZ...", "ZZZ.w", ".z.ww", "..ww.", "..w..", "..w.."], 21, 2 + d, {**M_BRASS, "w": IVORY[3]})
    pot = piece(["ccgcggc", "bbbbbba", "bbbbbaa", ".bbbaa."], 9, 30 + d, {"c": PAPER[2], "g": LEAF[4], "a": ROCK[1], "b": ROCK[2]})
    steam = Cv(N, N).grid(9, 24 + d, [".w...w.", "w...w..", ".w...w."] if f != INHALE else ["w...w..", ".w...w.", "w...w.."], {"w": IVORY[3]})
    cloth_m = {**ramp_map(HAIR, [DIRT[1], DIRT[2], DIRT[3], DIRT[4]])}
    scarf = ramp_map(BLUE, [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]])
    return folk("rogue_down", f, {"torso": cloth_m, "arm": cloth_m, "leg": cloth_m, "scarf": scarf, "tail": scarf}, ["knot", "dagger", "scarf"], [DIRT[3], DIRT[2], DIRT[1]],
                [], [face(d, f == WAVE), cap, sprout], [pot, steam, small_scarf(d, LEAF[1:4])])


def small_scarf(d: int, ramp: Sequence[str]) -> Cv:
    return piece([".cccbbbbba..", "ccbbbbbbbbaa", ".aabbbbbaa.."], 18, 24 + d, dict(zip("abc", ramp)))


def user_barefoot(f: int) -> Cv:
    """맨발의검객: 산발한 머리에 낡은 도포, 짚신은 한 짝뿐"""
    d = 1 if f == INHALE else 0
    hair = piece([
        ".....e.qq......",
        "..q.qeeqqqQ.Q..",
        "...qeeqqqqqQ...",
        "..qeerqqqqqqQ..",
        ".qqerqqqqqqqqQ.",
        "qqeeqqqqqqqqqQQ",
        "qeqqqqqqqqqqqQQ",
        "qqqqeqqqqqQqqqQ",
        "qqqQ3qqQ3qq3qqQ",
        "qqQ..qQ..Q..QqQ",
        "qq...........QQ",
        "qq...........QQ",
        "qq...........QQ",
        "q.............Q",
        "qQ...........QQ",
    ], 17, 7 + d, FL)
    mane = piece(["qqqqqqqqqqqqqqq", "qqqqqqqqqqqqqQQ", "qqqqqqqqqqqqqQQ", ".qqqqqqqqqqqQQ.", ".qqqQqqqqQqqQQ.", "..qQ.qqqQ.qQ..."], 17, 18 + d, FL)
    hilt = piece(["ab.....", "bcC....", "..CcC..", "...cCcb", "....bba", "....baa"], 10, 15 + d, {"a": STEEL[1], "b": STEEL[3], "c": BLUE[1], "C": BLUE[2]})
    # 자락을 걷어 정강이와 발이 보인다
    legs = Cv(N, N).rect(19, 38, 4, 5, SKIN[2]).rect(22, 38, 1, 5, SKIN[1]).rect(25, 38, 4, 5, SKIN[2]).rect(28, 38, 1, 5, SKIN[1])
    legs.rect(25, 42, 6, 2, SKIN[3]).rect(25, 43, 6, 1, SKIN[2]).dots([(27, 43), (29, 43)], SKIN[0])
    legs.grid(17, 41, [".bcccb", "SbcbSb", "cdcdcd"], {"S": SKIN[3], "b": DIRT[1], "c": PAPER[3], "d": PAPER[1]})
    legs.outline()
    robe = {**ramp_map(IVORY, [NIGHT[2], NIGHT[3], STEEL[2], STEEL[3]]), **ramp_map(TEAL, [DIRT[0], DIRT[1], DIRT[2], DIRT[3]])}
    stub = Cv(N, N).grid(17, 16 + d, [".", ".", ".", ".", ".", "...a.......a...", "....a.....a....", "......a.a......"], {"a": SKIN[1]})

    def cut(cv: Cv) -> Cv:
        out = Cv(N, N)
        out.im.paste(cv.im.crop((0, 0, N, 39)), (0, 0))
        p = out.im.load()
        for x in range(N):  # 해진 자락
            for y in range(37 + (x * 5 % 3) - (x // 4 % 2), 40):
                p[x, y] = (0, 0, 0, 0)
        for x in range(N):
            for y in range(28, 40):
                if p[x, y] == rgba(INK) and y >= 36:
                    p[x, y] = (0, 0, 0, 0)
        return out.outline()

    def edit(ls: list[tuple[str, Cv]]) -> list[tuple[str, Cv]]:
        out = [("back", hilt), ("back", mane), ("leg", legs)]
        for i, (role, cv) in enumerate(ls):
            if role == "body":
                out.append((role, cut(cv.recolor(robe)).shift(0, d)))
            elif role == "sleeve" and not (f == WAVE and i == 3):
                out.append((role, cv.recolor(robe).shift(0, d)))
        out.append(("hand", piece(["344", "233"], 15, 33 + d, FL)))
        if f == WAVE:
            out.append(("wave", piece(ARM_WIDE, 28, 15, {**FL, "a": STEEL[3], "b": STEEL[2], "c": NIGHT[3]})))
        else:
            out.append(("hand", piece(["443", "332"], 30, 33 + d, FL)))
        return out + [("top", face(d, f == WAVE)), ("top", stub), ("top", hair)]

    return redraw("taoist_down", STAND, edit)


GRANNY = [
    "......687.......",
    ".....78876......",
    "......Z76.......",
    "....7788776.....",
    "...788887776....",
    "..78887777766...",
    "..78833333776...",
    "..78344444376...",
    "..7344444443 6..",
    "..63KK444KK36...",
    "...34h444h43....",
    "...234hhh432....",
    "....2344432.....",
    "...uu77w77uu....",
    "..uUUv7w7vUut...",
    ".uUUUvv7vvUUut..",
    ".uUUvvvwvvvUut..",
    ".uUvvvvwvvvvut..",
    ".uUvvvvwvvvvtt..",
    ".34vvvvvvvvv43..",
    "...SSSSSSSss....",
    "...SRSSSSSss....",
    "..SRSSSSSSSss...",
    "..SRSSsSSSsss...",
    "..SRSSsSSSsss...",
    "..SSSsSSSSsss...",
    "..sssssssssss...",
    "....88...88.....",
    "....77...77.....",
]
KID = [
    "...qqeqqq...",
    "..qeeqqqqQ..",
    ".qeeqqqqqqQ.",
    ".qeqqqqqqqQ.",
    ".qqqqqqqqqQ.",
    ".q34434443Q.",
    ".234444443 2",
    ".23K444K432.",
    ".23K444K432.",
    ".2o443444o2.",
    "..234hh332..",
    "...yy8yyy...",
    "..zZzy8zyx..",
    ".izZzzyzyxi.",
    ".8zzzzyzyx8.",
    ".gzzzzyzyxg.",
    ".4.iiiiii.4.",
    "...bbbbbb...",
    "...Bbb.bb...",
    "...Bbb.bb...",
    "...77..77...",
    "...qq..QQ...",
]
KID_GLAD = {6: ".2344444432.", 7: ".23K4444K32.", 8: ".2K4K44K4K2.", 9: ".2o4hWWh4o2.", 10: "..234ii332.."}


def user_granny(f: int) -> Cv:
    """할머니옆자리: 지팡이 짚은 할머니와 색동저고리 손자"""
    d = 1 if f == INHALE else 0
    lg = {**FL, **dict(zip("5678", IVORY)), "Z": BRASS[2], "u": PURPLE[2], "U": PURPLE[3], "t": PURPLE[1], "v": PURPLE[1], "w": PURPLE[4],
          "S": IVORY[2], "R": IVORY[3], "s": IVORY[1]}
    g = [r.replace(" ", "3") for r in GRANNY]
    lo = piece(g[25:], 7, 40, lg)
    hi = piece(g[:25], 7, 15 + d, lg)
    cane = Cv(N, N).rect(7, 32 + d, 2, 12 - d, DIRT[2]).rect(8, 32 + d, 1, 12 - d, DIRT[1]).rect(6, 31 + d, 4, 2, DIRT[3]).outline()
    kl = {**FL, **M_BRASS, "8": IVORY[3], "7": IVORY[2], "g": LEAF[3], "b": BLUE[2], "B": BLUE[3], "i": RED[2]}
    k = [r.replace(" ", "3") for r in KID]
    if f == WAVE:
        k = [KID_GLAD.get(i, r) for i, r in enumerate(k)]
        k[13:17] = [".izZzzyzyx..", ".8zzzzyzyx..", ".gzzzzyzyx..", ".4.iiiiii..."]
    feet, up = piece(k[17:], 26, 39, kl), piece(k[:17], 26, 22 + d, kl)
    out = [lo, feet, hi, cane, piece(["343", "232"], 7, 33 + d, FL)]
    if f == WAVE:
        out.append(piece(["...4.4.4", "...44444", "....333.", "...ii88.", "..gg88..", ".zzgg...", "Zzzz...."], 35, 26, kl))
    return hf.stack(*out, up)


def user_student(f: int) -> Cv:
    """수능끝났다: 단발머리에 동그란 안경, 분홍 저고리와 책"""
    d = 1 if f == INHALE else 0
    bob_back = piece(["eeeeeeeeeeeeeeeee"] * 4 + [".eeeeeeeeeeeeeqq."], 16, 19 + d, {**FL, "e": HAIR[2], "q": HAIR[1]})
    lg = {"a": HAIR[1], "b": HAIR[2], "c": HAIR[3], "d": DIRT[4], "R": ROSE[1], "r": ROSE[2]}
    hair = piece([
        "......bbbbb......",
        "....bbccccbbb....",
        "...bccdcccbbba...",
        "..bccddccbbbbba..",
        ".bbcddccbbbbbbaa.",
        ".bccdccbbbbbbbaa.",
        "bbccccbbbbbbbbbaa",
        "bbccbbbbbbbbbbbaa",
        "bbbbbbbbbbbbbbbaa",
        "bbbbcbbbcbbbbabaa",
        "bbb..b.b..b..bbaa",
        "bbb...........baa",
        "bb.............aa",
        "bb.............aa",
        "bb.............aa",
        "bbb...........aaa",
        ".bb...........aa.",
    ], 16, 7 + d, lg)
    glass = Cv(N, N).grid(19, 18 + d, [".ss.....ss.", "s..s...s..s", "s..sssss..s", ".ss.....ss."], {"s": STEEL[2]})
    book = piece(["BBBBBB", "BmmmmB", "BwwwmB", "BmwmmB", "BmmmmB", "7878 7".replace(" ", "8")], 11, 29 + d, {"B": TEAL[1], "m": TEAL[2], "w": IVORY[3], "7": IVORY[2], "8": IVORY[3]})
    robe = {**ramp_map(PURPLE, [RED[0], ROSE[0], ROSE[1], ROSE[2]]), **ramp_map(BRASS, [TEAL[0], TEAL[1], TEAL[2], TEAL[2]])}
    return folk("mage_down", f, {"body": robe, "sleeve": robe, "shoe": ramp_map(RED, [HAIR[0], HAIR[1]])}, ["ribbon", "staff", "hand"], [ROSE[2], ROSE[1], ROSE[0]],
                [bob_back], [face(d, f == WAVE), glass, hair], [book, piece(["443", "332"], 15, 31 + d, FL)])


def user_fisher(f: int) -> Cv:
    """낚시되나요: 삿갓과 도롱이, 물고기가 달린 낚싯대"""
    d = 1 if f == INHALE else 0
    pg = dict(zip("abcd", PAPER)) | {"x": DIRT[2], "y": DIRT[3]}
    hat = piece([
        "............c............",
        "..........dccb...........",
        ".........ddcbbb..........",
        ".......dddcbcbbb.........",
        "......ddcddcbbcbbb.......",
        "....dddcddccbbbcbbba.....",
        "..dddcdddcccbbbbcbbbaa...",
        ".ddccddcccccbbbbbbcbbbaa.",
        "ddddccccccccbbbbbbbbaaaaa",
        "xyxyxyxyxyxyxyxyxyxyxyxyx",
    ], 12, 6 + d, pg)
    straw = piece([
        "......cdcbcbcb......",
        "....cdcdccbcbcba....",
        "..cdcdcdccbcbbabba..",
        ".cdcdccdccbcbcbabba.",
        ".cdccdcdccbcbbcabba.",
        "cdc.dcdccbcbcbab.aba",
        "cd..dcdc.cbcb.ba..ab",
        "c...d.c..c.b...a...b",
    ], 14, 23 + d, pg)
    rod = Cv(N, N).line([(11, 43), (5, 4 + d)], DIRT[3]).line([(11, 43), (9, 30)], DIRT[1]).outline()
    fish = piece(["..c.", ".cbb", ".wbb", "wwbb", "wwbb", ".wb.", ".bb.", "b..b"], 1, 18 + d + (1 if f == WAVE else 0), {"c": STEEL[1], "b": STEEL[2], "w": STEEL[4]})
    line = Cv(N, N).line([(4, 6 + d), (3, 16 + d + (1 if f == WAVE else 0))], IVORY[2])
    cloth_m = {**ramp_map(HAIR, [WATER[1], WATER[2], WATER[2], WATER[3]])}
    return folk("rogue_down", f, {"torso": cloth_m, "arm": cloth_m, "leg": cloth_m}, ["knot", "dagger", "scarf", "tail"], [WATER[3], WATER[2], WATER[1]],
                [line, rod, fish], [straw, face(d, f == WAVE, ["..eeee...eeee.."]), hat], [], True)


def user_headman(f: int) -> Cv:
    """버들골이장: 갓에 하늘빛 도포, 팔자수염과 부채"""
    d = 1 if f == INHALE else 0
    hat = piece([
        ".......bbbbba.......",
        ".......bcbbba.......",
        ".......bcbbba.......",
        ".......bcbbba.......",
        ".......bcbbba.......",
        "......jjjjjjji......",
        "..bbbbbbbbbbbbbbaa..",
        "bcccbbbbbbbbbbbbbaaa",
        ".aaaaaaaaaaaaaaaaaa.",
    ], 14, 8 + d, {"a": INK, "b": HAIR[0], "c": HAIR[2], "j": RED[1], "i": RED[0]})
    beard = Cv(N, N).grid(17, 21 + d, ["....ee...ee....", "...e.......e...", "......eee......", "......ere......", ".......e......."], FL)
    strings = Cv(N, N).line([(18, 17 + d), (20, 24 + d), (22, 27 + d)], HAIR[0]).line([(30, 17 + d), (28, 24 + d), (25, 27 + d)], HAIR[0])
    fan = piece(["..bwbwb..", ".wbwbwbw.", "bwbjbjbwb", ".wbwbwbw.", "..wbwbw..", "...ccc...", "....c...."], 9, 26 + d, {"w": IVORY[3], "b": IVORY[2], "c": DIRT[2], "j": RED[2]})
    robe = {**ramp_map(IVORY, [BLUE[2], BLUE[3], BLUE[4], STEEL[4]]), **ramp_map(TEAL, [BLUE[0], BLUE[1], BLUE[1], BLUE[2]])}
    return folk("taoist_down", f, {"body": robe, "sleeve": robe}, ["whisk", "hand"], [STEEL[4], BLUE[4], BLUE[3]],
                [], [face(d, f == WAVE, ["..eeee...eeee.."]), beard, strings, hat], [fan, piece(["344", "233"], 13, 32 + d, FL)], True)


def user_shiver(f: int) -> Cv:
    """추위많이탐: 털모자와 목도리로 싸맨 솜옷 차림"""
    d = 1 if f == INHALE else 0
    fur = dict(zip("abcd", FOX)) | {"w": IVORY[3], "v": IVORY[2], "u": IVORY[1]}
    hat = piece([
        "........ww.........",
        "........wwvu.......",
        "......bccccbbb.....",
        "....bccdcccccbbb...",
        "...bcddccccccbbba..",
        "..bccddcccccccbbba.",
        "..bcddccccccccbbba.",
        ".wwvwwwvwwwvwwwvvu.",
        "wwwwwvwwwwvwwwwvuuu",
        ".wvwwwwvwwwvwwvvuu.",
        "wwv.............vuu",
        "wvv.............vuu",
        "bcc.............bba",
        "bcc.............bba",
        "bccb...........bbba",
        ".bcb...........bba.",
    ], 15, 6 + d, fur)
    scarf = piece([".ccccbcbbbbba..", "ccbccccbbcbbbaa", "bcccbccccbbbbaa", ".abbbbbbbbbaa.."], 17, 22 + d, dict(zip("abc", RED[0:3])))
    tail = piece(["cbb", "ccb", "cbb", "ccb", "bbb", "w.w"], 26, 26 + d, {**dict(zip("abc", RED[0:3])), "w": RED[3]})
    coat_m = {**ramp_map(PURPLE, [TEAL[0], TEAL[0], TEAL[1], TEAL[2]]), **ramp_map(BRASS, [TEAL[0], TEAL[0], TEAL[0], TEAL[1]])}
    quilt = Cv(N, N).dots([(x, y + d) for y in (34, 38) for x in range(17 + y % 4, 32, 4)], TEAL[0])
    puff = [Cv(N, N).grid(33, 21, [".w.", "www", ".ww"], {"w": IVORY[3]})] if f == INHALE else []
    muff = [] if f == WAVE else [piece(["wwvwwvu", "wvwwvwu", "vwwvwuu", ".uuuuu."], 21, 31 + d, fur)]
    cuff = Cv(N, N).grid(14, 32 + d, ["wwwwv", "vvvuu"], fur)
    return folk("mage_down", f, {"body": coat_m, "sleeve": coat_m, "shoe": ramp_map(RED, [DIRT[0], DIRT[1]])}, ["ribbon", "staff", "hand"], [TEAL[2], TEAL[1], TEAL[0]],
                [], [face(d, f == WAVE, ["...KK.....KK..."]), scarf, tail, hat, *puff], [quilt, cuff, *muff], True)


USERS: list[tuple[str, Callable[[int], Cv]]] = [
    ("stonefist", user_stonefist), ("sprout", user_sprout), ("barefoot", user_barefoot), ("granny", user_granny),
    ("student", user_student), ("fisher", user_fisher), ("headman", user_headman), ("shiver", user_shiver),
]


# ---------------------------------------------------------------- 깨진 몹

Bands = Sequence[tuple[int, int, int]]
Holes = Sequence[tuple[int, int, int, int]]
# 몹마다 (mobs.png의 줄, 다섯 프레임의 (밀린 줄 y0·y1·dx, 구멍 x·y·w·h))
GLITCH: dict[str, tuple[int, list[tuple[Bands, Holes]]]] = {
    "xsquirrel": (0, [
        ([(23, 26, -3), (36, 38, 4)], [(31, 20, 8, 7), (19, 37, 5, 5)]),
        ([(29, 32, 4), (19, 20, -3)], [(33, 31, 7, 8), (13, 20, 4, 3)]),
        ([(33, 36, -4), (18, 20, 3)], [(20, 27, 7, 5), (32, 18, 6, 6)]),
        ([(24, 27, 3), (37, 39, -4)], [(36, 16, 6, 8), (21, 29, 5, 5)]),
        ([(30, 34, -4), (22, 23, 3)], [(32, 27, 7, 6), (17, 36, 5, 5)]),
    ]),
    "xbat": (3, [
        ([(11, 13, 2), (22, 24, -2)], [(36, 13, 6, 6), (8, 12, 4, 5)]),
        ([(17, 19, -2), (26, 28, 2)], [(9, 22, 6, 6), (34, 17, 6, 5)]),
        ([(8, 10, 3), (20, 23, -4)], [(27, 10, 7, 6), (15, 24, 4, 4)]),
        ([(13, 15, -4), (24, 27, 2)], [(28, 18, 7, 7), (36, 6, 5, 4)]),
        ([(19, 21, 3), (28, 30, -2)], [(27, 20, 7, 7), (8, 21, 4, 5)]),
    ]),
    "xfox": (5, [
        ([(22, 25, -3), (37, 39, 4)], [(24, 28, 8, 6), (37, 18, 5, 6)]),
        ([(29, 32, 3), (17, 18, -3)], [(37, 27, 6, 7), (16, 33, 4, 5)]),
        ([(34, 37, -4), (19, 21, 3)], [(19, 27, 7, 6), (37, 23, 5, 5)]),
        ([(25, 28, 3), (12, 14, -3)], [(27, 23, 7, 6), (38, 18, 5, 6)]),
        ([(31, 34, -4), (20, 22, 3)], [(23, 28, 7, 6), (38, 28, 4, 4)]),
    ]),
}


def ghost(im: Image.Image, dx: int, c: str) -> Image.Image:
    """한쪽으로 어긋난 단색 그림자"""
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    mask = Image.new("L", im.size, 0)
    mask.paste(im.getchannel("A"), (dx, 0))
    out.paste(rgba(c), (0, 0), mask)
    return out


def glitch(im: Image.Image, bands: Bands, holes: Holes, i: int) -> Cv:
    w, h = im.size
    body = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    body.paste(im, (0, 0))
    off = [0] * h
    for y0, y1, dx in bands:
        row = im.crop((0, y0, w, y1 + 1))
        box = row.getbbox()
        if not box:
            continue
        dx = max(dx, 1 - box[0]) if dx < 0 else min(dx, w - 1 - box[2])  # 칸 밖으로 밀리지 않게
        body.paste((0, 0, 0, 0), (0, y0, w, y1 + 1))
        body.paste(row, (dx, y0))
        for y in range(y0, y1 + 1):
            off[y] = dx
    px = body.load()
    ink = rgba(INK)
    # 구멍: 몸 안에서만 뚫리고, 격자와 별이 비친다
    for k, (x0, y0, hw, hh) in enumerate(holes):
        for y in range(y0, y0 + hh):
            for x in range(x0, x0 + hw):
                if not (0 <= x < w and px[x, y][3]) or px[x, y] == ink:
                    continue
                c = VOID[2] if (x - x0) % 4 == 3 or (y - y0) % 4 == 3 else VOID[0]
                if y == y0 or x == x0:
                    c = INK
                px[x, y] = rgba(c)
        for n, c in enumerate((WHITE, BLUE[4])):
            sx, sy = x0 + 1 + (k * 3 + i * 2 + n * 3) % (hw - 1), y0 + 1 + (i * 3 + k + n * 2) % (hh - 1)
            if px[sx, sy] in (rgba(VOID[0]), rgba(VOID[2])):
                px[sx, sy] = rgba(c)
    out = Cv(w, h)
    side = 1 if i % 2 == 0 else -1
    # 어긋난 윤곽: 여느 줄은 2px, 밀린 줄은 3px
    cy, mg = ghost(body, -2 * side, VOID[3]), ghost(body, 2 * side, VOID[4])
    cy2, mg2 = ghost(body, -3 * side, VOID[3]), ghost(body, 3 * side, VOID[4])
    for y in range(h):
        wide = off[y] != 0
        for g in ((cy2, mg2) if wide else (cy, mg)):
            out.im.alpha_composite(g.crop((0, y, w, y + 1)), (0, y))
    out.im.alpha_composite(body)
    # 떨어져 나온 조각
    a = out.im.load()
    n = 0
    for k in range(60):
        x, y = 2 + (k * 17 + i * 13) % (w - 6), 4 + (k * 23 + i * 7) % (h - 14)
        near = [a[x + p, y + q][3] for p in range(-1, 4) for q in range(-1, 4)]
        ring = [a[x + p, y + q][3] for p, q in ((-4, 1), (5, 1), (1, -4), (1, 5)) if 0 <= x + p < w and 0 <= y + q < h]
        if any(near) or not any(ring):
            continue
        size = 3 if n == 0 else 2
        out.rect(x, y, size, size, (VOID[3], VOID[4], FOX[2])[n % 3] if n else VOID[2])
        if n == 0:
            out.rect(x + 1, y + 1, 1, 1, VOID[3])
        n += 1
        if n == 4:
            break
    return out


def glitch_mob(row: int, plan: list[tuple[Bands, Holes]]) -> list[Cv]:
    src = Image.open(OUT / "mobs.png").convert("RGBA")
    return [glitch(src.crop((i * 48, row * 48, i * 48 + 48, row * 48 + 48)), b, h, i) for i, (b, h) in enumerate(plan)]


# ---------------------------------------------------------------- 이름 없는 이용자

ASH = [NIGHT[0], NIGHT[1], NIGHT[2], STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
ASH_CUT = [22, 40, 62, 88, 128, 184]
SHADOW = {"a": NIGHT[0], "b": NIGHT[0], "c": NIGHT[0], "d": NIGHT[1], "k": NIGHT[0], "w": NIGHT[0], "m": NIGHT[0]}
# 고개를 숙이고 무기를 늘어뜨린 자세로 바꾼다
SLUMP: dict[str, dict] = {
    "warrior": dict(neck=(33, 31), near=(39, 47), deg=66, ln=15, far=(44, 46), plume=[(-6, -19), (-11, -14), (-12, -7)]),
    "rogue": dict(neck=(34, 32), near=(39, 48), ndeg=62, far=(46, 46), fdeg=70, scarf=[(-9, 5), (-13, 12), (-14, 19)]),
    "mage": dict(neck=(33, 31), near=(46, 44)),
    "taoist": dict(neck=(33, 32), near=(41, 46), deg=20, hair=[(52, 50), (54, 54), (54, 58)], far=(40, 44), fsign=False),
}


GAIN = {"warrior": 1.0, "rogue": 1.6, "mage": 1.3, "taoist": 0.92}  # 어두운 옷은 밝기를 올려 배경에 묻히지 않게 한다


def ashen(cv: Cv, gain: float) -> Cv:
    """밝기만 남기고 잿빛과 남색으로 바꾼다"""
    face = {rgba(NIGHT[0]), rgba(NIGHT[1])}
    p, ink = cv.im.load(), rgba(INK)
    for y in range(cv.h):
        for x in range(cv.w):
            r, g, b, a = p[x, y]
            if a and p[x, y] != ink and p[x, y] not in face:
                lum = (0.3 * r + 0.59 * g + 0.11 * b) * gain
                p[x, y] = rgba(ASH[sum(lum > c for c in ASH_CUT)])
    return cv


def crumble(cv: Cv, seed: int, drift: int, limit: int) -> Cv:
    """등 쪽 가장자리가 네모난 조각으로 떨어져 흩어진다. 왼쪽을 보므로 등은 오른쪽이다. limit 너머는 무기라 건드리지 않는다"""
    p = cv.im.load()
    was = cv.copy().im.load()
    S = 4

    def full(x: int, y: int) -> bool:
        return 0 <= x < FW and 0 <= y < FH and was[x, y][3] > 0

    x0, y0, x1, y1 = cv.im.getbbox()
    mid = x0 + (x1 - x0) * 0.45
    big = [(x, y) for x in range(FW - 9) for y in range(FH - 9) if all(full(x + a, y + b) for a in range(10) for b in (0, 3, 6, 9))]
    core = {(x + a, y + b) for x, y in big for a in range(10) for b in range(10)}
    bits: list[tuple[int, int, int]] = []
    for by in range(y0 - 1, min(y1, 53), S):
        for bx in range(x0 + 1, min(x1, limit), S):
            cells = sum(full(bx + a, by + b) for a in range(S) for b in range(S))
            # 무기나 팔처럼 가는 곳은 끊어지지 않게 둔다
            thick = sum((bx + a, by + b) in core for a in range(S) for b in range(S)) >= 5
            rim = not full(bx + S + 1, by + 1) and not full(bx + S + 2, by + 2)
            roll = (bx * 73 + by * 151 + seed * 37 + (bx * by) % 17 * 11) % 100
            above = bool(bits) and bits[-1][1] == by - S and abs(bits[-1][0] - bx) <= S
            if cells >= 6 and thick and rim and bx >= mid and roll < (30 if above else 85):
                bits.append((bx, by, roll))
    gone = {(bx + a, by + b) for bx, by, _ in bits for a in range(S + 1) for b in range(S)
            if full(bx + a, by + b) and ((bx + a, by + b) in core or a < S)}
    for q in gone:
        p[q] = (0, 0, 0, 0)
    # 떨어져 나간 자리에만 새 윤곽을 긋는다
    cv.dots([(x, y) for x, y in sorted(gone) if any(p[x + a, y + b][3] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))], INK)

    # 살 없이 남은 윤곽 부스러기를 치운다
    ink = rgba(INK)
    husk = [(x, y) for x in range(1, FW - 1) for y in range(1, FH - 1) if p[x, y] == ink and not any(
        p[x + a, y + b][3] and p[x + a, y + b] != ink for a in (-1, 0, 1) for b in (-1, 0, 1))]
    cv.dots(husk, None)

    def shard(x: int, y: int, size: int, k: int) -> None:
        if not (2 <= x and x + size < FW - 2 and 2 <= y) or any(p[x + a, y + b][3] for a in range(-1, size + 1) for b in range(-1, size + 1)):
            return
        lit, base = (STEEL[3], STEEL[1]) if k % 3 else (STEEL[2], STEEL[0])
        if k % 4 == 1:
            lit, base = VOID[3], VOID[2]
        cv.rect(x, y, size, size, base).rect(x, y, size, 1, lit if size > 1 else base)
        if size > 2:
            cv.rect(x, y, 1, size, lit)

    for k, (bx, by, roll) in enumerate(bits):
        shard(bx + 3 + drift, by - 1 - drift, 3, k)
        shard(bx + 8 + roll % 3 + drift, by - 4 - roll % 4 - drift, 2, k + roll)
        shard(bx + 12 + roll % 4, by - 9 - roll % 5 - drift, 1, k + 1)
    return cv


def swap_shade(rows: Sequence[str]) -> list[str]:
    """머리 윗부분의 명암만 좌우로 바꾼다. 얼굴이 섞인 줄은 둔다"""
    out = []
    for row in rows:
        body = row.strip(".")
        a = len(row) - len(row.lstrip("."))
        out.append(row[:a] + body[::-1] + row[a + len(body):] if body.isdigit() else row)
    return out


def back_drape(plain: Callable[..., Cv]) -> Callable[..., Cv]:
    """오른쪽에서 빛을 받는 천"""
    def draw(rows, ramp, folds=(), curve=1.5, tex=None):  # type: ignore[no-untyped-def]
        w = FW - 1
        return plain([(y, w - b, w - a) for y, a, b in rows], ramp, [(1 - u, v) for u, v in folds], curve, tex).flip()
    return draw


def lost(who: str) -> list[Cv]:
    """왼쪽을 보게 뒤집으므로 빛을 미리 반대로 두고 그린다"""
    poses = {"warrior": hb.WARRIOR, "rogue": hb.ROGUE, "mage": hb.MAGE, "taoist": hb.TAOIST}[who]
    calm = {**poses[0], **SLUMP[who]}
    sag = hb.breathe(calm)
    if who == "mage":
        sag["butt"] = calm.get("butt")
    if who == "rogue":
        sag["scarf"] = [(-9, 4), (-14, 11), (-16, 17)]
    legend, feats, rows, light, plain = hb.HEAD_LEGEND[who], hb.FEATURES[who], hb.HEADS[who], hb.LIGHT, hb.drape
    hb.LIGHT, hb.drape = (-light[0], light[1]), back_drape(plain)
    if who != "taoist":  # 도사의 관은 좌우 모양이 달라 바꾸지 않는다
        hb.HEADS[who] = swap_shade(rows)
    hb.HEAD_LEGEND[who] = {**legend, **SHADOW}
    hb.FEATURES[who] = {m: (0, 0, []) for m in feats}  # 눈, 눈썹, 입을 모두 지운다
    try:
        out = []
        for i, p in enumerate((calm, sag, poses[2], poses[3], poses[5])):
            cv = {"warrior": hb.draw_warrior, "rogue": hb.draw_rogue}.get(who, lambda q: hb.draw_robe(q, who))(p)
            out.append(crumble(ashen(cv.flip(), GAIN[who]), len(who) * 7 + (0 if i < 2 else i), 1 if i == 1 else 0, 44 if i == 2 else FW))
        return out
    finally:
        hb.HEAD_LEGEND[who], hb.FEATURES[who], hb.HEADS[who], hb.LIGHT, hb.drape = legend, feats, rows, light, plain


# ---------------------------------------------------------------- 검사와 저장

def audit(im: Image.Image, name: str, fw: int, fh: int, cols: int, rows: int, foot: int | None, edge_ok: Sequence[str] = ()) -> None:
    """크기, 공용 색, 반투명, 잘림, 발바닥 높이가 어긋나면 멈춘다"""
    assert im.size == (fw * cols, fh * rows), f"{name}: 크기 {im.size}"
    assert not off_palette(im), f"{name}: 공용 색이 아님 {off_palette(im)}"
    assert {a for _, a in im.getchannel("A").getcolors()} <= {0, 255}, f"{name}: 반투명"
    fine = {rgba(c) for c in (INK, *edge_ok)}
    for j in range(rows):
        for i in range(cols):
            f = im.crop((i * fw, j * fh, i * fw + fw, j * fh + fh))
            box, px = f.getbbox(), f.load()
            assert box, f"{name} {j},{i}: 빈 프레임"
            rim = [(x, y) for x in range(fw) for y in (0, fh - 1)] + [(x, y) for y in range(fh) for x in (0, fw - 1)]
            cut = [q for q in rim if px[q][3] and px[q] not in fine]
            assert not cut, f"{name} {j},{i}: 잘림 {cut[:4]}"
            assert foot is None or box[3] == foot, f"{name} {j},{i}: 바닥 {box[3]}, 기대 {foot}"


def main() -> None:
    for tier in (2, 3):
        im = sheet(battle(tier), FW, FH)
        audit(im, f"heroes_battle{tier}", FW, FH, 8, 4, GROUND + 2, [FOXFIRE[1]])
        save(im, f"heroes_battle{tier}.png")
        im = sheet(field(tier), N, N)
        audit(im, f"heroes_field{tier}", N, N, 3, 12, 45)
        save(im, f"heroes_field{tier}.png")
    im = sheet([[draw(f) for f in (IDLE, INHALE, WAVE)] for _, draw in USERS], N, N)
    audit(im, "users", N, N, 3, len(USERS), 45)
    save(im, "users.png", {name: i for i, (name, _) in enumerate(USERS)})
    for name, (row, plan) in GLITCH.items():
        im = sheet([glitch_mob(row, plan)], N, N)
        audit(im, name, N, N, 5, 1, None, [VOID[3], VOID[4]])
        save(im, f"mob_{name}.png")
    for who in ("warrior", "rogue", "mage", "taoist"):
        im = sheet([lost(who)], FW, FH)
        audit(im, f"lost{who}", FW, FH, 5, 1, GROUND + 2)
        save(im, f"mob_lost{who}.png")


if __name__ == "__main__":
    main()
