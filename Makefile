PY := .venv/bin/python
.PHONY: setup test gen calibrate demo impact export deck api console tick

setup:
	python3.11 -m venv .venv
	.venv/bin/pip install -q -r requirements.txt

test:
	$(PY) -m pytest -q

gen:
	$(PY) -m sim.generate --seed 42 --weeks 8 --out data/events.jsonl

calibrate: gen
	$(PY) -m sim.calibrate

demo:
	bash scripts/demo.sh

impact:
	$(PY) -m sim.run_experiment

deck:
	$(PY) -m scripts.build_deck

export:
	$(PY) -m scripts.export_zip

# Real use: run `make api` and `make console`, and run `make tick` every hour from cron.
api:
	$(PY) -m uvicorn gtm.api:create_app --factory --port 8000

console:
	PYTHONPATH=. .venv/bin/streamlit run console/app.py

tick:
	@$(PY) -m scripts.tick
