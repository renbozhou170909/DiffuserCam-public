"""Acquire framed OV2640 experiment packets at the XIAO bridge's fixed 115200 baud."""
import argparse
import datetime as dt
import hashlib
import json
import struct
import time
import zlib
from pathlib import Path

import serial
from serial.tools import list_ports

from camera_identity import CAMERA_MODEL, matches_camera, normalize_mac, require_camera

MAGIC = b'OVCAP1\r\n'
HEADER = struct.Struct('<8sHHIIII')
ROOT = Path(__file__).resolve().parents[1]
# Exact agc_gain_tbl from the pinned classic OV2640 driver; these are register codes, not dB.
GAIN_REGISTERS = [0x00,0x10,0x18,0x30,0x34,0x38,0x3c,0x70,0x72,0x74,0x76,0x78,0x7a,0x7c,0x7e,0xf0,
                  0xf1,0xf2,0xf3,0xf4,0xf5,0xf6,0xf7,0xf8,0xf9,0xfa,0xfb,0xfc,0xfd,0xfe,0xff]


class Receiver:
    def __init__(self, uart, wire, *, expected_mac=None):
        self.expected_mac = normalize_mac(expected_mac)
        self.verified = False
        self.uart, self.wire = uart, wire
        self.buffer = bytearray()

    def fill(self, size, deadline):
        while len(self.buffer) < size:
            if time.monotonic() >= deadline:
                raise TimeoutError(f'Packet timeout: buffered {len(self.buffer)} of {size} bytes')
            chunk = self.uart.read(min(8192, max(size - len(self.buffer), self.uart.in_waiting, 1)))
            if chunk:
                self.wire.write(chunk)
                self.wire.flush()
                self.buffer.extend(chunk)

    def take(self, size, deadline):
        self.fill(size, deadline)
        result = bytes(self.buffer[:size])
        del self.buffer[:size]
        return result

    def packet(self, deadline):
        while True:
            self.fill(len(MAGIC), deadline)
            position = self.buffer.find(MAGIC)
            if position < 0:
                del self.buffer[:-(len(MAGIC) - 1)]
                continue
            del self.buffer[:position]
            self.fill(HEADER.size, deadline)
            _, version, kind, meta_len, data_len, meta_crc, data_crc = HEADER.unpack(self.buffer[:HEADER.size])
            if version != 1 or kind not in (1, 2, 3) or not 2 <= meta_len <= 65536 or data_len > 4194304:
                del self.buffer[:1]
                continue
            del self.buffer[:HEADER.size]
            metadata = self.take(meta_len, deadline)
            if zlib.crc32(metadata) & 0xffffffff != meta_crc:
                raise ValueError('Metadata CRC mismatch; complete wire log retained')
            payload = self.take(data_len, deadline)
            if zlib.crc32(payload) & 0xffffffff != data_crc:
                raise ValueError('Image payload CRC mismatch; complete wire log retained')
            meta = json.loads(metadata.decode('utf-8'))
            if kind == 2:
                if int(meta['received_bytes']) != data_len:
                    raise ValueError('Header length != firmware received_bytes')
                if meta['sender_crc32'].lower() != f'{data_crc:08x}':
                    raise ValueError('Metadata sender CRC != header CRC')
            return kind, meta, payload

    def request(self, command, expected_event, timeout):
        if self.expected_mac is None or (not self.verified and command != 'INFO'):
            raise ValueError('A configured camera and initial INFO check are required')
        self.uart.write((command + '\n').encode('ascii'))
        self.uart.flush()
        deadline = time.monotonic() + timeout
        while True:
            kind, metadata, data = self.packet(deadline)
            if (not matches_camera(metadata.get('mac'), self.expected_mac)
                    or metadata.get('mcu') != CAMERA_MODEL or metadata.get('camera') != 'OV2640'):
                self.verified = False
                raise ValueError('Unexpected camera identity. Check the camera and USB bridge.')
            if kind == 3:
                raise RuntimeError('Firmware error: ' + str(metadata.get('event')))
            if metadata.get('event') == expected_event:
                if command == 'INFO' and expected_event == 'info':
                    self.verified = True
                return metadata, data


def timestamp():
    return dt.datetime.now().astimezone().isoformat()


def save_preview(data, meta, target):
    from PIL import Image
    import numpy as np
    if meta['pixel_format'] == 'JPEG':
        return
    if len(data) != meta['height'] * meta['row_stride_bytes']:
        return
    pixels = np.frombuffer(data, np.uint8).reshape(meta['height'], meta['row_stride_bytes'])[:, :meta['width']]
    low, high = np.percentile(pixels, (1, 99))
    view = np.clip((pixels.astype(float) - low) * 255 / max(high - low, 1), 0, 255).astype(np.uint8)
    Image.fromarray(view).save(target)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port', required=True)
    p.add_argument('--mode', choices=['info', 'jpeg', 'raw'], default='info')
    p.add_argument('--frames', type=int, default=1)
    p.add_argument('--exposure-code', type=int, default=160)
    p.add_argument('--gain-index', type=int, default=0)
    p.add_argument('--sensor-clock-code', type=int)
    p.add_argument('--pclk-divider', type=int)
    p.add_argument('--label', default='unclassified')
    p.add_argument('--timeout', type=float, default=120)
    p.add_argument('--out', type=Path)
    args = p.parse_args()
    expected_mac = require_camera(p)
    if not 1 <= args.frames <= 1000 or not 0 <= args.exposure_code <= 1200 or not 0 <= args.gain_index <= 30:
        p.error('Invalid frame count/exposure code/gain index')
    ports = {port.device.upper(): port for port in list_ports.comports()}
    if args.port.upper() not in ports or 'BTHENUM' in ports[args.port.upper()].hwid.upper():
        p.error('Requested port is absent or Bluetooth')
    if not args.label.replace('_', '').replace('-', '').isalnum():
        p.error('Label must contain only letters, numbers, underscore, hyphen')
    if (args.sensor_clock_code is None) != (args.pclk_divider is None):
        p.error('Supply both --sensor-clock-code and --pclk-divider')
    if args.sensor_clock_code is not None and not (0<=args.sensor_clock_code<=63 and 1<=args.pclk_divider<=127):
        p.error('Clock codes outside supported register ranges')
    folder = args.out or ROOT / 'data/inbox' / (dt.datetime.now().strftime('%Y%m%d_%H%M%S_') + args.label)
    folder.mkdir(parents=True, exist_ok=False)
    session = {'started_at': timestamp(), 'port': args.port, 'port_hwid': ports[args.port.upper()].hwid,
               'baud': 115200, 'mode': args.mode, 'sample_label': args.label,
               'requested_frames': args.frames, 'frames': [], 'success': False,
               'bayer_verified': False, 'suitable_for_psf_calibration': 'not_assessed'}
    uart = serial.Serial(port=None, baudrate=115200, timeout=0.2, write_timeout=10)
    uart.dtr = False
    uart.rts = False
    uart.port = args.port
    try:
        uart.open()
        with (folder / 'wire.bin').open('xb') as wire:
            rx = Receiver(uart, wire, expected_mac=expected_mac)
            identity, _ = rx.request('INFO', 'info', args.timeout)
            session['identity'] = identity
            if args.mode != 'info':
                mode, _ = rx.request(args.mode.upper(), 'initialize', args.timeout)
                session['mode_initialization'] = mode
                if not mode['initialized']:
                    raise RuntimeError('Camera initialization failed')
                if args.mode == 'raw':
                    if args.sensor_clock_code is not None:
                        clocks, _ = rx.request(f'CLOCK {args.sensor_clock_code} {args.pclk_divider}', 'set_clocks', args.timeout)
                        session['clocks'] = clocks
                    controls, _ = rx.request(f'SET {args.exposure_code} {args.gain_index}', 'set_controls', args.timeout)
                    session['controls'] = controls
                    if controls['exposure_readback_code'] != args.exposure_code:
                        raise ValueError('Exposure register readback mismatch')
                    if controls['gain_readback_register'] != GAIN_REGISTERS[args.gain_index]:
                        raise ValueError('Gain register readback mismatch')
                    if controls['registers_bank_address']['0x0113'] & 5:
                        raise ValueError('Sensor AEC or AGC is still enabled')
                    if controls['sccb_read_errors_since_boot'] or controls['sccb_write_errors_since_boot']:
                        raise ValueError('SCCB errors make register readback unreliable; inspect firmware diagnostics')
                previous_id = None
                for index in range(args.frames):
                    meta, data = rx.request('CAPTURE', 'frame', args.timeout)
                    if previous_id is not None and meta['frame_id'] != previous_id + 1:
                        raise ValueError('Firmware frame sequence is not contiguous')
                    previous_id = meta['frame_id']
                    name = f'frame_{index:04d}'
                    suffix = '.raw' if meta['pixel_format'] == 'BAYER_RAW8' else '.jpg'
                    binary = folder / (name + suffix)
                    with binary.open('xb') as output:
                        output.write(data)
                    meta.update({'raw_file': binary.name, 'sample_label': args.label,
                                 'host_received_at': timestamp(), 'host_received_bytes': len(data),
                                 'receiver_crc32': f'{zlib.crc32(data) & 0xffffffff:08x}',
                                 'sha256': hashlib.sha256(data).hexdigest(), 'transport_crc_matches': True,
                                 'host_port': args.port, 'baud': 115200})
                    meta.setdefault('bayer_pattern', None)
                    if meta['pixel_format'] == 'BAYER_RAW8':
                        meta['fixed_controls_match_requested'] = (
                            meta['exposure_readback_code'] == args.exposure_code and
                            meta['gain_readback_register'] == GAIN_REGISTERS[args.gain_index] and
                            not meta['registers_bank_address']['0x0113'] & 5 and
                            not meta['sccb_read_errors_since_boot'] and not meta['sccb_write_errors_since_boot'])
                    (folder / (name + '.json')).write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding='utf-8')
                    save_preview(data, meta, folder / (name + '_display_only.png'))
                    session['frames'].append({'metadata': name + '.json', 'bytes': len(data), 'sha256': meta['sha256']})
                    print(json.dumps({'frame': index + 1, 'bytes': len(data), 'crc32': meta['receiver_crc32'],
                                      'geometry_matches': meta.get('geometry_matches_requested')}, ensure_ascii=True), flush=True)
                    if meta.get('fixed_controls_match_requested') is False:
                        raise ValueError('Frame saved, but fixed controls/readback no longer match; acquisition stopped')
            session['success'] = True
    except Exception as exc:
        session['error'] = str(exc)
        print(json.dumps({'error': str(exc), 'session': str(folder.resolve())}, ensure_ascii=True), flush=True)
    finally:
        uart.close()
        session['finished_at'] = timestamp()
        (folder / 'session.json').write_text(json.dumps(session, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({'session': str(folder.resolve()), 'frames_saved': len(session['frames']), 'success': session['success']}))
    return 0 if session['success'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
