.PHONY: install ingest query eval test lint format ui

install:
	pip install -e ".[dev]"

# NFR-02: single documented command to run the pipeline end-to-end on committed sample data
ingest:
	python -m brokerage_assistant.cli ingest

query:
	python -m brokerage_assistant.cli query "$(Q)"

eval:
	python eval/run_eval.py

# Manual-testing chat UI, pulled forward from Phase 5 (see docs/PLAN.md).
ui:
	streamlit run app/streamlit_app.py

test:
	pytest

lint:
	ruff check src tests

format:
	black src tests
