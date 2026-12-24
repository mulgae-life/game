"""sheets의 그림 좌표를 게임이 읽는 표 하나(src/atlas.json)로 묶는다.

실행: python3 tools/art/pack.py
- 그림을 새로 그렸으면 다시 돌린다
- 몹의 키와 발 높이는 그림에서 재어 적는다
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

REGIONS = ("", "_goblin", "_haunt", "_lake", "_void", "_town", "_spots")
OLD_MOBS = ("squirrel", "rabbit", "rat", "bat", "snake", "fox", "firefox")
BOSSES = ("tusk", "ratlord", "dokkaebi", "reaper", "imugi", "orb", "dragon", "bulgasari")
GUMIHO = {"fw": 96, "fh": 96, "ox": 52, "oy": 91, "tall": 74, "rows": [{"idle": 0, "breathe": 1, "ready": 2, "cast": 2, "strike": 3, "hurt": 4}] * 2}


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


def body(sheet: str, fw: int, fh: int, row: int) -> tuple[int, int]:
    """서 있는 프레임의 바닥선과, 바닥선에서 잰 키. 떠 있는 몹은 칸 아래에서 3px 위를 바닥선으로 본다"""
    a = np.asarray(Image.open(ART / f"{sheet}.png").convert("RGBA"))[row * fh:(row + 1) * fh, :fw, 3]
    ys = np.nonzero(a.any(axis=1))[0]
    foot = int(ys[-1]) + 1
    oy = foot if foot >= fh - 4 else fh - 3
    return oy, oy - int(ys[0])


def mobs() -> dict:
    out = {}
    for i, name in enumerate(OLD_MOBS):
        oy, tall = body("mobs", 48, 48, i)
        out[name] = {"sheet": "mobs", "fw": 48, "fh": 48, "row": i, "oy": oy, "tall": tall}
    for p in sorted(ART.glob("mob_*.png")):
        name = p.stem.removeprefix("mob_")
        w, h = Image.open(p).size
        fh = 72 if name == "shade" else h
        fw = w // 5
        oy, tall = body(p.stem, fw, fh, 0)
        out[name] = {"sheet": p.stem, "fw": fw, "fh": fh, "row": 0, "oy": oy, "tall": tall}
    return out


def main() -> None:
    fx = merge("fx", ("", "2", "3", "4", "5", "6"))
    data = {
        "tiles": merge("tiles", REGIONS),
        "props": merge("props", REGIONS),
        "icons": merge("icons", ("", "2")),
        "fx": fx,
        "mobs": mobs(),
        "bosses": {**{b: read(f"boss_{b}") for b in BOSSES}, "gumiho": GUMIHO},
        "faces": {**read("faces_heroes"), **read("faces_folk"), **read("faces_boss")},
        "npcs": read("npcs"),
        "users": read("users"),
        "worldmap": read("worldmap"),
        "iconWidth": {s: Image.open(ART / f"{s}.png").width for s in ("icons", "icons2") if (ART / f"{s}.png").exists()},
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf8")
    print(OUT.relative_to(ROOT), f"{OUT.stat().st_size // 1024}KB", {k: len(v) for k, v in data.items()})


main()
