"""Task 3: print the size of file70 inside the hidden directory."""

from pathlib import Path

target = Path("/home/user/secret/.hidden/file70")
print(target.stat().st_size)
