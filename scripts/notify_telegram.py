#!/usr/bin/env python3
"""Send structured HTML execution summary to Telegram."""

import html
import json
import os
import re
import sys
import urllib.request


def _redact(text: str) -> str:
    """Remove token-shaped values from text before sending it to Telegram."""
    text = re.sub(r"(AIza)[A-Za-z0-9_\-]{10,}", r"\1***", text)
    text = re.sub(r"(ghp_|gho_|ghu_|ghs_|ghr_)[A-Za-z0-9_]{8,}", r"\1***", text)
    text = re.sub(r"github_pat_[A-Za-z0-9_]{8,}", "github_pat_***", text)
    text = re.sub(r"sk-[A-Za-z0-9_\-]{8,}", "sk-***", text)
    return text


def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print("Telegram notification skipped: missing credentials.")
        return 0

    title = sys.argv[1] if len(sys.argv) > 1 else "GitHub Actions Workflow"
    logfile = sys.argv[2] if len(sys.argv) > 2 else "curate.log"
    status = os.environ.get("JOB_STATUS", "completed")
    target = os.environ.get("REPO_TARGET", "all")
    trigger = os.environ.get("TRIGGER_NAME", "workflow")

    summary = "No log captured."
    live_links = []
    if os.path.exists(logfile):
        try:
            with open(logfile, "r", encoding="utf-8", errors="replace") as f:
                full_content = f.read()
                lines = full_content.splitlines()
                summary = _redact("\n".join(lines[-10:]).strip())
                for url in re.findall(r"https://[a-zA-Z0-9_\-\.]+github\.io[^\s\"'>,\)]+", full_content):
                    clean_url = url.rstrip(".")
                    if clean_url not in live_links:
                        live_links.append(clean_url)
        except Exception as e:
            summary = f"Error reading log: {e}"

    has_failed = (status != "success") or ("failed" in summary.lower() and "0 failed" not in summary.lower())
    icon = "❌" if has_failed else "✅"
    display_status = "failure" if has_failed else status

    safe_title = html.escape(title)
    safe_status = html.escape(display_status)
    safe_target = html.escape(target)
    safe_trigger = html.escape(trigger)
    safe_summary = html.escape(summary)

    live_block = ""
    if live_links:
        link_items = "\n".join(
            f"• <a href=\"{html.escape(u, quote=True)}\">{html.escape(u.split('/')[-2] or 'Showcase Gallery')}</a>"
            for u in live_links[:10]
        )
        live_block = f"\n\n<b>🌐 Live Demos Deployed:</b>\n{link_items}\n"

    text = (
        f"{icon} <b>GitHub Actions: {safe_title}</b>\n\n"
        f"<b>Status:</b> {safe_status}\n"
        f"<b>Target:</b> <code>{safe_target}</code>\n"
        f"<b>Trigger:</b> {safe_trigger}"
        f"{live_block}\n"
        f"<pre>{safe_summary}</pre>"
    )

    payload = json.dumps({
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
    }).encode("utf-8")

    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            print("Telegram notification delivered successfully.")
    except Exception as e:
        print(f"Failed to deliver Telegram notification: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
