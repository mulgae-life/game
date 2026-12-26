"""대숲(bamboo)의 타일, 소품, 전투 배경을 그린다. 한 번의 칼질에 비스듬히 잘린 청록 대나무 숲이다.

실행: python3 tools/art/place_bamboo.py [미리보기 폴더]
- 출력: public/assets/의 tiles_bamboo·props_bamboo(png)와 bg_bamboo.png, tools/art/sheets/의 json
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
from place_frogpond import dome
from place_spiderwood import gather, limb, over, put, rim, scatter, within
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ground_uv, ink, lay, mesh, paste_in, rng, stone, tube

ID = "bamboo"
TEAL, WATER, IVORY, GRASS, LEAF = PAL["teal"], PAL["water"], PAL["ivory"], PAL["grass"], PAL["leaf"]
STEEL, ROCK, HAIR, DIRT, PAPER = PAL["steel"], PAL["rock"], PAL["hair"], PAL["dirt"], PAL["paper"]
BRASS, RED, FIRE, FOX, NIGHT, BLUE, LACQ = PAL["brass"], PAL["red"], PAL["fire"], PAL["fox"], PAL["night"], PAL["blue"], PAL["lacquer"]
WHITE = PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
JADE = [WATER[0], TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
DEEP = [WATER[0], WATER[0], TEAL[0], TEAL[1], TEAL[2]]
OLD = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
DRY = [DIRT[0], ROCK[3], PAPER[0], PAPER[1], PAPER[2]]
STRAW = [DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
STONE = [STEEL[0], ROCK[1], IVORY[0], STEEL[2], IVORY[1], IVORY[2]]
BLADE = [STEEL[1], STEEL[2], STEEL[3], STEEL[4], WHITE]


# ---------------------------------------------------------------- 붓. 대나무 줄기와 댓잎

def culm(cv: Cv, foot: tuple[float, float], top: tuple[float, float], r: float, ramp: list[str], gap: float, phase: float, seed: int,
         cut: float | None = None, edge: str | None = INK, full: bool = False, bend: float = 0.0, taper: float = 0.0, flat: float = 0.5, mark: str | None = None, low: float = 0.0) -> None:
    """대나무 한 줄기. 마디마다 흰 가루 띠와 그늘이 있다. cut을 주면 위 끝을 그 기울기로 비스듬히 벤 단면을 보이고, low는 아래 끝의 기울기다"""
    (x0, y0), (x1, y1) = foot, top
    pad = r * 3 + abs(bend) + 4
    ax, ay = max(0, math.floor(min(x0, x1) - pad)), max(0, math.floor(min(y0, y1) - pad))
    bx, by = min(cv.w, math.ceil(max(x0, x1) + pad)), min(cv.h, math.ceil(max(y0, y1) + pad))
    if bx <= ax or by <= ay:
        return
    one = Cv(bx - ax, by - ay)
    x, y = mesh(one.w, one.h)
    x, y = x + ax, y + ay
    ln = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
    s = (x - x0) * ux + (y - y0) * uy
    a = -(x - x0) * uy + (y - y0) * ux - bend * np.sin(np.clip(s / ln, 0, 1) * math.pi)
    k = (s - phase) % gap
    near = np.minimum(k, gap - k)
    body = r * (1 - taper * np.clip(s / ln, 0, 1))
    rad = body + (near < 1.1) * min(0.9, r * 0.22)
    u = a / rad
    n = fbm(a * 1.0 + 30, s + 40, max(1.2, r * 0.4), 13, seed, 2) - 0.5
    lev = 2.75 - u * 1.75 + (np.abs(u + 0.42) < 0.2) * 0.75 - (u > 0.72) * 0.5 + n * 1.3
    lev = np.where(k < 1.1, lev + 1.0, np.where(gap - k <= 1.1, lev - 1.7, np.where(gap - k < 1.1 + r * 0.45, lev - 0.55, lev)))
    m = (np.abs(u) <= 1) & (s >= low * a)
    lev = np.where((s < low * a + 1.6) & (low != 0), 0, lev)
    q = s - ln - (cut or 0) * a
    m &= q <= 0
    lay(one, np.clip(np.floor(lev), 0, 4), ramp, m)
    if mark:
        lay(one, x * 0, [mark], m & (k < 1.1) & (u < 0.1))
    if cut is not None:
        half = flat * np.sqrt(np.clip(body**2 - a * a, 0, None))
        d = np.hypot(a / body, q / (flat * body))
        face = (np.abs(a) <= body) & (np.abs(q) <= np.maximum(half, 0.8))
        lay(one, np.where(a < body * 0.2, 1, 0), [PAPER[3], IVORY[3]], face)
        if r >= 3:
            lay(one, (q > 0).astype(float), [ramp[1], ramp[0]], face & (d < 0.6))
    if edge:
        part = Cv(one.w, one.h).paste(cv.im.crop((ax, ay, bx, by)), 0, 0)
        lay(cv, np.zeros((one.h, one.w)), [edge], rim(alpha(one)) & (full | alpha(part)), ax, ay)
    cv.paste(one, ax, ay)


def leaf_pts(x: float, y: float, deg: float, ln: float, wide: float) -> list[tuple[int, int, bool]]:
    """댓잎 하나가 덮는 픽셀과 그 픽셀이 빛을 받는 쪽인지. 뿌리 쪽이 넓고 끝이 바늘처럼 뾰족하다"""
    ca, sa = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    out: dict[tuple[int, int], bool] = {}
    for i in np.arange(0, ln + 0.01, 0.5):
        h = wide * math.sin(math.pi * (i / ln) ** 0.55) if i else 0
        for j in np.arange(-h, h + 0.01, 0.5):
            out[(round(x + ca * i - sa * j), round(y + sa * i + ca * j))] = ca * j - sa * j * 0.6 < 0.1
    return [(a, b, c) for (a, b), c in out.items()]


def leaf(cv: Cv, x: float, y: float, deg: float, ln: float, wide: float, lit: str, dark: str) -> None:
    for a, b, up in leaf_pts(x, y, deg, ln, wide):
        cv.px(a, b, lit if up else dark)


def spray(cv: Cv, x: float, y: float, way: int, size: float, ramp: Sequence[str], seed: int, n: int = 6, wide: float = 0.095) -> None:
    """잔가지 끝에서 부챗살로 늘어진 댓잎 한 무더기. ramp는 어두운 색부터 넷"""
    g = rng(seed)
    degs = np.linspace(4, 128, n) + g.uniform(-9, 9, n)
    for i, k in enumerate(g.permutation(n)):
        d = degs[k] if way > 0 else 180 - degs[k]
        ln = size * g.uniform(0.72, 1.12)
        step = 0 if i < n // 3 else 1 if i < n * 2 // 3 else 2
        a, b = x + way * (n - k) * size * 0.05, y - (n - k) * size * 0.02
        # 잎마다 밑에 그늘을 받쳐 겹친 잎이 한 장의 넓은 잎으로 뭉치지 않게 한다
        leaf(cv, a, b + 1, d, ln, max(0.5, ln * wide), ramp[0], ramp[0])
        leaf(cv, a, b, d, ln, max(0.5, ln * wide), ramp[step + 1], ramp[step])


def sprig(cv: Cv, x: float, y: float, way: int, reach: float, size: float, ramp: Sequence[str], seed: int, edge: str | None = INK, twig: str = LEAF[1], n: int = 3) -> None:
    """줄기의 마디에서 뻗은 가지. 끝과 중간의 n곳에서 가는 잎이 셋씩 갈라져 늘어진다"""
    one = Cv(cv.w, cv.h)
    g = rng(seed)
    at = lambda t: (x + way * reach * t, y - reach * 0.5 * math.sin(t * 2.2))
    one.line([tuple(map(round, at(t))) for t in np.linspace(0, 1, 6)], twig)
    # 잎이 굵거나 한데 붙으면 장갑 낀 손으로 보인다. 잎은 두 줄 굵기로 두고 무리 사이를 띄운다
    for i in range(n):
        a, b = at(0.34 + 0.66 * i / max(1, n - 1))
        for d, part, k in ((96, 0.72, 1), (20, 0.95, 2), (58, 1.1, 3)):
            d, ln = d + g.uniform(-7, 7), size * part * g.uniform(0.9, 1.1)
            leaf(one, a, b, d if way > 0 else 180 - d, ln, max(0.6, ln * 0.062), ramp[k], ramp[k - 1])
    if edge:
        over(cv, one, edge)
    else:
        cv.paste(one, 0, 0)


def sasa(cv: Cv, cx: float, foot: float, size: float, ramp: Sequence[str], seed: int, n: int = 7, edge: str = INK, full: bool = False) -> None:
    """발치에 돋은 조릿대. 잎이 부챗살로 위를 향해 벌어진다"""
    g = rng(seed)
    one = Cv(cv.w, cv.h)
    order = sorted(range(n), key=lambda k: -abs(k - (n - 1) / 2))
    for i, k in enumerate(order):
        t = (k - (n - 1) / 2) / max(1, (n - 1) / 2)
        ln = size * (1 - abs(t) * 0.28) * g.uniform(0.85, 1.12)
        step = 0 if i < n // 3 else 1 if i < n * 2 // 3 else 2
        leaf(one, cx + t * size * 0.22 + 1, foot, -90 + t * 74, ln, max(0.6, ln * 0.11), ramp[0], ramp[0])
        leaf(one, cx + t * size * 0.22, foot, -90 + t * 74, ln, max(0.6, ln * 0.11), ramp[step + 1], ramp[step])
    over(cv, one, edge, full)


SASA = (TEAL[0], TEAL[1], TEAL[2], TEAL[3])


# ---------------------------------------------------------------- 타일

# 떨어진 댓잎. 가운데가 굵고 양 끝이 뾰족하다
FALLEN = [[(0, 1), (1, 1), (2, 0), (3, 0), (4, 0)], [(0, 0), (1, 0), (2, 1), (3, 1), (4, 1)], [(0, 0), (1, 0), (2, 0), (3, 0)], [(0, 2), (1, 1), (2, 1), (3, 0)], [(0, 0), (1, 1), (2, 1), (3, 2)]]
LITTER = [PAPER[0], GRASS[4], ROCK[3], IVORY[1], GRASS[2], PAPER[0], GRASS[5], ROCK[3]]


def floor(var: int, plain: bool = False) -> Cv:
    """잿빛 흙에 밝기가 같은 묵은 댓잎이 겹겹이 깔려 회록색으로 보인다. 그 위에 갓 떨어진 잎이 몇 장 있다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, IVORY[0])
    r = rng(9100, var)
    # 넓은 얼룩으로 깔거나 빛깔이 많으면 위장 무늬로 보인다. 잎 모양의 가는 줄로만 섞는다
    for k, (x, y) in enumerate(scatter(9110 + var, 19, 3.1)):
        c = STEEL[1] if k % 5 == 4 else GRASS[3]
        for a, b, _ in leaf_pts(x, y, float(r.choice((-20, -10, 9, 18))), r.uniform(5, 8), 0.5):
            cv.px(a % T, b % T, c)
    for k, (x, y) in enumerate(scatter(9130 + var, 6 if not plain else 3, 5.2)):
        for a, b in FALLEN[(k * 2 + var) % len(FALLEN)]:
            cv.px((x + a) % T, (y + b) % T, LITTER[(k * 3 + var) % len(LITTER)])
    return cv


def footprint(cv: Cv, x: int, y: int, rows: Sequence[str]) -> None:
    cv.grid(x, y, rows, {"d": ROCK[1], "m": ROCK[2], "l": IVORY[1]})


def extra(var: int) -> Cv:
    cv = floor(var * 3 + 1, plain=True)
    if var == 0:
        # 비스듬히 베인 대나무 토막. 오른쪽 끝에 하얀 단면이 보인다
        for x, y, w in ((4, 16, 14), (3, 15, 3), (15, 15, 5)):
            cv.rect(x, y, w, 1, ROCK[1])
        cv.grid(2, 8, [".kkkkkkkkkkkkkkk....", "khhhhwdhhhhhhhhwkk..", "khmmmwdmmmmmmmkwwwk.", "kmmmmwdmmmmmmkwkkkwk", "kmdddmkddddddkwkkwwk", "ksssssksssssskwwwwk.", ".kkkkkkkkkkkkkkkkk.."],
                {"k": WATER[0], "h": TEAL[3], "m": TEAL[2], "d": TEAL[1], "s": TEAL[0], "w": IVORY[3]})
        return cv
    # 앞발은 앞으로, 뒷발은 옆으로 디딘 보법의 자국. 앞축과 뒤축이 떨어져야 발자국으로 보인다
    footprint(cv, 3, 1, ["..ddd..", ".dmmmd.", "dmmmmmd", "dmmmmdl", "dmmmmdl", ".dmmdl.", ".dddl..", "..ll...", ".dddd..", ".dmmdl.", ".dmmdl.", "..ddl.."])
    footprint(cv, 8, 14, [".ddd..dddd...", "dmmmddmmmmdd.", "dmmmddmmmmmmd", "dmmddlddmmmmd", ".ddll..ldddd.", "........llll."])
    return cv


def wall_top(var: int) -> Cv:
    """위에서 내려다본 댓잎 지붕. 세 갈래 잎이 겹친다. 칸 끝에 걸친 잎은 두 칸이 같고 가운데 잎과 달빛 받은 잎만 다르다"""
    cv = Cv(T, T)
    # 잎 사이의 틈까지 어두우면 같은 구멍이 되풀이되어 보인다
    cv.rect(0, 0, T, T, TEAL[0])
    g, own = rng(9200), rng(9201, var)
    # 줄을 맞춰 놓으면 넓게 깔았을 때 가로줄이 보인다
    spots = [(a, b, g) for a, b in scatter(9202, 17, 4.6, 0.8) if not (7 <= a <= 16 and 0 <= b <= 14)]
    spots += [(a, b, own) for a, b in (((9, 3), (14, 8), (9, 13)), ((13, 2), (9, 8), (15, 13)))[var]]
    # 그리는 차례로 겹치면 칸의 위아래 끝에서 층이 끊긴다. 뿌리에서 가까운 잎이 언제나 위에 오게 한다
    depth = np.full((T, T), 99.0)
    for a, b, q in spots:
        # 옆으로 누운 잎이 많으면 물결로 보인다
        for d in (50, 130, 90):
            deg, ln = d + q.uniform(-12, 12), q.uniform(7, 9)
            lit = own.random() < 0.26
            pts = {(x, y) for x, y, _ in leaf_pts(a, b, deg, ln, 1.5)}
            for x, y in sorted(pts):
                if y - b < depth[y % T, x % T]:
                    depth[y % T, x % T] = y - b
                    low = (x + 1, y) not in pts or (x, y + 1) not in pts and d == 90
                    cv.px(x % T, y % T, WATER[0] if low else LEAF[1] if lit and (x - 1, y) not in pts else TEAL[0])
    return cv


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸(24x48). 빽빽한 대나무. 두 칸이 만나는 24줄 언저리는 줄기의 자리가 모든 번호에서 같다"""
    h = T * 2
    cv = Cv(T, h)
    cv.rect(0, 0, T, h, WATER[0])
    # 어둠 속의 먼 줄기. 양 끝에 걸친 것은 모든 번호가 같다
    for a, ph in ((0, 7), (8, 11 + var), (16, 4 + var * 3), (24, 7)):
        culm(cv, (a, 48), (a, 0), 1.6, [WATER[0], WATER[0], WATER[1], WATER[1], TEAL[0]], 11, ph, 9300 + var, None, None)
    cut = var == 1
    for k, (a, r, ramp, ph) in enumerate(((4.0, 2.8, JADE, (6, 9, 13)[var]), (19.8, 2.7, JADE, (12, 5, 8)[var]), (11.9, 3.7, OLD if var == 2 else JADE, (9, 14, 4)[var]))):
        # 위아래로만 조금 휘어 가운데의 자리를 지킨다
        dx, dn = ((0.8, -0.6, 0.4), (-0.5, 0.5, 0.0), (-0.8, 0.3, -0.6))[var][k], ((-0.4, 0.5, 0.0), (0.4, -0.3, 0.4), (0.3, 0.0, -0.4))[var][k]
        one = Cv(T, h)
        if cut:
            y1 = 13.5 - (a - 12) * 0.62
            culm(one, (a, 27), (a, y1), r, ramp, 13, ph, 9310 + k, 0.62, WATER[0], True, flat=0.62)
        else:
            culm(one, (a, 27), (a + dx, -2), r, ramp, 13, ph, 9310 + k + var * 3, None, WATER[0], True)
        culm(one, (a + dn, 50), (a, 24), r, ramp, 40, (12, 20, 16)[(k + var) % 3], 9340 + k + var * 3, None, WATER[0], True)
        cv.paste(one, 0, 0)
    if cut:
        # 잘려 나간 자리로 달빛이 새고, 위 토막은 비켜 선다
        for k, (a, r) in enumerate(((5.4, 2.7), (13.4, 3.4), (21.0, 2.0))):
            culm(cv, (a, 6.5 - (a - 12) * 0.5), (a, -4), r, JADE, 9, 5 + k, 9330 + k, None, WATER[0], True)
    # 처진 댓잎. 칸의 끝을 넘는 것은 모든 번호가 같다
    cv.rect(0, 0, T, 2, TEAL[0])
    for ox in (0, T):
        spray(cv, ox - 1, 0, 1, 8, (WATER[0], TEAL[0], TEAL[1], TEAL[2]), 9350, 5)
        spray(cv, ox + 1, 0, -1, 8, (WATER[0], TEAL[0], TEAL[1], TEAL[2]), 9351, 5)
    for k, (a, way, size) in enumerate((((9, 1, 10), (17, -1, 8)), ((12, -1, 6),), ((18, 1, 8), (6, -1, 10)))[var]):
        spray(cv, a, 0, way, size, (WATER[0], TEAL[0], TEAL[1], TEAL[2]), 9355 + var * 3 + k, 5)
    # 발치. 양 끝의 조릿대는 모든 번호가 같고 맨 아래 두 줄은 바닥의 댓잎과 섞인다
    cv.rect(0, 44, T, 4, WATER[0])
    for ox in (0, T):
        sasa(cv, ox, 47, 9, (TEAL[0], TEAL[0], TEAL[1], TEAL[2]), 9360, 7, WATER[0])
    if var == 0:
        # 막 돋은 죽순. 껍질 끝마다 푸른 잎이 삐져나온다
        put(cv, Cv(9, 15).grid(0, 0, ["....g....", "...gG....", "...gGg...", "...lmG...", "..glmd...", "..Glmd...", "..llmdg..", "..lmmGd..", ".glmGmd..", ".Glmmmd..", ".llmmmdg.", ".lmmmdGd.", ".lmmmmdd.", ".llmmmdd.", "..mmmdd.."],
                               {"g": LEAF[4], "G": LEAF[3], "l": DIRT[4], "m": ROCK[4], "d": ROCK[2]}), 9, 33, WATER[0])
    else:
        sasa(cv, (12, 11, 13)[var], 47, (8, 11, 8)[var], SASA, 9361 + var, 7, WATER[0])
    for i in range(T):
        deep = (i * 5 + var * 3) % 7
        cv.px(i, 46, TEAL[1] if deep in (1, 4) else WATER[0] if deep in (0, 2) else TEAL[0]).px(i, 47, GRASS[3] if deep in (0, 3, 5) else ROCK[2] if deep in (1, 4) else TEAL[0])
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

def litter(cv: Cv, cx: float, cy: float, rx: float, ry: float, seed: int) -> None:
    """소품의 발치에 쌓인 흙과 마른 댓잎"""
    one = Cv(cv.w, cv.h)
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 2.6, 2, seed, 2) - 0.5
    m = (np.hypot((x - cx) / rx, (y - cy) / ry) + n * 0.25 < 1) & (y < cv.h - 1)
    lay(one, clean(np.clip(np.floor(2.4 - (x - cx) / rx * 0.8 - (y - cy) / ry * 1.3 + n * 1.6), 0, 3)), [LEAF[0], GRASS[1], GRASS[3], GRASS[4]], m)
    g = rng(seed)
    for k in range(max(2, int(rx * 0.6))):
        a, b = cx + g.uniform(-0.8, 0.8) * rx, cy + g.uniform(-0.5, 0.6) * ry
        leaf(one, a, b, g.choice((-20, 12, 160, 200)), g.uniform(4, 6), 0.7, (PAPER[1], TEAL[2], GRASS[5])[k % 3], (PAPER[0], TEAL[1], GRASS[2])[k % 3])
    over(cv, one)


def sheaf(cv: Cv, cx: float, y0: float, y1: float, r: float, seed: int, slope_top: float | None = None, slope_low: float | None = None) -> np.ndarray:
    """둥글게 만 짚단. 위아래 끝을 기울기대로 벨 수 있다"""
    x, y = mesh(cv.w, cv.h)
    u = (x - cx) / r
    wave = np.sqrt(np.clip(1 - u * u, 0, 1))
    m = (np.abs(u) <= 1) & (y >= y0 + (x - cx) * (slope_top or 0)) & (y <= y1 + (x - cx) * (slope_low or 0) + (wave * 1.6 if slope_low is None else 0))
    n = fbm(x, y, 1.0, 11, seed, 2) - 0.5
    lay(cv, np.clip(np.floor(3.5 - u * 1.9 + n * 3.4), 0, 5), STRAW, m)
    return m


def dummy() -> Cv:
    """칼 연습을 하는 짚단. 근심스러운 얼굴이 그려져 있고 위 토막이 비스듬히 잘려 미끄러진다"""
    cv = Cv(34, 54)
    x, y = mesh(34, 54)
    limb(cv, [(16, 52, 2.4), (16, 36, 2.2)], [DIRT[0], DIRT[1], DIRT[2], DIRT[3]], 9400, 0.6)
    # 아래 토막과 단면
    one = Cv(34, 54)
    m = sheaf(one, 15, 27, 43, 8.4, 9401, -0.5)
    lay(one, x * 0, [DIRT[0]], m & np.isin(np.round(y - np.sqrt(np.clip(1 - ((x - 15) / 8.4) ** 2, 0, 1)) * 1.6), (33, 40)))
    lay(one, x * 0, [PAPER[3]], m & np.isin(np.round(y - np.sqrt(np.clip(1 - ((x - 15) / 8.4) ** 2, 0, 1)) * 1.6), (32, 39)) & (x % 3 < 2))
    q = y - 27 + (x - 15) * 0.5
    lay(one, ((x * 3 + y * 5) % 7 < 2).astype(float), [IVORY[3], PAPER[2]], (np.abs((x - 15) / 8.4) <= 1) & (np.abs(q) <= 3.6 * np.sqrt(np.clip(1 - ((x - 15) / 8.4) ** 2, 0, 1))))
    # 옆구리의 칼자국
    for a, b, w in ((9, 37, 8), (15, 46 - 9, 6)):
        for i in range(w):
            one.px(a + i, b - i // 2, INK).px(a + i, b + 1 - i // 2, PAPER[3])
    over(cv, one)
    # 위 토막. 벤 선을 따라 오른쪽 위로 밀려났다
    one = Cv(34, 54)
    for i, (a, b) in enumerate(((13, 3), (16, 1), (19, 2), (22, 4), (24, 3))):
        one.line([(18 + (i - 2), 9), (a + 0, b)], STRAW[3 + i % 3]).line([(19 + (i - 2), 9), (a + 1, b)], STRAW[1 + i % 2])
    m = sheaf(one, 18, 7, 21.5, 8.2, 9402, None, -0.5)
    band = np.round(y - np.sqrt(np.clip(1 - ((x - 18) / 8.2) ** 2, 0, 1)) * 1.4)
    lay(one, np.clip(np.floor(2.4 - (x - 18) / 8.2 * 1.5), 0, 3), RED, m & np.isin(band, (9, 10)))
    for a, b in ((13, 14), (20, 14)):
        one.rect(a, b, 3, 1, INK).rect(a + (a < 16), b + 1, 2, 2, INK)
    one.line([(12, 12), (15, 11)], INK).line([(20, 11), (23, 12)], INK)
    one.dots([(16, 19), (17, 18), (18, 18), (19, 19)], INK)
    over(cv, one)
    # 띠의 매듭 꼬리와 식은땀
    one = Cv(34, 54)
    one.grid(26, 9, [".rr..", "rrrrr", ".rdRR", "..d.R"], {"r": RED[2], "d": RED[1], "R": RED[3]})
    over(cv, one)
    cv.dots([(9, 14)], WATER[4]).rect(8, 15, 2, 2, WATER[3])
    litter(cv, 16, 50.6, 13, 2.8, 9405)
    one = Cv(34, 54)
    for a, b, c, d in ((4, 49, 11, 46), (22, 48, 29, 49), (24, 46, 30, 44)):
        one.line([(a, b), (c, d)], PAPER[2])
    over(cv, one)
    return ink(cv)


def sword(cv: Cv, tip: tuple[float, float], hilt: tuple[float, float], grip: list[str], tassel: str | None, seed: int, wide: float = 1.9) -> None:
    """칼 한 자루. tip은 땅에 박힌 쪽, hilt는 칼자루의 끝이다"""
    (x0, y0), (x1, y1) = tip, hilt
    ln = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
    at = lambda s, a: (x0 + ux * s - uy * a, y0 + uy * s + ux * a)
    g = ln - 11
    one = Cv(cv.w, cv.h)
    one.poly([tuple(map(round, at(0, -wide))), tuple(map(round, at(g, -wide))), tuple(map(round, at(g, wide))), tuple(map(round, at(0, wide)))], STEEL[2])
    one.line([tuple(map(round, at(0, -wide * 0.8))), tuple(map(round, at(g, -wide * 0.8)))], WHITE).line([tuple(map(round, at(0, 0))), tuple(map(round, at(g, 0)))], STEEL[4])
    over(cv, one)
    one = Cv(cv.w, cv.h)
    tube(one, [(*at(g + 1, 0), 1.7), (*at(ln, 0), 1.7)], grip, seed, 0.2)
    for s in range(int(g) + 4, int(ln), 3):
        one.line([tuple(map(round, at(s, -1.4))), tuple(map(round, at(s + 1, 1.4)))], grip[-1])
    over(cv, one)
    one = Cv(cv.w, cv.h)
    one.line([tuple(map(round, at(g, -4))), tuple(map(round, at(g, 4)))], BRASS[2], 2).line([tuple(map(round, at(g + 1, -4))), tuple(map(round, at(g + 1, 1)))], BRASS[3])
    a, b = map(round, at(ln, 0))
    one.rect(a - 1, b - 1, 3, 3, BRASS[2]).px(a - 1, b - 1, BRASS[3]).px(a + 1, b + 1, BRASS[0])
    over(cv, one)
    if tassel:
        ramp = {"red": RED, "blue": BLUE[1:]}[tassel]
        one = Cv(cv.w, cv.h)
        limb(one, [(a + 1, b + 1, 0.8), (a + 4, b + 4, 0.8), (a + 5, b + 9, 1.4), (a + 6, b + 13, 1.0)], ramp[1:], seed, 0.2, None)
        over(cv, one)


def shard(cv: Cv, x0: float, y0: float, x1: float, y1: float, wide: float = 2.0) -> None:
    """부러진 칼날. 위 끝이 톱니처럼 깨졌다"""
    ln = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
    at = lambda s, a: (round(x0 + ux * s - uy * a), round(y0 + uy * s + ux * a))
    one = Cv(cv.w, cv.h)
    one.poly([at(0, -wide), at(ln, -wide), at(ln - 4, -wide * 0.2), at(ln - 1, wide * 0.5), at(ln - 5, wide), at(0, wide)], STEEL[2])
    one.line([at(0, -wide * 0.8), at(ln, -wide * 0.8)], WHITE).line([at(0, 0), at(ln - 4, 0)], STEEL[4])
    over(cv, one)


def swords() -> Cv:
    """진 사람들이 두고 간 부러진 칼들. 흙무더기에 꽂혔다"""
    cv = Cv(48, 46)
    sword(cv, (22, 42), (17, 5), [DIRT[0], DIRT[1], DIRT[3]], "red", 9420)
    shard(cv, 31, 42, 35, 17)
    sword(cv, (13, 42), (5, 15), [NIGHT[1], BLUE[1], BLUE[3]], None, 9421)
    sword(cv, (33, 43), (42, 13), [HAIR[0], HAIR[1], HAIR[3]], "blue", 9422)
    shard(cv, 20, 43, 25, 27, 1.8)
    litter(cv, 23, 41, 21, 4.4, 9425)
    # 떨어진 칼끝
    one = Cv(48, 46)
    one.poly([(30, 41), (40, 39), (39, 42), (31, 43)], STEEL[2]).line([(30, 41), (40, 39)], WHITE)
    over(cv, one)
    return ink(cv)


def cup(cv: Cv, x: int, y: int) -> None:
    one = Cv(cv.w, cv.h)
    one.grid(x, y, ["iggggi", "Wwwwwi", "Wwwwii", ".wwii."], {"i": IVORY[1], "g": BRASS[2], "W": WHITE, "w": IVORY[3]})
    over(cv, one)


def steam(cv: Cv, x: int, y: int, flip: bool = False) -> None:
    rows = ["..w..", ".ww..", ".w...", ".ww..", "..ww.", "...w.", "..ww.", "..w.."]
    cv.grid(x, y, [q[::-1] for q in rows] if flip else rows, {"w": IVORY[3]})


def teaset(cv: Cv, x: int, y: int) -> None:
    """옻칠한 소반 위의 질주전자와 찻잔 둘. (x, y)는 소반의 왼쪽 위다"""
    one = Cv(cv.w, cv.h)
    for a in (3, 21):
        one.rect(x + a, y + 3, 3, 5, LACQ[1]).rect(x + a, y + 3, 1, 5, LACQ[3])
    one.oval(x, y, 27, 6, LACQ[1]).oval(x, y - 1, 27, 6, LACQ[3]).oval(x + 2, y, 23, 4, LACQ[2])
    over(cv, one)
    one = Cv(cv.w, cv.h)
    px, py = x + 10, y - 4
    one.line([(px - 6, py - 3), (px - 3, py + 1)], ROCK[3], 2).px(px - 7, py - 4, ROCK[4])
    dome(one, px + 0.5, py, 5.4, 4.6, [HAIR[0], ROCK[1], ROCK[2], ROCK[3], ROCK[4]])
    one.rect(px - 2, py - 5, 6, 1, ROCK[4]).rect(px, py - 7, 2, 2, ROCK[4])
    one.dots([(px - 2, py - 8), (px - 1, py - 9), (px, py - 10), (px + 1, py - 10), (px + 2, py - 10), (px + 3, py - 9), (px + 4, py - 8), (px + 5, py - 6), (px + 5, py - 5), (px - 3, py - 6)], DIRT[4])
    over(cv, one)
    cup(cv, x + 17, y - 1)


def tea() -> Cv:
    """넓적한 돌 위의 찻상. 김이 오른다"""
    cv = Cv(40, 38)
    stone(cv, 20, 30, 17.5, 7.6, 9430, STONE, 7, 0.4, 0.72)
    litter(cv, 6, 35, 5, 1.8, 9431)
    litter(cv, 34, 35.2, 4.6, 1.8, 9432)
    teaset(cv, 7, 20)
    ink(cv)
    steam(cv, 25, 8)
    return cv


GLOW = [[FOX[0], FOX[1], FIRE[2], FIRE[3]], [FOX[1], FIRE[2], FIRE[3], FIRE[4]]]


def lamp(k: int) -> Cv:
    """굵은 왕대를 비스듬히 베어 세운 등. 초승달과 동그라미로 뚫은 창에서 불빛이 샌다"""
    cv = Cv(26, 48)
    x, y = mesh(26, 48)
    culm(cv, (20.4, 44), (20.4, 29), 2.6, OLD, 9, 5, 9440, 0.62)
    culm(cv, (10.5, 44), (10.5, 9.6), 7.4, JADE, 12.6, 4.5, 9441, 0.62, flat=0.5)
    # 단면 속에도 불빛이 고인다
    d = np.hypot((x - 10.5) / 7.4, (y - 9.6 + (x - 10.5) * 0.62) / 3.7)
    lay(cv, np.clip(np.floor(3.9 - d * 5), 0, 3), GLOW[k], d < 0.6)
    # 창
    moon = (np.hypot(x - 10, y - 21) <= 4.6) & (np.hypot(x - 12.4, y - 19.6) > 3.7)
    holes = moon
    for a, b, q in ((14, 19, 1.0), (7, 32, 1.4), (12, 34, 1.9), (15, 30, 0.8), (9, 38, 1.0)):
        holes = holes | (np.hypot(x - a, y - b) <= q + 0.2)
    lay(cv, x * 0, [TEAL[0]], np.roll(holes, 1, 1) | np.roll(holes, -1, 1) | np.roll(holes, 1, 0) | np.roll(holes, -1, 0))
    lay(cv, np.clip(np.floor(3.6 - np.hypot((x - 10) / 9, (y - 25) / 14) * 2.0), 1, 3), GLOW[k], holes)
    if k:
        lay(cv, x * 0, [FIRE[4]], holes)
        lay(cv, x * 0, [WHITE], moon & (y > 19) & (x < 9))
    litter(cv, 12, 44.4, 11, 2.4, 9446)
    ink(cv)
    # 뚫린 위로 떠오르는 불티
    return cv.dots([(12, 3), (8, 1), (16, 1)] if k else [(10, 2), (15, 3)], FIRE[3])


def tie(cv: Cv, x: int, y: int) -> None:
    """대를 엇걸어 묶은 검은 노끈"""
    cv.grid(x - 2, y - 2, ["k...k", ".kkk.", ".kkkh", ".kkk.", "k...k"], {"k": HAIR[0], "h": HAIR[2]})


def fence() -> Cv:
    """대나무 울타리. 기둥마다 위 끝을 비스듬히 베었고 하나는 칼에 동강 났다"""
    cv = Cv(54, 40)
    for k, (a, top) in enumerate(((13.5, 13), (27, 21), (40.5, 11))):
        culm(cv, (a, 37), (a, top), 2.2, DEEP, 12, 4 + k * 3, 9450 + k, 0.6)
    for k, b in enumerate((18, 29)):
        culm(cv, (-2, b + 0.5), (56, b - 0.5), 2.0, OLD, 17, 7 + k * 8, 9453 + k)
    for k, (a, top) in enumerate(((6, 7), (20, 9), (34, 6), (48, 8))):
        culm(cv, (a, 37), (a, top), 3.0, JADE, 13, 5 + k * 4 % 9, 9456 + k, 0.6)
    for a in (6, 20, 34, 48):
        for b in (18, 29):
            tie(cv, a, b)
    litter(cv, 9, 37, 8, 1.8, 9462)
    litter(cv, 44, 37, 8, 1.8, 9463)
    # 동강 나 떨어진 위 토막
    culm(cv, (18, 36), (31, 34), 2.4, OLD, 8, 4, 9461, 0.6, full=True)
    return ink(cv)


def bell() -> Cv:
    """휘어진 대나무 끝에 매단 풍경. 종 아래의 종잇조각이 바람에 날린다"""
    cv = Cv(30, 50)
    x, y = mesh(30, 50)
    pts = smooth([(6, 46, 2.3), (5.4, 30, 2.1), (5, 14, 1.8), (8, 6, 1.4), (14, 3.4, 1.1), (19, 6, 0.8)], 8)
    limb(cv, [(6, 46, 2.3), (5.4, 30, 2.1), (5, 14, 1.8), (8, 6, 1.4), (14, 3.4, 1.1), (19, 6, 0.8)], JADE[1:], 9470, 0.3)
    for i in (5, 11, 17, 23):
        a, b, q = pts[i]
        cv.rect(round(a - q), round(b), round(q * 2) + 1, 1, WATER[0]).rect(round(a - q), round(b) - 1, round(q * 2), 1, TEAL[3])
    cv.rect(19, 7, 1, 5, RED[2])
    # 놋종
    one = Cv(30, 50)
    half = np.interp(y, [11, 13, 16, 22, 25, 27], [1.4, 4.0, 5.2, 5.8, 7.0, 7.4])
    u = (x - 19) / half
    m = (np.abs(u) <= 1) & (y >= 11) & (y <= 26 + np.sqrt(np.clip(1 - u * u, 0, 1)) * 1.4)
    lay(one, np.clip(np.floor(2.7 - u * 1.9 + (np.abs(u + 0.45) < 0.14) * 0.9), 0, 4), [BRASS[0], BRASS[0], BRASS[1], BRASS[2], BRASS[3]], m)
    lay(one, x * 0, [BRASS[0]], m & np.isin(y, (15, 23)))
    one.dots([(17, 18), (19, 17), (21, 18), (17, 20), (21, 20), (19, 21)], BRASS[0]).px(16, 18, FIRE[4])
    over(cv, one)
    one = Cv(30, 50)
    one.rect(19, 27, 1, 5, HAIR[1]).rect(18, 29, 3, 2, BRASS[2])
    for i in range(13):
        a = 17 + round(math.sin(i * 0.42) * 1.6 + i * 0.24)
        one.rect(a, 32 + i, 5, 1, IVORY[3]).px(a, 32 + i, WHITE).px(a + 4, 32 + i, IVORY[2])
        if i in (0, 12):
            one.rect(a, 32 + i, 5, 1, RED[2])
    over(cv, one)
    sasa(cv, 10, 46, 6, SASA, 9476, 5)
    litter(cv, 8, 46.4, 7, 2.2, 9478)
    ink(cv)
    # 바람 줄기
    return cv.line([(25, 22), (28, 21)], IVORY[2]).line([(9, 17), (11, 16)], IVORY[2])


SEAT = (158, 142)


def banner(w: int, h: int, seed: int, way: int, wind: float = 1.0) -> Cv:
    """아무것도 쓰지 않은 긴 깃발. 세로로 주름이 지고 아래 끝이 바람에 들린다"""
    cv = Cv(w + 16, h + 6)
    x, y = mesh(cv.w, cv.h)
    t = np.clip(y / h, 0, 1)
    off = way * wind * (np.sin(t * 5.2 + 0.3) * 1.5 * t + t**2.2 * 5) + (8 if way > 0 else 8)
    low = h - 3 + np.sin((x - off) / w * 5 + seed) * 1.6
    s = (x - off) / w
    m = (s >= 0) & (s < 1) & (y <= low)
    fold = np.sin(s * 7.5 + t * 3.6 + seed) * 0.5 + np.sin(t * 9 - s * 3) * 0.45
    n = fbm(x, y, 3, 14, seed, 2) - 0.5
    lev = 3.35 + fold * 0.95 - s * 0.9 + n * 1.3
    lay(cv, np.clip(np.floor(lev), 0, 4), [STEEL[2], IVORY[1], IVORY[2], IVORY[3], IVORY[3]], m)
    # 가장자리의 먹빛 띠
    lay(cv, x * 0, [WATER[1]], m & ((s < 1.6 / w) | (y < 2)))
    lay(cv, x * 0, [WATER[0]], m & (s > 1 - 1.6 / w))
    return cv


def seat() -> Cv:
    """당랑 검객의 자리. 단칼에 비스듬히 벤 왕대가 병풍처럼 서고 그 앞에 대를 엮은 평상을 놓았다"""
    w, h = SEAT
    cv = Cv(w, h)
    slash = lambda a: 62 - (a - 24) * 0.42
    # 뒷줄의 왕대. 벤 단면이 한 줄로 올라간다
    for k, a in enumerate(range(32, 130, 11)):
        culm(cv, (a + 5, 120), (a + 5, slash(a + 5) - 9), 4.6, DEEP, 23, 3 + (k * 7) % 19, 9500 + k, 0.42, flat=0.5)
    for k, a in enumerate((32, 45, 59, 73, 87, 101, 114, 126)):
        r = (6.2, 6.8, 7.0, 6.6, 7.2, 6.8, 6.4, 6.0)[k]
        culm(cv, (a, 122), (a, slash(a)), r, OLD if k in (2, 6) else JADE, 27, (5, 16, 9, 21, 3, 13, 23, 8)[k], 9510 + k, 0.42, flat=0.52, mark=IVORY[2])
    for k, (a, b, way, reach) in enumerate(((59, 84, -1, 22), (126, 49, -1, 24), (87, 78, 1, 22))):
        sprig(cv, a + way * 6, b, way, reach, 14, SASA, 9520 + k * 4)
    # 깃대와 무늬 없는 깃발
    for k, (a, way, top, ln) in enumerate(((15, -1, 5, 92), (143, 1, 5, 92))):
        culm(cv, (a, 132), (a, top), 2.2, OLD, 19, 6 + k * 7, 9540 + k, 0.5)
        culm(cv, (a - way * 3, top + 7), (a + way * 13, top + 5), 1.4, DRY, 8, 3, 9542 + k)
        one = Cv(w, h)
        paste_in(one, banner(17, ln, 9545 + k, -way, 0.6), a + (way < 0) * -14 - 8 + (way > 0) * -2, top + 8)
        over(cv, one)
        cv.rect(a + way * 2 - 1, top + 5, 3, 5, RED[2]).rect(a + way * 9 - 1, top + 5, 3, 5, RED[2])
        one = Cv(w, h)
        for i, c in enumerate((RED[1], RED[2], RED[3])):
            limb(one, [(a + i - 1, top + 2, 0.7), (a - way * 5 + i, top + 4 + i, 0.7), (a - way * 9 + i, top + 1 + i * 2, 0.7)], [c], 9550, 0, None)
        over(cv, one)
    # 평상의 다리
    for a in (22, 56, 102, 136):
        culm(cv, (a, 138), (a, 118), 4.2, DEEP, 15, 8, 9560 + a)
    # 평상의 윗면. 반으로 쪼갠 대를 가로로 깔아 뒤로 갈수록 좁아 보인다
    x, y = mesh(w, h)
    one = Cv(w, h)
    for k, b in enumerate((103, 107, 111, 115.4, 120.2)):
        in_ = 16 - k * 2.6
        culm(one, (6 + in_, b), (152 - in_, b), 2.2 + k * 0.16, DRY, 31, 7 + (k * 13) % 29, 9570 + k, edge=DIRT[0], full=True)
    over(cv, one)
    # 앞 가장자리의 굵은 대와 묶은 끈
    culm(cv, (3, 126.4), (155, 126.4), 4.4, JADE, 26, 11, 9580, mark=IVORY[2])
    for a, way in ((4, 1), (154, -1)):
        one = Cv(w, h)
        one.oval(a - 3, 122, 7, 10, IVORY[3]).oval(a - 1, 124, 4, 6, TEAL[0])
        over(cv, one)
    for a in (22, 56, 102, 136):
        for i in range(-3, 4, 2):
            cv.line([(a + i, 121), (a + i, 131)], HAIR[0]).line([(a + i + 1, 122), (a + i + 1, 130)], HAIR[2] if i < 0 else HAIR[1])
    # 짚방석
    one = Cv(w, h)
    for d in (3, 2, 1, 0):
        q = np.hypot((x - 79.5) / 27.4, (y - 109.5 - d) / 6)
        lay(one, np.where(d, 1, 3 + (np.floor(q * 7) % 2 == 0) - (x > 88)), STRAW, q <= 1)
    over(cv, one)
    # 찻상과 진 사람들의 칼
    teaset(cv, 112, 109)
    for k, (a, b, c, d, t) in enumerate(((30, 136, 24, 108, "red"), (12, 137, 7, 112, None), (40, 138, 47, 114, None))):
        sword(cv, (a, b), (c, d), [[DIRT[0], DIRT[1], DIRT[3]], [NIGHT[1], BLUE[1], BLUE[3]], [HAIR[0], HAIR[1], HAIR[3]]][k], t, 9591 + k)
    litter(cv, 26, 137, 22, 3.2, 9595)
    litter(cv, 132, 137, 20, 3.0, 9596)
    for a, s, seed in ((9, 7, 9600), (149, 8, 9601), (118, 9, 9602)):
        sasa(cv, a, 139, s, SASA, seed)
    ink(cv)
    steam(cv, 131, 96)
    return cv


def props() -> dict[str, Cv]:
    out = {"dummy": dummy(), "swords": swords(), "tea": tea(), "fence": fence(), "bell": bell(), "seat": seat()} | {f"lamp{k}": lamp(k) for k in range(2)}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

SEAM = 104
MID = 240
HAZE = [WATER[0], WATER[1], WATER[2], WATER[3], WATER[4], STEEL[4]]


def slash_y(a: float) -> float:
    """숲을 통째로 가른 칼금. 오른쪽으로 갈수록 높다"""
    return 60 - (a - MID) * 0.17


def haze(cv: Cv) -> None:
    """빈터에 고인 옅은 안개. 땅에 가까운 가운데가 가장 밝고 위와 양옆은 밤이다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 60, 10, 9601, 3) - 0.5
    d = np.hypot((x - MID) / 2.2, (y - 92) * 0.95)
    # 칼금을 따라 빛이 샌다. 앞쪽 왕대의 벌어진 틈이 여기서 밝아진다
    gleam = np.exp(-(((y - slash_y(x) + 2) / 9) ** 2)) * np.clip((np.abs(x - MID) - 60) / 90, 0, 1)
    lay(cv, clean(np.clip(np.floor(6.2 - d / 20 + n * 2.0 + gleam * 3.2), 1, 5), 2), HAZE)


def fade(cv: Cv, m: np.ndarray, step: int) -> None:
    """안개 색을 step만큼 옮긴다. 먼 줄기(-)와 빛줄기(+)에 쓴다"""
    arr = np.array(cv.im)
    out = np.zeros_like(arr)
    for i, c in enumerate(HAZE):
        hit = m & (arr[:, :, :3] == rgba(c)[:3]).all(2)
        out[hit] = rgba(HAZE[max(0, min(len(HAZE) - 1, i + step))])
    cv.paste(Image.fromarray(out, "RGBA"), 0, 0)


def far_grove(cv: Cv) -> None:
    """안개 속에 끝없이 선 먼 대나무. 마디가 줄기마다 끊어져 보인다"""
    x, y = mesh(BW, BH)
    g = rng(9610)
    for gap, lo, hi, step in ((7, 0.5, 1.0, -1), (13, 1.2, 1.9, -1)):
        m, at = np.zeros(x.shape, bool), -4.0
        while at < BW + 4:
            q, c, ph = g.uniform(lo, hi), at + (y - 60) * g.uniform(-0.04, 0.04), g.uniform(0, 14)
            m |= (np.abs(x - c) <= q) & ((y + ph) % 14 >= 1.4)
            at += gap * g.uniform(0.6, 1.4)
        fade(cv, m & (y < SEAM + 2), step)


def moon(cv: Cv) -> None:
    """칼날 같은 초승달. 어두운 쪽도 희미하게 보인다"""
    x, y = mesh(BW, BH)
    cx, cy, r = 306, 30, 19
    d = np.hypot(x - cx, y - cy)
    n = fbm(x, y, 9, 4, 9621, 2) - 0.5
    lay(cv, x * 0, [WATER[2]], d < r + 11 + n * 12)
    lay(cv, x * 0, [WATER[3]], d < r + 5 + n * 5)
    lay(cv, x * 0, [WATER[2]], d <= r)
    lit = (d <= r) & (np.hypot(x - cx - 8.6, y - cy + 5.4) > r * 0.90)
    lay(cv, (d > r - 3).astype(float), [IVORY[3], WHITE], lit)


def beams(cv: Cv) -> None:
    """벤 자리로 비스듬히 새어 드는 달빛"""
    x, y = mesh(BW, BH)
    for x0, x1, w in ((292, 214, 8), (326, 262, 5), (256, 164, 5), (352, 310, 4)):
        t = (y - 34) / 72
        fade(cv, (t > 0) & (t < 1.02) & (np.abs(x - (x0 + (x1 - x0) * t)) <= w * (0.5 + 0.8 * t)), 1)


MISTED = [WATER[1], WATER[2], WATER[2], TEAL[2], WATER[3]]
NEARER = [WATER[0], WATER[1], TEAL[1], TEAL[2], TEAL[3]]


def grove(cv: Cv) -> None:
    """한 칼에 잘린 숲. 밑동은 칼금에 맞추어 단면을 보이고, 가장자리의 위 토막은 칼금을 따라 비켜 미끄러진다"""
    g = rng(9630)
    for ramp, gap, lo, hi, clear, foot, edge in ((MISTED, 13, 1.6, 2.4, 26, SEAM - 1, None), (NEARER, 24, 2.8, 4.0, 48, SEAM + 3, WATER[0])):
        at = 4.0
        while at < BW:
            r, ph, seed = g.uniform(lo, hi), g.uniform(0, 18), int(g.integers(1, 9000))
            off = abs(at - MID)
            if off > clear:
                cut = slash_y(at) + g.uniform(-1.5, 1.5)
                culm(cv, (at, foot + g.uniform(-2, 3)), (at, cut), r, ramp, 19, ph, seed, 0.6, edge, True, flat=0.6)
                if off > 118 + g.uniform(-14, 14):
                    slide = g.uniform(3, 6)
                    culm(cv, (at + slide, cut - 7 - slide * 0.2), (at + slide + g.uniform(-1, 1), -6), r, ramp, 19, ph - 9, seed, None, edge, True, low=0.6)
                    if r > 2.8 and g.random() < 0.8:
                        way = 1 if g.random() < 0.5 else -1
                        within(cv, round(at) - 30, 0, 60, 90, lambda c: sprig(c, 30 + slide, g.uniform(14, 36), way, 9, 9, (WATER[0], WATER[1], TEAL[0], TEAL[1]), seed, None, TEAL[0], 2))
            at += gap * g.uniform(0.7, 1.3)


def toppled(cv: Cv) -> None:
    """잘려 기울어진 위 토막들"""
    for k, (a, b, c, d, r) in enumerate(((152, 104, 118, 44, 3.0), (318, 105, 348, 66, 2.8))):
        culm(cv, (c, d), (a, b), r, NEARER, 17, 5 + k * 4, 9650 + k, -0.5, WATER[0], True)


def swordsman(cv: Cv) -> None:
    """왼쪽을 보고 선 당랑 검객의 그림자. 더듬이, 삿갓, 등의 칼들, 두 낫, 말려 올라간 배가 왕의 그림과 같다. 칸은 116x82, 발은 (58, 78)"""
    lit, dark = STEEL[4], [NIGHT[0]]

    def layer(*tubes: list[tuple[float, float, float]], polys: Sequence[list[tuple[int, int]]] = ()) -> None:
        one = Cv(cv.w, cv.h)
        for pts in tubes:
            tube(one, smooth(pts, 8), dark, 9660, 0.0)
        for pts in polys:
            one.poly(pts, NIGHT[0])
        # 몸 위에 겹친 자리까지 밝게 두르면 가슴이 어지럽다
        inner = np.array(cv.im)[:, :, :3] == rgba(NIGHT[0])[:3]
        line = rim(alpha(one))
        lay(cv, np.zeros((cv.h, cv.w)), [lit], line & ~inner.all(2))
        lay(cv, np.zeros((cv.h, cv.w)), [WATER[2]], line & inner.all(2))
        cv.paste(one, 0, 0)

    # 등에 멘 칼. 칼자루마다 코등이가 있다
    for a, b, c, d in ((66, 38, 74, 7), (68, 38, 85, 13), (69, 39, 93, 23)):
        ln = math.hypot(c - a, d - b)
        ux, uy = (c - a) / ln, (d - b) / ln
        gx, gy = c - ux * 8, d - uy * 8
        layer([(a, b, 1.5), (c, d, 1.5)], [(gx + uy * 3.6, gy - ux * 3.6, 1.1), (gx - uy * 3.6, gy + ux * 3.6, 1.1)])
    # 말려 올라간 배와 그 마디
    layer([(66, 60, 6.0), (78, 64, 5.6), (88, 58, 4.0), (93, 47, 0.7)])
    for pts in ([(75, 59), (74, 68)], [(81, 58), (83, 67)], [(85, 55), (90, 60)], [(88, 51), (92, 54)]):
        cv.line(pts, WATER[1])
    # 바람에 날리는 도포 자락과 두 다리
    layer([(50, 67, 2.2), (49, 76, 2.2)], [(63, 67, 2.2), (64, 76, 2.2)], [(45, 77, 1.5), (52, 77, 1.5)], [(60, 77, 1.5), (68, 77, 1.5)])
    layer(polys=[[(47, 38), (63, 35), (70, 43), (69, 53), (74, 64), (82, 69), (72, 71), (66, 69), (58, 72), (50, 69), (42, 71), (47, 56), (44, 46)]])
    # 목에 감은 띠와 턱이 뾰족한 얼굴
    layer(polys=[[(40, 23), (63, 23), (62, 30), (56, 36), (49, 40), (45, 35), (40, 31)]])
    layer([(47, 9, 0.9), (42, 4, 0.9), (34, 3, 0.9), (27, 9, 0.7)], [(51, 9, 0.9), (56, 4, 0.9), (63, 3, 0.9), (69, 9, 0.7)])
    layer(polys=[[(29, 23), (38, 16), (46, 8), (52, 8), (61, 16), (71, 24), (60, 27), (39, 27)]])
    # 앞의 낫은 치켜들고 뒤의 낫은 땅으로 늘어뜨렸다. 팔은 짧게 꺾이고 날은 곧게 뻗어야 촉수로 보이지 않는다
    for arm, blade, shine in (([(50, 43, 3.0), (38, 48, 2.8), (29, 42, 2.4)], [(29, 43, 2.4), (24, 32, 3.7), (18, 20, 3.0), (9, 9, 0.5)], (1.6, 0.6)),
                              ([(60, 44, 3.4), (53, 57, 3.0), (41, 57, 2.6)], [(42, 57, 2.4), (31, 62, 3.6), (22, 69, 2.8), (13, 79, 0.5)], (-0.8, 1.5))):
        layer(arm, blade)
        pts = smooth(blade, 10)
        # 날 안쪽에만 달빛이 든다
        for (a, b, q), (c, d, _) in zip(pts, pts[1:]):
            ln = max(1e-6, math.hypot(c - a, d - b))
            for t in (0.35, 0.6):
                cv.px(round(a + (d - b) / ln * q * t * -1), round(b - (c - a) / ln * q * t * -1), STEEL[3] if t > 0.5 else STEEL[2])
        a, b, _ = arm[-1]
        cv.line([(round(a - 2), round(b + shine[0])), (round(a + 2), round(b + shine[1]))], IVORY[2])
    # 삿갓의 결과 옷깃, 허리띠
    for a in (36, 43, 49, 56, 63):
        cv.line([(49, 9), (a, 25)], WATER[1])
    cv.line([(33, 25), (66, 25)], WATER[2])
    for pts in ([(47, 41), (54, 50)], [(62, 39), (55, 51)], [(55, 60), (52, 68)], [(62, 58), (68, 68)]):
        cv.line(pts, WATER[1])
    cv.line([(48, 53), (69, 51)], RED[2]).line([(48, 54), (69, 52)], RED[1]).line([(56, 54), (53, 64)], RED[2]).line([(58, 54), (60, 65)], RED[2]).line([(59, 54), (61, 64)], RED[1])
    cv.line([(50, 39), (57, 36), (64, 36), (68, 40)], RED[2]).line([(51, 40), (57, 37), (64, 37), (67, 41)], RED[1])
    # 그늘 속의 외눈
    cv.grid(42, 29, ["yyyy", "ywky", ".yy."], {"y": FIRE[3], "w": FIRE[4], "k": NIGHT[0]})


def boulder(cv: Cv) -> None:
    """검객이 디디고 선 너럭바위"""
    within(cv, 180, 86, 120, 30, lambda c: (stone(c, 60, 18, 42, 9, 9670, [STEEL[0], STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]], 12, 0.3, 0.8)))


def low_mist(cv: Cv) -> None:
    """땅에 깔려 밑동을 가리는 안개. 가운데일수록 짙다"""
    x, y = mesh(BW, BH)
    g = rng(9680)
    n = fbm(x, y, 6, 3, 9681, 2) - 0.5
    puffs = sorted(((float(a), g.uniform(97, 104), g.uniform(16, 34), g.uniform(2.4, 4.6)) for a in g.uniform(60, 420, 34)), key=lambda q: q[1])
    for a, b, rx, ry in puffs:
        if abs(a - MID) < 44 and b < 101:
            continue
        near = abs(a - MID) < 110
        d = np.hypot((x - a) / rx, (y - b) / ry) + n * 0.6
        lay(cv, ((y - b) / ry + n < -0.1).astype(float), [WATER[3], WATER[4]] if near else [WATER[2], WATER[3]], (d < 1) & (y < SEAM + 2))


def ground(cv: Cv) -> None:
    """댓잎이 깔린 회록색 빈터. 가운데는 밝기가 같은 두 빛깔만 쓴다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    side = np.clip(np.hypot((x - 240) / 250, (y - 168) / 98), 0, 1.4)
    seam = SEAM - 1 + np.round(fbm(x, x * 0, 6, 9, 9701, 2) * 3)
    n = fbm(u, v, 24, 5, 9702, 3) - 0.5
    lev = 3.6 + n * (0.5 + side * 2.0) - np.clip(side - 0.66, 0, 1) * 5.4
    lev = clean(np.clip(np.floor(np.where(y < seam + 2, lev - 1, lev)), 0, 3), 3)
    where = y >= seam
    lay(cv, lev, [WATER[0], TEAL[0], GRASS[2], IVORY[0]], where)
    # 이끼는 큰 덩이 몇 곳에만 둔다. 세 빛깔이 잘게 섞이면 위장 무늬로 보인다
    # 풀빛 몹이 서는 가운데는 덜 낀다
    moss = clean((fbm(u, v, 34, 4.2, 9703, 3) > 0.70 - side * 0.13).astype(float), 2) > 0
    lay(cv, x * 0, [GRASS[3]], where & moss & (lev == 3))
    # 묵은 댓잎. 바닥과 밝기가 같아 가까이서만 보인다
    old = rng(9707)
    for k in range(900):
        px, py = int(old.integers(2, BW - 12)), int(old.integers(107, BH - 4))
        c = (GRASS[3], STEEL[1], GRASS[3], ROCK[3], GRASS[3])[k % 5]
        if lev[py, px] == 3:
            leaf(cv, px, py, float(old.choice((-14, 8, 20, 168, 190))), 3 + (py - 100) / 24, 0.5 if py < 160 else 0.8, c, c)
    pool = 1 - np.hypot((x - 232) / 180, (y - 104) / 40)
    lit = clean((fbm(u, v, 14, 1.4, 9704, 2) * 0.9 + pool * 0.55 > 0.84).astype(float), 2) > 0
    lay(cv, x * 0, [IVORY[1]], where & lit & (pool > 0) & (y > seam + 1))
    cool = clean((fbm(u, v, 11, 1.1, 9705, 2) + pool * 0.5 > 1.02).astype(float), 2) > 0
    lay(cv, x * 0, [STEEL[3]], where & cool & (pool > 0) & (y > seam + 1))
    g = rng(9710)
    for k in range(460):
        px, py = int(g.integers(2, BW - 12)), int(g.integers(108, BH - 5))
        mid = 70 < px < 410 and py > 112
        if mid and g.random() < 0.62:
            continue
        c = (GRASS[4], ROCK[3], GRASS[2], PAPER[0])[k % 4] if mid else (TEAL[1], PAPER[0], TEAL[2], GRASS[4], TEAL[1])[k % 5]
        ln = 3 + (py - 100) / 26
        leaf(cv, px, py, float(g.choice((-14, 10, 24, 170, 192))), ln, 0.5 if py < 170 else 0.8, c, c)


def canopy(cv: Cv) -> None:
    """머리 위로 늘어진 댓잎. 가운데는 짧게 틔우고 맨 위는 한 빛깔로 끝낸다"""
    g = rng(9720)
    for ramp, base, size, n in (((WATER[0], WATER[0], WATER[1], TEAL[0]), 8, 17, 46), ((WATER[0], TEAL[0], TEAL[1], TEAL[2]), 1, 15, 52)):
        for k in range(n):
            a = -6 + (BW + 12) * (k + g.random()) / n
            out = float(np.clip((abs(a - MID - 20) - 84) / 150, 0, 1))
            if out == 0 and g.random() < 0.5:
                continue
            y0, way = base * out + out * 26 * g.random() - 3, 1 if g.random() < 0.5 else -1
            one = Cv(70, 60)
            spray(one, 35, 8, way, size * (0.62 + out * 0.6), ramp, int(g.integers(1, 9000)), 7)
            within(cv, round(a) - 35, round(y0) - 8, 70, 60, lambda c: over(c, one, WATER[0], True))
    x, y = mesh(BW, BH)
    lay(cv, x * 0, [WATER[0]], y < 2 + np.round(fbm(x, y * 0, 4, 9, 9725, 2) * 5))


def giants(cv: Cv) -> None:
    """앞쪽의 왕대. 이것도 같은 칼금에 잘려 하얀 단면과 달빛이 보인다"""
    for k, (a, foot, r, ramp, slide) in enumerate(((100, 116, 5.6, JADE, 5), (384, 114, 5.4, JADE, 5), (62, 126, 8.4, OLD, 7), (424, 124, 8.4, OLD, 7), (22, 142, 12.5, JADE, 8), (462, 140, 12.5, JADE, 8))):
        cut = slash_y(a) + 2
        gap, ph = 20 + r * 1.6, (7, 13, 19, 9, 23, 15)[k]
        culm(cv, (a, foot), (a, cut), r, ramp, gap, ph, 9730 + k, 0.5, WATER[0], True, flat=0.5, mark=IVORY[2])
        culm(cv, (a + slide, cut - 7 - r * 0.9), (a + slide + (1 if a < MID else -1), -8), r, ramp, gap, ph - 11, 9740 + k, None, WATER[0], True, mark=IVORY[2], low=0.5)
        if r > 8:
            way = 1 if a < MID else -1
            within(cv, round(a) - 50, 0, 100, 100, lambda c: sprig(c, 50 + slide + way * r, slash_y(a) - 38, way, 26, 16, SASA, 9770 + k * 4, WATER[0]))
        within(cv, round(a) - 30, round(foot) - 26, 60, 34, lambda c: (sasa(c, 30 - r * 0.9, 27, 9 + r, SASA, 9750 + k, 7, WATER[0], True), sasa(c, 30 + r, 28, 8 + r * 0.8, SASA, 9760 + k, 7, WATER[0], True)))


def drift(cv: Cv) -> None:
    """바람에 흩날리는 댓잎"""
    g = rng(9770)
    for k in range(34):
        a, b = g.uniform(110, 372), g.uniform(18, 100)
        if abs(a - MID) < 50 and b > 34:
            continue
        leaf(cv, a, b, float(g.choice((20, 40, 150, -20))), g.uniform(4, 7), 0.7, (TEAL[3], IVORY[3], TEAL[2])[k % 3], (TEAL[1], TEAL[2], TEAL[0])[k % 3])


def bg() -> Cv:
    cv = Cv(BW, BH)
    haze(cv)
    far_grove(cv)
    moon(cv)
    beams(cv)
    grove(cv)
    low_mist(cv)
    toppled(cv)
    ground(cv)
    boulder(cv)
    within(cv, MID - 58, 21, 116, 82, swordsman)
    giants(cv)
    canopy(cv)
    drift(cv)
    # 앞쪽 귀퉁이
    for one, px, py in ((lamp(1), 40, 128), (lamp(0), 416, 128), (dummy(), 4, 152), (swords(), 430, 158), (tea(), 26, 198), (fence(), 432, 200)):
        cv.oval(px, py + one.h - 4, one.w, 6, TEAL[0])
        paste_in(cv, one, px, py)
    for a, b, s, seed in ((4, 238, 22, 9780), (24, 243, 18, 9781), (74, 242, 13, 9782), (474, 242, 20, 9783), (420, 243, 16, 9784)):
        sasa(cv, a, b, s, SASA, seed, 9, WATER[0], True)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]


def mob(k: int, col: int = 0) -> Image.Image:
    """이 사냥터의 몹. 아직 그려지지 않았으면 개미 둑의 몹을 세운다"""
    name = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_anthill.png"
    return cell(name, col, k % (Image.open(OUT / name).height // 48), 48, 48)


def lord(col: int = 0) -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리"""
    name = "boss_mantisking" if (SHEETS / "boss_mantisking.json").exists() else "boss_weaver"
    box = json.loads((SHEETS / f"{name}.json").read_text(encoding="utf-8"))
    return cell(f"{name}.png", col, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(9900)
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
        ("seat", 11, 3), ("lamp0", 5, 2), ("lamp1", 15, 5), ("lamp0", 3, 7), ("dummy", 5, 4), ("fence", 15, 8), ("swords", 4, 5), ("tea", 7, 3), ("bell", 16, 6),
        ("dummy", 12, 9), ("bell", 13, 10), ("tea", 6, 9), ("fence", 4, 8), ("lamp1", 11, 10), ("swords", 7, 10))]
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
        who.append((*lord(), 336, 200))
        who += [(mob(4), 24, 45, px, py) for px, py in ((262, 150), (254, 196), (268, 230))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2)) for i in range(n)}
PROP_SIZES = {"dummy": (34, 54), "swords": (48, 46), "tea": (40, 38), "lamp0": (26, 48), "lamp1": (26, 48), "fence": (54, 40), "bell": (30, 50), "seat": SEAT}


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥과 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 9), rng(9950)
    for j in range(9):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 15 else f"{ID}_top{r.integers(2)}"], i * T, j * T)
    return cv


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=IVORY[0])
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
