.PHONY: install lint types test cov schemas verify clean

PY ?= python

install:
	# الواجهة (`ui`) جزء من التسطيب: بلا PySide6 ملفات tests/test_ui_*
	# مش بتتجمع أصلًا (36 خطأ تجميع) — الاختبارات مش بايظة، هي مش متسطّبة.
	$(PY) -m pip install -e ".[dev,ui]"

lint:
	$(PY) -m ruff check src tests scripts
	$(PY) -m ruff format --check src tests scripts

# البوابة على خط الأساس مش على «صفر أخطاء»: الشجرة فيها دين أنواع معروف
# (`ci/mypy-baseline.txt`)، والبوابة بتفشل لما الدين يزيد مش لما يفضل زي ما هو.
types:
	$(PY) scripts/check_mypy_baseline.py

# test and cov install first on purpose. The suite compares our numbers against
# scipy, statsmodels and scikit-learn, and it draws its own PDF fixtures with
# reportlab and pillow. All of them are declared in the dev extra, but a target
# that only runs pytest leaves a fresh clone with eight collection errors instead
# of a verdict, which is what happened to the first person to build from nothing.
test: install
	$(PY) -m pytest -q

cov: install
	$(PY) -m pytest -q --cov=omni --cov-report=term-missing

schemas:
	$(PY) -m omni.schema_export

verify: lint types schemas test

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache .coverage htmlcov dist build
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
