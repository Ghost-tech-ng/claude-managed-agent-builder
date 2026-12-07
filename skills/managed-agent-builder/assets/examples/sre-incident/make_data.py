"""Generate deterministic mock incident data (logs, metrics, deploys, diffs). Run once: python make_data.py"""
import json, random
from pathlib import Path

random.seed(7)
out = Path(__file__).parent / "example_data"
(out / "diffs").mkdir(parents=True, exist_ok=True)

# --- deploys: the 02:14 deploy by alice is the culprit ---
deploys = [
    {"sha": "a1b2c3d", "time": "2026-09-23T14:02:00Z", "author": "bob",   "message": "Bump logging library to 4.2.1", "service": "orders-api"},
    {"sha": "e4f5a6b", "time": "2026-09-24T02:14:00Z", "author": "alice", "message": "Refactor order summary builder", "service": "orders-api"},
    {"sha": "c7d8e9f", "time": "2026-09-24T02:31:00Z", "author": "carol", "message": "Update README", "service": "docs"},
]
(out / "deploys.json").write_text(json.dumps(deploys, indent=2))

(out / "diffs" / "e4f5a6b.diff").write_text('''--- a/orders/summary.py
+++ b/orders/summary.py
@@ -18,12 +18,16 @@ def build_order_summary(order_ids):
-    rows = db.query("SELECT id, total, customer_id FROM orders WHERE id = ANY(%s)", (order_ids,))
-    return [to_summary(r) for r in rows]
+    summaries = []
+    for oid in order_ids:
+        # refactor: fetch each order + its line items individually for "clarity"
+        order = db.query_one("SELECT id, total, customer_id FROM orders WHERE id = %s", (oid,))
+        items = db.query("SELECT sku, qty FROM line_items WHERE order_id = %s", (oid,))
+        summaries.append(to_summary(order, items))
+    return summaries
''')
(out / "diffs" / "a1b2c3d.diff").write_text("--- a/requirements.txt\n+++ b/requirements.txt\n-logger==4.2.0\n+logger==4.2.1\n")
(out / "diffs" / "c7d8e9f.diff").write_text("--- a/README.md\n+++ b/README.md\n+Added local setup notes.\n")

# --- metrics: minute resolution 01:30 -> 03:00 ---
def series(baseline, spike, jitter):
    vals = []
    for m in range(0, 91):   # 01:30 .. 03:00
        t = f"2026-09-24T{(1 + (30 + m) // 60):02d}:{(30 + m) % 60:02d}:00Z"
        after = m >= 45      # deploy lands at 02:15 effective
        ramp = min(1.0, max(0.0, (m - 45) / 10))
        v = baseline + (spike - baseline) * ramp if after else baseline
        vals.append({"t": t, "v": round(v + random.uniform(-jitter, jitter), 2)})
    return vals

metrics = {
    "p99_latency_ms": series(180, 1850, 12),
    "error_rate_pct": series(0.2, 6.8, 0.05),
    "db_pool_in_use": series(14, 50, 1),          # pool max = 50
    "cpu_pct": series(38, 41, 2),                 # red herring: CPU is fine
    "memory_pct": series(61, 62, 1),              # red herring: memory is fine
}
(out / "metrics.json").write_text(json.dumps(metrics))

# --- logs: ~700 lines, normal until 02:15 then pool exhaustion ---
lines = []
for i in range(0, 5400, 8):
    ts = 5400 + i
    h, m, s = 1 + ts // 3600, (ts % 3600) // 60, ts % 60
    stamp = f"2026-09-24T{h:02d}:{m:02d}:{s:02d}Z"
    if ts < 8100:  # before 02:15
        lines.append(f"{stamp} INFO  orders-api GET /orders/summary 200 {random.randint(90, 240)}ms")
    else:
        r = random.random()
        if r < 0.55:
            lines.append(f"{stamp} ERROR orders-api GET /orders/summary 500 {random.randint(1800, 5000)}ms "
                         f"PoolTimeoutError: could not acquire connection within 2000ms (pool=50/50, waiting={random.randint(20, 90)})")
        elif r < 0.75:
            lines.append(f"{stamp} WARN  orders-api slow query: SELECT sku, qty FROM line_items WHERE order_id = $1 "
                         f"executed {random.randint(180, 900)} times in one request")
        else:
            lines.append(f"{stamp} INFO  orders-api GET /orders/summary 200 {random.randint(1400, 2600)}ms")
(out / "app.log").write_text("\n".join(lines) + "\n")
print("wrote", [p.name for p in out.iterdir()], "| log lines:", len(lines))
