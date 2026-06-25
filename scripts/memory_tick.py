from memory_system.window_manager import tick

if __name__ == "__main__":
    window, closed = tick()
    print(f"{'opened' if closed else 'current'}: {window['window_id']}")
