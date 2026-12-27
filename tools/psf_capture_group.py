"""Capture one user-confirmed PSF stage through the existing framed Receiver.

Does not initialize/reconfigure the camera. Requires the selected pilot settings
to remain active; fail closed on reset or parameter changes. No automatic retries.
"""
import argparse
import hashlib
import json
import time
import zlib
from pathlib import Path

import serial
from serial.tools import list_ports

from camera_identity import matches_camera, require_camera
from capture import Receiver, timestamp
from psf_common import checked_frame, sha
from run_stability_response import issues, WINDOW_KEYS


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port', required=True)
    p.add_argument('--pilot', required=True, type=Path)
    p.add_argument('--out', required=True, type=Path)
    p.add_argument('--group', required=True, choices=['background_before','point','background_after'])
    p.add_argument('--frames', required=True, type=int)
    p.add_argument('--confirmation', required=True, help='Actual user confirmation, never inferred')
    a = p.parse_args()
    expected_mac = require_camera(p)
    if not 1 <= a.frames <= 10:
        p.error('One bounded stage permits 1..10 frames')
    _, ref, ref_info = checked_frame(a.pilot)
    if not matches_camera(ref.get('mac'), expected_mac):
        p.error('A local pilot from the configured camera is required for live capture')
    code = ref['exposure_readback_code']
    ports = {x.device.upper():x for x in list_ports.comports()}
    if a.port.upper() not in ports or 'BTHENUM' in ports[a.port.upper()].hwid:
        p.error('Required non-Bluetooth serial port absent')
    a.out.mkdir(parents=True, exist_ok=False)
    s = {'started_at':timestamp(), 'success':False, 'group':a.group,
         'hardware_confirmation':a.confirmation,'confirmation_received_before_acquisition':True,
         'requested_frames':a.frames,'attempted_frames':0,'complete_frames':0,
         'valid_frames':0,'excluded_frames':0,'failed_or_interrupted_attempts':0,
         'frames':[],'attempts':[],'port':a.port,'port_hwid':ports[a.port.upper()].hwid,
         'baud':115200,'frame_timeout_seconds':120,'minimum_payload_wire_seconds':512000*10/115200,
         'pilot_metadata':str(a.pilot.resolve()),'pilot_raw_sha256':ref_info['sha256'],
         'camera_reinitialized':False,'camera_settings_modified':False}
    def checkpoint():
        (a.out/'session.json').write_text(json.dumps(s,indent=2,ensure_ascii=False),encoding='utf-8')
    checkpoint()
    uart=serial.Serial(port=None,baudrate=115200,timeout=.2,write_timeout=10)
    uart.dtr=False; uart.rts=False; uart.port=a.port
    result=1
    try:
        uart.open()
        with (a.out/'wire.bin').open('xb') as wire:
            rx=Receiver(uart,wire,expected_mac=expected_mac)
            identity,_=rx.request('INFO','info',15)
            s['identity']=identity
            errors=issues(identity,code,expected_mac=expected_mac)
            if not identity.get('initialized') or identity.get('mode') != ref['mode']:
                errors.append('Camera reset or mode differs from selected pilot')
            regs=identity.get('registers_bank_address',{})
            if any(regs.get(k)!=ref['registers_bank_address'].get(k) for k in WINDOW_KEYS):
                errors.append('Window/control registers changed')
            if regs.get('0x0104',-1)&~3 != ref['registers_bank_address']['0x0104']&~3:
                errors.append('Orientation changed')
            if errors:
                raise ValueError('; '.join(errors))
            time.sleep(2)  # No setting writes; also allows multiple sensor periods before capture.
            previous=None
            for i in range(a.frames):
                attempt={'index':i,'started_at':timestamp(),'complete':False,'valid':False}
                s['attempts'].append(attempt); s['attempted_frames']+=1; checkpoint()
                m,data=rx.request('CAPTURE','frame',120)
                name=f'frame_{i:04d}'
                raw_path=a.out/(name+'.raw')
                raw_path.write_bytes(data)
                problems=issues(m,code,data,expected_mac=expected_mac)
                if previous is not None and m['frame_id']!=previous+1:
                    problems.append('Noncontiguous firmware frame IDs')
                previous=m['frame_id']
                m.update({'raw_file':raw_path.name,'sample_label':'psf_'+a.group,
                    'host_received_at':timestamp(),'host_received_bytes':len(data),
                    'receiver_crc32':f'{zlib.crc32(data)&0xffffffff:08x}',
                    'sha256':hashlib.sha256(data).hexdigest(),'transport_crc_matches':True,
                    'host_port':a.port,'baud':115200,'fixed_controls_match_requested':not problems,
                    'host_capture_issues':problems,'bayer_pattern':None})
                meta_path=a.out/(name+'.json')
                meta_path.write_text(json.dumps(m,indent=2),encoding='utf-8')
                attempt.update({'complete':True,'metadata':meta_path.name,'issues':problems,
                                'finished_at':timestamp()})
                s['complete_frames']+=1
                if not problems:
                    checked_frame(meta_path)
                    attempt['valid']=True; s['valid_frames']+=1
                else:
                    s['excluded_frames']+=1
                s['frames'].append({'metadata':meta_path.name,'raw_sha256':m['sha256'],
                                    'crc32':m['receiver_crc32'],'valid':attempt['valid']})
                checkpoint()
                print(json.dumps({'group':a.group,'frame':i+1,'of':a.frames,
                    'valid':attempt['valid'],'bytes':len(data),'crc32':m['receiver_crc32']}),flush=True)
                if problems:
                    raise ValueError('Saved rejected frame: '+'; '.join(problems))
            s['success']=True; result=0
    except KeyboardInterrupt:
        s['error']='User/process interrupted; no auto-resume'; s['interrupted']=True; result=130
    except Exception as e:
        s['error']=str(e)
    finally:
        uart.close()
        s['failed_or_interrupted_attempts']=sum(not x['complete'] for x in s['attempts'])
        s['excluded_frames']=sum(x['complete'] and not x['valid'] for x in s['attempts'])
        s['finished_at']=timestamp(); checkpoint()
        s['pilot_sources_unchanged']=sha(a.pilot)==ref_info['metadata_sha256'] and sha(ref_info['file'])==ref_info['sha256']
        checkpoint()
    print(json.dumps({'session':str(a.out.resolve()),'success':s['success'],
        'attempted':s['attempted_frames'],'valid':s['valid_frames'],'error':s.get('error')}),flush=True)
    return result


if __name__=='__main__':
    raise SystemExit(main())
