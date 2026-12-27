"""산신각의 몹 넷(부적나비, 촛농달팽이, 그림 까치, 액막이 북어)과 왕 저주에 걸린 호랑이의 노리개.

실행: python3 tools/art/den_shrine.py [--preview 폴더]
결과: public/assets/mobs_shrine.png/json(48x48, 다섯 칸씩 여섯 줄. 셋째, 넷째 줄은 녹아 가는 촛농달팽이다).
      왕은 tiger_cursetiger.py가 그린다. 여기서 함께 불러 boss_cursetiger.png/json도 다시 뽑는다
칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다. 발바닥 외곽선은 y=45, 부적나비는 떠 있다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

import tiger_cursetiger
from boss_kit import Big, finish, plug
from mob_kit import WHITE, Pt, Ramp, check, face, paint, spline
from pix import INK, OUT, PAL, Cv, off_palette, preview, rgba, save, sheet

P = PAL
DIRT, PAPER, IV, BRASS, RED = P["dirt"], P["paper"], P["ivory"], P["brass"], P["red"]
ROSE, NIGHT, TEAL, PUR, FIRE, BLUE = P["rose"], P["night"], P["teal"], P["purple"], P["fire"], P["blue"]

FOOT = 45  # 발바닥 외곽선이 놓이는 줄


# ================================================================ 함께 쓰는 붓
def over(a: Big, draw: Callable[[Big], object]) -> None:
    """다 그린 그림 위에 따로 외곽선을 두른 조각을 얹는다"""
    c = Big(a.w, a.h)
    draw(c)
    a.cv.paste(c.outline().cv, 0, 0)


def streak(a: Big, lines: Sequence[Sequence[Pt]], c: str = WHITE) -> None:
    """외곽선 없는 움직임 선. 칸 가장자리 한 줄은 비운다"""
    inside = (a.xx > 0) & (a.xx < a.w - 1) & (a.yy > 0) & (a.yy < a.h - 1)
    for ln in lines:
        a.line(ln, c, inside)


def flame(a: Big, tongues: Sequence[tuple[Pt, Pt, Pt, float]], ramp: Ramp = FIRE[1:]) -> None:
    """(뿌리, 중간, 끝, 굵기) 불의 혀를 한 덩어리로 묶는다. 안쪽 층일수록 짧고 밝다"""
    for k, c in enumerate(ramp):
        m = np.zeros((a.h, a.w), bool)
        reach, thick = (1, 0.8, 0.58, 0.36)[k], (1, 0.68, 0.42, 0.24)[k]
        for r, q, t, w in tongues:
            s = spline([(*a.at(*r), w), (*a.at(*q), w * 0.86), (*a.at(*t), 0.4)])
            s = s[: max(2, int(len(s) * reach))]
            u = np.linspace(1, 0.3, len(s)) if k else np.ones(len(s))
            d = np.hypot(a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1])
            m |= (d <= np.maximum(s[:, 2] * thick * u, 0.55)).any(-1)
        if k == 0:
            a._sep(m, INK, True)
        paint(a, m, c)


def grow(m: np.ndarray, r: float) -> np.ndarray:
    """둘레로 r px 넓힌 영역"""
    n = int(np.ceil(r))
    p = np.pad(m, n)
    out = np.zeros_like(p)
    for j in range(-n, n + 1):
        for i in range(-n, n + 1):
            if i * i + j * j <= r * r + 0.3:
                out |= np.roll(p, (j, i), (0, 1))
    return out[n:-n, n:-n]


# ================================================================ 부적나비
FUZZ = [PUR[0], PUR[1], PUR[2], PUR[3]]
RUFF = [IV[1], IV[2], IV[3], WHITE]
MOTH_C = {"k": INK, "w": WHITE, "v": PUR[4], "o": PUR[0], "r": ROSE[2], "m": RED[0], "t": ROSE[2]}

# 부적의 무늬. 좌우가 같은 덩굴무늬이고 글자가 아니다. 왼쪽이 몸에 붙는 쪽
SPELL = [
    "...r.....r...",
    "..r..rrr..r..",
    "..r.r...r.r..",
    "...r..r..r...",
    "....rrrrr....",
    "......r......",
    "..rr..r..rr..",
    ".r..r.r.r..r.",
    ".r...rrr...r.",
    "..r...r...r..",
    "...rr.r.rr...",
    ".....rrr.....",
    "......r......",
    "...rr.r.rr...",
    "..r..rrr..r..",
    "..r..r.r..r..",
    "...rr...rr...",
]

MOTH = [
    ".oooo..oooo.",
    "owwwwoowwwwo",
    "owwwwoowwwwo",
    "okkwwookkwwo",
    "okkwwookkwwo",
    ".owwo..owwo.",
    "............",
    "r..kkkwk...r",
    ".....kk.....",
]
MOTH_BLINK = [
    "............",
    ".oooo..oooo.",
    "ovvvvoovvvvo",
    "ovvvvoovvvvo",
    "kkkkkkkkkkkk",
    ".k..k..k..k.",
    "............",
    "r...kkkk...r",
    "............",
]
# 한쪽 눈을 실눈으로 뜨고 누구 이마에 붙을지 고른다
MOTH_PRAY = [
    "............",
    ".oooo..oooo.",
    "ovvvvoovvvvo",
    "kkkkkoovvvvo",
    "okkwwokkkkkk",
    "okkwwo......",
    ".oooo.......",
    "r..k...k...r",
    "....kkk.....",
]
MOTH_GRIN = [
    "kk........kk",
    "okkk....kkko",
    "owwkkookkwwo",
    "okkwwookkwwo",
    "okkwwookkwwo",
    ".oooo..oooo.",
    "..kkkkkkkk..",
    "r.kwwwwwwk.r",
    "..kmmttmmk..",
    "...kkkkkk...",
]
MOTH_OUCH = [
    ".kkkk.......",
    "kwwwwk......",
    "kwkkwk......",
    "kwkkwk......",
    "kwwwwk......",
    ".kkkk.......",
    "r..kkkkk....",
    "..kmmmmmk...",
    "..kmttttk...",
    "...kkkkk....",
]


def leaf_wing(a: Big, x: int, y: int, side: int, slope: float, curl: float = 0, torn: bool = False, dim: bool = False) -> None:
    """누런 부적 한 장. (x, y)는 몸에 붙는 위 모서리, side는 뻗는 쪽, slope는 바깥으로 갈수록 내려가는 정도.
    기둥마다 위아래로 밀어 그리므로 무늬가 뭉개지지 않는다"""
    w, h = len(SPELL[0]), len(SPELL) + 5
    paper: dict[tuple[int, int], str] = {}
    base = [BRASS[2], BRASS[3], FIRE[4]] if not dim else [BRASS[1], BRASS[2], BRASS[3]]
    for i in range(w):
        dy = round(slope * i + curl * (i / w) ** 2)
        for j in range(h):
            if torn and i + (h - j) * 0.8 < 1:
                continue
            # 바깥 아래 귀퉁이는 말려 올라갔다
            fold = (i - (w - 5)) + (j - (h - 5))
            if fold > 4 or (torn and i > 7 and j > h - 3 - (i - 8) * 2 - (i % 2) * 2):
                continue
            c = base[1]
            if j < 1 or (i == (w - 1 if side < 0 else 0)):
                c = base[2]
            if j == h - 1 or (i == (0 if side < 0 else w - 1)):
                c = base[0]
            if fold in (3, 4) and i > w - 5 and j > h - 6:
                c = base[0] if fold == 3 else PAPER[3]
            if 2 <= j < 2 + len(SPELL) and SPELL[j - 2][i] == "r" and not (i > w - 4 and j > h - 6):
                c = RED[1] if dim else RED[2]
            paper[x + side * i, y + j + dy] = c
    m = np.zeros((a.h, a.w), bool)
    for px, py in paper:
        if 0 <= px < a.w and 0 <= py < a.h:
            m[py, px] = True
    a._sep(m, INK, True)
    for (px, py), c in paper.items():
        a.cv.px(px, py, c)


def feather(a: Big, pts: Sequence[Pt], up: int) -> None:
    """빗살 더듬이"""
    a.limb(pts, [0.9] * len(pts), [PUR[2]], sep=INK, full=True)
    s = spline(pts, 8)
    for k in range(4, len(s), 3):
        a.stamp(s[k][0], s[k][1], [(0, up)], PUR[3])


def moth_body(a: Big, x: float, y: float, tail: Pt) -> None:
    """마디 진 배와 흰 목털"""
    tx, ty = tail
    m = a.limb([(x, y), ((x + tx) / 2 + 0.6, (y + ty) / 2), (tx, ty)], [4.8, 4.4, 1.4], FUZZ, sep=INK, full=True)
    for k in (0.42, 0.68):
        cx, cy = x + (tx - x) * k, y + (ty - y) * k
        a.line([(cx - 5, cy + 0.6), (cx, cy + 1.6), (cx + 5, cy)], BRASS[2], m)


def ruff(a: Big, x: float, y: float, w: float = 6.4) -> None:
    for dx, dy, r in ((-w * 0.8, 0, 2.6), (w * 0.8, -0.4, 2.6), (-w * 0.4, 1.4, 2.8), (w * 0.42, 1.2, 2.8), (0, 2, 2.9)):
        a.ell(x + dx, y + dy, r, r * 0.9, RUFF, sep=INK, full=True, bias=0.1)
    for dx, dy, r in ((-w * 0.8, 0, 2.2), (w * 0.8, -0.4, 2.2), (-w * 0.4, 1.2, 2.4), (w * 0.42, 1, 2.4), (0, 1.8, 2.5)):
        a.ell(x + dx, y + dy, r, r * 0.86, RUFF, bias=0.1)


def nub(a: Big, pts: Sequence[Pt]) -> None:
    """짧은 팔다리"""
    a.limb(pts, [1.3] * len(pts), FUZZ[2:], sep=INK, full=True)


def moth_head(a: Big, x: float, y: float, rows: Sequence[str], shear: float = 0) -> None:
    a.ell(x, y, 7.6, 6.8, FUZZ[1:] + [PUR[4]], sep=INK, full=True, bias=0.02)
    face(a, x - 0.6, y + 0.8, rows, MOTH_C, shear)


def talismoth(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = 2 * f
        s = (-0.62, 0.16)[f]
        y = (15, 9)[f]
        leaf_wing(a, 18, y, -1, s)
        leaf_wing(a, 29, y, 1, s, dim=True)
        moth_body(a, 24, 26 + b, (26 + f * 2, 35 + f))
        feather(a, [(21, 11 + b), (18, 6 + b), (13, 6 + b)], -1)
        feather(a, [(26, 11 + b), (29, 6 + b), (34, 6 + b)], -1)
        moth_head(a, 23, 16 + b, MOTH_BLINK if f else MOTH)
        ruff(a, 23.4, 22.6 + b)
        # 두 손을 가슴 앞에 모으고 다음 이마를 기다린다
        nub(a, [(28.6, 26 + b), (29, 29.4 + b), (24.8, 29.6 + b)])
        nub(a, [(18.6, 26 + b), (18, 29.4 + b), (22, 29.6 + b)])
    elif f == 2:
        # 두 날개를 앞으로 모아 합장한다
        nub(a, [(29, 31), (27, 34), (28, 35.6)])
        nub(a, [(34, 31), (35, 34), (36.4, 35)])
        moth_body(a, 31, 27, (37, 35))
        feather(a, [(29, 13), (28, 7), (32, 4)], -1)
        feather(a, [(33, 13), (37, 8), (42, 8)], -1)
        moth_head(a, 31, 18, MOTH_PRAY)
        ruff(a, 31, 24.6)
        leaf_wing(a, 20, 13, -1, -0.3, dim=True)
        leaf_wing(a, 16, 14, -1, -0.3)
        nub(a, [(28, 29), (24, 31), (20, 29)])
    elif f == 3:
        # 온몸을 펼치고 이마에 날아가 붙는다
        leaf_wing(a, 25, 11, 1, -0.5, -3, dim=True)
        leaf_wing(a, 30, 15, 1, 0.1, 2)
        moth_body(a, 25, 27, (37, 33))
        nub(a, [(27, 31), (26, 36), (22, 38)])
        nub(a, [(31, 32), (33, 36), (30, 39)])
        feather(a, [(18, 14), (20, 8), (25, 6)], -1)
        feather(a, [(12, 14), (12, 8), (16, 4)], -1)
        ruff(a, 20.4, 26.4, 5)
        nub(a, [(12, 26), (8, 28), (3, 26)])
        nub(a, [(18, 30), (13, 33), (8, 34)])
        moth_head(a, 14.6, 19.4, MOTH_GRIN)
    else:
        # 제 날개가 제 이마에 척 붙어 반쪽 얼굴을 덮었다. 남은 눈과 입은 다 보여야 우습다
        leaf_wing(a, 15, 17, -1, -0.2, 2, torn=True, dim=True)
        moth_body(a, 25, 28, (31, 37))
        nub(a, [(21, 30), (17, 32), (14, 36)])
        nub(a, [(26, 32), (25, 35), (22, 37)])
        feather(a, [(18, 14), (13, 11), (9, 5)], -1)
        moth_head(a, 21, 20, MOTH_OUCH)
        ruff(a, 21.6, 27.4)
        leaf_wing(a, 35, 10, -1, -0.2, 2)
        feather(a, [(24, 13), (27, 7), (33, 5)], -1)
        # 한 손으로 귀퉁이를 잡고 떼어 내려 한다
        nub(a, [(26, 33), (34, 36), (39, 32), (36, 28)])
    plug(a, 2)
    # 어느 칸이나 땅에서 넉넉히 떠 있게 한다
    a.cv = a.cv.shift(0, (-1, -2, -1, -1, -2)[f])
    return finish(a, FOOT)


# ================================================================ 촛농달팽이
SLUG = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
SOLE = [TEAL[1], TEAL[2], TEAL[3], P["foxfire"][3]]
WAX = [PAPER[1], PAPER[2], PAPER[3], IV[3], WHITE]
SNAIL_C = {"k": INK, "w": WHITE, "t": TEAL[3], "r": ROSE[1], "p": ROSE[2], "m": RED[0]}

# 불을 이고도 태평하다
SNAIL = [
    ".kkk..kkk.",
    "kttttkttttk"[:10],
    "kkkkkkkkkk",
    "kwkkwkwkkw",
    ".wwww.wwww",
    "..........",
    "r.k....k.r",
    "...kkkk...",
]
SNAIL_BLISS = [
    "..........",
    ".kkk..kkk.",
    "kk.kkkk.kk",
    "k...kk...k",
    "..........",
    "rr......rr",
    "..k.kk.k..",
    "...k..k...",
]
SNAIL_PUFF = [
    "kk......kk",
    ".kkk..kkk.",
    ".wkkw.wkkw",
    ".wwww.wwww",
    "..........",
    "pp......pp",
    "ppp.kk.ppp",
    ".pp....pp.",
]
SNAIL_HA = [
    ".kkk..kkk.",
    "kk.kkkk.kk",
    "k...kk...k",
    "..........",
    ".kkkkkkkk.",
    "r.kmmmmk.r",
    "..kmppmk..",
    "...kkkk...",
]
SNAIL_OUCH = [
    "kk......kk",
    ".kkk..kkk.",
    "...k..k...",
    ".kkk..kkk.",
    "kk......kk",
    "...kkkk...",
    "..kmppmk..",
    "...kkkk...",
]


def swirl(a: Big, x: float, y: float, r: float, m: np.ndarray, flat: float = 1, turns: float = 1.7) -> None:
    """밀랍에 남은 달팽이집의 소용돌이"""
    pts = []
    for t in np.linspace(0, turns * 2 * np.pi, 40):
        k = r * (1 - t / (turns * 2 * np.pi) * 0.86)
        pts.append((x + np.cos(t + 0.6) * k, y + np.sin(t + 0.6) * k * flat))
    a.line(pts, PAPER[0], m)


def drip(a: Big, x: float, y: float, ln: float, w: float = 1.7) -> None:
    """흘러내리다 맺힌 촛농"""
    a.limb([(x, y), (x, y + ln * 0.6), (x, y + ln)], [w * 0.9, w * 0.8, w], WAX[1:], sep=PAPER[0], full=True, bias=0.16)


def candle_fire(a: Big, x: float, y: float, h: float, lean: float = 0, w: float | None = None) -> None:
    """(x, y)는 심지 끝"""
    w = w or h * 0.3
    a.line([(x, y + 3), (x, y)], INK)
    flame(a, [((x, y - w * 0.5), (x + lean * 0.3 - h * 0.05, y - h * 0.5), (x + lean, y - h), w)])


def snuffed(a: Big, x: float, y: float) -> None:
    """불이 꺼진 심지와 가는 연기"""
    a.line([(x, y + 3), (x, y)], INK)
    a.px([(x, y)], FIRE[2])
    a.limb([(x + 1, y - 3), (x + 3, y - 5.4), (x + 0.6, y - 8), (x + 2.4, y - 11)], [1.1, 1.3, 1.1, 0.7], [IV[1], IV[2]], sep=INK, full=True)


def slug(a: Big, head: Pt, neck: Pt, back: float = 43, rise: float = 0, tip: bool = False) -> None:
    """바닥을 기는 몸. 집을 얹기 전에 그린다. tip이면 꼬리 끝이 들려 받침 밖으로 나온다"""
    hx, hy = head
    a.limb([(back, 43.6), (33, 41.6 - rise), (20, 41 - rise * 0.6), neck, (hx + 1.6, hy + 2)], [0.8, 2.6, 4, 5.2, 6], SLUG, sep=INK, full=True)
    # 바닥에 붙은 발은 밝다
    if not rise:
        a.limb([(back + 2, 41) if tip else (back, 44), (back - 3, 43.6), (28, 43.6), (12, 43.4), (7.4, 44)], [0.6, 1.1, 1.4, 1.6, 0.8], SOLE[1:], sep=TEAL[0], bias=0.1)


def slug_head(a: Big, head: Pt, rows: Sequence[str], horn: tuple[Pt, Pt]) -> None:
    """얼굴에 눈이 있고 더듬이 끝에는 촛농 방울이 맺혔다"""
    hx, hy = head
    for i, (dx, dy) in enumerate(horn):
        c = SLUG[:3] if i else SLUG[1:]
        a.limb([(hx + (2.4 if i else -2), hy - 5), (hx + dx * 0.6, hy - 6 + dy * 0.6), (hx + dx, hy - 5 + dy)], [1.4, 1.2, 1.1], c, sep=INK, full=True)
        a.ell(hx + dx, hy - 5.6 + dy, 1.9, 1.9, [PAPER[2], IV[3], WHITE], sep=INK, full=True, bias=0.1)
    a.ell(hx, hy, 7.4, 6.8, [TEAL[1], TEAL[2], TEAL[3], P["foxfire"][3]], sep=INK, full=True, bias=-0.06)
    face(a, hx - 1, hy + 0.6, rows, SNAIL_C)


def dish(a: Big, x: float, y: float, w: float) -> None:
    """등에 얹은 놋쇠 촛대 받침"""
    a.limb([(x - w, y - 1), (x - w * 0.5, y + 0.6), (x + w * 0.5, y + 0.6), (x + w, y - 1)], [1.3, 1.5, 1.5, 1.3], BRASS[1:], sep=INK, full=True, bias=0.1)


def candle(a: Big, x: float, y: float, stage: int, puff: float = 0, pool: bool = True) -> Pt:
    """녹아 가는 달팽이집. (x, y)는 받침 가운데. 심지가 설 자리를 돌려준다"""
    if stage == 0:
        dish(a, x, y, 12)
        m = a.puff(a.shape([(x - 10, y - 2), (x - 9.6, y - 8), (x - 6, y - 11.6), (x - 5.6, y - 17 - puff), (x + 6, y - 17.4 - puff), (x + 6.4, y - 11.6), (x + 10, y - 8), (x + 10.4, y - 2), (x, y - 0.4)], n=6), WAX, 7, sep=INK, full=True, bias=0.04)
        # 촛농은 짧게 맺혀야 소용돌이와 얽혀 글자처럼 보이지 않는다
        swirl(a, x + 0.6, y - 6, 5.6, m, 0.8, 1.5)
        for dx, dy, ln in ((-4.6, -16, 2.6), (4.8, -16, 3.6)):
            drip(a, x + dx, y + dy - puff, ln)
        a.ell(x + 0.2, y - 17 - puff, 6, 2, [FIRE[4], WHITE], sep=PAPER[0], full=True, bias=0.3)
        return x + 0.2, y - 19 - puff
    if stage == 1:
        if pool:
            # 받침을 넘쳐 발치에 고인 촛농
            a.puff(a.shape([(x - 17, 44.6), (x - 16, 42.6), (x - 11, 41.4), (x, 42.6), (x + 9, 41.4), (x + 14, 42.4), (x + 15, 44.6)], n=6), WAX[:4], 3, sep=INK, full=True, bias=0.1)
        dish(a, x, y, 12.4)
        # 기운 쪽은 받침을 덮고 바닥까지 흘러내렸다
        low = 44.6 if pool else y + 1.6
        m = a.puff(a.shape([(x - 11.4, y - 1.6), (x - 10.4, y - 4.4), (x - 6, y - 7), (x - 1.6, y - 7.6), (x - 1, y - 12.6 - puff), (x + 8, y - 10.4 - puff), (x + 9.4, y - 4.4), (x + 12.4, y - 0.6), (x + 15.6, low - 1.6), (x + 14, low), (x + 7, low), (x + 5.4, y + 1), (x + 2, y - 0.4), (x - 4, y - 0.4)], n=6), WAX, 6, sep=INK, full=True, bias=0.04)
        if pool:
            # 흘러내린 촛농과 고인 촛농은 한 덩이다. 먹선으로 가르면 틈처럼 보인다
            paint(a, grow(m, 1) & ~m & a._alpha() & (a.yy > y + 2.4), PAPER[1])
        swirl(a, x - 4.4, y - 3.2, 5, m, 0.62, 1.2)
        for dx, dy, ln in ((0.8, -10.6, 3), (7.4, -9, 6)):
            drip(a, x + dx, y + dy - puff, ln)
        a.ell(x + 3.4, y - 11.2 - puff, 4.8, 1.8, [FIRE[4], WHITE], rot=14, sep=PAPER[0], full=True, bias=0.3)
        return x + 4, y - 13 - puff
    # 집은 납작한 웅덩이가 되었다
    m = a.shape([(x - 15, y + 3.6), (x - 16, y + 1.8), (x - 12, y + 0.8), (x - 11, y - 1.2), (x - 5, y - 2.6), (x, y - 4.4 - puff), (x + 6, y - 3), (x + 10, y - 1.2), (x + 11.4, y + 0.4), (x + 15, y + 1.6), (x + 15.4, y + 3.4), (x + 13, y + 3.8)], n=6)
    a.puff(m, WAX, 5, sep=INK, full=True, bias=0.02)
    swirl(a, x + 0.6, y, 8, m, 0.3, 1.6)
    return x + 0.6, y - 4.4 - puff


def drops(a: Big, items: Sequence[tuple[float, float, float, float]]) -> None:
    """날아가는 촛농. (x, y, 크기, 꼬리 길이). 머리가 둥글어야 방울로 보인다. 갓 튄 것이라 가장자리가 달아 있다"""
    for x, y, r, t in items:
        a.limb([(x + t, y - t * 0.8), (x + t * 0.4, y - t * 0.34), (x, y)], [0.8, r * 0.62, r], [FIRE[2], FIRE[3], FIRE[4], WHITE], sep=INK, full=True, bias=0.02)


def candlesnail(f: int, stage: int = 0) -> Big:
    a = Big(48, 48)
    base = (39, 39.6, 40.6)[stage]
    tall = (7, 9.4, 14)[stage]
    hy = (28.4, 31, 33.6)[stage]
    cx = (30, 30, 29)[stage]
    horn = (((-3.4, -4.6), (4.4, -5.4)), ((-3.6, -3.8), (4.4, -4.4)), ((-4, -2.4), (4, -3)))[stage]
    if f in (0, 1):
        b = f
        slug(a, (11, hy + b), (13, 38), tip=stage == 0)
        w = candle(a, cx, base + b * 0.4, stage, -b * 0.6)
        candle_fire(a, *w, tall + b * 0.6, 2.6 * b - 0.8)
        h2 = tuple((dx + (1 - 2 * i) * b * 1.4 * -1, dy + b * 1.6) for i, (dx, dy) in enumerate(horn))
        slug_head(a, (11, hy + b), SNAIL_BLISS if b else SNAIL, h2)
    elif f == 2:
        # 볼을 부풀려 참는 동안 불꽃이 자란다
        slug(a, (13, hy + 2), (15, 39), tip=stage == 0)
        w = candle(a, cx, base, stage, 0.6)
        x, y = w
        k = (13, 16, 21)[stage]
        a.line([(x, y + 3), (x, y)], INK)
        # 혀를 한 번에 묶어 그려야 불꽃 속에 먹선이 남지 않는다
        flame(a, [((x, y - k * 0.14), (x - k * 0.04, y - k * 0.5), (x + 1.4, y - k), k * 0.25), ((x - 2, y - 1), (x - 4.4, y - k * 0.36), (x - 3.4, y - k * 0.62), k * 0.13), ((x + 2, y - 1), (x + 4.8, y - k * 0.36), (x + 4.4, y - k * 0.6), k * 0.13), ((x, y - 2), (x - 0.4, y - k * 0.4), (x + 0.4, y - k * 0.66), k * 0.2)])
        slug_head(a, (13, hy + 2), SNAIL_PUFF, tuple((dx * 1.3, dy * 0.7) for dx, dy in horn))
    elif f == 3:
        # 등을 앞으로 휙 기울여 뜨거운 촛농을 끼얹는다
        lift = (6, 5, 4)[stage]
        slug(a, (12, 35.4), (17, 40), 44, lift * 0.6)
        a.pose(-(26, 24, 18)[stage], (cx, base), (-5, -lift))
        x, y = candle(a, cx, base, stage, pool=False)
        a.line([(x, y + 3), (x, y)], INK)
        p = a.at(x, y)
        a.pose()
        # 불꽃은 뒤로 눕는다
        k = max(tall, 9.6)
        flame(a, [((p[0] + 0.4, p[1] - 1.4), (p[0] + k * 0.34, p[1] - k * 0.5), (p[0] + k * 0.95, p[1] - k * 0.6), k * 0.28)])
        slug_head(a, (12, 35.4), SNAIL_HA, ((-5.4, -1.4), (0.6, -4.6)))
    else:
        # 불이 꺼져 어리둥절하다
        slug(a, (14, hy + 0.6), (16, 38))
        a.pose(9, (cx, base), (2, 0.4))
        x, y = candle(a, cx, base, stage, -1)
        p = a.at(x, y)
        a.pose()
        snuffed(a, *p)
        slug_head(a, (14, hy + 0.6), SNAIL_OUCH,((-6, -1.4), (6 if stage < 2 else 4, -2.6)))
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 3:
        y = (13, 18, 21)[stage]
        over(a, lambda c: drops(c, ((3.8, y + 7, 2.7, 5), (9, y - (1, 1, 0)[stage], 2.3, 4.6))))
        a.cv.dots([(1, y + 1), (4, y - 4), (1, y + 14), (3, y + 16)], FIRE[4])
    elif f == 4:
        streak(a, [[(5, (17, 19, 21)[stage]), (3, (15, 17, 19)[stage])], [(1, (22, 24, 26)[stage]), (0, (22, 24, 26)[stage])]], WHITE)
    return a


# ================================================================ 그림 까치
SUMI = [INK, NIGHT[1], NIGHT[2]]  # 먹의 짙고 옅음
PIE_C = {"k": INK, "y": BRASS[3], "Y": BRASS[2], "w": WHITE, "r": RED[2], "R": RED[1]}

# 옛 그림의 짐승처럼 부리부리한 눈
PIE = [
    "kk....kk",
    ".kkkkkk.",
    ".kwwwyk.",
    "kwwkkwyk",
    "kwwkkwyk",
    "kywwwwyk",
    ".kyyyyk.",
    "..kkkk..",
]
PIE_BLINK = [
    "..kkkk..",
    ".kyyyyk.",
    "kyyyyyyk",
    "kyyyyyyk",
    "kkyyyykk",
    "kykkkkyk",
    ".kyyyYk.",
    "..kkkk..",
]
PIE_MAD = [
    "kkk.....",
    "wkkkkk..",
    "kwwkkkkk",
    "kwkkwwyk",
    "kwkkwyyk",
    ".kwwwyk.",
    "..kkkk..",
]
PIE_OUCH = [
    ".kkkkkk.",
    "kwwwwwwk",
    "kwkwwkwk",
    "kwwkkwwk",
    "kwwkkwwk",
    "kwkwwkwk",
    "kwwwwwwk",
    ".kkkkkk.",
]


def seal(a: Big, x: float, y: float) -> None:
    """그린 이가 찍은 붉은 낙관. 글자 대신 꽃잎 무늬"""
    a.grid(x, y, ["rrrr", "rwRr", "rRwr", "rrrr"], {"r": RED[2], "R": RED[1], "w": IV[3]})


def mount(a: Big, crease: float, lean: float = 0, r: float = 1.8, thick: int = 1) -> None:
    """먹그림 둘레에 흰 종이를 남겨 오려 낸 꼴로 만든다. crease에 접힌 자국이 지고 그 오른쪽은 그늘진다"""
    art = np.array(a.cv.im)
    ink = art[:, :, 3] > 0
    wide = grow(ink, r + 1.6)
    paper = ~grow(~wide, 1.6)
    line = crease + (a.yy - 24) * lean
    dark = a.xx > line
    out = np.zeros_like(art)
    # 종이의 두께. 오른쪽과 아래로 한 점만 보인다
    edge = np.zeros_like(paper)
    for k in range(1, thick + 1):
        edge[:, k:] |= paper[:, :-k]
    out[edge] = rgba(IV[0])
    out[paper] = rgba(IV[3])
    out[paper & dark] = rgba(IV[2])
    out[ink] = art[ink]
    for c, d in ((WHITE, IV[3]), (IV[3], IV[2]), (NIGHT[1], INK), (BLUE[3], BLUE[2])):
        out[ink & dark & (art == rgba(c)).all(-1)] = rgba(d)
    fold = (np.abs(a.xx - np.floor(line)) < 0.5) & paper
    lit = (out[:, :, :3].astype(int).sum(-1) > 420) & fold
    out[lit] = rgba(IV[1])
    out[fold & ~lit] = rgba(NIGHT[2])
    a.cv.im = Image.fromarray(out, "RGBA")
    a.pose()


def quill(a: Big, pts: Sequence[Pt], w: float, dry: bool = True, c: Ramp = SUMI) -> None:
    """한 붓에 그은 깃. 끝에서 붓이 갈라진다"""
    n = len(pts) - 1
    m = a.limb(pts, [w * (0.7 + 0.3 * (i > 0)) for i in range(n + 1)], [c[0], c[1]], sep=IV[3], full=True, bias=0.05)
    if dry:
        s = spline(pts, 12)
        # 갈라진 자리가 길면 속이 빈 고리로 보인다
        q = s[int(len(s) * 0.8) :]
        a.line([tuple(v) for v in q], IV[2], m)


def pie_legs(a: Big, legs: Sequence[tuple[Pt, Pt]]) -> None:
    for (hx, hy), (x, y) in legs:
        paint(a, a.wedge([(hx, hy), (x + 1, y)], 1.5, 0.9), INK)
        paint(a, a.wedge([(x + 2.6, y), (x - 3.6, y)], 1, 0.8), INK)


def pie_head(a: Big, x: float, y: float, rows: Sequence[str], gape: float = 0, tilt: float = 0) -> None:
    a.pose(tilt, (x, y))
    a.ell(x, y, 6.8, 6.4, SUMI, bias=-0.1)
    # 두 붓에 그은 굵은 부리
    paint(a, a.wedge([(x - 5, y), (x - 9, y - gape * 0.2), (x - 13.4, y + 1.2 - gape * 0.4)], 2.9, 0.7), INK)
    if gape:
        paint(a, a.wedge([(x - 4, y + 3), (x - 9, y + 2.6 + gape * 0.7), (x - 11, y + 3 + gape)], 1.8, 0.7), INK)
        paint(a, a.wedge([(x - 5, y + 2.4), (x - 9, y + 1.6 + gape * 0.4)], 1.4, 0.7), RED[2])
    else:
        a.line([(x - 6, y + 1.4), (x - 11, y + 1.6)], NIGHT[3])
    a.pose()
    face(a, *a.at(x - 0.6, y - 0.6), rows, PIE_C)


def papermagpie(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        # 치켜든 긴 꼬리
        # 가운데 깃을 맨 나중에 얹어야 셋이 다 뿌리까지 이어진다
        tips = ((32, 7), (43, 15), (38.4, 9)) if b else ((36, 7), (44.4, 17), (42, 10))
        for tip, w in zip(tips, (1.6, 1.6, 1.8)):
            quill(a, [(30, 31), (34.6 - b, 23 + b), tip], w, tip == tips[2])
        pie_legs(a, (((21, 36), (18, 42)), ((27, 36), (28, 42))))
        body = a.ell(23.4, 27.4 + b, 8.4, 9.6, [IV[2], IV[3], WHITE], bias=0.14)
        a.ell(20.4, 20 + b, 7.4, 5.4, SUMI, bias=-0.1)
        a.line([(16, 32 + b), (18, 36), (22, 37)], INK, body)
        # 접은 날개. 어깨는 희고 끝은 푸르다
        a.limb([(27, 21 + b), (31, 27 + b), (32, 35 + b * 0.4)], [4, 4.4, 1], SUMI, sep=IV[3], full=True, bias=-0.1)
        a.limb([(26.4, 20.6 + b), (28, 25 + b)], [1.7, 1.2], [WHITE])
        for p in (((30, 25 + b), (31.4, 32 + b)), ((33, 26 + b), (33, 32 + b))):
            a.line(p, BLUE[3])
        seal(a, 19, 30 + b)
        pie_head(a, 17.4, 13.4 + b, PIE_BLINK if b else PIE)
        mount(a, 24, 0.1)
    elif f == 2:
        # 종이학으로 접힌다. 먹 자국은 접힌 면마다 어긋난다
        def pane(pts: Sequence[Pt], c: str) -> None:
            a.poly(pts, c, sep=INK, full=True)

        # 꼬리
        pane([(29, 34), (46, 17), (36, 41)], IV[1])
        pane([(38.6, 24.6), (46, 17), (41.6, 28)], INK)
        # 먼 날개
        pane([(28, 33), (42, 5), (37, 35)], IV[1])
        pane([(36.6, 16), (42, 5), (40.6, 17)], NIGHT[2])
        # 목
        pane([(19, 40), (12, 17), (20, 15), (28, 34)], IV[1])
        pane([(19, 40), (12, 17), (16, 16), (24, 36)], WHITE)
        # 몸
        pane([(16, 34), (26, 44), (39, 36), (28, 31)], IV[1])
        pane([(16, 34), (26, 44), (27, 33)], IV[3])
        # 앞 날개
        pane([(18, 36), (31, 3), (36, 36.4)], WHITE)
        pane([(28, 36), (31, 3), (36, 36.4)], IV[2])
        pane([(27.8, 12), (31, 3), (32.4, 12)], INK)
        pane([(26.6, 15), (27.8, 12), (32.4, 12), (33, 15)], BLUE[3])
        # 접어 내린 머리
        pane([(11, 14), (1, 22), (13, 20)], INK)
        a.line([(11, 17), (4, 21)], NIGHT[4])
        pane([(9, 9), (16, 5), (21, 10), (19, 20), (11, 19)], INK)
        pane([(16, 5), (21, 10), (19, 20)], NIGHT[2])
        face(a, 14.4, 12.4, PIE_MAD, PIE_C)
        seal(a, 24, 30)
    elif f == 3:
        # 접힌 몸을 확 펼치며 날 선 날개로 벤다
        for tip, w in (((45, 20), 1.6), ((41, 35), 1.6), ((45, 28), 1.8)):
            quill(a, [(31, 25), (38, 25), tip], w, False)
        paint(a, a.wedge([(31, 31), (36, 37), (41, 40)], 1.5, 0.8), INK)
        paint(a, a.wedge([(27, 32), (30, 39), (34, 42)], 1.5, 0.8), INK)
        a.pose(-24, (27, 26))
        a.ell(27, 26, 8, 8.4, [IV[2], IV[3], WHITE], bias=0.14)
        a.ell(23, 21, 6.4, 5, SUMI, bias=-0.1)
        a.pose()
        # 뒤로 펼친 날개와 앞으로 후린 날개. 부챗살처럼 접힌 자국이 진다
        tips = ((30, 3), (35, 3), (40, 6), (44, 11))
        for p, q, c in zip(tips, tips[1:], (INK, WHITE, BLUE[2])):
            a.poly([(32, 25), p, q], c, sep=INK, full=True)
        pie_head(a, 18, 14.4, PIE_MAD, 5, 4)
        tips = ((3, 30), (3, 36), (7, 41), (15, 42.6))
        for p, q, c in zip(tips, tips[1:], (INK, WHITE, BLUE[2])):
            a.poly([(33, 25), p, q], c, sep=INK, full=True)
        mount(a, 36, -0.2, 1)
    else:
        for tip, w in (((38, 15), 1.6), ((43, 29), 1.6), ((42, 21), 1.8)):
            quill(a, [(31, 32), (36, 27), tip], w, False)
        pie_legs(a, (((21, 36), (15, 42)), ((28, 36), (31, 42))))
        a.ell(25, 29, 9.4, 8.6, [IV[2], IV[3], WHITE], bias=0.14)
        a.ell(22, 24, 7.4, 4.6, SUMI, bias=-0.1)
        a.limb([(29, 24), (34, 29), (36, 36)], [3.6, 4, 1], SUMI, sep=IV[3], full=True, bias=-0.1)
        a.limb([(28.4, 23.6), (30, 28)], [1.7, 1.2], [WHITE])
        seal(a, 21, 31)
        pie_head(a, 20, 14.6, PIE_OUCH, 4, 10)
        mount(a, 27, 0.05)
        crumple(a, 21)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(6, 6), (4, 3)], [(12, 4), (12, 1)], [(38, 6), (40, 3)]], WHITE)
    elif f == 3:
        a.cv.dots([(4, 20), (3, 21), (2, 23), (1, 25), (5, 19), (6, 18), (1, 26), (1, 27)], WHITE)
        streak(a, [[(8, 45), (4, 44)], [(1, 41), (2, 43)]], WHITE)
    elif f == 4:
        streak(a, [[(37, 9), (40, 6)], [(41, 13), (45, 11)]], WHITE)
    return a


def crumple(a: Big, top: int) -> None:
    """top 아래를 병풍처럼 접어 찌그러뜨린다. 네 줄마다 꺾이고 면마다 밝기가 갈린다"""
    src = np.array(a.cv.im)
    out = src.copy()
    out[top:] = 0
    shade = {rgba(WHITE): IV[2], rgba(IV[3]): IV[1], rgba(IV[2]): IV[0], rgba(NIGHT[2]): INK, rgba(BLUE[3]): BLUE[2]}
    for y in range(top, a.h):
        k = (y - top) % 8
        dx = k if k < 4 else 8 - k
        # 양 끝을 비워 두어야 밀려난 점이 반대편에 나타나지 않는다
        row = np.pad(src[y], ((4, 4), (0, 0)))[6 - dx : 6 - dx + a.w].copy()
        if k >= 4:
            for c, d in shade.items():
                row[(row == c).all(-1)] = rgba(d)
        out[y] = row
    a.cv.im = Image.fromarray(out, "RGBA")


# ================================================================ 액막이 북어
HIDE = [DIRT[2], PAPER[0], PAPER[1], PAPER[2]]
YARN = [IV[1], IV[2], IV[3], WHITE]
FIN = [DIRT[2], DIRT[3], DIRT[4]]
FISH_C = {"k": INK, "w": WHITE, "v": IV[2], "d": DIRT[0], "g": PAPER[3]}

# 잠을 못 자 퀭하다
FISH = [
    "..ddddd..",
    ".dkkkkkd.",
    "dkwwwwwkd",
    "dkwkkwwkd",
    "dkwkkwwkd",
    "dkvwwwvkd",
    ".dkkkkkd.",
    "d.ddddd.d",
    ".d.....d.",
    "..ddddd..",
]
FISH_BLINK = [
    ".........",
    "..ddddd..",
    ".dgggggd.",
    "dgggggggd",
    "dkgggggkd",
    "dgkkkkkgd",
    ".dgggggd.",
    "d.ddddd.d",
    ".d.....d.",
    "..ddddd..",
]
FISH_MAD = [
    "kk.......",
    ".kkk.....",
    ".dkkkkk..",
    "dkwwkkkk.",
    "dkwkkwwkd",
    "dkwkkwwkd",
    "dkvwwwvkd",
    ".dkkkkkd.",
    "..ddddd..",
]
FISH_OUCH = [
    "..kkkkk..",
    ".kwwwwwk.",
    "kwkwwwkwk",
    "kwwkwkwwk",
    "kwwwkwwwk",
    "kwwkwkwwk",
    "kwkwwwkwk",
    ".kwwwwwk.",
    "..kkkkk..",
]


def yarn(a: Big, p: Pt, q: Pt, w: float, n: int = 6, slack: float = 0) -> None:
    """몸에 칭칭 감은 실타래. p에서 q로 내려가며 감긴다"""
    for i in range(n):
        k = i / (n - 1)
        x, y = p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k
        r = w * (0.92 + 0.12 * np.sin(np.pi * k)) + (slack if i % 2 else 0)
        t = 1.4 if i % 2 else 0.8
        a.limb([(x - r, y - t * 0.4), (x, y + t), (x + r, y - t)], [1.3, 1.6, 1.3], YARN, sep=IV[0], full=True, bias=0.16)


def fin(a: Big, p: Pt, q: Pt, tips: Sequence[Pt], web: float = 0.8) -> None:
    """마른 지느러미. p와 q가 몸에 붙는 양 끝이고, 살 사이가 톱니처럼 패였다.
    web이 1에 가까울수록 덜 패인다. 깊이 패인 꼬리는 발톱 달린 발로 보인다"""
    edge: list[Pt] = []
    k = (1 - web) / 2
    for t, u in zip(tips, [*tips[1:], None]):
        edge.append(t)
        if u:
            edge.append(((t[0] + u[0]) / 2 * web + (p[0] + q[0]) * k, (t[1] + u[1]) / 2 * web + (p[1] + q[1]) * k))
    m = a.puff(a.shape([p, *edge, q], False), FIN, 4, sep=INK, full=True, bias=0.12)
    n = len(tips) - 1
    for i, t in enumerate(tips):
        k = i / n
        a.line([(p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k), t], DIRT[2], m)


def fish(a: Big, rows: Sequence[str], jaw: float = 0, cinch: float = 0, slack: float = 0) -> None:
    """갈라진 꼬리로 선 북어. 목이 없는 방추형 몸이라야 물고기로 보인다. 자세는 a.pose로 기울인다.
    꼬리만 땅에 두고 몸은 3px 가라앉힌다. 그 자리옮김이 a에 남으므로 이어 그리는 매듭도 함께 내려간다"""
    fin(a, (23.4, 35), (28.8, 35), ((12, 41), (14.6, 44.4), (21, 44.4), (26, 40.6), (31, 44.4), (37.4, 44.4), (40, 41)), 0.94)
    a.off = (a.off[0] - math.sin(a.ang) * 3, a.off[1] + math.cos(a.ang) * 3)
    # 대구 식구답게 등지느러미가 둘
    fin(a, (32, 12), (33, 21), ((40, 10), (41, 15.4), (39, 20)), 0.92)
    fin(a, (32, 25), (29.6, 35), ((39, 25), (38.6, 30), (35, 34)), 0.92)
    fin(a, (20, 33), (19, 26), ((14, 34), (12.6, 30.4)))
    c = cinch
    # 두 턱 사이가 트여야 윤곽만으로도 입을 떡 벌린 것이 보인다
    body = a.shape([(15, 3), (20, 1.8), (27, 3.2), (32.6, 9), (34.4 + c, 17), (33.6 + c, 25), (30.4, 33), (28.2, 39), (24, 39), (21, 33), (17.6 - c, 26), (16.4 - c, 19), (12.6, 14 + jaw * 0.7), (8.4 - jaw * 0.2, 9.8 + jaw), (11.6, 8.8 + jaw), (18, 13 + jaw * 0.3), (22.4, 13.6), (22, 9), (17.6, 6)], n=6)
    mouth = a.shape([(17, 5.6), (18, 8.6 + jaw * 0.3), (13.6, 10 + jaw * 0.9), (18.4, 14.6 + jaw * 0.3), (24, 14), (23.4, 8)], n=6) & ~body
    a.puff(body, HIDE, 9, sep=INK, full=True, bias=0.06)
    # 흰 배, 등의 얼룩, 말라 쪼그라든 결
    a.limb([(25, 38), (21.6, 30), (19.4, 21), (15, 13.4 + jaw * 0.7)], [1, 2.6, 2.8, 1.4], [PAPER[2], PAPER[3], IV[3]], clip=body, bias=0.2)
    for x, y in ((31, 14), (33, 19), (30, 21), (32, 25), (29, 6), (30, 31)):
        a.stamp(x, y, [(0, 0), (1, 0), (0, 1)], DIRT[2])
    paint(a, mouth, RED[0])
    a._sep(mouth, INK, True)
    # 말라붙은 혀와 몇 안 남은 이빨. 이보다 많으면 입속이 얼룩으로 뭉개진다
    a.limb([(21.4, 12), (18.4, 11 + jaw * 0.4)], [1.3, 0.9], [ROSE[0], ROSE[1]], clip=mouth)
    for x, y in ((18, 6.4), (21, 7.4)):
        a.stamp(x, y, [(0, 0), (0, 1)], WHITE)
    a.stamp(15.4, 11 + jaw * 0.7, [(0, 0), (0, -1)], WHITE)
    # 아가미뚜껑
    a.line([(33, 11), (32, 17), (28, 20.4), (23, 20.6), (19, 18)], DIRT[1], body)
    a.line([(33, 12), (32.4, 17.4), (28, 21.4), (23, 21.6), (19, 19)], PAPER[3], body)
    yarn(a, (25.6, 25), (25.6, 33.6), 7.6 - c * 1.4, 5, slack)
    face(a, 27.4, 11, rows, FISH_C)


def driedfish(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        a.pose(-2 * b, (26, 44), (0, b))
        fish(a, FISH_BLINK if b else FISH, -0.8 * b)
        # 매듭과 늘어진 실 끝
        a.limb([(21, 27), (17 - b * 2, 31), (18 - b * 3, 36)], [1.2, 1.2, 1], YARN[1:], sep=INK, full=True)
        a.limb([(21, 27), (14 - b, 28), (13 - b * 3, 33)], [1.2, 1.2, 1], YARN[1:], sep=INK, full=True)
        a.ell(21, 27, 2.2, 2, YARN, sep=INK, full=True)
        a.pose()
    elif f == 2:
        a.pose(5, (26, 44))
        fish(a, FISH_MAD, -1, 1.4)
        a.pose(0, (0, 0), (0, 2))
        # 두 지느러미로 실 끝을 팽팽히 당긴다
        a.limb([(24, 30), (13, 29), (4, 26)], [1.1, 1, 1], YARN[1:], sep=INK, full=True)
        a.limb([(28, 30), (38, 31), (45, 28)], [1.1, 1, 1], YARN[1:], sep=INK, full=True)
        a.ell(25, 30, 2.4, 2.2, YARN, sep=INK, full=True)
        fin(a, (19, 22), (19, 28), ((9, 22), (5, 26), (8, 30)))
        fin(a, (34, 22), (33, 28), ((42, 23), (45, 28), (41, 32)))
        a.pose()
    elif f == 3:
        # 꼬리를 딛고 장작처럼 온몸으로 후려친다
        a.pose(-62, (26, 43), (17, -7.6))
        fish(a, FISH_MAD, 1.4)
        a.pose()
    else:
        # 뻣뻣한 채로 넘어가며 실이 풀린다
        a.pose(17, (26, 44), (-4, 0))
        fish(a, FISH_OUCH, 3, 0, 1.4)
        a.pose()
        a.limb([(16, 32), (9, 34), (6, 40), (11, 42.6), (15, 39)], [1.1] * 5, YARN[1:], sep=INK, full=True)
        a.limb([(30, 30), (40, 30), (44, 35), (40, 39)], [1.1] * 4, YARN[1:], sep=INK, full=True)
    plug(a, 2)
    a = finish(a, FOOT)
    if f == 2:
        streak(a, [[(3, 20), (1, 18)], [(45, 22), (47, 20)]], WHITE)
    elif f == 3:
        streak(a, [[(8, 12), (13, 7), (20, 4)], [(4, 16), (6, 13)], [(24, 9), (29, 7)]], WHITE)
    elif f == 4:
        a.cv.dots([(4, 8), (5, 8), (2, 14), (3, 15), (40, 21), (8, 3), (44, 24)], DIRT[5])
    return a


# ================================================================ 노리개
def charm() -> Cv:
    """떼어 낸 부적. 반으로 찢긴 붉은 부적이고 글자 없이 무늬만 있다. 24x24"""
    cv = Cv(24, 24)
    # 위쪽 절반. 아래쪽 절반은 이것을 뒤집은 것이라 맞대면 덩굴무늬 하나가 된다
    vine = [
        ".............",
        "..ggg...ggg..",
        ".g...g.g...g.",
        ".g.g.g.g.g.g.",
        ".g.gg...gg.g.",
        "..g...g...g..",
        "....ggggg....",
        "......g......",
        "......g......",
        "......g......",
    ]
    tear = [10, 9, 8, 8, 9, 10, 9, 8, 7, 8, 9, 8, 7]  # 기둥마다 위쪽 조각의 길이
    for i, n in enumerate(tear):
        for part, rows in ((0, range(n)), (1, range(17 - n))):
            for j in rows:
                # 위 조각은 오른쪽이, 아래 조각은 왼쪽이 조금 들렸다
                x, y = (2 + i, 2 + j - i // 7) if part == 0 else (8 + i, 21 - j + i // 7 - 1)
                c = BRASS[3] if j < len(vine) and vine[j][i] == "g" else RED[3] if i == 0 else RED[1] if i == 12 else RED[2]
                # 찢긴 자리에는 종이의 흰 속살이 일어난다
                if j == len(rows) - 1:
                    c = PAPER[3]
                cv.px(x, y, c)
    return cv.outline()


# ================================================================ 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "talismoth": talismoth,
    "candlesnail": candlesnail,
    "candlesnail+1": lambda f: candlesnail(f, 1),
    "candlesnail+2": lambda f: candlesnail(f, 2),
    "papermagpie": papermagpie,
    "driedfish": driedfish,
}
# 부적나비는 덮칠 때만 조금 낮게 난다
AIR = {"talismoth": {f: (5 if f == 3 else 8, 14) for f in range(5)}, "driedfish": {3: (0, 3)}, "papermagpie": {3: (0, 3)}}


def main() -> None:
    rows = []
    for name, draw in MOBS.items():
        row = [draw(f).cv for f in range(5)]
        if "--rough" not in sys.argv:
            check(name, sheet([row], 48, 48), air=AIR.get(name, (0, 0)))
        rows.append(row)
    mobs = sheet(rows, 48, 48)
    save(mobs, "mobs_shrine.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    assert not off_palette(charm().im), off_palette(charm().im)
    if "--mobs" not in sys.argv:
        tiger_cursetiger.main()
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        king = Image.open(OUT / "boss_cursetiger.png").convert("RGBA")
        small = Image.new("RGBA", (mobs.width + 32, mobs.height), (0, 0, 0, 0))
        small.alpha_composite(mobs, (0, 0))
        small.alpha_composite(charm().im, (mobs.width + 4, 4))
        one = Image.new("RGBA", (max(small.width, king.width), mobs.height + king.height), (0, 0, 0, 0))
        one.alpha_composite(small, (0, 0))
        one.alpha_composite(king, (0, mobs.height))
        for tag, bg in (("field", "#606c3c"), ("cave", "#30281f")):
            preview(one, out / f"shrine_{tag}.png", 2, bg)
            preview(one, out / f"shrine_{tag}_1x.png", 1, bg)
            preview(small, out / f"mobs_{tag}.png", 4, bg)


if __name__ == "__main__":
    main()
