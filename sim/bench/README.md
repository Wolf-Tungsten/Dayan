# Rvtsoc matrix benchmark

This standalone benchmark runs the **Rvtsoc** design with
`VerifRvtsocConfig`, including the scalar core, tensor core, interconnect and
URAM. It does not run the interactive TestRvtsoc server, DRAMsim3 or an OS.
The existing `make sim` flow is unchanged.

## Quick start

Clone without `--recursive`. The targets initialize the required submodules.
Use Linux, Git, GNU Make, Python 3, a JDK (tested with 17), and Clang/LLD
with the RISC-V backend (tested with LLVM 22.1.8). The first build needs
network access for Mill, Chisel and dependencies. Install
[GRHSIM](https://github.com/Wolf-Tungsten/grhsim) (tested with v0.7.2)
and/or Verilator (tested with 5.051 devel). Run from the Dayan root:

```sh
make bench-grhsim -j24 SIM_THREADS=16
make bench-verilator -j24 SIM_THREADS=16
make bench-grhsim -j24 SIM_THREADS=16 INPUT=sv
```

`GRHSIM=/absolute/path/to/grhsim` overrides the executable. The first target
uses Chisel FIRRTL directly, including inline SV black boxes; it does not
invoke firtool. The third uses the same SV as Verilator. The simulation
thread count defaults to 16; `-j` limits build jobs, not simulation threads.
Do not run benchmark targets concurrently.

## What runs

The host fills two 16×128 signed-byte buffers in URAM and checks them over
the front AXI port. It sets the boot address, asserts MSIP and serves the
program on the external AXI port. The boot ROM starts the scalar core,
which issues one matrix multiply followed by 4,095 multiply-accumulates,
each followed by a MAT barrier. The instruction encoders come from
`dayan-base`; a standard RISC-V Clang suffices. The external memory responder
only supports the program's instruction reads, not arbitrary firmware.

The timer starts before MSIP and ends when an AXI poll sees the expected
last row. Polls occur after each block of 1,024 clocks; the reported count
includes poll latency, not an exact retirement timestamp. Initialization,
input checks and the final full comparison are outside the timer. Success
requires all 256 FP32 bit patterns to match an independent integer dot-product
reference scaled by the iteration count. The benchmark reports full clock
cycles per second in kHz, not host evaluation calls or NPU FLOPS.

## Separate timings

Run each stage separately with an empty absolute `OUT` directory for a cold
model build. By default the artifacts are under `out/bench`. Keep the same
`OUT`, `THREADS` and `INPUT` for all stages of a run. Disable compiler caches
when comparing compilation. For example, from this directory:

```sh
export OUT="$PWD/results" THREADS=16 CCACHE_DISABLE=1
time make firrtl
time make ggen
time make -j24 gbuild
make grun
time make rtl
time make vgen
time make -j24 vbuild
make vrun
time make ggen INPUT=sv
time make -j24 gbuild INPUT=sv
make grun INPUT=sv
```

Mill may reuse a previous elaboration. Alternate the two formats when
measuring the Chisel stage and check that the generator ran. Use a new
output directory when changing compiler flags. Both backends use
`-O3 -march=native`, no tracing or profile-guided optimization. FIRRTL
models use Clang's `-mllvm -pre-RA-sched=fast` only for translation units
with 16,384-bit integers. This avoids expensive instruction scheduling
without triggering a Clang 22 crash seen with that option on unrelated
units. Override with `GRHSIM_SCHED=` if unsupported.

## Compatibility

The benchmark uses generated copies only. The SV path flattens Chisel
vectors. Both paths select the default plusarg value and inline the ERU
9×10 signed multiply into its 19-bit destination. The FIRRTL adapter
expresses async reset annotations on reset arbiters as explicit AsyncReset
ports. Two ClockGate definitions are normalized to the same simulation
latch, without defining SYNTHESIS or bypassing clock gates. The matrix
test does not establish equivalence for other programs or exercise every
vector and ERU operation.
