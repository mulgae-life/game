"""셋째 사냥터의 주인 구미호.

실행: python3 tools/art/boss_fox.py [--preview 폴더]
결과: public/assets/gumiho.png(96x96, 5x2칸), public/assets/face_gumiho.png(72x72, 3칸)
전투 그림의 줄은 사람인 척하는 아씨와 본모습, 열은 서기, 숨쉬기, 기 모으기, 공격, 맞음.
얼굴의 칸은 human, beast, soft. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from PIL import Image

from faces_boss import XX, YY, Bust, area, hues, oval, put, tufts
from mob_kit import Art, Pt, fire_ball
from pix import INK, PAL, off_palette, preview, save, sheet

P = PAL
FF, HAIR, IV = P["foxfire"], P["hair"], P["ivory"]
WHITE = "#ffffff"
RED, BR, TE, ROSE, ST = P["red"], P["brass"], P["teal"], P["rose"], P["steel"]
# 털은 차가운 흰빛, 저고리는 따뜻한 흰빛이라 겹쳐도 갈린다
FUR = [ST[2], ST[3], ST[4], WHITE]
FAR = [ST[1], ST[2], ST[3]]
GLOW = [FF[1], FF[1], FF[2], FF[3]]
WIG = [INK, HAIR[0], HAIR[1], HAIR[2]]
PAW = [HAIR[0], HAIR[1], HAIR[1], HAIR[2]]


# ---------------------------------------------------------------- 두 모습이 함께 쓰는 것
def tail(a: Art, pts: Sequence[Pt], r: Sequence[float], start: float = 0.7) -> None:
    """끝이 푸른 불빛인 꼬리. 맨 끝이 가장 밝다"""
    m = a.limb(pts, r, FUR, sep=INK, full=True, tip=(GLOW, start), bias=0.1)
    (x, y), (x0, y0) = pts[-1], pts[-2]
    lick = 0.6 + 0.5 * np.abs(((a.xx - a.yy * 0.4) * 0.45) % 2 - 1)
    step(a, m & (np.hypot(a.xx - x, a.yy - y) < math.hypot(x - x0, y - y0) * lick), FF, 1)


def skirt(a: Art, top: tuple[float, float, float], bot: tuple[float, float, float], bulge: float, folds: float, ph: float) -> np.ndarray:
    """주름치마. (왼쪽 x, 오른쪽 x, y)로 허리와 밑단을 준다"""
    R = P["red"]
    m = np.zeros((a.h, a.w), bool)
    idx = np.zeros((a.h, a.w), int)
    y0, y1 = int(top[2]), int(bot[2])
    for y in range(y0, y1 + 1):
        t = (y - y0) / (y1 - y0)
        e = t**0.75
        xl = top[0] + (bot[0] - top[0]) * e - bulge * math.sin(math.pi * t)
        xr = top[1] + (bot[1] - top[1]) * e + bulge * math.sin(math.pi * t)
        for x in range(math.ceil(xl), math.floor(xr) + 1):
            u = (x - xl) / max(1, xr - xl)
            w = (u * folds + ph + 0.10 * math.sin(t * 3)) % 1.0
            v = 2 if w < 0.5 else 1
            if w > 0.8:
                v = 0
            if u > 0.72:
                v = max(0, v - 1)
            if u < 0.42 and w < 0.2 and t > 0.12:
                v = 3
            m[y, x] = True
            idx[y, x] = v
    a._put(m, a._tidy(m, idx), [R[0], R[1], R[2], R[3]])
    # 밑단 선(襈): 고구려 옷의 검은 테
    hem = m & ~np.roll(m, -3, axis=0)
    a._put(hem, (idx > 1).astype(int), [HAIR[0], HAIR[1]])
    return m


def step(a: Art, m: np.ndarray, ramp: Sequence[str], d: int) -> None:
    """영역 안의 명암을 ramp에서 d단계 옮긴다"""
    moved = a.cv.recolor({c: ramp[min(len(ramp) - 1, max(0, i + d))] for i, c in enumerate(ramp)})
    im = np.array(a.cv.im)
    im[m] = np.array(moved.im)[m]
    a.cv.im.paste(Image.fromarray(im, "RGBA"))


def pin(a: Art, x: float, y: float) -> None:
    """붉은 구슬이 달린 금비녀. (x, y)는 꽂힌 자리"""
    a.line([(x, y), (x + 9, y - 3)], BR[1])
    a.line([(x, y - 1), (x + 9, y - 4)], BR[3])
    a.ell(x + 10.5, y - 4, 2.2, 2.2, RED[1:], sep=INK, full=True)
    a.line([(x + 11, y - 1), (x + 11, y + 4)], BR[2])
    a.px([(x + 11, y + 5), (x + 11, y + 6)], RED[2])


# ---------------------------------------------------------------- 사람인 척하는 아씨
EYES = {
    "calm": (["WWWWWWWWKK", "WWWWKKKKKr", ".KKKyKyKr.", "KyyyKyyKr.", ".KyyKyKr..", "..rrrr...."], ["KK.", "KKK", "yKy", ".r."]),
    "glow": (["WWWWWWWWKK", "WWWWKKKKKr", ".KKKyyyKr.", "KyywwyyKr.", ".KyyyyKr..", "..rrrr...."], ["KK.", "KKK", "ywy", ".r."]),
    "glare": (["KWWWWWWWKK", "KKKWWKKKKr", ".KKKKyKKr.", "..KyyKyyKr", "...KyKyKr.", "....rrrr.."], ["KK.", ".KK", "yKy", ".yK"]),
    "shut": (["KK......r.", ".KKK...Krr", "...KKKKKr.", ".KKKKrrr..", "KK..rr...."], ["KK.", ".KK", "KK."]),
}
EYE_C = {"K": INK, "y": BR[3], "r": RED[2], "w": WHITE, "W": WHITE}


def mien(a: Art, x: float, y: float, eye: str = "calm", mouth: float = 0) -> None:
    """가늘고 긴 주둥이의 여우 얼굴. (x, y)는 머리통 가운데"""
    # 뺨 털
    a.poly([(x - 3, y + 4), (x + 8, y - 1), (x + 12, y + 7), (x + 7, y + 6), (x + 8, y + 12), (x + 3, y + 9), (x + 1, y + 13), (x - 3, y + 8)], FUR[1])
    a.poly([(x - 4, y + 3), (x + 6, y - 1), (x + 9, y + 5), (x + 5, y + 5), (x + 5, y + 10), (x + 1, y + 7), (x - 1, y + 11), (x - 4, y + 7)], FUR[2])
    # 아래턱
    a.limb([(x - 1, y + 5), (x - 7, y + 6.4 + mouth * 0.7), (x - 12, y + 6 + mouth)], [3, 1.8, 0.8], FUR[1:], bias=-0.1)
    if mouth:
        a.poly([(x - 2, y + 4), (x - 14, y + 5), (x - 11, y + 5 + mouth), (x - 5, y + 5 + mouth * 0.5)], RED[0])
        a.line([(x - 5, y + 5 + mouth * 0.3), (x - 9, y + 4 + mouth * 0.7)], RED[2])
    a.limb([(x + 1, y - 0.4), (x - 4, y + 0.6), (x - 9, y + 2.8), (x - 15, y + 3.6)], [8.6, 6.2, 2.9, 1.3], FUR, bias=0.24)
    a.stamp(x - 17, y + 2, [(0, 0), (1, 0), (-1, 1), (0, 1), (1, 1), (0, 2)], INK)
    a.line([(x - 15, y + 5), (x - 9, y + 6), (x - 5, y + 5), (x - 4, y + 4)], RED[1])
    if mouth > 2:
        a.stamp(x - 13, y + 6, [(0, 0), (0, 1), (4, 0), (4, 1)], WHITE)
    near, far = EYES[eye]
    a.grid(x - 7, y - 3, near, EYE_C)
    a.grid(x - 12, y - 1, far, EYE_C)
    # 이마의 곤지
    a.stamp(x - 8, y - 3, [(0, 0), (1, 0), (0, 1), (1, 1)], RED[2])


def wig(a: Art, x: float, y: float, slip: float = 0, back: float = 0) -> None:
    """가체와 그 사이로 선 귀. (x, y)는 머리통 가운데, slip만큼 뒤로 흘러내리고 귀는 back만큼 눕는다"""
    x0, y0 = x + slip, y + slip * 0.7
    a.ell(x0 + 8, y0 - 11, 11.6, 9, WIG, rot=24, sep=INK, full=True)
    t = np.linspace(-2.6, 0.2, 14)
    a.line([(x0 + 9 + 8 * math.cos(v), y0 - 9 + 6.4 * math.sin(v)) for v in t], WIG[0])
    # 귀는 머리에 난 것이라 가체가 흘러내려도 제자리다
    for ex, ey, c0, c1, c2 in ((x - 3, y - 9, FUR[1], FUR[0], RED[0]), (x + 6, y - 10, FUR[3], FUR[1], RED[1])):
        tx, ty, mx = ex + 1 + back, ey - 16 + back * 0.35, ex + back * 0.35
        a.poly([(ex - 5, ey), (mx - 3, ey - 7), (tx, ty), (mx + 4, ey - 7), (ex + 6, ey)], c0, sep=INK, full=True)
        a.poly([(ex + 2, ey), (tx, ty + 2), (tx, ty), (mx + 4, ey - 7), (ex + 6, ey)], c1)
        a.poly([(ex - 2, ey), (mx - 1, ey - 6), (tx, ty + 5), (mx + 2, ey - 5), (ex + 3, ey)], c2)
        a.px([(tx, ty), (tx, ty + 1), (tx, ty + 2)], HAIR[1])
    # 이마를 두르는 땋은 머리. 마디마다 빛이 맺힌다
    for dx, dy, rx, ry, rot in ((13, 3, 3, 4, 20), (14.5, -2, 4, 3.6, 80), (12.4, -7.6, 4.4, 3.8, 50), (7.2, -9.8, 4.6, 3.8, 20), (1.8, -10.2, 4.4, 3.6, -8), (-3.6, -8.4, 3.6, 3, -32)):
        a.ell(x0 + dx, y0 + dy, rx, ry, WIG, rot=rot, sep=INK, full=True, bias=0.08)


def claws(a: Art, x: float, y: float) -> None:
    """왼쪽으로 활짝 편 앞발"""
    for dy in (-4, 0, 4):
        a.limb([(x, y + dy * 0.3), (x - 5 + abs(dy) * 0.4, y + dy)], [1.5, 1], PAW[1:])
        a.px([(x - 7 + abs(dy) * 0.4, y + dy), (x - 8 + abs(dy) * 0.4, y + dy)], WHITE)


def lady(f: int) -> Art:
    a = Art(96, 96)
    b = 1 if f == 1 else 0
    lean = {3: -8, 4: 5}.get(f, 0)
    hx, hy = 50 + lean, 36 + b + {3: 4, 4: 2}.get(f, 0)
    s = {0: 0, 1: 1, 2: 4, 3: 5, 4: -3}[f]

    # 치마 뒤로 삐져나온 꼬리. 덮칠 때는 숨기지 못하고 더 튀어나온다
    if f == 3:
        tail(a, [(56, 70), (66, 56), (66, 40), (74, 27)], [3, 5, 5.6, 0.8])
        tail(a, [(58, 72), (73, 62), (79, 48), (88, 40)], [3, 5, 5.6, 0.8])
    tail(a, [(62, 74), (74, 72), (81, 62 - s), (78, 50 - s)], [3, 5, 5.4, 0.8])
    tail(a, [(62, 80), (77, 80), (87, 71 - s), (88, 59 - s)], [3, 5, 5.2, 0.8])
    tail(a, [(62, 85), (76, 86), (87, 83), (92, 74 - s)], [2, 3.4, 3.6, 0.8])
    # 댕기
    drift = {3: 10, 4: 4}.get(f, b)
    a.limb([(hx + 12, hy + 2), (hx + 15 + drift * 0.6, hy + 12 - drift * 0.4), (hx + 14 + drift, hy + 23 - drift)], [1.4, 2, 2.6], RED[:3])

    wx = 53 + lean * 0.4
    y = b + (1 if f == 3 else 0)
    if f == 3:
        # 뒤에 남긴 팔
        a.limb([(hx + 11, 54), (wx + 12, 60), (wx + 17, 58)], [4, 5, 4.4], IV[:3], sep=IV[0])
    hem = skirt(a, (wx - 7, wx + 8, 59 + y), (35 + lean * 0.3, 73 + b + lean * 0.2, 89), 3, 6, 0.1)
    # 밑단의 금박
    for gx in range(30, 80, 6):
        a.px([(gx + i, 83 + j) for i, j in ((0, 0), (-1, 1), (0, 1), (1, 1), (0, 2)) if hem[83 + j, gx + i]], BR[2])
    # 노리개
    nx = wx + 3
    a.line([(nx, 61 + y), (nx, 65 + y)], BR[2])
    a.ell(nx, 67 + y, 2.2, 2.2, TE[1:], sep=RED[0], full=True)
    a.limb([(nx, 70 + y), (nx - 0.5 + b * 0.5, 78 + y)], [1, 1.7], TE[:3], sep=RED[0], full=True)
    a.px([(nx - 1, 70 + y), (nx, 70 + y), (nx + 1, 70 + y)], BR[3])
    if f == 2:
        # 불을 받쳐 든 먼 팔
        a.limb([(47, 54), (37, 58), (29, 52)], [4, 4.4, 4.4], IV[:3], sep=IV[0])
        a.line([(25, 50), (32, 48)], RED[1])
        a.limb([(28, 48), (26, 44)], [2.4, 2.2], PAW)
        a.stamp(23, 41, [(0, 0), (3, -1), (6, 0)], WHITE)
    body = [(hx - 1, 48 + y), (hx + 9, 47 + y), (hx + 14, 52 + y), (wx + 9, 61 + y), (wx - 8, 61 + y), (hx - 5, 54 + y)]
    torso = a.poly(body, IV[2])
    a.poly([body[0], (hx + 6, 48 + y), (wx + 1, 61 + y), *body[4:]], IV[3])
    # 목과 깃
    a.limb([(hx + 2, hy + 6), (hx + 3, hy + 13)], [4, 4], FUR[:3])
    a.line([(hx - 1, hy + 11), (hx + 2, hy + 17)], RED[1], torso)
    for d, c in ((0, RED[0]), (1, RED[1]), (2, RED[2]), (3, WHITE)):
        a.line([(hx + 8 - d, hy + 10), (hx + 4 - d, hy + 18), (wx - 4 - d, 61 + y)], c)

    mien(a, hx, hy, {2: "glow", 3: "glare", 4: "shut"}.get(f, "calm"), {3: 5, 4: 2}.get(f, 0))
    slip = 6 if f == 4 else 0
    wig(a, hx, hy, slip, {3: 4, 4: 3}.get(f, 0))
    pin(a, hx + 11 + slip, hy - 8 + slip * 0.7)

    if f in (0, 1, 2):
        # 소매 속에 모은 두 손
        a.limb([(hx + 10, 53 + y), (hx + 10, 60 + y), (hx, 62 + y)], [4, 5, 4.6], IV, sep=IV[0], full=True, bias=0.3)
        a.poly([(hx - 9, 58 + y), (hx - 1, 57 + y), (hx + 1, 75 + y), (hx - 6, 73 + y)], IV[3], sep=IV[0], full=True)
        a.line([(hx - 2, 60 + y), (hx - 1, 74 + y)], IV[2])
        a.line([(hx - 4, 62 + y), (hx - 3, 73 + y)], IV[2])
        a.line([(hx - 9, 58 + y), (hx - 6, 73 + y)], RED[2])
        a.line([(hx - 8, 58 + y), (hx - 5, 73 + y)], RED[1])
        a.limb([(hx - 10, 61 + y), (hx - 12, 62 + y)], [2.2, 1.7], PAW)
    elif f == 3:
        a.limb([(hx + 9, 55), (hx - 2, 60), (hx - 13, 57)], [4.4, 5, 4.6], IV, sep=IV[0], full=True, bias=0.3)
        a.poly([(hx - 17, 54), (hx - 9, 54), (hx - 2, 73), (hx - 11, 70)], IV[3], sep=IV[0], full=True)
        a.line([(hx - 8, 60), (hx - 5, 71)], IV[2])
        a.line([(hx - 17, 54), (hx - 11, 70)], RED[2])
        a.limb([(hx - 17, 57), (hx - 23, 56)], [2.4, 2.6], PAW)
        claws(a, hx - 24, 56)
    else:
        # 벗겨지려는 가체를 붙든다
        a.limb([(hx + 9, 56), (hx + 18, 56), (hx + 21, 48)], [4.4, 5, 4.6], IV, sep=IV[0], full=True, bias=0.3)
        a.line([(hx + 17, 45), (hx + 25, 44)], RED[2])
        a.limb([(hx + 20, 42), (hx + 17, 36)], [2.4, 2.4], PAW, sep=INK, full=True)
    a.outline()
    if f == 2:
        fire_ball(a, 26, 39, 19)
        fire_ball(a, 11, 60, 10)
        fire_ball(a, 84, 33, 9)
    return a


# ---------------------------------------------------------------- 아홉 꼬리의 본모습
GLARE = ["..........KK", ".......KKKKr", "....KKKyyKrr", "..KKyKyyyKr.", "KKyyyKyyKrr.", ".rKyyKKKr...", "..rrrrr....."]
WINCE = ["KK........r.", ".KKK....KKrr", "...KKKKKKrr.", "..KKKKrrrr..", "KKK..rr....."]

# 뿌리에서 잰 꼬리 끝의 자리. 뒤에 긴 다섯, 앞에 짧은 넷을 엇갈려 아홉이 다 보이게 한다
LONG = [(-31, -49), (28, -4), (-13, -58), (26, -40), (8, -59)]
SHORT = [(-19, -38), (24, -20), (-4, -45), (13, -40)]


def fan(a: Art, x: float, y: float, turn: float) -> None:
    """등 뒤로 펼친 아홉 꼬리. turn은 전체가 도는 각도"""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for tips, r in ((LONG, [1.8, 3.2, 5.8, 4.6, 0.6]), (SHORT, [1.8, 3, 5, 4, 0.6])):
        for ux, uy in tips:
            dx, dy = min(ux * c - uy * s, 90 - x), max(ux * s + uy * c, 3 - y)
            # 왼쪽 꼬리는 왼쪽으로, 오른쪽 꼬리는 위로 끝이 말린다
            pts = [(x + dx * t - dy * k, y + dy * t + dx * k) for t, k in ((0, 0), (0.34, 0.07), (0.68, 0.07), (0.88, 0), (1, -0.1))]
            tail(a, pts, r, 0.64)
    # 뿌리 쪽은 몸의 그늘에 든다. 경계는 털처럼 들쭉날쭉하게
    ray = np.arctan2(a.yy - y, a.xx - x) * 9
    step(a, np.hypot(a.xx - x, a.yy - y) < 22 + 5 * np.abs(ray % 2 - 1), FUR, -1)


def maw(a: Art, x: float, y: float, mouth: float, hurt: bool = False) -> None:
    """이를 드러낸 여우 머리. (x, y)는 머리통 가운데"""
    # 먼 귀
    a.poly([(x - 5, y - 4), (x - 5, y - 13), (x - 2, y - 22), (x + 3, y - 13), (x + 4, y - 4)], FUR[1], sep=INK, full=True)
    a.poly([(x - 3, y - 5), (x - 3, y - 13), (x - 2, y - 17), (x, y - 5)], RED[0])
    a.line([(x - 2, y - 22), (x - 2, y - 20)], HAIR[1])
    # 뒤로 날리는 볼 털
    a.poly([(x + 1, y - 6), (x + 19, y - 4), (x + 13, y + 1), (x + 20, y + 7), (x + 12, y + 7), (x + 15, y + 15), (x + 6, y + 11), (x + 4, y + 18), (x - 3, y + 8)], FUR[1], sep=ST[1], full=True)
    a.poly([(x + 1, y - 5), (x + 15, y - 4), (x + 9, y + 1), (x + 15, y + 6), (x + 8, y + 6), (x + 10, y + 12), (x + 3, y + 9), (x + 1, y + 14), (x - 4, y + 7)], WHITE)
    # 아래턱과 입 속
    a.limb([(x + 1, y + 6), (x - 8, y + 6 + mouth * 0.75), (x - 14, y + 5.5 + mouth)], [3, 2, 1.1], FUR[:3], sep=INK)
    a.poly([(x + 1, y + 4), (x - 17, y + 4), (x - 13, y + 5 + mouth), (x - 6, y + 4 + mouth * 0.75)], RED[0])
    a.limb([(x - 2, y + 5 + mouth * 0.3), (x - 11, y + 4 + mouth * 0.75)], [1, 0.9], RED[1:3])
    a.limb([(x + 2, y - 1), (x - 5, y - 0.4), (x - 12, y + 2), (x - 19, y + 2.8)], [9, 6.6, 3.2, 1.7], FUR, bias=0.24)
    a.stamp(x - 22, y + 1, [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (1, 2)], INK)
    a.px([(x - 21, y + 1)], ST[2])
    a.line([(x - 19, y + 5), (x - 10, y + 5), (x - 1, y + 6), (x + 2, y + 4)], INK)
    for tx, n in ((x - 17, 4), (x - 11, 2), (x - 6, 2)):
        a.poly([(tx, y + 5), (tx + 1, y + 5), (tx, y + 5 + n)], WHITE)
    if mouth > 4:
        a.px([(x - 14, y + 3 + mouth), (x - 14, y + 4 + mouth), (x - 9, y + 3 + mouth * 0.8)], WHITE)
    # 가까운 귀
    a.poly([(x + 1, y - 5), (x + 3, y - 16), (x + 9, y - 25), (x + 11, y - 14), (x + 10, y - 3)], WHITE, sep=INK, full=True)
    a.poly([(x + 8, y - 5), (x + 9, y - 25), (x + 11, y - 14), (x + 10, y - 3)], FUR[1])
    a.poly([(x + 3, y - 6), (x + 5, y - 15), (x + 8, y - 20), (x + 8, y - 6)], RED[1])
    a.line([(x + 9, y - 25), (x + 9, y - 22)], HAIR[1])
    a.px([(x + 8, y - 23), (x + 8, y - 22)], HAIR[1])
    # 귀 뿌리를 덮는 이마 털
    a.poly([(x - 3, y - 7), (x + 3, y - 11), (x + 5, y - 7), (x + 9, y - 9), (x + 11, y - 2), (x + 2, y - 2)], WHITE)
    # 이마와 볼의 붉은 무늬
    a.stamp(x - 7, y - 6, [(0, 0), (1, 0), (-1, 1), (0, 1), (-1, 2)], RED[2])
    a.line([(x + 5, y + 1), (x + 11, y - 1)], RED[2])
    a.line([(x + 4, y + 3), (x + 10, y + 4)], RED[2])
    a.grid(x - 9, y - 4, WINCE if hurt else GLARE, EYE_C)


def beast(f: int) -> Art:
    a = Art(96, 96)
    b = 1 if f == 1 else 0
    fan(a, *{0: (62, 62, 0), 1: (62, 63, -2), 2: (63, 61, 4), 3: (63, 58, 7), 4: (67, 63, 3)}[f])

    def leg(p: Sequence[Pt], r: Sequence[float], far: bool = False, sep: str | None = ST[2]) -> None:
        a.limb(p, r, FAR if far else FUR, sep=INK if far else sep, full=far, tip=(PAW, 0.66), bias=0 if far else 0.2)

    def paw(x: float, y: float, far: bool = False) -> None:
        a.limb([(x + 1, y), (x - 4, y + 0.4)], [2.4, 2], PAW, sep=INK if far else None)
        a.px([(x - 6, y + 2), (x - 3, y + 2), (x, y + 2)], ST[4])

    def mane(pts: Sequence[tuple[float, float, float, float]], c: str, shade: str) -> None:
        """(뿌리 x, y, 끝 방향 dx, dy) 가슴 털 뭉치"""
        for x, y, dx, dy in pts:
            a.poly([(x - 3, y - 2), (x + 3, y - 2), (x + dx, y + dy)], shade)
            a.poly([(x - 3, y - 2), (x + 1, y - 2), (x + dx, y + dy)], c)

    if f in (0, 1, 2):
        up = -4 if f == 2 else b
        leg([(61, 66), (69, 76), (63, 87)], [6, 3, 2.2], True)
        paw(61, 87, True)
        leg([(44, 68), (47, 78), (45, 87)], [5, 3, 2.2], True)
        paw(44, 87, True)
        a.limb([(33, 54 + up), (42, 59 + up * 0.6), (54, 61 + b), (66, 64)], [8.2, 10.6, 7, 8], FUR, sep=INK, full=True, bias=0.2)
        leg([(66, 66), (73, 77), (69, 87)], [7.6, 3.2, 2.2], sep=None)
        paw(68, 87)
        leg([(38, 65 + up * 0.5), (35, 77), (34, 87)], [7, 3.6, 2.4])
        paw(33, 87)
        mane([(46, 62 + up, 3, 10), (41, 66 + up, 1, 10)], FUR[2], FUR[1])
        mane([(26, 58 + up, -2, 10), (31, 63 + up, -2, 11), (36, 65 + up, -1, 11)], WHITE, FUR[2])
        mane([(41, 57 + up, 2, 9), (30, 56 + up, -1, 9), (35, 58 + up, 0, 10)], WHITE, FUR[2])
        hx, hy = 30, 43 if f == 2 else 47 + b
        maw(a, hx, hy, {0: 3, 1: 3, 2: 9}[f])
    elif f == 3:
        leg([(65, 62), (76, 74), (85, 86)], [6, 3.2, 2.2], True)
        paw(86, 87, True)
        leg([(42, 60), (30, 68), (17, 71)], [5, 3.4, 2.4], True)
        paw(16, 71, True)
        a.limb([(31, 53), (41, 57), (53, 59), (65, 61)], [8.2, 10.6, 7, 8], FUR, sep=INK, full=True, bias=0.2)
        leg([(66, 63), (71, 77), (77, 87)], [7.6, 3.4, 2.2], sep=None)
        paw(78, 87)
        mane([(46, 62, 5, 9), (41, 65, 3, 10)], FUR[2], FUR[1])
        mane([(27, 58, 1, 9), (33, 62, 1, 10)], WHITE, FUR[2])
        leg([(40, 63), (32, 76), (19, 85)], [6.4, 4, 2.6], sep=INK)
        paw(18, 86)
        mane([(41, 55, 4, 9), (35, 57, 2, 9)], WHITE, FUR[2])
        hx, hy = 27, 44
        maw(a, hx, hy, 11)
    else:
        leg([(66, 66), (75, 76), (70, 87)], [6, 3, 2.2], True)
        paw(69, 87, True)
        leg([(48, 62), (38, 71), (30, 70)], [5, 3, 2.2], True)
        paw(29, 71, True)
        a.limb([(43, 52), (49, 58), (59, 62), (69, 66)], [8.2, 10.6, 7, 8], FUR, sep=INK, full=True, bias=0.2)
        leg([(70, 68), (77, 78), (74, 87)], [7.6, 3.2, 2.2], sep=None)
        paw(73, 87)
        leg([(47, 65), (44, 77), (42, 87)], [7, 3.6, 2.4])
        paw(41, 87)
        mane([(54, 62, 3, 9), (49, 66, 1, 9)], FUR[2], FUR[1])
        mane([(37, 58, -3, 9), (41, 63, -2, 10), (45, 65, -1, 10)], WHITE, FUR[2])
        mane([(49, 57, 2, 9), (42, 57, 0, 10)], WHITE, FUR[2])
        hx, hy = 40, 43
        maw(a, hx, hy, 7, True)
    # 본모습이 되어도 비녀는 남는다
    pin(a, hx + 9, hy - 3)
    a.outline()
    if f == 2:
        fire_ball(a, 9, 34, 20)
        fire_ball(a, 24, 14, 10)
        fire_ball(a, 5, 60, 9)
    return a


# ---------------------------------------------------------------- 대화창 얼굴
LOOK = {
    "human": (
        ["..............KK", "..........KKKKKr", "......KKKKKKKKRr", "...KKKKKKKKKKRr.", ".KKKwwyKKyyKRr..", "KKyywyyKKyyKRr..", ".KKyyyyKKyKRr...", "...KYYYYYKRr....", "....rrrrrrr....."],
        ["KK......", "KKKK....", ".KKKKKK.", ".KwyKKyK", ".KyyKKyK", "..KyKKK.", "...YYY..", "...rrr.."],
    ),
    "beast": (
        ["..............KKK", "..........KKKKKRr", "......KKKKKyyKRRr", "KKKKKKKyyKKyyKRr.", ".KKKKyyyyKKyyKRr.", "..KKywwyyKKyKRr..", "...KKyyyyKKKRr...", "....RKYYYKKRr....", ".....rrrrrrr....."],
        ["KK......", "KRKK....", ".KyyKK.K", ".KyKyKKK", "..KKwyK.", "...KKKr.", "....rr.."],
    ),
    "soft": (
        ["....KKKKKK....", "..KKKKKKKKKK..", ".KKKwwyyyyKKKr", "KKywwKKKyyyKKr", ".KyyKKKKKyyKr.", ".KyyKKKKKyyK..", "..KyyKKKwyK...", "..KYyyyywYK...", "...rYYYYYr...."],
        ["..KKKK..", ".KKKKKK.", "KKwwyyKK", "KwwKKKyK", ".KyKKKyK", ".KyKKwyK", "..KyywK.", "...YYY.."],
    ),
}
LOOK_C = {"K": INK, "y": BR[3], "Y": BR[2], "R": RED[1], "r": RED[2], "w": WHITE}


def brush(b: Bust, pts: Sequence[Pt], r: Sequence[float], reach: float) -> None:
    """얼굴 뒤로 보이는 꼬리. 끝에서 reach만큼 푸르게 탄다"""
    t = b.strand(pts, r)
    b.form(t, FUR, 7, 0.16, INK)
    (x, y), wave = pts[-1], 3 * np.abs((XX - YY * 0.5) * 0.3 % 2 - 1)
    far = np.hypot(XX - x, YY - y) + wave
    hues(b, t & (far < reach), FUR, GLOW)
    b.step(t & (far < reach * 0.55), FF, 1)


def ear(b: Bust, outer: Sequence[Sequence[float]], inner: Sequence[Sequence[float]], near: bool) -> None:
    m = b.form(area(*outer), FUR[1:] if near else FUR[:3], 6, 0.12, INK)
    b.form(area(*inner), RED[:3] if near else RED[:2], 5, -0.1, clip=m)
    tx, ty = outer[2][:2]
    b.fill(np.hypot(XX - tx, YY - ty) < 4.6 + (XX % 2), HAIR[1], m)


def braid(b: Bust, beads: Sequence[tuple[float, float, float, float, float]]) -> None:
    for x, y, rx, ry, rot in beads:
        m = b.form(oval(x, y, rx, ry, rot), WIG, 5, 0.02, INK)
        # 머릿결
        b.line([(x - rx * 0.5, y - ry * 0.1), (x, y - ry * 0.5), (x + rx * 0.5, y - ry * 0.4)], HAIR[3], m)


def visage(mood: str) -> Bust:
    b = Bust()
    wild, soft = mood == "beast", mood == "soft"
    if wild:
        for tx, ty, w in ((68, 64, 4.6), (33, 3, 5), (69, 49, 5.6), (60, 3, 5.6), (69, 33, 6), (69, 17, 6)):
            dx, dy = tx - 42, ty - 62
            brush(b, [(42, 62), (42 + dx * 0.6 - dy * 0.1, 62 + dy * 0.6 + dx * 0.1), (tx, ty)], [3, w, w, w * 0.7, 0.6], 17)
    else:
        brush(b, [(54, 74), (63, 62), (64, 48), (59, 36)], [6, 6.4, 5.4, 0.6], 17)
        brush(b, [(52, 75), (62, 72), (67, 64), (68.4, 54)], [4, 4.4, 3, 0.6], 13)
        # 가체의 뒤 덩어리
        b.form(area((26, 20), (30, 8), (44, 3), (57, 7), (63, 18), (62, 30), (57, 42), (46, 44)), WIG, 14, -0.16, INK)
        for p in ([(38, 6), (52, 9), (59, 22), (58, 36)], [(42, 5), (56, 10), (61, 24)], [(34, 8), (47, 11), (54, 24)]):
            b.line(p, HAIR[1], b.on)

    # 귀
    if soft:  # 마음을 놓아 옆으로 늘어진 귀
        ear(b, [(18, 27, 1), (9, 26), (2, 19, 1), (12, 14), (24, 15, 1)], [(17, 23, 1), (10, 22), (6, 19, 1), (13, 17), (20, 18, 1)], False)
        ear(b, [(42, 17, 1), (54, 7), (69, 11, 1), (62, 20), (50, 25, 1)], [(46, 18, 1), (55, 11), (65, 12.4, 1), (58, 17.4), (50, 22, 1)], True)
    else:
        ear(b, [(15, 26, 1), (14, 13), (19, 1, 1), (26, 10), (29, 22, 1)], [(18, 24, 1), (17.4, 14), (19.6, 7, 1), (24, 14), (25, 23, 1)], False)
        ear(b, [(35, 23, 1), (38, 11), (47, 0.6, 1), (52, 13), (51, 28, 1)], [(39.6, 23, 1), (42, 13), (46.4, 6, 1), (48.6, 15), (48, 26, 1)], True)

    # 목과 옷
    if wild:
        neck = area((14, 74, 1), (20, 58), (30, 46), (46, 44), (54, 54), (60, 74, 1))
        b.form(neck, FUR, 14, 0.1, INK)
        tufts(b, [(50, 56, 9, 13, 4.6), (22, 60, -7, 13, 4.4), (45, 60, 5, 15, 5), (28, 62, -4, 15, 5), (41, 60, 2, 18, 5.4), (35, 62, -1, 17, 5)], FUR[1:], FUR[0], 0.2)
    else:
        b.form(area((6, 74, 1), (9, 66), (19, 61), (29, 58), (42, 57), (54, 62), (60, 68), (62, 74, 1)), IV[1:], 9, 0.1, IV[0])
        neck = area((27, 46, 1), (45, 44, 1), (45, 58), (36, 70, 1), (27, 60))
        b.form(neck, FUR[:3], 9, 0, INK)
        for p in ([(14, 66), (17, 72)], [(52, 64), (50, 72)]):
            b.line(p, IV[1])
        for off, c in ((0, RED[0]), (1, RED[1]), (2, RED[2]), (3, RED[2]), (4, RED[1]), (5, WHITE), (6, IV[3])):
            b.line([(47 - off, 58), (43 - off, 64), (34 - off, 73)], c)
        left = ~area((48, 50, 1), (39, 63), (28, 74, 1), (70, 74, 1), (70, 50, 1))
        for off, c in ((0, RED[0]), (1, RED[1]), (2, RED[2]), (3, RED[1]), (4, WHITE)):
            b.line([(22 + off, 58), (26 + off, 65), (31 + off, 71)], c, left)

    # 볼 털
    if wild:
        ruff = area((44, 24, 1), (52, 29), (61, 31, 1), (56, 38), (62, 46, 1), (54, 48), (56, 59, 1), (47, 55), (43, 65, 1), (36, 57), (30, 48, 1))
    else:
        ruff = area((50, 34, 1), (55, 44), (55, 52, 1), (49, 50), (47, 58, 1), (41, 53), (37, 58, 1), (33, 52), (30, 46, 1))
    b.form(ruff, FUR[1:], 7, 0.24, INK if wild else ST[1], soft=2)
    for p in ([(48, 41), (54, 43)], [(45, 47), (50, 50)]):
        b.line(p, FUR[1], ruff)
    # 벌린 입과 아래턱
    if wild:
        b.form(area((38, 52, 1), (29, 61), (19, 64), (13, 62, 1), (15, 67), (27, 68), (38, 62), (43, 53, 1)), FUR[1:], 5, 0, INK)
        gape = b.fill(area((39, 47, 1), (24, 52), (10, 51, 1), (12, 62.4), (20, 64.4), (30, 61), (38, 54)), RED[0])
        b.form(area((34, 54), (24, 57), (16, 60), (21, 63.4), (30, 60)), [RED[1], ROSE[1], ROSE[2]], 4, 0, clip=gape)

    # 머리: 볼은 넓고 주둥이는 가늘다
    head = b.form(area((13, 34), (16, 24), (26, 17), (39, 18), (49, 26), (52.6, 37), (48, 45.6), (38, 49.6), (28, 52), (18, 55), (10, 54.4), (5.4, 51), (6.4, 48), (11, 44), (13.6, 40)), FUR, 11, 0.26, INK)
    b.step(area((8, 53, 1), (18, 51.6), (28, 48.6), (36, 43, 1), (42, 49), (28, 55), (12, 57, 1)), FUR, -1, head)
    # 콧등
    b.line([(25, 40), (20, 43), (14, 46)], FUR[2], head)
    # 코
    nose = b.fill(area((3.6, 48), (6.4, 46), (10.6, 46.6), (9.6, 50), (6, 51.4)), INK)
    b.px(ST[2], (6, 47), (7, 47))
    b.px(HAIR[2], (8, 47), (6, 48))
    b.line([(7, 51), (9, 53)], ST[1], head & ~nose)
    if wild:
        b.line([(10, 52), (19, 53), (29, 52), (37, 48), (40, 44)], INK)
        for x, y, h, w in ((12, 53, 8, 3.4), (18, 53, 4, 2), (22, 53, 4, 2), (27, 52, 6, 3), (32, 50, 3, 2)):
            b.fill(area((x, y, 1), (x + w, y, 1), (x + 0.8, y + h, 1)), WHITE)
        for x, y, h in ((16, 64, 6), (21, 64, 3), (26, 63, 4)):
            b.fill(area((x - 1, y, 1), (x + 1.6, y, 1), (x, y - h, 1)), WHITE)
        for p in ([(16, 41), (20, 39)], [(18, 43), (22, 41)]):
            b.line(p, FUR[0], head)
    else:
        lip = [(9, 52), (15, 52), (23, 50), (29, 48), (32, 45), (32, 43)] if soft else [(9, 52), (16, 52), (25, 50), (32, 46), (35, 42)]
        b.line([(x, y + 1) for x, y in lip[:3]], RED[2], head)
        b.line(lip, RED[1], head)
        for x, y in ((14, 49), (17, 50), (19, 48)):
            b.px(ST[2], (x, y))

    # 눈
    near, far = LOOK[mood]
    b.grid(27, 29, near, LOOK_C)
    b.grid(12, 32, far, LOOK_C)
    # 이마의 곤지. 본모습은 불꽃 무늬
    if not wild:
        b.fill(oval(22.5, 27.5, 1.7, 1.7), RED[2], head)
        b.px(RED[3], (22, 27))
    else:
        b.fill(area((24, 18, 1), (26.4, 23), (23, 30, 1), (20.6, 25)), RED[2], head)
        b.fill(area((28.6, 20, 1), (28, 24), (25, 28, 1), (26.6, 23)), RED[2], head)
        # 곤두선 정수리 털과 찌푸린 눈살
        tufts(b, [(45, 24, 4, -7, 2.6), (39, 21, 2, -8, 2.8), (33, 20, -1, -8, 2.8), (28, 20, -3, -6, 2.4)], FUR[2:], None, 0.3)
        b.line([(28, 30), (34, 28), (40, 25)], FUR[0], head)
        for p in ([(43, 38), (49, 36), (55, 37)], [(42, 42), (48, 42), (54, 45)], [(39, 46), (45, 47), (49, 51)]):
            b.fill(b.strand(p, [0.6, 1.4, 0.4]), RED[2])
        return b
    if soft:
        # 연지와 풀린 눈썹
        b.fill(oval(41, 42.6, 3.4, 2.4), ROSE[2], head)
        b.fill(oval(13.6, 42, 1.4, 1.6), ROSE[2], head)
        b.line([(29, 27), (33, 25), (38, 25)], ST[2], head)

    # 이마를 두르는 땋은 머리와 비녀
    braid(b, [(57, 42, 4, 5.4, 10), (58, 34, 5, 5.6, -5), (55, 26.6, 6, 5, 50), (47.6, 21, 6.4, 5, 28), (38.6, 18, 6.2, 4.6, 8), (29.6, 17.6, 5.6, 4.2, -10), (21.6, 19.6, 4.6, 3.6, -30)])
    for off, c in ((0, BR[1]), (-1, BR[3]), (-2, BR[2])):
        b.line([(51, 28 + off), (66, 24 + off)], c)
    b.form(oval(66, 22.6, 3.4, 3.4), RED[1:], 3, 0.1, INK)
    b.line([(66, 27), (66, 32)], BR[2])
    b.form(oval(66, 34.4, 1.8, 2.4), RED[1:], 2, 0.1, INK)
    return b


def main() -> None:
    folder = Path(sys.argv[sys.argv.index("--preview") + 1]) if "--preview" in sys.argv else None
    battle = sheet([[fn(f).cv for f in range(5)] for fn in (lady, beast)], 96, 96)
    if bad := off_palette(battle):
        raise SystemExit(f"gumiho: 공용 색에 없는 색 {bad}")
    if not np.isin(np.array(battle)[:, :, 3], (0, 255)).all():
        raise SystemExit("gumiho: 반투명 픽셀이 있다")
    save(battle, "gumiho.png")
    if folder:
        preview(battle, folder / "gumiho_4.png", 4)
    put("gumiho", [(m, lambda m=m: visage(m)) for m in ("human", "beast", "soft")])


if __name__ == "__main__":
    main()
