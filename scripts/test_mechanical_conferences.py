"""Scientific-corpus safeguards: publication identity, exclusions and coverage."""
import unittest

from build_mechanical_conferences import validate
from mechanical_conferences import compile_venue, plain, category, VENUES


def record(doi='10.1115/detc2025-100', **overrides):
    data = {'DOI': doi, 'title': ['A Mechanism for Robotic Manipulation'],
            'event': {'acronym': 'IDETC-CIE2025'},
            'container-title': ['Volume 1: Mechanisms and Robotics'],
            'resource': {'primary': {'URL': 'https://asmedigitalcollection.asme.org/IDETC-CIE/proceedings/IDETC-CIE2025/89190/V001T01A001/1225700'}},
            'abstract': '<jats:title>Abstract</jats:title><jats:p>Robotic manipulation requires contact planning. We introduce a mechanism that preserves stable contact.</jats:p>',
            'author': [{'given': 'A.', 'family': 'Researcher'}]}
    data.update(overrides)
    return data


class MechanicalCensusTests(unittest.TestCase):
    def compile(self, items):
        return compile_venue(VENUES[0], items, [])

    def test_author_sentence_preserved_without_jats_heading(self):
        data = self.compile([record()])
        self.assertEqual(data['papers'][0]['summary'], 'We introduce a mechanism that preserves stable contact.')
        validate(data)

    def test_front_matter_retained_as_explicit_exclusion(self):
        front = record(doi='10.1115/DETC2025-FM1', title=['IDETC-CIE2025 Front Matter'], author=[])
        data = self.compile([record(), front])
        self.assertEqual(data['coverage']['source_records'], 2)
        self.assertEqual(len(data['papers']), 1)
        self.assertEqual(len(data['volumes'][0]['excluded_dois']), 1)
        validate(data)

    def test_same_title_different_doi_is_not_silently_merged(self):
        data = self.compile([record(), record(doi='10.1115/detc2025-101')])
        self.assertEqual(len(data['papers']), 2)
        validate(data)

    def test_repeated_doi_fails(self):
        with self.assertRaises(AssertionError):
            self.compile([record(), record(doi='10.1115/DETC2025-100')])

    def test_no_summary_is_not_invented(self):
        with self.assertRaises(AssertionError):
            self.compile([record(abstract='')])

    def test_wrong_event_not_included(self):
        data = self.compile([record(), record(doi='10.1115/detc2024-100', event={'acronym': 'IDETC-CIE2024'})])
        self.assertEqual(len(data['papers']), 1)

    def test_dropped_source_record_rejected(self):
        data = self.compile([record()])
        data['volumes'][0]['source_dois'].append('10.1115/detc2025-999')
        with self.assertRaises(AssertionError):
            validate(data)

    def test_wrong_volume_assignment_rejected(self):
        data = self.compile([record()])
        data['papers'][0]['volume_id'] = 'different'
        with self.assertRaises(AssertionError):
            validate(data)

    def test_physical_topic_precedes_generic_machine_learning(self):
        self.assertEqual(category('Machine Learning for Film Cooling', '', 'general'), ('thermal', 'title_rule'))

    def test_entity_and_inline_math_text_preserved(self):
        self.assertEqual(plain('<jats:title>Abstract</jats:title><jats:p>H<jats:sub>2</jats:sub> &amp; O<jats:sub>2</jats:sub>: x &amp;lt; 5.</jats:p>'), 'H2 & O2: x < 5.')


if __name__ == '__main__':
    unittest.main()
