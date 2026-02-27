"""
error_codes.py - CRC, Checksum, and Hamming Code
Run standalone:  python error_codes.py
"""
from core import banner, section, log, divider, stats_table, C


# ══════════════════════════════════════════════════════
#  CHECKSUM
# ══════════════════════════════════════════════════════
def checksum_compute(data: str) -> int:
    """
    Simple 8-bit checksum: XOR all bytes.
    'data' is a plain string; we XOR the ASCII values.
    """
    result = 0
    for ch in data:
        result ^= ord(ch)
    return result

def checksum_verify(data: str, received_checksum: int) -> bool:
    return checksum_compute(data) == received_checksum


def demo_checksum():
    banner("CHECKSUM  –  Error Detection")
    data = "Hello"
    section("SENDER SIDE")
    cs = checksum_compute(data)
    log("Sender", f"Data = '{data}'", "send")
    log("Sender", f"Computed checksum = {cs}  (binary: {cs:08b})", "var")
    log("Sender", f"Transmitting: data='{data}', checksum={cs}", "send")

    section("RECEIVER SIDE – No Error")
    ok = checksum_verify(data, cs)
    log("Receiver", f"Recomputed checksum = {checksum_compute(data)}", "recv")
    log("Receiver", f"Match? → {'✓ ACCEPTED' if ok else '✗ REJECTED'}",
        "success" if ok else "loss")

    section("RECEIVER SIDE – With Error (data tampered)")
    bad_data = "Hel1o"
    ok2 = checksum_verify(bad_data, cs)
    log("Receiver", f"Received data = '{bad_data}' (bit flip!)", "loss")
    log("Receiver", f"Recomputed checksum = {checksum_compute(bad_data)}", "recv")
    log("Receiver", f"Match? → {'✓ ACCEPTED' if ok2 else '✗ ERROR DETECTED'}",
        "success" if ok2 else "loss")

    stats_table("Checksum Summary", {
        "Algorithm": "XOR of ASCII bytes",
        "Original data": data,
        "Checksum (decimal)": cs,
        "Checksum (binary)": f"{cs:08b}",
        "Error detection": "Yes (bit-flip on tampered data)",
    })


# ══════════════════════════════════════════════════════
#  CRC  (Cyclic Redundancy Check)
# ══════════════════════════════════════════════════════
def crc_compute(data_bits: str, generator: str) -> str:
    """
    data_bits : binary string e.g. '110100011'
    generator : binary string e.g. '1011'
    Returns the CRC remainder (binary string, len = len(generator)-1).
    """
    # Append zeros equal to (len(generator) - 1)
    n = len(generator) - 1
    padded = list(data_bits + '0' * n)

    for i in range(len(data_bits)):
        if padded[i] == '1':
            for j in range(len(generator)):
                padded[i + j] = str(int(padded[i + j]) ^ int(generator[j]))

    remainder = ''.join(padded[len(data_bits):])
    return remainder

def crc_verify(received_bits: str, generator: str) -> bool:
    """Divide received frame (data+CRC) by generator; remainder should be 0."""
    n = len(generator) - 1
    padded = list(received_bits)

    for i in range(len(received_bits) - n):
        if padded[i] == '1':
            for j in range(len(generator)):
                padded[i + j] = str(int(padded[i + j]) ^ int(generator[j]))

    remainder = ''.join(padded[-(n):])
    return all(b == '0' for b in remainder)


def demo_crc():
    banner("CRC  –  Cyclic Redundancy Check")
    data      = "110100011"
    generator = "1011"       # divisor (degree-3 polynomial)

    section("SENDER SIDE")
    log("Sender", f"Data bits     = {data}", "send")
    log("Sender", f"Generator     = {generator}  (degree = {len(generator)-1})", "var")
    remainder = crc_compute(data, generator)
    transmitted = data + remainder
    log("Sender", f"CRC remainder = {remainder}", "var")
    log("Sender", f"Transmitted   = {data} + {remainder} = {transmitted}", "send")

    section("RECEIVER SIDE – No Error")
    ok = crc_verify(transmitted, generator)
    log("Receiver", f"Received bits = {transmitted}", "recv")
    log("Receiver", f"Remainder after division = {'000' if ok else '???'}", "var")
    log("Receiver", f"Result → {'✓ NO ERROR' if ok else '✗ ERROR'}",
        "success" if ok else "loss")

    section("RECEIVER SIDE – With Error (1 bit flipped)")
    bad = list(transmitted)
    bad[3] = '0' if bad[3] == '1' else '1'
    bad_bits = ''.join(bad)
    ok2 = crc_verify(bad_bits, generator)
    log("Receiver", f"Received bits = {bad_bits}  (bit 3 flipped)", "loss")
    log("Receiver", f"Result → {'✓ NO ERROR' if ok2 else '✗ ERROR DETECTED'}",
        "success" if ok2 else "loss")

    stats_table("CRC Summary", {
        "Generator polynomial": generator,
        "Data bits": data,
        "CRC appended": remainder,
        "Full frame": transmitted,
        "Detects single-bit errors": "Yes",
        "Detects burst errors ≤ degree": "Yes",
    })


# ══════════════════════════════════════════════════════
#  HAMMING CODE  (Error Correction)
# ══════════════════════════════════════════════════════
def hamming_encode(data_bits: str) -> str:
    """
    Encodes data bits into a Hamming code.
    Parity bits placed at positions 1,2,4,8,... (1-indexed).
    Uses even parity.
    Returns the full codeword as a binary string.
    """
    m = len(data_bits)
    # Find number of parity bits r such that 2^r >= m + r + 1
    r = 0
    while (2 ** r) < (m + r + 1):
        r += 1

    total = m + r
    codeword = ['0'] * (total + 1)   # 1-indexed → index 0 unused

    # Place data bits in non-power-of-2 positions
    j = 0
    for i in range(1, total + 1):
        if (i & (i - 1)) != 0:      # not a power of 2
            codeword[i] = data_bits[j]
            j += 1

    # Calculate parity bits
    for p in range(r):
        pos = 2 ** p
        parity = 0
        for i in range(1, total + 1):
            if i & pos:
                parity ^= int(codeword[i])
        codeword[pos] = str(parity)

    return ''.join(codeword[1:])   # drop index-0 placeholder


def hamming_decode(received: str) -> tuple[str, int]:
    """
    Detects and corrects single-bit errors.
    Returns (corrected_data_bits, error_position).
    error_position = 0 means no error.
    """
    total = len(received)
    codeword = ['0'] + list(received)   # make 1-indexed

    # Find number of parity bits
    r = 0
    while (2 ** r) <= total:
        r += 1

    # Calculate syndrome
    error_pos = 0
    for p in range(r):
        pos = 2 ** p
        parity = 0
        for i in range(1, total + 1):
            if i & pos:
                parity ^= int(codeword[i])
        if parity != 0:
            error_pos += pos

    # Correct the error
    if error_pos:
        codeword[error_pos] = '1' if codeword[error_pos] == '0' else '0'

    # Extract data bits (non-power-of-2 positions)
    data_bits = ''
    for i in range(1, total + 1):
        if (i & (i - 1)) != 0:
            data_bits += codeword[i]

    return data_bits, error_pos


def demo_hamming():
    banner("HAMMING CODE  –  Single-Bit Error Correction")
    data = "1011"

    section("SENDER SIDE – Encoding")
    log("Sender", f"Data bits = {data}  ({len(data)} bits)", "send")
    encoded = hamming_encode(data)
    log("Sender", f"Encoded Hamming codeword = {encoded}  ({len(encoded)} bits)", "send")

    # Show layout
    print()
    positions = list(range(1, len(encoded) + 1))
    header = "  Position : " + "  ".join(f"{p:2}" for p in positions)
    bits_row = "  Codeword : " + "  ".join(f"{b:2}" for b in encoded)
    parity_mark = "  Type     : " + "  ".join(
        ("P " if (i & (i - 1)) == 0 else "D ") for i in positions
    )
    print(C["var"] + header)
    print(C["send"] + bits_row)
    print(C["info"] + parity_mark + C["reset"])

    section("RECEIVER SIDE – No Error")
    decoded, ep = hamming_decode(encoded)
    log("Receiver", f"Received = {encoded}", "recv")
    log("Receiver", f"Syndrome (error pos) = {ep}  → {'No error' if ep==0 else f'Error at bit {ep}'}",
        "success" if ep == 0 else "loss")
    log("Receiver", f"Decoded data = {decoded}", "success")

    section("RECEIVER SIDE – With Single-Bit Error (flip bit 3)")
    bad = list(encoded)
    bad[2] = '0' if bad[2] == '1' else '1'   # flip index 2 = position 3
    bad_str = ''.join(bad)
    log("Receiver", f"Received (corrupted) = {bad_str}", "loss")
    decoded2, ep2 = hamming_decode(bad_str)
    log("Receiver", f"Syndrome = {ep2}  → Error detected at position {ep2}", "loss")
    log("Receiver", f"Corrected codeword = {hamming_encode(decoded2)}", "var")
    log("Receiver", f"Recovered data = {decoded2}", "success")
    ok = decoded2 == data
    log("Receiver", f"Matches original? {'✓ YES' if ok else '✗ NO'}",
        "success" if ok else "loss")

    stats_table("Hamming Code Summary", {
        "Data bits (m)": f"{data}  ({len(data)} bits)",
        "Parity bits (r)": len(encoded) - len(data),
        "Total codeword length": len(encoded),
        "Detects & corrects": "Single-bit errors",
        "Detects (not corrects)": "Double-bit errors",
    })


# ══════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════
if __name__ == "__main__":
    demo_checksum()
    demo_crc()
    demo_hamming()
    print()
