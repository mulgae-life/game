"""호랑이 삼 형제 가운데 기계 호랑이. 나무와 놋쇠로 짜 맞춘 태엽 장난감이 집채만 하다.

실행: python3 tools/art/tiger_clocktiger.py
결과: public/assets/boss_clocktiger.png(176x128, 7칸), tools/art/sheets/boss_clocktiger.json
칸: 대기, 숨(톱니가 한 칸 돈다), 준비, 물기, 신기전, 피격, 태엽 풀림. 왼쪽을 본다. 발바닥 외곽선은 y=125.
charm()은 노리개(태엽 손잡이) 24x24 아이콘을 돌려준다.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Sequence

import numpy as np
from PIL import Image, ImageDraw

from boss_kit import Big, polar
from mob_kit import WHITE, Pt, Ramp, spline
from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
W, H = 176, 128
GROUND = 125
SHIFT = 8  # 자세의 좌표를 칸 가운데로 옮기는 값
OX = 92  # 칸에서 몸의 무게중심이 놓이는 x
COLS = ["idle", "breathe", "ready", "strike", "cast", "hurt", "stun"]

HAIR, IV, ST, BR, RED, LAC, FF, FIRE, DIRT = (P[k] for k in ("hair", "ivory", "steel", "brass", "red", "lacquer", "foxfire", "fire", "dirt"))
WOOD = P["fox"]  # 주홍 칠을 한 나무
WOOD_FAR = [LAC[0], LAC[2], WOOD[0], WOOD[1]]
JET = [INK, HAIR[0], HAIR[0], HAIR[2]]  # 줄무늬 자리에 박은 검은 옻칠. WOOD와 단계가 짝을 이룬다
JET_FAR = [INK, INK, HAIR[0], HAIR[1]]
PALE = P["paper"]
BARE = DIRT[1:5]  # 칠이 벗겨진 맨나무
SMOKE = IV[1:]


class Rig(Big):
    """부품을 부품에 매달 수 있게 자세를 겹쳐 쌓는 붓"""

    def __init__(self, w: int = W, h: int = H) -> None:
        super().__init__(w, h)
        self.stack: list[tuple[float, Pt, Pt]] = []

    def push(self, deg: float = 0, piv: Pt = (0, 0), off: Pt = (0, 0)) -> "Rig":
        self.stack.append((math.radians(deg), piv, off))
        self.ang += math.radians(deg)
        return self

    def pop(self) -> None:
        self.ang -= self.stack.pop()[0]

    def at(self, x: float, y: float) -> Pt:
        for t in reversed(self.stack):
            x, y = turned((x, y), *t)
        return x, y

    # ---- 나무와 쇠
    def board(self, pts: Sequence[Pt], ramp: Ramp, r: float = 4, bias: float = 0, sep: str | None = INK, clip: np.ndarray | None = None) -> np.ndarray:
        """모서리를 깎은 널"""
        m = self.shape(pts, False)
        if clip is not None:
            m &= clip
        return self.puff(m, ramp, r, sep=sep, full=True, bias=bias)

    def beam(self, p: Pt, q: Pt, w0: float, w1: float, ramp: Ramp, bias: float = 0, clip: np.ndarray | None = None) -> np.ndarray:
        """끝이 반듯한 기둥"""
        ln = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
        nx, ny = -(q[1] - p[1]) / ln, (q[0] - p[0]) / ln
        return self.board(
            [(p[0] + nx * w0, p[1] + ny * w0), (q[0] + nx * w1, q[1] + ny * w1), (q[0] - nx * w1, q[1] - ny * w1), (p[0] - nx * w0, p[1] - ny * w0)],
            ramp, max(w0, w1), bias, clip=clip,
        )

    def swap(self, m: np.ndarray, src: Ramp, dst: Ramp) -> None:
        """명암은 두고 재질만 바꾼다"""
        a = np.array(self.cv.im)
        old = a.copy()
        for c, d in zip(src, dst):
            a[m & (old == rgba(c)).all(-1)] = rgba(d)
        self.cv.im = Image.fromarray(a, "RGBA")
        self.cv.d = ImageDraw.Draw(self.cv.im)

    def fill(self, m: np.ndarray, c: str) -> None:
        self._put(m, np.zeros(m.shape, int), [c])

    def seam(self, pts: Sequence[Pt], m: np.ndarray, ramp: Ramp, d: int = -2) -> None:
        """널과 널 사이의 틈. 아래쪽 모서리에 빛이 걸린다"""
        g = np.zeros_like(m)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
            for t in np.linspace(0, 1, n):
                x, y = self.ip(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
                if 0 <= x < self.w and 0 <= y < self.h:
                    g[y, x] = True
        self.tone(g & m, ramp, d)
        if d < -1:
            self.tone(np.roll(g, 1, 0) & m & ~g, ramp, 1)

    def stripe(self, m: np.ndarray, pts: Sequence[Pt], w: float, src: Ramp = WOOD, dst: Ramp = JET) -> None:
        self.swap(self.wedge(pts, w, 0.5) & m, src, dst)

    def nail(self, x: float, y: float) -> None:
        self.stamp(x, y, [(0, 0), (1, 0), (0, 1), (1, 1)], BR[1])
        self.stamp(x, y, [(0, 0)], BR[3])
        self.stamp(x, y, [(1, 1)], BR[0])

    def bolt(self, x: float, y: float, r: float, ramp: Ramp = BR) -> None:
        """홈이 파인 굵은 축"""
        self.ell(x, y, r, r, ramp, sep=INK, full=True)
        self.line([(x - r * 0.5, y + r * 0.35), (x + r * 0.5, y - r * 0.35)], ramp[0])


def turned(p: Pt, t: float, piv: Pt, off: Pt) -> Pt:
    c, s = math.cos(t), math.sin(t)
    dx, dy = p[0] - piv[0], p[1] - piv[1]
    return piv[0] + c * dx - s * dy + off[0], piv[1] + s * dx + c * dy + off[1]


# ================================================================ 톱니, 용수철, 태엽 손잡이
def gear(a: Rig, x: float, y: float, r: float, n: int, turn: float, ramp: Ramp, clip: np.ndarray | None = None) -> None:
    """turn은 톱니 한 칸을 1로 센 회전"""
    cx, cy = a.at(x, y)
    dx, dy = a.xx - cx, a.yy - cy
    d = np.hypot(dx, dy)
    t = (np.degrees(np.arctan2(dy, dx)) / 360 * n - turn) % 1.0
    m = d <= np.where(t < 0.52, r + 1.4, r - 1.0)
    if clip is not None:
        m &= clip
    a.puff(m, ramp, 2.2, sep=INK, full=True, bias=0.1)
    if r >= 6:
        # 살 사이의 구멍. 하나만 붉은 못으로 막혀 있어 돌아간 것이 보인다
        for k in range(4):
            g = 2 * math.pi * (k / 4 + turn / n) + 0.8
            hole = np.hypot(a.xx - cx - math.cos(g) * r * 0.56, a.yy - cy - math.sin(g) * r * 0.56) <= 1.5
            a.fill(hole & m, ramp[0] if k else RED[2])
    a.fill((d <= max(0.7, r * 0.2 if r >= 6 else 0)) & m, INK)


def coil(a: Rig, pts: Sequence[Pt], n: int, w: float) -> None:
    """옆에서 본 용수철. 뒤로 도는 줄을 먼저 깐다"""
    s = spline(pts, 40)
    at = [s[round(i * (len(s) - 1) / n)] for i in range(n + 1)]
    for back in (True, False):
        for p, q in zip(at, at[1:]):
            ln = math.hypot(*(q - p)) or 1
            ux, uy = (q - p) / ln
            x, y = (p + q) / 2
            k = ln * (0.5 if back else -0.28)
            u, v = (x - uy * w - ux * k, y + ux * w - uy * k), (x + uy * w + ux * k, y - ux * w + uy * k)
            a.limb([u, v], [0.8, 0.8] if back else [1.4, 1.4], ST[:2] if back else ST[1:], sep=INK, full=True)


def key(a: Rig, x: float, y: float, foot: Pt, k: float, deg: float = 0) -> None:
    """나비 모양 태엽 손잡이. x, y는 가운데, k는 돌아가며 좁아 보이는 정도(1이 정면)"""
    a.push(deg, foot)
    a.beam(foot, (x, y + 3), 3.4, 3, BR)
    a.beam((foot[0], foot[1] - 1), (foot[0], foot[1] - 5), 5.4, 5.4, BR)
    w = max(0.2, abs(k))
    for s in (1, -1) if k >= 0 else (-1, 1):
        wing = a.shape([(x + s * u * w, y + v) for u, v in ((1, -4), (9, -14), (20, -15), (25, -7), (22, 4), (14, 9), (5, 7), (1, 4))])
        if w > 0.4:
            wing &= ~a.shape([(x + s * u * w, y + v) for u, v in ((8.5, -3), (12, -8.5), (18, -9), (19.5, -4), (15, 3), (9.5, 2.5))])
        a.puff(wing, BR, 3.4, sep=INK, full=True, bias=0.04)
    a.ell(x, y, max(3.4, 5 * w), 5.4, BR, sep=INK, full=True, bias=0.05)
    a.ell(x, y, max(1, 2 * w), 2.2, [RED[1], RED[2]])
    a.pop()


def rocket(a: Rig, x: float, y: float, deg: float) -> None:
    """신기전. 화살촉 뒤의 약통이 불을 뿜는다. x, y는 촉 끝"""
    q = lambda d, o=0.0: polar(polar((x, y), deg + 180, d), deg + 90, o)
    a.limb([q(13), q(18, 0.8), q(23, -0.8), q(29)], [2.8, 3.4, 2, 0.5], FIRE[1:4], sep=INK, full=True)
    a.limb([q(12), q(17), q(21)], [1.8, 1.7, 0.5], FIRE[3:])
    a.beam(q(5), q(13), 2.6, 2.6, PALE)
    a.beam(q(8), q(10), 2.6, 2.6, RED[1:], bias=0.1)
    a.limb([q(5.5), q(3.4), q(0)], [3, 2, 0.5], ST[1:], sep=INK, full=True)


def puffs(a: Rig, items: Sequence[tuple[float, float, float]]) -> None:
    """뭉게뭉게 이어진 김"""
    for sep in (INK, None):
        for x, y, r in items:
            a.ell(x, y, r, r, SMOKE, sep=sep, full=True, bias=0.16)


# ================================================================ 자세
@dataclass(frozen=True)
class Leg:
    hip: Pt  # 몸통에 붙은 자리
    knee: Pt
    ankle: Pt
    paw: float = 0


@dataclass(frozen=True)
class Tiger:
    body: tuple[float, Pt] = (0, (0, 0))
    head: tuple[float, Pt] = (0, (36, 53))
    jaw: float = 0
    turn: float = 0
    key: tuple[float, float] = (1, 0)
    nf: Leg = Leg((72, 73), (72, 98), (71, 114))
    ff: Leg = Leg((58, 70), (54, 97), (53, 112))
    nh: Leg = Leg((129, 73), (131, 98), (129, 114))
    fh: Leg = Leg((112, 70), (112, 97), (111, 112))
    tail: tuple[Pt, ...] = ((136, 56), (147, 59), (156, 51), (155, 39), (149, 29), (153, 17))
    mood: str = "stare"
    fx: str = ""


# ================================================================ 몸
def leg(a: Rig, g: Leg, hip: Pt, far: bool) -> None:
    wd, jt, br = (WOOD_FAR, JET_FAR, BR[:3]) if far else (WOOD, JET, BR)
    clip = a.yy < GROUND
    (kx, ky), (ax, ay) = g.knee, g.ankle
    m = a.beam(hip, g.knee, 10, 8, wd, clip=clip)
    x, y = hip[0] + (kx - hip[0]) * 0.6, hip[1] + (ky - hip[1]) * 0.6
    a.stripe(m, [(x + 11, y - 3), (x + 2, y), (x - 6, y - 2)], 2.2, wd, jt)
    s = a.beam(g.knee, (ax, ay + 2), 6.8, 6.4, wd, clip=clip)
    x, y = (kx + ax) / 2, (ky + ay) / 2 + 1
    a.stripe(s, [(x + 8, y - 2), (x + 1, y), (x - 4, y - 1)], 1.6, wd, jt)
    a.bolt(kx, ky, 5.4, br)
    # 통나무를 깎은 발과 쇠 발톱
    a.push(g.paw, (ax, ay))
    a.beam((ax - 8, ay - 1.6), (ax + 9, ay - 1.6), 2, 2, br, clip=clip)
    b = a.board([(ax - 9, ay + 1), (ax + 9, ay + 1), (ax + 11, ay + 4), (ax + 11, ay + 10), (ax - 15, ay + 10), (ax - 17, ay + 7), (ax - 15, ay + 3)], wd, 4.5, 0.06, clip=clip)
    for i in (-10, -4, 2):
        a.line([(ax + i, ay + 4), (ax + i, ay + 8)], wd[0], b)
    for i in (-14, -8, -2):
        a.limb([(ax + i, ay + 6), (ax + i - 2, ay + 8), (ax + i - 3, ay + 10.4)], [1.9, 1.5, 0.6], ST[:3] if far else ST[2:], sep=INK, full=True, clip=clip)
    a.pop()


BODY = [(58, 46), (64, 41), (128, 41), (137, 47), (140, 58), (138, 80), (130, 89), (64, 89), (55, 80), (53, 56)]


def torso(a: Rig, t: Tiger) -> None:
    m = a.board(BODY, WOOD, 13)
    belly = a.shape([(50, 81), (142, 81), (142, 92), (50, 92)], False) & m  # 배는 칠하지 않은 널
    a.swap(belly, WOOD, PALE)
    for y, x0, x1 in ((50, 54, 139), (61, 54, 84), (61, 118, 141), (81, 54, 139)):
        a.seam([(x0, y), (x1, y)], m, WOOD if y < 80 else PALE)
    for pts in ([(62, 55), (74, 55)], [(121, 55), (132, 56)], [(124, 46), (134, 47)], [(66, 45), (74, 45)]):
        a.seam(pts, m & ~belly, WOOD, -1)
    # 등에서 흘러내리는 줄무늬
    for x, ln, w in ((62, 16, 2.6), (76, 24, 3), (97, 9, 2.6), (106, 9, 2.4), (122, 20, 2.8), (133, 24, 2.8)):
        a.stripe(m, [(x + 2, 39), (x - 1.5, 40 + ln * 0.5), (x + 2, 40 + ln)], w)
    # 통을 조인 놋쇠 테
    for x in (85, 114):
        b = a.shape([(x - 2.4, 40), (x + 2, 40), (x + 2, 90), (x - 2.4, 90)], False) & m
        a.puff(b, BR, 3, sep=INK, full=True)
        for y in (45, 85):
            a.stamp(x, y, [(0, 0)], BR[0])
    window(a, 100, 66, t)


def window(a: Rig, x: float, y: float, t: Tiger) -> None:
    """톱니가 보이는 배의 창"""
    a.ell(x, y, 17.4, 17.4, BR, sep=INK, full=True)
    a.ell(x, y, 14.4, 14.4, [INK])
    g = a.ell(x, y, 13.4, 13.4, [P["teal"][0]])
    a.ell(x + 2, y + 3, 10, 9, [P["teal"][1]], clip=g)
    gear(a, x + 7.4, y - 6.6, 5.2, 6, 0.3 - t.turn, ST[1:], g)
    gear(a, x - 3, y + 2, 8, 9, t.turn, BR, g)
    for k in range(8):
        a.stamp(*polar((x, y), k * 45 + 22, 16), [(0, 0)], BR[0])
    for p, q in (((x - 10, y - 4), (x - 5, y - 10)), ((x - 10, y - 1), (x - 8, y - 4))):  # 유리에 비친 빛
        a.line([p, q], FF[3], g)
    if t.fx == "hurt":
        a.line([(x + 1, y - 13), (x - 1, y - 5), (x + 4, y - 1), (x + 1, y + 5), (x + 6, y + 12)], WHITE, g)
        a.line([(x + 4, y - 1), (x + 13, y + 2)], WHITE, g)
        a.line([(x - 1, y - 5), (x - 10, y + 4)], WHITE, g)


def rack(a: Rig, t: Tiger) -> None:
    """등의 신기전 상자"""
    if t.fx != "cast":
        m = a.board([(66, 31), (69, 28), (93, 28), (96, 31), (96, 43), (66, 43)], BARE, 3)
        a.seam([(66, 32), (96, 32)], m, BARE)
        for x in (70, 91):
            a.beam((x, 28), (x, 43), 1.4, 1.4, BR)
        a.limb([(78, 28), (78, 25), (84, 25), (84, 28)], [1, 1, 1, 1], BR[1:], sep=INK, full=True)
        # 누가 만들었는지 모를 붉은 도장
        a.stamp(79, 34, [(x, y) for x in range(5) for y in range(5)], RED[2])
        a.stamp(79, 34, [(1, 1), (2, 1), (3, 1), (2, 2), (1, 3), (3, 3)], PALE[3])
        return
    # 뒤로 젖혀진 뚜껑과 밀려 나온 발사 틀
    a.beam((94, 41), (101, 23), 3, 3, BARE)
    a.beam((96, 35), (99, 28), 3.4, 3.4, BR)
    a.beam((72, 43), (76, 34), 2, 2, BR)
    a.beam((92, 43), (87, 33), 2, 2, BR)
    a.push(32, (82, 30))
    m = a.board([(68, 20), (98, 20), (98, 41), (68, 41)], BARE, 3)
    for y in (27, 34):
        a.seam([(68, y), (98, y)], m, BARE)
    for x in (76, 93):
        a.beam((x, 20), (x, 41), 1.4, 1.4, BR)
    f = a.board([(58, 18), (68, 20), (68, 41), (58, 43)], BARE, 2, 0.35)
    for i in range(4):
        y = 22.5 + i * 5.4
        a.ell(63, y, 2.6, 2, [INK], clip=f)
        if i in (1, 3):
            a.limb([(65, y), (61, y), (56, y)], [1.6, 1.8, 0.5], ST[1:], sep=INK, full=True)
    a.pop()


def tail(a: Rig, pts: Sequence[Pt]) -> None:
    """구슬을 꿴 꼬리"""
    s = spline(pts, 40)
    beads, acc = [s[0]], 0.0
    for p, q in zip(s, s[1:]):
        acc += math.hypot(*(q - p))
        if acc >= 6.6:
            acc = 0
            beads.append(q)
    for i, (x, y) in enumerate(beads[:-1]):
        a.ell(x, y, 4.8, 4.8, JET if i % 2 else WOOD, sep=INK, full=True)
    x, y = beads[-1]
    a.ell(x, y, 6.6, 7, JET, sep=INK, full=True)
    a.stamp(x - 3, y - 4, [(0, 0), (1, 0), (0, 1)], HAIR[3])


# ================================================================ 머리
HINGE = (14, 12)


def head(a: Rig, t: Tiger) -> None:
    deg, c = t.head
    a.push(deg, (0, 0), c)
    # 볼 갈기. 톱으로 켠 널
    ruff = a.board([(8, -16), (28, -19), (25, -10), (33, -6), (27, -1), (34, 6), (26, 8), (29, 17), (19, 16), (14, 24), (2, 18)], PALE, 4)
    for y0, x1, y1 in ((-12, 30, -8), (-2, 28, 4), (9, 26, 14)):
        a.stripe(ruff, [(x1, y1), (21, y0 + 2), (14, y0)], 1.6, PALE)
    for x, y, r in ((-17, -26, 6), (15, -26, 7.4)):
        a.ell(x, y, r, r, JET, sep=INK, full=True)
        a.ell(x - 0.4, y + 0.6, r - 2.6, r - 2.6, P["rose"], bias=0.1)
    jaw(a, t)
    # 얼굴 널
    f = a.board([(-20, -21), (-13, -26), (13, -26), (21, -20), (23, 2), (19, 14), (-10, 14), (-24, 8), (-25, -10)], WOOD, 8)
    for pts, w in (
        ([(25, -14), (18, -12), (13, -13)], 2.2), ([(25, -4), (19, -3), (13, -5)], 2.2), ([(24, 6), (17, 5), (11, 3)], 2),
        ([(10, -28), (12, -23), (10, -19)], 2), ([(18, -26), (18, -22), (15, -18)], 1.8), ([(-18, -26), (-16, -22), (-17, -19)], 1.8), ([(-27, -2), (-23, -1), (-20, -3)], 1.8),
    ):
        a.stripe(f, pts, w)
    # 주둥이
    z = a.board([(-27, 3), (-21, -1), (-4, -1), (4, 4), (6, 12), (1, 16), (-24, 16), (-29, 12)], [*PALE[1:], IV[3]], 6, -0.12)
    a.line([(-15, 4), (-15, 15)], PALE[0], z)
    for x, y in ((-23, 8), (-20, 11), (-24, 12), (-8, 8), (-4, 10), (-8, 12)):
        a.px([(x, y)], HAIR[1])
    a.board([(-21, -5), (-10, -5), (-8, -2), (-13, 4), (-17, 4), (-22, -2)], RED, 3)
    # 윗니
    for i in (-16, -11, -6, -1):
        a.stamp(i, 16, [(x, y) for x in range(4) for y in range(3)], IV[3])
        a.stamp(i, 16, [(3, 0), (3, 1), (0, 2), (1, 2), (2, 2), (3, 2)], IV[2])
        a.stamp(i, 16, [(4, 0), (4, 1), (4, 2)], INK)
    a.stamp(-16, 19, [(i, 0) for i in range(19)], INK)
    for x, b in ((-22, 2), (4, -1)):
        a.limb([(x, 15), (x, 19), (x + b, 24)], [2.7, 2.2, 0.6], IV, sep=INK, full=True, bias=0.15)
    a.bolt(*HINGE, 4.6)
    eyes(a, t)
    # 이마의 놋쇠판에 새긴 한 일 자
    a.board([(-13, -29), (5, -29), (6, -19), (-4, -16), (-14, -19)], BR, 2.4, 0.05)
    a.limb([(-10, -23), (2, -23)], [1.1, 1.1], [INK])
    a.pop()


def jaw(a: Rig, t: Tiger) -> None:
    """경첩에 매달린 아래턱"""
    if t.jaw > 6:
        # 목구멍과 붉게 칠한 널 혀
        tip = turned((-19, 17), math.radians(-t.jaw), HINGE, (0, 0))
        mid = turned((-2, 19), math.radians(-t.jaw), HINGE, (0, 0))
        a.board([(13, 8), (-20, 12), tip, mid, (15, 17)], [INK, INK, LAC[0], RED[0]], 7, sep=None)
        lick = [turned(p, math.radians(-t.jaw * 0.7), HINGE, (0, 0)) for p in ((8, 13), (-6, 11), (-15, 14))]
        a.limb(lick, [3, 3.4, 2.6], RED, sep=INK, full=True)
    a.push(-t.jaw, HINGE)
    if t.jaw > 6:
        for i in (-14, -9, -4, 1):
            a.board([(i, 11), (i + 3.4, 11), (i + 3.4, 16), (i, 16)], IV[1:], 2)
        a.limb([(-20, 16), (-21, 11), (-19, 6)], [2.7, 2.1, 0.6], IV, sep=INK, full=True, bias=0.15)
    j = a.board([(18, 8), (20, 16), (12, 25), (-20, 26), (-26, 22), (-25, 16), (6, 15)], PALE, 5)
    a.seam([(-25, 21), (13, 20)], j, PALE)
    a.stripe(j, [(10, 27), (8, 23), (9, 20)], 1.5, PALE)
    a.stripe(j, [(2, 27), (1, 24), (2, 22)], 1.3, PALE)
    a.pop()


SPIRAL = [".kkkkk.", "k.....k", "k.kkk.k", "k...k.k", ".kkk..k", "......k", ".....k."]


def eyes(a: Rig, t: Tiger) -> None:
    hot = t.mood in ("focus", "fierce", "fire")
    for x, y, r, near in ((-16, -8, 6.2, False), (3, -8, 7.8, True)):
        if t.mood == "ouch" and near:
            a.ell(x, y, r, r, BR, sep=INK, full=True)
            a.ell(x, y, r - 1.8, r - 1.8, [INK])
            a.ell(x, y + 1, r - 3.4, r - 4, [LAC[0]])
            continue
        a.ell(x, y, r, r, BR, sep=INK, full=True)
        e = a.ell(x, y, r - 1.7, r - 1.7, [FF[1], FF[2], FF[3]] if hot else [IV[2], IV[3], WHITE])
        if t.mood == "dizzy":
            a.stamp(x - 3, y - 3, [(i, j) for j, row in enumerate(SPIRAL) for i, ch in enumerate(row) if ch == "k"], INK)
            continue
        if t.mood == "ouch":
            a.fill(e, INK)
            a.stamp(x, y, [(i, j) for i in (-3, -2, -1, 0, 1, 2) for j in (-3, -2, -1, 0, 1, 2) if i == j or i + j == -1], FF[3])
            continue
        px, py = x - 1.4, y + 1
        if not hot:
            a.ell(px, py, r * 0.52, r * 0.52, [FF[0], FF[1], FF[2]], clip=e)
        a.ell(px, py, r * 0.32, r * 0.36, [INK], clip=e)
        a.stamp(px - 1, py - 1.6, [(0, 0)], WHITE)
    # 옻칠한 눈썹. 화가 나면 안쪽이 내려온다
    d = {"stare": 0, "focus": 2.4, "fierce": 1.6, "fire": 2, "ouch": -5, "dizzy": -4}[t.mood]
    a.board([(-10, -12 + d), (-15, -16), (-23, -19 - d * 0.3), (-25, -15 - d * 0.3), (-20, -13), (-16, -11 + d * 0.5), (-11, -8 + d)], JET, 3, 0.1)
    a.board([(-5, -12 + d), (2, -17), (14, -20 - d * 0.3), (16, -15 - d * 0.3), (9, -13), (3, -11 + d * 0.5), (-4, -7.6 + d)], JET, 3, 0.1)


def whiskers(a: Rig, t: Tiger) -> None:
    """놋쇠 철사 수염. 외곽선을 두른 뒤에 얹어야 가늘게 남는다"""
    a.push(t.head[0], (0, 0), t.head[1])
    droop = {"dizzy": 6, "ouch": -6, "stare": 0}.get(t.mood, -3)
    reach = min(9, t.head[1][0] + SHIFT - 30)  # 칸 밖으로 나가지 않는 길이
    for pts in (
        [(-28, 6), (-28 - reach * 0.6, 4 + droop * 0.4), (-28 - reach, 1 + droop)],
        [(-29, 10), (-29 - reach * 0.6, 10 + droop * 0.4), (-29 - reach, 9 + droop)],
        [(4, 5), (12, 3 + droop * 0.4), (21, 1 + droop)],
        [(3, 1), (11, -2 + droop * 0.4), (20, -6 + droop)],
    ):
        q = [tuple(v) for v in spline(pts, 8)]
        a.line([(x, y + 1) for x, y in q], INK)
        a.line(q, BR[3])
    a.pop()


# ================================================================ 조립
def spin(a: Rig, x: float, y: float, rx: float, ry: float, arcs: Sequence[tuple[float, float]], c: str) -> None:
    """돌아가는 자국"""
    for t0, t1 in arcs:
        pts = [(x + math.cos(math.radians(t)) * rx, y - math.sin(math.radians(t)) * ry) for t in np.linspace(t0, t1, 14)]
        a.line(pts, c)


def tiger(t: Tiger) -> Rig:
    a = Rig()
    a.push(0, (0, 0), (SHIFT, 0))
    deg, off = t.body
    body = (deg, (96, 66), off)

    def on(p: Pt) -> Pt:
        return turned(p, math.radians(deg), body[1], off)

    tail(a, t.tail)
    leg(a, t.fh, on(t.fh.hip), True)
    leg(a, t.ff, on(t.ff.hip), True)
    if t.fx == "cast":
        puffs(a, ((112, 33, 6), (121, 27, 7), (131, 32, 5), (126, 20, 4)))
    a.push(*body)
    if t.fx == "stun":
        coil(a, [(82, 40), (81, 26), (86, 12), (80, -2)], 7, 6)
    key(a, 116, 19, (116, 42), *t.key)
    if t.fx != "stun":
        rack(a, t)
    torso(a, t)
    if t.fx == "stun":
        # 터져 나온 태엽에 뚜껑이 날아갔다
        a.board([(68, 37), (96, 37), (97, 43), (67, 43)], BARE, 2)
        a.beam((70, 37), (70, 43), 1.2, 1.2, BR)
        a.beam((93, 37), (93, 43), 1.2, 1.2, BR)
    a.pop()
    for g in (t.nh, t.nf):
        h = on(g.hip)
        leg(a, g, h, False)
        m = a.ell(*h, 13, 13, WOOD, sep=INK, full=True)
        for k in (-30, 25, 80):
            a.stripe(m, [polar(h, k, 14), polar(h, k + 8, 10), polar(h, k + 4, 7)], 1.9)
        a.bolt(*h, 5)
    neck(a, on((60, 58)), t)
    head(a, t)
    extras(a, t)
    a.outline()
    whiskers(a, t)
    if t.fx == "ready":
        kx, ky = on((116, 19))
        spin(a, kx, ky, 26, 8, ((200, 262), (278, 340)), WHITE)
        spin(a, kx, ky - 7, 22, 7, ((20, 84), (100, 160)), IV[2])
    return a


def neck(a: Rig, p: Pt, t: Tiger) -> None:
    hx, hy = t.head[1]
    q = (hx + 12, hy + 2)
    if t.fx == "strike":
        a.beam(p, q, 5, 5, BR)
        coil(a, [q, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 - 2), p], 8, 10)
        a.beam((p[0] - 2, p[1]), (p[0] + 4, p[1]), 14, 14, BR)
        return
    a.beam(p, q, 13, 12, BR)


def extras(a: Rig, t: Tiger) -> None:
    if t.fx == "ready":
        puffs(a, ((6, 88, 4), (0, 90, 5), (-3, 84, 3.4), (74, 23, 3.6), (79, 18, 4.4), (84, 21, 3)))
    if t.fx == "cast":
        for x, y, d in ((34, 6, 156), (22, 22, 160), (2, 9, 164)):
            rocket(a, x, y, d)
    if t.fx == "hurt":
        hx, hy = t.head[1]
        coil(a, [(hx + 2, hy - 10), (hx - 8, hy - 20), (hx - 20, hy - 24)], 6, 3)
        a.ell(hx - 25, hy - 25, 6.4, 6.4, [IV[2], IV[3], WHITE], sep=INK, full=True)
        a.ell(hx - 27, hy - 24, 3.4, 3.4, [FF[0], FF[1], FF[2]])
        a.ell(hx - 27, hy - 24, 1.7, 1.7, [INK])
        gear(a, 88, 10, 6.4, 8, 0.2, BR)
        gear(a, 71, 9, 4.4, 6, 0.1, ST[1:])
        a.bolt(0, 68, 3.4)
        coil(a, [(-1, 111), (8, 105), (18, 107)], 4, 4)
        a.push(-35, (14, 86))
        a.board([(7, 83), (19, 83), (22, 86), (19, 89), (7, 89)], WOOD, 2.4)
        a.nail(9, 85)
        a.pop()
    if t.fx == "stun":
        puffs(a, ((62, 55, 4), (67, 48, 5.4), (73, 53, 4)))
        gear(a, 82, 13, 5.4, 7, 0.2, BR)


IDLE = Tiger()
FRAMES = [
    IDLE,
    replace(IDLE, body=(0, (0, 1)), head=(1.5, (36, 55)), jaw=3, turn=0.5, key=(0.72, 0), tail=((136, 57), (147, 60), (157, 53), (157, 41), (151, 31), (156, 19))),
    replace(
        IDLE, body=(-5, (7, 11)), head=(-4, (42, 70)), turn=1.2, key=(-0.5, 0), mood="focus", fx="ready",
        nf=Leg((72, 73), (70, 103), (76, 114)), ff=Leg((58, 70), (52, 103), (57, 112)),
        nh=Leg((129, 73), (128, 102), (136, 114)), fh=Leg((112, 70), (110, 101), (117, 112)),
        tail=((142, 62), (153, 60), (158, 50), (157, 39), (157, 28), (154, 17)),
    ),
    replace(
        IDLE, body=(-3, (10, 2)), head=(6, (24, 48)), jaw=40, turn=2.3, key=(0.85, 6), mood="fierce", fx="strike",
        nf=Leg((72, 73), (62, 93), (45, 103), 22), ff=Leg((58, 70), (58, 98), (48, 112)),
        nh=Leg((129, 73), (145, 98), (147, 114)), fh=Leg((112, 70), (124, 97), (126, 112)),
        tail=((146, 60), (154, 58), (160, 50), (160, 40), (158, 31), (160, 23)),
    ),
    replace(
        IDLE, body=(-4, (2, 5)), head=(-3, (36, 65)), jaw=10, turn=3.0, key=(-0.8, 0), mood="fire", fx="cast",
        nf=Leg((72, 73), (67, 101), (70, 114)), ff=Leg((58, 70), (47, 100), (46, 112)),
        nh=Leg((129, 73), (133, 99), (133, 114)), fh=Leg((112, 70), (113, 98), (115, 112)),
        tail=((138, 62), (149, 66), (157, 60), (158, 49), (155, 39), (158, 28)),
    ),
    replace(
        IDLE, body=(8, (8, 0)), head=(14, (48, 46)), jaw=20, turn=0.8, key=(0.9, 16), mood="ouch", fx="hurt",
        nf=Leg((72, 73), (62, 90), (46, 96), 25), ff=Leg((58, 70), (62, 97), (58, 112)),
        nh=Leg((129, 73), (142, 100), (138, 114)), fh=Leg((112, 70), (122, 99), (120, 112)),
        tail=((145, 66), (154, 72), (161, 66), (160, 55), (156, 47), (160, 38)),
    ),
    replace(
        IDLE, body=(-4, (4, 23)), head=(-7, (32, 93)), jaw=6, turn=0.2, key=(0.6, 34), mood="dizzy", fx="stun",
        nf=Leg((72, 73), (76, 109), (62, 114)), ff=Leg((58, 70), (50, 104), (36, 112)),
        nh=Leg((129, 73), (146, 106), (150, 114)), fh=Leg((112, 70), (120, 104), (114, 112)),
        tail=((140, 82), (150, 88), (157, 97), (159, 107), (156, 117)),
    ),
]


# ================================================================ 노리개
def charm() -> Cv:
    """태엽 손잡이. 붉은 매듭 끈과 술을 달았다"""
    a = Rig(24, 24)
    a.beam((10.5, 9), (10.5, 21), 1.4, 1.4, BR)
    for y in (16, 19):  # 태엽 구멍에 물리는 이
        a.cv.rect(6, y, 4, 2, BR[1]).rect(6, y, 4, 1, BR[3])
    for s in (-1, 1):
        w = a.shape([(11 + s * u, 7 + v) for u, v in ((0.5, -2), (4, -5), (8, -5), (9.6, -1.5), (8.5, 3), (4.5, 4.6), (0.5, 2))])
        w &= ~a.shape([(11 + s * u, 7 + v) for u, v in ((3.6, -1), (5, -2.4), (7, -2), (7, 0.6), (5.2, 1.8), (3.6, 1))])
        a.puff(w, BR, 2.4, sep=INK, full=True, bias=0.04)
    a.ell(11, 7, 2.6, 3, BR, sep=INK, full=True, bias=0.1)
    a.cv.px(11, 7, RED[3]).px(11, 8, RED[2])
    # 끈, 옥구슬, 술
    a.cv.dots([(17, 7), (18, 8), (18, 9), (18, 10), (18, 11)], RED[2])
    a.grid(16, 12, [".tt..", "tTTd.", "tTdd.", ".rr..", "orrs.", "orrs.", "orrs.", "orrs.", "o.r.."], {
        "t": P["teal"][3], "T": P["teal"][2], "d": P["teal"][1], "o": RED[3], "r": RED[2], "s": RED[1],
    })
    a.outline()
    return a.cv


# ================================================================ 뽑기
def build() -> None:
    rigs = [tiger(t) for t in FRAMES]
    ink = rgba(INK)
    for c, a in zip(COLS, rigs, strict=True):
        px = np.array(a.cv.im)
        assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{c}: 반투명 픽셀"
        rim = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
        cut = int(((rim[:, 3] > 0) & (rim != ink).any(-1)).sum())
        assert not cut, f"{c}: 가장자리 잘림 {cut}px"
        low = int(np.nonzero(px[:, :, 3])[0].max())
        assert low == GROUND, f"{c}: 발바닥 y={low}, 기대 {GROUND}"
    im = sheet([[a.cv for a in rigs]], W, H)
    assert not off_palette(im) and not off_palette(charm().im), "팔레트 밖 색"
    top = int(np.nonzero(np.array(rigs[0].cv.im)[:, :, 3])[0].min())
    save(im, "boss_clocktiger.png", {
        "fw": W, "fh": H, "ox": OX, "oy": GROUND + 1, "tall": GROUND + 1 - top,
        "rows": [{c: i for i, c in enumerate(COLS)}],
    })


if __name__ == "__main__":
    build()
