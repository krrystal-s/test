"""문제 1 상품 목록 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과해야 한다).

맞다고 볼 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않는다.
테스트 이름의 첫 토막(test_r4_…)이 harness/CONTRACT-1.md 「지킬 기능」 표의 번호다.
각 테스트 바로 위 주석은 그 테스트가 지키는 기능 이름(표의 말 그대로)이다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

DETAIL_RATING = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)


class FeatureTests(TestCase):
    def rows(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, f"{url} 응답 코드 {response.status_code}")
        return read_rows(response.content)

    def column(self, col, url="/products/"):
        """{상품명: 그 칸에 보이는 글자}"""
        return {name: row[col] for name, row in by_name(self.rows(url)).items()}

    def detail_rating(self, product):
        html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
        found = DETAIL_RATING.search(html)
        self.assertIsNotNone(found, f"{product.name} 상세에서 리뷰 머리의 별점을 찾지 못함")
        return " ".join(found.group(1).split())

    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_are_listed(self):
        cake = make_category("케이크", "cake", 1)
        for name in ["가 롤", "나 롤", "다 롤"]:
            make_product(name, cake)
        make_product("라 롤", cake, is_active=False)
        for url in ["/products/", "/products/?category=cake"]:
            with self.subTest(url=url):
                shown = names(self.rows(url))
                self.assertEqual(shown, ["가 롤", "나 롤", "다 롤"], f"{url}: 판매 중 3개 + 중지 1개 → {len(shown)}줄 {shown}")

    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name_order(self):
        bread = make_category("식빵", "bread", 2)  # 먼저 만들어서 id가 작지만 표시 순서는 뒤
        cake = make_category("케이크", "cake", 1)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        make_product("우유 식빵", bread)
        shown = names(self.rows())
        self.assertEqual(shown, ["녹차 롤", "호두 롤", "우유 식빵"], f"나열 순서 {shown}")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_sorted_and_cut_to_three(self):
        cake = make_category("케이크", "cake", 1)
        make_product("재료5", cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        shown = self.column("ingredients")["재료5"]
        self.assertEqual(shown, "달걀, 밀가루, 버터 외 2개", f"재료 5개 → 「{shown}」")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_has_no_remainder_four_has_one(self):
        cake = make_category("케이크", "cake", 1)
        make_product("재료4", cake, ingredients=["호두", "버터", "밀가루", "설탕"])
        make_product("재료3", cake, ingredients=["호두", "버터", "밀가루"])
        shown = self.column("ingredients")
        self.assertEqual(shown["재료3"], "밀가루, 버터, 호두", f"재료 3개 → 「{shown['재료3']}」")
        self.assertEqual(shown["재료4"], "밀가루, 버터, 설탕 외 1개", f"재료 4개 → 「{shown['재료4']}」")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_sums_open_stores_only(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        suwon = make_store("수원점", is_open=False)
        # 리뷰가 여러 개 있는 상품: 재고와 리뷰를 한 쿼리로 합치다 부풀려지는 실수를 잡는다
        make_product("재고7", cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[4, 5, (1, True)])
        make_product("휴업만", cake, stocks=[(main, 0), (suwon, 5)])
        make_product("휴업행만", cake, stocks=[(suwon, 5)])
        shown = self.column("stock")
        self.assertEqual(shown["재고7"], "7개", f"본점 3 + 강남점 4 + 수원점(휴업) 10 → 「{shown['재고7']}」")
        self.assertEqual(shown["휴업만"], "품절", f"영업 매장 0 + 휴업 매장 5 → 「{shown['휴업만']}」")
        self.assertEqual(shown["휴업행만"], "품절", f"휴업 매장 5만 있음 → 「{shown['휴업행만']}」")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_zero_is_soldout_one_is_one(self):
        cake = make_category("케이크", "cake", 1)
        main = make_store("본점")
        make_product("재고0", cake, stocks=[(main, 0)])
        make_product("재고1", cake, stocks=[(main, 1)])
        make_product("재고행없음", cake)
        shown = self.column("stock")
        self.assertEqual(shown["재고0"], "품절", f"영업 매장 재고 0개 → 「{shown['재고0']}」")
        self.assertEqual(shown["재고1"], "1개", f"영업 매장 재고 1개 → 「{shown['재고1']}」")
        self.assertEqual(shown["재고행없음"], "품절", f"재고 기록 없음 → 「{shown['재고행없음']}」")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_average_excludes_hidden_and_rounds_half_up(self):
        cake = make_category("케이크", "cake", 1)
        make_product("평균425", cake, reviews=[4, 4, 5, 4, (1, True)])  # 17 / 4 = 4.25 → 4.3
        make_product("평균424", cake, reviews=[5] * 6 + [4] * 19)  # 106 / 25 = 4.24 → 4.2
        make_product("평균433", cake, reviews=[4, 4, 5])  # 13 / 3 = 4.33 → 4.3
        shown = self.column("rating")
        self.assertEqual(shown["평균425"], "4.3 (4)", f"보이는 4, 4, 5, 4 + 숨김 1 → 「{shown['평균425']}」")
        self.assertEqual(shown["평균424"], "4.2 (25)", f"평균 4.24 → 「{shown['평균424']}」")
        self.assertEqual(shown["평균433"], "4.3 (3)", f"평균 4.33 → 「{shown['평균433']}」")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_no_visible_reviews(self):
        cake = make_category("케이크", "cake", 1)
        make_product("리뷰없음", cake)
        make_product("숨김만", cake, reviews=[(2, True)])
        shown = self.column("rating")
        self.assertEqual(shown["리뷰없음"], "리뷰 없음", f"리뷰 0개 → 「{shown['리뷰없음']}」")
        self.assertEqual(shown["숨김만"], "리뷰 없음", f"숨김 리뷰만 1개 → 「{shown['숨김만']}」")

    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        cake = make_category("케이크", "cake", 1)
        make_product("호두 롤", cake, slug="cake-001")
        row = by_name(self.rows())["호두 롤"]
        self.assertEqual(row["href"], "/products/cake-001/", f"slug cake-001 → 링크 {row['href']}")
        self.assertEqual(self.client.get(row["href"]).status_code, 200, "링크를 따라간 상세 화면이 열리지 않음")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change_shows_on_next_request(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("재고바뀜", cake, stocks=[(main, 3), (gangnam, 4)])
        before = self.column("stock")["재고바뀜"]
        self.assertEqual(before, "7개", f"본점 3 + 강남점 4 → 「{before}」")
        Stock.objects.filter(product=product, store=main).update(quantity=8)
        after = self.column("stock")["재고바뀜"]
        self.assertEqual(after, "12개", f"본점 3 → 8로 바꾼 뒤 새로 고침 → 「{after}」(8 + 4)")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_review_change_shows_on_next_request(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("리뷰바뀜", cake, reviews=[4, 5])
        before = self.column("rating")["리뷰바뀜"]
        self.assertEqual(before, "4.5 (2)", f"4, 5 → 「{before}」")
        added = Review.objects.create(product=product, rating=3, is_hidden=False)
        added_shown = self.column("rating")["리뷰바뀜"]
        self.assertEqual(added_shown, "4.0 (3)", f"3점 리뷰를 더한 뒤 → 「{added_shown}」")
        Review.objects.filter(pk=added.pk).update(is_hidden=True)
        hidden_shown = self.column("rating")["리뷰바뀜"]
        self.assertEqual(hidden_shown, "4.5 (2)", f"그 리뷰를 숨긴 뒤 → 「{hidden_shown}」")

    # 목록에서 상품의 종류 이름이 보인다
    def test_c1_category_name_is_shown(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("호두 롤", cake)
        make_product("우유 식빵", bread)
        shown = self.column("category")
        self.assertEqual(shown, {"호두 롤": "케이크", "우유 식빵": "식빵"}, f"종류 칸 {shown}")

    # 상품 상세의 리뷰 머리에 숨김 리뷰를 뺀 평균 별점과 리뷰 수가 보이고, 없으면 「리뷰 없음」이다
    def test_c2_detail_rating_head(self):
        cake = make_category("케이크", "cake", 1)
        average = make_product("평균425", cake, reviews=[4, 4, 5, 4, (1, True)])
        below = make_product("평균424", cake, reviews=[5] * 6 + [4] * 19)
        none = make_product("리뷰없음", cake, reviews=[(2, True)])
        self.assertEqual(self.detail_rating(average), "4.3 (4)", "상세: 보이는 4, 4, 5, 4 + 숨김 1")
        self.assertEqual(self.detail_rating(below), "4.2 (25)", "상세: 평균 4.24")
        self.assertEqual(self.detail_rating(none), "리뷰 없음", "상세: 숨김 리뷰만 1개")

    # 종류를 고르면 그 종류의 판매 중 상품만 보인다
    def test_c3_category_filter(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("호두 롤", cake)
        make_product("우유 식빵", bread)
        make_product("보리 식빵", bread)
        make_product("중지 식빵", bread, is_active=False)
        shown = names(self.rows("/products/?category=bread"))
        self.assertEqual(shown, ["보리 식빵", "우유 식빵"], f"식빵을 고른 목록 {shown}")
        self.assertEqual(self.client.get("/products/?category=nope").status_code, 404, "없는 종류를 골랐을 때 404가 아님")
