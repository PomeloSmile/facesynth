PY ?= python

.PHONY: setup test lint format synth validate demo clean

setup:
	$(PY) -m pip install -e ".[dev]"

test:
	$(PY) -m pytest

lint:
	$(PY) -m ruff check apps/api scripts
	$(PY) -m ruff format --check apps/api scripts

format:
	$(PY) -m ruff format apps/api scripts
	$(PY) -m ruff check --fix apps/api scripts

synth:
	$(PY) -m facesynth synth --preset stub-mini --out data/stub-mini --seed 7

validate:
	$(PY) -m facesynth validate --manifest data/stub-mini/manifest.json

demo:
	$(PY) -m facesynth eval --manifest data/stub-mini/manifest.json --out artifacts/runs/demo --target-far 0.2 --bootstrap 500 --run-id stub-demo

clean:
	$(PY) -c "import shutil; [shutil.rmtree(p, ignore_errors=True) for p in ('data/stub-mini', 'artifacts/runs/demo', '.pytest_cache', '.ruff_cache')]"
