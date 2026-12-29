# OSS Bounty Radar (Zero-Cost 15-Minute Scanner)

A zero-dependency Python 3 + GitHub Actions radar that scans **verified real-money open-source bounty repositories** every **15 minutes** (24/7, \$0 cost, 0 AI quota consumed) and opens deduplicated GitHub alert issues the moment a fresh, low-competition bounty appears.

## Why This Exists
High-value open-source bounties (e.g. Expensify \$250+, Algora, Gumroad, Cal.com) get flooded with proposals within 20–30 minutes of posting. Running a lightweight pure-Python scanner on GitHub Actions every 15 minutes gives you first-mover detection without burning LLM tokens or paying for servers.

## Monitored Verified-Payout Whitelist (15 Active Repos)
- `Expensify/App` (`External` + `Help Wanted`, \$250+)
- `antiwork/gumroad` (`$50` – `$5K`)
- `calcom/cal.com` (`$50` – `$2K`)
- `screenpipe/screenpipe` (`$80` – `$500` / `💎 Bounty`)
- `golemcloud/golem` (`$1.5K` – `$3.5K` / `💎 Bounty`)
- `CapSoftware/Cap` (`💎 Bounty`)
- `twentyhq/twenty` (`💎 Bounty`)
- `activepieces/activepieces` (`💎 Bounty`)
- `coollabsio/coolify` (`💎 .`)
- `remotion-dev/remotion` (`💎 Bounty`)
- `keephq/keep` (`💎 Bounty`)
- `triggerdotdev/trigger.dev` (`💎 Bounty`)
- `documenso/documenso` (`💎 Bounty`)
- `maybe-finance/maybe` (`💎 Bounty`)
- `highlight/highlight` (`💎 Bounty`)

## Quick Test Locally
```bash
python3 -m unittest test_radar.py
python3 radar.py --dry-run
```

## Optional: Silent-Failure Cron Monitoring & Webhook Alerts
GitHub Actions scheduled workflows can silently pause or fail after repository inactivity. You can set:
- Repository Variable `HOOKPULSE_PING_URL`: a dead-man's switch heartbeat URL from [HookPulse](https://hookpulse-559279021259.asia-southeast1.run.app) to receive Slack/Discord alerts if the 15-minute radar ever stops running.
- Repository Secret `ALERT_WEBHOOK_URL`: optional Discord, Slack, or HookPulse webhook bucket URL for instant push notifications.
