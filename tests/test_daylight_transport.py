"""Weather transport tests, no compiled engine, sockets or physical devices."""
import importlib.util
import sys
from pathlib import Path
import unittest
from datetime import datetime

SERVER = Path(__file__).resolve().parents[1] / 'server'
if not SERVER.exists():
    SERVER = Path(__file__).resolve().parents[1] / 'nodivra_runtime/server'
sys.path.insert(0, str(SERVER))
spec = importlib.util.spec_from_file_location('daylight_runtime_server', SERVER / 'server.py')
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)

class DaylightTransportTests(unittest.TestCase):
    def fixture(self, **overrides):
        return dict(entity_id='weather.fixture', state='sunny', attributes={'cloud_coverage': 30},
                    last_updated='2026-12-08T10:00:00+00:00') | overrides

    def test_prefers_reported_timestamp_and_keeps_provider_time(self):
        state = self.fixture(last_reported='2026-12-08T11:00:00.123Z')
        result = server.HomeAssistant.flatten_state(state)
        self.assertEqual(float(result['weather.fixture#_nodivra_reported_at']),
                         datetime.fromisoformat('2026-12-08T11:00:00.123+00:00').timestamp())
        self.assertEqual(result['weather.fixture#cloud_coverage'], '30')
        self.assertEqual(server.HomeAssistant.flatten_state(state), result)

    def test_falls_back_to_updated_and_rejects_bad_or_naive_time(self):
        for value in (None, '', 'not-a-date', '2026-12-08T11:00:00'):
            result = server.HomeAssistant.flatten_state(self.fixture(last_reported=value))
            self.assertEqual(float(result['weather.fixture#_nodivra_reported_at']),
                             datetime.fromisoformat('2026-12-08T10:00:00+00:00').timestamp())
        result = server.HomeAssistant.flatten_state(self.fixture(last_updated='bad'))
        self.assertNotIn('weather.fixture#_nodivra_reported_at', result)

    def test_unavailable_weather_has_no_usable_attributes(self):
        for state in ('unknown', 'unavailable'):
            self.assertEqual(server.HomeAssistant.flatten_state(self.fixture(state=state)), {'weather.fixture': state})

    def test_provider_attribute_cannot_spoof_reserved_time(self):
        result = server.HomeAssistant.flatten_state(self.fixture(attributes={'_nodivra_reported_at': 9999999999}, last_updated=None))
        self.assertNotIn('weather.fixture#_nodivra_reported_at', result)

    def test_unrelated_entities_keep_original_shape(self):
        self.assertEqual(server.HomeAssistant.flatten_state(dict(entity_id='sensor.fixture', state='10', attributes={'unit_of_measurement': 'lx'}, last_updated='2026-12-08T10:00:00Z')),
                         {'sensor.fixture': '10', 'sensor.fixture#unit_of_measurement': 'lx'})

    def test_atomic_event_removes_old_weather_timestamp(self):
        ha = server.HomeAssistant('http://unused', 'fixture', lambda: None)
        ha.apply_state(dict(entity_id='weather.fixture', new_state=self.fixture()))
        self.assertIn('weather.fixture#_nodivra_reported_at', ha.states)
        ha.apply_state(dict(entity_id='weather.fixture', new_state=self.fixture(last_updated=None, attributes={})))
        self.assertNotIn('weather.fixture#_nodivra_reported_at', ha.states)
        self.assertNotIn('weather.fixture#cloud_coverage', ha.states)

class DaylightRefreshTests(unittest.IsolatedAsyncioTestCase):
    async def test_only_selected_entity_is_read_and_provider_timestamp_is_preserved(self):
        from unittest.mock import Mock, AsyncMock
        ha = server.HomeAssistant('http://unused/api', 'fixture', lambda: None)
        ha.connected = True
        response = Mock(status=200)
        response.json = AsyncMock(return_value=DaylightTransportTests().fixture())
        context = AsyncMock()
        context.__aenter__.return_value = response
        ha.session = Mock(); ha.session.get.return_value = context
        await ha.refresh_weather('weather.fixture')
        self.assertIn('weather.fixture#_nodivra_reported_at', ha.states)
        self.assertEqual(ha.session.get.call_args.args[0], 'http://unused/api/states/weather.fixture')
        self.assertFalse(ha.session.get.call_args.kwargs['allow_redirects'])
        await ha.refresh_weather('light.fixture')
        ha.session.get.assert_called_once()

    async def test_newer_websocket_event_wins_and_errors_do_not_refresh_age(self):
        from unittest.mock import Mock, AsyncMock
        ha = server.HomeAssistant('http://unused/api', 'fixture', lambda: None)
        ha.connected = True
        current = DaylightTransportTests().fixture(state='rainy')
        async def late_response():
            ha.apply_state(dict(entity_id='weather.fixture', new_state=current))
            return DaylightTransportTests().fixture()
        response = Mock(status=200); response.json = late_response
        context = AsyncMock(); context.__aenter__.return_value = response
        ha.session = Mock(); ha.session.get.return_value = context
        await ha.refresh_weather('weather.fixture')
        self.assertEqual(ha.states['weather.fixture'], 'rainy')
        before = dict(ha.states)
        response.status = 500
        await ha.refresh_weather('weather.fixture')
        self.assertEqual(ha.states, before)

if __name__ == '__main__':
    unittest.main()
