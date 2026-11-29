"""Install or refresh the Antigravity desktop localization patch."""

import argparse
from pathlib import Path
import sys
import time

from _ag_common import find_app_dir, get_resources_dir, is_antigravity_running, run_cli_action
from antigravity_localization.desktop import apply_patch


def wait_and_auto_patch_after_update(relaunch=True):
    for _ in range(60):
        time.sleep(2)
        app_dir = find_app_dir()
        if app_dir and (Path(get_resources_dir(app_dir)) / "app.asar").is_file():
            time.sleep(4)
            return apply_patch(relaunch=relaunch and is_antigravity_running(app_dir))
    print("[错误] 等待官方更新核心包超时。")
    return False


def main():
    parser = argparse.ArgumentParser(description="安装或更新 Antigravity 桌面端汉化补丁")
    parser.add_argument("--no-pause", action="store_true")
    parser.add_argument("--no-relaunch", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--delay", type=int, nargs="?", const=5)
    mode.add_argument("--auto-post-update", action="store_true")
    args = parser.parse_args()

    def action(relaunch):
        if args.auto_post_update:
            return wait_and_auto_patch_after_update(relaunch)
        if args.delay is not None:
            time.sleep(max(0, args.delay))
        return apply_patch(relaunch=relaunch)

    pause = not (args.no_pause or args.auto_post_update or args.delay is not None)
    return run_cli_action(action, relaunch=not args.no_relaunch, pause=pause)


if __name__ == "__main__":
    sys.exit(main())
