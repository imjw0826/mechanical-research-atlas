"""Regression checks for census identity, inclusion, and author-text fidelity."""
import unittest

from ai_conferences import category, compile_venue, excerpt, reconcile


def event(number, title='A useful learning method', kind='Poster', url=None, authors=None, **kw):
    return {'id': number, 'uid': '', 'name': title, 'eventtype': kind, 'event_type': kind,
            'authors': [{'fullname': a} for a in (authors or ['A. Researcher'])],
            'paper_url': url, 'topic': None, 'decision': 'Accept (Poster)',
            'sourceurl': 'https://openreview.net/group?id=ICLR.cc/2026/Conference',
            'virtualsite_url': f'/virtual/2026/poster/{number}', **kw}


class ConferenceCensusTests(unittest.TestCase):
    def test_blank_or_reused_uids_do_not_remove_different_papers(self):
        groups, _ = reconcile([event(1, title='Alpha'), event(2, title='Beta')])
        self.assertEqual(len(groups), 2)

    def test_oral_alias_and_poster_are_one_paper(self):
        groups, _ = reconcile([
            event(1, url='https://openreview.net/forum?id=realid'),
            event(2, kind='Oral', url='https://openreview.net/forum?id=2026-Oral--123-fake'),
        ])
        self.assertEqual({p['id'] for p in groups[0]}, {1, 2})
        self.assertEqual(len(groups), 1)

    def test_changed_oral_title_is_joined_by_real_forum(self):
        groups, _ = reconcile([
            event(1, title='Old title', url='https://openreview.net/forum?id=real'),
            event(2, title='Updated oral title', kind='Oral', url='https://openreview.net/forum?id=real'),
        ])
        self.assertEqual(len(groups), 1)

    def test_same_title_without_shared_authors_is_not_silently_merged(self):
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            reconcile([event(1, authors=['Alice']), event(2, authors=['Bob'])])

    def test_nonpapers_are_explained_not_lost(self):
        blog = event(2, title='A blog', event_type='Blog Track Poster')
        groups, excluded = reconcile([event(1), blog])
        self.assertEqual(len(groups), 1)
        self.assertEqual(excluded[0]['reason'], 'blog_post_not_paper')
        self.assertEqual(excluded[0]['event_id'], 2)

    def test_contribution_sentence_is_author_text_not_generated_claim(self):
        abstract = 'Robust learning remains difficult. We introduce a robust learner with calibrated uncertainty. Results follow.'
        summary, kind, truncated = excerpt(abstract)
        self.assertEqual(summary, 'We introduce a robust learner with calibrated uncertainty.')
        self.assertIn(summary, abstract)
        self.assertEqual(kind, 'abstract_excerpt')
        self.assertFalse(truncated)

    def test_author_tldr_precedes_abstract_and_missing_text_fails(self):
        summary, kind, _ = excerpt('An abstract.', 'Author-provided concise claim.')
        self.assertEqual(summary, 'Author-provided concise claim.')
        self.assertEqual(kind, 'author_tldr')
        with self.assertRaises(ValueError):
            excerpt('')

    def test_official_topic_precedes_title_keyword(self):
        self.assertEqual(category('Reinforcement Learning->Deep RL', 'Language agents'), ('rl', 'official_topic'))
        self.assertEqual(category(None, 'LLM Agents'), ('language', 'title_rule'))
        self.assertEqual(category(None, 'A novel framework'), ('other', 'unclassified'))

    def test_downloads_only_poster_cannot_disappear(self):
        with self.assertRaisesRegex(AssertionError, 'Downloads contains'):
            compile_venue('iclr', 2026, [event(1)], {'1': 'We present an algorithm.'},
                          '<a href="/virtual/2026/poster/2" class="Poster">', '2026-12-07', {})

    def test_all_events_covered_presentations_retained(self):
        events = [event(1, url='https://openreview.net/forum?id=real'),
                  event(2, kind='Oral', url='https://openreview.net/forum?id=real')]
        corpus = compile_venue('iclr', 2026, events, {'1': 'We present an algorithm.', '2': 'We present an algorithm.'},
                               '<a href="/virtual/2026/poster/1" class="Poster">', '2026-12-07', {})
        self.assertEqual(corpus['coverage']['unique_papers'], 1)
        self.assertEqual(corpus['papers'][0]['event_ids'], [1, 2])
        self.assertEqual(corpus['papers'][0]['presentations'], ['Oral', 'Poster'])
        self.assertEqual(corpus['coverage']['missing_source_event_ids'], [])


if __name__ == '__main__':
    unittest.main()
