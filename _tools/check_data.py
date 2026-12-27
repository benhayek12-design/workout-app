#!/usr/bin/env python3
"""Check the data files and write _shared/data/expected-scores.json. Exit 1 on a problem.

Run from the workspace root:  python _tools/check_data.py
Run it again after any change to _shared/data/. Standard library only.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "_shared" / "data"
load = lambda name: json.loads((DATA / name).read_text(encoding="utf-8"))
muscles, plans, cfg = load("muscles.json"), load("plans.json"), load("settings.json")
exercises = {e["id"]: e for e in load("exercises.json")}
ids = [m["id"] for m in muscles]
bad = []


def sets_for(e, planned, mode):
    if mode == "high_rep" or e["leg"]:
        return planned
    return cfg["modes"][mode]["sets"][e["size"]]


for m in ids:
    if m not in ("outer_quads", "hip_flexors", "serratus_anterior") and not any(e["mainMuscle"] == m for e in exercises.values()):
        bad.append(f"no main exercise for {m}")
for e in exercises.values():
    bad += [f"{e['id']}: unknown muscle {m}" for m in e["worked"] if m not in ids]
    bad += [f"{e['id']}: missing {p}" for p in e["pictures"] if not (ROOT / "app" / "public" / p).exists()]
    top = 40 if e["id"] == "heel-to-toe-walk" else 100  # a balance drill with no 100% muscle
    if e["worked"].get(e["mainMuscle"]) != top:
        bad.append(f"{e['id']}: main muscle is not {top}")
    over = {("step-up", "glutes"): 95, ("single-arm-dumbbell-row", "mid_back"): 85}
    for m, v in e["worked"].items():
        if m not in (e["mainMuscle"], "outer_quads") and v > over.get((e["id"], m), 80):
            bad.append(f"{e['id']}: {m} is {v}, above the limit in percentages.md")
    if e["worked"].get("outer_quads") != e["worked"].get("quads"):
        bad.append(f"{e['id']}: outer_quads must match quads")

tips = load("form-tips.json")
bad += [f"form-tips.json: {i} is missing or unknown" for i in sorted(set(tips) ^ set(exercises))]
bad += [f"{i}: needs three form steps and one mistake" for i, t in tips.items() if len(t["steps"]) != 3 or not all(t["steps"]) or not t["mistake"]]

sources = load("percent-sources.json")
for x in sources["measured"]:
    ratios = [n["value"] / n["reference"] for n in x["numbers"]]
    result = sum(ratios) / len(ratios)
    if x["combine"] == "multiply":
        result = 1
        for r in ratios:
            result *= r
    pct = min(100, int(result * 100 / 5 + 0.5) * 5)
    if pct != x["percent"] or x["exercise"] not in exercises:
        bad.append(f"percent-sources.json: check {x['exercise']} {x['muscle']}, the math gives {pct}")
    bad += [f"percent-sources.json: unknown study {n['study']}" for n in x["numbers"] if n["study"] not in sources["studies"]]

expected = {}
for p in plans:
    for mode in cfg["modes"]:
        score, total = dict.fromkeys(ids, 0.0), 0
        for x in (x for d in p["days"] for x in d["exercises"]):
            e = exercises.get(x["exerciseId"])
            if not e:
                bad.append(f"{p['id']}: unknown exercise {x['exerciseId']}")
                continue
            n = sets_for(e, x["sets"], mode)
            total += n
            for m, pct in e["worked"].items():
                score[m] += n * cfg["modes"][mode]["setValue"]["leg" if e["leg"] else "other"] * pct / 100
        bad += [f"{p['id']} {mode}: {m} gets no work" for m, s in score.items() if s <= 0]
        expected.setdefault(p["id"], {})[mode] = {"totalSets": total, "scores": {m: round(s + 1e-9, 1) for m, s in score.items()}}
        print(f"{p['name']:28}{mode:16}{total} sets")

if bad:
    sys.exit("fail:\n  " + "\n  ".join(bad))
rows = ",\n".join(f' "{p}": {{\n' + ",\n".join(f'  "{m}": {json.dumps(v)}' for m, v in r.items()) + "\n }" for p, r in expected.items())
(DATA / "expected-scores.json").write_text("{\n" + rows + "\n}\n", encoding="utf-8")
print(f"pass: {len(ids)} muscles, {len(exercises)} exercises, {len(plans)} plans")
