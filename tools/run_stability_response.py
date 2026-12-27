"""Acquire 20 fixed-code frames and a 20/10/40 return sweep in one camera initialization.

Run only after the user has fixed the illuminated target and a separate code-40
preflight frame has established adequate, unsaturated signal.
"""
import argparse
import hashlib
import json
import zlib
from pathlib import Path

import numpy as np
import serial
from serial.tools import list_ports
from camera_identity import CAMERA_MODEL, matches_record, require_camera
from capture import Receiver, save_preview, timestamp, ROOT

PLAN = [('repeat40', 40, 20), ('response20', 20, 3),
        ('response10', 10, 3), ('return40', 40, 3)]
WINDOW_KEYS = ['0x0112','0x0117','0x0118','0x0119','0x011a','0x0132',
               '0x0050','0x0051','0x0052','0x0053','0x0054','0x0055',
               '0x005a','0x005b','0x005c','0x00da','0x0113']


def issues(meta, code, data=None, *, expected_mac=None):
    errors = []
    regs = meta.get('registers_bank_address', {})
    if not matches_record(meta.get('mac'), expected_mac) or meta.get('mcu') != CAMERA_MODEL:
        errors.append('Unexpected capture board identity')
    if meta.get('sensor_pid') != 0x26 or meta.get('sensor_version') != 0x42 or not meta.get('psram_found'):
        errors.append('Sensor identity or PSRAM mismatch')
    if meta.get('exposure_readback_code') != code or meta.get('gain_readback_register') != 0:
        errors.append('Exposure/gain readback mismatch')
    if regs.get('0x0113') is None or regs['0x0113'] & 5:
        errors.append('Sensor automatic exposure/gain enabled or unreadable')
    if regs.get('0x0111') != 7 or regs.get('0x00d3') != 3:
        errors.append('Clock register mismatch')
    if any(meta.get(k) != 0 for k in ('sccb_read_errors_since_boot','sccb_write_errors_since_boot')):
        errors.append('Sensor register I/O errors')
    if data is not None:
        expected = {'width':800,'height':640,'bit_depth':8,'row_stride_bytes':800,
                    'valid_data_length':512000,'pixel_format':'BAYER_RAW8',
                    'href_rising_edges_last_frame':640,'pclk_edges_during_href_last_frame':512000,
                    'geometry_matches_requested':True}
        if len(data) != 512000 or any(meta.get(k) != v for k,v in expected.items()):
            errors.append('Frame layout or independent geometry mismatch')
        r = meta.get('receiver', {})
        if any(r.get(k) != 0 for k in ('event_overflows','fb_overflows','short_frames')):
            errors.append('Receiver errors or absent diagnostics')
    return errors


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port', required=True)
    p.add_argument('--preflight', type=Path, required=True, help='Successful target preflight frame JSON')
    p.add_argument('--out', type=Path, required=True, help='New acquisition directory')
    args = p.parse_args()
    expected_mac = require_camera(p)
    from analyze_raw8 import load_frame
    raw, before, info = load_frame(args.preflight)
    if issues(before, 40, raw.tobytes(), expected_mac=expected_mac):
        p.error('Preflight layout, controls or device mismatch')
    # Preserve raw DN and assess a central ROI, avoiding black borders of a target.
    roi = raw[160:480,200:600]
    if np.mean(roi == 255) > 0.001:
        p.error('Preflight central ROI has >0.1% saturated pixels; adjust illumination first')
    ports = {v.device.upper():v for v in list_ports.comports()}
    if args.port.upper() not in ports or 'BTHENUM' in ports[args.port.upper()].hwid.upper():
        p.error('Requested serial port absent or Bluetooth')
    args.out.mkdir(parents=True, exist_ok=False)
    reference = tuple(before['registers_bank_address'].get(k) for k in WINDOW_KEYS)
    orientation = before['registers_bank_address']['0x0104'] & ~3
    session = {'started_at':timestamp(), 'success':False, 'port':args.port, 'baud':115200,
               'port_hwid':ports[args.port.upper()].hwid, 'plan':PLAN,
               'preflight_metadata':str(args.preflight.resolve()), 'preflight_raw_sha256':info['sha256'],
               'camera_initializations_requested':1, 'gain_register':0, 'xclk_requested_hz':20000000,
               'exposure_units':'unverified register code; physical exposure-time linearity not claimed',
               'frames':[], 'illumination_stability':'must be assessed from measurements'}
    def checkpoint():
        (args.out/'session.json').write_text(json.dumps(session,indent=2),encoding='utf-8')
    checkpoint()
    uart = serial.Serial(port=None,baudrate=115200,timeout=.2,write_timeout=10)
    uart.dtr=False; uart.rts=False; uart.port=args.port
    try:
        uart.open()
        with (args.out/'wire.bin').open('xb') as wire:
            rx=Receiver(uart,wire,expected_mac=expected_mac)
            identity,_=rx.request('INFO','info',15)
            session['identity']=identity
            mode,_=rx.request('RAW','initialize',20)
            if mode.get('initialized') is not True:
                raise ValueError('RAW initialization failed')
            session['mode_initialization']=mode
            clock,_=rx.request('CLOCK 7 3','set_clocks',15)
            session['clock_configuration']=clock
            previous_id=None
            for group,code,count in PLAN:
                folder=args.out/group
                folder.mkdir()
                controls,_=rx.request(f'SET {code} 0','set_controls',15)
                errors=issues(controls,code,expected_mac=expected_mac)
                if errors:
                    raise ValueError('; '.join(errors))
                (folder/'controls.json').write_text(json.dumps(controls,indent=2),encoding='utf-8')
                for index in range(count):
                    meta,data=rx.request('CAPTURE','frame',120)
                    errors=issues(meta,code,data,expected_mac=expected_mac)
                    regs=meta['registers_bank_address']
                    if tuple(regs.get(k) for k in WINDOW_KEYS) != reference or regs['0x0104'] & ~3 != orientation:
                        errors.append('RAW/window/orientation differs from preflight')
                    if previous_id is not None and meta['frame_id'] != previous_id+1:
                        errors.append('Firmware frame IDs not contiguous')
                    previous_id=meta['frame_id']
                    name=f'frame_{index:04d}'
                    (folder/(name+'.raw')).write_bytes(data)
                    roi_mean=None
                    saturation=None
                    if len(data) == 512000:
                        a=np.frombuffer(data,np.uint8).reshape(640,800)
                        roi=a[160:480,200:600]
                        saturation=float(np.mean(roi==255))
                        roi_mean=float(roi.mean())
                    meta.update({'raw_file':name+'.raw','sample_label':group,'host_received_at':timestamp(),
                                 'host_received_bytes':len(data),'receiver_crc32':f'{zlib.crc32(data) & 0xffffffff:08x}',
                                 'sha256':hashlib.sha256(data).hexdigest(),'transport_crc_matches':True,
                                 'host_port':args.port,'baud':115200,'fixed_controls_match_requested':not errors,
                                 'validation_errors':errors,'central_roi_saturated_fraction':saturation})
                    # Keep original firmware CFA status; independent RGB verification is separate evidence.
                    meta.setdefault('bayer_pattern',None)
                    path=folder/(name+'.json')
                    path.write_text(json.dumps(meta,indent=2),encoding='utf-8')
                    save_preview(data,meta,folder/(name+'_display_only.png'))
                    session['frames'].append({'metadata':str(path.relative_to(args.out)),
                        'sha256':meta['sha256'],'crc32':meta['sender_crc32'],'validation_errors':errors})
                    checkpoint()
                    print(json.dumps({'group':group,'frame':index+1,'of':count,'total_saved':len(session['frames']),
                                      'crc32':meta['sender_crc32'],'roi_mean_dn':roi_mean,
                                      'roi_saturation_fraction':saturation,'errors':errors}),flush=True)
                    if errors:
                        raise ValueError('Frame saved with validation errors; acquisition stopped')
                    if saturation is not None and saturation > .01:
                        raise ValueError('Frame saved; central ROI >1% saturated, illumination adjustment required')
            session['success']=True
    except Exception as exc:
        session['error']=str(exc)
        print(json.dumps({'error':str(exc),'directory':str(args.out.resolve())}),flush=True)
    finally:
        uart.close()
        session['finished_at']=timestamp()
        checkpoint()
    print(json.dumps({'success':session['success'],'frames_saved':len(session['frames']),
                      'directory':str(args.out.resolve())}),flush=True)
    return 0 if session['success'] else 1


if __name__=='__main__':
    raise SystemExit(main())
