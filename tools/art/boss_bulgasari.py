"""마지막 보스 불가살이.

실행: python3 tools/art/boss_bulgasari.py
결과: public/assets/boss_bulgasari.png(160x144, 7x2칸), boss_bulgasari.json
줄: 0 차가운 무쇠, 1 달궈진 몸. 칸: 대기, 숨, 웅크림, 짓밟기, 포효, 피격, 쇠 삼키기.
코끼리 코, 코뿔소 눈, 곰 몸, 범 다리, 소 꼬리. 왼쪽을 본다.
목의 방울과 붉은 끈은 누군가 길렀던 흔적, 눈 밑 녹물은 눈물 자국이다.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field, replace
from typing import Sequence

import numpy as np
from PIL import Image, ImageDraw

from mob_kit import spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

W, H = 160, 144
SOLE = 140  # 발바닥 마지막 줄. 외곽선은 141
NAMES = ["idle", "breathe", "ready", "strike", "cast", "hurt", "eat"]
Pt = tuple[float, float]
P = PAL
WHITE = "#ffffff"

_L = np.array([-0.52, -0.70, 0.49])
_L = _L / np.linalg.norm(_L)
YY, XX = np.mgrid[0:H, 0:W].astype(float)

# 재질마다 (경계값, 찬 색, 달군 색). 달군 무쇠는 어두운 틈일수록 붉게 빛난다
NIGHT, STEEL, ROCK, DIRT, LAC, FIRE, HAIR = (P[k] for k in ("night", "steel", "rock", "dirt", "lacquer", "fire", "hair"))
CUT6 = (-0.34, -0.02, 0.32, 0.66, 0.95)
CUT5 = (-0.25, 0.1, 0.48, 0.84)
CUT4 = (-0.1, 0.4, 0.84)
MAT: dict[str, tuple[Sequence[float], Sequence[str], Sequence[str]]] = {
    "iron": (CUT6, [NIGHT[0], NIGHT[1], STEEL[0], STEEL[1], STEEL[2], STEEL[3]], [INK, HAIR[0], ROCK[0], ROCK[1], ROCK[2], ROCK[4]]),
    "rust": (CUT6, [HAIR[0], ROCK[0], DIRT[0], DIRT[1], DIRT[2], DIRT[3]], [INK, HAIR[0], LAC[0], LAC[1], LAC[2], LAC[3]]),
    "steel": (CUT5, STEEL, [INK, HAIR[1], ROCK[2], ROCK[3], ROCK[5]]),
    "blade": (CUT5, STEEL, STEEL),  # 달군 몸에서도 식은 채 빛나는 칼날
    "wood": (CUT4, [LAC[0], DIRT[0], DIRT[2], DIRT[3]], [LAC[0], DIRT[0], DIRT[2], DIRT[3]]),
    "lacq": (CUT5, LAC, LAC),
    "brass": (CUT4, P["brass"], P["brass"]),
    "red": (CUT4, [LAC[0], P["red"][0], P["red"][1], P["red"][2]], [LAC[0], P["red"][0], P["red"][1], P["red"][2]]),
    "ivory": (CUT4, P["ivory"], P["ivory"]),
    "maw": (CUT4, [INK, LAC[0], P["red"][0], P["red"][1]], [P["red"][0], FIRE[1], FIRE[2], FIRE[3]]),
    "ink": ((), [INK], [INK]),
}
MID = {n: i for i, n in enumerate(MAT)}


def blur(a: np.ndarray, s: float) -> np.ndarray:
    if s <= 0:
        return a
    r = max(1, int(s * 2.5))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2)
    k /= k.sum()
    b = np.pad(a, r, mode="constant")
    b = np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 0, b)
    return np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), 1, b)


def grow(m: np.ndarray, dx: int, dy: int) -> np.ndarray:
    out = np.zeros_like(m)
    h, w = m.shape
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = m[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out


class Scene:
    """밝기, 재질, 열을 따로 쌓아 두고 마지막에 한 번 색으로 바꾼다"""

    def __init__(self) -> None:
        self.lum = np.zeros((H, W))
        self.mat = np.full((H, W), -1)
        self.heat = np.zeros((H, W))  # 안에서 새는 열. 어두운 곳일수록 밝다
        self.burn = np.zeros((H, W))  # 갈라진 금과 달궈진 끝. 명암과 무관하게 밝다
        self.over: list[tuple[int, int, str, str]] = []
        self.fx: list[tuple[int, int, str | None, str | None]] = []

    @property
    def solid(self) -> np.ndarray:
        return self.mat >= 0

    def put(self, m: np.ndarray, lum: np.ndarray | float, mat: str, heat: float | np.ndarray = 0.0, burn: float | np.ndarray = 0.0) -> None:
        self.lum = np.where(m, lum, self.lum)
        self.mat = np.where(m, MID[mat], self.mat)
        self.heat = np.where(m, heat, self.heat)
        self.burn = np.where(m, burn, self.burn)

    def cast(self, m: np.ndarray, dx: int, dy: int, k: float) -> None:
        """m이 뒤에 있는 것에 드리우는 그늘"""
        s = np.zeros_like(m)
        n = max(abs(dx), abs(dy), 1)
        for i in range(1, n + 1):
            s |= grow(m, round(dx * i / n), round(dy * i / n))
        s &= self.solid & ~m
        self.lum = np.where(s, self.lum - k, self.lum)

    def sep(self, m: np.ndarray, lum: float = -0.9) -> None:
        """앞뒤 덩어리가 만나는 경계에 어두운 선"""
        e = np.zeros_like(m)
        for d in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            e |= grow(m, *d)
        e &= self.solid & ~m
        self.lum = np.where(e, np.minimum(self.lum, lum), self.lum)

    def mass(
        self,
        pts: Sequence[Sequence[float]],
        mat: str = "iron",
        bias: float = 0.0,
        soft: float = 1.6,
        shade: tuple[int, int, float] | None = (3, 5, 0.28),
        sep: bool = True,
        heat: float = 0.0,
        curve: bool = True,
    ) -> tuple[np.ndarray, np.ndarray]:
        """(x, y, 반지름[, 앞뒤 z]) 공을 이어 붙인 덩어리. 영역과 길이 위치(0~1)를 돌려준다"""
        q = [(*p, 0.0) if len(p) == 3 else tuple(p) for p in pts]
        s = spline(q, 24) if curve and len(q) > 1 else np.array(q, float)
        r = np.maximum(s[:, 2], 0.5)
        dx = XX[..., None] - s[:, 0]
        dy = YY[..., None] - s[:, 1]
        d2 = dx**2 + dy**2
        z = np.where(d2 <= r**2, s[:, 3] + np.sqrt(np.clip(r**2 - d2, 0, None)), -1e9)
        j = z.argmax(-1)
        m = z.max(-1) > -1e8
        tk = lambda a: np.take_along_axis(a, j[..., None], -1)[..., 0]
        nx, ny = np.where(m, tk(dx) / r[j], 0), np.where(m, tk(dy) / r[j], 0)
        nz = np.sqrt(np.clip(1 - nx**2 - ny**2, 0, 1)) * m
        wgt = np.maximum(blur(m.astype(float), soft), 1e-6)
        nx, ny, nz = (blur(v, soft) / wgt for v in (nx, ny, nz))
        ln = np.sqrt(nx**2 + ny**2 + nz**2) + 1e-6
        lum = (nx * _L[0] + ny * _L[1] + nz * _L[2]) / ln + bias
        if shade:
            self.cast(m, *shade)
        if sep:
            self.sep(m)
        self.put(m, lum, mat, heat)
        return m, j / max(1, len(s) - 1)

    def spike(self, x: float, y: float, ang: float, ln: float, w: float, lum: float, mat: str = "iron", heat: float = 0.0, bend: float = 0.0, edge: float = 0.5, tip: float = 0.0, facet: float = 1.0, root: float = 0.3) -> None:
        """쇠바늘 하나. 빛 받는 모서리, 가운데, 그늘진 면으로 나눈다. ang은 도, 0이 오른쪽. tip은 끝이 달궈진 정도"""
        a = math.radians(ang)
        c, s = math.cos(a), math.sin(a)
        dx, dy = XX - x, YY - y
        t = (dx * c + dy * s) / ln
        q = np.clip(t, 0, 1)
        o = -dx * s + dy * c - bend * q**2 * ln
        hw = np.maximum(w * (1 - q) ** 0.7, 0.5)
        m = (t >= -0.12) & (t <= 1) & (np.abs(o) <= hw) & (YY <= SOLE) & (XX < W - 1)
        lit = 1 if (-s * _L[0] + c * _L[1]) > 0 else -1
        k = o * lit / hw
        v = lum + facet * np.where(k > 0.3, 0.34, np.where(k > -0.35, 0.02, -0.26)) + 0.2 * q - root * (t < 0.14)
        # 아래쪽 그늘선으로 바늘끼리 떼어 놓는다
        e = (grow(m, 1, 1) | grow(m, 0, 1)) & ~m & self.solid
        self.lum = np.where(e, self.lum - edge, self.lum)
        self.put(m, v, mat, heat, tip * q**1.5)

    def poly(self, pts: Sequence[Pt], lum: float, mat: str, sep: bool = False, heat: float = 0.0) -> np.ndarray:
        im = Image.new("1", (W, H), 0)
        ImageDraw.Draw(im).polygon([(round(x), round(y)) for x, y in pts], fill=1)
        m = np.array(im)
        if sep:
            self.sep(m)
        self.put(m, lum, mat, heat)
        return m

    def line(self, pts: Sequence[Pt], lum: float, mat: str, clip: np.ndarray | None = None, heat: float = 0.0) -> np.ndarray:
        im = Image.new("1", (W, H), 0)
        ImageDraw.Draw(im).line([(round(x), round(y)) for x, y in pts], fill=1)
        m = np.array(im)
        if clip is not None:
            m &= clip
        self.put(m, lum, mat, heat)
        return m

    def crease(self, pts: Sequence[Pt], k: float = 0.45, clip: np.ndarray | None = None, lift: float = 0.18) -> None:
        """살갗 주름. 선은 어둡게, 바로 아래는 밝게"""
        im = Image.new("1", (W, H), 0)
        ImageDraw.Draw(im).line([(round(x), round(y)) for x, y in pts], fill=1)
        m = np.array(im) & self.solid
        if clip is not None:
            m &= clip
        self.lum = np.where(m, self.lum - k, self.lum)
        d = grow(m, 0, 1) & ~m & (self.solid if clip is None else clip)
        self.lum = np.where(d, self.lum + lift, self.lum)

    def wedge(self, pts: Sequence[Pt], clip: np.ndarray) -> None:
        im = Image.new("1", (W, H), 0)
        ImageDraw.Draw(im).polygon([(round(x), round(y)) for x, y in pts], fill=1)
        m = np.array(im) & clip
        self.lum = np.where(m, np.minimum(self.lum - 1.0, -0.36), self.lum)

    def crack(self, pts: Sequence[Pt], power: float, clip: np.ndarray) -> None:
        """갈라진 틈. 찬 몸에서는 검은 금, 달군 몸에서는 불빛"""
        s = np.concatenate([np.linspace(q0, q1, 16) for q0, q1 in zip(pts, pts[1:])])
        d = np.hypot(XX[..., None] - s[:, 0], YY[..., None] - s[:, 1])
        j = d.argmin(-1)
        d = d.min(-1)
        taper = 1 - 0.6 * np.abs(j / (len(s) - 1) * 2 - 1)
        v = np.clip(power * taper - d * 0.24, 0, None) * (clip & self.solid)
        self.burn = np.maximum(self.burn, v)
        core = (d < 0.62) & clip & self.solid
        self.lum = np.where(core, -0.7, self.lum)

    def dot(self, x: float, y: float, rows: Sequence[str], legend: dict[str, tuple[str, str]]) -> None:
        """글자 지도. 색은 (찬 색, 달군 색)"""
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in legend:
                    self.over.append((round(x) + i, round(y) + j, *legend[ch]))

    # ---- 마무리
    def render(self, hot: bool) -> Cv:
        out = np.zeros((H, W, 4), np.uint8)
        idx = np.zeros((H, W), int)
        for name, (cuts, cold, warm) in MAT.items():
            m = self.mat == MID[name]
            i = sum(((self.lum > c).astype(int) for c in cuts), np.zeros((H, W), int))
            i = tidy(m, i)
            if hot and name == "maw":
                i = np.minimum(i + 1, 3)  # 뱃속의 불
            idx = np.where(m, i, idx)
            for k, c in enumerate(warm if hot else cold):
                out[m & (i == k)] = rgba(c)
        if hot:
            skin = (self.mat == MID["iron"]) | (self.mat == MID["rust"]) | (self.mat == MID["steel"]) | (self.mat == MID["blade"])
            h = np.maximum(self.heat - 0.17 * idx, self.burn - 0.05 * np.clip(idx - 1, 0, 3) * (self.mat != MID["blade"]))
            for th, c in ((0.2, LAC[1]), (0.34, FIRE[0]), (0.5, FIRE[1]), (0.68, FIRE[2]), (0.86, FIRE[3]), (1.06, FIRE[4])):
                out[skin & (h > th)] = rgba(c)
        else:
            # 뒤에서 드는 푸른 빛. 밤하늘 앞에서도 덩치가 읽히게 한다
            empty = ~self.solid
            rim = (grow(empty, -1, 0) | grow(empty, 0, -1)) & (self.mat == MID["iron"]) & (idx < 3)
            out[rim] = rgba(NIGHT[3])
        if hot:
            empty = ~self.solid
            rim = (grow(empty, -1, 0) | grow(empty, 0, -1)) & (self.mat == MID["iron"]) & (idx < 3)
            out[rim] = rgba(LAC[2])
        cv = Cv(W, H)
        cv.im = Image.fromarray(out, "RGBA")
        cv.d = ImageDraw.Draw(cv.im)
        for x, y, c, d in self.over:
            cv.px(x, y, d if hot else c)
        cv.outline(INK)
        for x, y, c, d in self.fx:
            if d if hot else c:
                cv.px(x, y, d if hot else c)
        return cv


def tidy(m: np.ndarray, idx: np.ndarray) -> np.ndarray:
    """홀로 튀는 명암 점을 이웃에 맞춘다"""
    out = idx.copy()
    for y, x in zip(*np.nonzero(m)):
        nb = [out[y + j, x + i] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= x + i < W and 0 <= y + j < H and m[y + j, x + i]]
        if len(nb) > 1 and out[y, x] not in nb:
            out[y, x] = sorted(nb)[len(nb) // 2]
    return out


# ---------------------------------------------------------------- 자세
@dataclass
class Pose:
    spine: list[tuple[float, float, float]]
    head: Pt
    tilt: float  # 머리 기울기(도). 양수면 코가 들린다
    jaw: float  # 입 벌린 정도
    trunk: list[tuple[float, float, float]]
    nf: list[tuple[float, float, float]]  # 가까운 앞다리: 어깨, 팔꿈치, 발목
    ff: list[tuple[float, float, float]]
    nh: list[tuple[float, float, float]]
    fh: list[tuple[float, float, float]]
    tail: list[tuple[float, float, float]]
    bell: Pt
    paws: dict[str, float] = field(default_factory=dict)  # 들린 발의 기울기
    bristle: float = 1.0
    eye: str = "sad"
    eat: bool = False
    sway: float = 0.0  # 방울 흔들림
    seed: int = 7


IDLE = Pose(
    spine=[(58, 66, 29), (82, 66, 34), (104, 76, 31), (120, 87, 24)],
    head=(40, 72),
    tilt=0,
    jaw=7,
    trunk=[(-20, 16, 6), (-26, 28, 5), (-28, 39, 4.2), (-23, 47, 3.7), (-16, 45, 3.2)],
    nf=[(66, 90, 17), (62, 109, 12.5), (60, 128, 8.6)],
    ff=[(46, 94, 13), (40, 111, 10), (38, 128, 7.4)],
    nh=[(116, 98, 19), (110, 115, 12), (119, 127, 8.5)],
    fh=[(98, 100, 13), (92, 114, 10), (97, 128, 8)],
    tail=[(140, 80, 3.4), (149, 86, 2.4), (151, 98, 2), (149, 108, 1.8)],
    bell=(51, 105),
)


def poses() -> list[Pose]:
    breathe = replace(
        IDLE,
        spine=[(58, 64.5, 30), (82, 64.5, 34.6), (104, 75, 31.4), (120, 86.5, 24)],
        head=(40, 74),
        trunk=[(-20, 16, 6), (-25, 28, 5), (-24, 39, 4.2), (-18, 45, 3.7), (-12, 42, 3.2)],
        tail=[(140, 80, 3.4), (149, 87, 2.4), (153, 98, 2), (152, 108, 1.8)],
        bell=(51, 106), sway=1, bristle=1.08,
    )
    ready = Pose(
        spine=[(66, 82, 28), (88, 79, 33), (108, 84, 31), (122, 93, 23)],
        head=(47, 95), tilt=-8, jaw=4,
        trunk=[(-18, 17, 6), (-25, 26, 5), (-22, 35, 4.2), (-13, 35, 3.6), (-11, 28, 3)],
        nf=[(74, 103, 17), (64, 117, 12.5), (61, 129, 8.6)],
        ff=[(54, 106, 13), (36, 115, 10), (30, 128, 7.4)],
        nh=[(120, 108, 19), (108, 121, 12), (120, 129, 8.5)],
        fh=[(102, 110, 13), (91, 119, 10), (97, 129, 8)],
        tail=[(138, 100, 3.4), (147, 101, 2.4), (153, 108, 2), (149, 118, 1.8)],
        bell=(64, 122), bristle=1.45, eye="rage",
    )
    strike = Pose(
        spine=[(60, 56, 27), (78, 64, 32), (98, 79, 31), (113, 94, 25)],
        head=(42, 52), tilt=-4, jaw=13,
        trunk=[(-20, 13, 6), (-29, 14, 5), (-34, 5, 4.2), (-32, -6, 3.6), (-26, -8, 3)],
        nf=[(64, 78, 17), (46, 92, 12.5), (31, 98, 8.6)],
        ff=[(52, 80, 13), (34, 80, 10), (22, 80, 7.4)],
        nh=[(111, 104, 19), (106, 118, 12), (116, 128, 8.5)],
        fh=[(94, 100, 13), (86, 114, 10), (92, 128, 8)],
        tail=[(130, 102, 3.4), (142, 105, 2.4), (150, 113, 2), (148, 122, 1.8)],
        paws={"nf": 32, "ff": 45}, bell=(58, 84), sway=-2, bristle=1.25, eye="rage",
    )
    cast = replace(
        IDLE,
        spine=[(60, 66, 29), (83, 68, 34), (104, 78, 31), (120, 88, 24)],
        head=(40, 60), tilt=20, jaw=15,
        trunk=[(-22, 3, 6), (-30, -7, 5), (-28, -20, 4.2), (-32, -31, 3.7), (-28, -38, 3.2)],
        nf=[(66, 91, 17), (59, 110, 12.5), (54, 128, 8.6)],
        ff=[(46, 94, 13), (36, 111, 10), (32, 128, 7.4)],
        tail=[(139, 84, 3.4), (148, 89, 2.4), (153, 99, 2), (152, 108, 1.8)],
        bell=(52, 99), sway=-1, bristle=1.4,
    )
    hurt = Pose(
        spine=[(68, 67, 28), (89, 69, 33), (108, 79, 31), (122, 90, 24)],
        head=(54, 66), tilt=16, jaw=9,
        trunk=[(-20, 13, 6), (-30, 16, 5), (-38, 25, 4.2), (-46, 24, 3.6), (-49, 17, 3)],
        nf=[(74, 92, 17), (64, 110, 12.5), (54, 128, 8.6)],
        ff=[(56, 96, 13), (42, 112, 10), (33, 128, 7.4)],
        nh=[(118, 99, 19), (112, 116, 12), (122, 128, 8.5)],
        fh=[(102, 101, 13), (95, 115, 10), (101, 128, 8)],
        tail=[(141, 86, 3.4), (150, 92, 2.4), (150, 104, 2), (146, 113, 1.8)],
        bell=(62, 101), sway=3, bristle=0.9, eye="shut",
    )
    eat = replace(
        IDLE,
        head=(42, 68), tilt=10, jaw=14,
        trunk=[(-22, 12, 6), (-32, 22, 5), (-33, 35, 4.2), (-25, 42, 3.7), (-17, 38, 3.2)],
        bell=(54, 105), eye="half", eat=True,
    )
    return [IDLE, breathe, ready, strike, cast, hurt, eat]


# ---------------------------------------------------------------- 몸
class Body:
    """등뼈를 따라가는 좌표. u 0(목)~1(엉덩이), v -1(등)~1(배)"""

    def __init__(self, p: Pose) -> None:
        self.s = spline(p.spine, 40)

    def at(self, u: float, v: float) -> tuple[float, float, float]:
        i = min(len(self.s) - 1, max(0, round(u * (len(self.s) - 1))))
        over = max(0.0, u - 1)
        a, b = self.s[max(0, i - 6)], self.s[min(len(self.s) - 1, i + 6)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        n = math.hypot(tx, ty) or 1
        x, y, r = self.s[i][:3]
        # 엉덩이 끝은 둥글게 닫힌다
        x, y, r = x + tx / n * over * r * 3, y + ty / n * over * r * 3, r * math.sqrt(max(0.0, 1 - (over * 3) ** 2))
        return x - ty / n * v * r, y + tx / n * v * r, math.degrees(math.atan2(ty, tx))


def leg(g: Scene, pts: Sequence[tuple[float, float, float]], far: bool, tilt: float | None) -> None:
    """범 다리. 녹슨 줄무늬와 두툼한 발, 쇠 발톱"""
    b = -0.36 if far else 0.12
    m, _ = g.mass(pts, "rust", bias=b, soft=1.2, shade=(2, 4, 0.2))
    x, y, _ = pts[-1]
    # 발
    a = math.radians(tilt or 0)
    c, s = math.cos(a), math.sin(a)
    at = lambda dx, dy: (x + dx * c - dy * s, y + dx * s + dy * c)
    k = 0.92 if far else 1.08
    foot = SOLE - y if tilt is None else 13 * k
    pm, _ = g.mass([(*at(1.5 * k, foot - 6 * k), 6.6 * k), (*at(-7 * k, foot - 5.2 * k), 5.6 * k)], "rust", bias=b + 0.1, soft=1.0, shade=None, sep=False)
    for i, dx in enumerate((3.2, -2.6, -8.2)):
        tx, ty = at(dx * k, foot - 3.9 * k)
        g.mass([(tx, ty, 4.1 * k)], "rust", bias=b + 0.16, soft=0.6, shade=None, sep=False)
        g.sep(np.hypot(XX - tx, YY - ty) <= 4.1 * k, -0.35 if not far else -0.6)
    for dx in (3.2, -2.6, -8.2):
        cx, cy = at((dx - 1.6) * k, foot - 3.4 * k)
        g.spike(cx, cy, 142 + (tilt or 0), 5.4 * k, 1.9 * k, 0.8 - (0.5 if far else 0), "ivory", edge=0.5, root=0)
    # 줄무늬: 바깥 선에서 안으로 파고든다
    full = m | pm
    s0 = spline([p for p in pts], 24)
    for q, side, ln in ((0.3, 1, 1.0), (0.42, -1, 1.0), (0.54, 1, 1.25), (0.67, -1, 1.15), (0.8, 1, 1.2), (0.92, -1, 1.1)):
        i = int(q * (len(s0) - 1))
        px, py, pr = s0[i][:3]
        ex, ey = px + side * (pr + 1), py - 2
        g.wedge([(ex, ey - 3), (ex - side * pr * ln * 0.55, ey + 0.6), (ex - side * pr * ln * 1.1, ey + 2.6), (ex - side * pr * ln * 0.5, ey + 3.4), (ex, ey + 2.2)], full)
    if not far:
        x1, y1, r1 = pts[1]
        g.crack([(x1 - r1 * 0.2, y1 - 6), (x1 + 2, y1), (x1 - 1, y1 + 5), (x1 + 2, y1 + 11)], 0.85, full)


def fur(g: Scene, body: Body, p: Pose) -> None:
    """몸통의 쇠털. 덩어리 명암은 몸의 둥근 면에서 가져오고, 바늘 하나하나의 대비는 낮춘다"""
    rnd = random.Random(p.seed)
    roots = []
    nu, nv = 12, 8
    for i in range(nu + 2):
        for j in range(nv):
            u = (i + 0.5 * (j % 2) + rnd.uniform(-0.2, 0.2)) / (nu - 0.5)
            v = -0.98 + 1.98 * (j + rnd.uniform(-0.2, 0.2)) / (nv - 1)
            roots.append((u, v, rnd.random()))
    base = blur(g.lum, 2.5)
    haunch = g.mat == MID["rust"]
    # 다리 위쪽은 털 밑으로 묻는다
    s = body.s
    j = ((XX[..., None] - s[:, 0]) ** 2 + (YY[..., None] - s[:, 1]) ** 2).argmin(-1)
    under = haunch & (np.hypot(XX - s[j, 0], YY - s[j, 1]) < s[j, 2] * 0.86)
    g.put(under, np.minimum(g.lum, 0.4) - 0.45, "iron", heat=0.45)
    # 엉덩이 끝을 덮는 바늘
    ex, ey, er = body.s[-1][:3]
    for i in range(16, -1, -1):
        d = -40 + i * 8
        q = math.radians(d)
        k = 0.5 + 0.28 * (i % 2)
        g.spike(ex + math.cos(q) * er * k, ey + math.sin(q) * er * k, d + 22 + rnd.uniform(-6, 6), 16 + rnd.uniform(-2, 3), 3.2, 0.12 - 0.3 * i / 16, heat=0.45, bend=0.06, facet=0.8)
    for u, v, n in sorted(roots, key=lambda q: -(q[0] + q[1] * 0.35)):
        if not 0 <= u <= 1.12:
            continue
        x, y, a = body.at(u, v)
        xi, yi = min(W - 1, max(0, round(x))), min(H - 1, max(0, round(y)))
        if g.mat[yi, xi] not in (MID["iron"], MID["rust"]):
            continue
        if haunch[yi, xi] and v > (0.72 if u > 0.4 else 0.95):
            continue
        flow = a + 8 + 27 * v + (n - 0.5) * 14 - 10 * (p.bristle - 1)
        ln = (17 + 5 * n) * (0.86 + 0.14 * p.bristle)
        # 위쪽 어깨는 밝고 배로 갈수록 그늘
        lum = 0.72 * min(0.8, float(base[yi, xi]) - 0.42 * bool(haunch[yi, xi])) + 0.08 - 0.28 * max(0, v + 0.1) - 0.22 * max(0, u - 0.55) + (n - 0.5) * 0.14
        g.spike(x, y, flow, ln, 3.3, lum, heat=0.52 - 0.3 * abs(v - 0.3) + 0.3 * math.exp(-((x - p.head[0] - 30) ** 2 + (y - p.head[1] - 22) ** 2) / 420), bend=0.06, edge=0.42, facet=0.72, root=0.4)


def tuck(g: Scene, x: float, y: float, ang: float, spread: float = 5, n: int = 4, ln: float = 12, lum: float = 0.1, back: float = 6, seed: int = 0) -> None:
    """박힌 자리를 앞에서 덮는 바늘. 쇠붙이가 살 속으로 들어간 것처럼 보이게 한다"""
    rnd = random.Random(500 + seed)
    a = math.radians(ang)
    for i in range(n):
        o = (i / max(1, n - 1) - 0.5) * 2 * spread
        rx = x - math.cos(a) * back - math.sin(a) * o
        ry = y - math.sin(a) * back + math.cos(a) * o
        g.spike(rx, ry, ang + rnd.uniform(-9, 9), ln + rnd.uniform(-2, 2), 2.9, lum + rnd.uniform(-0.08, 0.08), heat=0.5, bend=0.05, facet=0.8)


def crest(g: Scene, body: Body, p: Pose) -> None:
    """등줄기를 따라 솟은 굵은 바늘. 어깨 혹에서 가장 길다"""
    rnd = random.Random(p.seed + 1)
    for layer, (k, lum) in enumerate(((1.0, -0.3), (0.68, 0.12))):
        n = 15
        for i in range(n, -1, -1):
            u = (i + 0.5 * layer) / n
            if u > 1:
                continue
            x, y, a = body.at(u, -0.9)
            hump = 1.12 - 0.5 * u - 0.3 * max(0, 0.2 - u) / 0.2
            ln = (37 + rnd.uniform(-7, 6)) * hump * k * (0.72 + 0.28 * p.bristle)
            ang = a - (40 + 28 * p.bristle * (1 - 0.4 * u)) + rnd.uniform(-6, 6)
            g.spike(x, y + 2, ang, ln, 3.3, lum, bend=0.1, heat=0.5, tip=0.75 if layer == 0 else 0.45)


def tail(g: Scene, p: Pose) -> None:
    g.mass(p.tail, "iron", bias=0.14, soft=0.6, shade=(-3, 2, 0.5))
    (x0, y0, _), (x, y, _) = p.tail[-2], p.tail[-1]
    a = math.degrees(math.atan2(y - y0, x - x0))
    for d, ln, lum in ((26, 13, -0.2), (-26, 13, 0.0), (14, 17, 0.1), (-12, 17, 0.3), (0, 20, 0.36)):
        g.spike(x, y - 1, a + d, ln, 2.7, lum, bend=-d * 0.006, heat=0.35, tip=0.6)


# ---------------------------------------------------------------- 박힌 쇠붙이
def off(x: float, y: float, ang: float, t: float, o: float = 0) -> Pt:
    a = math.radians(ang)
    return x + math.cos(a) * t - math.sin(a) * o, y + math.sin(a) * t + math.cos(a) * o


def quad(g: Scene, x: float, y: float, ang: float, t0: float, t1: float, w0: float, w1: float, mat: str, lit: float, dark: float, heat: float = 0.0) -> None:
    """길쭉한 막대. 왼쪽 위 면이 밝다"""
    a = math.radians(ang)
    dx, dy = XX - x, YY - y
    t = dx * math.cos(a) + dy * math.sin(a)
    o = -dx * math.sin(a) + dy * math.cos(a)
    q = np.clip((t - t0) / (t1 - t0), 0, 1)
    hw = np.maximum(w0 + (w1 - w0) * q, 0.5)
    m = (t >= t0) & (t <= t1) & (np.abs(o) <= hw)
    g.sep(m)
    side = 1 if (-math.sin(a) * _L[0] + math.cos(a) * _L[1]) > 0 else -1
    g.put(m, np.where(o * side >= 0, lit, dark), mat, 0.0, np.clip(heat - t * 0.05, 0, None))


def sword(g: Scene, x: float, y: float, ang: float, blade: float, hilt: float = 9, w: float = 2.0, glow: float = 1.1) -> None:
    quad(g, x, y, ang, -3, blade, w, w, "blade", 0.95, 0.3, glow)
    quad(g, x, y, ang, blade, blade + 2, 4.2, 4.2, "brass", 0.9, 0.2)
    quad(g, x, y, ang, blade + 2, blade + 2 + hilt, 1.4, 1.4, "red", 0.9, 0.2)
    quad(g, x, y, ang, blade + 2 + hilt, blade + 4 + hilt, 2.0, 2.0, "brass", 0.9, 0.2)


FLAG = (24, 24, 23, 24, 22, 23, 21, 18, 20, 22, 21, 16, 13, 17, 19, 15, 9, 6, 8, 3)  # 줄마다 남은 천 길이


def spear(g: Scene, x: float, y: float, ang: float, ln: float, flag: float) -> None:
    """꺾인 군기. 창대에서 오른쪽으로 찢긴 천이 나부낀다"""
    quad(g, x, y, ang, -3, ln, 1.3, 1.3, "wood", 0.9, 0.15)
    ex, ey = off(x, y, ang, ln)
    quad(g, ex, ey, ang, -1, 1.5, 2.2, 2.2, "brass", 0.9, 0.2)
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    k = XX - (x + c / s * (YY - y))
    q = np.clip(k / 24, 0, 1)
    wave = np.sin(k * 0.36 - flag) * q * 2.4 + 5 * q**1.6
    k = XX - (x + c / s * (YY - wave - y))
    top = ln - 2 - (YY - wave - y) / s
    row = np.clip(top, 0, len(FLAG) - 1).astype(int)
    m = (top >= 0) & (top < len(FLAG)) & (k >= 1.5) & (k <= np.array(FLAG)[row]) & (XX < W - 2)
    m &= np.hypot(k - 8, top - 13) > 1.4
    fold = np.cos(k * 0.36 - flag)
    g.sep(m)
    g.put(m, 0.42 + 0.5 * fold - top * 0.012, "red")
    g.put(m & (top < 2), 0.45 + 0.4 * fold, "brass")


def arrow(g: Scene, x: float, y: float, ang: float, ln: float) -> None:
    quad(g, x, y, ang, -2, ln, 0.8, 0.8, "wood", 0.95, 0.5)
    a = math.radians(ang)
    dx, dy = XX - x, YY - y
    t = dx * math.cos(a) + dy * math.sin(a) - ln
    o = -dx * math.sin(a) + dy * math.cos(a)
    w = np.abs(o)
    m = (w <= 3.1) & (t >= -9 + w) & (t <= 0.5 + w) & (w > 0.6)
    g.sep(m)
    g.put(m, np.where(o < 0, 0.95, 0.3) - 0.5 * ((t % 4) < 1), "ivory")


ARMOUR = (".######.", "########", "########", "######.#", ".#####..", "..#.##..")  # 남은 비늘


def armour(g: Scene, body: Body, u0: float, v0: float) -> None:
    """살에 파묻힌 찰갑. 쇠 비늘을 붉은 끈으로 엮었다. 몸의 둥근 면을 따라 휜다"""
    s = body.s
    seg = np.concatenate([[0], np.cumsum(np.hypot(np.diff(s[:, 0]), np.diff(s[:, 1])))])
    j = ((XX[..., None] - s[:, 0]) ** 2 + (YY[..., None] - s[:, 1]) ** 2).argmin(-1)
    t = np.gradient(s[:, :2], axis=0)
    t /= np.hypot(t[:, 0], t[:, 1])[:, None] + 1e-6
    v = -(XX - s[j, 0]) * t[j, 1] + (YY - s[j, 1]) * t[j, 0]
    i0 = round(u0 * (len(s) - 1))
    # 몸 가운데선의 길이와 거기서 떨어진 거리로 비늘 칸을 나눈다
    du = np.floor(seg[j] - seg[i0] + 0.5).astype(int)
    dv = np.floor(v - v0 * s[i0, 2] + 0.5).astype(int)
    r, ry = dv // 6, dv % 6
    c, cx = du // 5, du % 5
    ok = (j > 0) & (j < len(s) - 1) & (r >= 0) & (r < len(ARMOUR)) & (c >= 0) & (c < len(ARMOUR[0]))
    keep = np.array([[ch == "#" for ch in row] for row in ARMOUR])
    m = ok & keep[np.clip(r, 0, len(ARMOUR) - 1), np.clip(c, 0, len(ARMOUR[0]) - 1)]
    g.cast(m, 2, 4, 0.35)
    g.sep(m)
    tone = 0.62 - 0.012 * dv - 0.006 * du
    g.put(m, -0.15, "steel", burn=0.5)
    face = m & (cx < 4)
    g.put(face, tone + np.choose(np.clip(cx, 0, 3), (0.3, 0.06, 0.0, -0.3)) - 0.35 * (ry == 1) + 0.25 * (ry == 5), "steel", burn=0.42 * (dv > 24) * (ry > 3))
    g.put(m & (ry == 0), np.where(cx < 3, 0.95 - 0.02 * dv, 0.1), "red")


HELM = [
    "..............rr....",
    "............rRRrr...",
    "..........yrRRrrrr..",
    "........yyybrr.rrr..",
    "......LLLSSDD...rr..",
    "....LWWLBSSSDD...r..",
    "...LWWLLBSSSSDD.....",
    "..LWWLLSBSSSSDDD....",
    "..LWLLLSBSSSSSDDD...",
    ".LLLLLSSBSSSSSDDD...",
    ".yyyyyyyyyyyybbbb...",
    ".bbbbbbbbbbbbbbbb...",
    "..SLSBSLSBSSBDDBD...",
    "..rSrBrSrBrSBrDBr...",
    "..SLSB.LSBSSB.DBD...",
    "...S....S..S........",
]
HELM_C = {"W": ("steel", 1.0), "L": ("steel", 0.7), "S": ("steel", 0.3), "D": ("steel", -0.1), "B": ("steel", -0.6), "y": ("brass", 0.95), "b": ("brass", 0.2), "r": ("red", 0.5), "R": ("red", 0.95)}


def helmet(g: Scene, x: float, y: float) -> None:
    """등에 걸린 투구. 먼저 왔던 이들의 것. (x, y)는 아래 가운데"""
    x0, y0 = round(x) - 9, round(y) - len(HELM) + 1
    m = np.zeros((H, W), bool)
    for j, row in enumerate(HELM):
        for i, ch in enumerate(row):
            m[y0 + j + (i - 9) // 4, x0 + i] = ch != "."
    g.cast(m, 2, 4, 0.5)
    g.sep(m)
    for j, row in enumerate(HELM):
        for i, ch in enumerate(row):
            if ch != ".":
                mat, lum = HELM_C[ch]
                at = y0 + j + (i - 9) // 4, x0 + i  # 오른쪽으로 기울어 걸렸다
                g.mat[at], g.lum[at] = MID[mat], lum
                g.heat[at], g.burn[at] = 0, max(0.0, 0.32 * (j - 12)) if mat == "steel" else 0


# ---------------------------------------------------------------- 머리
# 코뿔소 눈: 작고 깊고 주름졌다. 안쪽이 높고 바깥이 처져 슬퍼 보인다. (가까운 눈, 먼 눈)
EYE = {
    "sad": (["kk........", "kkkkkk....", ".kyyakkkk.", ".kywyyakkk", "..kaaaakkd", "...kkkkkd.", "....dddd.."], ["....k", "..kkk", "kkyyk", "kkyak", ".kkkd", "..dd."]),
    "rage": (["......kkkk", "...kkkkkkk", "kkkkkyyyak", "kkkywwyyak", ".kkyyyaakk", "..kkkkkkk.", "...dddd..."], ["k....", "kkk..", "kykkk", "kwykk", "kkykk", ".dkkd"]),
    "shut": (["kk........", "kkkk......", ".lkkkkk...", "..llkkkkk.", "...dllkkkk", "....ddlll."], ["...kk", ".kkkk", "kkkll", "klld."]),
    "half": (["kk........", "kkkkkk....", ".kkkkkkkk.", ".kkyyyakkk", "..kaaaakkd", "...kkkkkd.", "....dddd.."], ["....k", "..kkk", "kkkkk", "kkyak", ".kkkd", "..dd."]),
}
EYE_C = {"k": (INK, INK), "d": (NIGHT[1], LAC[0]), "a": (P["brass"][2], FIRE[2]), "y": (P["brass"][3], FIRE[4]), "w": (WHITE, WHITE), "l": (STEEL[3], ROCK[4])}
TEAR_C = {"r": (LAC[2], FIRE[1]), "o": (P["fox"][1], FIRE[3])}


EAR = [
    "....LLLLM.....",
    "..LLLLLLMMM...",
    ".LLLLMMMMMMM..",
    ".LLLMIIIIMMMD.",
    "LLLMIIIIIIMMD.",
    "LLMIIINNIIIMMD",
    "LLMIINNNNIIMMD",
    "LMMIINNNNNIMMD",
    "LMIINNNNNNIMMD",
    "MMIINNNNNNIMDD",
    ".MIINNNNNNIMD.",
    ".MIINNNNNIIMD.",
    "..MIINNNIIMD..",
]
EAR_C = {"L": ("iron", 1.0), "M": ("iron", 0.72), "D": ("iron", 0.35), "I": ("lacq", 0.0), "N": ("lacq", -0.5)}


def ear(g: Scene, x: float, y: float) -> None:
    """곰 귀. (x, y)는 아래 가운데. 밑동은 털이 덮는다"""
    x0, y0 = round(x) - 6, round(y) - len(EAR) + 1
    ch = np.full((H, W), ".")
    ch[y0:y0 + len(EAR), x0:x0 + len(EAR[0])] = np.array([list(r) for r in EAR])
    m = ch != "."
    g.cast(m, 3, 3, 0.45)
    g.sep(m, -1.2)
    for k, (mat, lum) in EAR_C.items():
        g.put(ch == k, lum, mat, heat=0.3)


HS = 1.14  # 머리 배율


def head(g: Scene, p: Pose) -> None:
    hx, hy = p.head
    a = math.radians(p.tilt)
    c, s = math.cos(a), math.sin(a)
    # tilt가 양수면 왼쪽(코)이 올라간다
    at = lambda x, y: (hx + (x * c - y * s) * HS, hy + (x * s + y * c) * HS)
    ball = lambda x, y, r, z=0.0: (*at(x, y), r * HS, z)
    j = p.jaw

    # 먼 귀
    g.mass([ball(-13, -17, 5)], bias=-0.35, soft=0.8)
    # 아래턱과 입속
    g.mass([ball(6, 9 + j * 0.3, 9), ball(-3, 13 + j * 0.8, 7.5), ball(-11, 13 + j, 6.5)], bias=-0.16, soft=1.2)
    g.poly([at(5, 6), at(-20, 8), at(-18, 11 + j), at(-10, 13 + j), at(-2, 13 + j * 0.8), at(5, 11 + j * 0.5)], 0.35 if j > 3 else -0.3, "maw")
    if j > 4:
        g.mass([ball(-1, 9 + j * 0.6, 3), ball(-9, 9 + j * 0.8, 3.6)], "maw", bias=0.35, soft=0.6, shade=None, sep=False)
    for x, ln in ((-3, 7), (-17, 6)):
        g.spike(*at(x, 12 + j * 0.9), -88 + p.tilt, ln, 1.9, 0.6, "ivory", edge=0.3)
    if p.eat:
        # 코로 말아 쥔 칼을 입에 밀어 넣는다
        sx, sy = at(-2, 13)
        tx, ty = hx + p.trunk[-1][0], hy + p.trunk[-1][1]
        ln = math.hypot(tx - sx, ty - sy)
        sword(g, sx, sy, math.degrees(math.atan2(ty - sy, tx - sx)), ln - 5, 9, 2.4, glow=0.6)
    # 먼 엄니. 코를 휘두를 때는 코에 가린다
    if p.eye != "shut":
        g.spike(*at(-20, 7.5), 94 + p.tilt, 12, 2.5, 0.62, "ivory", edge=0.6, bend=-0.1)
    # 머리통, 이마, 볼
    m, _ = g.mass(
        [ball(4, -4, 16.5, 0), ball(-6, -7, 13, 3), ball(3, 5, 11.5, 4), ball(-16, 3, 8, 1), ball(-10, 2, 10, 5)],
        bias=0.12, soft=1.8, curve=False, shade=(5, 7, 0.4), heat=0.32,
    )
    # 눈두덩
    up = -3.5 if p.eye == "rage" else 0  # 성나면 안쪽이 내려앉고 바깥이 솟는다
    b1, _ = g.mass([ball(-7, -8.5 - up, 3.4), ball(0, -7, 4.2), ball(6, -3.5 + up * 1.6, 3.4)], bias=0.24, soft=1.0, shade=(1, 3, 0.45), sep=False)
    b2, _ = g.mass([ball(-14, -8.5 - up, 3), ball(-19, -5.5 + up, 3)], bias=0.24, soft=1.0, shade=(0, 3, 0.45), sep=False)
    full = m | b1 | b2
    # 볼과 이마 주름
    g.crease([at(-3, 5), at(2, 6), at(7, 4), at(10, 0)], 0.4, full)
    g.crease([at(0, 9), at(5, 10), at(10, 7)], 0.35, full)
    g.crease([at(-12, -13), at(-7, -14), at(-1, -12)], 0.35, full)
    g.crease([at(-13, -10), at(-9, -11), at(-5, -10)], 0.4, full)
    # 볼과 정수리의 짧은 바늘
    rnd = random.Random(p.seed + 9)
    for x, y, d, ln in (
        (12, -8, 8, 12), (13, -3, 18, 13), (12, 2, 28, 14), (10, 7, 42, 14), (6, 11, 58, 12), (1, 13, 74, 9),
        (8, 4, 34, 11), (5, 8, 52, 10),
        (9, -14, -22, 13), (5, -17, -40, 13), (0, -19, -56, 13), (-5, -19, -72, 11), (-10, -17, -92, 9),
        (6, -11, -18, 13), (2, -14, -34, 13), (-3, -16, -50, 12), (-8, -15, -70, 10), (-12, -13, -95, 8),
    ):
        g.spike(*at(x, y), d + p.tilt + rnd.uniform(-4, 4), ln * (0.8 + 0.25 * p.bristle), 2.7, 0.12 if y > -9 else 0.34, heat=0.45, bend=0.06)
    # 가까운 귀
    ear(g, *at(10, -11))
    for x, y, d in ((3, -10, -24), (6, -9, -12), (9, -8, -2), (12, -8, 8)):
        g.spike(*at(x, y), d + p.tilt, 9, 2.9, 0.22 - 0.03 * x, heat=0.45, bend=0.05)
    # 윗입술 아래로 뻗은 엄니
    g.spike(*at(1, 9), 98 + p.tilt, 15, 3.2, 0.62, "ivory", edge=0.8, bend=-0.12)
    g.mass([ball(-3, 6, 4), ball(3, 8, 4.4), ball(9, 9.5 + j * 0.25, 4.2)], bias=0.16, soft=1.0, shade=(0, 2, 0.4), sep=False, heat=0.32)
    # 코
    tr = [(*at(-10, -2), 5.6, 6), (*at(-12, 5), 7, 6)] + [(hx + x, hy + y, r, 6) for x, y, r in p.trunk]
    tm, t = g.mass(tr, bias=0.1, soft=1.0, shade=(3, 4, 0.4), sep=False, heat=0.56)
    g.sep(tm & (t > 0.2), -0.6)
    ring = ((t * 17) % 1.0) < 0.3
    g.lum = np.where(tm & ring & (t > 0.08), g.lum - 0.34, g.lum)
    ex, ey, er = tr[-1][:3]
    g.put(np.hypot(XX - ex, YY - ey) <= er * 0.45, -0.9, "ink")
    # 금
    g.crack([at(-3, -19), at(0, -15), at(-3, -12), at(2, -9)], 0.95, full)
    g.crack([at(12, -7), at(7, -3), at(9, 1), at(4, 4), at(6, 8)], 1.0, full)
    g.crack([at(4, 4), at(0, 5), at(-3, 8)], 0.8, full)
    # 눈과 녹물 눈물
    tx, ty = at(1, 1)
    g.dot(tx, ty, ["rr.", ".or", ".r.", ".or", "..r", ".or", ".r.", "..r"], TEAR_C)
    fx, fy = at(-20, 0)
    g.dot(fx, fy, ["r", "r", "o", "r"], TEAR_C)
    near, far = EYE[p.eye]
    ex, ey = at(-1, -2)
    g.dot(ex - 5, ey - 3, near, EYE_C)
    ex, ey = at(-18, -3)
    g.dot(ex - 2, ey - 2, far, EYE_C)


def mane(g: Scene, p: Pose) -> None:
    """목을 두른 쇠갈기. 머리보다 먼저 그린다"""
    rnd = random.Random(p.seed + 5)
    hx, hy = p.head
    for layer, (r, ln, lum) in enumerate(((19, 21, -0.2), (15, 18, 0.12))):
        for i in range(15, -1, -1):
            d = -112 + i * 13.5 + layer * 6 + rnd.uniform(-4, 4) + p.tilt
            a = math.radians(d)
            x, y = hx + 5 + math.cos(a) * r, hy + math.sin(a) * r
            lean = d + (18 if d < 40 else -4)
            g.spike(x, y, lean, ln * (p.bristle if d < 45 else 0.95) * (1 + rnd.uniform(-0.15, 0.2)), 3.0, lum + 0.25 * max(0, -math.sin(a)), bend=0.05, heat=0.45 + 0.2 * max(0, math.sin(a)))


def bell(g: Scene, x: float, y: float, sway: float) -> None:
    """해진 붉은 끈에 매달린 작은 방울"""
    g.line([(x - 8, y - 9), (x - 3, y - 4), (x, y - 3)], 0.95, "red")
    g.line([(x + 9, y - 10), (x + 4, y - 4), (x, y - 3)], 0.5, "red")
    g.mass([(x + sway, y + 1, 4.2)], "brass", bias=0.2, soft=0.5, shade=(1, 2, 0.4))
    bx, by = round(x + sway), round(y + 1)
    g.line([(bx - 4, by + 1), (bx + 3, by + 1)], -0.5, "brass")
    g.line([(bx, by + 2), (bx, by + 3)], -0.9, "ink")


def draw(p: Pose, f: int) -> Scene:
    g = Scene()
    body = Body(p)
    a0 = body.at(0.5, 0)[2] - 6  # 몸이 선 만큼 박힌 것도 함께 기운다
    root = lambda u, v: body.at(u, v)[:2]
    leg(g, p.fh, True, p.paws.get("fh"))
    leg(g, p.ff, True, p.paws.get("ff"))
    spear(g, *root(0.47, -0.8), a0 - 76, 50, f * 1.3)
    crest(g, body, p)
    g.mass(p.spine, bias=-0.04, soft=2.5, heat=0.5)
    leg(g, p.nh, False, p.paws.get("nh"))
    leg(g, p.nf, False, p.paws.get("nf"))
    fur(g, body, p)
    tail(g, p)
    tuck(g, *p.tail[0][:2], 24, 5, 5, 15, 0.1, back=9, seed=3)
    x, y = root(0.27, -0.72)
    sword(g, x, y, a0 - 104, 20)
    tuck(g, x, y, a0 - 14, 4, 4, 13, 0.34, seed=1)
    for u, v, d, ln in ((0.98, -0.82, -48, 21), (0.86, -0.92, -62, 20)):
        x, y = root(u, v)
        arrow(g, x, y, a0 + d, ln)
        tuck(g, x, y, a0 + 2, 3, 3, 10, 0.0, seed=2)
    armour(g, body, 0.38, -0.36)
    for v in (-0.2, 0.05, 0.3, 0.52):
        x, y, a = body.at(0.37, v)
        g.spike(x - 5, y, a + 8 + 24 * v, 14, 3.1, 0.24 - 0.4 * max(0, v), heat=0.5, bend=0.05, facet=0.8)
    hx, hy = root(0.8, -0.62)
    helmet(g, hx, hy)
    for dx, d in ((-12, 24), (-7, 34), (3, 36)):
        g.spike(hx + dx, hy - 1 + dx / 4, a0 + d, 12, 2.8, 0.05, heat=0.5, facet=0.8)
    skin = g.mat == MID["iron"]
    for path, k in (
        ([(0.18, -0.3), (0.26, -0.12), (0.24, 0.06), (0.34, 0.2), (0.33, 0.4)], 1.1),
        ([(0.34, 0.2), (0.42, 0.24), (0.46, 0.4)], 0.8),
        ([(0.5, -0.6), (0.55, -0.42), (0.51, -0.3), (0.56, -0.16)], 0.95),
        ([(0.8, -0.35), (0.78, -0.1), (0.86, 0.02), (0.84, 0.25)], 1.05),
        ([(0.86, 0.02), (0.93, 0.0), (0.97, 0.12)], 0.8),
    ):
        g.crack([root(*q) for q in path], k, skin)
    mane(g, p)
    bell(g, *p.bell, p.sway)
    head(g, p)
    if NAMES[f] == "hurt":
        # 떨어져 나가는 쇳조각
        for x, y, d, ln in ((30, 48, 200, 8), (44, 34, 240, 7), (22, 66, 170, 6), (60, 24, 265, 6), (34, 24, 220, 5)):
            g.spike(x, y, d, ln, 2.4, 0.5, "blade", tip=0.95)
    embers(g, f)
    return g


def embers(g: Scene, f: int) -> None:
    """달군 몸에서 이는 불티"""
    rnd = random.Random(90 + f)
    hi = [int(np.argmax(c)) if c.any() else H for c in g.solid.T]
    for _ in range(13):
        x = rnd.randint(26, 148)
        y = hi[x] - rnd.randint(4, 20)
        if y > 3:
            n = rnd.random()
            g.fx.append((x, y, None, FIRE[3] if n > 0.5 else FIRE[2]))
            if n > 0.4:
                g.fx.append((x, y + 1, None, FIRE[1]))


def build() -> Image.Image:
    ps = poses()
    scenes = [draw(p, f) for f, p in enumerate(ps)]
    return sheet([[s.render(hot) for s in scenes] for hot in (False, True)], W, H)


META = {
    "fw": W, "fh": H, "ox": 80, "oy": SOLE + 2, "tall": 128,
    "rows": [{n: i for i, n in enumerate(NAMES)} for _ in range(2)],
}


def main() -> None:
    im = build()
    assert im.size == (W * 7, H * 2), f"크기 {im.size}"
    assert not off_palette(im), f"팔레트 밖 색 {off_palette(im)}"
    # 칸 가장자리에는 외곽선까지만 닿을 수 있다
    a = np.array(im).reshape(2, H, 7, W, 4)
    body = (a[..., 3] > 0) & (a[..., :3] != rgba(INK)[:3]).any(-1)
    for r in range(2):
        for f, name in enumerate(NAMES):
            m = body[r, :, f]
            assert not (m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any()), f"{r}줄 {name} 칸이 가장자리에서 잘림"
    assert set(np.unique(np.array(im)[:, :, 3])) <= {0, 255}, "반투명 픽셀"
    save(im, "boss_bulgasari.png", META)


if __name__ == "__main__":
    main()
