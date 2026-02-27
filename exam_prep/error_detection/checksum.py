"""
CHECKSUM  -  Internet Error Detection (RFC 791 / TCP / UDP / ICMP)
====================================================================

CONCEPT
-------
  Sender splits data into 16-bit segments, sums them with 1's complement
  arithmetic (carry wraps back to LSB), then inverts the result -> checksum.
  The checksum is appended to the data before transmission.

  Receiver does the same sum over ALL received bytes (data + checksum).
  If the final result is 0xFFFF (all ones) -> no error detected.

CONTROL VARIABLES  (fixed by the protocol)
  SEG_SIZE = 16    bits per segment  (Internet uses 16-bit words)

PROGRAM VARIABLES  (change during execution)
  segments  - list[int]   each 16-bit chunk converted to an integer
  total     - int         running 1's complement sum
  checksum  - int         bitwise NOT of total, masked to 16 bits
"""

SEG_SIZE = 16
MASK     = (1 << SEG_SIZE) - 1    # 0xFFFF — bitmask for 16-bit numbers

# ─── helpers ─────────────────────────────────────────────────────────────────

def ones_comp_add(a, b):
    """
    1's complement addition.
    Normal sum; if carry comes out of bit-15, add it back to bit-0.
    Example: 0xFFFE + 0x0003
             = 0x10001  ->  carry = 1  ->  0x0001 + 1  = 0x0002
    """
    s = a + b
    if s > MASK:               # carry out of top bit
        s = (s & MASK) + 1    # add carry back (wrap-around)
    return s

def to_segments(bit_str):
    """
    Zero-pad bit_str on the right to a multiple of SEG_SIZE,
    then return a list of integers (one per 16-bit chunk).
    """
    pad = (-len(bit_str)) % SEG_SIZE   # how many 0s to add
    bit_str += '0' * pad
    return [int(bit_str[i:i+SEG_SIZE], 2)
            for i in range(0, len(bit_str), SEG_SIZE)]

# ─── main functions ───────────────────────────────────────────────────────────

def compute_checksum(data_bits):
    """
    SENDER SIDE.
    Sum all 16-bit segments with 1's complement arithmetic, then invert.

    Returns
    -------
    checksum  - int    the value to append to data
    segments  - list   the individual 16-bit integer segments
    total     - int    the 1's complement sum before inversion
    """
    segments = to_segments(data_bits)
    total = 0
    for seg in segments:
        total = ones_comp_add(total, seg)
    checksum = (~total) & MASK     # bitwise NOT masked to 16 bits
    return checksum, segments, total


def verify_checksum(data_bits, recv_checksum):
    """
    RECEIVER SIDE.
    Append recv_checksum bits to data, sum everything.
    If result == 0xFFFF -> no error (True), else error (False).
    """
    cs_bits  = format(recv_checksum, f'0{SEG_SIZE}b')
    all_segs = to_segments(data_bits + cs_bits)
    total = 0
    for seg in all_segs:
        total = ones_comp_add(total, seg)
    return total == MASK    # True means no error

# ─── test cases ──────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 58)
    print("  CHECKSUM DEMO")
    print("=" * 58)

    # ── Test 1: two 16-bit words (smallest meaningful example) ──────────────
    # Data = 0x4500, 0x0028  (first two bytes of a typical IPv4 header)
    print("\n[Test 1]  Two 16-bit segments")
    seg1 = format(0x4500, '016b')   # 0100 0101 0000 0000
    seg2 = format(0x0028, '016b')   # 0000 0000 0010 1000
    data = seg1 + seg2

    checksum, segs, total = compute_checksum(data)
    print(f"  Segment 1 : {seg1}  (0x{0x4500:04X})")
    print(f"  Segment 2 : {seg2}  (0x{0x0028:04X})")
    print(f"  1's comp sum  : 0x{total:04X}")
    print(f"  Checksum (~)  : 0x{checksum:04X}  ({format(checksum,'016b')})")

    ok = verify_checksum(data, checksum)
    print(f"  Verify (no error) : {'PASS' if ok else 'FAIL'}")

    # flip the LSB of checksum to simulate a 1-bit transmission error
    bad = checksum ^ 0x0001
    ok2 = verify_checksum(data, bad)
    print(f"  Verify (1-bit err): {'ERROR DETECTED' if not ok2 else 'missed (bad!)'}")

    # ── Test 2: four 16-bit words (textbook-style example) ─────────────────
    print("\n[Test 2]  Four 16-bit segments")
    words = [0xE34F, 0x2367, 0x4829, 0xB24E]
    data2 = ''.join(format(w, '016b') for w in words)

    cs2, segs2, tot2 = compute_checksum(data2)
    print(f"  Segments    : {[hex(s) for s in segs2]}")
    print(f"  1's comp sum: 0x{tot2:04X}")
    print(f"  Checksum    : 0x{cs2:04X}")
    print(f"  Verify (no error) : {'PASS' if verify_checksum(data2, cs2) else 'FAIL'}")

    # ── Test 3: padding note ─────────────────────────────────────────────────
    # NOTE: checksum requires data to be a multiple of 16 bits.
    # In the real Internet protocol this is guaranteed because data is bytes.
    # If you have an odd byte, zero-pad on the RIGHT before computing.
    # Sender and receiver MUST pad identically for verify to pass.
    print("\n[Test 3]  Padding rule demonstration")
    raw_data = "10110010101"   # 11 bits — not a multiple of 16
    pad      = (-len(raw_data)) % SEG_SIZE
    data3    = raw_data + '0' * pad    # pad to 16 bits BEFORE handing to compute
    cs3, segs3, tot3 = compute_checksum(data3)
    print(f"  Raw data    : {raw_data}  (len={len(raw_data)})")
    print(f"  Padded data : {data3}  (len={len(data3)}, {pad} zeros added)")
    print(f"  Checksum    : 0x{cs3:04X}")
    print(f"  Verify (no error) : {'PASS' if verify_checksum(data3, cs3) else 'FAIL'}")
    print(f"  KEY RULE: both sender and receiver must pad the SAME way")
