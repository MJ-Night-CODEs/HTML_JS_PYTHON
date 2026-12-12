"""Task 6: count lowercase and uppercase t characters in 022.txt."""

from pathlib import Path

text = Path("/home/user/practice/022.txt").read_text(encoding="utf-8")
print(sum(character in ("t", "T") for character in text))
