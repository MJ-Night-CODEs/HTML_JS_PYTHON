"""Task 19: count the digit 9 in pi.txt."""

from pathlib import Path

text = Path("/home/user/math/pi.txt").read_text(encoding="utf-8")
print(text.count("9"))
