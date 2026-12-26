"""매미 골(cicadavale)의 타일, 소품, 전투 배경을 그린다. 한여름 밤 소리판이 벌어진 느티나무 숲. 짙은 초록, 노란 등불, 보라 나팔꽃.

실행: python3 tools/art/place_cicadavale.py [미리보기 폴더]
- 출력: public/assets/의 tiles_cicadavale·props_cicadavale(png)와 bg_cicadavale.png, tools/art/sheets/의 json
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

from pix import INK, PAL, SHEETS, Cv, atlas, preview, save
from place_ginsengvale import ball, firefly, wood
from place_spiderwood import gather, limb, over, put, rim, sagged, scatter, within
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, foliage, ground_uv, ink, lay, lumps, mesh, paste_in, peaks, rng

ID = "cicadavale"
LEAF, HEAL, TEAL, WATER, NIGHT = PAL["leaf"], PAL["heal"], PAL["teal"], PAL["water"], PAL["night"]
PURPLE, BLUE, ROSE, IVORY, PAPER = PAL["purple"], PAL["blue"], PAL["rose"], PAL["ivory"], PAL["paper"]
HAIR, ROCK, DIRT, LACQ, RED = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["lacquer"], PAL["red"]
BRASS, FIRE, FOX, STEEL = PAL["brass"], PAL["fire"], PAL["fox"], PAL["steel"]
GLOW, WHITE = PAL["glow"][0], PAL["mono"][2]

# 어두운 색에서 밝은 색 순서
BARK = [PURPLE[0], HAIR[1], HAIR[2], ROCK[4], ROCK[5]]
EMER = [LEAF[0], HEAL[0], HEAL[0], HEAL[1], HEAL[2]]
VINE = (LEAF[0], HEAL[0], HEAL[1], HEAL[2])
VIOLET = [PURPLE[1], PURPLE[2], PURPLE[3], PURPLE[4]]
INDIGO = [BLUE[1], BLUE[2], BLUE[3], BLUE[4]]
SHELL = [FOX[0], FOX[1], FOX[2], FOX[3], FIRE[4]]
WOOD = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
STRAW = [DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
SKIN = [PAPER[0], PAPER[1], PAPER[2], PAPER[3], IVORY[3]]


# ---------------------------------------------------------------- 붓. 나팔꽃과 덩굴

def glory(cv: Cv, cx: float, cy: float, r: float, way: float = 90, open_: float = 0.8, ramp: Sequence[str] = VIOLET, tube: float = 0.0,
          edge: str | None = INK, full: bool = True, lit: float = 0.0, turn: float = 0.0) -> None:
    """나팔꽃 한 송이. way(도)는 나팔이 향하는 쪽, open_은 그쪽으로 눌린 정도(1이면 정면), tube는 뒤로 뻗은 대롱의 길이"""
    one = Cv(cv.w, cv.h)
    x, y = mesh(cv.w, cv.h)
    c, s = math.cos(math.radians(way)), math.sin(math.radians(way))
    u, v = (x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c
    if tube:
        # 대롱은 꽃받침에서 나팔로 넓어진다
        t = np.clip((u + tube) / tube, 0, 1)
        half = r * (0.13 + 0.72 * t**2.6)
        m = (u >= -tube) & (u <= 0) & (np.abs(v) <= half)
        side = v / np.maximum(half, 0.5) * (1 if c > 0 else -1)
        lev = 2.3 - side * 1.5 + (t < 0.55) * 0.5
        lay(one, np.clip(np.floor(lev), 0, 3), ramp, m)
        lay(one, np.clip(np.floor(1.6 - side * 1.2), 0, 2), [IVORY[1], PURPLE[4], WHITE], m & (t < 0.5))
        lay(one, np.clip(np.floor(1.5 - side), 0, 2), VINE[1:], m & (t < 0.2))
    a = np.arctan2(v, u / open_)
    d = np.hypot(u / open_, v) / (r * (1 + 0.07 * np.cos(5 * (a - turn))))
    m = d <= 1
    # 다섯 갈래의 밝은 별무늬는 밖으로 갈수록 가늘어진다
    ray = np.abs((a - turn + math.pi / 5) % (2 * math.pi / 5) - math.pi / 5) * d * r
    light = -((x - cx) * 0.6 + (y - cy) * 0.8) / r
    lev = 1.55 + light * 0.75 + lit
    lev = np.where(d > 0.80, lev + 0.8, lev)
    lev = np.where((ray < max(0.55, r * 0.13 * 1.0) * (1.25 - d * 0.7)) & (d < 0.9), 3, lev)
    lay(one, np.clip(np.floor(lev), 0, 3), ramp, m)
    core = np.hypot((u + r * (1 - open_) * 0.25) / open_, v) / r
    if r >= 14:
        # 큰 꽃은 대롱 속으로 깊어지는 그늘과 도톰한 가장자리가 보인다
        lay(one, np.clip(np.floor(1.2 - light * 1.3), 0, 1), [ramp[1], ramp[0]], (core < 0.52) & (core >= 0.36) & (light < 0.2))
        lay(one, x * 0, [ramp[1]], m & (np.abs(d - 0.86) < 0.022))
        lay(one, x * 0, [ramp[3]], m & (d > 0.90) & (light > -0.3))
    if r >= 3:
        lay(one, x * 0, [WHITE], core < 0.36)
        lay(one, x * 0, [FIRE[4]], core < 0.24)
    if r >= 7:
        lay(one, x * 0, [BRASS[3]], core < 0.16)
        lay(one, x * 0, [BRASS[1]], (core < 0.16) & (y > cy + 0.4))
    if edge:
        over(cv, one, edge, full)
    else:
        cv.paste(one, 0, 0)


# 심장 모양 잎. l 밝은 면, m 보통, d 그늘, v 잎맥
HEARTS = [["ll.mm", "llvmm", ".lmd.", "..d.."], [".ll.mm.", "lllvmmd", "llvmmmd", ".lvmdd.", "..mdd..", "...d..."], ["ll..", "lmm.", "lmmd", ".mdd"], ["..mm", ".lmd", "llmd", "lmd."], ["l.m", "lmd", ".d."]]


def heart(cv: Cv, x: int, y: int, k: int, ramp: Sequence[str] = VINE, edge: str | None = None) -> None:
    one = Cv(7, 6).grid(0, 0, HEARTS[k % len(HEARTS)], {"l": ramp[3], "m": ramp[2], "d": ramp[1], "v": ramp[1]})
    if edge:
        put(cv, one, x, y, edge)
    else:
        paste_in(cv, one, x, y)


def vine(cv: Cv, pts: Sequence[tuple[float, float]], seed: int, step: int = 6, ramp: Sequence[str] = VINE, edge: str | None = LEAF[0], big: bool = False) -> None:
    """덩굴 한 줄기. step 픽셀마다 심장 잎이 좌우로 번갈아 난다"""
    r = rng(seed)
    line = smooth([(a, b, 1) for a, b in pts], 10)
    cv.line([(round(a) + 1, round(b)) for a, b, _ in line], ramp[1])
    cv.line([(round(a), round(b)) for a, b, _ in line], ramp[2])
    run, k = 0.0, 0
    for (ax, ay, _), (bx, by, _) in zip(line, line[1:]):
        run += math.hypot(bx - ax, by - ay)
        if run >= step:
            run, k = 0.0, k + 1
            kind = 1 if big and k % 2 else (0, 2, 3)[int(r.integers(3))]
            heart(cv, round(bx) - (5 if k % 2 else 0) + int(r.integers(-1, 2)), round(by) - 2, kind, ramp, edge)


def husk_mark(cv: Cv, x: int, y: int, edge: str | None = INK) -> None:
    """줄기에 붙은 작은 매미 허물. 등이 갈라졌다"""
    one = Cv(8, 9).grid(0, 0, ["..hhhh..", ".whooow.", "l.hkko.l", ".lhkkol.", "..okkm..", "l.hoom.l", ".l.om.l.", "..homm..", "...om..."],
                        {"h": FOX[3], "o": FOX[2], "m": FOX[1], "k": INK, "w": FIRE[4], "l": FOX[1]})
    put(cv, one, x, y, edge)


def note(cv: Cv, x: int, y: int, c: str = BRASS[3], edge: str | None = None) -> None:
    put(cv, Cv(5, 6).grid(0, 0, ["..cc.", "..c.c", "..c..", "ccc..", "ccc..", "....."], {"c": c}), x, y, edge)


def paper_lamp(cv: Cv, x: int, y: int, r: float, edge: str = INK, cap: str = RED[1]) -> None:
    """둥근 종이등. (x, y)는 매단 자리"""
    one = Cv(cv.w, cv.h)
    q, p = mesh(cv.w, cv.h)
    cy = y + 1 + r
    nx, ny = (q - x) / (r + 0.35), (p - cy) / (r * 0.95 + 0.35)
    m = np.hypot(nx, ny) <= 1
    lev = 3.7 - np.hypot(nx + 0.2, ny + 0.1) * 2.6
    lay(one, np.clip(np.floor(lev), 0, 3), [FIRE[2], FIRE[3], FIRE[4], WHITE if r > 3 else FIRE[4]], m)
    if r >= 4:
        for j in range(-round(r) + 2, round(r) - 1, 3):
            for i in range(-round(r), round(r) + 1):
                if m[min(cv.h - 1, max(0, round(cy + j))), min(cv.w - 1, max(0, x + i))] and (i + j) % 2:
                    one.px(x + i, round(cy + j), FIRE[3] if abs(i) < r * 0.5 else FIRE[2])
    w = max(1, round(r * 0.45))
    one.rect(x - w, y, w * 2 + 1, 1, cap).rect(x - w, round(cy + r), w * 2 + 1, 1, cap)
    one.rect(x, round(cy + r) + 1, 1, max(1, round(r * 0.6)), RED[2])
    over(cv, one, edge, True)


# ---------------------------------------------------------------- 타일

# 짧은 풀. l 이슬 맺힌 끝, m 잎, d 뿌리
SPRIGS = [["l..", "ml.", ".md"], ["..l", ".lm", "dm."], ["l.l", "mlm", ".d."], [".l", "lm", "d."], ["l..l", "ml.m", ".md."]]


def floor(var: int, plain: bool = False) -> Cv:
    """이슬 맺힌 짧은 풀. 한 가지 초록이 넓게 깔리고 그늘진 결과 풀포기만 드문드문 섞인다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, LEAF[2])
    r = rng(9100, var)
    # 그늘진 결은 줄마다 좌우로 어긋난다. 둥글게 뭉치면 점박이 무늬로 보인다
    for k, (x, y) in enumerate(scatter(9110 + var, 6, 6.0, 0.6)):
        w, h = int(r.integers(5, 10)), int(r.integers(1, 4))
        for j in range(h):
            b = max(3, w - int(r.integers(0, 4)))
            a = x + int(r.integers(-3, 4))
            for i in range(b):
                cv.px((a + i) % T, (y + j) % T, HEAL[0])
    # 풀포기는 칸 안에서 끝난다
    for k, (x, y) in enumerate(scatter(9130 + var, 6 if not plain else 3, 6.4, 0.9)):
        x, y = min(x, T - 4), min(y, T - 4)
        cv.grid(x, y, SPRIGS[(k + var) % 5], {"l": HEAL[1], "m": HEAL[1] if k % 2 else HEAL[0], "d": HEAL[0]})
        if k == var and not plain:
            cv.px(x + (1 if (k + var) % 5 == 3 else 0 if (k + var) % 5 != 1 else 2), y, TEAL[3])
    if var in (1, 4) and not plain:
        x, y = scatter(9150 + var, 1, 9)[0]
        cv.rect(min(x, T - 3), min(y, T - 2), 2, 1, PURPLE[2])
    return cv


def extra(var: int) -> Cv:
    cv = floor(var * 2, plain=True)
    if var == 0:
        # 풀 위에 떨어진 매미 허물. 등이 갈라졌다
        cv.oval(5, 17, 13, 4, LEAF[0])
        # 다리는 외곽선 없이 가늘게 뻗어야 몸과 뭉치지 않는다
        for way in (-1, 1):
            for pts in ([(4, 7), (7, 5), (7, 2)], [(4, 10), (8, 11), (9, 13)], [(3, 12), (6, 15), (7, 18)]):
                cv.line([(11 + way * a, b + 1) for a, b in pts], LEAF[0]).line([(11 + way * a, b) for a, b in pts], FOX[2])
        # 위에서 본 모습이라야 새우로 보이지 않는다. 양옆의 둥근 눈과 등의 갈라진 틈이 매미 허물의 표
        put(cv, Cv(11, 16).grid(0, 0, [
            "...hhhoo...", ".whhhhooow.", "wwdhhkoodww", "wwdhhkoodww", ".ddhkkood..", "..hhkkkoo..", ".hhhkkkoom.", ".hhhkkkoom.", ".hhhhkooom.", "..hhhkoom..", "..mmmmmmm..", "..hhhooom..", "...mmmmm...", "...hhoom...", "....mmm....", "....ho....."],
            {"h": FOX[3], "o": FOX[2], "m": FOX[1], "d": FOX[0], "k": INK, "w": FIRE[4]}), 6, 3, INK)
        return cv
    # 떨어진 나팔꽃 한 송이와 꽃잎
    glory(cv, 9, 10, 4.2, 40, 0.8, VIOLET, edge=LEAF[0])
    for x, y, c, d in ((17, 6, PURPLE[3], PURPLE[2]), (16, 15, PURPLE[3], PURPLE[2]), (4, 18, PURPLE[2], PURPLE[1]), (20, 11, PURPLE[2], PURPLE[1])):
        cv.rect(x, y, 3, 1, c).rect(x, y + 1, 2, 1, d).px(x, y, PURPLE[4])
    return cv


# 둥근 느티나무 잎. l 밝은 면, d 그늘
ROUND = [[".ll.", "llld", "lldd", ".dd."], [".ll", "lld", ".dd"], [".lll.", "lllld", "lllld", ".lddd"], ["ll", "ld"]]


def coin(cv: Cv, x: int, y: int, k: int, lit: str, dim: str, wrap: bool = False) -> None:
    for j, row in enumerate(ROUND[k % len(ROUND)]):
        for i, ch in enumerate(row):
            if ch != ".":
                px, py = x + i, y + j
                cv.px(px % cv.w if wrap else px, py % cv.h if wrap else py, lit if ch == "l" else dim)


def wall_top(var: int) -> Cv:
    """위에서 내려다본 둥근 잎 지붕. 잎 틈은 보랏빛 어둠이다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, PURPLE[0])
    # 아래 겹의 잎이 바탕을 거의 덮어야 흙바닥이 아니라 우거진 지붕으로 보인다
    for k, (x, y) in enumerate(scatter(9200 + var, 52, 2.3, 0.9)):
        coin(cv, x, y, (0, 2)[k % 2], LEAF[0], LEAF[0], True)
    for k, (x, y) in enumerate(scatter(9210 + var, 15, 4.6, 0.9)):
        coin(cv, x, y, (0, 2, 1)[k % 3], LEAF[0], WATER[0], True)
        # 잎마다 왼쪽 위만 살짝 밝다
        cv.dots([((x + a) % T, (y + b) % T) for a, b in ((1, 0), (2, 0), (0, 1), (1, 1))[: 4 - k % 3]], LEAF[1])
    return cv


def wall_column(var: int) -> tuple[Cv, Cv]:
    """벽 두 칸(24x48). 나팔꽃 덩굴이 감은 느티나무. 24줄에서는 모든 번호의 줄기 자리와 굵기가 같다"""
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    r = rng(9310, var)
    cv.rect(0, 0, T, h, PURPLE[0])
    # 나무 사이의 어둠에 비치는 먼 줄기
    for ox in (0, T):
        lay(cv, x * 0, [WATER[0]], np.abs(x - ox + 0.5) < 1.6)
    dn = (0.6, -0.5, 0.3)[var]
    head = ([(9.8, -4, 6.2), (10.6, 8, 7.0), (12, 18, 8.4)], [(12.2, -4, 9.0), (12, 10, 9.2), (12, 19, 9.0)], [(17.4, -4, 4.0), (16.8, 7, 4.6), (13.4, 17, 7.6)])[var]
    trunk = Cv(T, h)
    if var == 2:
        wood(trunk, [(4.0, -4, 3.2), (5.6, 7, 3.8), (9.2, 18, 6.4), (11, 24, 6)], BARK, 9322, 0.9, 0.3, mramp=EMER, bend=4)
    wood(trunk, head + [(12, 24, 8.8), (12, 28, 8.8), (12 + dn, 38, 9.2), (12 + dn, 52, 11)], BARK, 9320 + var, 0.9, 0.3, mramp=EMER, bend=4)
    over(cv, trunk, INK, True)
    for k, pts in enumerate(([(8, 29, 0.8), (6, 37, 2.0), (3, 46, 2.8)], [(16, 29, 0.8), (18.6, 38, 2.0), (21.4, 46, 2.6)], [(12 + dn, 31, 0.8), (12 + dn * 3, 40, 2.0), (12 + dn * 6, 47, 3.0)])):
        wood(cv, pts, BARK, 9330 + var * 5 + k, 0.8, 0.3, mramp=EMER)
    if var == 0:
        vine(cv, [(3, 24), (9, 19), (16, 15), (19, 9), (15, 4)], 9340, 5)
        glory(cv, 8.5, 16.5, 4.6, 110, 0.9)
        glory(cv, 17.5, 9.5, 3.4, 60, 0.85, INDIGO, turn=0.6)
        vine(cv, [(4, 44), (12, 38), (19, 33)], 9341, 5)
        glory(cv, 16.5, 36.5, 4.0, 60, 0.9, turn=0.3)
    elif var == 1:
        # 줄지어 기어오르다 벗어 놓은 허물 셋
        for a, b in ((14, 5), (8, 10), (2, 15)):
            husk_mark(cv, a, b)
        vine(cv, [(20, 45), (14, 39), (6, 36), (3, 31)], 9342, 5)
        glory(cv, 6.5, 36.5, 3.6, 120, 0.9, INDIGO)
    else:
        vine(cv, [(20, 24), (15, 20), (8, 19), (4, 12)], 9343, 5)
        # 갈라진 줄기 사이에 건 종이등
        cv.rect(11, 0, 1, 7, RED[1])
        paper_lamp(cv, 11, 6, 3.6)
        glory(cv, 18.5, 18.5, 3.6, 60, 0.9, turn=0.4)
        vine(cv, [(20, 44), (12, 41), (5, 36)], 9344, 5)
        glory(cv, 6.5, 37.5, 4.2, 120, 0.9)
    # 머리 위로 늘어진 둥근 잎. 양 끝 높이는 모든 번호가 같다
    lip = np.interp(np.arange(T), [0, 5, 9, 14, 19, T], [(5, 7, 6, 4, 6, 5), (5, 5, 3, 3, 3, 5), (5, 6, 3, 3, 6, 5)][var])
    for i in range(T):
        cv.rect(i, 0, 1, int(lip[i]), LEAF[0]).px(i, int(lip[i]), INK)
    for k, a in enumerate((-2, 2, 6, 10, 14, 18, 22)):
        same = a in (-2, 22)
        coin(cv, a, int(lip[min(max(a + 2, 0), T - 1)]) - 3, 0 if same else k + var, HEAL[1], HEAL[0])
    for k, a in enumerate((0, 5, 10, 15, 20)):
        coin(cv, a, int(lip[a]) // 2 - 2 + int(r.integers(-1, 1)), k + var + 1, HEAL[0], WATER[0])
    # 발치의 풀. 맨 아랫줄은 바닥의 초록으로 풀린다
    foot = np.interp(np.arange(T), np.linspace(0, T, 7), [44] + [int(v) for v in r.integers(42, 46, 5)] + [44])
    for i in range(T):
        b = int(round(foot[i])) + (i * 7 + var) % 3 % 2
        cv.px(i, b - 1, INK).rect(i, b, 1, h - b, HEAL[0]).px(i, b, HEAL[2] if (i * 5 + var) % 7 < 3 else HEAL[1])
        cv.px(i, 47, (LEAF[2], HEAL[0], LEAF[2], LEAF[2])[(i * 5 + var) % 7 % 4])
    if var == 0:
        glory(cv, 4.5, 43, 2.6, 90, 0.9)
    elif var == 2:
        glory(cv, 18.5, 43, 2.6, 90, 0.9, INDIGO)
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

def turf(cv: Cv, cx: float, cy: float, rx: float, ry: float, seed: int) -> None:
    """소품의 발치를 덮은 풀"""
    g = rng(seed)
    one = Cv(cv.w, cv.h)
    foot = min(cv.h - 2, round(cy + ry * 0.7))
    n = max(4, round(rx * 0.9))
    one.oval(round(cx - rx), round(foot - ry), round(rx * 2), round(ry) + 1, HEAL[0])
    for k in range(-n, n + 1):
        t = k / n
        a, high = cx + t * rx * 0.96, (ry + 3.0) * (1 - abs(t) * 0.5) * g.uniform(0.5, 1.2)
        b = foot - ry * 0.7 * (1 - t * t) * g.uniform(0, 1)
        for s in range(round(high)):
            c = LEAF[1] if s == 0 else HEAL[0] if s < high - 3 else HEAL[2] if t < 0.1 and k % 3 == 0 else HEAL[1]
            one.px(round(a + t * s * 0.8), round(b - s), c)
    over(cv, one)


def husk() -> Cv:
    """부러진 나무 그루에 매달린 커다란 매미 허물. 등이 갈라지고 속이 비었다"""
    cv = Cv(38, 52)
    wood(cv, [(28, 48, 8.4), (27, 36, 6.6), (27.4, 20, 6.4), (27, 8, 6.0)], BARK, 9400, 1.0, 0.3, mramp=EMER)
    # 부러진 끝
    one = Cv(38, 52)
    one.poly([(20, 10), (22, 4), (24, 7), (27, 2), (30, 7), (32, 4), (34, 10), (27, 12)], PAPER[1])
    one.line([(22, 5), (22, 9)], PAPER[3]).line([(27, 3), (27, 9)], PAPER[3]).line([(31, 6), (31, 10)], DIRT[3]).line([(24, 8), (24, 11)], DIRT[3])
    over(cv, one)
    heart(cv, 30, 36, 1, VINE, INK)
    heart(cv, 31, 29, 0, VINE, INK)
    x, y = mesh(38, 52)
    # 옆모습. 뒤쪽 다리부터 그린다
    for pts, wide in (([(14, 28), (20, 29), (24, 34)], 1), ([(14, 33), (19, 36), (23, 41)], 1)):
        one = Cv(38, 52)
        one.line(pts, SHELL[1], 2).line(pts, SHELL[2], 1)
        over(cv, one, INK, True)
    # 마디 진 배. 아래로 갈수록 가늘고 줄기 쪽으로 굽었다
    one = Cv(38, 52)
    t = np.clip((y - 24) / 19, 0, 1)
    c, half = 9.4 + t**2 * 4.2, 7.0 * np.clip(1 - t**2.6, 0, 1) ** 0.6 * (1 - 0.14 * t)
    s = (x - c) / np.maximum(half, 0.5)
    m = (np.abs(s) <= 1) & (y >= 24) & (y <= 43)
    band = (y - 24 + s * 1.6 + s**2 * 1.2) % 3.6
    lay(one, np.clip(np.floor(3.7 - s * 1.5 - (band < 1.0) * 1.6 + (band > 2.8) * 0.6), 0, 4), SHELL, m)
    over(cv, one, INK, True)
    # 굽은 등과 머리
    one = Cv(38, 52)
    ball(one, 10.6, 19.6, 8.4, 8.6, SHELL, 0.06)
    over(cv, one, INK, True)
    one = Cv(38, 52)
    ball(one, 16.6, 12.4, 5.2, 4.8, SHELL, 0.05)
    over(cv, one, INK, True)
    one = Cv(38, 52)
    ball(one, 18.4, 10.4, 2.8, 2.8, [FOX[1], FOX[3], FIRE[4], WHITE], 0.12)
    over(cv, one, INK, True)
    # 등이 갈라진 자리. 턱이 밝고 속은 비었으며 흰 실이 남았다
    one = Cv(38, 52)
    one.poly([(12, 9), (13, 13), (9, 20), (6, 27), (3, 24), (4, 16), (8, 11)], FIRE[4])
    one.poly([(11, 11), (11, 13), (8, 19), (5, 25), (4, 22), (5, 16), (8, 12)], INK)
    one.line([(6, 16), (9, 17)], IVORY[3]).line([(5, 20), (7, 21)], IVORY[2])
    over(cv, one, SHELL[1])
    # 접힌 날개 자리
    one = Cv(38, 52)
    one.poly([(12, 20), (16, 21), (17, 28), (14, 33), (11, 26)], SHELL[3]).line([(16, 22), (16, 28), (14, 32)], SHELL[1]).line([(13, 22), (14, 29)], SHELL[2])
    over(cv, one, SHELL[0], True)
    # 줄기를 움켜쥔 갈고리 앞발
    one = Cv(38, 52)
    one.line([(15, 19), (20, 21), (24, 16)], SHELL[1], 3).line([(15, 18), (20, 20), (24, 15)], SHELL[3], 1).line([(24, 16), (28, 16), (30, 20)], SHELL[2], 2).px(30, 21, SHELL[1])
    over(cv, one, INK, True)
    turf(cv, 22, 48, 14, 3, 9405)
    return ink(cv)


def taeguk(cv: Cv, cx: float, cy: float, r: float, squash: float = 1.0) -> None:
    """북 가운데의 삼태극"""
    x, y = mesh(cv.w, cv.h)
    u, v = (x - cx) / squash, y - cy
    d = np.hypot(u, v)
    a = (np.arctan2(v, u) + d / r * 2.0) % (2 * math.pi)
    lay(cv, np.floor(a / (2 * math.pi / 3)), [RED[2], BLUE[2], BRASS[2]], d <= r)


def barrel(cv: Cv, x0: float, x1: float, cy: float, ry: float, rx: float, seed: int) -> None:
    """옆으로 누인 소리북. 왼쪽 가죽이 보인다"""
    x, y = mesh(cv.w, cv.h)
    one = Cv(cv.w, cv.h)
    t = np.clip((x - x0) / (x1 - x0), 0, 1)
    half = ry * (1 + 0.10 * np.sin(t * math.pi))
    v = (y - cy) / half
    right = x0 + (x1 - x0) + rx * np.sqrt(np.clip(1 - v**2, 0, 1)) * 0.75
    m = (np.abs(v) <= 1) & (x >= x0) & (x <= right)
    n = fbm(x, y, 7, 1.6, seed, 2) - 0.5
    lay(one, clean(np.clip(np.floor(2.9 - np.abs(v + 0.45) * 2.4 + n * 1.2), 0, 4)), LACQ, m)
    # 가죽을 문 테와 놋쇠 못
    bow = rx * np.sqrt(np.clip(1 - v**2, 0, 1))
    for off in (2.2, x1 - x0 - 2.0):
        near = np.abs(x - x0 - off - bow * 0.75) < 1.7
        lay(one, np.clip(np.floor(3.4 - np.abs(v + 0.4) * 2.2), 0, 4), SKIN, m & near)
        for k in range(-3, 4):
            b = cy + math.sin(k * 0.40) * ry * 0.95
            a = x0 + off + rx * 0.75 * math.sqrt(max(0, 1 - ((b - cy) / ry) ** 2))
            if m[min(cv.h - 1, round(b)), min(cv.w - 1, round(a))]:
                one.px(round(a), round(b), BRASS[0])
    over(cv, one, INK, True)
    one = Cv(cv.w, cv.h)
    d = np.hypot((x - x0) / rx, (y - cy) / ry)
    lay(one, np.clip(np.floor(4.9 - ((x - x0) / rx + (y - cy) / ry + 1.2) * 0.9), 1, 4), SKIN, d <= 1)
    lay(one, x * 0, [PAPER[1]], (d <= 1) & (d > 0.86))
    taeguk(one, x0, cy, ry * 0.46, rx / ry)
    over(cv, one, INK, True)


def stick(cv: Cv, a: tuple[int, int], b: tuple[int, int]) -> None:
    """북채. b 끝에 붉은 술이 달렸다"""
    one = Cv(cv.w, cv.h)
    one.line([a, b], PAPER[2], 2).line([(a[0], a[1] + 1), (b[0], b[1] + 1)], DIRT[2])
    one.rect(b[0], b[1] + 1, 2, 5, RED[2]).px(b[0] + 1, b[1] + 4, RED[1]).px(b[0], b[1] + 1, BRASS[2])
    over(cv, one, INK, True)


def drum() -> Cv:
    """틀에 뉘어 놓은 소리북과 북채"""
    cv = Cv(42, 38)
    # 북을 괴는 틀. 앞뒤 가로대의 양 끝이 위로 들렸다
    wood(cv, [(4, 27, 1.8), (9, 31, 2.0), (31, 31, 2.0), (37, 27, 1.8)], LACQ, 9410, 0.3)
    barrel(cv, 14, 29, 15, 13, 7.6, 9412)
    wood(cv, [(3, 29, 2.0), (8, 33, 2.2), (32, 33, 2.2), (38, 29, 2.0)], LACQ, 9415, 0.3)
    stick(cv, (23, 29), (36, 14))
    turf(cv, 6, 35, 4.4, 2, 9416)
    turf(cv, 35, 35, 4.4, 2, 9417)
    return ink(cv)


def glories(k: int) -> Cv:
    """대나무 대를 감고 오른 큰 나팔꽃. 소리를 낼 때마다 나팔이 커진다"""
    cv = Cv(42, 50)
    pole = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
    wood(cv, [(22, 46, 1.5), (23, 24, 1.3), (22, 3, 1.1)], pole, 9420, 0.2)
    for b in (10, 20, 30, 39):
        cv.rect(21, b, 4, 1, DIRT[2])
    vine(cv, [(14, 46), (24, 42), (26, 36), (20, 31), (19, 25), (26, 20), (25, 13), (20, 8), (24, 3)], 9421, 7, big=True, edge=INK)
    grow = k * 1.2
    # 아직 오므린 봉오리
    one = Cv(42, 50)
    one.poly([(28, 6), (31, 2), (33, 2), (31, 8), (29, 10)], PURPLE[2]).line([(29, 7), (32, 3)], PURPLE[4]).line([(28, 9), (26, 11)], HEAL[1])
    over(cv, one, INK, True)
    glory(cv, 30, 33.5, 6.6 + grow * 0.6, 35, 0.66, INDIGO, tube=9, turn=0.5)
    glory(cv, 11.5, 21, 9.0 + grow, 205, 0.62, VIOLET, tube=15, lit=k * 0.3, turn=0.2)
    glory(cv, 13, 38, 4.6 + grow * 0.4, 130, 0.8, VIOLET, tube=6, turn=0.9)
    heart(cv, 20, 36, 1, VINE, INK)
    heart(cv, 27, 16, 1, VINE, INK)
    turf(cv, 21, 46, 14, 2.6, 9425)
    ink(cv)
    if k:
        note(cv, 34, 18, BRASS[3], INK)
    return cv


def lamp(k: int) -> Cv:
    """반딧불을 담은 유리등. 세 장의 밝기가 다르다"""
    cv = Cv(28, 48)
    wood(cv, [(6, 44, 2.0), (5.4, 26, 1.7), (5.4, 11, 1.6), (9, 4.4, 1.5), (15, 3.6, 1.3), (18, 6, 1.0)], WOOD, 9430, 0.4)
    vine(cv, [(8, 43), (3, 36), (8, 29), (3, 22), (7, 15)], 9431, 7, edge=INK)
    one = Cv(28, 48)
    x, y = mesh(28, 48)
    # 유리 몸
    v = (y - 23) / 10.5
    half = 7.6 * np.clip(1 - np.abs(v) ** 3.2, 0, 1) ** 0.5
    m = (np.abs(x - 17) <= half) & (np.abs(v) < 1)
    d = np.hypot((x - 17) / 8, (y - 24) / 11)
    glass = [[TEAL[0], TEAL[1], BRASS[1], BRASS[2]], [TEAL[1], BRASS[1], BRASS[2], BRASS[3]], [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]][k]
    n = fbm(x, y, 3, 3, 9432, 2) - 0.5
    lay(one, clean(np.clip(np.floor(4.0 - d * 3.6 + n * 1.2), 0, 3)), glass, m)
    over(cv, one, INK, True)
    # 유리의 반짝임
    cv.rect(12, 17, 1, 8, WHITE).rect(12, 26, 1, 2, WHITE).rect(22, 27, 1, 3, glass[2])
    # 놋 뚜껑과 받침
    one = Cv(28, 48)
    one.rect(15, 7, 5, 2, BRASS[1]).rect(12, 11, 11, 3, BRASS[2]).rect(12, 11, 11, 1, BRASS[3]).rect(20, 12, 3, 2, BRASS[1]).rect(14, 9, 7, 2, BRASS[1]).rect(14, 9, 3, 1, BRASS[3])
    one.rect(12, 33, 11, 3, BRASS[2]).rect(12, 33, 6, 1, BRASS[3]).rect(20, 34, 3, 2, BRASS[0]).rect(16, 36, 3, 4, RED[2]).rect(18, 36, 1, 4, RED[1])
    over(cv, one, INK, True)
    # 반딧불. 장마다 자리를 옮긴다
    spots = [((15, 21), (19, 26), (17, 30)), ((19, 20), (15, 27), (20, 30)), ((16, 19), (20, 24), (14, 28))][k]
    for q, (a, b) in enumerate(spots):
        cv.rect(a - 1, b, 3, 1, FIRE[4]).rect(a, b - 1, 1, 3, FIRE[4]).px(a, b, WHITE).px(a, b - 2, INK if q != 1 else HAIR[1])
    turf(cv, 8, 44, 7, 2.4, 9435)
    ink(cv)
    a, b = ((25, 16), (9, 20), (25, 38))[k]
    firefly(cv, a, b, 1)
    return cv


def melon(cv: Cv, cx: float, cy: float, r: float) -> None:
    """반으로 가른 수박. 붉은 속이 왼쪽 앞을 본다"""
    x, y = mesh(cv.w, cv.h)
    one = Cv(cv.w, cv.h)
    d = np.hypot(x - cx, (y - cy) * 1.05) / r
    a = np.arctan2(y - cy, x - cx - r * 0.7)
    lay(one, np.where(np.sin(a * 9) > 0.1, np.where(y < cy, 2, 1), 0), [LEAF[0], HEAL[0], HEAL[1]], d <= 1)
    over(cv, one, INK, True)
    one = Cv(cv.w, cv.h)
    q = np.hypot((x - cx + r * 0.22) / 0.78, y - cy) / r
    lay(one, np.clip(np.floor((1.04 - q) / 0.10), 0, 3), [HEAL[1], PAPER[3], RED[3], RED[2]], q <= 1)
    lay(one, x * 0, [RED[3]], (q < 0.5) & ((x - cx) + (y - cy) < -r * 0.3))
    for i in range(6):
        t = i * math.pi / 3 + 0.4
        one.rect(round(cx - r * 0.22 + math.cos(t) * r * 0.42), round(cy + math.sin(t) * r * 0.52), 1, 2, INK)
    over(cv, one, LEAF[0])


def slice_(cv: Cv, x: int, y: int, w: int = 11) -> None:
    """수박 조각"""
    one = Cv(cv.w, cv.h)
    h = round(w * 0.6)
    for j in range(h):
        b = round(w / 2 * (j + 1) / h)
        one.rect(x - b, y + j, b * 2 + 1, 1, RED[2]).rect(x - b, y + j, max(1, b), 1, RED[3])
    one.rect(x - w // 2, y + h, w + 1, 1, PAPER[3]).rect(x - w // 2 + 1, y + h + 1, w - 1, 1, HEAL[1]).rect(x - w // 2 + 2, y + h + 2, w - 3, 1, HEAL[0])
    one.dots([(x - 2, y + h - 2), (x + 2, y + h - 2), (x, y + h - 4)], INK)
    over(cv, one, INK, True)


def mat() -> Cv:
    """구경꾼의 멍석. 가른 수박과 부채가 놓였다"""
    cv = Cv(60, 38)
    x, y = mesh(60, 38)
    one = Cv(60, 38)
    u = x + (y - 15) * 0.42
    m = (y >= 15) & (y <= 34) & (u >= 10) & (u <= 58)
    # 짚의 날은 두 줄마다 엇갈린다
    lev = 3.2 + ((np.floor(u / 3) + np.floor(y / 2)) % 2) * 0.9 - (y - 15) * 0.02 - (np.floor(u) % 3 == 0) * 0.8
    lay(one, np.clip(np.floor(lev), 0, 5), STRAW, m)
    rimmed = m & ((y < 17) | (y > 32) | (u < 13) | (u > 55))
    lay(one, np.where((np.floor(u) + np.floor(y)) % 4 < 2, 1, 0), [BLUE[1], BLUE[2]], rimmed)
    # 닳아 풀린 짚 끝
    for b in range(16, 34, 2):
        one.px(round(9 - (b - 15) * 0.42), b, STRAW[4]).px(round(59 - (b - 15) * 0.42), b, STRAW[2])
    over(cv, one, INK, True)
    lay(cv, x * 0, [STRAW[1]], alpha(cv) & (np.hypot((x - 26) / 14, (y - 27) / 3.4) < 1))
    melon(cv, 24, 17, 11)
    slice_(cv, 40, 18, 11)
    slice_(cv, 45, 23, 9)
    # 둥근 부채
    one = Cv(60, 38)
    ball(one, 14, 29.6, 5.6, 3.6, [BLUE[3], BLUE[4], WHITE])
    one.line([(19, 30), (26, 32)], DIRT[2], 2)
    one.dots([(12, 29), (13, 28), (14, 29), (13, 30)], RED[2])
    over(cv, one, INK, True)
    return ink(cv)


def stand() -> Cv:
    """소리꾼들이 악기를 세워 둔 틀. 해금, 대금, 비파"""
    cv = Cv(50, 50)
    for a in (5, 44):
        wood(cv, [(a, 46, 2.2), (a, 26, 1.9), (a, 6, 1.9)], LACQ, 9450 + a, 0.4)
    wood(cv, [(3, 8, 1.9), (25, 8, 1.9), (46, 8, 1.9)], LACQ, 9452, 0.3)
    wood(cv, [(4, 39, 2.0), (25, 39, 2.0), (45, 39, 2.0)], LACQ, 9453, 0.3)
    for a in (3, 45):
        put(cv, Cv(4, 4).grid(0, 0, [".hh.", "hmmd", "hmmd", ".dd."], {"h": BRASS[3], "m": BRASS[2], "d": BRASS[1]}), a - 1, 4)
    # 해금: 긴 줏대, 작은 울림통, 활
    one = Cv(50, 50)
    one.line([(13, 4), (13, 38)], LACQ[2], 2).line([(13, 4), (13, 38)], LACQ[4]).rect(9, 7, 5, 2, LACQ[1]).rect(9, 12, 5, 2, LACQ[1]).px(8, 7, BRASS[3]).px(8, 12, BRASS[3])
    over(cv, one, INK, True)
    one = Cv(50, 50)
    ball(one, 13, 36, 5, 4.4, [DIRT[2], PAPER[1], PAPER[2], PAPER[3]])
    over(cv, one, INK, True)
    # 두 줄은 줏대에 바짝 붙이고 활은 떼어 걸어야 서로 뭉치지 않는다
    cv.rect(15, 9, 1, 25, PAPER[3]).rect(10, 36, 6, 1, DIRT[1]).rect(15, 33, 1, 3, DIRT[1])
    one = Cv(50, 50)
    one.line([(19, 11), (21, 17), (21, 28), (19, 35)], DIRT[4]).line([(19, 11), (19, 35)], WHITE).rect(18, 35, 2, 3, RED[2])
    over(cv, one, INK, True)
    # 대금: 마디 진 굵은 대
    one = Cv(50, 50)
    one.rect(24, 2, 3, 38, PAPER[2]).rect(24, 2, 1, 38, PAPER[3]).rect(26, 2, 1, 38, PAPER[0])
    for b in (6, 15, 32):
        one.rect(24, b, 3, 1, DIRT[1])
    for b in (10, 18, 21, 24, 27, 30):
        one.rect(25, b, 1, 1 + (b == 10), INK)
    one.rect(25, 36, 1, 6, RED[2]).rect(24, 41, 3, 3, RED[2]).px(24, 41, RED[3])
    over(cv, one, INK, True)
    # 비파: 물방울 몸과 꺾인 목
    x, y = mesh(50, 50)
    one = Cv(50, 50)
    one.rect(35, 5, 3, 16, LACQ[2]).rect(35, 5, 1, 16, LACQ[4]).poly([(35, 7), (38, 7), (41, 2), (38, 2)], LACQ[2])
    for b in (3, 6):
        one.rect(32, b + 1, 3, 1, BRASS[3])
    half = np.where(y < 32, np.clip((y - 16) / 16, 0, 1) ** 1.3 * 7.2, 7.2 * np.sqrt(np.clip(1 - ((y - 32) / 7.5) ** 2, 0, 1)))
    lay(one, np.clip(np.floor(3.2 - (x - 36.5) / 7 * 1.2 - (y - 28) / 14), 0, 4), [LACQ[2], FOX[1], FOX[2], FOX[3], FIRE[4]], (np.abs(x - 36.5) <= half) & (y >= 18) & (y <= 39))
    over(cv, one, INK, True)
    for a in (35, 37):
        cv.line([(a, 7), (a, 35)], PAPER[3] if a == 35 else PAPER[1])
    cv.rect(33, 35, 7, 1, INK).rect(32, 28, 1, 3, INK).rect(40, 28, 1, 3, INK)
    turf(cv, 6, 46, 5.4, 2.4, 9457)
    turf(cv, 43, 46, 5.6, 2.4, 9458)
    return ink(cv)


# 왕의 몸이 너비 115, 키 125라 양옆과 위로 비어져 나오는 크기로 잡는다
SEAT = (160, 146)


def scene(k: int, w: int, h: int) -> Cv:
    """병풍 한 폭의 여름 그림. 왕이 가운데를 가리므로 바깥 네 폭의 위쪽에 볼거리를 둔다"""
    cv = Cv(w, h)
    x, y = mesh(w, h)
    n = fbm(x, y, 6, 4, 9500 + k, 2) - 0.5
    if k == 0:
        # 달과 버들
        lay(cv, np.clip(np.floor(y / h * 3 + n * 1.5), 0, 2), [BLUE[1], BLUE[2], BLUE[3]])
        cv.oval(3, 7, 10, 10, FIRE[4]).oval(4, 8, 7, 7, WHITE)
        for i in range(4):
            a, ln = w - 1 - i * 4, 66 - i * 13
            for j in range(ln):
                px = a - round(math.sin(j / 14) * 2)
                cv.px(px, j, HEAL[1])
                if j % 5 < 2:
                    cv.px(px - 1 + (j % 10 > 4) * 2, j + 1, HEAL[2])
        lay(cv, x * 0, [TEAL[1]], y > h - 16 + np.sin(x / 4) * 1.5)
        for j in range(h - 12, h, 4):
            cv.rect(3 + j % 7, j, 7, 1, TEAL[3])
    elif k == 1:
        # 연못의 연꽃
        lay(cv, np.clip(np.floor(y / h * 2.6 + n * 1.2), 0, 2), [PAPER[3], TEAL[3], TEAL[2]])
        for a, b, q in ((6, 18, 1), (13, 44, 0)):
            cv.line([(a, b + 5), (a + 2, h - 6)], HEAL[0], 2)
            one = Cv(w, h)
            for deg, c in ((-150, ROSE[1]), (-30, ROSE[1]), (-120, ROSE[2]), (-60, ROSE[2]), (-90, GLOW)):
                p = math.radians(deg)
                one.oval(round(a + math.cos(p) * 5) - 2, round(b + math.sin(p) * 5) - 3, 5, 8, c)
            one.oval(a - 2, b, 5, 4, BRASS[3])
            over(cv, one, ROSE[0], True)
        for a, b, q in ((3, 40, 6), (15, 28, 6), (5, 66, 8), (15, 80, 7)):
            one = Cv(w, h)
            ball(one, a, b, q, q * 0.55, [HEAL[0], HEAL[1], HEAL[2]])
            over(cv, one, LEAF[0], True)
    elif k == 2:
        # 폭포
        lay(cv, np.clip(np.floor(1.6 - (x - 9) / 14 + n * 4), 0, 3), [STEEL[0], STEEL[1], STEEL[2], TEAL[2]])
        cv.rect(8, 0, 6, h, STEEL[4]).rect(9, 0, 2, h, WHITE).rect(13, 0, 1, h, BLUE[4])
    elif k == 3:
        # 은하수
        lay(cv, np.clip(np.floor(3.4 - np.abs(x - 10 - (y - 40) * 0.12) / 4 + n * 3), 0, 3), [BLUE[0], BLUE[1], PURPLE[2], PURPLE[3]])
        for i in range(22):
            cv.px((i * 7 + 3) % w, (i * 13 + 5) % h, WHITE if i % 3 else FIRE[4])
    elif k == 4:
        # 해바라기
        lay(cv, np.clip(np.floor(y / h * 2.4 + n * 1.2), 0, 2), [BLUE[4], TEAL[3], PAPER[3]])
        for a, b, q in ((7, 18, 6.4), (14, 42, 5.4)):
            cv.line([(a, b), (a + 1, h)], HEAL[0], 2)
            one = Cv(w, h)
            for i in range(10):
                t = i * math.pi / 5
                one.oval(round(a + math.cos(t) * q * 0.75) - 2, round(b + math.sin(t) * q * 0.75) - 2, 5, 5, FIRE[3] if i % 2 else BRASS[3])
            one.oval(a - 3, b - 3, 7, 7, DIRT[1]).oval(a - 2, b - 2, 4, 4, DIRT[2])
            over(cv, one, FOX[0], True)
        for a, b in ((1, 32), (9, 56), (1, 72)):
            heart(cv, a, b, 1, VINE, LEAF[0])
    else:
        # 뭉게구름과 솔숲
        lay(cv, np.clip(np.floor(y / h * 2.6), 0, 2), [BLUE[2], BLUE[3], BLUE[4]])
        for a, b, q in ((14, 36, 8), (5, 32, 8), (10, 22, 8), (12, 14, 5)):
            ball(cv, a, b, q, q * 0.9, [BLUE[4], STEEL[4], WHITE, WHITE])
        cv.rect(0, 38, w, 3, STEEL[4])
        lay(cv, np.clip(np.floor(2 + n * 4), 0, 2), [LEAF[0], HEAL[0], HEAL[1]], y > 62 + np.abs(x % 9 - 4) * 1.6)
    return cv


def screen(cv: Cv, x0: int, y0: int, n: int, w: int, h: int, scenes: Sequence[Cv], rise: Sequence[int]) -> None:
    """꺾어 세운 병풍. 짝수 폭은 앞으로, 홀수 폭은 뒤로 꺾여 윗변의 기울기가 번갈아 바뀐다"""
    slope = 5
    for k in range(n):
        one = Cv(cv.w, cv.h)
        pic = scenes[k]
        for i in range(w):
            t = i / (w - 1)
            up = round((t if k % 2 else 1 - t) * slope) - rise[k]
            a = x0 + k * w + i
            frame = i in (0, w - 1)
            one.rect(a, y0 + up, 1, h, LACQ[1] if frame else BRASS[1])
            if not frame:
                one.rect(a, y0 + up, 1, 2, LACQ[3]).rect(a, y0 + up + h - 3, 1, 3, LACQ[2])
                if 3 <= i < w - 3:
                    one.im.paste(pic.im.crop((i - 3, 0, i - 2, pic.h)), (a, y0 + up + 6))
                    one.px(a, y0 + up + 5, BRASS[3]).px(a, y0 + up + 6 + pic.h, BRASS[3])
                else:
                    # 비단 선
                    for j in range(3, h - 4):
                        if (i + j) % 6 == 0:
                            one.px(a, y0 + up + j, BRASS[3])
        over(cv, one, INK, True)


# 날개를 편 금빛 매미. h 밝은 금, m 금, d 그늘, r 눈, w·t 날개
CREST = ["....rrhmmrr.....", "....rrhmmrr.....", "....hhhmmmd.....", "...whhhmmmdt....", "..wwthhmmdtwt...", ".wwtwhdddddtwt..", "wwtwthhmmdtwtwt.", "wtwt.ddddd.twtwt", "wwt..hhmmd..twwt", ".w....ddd....tw.", "......hmd.......", ".......m........"]


def seat() -> Cv:
    """큰 그루터기 무대와 여름 병풍. 나팔 같은 나팔꽃이 양옆에서 소리를 키우고 등불 줄이 걸렸다"""
    w, h = SEAT
    cv = Cv(w, h)
    mid = w // 2
    x, y = mesh(w, h)
    # 등불 줄을 맨 장대
    for a, way in ((9, -1), (w - 10, 1)):
        wood(cv, [(a, 128, 2.6), (a + way * 0.5, 60, 2.2), (a, 5, 1.8)], WOOD, 9510 + a, 0.5)
        put(cv, Cv(5, 5).grid(0, 0, [".hh..", "hhmm.", "hmmmd", ".mmd.", "..d.."], {"h": BRASS[3], "m": BRASS[2], "d": BRASS[1]}), a - 2, 2)
    # 병풍
    sw, sh = 22, 100
    pics = [scene(k, sw - 6, sh - 13) for k in range(6)]
    screen(cv, mid - 3 * sw, 22, 6, sw, sh, pics, (0, 3, 6, 6, 3, 0))
    # 그루터기: 넓은 단면과 뿌리 진 옆면
    one = Cv(w, h)
    n = fbm(x, y, 2.6, 14, 9520, 2) - 0.5
    nx = (x - mid) / 75
    top = 119 + 9 * np.sqrt(np.clip(1 - nx**2, 0, 1))
    root = 139 + 3 * np.sqrt(np.clip(1 - nx**2, 0, 1)) - (np.sin(x / 5.5) > 0.55) * 2
    m = (np.abs(nx) <= 1) & (y >= 119) & (y <= root)
    ridge = np.sin(x / 4.2 + n * 5)
    lay(one, clean(np.clip(np.floor(2.5 - nx * 1.3 + ridge * 0.9 + n * 1.8 - (y - top) / 16), 0, 4)), BARK, m)
    over(cv, one, INK, True)
    for k, (a, b, q) in enumerate(((13, 6, 5), (40, 33, 4), (w - 14, w - 6, 5), (w - 42, w - 34, 4))):
        wood(cv, [(a, 124, 3), (a + (b - a) * 0.4, 133, q), (b, 141, q - 1)], BARK, 9524 + k, 1.0, 0.3, mramp=EMER)
    one = Cv(w, h)
    d = np.hypot((x - mid + 0.5) / 76, (y - 119) / 10.8)
    ring = (d * 13 + n * 1.3) % 2 < 0.62
    lay(one, np.where(d > 0.94, 0, np.where(ring, 2, 3) + (nx < -0.3) * 1), [DIRT[2], DIRT[3], PAPER[1], PAPER[2], PAPER[3]], d <= 1)
    over(cv, one, INK, True)
    # 무대에 깐 붉은 방석 자리. 가운데를 반 칸 비켜 두면 위아래 끝에 한 점이 튀어나오지 않는다
    one = Cv(w, h)
    d = np.hypot((x - mid + 0.5) / 48, (y - 121.5) / 7.2)
    lay(one, np.where(d > 0.86, 2, np.where(((x + y * 2) % 8 < 1), 1, 0)), [RED[1], RED[2], BRASS[2]], d <= 1)
    over(cv, one, LACQ[0], True)
    # 등불 줄
    for a, b, sag in (((9, 7), (mid, 10), 9), ((mid, 10), (w - 10, 7), 9)):
        pts = sagged(a, b, sag)
        cv.dots([(p, q + 1) for p, q in pts], INK).dots(pts, PAPER[1])
        for t in (0.2, 0.5, 0.8):
            p, q = pts[round(t * (len(pts) - 1))]
            within(cv, p - 10, q - 1, 21, 20, lambda c: paper_lamp(c, 10, 2, 4.6))
    # 병풍 꼭대기의 금빛 매미. 등불 줄의 가운데를 물고 있다
    cv.rect(mid - 1, 13, 2, 7, BRASS[1])
    put(cv, Cv(16, 12).grid(0, 0, CREST, {"h": BRASS[3], "m": BRASS[2], "d": BRASS[1], "r": RED[2], "w": TEAL[3], "t": TEAL[2]}), mid - 8, 3, INK)
    # 장대를 감은 나팔꽃. 큰 송이가 바깥 위로 소리를 뿜는다
    for way, a in ((-1, 9), (1, w - 10)):
        within(cv, 0 if way < 0 else w - 50, 0, 50, h, lambda c: _horns(c, 9 if way < 0 else 40, way))
    for a, q in ((20, 12), (58, 13), (mid, 10), (108, 13), (w - 20, 12)):
        turf(cv, a, 142, q, 2.4, 9540 + a)
    glory(cv, 34, 138, 3.8, 100, 0.9, VIOLET)
    glory(cv, w - 34, 138, 3.8, 80, 0.9, INDIGO)
    return ink(cv)


def _horns(c: Cv, a: int, way: int) -> None:
    """병풍 옆 장대 하나의 덩굴과 나팔꽃 넷"""
    vine(c, [(a - way * 3, 128), (a + way * 3, 112), (a - way * 4, 92), (a + way * 4, 74), (a - way * 3, 56), (a + way * 3, 36), (a - way * 2, 18)], 9530 + way, 7, big=True, edge=INK)
    to = lambda deg: deg if way > 0 else 180 - deg
    glory(c, a + way * 1, 108, 5.6, to(70), 0.85, INDIGO, turn=0.4)
    glory(c, a - way * 5, 44, 5.0, to(110), 0.85, INDIGO, turn=0.8)
    glory(c, a - way * 3, 76, 9.2, to(60), 0.82, VIOLET, tube=12, turn=0.3)
    glory(c, a - way * 0, 24, 7.6, to(-20), 0.72, VIOLET, tube=11, turn=0.1)


def props() -> dict[str, Cv]:
    out = {"husk": husk(), "drum": drum(), "mat": mat(), "stand": stand(), "seat": seat()} | {f"glory{k}": glories(k) for k in range(2)} | {f"lamp{k}": lamp(k) for k in range(3)}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

SEAM = 104
STAGE = 238


def milky(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """은하수의 한가운데에서 떨어진 거리. 무대 뒤에서 솟아 오른쪽 위로 흐른다"""
    return (x - (268 + (92 - y) * 1.75 - (92 - y) ** 2 * 0.004)) * 0.5


def sky(cv: Cv) -> None:
    """은하수가 가로지르는 한여름 밤하늘"""
    x, y = mesh(BW, BH)
    # 지평선 쪽은 잔치 불빛이 올라와 밝다. 가지에 앉은 그림자가 여기서 도드라진다
    n = fbm(x, y, 50, 7, 9701, 3) - 0.5
    lay(cv, clean(np.clip(np.floor(y / 19 + n * 1.6), 0, 4), 2), [NIGHT[1], BLUE[0], PURPLE[1], PURPLE[1], PURPLE[2]])
    s = milky(x, y)
    # 구름결이 은하수가 흐르는 쪽으로 길게 눕는다
    g = fbm(x * 0.87 - y * 0.5, x * 0.5 + y * 0.87, 15, 9, 9702, 3) - 0.5
    lev = 4.2 - np.abs(s) / 6.6 + g * 5.2
    lay(cv, clean(np.clip(np.floor(lev), 0, 4), 2), [BLUE[1], BLUE[2], PURPLE[2], PURPLE[3], PURPLE[4]], clean((lev > 0.4).astype(float), 2) > 0)
    # 한가운데를 가르는 어두운 틈
    rift = np.abs(s - 2 + g * 16) < 1.2 + g * 6
    lay(cv, x * 0, [PURPLE[2]], clean((rift & (np.abs(s) < 10)).astype(float), 2) > 0)
    r = rng(9703)
    for k in range(520):
        px, py = int(r.integers(2, BW - 2)), int(r.integers(4, 92))
        near = abs(milky(np.array(float(px)), np.array(float(py))))
        if near < 20 or r.random() < 0.25:
            cv.px(px, py, (WHITE, PURPLE[4], BLUE[4], FIRE[4])[k % 4])
            if k % 23 == 0:
                cv.dots([(px - 1, py), (px + 1, py), (px, py - 1), (px, py + 1)], BLUE[4]).px(px, py, WHITE)


def grove(cv: Cv, y0: float, size: float, ramp: list[str], seed: int, step: int, dip: float = 0.0) -> None:
    """둥근 느티나무 숲. 무대 뒤는 낮아 하늘이 트인다"""
    r, blobs = rng(seed), []
    for bx in range(-6, BW + 10, step):
        s = size * r.uniform(0.75, 1.3)
        gap = math.exp(-(((bx - 300) / 90) ** 2)) * dip
        blobs.append((bx + r.uniform(-4, 4), y0 + gap + r.uniform(-6, 4), s, s * r.uniform(0.8, 1.05), r.uniform(-0.14, 0.05)))
    foliage(cv, sorted(blobs, key=lambda b: b[1]), ramp, seed)


# 구경꾼 벌레의 그림자. # 몸, e 눈, g 꽁무니의 빛
GUESTS = [
    ["...#...#...", "...##.##...", "....###....", ".....#.....", "...#####...", "..#e###e#..", "..#######..", ".#########.", ".#########.", ".####.####.", "..#######.."],
    ["#.........#", ".#.......#.", "..#.....#..", "...#####...", "..e#####e..", "...#####...", "....###....", "#..#####..#", "##.#####.##", ".###.#.###.", "..#######.."],
    ["...#...#...", "....#.#....", "...#####...", "..#e###e#..", ".#########.", "###########", "#####.#####", "#####.#####", ".#########."],
    [".ee.....ee.", ".ee#####ee.", "..#######..", "...#####...", "..#######..", ".#########.", ".###.#.###.", "##.#####.##", "#..#####..#"],
    ["....#.#....", "##...#...##", "###.###.###", "####e#e####", ".#########.", "..#######..", ".####.####.", ".###...###."],
    ["...#..#....", "....##.....", "...####....", "..#e##e#...", "..######...", "..######...", "..######...", "...gggg....", "...gggg...."],
]


def guest(cv: Cv, x: int, foot: int, k: int, body: str = INK, lit: int = 0, warm: str = FOX[1], back: str | None = None) -> None:
    """무대를 구경하는 벌레 하나. (x, foot)는 앉은 자리의 가운데. lit은 등불이 비치는 쪽(-1 왼쪽, 1 오른쪽)"""
    rows = GUESTS[k % len(GUESTS)]
    one = Cv(11, len(rows)).grid(0, 0, rows, {"#": body, "e": FIRE[4], "g": FIRE[3]})
    if lit:
        for j, row in enumerate(rows):
            i = row.rfind("#") if lit > 0 else row.find("#")
            if j > 2 and i >= 0:
                one.px(i, j, warm)
            # 어깨와 머리 위에도 불빛이 얹혀야 어두운 덤불 앞에서 윤곽이 산다
            for a, ch in enumerate(row):
                if 2 < j < 8 and ch == "#" and rows[j - 1][a] == "." and (a - 5) * lit > -2:
                    one.px(a, j, warm)
    put(cv, one, x - 5, foot - len(rows), back)


def stage(cv: Cv) -> None:
    """불 켜진 그루터기 무대. 양옆에 집채만 한 나팔꽃이 서서 소리를 키운다"""
    x, y = mesh(BW, BH)
    cx = STAGE

    def horn(c: Cv, way: int) -> None:
        to = lambda deg: deg if way > 0 else 180 - deg
        m = 55
        # 땅에서 솟아 활처럼 휜 굵은 덩굴. 끝에 매달린 나팔이 관객 쪽으로 벌어진다
        stem = [LEAF[0], HEAL[0], HEAL[1], HEAL[2]]
        limb(c, [(m - way * 6, 108, 3.6), (m - way * 16, 90, 3.2), (m - way * 26, 66, 2.8), (m - way * 25, 44, 2.4), (m - way * 17, 33, 2.0)], stem, 9720 + way, 0.3)
        limb(c, [(m - way * 12, 98, 2.0), (m + way * 6, 92, 1.8), (m + way * 14, 84, 1.4)], stem, 9722 + way, 0.3)
        for a, b, q in ((-30, 74, 1), (-20, 84, 1), (-14, 94, 1), (2, 92, 1), (-32, 52, 1)):
            heart(c, round(m + way * a) - 3, b, q, VINE, INK)
        glory(c, m + way * 18, 85, 8, to(60), 0.8, INDIGO, tube=9, turn=0.4)
        glory(c, m + way * 2, 57, 20, to(48), 0.74, VIOLET, tube=31, lit=0.35, turn=0.25)
        glory(c, m - way * 14, 101, 5.6, to(80), 0.85, VIOLET, turn=0.7)

    for way, a in ((-1, cx - 90), (1, cx + 90)):
        within(cv, a - 55, 0, 110, 112, lambda c: horn(c, way))
    # 병풍. 등불을 받아 바탕이 누렇다
    for k in range(6):
        one = Cv(BW, BH)
        for i in range(17):
            up = 50 + round((i if k % 2 else 16 - i) * 0.2) - (0, 2, 4, 4, 2, 0)[k]
            a = cx - 51 + k * 17 + i
            c = LACQ[1] if i in (0, 16) else FIRE[4] if 4 < i < 12 and 1 <= k <= 4 else BRASS[3]
            one.rect(a, up, 1, 46, c).rect(a, up, 1, 2, LACQ[3]).rect(a, up + 38, 1, 8, LACQ[2] if i not in (0, 16) else LACQ[1])
        over(cv, one, INK, True)
    for k in range(6):
        a, b = cx - 50 + k * 17, 53 - (0, 2, 4, 4, 2, 0)[k]
        if k in (0, 5):
            # 버들과 달
            cv.oval(a + 3, b + 4, 6, 6, RED[3])
            for i in range(4):
                cv.line([(a + 14 - i * 2, b + 1), (a + 13 - i * 2, b + 22 - i * 4)], HEAL[1] if i % 2 else HEAL[0])
        elif k in (1, 4):
            cv.line([(a + 8, b + 14), (a + 8, b + 34)], HEAL[0])
            within(cv, a, b, 16, 22, lambda c: glory(c, 8, 10, 4.4, 90, 0.95, VIOLET, edge=PURPLE[1]))
            heart(cv, a + 2, b + 22, 0)
            heart(cv, a + 9, b + 26, 0)
    # 가운데 두 폭에 걸쳐 먹으로 그린 큰 매미. 이름을 몰라도 누구의 무대인지 보인다
    # 몸은 어둡고 날개는 맑아야 나뭇잎이나 나방으로 보이지 않는다
    q, p = np.abs(x - cx + 0.5), y - 47.0
    wing = np.hypot((q - 5.5 - (p - 16) * 0.42) / 3.9, (p - 19) / 11.5) <= 1
    chest_ = np.hypot(q / 5.0, (p - 11) / 5.0) <= 1
    tail = (q <= 4.4 - (p - 13) * 0.22) & (p > 13) & (p < 31)
    face = (np.hypot(q / 5.6, (p - 5.5) / 2.6) <= 1)
    eye = np.hypot(q - 6.0, p - 5.0) <= 1.9
    lay(cv, x * 0, [INK], rim(wing))
    lay(cv, np.where((np.floor(q - p * 0.42) % 4 < 1) | (np.floor(p + q) % 7 < 1), 0, 1), [TEAL[2], TEAL[3]], wing)
    lay(cv, x * 0, [INK], rim(chest_ | tail | face | eye))
    lay(cv, np.where(np.floor(p) % 3 == 0, 0, 1), [FOX[1], TEAL[0]], tail)
    lay(cv, np.where((q > 1) & (q < 3) & (p > 9), 2, np.where(x < cx, 1, 0)), [TEAL[0], TEAL[1], BRASS[2]], chest_)
    lay(cv, x * 0, [TEAL[1]], face)
    lay(cv, np.where(p < 5, 1, 0), [RED[2], RED[3]], eye)
    # 그루터기
    one = Cv(BW, BH)
    nx = (x - cx + 0.5) / 72
    n = fbm(x, y, 2.4, 12, 9730, 2) - 0.5
    m = (np.abs(nx) <= 1 + (y - 96) * 0.004) & (y >= 95) & (y <= 109 + 3.9 * np.sqrt(np.clip(1 - nx**2, 0, 1)) - (np.sin(x / 5) > 0.5))
    lay(one, clean(np.clip(np.floor(2.6 - np.abs(nx) * 1.4 + np.sin(x / 3.6 + n * 5) * 0.9 + n * 1.6 - (y - 104) / 10), 0, 4)), BARK, m)
    over(cv, one, INK, True)
    one = Cv(BW, BH)
    d = np.hypot((x - cx) / 73, (y - 95) / 7.4)
    lay(one, np.where(d > 0.92, 0, np.where((d * 9 + n) % 2 < 0.6, 1, 2) + (np.abs(nx) < 0.6)), [DIRT[2], PAPER[1], PAPER[2], PAPER[3]], d <= 1)
    over(cv, one, INK, True)
    # 비어 있는 소리꾼의 자리: 방석과 접힌 부채, 북
    one = Cv(BW, BH)
    one.oval(cx - 17, 91, 28, 8, RED[1]).oval(cx - 16, 91, 26, 6, RED[2]).oval(cx - 12, 92, 18, 3, RED[3])
    over(cv, one, INK, True)
    within(cv, cx + 14, 72, 34, 28, lambda c: barrel(c, 10, 21, 13, 9, 5.6, 9732))
    one = Cv(BW, BH)
    # 활짝 편 합죽선. 살이 번갈아 밝다
    fx, fy = x - (cx - 4), y - 95
    far, turn = np.hypot(fx, fy), np.degrees(np.arctan2(-fy, fx))
    open_ = (far <= 15) & (turn >= 14) & (turn <= 166) & (fy <= 0)
    lay(one, (np.floor(turn / 9) % 2) + (far > 13.4) * 2, [IVORY[2], IVORY[3], BLUE[3], BLUE[3]], open_ & (far > 5))
    lay(one, np.floor(turn / 9) % 2, [DIRT[2], PAPER[1]], open_ & (far <= 5))
    one.rect(cx - 5, 94, 3, 2, RED[2]).rect(cx - 8, 86, 2, 2, RED[2]).rect(cx - 1, 85, 2, 2, RED[2]).px(cx - 6, 86, HEAL[1]).px(cx + 1, 85, HEAL[1])
    over(cv, one, INK, True)
    # 무대 끝의 유리등
    for a in (cx - 62, cx + 62):
        within(cv, a - 6, 78, 13, 18, lambda c: paper_lamp(c, 6, 2, 4.4, cap=BRASS[1]))


def ground(cv: Cv) -> None:
    """이슬 맺힌 풀밭. 가운데는 밝기가 가까운 두 초록만 쓴다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    side = np.clip(np.hypot((x - 240) / 250, (y - 168) / 100), 0, 1.4)
    seam = SEAM - 1 + np.round(fbm(x, x * 0, 6, 9, 9801, 2) * 3)
    where = y >= seam
    n = fbm(u, v, 26, 5, 9802, 3) - 0.5
    lev = 2.5 + n * (0.5 + side * 1.6) - np.clip(side - 0.80, 0, 1) * 1.6
    lev = clean(np.clip(np.floor(np.where(y < seam + 2, lev - 1, lev)), 0, 3), 3)
    lay(cv, lev, [LEAF[0], LEAF[1], HEAL[0], HEAL[0]], where)
    soft = fbm(u, v, 24, 2.6, 9803, 3)
    # 가운데는 밝은 풀이 넓게 이어지고 그늘은 결로만 남는다. 밖으로 갈수록 그늘이 는다
    lay(cv, x * 0, [LEAF[2]], where & (lev >= 2) & (clean((soft > 0.36 + side * 0.13).astype(float), 2) > 0))
    # 무대의 불빛이 번진 풀
    glow = np.clip(1 - np.hypot((x - STAGE) / 128, (y - 110) / 20), 0, 1) + (fbm(u, v, 14, 1.4, 9804, 2) - 0.5) * 0.7
    lay(cv, clean((glow > 0.62).astype(float), 1), [LEAF[3], LEAF[4]], where & (clean((glow > 0.34).astype(float), 2) > 0))
    r = rng(9810)
    for k in range(330):
        px, py = int(r.integers(2, BW - 8)), int(r.integers(109, BH - 4))
        mid = 70 < px < 410 and py > 112
        if mid and r.random() < 0.62:
            continue
        s = 1 + int((py - 90) / 60 + r.random())
        c = (LEAF[1], LEAF[2], HEAL[1]) if mid else (LEAF[1], HEAL[1], HEAL[2] if k % 3 == 0 else HEAL[1])
        for q in range(-s, s + 1):
            for j in range(max(1, s + 1 - abs(q))):
                cv.px(px + q + (q > 0) * (j > 1), py - j, c[min(2, j)])
        if k % 5 == 0:
            cv.px(px, py - s - 1, TEAL[3])
    for k in range(46):
        px, py = int(r.integers(6, BW - 8)), int(r.integers(114, BH - 6))
        cv.rect(px, py, 2 + (py > 180), 1, PURPLE[2] if 90 < px < 390 else PURPLE[3]).px(px + 1, py + 1, PURPLE[1])


def crowd(cv: Cv) -> None:
    """무대 앞 양옆에 모여 앉은 구경꾼. 뒤통수에 등불이 어린다"""
    r = rng(9820)
    for row, (y0, n) in enumerate(((102, 4), (112, 5))):
        for way in (-1, 1):
            for k in range(n):
                a = STAGE + way * (94 + k * 17 - row * 9 + int(r.integers(-1, 2)))
                guest(cv, a, y0 + int(r.integers(-1, 2)), ((0, 3, 5, 1), (2, 1, 0, 4, 3))[row][k] + (way > 0) * 2, (BLUE[0], NIGHT[1])[row], -way, (FOX[1], FOX[2])[row], INK)


def tree(cv: Cv, cx: float, foot: float, rad: float, way: int, seed: int) -> None:
    """화면 끝의 가까운 느티나무. 나팔꽃 덩굴이 감고 올랐다"""
    bark = [HAIR[0], HAIR[1], HAIR[2], ROCK[3], ROCK[4]]
    one = Cv(BW, BH)
    wood(one, [(cx - way * 6, -20, rad * 0.95), (cx, 40, rad * 0.88), (cx, foot - 36, rad * 0.96), (cx + way * 2, foot - 4, rad * 1.15)], bark, seed, 1.4, 0.4, mramp=EMER)
    for k, (a, b, q) in enumerate(((-1.5, 2, 0.34), (-0.55, 8, 0.36), (0.5, 9, 0.38), (1.5, 3, 0.36))):
        wood(one, [(cx + a * rad * 0.45, foot - 34, rad * 0.22), (cx + a * rad * 0.85, foot - 12, rad * q), (cx + a * rad * 1.35, foot + b, rad * 0.16)], bark, seed + 3 + k, 1.1, 0.5, mramp=EMER, edge=HAIR[0])
    # 줄기의 둥근 아래 끝은 땅에 묻힌다
    one.rect(0, round(foot) + 7, BW, BH, None)
    over(cv, one, INK, True)
    for k in range(5):
        a = round(cx + (k - 2) * rad * 0.72)
        within(cv, a - 14, round(foot) - 4 - abs(k - 2) * 2, 28, 16, lambda c: turf(c, 14, 12, 11, 3, seed + 20 + k))


def boughs(cv: Cv) -> None:
    """위에서 뻗은 가지. 구경꾼이 다닥다닥 앉고 등불이 걸렸다"""
    bark = [HAIR[0], HAIR[1], HAIR[2], ROCK[3], ROCK[4]]
    limb(cv, [(30, 34, 8), (74, 24, 6), (124, 20, 4.6), (176, 21, 3.4), (216, 17, 2.4), (246, 18, 1.4)], bark, 9840, 0.9, full=True)
    limb(cv, [(30, 88, 7), (62, 74, 5), (92, 70, 3.6), (116, 72, 2.2), (128, 69, 1.2)], bark, 9841, 0.8, full=True)
    limb(cv, [(476, 88, 7), (446, 73, 5.4), (414, 69, 4), (382, 73, 2.6), (366, 70, 1.2)], bark, 9842, 0.9, full=True)
    limb(cv, [(476, 48, 6), (448, 39, 4.4), (420, 39, 3), (398, 34, 1.6)], bark, 9843, 0.9, full=True)


def canopy(cv: Cv) -> None:
    """위를 덮은 둥근 잎. 오른쪽 가운데는 은하수가 보이게 비운다"""
    r = rng(9850)
    blobs = []
    for bx in range(-8, BW + 14, 13):
        gap = math.exp(-(((bx - 376) / 58) ** 2))
        edge = abs(bx - 300) / 300
        s = r.uniform(11, 17) * (1 - gap * 0.55)
        blobs.append((bx, 4 + edge**1.6 * 9 - gap * 7 + r.uniform(-3, 4), s, s * 0.8, r.uniform(-0.18, 0.02)))
    part = Cv(BW, 60)
    foliage(part, blobs, [WATER[0], LEAF[0], HEAL[0], HEAL[1]], 9851, 0.36, (3.4, 2.6))
    lay(cv, np.zeros((60, BW)), [INK], rim(alpha(part)))
    cv.paste(part, 0, 0)
    a = alpha(part)
    low = np.where(a.any(0), 59 - a[::-1].argmax(0), 0)
    # 고르게 늘어놓으면 구슬 줄로 보이므로 크기와 높이를 흩는다
    for i in range(4, BW - 6, 3):
        if low[i] > 6:
            coin(cv, i - 2, int(low[i]) - int(r.integers(1, 7)), int(r.integers(4)), HEAL[1] if r.random() < 0.45 else HEAL[0], HEAL[0] if r.random() < 0.5 else LEAF[0])


def lights(cv: Cv) -> None:
    """가지에서 가지로 이은 등불 줄"""
    for a, b, sag, n in (((70, 30), (238, 19), 17, 7), ((238, 19), (404, 37), 15, 7)):
        pts = sagged(a, b, sag)
        cv.dots(pts, DIRT[3])
        for k in range(n):
            p, q = pts[round((k + 0.5) / n * (len(pts) - 1))]
            size = (4.4, 3.6)[k % 2]
            within(cv, p - 10, q - 1, 21, 20, lambda c: paper_lamp(c, 10, 2, size))
    for p, q, ln, size in ((76, 76, 8, 5.4), (106, 74, 6, 4.4), (438, 76, 8, 5.2), (400, 73, 7, 4.4)):
        cv.rect(p, q, 1, ln, RED[1])
        within(cv, p - 10, q + ln - 2, 21, 22, lambda c: paper_lamp(c, 10, 2, size))


def bg() -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    peaks(cv, [(30, 60, 0.6), (120, 66, 0.5), (300, 78, 0.35), (380, 68, 0.5), (460, 58, 0.6)], [NIGHT[1], BLUE[0], BLUE[1]], 9710)
    grove(cv, 88, 12, [NIGHT[0], NIGHT[1], WATER[0], WATER[1]], 9711, 12, 6)
    grove(cv, 98, 9, [WATER[0], LEAF[0], LEAF[0], HEAL[0], HEAL[1]], 9712, 11, 4)
    # 숲 속에 점점이 켜진 등
    r = rng(9713)
    for _ in range(34):
        px, py = int(r.integers(60, 430)), int(r.integers(86, 101))
        cv.rect(px, py, 2, 2, FIRE[3]).px(px, py, FIRE[4]).px(px + 2, py + 1, FOX[1]).px(px - 1, py, FOX[1])
    ground(cv)
    boughs(cv)
    canopy(cv)
    lights(cv)
    stage(cv)
    crowd(cv)
    # 가지에 앉은 구경꾼. 하늘을 등진 그림자다
    for k, (a, b) in enumerate(((68, 69), (82, 68), (97, 67), (112, 70), (374, 71), (388, 70), (402, 67), (417, 66), (432, 68), (410, 36), (425, 36), (440, 36))):
        guest(cv, a, b, k * 5 + k // 4, NIGHT[0], 1 if a < 200 else -1, FOX[2])
    tree(cv, 28, 140, 20, 1, 9870)
    tree(cv, 468, 136, 16, -1, 9880)
    # 가까운 나무를 감은 나팔꽃
    for x0, pts, spots in ((0, [(8, 150), (44, 128), (12, 104), (50, 84), (16, 62), (46, 40), (30, 20)], ((40, 122, 8.5, 60, 0), (15, 101, 6.4, 120, 1), (46, 82, 9.4, 40, 0), (17, 58, 6.6, 130, 1), (42, 36, 7.4, 50, 0))),
                           (420, [(56, 144), (36, 124), (58, 104), (36, 84), (56, 62)], ((37, 120, 8.0, 120, 0), (54, 100, 5.8, 60, 1), (37, 82, 8.8, 140, 0), (54, 58, 6.0, 60, 1)))):
        def climb(c: Cv) -> None:
            vine(c, pts, 9890 + x0, 9, big=True, edge=INK)
            for a, b, q, d, z in spots:
                glory(c, a, b, q, d, 0.84, (VIOLET, INDIGO)[z], turn=a * 0.1)
        within(cv, x0, 0, 72, 160, climb)
    # 줄기를 기어오르다 벗어 놓은 허물
    for a, b in ((21, 82), (29, 74), (24, 40), (456, 62), (461, 52), (456, 34)):
        husk_mark(cv, a, b)
    # 줄기 꼭대기를 덮는 잎. 이것이 없으면 나무가 위에서 톱으로 켠 것처럼 끊겨 보인다
    near = Cv(BW, BH)
    foliage(near, [(-4, 16, 24, 15, 0.0), (52, 13, 17, 11, 0.0), (22, 17, 22, 14, 0.08), (486, 14, 24, 14, -0.02), (440, 10, 16, 9, 0.0), (463, 14, 20, 12, 0.06)], [WATER[0], LEAF[0], HEAL[0], HEAL[1]], 9899, 0.4, (3.4, 2.6))
    r = rng(9898)
    leafy = np.argwhere(alpha(near))
    for b, a in leafy[r.choice(len(leafy), 70, replace=False)]:
        coin(near, int(a), int(b), int(r.integers(4)), HEAL[1] if b > 12 and r.random() < 0.6 else HEAL[0], LEAF[0])
    over(cv, near, INK, True)
    # 맨 위는 한 빛깔이라야 화면이 높을 때 위로 이어진다
    x, y = mesh(BW, BH)
    lay(cv, y * 0, [LEAF[0]], (y < lumps(9902, 6, 11, 8)) & (y + fbm(x, y, 3, 2.4, 9903, 2) * 8 < 14))
    lay(cv, y * 0, [WATER[0]], y < lumps(9900, 2, 9, 8))
    # 은하수 위로 트인 자리에도 잎 끝이 늘어져야 화면이 뚝 잘려 보이지 않는다
    r = rng(9906)
    for i in range(322, 430, 4):
        coin(cv, i, 6 + int(r.integers(0, 4)), int(r.integers(4)), HEAL[0] if r.random() < 0.6 else LEAF[0], LEAF[0])
    # 등 아래의 불빛 웅덩이
    u, v, _ = ground_uv()
    n = fbm(u, v, 12, 1.6, 9904, 2) - 0.5
    for a, b in ((74, 168), (418, 164)):
        d = np.hypot((x - a) / 34, (y - b) / 9) + n * 0.7
        lay(cv, clean((d < 0.55).astype(float), 1), [LEAF[2], LEAF[3]], (y > 112) & (clean((d < 1).astype(float), 2) > 0))
    # 앞쪽 귀퉁이의 웃자란 풀과 나팔꽃
    for a, b, q in ((58, 236, 12), (420, 236, 12), (76, 240, 9), (402, 240, 9)):
        within(cv, a - 20, b - 24, 40, 30, lambda c: turf(c, 20, 21, q, 9, 9905 + a))
    for a, b, q, z in ((56, 226, 5.4, 0), (66, 232, 4, 1), (424, 227, 5.4, 0), (412, 233, 4, 1)):
        glory(cv, a, b, q, 60 if a < 240 else 120, 0.85, (VIOLET, INDIGO)[z], turn=a * 0.1)
    p = props()
    for name, px, py in (("lamp2", 58, 122), ("lamp1", 404, 118), ("husk", 440, 140), ("mat", -4, 158), ("drum", 6, 200), ("stand", 428, 190)):
        one = p[f"{ID}_{name}"]
        cv.oval(px + 2, py + one.h - 4, one.w - 4, 6, LEAF[0])
        paste_in(cv, one, px, py)
    r = rng(9910)
    for k in range(60):
        px, py = int(r.integers(8, BW - 8)), int(r.triangular(34, 90, 200))
        if 66 < px < 414 and py > 110 or 150 < px < 326 and py > 40:
            continue
        firefly(cv, px, py, (1, 0, 2, 1, 3)[k % 5])
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]


def lord() -> tuple[Image.Image, int, int]:
    """왕의 첫 장과 발이 닿는 자리"""
    box = json.loads((SHEETS / "boss_cicadaking.json").read_text(encoding="utf-8"))
    return cell("boss_cicadaking.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(9950)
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
    put_ = [(ps[f"{ID}_{n}"].im, i, j) for n, i, j in (
        ("seat", 11, 3), ("lamp0", 5, 2), ("lamp1", 15, 5), ("husk", 3, 5), ("stand", 5, 4), ("glory0", 7, 4), ("mat", 14, 8), ("drum", 3, 7), ("glory1", 16, 7), ("lamp2", 11, 9),
        ("mat", 6, 9), ("husk", 14, 10), ("drum", 7, 10), ("stand", 12, 10), ("glory0", 4, 8))]
    put_.append((chest(False).im, 11, 7))
    put_ += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 5), (9, 7), (6, 6), (7, 8)))]
    put_ += [(cell(f"mobs_{ID}.png", 0, k % 4, 48, 48), i, j) for k, (i, j) in enumerate(((5, 5), (14, 6), (13, 7), (10, 9), (15, 9)))]
    lordly, ox, oy = lord()
    if king:
        put_.append((lordly, 11, 4))
    for im, i, j in sorted(put_, key=lambda q: q[2]):
        px, py = i * T + 12, (j + 2) * T + 21
        if im is lordly:
            shade_oval(cv, px, py, 60, 12)
            paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
            continue
        if im.size == (48, 48):
            shade_oval(cv, px, py, 18, 6)
            py += 3
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(back: Cv, king: bool) -> Cv:
    cv = back.copy()
    name = f"mobs_{ID}.png"
    who = [(cell("heroes_battle.png", 0, k, 64, 64), 32, 61, px, py) for k, (px, py) in enumerate(((198, 176), (196, 226), (132, 138), (128, 206)))]
    if king:
        who += [(*lord(), 336, 200)]
        who += [(cell(name, 0, k, 48, 48), 24, 45, px, py) for k, px, py in ((0, 262, 160), (3, 266, 224))]
    else:
        who += [(cell(name, 0, k % 4, 48, 48), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        cv.paste(im, px - ox, py - oy)
    return cv


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2)) for i in range(n)}
PROP_SIZES = {"husk": (38, 52), "drum": (42, 38), "glory0": (42, 50), "glory1": (42, 50), "lamp0": (28, 48), "lamp1": (28, 48), "lamp2": (28, 48), "mat": (60, 38), "stand": (50, 50), "seat": SEAT}


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥과 벽 윗면을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 24, T * 9), rng(9960)
    for j in range(9):
        for i in range(24):
            cv.paste(ts[f"{ID}_floor{r.integers(6)}" if i < 15 else f"{ID}_top{r.integers(2)}"], i * T, j * T)
    return cv


def main() -> None:
    ts, ps, back = tiles(), props(), bg()
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=LEAF[2])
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
    flat_top(back, f"bg_{ID}")
    tim, tpos = atlas(ts, width=264, pad=1)
    pim, ppos = atlas(ps, width=160, pad=1)
    for im, n in ((tim, f"tiles_{ID}"), (pim, f"props_{ID}"), (back.im, f"bg_{ID}")):
        check(im, n)
    save(tim, f"tiles_{ID}.png", tpos)
    save(pim, f"props_{ID}.png", ppos)
    save(back.im, f"bg_{ID}.png")


if __name__ == "__main__":
    main()
