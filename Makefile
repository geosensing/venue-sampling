.PHONY: test docs example ci-docker
test:
	uv run --frozen pytest

docs:
	uv run --frozen --group docs sphinx-build -W -b html docs docs/_build/html

example:
	uv run --frozen venue-sampling coverage examples/delhi-branches/study/roster.json --platform youtube --table

ci-docker:
	git ls-files -co --exclude-standard -z | COPYFILE_DISABLE=1 tar --format=ustar -cf - --null -T - | docker run --rm -i -w /work python:3.13-slim sh -ec 'tar -xf -; apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -qy --no-install-recommends git libatomic1 >/dev/null; pip install -q uv; uv sync --frozen --all-groups; uv run ruff check .; uv run ruff format --check .; uv run pyright; uv run pytest; uv run sphinx-build -W -b html docs /tmp/html; uv build'
