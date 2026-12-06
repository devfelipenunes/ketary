"""Read-only receipt for the already-completed first job; no submission path."""
import json, math
from pathlib import Path
from pilot import service
JOB_ID="dc9k1ig6hquc73a66vk0"

def main():
    try:
        job=service().job(JOB_ID)
        status=str(job.status())
        seconds=float(job.usage(partial=False))
        if not math.isfinite(seconds) or seconds<0:
            raise ValueError("Invalid usage")
        # Zero may mean the accounting record is not finalized; do not
        # equate this with free execution. Do not dump raw account metadata.
        Path("qpu-usage.json").write_text(json.dumps({"job_id":JOB_ID,"status":status,
            "reported_seconds":seconds,"zero_may_be_pending":seconds==0,
            "physical_jobs_submitted":0},indent=2))
        print("IBM job usage seconds:",seconds)
    except Exception as exc:
        print("Usage read failed:",type(exc).__name__)
        return 1
    return 0
if __name__=="__main__": raise SystemExit(main())
