"""Task 7: print the number of characters in 022.txt."""

from pathlib import Path

text = Path("/home/user/practice/022.txt").read_text(encoding="utf-8")
print(len(text))
