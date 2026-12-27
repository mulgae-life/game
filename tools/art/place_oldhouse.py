"""빈집(대들보 두꺼비가 떠받치는 옛집)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_oldhouse.py [미리보기 폴더]
- 출력: public/assets/의 tiles_oldhouse·props_oldhouse(png)와 bg_oldhouse.png, tools/art/sheets/의 json
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, rgba, save
from place_granary import belly, cut, hoop, lid, turned
from place_snakepit import ball, over, timber
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import (BH, BW, HORIZON, T, alpha, check, chest as coffer, clean, clipped, fbm, flat_top, gate, glow_at, ground_uv, ink, lay, mesh,
                   paste_in, rng, spots)

ID = "oldhouse"
HAIR, ROCK, DIRT, PAPER, IVORY, SKIN = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["paper"], PAL["ivory"], PAL["skin"]
STEEL, BRASS, RED, NIGHT, FIRE, BLUE = PAL["steel"], PAL["brass"], PAL["red"], PAL["night"], PAL["fire"], PAL["blue"]
LACQ, FOX, TEAL, ROSE, FOXF, LEAF, GRASS = PAL["lacquer"], PAL["fox"], PAL["teal"], PAL["rose"], PAL["foxfire"], PAL["leaf"], PAL["grass"]
WHITE = PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
WOOD = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
# 비바람에 잿빛이 된 나무
GRAY = [HAIR[0], ROCK[1], HAIR[2], ROCK[3], ROCK[4], ROCK[5]]
MUD = [ROCK[2], ROCK[3], ROCK[4], PAPER[0], ROCK[5], PAPER[1]]
STONE = [STEEL[0], STEEL[1], STEEL[1], IVORY[0], STEEL[2], IVORY[1], STEEL[3]]
JAR = [HAIR[0], LACQ[0], LACQ[1], SKIN[0], SKIN[1], SKIN[2]]
IRON = [INK, HAIR[0], STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
THATCH = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2]]
# 별빛만 받는 이엉
DIMTHATCH = [HAIR[0], HAIR[0], ROCK[1], HAIR[2], ROCK[3], ROCK[4], ROCK[5]]
# 창호지로 새는 푸른 빛
SHINE = [BLUE[2], BLUE[3], BLUE[4], STEEL[4], WHITE]


# ---------------------------------------------------------------- 함께 쓰는 붓

def wattle(cv: Cv, m: np.ndarray, dark: str = HAIR[0]) -> None:
    """흙이 떨어진 자리에 드러난 대나무 외. 세로대와 가로대가 엇갈린다"""
    x, y = mesh(cv.w, cv.h)
    xi, yi = x.astype(int), y.astype(int)
    lay(cv, x * 0, [dark], m)
    lay(cv, (yi % 4 == 1) + 0.0, [DIRT[1], PAPER[0]], m & (yi % 4 >= 1) & (yi % 4 <= 2))
    lay(cv, (xi % 5 == 1) + 0.0, [DIRT[2], PAPER[1]], m & (xi % 5 >= 1) & (xi % 5 <= 2) & (((xi // 5 + yi // 4) % 2 == 0) | (yi % 4 == 3) | (yi % 4 == 0)))
    top = m & ~np.roll(m, 1, 0)
    lay(cv, x * 0, [INK], top)


def web(cv: Cv, cx: float, cy: float, spokes: list[tuple[float, float]], rings: list[float], c: str, knot: str | None = None) -> None:
    """귀퉁이에 친 거미줄. 살 끝까지의 비율로 고리를 잇는다"""
    ends = [(cx + a, cy + b) for a, b in spokes]
    for a, b in ends:
        cv.line([(round(cx), round(cy)), (round(a), round(b))], c)
    for q in rings:
        pts = [(cx + a * q, cy + b * q) for a, b in spokes]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            # 줄은 가운데로 살짝 처진다
            mx, my = (x0 + x1) / 2 * 0.93 + cx * 0.07, (y0 + y1) / 2 * 0.93 + cy * 0.07
            cv.line([(round(x0), round(y0)), (round(mx), round(my)), (round(x1), round(y1))], c)
            if knot:
                cv.px(round(x0), round(y0), knot)


def door(w: int, h: int, seed: int, lit: np.ndarray | float, torn: list[tuple[float, float, float, float]] = (), frame: list[str] = WOOD) -> Cv:
    """띠살문 한 짝. 종이에 푸른 빛이 비치고 torn(가운데 x, y, 반폭, 반높이)은 찢어져 빛이 그대로 샌다"""
    cv = Cv(w, h)
    x, y = mesh(w, h)
    foot = max(6, round(h * 0.17)) if h > 30 else 0
    paper = (x >= 3) & (x < w - 3) & (y >= 3) & (y < h - 3 - foot)
    n = fbm(x, y, 9, 8, seed, 2) - 0.5
    lay(cv, clean(np.clip(np.floor(1.6 + lit + n * 1.5), 0, 3)), SHINE[:4], paper)
    hole = np.zeros((h, w), bool)
    rough = (fbm(x, y, 3, 3, seed + 1, 2) - 0.5) * 1.1
    for cx, cy, rx, ry in torn:
        hole |= np.hypot((x - cx) / rx, (y - cy) / ry) + rough < 1
    hole &= paper
    lay(cv, x * 0, [WHITE], hole)
    lay(cv, x * 0, [FOXF[3]], hole & ~np.roll(hole, 1, 0))
    # 찢긴 가장자리에서 젖혀진 종이
    lay(cv, x * 0, [BLUE[2]], paper & ~hole & np.roll(hole, 1, 0))
    c = [frame[1], frame[2]]
    inner = h - 6 - foot
    gap = 5 if w > 26 else 4
    first = 3 + ((w - 6) % gap + gap) // 2 - 1
    xi, yi = x.astype(int), y.astype(int)
    ribs = paper & ((xi - first) % gap == 0)
    at = [q for b in ((2, 5, 8), (inner * 0.5 - 3, inner * 0.5, inner * 0.5 + 3), (inner - 9, inner - 6, inner - 3)) for q in b] if h > 40 else [inner * 0.30, inner * 0.62]
    bars = np.zeros((h, w), bool)
    for q in at:
        bars |= yi == 3 + round(q)
    keep = fbm(x, y, 4, 4, seed + 2, 1) > 0.42
    lay(cv, x * 0, [c[0]], (ribs | (bars & paper)) & (~hole | keep))
    # 틀. 왼쪽과 위가 밝다
    cv.rect(0, 0, w, 3, frame[3]).rect(0, h - 3 - foot, w, 3 + foot, frame[2]).rect(0, 0, 3, h, frame[3]).rect(w - 3, 0, 3, h, frame[2])
    cv.rect(0, 0, w, 1, frame[4]).rect(0, 0, 1, h, frame[4]).rect(w - 1, 0, 1, h, frame[1]).rect(2, 2, w - 4, 1, frame[0]).rect(2, 2, 1, inner + 1, frame[0]).rect(0, h - 1, w, 1, frame[0])
    if foot:
        cv.rect(0, h - 3 - foot, w, 1, frame[4]).rect(4, h - foot, w - 8, foot - 2, frame[1]).rect(5, h - foot + 1, w - 10, foot - 3, frame[3]).rect(5, h - foot + 1, w - 10, 1, frame[2])
    return cv


def beam(cv: Cv, pts: list[tuple[float, float, float]], ramp: list[str], seed: int, bias: float = 0.0, jag: tuple[float, float] = (0, 0), under: np.ndarray | None = None) -> np.ndarray:
    """가로로 놓인 휜 들보. (x, 가운데 y, 반두께) 점을 잇는다. jag는 양 끝이 부러져 들쭉날쭉한 길이, under는 더할 밝기"""
    x, y = mesh(cv.w, cv.h)
    px = [p[0] for p in pts]
    c, half = np.interp(x, px, [p[1] for p in pts]), np.interp(x, px, [p[2] for p in pts])
    s = (y - c) / half
    k = rng(seed).random(64)
    tooth = k[np.clip(np.round((s + 1) * half * 0.7).astype(int), 0, 63)]
    m = (np.abs(s) <= 1) & (x >= px[0] + tooth * jag[0]) & (x <= px[-1] - tooth * jag[1])
    n = fbm(x + 30, s * half + 60, 17, 1.5, seed + 1, 2) - 0.5
    crack = np.abs(fbm(x + 90, s * half + 20, 34, 3.2, seed + 2, 1) - 0.5) < 0.03
    lev = 2.9 + bias - s * 1.5 + n * 2.6 - crack * 1.4
    if under is not None:
        lev = lev + under
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1)), ramp, m)
    return m


# ---------------------------------------------------------------- 타일

# 마루널의 아래 끝. 너비가 저마다 달라 24px마다 되풀이되는 티가 덜 난다
ROWS = [(0, 8), (9, 15), (16, 23)]
BOARD, SEAM = ROCK[3], HAIR[2]


def floor(var: int, plain: bool = False) -> Cv:
    """삐걱대는 마룻장. 타일의 네 변은 모두 같은 널이고 다른 빛깔의 널은 안쪽에서 시작해 끝난다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, BOARD)
    r = rng(8010, var)
    # 다른 널 조각
    if not plain and var == 0:
        # 갈아 끼운 널 한 장. 면을 밝게 채우면 벽돌로 보여 결만 길게 넣는다
        a, b = ROWS[1]
        cv.rect(20, a, 1, b - a, SEAM).px(18, a + 1, SEAM).px(18, b - 2, SEAM).px(22, a + 1, SEAM)
        cv.rect(3, a + 1, 13, 1, HAIR[3]).rect(6, b - 2, 11, 1, HAIR[3])
    elif not plain and var != 2:
        # 널이 맞닿은 자리와 못
        a, b = ROWS[(0, 2, 0, 1, 2, 0)[var]]
        i = (0, 15, 0, 5, 7, 11)[var]
        cv.rect(i, a, 1, b - a, SEAM).px(i - 2, a + 2, SEAM).px(i + 2, a + 2, SEAM).px(i - 2, b - 3, SEAM)
    # 결. 널마다 짧은 줄 한둘
    for a, b in ROWS:
        for _ in range(2):
            j, i, ln = int(r.integers(a + 1, b - 1)), int(r.integers(1, 12)), int(r.integers(4, 10))
            here = cv.im.getpixel((i + 1, j))[:3]
            if here == rgba(SEAM)[:3]:
                continue
            cv.rect(i, j, ln, 1, HAIR[3] if here == rgba(ROCK[3])[:3] else ROCK[3])
    # 이음매. 군데군데 닳아 끊긴다
    for _, b in ROWS:
        cv.rect(0, b, T, 1, SEAM)
        i = int(r.integers(3, 14))
        cv.rect(i, b, int(r.integers(3, 7)), 1, BOARD)
    if var == 3 and not plain:
        cv.grid(9, 10, [".kk..", "kddk.", ".kkkk"], {"k": SEAM, "d": ROCK[1]})
    return cv


def extra(var: int) -> Cv:
    cv = floor(var + 6, plain=True)
    key = {"w": WHITE, "i": IVORY[3], "j": IVORY[2], "l": IVORY[1], "L": IVORY[0], "k": INK, "b": BLUE[3], "s": SEAM, "h": HAIR[1]}
    if var == 0:
        # 흰 고무신. 한 짝은 코가 들린 옆모습이고 한 짝은 뒤집혀 밑창의 홈이 보인다. 허리를 깊이 파면 1배에서 땅콩이나 물고기로 보인다
        cv.grid(1, 2, [
            "...........kk...",
            "..kkkkkkk.kwik..",
            ".kwhhhhhhkkwijk.",
            "kwihhhhhhiwiijk.",
            "kiiihhhiiiiijlk.",
            "kijjjjjjjjjjllk.",
            ".kLLLLLLLLLLkk..",
            "..kkkkkkkkkk....",
        ], key)
        cv.grid(7, 13, [
            ".......kkkkk....",
            "..kkkkkiiiiikk..",
            ".kiiiiiiiiiiiik.",
            "kiljljiiljljliik",
            "kjljljjjljljljjk",
            "kjljljjjljljljjk",
            ".kjjjjjjjjjjjlk.",
            "..kkkkkllllkk...",
            ".......kkkk.....",
        ], key)
        return cv
    # 꺼져 구멍 난 마루. 부러진 널 끝이 들쭉날쭉하고 한 조각이 걸쳐 있다
    cv.poly([(4, 8), (9, 6), (18, 7), (20, 10), (18, 13), (21, 16), (13, 18), (5, 17), (6, 13), (2, 11)], INK)
    cv.rect(3, 7, 6, 1, ROCK[4]).rect(5, 18, 9, 1, ROCK[4]).line([(20, 9), (18, 13), (21, 16)], ROCK[4]).line([(9, 5), (17, 6)], ROCK[4])
    cv.rect(8, 9, 9, 3, NIGHT[1]).rect(9, 14, 8, 2, NIGHT[1])
    cv.poly([(5, 15), (15, 9), (17, 11), (8, 18)], DIRT[2]).line([(5, 15), (15, 9)], DIRT[4]).line([(8, 18), (17, 11)], DIRT[0])
    cv.dots([(21, 6), (22, 8), (2, 14)], DIRT[1])
    return cv


def wall_top(var: int) -> Cv:
    """부러진 서까래와 거미줄. 틈으로 밤하늘의 남색이 비친다. 지도의 절반을 덮으므로 밝기를 거의 붙여 둔다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, HAIR[0])
    # 어지럽게 얹힌 산자와 짚. 타일 끝까지 고르게 흩어야 칸이 보이지 않는다
    r = rng(8100, var)
    for k, (i, j) in enumerate(spots(8101 + var, 26, 0, T - 1, 3.4)):
        dx, dy = int(r.integers(2, 6)), int(r.integers(-2, 3))
        cv.line([(i, j), (min(T - 1, i + dx), min(T - 1, max(0, j + dy)))], INK if k % 3 else ROCK[0])
    # 하늘이 비치는 틈과 서까래 도막 하나. 틈을 크게 내면 24px마다 푸른 점이 줄을 선다
    for i, j, ln in (((15, 5, 3), (4, 20, 2)), ((5, 14, 2), (18, 18, 3)))[var]:
        cv.rect(i, j, ln, 1, NIGHT[1])
    a, b = (((3, 15), (12, 10)), ((11, 5), (19, 10)))[var]
    cv.line([(a[0], a[1] + 2), (b[0], b[1] + 2)], INK).line([a, b], ROCK[0], 2)
    # 처진 거미줄 두 올. 점으로 찍으면 자갈로 보이고, 밝게 그으면 칸마다 줄을 선다
    if var == 0:
        cv.line([(11, 12), (13, 15), (16, 16), (20, 15)], ROCK[0]).line([(14, 12), (16, 13), (19, 12)], ROCK[0]).dots([(13, 15), (16, 13)], HAIR[1])
    return cv


RAIL, SILL = 21, 43


def frame_mark(cv: Cv, x: int, y: int, w: int, h: int, soot: str, pale: str) -> None:
    """액자를 떼어 간 자리. 안쪽만 하얗고 둘레에 그을음이 앉았다. 그을음이 못에 닿으면 끈 달린 꼬리표로 보인다"""
    cv.rect(x - 1, y - 1, w + 2, h + 2, soot).rect(x, y, w, h, pale)
    cv.dots([(x - 1, y - 1), (x + w, y - 1), (x - 1, y + h), (x + w, y + h)], MUD[3])
    cv.rect(x + w // 2, y - 4, 2, 1, INK).px(x + w // 2, y - 3, INK)


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸을 한 번에 그려 나눈다. 도리, 중방, 하방의 높이가 모든 변종에서 같아 아무 번호나 이어진다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    n = fbm(x, y, 5, 4, 8210 + var, 2) - 0.5
    edge = np.clip(np.minimum(x, T - 1 - x) / 3, 0, 1)
    lay(cv, clean(np.clip(np.floor(3.5 + n * 2.4 * edge), 2, 5)), MUD)
    if var < 2:
        # 창. 0은 닫힌 종이에 은은히 비치고 1은 찢어져 빛이 쏟아진다
        cv.rect(1, 4, 22, 18, INK)
        cv.paste(door(20, 17, 8220 + var, (0.1, 0.9)[var], [] if var == 0 else [(10.5, 8, 5.2, 4.4)]), 2, 5)
        if var == 1:
            cv.grid(5, 14, ["ww", "wb", ".b"], {"w": WHITE, "b": BLUE[4]})
    else:
        # 큰 액자와 작은 액자의 자국
        frame_mark(cv, 3, 10, 10, 9, ROCK[3], PAPER[2])
        frame_mark(cv, 16, 9, 5, 6, ROCK[3], PAPER[2])
    # 아래 칸
    if var == 0:
        m = (np.hypot((x - 12) / 8.5, (y - 34) / 6) + (fbm(x, y, 3, 3, 8230, 2) - 0.5) * 0.9 < 1) & (x > 1) & (x < 22) & (y < SILL)
        lay(cv, x * 0, [PAPER[2]], m & ~np.roll(m, -1, 0))
        wattle(cv, m)
        cv.line([(19, 27), (20, 30), (18, 32)], ROCK[2])
    elif var == 1:
        # 머름. 널 두 장을 틀에 끼웠다
        for a in (2, 12):
            cv.rect(a, 28, 10, 14, INK).rect(a, 28, 9, 13, WOOD[2]).rect(a, 28, 9, 1, WOOD[4]).rect(a, 28, 1, 13, WOOD[3]).rect(a + 2, 30, 6, 9, WOOD[1]).rect(a + 2, 31, 5, 8, WOOD[3]).rect(a + 3, 34, 3, 1, WOOD[2]).rect(a + 2, 37, 4, 1, WOOD[2])
    else:
        # 빗물이 흘러내린 얼룩과 틈에서 자란 풀
        cv.line([(5, 27), (6, 33), (4, 37)], ROCK[3], 2).line([(15, 27), (15, 31)], ROCK[3], 2)
        cv.line([(16, 34), (19, 36), (18, 40)], ROCK[2])
        cv.grid(8, 35, ["..l....", "l.m..l.", "ml.m.m.", ".mm.lm.", "..mlm..", "...m..."], {"l": GRASS[5], "m": GRASS[3]})
    # 처마 그늘과 도리
    for j, c in enumerate((INK, WOOD[4], WOOD[3], WOOD[2], INK)):
        cv.rect(0, j, T, 1, c)
    for j, c in enumerate((INK, WOOD[5], WOOD[4], WOOD[3], WOOD[2], WOOD[0])):
        cv.rect(0, RAIL + j, T, 1, c)
    for j, c in enumerate((WOOD[4], WOOD[3], WOOD[2], WOOD[1], INK)):
        cv.rect(0, SILL + j, T, 1, c)
    r = rng(8240, var)
    for base, rows in ((0, (2, 3)), (RAIL, (2, 3, 4)), (SILL, (1, 2))):
        for j in rows:
            a = int(r.integers(1, 14))
            cv.rect(a, base + j, int(r.integers(4, 9)), 1, WOOD[2] if base != RAIL or j > 2 else WOOD[3])
    if var == 1:
        # 새어 나온 빛이 중방의 윗면에 떨어진다
        cv.rect(6, RAIL + 1, 11, 1, STEEL[4]).rect(8, RAIL + 2, 7, 1, BLUE[4])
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

def onggi(cv: Cv, cx: float, top: float, bot: float, rx: float, seed: int, bias: float = 0.0) -> None:
    """뚜껑 덮인 장독 하나"""
    pts = belly(top, bot, rx, 0.70, 0.58, 0.40)
    one = Cv(cv.w, cv.h)
    m = turned(one, cx, pts, JAR, seed, bias, 0.5, gloss=1.0)
    ht = bot - top
    hoop(one, cx, pts, top + ht * 0.28, 1.4, JAR[1], m)
    hoop(one, cx, pts, top + ht * 0.28 + 1, 1.4, JAR[4], m, -0.9, -0.1)
    # 손가락으로 훑은 난초 무늬
    for s in (-1, 0, 1):
        a = cx - 1 + s * rx * 0.22
        one.line([(round(a), round(top + ht * 0.66)), (round(a + s * rx * 0.18), round(top + ht * 0.42))], JAR[4] if s < 1 else JAR[3])
    # 오른쪽 어깨에 창호지 빛이 어린다
    for i in range(3):
        px, py = round(cx + rx * (0.80 + i * 0.04)), round(top + ht * (0.30 + i * 0.07))
        if 0 <= px < cv.w and m[py, px]:
            one.px(px, py, BLUE[3])
    over(cv, one)
    lid(cv, cx, top - ht * 0.20, rx * 0.86, ht * 0.26, JAR, seed + 1, bias + 0.3)


def jars() -> Cv:
    w, h = 46, 38
    cv = Cv(w, h)
    onggi(cv, 24, 8, 34, 12, 8301, 0.0)
    onggi(cv, 11, 17, 36, 9.5, 8303, 0.25)
    onggi(cv, 36, 21, 36, 8.5, 8305, 0.1)
    # 뚜껑에 눌러 둔 돌
    one = Cv(w, h)
    ball(one, 11, 13, 4.5, 3, STONE[1:], 0.1)
    over(cv, one)
    return ink(cv)


def wardrobe() -> Cv:
    """자개가 떨어진 장롱. 한쪽 문이 열려 두고 간 소맷자락이 비죽 나왔다"""
    w, h = 44, 52
    cv = Cv(w, h)
    x, y = mesh(w, h)
    body = [INK, LACQ[0], LACQ[1], LACQ[2], LACQ[3]]
    # 몸통. 검은 옻칠에 가까운 붉은 밤색
    n = fbm(x, y, 2, 9, 8320, 2) - 0.5
    lay(cv, np.clip(np.floor(2.6 - (x - 5) / 34 * 0.9 + n * 0.9), 1, 3), body, (x >= 4) & (x < 40) & (y >= 7) & (y < 47))
    cv.rect(2, 3, 40, 4, body[3]).rect(2, 3, 40, 1, body[4]).rect(2, 6, 40, 1, body[1])
    cv.rect(4, 7, 36, 1, INK).rect(4, 7, 1, 40, body[4]).rect(39, 7, 1, 40, body[1])
    # 서랍 칸
    cv.rect(5, 34, 34, 1, INK).rect(5, 35, 34, 1, body[4])
    for a in (6, 23):
        cv.rect(a, 37, 15, 9, INK).rect(a + 1, 38, 13, 7, body[2]).rect(a + 1, 38, 13, 1, body[4]).rect(a + 5, 41, 5, 1, BRASS[2]).px(a + 5, 42, BRASS[1]).px(a + 9, 42, BRASS[1]).rect(a + 6, 43, 3, 1, BRASS[2])
    # 닫힌 왼쪽 문
    cv.rect(6, 9, 15, 24, INK).rect(7, 10, 13, 22, LACQ[0]).rect(7, 10, 13, 1, body[3]).rect(7, 10, 1, 22, body[3])
    # 자개 매화 가지와 새. 군데군데 떨어져 풀 자국만 남았다
    pearl = {"a": TEAL[1], "b": FOXF[1], "c": FOXF[2], "d": FOXF[3], "w": WHITE, "x": ROCK[2], "p": ROSE[2]}
    cv.grid(8, 11, [
        ".....cd....",
        "....cwwd.a.",
        "..x..dp..b.",
        ".xxx.....b.",
        "..x..a..bdc",
        ".....b..cwd",
        "..cd.b.b.c.",
        ".cwwdbb....",
        "..dp..b.xx.",
        "......b.xxx",
        "...a..bb.x.",
        "...bb..b...",
        "..x.bb.b.d.",
        "..xx..bbdwc",
        "......b..c.",
        ".cd...b....",
        "cwwbbbb....",
        ".pd...b....",
        "......b..x.",
    ], pearl)
    # 열린 오른쪽 문. 안은 캄캄하고 문짝이 바깥으로 비스듬하다
    cv.rect(22, 9, 16, 24, INK).rect(23, 10, 13, 22, HAIR[0]).rect(23, 20, 13, 1, LACQ[0])
    one = Cv(w, h)
    one.poly([(37, 9), (42, 12), (42, 37), (37, 32)], LACQ[1]).line([(37, 9), (42, 12)], body[4]).line([(37, 9), (37, 32)], body[3]).line([(41, 13), (41, 35)], LACQ[0])
    one.dots([(39, 15), (40, 17), (39, 19), (40, 25), (39, 27)], FOXF[2]).dots([(39, 16), (40, 26)], WHITE).px(39, 22, ROCK[2])
    over(cv, one)
    # 걸린 옷과 비죽 나온 소매
    one = Cv(w, h)
    one.rect(24, 11, 5, 9, ROSE[1]).rect(24, 11, 1, 9, ROSE[2]).rect(28, 11, 1, 9, ROSE[0])
    one.poly([(28, 22), (34, 21), (35, 30), (37, 39), (32, 41), (29, 31)], BLUE[4]).line([(28, 22), (29, 31), (32, 41)], STEEL[4]).line([(34, 22), (35, 30), (37, 39)], BLUE[2]).line([(32, 25), (33, 36)], BLUE[3])
    one.poly([(32, 38), (37, 36), (38, 39), (33, 42)], IVORY[3]).line([(33, 42), (38, 39)], IVORY[1])
    over(cv, one)
    # 놋 장식과 다리
    for a, b in ((19, 18), (19, 24)):
        cv.rect(a, b, 3, 4, BRASS[2]).rect(a, b, 3, 1, BRASS[3]).px(a + 2, b + 3, BRASS[0])
    for a in (4, 36):
        cv.rect(a, 7, 4, 3, BRASS[1]).rect(a, 7, 4, 1, BRASS[3]).rect(a, 44, 4, 3, BRASS[1]).rect(a, 44, 4, 1, BRASS[2])
    cv.rect(4, 47, 36, 2, body[2]).rect(4, 47, 36, 1, INK).rect(4, 48, 5, 3, body[3]).rect(35, 48, 5, 3, body[2]).rect(9, 49, 26, 2, None)
    # 위에 쌓인 먼지와 귀퉁이 거미줄
    cv.rect(4, 2, 14, 1, IVORY[1]).rect(24, 2, 11, 1, IVORY[1]).rect(4, 3, 10, 1, IVORY[0]).rect(26, 3, 8, 1, IVORY[0])
    return ink(cv)


def table() -> Cv:
    """먼지 앉은 밥상. 밥그릇도 수저도 두 벌이다"""
    w, h = 38, 26
    cv = Cv(w, h)
    # 호랑이 다리
    for a, s in ((6, -1), (31, 1)):
        one = Cv(w, h)
        one.line([(a, 14), (a - s * -1, 19), (a, 23)], WOOD[3], 3).line([(a - 1, 14), (a - 1 + s, 19), (a - 1, 23)], WOOD[4]).rect(a - 2, 23, 5, 2, WOOD[2])
        over(cv, one)
    one = Cv(w, h)
    one.poly([(9, 15), (28, 15), (25, 18), (12, 18)], WOOD[2]).line([(12, 18), (25, 18)], WOOD[4])
    over(cv, one)
    # 상판. 두 겹의 전과 먼지
    one = Cv(w, h)
    one.oval(1, 5, 36, 12, WOOD[2]).oval(1, 4, 36, 11, WOOD[4]).oval(3, 5, 32, 9, IVORY[0])
    x, y = mesh(w, h)
    lay(one, (fbm(x, y, 5, 2, 8340, 2) > 0.5) + 0.0, [ROCK[4], IVORY[1]], np.hypot((x - 18.5) / 16, (y - 9) / 4.5) < 1)
    # 손가락으로 그은 웃는 얼굴
    one.dots([(17, 7), (21, 7), (16, 9), (17, 10), (18, 10), (19, 10), (20, 10), (21, 10), (22, 9)], WOOD[2])
    over(cv, one)
    # 밥그릇 두 벌
    for a, b in ((6, 3), (24, 3)):
        one = Cv(w, h)
        one.rect(a, b + 2, 8, 2, IVORY[3]).rect(a + 1, b + 4, 6, 3, IVORY[2]).rect(a + 2, b + 7, 4, 1, IVORY[1]).rect(a + 6, b + 3, 1, 3, IVORY[0]).rect(a, b + 2, 3, 1, WHITE).rect(a + 1, b + 5, 5, 1, BLUE[3])
        one.rect(a + 1, b, 6, 2, IVORY[1]).rect(a + 1, b, 3, 1, IVORY[2]).rect(a + 3, b - 1, 2, 1, IVORY[2])
        over(cv, one)
    # 수저 두 벌
    for a in (8, 21):
        cv.rect(a, 13, 10, 1, WOOD[0]).rect(a, 11, 3, 2, BRASS[3]).px(a + 2, 12, BRASS[2]).rect(a + 3, 12, 7, 1, BRASS[2]).px(a + 9, 12, BRASS[3])
    return ink(cv)


def stove() -> Cv:
    """식은 부뚜막과 무쇠솥. 아궁이에는 재만 남고 거미줄이 쳐졌다"""
    w, h = 52, 38
    cv = Cv(w, h)
    x, y = mesh(w, h)
    clay = [LACQ[0], DIRT[1], SKIN[0], DIRT[2], DIRT[3], PAPER[0], PAPER[1]]
    n = fbm(x, y, 6, 5, 8360, 2) - 0.5
    front = (y >= 19) & (y < 37) & (x >= 2 - 0) & (x < 50)
    lay(cv, clean(np.clip(np.floor(3.5 - (x - 2) / 48 * 1.2 - (y - 19) / 18 * 1.0 + n * 1.8), 1, 4)), clay, front)
    cv.poly([(2, 19), (7, 12), (45, 12), (49, 19)], clay[5]).line([(7, 12), (45, 12)], clay[6]).line([(2, 19), (49, 19)], clay[6]).rect(2, 20, 48, 1, clay[2])
    # 아궁이
    d = np.hypot((x - 19) / 9.5, (y - 34) / 10)
    mouth = (d < 1) & (y < 37)
    lay(cv, x * 0, [ROCK[1]], (np.hypot((x - 19) / 12.5, (y - 34) / 13) < 1) & (y < 37) & ~mouth & (y > 20))
    lay(cv, x * 0, [ROCK[4]], (np.abs(np.hypot((x - 19) / 11.5, (y - 34) / 12) - 1) < 0.045) & (y < 37) & (x < 22))
    lay(cv, x * 0, [INK], mouth)
    lay(cv, np.clip(np.floor((36 - y) / 2 + n * 2), 0, 2), [IVORY[0], IVORY[1], IVORY[2]], mouth & (y > 33.5 + np.abs(x - 19) * 0.12))
    one = Cv(w, h)
    timber(one, (13, 35), (29, 31), 1.7, [INK, HAIR[0], HAIR[1], HAIR[2], IVORY[0]], 8361, 0.3)
    over(cv, one)
    web(cv, 12, 26, [(11, 0), (9, 5), (0, 8)], [0.62], STEEL[1])
    # 갈라진 흙과 떨어진 자리
    cv.line([(36, 20), (38, 24), (36, 28), (39, 32), (38, 36)], clay[0]).line([(38, 24), (42, 26)], clay[0])
    # 무쇠솥. 반쯤 부뚜막에 묻혔고 뚜껑이 비뚤다
    one = Cv(w, h)
    turned(one, 20, [(9, 11), (11, 13), (17, 13.5), (18, 12)], IRON, 8362, 0.2, 0.3)
    one.rect(6, 12, 29, 2, IRON[3]).rect(6, 12, 14, 1, IRON[5]).rect(4, 13, 3, 2, IRON[2]).rect(34, 13, 3, 2, IRON[2])
    over(cv, one)
    one = Cv(w, h)
    turned(one, 21, [(3, 2), (4, 6), (7, 11), (9, 13.5), (10, 13.5)], IRON, 8363, 0.4, 0.3)
    one.rect(19, 1, 5, 3, IRON[3]).rect(19, 1, 3, 1, IRON[5])
    over(cv, one)
    cv.dots([(12, 7), (13, 6), (15, 6), (14, 7)], IVORY[1])
    # 솥에 기대 둔 바가지. 속이 보여야 열매나 등으로 읽히지 않는다
    one = Cv(w, h)
    one.poly([(43, 9), (45, 4), (48, 5), (47, 11)], DIRT[2]).line([(43, 9), (45, 4)], DIRT[4])
    one.oval(37, 7, 12, 12, DIRT[2]).oval(37, 7, 11, 11, DIRT[4]).oval(39, 9, 8, 8, PAPER[2])
    one.line([(39, 12), (40, 10), (43, 9)], DIRT[2]).line([(40, 12), (41, 11), (43, 10)], PAPER[0]).rect(42, 14, 3, 1, PAPER[3])
    over(cv, one)
    return ink(cv)


def lamp(k: int) -> Cv:
    """등잔대에 얹은 흰 사기 호롱. 장마다 불꽃의 크기가 다르다"""
    w, h = 20, 36
    cv = Cv(w, h)
    # 받침과 기둥
    one = Cv(w, h)
    one.oval(2, 29, 16, 6, WOOD[2]).oval(2, 28, 16, 5, WOOD[4]).oval(4, 29, 12, 3, WOOD[3])
    over(cv, one)
    one = Cv(w, h)
    one.rect(8, 20, 4, 11, WOOD[3]).rect(8, 20, 1, 11, WOOD[5]).rect(11, 20, 1, 11, WOOD[1]).rect(7, 24, 6, 2, WOOD[4]).rect(12, 24, 1, 2, WOOD[2])
    over(cv, one)
    one = Cv(w, h)
    one.rect(3, 19, 14, 2, WOOD[4]).rect(3, 19, 14, 1, WOOD[5]).rect(4, 21, 12, 1, WOOD[2])
    over(cv, one)
    # 호롱. 불빛을 받은 위쪽은 노랗다
    one = Cv(w, h)
    turned(one, 9.5, [(11, 2), (13, 2.4), (14, 5), (16, 5.8), (18, 4.6)], [IVORY[0], IVORY[1], IVORY[2], IVORY[3], WHITE], 8380, 0.5, 0.2)
    one.rect(7, 13, 5, 1, FIRE[4]).rect(8, 16, 4, 1, BLUE[3]).rect(8, 10, 4, 1, BRASS[2])
    over(cv, one)
    rows = [["...r....", "...o....", "..ory...", "..oyo...", ".oywyo..", ".oywyo..", "..ywo...", "...w...."],
            ["....r...", "...oo...", "..oyor..", "..oywo..", ".oywwyo.", ".oywwyo.", ".oywwo..", "..owo...", "...w...."]][k]
    cv.grid(6, 10 - len(rows), rows, {"r": FIRE[1], "o": FIRE[2], "y": FIRE[3], "w": FIRE[4]})
    return ink(cv)


def fold(cv: Cv, x0: int, y0: int, w: int, h: int, c: tuple[str, str, str, str], seed: int) -> None:
    """두툼하게 갠 이불 한 채. 양 끝이 솜으로 볼록하고 접힌 마구리에 흰 안감이 말려 보인다. c는 밝은 색부터"""
    x, y = mesh(cv.w, cv.h)
    u, v = (x - x0) / (w - 1), (y - y0) / (h - 1)
    # 가운데는 위에 얹힌 무게로 살짝 눌린다
    dip = np.sin(np.clip(u, 0, 1) * math.pi) * 1.6
    top = y0 + dip * 0.8
    v = (y - top) / (h - 1 - dip * 0.8)
    q = np.abs(2 * u - 1)
    m = (u >= 0) & (u <= 1) & (np.abs(2 * v - 1) <= 1.04 * np.sqrt(np.clip(1 - q**5, 0, 1)))
    puff = np.sin(x / 3.3 + seed) * 0.45
    one = lay(Cv(cv.w, cv.h), np.clip(np.floor(4.1 - v * 3.4 - u * 0.7 + puff), 0, 3), [c[3], c[2], c[1], c[0]], m)
    # 겹친 자리의 골
    lay(one, x * 0, [c[3]], m & (np.abs(y - top - h * 0.5) < 0.5) & (u > 0.24))
    # 꽃무늬
    for i in range(x0 + 14, x0 + w - 5, 8):
        one.rect(i, round(y0 + h * 0.28) + 1, 3, 1, IVORY[3]).rect(i + 1, round(y0 + h * 0.28), 1, 3, IVORY[3]).px(i + 1, round(y0 + h * 0.28) + 1, BRASS[2])
    # 왼쪽 마구리의 안감
    one.grid(x0 + 1, y0 + 1, ["..iiiii..", ".iiiiiiii", "iiissssii", "iisiiiisi", "iisijjisi", "iiisiiisj", ".jjjssssj", "..jjjjj.."], {"i": IVORY[3], "j": IVORY[2], "s": c[2]})
    # 안감 가운데 이불 몸통 밖으로 나온 자리는 버린다
    over(cv, cut(one, ~m))


def quilt() -> Cv:
    """개어 놓은 이불 더미와 베개 둘. 빛은 바랬어도 혼인할 때 지은 비단이다"""
    w, h = 44, 38
    cv = Cv(w, h)
    fold(cv, 1, 26, 42, 11, (BLUE[4], BLUE[3], BLUE[2], BLUE[1]), 1)
    fold(cv, 3, 17, 39, 11, (ROSE[2], ROSE[1], ROSE[0], RED[0]), 2)
    fold(cv, 2, 8, 40, 11, (TEAL[3], TEAL[2], TEAL[1], TEAL[0]), 4)
    # 마구리에 수를 놓은 베개 둘. 하나는 비스듬히 얹혔다
    for a, b, lean in ((21, 3, -2), (6, 2, 1)):
        one = Cv(w, h)
        for i in range(13):
            t = b + round(lean * i / 12)
            one.rect(a + 3 + i, t + (i > 11), 1, 8 - 2 * (i > 11), IVORY[3]).px(a + 3 + i, t + (i > 11), WHITE).rect(a + 3 + i, t + 5, 1, 2, IVORY[2]).px(a + 3 + i, t + 7 - (i > 11), IVORY[1])
        one.oval(a, b, 8, 8, RED[2]).oval(a + 1, b + 1, 6, 6, BRASS[3]).rect(a + 3, b + 2, 2, 4, TEAL[1]).rect(a + 2, b + 3, 4, 2, TEAL[1])
        over(cv, one)
    return ink(cv)


SEAT = (158, 128)


def thatch(cv: Cv, x0: int, x1: int, top: np.ndarray, thick: np.ndarray, seed: int, ramp: list[str] = THATCH, bias: float = 0.0, moss: float = 0.6,
           laps: int = 3, ragged: float = 7) -> None:
    """내려앉은 초가지붕. 이엉이 층층이 겹치고 끝이 삐죽삐죽하다. top과 thick은 열마다의 값"""
    x, y = mesh(cv.w, cv.h)
    r = rng(seed)
    rag = np.convolve(r.random(cv.w + 2), [0.25, 0.5, 0.25], "valid") * ragged - ragged * 0.35 + r.random(cv.w) * ragged * 0.28
    v = (y - top[None, :]) / thick[None, :]
    m = (x >= x0) & (x < x1) & (v >= 0) & (y < (top + thick + rag)[None, :])
    n = fbm(x, y, 1.5, 13, seed + 1, 1) - 0.5
    # 겹의 아랫단은 열마다 조금씩 어긋나 톱니처럼 보이고, 바로 밑에 그늘이 진다
    jag = (np.convolve(r.random(cv.w + 1), [0.5, 0.5], "valid")[None, :] - 0.5) * 0.45
    lap = v * laps + jag * (v > 0.12)
    f = lap - np.floor(lap)
    lev = 4.6 + bias + n * 2.0 + f * 1.1 - 2.4 * ((f < 0.20) & (lap > 0.6)) - np.clip(v - 0.8, 0, 1) * 7 - (x - x0) / (x1 - x0) * 0.8 + (v < 0.07) * 0.8
    lay(cv, np.clip(np.floor(lev), 0, 6), ramp, m)
    if moss:
        g = fbm(x, y, 9, 5, seed + 3, 2)
        on = m & (v < 0.85 * moss) & (g > 1 - 0.62 * moss) & (f > 0.2)
        lay(cv, np.clip(np.floor(2.3 + n * 2 - v * 2), 0, 3), [LEAF[1], GRASS[2], GRASS[4], GRASS[5]], on)


def slab(cv: Cv, x0: int, x1: int, y0: int, y1: int, y2: int, seed: int, inset: int = 6) -> None:
    """다듬은 댓돌. y0~y1은 윗면, y1~y2는 앞면"""
    x, y = mesh(cv.w, cv.h)
    t = np.clip((y - y0) / max(1, y1 - y0), 0, 1)
    a, b = x0 + inset * (1 - t), x1 - inset * (1 - t)
    chip = (fbm(x, y, 6, 6, seed + 3, 2) - 0.5) * 4
    m = (x >= a + chip) & (x <= b + chip) & (y >= y0) & (y <= y2)
    n = fbm(x, y, 9, 3, seed, 3) - 0.5
    top = y < y1 + (fbm(x, x * 0, 8, 9, seed + 1, 1) - 0.5) * 2
    lev = np.where(top, 5.2 + n * 2.6 - (x - x0) / (x1 - x0) * 0.8, 3.0 + n * 3.0 - (y - y1) / max(1, y2 - y1) * 1.2 - (x - x0) / (x1 - x0) * 0.7)
    edge = np.abs(y - y1) < 0.6
    lev = np.where(edge, np.maximum(lev, 5.4), lev)
    one = lay(Cv(cv.w, cv.h), clean(np.clip(np.floor(lev), 0, 6)), STONE, m)
    over(cv, one)


def moss_on(cv: Cv, m: np.ndarray, seed: int, limit: float) -> None:
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 7, 4, seed, 2)
    q = fbm(x, y, 2.5, 2, seed + 1, 1)
    lay(cv, np.clip(np.floor(q * 4), 0, 3), [LEAF[1], LEAF[2], GRASS[3], GRASS[5]], m & (n > limit))


def seat() -> Cv:
    """대들보가 꺾여 지붕이 내려앉은 집의 앞면과 두꺼비가 앉던 섬돌. 왕의 몸 위와 양옆으로 지붕, 부러진 기둥, 빛나는 문이 보인다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 문 뒤의 어둠과 흙벽
    wall = (x >= 26) & (x < 132) & (y >= 34) & (y < 104)
    n = fbm(x, y, 8, 6, 8501, 2) - 0.5
    lay(cv, clean(np.clip(np.floor(3.2 + n * 2.2 - (y < 48) * 1.2), 0, 5)), MUD, wall)
    for cx, cy, a, b in ((34, 82, 7, 12), (124, 62, 6, 10)):
        m = np.hypot((x - cx) / a, (y - cy) / b) + (fbm(x, y, 4, 4, 8503, 2) - 0.5) * 0.8 < 1
        wattle(cv, m & wall)
    # 문 두 짝. 오른쪽 문은 돌쩌귀가 빠져 기울었다
    cv.rect(42, 40, 74, 62, INK)
    cv.paste(door(35, 62, 8510, 0.7, [(23, 36, 6, 8)]), 44, 39)
    leaf = door(34, 60, 8512, 0.9, [(12, 22, 7, 6), (22, 40, 4, 5)])
    one = Cv(w, h)
    for i in range(leaf.w):
        one.im.paste(leaf.im.crop((i, 0, i + 1, leaf.h)), (81 + i, 42 + round(i * 0.12)))
    over(cv, one)
    # 기둥 뿌리의 주춧돌
    for a in (21, 137):
        one = Cv(w, h)
        ball(one, a, 107, 13, 8, STONE, 0.05, 0.7)
        over(cv, one)
    # 왼쪽 기둥은 갈라지고 오른쪽 기둥은 부러져 윗동이 옆으로 밀려났다
    one = Cv(w, h)
    timber(one, (21, 104), (20, 30), 7, WOOD, 8520, 0.2)
    one.line([(23, 98), (21, 86), (24, 74), (22, 60)], WOOD[0]).line([(24, 97), (22, 86)], WOOD[5])
    # 식구들의 키를 새긴 금
    for k, b in enumerate((52, 58, 66, 71, 80)):
        one.rect(15, b, 4 + k % 2 * 2, 1, INK).rect(15, b + 1, 4 + k % 2 * 2, 1, WOOD[5])
    over(cv, one)
    one = Cv(w, h)
    timber(one, (137, 104), (137, 66), 7, WOOD, 8522, 0.0, (0, 12), grain=1.0)
    over(cv, one)
    one = Cv(w, h)
    timber(one, (149, 68), (131, 28), 6.5, WOOD, 8523, 0.4, (13, 0), grain=1.0)
    over(cv, one)
    # 떨어져 나간 나뭇조각
    for a, b in ((128, 70), (146, 78), (125, 78)):
        cv.line([(a, b), (a + 3, b - 2)], WOOD[5]).line([(a, b + 1), (a + 3, b - 1)], WOOD[1])
    # 급히 괴어 둔 버팀목과 새끼줄
    one = Cv(w, h)
    timber(one, (6, 112), (28, 52), 2.6, GRAY, 8524, 0.6)
    over(cv, one)
    for b in range(3):
        cv.line([(12, 75 + b * 2), (30, 72 + b * 2)], PAPER[2] if b % 2 == 0 else DIRT[2])
    # 가운데가 꺾인 도리
    for pts, s, jag in (([(6, 32, 6), (40, 36, 6), (75, 46, 6)], 8530, (0, 12)), ([(86, 47, 6), (118, 36, 6), (153, 31, 6)], 8532, (12, 0))):
        one = Cv(w, h)
        beam(one, pts, WOOD, s, 0.2, jag)
        over(cv, one)
    # 부러진 서까래 끝
    for a, b, q in (((24, 24), (22, 42), 3), ((48, 26), (47, 47), 3), ((64, 28), (69, 54), 2.6), ((92, 28), (88, 52), 2.6), ((112, 26), (113, 46), 3), ((136, 24), (139, 42), 3)):
        one = Cv(w, h)
        timber(one, a, b, q, GRAY, 8540 + a[0], 0.3, (0, 5))
        over(cv, one)
    # 가운데가 푹 꺼진 초가지붕. 양 끝은 둥글게 말린다
    ax = np.arange(w)
    sag = np.exp(-(((ax - 80) / 22) ** 2))
    side = np.abs(ax - 78.5) / 78.5
    ridge = 6 + 17 * sag + 13 * side**9 + (fbm(ax[None, :].astype(float), ax[None, :] * 0.0, 9, 9, 8550, 2)[0] - 0.5) * 3
    one = Cv(w, h)
    thatch(one, 2, w - 2, np.round(ridge), 24.0 - 9 * sag - 15 * side**9, 8551)
    # 꺼진 골을 따라 갈라져 산자가 비친다
    lay(one, x * 0, [INK], (np.abs(x - 80 - np.sin(y * 0.8) * 2) < 1.6 + (y - 20) * 0.12) & alpha(one) & (y > 24))
    over(cv, one)
    # 지붕을 묶었던 새끼줄이 끊겨 늘어졌다
    for pts in ([(30, 6), (32, 17), (30, 28), (33, 38), (31, 46)], [(120, 5), (118, 16), (121, 28), (119, 35)]):
        cv.line([(a + 1, b) for a, b in pts], DIRT[0]).line(pts, PAPER[2])
    # 지붕에 자란 풀과 박 한 통
    for a in (16, 45, 70, 96, 140):
        one = Cv(w, h)
        one.grid(a, round(float(ridge[a + 2])) - 4, ["..l...", "l.m.l.", "m.mlm.", ".mmm..", "..m...", "..m..."], {"l": GRASS[5], "m": GRASS[3]})
        over(cv, one)
    one = Cv(w, h)
    one.line([(104, 10), (112, 8), (120, 9), (134, 12)], LEAF[2])
    for a, b in ((106, 5), (133, 9)):
        one.grid(a, b, ["..m.lm...", ".mlmllm..", "mllmlmmm.", "mmlmlmmd.", ".mmlmmdd.", "..mmmd...", "...dd...."], {"l": LEAF[4], "m": LEAF[3], "d": LEAF[2]})
    ball(one, 126, 9, 8, 7, [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IVORY[3]], 0.05)
    one.rect(125, 2, 2, 2, LEAF[2])
    over(cv, one)
    # 섬돌 두 단. 윗돌은 두꺼비가 앉아 움푹 닳았다
    slab(cv, 28, 130, 98, 105, 114, 8560)
    worn = (np.hypot((x - 79) / 34, (y - 101) / 3.2) < 1)
    lay(cv, (np.hypot((x - 79) / 34, (y - 102) / 3.2) < 1) + 0.0, [STONE[1], STONE[3]], worn)
    slab(cv, 8, 150, 110, 117, 126, 8562, 7)
    m = alpha(cv) & (y > 99)
    moss_on(cv, m & ((x < 40) | (x > 118)) & (y > 111), 8564, 0.58)
    # 돌에 찍힌 물갈퀴 발자국
    for a in (52, 102):
        cv.grid(a, 111, ["g..g..g", ".g.g.g.", "..ggg..", "..ggg.."], {"g": LEAF[2]})
    # 아직도 가지런한 고무신 한 켤레와 빗물 받는 양재기
    for a in (30, 40):
        one = Cv(w, h)
        one.grid(a, 109, ["...ww...", "..ihhi..", "..ihhi..", ".iihhij.", ".iihhij.", ".iiiijj.", "..ijjl.."], {"w": WHITE, "i": IVORY[3], "j": IVORY[2], "l": IVORY[1], "h": HAIR[1]})
        over(cv, one)
    one = Cv(w, h)
    one.oval(110, 108, 18, 6, STEEL[3]).oval(112, 109, 14, 4, BLUE[2]).rect(114, 110, 6, 1, BLUE[4])
    one.poly([(110, 111), (127, 111), (124, 117), (113, 117)], STEEL[2]).line([(110, 111), (113, 117)], STEEL[4]).line([(127, 111), (124, 117)], STEEL[0]).line([(110, 111), (114, 113), (123, 113), (127, 111)], STEEL[4])
    over(cv, one)
    cv.rect(119, 101, 1, 3, BLUE[4]).px(119, 104, WHITE)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"jars": jars(), "chest": wardrobe(), "table": table(), "stove": stove(), "lamp0": lamp(0), "lamp1": lamp(1), "quilt": quilt(), "seat": seat()}
    return {f"{ID}_{n}": c for n, c in out.items()}


# ---------------------------------------------------------------- 전투 배경

DIM = [INK, HAIR[0], ROCK[0], ROCK[1], HAIR[2], ROCK[3]]
WALL = [HAIR[0], ROCK[1], HAIR[2], ROCK[3], ROCK[4], ROCK[5], PAPER[1]]
FLOOR = [HAIR[0], HAIR[1], ROCK[2], HAIR[2], ROCK[3], HAIR[3], ROCK[4]]
# 문에서 나온 빛이 닿은 널. 가까운 쪽은 푸르고, 멀어지면 나무 빛깔이 밝아지기만 한다
COOL = [NIGHT[2], STEEL[1], STEEL[1], STEEL[1], STEEL[2], STEEL[2], NIGHT[4]]
PALE = [HAIR[2], HAIR[2], ROCK[3], ROCK[3], ROCK[4], ROCK[4], ROCK[4]]
# 호롱불이 닿은 널
WARM = [HAIR[1], DIRT[1], ROCK[3], DIRT[2], DIRT[3], PAPER[0], PAPER[0]]
DOORS = (150, 330)


def sky(cv: Cv) -> None:
    """무너진 지붕 너머의 별밤. 달은 없고 은하수만 흐른다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 26, 7, 8601, 3) - 0.5
    band = np.exp(-(((x - 420) * 0.55 + (y - 40) * 0.84) / 15) ** 2)
    lay(cv, clean(np.clip(np.floor(1.0 + (y - 10) / 48 + n * 1.6 + band * (1.7 + n * 2.6)), 0, 4), 2), [BLUE[0], NIGHT[1], BLUE[1], BLUE[2], BLUE[3]], y < HORIZON + 4)
    r = rng(8602)
    for _ in range(150):
        px, py = int(r.integers(330, BW)), int(r.integers(4, 84))
        q = r.random()
        if q < 0.12:
            cv.dots([(px - 1, py), (px + 1, py), (px, py - 1), (px, py + 1)], BLUE[3]).px(px, py, WHITE)
        elif band[py, px] > 0.25 or q < 0.45:
            cv.px(px, py, WHITE if q > 0.7 else BLUE[4] if q > 0.3 else FIRE[4])
    # 먼 산
    for k, (base, amp, c, e) in enumerate(((74, 15, NIGHT[2], NIGHT[3]), (86, 12, NIGHT[1], NIGHT[2]))):
        line = np.round(base - fbm(x, x * 0, 34 - k * 10, 9, 8604 + k, 3) * amp)
        lay(cv, (y == line) + 0.0, [c, e], (y >= line) & (y < HORIZON + 4))


def hole() -> np.ndarray:
    """지붕과 벽이 무너져 하늘이 보이는 자리"""
    x, y = mesh(BW, BH)
    n = (fbm(x, y, 9, 8, 8610, 3) - 0.5) * 26
    left = 352 + n + np.clip((48 - y) / 48, 0, 1) * 14
    top = 13 + (fbm(x, x * 0, 13, 9, 8611, 3) - 0.5) * 16
    low = 82 + (fbm(x, x * 0, 12, 9, 8612, 3) - 0.5) * 26
    return (x > left) & (y > top) & (y < low)


def ceiling(cv: Cv, keep: np.ndarray, glow: np.ndarray) -> None:
    """서까래가 드러난 천장"""
    x, y = mesh(BW, BH)
    one = Cv(BW, BH)
    n = fbm(x, y, 10, 5, 8620, 2) - 0.5
    lay(one, clean(np.clip(np.floor(1.9 + n * 1.6 + glow * 0.8 - np.clip((14 - y) / 9, 0, 1)), 0, 4)), DIM, y < 50)
    for k in range(-11, 12):
        # 멀리 있는 도리에서 이쪽으로 벌어지며 다가온다
        a, b = 240 + k * 23 + (k % 3) - 1, 240 + (k * 23) * 1.30
        two = Cv(BW, BH)
        timber(two, (a, 48), (b, -4), 4.2, [INK, HAIR[0], ROCK[0], ROCK[1], DIRT[1], DIRT[2]], 8630 + k, 0.5 + float(glow[46, min(BW - 1, max(0, round(a)))]) * 0.5)
        lay(one, x * 0, [INK], alpha(two.copy().outline()) & alpha(one))
        one.paste(two, 0, 0)
    cv.paste(cut(one, ~keep | (y >= 50)), 0, 0)


def marks(cv: Cv, x: int, y: int, w: int, h: int, seed: int) -> None:
    """배경 벽의 액자 자국. 둘레에 그을음이 번지고 액자가 가렸던 자리만 하얗다"""
    gx, gy = mesh(cv.w, cv.h)
    dx, dy = np.maximum(np.maximum(x - gx, gx - x - w + 1), 0), np.maximum(np.maximum((y - gy) * 0.55, gy - y - h + 1), 0)
    halo = np.hypot(dx, dy) + (fbm(gx, gy, 5, 4, seed, 2) - 0.5) * 5
    lay(cv, (halo < 1.7) + 0.0, [WALL[2], WALL[1]], (halo < 4) & (gy > 44))
    lay(cv, clean((fbm(gx, gy, 7, 4, seed + 1, 2) > 0.62) + 0.0), [PAPER[1], ROCK[5]], (gx >= x) & (gx < x + w) & (gy >= y) & (gy < y + h))
    cx = x + w // 2
    cv.rect(cx, y - 4, 2, 3, INK).px(cx, y - 4, STEEL[3])


def fallen_frame(cv: Cv) -> None:
    """미처 떼어 가지 못한 빈 액자. 끈 한쪽이 끊겨 기울었다"""
    one = Cv(BW, BH)
    p = [(80, 74), (101, 80), (97, 95), (76, 89)]
    one.poly(p, WOOD[3]).poly([(83, 78), (97, 82), (94, 91), (80, 87)], PAPER[1]).line([p[0], p[1]], WOOD[5]).line([p[0], p[3]], WOOD[4]).line([p[1], p[2], p[3]], WOOD[1])
    one.line([(83, 78), (97, 82)], WOOD[1]).line([(83, 78), (80, 87)], WOOD[1])
    over(cv, one)
    cv.line([(91, 69), (81, 74)], PAPER[2]).line([(91, 69), (93, 74), (92, 77)], PAPER[2]).rect(91, 67, 2, 3, INK).px(91, 67, STEEL[3])


def back_wall(cv: Cv, open_: np.ndarray, glow: np.ndarray) -> None:
    x, y = mesh(BW, BH)
    one = Cv(BW, BH)
    n = fbm(x, y, 16, 9, 8640, 3) - 0.5
    lev = 3.1 + n * 2.4 + glow * 1.5 - np.clip((58 - y) / 16, 0, 1) * 1.2 - np.clip((40 - x) / 60, 0, 1) - np.clip((y - 92) / 12, 0, 1)
    lay(one, clean(np.clip(np.floor(lev), 0, 5), 2), WALL, (y >= 40) & (y < HORIZON + 3))
    # 흙이 떨어져 드러난 외
    for k, (cx, cy, a, b) in enumerate(((24, 84, 17, 12), (136, 50, 11, 8), (366, 90, 14, 9), (428, 92, 20, 8), (474, 86, 12, 10))):
        m = np.hypot((x - cx) / a, (y - cy) / b) + (fbm(x, y, 6, 5, 8650 + k, 2) - 0.5) * 0.9 < 1
        lay(one, x * 0, [WALL[5]], m & ~np.roll(m, -1, 0) & (y > 42))
        wattle(one, m & (y > 42) & (y < 100))
    for pts in ([(58, 86), (66, 90), (64, 97), (72, 101)], [(104, 48), (110, 56), (107, 62)], [(12, 52), (20, 58), (18, 66)]):
        one.line(pts, WALL[1])
    # 떼어 간 액자들의 자국
    marks(one, 44, 52, 20, 26, 8660)
    marks(one, 75, 50, 18, 13, 8662)
    marks(one, 111, 60, 19, 25, 8664)
    # 벽 밑의 하방. 없으면 흙벽과 마루의 빛깔이 이어져 어디까지가 벽인지 모른다
    sill = Cv(BW, BH)
    beam(sill, [(-6, HORIZON - 4, 3.4), (BW + 6, HORIZON - 4, 3.4)], [HAIR[0], ROCK[1], DIRT[1], DIRT[2], DIRT[3], DIRT[4]], 8666, -0.5, (0, 0), glow * 1.2 - np.clip((60 - x) / 60, 0, 1))
    over(one, sill, HAIR[0])
    fallen_frame(one)
    cv.paste(cut(one, open_), 0, 0)
    # 남은 벽의 부서진 끝에 별빛이 앉는다
    e = ~open_ & np.roll(open_, 1, 0) & (y > 50) & (y < 100) & alpha(cv)
    lay(cv, x * 0, [NIGHT[4]], e)
    e = ~open_ & np.roll(open_, 2, 0) & (y > 50) & (y < 100)
    lay(cv, x * 0, [ROCK[4]], e & ~np.roll(open_, 1, 0))


def doors(cv: Cv) -> None:
    """가운데 칸의 띠살문 네 짝. 온 집의 빛이 여기서 나온다"""
    x0, x1 = DOORS
    cv.rect(x0 - 2, 42, x1 - x0 + 4, 63, INK)
    lw = (x1 - x0) // 4
    torn = [[(30, 20, 6, 7)], [(12, 34, 5, 7)], [(33, 16, 5, 6), (30, 36, 6, 5)], [(16, 28, 8, 8), (30, 12, 4, 4)]]
    for k in range(4):
        x, y = mesh(lw, 60)
        mid = np.hypot((x + x0 + k * lw - 240) / 100, (y - 22) / 60)
        cv.paste(door(lw, 60, 8660 + k, 1.9 - mid * 1.9, torn[k]), x0 + k * lw, 44)
        cv.rect(x0 + (k + 1) * lw - 1, 44, 1, 60, INK)
    # 문고리
    for a in (x0 + 2 * lw - 5, x0 + 2 * lw + 3):
        cv.rect(a, 76, 2, 5, BRASS[2]).px(a, 76, BRASS[3])


def toad(cv: Cv) -> None:
    """문 앞에서 대들보를 짊어진 두꺼비. 등 뒤의 빛에 검게 잠기고 테두리만 푸르다"""
    x, y = mesh(BW, BH)
    m = np.zeros((BH, BW), bool)

    def blob(cx: float, cy: float, rx: float, ry: float, flat: float = 200) -> None:
        nonlocal m
        for s in (-1, 1):
            m |= (np.hypot((x - 240 - s * (cx - 240)) / rx, (y - cy) / ry) < 1) & (y < flat)

    def limb(pts: list[tuple[float, float, float]]) -> None:
        nonlocal m
        for a, b, rad in smooth(pts, 14):
            for s in (-1, 1):
                m |= np.hypot(x - 240 - s * (a - 240), y - b) < rad
    blob(240, 93, 46, 24, 110)
    blob(240, 80, 38, 16)
    blob(240, 68, 34, 13)
    blob(219, 57, 10, 9)
    # 접은 뒷다리와 물갈퀴
    blob(198, 97, 17, 13, 110)
    limb([(196, 104, 5), (186, 107, 4), (178, 108, 3)])
    # 치켜든 팔. 손바닥으로 들보를 받친다
    limb([(210, 80, 9), (194, 76, 7.5), (184, 66, 6.4), (182, 48, 5.6)])
    for a, b, q in ((205, 66, 3), (208, 61, 2.6), (195, 88, 4), (190, 91, 3.4), (193, 83, 3), (183, 97, 3), (178, 58, 2.4)):
        blob(a, b, q, q)
    m &= y < 109
    one = Cv(BW, BH)
    lay(one, x * 0, [NIGHT[0]], m)
    rim = m & ~(np.roll(m, 1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    lay(one, x * 0, [BLUE[3]], rim & (y < 104))
    # 어둠 속의 덩어리. 배, 가슴, 조끼
    lay(one, x * 0, [NIGHT[1]], m & (np.hypot((x - 240) / 33, (y - 97) / 13) < 1))
    lay(one, x * 0, [BLUE[0]], m & (np.hypot((x - 236) / 25, (y - 95) / 9) < 1))
    for s in (-1, 1):
        one.line([(240 + s * 9, 83), (240 + s * 26, 89), (240 + s * 34, 102)], NIGHT[2]).line([(240 + s * 10, 83), (240 + s * 27, 89), (240 + s * 35, 102)], NIGHT[3])
        one.line([(240 + s * 62, 104), (240 + s * 58, 107)], NIGHT[2]).line([(240 + s * 54, 103), (240 + s * 52, 107)], NIGHT[2])
    # 꾹 다문 입과 눈
    one.line([(209, 71), (218, 75), (231, 77), (249, 77), (262, 75), (271, 71)], BLUE[2]).line([(211, 69), (207, 73)], BLUE[2]).line([(269, 69), (273, 73)], BLUE[2])
    for a in (219, 261):
        one.oval(a - 6, 52, 12, 11, FIRE[2]).oval(a - 5, 52, 10, 10, BRASS[3]).rect(a - 4, 56, 8, 3, INK).rect(a - 3, 54, 2, 1, WHITE)
        # 힘주어 눌러 뜬 눈꺼풀
        one.rect(a - 6, 51, 12, 3, NIGHT[0]).rect(a - 6, 53, 12, 1, BLUE[2])
    one.rect(235, 69, 2, 1, BLUE[2]).rect(243, 69, 2, 1, BLUE[2])
    for a, b in ((230, 63), (249, 64), (239, 61), (224, 68), (256, 69), (204, 79), (275, 80), (196, 94), (283, 93), (201, 99), (279, 99)):
        one.rect(a, b, 2, 2, NIGHT[2]).px(a, b, BLUE[2])
    lay(cv, x * 0, [INK], alpha(one.copy().outline()) & (y > 100))
    cv.paste(one, 0, 0)
    # 이마의 땀
    for a, b in ((201, 53), (278, 57)):
        one = Cv(BW, BH)
        one.grid(a, b, [".w.", ".w.", "wib", "ibb", ".b."], {"w": WHITE, "i": STEEL[4], "b": BLUE[4]})
        over(cv, one, BLUE[1])


def paws(cv: Cv) -> None:
    """들보의 밑을 받친 두 앞발. 손바닥은 눌려 넓적하고 동글동글한 발가락 끝만 앞면으로 올라온다"""
    x, y = mesh(BW, BH)
    for s in (-1, 1):
        cx = 240 + s * 58
        m = np.hypot((x - cx) / 14, (y - 49) / 4.4) < 1
        for tip, low in ((-12, 45), (-4, 42), (5, 42), (13, 45)):
            m |= np.hypot(x - cx - tip, (y - low) * 0.8) < 3.1
        one = Cv(BW, BH)
        lay(one, x * 0, [NIGHT[0]], m)
        lay(one, x * 0, [BLUE[2]], m & ~np.roll(m, 1, 0))
        over(cv, one)


def ground(cv: Cv) -> np.ndarray:
    """우물마루. 앞뒤로 달리는 귀틀 사이에 짧은 널을 끼웠다. 문에서 나온 빛이 가운데로 길게 깔린다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    bay, pl = 74.0, 8.0
    bu = u + bay / 2
    b = np.floor(bu / bay).astype(int)
    fu = bu - b * bay
    joist = fu < 11
    off = rng(8700).random(64)
    vv = v + off[b % 64] * pl
    row = np.floor(vv / pl).astype(int)
    fv = vv - row * pl
    per_v, per_u = (y - 52) ** 2 / 9000, (y - 52) / 100
    tone = rng(8701).random((64, 64))[row % 64, b % 64] - 0.5
    calm = np.clip(1.3 - ((x - 240) / 200) ** 2 - ((y - 172) / 74) ** 2, 0, 1)
    n = fbm(u, v, 30, 2.2, 8702, 3) - 0.5
    away = np.clip(np.hypot((x - 240) / 250, (y - 164) / 96) - 0.66, 0, 1)
    lamp_ = glow_at([(36, 176, 74, 1.3), (440, 192, 74, 1.3)])
    lev = 4.5 + tone * (1.5 - calm * 0.8) + n * (1.9 - calm * 0.7) - away * 3.4 + lamp_
    lev = np.where(joist, 4.3 + n * 1.5 - away * 3.4 + lamp_, lev)
    lev = np.where(y < 107, lev - 1.2, lev)
    lev = clean(np.clip(np.floor(lev), 1, 6), 2)
    # 먼 가장자리의 누운 선은 점선처럼 부서지므로 긋지 않는다
    thin = np.maximum(1.0, np.abs(x - 240) / np.maximum(y - 52, 1))
    gap = ((fv * per_v < 1.0) & ~joist & (per_v > 0.36)) | ((np.abs(x - 240) < (y - 84) * 3.4) & ((fu * per_u < thin) | (np.abs((fu - 11) * per_u) < thin / 2)))
    lev = np.where(gap, np.maximum(lev - 1 - (calm < 0.4), 0), lev)
    lay(cv, lev, FLOOR, y >= HORIZON)
    # 문살 사이로 떨어진 빛. 멀어질수록 넓어지고 옅어진다
    t = (y - HORIZON) / (BH - HORIZON)
    ray = (x - 240) / (90 + t * 118)
    pane = ray * 2 + 2
    fp = pane - np.floor(pane)
    edge = (fbm(x, y, 7, 3, 8705, 2) - 0.5) * 0.10
    lit = (np.abs(ray) < 1) & (fp > 0.07 + edge) & (fp < 0.93 + edge) & (t < 0.60 + (fbm(x, y, 12, 4, 8706, 2) - 0.5) * 0.28) & (y >= HORIZON + 1)
    # 두꺼비의 그늘
    body = np.hypot((x - 240) / 60, (y - 104) / 17) < 1
    lit &= ~body
    lay(cv, lev, PALE, lit)
    lay(cv, lev, COOL, lit & (t < 0.33 + (fbm(x, y, 14, 3, 8707, 2) - 0.5) * 0.30))
    # 호롱불 둘레는 나무가 누렇게 달아오른다. 두 겹으로 풀어 얼룩처럼 끊기지 않게 한다
    fire = np.full((BH, BW), 9.0)
    for a, b in ((46, 174), (466, 206)):
        fire = np.minimum(fire, np.hypot((x - a) / 66, (y - b) / 27) + (fbm(x, y, 12, 3, 8708, 2) - 0.5) * 0.6)
    lay(cv, lev, PALE, (fire < 1.1) & ~lit & (y >= HORIZON + 6))
    lay(cv, lev, WARM, (fire < 0.66) & ~lit & (y >= HORIZON + 6))
    lay(cv, np.maximum(lev - 1, 0), FLOOR, body & (y >= HORIZON))
    return calm


def rubble(cv: Cv) -> None:
    """무너져 내린 이엉, 서까래, 흙벽 조각"""
    x, y = mesh(BW, BH)
    for a, b, q, s in (((352, 104), (404, 44), 3.4, 1), ((470, 108), (426, 38), 3.6, 2), ((388, 110), (452, 66), 3.0, 3)):
        one = Cv(BW, BH)
        timber(one, a, b, q, [INK, HAIR[0], ROCK[1], HAIR[2], ROCK[4], STEEL[3]], 8720 + s, 0.4, (0, 9))
        over(cv, one)
    ax = np.arange(BW)
    for x0, x1, base, tall, s in ((338, 420, 112, 13, 8730), (398, 484, 116, 22, 8733)):
        c, half = (x0 + x1) / 2, (x1 - x0) / 2
        top = base - tall * np.clip(1 - np.abs((ax - c) / half) ** 2.0, 0.02, 1) - (fbm(ax[None, :].astype(float), ax[None, :] * 0.0, 7, 9, s, 2)[0] - 0.5) * 5
        one = Cv(BW, BH)
        thatch(one, max(0, x0), min(BW, x1), np.round(top), np.maximum(base - top, 2), s + 1, DIMTHATCH, 0.3, 0.55, 2, 2)
        over(cv, one, HAIR[0])
    # 바닥으로 흩어진 짚
    r = rng(8740)
    for k in range(110):
        px, py = int(r.integers(330, BW - 8)), int(110 + abs(r.normal(0, 6)))
        ln = int(r.integers(3, 9))
        cv.line([(px, py), (px + ln, py + int(r.integers(-1, 2)))], (ROCK[4], ROCK[5], HAIR[2], PAPER[0])[k % 4])
    for k in range(16):
        px, py = int(r.integers(338, 472)), int(r.integers(108, 121))
        c = [(WALL[3], WALL[5]), (DIRT[1], DIRT[3]), (HAIR[2], ROCK[4])][k % 3]
        cv.poly([(px, py), (px + 2, py - 4), (px + 7, py - 3), (px + 9, py)], c[0]).line([(px + 2, py - 4), (px + 7, py - 3)], c[1]).line([(px, py), (px + 9, py)], HAIR[0])


def bg() -> Cv:
    cv = Cv(BW, BH)
    cv.rect(0, 0, BW, BH, INK)
    x, y = mesh(BW, BH)
    glow = glow_at([(240, 70, 170, 1.3)])
    open_ = hole()
    sky(cv)
    ceiling(cv, ~open_, glow)
    back_wall(cv, open_, glow)
    # 꺼진 지붕 끝에 늘어진 이엉과 부러진 서까래
    for k, (a, b, q) in enumerate((((372, 0), (380, 32), 3), ((396, 0), (408, 24), 3), ((424, 0), (438, 36), 3), ((452, 0), (470, 26), 3))):
        one = Cv(BW, BH)
        timber(one, a, b, q, [INK, HAIR[0], ROCK[1], HAIR[2], ROCK[4]], 8750 + k, 0.2, (0, 9))
        over(cv, one)
    ax = np.arange(BW)
    fringe = Cv(BW, BH)
    thatch(fringe, 356, BW, np.zeros(BW) - 2, 11 + (fbm(ax[None, :].astype(float), ax[None, :] * 0.0, 11, 9, 8755, 3)[0] - 0.3) * 14, 8756, DIMTHATCH, -0.9, 0)
    over(cv, fringe)
    doors(cv)
    ground(cv)
    # 문지방
    cv.rect(DOORS[0] - 2, 103, DOORS[1] - DOORS[0] + 4, 1, WOOD[4]).rect(DOORS[0] - 2, 104, DOORS[1] - DOORS[0] + 4, 2, WOOD[2])
    toad(cv)
    # 기둥. 오른쪽 하나는 부러져 밑동만 남았다
    old = [HAIR[0], ROCK[1], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
    for a, top, half, jag, s in ((9, 20, 9, 0, 1), (143, 30, 6.5, 0, 2), (338, 62, 6.5, 13, 3)):
        foot = 117 if a == 9 else 107
        one = Cv(BW, BH)
        ball(one, a, foot, half + 6, 7, STONE, 0.0, 0.7)
        over(cv, one)
        one = Cv(BW, BH)
        timber(one, (a, foot - 2), (a, top), half, old, 8760 + s, -0.1 + (0.4 if s > 1 else -0.2), (0, jag))
        over(cv, one)
    # 기둥에 새긴 식구들의 키
    for k, b in enumerate((58, 64, 71, 75, 83)):
        cv.rect(138, b, 5 + k % 2 * 2, 1, INK).rect(138, b + 1, 5 + k % 2 * 2, 1, DIRT[5])
    # 온 집을 가로지르는 대들보. 두꺼비의 어깨에서 더 처졌고 오른쪽 끝은 부러졌다
    lit = np.clip(1.2 - np.abs(x - 240) / 110, 0, 1) * ((y - 32) / 9 > 0.35) * 1.5
    one = Cv(BW, BH)
    beam(one, [(-6, 25, 11), (70, 29, 12), (170, 34, 11), (240, 36, 11), (300, 34, 11), (372, 26, 10)], WOOD, 8770, 0.0, (0, 26), lit)
    one.line([(214, 27), (222, 32), (218, 37), (226, 42), (223, 46)], INK).line([(215, 27), (223, 32), (219, 37)], DIRT[4])
    over(cv, one)
    # 들보의 푸른 아랫등
    m = alpha(one)
    lay(cv, x * 0, [BLUE[3]], m & ~np.roll(m, -1, 0) & (np.abs(x - 240) < 92) & (np.abs(x - 240) > 20))
    paws(cv)
    rubble(cv)
    # 귀퉁이의 거미줄
    web(cv, 19, 41, [(26, 1), (24, 14), (15, 25), (1, 32)], [0.35, 0.65, 1.0], STEEL[2], STEEL[4])
    web(cv, 136, 45, [(-20, 0), (-17, 10), (-10, 18), (0, 22)], [0.4, 0.75, 1.0], STEEL[2], STEEL[4])
    # 천장의 어둠
    for low, c in ((7, HAIR[0]), (4, INK)):
        lay(cv, x * 0, [c], y < low + (fbm(x, x * 0, 15, 9, 8780 + low, 2) - 0.5) * 6)
    lay(cv, x * 0, [INK], y < 2)

    def near(one: Cv, px: int, py: int) -> None:
        cv.oval(px + 1, py + one.h - 5, one.w - 2, 7, HAIR[1])
        paste_in(cv, one, px, py)
    ps = props()
    near(ps[f"{ID}_chest"], 22, 72)
    near(ps[f"{ID}_quilt"], -4, 126)
    near(ps[f"{ID}_lamp1"], 36, 140)
    near(ps[f"{ID}_stove"], 432, 128)
    near(ps[f"{ID}_jars"], -5, 200)
    near(ps[f"{ID}_table"], 436, 208)
    near(ps[f"{ID}_lamp0"], 456, 172)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["####################", "####################", "####............####", "###..............###", "###..............###", "#.................##",
        "#......####.......##", "#......####.......##", "#.................##", "##...............###", "###......##.....####", "####################", "####################"]


def mobs() -> list[Image.Image]:
    """이 사냥터의 몹. 아직 그림이 없으면 있는 몹으로 대신 본다"""
    name = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_granary.png"
    rows = Image.open(OUT / name).height // 48
    return [cell(name, 0, k % rows, 48, 48) for k in range(6)]


def king(col: int = 0) -> tuple[Image.Image, int, int]:
    name = "boss_beamtoad" if (OUT / "boss_beamtoad.png").exists() and (SHEETS / "boss_beamtoad.json").exists() else "boss_wellfrog"
    d = json.loads((SHEETS / f"{name}.json").read_text(encoding="utf-8"))
    return cell(f"{name}.png", col, 0, d["fw"], d["fh"]), d["ox"], d["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(8900)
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
    put = [(ps[f"{ID}_{n}"].im, i, j, None) for n, i, j in (
        ("seat", 13, 5), ("jars", 4, 3), ("chest", 8, 3), ("table", 5, 5), ("stove", 2, 6), ("lamp0", 9, 3), ("lamp1", 17, 7), ("quilt", 16, 9),
        ("jars", 14, 10), ("table", 12, 9), ("chest", 3, 9), ("lamp0", 6, 9), ("quilt", 8, 9), ("stove", 11, 8))]
    put += [(gate().im, 6, 2, None), (coffer(False).im, 1, 8, None)]
    put += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j, (24, 45)) for k, (i, j) in enumerate(((9, 4), (9, 5), (4, 7), (8, 8)))]
    put += [(im, i, j, (24, 45)) for im, (i, j) in zip(mobs(), ((5, 7), (6, 4), (7, 5), (12, 10), (15, 8), (13, 8)))]
    im, ox, oy = king()
    put.append((im, 13, 6, (ox, oy)))
    for im, i, j, o in sorted(put, key=lambda q: q[2]):
        px, py = round(i * T) + 12, j * T + 21
        if o:
            shade_oval(cv, px, py, 56 if im.width > 48 else 18, 12 if im.width > 48 else 6)
        ox, oy = o or (im.width // 2, im.height - 1)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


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
    big = Image.new("RGB", (sum(max(i.width for i in c) + 12 for c in cols), max(sum(i.height + 12 for i in c) for c in cols)), rgba(NIGHT[1])[:3])
    x = 0
    for c in cols:
        y = 0
        for im in c:
            big.paste(im, (x, y))
            y += im.height + 12
        x += max(i.width for i in c) + 12
    big.save(out / "all.png")


SIZES = {"jars": (46, 38), "chest": (44, 52), "table": (38, 26), "stove": (52, 38), "lamp0": (20, 36), "lamp1": (20, 36), "quilt": (44, 38), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 5, bg="#ffffff")
        preview(pim, out / "props.png", 6, bg=ROCK[3])
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(spread(ts).im, out / "spread.png", 3)
        preview(wide(back).im, out / "wide.png", 2)
        gather(out, ["map", "battle", "bg", "battle_king", "props", "tiles", "spread", "wide"])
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
