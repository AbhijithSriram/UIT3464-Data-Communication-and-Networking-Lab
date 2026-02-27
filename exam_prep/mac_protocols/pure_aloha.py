"""
PURE ALOHA  -  MAC Protocol Simulation
========================================

CONCEPT
-------
  Stations transmit a frame WHENEVER they have data (no sensing, no timing).
  Two transmissions overlap in time -> COLLISION -> both frames destroyed.
  After collision: wait a RANDOM backoff time, then retransmit.

  VULNERABLE PERIOD = 2 x T_frame
    (a new frame starting up to T_frame BEFORE or AFTER ours can collide)

  THROUGHPUT FORMULA:  S = G · e^(-2G)
    G = offered load (avg frames attempting per frame-time)
    S = throughput (frames successfully delivered per frame-time)
    Maximum S ≈ 0.184  at  G = 0.5

CONTROL VARIABLES  (parameters — fixed before simulation)
  N_STATIONS   number of stations sharing the channel
  T_FRAME      duration of one frame (= 1 time unit in our simulation)
  SIM_SLOTS    total number of time slots to simulate
  ARRIVAL_P    probability a station generates a new frame each slot
  MAX_BACKOFF  maximum random backoff in slots after a collision

PROGRAM VARIABLES  (change during execution)
  clock        current simulation time (in slots)
  state[s]     each station's state: 'idle' | 'transmitting' | 'backoff'
  backoff[s]   remaining backoff slots for station s
  tx_end[s]    clock value when station s finishes its current transmission
  collisions   total number of collision events
  successes    total number of successful frame deliveries
"""

import random

# ─── control variables ────────────────────────────────────────────────────────
N_STATIONS  = 5
T_FRAME     = 1        # 1 time unit per frame
SIM_SLOTS   = 30       # run for 30 time slots
ARRIVAL_P   = 0.4      # P(new frame) per station per slot (controls offered load G)
MAX_BACKOFF = 4        # random backoff in [1 .. MAX_BACKOFF] slots
SEED        = 42       # reproducible randomness

# ─── simulation ───────────────────────────────────────────────────────────────

def simulate():
    random.seed(SEED)

    # ── program variables ──────────────────────────────────────────────────────
    state    = {s: 'idle' for s in range(N_STATIONS)}
    backoff  = {s: 0      for s in range(N_STATIONS)}
    tx_end   = {s: -1     for s in range(N_STATIONS)}
    collisions = 0
    successes  = 0
    attempts   = 0

    print("=" * 65)
    print("  PURE ALOHA SIMULATION")
    print(f"  Stations={N_STATIONS}, Arrival P={ARRIVAL_P}, Slots={SIM_SLOTS}")
    print("=" * 65)
    print(f"{'Slot':>5}  {'Transmitting':^25}  Event")
    print("-" * 65)

    for clock in range(SIM_SLOTS):

        # 1. Decide who wants to transmit this slot --------------------------
        want_tx = []
        for s in range(N_STATIONS):

            if state[s] == 'idle':
                # New frame arrives with probability ARRIVAL_P
                if random.random() < ARRIVAL_P:
                    state[s]   = 'transmitting'
                    tx_end[s]  = clock + T_FRAME
                    want_tx.append(s)
                    attempts  += 1

            elif state[s] == 'backoff':
                # Count down backoff; when it reaches 0, try again
                backoff[s] -= 1
                if backoff[s] == 0:
                    state[s]  = 'transmitting'
                    tx_end[s] = clock + T_FRAME
                    want_tx.append(s)
                    attempts += 1

            elif state[s] == 'transmitting':
                # Already mid-transmission (frame length > 1 slot scenario)
                want_tx.append(s)

        # 2. Determine outcome ----------------------------------------------
        if len(want_tx) > 1:
            # COLLISION: all transmitting stations must back off
            collisions += 1
            event = f"COLLISION {want_tx}"
            for s in want_tx:
                state[s]   = 'backoff'
                backoff[s] = random.randint(1, MAX_BACKOFF)

        elif len(want_tx) == 1:
            s = want_tx[0]
            if clock >= tx_end[s]:           # frame finished transmitting
                successes   += 1
                event        = f"SUCCESS  station {s}"
                state[s]     = 'idle'
            else:
                event = f"SENDING  station {s}"
        else:
            event = "IDLE"

        print(f"{clock:>5}  {str(want_tx):^25}  {event}")

    # 3. Summary ------------------------------------------------------------
    offered_load = ARRIVAL_P * N_STATIONS           # G ≈ N x P
    throughput   = successes / SIM_SLOTS            # S = successful / total slots
    import math
    theoretical  = offered_load * math.e ** (-2 * offered_load)

    print("-" * 65)
    print(f"  Attempts    : {attempts}")
    print(f"  Successes   : {successes}")
    print(f"  Collisions  : {collisions}")
    print(f"  Offered load G ≈ {offered_load:.2f}")
    print(f"  Simulated S    = {throughput:.3f}")
    print(f"  Theoretical S  = G·e^(-2G) = {theoretical:.3f}")

    # 4. Throughput vs G table ----------------------------------------------
    print("\n  G vs S (theoretical):")
    print(f"  {'G':>6}  {'S = G·e^(-2G)':>14}  {'Max at G=0.5':}")
    for G in [0.1, 0.3, 0.5, 0.7, 1.0, 1.5, 2.0]:
        S = G * math.e ** (-2 * G)
        marker = " <-- MAX" if G == 0.5 else ""
        print(f"  {G:>6.1f}  {S:>14.4f}{marker}")

if __name__ == '__main__':
    simulate()
