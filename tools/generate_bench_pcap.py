#!/usr/bin/env python3
"""
Generate a large synthetic PCAP for throughput benchmarking.

Unlike generate_test_pcap.py (which creates a small, hand-curated capture
for functional testing), this script produces thousands of TLS connections
so single-threaded vs multi-threaded throughput can be compared on a
realistic packet volume. Reuses the same header-building helpers as
generate_test_pcap.py.

Usage:
    python3 tools/generate_bench_pcap.py [num_connections] [output_file]

Example:
    python3 tools/generate_bench_pcap.py 20000 bench_20k.pcap
"""

import struct
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from generate_test_pcap import (
    PCAPWriter, create_ethernet_header, create_ip_header,
    create_tcp_header, create_tls_client_hello
)

DOMAINS = [
    "www.youtube.com", "www.facebook.com", "www.instagram.com",
    "www.netflix.com", "www.tiktok.com", "www.microsoft.com",
    "www.google.com", "www.amazon.com", "twitter.com", "github.com",
    "discord.com", "www.apple.com", "open.spotify.com", "zoom.us",
    "www.cloudflare.com", "web.telegram.org", "reddit.com",
    "www.wikipedia.org", "stackoverflow.com", "www.linkedin.com",
]


def random_ip(prefix="10.0"):
    return f"{prefix}.{random.randint(0,255)}.{random.randint(1,254)}"


def build_client_hello_packet(src_ip, dst_ip, src_port, sni):
    tls_payload = create_tls_client_hello(sni)
    eth = create_ethernet_header(
        f"{random.randint(0,255):02x}:{random.randint(0,255):02x}:"
        f"{random.randint(0,255):02x}:{random.randint(0,255):02x}:"
        f"{random.randint(0,255):02x}:{random.randint(0,255):02x}",
        "aa:bb:cc:dd:ee:ff",
    )
    ip = create_ip_header(src_ip, dst_ip, 6, 20 + len(tls_payload))
    tcp = create_tcp_header(src_port, 443, random.randint(1, 100000), 0, 0x18, len(tls_payload))
    return eth + ip + tcp + tls_payload


def main():
    num_conns = int(sys.argv[1]) if len(sys.argv) > 1 else 10000
    out_file = sys.argv[2] if len(sys.argv) > 2 else f"bench_{num_conns}.pcap"

    writer = PCAPWriter(out_file)
    for i in range(num_conns):
        src_ip = random_ip()
        dst_ip = random_ip("172.16")
        src_port = random.randint(1024, 65535)
        sni = random.choice(DOMAINS)
        writer.write_packet(build_client_hello_packet(src_ip, dst_ip, src_port, sni))

        if (i + 1) % 5000 == 0:
            print(f"  ...{i + 1}/{num_conns} connections written")

    writer.close()
    print(f"Wrote {num_conns} TLS connections ({num_conns} packets) to {out_file}")


if __name__ == "__main__":
    main()
