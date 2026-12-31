# SPDX-License-Identifier: MIT
"""Coalesce Plasma package writes before changing or notifying a client."""
import argparse
import fcntl
import os
import subprocess
import time

THEMES = ('local.mist.light', 'local.mist.glass')


def read_package(defaults):
    try:
        return (defaults / 'package').read_text().strip()
    except (FileNotFoundError, UnicodeDecodeError):
        return ''


def stable_package(defaults):
    previous = read_package(defaults)
    # PathChanged may arrive between truncate and close, or during a rename.
    for _ in range(10):
        time.sleep(.025)
        current = read_package(defaults)
        if current and previous == current:
            return current
        previous = current
    return ''


def follow(defaults, apply, notify=False, remove=False):
    if not defaults.is_dir():
        return
    # Serialize overlapping path events without leaving a lock file in KConfig.
    fd = os.open(defaults, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        send = notify and os.environ.get('DBUS_SESSION_BUS_ADDRESS')
        pending = {}
        for _ in range(10):
            package = '' if remove else stable_package(defaults)
            if not package and not remove:
                return
            # Preserve unsent refreshes if Plasma switches again mid-write.
            # Dict keys deduplicate commands without changing their order.
            pending.update(dict.fromkeys(apply(package)))
            if send:
                for command in list(pending):
                    if not remove and read_package(defaults) != package:
                        break
                    subprocess.run(command, check=False)
                    del pending[command]
            if remove or read_package(defaults) == package:
                return
        # Further changes are handled by the queued systemd path event.
    finally:
        os.close(fd)


def main(defaults, apply):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--remove', action='store_true')
    parser.add_argument('--notify', action='store_true')
    args = parser.parse_args()
    follow(defaults, apply, args.notify, args.remove)
