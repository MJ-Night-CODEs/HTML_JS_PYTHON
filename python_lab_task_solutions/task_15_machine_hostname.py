"""Task 15: print this machine's network hostname (Linux/Unix)."""

import os

print(os.uname().nodename)
