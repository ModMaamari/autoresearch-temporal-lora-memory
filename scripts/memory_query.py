import sys

from memory_system.query import answer

if __name__ == "__main__":
    print(answer(" ".join(sys.argv[1:]) or "What should we try next?"))
