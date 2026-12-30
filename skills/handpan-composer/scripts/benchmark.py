"""Compare native and calibrated voices on held-out notes before reverb."""

import argparse
import csv
from pathlib import Path

import numpy as np
from calibrate import measure, write
from handpan import patch
from metal import PROFILES, SR, strike


def benchmark(source, out):
    with source.open(encoding="utf-8-sig") as fp:
        rows = list(csv.DictReader(fp))
    results = []
    for row in rows:
        group = row["group"]
        if row["split"] != "test":
            continue
        inst = PROFILES[group]["instrument"]
        tech = {"freepats": "open", "hand": "finger"}.get(group, "rubber")
        p = {"instrument": inst, "notes": [row["pitch"]]}
        test = {"group": group, "take": row["take"], "note": row["pitch"]}
        for version in ["native", "profile"]:
            if version == "profile":
                p["profile"] = group
            t = patch(p, 440)
            f = t["hz"][0]
            y = strike(f, f, 0.7, tech, 0, t, np.random.default_rng(20))
            features = measure(y, SR, int(row["midi"]))
            for k in ("h2", "h3", "attack", "decay"):
                if features[k] is None or row[k] == "":
                    raise ValueError((row["take"], k))
                test[version + "_" + k] = round(abs(float(row[k]) - features[k]), 3)
        results.append(test)
    with (out / "errors.csv").open("w", encoding="utf-8", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    stats = {}
    for label in ("hang", "tongue", "both"):
        test = [
            r
            for r in results
            if label == "both" or PROFILES[r["group"]]["instrument"] == label
        ]
        means = {
            k: round(float(np.mean([r[k] for r in test])), 3) for k in list(test[0])[3:]
        }
        stats[label] = {"n": len(test), **means}
        print(label, stats[label])
    write(out / "summary.json", stats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    benchmark(args.folder / "measurements.csv", args.folder)
