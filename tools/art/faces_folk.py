"""운영자와 마을 사람의 대화창 얼굴.

- face_gm / face_jumo / face_smith / face_teacher / face_guard: 72x72, 가로로 표정
- 오른쪽을 보는 좌표로 짜고 운영자만 좌우를 뒤집는다. 빛은 뒤집은 뒤에 계산하므로 늘 왼쪽 위다
- 지도용 그림은 npcs.py가 맡는다
"""
from __future__ import annotations

import json
import math
from collections.abc import Callable, Sequence

import numpy as np
from PIL import Image, ImageDraw

from pix import INK, PAL, SHEETS, Cv, off_palette, rgba, save, sheet

S = 72
LIGHT = np.array([-0.52, -0.62, 0.59])
Pt = tuple[float, float]
Mask = np.ndarray

HAIR, IVORY, STEEL, RED, ROSE = PAL["hair"], PAL["ivory"], PAL["steel"], PAL["red"], PAL["rose"]
BLUE, BRASS, DIRT, LACQ, NIGHT = PAL["blue"], PAL["brass"], PAL["dirt"], PAL["lacquer"], PAL["night"]
FOX, PAPER, ROCK, SKIN = PAL["fox"], PAL["paper"], PAL["rock"], PAL["skin"]
WHITE = "#ffffff"

# 털과 깃. 어두운 색에서 밝은 색 순서
PIG = [ROSE[1], ROSE[2], SKIN[3], PAL["glow"][0]]
SNOUT = [ROSE[0], ROSE[1], ROSE[2], SKIN[3]]
BULL = [DIRT[1], LACQ[3], LACQ[4], FOX[2], FOX[3]]
MUZZLE = [DIRT[2], DIRT[4], PAPER[2], PAPER[3]]
WOOL = [*IVORY, WHITE]
OWL = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
DISC = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]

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
        """털 한 가닥이나 천 주름. hw는 점마다의 반폭, shine은 윤기가 도는 길이 구간"""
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


# 이목구비의 글자. 숫자는 저마다의 털색이라 toned()로 채운다
EYE = {
    "k": INK, "K": HAIR[0], "q": HAIR[1], "e": HAIR[2], "w": WHITE, "v": IVORY[2], "u": IVORY[1],
    "i": DIRT[1], "y": BRASS[2], "Y": BRASS[3], "z": BRASS[1], "f": FOX[1],
    "m": RED[0], "M": RED[1], "o": ROSE[1], "O": ROSE[2], "n": ROSE[0], "b": BLUE[4], "B": BLUE[3], "c": BLUE[2],
}
Feat = tuple[int, int, list[str]]


def toned(fur: Sequence[str]) -> dict[str, str]:
    return {**EYE, **{str(i): c for i, c in enumerate(fur)}}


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
DROP = ["..b..", "..b..", ".bbB.", "bwbbB", "bwbBB", "bbbBB", ".BBB."]
# 두 눈의 가운데와 반지름. 오른쪽을 보는 좌표라 뒤집으면 뒤의 것이 왼쪽 먼 눈이 된다
GM_EYES = ((29, 30, 7.6, 7.8), (47, 30, 6.4, 7.4))


def owl_eye(b: Bust, eye: tuple[float, float, float, float], mood: str, far: bool) -> None:
    """눈동자와 눈꺼풀. 눈꺼풀이 내려온 만큼 졸리고, 기울기가 표정이 된다"""
    cx, cy, rx, ry = eye
    if mood == "smile":
        arc = disc(cx, cy + 2, rx, ry - 1) & ~disc(cx, cy + 4.4, rx - 0.6, ry - 0.6) & (YY < cy + 3)
        b.fill(b.m(arc), INK)
        return
    ball = disc(cx, cy, rx, ry)
    b.fill(b.m(grow(ball)), INK)
    if mood == "panic":
        b.fill(b.m(ball), WHITE).fill(b.m(ball & ~disc(cx - 0.8, cy - 1, rx, ry)), IVORY[2])
        b.fill(b.m(disc(cx + 1, cy, 2.9, 2.9)), BRASS[2]).fill(b.m(disc(cx + 1, cy, 1.6, 1.6)), INK)
        return
    b.form(ball, (cx, cy + 3, rx + 2, ry + 4), BRASS, (-0.9, 0.12, 0.66), edge=None)
    look = 0.8 if mood == "normal" else 1.2
    b.fill(b.m(disc(cx + look, cy + 1, rx * 0.62, ry * 0.62)), INK)
    sx = round(S - 1 - (cx + look))
    b.grid(sx - 3, int(cy) - 1, ["ww", "ww"], EYE)
    b.grid(sx + 1, int(cy) + 3, ["Y"] if mood == "normal" else ["Yw", ".Y"], EYE)
    # 눈꺼풀은 (안쪽 높이, 바깥쪽 높이). 안쪽이 낮으면 결연하고 바깥쪽이 낮으면 슬프다
    inner, outer = {"normal": (-1.4, -0.6), "sad": (-5, 0.4), "resolve": (-0.6, -5.4)}[mood]
    t = (XX - cx) / rx * (-1 if far else 1)
    edge = cy + inner + (outer - inner) * (1 - t) / 2
    lid = ball & (YY < edge)
    b.fill(b.m(lid), OWL[3]).fill(b.m(lid & (YY < cy - ry + 3)), OWL[2])
    b.fill(b.m(ball & (YY >= edge) & (YY < edge + 1.2)), INK)


def face_gm(mood: str) -> Cv:
    b = Bust(flip=True)
    tone = toned(OWL)
    shock = 1 if mood == "panic" else 0
    # 목 뒤로 도는 헤드셋 머리띠
    b.lock([(12, 60), (13, 51), (24, 46), (46, 46), (57, 52), (58, 60)], (1.7,) * 6, NIGHT[1:5], INK)
    # 목깃
    b.form(area([(22, 42), (50, 42), (52, 62), (20, 62)], False), (36, 56, 20, 20), OWL, (-0.3, 0.2, 0.7, 0.95))
    # 도포
    robe = area([(1, 76), (2, 68), (9, 62), (20, 58), (27, 55), (46, 55), (53, 58), (62, 62), (68, 68), (70, 76)])
    b.form(robe, (30, 84, 44, 32), IVORY, (-0.4, 0.3, 0.74),
           [(area([(20, 57), (27, 55), (42, 74), (33, 74)]), -1)])
    b.form(area([(25, 52), (48, 52), (45, 61), (39, 69), (31, 61)], False), (36, 58, 14, 14), DISC, (-0.2, 0.3, 0.8))
    b.lock([(48, 55), (46, 61), (38, 71), (34, 77)], (2.4, 2.4, 2.6, 2.8), IVORY[1:], INK, base=1)
    b.lock([(25, 55), (30, 61), (37, 69), (44, 77)], (2.4, 2.6, 2.8, 3), IVORY[1:], INK, base=1)
    for pts in ([(8, 65), (9, 69), (7, 73)], [(60, 64), (59, 68), (61, 73)]):
        b.line(pts, IVORY[1])
    # 자다 일어난 귀깃
    for pts, hw in (
        ([(19, 18), (12, 10 - shock), (6, 9 - 5 * shock)], (5, 3.4, 0.5)), ([(22, 13), (17, 5 - shock), (14, 2 - shock)], (4.6, 3, 0.5)),
        ([(50, 16), (56, 9 - shock), (63, 9 - 5 * shock)], (4.6, 3.2, 0.5)), ([(46, 12), (51, 5 - shock), (56, 3 - 2 * shock)], (4.4, 2.8, 0.5)),
        ([(33, 11), (31, 5 - shock), (35, 1)], (3, 2, 0.4)), ([(38, 11), (40, 6 - shock), (45, 4 - 3 * shock)], (3, 2, 0.4)),
    ):
        b.lock(pts, hw, OWL[:4], INK, (0.2, 0.5), base=1)
    # 머리
    head = area([(12, 32), (14, 19), (22, 11), (36, 8), (49, 12), (57, 21), (58, 33), (54, 44), (46, 51), (36, 53), (25, 51), (16, 44)])
    b.form(head, (36, 30, 25, 25), OWL, (-0.35, 0.1, 0.5, 0.86))
    for x, y in ((22, 16), (28, 13), (34, 11), (40, 11), (46, 13), (51, 18), (17, 22), (31, 16), (43, 16), (37, 15)):
        b.line([(x, y), (x + 1, y + 2), (x + 2, y)], OWL[1], smooth=False)
    # 얼굴판 두 장
    left, right = disc(28, 32, 14, 15), disc(48, 32, 10, 14.4)
    plate = (left | right) & head
    b.fill(b.m(grow(plate) & ~plate & head), OWL[0])
    b.form(plate, (34, 30, 27, 24), DISC, (-0.3, 0.15, 0.62), edge=None)
    for cx, rx in ((28, 14), (48, 10)):
        for a in range(0, 360, 24):
            u, v = math.cos(math.radians(a)), math.sin(math.radians(a))
            ray = [(cx + u * (rx - 1.5), 32 + v * 13), (cx + u * (rx - 3.5), 32 + v * 11)]
            if plate[round(ray[1][1]), round(ray[1][0])] and abs(ray[0][0] - 39) > 3:
                b.line(ray, DISC[0])
    # 눈 밑의 그늘
    for cx, cy, rx, ry in GM_EYES:
        if mood == "smile":
            bag = disc(cx, cy + 5, rx * 0.6, 1.3)
        else:
            bag = disc(cx, cy + 2.6, rx + 0.6, ry + 1) & (YY > cy + 3)
        b.fill(b.m(bag & plate), ROCK[4])
        b.fill(b.m(bag & plate & ~disc(cx, cy + 1.4, rx + 0.4, ry + 0.8)), ROCK[3])
    for i, eye in enumerate(GM_EYES):
        owl_eye(b, eye, mood, i == 1)
    # 눈썹 깃
    near, far = {
        "normal": ([(36, 20), (29, 19), (19, 23)], [(42, 20), (47, 19), (55, 23)]),
        "smile": ([(36, 21), (29, 17), (19, 21)], [(42, 21), (47, 18), (55, 22)]),
        "panic": ([(36, 14), (29, 14), (19, 19)], [(42, 14), (48, 14), (56, 19)]),
        "sad": ([(37, 19), (29, 20), (18, 26)], [(41, 19), (48, 20), (56, 26)]),
        "resolve": ([(38, 28), (29, 21), (19, 17)], [(40, 28), (48, 21), (56, 17)]),
    }[mood]
    for pts in (near, far):
        b.lock(pts, (1, 1.9, 0.5), HAIR[:3], None, base=1)
    # 부리
    beak = [LACQ[2], FOX[1], FOX[2], FOX[3]]
    if mood in ("panic", "smile"):
        low = 49 if mood == "panic" else 46.6
        b.form(area([(36, 40), (43, 40), (42, low - 1), (40, low), (37, low - 1)]), (39, 44, 6, 6), beak[:3], (0.2, 0.9))
        b.fill(b.m(area([(37, 40), (42.4, 40), (41, low - 2.4), (38, low - 2.4)])), RED[0])
        b.fill(b.m(disc(39.6, low - 2.4, 1.6, 1.2)), ROSE[2])
    b.form(area([(39.6, 32), (42.6, 36), (43, 40), (40.4, 43.4 - (mood in ("panic", "smile"))), (36.6, 40), (36.8, 36)]), (39, 37, 5, 7), beak, (-0.4, 0.2, 0.75))
    # 헤드셋
    for cx, cy, rx in ((13, 60, 5.4), (57, 60, 5)):
        b.form(disc(cx, cy, rx, 7), (cx, cy, 7, 8), NIGHT, (-0.4, 0.2, 0.7, 0.95))
        b.form(disc(cx, cy, 2.6, 3.6), (cx, cy, 4, 5), STEEL[:4], (-0.2, 0.5, 0.9), edge=NIGHT[0])
    b.line([(55, 66), (49, 69), (43, 67)], INK)
    b.grid(26, 65, [".kk.", "kNnk", "knnk", ".kk."], {"k": INK, "N": NIGHT[4], "n": NIGHT[2]})
    b.grid(43, 60, TAG, {"g": INK, "x": BLUE[1], "v": BLUE[0], "k": WHITE})
    if mood == "smile":
        b.grid(14, 37, ["OOOO.", ".OOOO"], tone).grid(46, 38, ["OOOOO.", ".OOOOO"], tone)
    if mood == "panic":
        b.grid(4, 26, DROP, tone).grid(1, 38, DROP, tone).grid(64, 22, DROP, tone)
    if mood == "sad":
        b.grid(39, 38, ["bb.", "bbB", "bbB", "wbB", "wbB", ".B."], tone)
        b.grid(19, 38, ["bB", "bB", "wB"], tone)
    return b.done()


# ---------------------------------------------------------------- 주모

JUMO_EYES: dict[str, list[Feat]] = {
    "normal": [
        (22, 23, ["....kkkk...", "k.kkKKKkk..", ".kkkkkkkkk.","..kwwwkkkk.", "..kwwwkkkk.", "..kwwkkkkk.", "..kkkkkiwk.", "...kkiiik..", "....kkkk..."]),
        (46, 23, ["...kkk...", "..kKKkk.k", ".kkkkkkk.",".kwwkkk..", ".kwwkkk..", ".kwkkkk..", ".kkkiwk..", "..kiik...", "...kk...."]),
    ],
    "last": [
        (22, 24, ["...........", "...........", "....kkkk...", "..kkKKKKkk.", ".kk.....kkk", "kk........k"]),
        (44, 24, [".........", ".........", "...kkkk..", ".kkKKKkk.", "kk....kkk", "k.......k"]),
    ],
}
JUMO_BROWS: dict[str, list[Feat]] = {
    "normal": [(23, 20, ["...nnnn..", ".nnn..nn.", "n........"]), (46, 19, [".nnnn..", "nn..nn.", "......n"])],
    "last": [(23, 20, [".........", "...nnnnn.", ".nnn....n"]), (45, 20, [".......", ".nnnn..", "n...nn."])],
}
JUMO_MOUTH: dict[str, Feat] = {
    "normal": (30, 42, ["k................k", "kk..............kk", ".kkk..........kkk.", "..kkkkkkkkkkkkkk..", "...kmMMMMMMMMmk...", "...kmMOOOOOOMmk...",
                        "....kmOOOOOmk.....", ".....kkkkkkk......"]),
    "last": (32, 43, ["k............k", ".k..........k.", "..kk......kk..", "....kkkkkk...."]),
}


def ladle(b: Bust) -> None:
    """가슴께에 든 국자와 그것을 쥔 앞발"""
    b.lock([(63, 46), (63, 58), (62, 78)], (1.5, 1.5, 1.6), DIRT[1:5], INK)
    b.form(disc(63, 42, 7, 5.6), (62, 42, 8, 7), DIRT[2:], (-0.3, 0.2, 0.7))
    b.fill(disc(63, 40.4, 5, 2.8), DIRT[0]).fill(disc(63, 41, 4, 1.8), DIRT[1])
    b.form(area([(56, 61), (58, 57), (64, 56), (69, 59), (69, 65), (64, 68), (57, 66)]), (61, 61, 8, 8), PIG, (-0.3, 0.72, 0.95))
    b.line([(62, 63), (62, 68)], INK, smooth=False)


def face_jumo(mood: str) -> Cv:
    b = Bust()
    tone = toned(PIG)
    b.form(area([(24, 42), (50, 42), (52, 62), (22, 62)], False), (36, 58, 18, 24), PIG[:3], (0.1, 0.75))
    # 저고리
    robe = area([(2, 77), (4, 67), (11, 61), (21, 58), (28, 55), (45, 55), (51, 58), (60, 61), (66, 67), (69, 77)])
    b.form(robe, (28, 86, 42, 34), BRASS, (-0.5, 0.28, 0.86))
    for pts in ([(14, 62), (17, 67), (16, 73)], [(20, 62), (25, 67), (28, 73)]):
        b.line(pts, BRASS[1])
        b.line([(x + 1, y) for x, y in pts], BRASS[2])
    b.form(area([(26, 53), (47, 53), (43, 61), (38, 66), (32, 61)], False), (36, 52, 14, 14), PIG[:3], (0.0, 0.8))
    collar = [RED[0], ROSE[0], ROSE[1]]
    b.lock([(49, 54), (46, 61), (38, 70), (33, 77)], (2.6, 2.8, 3, 3), collar, INK)
    b.lock([(24, 55), (30, 62), (39, 70), (44, 77)], (2.8, 3, 3.2, 3.2), collar, INK)
    b.lock([(47, 54), (44, 60), (37, 67)], (1.2, 1.2, 1), IVORY[1:], RED[0], base=2)
    b.lock([(27, 55), (32, 61), (38, 67)], (1.3, 1.3, 1.2), IVORY[1:], RED[0], base=2)
    b.lock([(43, 68), (48, 72), (50, 77)], (2, 2.4, 2.4), collar, INK)
    # 머릿수건 매듭
    b.lock([(15, 34), (10, 41), (4, 46)], (2.2, 3, 0.8), IVORY, INK, base=2)
    b.lock([(15, 32), (8, 35), (2, 36)], (2.2, 2.8, 0.8), IVORY, INK, base=2)
    # 볼살이 두둑한 얼굴
    face = area([(17, 29), (20, 16), (33, 10), (47, 13), (54, 24), (55, 34), (54, 44), (48, 52), (38, 55), (27, 53), (19, 47), (16, 38)])
    b.form(face, (34, 32, 23, 27), PIG, (-0.4, 0.8, 0.965), [(area([(17, 10), (54, 10), (55, 23), (46, 19), (37, 17), (28, 20), (18, 28)]), -1)])
    b.line([(27, 51), (36, 53.4), (46, 51)], ROSE[1])
    # 머릿수건
    cloth = area([(15, 31), (12, 24), (13, 14), (21, 7), (32, 4), (43, 5), (52, 10), (57, 18), (56, 24), (48, 18), (38, 15), (29, 17), (21, 23)])
    b.form(cloth, (30, 22, 27, 21), IVORY, (-0.2, 0.3, 0.66))
    for pts in ([(16, 23), (20, 14), (28, 8)], [(20, 19), (27, 12), (36, 8)], [(42, 8), (48, 11), (52, 16)]):
        b.line(pts, IVORY[1])
    # 수건 끝단의 푸른 줄
    b.line([(17, 28), (22, 20), (30, 15), (38, 13), (48, 16), (56, 22)], BLUE[2])
    # 접힌 귀
    b.form(area([(22, 12), (14, 8), (7, 11), (3, 20), (1, 33), (8, 30), (15, 29), (20, 25)]), (13, 14, 14, 19), PIG, (0.0, 0.7, 0.95))
    b.line([(20, 16), (13, 13), (7, 17)], ROSE[1]).line([(16, 20), (10, 21), (5, 27)], ROSE[1])
    b.form(area([(51, 12), (58, 8), (64, 11), (68, 20), (70, 33), (64, 30), (58, 28), (53, 23)]), (56, 14, 14, 19), PIG, (0.05, 0.78, 0.97))
    b.line([(54, 15), (59, 13), (64, 17)], ROSE[1]).line([(57, 20), (62, 21), (67, 27)], ROSE[0])
    # 이목구비
    for x, y in ((20, 38), (23, 39), (26, 40)):
        b.line([(x + 1, y), (x - 1, y + 3)], ROSE[1], smooth=False)
    x, y, rows = JUMO_MOUTH[mood]
    b.grid(x, y, rows, tone)
    b.form(disc(40.6, 37, 8.6, 6.2), (38, 34, 12, 9), SNOUT, (-0.5, 0.3, 0.92))
    b.fill(disc(37, 37.4, 1.6, 2.4), INK).fill(disc(44.4, 37.4, 1.5, 2.3), INK)
    for x, y, rows in (*JUMO_EYES[mood], *JUMO_BROWS[mood]):
        b.grid(x, y, rows, tone)
    ladle(b)
    return b.done()


# ---------------------------------------------------------------- 대장장이

SMITH_EYES: dict[str, list[Feat]] = {
    "normal": [
        (24, 27, ["...........", "kkkkkkkkkk.", ".kKKKKKKKkk", "..wkwwkkww.", "..wkwwkkwv.", "...kkkkkv..", "..0.0000..."]),
        (43, 27, ["........", ".kkkkkkk", "kKKKKKk.", "kwwkkww.", "kwwkkwv.", "kkkkkv..", "..000.0."]),
    ],
    "last": [
        (24, 26, ["...kkkkk...", ".kkKKKKKkk.", "kk.kkkkkkkk", "..kwwwkkkk.", "..kwwwkkkk.", "..kkkkkiwk.", "...kkiiik..", "....kkkk..."]),
        (43, 26, ["..kkkk..", ".kKKKKk.", "kkkkkkkk", "kwwkkkk.", "kwwkkkk.", "kkkkiwk.", ".kkiik..", "..kkk..."]),
    ],
}
SMITH_BROWS: dict[str, list[Feat]] = {
    "normal": [(22, 22, ["qqqqq.......", "KKqqqqqqq...", ".KKKKKKqqqq.", "...KKKKKKKKq", "......KKKKK."]), (42, 22, [".....qqqq", "..qqqqqKK", "qqqKKKKK.", "KKKKKK...", "KKK......"])],
    "last": [(23, 20, ["...qqqqqq...", ".qqqqqqqqq..", "qqKKKKKKKKq.", "KK.......KK."]), (43, 20, [".qqqqq...", "qqqqqqqq.", "KKKKKKKqq", "......KK."])],
}


def face_smith(mood: str) -> Cv:
    b = Bust()
    tone = toned(BULL)
    cuts = (-0.5, -0.05, 0.4, 0.88)
    # 떡 벌어진 어깨
    b.form(area([(0, 77), (1, 66), (8, 59), (20, 56), (28, 51), (46, 51), (53, 56), (63, 59), (70, 66), (71, 77)]), (24, 78, 44, 28), BULL, cuts)
    b.form(area([(0, 78), (0, 68), (4, 62), (9, 60), (13, 66), (13, 78)]), (6, 70, 11, 12), BULL, cuts, edge=BULL[0])
    b.form(area([(60, 78), (60, 67), (64, 62), (68, 63), (71, 69), (71, 78)]), (65, 71, 11, 12), BULL, cuts, edge=BULL[0])
    # 가죽 앞치마
    b.form(area([(20, 78), (22, 68), (31, 66), (44, 66), (52, 68), (53, 78)], False), (32, 78, 24, 18), DIRT[:4], (-0.2, 0.35, 0.9))
    for pts in ([(17, 56), (19, 63), (24, 70)], [(57, 57), (56, 63), (51, 70)]):
        b.lock(pts, (2.2, 2.2, 2.4), DIRT[:4], INK)
    for x, y in ((24, 69), (51, 69)):
        b.grid(x - 1, y - 1, ["zy", "yx"], dict(zip("xyz", BRASS[1:])))
    # 목에 두른 수건
    b.fill(area([(23, 48), (51, 48), (50, 65), (24, 65)], False), HAIR[0])
    b.lock([(20, 54), (26, 62), (37, 66), (49, 62), (54, 54)], (3, 3.6, 3.6, 3.4, 2.6), IVORY, INK, base=2)
    b.lock([(28, 63), (25, 69), (26, 75)], (3, 3, 2.6), IVORY, INK, base=2)
    b.line([(25, 66), (24, 71), (25, 74)], IVORY[1])
    # 귀
    b.lock([(23, 24), (14, 24), (4, 29)], (3.4, 5, 0.8), BULL, INK, base=2)
    b.lock([(20, 25), (14, 25.6), (8, 28)], (1, 2.2, 0.5), [LACQ[1], ROSE[0], ROSE[1]], None)
    b.lock([(50, 24), (59, 24), (68, 29)], (3, 4.4, 0.8), BULL[:4], INK, base=1)
    b.lock([(54, 25), (59, 25.6), (64, 28)], (0.8, 1.8, 0.5), [LACQ[1], ROSE[0], ROSE[1]], None)
    # 짧고 굵은 뿔
    horn = [ROCK[3], PAPER[1], PAPER[3], IVORY[3]]
    b.lock([(26, 15), (16, 15), (10, 10), (11, 3)], (4.4, 4.4, 3.4, 0.6), horn, INK, (0.2, 0.7), base=1)
    b.lock([(47, 14), (56, 14), (62, 9), (61, 2)], (4.2, 4.2, 3.2, 0.6), horn, INK, (0.2, 0.5), base=1)
    for x, y in ((18, 14), (55, 13)):
        b.line([(x, y - 3), (x, y + 4)], ROCK[3])
    # 얼굴
    face = area([(21, 24), (23, 14), (32, 8), (43, 8), (51, 14), (53, 24), (52, 33), (56, 42), (53, 51), (45, 56), (35, 56), (27, 51), (24, 42), (22, 33)])
    b.form(face, (35, 28, 21, 30), BULL, cuts)
    # 이마의 더벅머리와 머리띠
    mop = [LACQ[0], LACQ[1], LACQ[2], LACQ[3]]
    b.form(area([(24, 17), (23, 9), (29, 3), (38, 1.6), (47, 5), (51, 13), (49, 18), (37, 15)]), (34, 10, 15, 11), mop, (0, 0.5, 0.88))
    for pts, w in (([(32, 5), (26, 9), (25, 16)], 2.6), ([(36, 5), (32, 10), (32, 17)], 2.6), ([(41, 5), (44, 10), (43, 16)], 2.6), ([(45, 7), (49, 11), (49, 17)], 2.2)):
        b.lock(pts, (w, w, 1), mop, LACQ[0], (0.2, 0.5))
    b.lock([(51, 19), (58, 30), (61, 37)], (1.8, 2.6, 0.8), RED[:3], INK)
    b.lock([(51, 19), (55, 32), (54, 40)], (1.8, 2.2, 0.8), RED[:3], INK)
    b.lock([(22, 20), (30, 16.6), (41, 16), (52, 19)], (2.2, 2.6, 2.6, 2.4), RED[:3], INK)
    b.lock([(38, 10), (35, 15), (38, 22)], (2.4, 2.6, 0.4), mop, LACQ[0], (0.2, 0.5))
    # 주둥이
    b.form(area([(28, 40), (33, 36), (42, 35), (50, 37), (55, 42), (55, 49), (50, 55), (42, 57), (33, 55), (28, 49)]), (39, 44, 16, 13), MUZZLE, (-0.45, 0.1, 0.72))
    pad = area([(33, 38), (42, 35.6), (51, 38), (51, 42), (45, 45), (39, 45), (33, 42)])
    b.form(pad, (40, 38, 11, 8), [HAIR[0], HAIR[1], HAIR[2], HAIR[3]], (-0.4, 0.45, 0.93), edge=DIRT[2])
    b.fill(disc(37, 41, 2.4, 1.9), INK).fill(disc(47.4, 41, 2.1, 1.9), INK)
    # 입
    if mood == "last":
        b.grid(31, 47, ["k...................k", ".kk...............kk.", "..kkkk.........kkkk..", "...kwwkkkkkkkkkwwk...", "...kwwwwkwwwkwwwwk...", "....kwwwkwwwkwwwk....",
                        ".....kkmMMMMMkk......", ".......kkkkkk........"], tone)
    else:
        b.line([(33, 53), (38, 51), (43, 50.4), (48, 51), (52, 53)], INK)
        b.line([(38, 54), (46, 54)], DIRT[2])
    # 쇠코뚜레
    ring = disc(42.4, 44.6, 4.2, 4.2) & ~disc(42.4, 44.6, 2.5, 2.5) & (YY > 42.4)
    b.fill(grow(ring), INK).fill(ring, BRASS[2]).fill(ring & (XX + YY < 87), BRASS[3]).fill(ring & (XX + YY > 91), BRASS[1])
    # 이목구비
    for x, y, rows in (*SMITH_EYES[mood], *SMITH_BROWS[mood]):
        b.grid(x, y, rows, tone)
    if mood == "normal":
        b.line([(38, 27), (38, 30)], BULL[0]).line([(41, 27), (41, 30)], BULL[0])
    # 볼의 그을음
    b.grid(23, 36, ["...qq", ".eqq.", "eqqe.", ".qe.."], tone).grid(52, 45, [".eq", "qq.", "e.."], tone)
    return b.done()


# ---------------------------------------------------------------- 훈장

TEACHER_EYES: dict[str, list[Feat]] = {
    "normal": [
        (25, 30, ["...kkkkk...", ".kkKKKKKkk.", "kkYYYYYYYkk", ".kwwkkkkkk.", ".kwYkkkkkk.", ".kYYYYYyyk.", "..kyyyyzk..", "...kkkkk...", "....uuu...."]),
        (43, 30, ["..kkkk..", ".kKKKKk.", "kYYYYYkk", "kwkkkkk.", "kYkkkkk.", "kYYYyyk.", ".kyyzk..", "..kkk...", "...uu..."]),
    ],
    "last": [
        (26, 30, ["...kkkkk...", "..kkkkkkkk.", ".kk.....kkk", "kk........k", "....uuuu..."]),
        (42, 30, ["..kkkk..", ".kkkkkk.", "kk...kkk", "k......k", "..uuu..."]),
    ],
}


def face_teacher(mood: str) -> Cv:
    b = Bust()
    tone = toned(WOOL)
    last = mood == "last"
    b.form(area([(28, 44), (45, 44), (46, 64), (27, 64)], False), (34, 60, 14, 24), IVORY[:3], (0.2, 0.8))
    robe = area([(2, 78), (4, 68), (11, 63), (22, 60), (28, 57), (45, 57), (52, 60), (60, 63), (66, 68), (69, 78)])
    b.form(robe, (28, 88, 42, 34), [BLUE[2], BLUE[3], BLUE[4], STEEL[4]], (-0.5, 0.1, 0.8))
    for pts in ([(14, 64), (16, 69), (14, 75)], [(59, 65), (57, 70), (59, 75)]):
        b.line(pts, BLUE[3])
    band = [HAIR[0], HAIR[1], HAIR[2]]
    b.lock([(48, 56), (45, 63), (39, 72), (36, 78)], (2.8, 3, 3, 3), band, INK)
    b.lock([(25, 57), (30, 64), (37, 72), (41, 78)], (2.8, 3, 3.2, 3.2), band, INK)
    b.lock([(46, 56), (43, 62), (38, 69)], (1.2, 1.2, 1), IVORY[1:], HAIR[0], base=2)
    b.lock([(28, 57), (32, 63), (38, 70)], (1.2, 1.2, 1), IVORY[1:], HAIR[0], base=2)
    # 옆으로 뻗은 귀
    b.lock([(24, 29), (14, 30), (6, 35), (3, 41)], (2.6, 4.2, 3.8, 0.6), IVORY, INK, base=2)
    b.lock([(20, 30.6), (14, 31.6), (8, 36), (5, 39)], (0.8, 2, 1.7, 0.4), ROSE, None, base=1)
    b.lock([(49, 28), (57, 29), (65, 34), (68, 40)], (2.4, 3.8, 3.4, 0.6), IVORY, INK, base=1)
    b.lock([(53, 30), (57, 30.6), (63, 35), (66, 38)], (0.6, 1.6, 1.5, 0.4), ROSE[:2], None, base=0)
    # 갸름한 얼굴
    face = area([(23, 27), (25, 19), (36, 15), (47, 19), (51, 27), (50, 35), (49, 42), (49, 49), (44, 54), (37, 54), (32, 50), (29, 43), (25, 36)])
    b.form(face, (36, 32, 18, 28), WOOL, (-0.55, -0.1, 0.35, 0.86), [(area([(20, 14), (54, 14), (54, 27), (44, 25.4), (32, 25.4), (22, 28)]), -1)])
    b.line([(30, 40), (32, 45), (34, 48)], IVORY[2])
    # 볼에 늘어진 털
    b.lock([(25, 34), (25, 41), (30, 48)], (2.6, 2.6, 0.4), IVORY, IVORY[1], base=2)
    b.lock([(23, 32), (20, 38), (22, 44)], (2.2, 2.2, 0.4), IVORY, INK, base=2)
    # 길게 늘어진 수염
    b.form(area([(34, 50), (40, 53), (47, 50), (50, 56), (48, 65), (43, 71), (38, 71), (35, 65), (32, 57)]), (38, 56, 12, 18), IVORY, (-0.5, 0.05, 0.6), edge=INK)
    for pts, w in (([(35, 53), (34, 60), (38, 69)], 2), ([(39, 53), (40, 61), (42, 72)], 2.4), ([(45, 52), (46, 59), (45, 68)], 2)):
        b.lock(pts, (w, w, 0.4), IVORY, IVORY[1], base=2)
    # 정자관: 말총으로 짠 검은 관. 두 층이 저마다 山 모양으로 굽는다
    hat = [INK, HAIR[0], HAIR[1], HAIR[2]]
    b.form(area([(22, 15), (21, 9), (18, 3), (24, 5.4), (30, 5), (35, 0.8), (40, 5), (46, 5.4), (52, 3), (49, 9), (48, 15)]), (33, 14, 20, 14), hat, (-0.4, 0.45, 0.95))
    outer = area([(18, 28), (17, 21), (13, 14), (7, 10), (16, 12.6), (26, 13), (35, 7.4), (44, 13), (53, 12.6), (62, 10), (57, 15), (54, 21), (53, 27), (44, 24), (31, 24)])
    b.form(outer, (32, 24, 28, 18), hat, (-0.3, 0.3, 0.9))
    b.fill(outer & (YY < 23) & ((XX + YY) % 4 == 0) & (YY % 2 == 0), INK)
    b.line([(8, 10), (16, 12.6), (26, 13), (35, 7.6), (44, 13), (53, 12.6), (61, 10)], HAIR[2])
    b.line([(35, 9), (35, 23)], INK)
    b.lock([(18, 27), (31, 23.4), (44, 23.6), (53, 27)], (1.5, 1.5, 1.5, 1.5), HAIR[:3], INK)
    # 이목구비
    for x, y, rows in TEACHER_EYES[mood]:
        b.grid(x, y, rows, tone)
    b.grid(37, 41, ["..uuuuuuu..", ".uOOOOOOOu.", "kkOOOOOOokk", "ukkOOOookku", ".uokOookou.", "..uooooou..", "...ukkku...", ".....k....."], tone)
    if last:
        brows = [(37, 29), (31, 26), (25, 27.4), (20, 34)], [(43, 29), (47, 26.4), (51, 28), (54, 33)]
        b.line([(35, 47), (38, 50), (42, 49.6), (46, 50), (49, 47)], INK)
        b.grid(27, 38, [".OOOO", "OOOO."], tone).grid(47, 38, ["OOO", ".OO"], tone)
    else:
        brows = [(39, 31), (33, 28), (26, 26.6), (18, 30)], [(42, 31), (46, 28), (50, 26.8), (56, 30)]
        b.line([(36, 51), (39, 49.4), (42, 49), (45, 49.4), (48, 51)], INK)
    b.lock(brows[0], (1.2, 2, 1.8, 0.4), WOOL[1:], IVORY[0], base=2)
    b.lock(brows[1], (1.2, 1.8, 1.5, 0.4), WOOL[1:], IVORY[0], base=2)
    return b.done()


# ---------------------------------------------------------------- 문지기

GUARD_EYES: dict[str, list[Feat]] = {
    "normal": [
        (26, 26, ["kkk........", ".kkkkk.....", "..kkkkkkk..", "..kkkkkkkkk", "..kwwkkkkk.", "..kwwkkkkk.", "..kkkkkckk.", "...kkcckk..", "....fff...."]),
        (45, 26, [".....kkk", "...kkkk.", ".kkkkkk.", "kkkkkkk.", ".kwwkkk.", ".kwwkkk.", ".kkkkck.", "..kkkk..", "...ff..."]),
    ],
    "last": [
        (26, 26, ["...........", "....qqqq...", "..kkkkkkk..", ".kkkkkkkkk.", "..kwwwkkkk.", "..kwwwkkkk.", "..kkkkkcwk.", "...kkccck..", "....fff...."]),
        (45, 26, ["........", "..qqq...", ".kkkkkk.", "kkkkkkkk", ".kwwkkk.", ".kwwkkk.", ".kkkcwk.", "..kkck..", "...ff..."]),
    ],
}


def face_guard(mood: str) -> Cv:
    b = Bust()
    tone = toned(WOOL)
    last = mood == "last"
    bill = [LACQ[2], FOX[1], FOX[2], FOX[3]]
    # 소매와 더그레
    b.form(area([(1, 78), (2, 70), (9, 64), (20, 61), (28, 58), (46, 58), (52, 61), (60, 64), (66, 70), (68, 78)]), (26, 86, 42, 32), RED[:3], (-0.3, 0.55))
    b.form(area([(12, 78), (13, 69), (16, 63), (22, 60), (28, 58), (46, 58), (52, 60), (56, 64), (58, 70), (58, 78)]), (30, 84, 30, 32), BLUE, (-0.3, 0.3, 0.8, 1.1))
    for pts in ([(20, 64), (22, 70), (21, 75)], [(53, 65), (52, 70), (53, 75)]):
        b.line(pts, BLUE[0])
    # 긴 목
    b.form(area([(25, 34), (24, 46), (22, 58), (26, 66), (36, 71), (45, 66), (48, 58), (45, 46), (45, 34)]), (33, 52, 15, 30), WOOL, (-0.5, 0.0, 0.45, 0.9),
           [(area([(22, 36), (48, 36), (47, 47), (38, 49), (28, 47)]), -1)])
    for x, y in ((30, 52), (34, 56), (39, 53), (31, 60), (38, 61), (43, 57)):
        b.line([(x, y), (x + 1, y + 1), (x + 2, y)], IVORY[2], smooth=False)
    b.lock([(49, 58), (46, 65), (40, 72), (37, 78)], (2, 2.2, 2.4, 2.4), IVORY, INK, base=2)
    b.lock([(22, 58), (27, 65), (35, 72), (40, 78)], (2.2, 2.4, 2.6, 2.6), IVORY, INK, base=2)
    # 얼굴
    face = area([(20, 27), (22, 17), (36, 13), (49, 17), (54, 27), (53, 36), (47, 44), (37, 47), (28, 45), (22, 38)])
    b.form(face, (34, 29, 19, 21), WOOL, (-0.5, -0.05, 0.4, 0.88), [(area([(18, 10), (56, 10), (56, 24), (45, 26), (32, 26), (18, 25)]), -1)])
    # 부리
    if last:
        b.form(area([(37, 41), (45, 44), (54, 45), (56, 47), (50, 51), (43, 50), (37, 46)]), (46, 45, 12, 6), bill[:3], (0, 0.7))
        b.fill(area([(39, 41), (47, 43), (54, 44), (53, 46.4), (46, 47), (40, 45)]), RED[0])
        b.form(area([(43, 45.4), (49, 45), (52, 46), (48, 48), (44, 47.6)]), (47, 45, 6, 3), ROSE, (-0.2, 0.7), edge=None)
    else:
        b.form(area([(37, 41), (46, 43), (57, 43.6), (55, 47), (49, 48), (41, 47)]), (46, 44, 12, 6), bill[:3], (0, 0.7))
    top = area([(35, 39), (37, 33), (41, 29), (45, 29), (49, 33), (54, 37), (60, 40), (62, 42.4), (59, 45), (52, 44.4), (44, 43.6), (37, 43)])
    b.form(top, (44, 38, 16, 10), bill, (-0.5, 0.15, 0.68))
    b.line([(36, 41), (44, 43), (52, 43.6), (60, 44)], LACQ[2])
    b.grid(45, 36, ["kk.", ".kk"], tone)
    b.grid(58, 40, [".rr", "rrr", "rr."], {"r": FOX[1]})
    # 벙거지
    b.form(area([(17, 16), (19, 8), (26, 3), (36, 2), (46, 3), (52, 8), (54, 17), (36, 21)]), (32, 12, 21, 13), HAIR, (0.05, 0.62, 0.93))
    b.form(area([(5, 16), (18, 13), (36, 15), (52, 14), (62, 17), (58, 21), (47, 24), (35, 24), (21, 22), (9, 20)]), (30, 24, 38, 12), HAIR, (-0.1, 0.55, 0.9))
    b.lock([(18, 14), (27, 17), (37, 18), (47, 17), (53, 14)], (1.4,) * 5, BRASS, INK, base=2)
    b.form(disc(38, 11, 3.4, 3.4), (38, 11, 4, 4), BRASS, (-0.1, 0.4, 0.8))
    b.grid(37, 10, ["RR", "Rr"], {"R": RED[2], "r": RED[1]})
    b.lock([(35, 4), (26, 3), (17, 7), (11, 15)], (1.4, 2, 2.4, 0.8), RED, INK, (0.3, 0.6))
    # 구슬 끈
    for x, y in ((20, 25), (20, 29), (20, 33), (21, 37), (23, 41), (25, 45), (29, 48), (33, 50), (37, 51), (41, 51)):
        b.grid(x - 1, y - 1, [".kk.", "kYyk", "kyxk", ".kk."], {"k": INK, "Y": BRASS[3], "y": BRASS[2], "x": BRASS[1]})
    # 이목구비
    for x, y, rows in GUARD_EYES[mood]:
        b.grid(x, y, rows, tone)
    if last:
        b.grid(25, 37, [".OOOO", "OOOO."], tone)
    # 창
    b.lock([(67, 20), (66, 78)], (1.3, 1.3), DIRT[1:4], INK)
    b.form(area([(67, 1), (70, 8), (69, 16), (65, 16), (64, 8)], False), (66, 9, 5, 12), STEEL, (-0.6, -0.1, 0.4, 0.8))
    b.line([(67, 2), (67, 15)], STEEL[1])
    b.lock([(67, 18), (66, 22), (64, 27)], (2, 3, 1.4), RED, INK, base=2)
    b.lock([(65, 17), (69, 17)], (1.2, 1.2), BRASS, INK, base=2)
    return b.done()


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


def main() -> None:
    out = {who: sheet([[draw(m) for m in moods]], S, S) for who, (draw, moods) in FACES.items()}
    for who, im in out.items():
        check(im, (S * len(FACES[who][1]), S), who)
    for who, im in out.items():
        save(im, f"face_{who}.png")
    (SHEETS / "faces_folk.json").write_text(
        json.dumps({who: moods for who, (_, moods) in FACES.items()}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
