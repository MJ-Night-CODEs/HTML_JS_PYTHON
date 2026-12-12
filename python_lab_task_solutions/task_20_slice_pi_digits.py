"""Task 20: extract digits from the requested pi.txt index ranges."""

from pathlib import Path

text = Path("/home/user/math/pi.txt").read_text(encoding="utf-8")

# Python's slice end is exclusive, so 5010 includes index 5009.
inclusive_range = "".join(character for character in text[4999:5010] if character.isdigit())
half_open_range = "".join(character for character in text[4999:5009] if character.isdigit())

print("4999 to 5009 inclusive (11 positions):", inclusive_range)
print("4999:5009 slice (10 positions):", half_open_range)
