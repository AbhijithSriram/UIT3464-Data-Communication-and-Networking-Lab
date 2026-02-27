"""
csma.py - CSMA/CD and CSMA/CA simulation
Run standalone:  python csma.py
"""
import random
from core import (banner, section, log, divider, show_vars,
                  stats_table, Frame, Station, Channel, C)

K_MAX = 15
NUM_FRAMES = 4


# ══════════════════════════════════════════════════════
#  PERSISTENCE METHODS (shared helper)
# ══════════════════════════════════════════════════════
def persistence_check(method: str, channel: Channel, p: float = 0.5) -> bool:
    """
    Returns True when the station is eligible to transmit.
    method: '1-persistent' | 'nonpersistent' | 'p-persistent'
    """
    if method == "1-persistent":
        # Keep sensing; transmit immediately when idle
        while not channel.sense():
            log("PERSIST", "Channel busy → keep sensing (1-persistent)", "wait")
        log("PERSIST", "Channel idle → transmit immediately (1-persistent)", "info")
        return True

    elif method == "nonpersistent":
        # If busy, wait random time then sense again
        if not channel.sense():
            slots = random.randint(1, 5)
            log("PERSIST", f"Channel busy → wait {slots} random slots (nonpersistent)", "wait")
        else:
            log("PERSIST", "Channel idle → transmit (nonpersistent)", "info")
        return True

    elif method == "p-persistent":
        # Slotted channel; if idle transmit with prob p, else defer 1 slot
        while True:
            if not channel.sense():
                log("PERSIST", "Channel busy → wait for idle (p-persistent)", "wait")
                continue
            outcome = random.random()
            if outcome <= p:
                log("PERSIST", f"Channel idle, prob={outcome:.2f} ≤ p={p} → TRANSMIT", "info")
                return True
            else:
                log("PERSIST", f"Channel idle, prob={outcome:.2f} > p={p} → defer 1 slot", "wait")
                # After deferring, if channel becomes busy, use back-off
                if random.random() < 0.3:
                    log("PERSIST", "Channel busy after defer → back-off (as if collision)", "wait")
                    return True   # simplified: just proceed


# ══════════════════════════════════════════════════════
#  CSMA/CD
# ══════════════════════════════════════════════════════
def csma_cd(stations: list[Station], channel: Channel,
            method: str = "1-persistent"):
    """
    CSMA with Collision Detection.
    While transmitting, station monitors the channel.
    On collision → jam signal → binary exponential back-off.
    """
    banner(f"CSMA/CD  [{method}]")
    print(C["info"] + f"  Stations: {[s.name for s in stations]}  |  method={method}")
    divider()

    queue = [(st, seq, f"D{seq}") for st in stations for seq in range(NUM_FRAMES)]
    random.shuffle(queue)

    total_sent = total_success = total_collisions = total_aborted = 0

    for (st, seq, data) in queue:
        frame = Frame(seq, data)
        K = 0
        section(f"Station {st.name}  →  Frame {seq}")

        while True:
            # ── Sense the channel using chosen persistence method ──
            channel.busy = random.random() < 0.4   # simulate random busyness
            persistence_check(method, channel)

            # ── Begin transmission ──
            channel.busy = True
            log(st.name, f"Transmitting {frame}", "send")
            st.sent += 1
            total_sent += 1
            show_vars(K=K, S_F=seq, S_L=seq)

            # ── While transmitting, detect collision ──
            collision = random.random() < 0.25

            if collision:
                total_collisions += 1
                st.collisions += 1
                log(st.name, "💥 COLLISION detected during transmission!", "collide")
                log(st.name, "Sending JAM signal to all stations…", "wait")
                channel.busy = False

                K += 1
                show_vars(K=f"{K} (after collision)")
                if K > K_MAX:
                    log(st.name, "K > K_max → ABORT", "abort")
                    total_aborted += 1
                    break

                R = random.randint(0, (2 ** K) - 1)
                T_B = R
                log(st.name, f"Back-off: R={R}, T_B={T_B} slots", "wait")
                continue

            # ── Transmission done ──
            channel.busy = False
            arrived = channel.transmit(Frame(seq, data))

            if arrived is None:
                log(st.name, "Frame LOST", "loss")
                K += 1
                if K > K_MAX:
                    log(st.name, "K > K_max → ABORT", "abort")
                    total_aborted += 1
                    break
                R = random.randint(0, (2 ** K) - 1)
                log(st.name, f"Timeout → K={K}, R={R}, back-off", "wait")
                continue

            # ── Success ──
            log("Receiver", f"Frame {seq} OK → sending ACK {seq+1}", "recv")
            log(st.name, "ACK received ✓ → SUCCESS", "success")
            total_success += 1
            st.received += 1
            break

        divider()

    stats_table(f"CSMA/CD [{method}] Statistics", {
        "Total transmissions":   total_sent,
        "Successful deliveries": total_success,
        "Collisions":            total_collisions,
        "Aborted frames":        total_aborted,
        "Throughput":            f"{total_success/max(total_sent,1)*100:.1f}%",
    })


# ══════════════════════════════════════════════════════
#  CSMA/CA  (Collision Avoidance – used in WiFi)
# ══════════════════════════════════════════════════════
def csma_ca(stations: list[Station], channel: Channel):
    """
    CSMA/CA procedure (Fig 12.17):
    1. If channel idle → wait IFS
    2. If still idle → choose random R in [0, 2^K - 1]
    3. Count down R slots (freeze if channel becomes busy)
    4. Send frame → wait ACK timeout
    5. If no ACK → K++ → repeat
    """
    banner("CSMA/CA  (Collision Avoidance)")
    print(C["info"] + f"  Stations: {[s.name for s in stations]}")
    print(C["info"] + f"  IFS = 2 slots  |  Contention window = 2^K - 1")
    divider()

    queue = [(st, seq, f"D{seq}") for st in stations for seq in range(NUM_FRAMES)]
    random.shuffle(queue)

    total_sent = total_success = total_aborted = 0

    for (st, seq, data) in queue:
        frame = Frame(seq, data)
        K = 0
        section(f"Station {st.name}  →  Frame {seq}")
        show_vars(K=K)

        while True:
            # ── Step 1: Sense channel ──
            channel.busy = random.random() < 0.35
            if channel.busy:
                log(st.name, "Channel BUSY → wait for idle…", "wait")
                channel.busy = False   # eventually becomes idle

            # ── Step 2: Wait IFS ──
            log(st.name, "Channel IDLE → waiting IFS (2 slots)…", "wait")

            # IFS check: still idle?
            if random.random() < 0.2:
                log(st.name, "Channel became BUSY during IFS → restart sensing", "wait")
                continue

            # ── Step 3: Choose random R and count down ──
            window = (2 ** K) - 1 if K > 0 else 3
            R = random.randint(0, window)
            log(st.name, f"IFS done. Contention window=[0,{window}], R={R}", "var")

            countdown = R
            while countdown > 0:
                if random.random() < 0.15:   # channel becomes busy
                    log(st.name, f"Slot busy! Freezing counter at {countdown}…", "wait")
                    # wait until idle again, then resume
                    log(st.name, f"Channel idle again. Resuming countdown from {countdown}", "info")
                countdown -= 1
                log(st.name, f"Countdown: {countdown} slots remaining", "info")

            # ── Step 4: Send frame ──
            log(st.name, f"Sending {frame}", "send")
            st.sent += 1
            total_sent += 1

            # ── Wait for ACK (timeout) ──
            arrived = channel.transmit(Frame(seq, data))
            if arrived is None or arrived.corrupted:
                log(st.name, "No ACK (timeout / corrupted) → K++", "loss")
                K += 1
                show_vars(K=K)
                if K > 15:
                    log(st.name, "K > 15 → ABORT", "abort")
                    total_aborted += 1
                    break
                continue

            log("Receiver", f"Frame {seq} OK → ACK {seq+1}", "recv")
            log(st.name, "ACK received ✓ → SUCCESS", "success")
            total_success += 1
            st.received += 1
            break

        divider()

    stats_table("CSMA/CA Statistics", {
        "Total transmissions":   total_sent,
        "Successful deliveries": total_success,
        "Aborted frames":        total_aborted,
        "Throughput":            f"{total_success/max(total_sent,1)*100:.1f}%",
    })


# ══════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════
if __name__ == "__main__":
    random.seed(7)

    stA, stB = Station("A"), Station("B")
    ch = Channel(loss_prob=0.1, corrupt_prob=0.05)
    csma_cd([stA, stB], ch, method="1-persistent")
    print()

    stA, stB = Station("A"), Station("B")
    ch2 = Channel(loss_prob=0.1, corrupt_prob=0.05)
    csma_ca([stA, stB], ch2)
    print()
