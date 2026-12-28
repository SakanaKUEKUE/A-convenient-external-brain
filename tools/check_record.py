#!/usr/bin/env python3
"""Claude Codeの会話の記録ファイル(jsonl)が、今も書かれているかを確かめる。

保存の前に走らせる。最後の発言が古いままなら、今の会話は手元に残っていない。

使い方：
  python3 -I tools/check_record.py
"""
import glob, json, os
from datetime import datetime, timezone

files = sorted(glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl")), key=os.path.getmtime)
if not files:
    print("記録ファイルが一つもない")
    raise SystemExit(1)

now = datetime.now(timezone.utc)
for path in files[-3:]:
    last, n = None, 0
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("timestamp") and d.get("type") in ("user", "assistant"):
                last, n = d["timestamp"], n + 1
    print(path)
    if last:
        t = datetime.fromisoformat(last.replace("Z", "+00:00"))
        age = (now - t).total_seconds() / 60
        print("  最後の記録：%s（%d分前）、%d件" % (t.astimezone().strftime("%Y-%m-%d %H:%M"), age, n))
        if age > 30:
            print("  ！ 30分以上止まっている。今の会話が書かれていないかもしれない")
