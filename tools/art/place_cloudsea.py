"""구름 바다(cloudsea)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_cloudsea.py [미리보기 폴더]
- 출력: public/assets/의 tiles_cloudsea·props_cloudsea(png)와 bg_cloudsea.png, sheets/의 표 두 개
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, rgba, save
from place_carpfalls import like, paint
from place_frogpond import cell, dome, over, shade_oval
from region_lake import smooth
from world import (BH, BW, T, alpha, check, clean, clipped, crag, fbm, flat_top, ground_uv, ink, lay, mesh, paste_in, rim, rng, spots, tube, worley)

P = "cloudsea_"
NIGHT, STEEL, BLUE, TEAL, LEAF = PAL["night"], PAL["steel"], PAL["blue"], PAL["teal"], PAL["leaf"]
PURPLE, ROSE, SKIN, IVORY, PAPER = PAL["purple"], PAL["rose"], PAL["skin"], PAL["ivory"], PAL["paper"]
DIRT, HAIR, BRASS, FIRE, RED, LACQ = PAL["dirt"], PAL["hair"], PAL["brass"], PAL["fire"], PAL["red"], PAL["lacquer"]
FOX, FOXF = PAL["fox"], PAL["foxfire"]
GLOW, WHITE = PAL["glow"][0], PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
DAWN = [PURPLE[3], ROSE[2], SKIN[3], GLOW, WHITE]
PUFF = [NIGHT[4], STEEL[3], STEEL[4], WHITE]
CHALK = [PURPLE[0], PURPLE[1], IVORY[0], IVORY[1], IVORY[2], IVORY[3]]
WOOD = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
COAT = [LACQ[0], LACQ[1], LACQ[2], LACQ[3]]
HIDE = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
SOD, DEW, ROOT = TEAL[2], TEAL[3], TEAL[1]

Ball = tuple[float, float, float]


# ---------------------------------------------------------------- 함께 쓰는 붓

def billow(cv: Cv, balls: Sequence[Ball], ramp: Sequence[str], seed: int = 0, bias: float = 0.0, squash: float = 1.0, floor_y: float | None = None) -> np.ndarray:
    """뭉게구름. 뒤엣것부터 얹으며, 앞 덩이의 밝은 머리가 뒤 덩이의 그늘에 닿게 해 덩이를 가른다"""
    x, y = mesh(cv.w, cv.h)
    lev, full = np.zeros(x.shape), np.zeros(x.shape, bool)
    n = len(ramp)
    for cx, cy, r in balls:
        nx, ny = (x - cx) / r, (y - cy) / (r * squash)
        d = np.hypot(nx, ny)
        # 앞 덩이의 머리 바로 뒤는 그늘진다
        lev = np.where(full & (d < 1 + 2.6 / r) & (ny < 0.2), lev - 0.9, lev)
        nz = np.sqrt(np.clip(1 - d * d, 0, 1))
        v = n * (0.34 + bias + 0.62 * (nz * 0.66 - nx * 0.28 - ny * 0.68))
        m = d <= 1
        lev, full = np.where(m, v, lev), full | m
    if floor_y is not None:
        full &= y <= floor_y
    if seed:
        lev = lev + (fbm(x, y, 5, 3, seed, 2) - 0.5) * 0.9
    lay(cv, clean(np.clip(np.floor(lev), 0, n - 1)), list(ramp), full)
    return full


def sprig(cv: Cv, x: int, y: int, k: int = 0) -> None:
    """섬 끝에 돋은 연한 풀"""
    rows = ([".l.l.", "lm.ml", ".mdm."], ["l..", "ml.", ".md"], [".l.", "lml", ".d."], ["l..l.", ".ml.l", ".mdm."])[k % 4]
    cv.grid(x, y, rows, {"l": DEW, "m": SOD, "d": ROOT})


def star(cv: Cv, x: int, y: int, c: str, core: str | None = None, n: int = 1) -> None:
    cv.rect(x - n, y, n * 2 + 1, 1, c).rect(x, y - n, 1, n * 2 + 1, c).px(x, y, core or c)


def five(cx: float, cy: float, r: float, rot: float = 0.0, pinch: float = 0.48) -> list[tuple[float, float]]:
    """다섯 모 별의 꼭짓점"""
    return [(cx + math.sin(rot + i * math.pi / 5) * r * (pinch if i % 2 else 1), cy - math.cos(rot + i * math.pi / 5) * r * (pinch if i % 2 else 1)) for i in range(10)]


def plinth(cv: Cv, cx: float, foot: float, w: float, h: float, seed: int) -> None:
    """흰 바위 받침과 발치의 풀"""
    one = like(cv)
    x, y = mesh(cv.w, cv.h)
    q = (x - cx) / w
    top = foot - h + np.abs(q) ** 3 * h * 0.5
    m = (np.abs(q) <= 1) & (y >= top) & (y <= foot)
    cut = np.floor(q * 2.2 + fbm(x * 0, y, 4, 3, seed, 1) * 0.6)
    paint(one, 4.6 - q * 1.2 - (y - top) / h * 1.8 + (cut % 2) * 0.7 - 0.4 + (fbm(x, y, 4, 3, seed + 1, 2) - 0.5) * 1.2 + (y - top < 1.2) * 0.8, CHALK, m)
    over(cv, one)


# ---------------------------------------------------------------- 타일

# 두 장에만 앉는 풀빛 얼룩. 번호마다 두면 24px마다 점무늬가 선다
PATCH = ((), ((9, 15, 8, 3.2),), (), ((14, 8, 7.5, 2.6), (7, 13, 5, 2.0)), (), ())


def floor(var: int, bare: bool = False) -> Cv:
    """뜬 섬의 연한 풀. 흰 돌은 두 장에만 박혀 있다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, SOD)
    x, y = mesh(T, T)
    for cx, cy, rx, ry in PATCH[var % 6]:
        d = np.hypot((x - cx) / rx, (y - cy) / ry) + (fbm(x, y, 4, 2.4, 8104 + var, 2) - 0.5) * 1.0
        # 결을 따라 풀이 비쳐야 웅덩이로 보이지 않는다
        thin = fbm(x, y, 3.2, 1.3, 8140 + var, 1) > 0.48
        lay(cv, x * 0, [LEAF[4]], (clean(((d < 0.92) & thin) + 0.0, 2) > 0) & (rim(reach=2) >= 0.5))
    if bare:
        return cv
    for i, (px, py) in enumerate(spots(8120 + var, 5, 1, T - 5, 6.5)):
        if i < 2:
            cv.grid(px, py, [["l.l", ".m."], ["l..", ".ml"], [".l", "m."]][(i + var) % 3], {"l": DEW, "m": ROOT})
        elif i == 2:
            cv.rect(px, py, 2, 1, ROOT)
        else:
            # 뉘어 자란 풀 한 줄기
            cv.grid(px, py, [["ll..", ".lll"], ["lll", "..l"], ["..ll", "lll."]][(i + var) % 3], {"l": LEAF[4] if i == 3 else ROOT})
    # 흙 밖으로 나온 흰 돌
    stones = {2: ((14, 5, 0),), 4: ((4, 13, 1), (17, 9, 2))}.get(var, ())
    for px, py, k in stones:
        cv.grid(px, py, ([".wwii.", "wiiiig", "iiiggg", ".ddd.."], [".wi..", "wiiig", ".ddd."], ["wi", "gg"])[k], {"w": IVORY[2], "i": IVORY[2] if k else IVORY[1], "g": IVORY[1], "d": ROOT})
    return cv


def extra(var: int) -> Cv:
    cv = floor(3 if var else 5, bare=True)
    if var == 0:
        # 떨어지면서 박힌 별 조각. 둘레의 풀이 빛을 받는다
        x, y = mesh(T, T)
        d = np.hypot((x - 11.5) / 10, (y - 14) / 6.5)
        lay(cv, x * 0, [DEW], (d < 0.92) & ((d < 0.7) | ((x + y * 2) % 3 < 1)))
        cv.oval(5, 15, 14, 5, ROOT)
        cv.poly(five(11.5, 11, 8.6, 0.28), INK).poly(five(11.5, 11, 7.2, 0.28), BRASS[2]).poly(five(11, 10.4, 5, 0.28), BRASS[3])
        cv.rect(10, 8, 2, 3, FIRE[4]).px(10, 8, WHITE).line([(13, 13), (15, 16)], BRASS[1])
        star(cv, 20, 5, FIRE[4], WHITE)
        star(cv, 3, 8, FIRE[4], WHITE)
        return cv
    # 기러기의 깃 하나
    cv.line([(4, 19), (18, 9)], ROOT, 3)
    cv.poly([(5, 16), (8, 9), (15, 4), (20, 3), (19, 8), (14, 13), (7, 17)], INK).poly([(6, 15), (9, 10), (15, 5), (19, 4), (18, 8), (13, 12), (8, 16)], DIRT[3])
    cv.poly([(6, 15), (9, 10), (15, 5), (19, 4), (12, 11)], PAPER[2]).line([(3, 19), (17, 6)], IVORY[3]).line([(10, 11), (12, 12)], INK).line([(13, 6), (14, 8)], DIRT[2])
    cv.rect(18, 17, 2, 1, WHITE).px(19, 16, STEEL[4])
    return cv


# 장마다 다른 구름 송이: 덩이 (x, y, 반지름)들과 평평한 밑의 높이. 칸 안에서 끝내 어느 장과 붙어도 이어진다.
# 장마다 크기와 높이를 크게 달리해야 넓게 깔았을 때 줄이 서지 않는다. 칸을 빈틈없이 메우면 조약돌로 보인다
SWELLS: tuple[tuple[tuple[tuple[Ball, ...], float], ...], ...] = (
    ((((5.0, 14.4, 2.8), (9.4, 10.8, 4.8), (15.0, 11.8, 4.4), (19.2, 14.6, 2.6)), 15.6),),
    ((((4.2, 6.4, 1.9), (7.8, 4.9, 3.1), (11.6, 6.4, 2.2)), 7.4), (((16.6, 18.6, 2.3), (19.8, 19.4, 1.7)), 20.0)),
    ((((8.2, 18.8, 2.3), (12.2, 16.8, 3.6), (16.6, 18.6, 2.6)), 20.0),),
)
# 살구빛 구름 자락 (x, y, 반폭, 반높이). 칸의 이음매를 넘기면 24px마다 가로줄이 선다
WISPS = (((13.0, 19.6, 6.0, 1.2), (6.0, 3.4, 3.4, 0.7)), ((14.0, 13.0, 6.0, 1.7), (8.0, 16.6, 3.0, 0.7)), ((13.0, 5.6, 6.5, 1.9), (16.0, 9.0, 3.4, 0.7)))


def water(frame: int) -> Cv:
    """흘러가는 새벽 구름. 옅은 자락 위에 머리가 흰 송이가 떠 있다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, ROSE[2])
    x, y = mesh(T, T)
    for cx, cy, rx, ry in WISPS[frame]:
        lay(cv, x * 0, [SKIN[3]], np.hypot((x - cx) / rx, (y - cy) / ry) <= 1)
    for balls, base in SWELLS[frame]:
        lev, m, back = np.full(x.shape, -9.0), np.zeros(x.shape, bool), np.zeros(x.shape, bool)
        for cx, cy, r in balls:
            d, nx, ny = np.hypot(x - cx, y - cy), (x - cx) / r, (y - cy) / r
            lev = np.where(d <= r, np.maximum(lev, 1.15 - ny * 1.5 - nx * 0.6), lev)
            m, back = m | (d <= r), back | ((d <= r + 1.4) & (nx > -0.75))
        # 송이 뒤의 보랏빛 그늘은 바깥 윤곽에만 진다. 덩이마다 두르면 잘게 부서져 보인다
        lay(cv, x * 0, [PURPLE[3]], back & ~m & (y < base - 1))
        lay(cv, np.clip(np.floor(lev), 0, 2), [SKIN[3], GLOW, WHITE], m & (y <= base))
    return cv


def shore(sides: int, nooks: int) -> Cv:
    """구름 칸 가운데 땅과 맞닿은 칸. 뜬 섬의 끝이라 풀 아래로 흰 바위가 뾰족하게 매달리고 그 밑은 비었다.

    sides: 땅이 있는 변의 합(위 1, 오른쪽 2, 아래 4, 왼쪽 8)
    nooks: 양옆 변은 구름인데 대각선만 땅인 모서리의 합(왼쪽 위 1, 오른쪽 위 2, 오른쪽 아래 4, 왼쪽 아래 8)
    """
    x, y = mesh(T, T)
    e = T - 1
    r, t = rng(8200, sides, nooks), np.arange(T) / e * np.pi
    # 굽이는 칸 양 끝에서 0이 되어 이웃과 이어진다
    wob = [np.round(np.sin(2 * t) * r.uniform(-1.3, 1.3) + np.sin(3 * t) * r.uniform(-0.9, 0.9)) for _ in range(4)]
    dist = [y - wob[0][None, :], e - x - wob[1][:, None], e - y - wob[2][None, :], x - wob[3][:, None]]
    depth = np.full((T, T), 99.0)
    for k in range(4):
        if sides >> k & 1:
            both = 11 - np.hypot(np.maximum(11 - depth, 0), np.maximum(11 - dist[k], 0))
            depth = np.where((depth < 11) & (dist[k] < 11), both, np.minimum(depth, dist[k]))
    for k, (cx, cy) in enumerate(((0, 0), (e, 0), (e, e), (0, e))):
        if nooks >> k & 1:
            depth = np.minimum(depth, np.hypot(x - cx, y - cy))
    land = depth < 5
    cv = water((sides + nooks) % 3)
    # 매달린 바위. 칸 끝의 길이는 모든 번호가 같다
    knots = np.array([6, r.uniform(2.5, 5), r.uniform(6, 12), r.uniform(3, 6), r.uniform(5, 11), 6])
    spread = np.sort(r.uniform(3, 20, 4))
    hang = np.interp(np.arange(T), [0, *(spread + np.arange(4) * 0.4), e], knots)
    top_of = np.maximum.accumulate(np.where(land, y, -99), 0)
    fy = y - top_of
    rock = ~land & (fy <= hang[None, :])
    # 섬이 구름에 드리운 그늘. 바위의 이빨을 따르지 않고 둥글게 번져야 밑이 빈 줄 안다
    cast = ~land & ~rock & (fy <= 11 + np.round(np.sin(t * 2) * r.uniform(-2, 2))[None, :])
    lay(cv, x * 0, [PURPLE[3]], (cast & (fy < 99)) | (~land & ~rock & (depth < 7.2)))
    # 그늘 위로 떠오른 구름 자락
    lay(cv, x * 0, [ROSE[2]], cast & (((x + 3) // 5 + y) % 4 == 0) & (fy > 8) & (rim(reach=3) > 0.6))
    slant = np.floor((x + fy * 0.6) / 4)
    tone = np.array([0.6, -0.5, 0.2, -0.8, 0.5, -0.1, 0.4])[(slant % 7).astype(int)] * (rim(reach=3) > 0.5)
    paint(cv, 5.4 - fy / np.maximum(hang[None, :], 1) * 3.6 + tone, [PURPLE[1], PURPLE[2], IVORY[1], IVORY[2], IVORY[3], IVORY[3]], rock)
    # 땅은 바닥 타일의 바탕빛과 같다
    lay(cv, x * 0, [SOD], land)
    edge = land & (depth >= 3.0)
    lay(cv, x * 0, [IVORY[2]], edge)
    lay(cv, x * 0, [IVORY[3]], edge & (depth >= 4.0))
    lay(cv, x * 0, [DEW], land & (depth >= 2.0) & (depth < 3.0))
    # 끝을 넘어 늘어진 풀
    n = fbm(x, y, 3, 3, 8230 + sides * 16 + nooks, 1)
    lay(cv, x * 0, [SOD], edge & (n > 0.62) & (rim(reach=3) > 0.6))
    lay(cv, x * 0, [ROOT], edge & (n > 0.70) & (depth >= 4) & (rim(reach=3) > 0.6))
    # 옆과 아래의 끝은 먹선 대신 보랏빛 한 줄로 구름과 가른다
    lay(cv, x * 0, [PURPLE[2]], ~land & ~rock & (depth < 6.0))
    return cv


def water_name(wet: Callable[[int, int], bool], pick: int) -> str:
    """구름 칸에 깔 타일 이름. wet(dx, dy)는 그 방향 이웃이 구름인지, pick은 water 번호"""
    n, e, s, w = wet(0, -1), wet(1, 0), wet(0, 1), wet(-1, 0)
    sides = sum(1 << k for k, v in enumerate((n, e, s, w)) if not v)
    pairs = ((n and w, -1, -1), (n and e, 1, -1), (s and e, 1, 1), (s and w, -1, 1))
    nooks = sum(1 << k for k, (open_, dx, dy) in enumerate(pairs) if open_ and not wet(dx, dy))
    return f"{P}shore{sides}_{nooks}" if sides or nooks else f"{P}water{pick}"


def shores() -> dict[str, Cv]:
    out = {}
    for m in range(16):
        free = [k for k in range(4) if not (m >> k & 1) and not (m >> ((k + 3) % 4) & 1)]
        for c in range(16):
            if (m or c) and all(k in free for k in range(4) if c >> k & 1):
                out[f"{P}shore{m}_{c}"] = shore(m, c)
    return out


def ford(var: int) -> Cv:
    """구름 위의 디딤: 단단히 뭉친 흰 구름, 납작한 돌, 물새 등처럼 둥근 구름"""
    cv = water(var)
    x, y = mesh(T, T)
    # 디딤 둘레의 그늘. 물가의 보랏빛 그늘과 이어져 분홍 네모가 도드라지지 않는다
    lay(cv, x * 0, [PURPLE[3]], np.hypot((x - 11.5) / 14.5, (y - 12) / 13.5) < 1)
    one = like(cv)
    if var == 1:
        pts = [(4, 2), (13, 1), (20, 3), (23, 9), (21, 15), (14, 18), (5, 17), (0, 11), (1, 5)]
        side = like(cv)
        for d in range(5):
            side.poly([(a, b + d) for a, b in pts], WHITE)
        m = alpha(side)
        one.poly(pts, WHITE)
        t = alpha(one)
        lay(cv, x * 0, [PURPLE[3]], np.roll(m, 1, 0) & ~m)
        lay(cv, ((x * 0.7 + y) % 5 < 2) + 0.0, [PURPLE[1], PURPLE[2]], m)
        paint(cv, 4.7 - (x + y * 1.3 - 24) / 34 + (fbm(x, y, 6, 3, 8301, 2) - 0.5) * 1.6, CHALK, t)
        lay(cv, x * 0, [WHITE], t & ~np.roll(np.roll(t, 1, 0), 1, 1) & (x + y < 24))
        cv.line([(9, 4), (11, 8), (9, 12)], IVORY[1]).line([(11, 8), (17, 10)], IVORY[1])
        cv.grid(15, 13, ["ll..", "mmll", ".dmm"], {"l": DEW, "m": SOD, "d": ROOT}).grid(2, 6, [".l", "lm", "m."], {"l": DEW, "m": SOD})
        return cv
    if var == 0:
        balls = [(6, 5.5, 4.5), (12.5, 4.5, 4.5), (18, 6.5, 4.4), (4.8, 11.5, 4.6), (19, 13, 4.6), (12, 10, 7), (8, 16, 4.6), (15.5, 16.4, 4.6)]
        m = billow(one, balls, PUFF, bias=0.22)
    else:
        # 등을 둥글게 웅크린 물새. 깃을 포갠 자국과 짧은 꽁지가 있다
        d = np.hypot((x - 11) / 10.6, (y - 10) / 8.6)
        m = (d <= 1) | ((x > 17) & (x < 23) & (np.abs(y - 7) < (23 - x) * 0.7))
        paint(one, 3.3 - (d * 1.2 - 0.4) - (x - 11) / 14 - (y - 10) / 9, PUFF, m)
        for a, b, w in ((6, 8, 5), (12, 8, 5), (9, 12, 5), (15, 12, 4)):
            one.line([(a, b), (a + 1, b + 2), (a + w - 1, b + 2), (a + w, b)], STEEL[3])
        one.line([(5, 4), (12, 3)], WHITE, 1)
        m = alpha(one)
    ring = alpha(one.copy().outline(diagonal=False)) & ~m
    lay(cv, (y > 11) + 0.0, [NIGHT[4], BLUE[2]], ring)
    lay(cv, x * 0, [BLUE[3]], np.roll(ring, 1, 0) & ~m & ~ring & (y > 12))
    return cv.paste(one, 0, 0)


def wall_top(var: int) -> Cv:
    """바위기둥 위의 이끼와 걸린 구름 자락. 넓게 깔리므로 어둡고 조용하다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, NIGHT[2])
    for i, (x, y) in enumerate(spots(8405 + var, 7, 0, T - 6, 6)):
        if i < 2:
            # 바위 틈에 걸린 구름 자락
            cv.grid(x, y, [[".cc...", "cccccc", "..ccc."], ["..ccc.", "ccccc."]][(i + var) % 2], {"c": PURPLE[1]})
        else:
            cv.grid(x, y, [["mm..", ".mmm"], [".mm", "mm."], ["mmm.", "..mm", ".m.."]][(i + var) % 3], {"m": TEAL[0]})
    for x, y in spots(8415 + var, 5, 1, T - 2, 6):
        cv.px(x, y, BLUE[1]).px(x + 1, y, BLUE[1])
    return cv


# 벽 한 칸에 선 바위기둥 (왼쪽 끝, 폭, 머리 높이, 머리의 기울기, 모서리의 자리).
# 폭이 고르거나 가로 마디가 많으면 대나무나 울타리로 보인다
STACKS = (((0, 15, 1, 0.3, 0.62), (15, 9, 8, -0.5, 0.45)), ((0, 6, 9, 0.5, 0.5), (6, 18, 1, 0.16, 0.8)), ((0, 10, 7, -0.5, 0.4), (10, 14, 1, 0.4, 0.55)))
# 그 앞에 한 줄 더 선 낮은 바위
FRONTS = (((0, 9, 4, 0.5, 0.5), (9, 15, 0, -0.45, 0.62)), ((0, 16, 1, 0.4, 0.55), (16, 8, 5, -0.5, 0.5)), ((0, 7, 6, -0.4, 0.5), (7, 17, 0, 0.4, 0.45)))


def pillar(cv: Cv, x0: int, w: int, head: float, foot: int, slant: float, ridge: float, seed: int, bias: float = 0.0) -> None:
    """모나게 쪼개진 바위기둥 하나. 왼 면은 새벽빛을 받고 오른 면은 그늘진다"""
    x, y = mesh(cv.w, cv.h)
    q = (x - x0) / (w - 1)
    top = head + np.round(np.abs(q - ridge) * w * abs(slant) * np.where(q < ridge, 1.0 if slant > 0 else 0.4, 0.5 if slant > 0 else 1.0))
    m = (q >= 0) & (q <= 1) & (y >= top) & (y < foot)
    edge = ridge * (w - 1) + np.round((fbm(x * 0, y, 9, 5, seed, 2) - 0.5) * w * 0.4)
    lit = x - x0 < edge
    lev = np.where(lit, 4.9, 2.8) + (np.abs(x - x0 - edge + 1) < 1) * 0.9 - (q < 0.09) * 0.7 - (q > 0.93) * 1.6
    # 비스듬히 떨어져 나간 자리. 위는 어둡게 패이고 아래는 턱이 밝다
    r = rng(seed)
    at = head + r.uniform(6, 9)
    while at < foot - 3:
        a, ln, way = r.uniform(0, 0.45), r.uniform(0.3, 0.6), r.choice([-0.5, 0.5])
        bow = np.round(at + (x - x0) * way * 0.8)
        part = (q >= a) & (q <= a + ln)
        lev = lev - (part & (y == bow)) * 2.2 + (part & (y == bow + 1)) * 0.8
        at += r.uniform(6, 10)
    lev = lev + (fbm(x, y, 3.5, 6, seed + 1, 2) - 0.5) * 2.0 + bias
    lev = np.where(y < top + 1.2, 5.4 + bias, lev)
    paint(cv, lev, CHALK, m)


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸을 한 번에 그려 나눈다. 뒤 기둥의 발치는 어둡게 묻히고 앞 바위가 그 앞에 서서 위아래를 섞어도 이어진다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    # 기둥 뒤의 하늘. 윗면 타일과 바탕빛이 같아 벽 위에 가로줄이 서지 않는다
    cv.rect(0, 0, T, h, NIGHT[2])
    for i, (px, py) in enumerate(spots(8500 + var, 3, 1, T - 2, 6)):
        cv.px(px, py // 3 + 1, (STEEL[4], BLUE[4], FIRE[4])[i])
    for k, (x0, w, top, slant, ridge) in enumerate(STACKS[var]):
        pillar(cv, x0, w, top, T + 8, slant, ridge, 8510 + var * 7 + k)
    # 발치로 갈수록 한 단계씩 그늘에 잠긴다
    dim = cv.recolor({b: a for a, b in zip(CHALK, CHALK[1:])})
    dimmer = dim.recolor({b: a for a, b in zip(CHALK, CHALK[1:])})
    wave = np.round(np.sin(x / (T - 1) * np.pi * 2) * 1.5)
    for one, y0 in ((dim, 17), (dimmer, 21)):
        px = np.array(one.im)
        px[y < y0 + wave] = 0
        cv.paste(Image.fromarray(px, "RGBA"), 0, 0)
    for k, (x0, w, top, slant, ridge) in enumerate(FRONTS[var]):
        pillar(cv, x0, w, T + top, h - 2, slant, ridge, 8550 + var * 7 + k, 0.2)
    if var == 1:
        # 바위틈의 둥지와 그 속에서 자는 별
        cx = 14
        d = np.hypot((x - cx) / 7.6, (y - 12) / 7.6)
        lay(cv, x * 0, [PURPLE[0]], (d < 1) & (y < 19))
        lay(cv, clean(np.clip(np.floor(3.4 - d * 4), 0, 2)), [BLUE[1], BLUE[2], BLUE[3]], (d < 0.84) & (y < 18))
        cv.poly(five(cx, 11, 5.4), BRASS[1]).poly(five(cx, 11, 4.4), BRASS[2]).poly(five(cx, 10.8, 2.6), FIRE[4])
        for j, (a, b) in enumerate(((7, 21), (7, 21), (8, 20), (10, 18))):
            cv.rect(a, 15 + j, b - a, 1, (DIRT[4], DIRT[3], DIRT[2], DIRT[1])[j])
        cv.dots([(6, 14), (21, 14), (5, 15), (22, 15), (9, 16), (13, 15), (17, 17), (15, 16)], DIRT[2]).dots([(11, 17), (16, 15), (19, 16), (8, 16)], DIRT[0])
    # 윗입술: 이끼가 기둥 머리마다 앉았다
    a = np.array(cv.im)
    sky_c = np.array(rgba(NIGHT[2]))
    for i in range(T):
        col = [j for j in range(20) if not (a[j, i] == sky_c).all() and (j + 1 < 20 and not (a[j + 1, i] == sky_c).all())]
        up, k = col[0], (i * 5 + var * 3) % 7
        cv.px(i, up, DEW if k in (0, 3) else SOD).px(i, up + 1, SOD if k < 4 else ROOT)
        if k in (1, 4):
            cv.px(i, up + 2, ROOT)
    # 발치: 풀 위로 새벽 구름이 고였다
    for i in range(T):
        cv.rect(i, 45, 1, 3, SOD).px(i, 44, PURPLE[1]).px(i, 45, ROOT if i % 4 else SOD)
    foot = (((4, 44, 3.2), (9, 43.6, 4.2), (14, 45, 2.6)), ((16, 44, 3.4), (20, 45, 2.4), (11.6, 45, 2.4)), ((3.4, 45.2, 2.2), (17, 44.4, 3.0), (13, 43.8, 3.8), (8.6, 45, 2.6)))[var]
    mist = like(cv)
    m = billow(mist, foot, [ROSE[2], SKIN[3], GLOW, WHITE], bias=0.14, floor_y=46)
    cv.paste(mist, 0, 0)
    lay(cv, x * 0, [PURPLE[2]], np.roll(m, -1, 0) & ~m & (y < 45))
    for px in ((19,), (3,), (21,))[var]:
        sprig(cv, px - 1, 44, var + 1)
    parts = []
    for y0 in (0, T):
        one = Cv(T, T)
        one.paste(cv.im.crop((0, y0, T, y0 + T)), 0, 0)
        parts.append(one)
    return parts[0], parts[1]


def tiles() -> dict[str, Cv]:
    out = {f"{P}top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{P}face{i}"], out[f"{P}base{i}"] = wall_column(i)
    out |= {f"{P}floor{i}": floor(i) for i in range(6)} | {f"{P}extra{i}": extra(i) for i in range(2)}
    out |= {f"{P}water{i}": water(i) for i in range(3)} | {f"{P}ford{i}": ford(i) for i in range(3)}
    return out | shores()


# ---------------------------------------------------------------- 소품

def pole(cv: Cv, x0: int, y0: int, y1: int, w: int = 3) -> None:
    one = like(cv)
    one.rect(x0, y0, w, y1 - y0, DIRT[3]).rect(x0, y0, 1, y1 - y0, DIRT[5]).rect(x0 + w - 1, y0, 1, y1 - y0, DIRT[1])
    over(cv, one)


def windsock() -> Cv:
    """바람 자루. 주황과 흰 띠가 갈마들고 끝으로 갈수록 처진다"""
    cv = Cv(50, 66)
    plinth(cv, 11, 63, 9, 7, 8600)
    pole(cv, 10, 5, 58)
    one = like(cv)
    dome(one, 11, 4.5, 3, 3, GOLD, 0.1)
    over(cv, one)
    # 자루: 입구는 넓고 끝은 좁다
    path = smooth([(15, 14, 8.0), (24, 14, 7.2), (33, 17, 6.0), (40, 23, 4.6), (44, 30, 3.2)], 10)
    x, y = mesh(cv.w, cv.h)
    best, tt, side = np.full(x.shape, 9.0), np.zeros(x.shape), np.zeros(x.shape)
    for i, ((x0, y0, r0), (x1, y1, r1)) in enumerate(zip(path, path[1:])):
        vx, vy = x1 - x0, y1 - y0
        ln = vx * vx + vy * vy
        t = ((x - x0) * vx + (y - y0) * vy) / ln
        tc = np.clip(t, 0, 1)
        ex, ey = x - x0 - vx * tc, y - y0 - vy * tc
        d = np.hypot(ex, ey) / (r0 + (r1 - r0) * tc)
        near = (d < best) & ((t > -0.4) | (i > 0))
        best, tt = np.where(near, d, best), np.where(near, (i + tc) / len(path), tt)
        side = np.where(near, (ex * -vy + ey * vx) / math.sqrt(ln) / (r0 + (r1 - r0) * tc), side)
    m = (best <= 1) & (tt > 0.0) & (x >= 14)
    band = np.floor(tt * 5.2)
    lev = 2.5 - side * 1.5 + (fbm(tt * 40, side * 4, 3, 2, 8602, 2) - 0.5) * 0.8
    one = like(cv)
    paint(one, lev, [FOX[1], FOX[2], FIRE[2], FIRE[3]], m & (band % 2 == 0))
    paint(one, lev, [IVORY[1], IVORY[2], IVORY[3], WHITE], m & (band % 2 == 1))
    over(cv, one)
    # 자루 입의 쇠테와 속
    one = like(cv)
    one.oval(12, 6, 6, 17, STEEL[2]).oval(13, 8, 4, 13, FOX[0]).rect(13, 7, 1, 6, STEEL[4])
    over(cv, one)
    sprig(cv, 1, 60, 0)
    sprig(cv, 17, 61, 1)
    return ink(cv)


def shut_umbrella(cv: Cv, foot: tuple[float, float], tip: tuple[float, float], cols: Sequence[str], hook: int) -> None:
    """접은 우산. 손잡이가 위로 나오게 거꾸로 꽂혔다. cols는 어두운 색부터 셋"""
    (x0, y0), (x1, y1) = foot, tip
    one = like(cv)
    at = lambda t, s=0.0: (x0 + (x1 - x0) * t + s * (y1 - y0) / 30, y0 + (y1 - y0) * t - s * (x1 - x0) / 30)
    one.poly([at(0, -3.6), at(0.55, -4.6), at(0.66, -1.4), at(0.66, 1.4), at(0.55, 4.6), at(0, 3.6)], cols[1])
    one.poly([at(0, 3.6), at(0.55, 4.6), at(0.55, 2.0), at(0, 1.4)], cols[2]).line([at(0, -1), at(0.55, -1.6)], cols[0]).line([at(0.0, 1), at(0.55, 1.2)], cols[0])
    one.line([at(0.42, -4), at(0.42, 4)], BRASS[2])
    over(cv, one)
    one = like(cv)
    a, b = at(0.64), at(1)
    one.line([a, b], DIRT[3], 2)
    bx, by = b
    one.line([(bx, by), (bx, by - 2), (bx + hook, by - 4), (bx + hook * 3, by - 4), (bx + hook * 4, by - 2), (bx + hook * 4, by)], DIRT[4], 2)
    over(cv, one)


def umbrellas() -> Cv:
    """우산 다섯을 꽂은 나무 통. 하나는 자리가 없어 펴진 채 기대 두었다"""
    cv = Cv(66, 56)
    x, y = mesh(66, 56)
    shut_umbrella(cv, (12, 50), (7, 14), (BLUE[1], BLUE[2], BLUE[3]), -1)
    shut_umbrella(cv, (28, 50), (36, 13), (TEAL[0], TEAL[1], TEAL[2]), 1)
    shut_umbrella(cv, (17, 48), (16, 6), (BRASS[1], BRASS[2], BRASS[3]), -1)
    shut_umbrella(cv, (24, 48), (26, 5), (PURPLE[1], PURPLE[2], PURPLE[3]), 1)
    # 통. 널을 세우고 놋쇠 테를 둘렀다
    one = like(cv)
    half = 14 - np.clip(y - 36, 0, 20) * 0.16
    q = (x - 20) / half
    body = (np.abs(q) <= 1) & (y >= 35) & (y <= 53 + np.sqrt(np.clip(1 - q * q, 0, 1)) * 1.4)
    paint(one, 3.4 - q * 1.6 - np.abs(q) ** 4 - (np.abs((q * 3.2) % 1 - 0.5) > 0.42) * 1.2, WOOD, body)
    for by in (38, 48):
        bow = by + np.sqrt(np.clip(1 - q * q, 0, 1)) * 1.6
        paint(one, 3.2 - q * 1.8, GOLD[:4], body & (y >= np.round(bow)) & (y < np.round(bow) + 2))
    over(cv, one)
    # 펴진 우산. 갓 아래로 굽은 손잡이가 보여야 조개나 부채로 보이지 않는다
    one = like(cv)
    one.line([(47, 36), (42, 51), (40, 53), (37, 53), (36, 50)], DIRT[3], 2).line([(46, 37), (42, 49)], DIRT[5])
    over(cv, one)
    one = like(cv)
    rot = 0.30
    u, v = (x - 47) * math.cos(rot) + (y - 37) * math.sin(rot), -(x - 47) * math.sin(rot) + (y - 37) * math.cos(rot)
    # 살은 꼭지에서 갈라져 내려온다
    span = 16.5 * np.sqrt(np.clip(1 - (v / 15) ** 2, 0.02, 1))
    k = u / span * 2.5
    lip = 0.8 + np.abs(np.cos((k + 0.5) * math.pi)) * 1.8
    m = (np.abs(u) <= span) & (v >= -15) & (v <= lip)
    red = np.round(k) % 2 == 0
    lev = 2.9 - u / 12 - (v + 8) / 12
    paint(one, lev, [RED[0], RED[1], RED[2], RED[3]], m & red)
    paint(one, lev, [IVORY[1], IVORY[2], IVORY[3], WHITE], m & ~red)
    one.line([(51, 23), (52, 19)], DIRT[2], 2)
    over(cv, one)
    sprig(cv, 3, 51, 2)
    sprig(cv, 32, 51, 1)
    return ink(cv)


def drum() -> Cv:
    """받침에 올린 큰북. 가죽에 번개가 그려졌고 받침은 구름 모양이다"""
    cv = Cv(58, 60)
    x, y = mesh(58, 60)
    # 뒤로 물러난 울림통
    one = like(cv)
    m = (np.hypot((x - 33) / 21, (y - 25) / 22.5) <= 1) | (np.hypot((x - 25) / 21, (y - 25) / 22.5) <= 1)
    paint(one, 3.0 - (x - 30) / 16 - (y - 24) / 15, [BLUE[0], BLUE[1], BLUE[2], BLUE[3]], m)
    for a in np.linspace(-1.35, 1.35, 9):
        px, py = 33 + math.cos(a) * 18.4, 25 + math.sin(a) * 20
        one.rect(round(px), round(py) - 1, 2, 2, BRASS[3]).px(round(px) + 1, round(py), BRASS[1])
    over(cv, one)
    # 가죽 면과 놋쇠 테
    one = like(cv)
    d = np.hypot((x - 24.5) / 20.5, (y - 25) / 22)
    paint(one, 3.4 - (x - 24) / 16 - (y - 25) / 16, GOLD[:4], d <= 1)
    lay(one, x * 0, [LACQ[1]], (d <= 0.88) & (d > 0.83))
    paint(one, 3.9 - np.hypot(x - 19, y - 18) / 13 + (fbm(x, y, 6, 5, 8640, 2) - 0.5) * 0.8, [PAPER[1], PAPER[2], PAPER[3], IVORY[3]], d <= 0.83)
    lay(one, x * 0, [BLUE[2]], (d <= 0.74) & (d > 0.69) & ((np.degrees(np.arctan2(y - 25, x - 24.5)) % 30) < 19))
    over(cv, one)
    zig = [(29, 9), (15, 26), (22, 27), (17, 41), (34, 22), (26, 21), (32, 11)]
    one = like(cv)
    one.poly(zig, FIRE[3]).poly([(29, 9), (15, 26), (19, 26), (30, 12)], FIRE[4]).line([(18, 39), (33, 22)], FIRE[2])
    over(cv, one)
    # 구름 모양 받침
    one = like(cv)
    billow(one, [(9, 47, 6.0), (49, 46, 6.0), (18, 49, 6.4), (40, 48, 6.8), (29, 50, 7.4), (6, 53, 4.6), (52, 53, 4.6), (13, 54, 5.0), (24, 55, 5.4), (36, 55, 5.6), (46, 54, 4.8)], PUFF, bias=0.16, floor_y=57)
    over(cv, one)
    # 기대 세운 북채
    for a, b in (((46, 54), (54, 35)), ((50, 55), (43, 37))):
        one = like(cv)
        one.line([a, b], DIRT[4], 2).line([(a[0] + 1, a[1]), (b[0] + 1, b[1])], DIRT[2])
        dome(one, b[0], b[1], 3.4, 3.4, RED, 0.12)
        over(cv, one)
    return ink(cv)


def fence() -> Cv:
    """양이 넘는 낮은 울타리와 건초. 가로대에 걸린 양털로 누가 넘었는지 안다"""
    cv = Cv(66, 42)
    x, y = mesh(66, 42)
    # 뒤의 건초 더미
    one = like(cv)
    n = fbm(x, y, 6, 4, 8650, 2)
    d = np.hypot((x - 49) / 15.5, (y - 40) / 25) + (n - 0.5) * 0.14
    paint(one, 2.6 - (x - 49) / 11 - (y - 28) / 13 + (n - 0.5) * 1.6, [BRASS[0], BRASS[1], PAPER[1], BRASS[2]], (d <= 1) & (y < 39))
    pile = alpha(one)
    # 지푸라기. 꼭대기에서 아래로 흘러내리며 저마다 비껴 눕는다
    r = rng(8652)
    for _ in range(46):
        px, py = int(r.integers(35, 63)), int(r.integers(15, 37))
        way = (px - 49) / 15 + r.uniform(-0.5, 0.5)
        ln = r.uniform(3, 6)
        q = like(cv)
        q.line([(px, py), (px + way * ln, py + ln * 0.8)], (BRASS[3], BRASS[1], PAPER[3], BRASS[0])[int(r.integers(4))])
        lay(q, x * 0, [None], ~pile)
        one.paste(q, 0, 0)
    for px, py, qx, qy in ((45, 18, 41, 13), (51, 16, 54, 11), (57, 21, 62, 17), (62, 33, 64, 30), (48, 16, 47, 11)):
        one.line([(px, py), (qx, qy)], BRASS[2])
    over(cv, one)
    # 가로대와 말뚝
    for a, b in (((3, 20), (44, 18)), ((3, 30), (44, 31))):
        one = like(cv)
        one.line([a, b], DIRT[4], 4).line([(a[0], a[1] - 1), (b[0], b[1] - 1)], DIRT[5]).line([(a[0], a[1] + 2), (b[0], b[1] + 2)], DIRT[2])
        over(cv, one)
    for px, top, lean in ((6, 11, 0), (17, 13, 1), (28, 10, 0), (39, 12, -1)):
        one = like(cv)
        one.poly([(px, top + 2), (px + 2, top), (px + 4, top + 2), (px + 4 + lean, 38), (px + lean, 38)], DIRT[3]).line([(px, top + 2), (px + lean, 38)], DIRT[5]).line([(px + 4, top + 2), (px + 4 + lean, 38)], DIRT[1])
        one.px(px + 2, 20, INK).px(px + 2, 31, INK)
        over(cv, one)
    # 걸린 양털 두 뭉치
    for balls in ([(20, 15, 3.4), (26, 15.6, 3.0), (23, 13.6, 3.8)], [(33, 29, 2.4), (36.4, 29.4, 2.2)]):
        one = like(cv)
        billow(one, balls, PUFF, bias=0.22)
        over(cv, one)
    for i, px in enumerate((1, 11, 23, 33, 45, 58)):
        sprig(cv, px, 36 + i % 2, i)
    return ink(cv)


def lamp(k: int) -> Cv:
    """별을 담은 유리병 등. 흰 돌기둥 위에 놓였고 마개에 끈을 맸다"""
    cv = Cv(30, 54)
    x, y = mesh(30, 54)
    plinth(cv, 14.5, 51, 9.5, 5, 8660)
    one = like(cv)
    m = (np.abs(x - 14.5) <= 5 - (y > 34) * (y < 44) * 1) & (y >= 31) & (y < 48)
    paint(one, 4.7 - (x - 14.5) / 3.4 + (y < 33) * 0.8 - (y == 34) * 1.4 - (y == 44) * 1.2, CHALK, m)
    over(cv, one)
    one = like(cv)
    one.rect(7, 29, 16, 3, IVORY[2]).rect(7, 29, 16, 1, IVORY[3]).rect(18, 30, 5, 2, IVORY[1])
    over(cv, one)
    # 둥근 병. 별빛이 유리 안에 번진다
    one = like(cv)
    d = np.hypot((x - 14.5) / 10.5, (y - 18.5) / 10.5)
    body = (d <= 1) | ((np.abs(x - 14.5) <= 4) & (y >= 6) & (y < 12))
    lev = np.interp(np.hypot(x - 14.5, y - 18.5), [0, 4 + k, 7.4, 10.5], [4.8, 3.4, 1.9, 0.6] if k == 0 else [4.4, 3.0, 1.4, 0.2])
    paint(one, lev, [BLUE[2], BLUE[3], FOXF[2], FOXF[3], FIRE[4]], body)
    over(cv, one)
    # 별. 두 장이 서로 다르게 기운다
    r, rot = ((8.0, 0.10), (6.8, -0.16))[k]
    cv.poly(five(14.5, 18.8, r + 0.8, rot), FOX[2]).poly(five(14.5, 18.8, r, rot), FIRE[3]).poly(five(14.5, 18.6, r * 0.66, rot), FIRE[4]).rect(14, 17, 2, 3, WHITE)
    # 유리의 빛
    cv.line([(7, 14), (6, 18), (7, 22)], WHITE).px(8, 12, WHITE).line([(21, 24), (19, 26)], FOXF[3])
    one = like(cv)
    one.rect(11, 2, 8, 4, DIRT[4]).rect(11, 2, 8, 1, DIRT[5]).rect(16, 3, 3, 3, DIRT[2]).rect(10, 7, 10, 2, RED[2]).rect(10, 7, 4, 1, RED[3])
    over(cv, one)
    one = like(cv)
    one.poly([(20, 8), (24, 6), (24, 11)], RED[2]).line([(20, 9), (23, 14)], RED[2])
    over(cv, one)
    if k == 0:
        for px, py in ((2, 9), (27, 20), (3, 27)):
            cv.dots([(px - 1, py), (px + 1, py), (px, py - 1), (px, py + 1)], BRASS[3]).px(px, py, WHITE)
    sprig(cv, 2, 49, 1)
    sprig(cv, 22, 49, 2)
    return cv.rect(0, 0, 30, 1, None).rect(0, 0, 1, 54, None).rect(29, 0, 1, 54, None).outline() if k else sparkle_ink(cv)


def sparkle_ink(cv: Cv) -> Cv:
    """떠 있는 반짝임에는 외곽선을 두르지 않는다"""
    a = alpha(cv)
    x, y = mesh(cv.w, cv.h)
    glint = np.zeros_like(a)
    for px, py in ((2, 9), (27, 20), (3, 27)):
        glint |= a & (np.abs(x - px) + np.abs(y - py) <= 1)
    keep = like(cv)
    lay(keep, x * 0, [BRASS[3]], glint)
    for px, py in ((2, 9), (27, 20), (3, 27)):
        keep.px(px, py, WHITE)
    lay_off = np.array(cv.im)
    lay_off[glint] = 0
    body = like(cv)
    body.paste(Image.fromarray(lay_off, "RGBA"), 0, 0)
    body.outline()
    return keep.paste(body, 0, 0)


def boulder(cv: Cv, cx: float, cy: float, rx: float, ry: float, foot: float, seed: int) -> None:
    """면이 꺾인 흰 바위"""
    one = like(cv)
    x, y = mesh(cv.w, cv.h)
    r = rng(seed)
    ang = np.arctan2((y - cy) / ry, (x - cx) / rx)
    knots = 1 - r.random(9) * 0.22
    knots[-1] = knots[0]
    m = (np.hypot((x - cx) / rx, (y - cy) / ry) < np.interp(ang, np.linspace(-np.pi, np.pi, 9), knots)) & (y <= foot)
    j = [(r.random((12, 12)) - 0.5) * 0.8 for _ in range(2)]
    ci, cj, f1, f2, dx, dy = worley(x / 9 + 3, y / 8 + 3, *j)
    tone = r.random((12, 12))[cj % 12, ci % 12] - 0.5
    paint(one, 3.9 - (x - cx) / rx * 1.3 - (y - cy) / ry * 1.5 + tone * 1.6 - (dx + dy) * 0.9 - (f2 - f1 < 0.07) * 1.2, CHALK, m)
    over(cv, one)


def kite() -> Cv:
    """바위에 걸린 가오리연. 긴 꼬리가 바위를 휘감았다"""
    cv = Cv(52, 60)
    x, y = mesh(52, 60)
    boulder(cv, 30, 48, 20, 17, 57, 8672)
    # 꼬리: 두 빛깔 종이띠를 번갈아 이었다
    tail = smooth([(26, 37, 1), (30, 43, 1), (38, 44, 1), (43, 49, 1), (37, 54, 1), (28, 52, 1), (17, 54, 1), (8, 50, 1), (4, 53, 1)], 8)
    one = like(cv)
    for i, (a, b, _) in enumerate(tail):
        one.rect(round(a) - 1, round(b) - 1, 3, 3, RED[2] if i // 6 % 2 == 0 else IVORY[3])
    over(cv, one)
    # 마름모 몸
    top, left, right, bottom = (20, 3), (3, 21), (42, 17), (27, 39)
    one = like(cv)
    mid = (22, 19)
    one.poly([top, left, mid], RED[3]).poly([top, right, mid], RED[2]).poly([left, bottom, mid], BLUE[3]).poly([right, bottom, mid], BLUE[2])
    # 눈처럼 그린 둥근 무늬와 흰 배
    one.poly([(20, 5), (17, 10), (24, 10)], BRASS[3])
    for ex, ey in ((13, 18), (31, 16)):
        one.oval(ex - 4, ey - 4, 9, 9, IVORY[3]).oval(ex - 2, ey - 2, 5, 5, INK).px(ex - 1, ey - 1, WHITE)
    one.line([(17, 26), (22, 29), (28, 25)], IVORY[3], 2)
    one.line([top, bottom], DIRT[4]).line([left, mid], DIRT[4]).line([mid, right], DIRT[4])
    over(cv, one)
    # 날개 끝의 술과 찢어진 귀퉁이를 붙인 종이
    for tx, ty in ((3, 21), (42, 17)):
        one = like(cv)
        one.poly([(tx - 1, ty), (tx + 2, ty), (tx + 3, ty + 9), (tx + 1, ty + 7), (tx - 1, ty + 9)], BRASS[2]).line([(tx, ty), (tx, ty + 7)], BRASS[3])
        over(cv, one)
    one = like(cv)
    one.poly([(31, 25), (36, 23), (37, 27), (32, 29)], IVORY[2]).line([(31, 25), (36, 23)], WHITE)
    over(cv, one)
    for i, px in enumerate((9, 21, 34, 44)):
        sprig(cv, px, 54 + i % 2, i)
    return ink(cv)


# 천문대의 몸통. (높이, 반폭)
BOTTLE = ((48, 27), (62, 27), (78, 30), (96, 36), (116, 43), (138, 49), (164, 52))
SEAT_W, SEAT_H = 160, 184


def masonry(cv: Cv, x: np.ndarray, y: np.ndarray, cx: float, half: np.ndarray, m: np.ndarray, tall: float, wide: float, seed: int, gain: float = 1.0) -> None:
    """둥글게 쌓은 흰 돌. 켜마다 돌의 폭과 이음새가 어긋난다"""
    r = rng(seed)
    q = np.clip((x - cx) / np.maximum(half, 1), -1, 1)
    phi = np.arcsin(q)
    # 켜는 둥근 몸을 따라 가운데가 처진다
    v = (y - np.sqrt(1 - q * q) * tall * 0.35) / tall
    row = np.floor(v)
    fr = v - row
    ri = row.astype(int) % 50
    k = phi * half.max() / wide + r.random(50)[ri] * 7 + 20
    col = np.floor(k)
    fk = k - col
    tone = r.random((50, 60))[ri, col.astype(int) % 60] - 0.5
    lev = 4.7 - q * 1.7 - np.abs(q) ** 4 * 0.8 + tone * 1.3 * gain - (fr > 1 - 1.3 / tall) * 1.5 + (fr < 1.2 / tall) * 0.5 - (fk < 1.2 / wide) * 1.2
    lev = lev + (fbm(x, y, 4, 3, seed + 1, 2) - 0.5) * 0.9
    paint(cv, lev, CHALK, m)
    # 켜 사이에 앉은 이끼
    g = fbm(x, y, 9, 6, seed + 2, 2)
    lay(cv, (g > 0.72) + 0.0, [TEAL[1], TEAL[2]], m & (g > 0.66) & (fr < 0.5) & (q > -0.6))


def chart(cv: Cv, x0: int, y0: int, w: int, h: int) -> None:
    """펼친 별 지도. 이어진 별 가운데 일곱 자리가 점선 동그라미로 비었다"""
    one = like(cv)
    x, y = mesh(cv.w, cv.h)
    curl = np.round(np.sin((y - y0) / h * math.pi * 1.5) * 1.6)
    m = (x >= x0 + curl) & (x < x0 + w + curl) & (y >= y0) & (y < y0 + h)
    paint(one, 1.6 + (fbm(x, y, 12, 9, 8690, 2) - 0.5) * 2.4 + (x - x0 < w * 0.3) * 0.4, [BLUE[0], BLUE[1], BLUE[2]], m)
    border = m & ((x < x0 + curl + 2) | (x >= x0 + w + curl - 2) | (y < y0 + 2) | (y >= y0 + h - 2))
    lay(one, ((x + y) % 9 < 7) + 0.0, [PAPER[2], PAPER[3]], border)
    over(cv, one)
    px = lambda u, v: (round(x0 + u * w + math.sin(v * math.pi * 1.5) * 1.6), round(y0 + v * h))
    seven = [px(*p) for p in ((0.16, 0.16), (0.36, 0.25), (0.50, 0.39), (0.42, 0.56), (0.50, 0.76), (0.80, 0.72), (0.80, 0.50))]
    for a, b in [*zip(seven, seven[1:]), (seven[-1], seven[3])]:
        n = max(abs(a[0] - b[0]), abs(a[1] - b[1]))
        for i in range(0, n, 3):
            cv.px(round(a[0] + (b[0] - a[0]) * i / n), round(a[1] + (b[1] - a[1]) * i / n), BLUE[4])
    for a, b in seven:
        cv.oval(a - 3, b - 3, 7, 7, BLUE[0])
        cv.dots([(a - 1, b - 3), (a + 1, b - 3), (a + 3, b - 1), (a + 3, b + 1), (a + 1, b + 3), (a - 1, b + 3), (a - 3, b + 1), (a - 3, b - 1)], FIRE[4])
    for u, v in ((0.76, 0.14), (0.62, 0.22), (0.86, 0.30), (0.20, 0.46), (0.16, 0.66), (0.24, 0.86), (0.66, 0.90), (0.68, 0.60)):
        star(cv, *px(u, v), BRASS[3], WHITE)
    # 위아래의 축
    for by in (y0 - 3, y0 + h - 1):
        one = like(cv)
        s = 0 if by < y0 else -1
        one.rect(x0 - 2 + s, by, w + 5, 4, DIRT[3]).rect(x0 - 2 + s, by, w + 5, 1, DIRT[5]).rect(x0 - 2 + s, by + 3, w + 5, 1, DIRT[1])
        one.rect(x0 - 4 + s, by, 3, 4, BRASS[2]).rect(x0 + w + 2 + s, by, 3, 4, BRASS[2]).px(x0 - 4 + s, by, BRASS[3]).px(x0 + w + 2 + s, by, BRASS[3])
        over(cv, one)


def ladder(cv: Cv, foot: tuple[float, float], top: tuple[float, float], gap: float, step: float, cols: Sequence[str] = (DIRT[1], DIRT[3], DIRT[5]), width: int = 3) -> None:
    """기대어 선 사다리"""
    (x0, y0), (x1, y1) = foot, top
    n = int((y0 - y1) / step)
    one = like(cv)
    for i in range(1, n):
        t = i / n
        a, b = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        one.line([(a, b), (a + gap * (1 - t * 0.25), b + 1)], cols[2], max(1, width - 1))
        if width > 2:
            one.line([(a, b + 1), (a + gap * (1 - t * 0.25), b + 2)], cols[0])
    over(cv, one)
    for s in (0, 1):
        one = like(cv)
        a, b = (x0 + gap * s, y0), (x1 + gap * 0.75 * s, y1)
        one.line([a, b], cols[1], width)
        one.line([(a[0] - 1, a[1]), (b[0] - 1, b[1])], cols[2])
        if width > 2:
            one.line([(a[0] + 1, a[1]), (b[0] + 1, b[1])], cols[0])
        over(cv, one)


def armillary(cv: Cv, cx: float, cy: float, r: float) -> None:
    """놋쇠 혼천의. 기운 고리 셋이 가운데의 별을 두른다"""
    x, y = mesh(cv.w, cv.h)
    one = like(cv)
    one.poly([(cx - 3, cy + r - 2), (cx + 3, cy + r - 2), (cx + 6, cy + r + 6), (cx - 6, cy + r + 6)], BRASS[1]).line([(cx - 2, cy + r), (cx - 5, cy + r + 5)], BRASS[3])
    over(cv, one)

    def ring(rx: float, ry: float, rot: float, front: bool | None, w: float) -> None:
        c, s = math.cos(rot), math.sin(rot)
        u, v = (x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c
        a, b = np.hypot(u / rx, v / ry) <= 1, np.hypot(u / max(rx - w, 0.1), v / max(ry - w, 0.1)) <= 1
        m = a & ~b & ((v > 0) if front else (v <= 0) if front is False else True)
        q = like(cv)
        paint(q, 2.7 - (u + v) / r * 1.3, GOLD, m)
        over(cv, q)

    ring(r, r * 0.34, -0.42, False, 2)
    ring(r * 0.36, r, 0.30, None, 2)
    q = like(cv)
    dome(q, cx, cy, r * 0.32, r * 0.32, [FOX[2], FIRE[3], FIRE[4], WHITE], 0.2)
    over(cv, q)
    ring(r, r, 0, None, 2.4)
    ring(r, r * 0.34, -0.42, True, 2)


def seat() -> Cv:
    """병 모양으로 쌓은 돌 천문대. 왼쪽에 펼친 별 지도, 오른쪽에 긴 사다리.

    왕의 머리가 왼쪽 위로 오므로 볼거리를 왕의 양옆과 머리 위에 둔다
    """
    cv = Cv(SEAT_W, SEAT_H)
    x, y = mesh(SEAT_W, SEAT_H)
    c = 86.0
    half = np.interp(y, *zip(*BOTTLE))
    # 네모난 받침 두 단
    for y0, y1, w in ((172, 181, 74), (163, 173, 64)):
        one = like(cv)
        m = (np.abs(x - c + 6) <= w) & (y >= y0) & (y < y1)
        joint = (np.floor((x + (y0 % 7) * 5) / 17) != np.floor((x - 1 + (y0 % 7) * 5) / 17))
        paint(one, 4.4 - (x - c) / 90 + (y < y0 + 2) * 1.2 - (y > y1 - 3) * 1.3 - joint * 1.5 + (fbm(x, y, 7, 3, 8700, 2) - 0.5) * 1.4, CHALK, m)
        over(cv, one)
    one = like(cv)
    masonry(one, x, y, c, half, (np.abs(x - c) <= half) & (y >= 48) & (y < 165), 9, 14, 8710)
    over(cv, one)
    # 돌에 새겨 놋쇠를 박은 별자리
    for chain in (((52, 124), (61, 132), (58, 146), (70, 150)), ((118, 112), (108, 122), (116, 134), (126, 140), (122, 152)), ((68, 60), (76, 54), (88, 58), (100, 53))):
        cv.line(list(chain), BRASS[1])
        for px, py in chain:
            cv.rect(px - 1, py - 1, 3, 3, BRASS[2]).px(px - 1, py - 1, FIRE[4])
    # 창. 안에 모아 둔 별빛이 샌다
    one = like(cv)
    one.rect(87, 74, 24, 24, IVORY[3]).rect(87, 95, 24, 3, IVORY[1]).rect(108, 75, 3, 22, IVORY[1])
    over(cv, one)
    one = like(cv)
    d = np.hypot(x - 98, y - 87)
    paint(one, 3.4 - d / 4.2, [BLUE[0], BLUE[1], BLUE[2], BLUE[3]], (x >= 90) & (x < 108) & (y >= 77) & (y < 95))
    over(cv, one)
    cv.poly(five(98, 87, 7.6, 0.12), BRASS[2]).poly(five(98, 87, 6.2, 0.12), FIRE[3]).poly(five(98, 86.6, 4, 0.12), FIRE[4]).rect(97, 85, 2, 2, WHITE)
    star(cv, 104, 80, FIRE[4], WHITE)
    star(cv, 92, 92, FIRE[4], WHITE)
    # 우물 정 자로 얹은 돌보
    for y0, w, h, ends in ((40, 33, 8, True), (33, 27, 7, False)):
        one = like(cv)
        one.rect(round(c - w), y0, w * 2, h, IVORY[2]).rect(round(c - w), y0, w * 2, 2, IVORY[3]).rect(round(c - w), y0 + h - 2, w * 2, 2, IVORY[0])
        for px in range(round(c - w) + 13, round(c + w) - 4, 17):
            one.rect(px, y0 + 1, 1, h - 2, IVORY[0])
        one.rect(round(c + w) - 6, y0 + 2, 6, h - 3, IVORY[1])
        over(cv, one)
        if ends:
            # 앞으로 나온 보의 마구리
            for px in (c - 20, c + 14):
                one = like(cv)
                one.rect(round(px), y0 - 2, 10, 11, IVORY[3]).rect(round(px) + 7, y0 - 1, 3, 10, IVORY[1]).rect(round(px), y0 + 7, 10, 2, IVORY[0]).rect(round(px) + 3, y0 + 2, 3, 3, BRASS[2]).px(round(px) + 3, y0 + 2, FIRE[4])
                over(cv, one)
    armillary(cv, c, 16, 14)
    # 사다리는 꼭대기에 걸쳐졌다
    ladder(cv, (141, 178), (111, 28), 14, 11.5)
    # 별 지도를 건 장대와 줄
    pole(cv, 6, 42, 176, 4)
    one = like(cv)
    one.rect(4, 47, 58, 3, DIRT[3]).rect(4, 47, 58, 1, DIRT[5]).rect(4, 49, 58, 1, DIRT[1])
    dome(one, 8, 41, 4, 4, GOLD, 0.1)
    over(cv, one)
    for px in (14, 50):
        cv.line([(px, 50), (px, 56)], INK, 3).line([(px, 50), (px, 56)], RED[2])
    chart(cv, 9, 59, 46, 70)
    # 세다 만 별 바구니와 병에 담은 별
    one = like(cv)
    one.poly([(18, 160), (42, 160), (39, 176), (21, 176)], DIRT[3]).rect(17, 158, 27, 4, DIRT[4]).rect(17, 158, 27, 1, DIRT[5])
    for j in range(163, 176, 4):
        for i in range(20 + (j // 4 % 2) * 3, 41, 6):
            one.rect(i, j, 3, 2, DIRT[5]).rect(i, j + 2, 3, 1, DIRT[1])
    basket = one
    for sx, sy, r0, rot in ((23, 154, 6, 0.3), (37, 153, 6.4, -0.3), (30, 150, 7, 0.05)):
        one = like(cv)
        one.poly(five(sx, sy, r0, rot), BRASS[2]).poly(five(sx - 0.5, sy - 0.5, r0 * 0.66, rot), BRASS[3]).px(sx, sy - 2, FIRE[4])
        over(cv, one)
    over(cv, basket)
    # 발치의 풀과 구름
    one = like(cv)
    billow(one, [(4.5, 176, 3.4), (10, 175, 5.0), (16, 178, 3.6)], [ROSE[2], SKIN[3], GLOW, WHITE], bias=0.16, floor_y=181)
    billow(one, [(127, 178, 3.6), (133, 175, 5.4), (140, 177, 4.0)], [ROSE[2], SKIN[3], GLOW, WHITE], bias=0.16, floor_y=181)
    over(cv, one, PURPLE[2])
    for i, px in enumerate((46, 60, 78, 95, 112, 148)):
        sprig(cv, px, 179, i)
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"windsock": windsock(), "umbrellas": umbrellas(), "drum": drum(), "fence": fence(), "kite": kite(), "seat": seat()}
    out |= {f"lamp{i}": lamp(i) for i in range(2)}
    return {P + n: c for n, c in out.items()}


# ---------------------------------------------------------------- 전투 배경

# 천문대의 가운데. 왕의 싸움에서 왕의 머리와 겹치지 않게 왼쪽으로 비켜 둔다
CX = 214
SKY = [NIGHT[1], BLUE[0], BLUE[1], BLUE[2], BLUE[3], PURPLE[3], ROSE[2], SKIN[3], GLOW]
# 비어 있는 일곱 자리. 국자 모양으로 하늘을 가로지른다
SEVEN = ((62, 20), (110, 14), (150, 30), (302, 16), (312, 45), (388, 50), (398, 20))


def bank_line() -> np.ndarray:
    """뜬 섬의 뒤쪽 끝. 가운데가 멀고 양옆은 앞으로 굽어 온다"""
    x, _ = mesh(BW, BH)
    side = np.clip((np.abs(x - 240) - 60) / 180, 0, 1)
    return np.round(114 + side**1.8 * 22 + (fbm(x, x * 0, 19, 9, 8801, 2) - 0.5) * 5)


def sky(cv: Cv) -> None:
    """남빛에서 분홍, 살구빛으로 내려오는 새벽하늘과 은하수"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 60, 5, 8810, 3) - 0.5
    warm = np.exp(-(((x - CX) / 150) ** 2)) * 12
    lev = np.interp(y + n * 16 + warm * np.clip((y - 20) / 50, 0, 1), [0, 10, 26, 44, 56, 66, 76, 88, 104], [0.6, 1.5, 2.5, 3.5, 4.5, 5.5, 6.5, 7.5, 8.6])
    # 은하수: 왼쪽 위에서 오른쪽으로 비스듬히 흐르는 옅은 띠
    axis = 40 - (x - 20) * 0.13 + np.sin(x / 60) * 6
    band = np.exp(-(((y - axis) / 13) ** 2)) * np.clip(1.2 - np.abs(x - 210) / 330, 0, 1)
    cloudy = fbm(x + y, y - x * 0.13, 16, 5, 8812, 3)
    lev = lev + (band * (0.6 + cloudy) > 0.62) * 0.9 + (band * cloudy > 0.52) * 0.8 - (np.abs(y - axis - 2) < 2.4) * (cloudy < 0.42) * 0.9
    paint(cv, lev, SKY, y >= 0, 3)
    r = rng(8814)
    for _ in range(330):
        px, py = int(r.integers(2, BW - 2)), int(r.integers(4, 66))
        a = float(band[py, px])
        if r.random() > 0.22 + a * 0.9 or py > 60 - r.random() * 30:
            continue
        c = r.random()
        cv.px(px, py, WHITE if c < 0.3 else BLUE[4] if c < 0.7 else PURPLE[4])
    for px, py in ((28, 40), (88, 36), (134, 50), (176, 10), (262, 10), (330, 14), (344, 38), (420, 44), (446, 14), (410, 10), (24, 10), (46, 54)):
        star(cv, px, py, BLUE[4], WHITE)
    for px, py in ((84, 8), (340, 26), (436, 30), (128, 32)):
        star(cv, px, py, BRASS[3], WHITE, 2)


def empty_stars(cv: Cv) -> None:
    """국자 모양 별자리의 빈 일곱 자리. 점선으로 자리만 잡아 두고 연필로 가운데를 표시했다"""
    pairs = [*zip(SEVEN, SEVEN[1:]), (SEVEN[6], SEVEN[3])]
    for (ax, ay), (bx, by) in pairs:
        ln = math.hypot(bx - ax, by - ay)
        for i in range(int(ln)):
            if 10 < i < ln - 10 and i % 6 < 3:
                cv.px(round(ax + (bx - ax) * i / ln), round(ay + (by - ay) * i / ln), STEEL[3])
    x, y = mesh(BW, BH)
    for px, py in SEVEN:
        d = np.hypot(x - px, y - py)
        a = np.degrees(np.arctan2(y - py, x - px)) % 45
        lay(cv, x * 0, [BLUE[0]], d < 7.4)
        lay(cv, x * 0, [FIRE[4]], (d < 8.4) & (d >= 7.0) & (a < 27))
        # 자로 그은 십자와 별의 밑그림
        cv.line([(px - 11, py), (px - 9, py)], STEEL[3]).line([(px + 9, py), (px + 11, py)], STEEL[3]).line([(px, py - 10), (px, py - 9)], STEEL[3]).line([(px, py + 9), (px, py + 10)], STEEL[3])
        pts = [(round(a), round(b)) for a, b in five(px, py, 5.4)]
        cv.line([*pts, pts[0]], BLUE[2])


def spire(cv: Cv, cx: float, top: float, foot: float, w0: float, w1: float, seed: int, bias: float = 0.0) -> None:
    """구름을 뚫고 솟은 흰 바위 봉우리. 층층이 어깨가 졌고 어깨마다 풀이 앉았다"""
    one = Cv(BW, BH)
    x, y = mesh(BW, BH)
    r = rng(seed)
    # 어깨: 아래로 갈수록 한쪽씩 넓어진다
    left, right = np.full(BH, float(w0)), np.full(BH, float(w0))
    for side in (left, right):
        at, n = top + r.uniform(8, 20), 3
        while at < foot:
            side[int(at):] += (w1 - w0) / n
            at += r.uniform(14, 26)
    jag = np.round((fbm(np.arange(BH)[None, :] * 1.0, np.zeros((1, BH)), 4, 9, seed + 1, 2)[0] - 0.5) * 5)
    l, rr = (cx - left + jag)[:, None], (cx + right + jag[::-1])[:, None]
    crown = top + np.round(np.abs((x - cx) / w0) ** 2 * 2 + (fbm(x, x * 0, 4, 9, seed + 2, 1) - 0.5) * 5)
    m = (x >= l) & (x <= rr) & (y >= crown) & (y < foot)
    q = (x - l) / np.maximum(rr - l, 1)
    crag(one, m, CHALK, seed + 3, 9, 24, 1.5 - q * 2.4 + bias)
    # 윗면마다 앉은 풀
    ledge = m & ~np.roll(m, 1, 0)
    g = np.round(2 + fbm(x, x * 0, 3, 9, seed + 6, 2) * 4)
    deep = np.zeros_like(m)
    for k in range(6):
        deep |= np.roll(ledge & (g > k), k, 0)
        lay(one, x * 0, [(DEW, SOD, SOD, ROOT, ROOT, ROOT)[k]], np.roll(ledge & (g > k), k, 0) & m)
    cv.paste(one.outline(PURPLE[1]), 0, 0)


def isle(cv: Cv, cx: float, top: float, w: float, h: float, seed: int, pale: bool = False) -> None:
    """하늘에 뜬 풀밭 한 조각. 아래로 뾰족한 바위가 매달렸다"""
    one = Cv(BW, BH)
    x, y = mesh(BW, BH)
    q = (x - cx) / w
    lip = top + np.sqrt(np.clip(1 - q * q, 0, 1)) * w * 0.10
    depth = h * np.clip(1 - np.abs(q) ** 1.3, 0, 1) * (0.55 + fbm(x, x * 0, 4.5, 9, seed, 2) * 0.75)
    m = (np.abs(q) < 1) & (y >= lip) & (y <= lip + 2 + depth)
    if pale:
        paint(one, 2.6 - q * 1.2 - (y - top) / h * 1.2 + (fbm(x, y, 4, 6, seed + 1, 2) - 0.5) * 2, [PURPLE[2], PURPLE[3], PURPLE[3], ROSE[2]], m)
    else:
        crag(one, m, CHALK, seed + 1, 7, 13, 1.7 - q * 1.2 - (y - top) / h * 1.9)
    sod = (np.abs(q) < 1) & (y >= top - np.sqrt(np.clip(1 - q * q, 0, 1)) * w * 0.07) & (y < lip + 1 + fbm(x, x * 0, 3, 9, seed + 2, 2) * 3)
    paint(one, 2.9 - (y - top) * 0.35 - q * 0.4 + (fbm(x, y, 5, 1.6, seed + 3, 2) - 0.5) * 1.4, [ROOT, SOD, DEW] if not pale else [TEAL[2], TEAL[3], TEAL[3]], sod)
    cv.paste(one if pale else one.outline(PURPLE[1]), 0, 0)


def mound(cv: Cv, cx: float, cy: float, r: float, seed: int, ramp: Sequence[str], bias: float = 0.0) -> None:
    """뭉게구름 한 송이. 가운데가 솟고 양옆으로 잦아든다"""
    g = rng(seed)
    w, h = int(r * 6) + 8, int(r * 2.6) + 6
    one = Cv(w, h)
    base, mid = h - 3.0, w / 2
    balls: list[Ball] = []
    for k, s in enumerate((-1.75, 1.8, -1.0, 1.05, 0.0)):
        rr = r * (1.05 - abs(s) * 0.33) * g.uniform(0.88, 1.12)
        balls.append((mid + s * r + g.uniform(-0.2, 0.2) * r, base - rr * 0.55 - (k == 4) * r * 0.28, rr))
    # 앞에 얹힌 잔 덩이
    if r > 4.5:
        balls += [(mid + g.uniform(-1.2, -0.3) * r, base - r * 0.22, r * 0.5), (mid + g.uniform(0.3, 1.3) * r, base - r * 0.18, r * 0.44)]
    billow(one, balls, ramp, 0, bias, 0.86, base)
    paste_in(cv, one, round(cx - mid), round(cy - base))


def cloud_sea(cv: Cv, bank: np.ndarray) -> None:
    """겹겹의 구름 바다. 멀수록 잘고 옅으며 가까울수록 굵고 그늘이 짙다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 30, 3, 8870, 2) - 0.5
    paint(cv, 2.4 - (y - 88) / 17 + n * 1.6, [PURPLE[3], ROSE[2], SKIN[3], GLOW], (y >= 88 + np.round(np.sin(x / 31) * 1.5)) & (y < bank + 2), 2)
    r = rng(8872)
    at, row = 90.0, 0
    while at < 142:
        # 덩이가 잘면 멀리서 튀밥이나 자갈로 보인다
        size = 4.4 + (at - 88) * 0.24
        ramp = [ROSE[2], SKIN[3], GLOW, WHITE] if at < 100 else DAWN
        px = -r.uniform(0, 2) * size
        while px < BW + 4:
            rr = size * r.uniform(0.7, 1.35)
            cy = at + r.uniform(-1.2, 1.2)
            if cy < bank[0, int(np.clip(px, 0, BW - 1))] + 6:
                mound(cv, px, cy, rr, 9000 + row * 100 + int(px) % 97, ramp, 0.02 if at < 100 else -0.05)
            px += rr * r.uniform(3.8, 6.0)
        at += 5.0 + (at - 88) * 0.24
        row += 1


def tower(cv: Cv) -> None:
    """봉우리 위의 돌 천문대와, 지붕 위로 목을 뽑은 왕"""
    one = Cv(120, 110)
    x, y = mesh(120, 110)
    c = 60
    half = np.interp(y, [44, 52, 62, 76, 92], [15, 15, 18, 24, 26])
    p = like(one)
    p.rect(27, 91, 66, 5, IVORY[2]).rect(27, 91, 66, 1, IVORY[3]).rect(27, 94, 66, 2, IVORY[0]).rect(80, 92, 13, 3, IVORY[1])
    over(one, p)
    p = like(one)
    masonry(p, x, y, c, half, (np.abs(x - c) <= half) & (y >= 45) & (y < 92), 5, 8, 8850, 0.8)
    over(one, p)
    # 별빛이 새는 창
    p = like(one)
    p.rect(55, 60, 12, 12, IVORY[3])
    over(one, p)
    one.rect(57, 62, 8, 8, FIRE[3]).rect(58, 63, 6, 6, FIRE[4]).rect(60, 64, 2, 3, WHITE)
    # 목은 지붕의 우물 속에서 나온다
    king_far(one, c)
    p = like(one)
    p.rect(40, 43, 40, 5, IVORY[2]).rect(40, 43, 40, 1, IVORY[3]).rect(40, 47, 40, 1, IVORY[0]).rect(72, 44, 8, 3, IVORY[1])
    for px in (45, 68):
        p.rect(px, 41, 7, 8, IVORY[3]).rect(px + 5, 42, 2, 7, IVORY[1]).rect(px, 48, 7, 1, IVORY[0])
    over(one, p)
    # 지붕 너머로 늘어뜨린 목도리 자락
    p = like(one)
    p.poly([(63, 38), (69, 39), (71, 52), (68, 64), (63, 63), (65, 52)], BLUE[2]).line([(64, 40), (66, 52), (64, 62)], BLUE[1]).line([(69, 41), (70, 52), (68, 63)], PAPER[2])
    p.px(67, 45, FIRE[4]).px(68, 51, FIRE[4]).px(66, 57, FIRE[4])
    over(one, p)
    ladder(one, (90, 93), (72, 39), 9, 8, (DIRT[1], DIRT[3], DIRT[5]), 1)
    paste_in(cv, one.outline(), CX - 60, 10)


def king_far(one: Cv, c: int) -> None:
    """망원경으로 빈자리를 세는 기린. 앞에 설 왕과 같은 빛깔과 차림이다"""
    # 목. 완만하게 굽어 왼쪽 하늘을 본다
    p = like(one)
    neck = smooth([(c + 1, 40, 5.8), (c + 3, 36, 5.4), (c + 2, 28, 4.6), (c - 3, 19, 4.2)], 8)
    tube(p, neck, HIDE, 8860, 0.1)
    inside = alpha(p)
    x, y = mesh(one.w, one.h)
    for px, py, rx, ry in ((c + 6, 37, 2.6, 2.6), (c, 34, 2.4, 2.4), (c + 5, 30, 2.2, 2.6), (c, 27, 2.2, 2.0), (c + 3, 23, 2.4, 2.0), (c - 3, 21, 2.0, 1.8)):
        q = np.hypot((x - px) / rx, (y - py) / ry)
        lay(p, (x + y > px + py) + 0.0, [COAT[3], COAT[2]], inside & (q < 1))
    # 갈기
    p.line([(c + 7, 36), (c + 6, 27), (c + 1, 17)], LACQ[1], 2)
    over(one, p)
    # 뒤쪽 귀와 뿔
    p = like(one)
    p.line([(c - 4, 11), (c - 4, 6)], PAPER[2], 2).rect(c - 6, 4, 4, 3, HAIR[1]).line([(c + 2, 11), (c + 3, 6)], PAPER[2], 2).rect(c + 2, 4, 4, 3, HAIR[1])
    p.poly([(c + 3, 13), (c + 11, 10), (c + 12, 13), (c + 6, 17)], PAPER[2]).line([(c + 6, 14), (c + 10, 12)], ROSE[2])
    over(one, p)
    # 머리와 긴 주둥이. 위를 향해 들렸다
    p = like(one)
    p.poly([(c - 6, 10), (c + 3, 10), (c + 5, 15), (c + 1, 21), (c - 6, 21), (c - 15, 19), (c - 18, 15), (c - 16, 12), (c - 11, 13)], PAPER[2])
    p.poly([(c - 15, 19), (c - 18, 15), (c - 16, 12), (c - 12, 13), (c - 11, 19)], IVORY[3]).poly([(c - 2, 10), (c + 3, 10), (c + 5, 15), (c + 1, 15)], COAT[3]).line([(c - 6, 20), (c, 20)], PAPER[0])
    p.line([(c - 16, 17), (c - 10, 18)], LACQ[1]).px(c - 16, 14, INK)
    over(one, p)
    # 뿔 사이의 초승달
    p = like(one)
    p.oval(c - 4, 1, 7, 8, BRASS[3])
    p.oval(c - 2, 0, 6, 7, None)
    over(one, p)
    # 눈에 댄 놋쇠 망원경. 끝이 빈자리를 가리킨다
    p = like(one)
    p.line([(c - 5, 13), (c - 18, 7)], BRASS[1], 5).line([(c - 5, 12), (c - 18, 6)], BRASS[2], 3).line([(c - 6, 11), (c - 18, 5)], BRASS[3])
    p.line([(c - 17, 7), (c - 26, 3)], BRASS[2], 6).line([(c - 17, 5), (c - 26, 1)], BRASS[3], 1).line([(c - 13, 10), (c - 12, 4)], RED[2], 2)
    p.line([(c - 28, 5), (c - 26, 0)], FOXF[2], 2)
    over(one, p)
    # 목도리처럼 감은 별 지도
    p = like(one)
    p.poly([(c - 6, 36), (c + 9, 34), (c + 11, 39), (c + 8, 43), (c - 5, 44), (c - 7, 40)], BLUE[2]).line([(c - 6, 40), (c + 10, 38)], BLUE[1]).line([(c - 6, 36), (c + 9, 34)], PAPER[2]).line([(c - 5, 44), (c + 8, 43)], PAPER[2])
    p.dots([(int(c) - 3, 38), (int(c) + 2, 41), (int(c) + 6, 37)], FIRE[4])
    over(one, p)


# 뛰는 다리와 선 다리
SHEEP = ["....www.ww....", "...wwwwwwwww..", ".kkwwwwwwwwww.", "kkkkwwwwwwwww.", "kwkkwwwwwwwwws", "kkkkwwwwwwwwss", "kkkswwwwwwwss.", ".k..ssssssss.."]
LEGS = (["....kk...kk...", "....k.....k...", "....k.....k..."], ["..kkk....kkk..", ".kk........kk.", ".............."])


def far_life(cv: Cv) -> None:
    """뜬 풀밭의 식구들: 울타리를 차례로 넘는 양, 줄지어 나는 기러기"""
    isle(cv, 352, 88, 47, 22, 8860)
    one = Cv(28, 18)
    for px in (3, 11, 19):
        one.rect(px, 2, 3, 13, DIRT[3]).rect(px, 2, 1, 13, DIRT[5])
    one.rect(1, 5, 25, 2, DIRT[4]).rect(1, 10, 25, 2, DIRT[4])
    paste_in(cv, one.outline(), 337, 72)
    for px, py, hop in ((306, 75, 0), (326, 63, 1), (353, 60, 1), (374, 74, 0)):
        one = Cv(18, 14)
        one.grid(2, 1, [*SHEEP, *LEGS[hop]], {"w": WHITE, "s": STEEL[3], "k": HAIR[0]})
        rim_ = alpha(one.copy().outline(NIGHT[3])) & ~alpha(one)
        lay(one, np.zeros((14, 18)), [NIGHT[3]], rim_)
        paste_in(cv, one, px, py)
    wings = ([".......ww....", "......www....", ".....wwww....", "obbbbwwwbbbt.", ".bb.bbbbbbt..", "......bbb...."], ["obbbb...bbbt.", ".bb.bbbbbbt..", ".....wwwb....", "......www....", ".......ww....", "............."])
    for i, (px, py) in enumerate(((252, 52), (266, 45), (281, 38), (268, 60), (284, 67))):
        one = Cv(16, 9)
        one.grid(2, 1, wings[i % 2], {"b": DIRT[3], "w": DIRT[4], "o": FIRE[2], "t": IVORY[3]})
        paste_in(cv, one.outline(NIGHT[1]), px, py)


def far_land(cv: Cv) -> None:
    """먼 봉우리와 뜬 섬. 양옆의 봉우리가 하늘을 액자처럼 두른다"""
    isle(cv, 163, 72, 14, 12, 8841, True)
    isle(cv, 428, 72, 13, 12, 8842, True)
    isle(cv, 284, 78, 10, 9, 8843, True)
    spire(cv, 66, 58, 116, 7, 13, 8874, 0.2)
    spire(cv, 38, 34, 122, 9, 17, 8875)
    spire(cv, 6, 12, 130, 13, 24, 8876, -0.2)
    spire(cv, 412, 66, 116, 6, 12, 8877, 0.2)
    spire(cv, 444, 42, 122, 9, 16, 8878)
    spire(cv, 476, 18, 130, 13, 25, 8879, -0.2)
    # 바람 자루를 세운 작은 섬
    isle(cv, 112, 84, 24, 18, 8844)
    one = Cv(24, 28)
    one.rect(4, 3, 2, 22, DIRT[4]).rect(5, 3, 1, 22, DIRT[2])
    for k, (a, b, w) in enumerate(((6, 4, 7), (9, 4, 6), (12, 5, 5), (15, 7, 4), (17, 9, 3))):
        one.rect(a, b, 3, w, FIRE[2] if k % 2 == 0 else WHITE)
    paste_in(cv, one.outline(), 114, 58)
    one = Cv(12, 14)
    dome(one, 5.5, 7, 4.4, 4.4, [BLUE[2], BLUE[3], FOXF[2], FOXF[3]], 0.1)
    one.rect(4, 1, 3, 2, DIRT[4]).rect(3, 11, 5, 2, IVORY[2]).rect(4, 5, 3, 4, FIRE[3]).rect(5, 5, 1, 3, FIRE[4])
    paste_in(cv, one.outline(), 95, 71)
    # 천문대가 선 봉우리
    spire(cv, CX, 101, 126, 36, 50, 8880, 0.2)


def flagstones(cv: Cv, u: np.ndarray, v: np.ndarray, where: np.ndarray, far: np.ndarray, e: np.ndarray) -> None:
    """천문대 앞마당에 깔린 납작한 돌. 풀에 반쯤 묻혔다.

    풀빛과 밝기가 비슷한 회백색만 써서 땅인 줄은 알되 그 위의 몹이 묻히지 않게 한다
    """
    x, y = mesh(BW, BH)
    r = rng(8920)
    j = [(r.random((40, 40)) - 0.5) * 0.7 for _ in range(2)]
    bend = fbm(u, v, 26, 8, 8921, 2) - 0.5
    ci, cj, f1, f2, dx, dy = worley(u / 34 + 20 + bend * 0.5, v / 9 + 3 + bend * 0.4, *j)
    pick = r.random((40, 40))[cj % 40, ci % 40]
    # 천문대에서 내려온 길이 가운데에서 넓어진다
    lane = CX + (240 - CX) * np.clip((y - 116) / 50, 0, 1)
    spread = 30 + np.clip((y - 118) / 46, 0, 1) ** 1.4 * 112
    near = np.clip(1.25 - np.hypot((x - lane) / spread, np.maximum(y - 180, 0) / 46), 0, 1)
    worn = (fbm(u + 90, v, 14, 3, 8922, 2) - 0.5) * 0.5
    # 멀리 흩어진 조각은 깨진 유리처럼 보여 뺀다
    stone = where & (e > 6) & (near > 0.36) & (pick < near * 1.05) & (f2 - f1 > 0.16 + worn * 0.4)
    stone = clean(stone + 0.0, 2) > 0
    lit = stone & ~np.roll(stone, 1, 0)
    under = ~stone & np.roll(stone, 1, 0) & where
    tone = pick * 7 % 1 + worn
    lay(cv, (tone > 0.62) + 0.0, [IVORY[1], STEEL[2]], stone)
    lay(cv, x * 0, [IVORY[2]], lit & (tone > 0.2))
    lay(cv, x * 0, [ROOT], under)


def blades(cv: Cv, bank: np.ndarray, far: np.ndarray, r: np.random.Generator) -> None:
    """선 풀잎. 가로결만 있으면 풀밭이 호수로 보인다. 가까울수록 길고 가운데는 드물다"""
    for px in range(3, BW - 4, 3):
        # 섬 끝의 풀은 구름을 등지고 삐죽삐죽 솟는다
        top = int(bank[0, px])
        for k in range(int(r.integers(0, 3))):
            tall = int(r.integers(2, 5))
            cv.line([(px + k, top + 3), (px + k + int(r.integers(-1, 2)), top + 3 - tall)], (SOD, ROOT, DEW)[int(r.integers(3))])
    todo = [(int(r.integers(3, BW - 6)), int(r.integers(122, BH - 2))) for _ in range(900)]
    for px, py in sorted(todo, key=lambda q: q[1]):
        if py < bank[0, px] + 9 or r.random() > np.clip(far[py, px] * 1.1 - 0.12, 0.16, 1):
            continue
        tall = 2 + round((py - 116) / 38 + r.uniform(0, 1))
        quiet = far[py, px] < 0.8
        for k, lean in ((0, -1), (2, 0), (4, 1)):
            h = tall - (k != 2)
            cv.line([(px + k // 2, py), (px + k // 2 + lean, py - h)], ROOT if quiet or k != 2 else DEW)


def ground(cv: Cv, bank: np.ndarray) -> None:
    """뜬 섬의 풀밭. 가운데는 새벽빛을 받아 고르고, 흰 돌과 풀포기는 바깥에만 둔다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    where = y >= bank
    e = y - bank
    far = np.hypot((x - 240) / 215, (y - 174) / 70)
    g = fbm(u, v, 30, 3.2, 8901, 3) - 0.5
    g2 = fbm(u + 200, v, 15, 2.2, 8902, 2) - 0.5
    calm = np.clip(1.3 - far, 0, 1)
    lev = 2.3 + calm * 0.30 + g * (2.6 - calm * 1.1) - np.clip(far - 0.95, 0, 1) * 1.7
    paint(cv, lev, [TEAL[0], TEAL[1], SOD, LEAF[4], LEAF[4]], where, 3)
    flagstones(cv, u, v, where, far, e)
    # 등불이 떨어뜨린 빛. 테를 두르면 물에 번진 동그라미로 보인다
    for lx, ly in ((75, 162), (406, 162)):
        q = np.hypot((x - lx) / 40, (y - ly) / 11) + g2 * 0.9
        lay(cv, x * 0, [LEAF[4]], where & (clean((q < 0.72) + 0.0, 2) > 0) & (fbm(x, y, 5, 1.4, 8904, 1) > 0.36))
    # 섬의 끝: 흰 바위 턱
    lay(cv, np.clip(np.floor(3.0 - e * 0.55 + (g2 > 0) * 0.8), 0, 3), [IVORY[1], IVORY[2], IVORY[3], WHITE], where & (e < 4.6 + g2 * 5))
    lay(cv, x * 0, [ROOT], where & (e >= 4.6 + g2 * 5) & (e < 5.8 + g2 * 5))
    r = rng(8910)
    blades(cv, bank, far, r)
    for _ in range(120):
        px, py = int(r.integers(4, BW - 8)), int(r.integers(126, BH - 4))
        if far[py, px] < 0.86 or py < bank[0, px] + 9:
            if r.random() > 0.10 or py < bank[0, px] + 9:
                continue
            cv.grid(px, py, ["l.l", ".m."], {"l": DEW, "m": ROOT})
            continue
        s = (py - 60) / 90
        if r.random() < 0.72:
            sprig(cv, px, py, int(r.integers(4)))
        else:
            w = max(3, round(5 * s + r.uniform(0, 3)))
            one = Cv(w + 4, w + 2)
            dome(one, w / 2 + 1.5, w / 2, w / 2 + 0.6, w * 0.34, [IVORY[0], IVORY[1], IVORY[2], IVORY[3]], 0.12)
            cv.rect(px + 1, py + round(w * 0.8), w + 1, 1, ROOT)
            paste_in(cv, one, px, py)


def front(cv: Cv, ps: dict[str, Cv]) -> None:
    """양옆과 앞 모서리에 걸친 가까운 물건"""
    for name, px, py, f in (("lamp0", 60, 166, False), ("lamp1", 391, 166, True), ("windsock", 3, 184, False), ("kite", 426, 182, True), ("umbrellas", 2, 238, False), ("drum", 420, 239, False)):
        one = ps[P + name]
        cv.oval(px, py - 5, one.w, 7, ROOT)
        paste_in(cv, one.flip() if f else one, px, py - one.h)


def bg(ps: dict[str, Cv]) -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    sky(cv)
    empty_stars(cv)
    bank = bank_line()
    back = like(cv)
    cloud_sea(back, bank)
    # 봉우리보다 먼 구름이 먼저 깔리고, 봉우리의 발치만 다시 구름에 잠긴다
    cv.paste(back, 0, 0)
    far_land(cv)
    tower(cv)
    near = np.array(back.im)
    sink = 102 + np.round(np.sin(x / 23) * 1.5) + 5 * np.exp(-(((x - CX) / 46) ** 4))
    near[y < sink] = 0
    cv.paste(Image.fromarray(near, "RGBA"), 0, 0)
    r = rng(8886)
    for px in range(-2, BW + 6, 27):
        top_y = 102 + math.sin(px / 23) * 1.5 + 5 * math.exp(-(((px - CX) / 46) ** 4))
        mound(cv, px + r.uniform(-4, 4), top_y + r.uniform(2, 5), r.uniform(6.4, 9.6), 9900 + px, DAWN, -0.02)
    # 천문대 받침의 양 끝을 구름에 묻는다
    for px, rad in ((CX - 36, 9.0), (CX + 37, 8.0)):
        mound(cv, px, 112, rad, 9940 + px, DAWN, -0.02)
    far_life(cv)
    ground(cv, bank)
    # 섬 끝으로 넘실대는 구름. 바깥으로 갈수록 크다
    for k in range(18):
        side, t = -1 if k % 2 else 1, (k // 2) / 8
        px = 240 + side * (100 + 142 * t + r.uniform(-6, 6))
        mound(cv, px, bank[0, int(np.clip(px, 0, BW - 1))] + 3 + r.uniform(-1, 1) + t * 4, 5.0 + t * 7 + r.uniform(-1, 1), 9950 + k, DAWN, -0.02)
    for px, rad in ((104, 5.0), (86, 7.6), (380, 5.4), (400, 8.0)):
        mound(cv, px, 243, rad, 9980 + px, DAWN, -0.02)
    front(cv, ps)
    lay(cv, x * 0, [NIGHT[1]], y < 2)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["##########################", "##########################", "##########################", "##########################", "######........############", "####............##########", "###..............#########", "##................########", "##......~~~~......~~~~~###", "##....~~~~~~~~~~~~~~~~~~##",
        "##....~~~~~~~~~~~~~~~~~~##", "#.....~~~~~....~~~...~~~##", "#.....=====....===....~~##", "#.....~~~~~....~~~...~~~##", "##....~~~~~~~=~~~~~=~~~###", "##.....~~~~~~=~~~~~=~~~.##", "###.....~~~..........~..##", "####....................##",
        "######......####....######", "##########################"]


def mob(k: int) -> Image.Image:
    return cell("mobs_cloudsea.png", 0, k, 48, 48)


def lord(col: int = 0) -> tuple[Image.Image, int, int]:
    m = json.loads((SHEETS / "boss_stargazer.json").read_text())
    return cell("boss_stargazer.png", col, 0, m["fw"], m["fh"]), m["ox"], m["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    r = rng(8999)
    at = lambda i, j: PLAN[j][i] if 0 <= i < cw and 0 <= j < ch else "#"
    solid = lambda i, j: at(i, j) == "#"
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            elif at(i, j) == "~":
                name = water_name(lambda a, b: at(i + a, j + b) in "~=", int(r.integers(3)))[len(P):]
            elif at(i, j) == "=":
                name = f"ford{r.integers(3)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
            cv.paste(ts[P + name], i * T, j * T)
            if not solid(i, j):
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
    cv.im.alpha_composite(dark)
    put = [("lamp0", 4, 7), ("lamp1", 14, 13), ("lamp0", 21, 13), ("windsock", 15, 7), ("kite", 3, 11), ("umbrellas", 4, 9), ("fence", 3, 16), ("fence", 16, 17), ("drum", 5, 18), ("umbrellas", 12, 17), ("windsock", 12, 12), ("kite", 21, 17), ("seat", 10, 7)]
    items = [(ps[P + n].im, i * T + 12 - ps[P + n].w // 2, j * T + 22 - ps[P + n].h, j * T + 22) for n, i, j in put]
    im, ox, oy = lord()
    items.append((im, 10 * T + 12 - ox, 7 * T + 23 - oy, 7 * T + 23))
    for k, (i, j) in enumerate(((13, 12), (12, 13), (11, 12), (4, 14))):
        items.append((cell("heroes_field.png", 0, k * 3, 48, 48), i * T + 12 - 24, j * T + 20 - 45, j * T + 20))
    for k, (i, j) in ((0, (8, 12)), (1, (19, 12)), (2, (3, 13)), (3, (16, 16)), (0, (22, 16)), (3, (10, 17)), (2, (14, 17))):
        items.append((mob(k), i * T + 12 - 24, j * T + 20 - 45, j * T + 20))
    for im, px, py, foot in sorted(items, key=lambda q: q[3]):
        if im.width == 48 and im.height == 48:
            shade_oval(cv, px + 24, foot, 20, 6)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px, py)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 구름, 벽 윗면을 6x4칸씩 넓게 깔아 되풀이를 본다"""
    cv, r = Cv(T * 20, T * 4), rng(8998)
    for k, (name, n) in enumerate((("floor", 6), ("water", 3), ("top", 2))):
        for j in range(4):
            for i in range(6):
                cv.paste(ts[f"{P}{name}{r.integers(n)}"], (k * 7 + i) * T, j * T)
    return cv


def battle(back: Cv, king: int | None) -> Cv:
    """king은 왕의 칸 번호. 없으면 몹 다섯"""
    cv = back.copy()
    units = [(cell("heroes_battle.png", 0, k, 64, 64), hx - 32, hy - 61, hx, hy) for k, (hx, hy) in enumerate(((198, 150), (206, 212), (140, 138), (148, 196)))]
    if king is not None:
        im, ox, oy = lord(king)
        units.append((im, 316 - ox, 206 - oy, 316, 206))
    else:
        units += [(mob(k), hx - 24, hy - 45, hx, hy) for k, hx, hy in ((0, 280, 150), (1, 272, 212), (2, 336, 146), (3, 332, 200), (0, 388, 176))]
    for im, px, py, hx, hy in sorted(units, key=lambda q: q[4]):
        shade_oval(cv, hx, hy, 110 if im.width > 64 else 26, 8)
        cv.paste(im, px, py)
    return cv


def wide_bg(back: Cv) -> Cv:
    """넓은 화면에서 좌우로 뒤집어 이어 붙인 모습"""
    cv = Cv(BW * 2, BH)
    half = back.flip()
    cv.paste(half.im.crop((BW // 2, 0, BW, BH)), 0, 0).paste(back, BW // 2, 0).paste(half.im.crop((0, 0, BW // 2, BH)), BW // 2 + BW, 0)
    return cv


def gather(out: Path) -> None:
    """미리보기를 한 장에 모은다"""
    names = ("map", "bg", "battle", "battle_king", "wide", "props", "tiles", "plain")
    pics = [Image.open(out / f"{n}.png").convert("RGB") for n in names]
    pics = [im.resize((960, round(im.height * 960 / im.width)), Image.Resampling.LANCZOS if im.width > 960 else Image.Resampling.NEAREST) for im in pics]
    cols: list[list[Image.Image]] = [[], []]
    for im in pics:
        min(cols, key=lambda c: sum(q.height + 8 for q in c)).append(im)
    big = Image.new("RGB", (960 * 2 + 24, max(sum(q.height + 8 for q in c) for c in cols) + 8), "#303840")
    for k, col in enumerate(cols):
        y = 8
        for im in col:
            big.paste(im, (8 + k * 968, y))
            y += im.height + 8
    big.save(out / "all.png")


def main() -> None:
    ts, ps = tiles(), props()
    back = bg(ps)
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 4, bg="#ffffff")
        preview(pim, out / "props.png", 5)
        preview(plain_field(ts).im, out / "plain.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, None).im, out / "battle.png", 3)
        preview(battle(back, 0).im, out / "battle_king.png", 3)
        preview(wide_bg(back).im, out / "wide.png", 2)
        preview(demo(ts, ps).im, out / "map.png", 3)
        gather(out)
    want = {f"{P}{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("water", 3), ("ford", 3)) for i in range(n)} | set(shores())
    if want != set(ts):
        raise ValueError(f"타일 이름이 규격과 다름 {want ^ set(ts)}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    if {n[len(P):] for n in ps} != {"windsock", "umbrellas", "drum", "fence", "lamp0", "lamp1", "kite", "seat"}:
        raise ValueError("소품 이름이 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c):
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError("bg_cloudsea: 빈 픽셀 또는 크기 오류")
    flat_top(back, "bg_cloudsea")
    for im, n in ((tim, "tiles_cloudsea"), (pim, "props_cloudsea"), (back.im, "bg_cloudsea")):
        check(im, n)
    save(tim, "tiles_cloudsea.png", tpos)
    save(pim, "props_cloudsea.png", ppos)
    save(back.im, "bg_cloudsea.png")


if __name__ == "__main__":
    main()
