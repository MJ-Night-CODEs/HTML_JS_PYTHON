"""Task 13: count case-sensitive gmail.com matches in the pwmf file."""

from pathlib import Path

password_file = Path("/home/user/passwords/pwmf")
with password_file.open(encoding="utf-8", errors="replace") as file:
    print(sum("gmail.com" in line for line in file))
