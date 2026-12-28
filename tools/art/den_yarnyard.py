"""털실 뒷마당. 양말, 실타래, 양파, 길고양이와 왕 실 뜨는 양.

실행: python3 tools/art/den_yarnyard.py [--preview 폴더]
결과: public/assets/mobs_yarnyard.png(48x48, 5칸 x 7줄), boss_yarnsheep.png(176x144, 6칸 x 3줄).
몹의 줄: 양말, 실타래, 양파, 한 겹 벗은 양파, 두 겹 벗은 양파, 길고양이, 성난 길고양이. 왼쪽을 본다.
왕의 줄: 털이 푸짐하다, 절반쯤 풀렸다, 다 풀려 조그맣다. charm()은 노리개 24x24를 돌려준다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug
from mob_kit import WHITE, Pt, Ramp, along, paint, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet
from tiger_clocktiger import Rig

P = PAL
IV, BRASS, RED, BLUE, ROSE, SKIN = P["ivory"], P["brass"], P["red"], P["blue"], P["rose"], P["skin"]
FOX, HEAL, PUR, TEAL, HAIR, LEAF = P["fox"], P["heal"], P["purple"], P["teal"], P["hair"], P["leaf"]
PAPER, DIRT, LACQ, FF, FIRE = P["paper"], P["dirt"], P["lacquer"], P["foxfire"], P["fire"]
GLOW = P["glow"][0]

FW = FH = 48
FOOT = 45

CREAM = [PAPER[1], PAPER[3], IV[3], WHITE]
SKY = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
SUN = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
BAMBOO = [LEAF[2], LEAF[3], LEAF[4], PAPER[3]]


# ================================================================ 함께 쓰는 붓
def part(a: Big, pts: Sequence[Pt], rr: Sequence[float], ramp: Ramp, bias: float = 0, sep: str = INK) -> np.ndarray:
    """먹선을 두른 덩어리"""
    return a.limb(pts, rr, ramp, sep=sep, full=True, bias=bias)


def blob(a: Big, x: float, y: float, rx: float, ry: float, ramp: Ramp, rot: float = 0, bias: float = 0, sep: str = INK) -> np.ndarray:
    return a.ell(x, y, rx, ry, ramp, rot=rot, sep=sep, full=True, bias=bias)


def slab(a: Big, pts: Sequence[Pt], ramp: Ramp, r: float = 8, smooth: bool = True, bias: float = 0) -> np.ndarray:
    return a.puff(a.shape(pts, smooth), ramp, r, sep=INK, full=True, bias=bias)


def over(a: Big, draw: Callable[[Rig], object]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Rig(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def streak(a: Big, lines: Sequence[Sequence[Pt]], c: str = WHITE) -> None:
    """외곽선 없는 움직임 선. 그림 위와 칸 가장자리 한 줄은 비운다"""
    clear = ~a._alpha() & (a.xx > 0) & (a.xx < a.w - 1) & (a.yy > 0) & (a.yy < a.h - 1)
    for ln in lines:
        a.line(ln, c, clear)


def star(a: Big, x: int, y: int, c: str = BRASS[3], n: int = 1) -> None:
    for i in range(-n, n + 1):
        a.cv.px(x + i, y, c).px(x, y + i, c)


def drop(a: Big, x: int, y: int) -> None:
    """눈물이나 땀방울"""
    a.cv.grid(x, y, [".k.", "kwk", "kbk", "kbk", ".k."], {"k": INK, "w": WHITE, "b": BLUE[4]})


def look(a: Big, x: float, y: float, rows: Sequence[str], legend: dict[str, str]) -> None:
    """(x, y)가 가운데가 되게 찍는다. 자세가 기울어도 눈은 반듯하다"""
    cx, cy = a.ip(x, y)
    a.cv.grid(cx - max(map(len, rows)) // 2, cy - len(rows) // 2, rows, legend)


def dye(a: Big, pts: Sequence[Pt], rr: Sequence[float], spans: Sequence[tuple[float, float]], src: Ramp, dst: Ramp, m: np.ndarray) -> None:
    """실로 짠 관에 가로줄 물을 들인다. spans는 길이 방향의 구간(0~1)"""
    _, t = along(a, pts, rr)
    on = np.zeros_like(m)
    for p, q in spans:
        on |= (t >= p) & (t < q)
    a.swap(on & m, src, dst)


def yarn(
    a: Big, x: float, y: float, rx: float, ry: float, ramp: Ramp, rot: float = 0, n: int = 4,
    sep: str | None = INK, bias: float = 0, clip: np.ndarray | None = None, ply: float = 0,
) -> np.ndarray:
    """굵은 실을 감은 덩이. 실 가닥은 덩이의 굽이를 따라 양 끝에서 모인다.
    ply는 가닥마다 비스듬히 보이는 꼬임의 간격. 가닥이 5px보다 굵을 때만 쓴다"""
    m = a.ell(x, y, rx, ry, ramp, rot=rot, sep=sep, full=True, bias=bias, clip=clip)
    x0, y0 = a.at(x, y)
    t = math.radians(rot) + a.ang
    dx, dy = a.xx - x0, a.yy - y0
    u = (dx * math.cos(t) + dy * math.sin(t)) / rx
    v = (-dx * math.sin(t) + dy * math.cos(t)) / ry
    c = np.sqrt(np.clip(1 - u**2, 0.03, 1))
    s = (v / c + 1) / 2 * n
    wide = 2 * ry * c / n
    off = (s - np.floor(s)) * wide
    inner = m & (np.floor(s) > 0) & (wide > 2.3)
    if ply:
        # 가닥 하나하나를 둥근 끈으로 보고 아래쪽을 눌러 어둡게 한다
        a.tone(m & (off > wide * 0.72), ramp, -1)
        a.tone(m & (wide > 3.4) & ((u * rx * c + off * 0.8) % ply < 1) & (off > 1), ramp, -1)
        a.tone(m & (off >= 1) & (off < 1 + wide * 0.22), ramp, 1)
        a.tone(inner & (off < 1), ramp, -2)
        a.fill(inner & (off < 1) & (lum_low(a, m, ramp)), SEAM)
        return m
    a.tone(inner & (off < 1), ramp, -1)
    a.tone(m & (wide > 2.8) & (off >= 1) & (off < 2), ramp, 1)
    return m


def lum_low(a: Big, m: np.ndarray, ramp: Ramp) -> np.ndarray:
    """가장 어두운 단계로 칠해진 자리"""
    return m & (np.array(a.cv.im) == rgba(ramp[0])).all(-1)


def cord(a: Big, pts: Sequence[Pt], w: float | Sequence[float], ramp: Ramp, pitch: float = 4, sep: str | None = INK, bias: float = 0.1, twin: bool = False) -> np.ndarray:
    """꼬임이 보이는 털실 한 가닥. twin이면 두 가닥이 나란히 간다"""
    rr = [w] * len(pts) if isinstance(w, (int, float)) else list(w)
    m = a.limb(pts, rr, ramp, sep=sep, full=True, bias=bias)
    s = spline([a.at(*p) for p in pts], 30)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
    dx, dy = a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]
    j = np.hypot(dx, dy).argmin(-1)
    g = np.gradient(s, axis=0)
    g /= np.maximum(np.hypot(g[:, 0], g[:, 1]), 1e-6)[:, None]
    side = np.take_along_axis(dx, j[..., None], -1)[..., 0] * g[j, 1] - np.take_along_axis(dy, j[..., None], -1)[..., 0] * g[j, 0]
    if twin:
        a.fill(m & (np.abs(side) < 0.55), ramp[0])
    elif max(rr) > 1.1:
        a.tone(m & ((run[j] + side) % pitch < 1), ramp, -1)
    return m


def meridian(a: Big, m: np.ndarray, x: float, y: float, rx: float, ry: float, ks: Sequence[float], ramp: Ramp, d: int = -1, lit: bool = True) -> None:
    """꼭지에서 밑동으로 흐르는 결"""
    x0, y0 = a.at(x, y)
    dx, dy = a.xx - x0, a.yy - y0
    u = (dx * math.cos(a.ang) + dy * math.sin(a.ang)) / rx
    v = (-dx * math.sin(a.ang) + dy * math.cos(a.ang)) / ry
    c = np.sqrt(np.clip(1 - v**2, 0.02, 1))
    for k in ks:
        g = m & (np.abs(u - k * c) * rx < 0.5)
        a.tone(g, ramp, d)
        if lit:
            a.tone(np.roll(g, -1, 1) & m & ~g, ramp, 1)


EYE = {
    "k": INK, "w": WHITE, "p": ROSE[2], "r": RED[2], "d": RED[0], "t": ROSE[1], "y": BRASS[3], "o": BRASS[2],
    "l": PAPER[3], "g": GLOW, "b": BLUE[4], "v": PUR[3], "u": PUR[4], "i": IV[2], "e": HEAL[2],
    "m": PAPER[2],
}

# ================================================================ 양말
WOOL_R = [RED[0], RED[1], RED[2], RED[3]]
FADE_R = [ROSE[0], ROSE[1], ROSE[2], GLOW]
FADE_C = [IV[1], IV[2], IV[3], WHITE]
SOCK = {
    # 짝이 오나 옆을 본다
    "doze": ["..kk..kk..", "kkkk..kkkk", "kkww..kkww", "kkww..kkww", "pp......pp", "ppk..k..pp", "...kk....."],
    "shut": ["..........", "..........", "kkkk..kkkk", ".kk....kk.", "pp......pp", "pp..kk..pp"],
    "wide": [".kkk..kkk.", "wwww..wwww", "wkkw..wkkw", "wkkw..wkkw", ".ww....ww.", "pp.kkk..pp", "...kkk...."],
    "kick": ["kk......kk", "wkkk..kkkw", "wkkw..wkkw", ".ww....ww.", "pp.kkkk.pp", "...krrk...", "....kk...."],
    "ouch": ["k.k....k.k", ".k......k.", "k.k....k.k", "..........", "..kkkkk...", "..krtrk...", "...kkk...."],
}


def peg(a: Rig, x: float, y: float, rot: float) -> None:
    """짝을 찾으면 함께 집어 둘 빨래집게"""
    a.push(rot, (0, 0), (x, y))
    for s in (-1, 1):
        a.board([(s * 0.2, -3.6), (s * 2.6, -4.6), (s * 1.8, 4), (s * 0.2, 4)], [DIRT[1], DIRT[3], DIRT[4], DIRT[5]], 2, 0.1)
    a.px([(-1.4, -0.4), (-0.4, -0.4), (0.6, -0.4), (1.6, -0.4)], P["steel"][3])
    a.pop()


def sock(f: int) -> Big:
    a = Rig(FW, FH)
    red, cream = (FADE_R, FADE_C) if f == 4 else (WOOL_R, CREAM)
    mood, face_at = "doze", (25.6, 30.6)
    cuff: tuple[Pt, float, float, float] = ((27, 21.4), 10, 4, 3)  # 가운데, 반 폭, 반 높이, 기울기
    if f == 0:
        pts, rr = [(27, 23.6), (27, 30), (28.6, 37), (19, 39.2), (11.4, 39.2)], [8.8, 8.6, 7.4, 5.4, 5.4]
        clip_at = (37, 20.6, 18)
    elif f == 1:
        # 폭 주저앉으며 꾸벅 존다
        pts, rr = [(27.6, 27), (27.4, 32), (29, 37), (19, 39.4), (9.4, 39.4)], [9.8, 9.8, 7.8, 5.2, 5.2]
        cuff, mood, face_at = ((28, 23.6), 11, 3.8, 9), "shut", (26, 32)
        clip_at = (39, 24, 34)
    elif f == 2:
        # 목을 쭉 늘여 짝을 찾는다
        pts, rr = [(26, 10), (27, 20), (27, 30), (28, 37.6), (19, 39.4), (11, 39.4)], [7.8, 7.4, 6, 6.8, 5.2, 5.2]
        cuff, mood, face_at = ((25.6, 7), 9.4, 4, -6), "wide", (25, 16.6)
        clip_at = (35, 7, 0)
    elif f == 3:
        # 몸을 뒤로 젖히고 발부터 나간다
        pts, rr = [(37, 22), (34.6, 30), (28, 37), (17, 30), (9.4, 22)], [8.6, 8.8, 7.4, 6.2, 7.4]
        cuff, mood, face_at = ((38, 15.4), 9.4, 4, 18), "kick", (33.4, 25.4)
        clip_at = (45, 21, 50)
    else:
        # 홀랑 뒤집혔다. 안쪽 실밥이 삐죽삐죽하다
        pts, rr = [(28, 14), (28, 24), (30, 36), (20, 38.8), (11, 38)], [9.4, 8.6, 7.6, 5.8, 5.6]
        mood, face_at = "ouch", (27, 21.4)
        clip_at = (41, 9, 50)
    if f == 4:
        for p, q, r in (((36, 22), (40, 20), (43, 23)), ((37, 34), (42, 33), (44, 36)), ((12, 32), (9, 28), (11, 25)), ((20, 14), (16, 12), (15, 15))):
            part(a, [p, q, r], [0.9, 0.9, 0.7], [red[1], red[2]] if p[0] > 30 else [cream[1], cream[3]])
    m = part(a, pts, rr, cream, 0.04)
    # 얼굴이 앉는 자리는 넓은 크림색 줄로 비운다
    spans = {
        0: [(0.36, 0.46), (0.56, 0.66), (0.76, 0.84), (0.93, 1.01)], 1: [(0.36, 0.46), (0.56, 0.66), (0.76, 0.84), (0.93, 1.01)],
        2: [(0.36, 0.43), (0.5, 0.57), (0.64, 0.71), (0.79, 0.86), (0.94, 1.01)],
        3: [(0.42, 0.52), (0.62, 0.72), (0.83, 1.01)], 4: [(0.0, 0.08), (0.46, 0.54), (0.62, 0.7), (0.78, 0.86), (0.94, 1.01)],
    }[f]
    dye(a, pts, rr, spans, cream, red, m)
    if f == 4:
        # 안쪽으로 건너간 실
        for x, y in ((25, 31), (31, 29), (17, 36), (23, 39), (33, 37)):
            a.line([(x, y), (x + 3, y + 1)], red[0], m)
        a.poly([(20.6, 6), (36, 4.6), (37.4, 9), (21, 10.4)], red[1], INK, True)
        a.line([(21, 6), (36, 5)], red[3])
        for x in range(23, 37, 3):
            a.line([(x, 6), (x, 9)], red[0])
    else:
        # 접은 목. 골지가 세로로 선다
        (cx, cy), hw, hh, rot = cuff
        a.push(rot, (0, 0), (cx, cy))
        c = a.board([(-hw + 1.4, -hh), (hw - 1.4, -hh), (hw, -hh + 2), (hw, hh - 1), (hw - 1.4, hh), (-hw + 1.4, hh), (-hw, hh - 1), (-hw, -hh + 2)], cream, 4, 0.16)
        for x in np.arange(-hw + 3, hw - 1, 3):
            a.line([(x, -hh + 1), (x, hh)], cream[0], c)
        # 뒤집어 접은 끝단에 붉은 줄이 돈다
        a.line([(-hw, hh - 1.6), (hw, hh - 1.6)], red[2], c)
        a.line([(-hw, hh - 2.6), (hw, hh - 2.6)], red[3], c)
        a.pop()
    # 발꿈치에 기운 자리
    hx, hy = {0: (32, 38), 1: (33, 38), 2: (32, 38.6), 3: (33, 38), 4: (34, 37)}[f]
    q = a.ell(hx, hy, 4.4, 4.4, [BLUE[1], BLUE[2], BLUE[3]], clip=m)
    ring = q & ~(np.roll(q, 1, 0) & np.roll(q, -1, 0) & np.roll(q, 1, 1) & np.roll(q, -1, 1))
    a.fill(ring & ((a.xx + a.yy) % 3 == 0), CREAM[3])
    peg(a, *clip_at)
    look(a, *face_at, SOCK[mood], EYE)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(15, 8), (12, 6)], [(14, 13), (10, 13)], [(37, 16), (40, 15)]])
    elif f == 3:
        streak(a, [[(2, 10), (5, 13)], [(9, 8), (10, 11)]], BRASS[3])
        streak(a, [[(8, 37), (15, 41)], [(16, 42), (21, 44)], [(4, 34), (6, 36)]])
    elif f == 4:
        star(a, 8, 14)
        star(a, 42, 28)
    return a


# ================================================================ 실타래
KNOT = {
    # 짝 지어 줄 사람을 찾는 눈웃음, 연지
    "sly": [".kk....kk.", "kkkk..kkkk", "kkww..kkww", "kkww..kkww", "rr......rr", "rrkrrrk.rr", "...rrr...."],
    "shut": ["..........", ".kk....kk.", "k..k..k..k", "..........", "rr......rr", "rr.rrr..rr", "...rrr...."],
    "size": ["kk........", "..k...kkk.", "kk...kwwwk", "kkk..kkkwk", "......kkk.", "rr..rrr.rr", "....rrr..."],
    "wrap": ["kk......kk", ".kkk..kkk.", ".wkk..kkw.", ".wkw..wkw.", "rr.kkkk.rr", "rrkddddkrr", "...kttk..."],
    "ouch": [".kkkk.kkkk", "k.kkk.kk.k", "k.k.k.k.kk", "kkk...kkk.", "rr......rr", "rr.kkkk.rr", "...kttk..."],
}


def pin(a: Rig, p: Pt, q: Pt, c: Ramp) -> None:
    """비녀처럼 머리를 꿰뚫은 뜨개바늘. q에 구슬이 달렸고 p의 뾰족한 끝이 반대쪽으로 나온다"""
    part(a, [p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), q], [0.6, 1, 1], [PAPER[1], PAPER[3], WHITE])
    blob(a, *q, 2.1, 2.1, c, bias=0.2)


def pins(a: Rig, x: float, y: float) -> None:
    """쪽 찐 머리에 엇갈려 꽂은 바늘 둘. 쪽 앞에서 엇갈려야 더듬이로 보이지 않는다. (x, y)는 엇갈리는 자리"""
    yarn(a, x, y, 7, 5.4, SKY, 0, 3, bias=0.14)
    pin(a, (x + 9.4, y + 4.6), (x - 10, y - 4.6), TEAL[1:])
    pin(a, (x - 9.4, y + 4.6), (x + 10, y - 4.6), RED[1:])


def bow(a: Rig, x: float, y: float) -> None:
    """허리에 맨 붉은 매듭. 짝을 이어 주는 실이다"""
    for s in (-1, 1):
        part(a, [(x, y), (x + s * 2.4, y + 5)], [1, 0.9], RED[1:])
    for s in (-1, 1):
        part(a, [(x, y), (x + s * 4, y - 2.2), (x + s * 4.4, y + 1.6)], [1.1, 1.6, 1.2], RED[1:], 0.1)
    blob(a, x, y, 1.6, 1.6, RED[1:], bias=0.3)


def tassel(a: Rig, x: float, y: float, deg: float, ramp: Ramp) -> None:
    """실 끝이 풀려 손가락처럼 갈라졌다"""
    for d in (-38, 0, 38):
        t = math.radians(deg + d)
        part(a, [(x, y), (x + math.cos(t) * 4.2, y - math.sin(t) * 4.2)], [1.1, 0.8], ramp[1:])
    blob(a, x, y, 1.7, 1.7, ramp, bias=0.2)


def eight(a: Rig, x: float, y: float, k: float = 1, sq: float = 0) -> None:
    """8자로 감은 타래. 위아래 고리를 노랑으로 채우고 하늘빛이 허리에서 엇갈린다. (x, y)는 허리"""
    up, dn = (x, y - 9.4 + sq), (x, y + 9.6 - sq * 0.4)
    belly = a.ell(*dn, 13.4 * k, 9.6, SUN, bias=0.2, sep=INK, full=True)
    for d in (3.4, 6.2):
        # 배에 감긴 노란 실의 골
        ln = [(x - 12 * k, y + d + 3), (x, y + d + 6), (x + 12 * k, y + d + 3)]
        a.line([tuple(p) for p in spline(ln, 8)], SUN[1], belly)
    a.ell(*up, 11.6 * k, 9.2 - sq * 0.4, SUN, bias=0.34, sep=INK, full=True)
    w = 2.6
    lo = [(x + 3, y - 1), (x - 7, y + 2), (x - 12.4 * k, y + 8), (x - 9.6 * k, y + 15 - sq * 0.4), (x, y + 17 - sq * 0.4), (x + 9.6 * k, y + 15 - sq * 0.4), (x + 12.4 * k, y + 8), (x + 7, y + 2)]
    hi = [(x + 7, y + 2.4), (x - 4, y), (x - 10.4 * k, y - 5), (x - 9.8 * k, y - 14 + sq), (x, y - 17.4 + sq), (x + 9.8 * k, y - 14 + sq), (x + 10.4 * k, y - 5), (x + 4, y), (x - 7, y + 2.4)]
    cord(a, lo, w, SKY, twin=True)
    cord(a, hi, 2.3, SKY, twin=True)
    pins(a, x + 1, y - 21 + sq)
    bow(a, x, y + 2)


def skein(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        b = 2.4 + f * 2.2
        part(a, [(35, 31 + b * 0.5), (41, 30 + b), (43, 35 + b)], [1.6, 1.5, 1.3], SKY)
        tassel(a, 43, 36 + b, 270, SKY)
        eight(a, 24, 27 + b * 0.4, 1 + f * 0.05, b)
        part(a, [(14, 32 + b * 0.5), (8, 32 - f), (6, 27 - f * 3)], [1.6, 1.5, 1.3], SUN)
        tassel(a, 6, 26 - f * 3, 110, SUN)
        look(a, 23.4, 18 + b, KNOT["shut" if f else "sly"], EYE)
    elif f == 2:
        # 두 가닥을 나란히 뻗어 어울리는 폭을 잰다
        a.push(8, (24, 44))
        eight(a, 27.4, 28.4, 1, 2)
        a.pop()
        part(a, [(22, 27), (14, 22), (6, 21)], [1.6, 1.5, 1.3], SUN)
        part(a, [(22, 32), (14, 35), (6, 34)], [1.6, 1.5, 1.3], SKY)
        tassel(a, 6, 21, 90, SUN)
        tassel(a, 6, 34, 270, SKY)
        look(a, 29.4, 19.4, KNOT["size"], EYE)
    elif f == 3:
        # 몸을 날려 실을 용수철처럼 감는다
        a.push(-16, (28, 44))
        eight(a, 32, 29, 1, 1.4)
        a.pop()
        for x, c in ((17, SUN), (12, SKY), (7, SUN)):
            part(a, [(x + 2, 22), (x - 2, 24), (x - 2.6, 32), (x + 1, 38), (x + 4, 36)], [1.5] * 5, c)
        part(a, [(20, 32), (16, 25), (11, 22), (5, 23)], [1.6, 1.6, 1.5, 1.4], SKY)
        tassel(a, 5, 38, 215, SUN)
        look(a, 28.4, 20.6, KNOT["wrap"], EYE)
    else:
        # 엉망으로 엉켜 어디가 위인지 모른다
        pin(a, (20, 20), (7, 12), TEAL[1:])
        pin(a, (30, 20), (43, 27), RED[1:])
        yarn(a, 24, 36, 14.6, 8.2, SUN, 12, 3, bias=0.2)
        a.ell(24, 22, 12, 10, SUN, rot=-20, bias=0.34, sep=INK, full=True)
        cord(a, [(30, 14), (39, 9), (42, 16), (34, 24), (20, 33), (10, 30), (8, 38), (18, 42)], 2.4, SKY, twin=True)
        cord(a, [(12, 26), (8, 18), (16, 11), (27, 10), (33, 6), (28, 3.4), (23, 8)], 2.4, SKY, twin=True)
        cord(a, [(22, 34), (34, 32), (42, 34), (40, 41), (28, 42)], 2.4, SKY, twin=True)
        part(a, [(10, 38), (5, 40), (3.4, 36)], [1.4, 1.3, 1], SUN)
        look(a, 23, 21.6, KNOT["ouch"], EYE)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(5, y), (5, y)] for y in (25, 27, 29)] + [[(20, 10), (17, 8)], [(16, 15), (13, 14)]])
    elif f == 3:
        streak(a, [[(40, 42), (46, 42)], [(38, 5), (44, 3)], [(43, 38), (46, 37)]])
        streak(a, [[(2, 14), (5, 17)], [(10, 12), (11, 15)]], BRASS[3])
    elif f == 4:
        star(a, 5, 6)
        star(a, 45, 5)
    return a


# ================================================================ 양파
COAT = [FOX[0], LACQ[4], FOX[2], FOX[3]]
LILAC = [PUR[2], PUR[3], PUR[4], WHITE]
PEARL = [PUR[3], IV[2], IV[3], WHITE]
SHOOT = [LEAF[1], HEAL[1], HEAL[2], HEAL[3]]
ONION = {
    # 턱을 들고 내려다본다
    "aloof": ["kkkk..kkkk", "vkkv..vkkv", "wkkw..wkkw", "..........", "pp.....kpp", "...kkkk..."],
    "shut": ["..........", "kkkk..kkkk", ".kk....kk.", "..........", "pp.....kpp", "...kkkk..."],
    "glare": ["kk......kk", ".kkk..kkk.", "wkkw..wkkw", ".ww....ww.", "pp.kkkk.pp", "..k....k.."],
    "roll": ["kk......kk", ".kk....kk.", "wkkk..kkkw", ".ww....ww.", "pp.kkkk.pp", "...kwwk..."],
    "weep": ["..k....k..", "kk......kk", "bbkk..kkbb", "bw......wb", "bw.kkkk.wb", "bbkddddkbb", "...kttk..."],
    # 부끄러워 눈을 내리깐다
    "shy": ["...k..k...", ".kk....kk.", "kkkk..kkkk", "wkkw..wkkw", "wkkw..wkkw", "ppp....ppp", "ppp.kk.ppp"],
    "shy2": ["...k..k...", ".kk....kk.", "..........", "kkkk..kkkk", "ppp....ppp", "ppp.kk.ppp"],
    "dare": ["kk......kk", ".kkk..kkk.", "wkkw..wkkw", ".ww....ww.", "ppp.kk.ppp", "ppp.kk.ppp"],
    # 속이 다 시원하다
    "free": [".kk....kk.", "kwkk..kwkk", "kkkk..kkkk", ".kk....kk.", "pp.kkkk.pp", "...krrk...", "....kk...."],
    "glee": ["..........", ".kk....kk.", "k..k..k..k", "..........", "ppkkkkkkpp", "..krttrk..", "...kkkk..."],
    "puff": ["kk......kk", ".kkk..kkk.", ".wkk..kkw.", ".ww....ww.", "pp......pp", "pp.kkkk.pp"],
}


def bulb(cx: float, top: float, w: float, foot: float, neck: float = 3) -> list[Pt]:
    """양파의 옆모습. 어깨가 둥글고 밑이 납작하다"""
    h = foot - top
    return [
        (cx - neck, top), (cx + neck, top), (cx + w * 0.62, top + h * 0.2), (cx + w, top + h * 0.52), (cx + w * 0.86, top + h * 0.82),
        (cx + w * 0.4, foot), (cx - w * 0.4, foot), (cx - w * 0.86, top + h * 0.82), (cx - w, top + h * 0.52), (cx - w * 0.62, top + h * 0.2),
    ]


def shoots(a: Rig, x: float, y: float, k: float, sway: float) -> None:
    """머리 위의 파란 싹"""
    for dx, h, w in ((4, 6, 1.6), (-5, 7, 1.7), (-0.6, 10, 2)):
        part(a, [(x + dx * 0.2, y + 2), (x + dx * 0.6 * k, y - h * 0.5 * k), (x + dx * k + sway, y - h * k)], [w, w * 0.95, 0.6], SHOOT, 0.05)


def roots(a: Rig, x: float, w: float, y: float = 43.4) -> None:
    """수염뿌리로 디딘 두 발"""
    for s in (-1, 1):
        # 두 발 사이가 붙으면 널빤지로 보인다
        x0 = x + s * 0.8
        m = slab(a, [(x0 + s * w - 1.6, y - 5), (x0 + s * w + 1.6, y - 5), (x0 + s * w + 2.4, y + 1), (x0 + s * w - 3, y + 1)], [PAPER[0], PAPER[2], PAPER[3]], 3, False, 0.1)
        for d in (-1.4, 1):
            a.line([(x + s * w + d * 0.4, y - 2), (x + s * w + d, y + 1)], PAPER[0], m)


def onion_coat(a: Rig, x: float, top: float, w: float, foot: float, mood: str, arms: str = "tuck") -> None:
    """겉껍질을 두루마기로 여민 몸"""
    h = foot - top
    cy = top + h * 0.55
    m = slab(a, bulb(x, top, w, foot), COAT, 10, bias=0.06)
    meridian(a, m, x, cy, w, h * 0.56, (-0.82, -0.5, 0.2, 0.52, 0.8), COAT)
    # 여민 앞섶 위로 연보라 속살과 얼굴이 보인다
    fx, fy = x - w * 0.24, top + h * 0.42
    inner = a.shape([(fx - 8.4, fy - 3.6), (fx - 5, fy - 7), (fx + 5, fy - 7), (fx + 8.6, fy - 3), (fx + 7, fy + 4), (fx, fy + 8.4), (fx - 7.4, fy + 4)]) & m
    a.puff(inner, LILAC, 6, sep=COAT[0], full=True, bias=0.12)
    for p, q, r in (((fx - 9, fy + 0.6), (fx - 3.6, fy + 6), (fx + 3, fy + 12)), ((fx + 9.6, fy - 3), (fx + 5.4, fy + 4.6), (fx - 6, fy + 13))):
        a.limb([p, q, r], [1.7, 1.7, 1.5], [LACQ[1], LACQ[2], LACQ[3]], sep=INK, full=True, clip=m)
        a.line([(p[0] + 0.4, p[1] - 1.2), (q[0] + (-1 if p[0] > fx else 1), q[1] - 1.2)], CREAM[2], m)
    look(a, fx, fy, ONION[mood], EYE)
    if arms == "tuck":
        # 두 손을 소매에 넣었다
        part(a, [(x + w * 0.7, cy + 3), (x + w * 0.4, cy + 7.4), (x - 1, cy + 7)], [2, 2.7, 3], COAT, 0.1)
        part(a, [(x - w * 0.86, cy + 3), (x - w * 0.7, cy + 7), (x - 7, cy + 7)], [1.8, 2.5, 3], COAT, 0.1)
        for i, c in ((-4, INK), (-5, CREAM[2]), (-3, CREAM[1])):
            a.line([(x + i, cy + 4.6), (x + i, cy + 9.4)], c)


def onion(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        b = f * 2
        roots(a, 24, 5)
        shoots(a, 24, 20.4 + b, 0.8, 3 * f)
        onion_coat(a, 24, 19 + b, 14.4 + f * 0.8, 41.6, "shut" if f else "aloof")
    elif f == 2:
        # 옷깃 속으로 바짝 웅크린다
        shoots(a, 27, 23, 0.8, 5)
        onion_coat(a, 26, 21.6, 16.6, 44.4, "glare")
    elif f == 3:
        # 데굴데굴 굴러와 부딪친다
        a.push(-52, (0, 0), (21, 28))
        shoots(a, 0, -13, 0.9, 3)
        onion_coat(a, 0, -14.6, 14.6, 13.4, "roll", "out")
        a.pop()
        for p, q in (((27, 18), (33, 13)), ((30, 38), (37, 41))):
            part(a, [p, q], [2.8, 2.6], COAT, 0.1)
            blob(a, q[0] + 1.6, q[1], 1.9, 1.9, LILAC, bias=0.2)
    else:
        # 제 매운 기에 제가 운다
        roots(a, 25, 5)
        a.push(6, (25, 44))
        shoots(a, 25, 18, 0.9, -5)
        onion_coat(a, 25, 16.6, 14.6, 41.6, "weep", "out")
        a.pop()
        for p, q, r in (((13, 34), (6, 32), (4.6, 26)), ((38, 32), (43, 28), (42.6, 22))):
            part(a, [p, q, r], [2.6, 2.6, 2.4], COAT, 0.1)
            blob(a, r[0], r[1] - 1.6, 1.9, 1.9, LILAC, bias=0.2)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(8, 20), (6, 17)], [(4, 27), (1, 26)], [(42, 20), (44, 17)]])
    elif f == 3:
        streak(a, [[(40, 24), (46, 26)], [(39, 30), (45, 34)], [(35, 6), (40, 9)]])
        streak(a, [[(2, 12), (5, 15)], [(1, 40), (4, 38)]], BRASS[3])
    elif f == 4:
        drop(a, 2, 36)
        drop(a, 8, 39)
        drop(a, 42, 36)
    return a


def onion_arm(a: Rig, pts: Sequence[Pt], ramp: Ramp, r: float = 1.9) -> None:
    part(a, pts, [r] * (len(pts) - 1) + [r + 0.3], ramp, 0.12)


def onion_bare(a: Rig, x: float, top: float, w: float, foot: float, ramp: Ramp, mood: str, ks: Sequence[float]) -> None:
    h = foot - top
    m = slab(a, bulb(x, top, w, foot, 2), ramp, 9, bias=0.1)
    meridian(a, m, x, top + h * 0.55, w, h * 0.56, ks, ramp, -1, False)
    # 매끈한 윤기
    a.line([(x - w * 0.42, top + h * 0.2), (x - w * 0.62, top + h * 0.34)], WHITE, m)
    look(a, x - w * 0.18, top + h * 0.48, ONION[mood], EYE)


def onion1(f: int) -> Big:
    """겉껍질을 잃었다"""
    a = Rig(FW, FH)
    ks = (0.3, 0.62, 0.86, -0.86)
    if f in (0, 1):
        b = f * 2
        roots(a, 24, 4.4)
        shoots(a, 24, 23.6 + b, 0.7, 3 * f)
        onion_bare(a, 24, 22.4 + b, 12.6 + f * 0.6, 41.6, LILAC, "shy2" if f else "shy", ks)
        # 두 팔로 가슴과 배를 가렸다
        onion_arm(a, [(36, 33 + b), (33, 38 + b * 0.5), (23, 38.4 + b * 0.4)], LILAC)
        onion_arm(a, [(12, 33 + b), (14, 40.4), (24, 41.6)], LILAC)
    elif f == 2:
        shoots(a, 27, 26, 0.7, 5)
        onion_bare(a, 26, 24.6, 15, 44.4, LILAC, "dare", ks)
        onion_arm(a, [(39, 34), (35, 40), (26, 40.6)], LILAC)
        onion_arm(a, [(12, 35), (15, 42), (24, 42)], LILAC)
    elif f == 3:
        a.push(-48, (0, 0), (20, 29))
        shoots(a, 0, -11.6, 0.8, 3)
        onion_bare(a, 0, -13, 13.2, 11.6, LILAC, "roll", ks)
        a.pop()
        onion_arm(a, [(29, 21), (35, 16), (38, 18)], LILAC)
        onion_arm(a, [(26, 38), (33, 41), (37, 39)], LILAC)
    else:
        roots(a, 25, 4.4)
        shoots(a, 25, 23.6, 0.7, -5)
        onion_bare(a, 25, 22.4, 12.6, 41.6, LILAC, "weep", ks)
        onion_arm(a, [(14, 34), (8, 31), (7, 25)], LILAC)
        onion_arm(a, [(37, 34), (42, 31), (42, 25)], LILAC)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(9, 22), (7, 19)], [(5, 29), (2, 28)], [(42, 23), (44, 20)]])
    elif f == 3:
        streak(a, [[(40, 25), (46, 26)], [(39, 31), (45, 34)]])
        streak(a, [[(3, 14), (6, 17)], [(1, 40), (4, 38)]], BRASS[3])
    elif f == 4:
        drop(a, 3, 36)
        drop(a, 9, 39)
        drop(a, 41, 36)
    return a


def onion2(f: int) -> Big:
    """두 겹을 벗었다. 하얗고 조그맣다"""
    a = Rig(FW, FH)
    ks = (0.42, 0.78)
    if f in (0, 1):
        b = f * 2
        roots(a, 24, 3.6)
        shoots(a, 24, 25.6 + b, 0.6, 3 * f)
        for s in (-1, 1):
            onion_arm(a, [(24 + s * 9, 34 + b), (24 + s * 14, 33 - b), (24 + s * 16, 28 - b * 1.6)], PEARL, 1.7)
        onion_bare(a, 24, 24 + b, 11 + f * 0.6, 41.6, PEARL, "glee" if f else "free", ks)
    elif f == 2:
        shoots(a, 26, 29, 0.6, 5)
        onion_arm(a, [(34, 36), (39, 34), (37, 30)], PEARL, 1.7)
        onion_bare(a, 26, 27.6, 12.6, 44.4, PEARL, "puff", ks)
        onion_arm(a, [(16, 36), (12, 39), (18, 41)], PEARL, 1.7)
    elif f == 3:
        # 신이 나서 폴짝 구른다
        a.push(-40, (0, 0), (18, 26))
        shoots(a, 0, -9.6, 0.7, 3)
        onion_bare(a, 0, -11, 11.2, 9.6, PEARL, "glee", ks)
        a.pop()
        onion_arm(a, [(10, 30), (5, 33), (3, 30)], PEARL, 1.7)
        onion_arm(a, [(25, 18), (30, 13), (33, 14)], PEARL, 1.7)
        for p, q in (((24, 34), (30, 37)), ((20, 37), (25, 41))):
            part(a, [p, q], [1.3, 1.1], [PAPER[0], PAPER[2], PAPER[3]])
    else:
        roots(a, 25, 3.6)
        shoots(a, 25, 25.6, 0.6, -4)
        onion_bare(a, 25, 24, 11, 41.6, PEARL, "weep", ks)
        onion_arm(a, [(15, 36), (10, 33), (10, 28)], PEARL, 1.7)
        onion_arm(a, [(35, 36), (40, 33), (40, 28)], PEARL, 1.7)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 1:
        streak(a, [[(11, 17), (9, 14)], [(24, 11), (24, 8)], [(37, 17), (39, 14)]], BRASS[3])
    elif f == 2:
        streak(a, [[(10, 28), (8, 25)], [(41, 27), (43, 24)]])
    elif f == 3:
        streak(a, [[(32, 24), (40, 27)], [(33, 30), (40, 34)], [(32, 41), (38, 44)]])
        streak(a, [[(2, 14), (5, 17)]], BRASS[3])
    elif f == 4:
        drop(a, 5, 36)
        drop(a, 11, 40)
        drop(a, 39, 37)
    return a


# ================================================================ 길고양이
FUR = [IV[0], IV[2], IV[3], WHITE]
RUST = [FOX[0], FOX[1], FOX[2], FOX[3]]
SOOT = [HAIR[0], HAIR[0], HAIR[1], HAIR[2]]
CAT = {
    "drowse": ["kkkkk...kkkkk", "kykky...kykky", ".yyy.....yyy.", "......t......", "....kk.kk...."],
    "bored": ["kkkkk...kkkkk", "kkkky...kkkky", ".yyy.....yyy.", "......t......", ".....kkk....."],
    "yawn": [".............", "kkk.......kkk", "...kk...kk...", "......t......", "....kkkkk....", "....kdddk....", "....kdttk....", ".....kkk....."],
    "fright": [".yyy.....yyy.", "yyyyy...yyyyy", "yykyy...yykyy", "yyyyy...yyyyy", ".yyy..t..yyy.", "....kkkkk....", "....kdddk....", "....kdttk....", ".....kkk....."],
    "hiss": ["kk.........kk", "kkkk.....kkkk", "ykkkk...kkkky", "yykky...ykkyy", ".yy...t...yy.", "..kkkkkkkkk..", "..kwddddwdk..", "...kwttwkk...", "....kkkkk...."],
    "growl": ["kk.........kk", "kkkk.....kkkk", "ykkkk...kkkky", "yykky...ykkyy", ".yy...t...yy.", "...kkkkkkk...", "..kwkwkwkwk..", "...kkkkkkk..."],
    "wail": ["kk.kk...kk.kk", "..kk.....kk..", "kk.kk...kk.kk", "......t......", "...kkkkkkk...", "...kwddwdk...", "....kttkk....", ".....kkk....."],
}


def patch(a: Big, m: np.ndarray, spots: Sequence[tuple[float, float, float, float, Ramp]]) -> None:
    """삼색 얼룩. (x, y, 반폭, 반높이, 빛깔)"""
    for x, y, rx, ry, c in spots:
        x0, y0 = a.at(x, y)
        wob = 1 + 0.1 * np.sin(a.xx * 1.3 + a.yy * 0.9)
        a.swap(m & (np.hypot((a.xx - x0) / rx, (a.yy - y0) / ry) < wob), FUR, c)


def cat_ear(a: Rig, x: float, y: float, dx: float, h: float, ramp: Ramp, cut: bool = False, w: float = 4) -> None:
    """(x, y)는 귀뿌리, dx는 끝이 쏠린 쪽. cut이면 끝이 잘렸다"""
    if cut:
        tip = [(x + dx - 2, y - h * 0.62), (x + dx + 2, y - h * 0.72)]
    else:
        tip = [(x + dx, y - h)]
    slab(a, [(x - w, y + 2), *tip, (x + w, y + 2)], ramp, 3, False, 0.1)
    a.poly([(x - w * 0.4, y + 1), (x + dx * 0.7, y - h * (0.35 if cut else 0.55)), (x + w * 0.45, y + 1)], ROSE[1])


def cat_head(a: Rig, x: float, y: float, mood: str, ears: tuple[Pt, Pt] = ((-1, 8), (1.4, 8)), rx: float = 10.4, ry: float = 7.8) -> None:
    """검은 귀와 주황 귀. 주황 귀는 끝이 잘렸다. ears는 (쏠림, 높이)"""
    cat_ear(a, x - 6.4, y - 5, *ears[0], SOOT)
    cat_ear(a, x + 6.4, y - 5, *ears[1], RUST, True)
    m = blob(a, x, y, rx, ry, FUR, bias=0.16)
    patch(a, m, [(x - 8, y - 5, 7, 5.6, SOOT), (x + 8.6, y - 4, 7.4, 7, RUST)])
    look(a, x - 0.6, y + (1.6 if len(CAT[mood]) > 5 else 0.6), CAT[mood], EYE)


def cat_tail(a: Rig, pts: Sequence[Pt], rr: Sequence[float], puff: float = 0) -> None:
    """주황 바탕에 끝이 검다. puff는 털이 곤두선 깊이"""
    m = a.limb(pts, rr, RUST, sep=INK, full=True, fur=(puff, 9) if puff else None)
    dye(a, pts, rr, [(0.62, 1.01)], RUST, SOOT, m)
    dye(a, pts, rr, [(0.3, 0.42)], RUST, FUR, m)


def alleycat(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        # 앞발을 가슴 밑에 넣고 식빵처럼 앉았다
        body = slab(a, [(13, 33), (22, 27.4), (35, 26.6), (43.6, 32), (45, 40), (41, 44.4), (13, 44.4), (8.6, 40)], FUR, 9, bias=0.06)
        patch(a, body, [(30, 27, 8, 7, SOOT), (43, 37, 7, 8, RUST), (20, 44, 4, 3, RUST)])
        a.line([(12, 41), (15, 43), (19, 43)], FUR[1], body)
        cat_head(a, 14.6, 34, "bored" if f else "drowse")
        # 꼬리 끝만 까딱인다
        end = [(27, 37), (24, 32)] if f else [(25, 42.4), (20.6, 41)]
        cat_tail(a, [(43, 41), (35, 42.4), *end], [2, 2.1, 2.1, 1.7])
    elif f == 2:
        # 엉덩이를 치켜들고 앞발을 멀리 뻗어 기지개를 켠다
        cat_tail(a, [(40, 22), (43.6, 15), (40, 8), (35, 6)], [2, 2, 2, 1.7])
        part(a, [(36, 28), (37, 37), (34, 43)], [4, 2.6, 2], FUR)
        body = part(a, [(19, 37), (28, 32), (38, 25)], [5.4, 6, 7.4], FUR, 0.06)
        patch(a, body, [(29, 28, 6, 5, SOOT), (42, 22, 6, 6, RUST)])
        part(a, [(41, 28), (43, 36), (40, 43)], [4.4, 2.8, 2.1], FUR)
        for p in ([(18, 37), (12, 42), (3.6, 42.6)], [(23, 38), (18, 42.6), (10, 43)]):
            part(a, p, [2.8, 2.1, 1.9], FUR, 0.1)
        cat_head(a, 14.6, 30, "yawn", ((-2, 6), (3, 6)))
    elif f == 3:
        # 앉은 채로 앞발만 쭉 뻗어 톡 친다
        cat_tail(a, [(41, 40), (43.6, 33), (41, 27), (43.6, 21)], [2, 2, 2, 1.7])
        body = slab(a, [(19, 32), (26, 25), (36, 27), (42.6, 35), (43.4, 41.6), (40, 44.4), (18, 44.4), (15, 40)], FUR, 9, bias=0.06)
        patch(a, body, [(34, 27, 8, 6, SOOT), (43, 38, 6, 7, RUST)])
        part(a, [(22, 40), (18, 43), (14, 43)], [2.6, 2, 1.9], FUR, 0.1)
        cat_head(a, 21, 25, "bored", ((-2.4, 8), (0.6, 8)))
        part(a, [(20, 36), (12, 34), (4.8, 30)], [3, 2.6, 2.8], FUR, 0.14)
        a.px([(3, 30), (4, 28.4), (6, 28)], ROSE[1])
    else:
        # 털을 곤두세우고 홱 돌아본다. 가시는 등에만 세운다. 옆구리까지 세우면 손가락으로 보인다
        spikes = [(9, 40), (9, 33), (11, 27), (13, 25), (13, 20), (18, 21), (20, 15), (24, 18), (28, 13), (30, 18), (35, 16), (34, 22), (37, 24), (35.4, 32), (39, 39), (36, 44.4), (11, 44.4)]
        cat_tail(a, [(35, 41), (41, 37), (42, 27), (40.6, 16)], [2.2, 3, 3.7, 2.4], 0.2)
        body = slab(a, spikes, FUR, 8, False, 0.08)
        patch(a, body, [(30, 18, 9, 7, SOOT), (12, 25, 5, 7, RUST), (40, 40, 6, 7, RUST)])
        cat_head(a, 22, 33, "fright", ((-3.4, 6), (4, 6)))
        for x in (16, 29):
            part(a, [(x, 41), (x - 1, 43)], [2.2, 1.9], FUR, 0.1)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 1:
        streak(a, [[(20, 28), (19, 26)], [(30, 41), (31, 39)]])
    elif f == 2:
        streak(a, [[(5, 22), (2, 20)], [(3, 28), (1, 28)]])
    elif f == 3:
        streak(a, [[(2, 23), (4, 25)], [(8, 23), (8, 25)], [(1, 36), (3, 35)]], BRASS[3])
    elif f == 4:
        streak(a, [[(6, 16), (9, 19)], [(24, 8), (24, 11)]], BRASS[3])
    return a


def alleycat1(f: int) -> Big:
    """성이 났다. 등을 활처럼 세우고 꼬리가 솔이 되었다"""
    a = Rig(FW, FH)

    def brush(pts: Sequence[Pt], w: float) -> None:
        cat_tail(a, pts, [w * 0.8, w * 1.3, w * 1.7, w], 0.22)

    def arch(top: float, dx: float = 0) -> None:
        """솟은 등. 등줄기를 따라 털이 섰다"""
        pts = [
            (11, 31), (13, 24), (13, top + 9), (16, top + 8), (17, top + 3), (20, top + 4), (22, top), (25, top + 2.6), (28, top), (29, top + 4), (33, top + 4),
            (33, top + 9), (37, top + 11), (38, 31), (36, 37), (31, 34), (26, 30), (20, 32), (16, 37),
        ]
        body = slab(a, [(x + dx, y) for x, y in pts], FUR, 8, False, 0.08)
        patch(a, body, [(23 + dx, top + 2, 7, 8, SOOT), (37 + dx, top + 16, 6, 9, RUST)])

    if f in (0, 1):
        b = f * 2
        brush([(34, 31), (39.6, 25), (41.4, 14 - b), (39 + b, 7 - b)], 2.7)
        part(a, [(32, 32), (32, 38), (29, 43)], [3.4, 2.2, 1.9], FUR)
        part(a, [(22, 32), (22, 38), (19, 43)], [3, 2.1, 1.9], FUR)
        arch(9 - b)
        part(a, [(35, 32), (37, 38), (35, 43)], [3.8, 2.3, 2], FUR)
        part(a, [(17, 32), (16, 38), (13, 43)], [3.2, 2.2, 2], FUR)
        cat_head(a, 13, 28 + b * 0.6, "hiss" if f else "growl", ((-4.4, 3), (4.6, 3)))
    elif f == 2:
        # 잔뜩 낮추고 뒷발에 힘을 준다
        brush([(37, 34), (41, 27), (41, 18), (37, 11)], 2.7)
        body = slab(a, [(14, 34), (18, 29), (21, 25), (24, 27), (27, 22), (30, 25), (34, 21), (36, 26), (40, 27), (40, 33), (43, 40), (39, 44.4), (18, 44.4)], FUR, 8, False, 0.08)
        patch(a, body, [(28, 26, 7, 6, SOOT), (41, 32, 6, 8, RUST)])
        part(a, [(35, 38), (38, 42), (33, 43)], [4.6, 2.4, 1.9], FUR)
        part(a, [(20, 40), (14, 43), (9, 43)], [2.6, 2, 1.9], FUR)
        cat_head(a, 15, 34, "growl", ((-4.4, 3), (4.6, 3)))
    elif f == 3:
        # 벌떡 일어서 두 앞발로 마구 할퀸다
        brush([(36, 37), (41, 33), (41.6, 23), (39, 14)], 2.7)
        part(a, [(33, 34), (38, 39), (35, 43)], [4.6, 2.6, 2], FUR)
        body = part(a, [(30, 36), (28, 28), (24, 21)], [7.4, 7, 6], FUR, 0.06)
        patch(a, body, [(32, 24, 5, 7, SOOT), (36, 36, 6, 7, RUST)])
        part(a, [(28, 38), (30, 41), (24, 43)], [3.8, 2.3, 2], FUR)
        cat_head(a, 23, 19, "hiss", ((-4.4, 3), (4.6, 3)))
        part(a, [(15, 27), (9, 18), (6.6, 8)], [2.6, 2.4, 2.9], FUR, 0.1)
        part(a, [(25, 29), (16, 31), (7, 28)], [3, 2.6, 2.9], FUR, 0.14)
        for x, y in ((5, 8), (6, 28)):
            for j in (-2, 0, 2):
                part(a, [(x - 1.6, y + j), (x - 3.6, y + j * 1.5 + 1)], [0.8, 0.5], [IV[2], WHITE])
    else:
        # 헛손질하다 제 꼬리를 밟고 벌렁 나자빠졌다
        brush([(34, 41), (40, 39), (42, 30), (43, 22)], 2.4)
        body = slab(a, [(15, 38), (18, 33), (26, 31), (34, 32), (39, 38), (36, 44.4), (17, 44.4)], FUR, 8, bias=0.08)
        patch(a, body, [(35, 34, 6, 5, SOOT), (22, 44, 6, 4, RUST)])
        for p in ([(32, 35), (36, 28), (34, 21)], [(27, 34), (28, 26), (25, 19)]):
            part(a, p, [3.2, 2.3, 2.3], FUR)
            a.px([(p[2][0] - 1, p[2][1] - 1), (p[2][0] + 1, p[2][1] - 1), (p[2][0], p[2][1] + 0.6)], ROSE[1])
        part(a, [(20, 36), (22, 29), (19, 24)], [2.8, 2.2, 2.2], FUR)
        cat_head(a, 13, 35, "wail", ((-4.6, 5), (4.6, 4)))
        part(a, [(12, 42), (6, 41), (3.6, 36)], [2.4, 2.1, 2.1], FUR, 0.1)
    plug(a, 3)
    a = finish(a, FOOT)
    if f == 1:
        streak(a, [[(3, 17), (6, 19)], [(9, 13), (10, 16)], [(1, 24), (3, 24)]], BRASS[3])
    elif f == 2:
        streak(a, [[(5, 22), (3, 19)], [(12, 18), (11, 15)], [(1, 29), (3, 30)]])
    elif f == 3:
        streak(a, [[(9, 16), (3, 22)], [(12, 18), (6, 24)], [(4, 34), (10, 38)], [(8, 34), (14, 38)]])
    elif f == 4:
        star(a, 9, 18)
        star(a, 45, 14)
    return a


# ================================================================ 왕: 실 뜨는 양
KW, KH = 176, 144
SHIFT = 15  # 실을 던지고 뿔로 받을 자리를 왼쪽에 둔다. 왕의 좌표는 모두 이만큼 오른쪽으로 옮겨 그린다
KFOOT = 141
WOOL = [PAPER[1], PAPER[2], PAPER[3], IV[3], WHITE]
ROCK = P["rock"]
FACE = [ROCK[2], ROCK[3], ROCK[4], ROCK[5], PAPER[2]]
SNOUT = [ROCK[5], PAPER[2], PAPER[3], IV[3]]
BARE = [ROSE[1], ROSE[2], SKIN[3], GLOW]
HORN = [DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
HOOF = [HAIR[0], HAIR[1], HAIR[2], HAIR[3]]
SEAT = [PUR[0], PUR[1], PUR[2], PUR[3]]
STRIPES: list[Ramp] = [
    [RED[1], RED[2], RED[3]], [BRASS[2], BRASS[3], FIRE[4]], [TEAL[1], TEAL[2], TEAL[3]],
    [IV[2], IV[3], WHITE], [BLUE[2], BLUE[3], BLUE[4]], [PUR[2], PUR[3], PUR[4]],
]
SEAM = DIRT[2]  # 털 덩이 사이의 그늘. 먹선으로 가르면 돌무더기로 보인다

Clump = tuple[float, float, float, float, float, int]  # x, y, 반폭, 반높이, 기울기, 실 가닥 수

FULL: list[Clump] = [
    (104, 23, 18, 17, -30, 4), (84, 32, 18, 16, 50, 4), (126, 36, 18, 17, 40, 4), (138, 60, 16, 17, -70, 4),
    (108, 48, 20, 19, 14, 4), (140, 86, 15, 17, 74, 4), (92, 64, 19, 18, -50, 4), (124, 68, 20, 19, 28, 4),
    (137, 110, 17, 16, -20, 4), (62, 74, 18, 15, 20, 3), (46, 90, 14, 15, 70, 3), (50, 110, 16, 15, -24, 4), (112, 90, 21, 20, -40, 4),
    (78, 92, 20, 19, 24, 4), (114, 113, 20, 14, 18, 3), (82, 114, 19, 13, -14, 3),
]
HALF: list[Clump] = [
    (128, 98, 14, 13, 50, 3), (136, 114, 15, 13, -24, 3), (108, 66, 15, 14, -36, 3), (60, 114, 13, 11, 24, 3), (114, 114, 17, 12, 16, 3),
]
# 덩이에서 빠져나와 늘어진 고리. 겉으로 튀어나와야 구름이 아니라 실로 보인다
CURLS = [
    [(94, 16), (92, 9), (99, 6), (106, 10), (102, 17)], [(134, 26), (142, 20), (148, 26), (144, 34), (137, 33)],
    [(150, 66), (155, 72), (151, 80), (144, 76)], [(100, 78), (92, 82), (92, 91), (101, 94), (108, 88), (104, 80), (116, 74)],
    [(122, 52), (130, 47), (137, 52), (133, 60), (124, 60), (116, 54)], [(126, 98), (120, 104), (124, 112), (134, 110), (136, 102)],
]
BARE_CURLS = [
    [(112, 74), (121, 80), (118, 90), (126, 104), (138, 122), (128, 132)], [(98, 60), (92, 54), (97, 48), (105, 52)],
]
GAZE = {
    # 눈꺼풀을 내리깔고 웃는다. (먼 눈, 가까운 눈)
    "calm": (["..kkkk..", ".kkkkkk.", "kwkkkkwk", "wwkkwkww", "wwkkkkww", ".wwwwww.", "..tttt.."], ["...kkkk...", ".kkkkkkkk.", "kwwkkkkwwk", "wwwkkwkwww", "wwwkkkkwww", ".wwwwwwww.", "...tttt..."]),
    # 감은 눈은 밝은 눈꺼풀을 깔아야 회갈색 얼굴에 묻히지 않는다
    "stitch": ([".mmmmmm.", "mmmmmmmm", "kmmmmmmk", "kkmmmmkk", ".kkkkkk.", "..k..k.."], ["..mmmmmm..", ".mmmmmmmm.", "kmmmmmmmmk", "kkmmmmmmkk", ".kkkkkkkk.", "...k..k..."]),
    "keen": (["kkk.....", "kkkkkk..", "kwkkkkkk", "wwkkwkkk", ".wkkkkw.", "..wwww.."], ["......kkkk", "..kkkkkkkk", "kkkkkkkwkk", "kkwkkwkww.", ".wwkkkkww.", "...wwww..."]),
    "glee": (["..kkkk..", ".kkkkkk.", "kkmmmmkk", "kmmmmmmk", ".mmmmmm.", "........"], ["...kkkk...", ".kkkkkkkk.", "kkmmmmmmkk", "kmmmmmmmmk", ".mmmmmmmm.", ".........."]),
    "ouch": (["kkmmmm..", "mkkkkmmm", "mmmkkkkm", "mkkkkmmm", "kkmmmm..", "........"], ["..mmmmmmkk", ".mmmkkkkm.", "mmkkkkmmmm", ".mmmkkkkm.", "..mmmmmmkk", ".........."]),
}
MUZZLE = {
    "smile": ["k......k......k", "kk....kkk....kk", ".kkkkkk.kkkkkk.", "......ttt......"],
    "purse": ["......k......", "..kkkkkkkkk..", ".kk.......kk.", "............."],
    "laugh": ["k.....k.....k", "kkkkkkkkkkkkk", ".kdddddddddk.", ".kddtttttddk.", "..kdtttttdk..", "...kkkkkkk..."],
    "wail": ["....kkkkk....", "..kkdddddkk..", ".kdddddddddk.", ".kdtttttttdk.", "..kkkkkkkkk..", "............."],
}
# 콧구멍이 보여야 한다. 분홍만 칠하면 입술로 보인다
NOSE = ["tppppppppt", "tpgppppppt", "kkkppppkkk", ".kktpptkk.", "...tkkt...", "....kk...."]


def ribbon(a: Rig, pts: Sequence[Pt], w: float, start: float = 0, pitch: float = 6, flat_: float = 1) -> np.ndarray:
    """뜨던 색동 목도리. 끝이 반듯하고 골지가 길이를 따라 흐른다. start는 줄무늬의 어긋남"""
    s = spline([a.at(*p) for p in pts], 30)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
    dx, dy = a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]
    d = np.hypot(dx, dy)
    j = d.argmin(-1)
    g = np.gradient(s, axis=0)
    g /= np.maximum(np.hypot(g[:, 0], g[:, 1]), 1e-6)[:, None]
    ex, ey = np.take_along_axis(dx, j[..., None], -1)[..., 0], np.take_along_axis(dy, j[..., None], -1)[..., 0]
    side = ex * g[j, 1] - ey * g[j, 0]
    ahead = ex * g[j, 0] + ey * g[j, 1]
    m = (np.abs(side) <= w) & (np.abs(ahead) < 1.2)
    a._sep(m, INK, True)
    # 빛은 왼쪽 위에서 온다. 천이 굽는 자리마다 명암이 바뀐다
    nx, ny = g[j, 1] * side / w, -g[j, 0] * side / w
    lum = -(nx * 0.6 + ny * 0.8)
    tone = np.where(lum > 0.35, 2, np.where(lum < -0.45, 0, 1))
    rib = np.abs((side + w) % 4 - 2) < 0.5
    tone = np.where(rib, np.maximum(tone - 1, 0), tone)
    k = np.floor((run[j] + start) / pitch).astype(int) % len(STRIPES)
    for i, ramp in enumerate(STRIPES):
        a._put(m & (k == i), tone, ramp)
    a.fill(m & (np.abs((run[j] + start) % pitch) < 0.6), HAIR[1])
    return m


def fringe(a: Rig, x: float, y: float, w: float, deg: float, ln: float = 6) -> None:
    """목도리 끝의 술"""
    t = math.radians(deg)
    ux, uy = math.cos(t), -math.sin(t)
    for i, k in enumerate(np.arange(-w + 1.4, w, 3)):
        px, py = x - uy * k, y + ux * k
        part(a, [(px, py), (px + ux * ln, py + uy * ln + 0.6 * (i % 2))], [1.2, 0.9], WOOL[1:4])


def horn(a: Rig, cx: float, cy: float, r: float, w: float, flip: int = 1) -> None:
    """둥글게 말린 뿔. 바퀴가 겹치는 자리에 먹선을 넣는다. flip=-1이면 왼쪽 뿔"""
    n = 13
    pts, rr = [], []
    for i in range(n):
        t = i / (n - 1)
        deg = math.radians(158 - 470 * t)
        q = r * (1 - 0.8 * t)
        pts.append((cx + flip * math.cos(deg) * q, cy - math.sin(deg) * q * 0.96))
        rr.append(w * (1 - 0.72 * t))
    m = part(a, pts, rr, HORN, 0.06)
    inside, t = along(a, pts, rr)
    g = np.zeros_like(m)
    for ax in (0, 1):
        b = np.roll(t, 1, ax)
        g |= (np.abs(t - b) > 0.25) & np.roll(m, 1, ax)
    # 마디. 끝으로 갈수록 촘촘하다
    f = (t ** 0.8 * 15) % 1
    a.tone(m & (f < 0.24), HORN, -2)
    a.tone(m & (f >= 0.24) & (f < 0.46), HORN, 1)
    # 첫 바퀴에 끼운 금테
    a.swap(m & (t > 0.2) & (t < 0.27), HORN, [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]])
    a.fill(m & g, INK)


def hank(a: Rig, x: float, y: float, w: float, h: float, ramp: Ramp, sway: float = 0) -> None:
    """뿔에 건 실타래. (x, y)는 걸린 자리"""
    a.push(sway, (0, 0), (x, y))
    m = slab(a, [(-w * 0.5, -1), (w * 0.5, -1), (w, h * 0.5), (w * 0.86, h * 0.9), (0, h), (-w * 0.86, h * 0.9), (-w, h * 0.5)], ramp, 5, True, 0.06)
    for k in (-0.52, 0.02, 0.54):
        ln = [(k * w * 0.6, 0), (k * w * 1.1, h * 0.5), (k * w, h - 1)]
        a.line([ln[0], ln[1]], ramp[0], m)
        a.line([ln[1], ln[2]], ramp[0], m)
        a.line([(p[0] - 1, p[1]) for p in ln], ramp[-1], m)
    a.limb([(-w * 0.8, h * 0.36), (0, h * 0.42), (w * 0.8, h * 0.36)], [1.4] * 3, WOOL[1:4], sep=INK, full=True, clip=m)
    a.pop()


def glasses(a: Rig, k: float = 1, rot: float = 0, at: Pt = (0, 0)) -> None:
    """코끝에 걸친 반달 금테"""
    a.push(rot, (0, 0), at)
    a.line([(-11 * k, 0), (-6 * k, -2), (0, 0)], INK)
    a.line([(-11 * k, -1), (-6 * k, -3), (0, -1)], BRASS[3])
    lens = {"y": BRASS[3], "o": BRASS[2], "d": BRASS[1], "w": WHITE, "b": P["steel"][4], "k": INK}
    look(a, 4.4 * k, 1.4, ["yyyyyyyyyyy", "obwbbbbbbbo", "owbbbbbwbbo", ".obbbbwbbo.", "..ooooood..", "...kkkkk..."], lens)
    look(a, -14 * k, 1.4, ["yyyyyyyyy", "obwbbbbbo", "owbbbbwbo", ".obbbwbo.", "..ooood..", "...kkk..."], lens)
    a.pop()


def ear(a: Rig, s: int, droop: float, k: float = 1) -> None:
    pts = [(s * 13 * k, 5 * k), (s * 23 * k, (8 + droop * 0.6) * k), (s * 33 * k, (10 + droop) * k)]
    m = part(a, pts, [3 * k, 5.2 * k, 1.8 * k], FACE)
    a.limb([(s * 18 * k, (8 + droop * 0.4) * k), (s * 29 * k, (10 + droop * 0.9) * k)], [2 * k, 1.2 * k], [ROSE[1], ROSE[2]], clip=m)


def ram_head(a: Rig, x: float, y: float, rot: float, gaze: str, mouth: str, droop: float = 0, specs: float | None = 0, swing: float = 0) -> None:
    """왕의 머리. (x, y)는 두 눈 사이"""
    a.push(rot, (0, 0), (x, y))
    horn(a, -23, -9, 11.6, 6, -1)
    ear(a, -1, droop)
    ear(a, 1, droop)
    m = slab(a, [(-14, -14), (0, -17), (13, -14), (17, -4), (14, 6), (6, 15), (-6, 18), (-16, 12), (-18.6, 3), (-17.6, -6)], FACE, 13, bias=0.04)
    a.ell(9, 7, 3.4, 2, [ROSE[1], ROSE[2]], clip=m)
    # 길게 나온 주둥이는 밝은 털이다. 얼굴 앞으로 불룩해야 사람 얼굴로 보이지 않는다
    a.ell(-10.6, 13.6, 12.4, 10.4, SNOUT, rot=-16, sep=FACE[0], full=True, bias=0.12)
    a.ell(-7, 4, 6, 8, SNOUT[1:], rot=8, bias=0.1, clip=a.shape([(-13, -4), (-2, -4), (3, 12), (-20, 12)], False))
    far, near = GAZE[gaze]
    if gaze != "ouch":
        look(a, -11.6, -5.6, far, EYE)
        look(a, 5.4, -5.6, near, EYE)
    look(a, -12, 9.4, NOSE, EYE)
    look(a, -11.6, 15.6 + (len(MUZZLE[mouth]) - 4) * 0.5, MUZZLE[mouth], EYE)
    if specs is not None:
        glasses(a, 0.92, specs, (-0.6, 2.4))
    horn(a, 26, -11, 14.4, 7.4)
    # 이마에 내려온 털실 앞머리가 뿔뿌리를 덮는다
    for x_, y_, rx, ry, r_, n in [(12, -17, 8.4, 6.6, 34, 2), (-10, -15, 8, 6, -30, 2), (1, -19, 11.6, 8, -8, 3), (-2, -12.6, 6, 3.8, -14, 2)]:
        yarn(a, x_, y_, rx, ry, WOOL, r_, n, SEAM, 0.1, ply=5)
    if gaze == "ouch":
        # 질끈 감은 눈은 기운 앞머리에 가리므로 조금 내려 맨 나중에 찍는다
        look(a, -9.6, -2.6, far, EYE)
        look(a, 6.4, -3, near, EYE)
    hank(a, -31, 3 - rot * 0.05, 6, 24, SKY, swing - rot)
    hank(a, 35, 5, 7, 28, RED, swing - rot)
    a.pop()


def fleece(a: Rig, clumps: Sequence[Clump], curls: Sequence[Sequence[Pt]], dx: float = 0, dy: float = 0, puff: float = 0, lean: float = 0) -> None:
    """털 더미. 덩이마다 실이 다른 쪽으로 감겼다. lean은 위로 갈수록 왼쪽으로 쏠리는 폭"""
    solid = np.zeros((a.h, a.w), bool)
    items = [(x + dx - lean * max(0, 120 - y) / 100, y + dy * max(0, 130 - y) / 100, rx + puff, ry + puff * 0.7, rot, n) for x, y, rx, ry, rot, n in clumps]
    for x, y, rx, ry, rot, _ in items:
        x0, y0 = a.at(x, y)
        t = math.radians(rot)
        u = ((a.xx - x0) * math.cos(t) + (a.yy - y0) * math.sin(t)) / rx
        v = (-(a.xx - x0) * math.sin(t) + (a.yy - y0) * math.cos(t)) / ry
        solid |= np.hypot(u, v) <= 1
    a._sep(solid, INK, True)
    for x, y, rx, ry, rot, n in items:
        # 더미 전체도 한 덩어리로 둥글다. 오른쪽 아래로 갈수록 어둡다
        shade = 0.16 - max(0, (x - 96) * 0.0035) - max(0, (y - 70) * 0.004)
        yarn(a, x, y, rx, ry, WOOL, rot, n, SEAM, shade, ply=6)
    for pts in curls:
        cord(a, [(x + dx - lean * max(0, 120 - y) / 100, y + dy * max(0, 130 - y) / 100) for x, y in pts], 1.8, WOOL, 4, SEAM)


def needle(a: Rig, p: Pt, q: Pt) -> None:
    """커다란 대나무 바늘. p 쪽 끝에 구슬, q가 뾰족한 끝"""
    ln = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / ln, (q[1] - p[1]) / ln
    body = (p[0] + ux * ln * 0.86, p[1] + uy * ln * 0.86)
    m = part(a, [p, body, q], [2, 1.9, 0.6], BAMBOO, 0.1)
    for k in (0.24, 0.5, 0.74):
        x, y = p[0] + ux * ln * k, p[1] + uy * ln * k
        a.line([(x - uy * 2.4, y + ux * 2.4), (x + uy * 2.4, y - ux * 2.4)], LEAF[1], m)
    blob(a, *p, 3.4, 3.4, [RED[1], RED[2], RED[3]], bias=0.2)


def arm(a: Rig, pts: Sequence[Pt], k: float = 1, skin: Ramp = FACE) -> None:
    """팔과 갈라진 발굽"""
    part(a, pts, [5 * k, *[4.4 * k] * (len(pts) - 2), 4 * k], skin, 0.04)
    (px, py), (x, y) = pts[-2], pts[-1]
    n = math.hypot(x - px, y - py) or 1
    ux, uy = (x - px) / n, (y - py) / n
    m = part(a, [(x, y), (x + ux * 5 * k, y + uy * 5 * k)], [4.6 * k, 3.8 * k], HOOF, 0.1)
    a.line([(x + ux * 2 * k, y + uy * 2 * k), (x + ux * 10 * k, y + uy * 10 * k)], INK, m)


def leg(a: Rig, hip: Pt, foot: Pt, socked: bool, k: float = 1, skin: Ramp = FACE) -> None:
    """앞으로 뻗은 뒷다리. 한 짝에만 줄무늬 양말을 신었다. 나머지 한 짝은 어디 갔는지 모른다"""
    (hx, hy), (x, y) = hip, foot
    part(a, [hip, (x + 6 * k, y)], [6 * k, 5 * k], skin, 0.04)
    if socked:
        pts, rr = [(x + 9 * k, y), (x + 2 * k, y), (x - 1 * k, y - 4 * k), (x - 2 * k, y - 9 * k)], [5.4 * k, 6 * k, 5.4 * k, 4 * k]
        m = part(a, pts, rr, CREAM, 0.06)
        dye(a, pts, rr, [(0.0, 0.14), (0.3, 0.46), (0.62, 0.76), (0.88, 1.01)], CREAM, WOOL_R, m)
    else:
        m = part(a, [(x + 3 * k, y), (x, y - 3 * k), (x - 1.6 * k, y - 8 * k)], [5.6 * k, 5.4 * k, 4 * k], HOOF, 0.1)
        a.line([(x - 6 * k, y - 4 * k), (x + 1 * k, y - 5 * k)], INK, m)


def cushion(a: Rig, sink: float = 0) -> None:
    """양의 띠 자리인 비단 방석. 네 귀에 색동 술이 달렸다"""
    m = slab(a, [(24, 126), (50, 121 + sink), (120, 121 + sink), (150, 126), (157, 133), (150, 140.6), (90, 141.6), (28, 140.6), (18, 133)], SEAT, 8, bias=0.05)
    a.limb([(18, 134), (50, 136), (90, 136.6), (130, 136), (157, 134)], [1.3] * 5, [BRASS[1], BRASS[2], BRASS[3]], sep=SEAT[0], full=True, clip=m)
    for x in range(30, 156, 14):
        a.stamp(x, 129.6 if x % 28 == 2 else 130, [(0, -1), (-1, 0), (1, 0), (0, 1)], SEAT[3])
        a.stamp(x, 129.6 if x % 28 == 2 else 130, [(0, 0)], BRASS[3])


def tangle(a: Rig, row: int, wob: float = 0) -> None:
    """풀려서 바닥에 쌓인 실"""
    if row != 1:
        return
    w = wob
    cord(a, [(118, 134), (128, 126 - w), (144, 128), (153, 135), (140, 138.6), (124, 137), (132, 131 + w), (148, 132)], 2, WOOL)
    cord(a, [(104, 137), (116, 131 + w), (134, 134), (150, 138), (156, 131), (148, 124 - w), (138, 128)], 2, WOOL)


@np.errstate(all="ignore")
def yarnsheep(row: int, name: str) -> Big:
    a = Rig(KW, KH)
    a.push(0, (0, 0), (SHIFT, 0))
    bare = row == 1
    clumps = HALF if bare else FULL
    b = 1 if name == "breathe" else 0
    dx, dy, lean = {"strike": (-8, 0, 30), "hurt": (-2, 0, -8), "cast": (0, -3, 0), "ready": (0, 0, -3)}.get(name, (0, -3 * b, 0))
    cushion(a)
    if bare:
        # 털이 풀린 자리로 분홍 맨몸이 드러났다
        tw = lean * 0.6
        m = part(a, [(95 + dx, 111), (92 + dx - tw * 0.4, 94), (84 + dx - tw, 78), (72 + dx - tw * 1.4, 62)], [18, 15, 11, 8], BARE, 0.02)
        for x, y in ((90, 88), (100, 104), (102, 94), (94, 79)):
            a.line([(x + dx - tw * 0.5, y), (x + dx + 3 - tw * 0.5, y + 1)], ROSE[1], m)
    fleece(a, clumps, BARE_CURLS if bare else CURLS, dx, dy, b * 0.8, lean)
    tangle(a, row, 2 * b)
    # ---- 다리와 목도리
    leg(a, (58, 122), (38, 126 + b), True)
    leg(a, (104, 124), (84, 129 - b), False)
    sway = {"breathe": 3, "ready": -2, "strike": 6, "cast": 4, "hurt": -4}.get(name, 0)
    if name == "strike":
        knit = [(98, 104), (86, 110), (66, 118), (60, 132)]
    elif name == "cast":
        knit = [(76, 96), (68, 108), (62, 122), (60, 132)]
    elif name == "hurt":
        knit = [(66, 88), (74, 100), (62, 118), (60, 132)]
    else:
        knit = [(61, 84 + 2 * b), (60 + sway, 100), (59 + sway * 0.6, 118), (60, 132)]
    ribbon(a, [(70, 136), (50, 135.4), (32, 136.4), (12, 135)], 4.4, 20)
    fringe(a, 11, 135, 4.4, 186)
    if name != "ready":
        ribbon(a, knit, 9.4)
    # ---- 팔과 바늘, 머리
    far = (76, 84) if bare else (52, 84)

    def shoulder(x: float, y: float, rx: float = 14, ry: float = 12, rot: float = -34) -> None:
        """팔 뿌리를 덮는 털. 없으면 팔이 통나무처럼 얹힌다"""
        if not bare:
            yarn(a, x, y, rx, ry, WOOL, rot, 3, SEAM, 0.1, ply=5)

    if name in ("idle", "breathe"):
        l, r = (45, 93 + 4 * b), (76, 95 - 4 * b)
        needle(a, (25, 108 + 7 * b), (71, 72 - 3 * b))
        needle(a, (99, 109 - 6 * b), (50, 74 + 4 * b))
        arm(a, [(56, 82) if bare else (50, 82), (38, 92), l])
        arm(a, [(98, 86), (90, 98), r])
        shoulder(104, 84 + b)
        ram_head(a, 62, 46 + 2.4 * b + 6 * bare, 0, "stitch" if b else "calm", "smile", 3 * b, 0, -4 * b)
    elif name == "ready":
        needle(a, (70, 112), (122, 62))
        needle(a, (66, 104), (110, 52))
        ram_head(a, 66, 46 + 6 * bare, 5, "keen", "purse", -3, 0, 4)
        # 제 털에서 실 한 가닥을 길게 뽑아 팽팽하게 당긴다
        cord(a, [(84, 98), (50, 86), (15, 74)], 2, WOOL)
        cord(a, [(14, 74), (8, 82), (13, 92), (7, 102)], 2, WOOL)
        arm(a, [(104, 88), (100, 102), (87, 100)])
        shoulder(109, 86)
        arm(a, [(77, 101), (50, 107), (31, 100), (19, 80)] if bare else [(54, 98), (34, 98), (19, 80)])
        shoulder(57, 100, 11, 9, 20)
        # 뜨던 목도리는 무릎에 내려놓았다
        ribbon(a, [(66, 110), (61, 116), (59, 122), (60, 132)], 9.4)
    elif name == "strike":
        needle(a, (102, 118), (144, 66))
        needle(a, (94, 112), (128, 52))
        arm(a, [(94, 80), (106, 92), (113, 100)])
        shoulder(90, 77, 13, 11, 40)
        arm(a, [(64, 100), (48, 112), (36, 114)])
        shoulder(68, 98, 11, 9, 20)
        ram_head(a, 27, 84, -40, "keen", "purse", -8, None, -34)
    elif name == "cast":
        needle(a, (20, 84), (28, 34))
        arm(a, [far, (38, 78), (26, 66)])
        shoulder(57, 87, 12, 10, 24)
        ram_head(a, 72, 48 + 6 * bare, 6, "glee", "laugh", -4, 0, -8)
        needle(a, (112, 100), (120, 46))
        arm(a, [(98, 88), (110, 90), (116, 78)])
        shoulder(94, 88, 13, 11, 30)
    else:
        needle(a, (108, 98), (134, 60))
        needle(a, (20, 98), (8, 58))
        arm(a, [far, (36, 88), (22, 78)])
        shoulder(57, 87, 12, 10, 24)
        ram_head(a, 72, 48 + 6 * bare, 13, "ouch", "wail", -9, None, 24)
        arm(a, [(100, 90), (112, 94), (118, 84)])
        shoulder(96, 90, 13, 11, 30)
    plug(a, 6)
    a = finish(a, KFOOT)
    if name == "cast":
        # 실을 투망처럼 넓게 던진다
        net = [
            [(39, 57), (32, 40), (38, 20), (56, 8), (74, 10), (74, 21), (65, 20)], [(37, 58), (22, 46), (10, 28), (18, 9), (32, 11), (29, 23), (21, 21)],
            [(35, 60), (22, 55), (8, 60), (4, 72), (14, 76), (17, 68)], [(35, 63), (22, 78), (10, 98), (16, 116), (30, 114), (29, 102), (21, 103)],
        ]
        for ln in net:
            over(a, lambda c, ln=ln: cord(c, ln, 1.8, WOOL, sep=INK))
    elif name == "strike":
        streak(a, [[(150, 18), (166, 28)], [(158, 36), (171, 44)], [(126, 6), (140, 12)]] if not bare else [[(112, 28), (126, 34)], [(120, 40), (132, 45)], [(160, 82), (170, 87)]])
        streak(a, [[(4, 52), (10, 58)], [(2, 66), (8, 69)], [(16, 42), (19, 49)]], BRASS[3])
    elif name == "hurt":
        # 셋째 모습처럼 안경이 벗겨져 날아간다
        over(a, lambda c: glasses(c, 0.92, 24, (32, 36)))
        star(a, 14, 48, n=2)
        star(a, 166, 14 if not bare else 48)
    elif name == "breathe":
        streak(a, [[(34, 98), (30, 95)], [(32, 104), (27, 104)], [(118, 94 + 6 * bare), (121, 90 + 6 * bare)]])
    return a


TINY = {
    # (먼 눈, 가까운 눈, 입)
    "idle": (["...kkk", ".kk...", ".kkkk.", "kwkkwk", "kwkkwk", ".wkkw.", "..ww.."], ["kkk....", "...kk..", ".kkkkk.", "kwwkkwk", "kwwkkwk", ".wwkkw.", "..www.."], [".k..k..k.", "k.kk.kk.k"]),
    "breathe": (["...kk.", ".kk...", "mmmmmm", "kkmmkk", ".kkkk.", "......", "......"], [".kk....", "...kk..", "mmmmmmm", "kkmmmkk", ".kkkkk.", ".......", "......."], ["k..k..k..", ".kk.kk.kk"]),
    "hurt": (["......", "kkmmm.", "mkkkkm", "mmmkkk", "mkkkkm", "kkmmm.", "......"], [".......", ".mmmmkk", "mkkkkkm", "kkkmmmm", "mkkkkkm", ".mmmmkk", "......."], ["..kkkkk..", ".kddtddk.", "..kkkkk.."]),
}


def tiny_head(a: Rig, x: float, y: float, rot: float, name: str, droop: float) -> None:
    """털이 다 풀린 조그만 얼굴. 뿔과 안경은 그대로라 유난히 커 보인다"""
    k = 0.72
    a.push(rot, (0, 0), (x, y))
    horn(a, -17, -7, 9.4, 4.8, -1)
    ear(a, -1, droop, k)
    ear(a, 1, droop, k)
    m = slab(a, [(p * k, q * k) for p, q in [(-14, -14), (0, -17), (13, -14), (17, -4), (14, 6), (6, 15), (-6, 18), (-16, 12), (-18.6, 3), (-17.6, -6)]], FACE, 10, bias=0.06)
    for ex, w in ((7, 2.8), (-11, 2)):
        a.ell(ex, 4.4, w, 1.7, [ROSE[2]], clip=m)
    a.ell(-6.6, 9, 8.6, 7, SNOUT, rot=-16, sep=FACE[0], full=True, bias=0.12)
    far, near, mouth = TINY[name]
    look(a, -7.6, -4.6, far, EYE)
    look(a, 4.6, -4.6, near, EYE)
    look(a, -7.6, 6.6, ["tpgpppt", "kkpppkk", ".ktptk.", "...k..."], EYE)
    look(a, -7, 12, mouth, EYE)
    if name != "hurt":
        # 콧등에 걸린 작은 금테
        look(a, -2, 1.4, ["yyyyyyy.y.yyyyyyyy", "owbbbbo...obwbbbbo", ".obbbo.....obbbbo.", "..ooo.......oooo.."], {"y": BRASS[3], "o": BRASS[1], "w": WHITE, "b": P["steel"][4]})
    horn(a, 19, -8, 11, 5.8)
    # 정수리에 실 한 가닥이 남았다
    yarn(a, 0, -12.4, 7.4, 4, WOOL, -6, 2, SEAM, 0.1)
    cord(a, [(1, -15), (3, -20), (8 + droop * 0.4, -22), (9 + droop * 0.5, -18)], 1.1, WOOL)
    a.pop()


def shorn(name: str) -> Big:
    """셋째 모습. 제 털을 몽땅 짜 넣은 기다란 목도리 하나만 둘렀다"""
    a = Rig(KW, KH)
    a.push(0, (0, 0), (SHIFT, 0))
    b, hurt = name == "breathe", name == "hurt"
    sx, sy = (2, -1) if b else (0, 0)
    cushion(a)
    needle(a, (144, 118), (98, 131))
    needle(a, (150, 126), (104, 124))
    # 등 뒤로 넘어간 자락. 양쪽이 똑같이 늘어지면 줄무늬 다리로 보이므로 몸 뒤에서 바닥으로만 나온다
    ribbon(a, [(92, 121), (106, 128 - b), (122, 134 - b), (138, 133), (152, 134)], 5.4, 12)
    fringe(a, 153, 134, 5.4, -4)
    x, y = 82 + sx, 120 + sy
    body = part(a, [(x + 3, y + 3), (x + 1, y - 14)], [13.6, 10], BARE, 0.1)
    for p, q in ((11, -3), (13, 5)):
        a.line([(x + p, y + q), (x + p + 2, y + q + 1)], ROSE[1], body)
    # 꽁지에만 털이 한 뭉치 남았다
    yarn(a, x + 17, y + 6, 5, 4.4, WOOL, -20, 2, bias=0.1)
    leg(a, (x + 13, y + 11), (x - 1, 133), False, 0.8)
    leg(a, (x - 2, y + 12), (x - 23, 132), True, 0.8)
    if hurt:
        arm(a, [(x - 9, y - 8), (x - 24, y - 10), (x - 30, y - 22)], 0.74)
        arm(a, [(x + 12, y - 8), (x + 26, y - 10), (x + 32, y - 22)], 0.74)
        tiny_head(a, 80, 84, 9, name, -7)
    else:
        # 두 팔로 제 몸을 끌어안았다
        arm(a, [(x - 9, y - 9), (x - 13, y - 1), (x - 2, y + 2)], 0.7)
        arm(a, [(x + 12, y - 9), (x + 16, y), (x + 6, y + 3)], 0.7)
        tiny_head(a, 80 + sx * 0.5, 80 + b * 3, 0, name, 5 + 2 * b)
    # 목을 두 바퀴 감고 왼쪽으로 길게 흘러내린다
    d = 1.5 * b + sy - 9
    ribbon(a, [(105 + sx, 112 + d), (90, 119 + d), (72, 119 + d), (57 + sx, 112 + d)], 5, 21)
    ribbon(a, [(60 + sx, 110 + d), (54 - 2 * b, 114), (52 - b, 125), (40, 134), (8, 135)], 5.4, 8)
    ribbon(a, [(105 + sx, 103 + d), (92, 110 + d), (76, 111 + d), (58 + sx, 103 + d)], 5.4, 3)
    fringe(a, 7, 135, 5.4, 184)
    plug(a, 6)
    a = finish(a, KFOOT)
    if hurt:
        over(a, lambda c: glasses(c.push(0, (0, 0), (SHIFT, 0)), 0.86, 24, (46, 62)))
        star(a, 42, 76, n=2)
        star(a, 140, 60)
    else:
        w = 2 * b
        for px, s in ((50, -1), (138, 1)):
            for k in (0, 5):
                streak(a, [[(px + s * (w + k), 74), (px + s * (w + k + 2), 76), (px + s * (w + k), 78), (px + s * (w + k + 2), 80), (px + s * (w + k), 82)]])
    return a


COLS = [["idle", "breathe", "ready", "strike", "cast", "hurt"], ["idle", "breathe", "ready", "strike", "cast", "hurt"], ["idle", "breathe", "hurt"]]


# ================================================================ 노리개
def charm() -> Cv:
    """대나무 바늘 둘이 꽂힌 털실 뭉치. 24x24"""
    a = Rig(24, 24)

    def stick(p: Pt, q: Pt, c: Ramp) -> None:
        part(a, [p, (p[0] * 0.3 + q[0] * 0.7, p[1] * 0.3 + q[1] * 0.7), q], [0.6, 1.1, 1.1], BAMBOO, 0.2)
        blob(a, *q, 2, 2, c, bias=0.2)

    # 바늘 끝이 뭉치 아래로 나와야 더듬이로 보이지 않고, 뭉치 뒤로 지나야 감은 결이 보인다
    stick((20.6, 21), (3.6, 3.6), [TEAL[1], TEAL[2], TEAL[3]])
    stick((3.2, 21), (20.2, 3.6), [BRASS[1], BRASS[2], BRASS[3]])
    ball = a.ell(12, 13, 6.4, 6.2, [RED[2], RED[2], RED[3]], sep=INK, full=True, bias=0.1)
    # 왼쪽 위는 한쪽으로, 오른쪽 아래는 엇갈려 감았다
    for p, q, r in (((6, 12), (9, 9), (13, 7)), ((6, 16), (10, 12), (16, 9))):
        a.line([p, q, r], RED[1], ball)
    a.fill(ball & (a.xx + a.yy > 26) & (a.xx + a.yy < 28), RED[0])
    a.line([(12, 18), (15, 15), (18, 14)], RED[1], ball)
    a.line([(15, 19), (17, 17)], RED[1], ball)
    cord(a, [(12, 19), (15, 21), (19, 20)], 0.8, RED[2:])
    return finish(a, 23).cv


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "sock": sock, "skein": skein, "onion": onion, "onion+1": onion1, "onion+2": onion2, "alleycat": alleycat, "alleycat+1": alleycat1,
}


def flat(im: Image.Image, k: int, bg: str) -> Image.Image:
    cell = Image.new("RGBA", im.size, rgba(bg))
    cell.alpha_composite(im)
    return cell.resize((im.width * k, im.height * k), Image.Resampling.NEAREST)


def gallery(to: Path, small: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """밝은 바탕과 어두운 바탕, 1배, 검은 윤곽을 한 장에 모은다"""
    light, dark = "#606c3c", "#30281f"

    def black(im: Image.Image) -> Image.Image:
        px = np.array(im)
        px[px[:, :, 3] > 0] = rgba(INK)
        return Image.fromarray(px, "RGBA")

    to.mkdir(parents=True, exist_ok=True)
    page = Image.new("RGBA", (big.width * 2, small.height * 4 + big.height * 3 + 20), rgba(dark))
    page.paste(flat(small, 4, light), (0, 0))
    x, y = small.width * 4 + 10, small.height * 2 + 10
    page.paste(flat(small, 3, dark), (x, 0))
    y = small.height * 3 + 10
    page.paste(flat(small, 1, light), (x, y))
    page.paste(flat(black(small), 1, light), (x + small.width + 10, y))
    page.paste(flat(icon, 8, light), (x + small.width * 2 + 20, y))
    page.paste(flat(icon, 1, dark), (x + small.width * 2 + 230, y))
    y = small.height * 4 + 10
    page.paste(flat(big, 2, dark), (0, y))
    page.paste(flat(big, 1, light), (0, y + big.height * 2 + 10))
    page.paste(flat(black(big), 1, light), (big.width, y + big.height * 2 + 10))
    page.convert("RGB").save(to / "all.png")
    for i in range(0, 7, 2):
        flat(small.crop((0, i * FH, small.width, min(7, i + 2) * FH)), 7, light).convert("RGB").save(to / f"mobs_{i}.png")
    for r in range(len(COLS)):
        for s in range(0, len(COLS[r]), 3):
            flat(big.crop((s * KW, r * KH, (s + 3) * KW, r * KH + KH)), 4, dark if r % 2 else light).convert("RGB").save(to / f"king_{r}_{s}.png")


def inspect(name: str, cv: Cv, foot: int, hang: int = 0) -> None:
    """반투명, 잘림, 바닥 높이를 본다. hang은 땅에서 떠도 되는 높이"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명 픽셀"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    cut = (edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)
    assert not cut.any(), f"{name}: 가장자리 잘림 {int(cut.sum())}px"
    y = int(np.nonzero(px[:, :, 3])[0].max())
    assert foot - hang <= y <= foot, f"{name}: 아래 끝 y={y}, 바닥 {foot}"


def main() -> None:
    mobs = {n: [draw(f).cv for f in range(5)] for n, draw in MOBS.items()}
    kings = [[(shorn(n) if r == 2 else yarnsheep(r, n)).cv for n in cols] for r, cols in enumerate(COLS)]
    small, big, icon = sheet(list(mobs.values()), FW, FH), sheet(kings, KW, KH), charm().im
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big, icon)
    for n, row in mobs.items():
        for f, cv in enumerate(row):
            # 구르거나 튀어 오른 공격 칸만 잠깐 뜬다
            inspect(f"{n} {f}", cv, FOOT, 4 if f == 3 else 0)
    for r, cols in enumerate(COLS):
        for n, cv in zip(cols, kings[r]):
            inspect(f"yarnsheep {r} {n}", cv, KFOOT)
    for im in (small, big, icon):
        assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    top = int(np.nonzero(np.array(kings[0][0].im)[:, :, 3])[0].min())
    save(small, "mobs_yarnyard.png", {"fw": FW, "fh": FH, "rows": list(mobs)})
    save(big, "boss_yarnsheep.png", {
        "fw": KW, "fh": KH, "ox": 88 + SHIFT, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })


if __name__ == "__main__":
    main()
