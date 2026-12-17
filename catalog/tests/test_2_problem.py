"""문제 2 회원가 — 재현 테스트(고치기 전에는 실패하는 것이 정상, 고친 뒤 통과해야 한다).

테스트 이름의 첫 토막(test_c1_…)이 harness/CONTRACT-2.md 「재현 테스트」 표의 번호다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class ProblemTests(TestCase):
    def setUp(self):
        self.product = make_product("호두 깜빠뉴", make_category("식빵"), price=4350)

    # 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_unit_matches_detail_price(self):
        # Given: 골드 등급, 정가 4,350원 상품 2개 / When: 상세 → 장바구니 → 주문
        seen = screen_prices(self.client, self.product.slug, quantity=2, tier="gold")
        # Then: 장바구니 단가 = 상세 회원가, 장바구니 합계 = 주문 금액
        self.assertEqual(seen["cart_unit"], seen["detail"])
        self.assertEqual(seen["cart_total"], seen["order_total"])

    # 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_discount_rate_setting_reaches_every_screen(self):
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):  # Given: 이 테스트 안에서만 15%
            # When: 골드로 호두 깜빠뉴 2개를 목록 → 상세 → 장바구니 → 주문까지 따라 한다
            report = follow_report(screen_prices(self.client, self.product.slug, quantity=2, tier="gold"))
        # Then: 다섯 곳 모두 3,690원 · 「골드 회원 15% 할인」
        self.assertTrue(all(ok for ok, _ in report.values()), describe_follow(report))

    # 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_once_and_not_hardcoded(self):
        found = source_report()  # Given/When: 앱 코드에서 설정 참조와 할인 숫자 · 문구를 찾는다
        # Then: 설정 참조 1곳, 하드코딩 0곳
        self.assertEqual(len(found["setting_reads"]), 1, f"설정 참조 {found['setting_reads']}")
        self.assertEqual(found["literals"], [], f"하드코딩 {found['literals']}")
