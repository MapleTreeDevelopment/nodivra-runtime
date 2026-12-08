"""Prepared engine regressions. Requires NODIVRA_TEST_ENGINE; never builds it."""
import copy
import unittest
import uuid
import test_setpoint_regulator as harness

class SunEngineTests(unittest.TestCase):
    setUp = harness.SetpointRegulatorTests.setUp
    close_engine = harness.SetpointRegulatorTests.close_engine
    call = harness.SetpointRegulatorTests.call

    def fixture(self, offset=None, timer=False):
        config = dict(condition='sun', after='sunset', before='sunrise')
        if offset is not None:
            config['before_offset'] = offset
        source = dict(id=str(uuid.uuid4()).upper(), kind='haCondition', title='Darkness',
                      catalogID='logic.darkness', entityID='', x=25, y=80,
                      options={'configuration': config})
        other = dict(id=str(uuid.uuid4()).upper(), kind='constant', title='Independent',
                     entityID='', x=0, y=240, options={'value': True})
        blocks, wires = [source, other], []
        if timer:
            delay = dict(id=str(uuid.uuid4()).upper(), kind='offDelay', title='Delay',
                         entityID='', x=300, y=80, options={'duration': 30})
            blocks.append(delay)
            wires.append(dict(id=str(uuid.uuid4()).upper(), source=source['id'], target=delay['id'], input=0, output=0))
        return dict(protocolVersion=5, timeZone='Europe/Berlin', graph=dict(formatVersion=6,
            id=str(uuid.uuid4()).upper(), title='Compatibility fixture', blocks=blocks, wires=wires))

    def test_existing_darkness_remains_on_horizon_state(self):
        package = self.fixture()
        check = self.call('validate', package=package)
        self.assertEqual(check['issues'], [])
        self.assertEqual(check['inputs'], ['sun.sun'])
        self.assertFalse(check.get('sunConditions'))
        result = self.call('load', id='sun', package=package, states={'sun.sun': 'below_horizon'}, date=1800000000)
        self.assertTrue(result['signals'][package['graph']['blocks'][0]['id']])

    def test_signed_offset_missing_data_and_independent_signal(self):
        package = self.fixture('-01:00:01'); original = copy.deepcopy(package)
        check = self.call('validate', package=package)
        self.assertEqual(check['issues'], [])
        condition = check['sunConditions'][0]; key = condition['key']
        self.assertEqual(condition['configuration']['before_offset'], -3601)
        self.assertIn(key, check['optionalInputs'])
        self.call('load', id='sun', package=package, states={key: 'off'}, date=1800000000)
        result = self.call('step', id='sun', now=1, date=1800000001, states={key: 'on'})
        self.assertTrue(result['signals'][package['graph']['blocks'][0]['id']])
        result = self.call('step', id='sun', now=2, date=1800000002, states={})
        self.assertNotIn(package['graph']['blocks'][0]['id'], result['signals'])
        self.assertTrue(result['signals'][package['graph']['blocks'][1]['id']])
        self.assertFalse(result.get('fault'))
        self.assertEqual(package, original)

    def test_checkpoint_retains_delay_graph_and_wires(self):
        package = self.fixture(-3601, timer=True)
        key = self.call('validate', package=package)['sunConditions'][0]['key']
        self.call('load', id='sun', package=package, states={key: 'off'}, date=1800000000)
        self.call('step', id='sun', now=1, date=1800000001, states={key: 'on'})
        self.call('step', id='sun', now=2, date=1800000002, states={key: 'off'})
        checkpoint = self.call('checkpoint', id='sun')
        self.assertEqual(checkpoint['package']['graph']['wires'], package['graph']['wires'])
        self.call('load', id='sun', package=package, checkpoint=checkpoint, states={key: 'off'}, date=1800000100)
        delay_id = package['graph']['blocks'][-1]['id']
        self.assertTrue(self.call('step', id='sun', now=31, date=1800000129, states={key: 'off'})['signals'][delay_id])
        self.assertFalse(self.call('step', id='sun', now=32, date=1800000130, states={key: 'off'})['signals'][delay_id])

if __name__ == '__main__':
    unittest.main()
