"""접어 둔 방(종이 호랑이 속에 하룻강아지가 숨어 사는 색종이 세상)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_foldroom.py [미리보기 폴더]
- 출력: public/assets/의 tiles_foldroom·props_foldroom(png)와 bg_foldroom.png, tools/art/sheets/의 json
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, rgba, save
from place_snakepit import over
from region_goblin import cell, shade_oval
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ink, lay, mesh, paste_in, rng, spots

ID = "foldroom"
DIRT, IVORY, SKIN, STEEL, BRASS, RED = PAL["dirt"], PAL["ivory"], PAL["skin"], PAL["steel"], PAL["brass"], PAL["red"]
FOX, FIRE, BLUE, TEAL, ROSE, HEAL = PAL["fox"], PAL["fire"], PAL["blue"], PAL["teal"], PAL["rose"], PAL["heal"]
PURPLE, FOXF, LEAF, NIGHT, LACQ, HAIR = PAL["purple"], PAL["foxfire"], PAL["leaf"], PAL["night"], PAL["lacquer"], PAL["hair"]
WATER, GLOW, WHITE = PAL["water"],PAL["glow"][0], PAL["mono"][2]

# 색종이. 그늘, 접힌 쪽, 바탕, 빛 받는 쪽
PINK = [ROSE[0], ROSE[1], ROSE[2], GLOW]
YEL = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
LIME = [LEAF[3], LEAF[4], HEAL[2], HEAL[3]]
SKY = [BLUE[2], BLUE[3], BLUE[4], STEEL[4]]
LILAC = [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]]
ORANGE = [FOX[0], FOX[1], FOX[2], FOX[3]]
AQUA = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
CLEAN = [STEEL[2], STEEL[3], STEEL[4], WHITE]
SCARLET = [RED[0], RED[1], RED[2], RED[3]]
DEEP = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
RAINBOW = [PINK, YEL, LIME, SKY, LILAC, ORANGE]

# 종이 그림자가 떨어진 자리의 빛깔
DIM = {b: a for r in (SKY, AQUA, LILAC, LIME, ORANGE, SCARLET, YEL, PINK) for a, b in zip(r, r[1:])}
DIM |= {WHITE: STEEL[4], STEEL[4]: STEEL[3], STEEL[3]: NIGHT[4], GLOW: SKIN[3], SKIN[3]: SKIN[2], SKIN[2]: ROSE[1], FIRE[4]: BRASS[3], FIRE[3]: BRASS[2],
        BLUE[2]: BLUE[1], TEAL[0]: PAL["water"][0], ROSE[0]: PURPLE[0], PURPLE[1]: PURPLE[0], HEAL[1]: HEAL[0], LEAF[3]: LEAF[2]}

Pt = tuple[float, float]


# ---------------------------------------------------------------- 함께 쓰는 붓

def P(cv: Cv, pts: Sequence[Pt], c: str) -> Cv:
    return cv.poly([(round(a), round(b)) for a, b in pts], c)


def L(cv: Cv, pts: Sequence[Pt], c: str) -> Cv:
    return cv.line([(round(a), round(b)) for a, b in pts], c)


def dim(cv: Cv, mask: np.ndarray) -> None:
    """mask 자리의 색을 한 단계 어둡게 한다"""
    a = np.array(cv.im)
    src = a.copy()
    for k, v in DIM.items():
        a[mask & (src == rgba(k)).all(2)] = rgba(v)
    cv.im.paste(Image.fromarray(a, "RGBA"), (0, 0))


def drop(cv: Cv, one: Cv, dx: int = 2, dy: int = 2, line: str | None = None) -> None:
    """겹친 종이. 뒤 종이에 그림자를 떨어뜨리고 얹는다"""
    m = alpha(one.shift(dx, dy)) & ~alpha(one) & alpha(cv)
    dim(cv, m)
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def bend(x: np.ndarray, xs: Sequence[float], ys: Sequence[float]) -> np.ndarray:
    """점 사이를 반듯하게 돌아 가는 선. 점마다 기울기가 0이라 이웃 칸과 꺾임 없이 이어진다"""
    i = np.clip(np.searchsorted(xs, x, side="right") - 1, 0, len(xs) - 2)
    a, b = np.array(xs, float), np.array(ys, float)
    t = np.clip((x - a[i]) / (a[i + 1] - a[i]), 0, 1)
    return b[i] + (b[i + 1] - b[i]) * t * t * (3 - 2 * t)


# 날개 하나는 위로, 하나는 앞으로 내려온다. 둘을 다 세우면 튤립으로 보인다
CRANE = [
    ".....w.....",
    ".....ww....",
    ".n...wwd..t",
    "hnn..wwdttt",
    "h.nn.wwdt..",
    "...nbbbbt..",
    "...wwwbd...",
    "...wwdd....",
    "...wd......",
    "...d.......",
]


def crane(cv: Cv, x: float, y: float, r: list[str], w: float = 11, line: str | None = INK) -> None:
    """접은 종이학. (x, y)는 왼쪽 위. 작은 것은 글자 지도로 찍고 큰 것은 면으로 접는다"""
    one = Cv(cv.w, cv.h)
    if w < 14:
        one.grid(round(x), round(y), CRANE, {"w": r[3], "d": r[1], "n": r[2], "b": r[2], "t": r[1], "h": r[3]})
    else:
        s = w / 30
        q = lambda *p: [(x + a * s, y + b * s) for a, b in p]
        # 꼬리, 목, 먼 날개, 몸, 가까운 날개
        P(one, q((31, 5), (21, 17), (15, 14)), r[1])
        P(one, q((31, 5), (20, 13), (15, 14)), r[2])
        P(one, q((3, 6), (7, 6), (15, 14), (11, 17)), r[2])
        P(one, q((3, 6), (7, 6), (0, 13)), r[3])
        P(one, q((11, 14), (21, 14), (17, -8)), r[3])
        P(one, q((16, 14), (21, 14), (17, -8)), r[1])
        P(one, q((10, 15), (12, 12), (21, 12), (22, 16), (16, 20)), r[2])
        P(one, q((8, 14), (21, 15), (9, 29)), r[3])
        P(one, q((15, 14.5), (21, 15), (9, 29)), r[2])
        P(one, q((18, 15), (21, 15), (9, 29)), r[1])
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def boat(cv: Cv, x: float, y: float, w: float, r: list[str], line: str | None = INK) -> None:
    """종이배. (x, y)는 돛 꼭대기를 담은 네모의 왼쪽 위, w는 폭"""
    one = Cv(cv.w, cv.h)
    s = w / 22
    q = lambda *p: [(x + a * s, y + b * s) for a, b in p]
    P(one, q((11, 0), (5, 9), (11, 9)), r[3])
    P(one, q((11, 0), (11, 9), (17, 9)), r[1])
    P(one, q((0, 5), (22, 5), (17, 14), (5, 14)), r[2])
    P(one, q((0, 5), (11, 9), (5, 14)), r[3])
    P(one, q((22, 5), (11, 9), (17, 14)), r[1])
    P(one, q((11, 0), (5.5, 8), (11, 9.5)), r[3])
    P(one, q((11, 0), (11, 9.5), (16.5, 8)), r[1])
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def tape(cv: Cv, a: Pt, b: Pt, half: float = 1.6) -> None:
    """이음매에 붙인 반들거리는 테이프"""
    ln = math.hypot(b[0] - a[0], b[1] - a[1])
    ux, uy = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
    x, y = mesh(cv.w, cv.h)
    t, s = (x - a[0]) * ux + (y - a[1]) * uy, (x - a[0]) * -uy + (y - a[1]) * ux
    m = (np.abs(s) <= half) & (t >= 0) & (t <= ln)
    lay(cv, (np.abs(t - ln * 0.35) < 1) + 0.0, [IVORY[3], WHITE], m)
    lay(cv, x * 0, [IVORY[2]], m & ((t < 1) | (t > ln - 1)))


# ---------------------------------------------------------------- 타일

def floor(var: int) -> Cv:
    """펴 놓은 하늘빛 색종이. 접었다 편 금이 옅게 지나고 금의 한쪽 면만 살짝 바랬다"""
    cv = Cv(T, T).rect(0, 0, T, T, BLUE[4])
    # 금은 타일 안에서 끝난다. 밝은 줄과 어두운 줄을 나란히 두면 성냥개비로 보이므로 옅은 면 하나로 접힌 쪽을 알린다
    x, y = mesh(T, T)
    for (ax, ay), (bx, by), wide in {1: [((1, 18), (22, 6), 1.3)], 3: [((4, 2), (15, 22), 1.1)], 5: [((2, 8), (21, 15), 1.1)]}.get(var, []):
        ln = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / ln, (by - ay) / ln
        t, s = ((x - ax) * ux + (y - ay) * uy) / ln, -(x - ax) * uy + (y - ay) * ux
        half = np.maximum(np.sin(np.clip(t, 0, 1) * math.pi) * wide, 0.5)
        lay(cv, x * 0, [STEEL[3]], (t >= 0) & (t <= 1) & (s > -0.5) & (s < half))
    # 종이의 결
    r = rng(8100, var)
    for x, y in spots(8110 + var, 3, 1, T - 5, 7):
        cv.rect(x, y, int(r.integers(2, 4)), 1, STEEL[3])
    return cv


STAR9 = ["....l....", "....m....", "...lmm...", "lllmmmmmd", ".lmmmmmd.", "..mmmmd..", "..mmmmd..", ".lmd.dmd.", ".m.....d."]


def extra(var: int) -> Cv:
    cv = floor(0 if var == 0 else 2)
    if var == 0:
        # 오려 낸 별과 동그라미. 종이가 얇아 그림자는 한 줄이다
        for x, y, r in ((3, 4, YEL),):
            cv.grid(x + 1, y + 1, STAR9, {k: BLUE[3] for k in "lmd"}).grid(x, y, STAR9, {"l": r[3], "m": r[2], "d": r[1]})
        for x, y, d, r in ((14, 13, 7, PINK), (15, 3, 4, LIME), (6, 17, 4, LILAC)):
            cv.oval(x + 1, y + 1, d, d, BLUE[3]).oval(x, y, d, d, r[2])
            cv.line([(x + 1, y + 1), (x + d // 2, y)], r[3])
    else:
        # 크레파스 토막과 끄적인 자국
        pts = [(4, 7), (8, 4), (7, 9), (12, 5), (11, 10), (16, 6), (15, 10), (19, 8)]
        L(cv, pts, ROSE[2])
        one = Cv(T, T)
        P(one, [(6, 17), (14, 13), (16, 16), (8, 20)], SCARLET[2])
        L(one, [(6, 17), (14, 13)], SCARLET[3])
        P(one, [(8, 16), (12, 14), (14, 17), (10, 19)], IVORY[3])
        L(one, [(10, 19), (14, 17)], IVORY[2])
        P(one, [(15, 14), (16, 16), (19, 13), (18, 12)], SCARLET[1])
        dim(cv, alpha(one.shift(1, 1)) & ~alpha(one))
        over(cv, one, SCARLET[0])
    return cv


# 벽 윗면의 꺾인 점. 여섯 점의 고리는 두 장이 함께 쓰고 고리 밖의 면만 타일을 넘어가므로 이음매가 없다
RING = [(3, 3), (14, 1), (22, 7), (20, 19), (9, 22), (1, 13)]
CORE = [(12, 9), (10, 15)]
# 고리와 이웃 타일의 고리 사이를 메우는 면. (점 번호, 옆 타일, 아래 타일)
OUTER = [((1, 0, 0), (2, 0, 0), (0, 1, 0)), ((2, 0, 0), (5, 1, 0), (0, 1, 0)), ((2, 0, 0), (3, 0, 0), (5, 1, 0)), ((3, 0, 0), (4, 1, 0), (5, 1, 0)),
         ((3, 0, 0), (4, 1, 0), (0, 1, 1)), ((3, 0, 0), (0, 1, 1), (2, 0, 1)), ((3, 0, 0), (2, 0, 1), (1, 0, 1)), ((4, 0, 0), (3, 0, 0), (1, 0, 1)),
         ((4, 0, 0), (1, 0, 1), (0, 0, 1))]
# 어두운 면. 기울기로 셈하면 같은 쪽 면이 이어져 사선 줄무늬가 되므로 흩어지게 고른다
DARK_OUT, DARK_IN = (1, 4, 7), ((1, 4), (0, 3))


def wall_top(var: int) -> Cv:
    """접었다 편 두꺼운 색종이의 능선. 산과 골이 번갈아 꺾인다. 세모를 세우면 전나무 숲으로 보인다"""
    cv = Cv(T, T).rect(0, 0, T, T, PURPLE[1])
    dark = [[(RING[k][0] + i * T, RING[k][1] + j * T) for k, i, j in OUTER[n]] for n in DARK_OUT]
    dark += [[RING[k], RING[(k + 1) % 6], CORE[var]] for k in DARK_IN[var]]
    for t in dark:
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                P(cv, [(a + i * T, b + j * T) for a, b in t], PURPLE[0])
    # 봉우리에서 흘러내리는 모서리만 빛을 받는다
    a, b = CORE[var], RING[(5, 1)[var]]
    L(cv, [a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)], PURPLE[2])
    cv.px(*a, PURPLE[3])
    if var == 1:
        # 벽 앞면처럼 접힌 귀. 이것이 없으면 바위로 보인다
        P(cv, [(12, 11), (17, 11), (17, 6)], PURPLE[0])
        P(cv, [(12, 11), (12, 6), (17, 6)], PURPLE[2])
        L(cv, [(12, 6), (15, 6)], PURPLE[3])
    return cv


# 벽에 쌓인 색종이. (아래 끝의 높이, 물결의 폭, 빛깔). 24에서 위아래 칸이 갈리므로 셋째 켜의 끝은 거의 움직이지 않는다
SHEETS_ = [(6, 1.6, AQUA), (14, 2.6, PINK), (21, 0.9, YEL), (31, 2.6, LILAC), (38, 2.2, LIME), (45, 1.4, DEEP)]


def ear(cv: Cv, x: int, y: int, s: int, under: list[str], flip: bool = False) -> None:
    """접힌 모서리. 종이의 흰 뒷면이 보이고 그 밑으로 아래 켜가 드러난다. (x, y)는 접히기 전의 귀퉁이"""
    k = -1 if flip else 1
    P(cv, [(x, y - s), (x, y), (x + k * s, y)], under[1])
    P(cv, [(x, y - s), (x + k * s, y - s), (x + k * s, y)], STEEL[4])
    P(cv, [(x + k * 2, y - s), (x + k * s, y - s), (x + k * s, y - 2)], WHITE)
    L(cv, [(x, y - s), (x + k * s, y)], STEEL[3])


def window(cv: Cv, x: int, y: int) -> None:
    """오려 붙인 창문. 안에서 노란 불이 새어 나온다"""
    one = Cv(cv.w, cv.h)
    one.rect(x, y, 14, 15, CLEAN[2]).rect(x, y, 14, 1, WHITE).rect(x, y, 1, 15, WHITE).rect(x + 13, y + 1, 1, 14, CLEAN[1])
    one.rect(x + 2, y + 2, 10, 10, FIRE[3]).rect(x + 3, y + 3, 6, 6, FIRE[4])
    # 커튼과 창살
    P(one, [(x + 2, y + 2), (x + 5, y + 2), (x + 2, y + 7)], ROSE[2])
    P(one, [(x + 11, y + 2), (x + 8, y + 2), (x + 11, y + 7)], ROSE[1])
    one.rect(x + 6, y + 2, 2, 10, CLEAN[3]).rect(x + 2, y + 6, 10, 2, CLEAN[3]).rect(x + 7, y + 2, 1, 10, CLEAN[1])
    one.rect(x - 1, y + 13, 16, 2, SCARLET[2]).rect(x - 1, y + 13, 16, 1, SCARLET[3])
    drop(cv, one, 1, 1, INK)


def wall_column(var: int) -> tuple[Cv, Cv]:
    """켜켜이 쌓은 색종이 벼랑. 위의 켜일수록 앞으로 나와 아래 켜에 그림자를 떨어뜨린다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    r = rng(8200, var)
    cv.rect(0, 0, T, h, SKY[0])
    for k in range(len(SHEETS_) - 1, -1, -1):
        low, amp, c = SHEETS_[k]
        ys = [0.0, *((r.random(3) - 0.5) * 2 * amp), 0.0]
        edge = np.round(low + bend(x, [0, 6, 12, 18, 24], ys))
        up = SHEETS_[k - 1][0] if k else -9
        d = edge - y
        one = Cv(T, h)
        # 맨 아래 줄은 두꺼운 종이의 흰 단면이고 그 위에 겹쳐 쌓은 낱장이 가는 금으로 보인다
        lev = np.where(d < 1, 3, 2)
        lines = (np.round(y - up) % 4 == 3) & (fbm(x + 24 * var, y * 3, 5, 1, 8210 + k, 1) > 0.56) & (d > 2) & (x > 0) & (x < T - 1)
        lev = np.where(lines, 1, lev)
        lay(one, lev, c, d >= 0)
        # 위 켜가 드리운 그림자는 위 켜를 얹을 때 넣는다
        drop(cv, one, 0, 3)
    # 접힌 귀. 켜의 끝 줄에 맞춘다
    for ex, k, s, f in ([(8, 1, 6, False), (17, 3, 7, True)], [(4, 4, 5, False)], [(9, 3, 6, False)])[var]:
        col = [j for j in range(h) if cv.im.getpixel((ex, j)) == rgba(SHEETS_[k][2][3])]
        ear(cv, ex, max(j for j in col if j < SHEETS_[k][0] + 5), s, SHEETS_[k + 1][2], f)
    if var == 1:
        window(cv, 5, 6)
    if var == 2:
        for a, ys, cs in ((1, (5,), (SKY,)), (12, (11,), (ORANGE,))):
            cv.rect(a + 5, 3, 1, ys[-1] - 2, IVORY[3])
            for b, c in zip(ys, cs):
                crane(cv, a, b, c)
    # 발치. 바닥 종이와 만나는 줄에 오린 조각이 떨어져 있다
    foot = np.round(45 + bend(x, [0, 7, 14, 24], [0, *((r.random(2)) * 1.6), 0]))
    lay(cv, x * 0, [BLUE[1]], y >= foot)
    lay(cv, x * 0, [BLUE[4]], y >= foot + 1)
    for i, (a, c) in enumerate(zip(r.integers(2, 20, 2), (PINK, YEL, LIME, LILAC)[var:])):
        P(cv, [(int(a), 46), (int(a) + 3, 45), (int(a) + 2, 47)], c[2])
    up_, dn = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn


def tiles() -> dict[str, Cv]:
    out = {f"top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    out |= {f"floor{i}": floor(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

def cup(cv: Cv, x: int, y: int, w: int, h: int, r: list[str]) -> None:
    """엎어 놓은 종이컵"""
    one = Cv(cv.w, cv.h)
    P(one, [(x + 2, y), (x + w - 3, y), (x + w - 1, y + h - 1), (x, y + h - 1)], WHITE)
    P(one, [(x + w * 0.62, y), (x + w - 3, y), (x + w - 1, y + h - 1), (x + w * 0.66, y + h - 1)], CLEAN[1])
    P(one, [(x + 1, y + h * 0.35), (x + w - 2, y + h * 0.35), (x + w - 2, y + h * 0.68), (x + 1, y + h * 0.68)], r[2])
    P(one, [(x + w * 0.63, y + h * 0.35), (x + w - 2, y + h * 0.35), (x + w - 2, y + h * 0.68), (x + w * 0.65, y + h * 0.68)], r[1])
    one.rect(x, y + h - 2, w, 2, CLEAN[2]).rect(x, y + h - 2, w // 2, 1, WHITE)
    over(cv, one)


def pinwheel(k: int) -> Cv:
    """바람개비. 장마다 여덟에 한 바퀴를 돈다"""
    w, h = 30, 46
    cv = Cv(w, h)
    one = Cv(w, h)
    for j in range(15, 40):
        one.rect(14, j, 3, 1, WHITE if (j // 3) % 2 else ROSE[2]).px(16, j, CLEAN[1] if (j // 3) % 2 else ROSE[1])
    over(cv, one)
    cup(cv, 9, 36, 13, 9, LIME)
    cx, cy, R = 15, 15, 13.4
    at = lambda deg, r: (cx + math.sin(math.radians(deg)) * r, cy - math.cos(math.radians(deg)) * r)
    # 바닥이 하늘빛이라 하늘빛 날개는 뚫린 것처럼 보인다
    for i, c in enumerate((SCARLET, YEL, LILAC, LIME)):
        t = i * 90 + k * 45
        one = Cv(w, h)
        # 앞면과, 가운데로 접어 넘긴 흰 뒷면
        P(one, [(cx, cy), at(t, R), at(t + 58, R * 0.92)], c[2])
        P(one, [(cx, cy), at(t, R), at(t + 24, R * 0.66)], c[3])
        P(one, [(cx, cy), at(t + 58, R * 0.92), at(t + 34, R * 0.42)], WHITE if i in (0, 3) else STEEL[4])
        L(one, [(cx, cy), at(t + 58, R * 0.92)], c[1])
        over(cv, one)
    one = Cv(w, h)
    one.rect(14, 13, 3, 5, BRASS[2]).rect(13, 14, 5, 3, BRASS[2]).rect(14, 14, 2, 2, FIRE[4])
    over(cv, one)
    return ink(cv)


def scissors() -> Cv:
    """바닥 종이에 꽂아 세운 커다란 가위"""
    w, h = 32, 50
    cv = Cv(w, h)
    x, y = mesh(w, h)
    for s, tone in ((1, 0), (-1, 1)):
        q = lambda dx, b: (15.5 + s * dx, b)
        # 날. 손잡이와 반대쪽으로 내려간다
        one = Cv(w, h)
        P(one, [q(3.5, 20), q(-3, 19), q(-7.5, 30), q(-5.5, 46), q(-1.5, 34)], STEEL[4 if tone else 3])
        P(one, [q(3.5, 20), q(1, 20), q(-4.5, 34), q(-5.5, 46), q(-1.5, 34)], STEEL[3 if tone else 2])
        L(one, [q(-6.5, 30), q(-5.5, 44)], WHITE if tone else STEEL[4])
        over(cv, one)
        one = Cv(w, h)
        ring = [SCARLET[0], SCARLET[1], SCARLET[2], SCARLET[3]]
        P(one, [q(1, 24), q(-3, 23), q(3, 14), q(8, 16)], ring[2 if tone else 1])
        cx, cy = 15.5 + s * 7.5, 10
        d = np.hypot((x - cx) / 6.6, (y - cy) / 8.4)
        m = (d < 1) & (d > 0.50)
        lev = 1.9 + tone * 0.4 - (x - cx) / 6.6 * np.sign(d - 0.75) * 0.9 - (y - cy) / 8.4 * np.sign(d - 0.75) * 1.1
        lay(one, np.clip(np.floor(lev), 0, 3), ring, m)
        over(cv, one)
    one = Cv(w, h)
    one.oval(13, 22, 6, 6, STEEL[2]).oval(13, 22, 4, 4, STEEL[4]).line([(14, 26), (17, 23)], STEEL[0])
    over(cv, one)
    # 찔린 자리에 들린 종이
    for pts, c in (([(3, 48), (6, 42), (14, 48)], PINK[3]), ([(17, 48), (25, 42), (28, 48)], PINK[1]), ([(7, 48), (11, 45), (16, 47), (20, 45), (25, 48)], PINK[2])):
        one = Cv(w, h)
        P(one, pts, c)
        over(cv, one)
    return ink(cv)


def glue() -> Cv:
    """흘러넘친 풀병. 초록 뚜껑의 주둥이에서 풀이 흘러 발치에 고였다"""
    w, h = 32, 40
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 발치에 고인 풀. 병이 그 위에 선다
    one = Cv(w, h)
    m = (np.hypot((x - 14) / 13, (y - 35) / 3.6) < 1) | (np.hypot((x - 24) / 6.5, (y - 36) / 2.4) < 1)
    lay(one, np.where(y > 36.5, 1, np.where(x < 9, 3, 2)), CLEAN, m)
    over(cv, one, STEEL[1])
    one = Cv(w, h)
    m = (x >= 5) & (x <= 25) & (y >= 14) & (y <= 35) & (np.abs(x - 15) < 7.5 + (y - 14) * 1.2)
    lay(one, np.where(x < 8, 3, np.where(x < 19, 2, np.where(x < 23, 1, 0))), [BRASS[1], BRASS[2], BRASS[3], FIRE[4]], m)
    # 이름표에는 글자 대신 해를 그렸다
    one.rect(7, 23, 17, 9, IVORY[3]).rect(20, 23, 4, 9, IVORY[2]).rect(7, 22, 17, 1, SCARLET[2]).rect(7, 32, 17, 1, SCARLET[2])
    one.oval(14, 24, 7, 7, FIRE[2]).oval(14, 24, 4, 4, FIRE[3])
    over(cv, one)
    # 초록 뚜껑과 뾰족한 주둥이
    one = Cv(w, h)
    one.rect(8, 10, 15, 5, HEAL[1]).rect(8, 10, 4, 5, HEAL[2]).rect(21, 10, 2, 5, HEAL[0])
    for a in (15, 17, 19):
        one.rect(a, 11, 1, 4, HEAL[0])
    P(one, [(11, 9), (14, 2), (17, 2), (20, 9)], HEAL[2])
    P(one, [(17, 2), (18, 2), (20, 9), (17, 9)], HEAL[1])
    over(cv, one)
    # 뚜껑 밑으로 넘쳐 어깨를 덮고 흘러내린 풀. 주둥이부터 흘리면 뚜껑이 가려 수도꼭지로 보인다
    one = Cv(w, h)
    one.rect(7, 15, 17, 3, WHITE)
    for a, n, bot in ((6, 4, 29), (12, 3, 20), (16, 3, 23), (21, 3, 19)):
        one.rect(a, 16, n, bot - 16, WHITE).rect(a + n - 1, 17, 1, bot - 17, CLEAN[2]).rect(a + 1, bot, n - 2, 1, CLEAN[2])
    one.rect(20, 15, 4, 1, CLEAN[2])
    over(cv, one, STEEL[1])
    # 주둥이 끝에 맺힌 한 방울
    one = Cv(w, h)
    one.oval(14, 1, 4, 3, WHITE)
    over(cv, one, STEEL[1])
    return ink(cv)


def crayon(cv: Cv, a: int, top: int, bot: int, r: list[str], w: int = 5) -> None:
    """세운 크레파스 한 자루"""
    one = Cv(cv.w, cv.h)
    one.rect(a, top + 5, w, bot - top - 5, r[2]).rect(a, top + 5, 1, bot - top - 5, r[3]).rect(a + w - 1, top + 5, 1, bot - top - 5, r[1])
    P(one, [(a + 1, top), (a + w - 2, top), (a + w - 1, top + 4), (a, top + 4)], r[2])
    one.rect(a + w - 2, top + 1, 1, 4, r[1]).px(a + 1, top + 1, r[3])
    one.rect(a, top + 7, w, 1, INK).rect(a, top + 9, w, 1, r[1])
    over(cv, one)


def crayons() -> Cv:
    """크레파스 통. 많이 쓴 빛깔일수록 짧다"""
    w, h = 38, 38
    cv = Cv(w, h)
    for a, top, r in ((8, 4, LILAC), (15, 1, LIME), (22, 5, DEEP), (27, 2, YEL)):
        crayon(cv, a, top, 24, r)
    for a, top, r in ((4, 9, SCARLET), (11, 7, YEL), (18, 11, ORANGE), (24, 8, PINK)):
        crayon(cv, a, top, 26, r)
    one = Cv(w, h)
    P(one, [(2, 20), (32, 20), (31, 35), (3, 35)], SKY[1])
    P(one, [(2, 20), (8, 20), (8, 35), (3, 35)], SKY[2])
    P(one, [(27, 20), (32, 20), (31, 35), (27, 35)], SKY[0])
    one.rect(2, 20, 31, 2, WHITE).rect(27, 20, 6, 2, CLEAN[1])
    # 앞면에 오려 붙인 무지개와 구름
    for rr, c in ((9, SCARLET[2]), (7, BRASS[3]), (5, HEAL[2]), (3, SKY[1])):
        for j in range(24, 33):
            for i in range(6, 29):
                if math.hypot(i - 17, j - 33) <= rr:
                    one.px(i, j, c)
    for a in (6, 21):
        one.oval(a, 29, 7, 5, WHITE).oval(a + 2, 27, 4, 4, WHITE).rect(a + 1, 33, 6, 1, CLEAN[2])
    over(cv, one)
    # 통 밖에 구르는 한 자루
    one = Cv(w, h)
    one.rect(22, 32, 10, 4, SCARLET[2]).rect(22, 32, 10, 1, SCARLET[3]).rect(22, 35, 10, 1, SCARLET[1]).rect(24, 32, 1, 4, INK).rect(29, 32, 1, 4, INK)
    P(one, [(32, 32), (35, 33), (35, 34), (32, 35)], SCARLET[2])
    over(cv, one)
    return ink(cv)


def ddakji(cv: Cv, x: float, y: float, w: float, d: float, t: int, a: list[str], b: list[str]) -> None:
    """눕혀 놓은 딱지. 네 귀를 엇갈려 접어 끼운 윗면과 두툼한 옆면. (x, y)는 윗면 왼쪽 모서리"""
    one = Cv(cv.w, cv.h)
    lf, up, rt, dn = (x, y), (x + w / 2, y - d / 2), (x + w, y), (x + w / 2, y + d / 2)
    # 옆면은 종이의 흰 단면 한 겹이다. 두껍거나 줄이 있으면 책으로, 어두우면 보석으로 읽힌다
    P(one, [lf, dn, (dn[0], dn[1] + t), (lf[0], lf[1] + t)], CLEAN[2])
    P(one, [dn, rt, (rt[0], rt[1] + t), (dn[0], dn[1] + t)], CLEAN[1])
    P(one, [lf, up, rt, dn], a[2])
    # 바람개비처럼 물린 네 면
    mid = lambda p, q, k=0.5: (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)
    c = (x + w / 2, y)
    for p, q, col in ((lf, up, a[2]), (up, rt, b[2]), (rt, dn, a[2]), (dn, lf, b[2])):
        P(one, [p, q, c], col)
    for p in (lf, up, rt, dn):
        L(one, [p, mid(p, c, 0.96)], INK)
    over(cv, one)


def stack() -> Cv:
    """접어 둔 딱지와 종이배 더미"""
    w, h = 46, 34
    cv = Cv(w, h)
    boat(cv, 21, 3, 23, LIME)
    # 윗면의 엇갈린 네 귀가 다 보여야 책 더미로 읽히지 않는다
    ddakji(cv, 3, 23, 26, 15, 2, LILAC, LIME)
    ddakji(cv, 1, 12, 28, 19, 2, SCARLET, YEL)
    boat(cv, 21, 18, 24, CLEAN)
    return ink(cv)


def cranes() -> Cv:
    """가로대에 줄줄이 매단 종이학 다발. 줄마다 빛깔이 이어진다"""
    w, h = 44, 54
    cv = Cv(w, h)
    # 양옆의 기둥. 가운데에 세우면 학의 윤곽이 묻힌다
    for a in (3, 38):
        one = Cv(w, h)
        one.rect(a, 5, 3, 45, DIRT[3]).rect(a, 5, 1, 45, DIRT[5]).rect(a + 2, 5, 1, 45, DIRT[1])
        P(one, [(a - 1, 48), (a + 3, 48), (a + 4, 52), (a - 2, 52)], DIRT[3])
        one.rect(a - 1, 48, 5, 1, DIRT[5]).rect(a - 2, 52, 7, 1, DIRT[1])
        over(cv, one)
    for a, b0, c0 in ((4, 14, 0), (20, 9, 4)):
        cv.rect(a + 10, 4, 1, b0 + 12, IVORY[3])
        for k in range(2):
            crane(cv, a, b0 + k * 19, RAINBOW[(c0 + k) % 6], 19)
    one = Cv(w, h)
    one.rect(1, 3, 42, 3, DIRT[4]).rect(1, 3, 42, 1, DIRT[5]).rect(1, 5, 42, 1, DIRT[2])
    over(cv, one)
    one = Cv(w, h)
    P(one, [(22, 4), (16, 1), (16, 7)], SCARLET[2])
    P(one, [(22, 4), (28, 1), (28, 7)], SCARLET[1])
    one.rect(21, 3, 3, 3, SCARLET[3])
    over(cv, one)
    return ink(cv)


def lamp(k: int) -> Cv:
    """주름 접은 종이 등. 이 방에서 가장 밝다"""
    w, h = 24, 42
    cv = Cv(w, h)
    one = Cv(w, h)
    one.rect(11, 28, 2, 10, DIRT[4]).rect(12, 28, 1, 10, DIRT[2])
    over(cv, one)
    one = Cv(w, h)
    P(one, [(4, 40), (11.5, 34), (11.5, 40)], WHITE)
    P(one, [(11.5, 34), (19, 40), (11.5, 40)], CLEAN[1])
    over(cv, one)
    one = Cv(w, h)
    hot = [[FOX[2], FIRE[3], FIRE[4], WHITE], [FOX[1], FOX[2], FIRE[3], FIRE[4]]][k]
    rows = [6, 8, 9.4, 10, 10, 9.4, 8, 6]
    for i in range(7):
        a, b = 5 + i * 3.2, 5 + (i + 1) * 3.2
        for j in range(round(a), round(b)):
            t = (j - a) / (b - a)
            half = rows[i] + (rows[i + 1] - rows[i]) * t + (0.8 if t > 0.4 else 0)
            for q in range(round(11.5 - half), round(11.5 + half) + 1):
                s = (q - 11.5) / half
                v = 2.9 - abs(s + 0.12) * 2.6 - (t > 0.6) * 0.8 - abs(i - 3) * 0.12
                one.px(q, j, hot[int(np.clip(v, 0, 3))])
    over(cv, one)
    for a, b, half in ((3, 5, 5), (27, 29, 5)):
        one = Cv(w, h)
        one.rect(12 - half, a, half * 2, b - a + 1, ROSE[1]).rect(12 - half, a, half * 2, 1, ROSE[2])
        over(cv, one)
    cv.rect(11, 1, 2, 2, INK)
    return ink(cv)


SEAT = (104, 92)


def bone(cv: Cv, x: int, y: int, w: int, c: tuple[str, str]) -> None:
    """종이 뼈다귀"""
    one = Cv(cv.w, cv.h)
    one.rect(x + 2, y + 2, w - 4, 3, c[0])
    for a in (x, x + w - 4):
        one.oval(a, y, 4, 4, c[0]).oval(a, y + 3, 4, 4, c[0])
    one.rect(x + 2, y + 4, w - 4, 1, c[1]).rect(x + w - 3, y + 5, 2, 1, c[1]).rect(x + 1, y + 6, 2, 1, c[1])
    over(cv, one)


def kennel(cv: Cv, x: float, y: float, s: float = 1.0) -> None:
    """색종이로 지은 개집. (x, y)는 앞벽 왼쪽 아래. 앞은 노란 종이, 지붕은 색이 다른 종이를 물고기 비늘처럼 겹쳤다"""
    w, h = cv.w, cv.h
    q = lambda *p: [(x + a * s, y - b * s) for a, b in p]
    dx, dy = 26, 8
    # 옆벽
    one = Cv(w, h)
    P(one, q((50, 0), (50, 36), (50 + dx, 36 + dy), (50 + dx, dy)), ORANGE[2])
    P(one, q((50, 0), (50 + dx, 36 + dy), (50 + dx, dy)), ORANGE[1])
    over(cv, one)
    # 앞벽. 접었다 편 금을 따라 면이 갈린다
    one = Cv(w, h)
    P(one, q((0, 0), (0, 36), (25, 60), (50, 36), (50, 0)), YEL[2])
    P(one, q((0, 0), (0, 36), (25, 60), (25, 30)), YEL[3])
    P(one, q((25, 60), (50, 36), (50, 0), (36, 0), (25, 30)), YEL[2])
    P(one, q((50, 24), (50, 0), (38, 0)), YEL[1])
    L(one, q((25, 60), (25, 30)), YEL[1])
    L(one, q((0, 24), (14, 0)), YEL[2])
    over(cv, one)
    # 문. 안은 어둡고 헌 방석 귀퉁이가 보인다
    gx, gy = mesh(w, h)
    cx, foot, rx, top = x + 25 * s, y, 13 * s, 32 * s
    d = np.where(gy > foot - top + rx, np.abs(gx - cx) / rx, np.hypot(gx - cx, gy - (foot - top + rx)) / rx)
    low = gy <= foot
    lay(cv, gx * 0, [WHITE], (d < 1.24) & low)
    lay(cv, gx * 0, [CLEAN[1]], (d < 1.24) & low & (gx > cx) & (d > 1.10))
    lay(cv, gx * 0, [INK], (d < 1.04) & low)
    lay(cv, gx * 0, [PURPLE[0]], (d < 0.94) & low)
    # 문간으로 든 빛과 방석
    lay(cv, gx * 0, [PURPLE[1]], (d < 0.94) & low & (gy > foot - 4 - (gx - cx + rx) * 0.12))
    cus = np.hypot((gx - cx - 1 * s) / (rx * 0.72), (gy - foot + 4 * s) / (4.6 * s))
    lay(cv, np.clip(np.floor(2.6 - (gx - cx) / rx * 1.2 - (gy - foot + 4 * s) / 4), 0, 2), [ROSE[0], ROSE[1], ROSE[2]], (cus < 1) & (d < 0.94) & low)
    # 지붕. 오른 비탈의 비늘
    one = Cv(w, h)
    roof = q((25, 66), (25 + dx + 4, 66 + dy + 1), (62 + dx, 31 + dy), (58, 30))
    P(one, roof, ROSE[1])
    m = alpha(one)
    e1, e2 = np.array([dx + 4, -(dy + 1)]) * s, np.array([33, 36]) * s
    det = e1[0] * e2[1] - e1[1] * e2[0]
    ox, oy = gx - (x + 25 * s), gy - (y - 66 * s)
    u, v = (ox * e2[1] - oy * e2[0]) / det, (oy * e1[0] - ox * e1[1]) / det
    rows, per = 5, 4
    vv, uu = v * rows, u * per
    r_ = np.floor(vv)
    fu = (uu + (r_ % 2) * 0.5)
    # 비늘 끝이 둥글어 아랫줄 비늘 위로 내려온다
    hang = (np.abs(fu % 1 - 0.5) * 2) ** 2.2 * 0.45
    r_ = np.floor(vv + hang)
    fu = uu + (r_ % 2) * 0.5
    fv = (vv + hang) % 1
    pick = rng(8301).integers(0, 4, (8, 8))
    kind = pick[np.clip(r_, 0, 7).astype(int), np.clip(np.floor(fu), 0, 7).astype(int)]
    for i, c in enumerate((PINK, SCARLET, LILAC, PINK)):
        lay(one, np.where(fv > 0.84, 0, np.where((fu % 1 < 0.45) & (fv > 0.18), 2, 1)) + (c is PINK) * 0, c, m & (kind == i))
    over(cv, one)
    # 앞으로 접어 내린 처마. 흰 뒷면이 보인다
    one = Cv(w, h)
    P(one, q((25, 68), (-10, 32), (-5, 26), (25, 58)), PINK[2])
    P(one, q((25, 68), (25, 58), (55, 26), (60, 32)), PINK[1])
    P(one, q((25, 58), (-5, 26), (-3, 24), (25, 54)), WHITE)
    P(one, q((25, 58), (25, 54), (53, 24), (55, 26)), CLEAN[1])
    L(one, q((25, 68), (-10, 32)), PINK[3])
    over(cv, one)


def crown(cv: Cv, x: float, y: float, w: float) -> None:
    """금빛 색종이를 오려 두른 왕관. (x, y)는 왼쪽 아래"""
    one = Cv(cv.w, cv.h)
    h = w * 0.62
    pts = [(x, y), (x - 1, y - h * 0.8), (x + w * 0.22, y - h * 0.42), (x + w * 0.5, y - h), (x + w * 0.78, y - h * 0.42), (x + w + 1, y - h * 0.8), (x + w, y)]
    P(one, pts, BRASS[3])
    P(one, [(x + w * 0.5, y - h), (x + w * 0.78, y - h * 0.42), (x + w + 1, y - h * 0.8), (x + w, y), (x + w * 0.6, y)], BRASS[2])
    P(one, [(x, y), (x - 1, y - h * 0.8), (x + w * 0.2, y - h * 0.4), (x + w * 0.2, y)], FIRE[4])
    one.rect(round(x), round(y) - 2, round(w) + 1, 1, BRASS[1])
    over(cv, one)
    for a, b, c in ((x - 1, y - h * 0.8, SCARLET), (x + w * 0.5, y - h, LILAC), (x + w + 1, y - h * 0.8, LIME)):
        one = Cv(cv.w, cv.h)
        one.rect(round(a) - 1, round(b) - 2, 3, 3, c[2]).px(round(a) - 1, round(b) - 2, c[3])
        over(cv, one)


def bowl(cv: Cv, x: int, y: int) -> None:
    """뼈다귀를 그린 밥그릇. 색종이 밥이 담겼다"""
    one = Cv(cv.w, cv.h)
    P(one, [(x + 3, y), (x + 18, y), (x + 21, y + 9), (x, y + 9)], SCARLET[2])
    P(one, [(x + 14, y), (x + 18, y), (x + 21, y + 9), (x + 15, y + 9)], SCARLET[1])
    L(one, [(x + 3, y + 1), (x + 1, y + 8)], SCARLET[3])
    one.oval(x + 2, y - 3, 18, 6, SCARLET[1]).oval(x + 4, y - 2, 14, 4, LACQ[0])
    over(cv, one)
    for i, (a, b, c) in enumerate(((6, -4, YEL), (10, -5, ORANGE), (13, -3, LIME), (9, -2, PINK))):
        cv.rect(x + a, y + b, 4, 3, c[2]).rect(x + a, y + b, 4, 1, c[3]).px(x + a + 3, y + b + 2, c[1])
    cv.rect(x + 7, y + 5, 6, 1, IVORY[3])
    for a in (6, 13):
        cv.rect(x + a, y + 4, 1, 1, IVORY[3]).rect(x + a, y + 6, 1, 1, IVORY[3])


def blanket(cv: Cv, x: int, y: int) -> None:
    """기운 헌 담요. 구겨져 봉긋하다. (x, y)는 왼쪽 아래"""
    gx, gy = mesh(cv.w, cv.h)
    one = Cv(cv.w, cv.h)
    top = bend(gx, [x, x + 5, x + 13, x + 21, x + 30, x + 36], [y - 2, y - 9, y - 7, y - 13, y - 9, y - 1])
    m = (gx >= x) & (gx <= x + 36) & (gy >= top) & (gy <= y - np.round(np.abs(np.sin(gx * 0.7))))
    # 주름은 봉우리에서 흘러내린다
    fold = np.sin((gx - x) * 0.55 + (gy - y) * 0.35)
    lev = 1.7 + fold * 0.9 - (gy - top) * 0.05 - (gx - x) / 36 * 0.5
    lay(one, clean(np.clip(np.floor(lev), 0, 3)), [NIGHT[3], NIGHT[4], SKY[2], SKY[3]], m)
    # 붉은 체크와 헝겊 땜질
    lay(one, np.floor(lev) > 1, [ROSE[1], ROSE[2]], m & ((np.round(gx + gy * 0.4) % 9 < 2)))
    P(one, [(x + 19, y - 8), (x + 26, y - 9), (x + 27, y - 3), (x + 20, y - 2)], YEL[2])
    for a, b in ((19, -9), (22, -10), (26, -10), (28, -7), (28, -4), (24, -1), (20, -1), (18, -5)):
        one.px(x + a, y + b + 1, IVORY[3])
    over(cv, one)


def seat() -> Cv:
    """색종이로 지은 커다란 개집. 지붕에 종이 왕관을 얹었고 앞에 밥그릇과 헌 담요가 있다"""
    w, h = SEAT
    cv = Cv(w, h)
    kennel(cv, 13, 86)
    # 옆벽에 크레파스로 그린 큰 호랑이와 그 뒤를 따르는 작은 강아지
    cv.grid(68, 63, ["w..w.......", "wwww......w", "wdwd......w", "wwwwwwwwwww", ".wwdwwdwwd.", "..wdwwdwwd.", "..w.w..w.w.", "..w.w..w.w."], {"w": IVORY[3], "d": LACQ[2]})
    cv.grid(82, 63, ["w.....", "ww...w", ".wwww.", ".w..w."], {"w": FIRE[4]})
    # 이음매의 테이프
    tape(cv, (60, 58), (66, 64))
    tape(cv, (13, 80), (18, 76))
    bone(cv, 30, 42, 17, (WHITE, CLEAN[1]))
    crown(cv, 37, 18, 20)
    bowl(cv, 3, 80)
    blanket(cv, 62, 89)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"pinwheel0": pinwheel(0), "pinwheel1": pinwheel(1), "scissors": scissors(), "glue": glue(), "crayons": crayons(), "stack": stack(), "cranes": cranes(),
           "lamp0": lamp(0), "lamp1": lamp(1), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

LIGHT = (256, 34)


def sky(cv: Cv) -> None:
    """큰 스탠드의 불빛을 둥글게 오린 색종이로 겹겹이 둘렀다"""
    x, y = mesh(BW, BH)
    a = np.arctan2(y - LIGHT[1], x - LIGHT[0])
    d = np.hypot(x - LIGHT[0], (y - LIGHT[1]) * 1.12)
    cv.rect(0, 0, BW, BH, PURPLE[3])
    for i, (r, c) in enumerate(((236, PURPLE[4]), (186, ROSE[2]), (142, SKIN[3]), (100, FOX[3]), (64, FIRE[4]), (34, WHITE))):
        one = Cv(BW, BH)
        rad = r + np.sin(a * (17 - i) + i) * 2.4
        lay(one, x * 0, [c], d < rad)
        if i < 5:
            drop(cv, one, 0, 3)
        else:
            cv.paste(one, 0, 0)


def mount(cv: Cv, x: float, base: float, wl: float, wr: float, h: float, r: list[str], seed: int, cap: float = 0.0) -> None:
    """접은 종이 산. 꼭대기에서 부챗살로 금이 내려오고 면마다 밝기가 다르다. cap은 뒤집어 접은 흰 꼭대기의 크기"""
    g = rng(8400, seed)
    one = Cv(cv.w, cv.h)
    top = (x, base - h)
    # 밑변을 나눈 점. 가운데 능선이 구불거려 면이 두 번 꺾인다
    cuts = [-wl, -wl * (0.55 + g.random() * 0.15), -wl * (0.18 + g.random() * 0.1), wr * (0.22 + g.random() * 0.12), wr * (0.6 + g.random() * 0.12), wr]
    tone = [2, 3, 2, 1, 0]
    for (a, b), t in zip(zip(cuts, cuts[1:]), tone):
        P(one, [top, (x + a, base), (x + b, base)], r[t])
    # 골에서 엇갈려 접힌 면
    for k, c in ((1, 2), (3, 1), (4, 1)):
        f, j = 0.45 + g.random() * 0.2, cuts[k]
        P(one, [(x + j * f, base - h * (1 - f)), (x + j, base), (x + (cuts[k + 1] + j) / 2, base)], r[2 if k == 3 else c])
    if cap:
        f = cap
        P(one, [top, (x - wl * f, base - h * (1 - f)), (x - wl * f * 0.35, base - h * (1 - f * 1.35)), (x + wr * f * 0.05, base - h * (1 - f * 0.8))], WHITE)
        P(one, [top, (x + wr * f * 0.05, base - h * (1 - f * 0.8)), (x + wr * f * 0.5, base - h * (1 - f * 1.4)), (x + wr * f, base - h * (1 - f))], CLEAN[1])
    drop(cv, one, 3, 0)


def bigcloud(cv: Cv, x: float, y: float, s: float, line: bool = True) -> None:
    """오려 낸 종이 구름. 두 장을 겹쳐 두께가 보인다"""
    gx, gy = mesh(cv.w, cv.h)
    if line:
        cv.rect(round(x), 0, 1, round(y), IVORY[1])
    for dx, dy, c in ((3 * s, 2 * s, CLEAN[1]), (0, 0, WHITE)):
        m = np.zeros((cv.h, cv.w), bool)
        for a, b, r in ((-13, 3, 5), (-5, -1, 7), (5, 0, 6), (12, 3, 4.5)):
            m |= np.hypot(gx - x - dx - a * s, gy - y - dy - b * s) < r * s
        m &= gy < y + dy + 6 * s
        one = Cv(cv.w, cv.h)
        lay(one, gx * 0, [c], m)
        drop(cv, one, 2, 2)


def paper_sun(cv: Cv, x: float, y: float, r: float) -> None:
    """줄에 매단 종이 해. 햇살을 하나씩 접어 붙였고 얼굴은 크레파스다"""
    cv.rect(round(x), 0, 1, round(y - r), IVORY[1])
    one = Cv(cv.w, cv.h)
    for k in range(12):
        t = k * math.pi / 6
        p = lambda q, rr: (x + math.sin(q) * rr, y - math.cos(q) * rr)
        P(one, [p(t - 0.2, r * 0.9), p(t, r * 1.5), p(t, r * 0.9)], FIRE[3])
        P(one, [p(t + 0.2, r * 0.9), p(t, r * 1.5), p(t, r * 0.9)], FIRE[2])
    drop(cv, one, 2, 3)
    gx, gy = mesh(cv.w, cv.h)
    one = Cv(cv.w, cv.h)
    d = np.hypot(gx - x, gy - y)
    lay(one, np.where((gx - x) + (gy - y) > r * 0.35, 0, np.where((gx - x) * 0.7 + (gy - y) < -r * 0.45, 2, 1)), [FIRE[3], BRASS[3], FIRE[4]], d < r)
    drop(cv, one, 1, 2)
    a, b = round(x), round(y)
    cv.rect(a - 5, b - 2, 2, 3, LACQ[2]).rect(a + 4, b - 2, 2, 3, LACQ[2]).line([(a - 3, b + 3), (a - 1, b + 5), (a + 2, b + 5), (a + 4, b + 3)], LACQ[2])
    cv.rect(a - 8, b + 2, 3, 2, ROSE[2]).rect(a + 6, b + 2, 3, 2, ROSE[2])


def desk_lamp(cv: Cv) -> None:
    """온 세상을 비추는 책상 위의 스탠드. 산 너머에서 목을 길게 뺐다"""
    def bar(a: Pt, b: Pt, half: float) -> None:
        one = Cv(cv.w, cv.h)
        ln = math.hypot(b[0] - a[0], b[1] - a[1])
        nx, ny = -(b[1] - a[1]) / ln * half, (b[0] - a[0]) / ln * half
        P(one, [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)], SKY[1])
        L(one, [(a[0] + nx * 0.6, a[1] + ny * 0.6), (b[0] + nx * 0.6, b[1] + ny * 0.6)], SKY[2])
        L(one, [(a[0] - nx, a[1] - ny), (b[0] - nx, b[1] - ny)], SKY[0])
        over(cv, one)
    bar((330, 104), (356, 52), 2.2)
    bar((356, 52), (282, 14), 2.2)
    for a, b, r in ((356, 52, 6),):
        one = Cv(cv.w, cv.h)
        one.oval(a - r, b - r, r * 2, r * 2, BRASS[2]).oval(a - r + 1, b - r + 1, r, r, FIRE[4])
        over(cv, one)
    # 갓. 접은 고깔이라 면이 셋이다
    one = Cv(cv.w, cv.h)
    P(one, [(272, 4), (287, 12), (277, 50), (231, 27)], SKY[1])
    P(one, [(272, 4), (277, 8), (248, 36), (231, 27)], SKY[2])
    P(one, [(283, 10), (287, 12), (277, 50), (264, 43)], SKY[0])
    over(cv, one)
    one = Cv(cv.w, cv.h)
    gx, gy = mesh(cv.w, cv.h)
    t = math.atan2(23, 46)
    u, v = (gx - 254) * math.cos(t) + (gy - 38.5) * math.sin(t), -(gx - 254) * math.sin(t) + (gy - 38.5) * math.cos(t)
    d = np.hypot(u / 26, v / 7)
    lay(one, np.where(d < 0.62, 2, np.where(d < 0.86, 1, 0)), [FIRE[3], FIRE[4], WHITE], d < 1)
    over(cv, one)
    one = Cv(cv.w, cv.h)
    lay(one, gx * 0, [WHITE], np.hypot(gx - 251, gy - 42) < 7)
    over(cv, one, FIRE[3])


def tiger(cv: Cv, x: float, y: float) -> None:
    """불빛에 비친 커다란 종이 호랑이. 얇은 종이 속으로 웅크린 강아지의 그림자가 보인다. (x, y)는 왼쪽 아래"""
    q = lambda *p: [(x + a, y - b) for a, b in p]
    lit, body, low, dark = FIRE[4], FOX[3], FOX[2], FOX[1]
    far = Cv(cv.w, cv.h)
    # 뒤쪽 다리
    P(far, q((36, 0), (34, 26), (46, 26), (47, 0)), dark)
    P(far, q((84, 0), (86, 24), (98, 24), (95, 0)), dark)
    over(cv, far)
    # 꼬리. 띠를 꺾어 접었다. 더 높이 들면 스탠드의 갓과 목에 닿아 엉킨다
    one = Cv(cv.w, cv.h)
    P(one, q((98, 36), (117, 38), (114, 45), (98, 45)), body)
    P(one, q((117, 38), (114, 45), (120, 57), (127, 54)), low)
    for a in (((102, 45), (104, 37)), ((109, 45), (111, 38)), ((114, 49), (121, 46))):
        L(one, q(*a), INK)
        L(one, [(p[0] + 1, p[1]) for p in q(*a)], INK)
    P(one, q((118, 53), (126, 50), (135, 66), (122, 63)), HAIR[1])
    P(one, q((123, 52), (126, 50), (135, 66), (129, 64)), HAIR[2])
    over(cv, one)
    # 몸통. 등은 짙고 배로 갈수록 빛이 샌다
    one = Cv(cv.w, cv.h)
    P(one, q((22, 20), (26, 54), (50, 60), (82, 58), (102, 46), (104, 20), (90, 16), (40, 14)), body)
    P(one, q((26, 54), (50, 60), (46, 48), (24, 42)), low)
    P(one, q((50, 60), (82, 58), (76, 48), (46, 48)), dark)
    P(one, q((82, 58), (102, 46), (96, 38), (76, 48)), low)
    P(one, q((102, 46), (104, 20), (96, 38)), dark)
    P(one, q((40, 14), (90, 16), (96, 34), (76, 46), (46, 46), (34, 34)), lit)
    P(one, q((40, 14), (34, 34), (24, 30), (22, 20)), body)
    over(cv, one)
    # 속에 웅크린 강아지. 늘어진 귀와 짧은 꼬리
    pup = Cv(cv.w, cv.h)
    P(pup, q((58, 17), (59, 27), (64, 31), (76, 28), (80, 17)), FOX[1])
    pup.oval(round(x + 52), round(y - 42), 16, 14, FOX[1])
    P(pup, q((54, 40), (50, 30), (54, 28), (57, 38)), LACQ[2])
    P(pup, q((65, 41), (71, 33), (68, 29), (63, 37)), LACQ[2])
    P(pup, q((78, 22), (86, 30), (84, 32), (77, 26)), FOX[1])
    P(pup, q((58, 17), (57, 22), (63, 22), (63, 17)), FOX[1])
    cv.paste(pup, 0, 0)
    cv.rect(round(x + 56), round(y - 35), 2, 2, lit).rect(round(x + 62), round(y - 35), 2, 2, lit).rect(round(x + 59), round(y - 32), 2, 1, INK)
    # 등과 옆구리의 크레파스 줄무늬. 종이 밖으로 삐져나갔다
    for a in (((52, 62), (54, 50), (51, 45)), ((64, 62), (65, 52), (62, 46)), ((76, 61), (76, 52), (80, 46)), ((88, 57), (86, 48), (90, 40)), ((97, 50), (94, 42), (98, 34)), ((104, 32), (97, 29)), ((105, 24), (98, 23))):
        for k in (0, 1):
            L(cv, [(p[0] + k, p[1]) for p in q(*a)], INK)
    # 앞다리와 뒷다리
    for a0, c0, c1 in ((22, body, low), (92, low, dark)):
        one = Cv(cv.w, cv.h)
        P(one, q((a0, 0), (a0 + 1, 26), (a0 + 13, 24), (a0 + 13, 0)), c0)
        P(one, q((a0 + 7, 0), (a0 + 13, 24), (a0 + 13, 0)), c1)
        P(one, q((a0 - 5, 0), (a0 - 4, 6), (a0 + 13, 6), (a0 + 13, 0)), IVORY[3])
        P(one, q((a0 + 5, 0), (a0 + 8, 6), (a0 + 13, 6), (a0 + 13, 0)), IVORY[2])
        over(cv, one)
        for a in (a0 - 1, a0 + 4):
            cv.rect(round(x + a), round(y - 3), 1, 3, INK)
    # 머리. 네모 종이를 접어 만든 탈이고 둘레에 뾰족한 갈기를 끼웠다
    one = Cv(cv.w, cv.h)
    for k in range(13):
        t = math.radians(-128 + k * 21.3)
        u, v = math.sin(t), math.cos(t)
        a, b = 22 + u * 22, 52 + v * 20
        ln = 11 if k % 2 else 8
        P(one, q((a - v * 5, b + u * 5), (a + u * ln, b + v * ln), (a + v * 5, b - u * 5)), (low, dark)[k % 2])
    over(cv, one)
    one = Cv(cv.w, cv.h)
    for s in (0, 1):
        ex = 2 if s == 0 else 34
        P(one, q((ex, 62), (ex + 2, 80), (ex + 14, 74)) if s == 0 else q((ex + 8, 62), (ex + 8, 80), (ex - 5, 74)), low)
        P(one, q((ex + 3, 66), (ex + 4, 75), (ex + 10, 72)) if s == 0 else q((ex + 5, 66), (ex + 5, 75), (ex - 1, 72)), ROSE[1])
    over(cv, one)
    one = Cv(cv.w, cv.h)
    P(one, q((-2, 52), (4, 72), (22, 76), (40, 72), (46, 52), (38, 32), (22, 26), (6, 32)), low)
    P(one, q((-2, 52), (4, 72), (22, 76), (22, 52)), body)
    P(one, q((46, 52), (38, 32), (22, 26), (22, 40)), dark)
    P(one, q((-2, 52), (22, 52), (14, 30), (6, 32)), body)
    P(one, q((22, 58), (6, 42), (12, 30), (22, 27), (32, 30), (38, 42)), IVORY[3])
    P(one, q((22, 58), (38, 42), (32, 30), (22, 27)), IVORY[2])
    over(cv, one)
    # 부릅뜬 눈. 오려 붙인 흰 동그라미에 크레파스
    for a in (10, 34):
        one = Cv(cv.w, cv.h)
        one.oval(round(x + a - 5), round(y - 64), 10, 9, WHITE)
        over(cv, one)
        cv.oval(round(x + a - 3), round(y - 63), 6, 7, BRASS[2]).rect(round(x + a - 1), round(y - 61), 3, 4, INK)
    L(cv, q((2, 67), (15, 61)), INK)
    L(cv, q((2, 68), (15, 62)), INK)
    L(cv, q((42, 67), (29, 61)), INK)
    L(cv, q((42, 68), (29, 62)), INK)
    P(cv, q((17, 54), (27, 54), (22, 48)), ROSE[1])
    # 이마의 줄무늬와 볼의 줄무늬
    for a in (((17, 72), (27, 72)), ((19, 68), (25, 68)), ((22, 77), (22, 65)), ((-3, 50), (5, 49)), ((0, 43), (7, 44)), ((47, 50), (39, 49)), ((44, 43), (37, 44))):
        L(cv, q(*a), INK)
        L(cv, [(p[0], p[1] + 1) for p in q(*a)], INK)
    # 가위로 오린 이빨
    one = Cv(cv.w, cv.h)
    P(one, q((9, 43), (35, 43), (32, 32), (12, 32)), LACQ[0])
    over(cv, one)
    for k in range(5):
        P(cv, q((10 + k * 5, 43), (15 + k * 5, 43), (12.5 + k * 5, 37)), WHITE)
        if 0 < k < 4:
            P(cv, q((10 + k * 5, 32), (15 + k * 5, 32), (12.5 + k * 5, 36)), CLEAN[2])
    tape(cv, (x + 86, y - 24), (x + 92, y - 18))
    tape(cv, (x + 28, y - 31), (x + 35, y - 25))


def wave_band(cv: Cv, base: float, r: list[str], per: float, phase: float, bot: float) -> None:
    """물결무늬로 오린 종이 한 장. 마루마다 흰 뒷면이 말려 보인다"""
    x, y = mesh(cv.w, cv.h)
    t = ((x + phase) / per) % 1
    top = np.round(base - (1 - (np.abs(t - 0.42) * 2) ** 1.7) * per * 0.17)
    one = Cv(cv.w, cv.h)
    lay(one, np.where(y < top + 1, 3, np.where(t > 0.55, 1, 2)), r, (y >= top) & (y < bot))
    drop(cv, one, 0, -2)


def sea(cv: Cv) -> None:
    """종이 물결 네 장과 그 사이에 뜬 종이배"""
    wave_band(cv, 87, [WATER[2], TEAL[3], WATER[4], WHITE], 24, 5, 118)
    boat(cv, 74, 75, 21, CLEAN)
    boat(cv, 374, 74, 24, PINK)
    wave_band(cv, 95, [WATER[2], WATER[3], FOXF[2], WHITE], 30, 17, 118)
    boat(cv, 116, 79, 28, YEL)
    boat(cv, 346, 83, 20, LILAC)
    wave_band(cv, 103, [FOXF[1], BLUE[2], BLUE[3], WHITE], 38, 3, 122)


def island(cv: Cv) -> None:
    """호랑이가 선 연둣빛 종이 언덕"""
    one = Cv(cv.w, cv.h)
    P(one, [(150, 112), (166, 98), (196, 93), (300, 93), (330, 99), (346, 112)], LIME[2])
    P(one, [(150, 112), (166, 98), (196, 93), (208, 112)], LIME[3])
    P(one, [(346, 112), (330, 99), (300, 93), (286, 112)], LIME[1])
    P(one, [(240, 93), (300, 93), (286, 112), (258, 112)], LIME[1])
    P(one, [(258, 112), (240, 93), (226, 112)], LIME[2])
    over(cv, one, LEAF[3])


def ground(cv: Cv) -> None:
    """펴 놓은 큰 색종이. 학을 접었다 편 금이 가운데서 뻗고 면마다 빛깔이 아주 조금 다르다"""
    x, y = mesh(BW, BH)
    cx, cy = 240, 172
    # 땅의 눈금. 뒤로 갈수록 좁아진다
    d = np.maximum(y - 40, 1)
    u, v = (x - cx) / d * 132, (1 / d - 1 / 132) * -9000
    edge = np.round(107 + np.sin(x / 31) * 1.6 + np.sin(x / 11 + 1) * 0.8)
    land = y >= edge
    a = np.arctan2(v, u / 2.6)
    k = np.floor((a + math.pi) / (math.pi / 8)).astype(int) % 16
    rho = np.abs(u) / 2.6 + np.abs(v)
    lay(cv, x * 0, [BLUE[4]], land)
    # 하늘처럼 바닥의 불빛도 둥글게 오린 종이 두 장이다
    for rx, ry, c in ((176, 40, WATER[4]), (122, 21, STEEL[4])):
        lay(cv, x * 0, [c], land & (np.hypot((x - 246) / rx, (y - 106) / ry) < 1))
    # 접었다 편 금. 면을 따라 그려야 멀고 가까운 데서 굵기가 같다
    seam = np.zeros(k.shape, bool)
    seam[:, 1:] |= k[:, 1:] != k[:, :-1]
    seam[1:] |= k[1:] != k[:-1]
    ring = np.zeros(k.shape, bool)
    out = rho > 58
    ring[1:] |= out[1:] != out[:-1]
    ring[:, 1:] |= out[:, 1:] != out[:, :-1]
    # 금은 이어지고 싸우는 가운데에서만 닳아 없어진다. 토막 난 줄이 많으면 바늘을 흩어 놓은 것처럼, 가로 결을 넣으면 물낯처럼 보인다
    lay(cv, x * 0, [STEEL[3]], land & (ring | (seam & (rho > 34))))
    # 말려 올라온 종이 끝
    lay(cv, x * 0, [WHITE], land & (y < edge + 2))
    lay(cv, x * 0, [STEEL[3]], land & (y == edge + 2))
    # 앞쪽 두 귀는 접혀 흰 뒷면이 보이고 그 밑의 분홍 종이가 드러난다
    for s in (1, -1):
        f = lambda *p: [(b if s > 0 else BW - 1 - b, c) for b, c in p]
        P(cv, f((0, 210), (0, 239), (52, 239)), ROSE[1])
        P(cv, f((0, 210), (0, 217), (40, 239), (52, 239)), ROSE[0])
        one = Cv(BW, BH)
        P(one, f((0, 210), (52, 239), (25, 195)), STEEL[4])
        P(one, f((0, 210), (22, 211), (25, 195)), WHITE)
        L(one, f((0, 210), (52, 239)), STEEL[3])
        drop(cv, one, 2 * s, 2)


def cliff(cv: Cv, left: bool) -> None:
    """양옆의 색종이 벼랑. 지도의 벽처럼 켜켜이 쌓였고 위의 켜일수록 앞으로 나온다. 세로로 드리우면 나뭇잎이나 휘장으로 보인다"""
    x, y = mesh(BW, BH)
    d = x if left else BW - 1 - x
    # 멀어질수록 켜가 지평선 쪽으로 모인다. ends는 화면 끝에서 잰 높이
    far = 1 - np.minimum(d, 90) / 185
    ends = [2, 24, 45, 67, 88, 110, 131, 152, 172]
    # 맨 아래 켜가 푸르면 바닥에 고인 물로 보인다
    for i, c in reversed(list(enumerate((AQUA, PINK, YEL, LILAC, LIME, ORANGE, AQUA, PINK)))):
        g = rng(8600, i, int(left))
        reach = 43 + i * 3.4 + (g.random() - 0.5) * 9
        wave = lambda j: np.round(108 + (ends[j] + 2.4 * np.sin(d / (6 + j % 3) + j * 2.1) * np.clip(d / 8, 0, 1) - 108) * far)
        low, up = wave(i + 1), wave(i)
        e = np.round(reach + 1.5 * np.sin(y / 4 + i))
        m = (d <= e) & (y < low) & (y >= up - (0 if i == 0 else 6))
        # 낱장의 금, 아래 끝의 흰 단면, 불빛을 받는 옆 끝
        sheet_ = np.isin(low - y, (6, 11)) & (fbm(d * 1.0, (low - y) * 9, 11, 1, 8610 + i, 1) > 0.42)
        lev = np.where((low - y == 1) | (d >= e), 3, np.where(sheet_, 1, 2))
        one = Cv(BW, BH)
        # 끝이 접혀 흰 뒷면이 보인다
        a, b, s = e - d, low - 1 - y, 11
        ear_ = (i % 2 == 1) & (a < s) & (b < s)
        lay(one, lev, c, m & ~(ear_ & (a + b < s)))
        lay(one, np.where(a + b == s, 0, np.where(a > s - 4, 2, 1)), [STEEL[3], STEEL[4], WHITE], m & ear_ & (a + b >= s))
        drop(cv, one, 3 if left else -3, 3)
    # 화면 끝에 반만 걸친다. 넓은 화면에서 뒤집어 이으면 창문 하나가 된다. 안쪽에 두면 둘이 나란히 서서 눈으로 보인다
    window(cv, -7 if left else BW - 7, 47)


def garland(cv: Cv) -> None:
    """맨 위의 오린 띠와 줄에 매달린 종이학"""
    for a, ys, k in ((68, (16, 48), 0), (158, (46,), 3), (388, (14, 50), 2), (421, (44,), 3)):
        cv.rect(a, 8, 1, ys[-1], IVORY[1])
        for j, b in enumerate(ys):
            c = RAINBOW[(k + j * 5) % 6]
            crane(cv, a - 11, b + 4, c, 26, c[0])
    x, y = mesh(BW, BH)
    one = Cv(BW, BH)
    t = np.abs((x % 20) - 9.5)
    lay(one, np.where(y > 5 + (9.5 - t) * 0.5 - 1, 1, 0), [PURPLE[2], PURPLE[4]], y <= 5 + (9.5 - t) * 0.5)
    one.rect(0, 0, BW, 3, PURPLE[2])
    drop(cv, one, 0, 3)


def bg(ps: dict[str, Cv]) -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    # 먼 산부터. 멀수록 하늘빛에 가깝다
    dawn, dusk = [ROSE[1], ROSE[2], SKIN[3], GLOW], [PURPLE[2], PURPLE[3], PURPLE[4], WHITE]
    for q in ((164, 104, 74, 60, 52, dawn, 3, 0), (332, 104, 60, 74, 50, dawn, 4, 0), (76, 104, 50, 66, 60, dusk, 1, 0), (412, 104, 64, 60, 64, dusk, 2, 0)):
        mount(cv, *q)
    bigcloud(cv, 164, 30, 0.8)
    paper_sun(cv, 122, 44, 13)
    one = Cv(BW, BH)
    desk_lamp(one)
    cv.paste(one.recolor({INK: BLUE[1]}).outline(BLUE[1]), 10, 0)
    bigcloud(cv, 421, 34, 0.8)
    for q in ((104, 106, 44, 44, 46, AQUA, 5, 0.3), (378, 106, 44, 46, 50, AQUA, 7, 0.3), (150, 106, 34, 30, 28, LIME, 6, 0.0), (338, 106, 30, 32, 26, LIME, 8, 0.0)):
        mount(cv, *q)
    sea(cv)
    island(cv)
    # 언덕 끝의 작은 개집. 앞마당에 놓인 seat과 같은 집이다
    kennel(cv, 309, 103, 0.44)
    crown(cv, 316, 74, 9)
    # 싸우는 호랑이와 겹쳐 보이지 않게 멀리 있는 쪽은 선을 갈색으로 누그러뜨린다
    one = Cv(BW, BH)
    tiger(one, 182, 101)
    one = one.recolor({INK: LACQ[0]}).outline(LACQ[0])
    drop(cv, one, 3, 0)
    ground(cv)
    for left in (True, False):
        cliff(cv, left)
    garland(cv)

    def near(n: str, px: int, foot: int) -> None:
        one = ps[f"{ID}_{n}"]
        cv.oval(px + 1, foot - 4, one.w - 2, 7, BLUE[3])
        paste_in(cv, one, px, foot - one.h + 1)
    near("lamp0", 62, 146)
    near("lamp0", 394, 146)
    near("scissors", 30, 170)
    near("pinwheel0", 424, 170)
    near("cranes", -8, 204)
    near("crayons", 446, 202)
    near("stack", 40, 237)
    near("glue", 402, 237)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

# 굴의 방(core/room.ts)과 같은 짜임. 위 두 방은 길 셋짜리와 넓은 방이고, 아래에 벽 두 줄을 더 깔았다
FORK = ["#############", "#############", "#...#...#...#", "#...#...#...#", "##.###.###.##", "##.###.###.##", "#...........#", "#...........#", "#############"]
HALL = ["#############", "#############", *["#...........#"] * 6, "#############"]


def mobs() -> list[Image.Image]:
    """이곳의 몹. 아직 없으면 시험장의 몹을 세운다"""
    if (OUT / f"mobs_{ID}.png").exists():
        return [cell(f"mobs_{ID}.png", 0, k, 48, 48) for k in (0, 2, 3, 4, 1, 2)]
    return [cell("mobs_testroom.png", 0, k % 4, 48, 48) for k in range(6)]


def king(row: int = 0) -> tuple[Image.Image, int, int]:
    name = "boss_papertiger" if (OUT / "boss_papertiger.png").exists() and (SHEETS / "boss_papertiger.json").exists() else "boss_clocktiger"
    d = json.loads((SHEETS / f"{name}.json").read_text(encoding="utf-8"))
    return cell(f"{name}.png", 0, min(row, len(d["rows"]) - 1), d["fw"], d["fh"]), d["ox"], d["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], hall: bool) -> Cv:
    plan = HALL if hall else FORK
    ch, cw = len(plan), len(plan[0])
    cv = Cv(cw * T, ch * T)
    r = rng(8900 + hall)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or plan[j][i] == "#"
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    cv.im.alpha_composite(dark)
    maw = lambda k: _prop("props_cave", f"maw{k}")
    hero = [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j, (24, 45)) for k, (i, j) in enumerate(((6, 7), (5, 7), (7, 7), (4, 7)))]
    if hall:
        im, ox, oy = king()
        put = [(maw(2), 6, 1, None), (_prop("props_cave", "rope0"), 11, 7, None), (ps[f"{ID}_seat"].im, 3, 4, None), (im, 7, 5, (ox, oy))]
        put += [(ps[f"{ID}_{n}"].im, i, j, None) for n, i, j in (("stack", 0, 7), ("crayons", 12, 7), ("lamp0", 1, 2), ("lamp1", 11, 2), ("pinwheel0", 11, 4))] + hero[:2]
    else:
        ms = mobs()
        put = [(maw(0), 2, 1, None), (maw(1), 6, 1, None), (maw(0), 10, 1, None), (_prop("props_cave", "rope0"), 8, 7, None), (chest(False).im, 1, 2, None)]
        put += [(ps[f"{ID}_{n}"].im, i, j, None) for n, i, j in (("cranes", 4, 5), ("scissors", 0, 7), ("glue", 12, 7), ("lamp1", 11, 2), ("pinwheel1", 7, 2), ("stack", 8, 5))]
        put += hero + [(ms[k], i, 5, (24, 45)) for k, i in ((0, 2), (1, 6), (2, 10))] + [(ms[3], 9, 6, (24, 45))]
    for im, i, j, o in sorted(put, key=lambda q: q[2]):
        px, py = i * T + 12, j * T + 21 + (3 if o is None else 0)
        if o:
            shade_oval(cv, px, py, 56 if im.width > 48 else 18, 12 if im.width > 48 else 6)
        ox, oy = o or (im.width // 2, im.height - 1)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def _prop(sheet: str, name: str) -> Image.Image:
    d = json.loads((SHEETS / f"{sheet}.json").read_text(encoding="utf-8"))[name]
    return Image.open(OUT / f"{sheet}.png").convert("RGBA").crop((d["x"], d["y"], d["x"] + d["w"], d["y"] + d["h"]))


def battle(back: Cv, lord: bool) -> Cv:
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), px, py, 32, 61) for k, (px, py) in enumerate(((190, 150), (198, 212), (128, 134), (136, 194)))]
    if lord:
        im, ox, oy = king()
        who.append((im, 318, 196, ox, oy))
    else:
        ms = mobs()
        who += [(ms[k], px, py, 24, 45) for k, (px, py) in enumerate(((280, 150), (272, 212), (336, 136), (332, 178), (376, 220), (384, 160)))]
    for im, px, py, ox, oy in sorted(who, key=lambda q: q[2]):
        shade_oval(cv, px, py, 60 if im.width > 64 else 26, 14 if im.width > 64 else 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def spread(ts: dict[str, Cv]) -> Cv:
    """바닥, 벽 윗면, 벽 앞면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(20 * T, 8 * T), rng(8950)
    for j in range(8):
        for i in range(20):
            name = f"floor{r.integers(6)}" if i < 10 else f"top{r.integers(2)}" if j < 6 else f"{('face', 'base')[j - 6]}{r.integers(3)}"
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    return cv


def wide(back: Cv) -> Cv:
    """넓은 화면. 게임처럼 좌우로 뒤집어 양옆에 이어 붙인다"""
    cv = Cv(BW + 240, BH)
    side = back.flip().im
    cv.im.paste(side.crop((BW - 120, 0, BW, BH)), (0, 0))
    cv.im.paste(back.im, (120, 0))
    cv.im.paste(side.crop((0, 0, 120, BH)), (BW + 120, 0))
    return cv


def gather(out: Path, names: list[str]) -> None:
    """미리보기를 두 줄로 모아 한 장(all.png)에 담는다"""
    ims = [Image.open(out / f"{n}.png") for n in names]
    cols = [ims[0::2], ims[1::2]]
    big = Image.new("RGB", (sum(max(i.width for i in c) + 12 for c in cols), max(sum(i.height + 12 for i in c) for c in cols)), rgba(STEEL[0])[:3])
    x = 0
    for c in cols:
        y = 0
        for im in c:
            big.paste(im, (x, y))
            y += im.height + 12
        x += max(i.width for i in c) + 12
    big.save(out / "all.png")


SIZES = {"pinwheel0": (30, 46), "pinwheel1": (30, 46), "scissors": (32, 50), "glue": (32, 40), "crayons": (38, 38), "stack": (46, 34), "cranes": (44, 54),
         "lamp0": (24, 42), "lamp1": (24, 42), "seat": SEAT}


def main() -> None:
    ts, ps = tiles(), props()
    back = bg(ps)
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 5, bg="#ffffff")
        preview(pim, out / "props.png", 6, bg=BLUE[4])
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(demo(ts, ps, False).im, out / "map.png", 4)
        preview(demo(ts, ps, True).im, out / "map_king.png", 4)
        preview(spread(ts).im, out / "spread.png", 3)
        preview(wide(back).im, out / "wide.png", 2)
        gather(out, ["map", "battle", "map_king", "battle_king", "props", "bg", "spread", "wide", "tiles"])
    want = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2)) for i in range(n)}
    if want != set(ts):
        raise ValueError(f"타일 이름이 규격과 다름 {want ^ set(ts)}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"{ID}_{n}": s for n, s in SIZES.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError(f"bg_{ID}: 빈 픽셀 또는 크기 오류")
    flat_top(back, f"bg_{ID}")
    for im, n in ((tim, "tiles"), (pim, "props"), (back.im, "bg")):
        check(im, f"{n}_{ID}")
    save(tim, f"tiles_{ID}.png", tpos)
    save(pim, f"props_{ID}.png", ppos)
    save(back.im, f"bg_{ID}.png")


if __name__ == "__main__":
    main()
