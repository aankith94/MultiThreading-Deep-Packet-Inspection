#!/usr/bin/env bash
# Benchmarks single-threaded vs multi-threaded DPI engine throughput.
#
# NOTE: Thread parallelism only pays off on a machine with multiple CPU
# cores. Run this on your actual laptop/desktop, not inside a 1-core CI
# container, or you'll see the multi-threaded version look no faster
# (or even slower, due to lock/thread-handoff overhead with nothing to
# parallelize against).
#
# Usage: tools/benchmark.sh [num_connections]

set -e
cd "$(dirname "$0")/.."

NUM=${1:-200000}
PCAP=/tmp/dpi_bench_${NUM}.pcap

echo "== Building engines =="
g++ -std=c++17 -O2 -I include -o /tmp/dpi_single \
    src/main_working.cpp src/pcap_reader.cpp src/packet_parser.cpp \
    src/sni_extractor.cpp src/types.cpp

g++ -std=c++17 -pthread -O2 -I include -o /tmp/dpi_multi \
    src/dpi_mt.cpp src/pcap_reader.cpp src/packet_parser.cpp \
    src/sni_extractor.cpp src/types.cpp

echo "== Generating ${NUM}-connection benchmark pcap =="
python3 tools/generate_bench_pcap.py "$NUM" "$PCAP"

CORES=$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo "unknown")
echo "== Detected CPU cores: $CORES =="
if [ "$CORES" = "1" ]; then
    echo "WARNING: only 1 core detected — multi-threaded run will not show real speedup here."
fi

run() {
    local label="$1"; shift
    local start end
    start=$(date +%s.%N)
    "$@" > /tmp/dpi_bench_out.log 2>&1
    end=$(date +%s.%N)
    local elapsed
    elapsed=$(echo "$end - $start" | bc)
    local pps
    pps=$(echo "$NUM / $elapsed" | bc)
    printf "%-32s %8.3fs   %10s pkt/s\n" "$label" "$elapsed" "$pps"
}

echo ""
echo "== Results (${NUM} packets) =="
run "single-threaded"        /tmp/dpi_single "$PCAP" /tmp/dpi_bench_o1.pcap
run "multi-threaded (2x2=4)" /tmp/dpi_multi  "$PCAP" /tmp/dpi_bench_o2.pcap
run "multi-threaded (2x4=8)" /tmp/dpi_multi  "$PCAP" /tmp/dpi_bench_o3.pcap --lbs 2 --fps 4
run "multi-threaded (4x4=16)" /tmp/dpi_multi "$PCAP" /tmp/dpi_bench_o4.pcap --lbs 4 --fps 4

echo ""
echo "Tip: try --lbs/--fps combinations near your core count for the best result."
