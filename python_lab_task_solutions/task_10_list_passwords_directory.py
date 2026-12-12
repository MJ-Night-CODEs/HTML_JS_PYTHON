"""Task 10: list the entries in /home/user/passwords."""

from pathlib import Path

passwords_dir = Path("/home/user/passwords")
print([entry.name for entry in passwords_dir.iterdir()])
