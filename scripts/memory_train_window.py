import sys

from memory_system.train_lora import latest_closed_window, train_window

if __name__ == "__main__":
    print(train_window(sys.argv[1] if len(sys.argv) > 1 else latest_closed_window()))
