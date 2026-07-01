# DPI Engine — Multi-threaded Deep Packet Inspection

A multi-threaded Deep Packet Inspection (DPI) engine written in C++17 that classifies network traffic by application (YouTube, Netflix, Facebook, etc.) using TLS SNI extraction — without any external packet-capture libraries. It reads PCAP files, reconstructs network flows, classifies them, and can block traffic by application, domain, or source IP.

Built as a systems-programming project to explore packet parsing, TLS handshake inspection, and multi-threaded pipeline design from first principles.

## Why this project

Most DPI/firewall systems (enterprise network appliances, parental-control boxes, ISP traffic shaping) work by inspecting the unencrypted TLS handshake — specifically the Server Name Indication (SNI) field — to identify which application or website a connection belongs to, even though the traffic itself is encrypted. This project implements that technique end to end: raw byte-level protocol parsing, TLS Client Hello inspection, flow tracking, and rule-based blocking, distributed across a multi-threaded pipeline.

## Features

- **Zero-dependency packet parsing** — parses Ethernet, IP, TCP, and UDP headers and the PCAP file format directly from bytes, with no `libpcap` or other external library.
- **TLS SNI extraction** — parses TLS Client Hello messages to extract the target hostname from encrypted HTTPS connections.
- **Application classification** — maps extracted domains to 17+ known applications (YouTube, Netflix, Instagram, WhatsApp, Discord, Zoom, and more).
- **Multi-threaded pipeline** — a Reader thread feeds Load Balancer threads, which use consistent hashing on the flow's 5-tuple to dispatch packets to Fast Path worker threads, guaranteeing all packets of a single flow are processed in order on the same thread.
- **Custom thread-safe queue** — a bounded producer-consumer queue built from scratch with mutexes and condition variables, supporting blocking, non-blocking, and timeout-based operations.
- **Rule-based filtering** — block traffic by application name, domain (substring match), or source IP.
- **JSON reporting + web dashboard** — export a run's results as JSON and visualize them in a dependency-free HTML dashboard (pipeline diagram, per-app traffic breakdown, thread throughput).

## Architecture

```
                    ┌──────────┐
   PCAP file  ───▶  │  Reader  │
                    └────┬─────┘
                         │  dispatches by 5-tuple hash
              ┌──────────┼──────────┐
              ▼          ▼          ▼
        ┌──────────┐┌──────────┐┌──────────┐
        │   LB 0   ││   LB 1   ││   LB N   │   Load Balancer threads
        └────┬─────┘└────┬─────┘└────┬─────┘
             │            │           │
        ┌────┴───┐   ┌────┴───┐  ┌────┴───┐
        ▼        ▼   ▼        ▼  ▼        ▼
      [FP0]    [FP1][FP2]   [FP3][FP4]  [FP5]      Fast Path worker threads
        (parse, extract SNI, classify, apply rules)
              │          │           │
              └──────────┼──────────┘
                         ▼
                   ┌──────────┐
                   │  Writer  │  ───▶  output.pcap
                   └──────────┘
```

Consistent hashing on the flow's 5-tuple (source IP, destination IP, source port, destination port, protocol) ensures every packet belonging to the same connection lands on the same worker thread, avoiding race conditions on per-flow state without needing a lock on every packet.

## Tech Stack

C++17 · CMake · POSIX threads (`std::thread`, `std::mutex`, `std::condition_variable`) · Python (test data generation) · HTML/CSS/JS (dashboard)

## Getting Started

### Prerequisites

- A C++17 compiler (GCC, Clang, or MSVC)
- CMake 3.16+ (optional, but recommended)
- Python 3 (only needed to generate test/benchmark PCAP files)

### Build

```bash
mkdir build && cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
cmake --build .
```

This produces two binaries:
- `dpi_engine` — the multi-threaded engine (primary)
- `dpi_single` — a single-threaded reference implementation, useful as a benchmark baseline

Windows users: see [`WINDOWS_SETUP.md`](WINDOWS_SETUP.md) for a step-by-step Visual Studio walkthrough.

### Run

```bash
./dpi_engine test_dpi.pcap output.pcap --block-app YouTube
```

Available flags:

| Flag | Description |
|---|---|
| `--block-app <name>` | Block a specific application (e.g. `YouTube`, `Netflix`) |
| `--block-ip <ip>` | Block a specific source IP |
| `--block-domain <substring>` | Block any SNI containing this substring |
| `--lbs <n>` | Number of Load Balancer threads (default: 2) |
| `--fps <n>` | Fast Path threads per Load Balancer (default: 2) |
| `--json-report <file>` | Write a machine-readable JSON summary of the run |

### Visual Dashboard

Since this is a backend/systems project with no built-in UI, `dashboard/dashboard.html` exists to make results inspectable and demo-able:

```bash
./dpi_engine test_dpi.pcap output.pcap --block-app Netflix --json-report report.json
```

Then open `dashboard/dashboard.html` in any browser (no server, no build step) and load `report.json` via the file picker. You'll see a live pipeline diagram with per-thread packet counts, traffic stats, and a per-application breakdown with blocked apps flagged.

### Generate test data

```bash
python3 tools/generate_test_pcap.py            # small functional-test capture
python3 tools/generate_bench_pcap.py 50000 bench.pcap   # large synthetic capture
bash tools/benchmark.sh 200000                  # compares single- vs multi-threaded throughput
```

## Project Structure

```
├── include/            # Header files
├── src/                 
│   ├── main_working.cpp   # Single-threaded reference implementation
│   └── dpi_mt.cpp         # Multi-threaded engine (primary)
├── dashboard/
│   └── dashboard.html     # Offline visual report viewer
├── tools/
│   ├── generate_test_pcap.py
│   ├── generate_bench_pcap.py
│   └── benchmark.sh
├── archive/
│   └── modular-engine-prototype/  # Earlier class-based design; documented and set aside
├── test_dpi.pcap
├── CMakeLists.txt
└── WINDOWS_SETUP.md
```

## Known Limitations

- Operates on pre-captured `.pcap` files rather than live network interfaces — there's no `libpcap`/`WinPcap` integration for real-time capture.
- SNI-based classification only works on unencrypted TLS handshake data; it can't inspect payload content within an encrypted session.
- No automated test suite yet — correctness is currently verified by running against generated sample captures and inspecting the classification/blocking output.
