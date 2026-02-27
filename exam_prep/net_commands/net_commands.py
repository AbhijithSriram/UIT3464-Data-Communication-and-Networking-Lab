"""
NETWORKING COMMANDS  -  Python implementations / wrappers
==========================================================

Each function below mimics a classic Unix/Linux network tool.
On Windows, the equivalent Windows command is called automatically.
On Linux/macOS, the original command is used.

TOOLS COVERED:
  1.  ip          - show IP addresses and routing table
  2.  ifconfig    - show/set network interface configuration
  3.  ethtool     - query/set Ethernet adapter settings
  4.  nslookup    - DNS name -> IP resolution (non-interactive)
  5.  tcpdump     - capture and display network packets
  6.  nmap        - scan hosts and open ports on a network
  7.  netstat     - show active connections, ports, routes
  8.  nc          - netcat: raw TCP/UDP client/server
  9.  dig         - detailed DNS query tool
  10. ping        - ICMP echo to test reachability
  11. traceroute  - show hop-by-hop path to a destination
  12. ifup/ifdown/ifquery - bring interfaces up/down (Linux)

HOW TO RUN:
  python net_commands.py <tool> [args]
  e.g.
    python net_commands.py ping google.com
    python net_commands.py nslookup github.com
    python net_commands.py traceroute 8.8.8.8
    python net_commands.py netstat
    python net_commands.py dig google.com
"""

import subprocess
import sys
import socket
import platform
import struct

IS_WINDOWS = platform.system() == "Windows"

# ─── helper ───────────────────────────────────────────────────────────────────

def run(cmd, **kwargs):
    """Run a shell command, stream output to stdout."""
    print(f"  [CMD] {' '.join(cmd)}")
    print("-" * 55)
    try:
        result = subprocess.run(cmd, text=True, capture_output=False, **kwargs)
    except FileNotFoundError:
        print(f"  ERROR: '{cmd[0]}' not found. Install it or use the OS equivalent.")

# ─── 1. ip ────────────────────────────────────────────────────────────────────

def cmd_ip(args):
    """
    ip  -  show/manipulate IP addresses, routes, links.
    Linux: ip addr / ip route / ip link
    Windows equivalent: ipconfig /all  and  route print
    """
    print("=== ip ===")
    if IS_WINDOWS:
        # ipconfig /all shows all adapter info (same as 'ip addr show')
        run(["ipconfig", "/all"])
        if "route" in args:
            run(["route", "print"])
    else:
        sub = args[0] if args else "addr"
        run(["ip"] + [sub] + args[1:])

# ─── 2. ifconfig ──────────────────────────────────────────────────────────────

def cmd_ifconfig(args):
    """
    ifconfig  -  display or configure a network interface.
    Linux: ifconfig [iface]
    Windows: ipconfig (read-only; use netsh for full config)
    """
    print("=== ifconfig ===")
    if IS_WINDOWS:
        run(["ipconfig"])
    else:
        run(["ifconfig"] + args)

# ─── 3. ethtool ───────────────────────────────────────────────────────────────

def cmd_ethtool(args):
    """
    ethtool  -  query/set Ethernet hardware settings (speed, duplex, etc.)
    Linux only: ethtool <iface>
    Windows: no direct equivalent; wmic nic get is closest.
    """
    print("=== ethtool ===")
    if IS_WINDOWS:
        print("  Windows: ethtool is Linux-specific.")
        print("  Closest Windows equivalent:")
        run(["wmic", "nic", "get", "Name,Speed,MACAddress,NetConnectionStatus"])
    else:
        if not args:
            print("  Usage: ethtool <interface>  e.g. eth0")
            return
        run(["ethtool"] + args)

# ─── 4. nslookup ──────────────────────────────────────────────────────────────

def cmd_nslookup(args):
    """
    nslookup  -  query DNS for a hostname -> IP (or IP -> hostname).
    Available on both Windows and Linux.
    Python fallback: socket.gethostbyname()
    """
    print("=== nslookup ===")
    host = args[0] if args else "google.com"
    # nslookup is available on both platforms
    run(["nslookup", host])
    # Python native DNS lookup (no external process)
    print("\n  Python socket.getaddrinfo() result:")
    try:
        results = socket.getaddrinfo(host, None)
        seen = set()
        for r in results:
            ip = r[4][0]
            if ip not in seen:
                seen.add(ip)
                print(f"    {host} -> {ip}")
    except socket.gaierror as e:
        print(f"    DNS error: {e}")

# ─── 5. tcpdump ───────────────────────────────────────────────────────────────

def cmd_tcpdump(args):
    """
    tcpdump  -  capture raw network packets.
    Linux: tcpdump (requires root)
    Windows: requires Npcap + tshark or Wireshark CLI (tshark)
    NOTE: This is a PRIVILEGED operation — needs admin/root.
    """
    print("=== tcpdump ===")
    if IS_WINDOWS:
        print("  Windows: tcpdump is Linux-specific.")
        print("  Install Npcap + Wireshark for similar capability.")
        print("  Trying tshark (Wireshark CLI) for 5 packets:")
        run(["tshark", "-c", "5"] + args, timeout=15)
    else:
        count = args[0] if args else "-c 5"
        # Capture 5 packets on any interface; stop after 5
        run(["tcpdump", "-c", "5", "-n"] + args, timeout=15)

# ─── 6. nmap ──────────────────────────────────────────────────────────────────

def cmd_nmap(args):
    """
    nmap  -  network scanner: discover hosts and open ports.
    Must have nmap installed.  Common flags:
      -sn   ping scan (no port scan)
      -p    specify ports   e.g. -p 22,80,443
      -A    OS detection + version detection
    """
    print("=== nmap ===")
    target = args[0] if args else "scanme.nmap.org"
    extra  = args[1:] if len(args) > 1 else ["-sn"]   # default: ping scan
    run(["nmap"] + extra + [target], timeout=30)

# ─── 7. netstat ───────────────────────────────────────────────────────────────

def cmd_netstat(args):
    """
    netstat  -  show network connections, routing table, interface stats.
    Common flags:
      -an     all connections, numeric addresses
      -r      routing table
      -s      protocol statistics
    Windows: netstat works natively; -r for route table.
    """
    print("=== netstat ===")
    flags = args if args else ["-an"]
    run(["netstat"] + flags)

# ─── 8. nc (netcat) ───────────────────────────────────────────────────────────

def cmd_nc(args):
    """
    nc (netcat)  -  raw TCP/UDP connections; a Swiss-Army knife for networking.
    Usage modes:
      Client: nc <host> <port>           — connect to host:port
      Server: nc -l <port>               — listen on port
      Scan:   nc -zv <host> <port-range> — port scan (verbose)

    Python socket equivalent is shown below for a connection test.
    On Windows: ncat (from nmap suite) or nc.exe must be installed.
    """
    print("=== nc (netcat) ===")
    if not args or len(args) < 2:
        print("  Usage: nc <host> <port>")
        print("  Demo: testing TCP connect to google.com:80")
        args = ["google.com", "80"]

    host = args[0]
    port = int(args[1])

    print(f"  Attempting TCP connect to {host}:{port} ...")
    try:
        s = socket.create_connection((host, port), timeout=5)
        print(f"  Connected! Local addr: {s.getsockname()}")
        s.close()
        print(f"  Connection to {host}:{port} SUCCESSFUL (port is open)")
    except (socket.timeout, ConnectionRefusedError, OSError) as e:
        print(f"  Could not connect: {e}")

# ─── 9. dig ───────────────────────────────────────────────────────────────────

def cmd_dig(args):
    """
    dig  -  detailed DNS query (Domain Information Groper).
    Shows full DNS response including TTL, record type, nameservers.
    Linux: dig <host> [record-type]
    Windows: dig may not be installed; nslookup is the built-in alternative.
    Python fallback: socket.getaddrinfo for basic A record lookup.
    """
    print("=== dig ===")
    host     = args[0] if args else "google.com"
    rec_type = args[1] if len(args) > 1 else "A"
    if IS_WINDOWS:
        # Try dig first (if installed via BIND tools), fall back to nslookup
        try:
            run(["dig", host, rec_type])
        except Exception:
            print("  dig not found — falling back to nslookup")
            run(["nslookup", "-type=" + rec_type, host])
    else:
        run(["dig", host, rec_type])

    # Python-native: resolve all addresses
    print(f"\n  Python resolution of {host} ({rec_type} records):")
    try:
        for info in socket.getaddrinfo(host, None):
            family = "IPv4" if info[0] == socket.AF_INET else "IPv6"
            print(f"    {family}: {info[4][0]}")
    except socket.gaierror as e:
        print(f"    Error: {e}")

# ─── 10. ping ─────────────────────────────────────────────────────────────────

def cmd_ping(args):
    """
    ping  -  send ICMP Echo Requests to test reachability.
    Linux: ping -c 4 <host>     (count flag is -c)
    Windows: ping -n 4 <host>   (count flag is -n)

    Reports: round-trip time (RTT), packet loss percentage.
    """
    print("=== ping ===")
    host  = args[0] if args else "google.com"
    count = args[1] if len(args) > 1 else "4"

    if IS_WINDOWS:
        run(["ping", "-n", count, host])
    else:
        run(["ping", "-c", count, host])

# ─── 11. traceroute ───────────────────────────────────────────────────────────

def cmd_traceroute(args):
    """
    traceroute  -  show the path (hops) packets take to a destination.
    Each hop = one router; shows RTT to each router.
    Linux: traceroute <host>
    Windows: tracert <host>     (different command name!)

    How it works:
      Sends packets with increasing TTL (Time-To-Live).
      Each router decrements TTL; when TTL=0 it sends back ICMP
      "Time Exceeded" -> that router's address is revealed.
    """
    print("=== traceroute ===")
    host = args[0] if args else "google.com"
    if IS_WINDOWS:
        run(["tracert", host], timeout=60)
    else:
        run(["traceroute", host], timeout=60)

# ─── 12. ifup / ifdown / ifquery ──────────────────────────────────────────────

def cmd_ifup(args):
    """
    ifup  -  bring a network interface UP (Linux only).
    Windows equivalent: netsh interface set interface "<name>" enabled
    """
    print("=== ifup ===")
    iface = args[0] if args else "eth0"
    if IS_WINDOWS:
        print(f"  Windows equivalent: netsh interface set interface \"{iface}\" enabled")
        run(["netsh", "interface", "set", "interface", iface, "enabled"])
    else:
        run(["ifup", iface])

def cmd_ifdown(args):
    """
    ifdown  -  bring a network interface DOWN (Linux only).
    Windows equivalent: netsh interface set interface "<name>" disabled
    """
    print("=== ifdown ===")
    iface = args[0] if args else "eth0"
    if IS_WINDOWS:
        print(f"  Windows equivalent: netsh interface set interface \"{iface}\" disabled")
        run(["netsh", "interface", "set", "interface", iface, "disabled"])
    else:
        run(["ifdown", iface])

def cmd_ifquery(args):
    """
    ifquery  -  display configuration of an interface as stored in /etc/network/interfaces.
    Linux only.  Windows equivalent: netsh interface ip show config
    """
    print("=== ifquery ===")
    iface = args[0] if args else "eth0"
    if IS_WINDOWS:
        print(f"  Windows equivalent:")
        run(["netsh", "interface", "ip", "show", "config"])
    else:
        run(["ifquery", iface])

# ─── dispatcher ───────────────────────────────────────────────────────────────

COMMANDS = {
    "ip"        : cmd_ip,
    "ifconfig"  : cmd_ifconfig,
    "ethtool"   : cmd_ethtool,
    "nslookup"  : cmd_nslookup,
    "tcpdump"   : cmd_tcpdump,
    "nmap"      : cmd_nmap,
    "netstat"   : cmd_netstat,
    "nc"        : cmd_nc,
    "dig"       : cmd_dig,
    "ping"      : cmd_ping,
    "traceroute": cmd_traceroute,
    "ifup"      : cmd_ifup,
    "ifdown"    : cmd_ifdown,
    "ifquery"   : cmd_ifquery,
}

def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print("Usage: python net_commands.py <tool> [args]")
        print(f"Tools: {', '.join(COMMANDS)}")
        print()
        print("Examples:")
        print("  python net_commands.py ping google.com")
        print("  python net_commands.py nslookup github.com")
        print("  python net_commands.py traceroute 8.8.8.8")
        print("  python net_commands.py netstat -an")
        print("  python net_commands.py dig example.com MX")
        print("  python net_commands.py nc google.com 80")
        sys.exit(0)

    tool = sys.argv[1]
    rest = sys.argv[2:]
    COMMANDS[tool](rest)

if __name__ == '__main__':
    main()
