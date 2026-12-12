"""Task 5: print the first whitespace-delimited word in 022.txt."""

from pathlib import Path

text = Path("/home/user/practice/022.txt").read_text(encoding="utf-8")
words = text.split()
print(words[0] if words else "")
