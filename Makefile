VENV ?= .venv
VENV_PY = $(VENV)/$(if $(filter Windows_NT,$(OS)),Scripts/python.exe,bin/python)
PY ?= $(if $(wildcard $(VENV_PY)),$(VENV_PY),python3)
UV := $(shell command -v uv 2>/dev/null)
RUN = PYTHONPATH=src $(PY) -m arm_tax_major

.PHONY: help install notebooks all catalog fetch build final-build translate translate-local enrich-karg enrich-karg-pilot register snapshot reference docs qc lint test release-pack clean

help:
	@echo "make install   create $(VENV) and install the package with notebook dependencies"
	@echo "make notebooks start JupyterLab in docs/"
	@echo "make all       catalog -> fetch -> build -> enrich-karg -> translate -> build -> docs"
	@echo "make catalog   collect SRC pages and source manifests"
	@echo "make fetch     download every catalogued source workbook and document"
	@echo "make build     rebuild data/arm_tax_major.duckdb from local raw data"
	@echo "make translate update the persistent hy/en/ru translation memory"
	@echo "make translate-local refresh rule-based translations; the optional local NLLB model fills the rest"
	@echo "make enrich-karg collect source-backed EN/RU names and NACE codes from Karg"
	@echo "make register  read official names and licence lists for the largest taxpayers (State Register, Central Bank)"
	@echo "make snapshot  copy the records of those taxpayers from a register snapshot: make snapshot SNAPSHOT=path/to/eregister.parquet"
	@echo "make reference refresh the generated names and sectors in data/reference from those registers"
	@echo "make docs      generate inventories and the data dictionary"
	@echo "make qc        run database quality checks"
	@echo "make lint      run ruff"
	@echo "make test      run the unit tests and the checks of the built database"
	@echo "make release-pack build and verify the compressed database and raw-source ZIP"

install:
ifdef UV
	$(UV) venv --allow-existing --python 3.12 $(VENV)
	$(UV) pip install --python $(VENV_PY) -e '.[dev,notebooks]'
else
	python3 -m venv $(VENV)
	$(VENV_PY) -m pip install -e '.[dev,notebooks]'
endif

notebooks:
	$(PY) -m jupyterlab docs

all: catalog fetch build enrich-karg translate final-build docs

catalog:
	$(RUN) catalog

fetch:
	$(RUN) fetch

build:
	$(RUN) build

final-build:
	$(RUN) build

translate:
	$(RUN) translate

translate-local:
	$(RUN) translate-local --model-dir data/models/nllb

enrich-karg:
	$(RUN) enrich-karg

enrich-karg-pilot:
	$(RUN) enrich-karg --limit 12 --rate 2 --workers 2

register:
	$(RUN) register

snapshot:
	$(RUN) snapshot --path "$(SNAPSHOT)"

reference:
	$(RUN) reference

docs:
	$(RUN) docs

qc:
	$(RUN) qc

lint:
	$(PY) -m ruff check src scripts tests

test:
	PYTHONPATH=src $(PY) -m unittest discover -s tests

release-pack:
	$(PY) scripts/package_release.py

clean:
	rm -f data/arm_tax_major.duckdb data/*.building.duckdb data/*.duckdb.wal
