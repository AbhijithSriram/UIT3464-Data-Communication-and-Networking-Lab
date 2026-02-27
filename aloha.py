"""
aloha.py - Pure ALOHA and Slotted ALOHA simulation
Run standalone:  python aloha.py
"""
import random
from core import (banner, section, log, divider, show_vars,
                  stats_table, Frame, Station, Channel, C)

K_MAX = 15
NUM_FRAMES = 5        # frames each station wants to send


# ══════════════════════════════════════════════════════
#  PURE ALOHA
# ══════════════════════════════════════════════════════
def pure_aloha(stations: list[Station], channel: Channel, loss_prob=0.3):
    """
    Each station tries to send whenever it wants.
    If two stations transmit simultaneously → collision.
    Uses binary exponential back-off.
    """
    banner("PURE ALOHA")
    print(C["info"] + f"  Stations: {[s.name for s in stations]}"
          f"  |  loss_prob={loss_prob}  |  K_max={K_MAX}")
    divider()

    # Build a queue: list of (station_index, frame_seq, data)
    queue = []
    for idx, st in enumerate(stations):
        for seq in range(NUM_FRAMES):
            queue.append((idx, seq, f"D{seq}"))

    random.shuffle(queue)     # random arrival order

    total_sent = 0
    total_success = 0
    total_collisions = 0
    total_aborted = 0

    # Process each frame independently (simplified time model)
    for (idx, seq, data) in queue:
        st = stations[idx]
        frame = Frame(seq, data)
        K = 0
        section(f"Station {st.name}  →  Frame {seq}")

        while True:
            # ── Transmit ──
            log(st.name, f"Sending {frame}", "send")
            show_vars(K=K)
            total_sent += 1
            st.sent += 1

            # Simulate collision: if another random station also "rolls" to transmit
            collision = random.random() < 0.3   # 30% chance another station clashes

            if collision:
                total_collisions += 1
                st.collisions += 1
                log(st.name, "💥 COLLISION detected!", "collide")
                K += 1
                show_vars(K=f"{K} (incremented)")

                if K > K_MAX:
                    log(st.name, "K > K_max → ABORT", "abort")
                    total_aborted += 1
                    break

                R = random.randint(0, (2 ** K) - 1)
                T_B = R  # back-off slots (symbolic)
                log(st.name, f"Back-off: R={R}, T_B={T_B} slots → waiting…", "wait")
                continue

            # ── Channel transmission (loss/corrupt) ──
            arrived = channel.transmit(Frame(seq, data))
            if arrived is None:
                log(st.name, "📭 Frame LOST in channel", "loss")
                K += 1
                if K > K_MAX:
                    log(st.name, "K > K_max → ABORT", "abort")
                    total_aborted += 1
                    break
                R = random.randint(0, (2 ** K) - 1)
                log(st.name, f"Timeout. K={K}, R={R}, waiting T_B={R}…", "wait")
                continue

            if arrived.corrupted:
                log(st.name, f"Frame arrived {arrived} → discarded", "loss")
                K += 1
                if K > K_MAX:
                    log(st.name, "K > K_max → ABORT", "abort")
                    total_aborted += 1
                    break
                continue

            # ── ACK ──
            log("Receiver", f"Frame {seq} received ✓ → sending ACK {seq+1}", "recv")
            log(st.name, f"ACK {seq+1} received ✓ → SUCCESS", "success")
            total_success += 1
            st.received += 1
            break

        divider()

    stats_table("Pure ALOHA Statistics", {
        "Total transmissions":  total_sent,
        "Successful deliveries": total_success,
        "Collisions":           total_collisions,
        "Aborted frames":       total_aborted,
        "Throughput (approx)":  f"{total_success/max(total_sent,1)*100:.1f}%",
    })


# ══════════════════════════════════════════════════════
#  SLOTTED ALOHA
# ══════════════════════════════════════════════════════
def slotted_aloha(stations: list[Station], channel: Channel, loss_prob=0.3):
    """
    Time is divided into slots.  A station can only begin transmission
    at the START of a slot.  Multiple stations transmitting in the
    same slot → collision.
    """
    banner("SLOTTED ALOHA")
    print(C["info"] + f"  Stations: {[s.name for s in stations]}"
          f"  |  loss_prob={loss_prob}  |  Slots simulated: 12")
    divider()

    # Each station has a pending frame queue
    pending = {st.name: list(range(NUM_FRAMES)) for st in stations}
    slot = 0
    total_slots = 12
    total_sent = 0
    total_success = 0
    total_collisions = 0

    while slot < total_slots:
        slot += 1
        section(f"SLOT {slot}")

        # Stations that decide to transmit this slot (each independently with prob p)
        p_transmit = 0.5
        transmitters = [st for st in stations
                        if pending[st.name] and random.random() < p_transmit]

        if not transmitters:
            log("Channel", "No transmission this slot.", "info")
            continue

        if len(transmitters) > 1:
            total_collisions += 1
            names = [s.name for s in transmitters]
            log("Channel", f"💥 COLLISION!  Stations {names} transmitted simultaneously", "collide")
            for st in transmitters:
                st.collisions += 1
                st.sent += 1
                total_sent += 1
            log("Channel", "All frames destroyed.  Stations will back-off.", "wait")
            continue

        # Single transmitter → success possible
        st = transmitters[0]
        seq = pending[st.name][0]
        frame = Frame(seq, f"D{seq}")
        st.sent += 1
        total_sent += 1
        log(st.name, f"Transmitting {frame} in slot {slot}", "send")

        arrived = channel.transmit(frame)
        if arrived is None:
            log(st.name, "Frame LOST in channel", "loss")
            continue
        if arrived.corrupted:
            log(st.name, f"Frame corrupted {arrived}", "loss")
            continue

        # Success
        log("Receiver", f"Frame {seq} received ✓ → ACK {seq+1}", "recv")
        log(st.name, f"ACK received ✓", "success")
        pending[st.name].pop(0)
        st.received += 1
        total_success += 1

    stats_table("Slotted ALOHA Statistics", {
        "Slots simulated":       total_slots,
        "Total transmissions":   total_sent,
        "Successful deliveries": total_success,
        "Collisions":            total_collisions,
        "Throughput (approx)":   f"{total_success/max(total_slots,1)*100:.1f}%",
    })


# ══════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════
if __name__ == "__main__":
    random.seed(42)
    ch = Channel(loss_prob=0.15, corrupt_prob=0.05)
    stA = Station("A")
    stB = Station("B")

    pure_aloha([stA, stB], ch)
    print()

    # Reset stations
    stA = Station("A")
    stB = Station("B")
    ch2 = Channel(loss_prob=0.15, corrupt_prob=0.05)
    slotted_aloha([stA, stB], ch2)
    print()
