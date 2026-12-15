"""Run the interactive Serial Line Internet Protocol (SLIP) simulation."""

from slip_sim.simulation import SlipSimulation


def main() -> None:
    print("=" * 68)
    print("SLIP — Serial Line Internet Protocol: interactive byte simulation")
    print("Watch one IPv4 datagram travel over a serial line and get decoded.")
    print("SLIP is a simple framing method; it is not PPP and has no link checksum.")
    print("=" * 68)
    mode_choice = input("Mode: [1] step-by-step, [2] auto [1]: ").strip()
    mode = "AUTO" if mode_choice == "2" else "STEP"
    delay = 0.1
    if mode == "AUTO":
        try:
            delay = max(0.0, float(input("Pause between byte groups in seconds [0.1]: ") or "0.1"))
        except ValueError:
            print("Invalid delay; using 0.1 seconds.")
    demo = input("Append C0 and DB payload bytes to demonstrate SLIP escaping? [Y/n]: ").strip().lower()
    add_reserved = demo not in ("n", "no")
    SlipSimulation(mode, delay, add_reserved).run()


if __name__ == "__main__":
    main()
