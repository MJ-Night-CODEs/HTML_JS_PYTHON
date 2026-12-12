"""Task 14: count case-insensitive gmail.com matches in the pwmf file."""

from pathlib import Path

password_file = Path("/home/user/passwords/pwmf")
with password_file.open(encoding="utf-8", errors="replace") as file:
    print(sum("gmail.com" in line.lower() for line in file))
