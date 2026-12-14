.PHONY: demo test serve grafico assets check

demo:
	./bin/ara461 demo

test:
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v

serve:
	./bin/ara461 serve

grafico:
	./bin/ara461 grafico

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara461 grafico /tmp/ara461-grafico.svg
	diff assets/grafico.svg /tmp/ara461-grafico.svg
