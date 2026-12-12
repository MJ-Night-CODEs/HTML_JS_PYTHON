"""Task 12: count lines without the character 2 in the pwmf file."""

from pathlib import Path

password_file = Path("/home/user/passwords/pwmf")
with password_file.open(encoding="utf-8", errors="replace") as file:
    print(sum("2" not in line for line in file))
