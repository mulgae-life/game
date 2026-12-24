"""운영자와 마을 사람의 얼굴 초상, 마을 지도용 그림.

- face_gm / face_jumo / face_smith / face_teacher / face_guard: 72x72, 가로로 표정
- npcs: 48x48, 여섯 사람 x 서기·숨쉬기·손짓. 몸 중심 x=24, 신발 외곽선 y=44
- 초상은 오른쪽을 보는 좌표로 짜고 운영자만 좌우를 뒤집는다. 빛은 뒤집은 뒤에 계산하므로 늘 왼쪽 위다
"""
from __future__ import annotations

import json
import math
from collections.abc import Callable, Sequence

import numpy as np
from PIL import Image, ImageDraw

from heroes_field import BASE, T_BODY_F, T_SLEEVE_L, part, stack
from pix import INK, PAL, SHEETS, Cv, off_palette, rgba, save, sheet

S = 72
LIGHT = np.array([-0.52, -0.62, 0.59])
Pt = tuple[float, float]
Mask = np.ndarray

SKIN = [*PAL["skin"], PAL["glow"][0]]
TAN = [PAL["lacquer"][1], PAL["skin"][0], PAL["skin"][1], PAL["skin"][2], PAL["skin"][3]]
HAIR, IVORY, STEEL, RED = PAL["hair"], PAL["ivory"], PAL["steel"], PAL["red"]
BLUE, BRASS, DIRT, LACQ = PAL["blue"], PAL["brass"], PAL["dirt"], PAL["lacquer"]
ROSE, ROCK, NIGHT, TEAL = PAL["rose"], PAL["rock"], PAL["night"], PAL["teal"]
WHITE = "#ffffff"

YY, XX = np.mgrid[0:S, 0:S].astype(float)


# ---------------------------------------------------------------- 도형

def curve(pts: Sequence[Pt], closed: bool, n: int = 10) -> list[Pt]:
    """점들을 지나는 부드러운 곡선"""
    m = len(pts)
    get = (lambda i: pts[i % m]) if closed else (lambda i: pts[min(max(i, 0), m - 1)])
    out: list[Pt] = []
    for i in range(m if closed else m - 1):
        a, b, c, d = (np.array(get(i + k), float) for k in (-1, 0, 1, 2))
        for k in range(n):
            t = k / n
            p = 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
            out.append((float(p[0]), float(p[1])))
    if not closed:
        out.append((float(pts[-1][0]), float(pts[-1][1])))
    return out


def area(pts: Sequence[Pt], smooth: bool = True) -> Mask:
    """점으로 둘러싼 면. 좌표는 픽셀 가운데 기준"""
    q = 8
    im = Image.new("L", (S * q, S * q))
    path = curve(pts, True) if smooth else pts
    ImageDraw.Draw(im).polygon([((x + 0.5) * q, (y + 0.5) * q) for x, y in path], fill=255)
    return np.asarray(im.resize((S, S), Image.Resampling.BOX)) >= 128


def disc(cx: float, cy: float, rx: float, ry: float) -> Mask:
    return ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 <= 1


def grow(m: Mask) -> Mask:
    out = m.copy()
    out[1:] |= m[:-1]
    out[:-1] |= m[1:]
    out[:, 1:] |= m[:, :-1]
    out[:, :-1] |= m[:, 1:]
    return out


def tidy(lv: np.ndarray, m: Mask) -> np.ndarray:
    """이웃과 하나도 같지 않은 점을 없앤다"""
    out = lv.copy()
    for y, x in zip(*np.nonzero(m)):
        near = [lv[y + j, x + i] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))
                if 0 <= y + j < S and 0 <= x + i < S and m[y + j, x + i]]
        if near and lv[y, x] not in near:
            out[y, x] = sorted(near)[len(near) // 2]
    return out


class Bust:
    """부위를 뒤에서 앞으로 칠하는 72x72 캔버스. flip이면 가로 좌표를 뒤집는다"""

    def __init__(self, flip: bool = False) -> None:
        self.cv = Cv(S, S)
        self.flip = flip

    def m(self, mask: Mask) -> Mask:
        return mask[:, ::-1] if self.flip else mask

    def fill(self, mask: Mask, color: str) -> "Bust":
        p = self.cv.im.load()
        c = rgba(color)
        for y, x in zip(*np.nonzero(mask)):
            p[int(x), int(y)] = c
        return self

    def solid(self) -> Mask:
        return np.asarray(self.cv.im)[:, :, 3] > 0

    def put(self, mask: Mask, lv: np.ndarray, ramp: Sequence[str], edge: str | None = INK) -> "Bust":
        """화면 좌표의 면을 명암 단계대로 칠하고, 밑에 깔린 그림과 만나는 테두리에 선을 넣는다"""
        if edge:
            self.fill(grow(mask) & ~mask & self.solid(), edge)
        lv = tidy(np.clip(lv, 0, len(ramp) - 1), mask)
        for i, c in enumerate(ramp):
            self.fill(mask & (lv == i), c)
        return self

    def form(self, mask: Mask, ball: tuple[float, float, float, float], ramp: Sequence[str],
             cuts: Sequence[float], mods: Sequence[tuple[Mask, int]] = (), edge: str | None = INK) -> "Bust":
        """타원체에 빛을 비춘 것처럼 칠한다. cuts는 밝기 경계, mods는 (면, 단계 더하기)"""
        cx, cy, rx, ry = ball
        if self.flip:
            cx = S - 1 - cx
        nx, ny = (XX - cx) / rx, (YY - cy) / ry
        r = np.sqrt(nx * nx + ny * ny)
        k = np.where(r > 0.98, 0.98 / np.maximum(r, 1e-6), 1)
        nx, ny = nx * k, ny * k
        lam = nx * LIGHT[0] + ny * LIGHT[1] + np.sqrt(1 - nx * nx - ny * ny) * LIGHT[2]
        lv = sum((lam > c).astype(int) for c in cuts)
        for mm, d in mods:
            lv = lv + self.m(mm) * d
        return self.put(self.m(mask), lv, ramp, edge)

    def lock(self, pts: Sequence[Pt], hw: Sequence[float], ramp: Sequence[str], edge: str | None = None,
             shine: tuple[float, float] | None = None, base: int = 1) -> "Bust":
        """머리카락 한 가닥이나 천 주름. hw는 점마다의 반폭, shine은 윤기가 도는 길이 구간"""
        far = max(math.dist(p, q) for p, q in zip(pts, pts[1:]))
        path = curve(pts, False, max(12, int(far * 2)))
        if self.flip:
            path = [(S - 1 - x, y) for x, y in path]
        n = len(path)
        ws = np.interp(np.linspace(0, len(hw) - 1, n), range(len(hw)), hw)
        best = np.full((S, S), 9.0)
        lv = np.zeros((S, S), int)
        for i, ((x, y), w) in enumerate(zip(path, ws)):
            a, b = path[max(i - 1, 0)], path[min(i + 1, n - 1)]
            ln = math.hypot(b[0] - a[0], b[1] - a[1]) or 1
            ux, uy = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
            dx, dy = XX - x, YY - y
            q = np.hypot(dx, dy) / max(w, 0.35)
            side = (-uy * dx + ux * dy) / max(w, 0.35)
            face = side * (-uy * LIGHT[0] + ux * LIGHT[1])
            v = np.full((S, S), base) + (face > 0.25) - (face < -0.45)
            if shine and shine[0] <= i / (n - 1) <= shine[1]:
                v = v + (face > -0.2)
            hit = q < best
            best = np.where(hit, q, best)
            lv = np.where(hit, v, lv)
        return self.put(best <= 1, lv, ramp, edge)

    def line(self, pts: Sequence[Pt], color: str, smooth: bool = True, inside: bool = True) -> "Bust":
        """굵기 1의 선. inside면 이미 칠한 곳에만 긋는다"""
        path = curve(pts, False, 12) if smooth else list(pts)
        if self.flip:
            path = [(S - 1 - x, y) for x, y in path]
        t = Cv(S, S).line([(round(x), round(y)) for x, y in path], color)
        m = np.asarray(t.im)[:, :, 3] > 0
        return self.fill(m & self.solid() if inside else m, color)

    def grid(self, x: int, y: int, rows: Sequence[str], legend: dict[str, str]) -> "Bust":
        """글자 지도. 늘 화면 좌표 그대로 찍는다"""
        self.cv.grid(x, y, rows, legend)
        return self

    def done(self) -> Cv:
        return self.cv.outline()


EYE = {
    "k": INK, "K": HAIR[0], "q": HAIR[1], "e": HAIR[2], "r": HAIR[3], "w": WHITE, "v": IVORY[2], "u": IVORY[1], "U": IVORY[0],
    "0": SKIN[0], "1": SKIN[1], "2": SKIN[2], "3": SKIN[3], "4": SKIN[4], "i": DIRT[1], "I": DIRT[2], "x": IVORY[3],
    "m": RED[0], "M": RED[1], "o": ROSE[1], "O": ROSE[2], "n": ROSE[0], "d": ROCK[4], "D": ROCK[3], "b": PAL["blue"][4], "B": PAL["blue"][3],
    "t": LACQ[1],
}
FACE_CUTS = (-0.55, -0.15, 0.22, 0.86)


# ---------------------------------------------------------------- 운영자

TAG = [
    "ggggggggggggggggggg",
    "gxxxxxxxxxxxxxxxxvg",
    "gxxxkkkxxxxkkxxxkvg",
    "gxxkxxxkxxkxxkxkkvg",
    "gxxxkkkxxxkxxkxxkvg",
    "gxkkkkkkkxxkkxxkkvg",
    "gxxxxkxxxxxxxxxxkvg",
    "gxxkxxxxxxxxkkkxxvg",
    "gxxkxxxxxxxkxxxkxvg",
    "gxxkkkkkxxxxkkkxxvg",
    "gvvvvvvvvvvvvvvvvvg",
    "ggggggggggggggggggg",
]


# 운영자는 왼쪽을 본다. 왼쪽이 먼 눈
Feat = tuple[int, int, list[str]]
GM_EYES: dict[str, list[Feat]] = {
    "normal": [
        (22, 30, ["..11111..", ".1.....1.", "..kkkkkk.", "kkKKKKKKk", "..wqiKwv.", ".wwkkKwv.", "..xkkIv..", "...vvv...", "..Dddd...", "...DD...."]),
        (35, 30, ["..1111111..", ".1.......1.", "..kkkkkkkk.", ".kKKKKKKKKk", "..wwqiKKwvk", "..wwkkKKwv.", "..wxkkIIwv.", "...vvvvvv..", "...ddddDD..", "....DDDD..."]),
    ],
    "smile": [
        (22, 31, [".........", "..kkkk...", ".kKKKKkk.", "kk1..11kk", "k.......1", "..1111...", "..Dddd...", "...DD...."]),
        (35, 31, ["...........", "...kkkkk...", ".kkKKKKKkk.", ".k11...11kk", "1.........k", "...11111...", "...ddddDD..", "....DDDD..."]),
    ],
    "panic": [
        (21, 28, ["...kkkk...", "..kwwwwk..", ".kwwwwwwk.", ".kwwkkwwwk", ".kwwkkwwvk", ".kwwwwwwvk", "..vwwwwv..", "...vvvv...", "..11111...", "..Dddd...."]),
        (34, 28, ["....kkkkk...", "..kkwwwwwkk.", "..kwwwwwwwwk", ".kwwwkkwwwwk", ".kwwwkkwwwvk", ".kwwwwwwwwvk", "..vwwwwwwwv.", "...vvvvvvv..", "....111111..", "....ddddDD.."]),
    ],
    "sad": [
        (22, 31, [".....kkk.", "...kkKKk.", ".kkKKKKk.", ".kwiqKwv.", "..xkkIv..", "..wwwwv..", "..bDddB..", "...DD...."]),
        (35, 31, ["..kkk......", "..kKKkkk...", "..kKKKKKkk.", "..wwqiKKwvk", "..wxkkKIwv.", "..bwwwwvB..", "...ddddDD..", "....DDDD..."]),
    ],
    "resolve": [
        (21, 29, ["kk........", "kkkk......", ".kkkkkk...", ".kwwKKkkk.", "..wwiKKwk.", "..wkkKKwv.", "..wkkIIwv.", "...vIIvv..", "...1111..."]),
        (35, 29, [".........kk", "......kkkkk", "..kkkkkkkk.", ".kkkwKKKwk.", ".kwwwiKKwvk", "..wwkkKKwv.", "..wwkkIIwv.", "...vvIIvv..", "...11111..."]),
    ],
}
GM_BROWS: dict[str, list[Feat]] = {
    "normal": [(21, 25, ["...qqqq..", ".qqKKKKq.", ".q......."]), (35, 24, [".qqqqq....", ".KKKKKKqq.", "......KKqq"])],
    "smile": [(22, 25, ["..qqqq..", "qqKKKKq.", "q......."]), (35, 24, ["..qqqqqq..", ".KKKKKKKqq", ".........q"])],
    "panic": [(21, 22, ["....qqqq", "..qqKKK.", ".qK....."]), (35, 21, [".qqqq.....", ".KKKKqqq..", "......KKqq"])],
    "sad": [(21, 25, [".....qqq", "...qqKKK", ".qqKK..."]), (35, 25, ["qqqq......", "KKKKqqq...", "....KKKqqq"])],
    "resolve": [(20, 23, ["qqq.......", "KKKqqq....", ".KKKKKqq..", "...KKKKKq.", "......KKK."]),
                (34, 23, [".......qqqqq", "....qqqKKKKK", "..qqKKKKKK..", ".KKKKKK.....", ".KKK........"])],
}
GM_MOUTH: dict[str, Feat] = {
    "normal": (28, 44, [".....ttt.", "tttttt..t", ".........", "..1111..."]),
    "smile": (27, 43, ["t.........t", "tkkkkkkkkkt", ".twwwwwwwt.", "..tmOOOmt..", "...ttttt...", "....111...."]),
    "panic": (26, 41, ["...kkkkkk...", ".kkwwwwwwkk.", "kwwwwwwwwwwk", "kmvvvvvvvvmk", "kmmmmmmmmmmk", "kmmMOOOOMmmk", ".kmOOkkOOmk.", "..kkk..kkk.."]),
    "sad": (28, 44, ["..ttttt..", ".t.....t.", "...11....", "...111..."]),
    "resolve": (27, 43, ["........kk", "kkkkkkkk..", "..........", "..222222..", "...1111..."]),
}
GREY = [HAIR[1], HAIR[2], IVORY[0], IVORY[1]]


def face_gm(mood: str) -> Cv:
    b = Bust(flip=True)
    shock = 1 if mood == "panic" else 0
    # 목 뒤로 도는 헤드셋 머리띠
    b.lock([(16, 58), (17, 49), (26, 45), (44, 46), (54, 52), (55, 58)], (1.7,) * 6, NIGHT[1:5], INK)
    # 뒤통수 머리
    b.form(area([(19, 43), (14, 34), (14, 18), (23, 9), (38, 6), (49, 10), (54, 20), (50, 34), (30, 44)]),
           (31, 24, 24, 24), HAIR, (0.1, 0.8, 0.97), edge=None)
    for pts in ([(17, 33), (13, 36), (10, 35)], [(18, 38), (15, 43), (12, 44)], [(21, 41), (19, 46), (16, 48)]):
        b.lock(pts, (3, 2, 0.4), HAIR)
    # 목
    b.form(area([(27, 40), (45, 42), (46, 62), (25, 62)], False), (34, 58, 14, 24), SKIN, FACE_CUTS,
           [(area([(24, 40), (48, 42), (48, 52), (43, 56), (34, 57), (25, 52)]), -1)])
    # 도포
    robe = area([(1, 76), (2, 67), (9, 61), (20, 57), (27, 54), (46, 54), (53, 57), (62, 61), (68, 67), (70, 76)])
    b.form(robe, (30, 84, 44, 32), IVORY, (-0.4, 0.3, 0.74),
           [(area([(20, 57), (27, 55), (42, 74), (33, 74)]), -1)])
    b.fill(b.m(area([(27, 53), (46, 53), (44, 61), (40, 68), (33, 61)], False)), SKIN[2])
    b.fill(b.m(area([(27, 52), (46, 52), (44, 59), (38, 61), (30, 58)], False)), SKIN[1])
    b.lock([(47, 54), (45, 61), (38, 71), (34, 77)], (2.4, 2.4, 2.6, 2.8), IVORY[1:], INK, base=1)
    b.lock([(26, 54), (30, 60), (37, 68), (44, 77)], (2.4, 2.6, 2.8, 3), IVORY[1:], INK, base=1)
    for pts in ([(8, 64), (9, 69), (7, 73)], [(60, 63), (59, 68), (61, 73)]):
        b.line(pts, IVORY[1])
    # 얼굴
    face = area([(22, 26), (23, 15), (34, 10), (46, 14), (50, 24), (49, 30), (50, 36), (49, 43), (44, 50), (38, 52), (31, 50), (25, 45), (22, 36)])
    b.form(area([(17, 28), (21, 27), (24, 34), (22, 40), (18, 38)]), (21, 34, 5, 8), SKIN, FACE_CUTS, edge=SKIN[0])
    b.line([(19, 31), (21, 32), (20, 36)], SKIN[1])
    b.form(face, (37, 31, 19, 27), SKIN, FACE_CUTS,
           [(area([(20, 10), (52, 10), (52, 24), (46, 23), (38, 24), (30, 24), (25, 29), (24, 36), (20, 36)]), -1)], edge=SKIN[0])
    # 수염 자국
    stub = area([(24, 41), (30, 47), (36, 50), (43, 49), (49, 43), (47, 49), (39, 54), (30, 52)]) & face
    b.fill(b.m(stub & ((XX * 3 + YY * 2) % 7 < 2)), SKIN[1])
    b.fill(b.m(area([(36, 41), (47, 41), (47, 42.6), (36, 42.6)], False) & ((XX + YY) % 3 == 0)), SKIN[1])
    # 앞머리와 정수리
    b.form(area([(18, 36), (13, 27), (15, 15), (25, 7), (39, 5), (49, 9), (54, 18), (52, 25), (48, 19), (43, 15), (35, 16), (28, 17), (25, 24), (23, 33)]),
           (33, 24, 25, 23), HAIR, (-0.05, 0.62, 0.95), edge=None)
    for pts, hw in (
        ([(19, 13), (14, 10 - shock), (11, 11 - 3 * shock)], (3.4, 2, 0.4)), ([(26, 9), (22, 5 - shock), (18, 4 - 2 * shock)], (3.4, 2, 0.4)),
        ([(33, 7), (32, 3 - shock), (35, 1 - shock)], (3, 1.8, 0.4)), ([(44, 8), (48, 4 - shock), (53, 5 - 2 * shock)], (3.4, 2, 0.4)),
        ([(52, 16), (56, 16 - shock), (58, 19 - 4 * shock)], (3, 1.8, 0.4)), ([(15, 22), (10, 22 - shock), (8, 25 - 5 * shock)], (3.4, 2, 0.4)),
    ):
        b.lock(pts, hw, HAIR)
    for pts, hw in (
        ([(31, 8), (26, 15), (27, 24)], (3, 3, 0.4)), ([(35, 7), (33, 15), (37, 23)], (3, 3, 0.4)),
        ([(40, 8), (44, 14), (42, 20)], (3, 2.8, 0.4)), ([(45, 10), (50, 16), (50, 25)], (3, 2.6, 0.4)),
        ([(24, 11), (20, 20), (22, 31)], (3.4, 3, 0.5)),
    ):
        b.lock(pts, hw, HAIR, HAIR[0], (0.25, 0.42))
    # 귀밑에 센 머리
    b.lock([(17, 26), (18, 32), (21, 38)], (2, 2.2, 0.4), HAIR, HAIR[0])
    for pts in ([(16, 27), (17, 32), (20, 36)], [(19, 27), (20, 31), (21, 34)]):
        b.line(pts, GREY[2])
    # 헤드셋
    for cx, cy, rx in ((16, 58, 5.4), (54, 58, 5)):
        b.form(disc(cx, cy, rx, 7), (cx, cy, 7, 8), NIGHT, (-0.4, 0.2, 0.7, 0.95))
        b.form(disc(cx, cy, 2.6, 3.6), (cx, cy, 4, 5), STEEL[:4], (-0.2, 0.5, 0.9), edge=NIGHT[0])
    b.line([(52, 64), (47, 68), (41, 67)], INK)
    b.grid(28, 65, [".kk.", "kNnk", "knnk", ".kk."], {"k": INK, "N": NIGHT[4], "n": NIGHT[2]})
    b.grid(43, 60, TAG, {"g": INK, "x": BLUE[1], "v": BLUE[0], "k": WHITE})
    # 이목구비
    for x, y, rows in (*GM_EYES[mood], *GM_BROWS[mood], GM_MOUTH[mood]):
        b.grid(x, y, rows, EYE)
    b.grid(29, 35, ["..2.", ".12.", ".1..", "1...", "14..", ".100"], EYE)
    if mood == "panic":
        for x, y in ((11, 27), (8, 38)):
            b.grid(x, y, ["..b..", "..b..", ".bbB.", "bwbbB", "bwbBB", "bbbBB", ".BBB."], EYE)
        b.grid(47, 33, ["..k..", ".kbk.", "kbbBk", "kwbBk", "kbBBk", ".kkk."], EYE)
    if mood == "smile":
        b.line([(33, 41), (32, 43), (32, 45)], SKIN[1])
    if mood == "sad":
        b.grid(41, 38, ["bb", "bB", "bB", "bB", "bB", "wbB", "wbB", ".B"], EYE)
    if mood == "resolve":
        b.line([(33, 27), (33, 29)], SKIN[1])
    return b.done()


# ---------------------------------------------------------------- 주모

JUMO_EYES: dict[str, list[Feat]] = {
    "normal": [
        (25, 27, ["...kkkkk...", ".kkKKKKKkk.", "kk1kkkkkKk.", "..kwKiqwwk.", "..vwKkkwww.", "..vwIkkxw..", "...vvIvv...", "...11111..."]),
        (41, 27, ["..kkkkk..", ".kKKKKKk.", ".kkkkkKkk", ".wKiqwwk.", ".wKkkwwv.", ".wIkkxv..", "..vIvv...", "..1111..."]),
    ],
    "last": [
        (25, 28, ["...........", "...kkkkk...", ".kkKKKKKkk.", "kk11...11k.", "k1........k", ".1.........", "...........", "..........."]),
        (41, 28, [".........", "..kkkk...", ".kKKKKkk.", ".k11..1kk", "k........", ".........", ".........", "........."]),
    ],
}
JUMO_BROWS: dict[str, list[Feat]] = {
    "normal": [(25, 22, ["...qqqqq..", ".qqKKKKKq.", "q........."]), (41, 22, ["..qqqq..", ".qKKKKq.", ".......q"])],
    "last": [(25, 23, ["....qqqqq.", "..qqKKKK..", "qq........"]), (41, 23, [".qqqq...", "..KKKqq.", "......qq"])],
}
JUMO_MOUTH: dict[str, Feat] = {
    "normal": (33, 40, ["t..........t", "tMMMMMMMMMMt", ".twwwwwwwwt.", ".tmwwwwwwmt.", "..tmOOOOmt..", "...tMMMMt...", "....1111...."]),
    "last": (34, 41, ["t........t", ".tt....tt.", "..tMMMMt..", "...oooo...", "...1111..."]),
}


def face_jumo(mood: str) -> Cv:
    b = Bust()
    # 쪽머리와 비녀
    b.form(disc(14, 44, 7, 7), (14, 43, 8, 8), HAIR, (0.05, 0.6, 0.92))
    b.line([(9, 40), (12, 45), (19, 46)], HAIR[0])
    b.lock([(3, 48), (11, 45)], (1.3, 1.3), BRASS, INK, base=2)
    b.form(disc(3.6, 48, 2.4, 2.4), (3, 47, 3, 3), RED, (0, 0.5, 0.9))
    b.form(area([(28, 40), (45, 42), (46, 62), (27, 62)], False), (34, 58, 14, 24), SKIN, FACE_CUTS,
           [(area([(24, 40), (48, 42), (47, 51), (42, 54), (34, 55), (26, 51)]), -1)])
    # 저고리
    robe = area([(2, 77), (4, 67), (11, 61), (21, 58), (28, 55), (45, 55), (51, 58), (60, 61), (66, 67), (69, 77)])
    b.form(robe, (28, 86, 42, 34), BRASS, (-0.5, 0.28, 0.86))
    for pts in ([(14, 62), (17, 67), (16, 73)], [(58, 63), (56, 68), (58, 73)], [(20, 62), (25, 67), (28, 73)]):
        b.line(pts, BRASS[1])
        b.line([(x + 1, y) for x, y in pts], BRASS[2])
    b.fill(area([(28, 54), (45, 54), (43, 60), (38, 65), (32, 60)], False), SKIN[2])
    b.fill(area([(28, 52), (45, 52), (43, 57), (37, 59), (30, 57)], False), SKIN[1])
    collar = [RED[0], ROSE[0], ROSE[1]]
    b.lock([(48, 54), (46, 61), (38, 70), (33, 77)], (2.6, 2.8, 3, 3), collar, INK)
    b.lock([(25, 55), (30, 62), (39, 70), (44, 77)], (2.8, 3, 3.2, 3.2), collar, INK)
    b.lock([(46, 54), (44, 60), (37, 67)], (1.2, 1.2, 1), IVORY[1:], RED[0], base=2)
    b.lock([(28, 55), (32, 61), (38, 67)], (1.3, 1.3, 1.2), IVORY[1:], RED[0], base=2)
    b.lock([(43, 68), (48, 72), (50, 77)], (2, 2.4, 2.4), collar, INK)
    # 얼굴
    face = area([(21, 28), (23, 16), (34, 11), (46, 14), (50, 24), (50, 31), (51.6, 37), (48.6, 44.4), (42, 50), (35, 50.6), (26.4, 46.8), (20.8, 38)])
    b.form(area([(17, 28), (21, 27), (24, 34), (22, 39), (18, 37)]), (21, 33, 5, 8), SKIN, FACE_CUTS, edge=SKIN[0])
    b.line([(19, 30), (21, 31), (20, 35)], SKIN[1])
    b.form(face, (34, 30, 21, 26), SKIN, (-0.7, -0.35, 0.05, 0.8),
           [(area([(20, 10), (52, 10), (53, 25), (46, 20), (39, 17), (30, 20), (24, 28), (22, 36), (19, 36)]), -1)], edge=SKIN[0])
    # 가르마 탄 머리
    b.form(area([(19, 35), (16, 26), (20, 14), (30, 9), (38, 9), (38, 15), (31, 19), (26, 24), (23, 30)]), (28, 22, 14, 18), HAIR, (0, 0.55, 0.93), edge=SKIN[1])
    b.form(area([(37, 9), (46, 10), (54, 18), (52, 29), (49, 23), (44, 18), (39, 15)]), (42, 22, 14, 18), HAIR, (0, 0.55, 0.93), edge=SKIN[1])
    for pts in ([(35, 12), (27, 17), (21, 27)], [(33, 11), (24, 16), (18, 26)], [(40, 12), (47, 16), (51, 24)]):
        b.line(pts, HAIR[0])
    b.line([(20, 33), (22, 38), (21, 41)], HAIR[1])
    # 머릿수건
    cloth = area([(17, 31), (12, 25), (13, 15), (20, 7), (31, 4), (42, 5), (51, 10), (55, 18), (54, 23), (47, 17), (38, 14), (29, 16), (22, 22)])
    b.lock([(14, 30), (9, 34), (5, 38)], (2.2, 2.8, 0.8), IVORY, INK, base=2)
    b.lock([(14, 29), (8, 28), (3, 30)], (2.2, 2.8, 0.8), IVORY, INK, base=2)
    b.form(cloth, (30, 22, 27, 21), IVORY, (-0.2, 0.3, 0.66))
    for pts in ([(16, 23), (20, 14), (28, 8)], [(20, 19), (27, 12), (36, 8)], [(42, 8), (48, 11), (52, 16)]):
        b.line(pts, IVORY[1])
    # 수건 끝단의 푸른 줄
    b.line([(18, 27), (23, 19), (30, 14), (38, 12), (47, 15), (54, 21)], BLUE[2])
    b.form(disc(15, 29, 3.4, 3.8), (15, 29, 4, 4), IVORY, (-0.2, 0.32, 0.8))
    b.line([(14, 27), (15, 29), (14, 31)], IVORY[1])
    # 이목구비
    b.grid(23, 37, [".OOOO..", "OOOOOO.", ".OOOO.."], EYE).grid(46, 37, [".OOO", "OOOO", ".OO."], EYE)
    b.line([(33, 47), (38, 48), (43, 47)], SKIN[1])
    for x, y, rows in (*JUMO_EYES[mood], *JUMO_BROWS[mood], JUMO_MOUTH[mood]):
        b.grid(x, y, rows, EYE)
    b.grid(38, 34, ["..1.", "...1", "4..1", "001."], EYE)
    return b.done()


# ---------------------------------------------------------------- 대장장이

SMITH_EYES: dict[str, list[Feat]] = {
    "normal": [
        (24, 28, ["...........", "..kkkkkkk..", ".kKKKKKKKkk", "..wwKiqwwk.", "..vwKkkww..", "...0vv0....", "..0....0..."]),
        (41, 28, [".........", ".kkkkkk..", "kKKKKKkk.", ".wKiqwk..", ".wKkkw...", "..0vv0...", "........."]),
    ],
    "last": [
        (24, 28, ["...........", "...kkkkk...", ".kkKKKKKkk.", "kkwwKiqwwkk", "..vwKkkxw..", "...00000...", "..........."]),
        (41, 28, [".........", "..kkkk...", ".kKKKKkk.", "kwKiqwwkk", ".wKkkxv..", "..0000...", "........."]),
    ],
}
SMITH_BROWS: dict[str, list[Feat]] = {
    "normal": [(23, 23, [".qqqq.......", "qqqqqqqqq...", "KKKKKqqqqqq.", "...KKKKKKKqq", ".......KKKK."]), (40, 23, [".....qqqq", "..qqqqqqq", "qqqqqKKKK", "qKKKKK...", ".KK......"])],
    "last": [(23, 21, ["....qqqqq...", "..qqqqqqqqq.", ".qqqKKKKKKKq", "qqKK........", "............"]), (41, 21, ["..qqqq...", ".qqqqqqq.", "qKKKKKqqq", "......KKq", "........."])],
}


def face_smith(mood: str) -> Cv:
    b = Bust()
    cuts = (-0.55, -0.12, 0.25, 0.84)
    # 떡 벌어진 맨어깨
    b.form(area([(0, 77), (1, 66), (8, 59), (20, 56), (28, 51), (46, 51), (53, 56), (63, 59), (70, 66), (71, 77)]), (24, 78, 44, 28), TAN, cuts)
    b.form(area([(0, 78), (0, 68), (4, 62), (9, 60), (13, 66), (13, 78)]), (6, 70, 11, 12), TAN, cuts, edge=TAN[0])
    b.form(area([(60, 78), (60, 67), (64, 62), (68, 63), (71, 69), (71, 78)]), (65, 71, 11, 12), TAN, cuts, edge=TAN[0])
    # 가죽 앞치마
    b.form(area([(20, 78), (22, 68), (31, 66), (44, 66), (52, 68), (53, 78)], False), (32, 78, 24, 18), DIRT, (-0.4, 0.1, 0.55, 0.93, 1.1))
    for pts in ([(17, 56), (19, 63), (24, 70)], [(57, 57), (56, 63), (51, 70)]):
        b.lock(pts, (2.2, 2.2, 2.4), DIRT[1:5], INK)
    for x, y in ((24, 69), (51, 69)):
        b.grid(x - 1, y - 1, ["zy", "yx"], dict(zip("xyz", BRASS[1:])))
    b.line([(24, 72), (37, 71), (50, 72)], DIRT[0], smooth=False)
    # 목에 두른 수건
    b.fill(area([(25, 50), (49, 50), (49, 65), (25, 65)], False), HAIR[0])
    b.lock([(22, 54), (27, 61), (37, 65), (47, 61), (51, 54)], (3, 3.4, 3.4, 3.2, 2.6), IVORY, INK, base=2)
    b.lock([(29, 62), (26, 68), (27, 74)], (3, 3, 2.6), IVORY, INK, base=2)
    b.line([(26, 65), (25, 70), (26, 73)], IVORY[1])
    # 얼굴
    face = area([(20, 27), (22, 15), (33, 10), (46, 13), (51, 23), (50, 29), (53, 35), (51, 43), (46, 50), (38, 53), (30, 51), (23, 46), (20, 37)])
    b.form(area([(15, 28), (20, 26), (24, 34), (22, 41), (17, 39)]), (20, 34, 6, 8), TAN, cuts, edge=TAN[0])
    b.line([(17, 31), (20, 32), (19, 36)], TAN[1])
    b.form(face, (35, 30, 21, 27), TAN, cuts, edge=TAN[0])
    # 수염
    beard = area([(20, 34), (24, 40), (29, 41), (34, 39), (42, 39), (48, 40), (52, 36), (54, 43), (51, 52), (45, 57), (37, 59), (28, 56), (21, 49), (18, 40)])
    b.form(beard, (33, 42, 22, 22), HAIR, (0.1, 0.72, 0.97), edge=None)
    for pts, w in (([(21, 40), (22, 47), (27, 55)], 2.4), ([(51, 40), (51, 47), (48, 55)], 2), ([(26, 46), (28, 52), (33, 60)], 2.6),
                   ([(47, 46), (46, 52), (42, 59)], 2.2), ([(32, 49), (34, 55), (38, 62)], 2.6), ([(41, 49), (41, 55), (39, 61)], 2.2)):
        b.lock(pts, (w, w, 0.4), HAIR, None, (0.2, 0.5))
    for pts in ([(24, 44), (27, 51), (32, 57)], [(30, 47), (32, 53), (37, 59)], [(44, 47), (43, 53), (40, 58)], [(49, 43), (48, 49), (45, 54)]):
        b.line(pts, HAIR[0])
    # 상투와 머리띠
    b.form(area([(18, 34), (16, 24), (19, 13), (29, 8), (42, 8), (51, 14), (54, 23), (52, 28), (49, 21), (42, 17), (31, 18), (24, 23), (21, 32)]),
           (32, 20, 20, 18), HAIR, (0, 0.6, 0.93), edge=TAN[1])
    for pts in ([(33, 8), (25, 13), (19, 24)], [(35, 8), (32, 13), (29, 18)], [(38, 8), (44, 12), (49, 20)]):
        b.line(pts, HAIR[0])
    b.form(area([(31, 9), (28, 5), (31, 1.4), (38, 1.4), (41, 5), (38, 9)]), (34, 5, 7, 6), HAIR, (0, 0.55, 0.9))
    b.lock([(31, 9), (35, 10), (39, 9)], (1, 1, 1), RED, INK, base=2)
    b.lock([(16, 24), (22, 18), (34, 15), (46, 16), (54, 22)], (2.3, 2.6, 2.8, 2.6, 2.2), RED[:3], INK)
    b.lock([(16, 24), (10, 26), (6, 31)], (2, 2.2, 0.8), RED[:3], INK)
    b.lock([(16, 23), (10, 21), (5, 23)], (2, 2, 0.8), RED[:3], INK)
    # 이목구비
    for x, y, rows in (*SMITH_EYES[mood], *SMITH_BROWS[mood]):
        b.grid(x, y, rows, {**EYE, "0": TAN[1]})
    b.grid(37, 31, ["...1..", "...21.", "..3321", ".33332", "123332", ".00100"], dict(zip("01234", TAN)))
    # 콧수염과 입
    b.lock([(38, 39), (32, 40), (26, 45)], (1.6, 2.4, 0.6), HAIR, HAIR[0], (0.2, 0.5))
    b.lock([(40, 39), (45, 40), (50, 44)], (1.6, 2.2, 0.6), HAIR, HAIR[0], (0.2, 0.5))
    if mood == "last":
        b.grid(33, 42, ["t.........t", "tkkkkkkkkkt", ".twwwwwwwt.", "..tmOOOmt..", "...ttttt..."], EYE)
    else:
        b.grid(34, 43, [".ttttttt.", "t.......t"], EYE)
        b.line([(37, 25), (37, 28)], TAN[1])
    b.grid(22, 35, ["...DD", ".DDD.", "DDD..", ".D..."], EYE)
    b.grid(42, 20, [".DDDD", "DDD.."], EYE)
    return b.done()


# ---------------------------------------------------------------- 훈장

TEACHER_EYES: dict[str, list[Feat]] = {
    "normal": [
        (25, 32, ["..kkkkk....", ".kKKKKKkkk.", "k.wwKiqwwkk", "..wwKkkwwv.", "..vwIkkxw..", "...vvvvv...", "...11111..."]),
        (41, 32, ["...kkkk..", ".kkKKKKk.", "kwwKiqwwk", ".wwKkkwv.", ".vwIkkw..", "..vvvv...", "..1111..."]),
    ],
    "last": [
        (24, 32, ["....kkkkk...", "..kkkkkkkkk.", ".kkk.....kkk", "kk.........k", ".....111....", "...11...11.."]),
        (41, 32, ["...kkkk..", ".kkkkkkk.", "kkk...kkk", "k.......k", "...111...", ".11...1.."]),
    ],
}


def face_teacher(mood: str) -> Cv:
    b = Bust()
    b.form(area([(28, 44), (45, 44), (46, 64), (27, 64)], False), (34, 60, 14, 24), SKIN, FACE_CUTS, [(area([(24, 42), (48, 42), (47, 60), (26, 60)], False), -1)])
    robe = area([(2, 78), (4, 68), (11, 63), (22, 60), (28, 57), (45, 57), (52, 60), (60, 63), (66, 68), (69, 78)])
    b.form(robe, (28, 88, 42, 34), STEEL, (-0.9, -0.3, 0.3, 0.9))
    for pts in ([(14, 64), (16, 69), (14, 75)], [(59, 65), (57, 70), (59, 75)]):
        b.line(pts, STEEL[2])
    band = [HAIR[0], HAIR[1], HAIR[2]]
    b.lock([(48, 56), (45, 63), (39, 72), (36, 78)], (2.8, 3, 3, 3), band, INK)
    b.lock([(25, 57), (30, 64), (37, 72), (41, 78)], (2.8, 3, 3.2, 3.2), band, INK)
    b.lock([(46, 56), (43, 62), (38, 69)], (1.2, 1.2, 1), IVORY[1:], HAIR[0], base=2)
    b.lock([(28, 57), (32, 63), (38, 70)], (1.2, 1.2, 1), IVORY[1:], HAIR[0], base=2)
    # 얼굴
    face = area([(22, 30), (23, 20), (34, 15), (45, 18), (49, 27), (48, 33), (50, 38), (47, 45), (43, 51), (38, 54), (32, 52), (26, 47), (22, 39)])
    b.form(area([(16, 30), (21, 29), (24, 36), (22, 44), (18, 42)]), (21, 36, 6, 9), SKIN, FACE_CUTS, edge=SKIN[0])
    b.line([(18, 33), (21, 34), (20, 39)], SKIN[1])
    b.form(face, (35, 34, 20, 26), SKIN, (-0.6, -0.22, 0.15, 0.84),
           [(area([(20, 18), (52, 18), (52, 27), (44, 25), (32, 25), (25, 28), (22, 34)]), -1)], edge=SKIN[0])
    b.line([(29, 28), (36, 27), (44, 28)], SKIN[2]).line([(27, 41), (29, 44), (28, 47)], SKIN[2])
    # 귀밑머리
    b.lock([(22, 27), (21, 33), (23, 38)], (2.4, 2, 0.4), IVORY, SKIN[1], base=1)
    # 흰 수염
    b.form(area([(26, 46), (31, 48), (37, 47), (43, 47), (48, 44), (48, 54), (44, 64), (39, 71), (35, 70), (30, 62), (26, 54)]),
           (34, 54, 16, 22), IVORY, (-0.4, 0.2, 0.75), edge=IVORY[0])
    for pts, w in (([(29, 49), (29, 57), (33, 66)], 2), ([(34, 50), (35, 60), (38, 72)], 2.4), ([(40, 50), (41, 58), (40, 68)], 2.2), ([(45, 48), (46, 54), (44, 62)], 1.8)):
        b.lock(pts, (w, w, 0.4), IVORY, IVORY[1], base=2)
    # 정자관: 말총으로 짠 검은 관. 두 층이 저마다 山 모양으로 굽는다
    hat = [INK, HAIR[0], HAIR[1], HAIR[2]]
    b.form(area([(22, 15), (21, 9), (18, 3), (24, 5.4), (30, 5), (35, 0.8), (40, 5), (46, 5.4), (52, 3), (49, 9), (48, 15)]), (33, 14, 20, 14), hat, (-0.4, 0.45, 0.95))
    outer = area([(18, 28), (17, 21), (13, 14), (7, 10), (16, 12.6), (26, 13), (35, 7.4), (44, 13), (53, 12.6), (62, 10), (57, 15), (54, 21), (53, 27), (44, 24), (31, 24)])
    b.form(outer, (32, 24, 28, 18), hat, (-0.3, 0.3, 0.9))
    mesh = outer & (YY < 23) & ((XX + YY) % 4 == 0) & (YY % 2 == 0)
    b.fill(b.m(mesh), INK)
    b.line([(8, 10), (16, 12.6), (26, 13), (35, 7.6), (44, 13), (53, 12.6), (61, 10)], HAIR[2])
    b.line([(35, 9), (35, 23)], INK)
    b.lock([(18, 27), (31, 23.4), (44, 23.6), (53, 27)], (1.5, 1.5, 1.5, 1.5), HAIR[:3], INK)
    # 이목구비
    for x, y, rows in TEACHER_EYES[mood]:
        b.grid(x, y, rows, EYE)
    b.grid(38, 37, ["..1.", "...1", "...1", "3..1", "1001"], EYE)
    if mood == "last":
        brows = [(36, 30), (30, 27.4), (24, 30), (20, 38)], [(43, 30), (47, 27.6), (50, 30.5), (51.4, 35)]
        stache = [(38, 44), (31, 45), (26, 45), (22, 42)], [(40, 44), (45, 45), (48, 44), (50.4, 41.6)]
        b.grid(24, 38, [".OOOO.", "OOOOO.", ".OO..."], EYE).grid(46, 38, [".OOO", "OOOO", "..OO"], EYE)
    else:
        brows = [(37, 31.4), (31, 29), (25, 28.4), (20, 33)], [(42, 31.4), (46, 29), (49.6, 28.6), (50.6, 32)]
        stache = [(38, 44), (32, 45), (27, 51), (26, 58)], [(40, 44), (45, 45), (48, 50), (49, 56)]
        b.line([(38, 29), (38, 32)], SKIN[1]).line([(40, 29), (40, 32)], SKIN[1])
    b.lock(brows[0], (1.2, 1.8, 1.7, 0.4), IVORY[1:], SKIN[0], base=2)
    b.lock(brows[1], (1.2, 1.7, 1.4, 0.4), IVORY[1:], SKIN[0], base=2)
    b.lock(stache[0], (1.3, 2, 1.5, 0.4), IVORY, IVORY[0], base=2)
    b.lock(stache[1], (1.3, 1.8, 1.4, 0.4), IVORY, IVORY[0], base=2)
    b.grid(34, 47, ["tkkkkkkkt", ".kwwwwwk.", ".tmOOOmt.", "..ttttt.."] if mood == "last" else ["..ttttt..", ".t.....t."], EYE)
    return b.done()


# ---------------------------------------------------------------- 문지기

GUARD_EYES: dict[str, list[Feat]] = {
    "normal": [
        (25, 28, ["..kkkkkkk..", ".kKKKKKKKk.", "kkwwKiqwwk.", "..vwKkkwww.", "..vwIkkxw..", "...vvIvv...", "...11111..."]),
        (41, 28, [".kkkkkk..", "kKKKKKKk.", ".wKiqwwk.", ".wKkkwwv.", ".wIkkxv..", "..vIvv...", "..1111..."]),
    ],
    "last": [
        (25, 28, ["...kkkkkk..", ".kkKKKKKKk.", "kkwwKiqwwkk", "..wwKkkwwv.", "...wIIkw...", "...11111...", "..........."]),
        (41, 28, ["..kkkkk..", ".kKKKKKk.", "kwKiqwwkk", ".wKkkwwv.", "..IIkw...", "..1111...", "........."]),
    ],
}


def face_guard(mood: str) -> Cv:
    b = Bust()
    b.form(area([(28, 40), (45, 42), (47, 62), (26, 62)], False), (34, 58, 14, 24), SKIN, FACE_CUTS,
           [(area([(24, 40), (48, 42), (48, 52), (43, 56), (34, 57), (25, 52)]), -1)])
    # 소매와 더그레
    b.form(area([(1, 78), (2, 67), (9, 61), (20, 57), (28, 54), (46, 54), (52, 57), (60, 61), (66, 67), (68, 78)]), (26, 84, 42, 32), RED[:3], (-0.3, 0.55))
    b.form(area([(12, 78), (13, 66), (16, 60), (22, 56), (28, 54), (46, 54), (52, 57), (56, 61), (58, 67), (58, 78)]), (30, 82, 30, 32), BLUE, (-0.3, 0.3, 0.8, 1.1))
    for pts in ([(20, 61), (22, 68), (21, 74)], [(53, 62), (52, 68), (53, 74)]):
        b.line(pts, BLUE[0])
    b.fill(area([(28, 54), (46, 54), (43, 60), (39, 66), (33, 60)], False), SKIN[2])
    b.fill(area([(28, 52), (46, 52), (43, 57), (37, 60), (30, 57)], False), SKIN[1])
    b.lock([(47, 54), (45, 61), (39, 69), (36, 77)], (2, 2.2, 2.4, 2.4), IVORY, INK, base=2)
    b.lock([(26, 54), (30, 61), (37, 69), (42, 77)], (2.2, 2.4, 2.6, 2.6), IVORY, INK, base=2)
    # 얼굴
    face = area([(21, 27), (23, 15), (34, 10), (46, 14), (50, 24), (49, 30), (51, 36), (50, 43), (46, 49), (39, 52), (32, 51), (25, 46), (21, 37)])
    b.form(area([(16, 28), (21, 27), (24, 34), (22, 40), (18, 38)]), (21, 34, 5, 8), SKIN, FACE_CUTS, edge=SKIN[0])
    b.line([(18, 31), (21, 32), (20, 36)], SKIN[1])
    b.form(face, (35, 32, 20, 27), SKIN, (-0.6, -0.22, 0.15, 0.84),
           [(area([(18, 10), (54, 10), (54, 24), (45, 27), (32, 27), (24, 25), (18, 25)]), -1)], edge=SKIN[0])
    b.form(area([(18, 32), (16, 20), (24, 16), (26, 24), (23, 33)]), (20, 24, 8, 12), HAIR, (0.1, 0.7, 0.95), edge=SKIN[1])
    b.form(area([(47, 18), (52, 18), (52, 28), (50, 27)]), (50, 22, 5, 8), HAIR, (0.3, 0.9, 1.1), edge=None)
    # 벙거지
    b.form(area([(17, 16), (19, 8), (26, 3), (36, 2), (46, 3), (52, 8), (54, 17), (36, 21)]), (32, 12, 21, 13), HAIR, (0.05, 0.62, 0.93))
    b.form(area([(5, 16), (18, 13), (36, 15), (52, 14), (62, 17), (58, 21), (47, 24), (35, 24), (21, 22), (9, 20)]), (30, 24, 38, 12), HAIR, (-0.1, 0.55, 0.9))
    b.lock([(18, 14), (27, 17), (37, 18), (47, 17), (53, 14)], (1.4,) * 5, BRASS, INK, base=2)
    b.form(disc(38, 11, 3.4, 3.4), (38, 11, 4, 4), BRASS, (-0.1, 0.4, 0.8))
    b.grid(37, 10, ["RR", "Rr"], {"R": RED[2], "r": RED[1]})
    b.lock([(35, 4), (26, 3), (17, 7), (11, 15)], (1.4, 2, 2.4, 0.8), RED, INK, (0.3, 0.6))
    # 끈
    for x, y in ((20, 26), (20, 30), (20, 34), (20, 38), (21, 42), (23, 46), (26, 50), (30, 53), (34, 55), (38, 56)):
        b.grid(x - 1, y - 1, [".kk.", "kYyk", "kyxk", ".kk."], {"k": INK, "Y": BRASS[3], "y": BRASS[2], "x": BRASS[1]})
    # 이목구비
    last = mood == "last"
    for x, y, rows in GUARD_EYES[mood]:
        b.grid(x, y + 2, rows, EYE)
    if last:
        b.grid(24, 26, ["....qqqqq..", "..qKKKKKKq.", ".qKK......."], EYE).grid(41, 26, [".qqqqq..", "qKKKKKq.", ".....KKq"], EYE)
        b.grid(24, 38, [".OOOO", "OOOO.", ".OO.."], EYE).grid(47, 38, [".OO", "OOO", ".O."], EYE)
    else:
        b.grid(24, 26, ["qqqqqqqqq..", "KKKKKKKKKqq", "......KKKK."], EYE).grid(41, 26, [".qqqqqqq", "qqKKKKKK", "KKK....."], EYE)
    b.grid(38, 35, ["..1.", "...1", "4..1", "3..1", "1001"], EYE)
    b.lock([(39, 42), (34, 42), (30, 44 + 2 * (not last))], (0.7, 1.3, 0.4), HAIR, None, base=1)
    b.lock([(41, 42), (45, 42), (48, 44 + 2 * (not last))], (0.7, 1.2, 0.4), HAIR, None, base=1)
    b.grid(34, 43, ["k........k", ".kkkkkkkk.", ".kwwwwwwk.", "..kmOOmk..", "...kkkk..."] if last else ["..........", ".tttttttt.", "..........", "...1111..."], EYE)
    b.lock([(39, 50), (39, 55)], (1.8, 0.5), HAIR, None, base=1)
    # 창
    b.lock([(67, 20), (66, 78)], (1.3, 1.3), DIRT[1:4], INK)
    b.form(area([(67, 1), (70, 8), (69, 16), (65, 16), (64, 8)], False), (66, 9, 5, 12), STEEL, (-0.6, -0.1, 0.4, 0.8))
    b.line([(67, 2), (67, 15)], STEEL[1])
    b.lock([(67, 18), (66, 22), (64, 27)], (2, 3, 1.4), RED, INK, base=2)
    b.lock([(65, 17), (69, 17)], (1.2, 1.2), BRASS, INK, base=2)
    return b.done()


# ---------------------------------------------------------------- 지도용 그림

N = 48
REST, INHALE, WAVE = 0, 1, 2
LEG = {
    **BASE, "W": WHITE, **dict(zip("5678", IVORY)), **dict(zip("asdfg", STEEL)), **dict(zip("wxyz", BRASS)),
    **dict(zip("hijU", RED)), **dict(zip("tTcC", DIRT[:4])), **dict(zip("bnmB", BLUE)), **dict(zip("!@#$", PAL["paper"])),
    **dict(zip("GHIJ", TEAL)), **dict(zip("lLoO", LACQ)), "V": ROSE[0], "R": ROSE[1], "S": ROSE[2], "D": ROCK[4],
}


def p(rows: Sequence[str], x: int, y: int, tones: str = "", line: str | None = INK) -> Cv:
    """부위 하나. tones를 주면 A B C(소매 밝음·중간·어두움) E(소맷부리)를 그 글자로 바꾼다"""
    w = max(len(r) for r in rows)
    table = str.maketrans(dict(zip("ABCE", tones)))
    return part([r.ljust(w, ".").translate(table) for r in rows], x, y, LEG, line)


ARM_DOWN = ["ABB.", "ABBC", "ABBC", "ABBC", "BBCC", "EEEE", "3443", "2332"]
ARM_OUT = ["...AAB", "..AABB", ".AABBC", "EEBBC.", "344C..", "443...", "332..."]
ARM_UP = ["....344", "....443", "....332", "....EEE", "...ABC.", "..ABBC.", ".ABBC..", "ABBC...", "BBC...."]


def turn(rows: Sequence[str]) -> list[str]:
    w = max(len(r) for r in rows)
    return [r.ljust(w, ".")[::-1] for r in rows]


def legs(cloth: tuple[str, str], boot: tuple[str, str, str], top: int = 35, wrap: str | None = None, pigeon: bool = False) -> list[Cv]:
    """정면으로 나란히 선 두 다리"""
    out = []
    for x, toe in ((18, -1), (25, 1)):
        c = Cv(N, N).rect(x, top, 5, 6, LEG[cloth[0]]).rect(x + 3, top, 2, 6, LEG[cloth[1]])
        if wrap:
            for y in range(top + 2, 41):
                c.rect(x, y, 5, 1, LEG[wrap[(y - top) % 2]])
        c.rect(x, 40, 5, 4, LEG[boot[1]]).rect(x, 40, 4, 1, LEG[boot[0]]).rect(x + 4, 40, 1, 4, LEG[boot[2]]).rect(x, 43, 5, 1, LEG[boot[2]])
        k = -toe if pigeon else toe
        c.rect(x + (5 if k > 0 else -1), 42, 1, 2, LEG[boot[2] if k > 0 else boot[1]])
        out.append(c.outline())
    return out


def toes(a: str, b: str) -> list[Cv]:
    """치마나 도포 밑으로 나온 신발 코"""
    return [Cv(N, N).rect(x, 42, 5, 2, LEG[a]).rect(x, 43, 5, 1, LEG[b]).outline() for x in (18, 25)]


# 문지기
G_HAT = [
    "........jUUj...........",
    ".......jjqqijQ.........",
    "......jieeqqqqQ........",
    "......jerreqqqqQ.......",
    ".....qereqqzzqqQQ......",
    ".....qeeqqqyxqqQQ......",
    ".....zzzyyyyyyyxx......",
    "..reeeezzyyyyxxqqqqQ...",
    "reeeeeqqqqqqqqqqqqqQQQQ",
    ".QqqqqqqqqqqqQQQQQQQQQ.",
]
G_FACE = [
    ".qQ112222211Qq.",
    ".q3KKK333KKK2Q.",
    ".344KW444WK332.",
    ".344KK444KK322.",
    ".234444244332..",
    "..24qqqqqq32...",
    "..2444114332...",
    "...2344332.....",
]
G_VEST = [
    "...mm84448nn...",
    "..mBmm848nnnb..",
    ".mBmmm87nnnnnb.",
    ".mBmmmn8nnnnbb.",
    ".mBmmmnnnnnnbb.",
    ".mmmmmnnnnnnbb.",
    ".xyyyyzzzyyxxw.",
    ".wxxxxyyyxxwww.",
    ".mBmmmbnnnnnbb.",
    "mBmmmnbnnnnnnbb",
    "mBmmmnbnnnnnnbb",
    "mBmmmn.bnnnnnbb",
    "mmmmnn.bnnnnnbb",
    ".nnnnb..bnnbbb.",
]
SPEAR = ["..g..", ".gfd.", ".gfd.", "ggfds", "ggfds", "ggfds", ".gfd.", "xyzyw", ".jij.", "jjiih", ".jiih", "..ih."]


def spear(x: int, y: int) -> Cv:
    c = Cv(N, N).rect(x + 1, y + 7, 1, 44 - y - 7, LEG["C"]).rect(x + 2, y + 7, 1, 44 - y - 7, LEG["T"]).outline()
    c.paste(p(SPEAR, x, y), 0, 0)
    return c


def npc_guard(f: int) -> Cv:
    d = 1 if f == INHALE else 0
    red = "jiiq"
    free = p(ARM_UP, 29, 17, red) if f == WAVE else p(turn(ARM_DOWN), 30, 25 + d, "hiiq")
    return stack(*legs(("7", "6"), ("e", "q", "Q")), p(G_VEST, 17, 23 + d), free, spear(9, 3 + d), p(ARM_OUT, 10, 25 + d, red),
                 p(G_FACE, 17, 15 + d), p(G_HAT, 13, 5 + d))


# 주모
J_HEAD = [
    "....8888777....",
    "..88888877766..",
    ".8878888877766.",
    ".8788888777766.",
    "888788877777665",
    "88mmmmmmmmnnn65",
    "8mqqqq2qqqqqnn5",
    ".qeqq23433qqqQ.",
    ".qeq2344433qqQ.",
    ".qq344444433qQ.",
    ".q3KKK444KKK3Q.",
    ".234KW444WK432.",
    ".2S4KK444KK4S2.",
    "..3SSh434hSS3..",
    "...344hhh443...",
    "....2344332....",
]
J_BODY = [
    ".....zh8338hy.....",
    "....zzyh88hyyx....",
    "...zzyyyhhyyyxx...",
    "...zzyyyhjyyyxx...",
    "...zyyyyhjhyyxx...",
    "...777777jh7766...",
    "...VV888h7hh6hh...",
    "..VRV888h7h76hhh..",
    "..VRV8888hh766hhh.",
    ".VRVV88887h766hhh.",
    ".VRVV888877766hhh.",
    ".VRVVV88877766hhhh",
    "VRRVVV88777766hhhh",
    "VRVVVV88777766hhhh",
    "VRVVVVV877766hhhhh",
    "VRVVVVhVVhhhhhhhhh",
    "VVVVhVVVhhhhhhhhhh",
    ".hhhhhhhhhhhhhhhh.",
]
LADLE = ["..$$$#..", ".$tttt#.", "$tttTTt@", "$#tttt@!", ".##@@@!.", "..@@!!..", "...cT...", "...cT...", "...cT...", "...cT...", "...cT...", "...cT...", "...Tt..."]
BUN = [".qqe.", "qeeqq", "zzqqQ", "jqqQQ", ".QQQ."]


def npc_jumo(f: int) -> Cv:
    d = 1 if f == INHALE else 0
    sleeve = "zyxi"
    head = list(J_HEAD)
    if f == WAVE:
        head[13:] = ["..3SShhhhhSS3..", "...34hWWWh43...", "....23hhh32...."]
        near = [p(LADLE, 31, 5), p(ARM_UP, 29, 16, sleeve)]
    else:
        near = [p(LADLE, 32, 18 + d), p(turn(ARM_OUT), 31, 25 + d, "yyxi")]
    return stack(*toes("8", "6"), p(BUN, 13, 19 + d), p(["78.", "787", ".76"], 14, 14 + d), p(J_BODY, 15, 24), *near,
                 p(ARM_DOWN, 14, 25 + d, sleeve), p(head, 17, 8 + d))


# 대장장이
S_HEAD = [
    "......qeqQ.....",
    ".....qerqqQ....",
    "......UjiQ.....",
    "....qqeqqqQQ...",
    "..qeerqqqqqQQ..",
    ".qeerqqqqqqqQQ.",
    ".UUjjjjjjiiihh.",
    "Ujjjjjjiiiiihhh",
    ".q23333333322Q.",
    ".qKKKK333KKKKQ.",
    ".223WK343KW221.",
    ".q2333232322Qq.",
    ".qe3eeeQeee2QQ.",
    ".qeerqqQqqeqQQ.",
    ".qeqqqhhhqqqQQ.",
    "..qeqerqqeqQQ..",
    "..qqeqqeqqqQQ..",
    "...qqeqqeqQQ...",
    "....QqqqqQQ....",
    "......QqQ......",
]
S_BODY = [
    "..3CT34443cTt2..",
    ".34cT78877cTt32.",
    ".34CTT777TTTt32.",
    ".34CccTTTTTTt32.",
    "..CCcccTTTTtt2..",
    "..CcccTTTTTtt...",
    "..oooLLLLLlll...",
    "..CCcccTTTTtt...",
    "..CcccTTTTTtt...",
    "..CcczxTTTTtt...",
    "..CccccTTTTtt...",
    "..CcccTTTTTtt...",
    "..ccccTTTTttt...",
    "..tttttttttt....",
]
S_ARM = ["3443.", "34433", "34432", "34432", "23321", "qeqqQ", "3443.", "2332."]
S_ARM_OUT = ["...3443", "..34433", ".344332", "qe4332.", "3442...", "443....", "332...."]
S_ARM_UP = ["....344.", "....443.", "....332.", "....qeqQ", "...3443.", "..34432.", ".34432..", "34432...", "3432...."]
HAMMER = ["dfggfffds", "dffffffds", "sddddddsa", "assssssaa", "...cT....", "...cT....", "...cT....", "...cT....", "...cT....", "...cT....", "...cT....", "...Tt...."]


def npc_smith(f: int) -> Cv:
    d = 1 if f == INHALE else 0
    if f == WAVE:
        near = [p(HAMMER, 30, 6), p(S_ARM_UP, 29, 16)]
    else:
        near = [p(HAMMER, 31, 18 + d), p(turn(S_ARM_OUT), 30, 24 + d)]
    return stack(*legs(("e", "q"), ("e", "q", "Q")), p(S_BODY, 16, 23 + d), *near, p(S_ARM, 14, 24 + d),
                 p(["..ji", "jjii", ".iih", "ji.."], 13, 11 + d), p(S_HEAD, 17, 5 + d))


# 훈장
T_HAT = [
    "..........q..........",
    "......q..qeq..Q......",
    "......qeeeqqqQQ......",
    "......qeeqKqqQQ......",
    ".q....qeKKrKKQQ....Q.",
    ".eq..KKKqrqqKKKK..QQ.",
    "..eeeeeqrqqqqqqqQQQ..",
    "..qeKeKeqqKqKqQKQQQ..",
    "...eeKeKqKqKqQKQQQ...",
    "...rrrreeeeeeeqqqq...",
    "...QQQQQQQQQQQQQQQ...",
]
T_FACE = [
    ".71233333332176",
    ".18888333888716",
    ".28733333337762.",
    ".23KKK444KKK32.",
    ".234K44444K332.",
    ".2344443443322.",
    "..788888888776.",
    "..788hhhh88776.",
    "..778888887776.",
    "...7887888766..",
    "...7788787766..",
    "....78878766...",
    "....7788776....",
    ".....78876.....",
    "......776......",
]
ROBE = str.maketrans({"8": "g", "7": "f", "6": "d", "5": "s", "j": "q", "h": "Q", "g": "Q"})
CLASP = [
    "..ggf....fdd..",
    ".gggff..ffddd.",
    "ggfffffffffdds",
    "ggffffQqfffdds",
    "gfffffQqffffds",
    "qqqqqqQqqqqqqQ",
    "..dds....sss..",
]
FINGER = ["......4..", "......4..", ".....344.", ".....443.", "....qqqqQ", "...gfffds", "..ggffdds", ".ggffdds.", "ggffdds..", "gffdds...", "fdd......"]
BOOK = ["mmmmmmm", "mB888mn", "mB8Q8mn", "mB8Q8mn", "mB888mn", "mBmmmnn", "nnnnnnn", "8787878"]


def npc_teacher(f: int) -> Cv:
    d = 1 if f == INHALE else 0
    body = p([r.translate(ROBE) for r in T_BODY_F[0]], 15, 24)
    if f == WAVE:
        arms = [p(FINGER, 28, 17), p([r.translate(ROBE) for r in T_SLEEVE_L], 14, 25), p(BOOK, 12, 30), p(["34", "44", "33"], 18, 33)]
    else:
        arms = [p(CLASP, 17, 28 + d)]
    return stack(*toes("q", "Q"), body, *arms, p(T_FACE, 17, 15 + d), p(T_HAT, 14, 4 + d))


# 운영자
O_HEAD = [
    ".......qq........",
    "..qq.qeqq..qQ....",
    "...eeqeeqqqqq..Q.",
    "q.qeerqeeqqqqqQQ.",
    ".qeerqqeqqqqqqQ..",
    "..qerqeqqqqqqqQQ.",
    ".qeeqqeqqqqqqqQqQ",
    "q.qeqq2qqq3qqqQ..",
    "..eeq33q333q3qQ..",
    ".Qeq34443443332QQ",
    "..eqqqq333qqq2Q..",
    "..q3444444444332.",
    "..23KKK444KKK32..",
    "..234K44444K332..",
    "...34DD444DD32...",
    "...344443443322..",
    "....344hhh332....",
    ".....2222222.....",
]
O_TAG = [
    "nnnnnnnnnnnnnn",
    "nnWWWnnnWnnnWn",
    "nWnnnWnWnWnWWn",
    "nnWWWnnWnWnnWn",
    "nnnnnnnnWnnWWn",
    "nWWWWWnnnnnnWn",
    "nnnWnnnnnWWnnn",
    "nWnnnnnnWnnWnn",
    "nWWWWWnnnWWnnn",
    "nnnnnnnnnnnnnn",
]
O_CUP = ["mmn", "mBnb", "mnnb", "mnbb", ".bb."]


def npc_gm(f: int) -> Cv:
    d = 1 if f == INHALE else 0
    # 소매를 몸에 붙이고 뻣뻣하게 선다. 발끝은 안으로 모인다
    sleeve_l = ["..887", ".8887", ".8877", ".8877", ".8876", "88876", "88776", "87766", ".344.", ".233."]
    sleeve_r = ["776..", "7776.", "6776.", "6776.", "6776.", "67766", "67766", "66665", ".344.", ".233."]
    hello = ["....4.4.4", "....44444", "....34443", ".....333.", "...887777", "..8877766", ".88777766", "88777766.", "8777666..", "77766....", "666......"]
    body = [r.replace("j", "6").replace("h", "5") for r in T_BODY_F[0]]
    right = p(hello, 28, 15) if f == WAVE else p(sleeve_r, 30, 25 + d)
    feet = [Cv(N, N).rect(x, 42, 5, 2, LEG["q"]).rect(x, 43, 5, 1, LEG["Q"]).outline() for x in (19, 24)]
    return stack(*feet, p(body, 15, 24), right, p(sleeve_l, 13, 25 + d),
                 p(O_CUP, 16, 22 + d), p(turn(O_CUP), 28, 22 + d),
                 Cv(N, N).line([(20, 25 + d), (24, 29 + d), (28, 25 + d)], LEG["n"]),
                 p(O_TAG, 17, 28 + d, line=None), p(O_HEAD, 16, 6 + d))


# 떠돌이 장수
P_HAT = [
    "......#$$##@.....",
    ".....#$$###@@....",
    "....#$$####@@!...",
    "....$$#####@@!...",
    "....jjiiiiiihh...",
    "..#$$$#####@@@!..",
    "#$$$$####@@@@@@!!",
    ".@!!!!!!!!!!!!!!.",
]
P_FACE = [
    ".qQ112222211Qq.",
    ".q3qqq333qqq2Q.",
    ".q44444444433Q.",
    ".23KKK444KKK32.",
    ".24K4K444K4K32.",
    ".2S444434444S2.",
    "..344h444h432..",
    "...344hhh432...",
    "....2344332....",
]
P_BODY = [
    "...#$8444877!..",
    "..#$oL848Loo@..",
    ".#$$#oL8Lo#@@!.",
    ".#$##$oLo##@@!.",
    ".#$###Loo##@@!.",
    ".###$oL@oo#@@!.",
    ".mmmmmBmmnnnnb.",
    ".nnnnnmnnnbbbb.",
    ".#$###@###@@!!.",
    ".#$###@####@@!.",
    "#$####@####@@!!",
    "##@@@@!@@@@@!!!",
]


KNOT = ["RS...SR", "RSS.SSR", ".RSSSR.", "..hRh.."]
GOURD = ["..t..", "..T..", ".oLl.", ".oLl.", "..l..", ".oLl.", "oOLLl", "oOLLl", ".lll."]


def pack(d: int) -> Cv:
    """머리 위로 솟은 보따리 하나. 돌돌 만 자리와 호리병을 함께 졌다"""
    c = Cv(N, N)
    cx, cy, rx, ry = 24, 19, 17, 14
    ramp = [ROSE[0], ROSE[0], ROSE[1], ROSE[1], ROSE[2]]
    for y in range(N):
        for x in range(N):
            nx, ny = (x - cx) / rx, (y - cy - d) / ry
            r = nx * nx + ny * ny
            if r <= 1:
                lam = float(nx * LIGHT[0] + ny * LIGHT[1] + math.sqrt(1 - r) * LIGHT[2])
                c.px(x, y, ramp[sum(lam > k for k in (-0.3, 0.2, 0.6, 0.9))])
    # 매듭에서 퍼지는 주름
    for x0, y0, x1, y1 in ((21, 6, 10, 15), (22, 7, 14, 12), (27, 6, 38, 15), (26, 7, 34, 11)):
        c.line([(x0, y0 + d), (x1, y1 + d)], ROSE[0])
    c.outline()
    roll = Cv(N, N).rect(5, 31 + d, 38, 5, LEG["#"]).rect(5, 31 + d, 38, 1, LEG["$"]).rect(5, 34 + d, 38, 2, LEG["!"])
    for x in (8, 38):
        roll.rect(x, 31 + d, 2, 5, LEG["i"])
    c.paste(roll.outline(), 0, 0)
    c.paste(p(KNOT, 21, 2 + d), 0, 0)
    c.paste(p(GOURD, 38, 21 + d), 0, 0)
    return c


# 파는 물건: 푸른 무늬 백자 병
BOTTLE = ["..iih.", "..87..", "..87..", ".8877.", "888776", "8mB8m6", "8BmmB6", "888776", ".7766."]


def npc_peddler(f: int) -> Cv:
    d = 1 if f == INHALE else 0
    cloth = "$#@8"
    head = list(P_FACE)
    if f == WAVE:
        head[6:8] = ["..34iWWWi432...", "...34iii432...."]
        right = [p(ARM_UP, 29, 17, cloth)]
    else:
        right = [p(turn(ARM_DOWN), 31, 25 + d, "@##8")]
    stick = Cv(N, N).rect(11, 16 + d, 1, 28 - d, LEG["C"]).rect(12, 16 + d, 1, 28 - d, LEG["T"]).outline()
    ball = p([".88.", "8877", "8776", ".66."], 16, 9 + d)
    ball2 = p([".87.", "8776", "7766", ".65."], 29, 9 + d)
    goods = [p(BOTTLE, 32, 8)] if f == WAVE else []
    return stack(pack(d), *legs(("7", "6"), ("$", "#", "!"), wrap="76"), *right, p(P_BODY, 17, 24 + d), stick, p(ARM_OUT, 10, 25 + d, cloth),
                 p(head, 17, 14 + d), p(P_HAT, 16, 7 + d), ball, ball2, *goods)


NPCS: list[tuple[str, Callable[[int], Cv]]] = [
    ("guard", npc_guard), ("jumo", npc_jumo), ("smith", npc_smith),
    ("teacher", npc_teacher), ("gm", npc_gm), ("peddler", npc_peddler),
]


def npc_sheet() -> Image.Image:
    return sheet([[draw(f) for f in (REST, INHALE, WAVE)] for _, draw in NPCS], N, N)


# ---------------------------------------------------------------- 실행

GM = ["normal", "smile", "panic", "sad", "resolve"]
FOLK = ["normal", "last"]
FACES: dict[str, tuple[Callable[[str], Cv], list[str]]] = {
    "gm": (face_gm, GM),
    "jumo": (face_jumo, FOLK),
    "smith": (face_smith, FOLK),
    "teacher": (face_teacher, FOLK),
    "guard": (face_guard, FOLK),
}


def check(im: Image.Image, size: tuple[int, int], name: str) -> None:
    assert im.size == size, f"{name}: 크기 {im.size}, 기대 {size}"
    assert not off_palette(im), f"{name}: 공용 색이 아닌 색 {off_palette(im)}"
    alpha = {a for _, a in im.getchannel("A").getcolors()}
    assert alpha <= {0, 255}, f"{name}: 반투명 {alpha}"


def check_npcs(im: Image.Image) -> None:
    """발바닥 높이와 가장자리 잘림"""
    a = np.asarray(im)[:, :, 3] > 0
    for j, (who, _) in enumerate(NPCS):
        for i in range(3):
            c = a[j * N:(j + 1) * N, i * N:(i + 1) * N]
            ys, xs = np.nonzero(c)
            assert ys.max() == 44, f"npcs {who} {i}: 발바닥 y={ys.max()}"
            assert ys.min() > 0 and xs.min() > 0 and xs.max() < N - 1, f"npcs {who} {i}: 가장자리에 닿음"


def main() -> None:
    out = {f"face_{who}.png": sheet([[draw(m) for m in moods]], S, S) for who, (draw, moods) in FACES.items()}
    for who, (_, moods) in FACES.items():
        check(out[f"face_{who}.png"], (S * len(moods), S), who)
    npcs = npc_sheet()
    check(npcs, (N * 3, N * len(NPCS)), "npcs")
    check_npcs(npcs)
    for name, im in out.items():
        save(im, name)
    save(npcs, "npcs.png", {who: i for i, (who, _) in enumerate(NPCS)})
    (SHEETS / "faces_folk.json").write_text(
        json.dumps({who: moods for who, (_, moods) in FACES.items()}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
