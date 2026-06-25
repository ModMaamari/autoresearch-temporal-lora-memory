from memory_system.window_manager import tick
from memory_system.generate_context import build_context

if __name__ == "__main__":
    window, closed = tick()
    build_context("What should we try next?")
    print(f"{'opened' if closed else 'current'}: {window['window_id']}")
