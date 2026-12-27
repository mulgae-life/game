"""물레방앗간의 몹 넷(우렁이, 물맴이, 방앗간 나귀, 방아깨비)과 왕 물레방아 수달, 노리개.

실행: python3 tools/art/den_watermill.py [--preview 폴더]
결과: public/assets/mobs_watermill.png/json(48x48, 다섯 칸씩 다섯 줄. 다섯째 줄은 장대를 짚고 뜬 방아깨비),
      boss_millotter.png/json(160x144, 한 줄)
모두 왼쪽을 본다. 발바닥 외곽선은 몹 y=45, 왕 y=141.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from mob_kit import WHITE, Pt, Ramp, face, paint, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
DIRT, PAPER, IV, BRASS, ROCK = P["dirt"], P["paper"], P["ivory"], P["brass"], P["rock"]
RED, ROSE, STEEL, SKIN = P["red"], P["rose"], P["steel"], P["skin"]
FOX, LACQ, BLUE, HAIR, FIRE = P["fox"], P["lacquer"], P["blue"], P["hair"], P["fire"]
LEAF, PURPLE, NIGHT, WATER, HEAL = P["leaf"], P["purple"], P["night"], P["water"], P["heal"]

FW = FH = 48
FOOT = 45  # 발바닥 외곽선이 놓이는 줄


# ================================================================ 함께 쓰는 붓
def mix(p: Pt, q: Pt, k: float) -> Pt:
    return (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)


def over(a: Big, draw: Callable[[Big], object]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Wide(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def streak(a: Big, lines: Sequence[Sequence[Pt]], c: str = WHITE) -> None:
    """외곽선 없는 움직임 선. 칸 가장자리 한 줄은 비운다"""
    inside = (a.xx > 0) & (a.xx < a.w - 1) & (a.yy > 0) & (a.yy < a.h - 1)
    for ln in lines:
        a.line(ln, c, inside)


def spark(a: Big, x: int, y: int, c: str = BRASS[3]) -> None:
    a.cv.dots([(x, y - 1), (x - 1, y), (x, y), (x + 1, y), (x, y + 1)], c)


def drop(a: Big, x: int, y: int) -> None:
    """물방울"""
    a.cv.grid(x, y, [".k..", "kbk.", "kwbk", "kbbk", ".kk."], {"k": INK, "b": BLUE[4], "w": WHITE})


def local(a: Big, x: float, y: float) -> tuple[np.ndarray, np.ndarray]:
    """화면의 점마다 (x, y)를 원점으로 한 자세 안의 자리"""
    x0, y0 = a.at(x, y)
    c, s = math.cos(a.ang), math.sin(a.ang)
    dx, dy = a.xx - x0, a.yy - y0
    return c * dx + s * dy, -s * dx + c * dy


def steam(a: Big, puffs: Sequence[tuple[float, float, float]]) -> None:
    """몽글몽글한 김"""
    for x, y, r in puffs:
        over(a, lambda c, x=x, y=y, r=r: c.ell(x, y, r, r * 0.9, [IV[2], IV[3], WHITE], bias=0.1))


# ================================================================ 우렁이
POT = [HAIR[0], STEEL[0], STEEL[1], STEEL[2]]
# 살구빛이면 사람 살로 보인다. 진짜 우렁이의 올리브빛을 쓴다
MEAT = [P["grass"][4], P["grass"][5], PAPER[2], PAPER[3]]
LINEN = [IV[1], IV[2], IV[3], WHITE]
# 눈의 테가 먹빛이면 눈동자와 붙어 안경으로 보인다. 위 눈꺼풀만 먹으로 긋는다
SNAIL_C = {"k": INK, "o": P["grass"][5], "w": WHITE, "r": RED[3], "m": RED[0], "t": ROSE[2]}

# 들킬까 봐 곁눈질하는 수줍은 얼굴
SNAIL = [
    ".kkkk..kkkk.",
    "owwwwoowwwwo",
    "okkwwookkwwo",
    "okkwwookkwwo",
    ".owwo..owwo.",
    "rr........rr",
    "rrr..kk..rrr",
]
SNAIL_BLINK = [
    "............",
    ".kkk....kkk.",
    "k...k..k...k",
    "............",
    "rr........rr",
    "rrr.k..k.rrr",
    ".....kk.....",
]
# 시치미를 떼고 먼 산을 본다
SNAIL_HIDE = [
    ".kkkk..kkkk.",
    "owwkkoowwkko",
    "owwkkoowwkko",
    "owwwwoowwwwo",
    ".oooo..oooo.",
    "rr...kk...rr",
    "rrr.k..k.rrr",
    ".....kk.....",
]
SNAIL_HIT = [
    "kk........kk",
    ".kkkk..kkkk.",
    "owwwwoowwwwo",
    "okkwwookkwwo",
    "okkwwookkwwo",
    ".oooo..oooo.",
    "rr..kkkk..rr",
    "rr.kmttmk.rr",
    "....kkkk....",
]
SNAIL_OUCH = [
    "kk........kk",
    "..kk....kk..",
    "kk........kk",
    "............",
    "rr.kkkkkk.rr",
    "rr.kmmmmk.rr",
    "...kmttmk...",
    "....kkkk....",
]


def pot(a: Big, x: float, y: float, rot: float = 0, lid: float = 0) -> None:
    """무쇠솥 껍데기. (x, y)는 솥전 가운데. lid는 뚜껑이 들린 높이"""
    a.pose(rot, (x, y))
    m = a.ell(x, y + 1.6, 12.4, 11.4, POT, sep=INK, full=True, bias=0.02)
    # 솥이지만 달팽이집이라 배에 소용돌이가 있다
    s = [(x + math.cos(t) * r, y + 7.4 + math.sin(t) * r * 0.54) for t, r in zip(np.linspace(0.5, 0.5 + math.pi * 3.2, 80), np.linspace(8.2, 1.4, 80))]
    a.line(s, STEEL[3], m)
    if lid:
        # 들린 틈으로 흰 밥이 보인다
        a.ell(x, y - 3 - lid * 0.4, 9.4, 3 + lid * 0.5, [IV[2], IV[3], WHITE], sep=INK, full=True)
    a.limb([(x - 13.4, y - 1), (x, y + 0.6), (x + 13.4, y - 1)], [1.5, 1.9, 1.5], [STEEL[0], STEEL[1], STEEL[2], STEEL[3]], sep=INK, full=True, bias=0.06)
    d = a.puff(a.shape([(x - 11.4, y - 2.6 - lid), (x - 9, y - 6.6 - lid), (x, y - 9 - lid), (x + 9, y - 6.6 - lid), (x + 11.4, y - 2.6 - lid), (x, y - 1.4 - lid)]), POT, 5, sep=INK, full=True, bias=0.08)
    a.line([(x - 8, y - 4.6 - lid), (x, y - 3.4 - lid), (x + 8, y - 4.6 - lid)], HAIR[0], d)
    a.ell(x, y - 10.4 - lid, 2.8, 2, [STEEL[0], STEEL[1], STEEL[3]], sep=INK, full=True)
    a.pose()


def tray(a: Big, x: float, y: float, rot: float = 0, food: bool = True) -> None:
    """작은 밥상. (x, y)는 상판 가운데"""
    a.pose(rot, (x, y))
    for s in (-1, 1):
        a.limb([(x + s * 5.4, y + 1), (x + s * 6.4, y + 4), (x + s * 5.4, y + 7)], [1, 1, 1.1], [LACQ[1], LACQ[2], LACQ[3]], sep=INK, full=True)
    a.limb([(x - 7, y), (x + 7, y)], [1.5, 1.5], [LACQ[2], LACQ[3], LACQ[4], FOX[2]], sep=INK, full=True, bias=0.1)
    if food:
        # 고봉밥과 국
        a.ell(x - 3.4, y - 5.6, 3, 3.4, [IV[2], IV[3], WHITE], sep=INK, full=True, bias=0.2)
        a.poly([(x - 7, y - 4), (x, y - 4), (x - 1.4, y - 1.4), (x - 5.6, y - 1.4)], BLUE[4], sep=INK, full=True)
        a.line([(x - 6, y - 3), (x - 1, y - 3)], BLUE[2])
        a.poly([(x + 2, y - 3), (x + 7, y - 3), (x + 6, y - 1.4), (x + 3, y - 1.4)], BRASS[2], sep=INK, full=True)
        a.line([(x + 3, y - 4), (x + 6, y - 4)], RED[2])
    a.pose()


def snail_head(a: Big, x: float, y: float, rows: Sequence[str], feel: tuple[Pt, Pt], bow: float = 0) -> None:
    """머릿수건을 쓴 머리. feel은 더듬이 끝의 자리"""
    for i, (dx, dy) in enumerate(feel):
        r = (x + (-3 if i == 0 else 3.4), y - 7)
        t = (r[0] + dx, r[1] + dy)
        a.limb([r, (mix(r, t, 0.5)[0], mix(r, t, 0.5)[1] - 0.6), t], [1.4, 1.1, 0.9], MEAT[:3], sep=INK, full=True, bias=0.1)
        a.ell(*t, 2, 1.9, MEAT, sep=INK, full=True, bias=0.1)
    # 뒤로 묶은 수건 자락
    a.limb([(x + 7, y - 3), (x + 10.4, y - 1 + bow), (x + 11, y + 4 + bow)], [1.6, 2, 1.2], LINEN, sep=INK, full=True)
    a.ell(x, y, 7.8, 7.2, MEAT, sep=INK, full=True, bias=0.42)
    a.puff(a.shape([(x - 8.6, y - 2), (x - 7.4, y - 6.4), (x - 1, y - 9.6), (x + 6, y - 7.6), (x + 9, y - 1.6), (x + 6, y - 2.4), (x, y - 4.4), (x - 5, y - 3.6)]), LINEN, 4, sep=INK, full=True, bias=0.1)
    face(a, x - 0.8, y + 1.6, rows, SNAIL_C)


def mitt(a: Big, x: float, y: float) -> None:
    a.ell(x, y, 1.9, 1.8, MEAT[1:], sep=INK, full=True)


def slime(a: Big, head: Pt) -> None:
    """목. 솥보다 먼저 그린다"""
    hx, hy = head
    # 솥 밑으로 삐져나온 발. 앞뒤로 이어져야 앉은 사람이 아니라 기는 우렁이로 보인다
    a.limb([(46, 38.6), (43.6, 42), (36, 42), (24, 41), (hx + 1, 41.6), (hx - 7, 43.4)], [0.7, 1.8, 3.4, 4, 3.6, 1.2], MEAT, sep=INK, full=True, bias=0.1)
    a.limb([(24, 39), (hx + 5, 37), (hx + 1, hy + 4)], [4.6, 4.8, 5], MEAT, bias=0.1)
    for u in range(int(hx) - 5, 43, 5):
        # 물결치는 발의 가장자리
        a.px([(u, 43), (u + 1, 43), (u + 2, 44)], MEAT[0])


def pondsnail(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        slime(a, (15, 23 + b))
        pot(a, 31, 28, 0, b * 2.4)
        snail_head(a, 15.4, 22 + b * 1.6, SNAIL_BLINK if b else SNAIL, ((-3 - b * 3, -6 + b * 3), (3 + b * 3, -6 + b * 3)), b)
        tray(a, 9, 36 + b)
        mitt(a, 2.6, 37 + b)
        a.limb([(19, 33 + b), (18.4, 36 + b), (15.6, 37 + b)], [1.6, 1.5, 1.6], MEAT[:3], sep=INK, full=True)
    elif f == 2:
        # 밥상을 솥 뒤로 휙 감춘다. 삐져나온 줄은 모른다
        a.limb([(20, 32), (27, 20), (33, 17)], [1.7, 1.6, 1.7], MEAT[:3], sep=INK, full=True)
        tray(a, 38, 13, 14)
        slime(a, (13, 25))
        pot(a, 30, 29)
        mitt(a, 31.4, 15)
        snail_head(a, 14, 24, SNAIL_HIDE, ((-6, -3), (3, -8)), 0)
        a.limb([(14, 34), (9, 35), (7, 32)], [1.6, 1.5, 1.7], MEAT[1:], sep=INK, full=True)
    elif f == 3:
        slime(a, (16, 25))
        pot(a, 32, 27.6, 9, 2.4)
        snail_head(a, 19, 21, SNAIL_HIT, ((2, -7), (7, -5)), -2)
        # 밥풀 묻은 나무 주걱으로 톡
        a.limb([(20, 32), (15, 35), (12, 32)], [1.8, 1.7, 1.8], MEAT[:3], sep=INK, full=True)
        a.limb([(15, 34), (8, 28)], [1.2, 1.2], DIRT[2:5], sep=INK, full=True)
        a.limb([(8, 28), (5.6, 24), (4, 20)], [2, 3, 2.6], DIRT[2:], sep=INK, full=True, bias=0.08)
        a.cv.dots([(4, 20), (5, 21), (3, 22), (6, 24), (4, 24)], WHITE)
        mitt(a, 12.4, 32.6)
    else:
        # 제가 차린 밥을 뒤집어썼다
        slime(a, (17, 27))
        pot(a, 32, 29, 6, 1)
        snail_head(a, 16, 26, SNAIL_OUCH, ((-6, 2), (8, 0)), 1)
        a.ell(15.4, 17.6, 6.4, 2.8, [IV[2], IV[3], WHITE], sep=INK, full=True, bias=0.2)
        a.poly([(10.4, 16), (12, 10.6), (19, 10.6), (20.6, 16)], BLUE[4], sep=INK, full=True)
        a.line([(11.6, 14), (19.4, 14)], BLUE[2])
        a.line([(13, 9.6), (18, 9.6)], BLUE[3])
        a.limb([(12, 35), (6, 34), (4, 29)], [1.6, 1.5, 1.8], MEAT[1:], sep=INK, full=True)
    plug(a, 2)
    a = finish(a, FOOT)
    if f in (0, 1):
        steam(a, ((31, 14, 2.6), (35, 8.4, 3), (31, 3.4, 1.8)) if f == 0 else ((34, 11, 2.4), (29.6, 6, 2.8), (34, 2.8, 1.4)))
    elif f == 2:
        streak(a, [[(26, 11), (25, 8)], [(47, 20), (45, 22)], [(29, 6), (28, 3)]])
        drop(a, 0, 20)
    elif f == 3:
        steam(a, ((40, 14, 3), (45, 8, 1.8)))
        streak(a, [[(1, 32), (4, 35)], [(5, 13), (9, 11), (13, 11)], [(1, 15), (2, 13)]], BRASS[3])
    else:
        a.cv.dots([(6, 20), (24, 12), (26, 15), (8, 14), (23, 17), (5, 24)], WHITE)
        steam(a, ((38, 14, 2.8), (43, 9, 2)))
        spark(a, 29, 7)
    return a


# ================================================================ 물맴이
SHINE = [NIGHT[1], BLUE[1], BLUE[2], BLUE[3]]
PADDLE = [FOX[0], FOX[1], FOX[2], FOX[3]]
CORD = [PAPER[0], PAPER[2], PAPER[3]]
# 색동 줄의 밝은 색과 그늘진 색
RAINBOW = ((RED[2], RED[1]), (BRASS[3], BRASS[2]), (HEAL[1], HEAL[0]), (IV[3], IV[2]), (PURPLE[2], PURPLE[1]), (FIRE[2], FOX[1]))
TOP_C = {"k": INK, "w": WHITE, "m": RED[0], "t": ROSE[2], "r": ROSE[2]}

TOP_FACE = [
    ".kkkkk...kkkkk.",
    "kwwwwwk.kwwwwwk",
    "kwkkkwk.kwkkkwk",
    "kwkwkwk.kwkwkwk",
    "kwkwwwk.kwkwwwk",
    "kwwkkwk.kwwkkwk",
    ".kkkkk...kkkkk.",
    "r..kwwwwwwwk..r",
    "....kkkkkkk....",
]
# 반 바퀴 돌아간 소용돌이
TOP_TURN = [
    ".kkkkk...kkkkk.",
    "kwkkwwk.kwkkwwk",
    "kwwwkwk.kwwwkwk",
    "kwkwkwk.kwkwkwk",
    "kwkkkwk.kwkkkwk",
    "kwwwwwk.kwwwwwk",
    ".kkkkk...kkkkk.",
    "r...kkkkkkk...r",
    "....kmtttmk....",
    ".....kkkkk.....",
]
TOP_MAD = [
    "kkkk.......kkkk",
    "kwwkkk...kkkwwk",
    "kwwwwwk.kwwwwwk",
    "kwkkkwk.kwkkkwk",
    "kwkwkwk.kwkwkwk",
    "kwwkkwk.kwwkkwk",
    ".kkkkk...kkkkk.",
    "...kkkkkkkkk...",
    "...kwkwkwkwk...",
    "...kkkkkkkkk...",
]
TOP_OUCH = [
    ".kkkkk...kkkkk.",
    "kwwwwwk.kwwwwwk",
    "kkwwwkk.kkwwwkk",
    "kwkwkwk.kwkwkwk",
    "kwwkwwk.kwwkwwk",
    "kwkwkwk.kwkwkwk",
    "kkwwwkk.kkwwwkk",
    ".kkkkk...kkkkk.",
    "....kkkkkkk....",
    "...kmmtttmmk...",
    "....kktttkk....",
    "......kkk......",
]


def spinner(a: Big, x: float, y: float, rot: float, rows: Sequence[str], phase: int = 0, wound: int = 1, squash: float = 0, cord: float = 13.4) -> None:
    """팽이 몸. (x, y)는 뾰족한 밑 끝, cord는 밑 끝에서 맨 위 끈까지의 높이"""
    a.pose(rot, (x, y))
    k = squash
    m = a.puff(a.shape([(x, y - 26 + k), (x + 7.6, y - 24.4 + k), (x + 12.4, y - 20 + k), (x + 14, y - 15 + k * 0.5), (x + 11, y - 10), (x + 5, y - 4.4), (x + 1.4, y), (x - 1.4, y), (x - 5, y - 4.4), (x - 11, y - 10), (x - 14, y - 15 + k * 0.5), (x - 12.4, y - 20 + k), (x - 7.6, y - 24.4 + k)]), SHINE, 9, sep=INK, full=True, bias=0.06)
    u, v = local(a, x, y)
    # 줄은 둥근 몸을 따라 아래로 휜다
    w = v - 2 + (u / 12) ** 2 * 3 + 14
    for i in range(6):
        hit = m & (w > i * 2.6) & (w <= (i + 1) * 2.6) & (v > -cord - 3)
        lit, dim = RAINBOW[(i + phase) % 6]
        paint(a, hit, lit)
        paint(a, hit & (u > 3.4 - i * 0.5), dim)
    paint(a, m & (v > -2.4), STEEL[2])
    paint(a, m & (v > -2.4) & (u < 0), STEEL[4])
    # 등딱지가 갈라진 금과 윤기
    a.line([(x + 1, y - 26 + k), (x + 3, y - 23.6 + k)], NIGHT[0], m)
    a.line([(x - 8, y - 22 + k), (x - 5, y - 24 + k)], WHITE, m)
    # 허리에 감은 팽이채의 끈
    for j in range(wound):
        t = y - cord + j * 2.4
        r = float(np.interp(y - t + 1.8, (0, 4.4, 10, 15), (1.4, 5, 11, 14)))
        q = a.limb([(x - r, t - 1.8), (x, t + 1.2), (x + r, t - 1.8)], [0.9] * 3, CORD, sep=INK, full=True)
        a.line([(x - r * 0.4, t), (x - r * 0.3, t + 1.4)], PAPER[0], q)
        a.line([(x + r * 0.4, t), (x + r * 0.5, t + 1)], PAPER[0], q)
    cx, cy = a.at(x - 1.6, y - 18.6 + k)
    a.pose()
    face(a, cx, cy, rows, TOP_C)
    a.pose(rot, (x, y))


def oar(a: Big, pts: Sequence[Pt]) -> None:
    """노처럼 납작한 다리"""
    a.limb(pts, [1.2] * (len(pts) - 1) + [2], PADDLE, sep=INK, full=True)


def ripple(a: Big, x: float, w: float) -> None:
    """발끝에 도는 물결"""
    a.ell(x, 43, w, 1.9, [WATER[2], WATER[3]], sep=None)
    a.line([(x - w * 0.6, 43), (x - w * 0.2, 44)], WATER[4])
    a.line([(x + w * 0.3, 42), (x + w * 0.6, 43)], WATER[4])


def lash(a: Big, p: Pt, q: Pt) -> None:
    """팽이채의 자루"""
    a.limb([p, q], [1.4, 1.2], [LACQ[2], LACQ[3], LACQ[4]], sep=INK, full=True)


def whirligig(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        s = 1 if f == 0 else -1
        x = 24
        rot = s * 11
        ripple(a, x, 9 + f * 3)
        a.pose(rot, (x, 44))
        for i in (-1, 1):
            a.limb([(x + i * 4, 20), (x + i * 6, 16), (x + i * 9, 15 + s * i)], [1, 1, 1.5], PADDLE, sep=INK, full=True)
        lash(a, (x + 10, 36), (x + 17, 23))
        spinner(a, x, 44, rot, TOP_TURN if f else TOP_FACE, f * 2)
        oar(a, [(x - 12, 30), (x - 16, 30 - s * 2), (x - 19, 27 - s * 3)])
        oar(a, [(x + 11, 32), (x + 15, 34 + s), (x + 18, 33 + s * 3)])
        a.pose()
    elif f == 2:
        ripple(a, 25, 13)
        for i in (-1, 1):
            a.limb([(25 + i * 4, 24), (25 + i * 7, 19), (25 + i * 11, 20)], [1, 1, 1.5], PADDLE, sep=INK, full=True)
        # 끈이 입을 가리지 않게 아래쪽 원뿔에 감는다
        # 다 덮으면 바구니로 보이므로 색동을 남긴다
        spinner(a, 25, 44, 0, TOP_MAD, 0, 2, 1, 10.4)
        # 채를 높이 들고 끈을 잡아당겨 칭칭 감는다
        lash(a, (9, 20), (3, 7))
        a.limb([(4, 6), (14, 4), (30, 7), (43, 18), (43, 29), (35, 34)], [0.9] * 6, CORD, sep=INK, full=True)
        oar(a, [(13, 30), (9, 26), (8, 19)])
        oar(a, [(36, 31), (41, 30), (42, 26)])
    elif f == 3:
        # 옆으로 누울 듯 기울어 온몸으로 들이받는다
        ripple(a, 31, 14)
        a.pose(-34, (31, 43))
        a.limb([(41, 30), (47, 33), (52, 27)], [0.9] * 3, CORD, sep=INK, full=True)
        lash(a, (40, 31), (47, 22))
        for i in (-1, 1):
            a.limb([(31 + i * 4, 20), (32 + i * 6, 13), (36 + i * 7, 11)], [1, 1, 1.5], PADDLE, sep=INK, full=True)
        spinner(a, 31, 43, -34, TOP_MAD, 3)
        oar(a, [(20, 30), (16, 28), (13.4, 24)])
        oar(a, [(43, 28), (47, 26), (49, 23)])
        a.pose()
    else:
        # 다 돌고 자빠졌다. 밑 끝과 테두리가 땅에 닿는 기울기라야 넘어진 팽이로 보인다
        for q in ([(31, 26), (36, 20), (41, 22)], [(34, 31), (40, 30), (43.6, 34)]):
            a.limb(q, [1, 1, 1.6], PADDLE, sep=INK, full=True)
        spinner(a, 9, 42.4, 50, TOP_OUCH, 1)
        a.pose()
        oar(a, [(14, 22), (10, 18), (5, 20)])
        oar(a, [(22, 18), (20, 12), (24, 8)])
        a.limb([(28, 41), (32, 43), (35, 40), (38, 43)], [0.9] * 4, CORD, sep=INK, full=True)
        lash(a, (37, 43), (45.4, 43))
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 0:
        streak(a, [[(3, 34), (5, 38), (10, 41)], [(44, 18), (42, 14)]])
    elif f == 1:
        streak(a, [[(45, 34), (43, 38), (38, 41)], [(4, 18), (6, 14)]])
    elif f == 2:
        streak(a, [[(46, 38), (44, 41)], [(3, 36), (5, 40)]])
    elif f == 3:
        # 색동 빛깔이 꼬리를 끈다
        for i, c in enumerate((RED[2], BRASS[3], HEAL[1], WHITE)):
            streak(a, [[(38 + i % 2, 28 + i * 3), (46, 27 + i * 3)]], c)
        drop(a, 2, 38)
        drop(a, 9, 40)
    else:
        spark(a, 11, 10)
        spark(a, 34, 11)
        spark(a, 43, 14)
    return a


# ================================================================ 방앗간 나귀
HIDE = [ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
HIDE_FAR = [ROCK[1], ROCK[2], ROCK[3]]
NOSE = [IV[1], IV[2], IV[3], WHITE]
MANE = [HAIR[0], HAIR[1], HAIR[2]]
STRAW = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
ASS_C = {"k": INK, "o": ROCK[2], "w": WHITE, "l": ROCK[5]}

# 눈꺼풀이 반쯤 내려온 심드렁한 눈
ASS = [
    "olllloollllo",
    "kkkkkkkkkkkk",
    "owwwwoowwwwo",
    "okkwwookkwwo",
    "okkwwookkwwo",
    ".oooo..oooo.",
]
ASS_BLINK = [
    ".oooo..oooo.",
    "olllloollllo",
    "olllloollllo",
    "olllloollllo",
    "kkkkkkkkkkkk",
    "............",
]
ASS_MAD = [
    "kkk......kkk",
    "okkkk..kkkko",
    "owwwkkkkwwwo",
    "okkwwookkwwo",
    "okkwwookkwwo",
    ".oooo..oooo.",
]
ASS_OUCH = [
    ".llll...llll.",
    "kklll...lllkk",
    "llkkl...lkkll",
    "lllkk...kklll",
    "llkkl...lkkll",
    "kklll...lllkk",
]
# 눈가리개. 감은 눈을 수놓은 헝겊이라야 물안경으로 보이지 않는다
MASK_C = {"k": INK, "B": WHITE, "b": BLUE[4], "d": BLUE[3]}
MASK = [
    "..kkkkkkkkkkkkk..",
    ".kBBBBbbbbbbbbbk.",
    "kBkbbbkbbbkbbbkdk",
    "kbbkkkbbbbbkkkbdk",
    "kbbkbkbbkbbkbkddk",
    ".kbbbbdk.kbbbddk.",
    "..kkkkk...kkkkk..",
]


def ear(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    """긴 귀. 끝이 검다"""
    m = a.limb(pts, [2, 2.8, 0.9], HIDE_FAR if far else HIDE, sep=INK, full=True, tip=(MANE, 0.8))
    if not far:
        a.limb([mix(pts[0], pts[1], 0.4), pts[1], mix(pts[1], pts[2], 0.5)], [0.9, 1.3, 0.7], ROSE[:2], clip=m)


def shank(a: Big, pts: Sequence[Pt], far: bool = False, hoof: Pt | None = None) -> None:
    """다리와 발굽. hoof는 발굽이 향하는 쪽"""
    n = len(pts)
    a.limb(pts, [3.2, 2.4, 2][:n], HIDE_FAR if far else HIDE, sep=INK, full=True)
    x, y = pts[-1]
    dx, dy = hoof or (-0.6, 2)
    a.limb([(x, y), (x + dx, y + dy)], [2.3, 2.7], MANE if far else [HAIR[0], HAIR[1], HAIR[2], HAIR[3]], sep=INK, full=True)


def carrot(a: Big, x: float, y: float, rot: float = 0) -> None:
    a.pose(rot, (x, y))
    for dx in (-2.4, 2.4, 0):
        a.limb([(x, y), (x + dx, y - 3.4)], [1, 0.7], LEAF[2:], sep=INK, full=True)
    m = a.limb([(x, y + 1), (x, y + 4), (x, y + 9)], [2.3, 2.1, 0.6], [FOX[1], FIRE[2], FOX[2], FOX[3]], sep=INK, full=True, bias=0.1)
    a.line([(x, y + 3), (x + 2, y + 3)], FOX[1], m)
    a.line([(x - 2, y + 5), (x, y + 5)], FOX[1], m)
    a.pose()


def rod(a: Big, pts: Sequence[Pt], hang: Pt, rot: float = 0) -> None:
    """이마 앞에 당근을 매단 낚싯대"""
    a.limb(pts, [1.1] * (len(pts) - 1) + [0.7], DIRT[2:5], sep=INK, full=True)
    a.line([pts[-1], hang], WHITE)
    carrot(a, hang[0], hang[1], rot)


def dangle(a: Big, tip: Pt, hang: Pt, rot: float = 0) -> None:
    """귀가 당근을 가리지 않게 맨 나중에 다시 얹는다"""
    a.line([tip, hang], WHITE)
    over(a, lambda c: carrot(c, hang[0], hang[1], rot))


def donkey_head(a: Big, x: float, y: float, rows: Sequence[str], mouth: str = "shut", rot: float = 0, blind: float = 0, ears: Sequence[Sequence[Pt]] = ()) -> None:
    """(x, y)는 이마 가운데. blind는 눈가리개가 내려온 정도, ears는 머리에 대한 자리(먼 귀, 가까운 귀)"""
    a.pose(rot, (x, y))
    ear(a, [(x + p[0], y + p[1]) for p in ears[0]])
    a.ell(x, y, 7.8, 7.6, HIDE, sep=INK, full=True, bias=0.04)
    ear(a, [(x + p[0], y + p[1]) for p in ears[1]])
    # 두 귀 사이의 앞머리
    a.limb([(x + 2.6, y - 7), (x, y - 9), (x - 2.4, y - 7.6)], [1.8, 1.7, 0.7], MANE, sep=INK, full=True)
    a.limb([(x - 1, y + 2), (x - 5, y + 6)], [6, 5.4], HIDE)
    y0, y = y, y + 1.6
    jaw = {"shut": 0, "puff": 0, "bray": 4.4, "ouch": 3.4}[mouth]
    if jaw:
        a.ell(x - 4.4, y + 8.6 + jaw, 4.8, 3, NOSE[:3], sep=INK, full=True)
        a.poly([(x - 10, y + 8), (x + 0.6, y + 8), (x - 0.6, y + 8.6 + jaw), (x - 8, y + 8.6 + jaw)], RED[0], sep=INK, full=True)
        a.ell(x - 4, y + 8.6 + jaw, 3, 1.4, [ROSE[1], ROSE[2]])
    a.ell(x - 5.6, y + 6.6, 6.4 + (1 if mouth == "puff" else 0), 4.8, NOSE, sep=INK, full=True, bias=0.08)
    a.stamp(x - 9, y + 5, [(0, 0), (0, 1)], INK)
    a.stamp(x - 5, y + 5, [(0, 0), (0, 1)], INK)
    if jaw:
        a.stamp(x - 7, y + 10.4, [(i, j) for i in (0, 1, 3, 4) for j in (0, 1)], WHITE)
        a.stamp(x - 7, y + 10.4, [(2, 0), (2, 1)], INK)
    elif mouth == "puff":
        a.line([(x - 9, y + 9), (x - 6, y + 8), (x - 3, y + 9)], INK)
    else:
        a.line([(x - 9.4, y + 8.4), (x - 5, y + 9.4), (x - 0.6, y + 7.6)], INK)
        a.stamp(x - 7.4, y + 9.6, [(0, 0), (1, 0), (0, 1), (1, 1)], WHITE)
    y, b = y0, blind
    q = a.at(x - 1, y - 0.4)
    a.pose()
    face(a, *q, rows, ASS_C)
    a.pose(rot, (x, y))
    # 이마로 밀어 올린 눈가리개와 뒤통수로 도는 끈
    a.limb([(x + 4, y - 5 + b), (x + 7.8, y - 2.6 + b)], [0.9] * 2, BLUE[1:3], sep=INK, full=True)
    q = a.at(x - 1, y - 6 + b)
    a.pose()
    face(a, *q, MASK, MASK_C)


def yoke(a: Big, pts: Sequence[Pt], ropes: Sequence[Sequence[Pt]]) -> None:
    """짚으로 튼 목걸이와 뒤로 넘긴 맷돌 줄"""
    for r in ropes:
        m = a.limb(r, [1.1] * len(r), STRAW, sep=INK, full=True)
        paint(a, m & ((a.xx + a.yy) % 4 == 0), DIRT[2])
    m = a.limb(pts, [2.5] * len(pts), STRAW, sep=INK, full=True)
    paint(a, m & ((a.xx - a.yy) % 4 == 0), PAPER[0])


EARS = (((-2, -6), (-3, -12), (-1, -18.6)), ((5, -5), (9.6, -10), (11.6, -17)))


def donkey(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        rod(a, [(27, 24 + b), (25, 9), (14, 2.4), (4.6 + b * 3, 4)], (4.6 + b * 4, 11 + b), b * -14)
        a.limb([(36, 27), (42.6, 25 - b), (45 - b, 30 - b * 3), (44 + b, 35 - b * 7)], [1.8, 1.4, 1.2, 1.8], HIDE_FAR, sep=INK, full=True, tip=(MANE, 0.6))
        shank(a, [(24, 34), (23.4, 38), (23, 42)], True)
        shank(a, [(34, 34), (34, 38), (33, 42)], True)
        a.limb([(24, 31 + b * 0.6), (30, 32 + b * 0.6), (34.6, 31)], [7.4, 7, 7.2], HIDE, sep=INK, full=True, bias=0.02)
        a.limb([(24, 28), (19, 23 + b)], [6.4, 6], HIDE, sep=None)
        shank(a, [(20.6, 35), (19.4, 39), (18.6, 42)])
        shank(a, [(38, 34), (39.4, 38.6), (38.6, 42)])
        yoke(a, [(27, 20 + b), (27.6, 28 + b), (22, 35 + b), (17, 35 + b)], [[(27, 30 + b), (34, 31.4 + b), (41, 30.4)]])
        ears = EARS if not b else (((-2, -6), (-5, -11), (-5, -17)), ((5, -5), (11, -8), (16, -11)))
        donkey_head(a, 16.6, 20.6 + b * 1.4, ASS_BLINK if b else ASS, ears=ears)
        dangle(a, (4.6 + b * 3, 4), (4.6 + b, 11 + b), b * -18)
    elif f == 2:
        # 엉덩이를 깔고 앉아 앞발로 버틴다
        rod(a, [(31, 24), (31, 9), (20, 3), (8.6, 4)], (6, 10), 10)
        a.limb([(41, 40), (45, 39), (46, 34)], [1.6, 1.3, 1.8], HIDE_FAR, sep=INK, full=True, tip=(MANE, 0.6))
        shank(a, [(27, 34), (20, 38), (14, 40)], True, (-1.6, 1.4))
        a.limb([(27, 29), (33, 35), (35, 37)], [7, 8.4, 8.2], HIDE, sep=INK, full=True)
        shank(a, [(36, 40), (28, 41), (24, 41)], False, (-1.8, 0.8))
        shank(a, [(25, 33), (18, 38), (11, 41)], False, (-1.6, 1.2))
        yoke(a, [(32, 23), (32, 29), (27, 34), (22, 34)], [[(32, 29), (38, 26), (45, 24)]])
        donkey_head(a, 21, 21, ASS_MAD, "puff", ears=(((-1, -6), (2, -12), (7, -18)), ((5, -5), (12, -8), (18, -11))))
    elif f == 3:
        # 돌아서서 뒷발질. 고개를 돌려 맞았는지 본다
        a.limb([(21, 19), (22, 12), (18, 9), (16, 4)], [1.6, 1.3, 1.4, 2], HIDE_FAR, sep=INK, full=True, tip=(MANE, 0.6))
        shank(a, [(22, 23), (14, 18), (7, 15)], True, (-2.4, -0.6))
        shank(a, [(39, 33), (42, 38), (43, 42)], True)
        a.limb([(22, 24), (29, 28), (37, 31)], [7.6, 7.2, 7], HIDE, sep=INK, full=True, bias=0.02)
        shank(a, [(20, 27), (12, 27), (5, 27)], False, (-2.4, 0))
        shank(a, [(35, 34), (35, 39), (34.4, 42)])
        rod(a, [(43, 27), (46, 14), (40, 4), (29, 2.4)], (27, 6), 0)
        a.limb([(38, 28), (39, 20)], [6, 5.4], HIDE)
        yoke(a, [(32, 26), (36, 30), (42, 29), (45, 25)], [[(34, 29), (26, 27), (18, 21)]])
        donkey_head(a, 38, 18, ASS_MAD, "bray", ears=(((-2, -6), (-3, -10), (-3, -15.6)), ((4, -5), (6.4, -9), (7, -15.6))))
        dangle(a, (29, 2.4), (27, 6), 0)
    else:
        # 네 다리가 풀리고 눈가리개가 흘러내렸다
        rod(a, [(30, 26), (33, 12), (25, 5), (15, 4)], (10, 6), 40)
        a.limb([(41, 32), (45, 28), (43, 22)], [1.6, 1.3, 2], HIDE_FAR, sep=INK, full=True, tip=(MANE, 0.6))
        shank(a, [(24, 37), (17, 40), (10, 42)], True, (-1.6, 1))
        shank(a, [(36, 37), (32, 41), (28, 42)], True)
        a.limb([(25, 34), (32, 35), (38, 34)], [7, 6.8, 7.2], HIDE, sep=INK, full=True)
        shank(a, [(23, 38), (20, 41), (19, 42)])
        shank(a, [(40, 37), (43, 40), (44, 42)], False, (0.4, 2))
        yoke(a, [(29, 26), (29, 32), (24, 37), (19, 37)], [[(29, 32), (37, 30), (45, 33)]])
        donkey_head(a, 19, 24, ASS_OUCH, "ouch", 8, -1, ears=(((-1, -6), (-1, -12), (4, -17)), ((5, -5), (11, -9), (17, -3))))
        dangle(a, (15, 4), (10, 6), 40)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(4, 36), (1, 34)], [(5, 32), (3, 29)], [(38, 15), (41, 12)], [(42, 19), (45, 18)]])
    elif f == 3:
        streak(a, [[(1, 8), (4, 10)], [(8, 7), (9, 10)], [(1, 35), (4, 32)], [(9, 34), (8, 37)]], BRASS[3])
        streak(a, [[(10, 22), (16, 23)], [(9, 32), (16, 33)]])
    elif f == 4:
        spark(a, 3, 16)
        spark(a, 40, 13)
        drop(a, 2, 24)
    return a


# ================================================================ 방아깨비
HOP = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
HOP_FAR = [LEAF[0], LEAF[1], LEAF[2]]
VEST = [IV[1], IV[2], IV[3], WHITE]
BLADE = [ROSE[0], ROSE[1], ROSE[2]]
HOP_C = {"k": INK, "o": LEAF[0], "w": WHITE, "m": RED[0], "t": ROSE[2], "g": LEAF[4], "r": RED[3]}

HOP_FACE = [
    ".kkkk.kkk.",
    "owwwwowwwo",
    "okkwwokkwo",
    "okkwwokkwo",
    ".owwo.owo.",
    "r.k....k..",
    "...kkkk...",
]
HOP_BLINK = [
    "..........",
    ".gggg.ggg.",
    "gggggggggg",
    "kggggkgggk",
    ".kkkk.kkk.",
    "r.k....k..",
    "...kkkk...",
]
HOP_MAD = [
    "kkk....kk.",
    "owkkk.kkko",
    "owwwwowwwo",
    "okkwwokkwo",
    ".oooo.ooo.",
    "..kkkkkk..",
    "..kwkwkk..",
]
HOP_DOWN = [
    ".kkkk.kkk.",
    "owwwwowwwo",
    "owwwwowwwo",
    "okkwwokkwo",
    ".oooo.ooo.",
    "r.kkkkkk..",
    "...kmtk...",
    "....kk....",
]
HOP_YELL = [
    "kk.....kk.",
    "owkkk.kkko",
    "owwwwowwwo",
    "okkwwokkwo",
    ".oooo.ooo.",
    "..kkkkkk..",
    "..kmmttk..",
    "...kkkk...",
]
HOP_OUCH = [
    "kkgg.ggkk",
    "gkkg.gkkg",
    "ggkk.kkgg",
    "gkkg.gkkg",
    "kkgg.ggkk",
    ".kkkkkkk.",
    ".kmmmmmk.",
    ".kmtttmk.",
    "..kkkkk..",
]


def cone(a: Big, p: Pt, deg: float, rows: Sequence[str], fan: float = 14, ln: float = 18, at: float = 0.34) -> None:
    """송곳처럼 긴 머리와 끝에 달린 납작한 더듬이. p는 목"""
    t = polar(p, deg, ln)
    for s in (-1, 1):
        d = deg + s * fan
        a.limb([polar(t, deg, -1), polar(t, d, 4), polar(polar(t, d, 4), d + s * 16, 4.6)], [0.9, 1.4, 0.6], BLADE, sep=INK, full=True)
    a.limb([p, polar(p, deg, ln * 0.5), t], [5.2, 4.4, 1.3], HOP, sep=INK, full=True, bias=0.06)
    face(a, *polar(p, deg, ln * at), rows, HOP_C)


def spring(a: Big, hip: Pt, knee: Pt, foot: Pt, far: bool = False, toe: float = -3.4) -> None:
    """몸의 두 배인 뒷다리"""
    c = HOP_FAR if far else HOP
    a.limb([knee, foot], [1.3, 1.1], c, sep=INK, full=True)
    a.limb([foot, (foot[0] + toe, foot[1] + (0.6 if abs(toe) > 2 else 2))], [1.2, 1.1], c, sep=INK, full=True)
    m = a.limb([hip, mix(hip, knee, 0.4), knee], [2.4, 3, 1.6], c, sep=INK, full=True)
    if not far:
        # 허벅지의 빗살무늬
        for k in (0.3, 0.5, 0.7):
            q = mix(hip, knee, k)
            a.line([(q[0] - 1.6, q[1] - 1), (q[0] + 1.6, q[1] + 1)], LEAF[1], m)


def torso(a: Big, neck: Pt, hip: Pt, tail: Pt) -> None:
    """마디 진 배와 흰 조끼, 가슴의 번호표"""
    m = a.limb([hip, mix(hip, tail, 0.5), tail], [3.2, 2.6, 0.7], HOP, sep=INK, full=True)
    for k in (0.4, 0.65):
        q = mix(hip, tail, k)
        a.line([(q[0] - 2, q[1] + 2), (q[0] + 2, q[1] - 2)], LEAF[1], m)
    v = a.limb([neck, mix(neck, hip, 0.5), hip], [4.2, 4.2, 3.8], VEST, sep=INK, full=True, bias=0.06)
    # 옆구리의 붉은 줄
    q0, q1 = mix(neck, hip, -0.2), mix(neck, hip, 1.4)
    a.line([(q0[0] + 3, q0[1]), (q1[0] + 3, q1[1])], RED[2], v)


def bib(a: Big, x: float, y: float) -> None:
    """글자 대신 무늬를 넣은 번호표"""
    a.grid(x - 3, y - 2, ["yyyyyy", "yrkkry", "ykrrky", "yrkkry", "yyyyyy"], {"y": BRASS[3], "r": RED[2], "k": FIRE[4]})


def pole(a: Big, pts: Sequence[Pt]) -> None:
    """붉은 띠를 감은 긴 대나무 장대"""
    m = a.limb(pts, [1.3] * len(pts), [BRASS[1], BRASS[2], BRASS[3]], sep=INK, full=True)
    s = spline(pts, 30)
    n = len(s)
    for k in (0, 0.04, 0.97, 1):
        x, y = s[int(k * (n - 1))]
        paint(a, m & (np.hypot(a.xx - x, a.yy - y) < 2.4), RED[2])
    for k in (0.3, 0.55, 0.8):
        x, y = s[int(k * (n - 1))]
        paint(a, m & (np.hypot(a.xx - x, a.yy - y) < 0.8), BRASS[0])


def reach(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    a.limb(pts, [1.3] * (len(pts) - 1) + [1.3], HOP_FAR if far else HOP[1:], sep=INK, full=True)
    a.ell(*pts[-1], 1.8, 1.7, HOP_FAR[1:] if far else HOP[1:], sep=INK, full=True, bias=0.1)


def longhopper(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        spring(a, (28, 37 + b * 0.5), (33 + b, 15 + b * 2), (30, 42.4), True)
        torso(a, (20, 24 + b * 1.4), (22.4, 36 + b * 0.6), (35, 41))
        spring(a, (28, 38 + b * 0.5), (43 + b, 16 + b * 2), (40, 42.4))
        pole(a, [(5.4, 2.6), (5.4, 43.4)])
        reach(a, [(19, 26 + b), (13, 26 + b), (6, 22 + b)], True)
        cone(a, (20, 21.4 + b * 1.6), 112 - b * 3, HOP_BLINK if b else HOP_FACE, 14 + b * 16)
        reach(a, [(23, 27 + b), (15, 30 + b), (6, 28 + b)])
        bib(a, 21.4, 35 + b * 0.6)
    elif f == 2:
        # 장대를 땅에 박고 무릎을 깊이 굽힌다
        spring(a, (30, 40), (35, 19), (28, 42.4), True)
        torso(a, (22, 30), (25, 38.6), (37, 41.6))
        spring(a, (31, 40.4), (45.4, 22), (39, 42.4))
        pole(a, [(13, 3), (8, 14), (6.4, 28), (6.4, 43.4)])
        reach(a, [(20, 32), (13, 31), (7, 27)], True)
        cone(a, (21, 28), 106, HOP_MAD, 6)
        reach(a, [(24, 33), (15, 36), (7, 33)])
        bib(a, 23.6, 39)
    elif f == 3:
        # 뛰어올라 장대째 내려찍는다
        spring(a, (34, 17), (43, 4), (45, 24), True, 1)
        torso(a, (25, 20), (33, 17), (42, 17))
        spring(a, (35, 19), (45, 11), (41, 32), False, 1)
        pole(a, [(34, 4), (20, 24), (4.6, 43.2)])
        reach(a, [(24, 23), (22, 28), (16.4, 28.6)], True)
        cone(a, (21, 19), 152, HOP_YELL, 26, 17, 0.36)
        reach(a, [(28, 21), (29, 15), (27, 13)])
        bib(a, 31, 19)
    else:
        # 제 다리에 제가 걸려 주저앉았다. 장대도 휘어 버렸다
        torso(a, (22, 30), (25, 39), (35, 41))
        spring(a, (25, 40), (12, 24), (4, 42), True)
        pole(a, [(42, 43.4), (45, 33), (41, 22), (45, 9)])
        cone(a, (22, 27), 78, HOP_OUCH, 40, 17)
        spring(a, (27, 40), (36, 26), (15, 40), False, -3)
        bib(a, 23, 33)
        reach(a, [(19, 30), (12, 24), (14, 16)])
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(28, 13), (30, 10)], [(40, 14), (43, 12)], [(2, 38), (1, 35)]])
    elif f == 3:
        streak(a, [[(1, 37), (3, 40)], [(9, 44), (13, 43)], [(9, 34), (7, 37)]], BRASS[3])
        streak(a, [[(24, 40), (28, 34)], [(31, 41), (34, 36)]])
    elif f == 4:
        spark(a, 8, 12)
        spark(a, 37, 7)
        spark(a, 35, 17)
    return a


def vault(f: int) -> Big:
    """장대를 짚고 하늘 높이 뜬 모습. 몸은 칸의 위쪽 절반에 있고 장대가 바닥에 닿는다"""
    a = Big(48, 48)
    if f in (0, 1):
        s = f * 2
        pole(a, [(23 + s, 9), (22.6 + s * 0.7, 26), (21, 43.4)])
        spring(a, (34 + s, 13), (41 + s * 0.6, 2.6 + f), (43, 20 + f * 3), True, 1)
        spring(a, (34 + s, 13), (44 + s * 0.4, 6 + f), (36 + s, 23 + f * 2), False, 1)
        torso(a, (25 + s, 13), (33 + s, 11.6), (39, 14 + f * 2))
        reach(a, [(28 + s, 16), (29 + s, 21), (24 + s, 23)], True)
        cone(a, (21.6 + s, 13), 186 + f * 5, HOP_BLINK if f else HOP_DOWN, 12 + f * 16, 13, 0.24)
        reach(a, [(25 + s, 16), (19 + s, 20), (22.6 + s, 18.6)])
        bib(a, 31 + s, 13)
    elif f == 2:
        # 활처럼 휜 장대 꼭대기에 웅크려 튕겨 나갈 채비를 한다
        pole(a, [(29, 14), (33, 24), (29, 34), (19, 43.4)])
        spring(a, (33, 19), (41, 6), (31, 22), True, -2)
        torso(a, (27, 14), (33, 19), (40, 23))
        spring(a, (33, 20), (44.6, 9), (34, 25), False, -2)
        reach(a, [(25, 17), (22, 22), (29, 19)], True)
        cone(a, (25, 13), 152, HOP_MAD, 6, 14, 0.24)
    elif f == 3:
        # 장대를 축으로 휙 돌아 두 발로 내려찬다
        pole(a, [(27, 14), (31, 28), (37, 43.4)])
        a.limb([(24, 20), (14, 19), (4, 27)], [2.6, 2.2, 1.2], HOP_FAR, sep=INK, full=True)
        a.limb([(4, 27), (2.6, 24)], [1.3, 1.2], HOP_FAR, sep=INK, full=True)
        torso(a, (34, 17), (25, 20), (24, 26))
        m = a.limb([(25, 21), (16, 24), (7, 32)], [2.8, 2.6, 1.3], HOP, sep=INK, full=True)
        for x in (21, 17, 13):
            a.line([(x, 20), (x - 1, 28)], LEAF[1], m)
        a.limb([(7, 32), (5, 29)], [1.4, 1.3], HOP, sep=INK, full=True)
        cone(a, (36, 16), 72, HOP_YELL, 30, 13, 0.24)
        reach(a, [(32, 20), (32, 24), (29.6, 23)])
        bib(a, 28, 18)
    else:
        # 장대가 휘청거려 온몸으로 끌어안았다
        spring(a, (24, 26), (14, 34), (6, 28), True, 1)
        torso(a, (24, 17), (25, 26), (20, 32))
        bib(a, 23, 26)
        pole(a, [(35, 3), (32, 12), (30, 21), (35, 32), (27, 43.4)])
        cone(a, (21, 17), 140, HOP_OUCH, 24, 13, 0.2)
        reach(a, [(25, 19), (31, 22), (35, 17)])
        reach(a, [(25, 22), (31, 25), (36, 22)])
        spring(a, (27, 28), (41, 24), (38, 35), False, -4)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 1:
        streak(a, [[(16, 28), (17, 32)], [(31, 30), (30, 34)]])
    elif f == 2:
        streak(a, [[(38, 28), (41, 31)], [(37, 33), (40, 37)], [(18, 30), (16, 33)]])
    elif f == 3:
        streak(a, [[(1, 20), (4, 18)], [(1, 33), (3, 36)], [(9, 35), (9, 38)]], BRASS[3])
        streak(a, [[(9, 14), (16, 11), (22, 11)], [(17, 32), (22, 28)]])
    elif f == 4:
        streak(a, [[(22, 38), (20, 41)], [(37, 39), (39, 42)], [(40, 8), (43, 6)], [(41, 12), (44, 12)]])
        spark(a, 25, 4)
        drop(a, 3, 19)
    return a


# ================================================================ 물레방아 수달
KW, KH, KFOOT = 160, 144, 141
COLS = ("idle", "breathe", "ready", "strike", "cast", "hurt", "fall")
HUB = (98, 98)  # 물레의 굴대
RIM = 41  # 물레의 반지름. 수달은 이 위를 밟는다
PELT = [DIRT[0], DIRT[1], SKIN[0], SKIN[1]]
PELT_FAR = [LACQ[0], DIRT[0], DIRT[1]]
FLOUR = [IV[1], IV[2], IV[3], WHITE]
BELLY = [PAPER[1], PAPER[2], PAPER[3], IV[3]]
OLDWOOD = [ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
MALLET = [DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
HAY = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
# 여섯 칸의 물받이. 칸마다 빛깔이 다르다
SCOOPS = (
    [RED[0], RED[1], RED[2], RED[3]],
    [BRASS[0], BRASS[1], BRASS[2], BRASS[3]],
    [HEAL[0], HEAL[0], HEAL[1], HEAL[2]],
    [BLUE[1], BLUE[2], BLUE[3], BLUE[4]],
    [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]],
    [IV[0], IV[1], IV[2], IV[3]],
)


class Wide(Big):
    """왕의 칸은 넓어 굽은 덩어리 하나를 온 칸에서 셈하면 오래 걸린다. 닿는 네모만 잘라 셈하고, 결과는 Big과 같다"""

    def limb(self, pts: Sequence[Pt], radii: Sequence[float], ramp: Ramp, sep: str | None = None, bias: float = 0, clip: np.ndarray | None = None, **kw: object) -> np.ndarray:
        q = [self.at(*p) for p in pts]
        # 곡선이 점 바깥으로 부푸는 몫까지 넉넉히 잡는다
        pad = max(radii) + 4 + 0.2 * max(math.hypot(u[0] - v[0], u[1] - v[1]) for u, v in zip(q, q[1:]))
        x0, y0 = max(0, int(min(p[0] for p in q) - pad)), max(0, int(min(p[1] for p in q) - pad))
        x1, y1 = min(self.w, int(max(p[0] for p in q) + pad) + 1), min(self.h, int(max(p[1] for p in q) + pad) + 1)
        full = np.zeros((self.h, self.w), bool)
        if x1 <= x0 or y1 <= y0:
            return full
        part = Big(x1 - x0, y1 - y0)
        part.cv.im = self.cv.im.crop((x0, y0, x1, y1))
        cut = None if clip is None else clip[y0:y1, x0:x1]
        full[y0:y1, x0:x1] = Big.limb(part, [(p[0] - x0, p[1] - y0) for p in q], radii, ramp, sep=sep, bias=bias, clip=cut, **kw)
        self.cv.im.paste(part.cv.im, (x0, y0))
        return full


def tread(x: float) -> float:
    """물레 위에서 x 자리의 높이"""
    return HUB[1] - math.sqrt(max(0, RIM**2 - (x - HUB[0]) ** 2))


# ---------------------------------------------------------------- 물레
def hoop(a: Big, c: Pt, r0: float, r1: float, turn: float, ramp: Ramp) -> None:
    """둥글게 휘어 이은 나무테. 바깥 모서리와 안쪽 모서리에 빛이 반대로 걸린다"""
    dx, dy = a.xx - c[0], a.yy - c[1]
    r = np.hypot(dx, dy)
    m = (r >= r0) & (r <= r1)
    a._sep(m, INK, True)
    lum = (-dx * 0.6 - dy * 0.8) / np.maximum(r, 1)
    k = (r - r0) / (r1 - r0)
    lum = np.where(k > 0.5, lum, -lum * 0.7)
    a._put(m, a._tidy(m, 1 + (lum > -0.35).astype(int) + (lum > 0.45).astype(int)), ramp)
    # 이음매와 못
    deg = (np.degrees(np.arctan2(-dy, dx)) - turn) % 30
    paint(a, m & (np.minimum(deg, 30 - deg) * np.pi / 180 * r < 0.6), ramp[0])
    for i in range(12):
        x, y = polar(c, turn + 5 + i * 30, (r0 + r1) / 2)
        a.px([(x, y)], ramp[0])


def scoop(a: Big, c: Pt, deg: float, ramp: Ramp, wet: bool) -> None:
    """테와 테 사이에 끼운 물받이 상자. 위로 트인 쪽에 물이 담긴다. 천 조각으로 보이지 않게 널과 쇠못을 넣고 모서리를 세운다"""
    dx, dy = a.xx - c[0], a.yy - c[1]
    r = np.hypot(dx, dy)
    off = (np.degrees(np.arctan2(-dy, dx)) - deg + 180) % 360 - 180
    m = (r > 25.4) & (r < RIM - 5.6) & (np.abs(off) * np.pi / 180 * r < 11.4)
    a._sep(m, INK, True)
    lum = (-dx * 0.6 - dy * 0.8) / np.maximum(r, 1)
    a._put(m, np.where(lum > -0.6, 2, 1), ramp)
    # 가운데 널의 금, 바깥 모서리의 빛, 안쪽 모서리의 그늘
    side = np.abs(off) * np.pi / 180 * r
    paint(a, m & (r > RIM - 7), ramp[3])
    paint(a, m & (r < 27), ramp[1])
    paint(a, m & (np.abs(r - 30.6) < 0.55) & (side < 8.4), ramp[0])
    paint(a, m & (side > 8.4) & (side < 9.2), ramp[0])
    for d in (17, -17):
        for q in (28.4, 33.4):
            a.px([polar(c, deg + d, q)], ramp[3])
    # 화면에서 위를 보는 모서리가 트여 물이 비친다
    if wet:
        hit = m & ((a.yy < np.where(m, a.yy, 999).min() + 3.4) if abs(math.sin(math.radians(deg))) < 0.8 else (r > RIM - 8.4) if math.sin(math.radians(deg)) > 0 else (r < 28.4))
        paint(a, hit, WATER[3])
        lip = hit & ~np.roll(hit, 1, 0)
        paint(a, lip, WATER[4])
        paint(a, m & ~hit & np.roll(hit, 1, 0), INK)


def wheel(a: Big, turn: float, wet: bool = True) -> None:
    """물레. turn만큼 시계 방향으로 돌았다"""
    c = HUB
    back = (c[0] + 5, c[1])
    dim = [ROCK[0], ROCK[0], ROCK[1], ROCK[2]]
    hoop(a, back, RIM - 5, RIM - 0.4, -turn, dim)
    hoop(a, back, 20, 24, -turn, dim)
    # 앞뒤 테를 잇는 발판
    for i in range(12):
        p, q = polar(c, -turn + 15 + i * 30, RIM - 2), polar(back, -turn + 15 + i * 30, RIM - 2)
        a.limb([p, q], [1.6, 1.6], OLDWOOD[1:4], sep=INK, full=True)
    for i, ramp in enumerate(SCOOPS):
        scoop(a, c, -turn + 30 + i * 60, ramp, wet)
    for i in range(6):
        d = -turn + i * 60
        a.limb([polar(c, d, 4), polar(c, d, RIM - 3)], [2.3, 2.3], OLDWOOD[1:], sep=INK, full=True)
    # 반지름이 딱 떨어지면 네 끝에 한 점씩 튀어나온다
    hoop(a, c, RIM - 5, RIM - 0.3, -turn, OLDWOOD[1:])
    hoop(a, c, 20, 24.6, -turn, OLDWOOD[1:])


def moss(a: Big, pts: Sequence[Pt]) -> None:
    for x, y in pts:
        a.ell(x, y, 3.4, 1.8, [LEAF[1], LEAF[2], LEAF[3]], sep=INK, full=True)
        a.px([(x - 1, y - 1)], LEAF[4])


def stand(a: Big, front: bool) -> None:
    """굴대를 받치는 버팀목과 물이 찬 돌확"""
    x, y = HUB
    for s in (-1, 1):
        o = 0 if front else 6
        a.limb([(x + o, y - 2), (x + o + s * 30, 138)], [3, 3.6], OLDWOOD[1:] if front else [ROCK[0], ROCK[1], ROCK[2]], sep=INK, full=True)
    if not front:
        return
    a.ell(x, y, 8, 8, OLDWOOD, sep=INK, full=True, bias=0.1)
    a.ell(x, y, 4.6, 4.6, STEEL[:4], sep=INK, full=True, bias=0.1)
    a.px([(x - 1, y - 2), (x - 2, y - 1)], STEEL[4])


def basin(a: Big) -> None:
    x = HUB[0]
    # 맨 아래 칸의 물받이까지 보이도록 낮게 앉힌다
    a.puff(a.shape([(x - 41, 134), (x + 45, 134), (x + 43, KFOOT + 2), (x - 39, KFOOT + 2)], False), [ROCK[1], ROCK[2], ROCK[3], ROCK[4]], 4, sep=INK, full=True, bias=0.1)
    a.limb([(x - 41, 134.6), (x + 45, 134.6)], [2, 2], [ROCK[2], ROCK[4], ROCK[5]], sep=INK, full=True, bias=0.1)
    a.limb([(x - 37, 133), (x + 41, 133)], [1.1, 1.1], [WATER[2], WATER[3]], sep=INK, full=True)
    for u in range(-35, 41, 11):
        a.line([(x + u, 132), (x + u + 5, 132)], WATER[4])
    # 돌을 쪼아 새긴 빗금
    for u in range(-32, 42, 9):
        a.line([(x + u, 140), (x + u + 2, 138)], ROCK[1])
        a.line([(x + u + 1, 140), (x + u + 3, 138)], ROCK[4])
    moss(a, [(x - 35, 136), (x - 29, 137), (x + 39, 136)])


# ---------------------------------------------------------------- 떡메
def mallet(a: Big, grip: Pt, top: Pt, k: float = 1.0) -> None:
    """자루 끝에 굵은 나무토막을 가로로 꿴 떡메. 치는 면에 떡이 묻었다"""
    d = math.degrees(math.atan2(-(top[1] - grip[1]), top[0] - grip[0]))
    a.limb([grip, top], [2, 2], [DIRT[1], DIRT[3], DIRT[4]], sep=INK, full=True)
    p, q = polar(top, d + 90, 11 * k), polar(top, d - 90, 11 * k)
    r = 6.6 * k
    # 옆면은 반듯하게 잘린 원기둥이다
    u = polar((0, 0), d, r)
    m = a.puff(a.shape([(p[0] + u[0], p[1] + u[1]), (q[0] + u[0], q[1] + u[1]), (q[0] - u[0], q[1] - u[1]), (p[0] - u[0], p[1] - u[1])], False), MALLET, 6 * k, sep=INK, full=True, bias=0.06)
    for e in (p, q):
        a.ell(e[0], e[1], r * 0.98, 3 * k, [DIRT[3], DIRT[4], DIRT[5]], rot=90 - d - 90, sep=INK, full=True, bias=0.2)
    for w in (-0.42, 0.42):
        c = mix(top, p, w)
        a.line([(c[0] + u[0], c[1] + u[1]), (c[0] - u[0], c[1] - u[1])], LACQ[2], m)
    e = p if p[1] > q[1] or p[0] < q[0] else q
    a.ell(e[0], e[1], r * 0.7, 2 * k, [IV[2], IV[3], WHITE], rot=-d, bias=0.3)


# ---------------------------------------------------------------- 수달
def foot(a: Big, x: float, y: float, rot: float = 0, far: bool = False) -> None:
    """물갈퀴 발. (x, y)는 뒤꿈치 위"""
    a.pose(rot, (x, y))
    c = PELT_FAR if far else PELT
    m = a.puff(a.shape([(x + 4, y - 2), (x + 4, y + 2.6), (x - 9, y + 2.6), (x - 10, y), (x - 5, y - 2.6)]), c, 3, sep=INK, full=True, bias=0.12)
    for u in (-7, -4):
        a.line([(x + u, y), (x + u - 1, y + 2)], c[0], m)
    a.pose()


def leg(a: Big, hip: Pt, knee: Pt, heel: Pt, rot: float = 0, far: bool = False, thigh: float = 7) -> None:
    a.limb([hip, knee, heel], [thigh, 5.4, 3.4], PELT_FAR if far else PELT, sep=INK, full=True)
    foot(a, *heel, rot, far)


def tuft(a: Big, x: float, y: float, rot: float = 0) -> None:
    """소매 없는 조끼의 어깨에서 팔 위로 뻗친 볏짚"""
    a.pose(rot, (x, y))
    for i, u in enumerate((-6, 6, -3.4, 3.4, 0)):
        a.limb([(x + u * 0.4, y - 4), (x + u * 0.8, y), (x + u, y + 5 - abs(u) * 0.3)], [1.8, 1.8, 0.7], HAY[1:] if i % 2 else HAY, sep=INK if i < 2 else HAY[0], full=True, bias=0.1)
    a.limb([(x - 5, y - 3), (x, y - 5), (x + 5, y - 3)], [1.7] * 3, [PAPER[0], PAPER[2], PAPER[3]], sep=INK, full=True)
    a.pose()


def hand(a: Big, x: float, y: float, degs: Sequence[float] = (), far: bool = False) -> None:
    """쌀가루 묻은 손. degs를 주면 손가락을 편다"""
    for d in degs:
        a.limb([(x, y), polar((x, y), d, 5.6)], [2.2, 1.6], FLOUR, sep=INK, full=True)
    a.ell(x, y, 4, 3.8, FLOUR, sep=INK, full=True, bias=-0.08 if far else 0.1)
    if not degs:
        for u in (-1.6, 1):
            a.line([(x + u, y - 1), (x + u, y + 2)], IV[1])


def arm(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    a.limb(pts, [5.2, 4.6, 3.8], PELT_FAR if far else PELT, sep=INK, full=True)


def tail(a: Big, pts: Sequence[Pt]) -> None:
    """뿌리가 굵고 끝이 가는 수달 꼬리"""
    m = a.limb(pts, np.linspace(7, 1.4, len(pts)).tolist(), PELT, sep=INK, full=True)
    s = spline(pts, 10)
    # 젖은 윤기
    a.line([(p[0] - 1, p[1] - 2) for p in s[4 : len(s) // 2]], SKIN[2], m)


def trunk(a: Big, x: float, y: float, rot: float = 0, sway: float = 0) -> None:
    """통통한 몸과 볏짚 조끼. (x, y)는 배 가운데"""
    a.pose(rot, (x, y))
    m = a.puff(a.shape([(x - 8, y - 14), (x + 6, y - 14), (x + 14, y - 5), (x + 15, y + 6), (x + 8, y + 13), (x - 6, y + 13), (x - 15, y + 6), (x - 14, y - 4)]), PELT, 9, sep=INK, full=True)
    b = a.ell(x - 6, y + 2, 10, 11, BELLY, clip=m, bias=0.1)
    a.line([(x - 9, y + 7), (x - 8, y + 8), (x - 7, y + 7)], PAPER[0], b)
    # 볏짚을 엮은 조끼. 끝이 들쭉날쭉하다
    v = a.shape([(x - 2, y - 15), (x + 7, y - 15), (x + 16, y - 5), (x + 17, y + 8), (x + 2, y + 8), (x + 1, y - 2)], False)
    w = a.shape([(x - 12, y - 14), (x - 7, y - 14), (x - 11, y - 2), (x - 12, y + 6), (x - 18, y + 5), (x - 16, y - 5)], False)
    for n, (mask, x0, x1, top) in enumerate(((w, -17, -11, -10), (v, 2, 18, -12))):
        mask &= m | (np.roll(m, 1, 1)) | (np.roll(m, -1, 1))
        a._sep(mask, INK, True)
        paint(a, mask, HAY[1])
        for i in range(int((x1 - x0) / 2.2) + 1):
            u = x0 + i * 2.2
            tip = (9 if n else 6) + (i * 5 % 4) * 1.2
            a.limb([(x + u * 0.6 + (2 if n else -3), y + top), (x + u * 0.96, y - 2), (x + u + sway, y + tip)], [1.5, 1.5, 0.6], HAY[(i % 2) :] if i % 3 else HAY[1:], sep=HAY[0], full=True, clip=None)
    # 어깨를 두른 새끼줄
    r = a.limb([(x - 13, y - 9), (x - 4, y - 14.6), (x + 5, y - 14.6), (x + 13, y - 9)], [2] * 4, [PAPER[0], PAPER[2], PAPER[3]], sep=INK, full=True)
    paint(a, r & ((a.xx + a.yy) % 4 == 0), DIRT[2])
    a.pose()


def otter_eye(a: Big, x: float, y: float, r: float, kind: str, s: int) -> None:
    """s는 바깥쪽. 왼쪽 눈은 -1"""
    if kind == "shut":
        for d in (0, 1):
            a.line([(x - r, y + 1 + d), (x - r * 0.4, y - 1 + d), (x + r * 0.4, y - 1 + d), (x + r, y + 1 + d)], INK)
        return
    if kind == "ouch":
        for d in (0, 1):
            a.line([(x + s * 3.4, y - 3 + d), (x - s * 2.6, y + d), (x + s * 3.4, y + 3 + d)], INK)
        return
    m = a.ell(x, y, r, r, [WHITE], sep=INK, full=True)
    if kind == "spin":
        # 작은 눈에 곡선으로 그은 소용돌이는 뭉개지므로 점으로 찍는다
        face(a, x, y, [".kkk.", "k...k", "k.k.k", "k.kk.", "k...."], {"k": INK})
        return
    p = 0.66 if kind == "glad" else 0.56
    a.ell(x - 0.8, y + 0.4, r * p, r * p + 0.3, [INK], clip=m)
    a.px([(x - 1.8, y - 1), (x - 1, y - 1), (x - 1.8, y)] if kind == "glad" else [(x - 1.8, y - 0.6)], WHITE)
    if kind == "mean":
        cut = y - r * 0.3 - (a.xx - x) * 0.4 * s
        paint(a, m & (a.yy < cut), PELT[2])
        paint(a, m & (np.abs(a.yy - cut) < 0.7), INK)


def otter(a: Big, x: float, y: float, rot: float = 0, eye: str = "glad", mouth: str = "grin") -> None:
    """(x, y)는 머리 가운데. 넓적한 정수리와 두툼한 수염 자리, 작은 귀라야 수달로 보인다"""
    a.pose(rot, (x, y))
    for u, v in ((-10, -9), (12, -8)):
        a.ell(x + u, y + v, 3.8, 3.6, PELT, sep=INK, full=True)
        a.ell(x + u, y + v + 0.4, 1.6, 1.5, [ROSE[0]])
    m = a.puff(a.shape([(x - 11, y - 9), (x, y - 12), (x + 10, y - 9), (x + 17, y - 1), (x + 17, y + 7), (x + 9, y + 12), (x - 8, y + 12), (x - 17, y + 7), (x - 16, y - 2)]), PELT, 9, sep=INK, full=True, bias=0.04)
    # 쌀가루를 뒤집어쓴 볼과 턱
    a.ell(x - 2, y + 8, 16, 7.6, FLOUR, clip=m, bias=0.05)
    # 정수리에 소복한 쌀가루. 넓게 덮으면 흰머리로 보이므로 한쪽에 조금만 얹고 나머지는 흩뿌린다
    a.puff(a.shape([(x - 3, y - 10.6), (x - 1, y - 13.6), (x + 3.4, y - 14.6), (x + 8, y - 12.4), (x + 9.6, y - 9), (x + 6, y - 9.6), (x + 3, y - 8)]), FLOUR, 3, sep=SKIN[0], full=True, bias=0.1)
    a.ell(x + 14, y - 1, 2.4, 2, FLOUR[1:], clip=m)
    a.px([(x - 7, y - 10), (x - 5, y - 9), (x - 9, y - 9), (x + 12, y - 5), (x + 10, y - 6), (x - 3, y - 7), (x + 15, y + 3)], IV[3])
    if mouth == "grin":
        q = a.puff(a.shape([(x - 15, y + 4), (x - 5, y + 7), (x + 11, y + 2), (x + 8, y + 8), (x + 1, y + 11), (x - 9, y + 11), (x - 14, y + 8)]), [RED[0]], 3, sep=INK, full=True)
        a.poly([(x - 13, y + 5), (x + 9, y + 5), (x + 6, y + 8), (x - 11, y + 8)], WHITE)
        a._sep(q, INK, True)
        for u in (-10, -6, -2, 2, 6):
            a.line([(x + u, y + 5), (x + u, y + 8)], IV[1], q)
    elif mouth == "grit":
        q = a.shape([(x - 14, y + 5), (x + 8, y + 4), (x + 8, y + 10), (x - 13, y + 11)], False)
        a._sep(q, INK, True)
        paint(a, q, WHITE)
        for u in (-10, -6, -2, 2, 6):
            a.line([(x + u, y + 4), (x + u, y + 11)], INK, q)
        a.line([(x - 14, y + 8), (x + 8, y + 7)], INK, q)
    else:
        w = 1 if mouth == "roar" else 0.8
        q = a.ell(x - 3, y + 9, 10 * w, 7 * w, [RED[0]], sep=INK, full=True)
        a.ell(x - 3, y + 13, 6.4 * w, 3.4 * w, [ROSE[1], ROSE[2]], clip=q)
        a.poly([(x - 8, y + 5), (x + 1, y + 5), (x + 1, y + 8), (x - 8, y + 8)], WHITE)
        a.line([(x - 3.6, y + 5), (x - 3.6, y + 8)], IV[1])
        if mouth == "tongue":
            a.limb([(x - 5, y + 11), (x - 8, y + 14), (x - 12, y + 14)], [2.6, 2.8, 2.4], [ROSE[1], ROSE[2]], sep=INK, full=True)
    # 두툼한 수염 자리
    for u, r in ((1.6, 6), (-9.6, 5.4)):
        a.ell(x + u, y + 2.4, r, 4.4, FLOUR, sep=IV[0], full=True, bias=0.1)
        for i, j in ((-1.6, 1), (1, 2), (2, 0)):
            a.px([(x + u + i, y + 2.4 + j)], IV[0])
    a.puff(a.shape([(x - 8.6, y - 2.4), (x - 4.6, y - 3.4), (x - 0.4, y - 2.4), (x - 2.4, y + 0.6), (x - 4.6, y + 1.6), (x - 7, y + 0.6)]), [HAIR[0], HAIR[1], HAIR[2]], 2.4, sep=INK, full=True, bias=0.04)
    a.px([(x - 7, y - 2), (x - 6, y - 2)], IV[2])
    l, r = a.at(x - 12, y - 4), a.at(x + 6.4, y - 4.6)
    a.pose()
    otter_eye(a, *l, 3.4, eye, -1)
    otter_eye(a, *r, 4.2, eye, 1)


def whisk(a: Big, x: float, y: float, rot: float = 0, droop: float = 0) -> None:
    """수염. 외곽선을 두른 뒤에 그어야 굵어지지 않는다"""
    a.pose(rot, (x, y))
    for s, u in ((-1, -14), (1, 7)):
        for i, dy in enumerate((-1.4, 1, 3.4)):
            streak(a, [[(x + u, y + 2 + dy), (x + u + s * 9, y + 1 + dy * 2.2 + droop)]], IV[2] if i % 2 else WHITE)
    a.pose()


def splash(a: Big) -> None:
    """물레가 뿌린 물. 물레를 타고 오른 한 줄기에서 세 갈래가 갈라져 나온다"""
    arms = (
        ([(60, 72), (48, 52), (30, 44), (14, 50), (7, 62)], (5, 6, 5.4, 3.6, 1)),
        ([(56, 92), (42, 76), (26, 74), (13, 84), (8, 98)], (6, 6.4, 5.6, 4, 1)),
        ([(58, 112), (46, 100), (32, 100), (20, 110), (17, 124)], (5, 5.6, 5, 3.6, 1)),
        # 큰 갈래 끝에서 갈라지는 작은 갈래
        ([(30, 44), (20, 38), (12, 38)], (3.4, 2.4, 0.8)),
        ([(26, 74), (16, 70), (7, 74)], (3.6, 2.6, 0.8)),
        ([(32, 100), (22, 96), (12, 104)], (3.4, 2.4, 0.8)),
        ([(62, 66), (55, 84), (54, 100), (61, 120)], (4, 5.4, 5.4, 3)),
    )

    def draw(c: Big) -> None:
        m = np.zeros((c.h, c.w), bool)
        for pts, rr in arms:
            m |= c.limb(pts, rr, [WHITE])
        c.puff(m, [WATER[2], WATER[3], WATER[4], P["foxfire"][3]], 5, bias=-0.04)
        # 결을 따라 흐르는 흰 물살
        for pts, _ in arms[:3]:
            s = spline(pts, 12)
            c.line([(p[0] + 1, p[1] - 2) for p in s[8:34]], WHITE, m)
            c.line([(p[0] + 1, p[1] + 2) for p in s[14:40]], WATER[3], m)

    over(a, draw)


def bead(a: Big, x: float, y: float, r: float) -> None:
    over(a, lambda c: (c.ell(x, y, r, r, [WATER[3], WATER[4], WHITE], bias=0.05)))


def whirl(a: Big, arcs: Sequence[tuple[float, float, float]], c: str = WHITE) -> None:
    """물레가 도는 자국. (반지름, 시작 각, 끝 각)"""
    for r, t0, t1 in arcs:
        streak(a, [[polar(HUB, t0 + (t1 - t0) * i / 10, r) for i in range(11)]], c)


def sack(a: Big, x: float) -> None:
    """바닥에 뉘어 놓은 쌀자루. x는 가운데"""
    m = a.puff(a.shape([(x - 20, 141), (x - 22, 135), (x - 15, 128), (x, 127), (x + 13, 128), (x + 20, 134), (x + 20, 141)]), FLOUR, 6, sep=INK, full=True)
    # 꿰맨 자국과 눌린 주름
    for u in range(-14, 15, 4):
        a.line([(x + u, 138), (x + u + 1.6, 138)], IV[0], m)
    a.line([(x + 8, 130), (x + 5, 133)], IV[1], m)
    a.line([(x - 12, 131), (x - 9, 134)], IV[1], m)


def mill(a: Big, turn: float, wet: bool = True) -> None:
    stand(a, False)
    wheel(a, turn, wet)
    stand(a, True)
    basin(a)


def millotter(name: str) -> Big:
    a = Wide(KW, KH)
    head: tuple[float, float, float, float] | None = None
    if name in ("idle", "breathe"):
        b = 1 if name == "breathe" else 0
        mill(a, b * 30)
        # 두 발을 번갈아 딛는다
        tail(a, [(108, 40), (122, 45), (136, 39), (142, 27)] if not b else [(108, 39), (124, 41), (136, 34), (144, 24)])
        far, near = ((112, tread(112) - 7), (86, tread(86) - 3)) if not b else ((88, tread(88) - 3), (108, tread(108) - 6))
        leg(a, (104, 42), ((far[0] + 106) / 2 + 2, 48), far, 28 if not b else -10, True)
        arm(a, [(88, 30 - b), (79, 38 - b), (77, 37 - b)], True)
        trunk(a, 98, 37 - b, 0, b * 2)
        # 배가 보이게 허벅지를 뒤로 물린다
        leg(a, (103, 45), (94, 50) if not b else (107, 49), near, -10 if not b else 24, thigh=6)
        mallet(a, (74, 41 - b), (122, 15 - b * 3))
        head = (91, 18 - b * 2, 0, b * 1.6)
        otter(a, *head[:2], 0, "shut" if b else "glad", "grin")
        hand(a, 76, 40 - b, far=True)
        arm(a, [(109, 31 - b), (105, 41 - b), (92, 38 - b)])
        hand(a, 87, 35 - b)
        tuft(a, 110, 30 - b, -24)
    elif name == "ready":
        # 두 발로 버텨 물레를 세운다
        mill(a, 14)
        tail(a, [(112, 42), (126, 47), (136, 42), (143, 32)])
        leg(a, (106, 43), (117, 42), (119, tread(119) - 3), 26, True)
        trunk(a, 100, 38, 8)
        leg(a, (94, 45), (86, 45), (80, tread(80) - 3), -24)
        head = (100, 21, 6, 0)
        mallet(a, (69, 54), (62, 14), 1.05)
        arm(a, [(92, 36), (82, 48), (72, 48)], True)
        hand(a, 68, 49)
        otter(a, *head[:3], "mean", "grit")
        arm(a, [(112, 34), (98, 45), (72, 40)])
        hand(a, 66.6, 38.6)
        tuft(a, 113, 33, -24)
    elif name == "strike":
        # 물레 위에서 몸을 던져 내리친다
        mill(a, 40)
        tail(a, [(108, 34), (120, 26), (124, 14), (134, 7)])
        leg(a, (104, 40), (114, 44), (120, 36), 60, True)
        trunk(a, 92, 37, -30, -2)
        leg(a, (94, 44), (90, 48), (88, tread(88) - 3), -12)
        arm(a, [(80, 32), (68, 42), (58, 50)], True)
        head = (74, 23, -14, 0)
        mallet(a, (62, 44), (28, 88), 1.25)
        otter(a, *head[:3], "mean", "roar")
        hand(a, 57, 51)
        arm(a, [(90, 35), (80, 47), (66, 45)])
        hand(a, 62, 44)
        tuft(a, 92, 33, -50)
    elif name == "cast":
        mill(a, 48)
        tail(a, [(108, 36), (124, 34), (138, 38), (148, 30)])
        # 발이 여럿으로 보이게 구른다
        for fx, r in ((114, 34), (106, 16)):
            leg(a, (100, 40), ((fx + 102) / 2, 44), (fx, tread(fx) - 4), r, True)
        trunk(a, 97, 34, -12, 5)
        for fx, r in ((92, -6), (82, -22)):
            leg(a, (94, 40), ((fx + 90) / 2 - 2, 43), (fx, tread(fx) - 3), r)
        mallet(a, (82, 45), (127, 16))
        arm(a, [(86, 34), (74, 42), (65, 36)], True)
        hand(a, 62, 33, (100, 140, 180), far=True)
        head = (86, 17, -8, -2)
        otter(a, *head[:3], "glad", "roar")
        arm(a, [(107, 31), (106, 42), (94, 41)])
        hand(a, 90, 40)
        tuft(a, 108, 30, -24)
    elif name == "hurt":
        mill(a, -12)
        tail(a, [(110, 36), (124, 42), (134, 52), (146, 50)])
        leg(a, (104, 40), (110, 46), (108, tread(108) - 3), 10, True)
        arm(a, [(92, 28), (80, 24), (74, 14)], True)
        hand(a, 73, 11, (70, 110, 150), True)
        trunk(a, 101, 36, 14, 4)
        # 한 발이 미끄러져 허공을 찬다
        leg(a, (94, 43), (82, 43), (74, 36), 40)
        head = (102, 18, 14, 2)
        otter(a, *head[:3], "ouch", "wail")
        arm(a, [(112, 32), (126, 32), (132, 22)])
        hand(a, 133, 18, (30, 70, 110))
        tuft(a, 114, 31, -50)
    else:
        mill(a, 22, False)
        # 쌀자루 위에 납작 엎어졌다. 바닥에 붙이면 낮은 화면에서 턱이 잘린다
        # 떡메는 등 뒤에 처박혔다. 등에 얹으면 몸이 안 보인다
        mallet(a, (80, 76), (52, 102), 0.95)
        for x in (60, 26):
            sack(a, x)
        a.limb([(66, 122), (80, 119), (94, 112), (103, 102)], [6, 4.6, 3, 1.2], PELT, sep=INK, full=True)
        m = a.puff(a.shape([(22, 128), (24, 116), (36, 109), (54, 109), (68, 116), (73, 125), (70, 130), (24, 130)]), PELT, 9, sep=INK, full=True)
        # 등을 덮은 볏짚 조끼
        for i in range(17):
            u = 27 + i * 2.4
            a.limb([(u, 110 + abs(i - 8) * 0.7), (u + 3, 118), (u + 5, 124 + i * 3 % 5)], [1.6, 1.6, 0.7], HAY[1:] if i % 3 else HAY[:3], sep=HAY[0], full=True, clip=m)
        r = a.limb([(30, 112), (28, 119), (30, 127)], [2] * 3, [PAPER[0], PAPER[2], PAPER[3]], sep=INK, full=True)
        paint(a, r & ((a.xx + a.yy) % 4 == 0), DIRT[2])
        leg(a, (62, 125), (73, 126), (82, 126), 180)
        arm(a, [(32, 124), (40, 126), (46, 126)])
        hand(a, 48, 126, (-20, 20))
        head = (22, 116, -4, 3)
        otter(a, *head[:3], "spin", "tongue")
    plug(a, 6)
    a = finish(a, KFOOT)
    if head:
        whisk(a, *head)
    flair(a, name)
    return a


def flair(a: Big, name: str) -> None:
    """물방울과 움직임 선"""
    if name == "idle":
        for p in ((52, 92, 2), (50, 106, 2.4), (148, 112, 2)):
            bead(a, *p)
    elif name == "breathe":
        for p in ((51, 101, 2), (49, 116, 2.4), (149, 98, 2)):
            bead(a, *p)
        whirl(a, ((46, 150, 172), (49, -8, 12)))
    elif name == "ready":
        for p in ((66, 60, 4.4), (59, 55, 3), (134, 60, 4), (141, 54, 2.6)):
            over(a, lambda c, p=p: c.ell(p[0], p[1], p[2], p[2] * 0.9, [IV[2], IV[3], WHITE], bias=0.1))
        streak(a, [[(48, 84), (45, 88), (48, 92)], [(149, 84), (152, 88), (149, 92)]])
    elif name == "strike":
        for r, c in ((0, WHITE), (4, IV[2])):
            streak(a, [[(50 + r, 8 + r), (32 + r, 20 + r), (18 + r, 40 + r), (12 + r, 60 + r)]], c)
        streak(a, [[(6, 92), (2, 88)], [(8, 104), (3, 108)], [(20, 112), (18, 118)], [(36, 112), (40, 118)]], BRASS[3])
        for p in ((8, 98, 2.4), (28, 114, 2.8), (46, 106, 2)):
            over(a, lambda c, p=p: c.ell(p[0], p[1], p[2], p[2], FLOUR, bias=0.1))
    elif name == "cast":
        splash(a)
        for p in ((6, 40, 2.2), (28, 33, 2.4), (4, 70, 2), (20, 60, 2.4), (5, 106, 2.4), (28, 88, 2.2), (16, 131, 2.2), (30, 118, 2.4), (150, 70, 2), (153, 88, 2.4), (150, 106, 2)):
            bead(a, *p)
        whirl(a, ((14, 100, 170), (14, 280, 350), (46, -24, 24), (49, -12, 12)))
    elif name == "hurt":
        over(a, lambda c: mallet(c, (22, 52), (46, 24)))
        streak(a, [[(24, 20), (20, 14)], [(16, 32), (10, 30)], [(58, 44), (63, 47)]])
        for p in ((86, 4, 2), (120, 6, 2.4), (126, 10, 1.6)):
            over(a, lambda c, p=p: c.ell(p[0], p[1], p[2], p[2], FLOUR, bias=0.1))
        spark(a, 144, 12)
        spark(a, 66, 26)
    else:
        whirl(a, ((46, 60, 125), (49, 75, 110), (49, -20, 30), (52, -8, 16), (14, 20, 80), (14, 200, 260)))
        for p in ((92, 44, 2.2), (120, 46, 1.8), (150, 96, 2)):
            bead(a, *p)
        # 머리 위를 도는 별
        spark(a, 8, 94)
        spark(a, 22, 90)
        spark(a, 36, 94)
        a.line([(11, 92), (18, 90)], IV[2])
        a.line([(26, 90), (33, 92)], IV[2])


# ================================================================ 노리개
def charm() -> Cv:
    """물레. 여섯 칸의 빛깔이 다른 작은 물레바퀴. 24x24"""
    a = Big(24, 24)
    c = (11.5, 12.6)
    dx, dy = a.xx - c[0], a.yy - c[1]
    r, t = np.hypot(dx, dy), np.degrees(np.arctan2(-dy, dx)) % 360
    for i, ramp in enumerate(SCOOPS):
        m = (r > 4) & (r < 8) & (t >= i * 60) & (t < i * 60 + 60)
        paint(a, m, ramp[2])
        paint(a, m & (r < 5.4), ramp[1])
    for i in range(6):
        a.line([c, polar(c, i * 60, 8)], INK)
    # 물을 받는 발판이 테 밖으로 나와야 물레로 읽힌다
    for i in range(8):
        a.limb([polar(c, i * 45, 9), polar(c, i * 45, 10)], [0.9, 0.9], DIRT[2:4], sep=None)
    ringed = (r >= 7.6) & (r <= 9.2)
    a._sep(ringed & (r < 8.4), INK, True)
    lum = -dx * 0.6 - dy * 0.8
    paint(a, ringed, DIRT[3])
    paint(a, ringed & (lum > 3), DIRT[5])
    paint(a, ringed & (lum < -5), DIRT[2])
    a.ell(*c, 2.6, 2.6, BRASS[1:], sep=INK, full=True, bias=0.2)
    # 매다는 붉은 고리
    a.limb([(11.5, 2.4), (13, 1.4)], [0.9, 0.9], RED[1:], sep=INK, full=True)
    a = a.outline()
    # 발판에서 듣는 물 한 방울
    a.cv.grid(18, 18, ["..k..", ".kbk.", "kwbbk", "kbbbk", ".kbk.", "..k.."], {"k": INK, "b": BLUE[4], "w": WHITE})
    return a.cv


# ================================================================ 저장
MOBS:dict[str, Callable[[int], Big]] = {
    "pondsnail": pondsnail, "whirligig": whirligig, "donkey": donkey, "longhopper": longhopper, "longhopper+1": vault,
}


def inspect(name: str, cv: Cv, low: tuple[int, int]) -> None:
    """반투명, 잘림, 발바닥 높이를 본다"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    y = int(np.nonzero(px[:, :, 3])[0].max())
    assert low[0] <= y <= low[1], f"{name}: 아래 끝 y={y}, 기대 {low}"


LIGHT, DARK = "#606c3c", "#30281f"


def on(im: Image.Image, k: int, bg: str) -> Image.Image:
    cell = Image.new("RGBA", im.size, rgba(bg))
    cell.alpha_composite(im)
    return cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """밝은 바탕과 어두운 바탕, 1배, 검은 윤곽을 한 장에 모은다"""
    def black(im: Image.Image) -> Image.Image:
        px = np.array(im)
        px[px[:, :, 3] > 0] = rgba(INK)
        return Image.fromarray(px, "RGBA")

    to.mkdir(parents=True, exist_ok=True)
    page = Image.new("RGBA", (KW * 7 * 2, small.height * 5 + KH * 2 + 20), rgba(DARK))
    page.paste(on(small, 4, LIGHT), (0, 0))
    page.paste(on(small, 4, DARK), (970, 0))
    for i, (k, bg) in enumerate(((10, LIGHT), (10, DARK), (1, LIGHT), (1, DARK))):
        page.paste(on(icon, k, bg), (1950, i * 250))
    y = small.height * 4 + 10
    page.paste(on(big, 2, LIGHT), (0, y))
    page.paste(on(black(big), 1, LIGHT), (0, y + KH * 2 + 10))
    for i, im in enumerate((small, small, black(small))):
        page.paste(on(im, 1, DARK if i == 1 else LIGHT), (KW * 7 + 10 + i * 245, y + KH * 2 + 10))
    page.convert("RGB").save(to / "all.png")
    for name, im, k, bg in (
        ("mobs_light", small, 6, LIGHT), ("mobs_dark", small, 6, DARK), ("charm", icon, 14, LIGHT),
        ("king_a", big.crop((0, 0, KW * 3, KH)), 4, LIGHT), ("king_b", big.crop((KW * 3, 0, KW * 5, KH)), 5, DARK), ("king_z", big.crop((0, 0, KW * 2, KH)), 5, DARK),
        ("king_c", big.crop((KW * 5, 0, KW * 7, KH)), 5, LIGHT),
    ):
        on(im, k, bg).convert("RGB").save(to / f"{name}.png")


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    kings = [millotter(n).cv for n in COLS]
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet([kings], KW, KH), charm().im
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for n, row in mobs.items():
        for f, cv in enumerate(row):
            inspect(f"{n} {f}", cv, (FOOT, FOOT))
    for n, cv in zip(COLS, kings):
        inspect(f"millotter {n}", cv, (KFOOT, KFOOT))
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(kings[0].im)[:, :, 3])[0].min())
    save(small, "mobs_watermill.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_millotter.png", {
        "fw": KW, "fh": KH, "ox": HUB[0], "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(COLS)}],
    })


if __name__ == "__main__":
    main()
