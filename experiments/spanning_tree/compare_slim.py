"""Compare the walls (grid edges with swaps) of two `mars-cli run --slim` / `--trees` state files.

    python3 compare_slim.py vineyards.bin trees.bin [dims, default 1]
"""
import sys
from mp import unpack

def walls(path, dim):
    swaps = unpack(open(path, "rb").read())[0][dim]
    return {tuple(sorted((a[0], b[0]))) for a, b, s in swaps if s}

a, b = sys.argv[1:3]
for dim in map(int, sys.argv[3] if len(sys.argv) > 3 else "1"):
    wa, wb = walls(a, dim), walls(b, dim)
    print(f"dim {dim}: {len(wa)} vs {len(wb)} walls, identical: {wa == wb}; "
          f"only first {len(wa - wb)}, only second {len(wb - wa)}")
    sys.exit(wa != wb)
