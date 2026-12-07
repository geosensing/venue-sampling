.PHONY: proposal
proposal:
	cd ms && latexmk -xelatex -Werror -interaction=nonstopmode -halt-on-error proposal.tex
