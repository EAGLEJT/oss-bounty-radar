import unittest
from datetime import datetime, timezone
from radar import is_candidate_eligible, extract_tracked_urls, build_alert_issue


class RadarTest(unittest.TestCase):
    def test_eligibility_filters_pr_stale_and_high_competition(self):
        now = datetime(2026, 12, 29, 2, 0, tzinfo=timezone.utc)
        fresh = {
            "state": "open",
            "comments": 3,
            "created_at": "2026-12-29T01:30:00Z",
            "updated_at": "2026-12-29T01:45:00Z",
        }
        self.assertTrue(is_candidate_eligible(fresh, max_comments=12, max_age_days=14, now=now))

        # Pull requests are ignored
        pr = {**fresh, "pull_request": {"url": "https://api.github.com/..."}}
        self.assertFalse(is_candidate_eligible(pr, max_comments=12, max_age_days=14, now=now))

        # High-competition issues are skipped
        crowded = {**fresh, "comments": 25}
        self.assertFalse(is_candidate_eligible(crowded, max_comments=12, max_age_days=14, now=now))

        # Old issues with old updated_at are skipped
        stale = {**fresh, "created_at": "2026-10-01T00:00:00Z", "updated_at": "2026-10-02T00:00:00Z"}
        self.assertFalse(is_candidate_eligible(stale, max_comments=12, max_age_days=14, now=now))

        # Older issue that was just labeled/updated today IS eligible
        newly_labeled = {**fresh, "created_at": "2026-12-01T00:00:00Z", "updated_at": "2026-12-29T01:50:00Z"}
        self.assertTrue(is_candidate_eligible(newly_labeled, max_comments=12, max_age_days=14, now=now))

    def test_dedup_extracts_target_urls(self):
        issues = [
            {"body": "Target Issue: https://github.com/Expensify/App/issues/111377\nSome text"},
            {"body": "Another: https://github.com/antiwork/gumroad/issues/999"},
        ]
        seen = extract_tracked_urls(issues)
        self.assertIn("https://github.com/Expensify/App/issues/111377", seen)
        self.assertIn("https://github.com/antiwork/gumroad/issues/999", seen)

    def test_alert_issue_format(self):
        title, body = build_alert_issue(
            {
                "repo": "Expensify/App",
                "number": 12345,
                "title": "Fix offline bill bug",
                "url": "https://github.com/Expensify/App/issues/12345",
                "payout": "$250+",
                "matchedLabel": "External,Help Wanted",
                "comments": 2,
                "createdAt": "2026-12-29T01:55:00Z",
                "excerpt": "Steps to reproduce...",
            },
            mention_user="EAGLEJT",
        )
        self.assertIn("[RADAR $250+]", title)
        self.assertIn("@EAGLEJT", body)
        self.assertIn("https://github.com/Expensify/App/issues/12345", body)


if __name__ == "__main__":
    unittest.main()
