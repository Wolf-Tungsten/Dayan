DAYAN := $(abspath ../..)
RTL := $(DAYAN)/generated/Rvtsoc-VerifRvtsocConfig
FIR := $(RTL)-firrtl/Rvtsoc.fir
OUT ?= $(DAYAN)/out/bench
GRHSIM ?= grhsim
THREADS ?= 16
VOBJ := $(OUT)/verilator-$(THREADS)
INPUT ?= firrtl
ifeq ($(filter firrtl sv,$(INPUT)),)
$(error INPUT must be firrtl or sv)
endif
GOBJ := $(OUT)/grhsim-$(THREADS)$(if $(filter sv,$(INPUT)),-sv)
COMMON := --top-module Rvtsoc --threads $(THREADS) -I$(RTL) -f $(OUT)/rtl.f
FLAGS := -std=c++20 -O3 -march=native -pthread
GRHSIM_SCHED ?= $(if $(filter firrtl,$(INPUT)),-mllvm -pre-RA-sched=fast)
export TMPDIR := $(OUT)/tmp

.PHONY: deps rtl firrtl vgen ggen vbuild gbuild vrun grun verilator grhsim
deps:
	mkdir -p $(TMPDIR)
	$(DAYAN)/scripts/update-submodules.py --rtl-only

rtl firrtl: deps
	$(MAKE) -C $(DAYAN) verilog VERILOG_TOP=Rvtsoc CONFIG=VerifRvtsocConfig MILL='./mill --no-server' JAVA_OPTS="$(JAVA_OPTS) -Dfirrtl=$(if $(filter firrtl,$@),true,false)"

verilator: rtl
	$(MAKE) vgen
	$(MAKE) vbuild
	$(MAKE) vrun

grhsim: $(if $(filter sv,$(INPUT)),rtl,firrtl)
	$(MAKE) ggen
	$(MAKE) gbuild
	$(MAKE) grun

$(OUT)/rtl.f: $(RTL)/filelist.f $(RTL)/dayan_fast_eru.sv $(RTL)/plusarg_reader.v $(RTL)/ClockGate.sv Makefile prepare.py
	mkdir -p $(TMPDIR)
	python3 prepare.py $< $(OUT) > $@.tmp
	mv $@.tmp $@

vgen: $(OUT)/rtl.f
	verilator --cc $(COMMON) --Mdir $(VOBJ) --timescale 1ns/1ps -Wno-fatal \
		--max-num-width 1048576 -O3 --x-assign fast --x-initial fast \
		--output-split 10000 --output-split-cfuncs 100 --compiler clang \
		-CFLAGS "$(FLAGS)" --exe $(CURDIR)/bench.cpp -o sim

ifeq ($(INPUT),sv)
ggen: $(OUT)/rtl.f
	$(GRHSIM) --cc $(COMMON) --Mdir $(GOBJ)
else
ggen: $(FIR)
	mkdir -p $(TMPDIR)
	python3 prepare.py $< > $(OUT)/Rvtsoc.fir
	$(GRHSIM) --cc --threads $(THREADS) --top-module Rvtsoc --Mdir $(GOBJ) $(OUT)/Rvtsoc.fir
endif

vbuild:
	$(MAKE) -C $(VOBJ) -f VRvtsoc.mk CXX=clang++ LINK=clang++

gbuild:
	$(MAKE) -C $(GOBJ) -f $(CURDIR)/wide.mk CXX=clang++ CXXFLAGS="$(FLAGS) -Wno-psabi" GRHSIM_SCHED="$(GRHSIM_SCHED)"
	clang++ $(FLAGS) -DGRHSIM $(if $(filter firrtl,$(INPUT)),-DFIRRTL) -I$(GOBJ) bench.cpp $(GOBJ)/libgrhsim_Rvtsoc.a -o $(GOBJ)/sim

$(OUT)/mat.bin: mat.cpp workload.h $(addprefix $(DAYAN)/deps/dayan-base/device_tests/instr_enc/,tx_base_enc.h tx_mat_enc.h)
	mkdir -p $(TMPDIR)
	clang++ --target=riscv64-unknown-elf -fuse-ld=lld -march=rv64im_zicsr -mabi=lp64 -O2 -ffreestanding -nostdlib \
		-I$(DAYAN)/deps/dayan-base/device_tests/instr_enc -Wl,-Ttext=0x80000000,--oformat=binary $< -o $@

vrun: $(OUT)/mat.bin
	$(VOBJ)/sim $<

grun: $(OUT)/mat.bin
	$(GOBJ)/sim $<
