.PHONY: install ingest query eval test lint format ui

install:
	pip install -e ".[dev]"

# NFR-02: single documented command to run the pipeline end-to-end on committed sample data
ingest:
	python -m brokerage_assistant.cli ingest

query:
	python -m brokerage_assistant.cli query "$(Q)"

# NFR-02: single documented command to run the eval harness end-to-end;
# override MODEL/JUDGE to compare a different pair of Gemini models.
eval:
	python eval/run_eval.py --model $(or $(MODEL),gemini-3.5-flash-lite) --judge $(or $(JUDGE),gemini-3.1-flash-lite)

# Manual-testing chat UI (requires the `ui` extra: pip install -e ".[ui]").
ui:
	streamlit run app/streamlit_app.py

test:
	pytest

lint:
	ruff check src tests

format:
	black src tests
