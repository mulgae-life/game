"""호랑이 삼 형제 가운데 저주에 걸린 호랑이. 할머니 옷을 입고 떡을 달라던 그 호랑이다.

실행: python3 tools/art/tiger_cursetiger.py
결과: public/assets/boss_cursetiger.png/json(160x144, 6x3칸). 게임이 쓰는 노리개 그림은 den_shrine.py의 charm()이다.
줄: 0 할머니 흉내, 1 본성, 2 제정신이 듦(세 칸). 왼쪽을 본다. 발바닥 외곽선은 y=141.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Sequence

import numpy as np

from boss_kit import Big, drape, polar
from mob_kit import WHITE, Pt, Ramp, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
W, H = 160, 144
FLOOR = H - 3  # 발바닥 외곽선
OX = 84
NAMES = ["idle", "breathe", "ready", "strike", "cast", "hurt"]
IV, HAIR, RED, BRASS, ROSE, PUR, LAC, DI, PA, FIRE, LEAF = (
    P[k] for k in ("ivory", "hair", "red", "brass", "rose", "purple", "lacquer", "dirt", "paper", "fire", "leaf")
)
# 형제들의 주황 털과 갈리도록 저주에 바랜 누런 털. 자줏빛 옷과 보색이라 서로 돋보인다
FUR = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
FAR = [DI[0], BRASS[0], BRASS[1]]
PALE = [IV[0], IV[1], IV[2], IV[3]]
SOOT = [INK, HAIR[0], PUR[0], PUR[1]]  # 저주가 올라온 발과 꼬리 끝
JEO = [PUR[0], PUR[1], PUR[2], PUR[3]]
SKIRT = [IV[0], IV[1], IV[2], IV[3], WHITE]
SCARF = P["steel"][1:]  # 푸른 기 도는 흰 수건. 따뜻한 흰 볼털과 갈린다
CORD = [INK, HAIR[0], HAIR[1], HAIR[2]]
WOOD = [LAC[0], LAC[1], LAC[2], LAC[3]]


class Brush(Big):
    """부위 둘레만 잘라 셈한다. 칸이 커서 온 칸을 셈하면 한 장에 몇 초씩 걸린다. 그림은 Big과 같다"""

    def _window(self, pts: Sequence[Pt], r: float) -> tuple[int, int, int, int]:
        q = np.array([self.at(*p) for p in pts])
        # 곡선이 점 밖으로 부푸는 몫까지 넉넉히 잡는다
        (lx, ly), (hx, hy) = q.min(0), q.max(0)
        m = r + 4 + 0.25 * max(hx - lx, hy - ly)
        x0, y0 = max(0, math.floor(lx - m)), max(0, math.floor(ly - m))
        return x0, y0, max(x0 + 1, min(self.w, math.ceil(hx + m))), max(y0 + 1, min(self.h, math.ceil(hy + m)))

    def _part(self, box: tuple[int, int, int, int]) -> Big:
        x0, y0, x1, y1 = box
        s = Big(x1 - x0, y1 - y0)
        s.cv.im.paste(self.cv.im.crop(box))
        s.ang, s.piv, s.off = self.ang, self.piv, (self.off[0] - x0, self.off[1] - y0)
        return s

    def limb(self, pts: Sequence[Pt], radii: Sequence[float], ramp: Ramp, clip: np.ndarray | None = None, **kw) -> np.ndarray:
        x0, y0, x1, y1 = box = self._window(pts, max(radii))
        if x0 >= self.w or y0 >= self.h:
            return np.zeros((self.h, self.w), bool)
        s = self._part(box)
        m = np.zeros((self.h, self.w), bool)
        m[y0:y1, x0:x1] = s.limb(pts, radii, ramp, clip=None if clip is None else clip[y0:y1, x0:x1], **kw)
        self.cv.im.paste(s.cv.im, (x0, y0))
        return m

    def wedge(self, pts: Sequence[Pt], w: float, end: float = 0.4) -> np.ndarray:
        x0, y0, x1, y1 = box = self._window(pts, w)
        m = np.zeros((self.h, self.w), bool)
        if x0 < self.w and y0 < self.h:
            m[y0:y1, x0:x1] = self._part(box).wedge(pts, w, end)
        return m


def flat(a: Big, m: np.ndarray, c: str) -> None:
    a._put(m, np.zeros(m.shape, int), [c])


def unit(p: Pt, q: Pt) -> tuple[float, float, float]:
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = math.hypot(dx, dy) or 1
    return dx / n, dy / n, n


# ================================================================ 저주
def stripe(a: Big, m: np.ndarray, pts: Sequence[Pt], w: float, hook: Pt | None = None, lit: int = 0) -> None:
    """붓으로 그은 획 같은 줄무늬. hook은 끝이 꺾여 나가는 자리. lit이면 붉게 달아오른다"""
    g = a.wedge(pts, w, 0.5)
    if hook:
        x, y = pts[-1]
        g |= a.wedge([(x, y), (x + hook[0], y + hook[1])], max(0.9, w * 0.6), 0.4)
    g &= m
    if lit:
        flat(a, g, RED[1])
        core = a.wedge(pts, w * 0.55, 0.3) & m
        flat(a, core, RED[3] if lit > 1 else RED[2])
    else:
        flat(a, g, INK)


# 살에서 떨어져 나온 획. 글자처럼 보이지만 읽을 수 있는 글자는 아니다
WISPS = (
    ["......xx.", ".xx..xx..", "..xxxx.x.", "xx..xxxx.", ".xxxx....", "...xx..xx", "....xxxx."],
    ["xx.......", ".xx..xxx.", "..xxxx.xx", ".xx.....x", "xx..xx.xx", "x..xxxxx.", "....x...."],
    [".xxxx....", "xx..xx.x.", ".....xxx.", ".xxxxxx..", "xx..xx...", "x....xx.x", "......xxx"],
    ["...x...xx", "xx.xx.xx.", ".xxxxxx..", "...xx....", "..xx.xxx.", ".xx....xx", ".x......."],
)


def wisp(a: Big, x: float, y: float, k: int, c: str = PUR[3]) -> None:
    a.grid(x, y, WISPS[k % len(WISPS)], {"x": c})


def talisman(a: Big, x: float, y: float, rot: float = 0, k: int = 0, w: float = 9, h: float = 17, bend: float = 0) -> None:
    """붉은 부적. (x, y)는 붙은 윗변의 가운데"""
    keep = a.ang, a.piv, a.off
    x, y = a.at(x, y)
    a.pose(rot, (x, y))
    u = w / 2
    m = a.shape([(x - u, y), (x + u, y), (x + u + bend, y + h), (x - u + bend, y + h)], False)
    a._sep(m, INK, True)
    flat(a, m, RED[2])
    flat(a, m & np.roll(~m, 1, 1), RED[3])
    flat(a, m & (np.roll(~m, -1, 0) | np.roll(~m, -1, 1)), RED[1])

    def ln(*p: Pt) -> None:
        a.line([(x + i * u / 4.5 + bend * j / 17, y + j * h / 17) for i, j in p], INK, m)

    ln((-2, 3), (2, 3))
    ln((0, 2), (0, 7))
    if k % 2:
        ln((-2, 7), (2, 6), (-1, 10), (2, 11), (0, 14))
    else:
        ln((-2, 6), (-2, 9), (2, 9), (2, 6))
        ln((0, 9), (-1, 12), (2, 14))
    a.ang, a.piv, a.off = keep


def cord(a: Big, pts: Sequence[Pt], w: float = 2.0, clip: np.ndarray | None = None) -> None:
    """검은 밧줄. 꼰 마디마다 밝은 점을 찍어 어두운 바닥에서도 읽힌다"""
    m = a.limb(pts, [w] * len(pts), CORD[1:3], sep=INK, full=True, clip=clip)
    s = spline([a.at(*p) for p in pts], 40)
    acc = 0.0
    for p, q in zip(s, s[1:]):
        acc += math.hypot(*(q - p))
        if acc >= 3.4:
            acc = 0
            ux, uy, _ = unit(tuple(p), tuple(q))
            for t, c in ((-0.9, P["rock"][4]), (0.1, HAIR[3]), (1.0, HAIR[2])):
                px, py = q[0] - uy * w * t + ux * t, q[1] + ux * w * t + uy * t
                xi, yi = math.floor(px + 0.5), math.floor(py + 0.5)
                if 0 <= xi < a.w and 0 <= yi < a.h and m[yi, xi]:
                    a.cv.px(xi, yi, c)


# ================================================================ 네 눈의 가면
def mask(a: Big, x: float, y: float, rot: float, k: float = 1.0, eyes: str = "dull") -> None:
    """옻칠한 나무 가면. 위아래로 두 쌍의 눈이 났다"""
    keep = a.ang, a.piv, a.off
    x, y = a.at(x, y)
    a.pose(math.degrees(keep[0]) + rot, (x, y))
    m = a.shape([(x - 12 * k, y - 12 * k), (x, y - 15 * k), (x + 12 * k, y - 12 * k), (x + 13 * k, y), (x + 9 * k, y + 11 * k), (x, y + 16 * k), (x - 9 * k, y + 11 * k), (x - 13 * k, y)])
    a.puff(m, WOOD, 6 * k, sep=INK, full=True, bias=0.05)
    # 나뭇결과 금
    a.tone(a.wedge([(x + 9 * k, y - 11 * k), (x + 7 * k, y - 4 * k), (x + 10 * k, y + 2 * k)], 0.6) & m, WOOD, -1)
    # 흰 눈썹과 코
    for s in (-1, 1):
        a.limb([(x + s * 2.4 * k, y - 10.6 * k), (x + s * 6 * k, y - 12.4 * k), (x + s * 10 * k, y - 10.6 * k)], [1, 1.3, 0.7], IV[1:], clip=m)
    a.limb([(x, y - 5 * k), (x, y + 5.4 * k)], [1.4 * k, 2.4 * k], WOOD[1:], sep=WOOD[0], full=True, bias=0.2)
    glow = {"dull": (BRASS[1], BRASS[3], INK), "glow": (FIRE[2], FIRE[4], RED[1]), "off": (HAIR[1], HAIR[2], INK)}[eyes]
    for s in (-1, 1):
        for dy, r in ((-6.4, 3.6), (0.8, 3.2)):
            cx, cy = x + s * 6 * k, y + dy * k
            a.ell(cx, cy, r * k + 1, r * k * 0.86 + 0.8, [INK], clip=m)
            a.ell(cx, cy, r * k, r * k * 0.86, [glow[0], glow[1]], clip=m, bias=0.3)
            a.stamp(cx - 1, cy - 0.5, [(0, 0), (0, 1), (1, 0), (1, 1)] if eyes != "glow" else [(0, 0), (0, 1)], glow[2])
    # 이를 드러낸 입
    t = a.shape([(x - 7 * k, y + 7 * k), (x, y + 8.4 * k), (x + 7 * k, y + 7 * k), (x + 4 * k, y + 11.6 * k), (x, y + 13 * k), (x - 4 * k, y + 11.6 * k)], False) & m
    flat(a, t, INK)
    for i in (-4.4, -1.6, 1.2, 4):
        a.limb([(x + i * k, y + 8.6 * k), (x + i * k, y + 10.6 * k)], [0.8, 0.8], [IV[2]], clip=t)
    a.ang, a.piv, a.off = keep


# ================================================================ 얼굴
# k 먹, w 흰자, v 흰자 그늘, r 붉은 눈동자, o 눈꺼풀, g 불빛. 왼쪽이 먼 눈
EYES = {
    "sly": (
        ["..kkkk.", ".koookk", "kooookk", "kkkkkkk", "rkkrwwk", "wrrrwk.", ".kkkk.."],
        ["...kkkkkk..", ".kkoooooKk.", "koooooooooK", "kkkkkkkkkkk", "krkkrwwwwvk", "krkkrwwwwvk", ".krrwwwwvk.", "..kkkkkkk.."],
    ),
    "greedy": (
        [".kkkkk.", "kwwwwwk", "kwrrwwk", "wrkkrwk", "wrkkrwk", "kwrrwvk", "kwwwvvk", ".kkkkk."],
        ["..kkkkkk..", ".kwwwwwwk.", "kwwwwwwwwk", "kwrrrwwwwk", "krrkrrwwvk", "krrkrrwwvk", "kwrrrwwvvk", ".kwwwvvvk.", "..kkkkkk.."],
    ),
    "rage": (
        ["kk.....", "kkkk...", "kwwkkk.", "krkwwkk", "krkkwwk", ".kwwwk.", "..kkk.."],
        [".........kk", "......kkkkk", "...kkkkwwwk", ".kkkrrwwwwk", "kkwrkkrwwvk", "kwwrkkrwvk.", ".kwwrrwvk..", "..kkkkkk..."],
    ),
    "glow": (
        ["kk.....", "krkk...", "kgrrkk.", "kggggrk", "krgggrk", ".krrrk.", "..kkk.."],
        [".........kk", "......kkkrk", "...kkkrrggk", ".kkrrggggrk", "krrgggggrk.", "krggggrrk..", ".krrrrkk...", "..kkkkk...."],
    ),
    # 제정신이 든 눈. 갈색 눈동자가 제 앞발을 내려다본다
    "lost": (
        [".kkkkk.", "kwwwwwk", "kwwwwwk", "kwwwwwk", "kbbbwwk", "kkkbwvk", "kbbbvvk", ".kkkkk."],
        ["..kkkkkk..", ".kwwwwwwk.", "kwwwwwwwwk", "kwwwwwwwwk", "kwwwwwwwwk", "kwbbbwwwvk", "kwkkbwwvvk", ".kbbbvvvk.", "..kkkkkk.."],
    ),
    "lostshut": (
        [".......", ".ooooo.", "ooooooo", "kooooOk", "kkoookk", ".kkkkk.", "k..k..k"],
        ["..........", "..oooooo..", ".oooooooO.", "ooooooooOO", "koooooooOk", "kkoooooOkk", ".kkkkkkkk.", "k..k..k..k"],
    ),
    "shut": (["kk.....", "kkkk...", "..kkkk.", "....kkk", "..kkkk.", "kkkk...", "kk....."], [".......kkk", "....kkkkk.", ".kkkkk....", "kkk.......", ".kkkkk....", "....kkkkk.", ".......kkk"]),
}


# 이마의 '王'이 저주에 뒤틀린 꼴. 숨 쉴 때 번갈아 쓴다
BROW = (
    ["xxxxxxxx..", "....xx..x.", "..xxxxxx..", "x...xx....", ".xxxxxxxxx", "....x....x", "..xx......"],
    ["x.xxxxxx..", ".x..xx....", "....xx..x.", ".xxxxxxx..", "x...xx....", ".x..x..xxx", "..xxxxxx.."],
)
# 저주가 풀리면 여느 호랑이의 이마 줄무늬로 돌아온다
CALM_BROW = ["..........", "xxx....xxx", "..xxxxxx..", "..........", ".xxx..xxx.", "...xxxx...", ".........."]


@dataclass(frozen=True)
class Face:
    eyes: str = "sly"
    gape: float = 0  # 입이 벌어진 정도
    ph: float = 0  # 줄무늬가 꿈틀거린 정도
    lit: int = 0
    ears: float = 0  # 귀가 눕는 정도
    drool: bool = False
    calm: bool = False  # 저주가 풀렸다. 이를 드러내지 않고 이마의 획도 반듯하다


def ear(a: Big, x: float, y: float, r: float, far: bool, back: float) -> None:
    k = 1 - back * 0.45
    a.ell(x, y + back * 3, r, r * k, [HAIR[0], HAIR[0], HAIR[1], HAIR[2]], sep=INK, full=True)
    a.ell(x - 0.8, y + 1.6 + back * 3, r - 3, (r - 3) * k, ROSE[:2] if far else ROSE, bias=-0.1)


def visage(a: Big, x: float, y: float, f: Face, hood: bool) -> np.ndarray:
    """민화 호랑이 얼굴. (x, y)는 머리통 가운데"""
    lit, ph = f.lit, f.ph
    # 볼털. 뭉치 사이는 옅게, 바깥은 먹선으로 가른다
    ruff = np.zeros((a.h, a.w), bool)
    for r, c, t, w, fr in (
        ((x - 17, y + 4), (x - 23, y + 8), (x - 28, y + 9), 4.6, FUR), ((x - 14, y + 10), (x - 20, y + 15), (x - 24, y + 18), 4.6, PALE),
        ((x + 5, y + 14), (x + 10, y + 21), (x + 13, y + 27), 5.4, PALE), ((x + 10, y + 12), (x + 18, y + 18), (x + 24, y + 23), 5.6, PALE), ((x + 14, y + 7), (x + 23, y + 11), (x + 31, y + 14), 5.6, PALE),
        ((x + 16, y + 1), (x + 25, y + 4), (x + 33, y + 5), 6.4, FUR),
    ):
        ruff = ruff | a.limb([r, c, t], [w, w * 0.8, 0.5], fr, sep=fr[0], full=True, bias=0.1)
    a._sep(ruff, INK, True)
    skull = a.shape([(x - 22, y - 6), (x - 15, y - 17), (x, y - 21), (x + 15, y - 17), (x + 24, y - 5), (x + 23, y + 8), (x + 12, y + 17), (x - 4, y + 19), (x - 17, y + 14), (x - 23, y + 5)])
    a.puff(skull, FUR, 14, sep=INK, full=True, bias=0.08)
    # 흰 볼과 눈 둘레
    for cx, cy, rx, ry in ((x + 11, y + 13, 13, 8), (x + 17, y + 7, 7, 7), (x - 18, y + 9, 5.6, 7), (x + 9, y - 4, 9, 7.4), (x - 15, y - 3, 6, 6.6)):
        a.ell(cx, cy, rx, ry, PALE[1:], clip=skull, bias=0.24)
    # 아래턱
    mx, my = x - 9, y + 9
    g = f.gape
    if g:
        a.ell(mx + 1, my + 7 + g * 0.7, 11.5, 6 + g * 0.35, PALE, sep=INK, full=True, bias=0.05)
        m = a.shape([(mx - 13, my + 2), (mx + 1, my + 3), (mx + 16, my + 1), (mx + 13, my + 5 + g * 0.6), (mx + 7, my + 8 + g), (mx - 3, my + 8 + g), (mx - 10, my + 5 + g * 0.6)])
        a._sep(m, INK, True)
        flat(a, m, RED[0])
        a.ell(mx, my + 7 + g, 7, 3 + g * 0.32, ROSE, clip=m, sep=INK)
        for tx in (mx - 4.6, mx + 6) if g > 5 else ():
            a.poly([(tx - 1.6, my + 8 + g * 0.8), (tx + 1.6, my + 8 + g * 0.8), (tx, my + 2 + g * 0.55)], IV[3])
    else:
        a.ell(mx + 1, my + 9, 12, 7, PALE, sep=INK, full=True, bias=0)
    # 주둥이 두 덩이
    a.ell(mx - 6.4, my + 1.4, 8.6, 6.8, PALE, sep=IV[0], full=True, bias=0.24)
    a.ell(mx + 8, my + 1.8, 10.6, 7.4, PALE, sep=IV[0], full=True, bias=0.24)
    lip = [(mx - 15, my + 3), (mx - 11, my + 7), (mx - 5, my + 8), (mx - 0.6, my + 4), (mx + 5, my + 9), (mx + 13, my + 8.6), (mx + 20, my + 3), (mx + 21.6, my - 3)]
    if f.calm and not g:
        # 입꼬리가 처진 채 반쯤 벌어졌다
        lip = [(mx - 13, my + 9), (mx - 7, my + 7.6), (mx - 0.6, my + 5), (mx + 7, my + 8), (mx + 15, my + 10)]
        m = a.shape([(mx - 5, my + 8), (mx - 0.6, my + 6), (mx + 5, my + 8), (mx + 4, my + 12), (mx - 0.6, my + 13.4), (mx - 4.6, my + 12)])
        flat(a, m, RED[0])
        a.ell(mx, my + 12, 3, 1.8, ROSE[1:], clip=m)
        a._sep(m, INK, True)
    flat(a, a.wedge(lip, 1.2, 0.8), INK)
    a.line([(mx - 0.6, my), (mx - 0.6, my + 4)], INK)
    if not g and not f.calm:
        # 귀밑까지 찢어진 웃음
        m = a.shape([(mx - 15, my + 3), (mx - 8, my + 7.4), (mx - 0.6, my + 6), (mx + 8, my + 8), (mx + 16, my + 5), (mx + 22, my - 3), (mx + 20, my + 6), (mx + 11, my + 13), (mx - 1, my + 14), (mx - 11, my + 10)])
        flat(a, m, INK)
        p = np.pad(m, 1)
        t = m & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
        flat(a, t, IV[3])
        for i in range(-12, 21, 4):
            a.line([(mx + i, my + 2), (mx + i, my + 15)], IV[1], t)
    ln = 6 + min(4, g * 0.3)
    if g > 4:
        for tx in range(-5, 8, 3):
            a.poly([(mx + tx - 1.2, my + 6.4), (mx + tx + 1.2, my + 6.4), (mx + tx, my + 9)], IV[3])
    for tx, ty, s in ((mx - 9, my + 7, 0), (mx + 10, my + 8, 0)) if g or not f.calm else ():
        a.poly([(tx - 2.6, ty - 1), (tx + 2.6, ty - 1), (tx + s, ty + ln)], IV[3], sep=INK, full=True)
        a.line([(tx + 1.4, ty), (tx + 0.4, ty + ln - 2)], IV[1])
    for i, j in ((-10, 0), (-7, 3), (-11, 3), (8, 1), (12, 3), (13, 0)):
        a.px([(mx + i, my + j)], HAIR[2])
    # 코. 눈 사이에서 내려온 콧등
    a.limb([(mx + 0.6, my - 13), (mx - 0.4, my - 5)], [3.4, 4.4], FUR[1:], clip=skull, bias=0.1)
    a.puff(a.shape([(mx - 6, my - 5), (mx - 1, my - 7), (mx + 4.6, my - 5), (mx + 3, my - 1), (mx - 0.6, my + 1.4), (mx - 4.6, my - 1)]), [RED[0], ROSE[0], ROSE[1], ROSE[2]], 4, sep=INK, full=True, bias=0.05)
    a.px([(mx - 3, my - 1.6), (mx + 2, my - 1.6)], INK)
    # 줄무늬. 획이 숨 쉴 때마다 꿈틀거린다
    q = math.sin(ph)
    a.grid(x - 9, y - 16, CALM_BROW if f.calm else BROW[0 if q < 0.5 else 1], {"x": RED[2] if lit else INK})
    ruff = a._alpha() & a.poly_mask([(x + 17, y - 4), (x + 36, y - 4), (x + 36, y + 24), (x + 12, y + 24)])
    for i, (x1, y1, x0, y0) in enumerate(((31, 3, 18, 1), (29, 12, 17, 8), (24, 20, 13, 14))):
        s = math.sin(ph + i * 2)
        stripe(a, ruff, [(x + x1, y + y1), (x + (x1 + x0) / 2, y + (y1 + y0) / 2 + 1.4 + s * 0.8), (x + x0, y + y0)], 1.2, (-1 - s, -2), lit)
    for dy in (1, 7):
        stripe(a, skull, [(x - 24, y + dy + q), (x - 18, y + dy + 1)], 1.5, None, lit)
    # 눈
    far, near = EYES[f.eyes]
    lg = {"k": INK, "K": INK, "w": WHITE, "v": IV[2], "r": RED[2], "o": FUR[2], "g": FIRE[4], "b": LAC[3], "O": FUR[1]}
    if f.calm:
        lg["o"] = FUR[3]
    if f.eyes == "glow":
        lg["r"] = FIRE[2]
    dy = -7
    a.grid(x - 19, y + dy, far, lg)
    a.grid(x + 3, y + dy - (1 if f.eyes == "greedy" else 0), near, lg)
    if f.drool:
        a.line([(mx - 6, my + 12 + g * 0.2), (mx - 6, my + 17 + g)], P["blue"][4])
        a.ell(mx - 6, my + 19 + g, 1.4, 1.9, [P["blue"][3], P["blue"][4]], sep=INK, full=True)
    return skull


def whiskers(a: Big, x: float, y: float) -> None:
    """외곽선을 두른 뒤에 긋는다. 먼저 그으면 먹선이 덮어 굵어진다"""
    mx, my = x - 9, y + 9
    for p in ([(mx + 14, my + 1), (mx + 22, my - 1), (mx + 30, my + 1)], [(mx + 14, my + 4), (mx + 22, my + 4), (mx + 29, my + 8)],
              [(mx - 13, my + 1), (mx - 19, my - 2), (mx - 25, my - 1)], [(mx - 13, my + 4), (mx - 19, my + 4), (mx - 24, my + 7)]):
        a.line(p, WHITE)


def bloom(a: Big, x: float, y: float, m: np.ndarray) -> None:
    """수건의 자잘한 꽃무늬"""
    fx, fy = a.ip(x, y)
    for dx, dy, c in ((0, -1, ROSE[1]), (-1, 0, ROSE[1]), (1, 0, ROSE[1]), (0, 1, ROSE[1]), (0, 0, BRASS[3])):
        if 0 <= fy + dy < a.h and 0 <= fx + dx < a.w and m[fy + dy, fx + dx]:
            a.cv.px(fx + dx, fy + dy, c)


def hood_back(a: Big, x: float, y: float, slip: float) -> None:
    """머릿수건의 뒤쪽"""
    m = a.shape([(x - 24, y - 6), (x - 17, y - 21 + slip), (x, y - 27 + slip), (x + 18, y - 23 + slip), (x + 30, y - 7 + slip), (x + 31, y + 10), (x + 22, y + 24), (x + 8, y + 28), (x - 10, y + 24)])
    a.puff(m, SCARF, 10, sep=INK, full=True, bias=-0.05)
    for p in ([(x + 28, y - 4), (x + 27, y + 8), (x + 20, y + 18)], [(x + 24, y + 16), (x + 14, y + 22)]):
        a.fold(p, m, SCARF, 1.1)


def hood_front(a: Big, x: float, y: float, slip: float) -> None:
    """이마를 덮는 앞단과 턱 밑 매듭"""
    m = a.shape([(x - 24, y - 5), (x - 21, y - 16 + slip), (x - 10, y - 25 + slip), (x + 4, y - 27 + slip), (x + 18, y - 22 + slip), (x + 27, y - 8 + slip), (x + 25, y - 6 + slip), (x + 16, y - 15 + slip), (x + 2, y - 18.4 + slip), (x - 12, y - 16 + slip)])
    a.puff(m, SCARF, 7, sep=INK, full=True, bias=0)
    for p in ([(x - 10, y - 24 + slip), (x - 8, y - 15 + slip)], [(x + 8, y - 26 + slip), (x + 9, y - 14 + slip)]):
        a.fold(p, m, SCARF, 1)
    for i, j in ((-18, -14), (-7, -21), (4, -22), (15, -18), (22, -11)):
        bloom(a, x + i, y + j + slip, m)


def hood_knot(a: Big, x: float, y: float, sway: float) -> None:
    for t in ((-9 + sway, 10), (3 + sway, 13)):
        a.limb([(x, y), (x + t[0] * 0.6, y + t[1] * 0.5), (x + t[0], y + t[1])], [1.6, 3.4, 2.6], SCARF, sep=INK, full=True)
    a.ell(x, y, 3.6, 3.2, SCARF, sep=INK, full=True)


# ================================================================ 앞발과 팔
def paw(a: Big, x: float, y: float) -> None:
    """쥔 앞발. 발톱이 왼쪽으로 삐져나온다"""
    a.ell(x, y, 7.6, 6.8, SOOT, sep=INK, full=True, bias=0.1)
    for j in (-3, 0.4, 3.8):
        a.limb([(x - 5, y + j), (x - 10, y + j + 1.4)], [1.5, 0.5], [IV[2], IV[3]], sep=INK, full=True)


def talon(a: Big, x: float, y: float, deg: float, k: float = 1.0) -> None:
    """활짝 편 앞발. deg는 발가락이 향하는 쪽"""
    a.ell(x, y, 7.6 * k, 7 * k, SOOT, sep=INK, full=True, bias=0.1)
    for t in (-54, -18, 18, 54):
        c = polar((x, y), deg + t, 7 * k)
        a.limb([c, polar((x, y), deg + t * 0.8, 12 * k), polar((x, y), deg + t * 0.55, 17 * k)], [2, 1.5, 0.5], [IV[1], IV[2], IV[3]], sep=INK, full=True)
        a.ell(*c, 3.2 * k, 3.2 * k, SOOT, sep=INK, full=True, bias=0.15)
    a.ell(x, y, 5.6 * k, 5 * k, SOOT, bias=0.1)
    a.ell(x + 0.5, y + 0.8, 3.4 * k, 2.8 * k, ROSE[:2], bias=0)


def forearm(a: Big, el: Pt, hd: Pt, far: bool, ph: float, lit: int, r: float = 8.6) -> np.ndarray:
    ux, uy, n = unit(el, hd)
    m = a.limb([el, ((el[0] + hd[0]) / 2, (el[1] + hd[1]) / 2), hd], [r, r * 0.95, r * 0.78], FAR if far else FUR, sep=INK, full=True, bias=0 if far else 0.06, tip=(SOOT, 0.74))
    for i, t in enumerate((0.3, 0.52, 0.72)):
        s = math.sin(ph + i * 2.1)
        cx, cy = el[0] + ux * n * t, el[1] + uy * n * t
        side = 1 if i % 2 else -1
        stripe(a, m, [(cx - uy * r * side + ux * s, cy + ux * r * side), (cx + ux * 1.6, cy + uy * 1.6), (cx + uy * r * 0.4 * side, cy - ux * r * 0.4 * side)], 1.5, (ux * 2.6, uy * 2.6), lit)
    return m


def arm(a: Big, sh: Pt, el: Pt, hd: Pt, far: bool, ph: float = 0, lit: int = 0, bind: bool = False) -> None:
    """작은 저고리에 억지로 낀 굵은 팔"""
    forearm(a, el, hd, far, ph, lit)
    jr = JEO[:3] if far else JEO
    m = a.limb([sh, ((sh[0] + el[0]) / 2, (sh[1] + el[1]) / 2), el], [13, 12, 10.4], jr, sep=INK, full=True)
    ux, uy, n = unit(sh, el)
    for t0, s0, t1, s1 in ((n - 10, -8, n - 3, -1), (n - 2, 8, n - 10, 1), (2, 8, 11, 3)):
        a.fold([(sh[0] + ux * t0 - uy * s0, sh[1] + uy * t0 + ux * s0), (sh[0] + ux * t1 - uy * s1, sh[1] + uy * t1 + ux * s1)], m, jr, 1.3)
    vx, vy, _ = unit(el, hd)
    c = (el[0] + vx * 5, el[1] + vy * 5)
    a.band([(c[0] - vy * 9, c[1] + vx * 9), (c[0] + vx * 1.6, c[1] + vy * 1.6), (c[0] + vy * 9, c[1] - vx * 9)], 2.4, IV[1:3] if far else IV[1:], sep=INK)
    if bind:
        for t in (0.62, 0.78):
            p = (el[0] + (hd[0] - el[0]) * t, el[1] + (hd[1] - el[1]) * t)
            cord(a, [(p[0] - vy * 8, p[1] + vx * 8), (p[0] + vx, p[1] + vy), (p[0] + vy * 8, p[1] - vx * 8)], 1.5)


# ================================================================ 떡 광주리
def cake(a: Big, x: float, y: float, k: int) -> None:
    r = ([ROSE[0], ROSE[1], ROSE[2]], [IV[1], IV[2], IV[3]], [LEAF[2], LEAF[3], LEAF[4]])[k % 3]
    a.ell(x, y, 5, 3.8, r, sep=INK, full=True, bias=0.2)
    a.line([(x - 2, y), (x + 1, y - 1)], r[0])


def basket(a: Big, x: float, y: float, tilt: float = 0, full: bool = True) -> None:
    """대오리로 엮은 광주리. (x, y)는 아가리 가운데"""
    keep = a.ang, a.piv, a.off
    a.pose(tilt, (x, y))
    a.ell(x, y, 21, 5.4, [DI[0], DI[1]], sep=INK, full=True)
    if full:
        for i, (cx, cy) in enumerate(((-12, -1), (12, -1), (-3, -2), (5, -4), (-7, -6), (0, -9))):
            cake(a, x + cx, y + cy, i)
    m = a.shape([(x - 21, y), (x - 12, y + 4), (x, y + 5.4), (x + 12, y + 4), (x + 21, y), (x + 17, y + 11), (x + 10, y + 15), (x - 10, y + 15), (x - 17, y + 11)], False)
    a.puff(m, DI[2:], 7, sep=INK, full=True)
    for j in range(4):
        for i in range(-20, 21, 4):
            sx = x + i + (j % 2) * 2
            a.tone(a.wedge([(sx, y + 4 + j * 3), (sx + 1, y + 5 + j * 3)], 0.6, 0.6) & m, DI[2:], -1)
    a.limb([(x - 21, y), (x - 11, y + 4.4), (x, y + 5.8), (x + 11, y + 4.4), (x + 21, y)], [1.7] * 5, DI[2:], sep=INK, full=True, bias=0.2)
    a.ang, a.piv, a.off = keep


# ================================================================ 첫 줄: 할머니 흉내
@dataclass(frozen=True)
class Granny:
    head: Pt = (58, 50)
    tilt: float = -4
    face: Face = Face()
    lean: float = 0
    off: Pt = (0, 0)
    far_arm: tuple[Pt, Pt] = ((34, 92), (22, 102))
    near_arm: tuple[Pt, Pt] = ((119, 96), (66, 106))
    far_hand: str = "paw"
    near_hand: str = "paw"
    basket: tuple[float, float, float] | None = (42, 94, 0)
    tail: tuple[Pt, ...] = ((112, 126), (134, 131), (147, 118), (141, 102), (149, 92))
    feet: tuple[Pt, Pt] = ((70, 137), (112, 137))
    slip: float = 0
    sway: float = 0
    ph: float = 0
    mask: tuple[float, float, float] = (24, -10, 20)
    mask_eyes: str = "dull"
    cakes: tuple[tuple[int, int, int], ...] = ()  # 허공에 튄 떡
    slips: tuple[tuple[float, float, float, int], ...] = ()  # 허공의 부적 (x, y, 각도, 글씨)
    wisps: tuple[tuple[int, int, int], ...] = ()  # 떨어져 나온 획
    snakes: tuple[tuple[tuple[Pt, ...], float, int], ...] = ()  # 등 뒤에서 뱀처럼 일어선 밧줄 (자리, 끝에 묶인 부적의 각도, 글씨)


def rise(a: Big, d: "Granny | Prowl") -> None:
    for pts, rot, k in d.snakes:
        cord(a, pts, 2.0)
        talisman(a, pts[-1][0], pts[-1][1] - 1, rot, k, 8, 15, 1.2 if k % 2 else -1.2)


def loose(a: Big, d: "Granny | Prowl | Dazed") -> None:
    """허공에 떠 있는 것"""
    for x, y, rot, k in d.slips:
        talisman(a, x, y, rot, k, 8, 14, 1.5 if k % 2 else -1.5)
    for c in d.cakes:
        cake(a, *c)
    for w in d.wisps:
        wisp(a, *w, RED[3] if d.face.lit else PUR[3])


def foot(a: Big, x: float, y: float) -> None:
    m = a.shape([(x + 12, y - 4), (x + 12, y + 3), (x - 12, y + 3), (x - 15, y), (x - 11, y - 5), (x, y - 7)]) & (a.yy < FLOOR)
    a.puff(m, SOOT, 5, sep=INK, full=True, bias=0.1)
    for i in (-13, -8, -3):
        a.limb([(x + i, y + 1), (x + i - 2, y + 3)], [1.3, 0.6], [IV[2], IV[3]], sep=INK, full=True, clip=a.yy < FLOOR)


def tail(a: Big, pts: Sequence[Pt], ph: float, lit: int = 0) -> None:
    n = len(pts)
    m = a.limb(pts, [5.4 - 1.0 * i / (n - 1) for i in range(n)], FUR, sep=INK, full=True, tip=(SOOT, 0.82))
    s = spline([a.at(*p) for p in pts], 24)
    keep = a.ang, a.piv, a.off
    a.pose()
    for i, k in enumerate(range(16, int(len(s) * 0.82), 11)):
        ux, uy, _ = unit(tuple(s[k - 1]), tuple(s[k]))
        x, y = s[k]
        w = 1.4 + 0.3 * math.sin(ph + i)
        stripe(a, m, [(x - uy * 6, y + ux * 6), (x + ux * 1.5, y + uy * 1.5), (x + uy * 3, y - ux * 3)], w, (ux * 2.4, uy * 2.4), lit)
    a.ang, a.piv, a.off = keep


def granny(d: Granny) -> Big:
    a = Brush(W, H)
    up = (d.lean, (88, 118), d.off)
    lit = d.face.lit

    def world(p: Pt) -> Pt:
        a.pose(*up)
        r = a.at(*p)
        a.pose()
        return r

    rise(a, d)
    tail(a, d.tail, d.ph, lit)
    arm(a, world((62, 72)), *d.far_arm, True, d.ph, lit)
    foot(a, *d.feet[1])
    foot(a, *d.feet[0])
    a.pose(*up)
    # 저고리와 치마 사이로 비집고 나온 배
    belly = a.shape([(56, 86), (90, 82), (122, 86), (126, 98), (120, 108), (90, 112), (58, 108), (52, 98)])
    a.puff(belly, FUR, 12, sep=INK, full=True)
    a.ell(68, 97, 16, 12, PALE, clip=belly, bias=0.1)
    for i, x in enumerate((92, 101, 110, 118)):
        s = math.sin(d.ph + i * 1.7)
        stripe(a, belly, [(x + 4, 86), (x + 1 + s, 94), (x - 2, 101)], 1.8, (-3, 1 + s), lit)
    a.pose()
    # 치마
    (l0, y0), (r0, y1) = world((56, 101)), world((121, 101))
    top = (y0 + y1) / 2
    skirt = drape(a, [(l0, r0, top), (l0 - 5, r0 + 5, top + 12), (48 + d.sway * 0.4, 132 + d.sway, 134)], SKIRT[1:], 7, 0.1, 1.4)
    # 끌린 밑단의 때
    a.tone(skirt & (a.yy > 128 + 2.4 * np.sin(a.xx * 0.7) + np.sin(a.xx * 1.9)), SKIRT[:4], -1)
    a.band([(l0 - 1, top), ((l0 + r0) / 2, top + 3.4), (r0 + 1, top)], 2.6, JEO[1:], sep=INK)
    # 기운 자리
    patch = a.shape([(108, 117), (118, 116), (119, 126), (109, 127)], False) & skirt
    a._sep(patch, IV[0], True)
    a.puff(patch, [PA[0], PA[1], PA[2]], 4)
    for p in ((107, 119), (107, 123), (120, 119), (120, 124), (111, 115), (115, 115), (112, 128), (116, 128)):
        a.px([p], HAIR[0])
    a.pose(*up)
    jeo = a.shape([(56, 62), (66, 50), (82, 40), (102, 39), (118, 50), (126, 68), (124, 84), (112, 91), (92, 90), (72, 92), (57, 90), (51, 76)])
    a.puff(jeo, JEO, 16, sep=INK, full=True, bias=-0.02)
    for p, w in (([(119, 78), (108, 74), (98, 76)], 1.4), ([(114, 88), (104, 82), (94, 84)], 1.4), ([(108, 44), (104, 54), (106, 62)], 1.2)):
        a.fold(p, jeo, JEO, w)
    # 동정과 옷고름
    a.limb([(82, 58), (80, 70), (72, 80), (64, 90)], [2.2] * 4, IV[1:], sep=INK, full=True, clip=jeo)
    a.pose()
    cord(a, [world(p) for p in ((56, 84), (76, 80), (100, 66), (122, 58))], 2.2)
    cord(a, [world(p) for p in ((54, 104), (80, 108), (106, 102), (126, 94))], 2.2)
    cord(a, [(50 + d.sway * 0.3, 124), (76, 121), (104, 112), (128, 108)], 2.0, clip=skirt)
    if d.head[0] < 66:  # 고개를 젖히면 턱에 가려 조각만 남는다
        talisman(a, *world((97, 71)), 8 + d.lean, 0)
    talisman(a, 84 + d.sway * 0.4, 113, -6 - d.sway, 1, 8, 15)

    hx, hy = d.head
    a.pose(d.tilt, (hx, hy + 14))
    hood_back(a, hx, hy, d.slip)
    ear(a, hx - 14, hy - 23 + d.slip * 0.4, 7.4, True, d.face.ears)
    ear(a, hx + 10, hy - 26 + d.slip * 0.4, 8, False, d.face.ears)
    visage(a, hx, hy, d.face, True)
    hood_front(a, hx, hy, d.slip)
    hood_knot(a, hx + 2, hy + 29 + d.face.gape * 0.3, d.sway * 0.6)
    x, y, r = d.mask
    a.line([(hx - 22, hy - 10 + d.slip), (hx + 2, hy - 17 + d.slip), (hx + x, hy + y - 4)], INK)
    mask(a, hx + x, hy + y, r, 0.9, d.mask_eyes)
    a.pose()

    if d.basket:
        basket(a, *d.basket)
    if d.far_hand == "paw":
        paw(a, *d.far_arm[1])
    else:
        talon(a, *d.far_arm[1], float(d.far_hand))
    arm(a, world((112, 66)), *d.near_arm, False, d.ph, lit, True)
    if d.near_hand == "paw":
        paw(a, *d.near_arm[1])
    else:
        talon(a, *d.near_arm[1], float(d.near_hand), 1.15)
    loose(a, d)
    return a


def finish(a: Big, head: Pt, tilt: float, whisk: bool = True) -> Big:
    a.pose()
    # 부위 사이에 난 한 점짜리 구멍
    solid = np.pad(a._alpha(), 1)
    flat(a, ~solid[1:-1, 1:-1] & solid[:-2, 1:-1] & solid[2:, 1:-1] & solid[1:-1, :-2] & solid[1:-1, 2:], INK)
    a.outline()
    if whisk:
        a.pose(tilt, (head[0], head[1] + 14))
        whiskers(a, *head)
        a.pose()
    return a


# ================================================================ 둘째 줄: 본성
Limb = tuple[tuple[float, float, float], ...]  # 어깨에서 발목까지 (x, y, 굵기)


@dataclass(frozen=True)
class Prowl:
    head: Pt = (40, 90)
    tilt: float = 0
    face: Face = Face("rage", 7)
    spine: Limb = ((58, 100, 18), (78, 82, 24), (102, 90, 18), (122, 96, 18))
    ff: Limb = ((52, 102, 10), (32, 114, 8), (20, 130, 6))
    nf: Limb = ((80, 92, 14), (94, 110, 10), (74, 126, 8), (62, 132, 7))
    fh: Limb = ((104, 104, 12), (94, 122, 8), (100, 132, 6))
    nh: Limb = ((124, 104, 19), (118, 118, 12), (130, 130, 7))
    paws: tuple[Pt, Pt, Pt, Pt] = ((18, 134), (60, 134), (92, 135), (122, 135))  # 먼 앞, 앞, 먼 뒤, 뒤
    reach: tuple[float | None, float | None] = (None, None)  # 앞발을 편 방향. None이면 땅을 딛는다
    tail: tuple[Pt, ...] = ((136, 96), (150, 88), (150, 70), (142, 56), (148, 42))
    ph: float = 0
    mask: tuple[float, float, float] = (9, -9, 12)
    mask_eyes: str = "glow"
    flap: float = 0  # 옷자락과 수건이 날리는 정도
    cakes: tuple[tuple[int, int, int], ...] = ()
    slips: tuple[tuple[float, float, float, int], ...] = ()
    wisps: tuple[tuple[int, int, int], ...] = ()
    snakes: tuple[tuple[tuple[Pt, ...], float, int], ...] = (
        (((74, 72), (70, 52), (80, 40), (74, 26), (62, 22)), 6, 0), (((96, 72), (104, 54), (98, 40), (108, 28), (120, 28)), -8, 1))


def limb_fur(a: Big, g: Limb, far: bool, ph: float, lit: int, cut: float = 0.72) -> np.ndarray:
    pts = [(x, y) for x, y, _ in g]
    m = a.limb(pts, [r for *_, r in g], FAR if far else FUR, sep=INK, full=True, bias=0 if far else 0.06, tip=(SOOT, cut))
    s = spline([(*a.at(x, y), r) for x, y, r in g], 24)
    n = len(s)
    for i, t in enumerate((0.24, 0.4, 0.55, 0.68)):
        k = int(n * t)
        ux, uy, _ = unit(tuple(s[k - 1][:2]), tuple(s[k][:2]))
        x, y, r = s[k]
        q = math.sin(ph + i * 1.9)
        side = 1 if i % 2 else -1
        stripe(a, m, [(x - uy * r * side, y + ux * r * side), (x + ux * 2, y + uy * 2 + q), (x + uy * r * 0.3 * side, y - ux * r * 0.3 * side)], 1.7, (ux * 3, uy * 3 + q), lit)
    return m


def ground_paw(a: Big, x: float, y: float, far: bool) -> None:
    """땅을 움켜쥔 앞발"""
    ink = a.yy < FLOOR
    a.puff(a.shape([(x + 11, y - 4), (x + 11, y + 4), (x - 10, y + 5), (x - 13, y + 1), (x - 9, y - 6), (x, y - 8)]) & ink, SOOT, 6, sep=INK, full=True, bias=0 if far else 0.12)
    for i in (-11, -5, 1):
        a.limb([(x + i, y + 1), (x + i - 4, y + 2.4), (x + i - 5, y + 6)], [1.9, 1.6, 0.5], [IV[1], IV[2], IV[3]], sep=INK, full=True, clip=ink)


def prowl(d: Prowl) -> Big:
    a = Brush(W, H)
    lit, ph = d.face.lit, d.ph
    rise(a, d)
    tail(a, d.tail, ph, lit)
    limb_fur(a, d.fh, True, ph, lit)
    ground_paw(a, *d.paws[2], True)
    limb_fur(a, d.ff, True, ph, lit)
    if d.reach[0] is None:
        ground_paw(a, *d.paws[0], True)
    else:
        talon(a, *d.paws[0], d.reach[0], 1.05)
    sp = [(x, y) for x, y, _ in d.spine]
    body = a.limb(sp, [r for *_, r in d.spine], FUR, sep=INK, full=True)
    (sx, sy, sr), (wx, wy, wr), (hx, hy, hr) = d.spine[1:]
    # 등줄기의 획. 살아 있는 글자처럼 저마다 다르게 꺾인다
    for i in range(6):
        t = i / 5
        x, y, r = sx + 12 + (hx - sx) * t, sy + (hy - sy) * t, sr + (hr - sr) * t
        q = math.sin(ph + i * 1.8)
        stripe(a, body, [(x + 3, y - r - 2), (x + q, y - r * 0.5), (x - 4 + q, y - r * 0.05)], 2.0, (5 if i % 2 else -5, 2 + q), lit)
    # 찢어진 저고리
    x0, x1 = sx - 22, sx + 11
    hem = [(x1 - 4, sy - 30), (x1 + 4, sy - 12), (x1 - 3, sy - 8), (x1 + 6, sy + 2), (x1 - 2, sy + 6), (x1 + 2, sy + 16), (x1 - 8, sy + 14), (x1 - 12, sy + 26), (x0, sy + 28), (x0 - 4, sy - 30)]
    jeo = body & a.shape(hem, False)
    a.puff(jeo, JEO, 14, sep=INK, full=True, bias=0.02)
    for p in ([(sx + 14, sy - 18), (sx + 6, sy - 8), (sx + 8, sy + 2)], [(sx + 18, sy + 8), (sx + 8, sy + 4)]):
        a.fold(p, jeo, JEO, 1.4)
    # 허리에 걸린 치마 조각
    limb_fur(a, d.nh, False, ph, lit)
    ground_paw(a, *d.paws[3], False)
    (nx, ny, nr) = d.nh[0]
    for i, dy in enumerate((-9, -2, 5, 12)):
        q = math.sin(ph + i * 1.7)
        stripe(a, a._alpha() & (np.hypot(a.xx - nx, a.yy - ny) < nr), [(nx + nr + 1, ny + dy), (nx + nr * 0.55, ny + dy + 2 + q), (nx + nr * 0.2, ny + dy + 1)], 1.8, (-2, 3 + q), lit)
    f = d.flap
    rag = a.shape([(wx + 8, wy - wr - 3), (wx + 16, wy - wr - 1), (hx + 10, hy - hr + 4), (hx + 14 + f, hy + 4), (hx + 6 + f, hy + 1), (hx + 6 + f, hy + 14), (hx - 2 + f, hy + 5), (hx - 5 + f, hy + 21), (hx - 11 + f, hy + 8), (hx - 13 + f, hy + 17), (wx + 9, wy + 6)], False)
    rag = rag & (a._alpha() | (a.yy > hy))
    a.puff(rag, SKIRT, 9, sep=INK, full=True, bias=0.12)
    for i in (6, 13):
        a.fold([(wx + 8 + i, wy - wr + 3 + i * 0.3), (wx + 9 + i * 1.1 + f, wy + 6 + i * 0.2)], rag, SKIRT, 1.2)
    a.limb([(wx + 8, wy - wr - 1), (wx + 5, wy), (wx + 8, wy + wr * 0.7)], [2.6] * 3, JEO[1:], sep=INK, full=True, clip=body)
    # 몸을 옥죈 밧줄
    cord(a, [(sx + 18, sy - sr), (sx + 15, sy), (sx + 19, sy + sr)], 2.2, clip=body)
    cord(a, [(sx - 12, sy - sr), (sx + 2, sy - 6), (sx + 17, sy + 4)], 2.2, clip=body)
    talisman(a, sx + 6, sy - 15, 12, 0, 9, 17)
    talisman(a, hx - 1, hy - 11, -10, 1, 8, 15)
    # 앞다리
    limb_fur(a, d.nf, False, ph, lit)
    (ax, ay, ar), (bx, by, br) = d.nf[0], d.nf[1]
    ux, uy, n = unit((ax, ay), (bx, by))
    sl = a.limb([(ax - ux * 3, ay - uy * 3), (ax + ux * n * 0.62, ay + uy * n * 0.62)], [ar + 1.6, br + 3.4], JEO, sep=INK, full=True)
    a.fold([(ax + ux * 14 - uy * 8, ay + uy * 14 + ux * 8), (ax + ux * 5, ay + uy * 5)], sl, JEO, 1.3)
    c = (ax + ux * n * 0.8, ay + uy * n * 0.8)
    for k in (-0.9, -0.3, 0.3, 0.9):
        e = (c[0] - uy * br * k, c[1] + ux * br * k)
        a.poly([(e[0] - uy * 3, e[1] + ux * 3), (e[0] + uy * 3, e[1] - ux * 3), (e[0] + ux * 6, e[1] + uy * 6)], IV[2])
    if d.reach[1] is None:
        ground_paw(a, *d.paws[1], False)
    else:
        talon(a, *d.paws[1], d.reach[1], 1.25)
    # 목에 걸린 수건
    hx0, hy0 = d.head
    kx, ky = hx0 + 24, hy0 + 2
    ker = a.shape([(kx - 6, ky - 16), (kx + 12, ky - 12 - f), (kx + 30 + f, ky + 2 - f), (kx + 18 + f * 0.5, ky + 8), (kx + 8, ky + 24), (kx - 8, ky + 18)], False)
    a.puff(ker, SCARF, 8, sep=INK, full=True, bias=0.05)
    a.fold([(kx, ky - 8), (kx + 12, ky - 4 - f * 0.4), (kx + 24 + f, ky + 1 - f)], ker, SCARF, 1.2)
    a.fold([(kx, ky + 6), (kx + 6, ky + 14)], ker, SCARF, 1.2)
    for i, j in ((6, -9), (15, 3), (19, -5), (6, 9)):
        bloom(a, kx + i, ky + j - f * 0.3, ker)
    a.pose(d.tilt, (hx0, hy0 + 14))
    a.ell(hx0 + 10, hy0 + 8, 23, 21, SCARF, sep=INK, full=True, bias=-0.05)
    ear(a, hx0 - 14, hy0 - 18, 7.4, True, d.face.ears)
    ear(a, hx0 + 16, hy0 - 19, 8.4, False, d.face.ears)
    visage(a, hx0, hy0, d.face, False)
    x, y, r = d.mask
    a.line([(hx0 - 21, hy0 - 10), (hx0 - 8, hy0 - 15), (hx0 + x, hy0 + y)], INK)
    a.line([(hx0 + x, hy0 + y), (hx0 + 24, hy0 - 4)], INK)
    mask(a, hx0 + x, hy0 + y, r, 1.0, d.mask_eyes)
    a.pose()
    loose(a, d)
    return a


# ================================================================ 셋째 줄: 제정신이 듦
@dataclass(frozen=True)
class Dazed:
    head: Pt = (62, 62)
    tilt: float = -12
    face: Face = Face("lost", calm=True)
    lean: float = 0
    off: Pt = (0, 0)
    far_arm: tuple[Pt, Pt] = ((56, 104), (48, 116))
    near_arm: tuple[Pt, Pt] = ((82, 110), (28, 98))
    palm: float = 100  # 앞발가락이 향하는 쪽
    far_palm: float | None = None  # None이면 주먹처럼 늘어뜨린다
    feet: tuple[tuple[float, float, float], ...] = ((28, 126, 100), (50, 129, 96))  # 먼 발, 가까운 발 (x, y, 발가락 방향)
    tail: tuple[Pt, ...] = ((118, 134), (136, 136), (149, 131), (152, 119), (146, 111))
    mask: tuple[float, float, float] = (30, -8, 54)
    sway: float = 0
    ph: float = 0
    cakes: tuple[tuple[int, int, int], ...] = ((10, 136, 1),)
    slips: tuple[tuple[float, float, float, int], ...] = ()
    wisps: tuple[tuple[int, int, int], ...] = ()


def pads(a: Big, x: float, y: float, deg: float, k: float = 1.0, far: bool = False) -> None:
    """발톱을 감추고 편 앞발. 숯빛이 걷혀 제 털빛이고 분홍 살이 보인다"""
    fur = FAR if far else FUR
    for t in (-60, -21, 21, 60):
        c = polar((x, y), deg + t, 8.6 * k)
        a.ell(*c, 4 * k, 4 * k, fur, sep=INK, full=True, bias=0.1)
    a.ell(x, y, 8.6 * k, 8 * k, fur, sep=INK, full=True, bias=0.08)
    for t in (-60, -21, 21, 60):
        c = polar((x, y), deg + t, 8.8 * k)
        a.ell(*c, 3 * k, 3 * k, fur, bias=0.12)
        a.ell(*polar((x, y), deg + t, 9.4 * k), 1.9 * k, 1.9 * k, ROSE[:2] if far else ROSE[1:], bias=0.1)
    p = polar((x, y), deg + 180, 1.4 * k)
    a.ell(*p, 4.8 * k, 4 * k, ROSE[:2] if far else ROSE, bias=0.05)


def dazed(d: Dazed) -> Big:
    a = Brush(W, H)
    ph = d.ph
    up = (d.lean, (98, 130), d.off)

    def world(p: Pt) -> Pt:
        a.pose(*up)
        r = a.at(*p)
        a.pose()
        return r

    tail(a, d.tail, ph)
    # 기운이 빠져 축 늘어진 밧줄과 부적
    s = d.sway
    p = [world((112, 78)), world((127, 74)), (137 + s, 90), (137 + s * 1.6, 103)]
    cord(a, p, 2.0)
    talisman(a, p[-1][0], p[-1][1] - 1, -s * 2, 1, 8, 15, -s * 0.5)
    fx, fy, fd = d.feet[0]
    limb_fur(a, ((84, 122, 13), (58, 124, 10), (fx + 6, fy + 4, 7)), True, ph, 0, 2)
    pads(a, fx, fy, fd, 1.05, True)
    a.pose(*up)
    torso = a.shape([(72, 78), (86, 68), (104, 70), (119, 84), (127, 106), (128, 126), (122, 140), (80, 140), (66, 130), (62, 110), (65, 92)]) & (a.yy < FLOOR)
    a.puff(torso, FUR, 16, sep=INK, full=True, bias=0.02)
    a.ell(72, 108, 15, 27, PALE[1:], clip=torso, bias=0.2)
    for i, y in enumerate((96, 105, 114)):
        q = math.sin(ph + i * 1.7)
        stripe(a, torso, [(102, y), (95, y + 2 + q), (87, y + 1)], 1.8, (-3, 2 + q))
    # 어깨에 걸린 찢어진 저고리
    jeo = torso & a.shape([(80, 60), (106, 60), (134, 80), (134, 108), (124, 112), (120, 103), (113, 111), (107, 101), (100, 106), (95, 94), (88, 86), (80, 80)], False)
    a.puff(jeo, JEO, 14, sep=INK, full=True)
    a.fold([(114, 80), (108, 88), (110, 98)], jeo, JEO, 1.4)
    a.limb([(82, 72), (89, 85), (96, 95), (100, 106)], [2.2] * 4, IV[1:], sep=INK, full=True, clip=torso)
    cord(a, [(64, 100), (80, 108), (100, 104), (126, 94)], 2.2, clip=torso)
    talisman(a, 79, 107, 6 + s, 0, 8, 15, 1.4)
    arm_f = world((74, 86))
    a.pose()
    # 먼 앞발은 무릎에 툭 떨어뜨렸다
    forearm(a, *d.far_arm, True, ph, 0, 7.4)
    a.limb([arm_f, ((arm_f[0] + d.far_arm[0][0]) / 2, (arm_f[1] + d.far_arm[0][1]) / 2), d.far_arm[0]], [9, 9, 8.4], JEO[:3], sep=INK, full=True)
    if d.far_palm is None:
        a.ell(*d.far_arm[1], 7, 6, FAR, sep=INK, full=True)
    else:
        pads(a, *d.far_arm[1], d.far_palm, 0.95, True)
    # 앞으로 뻗은 가까운 다리와 무릎을 덮은 치마 조각
    fx, fy, fd = d.feet[1]
    limb_fur(a, ((108, 122, 17), (82, 126, 12), (fx + 7, fy + 3, 8)), False, ph, 0, 2)
    pads(a, fx, fy, fd, 1.15)
    rag = a.shape([(98, 104), (112, 102), (126, 106), (133, 122), (138, 140), (128, 137), (122, 141), (114, 135), (106, 141), (101, 133), (92, 139), (88, 130), (80, 134), (84, 118)], False) & (a.yy < FLOOR)
    a.puff(rag, SKIRT, 9, sep=INK, full=True, bias=0.08)
    for q in ([(106, 106), (98, 118), (94, 132)], [(116, 106), (114, 120), (113, 132)], [(125, 109), (127, 122), (129, 134)]):
        a.fold(q, rag, SKIRT, 1.3)
    patch = a.shape([(102, 116), (111, 114), (113, 123), (104, 125)], False) & rag
    a._sep(patch, IV[0], True)
    a.puff(patch, [PA[0], PA[1], PA[2]], 4)
    talisman(a, 121, 113, -14, 1, 8, 15, -1.2)

    # 목에 흘러내린 수건, 뒤통수로 넘어간 탈
    hx, hy = d.head
    a.pose(d.tilt, (hx, hy + 14))
    a.ell(hx + 14, hy + 16, 23, 15, SCARF, sep=INK, full=True, bias=-0.05)
    for i, j in ((26, 22), (31, 14), (18, 27)):
        bloom(a, hx + i, hy + j, a._alpha())
    x, y, r = d.mask
    mask(a, hx + x, hy + y, r, 1.0, "off")
    ear(a, hx - 14, hy - 18, 7.4, True, d.face.ears)
    ear(a, hx + 12, hy - 20, 8.4, False, d.face.ears)
    visage(a, hx, hy, d.face, False)
    # 턱 밑으로 느슨해진 탈 끈
    a.line([(hx + 20, hy - 12), (hx + 25, hy - 13)], INK)
    if d.face.eyes != "shut":
        # 영문을 몰라 치켜 올라간 눈썹
        for q in ([(hx - 20, hy - 10), (hx - 16, hy - 12.6), (hx - 12, hy - 13)], [(hx + 4, hy - 13), (hx + 9, hy - 12.6), (hx + 14, hy - 9.6)]):
            a.limb(q, [0.9, 1.6, 1.1], IV[1:], sep=INK, full=True)
    a.pose()

    arm(a, world((108, 86)), *d.near_arm, False, ph)
    pads(a, *d.near_arm[1], d.palm, 1.1)
    loose(a, d)
    # 바닥에 닿은 부위가 바닥선 아래로 넘치지 않게 자른다
    a.cv.im.paste((0, 0, 0, 0), (0, FLOOR, W, H))
    return a


# ================================================================ 자세
G0 = Granny()
GRANNY = [
    replace(G0, wisps=((126, 46, 1), (138, 32, 0))),
    replace(G0, head=(58, 51), off=(0, 1), ph=1.7, sway=1.5, basket=(42, 95, 0), far_arm=((34, 93), (22, 103)), near_arm=((120, 97), (66, 107)),
            tail=((112, 126), (134, 132), (148, 120), (143, 104), (152, 95)), wisps=((128, 43, 2), (137, 28, 3)), face=Face("sly", ph=1.7)),
    # 광주리를 내민다: 떡 하나 주면 안 잡아먹지
    replace(G0, head=(46, 58), tilt=-8, lean=-9, off=(0, 2), ph=0.8, sway=-3, basket=(26, 100, -4), far_arm=((26, 90), (15, 109)), near_arm=((100, 104), (50, 112)),
            tail=((112, 126), (134, 128), (145, 112), (137, 96), (145, 82)), face=Face("greedy", 6, 0.8, drool=True)),
    # 광주리를 내던지고 할퀸다
    replace(G0, head=(56, 62), tilt=-6, lean=-14, off=(6, 3), ph=2.6, sway=9, basket=(134, 22, 38), cakes=((104, 16, 1), (112, 30, 0), (150, 48, 2), (94, 26, 2)),
            far_arm=((36, 78), (18, 62)), far_hand="140", near_arm=((86, 110), (36, 114)), near_hand="188", slip=-1, feet=((62, 137), (122, 137)),
            tail=((116, 124), (136, 122), (148, 106), (150, 88), (142, 76)), face=Face("rage", 11, 2.6, ears=0.6)),
    # 부적이 날아오른다
    replace(G0, head=(72, 58), tilt=5, lean=2, off=(4, 1), ph=3.9, sway=6, basket=None, far_arm=((38, 84), (26, 62)), far_hand="105", near_arm=((139, 82), (141, 58)), near_hand="75",
            snakes=((((96, 50), (104, 34), (94, 24), (100, 12), (92, 4)), 8, 0), (((116, 60), (124, 40), (114, 28), (122, 14), (134, 10)), -14, 1)),
            slips=((14, 20, -24, 0), (38, 8, 10, 1), (66, 2, -8, 0), (8, 92, 14, 1)), wisps=((46, 28, 0), (76, 14, 1), (148, 14, 2), (20, 38, 3), (2, 62, 0), (104, 12, 2)),
            tail=((112, 128), (134, 134), (148, 124), (145, 108), (152, 98)), mask_eyes="glow", face=Face("glow", 9, 3.9, 2)),
    # 맞음
    replace(G0, head=(80, 54), tilt=13, lean=9, off=(4, 0), ph=5, sway=-5, slip=5, basket=(28, 120, -28), cakes=((10, 98, 1), (22, 86, 0), (48, 104, 2), (8, 116, 0)),
            far_arm=((46, 82), (30, 66)), far_hand="120", near_arm=((136, 100), (126, 116)), near_hand="paw", mask=(27, -16, 48), feet=((64, 137), (114, 137)),
            tail=((116, 128), (136, 134), (150, 132), (152, 122), (148, 114)), face=Face("shut", 7, 5, ears=0.8)),
]
P0 = Prowl()
PROWL = [
    replace(P0, wisps=((112, 63, 0), (124, 50, 1))),
    replace(P0, head=(40, 92), ph=1.7, face=Face("rage", 6, 1.7), spine=((58, 101, 18), (78, 84, 24), (102, 91, 18), (122, 97, 18)), flap=1,
            tail=((136, 97), (150, 90), (152, 72), (145, 57), (152, 45)),
            snakes=((((74, 74), (72, 54), (78, 42), (70, 30), (58, 27)), 2, 0), (((96, 74), (102, 56), (100, 42), (112, 32), (123, 33)), -3, 1)), wisps=((113, 60, 3), (129, 52, 2))),
    # 앞을 바짝 낮추고 덤빌 틈을 본다
    replace(P0, head=(42, 104), ph=0.8, face=Face("rage", 3, 0.8, ears=0.7), spine=((60, 110, 17), (80, 98, 23), (104, 88, 18), (122, 88, 18)), flap=2,
            nf=((84, 104, 14), (100, 116, 10), (82, 128, 8), (68, 133, 7)), fh=((104, 98, 12), (96, 118, 8), (102, 132, 6)), nh=((124, 98, 19), (120, 116, 12), (132, 130, 7)),
            paws=((17, 134), (62, 134), (100, 135), (126, 135)), tail=((134, 84), (148, 72), (144, 54), (150, 38), (142, 26)),
            snakes=((((76, 88), (62, 70), (66, 54), (52, 46), (40, 50)), 16, 0), (((96, 82), (98, 62), (88, 48), (94, 34), (84, 24)), 4, 1))),
    # 덮친다
    replace(P0, head=(50, 72), tilt=-6, ph=2.6, face=Face("rage", 13, 2.6, ears=0.8), spine=((66, 84, 18), (86, 76, 23), (108, 88, 18), (126, 98, 17)), flap=7,
            ff=((58, 86, 10), (38, 100, 8), (24, 104, 7)), nf=((86, 86, 14), (68, 108, 11), (40, 122, 8)), fh=((112, 104, 12), (122, 120, 8), (134, 131, 6)), nh=((126, 104, 18), (134, 118, 11), (146, 131, 7)),
            paws=((20, 104), (32, 124), (122, 135), (142, 135)), reach=(180, 190), tail=((134, 92), (148, 82), (152, 64), (146, 52), (152, 42)),
            snakes=((((78, 62), (86, 42), (100, 38), (108, 24), (122, 20)), -40, 0), (((100, 72), (108, 58), (117, 57), (118, 48), (127, 44)), -24, 1))),
    # 고개를 젖히고 저주를 토한다
    replace(P0, head=(48, 68), tilt=12, ph=3.9, face=Face("glow", 13, 3.9, 2, ears=0.4), spine=((62, 92, 18), (80, 86, 24), (102, 93, 18), (122, 98, 18)), flap=5,
            ff=((54, 98, 10), (40, 114, 8), (30, 130, 6)), nf=((80, 98, 14), (84, 115, 10), (72, 131, 7)), paws=((26, 134), (66, 134), (99, 135), (124, 135)),
            snakes=((((78, 68), (84, 50), (74, 38), (82, 24), (72, 12)), 14, 0), (((94, 76), (104, 58), (98, 42), (108, 28), (104, 10)), -6, 1), (((108, 82), (122, 66), (120, 50), (132, 38), (134, 20)), -20, 2)),
            slips=((14, 34, -26, 0), (40, 10, -10, 1)), wisps=((20, 12, 1), (52, 26, 0), (4, 58, 2), (88, 4, 3), (116, 12, 1), (6, 90, 3), (138, 52, 0)),
            tail=((136, 98), (150, 92), (152, 78), (146, 68), (152, 60))),
    # 맞음: 가면이 돌아가 제 눈이 드러난다
    replace(P0, head=(58, 80), tilt=12, ph=5, face=Face("shut", 9, 5, ears=1), spine=((70, 96, 18), (88, 86, 23), (108, 94, 18), (124, 100, 18)), flap=-3, mask=(24, -17, 44), mask_eyes="off",
            ff=((60, 100, 10), (38, 98, 8), (26, 86, 7)), nf=((88, 96, 14), (98, 114, 10), (82, 130, 7)), paws=((24, 82), (74, 134), (105, 135), (128, 135)), reach=(130, None),
            tail=((136, 104), (148, 107), (151, 120), (144, 131), (134, 135)),
            snakes=((((92, 74), (104, 56), (118, 54), (124, 66), (120, 74)), 10, 0), (((110, 80), (122, 66), (138, 66), (146, 76), (144, 84)), -8, 1))),
]


D0 = Dazed()
DAZED = [
    D0,
    replace(D0, head=(62, 64), off=(0, 1), ph=1.7, sway=4, face=Face("lostshut", ph=1.7, calm=True), near_arm=((82, 111), (29, 102)), palm=88,
            tail=((118, 134), (136, 137), (150, 133), (154, 122), (150, 112))),
    # 맞음: 벌러덩 젖혀지며 붙어 있던 부적이 떨어져 나간다
    replace(D0, head=(74, 60), tilt=12, lean=7, off=(2, 1), ph=5, sway=5, face=Face("shut", 7, 5, ears=0.8, calm=True), far_arm=((46, 92), (32, 74)), far_palm=112, near_arm=((122, 104), (140, 70)), palm=70,
            feet=((24, 114, 112), (46, 120, 104)), mask=(31, -10, 74), tail=((118, 134), (136, 137), (149, 134), (153, 126), (148, 119)),
            cakes=((10, 92, 1), (8, 136, 0)), slips=((18, 34, -24, 0),)),
]
DAZED_NAMES = ["idle", "breathe", "hurt"]


def frames(row: int, pick: Sequence[int] | None = None) -> list[Big]:
    fn, poses = ((granny, GRANNY), (prowl, PROWL), (dazed, DAZED))[row]
    return [finish(fn(poses[i]), poses[i].head, poses[i].tilt) for i in (range(len(poses)) if pick is None else pick)]


def charm() -> Cv:
    """썩은 동아줄. 곰팡이가 핀 줄을 고리로 묶었고 끊어진 끝이 풀어졌다"""
    a = Big(24, 24)
    rot = [DI[1], DI[3], DI[4], DI[5]]

    def strand(pts: Sequence[Pt], w: float) -> None:
        m = a.limb(pts, [w] * len(pts), rot, sep=INK, full=True, bias=0.1)
        s = spline(pts, 40)
        acc = 0.0
        for p, q in zip(s, s[1:]):
            acc += math.hypot(*(q - p))
            if acc >= 3:  # 꼬인 골
                acc = 0
                ux, uy, _ = unit(tuple(p), tuple(q))
                a.line([(q[0] - uy * w - ux * 0.8, q[1] + ux * w - uy * 0.8), (q[0] + uy * w + ux * 0.8, q[1] - ux * w + uy * 0.8)], DI[1], m)

    a.limb([(12, 4), (10, 2.6), (12, 1), (14, 2.6), (12, 4)], [0.7] * 5, RED[2:3])
    strand([(11, 14), (9, 18), (7, 20)], 1.7)
    strand([(13, 14), (15, 17), (15.4, 19)], 1.7)
    for x, y, i, j, c in ((7, 20, -3, 1, 4), (7, 20, -1, 2, 5), (7, 20, 1, 2, 3), (15, 19, -1, 3, 5), (15, 19, 1, 3, 4), (15, 19, 3, 2, 3)):
        a.line([(x, y), (x + i, y + j)], DI[c])
    strand([(12, 14.6), (6.6, 13), (5, 9), (7.6, 5.6), (12, 4.8), (16.4, 5.6), (19, 9), (17.4, 13), (12, 14.6)], 1.9)
    # 곰팡이
    for x, y in ((4, 9), (9, 4), (18, 10), (14, 18)):
        a.px([(x, y), (x + 1, y)], LEAF[3])
        a.px([(x + 1, y + 1)], LEAF[2])
    # 매듭에 감긴 붉은 실
    a.ell(12, 14.4, 3, 2.8, RED[1:], sep=INK, full=True, bias=0.05)
    a.line([(10, 14), (13, 15)], RED[1])
    a.outline()
    return a.cv


def check(rows: Sequence[Sequence[Big]]) -> None:
    ink = rgba(INK)
    for j, (row, names) in enumerate(zip(rows, (NAMES, NAMES, DAZED_NAMES), strict=True)):
        for name, a in zip(names, row, strict=True):
            px = np.array(a.cv.im)
            assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{j} {name}: 반투명 픽셀"
            rim = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
            cut = (rim[:, 3] > 0) & (rim != ink).any(-1)
            assert not cut.any(), f"{j} {name}: 가장자리 잘림 {int(cut.sum())}px"
            low = int(np.nonzero(px[:, :, 3])[0].max())
            assert low == FLOOR, f"{j} {name}: 발바닥 y={low}, 기대 {FLOOR}"


def main() -> None:
    rows = [frames(0), frames(1), frames(2)]
    check(rows)
    im = sheet([[a.cv for a in row] for row in rows], W, H)
    assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    # 키는 허공의 획을 빼고 잰다
    top = int(np.nonzero(np.array(finish(granny(G0), G0.head, G0.tilt).cv.im)[:, :, 3])[0].min())
    save(im, "boss_cursetiger.png", {
        "fw": W, "fh": H, "ox": OX, "oy": FLOOR + 1, "tall": FLOOR + 1 - top,
        "rows": [{c: i for i, c in enumerate(names)} for names in (NAMES, NAMES, DAZED_NAMES)],
    })


if __name__ == "__main__":
    main()
