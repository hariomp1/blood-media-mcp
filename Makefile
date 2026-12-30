.PHONY: setup api-map check test lint build clean smoke

BLOOD ?= blood
PYTHON ?= python3

setup:
	./scripts/setup-and-verify.sh

api-map:
	$(BLOOD) map 'mcp.*' --docs > .local-api-refs.txt
	printf '\n--- std.sys.Process ---\n' >> .local-api-refs.txt
	$(BLOOD) map 'std.sys.Process.*' --docs >> .local-api-refs.txt
	@echo "Wrote API signatures to .local-api-refs.txt"

check:
	$(BLOOD) check

test:
	$(BLOOD) test

lint:
	$(BLOOD) lint

build:
	$(BLOOD) build --release

smoke:
	$(PYTHON) scripts/smoke_test_mcp.py --bin $(BIN)

clean:
	rm -f .local-api-refs.txt
	rm -rf tmp_out
