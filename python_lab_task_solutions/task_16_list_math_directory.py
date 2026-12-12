"""Task 16: list the entries in /home/user/math."""

from pathlib import Path

math_dir = Path("/home/user/math")
print([entry.name for entry in math_dir.iterdir()])
