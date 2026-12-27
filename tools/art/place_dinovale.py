"""공룡 골(dinovale)의 타일, 소품, 전투 배경을 그린다. 보랏빛 안개 낀 고사리 골짜기에서 화산이 붉게 타고, 나무 몇 그루는 받침대로 세운 합판이다.

실행: python3 tools/art/place_dinovale.py [미리보기 폴더]
- 출력: public/assets/의 tiles_dinovale·props_dinovale(png)와 bg_dinovale.png, tools/art/sheets/의 json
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

from pix import INK, PAL, SHEETS, Cv, atlas, preview, rgba, save
from place_frogpond import dome
from place_ginsengvale import wood
from place_spiderwood import over, put, rim, scatter, within
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, foliage, ground_uv, ink, lay, mesh, paste_in, rng, tube
from world import rim as border

ID = "dinovale"
LEAF, TEAL, GRASS, WATER = PAL["leaf"], PAL["teal"], PAL["grass"], PAL["water"]
ROCK, DIRT, PAPER, HAIR, IVORY = PAL["rock"], PAL["dirt"], PAL["paper"], PAL["hair"], PAL["ivory"]
PURPLE, ROSE, RED, LACQ, FIRE = PAL["purple"], PAL["rose"], PAL["red"], PAL["lacquer"], PAL["fire"]
FOX, BRASS, STEEL, BLUE, NIGHT = PAL["fox"], PAL["brass"], PAL["steel"], PAL["blue"], PAL["night"]
GLOW, WHITE = PAL["glow"][0], PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
FERN = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
SHADY = [PURPLE[0], LEAF[0], TEAL[0], LEAF[1], LEAF[2]]
BARK = [HAIR[0], HAIR[1], ROCK[1], ROCK[2], ROCK[3], ROCK[4]]
RAW = [DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
BONE = [ROCK[2], ROCK[4], IVORY[1], IVORY[2], IVORY[3], WHITE]
SOIL, MOSSY = ROCK[3], LEAF[3]
# 물 고인 발자국의 파인 턱, 물, 비친 하늘
PUDDLE = (ROCK[1], NIGHT[3], PURPLE[4])
PENCIL = STEEL[2]


# ---------------------------------------------------------------- 함께 쓰는 붓

def frond(cv: Cv, p0: tuple[float, float], p1: tuple[float, float], p2: tuple[float, float], wide: float, ramp: Sequence[str],
          edge: str | None = None, step: float = 2.0) -> None:
    """깃꼴로 갈라진 고사리 잎 한 줄기. p1은 휘는 자리다. 위를 보는 작은 잎은 밝고 아래로 처진 쪽은 어둡다"""
    ln = math.dist(p0, p1) * 0.55 + math.dist(p1, p2) * 0.55 + math.dist(p0, p2) * 0.2
    n = max(8, round(ln * 2))
    one = Cv(cv.w, cv.h)
    at = lambda t: tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for a, b, c in zip(p0, p1, p2))
    run, last, spine = 99.0, at(0), []
    for i in range(n + 1):
        t = i / n
        x, y = at(t)
        ax, ay = at(min(1, t + 0.02))
        bx, by = at(max(0, t - 0.02))
        ln2 = math.hypot(ax - bx, ay - by) or 1
        tx, ty = (ax - bx) / ln2, (ay - by) / ln2
        spine.append((round(x), round(y)))
        run += math.dist((x, y), last)
        last = (x, y)
        if run < step or t < 0.06:
            continue
        run = 0
        # 밑동 가까이가 가장 넓고 끝으로 갈수록 뾰족해야 야자가 아니라 고사리로 보인다
        size = wide * min(1, 0.35 + t * 3.2) * (1.08 - t) ** 0.7
        for side in (1, -1):
            dx, dy = -ty * side * 0.78 + tx * 0.62, tx * side * 0.78 + ty * 0.62
            up = dy < 0.05 or (abs(dy) < 0.5 and dx < 0)
            for k in range(1, round(size) + 1):
                c = (ramp[4] if k > size * 0.62 and tx < 0.6 else ramp[3]) if up else ramp[1] if k > size * 0.6 else ramp[2]
                one.px(round(x + dx * k), round(y + dy * k + 0.035 * k * k), c)
    one.dots(spine, ramp[3])
    if edge:
        lay(cv, np.zeros((cv.h, cv.w)), [edge], rim(alpha(one)))
    cv.paste(one, 0, 0)


def clump(cv: Cv, x: float, y: float, s: float, ramp: Sequence[str], edge: str | None = None, n: int = 5, lean: float = 0) -> None:
    """한 뿌리에서 벌어진 고사리 포기. s는 키"""
    order = sorted(range(n), key=lambda k: k % 2)
    for k in order:
        a = (k / (n - 1) - 0.5) * 2 if n > 1 else 0
        frond(cv, (x, y), (x + a * s * 0.45 + lean, y - s * (1.05 - abs(a) * 0.25)), (x + a * s * 1.05 + lean * 2, y - s * (0.95 - abs(a) * 0.72)), max(1.6, s * 0.24), ramp, edge)


def scaly(cv: Cv, cx: float, top: float, foot: float, r0: float, r1: float, ramp: Sequence[str], sway: float = 0.0, size: int = 5, flare: float = 0.0) -> None:
    """떨어진 잎자루 자국이 비늘처럼 남은 소철과 나무고사리의 줄기"""
    x, y = mesh(cv.w, cv.h)
    t = np.clip((y - top) / max(1, foot - top), 0, 1)
    c = cx + np.sin(t * math.pi) * sway
    half = r0 + (r1 - r0) * t + flare * np.clip(t * 5 - 4, 0, 1) ** 2
    u = (x - c) / half
    # 마름모로 어긋나게 짜야 벽돌로 보이지 않는다. 둥근 몸을 따라 가장자리의 칸은 좁아진다
    w = np.arcsin(np.clip(u, -1, 1)) * half / size
    a, b = (w + y / size / 1.3 + 40) % 1, (y / size / 1.3 - w + 40) % 1
    k, line = len(ramp), 1 / size
    lev = k * (0.62 - u * 0.44) + np.where((a > 1 - line * 1.1) | (b > 1 - line * 1.1), -1.3, np.where((a < line) | (b < line), 0.7, 0))
    lay(cv, np.clip(np.floor(lev), 0, k - 1), list(ramp), (np.abs(u) <= 1) & (y >= top) & (y <= foot))


def big_leaf(cv: Cv, cx: float, cy: float, ang: float, ln: float, wide: float, ramp: Sequence[str], cut: bool = False) -> None:
    """가운데 맥이 선 넓은 잎. ramp는 그늘, 바탕, 빛, 맥 넷. cut이면 가장자리가 갈라진다"""
    x, y = mesh(cv.w, cv.h)
    u, v = x - cx, y - cy
    a, b = u * math.cos(ang) + v * math.sin(ang), -u * math.sin(ang) + v * math.cos(ang)
    t = a / ln
    half = wide * np.sqrt(np.clip(1 - t * t, 0, 1)) * (1 - t * 0.28)
    if cut:
        half = half * np.where((np.floor(a + ln - np.abs(b) * 0.6) % 4 == 0) & (np.abs(b) > wide * 0.35), 0, 1)
    m = np.abs(b) <= half
    lit = b * math.cos(ang) - a * 0.15 * math.sin(ang) < 0
    lev = np.where(np.abs(b) < 0.55, 3, np.where(lit, 2, 1))
    lev = np.where((np.abs(b) > half - 1.0) & ~lit, 0, lev)
    lay(cv, lev, list(ramp), m)


# 세 발가락 발자국. # 파인 턱, w 고인 물, h 비친 하늘
TRACK = ["......##......", ".....#ww#.....", ".....#ww#.....", ".##..#ww#..##.", "#ww#.#ww#.#ww#", "#www##ww##www#", ".#www#ww#www#.", ".#wwwwwwwwww#.", "..#wwwwwwww#..",
         "...#whhwww#...", "...#whwwww#...", "....#wwww#....", "....#wwww#....", ".....####....."]


def toes(cv: Cv, cx: float, cy: float, s: float, ang: float, ramp: Sequence[str], squash: float = 1.0) -> None:
    """발자국을 s 크기로 돌리고 눕혀 찍는다. ang은 발끝이 향하는 쪽, ramp는 턱, 물, 비친 하늘"""
    x, y = mesh(cv.w, cv.h)
    u, v = (x - cx) * 14 / s, (y - cy) / squash * 14 / s
    a, b = u * math.cos(ang) + v * math.sin(ang), -u * math.sin(ang) + v * math.cos(ang)
    i, j = np.floor(b + 7).astype(int), np.floor(7 - a).astype(int)
    ok = (i >= 0) & (i < 14) & (j >= 0) & (j < 14)
    table = np.array([[".#wh".index(c) for c in row] for row in TRACK])
    hit = np.where(ok, table[np.clip(j, 0, 13), np.clip(i, 0, 13)], 0)
    lay(cv, hit - 1, list(ramp), hit > 0)


def tallies(cv: Cv, spots: Sequence[tuple[int, int, int]], tall: int, lit: str, cut: str, where: np.ndarray | None = None) -> None:
    """세며 그은 금. 넷을 긋고 하나로 가로지른다"""
    one = Cv(cv.w, cv.h)
    # 파인 그늘을 먼저 다 깔아야 가로지른 금이 세로 금을 끊지 않는다
    for dx, c in ((1, cut), (0, lit)):
        for x, y, n in spots:
            for k in range(min(n, 4)):
                one.rect(x + k * 3 + dx, y, 1, tall, c)
            if n >= 5:
                for k in range(12):
                    one.px(x - 1 + k + dx, y + tall - 2 - round(k * (tall - 3) / 11), c)
    if where is not None:
        arr = np.array(one.im)
        arr[~where] = 0
        one.im = Image.fromarray(arr, "RGBA")
    cv.paste(one, 0, 0)


def plank(cv: Cv, a: tuple[float, float], b: tuple[float, float], wide: float, ramp: Sequence[str] = RAW, edge: str | None = INK) -> None:
    """받침대로 쓴 각목. 왼쪽 위 모서리가 밝다"""
    x, y = mesh(cv.w, cv.h)
    ln = math.dist(a, b)
    tx, ty = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
    s, q = (x - a[0]) * tx + (y - a[1]) * ty, -(x - a[0]) * ty + (y - a[1]) * tx
    if ty > 0.2 or (abs(ty) <= 0.2 and tx < 0):
        q = -q
    m = (s >= 0) & (s <= ln) & (np.abs(q) <= wide / 2)
    lev = np.where(q < -wide / 2 + 1, 5, np.where(q > wide / 2 - 1, 2, 4)) - (np.floor(s + q * 3) % 9 == 0)
    one = Cv(cv.w, cv.h)
    lay(one, lev, list(ramp), m)
    if edge:
        over(cv, one, edge)
    else:
        cv.paste(one, 0, 0)


def grow(m: np.ndarray, n: int) -> np.ndarray:
    for _ in range(n):
        m = m | rim(m)
    return m


# ---------------------------------------------------------------- 타일

SPRIGS = [["l..", "ml.", ".dm"], ["..l", ".lm", "md."], ["l.l", "mlm", ".d."], [".l", "lm", "d."]]


# 이끼가 벗겨져 젖은 흙이 드러난 자리(가로, 세로, 반너비, 반높이). 타일 안에서 끝나고 장마다 크기와 자리가 다르다
BARE = (((12, 7, 6.4, 2.6), (18, 18, 3.4, 1.4)), ((6, 20, 3.0, 1.2),), ((17, 11, 4.6, 1.8), (5, 5, 3.0, 1.2)),
        ((13, 12, 6.2, 3.0), (5, 18, 3.0, 1.2)), ((17, 19, 4.0, 1.6),), ((7, 17, 5.4, 2.0), (17, 4, 4.4, 1.8)))


def floor(var: int, plain: bool = False) -> Cv:
    """이끼 덮인 젖은 땅. 이끼와 흙의 밝기가 같아 주인공과 몹이 묻히지 않는다"""
    cv = Cv(T, T)
    x, y = mesh(T, T)
    cv.rect(0, 0, T, T, MOSSY)
    r = rng(7110, var)
    # 밝기가 같은 올리브빛 결. 옆 칸과 어긋나도 이음매가 보이지 않는다
    lay(cv, x * 0, [GRASS[4]], clean((fbm(x, y, 7, 1.9, 7120 + var, 2) > 0.55).astype(float), 2) > 0)
    for k in range(5):
        a, b = int(r.integers(0, T - 3)), int(r.integers(0, T - 2))
        cv.grid(a, b, SPRIGS[(k + var) % 4], {"l": LEAF[3], "m": GRASS[4], "d": GRASS[3]})
    n = fbm(x, y, 4.2, 1.7, 7101 + var, 2) - 0.5
    soil = np.zeros((T, T), bool)
    for a, b, p, q in BARE[var % 6]:
        soil |= np.hypot((x - a) / p, (y - b) / q) + n * 2.6 < 0.92
    soil = clean((soil & (border(reach=1) > 0)).astype(float), 2) > 0
    # 위쪽에만 성긴 턱의 그늘을 두어, 물감 얼룩이 아니라 이끼가 벗겨진 흙으로 보이게 한다
    lay(cv, x * 0, [GRASS[4]], rim(soil))
    lay(cv, x * 0, [SOIL], soil)
    lay(cv, x * 0, [GRASS[3]], soil & ~np.roll(soil, 1, 0) & (n < 0.02))
    for _ in range(9):
        a, b = int(r.integers(2, T - 5)), int(r.integers(2, T - 3))
        if soil[b, a:a + 3].all() and soil[b - 1, a:a + 3].all():
            cv.rect(a, b, 3, 1, HAIR[3])
    if var == 2 and not plain:
        # 잔돌
        cv.rect(15, 16, 3, 2, ROCK[4]).rect(15, 16, 2, 1, ROCK[5]).rect(16, 18, 3, 1, GRASS[3])
    if var == 4 and not plain:
        # 갓 나온 고사리 순
        cv.grid(6, 5, [".ll.", "l..l", "l.l.", "l...", ".l..", ".d.."], {"l": LEAF[4], "d": LEAF[2]})
    return cv


def extra(var: int) -> Cv:
    cv = floor(var * 2 + 1, plain=True)
    if var == 0:
        # 물이 고인 세 발가락 발자국. 보랏빛 하늘이 비친다
        return cv.grid(5, 5, TRACK, {"#": PUDDLE[0], "w": PUDDLE[1], "h": PUDDLE[2]})
    # 떨어진 큰 잎
    one = Cv(T, T)
    big_leaf(one, 11.5, 12, 0.5, 8.6, 5.0, (LEAF[1], LEAF[2], LEAF[4], PAPER[2]), cut=True)
    one.dots([(4, 7), (3, 6)], PAPER[1])
    lay(cv, np.zeros((T, T)), [LEAF[0]], np.roll(alpha(one), 1, 0) | rim(alpha(one)))
    return cv.paste(one, 0, 0)


# 위에서 본 잎 도장. t 빛받은 등, b 몸, p 잎 밑의 보랏빛 그늘
CANOPY = [["..tt..", ".tbbb.", "tbbbbp", ".bbbpp", "..pp.."], [".ttt..", "tbbbb.", "bbbbbp", ".bbpp."], ["..tt.", "ttbb.", "tbbbp", "bbbp.", ".pp.."], ["....t.", ".ttbb.", "tbbbbp", "bbbpp.", ".pp..."]]


def wall_top(var: int) -> Cv:
    """위에서 내려다본 숲 지붕. 잎이 고르게 포개지고 틈은 보랏빛 그늘이다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, LEAF[0])
    # 고르게 흩어야 큰 틈이 칸마다 되풀이되지 않는다. 칸 끝에 걸친 잎은 두 칸이 같고 안쪽만 다르다
    for a, b in sorted(scatter(7381, 12, 5.8, 0.8), key=lambda p: p[1]):
        inside = 1 <= a <= 17 and 1 <= b <= 18
        r = rng(7380, a, b, var if inside else 0)
        if inside:
            a, b = min(max(a + int(r.integers(-1, 2)), 1), 17), min(max(b + int(r.integers(-1, 2)), 1), 18)
        stamp = CANOPY[int(r.integers(4))]
        back = -1 if r.random() < 0.5 else 1
        lit = TEAL[0] if r.random() < 0.8 else LEAF[0]
        for j, row in enumerate(stamp):
            for i, ch in enumerate(row[::back]):
                if ch != ".":
                    cv.px((a + i) % T, (b + j) % T, {"t": lit, "b": LEAF[0], "p": PURPLE[0]}[ch])
    return cv


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸(24x48). 사람 키의 두 배인 나무고사리와 소철. 1번 윗칸은 합판에 그린 나무다. 24줄에서는 줄기의 굵기와 자리가 같다"""
    h = T * 2
    cv = Cv(T, h)
    cv.rect(0, 0, T, h, PURPLE[0])
    # 뒤에 선 숲. 칸 사이에 걸치므로 모든 번호가 같다
    wide = Cv(T * 3, h)
    for ox in (0, T, T * 2, T * 3):
        scaly(wide, ox - 0.5, 6, 46, 2.0, 2.6, [LEAF[0], LEAF[0], TEAL[0]], size=4)
        for a, b in ((-13, 14), (13, 14), (-9, 24), (9, 24)):
            frond(wide, (ox - 0.5, 6), (ox + a * 0.6, 3), (ox + a, b), 3.2, SHADY)
    cv.paste(wide.im.crop((T, 0, T * 2, h)), 0, 0)
    lit = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
    stem = [PURPLE[0], ROCK[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4]]
    scaly(cv, 11.5, 14, 47, 4.4, 5.0, stem, size=5, flare=2.5)
    if var == 0:
        scaly(cv, 11.5, 7, 24, 3.6, 4.4, stem, size=5)
        for a, b, up in ((-9, 7, -3), (9, 7, -3), (-11, 16, 1), (11, 16, 1), (-6, 21, 5), (6, 20, 5)):
            frond(cv, (11.5, 8), (11.5 + a * 0.75, up), (11.5 + a, b), 3.6, lit, LEAF[0])
        cv.grid(9, 4, [".oo.", "oyyo", "oyoo", ".oo."], {"o": DIRT[2], "y": PAPER[1]})
    elif var == 1:
        # 합판에 그린 나무. 옆으로 두께와 받침 각목이 보인다. 그린 줄기의 너비와 빛깔을 아래 칸의 진짜 줄기에 맞춰야 한 그루로 이어진다
        x, y = mesh(T, h)
        lobes = ((9.5, 6, 6.2, 4.6), (5.0, 11, 4.8, 4.4), (14.0, 11, 4.8, 4.4))
        crown = np.min([np.hypot((x - a) / p, (y - b) / q) for a, b, p, q in lobes], axis=0) < 1
        trunk = (np.abs(x - 11) < 4.6) & (y > 12) & (y < 24)
        board = crown | trunk
        plank(cv, (17, 9), (22.4, 23.5), 2.4)
        plank(cv, (14, 20.5), (23, 20.5), 2.4)
        side = np.roll(board, 1, 1) | np.roll(board, 2, 1)
        lay(cv, x * 0, [INK], rim(board | side) & (y < 24))
        lay(cv, x * 0, [RAW[3]], side & (y < 24))
        lay(cv, x * 0, [LEAF[3]], crown)
        # 진짜 줄기와 달리 붓으로 비늘 몇 줄만 그은 납작한 칠이다
        lay(cv, (x > 9).astype(float) + (x > 13), [ROCK[4], ROCK[3], ROCK[2]], trunk & ~crown)
        for b in (16, 19, 22):
            cv.line([(7, b), (9, b + 1), (11, b), (13, b + 1), (15, b)], ROCK[1])
        # 잎은 붓으로 툭툭 찍은 둥근 획이다
        for a, b in ((7, 4), (3, 10), (12, 10), (8, 8)):
            cv.rect(a, b, 4, 1, LEAF[4]).rect(a - 1, b + 1, 1, 2, LEAF[4]).rect(a + 1, b + 3, 3, 1, LEAF[2])
        for a, b in ((14, 6), (10, 18), (19, 20)):
            cv.px(a, b, STEEL[4]).px(a + 1, b, STEEL[0])
    else:
        scaly(cv, 11.5, 11, 24, 5.4, 4.6, stem, size=5)
        for a, b, up in ((-11, 10, 6), (11, 10, 6), (-10, 17, 10), (10, 17, 10), (-8, 3, 4), (8, 3, 4)):
            frond(cv, (11.5, 12), (11.5 + a * 0.5, up), (11.5 + a, b), 2.8, lit, LEAF[0], 1.8)
        put(cv, Cv(6, 9).grid(0, 0, ["..hh..", ".hood.", "hordod", "oohrod", "hordod", "oohrod", "ordrdd", ".oodd.", "..dd.."], {"h": FOX[3], "o": FOX[2], "r": FIRE[1], "d": LACQ[2]}), 9, 3)
    r = rng(7310, var)
    # 머리 위로 처진 지붕의 잎. 양 끝의 높이는 모든 번호가 같다
    lip = np.interp(np.arange(T), [0, 6, 12, 18, T], (3, 1 + var % 2, 2, 1, 3))
    for i in range(T):
        cv.rect(i, 0, 1, int(lip[i]), LEAF[0]).px(i, int(lip[i]), TEAL[0] if i % 3 else LEAF[1])
    # 발치의 덤불
    if var == 0:
        clump(cv, 3.5, 46, 9, lit, LEAF[0], 4)
        clump(cv, 19.5, 46.5, 8, lit, LEAF[0], 4)
    elif var == 1:
        clump(cv, 18, 46, 11, lit, LEAF[0], 5)
        put(cv, Cv(5, 9).grid(0, 0, [".ll..", "l..l.", "l.ll.", "l....", "ml...", ".m...", ".m...", ".m...", ".m..."], {"l": LEAF[4], "m": LEAF[3]}), 2, 37, LEAF[0])
        put(cv, Cv(5, 6).grid(0, 0, [".ll..", "l..l.", ".l.l.", ".l...", ".m...", ".m..."], {"l": LEAF[4], "m": LEAF[3]}), 6, 40, LEAF[0])
    else:
        clump(cv, 4.5, 46, 10, lit, LEAF[0], 5)
        for a, b in ((16, 41), (20, 43)):
            put(cv, Cv(4, 5).grid(0, 0, [".pp.", "pwpq", "pppq", ".ii.", ".ii."], {"p": PURPLE[3], "w": PURPLE[4], "q": PURPLE[2], "i": IVORY[2]}), a, b, LEAF[0])
    foot = np.interp(np.arange(T), np.linspace(0, T, 7), [45] + [int(v) for v in r.integers(44, 47, 5)] + [45])
    for i in range(T):
        b = int(round(foot[i])) + (i * 7 + var) % 3 % 2
        cv.px(i, b - 1, LEAF[0]).rect(i, b, 1, h - b, GRASS[3]).px(i, b, LEAF[3] if (i * 5 + var) % 7 < 3 else LEAF[2])
        cv.px(i, 47, (SOIL, MOSSY, GRASS[3], SOIL)[(i * 5 + var) % 7 % 4])
    upper, lower = Cv(T, T), Cv(T, T)
    upper.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    lower.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return upper, lower


def tiles() -> dict[str, Cv]:
    out = {f"{ID}_top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{ID}_face{i}"], out[f"{ID}_base{i}"] = wall_column(i)
    return out | {f"{ID}_floor{i}": floor(i) for i in range(6)} | {f"{ID}_extra{i}": extra(i) for i in range(2)}


# ---------------------------------------------------------------- 소품

def fern_prop() -> Cv:
    """큰 고사리 무더기. 돌돌 말린 새순이 사이에서 올라온다"""
    cv = Cv(46, 42)
    dark = [LEAF[0], LEAF[0], LEAF[1], LEAF[2], LEAF[2]]
    for a, b, up in ((-12, 7, 4), (13, 8, 4)):
        frond(cv, (23, 38), (23 + a * 0.3, up), (23 + a, b), 6.0, dark, LEAF[0], 3)
    for a, b, up in ((1, 2, 14), (-21, 20, 2), (21, 21, 2)):
        frond(cv, (23, 38), (23 + a * 0.55, up), (23 + a, b), 6.6, FERN, LEAF[0], 3)
    for a, b, up in ((-20, 38, 17), (20, 38, 17)):
        frond(cv, (23, 39), (23 + a * 0.6, up), (23 + a, b), 5.6, FERN, LEAF[0], 3)
    for a, b, flip in ((15, 23, False), (25, 25, True)):
        one = Cv(7, 14).grid(0, 0, ["..lll..", ".lhhhl.", "lh..lhl", "lh.hlhl", "lhl..l.", ".lhl...", "..lh...", "..lh...", "..lh...", "..lh...", "..lm...", "..lm...", "..lm...", "..lm..."], {"h": GRASS[5], "l": LEAF[4], "m": LEAF[3]})
        put(cv, one.flip() if flip else one, a, b, LEAF[0])
    for i in range(13, 34):
        b = 40 - round(3 * math.sin((i - 13) / 20 * math.pi)) - (i * 5) % 3
        cv.rect(i, b, 1, 41 - b, LEAF[2] if i % 3 else LEAF[3])
    return ink(cv)


def volcano(k: int) -> Cv:
    """사람 키만 한 모형 화산. 판자 위에 종이를 이겨 붙이고 꼭대기에 전구를 넣었다. k가 1이면 붉게 켜졌다"""
    cv = Cv(50, 50)
    x, y = mesh(50, 50)
    cx = 24
    t = np.clip((y - 15) / 27, 0, 1)
    n = fbm(x, y, 5, 7, 7401, 2) - 0.5
    half = 7.2 + 13.6 * t**1.35 + n * 2.4
    body = (np.abs(x - cx) <= half) & (y >= 15) & (y <= 43)
    u = (x - cx) / half
    ridge = np.sin(u * 7.5 + n * 5) * 0.55
    lev = 3.0 - u * 2.0 + ridge + n * 1.4 - (y > 39) * 0.8
    lay(cv, clean(np.clip(np.floor(lev), 0, 5), 2), [LACQ[0], ROCK[1], LACQ[1], ROSE[0], LACQ[3], LACQ[4]], body)
    # 아직 칠하지 않은 종이. 가장자리가 찢겼고 연필로 용암 자리를 그려 두었다
    bare = body & (u > 0.18 + n * 0.9) & (y > 27 + n * 10)
    lay(cv, x * 0, [INK], rim(bare) & body)
    lay(cv, clean(np.clip(np.floor(3.4 - u * 1.8 + n * 2), 0, 3)), [PAPER[0], PAPER[1], PAPER[2], PAPER[3]], bare)
    lines = Cv(50, 50)
    for b in range(31, 43, 3):
        lines.line([(29 + i, b + (i // 2) % 2) for i in range(0, 14)], PAPER[0])
    lines.line([(33, 29), (35, 34), (34, 38), (37, 42)], PENCIL).line([(37, 31), (39, 36), (41, 41)], PENCIL)
    arr = np.array(lines.im)
    arr[~bare] = 0
    cv.paste(Image.fromarray(arr, "RGBA"), 0, 0)
    # 칠한 용암
    hot = [FIRE[1], FIRE[2], FIRE[3], FIRE[4]] if k else [FIRE[0], FIRE[1], FIRE[2], FIRE[3]]
    for pts in ([(20, 16, 3.0), (17, 23, 2.4), (18, 30, 2.6), (13, 37, 2.2), (12, 41, 2.6)], [(26, 16, 2.6), (27, 21, 2.0), (25, 27, 2.2), (26, 32, 1.4)]):
        one = Cv(50, 50)
        tube(one, smooth(pts, 4), hot, 7402, 0.3)
        over(cv, one, LACQ[0])
    # 분화구
    d = np.hypot((x - cx) / 9.4, (y - 15) / 3.8)
    lay(cv, (y > 15.5).astype(float), [LACQ[3], LACQ[4]], d <= 1)
    lay(cv, np.clip(np.floor(3.6 - d * 3.6), 0, 3), hot if k else [LACQ[0], LACQ[1], FIRE[0], FIRE[0]], d <= 0.74)
    for a in (19, 24, 29):
        cv.rect(a - 1, 12, 3, 3, FIRE[4] if k else FIRE[1]).rect(a - 1, 12, 2, 1, WHITE if k else FIRE[2]).rect(a - 1, 15, 3, 1, STEEL[1])
    # 철사에 꿴 솜 연기
    cv.line([(27, 13), (29, 8)], STEEL[2])
    puff = Cv(50, 50)
    sway = k
    fluff = [PURPLE[2], PURPLE[3], PURPLE[4], IVORY[3], WHITE] if not k else [ROSE[1], ROSE[2], PURPLE[4], GLOW, WHITE]
    for a, b, q in ((38, 7, 3.6), (25, 8, 3.4), (32, 5.4, 4.6), (29, 9, 3.0), (35, 9, 2.8)):
        dome(puff, a + sway, b, q, q * 0.92, fluff, 0.12)
    over(cv, puff)
    # 판자 받침과 전깃줄
    one = Cv(50, 50)
    one.rect(2, 43, 45, 4, RAW[3]).rect(2, 43, 45, 1, RAW[5]).rect(2, 46, 45, 1, RAW[1])
    for a in (6, 19, 33, 43):
        one.px(a, 44, STEEL[1])
    one.rect(14, 43, 1, 4, RAW[1]).rect(29, 43, 1, 4, RAW[1])
    over(cv, one)
    one = Cv(50, 50)
    one.rect(4, 47, 6, 2, RAW[2]).rect(38, 47, 6, 2, RAW[2])
    over(cv, one)
    ink(cv)
    if k:
        cv.dots([(15, 9), (12, 13), (38, 13), (20, 6), (21, 9)], FIRE[3]).dots([(17, 11), (36, 11)], FIRE[4])
    return cv


def dig() -> Cv:
    """반쯤 파낸 뼈. 말뚝에 줄을 치고 붓과 체를 놓고 갔다"""
    cv = Cv(56, 32)
    x, y = mesh(56, 32)
    n = fbm(x, y, 5, 3, 7500, 2) - 0.5
    bank = np.hypot((x - 27) / 26, (y - 18.5) / 12) + n * 0.12
    lay(cv, clean(np.clip(np.floor(3.0 - (y - 18) / 12 * 1.4 - (x - 27) / 26 + n * 2.4), 0, 4)), [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]], bank < 1)
    pit = np.hypot((x - 27) / 22, (y - 17) / 8.6) + n * 0.12
    lay(cv, (y > 12 + n * 4).astype(float), [ROCK[0], ROCK[1]], pit < 1)
    # 누운 뼈: 머리뼈, 등뼈, 갈비
    one = Cv(56, 32)
    one.line([(20, 15), (27, 13), (35, 14), (43, 18)], BONE[3], 2)
    for a in range(21, 43, 3):
        one.rect(a, 12 + (a > 33) + (a > 38) * 2, 2, 2, BONE[4])
    for k, a in enumerate((23, 27, 31, 35)):
        one.line([(a, 15), (a + 2, 18), (a + 1, 22 - k // 3)], BONE[3]).line([(a + 1, 15), (a + 3, 18)], BONE[2])
    over(cv, one)
    put(cv, Cv(16, 12).grid(0, 0, [
        ".......wwwww....", ".....wwwwwwwww..", "...wwwwwwkkwwwi.", ".wwwwwwwkkkkwwi.", "wwkwwwwwkkkkwii.", "wwwwwwwwwkkwwii.",
        "iiwwwwwwwwwwwi..", "..wiwiwiwwwwii..", "..k.k.k.kwwwi...", "...w.w.w.wwii...", "..wwwwwwwwwi....", "...iiiiiiii....."],
        {"w": BONE[4], "i": BONE[2], "k": INK}), 5, 8)
    # 말뚝과 줄
    for a, b in ((4, 5), (47, 4), (51, 20)):
        put(cv, Cv(3, 9).rect(0, 0, 3, 9, RAW[3]).rect(0, 0, 1, 9, RAW[5]).rect(2, 0, 1, 9, RAW[1]).rect(0, 0, 3, 2, RED[2]), a, b)
    cv.line([(7, 8), (27, 10), (46, 7)], IVORY[3]).line([(49, 8), (52, 22)], IVORY[3])
    # 붓
    one = Cv(56, 32)
    one.line([(31, 28), (41, 24)], LACQ[4], 3).line([(31, 27), (41, 23)], FOX[3])
    one.poly([(24, 28), (31, 25), (33, 29), (26, 31)], PAPER[2]).line([(25, 30), (32, 28)], PAPER[0]).line([(31, 25), (33, 29)], STEEL[3], 2)
    over(cv, one)
    # 체
    one = Cv(56, 32)
    d = np.hypot((x - 46) / 7.6, (y - 25) / 4.2)
    lay(one, ((x + y) % 2 == 0).astype(float), [STEEL[1], STEEL[3]], d < 1)
    lay(one, (y > 25).astype(float), [RAW[5], RAW[3]], (d < 1) & (d > 0.70))
    lay(one, x * 0, [RAW[1]], (np.hypot((x - 46) / 7.6, (y - 27) / 4.2) < 1) & (d >= 1))
    over(cv, one, full=True)
    return ink(cv)


# 등판이 뾰족한 공룡의 옆모습. 왼쪽 아래가 작은 머리, 오른쪽이 들린 꼬리다. 몸 하나와 등판 다섯
STEGO = [(3, 28), (6, 25), (11, 25), (15, 20), (22, 16), (30, 16), (37, 20), (43, 23), (49, 20), (54, 12), (55, 18), (52, 25), (45, 30), (39, 31), (38, 45), (32, 45), (31, 34), (20, 34), (19, 45), (13, 45), (13, 33), (10, 31), (4, 32)]
PLATES = [[(12, 24), (8, 16), (15, 16), (18, 20)], [(16, 20), (15, 8), (22, 11), (23, 17)], [(23, 17), (26, 2), (31, 9), (31, 17)], [(31, 18), (36, 7), (39, 13), (37, 20)], [(38, 22), (44, 13), (46, 18), (43, 24)]]


def cutout() -> Cv:
    """뒤집어 세운 합판 공룡. 앞은 칠했지만 뒤는 맨 나무라 각목과 못과 밑그림이 다 보인다"""
    w, h = 58, 50
    cv = Cv(w, h)
    x, y = mesh(w, h)
    n = fbm(x, y, 9, 1.3, 7600, 2) - 0.5
    knot = np.minimum(np.hypot((x - 19) / 3.2, (y - 22) / 1.6), np.hypot((x - 44) / 2.6, (y - 27) / 1.4))
    for shapes, dim in ((PLATES, 1.0), ([STEGO], 0.0)):
        # 앞면의 초록 칠이 가장자리로 비어져 나온다
        face, one = Cv(w, h), Cv(w, h)
        for pts in shapes:
            face.poly([(a - 1, b) for a, b in pts], LEAF[3]).poly([(a + 1, b) for a, b in pts], LEAF[3])
        over(cv, face, full=True)
        for pts in shapes:
            one.poly(pts, RAW[3])
        m = alpha(one)
        lev = 4.0 - dim + n * 2.4 - (y > 36) * 0.6 - (np.abs(knot - 0.9) < 0.25) * 1.6
        lay(one, clean(np.clip(np.floor(lev), 1, 5)), RAW, m)
        lay(one, x * 0, [RAW[5]], m & ~np.roll(m, 1, 0))
        lay(one, x * 0, [RAW[1]], m & ~np.roll(m, -1, 0))
        cv.paste(one, 0, 0)
    # 뒷면에 남은 연필 밑그림. 눈과 입은 자리만 잡아 두었다
    for pts in ([(15, 24), (22, 19), (30, 19), (38, 24), (46, 25)], [(12, 18), (14, 21)], [(18, 11), (20, 16)], [(27, 6), (28, 14)], [(36, 10), (35, 17)], [(5, 30), (10, 29)]):
        cv.line(pts, PENCIL)
    cv.rect(8, 27, 2, 1, PENCIL)
    # 뒤로 비스듬히 버틴 각목. 다리 사이는 비워 두어야 공룡의 윤곽이 산다
    plank(cv, (36, 46.5), (55, 46.5), 3.2)
    plank(cv, (30, 23), (50, 45.5), 3.6)
    plank(cv, (17, 28.5), (37, 28.5), 3.0)
    for a, b in ((32, 25), (19, 28), (27, 28)):
        cv.px(a, b, STEEL[0]).px(a - 1, b, STEEL[4])
    # 넘어지지 않게 얹은 모래주머니
    bag = Cv(w, h)
    dome(bag, 49, 42.4, 5.4, 3.6, [ROCK[2], PAPER[0], PAPER[1], PAPER[2]], seed=7602, rough=0.3)
    bag.rect(48, 38, 3, 2, RED[2])
    over(cv, bag, full=True)
    # 꼬리의 갈라진 자리를 붙인 테이프
    tape = Cv(w, h)
    tape.poly([(43, 21), (46, 20), (49, 28), (46, 30)], IVORY[3]).line([(49, 28), (46, 30)], IVORY[1])
    over(cv, tape)
    return ink(cv)


def lamp(k: int) -> Cv:
    """뼈로 만든 횃불"""
    cv = Cv(20, 46)
    x, y = mesh(20, 46)
    for a, b, r in ((6, 43, 3.6), (14, 43.4, 3.4), (10, 44, 3.4)):
        dome(cv, a, b, r, r * 0.8, [ROCK[1], ROCK[2], ROCK[4], ROCK[5]])
    one = Cv(20, 46)
    half = 1.9 + np.abs(y - 31) / 12 * 0.9
    lay(one, np.clip(np.floor(3.6 - (x - 9.5) / half * 1.8), 0, 5), BONE, (np.abs(x - 9.5) <= half) & (y >= 21) & (y <= 41))
    for a in (6.4, 12.6):
        dome(one, a, 21, 3.4, 3.2, BONE)
    over(cv, one, full=True)
    # 엇맨 작은 뼈와 새끼줄
    one = Cv(20, 46)
    one.line([(4, 32), (15, 28)], BONE[4], 2).line([(4, 33), (15, 29)], BONE[2])
    for a, b in ((2, 32), (3, 34), (15, 27), (16, 29)):
        one.rect(a, b, 2, 2, BONE[4])
    over(cv, one)
    cv.rect(8, 28, 4, 4, FOX[1]).rect(8, 29, 4, 1, FOX[3]).rect(8, 31, 4, 1, LACQ[1]).rect(7, 28, 1, 4, INK).rect(12, 28, 1, 4, INK)
    # 불꽃
    rows = (["....r.......", "....rr......", "...rro...r..", "...rorr..r..", "..rroor.rr..", "..roooorror.", ".rroyyoorror", ".rooyyyooorr", ".royywyyoorr", ".rooywwyyorr", "..royywwyorr", "..rrowwyorr.", "...rroyorr.."],
            [".......r....", "......rr....", "..r..rror...", "..r.rroor...", "..rrrooorr..", ".rorroyoor..", "rroooyyyorr.", "rrooyyyyoor.", "rrooyywyyor.", "rroyywwyoor.", "rroywwyyor..", ".rroywworr..", "..rroyorr..."])[k]
    flame = Cv(12, 13).grid(0, 0, rows, {"r": FIRE[1], "o": FIRE[2], "y": FIRE[3], "w": FIRE[4]})
    put(cv, flame, 4, 5)
    ink(cv)
    return cv.dots([(3, 4), (15, 3)] if k else [(13, 2), (5, 3)], FIRE[3])


def slide() -> Cv:
    """목이 긴 공룡 모양 미끄럼틀. 다리의 디딤대로 올라 꼬리로 내려온다"""
    cv = Cv(66, 58)
    x, y = mesh(66, 58)
    skin = [LACQ[2], FOX[1], BRASS[2], FIRE[3], BRASS[3], FIRE[4]]
    far = [LACQ[1], LACQ[2], FOX[1], FOX[1], FOX[2]]
    for a in (23, 37):
        tube(cv, [(a, 34, 4.6), (a, 54, 4.0)], far, 7800 + a, 0.2)
    # 목과 몸
    one = Cv(66, 58)
    tube(one, smooth([(26, 32, 8.5), (18, 25, 6.4), (13, 16, 4.8), (11, 8, 4.4)], 6), skin, 7801, 0.15)
    dome(one, 29, 32, 14, 10.5, skin, 0.02)
    over(cv, one, full=True)
    for a in (17, 33):
        one = Cv(66, 58)
        tube(one, [(a + 1, 35, 5.4), (a, 46, 4.6), (a, 54, 4.8)], skin, 7803 + a, 0.2)
        over(cv, one)
        for i in (-3, 0, 3):
            cv.rect(a + i, 54, 2, 2, IVORY[3])
    # 머리
    one = Cv(66, 58)
    dome(one, 11.5, 8, 5.6, 5.0, skin, 0.05)
    dome(one, 6.6, 10, 5.0, 3.8, skin, 0.05)
    over(cv, one)
    cv.rect(10, 5, 3, 3, WHITE).rect(10, 6, 2, 2, INK).px(3, 8, INK).line([(3, 12), (7, 12), (9, 11)], LACQ[1])
    cv.rect(11, 10, 3, 1, RED[3])
    # 등의 얼룩과 벗어진 칠
    for a, b, r in ((21, 26, 2.4), (28, 24, 2.0), (15, 17, 1.6), (24, 35, 2.2)):
        lay(cv, x * 0, [FOX[2]], np.hypot(x - a, (y - b) * 1.2) < r)
    cv.rect(36, 40, 3, 2, IVORY[1]).rect(16, 41, 2, 3, IVORY[1])
    # 등에서 꼬리로 흐르는 미끄럼판. 붉은 난간이 양옆에 선다
    a0, a1, a2 = (31, 21), (45, 49), (61, 51)
    bez = lambda t, o: tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * q + t * t * r + o * s for p, q, r, s in zip(a0, a1, a2, (0.35, -0.94)))
    one = Cv(66, 58)
    back = [bez(i / 24, 6) for i in range(25)]
    front = [bez(i / 24, -3) for i in range(25)]
    one.poly([*back, *front[::-1]], STEEL[4])
    one.poly([*[bez(i / 24, 2.4) for i in range(25)], *front[::-1]], STEEL[3])
    for i in range(3, 22, 6):
        one.line([bez(i / 24, 5), bez(i / 24 + 0.06, 0)], WHITE)
    over(cv, one, full=True)
    for pts, c in ((back, (RED[1], RED[2])), (front, (RED[2], RED[3]))):
        one = Cv(66, 58)
        for p, q in zip(pts, pts[1:]):
            one.line([p, q], c[0], 3)
        for p, q in zip(pts, pts[1:]):
            one.line([(p[0], p[1] - 1), (q[0], q[1] - 1)], c[1])
        over(cv, one, full=True)
    # 배에 댄 사다리
    one = Cv(66, 58)
    for a in (22, 30):
        one.rect(a, 19, 2, 37, RED[2]).rect(a, 19, 1, 37, RED[3])
    for b in range(24, 55, 6):
        one.rect(24, b, 6, 2, IVORY[3]).rect(24, b + 1, 6, 1, IVORY[1])
    over(cv, one)
    return ink(cv)


SEAT = (160, 146)


def seat() -> Cv:
    """술래의 나무. 스물여섯 해 동안 세며 그은 금이 줄기를 빼곡히 채웠고, 이마를 대던 자리는 반질반질하다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    crown_back = [(24, 38, 20, 13, -0.15), (52, 26, 26, 15, -0.12), (100, 24, 30, 15, -0.12), (136, 35, 20, 13, -0.18)]
    foliage(cv, crown_back, [PURPLE[0], LEAF[0], LEAF[1], LEAF[1]], 7900, ragged=0.35, cell=(3, 2.6))
    # 뿌리와 가지
    for k, pts in enumerate(([(74, 112, 12), (50, 128, 9), (26, 137, 5), (8, 141, 2)], [(124, 112, 11), (138, 128, 8), (152, 140, 3)], [(72, 60, 9), (52, 44, 6.5), (34, 34, 4), (22, 32, 2)], [(122, 50, 8), (134, 36, 5), (142, 28, 3)])):
        wood(cv, pts, BARK, 7901 + k, 1.0, 0.35, mramp=FERN[:4], edge=INK)
    trunk = Cv(w, h)
    wood(trunk, [(96, 36, 26), (98, 46, 30), (99, 70, 33), (98, 100, 35), (98, 130, 42), (98, 160, 52)], BARK, 7910, 0.75, 0.0)
    arr = np.array(trunk.im)
    arr[y > 137 + 5 * np.sqrt(np.clip(1 - ((x - 98) / 48) ** 2, 0, 1)) - (np.abs(x - 98) > 48) * 40] = 0
    trunk.im = Image.fromarray(arr, "RGBA")
    over(cv, trunk)
    bark = alpha(trunk)
    for k, pts in enumerate(([(80, 118, 1), (76, 128, 6), (66, 138, 6), (54, 143, 2)], [(112, 116, 1), (116, 128, 6), (126, 138, 6), (138, 143, 2)], [(96, 122, 1), (96, 134, 5), (98, 142, 4)])):
        wood(cv, pts, BARK, 7920 + k, 1.0, 0.4, mramp=FERN[:4], edge=HAIR[0])
    # 이마를 대던 자리. 껍질이 닳아 속살이 꿀빛으로 빛난다
    d = np.hypot((x - 115) / 13, (y - 72) / 16) + (fbm(x, y, 5, 7, 7930, 2) - 0.5) * 0.34
    lay(cv, (x * 0.6 + y > 142).astype(float), [HAIR[0], ROCK[4]], (d < 1.16) & bark)
    # 왼쪽 위에 그늘을 두어 볼록한 공이 아니라 오목하게 닳은 자리로 보이게 한다
    grain = fbm(x + np.sin(y / 9) * 1.5, y, 1.7, 12, 7931, 2) - 0.5
    lay(cv, clean(np.clip(np.floor(2.2 + (x - 115) / 13 * 0.7 + (y - 72) / 16 * 0.9 + grain * 2.6 - (d > 0.8) * 0.8), 0, 4)), [DIRT[1], DIRT[2], DIRT[3], DIRT[4], PAPER[2]], d < 1)
    # 반들거리는 빛
    for a, b, ln in ((118, 74, 9), (121, 71, 7), (113, 82, 5), (110, 62, 4)):
        for k in range(ln):
            if d[b + k, a - k // 3] < 0.92:
                cv.px(a - k // 3, b + k, WHITE if 1 < k < ln - 2 else GLOW)
    # 금. 아래에서 위로, 오래된 것부터 새것까지
    free = bark & (d > 1.2)
    r = rng(7940)
    marks = {PAPER[3]: [], PAPER[1]: []}
    for j, b in enumerate(range(36, 102, 10)):
        for i in range(4):
            a = 69 + i * 15 + (j % 2) * 3 + int(r.integers(-1, 2))
            if np.hypot((a + 5 - 115) / 13, (b + 3 - 72) / 16) < 1.45 or a + 12 > 129:
                continue
            marks[PAPER[3] if j < 4 or r.random() < 0.2 else PAPER[1]].append((a, b + int(r.integers(-1, 1)), 5 if r.random() < 0.9 else 3))
    for c, spots in marks.items():
        tallies(cv, spots, 8, c, HAIR[0], free)
    # 술래의 집을 알리는 새끼줄과 붉은 깃발들
    rope = Cv(w, h)
    for i in range(62, 135):
        b = 111 + round(5 * math.sin((i - 62) / 73 * math.pi))
        rope.rect(i, b, 1, 4, PAPER[1]).px(i, b, PAPER[3]).px(i, b + 3, PAPER[0])
        if i % 4 < 2:
            rope.px(i, b + 1 + i % 4, DIRT[2])
    arr = np.array(rope.im)
    arr[~grow(bark, 1)] = 0
    rope.im = Image.fromarray(arr, "RGBA")
    over(cv, rope)
    for a, s in ((70, 0), (84, 1), (106, 1), (121, 0)):
        b = 114 + round(5 * math.sin((a - 62) / 73 * math.pi))
        put(cv, Cv(9, 11).poly([(0, 0), (8, 0), (4 + s, 10)], RED[2]).line([(0, 0), (4 + s, 10)], RED[3]).line([(8, 0), (5 + s, 8)], RED[1]), a, b)
    # 앞으로 드리운 잎
    foliage(cv, [(16, 32, 14, 9, 0), (36, 22, 20, 12, 0.02), (146, 30, 12, 9, -0.04), (62, 15, 22, 12, 0.05), (128, 20, 22, 12, 0), (94, 12, 24, 10, 0.08), (78, 22, 16, 8, 0), (52, 34, 14, 7, -0.05), (110, 25, 15, 7, -0.04), (134, 35, 14, 7, -0.08)], FERN, 7950, ragged=0.35, cell=(2.8, 2.4))
    # 새 금을 그은 돌칼과 세다 만 돌멩이
    for a, b, c in ((30, 141, 3.6), (37, 142, 3.0), (33, 137, 3.0), (43, 142.4, 2.6)):
        one = Cv(w, h)
        dome(one, a, b, c, c * 0.8, [ROCK[2], IVORY[1], IVORY[2], IVORY[3]])
        over(cv, one, full=True)
    clump(cv, 14, 142, 13, FERN, LEAF[0], 5)
    clump(cv, 149, 142, 11, FERN, LEAF[0], 5)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"fern": fern_prop(), "dig": dig(), "cutout": cutout(), "slide": slide(), "seat": seat()}
    out |= {f"volcano{k}": volcano(k) for k in range(2)} | {f"lamp{k}": lamp(k) for k in range(2)}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

SEAM = 104
PEAK = (318, 40)


def sky(cv: Cv) -> None:
    """보랏빛 아침 하늘. 분화구 둘레와 지평선이 밝다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 40, 5, 7001, 3) - 0.5
    glow = np.clip(1 - np.hypot((x - PEAK[0]) / 150, (y - PEAK[1] - 8) / 62), 0, 1)
    lev = 0.4 + y / 48 + glow * 1.7 + n * 1.5
    lay(cv, clean(np.clip(np.floor(lev), 0, 3), 3), [PURPLE[2], PURPLE[3], PURPLE[4], GLOW])
    lay(cv, y * 0, [PURPLE[2]], y < 4)


def volcano_far(cv: Cv) -> None:
    """연기를 뿜는 화산. 왼쪽 비탈이 밝고 용암이 골을 타고 흐른다"""
    x, y = mesh(BW, BH)
    px, py = PEAK
    off = np.abs(x - px)
    rough = (fbm(x, x * 0, 7, 9, 7010, 3) - 0.5) * 8
    line = py + 64 * (1 - np.exp(-np.clip(off - 13, 0, None) / 62)) * 1.16 + rough * np.clip(off / 40, 0.12, 1)
    line = np.where(off < 13, py + 2 - np.abs(off - 11) * 0.10, line)
    m = (y >= line) & (y < SEAM + 6)
    side = x - px
    # 골짜기는 꼭대기에서 부챗살로 퍼진다
    fan = side / (10 + (y - py + 6) * 0.95)
    n = fbm(x, y, 9, 12, 7011, 3) - 0.5
    ribs = np.sin(fan * 9 + n * 4 + 0.6)
    lev = 2.0 - np.sign(side) * np.clip(np.abs(fan) * 2.2, 0, 1) * 0.9 + ribs * 0.75 + n * 1.5 - np.clip((y - 80) / 40, 0, 1) * 0.3
    lay(cv, clean(np.clip(np.floor(lev), 0, 3), 3), [PURPLE[1], ROSE[0], ROSE[0], ROSE[1]], m)
    dark = m & (clean((lev < 0.8).astype(float), 3) > 0)
    lay(cv, x * 0, [LACQ[0]], dark & (y < 74))
    # 용암
    for pts in ([(px - 4, py + 3, 3.4), (px - 9, py + 16, 2.8), (px - 7, py + 28, 2.8), (px - 20, py + 44, 3.0), (px - 24, py + 58, 3.4), (px - 40, py + 74, 3.0)],
                [(px + 5, py + 3, 3.0), (px + 9, py + 14, 2.4), (px + 19, py + 30, 2.2), (px + 21, py + 44, 2.2), (px + 36, py + 62, 2.0)],
                [(px - 8, py + 28, 1.8), (px + 1, py + 42, 1.8), (px + 1, py + 54, 1.6), (px + 8, py + 68, 1.2)]):
        flow = smooth(pts, 8)
        one = Cv(BW, BH)
        tube(one, [(a, b, c + 1.4) for a, b, c in flow], [FIRE[0], FIRE[1]], 7012, 0.4)
        tube(one, flow, [FIRE[1], FIRE[2], FIRE[3], FIRE[4]], 7013, 0.8)
        arr = np.array(one.im)
        arr[~m] = 0
        cv.paste(Image.fromarray(arr, "RGBA"), 0, 0)
    d = np.hypot((x - px) / 13, (y - py - 1) / 3.2)
    lay(cv, np.clip(np.floor(3.9 - d * 3), 0, 3), [FIRE[1], FIRE[2], FIRE[3], FIRE[4]], d < 1)


def smoke(cv: Cv) -> None:
    """분화구에서 솟아 하늘을 덮는 연기. 아랫배가 용암빛으로 달아올랐다"""
    px, py = PEAK
    g = rng(7020)
    x, y = mesh(BW, BH)
    blobs = []
    # 바람에 오른쪽으로 눕는 한 줄기로 이어야 흩어진 바위로 보이지 않는다
    for a, b, q in ((0, -3, 7), (-3, -8, 9), (6, -11, 10), (0, -15, 11), (14, -18, 12), (3, -21, 12), (24, -21, 13), (12, -25, 12), (36, -23, 12), (48, -22, 12), (60, -24, 11), (72, -22, 10), (84, -24, 9), (96, -23, 7.5), (108, -24, 6), (118, -23, 4.5), (127, -24, 3)):
        blobs.append((px + a + g.uniform(-2, 2), py + b, q * 1.25, q * 0.80, 0))
    one = Cv(BW, BH)
    foliage(one, blobs[::-1], [PURPLE[1], PURPLE[1], ROSE[0], ROSE[0], ROSE[1]], 7021, ragged=0.12, cell=(7, 5), rough=0.22)
    m = alpha(one)
    cv.paste(one, 0, 0)
    # 달아오른 아랫면
    under = m & ~np.roll(m, -3, 0)
    heat = np.hypot(x - px, (y - py) * 1.4)
    lay(cv, clean(np.clip(np.floor(3 - heat / 21), 0, 2)), [ROSE[1], RED[3], FIRE[3]], under & (heat < 62))
    low = m & (heat < 26 + (fbm(x, y, 5, 4, 7022, 2) - 0.5) * 26) & ~under
    lay(cv, x * 0, [RED[3]], low & (heat < 13))
    lay(cv, y * 0, [PURPLE[2]], y < 2)


def treefern(cv: Cv, x: float, foot: float, tall: float, ramp: Sequence[str], bark: Sequence[str], n: int = 7, edge: str | None = None, sway: float = 0) -> None:
    """나무고사리 한 그루. 꼭대기에서 잎이 우산살로 벌어진다"""
    top = foot - tall
    r = max(1.0, tall * 0.045)
    if r < 1.6:
        cv.rect(round(x - r), round(top), max(1, round(r * 2)), round(tall), bark[0])
    else:
        scaly(cv, x, top, foot, r, r * 1.35, bark, sway, size=4)
    reach = tall * 0.42
    for k in sorted(range(n), key=lambda k: abs(k - (n - 1) / 2) % 2):
        a = (k / (n - 1) - 0.5) * 2
        frond(cv, (x, top + 1), (x + a * reach * 0.7, top - reach * (0.62 - abs(a) * 0.18)), (x + a * reach, top + reach * (abs(a) ** 1.5 * 0.75 - 0.22)), max(1.4, reach * 0.24), ramp, edge)


def fog(cv: Cv, low: float, high: float, c: str, seed: int, thick: float = 0.5) -> None:
    """숲의 발치를 가리는 안개. 반투명 대신 가로로 누운 조각으로 풀린다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 26, 3.2, seed, 3)
    t = np.clip((y - high) / (low - high), 0, 1)
    lay(cv, x * 0, [c], clean((n < t * thick * 1.7).astype(float), 3).astype(bool) & (y >= high) & (y <= low))


def far_woods(cv: Cv) -> None:
    """겹겹의 고사리 숲. 뒤로 갈수록 보랏빛 안개에 잠긴다"""
    g = rng(7030)
    for a in np.arange(-6, BW + 16, 21):
        a += g.uniform(-6, 6)
        if 250 < a < 384 and g.random() < 0.55:
            continue
        treefern(cv, a, 104, g.uniform(26, 40), [PURPLE[1], PURPLE[1], PURPLE[2], PURPLE[2], PURPLE[3]], [PURPLE[1]], 7)
    fog(cv, 100, 76, PURPLE[3], 7031)
    for a in np.arange(-4, BW + 24, 34):
        a += g.uniform(-8, 8)
        if 120 < a < 226 or 276 < a < 352:
            continue
        # 양옆으로 갈수록 우람하다
        big = np.clip((abs(a - 250) - 90) / 130, 0, 1)
        treefern(cv, a, 107, g.uniform(42, 56) + 34 * big, [TEAL[0], TEAL[0], TEAL[1], TEAL[1], TEAL[2]], [PURPLE[1], TEAL[0], TEAL[1]], 9)
    for a in (-4, 32, 66, 94, 378, 408, 446, 482):
        clump(cv, a, 108, g.uniform(26, 36), [TEAL[0], TEAL[0], LEAF[1], TEAL[1], LEAF[3]], TEAL[0], 7)
    fog(cv, 108, 88, PURPLE[3], 7032, 0.42)
    # 숲 앞의 덤불. 싸우는 땅과 만나는 자리를 덮는다
    for a in np.arange(-6, BW + 16, 13):
        a += g.uniform(-3, 3)
        s = g.uniform(9, 14) * (0.62 if 110 < a < 370 else 1)
        clump(cv, a, 108 + g.uniform(-1, 1), s, [LEAF[0], LEAF[0], LEAF[1], LEAF[2], LEAF[3]], LEAF[0], 5)


TYRANT = [WATER[0], WATER[1], WATER[2], WATER[3], WATER[4]]


def spike(cv: Cv, x: float, y: float, dx: float, dy: float, w: float) -> None:
    """등을 따라 선 주황 가시"""
    ln = math.hypot(dx, dy)
    nx, ny = -dy / ln * w, dx / ln * w
    one = Cv(cv.w, cv.h)
    one.poly([(x - nx, y - ny), (x + nx, y + ny), (x + dx, y + dy)], FOX[2])
    one.line([(x - nx, y - ny), (x + dx, y + dy)], FOX[3] if nx > 0 or ny > 0 else FOX[1])
    over(cv, one, full=True)


def tyrant(cv: Cv) -> None:
    """부채로 눈을 가리고 세는 폭군 도마뱀의 뒷모습. 72x64에 그리며 오른쪽을 본다"""
    x, y = mesh(cv.w, cv.h)
    # 꼬리
    one = Cv(cv.w, cv.h)
    tail = smooth([(28, 46, 9), (17, 53, 7), (8, 51, 4.4), (4, 42, 2.6), (5, 34, 1)], 6)
    tube(one, tail, TYRANT, 7040, 0.25)
    lay(one, x * 0, [PAPER[3]], alpha(one) & (y > 53) & (x < 24))
    for a, b in ((14, 48), (9, 45), (19, 50)):
        one.line([(a - 2, b), (a, b + 6)], WATER[1])
    over(cv, one, full=True)
    for a, b, p, q in ((8, 37, 3, -4), (11, 43, 2, -5), (17, 45, 0, -5)):
        spike(cv, a, b, p, q, 2)
    # 먼 다리
    one = Cv(cv.w, cv.h)
    tube(one, [(38, 44, 6), (40, 54, 4), (41, 58, 3)], TYRANT[:3], 7041, 0.2)
    one.rect(38, 58, 9, 3, WATER[1]).rect(44, 60, 3, 1, IVORY[3])
    over(cv, one, full=True)
    for a, b, p, q in ((18, 34, -6, -2), (20, 28, -6, -3), (24, 22, -5, -4)):
        spike(cv, a, b, p, q, 2.4)
    # 몸통과 배
    one = Cv(cv.w, cv.h)
    tube(one, smooth([(29, 46, 11), (31, 36, 11), (38, 24, 8.5), (43, 15, 8)], 6), TYRANT, 7042, 0.2)
    lay(one, (x > 42).astype(float), [PAPER[3], PAPER[2]], alpha(one) & (x - 38 > (46 - y) * 0.10 + 1) & (y > 33) & (y < 54))
    over(cv, one, full=True)
    # 머리와 긴 주둥이
    for a, b, p, q in ((36, 10, -5, -4), (39, 6, -3, -6), (44, 4, 0, -5)):
        spike(cv, a, b, p, q, 2.2)
    one = Cv(cv.w, cv.h)
    one.poly([(42, 21), (64, 22), (66, 25), (62, 28), (46, 28), (41, 25)], PAPER[3]).line([(46, 28), (62, 28)], PAPER[0])
    over(cv, one, full=True)
    one = Cv(cv.w, cv.h)
    dome(one, 45, 14, 10, 9.4, TYRANT, 0.05)
    dome(one, 58, 17, 11.5, 6.4, TYRANT, 0.05)
    over(cv, one, full=True)
    cv.px(66, 14, INK).line([(44, 22), (68, 22)], INK)
    for a in (50, 55, 60, 65):
        cv.rect(a, 22, 2, 2, WHITE).px(a, 24, WHITE)
    cv.rect(43, 17, 4, 2, ROSE[1])
    # 보자기
    one = Cv(cv.w, cv.h)
    one.poly([(28, 22), (35, 20), (47, 29), (46, 34), (24, 35)], RED[2]).poly([(28, 22), (35, 20), (36, 23), (27, 28)], RED[3]).line([(24, 35), (46, 34)], RED[1], 2)
    one.rect(33, 26, 4, 4, BRASS[2])
    over(cv, one, full=True)
    # 가까운 다리
    one = Cv(cv.w, cv.h)
    dome(one, 28, 46, 9.6, 9.6, TYRANT, 0.03)
    over(cv, one, full=True)
    one = Cv(cv.w, cv.h)
    one.rect(24, 54, 7, 5, WATER[2]).rect(23, 58, 12, 3, WATER[2]).rect(23, 58, 9, 1, WATER[3]).rect(32, 60, 4, 1, IVORY[3])
    over(cv, one, full=True)
    # 짧은 팔과 손바닥을 그린 부채 둘
    for a, b, hx in ((61, 11, 46), (50, 10, 43)):
        one = Cv(cv.w, cv.h)
        one.line([(hx, 37), (a, b)], RAW[4], 2)
        over(cv, one, full=True)
        one = Cv(cv.w, cv.h)
        d = np.hypot(x - a, y - b)
        lay(one, (d < 6.8).astype(float), [RED[2], WHITE], d < 8.2)
        # 손가락 사이가 벌어져야 눈동자가 아니라 손바닥으로 보인다
        one.grid(a - 4, b - 5, ["...r.r...", ".r.r.r.r.", ".r.r.r.r.", ".r.r.r.r.", ".rrrrrrr.", "r.rrrrrr.", "rrrrrrrr.", "..rrrrr..", "..rrrr..."], {"r": ROSE[1]})
        over(cv, one, full=True)
    one = Cv(cv.w, cv.h)
    one.line([(37, 36), (44, 38)], WATER[3], 3).rect(43, 35, 4, 4, WATER[2]).rect(46, 36, 2, 1, IVORY[3])
    over(cv, one, full=True)


def seeker(cv: Cv) -> None:
    """술래의 나무와 거기 기대어 세는 왕"""
    cx = 214
    one = Cv(BW, BH)
    foliage(one, [(cx - 40, 27, 24, 13, -0.1), (cx + 34, 29, 22, 13, -0.14), (cx - 4, 21, 36, 14, -0.1)], [LEAF[0], LEAF[0], LEAF[1], LEAF[1]], 7050, ragged=0.35, cell=(3, 2.6))
    for k, pts in enumerate(([(cx - 8, 92, 7), (cx - 26, 106, 5), (cx - 44, 111, 2)], [(cx + 10, 92, 7), (cx + 28, 105, 5), (cx + 46, 110, 2)], [(cx - 8, 46, 5), (cx - 26, 32, 3.4), (cx - 38, 26, 2)], [(cx + 10, 44, 5), (cx + 24, 32, 3.2), (cx + 34, 26, 2)])):
        wood(one, pts, BARK, 7051 + k, 1.0, 0.35, mramp=FERN[:4], edge=INK)
    trunk = Cv(BW, BH)
    wood(trunk, [(cx, 24, 13), (cx, 44, 15), (cx + 1, 74, 16.5), (cx, 96, 20), (cx, 118, 27)], BARK, 7055, 0.8)
    x, y = mesh(BW, BH)
    # 화산 쪽 옆구리에 붉은빛이 앉는다
    side = alpha(trunk) & (y > 34) & (x > cx)
    torn = fbm(x, y, 2.4, 5, 7057, 2)
    lay(trunk, x * 0, [ROSE[0]], alpha(trunk) & (x > cx) & ~np.roll(side, -4, 1) & side & (torn > 0.42))
    lay(trunk, x * 0, [ROSE[1]], side & ~np.roll(side, -1, 1) & (torn > 0.40))
    arr = np.array(trunk.im)
    arr[y > 108 + 4 * np.sqrt(np.clip(1 - ((x - cx) / 26) ** 2, 0, 1))] = 0
    trunk.im = Image.fromarray(arr, "RGBA")
    over(one, trunk)
    bark = alpha(trunk)
    over(cv, one, INK, True)
    marks = [(cx - 13 + i * 14, b + (i * 3) % 4, 5) for b in (38, 78, 87, 96) for i in range(2)] + [(cx + 2, 49, 5), (cx + 4, 58, 5), (cx + 1, 68, 5)]
    tallies(cv, marks, 7, PAPER[3], HAIR[0], bark)
    foliage(cv, [(cx - 50, 30, 15, 9, 0), (cx + 47, 30, 14, 9, -0.05), (cx - 32, 21, 20, 11, 0.02), (cx + 30, 21, 20, 11, -0.02), (cx - 2, 14, 24, 10, 0.06), (cx - 16, 18, 15, 8, 0.03), (cx + 13, 22, 14, 7, 0), (cx - 22, 32, 13, 6, -0.05), (cx + 20, 32, 12, 6, -0.08)], FERN, 7056, ragged=0.35, cell=(2.8, 2.4))
    lay(cv, y * 0, [PURPLE[2]], y < 2)
    cv.oval(cx - 82, 106, 60, 8, LEAF[1])
    within(cv, cx - 82, 48, 76, 66, tyrant)


def ply_tree(cv: Cv, x: int, foot: int, s: float, seed: int, half: bool = False) -> None:
    """합판에 그린 나무. 두께와 받침 각목, 못이 보인다. half면 오른쪽을 칠하다 말아 연필 선만 있다"""
    w, h = round(s * 1.7), round(s) + 6
    one = Cv(w, h)
    u, v = mesh(w, h)
    cx, base = s * 0.62, h - 4
    crown = np.minimum(np.minimum(np.hypot((u - cx) / (s * 0.36), (v - s * 0.34) / (s * 0.29)), np.hypot((u - cx + s * 0.27) / (s * 0.24), (v - s * 0.45) / (s * 0.17))), np.hypot((u - cx - s * 0.25) / (s * 0.24), (v - s * 0.42) / (s * 0.18))) < 1
    crown &= v > 2
    trunk = (np.abs(u - cx) < s * 0.085 + np.clip(v - base + s * 0.14, 0, 99) * 0.3) & (v > s * 0.4) & (v < base)
    board = crown | trunk
    t = max(2, round(s * 0.045))
    # 받침대: 비스듬한 각목과 바닥의 긴 발
    b = max(2.4, s * 0.06)
    plank(one, (cx + s * 0.05, base - 1), (cx + s * 0.60, base - 1), b, edge=INK)
    plank(one, (cx + s * 0.06, s * 0.50), (cx + s * 0.52, base - 1), b, edge=INK)
    plank(one, (cx + s * 0.10, base - s * 0.20), (cx + s * 0.40, base - s * 0.20), b * 0.8, edge=INK)
    side = np.zeros_like(board)
    for k in range(1, t + 1):
        side |= np.roll(board, k, 1)
    lay(one, u * 0, [INK], rim(board | side))
    lay(one, (v > s * 0.5).astype(float), [RAW[4], RAW[2]], side & ~board)
    n = fbm(u, v, 6, 1.6, seed, 2) - 0.5
    lay(one, clean((n + (v - s * 0.35) / s > 0.10).astype(float), 2), [LEAF[4], LEAF[3]], crown)
    lay(one, (u > cx).astype(float), [LACQ[4], LACQ[3]], trunk & ~crown)
    # 붓으로 툭툭 그린 잎 무늬
    g = rng(seed)
    pen = Cv(w, h)
    for _ in range(round(s * 0.35)):
        a, c = int(g.integers(3, w - 4)), int(g.integers(4, round(s * 0.62)))
        pen.line([(a, c + 2), (a + 2, c), (a + 4, c + 2)], LEAF[2])
    arr = np.array(pen.im)
    arr[~crown] = 0
    one.paste(Image.fromarray(arr, "RGBA"), 0, 0)
    if half:
        bare = crown & (u - cx + n * 9 > s * 0.02 - (v - s * 0.3) * 0.4)
        lay(one, clean((n > 0.12).astype(float), 1), [PAPER[3], PAPER[2]], bare)
        pen = Cv(w, h)
        for a in range(0, w, 6):
            pen.line([(a, 0), (a, h)], IVORY[2])
        for a in range(0, h, 6):
            pen.line([(0, a), (w, a)], IVORY[2])
        for k in range(5):
            a, c = cx + s * (0.12 + 0.10 * (k % 3)), s * (0.16 + 0.09 * k)
            pen.line([(a, c + 5), (a + 4, c), (a + 9, c + 4), (a + 7, c + 8)], PENCIL)
        arr = np.array(pen.im)
        arr[~bare | rim(~bare)] = 0
        one.paste(Image.fromarray(arr, "RGBA"), 0, 0)
        # 붙여 둔 테이프
        tp = Cv(w, h)
        for da, dc in ((0, 0), (-0.22, 0.20)):
            q = [(cx + s * (a + da), s * (c + dc)) for a, c in ((0.20, 0.27), (0.38, 0.20), (0.40, 0.26), (0.22, 0.33))]
            tp.poly(q, IVORY[3]).line([q[2], q[3]], IVORY[1])
        over(one, tp, IVORY[0], True)
    for a, c in ((cx - s * 0.02, s * 0.60), (cx, base - s * 0.22), (cx + s * 0.02, s * 0.46)):
        one.px(round(a), round(c), STEEL[4]).px(round(a) + 1, round(c), STEEL[0]).px(round(a), round(c) + 1, STEEL[0])
    paste_in(cv, one, round(x - cx), foot - base)


def hiders(cv: Cv) -> None:
    """숨은 아이들. 몸은 가렸지만 꼬리와 볏이 다 보인다"""
    # 갈퀴발톱: 합판 나무 뒤로 꼬리와 깃이 나왔다
    one = Cv(BW, BH)
    tube(one, smooth([(96, 100, 5), (84, 97, 3.8), (74, 90, 2.6), (68, 82, 1.4)], 6), [LACQ[2], FOX[1], FOX[2], FOX[3]], 7060, 0.2)
    over(cv, one, INK, True)
    for a, b, p, q in ((69, 82, -4, -7), (70, 83, -8, -3), (71, 85, 1, -8)):
        one = Cv(BW, BH)
        one.line([(a, b), (a + p, b + q)], TEAL[2], 3).line([(a, b), (a + p, b + q)], TEAL[3])
        over(cv, one, INK, True)
    ply_tree(cv, 104, 112, 50, 7061)
    # 망치 꼬리: 덤불 위로 번쩍 들렸다
    one = Cv(BW, BH)
    tube(one, smooth([(270, 106, 4), (276, 94, 3.4), (272, 84, 2.8), (265, 78, 2.4)], 6), [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]], 7062, 0.2)
    over(cv, one, INK, True)
    put(cv, Cv(13, 15).grid(0, 0, ["hhhhhhhhhhmmd", "hwwwwwwwwmmmd", "mmmmmmmmmmmdd", "ddddddddddddd", "..hhmmmmmdd..", "..hhmmmmmdd..", "..hhmmmmmdd..", "..hhmmmmmdd..", "..hhmmmmmdd..", "..hhmmmmmdd..", "hhhhhhhhhhmmd", "hwwwwwwwwmmmd", "mmmmmmmmmmmdd", "ddddddddddddd", "............."],
                              {"h": STEEL[4], "w": WHITE, "m": STEEL[3], "d": STEEL[1]}), 256, 64)
    clump(cv, 268, 111, 15, FERN, LEAF[0], 7)
    # 볏공룡: 붉은 나팔 볏과 두 눈이 덤불 위로 솟았다
    one = Cv(BW, BH)
    tube(one, smooth([(312, 102, 5), (313, 92, 4.4), (319, 86, 4), (327, 87, 4.4), (330, 93, 5)], 6), [LACQ[2], RED[2], RED[3], FOX[3]], 7063, 0.2)
    dome(one, 308, 98, 8, 7, [LACQ[4], FOX[2], BRASS[3], FIRE[4]])
    over(cv, one, INK, True)
    cv.oval(326, 91, 8, 6, INK).oval(327, 92, 6, 4, LACQ[0])
    for a in (302, 308):
        cv.rect(a - 1, 93, 6, 6, INK).rect(a, 94, 4, 4, WHITE).rect(a, 95, 2, 2, INK)
    clump(cv, 314, 111, 13, FERN, LEAF[0], 7)
    # 익룡: 제 몸보다 가는 나무 뒤에 서서 두 날개가 다 나왔다
    one, cx = Cv(BW, BH), 366
    for way in (-1, 1):
        # 날개막의 아랫단은 부챗살마다 파인다
        one.poly([(cx, 86), (cx + way * 12, 80), (cx + way * 23, 87), (cx + way * 21, 104), (cx + way * 17, 98), (cx + way * 13, 106), (cx + way * 8, 100), (cx, 106)], IVORY[3] if way < 0 else IVORY[2])
        one.line([(cx + way * 12, 82), (cx + way * 13, 104)], ROSE[2]).line([(cx + way * 14, 82), (cx + way * 21, 102)], ROSE[2])
        one.line([(cx, 86), (cx + way * 12, 80), (cx + way * 23, 87)], BLUE[2], 3).line([(cx, 85), (cx + way * 12, 79), (cx + way * 23, 86)], BLUE[3])
    over(cv, one, INK, True)
    one = Cv(BW, BH)
    one.poly([(cx + 3, 71), (cx + 19, 66), (cx + 5, 78)], RED[2]).line([(cx + 3, 71), (cx + 19, 66)], RED[3])
    dome(one, cx, 76, 7.4, 6.4, [BLUE[1], BLUE[2], BLUE[3], BLUE[4]])
    one.poly([(cx - 5, 75), (cx - 23, 82), (cx - 5, 82)], FIRE[3]).line([(cx - 5, 76), (cx - 22, 82)], FIRE[4])
    over(cv, one, INK, True)
    for a in (cx - 7, cx + 3):
        cv.rect(a, 72, 5, 5, INK).rect(a + 1, 73, 3, 3, WHITE).px(a + 2, 74, INK)
    treefern(cv, cx, 111, 58, FERN, [ROCK[1], ROCK[2], ROCK[3], ROCK[4]], 7, LEAF[0])


def ground(cv: Cv) -> None:
    """이끼 낀 젖은 땅. 가운데는 밝기가 같은 두 빛깔만 쓴다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    side = np.clip(np.hypot((x - 240) / 250, (y - 172) / 98), 0, 1.4)
    seam = SEAM + 1 + np.round(fbm(x, x * 0, 6, 9, 7070, 2) * 3)
    where = y >= seam
    n = fbm(u, v, 22, 5, 7071, 3) - 0.5
    lev = clean(np.clip(np.floor(3.2 + n * (0.5 + side * 2.2) - np.clip(side - 0.70, 0, 1) * 4.6), 0, 2), 3)
    lay(cv, lev, [LEAF[1], LEAF[2], MOSSY], where)
    # 아이들이 뛰놀아 이끼가 벗겨진 마당. 흩어진 얼룩이 아니라 가운데 한 자리로 모아야 위장 무늬로 보이지 않는다
    wear = 1.0 - ((x - 236) / 196) ** 2 - ((y - 178) / 50) ** 2 + (fbm(u, v, 22, 3.4, 7072, 3) - 0.5) * 1.0 + (fbm(x, y, 26, 3.4, 7075, 3) - 0.5) * 0.9
    lay(cv, x * 0, [GRASS[4]], where & (lev == 2) & (clean((wear > 0.10).astype(float), 3) > 0))
    worn = clean((wear > 0.34).astype(float), 3) > 0
    lay(cv, x * 0, [SOIL], where & (lev == 2) & worn)
    # 마당에 남은 옅은 이끼 결
    lay(cv, x * 0, [GRASS[4]], worn & (clean((fbm(u, v, 24, 2.2, 7076, 3) > 0.62).astype(float), 3) > 0))
    lay(cv, x * 0, [HAIR[3]], worn & (clean((fbm(u, v, 20, 1.8, 7077, 3) > 0.66).astype(float), 3) > 0))
    # 화산 쪽에서 드리운 붉은빛과 안개. 땅의 위쪽 끝에만 눕는다
    streak = fbm(u, v, 30, 1.6, 7073, 3)
    near = np.clip((126 - y) / 20, 0, 1) * np.clip(1 - np.abs(x - 300) / 150, 0, 1)
    lay(cv, x * 0, [LACQ[4]], where & (clean((streak < near * 0.62).astype(float), 3) > 0))
    g = rng(7074)
    for _ in range(330):
        a, b = int(g.integers(2, BW - 8)), int(g.integers(112, BH - 5))
        mid = 70 < a < 410
        if mid and g.random() < 0.72:
            continue
        if g.random() < 0.6:
            cv.grid(a, b, SPRIGS[int(g.integers(4))], {"l": GRASS[4] if mid else LEAF[3], "m": GRASS[3] if mid else LEAF[2], "d": GRASS[3] if mid else LEAF[1]})
        else:
            cv.rect(a, b, int(g.integers(3, 6)), 1, HAIR[3] if mid else ROCK[2])
    # 왕이 나무까지 걸어온 발자국과 양옆의 물 고인 발자국
    for a, b, s, wet in ((76, 166, 16, 1), (100, 144, 13, 0), (124, 130, 10, 0), (70, 206, 21, 1), (404, 172, 16, 1)):
        toes(cv, a, b, s * 1.5, -0.95 if a < 200 else -2.1, PUDDLE if wet else (GRASS[3], GRASS[2], GRASS[2]), 0.72)


def frame(cv: Cv) -> None:
    """양옆의 가까운 나무. 왼쪽은 아름드리 소철, 오른쪽은 칠하다 만 합판 나무다"""
    one = Cv(BW, BH)
    scaly(one, 14, 20, 146, 13, 17, [ROCK[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]], size=9, flare=5)
    over(cv, one, INK, True)
    for a, b, up in ((52, 62, 20), (70, 40, 4), (62, 18, 6), (34, 78, 40), (-20, 40, 10), (-10, 70, 30)):
        frond(cv, (14, 24), (14 + (a - 14) * 0.6, up), (a, b), 9, FERN, LEAF[0], 2.4)
    for a, b, s in ((30, 150, 15), (4, 154, 20)):
        clump(cv, a, b, s, FERN, LEAF[0], 7)
    ply_tree(cv, 428, 146, 88, 7081, half=True)


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    volcano_far(cv)
    smoke(cv)
    far_woods(cv)
    ground(cv)
    hiders(cv)
    seeker(cv)
    frame(cv)
    for one, px, py in ((lamp(1), 40, 110), (dig(), 2, 170), (fern_prop(), -12, 202), (fern_prop(), 26, 208), (volcano(1), 430, 137), (cutout(), 418, 189), (fern_prop(), 384, 214)):
        cv.oval(px, py + one.h - 4, one.w, 6, LEAF[0])
        paste_in(cv, one, px, py)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]


def mob(k: int, col: int = 0) -> Image.Image:
    return cell(f"mobs_{ID}.png", col, k % 4, 48, 48)


def lord(row: int = 0) -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리. 0번 줄은 등을 돌리고 세는 모습"""
    box = json.loads((SHEETS / "boss_tyrant.json").read_text(encoding="utf-8"))
    return cell("boss_tyrant.png", 0, row, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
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
    things = [(ps[f"{ID}_{n}"].im, i, j) for n, i, j in (
        ("seat", 11, 3), ("lamp0", 5, 2), ("lamp1", 15, 5), ("fern", 3, 7), ("dig", 5, 4), ("slide", 15, 8), ("cutout", 4, 5), ("volcano0", 7, 3), ("fern", 16, 6),
        ("volcano1", 12, 9), ("cutout", 13, 10), ("slide", 5, 9), ("lamp0", 3, 8), ("lamp1", 11, 10), ("dig", 7, 10))]
    things.append((chest(False).im, 11, 7))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 5), (9, 7), (6, 6), (7, 8)))]
    things += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (15, 9), (12, 8), (4, 7)))]
    boss, ox, oy = lord()
    if king:
        things.append((boss, 11, 4))
    for im, i, j in sorted(things, key=lambda q: q[2]):
        px, py = i * T + 12, (j + 2) * T + 21
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        elif im is boss:
            shade_oval(cv, px, py, 60, 12)
            paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
            continue
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(back: Cv, king: bool) -> Cv:
    """king이면 왕과 몹 셋, 아니면 몹 다섯"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), 32, 61, px, py) for k, (px, py) in enumerate(((198, 176), (196, 226), (132, 138), (128, 206)))]
    if king:
        who.append((*lord(1), 340, 200))
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((262, 150), (254, 196), (268, 230)))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2)) for i in range(n)}
PROP_SIZES = {"fern": (46, 42), "volcano0": (50, 50), "volcano1": (50, 50), "dig": (56, 32), "cutout": (58, 50), "lamp0": (20, 46), "lamp1": (20, 46), "slide": (66, 58), "seat": SEAT}


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥과 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 9), rng(7950)
    for j in range(9):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 15 else f"{ID}_top{r.integers(2)}"], i * T, j * T)
    return cv


def gather(out: Path, names: list[str]) -> None:
    """미리보기를 두 줄로 모아 한 장(all.png)에 담는다"""
    ims = [Image.open(out / f"{n}.png") for n in names]
    cols = [ims[:len(ims) // 2], ims[len(ims) // 2:]]
    big = Image.new("RGB", (sum(max(i.width for i in c) + 12 for c in cols), max(sum(i.height + 12 for i in c) for c in cols)), rgba(NIGHT[0])[:3])
    x = 0
    for c in cols:
        y = 0
        for im in c:
            big.paste(im, (x, y))
            y += im.height + 12
        x += max(i.width for i in c) + 12
    big.save(out / "all.png")


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 5, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=SOIL)
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_seat.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(plain_field(ts).im, out / "field.png", 2)
        gather(out, ["map", "map_seat", "tiles", "battle", "battle_king", "props"])
    if set(ts) != TILE_NAMES:
        raise ValueError(f"타일 이름이 규격과 다름: {set(ts) ^ TILE_NAMES}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"{ID}_{k}": v for k, v in PROP_SIZES.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError(f"bg_{ID}: 빈 픽셀 또는 크기 오류")
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    for im, n in ((tim, f"tiles_{ID}"), (pim, f"props_{ID}"), (back.im, f"bg_{ID}")):
        check(im, n)
    flat_top(back, f"bg_{ID}")
    save(tim, f"tiles_{ID}.png", tpos)
    save(pim, f"props_{ID}.png", ppos)
    save(back.im, f"bg_{ID}.png")


if __name__ == "__main__":
    main()
