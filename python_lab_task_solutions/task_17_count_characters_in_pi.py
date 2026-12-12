"""Task 17: print the number of characters in /home/user/math/pi.txt."""

from pathlib import Path

text = Path("/home/user/math/pi.txt").read_text(encoding="utf-8")
print(len(text))
