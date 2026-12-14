.PHONY: bootstrap generate-data up down seed test evaluate benchmark evidence lint typecheck

PYTHON ?= python

bootstrap:
	$(PYTHON) -m pip install -e ".[dev]"

generate-data:
	$(PYTHON) scripts/generate_synthetic_data.py

up:
	docker compose up -d --build

down:
	docker compose down -v

seed:
	$(PYTHON) scripts/seed_database.py

test:
	$(PYTHON) -m pytest tests/ --cov=src/banking_ai --cov-report=term-missing

evaluate:
	$(PYTHON) scripts/run_evaluations.py

benchmark:
	$(PYTHON) benchmarks/retrieval/run_retrieval_benchmark.py

evidence:
	$(PYTHON) scripts/generate_evidence_report.py

lint:
	ruff check src apps tests scripts

typecheck:
	mypy src apps
