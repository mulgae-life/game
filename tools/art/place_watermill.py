"""물레방앗간(물레방아 수달이 스스로 바퀴를 돌리는 방앗간)의 타일, 소품, 전투 배경을 그린다.

실행: python3 tools/art/place_watermill.py [미리보기 폴더]
- 출력: public/assets/의 tiles_watermill·props_watermill(png)와 bg_watermill.png, tools/art/sheets/의 json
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
from place_granary import cut, turned
from place_oldhouse import PLAN, gather, wide
from place_snakepit import ball, over, timber
from region_goblin import cell, shade_oval
from world import (BH, BW, HORIZON, T, alpha, check, chest as coffer, clean, clipped, fbm, flat_top, gate, glow_at, ground_uv, ink, lay, mesh,
                   paste_in, rng, spots)

ID = "watermill"
HAIR, ROCK, DIRT, PAPER, IVORY, SKIN = PAL["hair"], PAL["rock"], PAL["dirt"], PAL["paper"], PAL["ivory"], PAL["skin"]
STEEL, BRASS, RED, NIGHT, FIRE, BLUE = PAL["steel"], PAL["brass"], PAL["red"], PAL["night"], PAL["fire"], PAL["blue"]
LACQ, FOX, LEAF, GRASS, PURPLE, ROSE = PAL["lacquer"], PAL["fox"], PAL["leaf"], PAL["grass"], PAL["purple"], PAL["rose"]
WHITE, GLOW = PAL["mono"][2], PAL["glow"][0]

# 어두운 색에서 밝은 색 순서. 물에 젖은 통나무
WET = [HAIR[0], LACQ[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
# 등불을 바로 받는 통나무
LOG = [LACQ[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4], PAPER[2]]
# 톱니와 바퀴. 벽보다 밝고 노랗다
COG = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
STREAM = [BLUE[1], BLUE[2], BLUE[3], BLUE[4], STEEL[4], WHITE]
FLOUR = [IVORY[1], ROCK[5], IVORY[2], IVORY[3], WHITE]
STONE = [STEEL[0], IVORY[0], STEEL[2], IVORY[1], STEEL[3], IVORY[2]]
# 맷돌의 검은 돌
BASALT = [STEEL[0], IVORY[0], STEEL[1], IVORY[0], STEEL[2], IVORY[1]]
STRAW = [DIRT[1], DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
# 마루에 어린 물빛에서 가장 밝은 자리
WATER_LIGHT = STEEL[4]
IRON = [INK, STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
# 왕의 바퀴에 달린 물받이 여섯의 빛깔
SIX = [(BLUE[2], BLUE[3]), (LEAF[2], LEAF[3]), (BRASS[1], BRASS[2]), (RED[1], RED[2]), (IVORY[1], IVORY[3]), (PURPLE[2], PURPLE[3])]


# ---------------------------------------------------------------- 함께 쓰는 붓

def log_wall(cv: Cv, rows: list[tuple[int, int]], ramp: list[str], seed: int, light: np.ndarray | float = 0.0, calm: np.ndarray | float = 1.0,
             mask: np.ndarray | None = None) -> None:
    """가로로 쌓은 통나무. rows는 한 토막의 위와 아래, calm은 결의 세기(타일 끝에서 0이면 이웃과 이어진다)"""
    x, y = mesh(cv.w, cv.h)
    for k, (a, b) in enumerate(rows):
        m = (y >= a) & (y < b)
        if mask is not None:
            m &= mask
        s = (y - (a + b - 1) / 2) / ((b - a) / 2)
        n = (fbm(x + k * 31, y + k * 7, 11, 1.7, seed, 2) - 0.5) * calm
        crack = np.abs(fbm(x + k * 17, y + 40, 24, 2.6, seed + 1, 1) - 0.5) < 0.03
        lev = 3.3 - s * 1.7 - 0.8 * s * s + n * 2.6 - crack * (np.asarray(calm) > 0.9) * 1.2 + light
        lev = np.where(y == b - 1, np.minimum(lev, 0.9), lev)
        lay(cv, clean(np.clip(np.floor(lev), 0, len(ramp) - 1)), ramp, m)


def log_end(cv: Cv, cx: float, cy: float, r: float, seed: int) -> None:
    """통나무의 잘린 끝. 나이테가 보인다"""
    x, y = mesh(cv.w, cv.h)
    d = np.hypot(x - cx, (y - cy) * 1.02) + (fbm(x, y, 3, 3, seed, 1) - 0.5) * 0.9
    one = Cv(cv.w, cv.h)
    ring = np.where(d > r - 1.3, 1, np.where((d % 2.6) < 0.9, 3, 4))
    lay(one, np.where(d < 1, 2, ring), [WET[0], DIRT[1], DIRT[2], DIRT[4], PAPER[2]], d < r)
    over(cv, one)


def cog(cv: Cv, cx: float, cy: float, r: float, teeth: int, turn: float, ramp: list[str], seed: int, spokes: int = 4, light: np.ndarray | float = 0.0,
        hub: list[str] = BRASS, line: str = INK, edge: bool = True) -> None:
    """나무 톱니바퀴. turn은 돌아간 각도(라디안). 살 사이는 뒤가 비친다"""
    x, y = mesh(cv.w, cv.h)
    dx, dy = x - cx, y - cy
    d, a = np.hypot(dx, dy), np.arctan2(dy, dx) - turn
    deep = max(2.0, r * 0.15)
    f = (a * teeth / (2 * math.pi)) % 1
    # 이의 끝은 뿌리보다 좁다
    tooth = np.abs(f - 0.5) < 0.30 - np.clip((d - (r - deep)) / deep, 0, 1) * 0.06
    body = r - deep
    band = max(2.6, r * 0.25)
    rim = (d < body) & (d > body - band)
    q = (a * spokes / (2 * math.pi)) % 1 * 2 * math.pi / spokes
    off = np.minimum(q, 2 * math.pi / spokes - q)
    thick = max(1.2, r * 0.085)
    ray = (np.sin(np.minimum(off, math.pi / 2)) * d < thick) & (d < body - band + 1)
    core = d < max(2.4, r * 0.24)
    m = rim | (tooth & (d <= r) & (d >= body)) | ray | core
    slope = -(dx * 0.55 + dy * 0.83) / r
    n = fbm(d * 1.4 + 50, a * r * 0.32 + 90, 2, 5, seed, 2) - 0.5
    lev = 2.7 + slope * 1.0 + n * 1.6 + light
    # 테의 바깥 모서리와 안쪽 모서리에 걸린 빛과 그늘
    lev = np.where(rim & (d > body - 1.3), lev + slope * 1.3 - 0.4, lev)
    lev = np.where(rim & (d < body - band + 1.2), lev - slope * 1.4 - 0.4, lev)
    lev = np.where((d >= body), lev + 0.7 * slope + 0.3, lev)
    # 쪽나무를 이어 붙인 자리
    seam = rim & (np.abs(((a * spokes / (2 * math.pi) + 0.5) % 1) - 0.5) * 2 * math.pi / spokes * d < 0.55) & (r > 12)
    lev = np.where(seam, lev - 1.5, lev)
    one = Cv(cv.w, cv.h)
    lay(one, np.clip(np.floor(lev), 0, len(ramp) - 1), ramp, m)
    if r > 9:
        lay(one, d * 0, [ramp[0]], (np.abs(d - max(2.4, r * 0.24) - 0.6) < 0.7) & m)
    ball(one, cx, cy, max(1.8, r * 0.17), max(1.8, r * 0.17), hub, 0.08)
    if r > 14:
        for k in range(spokes):
            t = turn + (k + 0.5) * 2 * math.pi / spokes
            px, py = round(cx + math.cos(t) * (body - band / 2)), round(cy + math.sin(t) * (body - band / 2))
            one.rect(px, py, 2, 2, hub[1]).px(px, py, hub[3])
    if edge:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def mill_wheel(cv: Cv, cx: float, cy: float, r: float, turn: float, ramp: list[str], seed: int, pans: int = 12, light: np.ndarray | float = 0.0,
               six: bool = False, line: str = INK) -> None:
    """물을 받아 도는 큰 바퀴. 두 겹의 테 사이에 물받이가 비스듬히 끼어 있다"""
    x, y = mesh(cv.w, cv.h)
    dx, dy = x - cx, y - cy
    d, a = np.hypot(dx, dy), np.arctan2(dy, dx) - turn
    w = max(1.4, r * 0.055)
    outer, inner = (d <= r) & (d > r - 2 * w), (d < r * 0.76) & (d > r * 0.76 - 1.7 * w)
    gap = (d <= r - 2 * w) & (d >= r * 0.76)
    # 물받이는 바깥으로 갈수록 도는 쪽으로 기운다
    b = a + (d / r - 0.76) * 1.3
    f = (b * pans / (2 * math.pi)) % 1
    pan = gap & (np.minimum(f, 1 - f) * 2 * math.pi / pans * d < max(0.9, r * 0.028))
    slope = -(dx * 0.55 + dy * 0.83) / r
    n = fbm(d * 1.2 + 50, a * r * 0.3 + 90, 2, 6, seed, 2) - 0.5
    lev = 2.9 + slope * 1.2 + n * 1.7 + light
    lev = np.where(d > r - w * 0.8, lev + slope * 0.9, lev)
    q = (a * 8 / (2 * math.pi)) % 1 * math.pi / 4
    ray = (np.sin(np.minimum(q, math.pi / 4 - q)) * d < max(0.9, r * 0.036)) & (d < r * 0.74)
    one = Cv(cv.w, cv.h)
    if six:
        k = np.floor((b * 6 / (2 * math.pi)) % 6).astype(int)
        lay(one, k * 2 + (d > r * 0.86), [c for p in SIX for c in p], gap)
    else:
        # 물받이에 담긴 물
        lay(one, np.clip(np.floor(1.2 + f * 2.2 + slope), 0, 3), [INK, *STREAM[:3]], gap)
    lay(one, np.clip(np.floor(lev), 0, len(ramp) - 1), ramp, outer | inner | pan | ray)
    lay(one, d * 0, [ramp[0]], ((np.abs(d - r + 2 * w) < 0.6) | (np.abs(d - r * 0.76) < 0.5)) & (outer | inner | gap))
    core = d < r * 0.17
    lay(one, np.clip(np.floor(3 + slope * 12), 0, len(ramp) - 1), ramp, core)
    ball(one, cx, cy, r * 0.10, r * 0.10, IRON[1:], 0.1)
    over(cv, one, line)


def fall(cv: Cv, x0: float, x1: float, y0: float, y1: float, seed: int, wider: float = 0.0, light: np.ndarray | float = 0.0, foam: bool = True) -> np.ndarray:
    """떨어지는 물. 결이 세로로 길고 끝이 하얗게 부서진다"""
    x, y = mesh(cv.w, cv.h)
    t = np.clip((y - y0) / max(1, y1 - y0), 0, 1)
    wob = (fbm(x * 0 + 5, y, 9, 6, seed, 2) - 0.5) * 2.4
    a, b = x0 - wider * t + wob, x1 + wider * t - wob
    m = (x >= a) & (x <= b) & (y >= y0) & (y < y1)
    n = fbm(x, y, 2.3, 26, seed + 1, 2) - 0.5
    q = np.minimum(x - a, b - x)
    lev = 2.5 + n * 4.6 + light + (q < 1) * 0.9 - (np.abs(q - 2) < 0.8) * 0.5 + (y < y0 + 2) * 1.2 + np.clip((t - 0.8) / 0.2, 0, 1) * 1.3 * foam
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), STREAM, m)
    return m


def spill(cv: Cv, x0: float, y0: float, dx: float, y1: float, half: float, seed: int) -> None:
    """물받이의 턱을 넘어 포물선으로 떨어지는 물줄기. 위에서 뚝 잘린 기둥이 되면 파란 관으로 보인다"""
    x, y = mesh(cv.w, cv.h)
    t = np.clip((y - y0) / (y1 - y0), 0, 1)
    mid = x0 + dx * np.sqrt(t)
    wd = half * (0.75 + 0.7 * t) + (fbm(x * 0 + 7, y, 9, 5, seed, 2) - 0.5) * 1.6
    m = (np.abs(x - mid) <= wd) & (y >= y0 + np.abs(x - x0) * 0.5) & (y < y1)
    n = fbm(x - mid + 30, y, 1.8, 16, seed + 1, 2) - 0.5
    lev = 2.6 + n * 4.4 + (np.abs(x - mid) > wd - 1.1) * 0.8 + np.clip(0.12 - t, 0, 0.12) * 12 + np.clip(t - 0.8, 0, 1) * 6
    lay(cv, clean(np.clip(np.floor(lev), 0, 5)), STREAM, m)


def splash(cv: Cv, cx: float, y: float, w: float, seed: int, tall: float = 6) -> None:
    """물이 떨어져 튀는 거품"""
    r = rng(seed)
    one = Cv(cv.w, cv.h)
    for k in range(max(4, round(w / 4))):
        px = cx + (r.random() - 0.5) * w
        q = 1.6 + r.random() * tall * 0.42
        ball(one, px, y - r.random() * tall * 0.4 * (1 - abs(px - cx) / w), q * 1.3, q, [BLUE[3], BLUE[4], STEEL[4], WHITE, WHITE], 0.12)
    cv.paste(one, 0, 0)
    for _ in range(round(w / 3)):
        px, py = round(cx + (r.random() - 0.5) * w * 1.3), round(y - tall * (0.5 + r.random()))
        cv.px(px, py, WHITE if r.random() < 0.5 else BLUE[4])


def flume(cv: Cv, x0: int, x1: int, y: int, h: int, seed: int, ramp: list[str] = COG, light: np.ndarray | float = 0.0, ends: tuple[bool, bool] = (True, True)) -> None:
    """물이 흐르는 나무 홈통. 위에서 조금 내려다보아 물낯이 보인다. h는 앞판의 높이"""
    gx, gy = mesh(cv.w, cv.h)
    one = Cv(cv.w, cv.h)
    on = (gx >= x0) & (gx < x1)
    n = fbm(gx, gy, 13, 1.6, seed, 2) - 0.5
    lay(one, 1.6 + light + n * 1.5, ramp, on & (gy >= y) & (gy < y + 1))
    k = fbm(gx, gy, 8, 1.2, seed + 1, 2) - 0.5
    lay(one, clean(np.clip(np.floor(2.2 + k * 5), 0, 4)), STREAM, on & (gy >= y + 1) & (gy < y + 4))
    s = (gy - y - 4) / h
    lay(one, clean(np.clip(np.floor(4.4 - s * 2.6 + n * 1.8 + light), 0, len(ramp) - 1)), ramp, on & (gy >= y + 4) & (gy < y + 4 + h))
    one.rect(x0, y + 3 + h, x1 - x0, 1, ramp[0])
    for i in range(x0 + 7, x1 - 3, 26):
        one.rect(i, y + 4, 2, h, IRON[2]).rect(i, y + 4, 1, h, IRON[3]).px(i, y + 5, IRON[4])
    for i, e in ((x0, ends[0]), (x1 - 2, ends[1])):
        if e:
            one.rect(i, y - 1, 2, h + 5, ramp[3]).rect(i, y - 1, 2, 1, ramp[5]).rect(i, y + h + 3, 2, 1, ramp[0])
    over(cv, one)


def drum(cv: Cv, cx: float, top: float, bot: float, rx: float, ry: float, ramp: list[str], seed: int, bias: float = 0.0) -> None:
    """납작한 돌기둥. 윗면은 타원이고 온몸에 숭숭 뚫린 구멍이 있다"""
    x, y = mesh(cv.w, cv.h)
    one = Cv(cv.w, cv.h)
    s = np.clip((x - cx) / rx, -1, 1)
    # 타원의 꼭대기에 한 픽셀이 뾰족하게 남지 않도록 조금 줄인다
    arc = np.sqrt(1 - s * s) * ry * 0.96
    side = (np.abs(x - cx) <= rx) & (y >= top) & (y <= bot + arc)
    n = fbm(x, y, 3, 3, seed, 2) - 0.5
    lay(one, clean(np.clip(np.floor(2.5 - s * 1.6 + n * 1.2 + bias), 0, 5)), ramp, side)
    face_ = np.hypot(x - cx, (y - top) * rx / (ry * 0.96)) <= rx
    lay(one, clean(np.clip(np.floor(4.3 - s * 0.7 + n * 1.2 + bias), 0, 5)), ramp, face_)
    lay(one, x * 0, [ramp[5]], face_ & ~np.roll(face_, -1, 0) & (s < 0.5))
    on = alpha(one)
    for i, j in spots(seed, 60, 1, cv.w - 1, 4.2):
        if j < cv.h and on[j, i] and not face_[min(cv.h - 1, j + 1), i]:
            one.px(i, j, ramp[0])
    over(cv, one)


# ---------------------------------------------------------------- 타일

BASE, SEAM = ROCK[5], ROCK[4]


def floor(var: int, plain: bool = False) -> Cv:
    """쌀겨와 가루가 앉은 마루. 널은 세로로 달리고 이음매는 가루에 묻혀 끊긴다"""
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, BASE)
    r = rng(9010, var)
    # 결
    # 결은 널에 하나만 둔다. 잿빛 세로줄이 많으면 비가 내리는 듯하다
    for a, b in ((0, 10), (12, 22)):
        i, j, ln = int(r.integers(a + 2, b - 1)), int(r.integers(1, 15)), int(r.integers(5, 9))
        cv.rect(i, j, 1, ln, IVORY[1])
    # 이음매. 가루가 메운 자리는 널마다 다르고, 메우지 않은 널도 있어야 끊긴 자리가 가로줄로 모이지 않는다
    for k, i in enumerate((11, 23)):
        cv.rect(i, 0, 1, T, SEAM)
        if (var + k) % 3:
            j, ln = int(r.integers(1, 18)), int(r.integers(3, 6))
            cv.rect(i, j, 1, ln, BASE)
    if not plain and var in (1, 4):
        i, j = ((0, 14), (12, 7))[var == 4]
        cv.rect(i, j, 11, 1, SEAM).px(i + 2, j - 2, SEAM).px(i + 8, j - 2, SEAM).px(i + 2, j + 2, SEAM).px(i + 8, j + 2, SEAM)
    # 비로 쓸다 남은 가루. 둥근 얼룩으로 두면 24px마다 같은 돌이 놓인 듯해, 가늘게 쓸린 줄로 한 장에만 둔다
    if not plain and var == 2:
        for i, j, ln in ((14, 5, 5), (12, 6, 4), (3, 15, 5), (5, 16, 3)):
            cv.rect(i, j, ln, 1, IVORY[2])
    # 쌀겨. 흰 낟알은 두 장에만 둔다. 장마다 있으면 24px 간격의 점줄이 된다
    for k, (i, j) in enumerate(spots(9030 + var, 4, 1, T - 3, 7)):
        white = k == 0 and var in (0, 3)
        cv.px(i, j, IVORY[3] if white else (DIRT[4], IVORY[2], PAPER[1])[k % 3]).px(i + 1, j, IVORY[2] if white else (DIRT[4], IVORY[2], DIRT[4])[k % 3])
    return cv


def extra(var: int) -> Cv:
    cv = floor(var + 6, plain=True)
    if var == 0:
        # 쏟아진 쌀 한 줌
        cv.grid(3, 7, [
            ".......ww.........",
            ".....wwwiww.......",
            "....wwiwwwiw......",
            "...wiwwwiwwww.....",
            "..wwwwiwwwiwwi....",
            ".iwiwwwwjwwwiwij..",
            ".jiwwjwiwwjwijij..",
            "..ddjijijijijjdd..",
            "....dddddddddd....",
        ], {"w": WHITE, "i": IVORY[3], "j": IVORY[2], "d": ROCK[3]})
        for i, j in ((2, 10), (5, 18), (19, 9), (20, 16), (14, 18), (6, 5), (16, 4)):
            cv.rect(i, j, 2, 1, WHITE).rect(i, j + 1, 2, 1, ROCK[3])
        return cv
    # 부러진 널 두 장의 틈으로 마루 밑의 좁은 물길이 보인다. 두 널의 끝을 어긋내야 구멍으로 읽힌다. 네모나면 파란 판, 위가 어둡고 길면 작은 문으로 보인다
    cv.rect(11, 0, 1, T, SEAM).rect(23, 0, 1, T, SEAM)
    top = (9, 9, 8, 8, 9, 9, 10, 10, 9, 9, 9, 6, 5, 5, 6, 6, 5, 5, 5, 6, 6, 5)
    low = (18, 18, 17, 17, 18, 19, 19, 18, 18, 18, 18, 15, 15, 15, 14, 14, 15, 15, 16, 16, 15, 15)
    for k, (a, b) in enumerate(zip(top, low)):
        i = 1 + k
        cv.px(i, a - 1, IVORY[2]).px(i, a, DIRT[2]).px(i, a + 1, DIRT[0]).px(i, a + 2, INK).px(i, a + 3, BLUE[1]).rect(i, a + 4, 1, b - a - 4, BLUE[2])
        cv.px(i, b, DIRT[5]).px(i, b + 1, SEAM)
    for i, j, ln, c in ((2, 13, 6, BLUE[3]), (4, 15, 7, BLUE[4]), (3, 16, 4, BLUE[3]), (9, 12, 6, BLUE[3]), (13, 10, 6, BLUE[4]), (17, 11, 5, BLUE[3]), (14, 13, 5, BLUE[3]), (6, 15, 2, WHITE), (15, 10, 2, WHITE)):
        cv.rect(i, j, ln, 1, c)
    # 젖은 물갈퀴 발자국. 발가락 셋이 벌어지고 뒤꿈치가 좁다
    foot = ["g.g.g", "ggggg", ".ggg.", "..g.."]
    cv.grid(4, 1, foot, {"g": HAIR[3]}).grid(16, 19, foot, {"g": HAIR[3]})
    return cv


def wall_top(var: int) -> Cv:
    """이엉을 얹은 지붕. 지도의 절반을 덮으므로 밝기를 붙여 둔다.

    짚은 모두 아래로 눕는다. 좌우로 번갈아 기울이거나 타일 아래 끝에서 꺾으면 넓게 깔았을 때 ^ 무늬의 띠가 된다
    """
    cv = Cv(T, T)
    cv.rect(0, 0, T, T, ROCK[0])
    r = rng(9100, var)
    for k, (i, j) in enumerate(spots(9101 + var, 40, 0, T, 2.6)):
        ln, lean = int(r.integers(2, 5)), int(r.integers(0, 3)) == 0
        c = (HAIR[0], HAIR[0], INK, HAIR[0], HAIR[1], HAIR[0], HAIR[0], INK, HAIR[0], DIRT[0])[k % 10]
        cv.line([(i, j), (i + lean, j + ln)], c)
    return cv


# 벽 두 칸의 통나무와 물길. 모든 변종에서 같아 아무 번호나 이어진다
ROWS = [(4, 11), (11, 18), (18, 25), (37, 44)]
GUTTER = 26


def wall_column(var: int) -> tuple[Cv, Cv]:
    h = T * 2
    cv = Cv(T, h)
    x, y = mesh(T, h)
    calm = np.clip(np.minimum(x, T - 1 - x) / 4, 0, 1)
    log_wall(cv, ROWS, LOG, 9210 + var, -0.3, calm)
    # 처마 그늘과 들보
    for j, c in enumerate((INK, DIRT[4], DIRT[2], LACQ[0])):
        cv.rect(0, j, T, 1, c)
    r = rng(9240, var)
    if var == 0:
        # 옹이와 벽에 걸어 둔 체
        one = Cv(T, h)
        one.oval(4, 7, 15, 15, DIRT[1]).oval(4, 7, 14, 14, DIRT[4]).oval(6, 9, 11, 11, PAPER[0]).oval(6, 10, 11, 10, IVORY[2])
        for q in range(7, 17, 3):
            for p in range(10, 20, 3):
                one.px(q, p, ROCK[4]).px(q + 1, p + 1, ROCK[4])
        one.rect(11, 4, 1, 3, PAPER[2])
        over(cv, one)
    elif var == 1:
        # 벽 속에서 맞물려 도는 톱니
        cv.rect(1, 5, 22, 20, INK)
        # 통나무를 잘라 낸 단면. 없으면 벽에 붙인 검은 판으로 보인다
        cv.rect(0, 5, 1, 20, DIRT[1]).rect(23, 5, 1, 20, DIRT[3]).rect(1, 24, 22, 1, DIRT[4]).rect(1, 5, 22, 1, DIRT[0])
        for j in (11, 18):
            cv.rect(23, j, 1, 1, DIRT[0]).rect(0, j, 1, 1, DIRT[0])
        two = Cv(T, h)
        cog(two, 16.5, 18.5, 6, 8, 0.0, COG[1:], 9250, 4, 0.2)
        cog(two, 8.5, 12.5, 7.8, 10, 0.12, COG[1:], 9251, 4, 0.6)
        two = cut(two, (x < 1) | (x > 22) | (y < 6) | (y > 23))
        cv.paste(two, 0, 0)
    else:
        # 옹이 두 개와 통나무 사이에 낀 이끼
        cv.oval(5, 12, 5, 4, LOG[1]).oval(6, 13, 3, 2, LOG[4]).oval(15, 5, 4, 4, LOG[1]).px(16, 6, LOG[4])
        cv.grid(11, 17, [".l.ll.", "lmmlml", ".m..m."], {"l": GRASS[4], "m": GRASS[2]})
    # 벽을 따라 흐르는 물길
    g = GUTTER
    cv.rect(0, g - 1, T, 1, INK).rect(0, g, T, 1, DIRT[3]).rect(0, g + 1, T, 4, BLUE[2]).rect(0, g + 1, T, 1, BLUE[1])
    for j in (2, 3, 4):
        # 줄과 변종마다 물결의 자리를 옮긴다. 한쪽에 모이면 24px마다 같은 물결이 선다
        i, ln = (var * 7 + j * 9) % 14 + 1, int(r.integers(5, 9))
        cv.rect(i, g + j, ln, 1, BLUE[4] if j != 3 else BLUE[3])
        if (var + j) % 3 == 0:
            cv.px(i + 2, g + j, WHITE)
    for j, c in enumerate((DIRT[5], DIRT[4], DIRT[3], DIRT[2], DIRT[0], INK)):
        cv.rect(0, g + 5 + j, T, 1, c)
    i = int(r.integers(2, 12))
    cv.rect(i, g + 7, 7, 1, DIRT[2]).rect(i + 3, g + 6, 6, 1, DIRT[3])
    if var == 1:
        # 새는 물 한 줄기
        cv.rect(12, g + 5, 3, 13, BLUE[3]).rect(12, g + 5, 1, 13, BLUE[4]).rect(13, g + 9, 1, 6, WHITE)
        cv.grid(9, 43, ["..w.w..w.", ".wbwwbw..", "wbwwwbwbw"], {"w": WHITE, "b": BLUE[4]})
    elif var == 2:
        cv.rect(16, g + 5, 3, 5, IRON[2]).rect(16, g + 5, 1, 5, IRON[4]).px(17, g + 7, IRON[4])
        cv.px(6, g + 11, BLUE[4]).rect(6, g + 13, 1, 2, BLUE[3])
    # 벽 밑으로 밀려 쌓인 가루
    cv.rect(0, 44, T, 1, DIRT[0]).rect(0, 45, T, 2, DIRT[1]).rect(0, 47, T, 1, INK)
    if var == 0:
        lift = np.maximum(0, 3.4 - np.abs((x - 13) / 7.5) ** 2 * 2.4 + (fbm(x, x * 0, 3, 3, 9260 + var, 1) - 0.5) * 2.4)
        m = (y >= 47 - np.round(lift)) & (y < 47) & (x > 0) & (x < T - 1)
        lay(cv, x * 0, [IVORY[2]], m)
        lay(cv, x * 0, [IVORY[3]], m & ~np.roll(m, 1, 0))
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

def millstone() -> Cv:
    """맷돌. 두 짝 사이로 흰 가루가 흘러내려 짚방석에 쌓인다"""
    w, h = 46, 38
    cv = Cv(w, h)
    x, y = mesh(w, h)
    one = Cv(w, h)
    d = np.hypot((x - 22.5) / 21, (y - 29) / 7.4)
    lay(one, np.clip(np.floor(3.2 - (x - 22) / 24 + ((d * 7) % 1 < 0.35) * -1.2 + ((np.arctan2(y - 29, x - 22.5) * 9) % 1 < 0.3) * 0.7), 0, 5), STRAW, d < 1)
    over(cv, one)
    # 아래짝을 빙 둘러 쌓인 가루
    one = Cv(w, h)
    d = np.hypot((x - 22) / 18, (y - 28.5) / 5.6) + (fbm(x, y, 3, 3, 9301, 2) - 0.5) * 0.35
    lay(one, np.clip(np.floor(3.4 - (x - 22) / 14 - (y - 28) / 6), 1, 4), FLOUR, d < 1)
    over(cv, one, STRAW[1])
    # 아래짝이 위짝보다 넓고 돌이 어둡다. 두 짝의 폭이 같고 흰 가루가 옆을 덮으면 크림을 바른 케이크로 보인다
    drum(cv, 22, 20, 26, 16, 4.6, BASALT, 9302, -0.5)
    # 두 짝 사이로 밀려 나와 아래짝의 턱에 쌓인 가루
    one = Cv(w, h)
    d = np.hypot((x - 22) / 14.6, (y - 19.6) / 4.6) + (fbm(x, y, 3, 2, 9303, 1) - 0.5) * 0.25
    lay(one, (x > 26) + 0.0, [WHITE, IVORY[3]], (d < 1) & (y > 17))
    # 한쪽으로만 흘러내려 짚방석에 쌓인다
    one.poly([(11, 21), (17, 23), (18, 29), (9, 28)], WHITE).line([(17, 23), (18, 29)], IVORY[2]).line([(13, 24), (12, 28)], IVORY[3])
    cv.paste(one, 0, 0)
    ball(cv, 13, 30.5, 8, 3.4, FLOUR, 0.3)
    drum(cv, 22, 9, 15, 13, 4, BASALT, 9304, 0.5)
    # 쌀을 넣는 구멍
    cv.oval(18, 7, 8, 4, INK).oval(19, 8, 6, 3, IVORY[2]).rect(20, 8, 3, 1, WHITE)
    # 옆구리에 꽂아 위로 꺾은 손잡이
    one = Cv(w, h)
    timber(one, (32, 13), (42, 13), 1.6, COG, 9306, 0.2)
    over(cv, one)
    one = Cv(w, h)
    timber(one, (41, 15), (41, 2), 1.9, COG, 9305, 0.6)
    one.rect(39, 2, 4, 1, COG[5])
    over(cv, one)
    # 둘레에 튄 낟알
    cv.dots([(6, 27), (9, 31), (38, 28), (36, 32), (40, 30)], WHITE)
    return ink(cv)


def mortar() -> Cv:
    """디딜방아. 갈라진 끝을 밟으면 반대쪽 공이가 돌확을 찧는다"""
    w, h = 62, 42
    cv = Cv(w, h)
    # 뒤 버팀 기둥
    one = Cv(w, h)
    timber(one, (39, 37), (35, 11), 2, WET[1:] + [DIRT[4]], 9310, 0.2)
    over(cv, one)
    # 돌확과 쌀
    one = Cv(w, h)
    turned(one, 13, [(24, 11.5), (26, 12), (31, 10.5), (36, 8), (37, 9), (40, 9)], STONE, 9311, 0.2, 0.9)
    one.oval(2, 21, 23, 7, STONE[4]).oval(4, 22, 19, 5, INK).oval(5, 22, 17, 5, IVORY[2]).oval(6, 21, 14, 4, IVORY[3]).rect(9, 22, 6, 1, WHITE)
    over(cv, one)
    # 두 갈래 디딤판
    for a, b, s in (((38, 16), (56, 21), 1), ((37, 17), (57, 30), 2)):
        one = Cv(w, h)
        timber(one, a, b, 2.4, COG, 9312 + s, 0.4 if s == 2 else -0.3)
        over(cv, one)
    one = Cv(w, h)
    one.poly([(52, 26), (59, 30), (58, 34), (51, 30)], COG[3]).line([(52, 26), (59, 30)], COG[5]).line([(51, 30), (58, 34)], COG[1])
    over(cv, one)
    # 몸통
    one = Cv(w, h)
    timber(one, (4, 6), (42, 17), 3.4, COG, 9315, 0.3)
    over(cv, one)
    # 공이. 끝에 쇠를 씌웠다
    one = Cv(w, h)
    timber(one, (13, 4), (13, 20), 3, COG, 9316, 0.1)
    one.rect(10, 18, 7, 5, IRON[2]).rect(10, 18, 2, 5, IRON[4]).rect(16, 18, 1, 5, IRON[1]).rect(9, 2, 8, 3, COG[3]).rect(9, 2, 8, 1, COG[5])
    over(cv, one)
    for i in (20, 24):
        cv.line([(i, 7), (i - 1, 14)], PAPER[3]).line([(i + 1, 8), (i, 14)], PAPER[0])
    # 앞 기둥과 굴대
    one = Cv(w, h)
    timber(one, (30, 40), (34, 9), 2.4, COG, 9317, 0.4)
    ball(one, 33, 15, 2.6, 2.6, BRASS, 0.2)
    over(cv, one)
    one = Cv(w, h)
    one.rect(25, 38, 19, 3, COG[2]).rect(25, 38, 19, 1, COG[4])
    over(cv, one)
    # 튀어 오른 낟알
    cv.dots([(3, 18), (6, 15), (21, 17), (24, 19)], WHITE)
    return ink(cv)


CLOTH = [ROCK[3], ROCK[4], IVORY[1], IVORY[2], IVORY[3], WHITE]


def sack(cv: Cv, cx: float, base: float, rx: float, ht: float, seed: int, stripe: tuple[str, str], tied: bool = True) -> None:
    """불룩한 쌀자루. 목을 새끼줄로 묶었거나 열려서 쌀이 보인다"""
    x, y = mesh(cv.w, cv.h)
    t = np.clip((base - y) / ht, 0, 1.2)
    half = rx * np.interp(t, [0, 0.08, 0.35, 0.65, 0.86, 1.0], [0.82, 0.96, 1.0, 0.88, 0.62, 0.34] if tied else [0.84, 0.96, 1.0, 0.94, 0.88, 0.86])
    s = (x - cx) / half
    m = (np.abs(s) <= 1) & (y <= base) & (y >= base - ht)
    fold = np.sin(s * 5 + fbm(x, y, 5, 9, seed, 1) * 6) * np.clip(t * 1.2, 0.2, 1)
    lev = 3.6 - s * 1.3 - (1 - t) ** 3 * 1.6 + fold * 0.7
    one = Cv(cv.w, cv.h)
    lay(one, clean(np.clip(np.floor(lev), 0, 5)), CLOTH, m)
    band = m & (np.abs(y - (base - ht * 0.40) - (1 - s * s) * 1.4) < 1.3)
    lay(one, (s > 0.2) + 0.0, [stripe[1], stripe[0]], band)
    if tied:
        k = round(base - ht)
        one.poly([(cx - 5, k - 4), (cx - 1, k - 1), (cx + 1, k - 5), (cx + 2, k - 1), (cx + 6, k - 3), (cx + 2, k + 2), (cx - 2, k + 2)], CLOTH[3])
        one.line([(cx - 5, k - 4), (cx - 2, k + 1)], CLOTH[5]).rect(round(cx) - 3, k + 1, 7, 2, PAPER[1]).rect(round(cx) - 3, k + 1, 7, 1, PAPER[3])
    over(cv, one)
    if not tied:
        k = base - ht
        one = Cv(cv.w, cv.h)
        ball(one, cx, k + 0.5, rx * 0.84, 5.4, [IVORY[1], IVORY[1], IVORY[2], IVORY[3], WHITE], 0.02, 0.35)
        for i, j in ((-6, 0), (-2, -2), (3, -1), (5, 1), (0, 1), (-4, -3)):
            one.px(round(cx) + i, round(k) + j, IVORY[1]).px(round(cx) + i + 1, round(k) + j, WHITE)
        over(cv, one)
        one = Cv(cv.w, cv.h)
        lay(one, np.clip(np.floor(4.4 - s * 1.6), 1, 5), CLOTH, (np.abs(x - cx) < rx * 0.95) & (np.abs(y - k - 2.4 - np.sqrt(np.clip(1 - ((x - cx) / (rx * 0.95)) ** 2, 0, 1)) * 2) < 1.5))
        over(cv, one)


def sacks() -> Cv:
    w, h = 52, 42
    cv = Cv(w, h)
    sack(cv, 27, 34, 11.5, 27, 9321, (BLUE[1], BLUE[2]))
    sack(cv, 39, 39, 10.5, 23, 9322, (RED[0], RED[1]))
    sack(cv, 13.5, 39, 11.5, 20, 9323, (BLUE[1], BLUE[2]), False)
    # 쌀에 꽂은 됫박
    one = Cv(w, h)
    one.poly([(13, 11), (22, 9), (23, 16), (15, 18)], COG[2]).poly([(13, 11), (22, 9), (21, 12), (14, 14)], COG[4]).line([(13, 11), (22, 9)], COG[5]).line([(15, 13), (20, 12)], IVORY[3])
    over(cv, one)
    for i, j in ((3, 40), (6, 39), (25, 40), (28, 39), (30, 40)):
        cv.rect(i, j, 2, 1, WHITE)
    return ink(cv)


def gear(k: int) -> Cv:
    """받침대에 얹혀 도는 나무 톱니. 두 장은 이 반 칸만큼 돌아간 모습이다"""
    w, h = 44, 44
    cv = Cv(w, h)
    # 뒤 받침
    one = Cv(w, h)
    timber(one, (32, 42), (22, 20), 2.2, WET, 9330, 0.2)
    over(cv, one)
    cog(cv, 35, 31, 7.4, 8, -k * math.pi / 8 + 0.2, [DIRT[0], LACQ[2], SKIN[0], SKIN[1], SKIN[2], SKIN[3]], 9331, 4, 0.2)
    cog(cv, 19, 19, 18, 12, k * math.pi / 12, COG, 9332, 6, 0.3)
    one = Cv(w, h)
    timber(one, (9, 41), (18, 21), 2.4, COG, 9333, 0.5)
    ball(one, 19, 19, 3.6, 3.6, BRASS, 0.12)
    over(cv, one)
    one = Cv(w, h)
    one.rect(3, 39, 38, 4, COG[2]).rect(3, 39, 38, 1, COG[5]).rect(3, 42, 38, 1, COG[0]).rect(12, 40, 9, 1, COG[3])
    over(cv, one)
    return ink(cv)


def lamp(k: int) -> Cv:
    """톱니를 받침으로 쓴 기름등. 유리 둘레로 날리는 가루가 빛난다"""
    w, h = 24, 44
    cv = Cv(w, h)
    # 밑받침과 기둥
    one = Cv(w, h)
    one.oval(3, 37, 18, 6, COG[1]).oval(3, 36, 18, 6, COG[3]).oval(5, 36, 13, 4, COG[4])
    over(cv, one)
    one = Cv(w, h)
    timber(one, (12, 40), (12, 25), 2, COG, 9340, 0.4)
    over(cv, one)
    # 옆에서 본 톱니
    one = Cv(w, h)
    one.rect(3, 24, 18, 4, COG[2]).rect(3, 24, 18, 1, COG[5])
    for i in range(3, 21, 4):
        one.rect(i, 25, 2, 3, COG[4]).px(i, 25, COG[5])
    over(cv, one)
    # 놋 기름통
    one = Cv(w, h)
    turned(one, 11.5, [(18, 4), (20, 7), (22, 7.4), (23, 5.5)], [BRASS[0], BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]], 9341, 0.5, 0.2)
    over(cv, one)
    # 유리와 불꽃
    x, y = mesh(w, h)
    one = Cv(w, h)
    q = np.hypot((x - 11.5) / 5.6, (y - 12.5) / 6.6)
    lay(one, np.clip(np.floor(3.4 - np.hypot((x - 11.5) / 5.6, (y - 14) / 6.6) * (2.5 - k * 0.5)), 0, 3), [FOX[2], FIRE[3], FIRE[4], FIRE[4]], q < 1)
    over(cv, one)
    rows = [["...o..", "..oo..", "..oro.", ".oorr.", ".orrro", ".orrro", "..oro."], ["..o...", "..oo..", ".oro..", ".rroo.", "orrro.", "orrro.", ".oro.."]][k]
    cv.grid(9, 10, rows, {"o": FIRE[2], "r": FIRE[1]}).rect(8, 9, 1, 5, WHITE)
    # 쇠 갓과 고리
    one = Cv(w, h)
    one.poly([(6, 7), (9, 4), (14, 4), (17, 7)], IRON[2]).line([(6, 7), (9, 4), (12, 4)], IRON[4]).rect(6, 7, 12, 1, IRON[1])
    over(cv, one)
    cv.dots([(9, 3), (9, 2), (10, 1), (11, 1), (12, 1), (13, 1), (14, 2), (14, 3)], IRON[4])
    cv = ink(cv)
    # 빛에 뜬 가루는 외곽선 없이 찍는다
    cv.dots([((2, 9), (20, 5), (3, 17), (21, 14)), ((3, 6), (21, 9), (2, 14), (20, 18))][k], FIRE[4])
    return cv


def dumplings() -> Cv:
    """김이 오르는 떡판. 송편을 세 빛깔로 줄지어 놓았다"""
    w, h = 48, 38
    cv = Cv(w, h)
    for a in (8, 37):
        one = Cv(w, h)
        timber(one, (a, 27), (a, 36), 2.4, COG, 9350 + a, 0.0)
        over(cv, one)
    one = Cv(w, h)
    one.poly([(7, 15), (40, 15), (46, 25), (1, 25)], COG[4]).line([(7, 15), (40, 15)], COG[5]).rect(1, 25, 46, 5, COG[2]).rect(1, 25, 46, 1, COG[5]).rect(1, 29, 46, 1, COG[1])
    one.rect(8, 27, 12, 1, COG[3]).rect(26, 28, 13, 1, COG[3]).rect(11, 17, 22, 1, COG[3])
    over(cv, one)
    hue = [[ROCK[4], IVORY[2], IVORY[3], WHITE], [LEAF[2], LEAF[3], LEAF[4], GRASS[5]], [ROSE[0], ROSE[1], ROSE[2], GLOW]]
    for j, (cy, xs) in enumerate(((16, (11, 20, 29, 37)), (21, (8, 18, 28, 38)))):
        for i, cx in enumerate(xs):
            one = Cv(w, h)
            c = hue[(i + j) % 3]
            ball(one, cx + 0.5, cy + 0.5, 4.6, 3.6, c, 0.18)
            one.line([(cx - 2, cy + 1), (cx, cy + 2), (cx + 3, cy + 1)], c[0]).px(cx - 2, cy - 1, WHITE)
            over(cv, one)
    # 김. 굵기가 있는 물결 세 줄기
    for a, top, s in ((13, 3, 0.0), (24, 1, 2.0), (34, 4, 4.0)):
        for j in range(top, 12):
            i = a + round(math.sin(j * 0.75 + s) * 1.8)
            cv.rect(i, j, 2 if j > top + 1 else 1, 1, WHITE if j < 8 else IVORY[3])
    return ink(cv)


SEAT = (160, 142)


def seat() -> Cv:
    """벽을 뚫고 들어온 커다란 물레바퀴. 왕은 이 앞에서 제 바퀴를 굴리므로 위쪽 반원과 양옆이 보인다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    cx, cy, r = 80, 72, 60
    # 뚫린 구멍 너머의 밤과 쏟아지는 물
    n = fbm(x, y, 5, 5, 9401, 2) - 0.5
    hole = np.hypot((x - cx) / 64, (y - 74) / 66) + n * 0.10 < 1
    lay(cv, x * 0, [NIGHT[0]], hole & (y < 128))
    one = Cv(w, h)
    fall(one, 34, 126, 14, 124, 9402, 4)
    cv.paste(cut(one, ~hole | (np.hypot(x - cx, y - cy) > r - 2)), 0, 0)
    # 양옆에 남은 통나무 벽. 부러진 끝이 바퀴 쪽으로 들쭉날쭉하다
    tip = rng(9403).random(16)
    for k in range(9):
        a = 26 + k * 11
        ln = 15 + round(tip[k] * 7) + (6 if k > 6 else 0)
        for left in (True, False):
            q = ln if left else 15 + round(tip[k + 6] * 7) + (6 if k > 6 else 0)
            one = Cv(w, h)
            if left:
                timber(one, (3, a + 5), (3 + q, a + 5), 5.2, LOG, 9410 + k, 0.1, (0, 5))
            else:
                timber(one, (156 - q, a + 5), (156, a + 5), 5.2, LOG, 9430 + k, -0.3, (5, 0))
            over(cv, one)
    mill_wheel(cv, cx, cy, r, 0.18, COG, 9450, 16, -0.2)
    # 바퀴를 넘친 물이 물받이에서 휘어 떨어진다
    for a, b, dx, wd, s in ((34, 36, -7, 2.6, 1), (125, 34, 8, 2.8, 2), (138, 62, 4, 2.0, 3)):
        one = Cv(w, h)
        spill(one, a, b, dx, 124, wd, 9460 + s)
        over(cv, one, BLUE[1])
    # 물길. 오른쪽 위에서 들어와 바퀴 꼭대기에 물을 붓는다
    one = Cv(w, h)
    flume(one, 84, 157, 3, 8, 9470, COG, 0.3, (False, False))
    over(cv, one)
    one = Cv(w, h)
    spill(one, 81, 2, -8, 27, 6.5, 9471)
    over(cv, one, BLUE[1])
    splash(cv, 73, 25, 28, 9472, 7)
    # 홈통을 받친 기둥과 매달린 물통
    one = Cv(w, h)
    timber(one, (149, 128), (149, 15), 4.4, COG, 9473, -0.2)
    over(cv, one)
    one = Cv(w, h)
    timber(one, (11, 128), (11, 12), 4.4, COG, 9474, 0.4)
    over(cv, one)
    one = Cv(w, h)
    timber(one, (2, 15), (54, 9), 3.6, COG, 9475, 0.3)
    over(cv, one)
    # 왼쪽 기둥의 톱니 둘
    cog(cv, 20, 92, 17, 12, 0.1, COG, 9480, 6, 0.4)
    cog(cv, 21, 63, 11, 8, 0.2, COG, 9481, 4, 0.1)
    # 오른쪽 기둥의 등
    one = Cv(w, h)
    lantern(one, 141, 44, 8, 10)
    one.line([(149, 27), (141, 28), (141, 32)], IRON[3])
    over(cv, one)
    # 물이 떨어져 고이는 나무 웅덩이
    one = Cv(w, h)
    basin = (y >= 118 + 0) & (y < 128) & (np.abs(x - cx) < 72 - (y < 120) * 3)
    k = fbm(x, y, 9, 1.6, 9482, 2) - 0.5
    lay(one, clean(np.clip(np.floor(2.4 + k * 5), 0, 4)), STREAM, basin)
    over(cv, one)
    for a, wd, s in ((33, 22, 1), (128, 22, 2), (20, 14, 3), (140, 12, 4)):
        splash(cv, a, 121, wd, 9484 + s, 7)
    one = Cv(w, h)
    timber(one, (3, 133), (157, 133), 6, COG, 9490, 0.4)
    for i in (22, 62, 102, 138):
        one.rect(i, 127, 4, 13, IRON[2]).rect(i, 127, 1, 13, IRON[4]).rect(i + 3, 127, 1, 13, IRON[1]).px(i + 1, 130, IRON[4]).px(i + 1, 136, IRON[4])
    over(cv, one)
    for a in (8, 150):
        log_end(cv, a, 133, 7.4, 9491 + a)
    # 왕의 바퀴와 같은 여섯 빛깔의 물통
    for i, a in enumerate((28, 39, 50)):
        bucket(cv, a, 20 - i, SIX[i])
    for i, a in enumerate((96, 108, 120)):
        bucket(cv, a, 22, SIX[i + 3])
    return ink(cv)


def bucket(cv: Cv, cx: int, y: int, c: tuple[str, str]) -> None:
    """끈에 매단 작은 물통"""
    one = Cv(cv.w, cv.h)
    one.poly([(cx - 4, y), (cx + 4, y), (cx + 3, y + 8), (cx - 3, y + 8)], c[0]).rect(cx - 3, y + 1, 3, 7, c[1]).rect(cx - 4, y, 9, 1, STREAM[4]).rect(cx - 3, y + 5, 7, 1, IRON[3])
    over(cv, one)
    cv.line([(cx - 4, y - 1), (cx, y - 6), (cx + 4, y - 1)], PAPER[2])


def lantern(cv: Cv, cx: int, cy: int, rx: int, ry: int) -> None:
    """매다는 기름등. 쇠 갓과 놋 받침 사이의 유리가 환하다"""
    x, y = mesh(cv.w, cv.h)
    one = Cv(cv.w, cv.h)
    d = np.hypot((x - cx) / rx, (y - cy) / ry)
    lay(one, np.clip(np.floor(4.3 - np.hypot((x - cx) / rx, (y - cy - ry * 0.15) / ry) * 3.4), 0, 4), [FOX[1], FOX[2], FIRE[3], FIRE[4], WHITE], (d < 1) & (np.abs(y - cy) < ry * 0.82))
    a, b = round(cy - ry * 0.82), round(cy + ry * 0.82)
    one.poly([(cx - rx + 1, a + 1), (cx - 2, a - 3), (cx + 2, a - 3), (cx + rx - 1, a + 1)], IRON[2]).line([(cx - rx + 1, a + 1), (cx - 2, a - 3)], IRON[4])
    one.rect(cx - rx + 2, b - 1, 2 * rx - 3, 2, BRASS[1]).rect(cx - rx + 2, b - 1, rx, 1, BRASS[3])
    for i in (-rx // 2, rx // 2):
        one.line([(cx + i, a + 1), (cx + i, b - 1)], FOX[1])
    over(cv, one)


def props() -> dict[str, Cv]:
    out = {"millstone": millstone(), "mortar": mortar(), "sacks": sacks(), "gear0": gear(0), "gear1": gear(1), "lamp0": lamp(0), "lamp1": lamp(1),
           "dumplings": dumplings(), "seat": seat()}
    return {f"{ID}_{n}": c for n, c in out.items()}


# ---------------------------------------------------------------- 전투 배경

LAMPS = [(66, 20, 7, 9), (148, 34, 7, 9), (332, 34, 7, 9), (414, 20, 7, 9)]
DARKCOG = [HAIR[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
FLOOR = [HAIR[2], ROCK[3], HAIR[3], ROCK[4], IVORY[1], ROCK[5], IVORY[2]]
MID = 240


def otter(cv: Cv, x0: int, y0: int) -> None:
    """바퀴 위를 달리는 수달. 왕의 그림과 같은 밤색 털, 흰 주둥이, 볏짚 조끼, 떡메다"""
    x, y = mesh(cv.w, cv.h)
    fur = [DIRT[0], DIRT[1], SKIN[0], SKIN[0], SKIN[1]]

    def limb(pts: list[tuple[float, float, float]], bias: float = 0.0) -> None:
        """마디마다 굵기가 다른 팔다리. 빛은 왼쪽 위에서 온다"""
        near, lev = np.full(x.shape, 9.0), np.zeros(x.shape)
        for (ax, ay, ar), (bx, by, br) in zip(pts, pts[1:]):
            for t in np.linspace(0, 1, 16):
                r = ar + (br - ar) * t
                nx, ny = (x - x0 - ax - (bx - ax) * t) / r, (y - y0 - ay - (by - ay) * t) / r
                d = np.hypot(nx, ny)
                lev = np.where(d < near, 2.6 - nx * 1.3 - ny * 1.9 + bias, lev)
                near = np.minimum(near, d)
        one = Cv(cv.w, cv.h)
        lay(one, np.clip(np.floor(lev), 0, 4), fur, near < 1)
        over(cv, one)
    # 굵은 꼬리, 뒷다리, 몸통, 앞으로 내디딘 다리
    limb([(5, -8, 4), (13, -4, 3.4), (21, -7, 2.6), (27, -15, 1.4)])
    limb([(4, -7, 3), (10, -3, 2.4), (10, 0, 2)], -0.8)
    limb([(-2, -16, 5.4), (2, -8, 6.0)])
    # 볏짚 조끼
    one = Cv(cv.w, cv.h)
    for i in range(11):
        a = x0 - 5 + i
        one.rect(a, y0 - 18 + i // 4, 1, 9 + (i * 5) % 3, (BRASS[2], BRASS[3], BRASS[1])[i % 3])
    over(cv, one)
    limb([(2, -5, 3.2), (-6, -4, 2.6), (-10, -1, 2.2)])
    # 어깨에 멘 떡메
    one = Cv(cv.w, cv.h)
    timber(one, (x0 - 6, y0 - 12), (x0 + 13, y0 - 29), 1.2, COG, 9500, 0.6)
    over(cv, one)
    one = Cv(cv.w, cv.h)
    timber(one, (x0 + 10, y0 - 35), (x0 + 17, y0 - 23), 4.4, COG, 9501, 0.6)
    over(cv, one)
    # 넓적한 머리. 작고 둥근 귀가 옆에 붙고, 흰 주둥이는 아래쪽에만 넓게 둔다. 흰 자리가 얼굴의 절반을 넘으면 작은 화면에서 광대로 보인다
    one = Cv(cv.w, cv.h)
    one.grid(x0 - 17, y0 - 35, [
        ".......lllhh.......",
        ".bb..llwwwwhhh..bb.",
        "blhbllhhwwhhhhhbhhb",
        "bhhhlhhhhhhhhhhhhhb",
        ".hhhwwwhhhhhwwwhhb.",
        ".hhhkkwhhhhhkkwhbb.",
        ".hhhkkwhnnnhkkwhbb.",
        ".hhhhhhinnnihhhhbb.",
        ".hhiiiiiinniiiiihb.",
        ".hiiiiiiiniiiiiijb.",
        ".hikiiiikkiiiiikjb.",
        "..iikkkkkkkkkkkij..",
        "..hikwwwwwwwwwkjb..",
        "...hjkrrrrrrrkjb...",
        ".....jjkkkkkjj.....",
    ], {"w": WHITE, "i": IVORY[3], "j": IVORY[2], "k": INK, "n": INK, "h": SKIN[0], "l": SKIN[1], "b": DIRT[1], "r": RED[0]})
    over(cv, one)
    # 자루를 쥔 흰 앞발
    limb([(-1, -16, 2.4), (-8, -13, 2.2)])
    one = Cv(cv.w, cv.h)
    ball(one, x0 - 10, y0 - 13, 2.8, 2.6, [IVORY[1], IVORY[2], IVORY[3], WHITE], 0.2)
    over(cv, one)
    # 수염은 물빛 위로 뻗는다
    for a, b, c in ((-17, -24, -21), (-17, -22, -20), (3, -24, 7), (3, -22, 6)):
        cv.line([(x0 + a, y0 + b), (x0 + c, y0 + b + (1 if b > -23 else -1))], INK)


def snow(cv: Cv, glow: np.ndarray, away: np.ndarray) -> None:
    """등불에 비친 쌀가루. 빛이 센 곳에만 보인다"""
    r = rng(9510)
    for _ in range(2600):
        px, py = int(r.integers(2, BW - 3)), int(r.integers(13, 118))
        if away[py, px] or r.random() > 0.05 + glow[py, px] * 0.40:
            continue
        big = r.random() < 0.14
        cv.px(px, py, FIRE[4] if r.random() < 0.4 else IVORY[3])
        if big:
            cv.dots([(px + 1, py), (px, py + 1), (px + 1, py + 1)], IVORY[3]).px(px, py, WHITE)


def outside(cv: Cv) -> None:
    """벽이 트인 자리. 비 갠 밤하늘에서 물이 쏟아져 들어온다"""
    x, y = mesh(BW, BH)
    m = (np.abs(x - MID) < 74) & (y >= 14) & (y < 106)
    n = fbm(x, y, 22, 6, 9520, 3) - 0.5
    lay(cv, clean(np.clip(np.floor(1.2 + y / 46 + n * 2), 0, 3), 2), [NIGHT[0], NIGHT[1], BLUE[0], BLUE[1]], m)
    r = rng(9521)
    for _ in range(46):
        px, py = int(r.integers(168, 313)), int(r.integers(18, 60))
        cv.px(px, py, (WHITE, BLUE[4], BLUE[3])[int(r.integers(3))])
    one = Cv(BW, BH)
    # 멀리 흐린 물, 가까이 밝은 물
    for a, b, s, q in ((186, 294, 1, -1.3), (196, 284, 2, -0.2)):
        fall(one, a, b, 12, 108, 9522 + s, 6, q)
    # 수달의 뒤가 가장 밝다. 그림자가 또렷해진다
    fall(one, 208, 274, 12, 108, 9525, 3, 1.5 * np.clip(1 - np.hypot((x - MID) / 40, (y - 36) / 34), 0, 1) + 0.7)
    cv.paste(cut(one, ~m), 0, 0)


def back_wall(cv: Cv, glow: np.ndarray) -> None:
    x, y = mesh(BW, BH)
    open_ = (np.abs(x - MID) < 74) & (y >= 14)
    rows = [(a, a + 9) for a in range(6, 104, 9)]
    lay(cv, x * 0, [INK], ~open_ & (y < HORIZON + 10))
    log_wall(cv, rows, WET, 9530, glow * 1.7 - 1.7 - np.clip((26 - y) / 20, 0, 1) * 1.6, 1.0, ~open_ & (y < HORIZON + 8))
    # 통나무가 맞닿은 자리
    r = rng(9531)
    for k, (a, b) in enumerate(rows):
        for px in (int(r.integers(10, 80)), int(r.integers(90, 160)), int(r.integers(324, 400)), int(r.integers(405, 470))):
            cv.rect(px, a, 1, b - a, HAIR[0]).rect(px + 1, a + 1, 1, b - a - 3, WET[4 if glow[a, px] > 0.5 else 3])


def machines(cv: Cv, glow: np.ndarray) -> None:
    """벽을 채운 톱니들. 이웃한 바퀴끼리 이가 맞물리는 거리로 놓는다"""
    lit = glow * 1.5 - 0.1
    x, y = mesh(BW, BH)
    # 굴대
    for a, b, q, s in (((-4, 62), (170, 62), 2.6, 1), ((310, 58), (484, 58), 2.6, 2), ((30, 6), (30, 92), 2.2, 3), ((450, 6), (450, 96), 2.2, 4)):
        one = Cv(BW, BH)
        timber(one, a, b, q, DARKCOG, 9540 + s, -0.8)
        over(cv, one)
    # 작은 것은 구릿빛이라 큰 나무 바퀴와 갈려 보인다
    copper = [LACQ[0], LACQ[1], SKIN[0], LACQ[3], LACQ[4], FOX[2], FOX[3]]
    for gx, gy, r, n, t, s, q, ramp in (
            (136, 72, 17, 14, 0.10, 4, 0.1, DARKCOG), (14, 86, 18, 14, 0.0, 4, 0.0, DARKCOG), (117, 28, 13, 10, 0.1, 4, -0.2, copper), (146, 50, 8, 8, 0.1, 4, -0.2, copper),
            (30, 34, 13, 10, 0.2, 4, -0.2, copper), (112, 94, 10, 9, 0.2, 4, -0.2, copper), (80, 58, 37, 28, 0.05, 6, 0.8, DARKCOG),
            (344, 70, 17, 14, 0.10, 4, 0.1, DARKCOG), (366, 30, 14, 11, 0.0, 4, -0.2, copper), (366, 94, 11, 10, 0.1, 4, -0.2, copper), (336, 94, 7, 7, 0.1, 4, -0.2, copper),
            (436, 88, 9, 8, 0.1, 4, -0.2, copper), (436, 30, 14, 12, 0.1, 4, 0.1, DARKCOG), (398, 58, 32, 24, 0.08, 6, 0.8, DARKCOG)):
        # 벽에 떨어진 그늘이 있어야 벽에서 떠 보인다
        d = np.hypot(x - gx - 3, y - gy - 4)
        lay(cv, x * 0, [HAIR[0]], (d < r * 0.93) & (d > r * 0.55) & (y < 104))
        cog(cv, gx, gy, r, n, t, ramp, 9550 + round(gx), s, lit + q)


def cascade(cv: Cv, glow: np.ndarray) -> None:
    """층층이 떨어지는 물길. 양쪽 벽에 홈통이 두 단씩이고, 넘친 물이 아랫단으로, 다시 바닥의 물길로 떨어진다"""
    lit = glow * 1.0 - 0.1
    for x0, x1, y0, s in ((-4, 14, 26, 1), (-4, 46, 60, 2), (468, 484, 30, 3), (430, 484, 64, 4)):
        flume(cv, x0, x1, y0, 6, 9570 + s, DARKCOG[1:], lit)
    for a, dx, y0, y1, half, s in ((14, 6, 27, 63, 3.4, 5), (46, 8, 61, 106, 4.4, 6), (467, -6, 31, 67, 3.4, 7), (429, -8, 65, 106, 4.4, 8)):
        one = Cv(BW, BH)
        spill(one, a, y0, dx, y1, half, 9574 + s)
        over(cv, one, BLUE[1])
    splash(cv, 20, 63, 14, 9583, 5)
    splash(cv, 461, 67, 14, 9584, 5)


def frame(cv: Cv, glow: np.ndarray) -> None:
    """트인 자리의 기둥 둘과 대들보"""
    for a in (164, 316):
        one = Cv(BW, BH)
        timber(one, (a, 112), (a, 4), 7, DARKCOG, 9582 + a, 0.2 + float(glow[40, a]))
        for b in (34, 82):
            one.rect(a - 7, b, 15, 4, IRON[2]).rect(a - 7, b, 15, 1, IRON[3]).rect(a - 7, b + 3, 15, 1, IRON[1]).px(a - 4, b + 1, IRON[4]).px(a + 3, b + 1, IRON[4])
        over(cv, one)
    one = Cv(BW, BH)
    timber(one, (-4, 8), (BW + 4, 8), 5, DARKCOG, 9586, -0.4)
    over(cv, one)


def water_mask() -> tuple[np.ndarray, np.ndarray]:
    """바닥의 물길. 벽 밑을 따라 흐르다 양옆에서 앞으로 꺾인다. (물, 물길의 테)"""
    x, y = mesh(BW, BH)
    q = np.abs(x - MID)
    near = 172 + np.maximum(y - 112, 0) * 0.95
    pool = (y >= 103) & (y < 112 + np.clip(1 - (q / 70) ** 2, 0, 1) * 5)
    side = (y >= 108) & (q > near)
    wet = pool | side
    grow = wet.copy()
    for a, b in ((0, 1), (0, 2), (1, 1), (-1, 1), (1, 0), (-1, 0), (2, 0), (-2, 0), (0, 3)):
        grow |= np.roll(np.roll(wet, b, 0), a, 1)
    return wet, grow & ~wet & (y >= 104)


def ground(cv: Cv) -> None:
    """가루 앉은 마루. 널이 가로로 누워 뒤로 물러난다"""
    x, _ = mesh(BW, BH)
    u, v, y = ground_uv()
    pl, bay = 9.0, 96.0
    row = np.floor(v / pl).astype(int)
    fv = v - row * pl
    off = rng(9600).random(64)
    uu = u + off[row % 64] * bay
    b = np.floor(uu / bay).astype(int)
    fu = uu - b * bay
    per_v, per_u = (y - 52) ** 2 / 9000, (y - 52) / 100
    tone = rng(9601).random((64, 64))[row % 64, b % 64] - 0.5
    calm = np.clip(1.3 - ((x - MID) / 200) ** 2 - ((y - 172) / 74) ** 2, 0, 1)
    n = fbm(u, v, 26, 3, 9602, 3) - 0.5
    dust = fbm(x, y * 2.4, 42, 34, 9603, 3) - 0.5
    away = np.clip(np.hypot((x - MID) / 250, (y - 170) / 92) - 0.70, 0, 1)
    warm = glow_at([(30, 160, 70, 1.2), (450, 160, 70, 1.2)])
    # 잿빛 단계(4)가 얼룩으로 번지면 위장 무늬가 된다. 밝기는 널마다 통째로 바뀌게 하고 잡음은 약하게 둔다
    lev = 5.5 + tone * (1.5 - calm * 0.5) + n * (1.1 - calm * 0.8) + dust * (1.5 - calm) - away * 4.5 + warm
    lev = clean(np.clip(np.floor(lev), 0, 5), 2)
    # 양옆으로 쓸려 모인 가루
    heapd = np.minimum(np.hypot((x - 96) / 74, (y - 214) / 17), np.hypot((x - 398) / 70, (y - 190) / 15))
    heapd = heapd + (fbm(x, y * 2.5, 17, 9, 9606, 3) - 0.5) * 1.5
    lev = np.where(clean((heapd < 0.62) + 0.0, 2) > 0, 6, lev)
    gap = ((fv * per_v < 1.0) & (per_v > 0.36)) | ((fu * per_u < 1.0) & (y > 116))
    # 가루가 앉은 자리는 이음매가 묻힌다
    buried = dust + (fbm(x, y, 9, 5, 9604, 2) - 0.5) * 0.7 > 0.10
    lev = np.where(gap & ~buried, np.maximum(lev - 1 - (calm < 0.35), 0), lev)
    lay(cv, lev, FLOOR, y >= 104)
    # 기름등 둘레로 번진 노란 빛과, 트인 자리에서 물빛이 어린 자리. 널의 결을 따라 가로로 끊긴다. 밝기는 바닥과 같게 둔다
    grain = (fbm(x, y, 30, 2.2, 9607, 3) - 0.5) * 1.5
    warm = np.minimum(np.hypot((x - 58) / 66, (y - 158) / 30), np.hypot((x - 422) / 66, (y - 158) / 30)) + grain
    lay(cv, clean((warm < 0.72) * 1.0, 2) * (lev >= 3), [None, DIRT[4]], (y >= 104) & (lev == 5))
    lay(cv, clean((warm < 0.72) * 1.0, 2), [None, PAPER[1]], (y >= 104) & (lev == 6))
    cool = np.hypot((x - MID) / 92, (y - 116) / 30) + grain
    lay(cv, clean((cool < 0.80) * 1.0, 2) + clean((cool < 0.16) * 1.0, 2), [None, STEEL[3], WATER_LIGHT], (y >= 104) & (lev == 5))


def streams(cv: Cv) -> None:
    """물길에 비친 등불과 거품"""
    x, y = mesh(BW, BH)
    wet, side = water_mask()
    n = fbm(x, y, 15, 1.8, 9610, 2) - 0.5
    k = fbm(x, y, 34, 7, 9611, 2) - 0.5
    lev = 1.5 + n * 3.4 + k * 1.4 + np.exp(-(((x - MID) / 58) ** 2)) * 1.1
    lay(cv, clean(np.clip(np.floor(lev), 0, 4), 1), STREAM, wet)
    # 등불의 노란 빛이 물낯에서 잘게 끊긴다
    for a, b, wd, ht in ((66, 118, 13, 26), (148, 108, 11, 9), (332, 108, 11, 9), (414, 118, 13, 26), (46, 146, 10, 18), (434, 146, 10, 18)):
        q = np.abs(x - a) / wd + np.abs(y - b) / ht
        lit = (q + (fbm(x, y, 7, 1.3, 9612 + a, 2) - 0.5) * 2.2 < 0.75) & wet
        lay(cv, (q < 0.35) + 0.0, [BRASS[2], FIRE[4]], lit)
    # 물길의 테. 안쪽은 젖어 어둡고 윗면은 밝다
    lay(cv, x * 0, [DIRT[2]], side)
    lay(cv, x * 0, [DIRT[5]], side & np.roll(wet, 1, 0))
    lay(cv, x * 0, [DIRT[4]], side & ~np.roll(wet, 1, 0) & np.roll(wet, 2, 0))
    lay(cv, x * 0, [INK], wet & ~np.roll(wet, 1, 0) & (y > 108))
    lay(cv, x * 0, [HAIR[1]], ~wet & ~side & np.roll(side, 1, 0) & (y > 108))


def bg() -> Cv:
    cv = Cv(BW, BH)
    cv.rect(0, 0, BW, BH, INK)
    x, y = mesh(BW, BH)
    glow = glow_at([(a, b, 74, 1.4) for a, b, _, _ in LAMPS] + [(MID, 70, 110, 0.7)])
    outside(cv)
    back_wall(cv, glow)
    machines(cv, glow)
    cascade(cv, glow)
    ground(cv)
    # 왕의 바퀴
    one = Cv(BW, BH)
    mill_wheel(one, MID, 83, 31, 0.2, COG, 9620, 12, 0.0, True)
    over(cv, one)
    streams(cv)
    for k, a in enumerate((196, 214, 232, 250, 268, 284)):
        splash(cv, a, 107 + k % 2, 18, 9640 + k, 7 if 1 < k < 4 else 5)
    splash(cv, 421, 106, 22, 9622, 6)
    splash(cv, 54, 106, 22, 9623, 6)
    frame(cv, glow)
    otter(cv, MID + 1, 53)
    for a, b, rx, ry in LAMPS:
        cv.rect(a, 10, 1, b - ry - 10, IRON[3])
        lantern(cv, a, b, rx, ry)
    away = (np.abs(x - MID) < 66) & (y > 10)
    snow(cv, glow, away)
    for low, c in ((6, HAIR[0]), (4, INK)):
        lay(cv, x * 0, [c], y < low + (fbm(x, x * 0, 15, 9, 9630 + low, 2) - 0.5) * 4)
    lay(cv, x * 0, [INK], y < 2)

    def near(one: Cv, px: int, py: int) -> None:
        cv.oval(px + 1, py + one.h - 5, one.w - 2, 7, HAIR[2])
        paste_in(cv, one, px, py)
    ps = props()
    near(ps[f"{ID}_lamp0"], 46, 112)
    near(ps[f"{ID}_lamp1"], 410, 112)
    near(ps[f"{ID}_sacks"], -6, 146)
    near(ps[f"{ID}_gear0"], 438, 144)
    near(ps[f"{ID}_dumplings"], -4, 202)
    near(ps[f"{ID}_mortar"], 422, 198)
    return cv


# ---------------------------------------------------------------- 예시 화면과 검사

def mobs() -> list[Image.Image]:
    """이 사냥터의 몹. 넷째와 다섯째 줄은 같은 방아깨비다"""
    name = f"mobs_{ID}.png"
    rows = Image.open(OUT / name).height // 48
    return [cell(name, 0, k % rows, 48, 48) for k in (0, 1, 2, 3, 4, 1)]


def king(col: int = 0) -> tuple[Image.Image, int, int]:
    d = json.loads((SHEETS / "boss_millotter.json").read_text(encoding="utf-8"))
    return cell("boss_millotter.png", col, 0, d["fw"], d["fh"]), d["ox"], d["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv]) -> Cv:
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
    put = [(ps[f"{ID}_{n}"].im, i, j, None) for n, i, j in (
        ("seat", 13, 5), ("millstone", 4, 3), ("gear0", 8, 3), ("dumplings", 5, 5), ("sacks", 2, 6), ("lamp0", 9, 3), ("lamp1", 17, 7), ("mortar", 16, 9),
        ("sacks", 14, 10), ("millstone", 12, 9), ("gear1", 3, 9), ("lamp0", 6, 9), ("mortar", 8, 9), ("dumplings", 11, 8))]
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
    cv, r = Cv(20 * T, 8 * T), rng(9950)
    for j in range(8):
        for i in range(20):
            name = f"floor{r.integers(6)}" if i < 10 else f"top{r.integers(2)}" if j < 6 else f"{('face', 'base')[j - 6]}{r.integers(3)}"
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    return cv


SIZES = {"millstone": (46, 38), "mortar": (62, 42), "sacks": (52, 42), "gear0": (44, 44), "gear1": (44, 44), "lamp0": (24, 44), "lamp1": (24, 44),
         "dumplings": (48, 38), "seat": SEAT}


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
