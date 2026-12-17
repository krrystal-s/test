# 문제 1 상품 목록 — 원인 분석 (2단계, 코드는 고치지 않았다)

근거: `notes/problems.md` 「요청 1」 · `harness/CONTRACT-1.md` 「재현」(측정 `harness/results/1/measure-repro.json`) · `docs/rules-1.md` · 직접 열어 본 코드.

## 요청을 따라간 순서 (주소 → 뷰 → 템플릿 → 모델)

1. 주소: `/products/` → `bakery/urls.py:4`(`""` → `catalog.urls`) → `catalog/urls.py:9` `views.product_list`. 서버 창의 `뷰 catalog.views.product_list`와 같다.
2. 요청마다 도는 것: 미들웨어 `bakery.diagnostics.DiagnosticsMiddleware`(`bakery/settings.py:24`, 쿼리를 세는 도구)와 컨텍스트 프로세서 `catalog.context_processors.member`(`bakery/settings.py:43`, 세션에서 등급을 읽을 뿐). 세션은 서명 쿠키(`bakery/settings.py:31`)라 DB 쿼리가 없다.
3. 뷰 `catalog/views.py:27-40`: 쿼리셋을 만들고(`:29`), `?category=`가 있으면 종류 1건을 조회한다(`:33`), 종류 필터 막대 `category_nav()`(`:37`, 쿼리 1번)를 넣고 `catalog/product_list.html`을 그린다.
4. 템플릿 `templates/catalog/product_list.html`: `{{ products|length }}`(`:5`)가 쿼리셋을 한 번 가져와 저장해 두고, 줄 반복(`:17`)이 그 결과를 쓴다 — 상품 목록 쿼리는 1번이다. 공용 `base.html`과 `partials/`(`header_extra.html` · `nav_extra.html`)에는 DB를 읽는 코드가 없다. `won` 필터(`catalog/templatetags/bakery_format.py:9`)도 값 변환뿐이다.
5. 모델 `catalog/models.py:51-72`: 줄마다 위 표의 속성이 쿼리를 낸다.

## 코드로 계산한 쿼리 수 = 측정값

쿼리 = 상품 목록 1 + 종류 필터 막대 1 + (`?category=`일 때 종류 조회 1) + 상품 수 × 5

| 화면 | 계산 | 측정 |
|---|---|---|
| 케이크(상품 20) | 1 + 1 + 1 + 20 × 5 = 103 | 103 |
| 식빵·하드빵(상품 120) | 1 + 1 + 1 + 120 × 5 = 603 | 603 |
| 전체(상품 600) | 1 + 1 + 600 × 5 = 3,002 | 3,002 |

세 화면 모두 정확히 맞는다. 그래서 위 줄마다 5개가 원인이다(앞의 「추측」이던 고정 쿼리 내역도 이 계산으로 확인됐다).

## 원인

`catalog/views.py:29`의 목록 쿼리셋은 상품만 가져온다(`select_related` · `prefetch_related` 없음). 템플릿이 줄마다 연관 데이터를 꺼낼 때마다 쿼리가 따로 나간다.

| 줄마다 부르는 곳 | 쿼리 | 코드 |
|---|---|---|
| 종류 이름 `product.category.name` | 1 | `templates/catalog/product_list.html:20` (종류는 처음에 안 가져옴) |
| 주요 재료 `product.ingredient_names` | 1 | `product_list.html:23` → `catalog/models.py:54` `self.ingredients.order_by("name")` |
| 영업 매장 재고 `product.stock_total` | 1 | `product_list.html:24` → `catalog/models.py:62` `self.stocks.filter(...).aggregate(...)` |
| 평균 별점 `product.rating_summary` | 2 | `product_list.html:27`이 두 번 부름 → `catalog/models.py:68` `self.reviews.filter(...).aggregate(...)` |

상품 600개 × 5 + 고정 2 = 3,002개(측정과 일치). 고정 쿼리는 상품 목록과 종류 필터 막대 `category_nav()`(`views.py:11`, 쿼리 1번)다.

주의: `.order_by()` · `.filter()` · `.aggregate()`는 prefetch로 미리 가져온 값을 쓰지 않고 새 쿼리를 낸다. 그래서 `views.py`에 `prefetch_related`만 붙여서는 줄어들지 않는다. 모델의 세 속성도 함께 바꿔야 한다.

## 고칠 방법 두 가지 비교

| | A. DB에서 합계 · 평균을 미리 계산(annotate) | B. 연관 데이터를 한꺼번에 가져와(prefetch) 속성에서 계산 |
|---|---|---|
| 방법 | 쿼리셋에 재고 합계 · 리뷰 합 · 리뷰 수를 `annotate`한다 | `select_related("category")` + 재료 · 재고(+매장) · 리뷰를 `Prefetch`로 3번에 가져오고, 속성은 가져온 목록으로 계산한다 |
| 목록 쿼리 수 | 약 3~4개 | 5개(종류 필터를 쓰면 6개) |
| 위험 | 재고(`stocks`)와 리뷰(`reviews`)를 한 쿼리에서 함께 `Sum` · `Count`하면 두 표가 서로 곱해져(조인 중복) 재고 · 리뷰 수가 부풀려진다. 막으려면 서브쿼리가 필요해 복잡하다. R5의 학교식 반올림도 DB `Avg`(실수)로 하면 4.25 → 4.2가 될 수 있다 | 쿼리가 3번 늘지만 상품 수와 무관하다. 속성 안의 계산(`Decimal` + `ROUND_HALF_UP`)을 그대로 둔다 |
| 바꾸는 파일 | 2개 — `views.py`와, 이름이 바뀐 값을 읽도록 `product_list.html`(또는 `models.py`) | 2개 — `views.py` · `models.py` |
| 판단 | 위험이 크다 | **추천** |

바꾸는 파일 수는 두 방법이 같다(2개). 1개로 끝나는 방법은 없다: 뷰만 바꾸면 템플릿이 부르는 모델 속성(`ingredient_names` 등)이 그대로 줄마다 쿼리를 내고, 모델 속성은 `property`라 뷰에서 값을 덮어쓸 수 없고, 모델만 바꾸면 미리 가져오는 곳이 없다. 파일 수가 같으니 규칙이 깨질 위험으로 고른다.

B가 R3 · R4 · R5의 계산식을 그대로 두므로 규칙이 깨질 위험이 가장 작다. 완료 조건(쿼리 8개 이하, 상품 수와 무관)도 만족한다. 대신 B는 `models.py`를 바꾸므로 같은 속성을 쓰는 상품 상세의 별점이 함께 영향받는다(아래). A를 `product_list.html` 쪽으로 풀면 상세는 안 건드리지만 R3~R5 계산을 템플릿이나 뷰에 다시 써야 해서 규칙을 두 곳에 두게 된다.

B로 고칠 때 지킬 것:
- 속성은 `.all()`로 읽고 Python에서 거른다(prefetch 값을 쓰도록). 재료는 이름순으로 정렬, 재고는 `store.is_open`만, 리뷰는 `is_hidden=False`만 센다. prefetch가 없는 곳(상품 상세)에서도 같은 값이 나온다.
- 제약 1(한 화면에 모두 보인다) · 제약 2(결과를 저장해 두지 않는다, R7): 페이지 나누기와 캐시는 쓰지 않는다. prefetch는 요청마다 새로 가져오므로 R7이 지켜진다.
- 추측: 재료 이름 정렬은 DB `order_by("name")`에서 Python 정렬로 바뀐다. 재료 이름이 모두 한글이라 순서가 같다고 보지만, 영문이 섞이면 달라질 수 있다(seed의 재료는 한글).

## 수정 파일

- `catalog/models.py` — `Product.ingredient_names` · `stock_total` · `rating_summary`
- `catalog/views.py` — `product_list`의 쿼리셋(`select_related` · `Prefetch`)

## 건드리지 않을 파일

- `templates/catalog/product_list.html` — 템플릿은 그대로 둔다(별점을 두 번 부르는 것도 메모리 계산이 되므로 쿼리가 늘지 않는다).
- `catalog/shop_views.py` · `templates/catalog/product_detail.html` · `catalog/context_processors.py` — 상세 · 회원 등급은 요청 2의 범위다(읽기만 했다).
- `catalog/seeding.py` · `bakery/diagnostics.py` · `docs/` · `harness/*.py` · 테스트 도구 — 고치지 않는 폴더 · 파일이다.
- `catalog/views.py`의 `home` · `category_nav` — 목록과 별개이거나 이미 쿼리 1번이다.

## 함께 영향받는 화면

- 상품 상세 `/products/<slug>/` — `rating_summary`를 쓴다(`templates/catalog/product_detail.html:21`). 모델 속성을 바꾸므로 상세의 별점 글자가 그대로인지 확인해야 한다. 상세 화면의 코드와 쿼리 구성(`shop_views.py:14-28`)은 바꾸지 않는다.
- 홈 `/` — `category_nav()`만 쓰고 목록 속성은 쓰지 않는다. 영향 없음.
- 장바구니 · 주문(`shop_views.py:60` · `:80`) — `Product`를 `in_bulk`로 가져오지만 위 세 속성은 쓰지 않는다(검색으로 확인). 영향 없음.

## 영향을 받는 기능 (→ `harness/CONTRACT-1.md` 「영향 범위」)

- 목록 · 재료 칸 (R3), 재고 칸 (R4), 별점 칸 (R5) — 속성을 바꾸므로 직접 영향.
- 목록의 종류 칸 — 「지킬 기능」 표에 없다(새 기능).
- 상품 상세의 별점 — 「지킬 기능」 표에 없다(새 기능).
- 목록 쿼리셋 `views.py:29-34`: 판매 중 상품만(R1), 종류 순서 · 이름순(R2), 종류 필터 — 쿼리셋을 바꾸므로 영향.
- 재고 · 리뷰 변경 반영(R7) — 캐시를 쓰지 않는 한 유지된다.

`notes/keep-1.md`에는 예시 한 줄뿐이라, 위 기능 중 표에 없는 것(종류 칸 · 상세 별점)을 더해야 한다. 이 기능도 테스트로 지켜야 한다.
