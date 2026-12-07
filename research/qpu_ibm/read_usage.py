"""Read-only first-job and active-instance accounting; no submission path."""
import json, math
from pathlib import Path
JOB_ID="dc9k1ig6hquc73a66vk0"
ALLOWED=("usage_consumed_seconds","usage_limit_seconds","usage_allocation_seconds","usage_remaining_seconds",
         "usage_consumed_ru","usage_limit_ru","usage_allocation_ru","usage_remaining_ru")
def filtered_usage(raw):
    if type(raw) is not dict: raise ValueError("Invalid instance usage response")
    out={}
    for key in ALLOWED:
        v=raw.get(key)
        if type(v) in (float,int) and math.isfinite(v) and v>=0:out[key]=v
    if type(raw.get("usage_limit_reached")) is bool:out["usage_limit_reached"]=raw["usage_limit_reached"]
    # No CRN, account identifier, plan identifier, tokens or raw payload.
    return out

def main():
    from pilot import service
    try:
        svc=service();job=svc.job(JOB_ID)
        seconds=float(job.usage(partial=False))
        if not math.isfinite(seconds) or seconds<0:raise ValueError("Invalid usage")
        data={"job_id":JOB_ID,"status":str(job.status()),"reported_seconds":seconds,
              "zero_may_be_pending":seconds==0,"physical_jobs_submitted":0}
        try:
            data["instance_usage"]=filtered_usage(svc.usage())
            data["instance_usage_available"]=bool(data["instance_usage"])
        except Exception as exc:
            data["instance_usage_available"]=False
            data["instance_usage_error_type"]=type(exc).__name__
        Path("qpu-usage.json").write_text(json.dumps(data,indent=2))
        print("IBM job usage seconds:",seconds)
        print("IBM instance usage:",json.dumps(data.get("instance_usage",{}),sort_keys=True))
        if not data["instance_usage_available"]:return 2
    except Exception as exc:
        print("Usage read failed:",type(exc).__name__)
        return 1
    return 0
if __name__=="__main__": raise SystemExit(main())
