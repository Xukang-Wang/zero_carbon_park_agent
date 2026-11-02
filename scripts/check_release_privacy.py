"""Inspect the staged source tree without printing secret values. Python stdlib only."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def main():
    paths = git('ls-files', '-z').decode().split('\0')
    secrets = []
    env = ROOT / '.env'
    if env.exists():
        for line in env.read_text(encoding='utf-8-sig').splitlines():
            if '=' in line and not line.lstrip().startswith('#'):
                key, value = line.split('=', 1)
                value = value.strip().strip('\"\'')
                if re.search(r'KEY|TOKEN|PASSWORD|SECRET', key, re.I) and len(value) >= 12 and value != 'your-api-key-here':
                    secrets.append(value.encode())
    issues = []
    patterns = [rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----', rb'\bgh[pousr]_[A-Za-z0-9]{30,}\b',
                rb'\bsk-[A-Za-z0-9_-]{24,}\b', rb'\bAKIA[0-9A-Z]{16}\b']
    for path in filter(None, paths):
        lower = path.lower()
        if (Path(path).name.startswith('.env') and Path(path).name != '.env.example') or lower.startswith(('presentation/', 'data/exports/', '.aws/', '.codex/')) or re.search(r'\.(db|sqlite3?|pem|key)(-|$)', lower):
            issues.append((path, 'private/runtime path'))
        content = git('show', ':' + path)
        if any(secret in content for secret in secrets):
            issues.append((path, 'local credential value'))
        if any(re.search(pattern, content) for pattern in patterns):
            issues.append((path, 'credential pattern'))
    for path, category in issues:
        print(f'BLOCKED: {path} ({category})')
    print(f'Checked {len(list(filter(None, paths)))} staged/index files; findings: {len(issues)}. Secret values are never printed.')
    return 1 if issues else 0


if __name__ == '__main__':
    raise SystemExit(main())
