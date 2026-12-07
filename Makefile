.PHONY: proposal
proposal:
	cd ms && latexmk -xelatex -Werror -interaction=nonstopmode -halt-on-error proposal.tex

.PHONY: test ci-docker
test:
	python -m unittest discover -s tests -v

ci-docker:
	tar -cf - pyproject.toml src tests examples | docker run --rm -i -w /tmp/project python:3.11-slim sh -c 'tar -xf - && pip install -q . black isort flake8 && black --check src tests && isort --check-only src tests && flake8 src tests && python -m unittest discover -s tests -v'

.PHONY: example
example:
	venue-sampling draw examples/paharganj/archive.json examples/paharganj/review.json --seed 2025 --count 1
