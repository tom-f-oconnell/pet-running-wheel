# make              set up the toolchain if needed, then build everything into out/
#                   (only if params.toml, the code or ARGS changed since the last build)
# make ARGS="--set roller.diameter=72 --no-previews"
# make docs         build if needed and copy the pictures into docs/ (for the README)
# make test         run the test suite (about a minute)
# make clean        delete the generated files (the next make builds from scratch)

PY   := venv/bin/python
ARGS ?=

.PHONY: all build docs setup test test-fast clean

all: build

setup: venv/.ready

venv/.ready: requirements.txt setup.sh
	./setup.sh
	touch $@

# cad_build runs wheel.build only if the contents of these inputs, or ARGS,
# changed since the last build that succeeded (it fails if any check fails)
build: venv/.ready
	@$(PY) -m cad_build wheel.build --inputs params.toml requirements.txt wheel -- $(ARGS)

ifneq ($(filter docs,$(MAKECMDGOALS)),)
ifneq ($(filter --no-previews,$(ARGS)),)
$(error make docs copies the pictures, so ARGS cannot include --no-previews)
endif
endif

docs: build
	cp out/*.png docs/

test: setup
	$(PY) -m pytest

test-fast: setup
	$(PY) -m pytest -m "not slow"

clean:
	rm -rf out
