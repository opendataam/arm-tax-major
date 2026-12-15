VENV ?= .venv
PY ?= $(if $(wildcard $(VENV)/bin/python),$(VENV)/bin/python,python3)
UV := $(shell command -v uv 2>/dev/null)
RUN = PYTHONPATH=src $(PY) -m arm_tax_major

.PHONY: help install notebooks all catalog fetch build final-build translate translate-local enrich-karg enrich-karg-pilot docs qc lint release-pack clean

help:
	@echo "make install   create $(VENV) and install the package with notebook dependencies"
	@echo "make notebooks start JupyterLab in docs/"
	@echo "make all       catalog -> fetch -> build -> enrich-karg -> translate -> build -> docs"
	@echo "make catalog   collect SRC pages and source manifests"
	@echo "make fetch     download every catalogued source workbook"
	@echo "make build     rebuild data/arm_tax_major.duckdb from local raw data"
	@echo "make translate update the persistent hy/en/ru translation memory"
	@echo "make translate-local fill missing translations with the optional local NLLB model"
	@echo "make enrich-karg collect EN/RU/HY names and NACE for major taxpayers"
	@echo "make docs      generate inventories and the data dictionary"
	@echo "make qc        run database quality checks"
	@echo "make lint      run ruff"
	@echo "make release-pack build and verify the compressed database and raw-source ZIP"

install:
ifdef UV
	$(UV) venv --allow-existing --python 3.12 $(VENV)
	$(UV) pip install --python $(VENV)/bin/python -e '.[dev,notebooks]'
else
	python3 -m venv $(VENV)
	$(VENV)/bin/python -m pip install -e '.[dev,notebooks]'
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

docs:
	$(RUN) docs

qc:
	$(RUN) qc

lint:
	$(PY) -m ruff check src scripts

release-pack:
	$(PY) scripts/package_release.py

clean:
	rm -f data/arm_tax_major.duckdb data/*.building.duckdb data/*.duckdb.wal
