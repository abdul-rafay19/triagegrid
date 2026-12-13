"""Agreement between two label files: python compare_labels.py a.csv b.csv"""
import csv
import sys


def read(path):
    # The first label recorded for each case.
    labels = {}
    with open(path) as f:
        for row in csv.DictReader(f):
            labels.setdefault(row["case_id"], row["level"])
    return labels


a, b = read(sys.argv[1]), read(sys.argv[2])
shared = [k for k in a if k in b and "FAILED" not in (a[k], b[k])]
if not shared:
    sys.exit("No comparable cases")
same = sum(a[k] == b[k] for k in shared)
print(f"compared {len(shared)} cases, agreement {same}/{len(shared)} = {same / len(shared):.1%}")
for k in shared:
    if a[k] != b[k]:
        print(f"  case {k}: {a[k]} vs {b[k]}")
