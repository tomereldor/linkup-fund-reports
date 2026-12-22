# Search-API eval harness. Python 3.11+ (venv in .venv).
PY      ?= .venv/bin/python
PROVIDERS ?= all
RUN_DATE  ?= $(shell date +%F)
RUN_DIR   ?= runs/$(RUN_DATE)
LIMIT     ?=
ARGS      ?=

.PHONY: venv test dry-run smoke eval latency report clean-dry

venv:
	python3.12 -m venv .venv || python3 -m venv .venv
	$(PY) -m pip install -r requirements.txt || \
	  $(PY) -m pip install --cert /etc/ssl/cert.pem --use-deprecated=legacy-certs -r requirements.txt

test:
	$(PY) -m pytest -q

# Every arm with its vendor call, answerer and judge faked. No keys, no network, no cost.
dry-run:
	$(PY) scripts/run_eval.py --dry-run --force --providers all,mocks --run-date $(RUN_DATE) --run-dir runs/dry-run-$(RUN_DATE)
	$(PY) scripts/run_eval.py --dry-run --force --latency --providers all,mocks --run-date $(RUN_DATE) --run-dir runs/dry-run-$(RUN_DATE)
	$(PY) scripts/report.py --run-dir runs/dry-run-$(RUN_DATE) --out runs/dry-run-$(RUN_DATE)/report
	@echo "open runs/dry-run-$(RUN_DATE)/report/results.html"

# 2 real queries per provider, mock answerer/judge: checks every request/response shape for cents.
smoke:
	$(PY) scripts/run_eval.py --providers $(PROVIDERS) --limit 2 --mock-llm --run-dir runs/smoke-$(RUN_DATE) -v $(ARGS)
	$(PY) -c "import json,sys;[print(r['provider'],r['query_id'],r['grade'],r['n_results'],(r['error'] or '')[:160]) for r in map(json.loads,open('runs/smoke-$(RUN_DATE)/records.jsonl'))]"

# Real run. PROVIDERS = A | B | all | comma list (e.g. linkup-standard,serper). Cached: reruns are free.
eval:
	$(PY) scripts/run_eval.py --providers $(PROVIDERS) --run-date $(RUN_DATE) --run-dir $(RUN_DIR) $(if $(LIMIT),--limit $(LIMIT)) $(ARGS)
	$(PY) scripts/report.py --run-dir $(RUN_DIR) --out reports

# Vendor calls one at a time, no answerer or judge. PAID: repeats every retrieval call. Run after `make eval`.
latency:
	$(PY) scripts/run_eval.py --latency --providers $(PROVIDERS) --run-date $(RUN_DATE) --run-dir $(RUN_DIR) $(if $(LIMIT),--limit $(LIMIT)) $(ARGS)

report:
	$(PY) scripts/report.py --run-dir $(RUN_DIR) --out reports

clean-dry:
	rm -rf runs/dry-run-* runs/smoke-*
