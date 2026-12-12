"""Task 4: list the entries in /home/user/practice."""

from pathlib import Path

practice_dir = Path("/home/user/practice")
print([entry.name for entry in practice_dir.iterdir()])
