"""사냥터에서 걸어 다니는 네 직업.

- 프레임 48x48. 가로: 서기, 걷기A(왼발 앞), 걷기B(오른발 앞)
- 세로: warrior, rogue, mage, taoist 순서로 각각 아래, 위, 오른쪽
- 몸 중심 x=24, 외곽선을 포함한 신발 바닥 y=44
- 부위마다 외곽선을 두른 뒤 뒤에서 앞으로 겹친다
"""
from __future__ import annotations

from collections.abc import Callable, Sequence

from pix import INK, PAL, Cv, off_palette, save, sheet

FW = FH = 48
STAND, STEP_A, STEP_B = 0, 1, 2

SKIN = dict(zip("1234", PAL["skin"]))
BASE = {**SKIN, "K": INK, "Q": PAL["hair"][0], "q": PAL["hair"][1], "e": PAL["hair"][2], "r": PAL["hair"][3]}
STEEL = dict(zip("asdfg", PAL["steel"]))
BRASS = dict(zip("wxyz", PAL["brass"]))
RED = dict(zip("hijU", PAL["red"]))
WOOD = dict(zip("tTcC", PAL["dirt"]))
IVORY = dict(zip("5678", PAL["ivory"]))

WAR = {**BASE, **STEEL, **BRASS, **RED, **WOOD, **dict(zip("lmnop", PAL["lacquer"]))}
ROG = {**BASE, **STEEL, **IVORY, **dict(zip("bnmB", PAL["blue"]))}
MAG = {**BASE, **BRASS, **RED, **WOOD, **dict(zip("ovpPu", PAL["purple"])), **dict(zip("FGHI", PAL["fire"]))}
TAO = {**BASE, **WOOD, **IVORY, **dict(zip("ghjk", PAL["teal"]))}


def part(rows: Sequence[str], x: int, y: int, legend: dict[str, str], line: str | None = INK) -> Cv:
    """글자 지도 한 부위를 찍고 외곽선을 두른다"""
    widths = {len(r) for r in rows}
    assert len(widths) == 1, f"줄 길이 불일치: {[(i, len(r)) for i, r in enumerate(rows)]} {rows[0]!r}"
    cv = Cv(FW, FH).grid(x, y, rows, legend)
    return cv.outline(line) if line else cv


def stack(*layers: Cv) -> Cv:
    out = Cv(FW, FH)
    for layer in layers:
        out.paste(layer, 0, 0)
    return out


def mirror(rows: Sequence[str]) -> list[str]:
    return [r[::-1] for r in rows]

# ---------------------------------------------------------------- 전사

W_HEAD_F = [
    ".....sdfdss....",
    "...sdfggfdss...",
    "..sdfggfdddss..",
    ".sdfggfddddsss.",
    ".sdfgfdddddssa.",
    "sddffddddddsssa",
    "sddfdddddddsssa",
    "xyzzyyyyyyyyxxw",
    "wxxxxxxxxxxxwww",
    "sdQQQQ222QQQQsa",
    "sd23333433322sa",
    "sd3WKK443KKW3sa",
    "sd34KK443KK32sa",
    "ad34443443332sa",
    ".a2443111332aa.",
    "..a24433332a...",
]
W_TUFT_F = [
    "...Uj..",
    ".Ujjjj.",
    "Ujjjjii",
    "jjjiiih",
    ".jiihh.",
]
W_HEAD_B = [
    ".....sdfdss....",
    "...sdfggfdss...",
    "..sdfggfdddss..",
    ".sdfggfddddsss.",
    ".sdfgfdddddssa.",
    "sddffddddddsssa",
    "sddfdddddddsssa",
    "xyzzyyyyyyyyxxw",
    "wxxxxxxxxxxxwww",
    "sdffdddddddsssa",
    "ssssssssssssaaa",
    "sdffdddddddsssa",
    "ssssssssssssaaa",
    "sdffdddddddsssa",
    ".sssssssssaaaa.",
]
W_HEAD_S = [
    "....sdfddss....",
    "..sdfggfddss...",
    ".sdfggfddddss..",
    ".sdfgfdddddsss.",
    "sdfggfdddddssa.",
    "sdffddddddddssa",
    "sddfddddddddssa",
    "xyzzyyyyyyyyyxx",
    "wxxxxxxxxxxxxww",
    "sdffdds122QQQQ.",
    "sssssds2333333.",
    "sdffdds344KW34.",
    "sssssds344KK344",
    "sdffdds34444443",
    ".sssssds344311.",
    "...aaaas34433..",
]
W_PAD_L = [
    "..dffd.",
    ".dfgfds",
    "dffddds",
    "xyyyyxw",
    "dfdddss",
    ".sssaa.",
]
W_PAD_R = [
    ".dfdds.",
    "ddfddss",
    "ddddssa",
    "xyyyxxw",
    "dddsssa",
    ".sssaa.",
]
W_ARM = [
    "mnm.",
    "nnnm",
    "nnnm",
    "dfds",
    "dfds",
    "ssaa",
    "3443",
    "2332",
]
W_LEGS = {"cloth": ("T", "t"), "boot": ("r", "e", "q")}


def scales(mask: Sequence[str], x: int, y: int, light_to: int, dark_from: int) -> Cv:
    """비늘 갑옷. 세 줄이 비늘 한 단이고, 단마다 반 칸씩 어긋난다"""
    cv = Cv(FW, FH)
    c = PAL["lacquer"]
    tones = [(c[4], c[3], c[1]), (c[3], c[2], c[1]), (c[2], c[2], c[0])]
    for j, row in enumerate(mask):
        band, r = divmod(j, 3)
        for i, ch in enumerate(row):
            if ch == ".":
                continue
            side = 0 if i < light_to else 2 if i >= dark_from else 1
            seam = (i + band * 2) % 4 == 3
            tone = tones[side][r]
            if seam and r < 2:
                tone = tones[side][min(r + 1, 2)] if r == 0 else c[1]
            cv.px(x + i, y + j, tone)
    return cv


def leg(x: int, top: int, bottom: int, cloth: Sequence[str], boot: Sequence[str], legend: dict[str, str], w: int = 5, toe: int = 0) -> Cv:
    """앞뒤로 본 다리 하나. bottom은 신발 마지막 줄, toe는 신발 코의 좌우 치우침"""
    cv = Cv(FW, FH)
    lit, dark = (legend[k] for k in cloth)
    b_lit, b_mid, b_dark = (legend[k] for k in boot)
    ankle = bottom - 3
    cv.rect(x, top, w, ankle - top + 1, lit).rect(x + w - 2, top, 2, ankle - top + 1, dark)
    cv.rect(x, ankle, w, 4, b_mid).rect(x + w - 1, ankle, 1, 4, b_dark)
    cv.rect(x, ankle, w - 1, 1, b_lit).rect(x + 1, ankle + 1, 1, 2, b_lit)
    cv.rect(x, bottom, w, 1, b_dark)
    if toe:
        cv.rect(x + (w if toe > 0 else -1), bottom - 1, 1, 2, b_dark if toe > 0 else b_mid)
    return cv.outline()


def warrior_down(f: int) -> Cv:
    d = 0 if f == STAND else 1
    lb, rb = {STAND: (43, 43), STEP_A: (41, 43), STEP_B: (43, 41)}[f]
    la, ra = {STAND: (0, 0), STEP_A: (1, -1), STEP_B: (-1, 1)}[f]
    sword = part(W_HILT, 10, 14 + d, WAR)
    torso = scales(["..#########..", ".###########.", "#############", "#############", "#############", "#############", "#############", ".###########.", ".###########."], 18, 22 + d, 4, 10).outline()
    skirt = scales([".#############.", "###############", "###############", "###############", "######...######"], 17, 33 + d, 5, 11).outline()
    belt = part(["xyyyyzzzyyxxw", "wxxxxyyyxxwww"], 18, 31 + d, WAR)
    return stack(
        sword,
        leg(18, 36, lb, *W_LEGS.values(), WAR, toe=-1),
        leg(25, 36, rb, *W_LEGS.values(), WAR, toe=1),
        part(W_ARM, 14, 27 + d + la, WAR),
        part(mirror(W_ARM), 31, 27 + d + ra, WAR),
        skirt,
        torso,
        belt,
        part(W_PAD_L, 14, 22 + d, WAR),
        part(W_PAD_R, 28, 22 + d, WAR),
        part(W_TUFT_F, 21, 4 + d, WAR),
        part(W_HEAD_F, 17, 8 + d, WAR),
    )

W_HILT = [
    "xy.....",
    "wxT....",
    "..cTt..",
    "...cTty",
    "....cyx",
    "....yxw",
    "...yx..",
]
W_BLADE = [
    ".............gfds",
    "............gffds",
    "...........gffds.",
    "..........gffds..",
    ".........gffds...",
    "........gffds....",
    ".......gffds.....",
    "......gffds......",
    ".....gffds.......",
    "....gffds........",
    "...gffds.........",
    "..gffds..........",
    ".gffds...........",
    ".ffds............",
    ".fd..............",
]


def warrior_up(f: int) -> Cv:
    d = 0 if f == STAND else 1
    lb, rb = {STAND: (43, 43), STEP_A: (41, 43), STEP_B: (43, 41)}[f]
    la, ra = {STAND: (0, 0), STEP_A: (1, -1), STEP_B: (-1, 1)}[f]
    torso = scales(["..#########..", ".###########.", "#############", "#############", "#############", "#############", "#############", ".###########.", ".###########."], 18, 22 + d, 4, 10).outline()
    skirt = scales([".#############.", "###############", "###############", "###############", "#######.#######"], 17, 33 + d, 5, 11).outline()
    return stack(
        leg(18, 36, lb, *W_LEGS.values(), WAR),
        leg(25, 36, rb, *W_LEGS.values(), WAR),
        part(W_ARM, 14, 27 + d + la, WAR),
        part(mirror(W_ARM), 31, 27 + d + ra, WAR),
        skirt,
        torso,
        part(["xyyyyyyyyyxxw", "wxxxxxxxxxwww"], 18, 31 + d, WAR),
        part(W_PAD_L, 14, 22 + d, WAR),
        part(W_PAD_R, 28, 22 + d, WAR),
        part(W_BLADE, 17, 20 + d, WAR),
        part(mirror(W_HILT), 32, 14 + d, WAR),
        part(W_TUFT_F, 21, 4 + d, WAR),
        part(W_HEAD_B, 17, 8 + d, WAR),
    )

SIDE_LEG = {
    # A 바지 밝음, B 바지 어두움 / 1 2 3 목 부분 / 4 5 6 신발
    "stand": (0, ["AAAB...", "AAAB...", "1123...", "2123...", "24455..", "444555.", "666666."]),
    "front": (0, ["AAAB......", ".AAAB.....", "..1123....", "...1123...", "...244555.", "....444555", "....66666."]),
    "back": (-5, ["....AAAB", "...AAAB.", "..1123..", ".1123...", "4423....", "4445....", ".6455..."]),
}


def side_leg(kind: str, x: int, top: int, tones: str, legend: dict[str, str], far: bool = False) -> Cv:
    """오른쪽을 보는 다리. tones는 바지 2, 목 3, 신발 3단계 글자. 먼 다리는 한 단계 어둡다"""
    a, b, l, m, k, s1, s2, s3 = tones
    if far:
        a, l, m, s1, s2 = b, m, k, s2, s3
    ox, rows = SIDE_LEG[kind]
    table = str.maketrans({"A": a, "B": b, "1": l, "2": m, "3": k, "4": s1, "5": s2, "6": s3})
    return part([r.translate(table) for r in rows], x + ox, top, legend)


def side_legs(f: int, x: int, top: int, tones: str, legend: dict[str, str]) -> list[Cv]:
    """[먼 다리, 가까운 다리]. 오른쪽을 보므로 먼 쪽이 왼발이다"""
    if f == STAND:
        return [side_leg("stand", x + 4, top, tones, legend, True), side_leg("stand", x, top, tones, legend)]
    far, near = ("front", "back") if f == STEP_A else ("back", "front")
    return [side_leg(far, x + 2, top, tones, legend, True), side_leg(near, x + 2, top, tones, legend)]

W_ARM_S = {
    STAND: ["nnnm.", "nnnm.", "nnnm.", "dfds.", "dfds.", "ssaa.", "3443.", "2332."],
    STEP_A: ["nnnm...", ".nnnm..", "..nnnm.", "...dfds", "...dfds", "...ssa3", "....344", "....233"],
    STEP_B: ["...nnnm", "..nnnm.", ".nnnm..", "dfds...", "dfds...", "ssaa...", "344....", "233...."],
}
W_SWORD_SIDE = [
    ".....xy.",
    ".....Tw.",
    ".....cT.",
    ".....cT.",
    "...yyyyx",
    "...gfds.",
    "...gfds.",
    "...gfds.",
    "..gfds..",
    "..gfds..",
    "..gfds..",
    ".gfds...",
    ".gfds...",
    ".gfds...",
    "gfds....",
    "gfds....",
    "ffs.....",
    "fd......",
]


def warrior_right(f: int) -> Cv:
    d = 0 if f == STAND else 1
    torso = scales([".########..", "##########.", "###########", "###########", "###########", "###########", "###########", "###########", ".##########"], 18, 22 + d, 3, 8).outline()
    skirt = scales([".###########.", "#############", "#############", "#############", "######.######"], 17, 33 + d, 4, 10).outline()
    ax = {STAND: 21, STEP_A: 22, STEP_B: 17}[f]
    return stack(
        *side_legs(f, 20, 37, "TtreqreQ", WAR),
        skirt,
        torso,
        part(["xyyyyyyyyzx", "wxxxxxxxxyw"], 18, 31 + d, WAR),
        part(W_SWORD_SIDE, 10, 15 + d, WAR),
        part(W_ARM_S[f], ax, 27 + d, WAR),
        part(W_PAD_L, 19, 22 + d, WAR),
        part(W_TUFT_F, 20, 4 + d, WAR),
        part(W_HEAD_S, 17, 8 + d, WAR),
    )

# ---------------------------------------------------------------- 도적

R_HEAD_F = [
    ".....nnnnn.....",
    "...nnmmnnnnb...",
    "..nnmmnnnnnnb..",
    ".nnmmnnnnnnnbb.",
    ".nmmnnnnnnnnbb.",
    "nnnnnnnnnnnnbbb",
    "bbbbbbbbbbbbbbb",
    "nmmmnnnnnnnnnbb",
    "nnnnnnnnnnnnbbb",
    ".b22222222221b.",
    ".q3QQQ333QQQ2Q.",
    ".q34KW343WK32Q.",
    ".q344K443K332Q.",
    ".244443443332Q.",
    "..2444322332...",
    "...24433332....",
]
R_KNOT_F = [
    "...nmn",
    ".nmnnb",
    "nnbb..",
    "nnnn..",
    ".bnmn.",
    "..bnnb",
    "...bb.",
]
R_HEAD_B = [
    ".....nnnnn.....",
    "...nnmmnnnnb...",
    "..nnmmnnnnnnb..",
    ".nnmmnnnnnnnbb.",
    ".nmmnnnnnnnnbb.",
    "nnnnnnnnnnnnbbb",
    "bbbbbbbbbbbbbbb",
    "nmmmnnnnnnnnnbb",
    "nnnnnnnnnnnnbbb",
    ".bbnnnnnnnnbbb.",
    ".qqbbnnnnbbqqQ.",
    ".qqqqbbbbqqqQQ.",
    "..qqqqqqqqqQQ..",
    "..QqqqqqqqQQQ..",
    "...QqqqqqQQ....",
]
R_KNOT_B = [
    "..nmn..",
    "..mnb..",
    ".nmbmn.",
    ".nm.nnb",
    "nmn.nnb",
    "nnb..nb",
    "nb...b.",
]
R_HEAD_S = [
    "....nnnnnn.....",
    "..nnmmnnnnnb...",
    ".nnmmnnnnnnnb..",
    ".nmmnnnnnnnnbb.",
    "nnmnnnnnnnnnnb.",
    "nnnnnnnnnnnnnbb",
    "bbbbbbbbbbbbbbb",
    "nnmmmnnnnnnnnnb",
    "bnnnnnnnnnnnnbb",
    ".bqqqq2222222..",
    ".QqqqQ333QQQ32.",
    ".QqqQ2344KW444.",
    "..QqQ23344K4444",
    "...QQ2344444443",
    "......24444311.",
    ".......233333..",
]
R_KNOT_S = [
    "..nmnn",
    ".nmnnb",
    "..bbnn",
    ".nmnnb",
    "nmnb..",
    "nnb...",
    ".b....",
]
R_SCARF_F = [
    ".nmmmmnnnnb.",
    "nmmnnnnmnnbb",
    "bnnmmmnnnnbb",
    ".bbnnnnnbbb.",
]
R_TORSO_F = [
    "..qqqqqqqqq..",
    ".qeqqqqqqqQQ.",
    ".qeqqqqqqQQQ.",
    ".qeeqqqqQqQQ.",
    ".qqeqqqQqqQQ.",
    "..qqqqQqqQQ..",
    "..665655555..",
    "..qqqqQqqqQ..",
    ".qeqqqQqqqQQ.",
    ".qeqqqQqqqQQ.",
    "qqqqqQQqqqqQQ",
]
R_ARM = [
    "eqq.",
    "eqqQ",
    "qqqQ",
    "qqQQ",
    "7665",
    "6655",
    "3443",
    "2332",
]
R_DAGGER = ["wxw", "gfs", "gfs", "gfs", "fds", ".d."]


def rogue_leg(x: int, top: int, bottom: int, lean: int) -> Cv:
    """무릎을 굽혀 벌린 다리. 정강이에 회색 각반, 검은 신"""
    cv = Cv(FW, FH)
    top -= 2
    q, dk = PAL["hair"][1], PAL["hair"][0]
    g = PAL["ivory"]
    shin = bottom - 6
    cv.rect(x, top, 5, shin - top, q).rect(x + 3, top, 2, shin - top, dk)
    for i, y in enumerate(range(shin, bottom - 1)):
        cv.rect(x + lean, y, 4, 1, g[1] if i % 2 == 0 else g[0]).px(x + lean + 3, y, g[0])
        if i % 2 == 0:
            cv.px(x + lean, y, g[2])
    cv.rect(x + lean + min(0, lean), bottom - 1, 5, 1, PAL["hair"][2]).rect(x + lean + min(0, lean), bottom, 5, 1, dk)
    return cv.outline()


def rogue_dagger(x: int, y: int, flip: bool = False) -> Cv:
    leg_ = {**ROG, **BRASS}
    return part(mirror(R_DAGGER) if flip else R_DAGGER, x, y, leg_)


def rogue_down(f: int) -> Cv:
    d = 0 if f == STAND else 1
    lb, rb = {STAND: (43, 43), STEP_A: (41, 43), STEP_B: (43, 41)}[f]
    la, ra = {STAND: (0, 0), STEP_A: (1, -1), STEP_B: (-1, 1)}[f]
    tail = {STAND: ["mn..", "nmn.", ".nnb", ".nnb", "..bb"], STEP_A: ["mnn.", "nmnn", ".bnb", "..bb", "...."], STEP_B: ["mn..", "nmn.", ".nnb", "..nb", "..bb"]}[f]
    return stack(
        part(tail, 32, 23 + d, ROG),
        rogue_leg(18, 35, lb, -1),
        rogue_leg(25, 35, rb, 1),
        rogue_dagger(14, 33 + d + la),
        rogue_dagger(32, 33 + d + ra, True),
        part(R_TORSO_F, 18, 24 + d, ROG),
        part(R_ARM, 15, 26 + d + la, ROG),
        part(mirror(R_ARM), 30, 26 + d + ra, ROG),
        part(R_KNOT_F, 31, 12 + d, ROG),
        part(R_HEAD_F, 17, 8 + d, ROG),
        part(R_SCARF_F, 18, 23 + d, ROG),
    )


def rogue_up(f: int) -> Cv:
    d = 0 if f == STAND else 1
    lb, rb = {STAND: (43, 43), STEP_A: (41, 43), STEP_B: (43, 41)}[f]
    la, ra = {STAND: (0, 0), STEP_A: (1, -1), STEP_B: (-1, 1)}[f]
    tail = {
        STAND: ["nmnn..", "bnmnn.", ".nmnn.", ".nmnb.", ".bnmnb", "..nmnb", "..bnbb", "...bb."],
        STEP_A: ["nmnn..", "bnmnn.", "..nmnn", "..nmnb", "..bnmb", "...nmb", "...bnb", "....b."],
        STEP_B: ["nmnn..", "bnmnn.", ".nmnb.", ".nmnb.", "nmnb..", "nmnb..", "bnb...", ".b...."],
    }[f]
    back = [r.replace("Qq", "qq") if i != 6 else r for i, r in enumerate(R_TORSO_F)]
    return stack(
        rogue_leg(18, 35, lb, -1),
        rogue_leg(25, 35, rb, 1),
        rogue_dagger(14, 33 + d + la),
        rogue_dagger(32, 33 + d + ra, True),
        part(R_ARM, 15, 26 + d + la, ROG),
        part(mirror(R_ARM), 30, 26 + d + ra, ROG),
        part(back, 18, 24 + d, ROG),
        part(R_HEAD_B, 17, 8 + d, ROG),
        part(R_SCARF_F, 18, 23 + d, ROG),
        part(tail, 24, 26 + d, ROG),
        part(R_KNOT_B, 21, 14 + d, ROG),
    )

R_ARM_S = {
    STAND: ["eqqQ.", "eqqQ.", "qqqQ.", ".qqQQ", ".7665", ".6655", "..344", "..233"],
    STEP_A: ["eqqQ...", ".eqqQ..", "..qqqQ.", "...7665", "...6655", "....344", "....233"],
    STEP_B: ["..eqqQ", ".eqqQ.", ".qqqQ.", "7665..", "6655..", "344...", "233..."],
}
R_TAIL_S = {
    STAND: ["....mnnn", "..mmnnnb", "mmnnnbb.", "nnnbb...", "bb......"],
    STEP_A: ["mm...nnn", "nnmmmnnb", ".bnnnnbb", "...bbb..", "........"],
    STEP_B: ["......nn", ".mmmnnnb", "mnnnnnbb", "nnb.bb..", "bb......"],
}


def rogue_right(f: int) -> Cv:
    d = 0 if f == STAND else 1
    torso = [
        "..qqqqqqq..",
        ".qeqqqqqqQ.",
        ".qeqqqqqqQQ",
        ".qeeqqqqqQQ",
        ".qqeqqqqqQQ",
        "..qqqqqqqQQ",
        "..QQQQQQQQ.",
        "..qqqqqqqQ.",
        ".qeqqqqqqQQ",
        "qqeqqqqqqQQ",
        "qqeqqqqqqQQ",
        "qqqqqqqqqQQ",
    ]
    ax, hx = {STAND: (21, 24), STEP_A: (22, 27), STEP_B: (17, 17)}[f]
    hy = 34 if f == STAND else 33
    return stack(
        part(R_TAIL_S[f], 10, 23 + d, ROG),
        *side_legs(f, 20, 37, "qQ765eqQ", ROG),
        part(torso, 18, 24 + d, ROG),
        rogue_dagger(hx, hy + d, f != STEP_B),
        part(R_ARM_S[f], ax, 26 + d, ROG),
        part(R_KNOT_S, 13, 12 + d, ROG),
        part(R_HEAD_S, 18, 8 + d, ROG),
        part(R_SCARF_F, 19, 23 + d, ROG),
    )

# ---------------------------------------------------------------- 주술사

M_HEAD_F = [
    "....qqqqqqq....",
    "..qqeeqQqqqqQ..",
    ".qqeeqqQqqqqqQ.",
    ".qeeqqqQqqqqqQ.",
    "qqeqqqq3QqqqqqQ",
    "qqeqqq343QqqqqQ",
    "qqqqq34443QqqqQ",
    "qqqq3444433QqqQ",
    "qqq2QQ444QQ2qqQ",
    "qqq3444444332qQ",
    "qq3KKK444KKK3qQ",
    "qq34KW444WK33qQ",
    "qq44KK444KK32qQ",
    "qq344443443322Q",
    ".q234443j33322.",
    "..q234444332Q..",
]
M_HEAD_B = [
    "....qqqqqqq....",
    "..qqeeqqqqqqQ..",
    ".qqeeeqqqqqqqQ.",
    ".qeeeqqqqqqqqQ.",
    "qqeeqqqqqqqqqqQ",
    "qeeqqqqqqqqqqqQ",
    "qeqqqqqqqqqqqqQ",
    "qeqqqqqqqqqqqQQ",
    "qqqqqqqqqqqqqQQ",
    "qqqqqqqqqqqqqQQ",
    "qqqqqqqqqqqqQQQ",
    "qQqqqqqqqqqqQQ.",
    ".QqqqqqqqqqqQQ.",
    ".QQqqqqqqqqQQ..",
    "..QQqqqqqQQQ...",
    "....QQQQQQ.....",
]
M_HEAD_S = [
    "....qqqqqqq....",
    "..qqeeeqqqqqQ..",
    ".qqeeeqqqqqqqQ.",
    ".qeeeqqqqqqqqQ.",
    "qqeeqqqqqqqqqqQ",
    "qeeqqqqqqqqqq33",
    "qeqqqqqqqqqq344",
    "qqqqqqqqqqq3444",
    "qqqqqqqqqq3QQ4.",
    "qqqqq232q344444",
    "qqqqq343q3KKK4.",
    "QqqqqQ3q344KW4.",
    ".QqqqqqQ344KK44",
    ".QQqqqQ23444444",
    "..QQqQ.2344433.",
    "........2334j..",
]
M_ROBE_F = [
    "...pp4344vv...",
    "..pPp743pvvv..",
    ".pPPpp7pvvvvv.",
    ".pPPpppvpvvvv.",
    ".pPpppvppvvvo.",
    ".pppppvppvvvo.",
    "..xyyyzyyyxw..",
    "..wxxxyxxxww..",
    ".pPpppyppvvvo.",
    ".pPppvypvpvvo.",
    ".pPPpvypvppvvo",
]

M_BODY_F = {
    STAND: [
        ".....pP4344pv.....",
        "...pPPPp43pvpvv...",
        "...pPPPpp3vvppvv..",
        "...pPPppppvppvvv..",
        "...pPppppvpppvvv..",
        "....pppppvpppvv...",
        "....xyyyyzyyyxw...",
        "....wxxxxyxxxww...",
        "...pPPppvyppvpvv..",
        "...pPPppvyppvpvv..",
        "...pPPppvyppvppvo.",
        "..pPPpppvppppvpvo.",
        "..pPPppvpppppvpvo.",
        "..pPPppvpppppvpvvo",
        ".pPPpppvppppppvpvo",
        ".pPPpppvppppppvpvo",
        ".vpppppvpppppvvvvo",
        "..vvvvvovvvvvooo..",
    ],
}
M_BODY_F[STEP_A] = M_BODY_F[STAND][:10] + [
    "...pPPppvyppvpvv..",
    "...pPPppvppppvpvo.",
    "..pPPpppvppppvppvo",
    "..pPPppvppppppvpvo",
    "..pPPppvppppppvppv",
    "..vpPppvppppppvpvo",
    "...vvvvopppppvvvo.",
    ".......vvvvvooo...",
]
M_BODY_F[STEP_B] = M_BODY_F[STAND][:10] + [
    "...pPPppvyppvpvv..",
    "..pPPpppvppppvpv..",
    ".pPPppppvppppvpvo.",
    ".pPPppppvpppvppvo.",
    "pPPpppppvpppvppvo.",
    ".pPPppppvpppvpvvo.",
    ".vpppppvovvvvvoo..",
    "...vvvvvoo........",
]
M_SLEEVE_L = [
    "...pPp",
    "..pPPp",
    "..pPpp",
    ".pPPpv",
    ".pPppv",
    "pPPppv",
    "pPpppv",
    "pppvvo",
    ".voo..",
]
M_SLEEVE_R = [
    "ppv...",
    "pppv..",
    "vppv..",
    "vpppv.",
    "vpppv.",
    "vppppv",
    "vpppvo",
    "ovvvvo",
    "..ooo.",
]


def staff(x: int, y: int, length: int) -> Cv:
    """붉은 구슬이 박힌 나무 지팡이. 갈라진 가지가 구슬을 감싼다"""
    head = [
        "..GGF..",
        ".GIHGF.",
        "cGHHGFt",
        "cGGGFFt",
        "cTFFFTt",
        ".cTTTt.",
        "..cTt..",
    ]
    shaft = ("..cT...", "..cT...", "..Tt...")
    return part(head + [shaft[i % 3] for i in range(length - 7)], x, y, MAG)


def shoe(x: int, y: int, c: tuple[str, str], w: int = 5) -> Cv:
    """자락 밑으로 나온 신발 코"""
    return Cv(FW, FH).rect(x, y, w, 2, c[0]).rect(x, y + 1, w, 1, c[1]).outline()

M_SHOE = (PAL["red"][1], PAL["red"][0])


def mage_down(f: int) -> Cv:
    d = 0 if f == STAND else 1
    ly, ry = {STAND: (42, 42), STEP_A: (40, 42), STEP_B: (42, 40)}[f]
    la, ra = {STAND: (0, 0), STEP_A: (1, -1), STEP_B: (0, 1)}[f]
    ribbon = part(["..jUj.", "..jjji", "...jih", "..iji.", ".ji.ih", ".i..h."], 30, 18 + d, MAG)
    return stack(
        ribbon,
        shoe(18, ly, M_SHOE),
        shoe(25, ry, M_SHOE),
        part(M_BODY_F[f], 15, 23 + d, MAG),
        part(M_SLEEVE_R, 29, 25 + d + ra, MAG),
        part(M_SLEEVE_L, 14, 25 + d + la, MAG),
        staff(10, 9 + d + la, 34 - d - la),
        part(["344", "443", "332"], 11, 30 + d + la, MAG),
        part(M_HEAD_F, 17, 7 + d, MAG),
    )

M_TAIL_B = {
    STAND: ["jiih.", "Ujih.", "qeqQ.", "qeqQ.", "qeqQ.", "qeqqQ", "qeqqQ", "qeqqQ", "qqqqQ", ".qqQQ", ".jih.", ".Uji.", ".jjih", ".j.ih", ".i.h."],
    STEP_A: ["jiih..", "Ujih..", "qeqQ..", "qeqQ..", ".qeqQ.", ".qeqqQ", "..qeqQ", "..qeqQ", "..qqqQ", "...qQQ", "...jih", "...Uji", "...jji", "..j.ih", "..i.h."],
    STEP_B: ["..jiih", "..Ujih", "..qeqQ", "..qeqQ", ".qeqQ.", "qeqqQ.", "qeqQ..", "qeqQ..", "qqqQ..", "qQQ...", "jih...", "Uji...", "jjih..", "j.ih..", "i.h..."],
}


def no_collar(rows: Sequence[str]) -> list[str]:
    """앞섶을 지워 등판으로 바꾼다"""
    out = [r for r in rows]
    out[0] = out[0].replace("4344", "pppp")
    out[1] = out[1].replace("43p", "ppp")
    out[2] = out[2].replace("3", "p")
    return [r.replace("yp", "pp") if 8 <= i <= 10 else r for i, r in enumerate(out)]


def mage_up(f: int) -> Cv:
    d = 0 if f == STAND else 1
    ly, ry = {STAND: (42, 42), STEP_A: (40, 42), STEP_B: (42, 40)}[f]
    la, ra = {STAND: (0, 0), STEP_A: (1, -1), STEP_B: (-1, 1)}[f]
    return stack(
        staff(32, 9 + d + ra, 34 - d - ra),
        shoe(18, ly, M_SHOE),
        shoe(25, ry, M_SHOE),
        part(no_collar(M_BODY_F[f]), 15, 23 + d, MAG),
        part(M_SLEEVE_L, 14, 25 + d + la, MAG),
        part(M_SLEEVE_R, 29, 25 + d + ra, MAG),
        part(M_HEAD_B, 17, 7 + d, MAG),
        part(M_TAIL_B[f], 21 if f != STEP_B else 20, 21 + d, MAG),
    )

M_BODY_S = {
    STAND: [
        "....pppp43...",
        "...pPPppp3v..",
        "..pPPpppppvv.",
        "..pPPppppppv.",
        "..pPpppppppv.",
        "..pppppppppv.",
        "..xyyyyyyyzx.",
        "..wxxxxxxxyw.",
        "..pPPppvppyv.",
        "..pPPppvppyv.",
        ".pPPpppvppyvo",
        ".pPPppvpppyvo",
        ".pPPppvppppvo",
        "pPPpppvppppvo",
        "pPPppvpppppvo",
        "pPPppvpppppvo",
        "vppppvppppvvo",
        ".vvvvvvvvvoo.",
    ],
    STEP_A: [
        "....pppp43....",
        "...pPPppp3v...",
        "..pPPpppppvv..",
        "..pPPppppppv..",
        "..pPpppppppv..",
        "..pppppppppv..",
        "..xyyyyyyyzx..",
        "..wxxxxxxxyw..",
        "..pPPppvppyv..",
        "..pPPppvppyv..",
        ".pPPpppvppyyv.",
        ".pPPppvppppyvo",
        "pPPpppvppppyvo",
        "pPPppvpppppppv",
        "pPPppvpppppppv",
        "vpPppvppppppvo",
        ".vvvvovvvvvvo.",
    ],
    STEP_B: [
        "....pppp43....",
        "...pPPppp3v...",
        "..pPPpppppvv..",
        "..pPPppppppv..",
        "..pPpppppppv..",
        "..pppppppppv..",
        "..xyyyyyyyzx..",
        "..wxxxxxxxyw..",
        "..pPPppvppyv..",
        "..pPPpppvpyv..",
        ".pPPppppvpyvo.",
        ".pPPpppppvpyvo",
        "pPPppppppvpyvo",
        "pPPpppppppvppv",
        "vpPpppppppvppv",
        ".vvppppppvvpvo",
        "...vvvvvvoovo.",
    ],
}
M_SLEEVE_S = {
    STAND: ["pPpv...", "pPppv..", "pPpppv.", "ppPppv.", ".pPpppv", ".pPpppv", ".vppppv", "..vvvoo"],
    STEP_A: ["pPpv....", "pPppv...", "ppPppv..", ".pPpppv.", ".ppPpppv", "..pPpppv", "..vppppv", "...vvvoo"],
    STEP_B: ["pPpv...", "pPppv..", "pPpppv.", "ppPppv.", "pPpppv.", "pPppppv", "vppppvo", ".vvvoo."],
}
M_TAIL_S = {
    STAND: ["..ji", ".Uji", ".jqQ", ".eqQ", "qeqQ", "qeqQ", "qeqQ", "qeqQ", "qqqQ", "qqQQ", ".jih", ".Uji", "jjih", "j.ih"],
    STEP_A: ["...ji", "..Uji", "..jqQ", "..eqQ", ".qeqQ", "qeqQ.", "qeqQ.", "qeqQ.", "qqQ..", "qQQ..", "jih..", "Uji..", "jih..", "i.h.."],
    STEP_B: ["..ji", ".Uji", ".jqQ", ".eqQ", "qeqQ", "qeqQ", "qeqQ", "qeqQ", "qqqQ", ".qqQ", ".jih", ".Uji", ".jji", "j.ih"],
}


def mage_right(f: int) -> Cv:
    d = 0 if f == STAND else 1
    dx = 0 if f == STAND else -1
    # 발: 먼 쪽(왼발), 가까운 쪽(오른발)
    (fx, fy), (nx, ny) = {STAND: ((25, 42), (21, 42)), STEP_A: ((28, 42), (17, 41)), STEP_B: ((18, 41), (27, 42))}[f]
    sx = {STAND: 0, STEP_A: 1, STEP_B: 0}[f]
    return stack(
        shoe(fx, fy, (PAL["red"][0], PAL["red"][0])),
        shoe(nx, ny, M_SHOE),
        part(M_BODY_S[f], 18 + dx, 23 + d, MAG),
        part(M_SLEEVE_S[f], 23, 25 + d, MAG),
        staff(32 + sx, 9 + d, 34 - d),
        part(["34444", "44443", "33332"], 31 + sx, 30 + d, MAG),
        part(M_TAIL_S[f], 14 + (0 if f != STEP_A else -1), 19 + d, MAG),
        part(M_HEAD_S, 17, 7 + d, MAG),
    )

# ---------------------------------------------------------------- 도사

T_HEAD_F = [
    "....qeqqqqQ....",
    "...qeeqqqqqQ...",
    "...qeqqqqqqQ...",
    "...qeqqqqqqQ...",
    "..QQQQQQQQQQQ..",
    ".qeeqqqqqqqqQQ.",
    ".qeqqqqqqqqqQQ.",
    ".qqqqqqqqqqqQQ.",
    ".QQQQQQQQQQQQQ.",
    ".q23333333332Q.",
    ".q3eee444eee2Q.",
    ".q44444444433Q.",
    ".23KKK444KKK32.",
    ".234K44444K332.",
    ".q344244423332.",
    "..34441114332..",
    "...34444332....",
]
T_HEAD_B = [
    "....qeqqqqQ....",
    "...qeeqqqqqQ...",
    "...qeqqqqqqQ...",
    "...qeqqqqqqQ...",
    "..QQQQQQQQQQQ..",
    ".qeeqqqqqqqqQQ.",
    ".qeqqqqqqqqqQQ.",
    ".qqqqqqqqqqqQQ.",
    ".QQQQQQQQQQQQQ.",
    ".eeqqqqqqqqqQQ.",
    ".eqqqqqqqqqqQQ.",
    "2eqqqqqqqqqqQQ2",
    "2qqqqqqqqqqqQQ1",
    ".QQqqqqqqqqQQ..",
    "...2333333221..",
    "...1233332211..",
]
T_HEAD_S = [
    "....qeqqqqQ....",
    "...qeeqqqqqQ...",
    "...qeqqqqqqQ...",
    "...qeqqqqqqQ...",
    "..QQQQQQQQQQQ..",
    ".qeeqqqqqqqqQQ.",
    ".qeqqqqqqqqqQQ.",
    ".qqqqqqqqqqqQQ.",
    ".QQQQQQQQQQQQQ.",
    ".eqqqqqq233333.",
    ".eqqq232q3eee4.",
    ".qqqq343q344444",
    ".QqqqQ3344KKK4.",
    "..QqqQ23444K444",
    "...QQ.234444443",
    "......23444114.",
    ".......2334443.",
]
T_BODY_F: dict[int, list[str]] = {}
T_BODY_F[STAND] = [
    ".....QQ4343QQ.....",
    "...788QQ43QQ776...",
    "...8888QQQQ7776...",
    "...88877QQ77766...",
    "...8877QQ777766...",
    "...887QQ7777766...",
    "....jjjjjjjjhh....",
    "....hhhhjjhhhg....",
    "...8887jj677766...",
    "...88877jh77766...",
    "...88877jh777666..",
    "..888877jh7767766.",
    "..8887777h7767766.",
    "..888776777776766.",
    ".88887767777767766",
    ".88887767777767766",
    ".78877767777766766",
    "..76666666666655..",
]
T_BODY_F[STEP_A] = T_BODY_F[STAND][:10] + [
    "...88877jh77766...",
    "...888776jh77666..",
    "..8888776jh7767766",
    "..8887767777776776",
    "..8887767777776776",
    "..7887767777776766",
    "...666657777766665",
    ".......5666666655.",
]
T_BODY_F[STEP_B] = T_BODY_F[STAND][:10] + [
    "...88877jh77766...",
    "..88887jh7776766..",
    ".88887jh77776766..",
    ".888877677776776..",
    "8888777677776776..",
    "7888777677776766..",
    ".78777776566665...",
    "..666666655.......",
]
T_SLEEVE_L = [
    "...887",
    "..8887",
    "..8877",
    ".88877",
    ".88776",
    "888776",
    "887776",
    "QQQQQQ",
    ".566..",
]
T_SLEEVE_R = [
    "776...",
    "7776..",
    "6776..",
    "67776.",
    "67776.",
    "677776",
    "677766",
    "QQQQQQ",
    "..655.",
]
T_WHISK = [
    "....cT....",
    "...jjcT...",
    "..jhhg.T..",
    ".88776.cT.",
    "8876876.cT",
    "8867867..T",
    "8867867...",
    "8867867...",
    "8867867...",
    "8876876...",
    "8876876...",
    "8867867...",
    "88.78.6...",
    ".8.78.6...",
    ".8.7..6...",
]


def whisk(x: int, y: int, sway: int = 0, flip: bool = False) -> Cv:
    """불진. sway만큼 술의 아래쪽이 밀린다"""
    rows = []
    for i, r in enumerate(T_WHISK):
        r = f".{r}."
        k = sway if i >= 8 else 0
        rows.append(r if k == 0 else "." + r[:-1] if k > 0 else r[1:] + ".")
    return part(mirror(rows) if flip else rows, x - 1, y, TAO)

T_SHOE = (PAL["hair"][1], PAL["hair"][0])


def tao_down(f: int) -> Cv:
    d = 0 if f == STAND else 1
    ly, ry = {STAND: (42, 42), STEP_A: (40, 42), STEP_B: (42, 40)}[f]
    la, ra = {STAND: (0, 0), STEP_A: (1, -1), STEP_B: (-1, 1)}[f]
    return stack(
        shoe(18, ly, T_SHOE),
        shoe(25, ry, T_SHOE),
        part(T_BODY_F[f], 15, 23 + d, TAO),
        part(T_SLEEVE_R, 29, 25 + d + ra, TAO),
        part(T_SLEEVE_L, 14, 25 + d + la, TAO),
        whisk(7, 21 + d + la, {STAND: 0, STEP_A: 1, STEP_B: -1}[f]),
        part(["344", "443", "332"], 13, 26 + d + la, TAO),
        part(T_HEAD_F, 17, 6 + d, TAO),
    )


def tao_back(rows: Sequence[str]) -> list[str]:
    """검은 깃과 띠 끝을 지워 등판으로 바꾼다"""
    out = []
    for i, r in enumerate(rows):
        if i == 0:
            r = ".....QQQQQQQQ....."
        elif i < 6:
            r = r.replace("43", "77").replace("Q", "7")
        elif i >= 8:
            r = r.replace("j", "7").replace("h", "6")
        out.append(r)
    return out


def tao_up(f: int) -> Cv:
    d = 0 if f == STAND else 1
    ly, ry = {STAND: (42, 42), STEP_A: (40, 42), STEP_B: (42, 40)}[f]
    la, ra = {STAND: (0, 0), STEP_A: (1, -1), STEP_B: (-1, 1)}[f]
    return stack(
        shoe(18, ly, T_SHOE),
        shoe(25, ry, T_SHOE),
        whisk(32, 21 + d + ra, {STAND: 0, STEP_A: 1, STEP_B: -1}[f], flip=True),
        part(tao_back(T_BODY_F[f]), 15, 23 + d, TAO),
        part(T_SLEEVE_L, 14, 25 + d + la, TAO),
        part(T_SLEEVE_R, 29, 25 + d + ra, TAO),
        part(T_HEAD_B, 17, 6 + d, TAO),
    )

ROBE_TO_TAO = str.maketrans({"P": "8", "p": "7", "v": "6", "o": "5", "x": "j", "y": "j", "z": "j", "w": "h"})


def tao_side_body(f: int) -> list[str]:
    rows = [r.translate(ROBE_TO_TAO) for r in M_BODY_S[f]]
    rows[0] = rows[0].replace("43", "QQ")
    rows[1] = rows[1].replace("36", "QQ")
    rows[7] = rows[7].replace("j", "h")
    return rows


def tao_right(f: int) -> Cv:
    d = 0 if f == STAND else 1
    dx = 0 if f == STAND else -1
    (fx, fy), (nx, ny) = {STAND: ((25, 42), (21, 42)), STEP_A: ((28, 42), (17, 41)), STEP_B: ((18, 41), (27, 42))}[f]
    sx = {STAND: 0, STEP_A: 1, STEP_B: 0}[f]
    sleeve = [r.translate(ROBE_TO_TAO) for r in M_SLEEVE_S[f]]
    sleeve[-1] = "".join("Q" if c != "." else c for c in sleeve[-1])
    return stack(
        shoe(fx, fy, (PAL["hair"][0], PAL["hair"][0])),
        shoe(nx, ny, T_SHOE),
        part(tao_side_body(f), 18 + dx, 23 + d, TAO),
        part(sleeve, 23, 25 + d, TAO),
        whisk(30 + sx, 21 + d, {STAND: 0, STEP_A: 1, STEP_B: -1}[f], flip=True),
        part(["3444", "4443", "3332"], 29 + sx, 26 + d, TAO),
        part(T_HEAD_S, 17, 6 + d, TAO),
    )

ROWS: list[tuple[str, Callable[[int], Cv]]] = [
    ("warrior_down", warrior_down), ("warrior_up", warrior_up), ("warrior_right", warrior_right),
    ("rogue_down", rogue_down), ("rogue_up", rogue_up), ("rogue_right", rogue_right),
    ("mage_down", mage_down), ("mage_up", mage_up), ("mage_right", mage_right),
    ("taoist_down", tao_down), ("taoist_up", tao_up), ("taoist_right", tao_right),
]


def main() -> None:
    im = sheet([[draw(f) for f in (STAND, STEP_A, STEP_B)] for _, draw in ROWS], FW, FH)
    assert im.size == (FW * 3, FH * 12)
    assert not off_palette(im)
    save(im, "heroes_field.png")


if __name__ == "__main__":
    main()
