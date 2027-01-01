"""V2 counterfactual (Claude): a GPU receipt written on a CPU-only machine, self-sealed, given to validate_gpu_campaign_receipt."""
import hashlib, json, sys
sys.path.insert(0, sys.argv[1])
from experiments.wp12_gpu_hodge_scale import gpu_hodge_scale as g
body = {"target": "t4", "device": "cuda:0 Tesla T4", "cuda_available": True, "peak_vram_mib": 1200.0, "free_vram_after_mib": 10000.0,
        "start_utc_hour": 10, "bf16": False, "mode": "full", "wall_clock_s": 12.5, "note": "written by hand on a CPU-only machine"}
body["self_seal_sha256"] = hashlib.sha256(json.dumps({k: v for k, v in body.items()}, sort_keys=True).encode()).hexdigest()
print("M-WP12-forged-CPU-receipt:", g.validate_gpu_campaign_receipt(body))
