"""
HAMMING CODE  -  Single-Error-Correcting (SEC) Code
=====================================================

CONCEPT
-------
  Insert parity bits at positions that are powers of 2: 1, 2, 4, 8, 16 ...
  All other positions hold data bits.

  Each parity bit at position p covers every position whose binary
  representation has bit-p set:
    p=1 (001): covers positions 1, 3, 5, 7, 9, 11 ...
    p=2 (010): covers positions 2, 3, 6, 7, 10, 11 ...
    p=4 (100): covers positions 4, 5, 6, 7, 12, 13 ...

  Even parity: each parity bit is set so the XOR of all its covered
  positions (including itself) equals 0.

  ERROR DETECTION / CORRECTION
  Recompute each parity bit on the received word.
  If it's wrong, add its position to the syndrome.
  Syndrome value = bit position of the single error  (0 = no error).
  Flip that bit to correct.

CONTROL VARIABLES  (fixed by the code parameters)
  DATA_BITS  - int   number of data (message) bits, m
  r          - int   number of redundant parity bits, satisfying 2^r >= m+r+1
  n          - int   total codeword length = m + r

PROGRAM VARIABLES  (change during execution)
  codeword   - list[str]  indexed 1..n (index 0 unused for clarity)
  syndrome   - int         sum of positions where parity is wrong
"""

import math

# ─── helpers ─────────────────────────────────────────────────────────────────

def find_r(m):
    """Smallest r such that 2^r  >=  m + r + 1."""
    r = 0
    while (2 ** r) < (m + r + 1):
        r += 1
    return r

def parity_positions(n):
    """Return list of all parity-bit positions (powers of 2) up to n."""
    pos, p = [], 1
    while p <= n:
        pos.append(p)
        p <<= 1          # next power of 2
    return pos

def covered_by(p, n):
    """All positions 1..n that have bit-p set in their binary representation."""
    return [pos for pos in range(p, n+1) if pos & p]

# ─── main functions ───────────────────────────────────────────────────────────

def hamming_encode(data_bits, verbose=True):
    """
    SENDER SIDE.
    Interleave parity bits into the data to produce a Hamming codeword.

    Parameters
    ----------
    data_bits : str   binary string of data (MSB first)
    verbose   : bool  print step-by-step details

    Returns
    -------
    codeword  : str   encoded binary string (length = m + r)
    """
    m = len(data_bits)
    r = find_r(m)
    n = m + r

    if verbose:
        print(f"  Data bits m={m},  parity bits r={r}  (2^{r}={2**r} >= {m+r+1}),  total n={n}")

    # Build 1-indexed array; place data at non-power-of-2 positions
    cw   = ['_'] * (n + 1)          # cw[0] unused
    par  = parity_positions(n)
    d_i  = 0                         # data bit index
    for pos in range(1, n + 1):
        if pos not in par:
            cw[pos] = data_bits[d_i]
            d_i += 1

    if verbose:
        print(f"  Parity positions : {par}")
        print(f"  Before parity    : pos={list(range(1,n+1))}, bits={cw[1:]}")

    # Compute each parity bit (even parity: XOR of covered positions = 0)
    for p in par:
        covered = covered_by(p, n)
        xor_val = 0
        for pos in covered:
            if pos != p and cw[pos] != '_':
                xor_val ^= int(cw[pos])
        cw[p] = str(xor_val)        # even parity -> parity bit = XOR of data bits covered
        if verbose:
            print(f"  Parity[{p:2d}] covers {covered}, XOR of data = {xor_val}  -> set to {cw[p]}")

    return ''.join(cw[1:])          # drop the unused index-0 slot


def hamming_decode(received, verbose=True):
    """
    RECEIVER SIDE.
    Recompute all parity bits; accumulate failing positions -> syndrome.
    syndrome == 0 -> no error.
    syndrome > 0  -> flip bit at that position.

    Returns
    -------
    syndrome  : int   error position (0 = no error)
    corrected : str   the corrected codeword
    """
    n  = len(received)
    cw = ['_'] + list(received)     # 1-indexed copy

    if verbose:
        print(f"  Received codeword : {received}  (length {n})")

    par      = parity_positions(n)
    syndrome = 0

    for p in par:
        covered = covered_by(p, n)
        xor_val = 0
        for pos in covered:
            xor_val ^= int(cw[pos])
        ok = (xor_val == 0)         # even parity check
        if verbose:
            print(f"  Parity[{p:2d}] covers {covered}, XOR={xor_val}  {'OK' if ok else '<< FAILED'}")
        if not ok:
            syndrome += p           # add failing position to syndrome

    if syndrome == 0:
        if verbose:
            print(f"  Syndrome = 0  ->  NO ERROR")
        return 0, received
    else:
        if verbose:
            print(f"  Syndrome = {syndrome}  ->  error at bit position {syndrome}, flipping it")
        corrected      = list(received)
        idx            = syndrome - 1    # convert 1-based position to 0-based index
        corrected[idx] = '1' if corrected[idx] == '0' else '0'
        corrected      = ''.join(corrected)
        if verbose:
            print(f"  Corrected       : {corrected}")
        return syndrome, corrected

# ─── test cases ──────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 58)
    print("  HAMMING CODE DEMO")
    print("=" * 58)

    # ── Test 1: Hamming(7,4)  —  4 data bits -> 7-bit codeword ──────────────
    # Classic example: data "1011"
    # Expected codeword: 0101011  (may vary with bit ordering conventions)
    print("\n[Test 1]  Encode data '1011'  (Hamming 7,4)")
    cw1 = hamming_encode("1011")
    print(f"  Final codeword : {cw1}")

    print("\n  -- Verify with no error --")
    pos1, cor1 = hamming_decode(cw1)

    print("\n  -- Inject error at bit position 5 (0-based index 4) --")
    err1      = list(cw1)
    err1[4]   = '1' if err1[4] == '0' else '0'   # flip bit 5
    err1      = ''.join(err1)
    print(f"  Corrupted      : {err1}")
    pos1e, cor1e = hamming_decode(err1)
    print(f"  Match original : {'YES' if cor1e == cw1 else 'NO'}")

    # ── Test 2: Hamming(11,7)  —  7 data bits -> 11-bit codeword ────────────
    print("\n[Test 2]  Encode data '1010101'  (Hamming 11,7)")
    cw2 = hamming_encode("1010101")
    print(f"  Final codeword : {cw2}")

    # Flip bit at position 3
    print("\n  -- Inject error at bit position 3 (0-based index 2) --")
    err2      = list(cw2)
    err2[2]   = '1' if err2[2] == '0' else '0'
    err2      = ''.join(err2)
    print(f"  Corrupted      : {err2}")
    pos2e, cor2e = hamming_decode(err2)
    print(f"  Match original : {'YES' if cor2e == cw2 else 'NO'}")

    # ── Test 3: detect-only — 2-bit error cannot be corrected ───────────────
    print("\n[Test 3]  Two-bit error (Hamming can only correct 1 bit)")
    print("  NOTE: syndrome will point to a WRONG position")
    err3      = list(cw1)
    err3[0]   = '1' if err3[0] == '0' else '0'
    err3[1]   = '1' if err3[1] == '0' else '0'
    err3      = ''.join(err3)
    print(f"  Corrupted      : {err3}")
    pos3, cor3 = hamming_decode(err3, verbose=False)
    print(f"  Syndrome       : {pos3}  (wrong — 2-bit errors need SEC-DED codes)")
    print(f"  'Corrected'    : {cor3}  (does NOT match original)")
    print(f"  Original       : {cw1}")
