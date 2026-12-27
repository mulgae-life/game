"""갈대밭(reedbed)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_reedbed.py [미리보기 폴더]
- 출력: public/assets/의 tiles_reedbed·props_reedbed(png, json)와 bg_reedbed.png
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 싸움을 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image, ImageOps

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, save
from place_pinepass import braid, over, strewn
from region_goblin import shade_oval
from region_haunt import ball, turned
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ink, lay, mesh, paste_in, rng, spots, tube, vnoise

DIRT, ROCK, HAIR = PAL["dirt"], PAL["rock"], PAL["hair"]
STEEL, IVORY, PAPER, TEAL, LACQ = PAL["steel"], PAL["ivory"], PAL["paper"], PAL["teal"], PAL["lacquer"]
BRASS, RED, FOX, FIRE, NIGHT = PAL["brass"], PAL["red"], PAL["fox"], PAL["fire"], PAL["night"]
BLUE, WATER = PAL["blue"], PAL["water"]

ID = "reedbed"
SEAT = (158, 146)
Pt = tuple[float, float]

# 어두운 색에서 밝은 색 순서
SILVER = (STEEL[2], STEEL[3], IVORY[3])  # 달빛을 받은 이삭
DUSK = (NIGHT[2], NIGHT[3], NIGHT[4])  # 그늘에 든 이삭
HUSK = (ROCK[4], IVORY[2], IVORY[3])  # 가까이서 본 이삭
STALK = (ROCK[2], ROCK[4], PAPER[2])  # 마른 대
BLADE = (NIGHT[2], NIGHT[3], NIGHT[4])  # 푸른 잎
THATCH = [NIGHT[2], STEEL[0], ROCK[3], ROCK[4], ROCK[5], IVORY[2]]
WOOD = [HAIR[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4], ROCK[5]]
STONE = [STEEL[0], STEEL[1], IVORY[0], STEEL[2], IVORY[1], IVORY[2]]
STRAW = [DIRT[0], ROCK[2], ROCK[4], PAPER[1], PAPER[2], PAPER[3]]
MUD = STEEL[1]


# ---------------------------------------------------------------- 공통 부품

def like(cv: Cv) -> Cv:
    return Cv(cv.w, cv.h)


def bend(p0: Pt, p1: Pt, p2: Pt, t: float) -> tuple[float, float, float, float]:
    """이차 곡선 위의 점과 나아가는 방향"""
    u = 1 - t
    x, y = u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0], u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]
    dx, dy = u * (p1[0] - p0[0]) + t * (p2[0] - p1[0]), u * (p1[1] - p0[1]) + t * (p2[1] - p1[1])
    ln = math.hypot(dx, dy) or 1
    return x, y, dx / ln, dy / ln


def blade(cv: Cv, p0: Pt, p1: Pt, p2: Pt, fat: float, cols: Sequence[str]) -> None:
    """갈댓잎. 밑동에서 조금 지난 곳이 가장 넓고 끝으로 갈수록 뾰족하다. 굵기가 고르면 촉수로 보인다"""
    n = round((math.hypot(p1[0] - p0[0], p1[1] - p0[1]) + math.hypot(p2[0] - p1[0], p2[1] - p1[1])) * 1.6) + 2
    for i in range(n + 1):
        t = i / n
        x, y, dx, dy = bend(p0, p1, p2, t)
        half = fat * min(1.0, 0.45 + t * 2.4) * (1 - t) ** 0.75
        # 잎의 위쪽이 달을 본다
        nx, ny = (dy, -dx) if -dx <= 0 else (-dy, dx)
        for k in range(-round(half * 2), round(half * 2) + 1):
            q = k / 2
            cv.px(round(x + nx * q), round(y + ny * q), cols[2] if q > half * 0.3 else cols[1] if q > -half * 0.5 else cols[0])


def plume(cv: Cv, x: float, y: float, ln: float, way: int, cols: Sequence[str], fat: float = 0.27, lean: float = 0.12, droop: float = 1.7) -> None:
    """갈대 이삭. way 쪽으로 고개를 숙이고 가는 털이 흘러내린다. cols는 어두운 색부터"""
    px, py, ang, n = float(x), float(y), lean, max(3, round(ln * 2))
    for i in range(n):
        t = i / (n - 1)
        hair = 0.7 + ln * fat * math.sin(math.pi * min(1.0, 0.14 + 0.88 * t)) * (1.0, 0.55, 1.15, 0.65)[i // 2 % 4]
        for k in range(round(hair), -1, -1):
            u = k / hair
            cv.px(round(px + way * k * 0.5), round(py + k * 0.85), cols[2] if u < 0.38 else cols[1] if u < 0.74 else cols[0])
        px, py = px + way * 0.5 * math.sin(ang), py - 0.5 * math.cos(ang)
        ang += droop / n


def stalk(cv: Cv, x: float, foot: float, h: float, lean: float, seed: int, ln: float, way: int = 1, ears: Sequence[str] = SILVER, cane: Sequence[str] = STALK, leafs: Sequence[str] = BLADE,
          wide: int = 1, leaves: int = 2, reach: float = 0.3, fat: float = 1.0, dry: Sequence[str] = (ROCK[2], ROCK[3], ROCK[4])) -> None:
    """갈대 한 대. 마디진 대, 처진 잎, 이삭"""
    r = rng(seed, 77)
    p0, p1, p2 = (x, foot), (x + lean * 0.15, foot - h * 0.55), (x + lean, foot - h)
    side = 1 if r.random() < 0.5 else -1
    for k in range(leaves):
        t = 0.28 + 0.5 * k / max(1, leaves - 1) + r.uniform(-0.05, 0.05)
        bx, by, _, _ = bend(p0, p1, p2, t)
        out = side * (1 if k % 2 else -1) * h * reach * r.uniform(0.75, 1.2)
        # 곧게 치켜 오르다 끝만 꺾인다. 마른 잎이 푸른 잎 사이에 섞인다
        up = h * reach * r.uniform(0.55, 1.05)
        blade(cv, (bx, by), (bx + out * 0.55, by - up), (bx + out, by - up * r.uniform(0.35, 0.95)), fat, leafs if (seed + k) % 3 else dry)
    n = round(h * 1.5)
    for i in range(n + 1):
        t = i / n
        px, py, _, _ = bend(p0, p1, p2, t)
        node = int(t * h) % max(6, round(h / 5)) == 0
        cv.rect(round(px), round(py), wide, 1, cane[0] if node else cane[1])
        cv.px(round(px), round(py), cane[1] if node else cane[2])
    if ln:
        plume(cv, x + lean, foot - h + 1, ln, way, ears)


def clump(cv: Cv, items: Sequence[tuple[float, float, float, float]], foot: float, seed: int, ears: Sequence[str] = HUSK, line: str | None = INK, leafs: Sequence[str] = BLADE, cane: Sequence[str] = STALK) -> None:
    """소품 곁에 선 갈대 몇 대. items는 (x, 키, 기울기, 이삭 길이)"""
    one = like(cv)
    for i, (x, h, lean, ln) in enumerate(items):
        stalk(one, x, foot, h, lean, seed + i, ln, 1 if lean >= 0 else -1, ears, cane, leafs)
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def tufts(cv: Cv, items: Sequence[tuple[float, float, float]], seed: int, cols: Sequence[str] = (NIGHT[2], NIGHT[3], NIGHT[4], ROCK[4])) -> None:
    """소품 발치의 풀 덤불. 밑동에서 부챗살로 벌어진다. 잎 사이가 벌어지면 외곽선이 뭉치므로 속을 채운다"""
    r = rng(seed)
    one = like(cv)
    for x, y, ln in items:
        n = max(5, round(ln * 0.8) | 1)
        wide = 0.35 + ln * 0.035
        for k in sorted(range(n), key=lambda i: -abs(i - n // 2)):
            q = -1 + 2 * k / (n - 1)
            tall = ln * (1.15 - 0.6 * abs(q)) * r.uniform(0.72, 1.15)
            c = (cols[0], cols[1], cols[2]) if k % 3 else (cols[1], cols[2], cols[2]) if k % 2 else (cols[0], cols[1], cols[3])
            blade(one, (x + q * ln * 0.28, y), (x + q * ln * 0.45, y - tall * 0.7), (x + q * ln * (0.95 + 0.25 * r.random()), y - tall), wide, c)
        half = round(ln * 0.45)
        for dx in range(-half, half + 1):
            one.rect(round(x) + dx, round(y - ln * 0.22 * (1 - abs(dx) / (half + 1))), 1, round(ln * 0.22 * (1 - abs(dx) / (half + 1))) + 1, cols[0])
    over(cv, one, NIGHT[0])


def stub(cv: Cv, x: int, y: int, h: int, cols: Sequence[str] = (ROCK[2], ROCK[4], PAPER[2])) -> None:
    """베어 낸 갈대 그루터기. 비스듬한 단면만 밝다"""
    cv.rect(x, y - h + 1, 2, h, cols[0]).rect(x, y - h + 1, 1, h, cols[1]).px(x, y - h + 1, cols[2]).px(x + 1, y - h, cols[2])


def track(cv: Cv, x: int, y: int, c: str) -> None:
    """세 갈래로 찍힌 학의 발자국. 모두 왼발이다"""
    cv.grid(x, y, ["..a..", "a.a..", "a.a.a", ".aaa.", "..a..", "..a.."], {"a": c})


# ---------------------------------------------------------------- 타일

def mud(var: int, plain: bool = False) -> Cv:
    """달빛에 식은 마른 진흙. 갈대를 베어 낸 그루터기가 드문드문 남았다"""
    cv = Cv(T, T).rect(0, 0, T, T, MUD)
    # 밝기가 거의 같은 남빛과 잿빛만 흩어 얼룩이 튀지 않게 한다. 넓은 남빛 얼룩은 물웅덩이로 보인다
    for x, y, i in strewn(14105, var, 3.7, 7, 2, 1.5):
        for k in range(3 + i % 4):
            cv.px((x + k) % T, (y + (k > 2)) % T, (NIGHT[3], IVORY[0], NIGHT[3], IVORY[0], STEEL[1])[i % 5])
            if i % 4 == 0 and 0 < k < 3 + i % 4:
                cv.px((x + k) % T, (y + 1 + (k > 2)) % T, (NIGHT[3], IVORY[0])[i % 2])
    # 진흙에 맺힌 달빛. 장마다 여럿이면 점무늬 천으로 보이므로 하나둘만 둔다
    for x, y in spots(14110 + var, (2, 0, 1, 2, 0, 1)[var % 6], 3, T - 6, 9):
        cv.rect(x, y, 2, 1, STEEL[2]).rect(x + 1, y + 1, 2, 1, NIGHT[2])
    if plain:
        return cv
    # 베어 낸 자리의 그루터기. 두 장에만 모아 둔다
    if var in (1, 4):
        # 낱개로 흩으면 글자의 획처럼 보이므로 한 포기로 뭉친다
        cv.grid(*((6, 8), (13, 14))[var // 4], [["...c.....", ".c.bc..c.", ".bcba.cb.", "dbababcba", "ebababbae", ".eeeeeee."], ["..c....", ".cb.c..", ".bacbc.", "ebababe", ".eeeee."]][var // 4],
                {"c": ROCK[5], "b": ROCK[4], "a": ROCK[2], "d": ROCK[3], "e": STEEL[0]})
    if var == 5:
        # 부러져 누운 마른 대. 어두운 금은 넓게 깔았을 때 새 발자국처럼 줄지어 보인다
        cv.line([(8, 14), (15, 11)], ROCK[3]).line([(12, 12), (15, 11)], ROCK[4])
    return cv


def extra(var: int) -> Cv:
    cv = mud(6 + var, plain=True)
    if var == 0:
        # 학이 떨어뜨린 흰 깃. 끝만 검다
        cv.line([(6, 18), (13, 14), (19, 8)], NIGHT[2])
        # 깃대를 따라 갈라지고 한 군데가 벌어져야 물고기나 쌀알로 보이지 않는다
        cv.grid(4, 5, [
            "............kkk.",
            "..........wwskk.",
            "........wwwslkk.",
            ".......wwwslsk..",
            ".....w.wwslss...",
            "....wwwwslss....",
            "....wwwslss.....",
            "...wwwsls.......",
            "...w.sl.s.......",
            "....sl..........",
            "..sl............",
            ".l..............",
        ], {"w": IVORY[3], "s": IVORY[2], "l": STEEL[2], "k": NIGHT[0]})
        return cv
    for x, y in ((14, 1), (9, 9), (4, 17)):
        track(cv, x + 1, y + 1, STEEL[2])
        track(cv, x, y, NIGHT[1])
    return cv


# 눕혀 밟은 갈대의 기울기. 가파르게 엇갈리면 벽돌을 어긋나게 쌓은 무늬가 된다
LAID = (0.0, -0.2, 0.14, -0.34, 0.0, -0.14, 0.26)
LANE_SEED = 14276


def lane(var: int, plain: bool = False) -> Cv:
    """갈대를 눕혀 낸 외길. 마른 대가 이리저리 엇갈려 깔렸다"""
    cv = Cv(T, T).rect(0, 0, T, T, ROCK[4])
    for x, y, i in strewn(LANE_SEED, var, 3.1, 9, 4, 2.0):
        dy, ln = LAID[i % 7], 6 + i % 3
        # 밝기가 가까운 색을 주로 써서 위에 선 이가 묻히지 않게 한다. 어두운 획은 같은 자리에 되풀이되면 줄무늬가 되어 거의 쓰지 않는다
        c = ROCK[3] if i % 19 == 7 else ROCK[5] if i % 6 == 3 else IVORY[1]
        y0 = y + (3 if dy < 0 else 0)
        for k in range(3 if c == ROCK[3] else ln):
            cv.px((x + k) % T, round(y0 + dy * k) % T, c)
    if plain:
        return cv
    if var == 2:
        # 밟혀 누운 이삭 하나
        cv.grid(6, 9, [".......bb.", "....aabbbc", "..aabbbcc.", "aabbcc....", ".cc......."], {"a": IVORY[2], "b": ROCK[5], "c": ROCK[3]})
    return cv


def lane_edge(mask: int) -> Cv:
    """길가의 진흙. 눕힌 갈대의 끝이 들쭉날쭉 삐져나온다. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽"""
    path, ground = lane(mask % 4, plain=True), mud(mask % 6, plain=True)
    x, y = mesh(T, T)
    n = vnoise(x / 4, y / 4, rng(14301).random((6, 6)))
    wob = 4.4 + (n - 0.5) * 2.2
    near = np.full(x.shape, 99.0)
    for bit, d in ((1, y), (2, T - 1 - x), (4, T - 1 - y), (8, x)):
        if mask & bit:
            near = np.minimum(near, d)
    # 두 변이 만나는 모서리는 둥글린다
    for bits, (cx, cy) in ((3, (15, 8)), (6, (15, 15)), (12, (8, 15)), (9, (8, 8))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 9 - np.hypot(x - cx, y - cy)), near)
    rest = clean((near < wob).astype(float), 2) > 0
    arr = np.where(rest[:, :, None], np.array(ground.im), np.array(path.im)).astype(np.uint8)
    cv = Cv(T, T).paste(Image.fromarray(arr, "RGBA"), 0, 0)
    lay(cv, x * 0, [ROCK[2]], rest & (wob - near < 1.1))
    lay(cv, x * 0, [ROCK[3]], ~rest & (near - wob < 1.0))
    # 진흙 쪽으로 삐져나온 대. 타일 끝까지 가면 이음매가 생기므로 안에서 끝낸다
    for i, (px, py) in enumerate(spots(14330 + mask, 70, 3, T - 6, 2.8)):
        q = (near - wob)[py, px]
        if not -1.2 < q < 1.0:
            continue
        gy = near[min(py + 1, T - 1), px] - near[py - 1, px]
        gx = near[py, min(px + 1, T - 1)] - near[py, px - 1]
        sx, sy = -np.sign(gx), -np.sign(gy)
        skew = 0.5 if i % 2 else -0.5
        for k in range(2 + i % 3):
            tx, ty = round(px + (sx if sx else skew) * k), round(py + (sy if sy else skew) * k)
            if 1 <= tx < T - 1 and 1 <= ty < T - 1:
                cv.px(tx, ty, (ROCK[5], IVORY[1], ROCK[4])[i % 3])
    return cv


def wall_top(var: int) -> Cv:
    """위에서 본 갈대숲. 어둠 속에 흐린 이삭이 한쪽으로 쏠려 눕는다"""
    wide = Cv(T * 3, T * 3).rect(0, 0, T * 3, T * 3, NIGHT[0])
    # 눕기만 하면 밤바다의 물결로 보인다. 앞면과 같은 이삭을 대와 함께 세운다. 자리는 두 장이 같고 빛을 받은 이삭만 다르다
    heads = ((3, 7, 8, 0), (14, 9, 9, 1), (8, 14, 8, 2), (20, 16, 8, 3), (2, 20, 9, 4), (13, 22, 8, 5))
    for x, y, ln, i in sorted(((x + a * T, y + b * T, ln, i) for x, y, ln, i in heads for a in range(-1, 4) for b in range(-1, 4)), key=lambda q: q[1]):
        one = like(wide)
        one.line([(x, y), (x - 1, y + 9)], NIGHT[1])
        plume(one, x, y, ln, 1, (NIGHT[1], NIGHT[1], NIGHT[2]) if i in ((1, 4), (2, 3))[var] else (NIGHT[1],) * 3, 0.24, 0.2, 1.9)
        over(wide, one, NIGHT[0])
    return Cv(T, T).paste(wide.im.crop((T, T, T * 2, T * 2)), 0, 0)


def peeper(cv: Cv, x: int, y: int, neck: int) -> None:
    """갈대인 척하는 알락해오라기. 부리를 하늘로 세우고 눈만 굴린다"""
    one = like(cv)
    rows = [
        "......y.......", "......y.......", "......yo......", ".....yyo......", "....dyyod.....", "...ddyyodd....", "..aaadodaaa...", ".abbbadabbba..", "kkkkkkkkkkkkk.", "kkkwwwkkkwwwk.",
        "kkkwwwkkkwwwk.", "kwwwwwkwwwwwk.", ".kwwwkdkwwwk..", "..kkkadakkk...", "...dadadad....", "...dadadad....", "....dadad.....",
    ] + ["....dadad.....", "....dadab....."] * neck
    one.grid(x, y, rows, {"y": BRASS[2], "o": BRASS[0], "a": PAPER[2], "b": PAPER[1], "d": DIRT[1], "w": IVORY[3], "k": INK})
    over(cv, one, NIGHT[0])


def wall_column(var: int) -> tuple[Cv, Cv]:
    """사람 키를 넘는 갈대숲 두 칸(24x48). 칸이 갈리는 줄 가까이의 갈대는 모든 번호가 같아 아무 번호나 이어 붙는다"""
    h = T * 2
    wide = Cv(T * 3, h).rect(0, 0, T * 3, h, NIGHT[0])
    reps = range(-1, 4)
    r = rng(14501)
    # 깊은 속. 똑바른 막대로 세우면 울타리로 보이므로 서로 기대게 한다
    for i in range(9):
        x, a, b = i * 2.7, r.uniform(-4, 4), r.uniform(2, 9)
        for k in reps:
            wide.line([(round(x + k * T), h), (round(x + a + k * T), round(b))], NIGHT[1] if i % 3 else NIGHT[2])
    for i, (x, hh, lean, ln) in enumerate(((3, 40, 2, 9), (10, 43, -2, 9), (16, 38, 3, 8), (22, 42, -1, 9))):
        for k in reps:
            stalk(wide, x + k * T, h, hh - 4, lean, 14510 + i, ln, 1, DUSK, (NIGHT[1], NIGHT[2], NIGHT[3]), (NIGHT[1], NIGHT[1], NIGHT[2]), reach=0.2)
    front = Cv(T * 3, h)
    # 위아래 칸이 갈리는 높이(24)를 지나는 대는 번호와 상관없이 같은 자리에 곧게 세운다. 키만 다르다
    tall = [(35, 27), (29, 27), (28, 36)][var]
    for i, (x, hh, ln) in enumerate(((8, tall[0], 10), (15, tall[1], 9))):
        for k in reps:
            if var != 1:
                stalk(front, x + k * T, h - 2, hh, 0, 14530 + i, ln, 1, SILVER, STALK, BLADE, leaves=0)
            else:
                front.rect(x + k * T, 20, 1, h - 22, STALK[2])
    for i, (x, hh, lean, ln) in enumerate(((0, 30, 1, 10), (21, 22, 1, 7))):
        for k in reps:
            stalk(front, x + k * T, h - 2, hh, lean, 14520 + i, ln, 1, SILVER, STALK, BLADE, reach=0.24)
    if var == 1:
        # 목은 위 칸 안에서 이삭과 잎 뒤로 숨는다. 아래 칸까지 내려오면 다른 번호와 만날 때 끊긴다
        for k in reps:
            peeper(front, 6 + k * T, 3, 1)
            for x, mx, tx, ty, c in ((10, 8, 4, 19, BLADE), (14, 16, 20, 18, BLADE), (11, 10, 8, 16, (NIGHT[1], NIGHT[2], NIGHT[3])), (13, 13, 16, 16, (ROCK[1], ROCK[2], ROCK[3])), (12, 12, 11, 18, BLADE)):
                blade(front, (x + k * T, 23), (mx + k * T, 20), (tx + k * T, ty), 1.3, c)
    # 아래 칸에서만 자라는 낮은 갈대
    for i, (x, hh, ln) in enumerate((((12, 12, 7),), ((5, 13, 6), (17, 10, 6)), ((18, 13, 6), (4, 10, 6)))[var]):
        for k in reps:
            stalk(front, x + k * T, h - 2, hh, 0, 14560 + i, ln, 1, (NIGHT[3], NIGHT[4], STEEL[3]), STALK, BLADE, leaves=0)
    # 밑동을 가리는 넓은 잎
    for i, (x, out, up) in enumerate(((2, 7, 12), (6, -6, 10), (12, 6, 13), (17, -7, 11), (22, 5, 9))):
        for k in reps:
            blade(front, (x + k * T, h - 2), (x + out * 0.35 + k * T, h - up * 1.1), (x + out + k * T, h - up * 1.25), 1.2, ((NIGHT[1], NIGHT[2], NIGHT[3]), BLADE, (ROCK[1], ROCK[2], ROCK[3]))[i % 3])
    over(wide, front, NIGHT[0])
    cv = Cv(T, h).paste(wide.im.crop((T, 0, T * 2, h)), 0, 0)
    # 발치의 진흙
    foot = [45] + [int(q) for q in rng(14550, var).integers(44, 47, 5)] + [45]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        cv.px(i, int(bot[i]), NIGHT[1])
        for j in range(int(bot[i]) + 1, h):
            cv.px(i, j, NIGHT[3] if j < 47 else MUD)
    up_, dn_ = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn_.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn_


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": mud(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": lane(i) for i in range(4)} | {f"edge{i}": lane_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

def bundle() -> Cv:
    """베어 묶어 세운 갈대 다발. 허리를 새끼로 조였고 이삭이 분수처럼 벌어진다"""
    w, h = 46, 62
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 뒤쪽 이삭
    back = like(cv)
    for i, (px, py, ln, way) in enumerate(((13, 18, 13, -1), (33, 18, 13, 1), (18, 14, 12, -1), (28, 14, 12, 1))):
        plume(back, px, py, ln, way, (STEEL[1], STEEL[2], STEEL[3]))
    over(cv, back)
    # 묶은 몸통. 위아래로 벌어지고 허리가 잘록하다
    one = like(cv)
    v = (y - 14) / 45
    half = 6.2 + 8.6 * np.clip((0.44 - v) / 0.44, 0, 1) ** 1.5 + 8.4 * np.clip((v - 0.44) / 0.56, 0, 1) ** 1.3
    m = (np.abs(x - 23) < half) & (y >= 14) & (y < 59 + np.round(np.sin(x * 2.3) * 1.0))
    s = (x - 23) / half
    grain = fbm(s * 13 + 40, y * 0 + 3, 1.0, 1, 14601, 1)
    lev = 3.3 - s * 1.7 + (grain - 0.5) * 3.4 - np.exp(-((v - 0.44) / 0.10) ** 2) * 1.2
    lay(one, np.clip(np.floor(lev), 0, 5), [ROCK[1], ROCK[2], ROCK[4], PAPER[1], PAPER[2], PAPER[3]], m)
    over(cv, one)
    for yy in (32, 36):
        braid(cv, [(15, yy), (23, yy + 2), (31, yy)], 1.6, twist=3.4)
    knot = like(cv)
    knot.line([(24, 38), (21, 46)], STRAW[4], 2).line([(26, 38), (28, 45)], STRAW[3], 2)
    over(cv, knot)
    for i, (px, py, ln, way) in enumerate(((10, 25, 14, -1), (36, 25, 14, 1), (15, 21, 15, -1), (31, 21, 15, 1), (20, 18, 15, -1), (26, 18, 14, 1), (23, 20, 14, -1))):
        ear_ = like(cv)
        plume(ear_, px, py, ln, way, HUSK, 0.30)
        over(cv, ear_, ROCK[2])
    tufts(cv, [(7, 59, 5), (39, 59, 6)], 14620)
    return ink(cv)


def geomungo() -> Cv:
    """받침에 올려 둔 거문고. 높이가 다른 괘가 줄지어 서고 줄은 기러기발 위로 지난다"""
    w, h = 72, 38
    cv = Cv(w, h)
    x, y = mesh(w, h)
    for px in (13, 53):
        one = like(cv)
        one.poly([(px - 5, 34), (px - 2, 23), (px + 4, 23), (px + 7, 34), (px + 3, 34), (px + 1, 28), (px - 1, 34)], LACQ[2]).line([(px - 5, 34), (px - 2, 24)], LACQ[4]).rect(px - 3, 23, 8, 2, LACQ[3])
        over(cv, one)
    one = like(cv)
    # 앞면과 살짝 배부른 윗판
    one.poly([(3, 18), (64, 18), (67, 20), (66, 24), (5, 24), (2, 21)], LACQ[1]).poly([(8, 9), (65, 9), (67, 19), (3, 19)], LACQ[3])
    n = fbm(x, y, 16, 1.6, 14701, 2)
    lay(one, clean(np.clip(np.floor(1.2 + n * 2.6 - (y - 9) / 9), 0, 2)), [LACQ[2], LACQ[3], LACQ[4]], (y > 9) & (y < 19) & alpha(one))
    one.line([(8, 9), (65, 9)], FOX[2]).line([(3, 19), (67, 19)], FOX[1]).line([(5, 24), (66, 24)], LACQ[0]).rect(6, 21, 58, 1, LACQ[2])
    # 머리 쪽에 덧댄 검은 가죽과 자개
    one.poly([(9, 10), (16, 10), (14, 18), (6, 18)], NIGHT[1]).line([(16, 10), (14, 18)], BRASS[2]).px(11, 13, TEAL[3]).px(10, 15, TEAL[3]).px(12, 15, TEAL[3])
    over(cv, one)
    # 괘. 왼쪽이 높고 갈수록 낮아진다
    # 간격이 좁으면 건반으로 보이므로 다섯만 세우고 사이로 나무판을 보인다
    for i in range(5):
        px, top = 21 + i * 5, 6 + round(i * 1.2)
        cv.line([(px + 2, 12 + i // 2), (px + 1, 17)], LACQ[0], 2)
        cv.line([(px + 1, top), (px, 16)], IVORY[3]).line([(px + 2, top), (px + 1, 16)], FOX[3])
    # 줄
    for yy, c in ((11, IVORY[2]), (14, IVORY[3]), (17, IVORY[2])):
        cv.line([(9 if yy < 14 else 7, yy), (66, yy)], c)
    # 줄을 받치는 기러기발. 줄마다 하나씩 어긋나게 선다
    for px, py in ((48, 11), (54, 14), (60, 17)):
        one = like(cv)
        one.grid(px - 2, py - 3, ["..a..", ".aab.", ".a.b.", "aa.bb"], {"a": PAPER[3], "b": PAPER[1]})
        over(cv, one, LACQ[0])
        cv.px(px - 4, py, IVORY[3])
    # 끝에 묶어 늘인 푸른 줄과 술
    one = like(cv)
    one.line([(66, 12), (69, 17), (67, 24)], BLUE[3], 2).line([(65, 17), (67, 22)], BLUE[2], 2).rect(66, 25, 3, 2, BRASS[2]).rect(66, 27, 3, 5, BLUE[3]).rect(66, 27, 1, 5, BLUE[4])
    over(cv, one)
    # 갈대로 깎은 술대
    one = like(cv)
    one.line([(28, 33), (45, 30)], STRAW[4], 2).line([(28, 34), (45, 31)], STRAW[2])
    over(cv, one)
    return ink(cv)


def egg(cv: Cv, cx: float, cy: float, rx: float, ry: float, ramp: Sequence[str], dots: str | None = None) -> None:
    one = like(cv)
    x, y = mesh(cv.w, cv.h)
    # 위가 좁은 알
    nx, ny = (x - cx) / (rx * (1 - 0.16 * np.clip(-(y - cy) / ry, 0, 1))), (y - cy) / ry
    lay(one, np.clip(np.floor(2.6 - nx * 1.1 - ny * 1.2), 0, len(ramp) - 1), list(ramp), nx**2 + ny**2 < 1)
    if dots:
        for dx, dy in ((-3, 1), (1, -4), (3, 1), (0, 3), (-1, -1), (2, 5), (-3, -4)):
            if alpha(one)[round(cy + dy), round(cx + dx)]:
                one.rect(round(cx + dx), round(cy + dy), 2 if dy % 2 else 1, 1, dots)
    over(cv, one)


def nest() -> Cv:
    """물새 둥지. 작은 알 셋 사이에 누가 유난히 큰 하늘빛 알을 놓고 갔다"""
    w, h = 50, 36
    cv = Cv(w, h)
    x, y = mesh(w, h)
    one = like(cv)
    one.oval(5, 13, 40, 13, ROCK[1])
    over(cv, one)
    egg(cv, 14, 17, 5, 6, (IVORY[1], IVORY[2], IVORY[3], IVORY[3]))
    egg(cv, 37, 17, 5, 6, (IVORY[1], IVORY[2], IVORY[3], IVORY[3]))
    egg(cv, 25, 13, 8, 10.5, (BLUE[2], BLUE[3], BLUE[4], STEEL[4]), LACQ[2])
    egg(cv, 32, 20, 4.4, 5, (IVORY[1], IVORY[2], IVORY[3], IVORY[3]))
    # 앞으로 감긴 둥지 테. 마른 대를 엮었다
    front = like(cv)
    m = (((x - 25) / 22.5) ** 2 + ((y - 20) / 13.0) ** 2 < 1) & (y > 19 + 5.0 * np.sqrt(np.clip(1 - ((x - 25) / 20) ** 2, 0, 1)) - 2)
    lay(front, clean(np.clip(np.floor(3.6 - (x - 25) / 14 - (y - 20) / 5 + (fbm(x, y, 4, 2, 14801, 2) - 0.5) * 2), 0, 5)), STRAW, m)
    r = rng(14810)
    for i in range(46):
        px, py = r.uniform(3, 44), r.uniform(18, 33)
        ln, sl = r.uniform(5, 10), r.uniform(-0.55, 0.55) + (px - 25) * -0.02
        c = STRAW[int(np.clip(round(4.2 - (px - 25) / 16 - (py - 20) / 5 + (i % 3 - 1) * 1.2), 0, 5))]
        for k in range(round(ln)):
            qx, qy = round(px + k), round(py + sl * k)
            if 0 <= qx < w and 0 <= qy < h and m[qy, qx]:
                front.px(qx, qy, c)
    # 삐져나온 대
    for a, b in (((5, 24), (1, 20)), ((8, 28), (3, 31)), ((44, 23), (48, 19)), ((42, 28), (47, 30)), ((14, 24), (11, 20))):
        front.line([a, b], STRAW[4])
    over(cv, front)
    fz = like(cv)
    fz.grid(38, 23, ["...ww", ".wwws", "wwss.", "ws..."], {"w": IVORY[3], "s": IVORY[1]})
    over(cv, fz, ROCK[1])
    tufts(cv, [(7, 33, 5), (43, 33, 5), (18, 34, 3)], 14820)
    return ink(cv)


def skiff() -> Cv:
    """갈대밭에 얹힌 낡은 쪽배. 물이 빠져 배 안에도 갈대가 자랐다"""
    w, h = 76, 56
    cv = Cv(w, h)
    x, y = mesh(w, h)
    clump(cv, [(64, 31, 4, 11), (58, 35, -2, 11), (12, 30, -4, 10)], 48, 14900)
    # 뱃전의 안쪽. 바닥널이 들여다보인다
    inside = like(cv)
    inside.poly([(5, 26), (14, 22), (58, 22), (72, 17), (64, 34), (12, 34)], ROCK[1])
    for i, yy in enumerate((25, 28, 31)):
        inside.line([(9, yy), (66, yy - 1)], ROCK[2] if i % 2 else HAIR[0])
    inside.poly([(28, 23), (37, 23), (39, 33), (28, 33)], ROCK[3]).line([(28, 23), (28, 33)], ROCK[5]).line([(38, 24), (39, 33)], ROCK[1])
    inside.line([(5, 26), (14, 22), (58, 22), (72, 17)], ROCK[4], 2)
    over(cv, inside)
    clump(cv, [(47, 22, 2, 10), (42, 16, -4, 9), (51, 14, 4, 8)], 34, 14910)
    hull = like(cv)
    rimy = 26 + 6.0 * np.sin(np.clip((x - 4) / 69, 0, 1) * math.pi) - np.clip((x - 50) / 22, 0, 1) ** 1.6 * 9
    low = np.interp(x, [3, 10, 18, 56, 64, 73], [27, 38, 47, 47, 38, 18])
    m = (x >= 4) & (x <= 73) & (y >= rimy) & (y <= low)
    v = (y - rimy) / 20
    board = np.floor((y - rimy) / 5.4)
    n = fbm(x + board * 17, y, 9, 1.5, 14920, 2)
    lev = 4.0 - board * 0.85 - (x - 38) / 40 + (n - 0.5) * 2.4 - ((y - rimy) % 5.4 < 1) * 1.6
    lay(hull, clean(np.clip(np.floor(lev), 0, 5)), WOOD, m)
    lay(hull, x * 0, [ROCK[5]], m & (y - rimy < 1.4) | m & (y - rimy < 2.4) & (x < 30))
    # 널을 덧댄 자리와 물때
    hull.poly([(20, 36), (31, 37), (31, 42), (20, 41)], PAPER[0]).line([(20, 36), (31, 37)], PAPER[2]).line([(20, 41), (31, 42)], ROCK[1]).dots([(21, 38), (30, 39)], ROCK[0])
    lay(hull, x * 0, [TEAL[1]], alpha(hull) & (y > 41) & (fbm(x, y, 6, 3, 14930, 2) > 0.50))
    over(cv, hull)
    # 뱃전에 걸친 삿대
    one = like(cv)
    one.line([(8, 12), (40, 36)], STRAW[4], 2).line([(8, 14), (39, 37)], STRAW[2])
    over(cv, one)
    tufts(cv, [(9, 52, 9), (22, 53, 6), (40, 53, 5), (56, 53, 7), (68, 51, 9)], 14940)
    return ink(cv)


def lantern(cv: Cv, cx: float, cy: float, rx: float, ry: float, k: int = 0, line: str = INK) -> None:
    """갈대로 엮은 둥근 등. 성긴 틈으로 불빛이 샌다"""
    one = like(cv)
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    d = nx**2 + ny**2
    core = np.hypot((x - cx) / rx, (y - cy - ry * 0.22) / ry)
    lay(one, np.where(core < 0.40 + 0.06 * k, 3, np.where(core < 0.74 + 0.05 * k, 2, 1)), [FIRE[1], FOX[2], FIRE[3], FIRE[4]], d < 1)
    # 세로로 휜 대와 가로로 두른 대
    bent = np.arcsin(np.clip(nx / np.sqrt(np.clip(1 - ny**2, 0.05, 1)), -1, 1))
    step = 0.52 if rx > 6 else 0.8
    ribs = np.abs((bent / step + 0.5) % 1 - 0.5) * step * rx * np.cos(bent) < 0.55
    hoops = np.abs((ny * ry / 4.4 + nx**2 * 0.35) % 1 - 0.5) > 0.38
    shade = np.where(nx < -0.1, 1, 0)
    lay(one, np.where(ribs, shade + 1, shade), [DIRT[1], ROCK[4], PAPER[2]], (d < 1) & (ribs | hoops))
    lay(one, shade.astype(float), [DIRT[1], PAPER[1]], (d < 1) & (d > 0.80))
    # 위아래를 묶은 매듭
    a, b = round(cy - ry), round(cy + ry)
    q = max(2, round(rx * 0.4))
    one.rect(round(cx) - q, a - 1, q * 2 + 1, 2, PAPER[1]).rect(round(cx) - q, a - 1, q, 1, PAPER[3]).rect(round(cx) - q, b - 1, q * 2 + 1, 2, ROCK[3])
    for i in range(-q, q + 1):
        one.rect(round(cx) + i, b + 1, 1, 2 + (i * 5 + 9) % 3, (PAPER[1], ROCK[4])[i % 2])
    over(cv, one, line)


def lamp(k: int) -> Cv:
    """굽은 갈대 장대에 매단 등. 반딧불 둘이 맴돈다"""
    w, h = 32, 60
    cv = Cv(w, h)
    pole = like(cv)
    # 대 셋을 한데 묶은 장대가 등의 무게로 휜다
    tube(pole, [(24, 57, 2.2), (26, 38, 2.0), (25, 20, 1.8), (20, 9, 1.5), (12, 8, 1.1)], STRAW, 15001, 0.4)
    over(cv, pole)
    for yy in (24, 41):
        one = like(cv)
        one.rect(23, yy, 6, 3, LACQ[2]).rect(23, yy, 4, 1, LACQ[4])
        over(cv, one)
    ear_ = like(cv)
    plume(ear_, 24, 13, 9, 1, HUSK, 0.3, 0.3)
    over(cv, ear_)
    cv.line([(12, 9), (12, 16)], PAPER[1])
    lantern(cv, 12, 27, 8.6, 10, k)
    tufts(cv, [(19, 57, 6), (27, 57, 5)], 15010)
    cv = ink(cv)
    for px, py in ((3, 11), (20, 43)) if k == 0 else ((5, 7), (17, 46)):
        cv.rect(px, py, 2, 2, BRASS[3]).px(px, py, FIRE[4])
    return cv


def drake(cv: Cv, x: int, y: int) -> None:
    """깎아 만든 나무 오리. 왼쪽을 본다. 26x15"""
    one = like(cv)
    # 배 모양의 몸과 들린 꼬리
    one.poly([(x + 5, y + 8), (x + 10, y + 6), (x + 20, y + 6), (x + 26, y + 2), (x + 25, y + 8), (x + 20, y + 13), (x + 10, y + 14), (x + 6, y + 12)], PAPER[1])
    one.poly([(x + 10, y + 6), (x + 20, y + 6), (x + 25, y + 3), (x + 21, y + 8), (x + 10, y + 9)], PAPER[2]).line([(x + 10, y + 6), (x + 20, y + 6), (x + 25, y + 2)], PAPER[3])
    one.line([(x + 8, y + 13), (x + 19, y + 13), (x + 24, y + 9)], DIRT[2]).line([(x + 12, y + 10), (x + 20, y + 9)], DIRT[2]).line([(x + 13, y + 11), (x + 18, y + 11)], DIRT[2])
    over(cv, one)
    # 목과 머리, 넓적한 부리
    one = like(cv)
    one.poly([(x + 5, y + 3), (x + 10, y + 3), (x + 11, y + 9), (x + 6, y + 10)], TEAL[1]).oval(x + 3, y - 2, 9, 8, TEAL[1]).oval(x + 4, y - 2, 6, 4, TEAL[2]).rect(x + 6, y + 7, 5, 2, IVORY[3])
    one.poly([(x - 2, y + 2), (x + 4, y + 1), (x + 4, y + 4), (x - 1, y + 4)], BRASS[2]).line([(x - 2, y + 2), (x + 3, y + 1)], BRASS[3])
    one.rect(x + 6, y + 1, 2, 2, INK).px(x + 6, y + 1, IVORY[3])
    over(cv, one)


def duck() -> Cv:
    """나무 오리를 얹은 장대. 바람 부는 쪽을 알려 준다"""
    w, h = 36, 78
    cv = Cv(w, h)
    one = like(cv)
    tube(one, [(18, 74, 2.8), (17, 50, 2.4), (18, 30, 2.2), (18, 20, 2.0)], WOOD, 15101, 0.8)
    tube(one, [(18, 26, 1.8), (12, 21, 1.4), (11, 18, 1.2)], WOOD, 15102, 0.5)
    tube(one, [(18, 26, 1.8), (24, 21, 1.4), (24, 18, 1.2)], WOOD, 15103, 0.5)
    over(cv, one)
    drake(cv, 4, 5)
    # 새끼에 매단 헝겊
    braid(cv, [(13, 33), (18, 35), (23, 33)], 1.5, twist=3.2)
    for px, c, ln in ((13, (RED[1], RED[2], RED[3]), 15), (21, (BLUE[1], BLUE[3], BLUE[4]), 18), (17, (IVORY[1], IVORY[2], IVORY[3]), 12)):
        one = like(cv)
        for j in range(ln):
            off = round(math.sin(j * 0.42 + px) * 1.2 + j * 0.16)
            one.rect(px + off, 36 + j, 4, 1, c[1]).px(px + off, 36 + j, c[2]).px(px + off + 3, 36 + j, c[0])
        over(cv, one)
    for i, (px, py, rx, ry) in enumerate(((10, 71, 5.5, 4.4), (26, 71, 5.5, 4.2), (18, 73, 6.4, 4.0))):
        one = like(cv)
        ball(one, px, py, rx, ry, STONE, 15110 + i)
        over(cv, one)
    tufts(cv, [(5, 75, 5), (31, 75, 6)], 15120)
    return ink(cv)


def thatch(cv: Cv, cx: float, y0: float, y1: float, wt: float, wb: float, seed: int, ramp: Sequence[str] = THATCH, line: str = INK, layers: int = 3, sag: float = 6, puff: float = 0.62) -> None:
    """갈대를 층층이 이은 지붕. 처마 끝이 들쭉날쭉하고 층마다 그늘이 진다"""
    x, y = mesh(cv.w, cv.h)
    one = like(cv)
    r = rng(seed)
    tall = y1 - y0
    # 층은 아래에서 위로 덮는다
    for k in range(layers - 1, -1, -1):
        a, b = y0, y0 + tall * (k + 1) / layers
        half = wt + (wb - wt) * np.clip((y - y0) / tall, 0, 1) ** puff
        s = (x - cx) / np.maximum(half, 1)
        jag = r.random(cv.w)[None, :] * 3.4 + (np.arange(cv.w) % 3 == 0)[None, :] * 1.2
        edge = b - sag * (k + 1) / layers * s**2 + jag
        m = (np.abs(s) < 1) & (y >= a) & (y < edge)
        band = np.clip((y - (b - tall / layers)) / (tall / layers), 0, 1.3)
        grain = fbm(s * wb / 1.25 + 80, y / 9 + 20, 1.0, 1.0, seed + 3, 2)
        lev = 3.5 - s * 1.3 + (grain - 0.5) * 3.2 + 0.7 - band * 1.0
        lev = np.where(edge - y < 1.6, lev - 1.4, lev)
        part = like(cv)
        lay(part, np.clip(np.floor(lev), 0, 5), list(ramp), m)
        if k < layers - 1:
            # 위층의 그늘이 아래층에 떨어진다
            lay(one, x * 0, [ramp[0]], alpha(one) & (y >= edge) & (y < edge + 1.6) & (np.abs(s) < 1))
        one.paste(part, 0, 0)
    over(cv, one, line)


def shoes(cv: Cv, x: int, y: int, kind: int) -> None:
    """가지런히 벗어 둔 신 한 켤레"""
    # 앞코가 앞을 본다. 신 구멍이 뒤축까지 길게 트여야 눈알로 보이지 않는다
    for dx in (0, 8):
        one = like(cv)
        if kind:
            one.grid(x + dx, y, [".wwww.", "wkkkkw", "nkkkkn", "nkkkkn", "nwkkwn", "nnwwnd", "nnwwnd", "ndwwdd", ".nwwd.", "..ww.."], {"w": IVORY[3], "k": STEEL[2], "n": NIGHT[3], "d": NIGHT[2]})
        else:
            one.grid(x + dx, y, [".aaaa.", "abkkbc", "akkkkc", "abkkbc", "aabbac", "akabkc", "ababac", "ababbc", ".abac.", "..cc.."], {"a": PAPER[3], "b": PAPER[1], "c": DIRT[2], "k": DIRT[0]})
        over(cv, one)


def blind(cv: Cv, x0: int, y0: int, w: int, h: int, seed: int) -> None:
    """갈대를 엮은 발. 가로로 가는 대가 겹치고 끈이 세로로 지난다"""
    one = like(cv)
    r = rng(seed)
    for j in range(h):
        c = STRAW[2 if j % 3 == 2 else 4 if r.random() < 0.4 else 3]
        one.rect(x0, y0 + j, w, 1, c).rect(x0 + w - 3, y0 + j, 3, 1, STRAW[1 if j % 3 == 2 else 2])
    for px in range(x0 + 3, x0 + w - 1, 6):
        for j in range(h):
            if j % 4 < 2:
                one.px(px, y0 + j, RED[1])
    one.rect(x0, y0 + h - 2, w, 2, ROCK[2]).rect(x0, y0 + h - 2, w - 3, 1, ROCK[4])
    over(cv, one)


def seat() -> Cv:
    """학 선비의 정자. 갈대 지붕, 걷어 올린 발, 돗자리. 신발 두 켤레가 가지런하다. 왕이 가운데를 가리므로 볼 것은 위와 양옆, 발치에 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 정자 너머의 달빛과 갈대 그림자
    view = like(cv)
    n = fbm(x, y, 26, 5, 15201, 2) - 0.5
    m = (np.abs(x - 79) < 58) & (y > 40) & (y < 112)
    lay(view, clean(np.clip(np.floor((y - 44) / 15 + n * 2.4), 0, 3), 2), [BLUE[1], NIGHT[3], NIGHT[4], STEEL[3]], m)
    for i, (px, hh, lean) in enumerate(((30, 44, 3), (39, 36, -2), (48, 48, 4), (57, 30, 2), (101, 32, -3), (109, 46, 2), (117, 38, 4), (126, 44, -2))):
        stalk(view, px, 112, hh, lean, 15210 + i, 12, 1, (NIGHT[3], STEEL[3], IVORY[3]), (NIGHT[1], NIGHT[2], NIGHT[2]), (NIGHT[1], NIGHT[2], NIGHT[2]))
    over(cv, view)
    # 뒤쪽 난간
    rail = like(cv)
    rail.rect(22, 94, 114, 4, WOOD[3]).rect(22, 94, 114, 1, WOOD[5]).rect(22, 97, 114, 1, WOOD[1])
    rail.rect(22, 103, 114, 2, WOOD[2]).rect(22, 103, 114, 1, WOOD[4])
    for px in range(27, 134, 13):
        rail.rect(px, 98, 3, 10, WOOD[3]).rect(px, 98, 1, 10, WOOD[5])
    over(cv, rail)
    # 마루
    deck = like(cv)
    deck.poly([(16, 106), (142, 106), (150, 119), (8, 119)], WOOD[4])
    for i in range(9):
        a, b = 16 + i * 15.75, 8 + i * 17.75
        deck.line([(round(a), 106), (round(b), 119)], WOOD[2])
    g = fbm(x + y * 0.4, y, 18, 2, 15230, 2)
    lay(deck, x * 0, [WOOD[5]], (g > 0.60) & alpha(deck) & (np.abs(y - 112) < 6))
    deck.rect(8, 119, 143, 8, WOOD[3]).rect(8, 119, 143, 2, WOOD[5]).rect(8, 126, 143, 1, WOOD[1])
    lay(deck, x * 0, [WOOD[2]], (fbm(x, y, 14, 1.6, 15231, 2) > 0.58) & (y > 121) & (y < 126) & alpha(deck))
    under = like(cv)
    under.rect(13, 127, 133, 10, NIGHT[0])
    over(cv, under)
    for px in (18, 45, 107, 134):
        leg = like(cv)
        leg.rect(px, 127, 7, 11, WOOD[2]).rect(px, 127, 2, 11, WOOD[4]).rect(px + 6, 127, 1, 11, WOOD[1])
        over(cv, leg)
    over(cv, deck)
    # 돗자리. 학이 앉던 자리의 옥색 테
    mat = like(cv)
    mat.poly([(40, 107), (118, 107), (124, 118), (34, 118)], PAPER[2])
    lay(mat, ((np.floor(x / 3) + np.floor(y / 2)) % 2 == 0).astype(float), [PAPER[2], PAPER[1]], alpha(mat))
    lay(mat, x * 0, [TEAL[1]], alpha(mat) & ((y < 109) | (y > 116) | (np.abs(x - 79) > 36 + (y - 107) * 0.55)))
    mat.line([(40, 107), (118, 107)], TEAL[2])
    over(cv, mat)
    # 기둥
    for px in (18, 134):
        post = like(cv)
        tube(post, [(px + 3, 118, 4.4), (px + 3, 40, 3.8)], WOOD, 15240 + px, 0.9)
        over(cv, post)
        for yy in (72, 76):
            braid(cv, [(px - 2, yy), (px + 3, yy + 1), (px + 9, yy)], 1.5, twist=3.2)
    # 걷어 올린 발. 양옆은 반쯤 내려 두었다
    blind(cv, 26, 50, 20, 34, 15250)
    blind(cv, 112, 50, 20, 34, 15251)
    for px in (36, 122):
        one = like(cv)
        one.rect(px - 1, 85, 3, 3, BRASS[2]).rect(px - 1, 88, 3, 7, RED[2]).rect(px - 1, 88, 1, 7, RED[3]).rect(px + 1, 88, 1, 7, RED[1])
        over(cv, one)
    # 지붕
    thatch(cv, 79, 14, 54, 22, 76, 15260, sag=7)
    braid(cv, [(56, 15), (66, 11), (79, 10), (92, 11), (102, 15)], 4.0, twist=8, ramp=[NIGHT[2], ROCK[3], ROCK[4], ROCK[5], IVORY[2], IVORY[3]])
    # 처마에 단 갈대 등
    for px in (10, 148):
        cv.line([(px, 50), (px, 58)], PAPER[1])
        lantern(cv, px, 67, 7.4, 8.4, 0)
    # 디딤돌과 신발
    st = like(cv)
    st.poly([(53, 131), (139, 131), (144, 138), (49, 138)], STONE[4]).rect(49, 138, 96, 5, STONE[1])
    nn = fbm(x, y, 9, 3, 15270, 2)
    lay(st, clean((nn > 0.42).astype(float) + (nn > 0.62)), [STONE[3], STONE[4], STONE[5]], alpha(st) & (y > 131) & (y < 138))
    lay(st, clean((nn > 0.52).astype(float)), [STONE[0], STONE[1]], alpha(st) & (y > 139))
    st.line([(49, 138), (144, 138)], IVORY[3])
    over(cv, st)
    # 왕의 자락에 가리지 않게 오른쪽 끝에 붙여 둔다
    shoes(cv, 108, 128, 1)
    shoes(cv, 125, 128, 0)
    # 지난 맞수들이 남기고 간 꺾인 갈대를 꽂은 항아리
    one = like(cv)
    for i, (px, hh, lean) in enumerate(((13, 30, -5), (18, 38, 3), (22, 27, 8))):
        stalk(one, px, 122, hh, lean, 15280 + i, 13, 1 if lean > 0 else -1, HUSK, leaves=1)
    over(cv, one)
    jar = like(cv)
    turned(jar, 17, [(117, 5), (119, 6), (121, 5), (126, 9.5), (132, 10.5), (138, 7.5), (142, 6)], [WATER[1], TEAL[1], TEAL[2], TEAL[2], TEAL[3], IVORY[3]], 15290, 0, 0.5)
    over(cv, jar)
    cv.line([(9, 131), (14, 129), (20, 131), (25, 129)], TEAL[0]).rect(13, 118, 9, 1, WATER[0])
    clump(cv, [(150, 34, 3, 12), (145, 24, -3, 10), (153, 22, 2, 9)], 143, 15300)
    tufts(cv, [(29, 143, 6), (149, 143, 8), (153, 143, 5), (5, 143, 5)], 15310)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"bundle": bundle(), "geomungo": geomungo(), "nest": nest(), "skiff": skiff(), "duck": duck(), "seat": seat()}
    out |= {f"lamp{i}": lamp(i) for i in range(2)}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

MOON = (196, 54, 36)
SEA = 66  # 갈대 바다가 시작되는 높이


def sky(cv: Cv) -> None:
    """남빛 하늘. 비구름이 걷히며 달 둘레만 엷게 밝다"""
    x, y = mesh(BW, BH)
    mx, my, mr = MOON
    n = fbm(x, y, 90, 7, 15401, 3) - 0.5
    near = np.clip(1 - np.hypot((x - mx) / 190, (y - my) / 74), 0, 1)
    # 맨 위로 갈수록 한 빛깔로 잦아들어야 화면 위에 검은 띠가 생기지 않는다
    v = (y - 3) / 14 + n * 2.2 * np.clip((y - 3) / 12, 0, 1) + near * 2.2 * np.clip((y - 6) / 22, 0, 1)
    lay(cv, clean(np.where(y < 4, 0, np.clip(np.floor(v), 0, 5)), 3), [NIGHT[0], BLUE[0], BLUE[1], BLUE[1], NIGHT[3], NIGHT[4]])
    r = rng(15402)
    for _ in range(70):
        sx, sy = int(r.integers(0, BW)), int(r.integers(4, 44))
        if math.hypot(sx - mx, sy - my) > 74:
            cv.px(sx, sy, [NIGHT[4], BLUE[3], STEEL[3]][int(r.integers(3))])
    for sx, sy in ((38, 14), (92, 30), (438, 12), (396, 44), (118, 9)):
        cv.dots([(sx - 1, sy), (sx + 1, sy), (sx, sy - 1), (sx, sy + 1)], BLUE[3]).px(sx, sy, IVORY[3])
    # 달무리와 달
    d = np.hypot(x - mx, y - my)
    halo = d + (fbm(x, y, 26, 5, 15403, 2) - 0.5) * 6
    # 바깥은 하늘에 가까운 빛깔로 풀어야 달에 테두리를 두른 것처럼 보이지 않는다
    glow = like_bg()
    lay(glow, clean((halo < mr + 9).astype(float) + (halo < mr + 5) + (halo < mr + 2), 2), [BLUE[1], NIGHT[3], NIGHT[4], STEEL[3]], (halo < mr + 13) & (y > 3))
    # 지평선 가까이는 하늘이 더 밝다. 그 자리에 얹으면 달 둘레가 도리어 검어진다
    lum = lambda c: np.array(c.im.convert("L"), dtype=int)
    cv.paste(Image.fromarray(np.where((alpha(glow) & (lum(glow) > lum(cv)))[:, :, None], np.array(glow.im), 0).astype(np.uint8), "RGBA"), 0, 0)
    spots_ = fbm(x, y, 17, 13, 15404, 3)
    lay(cv, clean((spots_ > 0.60).astype(float) + (spots_ > 0.70), 3), [IVORY[3], STEEL[4], STEEL[3]], d < mr)
    # 달 앞을 지나는 얇은 구름
    veil = np.abs(y - 73 - 3 * np.sin(x * 0.05)) < 2.6 * np.clip(1.2 - np.abs(x - mx + 6) / 70, 0, 1) + n * 3
    lay(cv, x * 0, [BLUE[4]], clean(veil.astype(float), 2) > 0)


# 왼쪽으로 난다. 목을 길게 뺐고 날개를 치켜든 것, 편 것, 내리친 것
GOOSE = [
    ["........ca...", ".......caa...", "......caa....", ".....caaa....", "bbaaaaaaaac..", ".....ddddd...", "............."],
    [".............", ".............", "......c......", ".....caac....", "bbaaaaaaaaac.", ".....caaa....", ".......caa..."],
    [".............", ".............", ".............", ".....cc......", "bbaaaaaaaac..", "......aaa....", ".......aac..."],
]


def geese(cv: Cv) -> None:
    """줄지어 나는 기러기. 앞장선 한 마리를 두고 두 줄로 벌어진다"""
    head = (276, 15)
    flock = [head] + [(head[0] + 19 * i, head[1] + round(3.2 * i) - (i % 2)) for i in range(1, 7)] + [(head[0] + 15 * i, head[1] + 11 * i) for i in range(1, 4)]
    for i, (gx, gy) in enumerate(flock):
        cv.grid(gx, gy, GOOSE[(i * 2) % 3], {"a": STEEL[4], "b": IVORY[3], "c": STEEL[3], "d": NIGHT[4]})


SWELL = [
    (NIGHT[1], NIGHT[2], NIGHT[2]), (NIGHT[2], NIGHT[2], NIGHT[3]), (NIGHT[2], NIGHT[3], NIGHT[4]), (NIGHT[3], NIGHT[4], STEEL[3]), (NIGHT[4], STEEL[3], STEEL[4]), (STEEL[2], STEEL[4], IVORY[3]),
]


def sea(cv: Cv, first: float, last: float, seed: int, gap: tuple[float, float] | None = None) -> None:
    """바람에 물결치는 갈대 바다. 줄마다 이삭을 눕히고, 바람이 지난 등만 은빛으로 뒤집힌다"""
    r = rng(seed)
    x, y = mesh(BW, BH)
    # 물가를 비켜 선다. gap은 물의 (가운데, 반폭)
    reach_ = lambda at: gap[1] * math.sqrt(max(0.12, 1 - ((at - 101) / 15) ** 2))
    yy = first
    while yy < last:
        s = (yy - 54) / 46
        ln, step = 3.0 + s * 9.5, 2.3 + s * 3.4
        row = like_bg()
        lift = 3.2 * s * np.sin(np.arange(BW + 40) * 0.021 + yy * 0.19)
        xx = r.uniform(-step, 0)
        while xx < BW + 4:
            px = xx + r.uniform(-1, 1)
            if gap and abs(px - gap[0]) < reach_(yy) + r.uniform(-3, 5):
                xx += step
                continue
            # 비스듬히 밀려오는 바람의 골
            wave = math.sin(px * 0.034 - yy * 0.20) + 0.7 * math.sin(px * 0.013 + yy * 0.10 + 1.3)
            lit = 1.15 * math.exp(-((px - MOON[0]) / 120) ** 2)
            k = int(np.clip(round(1.9 + wave * 1.25 + lit + r.uniform(-0.5, 0.5)), 0, 5))
            base = yy + lift[int(np.clip(px, 0, BW - 1))] + r.uniform(-1, 1) * s
            c = SWELL[k]
            row.line([(round(px), round(base)), (round(px - 1), round(base + (5 + s * 5 if gap else 10 + s * 12)))], SWELL[max(0, k - 2)][1], 2 if s > 0.35 else 1)
            if s > 0.35 and r.random() < 0.5:
                out = r.uniform(-1, 1) * 6 * s
                blade(row, (px, base + 9 * s), (px + out * 0.4, base - 2), (px + out, base + 5 * s), 0.6, (NIGHT[1], SWELL[max(0, k - 1)][0], SWELL[max(0, k - 1)][1]))
            plume(row, px, base, ln * r.uniform(0.85, 1.15), 1, c, 0.32, 0.35, 1.5)
            xx += step * r.uniform(0.7, 1.3)
        # 이삭 아래는 어두운 속으로 메운다
        line = np.round(yy + lift[:BW] + 2)[None, :]
        body = (y >= line) & (y < line + (8 + s * 5 if gap else 14 + s * 10))
        if gap:
            # 물과 만나는 끝은 줄마다 들쭉날쭉하게 물러난다. 곧으면 담처럼 보인다
            body &= np.abs(x - gap[0]) > reach_(yy) + 7 + 7 * np.sin(y * 1.9 + yy) + (y - line) * 0.8
        lay(cv, ((x * 0.7 + np.floor(y / 5)) % 3 < 1).astype(float), [NIGHT[1], NIGHT[2]], body)
        cv.paste(row, 0, 0)
        yy += 2.4 + s * 3.6


def like_bg() -> Cv:
    return Cv(BW, BH)


def pool(cv: Cv) -> None:
    """갈대 사이에 고인 물. 달이 비쳐 부서진다"""
    x, y = mesh(BW, BH)
    mx = MOON[0]
    n = fbm(x, y, 26, 4, 15501, 2) - 0.5
    m = clean((((x - mx - 6) / (104 + n * 34)) ** 2 + ((y - 103) / 12.5) ** 2 < 1).astype(float), 2) > 0
    m &= y > 91
    lay(cv, clean((y + n * 10 > 101).astype(float) + (y + n * 10 > 107), 2), [NIGHT[3], BLUE[1], NIGHT[2]], m)
    lay(cv, x * 0, [NIGHT[1]], m & ~np.roll(m, 1, 0))
    r = rng(15510)
    # 잔물결로 끊어진 달빛
    for j in range(92, 115):
        half = 34 * math.sqrt(max(0.05, 1 - ((j - 98) / 20) ** 2))
        for _ in range(3 if j % 2 else 2):
            c, ln = r.normal(mx, half * 0.42), r.uniform(5, half * 0.9)
            for i in range(round(c - ln / 2), round(c + ln / 2)):
                if 0 <= i < BW and m[j, i]:
                    cv.px(i, j, IVORY[3] if abs(i - mx) < half * 0.5 else BLUE[4])
    for _ in range(26):
        i, j = int(r.integers(mx - 100, mx + 108)), int(r.integers(94, 114))
        ln = int(r.integers(4, 12))
        if m[j, max(0, i)] and m[j, min(i + ln, BW - 1)]:
            cv.rect(i, j, ln, 1, NIGHT[4])


def crane(cv: Cv, cx: int, foot: int) -> None:
    """물 가운데 외다리로 선 학 선비의 그림자. 갈대 한 줄기를 비껴 들었다"""
    w, h = 100, 86
    one = Cv(w, h)
    x, y = mesh(w, h)
    dark = [NIGHT[0]] * 3
    ox, oy = 60, 82
    # 디딘 다리와 접어 올린 다리
    tube(one, [(ox, oy, 1.0), (ox, oy - 13, 1.3), (ox - 1, oy - 27, 1.3)], dark, 1)
    tube(one, [(ox - 5, oy - 26, 1.4), (ox - 13, oy - 19, 1.3), (ox - 4, oy - 13, 1.0)], dark, 1)
    one.line([(ox - 4, oy - 13), (ox - 8, oy - 9)], NIGHT[0]).line([(ox - 4, oy - 13), (ox - 3, oy - 8)], NIGHT[0]).line([(ox - 5, oy), (ox + 4, oy)], NIGHT[0])
    # 도포 자락과 뒤로 처진 깃
    robe = like(one)
    # 좁은 어깨, 띠를 맨 허리, 벌어진 자락. 폭이 고르면 통으로 보인다
    robe.poly([(ox - 5, oy - 50), (ox + 3, oy - 50), (ox + 7, oy - 45), (ox + 5, oy - 38), (ox + 10, oy - 24), (ox + 11, oy - 20), (ox - 10, oy - 20), (ox - 8, oy - 26), (ox - 5, oy - 38), (ox - 7, oy - 45)], NIGHT[0])
    for i in range(ox - 10, ox + 12):
        robe.rect(i, oy - 20, 1, 1 + (i // 4) % 2, NIGHT[0])
    # 뒤로 늘어뜨린 소매와 그 아래로 빠져나온 검은 꽁지깃
    robe.poly([(ox + 3, oy - 50), (ox + 9, oy - 47), (ox + 15, oy - 38), (ox + 17, oy - 28), (ox + 13, oy - 27), (ox + 8, oy - 36)], NIGHT[0])
    for q in range(4):
        blade(robe, (ox + 6 + q, oy - 32), (ox + 12 + q * 1.8, oy - 28), (ox + 13 + q * 2.6, oy - 14 + q * 1.2), 1.3, (NIGHT[0],) * 3)
    # 앞으로 내민 팔과 길게 늘어진 소매. 소매와 몸 사이로 달빛이 비쳐야 팔로 읽힌다
    robe.poly([(ox - 4, oy - 50), (ox - 13, oy - 48), (ox - 21, oy - 46), (ox - 22, oy - 43), (ox - 20, oy - 34), (ox - 16, oy - 28), (ox - 12, oy - 32), (ox - 10, oy - 41), (ox - 5, oy - 43)], NIGHT[0])
    one.paste(robe, 0, 0)
    # 굽은 목, 작은 머리, 긴 부리
    tube(one, [(ox - 1, oy - 50, 3.6), (ox + 3, oy - 58, 2.5), (ox - 1, oy - 65, 2.0), (ox - 4, oy - 71, 2.0), (ox - 5, oy - 75, 2.2)], dark, 1)
    one.oval(ox - 10, oy - 79, 9, 7, NIGHT[0]).poly([(ox - 8, oy - 77), (ox - 24, oy - 72), (ox - 8, oy - 73)], NIGHT[0])
    one.line([(ox - 2, oy - 77), (ox + 2, oy - 78)], NIGHT[0]).line([(ox - 2, oy - 75), (ox + 2, oy - 75)], NIGHT[0])
    # 등 뒤에서 드는 달빛이 윤곽에 걸린다
    m = alpha(robe)
    deep = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
    lay(one, x * 0, [NIGHT[1]], deep & (y < oy - 21))
    for a, b, c in (((ox - 20, oy - 43), (ox - 17, oy - 31), NIGHT[3]), ((ox - 15, oy - 44), (ox - 14, oy - 34), NIGHT[2]), ((ox - 3, oy - 36), (ox - 6, oy - 22), NIGHT[2]), ((ox + 1, oy - 36), (ox + 2, oy - 22), NIGHT[2]),
                    ((ox + 4, oy - 36), (ox + 8, oy - 23), NIGHT[3]), ((ox + 9, oy - 44), (ox + 14, oy - 31), NIGHT[3]), ((ox - 4, oy - 48), (ox, oy - 41), NIGHT[3]), ((ox + 3, oy - 48), (ox, oy - 41), NIGHT[3])):
        one.line([a, b], c)
    # 허리띠와 옥고리
    one.line([(ox - 5, oy - 39), (ox + 5, oy - 39)], BLUE[3]).line([(ox - 1, oy - 38), (ox - 2, oy - 31)], RED[2]).rect(ox - 2, oy - 37, 3, 3, TEAL[2])
    one.rect(ox - 8, oy - 80, 6, 2, RED[2]).px(ox - 7, oy - 80, RED[3])
    # 비껴 든 갈대
    rd = Cv(w, h)
    # 갈대까지 검으면 낫으로 보인다. 이것만 달빛을 받는다
    rd.line([(ox - 20, oy - 46), (ox - 32, oy - 62)], PAPER[2]).line([(ox - 20, oy - 46), (ox - 15, oy - 40)], PAPER[2])
    blade(rd, (ox - 25, oy - 53), (ox - 30, oy - 55), (ox - 35, oy - 49), 1.0, (TEAL[1], TEAL[2], TEAL[3]))
    plume(rd, ox - 32, oy - 61, 14, -1, (ROCK[4], IVORY[2], IVORY[3]), 0.3, 0.45, 1.9)
    one.paste(rd.outline(NIGHT[0]), 0, 0)
    paste_in(cv, one, cx - ox, foot - oy)
    # 물에 비친 다리와 발밑의 고리 물결
    for j in range(2, 13):
        if j % 3:
            cv.rect(cx - 1 + round(math.sin(j * 1.4)), foot + j, 3 if j < 5 else 9 + (j % 2) * 4, 1, NIGHT[1]) if j < 5 else cv.rect(cx - 7 + round(math.sin(j) * 2), foot + j, 13, 1, NIGHT[2])
    for rx, ry, c in ((9, 2, IVORY[3]), (17, 4, BLUE[4])):
        for a in range(0, 360, 3):
            if (a // 24) % 3:
                cv.px(round(cx + math.cos(math.radians(a)) * rx), round(foot + math.sin(math.radians(a)) * ry), c)


RING = (240, 180, 214, 62)  # 학이 춤추며 눕힌 갈대 자리


def ground(cv: Cv) -> np.ndarray:
    """학이 맴돌며 춤춘 자리. 갈대가 소용돌이처럼 한쪽으로 누웠다. 둘레는 식은 진흙"""
    x, y = mesh(BW, BH)
    cx, cy, rx, ry = RING
    n = fbm(x, y, 22, 4, 15601, 3) - 0.5
    seam = 112 + np.round(fbm(x, x * 0, 14, 9, 15602, 2) * 5) - 4 * np.clip(np.abs(x - 240) / 240, 0, 1)
    lay(cv, clean(np.clip(np.floor(1.9 + n * 3.0 - np.clip((y - 206) / 30, 0, 1)), 0, 2), 3), [NIGHT[2], NIGHT[3], STEEL[1]], y >= seam)
    dx, dy = (x - cx) / rx, (y - cy) / ry
    rad, ang = np.hypot(dx, dy), np.arctan2(dy, dx)
    # 결은 바깥으로 조금씩 풀리는 나선을 따른다
    turn = rad * 13 + ang * 0.55
    lay_ = fbm(turn * 3 + 30, (ang + math.pi) * (3 + rad * 6), 0.8, 2.6, 15603, 2)
    broad = fbm(x, y, 46, 12, 15604, 2) - 0.5
    lit = np.clip(1 - np.hypot((x - 205) / 150, (y - 136) / 34), 0, 1)
    # 가운데는 결을 눌러 조용히 두고 둘레로 갈수록 또렷해진다
    lev = 2.35 + (lay_ - 0.5) * (0.9 + 1.9 * np.clip(rad, 0, 1) ** 2) + broad * 0.9 + lit * 0.9 - np.clip(rad - 0.66, 0, 1) * 2.6 - np.clip((y - 218) / 34, 0, 1) * 0.7
    m = (rad < 1 + n * 0.10 + (lay_ - 0.5) * 0.12) & (y >= seam)
    lay(cv, clean(np.clip(np.floor(lev), 0, 3), 2), [ROCK[3], ROCK[4], IVORY[1], ROCK[5]], m)
    return np.where(m, 1 - rad, -1.0)


def laid(cv: Cv, inside: np.ndarray) -> None:
    """눕힌 갈대의 낱대와 가장자리로 풀려 나간 끝, 진흙의 그루터기"""
    cx, cy, rx, ry = RING
    r = rng(15620)
    for i in range(640):
        # 절반 가까이는 가장자리에 놓아 둥근 선을 흩뜨린다
        a, q = r.uniform(0, 2 * math.pi), math.sqrt(r.uniform(0.02, 0.80)) if i % 5 < 2 else r.uniform(0.86, 1.07)
        s = 0.6 + 0.6 * (math.sin(a) * q + 1) / 2
        ln = r.uniform(7, 17) * s
        # 가운데는 바탕과 가까운 색으로만 놓아 조용히 둔다
        c = (ROCK[5], IVORY[1], ROCK[4])[i % 3] if q < 0.86 else (IVORY[2], PAPER[1], ROCK[4], ROCK[2])[i % 4]
        for k in range(round(ln)):
            aa = a + k / (rx * max(q, 0.2)) * 1.0
            qq = q + (0.0009 * k if q < 0.86 else 0.0036 * k)
            px, py = round(cx + math.cos(aa) * rx * qq), round(cy + math.sin(aa) * ry * qq)
            if 0 <= px < BW and 113 <= py < BH and (inside[py, px] > -0.5 or q >= 0.86):
                cv.px(px, py, c)
    # 둘레에 이삭째 누운 갈대. 이것이 있어야 모래판이 아니라 눕힌 갈대로 보인다
    # 몹이 서는 위아래 가운데는 비우고 양옆에 몰아 둔다
    rim_ = (194, 201, 208, 215, 222, 229, 236, 306, 313, 320, 327, 334, 341, 348, 355, 3, 11, 19, 27, 35, 43, 51, 59, 121, 129, 137, 145, 153, 161, 169, 177, 186)
    for i, deg in enumerate(sorted(rim_, key=lambda d: math.sin(math.radians(d)))):
        a, q, s = math.radians(deg), 0.92 + 0.05 * (i % 3), 0.7 + 0.6 * (math.sin(math.radians(deg)) + 1) / 2
        span, tip = round((22 + i % 4 * 3) * s), round(13 * s)
        one = like_bg()
        for k in range(span + tip):
            aa, qq = a + k / rx * 0.9, q + 0.0018 * k
            px, py = cx + math.cos(aa) * rx * qq, cy + math.sin(aa) * ry * qq
            if k < span:
                one.px(round(px), round(py), PAPER[2] if k % 7 else ROCK[3])
                continue
            fat = 0.5 + 2.4 * s * math.sin(math.pi * min(1.0, 0.16 + 0.84 * (k - span) / tip))
            for j in range(-round(fat), round(fat) + 1):
                # 이삭의 털이 뒤로 처진다
                one.px(round(px - abs(j) * 0.6), round(py) + j, IVORY[3] if j < 0 else IVORY[2] if j < fat * 0.6 else ROCK[4])
        m = alpha(one)
        # 아랫줄이 맨 윗줄로 돌아 나오지 않게 한 줄을 채워 민다
        lay(cv, np.zeros((BH, BW)), [ROCK[2]], np.pad(m, ((1, 0), (0, 0)))[:-1] & ~m)
        cv.paste(one, 0, 0)
    yy = 116.0
    while yy < BH + 4:
        s = (yy - 50) / 80
        xx = r.uniform(0, 10)
        while xx < BW:
            px, py = int(xx), int(yy + r.uniform(-2, 2))
            if 0 <= py < BH and inside[py, min(px, BW - 1)] < -0.5 and r.random() < 0.7:
                if r.random() < 0.55:
                    stub(cv, px, py, round(2 + 2.6 * s * r.uniform(0.7, 1.2)), (NIGHT[1], ROCK[3], IVORY[2]))
                else:
                    ln = round(3 + 5 * s)
                    cv.line([(px, py), (px + ln, py - 1)], (ROCK[3], ROCK[4])[int(r.integers(2))])
            xx += r.uniform(8, 20) * s
        yy += 5 * s + 1.5


def one_foot(cv: Cv) -> None:
    """물가에서 마당으로 걸어온 한쪽 발자국"""
    for i, (px, py) in enumerate(((222, 116), (232, 122), (244, 129), (258, 137), (274, 146))):
        track(cv, px, py, ROCK[2])


def curtain(cv: Cv, xs: Sequence[tuple[float, float, float]], foot: float, seed: int, ln: float, line: str = NIGHT[0], ears: Sequence[str] = HUSK, wide: int = 2, leafs: Sequence[str] = BLADE, fat: float = 1.7,
            cane: Sequence[str] = STALK) -> None:
    """양옆에 우거진 가까운 갈대. 한 대씩 테두리를 두르며 겹친다. xs는 (x, 키, 기울기)"""
    r = rng(seed)
    for i, (px, tall, lean) in enumerate(xs):
        # 큰 캔버스 전체에 테두리를 두르면 느리므로 제 둘레만 잘라 그린다
        span = round(tall * 0.42) + 30
        x0, y0 = round(px) - span, round(foot - tall - ln) - 6
        one = Cv(span * 2, round(tall + ln) + 10)
        stalk(one, span, foot - y0, tall, lean, seed + i, ln * r.uniform(0.85, 1.15), 1 if lean >= 0 else -1, ears, cane, leafs, wide, 3, 0.26, fat)
        part = like(one)
        paste_in(part, cv, -x0, -y0) if x0 < 0 or y0 < 0 else part.paste(cv.im.crop((x0, y0, x0 + one.w, y0 + one.h)), 0, 0)
        over(part, one, line)
        paste_in(cv, part, x0, y0)


def bg() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    sky(cv)
    geese(cv)
    # 안개에 잠긴 먼 갈대밭의 등성이
    i = np.arange(BW, dtype=float)
    for base, c, seed in ((60, BLUE[2], 1), (64, NIGHT[3], 2)):
        line = base + 3 * np.sin(i * 0.02 + seed * 2) + 2 * np.sin(i * 0.053 + seed) + (rng(15410 + seed).random(BW) * 2.4)
        lay(cv, x * 0, [c], (y >= np.round(line)[None, :]) & (y < 100))
    sea(cv, SEA, 92, 15420)
    pool(cv)
    crane(cv, MOON[0], 99)
    # 물 양옆으로 가까워지는 갈대
    sea(cv, 92, 114, 15430, (MOON[0] + 6, 102))
    inside = ground(cv)
    laid(cv, inside)
    one_foot(cv)
    return finish(cv)


def finish(cv: Cv) -> Cv:
    # 양옆의 가까운 갈대숲. 화면 끝으로 갈수록 높다
    curtain(cv, [(92, 38, 5), (80, 50, -3), (68, 62, 6), (57, 56, -4)], 132, 15701, 17, ears=SILVER, wide=1, fat=1.2, cane=(NIGHT[2], ROCK[3], ROCK[4]), leafs=(NIGHT[1], NIGHT[2], NIGHT[3]))
    curtain(cv, [(392, 40, -4), (404, 54, 4), (416, 62, -5), (428, 70, 5)], 132, 15711, 17, ears=SILVER, wide=1, fat=1.2, cane=(NIGHT[2], ROCK[3], ROCK[4]), leafs=(NIGHT[1], NIGHT[2], NIGHT[3]))
    curtain(cv, [(46, 92, 8), (34, 78, -6), (24, 112, 9), (10, 100, 6), (0, 124, 7)], 156, 15721, 26)
    curtain(cv, [(440, 92, -8), (452, 80, 5), (462, 114, -9), (474, 102, -5), (482, 124, -6)], 156, 15731, 26)
    tufts(cv, [(92, 134, 8), (80, 134, 9), (68, 135, 10), (57, 135, 10), (392, 134, 8), (404, 135, 9), (416, 135, 10), (428, 135, 11), (6, 159, 13), (24, 159, 14), (40, 159, 12), (442, 159, 12), (456, 158, 13), (474, 159, 15)], 15740)
    for px, py in ((74, 152), (408, 152)):
        warm(cv, px, py)
    for one, px, py in ((lamp(0), 74, 158), (lamp(1).flip(), 408, 158), (skiff(), 30, 190), (duck(), 454, 184), (bundle(), 22, 238), (geomungo(), 438, 218), (nest(), 66, 236)):
        shade(cv, px, py - 2, round(one.w * 0.9), 7)
        paste_in(cv, one, px - one.w // 2, py - one.h + 1)
    tufts(cv, [(4, 239, 14), (46, 240, 9), (98, 240, 6), (392, 240, 7), (412, 240, 10), (430, 240, 14), (450, 240, 18), (470, 240, 20)], 15750)
    return cv


# 등불이 닿아 따뜻해지는 색
FAINT = {ROCK[4]: PAPER[0], IVORY[1]: ROCK[5], STEEL[1]: IVORY[0], NIGHT[3]: STEEL[1], NIGHT[2]: STEEL[0]}
WARM = {ROCK[3]: PAPER[0], PAPER[0]: PAPER[1], ROCK[5]: PAPER[2], IVORY[0]: ROCK[3], STEEL[1]: ROCK[2], STEEL[0]: ROCK[1]}


def warm(cv: Cv, cx: int, cy: int) -> None:
    """갈대 등이 땅에 떨구는 따뜻한 빛"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 12, 3, 15760, 2) - 0.5
    d = np.hypot((x - cx) / 44, (y - cy) / 15) + n * 0.6
    # 바깥은 옅게, 안쪽은 짙게 두 단계로 물들인다
    for limit, tint in ((1.15, FAINT), (0.62, WARM)):
        m = (clean((d < limit).astype(float), 2) > 0) & (y > 122)
        cv.paste(Image.fromarray(np.where(m[:, :, None], np.array(cv.recolor(tint).im), 0).astype(np.uint8), "RGBA"), 0, 0)


def shade(cv: Cv, cx: int, cy: int, w: int, h: int) -> None:
    """소품 발치의 그늘. 반투명을 쓰지 않으므로 정해 둔 색으로 바꾼다"""
    x, y = mesh(cv.w, cv.h)
    m = ((x - cx) / (w / 2)) ** 2 + ((y - cy) / (h / 2)) ** 2 < 1
    dim = cv.recolor({ROCK[5]: ROCK[3], IVORY[1]: ROCK[3], ROCK[4]: ROCK[2], ROCK[3]: ROCK[1], STEEL[1]: NIGHT[2], NIGHT[3]: NIGHT[1], NIGHT[2]: NIGHT[1]})
    cv.paste(Image.fromarray(np.where(m[:, :, None], np.array(dim.im), 0).astype(np.uint8), "RGBA"), 0, 0)


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
WAY = {(5, 6), (5, 7), (5, 8), (6, 8), (6, 9), (5, 9), (6, 6), (6, 7), (6, 10), (6, 11), (6, 12), (5, 10), (5, 11), (5, 12)} | {(i, j) for i in range(7, 15) for j in (6, 9)} | {(13, 7), (13, 8), (14, 7), (14, 8), (14, 10), (14, 11), (14, 12)}


def cell(name: str, i: int, j: int, fw: int, fh: int) -> Image.Image:
    return Image.open(OUT / name).convert("RGBA").crop((i * fw, j * fh, (i + 1) * fw, (j + 1) * fh))


def mob(k: int) -> Image.Image:
    # 이 사냥터의 몹이 아직 없으면 있는 몹을 세운다
    if (OUT / f"mobs_{ID}.png").exists():
        return cell(f"mobs_{ID}.png", 0, k % 6, 48, 48)
    return cell("mobs_frogpond.png", 0, k % 4, 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리"""
    who = "cranescholar" if (SHEETS / "boss_cranescholar.json").exists() else "stork"
    box = json.loads((SHEETS / f"boss_{who}.json").read_text(encoding="utf-8"))
    return cell(f"boss_{who}.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(15900)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    way = {p for p in WAY if not solid(*p)}
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            else:
                if (i, j) in way:
                    near = [(i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j)]
                    mask = sum(1 << k for k, p in enumerate(near) if p not in way and not solid(*p))
                    name = f"edge{mask}" if mask else f"path{r.integers(4)}"
                else:
                    name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    cv.im.alpha_composite(dark)
    things = [(ps[f"{ID}_{n}"].im, i, j) for n, i, j in (
        ("seat", 11, 3), ("duck", 6, 2), ("lamp0", 7, 3), ("lamp1", 16, 6), ("bundle", 4, 5), ("geomungo", 15, 9), ("nest", 4, 7), ("skiff", 14, 7),
        ("bundle", 12, 9), ("duck", 8, 9), ("lamp0", 4, 9), ("nest", 13, 10), ("bundle", 15, 4), ("skiff", 8, 10))]
    things.append((chest(False).im, 11, 7))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 5), (9, 7), (6, 6), (7, 8)))]
    things += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 4), (14, 5), (13, 6), (10, 9), (15, 10), (12, 8), (4, 8)))]
    boss, ox, oy = lord()
    if king:
        things.append((boss, 11, 4))
    for im, i, j in sorted(things, key=lambda q: q[2]):
        px, py = i * T + 12, (j + 2) * T + 21
        if im is boss:
            shade_oval(cv, px, py, 60, 12)
            paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
            continue
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(back: Cv, king: bool) -> Cv:
    """king이면 왕과 몹 셋, 아니면 몹 다섯"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), 32, 61, px, py) for k, (px, py) in enumerate(((198, 176), (196, 226), (132, 138), (128, 206)))]
    if king:
        who.append((*lord(), 336, 200))
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((1, 262, 150), (2, 254, 196), (0, 268, 230))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((0, 276, 146), (1, 270, 214), (2, 334, 134), (3, 338, 180), (5, 330, 230))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 길, 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 9), rng(15950)
    for j in range(9):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 11 else f"{ID}_path{r.integers(4)}" if i < 16 else f"{ID}_top{r.integers(2)}"], i * T, j * T)
    return cv


def wide_bg(back: Cv) -> Image.Image:
    """넓은 화면에서 좌우로 뒤집어 이어 붙인 모습"""
    im = Image.new("RGBA", (BW * 2, BH))
    flip = ImageOps.mirror(back.im)
    im.paste(flip.crop((BW // 2, 0, BW, BH)), (0, 0))
    im.paste(back.im, (BW // 2, 0))
    im.paste(flip.crop((0, 0, BW // 2, BH)), (BW // 2 + BW, 0))
    return im


def gather(out: Path) -> None:
    """미리보기를 한 장에 모은다"""
    ims = {n: Image.open(out / f"{n}.png") for n in ("map", "map_seat", "tiles", "battle", "battle_king", "props")}
    gap = 12
    cols = ("map", "map_seat", "tiles"), ("battle", "battle_king", "props")
    left = max(ims[n].width for n in cols[0])
    big = Image.new("RGB", (left + gap + max(ims[n].width for n in cols[1]), max(sum(ims[n].height + gap for n in c) for c in cols)), NIGHT[0])
    for names, x0 in zip(cols, (0, left + gap)):
        at = 0
        for n in names:
            big.paste(ims[n], (x0, at))
            at += ims[n].height + gap
    big.save(out / "all.png")


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("path", 4)) for i in range(n)} | {f"{ID}_edge{i}" for i in range(1, 16)}
PROP_SIZES = {"bundle": (46, 62), "geomungo": (72, 38), "nest": (50, 36), "skiff": (76, 56), "lamp0": (32, 60), "lamp1": (32, 60), "duck": (36, 78), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=MUD)
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_seat.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(wide_bg(back), out / "bg_wide.png", 2)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(plain_field(ts).im, out / "field.png", 2)
        gather(out)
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
