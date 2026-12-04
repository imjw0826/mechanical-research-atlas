"""Regression checks for the paper-only feed, without network requests."""
import copy
import datetime as dt
import json
import unittest
from unittest.mock import patch

import forfuturescientist_feed as feed


class PaperFeedTests(unittest.TestCase):
    def record(self, url="https://arxiv.org/abs/2611.34051", **changes):
        record = feed.item("A recent research paper", url, "arXiv", "preprint", 10,
                           dt.datetime(2026, 11, 25, tzinfo=dt.timezone.utc))
        return dict(record, **changes)

    def test_news_does_not_become_a_paper_because_of_its_publisher(self):
        self.assertFalse(feed.is_paper(self.record("https://www.nature.com/articles/d41586-026-03800-x", kind="paper")))
        self.assertFalse(feed.is_paper(self.record("https://news.mit.edu/story", kind="news")))
        self.assertFalse(feed.is_paper(self.record("https://github.com/user/demo", kind="discussion")))
        self.assertTrue(feed.is_paper(self.record("https://www.nature.com/articles/s41586-026-11228-6", kind="paper")))
        self.assertFalse(feed.is_paper(self.record("https://www.science.org/doi/abs/10.1126/science.aem8414", kind="paper", blurb="Science, Page 945-945, November 2026.", abstract="Science, Page 945-945, November 2026.")))

    def test_curated_publication_date_replaces_community_posting_date(self):
        editorial = {"title":"Verified title", "url":"https://arxiv.org/abs/2611.34051", "published":"2026-11-25T09:30:49Z",
                     "kind":"preprint", "venue":"arXiv", "headline":"왜 기억이 흔들릴까?", "summary":"원문에 근거한 해설"}
        source = self.record(time="2026-11-28T00:00:00Z", points=135)
        original = copy.deepcopy(source)
        with patch.object(feed, "NOW", dt.datetime(2026, 11, 29, tzinfo=dt.timezone.utc)):
            papers = feed.prepare_papers([source], [editorial])
        self.assertEqual(len(papers), 1)
        self.assertEqual(papers[0]["time"], editorial["published"])
        self.assertEqual(papers[0]["points"], 135)
        self.assertEqual(source, original)

    def test_old_and_future_papers_cannot_be_promoted_by_an_explainer(self):
        with patch.object(feed, "NOW", dt.datetime(2026, 11, 29, tzinfo=dt.timezone.utc)):
            papers = feed.prepare_papers([self.record(time="2020-01-01T00:00:00Z"), self.record(url="https://arxiv.org/abs/2612.10000", time="2027-01-01T00:00:00Z")], [])
        self.assertEqual(papers, [])

    def test_arxiv_versions_share_one_reading_identity(self):
        self.assertEqual(feed.paper_key("https://arxiv.org/pdf/2611.34051v2.pdf"), feed.paper_key("https://arxiv.org/abs/2611.34051"))

    def test_huggingface_keeps_original_publication_and_abstract(self):
        payload = [{"publishedAt":"2026-11-28T00:00:00Z", "paper":{"id":"2611.34051", "title":"Research", "publishedAt":"2026-11-25T09:30:49Z", "summary":"The original research abstract.", "authors":[]}}]
        with patch.object(feed, "fetch", return_value=json.dumps(payload).encode()):
            paper = feed.huggingface()[0]
        self.assertEqual(paper["time"], "2026-11-25T09:30:49+00:00")
        self.assertEqual(paper["abstract"], "The original research abstract.")

    def test_expanded_feed_keeps_more_than_the_previous_160_papers(self):
        records = [self.record(url=f"https://arxiv.org/abs/2611.{60000+i}", title=f"Distinct research {i}")
                   for i in range(310)]
        with patch.object(feed, "NOW", dt.datetime(2026, 11, 30, tzinfo=dt.timezone.utc)):
            papers = feed.prepare_papers(records, [])
        self.assertEqual(len(papers), 300)

    def test_cache_cannot_double_community_votes_or_renew_old_papers(self):
        live = self.record(points=150)
        old_copy = self.record(points=135)
        missing = self.record(url="https://arxiv.org/abs/2611.34232", title="Another paper")
        expired = self.record(url="https://arxiv.org/abs/2511.10000", title="Old paper", time="2025-11-20T00:00:00Z")
        combined = feed.combine_with_cache([live], [old_copy, missing, expired])
        with patch.object(feed, "NOW", dt.datetime(2026, 11, 30, tzinfo=dt.timezone.utc)):
            papers = feed.prepare_papers(combined, [])
        self.assertEqual(len(papers), 2)
        self.assertEqual(next(p for p in papers if p["id"]=="arxiv:2611.34051")["points"], 150)

    def test_new_journal_issue_cannot_renew_an_older_online_publication(self):
        record = self.record(url="https://www.science.org/doi/abs/10.1126/science.example", kind="paper", time="2026-11-26T00:00:00Z")
        verified = {"title":"Verified earlier paper", "url":"https://www.science.org/doi/10.1126/science.example", "published":"2026-10-15", "kind":"paper", "venue":"Science", "headline":"원문 확인", "summary":"10월 최초 공개"}
        with patch.object(feed, "NOW", dt.datetime(2026, 11, 30, tzinfo=dt.timezone.utc)):
            self.assertEqual(feed.prepare_papers([record], [verified]), [])

    def test_weekly_pick_of_an_older_paper_stays_for_thirty_days_from_the_pick(self):
        editorial = {"title":"Older paper", "url":"https://arxiv.org/abs/2609.37693", "published":"2026-09-29T14:36:16Z",
                     "kind":"preprint", "venue":"arXiv", "headline":"왜 이번 주에 화제가 됐을까?", "summary":"해설",
                     "week":"2026-W48", "picked_at":"2026-11-30"}
        with patch.object(feed, "NOW", dt.datetime(2026, 12, 4, tzinfo=dt.timezone.utc)):
            papers = feed.prepare_papers([], [editorial])
        self.assertEqual([p["id"] for p in papers], ["arxiv:2609.37693"])
        with patch.object(feed, "NOW", dt.datetime(2027, 1, 15, tzinfo=dt.timezone.utc)):
            self.assertEqual(feed.prepare_papers([], [editorial]), [])

    def test_newest_weekly_picks_lead_the_list(self):
        base = {"kind":"preprint", "venue":"arXiv", "headline":"질문?", "summary":"해설", "published":"2026-11-25T00:00:00Z"}
        older = dict(base, title="A", url="https://arxiv.org/abs/2611.00001", week="2026-W47", picked_at="2026-11-23")
        newer = dict(base, title="B", url="https://arxiv.org/abs/2611.00002", week="2026-W48", picked_at="2026-11-30")
        plain = dict(base, title="C", url="https://arxiv.org/abs/2611.00003")
        with patch.object(feed, "NOW", dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)):
            papers = feed.prepare_papers([], [plain, older, newer])
        self.assertEqual([p["title"] for p in papers], ["B", "A", "C"])
        self.assertEqual(feed.latest_week(papers)["id"], "2026-W48")

    def test_science_news_articles_are_not_papers(self):
        self.assertFalse(feed.is_paper(self.record("https://www.science.org/content/article/some-news", kind="paper")))
        self.assertTrue(feed.is_paper(self.record("https://www.science.org/doi/10.1126/science.abc1234", kind="paper")))


if __name__ == "__main__":
    unittest.main()
