"""
main.py - Interactive menu to run any protocol simulation
Usage:  python main.py
"""
import random
from core import banner, C, Station, Channel

SEED = 42

def menu():
    options = {
        "1": ("Pure ALOHA",            run_pure_aloha),
        "2": ("Slotted ALOHA",         run_slotted_aloha),
        "3": ("CSMA/CD (1-persistent)", run_csma_cd_1p),
        "4": ("CSMA/CD (nonpersistent)",run_csma_cd_np),
        "5": ("CSMA/CD (p-persistent)", run_csma_cd_pp),
        "6": ("CSMA/CA",               run_csma_ca),
        "7": ("Stop-and-Wait ARQ",     run_saw),
        "8": ("Go-Back-N ARQ",         run_gbn),
        "9": ("Selective Repeat ARQ",  run_sr),
        "C": ("CRC",                   run_crc),
        "K": ("Checksum",              run_checksum),
        "H": ("Hamming Code",          run_hamming),
        "T": ("TCP  – Visual + Real Demo",   run_tcp),
        "U": ("UDP  – Visual + Real Demo",   run_udp),
        "S": ("Socket Concepts + Templates", run_socket_concepts),
        "A": ("Run ALL",               run_all),
        "Q": ("Quit",                  None),
    }

    while True:
        print()
        print(C["header"] + "╔══════════════════════════════════════╗")
        print(C["header"] + "║   NETWORK PROTOCOLS SIMULATOR        ║")
        print(C["header"] + "╚══════════════════════════════════════╝" + C["reset"])
        for k, (name, _) in options.items():
            print(f"  {C['var']}{k:>2}{C['reset']}  {name}")
        print()
        choice = input(C["info"] + "  Select option: " + C["reset"]).strip().upper()

        if choice == "Q":
            print("Bye!")
            break
        elif choice in options:
            _, fn = options[choice]
            if fn:
                random.seed(SEED)
                fn()
        else:
            print(C["loss"] + "  Invalid choice.")


# ── Runners ──────────────────────────────────────────
def run_pure_aloha():
    from aloha import pure_aloha
    ch = Channel(loss_prob=0.15, corrupt_prob=0.05)
    pure_aloha([Station("A"), Station("B")], ch)

def run_slotted_aloha():
    from aloha import slotted_aloha
    ch = Channel(loss_prob=0.15, corrupt_prob=0.05)
    slotted_aloha([Station("A"), Station("B")], ch)

def run_csma_cd_1p():
    from csma import csma_cd
    ch = Channel(loss_prob=0.1, corrupt_prob=0.05)
    csma_cd([Station("A"), Station("B")], ch, method="1-persistent")

def run_csma_cd_np():
    from csma import csma_cd
    ch = Channel(loss_prob=0.1, corrupt_prob=0.05)
    csma_cd([Station("A"), Station("B")], ch, method="nonpersistent")

def run_csma_cd_pp():
    from csma import csma_cd
    ch = Channel(loss_prob=0.1, corrupt_prob=0.05)
    csma_cd([Station("A"), Station("B")], ch, method="p-persistent")

def run_csma_ca():
    from csma import csma_ca
    ch = Channel(loss_prob=0.1, corrupt_prob=0.05)
    csma_ca([Station("A"), Station("B")], ch)

def run_saw():
    from arq import stop_and_wait
    ch = Channel(loss_prob=0.25, corrupt_prob=0.1)
    stop_and_wait(Station("A"), Station("B"), ch, num_frames=6)

def run_gbn():
    from arq import go_back_n
    ch = Channel(loss_prob=0.25, corrupt_prob=0.0)
    go_back_n(Station("A"), Station("B"), ch,
              num_frames=8, window_size=4, seq_bits=3)

def run_sr():
    from arq import selective_repeat
    ch = Channel(loss_prob=0.2, corrupt_prob=0.1)
    selective_repeat(Station("A"), Station("B"), ch,
                     num_frames=8, window_size=4, seq_bits=3)

def run_crc():
    from error_codes import demo_crc
    demo_crc()

def run_checksum():
    from error_codes import demo_checksum
    demo_checksum()

def run_hamming():
    from error_codes import demo_hamming
    demo_hamming()

def run_tcp():
    from sockets import tcp_visual, tcp_real_demo
    tcp_visual()
    print()
    tcp_real_demo()

def run_udp():
    from sockets import udp_visual, udp_real_demo
    udp_visual()
    print()
    udp_real_demo()

def run_socket_concepts():
    from sockets import socket_concepts, code_templates
    socket_concepts()
    print()
    code_templates()

def run_all():
    for fn in [run_pure_aloha, run_slotted_aloha,
               run_csma_cd_1p, run_csma_ca,
               run_saw, run_gbn, run_sr,
               run_checksum, run_crc, run_hamming,
               run_tcp, run_udp, run_socket_concepts]:
        random.seed(SEED)
        fn()
        print()


if __name__ == "__main__":
    menu()