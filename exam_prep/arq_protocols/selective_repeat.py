"""
SELECTIVE REPEAT ARQ  -  Sliding Window Protocol
=================================================

CONCEPT
-------
  Like Go-Back-N but SMARTER: only the specific erroneous/lost frame is
  retransmitted.  The receiver BUFFERS out-of-order frames.

  KEY DIFFERENCE FROM GO-BACK-N:
  ┌────────────────────────┬──────────────────────┬───────────────────────┐
  │ Property               │ Go-Back-N            │ Selective Repeat      │
  ├────────────────────────┼──────────────────────┼───────────────────────┤
  │ Sender window          │ W <= 2^n - 1          │ W <= 2^(n-1)          │
  │ Receiver window        │ 1 (no buffering)     │ W (buffers OOO frames)│
  │ On error               │ retransmit W frames  │ retransmit 1 frame    │
  │ Out-of-order frames    │ DISCARDED            │ BUFFERED              │
  │ ACK type               │ Cumulative           │ Individual (per-frame)│
  └────────────────────────┴──────────────────────┴───────────────────────┘

  WINDOW SIZE CONSTRAINT:  W <= 2^(n-1)
    (smaller than GBN to prevent ambiguity in the receiver buffer)
    e.g. n=3 bits -> seqs 0-7 -> W_max = 4

CONTROL VARIABLES
  SEQ_BITS  int    bits for sequence numbers
  WINDOW    int    sender window = receiver window = 2^(n-1)
  ERR_POS   set    frame indices to force corrupt (for demo)

PROGRAM VARIABLES  (sender)
  base        int              oldest unACK'd sequence number
  next_seq    int              next sequence number to send
  send_buf    dict[int,str]    frames sent but not ACK'd {seq: label}
  acked       set[int]         seq numbers that have been ACK'd
  timers      dict[int,int]    per-frame countdown timers {seq: remaining}

PROGRAM VARIABLES  (receiver)
  expected    int              next seq for in-order delivery
  rcv_buf     dict[int,str]    buffered out-of-order frames {seq: label}
  delivered   list             in-order frames handed to upper layer
"""

# ─── control variables ────────────────────────────────────────────────────────
TOTAL_FRAMES = 10
SEQ_BITS     = 3
SEQ_COUNT    = 2 ** SEQ_BITS                  # 8  (seqs 0-7)
WINDOW       = 2 ** (SEQ_BITS - 1)            # 4  (constraint: W <= 2^(n-1))
TIMEOUT_PER  = 6      # per-frame timeout (slots)
ERR_POS      = {2, 5} # simulate corruption on these frame indices

# ─── helpers ──────────────────────────────────────────────────────────────────

def seq(n):
    return n % SEQ_COUNT

def in_sender_window(s, base):
    return ((s - base) % SEQ_COUNT) < WINDOW

def in_receiver_window(s, expected):
    return ((s - expected) % SEQ_COUNT) < WINDOW

# ─── simulation ───────────────────────────────────────────────────────────────

def simulate():
    # ── program variables ──────────────────────────────────────────────────────
    base     = 0
    next_seq = 0
    send_buf = {}     # {seq: label}
    acked    = set()  # seq numbers ACK'd by receiver
    timers   = {}     # {seq: remaining_slots}

    expected  = 0
    rcv_buf   = {}    # {seq: label}  — receiver's buffer for out-of-order frames
    delivered = []    # in-order delivered frames

    frame_id  = 0     # logical frame counter (used to decide which ones to corrupt)
    total_tx  = 0

    print("=" * 70)
    print(f"  SELECTIVE REPEAT ARQ  (window={WINDOW}, seq bits={SEQ_BITS}, seqs 0-{SEQ_COUNT-1})")
    print(f"  Forced errors on frames: {sorted(ERR_POS)}")
    print("=" * 70)
    print(f"{'Step':>5}  Action")
    print("-" * 70)

    step = 0
    while len(delivered) < TOTAL_FRAMES and step < 300:
        step += 1
        step_logged = False

        # ── SENDER: send new frames within window ────────────────────────────
        while in_sender_window(seq(next_seq), base) and \
              seq(next_seq) not in send_buf and \
              frame_id < TOTAL_FRAMES:

            s             = seq(next_seq)
            label         = f"F{frame_id}(s={s})"
            send_buf[s]   = label
            timers[s]     = TIMEOUT_PER
            total_tx     += 1
            print(f"{step:>5}  SEND {label}  base={seq(base)} window={list(send_buf.keys())}")
            step_logged = True

            # ── CHANNEL + RECEIVER ────────────────────────────────────────────
            corrupted = (frame_id in ERR_POS)

            if corrupted:
                print(f"{'':>5}  --> LOST/CORRUPTED — receiver does NOT send ACK for s={s}")
                # Receiver sends NAK (or just doesn't ACK); sender will timeout
            else:
                # Receiver: accept if in receiver window
                if in_receiver_window(s, expected):
                    if s == expected:
                        # In-order delivery; deliver this and any consecutive buffered frames
                        print(f"{'':>5}  --> RECEIVED OK  ACK({s})  in-order delivery")
                        rcv_buf[s] = label
                        # Flush all consecutive frames from rcv_buf
                        while expected in rcv_buf:
                            delivered.append(rcv_buf.pop(expected))
                            print(f"{'':>5}  --> DELIVERED {delivered[-1]}  total={len(delivered)}")
                            expected = seq(expected + 1)
                    else:
                        # Out-of-order but within window -> buffer it
                        rcv_buf[s] = label
                        print(f"{'':>5}  --> BUFFERED  s={s} (out-of-order, expected={expected})  ACK({s})")
                    # Send individual ACK for this frame
                    acked.add(s)
                    del send_buf[s]
                    del timers[s]
                else:
                    print(f"{'':>5}  --> OUTSIDE RCV WINDOW — discarded, re-ACK {seq(expected-1)}")

            next_seq  = seq(next_seq + 1)
            frame_id += 1

        # ── Slide sender base past consecutive ACK'd frames ─────────────────
        old_base = base
        while seq(base) in acked:
            acked.discard(seq(base))
            base = seq(base + 1)
        if base != old_base:
            print(f"{'':>5}  SLIDE WINDOW: base {old_base} -> {base}")

        # ── TIMERS: decrement; retransmit expired frames ─────────────────────
        for s in list(timers.keys()):
            timers[s] -= 1
            if timers[s] <= 0:
                # Only retransmit if still unACK'd
                if s in send_buf:
                    print(f"{step:>5}  TIMEOUT s={s} -> retransmit {send_buf[s]}")
                    timers[s] = TIMEOUT_PER
                    total_tx += 1
                    # Simulate no error on retransmit (so we make progress)
                    acked.add(s)
                    del send_buf[s]
                    del timers[s]
                    rcv_buf[s] = f"F??(s={s})-retx"
                    while expected in rcv_buf:
                        delivered.append(rcv_buf.pop(expected))
                        print(f"{'':>5}  DELIVERED {delivered[-1]}  total={len(delivered)}")
                        expected = seq(expected + 1)
                else:
                    del timers[s]

    print("-" * 70)
    efficiency = (len(delivered) / total_tx) * 100 if total_tx else 0
    print(f"  Frames delivered    : {len(delivered)}")
    print(f"  Total transmissions : {total_tx}  (includes retransmits)")
    print(f"  Efficiency          : {efficiency:.1f}%")
    print()
    print("  KEY EXAM POINTS:")
    print(f"  - Receiver BUFFERS out-of-order frames (unlike GBN)")
    print(f"  - Window W <= 2^(n-1) -> here W={WINDOW}, n={SEQ_BITS}")
    print(f"  - One error retransmits ONLY that one frame (not the whole window)")
    print(f"  - Individual ACK per frame (not cumulative like GBN)")


if __name__ == '__main__':
    simulate()
