"""sheets의 그림 좌표를 게임이 읽는 표 하나(src/atlas.json)로 묶는다.

실행: python3 tools/art/pack.py
- 그림을 새로 그렸으면 다시 돌린다
- 몹의 키와 발 높이, 몸이 차지하는 네모, 제목 글씨의 크기는 그림에서 재어 적는다
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "public" / "assets"
SHEETS = Path(__file__).resolve().parent / "sheets"
OUT = ROOT / "src" / "atlas.json"

# 이야기 밖의 사냥터
DENS = ("beehill", "frogpond", "anthill", "cabbage", "ricefield", "molehill", "snakepit", "centden", "mushroom", "oldwell", "granary",
        "wolfden", "deerwood", "spiderwood", "chestnut", "flowerbed", "cliffnest", "ginsengvale",
        "owlwood", "badgerden", "bamboo", "pinepass", "cicadavale", "burntpass",
        "graveyard", "oldhouse", "silkhouse", "belltower", "lanternyard", "shrine",
        "mosquito", "crocriver", "mudflat", "carpfalls", "reedbed", "watermill",
        "blankfield", "scrapyard", "dinovale", "snowfield", "dunes", "cloudsea", "testroom",
        "foldroom", "tigeryard",
        "kitehill", "longporch", "yutfield", "yarnyard",
        "trickfair", "roostyard", "ballalley", "fortuneyard",
        "dashlane", "bellhill", "ricepass", "moonmill")
REGIONS = ("", "_goblin", "_haunt", "_lake", "_void", "_town", "_spots", "_cave", "_tales", *(f"_{den}" for den in DENS))
# 먼저 그린 그림이라 이름에 boss_가 붙지 않고, 좌표도 여기에 적는다
GUMIHO = {"sheet": "gumiho", "fw": 96, "fh": 96, "ox": 52, "oy": 91, "tall": 82, "rows": [{"idle": 0, "breathe": 1, "ready": 2, "cast": 2, "strike": 3, "hurt": 4}] * 2}


def read(name: str) -> dict:
    p = SHEETS / f"{name}.json"
    return json.loads(p.read_text()) if p.exists() else {}


# 다시 그려 뒤의 묶음에 넣은 것
REDRAWN = {"levelup", "heal"}


def merge(kind: str, tails: tuple[str, ...]) -> dict:
    """이름이 겹치면 멈춘다. 게임은 이름만으로 그림을 찾는다"""
    out: dict[str, dict] = {}
    for tail in tails:
        for name, r in read(kind + tail).items():
            if name in out and name not in REDRAWN:
                raise SystemExit(f"이름이 겹칩니다: {name}")
            out[name] = {"sheet": kind + tail, **r}
    return out


def box(sheet: str, fw: int, fh: int, row: int = 0) -> list[int]:
    """서 있는 프레임에서 몸이 차지하는 네모. 왼쪽, 위, 너비, 높이"""
    a = np.asarray(Image.open(ART / f"{sheet}.png").convert("RGBA"))[row * fh:(row + 1) * fh, :fw, 3]
    (y0, *_, y1), (x0, *_, x1) = (np.nonzero(a.any(axis=k))[0].tolist() for k in (1, 0))
    return [x0, y0, x1 - x0 + 1, y1 - y0 + 1]


def body(sheet: str, fw: int, fh: int, row: int) -> dict:
    """전투에 세우는 데 쓰는 규격. oy는 바닥선, tall은 바닥선에서 잰 키. 떠 있는 몹은 칸 아래에서 3px 위를 바닥선으로 본다"""
    b = box(sheet, fw, fh, row)
    foot = b[1] + b[3]
    oy = foot if foot >= fh - 4 else fh - 3
    return {"sheet": sheet, "fw": fw, "fh": fh, "row": row, "oy": oy, "tall": oy - b[1], "box": b}


def mobs() -> dict:
    out = {}
    for p in sorted(ART.glob("mob_*.png")):
        name = p.stem.removeprefix("mob_")
        w, h = Image.open(p).size
        fh = 72 if name == "shade" else h
        out[name] = body(p.stem, w // 5, fh, 0)
        # 싸우면서 자라는 몹은 줄마다 키가 다르다
        if h > fh:
            out[name]["grown"] = [{k: b[k] for k in ("tall", "box")} for b in (body(p.stem, w // 5, fh, i) for i in range(1, h // fh))]
    # 한 사냥터의 몹을 한 장에 담은 것. 줄마다 누구인지는 이름표에 적혀 있다. "이름+수"는 바로 앞의 몹이 그만큼 자란 모습이다
    for p in sorted(SHEETS.glob("mobs_*.json")):
        s = json.loads(p.read_text())
        for i, row in enumerate(s["rows"]):
            name, _, step = row.partition("+")
            b = body(p.stem, s["fw"], s["fh"], i)
            if step:
                out[name].setdefault("grown", []).append({k: b[k] for k in ("tall", "box")})
            else:
                out[name] = b
    return out


def talls(b: dict) -> dict:
    """모습마다 키가 다르면 줄마다 적는다. 첫 줄과의 차이만 그림에서 잰다"""
    tops = [box(b["sheet"], b["fw"], b["fh"], r)[1] for r in range(len(b["rows"]))]
    return {"talls": [b["tall"] + tops[0] - top for top in tops]} if len(set(tops)) > 1 else {}


def bosses() -> dict:
    out = {**{p.stem.removeprefix("boss_"): {"sheet": p.stem, **json.loads(p.read_text())} for p in sorted(SHEETS.glob("boss_*.json"))}, "gumiho": GUMIHO}
    return {name: {**b, **talls(b), "box": box(b["sheet"], b["fw"], b["fh"])} for name, b in out.items()}


def main() -> None:
    fx = merge("fx", ("", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "18", "19"))
    data = {
        "tiles": merge("tiles", REGIONS),
        "props": merge("props", REGIONS),
        "icons": merge("icons", ("", "2", "3", "4", "5", "6")),
        "fx": fx,
        "mobs": mobs(),
        "bosses": bosses(),
        "faces": {who: moods for name in ("heroes", "folk", "boss", *DENS) for who, moods in read(f"faces_{name}").items()},
        "npcs": read("npcs"),
        "users": read("users"),
        "worldmap": read("worldmap"),
        "logo": list(Image.open(ART / "title_logo.png").size),
    }
    # 창(DOM)에서 한 조각을 오려 보이는 묶음은 그림 전체의 폭을 알아야 한다
    cut = {r["sheet"] for kind in ("icons", "props") for r in data[kind].values()}
    data["sheetWidth"] = {s: Image.open(ART / f"{s}.png").width for s in sorted(cut)}
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf8")
    print(OUT.relative_to(ROOT), f"{OUT.stat().st_size // 1024}KB", {k: len(v) for k, v in data.items() if isinstance(v, dict)})


main()
