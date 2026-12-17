"""문제 1 상품 목록 — 재현 테스트(고치기 전에는 실패하는 것이 정상, 고친 뒤 통과해야 한다).

테스트 이름의 첫 토막(test_g1_…)이 harness/CONTRACT-1.md 「재현 테스트」 표의 번호다.
"""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_products

QUERY_LIMIT = 8  # CONTRACT-1 G1: 상품 수와 무관하게 이 개수 이하


class ProblemTests(TestCase):
    def queries_for(self, url):
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get(url)
        self.assertEqual(response.status_code, 200, f"{url} 응답 코드 {response.status_code}")
        return len(captured.captured_queries)

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_does_not_grow_with_products(self):
        make_products(5)
        small = self.queries_for("/products/")
        make_products(20)  # 모두 25개
        large = self.queries_for("/products/")
        self.assertTrue(
            large == small,
            f"상품 5개 → 쿼리 {small}개, 상품 25개 → 쿼리 {large}개({large - small}개 증가)",
        )
        self.assertTrue(large <= QUERY_LIMIT, f"상품 25개 → 쿼리 {large}개(기준 {QUERY_LIMIT}개 이하)")
