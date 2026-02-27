"""
SLOTTED ALOHA  -  MAC Protocol Simulation
==========================================

CONCEPT
-------
  Same idea as Pure ALOHA but time is divided into equal slots of T_frame.
  Stations may ONLY begin transmission at the START of a slot.
  This halves the vulnerable period from 2·T to 1·T, doubling throughput.

  VULNERABLE PERIOD = 1 x T_frame   (vs 2xT in Pure ALOHA)

  THROUGHPUT FORMULA:  S = G · e^(-G)
    Maximum S ≈ 0.368  at  G = 1.0
    (about 2x better than Pure ALOHA's max of 0.184)

  COMPARISON SUMMARY
  ┌────────────────┬──────────────────┬────────────────┬──────────────┐
  │ Protocol       │ Vulnerable period│ Throughput     │ Max S        │
  ├────────────────┼──────────────────┼────────────────┼──────────────┤
  │ Pure ALOHA     │     2·T          │ G·e^(-2G)      │ 0.184@G=0.5  │
  │ Slotted ALOHA  │     1·T          │ G·e^(-G)       │ 0.368@G=1.0  │
  └────────────────┴──────────────────┴────────────────┴──────────────┘

CONTROL VARIABLES  (same meaning as pure_aloha.py)
  N_STATIONS  number of stations
  SIM_SLOTS   number of time slots to simulate
  ARRIVAL_P   P(a station has a frame ready at the start of a slot)
  MAX_BACKOFF random backoff in [1 .. MAX_BACKOFF] slots after collision

PROGRAM VARIABLES
  state[s]   'idle' | 'transmitting' | 'backoff'
  backoff[s] remaining backoff count for station s
  collisions total collision events
  successes  total successful frame deliveries
"""

import random
import math

# ─── control variables ────────────────────────────────────────────────────────
N_STATIONS  = 5
SIM_SLOTS   = 30
ARRIVAL_P   = 0.4      # higher arrival OK in slotted (better throughput)
MAX_BACKOFF = 4
SEED        = 42

# ─── simulation ───────────────────────────────────────────────────────────────

def simulate():
    random.seed(SEED)

    # ── program variables ──────────────────────────────────────────────────────
    state    = {s: 'idle' for s in range(N_STATIONS)}
    backoff  = {s: 0      for s in range(N_STATIONS)}
    collisions = 0
    successes  = 0
    attempts   = 0

    print("=" * 65)
    print("  SLOTTED ALOHA SIMULATION")
    print(f"  Stations={N_STATIONS}, Arrival P={ARRIVAL_P}, Slots={SIM_SLOTS}")
    print("  KEY RULE: transmissions can only START at slot boundaries")
    print("=" * 65)
    print(f"{'Slot':>5}  {'Transmitting':^25}  Event")
    print("-" * 65)

    for slot in range(SIM_SLOTS):

        # At the START of each slot, decide who transmits ──────────────────
        want_tx = []
        for s in range(N_STATIONS):

            if state[s] == 'idle':
                if random.random() < ARRIVAL_P:
                    # Frame ready -> transmit at this slot boundary
                    state[s] = 'transmitting'
                    want_tx.append(s)
                    attempts += 1

            elif state[s] == 'backoff':
                backoff[s] -= 1
                if backoff[s] == 0:
                    # Backoff expired -> try again at this slot boundary
                    state[s] = 'transmitting'
                    want_tx.append(s)
                    attempts += 1

            elif state[s] == 'transmitting':
                # This station is transmitting this slot (from decision above)
                # Shouldn't be here since we reset to 'idle'/'backoff' at slot end
                want_tx.append(s)

        # Outcome for this slot ────────────────────────────────────────────
        if len(want_tx) > 1:
            # COLLISION: all must back off randomly
            collisions += 1
            event = f"COLLISION {want_tx}"
            for s in want_tx:
                state[s]   = 'backoff'
                backoff[s] = random.randint(1, MAX_BACKOFF)

        elif len(want_tx) == 1:
            # SUCCESS: only one station transmitted this slot
            successes    += 1
            s             = want_tx[0]
            state[s]      = 'idle'        # frame delivered; station goes idle
            event         = f"SUCCESS  station {s}"

        else:
            event = "IDLE"

        print(f"{slot:>5}  {str(want_tx):^25}  {event}")

    # Summary ──────────────────────────────────────────────────────────────
    G            = ARRIVAL_P * N_STATIONS
    S_sim        = successes / SIM_SLOTS
    S_theory     = G * math.e ** (-G)

    print("-" * 65)
    print(f"  Attempts    : {attempts}")
    print(f"  Successes   : {successes}")
    print(f"  Collisions  : {collisions}")
    print(f"  Offered load G ≈ {G:.2f}")
    print(f"  Simulated S    = {S_sim:.3f}")
    print(f"  Theoretical S  = G·e^(-G) = {S_theory:.3f}")

    # Comparison table ─────────────────────────────────────────────────────
    print("\n  G vs S: Slotted vs Pure ALOHA (theoretical):")
    print(f"  {'G':>5}  {'Slotted S':>12}  {'Pure S':>10}")
    for G in [0.1, 0.5, 1.0, 1.5, 2.0, 3.0]:
        S_slot = G * math.e ** (-G)
        S_pure = G * math.e ** (-2 * G)
        flag   = " <-- Slotted max" if G == 1.0 else (" <-- Pure max" if G == 0.5 else "")
        print(f"  {G:>5.1f}  {S_slot:>12.4f}  {S_pure:>10.4f}{flag}")

if __name__ == '__main__':
    simulate()
