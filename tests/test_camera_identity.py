"""Offline hardware guards. Uses only synthesized addresses and mock devices."""
import contextlib
import io
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))

import camera_identity as identity
import capture
import inspect_environment
import program_camera
import psf_capture_group
import run_stability_response as stability

TEST_MAC = bytes([2, 1, 2, 3, 4, 5]).hex(':')
OTHER_MAC = bytes([2, 5, 4, 3, 2, 1]).hex(':')


class CameraIdentityTests(unittest.TestCase):
    def test_address_validation(self):
        self.assertEqual(identity.normalize_mac(TEST_MAC.replace(':', '-').upper()), TEST_MAC)
        for value in (None, '', 'x', identity.ARCHIVE_CAMERA, bytes(6).hex(':'),
                      bytes([255] * 6).hex(':'), TEST_MAC.replace(':', '-', 1)):
            with self.subTest(value_type=type(value).__name__):
                self.assertFalse(identity.matches_camera(value, value))
                self.assertIsNone(identity.normalize_mac(value))

    def test_offline_alias_does_not_authorize_live_capture(self):
        record = dict(mac=identity.ARCHIVE_CAMERA, mcu=identity.CAMERA_MODEL,
                      sensor_pid=0x26, sensor_version=0x42, psram_found=True,
                      exposure_readback_code=60, gain_readback_register=0,
                      registers_bank_address={'0x0113': 0, '0x0111': 7, '0x00d3': 3},
                      sccb_read_errors_since_boot=0, sccb_write_errors_since_boot=0)
        with patch.dict(os.environ, {identity.CAMERA_ENV: ''}):
            self.assertEqual(stability.issues(record, 60), [])
            self.assertTrue(stability.issues(record, 60, expected_mac=TEST_MAC))
            record['mac'] = TEST_MAC
            self.assertEqual(stability.issues(record, 60, expected_mac=TEST_MAC), [])
            self.assertTrue(stability.issues(record, 60, expected_mac=OTHER_MAC))

    def test_missing_configuration_stops_before_io(self):
        cases = [
            (capture, ['--port', 'MOCK']),
            (stability, ['--port', 'MOCK', '--preflight', 'unused', '--out', 'unused']),
            (psf_capture_group, ['--port', 'MOCK', '--pilot', 'unused', '--group', 'point',
                                 '--out', 'unused', '--frames', '1', '--confirmation', 'mock']),
            (program_camera, ['--port', 'MOCK', '--action', 'flash']),
            (inspect_environment, ['--listen', 'MOCK']),
            (inspect_environment, ['--query-classic-esp32', 'MOCK']),
        ]
        with patch.object(capture.serial, 'Serial') as serial_port, \
                patch.object(capture.list_ports, 'comports') as enumerate_ports, \
                patch.object(program_camera, 'invoke') as invoke, \
                patch.object(inspect_environment, 'inventory') as inventory, \
                patch.object(inspect_environment, 'run') as execute:
            for module, args in cases:
                with self.subTest(module=module.__name__, args=args), patch.object(sys, 'argv', ['mock', *args]), \
                        patch.dict(os.environ, {identity.CAMERA_ENV: ''}), contextlib.redirect_stderr(io.StringIO()) as err:
                    with self.assertRaises(SystemExit) as raised:
                        module.main()
                    self.assertEqual(raised.exception.code, 2)
                    self.assertIn(identity.CAMERA_ENV, err.getvalue())
            for device in serial_port, enumerate_ports, invoke, inventory, execute:
                device.assert_not_called()

    def test_live_packets_require_matching_board_and_initial_info(self):
        port = MagicMock()
        rx = capture.Receiver(port, io.BytesIO(), expected_mac=TEST_MAC)
        with self.assertRaises(ValueError):
            rx.request('CAPTURE', 'frame', 1)
        port.write.assert_not_called()
        info = dict(event='info', camera='OV2640', mcu=identity.CAMERA_MODEL, mac=TEST_MAC)
        with patch.object(rx, 'packet', return_value=(1, info, b'')):
            self.assertEqual(rx.request('INFO', 'info', 1)[0], info)
        other = dict(info, event='frame', mac=identity.ARCHIVE_CAMERA)
        with patch.object(rx, 'packet', return_value=(2, other, b'')):
            with self.assertRaises(ValueError):
                rx.request('CAPTURE', 'frame', 1)
        self.assertFalse(rx.verified)

    def test_rom_mismatch_cannot_reach_flash(self):
        rom = identity.CAMERA_MODEL + '\nMAC: ' + TEST_MAC
        self.assertTrue(identity.matches_rom(rom, TEST_MAC))
        self.assertFalse(identity.matches_rom(rom + '\n' + OTHER_MAC, TEST_MAC))
        self.assertFalse(identity.matches_rom(TEST_MAC, TEST_MAC))
        with patch.object(program_camera, 'ROOT', MagicMock()), \
                patch.object(program_camera, 'invoke', return_value=rom) as invoke, \
                patch.object(sys, 'argv', ['mock', '--port', 'MOCK', '--action', 'flash']), \
                patch.dict(os.environ, {identity.CAMERA_ENV: OTHER_MAC}), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(program_camera.main(), 1)
            invoke.assert_called_once()
            self.assertEqual(invoke.call_args.args[0][-1], 'read-mac')


if __name__ == '__main__':
    unittest.main()
