"""ID 검사: notes/FEATURE_MAP.md와 reservations 테스트 주석의 기능 · 테스트 ID가 맞는지 본다."""

from django.test import SimpleTestCase

from catalog.tests import ids

APP_NAME = "reservations"


class IdTests(SimpleTestCase):
    def check(self, kind):
        found = [line for line in ids.problems(APP_NAME) if line.startswith(f"[{kind}]")]
        self.assertEqual(found, [], f"\n어긋난 곳 {len(found)}개:\n" + "\n".join(found))

    def test_id_format(self):
        self.check("형식")

    def test_id_no_duplicates(self):
        self.check("중복")

    def test_id_matches_mapping(self):
        self.check("대조")
