.PHONY: setup run test test-cov lint format migrate migrate-down deploy build docker-run clean

setup:
	./scripts/setup.sh

run:
	./scripts/run.sh

test:
	pytest -v

test-cov:
	pytest --cov=app --cov-report=term-missing

lint:
	ruff check app tests
	black --check app tests

format:
	ruff check --fix app tests
	black app tests

migrate:
	alembic upgrade head

migrate-down:
	alembic downgrade -1

migration:
	alembic revision --autogenerate -m "$(name)"

build:
	docker build -f Dockerfile -t llm-guard-api:local ..

docker-run: build
	docker run --rm -p 8000:8000 --env-file .env llm-guard-api:local

deploy:
	cd .. && flyctl deploy . --config backend/fly.toml --dockerfile backend/Dockerfile --remote-only --strategy rolling

logs:
	flyctl logs

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .pytest_cache .coverage
