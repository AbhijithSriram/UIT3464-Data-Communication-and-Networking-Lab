"""
sockets.py  –  TCP and UDP Socket Programming Simulation
=========================================================
Two modes per protocol:

  DEMO mode   : Uses real Python sockets (server thread + client thread).
                Shows actual send/recv calls and data exchange.

  VISUAL mode : No real sockets — step-by-step diagram of the full
                protocol lifecycle (handshakes, segments, teardown).

Run standalone:  python sockets.py
"""

import socket
import threading
import time
import random
from core import banner, section, log, divider, show_vars, stats_table, C

# ─────────────────────── shared helpers ────────────────────────

def tl_header(left="CLIENT", right="SERVER"):
    w = 24
    print()
    print(f"  {C['header']}{left:<16}{'':^{w}}{right}{C['reset']}")
    print(C["info"] + "  " + "─" * 58)

def tl(left: str, arrow: str, right: str, note: str = "", color: str = "info"):
    """Print one timeline row."""
    print(
        f"  {C['var']}{left:<16}{C['reset']}"
        f"{C[color]}{arrow:^26}{C['reset']}"
        f"{C['var']}{right:<16}{C['reset']}"
        f"{C['info']}{note}{C['reset']}"
    )

def pause(secs: float = 0.05):
    time.sleep(secs)


# ══════════════════════════════════════════════════════════════
#  TCP  –  VISUAL SIMULATION  (no real sockets)
# ══════════════════════════════════════════════════════════════

def tcp_visual():
    banner("TCP  –  Visual Protocol Walkthrough")
    print(C["info"] + "  Simulating: 3-way handshake → data transfer → 4-way teardown")
    print(C["info"] + "  Flags: SYN  ACK  FIN  RST  PSH  URG")

    # ── Legend ──────────────────────────────────────────────────
    print()
    print(C["var"] + "  Segment format:  [FLAGS  seq=X  ack=Y  win=Z  data='...']")

    # ── Variables ───────────────────────────────────────────────
    client_isn = random.randint(100, 999)   # Initial Sequence Number
    server_isn = random.randint(100, 999)
    client_port = random.randint(49152, 65535)
    server_port = 80

    tl_header("CLIENT", "SERVER")

    # ══ PHASE 1: Three-Way Handshake ══════════════════════════
    section("PHASE 1  –  Three-Way Handshake (Connection Setup)")
    show_vars(client_port=client_port, server_port=server_port,
              client_ISN=client_isn, server_ISN=server_isn)
    print()

    # Step 1: SYN
    tl("CLIENT", "──── SYN ────►", "SERVER",
       f"[SYN  seq={client_isn}  ack=0  win=65535]", "send")
    log("CLIENT", f"State: CLOSED → SYN_SENT  |  seq={client_isn}", "send")
    log("SERVER", f"State: LISTEN → SYN_RCVD", "recv")
    pause()

    # Step 2: SYN-ACK
    tl("CLIENT", "◄── SYN-ACK ──", "SERVER",
       f"[SYN ACK  seq={server_isn}  ack={client_isn+1}  win=65535]", "ack")
    log("SERVER", f"Seq={server_isn}, ACK={client_isn+1}  (client ISN + 1)", "ack")
    log("CLIENT", f"State: SYN_SENT → ESTABLISHED", "success")
    pause()

    # Step 3: ACK
    tl("CLIENT", "──── ACK ────►", "SERVER",
       f"[ACK  seq={client_isn+1}  ack={server_isn+1}]", "ack")
    log("SERVER", f"State: SYN_RCVD → ESTABLISHED", "success")
    log("CLIENT", "✓ Connection ESTABLISHED", "success")
    log("SERVER", "✓ Connection ESTABLISHED", "success")

    divider()
    show_vars(client_seq=client_isn+1, server_seq=server_isn+1,
              note="seq numbers after handshake")
    divider()

    # ══ PHASE 2: Data Transfer ═════════════════════════════════
    section("PHASE 2  –  Data Transfer")

    messages = [
        "GET / HTTP/1.1",
        "HTTP/1.1 200 OK",
        "Hello, World!",
    ]

    c_seq = client_isn + 1
    s_seq = server_isn + 1

    # Client sends request
    msg1 = messages[0]
    tl("CLIENT", f"──── DATA ───►", "SERVER",
       f"[PSH ACK  seq={c_seq}  ack={s_seq}  len={len(msg1)}]", "send")
    log("CLIENT", f"Sending: '{msg1}'  ({len(msg1)} bytes)", "send")
    c_seq += len(msg1)
    pause()

    # Server ACKs request
    tl("CLIENT", f"◄──── ACK ────", "SERVER",
       f"[ACK  seq={s_seq}  ack={c_seq}]", "ack")
    log("SERVER", f"Received '{msg1}' ✓  |  new expected seq={c_seq}", "recv")
    pause()

    # Server sends response
    msg2 = messages[1]
    tl("CLIENT", f"◄──── DATA ───", "SERVER",
       f"[PSH ACK  seq={s_seq}  ack={c_seq}  len={len(msg2)}]", "recv")
    log("SERVER", f"Sending: '{msg2}'  ({len(msg2)} bytes)", "send")
    s_seq += len(msg2)
    pause()

    # Client ACKs response
    tl("CLIENT", f"──── ACK ────►", "SERVER",
       f"[ACK  seq={c_seq}  ack={s_seq}]", "ack")
    log("CLIENT", f"Received '{msg2}' ✓", "recv")
    pause()

    # Server sends body
    msg3 = messages[2]
    tl("CLIENT", f"◄──── DATA ───", "SERVER",
       f"[PSH ACK  seq={s_seq}  ack={c_seq}  len={len(msg3)}]", "recv")
    log("SERVER", f"Sending body: '{msg3}'", "send")
    s_seq += len(msg3)

    tl("CLIENT", f"──── ACK ────►", "SERVER",
       f"[ACK  seq={c_seq}  ack={s_seq}]", "ack")
    log("CLIENT", f"Received '{msg3}' ✓", "recv")
    pause()

    divider()

    # ══ PHASE 3: Four-Way Teardown ═════════════════════════════
    section("PHASE 3  –  Four-Way Teardown (Connection Close)")
    print()

    # Step 1: Client FIN
    tl("CLIENT", "──── FIN ────►", "SERVER",
       f"[FIN ACK  seq={c_seq}  ack={s_seq}]", "wait")
    log("CLIENT", f"State: ESTABLISHED → FIN_WAIT_1", "wait")
    pause()

    # Step 2: Server ACK
    tl("CLIENT", "◄──── ACK ────", "SERVER",
       f"[ACK  seq={s_seq}  ack={c_seq+1}]", "ack")
    log("SERVER", f"State: ESTABLISHED → CLOSE_WAIT", "wait")
    log("CLIENT", f"State: FIN_WAIT_1 → FIN_WAIT_2", "wait")
    pause()

    # Step 3: Server FIN
    tl("CLIENT", "◄──── FIN ────", "SERVER",
       f"[FIN ACK  seq={s_seq}  ack={c_seq+1}]", "wait")
    log("SERVER", f"State: CLOSE_WAIT → LAST_ACK", "wait")
    pause()

    # Step 4: Client ACK
    tl("CLIENT", "──── ACK ────►", "SERVER",
       f"[ACK  seq={c_seq+1}  ack={s_seq+1}]", "ack")
    log("CLIENT", f"State: FIN_WAIT_2 → TIME_WAIT (waits 2×MSL)", "wait")
    log("SERVER", f"State: LAST_ACK → CLOSED  ✓", "success")
    pause()
    log("CLIENT", f"State: TIME_WAIT → CLOSED  ✓  (after 2×MSL timeout)", "success")

    divider()

    # ══ TCP State Machine Summary ══════════════════════════════
    section("TCP STATE MACHINE  –  Key States")
    states = [
        ("CLOSED",       "Initial / final state"),
        ("LISTEN",       "Server waiting for SYN (passive open)"),
        ("SYN_SENT",     "Client sent SYN, waiting SYN-ACK"),
        ("SYN_RCVD",     "Server got SYN, sent SYN-ACK"),
        ("ESTABLISHED",  "Connection open, data transfer"),
        ("FIN_WAIT_1",   "Active closer sent FIN"),
        ("FIN_WAIT_2",   "Got ACK for FIN, waiting server FIN"),
        ("CLOSE_WAIT",   "Passive closer got FIN, waiting app close"),
        ("LAST_ACK",     "Passive closer sent FIN, waiting final ACK"),
        ("TIME_WAIT",    "Waiting 2×MSL before final close"),
    ]
    print()
    for state, desc in states:
        print(f"  {C['var']}{state:<16}{C['reset']} {desc}")

    stats_table("TCP Visual Summary", {
        "Handshake":      "3-way (SYN, SYN-ACK, ACK)",
        "Teardown":       "4-way (FIN, ACK, FIN, ACK)",
        "Reliability":    "ACK + retransmit + seq numbers",
        "Flow control":   "Sliding window (win field)",
        "Congestion ctrl": "Slow start, AIMD",
        "Connection type": "Full-duplex, point-to-point",
    })


# ══════════════════════════════════════════════════════════════
#  TCP  –  REAL SOCKET DEMO
# ══════════════════════════════════════════════════════════════

def tcp_real_demo():
    banner("TCP  –  Real Socket Demo  (server thread + client thread)")
    HOST = "127.0.0.1"
    PORT = 65432

    server_log = []
    client_log = []
    ready_event = threading.Event()
    done_event  = threading.Event()

    # ── Server thread ─────────────────────────────────────────
    def server_thread():
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind((HOST, PORT))
            srv.listen(1)
            server_log.append(f"socket()  →  AF_INET, SOCK_STREAM")
            server_log.append(f"bind()    →  {HOST}:{PORT}")
            server_log.append(f"listen()  →  backlog=1")
            server_log.append(f"accept()  →  waiting…")
            ready_event.set()

            conn, addr = srv.accept()
            with conn:
                server_log.append(f"accept()  ✓  client={addr}")
                server_log.append(f"[3-way handshake complete – ESTABLISHED]")

                while True:
                    data = conn.recv(1024)
                    if not data:
                        break
                    msg = data.decode()
                    server_log.append(f"recv()    ←  '{msg}'  ({len(data)} bytes)")
                    response = f"Echo: {msg}"
                    conn.sendall(response.encode())
                    server_log.append(f"send()    →  '{response}'  ({len(response)} bytes)")

                server_log.append("Connection closed by client (FIN received)")
        done_event.set()

    # ── Client thread ─────────────────────────────────────────
    def client_thread():
        ready_event.wait()
        time.sleep(0.1)

        messages = ["Hello TCP!", "Frame 2", "Goodbye!"]

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as cli:
            client_log.append(f"socket()  →  AF_INET, SOCK_STREAM")
            cli.connect((HOST, PORT))
            client_log.append(f"connect() →  {HOST}:{PORT}  ✓  ESTABLISHED")
            client_log.append(f"[3-way handshake complete]")

            for msg in messages:
                cli.sendall(msg.encode())
                client_log.append(f"send()    →  '{msg}'  ({len(msg)} bytes)")
                data = cli.recv(1024)
                response = data.decode()
                client_log.append(f"recv()    ←  '{response}'  ({len(data)} bytes)")
                time.sleep(0.05)

            client_log.append("close()   →  sending FIN  (4-way teardown)")

    # ── Run both threads ──────────────────────────────────────
    t_srv = threading.Thread(target=server_thread, daemon=True)
    t_cli = threading.Thread(target=client_thread, daemon=True)
    t_srv.start()
    t_cli.start()
    t_cli.join(timeout=5)
    done_event.wait(timeout=5)

    # ── Print side-by-side log ────────────────────────────────
    tl_header("CLIENT", "SERVER")
    max_lines = max(len(client_log), len(server_log))
    for i in range(max_lines):
        cl = client_log[i]  if i < len(client_log)  else ""
        sl = server_log[i]  if i < len(server_log)  else ""
        # Determine arrow direction
        if "send()" in cl:
            tl(cl, "──────────────►", sl, color="send")
        elif "recv()" in cl and "recv()" in sl:
            tl(cl, "   (same step)  ", sl, color="recv")
        elif "recv()" in cl:
            tl(cl, "◄──────────────", sl, color="recv")
        elif "send()" in sl:
            tl(cl, "◄──────────────", sl, color="send")
        else:
            tl(cl, "               ", sl, color="info")

    divider()
    print(C["info"] + "\n  KEY TCP Socket API calls:")
    api = [
        ("socket(AF_INET, SOCK_STREAM)", "Create TCP socket"),
        ("bind(host, port)",             "Attach socket to address (server)"),
        ("listen(backlog)",              "Mark socket as passive (server)"),
        ("accept()",                     "Block until client connects, returns new socket"),
        ("connect(host, port)",          "Initiate 3-way handshake (client)"),
        ("send() / sendall()",           "Send bytes (may need multiple calls)"),
        ("recv(bufsize)",                "Receive up to bufsize bytes"),
        ("close()",                      "Initiate 4-way teardown"),
    ]
    for call, desc in api:
        print(f"  {C['var']}{call:<40}{C['reset']} {desc}")


# ══════════════════════════════════════════════════════════════
#  UDP  –  VISUAL SIMULATION  (no real sockets)
# ══════════════════════════════════════════════════════════════

def udp_visual():
    banner("UDP  –  Visual Protocol Walkthrough")
    print(C["info"] + "  Connectionless, unreliable, no handshake, no teardown.")
    print(C["info"] + "  Best-effort delivery. Application handles reliability if needed.")

    tl_header("CLIENT", "SERVER")

    section("UDP Datagram Header Fields")
    print()
    fields = [
        ("Source Port",      "16 bits", "Sender's port number"),
        ("Destination Port", "16 bits", "Receiver's port number"),
        ("Length",           "16 bits", "Header + data in bytes  (min 8)"),
        ("Checksum",         "16 bits", "Optional error check"),
    ]
    print(f"  {C['var']}{'Field':<20}{'Size':<12}{'Description'}{C['reset']}")
    print(C["info"] + "  " + "─" * 50)
    for name, size, desc in fields:
        print(f"  {C['send']}{name:<20}{C['reset']}{C['info']}{size:<12}{C['reset']}{desc}")

    divider()

    section("PHASE 1  –  No Handshake  (contrast with TCP)")
    log("CLIENT", "No SYN, no SYN-ACK — just start sending datagrams", "info")
    log("CLIENT", "socket() → bind() → sendto()  (client)", "info")
    log("SERVER", "socket() → bind() → recvfrom()  (server)", "info")
    divider()

    section("PHASE 2  –  Data Transfer  (datagrams)")
    print()

    messages = ["Ping 1", "Ping 2", "Ping 3 (lost)", "Ping 4"]
    client_port = random.randint(49152, 65535)
    server_port = 9999
    seq = 1

    for i, msg in enumerate(messages):
        show_vars(datagram=seq, src_port=client_port, dst_port=server_port,
                  length=8+len(msg))

        if "lost" in msg:
            tl("CLIENT", "──── UDP ────►", "SERVER",
               f"[src={client_port} dst={server_port} len={8+len(msg)}]", "send")
            log("CLIENT", f"sendto() → '{msg}'", "send")
            tl("CLIENT", "  ✗ (lost)   ", "SERVER",
               "Datagram lost — server never knows!", "loss")
            log("SERVER", "recvfrom() blocks… timeout (if set) or waits forever", "wait")
            log("CLIENT", "No ACK expected — UDP does NOT retransmit", "info")
        else:
            tl("CLIENT", "──── UDP ────►", "SERVER",
               f"[src={client_port} dst={server_port} len={8+len(msg)}]", "send")
            log("CLIENT", f"sendto() → '{msg}'", "send")
            response = f"Pong {seq}"
            tl("CLIENT", "◄──── UDP ────", "SERVER",
               f"[src={server_port} dst={client_port} len={8+len(response)}]", "recv")
            log("SERVER", f"recvfrom() ← '{msg}' ✓  |  sendto() → '{response}'", "recv")
            log("CLIENT", f"recvfrom() ← '{response}' ✓", "success")

        seq += 1
        print()

    section("PHASE 3  –  No Teardown")
    log("CLIENT", "Just stop calling sendto() — no FIN, no close handshake needed", "info")
    log("SERVER", "recvfrom() blocks waiting for next datagram", "info")

    stats_table("UDP Visual Summary", {
        "Connection setup":    "None (connectionless)",
        "Reliability":         "None (best-effort)",
        "Ordering":            "Not guaranteed",
        "Error detection":     "Optional checksum only",
        "Header overhead":     "8 bytes (vs TCP's 20+ bytes)",
        "Speed":               "Faster than TCP",
        "Use cases":           "DNS, DHCP, VoIP, video stream, gaming",
    })

    section("UDP vs TCP Comparison")
    print()
    rows = [
        ("Feature",          "TCP",                "UDP"),
        ("Connection",       "Connection-oriented", "Connectionless"),
        ("Reliability",      "Guaranteed",          "Best-effort"),
        ("Ordering",         "In-order delivery",   "No guarantee"),
        ("Error recovery",   "Yes (retransmit)",    "No"),
        ("Flow control",     "Yes (window)",        "No"),
        ("Congestion ctrl",  "Yes",                 "No"),
        ("Header size",      "20–60 bytes",         "8 bytes"),
        ("Speed",            "Slower",              "Faster"),
        ("Use cases",        "HTTP, FTP, SSH",      "DNS, VoIP, games"),
    ]
    print(f"  {C['header']}{'Feature':<22}{'TCP':<24}{'UDP'}{C['reset']}")
    print(C["info"] + "  " + "─" * 62)
    for feat, tcp, udp in rows[1:]:
        print(f"  {C['var']}{feat:<22}{C['reset']}"
              f"{C['send']}{tcp:<24}{C['reset']}"
              f"{C['ack']}{udp}{C['reset']}")


# ══════════════════════════════════════════════════════════════
#  UDP  –  REAL SOCKET DEMO
# ══════════════════════════════════════════════════════════════

def udp_real_demo():
    banner("UDP  –  Real Socket Demo  (server thread + client thread)")
    HOST = "127.0.0.1"
    PORT = 65433

    server_log = []
    client_log = []
    ready_event = threading.Event()
    done_event  = threading.Event()

    MESSAGES = ["Hello UDP!", "Packet 2", "Last packet"]

    def server_thread():
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as srv:
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.settimeout(3.0)
            srv.bind((HOST, PORT))
            server_log.append(f"socket()    →  AF_INET, SOCK_DGRAM")
            server_log.append(f"bind()      →  {HOST}:{PORT}")
            server_log.append(f"recvfrom()  →  waiting (no connection needed)")
            ready_event.set()

            received = 0
            while received < len(MESSAGES):
                try:
                    data, addr = srv.recvfrom(1024)
                    msg = data.decode()
                    server_log.append(f"recvfrom()  ←  '{msg}'  from {addr}")
                    response = f"ACK: {msg}"
                    srv.sendto(response.encode(), addr)
                    server_log.append(f"sendto()    →  '{response}'  to {addr}")
                    received += 1
                except socket.timeout:
                    break
        done_event.set()

    def client_thread():
        ready_event.wait()
        time.sleep(0.1)

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as cli:
            cli.settimeout(2.0)
            client_log.append(f"socket()    →  AF_INET, SOCK_DGRAM")
            client_log.append(f"(no connect() needed for UDP)")
            client_log.append(f"sendto()    →  start sending datagrams")

            for msg in MESSAGES:
                cli.sendto(msg.encode(), (HOST, PORT))
                client_log.append(f"sendto()    →  '{msg}'  ({len(msg)} bytes)")
                try:
                    data, _ = cli.recvfrom(1024)
                    client_log.append(f"recvfrom()  ←  '{data.decode()}'")
                except socket.timeout:
                    client_log.append(f"recvfrom()  ←  TIMEOUT (no response)")
                time.sleep(0.05)

            client_log.append("(no close handshake — just stop using socket)")

    t_srv = threading.Thread(target=server_thread, daemon=True)
    t_cli = threading.Thread(target=client_thread, daemon=True)
    t_srv.start()
    t_cli.start()
    t_cli.join(timeout=5)
    done_event.wait(timeout=5)

    tl_header("CLIENT", "SERVER")
    max_lines = max(len(client_log), len(server_log))
    for i in range(max_lines):
        cl = client_log[i]  if i < len(client_log)  else ""
        sl = server_log[i]  if i < len(server_log)  else ""
        if "sendto()" in cl and "→" in cl:
            tl(cl, "──────────────►", sl, color="send")
        elif "recvfrom()" in cl and "←" in cl:
            tl(cl, "◄──────────────", sl, color="recv")
        elif "sendto()" in sl and "→" in sl:
            tl(cl, "◄──────────────", sl, color="send")
        else:
            tl(cl, "               ", sl, color="info")

    divider()
    print(C["info"] + "\n  KEY UDP Socket API calls:")
    api = [
        ("socket(AF_INET, SOCK_DGRAM)",  "Create UDP socket"),
        ("bind(host, port)",              "Attach address (server must; client optional)"),
        ("sendto(data, (host, port))",    "Send datagram to address  (no connect needed)"),
        ("recvfrom(bufsize)",             "Receive datagram + sender address"),
        ("connect(host, port)",           "Optional: fix destination (use send/recv then)"),
        ("settimeout(secs)",              "Set timeout for recvfrom (avoid blocking forever)"),
        ("close()",                       "Release socket (no handshake)"),
    ]
    for call, desc in api:
        print(f"  {C['var']}{call:<42}{C['reset']} {desc}")


# ══════════════════════════════════════════════════════════════
#  SOCKET PROGRAMMING CONCEPTS  (exam cheat-sheet)
# ══════════════════════════════════════════════════════════════

def socket_concepts():
    banner("SOCKET PROGRAMMING  –  Concepts & Exam Notes")

    section("What is a Socket?")
    print(C["info"] + """
  A socket is an endpoint for communication between two machines.
  It is identified by:  IP address  +  Port number  +  Protocol (TCP/UDP)

  socket = (IP, Port, Protocol)
  e.g.   = (192.168.1.1, 8080, TCP)
""")

    section("Socket Types")
    types = [
        ("SOCK_STREAM",  "TCP  –  reliable, ordered, connection-oriented"),
        ("SOCK_DGRAM",   "UDP  –  unreliable, unordered, connectionless"),
        ("SOCK_RAW",     "Raw  –  direct access to IP layer (advanced)"),
    ]
    for t, d in types:
        print(f"  {C['var']}{t:<16}{C['reset']} {d}")

    section("Address Families")
    afs = [
        ("AF_INET",   "IPv4 addresses  (most common)"),
        ("AF_INET6",  "IPv6 addresses"),
        ("AF_UNIX",   "Unix domain sockets  (same machine only)"),
    ]
    for af, d in afs:
        print(f"  {C['var']}{af:<12}{C['reset']} {d}")

    section("TCP Server Lifecycle")
    steps = [
        "socket()    → create socket",
        "bind()      → attach to (host, port)",
        "listen()    → mark as passive open",
        "accept()    → block; returns new socket when client connects",
        "recv()/send() → exchange data",
        "close()     → close connection socket",
        "close()     → close listening socket",
    ]
    for i, s in enumerate(steps, 1):
        print(f"  {C['send']}{i}.{C['reset']} {s}")

    section("TCP Client Lifecycle")
    steps2 = [
        "socket()    → create socket",
        "connect()   → initiate 3-way handshake to (server_host, port)",
        "send()/recv() → exchange data",
        "close()     → initiate 4-way teardown",
    ]
    for i, s in enumerate(steps2, 1):
        print(f"  {C['ack']}{i}.{C['reset']} {s}")

    section("UDP Server Lifecycle")
    steps3 = [
        "socket()       → create socket  (SOCK_DGRAM)",
        "bind()         → attach to (host, port)",
        "recvfrom()     → receive datagram + sender address",
        "sendto()       → send response back to sender address",
        "(repeat forever or until done)",
    ]
    for i, s in enumerate(steps3, 1):
        print(f"  {C['recv']}{i}.{C['reset']} {s}")

    section("UDP Client Lifecycle")
    steps4 = [
        "socket()       → create socket  (SOCK_DGRAM)",
        "sendto(data, (server_host, port))  → fire and forget",
        "recvfrom()     → wait for response (optional, set timeout!)",
        "(no close handshake needed)",
    ]
    for i, s in enumerate(steps4, 1):
        print(f"  {C['wait']}{i}.{C['reset']} {s}")

    section("Important Port Numbers (exam favourite)")
    ports = [
        (20, "FTP Data"),  (21, "FTP Control"), (22, "SSH"),
        (23, "Telnet"),    (25, "SMTP"),         (53, "DNS"),
        (67, "DHCP Server"),(68,"DHCP Client"),  (80, "HTTP"),
        (110,"POP3"),      (143,"IMAP"),          (443,"HTTPS"),
        (3306,"MySQL"),    (5432,"PostgreSQL"),   (6379,"Redis"),
    ]
    print()
    for port, name in ports:
        print(f"  {C['var']}{port:<6}{C['reset']} {name}")

    section("Byte Order (Network vs Host)")
    print(C["info"] + """
  Network byte order  =  Big-endian  (MSB first)
  Host byte order     =  Depends on CPU (x86 = Little-endian)

  Python helpers:
    socket.htons(x)   → host to network short  (16-bit)
    socket.htonl(x)   → host to network long   (32-bit)
    socket.ntohs(x)   → network to host short
    socket.ntohl(x)   → network to host long
    socket.inet_aton("1.2.3.4")   → packed binary IP
    socket.inet_ntoa(packed)      → dotted string IP
""")


# ══════════════════════════════════════════════════════════════
#  MINIMAL CODE TEMPLATES  (paste-ready for exam)
# ══════════════════════════════════════════════════════════════

def code_templates():
    banner("CODE TEMPLATES  –  Minimal exam-ready code")

    section("TCP Server")
    print(C["send"] + """
  import socket

  HOST, PORT = '127.0.0.1', 65432

  with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
      s.bind((HOST, PORT))
      s.listen()
      conn, addr = s.accept()
      with conn:
          print('Connected by', addr)
          while True:
              data = conn.recv(1024)
              if not data: break
              conn.sendall(data)          # echo back
""" + C["reset"])

    section("TCP Client")
    print(C["ack"] + """
  import socket

  HOST, PORT = '127.0.0.1', 65432

  with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
      s.connect((HOST, PORT))
      s.sendall(b'Hello, World')
      data = s.recv(1024)
      print('Received', data)
""" + C["reset"])

    section("UDP Server")
    print(C["send"] + """
  import socket

  HOST, PORT = '127.0.0.1', 65433

  with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
      s.bind((HOST, PORT))
      while True:
          data, addr = s.recvfrom(1024)
          print('From', addr, ':', data)
          s.sendto(data, addr)            # echo back
""" + C["reset"])

    section("UDP Client")
    print(C["ack"] + """
  import socket

  HOST, PORT = '127.0.0.1', 65433

  with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
      s.sendto(b'Hello UDP', (HOST, PORT))
      data, server = s.recvfrom(1024)
      print('Received', data)
""" + C["reset"])


# ══════════════════════════════════════════════════════════════
#  MAIN  –  menu driven
# ══════════════════════════════════════════════════════════════

def menu():
    options = {
        "1": ("TCP  – Visual walkthrough (handshake/teardown/segments)", tcp_visual),
        "2": ("TCP  – Real socket demo   (actual Python sockets)",       tcp_real_demo),
        "3": ("UDP  – Visual walkthrough (datagrams/comparison)",        udp_visual),
        "4": ("UDP  – Real socket demo   (actual Python sockets)",       udp_real_demo),
        "5": ("Socket Concepts & Exam Notes",                            socket_concepts),
        "6": ("Code Templates  (paste-ready TCP/UDP code)",              code_templates),
        "A": ("Run ALL  (full walkthrough)",                             run_all),
        "Q": ("Quit",                                                    None),
    }

    while True:
        print()
        print(C["header"] + "╔══════════════════════════════════════════╗")
        print(C["header"] + "║   SOCKET PROGRAMMING SIMULATOR           ║")
        print(C["header"] + "╚══════════════════════════════════════════╝" + C["reset"])
        for k, (name, _) in options.items():
            print(f"  {C['var']}{k:>2}{C['reset']}  {name}")
        print()
        choice = input(C["info"] + "  Select option: " + C["reset"]).strip().upper()

        if choice == "Q":
            print("Bye!")
            break
        elif choice in options:
            _, fn = options[choice]
            if fn:
                random.seed(42)
                fn()
        else:
            print(C["loss"] + "  Invalid choice.")


def run_all():
    for fn in [tcp_visual, tcp_real_demo, udp_visual, udp_real_demo,
               socket_concepts, code_templates]:
        random.seed(42)
        fn()
        print()


if __name__ == "__main__":
    menu()