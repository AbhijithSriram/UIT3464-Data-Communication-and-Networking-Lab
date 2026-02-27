"""
STOP-AND-WAIT ARQ  -  Automatic Repeat reQuest
================================================

CONCEPT
-------
  The SIMPLEST sliding-window protocol: window size = 1.
  Sender sends one frame and STOPS.
  Waits for ACK (positive) or NAK (negative) or timeout.
  Only then sends the next frame.

  SEQUENCE NUMBERS: alternates between 0 and 1 only (1-bit sequence number).
    This prevents the receiver from confusing a retransmit with a new frame.

  STATES (sender):
    SEND_0 -> wait for ACK0 -> SEND_1 -> wait for ACK1 -> SEND_0 -> ...

  EFFICIENCY = T_frame / (T_frame + 2·T_propagation)
    Very poor for long-delay links (satellite, etc.)

CONTROL VARIABLES  (protocol constants)
  WINDOW_SIZE = 1          (this is what makes it Stop-and-Wait)
  TIMEOUT     = 3 slots    how long to wait before assuming frame is lost
  ERROR_PROB  = 0.3        probability a frame is corrupted in transit

PROGRAM VARIABLES  (change during execution)
  next_seq    int    next sequence number to use (0 or 1)
  expected    int    sequence number receiver expects (0 or 1)
  timer       int    counts down while waiting for ACK
  sent        dict   frame sent but not yet ACK'd {seq: frame_data}
"""

import random

# ─── control variables ────────────────────────────────────────────────────────
FRAMES_TO_SEND = 8       # how many data frames to transmit
TIMEOUT        = 3       # slots before retransmit
ERROR_PROB     = 0.25    # P(frame arrives corrupted or lost)
SEED           = 5

# ─── simulation ───────────────────────────────────────────────────────────────

def corrupt(prob):
    """Return True if frame is corrupted (simulate channel error)."""
    return random.random() < prob

def simulate():
    random.seed(SEED)

    # ── program variables ──────────────────────────────────────────────────────
    next_seq  = 0       # sender's next sequence number (0 or 1)
    expected  = 0       # receiver's expected sequence number
    timer     = 0       # counts down from TIMEOUT when waiting for ACK
    waiting   = False   # True when sender has sent a frame and is waiting

    sent_frame = None   # the frame currently in-flight
    frame_id   = 0      # which logical frame (0..N-1) we're on

    total_tx   = 0      # total transmissions (including retransmits)
    total_ok   = 0      # successfully delivered frames

    print("=" * 65)
    print("  STOP-AND-WAIT ARQ SIMULATION")
    print(f"  Frames={FRAMES_TO_SEND}, Timeout={TIMEOUT}, Error P={ERROR_PROB}")
    print("  Sequence numbers: 0 and 1 only (1-bit)")
    print("=" * 65)
    print(f"{'Slot':>5}  {'Sender':^28}  {'Receiver':^20}")
    print("-" * 65)

    slot = 0
    while total_ok < FRAMES_TO_SEND and slot < 200:
        sender_msg   = ""
        receiver_msg = ""

        if not waiting:
            # ── Sender: send frame with current sequence number ──────────────
            sent_frame  = f"Frame[{frame_id}](seq={next_seq})"
            timer       = TIMEOUT
            waiting     = True
            total_tx   += 1
            sender_msg  = f"SEND {sent_frame}"

            # ── Channel: corrupt? ─────────────────────────────────────────────
            if corrupt(ERROR_PROB):
                receiver_msg = f"CORRUPTED — send NAK{next_seq}"
                nak_back     = True
            else:
                nak_back     = False
                if next_seq == expected:
                    # Frame received in order -> deliver and send ACK
                    receiver_msg = f"OK -> deliver, ACK{next_seq}"
                    ack_seq      = next_seq
                    ack_ok       = True
                else:
                    # Wrong sequence (duplicate retransmit already ACK'd)
                    receiver_msg = f"Duplicate seq {next_seq} -> discard, re-ACK{expected^1}"
                    ack_seq      = expected ^ 1
                    ack_ok       = False

            print(f"{slot:>5}  {sender_msg:<28}  {receiver_msg}")

            # Process ACK/NAK from receiver (in same slot for simplicity)
            if not nak_back and ack_ok:
                total_ok  += 1
                expected   = expected ^ 1   # flip: 0->1 or 1->0
                next_seq   = next_seq  ^ 1
                frame_id  += 1
                waiting    = False
                print(f"{'':>5}  {'ACK received -> ready for next':^28}")
            elif nak_back:
                print(f"{'':>5}  {'NAK -> will retransmit':^28}")
                waiting = True

        else:
            # ── Sender: waiting but NAK came or timeout ──────────────────────
            timer -= 1
            if timer <= 0:
                sender_msg = f"TIMEOUT -> retransmit {sent_frame}"
                waiting    = False   # retransmit on next slot
                print(f"{slot:>5}  {sender_msg}")

        slot += 1

    print("-" * 65)
    efficiency = (total_ok / total_tx) * 100 if total_tx else 0
    print(f"  Frames delivered    : {total_ok}")
    print(f"  Total transmissions : {total_tx}  (includes retransmits)")
    print(f"  Efficiency          : {efficiency:.1f}%")
    print(f"  Wasted transmissions: {total_tx - total_ok}")


if __name__ == '__main__':
    simulate()
