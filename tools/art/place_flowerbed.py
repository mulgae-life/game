"""곁 사냥터 "홀리는 꽃밭"(flowerbed)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_flowerbed.py [미리보기 폴더]
- 출력: public/assets/의 tiles_flowerbed·props_flowerbed(png, json)과 bg_flowerbed.png
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 싸움을 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from functools import lru_cache
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image

from pix import INK, PAL, SHEETS, Cv, atlas, preview, rgba, save
from region_goblin import cell, grain, shade_oval
from world import (BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ground_uv, ink, lay, mesh, paste_in, rng,
                   rim, rock_field, rock_levels, spots, tile_noise, tube)

ID = "flowerbed"
TEAL, WATER, HEAL, LEAF, ROSE, PURPLE = PAL["teal"], PAL["water"], PAL["heal"], PAL["leaf"], PAL["rose"], PAL["purple"]
BRASS, FIRE, FOX, PAPER, IVORY, STEEL = PAL["brass"], PAL["fire"], PAL["fox"], PAL["paper"], PAL["ivory"], PAL["steel"]
RED, LACQ, DIRT, HAIR, BLUE, NIGHT = PAL["red"], PAL["lacquer"], PAL["dirt"], PAL["hair"], PAL["blue"], PAL["night"]
DUSK, NEON = PAL["void"][1], PAL["void"][4]
ROCKY = PAL["rock"]
GLOW, WHITE = PAL["glow"][0], PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
HOT = [ROSE[0], ROSE[1], NEON, ROSE[2], GLOW]
WINE = [PURPLE[1], ROSE[0], ROSE[1], NEON, ROSE[2]]
PLUM = [PURPLE[0], PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]]
MILK = [ROSE[1], ROSE[2], GLOW, IVORY[3], WHITE]
DISC = [FOX[2], FOX[3], BRASS[3], FIRE[4]]
VINE = [WATER[0], TEAL[0], HEAL[0], HEAL[1], HEAL[2]]
MAUVE = [PURPLE[0], PURPLE[1], STEEL[1], IVORY[0], IVORY[1]]
GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]


# ---------------------------------------------------------------- 함께 쓰는 붓

def around(m: np.ndarray) -> np.ndarray:
    """덩이를 두르는 한 픽셀"""
    out = np.zeros_like(m)
    out[1:] |= m[:-1]
    out[:-1] |= m[1:]
    out[:, 1:] |= m[:, :-1]
    out[:, :-1] |= m[:, 1:]
    return out & ~m


def over(cv: Cv, one: Cv, edge: str = INK, full: bool = False) -> None:
    """앞에 놓이는 것. 뒤와 겹치는 자리에만 테두리를 넣고, full이면 온 둘레에 넣는다"""
    lay(cv, np.zeros((cv.h, cv.w)), [edge], around(alpha(one)) & (full | alpha(cv)))
    cv.paste(one, 0, 0)


def ball(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: Sequence[str], bias: float = 0.0) -> np.ndarray:
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    m = np.hypot(nx, ny) <= 1
    lay(cv, np.clip(np.floor((0.56 - nx * 0.30 - ny * 0.40 + bias) * len(ramp)), 0, len(ramp) - 1), list(ramp), m)
    return m


def corolla(cv: Cv, cx: float, cy: float, rad: float, n: int, ramp: Sequence[str], rot: float = 0.0, flat: float = 1.0, notch: float = 0.30,
            bias: float = 0.0, seed: int = 1) -> np.ndarray:
    """꽃잎 n장을 둘러 핀 꽃부리. 잎마다 한 방향의 빛을 받고 잎 사이에 골이 진다"""
    x, y = mesh(cv.w, cv.h)
    dx, dy = x - cx, (y - cy) / flat
    d = np.hypot(dx, dy)
    k = (np.arctan2(dy, dx) - rot) * n / (2 * np.pi)
    i = np.round(k)
    f = (k - i) * 2
    size = 1 - rng(seed, 5).random(n) * 0.12
    edge = rad * size[i.astype(int) % n] * (1 - notch * np.abs(f) ** 2.6)
    m = d <= edge
    a = i * 2 * np.pi / n + rot
    lit = -(np.cos(a) * 0.55 + np.sin(a) * 0.83)
    lev = 2.35 + lit * 0.95 + (d / rad - 0.62) * 1.7 - f * 0.45 + bias
    if rad > 7:
        # 잎 가운데의 접힌 주름
        lev = np.where((np.abs(f) < 0.13) & (d < rad * 0.80), lev - 0.7, lev)
    lev = np.where(((1 - np.abs(f)) * np.pi * d / n < 0.62) & (d > rad * 0.3), lev - 1.5, lev)
    lay(cv, np.clip(np.floor(lev), 0, len(ramp) - 1), list(ramp), m)
    return m


def visage(cv: Cv, cx: int, cy: int, r: float, mood: str) -> None:
    """졸린 얼굴. mood는 doze(감음), half(반쯤 뜸), yawn(하품)"""
    if r < 2.5:
        cv.px(cx - 1, cy, ROSE[0]).px(cx + 1, cy, ROSE[0])
        return
    if r < 4.6:
        cv.rect(cx - 3, cy - 1, 2, 1, PURPLE[0]).rect(cx + 2, cy - 1, 2, 1, PURPLE[0])
        cv.rect(cx, cy + 1, 1, 2 if mood == "yawn" else 1, RED[1])
        return
    e = round(r * 0.46)
    if r < 10:
        for s in (-1, 1):
            ex = cx + s * e
            cv.rect(ex - 1, cy, 3, 1, INK).px(ex - s * 2, cy - 1, INK).px(ex + s * 2, cy - 1, INK)
            if mood == "half":
                cv.rect(ex - 1, cy - 1, 3, 1, PURPLE[3]).rect(ex - 1, cy + 1, 3, 1, WHITE).px(ex, cy + 1, INK)
            cv.rect(ex + (s > 0) - 1 + s, cy + 3, 2, 1, ROSE[2])
        if mood == "yawn":
            cv.oval(cx - 2, cy + 2, 5, 5, INK).oval(cx - 1, cy + 3, 3, 3, RED[1]).px(cx, cy + 5, ROSE[2])
        else:
            cv.rect(cx - 1, cy + 3, 3, 1, RED[1]).px(cx - 2, cy + 2, RED[1])
        return
    w, h = round(r * 0.30), round(r * 0.24)
    for s in (-1, 1):
        ex, ey = cx + s * e, cy - round(r * 0.08)
        if mood == "half":
            cv.oval(ex - w, ey - h, w * 2 + 1, h * 2 + 2, PURPLE[2])
            cv.rect(ex - w + 1, ey - h + 1, w, 1, PURPLE[3])
            for j in range(0, h + 1):
                ww = w - (j * j) // max(1, h)
                cv.rect(ex - ww, ey + j, ww * 2 + 1, 1, WHITE if j < h else IVORY[2])
            cv.rect(ex - 1 + (cx < BW // 2) * 1, ey, 3, h, INK).px(ex - 1 + (cx < BW // 2) * 1, ey, IVORY[2])
            cv.rect(ex - w - 1, ey - 1, w * 2 + 3, 1, INK)
        else:
            for i in range(-w, w + 1):
                cv.rect(ex + i, ey + 1 - (i * i) // max(1, w), 1, 2, INK)
        for i in (-w, 0, w):
            cv.px(ex + i + (i > 0) - (i < 0), ey + (3 if mood != "half" else -2) - (abs(i) > 0) * (mood != "half"), INK)
        cv.oval(ex - 2 + s, ey + h + 2, 5, 3, ROSE[2])
    my = cy + round(r * 0.42)
    if mood == "yawn":
        mw, mh = round(r * 0.36), round(r * 0.44)
        cv.oval(cx - mw, my - 2, mw * 2 + 1, mh + 2, INK).oval(cx - mw + 1, my - 1, mw * 2 - 1, mh, RED[0])
        cv.oval(cx - mw + 2, my + mh - 5, mw * 2 - 3, 4, ROSE[1])
    else:
        cv.rect(cx - 2, my + 1, 5, 1, RED[0]).px(cx - 3, my, RED[0]).px(cx + 3, my, RED[0]).rect(cx - 1, my + 2, 3, 1, ROSE[1])
        # 흘러내린 침
        cv.rect(cx + 3, my + 1, 1, 4, WATER[4]).px(cx + 3, my + 5, WHITE)


@lru_cache(maxsize=None)
def sleeper(rad: float, kind: int, mood: str, tone: int, edge: str) -> Cv:
    """얼굴이 있는 꽃 한 송이. kind는 0 모란, 1 들국화, 2 겹코스모스. edge가 비면 테두리를 두르지 않는다"""
    s = math.ceil(rad) * 2 + 5
    cv = Cv(s, s)
    c = s // 2
    ramp = ([HOT, PLUM, MILK, WINE][tone])
    n, notch, rot = ((9, 0.30, 0.2), (13, 0.42, 0.1), (8, 0.24, 0.0))[kind]
    corolla(cv, c, c, rad, n, ramp, rot, 1.0, notch, -0.35, 7 + kind)
    if rad >= 6:
        one = Cv(s, s)
        corolla(one, c, c, rad * 0.76, n - 1, ramp, rot + 0.33, 1.0, notch, 0.35, 11 + kind)
        over(cv, one, ramp[0])
    face = Cv(s, s)
    r = rad * (0.52 if rad >= 6 else 0.58)
    ball(face, c, c + (0.5 if rad > 6 else 0), r, r, DISC, 0.12)
    over(cv, face, ramp[0] if rad < 9 else FOX[0])
    visage(cv, c, c, r, mood)
    if edge:
        cv.outline(edge)
    return cv


def place(cv: Cv, one: Cv, x: int, y: int) -> None:
    """화면 밖으로 완전히 나간 것은 건너뛴다"""
    if -one.w < x < cv.w and -one.h < y < cv.h:
        paste_in(cv, one, x, y)


def drop_in(cv: Cv, one: Cv, cx: float, cy: float) -> None:
    place(cv, one, round(cx) - one.w // 2, round(cy) - one.h // 2)


def posy(cv: Cv, x: int, y: int, size: int, ramp: Sequence[str] = HOT, core: str = BRASS[3]) -> None:
    """작은 꽃. size는 1(봉오리 3px), 2(5px), 3(7px)"""
    lo, mid, hot, hi = ramp[:4]
    if size == 1:
        cv.grid(x - 1, y - 1, [".h.", "hcm", ".m."], {"h": hi, "m": mid, "c": hot})
    elif size == 2:
        cv.grid(x - 2, y - 2, [".hh..", "hhnhm", "hncnm", ".mnm.", "..ml."], {"h": hi, "n": hot, "m": mid, "l": lo, "c": core})
    else:
        cv.grid(x - 3, y - 3, ["..hh...", ".hhnhh.", "hhnnnhm", "hnncnnm", ".hncnm.", ".mnnnml", "..m.ml."], {"h": hi, "n": hot, "m": mid, "l": lo, "c": core})


LEAFLETS = [["..h", "hhm", "mml", ".l."], ["h..", "hhm", "lmm", ".l."], [".h.", "hmm", "hml", ".l."], ["hh.", "mmh", ".lm"]]


def leaflet(cv: Cv, x: int, y: int, k: int, cols: Sequence[str]) -> None:
    """덩굴잎 하나. cols는 어두운 색부터 셋"""
    cv.grid(x, y, LEAFLETS[k % 4], {"l": cols[0], "m": cols[1], "h": cols[2]})


def petal(cv: Cv, x: int, y: int, k: int, dim: bool = False) -> None:
    """떨어진 꽃잎 한 장"""
    a, b = (ROSE[0], ROSE[1]) if dim else (ROSE[1], ROSE[2])
    cv.dots([[(x, y), (x + 1, y)], [(x, y), (x + 1, y + 1)], [(x, y + 1), (x + 1, y)], [(x, y), (x, y + 1)]][k % 4], a).px(x, y + (k % 4 == 2), b)


def glint(cv: Cv, x: int, y: int, big: bool = False) -> None:
    """빛나는 꽃가루"""
    if big:
        cv.dots([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], BRASS[2]).px(x, y, FIRE[4])
    else:
        cv.px(x, y, BRASS[3])


# ---------------------------------------------------------------- 타일

BLADES = [["l..", "ml.", ".m."], ["..l", ".lm", ".m."], ["l.l", "mlm", ".m."], [".l", "lm", "m."], ["l.", "m.", "mm"]]


def blade(cv: Cv, x: int, y: int, k: int, hi: str = TEAL[1], lo: str = TEAL[1]) -> None:
    cv.grid(x, y, BLADES[k % 5], {"l": hi, "m": lo})


# 모든 변종이 함께 쓰는, 이음매에 걸친 자리. 비워 두면 넓은 바닥에 격자가 보인다
SEAMS = ((-1, 6), (-2, 15), (5, -1), (16, -2))


def turf(var: int, bare: bool = False) -> Cv:
    """꽃잎이 내려앉은 짙은 청록 풀밭"""
    cv = Cv(T, T)
    # 그늘이 모든 칸의 가운데에 지면 격자로 보이므로 변종마다 넓이를 달리하고 둘에는 넣지 않는다
    lay(cv, clean((grain(4, 8, 8011, var) * rim() > (0.62, 0.70, 0.66, 9, 0.72, 9)[var % 6]).astype(float), 2), [TEAL[0], WATER[1]])
    for i, (x, y) in enumerate(SEAMS):
        stamp(cv, lambda c, a, b, i=i: blade(c, a, b, i), x, y, T, T)
    for i, (x, y) in enumerate(spots(8100 + var, 17, 0, T - 3, 4.0)):
        blade(cv, x, y, i + var, TEAL[2] if (i + var) % 6 == 0 and 4 < y < 18 else HEAL[1] if (i + var) % 6 == 3 else TEAL[1])
    if not bare:
        for i, (x, y) in enumerate(spots(8130 + var, (3, 1, 2, 2, 1, 3)[var % 6], 2, T - 4, 7)):
            petal(cv, x, y, i + var, dim=(i + var) % 3 == 0)
    return cv


SLIPPER = ["...ooo....", "..ohhmo...", "..ohmmmo..", ".ohmyymko.", ".ohyymmko.", ".ohmmmmko.", "..ohiiimko", "..ohiiiiko", "..omiiiiko", "...omiiiko", "...ommmmko", "....ooooo."]


def extra(var: int) -> Cv:
    cv = turf(var + 6, bare=True)
    if var == 0:
        # 고리로 내려앉은 빛나는 꽃가루
        for i, (x, y) in enumerate(spots(8160, 15, 3, T - 4, 3.6)):
            glint(cv, x, y, big=i % 4 == 0)
            if i % 4 == 1:
                cv.px(x + 1, y, BRASS[1])
    else:
        cv.grid(7, 6, SLIPPER, {"o": INK, "h": ROSE[2], "m": NEON, "k": ROSE[0], "i": PURPLE[0], "y": BRASS[3]})
        for i, (x, y) in enumerate(((3, 5), (18, 7), (4, 18), (17, 19))):
            petal(cv, x, y, i)
    return cv


def drift(cv: Cv, x: int, y: int, k: int) -> None:
    """길에 쌓인 꽃잎 하나"""
    if k % 4 == 0:
        cv.rect(x, y + 1, 3, 1, ROSE[0]).rect(x, y, 2, 1, ROSE[2])
    elif k % 4 == 3:
        cv.rect(x, y, 2, 1, NEON).px(x + 1, y + 1, ROSE[0])
    elif k % 4 == 1:
        cv.rect(x, y, 2, 1, ROSE[2]).px(x + 2, y + 1, ROSE[2]).rect(x, y + 1, 2, 1, ROSE[0])
    else:
        cv.px(x, y, ROSE[2]).rect(x + 1, y + 1, 2, 1, ROSE[0])


def lane(var: int, plain: bool = False) -> Cv:
    """꽃잎이 수북이 쌓인 길"""
    cv = Cv(T, T).rect(0, 0, T, T, ROSE[1])
    if not plain:
        for i, (x, y) in enumerate(SEAMS):
            stamp(cv, lambda c, a, b, i=i: drift(c, a, b, i + 1), x, y, T, T)
    for i, (x, y) in enumerate(spots(8040 + var, 19, 0, T - 3, 3.8)):
        drift(cv, x, y, i + var)
    if not plain:
        for x, y in spots(8060 + var, 2, 3, T - 4, 8):
            cv.px(x, y, GLOW)
    return cv


EDGE_SEED = 8637


def lane_edge(mask: int) -> Cv:
    """풀밭과 닿는 쪽이 풀로 덮인 꽃잎 길. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽"""
    cv, g = lane(mask % 4, plain=True), turf((0, 3, 5)[mask % 3], bare=True)
    x, y = mesh(T, T)
    wob = 3.0 + (tile_noise(6, EDGE_SEED, mask) - 0.5) * 8
    near = np.full(x.shape, 99.0)
    for bit, d in ((1, y), (2, T - 1 - x), (4, T - 1 - y), (8, x)):
        if mask & bit:
            near = np.minimum(near, d)
    for bits, (cx, cy) in ((3, (16, 7)), (6, (16, 16)), (12, (7, 16)), (9, (7, 7))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 8 - np.hypot(x - cx, y - cy)), near)
    grassy = clean((near < wob).astype(float), 2) > 0
    arr, top = np.array(cv.im), np.array(g.im)
    arr[grassy] = top[grassy]
    lip = ~grassy & (np.roll(grassy, 1, 0) | np.roll(grassy, 1, 1)) & (x > 0) & (y > 0)
    cv.im = Image.fromarray(arr, "RGBA")
    lay(cv, x * 0, [ROSE[0]], lip)
    # 길 밖으로 흩어진 꽃잎
    r = rng(8070, mask)
    for k in range(5):
        px, py = int(r.integers(2, T - 4)), int(r.integers(2, T - 4))
        if grassy[py, px]:
            petal(cv, px, py, k, dim=k % 2 == 0)
    return cv


def stamp(cv: Cv, draw, x: int, y: int, ww: int, hh: int) -> None:
    """이음매에 걸친 것은 맞은편에도 찍는다. ww, hh가 0이면 그쪽으로는 잇지 않는다"""
    for ox in ((-ww, 0, ww) if ww else (0,)):
        for oy in ((-hh, 0, hh) if hh else (0,)):
            draw(cv, x + ox, y + oy)


def bush_top(var: int) -> Cv:
    """꽃 덤불의 윗면. 지도를 넓게 덮으므로 어둡게 가라앉힌다"""
    cv = Cv(T, T).rect(0, 0, T, T, WATER[0])
    dark, lit = [DUSK, TEAL[0], TEAL[0]], [LEAF[0], TEAL[0], HEAL[0]]
    items = [(x, y, k, True) for k, (x, y) in enumerate(((-2, 2), (-1, 9), (-2, 16), (4, -2), (11, -1), (18, -2)))]
    items += [(x, y, k, False) for k, (x, y) in enumerate(spots(8200 + var, 13, 2, T - 5, 4.4))]
    for x, y, k, wrap in items:
        d = T if wrap else 0
        stamp(cv, lambda c, a, b, k=k: leaflet(c, a, b, k, lit if k % 3 == 0 else dark), x, y, d, d)
    # 변종이 둘뿐이라 꽃 하나만 튀어도 넓게 깔면 격자가 된다. 꽃은 모두 잎과 비슷한 밝기로 둔다
    for x, y, big in (((5, 5, 1), (9, 8, 0), (18, 12, 0), (13, 19, 1), (3, 17, 0)), ((14, 4, 0), (19, 8, 1), (6, 12, 0), (10, 15, 1), (20, 19, 0)))[var]:
        cv.grid(x - 1, y - 1, [".h.", "hmm", ".m."] if big else ["m.", "hm"], {"h": PURPLE[1], "m": PURPLE[0]})
    return cv


def maw(cv: Cv, x: int, y: int) -> None:
    """덩굴 사이로 벌린 입. 왕의 새끼 덫이다"""
    cv.grid(x, y, [
        "....kkkkkk.....",
        "..kkGGggggkk...",
        ".kGGggggggddkk.",
        "kgGgrrrrrrrgddk",
        "kgrrtRRtRRtrrdk",
        "krRDtDDtDDtDRrk",
        "krDDDDDDDDDDDrk",
        "krDDDDDDDDDDDrk",
        "krRDDppppppDDrk",
        ".krtDppPPppDtk.",
        ".kdrtRRtRRtrdk.",
        "..kddrrrrrddk..",
        "...kkddddkkk...",
        ".....kkkk......",
    ], {"k": INK, "G": HEAL[3], "g": HEAL[2], "d": HEAL[1], "r": RED[2], "R": RED[1], "D": RED[0], "t": IVORY[3], "p": ROSE[1], "P": ROSE[2]})


def wall(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸(24x48)을 한 번에 그려 나눈다. 낮은 돌담 위로 꽃 덤불이 넘쳐흐른다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    tone, edge, dx, dy = rock_field(T, h, 12, 8, 8301, var, (3,))
    lev = rock_levels(tone, edge, dx, dy, spread=1.5, slope=1.3) + np.interp(y, [0, 14, 26, 48], [0.0, 0.5, 0.4, -0.5])
    lay(cv, clean(np.where(edge < 0.10, 0, np.clip(np.floor(lev), 1, 4))), MAUVE)

    # 담을 덮은 잎. 이음매에 걸치는 것은 세 변종이 같다
    shade, mid, lit = VINE[:3], VINE[1:4], VINE[2:5]
    r = rng(8310, var)
    cv.rect(0, 0, T, 9, WATER[0])
    for i in range(T):
        cv.rect(i, 9, 1, [2, 3, 3, 4, 3, 2, 1, 2][i % 8], WATER[0])
    shared = [(-2, 0, 0, shade), (-1, 4, 2, mid), (-2, 8, 1, mid), (-2, 13, 3, shade), (-1, 17, 0, mid), (-2, 22, 2, shade), (-1, 27, 1, mid), (-2, 32, 0, shade)]
    for a, b, k, cols in shared:
        stamp(cv, lambda c, p, q, k=k, cols=cols: leaflet(c, p, q, k, cols), a, b, T, 0)
    for i, (a, b) in enumerate(sorted(spots(8320 + var, 26, 1, T - 4, 2.9), key=lambda p: p[1])):
        if b < 11:
            leaflet(cv, a, b, i, lit if b < 4 and i % 2 else mid if i % 3 else shade)
    # 늘어진 덩굴 두 가닥. 위아래 칸을 아무 번호로나 이어도 끊기지 않게 자리를 고정한다
    for vx, end in ((7, 43), (16, 39)):
        for b in range(8, end):
            cv.px(vx + (1 if (b // 4) % 2 else 0), b, VINE[1])
            if b % 4 == 1:
                side = -3 if (b // 4) % 2 else 1
                leaflet(cv, vx + side, b, b // 4, mid if b < 32 else shade)
    flowers = [(0, 6, 3, HOT), (0, 26, 2, WINE)]
    for a, b, size, ramp in flowers:
        stamp(cv, lambda c, p, q, size=size, ramp=ramp: posy(c, p, q, size, ramp), a, b, T, 0)
    own = [[(6, 4, 3, HOT), (13, 7, 3, PLUM), (18, 3, 2, HOT), (8, 13, 2, HOT), (17, 15, 3, HOT), (17, 33, 2, HOT), (5, 38, 1, WINE)],
           [(5, 3, 2, PLUM), (12, 3, 3, HOT), (19, 5, 2, PLUM), (8, 34, 3, HOT), (19, 30, 1, PLUM)],
           [(6, 5, 3, PLUM), (12, 3, 2, HOT), (17, 6, 3, HOT), (7, 15, 3, HOT), (16, 13, 1, HOT), (17, 19, 2, PLUM), (7, 30, 2, PLUM), (17, 37, 1, HOT)]][var]
    for a, b, size, ramp in own:
        posy(cv, a, b, size, ramp)
    if var == 1:
        maw(cv, 4, 9)

    # 발치의 풀과 쌓인 꽃잎
    foot = [43] + [int(v) for v in r.integers(41, 45, 5)] + [43]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        for j in range(int(bot[i]), h):
            cv.px(i, j, WATER[0] if j == bot[i] else TEAL[0])
    for i, bx in enumerate((1, 6, 11, 16, 20)):
        blade(cv, bx + var % 2, 43 + (i + var) % 2, i + var, TEAL[1], TEAL[1])
    for i, bx in enumerate((3, 9, 14, 19)):
        petal(cv, bx - var, 45 + (i + var) % 2, i + var, dim=i % 2 == 0)
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"{ID}_top{i}": bush_top(i) for i in range(2)}
    for i in range(3):
        out[f"{ID}_face{i}"], out[f"{ID}_base{i}"] = wall(i)
    out |= {f"{ID}_floor{i}": turf(i) for i in range(6)} | {f"{ID}_extra{i}": extra(i) for i in range(2)}
    return out | {f"{ID}_path{i}": lane(i) for i in range(4)} | {f"{ID}_edge{i}": lane_edge(i) for i in range(1, 16)}


# ---------------------------------------------------------------- 소품

def leaf(cv: Cv, x: float, y: float, ang: float, ln: float, wd: float, ramp: Sequence[str] = VINE, edge: str = INK) -> None:
    """가운데 맥이 있는 넓은 잎 한 장. (x, y)는 잎자루 자리"""
    one = Cv(cv.w, cv.h)
    gx, gy = mesh(cv.w, cv.h)
    c, s = math.cos(ang), math.sin(ang)
    u = ((gx - x) * c + (gy - y) * s) / ln
    v = (-(gx - x) * s + (gy - y) * c) / wd
    m = (u >= 0) & (u <= 1) & (np.abs(v) <= np.sin(np.pi * np.clip(u, 0, 1) ** 0.8))
    up = v * (1 if c >= 0 else -1) < 0
    lay(one, np.where(up, 3, 2) - (np.abs(v) > 0.72) * (~up) * 1 + (np.abs(v) > 0.6) * up * (u > 0.3), list(ramp), m)
    lay(one, gx * 0, [ramp[1]], m & (np.abs(v * wd) < 0.5) & (u < 0.85))
    over(cv, one, edge)


def tussock(cv: Cv, cx: float, y: float, half: float, seed: int, petals: int = 3) -> None:
    """소품 발치의 풀 둔덕"""
    one, r = Cv(cv.w, cv.h), rng(seed)
    for i in range(math.ceil(cx - half), math.floor(cx + half) + 1):
        u = (i - cx) / half
        ln = round(2.4 * math.sqrt(max(0, 1 - u * u)) + r.random() * 2.6)
        # 밑이 곧으면 받침대처럼 보인다. 양 끝을 둥글게 들어 올린다
        sole = round(y) - round(3.2 * (1 - math.sqrt(max(0, 1 - u * u))))
        for j in range(ln + 1):
            one.px(i, sole - j,TEAL[0] if j == 0 else TEAL[2] if j == ln and i % 3 == 0 else HEAL[1] if j >= ln - 1 and i % 3 == 1 else TEAL[1])
    over(cv, one)
    for k in range(petals):
        petal(cv, round(cx + r.uniform(-half * 0.6, half * 0.5)), round(y - 2), k)


def yawn(k: int) -> Cv:
    """하품하는 사람 키의 꽃. 0은 꾸벅꾸벅, 1은 입을 크게 벌린다"""
    cv = Cv(44, 58)
    tube(cv, [(21, 52, 3), (23, 47, 2.6), (21, 40, 2.4), (22, 30, 2.4)], VINE[1:], 8501, 0.3)
    leaf(cv, 21, 52, -2.75, 15, 5)
    leaf(cv, 23, 53, -0.35, 15, 5)
    tussock(cv, 22, 55, 15, 8502)
    head = Cv(44, 58)
    cy = 21 if k == 0 else 20
    corolla(head, 21.5, cy, 19.5, 9, HOT, 0.15 + k * 0.12, 0.96, 0.32, -0.4, 3)
    one = Cv(44, 58)
    corolla(one, 21.5, cy, 15.5, 8, HOT, 0.5 + k * 0.12, 0.96, 0.30, 0.4, 4)
    over(head, one, ROSE[0])
    face = Cv(44, 58)
    ball(face, 21.5, cy + 0.5, 10.8, 10.4, DISC, 0.14)
    over(head, face, FOX[0])
    over(cv, head)
    fx, fy = 21, cy
    if k == 0:
        for s in (-1, 1):
            ex = fx + (5 if s > 0 else -4)
            cv.grid(ex - 2, fy - 3, [".ppp.", "ppppp", "ooooo", "owkwo", ".www."], {"p": PURPLE[3], "o": INK, "w": WHITE, "k": INK})
            cv.px(ex + s * 3, fy - 2, INK).rect(ex - 1 + s, fy + 3, 3, 1, ROSE[2])
        cv.oval(fx - 1, fy + 4, 5, 4, INK).rect(fx + 1, fy + 5, 1, 2, RED[1])
    else:
        for s in (-1, 1):
            ex = fx + (5 if s > 0 else -4)
            cv.dots([(ex - 2, fy - 3), (ex - 1, fy - 4), (ex, fy - 4), (ex + 1, fy - 4), (ex + 2, fy - 3), (ex + s * 3, fy - 2)], INK)
            cv.rect(ex - 1 + s, fy - 1, 3, 1, ROSE[2])
        cv.oval(fx - 4, fy - 1, 10, 11, INK).oval(fx - 3, fy, 8, 9, RED[0]).rect(fx - 1, fy + 1, 4, 1, IVORY[3])
        cv.oval(fx - 2, fy + 5, 6, 4, ROSE[1]).rect(fx - 1, fy + 5, 2, 1, ROSE[2])
        cv.px(fx + 10, fy - 2, WATER[4]).rect(fx + 9, fy - 1, 2, 2, WATER[4]).px(fx + 9, fy, WHITE)
    # 하품을 가리려다 만 잎손
    leaf(cv, 23, 43, -0.75 - k * 0.28, 15, 4.4)
    leaf(cv, 20, 45, -2.45 + k * 0.15, 13, 4)
    return ink(cv)


def festoon(cv: Cv, path: Sequence[tuple[float, float]], seed: int, spread: float, every: float, edge: str = WATER[0], flowers: float = 0.45) -> None:
    """길을 따라 잎과 꽃이 뭉친 덩굴"""
    r = rng(seed)
    pts: list[tuple[float, float]] = []
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        n = max(1, round(math.hypot(x1 - x0, y1 - y0) / every))
        pts += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n)]
    body = Cv(cv.w, cv.h)
    marks = [(px + r.uniform(-spread, spread), py + r.uniform(-spread, spread), int(r.integers(4))) for px, py in pts for _ in range(3)]
    for i, (px, py, k) in enumerate(sorted(marks, key=lambda q: -q[1])):
        leaflet(body, round(px) - 1, round(py) - 1, k, VINE[1:4] if i % 3 else VINE[2:5])
    over(cv, body, edge)
    placed: list[tuple[int, int]] = []
    for px, py in pts:
        if r.random() > flowers:
            continue
        q = (round(px + r.uniform(-spread, spread)), round(py + r.uniform(-spread, spread)))
        if any(math.hypot(q[0] - a, q[1] - b) < 6.5 for a, b in placed):
            continue
        placed.append(q)
        one = Cv(cv.w, cv.h)
        posy(one, *q, 3 if len(placed) % 3 else 2, (HOT, HOT, PLUM, MILK)[len(placed) % 4], BRASS[2])
        over(cv, one, PURPLE[0])


def arch() -> Cv:
    """꽃 덩굴이 휘감은 문. 가운데는 뚫렸고 등이 하나 매달렸다"""
    W, H = 64, 66
    cv = Cv(W, H)
    x, y = mesh(W, H)
    wood = [HAIR[0], DIRT[0], ROCKY[2], ROCKY[3], ROCKY[4]]
    for px in (9, 54):
        tube(cv, [(px, 59, 3.2), (px, 28, 2.8)], wood, 8511 + px, 0.8)
        tube(cv, [(px + (6 if px < 30 else -6), 60, 1.8), (px + (5 if px < 30 else -5), 30, 1.6)], wood, 8512 + px, 0.6)
        for yy in (36, 46, 56):
            cv.line([(min(px, px + (6 if px < 30 else -6)), yy), (max(px, px + (6 if px < 30 else -6)), yy - 2)], wood[3])
    d = np.hypot((x - 31.5) / 24, (y - 30) / 23)
    ring = (d > 0.86) & (d < 1.10) & (y < 32)
    lay(cv, np.clip(np.floor(2.4 - (d - 0.98) * 10 - (x - 31) / 40), 0, 4), wood, ring)
    festoon(cv, [(11, 58), (10, 30), (13, 18), (22, 10), (32, 7), (42, 10), (51, 18), (53, 30), (52, 58)], 8521, 3.6, 2.8, flowers=0.8)
    festoon(cv, [(18, 16), (19, 26)], 8523, 1.2, 3, flowers=0.3)
    festoon(cv, [(45, 16), (44, 30)], 8524, 1.2, 3, flowers=0.3)
    lamp = Cv(W, H)
    lamp.rect(31, 12, 1, 6, RED[2]).rect(29, 17, 5, 1, BRASS[2])
    ball(lamp, 31, 22.5, 5, 5, [FOX[1], FOX[2], FIRE[3], FIRE[4], WHITE], 0.15)
    lamp.rect(29, 27, 5, 1, BRASS[1]).rect(31, 28, 1, 4, RED[2]).px(30, 30, RED[1]).px(32, 31, RED[1])
    lamp.line([(28, 20), (28, 24)], FOX[2]).line([(34, 20), (34, 24)], FOX[1])
    over(cv, lamp)
    tussock(cv, 11, 63, 9, 8525)
    tussock(cv, 52, 63, 9, 8526)
    return ink(cv)


def censer(k: int) -> Cv:
    """향이 피어오르는 세발 향로"""
    cv = Cv(28, 40)
    for px, b in ((7, 36), (20, 36), (14, 37)):
        leg = Cv(28, 40)
        leg.poly([(px - 2, 28), (px + 3, 28), (px + 1, b), (px - 1, b)], GOLD[1]).line([(px - 1, 29), (px - 1, b)], GOLD[2])
        over(cv, leg)
    pot = Cv(28, 40)
    x, y = mesh(28, 40)
    ball(pot, 13.5, 26.5, 10, 6.5, GOLD[:4], 0.05)
    pot.rect(3, 21, 22, 3, GOLD[2]).rect(3, 21, 14, 1, GOLD[4]).rect(3, 23, 22, 1, GOLD[0])
    for px in (6, 11, 16, 21):
        pot.grid(px - 1, 25, [".r.", "rhr", ".r."], {"r": ROSE[0], "h": NEON if k else ROSE[1]})
    over(cv, pot)
    ear = Cv(28, 40)
    ear.rect(1, 17, 2, 7, GOLD[2]).rect(25, 17, 2, 7, GOLD[1])
    over(cv, ear)
    lid = Cv(28, 40)
    t = (y - 13) / 8
    half = 9.5 * np.sqrt(np.clip(t, 0, 1) * (2 - np.clip(t, 0, 1)))
    lay(lid, np.clip(np.floor(3.4 - (x - 13.5) / 5.5 - t * 0.6), 0, 3), GOLD[:4], (np.abs(x - 13.5) <= half) & (t >= 0) & (y <= 20))
    for px, py in ((9, 18), (13, 17), (17, 18), (11, 15), (16, 15)):
        lid.rect(px, py, 2, 1, FIRE[3] if k else FIRE[2])
    lid.rect(12, 10, 3, 3, GOLD[2]).px(12, 10, GOLD[4]).rect(13, 9, 1, 1, GOLD[3])
    over(cv, lid)
    ink(cv)
    # 향은 테두리 없이 피어오른다
    tail = [(10, 14), (8, 12), (7, 9), (9, 7), (11, 5), (10, 3)] if k == 0 else [(10, 14), (8, 11), (9, 8), (7, 6), (6, 4), (8, 2)]
    side = [(17, 13), (19, 11), (20, 8), (18, 6), (17, 4)] if k == 0 else [(17, 13), (18, 10), (17, 8), (19, 6), (21, 4), (20, 2)]
    for pts, a, b in ((tail, PURPLE[4], PURPLE[3]), (side, ROSE[2], ROSE[1])):
        cv.line([(p[0] + 1, p[1]) for p in pts], b).line(pts, a)
    cv.dots([(13 + k, 4), (5 + k, 13)], FIRE[4])
    return cv


def shoes() -> Cv:
    """가지런히 벗어 둔 신 세 켤레. 주인은 돌아오지 않는다"""
    cv = Cv(50, 22)
    cols = [{"h": PAPER[3], "m": PAPER[1], "k": DIRT[2], "i": DIRT[0], "y": DIRT[1]},
            {"h": ROSE[2], "m": NEON, "k": ROSE[0], "i": PURPLE[0], "y": BRASS[3], "g": GLOW},
            {"h": STEEL[3], "m": STEEL[1], "k": STEEL[0], "i": INK, "y": IVORY[3], "g": STEEL[2]}]
    rows = [["...hm..", "..hmmk.", ".hymykk", ".mhymyk", ".hiiiyk", ".miiiik", ".hiiiik", ".miiiik", ".hiiiyk", ".mhmymk", "..mmkk."],
            ["..hm...", ".hhmm..", ".hmmmk.", "hmyymmk", "hmmmmmk", "hmiiimk", "hiiiiik", "hiiiiik", "hmiiimk", "hmgggmk", ".mmmkk."],
            ["..hhm..", ".hhmmk.", ".hmmmk.", "hhmmmkk", "hgmmmkk", "yyyyyyy", "hiiiiik", "hiiiiik", "hmiiimk", "hmmmmkk", ".mmkkk."]]
    for i in range(3):
        for flip in (0, 1):
            one = Cv(50, 22)
            one.grid(1 + i * 17 + flip * 7, 8 - (i == 1), [r[::-1] if flip else r for r in rows[i]], cols[i])
            over(cv, one)
    ink(cv)
    for i, (px, py) in enumerate(((5, 3), (24, 2), (32, 5), (44, 3))):
        petal(cv, px, py, i)
    return cv


def pot() -> Cv:
    """깨진 화분에서 새 꽃이 고개를 내밀었다"""
    W, H = 38, 38
    cv = Cv(W, H)
    clay = [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4], FOX[3]]
    x, y = mesh(W, H)
    # 쏟아진 흙
    soil = Cv(W, H)
    m = np.hypot((x - 24) / 12, (y - 35) / 6) + (fbm(x, y, 3, 3, 8541, 1) - 0.5) * 0.4 < 1
    lay(soil, np.where(fbm(x, y, 2, 2, 8542, 1) - (y - 31) * 0.08 > 0.45, 2, 1), [ROCKY[0], ROCKY[1], ROCKY[2]], m & (y < 36))
    over(cv, soil)
    # 금이 간 쪽은 옆구리가 떨어져 나갔다
    crack = 19 + np.interp(y, [16, 19, 22, 25, 28, 31, 35], [-1, -4, 0, -3, 1, -1, 3])
    body = Cv(W, H)
    s = (x - 14) / (11 - (y - 17) / 18 * 3.2)
    lay(body, np.clip(np.floor(3.3 - s * 1.7), 0, 4), clay, (np.abs(s) <= 1) & (y >= 17) & (y <= 35) & (x < crack))
    for px in range(5, 19):
        if px < crack[24, 0]:
            body.px(px, 24, clay[1]).px(px, 25, clay[5] if px < 10 else clay[4])
    lay(body, x * 0, [clay[5]], alpha(body) & (x >= crack - 1.01) & (y > 21))
    over(cv, body)
    lip = Cv(W, H)
    lip.poly([(2, 14), (17, 14), (15, 16), (18, 18), (2, 18)], clay[3]).rect(2, 14, 13, 1, clay[5]).rect(2, 18, 16, 1, clay[1])
    over(cv, lip)
    for pts, c in (([(29, 35), (35, 31), (35, 35)], clay[3]), ([(25, 35), (28, 32), (29, 35)], clay[4])):
        one = Cv(W, H)
        one.poly(pts, c)
        over(cv, one)
    stem = Cv(W, H)
    stem.line([(23, 31), (26, 25), (25, 17)], VINE[3]).line([(24, 31), (27, 25), (26, 17)], VINE[1])
    over(cv, stem)
    leaf(cv, 26, 26, -0.35, 9, 3)
    leaf(cv, 8, 14, -2.1, 8, 2.8)
    leaf(cv, 9, 14, -1.0, 7, 2.4)
    bloom = Cv(W, H)
    paste_in(bloom, sleeper(9.4, 0, "doze", 0, ""), 13, 0)
    over(cv, bloom)
    return ink(cv)


def bulb() -> Cv:
    """고개 숙인 줄기 끝에 등처럼 빛나는 꽃봉오리"""
    cv = Cv(28, 42)
    tube(cv, [(10, 37, 1.8), (8, 28, 1.5), (8, 16, 1.4), (11, 7, 1.4), (17, 5, 1.3), (19, 9, 1.2)], VINE[1:], 8551, 0.2)
    leaf(cv, 9, 37, -0.35, 14, 4)
    leaf(cv, 9, 36, -2.5, 9, 3.2)
    leaf(cv, 8, 22, -2.3, 8, 2.6)
    tussock(cv, 12, 39, 10, 8552, 2)
    bud = Cv(28, 42)
    x, y = mesh(28, 42)
    t = (y - 10) / 16
    half = 7.4 * np.interp(t, [0, 0.2, 0.55, 0.85, 1], [0.35, 0.78, 1.0, 0.86, 0.5])
    s = (x - 18.5) / half
    core = np.hypot((x - 17.5) / 7, (y - 20) / 8)
    lay(bud, np.clip(np.floor(4.7 - core * 3.0 - (s > 0.7) * 0.8), 0, 4), [FOX[1], FOX[2], FIRE[3], FIRE[4], WHITE], (np.abs(s) <= 1) & (t >= 0) & (t <= 1))
    for c in (-0.42, 0.42):
        lay(bud, x * 0, [FOX[2]], (np.abs(s - c * (0.7 + t * 0.4)) * half < 0.5) & (t > 0.25) & (t <= 0.92))
    over(cv, bud)
    # 받침과 벌어진 끝
    cap = Cv(28, 42)
    cap.poly([(14, 14), (16, 9), (21, 9), (23, 14), (21, 12), (19, 15), (16, 12)], HEAL[1]).line([(16, 10), (14, 14)], HEAL[2])
    over(cv, cap)
    for px in (13, 18, 23):
        cv.grid(px - 1, 25, ["nhn", ".n."], {"n": NEON, "h": ROSE[2]})
    ink(cv)
    for px, py in ((8, 28), (25, 30), (16, 32), (21, 34)):
        glint(cv, px, py, big=px == 16)
    return cv


SEAT = (150, 130)


def sail(cv: Cv, x0: float, y0: float, ang: float, ln: float, wd: float, ramp: Sequence[str], bias: float = 0.0) -> None:
    """병풍 한 폭을 이루는 커다란 꽃잎. 금실로 가를 두르고 잎맥을 수놓았다"""
    x, y = mesh(cv.w, cv.h)
    c, s = math.cos(ang), math.sin(ang)
    u = ((x - x0) * c + (y - y0) * s) / ln
    v = (-(x - x0) * s + (y - y0) * c)
    q = np.clip(u, 0, 1)
    half = wd * np.interp(q, [0, 0.2, 0.45, 0.70, 0.84, 0.93, 0.98, 1.0], [0.30, 0.55, 0.84, 1.0, 0.92, 0.66, 0.36, 0.10])
    m = (u >= 0) & (u <= 1) & (np.abs(v) <= half)
    r = np.abs(v) / np.maximum(half, 1)
    side = v * (1 if c >= 0 else -1) / wd
    lev = 0.4 + u * 3.3 + (u > 0.88) * 0.9 - side * 0.9 - r**2 * 0.5 + bias + (fbm(u * 60, v, 14, 3, 8561, 2) - 0.5) * 1.0
    one = Cv(cv.w, cv.h)
    lay(one, clean(np.clip(np.floor(lev), 0, len(ramp) - 1)), list(ramp), m)
    # 잎맥
    w = v / np.maximum(half, 1)
    for k in (-0.55, 0.0, 0.55):
        lay(one, x * 0, [ramp[0] if k else ramp[1]], m & (np.abs(w - k * (0.6 + u * 0.4)) * half < 0.5) & (u < 0.86 - abs(k) * 0.25) & (u > 0.15))
    # 금실로 놓은 별 무늬와 끝에 어린 달빛
    for uu, vv in ((0.86, 0.0), (0.72, 0.30), (0.72, -0.30), (0.56, 0.0)):
        px, py = round(x0 + c * uu * ln - s * vv * wd), round(y0 + s * uu * ln + c * vv * wd)
        one.dots([(px, py - 1), (px - 1, py), (px + 1, py), (px, py + 1)], BRASS[3] if uu > 0.6 else BRASS[2])
    inner = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
    lay(one, np.clip(np.floor(2.6 - side * 1.4 - (1 - u)), 0, 3), [BRASS[0], BRASS[1], BRASS[2], BRASS[3]], m & ~inner)
    over(cv, one)


def quilt(cv: Cv, x0: int, y0: int, w: int, h: int, ramp: Sequence[str], trim: str, seed: int) -> None:
    """겹쳐 깐 비단 보료 한 장. 양 끝이 둥글고 금박 무늬가 있다"""
    x, y = mesh(cv.w, cv.h)
    e = np.maximum(np.abs(x - (x0 + (w - 1) / 2)) - (w / 2 - h / 2), 0)
    m = np.hypot(e, y - (y0 + (h - 1) / 2)) <= h / 2
    one = Cv(cv.w, cv.h)
    puff = np.where(e > w / 2 - h / 2 - 5, 0, np.sin((x - x0) / 11 * np.pi) ** 2)
    lay(one, np.clip(np.floor(3.3 - (y - y0) / h * 2.6 + puff * 0.5 - (x - x0) / w * 0.6), 0, 3), list(ramp), m)
    for px in range(x0 + 9, x0 + w - 8, 11):
        one.grid(px - 1, y0 + h // 2 - 1, [".t.", "t.t", ".t."], {"t": trim})
    over(cv, one)


def bolster(cv: Cv, cx: int, cy: int, r: int) -> None:
    """꽃을 수놓은 베개의 마구리"""
    one = Cv(cv.w, cv.h)
    one.oval(cx - r, cy - r, r * 2 + 1, r * 2 + 1, BRASS[2]).oval(cx - r + 1, cy - r + 1, r * 2 - 1, r * 2 - 1, PURPLE[1])
    corolla(one, cx, cy, r - 1.5, 6, HOT, 0.3)
    one.rect(cx - 1, cy - 1, 3, 3, BRASS[3])
    over(cv, one)


def seat() -> Cv:
    """마님의 자리. 층층이 깐 비단 보료 뒤로 커다란 꽃잎이 병풍처럼 펼쳐진다.
    마님(약 110x110)이 앞에 앉아도 꽃잎 끝과 보료 자락이 둘레로 남는다"""
    W, H = SEAT
    cv = Cv(W, H)
    cx, foot = 74.5, 112
    lush = [PURPLE[1], ROSE[0], ROSE[1], NEON, ROSE[2]]
    dusk = [PURPLE[0], PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]]
    up = -math.pi / 2
    for a, ln, wd in ((1.18, 74, 15), (0.80, 92, 17), (0.40, 104, 18)):
        for s in (1, -1):
            sail(cv, cx, foot, up + s * a, ln, wd, dusk, 0.35)
    sail(cv, cx, foot, up, 109, 19, dusk, 0.35)
    for a, ln, wd in ((1.34, 70, 13), (0.99, 80, 16), (0.60, 88, 17), (0.20, 93, 17)):
        for s in (1, -1):
            sail(cv, cx, foot, up + s * a, ln, wd, lush, 0.55)
    # 꽃받침: 보료 뒤에 두른 잎
    for a, ln in ((-2.95, 62), (-0.19, 62), (-2.72, 52), (-0.42, 52)):
        leaf(cv, cx, 112, a, ln, 9)
    for x0, y0, w, ramp, trim in ((4, 117, 142, [PURPLE[0], PURPLE[1], PURPLE[2], PURPLE[3]], BRASS[2]), (9, 108, 132, [BRASS[0], BRASS[1], BRASS[2], BRASS[3]], RED[1]),
                                  (6, 99, 138, [TEAL[0], TEAL[1], TEAL[2], TEAL[3]], BRASS[3]), (13, 90, 124, [ROSE[0], ROSE[1], NEON, ROSE[2]], BRASS[3])):
        quilt(cv, x0, y0, w, 11, ramp, trim, 8570)
    for px, py, r in ((15, 88, 8), (134, 88, 8), (24, 76, 6), (125, 76, 6)):
        bolster(cv, px, py, r)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"yawn0": yawn(0), "yawn1": yawn(1), "arch": arch(), "censer0": censer(0), "censer1": censer(1), "shoes": shoes(), "pot": pot(), "bulb": bulb(), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

MOON = (104, 34, 19)
HOUSE = (252, 90)


def sky(cv: Cv) -> None:
    """노을이 남은 자줏빛 밤하늘"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 80, 6, 8600, 3)
    d = np.hypot((x - HOUSE[0]) * 0.42, y - 78)
    lev = y / 17 + (n - 0.5) * 2.4 + 0.55 +np.clip(1 - d / 70, 0, 1) * 1.4
    lay(cv, clean(np.where(y < 4 + n * 4, 0, np.clip(np.floor(lev), 0, 5)), 2), [DUSK, PURPLE[0], PURPLE[1], PURPLE[2], ROSE[1], ROSE[2]])
    for i, (px, py) in enumerate(((22, 12), (58, 9), (150, 16), (178, 7), (206, 19), (302, 10), (338, 18), (366, 8), (404, 14), (438, 7), (466, 20), (322, 27), (72, 24), (386, 28))):
        cv.px(px, py, PURPLE[4])
        if i % 4 == 0:
            cv.dots([(px - 1, py), (px + 1, py), (px, py - 1), (px, py + 1)], PURPLE[3]).px(px, py, WHITE)
    mx, my, r = MOON
    m = np.hypot(x - mx, y - my)
    n = fbm(x, y, 13, 9, 8605, 2)
    lay(cv, x * 0, [PURPLE[2]], clean((m + (n - 0.5) * 1.6 < r + 8).astype(float), 3) > 0)
    lay(cv, x * 0, [PURPLE[3]], clean((m + (n - 0.5) * 1.2 < r + 3.5).astype(float), 3) > 0)
    c = fbm(x, y, 9, 8, 8603, 2)
    lay(cv, np.where(c < 0.36, 0, np.where((x - mx) * 0.6 + (y - my) * 0.8 > r * 0.62, 0, 1 + (c > 0.62))), [GLOW, FIRE[4], IVORY[3]], m <= r)
    # 달을 가르는 구름
    w = fbm(x, y, 46, 5, 8604, 3)
    for px, py, ww, hh in ((84, 46, 52, 4), (136, 30, 30, 3), (352, 38, 66, 5), (430, 52, 50, 5), (184, 50, 40, 3)):
        e = np.hypot((x - px) / ww, (y - py) / hh) + (w - 0.5) * 1.8
        lay(cv, (y - py + (w - 0.5) * 8 > 0).astype(float), [ROSE[2], ROSE[1]], clean((e < 0.86).astype(float), 3) > 0)


def swell(pts: Sequence[tuple[float, float]], seed: int, rough: float) -> np.ndarray:
    """언덕의 등선"""
    i = np.arange(BW, dtype=float)
    xs, ys = np.array([p[0] for p in pts], float), np.array([p[1] for p in pts], float)
    k = np.clip(np.searchsorted(xs, i, side="right") - 1, 0, len(xs) - 2)
    t = (i - xs[k]) / (xs[k + 1] - xs[k])
    t = t * t * (3 - 2 * t)
    return np.round(ys[k] * (1 - t) + ys[k + 1] * t + (fbm(i[None], i[None] * 0, 6, 9, seed, 2)[0] - 0.5) * rough)


def flower_hill(cv: Cv, line: np.ndarray, seed: int, ground: tuple[str, str], beds: Sequence[tuple[str, str]], pitch: float, low: int = 106) -> None:
    """멀리 이어지는 꽃밭. 이랑마다 다른 빛깔의 꽃이 점점이 핀다"""
    x, y = mesh(BW, BH)
    dep = y - line[None, :]
    m = (dep >= 0) & (y < low)
    lay(cv, (dep < 1).astype(float), list(ground), m)
    row = np.sqrt(np.clip(dep, 0, None) * 5 + 3) / pitch * 2 + fbm(x, x * 0, 60, 9, seed, 1) * 1.4
    k = np.floor(row).astype(int)
    f = row - k
    sp = fbm(x, y, 1.7, 1.3, seed + 1, 1)
    pick = (k * 7 + np.floor(fbm(x, y * 0, 90, 9, seed + 2, 1) * 3).astype(int)) % len(beds)
    for j, (hi, lo) in enumerate(beds):
        mine = m & (dep > 0) & (pick == j) & (f < 0.74) & (sp > 0.34)
        lay(cv, (sp + (0.4 - f) * 0.5 > 0.50).astype(float), [lo, hi], mine)


def haze(cv: Cv, y0: float, thick: float, col: str, seed: int, cut: float, x0: int = 0, x1: int = BW) -> None:
    """땅에 붙어 흐르는 꽃가루 안개"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 60, 4, seed, 3)
    m = (np.abs(y - y0) / thick + (0.62 - n) * 2.4 < cut) & (x >= x0) & (x < x1)
    lay(cv, x * 0, [col], clean(m.astype(float), 3) > 0)


def pavilion(cv: Cv) -> None:
    """등롱을 줄줄이 건 정자. 비단 발에 마님의 그림자가 비친다"""
    cx, by = HOUSE
    x, y = mesh(BW, BH)
    one = Cv(BW, BH)
    # 돌 기단과 계단
    for k, (hw, y0, h) in enumerate(((44, by - 7, 5), (48, by - 2, 6))):
        one.rect(cx - hw, y0, hw * 2, h, IVORY[0]).rect(cx - hw, y0, hw * 2, 1, IVORY[2]).rect(cx - hw, y0 + h - 1, hw * 2, 1, PURPLE[1])
        for px in range(cx - hw + 9 + k * 4, cx + hw - 2, 13):
            one.rect(px, y0 + 1, 1, h - 1, PURPLE[1])
    for k in range(3):
        one.rect(cx - 9 - k * 2, by - 7 + k * 4, 19 + k * 4, 4, ROSE[1]).rect(cx - 9 - k * 2, by - 7 + k * 4, 19 + k * 4, 1, ROSE[2]).rect(cx - 9 - k * 2, by - 4 + k * 4, 19 + k * 4, 1, ROSE[0])
    # 불 밝힌 안쪽
    top = by - 35
    d = np.hypot((x - cx) / 40, (y - (by - 19)) / 20)
    lay(one, np.clip(np.floor(4.4 - d * 3.2), 0, 4), [FOX[1], FOX[2], FIRE[3], FIRE[4], IVORY[3]], (np.abs(x - cx) < 38) & (y >= top) & (y < by - 7))
    # 발에 비친 그림자: 관을 쓴 커다란 입과 넓은 치마
    sh = PURPLE[0]
    one.oval(cx - 15, by - 31, 31, 11, sh).oval(cx - 14, by - 24, 29, 8, sh)
    for i in range(-13, 14):
        g = by - 23 + round((i / 13) ** 2 * -2)
        one.rect(cx + i, g - 1, 1, 3, FIRE[3])
    for i in range(-12, 13, 4):
        one.px(cx + i, by - 24, sh).px(cx + i + 2, by - 22, sh).px(cx + i + 2, by - 23, sh)
    one.rect(cx - 5, by - 34, 11, 4, sh).rect(cx - 1, by - 36, 3, 2, sh)
    one.poly([(cx - 5, by - 18), (cx + 5, by - 18), (cx + 17, by - 8), (cx - 17, by - 8)], sh)
    one.line([(cx - 8, by - 15), (cx - 17, by - 18), (cx - 20, by - 23)], sh, 2).rect(cx - 22, by - 26, 4, 3, sh)
    # 걷어 묶은 비단 발
    for s in (-1, 1):
        for j in range(27):
            w = 9 - round(6 * math.sin(min(1, j / 17) * math.pi / 2)) if j < 17 else 3 + (j - 17) // 3
            a = cx + s * 36 - (w if s > 0 else 0)
            one.rect(a, top + j, w, 1, ROSE[1]).px(a + w // 3, top + j, ROSE[2]).px(a + w * 2 // 3, top + j, ROSE[0])
        one.rect(cx + s * 36 - (3 if s > 0 else 0), top + 17, 3, 2, BRASS[3])
    # 기둥과 난간
    for px in (cx - 40, cx - 21, cx + 18, cx + 37):
        far = px in (cx - 21, cx + 18)
        one.rect(px, top, 3 if far else 4, by - 7 - top, RED[1]).rect(px, top, 1, by - 7 - top, RED[2]).rect(px + (2 if far else 3), top, 1, by - 7 - top, RED[0])
    for s in (-1, 1):
        a = cx - 36 if s < 0 else cx + 21
        one.rect(a, by - 15, 16, 1, RED[2]).rect(a, by - 10, 16, 1, RED[1])
        for k in range(2, 16, 4):
            one.rect(a + k, by - 14, 1, 4, RED[1])
    # 처마 밑 단청
    one.rect(cx - 41, top - 3, 83, 3, TEAL[1]).rect(cx - 41, top - 3, 83, 1, TEAL[2])
    for px in range(cx - 39, cx + 40, 6):
        one.rect(px, top - 2, 2, 2, RED[2]).px(px + 3, top - 2, BRASS[3])
    # 기와지붕: 가운데가 높고 추녀 끝이 들린다
    ridge, eave = by - 60, top - 3
    v = (y - ridge) / (eave - ridge)
    hw = 9 + 47 * np.clip(v, 0, 1.3) ** 1.7
    s = (x - cx) / hw
    drop = eave + 2 - np.abs((x - cx) / 56) ** 3.5 * 8
    m = (np.abs(s) <= 1) & (y >= ridge) & (y <= drop)
    fan = (s * 13) % 1.0
    lev = 2.2 - s * 1.0 - (fan > 0.62) * 1.0 + (fan < 0.22) * 0.8 + (v < 0.12) * 0.6
    lay(one, np.clip(np.floor(lev), 0, 4), [NIGHT[1], BLUE[1], STEEL[1], NIGHT[4], STEEL[3]], m)
    lay(one, ((x.astype(int) // 2) % 2).astype(float), [NIGHT[1], STEEL[3]], m & (y > drop - 1.5))
    one.rect(cx - 10, ridge - 2, 21, 3, STEEL[1]).rect(cx - 10, ridge - 2, 21, 1, STEEL[3])
    one.grid(cx - 3, ridge - 10, ["...y...", "..yyo..", "...y...", "..yyo..", ".yywyo.", ".yyyyo.", "..yyo..", "...y..."], {"y": BRASS[2], "w": FIRE[4], "o": BRASS[1]})
    lay(cv, x * 0, [PURPLE[0]], around(alpha(one)))
    cv.paste(one, 0, 0)
    # 추녀에서 늘인 등롱 줄
    for sgn in (-1, 1):
        ax, ay = cx + sgn * 45, eave - 3
        bx, bz = cx + sgn * 128, by - 24
        pts = [(round(ax + (bx - ax) * t), round(ay + (bz - ay) * t + math.sin(t * math.pi) * 13)) for t in np.linspace(0, 1, 13)]
        cv.line(pts, PURPLE[0])
        cv.rect(bx - 1, bz - 3, 2, 34, LACQ[0]).rect(bx - 1, bz - 3, 1, 34, LACQ[2])
        for k in (2, 5, 8, 11):
            lantern(cv, *pts[k], 4 if k % 3 else 5)
    for px in (cx - 30, cx + 30):
        lantern(cv, px, eave + 3, 5)


def lantern(cv: Cv, x: int, y: int, r: int) -> None:
    w = r - 1
    cv.rect(x, y, 1, 2, RED[1])
    cv.oval(x - w - 1, y + 1, w * 2 + 3, r * 2 - 1, PURPLE[0]).oval(x - w, y + 2, w * 2 + 1, r * 2 - 3, FIRE[2]).oval(x - w, y + 2, w * 2 - 1, r * 2 - 4, FIRE[3])
    cv.rect(x - 1, y + 3, 2, max(1, r - 3), FIRE[4]).rect(x, y + r * 2, 1, 3, RED[2])


def road(y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """정자에서 내려오는 꽃잎 길의 가운데와 반폭"""
    t = np.clip((y - HOUSE[1]) / 34, 0, 1)
    return HOUSE[0] - 14 * t + np.sin(t * 3.2) * 11, 10 + 60 * t**2.0


def ground(cv: Cv) -> np.ndarray:
    """청록 풀밭과 가운데로 갈수록 두터운 꽃잎 자리"""
    x, y = mesh(BW, BH)
    u, v, _ = ground_uv()
    g = fbm(u, v, 20, 4, 8700, 3)
    seam = 97 + np.round(fbm(x, x * 0, 4, 9, 8701, 1) * 3)
    lay(cv, clean((g > 0.56) + (g < 0.36) * 2.0, 2), [TEAL[0], TEAL[1], WATER[1]], y >= seam)
    n = fbm(u, v, 13, 3, 8702, 3) - 0.5
    mid, half = road(y)
    yard = 1 - np.abs((x - 240) / 200) ** 2.4 - np.abs((y - 176) / 47) ** 2.4 + n * 1.7
    trail = 1 - np.abs(x - mid) / half + n * 0.5
    wear = np.maximum(yard, trail - np.clip(y - 118, 0, None) * 0.055)
    on = clean(((wear > 0.22) & (y >= seam)).astype(float), 3) > 0
    rim_ = clean(((wear > 0.04) & (y >= seam)).astype(float), 2) > 0
    lay(cv, x * 0, [ROSE[0]], rim_ & (fbm(u, v, 3, 1, 8703, 1) > 0.44))
    d = fbm(u, v, 17, 2.6, 8704, 3)
    calm = np.clip(1 - np.hypot((x - 240) / 190, (y - 176) / 62), 0, 1)
    lay(cv, clean((d < 0.40 - calm * 0.5).astype(float), 2), [ROSE[1], PURPLE[2]], on)
    # 정자의 불빛이 길에 번진다
    lit = np.hypot((x - mid) / (half * 0.8), (y - 98) / 20) + (fbm(u, v, 6, 1.2, 8705, 2) - 0.5) * 2.2
    lay(cv, x * 0, [ROSE[2]], on & clean((lit < 0.62).astype(float), 2).astype(bool))
    return np.where(on, 1.0, np.where(rim_, 0.5, 0.0))


def litter(cv: Cv, wear: np.ndarray) -> None:
    """꽃잎과 풀포기. 가까울수록 크고, 싸우는 자리에는 드물다"""
    r = rng(8710)
    yy = 101.0
    while yy < BH + 6:
        s = (yy - 60) / 45
        gap = 5 + s * 5
        xx = r.uniform(-gap, 0)
        while xx < BW:
            px, py = int(xx), int(yy + r.uniform(-1.6, 1.6) * s)
            if 0 <= px < BW and 0 <= py < BH:
                w, roll = wear[py, px], r.random()
                ln = max(1, round(s * 0.9))
                if w > 0.8:
                    if roll < 0.32:
                        cv.rect(px, py, ln + 1, 1, ROSE[2] if roll < 0.18 else ROSE[0])
                        if s > 1.6 and roll < 0.12:
                            cv.rect(px + 1, py + 1, ln, 1, ROSE[2])
                    elif roll < 0.35:
                        cv.px(px, py, BRASS[3])
                elif roll < 0.42:
                    for k in range(-ln, ln + 1):
                        hh = max(1, round(ln * 1.6 - abs(k) * 0.8))
                        for j in range(hh):
                            cv.px(px + k + round(k * j * 0.2), py - j, TEAL[1] if k <= 0 or j < hh - 1 else TEAL[2])
                elif roll < 0.66:
                    cv.rect(px, py, ln + 1, 1, ROSE[1]).px(px, py - 1, ROSE[2])
                elif roll < 0.70:
                    glint(cv, px, py, big=s > 1.4)
            xx += gap * r.uniform(0.6, 1.4)
        yy += 2.0 + s * 2.4
    # 꽃잎 자리의 결. 바람에 쓸려 모인 데와 성긴 데를 나누어 넓은 분홍이 평평해 보이지 않게 한다
    u, v, _ = ground_uv()
    heap = fbm(u, v, 15, 2.4, 8712, 2)
    yy = 106.0
    while yy < BH - 2:
        s = (yy - 60) / 45
        for xx in np.arange(r.uniform(0, 4), BW - 6, 3.2 + s * 1.5):
            px, py = int(xx + r.uniform(-1.5, 1.5)), int(yy + r.uniform(-1, 1) * s)
            if 0 <= px < BW and py < BH - 1 and wear[py, px] > 0.8 and heap[py, px] > 0.50 + r.random() * 0.16:
                ln = 1 + round(s * 0.7)
                cv.rect(px, py + 1, ln, 1, ROSE[0])
                if r.random() < 0.62:
                    cv.rect(px, py, ln, 1, ROSE[2])
        yy += 1.4 + s * 1.1


def stalk(cv: Cv, pts: list[tuple[float, float, float]], edge: str, ramp: Sequence[str]) -> None:
    """굵은 꽃대 하나. 줄기를 두르는 작은 칸에서만 셈한다"""
    x0, y0 = math.floor(min(p[0] - p[2] for p in pts)) - 2, math.floor(min(p[1] - p[2] for p in pts)) - 2
    x1, y1 = math.ceil(max(p[0] + p[2] for p in pts)) + 3, math.ceil(max(p[1] + p[2] for p in pts)) + 3
    one = Cv(x1 - x0, y1 - y0)
    tube(one, [(a - x0, b - y0, q) for a, b, q in pts], list(ramp), 8720, 0.3)
    one.outline(edge)
    paste_in(cv, one, x0, y0)


def big_leaf(cv: Cv, x: float, y: float, ang: float, ln: float, wd: float, ramp: Sequence[str], edge: str) -> None:
    s = math.ceil(ln) + 6
    one = Cv(s * 2, s * 2)
    leaf(one, s, s, ang, ln, wd, ramp, edge)
    one.outline(edge)
    place(cv, one, round(x) - s, round(y) - s)


def sleepers(cv: Cv) -> None:
    """졸린 얼굴의 꽃들이 줄지어 섰다. 멀수록 작고 어둡다"""
    r = rng(8730)
    rows = ((82, 3.0, 9.5, PURPLE[1]), (88, 4.4, 13, PURPLE[1]), (95, 6.4, 18, PURPLE[0]), (103, 8.6, 25, INK))
    for k, (yy, rad, gap, edge) in enumerate(rows):
        xx = r.uniform(-gap, 0)
        while xx < BW + gap:
            px, py = xx + r.uniform(-1, 1) * gap * 0.15, yy + r.uniform(-1, 1) * rad * 0.35
            mid, half = road(np.array(py + rad * 2.0))
            clear = float(half) + rad + 2 + k * 5
            house = 52 + rad if k < 2 else 0
            if abs(px - float(mid)) > max(clear, house):
                foot = py + rad * 2.3
                cv.line([(round(px), round(py)), (round(px), round(foot))], HEAL[0] if k < 2 else HEAL[1], 1 + (k > 1))
                if k > 0:
                    big_leaf(cv, px, foot - 1, -0.5, rad * 1.3, rad * 0.42, VINE, WATER[0])
                    big_leaf(cv, px, foot - 1, -2.64, rad * 1.3, rad * 0.42, VINE, WATER[0])
                tone = int(r.choice([0, 0, 1, 3, 2] if k > 0 else [0, 3, 1]))
                drop_in(cv, sleeper(rad, int(r.integers(3)), ("doze", "half", "doze", "yawn")[int(r.integers(4))], tone, edge), px, py)
            xx += gap * r.uniform(0.85, 1.2)


def giants(cv: Cv) -> None:
    """양옆에서 굽어보는 큰 꽃"""
    r = rng(8735)
    for pts, lv, (hx, hy, rad, kind, mood, tone) in (
            ([(62, 128, 3.6), (70, 112, 2.8), (67, 86, 2.4)], ((66, 122, -0.5, 26, 7), (62, 124, -2.6, 24, 7)), (66, 84, 15, 1, "doze", 1)),
            ([(424, 126, 3.6), (416, 112, 2.8), (418, 82, 2.4)], ((420, 122, -0.5, 24, 7), (420, 122, -2.7, 26, 7)), (418, 80, 16, 2, "yawn", 1)),
            ([(16, 146, 6), (27, 118, 4.6), (24, 62, 3.8)], ((20, 138, -0.45, 38, 10), (18, 134, -2.3, 26, 9)), (24, 58, 29, 0, "half", 0)),
            ([(466, 146, 6), (455, 120, 4.6), (457, 60, 3.8)], ((462, 138, -2.72, 38, 10), (462, 134, -0.8, 26, 9)), (457, 56, 28, 2, "doze", 0))):
        stalk(cv, pts, INK, VINE)
        for a, b, ang, ln, wd in lv:
            big_leaf(cv, a, b, ang, ln, wd, VINE, INK)
        # 밑동은 넓은 잎 다섯 장에 묻힌다. 바깥 잎부터 놓아 가운데가 앞에 온다
        bx, by, br = pts[0]
        for a, ln in ((-0.10, 3.4), (-0.90, 3.4), (-0.27, 3.2), (-0.73, 3.2), (-0.52, 2.5)):
            big_leaf(cv, bx, by + 5, a * math.pi, br * ln + r.uniform(0, 2), br * 0.95, VINE, WATER[0])
        drop_in(cv, sleeper(rad, kind, mood, tone, INK), hx, hy)


def pollen(cv: Cv) -> None:
    """떠다니는 꽃가루. 정자 둘레와 길 위에 짙다"""
    r = rng(8740)
    for _ in range(150):
        px, py = int(np.clip(r.normal(250, 120), 2, BW - 3)), int(np.clip(r.normal(82, 22), 14, 128))
        big = r.random() < 0.16
        glint(cv, px, py, big)


def fringe(cv: Cv, ps: dict[str, Cv]) -> None:
    """앞쪽 양 귀퉁이의 소품과 꽃 덤불"""
    put = lambda n, x, foot: paste_in(cv, ps[f"{ID}_{n}"], x, foot - ps[f"{ID}_{n}"].h + 1)
    put("bulb", 40, 164)
    put("bulb", 424, 160)
    put("shoes", 4, 184)
    put("censer1", 446, 190)
    r = rng(8750)
    for side in (0, 1):
        for i, (dx, dy, rad, tone, kind, mood) in enumerate(((46, 232, 9, 1, 1, "doze"), (4, 214, 13, 3, 0, "half"), (28, 224, 12, 0, 2, "yawn"), (8, 238, 12, 1, 1, "doze"), (56, 241, 7, 0, 0, "doze"))):
            px = dx if side == 0 else BW - 1 - dx
            for a in (-0.35, -1.2, -1.95, -2.8):
                big_leaf(cv, px, dy + rad * 0.6, a, rad * 1.7 + r.uniform(0, 3), rad * 0.42, VINE, INK)
            drop_in(cv, sleeper(rad, (kind + side) % 3, mood if not side else ("half", "yawn", "doze", "half", "doze")[i], (tone + side * (i % 2) * 3) % 4, INK), px, dy)


def bg(ps: dict[str, Cv]) -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    x, y = mesh(BW, BH)
    far = swell(((0, 60), (70, 54), (150, 64), (240, 58), (330, 66), (410, 54), (480, 60)), 8610, 3)[None, :]
    lay(cv, (y > far + 5).astype(float), [PURPLE[2], PURPLE[1]], (y >= far) & (y < 100))
    flower_hill(cv, swell(((0, 66), (110, 72), (252, 66), (370, 73), (480, 65)), 8611, 2), 8620, (PURPLE[1], PURPLE[2]),
                ((ROSE[1], ROSE[0]), (PURPLE[3], PURPLE[2]), (ROSE[2], ROSE[1])), 2.4)
    haze(cv, 73, 5, ROSE[2], 8640, 0.75)
    flower_hill(cv, swell(((0, 80), (120, 83), (252, 79), (360, 84), (480, 79)), 8612, 2), 8630, (TEAL[0], TEAL[1]),
                ((NEON, ROSE[1]), (PURPLE[3], PURPLE[2]), (ROSE[2], NEON), (ROSE[1], ROSE[0])), 3.0)
    pavilion(cv)
    wear = ground(cv)
    litter(cv, wear)
    sleepers(cv)
    giants(cv)
    pollen(cv)
    fringe(cv, ps)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["######################", "######################", "######################", "########.......#######", "#####..........#######", "###.............######", "##................####", "##.......###.......###",
        "#........###........##", "#...................##", "##.................###", "####......##......####", "######....##....######", "######################"]


def mob(k: int) -> Image.Image:
    return cell(f"mobs_{ID}.png", 0, k % 4, 48, 48)


def lord(row: int = 0) -> tuple[Image.Image, int, int]:
    """왕의 첫 장과 발이 닿는 자리"""
    box = json.loads((SHEETS / "boss_flytrap.json").read_text(encoding="utf-8"))
    return cell("boss_flytrap.png", 0, row, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """게임과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    way = {(11 + k, j) for k in (0, 1) for j in range(5, 7)} | {(i, 6 + k) for i in range(5, 13) for k in (0, 1)} | {(5 + k, j) for k in (0, 1) for j in range(6, 11)} | {(i, 9 + k) for i in range(5, 17) for k in (0, 1)} | {(15, 11), (14, 11), (14, 12), (15, 12)}
    way = {p for p in way if not solid(*p)}
    r = rng(8900)
    cv = Cv(cw * T, ch * T)
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            elif (i, j) in way:
                near = [(i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j)]
                mask = sum(1 << k for k, p in enumerate(near) if p not in way and not solid(*p))
                name = f"edge{mask}" if mask else f"path{r.integers(4)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
            if not solid(i, j):
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
    cv.im.alpha_composite(dark)
    put = [(ps[f"{ID}_{n}"].im, i, j) for n, i, j in (
        ("seat", 11, 3), ("arch", 6, 5), ("yawn0", 16, 7), ("yawn1", 3, 8), ("censer0", 7, 5), ("shoes", 8, 5), ("pot", 4, 10), ("bulb", 13, 8), ("bulb", 4, 6), ("censer1", 18, 9),
        ("yawn1", 8, 11), ("shoes", 17, 10), ("pot", 14, 5), ("arch", 15, 11), ("yawn0", 2, 9))]
    put.append((chest(False).im, 12, 8))
    put += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((9, 6), (10, 9), (7, 7), (8, 9)))]
    put += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 8), (12, 10), (15, 9), (16, 5), (13, 10)))]
    boss, ox, oy = lord()
    if king:
        put.append((boss, 11, 4))
    for im, i, j in sorted(put, key=lambda q: q[2]):
        px, py = i * T + 12, j * T + 21
        if im is boss:
            shade_oval(cv, px, py, 80, 12)
            paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
            continue
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(back: Cv, king: int) -> Cv:
    """king이 0보다 작으면 몹 다섯, 아니면 그 줄의 왕과 몹 둘"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), 32, 61, px, py) for k, (px, py) in enumerate(((198, 150), (206, 212), (140, 138), (148, 196)))]
    if king >= 0:
        who.append((*lord(king), 336, 200))
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((0, 262, 150), (3, 262, 222))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 186), (392, 166)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 벽 윗면, 길을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 28, T * 9), rng(8950)
    for j in range(9):
        for i in range(28):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 12 else f"{ID}_top{r.integers(2)}" if i < 20 else f"{ID}_path{r.integers(4)}"], i * T, j * T)
    return cv


def gather(out: Path, names: Sequence[str]) -> None:
    """미리보기를 두 줄로 모아 한 장(all.png)에 담는다"""
    ims = [Image.open(out / f"{n}.png") for n in names]
    cols = [ims[:len(ims) // 2], ims[len(ims) // 2:]]
    big = Image.new("RGB", (sum(max(i.width for i in c) + 12 for c in cols), max(sum(i.height + 12 for i in c) for c in cols)), rgba(DUSK)[:3])
    x = 0
    for c in cols:
        y = 0
        for im in c:
            big.paste(im, (x, y))
            y += im.height + 12
        x += max(i.width for i in c) + 12
    big.save(out / "all.png")


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", range(2)), ("face", range(3)), ("base", range(3)), ("floor", range(6)), ("extra", range(2)), ("edge", range(1, 16)), ("path", range(4))) for i in n}
SIZES = {"yawn0": (44, 58), "yawn1": (44, 58), "arch": (64, 66), "censer0": (28, 40), "censer1": (28, 40), "shoes": (50, 22), "pot": (38, 38), "bulb": (28, 42), "seat": SEAT}


def inspect(ts: dict[str, Cv], ps: dict[str, Cv], back: Cv) -> None:
    if set(ts) != TILE_NAMES:
        raise ValueError(f"타일 이름이 규격과 다름: {set(ts) ^ TILE_NAMES}")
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


def main() -> None:
    ts, ps = tiles(), props()
    back = bg(ps)
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 4, bg="#ffffff")
        preview(pim, out / "props.png", 5, bg=TEAL[0])
        preview(back.im, out / "bg.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_seat.png", 3)
        preview(battle(back, -1).im, out / "battle.png", 3)
        preview(battle(back, 0).im, out / "battle_king.png", 3)
        preview(plain_field(ts).im, out / "field.png", 2)
        gather(out, ("map", "map_seat", "tiles", "bg", "battle", "battle_king", "props"))
    inspect(ts, ps, back)
    for im, n in ((tim, f"tiles_{ID}"), (pim, f"props_{ID}"), (back.im, f"bg_{ID}")):
        check(im, n)
    save(tim, f"tiles_{ID}.png", tpos)
    save(pim, f"props_{ID}.png", ppos)
    save(back.im, f"bg_{ID}.png")


if __name__ == "__main__":
    main()
