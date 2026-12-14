"""Verify per-case data and evaluate the released rankings locally."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path

from .statistics import paired, summarize

DATA = Path(__file__).resolve().parents[1] / "data"
ARMS = ("e", "a", "f", "b")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verified_cases():
    seal = json.loads((DATA / "seal.json").read_bytes())
    tables = {}
    for key, expected in seal["data_sha256"].items():
        raw = (DATA / f"{key}.json").read_bytes()
        assert sha(raw) == expected, key
        tables[key] = json.loads(raw)
    seen = set()
    for row in tables["cases"]:
        case = row["case"]
        assert case not in seen and set(row["ranks"]) == set(ARMS), case
        seen.add(case)
        targets = set(tables["truth"][case])
        assert targets, case
        path = DATA / "rankings" / f"{case}.json.gz"
        if row["status"] == "completed":
            raw = path.read_bytes()
            assert sha(raw) == seal["rankings"][case]["sha256"], case
            rank = json.loads(gzip.decompress(raw))
            assert rank["case"] == case and rank["nD"] == row["nD"], case
            names = rank["methods"]
            assert len(names) == len(set(names)) and set(rank["orders"]) == set(ARMS), case
            expected = set(range(len(names)))
            for a, order in rank["orders"].items():
                assert len(order) == len(names) and set(order) == expected, (case, a)
                got = next((i for i, j in enumerate(order, 1) if names[j] in targets), None)
                assert got == row["ranks"][a], (case, a, got)
        else:
            assert not path.exists() and case not in seal["rankings"]
            assert all(r is None for r in row["ranks"].values())
        yield {"case": case, **row["ranks"], "baselines": tables["competitors"][case]["ranks"]}
    assert len(seen) == seal["cases"] == 347
    assert seen == tables["truth"].keys() == tables["competitors"].keys()
    assert {r["case"] for r in tables["cases"] if r["status"] == "completed"} == seal["rankings"].keys()
    assert {p.name for p in (DATA / "rankings").iterdir()} == {f"{r}.json.gz" for r in seal["rankings"]}


def current_rows():
    archive = {r["case"]:r for r in verified_cases()}
    main, other, seen = [], [], set()
    with (DATA/"top5.csv").open(encoding="ascii",newline="") as f:
        for item in csv.DictReader(f):
            case = item.pop("case")
            if case in seen or not item["Pointwise"] or not item["TRACE"]:
                raise ValueError(f"Duplicate or incomplete ranks for {case}")
            seen.add(case)
            if any(v not in ("","0","1","2","3","4","5") for v in item.values()):
                raise ValueError(f"Invalid top-five rank for {case}")
            ranks = {k:int(v) or None for k,v in item.items() if v}
            if case in archive:
                row = archive[case]
                row["TRACE"] = ranks.pop("TRACE")
                row["Pointwise"] = ranks.pop("Pointwise")
                row["baselines"].update(ranks)
                main.append(row)
            else:
                other.append(dict(case=case,**ranks))
    if len(main)!=len(archive) or len(other)!=186:
        raise ValueError("Incomplete case roster")
    return main,other


def main_table(rows):
    common = ("BoostN","Ochiai","SBIR","FlexFL_Agent4SR","FlexFL_All")
    runs = ("AutoFL_GPT35_R1","AutoFL_GPT35_R5","AutoFL_GPT4_R1","AutoFL_GPT4_R2",
            "AutoFL_LLMTest_R5","SoapFL","MemFL")
    panels = {}
    for n,selector,extra in ((347,None,()),(252,"AutoFL_GPT4_R2",runs),
                             (177,"LLM4FL",("SoapFL","LLM4FL"))):
        group = [dict(TRACE=r["TRACE"],**r["baselines"]) for r in rows
                 if selector is None or selector in r["baselines"]]
        if len(group)!=n:
            raise ValueError(f"Unexpected panel size for {selector}")
        panels[str(n)] = {key:summarize(group,key) for key in (*common,*extra,"TRACE")}
    return panels


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    flags = cli.add_mutually_exclusive_group()
    flags.add_argument("--check", action="store_true", help="check the archived rankings and the current case rosters")
    flags.add_argument("--main-table", action="store_true", help="report all three main comparisons")
    flags.add_argument("--generalization", action="store_true", help="report the 186 additional bugs")
    args = cli.parse_args()
    rows,other = current_rows()
    if args.check:
        main_table(rows)
        print(f"Checked {len(rows)} main cases and {len(other)} generalization cases.")
        return
    if args.main_table:
        print(json.dumps(main_table(rows),indent=2))
        return
    if args.generalization:
        print(json.dumps({k:summarize(other,k) for k in ("Pointwise","TRACE")},indent=2))
        return
    metrics = {a: summarize(rows, a) for a in ("TRACE","Pointwise",*ARMS)}
    comparisons = {}
    for baseline in sorted({m for r in rows for m in r["baselines"]}):
        paired_rows = [{**r, "rival": r["baselines"][baseline]} for r in rows if baseline in r["baselines"]]
        comparisons[baseline] = dict(trace=summarize(paired_rows, "TRACE"),
                                     baseline=summarize(paired_rows, "rival"),
                                     paired=paired(paired_rows, "TRACE", "rival"))
    print(json.dumps(dict(trace=metrics, comparisons=comparisons), indent=2))


if __name__ == "__main__":
    main()
