.DEFAULT_GOAL := help

FAUSTRS ?= faust-rs
FAUSTPROBE ?= faustprobe
FAUST ?= faust
PYTHON ?= python3
NODE ?= node
CMAKE ?= cmake
WASMOPT ?= wasm-opt -O3 -imcbs 100000000 --enable-bulk-memory --enable-nontrapping-float-to-int --enable-sign-ext
PORT ?= 8098
JOBS ?= 6
# The folders of faust that have faust/gui/UI.h, faust/gui/meta.h and faust/dsp/dsp.h
FAUST_INC_DIR ?= $(shell $(FAUST) --includedir)
FAUST_ARCH_DIR ?= $(shell $(FAUST) --archdir)
# A checkout of DSP-Ports-JSFX at the commit of reference/UPSTREAM_COMMIT, for parity
DSPPORTS ?= build/forklift-jsfx

PAGES = tine cabinet
LIBS = dsp/forklift.lib dsp/forklifttables.lib
CPP = $(FAUSTRS) -lang cpp -double -i --timeout 0 -A "$(FAUST_ARCH_DIR)" -I "$(FAUST_INC_DIR)" -I dsp -a plugin/faust-class.cpp

.PHONY: help check check-lib lib-doc diagrams check-robust tables cpp web web-serve web-test iplug2 plugin plugin-test
.DELETE_ON_ERROR:

help:
	@printf '%s\n' \
	  'Faust Forklift: a tine electric piano of the 1970s, the Faust port of Fork Lift (JSFX) and Frodhes' '' \
	  '  make check         The version, every program of dsp/ compiled, the library (check-lib)' \
	  '  make check-lib     dsp/forklift.lib: every public function documented, its Usage, Example and Test compiled and run' \
	  '  make lib-doc       Rewrite docs/forklift.md and tests/forklift_tests.dsp from the documentation of the library' \
	  '  make diagrams      Draw docs/images/forklift-*.svg' \
	  '  make check-robust  faustcheck: extremes, jumps, reinit, sr, precision, pitch, clicks, long (faustcheck.json)' \
	  '  make parity        The programs, the page and the plugin against the JSFX, sample by sample (needs numpy)' \
	  '  make web           Compile the programs of the page to web/wasm (committed)' \
	  '  make web-serve     Serve the page on http://127.0.0.1:$(PORT)/web/' \
	  '  make web-test      Play the demo of the page without a browser' \
	  '  make cpp           Write the C++ of the programs to generated/' \
	  '  make iplug2        Download iPlug2 and the VST3 and CLAP SDKs to build/iPlug2, at pinned versions' \
	  '  make plugin        Build the plugin: build/plugin/out/FaustForklift.{app,vst3,clap,component}' \
	  '  make plugin-test   Load the CLAP and play it as a host does (macOS)' \
	  '  make tables        Rewrite dsp/forklifttables.lib from the tables of the JSFX' '' \
	  'DSPPORTS=DIR for parity and tables: a checkout of DSP-Ports-JSFX (default: downloaded to build/forklift-jsfx).' \
	  'Needs faust-rs 0.10 (the library uses ondemand), the Faust libraries 2.89, faustprobe, Node 18; for make web wasm-opt (binaryen); for make cpp the headers of' \
	  'faust; for the plugin CMake and a C++20 compiler; for check-robust: python3 -m pip install faustcheck'

check:
	$(PYTHON) scripts/version.py
	ls dsp/*.dsp | xargs -P 4 -I{} $(FAUSTRS) --timeout 0 -double -I dsp {} -o /dev/null
	$(MAKE) check-lib

check-lib:
	FAUSTRS="$(FAUSTRS)" FAUSTPROBE="$(FAUSTPROBE)" FAUST="$(FAUST)" $(PYTHON) scripts/check_lib.py

lib-doc:
	FAUSTRS="$(FAUSTRS)" FAUSTPROBE="$(FAUSTPROBE)" FAUST="$(FAUST)" $(PYTHON) scripts/check_lib.py --write

diagrams:
	$(PYTHON) scripts/gen_diagrams.py

check-robust:
	scripts/check.sh 3

tables: | $(DSPPORTS)
	$(PYTHON) scripts/gen_tables.py "$(DSPPORTS)/Plugin Ports/Dependencies/ForkLift/forklift_tables.txt" > build/forklifttables.lib
	mv build/forklifttables.lib dsp/forklifttables.lib

# ---- C++
cpp: $(PAGES:%=generated/%_dsp.h)

generated/%_dsp.h: dsp/%.dsp $(LIBS) plugin/faust-class.cpp
	@mkdir -p generated
	$(CPP) -cn $*_dsp $< -o $@

# ---- Web. The tables are constants: they are once, not twice, in the memory of each of the 88 tines.
web: $(PAGES:%=web/wasm/%.wasm)

web/wasm/%.wasm: dsp/%.dsp $(LIBS)
	@mkdir -p build web/wasm
	$(FAUSTRS) -lang wasm -double --timeout 0 --table-init const -I dsp $< -o build/$*.wasm
	$(WASMOPT) build/$*.wasm -o $@
	cp build/$*.json web/wasm/$*.json

web-serve:
	$(PYTHON) scripts/web_serve.py $(PORT)

web-test:
	$(NODE) tests/web_demo.mjs

# ---- Plugin
iplug2:
	scripts/fetch_iplug2.sh

plugin: cpp
	$(CMAKE) -S plugin -B build/plugin -DCMAKE_BUILD_TYPE=Release -DFAUST_INCLUDE_DIR="$(FAUST_INC_DIR)"
	$(CMAKE) --build build/plugin --config Release --parallel $(JOBS)

plugin-test:
	$(CXX) -std=c++20 -O1 -I build/iPlug2/Dependencies/IPlug/CLAP_SDK/include tests/clap_host.cpp -o build/clap_host
	build/clap_host build/plugin/out/FaustForklift.clap/Contents/MacOS/FaustForklift "$(CURDIR)/build/plugin/out/FaustForklift.clap"

include tests/parity.mk
