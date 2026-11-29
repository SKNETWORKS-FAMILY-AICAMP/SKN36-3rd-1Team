"""Independent regression cases for issue #120; all policy payloads are sample_only."""
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier
from unittest.mock import patch

from django.core.cache import cache
from django.test import Client, SimpleTestCase, override_settings

from policies import services
from policies.converters import is_policy_id
from policies.tests.fixtures import make_item, make_page, patch_get, response, today


def frozen_clock(moment: datetime):
    """datetime.now(tz)가 moment를 tz로 바꿔 돌려주게 한다. tz 없이 부르면(서버 지역 시간) UTC 시각을 돌려준다."""
    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return moment.astimezone(tz if tz is not None else timezone.utc)
    return FrozenDatetime


def schedule(evaluated_on: str, end_date: str, days_to_end: int) -> dict:
    return {"evaluated_on": evaluated_on, "start_date": "2026-11-01", "end_date": end_date, "is_ongoing": False,
            "days_to_start": (datetime.fromisoformat('2026-11-01') - datetime.fromisoformat(evaluated_on)).days,
            "days_to_end": days_to_end}


class IndependentRegressionTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    @override_settings(SSR_CATALOG_CACHE_SECONDS=60)
    def test_concurrent_cold_requests_fetch_catalog_once(self):
        ready = Barrier(6)
        def reply(*args, **kwargs):
            time.sleep(0.05)
            return response(make_page([make_item()]))
        def request(_):
            ready.wait()
            return services.fetch_policy('POL_TEST_001').policy['policy_id']
        with patch('policies.services.requests.get', side_effect=reply) as get:
            with ThreadPoolExecutor(max_workers=6) as pool:
                self.assertEqual(list(pool.map(request, range(6))), ['POL_TEST_001'] * 6)
        self.assertEqual(get.call_count, 1)

    def test_unhashable_reception_status_is_unavailable_not_500(self):
        for status in ([], {}):
            with self.subTest(status=status), patch_get(response(make_page([make_item(reception_status=status)]))):
                with self.assertRaises(services.PolicyServiceUnavailable):
                    services.fetch_policy('POL_TEST_001')

    def test_policy_id_rejects_trailing_newline(self):
        self.assertFalse(is_policy_id('POL_010\n'))

    def test_stale_catalog_without_schedule_does_not_assert_open(self):
        old = (datetime.now(services.KST).date() - timedelta(days=1)).isoformat()
        with patch_get(response(make_page([make_item(application_schedule=None)], evaluated_on=old))):
            res = self.client.get('/policies/POL_TEST_001/')
        self.assertContains(res, '일정 재확인 필요')
        self.assertNotContains(res, 'data-testid="reception">접수 중')

    def test_csrf_enforced_post_is_rejected_before_view(self):
        with patch_get() as get:
            self.assertEqual(Client(enforce_csrf_checks=True).post('/policies/POL_TEST_001/').status_code, 403)
        get.assert_not_called()

    def test_duplicates_across_pages_are_unavailable(self):
        with patch_get(response(make_page([make_item('POL_A')], total=2, limit=1)),
                       response(make_page([make_item('POL_A')], total=2, offset=1, limit=1))):
            with self.assertRaises(services.PolicyServiceUnavailable):
                services.fetch_policy('POL_A')

    def test_over_500_policies_and_exact_match(self):
        rows = [make_item(f'POL_{i:04}') for i in range(501)]
        with patch_get(response(make_page(rows[:500], total=501)),
                       response(make_page(rows[500:], total=501, offset=500))) as get:
            self.assertEqual(services.fetch_policy('POL_0500').policy['policy_id'], 'POL_0500')
        self.assertEqual(get.call_count, 2)

    @override_settings(SSR_CATALOG_CACHE_SECONDS=60)
    def test_ttl_expiry_refetches(self):
        with patch_get(response(make_page([make_item()])), response(make_page([make_item()]))) as get:
            with patch('django.core.cache.backends.locmem.time.time', return_value=1000):
                services.fetch_policy('POL_TEST_001')
            with patch('django.core.cache.backends.locmem.time.time', return_value=1059):
                services.fetch_policy('POL_TEST_001')
            self.assertEqual(get.call_count, 1)
            with patch('django.core.cache.backends.locmem.time.time', return_value=1061):
                services.fetch_policy('POL_TEST_001')
        self.assertEqual(get.call_count, 2)

    @override_settings(SSR_CATALOG_CACHE_SECONDS=60)
    def test_kst_date_rollover_refetches(self):
        with patch_get(response(make_page([make_item()])), response(make_page([make_item()]))) as get:
            for moment in (datetime(2026, 11, 24, 23, 59, tzinfo=services.KST),
                           datetime(2026, 11, 25, 0, 0, tzinfo=services.KST)):
                with patch('policies.services.datetime', wraps=datetime) as clock:
                    clock.now.return_value = moment
                    services.fetch_policy('POL_TEST_001')
        self.assertEqual(get.call_count, 2)

    # a8f9eba: 날짜는 서버 지역 시간·UTC가 아니라 한국 시간(KST, UTC+9)으로 센다.
    # KST 자정은 UTC로 전날 15:00이라, UTC로 날짜를 세면 자정 직후 9시간 동안 어제 일정을 오늘 것으로 보여 준다.
    @override_settings(SSR_CATALOG_CACHE_SECONDS=60)
    def test_reception_changes_at_kst_midnight_not_utc(self):
        # 2026-11-24 마감 정책: 24일(KST)에는 '오늘 마감', 25일 0시(KST)가 지나면 FastAPI가 다시 계산한 '접수 마감'.
        before_midnight = make_item(application_schedule=schedule('2026-11-24', '2026-11-24', 0))
        after_midnight = make_item(reception_status='closed', application_schedule=schedule('2026-11-25', '2026-11-24', -1))
        pages = (response(make_page([before_midnight], evaluated_on='2026-11-24')),
                 response(make_page([after_midnight], evaluated_on='2026-11-25')))
        cases = (
            (datetime(2026, 11, 24, 23, 59, 59, tzinfo=services.KST), '접수 중', '오늘 마감'),
            # UTC로는 아직 24일(14:59:59 → 15:00:00)이지만 KST로는 25일이다.
            (datetime(2026, 11, 25, 0, 0, 0, tzinfo=services.KST), '접수 마감', None),
        )
        with patch_get(*pages) as get:
            for moment, label, badge in cases:
                clock = frozen_clock(moment)
                with self.subTest(moment=moment.isoformat()), patch('policies.services.datetime', clock), \
                        patch('policies.views.datetime', clock):
                    html = self.client.get('/policies/POL_TEST_001/').content.decode()
                    self.assertIn(f'data-testid="reception">{label}<', html)
                    if badge:
                        self.assertIn(badge, html)
                    self.assertNotIn('일정 재확인 필요', html)
        # 날짜가 바뀌면 캐시 대신 새 목록을 받는다(같은 KST 날짜 안에서는 1번만).
        self.assertEqual(get.call_count, 2)

    def test_catalog_from_previous_kst_day_is_not_asserted_after_midnight(self):
        # KST 0시 직후(UTC 15:00)에 어제(KST) 기준 목록이 오면 접수 상태를 단정하지 않는다.
        stale = make_item(application_schedule=schedule('2026-11-24', '2026-11-30', 6))
        clock = frozen_clock(datetime(2026, 11, 24, 15, 0, 0, tzinfo=timezone.utc))
        with patch_get(response(make_page([stale], evaluated_on='2026-11-24'))), \
                patch('policies.services.datetime', clock), patch('policies.views.datetime', clock):
            html = self.client.get('/policies/POL_TEST_001/').content.decode()
        self.assertIn('일정 재확인 필요', html)
        self.assertNotIn('마감 D-6', html)
        self.assertNotIn('data-testid="reception">접수 중', html)

    def test_upstream_redirects_are_not_followed(self):
        with patch_get(response(make_page([make_item()]))) as get:
            services.fetch_policy('POL_TEST_001')
        self.assertIs(get.call_args.kwargs.get('allow_redirects'), False)

    @override_settings(SSR_CATALOG_CACHE_SECONDS=60)
    def test_concurrent_failure_is_shared_and_next_request_retries(self):
        ready = Barrier(6)
        def failed(*args, **kwargs):
            time.sleep(0.08)
            raise services.requests.Timeout()
        def request(_):
            ready.wait()
            try:
                services.fetch_policy('POL_TEST_001')
            except services.PolicyServiceUnavailable:
                return 'unavailable'
        with patch('policies.services.requests.get', side_effect=failed) as get:
            with ThreadPoolExecutor(max_workers=6) as pool:
                self.assertEqual(list(pool.map(request, range(6))), ['unavailable'] * 6)
        self.assertEqual(get.call_count, 1)
        with patch_get(response(make_page([make_item()]))) as get:
            services.fetch_policy('POL_TEST_001')
        self.assertEqual(get.call_count, 1)

    def test_invalid_ids_and_manifest_in_other_rows_are_data_errors(self):
        for page in (make_page([make_item('not_a_policy')]),
                     make_page([make_item()], manifest_sha256='a' * 64 + '\n')):
            with self.subTest(page=page), patch_get(response(page)):
                with self.assertRaises(services.PolicyServiceUnavailable):
                    services.fetch_policy('POL_TEST_001')

    @override_settings(SSR_CATALOG_CACHE_SECONDS=60)
    def test_expired_failure_never_returns_stale_and_recovery_updates_manifest(self):
        from policies.tests.fixtures import TIMEOUT
        with patch_get(response(make_page([make_item()])), TIMEOUT,
                       response(make_page([make_item()], manifest_sha256='b' * 64))):
            with patch('django.core.cache.backends.locmem.time.time', return_value=1000):
                services.fetch_policy('POL_TEST_001')
            with patch('django.core.cache.backends.locmem.time.time', return_value=1061):
                with self.assertRaises(services.PolicyServiceUnavailable):
                    services.fetch_policy('POL_TEST_001')
                self.assertEqual(services.fetch_policy('POL_TEST_001').manifest_sha256, 'b' * 64)
