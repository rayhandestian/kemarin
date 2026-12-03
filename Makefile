# Recompute every number, redraw the figures, refill the README, run the checks.
all: results figures readme test

results:
	python3 analysis/a.py > /dev/null 2>&1
	python3 analysis/a2.py > /dev/null 2>&1
	python3 analysis/b.py > /dev/null

figures: results
	python3 analysis/figures.py > /dev/null

readme: results
	python3 analysis/readme.py
	python3 analysis/page.py

test:
	python3 -m pytest -q tests

.PHONY: all results figures readme test
