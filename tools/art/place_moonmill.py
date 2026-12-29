"""달 방앗간(moonmill)의 타일, 소품, 전투 배경을 그린다. 달 위의 방앗간. 떡의 산과 계수나무 사이로 푸른 땅이 떠 있다.

실행: python3 tools/art/place_moonmill.py [미리보기 폴더]
- 출력: public/assets/의 tiles_moonmill·props_moonmill(png)와 bg_moonmill.png, tools/art/sheets/의 json
- 미리보기 폴더를 주면 확대 그림, 예시 지도, 예시 싸움을 그곳에 저장
"""
from __future__ import annotations

import json
import math
import sys
from functools import lru_cache
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image

from pix import INK, OUT, PAL, SHEETS, Cv, atlas, preview, save
from place_cloudsea import five
from place_dunes import curve, scatter
from place_fortuneyard import sang
from place_granary import turned
from place_lanternyard import like, paint
from place_mudflat import ball, plankpoly, standing, wide_bg
from place_pinepass import over
from place_roostyard import thatch
from region_goblin import cell, shade_oval
from region_lake import smooth
from world import BH, BW, T, alpha, check, chest, clean, clipped, fbm, flat_top, foliage, ink, lay, mesh, paste_in, rng, tube

STEEL, IVORY, NIGHT, BLUE, ROCK = PAL["steel"], PAL["ivory"], PAL["night"], PAL["blue"], PAL["rock"]
HAIR, DIRT, PAPER, BRASS, RED = PAL["hair"], PAL["dirt"], PAL["paper"], PAL["brass"], PAL["red"]
FIRE, FOX, LACQ, ROSE, TEAL = PAL["fire"], PAL["fox"], PAL["lacquer"], PAL["rose"], PAL["teal"]
LEAF, PURPLE, WATER, FOXF = PAL["leaf"], PAL["purple"], PAL["water"], PAL["foxfire"]
WHITE = "#ffffff"

ID = "moonmill"
SEAT = (160, 148)

# 어두운 색에서 밝은 색 순서
MOON = [NIGHT[1], STEEL[0], STEEL[1], IVORY[0], STEEL[2], IVORY[1], ROCK[5], IVORY[2], IVORY[3]]
FLOUR = [STEEL[2], STEEL[3], IVORY[2], IVORY[3], WHITE]
JADE = [WATER[0], TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
# 가장 밝은 단계도 바닥보다 어둡다. 바닥과 같은 빛깔이면 줄기에 구멍이 난 것으로 보인다
BARK = [HAIR[0], HAIR[1], ROCK[2], HAIR[2], ROCK[3], ROCK[4]]
WOOD = [LACQ[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
PALE = [DIRT[0], DIRT[1], DIRT[2], DIRT[3], DIRT[4], DIRT[5]]
GOLD = [DIRT[0], BRASS[0], BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
SACK = [HAIR[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3], IVORY[3]]
STONE = [NIGHT[1], STEEL[0], STEEL[1], STEEL[2], STEEL[3], STEEL[4]]
SOIL = IVORY[1]


# ---------------------------------------------------------------- 붓

def post(cv: Cv, x0: float, y0: float, x1: float, y1: float, r: float, seed: int, ramp: Sequence[str] = WOOD, line: str | None = INK) -> None:
    one = like(cv)
    tube(one, [(x0, y0, r), (x1, y1, r * 1.08)], list(ramp), seed, 0.6)
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)


def moonrock(cv: Cv, cx: float, cy: float, rx: float, ry: float, seed: int, bias: float = 0.0, ramp: Sequence[str] = MOON, line: str | None = NIGHT[1], pits: Sequence[tuple[float, float, float]] = ()) -> None:
    """둥글게 닳은 달의 바위. 결은 제 가운데에서 재므로 옮겨 그려도 같은 꼴이다. pits는 가운데에서 잰 곰보 (x, y, 반지름)"""
    x, y = mesh(cv.w, cv.h)
    a, b = x - cx, y - cy
    n = fbm(a + 90, b + 90, 7, 6, seed, 2) - 0.5
    nx, ny = a / rx, b / ry
    d = np.hypot(nx, ny) + n * 0.20
    k = len(ramp)
    lev = (0.56 - nx * 0.26 - ny * 0.40) * k + n * 2.6 + bias
    # 가장자리로 넘어가는 곳에서 빠르게 어두워져야 납작한 원반으로 보이지 않는다
    lev -= np.clip(d - 0.72, 0, 1) * 5 * np.clip(nx * 0.7 + ny, 0, 1)
    for px, py, r in pits:
        q = np.hypot((a - px) / r, (b - py) / (r * 0.72))
        lev = np.where(q < 1, np.minimum(lev, 2.4 + (a - px + b - py) / r * 0.8), lev)
        lev = np.where((q >= 1) & (q < 1.5) & (a - px + b - py > 0), lev + 1.4, lev)
    paint(cv, lev, ramp, d < 1, line)


def bloom(cv: Cv, x: int, y: int, k: int, dim: bool = False) -> None:
    """계수나무 꽃 한 송이. 큰 것, 작은 것, 봉오리"""
    hi, mid, low = (FIRE[4], BRASS[3], BRASS[1]) if not dim else (BRASS[3], BRASS[2], BRASS[0])
    if k % 3 == 0:
        cv.grid(x - 1, y - 1, [".y.", "ywy", ".yl"], {"y": mid, "w": hi, "l": low})
    elif k % 3 == 1:
        cv.px(x, y, hi).px(x + 1, y, mid).px(x, y + 1, low)
    else:
        cv.px(x, y, mid).px(x + 1, y + 1, low)


def crown(cv: Cv, blobs: Sequence[tuple[float, float, float, float, float]], seed: int, many: int, line: str | None = INK, ramp: Sequence[str] = JADE, gap: float = 4.2, cell_: tuple[float, float] = (3.4, 2.6)) -> np.ndarray:
    """계수나무의 잎 덩어리. 별빛을 받은 윗잎이 옥빛이고 금빛 꽃이 송이송이 모여 핀다"""
    one = like(cv)
    foliage(one, list(blobs), list(ramp), seed, 0.34, cell_, 0.46)
    a = alpha(one)
    im = np.array(one.im)[:, :, 1]
    r = rng(seed, 77)
    ys, xs = np.nonzero(a)
    done: list[tuple[int, int]] = []
    def fits(px: int, py: int, far: float) -> bool:
        return 2 <= px < cv.w - 3 and 2 <= py < cv.h - 3 and bool(a[py - 1:py + 3, px - 1:px + 3].all()) and all(math.hypot(px - q[0], py - q[1]) >= far for q in done)
    # 꽃은 서넛씩 송이로 모인다. 고르게 뿌리면 전구를 두른 것으로 보인다
    for _ in range(many * 40):
        if len(done) >= many:
            break
        i = int(r.integers(len(xs)))
        px, py = int(xs[i]), int(ys[i])
        if not fits(px, py, gap * 2.0):
            continue
        done.append((px, py))
        bloom(one, px, py, 0, im[py, px] < 60)
        for _ in range(int(r.integers(1, 5))):
            qx, qy = px + int(r.integers(-4, 5)), py + int(r.integers(-3, 4))
            if fits(qx, qy, 2.6):
                done.append((qx, qy))
                bloom(one, qx, qy, int(r.integers(6)), im[qy, qx] < 60)
    # 잎끝의 빛과 잎 사이의 그늘
    for _ in range(many * 3):
        i = int(r.integers(len(xs)))
        px, py = int(xs[i]), int(ys[i])
        if not (1 <= px < cv.w - 3 and 1 <= py < cv.h - 2) or not a[py:py + 2, px:px + 3].all():
            continue
        g = im[py, px]
        c = ramp[4] if g > 150 else ramp[3] if g > 100 else ramp[0]
        if not any(abs(px - q[0]) < 4 and abs(py - q[1]) < 3 for q in done):
            one.px(px, py, c).px(px + 1, py, c).px(px + 2, py + 1, c)
    if line:
        over(cv, one, line)
    else:
        cv.paste(one, 0, 0)
    return a


def drift(cv: Cv, cx: float, foot: float, rx: float, tall: float, seed: int, line: str | None = INK) -> None:
    """발치에 쌓인 떡가루"""
    x, y = mesh(cv.w, cv.h)
    n = fbm(x, y, 5, 2.4, seed, 2) - 0.5
    # 높낮이가 고르면 흰 널빤지를 깐 것으로 보인다
    bump = fbm(x, x * 0, 4.5, 9, seed + 1, 2)
    top = foot - tall * np.clip(1 - np.abs((x - cx) / rx) ** 1.6, 0, 1) * np.clip(bump * 2.6 - 0.45, 0, 1.5)
    m = (np.abs(x - cx) < rx) & (y >= top) & (y <= foot) & (top < foot - 0.4)
    lev = 3.9 - (y - top) / max(tall, 1) * 2.0 - (x - cx) / rx * 0.8 + n * 1.6
    paint(cv, lev, FLOUR, m, line)


def spark(cv: Cv, x: int, y: int, n: int = 1, c: str = FIRE[4], core: str = WHITE) -> None:
    cv.rect(x - n, y, n * 2 + 1, 1, c).rect(x, y - n, 1, n * 2 + 1, c).px(x, y, core)


@lru_cache(None)
def cake(w: int, h: int, ramp: tuple[str, ...], mark: int, line: str, flip: bool = False) -> Cv:
    """떡 하나. 가운데에 작은 무늬를 눌러 찍었다"""
    cv = Cv(w + 2, h + 2)
    x, y = mesh(cv.w, cv.h)
    nx, ny = (x - (w + 1) / 2) / (w / 2), (y - (h + 1) / 2) / (h / 2)
    d = nx ** 2 + ny ** 2
    k = len(ramp)
    lev = (0.66 - nx * 0.20 - ny * 0.40) * k + (d < 0.45) * 0.4
    lay(cv, clean(np.clip(np.floor(lev), 0, k - 1), 1), list(ramp), d <= 1.0)
    cx, cy = round((w + 1) / 2 - 0.2), round((h + 1) / 2 - 0.6)
    if mark == 2:
        # 네 잎 꽃 도장. 붉게 찍으면 구급 표지로 보인다
        cv.dots([(cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)], PURPLE[3]).px(cx, cy, BRASS[2])
    elif mark == 1:
        # 물들이지 않고 눌러만 찍은 무늬
        cv.rect(cx - 1, cy, 3, 1, ramp[1]).rect(cx, cy - 1, 1, 3, ramp[1])
    return (cv.flip() if flip else cv).outline(line)


LIT = (STEEL[3], IVORY[2], IVORY[3], WHITE, WHITE)
MID = (NIGHT[4], STEEL[3], STEEL[4], IVORY[3], WHITE)
DIM = (NIGHT[3], NIGHT[4], STEEL[3], STEEL[4], STEEL[4])


def put_cake(cv: Cv, cx: float, cy: float, w: int, h: int, tone: float, mark: int, line: str = INK) -> None:
    """tone 0은 볕 든 쪽, 1은 그늘"""
    one = cake(w, h, LIT if tone < 0.42 else MID if tone < 0.80 else DIM, mark, line)
    paste_in(cv, one, round(cx - one.w / 2), round(cy - one.h / 2))


def jige(cv: Cv, cx: float, foot: float, s: float, c: str, lit: str) -> None:
    """지게가 기대어 있던 자국. 떡가루가 앉지 않아 바위 빛이 드러났다. 갈라진 두 다리, 가로대, 짐을 받치던 두 가지, 짚으로 엮은 등받이"""
    # 비스듬히 기댄 자국이다. 똑바로 세우면 글자로 읽힌다
    p = lambda a, b: (round(cx + a * s + (b - 20) * 0.20), round(foot - b * s))
    one = like(cv)
    for k in (-1, 1):
        one.poly([p(k * 12.4, 0), p(k * 9.8, 0), p(k * 0.8, 46), p(k * 3.2, 47)], c)
        # 짐을 받치던 가지는 옆으로 뻗었다가 위로 휜다
        one.line([p(k * 8.0, 13), p(k * 13.4, 18), p(k * 15.2, 30)], c, 3)
    # 가로대를 여럿 두면 사다리로, 가운데를 다 메우면 철길로 보인다. 위아래 하나씩만 두고 둥근 등받이는 다리와 틈을 둔다
    one.line([p(-10, 7), p(10, 7)], c, 2).line([p(-5, 37), p(5, 37)], c, 2).line([p(-7, 21), p(7, 21)], c)
    one.poly([p(-5.0, 12), p(5.0, 12), p(3.2, 30), p(-3.2, 30)], c)
    # 짚을 엮은 결과 어깨끈
    for b in (15, 19, 23, 27):
        one.line([p(-3.4, b), p(0, b - 1), p(3.4, b)], NIGHT[4])
    for k in (-1, 1):
        one.line([p(k * 2.6, 36), p(k * 1.2, 31)], c, 2)
    # 자국의 아래쪽 턱이 빛을 받아 눌린 자리로 보인다
    x, y = mesh(cv.w, cv.h)
    a = alpha(one)
    lay(cv, x * 0, [lit], a | np.roll(np.roll(a, 1, 0), 1, 1))
    cv.paste(one, 0, 0)


# ---------------------------------------------------------------- 타일

def blot(cv: Cv, x: int, y: int, k: int, c: str, wrap: bool = False) -> None:
    """둥근 얼룩. 달의 땅에는 바람이 없어 옆으로 쓸린 결이 없다"""
    rows = ((1, 4), (0, 6), (0, 6), (1, 4)), ((1, 3), (0, 5), (1, 3)), ((2, 4), (0, 8), (0, 9), (1, 7), (3, 3)), ((1, 5), (0, 7), (1, 5)), ((0, 3), (0, 3)), ((1, 2), (0, 4), (0, 3))
    for j, (a, ln) in enumerate(rows[k % len(rows)]):
        for i in range(ln):
            px, py = x + a + i, y + j
            cv.px(px % T if wrap else px, py % T if wrap else py, c)


def dent(cv: Cv, x: int, y: int, k: int) -> None:
    """떡가루에 덮인 얕고 둥근 자국. 왼쪽 위가 그늘, 오른쪽 아래가 빛"""
    rows = ([".ddd..", "dmmmm.", "dmmmml", ".mmmll", "..lll."], ["..dddd...", ".dmmmmm..", "dmmmmmmm.", "dmmmmmmml", ".mmmmmmll", "..mmmlll.", "...lll..."])[k]
    cv.grid(x, y, rows, {"d": IVORY[0], "m": STEEL[2], "l": IVORY[2]})


def dust(var: int, plain: bool = False) -> Cv:
    """떡가루가 곱게 앉은 달의 땅"""
    cv = Cv(T, T).rect(0, 0, T, T, SOIL)
    # 옆 타일로 넘어가는 얼룩은 모든 번호가 같다. 없으면 타일 사이가 비어 줄이 선다
    for x, y, k in ((21, 4, 1), (20, 15, 5), (4, 22, 3), (14, 23, 4)):
        blot(cv, x, y, k, ROCK[5], True)
    # 얼룩은 바닥과 빛깔이 비슷한 가루로 두고 푸른 얼룩은 한둘만 섞는다. 푸른 얼룩이 많으면 얼룩무늬 천으로 보인다
    for j, (x, y, i) in enumerate(scatter(41107, var, 6.6, 9, 5, 6, 1.3)):
        blot(cv, x, y, (0, 2, 3, 1, 4, 5)[i % 6], STEEL[2] if j == 0 else ROCK[5])
    # 떡가루 한두 톨
    for x, y, i in scatter(41109, var, 9.0, 3, 2, 1 + var % 2, 1.0):
        cv.px(x, y, IVORY[2])
    if not plain and var in (2, 5):
        dent(cv, *((9, 11, 1), None, None, (6, 5, 0))[var - 2])
    return cv


def extra(var: int) -> Cv:
    cv = dust(6 + var, plain=True)
    x, y = mesh(T, T)
    if var == 0:
        # 작은 웅덩이 자국. 테두리가 도드라졌다
        d = np.hypot((x - 11.5) / 9.0, (y - 11.5) / 6.6) + (fbm(x, y, 5, 5, 41120, 1) - 0.5) * 0.14
        way = (x - 11.5) / 9.0 * 0.7 + (y - 11.5) / 6.6
        lay(cv, (way < 0.25) * 1.0, [ROCK[5], IVORY[2]], (d < 1.12) & (d >= 0.84))
        # 그늘은 왼쪽 위의 초승달 모양이다. 곧은 띠로 나누면 돌판으로 보인다
        lay(cv, x * 0, [STEEL[1]], d < 0.84)
        for dx, dy, size, c in ((1.4, 1.4, 0.80, IVORY[0]), (2.4, 2.2, 0.64, STEEL[2]), (3.0, 2.8, 0.40, IVORY[1])):
            lay(cv, x * 0, [c], (np.hypot((x - 11.5 - dx) / 9.0, (y - 11.5 - dy) / 6.6) < size) & (d < 0.84))
        cv.dots([(4, 3), (20, 18), (18, 4)], IVORY[2])
        return cv
    # 떡가루에 찍힌 토끼 발자국 둘. 흰 가루를 둥글게 깔면 자국이 눈이 되어 얼굴로 보이므로 바닥에 바로 찍는다
    # 한 번 뛴 자국은 앞이 긴 뒷발 둘, 뒤가 작은 앞발 둘이다
    hop = [".aa...aa.", "aaa...aaa", "aaa...aaa", "aaa...aaa", ".aa...aa.", ".aa...aa.", ".........", "...aa....", "...aa.aa.", "......aa."]
    for px, py in ((2, 12), (12, 1)):
        cv.grid(px + 1, py + 1, hop, {"a": IVORY[2]}).grid(px, py, hop, {"a": STEEL[1]})
        cv.dots([(px + 1, py + 4), (px + 7, py + 4), (px + 1, py + 5), (px + 7, py + 5)], IVORY[0])
    return cv


def lane(var: int, plain: bool = False) -> Cv:
    """떡가루를 쓸어 낸 길. 드러난 달의 바닥이 푸른 은빛이다"""
    cv = Cv(T, T).rect(0, 0, T, T, STEEL[2])
    for x, y, k in ((20, 7, 3), (3, 22, 1)):
        blot(cv, x, y, k, NIGHT[4], True)
    for x, y, i in scatter(41230, var, 7.0, 9, 5, 4, 1.4):
        blot(cv, x, y, (2, 3, 1, 5)[i % 4], NIGHT[4])
    for x, y, i in scatter(41203, var, 9.0, 4, 3, 2, 1.0):
        # 돋은 데의 빛
        cv.rect(x, y, 2 + i % 2, 1, IVORY[1])
    if not plain:
        for x, y, i in scatter(41205, var, 9.0, 3, 2, 2, 1.0):
            cv.px(x, y, IVORY[2]).px(x + 1, y + i % 2, STEEL[3])
    return cv


def lane_edge(mask: int) -> Cv:
    """길의 가장자리. mask 1 위, 2 오른쪽, 4 아래, 8 왼쪽이 마당과 맞닿는다. 쓸어 낸 떡가루가 길가에 두둑하다"""
    cv, top_ = dust(mask % 6, plain=True), lane(mask % 4, plain=True)
    x, y = mesh(T, T)
    near = np.full(x.shape, 99.0)
    for bit, d, along in ((1, y, x), (2, T - 1 - x, y), (4, T - 1 - y, x), (8, x, y)):
        if mask & bit:
            t = 2 * math.pi * along / T
            near = np.minimum(near, d - 4.0 - np.round(np.sin(t + bit) * 0.8 + np.sin(t * 2 + bit * 2) * 0.8))
    for bits, (cx, cy) in ((3, (15, 8)), (6, (15, 15)), (12, (8, 15)), (9, (8, 8))):
        if mask & bits == bits:
            out = (np.sign(cx - 11) * (x - cx) > 0) & (np.sign(cy - 11) * (y - cy) > 0)
            near = np.where(out, np.minimum(near, 4.6 - np.hypot(x - cx, y - cy)), near)
    on = near >= 0
    cv.paste(Image.fromarray(np.where(on[:, :, None], np.array(top_.im), 0).astype(np.uint8), "RGBA"), 0, 0)
    lay(cv, (near >= -1.6) * 1.0, [IVORY[2], IVORY[3]], ~on & (near >= -2.6))
    pad = np.pad(on, 1, mode="edge")
    # 위와 왼쪽의 두둑은 길에 그늘을 떨어뜨린다
    lay(cv, x * 0, [STEEL[1]], on & (~pad[:-2, 1:-1] | ~pad[1:-1, :-2]))
    return cv


def wall_top(var: int) -> Cv:
    """별빛을 받은 바위의 윗면. 앞면보다 어둡고 조용하다"""
    cv = Cv(T, T).rect(0, 0, T, T, STEEL[0])
    # 바위의 윤곽을 그리면 두 장뿐이라 돌길이나 글자 같은 무늬가 24px마다 선다. 밝기가 같은 두 빛깔의 둥근 얼룩과 얕은 곰보만 둔다
    for x, y, k in ((21, 3, 1), (19, 13, 3), (3, 22, 5), (12, 22, 1)):
        blot(cv, x, y, k, NIGHT[2], True)
    for x, y, i in scatter(41402, var, 6.4, 9, 5, 7, 1.3):
        blot(cv, x, y, (0, 2, 3, 1)[i % 4], NIGHT[2])
    for x, y, i in scatter(41403, var, 6.0, 4, 3, 7, 1.2):
        blot(cv, x, y, (4, 5)[i % 2], NIGHT[1])
    # 별빛에 반짝이는 가루
    for px, py, i in scatter(41404, var, 7.0, 3, 2, 3, 1.0):
        cv.rect(px, py, 1 + i % 2, 1, STEEL[1])
    return cv


def wall_column(var: int) -> tuple[Cv, Cv]:
    """달의 둥근 바위 언덕 두 칸(24x48). 두 칸이 만나는 자리와 옆 끝의 바위는 모든 번호가 같다"""
    h = T * 2
    wide = Cv(T * 3, h).rect(0, 0, T * 3, h, STEEL[0])
    x, y = mesh(wide.w, h)
    lay(wide, np.floor(fbm(x % T, y, 5, 4, 41500, 1) * 2), [NIGHT[1], NIGHT[2]], y >= 6)
    # (x, y, 가로, 세로, 씨앗, 밝기, 곰보)
    back = [(24, 15, 11.5, 13, 1, 0.4, ())]
    own = [
        [(11, 13, 9.6, 10.6, 11, 0.7, ((-4.0, 1.4, 1.9), (3.4, -3.0, 1.4)))],
        [(13, 13, 10.0, 11.0, 12, 0.0, ())],
        [(12, 11, 10.5, 9.4, 13, 0.3, ())]][var]
    mid = [(12, 29, 11.0, 11.5, 2, -0.9, ()), (24, 38, 9.5, 11.0, 3, -1.7, ())]
    low = [[(9, 43, 5.4, 4.6, 21, -1.4, ())], [(14, 43, 4.6, 4.0, 22, -1.2, ()), (7, 45, 3.4, 3.0, 24, -1.6, ())], [(10, 44, 4.2, 3.4, 23, -1.7, ())]][var]
    for a, b, rx, ry, s, bias, pits in back + own + mid + low:
        for k in range(-1, 3):
            moonrock(wide, a + k * T, b, rx, ry, 41510 + s, bias, line=NIGHT[1], pits=pits)
    cv = Cv(T, h).paste(wide.im.crop((T, 0, T * 2, h)), 0, 0)
    x, y = mesh(T, h)
    if var == 1:
        # 바위에 기댄 떡판과 떡메
        one = like(cv)
        one.poly([(2, 21), (4, 6), (6, 4), (13, 5), (14, 7), (13, 22)], DIRT[2]).poly([(4, 20), (6, 7), (11, 7), (11, 20)], DIRT[3]).line([(3, 20), (5, 6)], DIRT[4])
        one.oval(5, 9, 6, 8, IVORY[2]).oval(5, 9, 5, 7, IVORY[3]).oval(6, 10, 3, 3, WHITE)
        over(cv, one, HAIR[0])
        one = like(cv)
        one.line([(20, 22), (16, 9)], DIRT[1], 2).line([(19, 22), (15, 9)], DIRT[4])
        over(cv, one, HAIR[0])
        one = like(cv)
        one.poly([(11, 7), (20, 3), (22, 8), (13, 12)], DIRT[2]).line([(11, 7), (20, 3)], DIRT[5]).line([(12, 9), (20, 5)], DIRT[3]).line([(13, 12), (22, 8)], DIRT[0]).rect(20, 4, 2, 4, DIRT[4])
        over(cv, one, HAIR[0])
    elif var == 2:
        # 바위틈에 뿌리내린 계수나무 꽃
        one = like(cv)
        tube(one, smooth([(12, 23, 1.6), (11, 17, 1.3), (15, 11, 0.8)]), BARK[1:], 41530, 0.4)
        tube(one, smooth([(11, 18, 1.0), (7, 13, 0.7)]), BARK[1:], 41531, 0.4)
        over(cv, one, NIGHT[0])
        one = like(cv)
        foliage(one, [(6.5, 11, 5.0, 4.4, 0.05), (16, 8, 6.4, 5.2, 0.1), (17, 15, 4.4, 3.4, -0.05)], JADE, 41533, 0.3, (2.4, 2.0), 0.5)
        over(cv, one, NIGHT[0])
        for i, (a, b) in enumerate(((5, 10), (14, 6), (18, 9), (8, 13), (17, 15))):
            bloom(cv, a, b, 0 if i < 3 else 1)
    # 발치에 밀려와 쌓인 떡가루
    foot = np.round(44.6 + np.sin(2 * math.pi * (x + 0.5) / T + 1.0) * 0.9)
    lay(cv, x * 0, [NIGHT[1]], y == foot - 1)
    lay(cv, np.clip(y - foot, 0, 2), [IVORY[3], IVORY[2], SOIL], y >= foot)
    up_, dn_ = Cv(T, T), Cv(T, T)
    up_.paste(cv.im.crop((0, 0, T, T)), 0, 0)
    dn_.paste(cv.im.crop((0, T, T, h)), 0, 0)
    return up_, dn_


def tiles() -> dict[str, Cv]:
    out = {f"floor{i}": dust(i) for i in range(6)} | {f"extra{i}": extra(i) for i in range(2)} | {f"top{i}": wall_top(i) for i in range(2)}
    out |= {f"path{i}": lane(i) for i in range(4)} | {f"edge{i}": lane_edge(i) for i in range(1, 16)}
    for i in range(3):
        out[f"face{i}"], out[f"base{i}"] = wall_column(i)
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 소품

def ricecakes() -> Cv:
    """떡을 산처럼 쌓은 상. 떡마다 작은 꽃 도장이 하나씩 찍혔다"""
    cv = Cv(48, 50)
    sang(cv, 24, 35, 21, 48, WOOD, 41600, BRASS[2])
    one = like(cv)
    one.rect(6, 32, 37, 3, BRASS[1]).rect(6, 32, 37, 1, BRASS[3]).rect(28, 33, 15, 1, BRASS[0])
    over(cv, one)
    for k, (n, y) in enumerate(((4, 28), (3, 21.5), (2, 15), (1, 8.5))):
        for i in range(n):
            cx = 24 + (i - (n - 1) / 2) * 9.4 + (0.6 if k % 2 else 0)
            put_cake(cv, cx, y, 11, 8, (cx - 24) / 24 + 0.28 + (3 - k) * 0.05, 2)
    return ink(cv)


def mortar() -> Cv:
    """허리가 잘록한 나무 절구와 기대어 꽂은 절굿공이. 안에 찧던 쌀이 남았다"""
    cv = Cv(36, 44)
    x, y = mesh(cv.w, cv.h)
    drift(cv, 17, 42, 15, 4, 41610)
    one = like(cv)
    turned(one, 16, [(19, 12.5), (22, 12.8), (26, 11.4), (31, 7.4), (34, 7.0), (37, 9.6), (41, 11.4)], WOOD, 41612, 0.35, 1.6)
    # 나뭇결
    a = alpha(one)
    lay(one, x * 0, [DIRT[1]], a & (fbm(x, y, 1.3, 9, 41613, 1) > 0.70))
    one.rect(9, 33, 14, 1, DIRT[4]).rect(20, 33, 4, 1, DIRT[1])
    over(cv, one)
    # 아가리
    one = like(cv)
    one.oval(3, 14, 26, 10, DIRT[4]).oval(4, 15, 24, 8, DIRT[1]).oval(5, 16, 22, 6, LACQ[0])
    over(cv, one)
    q = np.hypot((x - 15.5) / 10, (y - 19) / 3.2) + (fbm(x, y, 3, 2, 41615, 1) - 0.5) * 0.3
    lay(cv, np.clip(np.floor(4.2 - q * 1.6 - (x - 15.5) / 9), 0, 4), FLOUR, q < 1)
    # 절굿공이. 가운데가 가늘고 양 끝이 굵다
    one = like(cv)
    tube(one, [(17, 19, 3.2), (20, 14, 3.0), (21.4, 11.6, 1.5), (24.6, 6.4, 1.5), (26, 4.6, 2.9), (27.6, 3.6, 2.7)], PALE, 41617, 0.6)
    over(cv, one)
    lay(cv, x * 0, [IVORY[3]], (np.hypot((x - 16) / 6, (y - 20) / 1.6) < 1))
    lay(cv, x * 0, [WHITE], (np.hypot((x - 13) / 4, (y - 20) / 1.0) < 1))
    return ink(cv)


def sacks() -> Cv:
    """쌀자루 셋. 하나는 입이 벌어져 흰쌀이 소복하다"""
    cv = Cv(46, 36)
    x, y = mesh(cv.w, cv.h)

    def sack(cx: float, foot: float, rx: float, tall: float, seed: int, tie: str | None) -> None:
        top = foot - tall
        v = (y - top) / tall
        n = fbm(x, y, 3.5, 6, seed, 2) - 0.5
        half = rx * (0.66 + 0.36 * np.sin(np.clip(v, 0, 1) * 2.3)) - np.clip(v - 0.88, 0, 1) * rx * 1.2
        s = (x - cx) / half
        m = (np.abs(s) < 1) & (v >= 0) & (v <= 1)
        folds = np.sin(x * 0.9 + n * 5) * np.clip(0.55 - v, 0, 1) * 2.2
        one = like(cv)
        lay(one, clean(np.clip(np.floor(3.7 - s * 1.5 - v * 1.0 + n * 1.8 + folds), 1, 5), 1), SACK, m)
        over(cv, one)
        if tie:
            one = like(cv)
            one.poly([(round(cx - 5), round(top - 5)), (round(cx + 5), round(top - 6)), (round(cx + 3), round(top)), (round(cx - 3), round(top))], PAPER[2]).line([(round(cx - 5), round(top - 5)), (round(cx - 2), round(top))], PAPER[3]).line([(round(cx + 1), round(top - 5)), (round(cx + 1), round(top))], PAPER[0])
            over(cv, one)
            one = like(cv)
            one.rect(round(cx - 4), round(top), 9, 2, tie).rect(round(cx - 4), round(top), 4, 1, TEAL[3] if tie == TEAL[2] else RED[3])
            over(cv, one)
        else:
            one = like(cv)
            one.oval(round(cx - rx * 0.86), round(top - 3), round(rx * 1.72), 7, PAPER[3]).oval(round(cx - rx * 0.86) + 1, round(top - 2), round(rx * 1.72) - 2, 5, PAPER[0])
            over(cv, one)
            q = np.hypot((x - cx) / (rx * 0.72), (y - top + 1.5) / 4.6)
            lay(cv, np.clip(np.floor(4.4 - q * 1.6 - (x - cx) / rx * 1.2 + (fbm(x, y, 1.4, 1.4, seed + 3, 1) - 0.5) * 2.4), 1, 4), FLOUR, (q < 1) & (y < top + 1.4))
    sack(33, 32, 10.5, 20, 41620, TEAL[2])
    sack(12.5, 32.5, 10, 18.5, 41623, RED[2])
    sack(23.5, 34, 9.8, 15.5, 41626, None)
    for a, b in ((8, 34), (36, 34), (39, 33)):
        cv.rect(a, b, 2, 1, WHITE)
    return ink(cv)


def moontree() -> Cv:
    """계수나무 어린 가지. 옥빛 잎 사이로 금빛 꽃이 모여 핀다"""
    cv = Cv(46, 64)
    drift(cv, 23, 62, 15, 4, 41630)
    one = like(cv)
    for pts in ([(23, 61, 3.4), (22, 52, 2.6), (24, 43, 2.2), (21, 32, 1.8), (22, 22, 1.2)], [(23.6, 44, 1.8), (31, 36, 1.3), (35, 28, 0.8)], [(22, 38, 1.6), (14, 32, 1.2), (10, 26, 0.8)]):
        tube(one, smooth(pts), BARK, 41631, 0.8)
    one.rect(15, 60, 3, 2, BARK[2]).rect(28, 60, 4, 2, BARK[1])
    over(cv, one)
    crown(cv, [(10, 27, 8.4, 7.0, -0.04), (36, 29, 8.6, 7.4, -0.12), (24, 28, 9, 6, -0.18)], 41636, 8, gap=2.6, cell_=(2.8, 2.2))
    crown(cv, [(12, 20, 9.0, 6.4, 0.02), (34, 19, 9.6, 6.8, -0.04), (23, 23, 10, 6, -0.06), (16, 11, 8.6, 6.6, 0.10), (29, 11, 8.6, 6.6, 0.05), (23, 8, 7.6, 5.6, 0.14)], 41633, 24, gap=3.2, cell_=(2.8, 2.2))
    for a, b in ((13, 45), (34, 48), (30, 56)):
        cv.px(a, b, BRASS[3]).px(a + 1, b, BRASS[2])
    return ink(cv)


def bucket() -> Cv:
    """물동이와 표주박. 물에 별이 비친다"""
    cv = Cv(30, 27)
    x, y = mesh(cv.w, cv.h)
    one = like(cv)
    turned(one, 13, [(9, 10.6), (16, 10.0), (25, 8.2)], PALE, 41640, 0.2, 0.7)
    a = alpha(one)
    lay(one, x * 0, [DIRT[1]], a & (np.round(x) % 4 == 1) & (y > 10))
    for yy in (13, 21):
        lay(one, np.clip(np.floor(3.2 - (x - 13) / 7), 0, 4), GOLD[1:], a & (np.abs(y - yy - 0.5) < 1))
    over(cv, one)
    one = like(cv)
    one.oval(2, 5, 23, 9, DIRT[5]).oval(3, 6, 21, 7, DIRT[1]).oval(4, 7, 19, 5, BLUE[1]).rect(7, 8, 5, 1, BLUE[3]).rect(14, 10, 5, 1, BLUE[3])
    over(cv, one)
    spark(cv, 9, 9, 1, FIRE[4])
    # 표주박
    one = like(cv)
    one.oval(14, 3, 11, 8, FOX[2]).oval(14, 3, 9, 6, FOX[3]).oval(16, 5, 7, 4, DIRT[2]).oval(17, 6, 5, 3, IVORY[2])
    tube(one, [(23, 5, 1.8), (27, 2.6, 1.4)], [FOX[1], FOX[2], FOX[3]], 41643, 0.2)
    over(cv, one)
    return ink(cv)


def drying() -> Cv:
    """떡보를 널어 둔 줄. 조각보와 무명천이 바람 없는 달에서 곧게 늘어졌다"""
    cv = Cv(54, 46)
    for px, lean in ((5, -1), (48, 1)):
        drift(cv, px, 44, 5, 3, 41650 + px)
        post(cv, px, 5, px + lean, 43, 1.7, 41652 + px)
        one = like(cv)
        one.line([(px - 3, 3), (px, 7)], DIRT[3], 2).line([(px + 3, 3), (px, 7)], DIRT[2], 2)
        over(cv, one)
    line = curve([(5, 8), (26, 11), (48, 8)], 24)
    at = lambda x: 8 + 3 * (1 - ((x - 26.5) / 21.5) ** 2)
    quilt = ((TEAL[3], TEAL[2]), (IVORY[3], IVORY[2]), (ROSE[2], ROSE[1]), (BRASS[3], BRASS[2]), (BLUE[4], BLUE[3]))

    def cloth(x0: int, w: int, ln: int, kind: int) -> None:
        one = like(cv)
        for i in range(w):
            top = round(at(x0 + i))
            fold = math.sin(i * 0.9 + kind) * 0.9 + (i / w) * 0.8
            for j in range(ln + (1 if math.sin(i * 0.9 + kind) > 0 else 0)):
                if kind == 1:
                    c = quilt[(i // 5 * 2 + (j + (i // 5) * 2) // 6 * 3) % 5]
                    edge = i % 5 == 4 or (j + (i // 5) * 2) % 6 == 5
                    one.px(x0 + i, top + j, IVORY[1] if edge else c[1 if fold > 0.8 else 0])
                else:
                    c = (WHITE, IVORY[3], IVORY[2], STEEL[3])[int(np.clip(1 + fold, 0, 3))]
                    if j in (ln - 4, ln - 3) and kind == 0:
                        c = TEAL[2]
                    if kind == 2 and (i % 5 == 2 and j % 6 == 3):
                        c = ROSE[1]
                    one.px(x0 + i, top + j, c)
        over(cv, one)
        for i in (1, w - 3):
            y0 = round(at(x0 + i))
            cv.rect(x0 + i, y0 - 2, 2, 4, DIRT[4]).px(x0 + i + 1, y0 + 1, DIRT[1])
    one = like(cv).line([(round(a), round(b)) for a, b in line], PAPER[3])
    over(cv, one)
    cloth(9, 11, 21, 0)
    cloth(22, 13, 25, 1)
    cloth(37, 9, 17, 2)
    return ink(cv)


def lamp(k: int) -> Cv:
    """별을 담은 등. 놋 초승달이 둥근 등을 받치고, 안의 별이 커졌다 작아졌다 한다"""
    cv = Cv(28, 50)
    x, y = mesh(cv.w, cv.h)
    drift(cv, 13.5, 48, 11, 3, 41660)
    moonrock(cv, 13.5, 45, 7, 4, 41661, 0.5, line=INK)
    one = like(cv)
    turned(one, 13.5, [(27, 1.6), (30, 2.6), (32, 1.5), (43, 2.0)], GOLD[:5], 41662, 0.0, 0.3)
    over(cv, one)
    # 놋 초승달
    d0, d1 = np.hypot(x - 13.5, y - 15.0), np.hypot(x - 13.5, y - 11.0)
    paint(cv, 4.2 - (x - 13.5) * 0.17 - (d0 > 11) * 1.3, GOLD, (d0 < 12.6) & (d1 > 11.6))
    # 등
    d = np.hypot(x - 13.5, y - 14)
    glow = [FOX[1], FOX[2], FIRE[3], BRASS[3], FIRE[4]] if k == 0 else [LACQ[3], FOX[1], FOX[1], FOX[2], FOX[2]]
    paint(cv, np.interp(d, [0, 4, 7, 9.4], [4.8, 3.9, 2.2, 0.4]), glow, d < 9.3)
    if k == 0:
        cv.poly(five(13.5, 14.4, 9.0, 0.0, 0.52), FOX[1]).poly(five(13.5, 14.4, 8.0, 0.0, 0.52), WHITE).poly(five(13.8, 15.0, 4.0, 0.0, 0.6), FIRE[4])
    else:
        one = like(cv).grid(9, 10, ["....w....", "...www...", "wwwwwwwww", ".wwwwwww.", "..wwwww..", ".wwwwwww.", ".ww...ww."], {"w": FIRE[4]}).rect(13, 12, 1, 3, WHITE)
        over(cv, one, LACQ[3])
    ink(cv)
    # 떠 있는 빛 가루. 외곽선을 두르지 않는다
    for a, b, n in (((3, 5, 1), (24, 3, 1)) if k == 0 else ((23, 5, 0), (4, 3, 0))):
        spark(cv, a, b, n, BRASS[3])
    return cv


def stonemortar(cv: Cv, cx: float, foot: float, s: float, seed: int) -> None:
    """돌절구. 테두리가 두껍고 겉에 정 자국이 있다"""
    x, y = mesh(cv.w, cv.h)
    top = foot - 25 * s
    one = like(cv)
    turned(one, cx, [(top, 16 * s), (top + 6 * s, 16.4 * s), (top + 7 * s, 14.6 * s), (foot - 7 * s, 11 * s), (foot - 5 * s, 12 * s), (foot, 13 * s)], STONE, seed, 0.2, 1.2)
    a = alpha(one)
    r = rng(seed)
    for _ in range(26):
        px, py = int(r.integers(cx - 14 * s, cx + 13 * s)), int(r.integers(top + 8 * s, foot - 3))
        if a[py, px] and a[py, min(px + 1, cv.w - 1)]:
            one.px(px, py, STEEL[1]).px(px + 1, py + 1, STEEL[3] if px < cx else STEEL[2])
    over(cv, one)
    one = like(cv)
    e = lambda q, h, c: one.oval(round(cx - q * s), round(top - h * s / 2), round(q * 2 * s) + 1, round(h * s) + 1, c)
    e(16, 9, STEEL[4]), e(15, 8, STEEL[3]), e(12.6, 6, STEEL[0])
    over(cv, one)
    q = np.hypot((x - cx) / (11 * s), (y - top + 1.2 * s) / (4.0 * s)) + (fbm(x, y, 4, 2, seed + 4, 1) - 0.5) * 0.3
    lay(cv, clean(np.clip(np.floor(4.6 - q * 1.6 - (x - cx) / 12), 0, 4), 1), FLOUR, (q < 1) & (y < top + 2.6 * s))


def seat() -> Cv:
    """왕의 자리: 큰 계수나무 아래의 떡판과 돌절구. 바위에 앉은 떡가루에 지게가 놓였던 자국만 남았다. 왕이 가운데 아래를 가리므로 볼 것은 위와 양옆에 둔다"""
    w, h = SEAT
    cv = Cv(w, h)
    x, y = mesh(w, h)
    # 뒤쪽의 잎
    crown(cv, [(32, 50, 27, 17, -0.22), (130, 50, 27, 18, -0.24), (82, 50, 38, 17, -0.24)], 41700, 8, ramp=[NIGHT[0], WATER[0], TEAL[0], TEAL[1], TEAL[2]])
    # 떡가루가 하얗게 앉은 바위. 지게가 기대어 있던 자리만 바위 빛이다
    moonrock(cv, 133, 112, 24.5, 36, 41702, -0.8, line=INK)
    q = np.hypot((x - 134) / 20.5, (y - 110) / 31) + (fbm(x, y, 6, 6, 41703, 2) - 0.5) * 0.30
    lay(cv, clean(np.clip(np.floor(4.3 - (x - 128) / 18 - (y - 98) / 36 + (fbm(x, y, 7, 6, 41704, 2) - 0.5) * 2), 0, 3), 2), [STEEL[3], IVORY[2], IVORY[3], WHITE], clean((q < 1) + 0.0, 1) > 0)
    jige(cv, 134, 141, 1.26, STEEL[1], IVORY[1])
    # 줄기
    one = like(cv)
    for i, pts in enumerate(([(82, 134, 14), (85, 116, 11), (77, 94, 9.4), (82, 72, 8.4), (78, 46, 6.0)], [(82, 80, 7.0), (102, 62, 5.2), (128, 48, 3.0)], [(78, 84, 6.4), (56, 66, 4.8), (32, 50, 2.8)])):
        part = like(cv)
        tube(part, smooth(pts), BARK, 41705 + i, 1.4)
        over(one, part, HAIR[0])
    for a, b, c, d in ((72, 132, 52, 142), (92, 132, 110, 142), (82, 134, 80, 145)):
        tube(one, [(a, b, 5.0), (c, d, 2.0)], BARK, 41709 + a, 1.0)
    over(cv, one)
    # 앞쪽의 잎. 양 끝이 아래로 드리운다
    crown(cv, [(12, 66, 9.5, 13, -0.06), (149, 64, 9.0, 13, -0.10), (18, 48, 16, 15, 0.0), (142, 46, 16.0, 15, -0.05), (42, 36, 23, 16, 0.02), (120, 35, 24, 16, 0.0), (82, 36, 24, 15, 0.0), (32, 22, 21, 15, 0.09), (130, 22, 21, 14, 0.05), (62, 17, 22, 13, 0.13), (100, 16, 22, 13, 0.10)], 41710, 110, gap=4.6)
    # 떡판. 굵은 통나무를 반으로 켠 것
    for a in (46, 104):
        post(cv, a, 126, a - 1, 142, 3.4, 41720 + a, WOOD)
    plankpoly(cv, [(37, 118), (113, 118), (117, 123), (116, 133), (36, 133), (33, 125)], WOOD, 41722, -0.3)
    one = like(cv)
    one.poly([(39, 113), (111, 113), (117, 121), (33, 121)], DIRT[4]).line([(39, 113), (111, 113)], DIRT[5]).line([(34, 120), (116, 120)], DIRT[3])
    over(cv, one)
    ball(cv, 78, 111.5, 27, 7.8, FLOUR, 41724, 0.9, 0.4)
    # 가지 끝에 매단 별 등. 이 자리의 빛
    one = like(cv).rect(13, 72, 1, 8, HAIR[0]).rect(10, 80, 7, 2, BRASS[2]).rect(10, 80, 3, 1, BRASS[3])
    over(cv, one)
    d = np.hypot(x - 13, y - 89)
    paint(cv, np.interp(d, [0, 3, 6, 7.6], [4.8, 3.9, 2.2, 0.6]), [FOX[1], FOX[2], FIRE[3], BRASS[3], FIRE[4]], d < 7.6)
    cv.poly(five(13, 89.4, 6.4, 0.0, 0.52), FOX[1]).poly(five(13, 89.4, 5.6, 0.0, 0.52), WHITE)
    # 돌절구와 절굿공이
    drift(cv, 24, 146, 22, 5, 41726)
    one = like(cv)
    tube(one, [(26, 116, 3.8), (31, 107, 3.6), (32.4, 104, 1.9), (38, 92, 1.9), (39.6, 88.6, 3.6), (41.6, 84, 3.4)], PALE, 41730, 0.6)
    stonemortar(cv, 23, 143, 1.12, 41728)
    over(cv, one)
    lay(cv, (x < 24) * 1.0, [IVORY[3], WHITE], np.hypot((x - 24) / 9, (y - 116) / 2.4) < 1)
    drift(cv, 131, 146, 27, 4, 41732)
    # 떨어진 꽃
    for a, b in ((52, 143), (110, 144), (120, 143), (143, 144), (66, 144)):
        cv.px(a, b, BRASS[3]).px(a + 1, b, BRASS[2])
    return ink(cv)


def props() -> dict[str, Cv]:
    out = {"ricecakes": ricecakes(), "mortar": mortar(), "sacks": sacks(), "moontree": moontree(), "bucket": bucket(), "drying": drying(), "lamp0": lamp(0), "lamp1": lamp(1), "seat": seat()}
    return {f"{ID}_{k}": v for k, v in out.items()}


# ---------------------------------------------------------------- 전투 배경

EARTH = (252, 50, 40)
LAMPS = ((84, 176), (398, 172))
SHADE = STEEL[1]


def rise(x: np.ndarray) -> np.ndarray:
    """달의 둥근 지평선"""
    return 101 + ((x - 240) / 240) ** 2 * 13


def sky(cv: Cv) -> None:
    """먹빛 하늘과 은하수. 지평선은 공기가 없어 번지지 않고 또렷하다"""
    x, y = mesh(BW, BH)
    lay(cv, x * 0, [NIGHT[0]])
    # 비스듬히 흐르는 은하수
    band = (y - 66) + (x - 240) * 0.20 + np.sin(x * 0.014) * 16
    n = fbm(x + y * 0.5, y, 46, 15, 42003, 4) - 0.5
    v = 0.98 - np.abs(band) / 46 + n * 2.3 - np.clip((22 - y) / 14, 0, 2)
    lay(cv, clean(np.clip(np.floor(v * 2.2), 0, 3), 3), [NIGHT[0], NIGHT[1], BLUE[0], PURPLE[0]], (y > 5) & (y < 122))
    core = clean((v + n > 1.42) + 0.0, 3) > 0
    lay(cv, x * 0, [NIGHT[2]], core & (y > 6) & (y < 122))
    r = rng(42005)
    for _ in range(330):
        px, py = int(r.integers(2, BW - 2)), int(r.integers(4, 118))
        thick = v[py, px]
        if r.random() > 0.35 + thick * 0.35:
            continue
        c = (NIGHT[4], NIGHT[3], STEEL[3], NIGHT[4], STEEL[4], BRASS[3], BLUE[4])[int(r.integers(7))]
        cv.px(px, py, c)
    for px, py, k in ((186, 16, 1), (322, 24, 2), (306, 76, 1), (170, 58, 1), (346, 58, 1), (206, 88, 1), (386, 12, 1), (330, 92, 1), (158, 30, 1)):
        c = FIRE[4] if k == 2 else STEEL[3]
        cv.rect(px - k, py, 2 * k + 1, 1, c).rect(px, py - k, 1, 2 * k + 1, c).px(px, py, WHITE)


def earth(cv: Cv) -> None:
    """지평선 위에 뜬 푸른 땅. 밤이 든 쪽에 마을의 불빛이 몇 점 켜졌다"""
    cx, cy, r = EARTH
    x, y = mesh(BW, BH)
    nx, ny = (x - cx + 0.5) / r, (y - cy + 0.5) / r
    d = np.hypot(nx, ny)
    # 푸른 숨결. 해를 받은 쪽이 두껍다
    side = np.clip(-(nx * 0.75 + ny * 0.6) / np.maximum(d, 0.1), -1, 1)
    halo = (d - 1) * r - side * 4.2 + 2.6 + (fbm(x, y, 9, 9, 42101, 2) - 0.5) * 2.0
    lay(cv, clean(np.clip(np.floor(halo / 2.2), 0, 3), 1), [BLUE[2], BLUE[1], BLUE[1], BLUE[0]], (d >= 1) & (halo < 7.0))
    m = d < 1
    nz = np.sqrt(np.clip(1 - d * d, 0, 1))
    a = 0.42
    gx, gy = nx * math.cos(a) + ny * math.sin(a), -nx * math.sin(a) + ny * math.cos(a)
    lon, lat = np.arctan2(gx, nz), np.arcsin(np.clip(gy, -1, 1))
    u, w = lon * 26 + 120, lat * 26 + 120
    land = fbm(u, w, 15, 13, 42117, 4)
    wisp = fbm(u + fbm(u, w, 9, 9, 42121, 2) * 16, w, 17, 5.0, 42123, 3)
    light = -(nx * 0.66 + ny * 0.42) + nz * 0.62
    lev = np.clip(np.floor(1.6 + light * 3.9 + (land - 0.5) * 1.2), 0, 5)
    one = like(cv)
    # 밤이 든 쪽도 하늘보다 밝아야 둥근 땅덩이로 보인다
    sea = [BLUE[1], BLUE[1], NIGHT[3], BLUE[2], BLUE[3], BLUE[4]]
    soil = [TEAL[0], TEAL[0], LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
    puff = [NIGHT[2], NIGHT[3], NIGHT[4], STEEL[3], STEEL[4], WHITE]
    lay(one, clean(lev, 2), sea, m)
    ground_ = m & (clean((land > 0.53) + 0.0, 2) > 0)
    lay(one, clean(np.clip(lev + (land > 0.62) * 0.6, 0, 5), 2), soil, ground_)
    lay(one, clean(np.clip(lev, 0, 5), 2), puff, m & (clean((wisp > 0.61) + 0.0, 2) > 0) & (light > 0.02))
    lay(one, x * 0, [FOXF[3]], m & (d > 1 - 1.3 / r) & (light > 0.25))
    cv.paste(one, 0, 0)
    # 밤이 든 땅의 불빛
    g = rng(42131)
    ys, xs = np.nonzero(m & (light < 0.02) & (d < 0.90))
    done: list[tuple[int, int]] = []
    for _ in range(400):
        i = int(g.integers(len(xs)))
        p = (int(xs[i]), int(ys[i]))
        if len(done) < 13 and all(math.hypot(p[0] - q[0], p[1] - q[1]) > 3.2 for q in done):
            done.append(p)
            cv.px(*p, FIRE[3])
            if len(done) % 4 == 0:
                cv.px(p[0] + 1, p[1], FIRE[4]).px(p[0], p[1] + 1, FOX[2])


def hills(cv: Cv) -> None:
    """지평선의 둥근 언덕. 별빛을 받은 등성이만 희다"""
    x, y = mesh(BW, BH)
    for k, (amp, up, seed, cols) in enumerate(((13, 6, 42201, [NIGHT[1], NIGHT[2], STEEL[1], STEEL[2]]), (9, 0, 42203, [STEEL[0], STEEL[1], IVORY[0], STEEL[2], IVORY[2]]))):
        line = rise(x) - up - (fbm(x, x * 0, 34 + k * 12, 9, seed, 2) - 0.38) * amp * 2
        n = fbm(x, y, 16, 6, seed + 1, 3) - 0.5
        depth = y - line
        lev = len(cols) - 0.6 - depth * (0.34 if k == 0 else 0.22) + n * 2.2 - np.clip((line - np.roll(line, 6, 1)) * 0.5, -1, 1)
        lay(cv, clean(np.clip(np.floor(lev), 0, len(cols) - 1), 2), cols, (depth >= 0) & (y < 126))


def pit(cv: Cv, cx: float, cy: float, rx: float, ry: float, seed: int, deep: float = 1.0) -> None:
    """비스듬히 본 웅덩이. 앞쪽 안벽이 빛을 받고 뒤쪽 안벽이 그늘진다"""
    x, y = mesh(BW, BH)
    n = fbm(x, y, 9, 5, seed, 2) - 0.5
    nx, ny = (x - cx) / rx, (y - cy) / ry
    d = np.hypot(nx, ny) + n * 0.12
    way = nx * 0.5 + ny
    lay(cv, (way < 0.1) * 1.0, [ROCK[5], IVORY[2]], (d < 1.14) & (d >= 0.92) & (np.abs(way) > 0.25))
    lay(cv, clean(np.clip(np.floor(1.7 + way * 1.8 + (1 - deep) * 1.4 + n), 0, 3), 2), [STEEL[1], IVORY[0], STEEL[2], IVORY[1]], d < 0.92)


def ground(cv: Cv) -> None:
    """떡가루가 앉은 달의 땅. 싸우는 자리는 넓고 얕은 웅덩이 바닥이라 조용하다"""
    x, y = mesh(BW, BH)
    edge = rise(x) + 5 + (fbm(x, x * 0, 22, 5, 42301, 2) - 0.5) * 4
    e = y - edge
    land = e >= 0
    d = np.maximum(y - 58, 1)
    u, v = (x - 240) / d * 100, 9000 / d
    n = fbm(u, v, 26, 4.2, 42310, 3) - 0.5
    g = fbm(u, v, 11, 1.7, 42311, 2) - 0.5
    lay(cv, clean((n * 0.7 + g * 0.6 > 0.15) + 0.0, 3), [SOIL, STEEL[2]], land)
    # 푸른 얼룩만 두면 물웅덩이로 보인다. 밝기가 가까운 누런 가루를 섞는다
    lay(cv, x * 0, [ROCK[5]], land & (clean((n * 0.7 - g * 0.6 < -0.18) + 0.0, 3) > 0))
    # 한가운데는 넓고 얕은 웅덩이. 왼쪽 위의 안벽이 그늘지고 오른쪽 아래의 안벽이 빛을 받는다
    nx, ny = (x - 240) / 204, (y - 181) / 62
    far = np.hypot(nx, ny) + n * 0.10
    way = (nx * 0.6 + ny * 0.8) / np.maximum(far, 0.2)
    wall = np.clip(1 - np.abs(far - 0.93) / 0.085, 0, 1)
    crest = np.clip(1 - np.abs(far - 1.045) / 0.055, 0, 1)
    v_ = 3.5 + wall * way * 2.2 - crest * way * 1.4 + crest * 1.2 + (n * 0.8 + g * 0.8) * (0.4 + np.clip((far - 0.9) * 6, 0, 1.6))
    lay(cv, clean(np.clip(np.floor(v_), 0, 6), 3), [STEEL[1], IVORY[0], STEEL[2], IVORY[1], ROCK[5], IVORY[2], IVORY[3]], land & (far > 0.84))
    # 지평선에 닿은 끝이 별빛에 희다
    lay(cv, np.clip(np.floor(e / 1.6 + n * 3), 0, 1), [IVORY[3], IVORY[2]], land & (e < 2.6 + n * 5))
    # 등불이 번진 자리
    for px, py, rx, ry in (*((a, b, 44, 14) for a, b in LAMPS), (146, 119, 36, 8)):
        q = np.hypot((x - px) / rx, (y - py) / ry) + n * 0.6 + g * 0.3
        lay(cv, clean(np.clip(np.floor((1 - q) * 3.2), 0, 2), 2), [ROCK[5], DIRT[5], PAPER[3]], land & (clean((q < 1) + 0.0, 2) > 0))
    for i, (px, py, rx, ry, deep) in enumerate(((172, 121, 17, 3.6, 0.7), (318, 119, 13, 2.8, 0.7), (118, 226, 21, 7, 0.8), (372, 228, 17, 5.5, 0.7))):
        pit(cv, px, py, rx, ry, 42330 + i, deep)
    # 방앗간에서 떡의 산으로 오간 토끼 발자국
    for i in range(13):
        t = i / 12
        px, py = round(178 + 148 * t), round(127 + math.sin(t * math.pi) * 5 - t * 4)
        cv.rect(px, py, 3, 1, STEEL[1]).rect(px + 1, py + 2, 3, 1, STEEL[1]).px(px + 5, py + 1, STEEL[1])


def mill() -> Cv:
    """작은 방앗간. 앞이 트여 불 켜진 안에 절구가 보인다. 하늘의 푸른빛과 맞서는 따뜻한 자리"""
    w, h = 104, 74
    cv = Cv(w, h)
    x, y = mesh(w, h)
    cx, eave, foot = 50, 34, 68
    # 둥근 돌을 고른 기단
    for i, a in enumerate(range(13, 92, 8)):
        moonrock(cv, a, 69, 5.2, 3.4, 42400 + i, 0.2)
    drift(cv, 16, 72, 14, 5, 42398, NIGHT[1])
    drift(cv, 86, 72, 13, 4, 42396, NIGHT[1])
    one = like(cv)
    n =fbm(x, y, 1.6, 9, 42401, 2) - 0.5
    lay(one, np.clip(np.floor(2.6 - (x - cx) / 40 + n * 3), 0, 4), [LACQ[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]], (np.abs(x - cx) < 33) & (y > eave - 4) & (y <= foot))
    over(cv, one)
    # 트인 앞. 안쪽 벽이 등불에 환하다
    one = like(cv)
    q = np.hypot((x - cx) / 23, (y - 52) / 17)
    lay(one, clean(np.clip(np.floor(4.6 - q * 3.2), 0, 4), 1), [LACQ[2], FOX[1], FOX[2], FIRE[3], FIRE[4]], (np.abs(x - cx) < 22) & (y > eave) & (y <= foot))
    over(cv, one)
    # 안의 절구와 공이, 쌓인 떡 그림자
    dark = like(cv)
    dark.line([(50, 57), (59, 46)], DIRT[1], 2).line([(58, 48), (62, 43)], DIRT[1], 4)
    dark.poly([(41, 56), (58, 56), (55, 61), (54, 63), (58, 68), (41, 68), (45, 63), (44, 61)], DIRT[1]).poly([(41, 56), (46, 56), (48, 61), (47, 63), (47, 68), (41, 68), (45, 63), (44, 61)], DIRT[2]).oval(42, 53, 15, 5, WHITE)
    over(cv, dark, LACQ[0])
    for a, b in ((33, 66), (38, 66), (35, 62), (64, 66), (69, 66), (67, 62)):
        put_cake(cv, a, b, 6, 4, 0.2, 0, LACQ[1])
    for px in (cx - 23, cx + 23):
        post(cv, px, eave, px, foot, 1.8, 42410 + px, WOOD)
    # 처마에 건 별 등
    one = like(cv).rect(37, eave + 4, 1, 3, LACQ[0]).oval(34, eave + 6, 8, 8, FIRE[4]).oval(36, eave + 8, 4, 4, WHITE)
    over(cv, one, LACQ[1])
    thatch(cv, cx, 9, 34, 45, 42420, [HAIR[0], DIRT[0], HAIR[2], ROCK[3], PAPER[0], PAPER[1], PAPER[2]], [STEEL[3], IVORY[2], IVORY[3], WHITE], 0.02, INK, HAIR[1], 1.0)
    return ink(cv)


def cakemount(cv: Cv) -> None:
    """떡의 산. 토끼가 백 날 넘게 찧어 쌓았다. 먼 데는 눈 덮인 산으로 이어진다"""
    x, y = mesh(BW, BH)

    def top(px: np.ndarray | float) -> np.ndarray | float:
        t = np.clip(np.abs(np.asarray(px, float) - 446) / 128, 0, 1)
        return 26 + 94 * (np.hypot(t, 0.09) - 0.09) ** 0.82 - 7 * np.sin(t * 9) * t
    line = top(x) + np.clip((336 - x) / 16, 0, 1.2) * 14 + (fbm(x, x * 0, 9, 9, 42503, 2) - 0.5) * 9
    m = (y >= line) & (y < 124) & (x > 318)
    n = fbm(x, y, 12, 10, 42501, 2) - 0.5
    # 비탈의 골. 봉우리에서 비스듬히 흘러내린다
    fold = np.sin((x - 446) / 13.0 - (y - 26) / 30.0 + n * 3.0)
    tone = 0.42 + (x - 446) / 120 + fold * 0.34 + n * 0.5
    base = clean(np.clip(np.floor(3.0 - tone * 3.2 + (n > 0.10) * 1.2 + (fbm(x, y, 5, 3, 42505, 2) - 0.5) * 1.4), 0, 4), 3)
    lay(cv, base, [NIGHT[4], STEEL[3], STEEL[4], IVORY[3], WHITE], m)
    up = m & ~np.roll(m, 1, 0)
    lay(cv, x * 0, [NIGHT[1]], np.roll(up, -1, 0) & ~m)
    r = rng(42510)
    row = 0
    py = 28.0
    while py < 126:
        f = float(np.clip((py - 28) / 92, 0, 1))
        w, hh = 8 + 6 * f, 5.4 + 3.8 * f
        px = 318 + float(r.uniform(0, w))
        while px < BW + 2:
            s = float(r.uniform(0.86, 1.16))
            jx, jy = px, py + float(r.uniform(-0.34, 0.34)) * hh
            i, j = int(np.clip(jx, 0, BW - 1)), int(np.clip(jy, 0, BH - 1))
            # 떡가루가 덮은 데는 비워 둔다. 빈틈없이 쌓으면 벽돌담으로 보인다
            if jy > line[j, i] + hh * 0.5 and (f > 0.86 or n[j, i] + fold[j, i] * 0.10 < 0.13):
                t = float(tone[j, i])
                shade = (STEEL[2], NIGHT[4], NIGHT[3])[0 if t < 0.42 else 1 if t < 0.8 else 2] if f < 0.55 else (NIGHT[3], NIGHT[2], NIGHT[2])[0 if t < 0.42 else 1 if t < 0.8 else 2]
                put_cake(cv, jx, jy, round(w * s), round(hh * s), t, 2 if f > 0.5 and r.random() < 0.34 else 1 if f > 0.25 else 0, shade)
            px += w * s * float(r.uniform(0.88, 1.12))
        py += hh * 0.66
        row += 1
    # 떡을 이고 오르내리던 사다리
    one = like(cv)
    a, b = (390, 121), (414, 66)
    for dx in (0, 9):
        one.line([(a[0] + dx, a[1]), (b[0] + dx * 0.7, b[1])], DIRT[3], 2).line([(a[0] + dx + 1, a[1]), (b[0] + dx * 0.7 + 1, b[1])], DIRT[1])
    for k in range(9):
        t = (k + 0.6) / 9.4
        one.line([(round(a[0] + (b[0] - a[0]) * t) + 1, round(a[1] + (b[1] - a[1]) * t)), (round(a[0] + (b[0] - a[0]) * t + 9 - 2.7 * t), round(a[1] + (b[1] - a[1]) * t))], DIRT[4])
    over(cv, one, HAIR[0])


def bigtree() -> Cv:
    """화면 왼쪽의 큰 계수나무. 줄기가 화면 끝에 걸쳐 있어 넓은 화면에서 뒤집어 이으면 아름드리 한 그루가 된다"""
    cv = Cv(196, 176)
    crown(cv, [(20, 52, 40, 20, -0.24), (92, 44, 42, 18, -0.24), (146, 36, 26, 12, -0.22)], 42600, 10, ramp=[NIGHT[0], WATER[0], TEAL[0], TEAL[1], TEAL[2]])
    one = like(cv)
    for i, pts in enumerate(([(8, 149, 24), (13, 134, 19), (7, 112, 17), (14, 84, 15), (12, 54, 12)], [(18, 90, 9), (52, 62, 6.4), (92, 48, 4.2), (132, 38, 2.2)])):
        part = like(cv)
        tube(part, smooth(pts), BARK, 42610 + i, 1.5)
        over(one, part, HAIR[0])
    for a, b, c, d in ((28, 152, 60, 166), (18, 156, 26, 172), (6, 154, -6, 168)):
        tube(one, smooth([(a, b, 8), ((a + c) / 2 + 2, (b + d) / 2 + 1, 5), (c, d, 2.4)]), BARK, 42620 + b, 1.2)
    over(cv, one)
    # 옹이
    x, y = mesh(cv.w, cv.h)
    # 화면 끝에 반만 걸친다. 안쪽에 두면 뒤집어 이었을 때 두 눈이 되어 나무가 얼굴로 보인다
    q = np.hypot(x / 6, (y - 118) / 8)
    lay(cv, (q < 0.66) * 1.0, [BARK[4], HAIR[0]], q < 1)
    crown(cv, [(150, 50, 13, 10, -0.05), (112, 58, 14, 9, -0.08), (4, 66, 18, 15, -0.08), (168, 36, 17, 10, 0.0), (136, 38, 24, 12, 0.0), (96, 42, 26, 14, 0.0), (52, 46, 28, 16, 0.0), (10, 42, 28, 18, 0.0), (150, 24, 22, 10, 0.08), (112, 24, 26, 12, 0.08), (70, 24, 30, 14, 0.08), (24, 20, 32, 14, 0.10), (52, 12, 26, 8, 0.16), (96, 13, 22, 8, 0.14)], 42630, 150, gap=5.2, cell_=(4.2, 3.0))
    # 맨 위 두 줄은 하늘 한 빛깔이어야 한다
    cv.rect(0, 0, cv.w, 3, None)
    return cv.outline()


def boulders() -> Cv:
    """나무와 방앗간 사이의 둥근 바위. 어깨에만 떡가루가 앉았다"""
    cv = Cv(56, 50)
    x, y = mesh(cv.w, cv.h)
    moonrock(cv, 11, 38, 9.5, 10, 42683, -1.0, line=INK)
    moonrock(cv, 30, 29, 20, 21, 42681, -1.0, line=INK, pits=((8, 3, 3.4), (-6, 8, 2.4), (1, -4, 1.8)))
    moonrock(cv, 45, 42, 7.5, 7, 42684, -0.8, line=INK)
    q = np.hypot((x - 25) / 13.0, (y - 12) / 5.5) + (fbm(x, y, 5, 4, 42682, 2) - 0.5) * 0.7
    a = alpha(cv)
    lay(cv, clean(np.clip(np.floor(2.6 - (x - 22) / 12), 0, 2), 1), [IVORY[2], IVORY[3], WHITE], (clean((q < 1) + 0.0, 1) > 0) & a & np.roll(a, 2, 0))
    cv.rect(0, 47, cv.w, 3, None)
    return ink(cv)


def castshade(cv: Cv, cx: float, foot: float, rx: float, ry: float) -> None:
    x, y = mesh(BW, BH)
    d = np.hypot((x - cx) / (rx * 1.15), (y - foot) / ry) + (fbm(x, y, 9, 2, 42701, 2) - 0.5) * 0.3
    lay(cv, x * 0, [SHADE], clean((d < 1) + 0.0, 1) > 0)


def snowfall(cv: Cv) -> None:
    """천천히 내리는 떡가루. 하늘에만 두고 싸우는 땅에는 뿌리지 않는다"""
    r = rng(42801)
    for i in range(70):
        px, py = int(r.integers(4, BW - 4)), int(r.integers(8, 122))
        if math.hypot(px - EARTH[0], py - EARTH[1]) < EARTH[2] + 3:
            continue
        cv.px(px, py, (WHITE, IVORY[3], STEEL[4])[i % 3])
        if i % 9 == 0:
            spark(cv, px, py, 1, IVORY[2])
        elif i % 3 == 0:
            cv.px(px + 1, py, IVORY[2])


def bg(ps: dict[str, Cv]) -> Cv:
    cv = Cv(BW, BH)
    sky(cv)
    earth(cv)
    hills(cv)
    ground(cv)
    # 산 발치의 떡가루. 떡보다 먼저 깔아야 떡이 가루에 박혀 보인다
    x, y = mesh(BW, BH)
    n = fbm(x, y, 11, 4, 42901, 2) - 0.5
    q = np.hypot((x - 446) / 128, (y - 124) / 11) + n * 0.5
    lay(cv, clean(np.clip(np.floor(3.4 - q * 2.2 + (y < 122) * 0.6), 0, 3), 2), [STEEL[3], IVORY[2], IVORY[3], WHITE], (clean((q < 1) + 0.0, 2) > 0) & (y > 116))
    cakemount(cv)
    house = mill()
    paste_in(cv, house, 92, 118 - house.h)
    castshade(cv, 70, 126, 26, 3)
    paste_in(cv, boulders(), 40, 80)
    castshade(cv, 30, 168, 52, 8)
    paste_in(cv, bigtree(), 0, 0)
    snowfall(cv)
    g = lambda k: ps[f"{ID}_{k}"]
    for one, px, foot, rx in ((g("lamp0"), LAMPS[0][0], LAMPS[0][1], 12), (g("lamp0"), LAMPS[1][0], LAMPS[1][1], 12), (g("ricecakes"), 450, 186, 24), (g("mortar"), 24, 202, 18), (g("sacks"), 32, 239, 24), (g("drying"), 446, 238, 28), (g("bucket"), 74, 237, 13)):
        castshade(cv, px, foot - 2, rx, 4)
        standing(cv, one, px, foot)
    return cv


# ---------------------------------------------------------------- 예시 지도와 검사

PLAN = ["####################", "####################", "####################", "####################", "####..........######", "###.............####", "##...............###", "##.....###........##",
        "##.....###........##", "###...............##", "###......##......###", "####.....##.....####", "#####..........#####", "####################", "####################"]
WAY = {(5, 6), (5, 7), (5, 8), (6, 8), (6, 9), (5, 9), (6, 6), (6, 7), (6, 10), (6, 11), (6, 12), (5, 10), (5, 11), (5, 12)} | {(i, j) for i in range(7, 15) for j in (6, 9)} | {(13, 7), (13, 8), (14, 7), (14, 8), (14, 10), (14, 11), (14, 12)}
# 이 마당의 몹이 그려지기 전에 세워 보는 앞 지역의 몹. 흰 것, 검은 것, 누런 것을 섞는다 (시트, 줄)
GUESTS = (("snowfield", 1), ("roostyard", 1), ("fortuneyard", 1), ("trickfair", 0), ("fortuneyard", 4), ("roostyard", 5), ("trickfair", 2))


def mob(k: int) -> Image.Image:
    if (OUT / f"mobs_{ID}.png").exists():
        return cell(f"mobs_{ID}.png", 0, k % 4, 48, 48)
    name, row = GUESTS[k % len(GUESTS)]
    return cell(f"mobs_{name}.png", 0, row, 48, 48)


def lord() -> tuple[Image.Image, int, int]:
    """왕의 한 장과 발이 닿는 자리. 아직 없으면 흰 털의 앞 지역 왕을 세운다"""
    name = "boss_moonhare" if (OUT / "boss_moonhare.png").exists() and (SHEETS / "boss_moonhare.json").exists() else "boss_yarnsheep"
    box = json.loads((SHEETS / f"{name}.json").read_text(encoding="utf-8"))
    return cell(f"{name}.png", 0, 0, box["fw"], box["fh"]), box["ox"], box["oy"]


def demo(ts: dict[str, Cv], ps: dict[str, Cv], king_: bool = True) -> Cv:
    """FieldScene.paintMap과 같은 순서로 깐 예시 지도"""
    ch, cw = len(PLAN), len(PLAN[0])
    cv = Cv(cw * T, ch * T)
    r = rng(42950)
    solid = lambda i, j: not (0 <= i < cw and 0 <= j < ch) or PLAN[j][i] == "#"
    way = set() if king_ else {p for p in WAY if not solid(*p)}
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
        ("seat", 11, 3), ("moontree", 5, 3), ("lamp0", 7, 3), ("ricecakes", 15, 4), ("lamp1", 16, 7), ("bucket", 4, 6), ("drying", 15, 9), ("mortar", 4, 9), ("sacks", 12, 9), ("moontree", 8, 9), ("bucket", 12, 10))]
    things.append((chest(False).im, 11, 7))
    things += [(cell("heroes_field.png", 0, k * 3, 48, 48), i, j) for k, (i, j) in enumerate(((8, 6), (9, 7), (6, 6), (7, 8)))]
    folk = [(mob(k), i, j) for k, (i, j) in enumerate(((6, 5), (14, 5), (13, 6), (10, 9), (15, 10), (12, 7), (4, 8)))]
    things += folk
    boss, ox, oy = lord()
    if king_:
        things.append((boss, 11, 4))
    live = {id(q[0]) for q in things if q[0].size == (48, 48)}
    for im, i, j in sorted(things, key=lambda q: q[2]):
        px, py = i * T + 12, (j + 2) * T + 21
        if im is boss:
            shade_oval(cv, px, py, 60, 12)
            paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
            continue
        if id(im) in live:
            shade_oval(cv, px, py, 18, 6)
            py += 3
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - im.width // 2, py - im.height + 1)
    return cv


def battle(back: Cv, king_: bool) -> Cv:
    """king_이면 왕과 몹 셋, 아니면 몹 다섯"""
    cv = back.copy()
    who = [(cell("heroes_battle.png", 0, k, 64, 64), 32, 61, px, py) for k, (px, py) in enumerate(((198, 176), (196, 226), (132, 138), (128, 206)))]
    if king_:
        who.append((*lord(), 336, 200))
        who += [(mob(k), 24, 45, px, py) for k, px, py in ((5, 262, 150), (3, 254, 196), (6, 268, 230))]
    else:
        who += [(mob(k), 24, 45, px, py) for k, (px, py) in enumerate(((276, 146), (270, 214), (334, 134), (338, 180), (330, 230)))]
    for im, ox, oy, px, py in sorted(who, key=lambda q: q[4]):
        shade_oval(cv, px, py, 80 if im.width > 64 else 26, 8)
        paste_in(cv, Cv(*im.size).paste(im, 0, 0), px - ox, py - oy)
    return cv


def plain_field(ts: dict[str, Cv]) -> Cv:
    """바닥, 길, 벽 윗면, 벽을 넓게 깔아 되풀이되는 무늬가 보이는지 본다"""
    cv, r = Cv(T * 26, T * 8), rng(42960)
    for j in range(8):
        for i in range(26):
            name = f"floor{r.integers(6)}" if i < 9 else f"path{r.integers(4)}" if i < 13 else f"top{r.integers(2)}" if i < 19 or j % 4 < 2 else f"{('face', 'base')[j % 2]}{r.integers(3)}"
            cv.paste(ts[f"{ID}_{name}"], i * T, j * T)
    return cv


def gather(out: Path) -> None:
    """미리보기를 한 장에 모은다"""
    ims = {n: Image.open(out / f"{n}.png") for n in ("map", "map_seat", "tiles", "battle", "battle_king", "bg", "props")}
    gap = 12
    cols = ("map", "map_seat", "tiles"), ("battle", "battle_king", "bg", "props")
    left = max(ims[n].width for n in cols[0])
    big = Image.new("RGB", (left + gap + max(ims[n].width for n in cols[1]), max(sum(ims[n].height + gap for n in c) for c in cols)), "#7c8c98")
    for names, x0 in zip(cols, (0, left + gap)):
        at = 0
        for n in names:
            big.paste(ims[n], (x0, at))
            at += ims[n].height + gap
    big.save(out / "all.png")


TILE_NAMES = {f"{ID}_{k}{i}" for k, n in (("top", 2), ("face", 3), ("base", 3), ("floor", 6), ("extra", 2), ("path", 4)) for i in range(n)} | {f"{ID}_edge{i}" for i in range(1, 16)}
PROP_SIZES = {"ricecakes": (48, 50), "mortar": (36, 44), "sacks": (46, 36), "moontree": (46, 64), "bucket": (30, 27), "drying": (54, 46), "lamp0": (28, 50), "lamp1": (28, 50), "seat": SEAT}


def main() -> None:
    ts, ps = tiles(), props()
    back = bg(ps)
    if len(sys.argv) > 1:
        out = Path(sys.argv[1])
        preview(atlas(ts, width=264)[0], out / "tiles.png", 4, bg="#ffffff")
        preview(atlas(ps, width=160)[0], out / "props.png", 5, bg=SOIL)
        preview(demo(ts, ps).im, out / "map.png", 3)
        preview(demo(ts, ps, False).im, out / "map_seat.png", 3)
        preview(back.im, out / "bg.png", 3)
        preview(battle(back, False).im, out / "battle.png", 3)
        preview(battle(back, True).im, out / "battle_king.png", 3)
        preview(plain_field(ts).im, out / "field.png", 3)
        preview(wide_bg(back).im, out / "wide.png", 2)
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
    lum = np.concatenate([(np.array(ts[f"{ID}_floor{i}"].im)[:, :, :3] @ np.array([0.299, 0.587, 0.114])).ravel() for i in range(6)])
    print(f"바닥 밝기 평균 {lum.mean():.0f}, 표준편차 {lum.std():.1f}")
    save(tim, f"tiles_{ID}.png", tpos)
    save(pim, f"props_{ID}.png", ppos)
    save(back.im, f"bg_{ID}.png")


if __name__ == "__main__":
    main()
