PYTHON := backend/.venv/bin/python
PIP := backend/.venv/bin/pip

.PHONY: instalar dev testar docker limpar

instalar:
	python3 -m venv backend/.venv
	$(PIP) install --upgrade pip
	$(PIP) install -r backend/requirements-dev.txt

dev:
	backend/.venv/bin/uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload

testar:
	cd backend && .venv/bin/python -m pytest -q

docker:
	docker compose up --build

limpar:
	rm -rf backend/.venv backend/.pytest_cache data
	find . -name "__pycache__" -type d -prune -exec rm -rf {} +
