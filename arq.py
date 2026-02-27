"""
arq.py - Stop-and-Wait, Go-Back-N, Selective Repeat ARQ
Run standalone:  python arq.py
"""
import random
from collections import deque
from core import (banner, section, log, divider, show_vars,
                  stats_table, Frame, Station, Channel, C)

# ──────────────────── helpers ────────────────────
def make_frames(n: int) -> list[Frame]:
    return [Frame(i % 8, f"D{i}") for i in range(n)]

def timeline(s_label: str, r_label: str, event: str, detail: str, color="info"):
    """Print a timeline row:  Sender ──event──► Receiver"""
    w = 14
    print(f"  {C['var']}{s_label:<{w}}{C['reset']}"
          f"{C[color]}{event:^26}{C['reset']}"
          f"{C['var']}{r_label}{C['reset']}  {detail}")

def tl_header(s="SENDER", r="RECEIVER"):
    print()
    print(f"  {C['header']}{s:<14}{'':^26}{r}{C['reset']}")
    print(C["info"] + "  " + "─" * 56)


# ══════════════════════════════════════════════════════
#  STOP-AND-WAIT ARQ
# ══════════════════════════════════════════════════════
def stop_and_wait(sender: Station, receiver: Station,
                  channel: Channel, num_frames: int = 6):
    """
    Sender sends one frame, waits for ACK before sending next.
    Sequence numbers: 0 and 1 (1-bit).
    Control vars: S (sender seq), R (receiver expected seq).
    """
    banner("STOP-AND-WAIT ARQ")
    print(C["info"] + f"  Sender={sender.name}  Receiver={receiver.name}"
          f"  |  Seq bits=1  |  Frames={num_frames}")
    tl_header(sender.name, receiver.name)

    S = 0     # sender's current sequence number
    R = 0     # receiver's expected sequence number

    frames = make_frames(num_frames)
    i = 0
    total_sent = total_retrans = 0

    while i < num_frames:
        frame = Frame(S, frames[i].data)
        show_vars(S=S, R=R)

        # ── Send ──
        timeline(f"S={S}", f"R={R}", f"──Frame {S}──►", "", "send")
        sender.sent += 1
        total_sent += 1

        # ── Channel: frame may be lost or corrupted ──
        arrived = channel.transmit(frame)

        if arrived is None:
            log("CHANNEL", f"Frame {S} LOST", "loss")
            timeline(f"S={S}", f"R={R}", "  ✗ LOST  ", "Timeout → retransmit", "loss")
            total_retrans += 1
            continue

        if arrived.corrupted:
            log("CHANNEL", f"Frame {S} CORRUPTED", "loss")
            timeline(f"S={S}", f"R={R}", "  ✗ CORRUPT", "Discarded at receiver", "loss")
            total_retrans += 1
            continue

        # ── Receiver checks sequence number ──
        if arrived.seq == R:
            log(receiver.name, f"Frame {S} accepted (seq={arrived.seq} == R={R})", "recv")
            receiver.received += 1
            ack_seq = (R + 1) % 2
            R = (R + 1) % 2
            show_vars(R=f"{R} (updated)")

            # ACK may be lost
            ack = channel.transmit(Frame(ack_seq, "", "ACK"))
            if ack is None:
                timeline(f"S={S}", f"R={R}", f"◄──ACK {ack_seq}── X", "ACK LOST → timeout", "loss")
                log(sender.name, "ACK lost → timeout → retransmit frame", "wait")
                total_retrans += 1
                continue

            timeline(f"S={S}", f"R={R}", f"◄──ACK {ack_seq}──", "", "ack")
            log(sender.name, f"ACK {ack_seq} received ✓", "success")
            S = (S + 1) % 2
            show_vars(S=f"{S} (updated)")
            i += 1

        else:
            log(receiver.name,
                f"Frame seq={arrived.seq} ≠ R={R} → DISCARD (duplicate)", "loss")
            # Resend last ACK so sender can advance
            ack_seq = R
            timeline(f"S={S}", f"R={R}", f"◄──ACK {ack_seq}──", "Duplicate ACK", "ack")
            # Sender receives duplicate ACK — advance S and move on
            log(sender.name, f"Duplicate ACK {ack_seq} received → advance S", "wait")
            S = (S + 1) % 2
            show_vars(S=f"{S} (updated)")
            i += 1

        divider()

    stats_table("Stop-and-Wait Statistics", {
        "Frames to send":        num_frames,
        "Total transmissions":   total_sent,
        "Retransmissions":       total_retrans,
        "Frames delivered":      receiver.received,
        "Efficiency":            f"{num_frames/max(total_sent,1)*100:.1f}%",
    })


# ══════════════════════════════════════════════════════
#  GO-BACK-N ARQ
# ══════════════════════════════════════════════════════
def go_back_n(sender: Station, receiver: Station,
              channel: Channel, num_frames: int = 8,
              window_size: int = 4, seq_bits: int = 3):
    """
    Sender window = window_size (≤ 2^m - 1).
    Receiver window = 1 (expects frames in order).
    On error: go back and resend from the lost frame.
    Control vars: S_F (first outstanding), S (last sent), S_L (last allowed).
    """
    banner("GO-BACK-N ARQ")
    m = seq_bits
    max_seq = 2 ** m       # 0 … max_seq-1
    assert window_size <= max_seq - 1, "window_size must be ≤ 2^m - 1"

    print(C["info"] + f"  m={m}  max_seq={max_seq}  window={window_size}"
          f"  |  Frames={num_frames}")
    tl_header(sender.name, receiver.name)

    frames = make_frames(num_frames)
    SF  = 0    # first outstanding (unACKed) frame
    S   = -1   # last sent (starts before first)
    SL  = window_size - 1  # last allowed to send

    R   = 0    # receiver expected seq

    total_sent = total_retrans = 0
    delivered  = 0
    i = 0       # index into frames[]

    def can_send():
        # Window not full: next to send is S+1, must be within window
        nxt = (S + 1) % max_seq
        # Window: SF … SL (circular)
        if SF <= SL:
            return SF <= nxt <= SL
        else:
            return nxt >= SF or nxt <= SL

    while delivered < num_frames:
        # ── Send as many frames as window allows ──
        while can_send() and i < num_frames:
            S = (S + 1) % max_seq
            frame = Frame(S, frames[i].data)
            section(f"SEND  Frame {S}  [window SF={SF} S={S} SL={SL}]")
            show_vars(SF=SF, S=S, SL=SL, R=R)
            timeline(sender.name, receiver.name,
                     f"──Frame {S}──►", "", "send")
            sender.sent += 1
            total_sent += 1

            # ── Simulate channel ──
            lose = random.random() < channel.loss_prob
            if lose:
                timeline(sender.name, receiver.name,
                         "  ✗ LOST  ", f"Frame {S} lost in transit", "loss")
                i += 1
                continue

            # ── Receiver ──
            if S == R:
                log(receiver.name, f"Frame {S} accepted (R={R})", "recv")
                ack_seq = (R + 1) % max_seq
                R = ack_seq
                delivered += 1
                show_vars(R=f"{R} (updated)")

                ack = channel.transmit(Frame(ack_seq, "", "ACK"))
                if ack is None:
                    timeline(sender.name, receiver.name,
                             f"◄──ACK {ack_seq}──X", "ACK lost", "loss")
                else:
                    timeline(sender.name, receiver.name,
                             f"◄──ACK {ack_seq}──", "", "ack")
                    log(sender.name, f"ACK {ack_seq} → slide window", "success")
                    SF = ack_seq
                    SL = (SF + window_size - 1) % max_seq
                    show_vars(SF=SF, S=S, SL=SL)
            else:
                log(receiver.name,
                    f"Frame {S} out of order (expected R={R}) → DISCARD", "loss")
                # Receiver is silent; sender timer will expire

            i += 1

        # ── Timer expiry: go back and resend from SF ──
        if delivered < num_frames:
            section(f"TIMEOUT – Go back to SF={SF}")
            log(sender.name, f"Timer expired! Going back to frame {SF}", "wait")
            # Reset: resend from SF
            resend_start = SF
            i_reset = resend_start  # simplified: resend from SF
            S = (SF - 1) % max_seq
            i = resend_start % num_frames
            total_retrans += (SL - SF + 1) % max_seq + 1
            divider()

    stats_table("Go-Back-N Statistics", {
        "Window size":           window_size,
        "Sequence bits (m)":     m,
        "Frames delivered":      delivered,
        "Total transmissions":   total_sent,
        "Retransmissions":       total_retrans,
    })


# ══════════════════════════════════════════════════════
#  SELECTIVE REPEAT ARQ
# ══════════════════════════════════════════════════════
def selective_repeat(sender: Station, receiver: Station,
                     channel: Channel, num_frames: int = 8,
                     window_size: int = 4, seq_bits: int = 3):
    """
    Sender window = window_size (≤ 2^m / 2).
    Receiver window = window_size (buffers out-of-order frames).
    On error: only the damaged frame is resent (NAK).
    Control vars: Sender SF, S, SL | Receiver RF, RL.
    """
    banner("SELECTIVE REPEAT ARQ")
    m = seq_bits
    max_seq = 2 ** m
    assert window_size <= max_seq // 2, "window must be ≤ 2^m / 2"

    print(C["info"] + f"  m={m}  max_seq={max_seq}  window={window_size}"
          f"  |  Frames={num_frames}")
    tl_header(sender.name, receiver.name)

    frames = make_frames(num_frames)

    # Sender state
    SF   = 0
    S    = -1
    SL   = window_size - 1

    # Receiver state
    RF   = 0
    RL   = window_size - 1
    recv_buf: dict[int, Frame] = {}     # buffered out-of-order frames

    total_sent = total_retrans = 0
    delivered  = 0
    i = 0

    def sender_window_has_room():
        nxt = (S + 1) % max_seq
        if SF <= SL:
            return SF <= nxt <= SL
        return nxt >= SF or nxt <= SL

    def in_receiver_window(seq):
        if RF <= RL:
            return RF <= seq <= RL
        return seq >= RF or seq <= RL

    nak_pending: set[int] = set()   # frames receiver wants resent

    while delivered < num_frames:

        # ── Re-send NAK frames first ──
        if nak_pending:
            resend_seq = nak_pending.pop()
            section(f"RESEND (NAK) Frame {resend_seq}")
            log(sender.name, f"NAK received → resending frame {resend_seq} only", "wait")
            frame = Frame(resend_seq, f"D{resend_seq}")
            timeline(sender.name, receiver.name,
                     f"──Frame {resend_seq}──►", "(resent)", "send")
            sender.sent += 1
            total_sent += 1
            total_retrans += 1

            arrived = channel.transmit(frame)
            if arrived and not arrived.corrupted and in_receiver_window(arrived.seq):
                recv_buf[arrived.seq] = arrived
                log(receiver.name, f"Buffered resent frame {arrived.seq}", "recv")
                # deliver in-order
                while RF in recv_buf:
                    log(receiver.name, f"Delivering frame {RF} to upper layer ✓", "success")
                    del recv_buf[RF]
                    delivered += 1
                    RF = (RF + 1) % max_seq
                    RL = (RF + window_size - 1) % max_seq
                    ack = (RF) % max_seq
                    timeline(sender.name, receiver.name,
                             f"◄──ACK {ack}──", "", "ack")
                    SF = ack
                    SL = (SF + window_size - 1) % max_seq
                    show_vars(SF=SF, S=S, SL=SL, RF=RF, RL=RL)
            continue

        # ── Send new frames ──
        if not sender_window_has_room() or i >= num_frames:
            # Simulate timer expiry for unacked frames
            section("TIMEOUT – waiting for ACK / NAK")
            # In real SR, sender just waits; we force a NAK on SF
            nak_pending.add(SF % num_frames)
            continue

        S = (S + 1) % max_seq
        frame = Frame(S, frames[i].data)
        section(f"SEND Frame {S}  [SF={SF} S={S} SL={SL}] | [RF={RF} RL={RL}]")
        show_vars(SF=SF, S=S, SL=SL, RF=RF, RL=RL)
        timeline(sender.name, receiver.name, f"──Frame {S}──►", "", "send")
        sender.sent += 1
        total_sent += 1

        # Channel
        lose = random.random() < channel.loss_prob
        if lose:
            timeline(sender.name, receiver.name,
                     "  ✗ LOST  ", f"Frame {S} lost", "loss")
            i += 1
            # Receiver will NAK when it notices the gap
            nak_pending.add(S)
            continue

        arrived = channel.transmit(frame)
        if arrived and arrived.corrupted:
            log(receiver.name, f"Frame {S} corrupted → sending NAK {S}", "loss")
            timeline(sender.name, receiver.name, f"◄──NAK {S}──", "", "loss")
            nak_pending.add(S)
            i += 1
            continue

        # ── Receiver accepts frame ──
        if in_receiver_window(S):
            recv_buf[S] = arrived
            log(receiver.name, f"Frame {S} buffered in receiver window [{RF}..{RL}]", "recv")

            # Deliver consecutive in-order frames
            while RF in recv_buf:
                log(receiver.name, f"Frame {RF} delivered to upper layer ✓", "success")
                del recv_buf[RF]
                delivered += 1
                RF = (RF + 1) % max_seq
                RL = (RF + window_size - 1) % max_seq

            ack_seq = RF % max_seq
            ack = channel.transmit(Frame(ack_seq, "", "ACK"))
            if ack:
                timeline(sender.name, receiver.name,
                         f"◄──ACK {ack_seq}──", "", "ack")
                log(sender.name, f"ACK {ack_seq} → slide sender window", "success")
                SF = ack_seq
                SL = (SF + window_size - 1) % max_seq
                show_vars(SF=SF, S=S, SL=SL, RF=RF, RL=RL)
        else:
            log(receiver.name,
                f"Frame {S} outside receiver window [{RF}..{RL}] → discard", "loss")
        i += 1

    stats_table("Selective Repeat Statistics", {
        "Window size":           window_size,
        "Sequence bits (m)":     m,
        "Frames delivered":      delivered,
        "Total transmissions":   total_sent,
        "Retransmissions":       total_retrans,
    })


# ══════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════
if __name__ == "__main__":
    random.seed(99)

    # ── Stop-and-Wait ──
    sA, rA = Station("A"), Station("B")
    ch1 = Channel(loss_prob=0.2, corrupt_prob=0.1)
    stop_and_wait(sA, rA, ch1, num_frames=6)
    print()

    # ── Go-Back-N ──
    sB, rB = Station("A"), Station("B")
    ch2 = Channel(loss_prob=0.2, corrupt_prob=0.0)
    go_back_n(sB, rB, ch2, num_frames=8, window_size=4, seq_bits=3)
    print()

    # ── Selective Repeat ──
    sC, rC = Station("A"), Station("B")
    ch3 = Channel(loss_prob=0.2, corrupt_prob=0.1)
    selective_repeat(sC, rC, ch3, num_frames=8, window_size=4, seq_bits=3)
    print()
