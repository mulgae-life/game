"""공동묘지(graveyard)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_graveyard.py [미리보기 폴더]
- 출력: public/assets/의 tiles_graveyard·props_graveyard(png, json)와 bg_graveyard.png
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 싸움을 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, save
from place_pinepass import braid, over, patch, strewn
from region_goblin import ear, leaf, shade_oval
from region_haunt import ball, turned
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, ground_uv, ink, lay, mesh, paste_in, rng, spots, tube, vnoise

GRASS, LEAF, DIRT, ROCK, HAIR = PAL["grass"], PAL["leaf"], PAL["dirt"], PAL["rock"], PAL["hair"]
STEEL, IVORY, PAPER, TEAL, LACQ = PAL["steel"], PAL["ivory"], PAL["paper"], PAL["teal"], PAL["lacquer"]
BRASS, RED, FOX, ROSE, NIGHT = PAL["brass"], PAL["red"], PAL["fox"], PAL["rose"], PAL["night"]
WATER, FOXF, BLUE = PAL["water"], PAL["foxfire"], PAL["blue"]

ID = "graveyard"
SEAT = (158, 142)

# 어두운 색에서 밝은 색 순서. 마른 풀의 그늘은 안개의 청록을 머금는다
TOMB = [WATER[0], TEAL[0], GRASS[3], GRASS[4], GRASS[5], PAPER[1]]
GLOWING = [WATER[0], TEAL[0], TEAL[0], TEAL[1], TEAL[1], TEAL[2]]  # 도깨비불이 비친 풀. 더 밝으면 흰 왕관처럼 보인다
STONE = [STEEL[0], STEEL[1], IVORY[0], STEEL[2], IVORY[1], IVORY[2]]
BARK = [HAIR[0], HAIR[1], HAIR[2], HAIR[3], ROCK[4], ROCK[5]]
STRAW = [DIRT[0], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]


# ---------------------------------------------------------------- 공통 부품

def like(cv: Cv) -> Cv:
    return Cv(cv.w, cv.h)


def stamp(cv: Cv, one: Cv, x: int, y: int, line: str | None = INK) -> None:
    """다른 크기의 그림을 얹는다. 이미 있는 그림과 겹치는 자리에만 테두리가 생긴다"""
    x0, y0, x1, y1 = max(0, x - 1), max(0, y - 1), min(cv.w, x + one.w + 1), min(cv.h, y + one.h + 1)
    if x1 <= x0 or y1 <= y0:
        return
    part = Cv(x1 - x0, y1 - y0)
    part.paste(cv.im.crop((x0, y0, x1, y1)), 0, 0)
    top = like(part)
    paste_in(top, one, x - x0, y - y0)
    if line:
        over(part, top, line)
    else:
        part.paste(top, 0, 0)
    cv.paste(part, x0, y0)


def barrow(cv: Cv, cx: float, foot: float, rx: float, tall: float, seed: int, ring: float = 0, ramp: Sequence[str] = TOMB, bias: float = 0.0,
           sag: float | None = None, line: str | None = INK, size: float = 1.0, rock: Sequence[str] = STONE, side: float = -1, rough: float = 1.5, dome: tuple[float, float] = (2.3, 0.62)) -> None:
    """떼를 입힌 봉분. ring은 발치에 두른 둘레돌의 높이, side는 빛이 오는 쪽(-1 왼쪽, 1 오른쪽), size는 풀잎의 굵기, rough는 얼룩의 세기,
    dome은 등성이의 둥근 정도(앞이 크고 뒤가 작을수록 어깨가 넓다)"""
    sag = rx * 0.16 if sag is None else sag
    w, h = round(rx * 2) + 6, round(tall + sag) + 6
    ox, oy = round(cx - rx) - 3, round(foot - tall - sag) - 3
    one = Cv(w, h)
    x, y = mesh(w, h)
    x, y = x + ox, y + oy
    nx = np.clip((x - cx) / rx, -1, 1)
    base = foot - sag * (1 - np.sqrt(1 - nx**2))
    top = foot - sag - tall * (1 - np.abs(nx) ** dome[0]) ** dome[1] + (fbm(x, x * 0, max(3, rx * 0.25), 9, seed, 2) - 0.5) * min(3.0, tall * 0.10)
    m = (np.abs(x - cx) < rx) & (y >= top) & (y <= base)
    v = np.clip((y - top) / np.maximum(base - top, 1), 0, 1)
    n = fbm(x, y, max(3, rx * 0.30), max(2.4, tall * 0.18), seed + 1, 3) - 0.5
    lev = 4.7 + side * nx * 1.3 - v * 2.7 + n * rough + bias
    # 땅에 되비친 안개빛이 그늘진 옆구리에 얇게 든다
    lev = np.where((np.abs(nx) > 0.86) & (nx * side < 0), np.maximum(lev, 1.2), lev)
    lay(one, clean(np.clip(np.floor(lev), 0, 5), 2), list(ramp), m)
    # 봉분을 타고 흘러내린 마른 풀잎
    r = rng(seed, 5)
    for _ in range(round(rx * tall / (6.5 * size))):
        px, py = r.uniform(ox + 2, ox + w - 3), r.uniform(oy + 1, oy + h - 3)
        i, j = round(px - ox), round(py - oy)
        if not m[j, i]:
            continue
        up = r.random() < 0.55 and lev[j, i] < 5
        c = ramp[int(np.clip(math.floor(lev[j, i]) + (1 if up else -1), 0, 5))]
        slope = nx[j, i] * 1.3
        for k in range(max(2, round(r.uniform(1.6, 3.4) * size))):
            qx, qy = round(px - ox + slope * k), round(py - oy + k)
            if 0 <= qx < w and 0 <= qy < h and m[qy, qx]:
                one.px(qx, qy, c)
    # 등성이에 삐죽 솟은 풀
    for i in range(3, w - 3):
        if m[:, i].any() and r.random() < 0.34:
            t = int(m[:, i].argmax())
            for k in range(1, 1 + round(r.uniform(0.6, 1.6) * size)):
                one.px(i, t - k, ramp[4 if (i + ox - cx) * side > -rx * 0.2 else 2])
    if ring:
        a = np.arcsin(nx) * rx / (ring * 1.15)
        cut = np.floor(a + np.sin(np.floor(a) * 7.3) * 0.12)
        band = m & (y > base - ring)
        q = (y - base + ring) / ring
        tone = rng(seed, 6).random(400)[(cut.astype(int) + 200) % 400]
        s = 3.6 + side * nx * 1.4 - q * 1.5 + (tone - 0.5) * 1.6
        joint = np.roll(cut, 1, 1) != cut
        s = np.where(joint, 0, np.where(q < 0.24, s + 1.2, s))
        lay(one, np.clip(np.floor(s), 0, 5), list(rock), band)
        lay(one, x * 0, [ramp[0]], m & (y > base - ring - 1) & ~band)
        # 돌 위로 늘어진 풀
        for i in range(3, w - 3):
            if band[:, i].any() and r.random() < 0.4:
                t = int(band[:, i].argmax())
                for k in range(int(r.integers(1, max(2, round(ring * 0.5)) + 1))):
                    one.px(i, t + k, ramp[3 if (i + ox - cx) * side > 0 else 2])
    stamp(cv, one, ox, oy, line)


def tuft(cv: Cv, x: float, foot: float, ln: float, seed: int, ramp: Sequence[str] = TOMB, wide: float = 1.0) -> None:
    """마른 풀포기. 가운데가 높고 양옆으로 눕는다"""
    r = rng(seed)
    n = max(3, round(ln * 0.9))
    for k in range(n):
        q = -1 + 2 * k / (n - 1)
        tall = ln * (1 - abs(q) * 0.45) * r.uniform(0.75, 1.1)
        for j in range(max(1, round(tall))):
            t = j / max(tall, 1)
            cv.px(round(x + q * ln * 0.42 * wide * (0.4 + t * t * 1.1)), round(foot - j), ramp[1] if t < 0.25 else ramp[3 if t < 0.7 else 4] if (k + seed) % 3 else ramp[5 if t > 0.75 else 4])


def tufts(cv: Cv, items: Sequence[tuple[float, float, float]], seed: int, ramp: Sequence[str] = TOMB) -> None:
    """소품 발치의 풀 덤불. 잎 사이가 벌어지면 외곽선이 뭉치므로 속을 채운다"""
    r = rng(seed)
    one = like(cv)
    for x, y, ln in items:
        half = max(2, round(ln * 0.75))
        for dx in range(-half, half + 1):
            tall = round((ln * 0.95) * (1 - (abs(dx) / (half + 1)) ** 1.6) * (1 if dx % 2 else 0.62) + r.uniform(0.3, 1.3))
            for j in range(max(1, tall)):
                one.px(round(x) + dx, round(y) - j, ramp[1] if j == 0 else ramp[5 if dx <= 0 else 4] if j == tall - 1 else ramp[4 if dx % 2 else 3])
    over(cv, one, LEAF[0])


def mum(cv: Cv, x: int, y: int, k: int = 0) -> None:
    """국화 한 송이. 7x6"""
    a, b, c = [(IVORY[3], IVORY[2], BRASS[2]), (BRASS[3], BRASS[2], BRASS[1])][k % 2]
    cv.grid(x, y, [".a.a.a.", "aaabaaa", ".abcba.", "aabcbaa", ".babab.", "..b.b.."], {"a": a, "b": b, "c": c})


def will(cv: Cv, cx: float, foot: float, w: float, h: float, k: int, line: str | None = BLUE[1]) -> None:
    """도깨비불. 밑이 둥글고 꼬리가 휘며 오른다. k가 바뀌면 꼬리가 다른 쪽으로 눕는다"""
    one = like(cv)
    ph = k * 2.1
    low = w * 0.5 / h
    for scale, c in ((1.0, BLUE[2]), (0.82, FOXF[1]), (0.58, FOXF[2]), (0.34, FOXF[3])):
        # 곁불은 몸통의 허리에서 갈라져 나온다
        for off, tall, fat, lift in ((0.0, 1.0, 1.0, 0.0), (-0.34, 0.46 + 0.08 * math.sin(ph + 1), 0.42, 0.13), (0.36, 0.40 + 0.09 * math.sin(ph + 3), 0.38, 0.16)):
            hh, ww = h * tall * scale, w * fat * scale / 2
            up = w * (1 - scale) * 0.34 + h * lift
            for j in range(round(hh)):
                t = (j + 0.5) / hh
                half = ww * (math.sqrt(max(0.0, 1 - (1 - t / low) ** 2)) if t < low else (1 - (t - low) / (1 - low)) ** 1.15)
                mid = cx + off * w * scale + math.sin(t * 3.6 + ph + off * 4) * w * 0.34 * t * t
                if half > 0.3:
                    one.rect(round(mid - half + 0.5), round(foot - up - j), max(1, round(half * 2)), 1, c)
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def crow(cv: Cv, x: int, y: int, way: int = 1, line: str = INK) -> None:
    """가지에 앉은 까마귀. 15x12. way가 1이면 왼쪽을 본다"""
    one = Cv(15, 12)
    one.grid(0, 0, [
        "....sss........",
        "...sbbbs.......",
        "yyyswbbb.......",
        ".yybbbbbs......",
        "....bbbbss.....",
        "...bbbbsssb....",
        "...bbbbbsssbb..",
        "....bbbbbbsssb.",
        "....bbbbbbbbbbb",
        ".....bbbbb..bbb",
        "......y.y......",
        "......y.y......",
    ], {"s": STEEL[1], "b": STEEL[0], "w": BRASS[3], "y": BRASS[1]})
    stamp(cv, one if way > 0 else one.flip(), x, y, line)


# ---------------------------------------------------------------- 타일

BLADES = [["..a", ".a.", "a.."], ["a..", "a..", ".a."], ["..aa", "aa.."], ["a.a", ".a."], ["aa..", "..a."], [".a", ".a", "a."]]


def lawn(var: int, plain: bool = False) -> Cv:
    """누렇게 마른 잔디"""
    cv = Cv(T, T).rect(0, 0, T, T, GRASS[5])
    # 어두운 얼룩이 장마다 있으면 넓게 깔았을 때 가로줄로 이어져 보이므로 두 장에만 둔다
    if var in (1, 3):
        lay(cv, np.zeros((T, T)), [GRASS[4]], clean((patch(12101, var, 6, 3.4) > 0.68).astype(float), 2) > 0)
    # 바랜 결은 바탕과 밝기가 같은 색이라 누런 기만 돌고 도드라지지 않는다. 고르게 흩어야 타일 끝이 격자로 비치지 않는다
    lay(cv, np.zeros((T, T)), [PAPER[0]], clean((patch(12103, var, 5, 2.6) > 0.56).astype(float), 2) > 0)
    for x, y, i in strewn(12105, var, 3.6, 7, 2, 1.7):
        for k in range(4 + i % 4):
            cv.px((x + k) % T, (y + (k + i) // 4 % 2) % T, PAPER[0])
    for x, y, i in strewn(12110, var, 4.6, 4, 3, 1.2):
        seam = x + 4 > T or y + 3 > T
        c = GRASS[4] if i % 2 == 0 else PAPER[0] if seam or i % 3 else DIRT[4]
        for dy, row in enumerate(BLADES[i % len(BLADES)]):
            for dx, ch in enumerate(row):
                if ch == "a":
                    cv.px((x + dx) % T, (y + dy) % T, c)
    if not plain and var == 4:
        x, y = spots(12130 + var, 1, 6, T - 7, 1)[0]
        cv.grid(x, y, ["..b..b.", "b..b.a.", ".a.a.a.", ".kaaak.", "..kkk.."], {"b": DIRT[4], "a": PAPER[0], "k": GRASS[4]})
    return cv


def extra(var: int) -> Cv:
    cv = lawn(6 + var, plain=True)
    if var == 0:
        # 떨어진 국화와 흩어진 꽃잎
        cv.dots([(9, 15), (10, 16), (11, 16), (12, 16), (13, 16), (14, 15)], GRASS[2])
        mum(cv, 8, 9)
        for x, y, k in ((3, 5, 0), (17, 5, 1), (19, 14, 0), (4, 17, 1), (15, 19, 0), (13, 3, 0)):
            cv.px(x, y + 1, GRASS[2]).px(x + 1, y + 1, GRASS[2]).px(x, y, IVORY[3]).px(x + 1 - k * 2, y, IVORY[2])
        return cv
    # 양 끝을 비튼 사탕 포장지와 까먹고 버린 것
    cv.grid(5, 7, [
        "aa.........aa",
        "aba..kkk..aba",
        ".abakarakaba.",
        "..akararraka.",
        ".abkrarrakba.",
        "aba..kkk..aba",
        "aa.........aa",
    ], {"a": IVORY[3], "b": ROSE[2], "r": RED[2], "k": RED[0]})
    cv.grid(4, 17, ["bbk..", "bwbbk", ".kbbk"], {"b": BLUE[3], "w": BLUE[4], "k": BLUE[1]})
    return cv


def road(var: int, plain: bool = False) -> Cv:
    """상여가 다니던 흙길. 여럿이 밟아 다져졌다"""
    cv = Cv(T, T).rect(0, 0, T, T, HAIR[3])
    # 발길에 닳은 옅은 결. 덩어리로 두면 24px마다 같은 얼룩이 찍힌다
    for x, y, i in strewn(12205, var, 5.4, 9, 2, 1.8):
        for k in range(5 + i % 5):
            cv.px((x + k) % T, (y + (1 < k < 5)) % T, ROCK[4])
            if 1 < k < 4 + i % 3:
                cv.px((x + k) % T, y % T, ROCK[4])
    for x, y, i in strewn(12210, var, 6.2, 5, 2, 1.6):
        c = ROCK[3] if i % 2 or x + 5 > T or y + 2 > T else ROCK[4]
        for k in range(3 + i % 3):
            cv.px((x + k) % T, (y + (k > 2)) % T, c)
    if plain:
        return cv
    if var == 3:
        # 꽃상여에서 떨어진 종이꽃 잎. 자국은 넷 가운데 이 한 장에만 두어야 넓은 길에서 줄지어 보이지 않는다
        cv.grid(14, 6, ["pp.", ".rk"], {"p": ROSE[2], "r": ROSE[1], "k": ROCK[3]}).dots([(6, 15), (7, 15)], ROSE[1])
    return cv


def road_edge(mask: int) -> Cv:
    """길가로 넘어온 마른 잔디. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽"""
    path, ground = road(mask % 4, plain=True), lawn(mask % 6, plain=mask % 2 == 0)
    x, y = mesh(T, T)
    n = vnoise(x / 4, y / 4, rng(12301).random((6, 6)))
    wob = 4.0 + (n - 0.5) * 4.6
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
    lay(cv, x * 0, [ROCK[3]], ~rest & (near - wob < 1.2))
    # 길 쪽으로 삐죽 나온 풀 끝
    for i, (px, py) in enumerate(spots(12330 + mask, 60, 1, T - 4, 3.6)):
        q = (near - wob)[py + 1, px + 1]
        if -1.8 < q < 0.6:
            cv.grid(px, py, BLADES[i % len(BLADES)], {"a": (GRASS[4], GRASS[5], DIRT[4])[i % 3]})
    return cv


def wall_top(var: int) -> Cv:
    """언덕을 덮은 억새밭. 어둠 속에 흐린 이삭이 드문드문 눕는다"""
    cv = Cv(T, T).rect(0, 0, T, T, WATER[0])
    # 잎이 곧게만 서면 비가 내리는 것처럼, 양쪽으로 고르게 벌어지면 새 발자국처럼 보인다. 바람에 한쪽으로 쏠리게 눕힌다
    for x, y, i in strewn(12401, var, 4.3, 9, 5):
        way = -1 if i % 4 == 0 else 1
        for bend, ln, c in ((0.42, 5, LEAF[0]), (0.18, 5 + i % 2, TEAL[0] if i % 3 else LEAF[0])):
            for k in range(ln):
                cv.px((x + (1 if way > 0 else 7) + round(way * bend * k * k)) % T, (y + 5 - k) % T, c)
    x, y = ((4, 13), (13, 4))[var]
    cv.grid(x, y, ["...bb..", ".bbab..", "bba....", "ba.....", "a......", "a......"], {"b": STEEL[0], "a": TEAL[0]}).dots([(x + 3 + var, y)], STEEL[1])
    return cv


def door(cv: Cv, x: int, y: int) -> None:
    """봉분에 난 작은 돌문. 벌어진 틈으로 푸른 빛이 샌다. 12x13"""
    cv.grid(x, y, [
        ".kkkkkkkkkk.",
        "klllllmmmmdk",
        "kmmmmmmmdddk",
        ".kkkkkkkkkk.",
        ".klkmmkmdkd.",
        ".klkmmcmdkd.",
        ".klkmmcmdkd.",
        ".klkmowmdkd.",
        ".klkmmwmdkd.",
        ".klkmmwmdkd.",
        ".klkmmcmdkd.",
        "kllkmmcmdkdk",
        "kmmkkkkkkkdk",
    ], {"k": INK, "l": IVORY[2], "m": STEEL[2], "d": STEEL[1], "c": FOXF[1], "w": FOXF[3], "o": BRASS[2]})


def wall_column(var: int) -> tuple[Cv, Cv]:
    """무덤이 층층이 앉은 언덕 두 칸(24x48). 뒷줄 봉분은 칸 가운데, 앞줄은 칸 사이에 앉는다"""
    h = T * 2
    wide = Cv(T * 3, h).rect(0, 0, T * 3, h, WATER[0])

    def tomb(cx: float, foot: float, rx: float, tall: float, seed: int, ring: float, bias: float = 0.0) -> None:
        for k in range(-1, 4):
            barrow(wide, cx + k * T, foot, rx, tall, seed, ring, bias=bias, sag=2.4)

    # 뒤쪽 억새 이삭
    for k in range(3):
        for i, (px, ln) in enumerate(((1, 6), (22, 7))):
            ear(wide, px + k * T, 9 + i, ln, 0.1 + i * 0.2, (TEAL[0], STEEL[1], STEEL[2]))
    # 칸이 갈리는 줄 가까이는 번호와 상관없이 같은 봉분이라 아무 번호나 이어 붙는다
    if var == 0:
        tomb(12, 33, 12.6, 25, 12510, 0, 0.1)
    elif var == 1:
        tomb(12, 33, 13.4, 28, 12511, 0, 0.3)
    else:
        tomb(12.6, 33, 11.8, 21, 12512, 0, 0.2)
    tomb(0, 45.5, 12.6, 17, 12520, 5, -0.3)
    cv = Cv(T, h).paste(wide.im.crop((T, 0, T * 2, h)), 0, 0)
    if var == 1:
        door(cv, 6, 10)
    if var == 2:
        # 봉분 앞에 기울어 선 작은 비석
        one = like(cv)
        one.poly([(9, 11), (15, 10), (16, 22), (10, 23)], STEEL[2]).line([(9, 11), (15, 10)], IVORY[2]).line([(9, 12), (10, 22)], IVORY[1]).line([(15, 11), (16, 22)], STEEL[1])
        one.dots([(12, 13), (12, 15), (13, 17), (12, 18), (13, 20)], STEEL[0]).dots([(10, 21), (11, 22), (11, 21), (14, 22)], TEAL[1])
        over(cv, one)
    # 앞줄 봉분 사이의 빈자리
    if var == 0:
        for x, y, k in ((9, 36, 0), (12, 39, 1)):
            cv.line([(x + 3, y + 5), (11, 44)], LEAF[0])
            mum(cv, x - 1, y, k)
    elif var == 1:
        one = like(cv)
        one.poly([(8, 38), (15, 38), (17, 41), (6, 41)], STEEL[2]).rect(6, 41, 12, 2, STEEL[1]).line([(8, 38), (15, 38)], IVORY[2])
        over(cv, one)
        cv.rect(9, 36, 3, 2, RED[2]).px(9, 36, RED[3]).rect(13, 36, 2, 2, BRASS[2]).px(13, 36, BRASS[3])
    else:
        tuft(cv, 12, 44, 8, 12541)
    # 위에서 고개 숙인 억새
    r = rng(12550, var)
    lip = np.interp(np.arange(T), np.linspace(0, T, 7), [3] + [int(q) for q in r.integers(1, 4, 5)] + [3])
    for i in range(T):
        n = round(float(lip[i])) + (i % 4 == 0)
        cv.rect(i, 0, 1, n, TEAL[0] if i % 3 else TEAL[1]).px(i, n, WATER[0])
    for i, px in enumerate((3, 9, 15, 19)):
        if (i + var) % 2:
            cv.grid(px, 0, ["ab..", ".ab.", ".abb", "..bb", "...b"], {"a": STEEL[2], "b": STEEL[1]})
    # 발치의 마른 잔디
    foot = [45] + [int(q) for q in r.integers(44, 47, 5)] + [45]
    bot = np.round(np.interp(np.arange(T), np.linspace(0, T, 7), foot)).astype(int)
    for i in range(T):
        cv.px(i, int(bot[i]), LEAF[0])
        for j in range(int(bot[i]) + 1, h):
            cv.px(i, j, GRASS[4] if j < 47 else GRASS[5])
        if i % 3 == var:
            cv.px(i, int(bot[i]), GRASS[4]).px(i, int(bot[i]) - 1, PAPER[1])
    up_, dn_ = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn_.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn_


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": lawn(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": road(i) for i in range(4)} | {f"edge{i}": road_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 음식과 그릇

def dish(cv: Cv, cx: int, foot: int, half: int, tall: int = 5) -> None:
    """굽이 높은 놋제기"""
    one = like(cv)
    one.rect(cx - half, foot - tall, half * 2 + 1, 2, BRASS[2]).rect(cx - half, foot - tall, half + 1, 1, BRASS[3]).px(cx + half, foot - tall + 1, BRASS[0])
    one.rect(cx - 1, foot - tall + 2, 3, tall - 2, BRASS[1]).px(cx - 1, foot - tall + 2, BRASS[2]).rect(cx - half // 2 - 1, foot, half // 2 * 2 + 3, 1, BRASS[1])
    over(cv, one)


# 한 켜의 색. (테두리, 그늘, 바탕, 밝은 곳)
FOODS = {
    "persimmon": (LACQ[0], FOX[0], FOX[1], FOX[2]),
    "yugwa": (DIRT[2], PAPER[1], PAPER[3], IVORY[3]),
    "pink": (ROSE[0], ROSE[1], ROSE[2], IVORY[3]),
    "bean": (LACQ[0], LACQ[1], LACQ[2], LACQ[3]),
    "rice": (IVORY[0], IVORY[1], IVORY[2], IVORY[3]),
    "mugwort": (LEAF[0], LEAF[1], LEAF[2], LEAF[3]),
    "apple": (RED[0], RED[1], RED[2], RED[3]),
    "pear": (DIRT[1], BRASS[1], BRASS[2], BRASS[3]),
}


def tier(cv: Cv, cx: int, y: int, half: int, tall: int, kind: str, step: int = 0) -> None:
    """켜켜이 고인 음식 한 층. step이 있으면 낱개로 나뉜다"""
    k, lo, md, hi = FOODS[kind]
    cv.rect(cx - half, y, half * 2 + 1, tall, md).rect(cx - half, y, half * 2 + 1, 1, hi).rect(cx + half - max(1, half // 3), y + 1, max(1, half // 3) + 1, tall - 1, lo)
    cv.rect(cx - half + 1, y + tall - 1, half * 2 - 1, 1, k)
    if step:
        for px in range(cx - half + step, cx + half, step):
            cv.rect(px, y, 1, tall, lo)


def tower(cv: Cv, cx: int, foot: int, half: int, kinds: Sequence[str], step: int = 0, tall: int = 4, crown: str | None = "pink") -> None:
    """제기에 높이 고인 음식"""
    dish(cv, cx, foot, half + 1)
    one = like(cv)
    y = foot - 5
    for i, kind in enumerate(kinds):
        y -= tall
        tier(one, cx, y, half - (i == len(kinds) - 1), tall, kind, step)
    if crown:
        k, lo, md, hi = FOODS[crown]
        one.oval(cx - 2, y - 4, 5, 5, md).px(cx - 1, y - 3, hi).rect(cx, y - 1, 3, 1, lo)
    over(cv, one)


def fruits(cv: Cv, cx: int, foot: int, rows: Sequence[int], kind: str, d: int = 6) -> None:
    """제기에 쌓은 과일"""
    dish(cv, cx, foot, max(rows) * d // 2)
    k, lo, md, hi = FOODS[kind]
    y = foot - 5 - d + 1
    for n in rows:
        for i in range(n):
            px = round(cx - n * d / 2 + i * d + 0.5)
            one = like(cv)
            one.oval(px, y, d, d, md).oval(px + d // 2, y + d // 2, d // 2, d // 2, lo).rect(px + 1, y + 1, 2, 2, hi).px(px + d // 2, y, LEAF[1] if kind == "apple" else DIRT[0])
            over(cv, one, k)
        y -= d - 2


def bowl(cv: Cv, cx: int, foot: int, half: int) -> None:
    """빈 놋주발"""
    one = like(cv)
    tall = max(4, half)
    for j in range(tall):
        q = half * math.sqrt(1 - (j / tall) ** 2 * 0.75)
        a, b = round(cx - q), round(cx + q)
        one.rect(a, foot - tall + j, b - a + 1, 1, BRASS[2]).rect(a + 1, foot - tall + j, max(1, half // 2), 1, BRASS[3]).rect(b - half // 2, foot - tall + j, half // 2 + 1, 1, BRASS[1])
    one.oval(cx - half, foot - tall - 2, half * 2 + 1, 4, BRASS[2]).oval(cx - half + 1, foot - tall - 1, half * 2 - 1, 3, BRASS[0]).rect(cx - half // 2, foot, half + 1, 1, BRASS[0])
    over(cv, one)


# ---------------------------------------------------------------- 소품

def mound() -> Cv:
    """떼를 입힌 봉분. 둘레돌 앞에 누가 국화를 놓고 갔다"""
    w, h = 68, 50
    cv = Cv(w, h)
    barrow(cv, 33.5, 47, 31, 36, 12601, 8, size=1.4, bias=0.2)
    tufts(cv, [(4, 47, 6), (62, 47, 7), (12, 48, 4), (54, 48, 4)], 12610)
    one = like(cv)
    one.line([(26, 47), (32, 42)], LEAF[2]).line([(29, 47), (36, 42)], LEAF[1]).line([(31, 47), (40, 44)], LEAF[2])
    mum(one, 28, 37)
    mum(one, 34, 38, 1)
    mum(one, 38, 41)
    one.rect(26, 45, 4, 3, RED[2]).px(26, 45, RED[3])
    over(cv, one)
    return ink(cv)


def stele() -> Cv:
    """이끼 낀 비석. 뚱한 돌거북이 지고 있다"""
    w, h = 44, 58
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 거북의 등과 발
    for px in (9, 31):
        one = like(cv)
        ball(one, px, 52, 5, 4, STONE, 12700 + px)
        over(cv, one)
    shell = like(cv)
    ball(shell, 21, 50, 16, 11, STONE, 12710, -0.3)
    shell.rect(0, 54, w, 4, None)
    m = alpha(shell)
    lay(shell, x * 0, [STEEL[0]], m & (np.abs(np.abs((x - 21) % 10 - 5) + (y % 7) - 6) < 0.7) & (y > 42))
    over(cv, shell)
    # 앞으로 내민 머리
    head = like(cv)
    ball(head, 35, 44.5, 7.4, 7, STONE, 12720, 0.7, 0.4)
    over(cv, head)
    # 반쯤 감은 눈과 시무룩한 입
    cv.rect(35, 42, 4, 1, INK).rect(35, 43, 4, 2, IVORY[3]).rect(36, 43, 2, 2, INK).line([(35, 48), (38, 47), (40, 48)], INK).px(41, 44, STEEL[0])
    # 비석 몸
    slab = like(cv)
    slab.poly([(10, 6), (13, 3), (27, 3), (30, 6), (30, 43), (10, 43)], STONE[3])
    m = alpha(slab)
    n = fbm(x, y, 5, 7, 12730, 3) - 0.5
    lay(slab, clean(np.clip(np.floor(3.4 - (x - 20) / 9 + n * 2.0), 1, 4)), STONE, m)
    slab.line([(10, 6), (13, 3), (26, 3)], IVORY[3]).line([(10, 7), (10, 42)], IVORY[2]).rect(29, 7, 2, 37, STEEL[1]).rect(13, 7, 15, 1, STEEL[1]).rect(13, 7, 1, 32, STEEL[1])
    over(cv, slab)
    # 닳아서 읽을 수 없는 자국
    r = rng(12740)
    for px in (17, 21, 25):
        for py in range(11, 36, 4):
            if r.random() < 0.8:
                cv.rect(px, py, int(r.integers(1, 3)), int(r.integers(1, 3)), STEEL[1]).px(px + 1, py + 2, IVORY[2])
    # 이끼와 금
    cv.line([(30, 14), (26, 18), (27, 22), (24, 26)], STEEL[0])
    # 이끼는 왼쪽 어깨와 밑동에만 낀다. 고루 퍼지면 얼룩무늬 옷처럼 보인다
    moss = clean(((fbm(x, y, 5, 4, 12750, 2) + np.clip(1 - (x + y) / 24, 0, 1) * 0.6 + np.clip((y - 34 - x * 0.3) / 12, 0, 1) * 0.4) > 0.80).astype(float), 2) > 0
    lay(cv, (fbm(x, y, 2, 2, 12751, 1) > 0.5).astype(float), [TEAL[1], LEAF[3]], moss & (alpha(slab) | alpha(shell)) & (x < 27) & (cv_gap(cv)))
    tufts(cv, [(5, 56, 6), (20, 56, 4), (38, 56, 6)], 12760)
    return ink(cv)


def cv_gap(cv: Cv) -> np.ndarray:
    """외곽선이 아닌 자리"""
    a = np.array(cv.im)
    return a[:, :, :3].sum(2) > 80


def altar() -> Cv:
    """과일과 떡이 놓인 상석. 북처럼 둥근 돌이 받친다"""
    w, h = 62, 46
    cv = Cv(w, h)
    x, y = mesh(w, h)
    for px in (12, 49):
        one = like(cv)
        ball(one, px, 38, 7, 6.4, STONE, 12800 + px, -0.2)
        one.oval(px - 3, 36, 6, 5, STEEL[1]).oval(px - 2, 37, 4, 3, IVORY[0])
        over(cv, one)
    slab = like(cv)
    slab.poly([(5, 23), (56, 23), (59, 27), (2, 27)], IVORY[1]).rect(2, 27, 58, 7, STEEL[2])
    n = fbm(x, y, 7, 2.5, 12810, 2)
    lay(slab, clean((n > 0.45).astype(float) + (n > 0.62)), [STEEL[1], STEEL[2], IVORY[1]], (y >= 28) & (y < 33) & alpha(slab))
    slab.line([(2, 27), (59, 27)], IVORY[3]).line([(5, 23), (56, 23)], IVORY[2]).rect(2, 33, 58, 1, STEEL[0])
    slab.dots([(4, 28), (5, 28), (6, 28), (5, 29), (38, 28), (39, 28), (40, 28), (39, 29), (39, 30)], TEAL[1])
    over(cv, slab)
    fruits(cv, 12, 25, (3, 2, 1), "apple")
    tower(cv, 30, 25, 6, ("rice", "bean", "rice", "bean"), tall=3, crown=None)
    fruits(cv, 48, 25, (3, 2), "pear")
    # 술잔과 떨어진 사과
    one = like(cv)
    one.rect(37, 24, 4, 3, BRASS[2]).px(37, 24, BRASS[3]).rect(38, 27, 2, 1, BRASS[0])
    over(cv, one)
    one = like(cv)
    one.oval(28, 38, 6, 6, RED[2]).rect(29, 39, 2, 2, RED[3]).rect(32, 39, 2, 3, IVORY[3]).px(31, 38, LEAF[1])
    over(cv, one)
    tufts(cv, [(4, 44, 6), (21, 44, 5), (40, 44, 5), (57, 44, 6)], 12820)
    return ink(cv)


def wisp(k: int) -> Cv:
    """풀 위에 뜬 도깨비불. 발밑의 풀이 푸르게 물든다"""
    w, h = 28, 42
    cv = Cv(w, h)
    tufts(cv, [(8, 39, 5), (20, 39, 6), (14, 40, 5)], 12900, GLOWING)
    cv = ink(cv)
    will(cv, 13.5, 32 - (0, 1, 0)[k], 17, 28 + (0, 1, -1)[k], k)
    # 따라 도는 작은 불티
    for px, py, s in ([(4, 12, 3), (23, 18, 2)], [(3, 17, 2), (24, 10, 3)], [(5, 7, 2), (24, 14, 3)])[k]:
        cv.oval(px - 1, py - 1, s + 1, s + 1, FOXF[1]).px(px, py, FOXF[3])
    return cv


TREE = [
    [(37, 80, 9.5), (35, 70, 7.4), (38, 58, 6.6), (34, 47, 5.6), (38, 37, 4.4), (35, 27, 3.2), (39, 16, 2.0), (37, 6, 1.0)],
    [(36, 48, 4.2), (24, 42, 3.2), (15, 33, 2.6), (12, 22, 1.8), (6, 14, 1.0)], [(17, 36, 2.2), (8, 36, 1.6), (3, 30, 0.9)], [(13, 26, 1.8), (20, 17, 1.4), (19, 8, 0.9)],
    [(38, 39, 3.8), (49, 34, 3.0), (57, 26, 2.4), (59, 15, 1.7), (66, 7, 0.9)], [(54, 29, 2.2), (64, 27, 1.6), (71, 20, 0.9)], [(58, 22, 1.8), (51, 14, 1.3), (51, 5, 0.9)],
    [(36, 28, 2.4), (28, 21, 1.6), (28, 12, 0.9)], [(38, 20, 1.8), (45, 12, 0.9)],
]


def tree() -> Cv:
    """까마귀가 앉은 고목. 속이 비었고 새끼줄이 감겼다"""
    w, h = 76, 88
    cv = Cv(w, h)
    x, y = mesh(w, h)
    roots = [[(34, 78, 4.6), (22, 84, 2.2), (15, 86, 1.2)], [(42, 78, 4.8), (54, 84, 2.4), (62, 86, 1.2)], [(38, 80, 4), (40, 87, 2)]]
    one = like(cv)
    for i, pts in enumerate(TREE[1:] + roots):
        tube(one, pts, BARK[:5], 13001 + i, 1.2)
    tube(one, TREE[0], BARK, 13020, 1.5)
    # 비틀린 나뭇결
    g = fbm(x + np.sin(y * 0.12) * 5, y, 2.6, 18, 13021, 2)
    m = alpha(one) & (y > 38)
    lay(one, x * 0, [HAIR[0]], m & (g > 0.66) & (np.abs(x - 36) < 9))
    over(cv, one)
    hole = like(cv)
    hole.oval(30, 63, 11, 15, INK)
    over(cv, hole, BARK[4])
    will(cv, 35, 76, 6, 10, 0, None)
    braid(cv, [(29, 52), (36, 54), (45, 51)], 1.7, twist=3.6)
    crow(cv, 53, 0, -1)
    crow(cv, 5, 24)
    crow(cv, 24, 13)
    tufts(cv, [(12, 86, 7), (28, 87, 4), (50, 87, 5), (65, 86, 7)], 13040)
    return ink(cv)


def weave(cv: Cv, m: np.ndarray, seed: int, bias: np.ndarray | float = 0.0, cell: int = 4) -> None:
    """멍석의 짚결. 비스듬한 올이 줄마다 엇갈린다. 네모나게 짜면 벽돌로 보인다"""
    x, y = mesh(cv.w, cv.h)
    row = np.floor(y / cell)
    slant = np.where(row % 2 == 0, x + y % cell, x - y % cell)
    lev = 3.1 + (slant % cell < 1) * -0.9 + (slant % cell >= cell - 1) * 0.5 - (y % cell == 0) * 0.5 + (fbm(x, y, 9, 5, seed, 2) - 0.5) * 1.3 + bias
    lay(cv, np.clip(np.floor(lev), 0, 5), STRAW, m)


def pillar() -> Cv:
    """멍석을 두른 돌기둥. 무덤 앞에 서서 길을 알려 준다"""
    w, h = 28, 66
    cv = Cv(w, h)
    x, y = mesh(w, h)
    one = like(cv)
    turned(one, 13.5, [(52, 9), (56, 10.5), (59, 10.5), (60, 11.6), (63, 11.6)], STONE, 13101, 0, 0.8)
    over(cv, one)
    one = like(cv)
    turned(one, 13.5, [(14, 5.4), (30, 6), (54, 7)], STONE, 13102, 0.1, 0.9)
    lay(one, x * 0, [STEEL[1]], alpha(one) & (x == 16))
    lay(one, x * 0, [IVORY[2]], alpha(one) & (x == 10))
    over(cv, one)
    # 연꽃 봉오리 머리
    one = like(cv)
    turned(one, 13.5, [(1, 0.6), (3, 2.4), (6, 4.6), (9, 5.2), (12, 3.6), (13, 6.6), (15, 6.8), (16, 5)], STONE, 13103, 0.4, 0.5)
    one.line([(13, 3), (11, 8), (12, 11)], STEEL[1]).line([(14, 3), (16, 8), (15, 11)], STEEL[1])
    over(cv, one)
    # 멍석과 새끼줄
    one = like(cv)
    m = (np.abs(x - 13.5) < 9.2 + np.sin(y * 0.5) * 0.4) & (y >= 23) & (y < 47)
    weave(one, m, 13110, -(x - 13.5) * 0.13 + 0.4, 4)
    lay(one, x * 0, [STRAW[5]], m & (y == 23))
    for i in range(5, 23):
        for q in range(1 + (i * 5) % 4):
            one.px(i, 47 + q, STRAW[2 + i % 3])
    one.line([(18, 24), (19, 46)], STRAW[0]).line([(19, 24), (20, 46)], STRAW[1])
    over(cv, one)
    for yy in (28, 40):
        braid(cv, [(4, yy), (13, yy + 2), (23, yy)], 1.5, twist=3.2)
    one = like(cv)
    one.line([(20, 30), (23, 35)], STRAW[4], 2).line([(18, 31), (18, 37)], STRAW[3], 2)
    over(cv, one)
    cv.dots([(8, 17), (9, 17), (8, 18), (9, 19), (6, 57), (7, 57), (8, 57), (7, 58), (17, 53), (18, 52)], TEAL[1])
    tufts(cv, [(4, 64, 7), (13, 64, 4), (23, 64, 6)], 13120)
    return ink(cv)


def empties(cv: Cv, x: int, foot: int, right: bool = False) -> None:
    """이미 비워서 쌓아 둔 그릇. 폭 34, 높이 34. right면 높은 쪽이 오른쪽이다"""
    for px, py, r_ in ((26, -2, 7), (10, -2, 8), (25, -8, 6), (10, -9, 8), (24, -13, 5), (11, -16, 7), (10, -22, 6), (12, -27, 6)):
        bowl(cv, x + (34 - px if right else px), foot + py, r_)


def liquor(cv: Cv, x: int, foot: int, left: bool = False) -> None:
    """술독과 호리병. 폭 38, 높이 33. left면 술독이 왼쪽이다"""
    if left:
        # 그늘이 뒤집히지 않게 술독과 병의 자리만 바꾼다
        jar(cv, x + 12, foot)
        bottle(cv, x + 30, foot)
    else:
        jar(cv, x + 26, foot)
        bottle(cv, x + 8, foot)


def jar(cv: Cv, x: int, foot: int) -> None:
    one = like(cv)
    turned(one, x, [(foot - 31, 6), (foot - 29, 8), (foot - 27, 6.6), (foot - 22, 10.6), (foot - 15, 11.8), (foot - 7, 9.6), (foot, 6.6)], [LACQ[0], LACQ[0], LACQ[1], LACQ[2], LACQ[3], LACQ[4]], 13230, 0, 0.7)
    one.oval(x - 7, foot - 32, 15, 5, LACQ[3]).oval(x - 6, foot - 31, 13, 3, INK)
    over(cv, one)
    braid(cv, [(x - 9, foot - 23), (x, foot - 21), (x + 9, foot - 23)], 1.4, twist=3.4)


def bottle(cv: Cv, x: int, foot: int) -> None:
    one = like(cv)
    turned(one, x, [(foot - 19, 1.6), (foot - 16, 1.8), (foot - 14, 3.8), (foot - 11, 3.8), (foot - 9, 2.6), (foot - 6, 5.6), (foot - 3, 6), (foot - 1, 4.6)], [FOX[0], DIRT[2], FOX[1], FOX[2], FOX[3]], 13240, 0.3, 0.4)
    one.rect(x - 1, foot - 21, 3, 2, RED[2]).line([(x - 2, foot - 9), (x + 2, foot - 9)], RED[1])
    over(cv, one)


def seat() -> Cv:
    """웃는 하이에나의 자리. 가장 큰 봉분에 멍석을 펴고 제사상을 차렸다. 왕이 가운데를 가리므로 볼 것은 위와 양옆에 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 둥근 꼭대기가 제물 뒤로 솟아야 상을 덮은 천막이 아니라 봉분으로 보인다
    barrow(cv, 79, 138, 76, 110, 13201, 10, size=1.9, sag=12, bias=-0.2, rough=0.9, dome=(2.8, 0.5))
    # 봉분을 타고 앞으로 늘어진 멍석
    mat = like(cv)
    v = np.clip((y - 50) / 76, 0, 1)
    half = 29 + 15 * v
    edge = 126 - ((x - 79) / 60) ** 2 * 5
    m = (np.abs(x - 79) < half) & (y > 50 + ((x - 79) / 40) ** 2 * 3) & (y < edge)
    weave(mat, m, 13210, 0.5 - v * 1.0 - (x - 79) * 0.012, 5)
    lay(mat, x * 0, [LACQ[2]], m & ((half - np.abs(x - 79) < 3) | (edge - y < 3)))
    lay(mat, x * 0, [LACQ[3]], m & (half - np.abs(x - 79) < 3) & (x < 79) & (half - np.abs(x - 79) > 1))
    for i in range(37, 122, 2):
        t = int(126 - ((i - 79) / 60) ** 2 * 5)
        mat.rect(i, t, 1, 2 + i % 3, STRAW[3 + i % 2])
    over(cv, mat)
    # 붉은 칠을 한 제사상
    for px, ln in ((27, 71), (127, 71)):
        one = like(cv)
        way = -1 if px < 79 else 1
        one.poly([(px, 47), (px + 5, 47), (px + 5 + way, ln), (px + 1 + way, ln)], LACQ[2]).line([(px, 48), (px + 1 + way, ln - 1)], LACQ[4])
        one.rect(px + way, ln, 7, 2, LACQ[1])
        over(cv, one)
    one = like(cv)
    one.poly([(20, 38), (138, 38), (143, 44), (15, 44)], LACQ[3]).rect(15, 44, 129, 5, LACQ[2]).line([(15, 44), (143, 44)], LACQ[4]).line([(20, 38), (138, 38)], LACQ[4]).rect(15, 48, 129, 1, LACQ[0])
    for px in range(22, 138, 12):
        one.poly([(px, 49), (px + 11, 49), (px + 8, 53), (px + 5, 51), (px + 3, 53)], LACQ[1])
    over(cv, one)
    # 높이 고인 제물
    tower(cv, 45, 40, 7, ("yugwa", "pink", "yugwa", "pink", "yugwa"), step=5, crown="pink")
    tower(cv, 113, 40, 7, ("rice", "bean", "rice", "bean", "rice", "mugwort"), crown="apple")
    tower(cv, 79, 40, 8, ("persimmon",) * 6, step=4, crown="yugwa")
    fruits(cv, 62, 42, (2, 1), "apple", 7)
    fruits(cv, 97, 42, (2, 1), "pear", 7)
    fruits(cv, 28, 42, (3, 2, 1), "apple")
    fruits(cv, 130, 42, (3, 2, 1), "pear")
    # 왕이 왼손에 놋그릇을 들고 있어 비운 그릇은 오른쪽에 쌓는다
    liquor(cv, 2, 138, left=True)
    empties(cv, 122, 138, right=True)
    tufts(cv, [(38, 139, 7), (54, 140, 5), (108, 140, 6), (118, 139, 5)], 13250)
    cv = ink(cv)
    # 상 양쪽을 지키는 도깨비불
    will(cv, 12, 31, 14, 27, 0)
    will(cv, 146, 31, 14, 27, 2)
    for px, py in ((20, 7), (4, 38), (138, 6), (153, 38)):
        cv.rect(px, py, 2, 2, FOXF[2]).px(px, py, FOXF[3])
    return cv


def props() -> dict[str, Cv]:
    out = {"mound": mound(), "stele": stele(), "altar": altar(), "tree": tree(), "pillar": pillar(), "seat": seat()}
    out |= {f"wisp{i}": wisp(i) for i in range(3)}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

FARTHEST = [WATER[1], WATER[1], WATER[2], WATER[2], WATER[3], WATER[4]]
FAR = [WATER[0], WATER[1], TEAL[1], TEAL[2], GRASS[5], PAPER[2]]
# 불빛이 닿아 한 단계 밝아지는 색
LIT = {NIGHT[0]: WATER[0], NIGHT[1]: WATER[1], WATER[0]: WATER[1], WATER[1]: WATER[2], WATER[2]: WATER[3], WATER[3]: WATER[4], TEAL[0]: TEAL[1], TEAL[1]: TEAL[2], TEAL[2]: TEAL[3],
       GRASS[2]: TEAL[1], GRASS[3]: TEAL[2], GRASS[4]: TEAL[2], GRASS[5]: TEAL[3]}


def brighten(cv: Cv, m: np.ndarray) -> None:
    cv.paste(Image.fromarray(np.where(m[:, :, None], np.array(cv.recolor(LIT).im), 0).astype(np.uint8), "RGBA"), 0, 0)


def sky(cv: Cv) -> None:
    """달 없는 밤. 산자락에 고인 안개만 희다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 80, 6, 13301, 3) - 0.5
    # 절이 선 오른쪽 하늘이 조금 밝다
    v = y + n * 20 + np.clip(1 - np.abs(x - 372) / 90, 0, 1) * 14
    lay(cv, clean(np.where(y < 4, 0, sum((v > c).astype(float) for c in (10, 24, 44, 66))), 3), [NIGHT[0], WATER[0], WATER[1], WATER[2], WATER[3]])
    r = rng(13302)
    for _ in range(80):
        sx, sy = int(r.integers(0, BW)), int(r.integers(4, 40))
        cv.px(sx, sy, [NIGHT[3], WATER[3], NIGHT[4], STEEL[3]][int(r.integers(4))])
    for sx, sy in ((64, 22), (152, 9), (336, 12), (404, 28), (446, 10)):
        cv.dots([(sx - 1, sy), (sx + 1, sy), (sx, sy - 1), (sx, sy + 1)], WATER[3]).px(sx, sy, IVORY[3])


def temple(cv: Cv, cx: int, foot: int) -> None:
    """산등에 선 불 꺼진 절. 처마 끝이 들린 두 층 지붕"""
    c, edge = NIGHT[0], WATER[2]
    for half, y0, tall in ((34, foot - 13, 9), (23, foot - 29, 8)):
        for j in range(tall):
            q = j / (tall - 1)
            wd = round(half * (0.52 + 0.48 * q**0.8))
            cv.rect(cx - wd, y0 - tall + j, wd * 2 + 1, 1, c)
        for way in (-1, 1):
            cv.line([(cx + way * (half - 4), y0 - 1), (cx + way * (half + 3), y0 - 4)], c, 2)
        cv.line([(cx - round(half * 0.5), y0 - tall), (cx + round(half * 0.5), y0 - tall)], edge)
        cv.rect(cx - half + 8, y0, (half - 8) * 2 + 1, 13, NIGHT[1])
        for px in range(cx - half + 8, cx + half - 7, 7):
            cv.rect(px, y0, 2, 13, c)
        cv.rect(cx - half + 8, y0, (half - 8) * 2 + 1, 2, c)
    cv.rect(cx - 1, foot - 42, 3, 6, c)


def fog(cv: Cv, base: float, wide: float, thick: float, seed: int, colors: tuple[str, str, str], hole: float = 0.0) -> None:
    """골에 고인 안개. 곧은 띠로 그리면 물처럼 보이므로 윗선은 뭉게뭉게 부풀리고 아랫선은 풀어 헤친다.
    colors는 몸, 밝은 등, 아래로 풀리는 자락"""
    x, y = mesh(BW, BH)
    r = rng(seed)
    line, at = np.full(BW, base + wide * 0.45), -wide
    while at < BW + wide:
        rad = wide * r.uniform(0.5, 1.4)
        u = np.clip((np.arange(BW) - at) / rad, -1, 1)
        line = np.minimum(line, np.where(np.abs(u) < 1, base + r.uniform(0, wide * 0.3) + (1 - np.sqrt(1 - u * u)) * rad * 0.42, 999))
        at += rad * r.uniform(0.6, 1.3)
    depth = y - np.round(line)[None, :]
    n = fbm(x, y, 34, 3, seed + 1, 3)
    low = thick * (0.35 + 1.5 * n) * (1 - hole * np.clip(1.3 - np.abs(x - 240) / 90, 0, 1))
    # 실처럼 가늘어진 끝은 개울로 보인다
    low = np.where(low < 5 * hole, 0, low)
    lev = np.where(depth < 1.5 + 3 * n, 1, np.where(depth > low * 0.62, 2, 0))
    lay(cv, clean(lev.astype(float), 3), list(colors), clean(((depth >= 0) & (depth < low)).astype(float), 3) > 0)


def hillside(cv: Cv, line: np.ndarray, ramp: Sequence[str], seed: int, low: int) -> None:
    """무덤이 앉은 산자락 한 겹"""
    x, y = mesh(BW, BH)
    depth = y - line[None, :]
    n = fbm(x + depth * 0.7, y, 20, 8, seed, 3)
    lay(cv, clean(np.clip(np.floor(2.6 + (n - 0.5) * 3.2 - depth / 16 + (depth < 1.5)), 0, 5), 3), list(ramp), (depth >= 0) & (y < low))


def far_stele(cv: Cv, x: int, foot: int, tall: int) -> None:
    """무덤 앞에 선 먼 비석"""
    wd = max(3, round(tall * 0.42))
    one = Cv(wd + 10, tall + 8)
    one.rect(5, 7, wd, tall - 4, STEEL[2]).rect(5, 7, 1, tall - 4, IVORY[2]).rect(5 + wd - 2, 7, 2, tall - 4, STEEL[1])
    for j in range(9, tall - 2, 3):
        one.rect(7 + j % 2, j, 2, 1, STEEL[1])
    one.rect(3, tall + 3, wd + 4, 3, STEEL[1]).rect(3, tall + 3, wd + 3, 1, IVORY[1])
    # 지붕돌이 있어야 네모난 말뚝이 아니라 비석으로 보인다
    one.poly([(6, 2), (wd + 3, 2), (wd + 7, 6), (2, 6)], STEEL[2]).line([(6, 2), (wd + 2, 2)], IVORY[2]).rect(2, 6, wd + 6, 1, STEEL[1])
    over(cv_one := like(one), one, WATER[0])
    paste_in(cv, cv_one, x - 5, foot - tall - 5)


def tombs_on(cv: Cv, line: np.ndarray, items: Sequence[tuple[int, float, float]], ramp: Sequence[str], seed: int, dark: str, ring: float = 0, sink: float = 5) -> None:
    """산자락에 앉힌 봉분들. items는 (x, 반폭, 높이). 빛은 가운데의 큰 불에서 온다"""
    for i, (cx, rx, tall) in enumerate(items):
        barrow(cv, cx, line[min(max(cx, 0), BW - 1)] + sink, rx, tall, seed + i, ring, ramp, line=dark, size=0.9, side=1 if cx < 240 else -1)


def guest(cv: Cv, cx: int, foot: int) -> None:
    """제사상을 앞에 두고 웃는 하이에나의 그림자. 입은 웃는데 눈은 웃지 않는다"""
    w, h = 150, 76
    one = Cv(w, h)
    x, y = mesh(w, h)
    dark, line = HAIR[0], INK
    # 어깨가 솟고 뒤로 갈수록 처지는 등, 불룩한 배
    one.poly([(52, 36), (46, 48), (43, 62), (44, 75), (118, 75), (117, 62), (109, 48), (97, 37), (84, 28), (66, 26)], dark)
    one.oval(38, 44, 56, 40, dark)
    # 정수리에서 등을 타고 내려가는 갈기
    ridge = [(66, 8), (73, 9), (79, 13), (83, 19), (87, 25), (93, 31), (100, 38), (106, 45), (111, 53)]
    for i, (px, py) in enumerate(ridge):
        # 길이가 고르면 공룡의 등지느러미로 보인다
        for k, (deg, ln) in enumerate(((-62 + i * 7, (8, 13, 9, 16, 10, 15, 12, 9, 7)[i]), (-34 + i * 8, (11, 8, 14, 9, 13, 8, 10, 7, 5)[i]))):
            a = math.radians(deg)
            tip = (round(px + 1 + k * 3 + math.cos(a) * ln), round(py + k * 3 + math.sin(a) * ln))
            one.poly([(px - 6 + k * 4, py + 1), tip, (px + 4, py + 8)], LACQ[k]).line([(px, py + 1 + k * 3), tip], LACQ[1 + k])
    # 머리. 납작한 이마와 길고 두툼한 주둥이
    one.oval(50, 8, 32, 28, dark).poly([(58, 11), (36, 17), (26, 19), (24, 27), (28, 36), (44, 41), (64, 38)], dark).oval(24, 18, 14, 13, dark).oval(28, 28, 22, 12, dark)
    for ex, ey, r_ in ((56, 1, 11), (69, 3, 15)):
        one.oval(ex, ey, r_, r_ + 1, dark)
        one.oval(ex + 3, ey + 3, r_ - 6, r_ - 5, ROSE[0])
    # 치켜든 그릇
    tube(one, [(52, 54, 7), (30, 62, 6), (17, 54, 5.4), (14, 44, 4.6)], [dark] * 3, 1)
    one.oval(7, 37, 14, 10, dark)
    m = alpha(one)
    # 뒤에서 비치는 푸른 불빛이 윤곽에 걸린다
    edge = m & ~(np.roll(m, 1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    lay(one, (y < 40).astype(float), [FOXF[1], FOXF[2]], edge & (y < 68))
    # 몸의 얼룩
    for px, py, a, b in ((88, 40, 7, 5), (98, 50, 8, 6), (84, 53, 6, 5), (106, 62, 7, 5), (92, 63, 8, 5), (76, 20, 4, 3), (24, 57, 5, 4)):
        one.oval(px, py, a, b, DIRT[0])
    # 이빨이 다 보이는 입. 입꼬리가 귀 밑까지 말려 올라간다
    for i in range(27, 69):
        q = (i - 27) / 41
        up = round(27.5 + math.sin(q * math.pi * 0.9) * 4.6 - q**4 * 10)
        tall = round(5.6 * math.sin(math.pi * min(1.0, 0.18 + q * 0.80)) ** 0.7)
        one.rect(i, up - 1, 1, tall + 2, line).rect(i, up, 1, tall, IVORY[3])
        # 위아래 이가 맞물린 톱니. 왕의 이와 같은 모양이다
        if tall > 2:
            one.px(i, up + tall // 2 - (i // 2) % 2, line)
    # 웃지 않는 눈. 눈꺼풀이 곧게 내려와 있다
    for px, wd in ((44, 6), (55, 8)):
        one.rect(px, 17, wd, 4, BRASS[3]).rect(px, 16, wd, 2, line).rect(px + 1, 18, 2, 3, line).rect(px + 1, 21, wd - 2, 1, STEEL[0])
    # 코
    one.oval(23, 17, 8, 7, INK).rect(25, 18, 3, 1, STEEL[2])
    # 염주처럼 목에 건 유과와 곶감
    for i in range(12):
        q = i / 11
        px, py = round(50 + q * 42), round(40 + math.sin(q * math.pi) * 13 - q * 3)
        one.oval(px - 3, py - 2, 6, 5, line).oval(px - 2, py - 2, 5, 4, [FOX[1], PAPER[2], ROSE[1]][i % 3]).rect(px - 1, py - 2, 2, 1, [FOX[2], IVORY[3], ROSE[2]][i % 3])
    # 고봉밥
    bw = like(one)
    bw.oval(5, 24, 18, 14, IVORY[3]).oval(14, 27, 9, 9, IVORY[1]).poly([(3, 33), (24, 33), (19, 41), (8, 41)], BRASS[1]).poly([(3, 33), (11, 33), (11, 41), (8, 41)], BRASS[2]).line([(3, 33), (24, 33)], BRASS[3])
    over(one, bw)
    paste_in(cv, one, cx - 72, foot - 75)


def feast(cv: Cv, cx: int, foot: int) -> None:
    """먼 제사상. 그림자의 앞을 가로지른다"""
    one = Cv(140, 40)
    ox, y0 = 70, 28
    one.poly([(ox - 58, y0), (ox + 58, y0), (ox + 62, y0 + 3), (ox - 62, y0 + 3)], LACQ[3]).rect(ox - 62, y0 + 3, 125, 3, LACQ[1]).line([(ox - 58, y0), (ox + 58, y0)], LACQ[4])
    for s in (-1, 1):
        one.rect(ox + s * 55 - 2, y0 + 6, 4, 6, LACQ[1])
    for dx, half, kinds, step in ((-46, 5, ("yugwa", "pink", "yugwa", "pink"), 4), (-26, 5, ("persimmon",) * 3, 3), (27, 5, ("mugwort", "rice", "mugwort"), 0), (46, 5, ("rice", "bean", "rice", "bean"), 0)):
        tower(one, ox + dx, y0 + 1, half, kinds, step, 3, None)
    fruits(one, ox - 9, y0 + 2, (2, 1), "apple", 5)
    fruits(one, ox + 9, y0 + 2, (2, 1), "pear", 5)
    stamp(cv, one, cx - ox, foot - 40)


def ground(cv: Cv) -> np.ndarray:
    """마른 잔디밭. 사람이 다녀 닳은 가운데는 조용하고 뒤쪽 끝은 안개에 잠긴다"""
    x, y = mesh(BW, BH)
    u, v, _ = ground_uv()
    seam = 101 + np.round(fbm(x, x * 0, 9, 9, 13401, 2) * 4)
    n = fbm(u, v, 24, 4, 13402, 3)
    side = np.clip(np.abs(x - 240) / 240, 0, 1) ** 2
    lev = 2.1 + (n - 0.5) * 2.4 - side * 1.0 - np.clip((y - 200) / 40, 0, 1) * 0.6
    lay(cv, clean(np.clip(np.floor(lev), 0, 3), 3), [TEAL[0], GRASS[2], GRASS[3], GRASS[4]], y >= seam)
    wear = 1.05 - ((x - 240) / 196) ** 2 - ((y - 176) / 48) ** 2 + (fbm(u, v, 18, 4, 13403, 3) - 0.5) * 0.8 + (fbm(x, y, 17, 4, 13405, 3) - 0.5) * 0.7
    # 산자락의 큰 봉분에서 마당까지 이어지는 상엿길
    t = np.clip((y - 100) / 40, 0, 1)
    wear = np.where(y < 140, np.maximum(wear, 0.9 - np.abs(x - 240) / (16 + 110 * t**1.8) + (n - 0.5) * 0.8), wear)
    lawn_ = fbm(u, v, 26, 3, 13404, 3)
    # 그늘진 풀에서 마당으로 한 단계 거쳐 밝아진다
    lay(cv, x * 0, [GRASS[3]], clean(((wear > 0.02) & (y >= seam)).astype(float), 3) > 0)
    m = clean(((wear > 0.20) & (y >= seam)).astype(float), 3) > 0
    lay(cv, clean((lawn_ > 0.33).astype(float) + (lawn_ > 0.62), 3), [GRASS[4], GRASS[5], PAPER[0]], m)
    return wear


def scatter(cv: Cv, wear: np.ndarray) -> None:
    """마른 풀포기와 떨어진 꽃잎"""
    r = rng(13420)
    yy = 106.0
    while yy < BH + 8:
        s = (yy - 60) / 45
        gap = 6 + s * 7
        xx = r.uniform(-gap, 0)
        while xx < BW:
            px, py = int(xx), int(yy + r.uniform(-1.6, 1.6) * s)
            q = wear[min(max(py, 0), BH - 1), min(max(px, 0), BW - 1)]
            if q < 0.15 and r.random() < 0.62:
                tuft(cv, px, py, 2.0 + s * r.uniform(1.2, 2.2), int(r.integers(1 << 20)), [WATER[0], TEAL[0], GRASS[2], GRASS[3], GRASS[4], GRASS[5]])
            elif q > 0.3 and r.random() < 0.62:
                # 닳은 마당에는 밝기가 비슷한 마른 잎만 흩어 조용히 둔다
                ln = 2 + round(s * r.uniform(0.7, 1.5))
                cv.line([(px, py), (px + ln, py - (px % 2))], [PAPER[0], PAPER[0], GRASS[4], DIRT[4]][int(r.integers(4))])
            xx += gap * r.uniform(0.6, 1.4)
        yy += 2.4 + s * 2.8


def big_tree(cv: Cv) -> None:
    """왼쪽 끝에 선 고목. 가지마다 까마귀가 앉았다"""
    one = Cv(BW, BH)
    limbs = [
        [(18, 92, 8), (34, 74, 6), (54, 62, 4.6), (74, 46, 3.2), (92, 42, 1.4)], [(56, 61, 3.4), (76, 64, 2.4), (92, 58, 1.2)], [(70, 50, 2.6), (78, 32, 1.8), (90, 22, 1.0)], [(38, 70, 3.6), (40, 50, 2.6), (52, 34, 1.8), (50, 20, 1.0)],
        [(12, 64, 6), (20, 44, 4.4), (16, 26, 3.2), (26, 12, 1.6)], [(18, 38, 2.6), (30, 28, 1.8), (36, 14, 1.0)], [(8, 70, 5), (-6, 52, 4)], [(14, 156, 7), (36, 168, 3.6), (48, 170, 1.6)], [(8, 160, 7), (-8, 170, 4)],
    ]
    for i, pts in enumerate(limbs):
        tube(one, pts, BARK[:5], 13501 + i, 1.2)
    tube(one, [(12, 168, 17), (10, 146, 12), (15, 122, 11), (10, 98, 11), (12, 78, 9), (10, 62, 7)], BARK, 13520, 1.6)
    x, y = mesh(BW, BH)
    g = fbm(x + np.sin(y * 0.07) * 8, y, 4, 30, 13521, 2)
    lay(one, x * 0, [HAIR[0]], alpha(one) & (y > 70) & (x < 30) & (g > 0.64))
    lay(one, x * 0, [TEAL[1]], alpha(one) & (y > 84) & (fbm(x, y, 7, 5, 13522, 2) - x * 0.004 > 0.63))
    over(cv, one)
    # 배경을 뒤집어 이으면 옹이구멍 둘이 눈처럼 보이므로 구멍 대신 새끼줄을 감는다
    braid(cv, [(-2, 104), (12, 107), (27, 103)], 2.4, twist=5)
    braid(cv, [(-2, 109), (12, 112), (27, 108)], 2.4, twist=5)
    for px, py, way in ((66, 34, -1), (80, 48, -1), (38, 8, -1), (20, 26, -1), (46, 48, -1)):
        crow(cv, px, py, way)


def big_pillar(cv: Cv) -> None:
    """오른쪽 끝에 선 높은 돌기둥. 멍석을 둘렀다"""
    one = Cv(BW, BH)
    x, y = mesh(BW, BH)
    cx = 456
    turned(one, cx, [(140, 19), (150, 22), (154, 22), (155, 25), (165, 25)], STONE, 13601, 0, 1.0)
    over(cv, one)
    one = like(cv)
    turned(one, cx, [(38, 11), (90, 13), (146, 15)], STONE, 13602, 0, 1.4)
    for px, c in ((cx + 5, STEEL[1]), (cx - 6, IVORY[2])):
        lay(one, x * 0, [c], alpha(one) & (np.round(px + (y - 40) * 0.012 * np.sign(px - cx)) == x))
    lay(one, x * 0, [TEAL[1]], alpha(one) & (fbm(x, y, 7, 7, 13603, 2) > 0.62))
    over(cv, one)
    one = like(cv)
    turned(one, cx, [(8, 1), (12, 5), (18, 9.6), (25, 10.6), (31, 7.4), (32, 13), (37, 13.6), (40, 10)], STONE, 13604, 0.2, 0.6)
    one.line([(cx - 1, 13), (cx - 6, 24), (cx - 4, 30)], STEEL[1]).line([(cx + 1, 13), (cx + 5, 24), (cx + 3, 30)], STEEL[0])
    over(cv, one)
    one = like(cv)
    m = (np.abs(x - cx) < 18.4 + np.sin(y * 0.3) * 0.6) & (y >= 62) & (y < 116)
    weave(one, m, 13610, -(x - cx) * 0.07 + 0.2, 6)
    lay(one, x * 0, [STRAW[5]], m & (y < 64))
    for i in range(cx - 18, cx + 19):
        one.rect(i, 116, 1, 1 + (i * 5) % 6, STRAW[2 + i % 3])
    over(cv, one)
    for yy in (74, 102):
        braid(cv, [(cx - 19, yy), (cx, yy + 4), (cx + 19, yy)], 2.4, twist=5)
    one = like(cv)
    one.line([(cx - 8, 78), (cx - 12, 92)], STRAW[4], 3).line([(cx - 5, 78), (cx - 4, 90)], STRAW[3], 3)
    over(cv, one)


def corner_reeds(cv: Cv, xs: Sequence[int], seed: int, high: float) -> None:
    """앞쪽 모서리의 억새. 화면 끝으로 갈수록 높다"""
    r = rng(seed)
    for k, rx in enumerate(xs):
        h = high * (0.55 + 0.45 * k / max(1, len(xs) - 1)) + r.uniform(-3, 3)
        for j in range(9):
            q = -1 + j / 4
            leaf(cv, rx + q * 3, 243, q * h * 0.5, h * (0.72 - abs(q) * 0.2) * r.uniform(0.8, 1.1), (GRASS[2], GRASS[4]) if j % 3 == 1 else (WATER[0], TEAL[0]))
        for off, tall in ((-2, 0.85), (4, 1.0))[k % 2:]:
            top = 243 - h * tall * 0.85
            cv.line([(rx, 243), (rx + off, round(top))], DIRT[2])
            ear(cv, rx + off, top, round(h * 0.36), r.uniform(0.0, 0.3), (ROCK[4], PAPER[2], IVORY[3]))


def bg() -> Cv:
    cv = Cv(BW, BH)
    x, y = mesh(BW, BH)
    i = np.arange(BW, dtype=float)
    off = np.abs(i - 240)
    sky(cv)
    # 먼 산과 불 꺼진 절
    l0 = 60 - 10 * np.sin(i * 0.021 + 0.6) - 5 * np.sin(i * 0.05)
    temple(cv, 376, 56)
    hillside(cv, l0, [WATER[1], WATER[1], WATER[1], WATER[2], WATER[2], WATER[3]], 13310, 112)
    tombs_on(cv, l0, [(q, 11 + q % 4, 9 + q % 3) for q in (8, 34, 62, 90, 118, 146, 322, 346, 406, 432, 460)], FARTHEST, 13320, WATER[1])
    fog(cv, 70, 15, 13, 13330, (WATER[3], WATER[4], WATER[2]))
    l1 = 84 - np.clip(off - 60, 0, 200) * 0.05 - 4 * np.sin(i * 0.036 + 2)
    hillside(cv, l1, [WATER[0], WATER[1], TEAL[0], TEAL[1], TEAL[1], TEAL[2]], 13340, 116)
    tombs_on(cv, l1, [(q, 18 + q % 5, 17 + q % 4) for q in (20, 66, 106, 146, 330, 366, 408, 452)], FAR, 13350, WATER[0], 4)
    fog(cv, 91, 18, 17, 13360, (TEAL[2], TEAL[3], TEAL[1]))
    # 그림자를 비추는 큰 도깨비불
    n = fbm(x, y, 40, 6, 13370, 3) - 0.5
    halo = np.hypot((x - 240) / 98, (y - 52) / 45) + n * 0.34
    lay(cv, clean((halo < 0.80).astype(float) + (halo < 0.62), 3), [WATER[2], WATER[3], FOXF[2]], clean(((halo < 0.97) & (y > 4) & (y < 100)).astype(float), 3) > 0)
    return finish(cv)


def finish(cv: Cv) -> Cv:
    x, y = mesh(BW, BH)
    guest(cv, 240, 82)
    barrow(cv, 240, 113, 100, 30, 13380, 7, sag=11, size=1.5, bias=0.2, line=WATER[0])
    feast(cv, 240, 92)
    wear = ground(cv)
    fog(cv, 103, 16, 11, 13390, (TEAL[2], TEAL[3], TEAL[1]), 1.0)
    for px in (146, 328):
        far_stele(cv, px, 111, 20)
    # 가까운 봉분
    for k, (cx, foot, rx, tall) in enumerate(((104, 124, 34, 34), (378, 123, 34, 32), (60, 140, 32, 32), (418, 142, 30, 30))):
        barrow(cv, cx, foot, rx, tall, 13700 + k, 6 + k // 2, size=1.4, side=1 if cx < 240 else -1)
    scatter(cv, wear)
    # 산자락을 따라 줄지어 뜬 도깨비불
    lights = [(28, 66, 6), (58, 62, 7), (92, 66, 7), (124, 74, 8), (152, 84, 9), (328, 84, 9), (354, 72, 8), (388, 66, 7), (420, 62, 7)]
    glow = np.zeros((BH, BW), bool)
    for lx, ly, s in lights:
        glow |= np.hypot(x - lx, y - ly + s * 0.6) < s * 1.5
    brighten(cv, glow)
    for k, (lx, ly, s) in enumerate(lights):
        will(cv, lx, ly, s, s * 1.6, k % 3)
    big_tree(cv)
    big_pillar(cv)
    # 앞쪽 모서리
    for one, px, py in ((wisp(1), 74, 164), (wisp(2), 408, 172), (altar(), 34, 210)):
        paste_in(cv, one, px - one.w // 2, py - one.h + 1)
    empties(cv, 416, 204)
    liquor(cv, 438, 208)
    corner_reeds(cv, (62, 46, 30, 14, 0), 13801, 40)
    corner_reeds(cv, (420, 436, 452, 468, 480), 13802, 38)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
WAY = {(5, 6), (5, 7), (5, 8), (6, 8), (6, 9), (5, 9), (6, 6), (6, 7), (6, 10), (6, 11), (6, 12), (5, 10), (5, 11), (5, 12)} | {(i, j) for i in range(7, 15) for j in (6, 9)} | {(13, 7), (13, 8), (14, 7), (14, 8), (14, 10), (14, 11), (14, 12)}


def cell(name: str, i: int, j: int, fw: int, fh: int) -> Image.Image:
    return Image.open(OUT / name).convert("RGBA").crop((i * fw, j * fh, (i + 1) * fw, (j + 1) * fh))


def mob(k: int) -> Image.Image:
    # 이 사냥터의 몹이 아직 없으면 있는 몹을 세운다
    name = f"mobs_{ID}.png" if (OUT / f"mobs_{ID}.png").exists() else "mobs_granary.png"
    return cell(name, 0, k % 4, 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리"""
    who = "laughing" if (SHEETS / "boss_laughing.json").exists() else "hornking"
    box = json.loads((SHEETS / f"boss_{who}.json").read_text(encoding="utf-8"))
    return cell(f"boss_{who}.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(13900)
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
        ("seat", 11, 3), ("pillar", 6, 2), ("pillar", 15, 5), ("wisp0", 7, 3), ("wisp1", 16, 6), ("tree", 4, 5), ("stele", 15, 9), ("altar", 4, 7), ("mound", 14, 7),
        ("mound", 12, 9), ("stele", 8, 9), ("wisp2", 4, 9), ("altar", 13, 10), ("wisp0", 8, 10))]
    things.append((chest(False).im, 11, 7))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 5), (9, 7), (6, 6), (7, 8)))]
    things += [(mob(k), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (15, 10), (12, 8), (4, 8)))]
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
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 길, 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 9), rng(13950)
    for j in range(9):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 11 else f"{ID}_path{r.integers(4)}" if i < 16 else f"{ID}_top{r.integers(2)}"], i * T, j * T)
    return cv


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
PROP_SIZES = {"mound": (68, 50), "stele": (44, 58), "altar": (62, 46), "wisp0": (28, 42), "wisp1": (28, 42), "wisp2": (28, 42), "tree": (76, 88), "pillar": (28, 66), "seat": SEAT}


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=GRASS[4])
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_seat.png", 3)
        preview(back.im, out / "bg.png", 3)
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
