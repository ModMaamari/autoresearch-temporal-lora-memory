import sys

from memory_system.generate_context import build_context

if __name__ == "__main__":
    path, _ = build_context(" ".join(sys.argv[1:]) or "What should we try next?")
    print(path)
