PY := .venv/bin/python
.PHONY: setup test gen calibrate demo impact export deck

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
