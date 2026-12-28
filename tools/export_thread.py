#!/usr/bin/env python3
"""Claude Codeの会話の記録ファイル(jsonl)から、画面に見えている発言だけをmdに書き出す。

残すもの：発言者、時刻、本文
印だけ：画像 → ［画像：名前］、添付 → ［添付：名前］
入れないもの：考え中の中身、道具の記録、system-reminder、圧縮の要約

使い方：
  python3 -I tools/export_thread.py 記録.jsonl 出力.md "見出し"
  python3 -I tools/export_thread.py 記録.jsonl 出力.md "見出し" --me わたし --ai AI --tz 9
"""
import argparse, json, re
from datetime import datetime, timezone, timedelta

SR = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
ATT = re.compile(r'@"/[^"]*/(?:[0-9a-f]{8}-)?([^"/]+)"')
IMGNAMES = re.compile(r'named ((?:"[^"]+"[\s,]*)+)by (?:its|their) sender')
COMMAND = re.compile(r"^<(?:command-|local-command|bash-)")


def user_text(content):
    """持ち主の発言の本文を返す。発言でなければ空。"""
    if isinstance(content, str):
        content = [{"type": "text", "text": content}]
    if any(b.get("type") == "tool_result" for b in content):
        return ""
    texts, names, n_img = [], [], 0
    for b in content:
        if b.get("type") == "image":
            n_img += 1
        elif b.get("type") == "text":
            raw = b.get("text", "")
            for m in IMGNAMES.finditer(raw):
                names += re.findall(r'"([^"]+)"', m.group(1))
            s = SR.sub("", raw).strip()
            if not s or COMMAND.match(s) or (s.startswith("The ") and "attached image" in s[:40]):
                continue
            texts.append(ATT.sub(lambda m: "［添付：%s］" % m.group(1), s))
    marks = ["［画像：%s］" % n for n in names[:n_img]]
    marks += ["［画像］"] * (n_img - len(marks))
    return "\n\n".join(filter(None, [" ".join(marks)] + texts)).strip()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("src")
    p.add_argument("dst")
    p.add_argument("title")
    p.add_argument("--me", default="わたし", help="自分の表示名")
    p.add_argument("--ai", default="AI", help="AIの表示名")
    p.add_argument("--tz", type=float, default=9, help="時差（日本は9）")
    a = p.parse_args()
    tz = timezone(timedelta(hours=a.tz))

    turns = []  # [発言者, 時刻, 本文]
    with open(a.src, encoding="utf-8") as f:
        for line in f:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("isCompactSummary") or d.get("isMeta") or d.get("isSidechain"):
                continue
            content = (d.get("message") or {}).get("content") or []
            if d.get("type") == "user":
                who, text = a.me, user_text(content)
            elif d.get("type") == "assistant":
                if isinstance(content, str):
                    content = [{"type": "text", "text": content}]
                who = a.ai
                text = "\n\n".join(b.get("text", "") for b in content if b.get("type") == "text").strip()
            else:
                continue
            if not text:
                continue
            if who == a.ai and turns and turns[-1][0] == a.ai:
                turns[-1][2] += "\n\n" + text
                continue
            t = datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).astimezone(tz)
            turns.append([who, t.strftime("%Y-%m-%d %H:%M"), text])

    with open(a.dst, "w", encoding="utf-8") as f:
        f.write("# %s\n\n発言者・時刻・本文だけ。画像と添付は名前の印のみ。\n\n---\n\n" % a.title)
        for who, t, text in turns:
            f.write("## %s %s\n\n%s\n\n" % (t, who, text))
    print(len(turns), "件 ->", a.dst)


if __name__ == "__main__":
    main()
