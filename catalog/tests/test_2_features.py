"""문제 2 회원가 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과해야 한다).

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않는다.
테스트 이름의 첫 토막(test_p2_…)이 harness/CONTRACT-2.md 「지킬 기능」 표의 번호다.
각 테스트 바로 위 주석은 기능 이름 · 기능 ID · 테스트 ID다(CLAUDE.md 「ID 규칙」). 할인율 설정값은 10%다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier


class FeatureTests(TestCase):
    def setUp(self):
        self.category = make_category("식빵")

    # 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_sees_list_price_everywhere(self):
        for price, want in [(4350, "4,350원"), (2990, "2,990원")]:  # Given: 정답 데이터셋 한 줄 = 한 행
            with self.subTest(price=price):
                product = make_product("빵", self.category, price=price)  # Given: 그 정가의 상품
                seen = screen_prices(self.client, product.slug, quantity=1, tier="basic")  # When: 일반 등급으로 화면을 연다
                # Then: 목록 · 상세 · 장바구니 · 주문 완료 모두 정가
                self.assertEqual(
                    [seen["list"], seen["detail"], seen["cart_unit"], seen["order_unit"]], [want] * 4
                )

    # 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_drops_under_ten_won(self):
        data = [(4350, "3,910원"), (5000, "4,500원"), (2990, "2,690원"), (4000, "3,600원")]  # Given: 정답 데이터셋
        for price, want in data:
            with self.subTest(price=price):
                product = make_product("빵", self.category, price=price)  # Given: 그 정가의 상품
                seen = screen_prices(self.client, product.slug, quantity=1, tier="gold")  # When: 골드로 화면을 연다
                # Then: 목록 · 상세 · 주문 완료 단가가 같은 회원가(장바구니 단가는 C1이 맡는다)
                self.assertEqual([seen["list"], seen["detail"], seen["order_unit"]], [want] * 3)

    # 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_amount_and_total(self):
        for tier, price, quantity, line, total in [
            ("gold", 5000, 3, "13,500원", "13,500원"),  # Given: 정답 데이터셋 — 골드 5,000원 3개
            ("basic", 4350, 2, "8,700원", "8,700원"),  # 일반 4,350원 2개
        ]:
            with self.subTest(tier=tier, price=price, quantity=quantity):
                product = make_product("빵", self.category, price=price)  # Given: 그 정가의 상품
                seen = screen_prices(self.client, product.slug, quantity=quantity, tier=tier)  # When: 담고 주문한다
                # Then: 장바구니 줄 금액 · 합계, 주문 완료 금액
                self.assertEqual([seen["cart_line"], seen["cart_total"], seen["order_total"]], [line, total, total])

        with self.subTest(case="골드 5,000원 1개 + 4,000원 2개"):
            first = make_product("빵 가", self.category, price=5000)  # Given: 상품 둘
            second = make_product("빵 나", self.category, price=4000)
            set_tier(self.client, "gold")  # When: 골드로 둘을 담고 장바구니를 연다(제공 도구는 상품 하나만 따라 한다)
            self.client.post("/cart/clear/")
            self.client.post(f"/cart/add/{first.slug}/", {"quantity": 1})
            self.client.post(f"/cart/add/{second.slug}/", {"quantity": 2})
            cart = self.client.get("/cart/").content.decode("utf-8")
            lines = {row["slug"]: row["line_total"] for row in _rows(cart, "data-line")}
            # Then: 줄 금액 4,500원 · 7,200원, 합계 11,700원
            self.assertEqual([lines[first.slug], lines[second.slug], _text(cart, "cart-total")],
                             ["4,500원", "7,200원", "11,700원"])
            order = self.client.post("/order/", follow=True).content.decode("utf-8")
            self.assertEqual(_text(order, "order-total"), "11,700원")  # Then: 주문 금액도 11,700원

    # 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_shows_applied_rate(self):
        product = make_product("빵", self.category, price=4350)  # Given: 상품 하나
        for tier, want in [("gold", "골드 회원 10% 할인"), ("basic", "")]:  # Given: 정답 데이터셋 — 골드는 배너, 일반은 없음
            with self.subTest(tier=tier):
                set_tier(self.client, tier)  # When: 등급을 고르고 목록 · 상세 · 장바구니를 연다
                pages = ["/products/", f"/products/{product.slug}/", "/cart/"]
                banners = [_text(self.client.get(url).content.decode("utf-8"), "member-banner") for url in pages]
                self.assertEqual(banners, [want] * 3)  # Then: 어느 화면이든 같은 배너(일반은 없음)
