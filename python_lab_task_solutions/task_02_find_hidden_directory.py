"""Task 2: find the hidden directory in /home/user/secret."""

from pathlib import Path

secret_dir = Path("/home/user/secret")
for entry in secret_dir.iterdir():
    if entry.name.startswith(".") and entry.is_dir():
        print(entry.name)
