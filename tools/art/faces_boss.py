"""보스 얼굴 초상.

실행: python3 tools/art/faces_boss.py [--preview 폴더]
결과: public/assets/face_<이름>.png(72x72, 가로로 표정), faces_boss.json(표정 순서)
모두 왼쪽을 본다. 빛은 왼쪽 위.
"""
from __future__ import annotations

import json
import math
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from pix import INK, OUT, PAL, SHEETS, Cv, off_palette, preview, rgba, save, sheet

P = PAL
N = 72
WHITE = "#ffffff"
Ramp = Sequence[str]
Mask = np.ndarray

IV, SK, HA, RO, ST = P["ivory"], P["skin"], P["hair"], P["rock"], P["steel"]
RED, BR, NI, DI, LA = P["red"], P["brass"], P["night"], P["dirt"], P["lacquer"]
FF, TE, WA, BL, FI, LE = P["foxfire"], P["teal"], P["water"], P["blue"], P["fire"], P["leaf"]
ROSE, PA, FOX = P["rose"], P["paper"], P["fox"]

YY, XX = np.mgrid[0:N, 0:N].astype(float)
_L = np.array([-0.50, -0.66, 0.56])
_L = _L / np.linalg.norm(_L)


# ---------------------------------------------------------------- 도형

def curve(pts: Sequence[Sequence[float]], closed: bool = False, n: int = 16) -> np.ndarray:
    """점을 지나는 부드러운 곡선. 셋째 값이 있는 점은 모서리로 꺾인다"""
    p = [np.array(q[:2], float) for q in pts]
    sharp = [len(q) > 2 for q in pts]
    m = len(p)
    if not closed:
        sharp[0] = sharp[-1] = True
    out = []
    t = np.linspace(0, 1, n, endpoint=False)[:, None]
    for i in range(m if closed else m - 1):
        j = (i + 1) % m
        a, b = p[i], p[j]
        ta = b - a if sharp[i] else (b - p[i - 1]) / 2
        tb = b - a if sharp[j] else (p[(j + 1) % m] - a) / 2
        out.append((2 * t**3 - 3 * t**2 + 1) * a + (t**3 - 2 * t**2 + t) * ta + (3 * t**2 - 2 * t**3) * b + (t**3 - t**2) * tb)
    if not closed:
        out.append(p[-1][None])
    return np.concatenate(out)


def area(*pts: Sequence[float]) -> Mask:
    """부드러운 닫힌 도형"""
    k = 6
    im = Image.new("L", (N * k, N * k), 0)
    c = (curve(pts, True) + 0.5) * k
    ImageDraw.Draw(im).polygon([(float(x), float(y)) for x, y in c], fill=255)
    a = np.array(im).reshape(N, k, N, k).mean((1, 3))
    return a >= 127


def oval(cx: float, cy: float, rx: float, ry: float, rot: float = 0) -> Mask:
    a = math.radians(rot)
    dx, dy = XX - cx, YY - cy
    u = (dx * math.cos(a) + dy * math.sin(a)) / rx
    v = (-dx * math.sin(a) + dy * math.cos(a)) / ry
    return u * u + v * v <= 1


def grow(m: Mask, diag: bool = False) -> Mask:
    p = np.pad(m, 1)
    r = p.copy()
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            if diag or not (i and j):
                r |= np.roll(p, (j, i), (0, 1))
    return r[1:-1, 1:-1]


def depth(m: Mask) -> np.ndarray:
    """가장자리에서 떨어진 거리"""
    pad = np.pad(m, 1)
    pad[-1] = pad[-2]  # 아래로 이어지는 몸은 잘린 자리를 가장자리로 보지 않는다
    ys, xs = np.nonzero(~pad & grow(pad, True))
    yy, xx = np.nonzero(m)
    out = np.zeros(m.shape)
    if len(yy):
        d = np.hypot(yy[:, None] + 1 - ys, xx[:, None] + 1 - xs).min(1)
        out[yy, xx] = d
    return out


def smooth(a: np.ndarray, times: int) -> np.ndarray:
    for _ in range(times):
        p = np.pad(a, 1, mode="edge")
        a = (p[1:-1, 1:-1] * 4 + p[:-2, 1:-1] * 2 + p[2:, 1:-1] * 2 + p[1:-1, :-2] * 2 + p[1:-1, 2:] * 2
             + p[:-2, :-2] + p[:-2, 2:] + p[2:, :-2] + p[2:, 2:]) / 16
    return a


def tidy(m: Mask, idx: np.ndarray, rounds: int = 2) -> np.ndarray:
    """홀로 떨어진 명암 점을 이웃 단계에 맞춘다"""
    for _ in range(rounds):
        out = idx.copy()
        for y, x in zip(*np.nonzero(m)):
            nb = [idx[y + j, x + i] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))
                  if 0 <= x + i < N and 0 <= y + j < N and m[y + j, x + i]]
            if nb and nb.count(idx[y, x]) <= (1 if len(nb) == 4 else 0):
                out[y, x] = max(sorted(set(nb)), key=nb.count)
        idx = out
    return idx


CUTS = {1: [], 2: [0.40], 3: [0.22, 0.68], 4: [0.08, 0.45, 0.82], 5: [-0.08, 0.28, 0.6, 0.88], 6: [-0.2, 0.12, 0.4, 0.66, 0.9]}


class Bust:
    """초상 한 장"""

    def __init__(self) -> None:
        self.a = np.zeros((N, N, 4), np.uint8)

    @property
    def on(self) -> Mask:
        return self.a[:, :, 3] > 0

    def fill(self, m: Mask, c: str, clip: Mask | None = None) -> Mask:
        if clip is not None:
            m = m & clip
        self.a[m] = rgba(c)
        return m

    def sep(self, m: Mask, c: str, clip: Mask | None = None) -> None:
        """이미 그린 곳과 만나는 바깥 경계에 선을 긋는다"""
        e = grow(m) & ~m & self.on
        self.fill(e, c, clip)

    def form(self, m: Mask, ramp: Ramp, r: float = 10, bias: float = 0, edge: str | None = None,
             clip: Mask | None = None, soft: int = 3) -> Mask:
        """부풀린 덩어리. r은 가장자리가 둥글게 꺾이는 폭"""
        if clip is not None:
            m = m & clip
        if edge:
            self.sep(m, edge)
        k = np.clip(depth(m) / r, 0, 1)
        h = smooth(np.sqrt(1 - (1 - k) ** 2) * r, soft)
        gy, gx = np.gradient(h)
        ln = np.sqrt(gx**2 + gy**2 + 1)
        lum = (-gx * _L[0] - gy * _L[1] + _L[2]) / ln + bias
        idx = sum(((lum > c).astype(int) for c in CUTS[len(ramp)]), np.zeros((N, N), int))
        idx = tidy(m, idx)
        for i, c in enumerate(ramp):
            self.a[m & (idx == i)] = rgba(c)
        return m

    def step(self, m: Mask, ramp: Ramp, d: int, clip: Mask | None = None) -> None:
        """영역 안의 명암을 ramp에서 d단계 옮긴다"""
        if clip is not None:
            m = m & clip
        src = self.a.copy()
        for i, c in enumerate(ramp):
            hit = m & (src == np.array(rgba(c), np.uint8)).all(-1)
            self.a[hit] = rgba(ramp[min(len(ramp) - 1, max(0, i + d))])

    def line(self, pts: Sequence[Sequence[float]], c: str, clip: Mask | None = None) -> None:
        """1px 곡선. 계단 모서리를 덜어 매끈하게"""
        q: list[tuple[int, int]] = []
        for x, y in curve(pts):
            p = (math.floor(x + 0.5), math.floor(y + 0.5))
            if not q or q[-1] != p:
                q.append(p)
        i = 1
        while i < len(q) - 1:
            (ax, ay), (bx, by), (cx, cy) = q[i - 1 : i + 2]
            if abs(ax - cx) == 1 and abs(ay - cy) == 1 and (bx in (ax, cx)) and (by in (ay, cy)):
                q.pop(i)
            else:
                i += 1
        for x, y in q:
            if 0 <= x < N and 0 <= y < N and (clip is None or clip[y, x]):
                self.a[y, x] = rgba(c)

    def strand(self, pts: Sequence[Sequence[float]], r: Sequence[float]) -> Mask:
        """굵기가 변하는 가닥의 영역"""
        s = curve(pts)
        t = np.linspace(0, len(r) - 1, len(s))
        rr = np.interp(t, range(len(r)), r)
        return (np.hypot(XX[..., None] - s[:, 0], YY[..., None] - s[:, 1]) <= rr).any(-1)

    def px(self, c: str, *pts: tuple[int, int]) -> None:
        for x, y in pts:
            if 0 <= x < N and 0 <= y < N:
                self.a[y, x] = rgba(c)

    def grid(self, x: int, y: int, rows: Sequence[str], legend: dict[str, str]) -> None:
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in legend:
                    self.px(legend[ch], (x + i, y + j))

    def done(self) -> Cv:
        cv = Cv(N, N)
        cv.im = Image.fromarray(self.a, "RGBA")
        cv.d = ImageDraw.Draw(cv.im)
        return cv.outline(INK)


# ---------------------------------------------------------------- 구미호: 사람 모습
def fox_lady(soft: bool) -> Bust:
    b = Bust()
    # 어깨 뒤로 솟은 꼬리
    for p, r in (([(55, 73), (62, 62), (63, 48), (58, 36)], [6, 5.8, 5, 0.6]), ([(50, 74), (60, 71), (66, 63), (68, 51)], [4, 4.2, 2.8, 0.6])):
        t = b.strand(p, r)
        b.form(t, IV, 6, 0.12, INK)
        tip = t & (YY + (np.floor(XX / 2) % 2) * 3 < p[-1][1] + 13)
        for c, d in zip(IV, (FF[1], FF[1], FF[2], FF[3])):
            hit = tip & (b.a == np.array(rgba(c), np.uint8)).all(-1)
            b.fill(hit, d)
    # 뒷머리
    back = area((19, 26), (26, 14), (38, 11), (50, 17), (55, 32), (56, 48), (60, 62), (59, 72, 1), (30, 72, 1), (22, 50))
    b.fill(back, HA[0])
    b.sep(back, INK)
    for p in ([(51, 26), (52, 44), (56, 60), (55, 72)], [(47, 40), (49, 54), (52, 72)], [(54, 40), (56, 52), (58, 66)]):
        b.line(p, HA[1], back)
    # 귀
    if soft:  # 양옆으로 늘어진 귀
        far = area((43, 15, 1), (50, 10), (56, 11), (65, 17, 1), (59, 21), (53, 24, 1))
        fin = area((50, 17, 1), (55, 14), (62, 17, 1), (54, 21, 1))
        near = area((18, 25, 1), (12, 21), (4, 16, 1), (14, 11), (22, 10), (31, 14, 1))
        nin = area((18, 21, 1), (13, 18.4), (7, 16, 1), (15, 13.6), (23, 14.6, 1))
    else:
        far = area((41, 16, 1), (46, 9), (51, 2, 1), (54, 12), (53, 22, 1))
        fin = area((46, 16, 1), (50, 6, 1), (51.5, 19, 1))
        near = area((18, 21, 1), (17, 11), (20, 1, 1), (27, 8), (32, 15, 1))
        nin = area((21, 19, 1), (20.5, 6, 1), (28, 15, 1))
    b.form(far, IV[1:3], 5, 0, INK)
    b.fill(fin, RED[0], far)
    b.form(near, IV[1:], 5, 0.12, INK)
    b.form(nin, RED[:2], 3, 0, clip=near)
    # 목과 어깨
    body = area((8, 72, 1), (11, 66), (20, 61), (29, 58), (41, 58), (52, 62), (57, 68), (58, 72, 1))
    b.form(body, IV[1:], 9, 0.1, IV[0])
    neck = area((28, 48, 1), (42, 46, 1), (42, 60), (35, 69, 1), (29, 60))
    b.fill(neck, SK[3])
    b.fill(area((29, 50, 1), (43, 44, 1), (43, 62, 1), (37, 60)), SK[2], neck)
    # 깃
    for off, c in ((0, LA[1]), (1, RED[1]), (2, RED[1]), (3, RED[2])):
        b.line([(45 - off, 56), (40 - off, 63), (32 - off, 72)], c)
    for off, c in ((0, LA[1]), (1, RED[1]), (2, RED[2])):
        b.line([(26 + off, 59), (29 + off, 65), (32 + off, 69)], c, ~area((42, 56, 1), (37, 63), (29, 72, 1), (60, 72, 1), (60, 56, 1)))
    # 얼굴
    face = area((19, 28), (24, 17), (36, 16), (46, 24), (47, 37), (43, 47), (34, 54), (28, 56), (23, 52), (19, 44), (18, 37))
    b.sep(face, SK[1])
    b.fill(face, IV[3])
    b.fill(area((47, 28, 1), (47, 40), (42, 48), (34, 54), (28, 56), (33, 51), (40, 44), (43, 34)), SK[3], face)
    b.fill(area((48, 34, 1), (47, 42), (42, 49), (35, 54), (30, 57), (37, 51), (43, 43)), SK[2], face)
    # 앞머리
    fr = area((29, 20, 1), (25, 23), (21.5, 27), (20, 34), (18.5, 43), (16, 36), (15.5, 27), (19, 17), (28, 11), (40, 10), (50, 16), (55, 28), (55, 42),
              (54, 58), (50, 71, 1), (47, 60), (46.4, 48), (46.6, 38), (44, 30), (37, 23))
    b.sep(fr, SK[1], face)
    b.fill(fr, HA[0])
    for p in ([(29, 13), (22, 18), (18, 28), (18, 38)], [(32, 13), (42, 18), (48, 28), (50, 42)], [(34, 12), (45, 17), (51, 29), (52, 44)],
              [(28, 14), (20, 21), (17, 32)], [(31, 16), (41, 21), (47, 33), (49, 50), (50, 64)]):
        b.line(p, HA[1], fr)
    for p in ([(25, 14), (21, 18), (19, 22)], [(36, 13), (42, 16), (46, 21)], [(37, 15), (42, 18), (45, 22)], [(24, 16), (20, 21)]):
        b.line(p, HA[2], fr)
    b.line([(38, 14), (42, 16)], HA[3], fr)
    b.line([(30, 11), (29, 20)], INK, fr)
    # 비녀와 붉은 구슬
    b.grid(46, 17, ["....a.", "..abca", "aabbc.", "bbcRr.", "..rRr.", "...r.."], {"a": BR[3], "b": BR[2], "c": BR[1], "R": RED[3], "r": RED[2]})
    b.line([(49, 23), (50, 28)], BR[2])
    b.px(RED[2], (50, 29), (50, 30), (49, 30))
    leg = {"K": INK, "k": HA[1], "y": BR[3], "Y": BR[2], "o": BR[1], "w": WHITE, "r": RED[2], "R": RED[1], "s": SK[2], "p": ROSE[2], "v": IV[2]}
    if not soft:
        b.line([(19, 29), (22, 29), (25, 31)], HA[0])
        b.line([(31, 30), (35, 28), (41, 27), (44, 28)], HA[0])
        b.grid(30, 32, [".........KKKK", "....KKKKKKKR.", "..KKKKKKKKKR.", "KKKvyKKyyKRR.", ".KvyyKKyYvRR.", "..vyYKKYYvR..", "...vYYYYv....", ".....sss....."], leg)
        b.grid(17, 33, ["KKK.....", "KKKKKKK.", ".KyKKyKK", ".vyKKyvK", ".vYKKYv.", "..vYYv..", "...ss..."], leg)
    else:
        b.line([(20, 30), (23, 29), (25, 30)], HA[1])
        b.line([(32, 29), (36, 28), (41, 29)], HA[1])
        b.grid(30, 31, ["....KKKKK....", "..KKKKKKKKKR.", ".KKYwwKKYYKKR", "KKvYwwKKYYvKR", "..vyyKKKyyv..", "..vyyKKyywv..", "...vyyywwv...", "....ssssss..."], leg)
        b.grid(17, 32, ["..KKKK..", ".KKKKKKK", "KKYwKKYK", ".vYwKKYv", ".vyKKyyv", "..yyywv.", "...sss.."], leg)
        b.fill(oval(39, 42.5, 4.4, 2), SK[3], face)
        for x in (36, 39, 42):
            b.px(ROSE[2], (x, 42), (x - 1, 43), (x + 1, 41))
        for x in (20, 22):
            b.px(ROSE[2], (x, 41), (x - 1, 42))
    # 코와 입
    b.line([(26, 41), (25, 43)], SK[2])
    b.px(SK[1], (25, 44), (26, 44))
    if soft:
        b.grid(22, 46, ["..........R", "R........R.", ".RRrr.rrR..", "..rRRRRr...", "...ppp....."], {"R": RED[1], "r": ROSE[1], "p": ROSE[2]})
    else:
        b.grid(22, 46, ["..........d", "...RR.RR.d.", "dRRRRRRRd..", ".rddddddr..", "..rhrrr....", "...rrr....."], {"R": RED[1], "r": RED[2], "h": RED[3], "d": RED[0]})
    b.px(SK[2], (26, 53), (27, 53))
    return b


def hues(b: Bust, m: Mask, src: Ramp, dst: Ramp) -> None:
    """영역 안의 색을 단계끼리 짝지어 바꾼다"""
    old = b.a.copy()
    for c, d in zip(src, dst, strict=True):
        b.a[m & (old == np.array(rgba(c), np.uint8)).all(-1)] = rgba(d)


def tufts(b: Bust, items: Sequence[tuple[float, float, float, float, float]], ramp: Ramp, edge: str | None,
          bias: float = 0, bend: float = 0.15) -> Mask:
    """(뿌리 x, y, 끝 방향 dx, dy, 굵기) 털 뭉치를 뒤에서 앞으로 겹쳐 그린다"""
    tot = np.zeros((N, N), bool)
    for x, y, dx, dy, w in items:
        m = b.strand([(x, y), (x + dx * 0.55 - dy * bend, y + dy * 0.55 + dx * bend), (x + dx, y + dy)], [w, w * 0.75, 0.3])
        b.form(m, ramp, max(2, w), bias, edge, soft=1)
        tot |= m
    return tot


def gat(b: Bust, cx: float, cy: float, rot: float, ramp: Ramp, rx: float = 31, band: str = RED[1]) -> None:
    """갓. (cx, cy)는 챙 가운데. ramp는 네 단계"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))

    def at(x: float, y: float, *k: int) -> tuple[float, ...]:
        return (cx + c * x - s * y, cy + s * x + c * y, *k)

    u = (XX - cx) * c + (YY - cy) * s
    v = -(XX - cx) * s + (YY - cy) * c
    brim = (u / rx) ** 2 + (v / 5.4) ** 2 <= 1
    b.sep(brim, INK)
    b.fill(brim, ramp[1])
    # 말총을 엮은 결
    b.fill(brim & ((np.floor(XX) + np.floor(YY)) % 2 == 0) & (v > -1.5), ramp[0])
    b.fill(brim & ((u / (rx - 1.6)) ** 2 + ((v + 0.4) / 4.4) ** 2 > 1) & (v > 0), ramp[2])
    b.fill(brim & ((u / (rx - 1.6)) ** 2 + ((v + 0.4) / 4.4) ** 2 > 1) & (v > 1) & (u < -4) & (u > -24), ramp[3])
    crown = area(at(-13, 0, 1), at(-11.5, -9), at(-10, -17, 1), at(0, -18.5), at(10, -17, 1), at(11.5, -9), at(13, 0, 1), at(0, 2.6))
    b.sep(crown, INK)
    b.fill(crown, ramp[1])
    b.fill(crown & (u > 5), ramp[0])
    b.fill(crown & (u < -4) & (u > -8.4), ramp[2])
    b.fill(crown & (u < -5) & (u > -7) & (v < -5), ramp[3])
    b.fill(crown & (u > 8.6) & (v < -4), ramp[1])
    top = (u / 9.6) ** 2 + ((v + 16.6) / 1.9) ** 2 <= 1
    b.fill(top & crown, ramp[2])
    b.line([at(-13, -1.6), at(0, 1), at(13, -1.6)], band, crown)
    b.line([at(-13, -2.6), at(0, 0), at(13, -2.6)], band, crown)


# ---------------------------------------------------------------- 저승사자
def reaper(mood: str) -> Bust:
    b = Bust()
    G = [INK, HA[0], HA[1], HA[2]]
    # 검은 도포
    body = area((3, 72, 1), (7, 65), (18, 60), (28, 57), (42, 57), (55, 60), (66, 66), (69, 72, 1))
    b.form(body, [P["void"][0], NI[0], NI[1], NI[2]], 9, 0.04)
    for p in ([(14, 64), (17, 72)], [(56, 63), (54, 72)], [(62, 66), (61, 72)]):
        b.line(p, INK, body)
        b.line([(x + 1, y) for x, y in p], NI[1], body)
    # 어깨로 흐르는 머리
    for p, r in (([(47, 36), (52, 48), (54, 60), (52, 68)], [4, 4.5, 3.5, 0.6]), ([(18, 38), (16, 48), (17, 58)], [2.4, 2, 0.5])):
        m = b.strand(p, r)
        b.sep(m, INK)
        b.fill(m, HA[0])
    b.line([(49, 40), (54, 52), (54, 61)], HA[1])
    neck = area((28, 46, 1), (43, 44, 1), (43, 60), (36, 68, 1), (28, 60))
    b.fill(neck, IV[1])
    b.fill(area((28, 50, 1), (34, 58), (34, 66, 1), (28, 62, 1)), IV[2], neck)
    # 흰 동정과 깃
    for off, c in ((-4, INK), (-3, NI[2]), (-2, NI[2]), (-1, NI[3]), (0, NI[3]), (1, INK), (2, IV[3]), (3, IV[3]), (4, IV[1])):
        b.line([(47 - off, 55), (41 - off, 63), (32 - off, 73)], c)
    lap = ~area((46, 54, 1), (38, 63), (29, 74, 1), (60, 72, 1), (60, 54, 1))
    for off, c in ((-4, INK), (-3, NI[2]), (-2, NI[3]), (-1, NI[3]), (0, INK), (1, IV[2]), (2, IV[3])):
        b.line([(25 + off, 58), (28 + off, 65), (33 + off, 71)], c, lap)
    b.fill(area((29, 60, 1), (37, 60, 1), (33.6, 68, 1)), IV[1])
    # 얼굴: 광대가 솟고 볼이 꺼졌다
    face = area((19, 26), (28, 20), (42, 20), (48, 28), (48.4, 39), (45, 44), (43, 52), (36, 59), (30, 60.4), (25, 58), (21.4, 50), (19.6, 44), (17.5, 39))
    b.sep(face, INK)
    b.fill(face, IV[3])
    b.fill(area((49, 26, 1), (49, 41), (44, 52), (36, 60), (29, 61), (34, 56), (37, 50), (37, 46), (42, 41), (46, 37), (45, 28)), IV[2], face)
    b.fill(area((50, 36, 1), (48, 45), (43, 54), (36, 60), (33, 60), (38, 54), (39, 48), (44, 43)), IV[1], face)
    b.fill(area((46, 41, 1), (42, 43), (39, 47), (38.6, 52, 1), (41, 48), (44, 45)), IV[0], face)
    b.line([(20, 44), (22, 47), (22.6, 51)], IV[1], face)
    b.fill(area((18, 23, 1), (50, 23, 1), (50, 28), (34, 29), (19, 28)), IV[2], face)
    b.fill(area((18, 23, 1), (50, 23, 1), (50, 26), (34, 27), (19, 26)), IV[1], face)
    # 귀
    ear = area((46, 34), (50, 32), (52, 35), (50, 41), (47, 43))
    b.sep(ear, INK)
    b.fill(ear, IV[2])
    b.line([(50, 34), (48, 37), (49, 40)], IV[0])
    # 살쩍
    b.fill(area((44, 24, 1), (50, 24, 1), (48.6, 34, 1), (47, 41, 1), (45, 33)), HA[0])
    b.fill(area((18, 24, 1), (21, 24, 1), (19.5, 30), (18, 35, 1)), HA[0], face)
    leg = {"K": INK, "k": HA[1], "w": WHITE, "v": IV[2], "g": IV[1], "u": P["purple"][3], "U": P["purple"][2], "n": NI[1], "N": NI[3], "l": NI[4], "d": IV[0]}
    if mood == "normal":
        b.fill(area((31, 30, 1), (37, 27.6), (45, 29, 1), (37, 30.4)), INK)
        b.fill(area((18, 30, 1), (22, 28.4), (26, 30.4, 1), (22, 31)), INK)
        b.grid(31, 33, ["..ggggggggg.", "KKKKKKKKKKKK", "KKKKKKKKKKKK", "KwwKNnKwwwKK", ".vwKnnKwwv..", "..ggdddggg..", "...uuuuuu..."], leg)
        b.grid(18, 34, ["..ggggg.", "KKKKKKKK", "KKKKKKKK", ".wwKNKwK", ".vwKnKv.", "..gddg..", "..uuuu.."], leg)
    elif mood == "tired":
        b.fill(area((30, 28.4, 1), (37, 28.8), (46, 33.4, 1), (37, 31.4)), INK)
        b.fill(area((16, 33, 1), (21, 30), (27, 29, 1), (22, 32)), INK)
        b.grid(31, 32, ["....ggggg...", "..ggvvvvvgg.", ".gvvvvvvvvvg", "gvvvvvvvvvvg", "KKKKKKKKKKKK", ".KwKnnKwKKKK", "..UUUUUUUUU.", ".uuUUUUUUuu.", "..uuuuuuuu..", "...ddddd...."], leg)
        b.grid(18, 33, ["..gggg..", ".gvvvvg.", "gvvvvvvg", "gvvvvvvg", "KKKKKKKK", "KKwKnKwK", ".UUUUUU.", ".uuuuuu.", "..ddd..."], leg)
        # 식은땀
        b.grid(42, 38, ["..B..", ".BbB.", ".BbB.", "BwbbB", "BwbbB", ".BBB."], {"B": BL[2], "b": BL[4], "w": WHITE})
    else:
        b.line([(32, 30), (37, 28), (44, 30)], INK)
        b.line([(33, 30), (37, 29), (42, 30)], INK)
        b.line([(19, 31), (22, 29), (26, 30)], INK)
        b.grid(31, 33, ["...ggggggg..", "..gvvvvvvvg.", ".gvvvvvvvvvg", "KKvvvvvvvvKK", ".KKKvvvvKKK.", "..KKKKKKKK..", "...g.KK.g..."], leg)
        b.grid(19, 34, ["..gggg..", ".gvvvvg.", "gvvvvvvg", "KKvvvvKK", ".KKvvKK.", "..KKKK..", "...g...."], leg)
    # 콧날
    b.line([(27, 34), (25, 41), (23, 45)], IV[2])
    b.line([(28, 38), (28, 43)], IV[2])
    b.px(IV[0], (23, 46), (24, 47), (25, 47), (27, 47), (28, 46))
    # 먹 묻은 입술
    if mood == "gentle":
        b.grid(22, 49, ["KK..........KK", ".KK........KK.", "..KKnnnnnnKKg.", "...nKKKKKKn...", "...nnnNNNnn...", ".....gggg....."], leg)
    elif mood == "tired":
        b.grid(23, 50, ["............", "..KKKKKKKn..", ".KKnnnnnKKK.", "KKnnNNnnn.KK", "K..nnnnn...K", "....ggg....."], leg)
    else:
        b.grid(23, 50, ["............", "..nnnnnnnn..", "KKKKKKKKKKKK", ".nnnNNNnnn..", "...nnnnn....", "....ggg....."], leg)
    # 입가에 번진 먹
    b.px(IV[0], (34, 53), (35, 54), (33, 55))
    b.px(IV[1], (36, 53), (34, 56))
    # 갓과 구슬 갓끈
    gat(b, 34, 21, {"normal": 0, "tired": 8, "gentle": -2}[mood], G, 32, P["purple"][1])
    for i, (x, y) in enumerate(((49, 44), (48, 48), (46, 52), (44, 56), (41, 60), (38, 63), (34, 65), (29, 64), (25, 61))):
        c = BR if i % 3 else TE
        b.fill(oval(x + 0.5, y + 0.5, 1.7, 1.7), INK)
        b.fill(oval(x + 0.5, y + 0.5, 1.1, 1.1), c[2])
        b.px(c[3], (x, y))
        b.px(c[1], (x + 1, y + 1))
    return b


# ---------------------------------------------------------------- 서생원
def ratlord(mood: str) -> Bust:
    b = Bust()
    F = RO[1:]
    cry, sly = mood == "cry", mood == "sly"
    # 흰 도포
    body = area((4, 72, 1), (8, 66), (18, 61), (34, 58), (52, 58), (64, 63), (69, 72, 1))
    b.form(body, IV, 10, 0.08)
    b.line([(60, 63), (58, 72)], IV[0], body)
    for off, c in ((-1, IV[0]), (0, WHITE), (1, WHITE), (2, IV[3]), (3, IV[0])):
        b.line([(49 - off, 57), (42 - off, 65), (34 - off, 73)], c)
    for off, c in ((-1, IV[0]), (0, WHITE), (1, IV[3]), (2, IV[0])):
        b.line([(20 + off, 59), (24 + off, 66), (31 + off, 72)], c)
    # 머리: 뾰족한 주둥이와 늘어진 볼살
    head = area((60, 42), (56, 28), (46, 20), (32, 20), (24, 27), (15, 35), (6, 38), (4, 43), (9, 48), (18, 52), (23, 60), (36, 64), (51, 61), (59, 52))
    b.form(head, F, 15, 0.05, INK)
    muz = area((5, 42), (13, 38), (22, 40), (30, 45), (31, 53), (23, 57), (14, 51), (7, 47))
    b.form(muz, [RO[3], RO[4], RO[5], IV[2]], 8, 0.06, clip=head)
    b.line([(27, 60), (36, 62), (47, 59), (53, 53)], F[0], head)
    for x, y in ((50, 49), (46, 56), (54, 45), (41, 24), (46, 27), (36, 57), (51, 41)):
        b.line([(x, y), (x - 1, y + 3)], F[0], head)
        b.line([(x - 1, y), (x - 2, y + 2)], F[3], head)
    leg = {"K": INK, "w": WHITE, "v": IV[2], "g": F[1], "f": F[3], "d": F[0], "c": FF[2], "C": FF[3], "b": HA[1], "r": RED[2]}
    # 입과 앞니
    if cry:
        mouth = area((12, 49, 1), (22, 49), (33, 47, 1), (32, 56), (24, 61), (15, 58))
        b.fill(mouth, RED[0])
        b.form(oval(23, 60, 7, 3.6), [ROSE[1], ROSE[2]], 3, 0.1, clip=mouth)
        b.sep(mouth, INK)
        b.grid(13, 49, ["wwwKwww", "wwwKwww", "wwvKwwv", ".vv.vv."], leg)
    elif sly:
        mouth = area((12, 48, 1), (22, 51), (38, 43, 1), (35, 52), (26, 57), (16, 54.6))
        b.fill(mouth, RED[0])
        b.sep(mouth, INK)
        b.fill(area((12, 47, 1), (22, 50), (38, 43, 1), (35, 49), (25, 53.6), (16, 52)), IV[3], mouth)
        for x in (24, 28, 32):
            b.line([(x, 46), (x, 54)], IV[1], mouth & (YY < 52))
        b.grid(13, 49, ["wwwKwww", "wwwKwww", "wwwKwww", "wwvKwwv", "KKKKKKK"], leg)
        b.line([(38, 40), (40, 43), (39, 46)], F[0], head)
    else:
        b.line([(9, 48), (17, 51), (27, 51), (32, 48)], INK)
        b.grid(12, 50, ["KwwwKwwwK", "KwwwKwwwK", "KwwvKwwvK", ".KKK.KKK."], leg)
    # 코
    b.form(oval(6.6, 40, 4.4, 3.8), SK, 4, 0.08, INK)
    b.px(WHITE, (5, 38), (6, 38), (5, 39))
    # 눈
    if mood == "normal":
        b.grid(27, 30, ["...ddddddd...", ".ddfffffffdd.", "dffffffggggd.", "ffggggggggggd", "KKKKKKKKKKKKK", "KKwKKKwwwwKKK", ".KwKKKwwwvK..", "..dwKwwwvd...", "...ddddddd..."], leg)
        b.grid(14, 32, ["..dddd.", ".dffffd", "dffgggd", "KKKKKKK", "KwKKwwK", ".wKKwK.", ".dddd.."], leg)
        b.fill(area((26, 29, 1), (33, 25), (44, 28.6, 1), (34, 28)), HA[0])
        b.fill(area((13, 31, 1), (17, 27.6), (23, 28, 1), (18, 30)), HA[0])
    elif sly:
        b.grid(27, 30, [".........KKKK", "......KKKKKKK", "...KKKKKwwKK.", "KKKKwKKKwwKK.", ".KKwwKKKwKK..", "..KKKKKKKK...", "...ff..ff...."], leg)
        b.grid(13, 32, ["......KK", "...KKKKK", ".KKKwwKK", "KKwKKwK.", ".KKKKK..", "..ff...."], leg)
        b.fill(area((26, 31, 1), (33, 27.4), (45, 24, 1), (35, 30)), HA[0])
        b.fill(area((12, 30.4, 1), (17, 28.4), (23, 31.4, 1), (17, 31.4)), HA[0])
    else:
        b.grid(27, 28, ["...KKKKKKK...", ".KKwwwwwwwKK.", "KKwwKKKKKwwKK", "KwwKwwKKKKwwK", "KwwKwwKKKKwwK", "KwwKKKKKwKwwK", "KccwKKKKKwccK", ".KcccccccccK.", "..KKKKKKKKK.."], leg)
        b.grid(14, 30, ["..KKKK..", ".KwwwwK.", "KwKKKKwK", "KwKwKKwK", "KwKKKKwK", "KccKKccK", ".KccccK.", "..KKKK.."], leg)
        b.fill(area((25, 27, 1), (30, 22.6), (38, 23.6, 1), (31, 26)), HA[0])
        b.fill(area((12, 27, 1), (16, 26), (22, 28.6, 1), (16, 28.4)), HA[0])
        # 줄줄 흐르는 눈물
        for p, w in (([(35, 36), (36, 46), (39, 54), (38, 63)], [2, 2.4, 2.4, 2.8]), ([(16, 37), (13, 42), (11, 48)], [1.4, 1.6, 1.4])):
            t = b.strand(p, w)
            b.sep(t, FF[1])
            b.fill(t, FF[2])
            b.line([(q[0] - 1, q[1]) for q in p], FF[3], t)
    # 하얀 수염
    if cry:
        W = [([(20, 45), (30, 45), (41, 50), (47, 58)], [1, 1.2, 0.9, 0.5]), ([(20, 43), (34, 40), (47, 42)], [0.5, 0.6, 0.5]), ([(11, 46), (5, 50), (3, 57)], [0.8, 0.8, 0.5])]
    elif sly:
        W = [([(18, 45), (29, 45), (41, 41), (48, 36), (49, 31)], [1, 1.3, 1.2, 0.9, 0.5]), ([(11, 46), (5, 49), (3, 55), (7, 58)], [0.8, 0.8, 0.7, 0.5])]
    else:
        W = [([(18, 45), (29, 46), (40, 51), (47, 53), (52, 49)], [1, 1.4, 1.2, 0.9, 0.5]), ([(20, 43), (33, 41), (46, 42)], [0.5, 0.6, 0.5]),
             ([(12, 46), (8, 52), (5, 57)], [0.8, 0.9, 0.8]), ([(6, 57), (2, 53), (3, 48), (6, 49)], [0.7, 0.7, 0.6, 0.5])]
    for p, r in W:
        s = b.strand(p, r)
        b.sep(s, F[0] if r[0] < 0.7 else INK)
        b.fill(s, IV[2])
        b.line([(x, y - 0.5) for x, y in p], IV[3], s)
    gat(b, 35 + (2 if cry else 0), 19, {"normal": -2, "sly": -5, "cry": 12}[mood], HA, 31, HA[0])
    # 갓 앞으로 나온 둥근 귀
    ex, ey, rot = (60, 41, 50) if cry else (59, 33, 10)
    b.form(oval(ex, ey, 9 if not cry else 8, 10, rot), F, 6, 0.06, INK)
    b.form(oval(ex - 0.6, ey + 0.8, 6 if not cry else 5, 7, rot), SK[:3], 5, 0.0)
    # 갓끈 구슬
    for i, (x, y) in enumerate(((54, 54), (51, 58), (47, 61), (42, 64), (37, 66), (31, 66), (26, 64))):
        b.fill(oval(x + 0.5, y + 0.5, 1.6, 1.6), INK)
        b.fill(oval(x + 0.5, y + 0.5, 1.1, 1.1), BR[2] if i % 2 else RED[2])
        b.px(BR[3] if i % 2 else RED[3], (x, y))
    if mood == "normal":
        # 수염 끝을 꼬는 손
        b.form(area((5, 73, 1), (7, 66, 1), (18, 65, 1), (22, 73, 1)), IV, 6, 0.1, INK)
        b.line([(8, 68), (18, 67)], IV[1])
        b.form(area((7, 67), (6, 61), (10, 58), (16, 59), (19, 63), (17, 67)), SK, 5, 0.12, INK)
        b.form(b.strand([(15, 60), (11, 57), (7, 57)], [2, 1.7, 1.2]), SK, 2, 0.12, INK, soft=1)
        b.form(b.strand([(8, 64), (5, 61), (5, 59)], [1.8, 1.5, 1]), SK, 2, 0.12, INK, soft=1)
        for x in (12, 15):
            b.line([(x, 62), (x + 1, 65)], SK[0])
    elif sly:
        # 펼친 쥘부채
        px, py, r = 50, 77, 24
        ang, dist = np.degrees(np.arctan2(py - YY, XX - px)), np.hypot(XX - px, YY - py)
        fan = (dist <= r) & (ang > 34) & (ang < 158)
        b.sep(fan, INK)
        k = np.floor((ang - 34) / 10.4).astype(int)
        for i in range(12):
            b.fill(fan & (k == i), PA[3] if i % 2 else PA[2])
        b.fill(fan & (dist > r - 1.4), PA[0])
        b.fill(fan & (dist < 13), PA[0])
        for i in range(12):
            if i % 2:
                b.fill(fan & (dist < 13) & (k == i), DI[1])
        b.line([(35, 63), (43, 60), (54, 58)], LE[1])
        for x, y in ((41, 57), (47, 56), (52, 60)):
            b.px(RED[2], (x, y), (x + 1, y), (x, y + 1))
            b.px(RED[3], (x + 1, y + 1))
        b.form(area((41, 74, 1), (42, 68), (48, 65), (55, 67), (58, 74, 1)), SK, 5, 0.1, INK)
        for x in (46, 50, 54):
            b.line([(x, 67), (x, 72)], SK[0])
    return b


# ---------------------------------------------------------------- 도깨비 대장
def dokkaebi(mood: str) -> Bust:
    b = Bust()
    H = [HA[0], DI[0], DI[1], DI[2]]
    S = [SK[0], SK[1], SK[2], SK[3]]
    W = [DI[1], DI[2], DI[3], DI[4]]
    laugh = mood == "laugh"
    # 어깨에 멘 나무 방망이
    club = area((54, 58, 1), (53, 38), (53, 20), (55, 10), (61, 6), (67, 8), (70, 16), (69, 30), (66, 45), (62, 58, 1))
    b.form(club, W, 8, 0.12)
    for p in ([(60, 9), (59, 18), (57, 30), (58, 44)], [(65, 10), (67, 20), (66, 32), (62, 48)], [(62, 32), (62, 42)]):
        b.line(p, DI[1], club)
    for x, y, r in ((59, 14.6, 2.6), (64.4, 23.6, 3.2), (64, 38, 2.6)):
        b.form(oval(x, y, r, r), [DI[2], DI[3], DI[4], DI[5]], 3, 0.1, DI[1])
        b.px(DI[1], (round(x), round(y)), (round(x) + 1, round(y)))
    # 방망이에 돋은 새잎
    for p in (((60, 6), (56, 5), (53, 8)), ((61, 6), (62, 3), (66, 3))):
        b.form(b.strand(p, [0.8, 2, 0.5]), LE[1:], 2, 0.1, INK, soft=1)
    # 뒷머리
    tufts(b, [(47, 21, 9, -4, 4.4), (49, 27, 8, 1, 4.6), (49, 34, 10, 6, 5), (49, 42, 12, 9, 5), (47, 50, 13, 9, 5),
              (20, 22, -11, -7, 4), (18, 28, -12, -2, 4), (17, 35, -12, 4, 4), (17, 43, -10, 9, 4)], H, INK, -0.1)
    # 저고리와 드러난 가슴
    body = area((2, 72, 1), (6, 64), (16, 59), (34, 57), (54, 58), (66, 63), (70, 72, 1))
    b.form(body, TE, 9, 0.02, INK)
    chest = area((22, 56, 1), (48, 54, 1), (44, 64), (37, 74, 1), (29, 74, 1), (24, 64))
    b.form(chest, S, 9, -0.05)
    for off, c in ((-1, TE[0]), (0, IV[1]), (1, IV[3]), (2, IV[3]), (3, IV[2])):
        b.line([(51 - off, 56), (46 - off, 64), (39 - off, 73)], c)
    for off, c in ((-1, TE[0]), (0, IV[2]), (1, IV[3]), (2, IV[3])):
        b.line([(18 + off, 58), (21 + off, 65), (27 + off, 73)], c)
    # 귀와 얼굴
    ear = area((49, 33), (54, 31), (56, 36), (53, 43), (49, 44))
    b.form(ear, S, 4, 0, INK)
    b.line([(54, 34), (51, 37), (52, 41)], SK[0], ear)
    face = area((14, 28), (20, 18), (34, 15), (47, 19), (51, 31), (50, 46), (42, 56), (28, 58), (17, 53), (12, 42))
    b.form(face, S, 13, 0.1, INK)
    # 턱수염: 뺨에서 가슴까지
    beard = [(47, 44, 9, 12, 4), (43, 49, 9, 15, 5), (15, 45, -7, 11, 3.4), (37, 53, 6, 16, 5), (18, 50, -5, 14, 4), (31, 55, 2, 16, 5), (24, 54, -2, 16, 5)]
    tufts(b, beard, H, HA[0], 0.02, 0.1)
    b.form(area((12, 41, 1), (17, 46), (22, 47), (36, 47), (45, 44), (50, 34, 1), (52, 44), (46, 54), (34, 60), (22, 58), (14, 52)), H, 9, 0.05)
    for p in ([(47, 43), (44, 51), (45, 58)], [(41, 48), (38, 55), (39, 62)], [(16, 48), (17, 54), (14, 60)], [(21, 52), (21, 58)], [(33, 56), (33, 64)]):
        b.line(p, HA[0])
    # 입
    if laugh:
        m = area((14, 45, 1), (24, 47), (40, 43, 1), (37, 53), (27, 58), (18, 54))
        b.fill(m, RED[0])
        b.sep(m, INK)
        b.form(oval(26, 57, 8, 4.4), [ROSE[1], ROSE[2]], 4, 0.1, clip=m)
        t = area((15, 45, 1), (24, 47), (39, 43.6, 1), (37, 47.5), (25, 51), (17, 48.6))
        b.fill(t & m, IV[3])
        for x in (19, 23, 28, 33):
            b.line([(x, 46), (x, 51)], IV[1], t & m)
        b.fill(oval(30, 55.4, 1.6, 2), IV[3], m)
    elif mood == "grin":
        m = area((14, 47, 1), (24, 49.4), (42, 42, 1), (37, 51), (26, 55), (18, 52.6))
        b.fill(m, IV[3])
        b.sep(m, INK)
        for x in (18, 22, 27, 32, 36):
            b.line([(x, 44), (x, 54)], IV[2], m)
        b.line([(15, 49), (25, 52), (39, 46)], IV[1], m)
    # 콧수염
    for p, r in (([(24, 45), (32, 44), (41, 45), (47, 41)], [2.2, 2.6, 2, 0.4]), ([(21, 45), (15, 45), (10, 42)], [2, 1.8, 0.4])):
        s = b.strand(p, r)
        b.form(s, H, 3, 0.15, INK if mood != "content" else HA[0], soft=1)
    if mood == "content":
        lip = area((12, 44, 1), (18, 48.6), (26, 50), (35, 47.6), (43, 40.6, 1), (38, 49.6), (28, 54), (18, 52))
        b.form(lip, [SK[1], SK[2], SK[3]], 3, 0.1, INK)
        b.line([(24, 56), (28, 56.4), (32, 55)], SK[0])
    # 주먹코
    nose = area((22, 32), (26, 30), (30, 36), (32, 41), (28, 44.6), (20, 45), (15, 42), (16, 38), (20, 36))
    b.form(nose, [SK[0], ROSE[1], SK[2], SK[3]], 6, 0.1, None)
    b.line([(31, 37), (32, 41), (28, 45), (20, 45), (15, 43)], SK[0])
    b.line([(27, 31), (30, 35)], SK[1])
    b.fill(oval(18.5, 39, 1.5, 1.2), P["glow"][0])
    b.px(SK[0], (21, 44), (22, 44), (27, 43), (28, 43))
    # 볼
    for m in (oval(41, 39, 4.6, 2.8), oval(13.8, 39, 1.8, 2.6)):
        b.fill(m, ROSE[2], face)
    leg = {"K": INK, "w": WHITE, "v": IV[2], "b": LA[1], "B": LA[3], "d": SK[1], "D": SK[0]}
    if laugh:
        b.grid(31, 29, ["....KKKK....", "..KKKKKKKK..", ".KKK....KKK.", "KK........KK", "...dddddd..."], leg)
        b.grid(14, 29, ["..KKK..", ".KKKKK.", "KK...KK", "K.....K", "..ddd.."], leg)
        br = ([(30, 25), (36, 21), (45, 23), (50, 27)], [(22, 26), (18, 22), (12, 25)])
    elif mood == "grin":
        b.grid(31, 28, ["..KKKKKKK..", ".KKKKKKKKKK", "KKwKKKwwKK.", ".wwKbBKwwK.", ".vwKKbKwv..", "..dKKKdd...", "...ddd....."], leg)
        b.grid(14, 30, ["KKKKKK.", "KKKKKKK", "KwKBKwK", ".wKbKw.", ".ddddd."], leg)
        br = ([(29, 24), (35, 19), (44, 19), (50, 24)], [(23, 28), (18, 26.6), (11, 25)])
    else:
        b.grid(31, 31, ["KK.......KK", ".KKK...KKK.", "..KKKKKKKK.", "...dKKKdd..", "....ddd...."], leg)
        b.grid(14, 31, ["K.....K", "KK...KK", ".KKKKK.", "..KKK..", "..ddd.."], leg)
        br = ([(30, 25), (36, 22), (44, 23), (50, 28)], [(23, 25.6), (18, 23.4), (12, 27)])
    for p in br:
        b.form(b.strand(p, [1.2, 2.6, 2.2, 0.4] if len(p) == 4 else [1.2, 2.2, 0.4]), H[:3], 3, 0.1, SK[0], soft=1)
    # 앞으로 뻗친 머리
    tufts(b, [(46, 18, 9, 9, 4), (49, 22, 7, 14, 3.6), (18, 20, -7, 9, 3.4), (22, 18, -5, 8, 3), (40, 17, 5, 6, 3), (30, 17, -3, 6, 3)], H, INK, 0)
    # 감투
    G = [NI[0], NI[1], NI[2], NI[3]]
    back = area((21, 14, 1), (23, 5), (29, 2.6), (43, 2.6), (48, 5), (49, 15, 1))
    b.form(back, G, 8, 0.05, INK)
    front = area((16, 21, 1), (17, 11), (21, 8.4), (36, 8.4), (46, 7), (49, 9), (50, 20, 1), (33, 23.4))
    b.form(front, G, 7, 0.12, INK)
    b.fill(area((14, 17, 1), (32, 20), (52, 16.4, 1), (52, 22, 1), (33, 25), (14, 23, 1)) & front, NI[0])
    b.line([(16, 17), (32, 20), (50, 16)], NI[2], front)
    b.line([(18, 11), (22, 9), (34, 9)], NI[4], front)
    b.line([(24, 5), (29, 3), (36, 3)], NI[4], back)
    b.line([(38, 9), (41, 13), (40, 18)], NI[0], front)
    return b


# ---------------------------------------------------------------- 외엄니
def tusk() -> Bust:
    b = Bust()
    F = [DI[0], DI[1], DI[2], DI[3], DI[4]]
    B = [HA[0], HA[1], HA[2], HA[3]]
    Y = [RO[2], RO[4], RO[5], IV[2]]
    # 부러진 화살
    b.fill(b.strand([(50, 26), (59, 9)], [1.3, 1.3]), DI[2])
    b.line([(49, 26), (58, 9)], DI[4])
    for d, c in ((-1, RED[3]), (1, RED[2])):
        b.fill(area((58.4, 11, 1), (58.4 + d * 5 + 1, 8, 1), (61.5 + d * 4 + 1, 1.5, 1), (62.5, 3, 1)), c)
    b.line([(58, 11), (62, 3)], DI[1])
    for y in (4, 7):
        b.line([(61 - (y - 3) * 0.4, y + 1), (57 - (y - 3) * 0.4, y - 1)], RED[1])
    # 등갈기
    mane = [(63 - i * 2.7, 42 - 21 * math.sin(i * 0.13) + (i % 2), 6 - i * 0.8, -18 + (i % 3) * 3, 2.7) for i in range(13)]
    tufts(b, mane, B, INK, 0.18, 0.05)
    tufts(b, [(x, y + 3, dx * 0.6, d2 * 0.6, w) for x, y, dx, d2, w in mane], B, B[0], 0.22, 0.05)
    # 몸
    body = area((22, 74, 1), (26, 48), (38, 24), (50, 21), (61, 30), (67, 46), (68.6, 74, 1))
    b.form(body, F, 18, -0.02, INK)
    # 이끼
    moss = [LE[0], LE[1], LE[2], LE[3], LE[4]]
    pat = area((44, 22), (52, 19), (60, 26), (65, 36), (67, 45), (65.6, 50, 1), (65, 45, 1), (62, 47, 1), (60, 40, 1), (57, 43, 1), (56, 35, 1), (52, 36, 1), (51, 29, 1), (47, 30, 1))
    b.form(pat, moss, 6, 0, DI[0], clip=XX < 69, soft=1)
    for x, y in ((50, 22), (55, 25), (59, 30), (64, 37), (62, 41), (56, 31), (65, 43)):
        b.px(LE[4], (x, y), (x + 1, y), (x, y + 1))
        b.px(LE[1], (x + 2, y + 1), (x + 1, y + 2), (x + 2, y + 2))
    for x, y in ((53, 25), (61, 35)):
        b.px(PA[3], (x, y), (x + 1, y))
        b.px(PA[1], (x, y + 1), (x, y + 2))
    for x, y in ((58, 46), (64, 52), (55, 56), (61, 62), (66, 66), (53, 66), (60, 52), (67, 58), (57, 70), (49, 70)):
        b.line([(x, y), (x + 1, y + 5)], DI[0], body)
        b.line([(x - 1, y), (x, y + 4)], DI[4], body)
    # 먼 귀
    fe = area((23, 28, 1), (17, 20), (13, 9, 1), (24, 13), (32, 22, 1))
    b.form(fe, F[:4], 5, -0.1, INK)
    # 머리: 긴 주둥이까지 한 덩어리
    head = area((52, 34), (46, 22), (34, 19), (25, 24), (20, 33), (12, 41), (6, 47), (7, 60), (16, 64), (28, 64), (42, 62), (52, 50))
    b.form(head, F, 15, 0.16, INK)
    # 가까운 귀
    ne = area((41, 28, 1), (44, 16), (55, 9, 1), (56, 22), (50, 33, 1))
    b.form(ne, F, 6, 0.04, INK)
    b.form(area((45, 28, 1), (47, 19), (54, 12, 1), (53, 22), (49, 30, 1)), [SK[0], SK[1], SK[2]], 4, -0.1, clip=ne)
    # 이마 갈기
    tufts(b, [(42, 19, 4, 8, 2.4), (30, 20, -4, 6, 2.2), (39, 18, 2, 9, 2.4), (33, 18.6, -2, 8, 2.4), (36, 17.6, 0, 10, 2.4)], B, B[0], 0.25, 0.04)
    # 볼털
    tufts(b, [(48, 46, 10, 4, 4), (47, 51, 10, 9, 4), (43, 55, 8, 12, 4), (37, 58, 5, 11, 4)], Y, RO[0], 0)
    # 주둥이 주름
    for p in ([(22, 38), (24, 43), (23, 48)], [(18, 41), (20, 46), (19, 51)], [(14, 44), (16, 48), (15, 53)]):
        b.line(p, DI[1], head)
        b.line([(x - 1, y) for x, y in p], DI[5], head)
    # 입
    mouth = area((9, 59, 1), (22, 59), (38, 53, 1), (33, 61), (20, 66), (11, 65))
    b.fill(mouth, RED[0])
    b.sep(mouth, INK)
    b.form(area((8, 63, 1), (20, 65), (34, 59, 1), (38, 60), (30, 69), (16, 71), (9, 68)), F[:4], 6, 0.05, INK)
    b.grid(14, 60, ["w.w.w", "v.v.v"], {"w": IV[3], "v": IV[2]})
    # 코
    disc = oval(8, 52, 6.4, 8.4, 8)
    b.form(disc, SK, 6, 0, INK)
    b.fill(oval(5.5, 50, 1.6, 2.6, 8), INK)
    b.fill(oval(10.4, 51.4, 1.7, 2.8, 8), INK)
    b.px(P["glow"][0], (5, 45), (6, 45), (4, 46))
    T = [PA[0], PA[2], PA[3], IV[3]]
    # 부러진 엄니
    st = area((16, 64, 1), (13, 60), (14, 55, 1), (16, 57, 1), (17.5, 54, 1), (20.6, 58), (21, 64, 1))
    b.form(st, T, 4, 0.1, INK, soft=1)
    # 온전한 엄니
    t = b.strand([(27, 65), (31, 58), (30, 49), (22, 39)], [4, 3.8, 2.8, 0.6])
    b.form(t, T, 4, 0.08, INK, soft=1)
    b.line([(27, 63), (32, 62)], PA[0], t)
    b.line([(29, 59), (34, 58)], PA[1], t)
    # 눈과 눈썹, 흉터
    leg = {"K": INK, "y": BR[3], "o": FI[2], "w": WHITE}
    b.grid(31, 31, [".........KKK", ".....KKKKKKK", "..KKKKKyyyKK", "KKKyywKKyyK.", "KKyyyyKKyyK.", ".KKoyyyooK..", "...KKKKKK..."], leg)
    b.grid(19, 32, ["KKK...", "KKKKK.", ".KyKKK", ".KyKyK", "..KKK."], leg)
    # 하얗게 센 눈썹
    tufts(b, [(41, 28, 9, -4, 2), (38, 29, 9, -6, 2), (35, 30, 8, -7, 2), (32, 31.4, 7, -6, 1.9), (29.6, 32.6, 5, -5, 1.6)], [RO[4], RO[5], IV[2], IV[3]], INK, 0.12, 0.05)
    tufts(b, [(24, 31.6, -4, -4, 1.5), (26, 32, -3, -5, 1.4)], [RO[4], RO[5], IV[2]], INK, 0.1, 0.05)
    for p in ([(38, 41), (43, 48)], [(43, 41), (39, 48)]):
        b.line([(x + 1, y) for x, y in p], DI[0])
        b.line(p, SK[2])
    return b


# ---------------------------------------------------------------- 구미호: 본모습
def fox_beast() -> Bust:
    b = Bust()
    R = RED
    # 부챗살로 펼친 꼬리. 뒤에서 앞으로, 끝은 여우불 빛
    for tx, ty, w in ((69, 65, 5), (52, 3, 6), (69.4, 51, 6), (62.4, 9, 6.4), (69.4, 36, 6.6), (68, 21.6, 7)):
        p = [(44, 58), (44 + (tx - 44) * 0.62, 58 + (ty - 58) * 0.56), (tx, ty)]
        t = b.strand(p, [3, w * 0.8, w, w * 0.7, 0.8])
        b.form(t, IV[1:], 6, 0.22, INK, soft=2)
        ln = math.hypot(tx - 44, ty - 58)
        along = ((XX - 44) * (tx - 44) + (YY - 58) * (ty - 58)) / ln
        cross = ((XX - 44) * (ty - 58) - (YY - 58) * (tx - 44)) / ln
        cut = along + np.abs((cross + 1) % 4 - 2) * 2 > ln - 7
        hues(b, t & cut, IV[1:], (FF[1], FF[2], FF[3]))
        b.line([(44 + (tx - 44) * k, 58 + (ty - 58) * k) for k in (0.3, 0.72)], IV[2], t)
    # 목과 가슴 털
    neck = area((15, 74, 1), (19, 58), (32, 42), (44, 38), (50, 50), (54, 74, 1))
    b.form(neck, IV[1:], 12, 0.12, INK)
    tufts(b, [(48, 55, 7, 13, 4.6), (22, 60, -7, 13, 4.4), (45, 60, 4, 15, 5), (28, 62, -4, 15, 5), (41, 60, 2, 18, 5.4), (35, 62, -1, 17, 5)], IV[1:], IV[1], 0.22)
    # 먼 귀
    fe = area((38, 26, 1), (42, 13), (48, 5, 1), (52, 16), (50, 32, 1))
    b.form(fe, IV[:3], 5, 0.1, INK)
    b.fill(area((42, 26, 1), (45, 15), (47.6, 9, 1), (48.6, 28, 1)), R[0], fe)
    # 볼 털: 뒤로 뻗친 세 갈래
    ruff = area((38, 25, 1), (45, 28), (52, 28, 1), (50, 34), (57, 39, 1), (51, 43), (54, 53, 1), (46, 51), (45, 60, 1), (40, 54), (35, 60, 1), (31, 50, 1))
    b.form(ruff, IV[1:], 7, 0.3, INK, soft=2)
    for p in ([(47, 38), (53, 39)], [(46, 44), (51, 49)], [(42, 49), (44, 55)]):
        b.line(p, IV[1], ruff)
    # 아래턱과 벌린 입
    jaw = area((38, 48, 1), (28, 55), (16, 59), (10, 57, 1), (13, 62.4), (26, 63), (37, 57))
    b.form(jaw, IV[1:], 5, 0.06, INK)
    m = area((38, 44, 1), (24, 47), (8, 48, 1), (10, 57.4), (24, 57.4), (36, 52))
    b.fill(m, R[0])
    b.form(area((33, 50), (24, 52), (13, 54), (18, 58), (29, 56)), [R[1], ROSE[1], ROSE[2]], 4, 0, clip=m)
    # 머리와 주둥이
    head = area((49, 38), (47, 27), (37, 21), (27, 24), (20, 32), (11, 37), (4, 40.6), (3, 45), (8, 49.4), (20, 49.6), (32, 48.6), (43, 46))
    b.form(head, IV[1:], 12, 0.2, INK)
    # 가까운 귀
    ne = area((23, 28, 1), (23, 16), (28, 2, 1), (36, 12), (42, 28, 1), (33, 30))
    b.form(ne, IV[1:], 7, 0.16, INK)
    b.form(area((27, 27, 1), (26.6, 18), (28.6, 9, 1), (34, 16), (37.4, 27, 1)), [R[0], R[1], R[2]], 6, -0.12, clip=ne)
    b.form(area((23.6, 11, 1), (28, 2, 1), (34, 10, 1), (31, 8.6, 1), (29, 11.6, 1), (26.4, 8.6, 1)), FOX[1:], 4, 0.1, clip=ne)
    # 이마 털이 귀 뿌리를 덮는다
    tufts(b, [(36, 28, 3, -6, 2), (31, 28, 1, -6, 2), (26, 28.6, -2, -5, 1.8)], IV[2:], IV[1], 0.3)
    # 코와 이빨
    b.form(area((1.6, 39.4), (6, 37), (10, 39.6), (7.6, 43.6), (3, 43.6)), [INK, HA[1], HA[3]], 3, -0.15, INK)
    b.line([(7, 45), (9, 48), (20, 49), (33, 47), (39, 43)], INK)
    b.line([(11, 49), (20, 50), (32, 48)], R[1])
    for x, y, h, w in ((10, 49, 8, 3.4), (16, 50, 4, 2), (20, 50, 4, 2), (24, 50, 6, 3), (29, 49, 3, 2)):
        b.fill(area((x, y, 1), (x + w, y, 1), (x + 0.6, y + h, 1)), WHITE)
    for x, y, h in ((14, 59, 6), (20, 59, 3), (25, 58, 3)):
        b.fill(area((x - 1, y, 1), (x + 1.6, y, 1), (x, y - h, 1)), WHITE)
    # 붉게 칠한 눈매
    leg = {"K": INK, "y": BR[3], "Y": BR[2], "R": R[1], "r": R[2], "w": WHITE}
    b.grid(21, 30, ["...........KKKK", "........KKKKKKr", ".....KKKKyyyKrr", "..KKKyyKyyyyKr.", "KKKyyyyKyyYKr..", ".rKKyyyKYYKr...", "..rrKKKKKKr....", "....rrrrrr....."], leg)
    b.grid(13, 32, ["...KKK", ".KKKyK", "KKyKyK", ".rKKKr"], leg)
    # 이마와 볼의 붉은 무늬
    b.fill(area((27, 26, 1), (30, 24, 1), (26, 30), (20, 35, 1), (23, 30)), R[2])
    for p in ([(40, 36), (45, 34), (50, 34)], [(38, 40), (45, 39), (51, 41)], [(36, 43), (42, 44), (47, 48)]):
        b.fill(b.strand(p, [0.6, 1.4, 0.4]), R[2])
    b.line([(24, 39), (18, 42), (12, 44)], IV[1], head)
    for x, y in ((14, 46), (17, 47), (20, 46)):
        b.px(IV[0], (x, y))
    return b


# ---------------------------------------------------------------- 이무기와 용
def scales(b: Bust, m: Mask, ramp: Ramp, w: int = 8, h: int = 5) -> None:
    """겹친 비늘. 아래쪽 테두리는 한 단계 어둡고 왼쪽 위는 밝다"""
    row = np.floor(YY / h)
    x = (XX + (row % 2) * (w // 2)) % w - (w - 1) / 2
    y = YY % h
    rim = np.abs(y - (h - 1) * np.sqrt(np.clip(1 - (x / (w / 2)) ** 2, 0, 1))) < 0.6
    hi = (y == 0) & (x < 0) & (x > -w / 2 + 1)
    b.step(m & rim, ramp, -1)
    b.step(m & hi & ~rim, ramp, 1)


def serpent(kind: str) -> Bust:
    b = Bust()
    dragon, hope = kind == "dragon", kind == "hope"
    S = BL
    U = WA[1:] if not dragon else PA
    Y = BR
    dy = -2 if hope else 0
    up = 3 if hope else 0

    def at(*pts: Sequence[float]) -> list[tuple[float, ...]]:
        return [(q[0], q[1] + dy, *q[2:]) for q in pts]

    # 목덜미를 따라 선 갈기
    if dragon:
        tufts(b, [(48, 38, 21, -11, 5), (56, 36, 13, -8, 4.4), (52, 44, 18, -3, 5), (54, 50, 16, 3, 5), (56, 56, 14, 7, 5), (56, 63, 13, 8, 4.6)],
              [Y[0], Y[1], Y[2], Y[3], FI[4]], INK, 0.02, -0.18)
    else:
        tufts(b, [(54, 46 + dy, 13, -4, 2.6), (57, 54, 12, 0, 2.6), (59, 62, 11, 3, 2.6), (60, 69, 10, 4, 2.4)], TE, INK, 0.1, -0.1)
    # 목
    neck = area((22, 74, 1), (28, 61), (32, 48), *at((44, 34), (54, 38)), (60, 54), (63, 74, 1))
    b.form(neck, [NI[1], *S[:4]] if not dragon else S, 14, 0.0, INK)
    scales(b, neck, [NI[1], *S[:4]] if not dragon else S)
    belly = area((22, 74, 1), (28, 61), (32, 48), (38, 47), (39, 60), (36, 74, 1))
    b.form(belly, U, 10, 0.1, S[0], clip=neck)
    for y in range(54, 73, 5):
        b.line([(24, y + 1), (31, y + 2), (39, y - 1)], U[0], belly)
        b.line([(24, y + 2), (30, y + 3), (38, y)], U[3], belly)
    # 턱밑 가시
    c = Y if dragon else TE
    tufts(b, [(33, 56 + dy - up, 5, 8, 2.8), (26, 58 + dy - up, 2, 9, 2.8), (19, 57 + dy - up, 0, 8, 2.6)], c, INK, 0.1)
    # 아래턱
    jaw = area(*at((46, 42, 1), (36, 51 - up), (20, 54 - up), (9, 52 - up), (11, 57 - up), (22, 60 - up), (36, 58 - up), (48, 50)))
    b.form(jaw, U, 6, 0.04, INK)
    m = area(*at((44, 43, 1), (26, 47), (8, 47, 1), (12, 54.4 - up), (24, 54.4 - up), (38, 50 - up / 2)))
    b.fill(m, RED[0])
    b.form(area(*at((37, 49), (24, 50), (15, 52), (24, 55), (36, 52))), [ROSE[0], ROSE[1], ROSE[2]], 4, 0, clip=m & (YY > 49 + dy))
    # 머리: 불룩한 코끝, 잘록한 콧등, 솟은 이마
    head = area(*at((55, 38), (52, 25), (43, 18), (33, 20), (26, 26.4), (20, 30.6), (14, 31), (8, 32), (3, 36.4), (4, 42), (8, 47), (19, 48.6), (33, 47.6), (45, 48), (52, 46)))
    hs = [NI[1], *S[:4]] if not dragon else S
    b.form(head, hs, 13, 0.16 if not dragon else 0.1, INK)
    for x, y in ((42, 38), (38, 39), (45, 34), (41, 34.6), (34, 39.6)):
        b.line(at((x, y), (x + 1, y + 1), (x + 3, y)), hs[1], head)
        b.line(at((x, y - 1), (x + 1, y - 1)), hs[4], head)
    # 광대에서 코끝으로 흐르는 윗입술 살
    lip = area(*at((4, 40), (10, 42), (20, 42), (33, 40), (45, 36), (50, 41), (44, 47), (32, 47), (18, 48), (7, 46.4)))
    b.form(lip, hs[1:4] if not dragon else hs[:4], 6, 0.1, clip=head)
    b.line([(q[0], q[1]) for q in at((10, 41), (20, 41), (33, 39), (44, 35))], hs[3], head)
    # 콧구멍과 콧등 주름
    b.form(area(*at((8, 38), (9, 34), (14, 32.4), (17, 35.6), (14, 39))), hs[1:], 4, 0.12, hs[1], clip=head)
    b.fill(area(*at((9, 37.6), (11, 34.8), (14.6, 34.6), (13, 37.6))), INK)
    b.px(hs[4], *[(x, y + dy) for x, y in ((7, 32), (8, 32), (6, 33))])
    for x in (20, 24):
        b.line(at((x, 31.6 - (x - 20) * 0.5), (x + 2, 34), (x + 1, 38)), hs[1], head)
        b.line(at((x + 1, 32 - (x - 20) * 0.5), (x + 3, 34), (x + 2, 38)), hs[4], head)
    # 입술과 이빨
    b.line(at((5, 46), (18, 48), (32, 47), (45, 42)), INK)
    b.line(at((6, 45), (18, 47), (32, 46), (43, 42)), U[2], head)
    for x, h in ((8, 7), (14, 3), (19, 3), (24, 5), (30, 3), (35, 3)) if not hope else ((8, 5), (24, 3)):
        b.fill(area((x - 1, 47.6 + dy, 1), (x + 2, 48 + dy, 1), (x + 0.4, 48 + h + dy, 1)), WHITE)
    for x, h in () if hope else ((12, 4), (21, 3), (28, 3)):
        b.fill(area((x - 1, 55.4, 1), (x + 1.4, 55.4, 1), (x + 0.2, 55.4 - h, 1)), IV[3])
    # 아가미 뒤로 펼친 볼 지느러미
    fan = [(50, 38, 11, -13, 2.8), (51, 40, 16, -8, 2.8), (52, 43, 17, -2, 2.8), (51, 46, 15, 5, 2.8), (49, 48, 10, 10, 2.8)]
    if hope:
        fan = [(x, y, dx * 0.9, dy_ * 0.6 + 5, w) for x, y, dx, dy_, w in fan]
    if dragon:
        fan = [(x, y, dx * 0.7, dy_ * 0.7 + 2, w + 0.4) for x, y, dx, dy_, w in fan]
    tufts(b, [(x, y + dy, dx, d2, w) for x, y, dx, d2, w in fan], c[1:] if not dragon else [*Y, FI[4]], INK, 0.12, 0.02)
    cheek = area(*at((47, 33), (52, 36), (54, 42), (51, 49), (46, 50), (49, 43)))
    b.form(cheek, hs, 4, 0.12, INK)
    # 뿔
    if dragon:
        G = [Y[0], Y[1], Y[2], Y[3]]
        for p, r in (([(38, 20), (39, 11), (46, 3)], [2.6, 2.2, 0.6]), ([(39, 11), (34, 7), (33, 2)], [1.6, 1.3, 0.5])):
            b.form(b.strand(p, r), G[:3], 3, 0, INK, soft=1)
        for p, r in (([(56, 13), (63, 13), (68, 8)], [1.8, 1.5, 0.5]), ([(48, 25), (53, 14), (62, 3)], [3.6, 2.9, 0.7]), ([(53, 14), (51, 7), (53, 2)], [1.9, 1.5, 0.5])):
            b.form(b.strand(p, r), G, 3, 0.1, INK, soft=1)
    else:
        # 살갗을 뚫고 겨우 돋은 뿔
        for x, y, h, w in ((34, 19.6, 6, 2.6), (47, 21, 12, 4)):
            f = b.strand([(x, y + dy), (x + 0.6, y - h * 0.6 + dy), (x + 3, y - h + dy)], [w, w * 0.8, w * 0.36])
            b.form(f, IV, w, 0.05, INK, soft=1)
            if w > 3:
                hues(b, f & (YY < y - 6 + dy), IV, (BR[1], BR[2], BR[3], BR[3]))
            k = area((x - w - 1.4, y + dy), (x, y - 0.6 + dy), (x + w + 1.4, y + 1 + dy), (x, y + 2.6 + dy))
            b.form(k, hs[2:], 3, 0.15, hs[0], clip=head, soft=1)
    # 눈
    leg = {"K": INK, "y": BR[3], "Y": BR[2], "o": FI[2], "w": WHITE, "t": FF[3], "T": FF[2], "e": FF[1], "v": IV[2], "b": hs[0]}
    if hope:
        b.grid(30, 25, ["...KKKKKKK...", ".KKKYYYYYKKK.", "KKYYKKKKKYYKK", "KYYwwKKKKKYYK", "bYywwKKKKKyYb", "byyKKKKKKKyyb", "byyKKKKKwKyyb", ".byyKKKKKyyb.", "..bbyyyyybb..", "....bbbbb...."], leg)
        b.grid(19, 26, ["..KKKK.", ".KKYYKK", "KKYKKYK", "KYwwKKY", "byKKKKy", "byKKKKy", "byyKKyy", ".byyyyb", "..bbbb."], leg)
        b.form(b.strand([(29, 23), (34, 20.6), (43, 23)], [0.8, 1.6, 0.8]), hs[1:], 3, 0.2, hs[0], soft=1)
        t = b.strand([(39, 34), (40, 38), (39, 42)], [1, 1.6, 2])
        b.sep(t, FF[1])
        b.fill(t, FF[2])
        b.px(FF[3], (39, 34), (39, 35), (39, 36), (39, 37), (38, 40), (38, 41))
    else:
        if dragon:
            leg |= {"y": WHITE, "Y": WHITE, "o": FF[2], "u": FF[1]}
            b.grid(29, 27, ["KKKK.........", "KKKKKKKKK....", ".KyyooKKKKKK.", ".KyyuKoyyyKKK", "..KyuKoyyyK..", "...KKooyKKK..", ".....KKKK...."], leg)
            b.grid(20, 27, [".KKKKK", "KKKKKK", ".KoKyK", ".KoKKK", "..KKK."], leg)
            b.form(b.strand([(25, 28), (32, 24.4), (42, 22.6), (52, 25)], [1, 2.4, 2.6, 0.6]), [*Y, FI[4]], 3, 0.1, INK, soft=1)
            b.form(b.strand([(24, 26), (20, 25), (18, 27)], [1.4, 1.5, 0.5]), Y, 3, 0.1, INK, soft=1)
        else:
            b.grid(28, 25, ["..........KKKK", "......KKKKKKK.", "...KKKKKKyyKK.", "KKKKyyyyKyyyK.", "KKyyyyyKKyyK..", ".KYyyyyKKyYK..", "..KKYYYKYYK...", "....KKKKKK...."], leg)
            b.grid(19, 27, ["KK.....", "KKKK...", "KyyKKK.", "KyyKyyK", ".KyKyYK", "..KKKK."], leg)
            b.form(b.strand([(25, 29), (33, 25.6), (40, 22.6), (48, 21)], [1.2, 2.2, 2.4, 0.8]), hs[1:], 3, 0.14, INK, soft=1)
    # 긴 수염
    wc = IV if not dragon else BR
    for p, k in ((at((5, 43), (2.6, 50), (6, 59), (3, 69)), 0), (at((15, 41), (12, 47), (15, 56), (19, 63), (15, 71)), 1)):
        s = b.strand(p, [1.3, 1.1, 0.9, 0.5])
        b.sep(s, INK)
        b.fill(s, wc[1 + k])
        b.line([(x - 0.6, y) for x, y in p], wc[2 + k], s)
    return b


# ---------------------------------------------------------------- 불가살이
def bulgasari() -> Bust:
    b = Bust()
    S = [NI[0], ST[0], ST[1], ST[2], ST[3]]
    # 등에 박힌 깃대와 칼
    b.fill(b.strand([(55, 34), (59, 3)], [1.2, 1.2]), DI[3])
    b.line([(54, 34), (58, 3)], DI[5])
    flag = area((60, 4, 1), (64, 6), (70, 3, 1), (68, 9), (70, 16, 1), (64, 14), (59, 18, 1))
    b.form(flag, RED, 4, 0.05, INK, soft=1)
    b.line([(60, 5), (64, 7), (70, 4)], BR[2], flag)
    # 바늘 갈기: 뒤로 눕고 끝이 삐죽하다
    sp = []
    for r, n, ln, w in ((21, 11, 13, 2.8), (17, 10, 12, 2.8), (12, 9, 11, 2.6)):
        for i in range(n):
            t = math.radians(-112 + i * (150 / (n - 1)) + r)
            sp.append((44 + r * math.cos(t), 44 + r * 1.1 * math.sin(t), ln * math.cos(t + 0.35), ln * math.sin(t + 0.35), w))
    body = area((30, 74, 1), (32, 44), (42, 26), (56, 28), (65, 44), (68, 74, 1))
    b.form(body, S[:3], 18, -0.1, INK)
    tufts(b, [q for q in sp if q[0] + q[2] < 70 and q[1] + q[3] > 2], S[:4], INK, 0.04, 0.02)
    # 정수리에 박힌 칼
    b.form(area((44, 26, 1), (42, 10, 1), (47, 9, 1), (49.6, 26, 1)), [ST[2], ST[3], ST[4]], 3, 0.1, INK, soft=1)
    guard = area((37, 8.6, 1), (50, 6.6, 1), (50.4, 9.6, 1), (37.4, 11.6, 1))
    b.sep(guard, INK)
    b.fill(guard, BR[2])
    b.line([(38, 10.6), (50, 8.6)], BR[1])
    b.sep(area((41, 3.4, 1), (44, 3, 1), (44.8, 7, 1), (42, 7.4, 1)), INK)
    b.fill(area((41, 3.4, 1), (44, 3, 1), (44.8, 7, 1), (42, 7.4, 1)), RED[2])
    b.line([(44, 3), (45, 7)], RED[1])
    b.fill(oval(42.4, 2.4, 2.2, 1.4), BR[3])
    # 먼 귀
    e = oval(20, 24, 5, 5.4)
    b.form(e, S[:4], 5, 0, INK)
    # 머리: 곰처럼 넓은 이마와 볼
    head = area((16, 31), (22, 22), (33, 18), (44, 21), (51, 29), (53, 40), (49, 50), (40, 54), (26, 53), (17, 45), (14.6, 37))
    b.form(head, S, 14, 0.12, INK)
    tufts(b, [(x, y, dx, dy, 2) for x, y, dx, dy in ((27, 22, -3, -9), (33, 21, 0, -11), (39, 22, 3, -10), (30, 25, -1, -7), (36, 25, 2, -7))], S[1:], INK, 0.12, 0.02)
    e = oval(50, 27, 6, 6.6)
    b.form(e, S, 5, 0.02, INK)
    b.form(oval(49, 28.4, 3.6, 4), [NI[0], NI[1], NI[2]], 4, 0, clip=e)
    # 뺨의 쇠털
    tufts(b, [(50, 38, 10, 0, 2.6), (50, 43, 10, 5, 2.6), (47, 48, 9, 9, 2.8), (43, 52, 6, 12, 2.8)], S[1:4], INK, 0.12, 0.02)
    # 벌어진 입과 송곳니
    jaw = area((22, 58, 1), (32, 60), (42, 53, 1), (45, 57), (40, 64), (30, 67), (22, 65))
    b.form(jaw, S[:4], 5, 0.02, INK)
    m = area((21, 52, 1), (32, 51), (43, 47, 1), (42, 55), (32, 61), (22, 60))
    b.fill(m, LA[0])
    b.sep(m, INK)
    b.form(area((22, 58), (29, 56), (36, 56), (31, 61), (22, 61)), [RED[0], RED[1]], 3, 0, clip=m)
    # 축 처진 윗입술
    b.form(area((24, 46), (34, 44), (46, 44), (48, 48), (42, 51.6), (33, 53), (24, 52)), S[1:], 5, 0.1, INK)
    for x, y, h, w in ((33, 52, 9, 3.4), (41, 50, 6, 2.6)):
        t = area((x, y, 1), (x + w, y - 0.6, 1), (x + 1, y + h, 1))
        b.sep(t, INK)
        b.fill(t, IV[3])
        b.line([(x + w - 0.6, y), (x + 1.4, y + h - 1)], IV[1], t)
    # 코
    trunk = b.strand([(25, 34), (20, 45), (17, 56), (12, 65), (5, 63), (4.4, 57)], [6.4, 7.4, 6.6, 5, 3.6, 2.8])
    b.sep(trunk, INK, ~oval(26, 31, 10, 9))
    b.form(trunk, S, 7, 0.14)
    b.fill(oval(25, 30, 6, 4) & trunk, S[3])
    for p in ([(18, 37), (23, 40), (30, 39)], [(15, 42), (20, 45), (27, 45)], [(13, 47), (18, 50), (25, 50)], [(11, 52), (16, 55), (23, 56)], [(10, 57), (14, 60), (21, 61)]):
        b.line(p, S[1], trunk)
        b.line([(x, y + 1) for x, y in p], S[4], trunk & (XX < p[1][0] + 1))
    b.px(INK, (3, 55), (4, 55), (5, 55), (4, 56))
    # 무겁게 처진 이마와 눈
    leg = {"K": INK, "o": BR[2], "f": BR[3], "F": WHITE, "d": S[1], "O": FI[2]}
    b.fill(area((31, 34, 1), (37, 31), (46, 35, 1), (45, 40), (36, 42)), S[1])
    b.grid(31, 33, ["KKKK.........", "KKKKKKKK.....", ".KffFKKKKKK..", ".KfFFfKKffKKK", "..KoffKKfoKK.", "...KKoooKKK..", ".....KKKK...."], leg)
    b.grid(12, 34, [".....K", "..KKKK", "KKKfFK", "KfKfFK", ".KooK.", "..KK.."], leg)
    b.form(b.strand([(27, 31), (34, 29), (46, 34)], [1.6, 3, 1.4]), S[1:], 3, 0.16, INK, soft=1)
    b.form(b.strand([(22, 32), (17, 30.4), (13, 32.6)], [1.4, 2.2, 0.8]), S[1:], 3, 0.16, INK, soft=1)
    b.line([(33, 41), (38, 43), (45, 41)], S[4])
    b.line([(34, 42), (39, 44), (45, 42)], S[1])
    for p in ([(26, 27), (30, 26), (34, 27)], [(27, 24), (31, 23), (36, 24)]):
        b.line(p, S[1])
        b.line([(x, y + 1) for x, y in p], S[4])
    # 눈물처럼 흘러내린 녹
    for p in ([(38, 40), (38, 45), (39, 50)], [(35, 39), (35, 43)], [(14, 39), (14, 45)]):
        b.line(p, FOX[1])
        b.line([(x + 1, y) for x, y in p[:2]], LA[1])
    b.px(FOX[2], (38, 41), (35, 40), (14, 40))
    # 삼키다 만 갑옷 조각
    arm = area((52, 57, 1), (66, 53, 1), (69, 74, 1), (52, 74, 1))
    b.sep(arm, INK)
    b.fill(arm, INK)
    for j in range(3):
        for i in range(5):
            x, y = 51 + i * 4 + j, 57 + j * 6 - i
            b.fill(area((x, y, 1), (x + 2.6, y - 0.6, 1), (x + 2.6, y + 4, 1), (x, y + 4.6, 1)), ST[2], arm)
            b.line([(x, y), (x, y + 4)], ST[4], arm)
            b.line([(x + 2, y), (x + 2, y + 3)], ST[1], arm)
            b.line([(x, y), (x + 2, y - 0.5)], RED[2], arm)
    # 목에 걸린 금방울
    b.line([(28, 68), (36, 66), (47, 62)], INK)
    b.line([(28, 67), (36, 65), (47, 61)], RED[2])
    b.form(oval(36, 68, 4.4, 4.4), BR, 4, 0.1, INK)
    b.line([(33, 69), (39, 69)], BR[0])
    b.px(INK, (36, 70), (36, 71))
    return b


FACES: dict[str, list[tuple[str, Callable[[], Bust]]]] = {
    "tusk": [("normal", tusk)],
    "ratlord": [(m, lambda m=m: ratlord(m)) for m in ("normal", "sly", "cry")],
    "gumiho": [("human", lambda: fox_lady(False)), ("beast", fox_beast), ("soft", lambda: fox_lady(True))],
    "dokkaebi": [(m, lambda m=m: dokkaebi(m)) for m in ("laugh", "grin", "content")],
    "reaper": [(m, lambda m=m: reaper(m)) for m in ("normal", "tired", "gentle")],
    "imugi": [(m, lambda m=m: serpent(m)) for m in ("normal", "hope")],
    "dragon": [("normal", lambda: serpent("dragon"))],
    "bulgasari": [("normal", bulgasari)],
}


def check(im: Image.Image, who: str, count: int) -> None:
    """크기, 공용 색, 반투명, 가장자리 잘림을 검사한다"""
    if im.size != (N * count, N):
        raise SystemExit(f"{who}: 크기 {im.size}, 기대 {(N * count, N)}")
    if bad := off_palette(im):
        raise SystemExit(f"{who}: 공용 색에 없는 색 {bad}")
    a = np.array(im)
    if not np.isin(a[:, :, 3], (0, 255)).all():
        raise SystemExit(f"{who}: 반투명 픽셀이 있다")
    ink = np.array(rgba(INK), np.uint8)
    for i in range(count):
        f = a[:, i * N : (i + 1) * N]
        for side, rim in (("왼쪽", f[:-1, 0]), ("오른쪽", f[:-1, -1]), ("위", f[0])):
            cut = (rim[:, 3] > 0) & (rim != ink).any(-1)
            if cut.any():
                raise SystemExit(f"{who} {i}번째 표정: {side} 가장자리에서 그림이 잘렸다({int(cut.sum())}점)")


def main() -> None:
    folder = Path(sys.argv[sys.argv.index("--preview") + 1]) if "--preview" in sys.argv else None
    for who, moods in FACES.items():
        name = f"face_{who}.png"
        save(sheet([[f().done() for _, f in moods]], N, N), name)
        im = Image.open(OUT / name).convert("RGBA")
        check(im, who, len(moods))
        if folder:
            preview(im, folder / f"{who}_6.png", 6)
    order = {who: [m for m, _ in moods] for who, moods in FACES.items()}
    (SHEETS / "faces_boss.json").write_text(json.dumps(order, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
