"""Phase 8 QA tour, JP reference tour, contact-sheet builder, and heap-peak checker.

    python -X utf8 tools/tour.py run [NAME ..] [--disc en|jp|both] [--jobs 4]   run tour routes into work/qa/runs/<disc>/<name>/
    python -X utf8 tools/tour.py sheets [--disc en|jp|both]                      build readable contact sheets into work/qa/tour/ & tour_jp/
    python -X utf8 tools/tour.py heap                                            report peak heap usage & headroom across all runs

Each case is a resumable cold boot using tools/debug/warp.lua + tools/debug/seen.lua (logs SHOWN and HEAP peak).
A completed run on the same disc SHA-1 is skipped unless removed.
"""
import argparse
import hashlib
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402
import extract  # noqa: E402
from extract import SECTOR  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "work/qa/runs"
TOUR_DIR = {"en": ROOT / "work/qa/tour", "jp": ROOT / "work/qa/tour_jp"}
DISCS = {"en": ROOT / "build/kimochi_en.cue", "jp": ROOT / f"rom/{build.ROM}.cue"}

# Standard dialogue advance route (circle every 45 frames, occasional down for choices)
DLG_ROUTE = "1550 -;" + ";".join("8 circle;42 -" if i % 7 else "8 down;20 -;8 circle;42 -" for i in range(1, 56))
# Menu exploration route (step through options with down/right/circle)
MENU_NAV = "1500 -;8 down;50 -;8 down;50 -;8 down;50 -;8 down;50 -;8 down;50 -;8 right;50 -;8 right;50 -;8 circle;120 -;8 down;50 -;8 circle;120 -"
# Load-save route (Title -> Continue -> Slot 1 -> File 1 -> Yes -> Prologue dialogue)
SAV_LOAD_ROUTE = (
    "1500 -;8 start;600 -;8 circle;1200 -;8 circle;360 -;8 circle;360 -;8 circle;"
    "180 -;8 up;40 -;8 circle;1200 -;"
    + ";".join("8 circle;50 -" for _ in range(14))
)

# Each tour case: name -> dict(group, scene|dref_sec, route, frames, shot_every, shots, sav, crop, zoom, cols, max_tiles)
# group prefixes the sheet id so qa_gate.py chunks stay grouped cleanly.
CASES = {
    # --- Opening movie (CATCHOP.STR) ---
    "opening": dict(
        group="opening", scene=None, route="1450 -", frames=4400,
        shots=",".join(str(f) for f in range(1520, 4340, 80)),
        zoom=2, cols=3, per_sheet=9,
    ),

    # --- Core menus, saves, name entry, stress saves ---
    "title": dict(
        group="system", scene="title",
        route="2000 -;8 down;60 -;8 down;60 -;8 down;60 -;8 up;60 -",
        frames=2400, shots="1800,1980,2060,2130,2200,2270",
        zoom=2, cols=2,
    ),
    "options": dict(
        group="system", scene="options",
        route="1450 -;8 down;50 -;8 right;50 -;8 down;50 -;8 down;50 -;8 down;50 -;8 right;50 -;8 down;50 -;8 down;50 -",
        frames=2200, shots="1450,1550,1670,1790,1920,2080",
        zoom=2, cols=2,
    ),
    "save_screen": dict(
        group="system", scene="save_screen", sav="work/saves/stress_wide_name.mcd",
        route="1450 -;8 circle;300 -;8 circle;200 -;8 up;50 -",
        frames=2200, shots="1440,1650,1850,2020,2120",
        zoom=2, cols=2,
    ),
    "saveload_wide": dict(
        group="stress", scene=None, sav="work/saves/stress_wide_name.mcd",
        route=SAV_LOAD_ROUTE, frames=6500,
        shots="3700,4080,4440,4740,5650,5820,6000,6180,6350",
        zoom=2, cols=2, dlg_crop="0,136,320,104", dlg_min_frame=5500,
    ),
    "saveload_short": dict(
        group="stress", scene=None, sav="work/saves/stress_short_name.mcd",
        route=SAV_LOAD_ROUTE, frames=6500,
        shots="3700,4080,4440,4740,5650,5820,6000,6180,6350",
        zoom=2, cols=2, dlg_crop="0,136,320,104", dlg_min_frame=5500,
    ),
    "saveload_max": dict(
        group="stress", scene=None, sav="work/saves/stress_max_all.mcd",
        route=SAV_LOAD_ROUTE, frames=6500,
        shots="3700,4080,4440,4740,5650,5820,6000,6180,6350",
        zoom=2, cols=2, dlg_crop="0,136,320,104", dlg_min_frame=5500,
    ),
    "data_convert": dict(
        group="system", scene="data_convert",
        route="1500 -;8 circle;180 -;8 circle;180 -;8 circle;180 -;8 down;60 -;8 circle;180 -;8 circle;180 -",
        frames=2800, shots="1480,1620,1800,2000,2240,2480",
        zoom=2, cols=2,
    ),
    "name_entry": dict(
        group="system", scene="name_entry",
        route="1520 -;8 circle;60 -;8 right;40 -;8 circle;60 -;8 right;40 -;8 circle;60 -;8 r1;40 -;8 r1;40 -;8 down;40 -;8 circle;60 -;8 select;80 -",
        frames=2500, shots="1500,1620,1740,1860,2020,2180",
        zoom=2, cols=2,
    ),
    "item_menu": dict(
        group="system", scene="item_menu", sav="work/saves/stress_max_all.mcd",
        route="1500 -;8 down;50 -;8 down;50 -;8 right;50 -;8 down;50 -;8 down;50 -;8 circle;80 -",
        frames=2200, shots="1480,1600,1720,1840,1960,2080",
        zoom=2, cols=2,
    ),
    "debug_menu": dict(
        group="system", scene="debug_menu",
        route="1500 -;8 down;50 -;8 down;50 -",
        frames=1800, shots="1480,1600,1700",
        zoom=2, cols=2,
    ),

    # --- Town & School Maps ---
    "town_map": dict(
        group="maps", scene="town_map",
        route="1500 -;8 right;60 -;8 right;60 -;8 down;60 -;8 left;60 -;8 down;60 -",
        frames=2100, shots="1480,1580,1680,1780,1880,1980",
        zoom=2, cols=2,
    ),
    "school_1f": dict(
        group="maps", scene="school_1f",
        route="1500 -;8 right;60 -;8 down;60 -;8 right;60 -;8 down;60 -;8 left;60 -",
        frames=2100, shots="1480,1580,1680,1780,1880,1980",
        zoom=2, cols=2,
    ),
    "school_2f": dict(
        group="maps", scene="school_2f",
        route="1500 -;8 right;60 -;8 down;60 -;8 left;60 -",
        frames=1900, shots="1480,1580,1680,1780",
        zoom=2, cols=2,
    ),
    "school_3f": dict(
        group="maps", scene="school_3f",
        route="1500 -;8 right;60 -;8 down;60 -;8 left;60 -",
        frames=1900, shots="1480,1580,1680,1780",
        zoom=2, cols=2,
    ),
    "school_4f": dict(
        group="maps", scene="school_4f",
        route="1500 -;8 right;60 -;8 down;60 -;8 left;60 -",
        frames=1900, shots="1480,1580,1680,1780",
        zoom=2, cols=2,
    ),

    # --- Story dialogue, narration, choices, signs, long speakers, chibi ---
    "prologue": dict(
        group="story", scene="prologue", route=DLG_ROUTE, frames=4600,
        shot_every=270, min_frame=1550, zoom=2, cols=2, per_sheet=6, dlg_crop="0,136,320,104",
    ),
    "story_school": dict(
        group="story", scene="story_school", route=DLG_ROUTE, frames=4600,
        shot_every=260, min_frame=1550, zoom=2, cols=2, per_sheet=6, dlg_crop="0,136,320,104",
    ),
    "story_fanclub": dict(
        group="story", scene="story_fanclub", route=DLG_ROUTE, frames=4600,
        shot_every=260, min_frame=1550, zoom=2, cols=2, per_sheet=6, dlg_crop="0,136,320,104",
    ),
    "story_mid": dict(
        group="story", scene="story_mid", route=DLG_ROUTE, frames=4600,
        shot_every=260, min_frame=1550, zoom=2, cols=2, per_sheet=6, dlg_crop="0,136,320,104",
    ),
    "story_late": dict(
        group="story", scene="story_late", route=DLG_ROUTE, frames=4600,
        shot_every=260, min_frame=1550, zoom=2, cols=2, per_sheet=6, dlg_crop="0,136,320,104",
    ),
    "story_quiz": dict(
        group="story", scene="story_quiz", route=DLG_ROUTE, frames=4600,
        shot_every=260, min_frame=1550, zoom=2, cols=2, per_sheet=6,
    ),
    "final_showdown": dict(
        group="story", scene="final_showdown", route=DLG_ROUTE, frames=4600,
        shot_every=260, min_frame=1650, zoom=2, cols=2, per_sheet=6, dlg_crop="0,136,320,104",
    ),
    "ending_route": dict(
        group="story", scene="ending_route", route=DLG_ROUTE, frames=4600,
        shot_every=260, min_frame=1650, zoom=2, cols=2, per_sheet=6, dlg_crop="0,136,320,104",
    ),
    "speaker_sakura": dict(
        group="story", dref_sec=30421, route=DLG_ROUTE, frames=4200,
        shot_every=260, min_frame=1550, zoom=2, cols=2, per_sheet=6, dlg_crop="0,136,320,104",
    ),
    "speaker_grandma": dict(
        group="story", dref_sec=30369, route=DLG_ROUTE, frames=4200,
        shot_every=250, min_frame=1550, zoom=2, cols=2, per_sheet=6, dlg_crop="0,136,320,104",
    ),
    "chibi_0": dict(
        group="story", scene="chibi_0", route=DLG_ROUTE, frames=4400,
        shot_every=300, min_frame=1650, zoom=2, cols=2, per_sheet=6,
    ),
    "chibi_1": dict(
        group="story", scene="chibi_1", route=DLG_ROUTE, frames=4400,
        shot_every=300, min_frame=1650, zoom=2, cols=2, per_sheet=6,
    ),

    # --- Scene caption cards, Episode title cards (1..7), Ending cards (real parent scripts) ---
    "card_feb":     dict(group="cards", scene="prologue", route="1400 -", frames=1450, shots="1180,1260,1340", zoom=2, cols=2),
    "card_next_am": dict(group="cards", dref_sec=40632, route="1400 -", frames=1550, shots="1180,1280,1380,1480", zoom=2, cols=2),
    "card_oracle":  dict(group="cards", dref_sec=31020, route="1400 -", frames=1650, shots="1220,1340,1460,1580", zoom=2, cols=2),
    "ep1_card":     dict(group="cards", dref_sec=30139, route="1400 -", frames=1650, shots="1220,1340,1460,1580", zoom=2, cols=2),
    "ep2_card":     dict(group="cards", dref_sec=30206, route="1400 -", frames=1650, shots="1220,1340,1460,1580", zoom=2, cols=2),
    "ep3_card":     dict(group="cards", dref_sec=30278, route="1400 -", frames=1650, shots="1220,1340,1460,1580", zoom=2, cols=2),
    "ep4_card":     dict(group="cards", scene="ep4_card", route="1400 -", frames=1650, shots="1220,1340,1460,1580", zoom=2, cols=2),
    "ep5_card":     dict(group="cards", scene="ep5_card", route="1400 -", frames=1650, shots="1220,1340,1460,1580", zoom=2, cols=2),
    "ep6_card":     dict(group="cards", scene="ep6_card", route="1400 -", frames=1650, shots="1220,1340,1460,1580", zoom=2, cols=2),
    "ep7_card":     dict(group="cards", dref_sec=30452, route="1400 -", frames=1650, shots="1220,1340,1460,1580", zoom=2, cols=2),

    # --- Credits (full ending staff roll) ---
    "credits": dict(
        group="credits", scene="credits", route="1500 -", frames=8000,
        shot_every=220, min_frame=1800, zoom=2, cols=2, per_sheet=6,
    ),

    # --- Omake (Extras), Gallery/Sketches, Sound Test, Photo, Info, Postcards, Cartoon, Guides ---
    "omake_hub": dict(
        group="omake", scene="omake_hub",
        route="1500 -;8 right;60 -;8 right;60 -;8 down;60 -;8 left;60 -;8 left;60 -",
        frames=2200, shots="1480,1580,1680,1780,1880,1980",
        zoom=2, cols=2,
    ),
    "omake_gals_room": dict(
        group="omake", scene="omake_gals_room",
        route="1500 -;8 circle;150 -;8 circle;150 -;8 down;50 -;8 circle;150 -;8 circle;150 -",
        frames=2600, shots="1480,1650,1850,2050,2250,2450",
        zoom=2, cols=2,
    ),
    "omake_gaiden": dict(
        group="omake", scene="omake_gaiden",
        route="1500 -;8 right;60 -;8 down;60 -;8 left;60 -",
        frames=2000, shots="1480,1600,1720,1840",
        zoom=2, cols=2,
    ),
    "omake_photo": dict(
        group="omake", scene="omake_photo",
        route="1500 -;8 down;50 -;8 down;50 -;8 down;50 -;8 circle;180 -;8 circle;140 -;8 circle;140 -;8 circle;140 -;8 circle;140 -;8 circle;140 -;8 up;50 -;8 up;50 -;8 up;50 -;8 circle;160 -",
        frames=3300, shots="1480,1800,1960,2120,2300,2950",
        zoom=2, cols=2,
    ),
    "omake_gallery": dict(
        group="omake", scene="omake_gallery",
        route="1500 -;8 circle;240 -;8 circle;160 -;8 right;80 -;8 cross;180 -;8 down;60 -;8 circle;200 -;8 cross;180 -;8 down;60 -;8 circle;200 -",
        frames=3300, shots="1480,1680,1880,2240,2640,3040",
        zoom=2, cols=2, per_sheet=6,
    ),
    "omake_sound": dict(
        group="omake", scene="omake_sound",
        route="1500 -;8 down;30 -;8 down;30 -;8 down;30 -;8 r1;80 -;8 r1;80 -;8 r1;80 -;8 r1;80 -",
        frames=2600, shots="1480,1720,1880,2040,2200,2360",
        zoom=2, cols=2,
    ),
    "omake_info": dict(
        group="omake", scene="omake_info",
        route="1500 -;8 circle;200 -;8 cross;120 -;8 down;50 -;8 circle;200 -;8 cross;120 -;8 down;50 -;8 circle;200 -;8 cross;120 -;8 down;50 -;8 circle;320 -",
        frames=3200, shots="1480,1680,2040,2400,2920",
        zoom=2, cols=2,
    ),
    "omake_illust": dict(
        group="omake", scene="omake_illust",
        route="1500 -;8 circle;120 -;8 circle;120 -;8 right;80 -;8 right;80 -;8 right;80 -;8 right;80 -;8 right;80 -",
        frames=3000, shots="1480,1660,1860,2040,2220,2400,2580,2760",
        zoom=2, cols=2, per_sheet=4,
    ),
    "omake_gochachiru": dict(
        group="omake", scene="omake_gochachiru",
        route="1500 -;" + ";".join("8 circle;80 -" for _ in range(30)),
        frames=5200, shot_every=280, min_frame=1550, zoom=2, cols=2, per_sheet=6,
    ),
    "guide_vol1": dict(
        group="guides", scene="guide_vol1",
        route="1500 -;8 circle;140 -;8 circle;140 -;8 circle;140 -;8 cross;100 -;8 cross;100 -;8 down;50 -;8 circle;140 -;8 circle;140 -;8 circle;140 -",
        frames=3200, shots="1480,1620,1760,1900,2440,2760",
        zoom=2, cols=2,
    ),
    "guide_vol2": dict(
        group="guides", scene="guide_vol2",
        route="1500 -;8 circle;240 -;8 cross;140 -;8 down;60 -;8 circle;240 -;8 cross;140 -;8 down;60 -;8 circle;240 -;8 cross;140 -;8 down;60 -;8 circle;240 -",
        frames=3400, shots="1480,1700,2140,2620,3100",
        zoom=2, cols=2,
    ),
    "guide_vol3": dict(
        group="guides", scene="guide_vol3",
        route="1500 -;8 circle;140 -;8 circle;140 -;8 cross;100 -;8 down;50 -;8 circle;140 -;8 circle;140 -;8 circle;140 -;8 cross;100 -;8 cross;100 -;8 down;50 -;8 circle;140 -;8 circle;140 -;8 circle;140 -;8 cross;100 -;8 cross;100 -;8 down;50 -;8 circle;140 -;8 circle;140 -;8 circle;140 -",
        frames=4600, shots="1480,1620,1760,2060,2200,2340,2820,2960,3100,3580,3720,3860",
        zoom=2, cols=2, per_sheet=6,
    ),

    # --- Minigames ---
    "omake_minigames": dict(
        group="minigames", scene="omake_minigames",
        route="1500 -;8 right;60 -;8 down;60 -;8 left;60 -",
        frames=2000, shots="1480,1600,1720,1840",
        zoom=2, cols=2,
    ),
    "minigame_quiz": dict(
        group="minigames", scene="minigame_quiz",
        route="1500 -;8 circle;120 -;8 circle;120 -;8 circle;120 -;8 circle;180 -;8 circle;180 -;8 circle;180 -;8 circle;180 -",
        frames=3400, shots="1480,1640,1820,2020,2260,2520,2800,3100",
        zoom=2, cols=2, per_sheet=4,
    ),
    "minigame_foresight": dict(
        group="minigames", scene="minigame_foresight",
        route="1500 -;8 down;50 -;8 up;50 -;8 circle;150 -;8 circle;150 -;8 circle;150 -",
        frames=2600, shots="1550,1700,1920,2150,2380",
        zoom=2, cols=2,
    ),
    "minigame_obstacle": dict(
        group="minigames", scene="minigame_obstacle",
        route="1500 -;8 circle;120 -;8 circle;120 -;8 circle;60 -;8 circle;60 -;8 circle;60 -",
        frames=2600, shots="1550,1750,1950,2150,2350",
        zoom=2, cols=2,
    ),
    "minigame_rainbow": dict(
        group="minigames", scene="minigame_rainbow",
        route="1500 -;8 down;50 -;8 right;50 -;8 down;50 -;8 circle;150 -;8 circle;150 -",
        frames=2500, shots="1480,1620,1780,2020,2260",
        zoom=2, cols=2,
    ),
    "minigame_placement": dict(
        group="minigames", scene="minigame_placement",
        route="1500 -;8 circle;150 -;8 right;60 -;8 circle;150 -",
        frames=2500, shots="1550,1750,2000,2250",
        zoom=2, cols=2,
    ),

    # --- All 8 Promo Trailers ---
    "omake_trailers": dict(
        group="trailers", scene="omake_trailers",
        route="1500 -;8 right;50 -;8 right;50 -;8 right;50 -;8 down;50 -;8 left;50 -",
        frames=2200, shots="1480,1600,1720,1840,1960",
        zoom=2, cols=2,
    ),
    "trailer_gochachiru": dict(group="trailers", scene="trailer_gochachiru", route="1500 -", frames=5400, shot_every=280, min_frame=1550, zoom=2, cols=2, per_sheet=6),
    "trailer_dkg":        dict(group="trailers", scene="trailer_dkg",        route="1500 -", frames=5400, shot_every=280, min_frame=1550, zoom=2, cols=2, per_sheet=6),
    "trailer_mansion":    dict(group="trailers", scene="trailer_mansion",    route="1500 -", frames=5400, shot_every=280, min_frame=1550, zoom=2, cols=2, per_sheet=6),
    "trailer_rubbish":    dict(group="trailers", scene="trailer_rubbish",    route="1500 -", frames=5400, shot_every=280, min_frame=1550, zoom=2, cols=2, per_sheet=6),
    "trailer_rubbish2":   dict(group="trailers", scene="trailer_rubbish2",   route="1500 -", frames=4600, shot_every=260, min_frame=1550, zoom=2, cols=2, per_sheet=6),
    "trailer_layoff":     dict(group="trailers", scene="trailer_layoff",     route="1500 -", frames=5400, shots="1960,2240,2520,2800,3080,3360,3640,3920,4140,4260,4340,4480,4760,5040,5320", zoom=2, cols=2, per_sheet=6),
    "trailer_pupa":       dict(group="trailers", scene="trailer_pupa",       route="1500 -", frames=4600, shot_every=260, min_frame=1550, zoom=2, cols=2, per_sheet=6),
    "trailer_oni":        dict(group="trailers", scene="trailer_oni",        route="1500 -", frames=5400, shot_every=280, min_frame=1550, zoom=2, cols=2, per_sheet=6),
}


def script_drefs():
    """{sector: (dref, size)} from original DATA00.DAT."""
    dat, exe = extract.original()
    blocks = extract.inventory(dat, exe)
    return {s: (-(-len(b) // SECTOR) << 24 | s, len(b)) for s, b in blocks.items()}


def run_one(job):
    name, disc, cfg, drefs, stamp = job
    there = RUNS / disc / name
    done = there / "done.txt"
    if done.exists() and done.read_text(encoding="utf-8") == stamp:
        return f"{disc} {name}: cached"
    there.mkdir(parents=True, exist_ok=True)
    for old in there.glob("*.png"):
        old.unlink()
    cmd = [
        sys.executable, "-X", "utf8", "tools/skill.py", "emu.py",
        str(DISCS[disc]), "--out", str(there),
        "--route-str", cfg["route"],
        "--frames", str(cfg["frames"]),
        "--timeout", "600",
        "--script", "tools/debug/seen.lua",
    ]
    if cfg.get("scene") or cfg.get("dref_sec") or cfg.get("card_sec"):
        cmd += ["--script", "tools/debug/warp.lua"]
        if disc == "jp":
            cmd += ["--var", "JP=1"]
        if cfg.get("scene"):
            cmd += ["--var", f"SCENE='{cfg['scene']}'"]
        elif cfg.get("card_sec"):
            sec = cfg["card_sec"]
            dref, _ = drefs[sec]
            cmd += ["--var", f"SCENE='{name}'", "--var", f"CARD_DREF={dref:#x}"]
        else:
            sec = cfg["dref_sec"]
            dref, sz = drefs[sec]
            cmd += ["--var", f"SCENE='{name}'", "--var", f"WARP_DREF={dref:#x}", "--var", f"WARP_SIZE={sz}"]
    if cfg.get("sav"):
        sav_path = cfg["sav"] if disc == "en" else "work/saves/case_prologue.mcd"
        cmd += ["--sav", str((ROOT / sav_path).resolve())]
    if cfg.get("shots"):
        cmd += ["--shots", cfg["shots"]]
    elif cfg.get("shot_every"):
        cmd += ["--shot-every", str(cfg["shot_every"])]
    with (there / "out.txt").open("w", encoding="utf-8") as log:
        code = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=log).returncode
    if code == 0:
        done.write_text(stamp, encoding="utf-8")
    return f"{disc} {name}: exit {code}"


def run(names, discs, jobs):
    drefs = script_drefs()
    todo = []
    for disc in discs:
        disc_sha = build.sha1(DISCS[disc].with_suffix(".bin"))
        for name, cfg in CASES.items():
            if names and name not in names and cfg["group"] not in names:
                continue
            sav_sha = build.sha1(ROOT / cfg["sav"]) if cfg.get("sav") and (ROOT / cfg["sav"]).is_file() else ""
            stamp = hashlib.sha1(f"{disc_sha}:{sav_sha}:{cfg}".encode()).hexdigest()
            todo.append((name, disc, cfg, drefs, stamp))
    print(f"{len(todo)} runs across {discs}", flush=True)
    failed = 0
    with ThreadPoolExecutor(jobs) as pool:
        for i, said in enumerate(pool.map(run_one, todo), 1):
            if "exit 0" not in said and "cached" not in said:
                failed += 1
                print(f"[{i}/{len(todo)}] FAIL {said}", flush=True)
            elif i % 15 == 0 or i == len(todo):
                print(f"[{i}/{len(todo)}] {said}", flush=True)
    return int(bool(failed))


def frame_num(p):
    m = re.search(r"(\d+)", p.stem)
    return int(m[1]) if m else 0


def is_black(im):
    ext = im.convert("RGB").getextrema()
    return all(hi <= 8 for _, hi in ext)


def make_sheet(paths, out_path, *, zoom=2, cols=2, crop=None, label_prefix=""):
    tiles = []
    for p in paths:
        im = Image.open(p).convert("RGB")
        if im.width < 64 or im.height < 64:
            continue
        if crop:
            x, y, w, h = map(int, crop.split(","))
            if y >= im.height or x >= im.width:
                continue
            im = im.crop((x, y, min(im.width, x + w), min(im.height, y + h)))
        if zoom > 1:
            im = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
        tiles.append((f"{label_prefix}{p.stem}", im))
    if not tiles:
        return False
    tw = max(im.width for _, im in tiles)
    th = max(im.height for _, im in tiles)
    rows = -(-len(tiles) // cols)
    pad, hdr = 6, 16
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + hdr + pad) + pad), (32, 32, 40))
    draw = ImageDraw.Draw(sheet)
    for idx, (lbl, im) in enumerate(tiles):
        r, c = divmod(idx, cols)
        x = pad + c * (tw + pad)
        y = pad + r * (th + hdr + pad)
        draw.text((x + 2, y + 1), lbl, fill=(255, 255, 0))
        sheet.paste(im, (x, y + hdr))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path)
    return True


def build_sheets(discs):
    for disc in discs:
        out_dir = TOUR_DIR[disc]
        out_dir.mkdir(parents=True, exist_ok=True)
        for old in out_dir.glob("*.png"):
            old.unlink()
        made = 0
        for name, cfg in CASES.items():
            there = RUNS / disc / name
            if not there.is_dir():
                continue
            shots = sorted(
                (p for p in there.glob("*.png") if p.name not in ("final.png", "sheet.png")),
                key=frame_num,
            )
            min_f = cfg.get("min_frame", 0)
            shots = [p for p in shots if frame_num(p) >= min_f]
            # Keep non-black shots (or keep first if all black so a broken scene is never hidden!)
            non_black = [p for p in shots if not is_black(Image.open(p))]
            shots = non_black or shots[:4]
            if not shots:
                continue
            per = cfg.get("per_sheet", len(shots))
            group = cfg["group"]
            chunks = [shots[i:i + per] for i in range(0, len(shots), per)]
            for ci, chunk in enumerate(chunks, 1):
                suffix = f"_{ci:02d}" if len(chunks) > 1 else ""
                sid = f"{group}_{name}{suffix}"
                if make_sheet(chunk, out_dir / f"{sid}.png",
                              zoom=cfg.get("zoom", 2), cols=cfg.get("cols", 2),
                              label_prefix=f"{name} "):
                    made += 1
                if cfg.get("dlg_crop"):
                    # Zoomed dialogue-box crop sheet (only for story/stress dialogue)
                    dlg_min = cfg.get("dlg_min_frame", 1550)
                    dlg_shots = [p for p in chunk if frame_num(p) >= dlg_min]
                    if dlg_shots and make_sheet(dlg_shots, out_dir / f"dlg_{name}{suffix}.png",
                                                zoom=2, cols=2, crop=cfg["dlg_crop"],
                                                label_prefix=f"{name} "):
                        made += 1
        # Also build zoomed 2x sheets for cover.py's 146 sample + fullest-box dialogue/text shots (EN only)
        if disc == "en" and (ROOT / "work/qa/cover/shots.tsv").is_file():
            cover_shots = sorted((ROOT / "work/qa/cover").glob("run*/p*.png"))
            box_by_page = {}
            for ln in (ROOT / "work/qa/cover/shots.tsv").read_text(encoding="utf-8").splitlines():
                pg, bx = ln.split("\t")
                box_by_page[f"p{int(pg):05d}"] = bx
            dlg_boxes = {"dialogue", "event", "room", "choice", "table_text"}
            low = [p for p in cover_shots if box_by_page.get(p.stem) in dlg_boxes]
            tall = [p for p in cover_shots if box_by_page.get(p.stem) not in dlg_boxes]
            for kind, group_list, crop, per in (("cover_dlg", low, "0,136,320,104", 12), ("cover_full", tall, None, 6)):
                for ci in range(0, len(group_list), per):
                    chunk = group_list[ci:ci + per]
                    sid = f"{kind}_{ci // per + 1:02d}"
                    if make_sheet(chunk, out_dir / f"{sid}.png", zoom=2, cols=2, crop=crop,
                                  label_prefix="cover "):
                        made += 1
        print(f"{disc}: wrote {made} contact sheets -> {out_dir}")
    return 0


def heap_report():
    """Parse HEAP lines across all EN and JP tour runs and check headroom before OOM (0x13ff40 - 0x80010000)."""
    limit_bytes = 0x8013ff40 - 0x80010000  # 1,244,992 bytes (~1,215.8 KB)
    rows = []
    for name in CASES:
        rec = {}
        for disc in ("en", "jp"):
            log = RUNS / disc / name / "log.txt"
            if not log.is_file():
                continue
            txt = log.read_text(errors="replace")
            peaks = [int(m[1]) for m in re.finditer(r"HEAP .*?peak=(\d+)", txt)]
            gaps = [int(m[1]) for m in re.finditer(r"HEAP .*?min_gap=(\d+)", txt)]
            shown = len(re.findall(r"^SHOWN ", txt, re.M))
            if peaks:
                rec[disc] = (max(peaks), min(gaps), shown)
        if rec:
            rows.append((name, rec))
    rows.sort(key=lambda r: r[1].get("en", (0, 0, 0))[0], reverse=True)
    print(f"Heap arena: {limit_bytes:,} B ({limit_bytes / 1024:.1f} KB). Top 20 EN peak scenes:")
    print(f"{'scene':22s} {'EN peak':>10s} {'EN gap':>10s} {'JP peak':>10s} {'delta':>9s} {'EN/JP shown':>12s}")
    max_en = 0
    min_gap = limit_bytes
    for name, rec in rows:
        en_p, en_g, en_s = rec.get("en", (0, limit_bytes, 0))
        jp_p, _, jp_s = rec.get("jp", (0, limit_bytes, 0))
        max_en = max(max_en, en_p)
        min_gap = min(min_gap, en_g)
        if len(rows) <= 25 or en_p >= 400000 or (en_p - jp_p) > 20000:
            print(f"{name:22s} {en_p:10,d} {en_g:10,d} {jp_p:10,d} {en_p - jp_p:+9,d} {en_s:5d}/{jp_s:<5d}")
    print(f"\nOVERALL EN HEAP PEAK: {max_en:,} B ({max_en / 1024:.1f} KB / {limit_bytes / 1024:.1f} KB, "
          f"{100 * max_en / limit_bytes:.1f}% used), MIN FREE GAP: {min_gap:,} B ({min_gap / 1024:.1f} KB)")
    return 1 if min_gap < 65536 else 0


def inkbox_check():
    """Run inkbox.py on choice/Yes-No and centred caption/episode card boxes."""
    checks = [
        ("work/qa/runs/en/save_screen/f002020.png", ["120,104,80,20", "120,124,80,20"], ["--diff", "40"]),
        ("work/qa/runs/en/saveload_wide/f004740.png", ["120,104,80,20", "120,124,80,20"], ["--diff", "40"]),
        ("work/qa/runs/en/data_convert/f001480.png", ["120,152,80,20", "120,172,80,20"], ["--diff", "40"]),
        ("work/qa/runs/en/card_feb/f001260.png", ["40,40,240,160"], ["--diff", "40"]),
        ("work/qa/runs/en/card_next_am/f001280.png", ["40,40,240,160"], ["--diff", "40"]),
        ("work/qa/runs/en/ep1_card/f001340.png", ["40,40,240,160"], ["--diff", "40"]),
        ("work/qa/runs/en/ep2_card/f001340.png", ["40,40,240,160"], ["--diff", "40"]),
        ("work/qa/runs/en/ep3_card/f001340.png", ["40,40,240,160"], ["--diff", "40"]),
        ("work/qa/runs/en/ep4_card/f001340.png", ["40,40,240,160"], ["--diff", "40"]),
        ("work/qa/runs/en/ep5_card/f001340.png", ["40,40,240,160"], ["--diff", "40"]),
        ("work/qa/runs/en/ep6_card/f001340.png", ["40,40,240,160"], ["--diff", "40"]),
        ("work/qa/runs/en/ep7_card/f001340.png", ["40,40,240,160"], ["--diff", "40"]),
    ]
    failed = 0
    for png, rects, extra in checks:
        r = subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "inkbox.py", png, *rects, *extra],
                           cwd=ROOT, capture_output=True, text=True)
        name = Path(png).parent.name
        print(f"{name:16s} rc={r.returncode} {r.stdout.strip().replace(chr(10), ' | ')}")
        if r.returncode != 0:
            failed += 1
    return int(bool(failed))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("run", "sheets", "heap", "inkbox"))
    ap.add_argument("names", nargs="*")
    ap.add_argument("--disc", choices=("en", "jp", "both"), default="both")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    discs = ("en", "jp") if a.disc == "both" else (a.disc,)
    if a.cmd == "run":
        return run(set(a.names), discs, a.jobs)
    if a.cmd == "sheets":
        return build_sheets(discs)
    if a.cmd == "inkbox":
        return inkbox_check()
    return heap_report()


if __name__ == "__main__":
    sys.exit(main())
