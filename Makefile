PYTHON := $(shell if [ -x .venv/bin/python ]; then echo .venv/bin/python; else echo python3; fi)

.PHONY: all download inspect clean_data indicators charts web

all:
	$(PYTHON) run.py

download:
	$(PYTHON) src/01_download.py

inspect:
	$(PYTHON) src/01b_inspect.py

clean_data:
	$(PYTHON) src/02_clean.py

indicators:
	$(PYTHON) src/03_indicators.py

charts:
	$(PYTHON) src/04_charts.py

web:
	$(PYTHON) src/05_web.py
