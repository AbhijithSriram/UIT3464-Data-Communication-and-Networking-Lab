"""
CRC  -  Cyclic Redundancy Check (Error Detection)
===================================================

CONCEPT
-------
  Treat the data bits as a large binary polynomial.
  Divide by a generator polynomial using modulo-2 (XOR) arithmetic.
  The remainder is the CRC (also called FCS - Frame Check Sequence).

  Sender appends CRC to data -> transmits the "codeword".
  Receiver divides the whole codeword by the same generator.
  If remainder == 0 -> no error.

  Key rule: in modulo-2 division there is NO borrow/carry — only XOR.

CONTROL VARIABLES  (set by standard / protocol)
  generator - str   the divisor polynomial in binary (e.g. "10011" = x^4+x+1)
                    CRC-8: "100000111", CRC-16: 17 bits, CRC-32: 33 bits

PROGRAM VARIABLES  (change during execution)
  augmented  - str   data + (len(generator)-1) zero bits appended
  remainder  - str   what's left after XOR division
  codeword   - str   data + remainder  (transmitted)
"""

# ─── core algorithm ───────────────────────────────────────────────────────────

def xor_div(dividend, divisor):
    """
    Perform modulo-2 (XOR) long division.
    Works on bit strings of arbitrary length.

    How it works step-by-step:
      - Align divisor with leftmost '1' in dividend
      - XOR divisor into that window
      - Repeat until fewer bits remain than divisor length
      - What's left = remainder
    """
    result = list(dividend)           # mutable copy
    dlen   = len(divisor)

    for i in range(len(dividend) - dlen + 1):
        if result[i] == '1':          # only XOR when top bit is 1
            for j in range(dlen):
                # XOR: same bits -> 0, different bits -> 1
                result[i+j] = '0' if result[i+j] == divisor[j] else '1'

    # The last (dlen-1) bits are the remainder
    return ''.join(result[-(dlen-1):])


def crc_encode(data, generator):
    """
    SENDER SIDE.
    1. Append (len(generator)-1) zeros to data.
    2. XOR-divide by generator -> get remainder (CRC).
    3. Replace the appended zeros with the CRC -> codeword.

    Returns: (crc_bits, codeword)
    """
    r         = len(generator) - 1        # degree of generator polynomial
    augmented = data + '0' * r            # step 1: append r zeros

    print(f"  Original data   : {data}")
    print(f"  Generator       : {generator}  (degree {r})")
    print(f"  Augmented data  : {augmented}  (data + {r} zeros)")

    remainder = xor_div(augmented, generator)    # step 2
    codeword  = data + remainder                 # step 3

    print(f"  CRC (remainder) : {remainder}")
    print(f"  Codeword sent   : {codeword}")
    return remainder, codeword


def crc_verify(codeword, generator):
    """
    RECEIVER SIDE.
    Divide the received codeword by generator.
    Remainder == all zeros -> no error (return True).
    Remainder != 0         -> error detected (return False).
    """
    remainder = xor_div(codeword, generator)
    no_error  = remainder == '0' * (len(generator) - 1)
    return no_error, remainder

# ─── test cases ──────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 58)
    print("  CRC DEMO")
    print("=" * 58)

    # ── Test 1: classic textbook example ────────────────────────────────────
    # Generator x^4+x+1 = 10011 (standard example in Forouzan / Tanenbaum)
    # Data: 1101011011
    # Expected CRC: 1110  ->  codeword: 11010110111110
    print("\n[Test 1]  Standard textbook example")
    print("  (Generator: x^4+x+1 = 10011, Data: 1101011011)")
    data1      = "1101011011"
    generator1 = "10011"
    crc1, cw1  = crc_encode(data1, generator1)

    ok1, rem1 = crc_verify(cw1, generator1)
    print(f"  Receiver check  : remainder={rem1}, {'NO ERROR' if ok1 else 'ERROR'}")

    # introduce a single-bit error (flip bit index 4)
    err_cw1           = list(cw1)
    err_cw1[4]        = '0' if err_cw1[4] == '1' else '1'
    err_cw1           = ''.join(err_cw1)
    ok1e, rem1e       = crc_verify(err_cw1, generator1)
    print(f"  After 1-bit err : received={err_cw1}")
    print(f"  Receiver check  : remainder={rem1e}, {'NO ERROR' if ok1e else 'ERROR DETECTED'}")

    # ── Test 2: CRC-8 generator (degree 8) ──────────────────────────────────
    # Generator: x⁸+x²+x+1 = 100000111
    print("\n[Test 2]  CRC-8 generator (100000111)")
    data2      = "11010011101100"
    generator2 = "100000111"
    crc2, cw2  = crc_encode(data2, generator2)

    ok2, rem2 = crc_verify(cw2, generator2)
    print(f"  Receiver check  : remainder={rem2}, {'NO ERROR' if ok2 else 'ERROR'}")

    # introduce a 2-bit burst error
    err_cw2      = list(cw2)
    err_cw2[2]   = '0' if err_cw2[2]  == '1' else '1'
    err_cw2[3]   = '0' if err_cw2[3]  == '1' else '1'
    err_cw2      = ''.join(err_cw2)
    ok2e, rem2e  = crc_verify(err_cw2, generator2)
    print(f"  After 2-bit err : received={err_cw2}")
    print(f"  Receiver check  : remainder={rem2e}, {'NO ERROR' if ok2e else 'ERROR DETECTED'}")
