# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

코드는 고치지 않았다. 코드를 읽고 계산한 결과이고, 화면 값은 `harness/CONTRACT-2.md` 「재현」 표의 측정과 맞춰 보았다.

## 증상
- 골드 회원, 호두 깜빠뉴(정가 4,350원, `catalog/seeding.py:35`) 2개: 상세 3,910원 · 장바구니 단가 3,920원 / 합계 7,840원 · 주문 완료 7,820원.
- 규칙(`docs/rules-2.md` P2 · P3): 4,350 × (100 − 10) ÷ 100 = 3,915 → 10원 미만 버림 3,910원, 2개 7,820원. 장바구니만 규칙과 다르다.

## 따라간 경로
| 화면 | 라우팅 | 금액 계산 | 템플릿 |
|---|---|---|---|
| 상세 | `catalog/urls.py:10` | `catalog/shop_views.py:17-19` 설정 `MEMBER_DISCOUNT_RATES`를 읽고 버림 | `templates/catalog/product_detail.html:9` |
| 목록 | `catalog/views.py:product_list` | `catalog/templatetags/member.py:16-18` 설정을 읽고 버림 | `templates/catalog/product_list.html:22` |
| 장바구니 | `catalog/urls.py:12` | `catalog/shop_views.py:68-70` 설정을 읽지 않고 `Decimal(price*0.9).quantize(1E1, ROUND_HALF_UP)` | `templates/catalog/cart.html:13,15,20` |
| 주문 | `catalog/urls.py:15-16` | `catalog/shop_views.py:91-92` 설정을 읽지 않고 `int(price*0.9)//10*10` | `templates/catalog/order_complete.html:12,14,19` |
| 배너 | 모든 요청 | `catalog/context_processors.py:6-13`은 등급만 넘긴다 | `templates/partials/header_extra.html:11`에 「골드 회원 10% 할인」이 직접 적혀 있다 |

## 후보와 계산 대조 (정가 4,350원, 골드)
| 후보 | 계산 | 3,910 | 3,920 | 판정 |
|---|---|---|---|---|
| 상세 | 4350×90//100 = 3915 → 3915 − 5 = 3910 | 맞음 | – | 정상(버림) |
| 목록 | 상세와 같은 식 | 맞음 | – | 정상 |
| 주문 | 4350×0.9 = 3915.0 → int 3915 → //10*10 = 3910, ×2 = 7820 | 맞음 | – | 정상 |
| **장바구니** | `Decimal(3915.0).quantize(1E1, ROUND_HALF_UP)`: 끝자리 5를 올림 → 3920, ×2 = 7840 | – | 맞음 | **원인** |
| 부동소수점 오차 | 4350×0.9는 3915.0으로 떨어진다(손계산) — 오차가 아니다 | – | 설명 못 함 | 버림 |
| 장바구니가 다른 정가를 읽는다 | 둘 다 `product.price`를 읽는다 | – | 설명 못 함 | 버림 |

세 금액(3,910 · 3,920 · 7,820/7,840)이 모두 읽은 코드의 계산으로 나온다. 「추측」으로 남은 것은 없다.

## 원인
회원가 계산이 네 곳에 따로 있고, 장바구니만 「10원 단위 반올림」이다. 또 장바구니 · 주문은 `0.9`를, 배너는 「10%」를 코드에 직접 적어 설정을 따라가지 않는다(제약 위반 소지, 요청서 둘째 요구도 지금 구조로는 안 된다).

## 할인율을 15%로 바꾸려면 (지금 코드)
| 구분 | 곳 | 위치 | 따라가나 |
|---|---|---|---|
| 설정 값(운영팀이 바꿈) | 1 | `bakery/settings.py:69` | – |
| 설정을 읽는 곳 | 2 | `shop_views.py:17`(상세) · `member.py:16`(목록) | 따라간다 |
| **고쳐야 하는 하드코딩** | **3** | `shop_views.py:70` 장바구니 · `shop_views.py:92` 주문 · `header_extra.html:11` 배너 | 안 따라간다 |

- 코드를 고쳐야 하는 곳은 3곳(파이썬 2 + 템플릿 1)이다. 설정 값까지 세면 4곳.
- 주석 두 곳(`shop_views.py:69`, `:92` 끝)의 「10%」는 동작과 무관하지만 낡은 문구가 된다.
- 검증 도구 `harness/problems/p2_member_price.py`의 G2는 「설정 참조 1곳 · 하드코딩 0곳」을 본다. 지금은 설정 참조 2곳이라, 상세와 목록의 읽기도 한 곳으로 모아야 통과한다. 그 도구의 `APP_CODE`에는 아직 없는 `catalog/pricing.py`가 들어 있다(확인: 이 파일은 지금 없다).

## 고칠 방법 두 가지
| 항목 | 방법 B: `shop_views.py`에 공용 함수 | 방법 A: 새 모듈 `catalog/pricing.py` |
|---|---|---|
| 바꾸는 것 | `member_price(price, tier)` · `discount_rate(tier)`를 `shop_views.py`에 두고 상세 · 장바구니 · 주문 · 목록 필터 · 컨텍스트 프로세서가 쓴다. 배너는 `{{ member_discount_rate }}%` | 같은 함수를 새 파일에 둔다 |
| 파일 수 | 4: `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html` | 5(새 파일 1 + 수정 4) |
| 제약 | 지킨다(표시 형식 · 화면 구성 그대로) | 지킨다 |
| 위험 | 필터 · 컨텍스트 프로세서가 뷰 모듈을 가져다 써서 의존 방향이 어색하다. 순환 참조는 없다 | 구조는 깔끔하다. 새 파일을 수정 파일에 넣어야 한다 |

- 고치면 바뀌는 값은 장바구니 단가(3,920 → 3,910)와 합계(7,840 → 7,820)뿐이다.
- 절차(파일이 적은 쪽)에 따라 **방법 B를 추천**한다. 구조는 A가 낫고 하네스가 `catalog/pricing.py`를 이미 앱 코드 목록에 둔 점은 A에 유리하다 — 어느 쪽으로 갈지는 사람이 정한다(A면 수정 파일에 `catalog/pricing.py`를 더한다).

## 범위
- 수정 파일: catalog/shop_views.py · catalog/templatetags/member.py · catalog/context_processors.py · templates/partials/header_extra.html
- 건드리지 않을 파일: bakery/settings.py(할인율은 운영팀 값) · catalog/views.py · catalog/models.py · catalog/urls.py · 값만 출력하는 템플릿 4개(cart · order_complete · product_detail · product_list) · 제공 테스트 도구 · harness/ · docs/ · seed · bakery/diagnostics.py
- 함께 영향받는 화면: 상품 목록 · 상세 · 장바구니 · 주문 완료 · 모든 화면의 헤더 배너
- 지킬 기능 후보: P1 일반 등급 정가 · P2 골드 회원가 · P3 줄 금액 · 합계 · P4 배너 할인율(`notes/keep-2.md`에는 P1만 있어 P2~P4는 3단계에서 ★ 줄로 더한다). 새 기능 후보는 없다.
