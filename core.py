"""
core.py - Shared base classes for all network protocol simulations
"""
import random
import time
from colorama import Fore, Back, Style, init

init(autoreset=True)

# ─────────────────────────── COLORS ───────────────────────────
C = {
    "header":  Fore.CYAN + Style.BRIGHT,
    "send":    Fore.GREEN + Style.BRIGHT,
    "recv":    Fore.YELLOW + Style.BRIGHT,
    "ack":     Fore.MAGENTA + Style.BRIGHT,
    "loss":    Fore.RED + Style.BRIGHT,
    "collide": Fore.RED + Back.WHITE + Style.BRIGHT,
    "wait":    Fore.BLUE + Style.BRIGHT,
    "success": Fore.GREEN + Back.BLACK + Style.BRIGHT,
    "abort":   Fore.RED + Back.BLACK + Style.BRIGHT,
    "info":    Fore.WHITE + Style.DIM,
    "stat":    Fore.CYAN,
    "var":     Fore.YELLOW,
    "reset":   Style.RESET_ALL,
}

# ─────────────────────────── DISPLAY HELPERS ───────────────────────────
def banner(title: str):
    w = 60
    print()
    print(C["header"] + "═" * w)
    print(C["header"] + f"  {title}")
    print(C["header"] + "═" * w + C["reset"])

def section(title: str):
    print(C["info"] + f"\n  ── {title} ──")

def log(tag: str, msg: str, color_key: str = "info"):
    tag_str = f"[{tag:<12}]"
    print(f"  {C[color_key]}{tag_str}{C['reset']} {msg}")

def divider():
    print(C["info"] + "  " + "─" * 56)

def show_vars(**kwargs):
    parts = []
    for k, v in kwargs.items():
        parts.append(f"{C['var']}{k}={C['reset']}{v}")
    print("  " + "  ".join(parts))

def stats_table(title: str, data: dict):
    print()
    print(C["stat"] + f"  ┌── {title} " + "─" * (40 - len(title)) + "┐")
    for k, v in data.items():
        print(C["stat"] + f"  │  {k:<30} {str(v):>8}  │")
    print(C["stat"] + "  └" + "─" * 44 + "┘")


# ─────────────────────────── FRAME ───────────────────────────
class Frame:
    """A data frame with sequence number and simple error simulation."""
    def __init__(self, seq: int, data: str, frame_type: str = "DATA"):
        self.seq = seq
        self.data = data
        self.frame_type = frame_type   # DATA | ACK | NAK
        self.corrupted = False

    def corrupt(self):
        self.corrupted = True

    def __repr__(self):
        t = self.frame_type
        s = self.seq
        if self.corrupted:
            return f"{C['loss']}[{t} seq={s} CORRUPTED]{C['reset']}"
        if t == "ACK":
            return f"{C['ack']}[ACK {s}]{C['reset']}"
        if t == "NAK":
            return f"{C['loss']}[NAK {s}]{C['reset']}"
        return f"{C['send']}[DATA seq={s} '{self.data}']{C['reset']}"


# ─────────────────────────── CHANNEL ───────────────────────────
class Channel:
    """
    Simulated transmission channel.
    loss_prob   : probability a frame is lost entirely
    corrupt_prob: probability a frame arrives corrupted
    """
    def __init__(self, loss_prob: float = 0.0, corrupt_prob: float = 0.0):
        self.loss_prob = loss_prob
        self.corrupt_prob = corrupt_prob
        self.busy = False          # used by CSMA variants
        self.collision = False

    def transmit(self, frame: Frame) -> Frame | None:
        """Returns None on loss, corrupted Frame on corruption, else Frame."""
        if random.random() < self.loss_prob:
            return None
        if random.random() < self.corrupt_prob:
            frame.corrupt()
        return frame

    def sense(self) -> bool:
        """Returns True if channel is idle."""
        return not self.busy


# ─────────────────────────── BASE STATION ───────────────────────────
class Station:
    """Base station used by all protocols."""
    def __init__(self, name: str):
        self.name = name
        self.sent = 0
        self.received = 0
        self.retransmissions = 0
        self.collisions = 0

    def __repr__(self):
        return f"Station({self.name})"
