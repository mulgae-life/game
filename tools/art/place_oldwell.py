"""옛 우물 밑(oldwell)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_oldwell.py [미리보기 폴더]
- 출력: public/assets/의 tiles_oldwell·props_oldwell(png)와 bg_oldwell.png, sheets/의 표 두 개
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 전투를 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, rgba, save
from place_frogpond import cell, dome, frond, over, shade_oval
from region_lake import smooth
from world import (BH, BW, T, alpha, blade, check, clean, clipped, fbm, flat_top, ground_uv, ink, lay, mesh, paste_in, pebble, rim, rng,
                   rock_field, rock_levels, spots, stone, tile_noise)

NIGHT, STEEL, BLUE = PAL["night"], PAL["steel"], PAL["blue"]
LEAF, TEAL, IVORY, HAIR = PAL["leaf"], PAL["teal"], PAL["ivory"], PAL["hair"]
DIRT, PAPER, BRASS, FIRE, RED = PAL["dirt"], PAL["paper"], PAL["brass"], PAL["fire"], PAL["red"]
GLOW, WHITE = PAL["glow"][0], PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
BRICK = [NIGHT[0], NIGHT[1], STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
WETBRICK = [NIGHT[0], NIGHT[0], NIGHT[1], NIGHT[2], NIGHT[3], NIGHT[4]]
CARVED = [NIGHT[1], STEEL[0], STEEL[1], STEEL[2], IVORY[1], STEEL[3]]
MOSS = [LEAF[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
WOOD = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
OLDWOOD = [HAIR[0], HAIR[1], HAIR[2], DIRT[2], HAIR[3], DIRT[3]]
CORD = [DIRT[1], PAPER[0], PAPER[1], PAPER[2]]


# ---------------------------------------------------------------- 함께 쓰는 붓

def cord(cv: Cv, pts: list[tuple[float, float]], half: float = 1.6, twist: float = 4.0, ramp: list[str] = CORD) -> np.ndarray:
    """꼬인 줄. 비스듬한 골이 일정한 간격으로 감긴다"""
    x, y = mesh(cv.w, cv.h)
    path = smooth([(a, b, 1.0) for a, b in pts], 10)
    best, at, side = np.full(x.shape, 99.0), np.zeros(x.shape), np.zeros(x.shape)
    run = 0.0
    for (x0, y0, _), (x1, y1, _) in zip(path, path[1:]):
        vx, vy = x1 - x0, y1 - y0
        ln = math.hypot(vx, vy)
        if ln < 1e-6:
            continue
        t = np.clip(((x - x0) * vx + (y - y0) * vy) / ln**2, 0, 1)
        ex, ey = x - x0 - vx * t, y - y0 - vy * t
        d = np.hypot(ex, ey)
        near = d < best
        best, at = np.where(near, d, best), np.where(near, run + t * ln, at)
        side = np.where(near, (ex * vy - ey * vx) / ln, side)
        run += ln
    m = best <= half
    lev = np.where((at + side * 1.3) % twist < 1.15, 0, 2 - (side < -half * 0.35) + (np.abs(side) < 0.6))
    lay(cv, lev, ramp, m)
    return m


def pail(cv: Cv, mx: float, my: float, ang: float, r0: float, r1: float, ln: float, ramp: list[str], squash: float = 0.42,
         lid: bool = False, staves: int = 7, hoops: tuple[float, ...] = (0.24, 0.78), hoop: tuple[str, ...] = (DIRT[0], DIRT[2], DIRT[3], DIRT[4], PAPER[2])) -> np.ndarray:
    """나무쪽을 둘러 짠 두레박.

    (mx, my)는 보이는 쪽 끝의 가운데, ang은 거기서 반대 끝으로 가는 방향(라디안, 0 오른쪽, 반시계 아님).
    lid가 참이면 보이는 끝이 막힌 밑판이다(엎어 놓은 두레박)
    """
    x, y = mesh(cv.w, cv.h)
    ux, uy = math.cos(ang), math.sin(ang)
    t = (x - mx) * ux + (y - my) * uy
    o = -(x - mx) * uy + (y - my) * ux
    r = r0 + (r1 - r0) * np.clip(t / ln, 0, 1)
    q = np.clip(o / r, -1, 1)
    bow = squash * r * np.sqrt(1 - q * q)
    tt = (t - bow) / ln
    body = (np.abs(o) <= r) & (t >= 0) & (tt <= 1)
    phi = np.arcsin(q)
    k = (phi / math.pi + 0.5) * staves
    # 빛은 왼쪽 위에서 온다
    light = (-uy * np.sin(phi)) * -0.55 + (ux * np.sin(phi)) * -0.70 + np.cos(phi) * 0.45
    grain = fbm(o * 1.0 + 31, t * 0.25 + np.floor(k) * 7, 1.6, 3, 5001, 2)
    lev = len(ramp) * (0.40 + light * 0.38) + ((np.floor(k) * 5 + 2) % 3 - 1) * 0.28 + (grain - 0.5) * 1.2
    lev = np.where(k % 1 < 0.16, lev - 1.3, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1)), ramp, body)
    wide = max(1.0, ln * 0.085)
    for h in hoops:
        d = (tt - h) * ln
        band = body & (np.abs(d) <= wide)
        lay(cv, np.clip(np.floor(1.9 + light * 2.6), 0, 4), list(hoop), band)
        lay(cv, x * 0, [ramp[0]], body & (d > wide) & (d <= wide + 1))
    e = np.hypot(t / max(squash * r0, 0.5), o / r0)
    mouth = e <= 1
    if lid:
        board = np.floor((o / r0 + 1) * 2.5)
        lay(cv, clean(np.clip(np.floor(3.1 + (board % 2) * 0.7 - o / r0 * 0.5 + (grain - 0.5) * 1.6), 1, len(ramp) - 1)), ramp, mouth)
        lay(cv, x * 0, [ramp[1]], mouth & (((o / r0 + 1) * 2.5) % 1 < 0.10))
        lay(cv, x * 0, [ramp[-1]], mouth & (e > 0.90) & (t < 0))
        lay(cv, x * 0, [ramp[1]], mouth & (e > 0.90) & (t >= 0))
    else:
        rimw = 1 - 1.9 / r0
        lay(cv, x * 0, [ramp[-1]], mouth)
        lay(cv, x * 0, [ramp[2]], mouth & (o * ux - t * uy > 0) & (e > 0.8))
        inner = np.hypot(t / max(squash * r0 * rimw, 0.5), o / (r0 * rimw)) <= 1
        lay(cv, (o * ux * -1 + r0 * 0.1 > 0) * 1.0, [INK, HAIR[0]], inner)
    return body | mouth


def coin(cv: Cv, x: int, y: int, k: int = 0) -> None:
    """네모 구멍이 난 엽전. 0 누운 것, 1 비스듬한 것, 2 아주 작은 것"""
    c = {"w": BRASS[3], "y": BRASS[2], "o": BRASS[1], "d": BRASS[0], "k": HAIR[0]}
    cv.grid(x, y, ([".wyy.", "wykyo", "wyyyo", ".ooo.", ".ddd."], [".wy.", "wkyo", "yyoo", ".dd."], ["wy", "yo", "dd"])[k], c)


def lichen(cv: Cv, m: np.ndarray, seed: int, limit: float, ramp: list[str] = MOSS) -> None:
    """물건 윗면을 덮고 끝이 들쭉날쭉 흘러내린 이끼"""
    x, y = mesh(cv.w, cv.h)
    top = np.where(m.any(0), m.argmax(0), 999)
    depth = y - top[None, :]
    n = fbm(x, x * 0, 2.4, 9, seed, 2)
    b = fbm(x, y, 2.2, 1.8, seed + 1, 2)
    on = m & (depth < limit * np.clip(n * 2.6 - 0.55, 0, 1.6))
    lay(cv, clean(np.clip(np.floor(3.5 - depth / limit * 2.2 + (b - 0.5) * 2.2), 1, 4)), ramp, on)
    drip = np.zeros_like(on)
    drip[1:] = on[:-1]
    lay(cv, x * 0, [ramp[0]], drip & ~on & m)


# ---------------------------------------------------------------- 타일

FLOOR_SEED = 5020


def floor(var: int) -> Cv:
    """둥글게 닳은 바닥돌. 돌마다 밝기는 같고 색조만 다르며, 틈은 이끼로 메워져 있다"""
    cv = Cv(T, T)
    tone, edge, dx, dy = rock_field(T, T, 8, 8, FLOOR_SEED, var, (0,))
    n = tile_noise(4, FLOOR_SEED + 5, var)
    # 칸 끝을 넘는 돌은 모든 번호가 같으므로 푸른 돌은 칸 안에 통째로 든 것만 고른다
    whole = ~np.isin(tone, np.unique(np.concatenate([tone[0], tone[-1], tone[:, 0], tone[:, -1]])))
    # 여섯 가운데 둘에만 둔다. 번호마다 있으면 넓게 깔았을 때 24px마다 줄을 선다
    lay(cv, clean((whole & (tone > 0.70) & (var in (0, 4))) + 0.0), [STEEL[1], NIGHT[3]])
    # 돌 위쪽 모서리에 미끄러진 빛과 아래쪽 그늘. 드문드문 넣어 바닥이 조용하다
    lit = (dy < -0.20) & (dx < 0.12) & (edge > 0.14) & (edge < 0.40) & (tone > 0.30) & (tone < 0.70)
    lay(cv, tone * 0, [IVORY[0]], clean(lit + 0.0, 2) > 0)
    # 틈은 군데군데 닳아 끊기고, 이끼는 밝기가 돌과 같은 초록이라 바닥이 어지럽지 않다
    joint = (edge < 0.10) & (n > 0.26)
    # 칸 끝의 틈은 모든 번호가 같아 이끼를 넣으면 초록 세로줄이 생긴다
    n = n - (1 - rim()) * 0.3
    lay(cv, clean((n > (0.60, 0.46, 0.66, 0.54, 0.62, 0.50)[var % 6]) + 0.0), [STEEL[0], LEAF[1]], joint)
    lay(cv, n * 0, [LEAF[2]], clean(((edge < 0.24) & (n > 0.70)) + 0.0) > 0)
    for i, (x, y) in enumerate(spots(5040 + var, (1, 2, 1, 2, 1, 2)[var % 6], 2, T - 6, 7)):
        if i % 2:
            cv.grid(x, y, [".ll.", "lmml", ".dd."], {"l": LEAF[3], "m": LEAF[2], "d": LEAF[1]})
        else:
            cv.rect(x, y, 2, 1, STEEL[2]).px(x, y + 1, NIGHT[4])
    return cv


def extra(var: int) -> Cv:
    cv = floor((2, 9)[var])
    if var == 0:
        # 소원을 빌며 던진 동전
        for x, y, k in ((6, 7, 0), (14, 14, 1), (17, 6, 2)):
            cv.rect(x + (k < 2), y + (5, 4, 3)[k], (4, 3, 2)[k], 1, STEEL[0])
            coin(cv, x, y, k)
        return cv.px(6, 6, WHITE)
    # 떨어진 물방울이 고인 자리와 둘레로 튄 자국
    x, y = mesh(T, T)
    d = np.hypot((x - 11) / 8.0, (y - 12) / 4.8) + (fbm(x, y, 5, 4, 5050, 2) - 0.5) * 0.9
    lay(cv, clean((d < 0.86) + 0.0), [STEEL[0], NIGHT[2]], clean((d < 1.05) + 0.0) > 0)
    # 물낯에 어린 동그라미 한 줄
    ring = np.hypot((x - 11) / 4.6, (y - 12) / 2.4)
    lay(cv, x * 0, [NIGHT[4]], (d < 0.8) & (ring < 1) & (ring > 0.68) & ((y < 12) | (x > 13)))
    cv.rect(10, 12, 2, 1, STEEL[4])
    for px, py in ((4, 5), (18, 5), (19, 18)):
        cv.rect(px, py, 2, 1, NIGHT[3]).px(px, py - 1, STEEL[3])
    return cv


# 물결 한 줄. h 등, g 달빛 조각, k 그늘
WAVES = [["..hhhh..", "hhkkkkhh"], ["hhh....", "kkkhhh."], [".hhgh..", "hkkkkh."], ["...hhhhh", ".hhkkkkk"], ["hhhh", ".kkk"], [".gg.", "hhhh"]]


def water(frame: int) -> Cv:
    """달빛이 닿은 깊은 물. 좌우 끝을 넘는 물결 두 줄은 세 장이 같아 섞어 깔아도, 차례로 넘겨도 이어진다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, BLUE[0])
    c = {"h": BLUE[1], "g": BLUE[2], "k": NIGHT[0]}
    r = rng(5120)
    rows = [(4, 20, 0, 0), (16, 19, 3, 0)] + [(y, x, k, 1) for y, x, k in ((0, 7, 1), (9, 3, 2), (9, 14, 4), (13, 8, 0), (20, 4, 5), (20, 12, 1))]
    for y, x, k, free in rows:
        x += free * (int(r.integers(-1, 2)) + (0, 2, 1)[frame] * (1 if y % 2 else -1))
        for ox in (0, -T):
            cv.grid(x + ox, y, WAVES[k], c)
    # 달의 조각은 장마다 다른 자리에서 반짝인다
    gx, gy = ((13, 6), (5, 12), (16, 18))[frame]
    cv.rect(gx, gy, 3, 1, BLUE[4]).px(gx + 1, gy, GLOW)
    return cv


def shore(sides: int, nooks: int) -> Cv:
    """물 칸 가운데 땅과 맞닿은 칸. 다듬은 갓돌이 물가를 두른다.

    sides: 땅이 있는 변의 합(위 1, 오른쪽 2, 아래 4, 왼쪽 8)
    nooks: 양옆 변은 물인데 대각선만 땅인 모서리의 합(왼쪽 위 1, 오른쪽 위 2, 오른쪽 아래 4, 왼쪽 아래 8)
    """
    x, y = mesh(T, T)
    e = T - 1
    dist = [y, e - x, e - y, x]
    depth, along = np.full((T, T), 99.0), np.zeros((T, T))
    for k in range(4):
        if sides >> k & 1:
            both = 10 - np.hypot(np.maximum(10 - depth, 0), np.maximum(10 - dist[k], 0))
            near = dist[k] < depth
            depth = np.where((depth < 10) & (dist[k] < 10), both, np.minimum(depth, dist[k]))
            along = np.where(near, x if k % 2 == 0 else y, along)
    for k, (cx, cy) in enumerate(((0, 0), (e, 0), (e, e), (0, e))):
        if nooks >> k & 1:
            depth = np.minimum(depth, np.hypot(x - cx, y - cy))
    # 갓돌은 조금씩 들쭉날쭉하다. 이음매의 간격이 타일을 나누는 수라 이웃과 이어진다
    slab = np.floor(((along + 3) % T) / 8)
    depth = depth + np.array([0.0, 0.7, -0.4])[slab.astype(int)] * (rim(reach=2) > 0.6)
    land = depth < 5
    cv = water((sides + nooks) % 3)
    base = np.array(cv.im)
    calm = (base == np.array(rgba(BLUE[0]))).all(2) | (base == np.array(rgba(NIGHT[0]))).all(2)
    # 물가는 얕아 돌빛이 비친다
    lay(cv, x * 0, [BLUE[1]], (depth < 9.5) & calm)
    lay(cv, x * 0, [NIGHT[3]], (depth < 7.4) & calm & ((x * 3 + y * 5) % 7 < 4))
    face = np.zeros((T, T), bool)
    for k in range(1, 6):
        face[k:] |= land[:-k]
    face &= ~land & (depth < 11)
    foot = np.zeros((T, T), bool)
    foot[1:] = face[:-1]
    foot &= ~land & ~face
    line = ((depth < 6.1) & ~land) | foot
    lay(cv, x * 0, [NIGHT[4]], line)
    lay(cv, x * 0, [STEEL[4]], line & ((along + 5) % 12 < 4) & (rim(reach=3) > 0.6))
    seam = ((along + 3) % 8 < 1) & (nooks == 0 or sides > 0)
    # 갓돌 앞면: 위는 돌빛, 아래는 물때
    top_of = np.maximum.accumulate(np.where(land, y, -9), 0)
    fy = y - top_of
    lay(cv, np.where(seam, 0, np.where(fy < 2, 3, np.where(fy < 4, 2, 1))), [NIGHT[0], NIGHT[1], STEEL[0], NIGHT[2]], face)
    # 갓돌 윗면
    soil = np.array(floor(0).im)
    cv.paste(Image.fromarray(np.where(land[:, :, None], soil, 0).astype(np.uint8), "RGBA"), 0, 0)
    cap = land & (depth >= 0.6)
    lay(cv, x * 0, [STEEL[1]], cap)
    lay(cv, x * 0, [STEEL[0]], land & (depth < 1.2) & (depth >= 0.5))
    lay(cv, x * 0, [STEEL[0]], cap & seam)
    # 물 쪽 모서리에 걸린 달빛
    near = np.zeros_like(land)
    for a, s in ((0, 1), (0, -1), (1, 1), (1, -1)):
        q = np.roll(~land, s, a)
        if a == 0:
            q[0 if s == 1 else -1] = False
        else:
            q[:, 0 if s == 1 else -1] = False
        near |= q
    lit = near & land
    lay(cv, (slab == 1) * 1.0, [STEEL[2], STEEL[3]], lit & ~seam)
    # 이음매마다 낀 이끼
    n = tile_noise(6, 5160, 0)
    moss = cap & ~lit & (np.abs((along + 3) % 8 - 0.5) < 2.4) & (n > 0.42)
    lay(cv, (n > 0.55) * 1.0, [LEAF[2], LEAF[3]], moss)
    ys, xs = np.nonzero(land & ~np.roll(land, -1, 0) & (y < e))
    for j, i in zip(ys, xs):
        if (i * 7) % 24 in (0, 1, 5, 7, 14) and 0 < i < e:
            cv.px(i, j, LEAF[4]).px(i, j + 1, LEAF[3]).px(i, j + 2, LEAF[2 if i % 2 else 1])
    return cv


def water_name(wet: Callable[[int, int], bool], pick: int) -> str:
    """물 칸에 깔 타일 이름. wet(dx, dy)는 그 방향 이웃이 물인지, pick은 water 번호"""
    n, e, s, w = wet(0, -1), wet(1, 0), wet(0, 1), wet(-1, 0)
    sides = sum(1 << k for k, v in enumerate((n, e, s, w)) if not v)
    pairs = ((n and w, -1, -1), (n and e, 1, -1), (s and e, 1, 1), (s and w, -1, 1))
    nooks = sum(1 << k for k, (open_, dx, dy) in enumerate(pairs) if open_ and not wet(dx, dy))
    return f"oldwell_shore{sides}_{nooks}" if sides or nooks else f"oldwell_water{pick}"


def shores() -> dict[str, Cv]:
    out = {}
    for m in range(16):
        free = [k for k in range(4) if not (m >> k & 1) and not (m >> ((k + 3) % 4) & 1)]
        for c in range(16):
            if (m or c) and all(k in free for k in range(4) if c >> k & 1):
                out[f"oldwell_shore{m}_{c}"] = shore(m, c)
    return out


def ford(var: int) -> Cv:
    """물에 뜬 디딤: 줄로 엮은 널빤지, 둥근 우물 뚜껑, 어긋나게 겹친 널빤지"""
    cv = water(var)
    one = Cv(T, T)
    x, y = mesh(T, T)
    if var == 1:
        d = np.hypot((x - 11.5) / 11.4, (y - 11) / 10.6)
        board = np.floor((x + 1) / 5)
        g = fbm(x * 1.0 + board * 9, y, 1.6, 7, 5201, 2)
        lev = 2.9 + (board % 2) * 0.6 - (x - 11) / 24 - (y - 11) / 30 + (g - 0.5) * 2.0
        lev = np.where((x + 1) % 5 < 1, 1, lev)
        lay(one, clean(np.clip(np.floor(lev), 1, 4)), OLDWOOD, d <= 1)
        lay(one, x * 0, [OLDWOOD[5]], (d <= 1) & (d > 0.90) & (x + y < 22))
        lay(one, x * 0, [OLDWOOD[1]], (d <= 1) & (d > 0.90) & (x + y >= 22))
        # 가로지른 손잡이 둘
        for hy in (6, 14):
            one.rect(4, hy, 16, 3, OLDWOOD[4]).rect(4, hy, 16, 1, DIRT[4]).rect(4, hy + 3, 16, 1, HAIR[0])
            one.dots([(6, hy + 1), (17, hy + 1)], STEEL[0])
        one.dots([(3, 11), (4, 11), (3, 12), (18, 18), (19, 17), (18, 17)], LEAF[3])
    else:
        rows = (((1, 1, 22), (1, 8, 22), (0, 15, 23)), ((1, 0, 20), (3, 7, 21), (0, 15, 22)))[var // 2]
        for k, (bx, by, bw) in enumerate(rows):
            p = Cv(T, T)
            m = (x >= bx) & (x < bx + bw) & (y >= by) & (y < by + 7)
            for ex, ey in ((bx, by), (bx + bw - 1, by + 6)):
                m &= ~((x == ex) & (y == ey))
            g = fbm(x + k * 13, y * 1.0 + k * 5, 7, 1.5, 5210 + var * 5 + k, 2)
            lev = 3.0 - (y - by) / 7 * 0.9 + (g - 0.5) * 2.2
            lay(p, clean(np.clip(np.floor(lev), 1, 4)), OLDWOOD, m)
            lay(p, x * 0, [OLDWOOD[5]], m & (y == by))
            lay(p, x * 0, [OLDWOOD[0]], m & (y == by + 6))
            over(one, p, HAIR[0])
            one.dots([(bx + 2, by + 3), (bx + bw - 3, by + 3)], STEEL[0]).dots([(bx + 2, by + 2), (bx + bw - 3, by + 2)], STEEL[2])
        if var == 0:
            for rx in (6, 16):
                for j in range(1, 21):
                    one.px(rx, j, PAPER[1 if j % 3 else 0]).px(rx + 1, j, PAPER[2 if j % 3 == 1 else 0])
        else:
            # 부러진 모서리와 이끼
            one.rect(18, 0, 2, 3, None).px(17, 0, None).rect(0, 20, 2, 2, None)
            one.dots([(9, 1), (10, 1), (11, 1), (10, 2), (11, 2), (4, 16), (5, 16), (6, 16), (5, 17)], LEAF[3]).dots([(12, 1), (11, 3), (7, 16), (6, 17)], LEAF[2])
    m = alpha(one)
    sh = np.zeros_like(m)
    sh[1:] = m[:-1]
    # 널 둘레의 물은 그늘지고 아래로 물결이 비친다. 이어 놓아도 칸이 나뉘어 보이도록 가장자리를 남긴다
    lay(cv, x * 0, [NIGHT[0]], alpha(one.copy().outline()) & ~m)
    lay(cv, x * 0, [NIGHT[0]], sh & ~m)
    cv.paste(one, 0, 0)
    return cv


def wall_top(var: int) -> Cv:
    """돌 윗면을 덮은 이끼. 넓게 깔리므로 어둡고 조용하다"""
    cv = Cv(T, T)
    tone, edge, dx, dy = rock_field(T, T, 8, 8, 5305, var, (0,))
    lay(cv, clean(np.floor(rock_levels(tone, edge, dx, dy, crack=0.10, spread=0.7, slope=0.9)), 2), [NIGHT[0], NIGHT[0], NIGHT[1], NIGHT[1], NIGHT[1], NIGHT[1]])
    n = tile_noise(4, 5306, var)
    # 이끼는 돌 틈에만 낀다. 돌 위에 덩어리로 앉히면 넓은 벽 위에서 얼룩무늬가 된다
    lay(cv, n * 0, [LEAF[0]], (n > (0.44, 0.52)[var]) & (edge < 0.13))
    for i, (x, y) in enumerate(spots(5310 + var, 4, 1, T - 5, 8)):
        cv.grid(x, y, [["l.l", ".l."], [".ll.", "l..l"]][i % 2], {"l": LEAF[0]})
    return cv


# 벽돌 줄의 시작 높이. 24에서 줄이 갈려 위 칸과 아래 칸이 아무 번호로나 이어진다
COURSE = (3, 13, 24, 35, 47)


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸을 한 번에 그려 나눈다. 배가 부른 다듬은 돌을 엇갈려 쌓았다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    r = rng(5320, var)
    lev, up = np.zeros((h, T)), np.full((h, T), 9.0)
    for c in range(4):
        y0, y1 = COURSE[c], COURSE[c + 1]
        # 칸 끝을 넘는 돌은 이음매의 자리와 밝기가 모든 번호에서 같다
        cuts = [5, 18] if c % 2 == 0 else [1, 12 + int(r.integers(-2, 3))]
        joints = [cuts[-1] - T, *cuts, cuts[0] + T]
        for k, (a, b) in enumerate(zip(joints, joints[1:])):
            shared = k in (0, len(joints) - 2)
            if c % 2 and k in (1, 2):
                shared = False
            tone = 0.0 if shared else r.uniform(-0.55, 0.45)
            m = (x > a) & (x <= b) & (y >= y0) & (y < y1)
            nx, ny = (x - (a + b + 1) / 2) / ((b - a) / 2), (y - (y0 + y1) / 2) / ((y1 - y0) / 2)
            # 모서리를 둥글린 돌의 배
            sq = (np.abs(nx) ** 4 + np.abs(ny) ** 4) ** 0.25
            v = 3.15 + tone - nx * 0.55 - ny * 1.05 - np.clip(sq - 0.80, 0, 1) * np.where(ny + nx * 0.5 > 0, 5.0, 1.0)
            v = np.where((sq > 1.02) | (x == b) | (y == y0), 0, v)
            lev, up = np.where(m, v, lev), np.where(m, y - y0, up)
    w = np.clip(np.minimum(x, T - 1 - x) / 4, 0, 1)
    n = fbm(x, y, 3.0, 2.4, 5330 + var, 2)
    dark = np.interp(y, [0, 8, 24, 36, 47], [0.45, 0.2, -0.05, -0.35, -0.8])
    lev = np.where(lev > 0.5, np.clip(lev + dark + (n - 0.5) * 1.5 * w, 1, 4.9), 0)
    lev = clean(np.floor(lev))
    lay(cv, lev, BRICK)
    # 물이 차올랐던 자리까지는 푸른 물때가 배었다
    tide = np.round(np.interp(np.arange(T), [0, 6, 12, 18, 24], [33, *r.integers(31, 36, 3), 33])).astype(int)
    lay(cv, lev, WETBRICK, y >= tide[None, :])
    for i in range(T):
        if lev[tide[i], i] > 0 and (i * 5 + var) % 7 < 5:
            cv.px(i, int(tide[i]), TEAL[1] if i % 3 else TEAL[2])
    # 돌마다 윗면에 앉은 이끼
    e = fbm(x, y * 0.4, 3.4, 5, 5340 + var, 2)
    on = (lev > 0) & (up < 1.5 + (e - 0.50) * 11 * w) & (e > 0.50) & (y < 44)
    lay(cv, clean(np.clip(np.floor(3.4 - up * 0.7 + (n - 0.5) * 2 - (y > 30)), 1, 4)), MOSS, clean(on + 0.0) > 0)
    # 윗입술: 양 끝 높이를 고정해 이웃 칸과 이어진다
    lip = [4] + [int(v) for v in r.integers(3, 7, 7)] + [4]
    top = np.round(np.interp(np.arange(T), np.linspace(0, T, 9), lip)).astype(int)
    for i in range(T):
        jag = int(top[i]) + (2 if (i * 7 + var * 3) % 5 == 0 else (i * 3 + var) % 2)
        cv.rect(i, 0, 1, jag, LEAF[2]).px(i, 0, LEAF[1]).px(i, 1, LEAF[3] if i % 3 else LEAF[4]).px(i, 2, LEAF[3])
        cv.px(i, jag - 1, LEAF[1]).px(i, jag, NIGHT[0])
    if var == 1:
        ferns = Cv(T, h)
        for reach, rise, c in ((-7, 4, 0), (7, 3, 0), (-4, 6, 1), (4, 6, 1)):
            frond(ferns, 12, 23, reach, rise, ((LEAF[1], LEAF[1], LEAF[2]), (LEAF[1], LEAF[2], LEAF[3]))[c], 2.4)
        lay(cv, x * 0, [LEAF[0]], alpha(ferns.copy().outline()) & ~alpha(ferns) & (y < 24))
        cv.paste(ferns, 0, 0)
    if var == 2:
        # 돌 틈의 구멍에서 새는 물줄기가 돌 받침에 떨어진다. 아래 칸이 무엇이든 되도록 위 칸 안에서 끝난다
        # 이웃한 칸에 되풀이되기 쉬워, 흰빛을 아끼고 젖은 돌의 그늘로 물길을 보인다
        for j, (a, b) in enumerate(((9, 13), (9, 14), (9, 14), (8, 14), (8, 15), (8, 15), (8, 15), (7, 15), (7, 16), (7, 16), (7, 16))):
            cv.rect(a, 10 + j, b - a, 1, NIGHT[2 if j % 3 else 1])
        cv.rect(8, 7, 6, 3, NIGHT[0]).rect(9, 6, 4, 1, NIGHT[0]).rect(8, 10, 6, 1, STEEL[2]).px(13, 10, STEEL[1])
        cv.rect(10, 9, 2, 11, BLUE[2]).rect(10, 9, 1, 11, NIGHT[4]).dots([(10, 11), (10, 15), (10, 16)], BLUE[4]).dots([(11, 13), (11, 18)], BLUE[3])
        cv.rect(5, 20, 12, 3, STEEL[0]).rect(5, 20, 12, 1, STEEL[2]).rect(5, 23, 12, 1, NIGHT[0]).rect(8, 20, 6, 1, NIGHT[4]).rect(10, 20, 2, 1, STEEL[4])
        cv.dots([(8, 18), (13, 18)], NIGHT[4]).dots([(5, 21), (6, 21), (15, 22), (16, 21), (6, 22)], LEAF[3])
    # 발치
    foot = [44] + [int(v) for v in r.integers(43, 46, 5)] + [44]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        for j in range(int(bot[i]), h):
            cv.px(i, j, NIGHT[0] if j == bot[i] else LEAF[1] if j < bot[i] + 3 else LEAF[2])
    for k, px in enumerate(((3, 15), (8, 19), (5, 14))[var]):
        pebble(cv, px, 43, [NIGHT[0], STEEL[0], STEEL[1], STEEL[2]], big=k == 0)
    parts = []
    for y0 in (0, T):
        one = Cv(T, T)
        one.paste(cv.im.crop((0, y0, T, y0 + T)), 0, 0)
        parts.append(one)
    return parts[0], parts[1]


def tiles() -> dict[str, Cv]:
    p = "oldwell_"
    out = {f"{p}top{i}": wall_top(i) for i in range(2)}
    for i in range(3):
        out[f"{p}face{i}"], out[f"{p}base{i}"] = wall_column(i)
    out |= {f"{p}floor{i}": floor(i) for i in range(6)} | {f"{p}extra{i}": extra(i) for i in range(2)}
    out |= {f"{p}water{i}": water(i) for i in range(3)} | {f"{p}ford{i}": ford(i) for i in range(3)}
    return out | shores()


# ---------------------------------------------------------------- 소품

def bucket(line: bool = True) -> Cv:
    """줄이 끊겨 떨어진 두레박. 옆으로 쓰러져 물이 쏟아졌다"""
    cv = Cv(30, 28)
    # 쏟아진 물
    cv.oval(1, 21, 15, 6, BLUE[1]).oval(2, 21, 12, 4, BLUE[2]).rect(4, 22, 5, 1, BLUE[4]).rect(3, 24, 3, 1, BLUE[3])
    one = Cv(30, 28)
    pail(one, 9, 15.5, -0.20, 8.6, 6.4, 14.5, WOOD, squash=0.50, staves=6)
    over(cv, one)
    # 위로 젖혀진 손잡이와 끊긴 줄
    one = Cv(30, 28)
    cord(one, [(8, 7), (12, 3), (18, 2.4), (23, 5), (26, 9), (27, 14)], 1.3, 3.2)
    one.dots([(26, 16), (28, 16), (27, 17)], PAPER[2])
    over(cv, one)
    cv.rect(6, 6, 4, 3, STEEL[1]).rect(6, 6, 3, 1, STEEL[3])
    cv.dots([(17, 10), (18, 10), (19, 9), (20, 9), (18, 11)], LEAF[3]).dots([(17, 11), (19, 10), (20, 10), (21, 9)], LEAF[2])
    return ink(cv) if line else cv


def rope(line: bool = True) -> Cv:
    """위에서 늘어진 두레박줄. 끝의 쇠고리가 바닥에 사린 줄 위에 드리웠다"""
    cv = Cv(18, 56)
    # 위쪽은 어둠 속에서 내려온다
    cord(cv, [(9, 0), (8.4, 12), (9.4, 26), (9, 41)], 1.9, 4.6)
    x, y = mesh(18, 56)
    lay(cv, x * 0, [DIRT[1]], alpha(cv) & (y < 5) & ((x + y) % 2 == 0))
    # 가운데 매듭과 늘어진 이끼
    one = Cv(18, 56)
    dome(one, 9, 20, 4.2, 3.4, CORD, 0.1)
    one.line([(6, 18), (12, 22)], CORD[0]).line([(8, 17), (13, 20)], CORD[0])
    over(cv, one)
    for i, ln in ((6, 5), (7, 8), (8, 4), (11, 6)):
        cv.rect(i, 23, 1, ln, LEAF[3 if i % 2 else 2]).px(i, 23 + ln - 1, LEAF[4 if i % 2 else 1])
    # 바닥에 사린 줄
    for cy, rx in ((51.5, 7), (48.5, 6)):
        one = Cv(18, 56)
        xs = [(9 + math.cos(a) * rx, cy + math.sin(a) * 2.3) for a in np.linspace(0, 2 * math.pi, 9)]
        cord(one, xs, 1.5, 3.6)
        over(cv, one, DIRT[0])
    # 쇠고리
    one = Cv(18, 56)
    one.rect(7, 38, 5, 3, STEEL[2]).rect(7, 38, 3, 1, STEEL[4]).rect(11, 39, 1, 2, STEEL[1])
    one.line([(9, 41), (9, 43), (12, 44), (12, 47), (9, 48), (6, 47), (6, 45)], STEEL[3], 2).line([(12, 45), (12, 47), (10, 48)], STEEL[1])
    over(cv, one)
    return ink(cv) if line else cv


def lantern(k: int, line: bool = True) -> Cv:
    """이끼 낀 석등. 세 장은 불꽃과 창의 밝기가 다르다"""
    cv = Cv(28, 40)
    st = CARVED
    # 받침 두 단
    cv.rect(4, 35, 20, 4, st[2]).rect(4, 35, 20, 1, st[4]).rect(18, 36, 6, 3, st[1]).rect(4, 38, 20, 1, st[0])
    cv.rect(7, 31, 14, 4, st[2]).rect(7, 31, 14, 1, st[4]).rect(16, 32, 5, 3, st[1]).dots([(9, 33), (12, 33), (15, 33)], st[4]).dots([(10, 34), (13, 34)], st[1])
    # 기둥
    cv.rect(10, 24, 8, 7, st[2]).rect(10, 24, 2, 7, st[3]).rect(15, 24, 3, 7, st[1]).rect(9, 27, 10, 2, st[3]).rect(15, 27, 4, 2, st[2])
    # 불집
    cv.rect(6, 21, 16, 3, st[2]).rect(6, 21, 16, 1, st[4]).rect(17, 22, 5, 2, st[1])
    cv.rect(7, 12, 14, 9, st[2]).rect(7, 12, 2, 9, st[3]).rect(18, 12, 3, 9, st[1])
    glow = ((FIRE[2], FIRE[3], FIRE[4]), (FIRE[1], FIRE[2], FIRE[3]), (FIRE[2], FIRE[3], FIRE[3]))[k]
    cv.rect(10, 13, 8, 8, INK).rect(11, 13, 6, 8, glow[0]).rect(11, 15, 6, 6, glow[1])
    tip = (0, 1, -1)[k]
    cv.rect(12, 17, 4, 4, glow[2]).rect(13, 16 - (k == 0), 2, 2, glow[2]).px(13 + max(tip, 0), 14 + (k == 1), glow[2]).rect(13, 18, 2, 2, WHITE if k != 1 else FIRE[4])
    # 불빛이 닿은 돌 모서리
    if k != 1:
        cv.rect(9, 14, 1, 6, FIRE[2]).rect(10, 21, 8, 1, FIRE[3] if k == 0 else FIRE[2])
    # 지붕돌: 귀가 들린 갓과 보주
    one = Cv(28, 40)
    one.poly([(9, 6), (18, 6), (22, 9), (25, 9), (26, 12), (1, 12), (2, 9), (5, 9)], st[3])
    one.poly([(18, 6), (22, 9), (25, 9), (26, 12), (17, 12), (16, 6)], st[2]).line([(9, 6), (17, 6)], st[5]).line([(5, 9), (8, 7)], st[4]).rect(1, 11, 26, 1, st[1])
    one.rect(3, 12, 22, 1, st[0])
    over(cv, one)
    one = Cv(28, 40)
    dome(one, 13.5, 3.6, 3.2, 2.8, st[1:], 0.1)
    over(cv, one)
    # 지붕과 받침의 이끼
    cv.grid(3, 6, ["......ll..........", "...llmmml...l.....", ".llmmm.mmm.lmm....", "lmm.d...d...d..l..", "md..............m."], {"l": LEAF[4], "m": LEAF[3], "d": LEAF[2]})
    cv.dots([(4, 35), (5, 35), (6, 35), (7, 35), (5, 36), (22, 35), (23, 35), (7, 31), (8, 31), (9, 31)], LEAF[3]).dots([(4, 36), (6, 36), (5, 37), (23, 36), (8, 32)], LEAF[2])
    cv.dots([(4, 13), (4, 14), (24, 13), (24, 14), (24, 15)], LEAF[2])
    return ink(cv) if line else cv


def mossrock(line: bool = True) -> Cv:
    cv = Cv(36, 26)
    ramp = [NIGHT[1], STEEL[0], STEEL[1], STEEL[2], IVORY[1], STEEL[3]]
    stone(cv, 15, 16, 13.5, 13, 5503, ramp, facet=8, bias=0.35, flat=0.68)
    lichen(cv, alpha(cv), 5505, 4.6)
    one = Cv(36, 26)
    stone(one, 27, 19.5, 7.6, 6.6, 5508, ramp, facet=6, bias=0.25, flat=0.75)
    lichen(one, alpha(one), 5510, 3)
    over(cv, one)
    ferns = Cv(36, 26)
    for reach, rise, c in ((-4, 4, 0), (-2, 7, 1), (5, 5, 1)):
        frond(ferns, 6, 24, reach, rise, ((LEAF[2], LEAF[2], LEAF[3]), (LEAF[3], LEAF[3], LEAF[4]))[c], 2.4)
    over(cv, ferns, LEAF[0])
    # 물방울
    cv.px(19, 13, WHITE).px(19, 14, BLUE[4]).px(23, 15, STEEL[4])
    return ink(cv) if line else cv


def wish(line: bool = True) -> Cv:
    """소원 동전이 수북한 돌 접시"""
    cv = Cv(28, 24)
    st = CARVED
    cv.poly([(8, 17), (19, 17), (22, 22), (5, 22)], st[2]).rect(5, 21, 18, 1, st[1]).poly([(16, 17), (19, 17), (22, 22), (17, 22)], st[1]).line([(8, 17), (6, 21)], st[3])
    # 접시
    x, y = mesh(28, 24)
    bowl = (np.hypot((x - 13.5) / 12.6, (y - 11) / 8.2) <= 1) & (y >= 11)
    lay(cv, clean(np.clip(np.floor(3.3 - (x - 8) / 10 - (y - 11) / 5), 1, 4)), st, bowl)
    cv.oval(1, 7, 26, 8, st[4]).oval(2, 7, 23, 6, st[5]).oval(3, 8, 22, 6, st[1])
    # 접시 배에 새긴 동그라미 무늬
    for px in (5, 11, 17):
        cv.rect(px, 15, 3, 1, st[1]).px(px + 3, 14, st[1]).px(px - 1, 14, st[1])
    # 수북한 엽전. 아래에서 위로 쌓는다
    heap = [(4, 8, 1), (19, 8, 1), (8, 9, 0), (14, 9, 0), (17, 7, 0), (5, 6, 0), (11, 7, 0), (15, 5, 0), (8, 4, 0), (12, 2, 0)]
    for px, py, k in heap:
        one = Cv(28, 24)
        coin(one, px, py, k)
        over(cv, one, BRASS[0])
    cv.px(13, 3, WHITE).px(6, 7, WHITE).px(18, 8, WHITE)
    one = Cv(28, 24)
    coin(one, 1, 18, 1)
    over(cv, one)
    cv.dots([(22, 12), (23, 12), (24, 11), (23, 13), (2, 11), (3, 12), (19, 18), (20, 19), (20, 20)], LEAF[3]).dots([(22, 13), (24, 12), (2, 12), (19, 19), (21, 20)], LEAF[2])
    return ink(cv) if line else cv


def drip(k: int) -> Cv:
    """물방울이 떨어지고, 튀고, 달빛 어린 동그라미가 번진다. 물 위에 겹치므로 외곽선을 두르지 않는다"""
    cv = Cv(16, 16)
    x, y = mesh(16, 16)

    def ring(rx: float, ry: float, c: str, cut: int) -> None:
        d = np.hypot((x - 7.5) / rx, (y - 11) / ry)
        m = (d <= 1) & (np.hypot((x - 7.5) / max(rx - 1, 0.1), (y - 11) / max(ry - 1, 0.1)) > 1)
        lay(cv, x * 0, [c], m & ((x * 3 + y * 5) % 7 >= cut))
    if k == 0:
        ring(3.6, 2.4, BLUE[4], 0)
        cv.grid(6, 0, [".w.", ".a.", "waa", "aab", ".b."], {"w": WHITE, "a": STEEL[4], "b": BLUE[4]})
    elif k == 1:
        ring(5.6, 3.4, BLUE[4], 0)
        cv.rect(7, 6, 2, 5, BLUE[4]).px(7, 5, WHITE).px(7, 7, WHITE).rect(6, 11, 4, 1, BLUE[3])
        cv.dots([(3, 6), (12, 5), (5, 3), (10, 2)], WHITE).dots([(3, 7), (12, 6), (5, 4), (10, 3)], BLUE[4])
    else:
        ring(7.6, 4.6, BLUE[3], 2)
        ring(4.4, 2.7, BLUE[4], 0)
        cv.rect(7, 11, 2, 1, GLOW).dots([(1, 5), (13, 4)], BLUE[4])
    return cv


def cloud(cv: Cv, cx: float, cy: float, s: float) -> None:
    """붓으로 그린 뭉게구름"""
    for ox, oy, r in ((-1.1, 0.25, 0.62), (0.0, -0.10, 0.90), (1.0, 0.20, 0.66)):
        cv.oval(round(cx + (ox - r) * s), round(cy + (oy - r * 0.62) * s), max(2, round(r * 2 * s)), max(2, round(r * 1.24 * s)), IVORY[3])
    cv.rect(round(cx - 1.6 * s), round(cy + 0.40 * s), round(3.2 * s), max(1, round(0.24 * s)), IVORY[2])


def sky_picture(size: int) -> Cv:
    """임금이 그려 붙인 동그란 하늘. 우물 테두리 안에 파란 하늘과 해, 구름이 있다"""
    cv = Cv(size, size)
    x, y = mesh(size, size)
    c = (size - 1) / 2
    a = np.arctan2(y - c, x - c)
    d = np.hypot(x - c, y - c)
    big = size > 60
    # 가장자리를 손으로 찢은 종이
    paper = d <= c - 0.5 - 0.9 * np.sin(a * 9 + 1) * (c / 40) - 0.6 * np.sin(a * 17) * (c / 40)
    lay(cv, np.where(x + y < size, 1, 0), [PAPER[1], PAPER[3]], paper)
    # 종이에 그려 넣은 우물 돌테. 돌마다 먹선으로 나눴다
    r1, r2 = c * 0.93, c * 0.76
    n = 18 if big else 11
    seam = ((a / (2 * math.pi) * n) % 1) * 2 * math.pi / n * d < (1.2 if big else 0.9)
    lay(cv, np.where(seam, 0, 2 - (x + y > size * 1.1) + ((np.floor(a / (2 * math.pi) * n) % 3) == 0) * 1), [STEEL[0], STEEL[1], STEEL[2], STEEL[3]], d <= r1)
    # 하늘은 붓자국이 가로로 남았다
    g = fbm(x, y * 1.0, size / 5, 2.0, 5601, 2)
    lay(cv, clean((g + (y - c) / size * 0.7 > 0.50) + 0.0), [BLUE[3], BLUE[4]], d <= r2)
    lay(cv, x * 0, [BLUE[1]], (d <= r2) & (d > r2 - 1.2))
    s = size / 90
    sun = np.hypot(x - c * 1.36, y - c * 0.62)
    ray = np.arctan2(y - c * 0.62, x - c * 1.36)
    if big:
        lay(cv, x * 0, [FIRE[3]], (sun < 15 * s) & (sun > 11 * s) & (np.sin(ray * 8) > 0.35) & (d < r2 - 1))
    lay(cv, x * 0, [RED[2]], sun < 9.4 * s)
    lay(cv, x * 0, [RED[3]], np.hypot(x - c * 1.36 + 1.6 * s, y - c * 0.62 + 1.6 * s) < 6 * s)
    inside = d <= r2 - 1.5
    puff = Cv(size, size)
    for cx, cy, k in ((0.58, 0.62, 9), (0.72, 1.36, 10), (1.44, 1.16, 7.5)):
        cloud(puff, c * cx, c * cy, k * s)
    lay(cv, x * 0, [BLUE[2]], alpha(puff.copy().outline()) & ~alpha(puff) & inside & big)
    cv.paste(Image.fromarray(np.where(inside[:, :, None], np.array(puff.im), 0).astype(np.uint8), "RGBA"), 0, 0)
    return cv


SEAT_W, SEAT_H = 108, 118


def seat(line: bool = True) -> Cv:
    """우물 안 개구리의 자리: 엎어 놓은 커다란 두레박과 벽에 붙인 동그란 하늘 그림.

    왕이 앞에 서므로 그림은 머리 위로, 두레박은 양옆으로 나오게 규격보다 크게 그린다
    """
    cv = Cv(SEAT_W, SEAT_H)
    new = lambda: Cv(SEAT_W, SEAT_H)
    pic = sky_picture(88)
    one = new()
    one.paste(pic, 10, 1)
    over(cv, one)
    # 그림을 박은 말뚝 넷
    for px, py in ((22, 13), (83, 13), (14, 52), (91, 52)):
        one = new()
        one.rect(px, py, 4, 4, BRASS[1]).rect(px, py, 3, 3, BRASS[2]).px(px, py, BRASS[3])
        over(cv, one)
    # 등받이처럼 선 두 기둥과 거기 감은 두레박줄
    for px, lean in ((13, 1), (91, -1)):
        one = new()
        one.rect(px - 3, 58, 8, 54, WOOD[2]).rect(px - 3, 58, 2, 54, WOOD[4]).rect(px + 2, 58, 3, 54, WOOD[1])
        over(cv, one)
        one = new()
        pail(one, px + 0.5, 58, math.pi / 2, 7.5, 6, 8, WOOD, squash=0.35, lid=True, staves=6, hoops=(0.5,))
        over(cv, one)
        for ky in (76, 80, 84):
            one = new()
            cord(one, [(px - 4, ky + 1), (px + 1, ky + 2), (px + 6, ky)], 1.7, 3.6)
            over(cv, one)
    # 엎은 두레박
    one = new()
    pail(one, 52.5, 78, math.pi / 2, 35, 45, 26, WOOD, squash=0.21, lid=True, staves=15, hoops=(0.20, 0.72))
    over(cv, one)
    # 이끼 방석
    one = new()
    x, y = mesh(SEAT_W, SEAT_H)
    dome(one, 52.5, 77, 25, 6.5, [LEAF[1], LEAF[2], LEAF[3], LEAF[3], LEAF[4]], 0.10, 5620, 0.7)
    over(cv, one, LEAF[0])
    for px, ln in ((29, 7), (30, 4), (74, 6), (76, 9), (77, 5), (33, 5), (71, 4)):
        cv.rect(px, 81, 1, ln, LEAF[3]).px(px, 81 + ln - 1, LEAF[2])
    # 왕에게 가리지 않게 양 끝에 매단 엽전 꿰미
    for px, py in ((14, 91), (85, 91)):
        one = new()
        one.rect(px + 3, py - 3, 1, 18, RED[1])
        for j in range(3):
            one.grid(px, py + j * 5, [".wyyo.", "wykkyo", "wykkyo", ".yooo."], {"w": BRASS[3], "y": BRASS[2], "o": BRASS[1], "k": HAIR[0]})
        one.rect(px + 2, py + 14, 3, 5, RED[2]).rect(px + 4, py + 14, 1, 5, RED[0])
        over(cv, one)
    # 자리 앞에 깔린 디딤돌과 이끼
    for k, (px, w) in enumerate(((3, 20), (23, 22), (45, 20), (65, 21), (86, 18))):
        one = new()
        one.rect(px, 111, w, 6, CARVED[2]).rect(px, 111, w, 2, CARVED[3]).rect(px, 111, w // 2, 1, CARVED[4]).rect(px, 116, w, 1, CARVED[1])
        over(cv, one, NIGHT[0])
        cv.dots([(px + 2 + j, 111 + (j + k) % 2) for j in range(4 + k % 3)], LEAF[3]).dots([(px + 3, 113), (px + 5, 113)], LEAF[2])
    return ink(cv) if line else cv


def props() -> dict[str, Cv]:
    out = {"bucket": bucket(), "rope": rope(), "moss": mossrock(), "wish": wish(), "seat": seat()}
    out |= {f"lantern{i}": lantern(i) for i in range(3)} | {f"drip{i}": drip(i) for i in range(3)}
    return {f"oldwell_{n}": c for n, c in out.items()}


# ---------------------------------------------------------------- 전투 배경

MX, MY = 240, 37
MOUTH = (50.0, 27.0)
# 깊이 1마다 벽의 둘레가 가로, 세로로 몇 배가 되는가와 그 사이에 쌓은 돌의 줄 수
GROW = (3.9, 2.9)
COURSES = 8
FAR = [NIGHT[0], NIGHT[1], NIGHT[2], STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]]


def shaft() -> tuple[np.ndarray, np.ndarray]:
    """우물 입구를 가운데 둔 원통 안벽의 좌표. 입구에서 0, 가까워질수록 커지는 깊이와 둘레의 각도"""
    x, y = mesh(BW, BH)
    dx, dy = x - MX, y - MY
    lo, hi = np.zeros(x.shape), np.full(x.shape, 3.0)
    for _ in range(30):
        mid = (lo + hi) / 2
        inside = (dx / (MOUTH[0] * GROW[0] ** mid)) ** 2 + (dy / (MOUTH[1] * GROW[1] ** mid)) ** 2 <= 1
        lo, hi = np.where(inside, lo, mid), np.where(inside, mid, hi)
    depth = np.where(hi < 1e-6, 0, hi)
    return depth, np.arctan2(dy / (MOUTH[1] * GROW[1] ** depth), dx / (MOUTH[0] * GROW[0] ** depth))


def moonbeam() -> np.ndarray:
    """입구에서 물낯까지 벌어지며 내려오는 달빛 세 줄기. 가장자리가 또렷해야 빛줄기로 보인다"""
    x, y = mesh(BW, BH)
    t = np.clip((y - 50) / 50, 0, 1.2)
    out = np.zeros(x.shape, bool)
    for x0, w0, x1, w1 in ((208, 6, 178, 12), (234, 11, 226, 24), (263, 6, 277, 13)):
        out |= np.abs(x - x0 - (x1 - x0) * t) < w0 + (w1 - w0) * t
    return out & (y > MY)


def well_wall(cv: Cv, depth: np.ndarray, ang: np.ndarray) -> None:
    """둥글게 쌓아 올린 돌. 줄은 입구를 에워싸며 좁아지고, 빛은 입구와 달빛 기둥 언저리에서 온다"""
    x, y = mesh(BW, BH)
    v = depth * COURSES
    row = np.floor(v)
    n = 28
    k = ang / (2 * math.pi) * n + (row % 2) * 0.5
    col = np.floor(k)
    tone = rng(5710).random((60, n))[row.astype(int) % 60, col.astype(int) % n] - 0.5
    # 빛은 돌의 가운데에서 재어 한 돌이 한 빛깔이다. 픽셀마다 재면 돌이 아니라 번진 얼룩이 된다
    at, turn = (row + 0.5) / COURSES, (col + 0.5 - (row % 2) * 0.5) / n * 2 * math.pi
    cx, cy = MX + np.cos(turn) * MOUTH[0] * GROW[0] ** at, MY + np.sin(turn) * MOUTH[1] * GROW[1] ** at
    lamp = np.zeros(x.shape)
    for lx, ly, rad, amp in LIGHTS:
        lamp = np.maximum(lamp, amp * np.clip(1 - np.hypot(x - lx, (y - ly) * 1.1) / rad, 0, 1))
    lev = 2.35 + 2.7 * np.exp(-at * 2.6) + 0.6 * np.exp(-(((cx - MX) / 150) ** 2)) + tone * 1.7 + (fbm(x, y, 7, 3, 5711, 2) - 0.5) * 1.3
    lev = lev - np.clip((np.abs(cx - 240) - 170) / 80, 0, 1) * 0.9 - np.clip((20 - cy) / 16, 0, 1.4) * 1.2 * (at > 0.15) + lamp
    # 입구 쪽 모서리는 달빛을 받고 먼 쪽 모서리는 그늘진다
    size = np.maximum(np.hypot(np.gradient(v, axis=0), np.gradient(v, axis=1)), 1e-6)
    near, off = (v - row) / size, (1 - v + row) / size
    lev = lev + (near < 1.3) * 0.9 - (off < 2.6) * 0.8
    tag = row * 1000 + col % n
    seam = np.zeros(x.shape, bool)
    seam[:-1] |= tag[:-1] != tag[1:]
    seam[:, :-1] |= tag[:, :-1] != tag[:, 1:]
    beam = moonbeam()
    lev = np.where(seam, np.minimum(lev - 2, 1.4), clean(np.clip(np.floor(lev), 1, 6))) + beam * np.where(seam, 1.0, 1.7)
    lay(cv, np.clip(np.floor(lev), 0, 7), FAR, depth > 0)
    # 돌 윗모서리에 앉아 흘러내린 이끼. 아래로 갈수록 두껍다
    m = fbm(x, y, 15, 9, 5712, 3) + np.clip((y - 50) / 90, 0, 0.5) * 0.35
    drip = fbm(x, x * 0, 2.2, 9, 5713, 2)
    # 빛줄기 안에서는 이끼를 줄인다. 이끼가 덮으면 빛이 끊겨 보인다
    wet = (depth > 0.3) & ~seam & (near < (m - 0.50 - beam * 0.06 - 0.10 * np.exp(-(((x - MX) / 60) ** 4))) * 26 * (0.5 + drip))
    lay(cv, clean(np.clip(np.floor(lev - 1.6), 0, 4)), [LEAF[0], LEAF[0], LEAF[1], LEAF[2], LEAF[3]], clean(wet + 0.0, 2) > 0)


def night_sky(cv: Cv, depth: np.ndarray) -> None:
    """입구로 보이는 동그란 밤하늘과 보름달"""
    x, y = mesh(BW, BH)
    hole = depth <= 0
    mx, my, mr = MX + 6, MY - 1, 15.5
    d = np.hypot(x - mx, y - my)
    n = fbm(x, y, 22, 5, 5720, 3) - 0.5
    lay(cv, clean(np.clip(np.floor(np.interp(d, [14, 20, 27, 38, 52], [3.7, 2.9, 2.0, 1.0, 0.2]) + n * 1.8), 0, 3), 2), [BLUE[1], BLUE[2], BLUE[3], BLUE[4]], hole)
    lay(cv, x * 0, [IVORY[3]], hole & (d < mr))
    lay(cv, x * 0, [GLOW], hole & (np.hypot(x - mx - 2.5, y - my - 2.5) > mr - 2) & (d < mr))
    lay(cv, x * 0, [WHITE], hole & (d < mr - 1.5) & (np.hypot(x - mx - 4, y - my - 4) > mr - 0.5))
    for px, py, w, h in ((3, -6, 5, 3), (-6, 3, 4, 3), (4, 4, 6, 4), (-2, 8, 3, 2), (8, -2, 3, 2)):
        cv.oval(mx + px, my + py, w, h, PAPER[3]).rect(mx + px + 1, my + py + h - 1, max(1, w - 2), 1, IVORY[2])
    for px, py in ((-34, -6), (-26, 9), (-17, -17), (37, 6), (29, -13), (-38, 4), (-20, 17), (33, 14), (-10, -21)):
        cv.px(MX + px, MY + py, WHITE)
    cv.dots([(MX - 27, MY - 10), (MX - 25, MY - 10), (MX - 26, MY - 11), (MX - 26, MY - 9)], BLUE[4]).px(MX - 26, MY - 10, WHITE)
    # 입구의 갓돌. 안쪽 모서리에 달빛이 걸린다
    ring = (depth > 0) & (depth < 1 / COURSES)
    a = np.arctan2((y - MY) / MOUTH[1], (x - MX) / MOUTH[0])
    seg = (a / (2 * math.pi) * 28) % 1
    lay(cv, np.where(seg < 0.10, 0, np.clip(np.floor(2.3 + 1.6 * np.sin(a)), 1, 3) - (depth > 0.55 / COURSES)), [NIGHT[1], STEEL[1], STEEL[2], STEEL[3]], ring)
    # 입구 둘레에서 늘어진 풀
    r = rng(5722)
    for t in np.linspace(0.05, math.pi - 0.05, 30):
        gx, gy = MX + math.cos(t) * MOUTH[0] * 1.02, MY + math.sin(t) * MOUTH[1] * 1.02
        ln = int(r.integers(2, 8))
        if r.random() < 0.75:
            cv.rect(round(gx), round(gy), 1, ln, LEAF[2] if r.random() < 0.6 else LEAF[3]).px(round(gx), round(gy) + ln, LEAF[1])
    for t in np.linspace(math.pi + 0.1, 2 * math.pi - 0.1, 17):
        gx, gy = MX + math.cos(t) * MOUTH[0] * 0.99, MY + math.sin(t) * MOUTH[1] * 0.97
        cv.rect(round(gx), round(gy), 1, int(r.integers(2, 6)), NIGHT[1])


WATER_Y = 97


def far_bank() -> np.ndarray:
    """먼 벽이 물에 잠기는 선. 둥근 벽이라 가운데가 가장 멀다"""
    x, _ = mesh(BW, BH)
    return WATER_Y + ((x - 240) / 240) ** 2 * 7


def near_bank() -> np.ndarray:
    x, _ = mesh(BW, BH)
    return 113 + ((x - 240) / 240) ** 2 * 19


def pool(cv: Cv, wet: np.ndarray) -> None:
    """벽과 하늘이 거꾸로 비친 물. 한가운데에 달이 부서져 떠 있다"""
    x, y = mesh(BW, BH)
    src = np.array(cv.im)[:, :, :3].astype(float) @ np.array([0.30, 0.59, 0.11])
    k = np.maximum(y - far_bank(), 0)
    sway = np.round((fbm(x, y, 13, 1.5, 5730, 2) - 0.5) * (4 + k * 0.7)).astype(int)
    lum = src[np.clip(WATER_Y - 2 - k * 3.4, 3, BH - 1).astype(int), np.clip(x.astype(int) + sway, 0, BW - 1)]
    lev = np.interp(lum, [16, 34, 56, 90, 140, 190], [0, 0.8, 1.4, 2.0, 2.8, 3.6])
    g = fbm(x, y, 17, 1.4, 5731, 2)
    lev = lev + (g > 0.62) * 0.9 - (g < 0.30) * 0.6
    lay(cv, clean(np.clip(np.floor(lev), 0, 4)), [NIGHT[0], BLUE[0], BLUE[1], BLUE[2], BLUE[3]], wet)
    # 부서진 달
    m = np.abs(x - 246 + sway * 1.2) / (9 + k * 0.9) + (fbm(x, y, 9, 1.2, 5732, 1) - 0.5) * 1.5
    lay(cv, x * 0, [BLUE[4]], wet & (m < 0.95) & (k > 1))
    lay(cv, x * 0, [IVORY[3]], wet & (m < 0.55) & (k > 1))
    line = np.abs(y - np.round(far_bank())) < 1
    lay(cv, x * 0, [BLUE[3]], line & (fbm(x, x * 0, 6, 5, 5733, 2) > 0.45))


def ground(cv: Cv, bank: np.ndarray) -> None:
    """둥글게 돌려 깐 우물 바닥. 가운데 둥근 달빛이 떨어지고 바깥은 그늘과 이끼에 묻힌다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    where = y >= bank
    w = (v - 76) * 2.7
    rad, ang = np.hypot(u, w), np.arctan2(w, u)
    calm = np.clip(1.35 - ((x - 240) / 205) ** 2 - ((y - 174) / 66) ** 2, 0, 1)
    rad = rad + (fbm(u, v, 14, 6, 5740, 2) - 0.5) * 5
    ring = np.floor(rad / 19)
    count = np.maximum(np.round(2 * math.pi * (ring + 0.5) * 19 / 27), 3)
    # 한가운데는 둥근 돌 하나
    count = np.where(ring < 1, 1, count)
    k = ((ang / (2 * math.pi) + ring * 0.137) * count) % count
    col = np.floor(k)
    fu, fr = np.where(ring < 1, 0.5, k - col), rad / 19 - ring
    pick = rng(5741).random((60, 200))
    tone = pick[ring.astype(int) % 60, col.astype(int) % 200] - 0.5
    pool_ = np.hypot((x - 240) / 172, (y - 172) / 47)
    # 달빛의 가장자리는 돌 하나하나를 따라 갈린다
    slab = np.unique((ring * 1000 + col).astype(int), return_inverse=True)[1].reshape(x.shape)
    seat = (np.bincount(slab.ravel(), (pool_ * where).ravel()) / np.maximum(np.bincount(slab.ravel(), where.ravel()), 1))[slab] + tone * 0.16
    n = fbm(u, v, 22, 5, 5742, 3) - 0.5
    lev = 3.35 + (seat < 1) * 1.15 + tone * (1.0 - calm * 0.75) + n * (1.5 - calm * 0.9) - np.clip(pool_ - 1.15, 0, 1) * 1.6
    away = np.minimum(np.minimum(fu, 1 - fu) * 27, np.minimum(fr, 1 - fr) * 19)
    seam = away < 0.95 + (y < 150) * 0.5
    lev = np.where(seam, lev - np.where(calm > 0.35, 1.0, 1.35), lev)
    lev = np.where((away < 2.3) & ~seam & (fr > 0.6) & (calm < 0.55), lev + 0.45, lev)
    lay(cv, clean(np.clip(np.floor(lev), 0, 5), 2), [NIGHT[0], NIGHT[1], NIGHT[2], STEEL[0], STEEL[1], STEEL[2]], where)
    # 푸른 기가 도는 돌을 드문드문 섞는다. 밝기가 같아 인물을 가리지 않는다
    lay(cv, x * 0, [NIGHT[3]], where & ~seam & ((ring * 5 + col * 3) % 13 == 4) & (np.floor(lev) == 4) & (y > 118))
    # 돌 윗변에 스친 달빛
    glint = where & ~seam & (seat < 0.95) & (fr > 0.5) & (away < 2.6) & (np.sin(ang) > 0.2) & (tone < -0.12) & (fu > 0.2) & (fu < 0.75)
    lay(cv, x * 0, [IVORY[0]], glint)
    # 틈을 따라 번진 이끼. 싸움터 안쪽에서는 틈에만 남긴다
    m = fbm(u, v, 20, 5, 5743, 3)
    moss = np.where(calm > 0.45, seam & (m > 0.55), (away < 7 * (m - 0.40) * 4) & (m > 0.47))
    lay(cv, clean(np.clip(np.floor(1.1 + (seat < 1) * 0.6 + (m > 0.60) * (calm < 0.45) + n), 0, 3)), [LEAF[0], LEAF[1], LEAF[2], LEAF[3]], (clean(moss + 0.0) > 0) & where)
    # 물가를 두른 갓돌
    e = y - bank
    seg = np.floor((x + 6) / 26)
    joint = (x + 6) % 26 < 1.2
    cap = (e >= 0) & (e < 6)
    bright = np.exp(-(((x - 240) / 120) ** 2))
    lay(cv, np.clip(np.floor(np.where(joint, 0, 2.2 + bright * 1.7 + (e < 1.2) * 1.4 - (e > 4.4) * 1.5 + ((seg * 7) % 3 - 1) * 0.3)), 0, 5), [NIGHT[0], NIGHT[1], NIGHT[2], STEEL[1], STEEL[2], STEEL[3]], cap)
    lay(cv, x * 0, [NIGHT[0]], (e >= 6) & (e < 7))
    # 이끼밭에 돋은 풀과 던져진 동전
    r = rng(5745)
    for _ in range(150):
        px, py = int(r.integers(0, BW)), int(r.integers(122, BH))
        if calm[py, px] > 0.42 or not moss[py, px]:
            continue
        s = (py - 60) / 45
        blade(cv, px, py, max(1, round(s * r.uniform(0.6, 1.0))), (LEAF[1], LEAF[3], LEAF[4]) if r.random() < 0.5 else (LEAF[0], LEAF[2], LEAF[3]), int(r.integers(1 << 30)))
    for px, py, kind in ((92, 150, 2), (74, 194, 1), (408, 206, 1), (398, 152, 2), (424, 216, 0), (62, 206, 0), (436, 196, 2), (128, 219, 2)):
        cv.rect(px, py + (5, 4, 3)[kind], (6, 4, 2)[kind], 1, NIGHT[1])
        coin(cv, px, py, kind)
    # 고인 물. 싸움터 밖 양옆에만 둔다
    for px, py, rx in ((38, 168, 25), (444, 176, 24), (104, 232, 26), (372, 233, 24)):
        ry = rx * (py - 60) / 640
        d = np.hypot((x - px) / rx, (y - py) / ry) + (fbm(x, y * 3, 9, 8, 5744, 2) - 0.5) * 0.7
        lay(cv, x * 0, [NIGHT[0]], (d < 1.14) & (y < py + ry * 0.4) & where)
        lay(cv, x * 0, [STEEL[1]], (d < 1.16) & (y >= py + ry * 0.4))
        lay(cv, clean((d < 0.62) + 0.0, 2), [BLUE[0], BLUE[1]], d < 1)
        lay(cv, x * 0, [BLUE[4]], (d < 0.5) & (y == py - 1) & (np.abs(x - px + 4) < rx * 0.3))


# 벽에 켜진 불. 가로, 세로, 번지는 폭, 세기
LIGHTS = ((27, 68, 34, 1.6), (141, 60, 28, 1.4), (386, 62, 30, 1.6), (424, 80, 34, 1.7), (87, 82, 30, 0.8))


def cottage(w: int, h: int) -> Cv:
    """돌턱에 엎어 놓은 두레박집. 동그란 문에 불이 켜졌다"""
    cv = Cv(w + 12, h + 12)
    c = (w + 11) / 2
    pail(cv, c, 5, math.pi / 2, w * 0.38, w * 0.48, h - 3, OLDWOOD, squash=0.24, lid=True, staves=6, hoops=(0.24, 0.80))
    r = max(2, round(w * 0.17))
    x, y = mesh(cv.w, cv.h)
    d = np.hypot(x - c, y - (h - 1))
    lay(cv, x * 0, [HAIR[0]], d <= r + 1.2)
    lay(cv, np.where(d < r * 0.6, 1, 0), [FIRE[2], FIRE[4]], d <= r)
    return cv.outline()


def ledge(cv: Cv, x0: int, y0: int, w: int) -> None:
    """벽에서 내민 돌턱"""
    cv.rect(x0, y0, w, 5, STEEL[0]).rect(x0, y0, w, 1, STEEL[2]).rect(x0, y0 + 1, w, 1, STEEL[1]).rect(x0 + 2, y0 + 5, w - 4, 2, NIGHT[0]).rect(x0, y0 + 4, w, 1, NIGHT[1])
    for i in range(x0, x0 + w):
        k = (i * 7 + x0) % 11
        if k < 6:
            cv.px(i, y0, LEAF[3]).px(i, y0 + 1, LEAF[2])
            if k < 3:
                cv.rect(i, y0 + 2, 1, 2 + k * 2, LEAF[1])


def bg() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    depth, ang = shaft()
    well_wall(cv, depth, ang)
    night_sky(cv, depth)
    # 입구에 걸친 도르래 나무와 바퀴
    cv.rect(186, 15, 108, 5, HAIR[0]).rect(187, 15, 106, 1, DIRT[1]).rect(187, 16, 106, 1, HAIR[1])
    cv.oval(273, 13, 13, 13, INK).oval(274, 14, 11, 11, DIRT[1]).oval(275, 15, 8, 8, DIRT[2]).oval(277, 17, 5, 5, HAIR[0]).px(279, 19, STEEL[3])
    # 벽의 돌턱마다 개구리 백성의 두레박집
    for lx, ly, lw, w, h in ((8, 76, 38, 22, 20), (127, 67, 28, 16, 14), (372, 70, 32, 18, 16), (404, 90, 42, 24, 21)):
        ledge(cv, lx, ly, lw)
        house = cottage(w, h)
        paste_in(cv, house, lx + lw // 2 - house.w // 2, ly - h - 3)
    # 돌턱에 나와 달을 올려다보는 백성
    for px, py, f in ((38, 72, False), (397, 66, True), (408, 86, True)):
        one = Cv(9, 6).grid(1, 0, [".gg.gg.", "gwkgwkg", "lgggggm", ".mlllm.", "gg...gg"], {"g": LEAF[3], "w": BRASS[3], "k": INK, "l": LEAF[4], "m": LEAF[2]}).outline(NIGHT[0])
        paste_in(cv, one.flip() if f else one, px, py - 1)
    # 임금이 붙인 하늘 그림과 엎은 두레박 자리
    pic = sky_picture(37)
    lay(pic, np.zeros((37, 37)), [NIGHT[0]], alpha(pic.copy().outline(NIGHT[0])) & ~alpha(pic))
    one = Cv(39, 39)
    one.paste(pic, 1, 1).outline()
    paste_in(cv, one, 68, 42)
    bank, far = near_bank(), far_bank()
    wet = (y >= far) & (y < bank)
    pool(cv, wet)
    ground(cv, bank)
    # 물 가운데 돌섬 위의 자리
    isle = Cv(70, 40)
    isle.rect(6, 27, 58, 7, STEEL[0]).rect(6, 27, 58, 1, STEEL[3]).rect(6, 28, 58, 2, STEEL[1]).rect(6, 33, 58, 1, NIGHT[1])
    for i in range(12, 64, 11):
        isle.rect(i, 28, 1, 5, NIGHT[1])
    pail(isle, 34, 10, math.pi / 2, 14, 18, 15, WOOD, squash=0.22, lid=True, staves=9, hoops=(0.24, 0.76))
    isle.oval(24, 7, 21, 5, LEAF[2]).oval(25, 7, 17, 3, LEAF[3])
    isle.dots([(8, 27), (9, 27), (10, 27), (11, 28), (50, 27), (51, 27), (52, 27), (52, 28), (58, 27)], LEAF[3])
    paste_in(cv, isle.outline(NIGHT[0]), 53, 74)
    cv.rect(61, 109, 56, 1, BLUE[4]).rect(67, 111, 40, 1, BLUE[2])
    # 입구에서 늘어진 줄과 두레박
    line = Cv(BW, BH)
    cord(line, [(285, 19), (284, 34), (282, 50), (279, 64)], 1.1, 3.4)
    cv.paste(line, 0, 0)
    pot = Cv(44, 46)
    cord(pot, [(8, 18), (12, 8), (21.5, 3), (31, 8), (35, 18)], 1.0, 3.0)
    pail(pot, 21.5, 18, math.pi / 2, 14.5, 11, 18, WOOD, squash=0.26, staves=7, hoops=(0.26, 0.78))
    paste_in(cv, pot.outline(), 258, 58)
    # 두레박에서 떨어지는 물방울
    cv.dots([(279, 100), (279, 101)], WHITE).rect(274, 106, 11, 1, BLUE[4]).rect(277, 107, 5, 1, WHITE)
    # 달빛 속에 떠다니는 티끌
    r = rng(5760)
    for _ in range(26):
        px, py = int(r.integers(196, 286)), int(r.integers(68, 96))
        cv.px(px, py, GLOW if r.random() < 0.5 else STEEL[4])
    # 물가의 등과 가까운 물건
    front(cv)
    lay(cv, x * 0, [NIGHT[0]], y < 3)
    return cv


def front(cv: Cv) -> None:
    """양옆과 앞 모서리에 걸친 가까운 물건"""
    for one, px, py, f in ((lantern(0), 28, 146, False), (mossrock(), -8, 150, False), (lantern(2), 424, 148, True), (mossrock(), 446, 152, True),
                           (wish(), 446, 204, False), (bucket(), 8, 212, True)):
        cv.oval(px - one.w // 2 + 2 + one.w // 2, py - 4, one.w - 2, 6, NIGHT[0])
        paste_in(cv, one.flip() if f else one, px, py - one.h)
    for bx, by, way in ((-2, 244, 1), (482, 244, -1)):
        for reach, rise, cols in ((44, 26, (LEAF[0], LEAF[1], LEAF[2])), (34, 40, (LEAF[1], LEAF[2], LEAF[2])), (54, 12, (LEAF[1], LEAF[2], LEAF[3])), (20, 30, (LEAF[2], LEAF[3], LEAF[4]))):
            one = Cv(BW, BH)
            frond(one, bx, by, reach * way, rise, cols, 6)
            over(cv, one, LEAF[0])


# ---------------------------------------------------------------- 예시 화면과 검사

PLAN = ["######################", "######################", "######################", "######################", "######..........######", "####..............####", "###................###", "##......~~~~........##",
        "##....~~~~~~~~......##", "#....~~~~~~~~~~......#", "#....==========......#", "#....~~~~~~~~~~..#...#", "##....~~~=~~~~..###..#", "##......~=~~....###..#",
        "###..............#..##", "####..............####", "######..........######", "######################"]


def lord(col: int = 0, row: int = 0) -> tuple[Image.Image, int, int]:
    """왕의 그림이 아직 없으면 황소개구리로 자리를 본다"""
    name = "wellfrog" if (OUT / "boss_wellfrog.png").exists() and (SHEETS / "boss_wellfrog.json").exists() else "bullfrog"
    m = json.loads((SHEETS / f"boss_{name}.json").read_text())
    return cell(f"boss_{name}.png", col, row, m["fw"], m["fh"]), m["ox"], m["oy"]


def mob_sheet() -> str:
    return "mobs_oldwell.png" if (OUT / "mobs_oldwell.png").exists() else "mobs_frogpond.png"


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    dark = Image.new("RGBA", cv.im.size, (0, 0, 0, 0))
    r = rng(5999)
    at = lambda i, j: PLAN[j][i] if 0 <= i < cw and 0 <= j < ch else "#"
    solid = lambda i, j: at(i, j) == "#"
    for j in range(ch):
        for i in range(cw):
            if solid(i, j):
                name = f"base{r.integers(3)}" if not solid(i, j + 1) else f"face{r.integers(3)}" if not solid(i, j + 2) else f"top{r.integers(2)}"
            elif at(i, j) == "~":
                name = water_name(lambda a, b: at(i + a, j + b) in "~=", int(r.integers(3)))[8:]
            elif at(i, j) == "=":
                name = f"ford{r.integers(3)}"
            else:
                name = f"extra{r.integers(2)}" if r.random() < 0.07 else f"floor{r.integers(6)}"
            cv.paste(ts["oldwell_" + name], i * T, j * T)
            if not solid(i, j):
                for hit, box in ((solid(i, j - 1), (T, 5)), (solid(i - 1, j), (2, T))):
                    if hit:
                        dark.paste((24, 16, 16, 82), (i * T, j * T, i * T + box[0], j * T + box[1]))
    cv.im.alpha_composite(dark)
    p = lambda n: ps["oldwell_" + n].im
    put = [(p("bucket"), 4, 6), (p("rope"), 7, 2), (p("lantern0"), 15, 5), (p("lantern1"), 4, 10), (p("moss"), 3, 7), (p("moss"), 17, 6), (p("wish"), 18, 5),
           (p("wish"), 6, 12), (p("lantern2"), 18, 7), (p("bucket"), 13, 13), (p("drip0"), 9, 6), (p("drip1"), 7, 7), (p("drip2"), 12, 7), (p("drip2"), 11, 9), (p("seat"), 12, 3)]
    items = [(im, i * T + 12 - im.width // 2, j * T + 22 - im.height, j * T + 22) for im, i, j in ((im, i, j + 2) for im, i, j in put)]
    im, ox, oy = lord()
    items.append((im, 12 * T + 12 - ox, 6 * T + 22 - oy, 6 * T + 22))
    for k, (i, j) in enumerate(((9, 10), (8, 10), (7, 10), (3, 12))):
        items.append((cell("heroes_field.png", 0, k * 3, 48, 48), i * T + 12 - 24, j * T + 20 - 45, j * T + 20))
    for k, (i, j) in enumerate(((8, 5), (17, 10), (12, 14), (9, 15), (3, 7), (18, 14))):
        items.append((cell(mob_sheet(), 0, k % 4, 48, 48), i * T + 12 - 24, j * T + 20 - 45, j * T + 20))
    for im, px, py, foot in sorted(items, key=lambda q: q[3]):
        if im.width == 48:
            shade_oval(cv, px + 24, foot, 20, 6)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px, py)
    return cv


def battle(back: Cv, king: int | None) -> Cv:
    """king은 왕의 줄 번호. 없으면 몹 다섯"""
    cv = back.copy()
    units = [(cell("heroes_battle.png", 0, k, 64, 64), hx - 32, hy - 61, hx, hy) for k, (hx, hy) in enumerate(((198, 150), (206, 212), (140, 138), (148, 196)))]
    if king is not None:
        im, ox, oy = lord(0, king)
        units.append((im, 316 - ox, 196 - oy, 316, 196))
    else:
        units += [(cell(mob_sheet(), 0, k, 48, 48), hx - 24, hy - 45, hx, hy) for k, hx, hy in ((0, 280, 150), (1, 272, 212), (2, 336, 140), (3, 332, 194), (2, 388, 172))]
    for im, px, py, hx, hy in sorted(units, key=lambda q: q[4]):
        shade_oval(cv, hx, hy, 80 if im.width > 64 else 26, 8)
        cv.paste(im, px, py)
    return cv


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(tim, out / "tiles.png", 4, bg="#ffffff")
        preview(pim, out / "props.png", 4, bg=STEEL[1])
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, None).im, out / "battle.png", 3)
        preview(battle(back, 0).im, out / "battle_king.png", 3)
        if (OUT / "boss_wellfrog.png").exists():
            preview(battle(back, 1).im, out / "battle_dark.png", 3)
        preview(demo(ts, ps).im, out / "map.png", 3)
    want = {f"oldwell_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("water", 3), ("ford", 3)) for i in range(n)}
    if want | set(shores()) != set(ts):
        raise ValueError(f"타일 이름이 규격과 다름 {(want | set(shores())) ^ set(ts)}")
    for n, c in ts.items():
        if not alpha(c).all() or (c.w, c.h) != (T, T):
            raise ValueError(f"타일 {n}: 빈 픽셀 또는 크기 오류")
    sizes = {"bucket": (30, 28), "rope": (18, 56), "moss": (36, 26), "wish": (28, 24), "seat": (SEAT_W, SEAT_H)}
    sizes |= {f"lantern{i}": (28, 40) for i in range(3)} | {f"drip{i}": (16, 16) for i in range(3)}
    if {n: (c.w, c.h) for n, c in ps.items()} != {f"oldwell_{n}": s for n, s in sizes.items()}:
        raise ValueError("소품 이름 또는 크기가 규격과 다름")
    for n, c in ps.items():
        ys = np.nonzero(alpha(c).any(1))[0]
        if len(ys) == 0 or c.h - 1 - ys[-1] > 2:
            raise ValueError(f"소품 {n}: 비었거나 아래 여백이 2px 초과")
        if clipped(c) and "drip" not in n:
            raise ValueError(f"소품 {n}: 캔버스 끝에서 잘림")
    if not alpha(back).all() or (back.w, back.h) != (BW, BH):
        raise ValueError("bg_oldwell: 빈 픽셀 또는 크기 오류")
    flat_top(back, "bg_oldwell")
    for im, n in ((tim, "tiles_oldwell"), (pim, "props_oldwell"), (back.im, "bg_oldwell")):
        check(im, n)
    save(tim, "tiles_oldwell.png", tpos)
    save(pim, "props_oldwell.png", ppos)
    save(back.im, "bg_oldwell.png")


if __name__ == "__main__":
    main()
