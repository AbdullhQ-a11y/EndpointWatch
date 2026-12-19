"""Windows inventory, read-only. Do not collect command lines or credentials."""
import hashlib
import json
import os
import subprocess
from pathlib import Path


def execute(name, *args):
    path = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32' / name
    try:
        return subprocess.run([str(path), *args], check=True, timeout=12,
                              capture_output=True, creationflags=0x08000000).stdout.decode('utf-8', 'replace')
    except subprocess.SubprocessError as error:
        raise RuntimeError from error


def processes():
    raw = execute(r'WindowsPowerShell\v1.0\powershell.exe', '-NoProfile', '-NonInteractive',
                  '-Command', '[Console]::OutputEncoding=[Text.Encoding]::UTF8;'
                  'Get-Process | Select-Object Id,ProcessName | ConvertTo-Json -Compress')
    entries = json.loads(raw.lstrip('\ufeff'))
    if not isinstance(entries, list) or not entries:
        raise ValueError
    return {str(row['Id']): row['ProcessName'] for row in entries}, 0


def parse_tcp(raw):
    rows = {}
    for line in raw.splitlines():
        parts = line.split()
        if len(parts) == 5 and parts[0] == 'TCP' and parts[-1].isdigit():
            _, local, remote, state, pid = parts
            if state in ('ESTABLISHED', 'LISTENING'):
                rows[f'PID {pid} | {local} → {remote}'] = state
    return rows, 0


def connections():
    return parse_tcp(execute('netstat.exe', '-ano'))


def startup():
    import winreg
    rows = {}
    for label, root in [('User', winreg.HKEY_CURRENT_USER), ('Machine', winreg.HKEY_LOCAL_MACHINE)]:
        for subkey in ('Run', 'RunOnce'):
            try:
                key = winreg.OpenKey(root, r'Software\Microsoft\Windows\CurrentVersion' + '\\' + subkey)
            except FileNotFoundError:
                continue
            with key:
                for index in range(winreg.QueryInfoKey(key)[1]):
                    name, value, _ = winreg.EnumValue(key, index)
                    rows[f'{label}/{subkey}/{name}'] = hashlib.sha256(str(value).encode()).hexdigest()
    return rows, 0

