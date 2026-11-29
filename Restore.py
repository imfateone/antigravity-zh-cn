"""Restore the original Antigravity desktop bundle."""

import argparse
import sys

from _ag_common import run_cli_action
from antigravity_localization.desktop import restore


def main():
    parser = argparse.ArgumentParser(description="还原 Antigravity 桌面端官方英文版本")
    parser.add_argument("--no-pause", action="store_true")
    parser.add_argument("--no-relaunch", action="store_true")
    args = parser.parse_args()
    return run_cli_action(restore, relaunch=not args.no_relaunch, pause=not args.no_pause)


if __name__ == "__main__":
    sys.exit(main())
