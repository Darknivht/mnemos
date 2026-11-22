import json
from pathlib import Path

with Path("../evaluation_report_google.json").open(encoding="utf-8") as f:
    r = json.load(f)
print("retrieval:", r["retrieval_quality"])
print(
    "model:",
    r["configuration"]["generation_model"],
    "| provider:",
    r["configuration"].get("model_provider"),
)
for sysname in ("mnemos", "baseline"):
    print("---", sysname)
    for c in r["per_case"][sysname]:
        print(
            f"{c['case_id']:18s} beh={int(c['behaviour_correct'])} ans={int(c['answer_correct'])} "
            f"attr={c['attribution_precision']:.2f} abst={int(c['abstained'])} "
            f"confl={int(c['conflict_reported'])} calls={c['model_calls']}"
        )
