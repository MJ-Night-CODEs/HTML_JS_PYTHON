"""Bit-to-signal encoders for common digital line coding mechanisms."""

from dataclasses import dataclass


LEVELS = {1: "+V", 0: "0 V", -1: "−V"}


@dataclass(frozen=True)
class EncodedBit:
    """Signal level during each half of one bit cell, plus a teaching note."""
    bit: str
    first_half: int
    second_half: int
    note: str

    @property
    def levels(self) -> tuple[int, int]:
        return self.first_half, self.second_half


SCHEMES = (
    "NRZ-L",
    "NRZ-I",
    "Polar RZ",
    "Manchester",
    "Differential Manchester",
    "AMI",
    "Pseudoternary",
)

CONVENTIONS = {
    "NRZ-L": "1 = −V, 0 = +V; level stays constant through the bit.",
    "NRZ-I": "1 causes a transition at the bit start; 0 causes no transition. Initial level is configurable.",
    "Polar RZ": "1 = +V then 0 V; 0 = −V then 0 V. Each pulse returns to zero halfway through the bit.",
    "Manchester": "0 = +V then −V; 1 = −V then +V. There is always a mid-bit transition.",
    "Differential Manchester": "There is always a mid-bit transition; 0 adds a transition at the bit start, 1 does not.",
    "AMI": "0 = 0 V; each 1 alternates +V, −V, +V, … (first mark is +V).",
    "Pseudoternary": "1 = 0 V; each 0 alternates +V, −V, +V, … (first space pulse is +V).",
}


def encode_bits(bits: str, scheme: str, initial_level: int = 1) -> list[EncodedBit]:
    """Encode a binary string as two half-bit levels for a selected line code.

    NRZ waveforms use the same value in both halves. RZ and biphase codes use
    the two halves to show their return-to-zero or mid-bit transition.
    """
    clean = bits.replace(" ", "").replace("_", "")
    if not clean:
        raise ValueError("Enter at least one bit (0 or 1).")
    if any(bit not in "01" for bit in clean):
        raise ValueError("The bit stream can contain only 0 and 1 (spaces are allowed).")
    if scheme not in SCHEMES:
        raise ValueError(f"Unknown line code: {scheme}")
    if initial_level not in (-1, 1):
        raise ValueError("Initial signal level must be +V or −V.")

    output: list[EncodedBit] = []
    signal = initial_level
    mark_polarity = 1
    space_polarity = 1
    for bit in clean:
        if scheme == "NRZ-L":
            level = -1 if bit == "1" else 1
            output.append(EncodedBit(bit, level, level, f"{bit} maps directly to {LEVELS[level]} for the full bit."))
        elif scheme == "NRZ-I":
            if bit == "1":
                signal = -signal
                note = f"1: invert at the bit boundary; signal is now {LEVELS[signal]}."
            else:
                note = f"0: no boundary transition; signal remains {LEVELS[signal]}."
            output.append(EncodedBit(bit, signal, signal, note))
        elif scheme == "Polar RZ":
            pulse = 1 if bit == "1" else -1
            output.append(EncodedBit(bit, pulse, 0, f"{bit}: send {LEVELS[pulse]} in first half, return to 0 V in second half."))
        elif scheme == "Manchester":
            first, second = ((-1, 1) if bit == "1" else (1, -1))
            output.append(EncodedBit(bit, first, second, f"{bit}: mid-bit transition {LEVELS[first]} → {LEVELS[second]}."))
        elif scheme == "Differential Manchester":
            if bit == "0":
                signal = -signal
                boundary = "transition at start"
            else:
                boundary = "no transition at start"
            first = signal
            second = -first
            signal = second
            output.append(EncodedBit(bit, first, second,
                                     f"{bit}: {boundary}; mandatory mid-bit transition {LEVELS[first]} → {LEVELS[second]}."))
        elif scheme == "AMI":
            if bit == "1":
                level = mark_polarity
                mark_polarity = -mark_polarity
                note = f"1: alternating mark pulse {LEVELS[level]}."
            else:
                level = 0
                note = "0: no pulse; line is at 0 V."
            output.append(EncodedBit(bit, level, level, note))
        else:  # Pseudoternary
            if bit == "0":
                level = space_polarity
                space_polarity = -space_polarity
                note = f"0: alternating space pulse {LEVELS[level]}."
            else:
                level = 0
                note = "1: no pulse; line is at 0 V."
            output.append(EncodedBit(bit, level, level, note))
    return output


def clean_bits(bits: str) -> str:
    """Normalize spaces/underscores and validate a user bit string."""
    clean = bits.replace(" ", "").replace("_", "")
    if not clean or any(bit not in "01" for bit in clean):
        raise ValueError("Enter one or more bits using only 0 and 1.")
    return clean
