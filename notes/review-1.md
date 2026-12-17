# 문제 1 코드 리뷰 (review-diff, 베이스라인 baseline-1)

**결론: 필수 수정 없음.**

## 확인한 결과

| 확인 항목 | 결과 | 근거 |
|---|---|---|
| 범위 | 통과 | `[범위] 통과 — baseline-1 뒤 수정 파일 2개 중 2개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`. 승인 수정 파일은 `catalog/models.py` · `catalog/views.py`이고, `git status`에서 앱 코드 변경은 이 둘뿐이다. 나머지 `.claude/skills/*`는 untracked이고 `.claude/`는 참여자 몫이다. |
| 범위 (약속한 파일 안) | 통과 | models.py는 세 속성(`ingredient_names`, `stock_total`, `rating_summary`)만 바뀌었다. views.py는 `product_list`의 쿼리셋과 import만 바뀌었다. 테스트 데이터 값에 맞춘 분기나 상수는 없다. |
| 범위 (제약 사항) | 통과 | views.py:29-39에 페이지 나누기와 캐시가 없어 제약 1·2를 지킨다. 필터와 정렬 코드도 그대로다. |
| 기능 | 통과 | `[회귀 테스트] 10개 중 10개 통과`, `★ … 9개 중 9개 통과`, `[영향 범위] … 그중 테스트가 없는 기능 0개`. R1~R7과 C1~C3가 모두 통과했다. |
| 기능 (화면) | 통과 | `[화면] 표 해시 4곳 중 4곳 같음` (케이크 · 식빵 · 전체 · 상세 별점). |
| 기능 (diff 판독) | 이상 없음 | 반올림은 `Decimal` + `ROUND_HALF_UP`로 그대로다. `stock_total`은 `s.store.is_open`으로 영업 매장만 더하고 `Stock.objects.select_related("store")`로 미리 가져온다. `rating_summary`는 `is_hidden`을 파이썬에서 거른다. 세 속성을 쓰는 곳은 목록 템플릿과 상세 템플릿뿐이고, 상세는 prefetch 없이 `.all()`로 같은 값을 낸다. R7은 요청마다 새로 가져와서 지켜진다. |
| 요청 (완료 조건 1: 쿼리·시간이 상품 수와 무관) | 완료 | `[재현 테스트] 1개 중 1개 통과` (G1). 쿼리 수는 5~6개로 고정이다 (케이크 103→6, 식빵·하드빵 603→6, 전체 3,002→5). 전체 시간 중앙값은 4,895.5ms→314.8ms다. |
| 요청 (완료 조건 2: 값·형식 R1~R7 그대로) | 완료 | 표 해시 4곳이 같고 행 수도 20·120·600으로 같다. |

## 지적

### 필수 수정
없음

### 참고

| 구분 | 파일:줄 | 문제 | 고칠 방법 |
|---|---|---|---|
| 참고 | `catalog/models.py:53` | 재료 정렬이 DB `order_by("name")`에서 파이썬 `sorted`로 바뀌었다. 지금 SQLite와 한글 데이터에서는 같은 순서이고 R3 테스트도 통과했다. DB 정렬 규칙이 다른 환경에서는 달라질 수 있다 (추측). | 조치 불필요. 다른 DB로 옮길 때만 확인한다. |
| 참고 | `catalog/models.py:61-70` | 세 속성이 `.all()`로 읽게 되어, prefetch 없이 부르는 곳(상세 등)은 상품 1개에 한해 쿼리 1~2개씩 든다. 이전과 쿼리 수는 같고, 상세는 상품 1개뿐이라 영향이 없다. | 조치 불필요. |
| 참고 | after 측정 | 측정이 `baseline-1-dirty` 상태에서 이루어졌다. 비교는 유효하다는 알림이 나왔다. | 참여자가 커밋한 뒤 after만 다시 재면 기록이 깔끔하다 (before는 다시 재지 않는다). |

## 돌린 명령과 읽은 diff
- 명령: `.venv/Scripts/python.exe harness/check.py 1 --label after` (`harness/results/1/measure-after.json`을 쓴다).
- diff 범위: `git diff baseline-1` (`catalog/models.py` · `catalog/views.py`), `git status`.
- 문서: `CLAUDE.md`, `docs/request-1.md`, `docs/rules-1.md`, `harness/CONTRACT-1.md`.
