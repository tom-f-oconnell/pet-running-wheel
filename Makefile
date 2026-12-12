# make              set up the toolchain if needed, then build everything into out/
# make ARGS="--set roller.diameter=72 --no-previews"
# make docs         build and copy the pictures into docs/ (for the README)
# make test         run the test suite (a few minutes)
# make clean        delete the generated files

PY   := venv/bin/python
ARGS ?=

.PHONY: all build docs setup test test-fast clean

all: build

setup: venv/.ready

venv/.ready: requirements.txt setup.sh
	./setup.sh
	touch $@

build: setup
	$(PY) -m wheel.build $(ARGS)

docs: setup
	$(PY) -m wheel.build --docs $(ARGS)

test: setup
	$(PY) -m pytest

test-fast: setup
	$(PY) -m pytest -m "not slow"

clean:
	rm -rf out
