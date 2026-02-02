import os
import time
import platform
from pathlib import Path

CHECK_INTERVAL = 60   # 1 минута
TOTAL_CHECKS = 5


def get_steam_path():
    system = platform.system()

    if system == "Windows":
        import winreg
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Valve\Steam"
        ) as key:
            steam_path, _ = winreg.QueryValueEx(key, "SteamPath")
            return Path(steam_path)

    elif system == "Darwin":  # macOS
        return Path.home() / "Library/Application Support/Steam"

    elif system == "Linux":
        return Path.home() / ".steam/steam"

    else:
        raise RuntimeError("Unsupported OS")


def parse_acf(acf_path):
    data = {}
    with open(acf_path, encoding="utf-8", errors="ignore") as f:
        for line in f:
            if '"' in line:
                parts = line.strip().split('"')
                if len(parts) >= 4:
                    data[parts[1]] = parts[3]
    return data


def get_active_download(steamapps_path):
    for acf in steamapps_path.glob("appmanifest_*.acf"):
        data = parse_acf(acf)
        state = int(data.get("StateFlags", 0))

        # Steam download states
        if state & 1024 or state & 2048:
            return {
                "appid": data.get("appid"),
                "name": data.get("name", "Unknown")
            }
    return None


def get_folder_size(path):
    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total


def main():
    steam_path = get_steam_path()
    steamapps = steam_path / "steamapps"
    downloading = steamapps / "downloading"

    print(f"Steam найден: {steam_path}")

    last_size = 0

    for minute in range(1, TOTAL_CHECKS + 1):
        active = get_active_download(steamapps)

        if not active:
            print(f"[{minute}/5] Нет активных загрузок")
            time.sleep(CHECK_INTERVAL)
            continue

        appid = active["appid"]
        name = active["name"]
        download_dir = downloading / appid

        if not download_dir.exists():
            print(f"[{minute}/5] {name} — загрузка на паузе")
            time.sleep(CHECK_INTERVAL)
            continue

        current_size = get_folder_size(download_dir)
        speed = (current_size - last_size) / CHECK_INTERVAL / (1024 * 1024)

        print(
            f"[{minute}/5] Игра: {name} | "
            f"Скорость: {speed:.2f} MB/s"
        )

        last_size = current_size
        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
