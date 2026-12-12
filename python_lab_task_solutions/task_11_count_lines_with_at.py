"""Task 11: count lines containing @ in /home/user/passwords/pwmf."""

from pathlib import Path

password_file = Path("/home/user/passwords/pwmf")
with password_file.open(encoding="utf-8", errors="replace") as file:
    print(sum("@" in line for line in file))
