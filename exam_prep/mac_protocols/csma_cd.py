"""
CSMA/CD  -  Carrier Sense Multiple Access / Collision Detection
================================================================
  Used in: Ethernet (IEEE 802.3), wired LANs.

CONCEPT  (step by step)
-----------------------
  1. CARRIER SENSE  — listen before you transmit.
     If channel is IDLE -> transmit.
     If channel is BUSY -> wait until idle (1-persistent below).

  2. COLLISION DETECTION — monitor the wire while transmitting.
     If a collision is detected mid-transmission:
       a. Send a JAM signal (32 bits) so everyone knows.
       b. Stop transmitting.
       c. Binary Exponential Backoff (BEB):
            after k-th collision: wait random slots in [0 .. 2^k - 1]
       d. Retransmit from step 1.

  3. MAX RETRIES — if 16 consecutive collisions -> drop frame, report error.

  NOTE: CD is only possible when propagation delay is SHORT relative to
        frame size. For WiFi the signal can't be heard during TX -> use CA.

CONTROL VARIABLES  (protocol constants)
  N_STATIONS    stations sharing the medium
  SLOT_TIME     1 propagation delay unit (the "slot" in BEB)
  JAM_SLOTS     duration of jam signal in slots
  MAX_ATTEMPTS  maximum retransmissions before giving up (usually 16)

PROGRAM VARIABLES  (change per station per attempt)
  channel_busy     bool   is the channel occupied right now?
  tx_station       int    which station is currently transmitting (-1=none)
  tx_end_slot      int    clock slot when current TX finishes
  attempt[s]       int    collision count for station s's current frame
  backoff_until[s] int    station s must wait until this slot
  state[s]         str    'idle' | 'sensing' | 'transmitting' | 'backoff' | 'done'
"""

import random

# ─── control variables ────────────────────────────────────────────────────────
N_STATIONS   = 4
FRAME_SLOTS  = 8      # how many time slots to send one frame
JAM_SLOTS    = 2      # jam signal duration in slots
MAX_ATTEMPTS = 6      # drop after this many total tries
SEED         = 7

# ─── simulation ───────────────────────────────────────────────────────────────

def beb_backoff(k):
    """
    Binary Exponential Backoff after k-th collision.
    Wait a RANDOM number of slots in [0 .. 2^k - 1].
    k is capped at 10 for BEB (max window = 1023 slots in real Ethernet).
    """
    window = (1 << min(k, 10)) - 1    # 2^k - 1, cap at 2^10-1 = 1023
    return random.randint(0, window)


def simulate():
    random.seed(SEED)

    # ── program variables ──────────────────────────────────────────────────────
    state        = {s: 'sensing'  for s in range(N_STATIONS)}
    attempt      = {s: 0          for s in range(N_STATIONS)}   # collision count
    backoff_until= {s: 0          for s in range(N_STATIONS)}   # wait until slot

    channel_busy  = False
    tx_station    = -1
    tx_end_slot   = -1
    jam_end_slot  = -1
    jamming       = False

    successes  = 0
    drops      = 0

    print("=" * 70)
    print("  CSMA/CD SIMULATION  (1-persistent, Binary Exponential Backoff)")
    print(f"  Stations={N_STATIONS}, Frame={FRAME_SLOTS} slots, Max attempts={MAX_ATTEMPTS}")
    print("=" * 70)
    print(f"{'Slot':>5}  {'Channel':^10}  Event")
    print("-" * 70)

    for clock in range(60):    # simulate 60 time slots

        # ── step 1: resolve ongoing jam / TX end ─────────────────────────────
        if jamming and clock >= jam_end_slot:
            jamming      = False
            channel_busy = False
            tx_station   = -1

        elif not jamming and tx_station != -1 and clock >= tx_end_slot:
            # Successful frame delivery
            successes   += 1
            print(f"{clock:>5}  {'IDLE':^10}  SUCCESS: station {tx_station} delivered frame")
            channel_busy = False
            state[tx_station] = 'done'
            tx_station   = -1

        ch_str = "BUSY" if channel_busy else "IDLE"

        # ── step 2: each station decides what to do ───────────────────────────
        colliding = []
        for s in range(N_STATIONS):
            if state[s] in ('done',):
                continue

            if state[s] == 'backoff':
                if clock >= backoff_until[s]:
                    state[s] = 'sensing'    # backoff expired, sense again

            if state[s] == 'sensing':
                if not channel_busy:
                    # Channel idle -> transmit immediately (1-persistent)
                    state[s]    = 'transmitting'
                    colliding.append(s)

            elif state[s] == 'transmitting':
                if tx_station != s:
                    colliding.append(s)     # multiple stations -> collision

        # ── step 3: collision or success ─────────────────────────────────────
        if len(colliding) > 1 and not jamming:
            # COLLISION detected — everyone sends JAM and backs off
            jamming      = True
            jam_end_slot = clock + JAM_SLOTS
            channel_busy = True
            tx_station   = -1
            print(f"{clock:>5}  {'BUSY':^10}  COLLISION {colliding} -> JAM for {JAM_SLOTS} slots, BEB")
            for s in colliding:
                attempt[s] += 1
                if attempt[s] >= MAX_ATTEMPTS:
                    state[s] = 'done'
                    drops   += 1
                    print(f"{'':>5}  {'':^10}  DROPPED: station {s} exceeded max attempts")
                else:
                    wait           = beb_backoff(attempt[s])
                    backoff_until[s] = clock + JAM_SLOTS + wait
                    state[s]       = 'backoff'
                    print(f"{'':>5}  {'':^10}  Backoff: station {s}, attempt {attempt[s]}, wait {wait} slots")

        elif len(colliding) == 1 and not channel_busy:
            s            = colliding[0]
            tx_station   = s
            tx_end_slot  = clock + FRAME_SLOTS
            channel_busy = True
            state[s]     = 'transmitting'
            print(f"{clock:>5}  {'BUSY':^10}  Transmitting: station {s} (until slot {tx_end_slot})")
        else:
            # Idle or ongoing transmission — just tick
            pass

        # Check if all stations are done
        if all(state[s] in ('done',) for s in range(N_STATIONS)):
            print(f"{clock:>5}  {'IDLE':^10}  All stations done.")
            break

    print("-" * 70)
    print(f"  Successes : {successes}")
    print(f"  Drops     : {drops}")


if __name__ == '__main__':
    simulate()
