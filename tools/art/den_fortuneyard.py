"""복점 마당. 돼지 저금통, 복주머니, 점괘통, 복조리와 왕 점 보는 돼지.

실행: python3 tools/art/den_fortuneyard.py [--preview 폴더]
결과: public/assets/mobs_fortuneyard.png(48x48, 5칸 x 7줄), boss_lotpig.png(176x144, 7칸 x 2줄).
몹의 줄: 배고픈 저금통, 배부른 저금통, 엽전 주머니, 떡 주머니, 꽝 주머니, 점괘통, 복조리. 왼쪽을 본다.
왕의 줄: 앉아서 점을 본다, 배가 불러 누웠다. charm()은 기운의 아이콘 24x24를 돌려준다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug
from den_yarnyard import blob, cord, drop, flat, inspect, look, over, part, slab, star, streak
from mob_kit import WHITE, Pt, Ramp
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet
from tiger_clocktiger import Rig

P = PAL
IV, BRASS, RED, BLUE, ROSE, SKIN = P["ivory"], P["brass"], P["red"], P["blue"], P["rose"], P["skin"]
FOX, HEAL, PUR, TEAL, HAIR, LEAF = P["fox"], P["heal"], P["purple"], P["teal"], P["hair"], P["leaf"]
PAPER, DIRT, LACQ, FF, FIRE = P["paper"], P["dirt"], P["lacquer"], P["foxfire"], P["fire"]
GLOW = P["glow"][0]

FW = FH = 48
FOOT = 45

GOLD = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
RICE = [IV[1], IV[2], IV[3], WHITE]

LG = {
    "k": INK, "w": WHITE, "i": IV[2], "I": IV[3], "y": BRASS[3], "Y": BRASS[2], "o": BRASS[1], "O": BRASS[0], "p": ROSE[2], "P": ROSE[1],
    "r": RED[2], "R": RED[3], "d": RED[0], "D": RED[1], "t": ROSE[1], "b": BLUE[4], "B": BLUE[3], "g": GLOW, "s": SKIN[3], "e": HEAL[2],
    "l": FOX[3],
}


def local(a: Rig) -> tuple[np.ndarray, np.ndarray]:
    """지금 자세에서 본 좌표. 무늬가 몸과 함께 기운다"""
    x0, y0 = a.at(0, 0)
    dx, dy = a.xx - x0, a.yy - y0
    c, s = math.cos(a.ang), math.sin(a.ang)
    return dx * c + dy * s, -dx * s + dy * c


def yeopjeon(a: Rig, x: float, y: float, r: float, w: float = 1, hole: str = INK) -> None:
    """엽전. w는 옆으로 누운 만큼 줄어든 폭"""
    m = blob(a, x, y, r * w, r, GOLD if r >= 5 else GOLD[:3], bias=0.06)
    if r < 5:
        # 작은 것은 납작한 판에 테만 둘러야 달걀로 보이지 않는다
        a.ell(x, y, r * w - 1.1, r - 1.1, [BRASS[2]], clip=m)
    if r >= 5:
        a.ell(x, y, r * w - 1.6, r - 1.6, [BRASS[1]], clip=m)
        a.ell(x, y, r * w - 2.5, r - 2.5, GOLD[1:], bias=0.1, clip=m)
        # 구멍을 뺀 네 곳의 돋을새김
        for i, j in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            a.stamp(x + i * (r - 3), y + j * (r - 3), [(0, 0)], BRASS[1])
        a.stamp(x, y, [(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)], hole)
    else:
        a.stamp(x, y, [(0, -1), (0, 0)] if w < 0.7 else [(0, 0), (1, 0), (0, 1), (1, 1)], hole)


# ================================================================ 돼지 저금통
CLAY = [RED[1], RED[2], RED[3], FOX[3]]
CLAY_FAR = [RED[0], LACQ[2], RED[1]]
BANK = {
    # 엽전이 어디 없나 곁눈질한다. 감은 눈은 밝은 눈두덩 위에 그어야 붉은 옹기에서 보인다
    "greedy": ["kkkk..kkkk", "kkww..kkww", "kkww..kkww", ".ww....ww."],
    "droop": [".lll..lll.", "llll..llll", "kkkk..kkkk", "kkww..kkww"],
    "suck": ["kk......kk", ".kkk..kkk.", "kkww..kkww", "kkww..kkww", ".ww....ww."],
    "mad": ["kk......kk", "kkkk..kkkk", "wkkw..wkkw", ".ww....ww."],
    "ouchy": ["kkll..llkk", "llkk..kkll", "kkll..llkk"],
    "smug": [".lll..lll.", ".kk....kk.", "kllk..kllk", "llll..llll"],
    "bliss": [".lll..lll.", "llll..llll", "kllk..kllk", ".kk....kk."],
}


def clay_leg(a: Rig, x: float, y: float, far: bool = False, lean: float = 0, r: float = 3) -> None:
    """짧은 옹기 다리. 끝이 반듯하다"""
    c = CLAY_FAR if far else CLAY
    a.board([(x - r, y - 6), (x + r, y - 6), (x + r + lean, y), (x + r - 1 + lean, y + 1.4), (x - r + 1 + lean, y + 1.4), (x - r + lean, y)], c, 3, 0)


def clay_ear(a: Rig, x: float, y: float, far: bool = False, flop: float = 0) -> None:
    # 먼 귀가 좁고 어두우면 뿔로 보인다
    pts = [(x - 3.4, y + 2), (x - 3.4 + flop, y - 3.8), (x + 4, y - 0.4)] if far else [(x - 3, y + 2.4), (x - 2.4 + flop, y - 5.6), (x + 4, y + 1.4)]
    a.board(pts, CLAY[:3] if far else CLAY, 3, 0.1)
    if not far:
        a.px([(x - 1, y), (x - 1 + flop * 0.4, y - 1), (x, y)], RED[0])


def slot(a: Rig, x: float, y: float, w: float, coins: int = 0, jut: float = 0) -> None:
    """등에 낸 길쭉한 구멍. 턱을 높이면 항아리 아가리로 보이므로 등의 굽이에 그대로 판다"""
    a.limb([(x - w, y + 1.6), (x + w, y + 1.6)], [1.6, 1.6], [CLAY[3]])
    a.limb([(x - w + 0.6, y + 1), (x + w - 0.6, y + 1)], [1, 1], [INK])
    if not coins:
        return
    up = Rig(a.w, a.h)
    up.stack, up.ang = a.stack, a.ang
    # 구멍이 셋 다 보여야 엽전이다. 가운데 것은 뒤에 높이 세운다
    for dx, dy in ((0, -5.4), (-4.4, 0), (4.4, 0))[3 - coins:]:
        yeopjeon(up, x + dx, y - 1.8 - jut + dy, 4)
    # 엽전은 구멍 앞턱 뒤에서 솟는다
    _, ly = local(a)
    px = np.array(up.cv.im)
    px[ly > y + 0.6] = 0
    a.cv.paste(Image.fromarray(px, "RGBA"), 0, 0)


def piglet(a: Rig, k: float, eye: str, mouth: str, coins: int = 0, jut: float = 0, flop: float = 0, tail: float = 0, legs: Sequence[float] = (0, 0, 0, 0), sag: float = 0) -> np.ndarray:
    """저금통. 발바닥 가운데가 (0, 0). k는 배의 크기로 배고프면 1, 부르면 1.2"""
    full = k > 1.05
    rx, ry = 13.4 * k, (9.4 + (2 if full else 0)) * k
    cy = -5 - ry * 0.86 + sag
    # 말린 꼬리
    part(a, [(rx - 1, cy + 0.6), (rx + 3.8, cy + 0.6), (rx + 4.6, cy - 4 - tail), (rx + 1, cy - 4.6 - tail)], [0.9, 0.8, 0.8, 0.7], CLAY[1:])
    clay_leg(a, -5 * k, -1.6, True, legs[0])
    clay_leg(a, 9.4 * k, -1.6, True, legs[1])
    body = blob(a, 1, cy, rx, ry, CLAY, bias=0.02)
    # 물레에서 돌린 손자국. 몸통이 둥근 그릇임을 알린다
    lx, ly = local(a)
    u = np.clip((lx - 1) / rx, -1, 1)
    for d, c in ((ry * 0.34, -1), (ry * 0.52, -1)):
        a.tone(body & (np.abs(ly - cy - d - 2.4 * np.sqrt(1 - u**2)) < 0.5), CLAY, c)
    a.tone(body & (np.abs(ly - cy - ry * 0.34 - 1 - 2.4 * np.sqrt(1 - u**2)) < 0.5), CLAY, 1)
    # 유약의 반짝임
    a.stamp(rx * 0.55, cy - ry * 0.45, [(0, 0), (1, 0), (2, 1), (1, 1)], GLOW)
    slot(a, 4 if full else 5, cy - ry * 0.8, 7.4 if full else 5.6, coins, jut)
    if not full:
        # 갈비뼈가 비치게 야위었다
        for x in (3.6, 6.6, 9.4):
            a.line([(x + 0.8, cy - 2), (x, cy + 0.6), (x - 0.4, cy + 2)], CLAY[0], body)
    clay_leg(a, -9 * k, 0, False, legs[2])
    clay_leg(a, 6 * k, 0, False, legs[3])
    hx, hy = -9.6 * k, cy + (0.6 if full else 0)
    clay_ear(a, hx - 3.4, hy - 6.4 * (1 if full else 0.94), True, flop)
    hr = 8.8 if full else 8
    head = blob(a, hx, hy, hr, hr * (0.98 if full else 1.02), CLAY, bias=0.08)
    clay_ear(a, hx + 6.4, hy - 6, False, flop)
    if full:
        a.ell(hx + 4.4, hy + 3.6, 2.6, 2, [ROSE[2]], clip=head)
    else:
        # 볼이 홀쭉하게 파였다. 광대뼈에는 빛이 걸린다
        a.fill(a.wedge([(hx + 5.6, hy + 0.6), (hx + 3.8, hy + 3)], 0.8) & head, CLAY[2])
        a.fill(a.wedge([(hx + 4.6, hy + 1), (hx + 2.6, hy + 4), (hx + 3.4, hy + 7)], 1.1) & head, CLAY[0])
    # 들창코
    sx, sy = hx - hr * 0.82, hy + 2
    blob(a, sx, sy, 3.6, 3.8, CLAY[1:], bias=0.2)
    a.stamp(sx, sy, [(-2, 0), (-2, -1), (1, 0), (1, -1)], RED[0])
    look(a, hx + 0.2, hy - 3.4, BANK[eye], LG)
    if mouth == "flat":
        a.line([(hx - 3, hy + 6), (hx + 0.6, hy + 5.4)], INK)
    elif mouth == "grin":
        a.line([(hx - 3, hy + 5), (hx - 0.6, hy + 6), (hx + 2, hy + 4)], INK)
    elif mouth == "o":
        blob(a, hx - 2, hy + 6.4, 2.6, 2.2, [RED[0]], sep=INK)
    elif mouth == "yell":
        blob(a, hx - 1, hy + 5.8, 3.4, 2.4, [RED[0]], sep=INK)
        a.stamp(hx - 1, hy + 6, [(-1, 1), (0, 1), (1, 1)], ROSE[2])
    return body


def padlock(a: Rig, x: float, y: float) -> None:
    """목에 건 놋쇠 자물쇠. 들어온 돈은 안 내놓는다"""
    part(a, [(x - 1.4, y), (x - 1.2, y - 2.4), (x + 1.2, y - 2.4), (x + 1.4, y)], [0.6] * 4, GOLD[:3])
    a.board([(x - 2.4, y - 0.6), (x + 2.4, y - 0.6), (x + 2.4, y + 2.4), (x - 2.4, y + 2.4)], GOLD, 2, 0.1)
    a.stamp(x, y + 1, [(0, 0)], INK)


def crack(a: Rig, m: np.ndarray, pts: Sequence[Pt]) -> None:
    a.line(pts, INK, m)
    a.line([(x + 1, y) for x, y in pts], CLAY[3], m)


def piggybank(f: int, full: bool = False) -> Big:
    a = Rig(FW, FH)
    k = 1.2 if full else 1.0
    cx, coins = (24.4, 3) if full else (25, 0)
    at = -7 if full else -5
    if f == 0:
        a.push(0, (0, 0), (cx, 43))
        piglet(a, k, "smug" if full else "greedy", "grin" if full else "flat", coins)
        padlock(a, at, -6)
    elif f == 1:
        a.push(0, (0, 0), (cx, 43))
        # 배고픈 쪽은 축 처지고, 배부른 쪽은 끅 하고 엽전이 들썩인다
        piglet(a, k, "bliss" if full else "droop", "o" if full else "flat", coins, 1.6, -2.4, 2, sag=-1 if full else 1.4)
        padlock(a, at, -5.4)
    elif f == 2:
        if full:
            # 배를 뒤로 뺐다가 굴릴 참이다
            a.push(11, (0, 0), (cx, 43))
            piglet(a, k, "suck", "grin", coins, 1, 2, 1, (-3, 2, -4, 1))
        else:
            a.push(12, (0, 0), (cx + 0.4, 42.6))
            piglet(a, k, "suck", "o", coins, 0, 2.4, 2, (-3, 1, -3, 1))
        padlock(a, at, -6)
    elif f == 3:
        a.push(-16 if full else -20, (0, 0), (cx + 1.6, 40.4 if full else 38.6))
        piglet(a, k, "mad", "yell", coins, 0, 3, 2, (-4, 4, -5, 4))
        padlock(a, at - 1, -5)
    else:
        a.push(8, (0, 0), (cx - 0.6, 42.4))
        m = piglet(a, k, "ouchy", "yell", 2 if full else 0, 3, -2, -1, (2, 3, -3, -1))
        y0 = -24 if full else -17
        crack(a, m, [(4, y0 + 2), (2, y0 + 6), (6, y0 + 9), (3, y0 + 13), (6, y0 + 17)])
        crack(a, m, [(6, y0 + 9), (11, y0 + 10), (13, y0 + 14)])
        crack(a, m, [(2, y0 + 6), (-2, y0 + 8)])
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 1 and not full:
        # 뱃속이 꼬르륵거린다
        streak(a, [[(43, 34), (45, 36)], [(43, 38), (45, 40)]])
    elif f == 1:
        streak(a, [[(3, 9), (5, 12)], [(10, 6), (11, 9)]])
    elif f == 2 and not full:
        streak(a, [[(1, 27), (5, 29)], [(1, 34), (6, 34)], [(1, 41), (5, 39)]])
    elif f == 2:
        streak(a, [[(2, 18), (5, 20)], [(1, 25), (4, 26)]])
    elif f == 3:
        streak(a, [[(38, 43), (45, 43)], [(41, 40), (46, 40)]] if not full else [[(40, 44), (46, 44)], [(44, 40), (46, 40)]])
        streak(a, [[(3, 14), (6, 17)], [(10, 10), (11, 13)]] if not full else [[(2, 10), (5, 13)], [(9, 5), (10, 8)]], BRASS[3])
    elif f == 4:
        if full:
            over(a, lambda c: yeopjeon(c, 42, 7, 3.4, 0.8))
            over(a, lambda c: yeopjeon(c, 14, 6, 3.4, 0.9))
        else:
            over(a, lambda c: c.board([(37, 10), (42, 12), (38, 15)], CLAY, 3, 0.2))
        star(a, 4, 8 if full else 16)
        star(a, 45, 20)
    return a


# ================================================================ 복주머니
SILKS: list[Ramp] = [
    [RED[0], RED[1], RED[2], RED[3]],
    [P["leaf"][1], P["heal"][0], P["heal"][1], P["heal"][2]],
    [PUR[0], PUR[1], IV[0], IV[1]],
]
LININGS: list[Ramp] = [
    [ROSE[1], ROSE[2], SKIN[3], GLOW],
    [LEAF[3], LEAF[4], HEAL[3], WHITE],
    [IV[0], IV[1], IV[2], IV[3]],
]
POUCH = {
    # 제가 무엇을 품었는지 몰라 눈만 굴린다
    "wonder": [".kkk...kkk.", "kwwk...kwwk", "kwkk...kwkk", "kwkk...kwkk", "...........", "....kk....."],
    "shut": ["...........", "...........", "kkkk...kkkk", ".kk.....kk.", "...........", "....kk....."],
    "heave": ["kk.......kk", ".kkk...kkk.", ".wkk...kkw.", ".ww.....ww.", "...kkkkk...", "...kwkwk..."],
    "yell": ["kk.......kk", ".kkk...kkk.", ".wkk...kkw.", ".ww.kkk.ww.", "...kddtk...", "....kkk...."],
    "dizzy": ["kk.......kk", "..kk...kk..", "kk.......kk", "....kkk....", "...kdtdk...", "....kkk...."],
    # 떡 냄새에 군침이 돈다
    "yum": [".kkk...kkk.", "k...k.k...k", "...........", "..kkkkkkk..", "...kttdk...", "....kkbk...", "......b...."],
    "yum2": [".kkk...kkk.", "k...k.k...k", "...........", "..kkkkkkk..", "..kdtttdk..", "...kkbbk...", "......b....", "......b...."],
    # 꽝이라 시무룩하다
    "glum": ["kkkk...kkkk", "wkkw...wkkw", ".ww.....ww.", "...........", "....kkk....", "...k...k..."],
    "sigh": ["...........", ".kkk...kkk.", "k.........k", "...........", "....kk.....", "....kk....."],
}
HEADS: list[Ramp] = [
    # 얼굴이 앉는 자리는 배보다 한 단계 밝다
    [RED[2], RED[3], FOX[3]],
    [HEAL[1], HEAL[2], HEAL[3]],
    [IV[0], IV[1], IV[2]],
]


def tassel(a: Rig, x: float, y: float, tx: float, ty: float) -> None:
    """금실 술"""
    part(a, [(x, y), ((x + tx) / 2 + 0.6, (y + ty) / 2), (tx, ty)], [0.7, 0.7, 0.7], GOLD[1:3])
    part(a, [(tx, ty), (tx + (tx - x) * 0.12, ty + 4)], [1.2, 1.8], GOLD, 0.1)


def fan(a: Rig, silk: Ramp, lining: Ramp, open_: float = 0, droop: float = 0) -> np.ndarray:
    """조인 끈 위로 활짝 핀 주머니 입구. 이것이 머리다. (0, 0)은 끈을 맨 자리"""
    w, h = 12.4 + open_, 12 - droop * 0.6
    face = HEADS[SILKS.index(silk)]

    def petals(n: int, w: float, y: float, tall: float) -> list[Pt]:
        """꽃잎처럼 주름 잡힌 가장자리"""
        out: list[Pt] = []
        p = 2 * w / n
        for i in range(n):
            x0 = -w + p * i
            out += [(x0 + p * 0.12, y), (x0 + p * 0.3, y - tall), (x0 + p * 0.7, y - tall), (x0 + p * 0.88, y)]
        return out

    # 뒤쪽 자락의 안감과 벌어진 속
    a.board([(-w + 2, -h + 5), *petals(3, w - 1.8, -h + 0.4, 2), (w - 2, -h + 5)], [lining[0], lining[1], lining[1]], 3)
    # 앞자락의 골이 깊고 그 사이가 검으면 이빨로 보인다
    a.ell(0, -h + 1.6, w - 3.4, 1.4 + open_ * 0.3, [silk[0]])
    m = slab(a, [(-4.6, 0.6), (-w * 0.86, -h * 0.42), *petals(3, w, -h + 2.8, 1.2), (w * 0.86, -h * 0.42), (4.6, 0.6)], face, 6, False, 0.24)
    for k in (-0.4, 0, 0.4):
        a.line([(k * 6, -0.6), (k * 8, -1.6)], face[0], m)
    return m


MOTIF_CAKE = [
    # 절편 셋을 담은 접시
    "....kkkkkkk....",
    "...kwwwwwIik...",
    "...kwewewIik...",
    "...kwwwwwIik...",
    ".kkkkkkkkkkkkk.",
    "kwwwwIikwwwwIik",
    "kwewewikwewewik",
    "kwwwwIikwwwwIik",
    "kkkkkkkkkkkkkkk",
    "kBbbbbbbbbbbBBk",
    ".kBwBBwBBwBBBk.",
    "..kkkkkkkkkkk..",
]
MOTIF_WAVE = [
    "...III.......",
    "..IIIII....II",
    ".II...II..II.",
    "II.....IIIII.",
    "II......III..",
]


def bag(a: Rig, kind: int, inside: bool = False, puff: float = 0) -> None:
    """불룩한 배와 큰 무늬. (0, 0)은 끈을 맨 자리"""
    silk = LININGS[kind] if inside else SILKS[kind]
    w, h = 14.4 + puff, 18.6 + puff * 0.4
    m = slab(a, [(-4.4, -1), (4.4, -1), (w * 0.72, 4), (w, h * 0.56), (w * 0.8, h * 0.88), (w * 0.3, h), (-w * 0.3, h), (-w * 0.8, h * 0.88), (-w, h * 0.56), (-w * 0.72, 4)], silk, 9, bias=0.04)
    # 끈에서 퍼지는 주름
    for x0, x1, y1 in ((-3.4, -11, 7), (-1.6, -5.4, 4.6), (1.6, 5.4, 4.6), (3.4, 11, 7)):
        a.line([(x0, 0), ((x0 + x1) / 2, y1 * 0.42), (x1, y1)], silk[0 if not inside else 0], m)
    if inside:
        # 뒤집힌 안감. 솔기와 자수의 뒷면이 보인다
        a.line([(-w * 0.8, h * 0.8), (0, h * 0.94), (w * 0.8, h * 0.8)], silk[0], m)
        for i in range(-4, 5):
            a.line([(i * 2.8, h * 0.82 + 1.6 - abs(i) * 0.3), (i * 2.8 + 1, h * 0.82 + 3 - abs(i) * 0.3)], SILKS[kind][1], m)
        back = {0: BRASS[1], 1: IV[1], 2: IV[0]}[kind]
        if kind == 2:
            look(a, 0, 11, MOTIF_WAVE, {"I": back})
        else:
            for t in range(0, 360, 30):
                p = math.radians(t)
                a.px([(math.cos(p) * 6, 10.4 + math.sin(p) * (6 if kind == 0 else 4))], back)
            a.line([(4, 14), (6, 17), (5, 19)], back)
            a.line([(-4, 13), (-6, 16)], back)
        return
    if kind == 0:
        yeopjeon(a, 0, 10.6, 7, hole=RED[0])
    elif kind == 1:
        look(a, 0, 10.8, MOTIF_CAKE, LG)
    else:
        look(a, 0, 11, MOTIF_WAVE, {"I": IV[3]})


def pouch_limb(a: Rig, pts: Sequence[Pt], silk: Ramp, r: float = 1.9) -> None:
    part(a, pts, [r] * len(pts), silk[1:], 0.1)
    blob(a, *pts[-1], 2.2, 2.1, [PAPER[1], PAPER[3], IV[3]], bias=0.15)


def necktie(a: Rig, bow: bool = True) -> None:
    """입구를 조인 금실의 나비매듭"""
    part(a, [(-5.4, 0), (0, 1), (5.4, 0)], [1.4, 1.5, 1.4], GOLD, 0.1)
    if bow:
        for s in (-1, 1):
            m = blob(a, s * 4.6, 0.8, 3.6, 2.2, GOLD, rot=s * 14, bias=0.1)
            a.line([(s * 4, 0.8), (s * 6, 1)], GOLD[0], m)
        blob(a, 0, 0.8, 1.7, 1.7, GOLD, bias=0.2)


def luckybag(f: int, kind: int = 0) -> Big:
    a = Rig(FW, FH)
    silk, lining = SILKS[kind], LININGS[kind]
    face = {0: ("wonder", "shut"), 1: ("yum", "yum2"), 2: ("glum", "sigh")}[kind]
    if f in (0, 1):
        b = f
        cx, cy = 24, 23.6 + b * 1.4
        for s in (-1, 1):
            part(a, [(cx + s * 5, 40), (cx + s * 5.6 - 1, 43)], [2.2, 2], silk[:3])
        a.push(0, (0, 0), (cx, cy))
        bag(a, kind, puff=b * 1)
        # 꽝 주머니는 고개가 앞으로 꺾였다
        a.push((-13 - b * 5) if kind == 2 else 0)
        fan(a, silk, lining, b * 0.8, 2 if kind == 2 else b * 0.6)
        look(a, 0, -4.8 if kind == 2 else -5.6, POUCH[face[b]], LG)
        a.pop()
        # 두 가닥이 배 양옆으로 곧게 내려오면 멜빵으로 보인다. 한쪽으로 몰아 늘어뜨린다
        tassel(a, 4, 1, 12 + b * 1.4, 1.4)
        tassel(a, 4, 1, 8.6 + b * 1.4, 3.6)
        necktie(a)
        # 저도 모른다고 어깨를 으쓱하고, 떡은 배를 쓰다듬고, 꽝은 팔을 늘어뜨린다
        for s in (-1, 1):
            pts = {
                0: [(13, 9), (17.4, 9.4 - b), (19, 5 - b * 3.4)],
                1: [(13, 9), (17.4, 12 + b), (11.6, 15 - b)],
                2: [(13, 9), (16.6, 11), (16.6, 14.6 + b)],
            }[kind]
            pouch_limb(a, [(s * x, y) for x, y in pts], silk)
        a.pop()
    elif f == 2:
        # 금실 끈을 두 손으로 풀려 한다. 배가 들썩이고 입구가 벌어진다
        cx, cy = 24, 24
        for s in (-1, 1):
            part(a, [(cx + s * 6, 40), (cx + s * 8, 43)], [2.2, 2], silk[:3])
        a.push(-6, (0, 20), (cx, cy))
        bag(a, kind, puff=1.6)
        fan(a, silk, lining, 2, 0)
        necktie(a, False)
        for s in (-1, 1):
            part(a, [(s * 5, 0), (s * 11, 0.6), (s * 17, 1)], [0.8, 0.8, 0.8], GOLD[1:3])
            part(a, [(s * 17, 1), (s * 19.6, 6)], [1.1, 1.7], GOLD, 0.1)
            pouch_limb(a, [(s * 12.6, 9), (s * 16.4, 7), (s * 15.4, 1.4)], silk)
        look(a, 0, -5.4, POUCH["heave"], LG)
        a.pop()
    elif f == 3:
        # 머리를 축으로 배를 통째로 휘두른다
        a.push(54, (0, 0), (31.6, 21))
        for s in (-1, 1):
            part(a, [(s * 5, 17), (s * 7, 21)], [2.2, 2], silk[:3])
        bag(a, kind, puff=0.6)
        pouch_limb(a, [(-13, 9), (-17, 12), (-20, 10)], silk)
        pouch_limb(a, [(12.6, 9), (16.6, 12), (19, 9)], silk)
        a.pop()
        a.push(20, (0, 0), (31.6, 21))
        fan(a, silk, lining, 0, 0)
        necktie(a)
        look(a, 0, -5.4, POUCH["yell"], LG)
        tassel(a, 4.6, 0, 11, 3)
        a.pop()
    else:
        # 홀랑 뒤집혀 안감이 드러났다. 머리 자락만 제 빛깔이다
        cx, cy = 24.6, 24
        for s in (-1, 1):
            part(a, [(cx + s * 5, 40), (cx + s * 9, 43)], [2.2, 2], silk[:3])
        a.push(9, (0, 20), (cx, cy))
        for s in (-1, 1):
            pouch_limb(a, [(s * 12, 7), (s * 17, 4), (s * 19, -2)], silk)
        bag(a, kind, True)
        fan(a, silk, lining, 1, 3)
        necktie(a)
        tassel(a, 4, 1, 9, 5)
        look(a, 0, -4.6, POUCH["dizzy"], LG)
        a.pop()
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(8, 12), (5, 9)], [(16, 8), (15, 5)], [(31, 8), (32, 5)], [(40, 12), (43, 9)]])
    elif f == 3:
        streak(a, [[(3, 33), (6, 38), (12, 42)], [(1, 38), (5, 42), (9, 44)]])
        streak(a, [[(2, 12), (5, 15)], [(1, 20), (4, 21)]], BRASS[3])
    elif f == 4:
        star(a, 5, 9)
        star(a, 44, 10)
    elif f == 1 and kind == 2:
        streak(a, [[(5, 14), (3, 12)], [(4, 18), (1, 18)]])
    return a


# ================================================================ 점괘통
OTCHIL = [LACQ[0], RED[0], RED[1], RED[2]]
STICK = [DIRT[2], DIRT[4], DIRT[5], PAPER[3]]
SHOE = [HAIR[0], HAIR[1], HAIR[2]]
JAR = {
    # 어두운 옻칠 위라 입과 감은 눈은 금칠로 긋는다. 눈은 감춘 막대 쪽을 흘긴다
    "sly": ["yyyy.yyyy", "wwkk.wwkk", "wwkk.wwkk", ".........", "y......yy", ".yyyyyy.."],
    "wink": [".........", ".........", "yyyy.yyyy", ".........", "y......yy", ".yyyyyy.."],
    "rattle": ["yy.....yy", "wwyy.yyww", "wkkw.wkkw", "wkkw.wkkw", ".........", ".wwwwwww.", ".wkwkwkw."],
    "throw": ["yy.....yy", "kkyy.yykk", "wkkw.wkkw", "wkkw.wkkw", ".yyyyyyy.", ".ydttdy..", "..yyyy..."],
    "ouch": ["wwww.wwww", "wkkw.wkkw", "wwww.wwww", "wwww.wwww", "..yyyyy..", ".yddtddy.", "..yyyyy.."],
}


BAD = HAIR[:3]


def lot(a: Rig, x: float, y: float, ln: float, deg: float, tip: Ramp = RED[1:], w: float = 1.1) -> None:
    """점괘 막대. (x, y)에서 deg만큼 기울어 위로 솟는다. 끝이 납작해야 색연필로 보이지 않는다"""
    a.push(deg, (0, 0), (x, y))
    m = a.board([(-w, 0), (w, 0), (w, -ln), (-w, -ln)], STICK, 2, 0.12)
    lx, ly = local(a)
    a.swap(m & (ly < -ln + 3.6), STICK, [tip[0], tip[0], tip[1], tip[-1]])
    a.fill(m & (np.abs(ly + ln - 5.4) < 0.5), DIRT[1])
    a.pop()


def hexjar(a: Rig, face: str, sticks: Sequence[tuple[float, float, float]], bad: int = -1) -> None:
    """육각 옻칠 통. (0, 0)은 밑바닥 가운데. sticks는 (자리, 솟은 길이, 기울기)"""
    H, W, M = 23, 10, 5.6
    # 뚜껑의 구멍으로만 막대가 나온다. 아가리를 다 열면 튀김 봉투로 보인다
    rim = [(-W, -H), (-M, -H - 3), (M, -H - 3), (W, -H), (M, -H + 3), (-M, -H + 3)]
    a.fill(a.board(rim, [RED[1], RED[1]], 3), RED[1])
    a.ell(0, -H, 5.4, 1.9, [INK])
    for i, (x, ln, deg) in enumerate(sticks):
        lot(a, x, -H + 1, ln, deg, BAD if i == bad else RED[1:])
    lip = a.shape([(-W, -H), (W, -H), (M, -H + 3), (-M, -H + 3)], False) & (local(a)[1] > -H + 1)
    a.fill(lip, RED[1])
    # 앞의 세 면
    for pts, c in (
        ([(-W, -H), (-M, -H + 3), (-M, 0), (-W, -2.6)], RED[1]),
        ([(M, -H + 3), (W, -H), (W, -2.6), (M, 0)], LACQ[0]),
        ([(-M, -H + 3), (M, -H + 3), (M, 0), (-M, 0)], LACQ[1]),
    ):
        m = a.shape(pts, False)
        a._sep(m, INK, True)
        a.fill(m, c)
    # 금칠한 테두리가 면을 따라 꺾인다
    for y, hi, lo in ((-H, BRASS[3], BRASS[1]), (-5, BRASS[2], BRASS[1])):
        for d, c in ((0, hi), (1, hi), (2, lo)):
            a.line([(-W, y + d), (-M, y + 3 + d), (M, y + 3 + d), (W, y + d)], c)
    # 옻칠에 비친 빛과 금으로 그린 꽃
    a.line([(-W + 2, -H + 6), (-W + 2, -9)], RED[2])
    a.line([(-W + 2, -H + 7), (-W + 2, -H + 10)], RED[3])
    a.stamp(0, -5.6, [(0, -1), (-1, 0), (1, 0), (0, 1)], BRASS[2])
    a.stamp(0, -5.6, [(0, 0)], RED[3])
    look(a, 0, -12.6, JAR[face], LG)


def jar_arm(a: Rig, pts: Sequence[Pt]) -> None:
    part(a, pts, [1.5] * len(pts), OTCHIL[1:], 0.05)
    blob(a, *pts[-1], 2.5, 2.4, [PAPER[1], PAPER[3], IV[3]], bias=0.15)


def jar_leg(a: Rig, x: float, y: float, tx: float, ty: float) -> None:
    part(a, [(x, y), (tx, ty - 1)], [1.7, 1.7], OTCHIL[1:3])
    part(a, [(tx + 0.8, ty), (tx - 1.4, ty)], [2, 1.9], SHOE, 0.1)


# 촘촘하면 색연필 다발로 보인다. 넷만 부챗살처럼 벌린다
LOTS = [(-3.8, 9.6, -36), (3.8, 9, 38), (-1.4, 13, -11), (1.6, 11.4, 14)]


def lotjar(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        b = f
        # 등 뒤에 감춘 나쁜 점괘. 검은 끝이 삐져나왔다
        lot(a, 35.6, 41 - b, 21 + b * 3, 14 - b * 4, BAD, 1.5)
        jar_arm(a, [(31, 25 + b), (38, 28 + b), (37, 34 - b)])
        jar_leg(a, 19, 40, 18.6, 43)
        jar_leg(a, 27, 40, 27, 43)
        a.push(0, (0, 0), (23, 41 + b))
        hexjar(a, "wink" if b else "sly", [(x, ln + (2 if i % 2 == b else -0.6), d + b * 4 * (1 if i % 2 else -1)) for i, (x, ln, d) in enumerate(LOTS)])
        a.pop()
        # 시치미를 떼며 손을 내젓는다
        jar_arm(a, [(13, 28 + b), (8, 29 + b), (7, 24 - b * 3)])
    elif f == 2:
        jar_leg(a, 21, 40, 17, 43)
        jar_leg(a, 29, 40, 32, 43)
        a.push(14, (0, 0), (24, 41))
        hexjar(a, "rattle", [(-3.6, 14, -44), (3.4, 11, 34), (-2, 17, -20), (1.6, 14, 8), (0, 11, -4)])
        a.pop()
        jar_arm(a, [(19, 28), (12, 30), (15, 35)])
        jar_arm(a, [(37, 30), (42, 33), (37, 37)])
    elif f == 3:
        # 막대를 창처럼 내던진다
        jar_leg(a, 25, 40, 20, 43)
        jar_leg(a, 34, 39, 39, 43)
        a.push(-13, (0, 0), (32, 40.6))
        hexjar(a, "throw", [(-3, 9, -14), (3.6, 11, 40), (1.6, 14, 24), (0, 11, 6)])
        a.pop()
        jar_arm(a, [(38, 26), (43, 23), (42.6, 17)])
        lot(a, 17, 30, 15, -90, RED[1:], 1.7)
        jar_arm(a, [(23, 33), (19, 33), (16, 30)])
    else:
        # 막대를 몽땅 쏟았다
        jar_leg(a, 25, 38, 20, 41)
        jar_leg(a, 33, 40, 35, 43)
        a.push(20, (0, 0), (27, 40))
        hexjar(a, "ouch", [])
        a.pop()
        jar_arm(a, [(24, 24), (17, 21), (15, 15)])
        jar_arm(a, [(37, 31), (42, 31), (43, 36)])
        # 감춰 둔 검은 점괘까지 들켰다
        for i, (x, y, d) in enumerate(((3, 42.6, 86), (2, 38, 70), (17, 43, -62), (28, 43, 88), (30, 42, 66))):
            lot(a, x, y, 14, d, BAD if i == 1 else RED[1:], 1.2)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 1:
        drop(a, 4, 10)
    elif f == 2:
        streak(a, [[(9, 12), (6, 15), (6, 19)], [(5, 10), (2, 14), (2, 19)], [(44, 14), (46, 18), (45, 23)]])
    elif f == 3:
        streak(a, [[(3, 19), (9, 19)], [(1, 29), (8, 29)]])
        streak(a, [[(30, 6), (36, 3)], [(24, 9), (27, 6)]])
    elif f == 4:
        star(a, 5, 9)
        star(a, 24, 7)
    return a


# ================================================================ 복조리
CANE = [LEAF[3], LEAF[4], PAPER[3], IV[3]]
SIEVE = {
    "keen": ["kkkkk..kkkkk", "kwkkw..kwkkw", "kwkkw..kwkkw", "kwwww..kwwww", ".kkk....kkk.", "pp.k....k.pp", "....kkkk...."],
    "shut": ["............", "kkkkk..kkkkk", "k...k..k...k", "............", "............", "pp.k....k.pp", "....kkkk...."],
    "toss": [".kkkk..kkkk.", "kwkkwkkwkkwk", "kwwww..kwwww", ".kkk....kkk.", "pp.kkkkkk.pp", "...kddttk...", "....kkkk...."],
    "mad": ["kk........kk", "kkkkk..kkkkk", "wwkkk..kkkww", "wwkkw..wkkww", "............", "pp.kkkkkk.pp", "...kwkwkk..."],
    "cry": ["..kk....kk..", "kk........kk", "kkkk....kkkk", "bw........wb", "bw.kkkkkk.wb", "bbkddddddkbb", "..kttttttk..", "...kkkkkk..."],
}


GRAINS = [(-9.6, 0, 1), (-6.4, -2, -1), (-5.2, 1, 1), (-2.4, -3.6, 1), (-1.4, -0.8, -1), (2, 1, 1), (2.6, -3, -1), (5.4, -1.2, 1), (8, 0.8, -1), (8.4, -2.2, 1), (11, 0, 1)]


def sieve(a: Rig, eye: str | None, grain: int) -> None:
    """대나무 조리. (0, 0)은 밑테의 가운데, 자루가 위로 뻗는다. grain은 담긴 쌀의 높이"""
    m = a.shape([(-2.6, -23), (2.6, -23), (8, -15), (14.6, -4), (13, 0.4), (6, 2.6), (-6, 2.6), (-13, 0.4), (-14.6, -4), (-8, -15)], True)
    a._sep(m, INK, True)
    lx, ly = local(a)
    # 빗금으로 엮은 결. 바로 세우면 벽돌로 보인다
    ox, oy = a.ip(0, -10)
    gx, gy = a.xx - ox, a.yy - oy  # 결까지 기울이면 빗금이 끊겨 얼룩이 된다
    net = ((gx + gy) % 6 < 1) | ((gx - gy) % 6 < 1)
    # 오목한 속이라 왼쪽 위가 그늘진다
    dark = (lx * 0.5 + (ly + 12) * 0.9) < -4
    a._put(m, np.where(dark, 0, 1), [PAPER[1], PAPER[3]])
    a.fill(m & net, DIRT[3])
    if grain:
        # 밑에 수북한 쌀. 한 톨씩 보여야 천으로 보이지 않는다
        # 가지런히 쌓으면 벽돌로 보이므로 흰 더미에 낟알의 그늘만 엇갈리게 찍는다
        heap = a.shape([(-13, 2), (-10.6, -grain * 0.5), (-6, -grain - 0.6), (-1.6, -grain - 1), (2, -grain - 2), (6.4, -grain - 0.4), (10.8, -grain * 0.4), (13, 2)], True) & m
        a._sep(heap, DIRT[2], True)
        a.fill(heap, IV[3])
        for x, y, d in GRAINS:
            if y > -grain - 0.4:
                a.stamp(x, y, [(0, 0), (d, 0)], IV[1])
                a.stamp(x, y, [(-d, -1), (0, -1)], WHITE)
    # 두툼한 테
    for s in (-1, 1):
        cord(a, [(s * 2, -22), (s * 7.6, -14), (s * 14.4, -4)], 1.4, CANE[:3], 3)
    cord(a, [(-14.4, -4), (-13, 1), (-6, 3), (6, 3), (13, 1), (14.4, -4)], 1.7, CANE[:3], 3)
    # 댓살을 모아 묶은 자루
    h = a.board([(-2.8, -21), (2.8, -21), (2.4, -29), (4, -32.4), (-4, -32.4), (-2.4, -29)], CANE, 3, 0.08)
    for x in (-1, 1):
        a.line([(x, -22), (x * 1.6, -32)], CANE[0], h)
    for y, c in ((-22, RED), (-28.4, RED)):
        part(a, [(-2.8, y), (2.8, y)], [1.1, 1.1], c[1:], 0.1)
    if eye:
        look(a, 0, -8.6 if grain < 4 else -10.4, SIEVE[eye], LG)


SKEIN: list[Ramp] = [RED[1:], BRASS[1:], BLUE[2:]]


def trinkets(a: Rig, sway: float = 0) -> None:
    """자루에 매단 색실 타래와 엿가락. 복을 부르는 장식이다"""
    # 세 빛깔을 나란히 붙이면 깃발로 보인다. 길이와 벌어진 각을 달리해 실 다발로 떼어 놓는다
    a.push(0, (0, 0), (0, 1.4))
    for i, c in reversed(list(enumerate(SKEIN))):
        x, y = 5 + i * 4.2 + sway * (1 + i * 0.3), -15.6 - i * 2.6
        part(a, [(1.6, -29), (x * 0.66 + 1, -27), (x, y - 3)], [0.7, 0.8, 0.8], c)
        part(a, [(x, y - 3.4), (x + 0.5, y)], [1.1, 2], c, 0.1)
    for i, d in enumerate((-10, -5.4)):
        x = d + sway * 0.5
        part(a, [(-1.6, -29), (x, -26.6)], [0.6, 0.6], RED[1:3])
        part(a, [(x + 0.4, -26), (x - 0.8, -17 + i * 3)], [1.4, 1.4], [PAPER[2], IV[3], WHITE], 0.1)
    a.pop()


def straw_limb(a: Rig, pts: Sequence[Pt]) -> None:
    part(a, pts, [1.4] * len(pts), CANE[:3], 0.05)


def ricesieve(f: int) -> Big:
    a = Rig(FW, FH)

    def feet(x: float, s: float = 5) -> None:
        for k in (-1, 1):
            straw_limb(a, [(x + k * s, 40), (x + k * (s + 0.6), 43)])
            part(a, [(x + k * (s + 0.6) + 0.8, 43), (x + k * (s + 0.6) - 1.6, 43)], [1.7, 1.7], [RED[1], RED[2], RED[3]])

    if f in (0, 1):
        b = f
        feet(24)
        a.push(-5 + b * 9, (0, 0), (24, 36.6 + b * 1))
        trinkets(a, b * 3)
        sieve(a, "shut" if b else "keen", 4)
        # 허리에 두 손을 얹은 살림꾼
        for s in (-1, 1):
            straw_limb(a, [(s * 11, -9), (s * 17.4, -7 - b), (s * 13.4, -2)])
        a.pop()
    elif f == 2:
        # 무릎을 굽히고 몸을 까불어 쌀을 띄운다
        feet(26, 7)
        a.push(24, (0, 0), (25, 36.4))
        trinkets(a, -3)
        sieve(a, "toss", 2)
        a.pop()
        straw_limb(a, [(14, 33), (9, 36), (12, 40)])
        straw_limb(a, [(38, 33), (43, 35), (41, 40)])
    elif f == 3:
        # 한 바퀴 돌며 자루로 내려친다
        for x, y in ((40, 38), (44, 30)):
            straw_limb(a, [(35, 32), (x, y)])
            part(a, [(x, y), (x + 1, y - 2)], [1.7, 1.7], [RED[1], RED[2], RED[3]])
        a.push(-74, (0, 0), (37.6, 28))
        trinkets(a, 6)
        sieve(a, None, 3)
        a.pop()
        look(a, 29.4, 25.6, SIEVE["mad"], LG)
        straw_limb(a, [(27, 38), (22, 42), (17, 41)])
    else:
        feet(25, 7)
        a.push(13, (0, 0), (26, 37.6))
        trinkets(a, 0.6)
        sieve(a, "cry", 0)
        a.pop()
        straw_limb(a, [(17, 29), (10, 26), (9, 20)])
        straw_limb(a, [(39, 32), (44, 28), (43, 22)])
        # 다 쏟은 쌀
        for x, y in ((7, 40.4), (11.6, 40.8), (4, 43), (9.4, 43), (14.4, 43), (39.4, 43), (44, 43)):
            blob(a, x, y, 2.1, 1.3, RICE[1:], bias=0.2)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        for x, y in ((8, 20), (13, 14), (7, 11), (17, 21), (15, 7), (22, 14)):
            over(a, lambda c, x=x, y=y: c.ell(x, y, 1.6, 1.1, RICE, rot=x * 20, bias=0.2))
        streak(a, [[(3, 26), (3, 31)], [(7, 26), (7, 30)]])
    elif f == 3:
        streak(a, [[(13, 3), (7, 7), (3, 12)], [(16, 1), (18, 1)]])
        streak(a, [[(1, 33), (4, 31)], [(6, 38), (8, 35)]], BRASS[3])
    elif f == 4:
        star(a, 13, 8)
        star(a, 45, 12)
    return a


# ================================================================ 왕: 점 보는 돼지
KW, KH = 176, 144
KFOOT = 141
OX = 104  # 엉덩이 가운데
COLS = [["idle", "breathe", "ready", "strike", "cast", "hurt", "gulp"], ["idle", "breathe", "hurt"]]
PINK = [ROSE[1], ROSE[2], SKIN[3], GLOW]
DISC = [ROSE[2], SKIN[3], GLOW]
ROBE = [TEAL[0], TEAL[1], TEAL[2], TEAL[3], FF[3]]
VEST = [PAPER[1], PAPER[2], PAPER[3], IV[3], WHITE]
BAJI = [P["steel"][2], P["steel"][3], P["steel"][4], WHITE]
JET = [HAIR[0], HAIR[0], HAIR[1], HAIR[2]]
SOBAN = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]]
SPOON = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
CELADON = [TEAL[1], TEAL[2], TEAL[3], FF[3]]

GAZE = {
    # (먼 눈, 가까운 눈)
    "smile": (["...kkkk...", ".kkkkkkkk.", "kkkk..kkkk", "kk......kk"], ["....kkkk....", "..kkkkkkkk..", ".kkkk..kkkk.", "kkk......kkk", "kk........kk"]),
    "bliss": (["kk......kk", "kkkk..kkkk", ".kkkkkkkk.", "...kkkk..."], ["kk........kk", "kkk......kkk", ".kkkk..kkkk.", "..kkkkkkkk..", "....kkkk...."]),
    "keen": (["kkk.....", "kkkkkk..", "kwkkkkkk", "wwkkwkkk", ".wkkkkw.", "..wwww.."], ["......kkkk", "..kkkkkkkk", "kkkkkkkwkk", "kkwkkwkww.", ".wwkkkkww.", "...wwww..."]),
    "ouch": (["kk......", ".kkkk...", "...kkkk.", ".....kkk", "...kkkk.", ".kkkk...", "kk......"], ["........kk", "....kkkkk.", "..kkkk....", "kkk.......", "..kkkk....", "....kkkkk.", "........kk"]),
    "round": (["..kkkk..", ".kwwwwk.", "kwwwwwwk", "kwkkwwwk", "kwkkwwwk", "kwwwwwwk", ".kwwwwk.", "..kkkk.."], ["..kkkkkk..", ".kwwwwwwk.", "kwwwwwwwwk", "kwwkkkwwwk", "kwwkwkwwwk", "kwwkkkwwwk", ".kwwwwwwk.", "..kkkkkk.."]),
}


def grown(a: Rig, x: float, y: float, rx: float, ry: float, ramp: Ramp, rot: float = 0, bias: float = 0, sep: str = INK) -> np.ndarray:
    """큰 덩어리. 명암의 층이 넓고 매끈하다"""
    return a.ell(x, y, rx, ry, ramp, rot=rot, sep=sep, full=True, bias=bias)


# ---------------------------------------------------------------- 소반과 그 위의 것
def soban(a: Rig, x: float, y: float, w: float = 25) -> None:
    """개다리소반. (x, y)는 상판의 가운데"""
    for s, far in ((-0.5, True), (0.5, True), (-0.82, False), (0.82, False)):
        c = SOBAN[:3] if far else SOBAN[1:]
        d = 1 if s > 0 else -1
        foot = 140.6 - y - (3 if far else 0)
        # 무릎이 벌어지고 발끝이 안으로 굽었다
        part(a, [(x + s * w, y + 3), (x + s * w + d * 3, y + 10), (x + s * w, y + foot - 5), (x + s * w + d * 2.4, y + foot - 1)], [2.8, 2.8, 2, 2.2], c, 0.05)
    a.board([(x - w * 0.9, y + 1), (x + w * 0.9, y + 1), (x + w * 0.82, y + 8), (x + w * 0.4, y + 6), (x, y + 8.4), (x - w * 0.4, y + 6), (x - w * 0.82, y + 8)], SOBAN[:4], 4)
    t = grown(a, x, y, w, 4.4, SOBAN[1:], bias=0.1)
    a.ell(x, y - 0.8, w - 2.6, 2.8, [LACQ[2], LACQ[3]], bias=0.2, clip=t)
    a.line([(x - w * 0.8, y + 2.6), (x, y + 4), (x + w * 0.5, y + 3.4)], LACQ[4], t)


def bowl(a: Rig, x: float, y: float, rot: float = 0) -> None:
    """누군가 떡국을 다 비우고 간 빈 그릇. (x, y)는 굽"""
    a.push(rot, (0, 0), (x, y))
    part(a, [(-3, -0.6), (3, -0.6)], [1.4, 1.4], RICE)
    a.puff(a.shape([(-8.6, -8), (8.6, -8), (7, -3.4), (3.4, -0.6), (-3.4, -0.6), (-7, -3.4)], False), RICE, 5, sep=INK, full=True)
    a.ell(0, -8, 8.8, 2.3, [WHITE], sep=INK, full=True)
    a.ell(0, -7.8, 7, 1.4, [IV[2]])
    a.line([(-6.6, -4.6), (0, -3.6), (6.4, -4.6)], BLUE[3])
    a.pop()


def king_jar(a: Rig, x: float, y: float, rot: float, sticks: Sequence[tuple[float, float, float]]) -> None:
    """왕의 점괘통. 몹과 같은 생김새에 얼굴이 없다. (x, y)는 밑바닥"""
    a.push(rot, (0, 0), (x, y))
    H, W, M = 24, 9, 5
    rim = [(-W, -H), (-M, -H - 3), (M, -H - 3), (W, -H), (M, -H + 3), (-M, -H + 3)]
    a.fill(a.board(rim, [RED[1], RED[1]], 3), RED[1])
    a.ell(0, -H, 5.4, 1.9, [INK])
    for px, ln, deg in sticks:
        lot(a, px, -H + 1, ln, deg, RED[1:], 1.4)
    lip = a.shape([(-W, -H), (W, -H), (M, -H + 3), (-M, -H + 3)], False) & (local(a)[1] > -H + 1)
    a.fill(lip, RED[1])
    for pts, c in (
        ([(-W, -H), (-M, -H + 3), (-M, 0), (-W, -2.6)], RED[1]),
        ([(M, -H + 3), (W, -H), (W, -2.6), (M, 0)], LACQ[0]),
        ([(-M, -H + 3), (M, -H + 3), (M, 0), (-M, 0)], LACQ[1]),
    ):
        m = a.shape(pts, False)
        a._sep(m, INK, True)
        a.fill(m, c)
    for yy, hi, lo in ((-H, BRASS[3], BRASS[1]), (-5, BRASS[2], BRASS[1])):
        for d, c in ((0, hi), (1, hi), (2, lo)):
            a.line([(-W, yy + d), (-M, yy + 3 + d), (M, yy + 3 + d), (W, yy + d)], c)
    a.line([(-W + 2, -H + 6), (-W + 2, -9)], RED[2])
    # 금으로 그린 매화
    a.stamp(0, -11, [(0, -2), (-2, 0), (2, 0), (-1, 2), (1, 2), (-1, -1), (1, -1)], BRASS[2])
    a.stamp(0, -11, [(0, 0)], RED[3])
    a.pop()


CALM_LOTS = [(-3, 14, -26), (3.2, 13, 28), (-1.6, 19, -10), (1.6, 17, 13), (0, 13, 1)]


def spoon(a: Rig, p: Pt, q: Pt, k: float = 1) -> None:
    """주걱만 한 놋숟가락. p가 자루 끝, q가 숟가락 목"""
    deg = math.atan2(q[1] - p[1], q[0] - p[0])
    ux, uy = math.cos(deg), math.sin(deg)
    part(a, [p, q], [2.6, 2], SPOON[1:], 0.1)
    blob(a, *p, 3.4, 3.4, SPOON[1:], bias=0.1)
    c = (q[0] + ux * 13 * k, q[1] + uy * 13 * k)
    m = grown(a, *c, 15.6 * k, 11.4 * k, SPOON, rot=math.degrees(deg), bias=0.06)
    # 오목한 속은 빛이 거꾸로 앉는다
    a.ell(c[0] + ux * 0.6, c[1] + uy * 0.6, 12.4 * k, 8.4 * k, [SPOON[3], SPOON[2], SPOON[1]], rot=math.degrees(deg), clip=m, bias=-0.1)
    a.ell(c[0] + ux * 4 + 2, c[1] + uy * 4 + 3, 3.4 * k, 1.8 * k, [SPOON[4]], rot=math.degrees(deg) + 20, clip=m)


# ---------------------------------------------------------------- 몸
def trotter(a: Rig, x: float, y: float, deg: float, k: float = 1) -> None:
    """분홍 손과 갈라진 발굽. deg는 손끝이 향하는 쪽"""
    t = math.radians(deg)
    ux, uy = math.cos(t), -math.sin(t)
    for s in (-1, 1):
        bx, by = x + ux * 3 * k - uy * s * 2.6 * k, y + uy * 3 * k + ux * s * 2.6 * k
        part(a, [(bx, by), (bx + ux * 4 * k, by + uy * 4 * k)], [2.9 * k, 2.4 * k], [ROSE[0], ROSE[1], ROSE[2]], 0.1)
    blob(a, x, y, 5.6 * k, 5.2 * k, PINK, bias=0.12)


def sleeve(a: Rig, pts: Sequence[Pt], ramp: Ramp = ROBE, folds: Sequence[Sequence[Pt]] = (), cuff: tuple[Pt, Pt] | None = None) -> np.ndarray:
    """늘어진 도포 소매. cuff는 소매 끝동의 위아래"""
    m = slab(a, pts, ramp, 9, True, -0.02)
    for f in folds:
        a.fold(f, m, ramp, 1.2)
    if cuff:
        (x0, y0), (x1, y1) = cuff
        part(a, [(x0, y0), ((x0 + x1) / 2, (y0 + y1) / 2), (x1, y1)], [1.8, 1.9, 1.8], [IV[2], IV[3], WHITE], 0.1)
    return m


def jeongjagwan(a: Rig, x: float, y: float, rot: float) -> None:
    """검은 정자관. 말총으로 엮은 산 모양이 세 겹이다. (x, y)는 이마에 닿는 자리"""
    a.push(rot, (0, 0), (x, y))
    for w, h, y0 in ((11, 9, -18), (15, 10, -10), (19, 13, 0)):
        # 골이 얕아야 관으로 보인다. 깊으면 왕관이 된다
        half = [(0.86, 0), (0.96, 0.5), (1.24, 1.06), (0.84, 0.98), (0.5, 0.84), (0.2, 1.02)]
        pts = [(-w * u, y0 - h * v) for u, v in half] + [(0, y0 - h * 1.24)] + [(w * u, y0 - h * v) for u, v in reversed(half)]
        m = a.shape([*pts, (w * 0.86, y0 + 6), (-w * 0.86, y0 + 6)], False)
        a._sep(m, INK, True)
        lx, ly = local(a)
        gx, gy = np.floor(lx + 0.5), np.floor(ly + 0.5)
        # 말총의 성긴 결. 앞면은 밝고 오른쪽으로 돌아가며 어둡다
        lit = lx < w * 0.35
        a._put(m, np.where(lit, 1, 0), [HAIR[0], HAIR[1]])
        a.fill(m & (gy % 3 < 1) & ((gx + gy) % 4 < 1) & lit, HAIR[0])
        a.fill(m & (gy % 3 < 1) & ((gx + gy) % 4 < 1) & ~lit, HAIR[1])
        # 빛을 받은 테
        a.fill(m & ~np.roll(m, 2, 0), HAIR[2])
        a.fill(m & ~np.roll(m, 1, 0) & lit, HAIR[3])
        a.fill(m & ~np.roll(m, 1, 1), HAIR[2])
        a.fill(m & (np.abs(lx) < 0.6) & (ly < y0 - h * 0.3), HAIR[2])
    # 이마를 두른 망건과 옥관자
    part(a, [(-18.6, 2), (0, 3.6), (18.4, 1)], [2.2, 2.4, 2.2], [HAIR[0], HAIR[1], HAIR[2]], 0.05)
    blob(a, -4, 3, 2.6, 2.4, CELADON, bias=0.2)
    a.pop()


def king_ear(a: Rig, x: float, y: float, s: int, flop: float) -> None:
    """앞으로 접힌 귀"""
    pts = [(x - 7, y - 4), (x + 6, y - 5), (x + s * 13, y + 5), (x + s * 13 + flop * 0.4, y + 17 + flop), (x + s * 5, y + 13 + flop * 0.6), (x - s * 4, y + 6)]
    m = slab(a, pts, PINK, 6, True, 0.02 if s > 0 else -0.14)
    q = a.shape([(x + s * 3, y + 1), (x + s * 10, y + 6), (x + s * 11, y + 13 + flop * 0.8), (x + s * 5, y + 9 + flop * 0.4)], True) & m
    a.fill(q, ROSE[1])


def pig_head(a: Rig, x: float, y: float, rot: float, gaze: str, mouth: str, flop: float = 0, hat: float | None = 0, stuffed: bool = False) -> None:
    """왕의 머리. (x, y)는 두 눈 사이의 조금 아래"""
    a.push(rot, (0, 0), (x, y))
    king_ear(a, -21, -17, -1, flop)
    # 두 턱
    grown(a, 3.6, 25.6, 22, 12.6, PINK, bias=0.1)
    m = slab(a, [(-21, -16), (-10, -25), (8, -26), (22, -19), (28, -3), (28, 12), (20, 22), (3, 26), (-14, 23.6), (-24, 13), (-26, -3)], PINK, 17, True, 0.06)
    # 턱과 턱 사이는 먹선 대신 살빛 그늘로 가른다. 먹선이면 목도리로 보인다
    jaw = m & ~(np.roll(m, -1, 0) & np.roll(m, -1, 1) & np.roll(m, 1, 1))
    a.fill(np.roll(jaw, 1, 0) & ~m & (local(a)[1] > 17) & (local(a)[0] < 24) & (local(a)[0] > -13), ROSE[1])
    if stuffed:
        # 막 삼킨 것이 볼에 걸렸다
        c = grown(a, 14, 13, 16, 13, PINK, bias=0.16, sep=ROSE[1])
        a.ell(16, 15, 7, 5, [ROSE[2]], clip=c)
    else:
        a.ell(16, 7, 6.6, 4.4, [ROSE[2]], clip=m)
        a.line([(13, 8), (15, 5)], ROSE[1])
        a.line([(17, 9), (19, 6)], ROSE[1])
    far, near = GAZE[gaze]
    look(a, -14, -8.4, far, LG)
    look(a, 7, -8.4, near, LG)
    # 짙은 눈썹
    if gaze in ("smile", "bliss", "round"):
        lift = 2 if gaze == "round" else 0
        a.limb([(-19, -13.4 - lift), (-14, -14.8 - lift), (-9, -14 - lift)], [0.8, 1, 0.8], [ROSE[0]])
        a.limb([(1, -14.4 - lift), (7, -15.8 - lift), (13, -14.2 - lift)], [0.8, 1, 0.8], [ROSE[0]])
    a.push(0, (0, 0), (0, 3))
    # 입은 코 밑에 넓게 벌어진다
    if mouth == "smile":
        a.line([(-22, 13), (-14, 18), (-3, 18), (7, 12), (9, 9)], INK)
        a.line([(-14, 19), (-3, 19), (6, 13)], ROSE[1])
        a.line([(7, 8), (11, 10)], INK)
    elif mouth == "smirk":
        # 이를 드러내고 씩 웃는다
        q = a.board([(-19, 13), (-6, 15), (8, 8), (8, 12), (2, 18), (-8, 20.6), (-16, 19)], [IV[2], IV[3], WHITE], 4)
        a.line([(-17, 17), (-7, 18), (7, 12)], IV[1], q)
        for x in (-8, -3, 2):
            a.line([(x, 8), (x + 0.6, 22)], IV[1], q)
    elif mouth == "laugh":
        q = slab(a, [(-20, 11), (-8, 14), (6, 9), (8, 14), (2, 24), (-8, 27), (-16, 23)], [RED[0], RED[0], RED[1]], 6)
        a.ell(-6, 24, 8, 5, [ROSE[1], ROSE[2]], clip=q, bias=0.3)
        a.board([(-3, 12), (3, 10.6), (3.4, 14.6), (-2, 15.6)], [IV[3], WHITE], 3, clip=q)
    elif mouth == "wail":
        q = grown(a, -7, 19, 10.4, 6.4, [RED[0], RED[0], RED[1]])
        a.ell(-6, 23, 7, 3, [ROSE[1], ROSE[2]], clip=q, bias=0.3)
    elif mouth == "stuffed":
        a.line([(-15, 18), (-8, 17), (-2, 18), (2, 16)], INK)
        a.line([(-9, 20), (-3, 20)], ROSE[1])
    elif mouth == "snore":
        q = grown(a, -4, 17, 7.6, 5, [RED[0], RED[0], RED[1]])
        a.ell(-3, 20, 5, 2.4, [ROSE[1], ROSE[2]], clip=q, bias=0.3)
    # 코. 둥근 판이 앞을 본다
    grown(a, -13, 5, 12.6, 9.8, PINK, rot=-6, bias=0.04)
    d = grown(a, -18, 5.4, 9.6, 9, DISC, bias=0.22)
    for sx in (-22, -15):
        a.ell(sx, 5.6, 1.7, 3.2, [ROSE[0]], clip=d)
        a.px([(sx + 1.4, 3.4)], ROSE[1])
    a.pop()
    king_ear(a, 24, -17, 1, flop)
    if hat is not None:
        jeongjagwan(a, 1, -24.6, hat)
    a.pop()


def tie(a: Rig, x: float, y: float, sway: float = 0) -> None:
    """가슴에 맨 붉은 세조대"""
    for i, (dx, ln) in enumerate(((3, 24), (8, 18))):
        tx, ty = x + dx + sway * (1 + i * 0.4), y + ln
        part(a, [(x, y), (x + dx * 0.9, y + ln * 0.5), (tx, ty)], [1.2] * 3, RED[1:], 0.1)
        t = part(a, [(tx, ty), (tx + 0.6, ty + 6)], [2, 3], RED[1:], 0.1)
        a.line([(tx, ty + 3), (tx + 0.4, ty + 9)], RED[0], t)
        blob(a, tx, ty, 2.4, 2, GOLD, bias=0.1)
    for s in (-1, 1):
        part(a, [(x, y), (x + s * 7, y - 4), (x + s * 8, y + 3), (x, y)], [1.6, 1.9, 1.9, 1.4], RED[1:], 0.1)
    blob(a, x, y, 3, 2.8, RED[1:], bias=0.2)


def lap(a: Rig, b: float = 0) -> None:
    """책상다리로 앉은 옥빛 바지와 버선"""
    # 먼 다리는 가까운 정강이 뒤로 들어간다. 두 발끝이 가운데서 맞닿으면 붕대 감은 자루로 보인다
    far = part(a, [(68, 120), (62, 129), (84, 134), (104, 135)], [9, 10, 7.6, 6], BAJI, 0.04)
    a.fold([(60, 122), (66, 130), (66, 137)], far, BAJI, 1.2)
    a.fold([(54, 128), (60, 132), (62, 138)], far, BAJI, 1)
    near = part(a, [(142, 118), (152, 128), (126, 132), (100, 135)], [9, 11, 8.4, 5.4], BAJI, 0.04)
    for q in ([(150, 118), (143, 127), (140, 138)], [(158, 124), (152, 131), (148, 138)], [(120, 125), (117, 131), (119, 138)]):
        a.fold(q, near, BAJI, 1.2)
    # 대님을 묶은 발목과 코가 들린 버선
    sock = [IV[1], IV[2], IV[3], WHITE]
    m = slab(a, [(99, 129), (98, 140), (82, 140.6), (73, 139.6), (67, 135 - b), (65, 128 - b), (69, 129 - b), (75, 132), (86, 128.4)], sock, 6, True, 0.1)
    a.line([(75, 133), (88, 134), (98, 133)], IV[1], m)
    part(a, [(99.6, 128.4), (98.6, 139.4)], [1.8, 1.8], RED[1:], 0.1)


def torso(a: Rig, swell: float = 0, lean: float = 0) -> None:
    """도포와 불룩한 배. lean은 위로 갈수록 왼쪽으로 쏠리는 폭"""
    def L(p: Pt) -> Pt:
        return (p[0] - lean * max(0, 128 - p[1]) / 60, p[1])

    back = slab(a, [L(p) for p in [(74, 66), (94, 60), (120, 62), (138, 72), (152, 92), (163, 116), (167, 134), (160, 140), (62, 140), (56, 128), (60, 100), (66, 78)]], ROBE, 20, True, -0.02)
    for f in ([(140, 82), (150, 104), (156, 134)], [(130, 92), (140, 114), (142, 138)], [(152, 104), (160, 120), (164, 136)]):
        a.fold([L(p) for p in f], back, ROBE, 1.6)
    cx, cy = L((92, 104))
    belly = grown(a, cx, cy, 30 + swell, 28 + swell, VEST, bias=0.06)
    # 저고리가 배를 다 덮지 못해 배꼽이 나왔다
    u = (a.xx - a.at(cx, cy)[0]) / (30 + swell)
    hem = a.at(cx, cy)[1] + 9 - swell * 0.8 - 5 * np.clip(1 - u**2, 0, 1) ** 0.5
    bare = belly & (a.yy > hem)
    a.swap(bare, VEST, [ROSE[1], ROSE[2], SKIN[3], SKIN[3], GLOW])
    a.fill(belly & (np.abs(a.yy - hem) < 1), DIRT[2])
    a.fill(belly & (a.yy - hem > 1) & (a.yy - hem < 2.6), ROSE[2])
    a.fill(belly & (hem - a.yy > 1) & (hem - a.yy < 2), WHITE)
    nx, ny = L((88, 121))
    a.line([(nx - 2, ny - 1), (nx, ny + 1), (nx + 2, ny - 1)], ROSE[0])
    a.line([(nx - 1, ny + 2), (nx + 2, ny + 1)], GLOW)
    # 배에 팽팽하게 당겨 생긴 주름
    for p, q, r in (((92, 80), (78, 84), (66, 94)), ((94, 81), (108, 86), (118, 96)), ((92, 84), (86, 92), (74, 100)), ((98, 84), (106, 94), (118, 104))):
        a.fold([L(p), L(q), L(r)], belly & ~bare, VEST, 0.9)
    # 앞섶이 배 양옆으로 갈라졌다
    right = slab(a, [L(p) for p in [(106, 64), (124, 68), (134, 84), (138, 108), (134, 134), (120, 138), (118, 122), (121, 106), (118, 90), (108, 78)]], ROBE, 10, True, 0.02)
    a.fold([L(p) for p in [(120, 78), (128, 98), (127, 132)]], right, ROBE, 1.4)
    slab(a, [L(p) for p in [(78, 66), (72, 76), (65, 92), (62, 108), (66, 126), (62, 134), (56, 126), (56, 106), (60, 88), (68, 72)]], ROBE, 6, True, 0.1)
    # 흰 동정
    part(a, [L(p) for p in [(104, 64), (112, 78), (119, 92)]], [2.8, 2.6, 1.8], [IV[2], IV[3], WHITE], 0.1)
    part(a, [L(p) for p in [(80, 66), (74, 76), (67, 90)]], [2.6, 2.4, 1.6], [IV[2], IV[3], WHITE], 0.1)


@np.errstate(all="ignore")
def lotpig(name: str) -> Big:
    a = Rig(KW, KH)
    b = 1 if name == "breathe" else 0
    lean = {"strike": 22, "hurt": -7, "ready": -3, "cast": 0}.get(name, 0)
    swell = {"breathe": 2, "gulp": 1.6}.get(name, 0)
    if name == "hurt":
        spoon(a, (138, 104), (156, 58))
    torso(a, swell, lean)
    lap(a, b)
    tie(a, 95 - lean * 0.75, 84 - b, 3 * b + (6 if name == "strike" else 0))

    def lean_spoon(dy: float = 0, sw: float = 0) -> None:
        """가까운 손에 쥐고 어깨에 기댄 숟가락"""
        sleeve(a, [(118, 72), (132, 76), (146, 92), (154, 110), (150, 126), (140, 126), (132, 110), (122, 94)], ROBE, [[(130, 84), (140, 100), (145, 122)], [(140, 90), (149, 106), (149, 120)]], ((133, 104), (140, 124)))
        spoon(a, (125, 124), (149 + sw, 56 + dy))
        trotter(a, 134, 103 + dy, 160)

    if name in ("idle", "breathe", "gulp"):
        # ---- 배를 쓰다듬는 먼 손
        hx, hy = (78 + 5 * b, 107 - 3 * b)
        if name != "gulp":
            sleeve(a, [(70, 78), (60, 88), (54, 104), (56, 122), (66, 122), (74, 113), (75, 100), (76, 88)], ROBE, [[(64, 90), (60, 104), (62, 118)]], ((74, 99 - b), (71, 117 - b)))
            trotter(a, hx, hy, -14 + 20 * b)
        pig_head(a, 84, 56 + 2.4 * b, 0, {"gulp": "round", "breathe": "bliss"}.get(name, "smile"), "stuffed" if name == "gulp" else "smile", 3 * b, 0, name == "gulp")
        lean_spoon(b, 3 * b)
        if name == "gulp":
            # 막대를 문 채 입을 틀어막는다. 하나만 물면 궐련으로 보인다
            lot(a, 73, 80, 20, -103, RED[1:], 1.5)
            lot(a, 73, 80, 24, -78, RED[1:], 1.5)
            sleeve(a, [(74, 90), (64, 94), (52, 107), (47, 118), (56, 121), (66, 115), (75, 104)], ROBE, [[(66, 97), (58, 107), (52, 117)]], ((69, 93), (56, 98)))
            trotter(a, 65, 91, 70)
    elif name == "ready":
        pig_head(a, 87, 57, 4, "keen", "smirk", -3, 0)
        spoon(a, (138, 88), (149, 44))
        # 걷어붙인 팔
        part(a, [(134, 92), (148, 86), (145, 70)], [8, 7, 5.4], PINK, 0.06)
        sleeve(a, [(118, 72), (130, 72), (140, 80), (145, 92), (138, 101), (126, 100), (118, 90)], ROBE, [[(134, 78), (138, 88), (134, 99)], [(127, 78), (131, 88), (127, 98)]])
        part(a, [(141, 78), (147, 87), (140, 101)], [2.6, 3, 2.6], [IV[2], IV[3], WHITE], 0.1)
        trotter(a, 144, 67, 130)
        sleeve(a, [(70, 78), (62, 86), (62, 102), (74, 112), (98, 112), (116, 106), (112, 93), (92, 94), (78, 90)], ROBE, [[(74, 90), (84, 102), (104, 104)]], ((112, 92), (117, 108)))
        trotter(a, 122, 98, 14)
    elif name == "strike":
        # 상을 내려친다. 점괘통과 그릇이 튀어 오른다
        pig_head(a, 68, 62, -14, "keen", "laugh", -8, -4)
        soban(a, 32, 118)
        king_jar(a, 13, 88, 14, [(-3, 16, -20), (3, 17, 26), (0, 22, 2)])
        bowl(a, 13, 40, -34)
        spoon(a, (98, 92), (47, 108), 1)
        sleeve(a, [(104, 74), (118, 84), (122, 102), (112, 116), (94, 114), (80, 108), (84, 92)], ROBE, [[(110, 86), (106, 102), (94, 109)], [(98, 86), (94, 98), (87, 105)]], ((82, 91), (79, 110)))
        trotter(a, 73, 100, 200)
    elif name == "cast":
        pig_head(a, 90, 57, 6, "smile", "laugh", -4, 0)
        sleeve(a, [(74, 80), (64, 84), (52, 96), (52, 112), (64, 112), (76, 100), (80, 90)], ROBE, [[(66, 90), (60, 102), (60, 110)]], ((60, 82), (48, 95)))
        king_jar(a, 42, 88, -14, [(-3.4, 24, -36), (3.4, 24, 36), (-1.8, 32, -17), (1.8, 32, 17), (0, 27, 1)])
        trotter(a, 50, 84, 130)
        lean_spoon(2, 4)
    else:
        pig_head(a, 92, 58, 11, "ouch", "wail", -8, 13)
        sleeve(a, [(118, 74), (134, 78), (150, 84), (158, 96), (152, 110), (138, 104), (124, 96)], ROBE, [[(130, 84), (142, 92), (148, 104)]], ((150, 82), (160, 98)))
        trotter(a, 159, 86, 60)
        sleeve(a, [(76, 78), (62, 80), (46, 82), (40, 94), (46, 108), (60, 104), (74, 96)], ROBE, [[(66, 84), (54, 92), (50, 104)]], ((46, 80), (38, 94)))
        trotter(a, 38, 83, 120)
    # ---- 앞에 놓인 소반
    if name == "hurt":
        soban(a, 32, 113)
        king_jar(a, 50, 106, -76, [(-3, 10, -10), (3, 13, 8), (0, 17, 0)])
    elif name != "strike":
        soban(a, 32, 113)
        # 상 끝의 빈 그릇은 먼저 다녀간 손님의 것이다
        bowl(a, 16, 112)
        if name != "cast":
            j = 2 if b else 0
            king_jar(a, 39, 113.4, 0, [(x, ln + (j if i % 2 else -j * 0.4), d) for i, (x, ln, d) in enumerate(CALM_LOTS)])
    plug(a, 6)
    a = finish(a, KFOOT)
    if name == "breathe":
        streak(a, [[(58, 70), (54, 67)], [(57, 75), (52, 75)]])
    elif name == "ready":
        streak(a, [[(170, 12), (173, 8)], [(130, 30), (126, 26)], [(171, 34), (174, 36)], [(133, 50), (128, 49)]])
    elif name == "strike":
        streak(a, [[(100, 30), (112, 40), (120, 54)], [(108, 24), (121, 36), (129, 52)]])
        streak(a, [[(4, 104), (8, 107)], [(2, 114), (6, 115)], [(48, 94), (50, 98)], [(38, 90), (38, 95)]], BRASS[3])
    elif name == "cast":
        for x, y, d in ((13, 22, -24), (47, 13, 14)):
            over(a, lambda c, x=x, y=y, d=d: lot(c, x, y + 8, 14, d, RED[1:], 1.4))
        streak(a, [[(56, 40), (60, 36)], [(60, 52), (65, 50)], [(20, 80), (15, 82)], [(24, 90), (20, 94)]], BRASS[3])
    elif name == "hurt":
        over(a, lambda c: bowl(c, 15, 84, 38))
        for x, y, d in ((8, 58, 24), (44, 60, -62)):
            over(a, lambda c, x=x, y=y, d=d: lot(c, x, y, 15, d, RED[1:], 1.4))
        star(a, 58, 30, n=2)
        star(a, 170, 40, n=2)
    elif name == "gulp":
        over(a, lambda c: c.cv.grid(126, 30,["..k..", "..w..", ".wbw.", "wbbbw", "wbbbb", ".bbb."], {"k": BLUE[3], "w": WHITE, "b": BLUE[4]}))
        streak(a, [[(120, 60), (124, 58)], [(121, 66), (126, 66)], [(120, 72), (124, 74)]])
    return a


def boot(a: Rig, x: float, y: float, rot: float) -> None:
    """발바닥이 이쪽을 보는 버선. (x, y)는 뒤꿈치"""
    a.push(rot, (0, 0), (x, y))
    m = slab(a, [(-6, -3), (-8, -12), (-9, -20), (-6, -25), (-1, -22), (6, -14), (8, -5), (6, 2), (-2, 3)], [IV[1], IV[2], IV[3], WHITE], 7, True, 0.12)
    a.line([(-6, -19), (-3, -12), (-3, -4)], IV[2], m)
    a.pop()


def full_pig(name: str) -> Big:
    """둘째 모습. 떡국을 끝없이 들이켜고 벌렁 누웠다. 배가 산더미다"""
    a = Rig(KW, KH)
    b, hurt = name == "breathe", name == "hurt"
    rx, ry = (42, 43) if b else (46, 34) if hurt else (42.6, 38.4)
    cx, cy = 74, 141 - ry
    top = cy - ry
    # 배 너머로 치켜든 숟가락. 누워서도 놓지 않는다
    sx, sy = (-5, 4) if hurt else (3 * b, -2 * b)
    spoon(a, (110, 96), (115 + sx, 46 + sy), 0.86)
    part(a, [(118, 90), (117, 78), (112, 68)], [7, 7, 6], ROBE, -0.1)
    trotter(a, 113 + sx * 0.5, 63 + sy, 100)
    # 바닥에 펼쳐진 도포
    r = slab(a, [(38, 136), (50, 126), (100, 120), (150, 110), (166, 118), (173, 132), (170, 141), (100, 142), (40, 142)], ROBE, 10, True, -0.02)
    for f in ([(150, 118), (160, 128), (164, 139)], [(140, 122), (146, 132), (146, 140)]):
        a.fold(f, r, ROBE, 1.5)
    # 두 다리
    k = 6 if hurt else 0
    a.push(0, (0, 0), (-9, 0))
    part(a, [(66, 124), (44, 120 - k), (30, 121 - k * 1.6)], [12, 9, 6.6], BAJI, -0.06)
    part(a, [(30.6, 114 - k * 1.6), (29, 128 - k * 1.6)], [1.7, 1.7], RED[1:], 0.1)
    boot(a, 21, 122 - k * 1.6, -8 - k * 2 + b * 4)
    leg = part(a, [(70, 132), (52, 131 - k * 0.4), (40, 132 - k * 0.8)], [11, 9.4, 7], BAJI, 0.06)
    a.fold([(56, 122), (52, 131), (55, 139)], leg, BAJI, 1.2)
    a.pop()
    # 산더미 같은 맨배. 바지춤이 밀려 내려가고 저고리가 말려 올라갔다
    belly = grown(a, cx, cy, rx, ry, [ROSE[1], ROSE[2], SKIN[3], GLOW], bias=0.1)
    a.ell(cx - rx * 0.4, cy - ry * 0.66, rx * 0.12, ry * 0.05, [WHITE], rot=-32, clip=belly)
    waist = belly & (a.xx < 42 + (a.yy - 100) * 0.18 + 5 * np.sin((a.yy - 90) / 16))
    a.swap(waist, PINK, BAJI)
    edge = belly & ~waist & (np.roll(waist, 1, 1) | np.roll(waist, 2, 1) | np.roll(waist, 3, 1))
    a.fill(edge, RED[2])
    a.fill(edge & np.roll(waist, 1, 1), RED[3])
    a.fill(belly & ~waist & ~edge & np.roll(edge, 1, 1), RED[0])
    vest = belly & (a.xx > cx + rx * 0.56 - (a.yy - cy) * 0.1)
    a.swap(vest, PINK, VEST[:4])
    a.fill(vest & ~np.roll(vest, 1, 1), DIRT[2])
    # 배꼽
    nx, ny = cx - 6, cy - ry * 0.42
    a.ell(nx, ny, 3, 2.2, [ROSE[0]], clip=belly)
    a.ell(nx + 0.6, ny + 0.8, 2, 1.3, [ROSE[1]], clip=belly)
    a.line([(nx - 5, ny + 4), (nx, ny + 5), (nx + 5, ny + 4)], ROSE[2], belly)
    if hurt:
        for d in (8, 14):
            a.line([tuple(p) for p in [(nx - d, ny - 4), (nx - d - 1, ny + 3), (nx - d + 3, ny + 9)]], ROSE[1], belly)
            a.line([tuple(p) for p in [(nx + d, ny - 4), (nx + d + 1, ny + 3), (nx + d - 3, ny + 9)]], ROSE[1], belly)
    a.push(0, (0, 0), (-9, 0))
    part(a, [(40.6, 124.6 - k * 0.8), (39.4, 139 - k * 0.8)], [1.8, 1.8], RED[1:], 0.1)
    boot(a, 30, 137 - k * 0.8, -4 - k * 2 + b * 3)
    # 풀어진 도포 끈
    for pts in ([(110, 100), (100, 110), (96, 122)], [(112, 102), (106, 114), (107, 127)]):
        part(a, pts, [1.4] * 3, RED[1:], 0.1)
        x, y = pts[-1]
        part(a, [(x, y), (x + 0.6, y + 7)], [2.1, 3.2], RED[1:], 0.1)
        blob(a, x, y, 2.6, 2.1, GOLD, bias=0.1)
    a.pop()
    if hurt:
        pig_head(a, 134, 90, 8, "ouch", "wail", -8, 14)
    else:
        pig_head(a, 134, 89 + b, 15, "bliss", "snore", 4 - b * 3, 4)
    # 배를 쓰다듬는 손
    a.push(0, (0, 0), (0, -7 if hurt else -2 * b))
    sleeve(a, [(152, 127), (131, 125), (113, 117), (103, 120), (105, 130), (120, 138), (152, 141 + 2 * b)], ROBE, [[(115, 122), (121, 131), (136, 135)], [(125, 124), (134, 130), (146, 131)]], ((112, 116), (103, 127)))
    trotter(a, 100, 117, 165 if not hurt else 130)
    a.pop()
    if not hurt:
        # 배 위에 올려 둔 빈 그릇이 숨에 따라 오르내린다
        bowl(a, cx - 3, top + 2, 2 - 6 * b)
    plug(a, 6)
    a = finish(a, KFOOT)
    if hurt:
        over(a, lambda c: bowl(c, 66, 50, 34))
        streak(a, [[(32, 92), (27, 87)], [(41, 80), (37, 74)], [(57, 68), (55, 62)], [(88, 68), (90, 62)]])
        star(a, 14, 72, n=2)
        star(a, 104, 20, n=2)
    else:
        x, y, rr = (105, 80, 6.4) if b else (108, 83, 4)
        over(a, lambda c: (c.ell(x, y, rr, rr, [BLUE[4], P["steel"][4], WHITE], bias=0.2), c.stamp(x - rr * 0.4, y - rr * 0.4, [(0, 0), (1, 0), (0, 1)], WHITE)))
    return a


# ================================================================ 기운의 아이콘
def charm() -> Cv:
    """떡이 수북이 담긴 커다란 나무 주걱. 24x24"""
    a = Rig(24, 24)
    wood = [DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
    part(a, [(12, 13), (17, 18), (21, 21.4)], [2.8, 1.7, 2.1], wood, 0.2)
    m = blob(a, 9.4, 12, 8, 5.4, wood, rot=14, bias=0.1)
    a.line([(4, 15), (9, 16), (13, 16)], DIRT[4], m)
    # 절편은 한 장씩 갈라 보여야 달걀이나 얼음과자로 보이지 않는다
    tiles: list[tuple[int, int, Ramp, str]] = [
        (1, 7, RICE, HEAL[2]), (9, 7, [HEAL[1], HEAL[2], HEAL[3], WHITE], HEAL[1]), (5, 2, [ROSE[1], ROSE[2], GLOW, WHITE], ROSE[1]),
    ]
    a.cv.rect(1, 6, 15, 6, INK)
    for x, y, c, dot in tiles:
        rows = ["wwwwwwm", "wwdwdwm", "wwwwwmm", "mmmmmml"]
        a.cv.grid(x, y, rows, {"w": c[2], "m": c[1], "l": c[0], "d": dot})
        a.cv.px(x, y, c[3])
    return finish(a, 23).cv


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "piggybank": piggybank,
    "piggybank+1": lambda f: piggybank(f, True),
    "luckybag": luckybag,
    "luckybag+1": lambda f: luckybag(f, 1),
    "luckybag+2": lambda f: luckybag(f, 2),
    "lotjar": lotjar,
    "ricesieve": ricesieve,
}


def black(im: Image.Image) -> Image.Image:
    px = np.array(im)
    px[px[:, :, 3] > 0] = rgba(INK)
    return Image.fromarray(px, "RGBA")


def mob_pages(to: Path, small: Image.Image) -> None:
    light, dark = "#606c3c", "#30281f"
    to.mkdir(parents=True, exist_ok=True)
    for name, r0, r1 in (("pig", 0, 2), ("bag", 2, 5), ("tool", 5, 7)):
        part_ = small.crop((0, r0 * FH, small.width, r1 * FH))
        flat(part_, 6 if r1 - r0 == 2 else 5, light).convert("RGB").save(to / f"{name}.png")
    page = Image.new("RGBA", (small.width * 5 + 20, small.height * 2 + 10), rgba(dark))
    page.paste(flat(small, 2, dark), (0, 0))
    page.paste(flat(small, 1, light), (small.width * 2 + 10, 0))
    page.paste(flat(black(small), 2, light), (small.width * 3 + 20, 0))
    page.convert("RGB").save(to / "small.png")


def king_pages(to: Path, big: Image.Image) -> None:
    light, dark = "#606c3c", "#30281f"
    for r, cols in enumerate(COLS):
        for s in range(0, len(cols), 3):
            flat(big.crop((s * KW, r * KH, min(len(cols), s + 3) * KW, r * KH + KH)), 3, dark if r else light).convert("RGB").save(to / f"king_{r}_{s}.png")


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """밝은 바탕과 어두운 바탕, 1배, 검은 윤곽을 한 장에 모은다"""
    light, dark = "#606c3c", "#30281f"
    page = Image.new("RGBA", (big.width * 2, small.height * 4 + big.height * 3 + 20), rgba(dark))
    page.paste(flat(small, 4, light), (0, 0))
    x = small.width * 4 + 10
    page.paste(flat(small, 3, dark), (x, 0))
    y = small.height * 3 + 10
    page.paste(flat(small, 1, light), (x, y))
    page.paste(flat(black(small), 1, light), (x + small.width + 10, y))
    x += small.width * 3 + 10
    page.paste(flat(icon, 8, light), (x, 0))
    page.paste(flat(icon, 8, dark), (x, 202))
    page.paste(flat(icon, 1, light), (x + 200, 0))
    y = small.height * 4 + 10
    page.paste(flat(big, 2, light), (0, y))
    page.paste(flat(big, 1, dark), (0, y + big.height * 2 + 10))
    page.paste(flat(black(big), 1, light), (big.width, y + big.height * 2 + 10))
    page.convert("RGB").save(to / "all.png")


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    kings = [[(full_pig(n) if r else lotpig(n)).cv for n in cols] for r, cols in enumerate(COLS)]
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet(kings, KW, KH), charm().im
    if "--preview" in sys.argv:
        to = Path(sys.argv[sys.argv.index("--preview") + 1])
        mob_pages(to, small)
        king_pages(to, big)
        gallery(to, small, big, icon)
    for n, row in mobs.items():
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, FOOT, 6 if f == 3 else 0)
    for r, cols in enumerate(COLS):
        for n, cv in zip(cols, kings[r]):
            inspect(f"lotpig {r} {n}", cv, KFOOT)
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(kings[0][0].im)[:, :, 3])[0].min())
    save(small, "mobs_fortuneyard.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_lotpig.png", {
        "fw": KW, "fh": KH, "ox": OX, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })


if __name__ == "__main__":
    main()
