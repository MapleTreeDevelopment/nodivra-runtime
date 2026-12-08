"""Read-only condition transport, no engine build or device access."""
import asyncio
import importlib.util
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

SERVER = Path(__file__).resolve().parents[1] / 'server'
if not SERVER.exists():
    SERVER = Path(__file__).resolve().parents[1] / 'nodivra_runtime/server'
sys.path.insert(0, str(SERVER))
spec = importlib.util.spec_from_file_location('sun_runtime_server', SERVER / 'server.py')
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)

CONDITION = {'key': 'nodivra_sun.sunset_p0_sunrise_m3601',
             'configuration': {'condition': 'sun', 'after': 'sunset', 'after_offset': 0,
                               'before': 'sunrise', 'before_offset': -3601}}

class SunTransportTests(unittest.IsolatedAsyncioTestCase):
    def fixture(self, result=True, success=True):
        ha = server.HomeAssistant('http://unused', 'fixture', AsyncMock())
        ha.connected = True
        async def send(message):
            self.assertEqual(message['type'], 'test_condition')
            self.assertEqual(message['condition'], CONDITION['configuration'])
            ha.waiting[message['id']].set_result({'success': success, 'result': {'result': result}})
        ha.ws = AsyncMock()
        ha.ws.send_json.side_effect = send
        return ha

    async def test_signed_offset_is_forwarded_without_changing_configuration(self):
        ha = self.fixture()
        await ha.refresh_sun(CONDITION)
        self.assertEqual(ha.states[CONDITION['key']], 'on')
        self.assertEqual(CONDITION['configuration']['before_offset'], -3601)
        self.assertEqual(ha.history[-1][1:], (CONDITION['key'], 'on'))
        self.assertFalse(ha.waiting)

    async def test_shared_conditions_are_deduplicated(self):
        ha = self.fixture()
        await asyncio.gather(*(ha.refresh_sun(CONDITION) for _ in range(10)))
        ha.ws.send_json.assert_awaited_once()

    async def test_false_is_valid_but_invalid_and_denied_are_unknown(self):
        for result, success, expected in [(False, True, 'off'), ('false', True, None), (True, False, None)]:
            ha = self.fixture(result, success)
            ha.states[CONDITION['key']] = 'on'
            await ha.refresh_sun(CONDITION)
            self.assertEqual(ha.states.get(CONDITION['key']), expected)

    async def test_failure_removes_previous_answer_and_does_not_affect_other_inputs(self):
        ha = self.fixture()
        ha.states = {CONDITION['key']: 'on', 'binary_sensor.fixture': 'on'}
        ha.ws.send_json.side_effect = ConnectionError('fixture')
        await ha.refresh_sun(CONDITION)
        self.assertEqual(ha.states, {'binary_sensor.fixture': 'on'})
        self.assertFalse(ha.waiting)

    async def test_late_answer_after_connection_change_is_discarded(self):
        ha = self.fixture()
        async def send(message):
            ha.ws = AsyncMock()
            ha.waiting[message['id']].set_result({'success': True, 'result': {'result': True}})
        ha.ws.send_json.side_effect = send
        await ha.refresh_sun(CONDITION)
        self.assertNotIn(CONDITION['key'], ha.states)

    async def test_expired_data_is_not_a_false_signal_or_reused(self):
        ha = self.fixture()
        await ha.refresh_sun(CONDITION)
        ha.sun_checked_at[CONDITION['key']] = time.monotonic() - 6
        ha.expire_sun_states()
        self.assertNotIn(CONDITION['key'], ha.states)
        self.assertEqual(ha.history[-1][1:], (CONDITION['key'], None))

    async def test_only_bounded_sun_conditions_can_be_sent(self):
        ha = self.fixture()
        for config in ({'action': 'light.turn_on'}, {'condition': 'template', 'value_template': '{{ true }}'},
                       {'condition': 'sun', 'after': 'sunset', 'after_offset': 86401},
                       {'condition': 'sun', 'after': 'sunset', 'after_offset': True},
                       {'condition': 'sun', 'after': 'bad'}):
            await ha.refresh_sun(CONDITION | {'configuration': config})
        ha.ws.send_json.assert_not_awaited()

    async def test_disconnected_data_is_cleared(self):
        ha = self.fixture(); ha.connected = False
        ha.states[CONDITION['key']] = 'on'
        await ha.refresh_sun(CONDITION)
        self.assertNotIn(CONDITION['key'], ha.states)
        ha.ws.send_json.assert_not_awaited()

if __name__ == '__main__':
    unittest.main()
