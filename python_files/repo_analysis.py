"""Sanity checks on the RepoRT processed_data folders.

Writes results/source_check.csv with one row per experiment ID (0001..max ID):
  - folder_exists:  whether the experiment folder is present
  - has_<file>:     whether <ID>_<file>.tsv exists in that folder
  - rows_<file>:    number of data rows (header excluded), empty if file missing
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "processed_data"
RESULTS_DIR = ROOT / "results"

REQUIRED_FILES = [
    "info",
    "metadata",
    "gradient",
    "fingerprints_ecfp6_canonical_success",
    "fingerprints_ecfp6_isomeric_success",
    "rtdata_canonical_success",
    "rtdata_isomeric_success",
    "rtdata_canonical_failed",
    "rtdata_isomeric_failed",
]


def get_experiment_folders(data_dir: Path = DATA_DIR) -> list[str]:
    """Return sorted names of all numeric experiment folders."""
    return sorted(p.name for p in data_dir.iterdir() if p.is_dir() and p.name.isdigit())


def find_missing_ids(folders: list[str]) -> tuple[list[str], list[str]]:
    """Return (all IDs from 1 to max, IDs without a folder)."""
    width = max(len(f) for f in folders)
    max_id = max(int(f) for f in folders)
    all_ids = [str(i).zfill(width) for i in range(1, max_id + 1)]
    present = set(folders)
    missing = [i for i in all_ids if i not in present]
    return all_ids, missing


def count_data_rows(path: Path) -> int:
    """Count non-empty lines minus the header line."""
    with open(path, encoding="utf-8", errors="replace") as f:
        n_lines = sum(1 for line in f if line.strip())
    return max(n_lines - 1, 0)


def check_files(exp_id: str, data_dir: Path = DATA_DIR) -> dict:
    """Check presence and row count of each required file for one experiment."""
    folder = data_dir / exp_id
    result = {}
    for name in REQUIRED_FILES:
        path = folder / f"{exp_id}_{name}.tsv"
        exists = path.is_file()
        result[f"has_{name}"] = exists
        result[f"rows_{name}"] = count_data_rows(path) if exists else ""
    return result


def main() -> None:
    print(f"[1/3] Scanning experiment folders in {DATA_DIR} ...")
    folders = get_experiment_folders()
    all_ids, missing = find_missing_ids(folders)
    missing_set = set(missing)
    print(f"      {len(folders)} folders found, IDs 1..{len(all_ids)}; {len(missing)} missing:")
    print(f"      {', '.join(missing) if missing else '-'}")

    print(f"[2/3] Checking {len(REQUIRED_FILES)} files and counting rows per experiment ...")
    records = []
    for i, exp_id in enumerate(all_ids, start=1):
        record = {"experiment_id": exp_id, "folder_exists": exp_id not in missing_set}
        if record["folder_exists"]:
            record.update(check_files(exp_id))
        records.append(record)
        print(f"\r      {i}/{len(all_ids)} (experiment {exp_id})", end="", flush=True)
    print()

    columns = ["experiment_id", "folder_exists"]
    columns += [f"has_{n}" for n in REQUIRED_FILES]
    columns += [f"rows_{n}" for n in REQUIRED_FILES]

    out = RESULTS_DIR / "source_check.csv"
    print(f"[3/3] Writing results to {out} ...")
    RESULTS_DIR.mkdir(exist_ok=True)
    # Semicolon separator + BOM so Dutch-locale Excel opens it in columns.
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns, restval="", delimiter=";")
        writer.writeheader()
        writer.writerows(records)

    print("      Missing file counts (over existing folders):")
    existing = [r for r in records if r["folder_exists"]]
    for n in REQUIRED_FILES:
        n_missing = sum(not r[f"has_{n}"] for r in existing)
        print(f"        {n:<40} {n_missing}")
    print("Done.")


if __name__ == "__main__":
    main()
