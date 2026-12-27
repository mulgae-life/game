"""산신각(저주에 걸린 호랑이의 사당)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_shrine.py [미리보기 폴더]
- 출력: public/assets/의 tiles_shrine·props_shrine(png)과 bg_shrine.png, tools/art/sheets/의 json
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, Cv, atlas, preview, rgba, save
from place_snakepit import ball, over
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, HORIZON, T, alpha, check, chest, clean, clipped, fbm, flat_top, ground_uv, ink, lay, mesh, paste_in, rng, spots, tile_noise, tube

ID = "shrine"
HAIR, ROCK, DIRT, PAPER, IVORY = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["paper"], PAL["ivory"]
BRASS, RED, NIGHT, FIRE, BLUE = PAL["brass"], PAL["red"], PAL["night"], PAL["fire"], PAL["blue"]
LACQ, FOX, TEAL, ROSE, WATER, LEAF = PAL["lacquer"], PAL["fox"], PAL["teal"], PAL["rose"], PAL["water"], PAL["leaf"]
WHITE = PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
PILLAR = [RED[0], RED[1], RED[1], RED[2], RED[3]]
GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
WAX = [PAPER[0], IVORY[2], IVORY[3], IVORY[3], WHITE]
REDWAX = [RED[0], RED[1], RED[2], RED[2], RED[3]]
OLD = [PAPER[0], DIRT[4], PAPER[1], PAPER[1], PAPER[2]]  # 바랜 그림 종이. 빈자리의 흰빛이 도드라지게 누렇다
# 다섯 빛깔. 흰 줄로 가른다
FIVE = [RED[2], BLUE[2], BRASS[2], TEAL[2], IVORY[3]]

KEY = {
    "k": INK, "w": WHITE, "i": IVORY[3], "j": IVORY[2], "l": IVORY[1], "L": IVORY[0], "o": RED[3], "r": RED[2], "R": RED[1], "q": RED[0],
    "C": BLUE[4], "c": BLUE[3], "b": BLUE[2], "B": BLUE[1], "D": BLUE[0], "u": TEAL[3], "t": TEAL[2], "T": TEAL[1], "U": TEAL[0],
    "y": BRASS[3], "Y": BRASS[2], "z": BRASS[1], "Z": BRASS[0], "x": ROSE[2], "e": ROSE[1], "E": ROSE[0],
    "m": PAPER[3], "a": PAPER[2], "A": PAPER[1], "g": PAPER[0], "s": DIRT[4], "d": DIRT[2], "G": DIRT[1],
    "O": LACQ[4], "f": LACQ[3], "F": LACQ[2], "Q": LACQ[1], "h": HAIR[1], "H": HAIR[2],
    "1": FIRE[1], "2": FIRE[2], "3": FIRE[3], "4": FIRE[4], "n": NIGHT[1], "p": LEAF[2], "P": LEAF[1], "v": LEAF[3],
}


# ---------------------------------------------------------------- 함께 쓰는 부품

# 촛불. 장마다 흔들림이 다르다
FLAMES = {
    "big": [
        ["...1...", "...21..", "..121..", "..232..", ".12331.", ".23432.", ".234432", ".234432", "..2442.", "...33.."],
        ["....1..", "...1...", "..122..", "..1321.", ".12332.", ".23432.", ".234332", "1234432", ".12442.", "...33.."],
        ["..1....", "...1...", "...21..", "..232..", ".1232..", ".234321", "1234432", ".234432", "..2442.", "...33.."],
    ],
    "mid": [
        ["..1..", ".121.", ".232.", "23432", "23432", ".242."],
        ["...1.", "..21.", ".1321", ".2432", "23432", ".242."],
        [".1...", ".12..", "1232.", "23421", "23432", ".242."],
    ],
    "small": [[".2.", "232", "343", ".4."], ["..2", ".32", "343", ".4."], ["2..", "23.", "343", ".4."]],
    "dot": [["2", "3", "4"]] * 3,
}


def flame(cv: Cv, cx: int, foot: int, size: str, k: int = 0) -> None:
    """foot은 불꽃의 맨 아랫줄"""
    rows = FLAMES[size][k % 3]
    cv.grid(cx - len(rows[0]) // 2, foot - len(rows) + 1, rows, KEY)


def candle(cv: Cv, cx: int, foot: int, w: int, h: int, size: str, k: int = 0, ramp: list[str] = WAX, seed: int = 0) -> None:
    """녹아 흐른 초 한 자루. 불꽃 바로 아래가 가장 밝다"""
    x0 = cx - w // 2
    for i in range(w):
        t = i / max(1, w - 1)
        drop = (seed * 3 + i * 5) % 4 if 0 < i < w - 1 else 0
        top = foot - h + (1 if i in (0, w - 1) and w > 2 else 0)
        for y in range(top, foot + 1):
            v = (y - top) / h
            lev = 3.6 - t * 2.4 - v * 0.9
            cv.px(x0 + i, y, ramp[min(4, max(0, math.floor(lev)))])
        if w > 3 and drop > 1:
            # 흘러내린 촛농
            cv.rect(x0 + i, top, 1, min(h - 2, 2 + drop * 2), ramp[4]).px(x0 + i, top + min(h - 2, 2 + drop * 2), ramp[1])
    if w > 3:
        cv.rect(x0 + 1, foot - h, w - 2, 1, FIRE[4])
        cv.px(cx, foot - h - 1, INK)
    flame(cv, cx, foot - h - (1 if w > 3 else 0), size, k)


def talisman(cv: Cv, x: int, y: int, w: int, h: int, red: bool = False, line: str | None = INK) -> None:
    """부적. 글자로 읽히지 않게 좌우가 같은 곡선만 그린다"""
    one = Cv(w + 2, h + 2)
    a, b, c = (RED[2], RED[1], INK) if red else (BRASS[3], BRASS[2], RED[2])
    one.rect(1, 1, w, h, a).rect(w, 1, 1, h, b).rect(1, h, w, 1, b)
    mid = (w + 1) / 2
    for j in range(1, h - 1):
        s = abs(math.sin(j * 0.95)) * (w / 2 - 1.2)
        for q in (-1, 1):
            one.px(math.floor(mid + q * s + 0.5), 1 + j, c)
    paste_in(cv, one.outline(line) if line else one, x - 1, y - 1)


def lotus(cv: Cv, cx: float, cy: float, rad: float, petals: int = 8, core: str = BRASS[3], leaf: tuple[str, str, str] = (RED[1], RED[2], ROSE[2])) -> None:
    """단청의 연꽃. 바깥으로 갈수록 짙다"""
    x, y = mesh(cv.w, cv.h)
    a = np.arctan2(y - cy, x - cx)
    d = np.hypot(x - cx, y - cy) / (rad * (0.80 + 0.20 * np.abs(np.cos(a * petals / 2))))
    lay(cv, x * 0, [WHITE], d < 1)
    lay(cv, np.where(d > 0.72, 0, np.where(d > 0.5, 1, 2)), list(leaf), d < 0.86)
    lay(cv, x * 0, [core], np.hypot(x - cx, y - cy) < rad * 0.3)


def girder(cv: Cv, x0: int, x1: int, y0: int, h: int, posts: list[int], span: int, dim: int = 0) -> None:
    """단청을 올린 들보. 기둥 자리의 연꽃에서 다섯 빛깔 띠가 양쪽으로 퍼지고 가운데는 옥색으로 비운다"""
    x, y = mesh(cv.w, cv.h)
    mid = y0 + (h - 1) / 2
    d = np.min([np.abs(x - p) for p in posts], axis=0)
    # 띠의 끝은 물결처럼 굴린다
    e = d - span + np.abs(y - mid) * 0.9 + np.cos((y - mid) * 2.2) * 0.6
    band = np.floor(e / 2).astype(int)
    m = (x >= x0) & (x < x1) & (y >= y0) & (y < y0 + h)
    body = 2.6 - (y - y0) / h * 2.2
    lay(cv, np.floor(np.clip(body, 0, 2)), [TEAL[0], TEAL[1], TEAL[2]], m)
    ramp = [IVORY[3], RED[2], RED[1], IVORY[3], BLUE[3], BLUE[2], IVORY[3], BRASS[3], BRASS[2]]
    lay(cv, band, ramp[::-1], m & (band >= 0) & (band < 9))
    lay(cv, np.floor(np.clip(body, 0, 2)), [RED[0], RED[1], RED[2]], m & (band < 0))
    cv.rect(x0, y0, x1 - x0, 1, BRASS[3]).rect(x0, y0 + 1, x1 - x0, 1, RED[1]).rect(x0, y0 + h - 2, x1 - x0, 1, RED[1]).rect(x0, y0 + h - 1, x1 - x0, 1, BRASS[1])


def rafters(cv: Cv, x0: int, x1: int, y0: int, step: int, rad: float) -> None:
    """서까래 마구리에 그린 꽃. 한 줄로 늘어선다"""
    for i in range(x0, x1, step):
        cx, cy = i + step / 2 - 0.5, y0 + rad - 0.5
        x, y = mesh(cv.w, cv.h)
        d = np.hypot(x - cx, y - cy)
        lay(cv, np.where(d < rad * 0.34, 2, np.where(d < rad * 0.72, 1, 0)), [TEAL[1], IVORY[3], RED[2]], d < rad)
        lay(cv, x * 0, [TEAL[2]], (d < rad) & (d >= rad * 0.72) & (x + y < cx + cy - 0.5))


# 까치. 왼쪽 아래를 내려다본다
MAGPIE = [
    "..kkk...........",
    ".kwkkk..........",
    "zkkkkkk.........",
    "..kkkkkkk.......",
    "...wwkbbkk......",
    "...wwwkcbbkk....",
    "....wwwkkkbkkk..",
    ".....wwjk.kkkkk.",
    "......zz....kkkk",
    "......zz......kk",
]


# ---------------------------------------------------------------- 호랑이가 빠져나간 그림

def tiger_mask(w: int, h: int, ox: float, oy: float, s: float) -> np.ndarray:
    """그림에서 호랑이만 오려 낸 자리. 앉은 채 고개를 돌려 이쪽을 보던 모습이다. (ox, oy)는 왼쪽 위, s는 100x80 틀의 배율"""
    x, y = mesh(w, h)
    u, v = (x - ox) / s, (y - oy) / s
    m = np.zeros(x.shape, bool)

    def limb(pts: list[tuple[float, float, float]]) -> None:
        nonlocal m
        for a, b, r in smooth(pts, 10):
            m |= np.hypot(u - a, v - b) < r
    # 등과 엉덩이
    limb([(38, 47, 12), (52, 48, 14), (66, 52, 16), (76, 60, 17)])
    # 앞다리 둘과 발
    limb([(36, 48, 9), (32, 60, 7.4), (31, 74, 6.8)])
    limb([(51, 50, 9), (51, 62, 7.4), (50, 74, 6.8)])
    for a, r in ((28, 10), (47, 10), (74, 15)):
        m |= (np.hypot((u - a) / r, (v - 75) / 6.4) < 1)
    m &= v < 80
    # 넓적한 머리와 두 귀. 양 볼의 털이 세 갈래로 삐친다
    one = Cv(w, h)
    side = [(8, 2), (17, 9), (20, 17), (25, 21), (21, 24), (26, 30), (20, 32), (22, 39), (13, 38), (6, 43)]
    head = [(27 - a, b) for a, b in side] + [(27 + a, b) for a, b in reversed(side)]
    one.poly([(round(ox + a * s), round(oy + b * s)) for a, b in head], INK)
    m |= alpha(one)
    for q in (-1, 1):
        m |= np.hypot(u - 27 - q * 15, v - 6) < 6.4
    # 하늘로 말아 올린 굵은 꼬리
    limb([(86, 70, 5), (99, 66, 5), (106, 54, 5), (101, 41, 4.8), (96, 29, 4.8), (101, 17, 5), (111, 15, 5)])
    return m


def tiger_trace(cv: Cv, ox: float, oy: float, s: float, m: np.ndarray) -> None:
    """흰 자리에 희미하게 눌린 붓 자국. 줄무늬가 있어 무엇이 빠져나갔는지 안다"""
    one = Cv(cv.w, cv.h)
    at = lambda pts: [(round(ox + a * s), round(oy + b * s)) for a, b in pts]
    # 볼 아래의 턱선, 뒷다리의 둥근 허벅지, 발가락
    for pts in ([(52, 22), (47, 25), (52, 31), (46, 33), (48, 39), (39, 39), (32, 44), (22, 44), (14, 39)],
                [(62, 74), (59, 66), (61, 57), (68, 51), (76, 50)], [(41, 56), (41, 72)],
                [(25, 75), (25, 79)], [(30, 75), (30, 79)], [(44, 75), (44, 79)], [(49, 75), (49, 79)], [(66, 75), (66, 79)], [(71, 75), (71, 79)]):
        one.line(at(pts), IVORY[2])
    # 이마, 볼, 등, 다리, 꼬리의 줄무늬
    for pts in ([(23, 8), (27, 10), (31, 8)], [(21, 12), (27, 14), (33, 12)], [(12, 20), (17, 22)], [(42, 20), (37, 22)], [(11, 28), (16, 28)], [(43, 28), (38, 28)],
                [(55, 35), (54, 44)], [(63, 37), (63, 46)], [(72, 40), (73, 47)], [(81, 45), (83, 52)], [(88, 54), (86, 61)], [(92, 63), (87, 67)],
                [(27, 58), (33, 60)], [(26, 66), (32, 67)], [(47, 59), (53, 61)], [(47, 67), (53, 68)],
                [(99, 59), (107, 62)], [(101, 50), (110, 50)], [(97, 42), (105, 38)], [(91, 32), (100, 30)], [(94, 21), (102, 24)], [(103, 11), (105, 19)]):
        one.line(at(pts), IVORY[3], 2 if s > 0.7 else 1)
    a = np.array(one.im)
    a[~m] = 0
    cv.paste(Image.fromarray(a, "RGBA"), 0, 0)


def needles(cv: Cv, pads: list[tuple[float, float, float]]) -> None:
    """부챗살 같은 솔잎을 층층이 얹는다. (x, y, 반지름)"""
    x, y = mesh(cv.w, cv.h)
    for px, py, r in pads:
        d = np.hypot((x - px) / r, (y - py) / (r * 0.72))
        m = (d < 1 + 0.12 * np.cos(np.arctan2(y - py, x - px) * 14)) & (y <= py + 1)
        ray = np.floor(np.arctan2(y - py - 2, x - px) * 4.5).astype(int) % 2
        lev = 1.0 + ray * 0.9 - (x - px) / r * 0.8 + (d > 0.72) * 0.9 - (y > py - 1) * 1.6
        lay(cv, x * 0, [WATER[0]], np.roll(m, 1, 0) & (y <= py + 2))
        lay(cv, np.clip(np.floor(lev), 0, 3), [TEAL[0], LEAF[1], TEAL[1], TEAL[2]], m)


def picture(w: int, h: int, tiger: tuple[float, float, float], trunk: list[tuple[float, float, float]], twigs: list[list[tuple[float, float, float]]],
            pads: list[tuple[float, float, float]], birds: list[tuple[int, int, bool]], sun: tuple[int, int, int]) -> Cv:
    """소나무와 까치만 남은 옛 그림. 호랑이가 있던 자리는 새 종이처럼 희다"""
    cv = Cv(w, h)
    x, y = mesh(w, h)
    n = fbm(x, y, 17, 9, 8101, 3) - 0.5
    rim = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    lay(cv, clean(np.clip(np.floor(2.6 + n * 3.2 - np.clip(1 - rim / 7, 0, 1) * 1.6), 0, 4), 2), OLD)
    # 붉은 해
    d = np.hypot(x - sun[0], y - sun[1])
    lit = np.hypot(x - sun[0] - 2.2, y - sun[1] - 2.2)
    lay(cv, np.where(d > sun[2] - 1.2, 0, np.where(lit > sun[2] - 0.6, 2, 1)), [RED[1], RED[2], RED[3]], d < sun[2])
    # 청록으로 칠한 먼 산. 봉우리마다 금빛 테를 두른다
    for k, (f, amp, base) in enumerate(((0.052, 0.34, 0.80), (0.083, 0.22, 0.90))):
        line = h * base - np.abs(np.sin(x * f + 1.1 + k * 1.9)) * h * amp
        t = (y - line) / h
        c = [TEAL[2], TEAL[1], TEAL[0]] if k else [TEAL[3], TEAL[2], PAPER[1]]
        lay(cv, np.clip(np.floor(t * 9 + (fbm(x, y, 6, 4, 8110 + k, 2) - 0.5) * 1.4), 0, 2), c, y >= line)
        lay(cv, x * 0, [BRASS[1] if k else TEAL[1]], np.abs(y - line) < 0.6)
    # 바닥의 바위
    floor_ = h * 0.88 + np.sin(x * 0.11) * 1.8 + (fbm(x, y * 0, 7, 5, 8120, 1) - 0.5) * 4
    lay(cv, np.clip(np.floor((y - floor_) / 3 + (fbm(x, y, 8, 2.4, 8121, 2) - 0.5) * 2.6), 0, 3), [TEAL[2], TEAL[1], WATER[1], TEAL[0]], y >= floor_)
    # 소나무
    one = Cv(w, h)
    for t in twigs:
        tube(one, smooth(t, 6), [LACQ[0], LACQ[1], LACQ[2], LACQ[3]], 8130)
    tube(one, smooth(trunk, 6), [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]], 8131)
    over(cv, one, LACQ[0])
    needles(cv, pads)
    # 호랑이의 빈자리. 빛이 왼쪽 위에서 오므로 그쪽 안턱에 그늘이 져야 오려 낸 구멍으로 보인다
    m = tiger_mask(w, h, *tiger)
    s = tiger[2]
    lay(cv, x * 0, [WHITE], m)
    deep = lambda k: np.roll(np.roll(m, k, 0), k, 1) & np.roll(m, k, 0) & np.roll(m, k, 1)
    inner = m & deep(2)
    lay(cv, x * 0, [IVORY[2]], m & ~inner)
    lay(cv, x * 0, [IVORY[1]], m & ~deep(1))
    ring = np.zeros(m.shape, bool)
    ring[1:, :] |= m[:-1, :]
    ring[:-1, :] |= m[1:, :]
    ring[:, 1:] |= m[:, :-1]
    ring[:, :-1] |= m[:, 1:]
    lay(cv, x * 0, [DIRT[2]], ring & ~m)
    tiger_trace(cv, *tiger, inner)
    # 수염은 미처 따라가지 못하고 그림에 남았다
    for q in (-1, 1):
        for b, e in ((31, 28), (34, 34), (37, 41)):
            p = (round(tiger[0] + (27 + q * 24) * s), round(tiger[1] + b * s))
            cv.line([p, (round(tiger[0] + (27 + q * 34) * s), round(tiger[1] + e * s))], INK)
    for bx, by, flip in birds:
        rows = MAGPIE
        if flip:
            wide = max(map(len, rows))
            rows = [r.ljust(wide, ".")[::-1] for r in rows]
        b = Cv(18, 14)
        b.grid(1, 1, rows, KEY)
        paste_in(cv, b.outline(IVORY[2]), bx - 1, by - 1)
    return cv


# ---------------------------------------------------------------- 타일

def floor(var: int, plain: bool = False) -> Cv:
    """해묵은 붉은 양탄자. 밝기가 같은 두 붉은빛이 닳은 자리마다 갈려 넓게 깔아도 번쩍이지 않는다"""
    cv = Cv(T, T)
    # 결이 가로로 눕게 옆으로만 번지게 한다
    n = tile_noise(6, 8205, var)
    n = sum(np.roll(n, k, 1) for k in (-4, -2, 0, 2, 4)) / 5
    lay(cv, clean((n > 0.5).astype(float), 2), [LACQ[2], RED[1]])
    flower = not plain and var == 1
    r = rng(8210, var)
    for i, (x, y) in enumerate(spots(8200 + var, 9, 1, T - 1, 5)):
        ln = int(r.integers(2, 5))
        if not (flower and 3 < x < 18 and 6 < y < 16):
            cv.rect(x, y, min(ln, T - x), 1, (LACQ[1], LACQ[3], LACQ[1])[i % 3])
    if flower:
        # 해묵어 흐려진 연꽃 한 송이. 여섯 장 가운데 한 장에만 둔다
        cv.grid(7, 8, ["....f....", "...f.f...", "ff.f.f.ff", "f.ff.ff.f", ".f..f..f.", "..fffff.."], {"f": LACQ[3]})
    return cv


def extra(var: int) -> Cv:
    cv = floor(var * 2, plain=True)
    if var == 0:
        # 바닥까지 녹은 초 도막과 굳은 촛농
        x, y = mesh(T, T)
        d = np.hypot((x - 11.5) / 9, (y - 14.5) / 5) + (fbm(x, y, 4, 3, 8220, 1) - 0.5) * 0.5
        lay(cv, x * 0, [LACQ[0]], np.hypot((x - 12) / 9, (y - 15.5) / 5) + (fbm(x, y, 4, 3, 8220, 1) - 0.5) * 0.5 < 1)
        lay(cv, np.where(d > 0.8, 0, np.where(y > 15, 1, 2)), [IVORY[1], IVORY[2], IVORY[3]], d < 1)
        cv.rect(2, 8, 2, 1, IVORY[2]).rect(19, 19, 3, 1, IVORY[2]).px(20, 9, IVORY[3])
        cv.rect(8, 7, 7, 8, INK).rect(9, 8, 5, 7, IVORY[3]).rect(12, 9, 2, 6, IVORY[2]).rect(9, 8, 5, 1, WHITE).rect(11, 5, 1, 3, INK).px(11, 5, FIRE[2]).px(9, 11, WHITE)
        return cv
    # 떨어진 부적 두 장
    cv.rect(5, 13, 13, 2, LACQ[0])
    one = Cv(T, T)
    one.poly([(3, 11), (15, 6), (18, 11), (6, 16)], BRASS[3]).line([(6, 16), (18, 11)], BRASS[1]).line([(15, 6), (18, 11)], BRASS[2])
    one.line([(6, 12), (14, 9)], RED[2]).line([(7, 14), (15, 11)], RED[2]).line([(9, 10), (11, 13)], RED[2])
    cv.paste(one.outline(LACQ[0]), 0, 0)
    talisman(cv, 14, 13, 5, 8, line=LACQ[0])
    return cv


def wall_top(var: int) -> Cv:
    """위에서 본 닫집 지붕. 짙은 옥빛에 구름무늬 단청이 어렴풋하다. 지도의 절반을 덮으므로 바탕과 가까운 어두운 색만 쓴다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, WATER[0])
    # 큰 구름이나 활처럼 휜 획은 되풀이가 눈에 띈다. 끄트머리만 잘게 흩고 밝은 것은 셋에 하나만 둔다
    curls = [["cc.", "..c"], [".cc", "c.."], ["ccc"], ["cc"], ["c.", ".c"]]
    r = rng(8230, var)
    for i, (px, py) in enumerate(spots(8241 + var * 5, 15, 0, T - 1, 4.6)):
        rows = curls[int(r.integers(len(curls)))]
        cv.grid(min(px, T - 3), py, rows, {"c": (LEAF[0], NIGHT[1], TEAL[0])[i % 3]})
    return cv


# 벽에 건 그림 셋. 안쪽 18x13
SCENES = [
    [   # 소나무와 까치만 남고 가운데가 하얗게 빈 그림
        "UTUTUTUTUTUUkkkAAA",
        "TUwwTUwwTTfkwwkkAA",
        "UfwwwwwwfffffzffkA",
        "AfwwwwwwAAAAAAAwwA",
        "AkkwwwwkkAAAAAAAww",
        "AAwwwwwwAAAAAAAAww",
        "AFFwwwwwwAAAAAAAww",
        "FFAAwwwwwwwwAAAwwA",
        "FFAAwwwwwwwwwAAwwA",
        "FFAAwwwwwwwwwwwwAA",
        "FFAAwwAwwAwwwwwAAA",
        "TTTTwwTwwTwwwwwTTT",
        "UTUTUTTUTUTUTUTUUT",
    ],
    [   # 해와 달이 뜬 다섯 봉우리
        "BBBBBBBBBBBBBBBBBB",
        "BoroBBBBBBBBBwwwBB",
        "BrrrBBBByBBBBwiwBB",
        "BorRBBByTyBBBwwwBB",
        "BBBBBByuTTyBBBBBBB",
        "BBByBBytTTyBByBBBB",
        "BByTyyuuTTTyyTyBBB",
        "ByuTTytuTTUytTTyBy",
        "yutTTTtuTTUuuTTUyT",
        "uutTTUuuTTUutTTUuT",
        "wccwwccwwccwwccwwc",
        "ccbbccbbccbbccbbcc",
        "bbBBbbBBbbBBbbBBbb",
    ],
    [   # 모란과 나비
        "mmmmmmmmmmmmmmmmmm",
        "mmmmmxxmmmmmmzYmmm",
        "mmmmxeexmmmmmYzYmm",
        "mmmxeEeexmmmmmYmmm",
        "mmmeeeEeemmxxmmmmm",
        "mmmmeeeemmxeexmmmm",
        "mmTmmTTmmxeEeemmmm",
        "mTtTmTmmmeeeeeTmmm",
        "mmTtTTmTTmTeemtTmm",
        "mmmmTTTtTmTmTtTmmm",
        "mmmmmmTTmmTTTmmmmm",
        "mccmmmmTmTTmmmccmm",
        "ccbccmmTTTmmccbbcc",
    ],
]


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸을 한 번에 그려 나눈다. 처마, 난간, 발치의 높이가 모든 변종에서 같아 아무 번호나 이어진다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    edge = np.clip(np.minimum(x, T - 1 - x) / 3, 0, 1)
    n = (fbm(x, y, 6, 5, 8310 + var, 2) - 0.5) * edge
    glow = np.clip(1.5 - np.hypot((x - 11.5) / 9, (y - 27) / 8), 0, 1.5) if var == 1 else 0
    lay(cv, clean(np.clip(np.floor(1.55 + n * 1.6 + glow), 0, 3)), [TEAL[0], TEAL[1], TEAL[2], BRASS[2]])
    # 처마. 서까래 마구리와 단청 띠
    cv.rect(0, 0, T, 2, INK)
    rafters(cv, 0, T, 1, 6, 2.6)
    cv.rect(0, 5, T, 1, INK).rect(0, 6, T, 1, RED[2]).rect(0, 7, T, 1, BRASS[2]).rect(0, 8, T, 1, WATER[0])
    # 비단으로 꾸민 그림
    cv.rect(1, 8, 22, 16, INK).rect(2, 8, 20, 15, RED[2] if var == 1 else BLUE[2] if var == 2 else BRASS[2])
    cv.grid(3, 9, SCENES[var], KEY)
    cv.rect(1, 22, 22, 1, LACQ[4]).rect(1, 23, 22, 1, LACQ[1]).px(1, 22, BRASS[3]).px(22, 22, BRASS[3])
    # 아래 칸
    b = T
    if var == 1:
        for i, (cx, ln) in enumerate(((4, 4), (9, 6), (14, 5), (19, 3))):
            cv.rect(cx - 2, b + 8 - ln, 4, ln + 1, WATER[0])
            candle(cv, cx, b + 8, 2, ln, "small", i, REDWAX if i == 2 else WAX, i)
    elif var == 0:
        # 못에 걸어 둔 다섯 빛깔 천
        cv.rect(4, b + 1, 16, 1, LACQ[1])
        for i, c in enumerate(FIVE):
            cv.rect(5 + i * 3, b + 1, 2, 5 + i % 2, c).px(5 + i * 3, b + 6 + i % 2, c)
    else:
        talisman(cv, 5, b, 4, 7, line=WATER[0])
        talisman(cv, 15, b, 4, 7, line=WATER[0])
    # 난간턱
    for j, c in enumerate((INK, BRASS[3], RED[2], RED[1], INK)):
        cv.rect(0, b + 8 + j, T, 1, c)
    # 연꽃을 그린 널
    cv.rect(0, b + 13, T, 8, TEAL[1]).rect(0, b + 13, T, 1, TEAL[3]).rect(0, b + 20, T, 1, TEAL[0])
    for i in (0, 12):
        cv.rect(i, b + 13, 1, 8, INK).rect(i + 1, b + 13, 1, 8, TEAL[2])
        cv.grid(i + 3, b + 14, ["...x...", ".xexex.", "xeeyeex", ".eeeee.", "TuuuuuT"] if (i // 12 + var) % 2 else ["..ccc..", ".cbbbc.", "cbbybbc", ".bbbbb.", "TuuuuuT"], KEY)
    # 발치. 붉은 바닥과 갈리게 놋쇠 띠와 검은 선으로 끝낸다
    cv.rect(0, b + 21, T, 1, INK).rect(0, b + 22, T, 1, BRASS[1]).rect(0, b + 23, T, 1, INK)
    for i in range(0, T, 4):
        cv.rect(i, b + 22, 2, 1, BRASS[2])
    up, dn = Cv(T, T), Cv(T, T)
    up.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up, dn


def tiles() -> dict[str, Cv]:
    out = {f"{ID}_top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{ID}_face{i}"], out[f"{ID}_base{i}"] = wall_column(i)
    return out | {f"{ID}_floor{i}": floor(i) for i in range(6)} | {f"{ID}_extra{i}": extra(i) for i in range(2)}


# ---------------------------------------------------------------- 소품

def candles(k: int) -> Cv:
    """녹아 붙은 초들을 얹은 놋 촛대"""
    w, h = 40, 50
    cv = Cv(w, h)
    # 받침과 굽
    one = Cv(w, h)
    one.poly([(9, 48), (12, 44), (27, 44), (30, 48)], BRASS[1]).rect(12, 44, 15, 1, BRASS[3]).rect(9, 47, 22, 2, BRASS[0]).rect(10, 46, 12, 1, BRASS[2])
    one.rect(17, 38, 6, 6, BRASS[2]).rect(17, 38, 2, 6, BRASS[3]).rect(22, 38, 1, 6, BRASS[0])
    over(cv, one)
    # 뒷줄의 초
    for i, (cx, ln, cw, ramp) in enumerate(((9, 14, 5, REDWAX), (20, 20, 6, WAX), (31, 16, 5, REDWAX))):
        one = Cv(w, h)
        candle(one, cx, 34, cw, ln, "big" if i == 1 else "mid", k + i, ramp, i + 1)
        over(cv, one)
    # 앞줄
    for i, (cx, ln, cw, ramp) in enumerate(((5, 7, 4, WAX), (14, 9, 5, WAX), (26, 8, 5, WAX), (35, 6, 4, WAX))):
        one = Cv(w, h)
        candle(one, cx, 36, cw, ln, "mid", k + i + 1, ramp, i + 2)
        over(cv, one)
    # 놋 접시와 넘친 촛농
    one = Cv(w, h)
    x, y = mesh(w, h)
    m = (np.hypot((x - 19.5) / 18.5, (y - 34) / 6.5) < 1) & (y >= 34)
    lay(one, np.clip(np.floor(3.4 - (x - 19.5) / 13 - (y - 34) / 2.6), 0, 4), GOLD, m)
    one.rect(1, 33, 38, 2, BRASS[2]).rect(1, 33, 30, 1, BRASS[3])
    for cx, ln in ((6, 4), (11, 7), (17, 3), (24, 8), (28, 4), (34, 3)):
        one.rect(cx, 33, 3, ln, IVORY[3]).rect(cx + 2, 34, 1, ln - 1, IVORY[1]).px(cx + 1, 33 + ln, IVORY[2])
    over(cv, one)
    return ink(cv)


def incense() -> Cv:
    """옥빛 청자 향로. 뚜껑의 새끼 호랑이 입에서 연기가 오른다"""
    w, h = 34, 50
    cv = Cv(w, h)
    # 붉은 받침 상
    one = Cv(w, h)
    one.rect(3, 41, 28, 3, RED[2]).rect(3, 41, 28, 1, RED[3]).rect(3, 43, 28, 1, RED[1])
    for a in (4, 26):
        one.rect(a, 44, 4, 5, RED[1]).rect(a, 44, 1, 5, RED[2])
    one.rect(8, 44, 18, 2, RED[0])
    over(cv, one)
    # 세 발
    for a in (9, 16, 23):
        one = Cv(w, h)
        one.poly([(a - 2, 35), (a + 3, 35), (a + 2, 40), (a - 1, 40)], TEAL[2]).rect(a - 2, 35, 1, 4, TEAL[3]).rect(a + 2, 35, 1, 5, TEAL[1])
        over(cv, one)
    # 몸통과 두 귀
    for s in (-1, 1):
        one = Cv(w, h)
        a = 16 + s * 12
        one.rect(a - 1, 20, 4, 8, TEAL[2]).rect(a - 1, 20, 1, 8, TEAL[3]).rect(a + (0 if s > 0 else 1), 22, 2, 3, None)
        over(cv, one)
    ball(one := Cv(w, h), 16.5, 30, 12, 9, [TEAL[0], TEAL[1], TEAL[2], TEAL[2], TEAL[3]])
    one.rect(4, 24, 26, 3, TEAL[2]).rect(4, 24, 24, 1, TEAL[3]).rect(4, 26, 26, 1, TEAL[0])
    one.grid(12, 29, ["..ii.ii..", ".i..i..i.", "i.ii.ii.i", ".iiiiiii."], {"i": PAL["foxfire"][3]})
    over(cv, one)
    # 뚜껑과 새끼 호랑이 꼭지
    ball(one := Cv(w, h), 16.5, 24, 9, 7, [TEAL[1], TEAL[2], TEAL[3]], flat=0)
    for a in (11, 16, 21):
        one.rect(a, 20, 2, 2, TEAL[0])
    over(cv, one)
    one = Cv(w, h)
    one.grid(11, 7, ["tt.....tt..", "tUt...tUt..", ".uutttuuT..", "uuUtUtUutT.", "uuktttkutT.", "uttUUUtttT.", ".utqqqttT..", "..ttTtTT...", ".uttttttT..", ".uttTTttT.."], KEY)
    over(cv, one)
    ink(cv)
    # 뚜껑 구멍에서 오르는 연기. 외곽선을 두르면 철사로 보여 마지막에 얹고, 오를수록 옅고 가늘다
    left = ["..j....", ".jj....", ".j.....", ".ij....", "..ij...", "..iij..", "...iij.", "...iij.", "..iij..", ".iij...", ".iij...", ".iij...", "..iij..", "...ij..", "....i.."]
    cv.grid(3, 3, left, KEY)
    cv.grid(24, 6, [r[::-1] for r in left[:12]], KEY)
    return cv


CAKES = [(WHITE, IVORY[3], IVORY[2]), (ROSE[2], ROSE[1], ROSE[0]), (LEAF[4], LEAF[3], LEAF[2])]


def rice_cakes(cv: Cv, cx: int, foot: int, rows: int, wide: int = 3) -> None:
    """희고 푸르고 붉은 송편을 피라미드로 쌓는다. 왕의 광주리에 담긴 것과 같다"""
    for j in range(rows):
        n = wide - j
        for i in range(n):
            c = CAKES[(i + j * 2) % 3]
            one = Cv(cv.w, cv.h)
            px = cx - n * 3 + i * 6
            one.grid(px, foot - 3 - j * 4, [".aaaa.", "aabbbc", "abbbbc", ".bccc."], {"a": c[0], "b": c[1], "c": c[2]})
            over(cv, one)


def cakes() -> Cv:
    """김 오르는 떡시루와 송편 접시"""
    w, h = 52, 44
    cv = Cv(w, h)
    # 시루
    one = Cv(w, h)
    x, y = mesh(w, h)
    half = np.interp(y, [16, 38, 42], [15, 12, 10.5])
    m = (np.abs(x - 17) <= half) & (y >= 16) & (y <= 42)
    lay(one, np.clip(np.floor(3.6 - (x - 17 + half) / half * 1.7 + (fbm(x, y, 6, 4, 8410, 2) - 0.5)), 0, 4), [LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]], m)
    one.rect(1, 16, 33, 4, LACQ[2]).rect(1, 16, 30, 1, LACQ[4]).rect(1, 19, 33, 1, LACQ[0])
    for a in (8, 16, 24):
        one.line([(a - 3, 27), (a, 24), (a + 3, 27)], LACQ[4])
    one.rect(3, 31, 29, 1, LACQ[1])
    over(cv, one)
    # 켜켜이 앉힌 시루떡
    one = Cv(w, h)
    one.poly([(3, 9), (6, 5), (28, 5), (31, 9)], RED[1]).rect(3, 9, 29, 7, IVORY[3])
    lay(one, (fbm(x, y, 2.5, 2.0, 8411, 1) > 0.52) + 0.0, [RED[1], ROSE[0]], (y >= 5) & (y < 9) & alpha(one))
    one.rect(3, 9, 29, 1, WHITE).rect(3, 12, 29, 2, ROSE[0]).rect(3, 12, 20, 1, RED[1]).rect(26, 9, 6, 7, IVORY[1]).rect(26, 12, 6, 2, RED[0])
    for a in (10, 17, 24):
        one.rect(a, 9, 1, 7, IVORY[2])
    one.grid(14, 4, [".yy.", "yrry", ".yy."], KEY)
    over(cv, one)
    # 접시와 송편
    rice_cakes(cv, 39, 34, 3)
    one = Cv(w, h)
    one.rect(27, 35, 24, 2, BRASS[2]).rect(27, 35, 20, 1, BRASS[3]).rect(29, 37, 20, 1, BRASS[1]).rect(35, 38, 8, 3, BRASS[2]).rect(41, 38, 2, 3, BRASS[0]).rect(32, 41, 14, 2, BRASS[1]).rect(32, 41, 10, 1, BRASS[3])
    over(cv, one)
    return ink(cv)


MASKS = [
    [   # 웃는 양반탈
        "....FFFFFF....",
        "..OOOOOOOOFF..",
        ".OOOffffffFFF.",
        ".OkkkOffkkkFF.",
        "OOOOkkfkOffFFF",
        "OkkkOOfOkkkFFF",
        "OOkkkOfkkkffFF",
        "OOOOOOffffffFF",
        ".OOOOkOkfffFF.",
        ".OkOOOffffkFF.",
        ".OwkkkkkkkwFF.",
        "..OwwwwwwwFF..",
        "..OOkkkkkfF...",
        "...OOfffFF....",
        ".....kkk......",
        "......k.......",
    ],
    [   # 눈이 넷 달린 붉은 탈. 왕이 쓴 것과 짝이다
        "i............i",
        "ii..RRRRRR..ii",
        ".irrrrrrrRRRi.",
        ".rrrrrrrrRRRq.",
        ".ryykrrkyyRRq.",
        "rrykyrrykyRRRq",
        "rrrrrooRRRRRRq",
        "rryykookyyRRRq",
        "rrykyrrykyRRRq",
        "rrrroorRRRRRRq",
        ".rroorrRRRRRq.",
        ".rwkwkwkwkwRq.",
        ".rkwkwkwkwkRq.",
        "..rrrrRRRRRq..",
        "...rrrRRRRq...",
        ".....RRRq.....",
    ],
    [   # 연지 찍은 각시탈
        "...hhhhhhhh...",
        "..hhhHhhhhhh..",
        ".hhhhikihhhhh.",
        ".hhiiiiiijhhh.",
        ".hiiiirriijjh.",
        ".hiiiirriijjh.",
        ".iikkkiikkkjj.",
        ".iiiikiikijjj.",
        ".iiiiiiiiijjj.",
        ".irriiiijrrjj.",
        ".irriiljjrrjj.",
        "..iiiiiijjjj..",
        "..iiiirrjjjl..",
        "...iiirrjjl...",
        "....ijjjll....",
        "......jl......",
    ],
]


def masks() -> Cv:
    """탈 셋을 건 붉은 틀"""
    w, h = 56, 48
    cv = Cv(w, h)
    # 두 기둥과 발
    for a in (4, 48):
        one = Cv(w, h)
        one.rect(a, 6, 4, 38, LACQ[3]).rect(a, 6, 1, 38, LACQ[4]).rect(a + 3, 6, 1, 38, LACQ[1])
        one.rect(a - 3, 43, 10, 4, LACQ[2]).rect(a - 3, 43, 10, 1, LACQ[4])
        one.rect(a, 12, 4, 2, BRASS[2]).rect(a, 36, 4, 2, BRASS[2])
        over(cv, one)
    # 단청을 칠한 가로대
    one = Cv(w, h)
    one.rect(1, 4, 54, 5, TEAL[1]).rect(1, 4, 54, 1, TEAL[3]).rect(1, 8, 54, 1, TEAL[0])
    for a, s in ((1, 1), (54, -1)):
        for i, c in enumerate((RED[2], RED[2], IVORY[3], BLUE[2], BLUE[2], IVORY[3], BRASS[2], BRASS[2], IVORY[3])):
            one.rect(a + s * i, 4, 1, 5, c)
    over(cv, one)
    one = Cv(w, h)
    one.rect(7, 38, 42, 3, LACQ[2]).rect(7, 38, 42, 1, LACQ[4])
    over(cv, one)
    for i, (px, py) in enumerate(((5, 15), (21, 19), (37, 15))):
        cv.line([(px + 2, 8), (px + 6, py - 1)], IVORY[2]).line([(px + 11, 8), (px + 7, py - 1)], IVORY[2])
        one = Cv(w, h)
        one.grid(px, py, MASKS[i], KEY)
        over(cv, one)
    return ink(cv)


def bundle() -> Cv:
    """검은 끈으로 묶은 부적 뭉치"""
    w, h = 38, 32
    cv = Cv(w, h)
    # 옆으로 삐져나온 장
    one = Cv(w, h)
    one.poly([(3, 24), (9, 15), (14, 18), (9, 28)], BRASS[2]).line([(3, 24), (9, 15)], BRASS[3])
    one.line([(8, 19), (10, 23)], RED[2]).line([(7, 23), (9, 20)], RED[2])
    over(cv, one)
    # 두 뭉치. 옆면에 겹친 종이가 보인다
    for a, b, tall in ((13, 9, 19), (7, 17, 11)):
        one = Cv(w, h)
        bw = 21
        one.poly([(a, b), (a + 4, b - 5), (a + bw + 3, b - 5), (a + bw, b)], BRASS[3]).rect(a, b, bw, tall - 3, PAPER[2])
        one.poly([(a + bw, b), (a + bw + 3, b - 5), (a + bw + 3, b + tall - 8), (a + bw, b + tall - 4)], PAPER[0])
        for j in range(b, b + tall - 3):
            c = (PAPER[3], PAPER[1], PAPER[2], BRASS[2])[(j * 3 + a) % 4]
            one.rect(a, j, bw, 1, c).rect(a + (j * 7) % 13, j, 4, 1, PAPER[0])
        # 윗장의 붉은 무늬
        mid = a + bw // 2 + 2
        for q in (-1, 1):
            one.line([(mid, b - 4), (mid + q * 5, b - 4), (mid + q * 3, b - 2), (mid + q * 7, b - 1)], RED[2])
        # 끈
        one.rect(a + 9, b - 5, 3, tall + 2, HAIR[1]).rect(a + 9, b - 5, 1, tall + 2, HAIR[3])
        over(cv, one)
    one = Cv(w, h)
    one.grid(12, 9, ["hh...hh.", "HhH.HhHh", "h.HhH..h", "HhhhhhHh", "..hHh...", ".hh.hh..", ".h...h.."], KEY)
    over(cv, one)
    one = Cv(w, h)
    one.rect(29, 17, 1, 3, RED[1])
    talisman(one, 26, 19, 7, 11, red=True, line=None)
    over(cv, one)
    return ink(cv)


def screen() -> Cv:
    """반쯤 접힌 병풍. 앞 폭에는 연꽃, 등에는 남빛 비단"""
    w, h = 58, 54
    cv = Cv(w, h)
    # 폭마다 (왼쪽 x, 폭, 왼쪽 윗변, 오른쪽 윗변, 앞면인가)
    leaves = [(3, 13, 8, 3, True), (16, 6, 3, 8, False), (22, 13, 8, 3, True), (35, 6, 3, 8, False), (41, 14, 8, 3, True)]
    for k, (x0, pw, t0, t1, front) in enumerate(leaves):
        one = Cv(w, h)
        for i in range(pw):
            top = round(t0 + (t1 - t0) * i / (pw - 1))
            low = top + 44
            for j in range(top, low + 1):
                v = j - top
                if i in (0, pw - 1) or v < 2 or v > 41:
                    c = LACQ[3] if i == 0 or v == 0 else LACQ[1]
                elif not front:
                    c = (BLUE[1], BLUE[2])[(v // 3 + i) % 5 == 0]
                elif i in (1, pw - 2) or v in (2, 3, 33, 34) or v > 39:
                    c = BRASS[2] if v in (3, 33) else RED[2]
                elif v > 34:
                    c = TEAL[1] if (i + v) % 4 else TEAL[3]
                else:
                    c = PAPER[3] if i < pw - 4 else PAPER[2]
                one.px(x0 + i, j, c)
            if i % 7 == 3 and front:
                one.px(x0 + i, low - 1, BRASS[3])
        if front:
            art = [
                ["....x....", "...xex...", "..xeeex..", "..eeEee..", "....T....", "....T....", "..uuT....", ".uttTT...", "tttTTTT..", "....T.uu.", "....TuttT", "....T....", "....T....", ".cc.T.cc.", "ccbccbbcc"],
                ["......r..", ".....rrr.", "....rroor", ".....rrr.", "....T.T..", "...TT..T.", "..TtT.tT.", ".TttT.tT.", "..TT.TT..", "...TTT...", "yy..T....", "YzY.T....", ".Y..T....", ".cc.T.cc.", "ccbccbbcc"],
                [".cc......", "cbbc.....", "cbybc....", ".cbbc.x..", "..cc.xex.", "...T.eEe.", "...TT.T..", "..tT..T..", ".ttT.TT..", ".tT.TtT..", "...TTttT.", "....T.T..", "....T....", ".cc.T.cc.", "ccbccbbcc"],
            ][k // 2]
            for i in range(9):
                dy = round((t1 - t0) * (i + 2) / (pw - 1))
                for j, row in enumerate(art):
                    if row[i] != ".":
                        one.px(x0 + 2 + i, t0 + dy + 6 + j * 26 // 15, KEY[row[i]])
                        one.px(x0 + 2 + i, t0 + dy + 6 + (j * 26 + 12) // 15, KEY[row[i]])
        over(cv, one)
    return ink(cv)


SEAT = (160, 150)


def altar_leg(cv: Cv, x: int, y: int, h: int, flip: bool) -> None:
    """호랑이 발처럼 휜 상다리"""
    s = -1 if flip else 1
    pts = smooth([(x, y, 4), (x - s * 2, y + h * 0.35, 3.6), (x + s, y + h * 0.7, 2.8), (x - s * 2, y + h - 3, 3)], 8)
    one = Cv(cv.w, cv.h)
    tube(one, pts, PILLAR, 8501)
    over(cv, one)


def paws(cv: Cv, pts: list[tuple[int, int]], c: str) -> None:
    """먹물 묻은 발자국. 그림에서 걸어 나온 자취"""
    for x, y in pts:
        cv.grid(x - 3, y - 3, ["..p.p..", "p.p.p.p", "p.....p", "..ppp..", ".ppppp.", "..p.p.."], {"p": c})


def seat() -> Cv:
    """호랑이 모양으로 빈 큰 그림과 제단. 왕이 아래 절반을 가리므로 빈자리의 머리와 꼬리를 위쪽에 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    # 그림을 건 두 기둥
    for a in (10, 140):
        one = Cv(w, h)
        one.rect(a, 12, 10, 118, RED[2])
        x, y = mesh(w, h)
        lay(one, np.clip(np.floor(4.2 - (x - a) / 10 * 4.2), 0, 4), PILLAR, (x >= a) & (x < a + 10) & (y >= 12) & (y < 130))
        for b, c in ((24, BRASS[2]), (25, TEAL[1]), (26, TEAL[2]), (27, TEAL[1]), (28, IVORY[3]), (29, BLUE[2]), (30, BLUE[1]), (31, BRASS[2]), (32, BRASS[0])):
            one.rect(a, b, 10, 1, c)
        over(cv, one)
    # 비단으로 꾸민 그림
    one = Cv(w, h)
    one.rect(19, 17, 122, 92, BLUE[1]).rect(19, 17, 122, 1, BLUE[3])
    for j in range(20, 108, 6):
        for i in range(21, 140, 6):
            one.px(i + (j // 6 % 2) * 3, j, BRASS[1])
    one.rect(23, 20, 114, 86, BRASS[2]).rect(23, 20, 114, 1, BRASS[3]).rect(23, 105, 114, 1, BRASS[0])
    art = picture(110, 82, (14, 14, 0.80), [(4, 84, 6), (7, 62, 5), (3, 42, 4.5), (9, 24, 4), (25, 11, 3), (52, 7, 2.4), (84, 9, 1.8), (102, 14, 1.2)],
                  [[(9, 24, 3), (4, 14, 2)], [(62, 7, 2), (70, 3, 1.4)]],
                  [(8, 15, 11), (24, 9, 11), (42, 6, 11), (62, 5, 11), (80, 7, 9), (3, 46, 8), (105, 13, 6)], [(82, 0, False)], (70, 27, 8))
    one.paste(art, 25, 22)
    over(cv, one)
    # 단청을 올린 들보와 구름 장식
    one = Cv(w, h)
    girder(one, 3, 157, 7, 13, [15, 80, 144], 9)
    for p in (15, 80, 144):
        lotus(one, p, 13, 6)
    over(cv, one)
    for a, f in ((2, False), (145, True)):
        rows = ["..rrr........", ".rYYYr.......", "rY..rYr......", "rY.rrYr..rr..", "rYr.Yr.rrYYr.", ".rYYr.rYYrrYr", "..rrrrYrrrrrr"]
        one = Cv(w, h)
        one.grid(a, 1, [r[::-1] for r in rows] if f else rows, KEY)
        over(cv, one)
    # 양 끝에 늘어뜨린 다섯 빛깔 천
    for k in (0, 1):
        for i in range(3):
            a = (3 + i * 3) if k == 0 else (149 + i * 3)
            one = Cv(w, h)
            ln = 34 + (i * 7 + k * 5) % 11
            c = [(RED[2], RED[1]), (BRASS[3], BRASS[1]), (BLUE[3], BLUE[2]), (TEAL[3], TEAL[2]), (IVORY[3], IVORY[1]), (RED[2], RED[1])][i + k * 3]
            one.rect(a, 20, 2, ln, c[0]).rect(a + 1, 20, 1, ln, c[1])
            over(cv, one)
    # 제단. 뒷단과 앞단
    one = Cv(w, h)
    one.rect(8, 106, 144, 5, RED[2]).rect(8, 106, 144, 1, BRASS[3]).rect(8, 107, 144, 1, RED[3]).rect(8, 110, 144, 1, RED[0]).rect(10, 111, 140, 10, RED[1])
    over(cv, one)
    for a, f in ((10, False), (149, True)):
        altar_leg(cv, a, 126, 22, f)
    one = Cv(w, h)
    one.rect(3, 119, 154, 6, LACQ[3]).rect(3, 119, 154, 1, BRASS[3]).rect(3, 120, 154, 1, LACQ[4]).rect(3, 124, 154, 1, LACQ[1])
    one.rect(14, 125, 132, 18, RED[0])
    over(cv, one)
    # 앞에 드리운 수놓은 천
    one = Cv(w, h)
    x, y = mesh(w, h)
    dip = np.abs(np.sin((x - 20) / 20 * math.pi)) * 5
    m = (x >= 20) & (x < 140) & (y >= 120) & (y < 137 + dip)
    fold = 2.6 + np.sin((x - 20) / 20 * 2 * math.pi) * 1.1 - (y - 120) / 22
    lay(one, np.clip(np.floor(fold), 0, 3), [TEAL[0], TEAL[1], TEAL[2], TEAL[3]], m)
    lay(one, x * 0, [BRASS[2]], m & (y >= 135 + dip))
    lay(one, x * 0, [BRASS[3]], m & (y >= 120) & (y < 122))
    for a in range(30, 140, 20):
        lotus(one, a, 130, 5)
    over(cv, one)
    # 상 위의 것. 왕에게 가리지 않는 양 끝에 둔다
    for i, (cx, foot, cw, ln, ramp) in enumerate(((13, 105, 6, 22, WAX), (6, 118, 5, 16, REDWAX), (22, 105, 5, 14, REDWAX), (148, 105, 6, 24, WAX), (154, 118, 5, 15, WAX), (138, 105, 5, 15, REDWAX))):
        one = Cv(w, h)
        candle(one, cx, foot, cw, ln, "big" if cw == 6 else "mid", i, ramp, i)
        over(cv, one)
    for cx, wide in ((27, 4), (131, 4)):
        rice_cakes(cv, cx, 114, 3, wide)
        one = Cv(w, h)
        one.rect(cx - 14, 115, 28, 2, BRASS[2]).rect(cx - 14, 115, 24, 1, BRASS[3]).rect(cx - 5, 117, 10, 2, BRASS[1])
        over(cv, one)
    # 빈자리에서 제단으로 내려온 발자국
    paws(cv, [(62, 108), (72, 112), (84, 108), (94, 113)], INK)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {f"candles{k}": candles(k) for k in range(3)}
    out |= {"incense": incense(), "cakes": cakes(), "masks": masks(), "bundle": bundle(), "screen": screen(), "seat": seat()}
    return {f"{ID}_{n}": c for n, c in out.items()}


# ---------------------------------------------------------------- 전투 배경

# 뒤에서 앞으로 (윗면의 y, 앞면 높이, 초의 폭, 초의 키 범위, 간격, 불꽃)
STEPS = [(56, 9, 2, (4, 7), 8, "small"), (65, 10, 2, (5, 8), 9, "small"), (75, 12, 3, (6, 10), 11, "small"), (87, 20, 4, (7, 13), 14, "mid")]
INNER = 146  # 층계의 안쪽 끝
WALL = [LACQ[0], RED[0], LACQ[1], RED[1], LACQ[3], LACQ[4], FOX[2]]


def lights() -> list[tuple[int, int, int, int, int, int]]:
    """층계에 켠 초. (층, x, 발, 폭, 키, 번호). 왼쪽 절반만 정하고 뒤집어 쓴다"""
    r, out = rng(8601), []
    for s, (top, _, cw, (lo, hi), gap, _) in enumerate(STEPS):
        n = 0
        for x in range(27 + s * 3, INNER - 4, gap):
            out.append((s, x + int(r.integers(-1, 2)), top - 1, cw, int(r.integers(lo, hi + 1)), n))
            n += 1
    return out


def halo(half: list[tuple[int, int, int, int, int, int]]) -> np.ndarray:
    """초마다 번지는 빛의 세기. 좌우가 같다"""
    x, y = mesh(BW, BH)
    out = np.zeros(x.shape)
    for s, cx, foot, _, ln, _ in half:
        for a in (cx, BW - 1 - cx):
            d = np.hypot(x - a, (y - (foot - ln - 2)) * 1.1)
            out += np.exp(-((d / (9 + s * 2)) ** 2))
    return out


def back_wall(cv: Cv, lit: np.ndarray) -> None:
    x, y = mesh(BW, BH)
    n = fbm(x, y, 14, 9, 8610, 2) - 0.5
    lev = 0.5 + lit * 1.7 + n * 0.9 + np.clip((y - 20) / 60, 0, 1) * 1.2
    lay(cv, clean(np.clip(np.floor(lev), 0, 6), 2), WALL, y < 112)


def stairs(cv: Cv, half: list[tuple[int, int, int, int, int, int]], lit: np.ndarray) -> None:
    """초가 층층이 켜진 붉은 층계"""
    x, y = mesh(BW, BH)
    for s, (top, tall, cw, _, gap, size) in enumerate(STEPS):
        m = (x < INNER) & (y >= top) & (y < top + tall)
        # 앞면은 앞 층의 촛불을 받아 밝아진다
        lay(cv, clean(np.clip(np.floor(0.2 + lit * 1.0), 0, 2)), [RED[0], RED[1], LACQ[3]], m)
        cv.rect(0, top, INNER, 1, FIRE[3]).rect(0, top + 1, INNER, 1, BRASS[1]).rect(0, top + 2, INNER, 1, RED[0])
        cv.rect(0, top + tall - 1, INNER, 1, INK if s == 3 else LACQ[0])
        if s == 3:
            # 맨 앞 층의 단청 널
            for a in range(22, INNER - 12, 18):
                cv.rect(a, top + 5, 16, 11, TEAL[1]).rect(a, top + 5, 16, 1, TEAL[3]).rect(a, top + 15, 16, 1, TEAL[0]).rect(a + 15, top + 5, 1, 11, TEAL[0])
                lotus(cv, a + 7.5, top + 10, 5, leaf=(RED[1], RED[2], ROSE[2]) if (a // 18) % 2 else (BLUE[1], BLUE[2], BLUE[4]))
        elif s == 2:
            for a in range(22, INNER - 10, 12):
                cv.rect(a, top + 5, 9, 4, TEAL[1]).rect(a, top + 5, 9, 1, TEAL[2]).rect(a + 3, top + 6, 3, 2, BRASS[2])
        for q, cx, foot, w, ln, k in half:
            if q != s:
                continue
            one = Cv(BW, BH)
            candle(one, cx, foot, w, ln, size, k, REDWAX if k % 4 == 2 else WAX, k)
            cv.rect(cx - w // 2 - 1, foot, w + 2, 2, BRASS[1])
            over(cv, one, LACQ[0])


def post(cv: Cv, x0: int, w: int, y0: int, y1: int, lit: float, cap: int) -> None:
    """붉은 두리기둥. 머리에 단청, 발에 주춧돌"""
    x, y = mesh(BW, BH)
    one = Cv(BW, BH)
    u = (x - x0) / w
    lev = 3.9 + lit - np.abs(u - 0.38) * 6 + (fbm(x, y, 3, 30, 8620, 2) - 0.5) * 1.2
    lay(one, clean(np.clip(np.floor(lev), 0, 4)), [LACQ[0], RED[0], RED[1], RED[2], RED[3]], (u >= 0) & (u < 1) & (y >= y0) & (y < y1))
    bands = [BRASS[2], RED[2], IVORY[3], BLUE[3], BLUE[2], BLUE[1], IVORY[3], TEAL[3], TEAL[2], TEAL[1], TEAL[0], BRASS[3], BRASS[0]]
    for j, c in enumerate(bands[:cap]):
        # 감긴 띠는 가운데가 처진다
        for i in range(w):
            one.px(x0 + i, y0 + j + round(math.sin((i + 0.5) / w * math.pi) * 2), c)
    one.rect(x0 - 3, y1 - 1, w + 6, 5, ROCK[3]).rect(x0 - 3, y1 - 1, w + 6, 1, ROCK[5]).rect(x0 - 3, y1 + 3, w + 6, 1, ROCK[1])
    over(cv, one)


def rope(cv: Cv, x0: int, w: int, y: int, papers: tuple[int, ...]) -> None:
    """기둥을 칭칭 감은 검은 동아줄과 거기 꽂힌 붉은 부적. 왕이 두른 것과 같다"""
    for k in range(3):
        for i in range(-1, w + 1):
            j = y + k * 6 + round((i / w) * 5)
            cv.rect(x0 + i, j, 1, 4, INK).rect(x0 + i, j + 1, 1, 2, HAIR[1] if i % 4 < 2 else HAIR[2])
            if i % 4 == 0:
                cv.px(x0 + i, j + 1, HAIR[3])
    for a in papers:
        talisman(cv, a, y + 6, 7, 13, red=True)


def tigerless(cv: Cv) -> None:
    """가운데 걸린 큰 그림. 비단 띠와 금 테를 두르고 족자 봉을 끼웠다"""
    x0, y0, w, h = 160, 24, 160, 67
    one = Cv(BW, BH)
    one.rect(x0 - 5, y0 - 4, w + 10, h + 8, BLUE[1])
    for i in range(x0 - 3, x0 + w + 4, 5):
        for b in (y0 - 3, y0 + h + 2):
            one.px(i, b, BRASS[2])
    for j in range(y0, y0 + h, 5):
        for a in (x0 - 4, x0 + w + 3):
            one.px(a, j, BRASS[2])
    one.rect(x0 - 2, y0 - 2, w + 4, h + 4, BRASS[2]).rect(x0 - 2, y0 - 2, w + 4, 1, FIRE[4]).rect(x0 - 2, y0 + h + 1, w + 4, 1, BRASS[0])
    art = picture(w, h, (36, 4, 0.76), [(12, 70, 7), (17, 52, 6), (11, 36, 5), (19, 20, 4.4), (36, 9, 3.4), (66, 5, 2.6), (106, 7, 2.2), (134, 12, 1.6), (150, 18, 1.2)],
                  [[(17, 50, 3), (28, 44, 2), (33, 45, 1.4)], [(19, 20, 3), (8, 12, 2)]],
                  [(8, 14, 13), (28, 9, 14), (54, 5, 14), (82, 5, 13), (6, 40, 10), (112, 6, 12), (148, 16, 9)], [(122, 1, False), (134, 43, False)], (92, 25, 8))
    one.paste(art, x0, y0)
    one.rect(x0 - 9, y0 + h + 4, w + 18, 3, LACQ[3]).rect(x0 - 9, y0 + h + 4, w + 18, 1, LACQ[4])
    for a in (x0 - 10, x0 + w + 6):
        one.rect(a, y0 + h + 3, 4, 5, BRASS[2]).rect(a, y0 + h + 3, 4, 1, BRASS[3])
    over(cv, one)


def ground(cv: Cv, lit: np.ndarray) -> None:
    """옻칠한 마루와 그 위의 붉은 양탄자. 가운데는 올의 결만 두고 촛불이 비친 앞쪽만 밝다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    m = y >= HORIZON
    n = fbm(u, v, 26, 3.2, 8701, 3) - 0.5
    fine = fbm(u, v, 5, 1.0, 8702, 2) - 0.5
    near = np.clip(1 - (y - 106) / 34, 0, 1)
    # 마루널. 앞뒤로 길게 놓여 가운데로 모인다
    board = np.floor(u / 22).astype(int)
    tone = rng(8703).random(400)[board % 400]
    lev = 1.7 + tone * 0.9 + n * 1.5 + near * 2.2 - np.clip((np.abs(x - 240) - 170) / 160, 0, 1) * 0.6
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), [LACQ[0], LACQ[1], DIRT[1], LACQ[3], LACQ[4], FOX[2]], m)
    # 이음선은 굵기를 화면의 픽셀로 재고 clean 뒤에 얹어야 비스듬한 줄이 점선으로 끊기지 않는다
    seam = np.abs(u - np.round(u / 22) * 22)
    thin = np.maximum(np.abs(np.gradient(u, axis=1)), np.abs(np.gradient(u, axis=0)))
    lay(cv, near * 2.4, [LACQ[0], LACQ[1], LACQ[2]], m & (seam < thin * 0.52))
    # 양탄자
    half = 104 + (y - 110) * 0.92
    e = half - np.abs(x - 240)
    inside = (y >= 112) & (e > 0)
    lay(cv, x * 0, [LACQ[0]], (y >= 111) & (e > -1.5))
    # 촛불이 비친 제단 앞은 밝고 가장자리로 갈수록 가라앉는다. 가운데의 두 붉은빛은 밝기가 같아 조용하다
    pool = np.exp(-(((x - 240) / 118) ** 2 + ((y - 110) / 26) ** 2))
    rim_ = np.clip(1 - e / (half * 0.42), 0, 1) * np.clip((y - 120) / 50, 0, 1)
    lev = 2.0 + n * 2.6 + fine * 0.9 + pool * 2.7 - rim_ * 0.75
    lay(cv, clean(np.clip(np.floor(lev), 0, 5), 2), [LACQ[1], LACQ[2], RED[1], RED[1], LACQ[3], LACQ[4]], inside)
    # 가운데의 큰 연꽃. 한 단계 밝은 실로 윤곽만 짜서 몹을 가리지 않는다
    pu, pv = (x - 240) / half * 1.4, (y - 180) / 52
    turn, far = np.arctan2(pv, pu), np.hypot(pu, pv)
    # 바깥 잎부터 안쪽 잎을 겹쳐 덮고, 덮인 뒤에 남은 경계만 실로 두른다
    own = np.zeros(x.shape, int)
    for row, (r0, r1, wide_, off) in enumerate(((0.36, 0.98, 0.21, 0.5), (0.14, 0.72, 0.18, 0.0))):
        for i in range(8):
            a = turn - (i + off) * math.pi / 4
            t = (far * np.cos(a) - r0) / (r1 - r0)
            # 배가 부르고 끝이 뾰족한 꽃잎
            fat = wide_ * np.sin(np.clip(t, 0, 1) ** 0.75 * math.pi) ** 0.62
            own[(np.cos(a) > 0) & (t > 0) & (t < 1) & (np.abs(far * np.sin(a)) < fat)] = 1 + row * 8 + i
    own[far < 0.24] = 30
    own[far < 0.12] = 31
    edge = inside & ((own != np.roll(own, 1, 0)) | (own != np.roll(own, 1, 1)))
    lay(cv, x * 0, [LACQ[1]], np.roll(edge, 1, 0) & inside)
    lay(cv, x * 0, [LACQ[3]], edge)
    k = 1 + (y - 112) / 128 * 1.5
    for a, b, c in ((0, 2, BRASS[2]), (2, 8, TEAL[1]), (8, 9.2, IVORY[3]), (9.2, 12, BLUE[2]), (12, 13.4, BRASS[2])):
        lay(cv, x * 0, [c], inside & (e >= a * k) & (e < b * k))
    # 옥색 띠의 꽃
    lay(cv, x * 0, [BRASS[3]], inside & (e >= 4 * k) & (e < 6 * k) & (np.abs((v * 1.0) % 5 - 2.5) < 0.55))
    top = (y >= 112) & (y < 116) & (e > 12)
    lay(cv, y - 112, [BRASS[2], TEAL[1], TEAL[1], BRASS[1]], top)


def altar(cv: Cv) -> None:
    """그림 아래의 제단. 발자국이 여기서 양탄자로 이어진다"""
    one = Cv(BW, BH)
    one.rect(164, 98, 152, 3, RED[2]).rect(164, 98, 152, 1, FIRE[3]).rect(168, 101, 144, 10, RED[1]).rect(168, 101, 144, 1, RED[0])
    for a in range(172, 308, 17):
        one.rect(a, 103, 14, 6, TEAL[1]).rect(a, 103, 14, 1, TEAL[3]).rect(a + 5, 104, 4, 3, BRASS[2]).px(a + 5, 104, BRASS[3])
    one.rect(160, 110, 160, 3, LACQ[2]).rect(160, 110, 160, 1, BRASS[2])
    over(cv, one)
    # 제물
    for cx in (180, 299):
        one = Cv(BW, BH)
        candle(one, cx - 10, 97, 3, 9, "small", cx, WAX, 1)
        candle(one, cx + 10, 97, 3, 7, "small", cx + 1, REDWAX, 2)
        over(cv, one, LACQ[0])
        rice_cakes(cv, cx, 96, 2, 3)
        cv.rect(cx - 9, 97, 18, 1, BRASS[3])
    # 제단 앞면은 흰 천을 드리워 먹 발자국이 또렷하다
    one = Cv(BW, BH)
    one.poly([(222, 98), (257, 98), (259, 112), (220, 112)], IVORY[2]).poly([(222, 98), (250, 98), (250, 112), (220, 112)], IVORY[3]).rect(222, 98, 36, 1, WHITE).rect(220, 111, 40, 2, RED[2])
    over(cv, one)
    paws(cv, [(231, 102), (246, 107)], INK)
    paws(cv, [(231, 121), (249, 127), (233, 134)], LACQ[0])


def streamers(cv: Cv) -> None:
    """들보에서 늘어뜨린 다섯 빛깔 천"""
    names = [(RED[3], RED[2], RED[1]), (IVORY[3], IVORY[2], IVORY[1]), (BLUE[3], BLUE[2], BLUE[1]), (BRASS[3], BRASS[2], BRASS[1]), (TEAL[3], TEAL[2], TEAL[1])]
    for i in range(10):
        a = 30 + i * 11
        ln = (16, 21, 26, 21, 16)[i % 5]
        c = names[i % 5]
        one = Cv(BW, BH)
        for q in range(7):
            low = 22 + ln - abs(q - 3)
            one.rect(a + q, 20, 1, low - 20, c[0] if q < 2 else c[1] if q < 5 else c[2])
        one.rect(a, 28, 7, 1, c[2]).rect(a + 2, 32, 3, 3, BRASS[3]).px(a + 3, 33, c[2])
        over(cv, one)


def bg() -> Cv:
    cv = Cv(BW, BH)
    half = lights()
    lit = halo(half)
    cv.rect(0, 0, BW, BH, INK)
    back_wall(cv, lit)
    ground(cv, lit)
    stairs(cv, half, lit)
    streamers(cv)
    # 왼쪽 절반을 뒤집어 오른쪽을 채운다
    left = cv.im.crop((0, 0, BW // 2, 112)).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    cv.im.paste(left, (BW // 2, 0))
    tigerless(cv)
    altar(cv)
    post(cv, 142, 13, 18, 110, 0.5, 13)
    post(cv, 325, 13, 18, 110, 0.5, 13)
    # 천장의 들보
    x, y = mesh(BW, BH)
    cv.rect(0, 0, BW, 6, WATER[0])
    rafters(cv, 0, BW, 2, 10, 4)
    girder(cv, 0, BW, 9, 15, [0, 148, 240, 331, 479], 13)
    for p in (0, 148, 240, 331, 479):
        lotus(cv, p, 16, 8)
    cv.rect(0, 24, BW, 1, INK)
    post(cv, -9, 28, 24, 148, 0.2, 13)
    post(cv, BW - 19, 28, 24, 148, -0.4, 13)
    rope(cv, 0, 19, 62, (6,))
    rope(cv, BW - 19, 19, 62, (BW - 13,))
    lay(cv, x * 0, [WATER[0]], y < 2)

    def near(one: Cv, px: int, py: int) -> None:
        cv.oval(px + 1, py + one.h - 5, one.w - 2, 7, LACQ[0])
        paste_in(cv, one, px, py)
    ps = props()
    near(ps[f"{ID}_screen"], 418, 98)
    near(ps[f"{ID}_masks"], 6, 106)
    near(ps[f"{ID}_incense"], 4, 146)
    near(ps[f"{ID}_candles1"], 438, 142)
    near(ps[f"{ID}_cakes"], 3, 194)
    near(ps[f"{ID}_bundle"], 440, 204)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["####################", "####################", "####............####", "###..............###", "###..............###", "#.................##",
        "#......####.......##", "#......####.......##", "#.................##", "##...............###", "###......##.....####", "####################", "####################"]
MOBS = f"mobs_{ID}.png"
KING = ("boss_cursetiger.png", 160, 144, 84, 142)


def mob(k: int) -> Image.Image:
    return cell(MOBS, 0, k % 6, 48, 48)


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(7900)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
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
    put = [(ps[f"{ID}_{n}"].im, i, j) for n, i, j in (
        ("seat", 14, 6), ("screen", 4, 3), ("incense", 7.6, 3), ("candles0", 2, 6), ("candles1", 17, 9), ("cakes", 5, 5), ("masks", 3, 9), ("bundle", 15, 9),
        ("candles2", 12, 10), ("incense", 6, 9), ("bundle", 2, 8), ("screen", 14, 10))]
    put += [(chest(False).im, 9, 8)]
    put += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((9, 4), (9, 5), (4, 7), (9, 9)))]
    put += [(mob(k), i, j) for k, (i, j) in enumerate(((5, 7), (7, 5), (7, 9), (10, 10), (11, 8), (16, 10)))]
    king = cell(KING[0], 0, 0, KING[1], KING[2])
    put.append((king, 14, 7))
    for im, i, j in sorted(put, key=lambda q: q[2]):
        px, py = round(i * T) + 12, j * T + 21
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        elif im is king:
            shade_oval(cv, px, py, 56, 12)
            py += 2
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(back: Cv, king: int) -> Cv:
    """king이 0보다 작으면 몹 다섯, 아니면 그 줄의 왕"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), px, py, 32, 61) for k, (px, py) in enumerate(((190, 150), (198, 212), (128, 134), (136, 194)))]
    if king < 0:
        who += [(mob(k), px, py, 24, 45) for k, (px, py) in zip((0, 1, 4, 5, 3), ((280, 150), (272, 212), (336, 136), (332, 178), (376, 220)))]
    else:
        who.append((cell(KING[0], 0, king, KING[1], KING[2]), 318, 196, KING[3], KING[4]))
    for im, px, py, ox, oy in sorted(who, key=lambda q: q[2]):
        shade_oval(cv, px, py, 70 if ox > 40 else 26, 14 if ox > 40 else 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥과 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(20 * T, 8 * T), rng(7950)
    for j in range(8):
        for i in range(20):
            cv.paste(ts[f"{ID}_top{r.integers(2)}" if i >= 10 else f"{ID}_floor{r.integers(6)}"], i * T, j * T)
    return cv


def wide(back: Cv) -> Cv:
    """넓은 화면처럼 좌우로 뒤집어 이어 붙인 모습"""
    cv = Cv(BW + 240, BH)
    f = back.flip()
    paste_in(cv, f, 120 - BW, 0)
    paste_in(cv, f, 120 + BW, 0)
    return cv.paste(back, 120, 0)


def gather(out: Path, names: list[str]) -> None:
    """미리보기를 두 줄로 모아 한 장(all.png)에 담는다"""
    ims = [Image.open(out / f"{n}.png") for n in names]
    cols = [ims[0::2], ims[1::2]]
    big = Image.new("RGB", (sum(max(i.width for i in c) + 12 for c in cols), max(sum(i.height + 12 for i in c) for c in cols)), rgba(NIGHT[1])[:3])
    x = 0
    for c in cols:
        y = 0
        for im in c:
            big.paste(im, (x, y))
            y += im.height + 12
        x += max(i.width for i in c) + 12
    big.save(out / "all.png")


SIZES = {"candles0": (40, 50), "candles1": (40, 50), "candles2": (40, 50), "incense": (34, 50), "cakes": (52, 44), "masks": (56, 48), "bundle": (38, 32),
         "screen": (58, 54), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 5, bg="#ffffff")
        preview(pim, out / "props.png", 6, bg=ROCK[2])
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, -1).im, out / "battle.png", 3)
        preview(battle(back, 0).im, out / "battle_king.png", 3)
        preview(battle(back, 1).im, out / "battle_king2.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(plain_field(ts).im, out / "field.png", 3)
        preview(wide(back).im, out / "wide.png", 2)
        gather(out, ["map", "battle", "bg", "battle_king", "props", "battle_king2", "tiles", "wide", "field"])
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
