"""Manual classroom experiment: exact load balancing, synthetic inputs only."""
from copy import deepcopy
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "examples" / "two-machine-balance-review"))
from agent import POLICY, assess, load_snapshot

def main():
    result = assess(load_snapshot(), POLICY, "2026-12-04T12:30:30Z")
    print("makespan_s:", result["makespan_s"])
    print("lower_bound_s:", result["lower_bound_s"])
    print("partitions:", result["enumerated_partitions"])
    for machine in result["assignments"]:
        ids = ",".join(job["job_id"] for job in machine["schedule"])
        print(f'{machine["machine_id"]}: {ids} load={machine["load_s"]}')
    snapshot = deepcopy(load_snapshot())
    snapshot["jobs"] = [{"job_id": f"J{i}", "duration_s": 2} for i in range(3)]
    result = assess(snapshot, POLICY, "2026-12-04T12:30:30Z")
    print(f'three_equal: makespan={result["makespan_s"]} lower={result["lower_bound_s"]} gap={result["gap_to_lower_bound_s"]} optimal={result["optimal_within_model"]}')

if __name__ == "__main__":
    main()
