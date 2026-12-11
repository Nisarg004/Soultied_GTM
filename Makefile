PY := .venv/bin/python
.PHONY: setup test gen calibrate demo impact export deck api console tick doorway brief prototype invite-kit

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

# The partner's invite pages (out/doorways/) and how fast an A/B test of them would answer (out/doorway.json).
doorway:
	PYTHONPATH=. $(PY) -m doorway.build
	PYTHONPATH=. $(PY) -m sim.doorway_experiment

# The founder's Monday brief (out/monday_brief.html)
brief:
	PYTHONPATH=. $(PY) -m gtm.brief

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

# A clickable mock of soultied.app with the GTM machine shown beside each step (needs the demo run once).
prototype:
	PYTHONPATH=. $(PY) -m prototype.build
	@echo "Open http://127.0.0.1:8520"
	$(PY) -m http.server 8520 --bind 127.0.0.1 --directory prototype

# The WhatsApp invite kit for the demo couples: out/invite_kit/<place>/ (clip, stickers, cards, page)
invite-kit:
	PYTHONPATH=. $(PY) -m invite_kit.build
