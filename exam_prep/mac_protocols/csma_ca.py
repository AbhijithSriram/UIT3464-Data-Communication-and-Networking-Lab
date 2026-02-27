"""
CSMA/CA  -  Carrier Sense Multiple Access / Collision Avoidance
================================================================
  Used in: WiFi (IEEE 802.11), wireless LANs.

WHY NOT CSMA/CD?
  In wireless, a station can't hear collisions while transmitting
  (its own signal swamps the receiver).  So we AVOID collisions proactively.

CONCEPT  (DCF — Distributed Coordination Function)
---------------------------------------------------
  1. SENSE the channel for DIFS (DCF Interframe Space) duration.
     If channel was busy at ANY point during DIFS -> wait until idle + redo.

  2. START BACKOFF TIMER (random slots in [0 .. CW-1], CW = Contention Window).
     - Decrement timer only while channel is IDLE.
     - FREEZE timer if channel becomes busy.
     - RESUME when channel becomes idle again (wait DIFS first).

  3. When backoff reaches 0 -> TRANSMIT the full frame.

  4. Receiver waits SIFS (Short IFS, < DIFS) then sends ACK.
     SIFS < DIFS ensures ACK gets priority over new transmissions.

  5. If ACK received -> done.
     If NO ACK (collision assumed) -> double CW, redo backoff (BEB).

  OPTIONAL: RTS/CTS exchange before data to solve Hidden Terminal Problem.
            RTS -> CTS -> DATA -> ACK  (all separated by SIFS)

TIMING CONSTANTS  (802.11 proportional, not exact)
  DIFS  = 3 slots   (waits after idle before backoff)
  SIFS  = 1 slot    (short wait before ACK/CTS)
  CW_MIN = 4        initial contention window size
  CW_MAX = 32       maximum CW (doubles after each collision)

CONTROL VARIABLES
  N_STATIONS  stations sharing the wireless medium
  CW_MIN      minimum contention window
  CW_MAX      maximum contention window
  DIFS, SIFS  interframe spacings in slots
  MAX_RETRY   max retransmissions per frame

PROGRAM VARIABLES  (per station)
  cw[s]       current contention window size for station s
  timer[s]    current backoff countdown value
  state[s]    'difs' | 'backoff' | 'transmitting' | 'wait_ack' | 'done'
  difs_cnt[s] DIFS counter (must sense idle this many consecutive slots)
"""

import random

# ─── control variables ────────────────────────────────────────────────────────
N_STATIONS = 3
DIFS       = 3     # slots to sense before starting backoff
SIFS       = 1     # slots between frame and ACK
CW_MIN     = 4     # start with backoff in [0 .. CW_MIN-1]
CW_MAX     = 32    # max window after repeated collisions
MAX_RETRY  = 5
FRAME_SLOTS= 5     # slots to transmit one data frame
ACK_SLOTS  = 1     # slots to transmit ACK
SEED       = 13

# ─── simulation ───────────────────────────────────────────────────────────────

def simulate():
    random.seed(SEED)

    # ── program variables ──────────────────────────────────────────────────────
    state    = {s: 'difs'  for s in range(N_STATIONS)}
    difs_cnt = {s: 0       for s in range(N_STATIONS)}   # idle slots accumulated for DIFS
    cw       = {s: CW_MIN  for s in range(N_STATIONS)}   # contention window
    timer    = {s: random.randint(0, CW_MIN - 1) for s in range(N_STATIONS)}
    retry    = {s: 0       for s in range(N_STATIONS)}

    channel_busy  = False
    tx_station    = -1
    tx_end        = -1
    ack_end       = -1
    sending_ack   = False

    successes = drops = 0

    print("=" * 70)
    print("  CSMA/CA SIMULATION  (DCF with binary exponential backoff)")
    print(f"  Stations={N_STATIONS}, DIFS={DIFS}, SIFS={SIFS}, CW_MIN={CW_MIN}, CW_MAX={CW_MAX}")
    print("=" * 70)
    print(f"{'Slot':>5}  {'Ch':^6}  Event")
    print("-" * 70)

    for clock in range(80):

        # ── phase 1: resolve channel state ────────────────────────────────────
        if sending_ack and clock >= ack_end:
            sending_ack  = False
            channel_busy = False
            state[tx_station] = 'done'
            successes   += 1
            print(f"{clock:>5}  {'IDLE':^6}  ACK received. Station {tx_station} DONE.")
            tx_station   = -1

        elif not sending_ack and tx_station != -1 and clock >= tx_end:
            # Frame done, send ACK after SIFS
            sending_ack  = True
            ack_end      = clock + SIFS + ACK_SLOTS
            print(f"{clock:>5}  {'BUSY':^6}  Frame done -> waiting SIFS + ACK ({ack_end - clock} slots)")

        ch = "BUSY" if channel_busy else "IDLE"

        # ── phase 2: all stations take a step ─────────────────────────────────
        want_tx = []
        for s in range(N_STATIONS):
            if state[s] == 'done':
                continue

            if state[s] == 'difs':
                if not channel_busy:
                    difs_cnt[s] += 1
                    if difs_cnt[s] >= DIFS:
                        # Sensed idle for DIFS -> start backoff
                        state[s]    = 'backoff'
                        difs_cnt[s] = 0
                else:
                    difs_cnt[s] = 0   # channel went busy -> reset DIFS counter

            elif state[s] == 'backoff':
                if channel_busy:
                    pass              # FREEZE: don't decrement while channel busy
                else:
                    timer[s] -= 1
                    if timer[s] <= 0:
                        want_tx.append(s)   # backoff expired -> ready to transmit

            elif state[s] == 'transmitting':
                # Currently transmitting — handled above
                pass

        # ── phase 3: collision or clean transmission ───────────────────────────
        if len(want_tx) > 1 and not channel_busy:
            # COLLISION: both timers hit 0 at same slot -> double CW + retry
            print(f"{clock:>5}  {'BUSY':^6}  COLLISION {want_tx}")
            for s in want_tx:
                retry[s] += 1
                if retry[s] >= MAX_RETRY:
                    state[s] = 'done'
                    drops   += 1
                    print(f"{'':>5}  {'':^6}  DROPPED: station {s}")
                else:
                    cw[s]    = min(cw[s] * 2, CW_MAX)  # double the window (BEB)
                    timer[s] = random.randint(0, cw[s] - 1)
                    state[s] = 'difs'                   # must wait DIFS again
                    print(f"{'':>5}  {'':^6}  Station {s}: new CW={cw[s]}, timer={timer[s]}, back to DIFS")

        elif len(want_tx) == 1 and not channel_busy:
            s            = want_tx[0]
            state[s]     = 'transmitting'
            tx_station   = s
            tx_end       = clock + FRAME_SLOTS
            channel_busy = True
            print(f"{clock:>5}  {'BUSY':^6}  Station {s} transmitting (ends slot {tx_end})")

        else:
            if not channel_busy:
                pass   # channel idle, nothing to report

        if all(state[s] in ('done',) for s in range(N_STATIONS)):
            print(f"{clock:>5}  {'IDLE':^6}  All stations done.")
            break

    print("-" * 70)
    print(f"  Successes : {successes}")
    print(f"  Drops     : {drops}")
    print()
    print("  CSMA/CA vs CSMA/CD key difference:")
    print("  CSMA/CD — detect collision DURING TX, abort + jam + BEB (wired)")
    print("  CSMA/CA — avoid collision BEFORE TX via DIFS + random backoff (wireless)")


if __name__ == '__main__':
    simulate()
