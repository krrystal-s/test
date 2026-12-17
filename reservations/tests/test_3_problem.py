"""문제 3 픽업 예약 — 재현 테스트(알려진 버그: 고치기 전에는 실패가 정상, 고친 뒤 통과).

테스트 이름의 첫 토막(test_c1_…)이 harness/CONTRACT-3.md 「재현 테스트」 표의 번호다.
지금 화면의 결과(월요일 예약 완료 · 한도를 넘긴 예약 완료)를 정답으로 옮기지 않는다. 정답은 docs/rules-3.md다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
CLOSED_MSG = "선택한 날(월요일)은 본점 휴무일입니다."


class ProblemTests(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.walnut = make_product("호두 깜빠뉴", make_category("식빵", "bread", 1), slug="walnut-campagne")
        DailyCapacity.objects.create(store=self.store, product=self.walnut, daily_limit=12)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_refused_other_days_accepted(self):
        rows = [("2026-12-07", "월요일 휴무", CLOSED_MSG, 0), ("2026-12-06", "일요일은 휴무가 아니다", None, 1)]
        for day, label, want, saved in rows:
            with self.subTest(day=day, label=label):
                Reservation.objects.all().delete()  # Given: 예약이 없는 본점(월요일 휴무)
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, "walnut-campagne", 2, day, "11:00")  # When: 11:00에 2개 예약
                if want is None:
                    self.assertTrue(result["ok"], result["message"])  # Then: 예약 완료
                else:
                    self.assertEqual(result["message"], want)  # Then: 휴무 안내
                self.assertEqual(saved_counts()["reservations"], saved)  # Then: 저장된 예약 수

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_sum_across_times(self):
        over = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."
        for quantity, want in [(3, over), (2, None)]:
            with self.subTest(quantity=quantity):
                Reservation.objects.all().delete()  # Given: 12-02 11:00에 10개가 이미 있다(한도 12)
                Reservation.objects.create(store=self.store, product=self.walnut, quantity=10, pickup_at=at("2026-12-02 11:00"), created_at=at(NOW))
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, "walnut-campagne", quantity, "2026-12-02", "12:00")  # When: 12:00에 예약
                if want is None:
                    self.assertTrue(result["ok"], result["message"])  # Then: 10 + 2 = 12, 예약 완료
                else:
                    self.assertEqual(result["message"], want)  # Then: 남은 수량 2개 안내
                    self.assertEqual(saved_counts()["reservations"], 1)  # Then: 거절이면 먼저 있던 1건뿐
