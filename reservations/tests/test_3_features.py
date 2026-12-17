"""문제 3 픽업 예약 — 회귀 테스트(지킬 기능: 고치기 전후 모두 통과해야 한다).

맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 정한 결과다. 지금 화면 값을 베끼지 않는다.
테스트 이름의 첫 토막(test_rp3_…)이 harness/CONTRACT-3.md 「지킬 기능」 표의 번호다.
각 테스트 바로 위 주석은 기능 이름 · 기능 ID · 테스트 ID다(CLAUDE.md 「테스트 표준」).
지금 시각은 늘 2026-12-01(화) 14:00으로 고정한다. 날짜는 화~토로 잡는다(월 · 일은 재현 테스트 C1이 맡는다).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
RP2_MSG = "픽업 시각은 08:00~19:30 사이여야 합니다."
RP3_MSG = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
RP4_MSG = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
RP5_MSG = "한 번에 1~10개까지 예약할 수 있습니다."


def left_msg(n):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {n}개)."


def already_booked(store, product, quantity, when):
    """그 시각에 이미 있는 예약(도구에 없는 일: 먼저 있던 예약을 직접 만든다)."""
    Reservation.objects.create(store=store, product=product, quantity=quantity, pickup_at=at(when), created_at=at(NOW))


class FeatureTests(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        bread = make_category("식빵", "bread", 1)
        self.walnut = make_product("호두 깜빠뉴", bread, slug="walnut-campagne")
        self.plain = make_product("기본 식빵", bread, slug="plain-loaf")  # 한도 설정 없음 → 기본 20
        DailyCapacity.objects.create(store=self.store, product=self.walnut, daily_limit=12)

    def book(self, quantity, day, time, slug="walnut-campagne"):
        with frozen_now(NOW):
            return reserve(self.client, self.store, slug, quantity, day, time)

    def clear(self):
        Reservation.objects.all().delete()

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_is_saved_with_notification(self):
        rows = [
            ("12-02", "11:00", 2, "예약 완료: 확인 번호 P00001", {"reservations": 1, "notifications": 1}),
            ("12-02", "19:45", 2, RP2_MSG, {"reservations": 0, "notifications": 0}),
        ]
        for day, time, quantity, want, saved in rows:
            with self.subTest(day=day, time=time, quantity=quantity):
                self.clear()  # Given: 예약이 없는 본점
                result = self.book(quantity, f"2026-{day}", time)  # When: 예약하기
                self.assertEqual(result["message"], want)  # Then: 화면 안내
                self.assertEqual(saved_counts(), saved)  # Then: 저장된 예약 · 알림 수

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_hours_until_30_min_before_close(self):
        rows = [("19:30", True), ("19:31", False), ("08:00", True), ("07:59", False)]
        for time, accepted in rows:
            with self.subTest(time=time):
                self.clear()  # Given: 예약이 없는 본점
                result = self.book(2, "2026-12-02", time)  # When: 12-02에 2개 예약
                if accepted:
                    self.assertTrue(result["ok"], result["message"])  # Then: 예약 완료
                else:
                    self.assertEqual(result["message"], RP2_MSG)  # Then: 영업시간 안내

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_from_two_hours_after_now(self):
        rows = [("16:00", True), ("15:59", False)]
        for time, accepted in rows:
            with self.subTest(time=time):
                self.clear()  # Given: 예약이 없는 본점, 지금 14:00
                result = self.book(2, "2026-12-01", time)  # When: 오늘 2개 예약
                if accepted:
                    self.assertTrue(result["ok"], result["message"])  # Then: 예약 완료
                else:
                    self.assertEqual(result["message"], RP3_MSG)  # Then: 2시간 안내

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_date_within_seven_days(self):
        rows = [
            ("2026-12-08", "11:00", True),  # 7일째
            ("2026-12-09", "11:00", False),  # 8일째
            ("2026-12-01", "16:00", True),  # 오늘(아래쪽 경계)
            ("2026-11-30", "11:00", False),  # 어제(월요일이어도 날짜 안내가 먼저)
        ]
        for day, time, accepted in rows:
            with self.subTest(day=day, time=time):
                self.clear()  # Given: 예약이 없는 본점
                result = self.book(2, day, time)  # When: 2개 예약
                if accepted:
                    self.assertTrue(result["ok"], result["message"])  # Then: 예약 완료
                else:
                    self.assertEqual(result["message"], RP4_MSG)  # Then: 7일 안내

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        rows = [(1, True), (10, True), (11, False), (0, False)]
        for quantity, accepted in rows:
            with self.subTest(quantity=quantity):
                self.clear()  # Given: 예약이 없는 본점
                result = self.book(quantity, "2026-12-02", "11:00")  # When: 12-02 11:00 예약
                if accepted:
                    self.assertTrue(result["ok"], result["message"])  # Then: 예약 완료
                else:
                    self.assertEqual(result["message"], RP5_MSG)  # Then: 수량 안내

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_over_daily_limit_is_refused_with_remaining(self):
        rows = [
            # (이미 있는 예약 날짜, 시각, 개수), 상품, 이번 날짜, 수량, 기대 문구(None이면 예약 완료)
            ("호두 한도 12, 11:00에 10개 + 3개", "walnut-campagne", ("2026-12-02", 10), "2026-12-02", 3, left_msg(2)),
            ("호두 한도 12, 11:00에 10개 + 2개", "walnut-campagne", ("2026-12-02", 10), "2026-12-02", 2, None),
            ("기본 한도 20, 11:00에 20개 + 1개", "plain-loaf", ("2026-12-02", 20), "2026-12-02", 1, left_msg(0)),
            ("다른 날(12-03)의 10개는 세지 않는다", "walnut-campagne", ("2026-12-03", 10), "2026-12-02", 10, None),
        ]
        for label, slug, (booked_day, booked_qty), day, quantity, want in rows:
            with self.subTest(label):
                self.clear()  # Given: 먼저 있던 예약(같은 매장 · 상품, 11:00)
                already_booked(self.store, self.walnut if slug == "walnut-campagne" else self.plain, booked_qty, f"{booked_day} 11:00")
                before = saved_counts()
                result = self.book(quantity, day, "11:00", slug)  # When: 같은 시각 11:00에 예약
                if want is None:
                    self.assertTrue(result["ok"], result["message"])  # Then: 예약 완료
                else:
                    self.assertEqual(result["message"], want)  # Then: 남은 수량 안내
                    self.assertEqual(saved_counts(), before)  # Then: 거절하면 저장이 늘지 않는다

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_only_highest_priority_message_is_shown(self):
        rows = [
            ("수량 + 날짜 + 영업시간", "2026-12-09", "19:45", 11, None, RP5_MSG),
            ("날짜 + 영업시간", "2026-12-09", "19:45", 2, None, RP4_MSG),
            ("영업시간 + 2시간", "2026-12-01", "07:00", 2, None, RP2_MSG),
            ("2시간 + 한도", "2026-12-01", "15:30", 3, ("2026-12-01 18:00", 10), RP3_MSG),
        ]
        for label, day, time, quantity, booked, want in rows:
            with self.subTest(label):
                self.clear()  # Given: (한도 줄만) 같은 날 18:00에 10개가 이미 있다
                if booked:
                    already_booked(self.store, self.walnut, booked[1], booked[0])
                result = self.book(quantity, day, time)  # When: 예약하기
                self.assertEqual(result["message"], want)  # Then: 가장 높은 안내 하나만
