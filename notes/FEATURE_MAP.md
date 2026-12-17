# 기능 · 코드 · 테스트 매핑

- 읽는 법 1: 바뀐 파일 → 아래 「기능」 표에서 그 파일이 있는 행을 찾아 그 행의 테스트만 먼저 실행한다(`manage.py test <라벨>`).
- 읽는 법 2: 바뀐 파일이 「공용」 표에 있거나 이 매핑에 없으면 테스트를 전부 실행한다. 끝에는 늘 `check.py all`을 돌린다.
- 이 표는 `catalog/tests/test_2_ids.py` · `reservations/tests/test_3_ids.py`가 테스트 주석과 맞는지 검사한다. ID 규칙은 CLAUDE.md 「ID 규칙」이다.
- 문제 1 테스트(`test_1_*`)는 baseline-1로 잠겨 있어 주석에 ID가 없다. 매핑에만 ID를 적는다. 문제 2 · 3의 행은 각 문제의 테스트를 만들 때 더한다.

## 기능

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | catalog/views.py:product_list | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_are_listed | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | catalog/views.py:product_list | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name_order | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | catalog/models.py:Product.ingredient_names · catalog/views.py:product_list · templates/catalog/product_list.html | T-CATALOG-003-FUNC-001 → test_r3_ingredients_sorted_and_cut_to_three<br>T-CATALOG-003-FUNC-002 → test_r3_three_has_no_remainder_four_has_one | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | catalog/models.py:Product.stock_total · catalog/views.py:product_list · templates/catalog/product_list.html | T-CATALOG-004-FUNC-001 → test_r4_sums_open_stores_only<br>T-CATALOG-004-FUNC-002 → test_r4_zero_is_soldout_one_is_one | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | catalog/models.py:Product.rating_summary · catalog/views.py:product_list · templates/catalog/product_list.html | T-CATALOG-005-FUNC-001 → test_r5_average_excludes_hidden_and_rounds_half_up<br>T-CATALOG-005-FUNC-002 → test_r5_no_visible_reviews | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | templates/catalog/product_list.html · catalog/urls.py · catalog/shop_views.py:product_detail | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | catalog/views.py:product_list · catalog/models.py:Product.stock_total · catalog/models.py:Product.rating_summary | T-CATALOG-007-FUNC-001 → test_r7_stock_change_shows_on_next_request<br>T-CATALOG-007-FUNC-002 → test_r7_review_change_shows_on_next_request | R7 |
| F-CATALOG-008 | 목록에서 상품의 종류 이름이 보인다 | catalog/views.py:product_list · templates/catalog/product_list.html | T-CATALOG-008-FUNC-001 → test_c1_category_name_is_shown | C1 |
| F-CATALOG-009 | 상품 상세의 리뷰 머리에 숨김 리뷰를 뺀 평균 별점과 리뷰 수가 보이고, 없으면 「리뷰 없음」이다 | catalog/shop_views.py:product_detail · templates/catalog/product_detail.html · catalog/models.py:Product.rating_summary | T-CATALOG-009-FUNC-001 → test_c2_detail_rating_head | C2 |
| F-CATALOG-010 | 종류를 고르면 그 종류의 판매 중 상품만 보인다 | catalog/views.py:product_list | T-CATALOG-010-FUNC-001 → test_c3_category_filter | C3 |
| F-CATALOG-011 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | catalog/views.py:product_list · catalog/models.py:Product.ingredient_names · catalog/models.py:Product.stock_total · catalog/models.py:Product.rating_summary · templates/catalog/product_list.html | T-CATALOG-011-REG-001 → test_g1_query_count_does_not_grow_with_products | G1 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/templatetags/member.py:member_price · templates/catalog/product_list.html | T-PRICING-001-FUNC-001 → test_p1_basic_tier_sees_list_price_everywhere | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | catalog/shop_views.py:product_detail · catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/templatetags/member.py:member_price | T-PRICING-002-FUNC-001 → test_p2_gold_price_drops_under_ten_won | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · templates/catalog/cart.html · templates/catalog/order_complete.html | T-PRICING-003-FUNC-001 → test_p3_line_amount_and_total | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | catalog/context_processors.py:member · templates/partials/header_extra.html | T-PRICING-004-FUNC-001 → test_p4_banner_shows_applied_rate | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | catalog/shop_views.py:cart_view · catalog/shop_views.py:product_detail | T-PRICING-005-REG-001 → test_c1_cart_unit_matches_detail_price | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | catalog/shop_views.py:cart_view · catalog/shop_views.py:order_create · catalog/templatetags/member.py:member_price · catalog/context_processors.py:member · templates/partials/header_extra.html | T-PRICING-006-REG-001 → test_g1_discount_rate_setting_reaches_every_screen | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | catalog/shop_views.py · catalog/templatetags/member.py · catalog/context_processors.py · templates/partials/header_extra.html | T-PRICING-007-REG-001 → test_g2_rate_read_once_and_not_hardcoded | G2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | reservations/views.py:reservation_new · reservations/models.py:Reservation · reservations/models.py:Notification · templates/reservations/done.html | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_is_saved_with_notification | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | reservations/views.py:reservation_new · reservations/models.py:PickupSetting | T-PICKUP-002-FUNC-001 → test_rp2_pickup_time_within_hours_until_30_min_before_close | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | reservations/views.py:reservation_new | T-PICKUP-003-FUNC-001 → test_rp3_pickup_from_two_hours_after_now | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | reservations/views.py:reservation_new | T-PICKUP-004-FUNC-001 → test_rp4_pickup_date_within_seven_days | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | reservations/views.py:reservation_new | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | reservations/views.py:reservation_new · reservations/models.py:DailyCapacity · reservations/models.py:Reservation | T-PICKUP-006-FUNC-001 → test_rp6_over_daily_limit_is_refused_with_remaining | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | reservations/views.py:reservation_new | T-PICKUP-007-FUNC-001 → test_prio_only_highest_priority_message_is_shown | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | reservations/views.py:reservation_new · reservations/models.py:PickupSetting | T-PICKUP-008-REG-001 → test_c1_closed_weekday_refused_other_days_accepted | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | reservations/views.py:reservation_new · reservations/models.py:DailyCapacity · reservations/models.py:Reservation | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_sum_across_times | C2 |

- 문제 2 · 3의 행은 2단계 원인 분석이 정한 수정 후 코드 위치다. 테스트 칸은 3단계(기능 중심 테스트)에서 채운다 — 비어 있는 동안 ID 검사는 그 행을 건너뛴다.

## 공용

모든 화면이 실행하는 파일이다. 바뀌면 테스트를 전부 실행한다.

| 공용 파일 | 구분 | 근거 |
|---|---|---|
| templates/base.html | 공용 | 모든 화면 템플릿이 `{% extends "base.html" %}`(templates/catalog/*.html · templates/reservations/*.html 첫 줄) |
| templates/partials/nav_extra.html | 공용 | `templates/base.html:55`가 include |
| templates/partials/header_extra.html | 공용 | `templates/base.html:57`가 include |
| catalog/context_processors.py:member | 공용 | `bakery/settings.py:43`에 등록 — 모든 템플릿 렌더에 실행 |
| bakery/settings.py | 공용 | 미들웨어 · 템플릿 · 세션 설정(`bakery/settings.py:23-43`) |
| bakery/urls.py | 공용 | `ROOT_URLCONF`(`bakery/settings.py:33`) — 모든 요청의 주소 연결(`bakery/urls.py:4-5`) |
| bakery/diagnostics.py | 공용 | `bakery/settings.py:24`의 미들웨어 — 모든 요청이 지난다(고치지 않는 파일) |
