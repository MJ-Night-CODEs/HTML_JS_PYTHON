from pathlib import Path
import sys


def count_lines(file_path: str) -> int:
    path = Path(file_path)
    with path.open("r", encoding="utf-8", errors="replace") as f:
        return sum(1 for _ in f)


def main() -> None:
    if len(sys.argv) > 1:
        target = sys.argv[1]
    else:
        target = input("Enter the path to the text file: ").strip()

    try:
        total_lines = count_lines(target)
        print(f"Total lines in '{target}': {total_lines}")
    except FileNotFoundError:
        print(f"Error: File not found -> '{target}'")
    except IsADirectoryError:
        print(f"Error: '{target}' is a directory, not a file.")
    except OSError as exc:
        print(f"Error reading '{target}': {exc}")


if __name__ == "__main__":
    main()