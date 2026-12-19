"""Compare successive local snapshots. Store only a bounded in-memory timeline."""
import hashlib
import os
import stat
from collections import deque
from datetime import datetime, timezone
from pathlib import Path


def files(folder):
    """Hash regular files directly inside a monitored directory."""
    folder = Path(folder)
    if not folder.is_dir() or folder.is_symlink():
        raise OSError('Unavailable folder')
    rows = {}
    skipped = 0
    remaining = 64 * 1024 * 1024
    for i, path in enumerate(folder.iterdir()):
        if i >= 500:
            raise OSError('Folder exceeds 500 entries')
        try:
            info = path.lstat()
            if stat.S_ISDIR(info.st_mode):
                continue
            if (not stat.S_ISREG(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 1024
                    or info.st_size > min(remaining, 8 * 1024 * 1024)):
                skipped += 1
                continue
            with path.open('rb') as stream:
                content = stream.read(info.st_size + 1)
            if len(content) != info.st_size:
                raise OSError
            remaining -= len(content)
            rows[path.name] = hashlib.sha256(content).hexdigest()
        except OSError:
            skipped += 1
    return rows, skipped


def severity(group, key, action):
    if group == 'Startup':
        return 'High'
    if group == 'Files' and (action == 'Removed' or key.lower().endswith(
            ('.exe', '.dll', '.ps1', '.cmd', '.bat', '.vbs', '.js', '.lnk'))):
        return 'Medium'
    return 'Info'


class Monitor:
    def __init__(self):
        self.last = {}
        self.events = deque(maxlen=500)
        self.sequence = 0

    def update(self, collectors):
        now = datetime.now(timezone.utc).isoformat(timespec='seconds')
        warnings = []
        current = {}
        for group, collect in collectors.items():
            try:
                rows, skipped = collect()
            except (OSError, ValueError, RuntimeError):
                warnings.append(group + ' unavailable. Previous baseline retained.')
                continue
            current[group] = rows
            if skipped:
                warnings.append(f'{group}: {skipped} excluded or unreadable. Comparison paused.')
                continue
            before = self.last.get(group, rows)
            for key in sorted(before.keys() | rows.keys()):
                if before.get(key) == rows.get(key):
                    continue
                action = 'Added' if key not in before else 'Removed' if key not in rows else 'Changed'
                self.sequence += 1
                self.events.appendleft(dict(id=self.sequence, time=now, group=group,
                                            action=action, item=key, previous=before.get(key),
                                            value=rows.get(key), severity=severity(group, key, action)))
            self.last[group] = rows
        return dict(observed=now, inventory=current, events=list(self.events), warnings=warnings)

