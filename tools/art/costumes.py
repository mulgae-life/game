"""승급 의상과 변형 그림.

- heroes_battle2/3/4.png: heroes_battle.png와 같은 규격. 1차·2차 승급 옷과 결말 뒤의 설빔
- heroes_field2/3/4.png: heroes_field.png와 같은 규격. 같은 옷의 지도용 그림
- mob_lost*.png: 이름이 지워진 사람, 64x64 다섯 프레임
"""
from __future__ import annotations

import math
from collections.abc import Callable, Sequence

from PIL import Image

import heroes_battle as hb
import heroes_field as hf
from heroes_battle import (Body, Pose, Pt, add, boot, clip_line, digits, drape, hand, joint, lames, leg,
                           lie_boot, lie_shade, polar, scales, sleeve, stamp, tube)
from heroes_field import small
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

FW = FH = 64
GROUND = hb.GROUND
WHITE = "#ffffff"

HAIR, STEEL, LACQ = PAL["hair"], PAL["steel"], PAL["lacquer"]
BRASS, RED, BLUE, TEAL = PAL["brass"], PAL["red"], PAL["blue"], PAL["teal"]
IVORY, PURPLE, FIRE, DIRT = PAL["ivory"], PAL["purple"], PAL["fire"], PAL["dirt"]
NIGHT, VOID, FOXFIRE = PAL["night"], PAL["void"], PAL["foxfire"]
LEAF, PAPER = PAL["leaf"], PAL["paper"]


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


# ---------------------------------------------------------------- 설빔의 색동

# 줄마다 (그늘, 바탕, 볕). 빨강, 노랑, 청록, 파랑, 상아가 번갈아 나온다
SAEKDONG = [(RED[1], RED[2], RED[3]), (BRASS[2], BRASS[3], BRASS[3]), (TEAL[0], TEAL[1], TEAL[2]), (BLUE[1], BLUE[2], BLUE[3]), (IVORY[2], IVORY[3], WHITE)]


def dye(cv: Cv, ramp: Sequence[str], at: Callable[[int, int], int | None]) -> Cv:
    """칠한 천을 명암은 두고 색동으로 물들인다. at은 그 자리의 줄 번호, None이면 그대로 둔다"""
    p, ink = cv.im.load(), rgba(INK)
    level = {rgba(c): min(i * 3 // len(ramp), 2) for i, c in enumerate(ramp)}
    for y in range(cv.h):
        for x in range(cv.w):
            k = at(x, y) if p[x, y][3] and p[x, y] != ink else None
            if k is not None:
                p[x, y] = rgba(SAEKDONG[k % len(SAEKDONG)][level.get(p[x, y], 1)])
    return cv


def saek(path: Sequence[Pt], w: float, step: float = 3.0, tip: float | None = None, phase: int = 0, end: bool = True) -> Cv:
    """색동 띠. 줄은 흐르는 방향과 직각이다. end면 비틀리며 흐르고, 끝이 금빛 제비꼬리로 갈라진다. 이때는 노랑이 금단에 붙지 않게 줄을 끝에서부터 센다"""
    m = len(path) - 1
    wide = [(w + ((w if tip is None else tip) - w) * i / m) * (0.68 + 0.32 * abs(math.cos(math.pi * (1.3 * i / m + 0.1))) if end else 1) for i in range(m + 1)]
    far = [0.0]
    for a, b in zip(path, path[1:]):
        far.append(far[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))

    def at(x: int, y: int) -> int | None:
        i = min(range(m + 1), key=lambda j: (path[j][0] - x) ** 2 + (path[j][1] - y) ** 2)
        if not end:
            return int(far[i] / step) + phase
        return None if far[i] > far[-1] - 1.2 else phase - int((far[-1] - 1.2 - far[i]) / step)

    cv = tube(path, wide, BRASS[1:])
    if end:
        d = math.degrees(math.atan2(path[-1][1] - path[-3][1], path[-1][0] - path[-3][0]))
        for s in (-36, 36):
            tube([path[-1], polar(path[-1], d + s, w * 1.3)], [w * 0.55, 0.5], BRASS[1:], into=cv)
    return dye(cv, BRASS[1:], at)


def cuff(cv: Cv, e: Pt, h: Pt, ramp: Sequence[str], depth: float, step: float = 2.0) -> Cv:
    """소맷부리에 색동을 댄다. 줄은 팔과 직각이고 손목에서 depth만큼 올라온다"""
    ln = math.hypot(h[0] - e[0], h[1] - e[1]) or 0.01
    ux, uy = (h[0] - e[0]) / ln, (h[1] - e[1]) / ln

    def at(x: int, y: int) -> int | None:
        t = (x - h[0]) * ux + (y - h[1]) * uy + depth
        return int(t / step) if t >= 0 else None

    return dye(cv, ramp, at)


def fur(path: Sequence[Pt], w: float) -> Cv:
    """가장자리가 들쭉날쭉한 흰 털"""
    pts = smooth(path, 4)
    return tube(pts, [w + (0.5 if i % 3 == 0 else -0.3) for i in range(len(pts))], [IVORY[1], IVORY[2], IVORY[3], WHITE],
                tex=lambda t, s, n: n - 1 if (round(t) * 2 + round(s)) % 5 == 0 else n)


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
    "....R....",
    "....Z....",
    "Z..ZRZ..Z",
    "Zz.zRz.zZ",
    "zzzzzzzzy",
    "zRzzRzzRy",
    "yyyzzyyyx",
]
STAR_PIN = ["..Z..", "..W..", "ZWWWZ", "..W..", "..Z.."]
# 설빔의 투구는 꼭대기가 좁다. 상모가 솟을 자리를 만든다
LOW_HELM = [
    "......................",
    ".........3322.........",
    "........334322........",
    ".......33443222.......",
    ".....333443322221.....",
    "...3334443332222211...",
    "..333444333322222211..",
    "..333443333322222211..",
]
HELM_PLATE = ["...z...", "..zZz..", ".zZRZz.", "zZRWRZy", ".zZRZy.", "..zzy.."]
HOOD_GOLD = ["......Z......", ".....zWz.....", "....zZRZz....", "zZZZzRRRzzzyy", ".....zRz....."]
# 이마 쪽이 높고 뒤로 비스듬히 접힌 유건
YUGEON = [
    "..........443",
    "........44332",
    "......4433321",
    "....443333221",
    "..44333332221",
    ".433333322221",
    "4333332222211",
    "ZZZZzZzzzzzyy",
    "3............",
]
# 나뭇가지처럼 갈라진 세움 장식 셋. 아래에 솔잎빛 띠를 두른다
PINE_CROWN = [
    "......Z......",
    "....Z.Z.Z....",
    "Z...ZzZzz...Z",
    "Zz...ZRz...zZ",
    ".zZ..zZz..zy.",
    "..zZzzZzzzy..",
    "gGGGGGGGgggg.",
    "zZZZZZZzzzzyy",
]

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
    ("warrior", 4): {**digits([BRASS[0], BRASS[0], BRASS[1], BRASS[2], BRASS[3]]), "x": RED[0], "y": RED[1], "z": RED[1], "Z": RED[2]},
    ("rogue", 4): digits([INK, HAIR[0], HAIR[1]]),
    ("mage", 4): digits(HAIR),
    ("taoist", 4): digits(HAIR),
}


def head_im(who: str, tier: int, mood: str, ko: bool = False) -> Cv:
    """장식까지 단 머리. PAD만큼 여백이 있다"""
    rows = hb.head_rows(who, mood)
    if who == "warrior" and tier == 4:
        rows = [*LOW_HELM, *rows[len(LOW_HELM):]]
    lg = {**hb.FACE[who], **HEAD_COLORS[who, tier]}
    cv = Cv(22 + PAD * 2, 21 + PAD * 2).grid(PAD, PAD, rows, lg)

    def deco(x: int, y: int, g: Sequence[str], extra: dict[str, str]) -> None:
        part = Cv(cv.w, cv.h).grid(PAD + x, PAD + y, g, {**M_BRASS, "k": INK, "W": WHITE, **extra})
        a, src = cv.im.load(), part.copy().outline().im.load()
        own = part.im.load()
        for yy in range(cv.h):
            for xx in range(cv.w):
                if src[xx, yy][3] and (own[xx, yy][3] or a[xx, yy][3]):
                    a[xx, yy] = src[xx, yy]

    if tier == 4:
        if who == "warrior":
            deco(2, 9, ["z..Z..z.........z..y"], {})
            deco(8, 4, HELM_PLATE, {"R": RED[2]})
        elif who == "rogue":
            deco(4, 7, HOOD_GOLD, {"R": RED[2]})
        elif who == "mage":
            deco(4, -3, YUGEON, {"4": HAIR[2], "3": HAIR[1], "2": HAIR[0], "1": INK})
        else:
            deco(4, 1, PINE_CROWN, {"R": RED[2], "G": LEAF[3], "g": LEAF[2]})
    elif who == "warrior":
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
            deco(6, -1, CORONET, {"R": FIRE[1]})
        else:
            deco(6, 1, CORONET[2:], {"R": FIRE[1]})
    elif tier == 2:
        deco(9, 6, [".3.", "343", "232", ".1."], {**digits(TEAL), "4": WHITE})
    else:
        deco(4, 8, ["yzZZZZZZzzzzyy"], {})
        deco(8, 4, ["..Z..", ".ZRZ.", "zZRZy", ".zzy."], {"R": RED[2]})
    return cv


def head(b: Body, who: str, tier: int, p: Pose) -> None:
    nx, ny = p["neck"]
    lay = Cv(FW, FH)
    lay.paste(head_im(who, tier, p["mood"]), round(nx - 10) - PAD, round(ny - 20) - PAD)
    b.put(hb.eared(who, p["mood"], lay, *hb.ear_roots(p)))


def lie_head(who: str, tier: int, x: int, y: int) -> Cv:
    im = head_im(who, tier, "out", ko=True).im.transpose(Image.Transpose.ROTATE_90)
    lay = Cv(FW, FH)
    lay.paste(im, x - PAD, y - PAD)
    c = HEAD_COLORS[who, tier]
    ramp = hb.LIE_RAMP["mage"] if who == "mage" else [c["1"], c["2"], c["3"]] if who == "warrior" else [c["0"], c["1"], c["2"]]
    return hb.eared(who, "out", lie_shade(lay, ramp, (x + 6, y + 11), 11), *hb.lie_ears(x, y))


# ---------------------------------------------------------------- 전사: 선봉장, 대장군

WAR_WEAR = {
    2: dict(coat=STEEL[1:], skirt=[STEEL[1], STEEL[2], STEEL[3], STEEL[3]], far=STEEL[0:3], arm=STEEL[1:4], sleeve=BLUE[0:3], pants=[NIGHT[0], NIGHT[1], NIGHT[2]], belt=BLUE[1:4], buckle=BRASS[1:],
            edge=STEEL[0], trim=BLUE[2], plume=BLUE[1:4], stud=BRASS[2]),
    3: dict(coat=BRASS, skirt=BRASS, far=BRASS[0:3], arm=BRASS[1:], sleeve=RED[0:3], pants=[RED[0], RED[0], RED[1]], belt=RED[0:3], buckle=[BRASS[1], BRASS[3], FIRE[4]],
            edge=BRASS[0], trim=RED[1], plume=[FIRE[1], FIRE[2], FIRE[3]], stud=FIRE[4]),
    4: dict(coat=[RED[0], RED[1], RED[2], RED[2]], skirt=[RED[0], RED[1], RED[2], RED[2]], far=BRASS[0:3], arm=BRASS[1:], sleeve=RED[0:3], pants=[BLUE[0], BLUE[0], BLUE[1]],
            buckle=[BRASS[1], BRASS[3], FIRE[4]], edge=INK, trim=BRASS[2], plume=RED[1:4], stud=BRASS[3]),
}
# 자세마다 허리의 색동 띠가 흐르는 방향(시작, 끝)과 길이
LONG_SASH = [(170, 100, 22), (176, 108, 22), (166, 112, 21), (165, 196, 22), (165, 205, 18), (165, 100, 18), (0, 0, 0), (170, 104, 22)]
# 자세마다 솟은 상모에서 뒤로 넘어가는 말총의 끝자락. 목 기준
SANGMO: list[list[Pt] | None] = [
    [(-6, -25), (-11, -22), (-13, -15)],
    [(-6, -25), (-12, -21), (-14, -13)],
    [(-5, -26), (-10, -24), (-12, -18)],
    [(-7, -26), (-14, -25), (-21, -21)],
    [(-6, -27), (-12, -27), (-18, -24)],
    [(5, -26), (10, -23), (12, -16)],
    None,
    [(-6, -25), (-11, -22), (-13, -15)],
]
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


PAULDRON4 = [
    "...zZZZz...",
    ".zZZWZzzzy.",
    "zZZZRRzzzyy",
    "zZZRWWRzzyy",
    "zZzzRRzzyyx",
    "xxxxxxxxxxx",
    "ZZzzRzzRzyy",
    "zzzzRzzRyyx",
    "xxxxxxxxxx.",
    ".wWwWwWwvw.",
    ".w.wv.w.v..",
]


def pauldron(p: Pt, tier: int) -> Cv:
    if tier == 4:
        return stamp(PAULDRON4, {**M_BRASS, "W": FIRE[4], "R": RED[2], "w": IVORY[3], "v": IVORY[2]}, p[0] - 5, p[1] - 5)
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
    low = P[1] + (10 if tier < 4 else 11)
    cv = drape([(P[1] - 1, P[0] - 7, P[0] + 7), (low, P[0] + h0 * 1.25, P[0] + h1 * 1.12)], st["skirt"],
               tex=scales if tier == 3 else None, folds=[] if tier == 3 else [(0.28, 0.3)], curve=1)
    if tier != 3:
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
    elif tier == 2:
        d0, d1, ln = SASH[i]
        b.put(band(stream(add(P, (-6, 0)), d0, d1, ln, 18), 1.7, BLUE[0:3], 1.6, BLUE[1:4]), BLUE[0])
    b.put(hb.tail("warrior", add(P, (-6, 1)), i))
    if tier == 4:
        d0, d1, ln = LONG_SASH[i]
        for turn, k, w, phase in ((-20, 0.86, 2.5, 3), (4, 1.0, 3.3, 0)) if i not in (3, 4) else ((22, 0.86, 2.5, 3), (-6, 1.0, 3.3, 0)):
            b.put(saek(stream(add(P, (-6, -1)), d0 + turn * 0.4, d1 + turn, ln * k, 14), w, phase=phase))
    sf = add(N, (7, 6))
    e, h = joint(sf, p["far"], 8, 8, p.get("fbend", 1))
    b.put(tube([sf, e, h], [3.4, 3.2, 2.6], [st["sleeve"][0], st["sleeve"][0], st["sleeve"][1]]))
    b.put(tube([polar(h, math.degrees(math.atan2(e[1] - h[1], e[0] - h[0])), 4), h], [2.9, 2.6], st["far"], tex=lames))
    b.put(hand("warrior", h, 2.5))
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
    if tier != 3:
        studs(t, N, st["stud"])
        clip_line(t, [add(N, (4, 0)), add(P, (3, -2))], st["trim"], 2)
    b.put(t)
    if tier == 3:  # 호심경
        c = add(N, (3, 6))
        b.put(tube([c], [3.4], [BRASS[1], BRASS[3], FIRE[4]]), RED[0])
        b.put(tube([c], [1.4], [RED[1], RED[2], RED[3]]), BRASS[1])
    if tier == 4:
        b.put(fur([add(N, (-9, 3)), add(N, (0, 5)), add(N, (9, 3))], 2.7))
        kx = 4 * (LONG_SASH[i][1] - 92) / -90
        b.put(saek(smooth([add(P, (3, 0)), add(P, (4 + kx * 0.4, 6)), add(P, (4 + kx, 13))], 5), 2.0, 2.6, phase=3))
        b.put(saek([add(P, (-7 + k, -1)) for k in range(15)], 1.8, end=False))
    else:
        b.put(tube([add(P, (-7, -1)), add(P, (7, -1))], [1.6, 1.6], st["belt"]), st["edge"])
    b.put(tube([add(P, (3, -1))], [2.4], st["buckle"]), st["edge"])
    plume = [(N[0] + x, max(N[1] + y, 4.0)) for x, y in [(0, -20 - (3 if tier == 2 else 1)), *[(x, y - (3 if tier == 2 else 0)) for x, y in p["plume"]]]]
    if tier == 2:
        b.put(tube(plume, [1.4, 2.8, 2.8, 1.0], st["plume"]))
    elif tier == 4:
        def strand(_t: float, s: float, n: int) -> int:
            return n - 1 if round(s) % 3 == 1 else n

        lean = -1 if SANGMO[i][0][0] > 0 else 1
        top = (N[0] - lean, max(N[1] - 24.5, 4.2))
        path = smooth([top, *[(N[0] + x, max(N[1] + y, 4.2)) for x, y in SANGMO[i]]], 5)
        m = len(path) - 1
        b.put(tube(path, [2.9 - 1.9 * (k / m) ** 2 for k in range(m + 1)], st["plume"], tex=strand))
        front = [top, add(top, (4 * lean, 0.6)), add(top, (6.5 * lean, 4))]
        b.put(tube(smooth(front, 4), [2.4 - 1.5 * k / 8 for k in range(9)], st["plume"], tex=strand), RED[0])
        b.put(tube([add(N, (0, -18)), top], [2.0, 3.1], st["plume"], tex=strand), RED[0])
        b.put(tube([add(N, (0, -18.5))], [1.9], BRASS[1:]))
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
    b.put(hand("warrior", h, 2.6))
    return b.done()


def ko_warrior(tier: int) -> Cv:
    st = WAR_WEAR[tier]
    b = Body()
    if tier == 3:
        b.put(cloth([(22, 50), (30, 56), (46, 57)], [(22, 60), (34, 61), (50, 61)], RED[0:3], waves=2, trim=BRASS[2]))
    else:
        if tier == 4:
            b.put(tube(smooth([(9, 50), (4.5, 53), (4, 58)], 4), [2.4] * 6 + [1.8, 1.4, 1.0], st["plume"]))
        b.put(tube([(9, 47), (4, 44), (2, 47)] if tier == 2 else [(9, 49), (4.5, 46), (3.5, 41)], [1.4, 2.4, 1.0], st["plume"]))
    b.put(tube([(38, 52), (45, 48), (52, 54)], [4.4, 4.0, 3.2], [st["pants"][0], st["pants"][0], st["pants"][1]]))
    b.put(lie_boot(53, 45, hb.DARK_SHOE))
    b.put(tube([(38, 55), (46, 55), (53, 56)], [4.0, 3.8, 3.0], st["pants"]))
    b.put(lie_boot(55, 49, hb.SHOE))
    t = tube([(24, 52), (36, 53), (46, 54)], [7.0, 6.4, 6.0], st["coat"], flat=True, tex=scales if tier == 3 else None)
    if tier != 3:
        studs(t, (24, 52), st["stud"])
    b.put(t)
    b.put(tube([(47, 49), (47, 59)], [1.0, 1.0], [st["trim"]] * 3), None)
    if tier == 4:
        b.put(saek([(35, 47 + k) for k in range(13)], 1.7, end=False))
        b.put(saek(smooth([(36, 50), (41, 52), (47, 58), (56, 58)], 5), 2.0))
        b.put(fur([(24, 48), (24, 58)], 2.6))
    else:
        b.put(tube([(35, 47), (35, 59)], [1.4, 1.4], st["belt"]), st["edge"])
    b.put(lie_head("warrior", tier, 4, 38))
    b.put(tube([(26, 53), (32, 57), (39, 57)], [3.4, 3.0, 2.4], st["sleeve"]))
    b.put(tube([(35, 57), (39, 57)], [2.8, 2.6], st["arm"], flat=True, tex=lames), st["edge"])
    b.put(pauldron((27, 53), tier))
    b.put(hand("warrior", (41, 57), 2.3))
    return b.done()


# ---------------------------------------------------------------- 도적: 의적, 무영객

ROG_WEAR = {
    2: dict(jacket=NIGHT[1:4], far=[NIGHT[0], NIGHT[1]], leg=[NIGHT[0], NIGHT[1], NIGHT[2]], scarf=[BLUE[1], BLUE[2], BLUE[3]], scarf2=BLUE[0:3],
            wrap=STEEL[1:4], wrap_far=STEEL[0:3], cuff=STEEL[2:], seam=STEEL[2], belt=STEEL[1:4]),
    3: dict(jacket=[INK, VOID[1], PURPLE[0], PURPLE[1]], far=[VOID[1], PURPLE[0]], leg=[VOID[1], PURPLE[0], PURPLE[1]], scarf=PURPLE[1:4], scarf2=PURPLE[0:3],
            wrap=[PURPLE[0], PURPLE[1], PURPLE[2]], wrap_far=[VOID[1], PURPLE[0], PURPLE[1]], cuff=PURPLE[1:4], seam=PURPLE[2], belt=PURPLE[1:4]),
    4: dict(jacket=NIGHT[0:4], far=[NIGHT[0], NIGHT[1]], leg=[INK, HAIR[0], HAIR[1]], wrap=IVORY[1:], wrap_far=IVORY[0:3], cuff=BRASS[1:], seam=BRASS[2], belt=RED[0:3]),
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
    """2단은 휜 은 비수, 3단은 푸르게 빛나는 칼날, 설빔은 금빛 자루"""
    grip, knob, guard = {2: (NIGHT[1:4], STEEL[2:], STEEL[1:4]), 3: (PURPLE[1:4], PURPLE[2:5], PURPLE[2:5]), 4: (BRASS[0:3], [RED[1], RED[2], RED[3]], BRASS[1:])}[tier]
    cv = tube([polar(p, deg + 180, 3.4), p], [1.0, 1.0] if tier < 4 else [1.3, 1.3], grip)
    tube([polar(p, deg + 180, 4)], [1.3], knob, into=cv)
    g = polar(p, deg, 3)
    lit = 1 if math.cos(math.radians(deg + 90)) * hb.LIGHT[0] + math.sin(math.radians(deg + 90)) * hb.LIGHT[1] > 0 else -1
    ramp = GLOW_BLADE if tier == 3 else [STEEL[2], STEEL[4], WHITE]
    bend = {2: -4, 3: 0, 4: 3}[tier]
    a, m = polar(g, deg, 1), polar(g, deg, ln * 0.5)
    tube([a, m, polar(m, deg + bend * 3, ln * 0.45)], [1.6, 2.0, 0.4], ramp,
         tex=lambda _t, s, _n: 2 if s * lit > 0.5 else 1 if s * lit > -0.7 else 0, into=cv)
    tube([polar(g, deg - 90, 2.4), polar(g, deg + 90, 2.4)], [0.9, 0.9] if tier < 4 else [1.2, 1.2], guard, into=cv)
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
    if tier == 4:  # 두루마기 뒷자락
        back, front = CAPE[i]
        b.put(cloth([add(P, (x * 0.62, y * 0.52 - 3)) for x, y in back], [add(P, (x * 0.62, y * 0.52 - 3)) for x, y in front], NIGHT[0:3], waves=1.4, trim=BRASS[2], phase=i * 0.2))
    b.put(hb.tail("rogue", add(P, (-5, 1)), i))
    room = 1.12 if tier >= 3 and i != 3 else 1.0
    if tier == 4:
        b.put(saek(scarf_tail(p, 0.86, 10), 2.3, phase=3))
        b.put(saek(scarf_tail(p, {0: 1.0, 2: 1.0, 3: 0.94, 5: 1.0}.get(i, room), -1), 3.0, tip=2.5))
    else:
        b.put(band(scarf_tail(p, 0.86, 9), 2.0, st["scarf2"], 1.4))
        b.put(band(scarf_tail(p, room, -1), 2.7, st["scarf"], 1.0))
    sf = add(N, (5, 5))
    e, h = joint(sf, p["far"], 8, 8, p.get("fbend", 1))
    b.put(tube([sf, e, h], [2.7, 2.5, 2.2], st["far"]))
    ln = p.get("ln", 13) + (0 if i in (2, 3) else 1.5)
    b.put(dagger(h, p["fdeg"], ln, tier))
    b.put(hand("rogue", h, 2.1))
    for side, foot, kind in (("f", p["ffoot"], p.get("fkind", "flat")), ("n", p["nfoot"], p.get("nkind", "flat"))):
        hip = (P[0] + (3 if side == "f" else -2), P[1] + 1)
        k, a = leg(hip, foot, GROUND - 5, p.get("fcrouch", 1.2) if side == "f" else p.get("crouch", 1.2))
        b.put(tube([hip, k], [3.9, 3.2], st["leg"] if side == "n" else [st["leg"][0], st["leg"][0], st["leg"][1]]))
        b.put(tube([k, a], [2.9, 2.4], st["wrap"] if side == "n" else st["wrap_far"], tex=lambda t, s, n: n - 1 if int(t + s * 0.5) % 3 == 0 else n))
        b.put(boot(foot, hb.DARK_SHOE, kind))
    # 옆이 트인 짧은 자락
    for x0, x1, y1 in ((-8, -1, 8), (0, 8, 7)) if tier < 4 else ((-10, -1, 10), (0, 10, 9)):
        tail = drape([(P[1] - 2, P[0] + x0 * 0.7, P[0] + x1), (P[1] + y1, P[0] + x0, P[0] + x1 * 0.8)], st["jacket"], folds=[(0.6, 0.0)], curve=1)
        b.put(hem_line(tail, st["seam"], 1 if tier < 4 else 2))
    t = tube([add(N, (0, 1)), P], [6.6, 5.4], st["jacket"], flat=True)
    clip_line(t, [add(N, (5, 1)), add(P, (-1, -2))], st["seam"], 1 if tier < 4 else 2)
    b.put(t)
    b.put(tube([add(P, (-5, -1)), add(P, (5, -1))], [1.4, 1.4], st["belt"]), INK)
    head(b, "rogue", tier, p)
    if tier == 4:
        b.put(saek(smooth([add(N, (-6, 0)), add(N, (1, 2)), add(N, (7, 0))], 6), 2.9, 3.0, end=False))
    else:
        b.put(tube([add(N, (-5, 0)), add(N, (1, 2)), add(N, (6, 0))], [2.5, 3.1, 2.2], st["scarf"]))
    sn = add(N, (-5, 6))
    e, h = joint(sn, p["near"], 8.5, 8.5, p.get("nbend", 1))
    b.put(tube([sn, e, h], [3.3, 2.9, 2.4], st["jacket"]))
    if tier == 2:  # 은빛 견갑
        b.put(stamp(PAULDRON_R, {**digits(STEEL), "A": BLUE[0], "B": BLUE[1], "C": BLUE[2]}, sn[0] - 5, sn[1] - 5))
    b.put(tube([polar(h, math.degrees(math.atan2(e[1] - h[1], e[0] - h[0])), 3)], [2.5], st["cuff"]))
    b.put(dagger(h, p["ndeg"], ln, tier))
    b.put(hand("rogue", h, 2.2))
    cv = b.done()
    return swap_edge(cv, GLOW_BLADE[:2], FOXFIRE[1]) if tier == 3 else cv


def ko_rogue(tier: int) -> Cv:
    st = ROG_WEAR[tier]
    b = Body()
    if tier == 4:
        b.put(cloth([(30, 52), (38, 55), (46, 56)], [(30, 60), (38, 61), (48, 61)], NIGHT[0:3], waves=1.4, trim=BRASS[2]))
    else:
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
    if tier == 4:  # 목도리 끝이 가슴 위로 떨어져 있다
        b.put(saek(smooth([(25, 51), (31, 47.5), (37, 49), (42, 54)], 6), 2.5, phase=2))
    b.put(lie_head("rogue", tier, 4, 38))
    b.put(saek([(24, 49 + k) for k in range(10)], 2.6, 3.0, end=False) if tier == 4 else tube([(24, 50), (24, 57)], [2.4, 2.4], st["scarf"]))
    b.put(tube([(27, 55), (32, 57), (38, 57)], [2.8, 2.5, 2.2], st["jacket"]))
    if tier == 4:
        b.put(tube([(36, 57)], [2.4], st["cuff"]))
    b.put(dagger((40, 57), 0, 14, tier))
    b.put(hand("rogue", (40, 57), 2.0))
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
    ("mage", 4): dict(ramp=[PAPER[2], PAPER[3], IVORY[3], IVORY[3]], far=[PAPER[1], PAPER[2], PAPER[2], PAPER[3]], edge=HAIR[1], collar=HAIR[0],
                      sash=RED[0:3], hem=BRASS[2], ribbon=RED[0:3], cuff=8),
    ("taoist", 4): dict(ramp=[STEEL[3], STEEL[4], WHITE, WHITE], far=[STEEL[2], STEEL[3], STEEL[3], STEEL[4]], edge=LEAF[0], collar=LEAF[2],
                        sash=LEAF[2:5], hem=BRASS[2], ribbon=LEAF[2:5], cuff=10),
}
STAR = ([".s.", "sWs", ".s."], {"s": BRASS[2], "W": BRASS[3]})
SPECK = (["s"], {"s": BLUE[4]})
THREAD = (["z.z", ".Z.", "z.z"], M_BRASS)
CLOUD = ([".bbb..", "bccbb.", "bcbccb", ".bbbbb"], {"b": BLUE[4], "c": STEEL[4]})
# 먹물이 튄 자국 다섯 가지. 모양과 빛깔이 저마다 다르다
SPLASH = [
    ([".ss..", "sssS.", ".ss.s"], {"s": RED[2], "S": RED[1]}),
    (["s....", ".ss..", ".sSs."], {"s": BLUE[2], "S": BLUE[1]}),
    ([".s.s.", "sss..", ".s..."], {"s": BRASS[2], "S": BRASS[1]}),
    ([".ss.s", ".sS..", "s...."], {"s": TEAL[1], "S": TEAL[0]}),
    (["..s..", ".sss.", "s.s.."], {"s": HAIR[0], "S": HAIR[0]}),
]


def pattern(cv: Cv, who: str, tier: int, o: Pt, seed: int = 0) -> Cv:
    """도포 무늬. o를 기준으로 엇갈려 놓는다"""
    put = []
    if tier == 4 and who == "taoist":
        return cv
    for r in range(-3, 7):
        for c in range(-4, 5):
            if tier == 4:
                mark, gap = SPLASH[(r * 2 + c + seed) % len(SPLASH)], (7, 5)
            elif who == "mage" and tier == 2:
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


def brush(top: Pt, butt: Pt) -> Cv:
    """화공의 큰 붓. 붓끝에 빛나는 먹이 맺힌다"""
    d = math.degrees(math.atan2(top[1] - butt[1], top[0] - butt[0]))
    ln = math.hypot(top[0] - butt[0], top[1] - butt[1])
    cv = tube([polar(top, d + 180, 5), butt], [1.4, 1.4], [LACQ[0], LACQ[1], LACQ[3]])
    for k in (0.5, 0.94):
        tube([polar(top, d + 180, ln * k)], [1.8], BRASS[1:], into=cv)
    neck = polar(top, d + 180, 6)
    pts = [polar(neck, d, k) for k in (0, 3, 6, 9)]

    def hairs(_t: float, s: float, n: int) -> int:
        return n - 1 if round(s) % 2 == 0 else n

    tube(pts, [2.2, 3.5, 3.2, 1.6], [IVORY[1], IVORY[2], IVORY[3], WHITE], tex=hairs, into=cv)
    tube([polar(neck, d, 5.8), polar(neck, d, 10)], [3.3, 1.5], [INK, HAIR[0], NIGHT[2]], flat=True, into=cv)
    tube([polar(neck, d, 9.8), polar(neck, d, 11.6)], [1.8, 0.7], FOXFIRE[1:], into=cv)
    tube([polar(neck, d + 180, 2), neck], [2.2, 2.4], BRASS[1:], flat=True, into=cv)
    return cv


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


# 허공에 뜬 먹물 방울
BLOB = [[".22..", "23432", "23332", ".2221", "...1."], [".22.", "2432", "2321", ".1.."], [".2.", "242", ".2."]]
INK_DROPS = [[RED[0], RED[1], RED[2], RED[3], WHITE], [BLUE[0], BLUE[2], BLUE[3], BLUE[4], WHITE], [BRASS[0], BRASS[1], BRASS[2], BRASS[3], WHITE]]


def embers(cv: Cv, top: Pt, butt: Pt, i: int, shapes: Sequence[Sequence[str]] = EMBER, tints: Sequence[Sequence[str]] = (FIRE, FIRE, FIRE)) -> Cv:
    """지팡이 머리 둘레를 떠도는 불씨 구슬. 붓 둘레에는 세 빛깔 먹물 방울이 떠돈다"""
    d = math.degrees(math.atan2(top[1] - butt[1], top[0] - butt[0]))
    ox, oy = polar(top, d, 2)
    lay = Cv(FW, FH)
    for (dx, dy), rows, tint in zip(EMBER_AT[i], shapes, tints):
        lay.paste(Cv(FW, FH).grid(round(ox + dx) - 2, round(oy + dy) - 3, rows, digits(tint)).outline(tint[0]), 0, 0)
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


def sprig(root: Pt, tufts: Sequence[tuple[Pt, float]], size: int = FW) -> Cv:
    """솔가지. 가지 끝마다 바늘잎이 부채처럼 뭉친다. tufts는 (뿌리에서 떨어진 자리, 반지름)"""
    cv = Cv(size, size)
    for (dx, dy), _ in tufts:
        cv.line([(round(root[0]), round(root[1])), (round(root[0] + dx), round(root[1] + dy))], LEAF[1])
    for (dx, dy), r in tufts:
        c = add(root, (dx, dy))
        for y in range(size):
            for x in range(size):
                a, d = math.degrees(math.atan2(y - c[1], x - c[0])), math.hypot(x - c[0], y - c[1])
                # 바늘 끝은 한 칸씩 걸러 짧아 톱니 모양이 된다
                k = round(a / 24)
                if d <= r - (k % 2) * 1.8 and y <= c[1] + r * 0.7:
                    lit = (math.cos(math.radians(a)) * hb.LIGHT[0] + math.sin(math.radians(a)) * hb.LIGHT[1]) * d / r
                    cv.px(x, y, LEAF[1] if d < 1 else LEAF[min(max(2 + (lit > -0.1) + (lit > 0.45) - (k % 2), 1), 4)])
    return cv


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
    if tier == 4:  # 뒤로 끌리는 도포 자락
        back, front = CAPE[i]
        train = cloth([add(N, (x * 0.86, y)) for x, y in back], [add(N, q) for q in front], st["far"][1:], waves=2, trim=st["hem"], phase=i * 0.1)
        if not mage and i not in (3, 4):  # 자락이 날리는 두 자세에서는 단이 옆으로 서므로 그대로 둔다
            hem_line(hem_line(train, LEAF[2], 4), st["hem"], 2)
        b.put(train, edge)
        if mage:  # 유건의 끈
            for k in (16, 0):
                b.put(band(stream(add(N, (-7, -10)), d0 + k, d1 + k, wl * 0.62), 1.1, HAIR[0:3], 1.4))
        else:
            a0, a1 = (190, 215) if i == 4 else (d0 + 30, d1 + 20)
            b.put(silk(stream(add(N, (-3, 3)), a0, a1, wl + (-2 if i == 4 else 3), 30), 2.5, [LEAF[2], LEAF[3], LEAF[4], LEAF[4]]))
    if not mage and tier < 4:
        if tier == 3:  # 어깨 뒤로 부푼 긴 비단 띠
            a0, a1 = (185, 215) if i == 4 else (d0 + 30, d1 + 25)
            b.put(silk(stream(add(P, (-5, 0)), a0 - 25, a1 - 5, wl - 5, 20), 2.0, BLUE[1:4]), BLUE[1])
            b.put(silk(stream(add(N, (-3, 3)), a0, a1, wl + (0 if i == 4 else 5), 34), 2.6, [BLUE[2], BLUE[3], BLUE[4], STEEL[4]]), BLUE[1])
        else:
            for k, r in ((14, IVORY[0:3]), (0, IVORY[1:])):
                b.put(band(stream(add(N, (-6, -11)), d0 + k, d1 + k * (0.6 if i == 4 else 1.3), wl * (0.8 if i == 4 else 1.0), 16), 1.5, r, 1.9, TEAL[1:]), HAIR[1])
    b.put(hb.tail(who, add(P, (-6, 3)), i, st["ribbon"]))
    tool = (lambda h: brush(p["top"], p["butt"]) if tier == 4 else staff(p["top"], p["butt"], p.get("glow", False), tier)) if mage else (
        lambda h: whisk(h, p["deg"], p["hair"], p.get("spread", 1.6), tier))
    sf = add(N, (5, 6))
    e, h = joint(sf, p["far"], 8, 8, p.get("fbend", 1))
    sl = sleeve(sf, e, h, st["far"], p.get("fdrop", 6), p.get("fsway", -1))
    if tier == 4:
        cuff(sl, e, h, st["far"], st["cuff"])
    b.put(hem_line(sl, st["hem"]), edge)
    if p.get("fsign"):
        b.put(tube([h, add(h, (1, -5))], [1.4, 1.0], hb.PAW[who]))
    b.put(hand(who, h, 2.1))
    b.put(boot(p["ffoot"], hb.DARK_SHOE, p.get("fkind", "slip")))
    b.put(boot(p["nfoot"], hb.DARK_SHOE, p.get("nkind", "slip")))
    hl, hr = p.get("hem", (-11, 11))
    yb = GROUND - 2.5
    skirt = drape([(P[1] - 1, P[0] - 5, P[0] + 5.5), ((P[1] + yb) / 2, P[0] + hl * 0.76, P[0] + hr * 0.76), (yb, P[0] + hl * 1.06, P[0] + hr * 1.06)],
                  ramp, folds=[(0.3, 0.35), (0.55, 0.1), (0.8, 0.3)], curve=1.5)
    if tier == 4 and not mage:  # 솔잎빛 단을 금단 위에 넓게 댄다
        hem_line(skirt, LEAF[2], 4)
    b.put(hem_line(pattern(skirt, who, tier, P), st["hem"], 1 if tier == 2 and mage else 2), edge)
    t = tube([add(N, (0, 1)), P], [7.0, 5.4], ramp, flat=True)
    b.put(pattern(t, who, tier, N, 3) if tier == 4 else t, edge)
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
    if not mage and tier == 4:
        dx, dy = {3: (-2, 2), 5: (-1, 3)}.get(i, (0, 0))
        root = add(N, (-6, -14))
        b.put(sprig(root, [((-10 + dx, 0 + dy), 4.6), ((-7 + dx, -8 + dy), 4.9)]))
        b.put(stamp([".3.", "232", "121", ".1."], digits(DIRT), root[0] - 5 + dx, root[1] - 2 + dy))
    head(b, who, tier, p)
    sn = add(N, (-5, 6))
    e, h = joint(sn, p["near"], 8.5, 8.5, p.get("nbend", 1))
    sl = sleeve(sn, e, h, ramp, p.get("ndrop", 7), p.get("nsway", -1))
    pattern(sl, who, tier, sn, 1)
    if tier == 4:
        cuff(sl, e, h, ramp, st["cuff"])
    b.put(hem_line(sl, st["hem"]), edge)
    b.put(shoulder(who, tier, sn), edge)
    b.put(tool(h))
    b.put(hand(who, h, 2.2))
    cv = b.done()
    if mage and tier == 4:
        return embers(swap_edge(cv, FOXFIRE[2:], FOXFIRE[1]), p["top"], p["butt"], i, BLOB, INK_DROPS)
    return embers(cv, p["top"], p["butt"], i) if mage and tier == 3 else cv


SHOULDER = {
    ("mage", 2): (["..233....", ".233333..", "2333W332.", "233WWW321", "zZzWzWzZz", ".z.z.z.z."], {"2": BLUE[2], "3": BLUE[3], "1": BLUE[1], "W": BRASS[3]}),
    ("mage", 3): (["z.........", "Zz..22....", ".Zz32222..", ".zZ2222211", "..zZZ22111", ".2..zZZzyy", ".2.21.1.1.", ".1.1..1..."], {"3": RED[3], "2": RED[2], "1": RED[1]}),
    ("taoist", 2): (["..3332...", ".333322..", "33332222.", "333222221", "wWwwwwwvv", ".........",], {"3": TEAL[1], "2": TEAL[0], "1": TEAL[0], "w": IVORY[2], "W": IVORY[3], "v": IVORY[1]}),
    ("taoist", 3): (["..www....", ".wwwwww..", "wwwwwwwi.", "bwwbwwbib", "zbbzbbzby", ".z..z..y."], {"w": WHITE, "i": IVORY[2], "b": BLUE[4]}),
    ("mage", 4): (["...ww.....", ".wwwwww...", "wwwwwwwi..", "wwwwwwwii.", "zZZzZZzzy.", ".z.z.z.z.."], {"w": IVORY[3], "i": PAPER[2]}),
    ("taoist", 4): (["...434....", ".4343432..", "434343232.", "3432323221", "3Z32z32z21", ".3.2.2.1.."], digits(LEAF)),
}


def shoulder(who: str, tier: int, sn: Pt) -> Cv:
    rows, lg = SHOULDER[who, tier]
    return stamp(rows, {**M_BRASS, **lg}, sn[0] - 5, sn[1] - 5)


def ko_robe(who: str, tier: int) -> Cv:
    st = ROBE_WEAR[who, tier]
    b = Body()
    mage = who == "mage"
    ramp, edge = st["ramp"], st["edge"]
    if not mage:
        b.put(tube([(20, 57), (10, 58), (3, 57)], [1.6, 1.6, 1.3], st["ribbon"]))
        if tier == 4:
            b.put(sprig((9, 44), [((4, -8), 4.8)]))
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
    sl = sleeve((27, 54), (32, 56), (40, 57), ramp, 0, 0)
    b.put(cuff(sl, (32, 56), (40, 57), ramp, st["cuff"]) if tier == 4 else sl, edge)
    if mage and tier == 4:
        b.put(brush((54, 56), (24, 58)))
    elif mage:
        b.put(staff((55, 55), (24, 58), False, tier))
    else:
        b.put(whisk((43, 57), 0, [(55, 57), (61, 58)], 1.0, tier))
    b.put(hand(who, (43, 57), 2.0))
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

# heroes_field가 stack에 넘기는 층의 순서. fur는 동물의 꼬리, tail은 목도리 끝이다
ROLES: dict[str, str] = {
    "warrior_down": "fur hilt leg leg arm arm skirt torso belt pad pad tuft head",
    "warrior_up": "leg leg arm arm skirt torso belt pad pad blade hilt fur tuft head",
    "warrior_right": "fur leg leg skirt torso belt blade arm pad tuft head",
    "rogue_down": "fur tail leg leg dagger dagger torso arm arm knot head scarf",
    "rogue_up": "leg leg dagger dagger arm arm torso fur head scarf tail knot",
    "rogue_right": "fur tail leg leg torso dagger arm knot head scarf",
    "mage_down": "fur shoe shoe body sleeve sleeve staff hand head",
    "mage_up": "staff shoe shoe body sleeve sleeve fur head",
    "mage_right": "fur shoe shoe body sleeve staff hand head",
    "taoist_down": "shoe shoe body sleeve sleeve whisk hand head",
    "taoist_up": "shoe shoe whisk body sleeve sleeve fur head",
    "taoist_right": "fur shoe shoe body sleeve whisk hand head",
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


def ramp_map(a: Sequence[str], b: Sequence[str]) -> dict[str, str]:
    return dict(zip(a, b))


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


def long_skirt(cv: Cv, d: int, wool: Sequence[str] = STEEL[1:4], edge: Sequence[str] = BLUE[1:3], y: int = 37) -> Cv:
    """두정갑 자락을 무릎까지 늘인다. 앞은 트여 있다. y는 원래 자락이 끝나는 높이"""
    out = Cv(N, N)
    d += y - 37
    out.im.paste(cv.im.crop((0, 0, N, 37 + d)), (0, 0))
    box = out.im.getbbox()
    a, b = box[0] + 1, box[2] - 1
    m = (a + b) // 2
    for x0, x1 in ((a, m), (m + 1, b)):
        out.rect(x0, 37 + d, x1 - x0, 2, wool[1]).rect(x0, 39 + d, x1 - x0, 1, edge[1])
    out.rect(a, 37 + d, 2, 2, wool[2]).rect(b - 3, 37 + d, 3, 2, wool[0]).rect(m + 1, 39 + d, b - m - 1, 1, edge[0])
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
                cv = cv.recolor(plate)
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
                out.append(("plate", piece(["34444332", "23333221"], x + 2, 14 + d, digits(STEEL))))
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
    keep = {rgba(INK), *(rgba(c) for c in BRASS), *(rgba(c) for c in HAIR)}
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
            elif role == "fur" and tier == 3:  # 꼬리의 댕기
                cv = cv.recolor(ramp_map(RED, [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]))
            elif role == "head" and not mage and tier == 3:  # 상투관이 금관이 된다
                cv = cv.recolor(ramp_map(HAIR, BRASS))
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
            if view != "up":
                out.append(("pin", piece(STAR_PIN, 19 if view == "down" else 21, 8 + d, {**M_BRASS, "W": WHITE}, None)))
            a, b = {"down": ([(18, 25), (13, 30), (11 + k, 36)], [(30, 25), (35, 30), (37 + k, 36)]),
                    "up": ([(18, 25), (15, 30), (13 + k, 36)], [(30, 25), (33, 30), (35 + k, 36)]),
                    "right": ([(17, 26), (13 - k, 31), (10 - k, 36)], [(25, 26), (24, 31), (22, 36)])}[view]
            cape = cloth([(x, y + d) for x, y in a], [(x, y + d) for x, y in b], NIGHT[1:4], waves=2, trim=BRASS[2], size=N).outline()
            out.insert([r for r, _ in out].index("epaulet") + 2 if view == "up" else 0, ("cape", cape))
        elif mage:
            # 두 귀 사이에 들어가는 크기다. 옆에서는 폭이 더 좁다
            rows = ["..R..", "Z.R.Z", "ZzRzZ", "yzzzy"] if view == "right" else ["...R...", "Z.ZRZ.Z", "ZzRzRzZ", "yzzzzzy"]
            out.append(("crown", piece(rows, 21, 5 + d, {**M_BRASS, "R": FIRE[1]})))
            a, b = ([(17, 25), (13, 33), (11 + k, 42)], [(31, 25), (35, 33), (37 + k, 42)]) if view != "right" else ([(17, 26), (13 - k, 34), (9 - k, 42)], [(25, 26), (24, 34), (22, 42)])
            train = cloth([(x, y + (d if y < 42 else 0)) for x, y in a], [(x, y + (d if y < 42 else 0)) for x, y in b], RED[0:3], waves=2, trim=BRASS[2], size=N).outline()
            out.insert(0 if view != "up" else [r for r, _ in out].index("epaulet") + 2, ("train", train))
            sx = {"down": 13, "up": 35, "right": 35 + (1 if f == 1 else 0)}[view]
            orbs = {"down": ((-6, 1), (3, -8), (-5, 11)), "up": ((7, 0), (-1, -8), (6, 11)), "right": ((7, 0), (0, -8), (6, 11))}[view]
            for q, (x, y) in enumerate(orbs):
                yy = max(y + 11 + d + (k if q % 2 else -k), 2)
                out.append(("ember", piece([".2.", "232", "242", ".1."], sx + x - 1, yy, digits(FIRE), FIRE[0])))
        elif tier == 2:
            nape = [r for r, _ in out].index("fur") if view == "up" else 0
            for dx in (0, 3):
                path = {"down": [(31, 15), (35 + dx * 0.6, 18 + dx), (35 + dx + k, 26 + dx * 0.5)], "up": [(22 + dx * 1.3, 20), (20 + dx * 2.6 + k, 26), (18 + dx * 4 + k * 2, 33)],
                        "right": [(18, 14), (12 - dx, 17), (11 - dx - k, 24 + dx * 0.5)]}[view]
                rib = small(band(smooth([(x, y + d) for x, y in path], 5), 1.0, IVORY[1:], 1.3, TEAL[1:]))
                out.insert(nape, ("ribbon", rib))
            if view != "up":
                out.append(("jade", piece([".3.", "343", ".2."], 23 if view == "down" else 26, 11 + d, {**digits(TEAL), "4": WHITE}, None)))
        else:
            fs = {"down": [[(30, 13), (35, 8), (40, 5)], [(30, 15), (36, 12), (42, 12)]], "up": [[(18, 13), (13, 8), (8, 5)], [(18, 15), (12, 12), (6, 12)]],
                  "right": [[(19, 13), (14, 9), (8, 7)], [(19, 15), (13, 14), (7, 15)]]}[view]
            for path in fs:
                pp = smooth([(x, y + d) for x, y in path], 6)
                fe = tube(pp, [0.8 + 0.9 * math.sin(math.pi * min(i / 12 + 0.1, 1)) for i in range(len(pp))], [STEEL[3], WHITE, WHITE])
                tube(pp[-3:], [1.4, 1.2, 0.8], [HAIR[0], HAIR[0], HAIR[1]], into=fe)
                out.insert(0, ("feather", small(fe)))
            if view != "up":
                out.append(("jewel", piece([".Z.", "ZRZ", "zRz"], 23 if view == "down" else 26, 10 + d, {**M_BRASS, "R": RED[2]}, None)))
            out.append(("rim", piece(["zZZZZzzzzzzyy"], 18, 13 + d, M_BRASS, None)))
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


# ---------------------------------------------------------------- 지도용 설빔

SANGMO_F = [
    "...jUUj...",
    "..jUjjjj..",
    ".jUjjijjj.",
    ".UjjijjiI.",
    "jUjijjijiI",
    "ji.jjjiiIi",
    "j...zZ..Ii",
    "...zZzy...",
]
FUR_F = ["vwwwwwwwwwwwv", "wwvwwvwwwvwwv", ".vvwvvwvvwvv."]
HELM_GEM = ["..Z..", ".ZRZ.", "ZRWRz", ".zRz.", "..z.."]
YUGEON_F = ["....43...", "...4433..", "..443332.", ".4433322.", ".4333322.", "443333222", "ZZZzZzzyy"]
YUGEON_S = [".......43", ".....4433", "...443332", "..4433322", ".44333322", "443333222", "ZZZzZzzyy"]
CROWN_F = [".....Z.....", "Z..Z.Z.Z..Z", "Zz.ZzRzZ.zy", ".zZzzZzzzy.", "gGGGGGGgggg", "zZZZZZzzzyy"]
CROWN_S = ["....Z....", "Z.Z.Z.Z.Z", "ZzZzRzZzy", ".zZzZzzy.", "gGGGGgggg", "zZZZZzzyy"]
BLACK = {"4": HAIR[2], "3": HAIR[1], "2": HAIR[0]}
FLECK = [(["ss", ".s"], RED[2]), (["s.", "ss"], BLUE[2]), (["ss", "s."], TEAL[1]), ([".s", "ss"], BRASS[2]), (["s.", ".s"], HAIR[0])]


def small_saek(path: Sequence[Pt], w: float, d: int, phase: int = 0) -> Cv:
    """지도용 색동 띠. d만큼 몸과 함께 내려간다"""
    return small(saek(smooth([(x, y + d) for x, y in path], 5), w, 2.0, phase=phase))


def fleck(cv: Cv, keep: Sequence[str], seed: int) -> Cv:
    """도포에 튄 먹물. 띠와 외곽선에는 묻지 않는다"""
    p = cv.im.load()
    stay = {rgba(c) for c in (INK, *keep)}
    for r in range(4):
        for c in range(5):
            rows, tint = FLECK[(r * 2 + c + seed) % len(FLECK)]
            for j, row in enumerate(rows):
                for i, ch in enumerate(row):
                    x, y = 11 + c * 6 + (r % 2) * 3 + i, 26 + r * 4 + j
                    if ch == "s" and p[x, y][3] and p[x, y] not in stay:
                        p[x, y] = rgba(tint)
    return cv


def gala_warrior(view: str, f: int) -> Edit:
    d = 0 if f == STAND else 1
    k = SWAY[f]
    gold = [BRASS[0], BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
    wool = ramp_map(LACQ, [RED[1], RED[2], RED[2], RED[2], RED[2]])
    plate = {**ramp_map(BRASS, [RED[0], RED[1], RED[1], RED[2]]), **ramp_map(STEEL, gold)}

    def edit(ls: list[tuple[str, Cv]]) -> list[tuple[str, Cv]]:
        out: list[tuple[str, Cv]] = []
        for role, cv in ls:
            if role in ("torso", "skirt"):
                cv = dot_studs(cv.recolor(wool), BRASS[3], 22 + d)
                if role == "skirt":
                    cv = long_skirt(cv, d, RED[1:3] + [RED[2]], BRASS[1:3])
            elif role == "arm":
                cv = cv.recolor({**ramp_map(STEEL, gold), **ramp_map(LACQ, [RED[0], RED[0], RED[0], RED[1], RED[2]])})
            elif role == "belt":
                cv = dye(cv, BRASS, lambda x, _y: (x - 18) // 3)
            elif role == "pad":
                cv = cv.recolor({**plate, **ramp_map(STEEL, [BRASS[0], BRASS[1], BRASS[2], BRASS[3], BRASS[3]])})
            elif role == "head":
                cv = cv.recolor(plate)
            elif role == "leg":
                cv = cv.recolor(ramp_map(DIRT[0:4], [BLUE[0], BLUE[1]] * 2))
            elif role == "hilt":
                cv = cv.recolor(ramp_map(DIRT[0:4], RED))
            elif role == "tuft":  # 머리 바로 아래에 털 깃을 두른다
                if view == "right":
                    cv = piece([r[1:-1] for r in FUR_F], 18, 23 + d, {"w": WHITE, "v": IVORY[2]})
                else:
                    cv = piece(FUR_F, 18, 23 + d, {"w": WHITE, "v": IVORY[2]})
                role = "fur_collar"
            out.append((role, cv))
        out.append(("sangmo", piece(SANGMO_F, 19, 1 + d, {**M_BRASS, "U": RED[3], "j": RED[2], "i": RED[1], "I": RED[0]})))
        if view != "up":
            out.append(("gem", piece(HELM_GEM, 22 if view == "down" else 25, 10 + d, {**M_BRASS, "R": RED[2], "W": WHITE}, None)))
        roles = [r for r, _ in out]
        if view == "down":
            out.insert(roles.index("belt") + 1, ("sash", small_saek([(27, 32), (28, 36), (28 + k, 39)], 1.6, d, 3)))
            out.insert(0, ("sash", small_saek([(17, 31), (12, 34), (11 - k, 39)], 2.2, d)))
        elif view == "up":
            at = roles.index("fur")
            for path, phase in (([(24, 32), (30, 34), (33 - k, 39)], 3), ([(24, 32), (18, 34), (14 - k, 39)], 0)):
                out.insert(at, ("sash", small_saek(path, 2.0, d, phase)))
        else:
            tail = [(23, 4 + d), (17 - k, 4.5 + d), (13 - k, 8 + d), (12 - k * 2, 14 + d)]
            out.insert(len(out) - 2, ("tail", small(tube(smooth(tail, 4), [2.4 - 1.5 * i / 12 for i in range(13)], RED[1:4]))))
            out.insert(1, ("sash", small_saek([(19, 32), (13, 35), (10 - k, 39)], 2.0, d, 3)))
            out.insert(2, ("sash", small_saek([(19, 31), (12, 31), (6 - k, 35)], 2.2, d)))
        return out

    return edit


def gala_rogue(view: str, f: int) -> Edit:
    d = 0 if f == STAND else 1
    k = SWAY[f]

    def edit(ls: list[tuple[str, Cv]]) -> list[tuple[str, Cv]]:
        out: list[tuple[str, Cv]] = []
        for role, cv in ls:
            if role in ("torso", "arm"):
                cv = cv.recolor({**ramp_map(HAIR, [NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[3]]), **ramp_map(IVORY, RED if role == "torso" else BRASS)})
                if role == "torso":
                    cv = long_skirt(cv, d, NIGHT[1:4], BRASS[1:3], 35 if view != "right" else 36)
            elif role in ("head", "knot"):
                cv = cv.recolor(ramp_map(BLUE, [INK, HAIR[0], HAIR[1], HAIR[2], HAIR[2]]))
            elif role == "scarf":
                cv = dye(cv, BLUE[0:3], lambda x, _y: (x - 17) // 3)
            elif role == "tail":
                cv = dye(cv, BLUE[0:3], lambda _x, y: (y - 23) // 2)
            elif role == "dagger":
                cv = cv.recolor(ramp_map(BRASS, [BRASS[2], BRASS[2], BRASS[3], BRASS[3]]))
            out.append((role, cv))
        if view != "up":
            x = 19 if view == "down" else 21
            out.append(("plate", piece(["zZZZzzzzzyy"], x - 1, 15 + d, M_BRASS, None)))
            out.append(("gem", piece(["..Z..", ".zZz.", "zZRZz", "..R.."], x + 2 if view == "down" else x + 5, 13 + d, {**M_BRASS, "R": RED[2]}, None)))
        flows = {"down": [[(30, 25), (35, 27), (37 + k, 32), (39 + k, 37)]],
                 "up": [[(25, 26), (29 + k, 32), (32 + k, 39)], [(22, 26), (19 - k, 31), (15 - k, 37)]],
                 "right": [[(20, 25), (14, 23), (9, 26 - k), (5, 24 + k)], [(19, 27), (14, 29), (9, 34 + k)]]}[view]
        at = len(out) if view == "up" else 1
        for q, path in enumerate(flows):
            out.insert(at, ("tail2", small_saek(path, 2.0, d, q * 3)))
        return out

    return edit


def gala_robe(who: str, view: str, f: int) -> Edit:
    d = 0 if f == STAND else 1
    k = SWAY[f]
    mage = who == "mage"
    st = ROBE_WEAR[who, 4]
    if mage:
        fabric = {**ramp_map(PURPLE[0:4], [PAPER[1], PAPER[2], PAPER[3], IVORY[3]]), **ramp_map(BRASS, [RED[0], RED[1], RED[2], RED[2]])}
        silk_ramp = [PAPER[2], PAPER[3], IVORY[3], WHITE]
    else:
        fabric = {**ramp_map(IVORY, [STEEL[3], STEEL[4], WHITE, WHITE]), **ramp_map(TEAL, [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]), HAIR[0]: LEAF[2]}
        silk_ramp = [STEEL[3], STEEL[4], WHITE, WHITE]

    def robe(role: str, cv: Cv, seed: int) -> Cv:
        cv = cv.recolor(fabric)
        if mage:
            fleck(cv, [*RED, *HAIR], seed)
        if role == "sleeve":  # 소맷부리 쪽 줄에만 색동을 댄다
            y0 = cv.im.getbbox()[1] + 4
            dye(cv, silk_ramp, lambda _x, y: (0, 0, 1, 2, 3, 3)[y - y0] if y >= y0 else None)
        elif not mage:
            hem_line(cv, LEAF[2], 3, True)
        return hem_line(cv, st["hem"], 1, True)

    def edit(ls: list[tuple[str, Cv]]) -> list[tuple[str, Cv]]:
        out: list[tuple[str, Cv]] = []
        for j, (role, cv) in enumerate(ls):
            if role in ("body", "sleeve"):
                cv = robe(role, cv, j)
            elif role == "shoe" and mage:
                cv = cv.recolor(ramp_map(RED[0:2], HAIR[0:2]))
            elif role == "staff":
                cv = field_brush(cv)
            elif role == "whisk":
                cv = cv.recolor({**ramp_map(TEAL, RED), **ramp_map(DIRT[0:4], BRASS)})
            out.append((role, cv))
        rows = [".www.", "wwwwi", "zZzZz"] if mage else [".343.", "43432", "3Z3Z2"]
        lg = {**M_BRASS, **digits(LEAF), "w": IVORY[3], "i": PAPER[2]}
        put = [("epaulet", piece(rows, 22 if view == "right" else 16, 24 + d, lg))]
        if view != "right":
            put.append(("epaulet", piece([r[::-1] for r in rows], 28, 24 + d, lg)))
        last = max(i for i, (r, _) in enumerate(out) if r == "sleeve")
        out[last + 1:last + 1] = put
        # 등 뒤로 끌리는 자락
        a, b = ([(17, 25), (13, 33), (11 + k, 42)], [(31, 25), (35, 33), (37 + k, 42)]) if view != "right" else ([(17, 26), (13 - k, 34), (9 - k, 42)], [(25, 26), (24, 34), (22, 42)])
        train = cloth([(x, y + (d if y < 42 else 0)) for x, y in a], [(x, y + (d if y < 42 else 0)) for x, y in b], silk_ramp[0:3], waves=2, trim=BRASS[2], size=N)
        train = fleck(train, [BRASS[2]], 2) if mage else hem_line(hem_line(train, LEAF[2], 4), BRASS[2], 2)
        at = 0 if view != "up" else [r for r, _ in out].index("epaulet") + 2
        out.insert(at, ("train", train.outline()))
        if view == "up":  # 소매가 자락에 가리므로 등에 색동 띠를 늘어뜨린다
            out.insert(at + 1, ("loop", small(saek(smooth([(17, 26 + d), (24, 31 + d), (31, 26 + d)], 6), 1.5, 2.0, end=False))))
        (dress_mage if mage else dress_taoist)(out, view, f, d, k)
        return out

    return edit


def dress_mage(out: list[tuple[str, Cv]], view: str, f: int, d: int, k: int) -> None:
    """유건과 그 끈, 붓 둘레의 먹물 방울"""
    side = view == "right"
    out.append(("cap", piece(YUGEON_S if side else YUGEON_F, 20, 3 + d, {**M_BRASS, **BLACK})))
    ties = {"down": [], "up": [[(23, 10), (22, 13), (20 - k, 16)], [(25, 10), (26, 13), (27 - k, 17)]], "right": [[(18, 10), (14, 13), (12 - k, 19)], [(18, 11), (15, 15), (15 - k, 21)]]}[view]
    for path in ties:
        out.insert(len(out) if view == "up" else 0, ("tie", small(band(smooth([(x, y + d) for x, y in path], 4), 0.9, HAIR[0:3], 1.2))))
    sx = {"down": 13, "up": 35, "right": 35 + (1 if f == 1 else 0)}[view]
    at = {"down": ((-6, 1), (4, -8), (-5, 11)), "up": ((7, 0), (-4, -8), (6, 11)), "right": ((7, 0), (5, -8), (6, 11))}[view]
    for q, (x, y) in enumerate(at):
        yy = max(y + 11 + d + (k if q % 2 else -k), 2)
        out.append(("drop", piece(["232", "342", "121"], sx + x - 1, yy, digits(INK_DROPS[q]), INK_DROPS[q][0])))


def dress_taoist(out: list[tuple[str, Cv]], view: str, f: int, d: int, k: int) -> None:
    """솔가지를 꽂은 금관과 솔잎빛 비단 띠"""
    side = view == "right"
    root, flip = ((31, 14 + d), 1) if view == "down" else ((17, 14 + d), -1)
    tufts = [((7 * flip, 0), 3.7), ((4 * flip, -7), 4.0)]
    out.insert(0, ("pine", small(sprig(root, tufts))))
    out.insert(1, ("cone", piece(["32", "21"], root[0] + (2 if flip > 0 else -4), root[1] - 1, digits(DIRT))))
    out.append(("crown", piece(CROWN_S if side else CROWN_F, 21 if side else 19, 8 + d, {**M_BRASS, "R": RED[2], "G": LEAF[3], "g": LEAF[2]})))
    paths = {"down": [[(16, 26), (10, 30), (11 + k, 37), (8 + k, 41)], [(32, 26), (38, 30), (36 + k, 37), (39 + k, 41)]],
             "up": [[(18, 27), (12, 31), (13 + k, 40)], [(30, 27), (36, 31), (35 + k, 40)]],
             "right": [[(20, 26), (13, 28), (10 - k, 34), (6 - k, 37)]]}[view]
    for path in paths:
        out.insert(0, ("silk", small(band(smooth([(x, y + d) for x, y in path], 5), 1.5, LEAF[2:5], 1.1, BRASS[1:]))))


def field_brush(cv: Cv) -> Cv:
    """지팡이 층을 같은 자리의 큰 붓으로 바꾼다"""
    x0, y0, x1, y1 = cv.im.getbbox()
    rows = ["..c..", ".bBc.", ".kkn.", "kkkkn", "WWwwv", "WWwwv", "WWwvv", ".Wwv.", ".Zzy.", ".zzy."]
    shaft = ".hlm."
    lg = {**M_BRASS, "c": FOXFIRE[3], "B": FOXFIRE[2], "b": FOXFIRE[2], "k": HAIR[0], "n": NIGHT[2], "W": WHITE, "w": IVORY[3], "v": IVORY[1], "h": LACQ[3], "l": LACQ[1], "m": LACQ[0]}
    body = [*rows, *[shaft] * (y1 - y0 - 2 - len(rows))]
    for i in (18, 19, len(body) - 4, len(body) - 3):
        body[i] = ".Zzy."
    return swap_edge(piece(body, x0 + 2, y0 + 1, lg), FOXFIRE[2:], FOXFIRE[1])


def gala(who: str, view: str, f: int) -> Edit:
    return gala_warrior(view, f) if who == "warrior" else gala_rogue(view, f) if who == "rogue" else gala_robe(who, view, f)


def field(tier: int) -> list[list[Cv]]:
    rows = []
    for name, _ in hf.ROWS:
        who, view = name.split("_")
        if tier == 4:
            rows.append([redraw(name, f, gala(who, view, f)) for f in range(3)])
            continue
        make = {"warrior": wear_warrior, "rogue": wear_rogue}.get(who)
        rows.append([redraw(name, f, make(tier, view, f) if make else wear_robe(who, tier, view, f)) for f in range(3)])
    return rows


# ---------------------------------------------------------------- 이름이 지워진 사람

ASH = [NIGHT[0], NIGHT[1], NIGHT[2], STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
ASH_CUT = [22, 40, 62, 88, 128, 184]
SHADOW = {"#": NIGHT[0], "+": NIGHT[1]}
# 삽살개의 귀는 잿빛에서 투구에 묻히므로 아래로 갈수록 벌어지게 다시 그린다. 머리 글자 지도의 열째 줄부터 왼쪽 일곱 칸이고, 빈칸에는 밑그림이 남는다
DROOP = ["..oPk  ", ".oPPk  ", ".oPPpk ", "oPPPpk ", "oPPPpk ", *["oPPPPpk"] * 5, "oPPPppk", ".oPPpk ", "..ppk  "]
DROOP_LEGEND = {"o": DIRT[2], "p": DIRT[2], "P": DIRT[3]}
# 얼굴이 있던 자리(가운데 x·y, 반지름 x·y). 귀와 테두리 털은 남아 무슨 동물이었는지 보인다
VOID_FACE: dict[str, tuple[float, float, float, float]] = {
    "warrior": (10.0, 16.5, 8.3, 6.0), "rogue": (10.0, 14.5, 8.0, 5.0), "mage": (10.0, 13.0, 7.4, 5.6), "taoist": (10.5, 14.2, 7.6, 5.0),
}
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
            # 빈 얼굴까지 파이면 머리 윤곽이 무너져 부리처럼 보인다
            face = any(full(bx + a, by + b) and was[bx + a, by + b] == rgba(NIGHT[0]) for a in range(-1, S) for b in range(S))
            if cells >= 6 and thick and rim and not face and bx >= mid and roll < (30 if above else 85):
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


def hollow(rows: Sequence[str], who: str) -> list[str]:
    """얼굴을 어두운 구멍으로 바꾼다. 투구와 두건, 관을 뜻하는 글자는 건드리지 않는다"""
    cx, cy, rx, ry = VOID_FACE[who]

    def dig(x: int, y: int, ch: str) -> str:
        r = math.hypot((x - cx) / rx, (y - cy) / ry)
        return ch if ch not in hb.FACE[who] or r > 1 else "+" if r > 0.8 and y > cy else "#"

    out = ["".join(dig(x, y, ch) for x, ch in enumerate(row)) for y, row in enumerate(rows)]
    if who == "warrior":
        body = [*out[10:], *["." * 22] * (10 + len(DROOP) - len(out))]
        out[10:] = ["".join(b if e == " " else e for e, b in zip(ear + " " * 8 + ear[::-1], r)) for ear, r in zip(DROOP, body)]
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
    hb.HEADS[who] = hollow(swap_shade(rows), who)
    hb.HEAD_LEGEND[who] = {**legend, **SHADOW, **(DROOP_LEGEND if who == "warrior" else {})}
    hb.FEATURES[who] = {m: (0, 0, []) for m in feats}  # 눈, 눈썹, 입을 모두 지운다
    draw = {"warrior": hb.draw_warrior, "rogue": hb.draw_rogue}.get(who, lambda q, n: hb.draw_robe(q, who, n))
    rest = 3 if who == "warrior" else 0  # 삽살개는 꼬리가 몸 뒤로 뻗은 자세라야 부서지고도 보인다
    try:
        out = []
        for i, (n, p) in enumerate(((rest, calm), (rest, sag), (2, poses[2]), (3, poses[3]), (5, poses[5]))):
            cv = draw(p, n)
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
    for tier in (2, 3, 4):
        im = sheet(battle(tier), FW, FH)
        audit(im, f"heroes_battle{tier}", FW, FH, 8, 4, GROUND + 2, [FOXFIRE[1]])
        save(im, f"heroes_battle{tier}.png")
        im = sheet(field(tier), N, N)
        audit(im, f"heroes_field{tier}", N, N, 3, 12, 45)
        save(im, f"heroes_field{tier}.png")
    for who in ("warrior", "rogue", "mage", "taoist"):
        im = sheet([lost(who)], FW, FH)
        audit(im, f"lost{who}", FW, FH, 5, 1, GROUND + 2)
        save(im, f"mob_lost{who}.png")


if __name__ == "__main__":
    main()
