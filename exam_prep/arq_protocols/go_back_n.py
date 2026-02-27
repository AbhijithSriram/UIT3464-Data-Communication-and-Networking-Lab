"""
GO-BACK-N ARQ  -  Sliding Window Protocol
==========================================

CONCEPT
-------
  Sender can have up to W = (2^n - 1) unacknowledged frames in flight.
  (n = number of sequence number bits; e.g. n=3 -> seqs 0-7, W_max=7)

  RECEIVER:
    Only accepts frames IN ORDER.
    If frame k is bad/lost, receiver discards frames k+1, k+2, ... even
    if they arrive intact (no receiver-side buffering for out-of-order).
    Sends NAK(k) back.

  SENDER on NAK(k) or timeout:
    Goes BACK to frame k and retransmits EVERYTHING from k onwards.
    This is the "Go-Back-N" behaviour.

  CUMULATIVE ACK: ACK(n) means frames 0..n all received correctly.

  WINDOW CONSTRAINT: window size W <= 2^n - 1
    (If W = 2^n the receiver can't distinguish a retransmit from a new frame)

CONTROL VARIABLES
  WINDOW   int    sender window size (<= 2^SEQ_BITS - 1)
  SEQ_BITS int    bits for sequence numbers (seqs 0 .. 2^SEQ_BITS - 1)
  TIMEOUT  int    slots before timer fires for oldest unACK'd frame
  ERR_POS  list   frame numbers to simulate as "lost/corrupted" for demo

PROGRAM VARIABLES  (sender)
  base        int    oldest unacknowledged frame sequence number
  next_seq    int    next frame to send
  timer       int    countdown timer for oldest in-flight frame
  window_buf  dict   {seq: frame_data} frames sent but not yet ACK'd

PROGRAM VARIABLES  (receiver)
  expected    int    next in-order sequence number receiver wants
"""

import random
from collections import OrderedDict

# ─── control variables ────────────────────────────────────────────────────────
TOTAL_FRAMES = 10       # total data frames to send
SEQ_BITS     = 3        # 3-bit seq -> seqs 0-7
SEQ_COUNT    = 2 ** SEQ_BITS          # 8 distinct sequence numbers
WINDOW       = SEQ_COUNT - 1          # W_max = 7  (constraint: W <= 2^n - 1)
TIMEOUT      = 5        # slots before retransmitting from base
ERR_POS      = {2, 6}  # force errors on FIRST send of these frame indices (cleared after 1 use)

# ─── helpers ──────────────────────────────────────────────────────────────────

def seq(n):
    """Wrap sequence number to [0 .. SEQ_COUNT-1]."""
    return n % SEQ_COUNT

def in_window(s, base, window):
    """Check if seq s is inside the sender's window [base .. base+W-1] (mod)."""
    return ((s - base) % SEQ_COUNT) < window

# ─── simulation ───────────────────────────────────────────────────────────────

def simulate():
    # ── program variables ──────────────────────────────────────────────────────
    base       = 0          # sender: oldest unACK'd seq
    next_seq   = 0          # sender: next seq to send
    timer      = TIMEOUT    # countdown for oldest frame

    window_buf = OrderedDict()   # {seq_no: frame_label}  (sent, not ACK'd)

    expected   = 0          # receiver: next in-order seq
    received   = []         # frames successfully delivered (in order)

    frame_id   = 0          # logical frame counter (0..TOTAL_FRAMES-1)
    total_tx   = 0          # total transmissions (data frames, incl. retransmits)
    err_set    = set(ERR_POS)  # mutable copy: errors fire once then are removed

    print("=" * 70)
    print(f"  GO-BACK-N ARQ  (window={WINDOW}, seq bits={SEQ_BITS}, seqs 0-{SEQ_COUNT-1})")
    print(f"  Forced errors on frames: {sorted(ERR_POS)}")
    print("=" * 70)
    print(f"{'Step':>5}  Action")
    print("-" * 70)

    step = 0
    while len(received) < TOTAL_FRAMES and step < 200:
        step += 1

        # ── SENDER: fill window ──────────────────────────────────────────────
        while len(window_buf) < WINDOW and frame_id < TOTAL_FRAMES:
            s             = seq(next_seq)
            label         = f"F{frame_id}(s={s})"
            window_buf[s] = label
            print(f"{step:>5}  SEND {label}   window={list(window_buf.keys())}  base={seq(base)}")

            # ── CHANNEL + RECEIVER ────────────────────────────────────────────
            corrupted = (frame_id in err_set)
            if corrupted:
                err_set.discard(frame_id)   # fire error only once per frame_id
            total_tx += 1

            if corrupted:
                print(f"{'':>5}  --> LOST/CORRUPTED   receiver sends NAK({s})")
                # Receiver sends NAK; sender must retransmit from this seq
                # Drain window — Go-Back-N: retransmit from base on NAK
                print(f"{'':>5}  GO BACK to seq={seq(base)}  (retransmit window)")
                # Reset next_seq to base so window is refilled from base
                next_seq   = base
                window_buf = OrderedDict()
                frame_id   = len(received)   # restart frame_id from last delivered
                break   # exit the fill-window loop; retransmit on next step
            else:
                if s == expected:
                    # In-order delivery
                    received.append(label)
                    print(f"{'':>5}  --> RECEIVED OK  ACK({s}) cumulative  delivered={len(received)}")
                    expected = seq(expected + 1)
                    # Slide the window: remove all consecutively ACK'd frames
                    # (cumulative ACK — all up to s are acknowledged)
                    while window_buf and seq(base) != expected:
                        del window_buf[seq(base)]
                        base = seq(base + 1)
                    timer = TIMEOUT    # reset timer
                else:
                    # Out-of-order frame — DISCARD (Go-Back-N rule)
                    print(f"{'':>5}  --> OUT-OF-ORDER (expected {expected}, got {s}) DISCARDED")

            next_seq  = seq(next_seq + 1)
            frame_id += 1

        # ── TIMEOUT check ────────────────────────────────────────────────────
        if window_buf:
            timer -= 1
            if timer <= 0:
                print(f"{step:>5}  TIMEOUT — go back to base seq={seq(base)}, retransmit window")
                next_seq   = base
                window_buf = OrderedDict()
                frame_id   = len(received)
                timer      = TIMEOUT

    print("-" * 70)
    efficiency = (len(received) / total_tx) * 100 if total_tx else 0
    print(f"  Frames delivered    : {len(received)}")
    print(f"  Total transmissions : {total_tx}  (includes retransmits)")
    print(f"  Efficiency          : {efficiency:.1f}%")
    print()
    print("  KEY EXAM POINTS:")
    print(f"  - Receiver DISCARDS out-of-order frames (no buffering)")
    print(f"  - Window size W <= 2^n-1  ->  here W={WINDOW}, n={SEQ_BITS}")
    print(f"  - One error causes retransmission of up to W frames")


if __name__ == '__main__':
    simulate()
