# 문제 3 원인 분석 — 받으면 안 되는 픽업 예약이 들어온다

코드는 고치지 않았다. 코드를 읽고 계산했고, `harness/CONTRACT-3.md` 「재현」 표의 값과 대조했다(화면에서 새로 재지는 않았다).

## 증상
1. 본점(월요일 휴무)에서 월요일 예약이 「예약 완료」로 받아지고, 일요일은 「선택한 날(월요일)은 본점 휴무일입니다.」로 거절된다.
2. 하루 한도 12개인 호두 깜빠뉴가 같은 날 시각만 바꾸면 합계 20개까지 받아진다.

## 따라간 경로
- `bakery/urls.py:5` → `reservations/urls.py:8` `new/` → `reservations/views.py:reservation_new`(18행).
- 입력 해석 30~35행 → 규칙 판단 47~70행 → 저장과 알림 78~84행 → `templates/reservations/new.html` · `done.html` · `_status.html`.
- 요일 값은 `PickupSetting.closed_weekday`(`reservations/models.py:14`, 「0=월 … 6=일」)에서 온다. seed는 본점 0(`reservations/seeding.py:13`), 규칙 RP1도 월=0이다(`docs/rules-3.md:15`).
- 한도: `DailyCapacity`(본점 호두 깜빠뉴 12, `seeding.py:23`)가 있으면 그 값, 없으면 기본 20(`bakery/settings.py:76`)(`views.py:63-64`).

## 원인 ① 휴무 요일 (`reservations/views.py:51`)
`int(pickup_date.strftime("%w")) == setting.closed_weekday` — `%w`는 일=0 · 월=1 … 토=6, 저장값은 월=0 … 일=6이다. 번호 체계가 달라 한 칸씩 어긋난다(`date.weekday()`는 월=0이라 저장값과 같다).

| 입력 | 계산 | 결과 |
|---|---|---|
| 월요일 | `%w`=1 ≠ 0 | 휴무 분기를 지나 받아진다 |
| 일요일 | `%w`=0 == 0 | 52행 `WEEKDAYS[0]`=「월」 → 「선택한 날(월요일)은 본점 휴무일입니다.」 |

메시지 쪽 `WEEKDAYS[setting.closed_weekday]`(52행)는 월=0 체계라 맞다. 조건식만 다른 체계다. 코드로 계산한 파생(화면 확인은 아님): 강남점(6=일요일 휴무)은 토요일을, 판교점(1=화요일 휴무)은 월요일을, 일산점(2=수요일 휴무)은 화요일을 거절한다.

## 원인 ② 하루 한도 (`reservations/views.py:65-68`)
`Reservation.objects.filter(store=store, product=product, pickup_at=pickup_at)`로 합산한다. `pickup_at`은 날짜와 시각이 합쳐진 값(42행)이라 같은 시각의 예약만 더한다. 규칙 RP6은 시각이 달라도 같은 날이면 더한다(`docs/rules-3.md:20,48`).

| 입력 | 계산 | 결과 |
|---|---|---|
| 11:00에 10개가 있을 때 12:00에 10개 | `already`=0, 0+10 ≤ 12 | 받아진다 → 합계 20개 |
| 11:00에 10개가 있을 때 11:00에 10개 | `already`=10, 10+10 > 12 | 거절 — 같은 시각일 때만 한도가 지켜진다 |

CONTRACT-3 「재현」 표의 「한도를 딱 채우는 수량」(2개)과 「다른 날 예약은 세지 않는다」가 같게 나오는 것은 `already`=0이라 우연히 맞는 것이다. 표시 쪽 `reservations/status.py:25-26`은 이미 서울 시각 날짜로 묶어 같은 날 20개를 「한도 초과」로 보여 준다(`status.py:39`) — 판단 쪽 오류를 반대로 확인해 준다.

## 버린 후보
| 후보 | 버린 이유 |
|---|---|
| 데이터(`closed_weekday`) · seed가 틀렸다 | `models.py:14` · `rules-3.md:15` · `.label`(「월요일 휴무」)이 모두 월=0이다. 비교식만 다르다 |
| 52행 메시지 인덱스가 틀렸다 | 월=0 체계라 맞다. 일요일에 「월요일」이 나오는 것은 51행이 일요일을 0으로 읽어서다 |
| 시간대(UTC/KST)로 요일이 밀린다 | `pickup_date`는 입력 날짜(`fromisoformat`)라 변환을 거치지 않는다. 한 방향 고정 어긋남이 시각과 무관하다 |
| `DailyCapacity` 조회 실패로 한도 20 | 63-64행은 `store` · `product`로 정확히 조회하고 `status.py:34`도 같은 값을 쓴다. 한도 20이라도 10+10이 통과해 구분은 안 되지만 코드는 12로 읽는다 |
| 확인 순서가 꼬였다 | 순서(수량 → 날짜 → 휴무 → 영업시간 → 2시간 → 한도)는 규칙과 같다 |

## 한 원인인가, 두 원인인가: 두 원인
| | 휴무 요일 | 하루 한도 |
|---|---|---|
| 코드 | `views.py:51` | `views.py:65-68` |
| 틀린 값 | `strftime("%w")` | `pickup_at=pickup_at` |
| 어긋난 것 | 요일 번호 체계 | 합산 단위(날짜 → 시각) |
| 한쪽을 고치면 | 다른 쪽 증상은 그대로 | 다른 쪽 증상은 그대로 |

같은 함수 안에 있다는 점만 공통이다. 그래서 수정 파일은 하나다.

## 고칠 방법 두 가지
| | 방법 A: `reservations/views.py`만 | 방법 B: 모델에 판단 함수를 더하고 뷰가 부른다 |
|---|---|---|
| 바꾸는 것 | 51행을 `pickup_date.weekday() == setting.closed_weekday`로. 66행 집계를 서울 시각 그날 하루 범위(`pickup_at__gte` / `__lt`, `make_aware`) 또는 날짜 기준 필터로 | `PickupSetting.is_closed_on(date)` · 날짜별 합계 함수를 `models.py`에 두고 뷰가 부른다 |
| 파일 수 | 1 | 2(`models.py` + `views.py`) |
| 위험 | 작다. 문구 · 우선순위 · 저장 · 알림 · 숫자는 그대로 | 같은 효과인데 파일이 늘고 영향이 넓다 |

고르지 않는 방법: 데이터를 `%w` 체계로 바꾸기(seed 수정 불가, `help_text` · RP1과 어긋남), 문구 변경, 한도 숫자 변경(제약). **방법 A를 추천**한다(파일이 적다 — 규칙 위험은 같다). 안내 문구의 `max(daily_limit - already, 0)`는 `already` 값만 바뀌고 식은 그대로다. 정확한 ORM 문법(`__date` 지원 등)은 수정 단계에서 검사 명령으로 확인한다.

## 범위
- 수정 파일: reservations/views.py
- 건드리지 않을 파일: reservations/models.py · reservations/status.py · reservations/seeding.py · reservations/urls.py · bakery/settings.py · templates/reservations/ 전체 · 제공 테스트 도구
- 함께 영향받는 화면: 픽업 예약 `/reservations/new/` 하나. 「예약 현황」 표는 코드가 그대로이고 고친 뒤 「한도 초과」가 새로 생기지 않는다.
- 지킬 기능 후보: OK · RP2 · RP3 · RP4 · RP5 · RP6 · PRIO — 같은 `if/elif` 사슬이라 함께 지킨다. `notes/keep-3.md`에는 예시 한 줄(픽업 시각)뿐이라 3단계에서 ★ 줄로 더한다. 「예약 현황」 표를 기능으로 지킬지는 사람이 정한다.
