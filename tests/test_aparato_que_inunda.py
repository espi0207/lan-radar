"""Un aparato de la red que contesta con miles de servicios inventados para que el escaneo no acabe."""

import ipaddress
import struct
import time

from lanradar import dns, mdns, ssdp

NETWORK = ipaddress.ip_network("192.168.1.0/24")
EVIL, GOOD = "192.168.1.66", "192.168.1.20"


def record(name: str, rtype: int, data: bytes) -> bytes:
    return dns.encode_name(name) + struct.pack("!HHIH", rtype, 1, 60, len(data)) + data


def packet(records: list[bytes]) -> bytes:
    return struct.pack("!HHHHHH", 0, 0x8400, 0, len(records), 0, 0) + b"".join(records)


def announce(collector, ip: str, names) -> None:
    ptrs = [record("_ipp._tcp.local", dns.PTR, dns.encode_name(f"{n}._ipp._tcp.local")) for n in names]
    models = [record(f"{n}._device-info._tcp.local", dns.TXT, b"\x07model=a") for n in names]
    for i in range(0, len(ptrs), 500):
        collector.handle(ip, 5353, packet(ptrs[i : i + 500]))
        collector.handle(ip, 5353, packet(models[i : i + 500]))


def test_miles_de_servicios_no_paran_el_escaneo_ni_tapan_a_los_demas():
    collector = mdns.Collector(NETWORK)
    announce(collector, EVIL, [f"x{i}" for i in range(30_000)])
    announce(collector, GOOD, ["Impresora"])
    start = time.perf_counter()
    mdns._follow_up(collector, set(), 5353)
    found = collector.result()
    assert time.perf_counter() - start < 3
    assert [s.name for s in found[ipaddress.IPv4Address(GOOD)].services] == ["Impresora"]
    assert found[ipaddress.IPv4Address(GOOD)].model == "a"
    assert 0 < len(found[ipaddress.IPv4Address(EVIL)].services) <= mdns.MAX_SERVICES


def test_una_ficha_con_miles_de_aparatos_dentro_se_corta():
    xml = "<root>" + "".join(f"<device><modelName>m{i}</modelName></device>" for i in range(6_000)) + "</root>"
    assert len(ssdp.parse_description(xml)) == ssdp.MAX_DEVICES
