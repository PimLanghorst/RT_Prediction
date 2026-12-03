"""Retention time summary per RepoRT experiment.

Reads every <ID>_rtdata*.tsv file in each processed_data/<ID> folder
(canonical/isomeric, success/failed). The same compound can appear in several
of these files, so compounds are de-duplicated on their `id` column before
computing statistics.

Writes results/RT_summary.csv with one row per experiment:
  - n_compounds:  number of unique compounds with a numeric RT
  - rt_min, rt_mean, rt_median, rt_max
"""

import csv
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "processed_data"
RESULTS_DIR = ROOT / "results"


def get_experiment_folders(data_dir: Path = DATA_DIR) -> list[str]:
    """Return sorted names of all numeric experiment folders."""
    return sorted(p.name for p in data_dir.iterdir() if p.is_dir() and p.name.isdigit())


def read_rts(exp_id: str, data_dir: Path = DATA_DIR) -> tuple[dict[str, float], int]:
    """Collect {compound_id: rt} from all rtdata .tsv files of one experiment.

    Returns the RT dict and the number of rtdata files read.
    """
    folder = data_dir / exp_id
    files = sorted(folder.glob(f"{exp_id}_rtdata*.tsv"))
    rts: dict[str, float] = {}
    for path in files:
        with open(path, encoding="utf-8", errors="replace", newline="") as f:
            for row in csv.DictReader(f, delimiter="\t"):
                compound_id = (row.get("id") or "").strip()
                try:
                    rt = float(row.get("rt") or "")
                except ValueError:
                    continue
                if compound_id and compound_id not in rts:
                    rts[compound_id] = rt
    return rts, len(files)


def summarize(values: list[float]) -> dict:
    """Return min/mean/median/max of the RT values (empty strings if none)."""
    if not values:
        return {"rt_min": "", "rt_mean": "", "rt_median": "", "rt_max": ""}
    return {
        "rt_min": min(values),
        "rt_mean": round(statistics.mean(values), 4),
        "rt_median": round(statistics.median(values), 4),
        "rt_max": max(values),
    }


def main() -> None:
    print(f"[1/3] Scanning experiment folders in {DATA_DIR} ...")
    folders = get_experiment_folders()
    print(f"      {len(folders)} folders found")

    print("[2/3] Reading rtdata files and computing RT statistics ...")
    records = []
    for i, exp_id in enumerate(folders, start=1):
        rts, n_files = read_rts(exp_id)
        record = {"experiment_id": exp_id, "n_rtdata_files": n_files, "n_compounds": len(rts)}
        record.update(summarize(list(rts.values())))
        records.append(record)
        print(f"\r      {i}/{len(folders)} (experiment {exp_id})", end="", flush=True)
    print()

    columns = ["experiment_id", "n_rtdata_files", "n_compounds",
               "rt_min", "rt_mean", "rt_median", "rt_max"]

    out = RESULTS_DIR / "RT_summary.csv"
    print(f"[3/3] Writing results to {out} ...")
    RESULTS_DIR.mkdir(exist_ok=True)
    # Semicolon separator + BOM so Dutch-locale Excel opens it in columns.
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns, restval="", delimiter=";")
        writer.writeheader()
        writer.writerows(records)

    empty = [r["experiment_id"] for r in records if r["n_compounds"] == 0]
    print(f"      Experiments without any numeric RT: {len(empty)}")
    if empty:
        print(f"      {', '.join(empty)}")
    print("Done.")


if __name__ == "__main__":
    main()
