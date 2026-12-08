"""Deterministic regulator integration tests. The engine emits commands; no HA/device I/O."""
import json
import os
import select
import subprocess
import unittest
import uuid


class SetpointRegulatorTests(unittest.TestCase):
    def setUp(self):
        path = os.environ.get('NODIVRA_TEST_ENGINE')
        if not path:
            self.skipTest('Requires a previously built engine via NODIVRA_TEST_ENGINE; never builds it.')
        self.engine = subprocess.Popen([path], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, text=True, bufsize=1)
        self.addCleanup(self.close_engine)
        self.now = 0.0

    def close_engine(self):
        self.engine.terminate()
        try:
            self.engine.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.engine.kill(); self.engine.wait(timeout=3)
        for stream in (self.engine.stdin, self.engine.stdout, self.engine.stderr):
            stream.close()

    def call(self, op, **args):
        self.engine.stdin.write(json.dumps(dict(op=op, **args)) + '\n')
        self.engine.stdin.flush()
        self.assertTrue(select.select([self.engine.stdout], [], [], 5)[0], 'Engine response timeout')
        result = json.loads(self.engine.stdout.readline())
        self.assertNotIn('error', result)
        return result

    def load(self, **options):
        def block(kind, entity='', **config):
            return dict(id=str(uuid.uuid4()).upper(), kind=kind, title=kind, entityID=entity,
                        x=0, y=0, options=config)
        sensor = block('analogInput', 'sensor.test_lux')
        enable = block('digitalInput', 'input_boolean.test_enable')
        regulator = block('function', function='setpoint', step=5, **options)
        output = block('analogOutput', 'light.test', deadband=0.1)
        self.regulator = regulator['id']
        def wire(source, target, pin, port=0):
            return dict(id=str(uuid.uuid4()).upper(), source=source['id'], target=target['id'],
                        input=pin, output=port)
        self.package = dict(protocolVersion=3, timeZone='UTC', graph=dict(formatVersion=4,
            id=str(uuid.uuid4()).upper(), title='Regulator fixture', blocks=[sensor, enable, regulator, output],
            wires=[wire(sensor, regulator, 0), wire(enable, regulator, 2), wire(regulator, output, 0, 1)]))
        self.states = {'sensor.test_lux': '100', 'input_boolean.test_enable': 'on'}
        snapshot = self.call('load', id='reg', package=self.package, states=self.states, date=1700000000)
        self.assertEqual(snapshot['commands'], [])
        target = snapshot['diagnostics'][self.regulator]['inputs'][1]
        self.assertEqual(target['status'], 'configured')
        self.assertEqual(target['value'], 300)
        return snapshot

    def step(self, lux=None, enabled=None, seconds=6):
        if lux is not None:
            self.states['sensor.test_lux'] = str(lux)
        if enabled is not None:
            self.states['input_boolean.test_enable'] = enabled
        self.now += seconds
        snapshot = self.call('step', id='reg', now=self.now, date=1700000000+self.now, states=self.states)
        self.assertFalse(snapshot.get('fault'))
        for command in snapshot['commands']:
            self.assertEqual(command['configuration']['target'], {'entity_id': 'light.test'})
            self.call('ack', id='reg', commandID=command['id'], success=True)
        return snapshot

    def test_closed_loop_reaches_target_then_stops_commanding(self):
        self.load()
        self.step(seconds=0.1)
        level = 0
        for _ in range(10):
            result = self.step(lux=100 + level * 10)
            if result['commands']:
                level = result['commands'][0]['configuration']['data'].get('brightness_pct', 0)
        self.assertEqual(level, 20)
        self.assertTrue(result['signals'][self.regulator])
        self.assertEqual(result['commands'], [])

    def test_limit_missing_sensor_and_disable_do_not_emit_extra_commands(self):
        self.load(maximum=10)
        self.step(seconds=0.1)
        self.step(); self.step()
        limited = self.step()
        self.assertEqual(limited['commands'], [])
        self.assertIn('Stellgrenze', limited['diagnostics'][self.regulator]['summary'])
        self.assertEqual(self.step(lux='unavailable')['commands'], [])
        self.assertEqual(self.step(lux=100)['commands'], [])
        self.assertEqual(self.step(enabled='off')['commands'], [])

    def test_catalog_includes_versioned_regulator_and_invalid_bounds_are_rejected(self):
        catalog = self.call('catalog')
        definition = next(x for x in catalog['definitions'] if x['id'] == 'plc.setpoint')
        self.assertEqual(definition['version'], 1)
        self.assertEqual([x['type'] for x in definition['outputs']], ['digital', 'analog'])
        self.load()
        self.package['graph']['blocks'][2]['options']['initial'] = 101
        result = self.call('validate', package=self.package)
        self.assertTrue(result['issues'])
