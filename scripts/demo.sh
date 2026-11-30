#!/usr/bin/env bash
# Full offline demo. Uses its own database, so it never touches real data.
# Options: CHAOS_BAD_DRAFT=1  LLM_DOWN=1  SPEED=3600  NO_BROWSER=1
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
API_PORT=${API_PORT:-8000}
UI_PORT=${UI_PORT:-8501}
[ -x "$PY" ] || { echo "Run 'make setup' first."; exit 1; }

export GTM_DB=data/demo.db PYTHONPATH=. LLM_PROVIDER="${LLM_PROVIDER:-mock}"
export TEST_INBOX_ALLOWLIST="" # the demo never sends real email
for port in "$API_PORT" "$UI_PORT"; do
  if lsof -ti "tcp:$port" -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Port $port is in use. Stop whatever is using it, or set API_PORT / UI_PORT."; exit 1
  fi
done

pids=()
cleanup() { trap - EXIT INT TERM; [ ${#pids[@]} -gt 0 ] && kill "${pids[@]}" 2>/dev/null; wait 2>/dev/null || true; }
trap cleanup EXIT INT TERM

echo "1/4  Resetting the demo and generating synthetic couples (seed 42, chaos on)"
rm -f data/demo.db data/demo.db-wal data/demo.db-shm out/decisions.jsonl
rm -rf out/cards
$PY -m sim.generate --seed 42 --weeks 8 --out data/demo_clean.jsonl --no-demo
$PY -m sim.calibrate --events data/demo_clean.jsonl
$PY -m sim.generate --seed 42 --weeks 8 --out data/demo_events.jsonl --chaos
$PY -m scripts.load_profiles
[ -f out/impact.csv ] || { echo "     Running the impact simulation (first run only)"; $PY -m sim.run_experiment >/dev/null; }

echo "2/4  Starting the API"
$PY -m uvicorn gtm.api:create_app --factory --port "$API_PORT" --log-level warning & pids+=($!)
for _ in $(seq 1 60); do curl -sf "http://127.0.0.1:$API_PORT/health" >/dev/null 2>&1 && break; sleep 0.25; done
curl -sf "http://127.0.0.1:$API_PORT/health" >/dev/null || { echo "The API didn't start."; exit 1; }

echo "3/4  Starting the console"
.venv/bin/streamlit run console/app.py --server.port "$UI_PORT" --server.headless true >/dev/null & pids+=($!)
for _ in $(seq 1 60); do curl -sf "http://127.0.0.1:$UI_PORT/_stcore/health" >/dev/null 2>&1 && break; sleep 0.25; done

echo "4/4  Replaying events. Time pauses whenever a demo couple needs you"
[ "${NO_BROWSER:-0}" = "1" ] || (command -v open >/dev/null && open "http://127.0.0.1:$UI_PORT/Queue") || true
echo "     Console: http://127.0.0.1:$UI_PORT/Queue   (press Ctrl+C to stop)"
$PY -m gtm.replay --events data/demo_events.jsonl --api "http://127.0.0.1:$API_PORT" --speed "${SPEED:-3600}" & pids+=($!)
wait
