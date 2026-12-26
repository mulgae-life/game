"""전투 화면의 네 직업 그림 (옆모습, 오른쪽을 봄).

- 결과: public/assets/heroes_battle.png, 프레임 64x64, 8칸 x 4줄
- 줄: warrior 삽살개, rogue 고양이, mage 너구리, taoist 토끼
- 칸: 대기1, 대기2, 준비, 타격, 시전, 피격, 쓰러짐, 승리
- 머리는 글자 지도, 몸과 귀와 꼬리는 관절 좌표를 따라 굵기가 변하는 관으로 그린다
"""
from __future__ import annotations

import math
from typing import Callable, Sequence

from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

from PIL import Image

FW = FH = 64
GROUND = 59  # 신발 바닥. 외곽선이 y=60에 놓인다
LIGHT = (-0.62, -0.78)

Pt = tuple[float, float]

HAIR, STEEL, LACQ = PAL["hair"], PAL["steel"], PAL["lacquer"]
BRASS, RED, BLUE, TEAL = PAL["brass"], PAL["red"], PAL["blue"], PAL["teal"]
IVORY, PURPLE, FIRE, DIRT = PAL["ivory"], PAL["purple"], PAL["fire"], PAL["dirt"]
PAPER, ROCK, ROSE = PAL["paper"], PAL["rock"], PAL["rose"]

SHOE = [HAIR[0], HAIR[1], HAIR[2], HAIR[3]]
DARK_SHOE = [HAIR[0], HAIR[0], HAIR[1], HAIR[2]]
# 밝은 단계를 좁게 쓰는 4단 배열. 차분한 천 느낌을 낸다
NAVY = [BLUE[0], BLUE[0], BLUE[1], BLUE[2]]
CLOAK = [PURPLE[1], PURPLE[2], PURPLE[2], PURPLE[3]]
CLOAK_FAR = [PURPLE[0], PURPLE[1], PURPLE[1], PURPLE[2]]


# ---------------------------------------------------------------- 도형

def add(a: Pt, b: Pt) -> Pt:
    return (a[0] + b[0], a[1] + b[1])


def polar(p: Pt, deg: float, r: float) -> Pt:
    """deg는 오른쪽이 0, 위쪽이 음수"""
    return (p[0] + math.cos(math.radians(deg)) * r, p[1] + math.sin(math.radians(deg)) * r)


def joint(a: Pt, b: Pt, l1: float, l2: float, bend: int) -> tuple[Pt, Pt]:
    """두 마디 관절. 가운데 마디와 끝점을 돌려준다. 멀면 마디를 늘려서라도 닿는다"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy) or 0.01
    if d > l1 + l2 - 0.1:
        k = (d + 0.2) / (l1 + l2)
        l1, l2 = l1 * k, l2 * k
    p = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, l1 * l1 - p * p)) * bend
    return (a[0] + dx * p / d - dy * h / d, a[1] + dy * p / d + dx * h / d), b


def leg(hip: Pt, foot: float, y: float, crouch: float) -> tuple[Pt, Pt]:
    """무릎이 앞으로 굽는 다리. crouch가 1에 가까울수록 곧다"""
    half = math.hypot(foot - hip[0], y - hip[1]) / 2 * crouch
    return joint(hip, (foot, y), half, half, -1)


def tone(lam: float, ramp: Sequence[str]) -> int:
    """빛을 받는 정도(-1~1)를 명암 단계로 바꾼다"""
    cuts = {2: (-0.2,), 3: (-0.45, 0.35), 4: (-0.6, -0.1, 0.5)}[len(ramp)]
    return sum(lam > c for c in cuts)


Tex = Callable[[float, float, int], int]


def tube(pts: Sequence[Pt], hw: Sequence[float], ramp: Sequence[str], flat: bool = False,
         tex: Tex | None = None, into: Cv | None = None) -> Cv:
    """관절 선을 따라 굵기가 변하는 덩어리. tex(길이 위치, 옆 위치, 명암)로 무늬를 넣는다"""
    cv = into or Cv(FW, FH)
    if len(pts) == 1:
        pts, hw = [pts[0], (pts[0][0] + 0.01, pts[0][1])], [hw[0], hw[0]]
    segs, acc = [], 0.0
    for i in range(len(pts) - 1):
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        ln = math.hypot(bx - ax, by - ay) or 0.01
        segs.append((ax, ay, (bx - ax) / ln, (by - ay) / ln, ln, acc, hw[i], hw[i + 1]))
        acc += ln
    for y in range(FH):
        for x in range(FW):
            best = None
            for i, (ax, ay, ux, uy, ln, base, w0, w1) in enumerate(segs):
                rx, ry = x - ax, y - ay
                t = rx * ux + ry * uy
                if flat and ((i == 0 and t < -0.5) or (i == len(segs) - 1 and t > ln + 0.5)):
                    continue
                tc = min(max(t, 0.0), ln)
                w = w0 + (w1 - w0) * tc / ln
                ox, oy = rx - ux * tc, ry - uy * tc
                q = math.hypot(ox, oy) / max(w, 0.3)
                if q <= 1.0 and (best is None or q < best[0]):
                    best = (q, ox / w, oy / w, base + tc, rx * -uy + ry * ux)
            if best:
                n = tone(best[1] * LIGHT[0] + best[2] * LIGHT[1], ramp)
                if tex:
                    n = tex(best[3], best[4], n)
                cv.px(x, y, ramp[min(max(n, 0), len(ramp) - 1)])
    return cv


def drape(rows: Sequence[tuple[float, float, float]], ramp: Sequence[str],
          folds: Sequence[tuple[float, float]] = (), curve: float = 1.5, tex: Tex | None = None) -> Cv:
    """가로 폭이 변하며 늘어지는 천. rows는 (y, 왼쪽, 오른쪽), folds는 (옆 비율, 시작 높이 비율)"""
    cv = Cv(FW, FH)
    y0, y1 = rows[0][0], rows[-1][0]
    for y in range(int(y0), int(y1 + curve) + 1):
        yy = min(y, y1)
        for (ya, la, ra), (yb, lb, rb) in zip(rows, rows[1:]):
            if ya <= yy <= yb:
                k = (yy - ya) / ((yb - ya) or 1)
                left, right = la + (lb - la) * k, ra + (rb - ra) * k
                break
        v = (yy - y0) / ((y1 - y0) or 1)
        for x in range(math.ceil(left), math.floor(right) + 1):
            u = (x - left) / ((right - left) or 1)
            if y > y1 - curve + curve * 2 * math.sin(math.pi * u):
                continue
            n = tone(0.75 - 1.6 * u, ramp)
            for fu, fv in folds:
                if v >= fv:
                    d = (u - fu) * (right - left)
                    if -0.5 <= d < 0.5 + v * 0.6:
                        n -= 1
                    elif 0.5 + v * 0.6 <= d < 1.6 + v and u > 0.35:
                        n += 1
            if tex:
                n = tex(y - y0, x - left, n)
            cv.px(x, y, ramp[min(max(n, 0), len(ramp) - 1)])
    return cv


def clip_line(cv: Cv, pts: Sequence[Pt], c: str, width: int = 1) -> Cv:
    """이미 칠한 곳 안에만 선을 긋는다"""
    ln = Cv(FW, FH).line([(round(x), round(y)) for x, y in pts], c, width)
    a, b = cv.im.load(), ln.im.load()
    for y in range(FH):
        for x in range(FW):
            if b[x, y][3] and a[x, y][3]:
                a[x, y] = b[x, y]
    return cv


class Body:
    """부위를 뒤에서 앞으로 쌓는다. 겹치는 경계에는 안쪽 선을 넣는다"""

    def __init__(self) -> None:
        self.cv = Cv(FW, FH)

    def put(self, layer: Cv, edge: str | None = INK) -> "Body":
        if edge:
            rim = layer.copy().outline(edge)
            a, b, src = self.cv.im.load(), rim.im.load(), layer.im.load()
            for y in range(FH):
                for x in range(FW):
                    if b[x, y][3] and not src[x, y][3] and a[x, y][3]:
                        a[x, y] = rgba(edge)
        self.cv.paste(layer, 0, 0)
        return self

    def done(self) -> Cv:
        """바닥 아래로 내려간 부분을 땅에 맞춰 자르고 외곽선을 두른다"""
        self.cv.im.paste((0, 0, 0, 0), (0, GROUND + 1, FW, FH))
        p = self.cv.im.load()
        # 윤곽에 혼자 튀어나온 점은 도형 반올림의 흔적이라 지운다
        spur = [(x, y) for y in range(1, FH - 1) for x in range(1, FW - 1)
                if p[x, y][3] and sum(p[x + i, y + j][3] > 0 for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))) <= 1]
        self.cv.dots(spur, None)
        return self.cv.outline()


def stamp(rows: Sequence[str], legend: dict[str, str], x: float, y: float, turn: bool = False,
          mirror: bool = False) -> Cv:
    """글자 지도를 프레임 크기 층에 찍는다. turn은 얼굴이 위를 보게 90도 눕힘"""
    w = max(len(r) for r in rows)
    g = Cv(w, len(rows)).grid(0, 0, rows, legend)
    im = g.im
    if mirror:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if turn:
        im = im.transpose(Image.Transpose.ROTATE_90)
    out = Cv(FW, FH)
    out.paste(im, round(x), round(y))
    return out


# ---------------------------------------------------------------- 머리

def digits(ramp: Sequence[str]) -> dict[str, str]:
    return {str(i): c for i, c in enumerate(ramp)}


# 숫자는 머리에 쓴 것, 글자는 얼굴이다. 눈과 입은 표정이 찍는다
HEADS: dict[str, list[str]] = {
    "warrior": [
        "........33332.........",
        "......3344332221......",
        "....33444332332211....",
        "...3344433323322211...",
        "...3444333233322221...",
        "..334433332333222211..",
        "..334333323333222211..",
        "..333333323332222211..",
        ".zZZZZzzzzzzzzyyyyyyy.",
        ".xyyyyyyyyyyyyyxxxxxx.",
        ".oPpqtsqtsrqtsrqtsqo..",
        "oPPptsrqtsrqtsrqtsqPPo",
        "oPPptsrqtsrqtsrqtsqPPo",
        "oPPpsqrsqrstsqrsqrsPPo",
        "oPPpqsssstttttssssqPpo",
        "oPPpqrsttkkkkkttssqPpo",
        "oPppqrstttkkktttsrqppo",
        "oPppqsttttttttttsrqppo",
        "opppqrsttttttttsrqpppo",
        ".oop.qrstsrtsrtsrqpoo.",
        ".oo...qrqsrqrsqrq..oo.",
    ],
    "rogue": [
        "......................",
        "...2............2.....",
        "..221..........221....",
        "..2i21........2i11....",
        ".22ii21.2222..2ii1....",
        ".2iii212222211.2ii1...",
        ".22i21222221111112i1..",
        ".2221222221111111111..",
        ".2222222211111111111..",
        ".12222221111111111110.",
        ".01111111111111100000.",
        ".1fghgfghhfghhfghgf...",
        ".1ghhhhhhhhhhhhhhhgf..",
        ".0fhhhhhhhhhhhhhhhgf..",
        "..ghhhhhhhvhhhhhhhhg..",
        "..fhhhhhhvvvhhhhhhhf..",
        "..fghhhvvvpvvvhhhhg...",
        "...fghvvvvkvvvvvgf....",
        "....fgvvvvvvvvvgf.....",
        "......ffvvvvvff.......",
        "......................",
    ],
    "mage": [
        "......................",
        "...mm..........mm.....",
        "..mppm........mppm....",
        ".mpoopm......mpoopm...",
        ".mpoopqqrrrrqqqpopm...",
        ".mppqqrrsssrrrqqppm...",
        "..pqqrrssssssrrrqqp...",
        ".pqqrrsssssssssrrqqp..",
        ".pqrrssssssssssssrqp..",
        "pqqrsvvvsssssvvvssrqp.",
        "pqrsvvmmmvsssmmmvvsrp.",
        "pqrsvmmmmmvsmmmmmmvrp.",
        "pqrvmmmmmmvvvmmmmmmvp.",
        "pqrvmmmmmvvvvmmmmmvvp.",
        ".pqvvmmmvvvvvvmmmvvrp.",
        ".pqrvvvvvvvkkkvvvvrqp.",
        "..pqrvvvvvvkkkvvvvrp..",
        "...pqrvvvvvvkvvvvrp...",
        "....ppqrvvvvvvvqp.....",
        "......ppqrvvvrpp......",
        "......................",
    ],
    "taoist": [
        "......................",
        "......................",
        "......................",
        "......................",
        ".........322..........",
        "........32221.........",
        ".......3322211........",
        ".....vv2222111vv......",
        "....vvv0000000vvvu....",
        "...vWvvvvvvvvvvvvu....",
        "..vWWvvvvvvvvvvvvvu...",
        "..vWvvvvvvvvvvvvvvvu..",
        "..vvvvvvvvvvvvvvvvvu..",
        "..vvvvvvvvvvvvvvvvvu..",
        "..uvvvvvvvvvvvvvvvuu..",
        "..uvnnvvvvppvvvvnnvu..",
        "..uunnvvvvpvvvvvnnuu..",
        "...uuvvvvvvvvvvvvuu...",
        "....uuvvvvvvvvvuuu....",
        "......ttuuuuuutt......",
        "......................",
    ],
}

EYE = {"k": INK, "w": "#ffffff"}
# 얼굴 색. 승급해도 그대로다
FACE: dict[str, dict[str, str]] = {
    "warrior": {**EYE, **dict(zip("oPp", (DIRT[0], DIRT[2], DIRT[1]))), **dict(zip("qrst", PAPER)), "m": RED[0], "n": RED[3]},
    "rogue": {**EYE, "f": ROCK[1], "g": ROCK[3], "h": ROCK[4], "v": IVORY[3], "i": ROSE[1], "p": ROSE[1], "y": BRASS[3], "m": RED[0]},
    "mage": {**EYE, "m": HAIR[1], **dict(zip("pqrs", ROCK[1:5])), "o": ROSE[0], "v": IVORY[3], "d": RED[0]},
    "taoist": {**EYE, "W": "#ffffff", "v": IVORY[3], "u": IVORY[2], "t": IVORY[1], "n": ROSE[2], "p": ROSE[1], "m": RED[0]},
}
# 머리에 쓴 것의 색
HEAD_LEGEND: dict[str, dict[str, str]] = {
    "warrior": {**FACE["warrior"], **digits(STEEL), "x": BRASS[0], "y": BRASS[1], "z": BRASS[2], "Z": BRASS[3]},
    "rogue": {**FACE["rogue"], **digits(BLUE)},
    "mage": {**FACE["mage"], **digits(HAIR)},
    "taoist": {**FACE["taoist"], **digits(HAIR)},
}

# 표정은 머리 글자 지도 위에 덧찍는다. (x, y, 지도)
Feat = tuple[int, int, list[str]]
FEATURES: dict[str, dict[str, Feat]] = {
    "warrior": {
        "calm": (5, 12, [".............", ".wk.......wk.", ".kk.......kk.", ".............", ".............", "...k.....k...", "....knnnk....", ".....nnn....."]),
        "fierce": (5, 12, ["kk.........kk", ".kkk.....kkk.", "..wk.....wk..", ".............", ".............", ".............", "...kwwwwwk...", "....kmmmk...."]),
        "pain": (5, 12, [".............", "kk.........kk", "..kk.....kk..", "kk.........kk", ".............", ".............", "....kkkkk....", "...kmmmmmk..."]),
        "glad": (5, 12, [".............", ".kk.......kk.", "k..k.....k..k", ".............", ".............", "...k.....k...", "....knnnk....", ".....nnn....."]),
        "out": (5, 12, [".............", ".............", "kkkk.....kkkk", ".............", ".............", ".............", "....kkkkk....", ".....nnn....."]),
    },
    "rogue": {
        "calm": (3, 13, [".kkkk.....kkkk", ".ykky.....ykky", ".ykky.....ykky", "..............", "..............", ".....kkvkk...."]),
        "fierce": (3, 12, ["kk..........kk", ".kkkk....kkkk.", ".ykkk....kkky.", "..yy......yy..", "..............", "..............", ".....kwvwk...."]),
        "pain": (3, 13, [".kk........kk.", "...kk....kk...", ".kk........kk.", "..............", "..............", ".....kmmmk...."]),
        "glad": (3, 13, ["..............", "..kk......kk..", ".k..k....k..k.", "..............", "..............", ".....kkvkk...."]),
        "out": (3, 13, ["..............", ".kkkk....kkkk.", "..............", "..............", "..............", "......kkk....."]),
    },
    "mage": {
        "calm": (4, 11, ["..............", "..wk......wk..", "..kk......kk..", "..............", "..............", "..............", "..............", ".....kk.kk...."]),
        "fierce": (4, 10, ["kk..........kk", ".kkk......kkk.", "..wkk....kwk..", "..kk......kk..", "..............", "..............", "..............", "..............", ".....kdddk...."]),
        "pain": (4, 11, [".vv........vv.", "...vv....vv...", ".vv........vv.", "..............", "..............", "..............", "..............", "......kdk....."]),
        "glad": (4, 11, ["..............", "..vv......vv..", ".v..v....v..v.", "..............", "..............", "..............", ".....k....k...", "......kddk...."]),
        "focus": (4, 11, ["..............", "..............", ".vvvv....vvvv.", "..............", "..............", "..............", "..............", "......kkk....."]),
        "out": (4, 11, ["..............", "..............", ".vvvv....vvvv.", "..............", "..............", "..............", "..............", "......kkk....."]),
    },
    "taoist": {
        "calm": (4, 12, [".kkk......kkk.", ".wkk......wkk.", ".kkk......kkk.", "..............", "..............", "....kk.kk....."]),
        "fierce": (4, 11, ["kk..........kk", "..kkk....kkk..", "..wkk....wkk..", "..kkk....kkk..", "..............", "..............", ".....kmmk....."]),
        "pain": (4, 12, [".kk........kk.", "...kk....kk...", ".kk........kk.", "..............", "..............", ".....kmmk....."]),
        "glad": (4, 12, ["..kk......kk..", ".k..k....k..k.", "..............", "..............", "..............", "....kkkkkk....", ".....kwwk....."]),
        "focus": (4, 12, ["..............", ".k..k....k..k.", "..kk......kk..", "..............", "..............", "....kk.kk....."]),
        "out": (4, 12, ["..............", ".kkkk....kkkk.", "..............", "..............", "..............", "......kk......"]),
    },
}


def head_rows(who: str, mood: str) -> list[str]:
    rows = [list(r) for r in HEADS[who]]
    fx, fy, feat = FEATURES[who][mood]
    for j, row in enumerate(feat):
        for i, ch in enumerate(row):
            if ch != "." and rows[fy + j][fx + i] != ".":
                rows[fy + j][fx + i] = ch
    return ["".join(r) for r in rows]


# 토끼 귀. 표정마다 가까운 귀와 먼 귀의 두 마디가 향하는 각도
EARS: dict[str, tuple[tuple[float, float], tuple[float, float]]] = {
    "calm": ((-100, -118), (-78, -70)), "fierce": ((-128, -150), (-112, -135)), "pain": ((-150, 170), (-135, -165)),
    "glad": ((-95, -88), (-75, -62)), "focus": ((-92, -92), (-82, -82)), "out": ((176, 250), (186, 246)),
}


def ear(root: Pt, d0: float, d1: float) -> Cv:
    mid = polar(root, d0, 6)
    cv = tube([root, mid, polar(mid, d1, 6.5)], [2.4, 3.0, 1.5], IVORY[1:])
    return tube([polar(root, d0, 2), mid, polar(mid, d1, 4.3)], [0.7, 1.3, 0.7], [ROSE[1], ROSE[2]], into=cv)


def eared(who: str, mood: str, lay: Cv, near: Pt, far: Pt) -> Cv:
    """귀가 긴 동물은 머리 뒤에 귀를 끼운다. near와 far는 귀의 뿌리"""
    if who != "taoist":
        return lay
    b = Body()
    b.put(ear(far, *EARS[mood][1]))
    b.put(ear(near, *EARS[mood][0]))
    return b.put(lay).cv


# ---------------------------------------------------------------- 꼬리

def flow(start: Pt, d0: float, d1: float, ln: float, n: int = 10) -> list[Pt]:
    """방향이 d0에서 d1로 바뀌며 흐르는 길"""
    out = [start]
    for i in range(n):
        out.append(polar(out[-1], d0 + (d1 - d0) * i / (n - 1), ln / n))
    return out


# 자세마다 꼬리가 흐르는 방향(시작, 끝)과 길이. 쓰러졌을 때는 땅에 눕는다
TAILS: dict[str, list[tuple[float, float, float]]] = {
    "warrior": [(190, 330, 17), (186, 318, 17), (200, 350, 16), (172, 215, 18), (205, 340, 18), (165, 95, 15), (178, 172, 13), (205, 370, 18)],
    "rogue": [(165, 300, 27), (160, 288, 27), (185, 330, 24), (178, 200, 27), (190, 310, 28), (150, 80, 20), (178, 190, 18), (180, 330, 27)],
    "mage": [(170, 265, 23), (166, 256, 23), (185, 300, 22), (172, 190, 24), (195, 285, 25), (155, 95, 19), (178, 184, 16), (185, 290, 24)],
    "taoist": [(200, 200, 3)] * 8,
}


def tail(who: str, root: Pt, i: int, ribbon: Sequence[str] = RED[0:3]) -> Cv:
    """root는 꼬리가 나오는 자리"""
    path = flow(root, *TAILS[who][i])
    m = len(path) - 1
    if who == "warrior":  # 털이 북슬북슬해 가장자리가 들쭉날쭉하다
        return tube(path, [2.2 + 1.9 * math.sin(math.pi * (0.2 + 0.7 * k / m)) - (k % 2) * 0.5 for k in range(m + 1)], PAPER,
                    tex=lambda t, s, n: n - 1 if (round(t) + round(s)) % 5 == 0 else n)
    if who == "rogue":
        return tube(path, [1.9 - 0.5 * k / m for k in range(m + 1)], [ROCK[1], ROCK[3], ROCK[4]], tex=lambda t, _s, n: 0 if int(t) % 6 >= 4 else n)
    if who == "mage":
        # 줄무늬. 앞의 두 색은 짙은 띠, 뒤의 두 색은 옅은 털이다
        cv = tube(path, [2.2 + 2.0 * math.sin(math.pi * (0.1 + 0.8 * k / m)) for k in range(m + 1)], [HAIR[0], HAIR[1], ROCK[3], ROCK[4]],
                  tex=lambda t, _s, n: n // 2 + (0 if int(t) % 8 >= 5 or t > TAILS[who][i][2] - 3 else 2))
        return tube([path[2], path[3]], [2.9, 2.9], ribbon, flat=True, into=cv)
    return tube([path[-1]], [3.4], IVORY[1:])


# 앞발. 어두운 쪽부터
PAW: dict[str, list[str]] = {"warrior": PAPER[1:], "rogue": [ROCK[3], ROCK[4], IVORY[2]], "mage": HAIR[0:3], "taoist": IVORY[1:]}


# ---------------------------------------------------------------- 신발, 손, 무기

BOOT = {
    "flat": ["..2221....", ".322211...", ".3222211..", ".322222211", "32222222221", "11111111111"],
    "toe": ["..2221....", ".3222111..", ".32222221.", "3222222111", "2222211100", "1111100..."],
    "heel": [".3221.....", "32221.....", "0322211...", ".0322222..", "..022222221", "...11111111"],
    "slip": [".32222...", "322222211", "111111111"],
}


def boot(x: float, ramp: Sequence[str], kind: str = "flat", y: float = GROUND) -> Cv:
    """x는 발목 중심"""
    return stamp(BOOT[kind], digits(ramp), x - 4, y + 1 - len(BOOT[kind]))


PAULDRON = [
    "...34443...",
    "..3444332..",
    ".344433322.",
    ".211111110.",
    "34443333222",
    "34433332221",
    "21111111100",
    "34433332221",
    "ZzzzzyyyyxX",
    ".zzyyyyxxX.",
]


def pauldron(p: Pt) -> Cv:
    """찰갑을 세 단으로 겹친 어깨 보호대"""
    lg = {**digits(LACQ), "Z": BRASS[3], "z": BRASS[2], "y": BRASS[1], "x": BRASS[0], "X": BRASS[0]}
    return stamp(PAULDRON, lg, p[0] - 5, p[1] - 5)


def hand(who: str, p: Pt, r: float = 2.3) -> Cv:
    return tube([p], [r], PAW[who])


def sword(p: Pt, deg: float, ln: float = 20) -> Cv:
    cv = tube([polar(p, deg + 180, 4), p], [1.1, 1.1], DIRT[0:3])
    tube([polar(p, deg + 180, 5)], [1.6], BRASS[1:], into=cv)
    guard = polar(p, deg, 3)
    a, b = polar(guard, deg, 1), polar(guard, deg, ln - 4)
    tip = polar(guard, deg, ln)
    lit = 1 if math.cos(math.radians(deg + 90)) * LIGHT[0] + math.sin(math.radians(deg + 90)) * LIGHT[1] > 0 else -1

    def blade(_t: float, s: float, _n: int) -> int:
        k = s * lit
        return 3 if k > 1.2 else 2 if k > 0.3 else 0 if abs(k) <= 0.45 else 1

    tube([a, b, tip], [2.5, 2.5, 0.4], STEEL[1:], tex=blade, into=cv)
    tube([polar(guard, deg - 90, 3.4), polar(guard, deg + 90, 3.4)], [1.2, 1.2], BRASS[0:3], into=cv)
    return cv


def dagger(p: Pt, deg: float, ln: float = 13) -> Cv:
    cv = tube([polar(p, deg + 180, 3), p], [1.0, 1.0], DIRT[0:3])
    g = polar(p, deg, 3)
    lit = 1 if math.cos(math.radians(deg + 90)) * LIGHT[0] + math.sin(math.radians(deg + 90)) * LIGHT[1] > 0 else -1
    tube([g, polar(g, deg, ln - 5), polar(g, deg, ln - 2)], [1.6, 1.6, 0.4], STEEL[2:],
         tex=lambda _t, s, _n: 2 if s * lit > 0.4 else 1 if s * lit > -0.6 else 0, into=cv)
    tube([polar(g, deg - 90, 1.8), polar(g, deg + 90, 1.8)], [0.8, 0.8], BRASS[0:3], into=cv)
    return cv


def staff(top: Pt, butt: Pt, glow: bool = False) -> Cv:
    """top에 붉은 구슬이 박힌 나무 지팡이"""
    cv = tube([top, butt], [1.3, 1.3], DIRT[0:3])
    d = math.degrees(math.atan2(top[1] - butt[1], top[0] - butt[0]))
    tube([polar(top, d + 180, 3), polar(polar(top, d, 0), d - 90, 4), polar(polar(top, d, 4), d - 90, 3.4)],
         [1.6, 1.4, 0.8], DIRT[0:3], into=cv)
    tube([polar(top, d + 180, 3), polar(polar(top, d, 0), d + 90, 4), polar(polar(top, d, 4), d + 90, 3.4)],
         [1.6, 1.4, 0.8], DIRT[0:3], into=cv)
    orb = polar(top, d, 2)
    ox, oy = round(orb[0]), round(orb[1])
    rows = [".122.", "13321", "23321", "12211", ".111."]
    if glow:
        rows = [".233.", "34432", "34432", "23321", ".222."]
    return cv.grid(ox - 2, oy - 2, rows, digits(FIRE))


def whisk(p: Pt, deg: float, hair: Sequence[Pt], spread: float = 1.6, ln: float = 8) -> Cv:
    """불진. hair는 자루 끝에서 이어지는 술의 흐름이고 spread만큼 가닥이 벌어진다"""
    tip = polar(p, deg, ln)
    cv = tube([polar(p, deg + 180, 4), tip], [1.1, 1.1], DIRT[0:3])
    pts = [tip, *hair]
    a, z = pts[-2], pts[-1]
    d = math.degrees(math.atan2(z[1] - a[1], z[0] - a[0]))
    # 빛을 등진 가닥부터 그린다
    order = sorted((-1, 1), key=lambda k: polar((0, 0), d + 90, k)[0] * LIGHT[0] + polar((0, 0), d + 90, k)[1] * LIGHT[1])
    for k, ramp, cut in ((order[0], IVORY[0:3], 2.5), (0, IVORY[1:4], 0.0), (order[1], IVORY[2:4], 1.5)):
        flow = [tip]
        for i, q in enumerate(hair, 1):
            flow.append(polar(q, d + 90, k * spread * 0.55 * i))
        flow[-1] = polar(flow[-1], d + 180, cut)
        tube(flow, [1.2] + [1.6] * (len(hair) - 1) + [0.6], ramp, into=cv)
    tube([tip], [1.7], BRASS[0:3], into=cv)
    return cv


# ---------------------------------------------------------------- 몸

Pose = dict


def lie_shade(cv: Cv, ramp: Sequence[str], c: Pt, r: float) -> Cv:
    """눕힌 머리는 빛 방향이 틀어지므로 투구와 머리카락의 명암을 다시 매긴다"""
    p = cv.im.load()
    own = {rgba(x) for x in ramp}
    for y in range(FH):
        for x in range(FW):
            if p[x, y] in own:
                p[x, y] = rgba(ramp[tone(((x - c[0]) * LIGHT[0] + (y - c[1]) * LIGHT[1]) / r, ramp)])
    return cv


def ear_roots(p: Pose) -> tuple[Pt, Pt]:
    return add(p["neck"], (-3.5, -12.5)), add(p["neck"], (3.5, -13))


def head_layer(who: str, p: Pose) -> Cv:
    nx, ny = p["neck"]
    return eared(who, p["mood"], stamp(head_rows(who, p["mood"]), HEAD_LEGEND[who], nx - 10, ny - 20), *ear_roots(p))


def scales(t: float, s: float, n: int) -> int:
    r, k = int(t // 3), t % 3
    if k >= 2:
        return n - 2
    if (round(s) + (r % 2) * 2) % 4 == 0:
        return n - 1
    return n


def lames(t: float, _s: float, n: int) -> int:
    return n - 1 if int(t) % 4 == 3 else n


def draw_warrior(p: Pose, i: int) -> Cv:
    b = Body()
    P, N = p["pelvis"], p["neck"]
    plume = [(N[0] + 0, N[1] - 20), *[(N[0] + x, N[1] + y) for x, y in p["plume"]]]
    b.put(tail("warrior", add(P, (-6, 1)), i))
    # 먼 팔
    sf = add(N, (7, 6))
    e, h = joint(sf, p["far"], 8, 8, p.get("fbend", 1))
    b.put(tube([sf, e, h], [3.4, 3.2, 2.6], LACQ[0:3], tex=lames))
    b.put(hand("warrior", h, 2.5))
    b.put(tube([add(N, (8, 5))], [4.6], LACQ[1:4]))
    # 다리
    for side, foot, kind, ramp in (("f", p["ffoot"], p.get("fkind", "flat"), 0), ("n", p["nfoot"], p.get("nkind", "flat"), 1)):
        hip = (P[0] + (4 if side == "f" else -4), P[1] + 2)
        ank = (foot, GROUND - 5)
        k, a = leg(hip, *ank, p.get("fcrouch", 1.12) if side == "f" else p.get("crouch", 1.12))
        b.put(tube([hip, k, a], [4.6, 4.2, 3.4], [DIRT[0], DIRT[0], DIRT[1]] if side == "f" else [DIRT[0], DIRT[1], DIRT[2]]))
        b.put(boot(foot, SHOE if side == "n" else DARK_SHOE, kind))
    # 갑옷 치마, 몸통, 허리띠
    hem = p.get("hem", (-10, 10))
    b.put(drape([(P[1] - 1, P[0] - 7, P[0] + 7), (P[1] + 6, P[0] + hem[0], P[0] + hem[1])], LACQ[1:], tex=scales, curve=1))
    b.put(tube([add(N, (0, 1)), P], [9.5, 7.5], LACQ[1:], flat=True, tex=scales))
    b.put(tube([add(P, (-7, -1)), add(P, (7, -1))], [1.6, 1.6], BRASS[0:3]), LACQ[0])
    b.put(tube([add(P, (3, -1))], [2.4], BRASS[1:]), LACQ[0])
    # 머리
    b.put(tube(plume, p.get("pw", [1.6, 2.6, 2.4, 0.8]), RED[0:3]))
    b.put(head_layer("warrior", p))
    # 가까운 팔과 검
    sn = add(N, (-8, 6))
    e, h = joint(sn, p["near"], 8.5, 8.5, p.get("nbend", 1))
    if p.get("sword_first"):
        b.put(sword(h, p["deg"], p.get("ln", 20)))
    b.put(tube([sn, e, h], [3.8, 3.6, 3.0], LACQ[1:4], tex=lames))
    b.put(tube([polar(h, math.degrees(math.atan2(e[1] - h[1], e[0] - h[0])), 3)], [3.0], DIRT[0:3]))
    b.put(pauldron(add(sn, (-1, 0))))
    if not p.get("sword_first"):
        b.put(sword(h, p["deg"], p.get("ln", 20)))
    b.put(hand("warrior", h, 2.6))
    return b.done()


def draw_rogue(p: Pose, i: int) -> Cv:
    b = Body()
    P, N = p["pelvis"], p["neck"]
    jacket = HAIR[0:3]
    b.put(tail("rogue", add(P, (-5, 1)), i))
    b.put(tube([add(N, (-4, 1)), *[add(N, q) for q in p["scarf"]]], [2.0, 2.6, 2.6, 1.0], NAVY))
    sf = add(N, (5, 5))
    e, h = joint(sf, p["far"], 8, 8, p.get("fbend", 1))
    b.put(tube([sf, e, h], [2.7, 2.5, 2.2], HAIR[0:2]))
    b.put(dagger(h, p["fdeg"], p.get("ln", 13)))
    b.put(hand("rogue", h, 2.1))
    for side, foot, kind in (("f", p["ffoot"], p.get("fkind", "flat")), ("n", p["nfoot"], p.get("nkind", "flat"))):
        hip = (P[0] + (3 if side == "f" else -2), P[1] + 1)
        k, a = leg(hip, foot, GROUND - 5, p.get("fcrouch", 1.2) if side == "f" else p.get("crouch", 1.2))
        b.put(tube([hip, k], [3.9, 3.2], HAIR[0:3] if side == "n" else [INK, HAIR[0], HAIR[1]]))
        wrap = [HAIR[2], IVORY[0], IVORY[1]] if side == "n" else [HAIR[1], HAIR[2], IVORY[0]]
        b.put(tube([k, a], [2.9, 2.4], wrap, tex=lambda t, s, n: n - 1 if int(t + s * 0.5) % 3 == 0 else n))
        b.put(boot(foot, DARK_SHOE, kind))
    b.put(drape([(P[1] - 2, P[0] - 5, P[0] + 6), (P[1] + 4, P[0] - 7, P[0] + 7)], jacket, folds=[(0.6, 0.0)], curve=1))
    t = tube([add(N, (0, 1)), P], [6.6, 5.4], jacket, flat=True)
    clip_line(t, [add(N, (5, 1)), add(P, (-1, -2))], HAIR[2])
    b.put(t)
    b.put(tube([add(P, (-5, -1)), add(P, (5, -1))], [1.4, 1.4], NAVY), INK)
    b.put(head_layer("rogue", p))
    b.put(tube([add(N, (-5, 0)), add(N, (1, 2)), add(N, (6, 0))], [2.5, 2.9, 2.2], NAVY))
    sn = add(N, (-5, 6))
    e, h = joint(sn, p["near"], 8.5, 8.5, p.get("nbend", 1))
    b.put(tube([sn, e, h], [3.3, 2.9, 2.4], jacket))
    b.put(tube([polar(h, math.degrees(math.atan2(e[1] - h[1], e[0] - h[0])), 3)], [2.4], IVORY[0:2]))
    b.put(dagger(h, p["ndeg"], p.get("ln", 13)))
    b.put(hand("rogue", h, 2.2))
    return b.done()


def sleeve(s: Pt, e: Pt, h: Pt, ramp: Sequence[str], drop: float = 7, sway: float = -1) -> Cv:
    """소매통이 넓어 손목 아래로 늘어지는 팔"""
    cv = tube([s, e, h], [3.4, 4.0, 3.4], ramp)
    m = ((e[0] + h[0] * 2) / 3, (e[1] + h[1] * 2) / 3)
    tube([m, (m[0] + sway, m[1] + drop)], [3.6, 4.2], ramp, flat=True, into=cv)
    clip_line(cv, [m, (m[0] + sway, m[1] + drop)], ramp[max(0, len(ramp) - 3)])
    return cv


def draw_robe(p: Pose, who: str, i: int) -> Cv:
    b = Body()
    P, N = p["pelvis"], p["neck"]
    mage = who == "mage"
    ramp = CLOAK if mage else IVORY[1:]
    dark = CLOAK_FAR if mage else IVORY[0:3]
    shoe = DARK_SHOE
    edge = PURPLE[0] if mage else HAIR[1]
    b.put(tail(who, add(P, (-6, 3)), i))
    tool = (lambda h: staff(p["top"], p["butt"], p.get("glow", False))) if mage else (
        lambda h: whisk(h, p["deg"], p["hair"], p.get("spread", 1.6)))
    sf = add(N, (5, 6))
    e, h = joint(sf, p["far"], 8, 8, p.get("fbend", 1))
    b.put(sleeve(sf, e, h, dark, p.get("fdrop", 6), p.get("fsway", -1)))
    if p.get("fsign"):  # 두 손가락을 세운 손짓
        b.put(tube([h, add(h, (1, -5))], [1.4, 1.0], PAW[who]))
    b.put(hand(who, h, 2.1))
    b.put(boot(p["ffoot"], shoe, p.get("fkind", "slip")))
    b.put(boot(p["nfoot"], shoe, p.get("nkind", "slip")))
    hl, hr = p.get("hem", (-11, 11))
    yb = p.get("hemy", GROUND - 2.5)
    skirt = drape([(P[1] - 1, P[0] - 5, P[0] + 5.5), ((P[1] + yb) / 2, P[0] + hl * 0.72, P[0] + hr * 0.72), (yb, P[0] + hl, P[0] + hr)],
                  ramp, folds=[(0.3, 0.35), (0.55, 0.1), (0.8, 0.3)], curve=1.5)
    b.put(skirt, edge)
    t = tube([add(N, (0, 1)), P], [7.0, 5.4], ramp, flat=True)
    collar = PURPLE[0] if mage else HAIR[0]
    b.put(t, edge)
    clip_line(b.cv, [add(N, (5, 1)), add(P, (0, -3))], collar, 2 if mage else 3)
    clip_line(b.cv, [add(N, (-2, 1)), add(N, (2, 7))], collar, 2)
    sash = BRASS[0:3] if mage else TEAL[0:3]
    b.put(tube([add(P, (-5, -1)), add(P, (5, -1))], [1.7, 1.7], sash), edge)
    kx = p.get("knot", 0)
    b.put(tube([add(P, (3, 0)), add(P, (4 + kx * 0.5, 6)), add(P, (4 + kx, 11))], [1.2, 1.3, 1.5], sash), edge)
    b.put(head_layer(who, p))
    sn = add(N, (-5, 6))
    e, h = joint(sn, p["near"], 8.5, 8.5, p.get("nbend", 1))
    if p.get("tool_first"):
        b.put(tool(h))
    b.put(sleeve(sn, e, h, ramp, p.get("ndrop", 7), p.get("nsway", -1)), edge)
    if not p.get("tool_first"):
        b.put(tool(h))
    b.put(hand(who, h, 2.2))
    return b.done()


# ---------------------------------------------------------------- 쓰러짐

# 눕혔을 때 명암을 다시 매길 색
LIE_RAMP: dict[str, list[str]] = {"warrior": STEEL[1:4], "rogue": BLUE[0:3], "mage": ROCK[2:5], "taoist": HAIR[0:3]}


def lie_ears(x: float, y: float) -> tuple[Pt, Pt]:
    return (x + 8, y + 15), (x + 8, y + 5)


def lie_head(who: str, x: int, y: int) -> Cv:
    cv = stamp(head_rows(who, "out"), HEAD_LEGEND[who], x, y, turn=True)
    return eared(who, "out", lie_shade(cv, LIE_RAMP[who], (x + 6, y + 11), 11), *lie_ears(x, y))


def lie_boot(x: float, y: float, ramp: Sequence[str]) -> Cv:
    return stamp(BOOT["flat"], digits(ramp), x, y, turn=True)


def ko_warrior() -> Cv:
    b = Body()
    b.put(tail("warrior", (45, 50), 5))
    b.put(tube([(9, 47), (4, 44), (2, 47)], [1.4, 2.4, 1.0], RED[0:3]))
    b.put(tube([(38, 52), (45, 48), (52, 54)], [4.4, 4.0, 3.2], [DIRT[0], DIRT[0], DIRT[1]]))
    b.put(lie_boot(53, 45, DARK_SHOE))
    b.put(tube([(38, 55), (46, 55), (53, 56)], [4.0, 3.8, 3.0], DIRT[0:3]))
    b.put(lie_boot(55, 49, SHOE))
    b.put(tube([(24, 52), (36, 53), (42, 53)], [7.0, 6.4, 6.4], LACQ[1:], flat=True, tex=scales))
    b.put(tube([(35, 47), (35, 59)], [1.4, 1.4], BRASS[0:3]), LACQ[0])
    b.put(lie_head("warrior", 4, 38))
    b.put(tube([(26, 53), (32, 57), (39, 57)], [3.4, 3.0, 2.4], LACQ[1:4], tex=lames))
    b.put(pauldron((27, 53)))
    b.put(hand("warrior", (41, 57), 2.3))
    return b.done()


def ko_rogue() -> Cv:
    b = Body()
    b.put(tail("rogue", (44, 50), 5))
    b.put(tube([(22, 56), (14, 57), (7, 58), (2, 57)], [2.0, 2.0, 2.0, 0.9], NAVY))
    b.put(tube([(38, 54), (45, 48)], [3.6, 3.0], [INK, HAIR[0], HAIR[1]]))
    b.put(tube([(45, 48), (51, 54)], [2.8, 2.4], [HAIR[1], HAIR[2], IVORY[0]]))
    b.put(lie_boot(50, 47, DARK_SHOE))
    b.put(tube([(38, 56), (46, 56)], [3.4, 3.0], HAIR[0:3]))
    b.put(tube([(46, 56), (54, 57)], [2.8, 2.4], [HAIR[2], IVORY[0], IVORY[1]], tex=lambda t, s, n: n - 1 if int(t) % 3 == 0 else n))
    b.put(lie_boot(55, 49, DARK_SHOE))
    b.put(tube([(24, 54), (40, 55)], [5.6, 4.6], HAIR[0:3], flat=True))
    b.put(tube([(36, 50), (36, 59)], [1.4, 1.4], NAVY))
    b.put(lie_head("rogue", 4, 38))
    b.put(tube([(24, 50), (24, 57)], [2.4, 2.4], NAVY))
    b.put(tube([(27, 55), (32, 57), (38, 57)], [2.8, 2.5, 2.2], HAIR[0:3]))
    b.put(dagger((40, 57), 0))
    b.put(hand("rogue", (40, 57), 2.0))
    return b.done()


def ko_robe(who: str) -> Cv:
    b = Body()
    mage = who == "mage"
    ramp = CLOAK if mage else IVORY[1:]
    edge = PURPLE[0] if mage else HAIR[1]
    shoe = DARK_SHOE
    b.put(lie_boot(52, 46, shoe))
    b.put(lie_boot(54, 49, shoe))

    def fold(t: float, s: float, n: int) -> int:
        return n - 1 if t > 5 and (abs(s + 1 - t * 0.1) < 0.6 or abs(s - 2 - t * 0.08) < 0.6) else n

    b.put(tube([(36, 54), (53, 53)], [5.0, 6.6], ramp, flat=True, tex=fold), edge)
    b.put(tube([(24, 53), (37, 54)], [6.2, 5.2], ramp, flat=True), edge)
    clip_line(b.cv, [(24, 49), (33, 53)], PURPLE[0] if mage else HAIR[0], 2)
    b.put(tube([(36, 49), (36, 59)], [1.5, 1.5], BRASS[0:3] if mage else TEAL[0:3]), edge)
    b.put(lie_head(who, 4, 38))
    b.put(sleeve((27, 54), (32, 56), (40, 57), ramp, 0, 0), edge)
    if mage:
        b.put(staff((57, 55), (24, 58)))
    else:
        b.put(whisk((43, 57), 0, [(55, 57), (61, 58)], 1.0))
    b.put(hand(who, (43, 57), 2.0))
    return b.done()


# ---------------------------------------------------------------- 자세

def breathe(p: Pose, dy: int = 1) -> Pose:
    """다리와 허리는 두고 상체만 내린다"""
    q = dict(p)
    for k in ("neck", "near", "far", "top", "butt"):
        if k in q:
            q[k] = add(q[k], (0, dy))
    if "hair" in q:
        q["hair"] = [add(h, (0, dy)) for h in q["hair"]]
    return q


W0: Pose = dict(pelvis=(31, 43), neck=(32, 29), mood="calm", near=(39, 44), deg=-50, far=(46, 42), nfoot=23, ffoot=39,
                plume=[(-5, -20), (-10, -17), (-13, -11)])
WARRIOR: list[Pose | None] = [
    W0,
    breathe(W0),
    dict(pelvis=(27, 44), neck=(24, 31), mood="fierce", near=(9, 28), nbend=-1, deg=-105, far=(43, 36), nfoot=17, ffoot=41, fkind="toe",
         plume=[(-3, -22), (0, -25), (6, -25)], hem=(-9, 11)),
    dict(pelvis=(34, 44), neck=(39, 31), mood="fierce", near=(44, 40), deg=30, ln=18, far=(43, 42), nfoot=49, ffoot=14, fkind="heel", fcrouch=1.0,
         plume=[(-7, -21), (-14, -20), (-20, -16)], hem=(-12, 10), crouch=1.12),
    dict(pelvis=(30, 45), neck=(28, 31), mood="fierce", near=(45, 34), deg=-90, far=(46, 38), nfoot=19, ffoot=41,
         plume=[(-3, -23), (-7, -26), (-12, -28)], hem=(-11, 11)),
    dict(pelvis=(31, 45), neck=(24, 32), mood="pain", near=(36, 46), deg=40, far=(43, 33), nfoot=22, ffoot=43, fkind="toe",
         plume=[(4, -22), (9, -20), (13, -15)], hem=(-9, 11)),
    None,
    dict(pelvis=(32, 43), neck=(33, 29), mood="glad", near=(13, 25), nbend=-1, deg=-90, far=(46, 42), nfoot=24, ffoot=39,
         plume=[(-5, -20), (-10, -17), (-13, -11)], crouch=1.04),
]

R0: Pose = dict(pelvis=(29, 45), neck=(33, 30), mood="calm", near=(41, 45), ndeg=-20, far=(49, 38), fdeg=-55, nfoot=19, ffoot=41,
                scarf=[(-11, 1), (-18, 5), (-23, 3)])
ROGUE: list[Pose | None] = [
    R0,
    {**breathe(R0), "scarf": [(-11, 0), (-18, 3), (-23, 6)]},
    dict(pelvis=(26, 48), neck=(24, 34), mood="fierce", near=(15, 45), nbend=-1, ndeg=-155, far=(40, 41), fdeg=-105, nfoot=15, ffoot=43, fkind="toe",
         scarf=[(-9, -3), (-14, -9), (-18, -15)], crouch=1.25),
    dict(pelvis=(33, 47), neck=(37, 34), mood="fierce", near=(46, 48), ndeg=-40, far=(49, 38), fdeg=42, ln=15, nfoot=50, ffoot=10, fkind="heel", fcrouch=1.0,
         scarf=[(-13, -1), (-23, -3), (-34, 0)], crouch=1.15),
    dict(pelvis=(29, 47), neck=(28, 32), mood="fierce", near=(41, 45), ndeg=-48, far=(53, 44), fdeg=-132, ln=15, nfoot=19, ffoot=41,
         scarf=[(-10, -6), (-14, -13), (-17, -20)]),
    dict(pelvis=(31, 47), neck=(24, 34), mood="pain", near=(35, 47), ndeg=35, far=(42, 33), fdeg=-60, nfoot=22, ffoot=43, fkind="toe",
         scarf=[(-9, 4), (-14, 1), (-19, 4)]),
    None,
    dict(pelvis=(31, 44), neck=(32, 30), mood="glad", near=(14, 23), nbend=-1, ndeg=-80, far=(46, 41), fdeg=-20, nfoot=24, ffoot=39,
         scarf=[(-11, 3), (-17, 8), (-22, 7)], crouch=1.06),
]

M0: Pose = dict(pelvis=(31, 42), neck=(32, 29), mood="calm", near=(46, 42), top=(47, 14), butt=(47, 59), far=(40, 43), nfoot=27, ffoot=37)
MAGE: list[Pose | None] = [
    M0,
    {**breathe(M0), "butt": (47, 59)},
    dict(pelvis=(28, 43), neck=(25, 31), mood="fierce", near=(11, 34), nbend=-1, top=(7, 8), butt=(15, 50), nsway=3, far=(42, 37), nfoot=21, ffoot=40, fkind="toe", hem=(-11, 13), knot=2),
    dict(pelvis=(33, 45), neck=(37, 31), mood="fierce", near=(44, 43), top=(56, 52), butt=(26, 32), far=(43, 44), nfoot=46, ffoot=14, fkind="heel", hem=(-17, 13), knot=-5, ndrop=5, nsway=-6, fsway=-3),
    dict(pelvis=(30, 43), neck=(29, 30), mood="focus", near=(47, 34), top=(48, 7), butt=(48, 48), far=(44, 40), nfoot=24, ffoot=37, glow=True, hem=(-14, 14), knot=4),
    dict(pelvis=(31, 44), neck=(24, 32), mood="pain", near=(38, 44), top=(52, 23), butt=(31, 57), far=(41, 34), nfoot=25, ffoot=41, fkind="toe", hem=(-10, 13), knot=3),
    None,
    dict(pelvis=(31, 42), neck=(32, 29), mood="glad", near=(14, 27), nbend=-1, top=(13, 7), butt=(14, 48), nsway=4, far=(45, 33), nfoot=27, ffoot=37, glow=True),
]

T0: Pose = dict(pelvis=(31, 43), neck=(32, 30), mood="calm", near=(43, 43), deg=-58, hair=[(50, 34), (53, 39), (54, 45), (54, 52)], spread=0.9, far=(42, 38), fsign=True, nfoot=27, ffoot=37)
TAOIST: list[Pose | None] = [
    T0,
    {**breathe(T0), "hair": [(50, 35), (54, 40), (56, 46), (56, 52)]},
    dict(pelvis=(28, 44), neck=(25, 32), mood="fierce", near=(11, 33), nbend=-1, deg=-80, hair=[(8, 22), (5, 29), (4, 38)], far=(43, 38), fsign=True, nfoot=21, ffoot=40,
         fkind="toe", hem=(-11, 13), knot=2),
    dict(pelvis=(33, 46), neck=(37, 32), mood="fierce", near=(43, 42), deg=20, hair=[(52, 41), (57, 44), (59, 51)], spread=1.7, far=(23, 42), fbend=-1, nfoot=46, ffoot=14, fkind="heel",
         hem=(-17, 13), knot=-5, ndrop=5, nsway=-6, fsway=2),
    dict(pelvis=(30, 44), neck=(29, 31), mood="focus", near=(47, 35), deg=-88, hair=[(48, 19), (50, 12), (54, 5)], spread=2.0, far=(42, 40), fsign=True, nfoot=24, ffoot=37,
         hem=(-14, 14), knot=4),
    dict(pelvis=(31, 45), neck=(24, 33), mood="pain", near=(37, 45), deg=-20, hair=[(50, 44), (54, 50), (55, 56)], far=(41, 34), nfoot=25, ffoot=41, fkind="toe",
         hem=(-10, 13), knot=3),
    None,
    dict(pelvis=(31, 43), neck=(32, 30), mood="glad", near=(14, 28), nbend=-1, deg=-88, hair=[(11, 17), (8, 24), (7, 33)], far=(43, 41), nfoot=27, ffoot=37),
]


def build() -> list[list[Cv]]:
    return [
        [draw_warrior(p, i) if p else ko_warrior() for i, p in enumerate(WARRIOR)],
        [draw_rogue(p, i) if p else ko_rogue() for i, p in enumerate(ROGUE)],
        [draw_robe(p, "mage", i) if p else ko_robe("mage") for i, p in enumerate(MAGE)],
        [draw_robe(p, "taoist", i) if p else ko_robe("taoist") for i, p in enumerate(TAOIST)],
    ]


def check(im: Image.Image) -> None:
    assert im.size == (512, 256), im.size
    assert not off_palette(im), off_palette(im)
    assert {a for _, a in im.getchannel("A").getcolors()} <= {0, 255}
    ink = rgba(INK)
    for j in range(4):
        for i in range(8):
            f = im.crop((i * FW, j * FH, (i + 1) * FW, (j + 1) * FH))
            box = f.getbbox()
            assert box, f"빈 프레임 {j},{i}"
            px = f.load()
            # 가장자리에 외곽선이 아닌 색이 닿으면 그림이 잘린 것
            rim = [(x, y) for x in range(FW) for y in (0, FH - 1)] + [(x, y) for y in range(FH) for x in (0, FW - 1)]
            cut = [q for q in rim if px[q][3] and px[q] != ink]
            assert not cut, f"잘린 프레임 {j},{i}: {cut[:4]}"
            assert box[3] == GROUND + 2, f"바닥선 어긋남 {j},{i}: {box}"
            print(j, i, box, "키", box[3] - box[1])


def main() -> None:
    im = sheet(build(), FW, FH)
    save(im, "heroes_battle.png")
    check(im)


if __name__ == "__main__":
    main()
