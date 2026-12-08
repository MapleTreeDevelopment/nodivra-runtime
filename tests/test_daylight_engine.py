"""Prepared real-engine tests. Requires NODIVRA_TEST_ENGINE; never builds or controls HA."""
from datetime import datetime
import unittest
import uuid
import test_setpoint_regulator as harness


class DaylightEngineTests(unittest.TestCase):
    setUp = harness.SetpointRegulatorTests.setUp
    close_engine = harness.SetpointRegulatorTests.close_engine
    call = harness.SetpointRegulatorTests.call

    def load(self, **options):
        definition = next(x for x in self.call('catalog')['definitions'] if x['id'] == 'plc.daylightEstimate' and x['version'] == 1)
        self.block_id = str(uuid.uuid4()).upper()
        output_id = str(uuid.uuid4()).upper()
        self.block = dict(id=self.block_id, kind='function', title='Daylight', entityID='', x=0, y=0,
                          catalogID='plc.daylightEstimate', runtimeDefinition=definition,
                          options=dict(function='daylightEstimate', locationName='Fixture', latitude=0,
                                       longitude=0, weatherEntity='weather.fixture') | options)
        output = dict(id=output_id, kind='analogOutput', title='Light', entityID='light.fixture', x=300, y=0, options={})
        self.package = dict(protocolVersion=6, timeZone='UTC', graph=dict(formatVersion=4,
            id=str(uuid.uuid4()).upper(), title='Daylight fixture', blocks=[self.block, output],
            wires=[dict(id=str(uuid.uuid4()).upper(), source=self.block_id, target=output_id, input=0, output=1)]))
        self.date = datetime.fromisoformat('2026-03-20T12:00:00+00:00').timestamp()
        self.states = {'weather.fixture': 'sunny', 'weather.fixture#cloud_coverage': '0',
                       'weather.fixture#_nodivra_reported_at': str(self.date)}
        self.now = 0
        result = self.call('load', id='daylight', package=self.package, states=self.states, date=self.date)
        self.assertEqual(result['commands'], [])
        return result

    def step(self, seconds):
        self.now += seconds
        result = self.call('step', id='daylight', now=self.now, date=self.date+self.now, states=self.states)
        self.assertFalse(result.get('fault'))
        for command in result['commands']:
            self.call('ack', id='daylight', commandID=command['id'], success=True)
        return result

    def test_first_zero_is_sent_after_wait_and_unchanged_values_are_not_repeated(self):
        self.load()
        self.assertEqual(self.step(59)['commands'], [])
        self.assertEqual(self.step(1)['commands'][0]['configuration']['action'], 'light.turn_off')
        self.assertEqual(self.step(60)['commands'], [])

    def test_clouds_change_mapping_and_missing_weather_waits_before_recovery(self):
        self.load()
        self.step(60)
        self.states['weather.fixture#cloud_coverage'] = '100'
        self.assertAlmostEqual(self.step(60)['commands'][0]['configuration']['data']['brightness_pct'], 58.75)
        self.states['weather.fixture'] = 'unavailable'
        result = self.step(1)
        self.assertEqual(result['commands'], [])
        self.assertNotIn(self.block_id, result['analogSignals'])
        self.states['weather.fixture'] = 'cloudy'
        self.assertEqual(self.step(1)['commands'], [])
        self.assertEqual(self.step(59)['commands'], [])
        self.assertEqual(len(self.step(1)['commands']), 1)

    def test_stale_weather_fallback_and_invalid_mapping(self):
        self.load(maxWeatherAge=15)
        self.assertEqual(self.step(901)['commands'], [])
        self.load(weatherFallback='Nur Sonnenstand', maxWeatherAge=15)
        result = self.step(901)
        self.assertFalse(result['signals'][self.block_id])
        self.assertIsNotNone(result['diagnostics'][self.block_id]['daylight']['targetBrightness'])
        check = self.call('validate', package=self.package)
        self.assertEqual(set(check['inputs']), set(check['optionalInputs']))
        self.block['options']['mediumIndex'] = 5
        self.assertTrue(self.call('validate', package=self.package)['issues'])
