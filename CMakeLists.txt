cmake_minimum_required(VERSION 3.16)
project(DPIEngine VERSION 2.0)

if(MSVC)
    add_compile_options(/utf-8)
endif()

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release)
endif()
set(CMAKE_CXX_FLAGS_RELEASE "-O2")

include_directories(${CMAKE_SOURCE_DIR}/include)

find_package(Threads REQUIRED)

# Shared sources used by both binaries: PCAP I/O, protocol parsing,
# SNI/TLS extraction, and app-type classification.
set(SHARED_SOURCES
    src/pcap_reader.cpp
    src/packet_parser.cpp
    src/sni_extractor.cpp
    src/types.cpp
)

# dpi_engine: multi-threaded pipeline (Reader -> Load Balancers -> Fast
# Paths -> Writer), the primary deliverable of this project.
add_executable(dpi_engine
    src/dpi_mt.cpp
    ${SHARED_SOURCES}
)
target_link_libraries(dpi_engine PRIVATE Threads::Threads)

# dpi_single: single-threaded reference implementation, useful for learning
# the pipeline and as a baseline in tools/benchmark.sh.
add_executable(dpi_single
    src/main_working.cpp
    ${SHARED_SOURCES}
)

if(APPLE)
    # No macOS-specific settings currently required.
endif()

message(STATUS "Build targets: dpi_engine (multi-threaded), dpi_single (single-threaded baseline)")
