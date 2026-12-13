# make              set up the toolchain if needed, then build everything into out/
#                   (only if params.toml, the code or ARGS changed since the last build)
# make ARGS="--set roller.diameter=72 --no-previews"
# make docs         build if needed and copy the pictures into docs/ (for the README)
# make test         run the test suite (about a minute)
# make clean        delete the generated files (the next make builds from scratch)

PY   := venv/bin/python
ARGS ?=
SRC  := params.toml $(wildcard wheel/*.py)

.PHONY: all build docs setup test test-fast clean FORCE

all: build

setup: venv/.ready

venv/.ready: requirements.txt setup.sh
	./setup.sh
	touch $@

build: out/.built
	@echo "out/ is up to date"

# touched only when the build succeeds (it fails if any check fails)
out/.built: $(SRC) out/.args venv/.ready
	$(PY) -m wheel.build $(ARGS)
	touch $@

# rewritten only when ARGS differ from the last build's, so that changing ARGS
# alone builds again
out/.args: FORCE
	@mkdir -p $(@D)
	@printf '%s\n' '$(ARGS)' | cmp -s - $@ || printf '%s\n' '$(ARGS)' > $@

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
