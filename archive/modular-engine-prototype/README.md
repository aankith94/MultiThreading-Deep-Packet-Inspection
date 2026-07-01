# Modular Engine Prototype (Archived)

This directory holds an earlier, more heavily object-oriented attempt at the
same multi-threaded DPI pipeline (`DPIEngine` / `LoadBalancer` / `FastPath` /
`RuleManager` / `ConnectionTracker` classes, driven by `main_dpi.cpp`).

It's kept in the repo for reference but is **not part of the active build**
(see `../../CMakeLists.txt`). Reasons it was set aside in favor of
`src/dpi_mt.cpp`:

- It segfaults on start (`LoadBalancer::run()`, null dereference reachable
  from `LBManager`'s FP-queue wiring) — confirmed with AddressSanitizer.
  Root cause not yet isolated; suspect a queue-pointer lifetime issue between
  `FPManager` and `LBManager` construction order.
- The `dpi_mt.cpp` version implements the identical architecture as a single
  file with self-contained classes, which turned out easier to reason about
  and debug end-to-end, and is the version actually exercised by
  `tools/benchmark.sh` and the dashboard.

If you want to pick this back up: build it standalone with

```bash
g++ -std=c++17 -pthread -O2 -I ../../include -I . \
    main_dpi.cpp dpi_engine.cpp load_balancer.cpp fast_path.cpp \
    rule_manager.cpp connection_tracker.cpp \
    ../../src/pcap_reader.cpp ../../src/packet_parser.cpp \
    ../../src/sni_extractor.cpp ../../src/types.cpp \
    -o dpi_engine_modular
```

and reproduce the crash with AddressSanitizer (`-fsanitize=address -g -O0`)
to get a symbolized stack trace pointing at the exact line.
