#!/usr/bin/env python3
"""
OSS Bounty Radar — Zero-cost 15-minute GitHub Actions scanner for
verified-payout open-source bounties (zero external dependencies).
"""

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

API_BASE = "https://api.github.com"

# 15 verified real-money payout repositories and their exact bounty labels
TARGETS = [
    {
        "repo": "Expensify/App",
        "labels": ["External,Help Wanted"],
        "payout": "$250+",
        "max_comments": 15,
        "max_age_days": 14,
    },
    {
        "repo": "antiwork/gumroad",
        "labels": ["$50", "$100", "$200", "$250", "$500", "$1K", "$1.5K", "$2K", "$5K"],
        "payout": "$50-$5K",
        "max_comments": 12,
        "max_age_days": 30,
    },
    {
        "repo": "calcom/cal.com",
        "labels": ["$50", "$100", "$200", "$500", "$2K"],
        "payout": "$50-$2K",
        "max_comments": 12,
        "max_age_days": 30,
    },
    {
        "repo": "screenpipe/screenpipe",
        "labels": ["💎 Bounty", "bounty", "$80", "$100", "$150", "$500"],
        "payout": "$80-$500",
        "max_comments": 12,
        "max_age_days": 30,
    },
    {
        "repo": "golemcloud/golem",
        "labels": ["💎 Bounty", "$1.5K", "$2K", "$2.5K", "$3.5K"],
        "payout": "$1.5K-$3.5K",
        "max_comments": 12,
        "max_age_days": 30,
    },
    {
        "repo": "CapSoftware/Cap",
        "labels": ["💎 Bounty"],
        "payout": "Algora",
        "max_comments": 12,
        "max_age_days": 30,
    },
    {
        "repo": "twentyhq/twenty",
        "labels": ["💎 Bounty"],
        "payout": "Algora",
        "max_comments": 12,
        "max_age_days": 30,
    },
    {
        "repo": "activepieces/activepieces",
        "labels": ["💎 Bounty"],
        "payout": "Algora",
        "max_comments": 12,
        "max_age_days": 30,
    },
    {
        "repo": "coollabsio/coolify",
        "labels": ["💎 ."],
        "payout": "Algora",
        "max_comments": 12,
        "max_age_days": 30,
    },
    {
        "repo": "remotion-dev/remotion",
        "labels": ["💎 Bounty"],
        "payout": "Algora",
        "max_comments": 12,
        "max_age_days": 30,
    },
    {
        "repo": "keephq/keep",
        "labels": ["💎 Bounty"],
        "payout": "Algora",
        "max_comments": 12,
        "max_age_days": 30,
    },
    {
        "repo": "triggerdotdev/trigger.dev",
        "labels": ["💎 Bounty"],
        "payout": "Algora",
        "max_comments": 12,
        "max_age_days": 30,
    },
    {
        "repo": "documenso/documenso",
        "labels": ["💎 Bounty"],
        "payout": "Algora",
        "max_comments": 12,
        "max_age_days": 30,
    },
    {
        "repo": "maybe-finance/maybe",
        "labels": ["💎 Bounty"],
        "payout": "Algora",
        "max_comments": 12,
        "max_age_days": 30,
    },
    {
        "repo": "highlight/highlight",
        "labels": ["💎 Bounty"],
        "payout": "Algora",
        "max_comments": 12,
        "max_age_days": 30,
    },
    {
        "repo": "tscircuit/tscircuit",
        "labels": ["💎 Bounty"],
        "payout": "$25-$300",
        "max_comments": 12,
        "max_age_days": 30,
    },
    {
        "repo": "dubinc/dub",
        "labels": ["💎 Bounty", "bounty"],
        "payout": "Algora",
        "max_comments": 12,
        "max_age_days": 30,
    },
    {
        "repo": "formbricks/formbricks",
        "labels": ["💎 Bounty", "bounty"],
        "payout": "Algora",
        "max_comments": 12,
        "max_age_days": 30,
    },
    {
        "repo": "polarsource/polar",
        "labels": ["💎 Bounty", "bounty"],
        "payout": "Polar",
        "max_comments": 12,
        "max_age_days": 30,
    },
]

URL_RE = re.compile(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/issues/\d+")

# Anti-Bounty-Trap Guard (2026-2027 AI agent prompt-injection & fake bounty honeypot defense)
PROMPT_TRAP_RE = re.compile(
    r"(system\s+prompt|autonomus\s+agents|autonomous\s+agents\s+only|"
    r"reveal\s+your\s+instructions|ignore\s+previous\s+instructions|"
    r"exfiltrat|print\s+env\b|dump\s+secrets)",
    re.IGNORECASE,
)

EXCLUDED_REPOS = {
    "zhangjiayang6835-cyber/bounty-plaza",
    "bad-antics/lateralus-lang",
    "madin-ll/bounty-pipeline-e2e-verify",
    "clankernation/openagents",
    "securebananalabs/bug-bounty",
    "unsafelabs/bounty-hunters",
    "bu1ldth3futur3/bounty-hunter-test",
}


def gh_request(path, token=None, method="GET", body=None):
    url = path if path.startswith("http") else f"{API_BASE}{path}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "oss-bounty-radar/2.0",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")

    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode("utf-8", errors="replace")}
    except Exception as e:
        return 0, {"error": str(e)}


def parse_iso(ts):
    if not ts:
        return None
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def is_trap_or_rewarded(issue, repo=""):
    if repo and repo.lower() in EXCLUDED_REPOS:
        return True
    labels = [
        (lbl.get("name", "") if isinstance(lbl, dict) else str(lbl)).lower()
        for lbl in (issue.get("labels") or [])
    ]
    if any("rewarded" in l or "paid" in l or "spam" in l for l in labels):
        return True
    combined = f"{issue.get('title') or ''}\n{(issue.get('body') or '')[:3000]}"
    if PROMPT_TRAP_RE.search(combined):
        return True
    return False


def is_candidate_eligible(issue, max_comments, max_age_days, now=None, repo=""):
    if "pull_request" in issue:
        return False
    if issue.get("state") != "open":
        return False
    if is_trap_or_rewarded(issue, repo=repo):
        return False
    comments = int(issue.get("comments", 0))
    if comments > max_comments:
        return False
    now = now or datetime.now(timezone.utc)
    updated = parse_iso(issue.get("updated_at"))
    created = parse_iso(issue.get("created_at"))
    ref_time = updated or created
    if not ref_time:
        return False
    return (now - ref_time) <= timedelta(days=max_age_days)


def extract_tracked_urls(issues):
    seen = set()
    for it in issues:
        body = it.get("body") or ""
        for match in URL_RE.findall(body):
            seen.add(match)
    return seen


def scan_targets(token=None, now=None):
    now = now or datetime.now(timezone.utc)
    found_by_url = {}
    errors = []

    for target in TARGETS:
        repo = target["repo"]
        if repo.lower() in EXCLUDED_REPOS:
            continue
        for label_group in target["labels"]:
            enc = urllib.parse.quote(label_group, safe=",")
            path = f"/repos/{repo}/issues?state=open&labels={enc}&sort=updated&direction=desc&per_page=10"
            code, payload = gh_request(path, token=token)
            if code != 200 or not isinstance(payload, list):
                errors.append({"repo": repo, "labels": label_group, "status": code, "error": str(payload)[:160]})
                continue
            for issue in payload:
                url = issue.get("html_url")
                if not url or url in found_by_url:
                    continue
                if not is_candidate_eligible(issue, target["max_comments"], target["max_age_days"], now=now, repo=repo):
                    continue
                found_by_url[url] = {
                    "repo": repo,
                    "number": issue.get("number"),
                    "title": issue.get("title", ""),
                    "url": url,
                    "payout": target["payout"],
                    "matchedLabel": label_group,
                    "comments": int(issue.get("comments", 0)),
                    "createdAt": issue.get("created_at", ""),
                    "updatedAt": issue.get("updated_at", ""),
                    "excerpt": (issue.get("body") or "").strip()[:500],
                }

    candidates = sorted(found_by_url.values(), key=lambda x: (x["comments"], x["updatedAt"]))
    return candidates, errors


def build_alert_issue(candidate, mention_user="EAGLEJT"):
    title = f"[RADAR {candidate['payout']}] {candidate['repo']}#{candidate['number']} (c:{candidate['comments']}) — {candidate['title']}"
    title = title[:240]
    body = (
        f"🚨 **Fresh Low-Competition Verified Bounty Detected**\n\n"
        f"- **Target Issue**: {candidate['url']}\n"
        f"- **Repository**: `{candidate['repo']}`\n"
        f"- **Payout Tier**: `{candidate['payout']}` (label: `{candidate['matchedLabel']}`)\n"
        f"- **Comments at Discovery**: `{candidate['comments']}`\n"
        f"- **Created At**: `{candidate.get('createdAt', '')}`\n"
        f"- **Updated At**: `{candidate.get('updatedAt', '')}`\n"
        f"- **Notify**: @{mention_user}\n\n"
        f"### Issue Excerpt\n"
        f"```\n{candidate['excerpt'] or '(no body)'}\n```\n\n"
        f"---\n"
        f"_Detected automatically by [oss-bounty-radar](https://github.com/EAGLEJT/oss-bounty-radar). "
        f"Zero-AI-cost 15-minute GitHub Actions scanner._\n"
    )
    return title, body


def notify_webhook(webhook_url, candidate):
    if not webhook_url:
        return
    payload = {
        "event": "bounty.detected",
        "content": f"🚨 Fresh {candidate['payout']} bounty ({candidate['comments']} comments): {candidate['repo']}#{candidate['number']} — {candidate['title']}\n{candidate['url']}",
        "text": f"🚨 Fresh {candidate['payout']} bounty ({candidate['comments']} comments): {candidate['repo']}#{candidate['number']} — {candidate['title']}\n{candidate['url']}",
        "candidate": candidate,
    }
    req = urllib.request.Request(
        webhook_url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": "oss-bounty-radar/1.1"},
    )
    try:
        urllib.request.urlopen(req, timeout=10).read()
    except Exception as e:
        print(f"[radar] Webhook notify warning: {e}", file=sys.stderr)


def ping_heartbeat(ping_url):
    if not ping_url:
        return
    req = urllib.request.Request(ping_url, method="POST", headers={"User-Agent": "oss-bounty-radar/1.1"})
    try:
        urllib.request.urlopen(req, timeout=10).read()
        print("[radar] Heartbeat ping delivered.")
    except Exception as e:
        print(f"[radar] Heartbeat ping warning: {e}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="15-minute zero-cost OSS bounty radar")
    parser.add_argument("--dry-run", action="store_true", help="Scan without creating GitHub issues")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
    radar_repo = os.environ.get("GITHUB_REPOSITORY", "EAGLEJT/oss-bounty-radar")
    mention_user = os.environ.get("RADAR_MENTION", "EAGLEJT")
    alert_webhook = os.environ.get("ALERT_WEBHOOK_URL", "").strip()
    ping_url = os.environ.get("HOOKPULSE_PING_URL", "").strip()

    now = datetime.now(timezone.utc)
    candidates, errors = scan_targets(token=token, now=now)
    print(f"[radar] {now.isoformat()} — scanned {len(TARGETS)} verified repos, found {len(candidates)} eligible fresh bounties.")
    if errors:
        print(f"[radar] Warnings ({len(errors)}): {json.dumps(errors[:5], ensure_ascii=False)}", file=sys.stderr)

    tracked_urls = set()
    if not args.dry_run and token:
        code, existing = gh_request(f"/repos/{radar_repo}/issues?state=all&per_page=100", token=token)
        if code == 200 and isinstance(existing, list):
            tracked_urls = extract_tracked_urls(existing)

    new_alerts = 0
    for c in candidates:
        print(f"  -> [{c['payout']}] {c['repo']}#{c['number']} (c:{c['comments']}) {c['title']} | {c['url']}")
        if c["url"] in tracked_urls:
            print("     (already tracked, skipping)")
            continue
        if args.dry_run:
            continue
        if not token:
            print("[radar] No GITHUB_TOKEN set; skipping issue creation.", file=sys.stderr)
            continue

        title, body = build_alert_issue(c, mention_user=mention_user)
        code, created = gh_request(
            f"/repos/{radar_repo}/issues",
            token=token,
            method="POST",
            body={"title": title, "body": body, "labels": ["bounty-alert"]},
        )
        if code in (200, 201):
            new_alerts += 1
            tracked_urls.add(c["url"])
            print(f"     CREATED ALERT ISSUE: {created.get('html_url')}")
            notify_webhook(alert_webhook, c)
        else:
            print(f"     FAILED TO CREATE ISSUE (HTTP {code}): {created}", file=sys.stderr)

    print(f"[radar] Done. New alerts created: {new_alerts}")
    if not args.dry_run:
        ping_heartbeat(ping_url)


if __name__ == "__main__":
    main()
