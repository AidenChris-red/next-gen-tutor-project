PYTHON ?= python
RUFF ?= ruff
CHECK_PATHS := api ngt checks test_hosted.py test_product.py test_review.py test_exam.py test_accuracy.py test_engine.py test_practical.py package_skill.py

.PHONY: check lint test verify-skill web

check: lint test verify-skill

lint:
	$(RUFF) check $(CHECK_PATHS)
	$(RUFF) format --check $(CHECK_PATHS)

test:
	$(PYTHON) -m unittest discover -v

verify-skill:
	$(PYTHON) package_skill.py --check

web:
	$(PYTHON) -m ngt web

.PHONY: browser-check
browser-check:
	$(PYTHON) -m checks.browser --serve
