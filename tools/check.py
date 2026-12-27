#!/usr/bin/env python3
"""公開前のチェック。使い方: python3 tools/check.py [--words 家庭の言葉の一覧.txt]
見つけた値そのものは表示しない（ログも公開されるため）。"""
import base64, hashlib, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BAD_NAMES = re.compile(r'(backup.*\.(txt|json)$|ouchi-settei|(^|/)juku.*\.txt$|(^|/)\.env|\.pem$|\.key$|credentials|\.private-words)', re.I)
RULES = [
    ('メールアドレス', re.compile(r'[A-Za-z0-9._%+-]+@(?!anthropic\.com)[A-Za-z0-9-]+\.[A-Za-z]{2,}')),
    ('電話番号', re.compile(r'(?<![\d.-])0\d{1,3}-\d{2,4}-\d{4}(?![\d-])')),
    ('APIキー・トークン', re.compile(r'ghp_\w{20}|github_pat_\w{20}|AKIA[0-9A-Z]{16}|AIza[\w-]{30}|sk-[\w-]{20}|xox[bp]-\w+|-----BEGIN [A-Z ]*PRIVATE KEY')),
    ('暗証番号の直書き', re.compile(r'''\bpin2?["']?\s*[:=]\s*["']\d{4,}["']''')),
    ('バックアップの文字', re.compile(r'HIKKOSHI\d?:[A-Za-z0-9+/.=]{40}')),
    ('日付ごとの予定', re.compile(r'''["']20(?!30)\d\d-\d\d-\d\d["']\s*:\s*[\[{]|\b(from|to)\s*:\s*["']20\d\d-|^20(?!30)\d\d-\d\d-\d\d\s+\S+\s''', re.M)),
    ('外部からの読みこみ', re.compile(r'''(?:src|href)=["'](?:https?:)?//|url\(["']?(?:https?:)?//|@import|\b(?:fetch|sendBeacon|WebSocket|EventSource|import)\(\s*["'`](?:https?|wss?):''')),
]

def main():
    words = []
    if '--words' in sys.argv:
        words = [w.strip() for w in Path(sys.argv[sys.argv.index('--words') + 1]).read_text(encoding='utf-8').splitlines() if w.strip() and w[0] != '#']
    files = subprocess.run(['git', 'ls-files', '-co', '--exclude-standard', '-z'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split('\0')
    bad = []
    for name in sorted(set(filter(None, files))):
        path = ROOT / name
        if not path.is_file():
            continue
        if BAD_NAMES.search(name):
            bad.append(f'{name}: 入れてはいけない種類のファイル')
        try:
            text = path.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            continue
        plain = re.sub(r'base64,[A-Za-z0-9+/=]+', 'base64,', text)
        for label, rx in RULES:
            if name == 'tools/check.py':
                break
            for m in rx.finditer(plain):
                bad.append(f'{name}:{plain.count(chr(10), 0, m.start()) + 1}: {label}')
        for i, w in enumerate(words, 1):
            if w in plain:
                bad.append(f'{name}: 家庭の言葉の一覧 {i}行目')
        if name.endswith('.html'):
            csp = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]*)">', text)
            if not csp:
                bad.append(f'{name}: CSP がない')
                continue
            for s in re.findall(r'<script>(.*?)</script>', text, re.S):
                if "'sha256-%s'" % base64.b64encode(hashlib.sha256(s.encode()).digest()).decode() not in csp.group(1):
                    bad.append(f'{name}: CSP のハッシュが古い（作り直しが必要）')
            if re.search(r'<script[^>]+>|\son(click|error|load|change|input)="', text):
                bad.append(f'{name}: CSP で動かない書き方がある')
            if re.search(r'(?<![\w.])(?:Function|eval)\(', plain):
                bad.append(f'{name}: CSP で止まる書き方（Function・eval）がある')
    print('\n'.join(bad) if bad else 'OK: 問題は見つかりませんでした')
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main())
