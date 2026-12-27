"""Materialize a pinned, project-local classic ESP32 camera driver and audited RAW8 patch."""
import datetime
import difflib
import hashlib
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'reference/esp32-camera'
NEW = ROOT / 'reference/esp-video-components/esp_cam_sensor/sensors/ov2640'
DEST = ROOT / 'runs' / datetime.datetime.now().strftime('driver_%Y%m%d_%H%M%S_%f') / 'rawcam'
CAMERA_REV = 'f37e65608f709bd94846dee01d947f02ae07c0b0'
SENSOR_REV = '3ae2756e21c5f85ed8d9809100ab02d079347a79'
CHANGES = {
    'driver/include/esp_camera.h': 'Removed the image conversion dependency.',
    'driver/esp_camera.c': 'Added OV2640 RAW8 initialization, geometry and capture timeout.',
    'driver/cam_hal.c': 'Added RAW8 capture control, geometry and receive diagnostics.',
    'driver/sccb-ng.c': 'Counted SCCB read and write failures.',
    'driver/sensor.c': 'Used the project-local sensor header.',
    'sensors/ov2640.c': 'Added RAW8 mode and guarded register bank changes.',
    'target/esp32/ll_cam.c': 'Unpacked RAW8 samples and reported VSYNC events.',
    'target/xclk.c': 'Used project-local headers.',
}


def replace(text, old, new):
    assert text.count(old) == 1, f'Patch anchor count != 1: {old[:100]}'
    return text.replace(old, new)


def write_driver(path, text, encoding='utf-8'):
    # Match the recorded generated sources on both Windows and Unix.
    path.write_bytes(text.replace('\r\n','\n').replace('\n','\r\n').encode(encoding))


def emit_change(source, dest, before, text, patches):
    """Keep the upstream preamble intact and mark each modified file."""
    if text == before:
        raise ValueError('Expected a driver change in ' + source)
    header = re.match(r'(?://[^\n]*\n)+|/\*.*?\*/\n', text, re.S)
    split = header.end() if header else 0
    notice = ('' if header else '/* SPDX-License-Identifier: Apache-2.0 */\n')
    notice += (f'/* Modified by DiffuserCam-public. {CHANGES[source]}\n'
               f' * Source: esp32-camera/{source}\n'
               f' * Revision: {CAMERA_REV}\n */\n')
    write_driver(dest, text[:split] + notice + text[split:])
    # Keep original CRLF data in hunk lines so git apply works on the vendored tree.
    patches.extend(difflib.diff_bytes(difflib.unified_diff,
                   (BASE / source).read_bytes().splitlines(True), dest.read_bytes().splitlines(True),
                   fromfile=('upstream/' + source).encode(), tofile=('local/' + source).encode()))


def main():
    DEST.mkdir(parents=True, exist_ok=False)
    # Include the two handwritten files from the working camera sketch.
    for part in ['raw8_sensor.c', 'include/raw8_port.h']:
        (DEST / part).parent.mkdir(exist_ok=True)
        shutil.copy2(ROOT / 'firmware/Raw8Probe/src/rawcam' / part, DEST / part)
    headers = DEST / 'include'
    headers.mkdir(exist_ok=True)
    for group in ('driver/include', 'driver/private_include', 'target/private_include'):
        for path in (BASE / group).glob('*.h'):
            shutil.copy2(path, headers / path.name)
    for name in ('ov2640.h', 'ov2640_regs.h', 'ov2640_settings.h'):
        shutil.copy2(BASE / 'sensors/private_include' / name, headers / name)
    patches = []
    for source in CHANGES:
        before = (BASE / source).read_text(encoding='utf-8')
        text = before
        if source == 'driver/include/esp_camera.h':
            text = replace(text, '#include "img_converters.h"',
                           '/* Conversion API intentionally excluded: byte-preserving experiment only. */')
            emit_change(source, headers / 'esp_camera.h', before, text, patches)
            continue
        elif source == 'driver/esp_camera.c':
            text = text.replace('#include "sensor.h"', '#include "sensor.h"\n#include "raw8_port.h"')
            # Only OV2640 is compiled in this experiment. No dependency on global sensor objects.
            text = re.sub(r'#if CONFIG_(?!OV2640_SUPPORT)([A-Z0-9_]+_SUPPORT)', '#if 0', text)
            text = replace(text, '    cam_start();\n\n    return ESP_OK;',
                           '    if (pix_format == PIXFORMAT_RAW8) {\n'
                           '        err = raw8_sensor_apply(&s_state->sensor);\n'
                           '        if (err != ESP_OK) goto fail;\n'
                           '    }\n    cam_start();\n\n    return ESP_OK;')
            text = replace(text, '        fb->format = s_state->sensor.pixformat;',
                           '        fb->format = s_state->sensor.pixformat;\n'
                           '        if (fb->format == PIXFORMAT_RAW8) { fb->width = RAW8_WIDTH; fb->height = RAW8_HEIGHT; }')
            text = replace(text, '    camera_fb_t *fb = cam_take(FB_GET_TIMEOUT);',
                           '    camera_fb_t *fb = cam_take(s_state->sensor.pixformat == PIXFORMAT_RAW8 ? pdMS_TO_TICKS(12000) : FB_GET_TIMEOUT);')
        elif source == 'sensors/ov2640.c':
            text = replace(text, '    switch (pixformat) {',
                           '    switch (pixformat) {\n    case PIXFORMAT_RAW8:\n'
                           '        /* Applied once, after all generic init setters, by raw8_sensor_apply. */\n        break;')
            text = replace(text, '        reg_bank = bank;\n        res = SCCB_Write(sensor->slv_addr, BANK_SEL, bank);',
                           '        res = SCCB_Write(sensor->slv_addr, BANK_SEL, bank);\n        if (!res) reg_bank = bank;')
        elif source == 'driver/sccb-ng.c':
            text = text.replace('#include "sensor.h"', '#include "sensor.h"\n#include "raw8_port.h"\nvolatile uint32_t raw8_sccb_read_errors, raw8_sccb_write_errors;')
            start = text.index('uint8_t SCCB_Read(uint8_t slv_addr, uint8_t reg)')
            end = text.index('int SCCB_Write(uint8_t slv_addr, uint8_t reg, uint8_t data)', start)
            text = text[:start] + text[start:end].replace('return 0;', 'raw8_sccb_read_errors++; return 0;') + text[end:]
            start = text.index('int SCCB_Write(uint8_t slv_addr, uint8_t reg, uint8_t data)')
            end = text.index('uint8_t SCCB_Read16', start)
            block = text[start:end].replace('return -1;', 'raw8_sccb_write_errors++; return -1;')
            block = block.replace('return ret == ESP_OK ? 0 : -1;', 'if (ret != ESP_OK) raw8_sccb_write_errors++;\n    return ret == ESP_OK ? 0 : -1;')
            text = text[:start] + block + text[end:]
        elif source == 'driver/cam_hal.c':
            text = text.replace('#include "cam_hal.h"', '#include "cam_hal.h"\n#include "raw8_port.h"\nvolatile raw8_diag_t raw8_diag;')
            text = replace(text, '#if CONFIG_LOG_DEFAULT_LEVEL_NONE', '#if 1 /* Protocol-only output; errors are counters below. */')
            text = replace(text, '    cam_obj->height = resolution[frame_size].height;',
                           '    cam_obj->height = resolution[frame_size].height;\n'
                           '    if (config->pixel_format == PIXFORMAT_RAW8) { cam_obj->width = RAW8_WIDTH; cam_obj->height = RAW8_HEIGHT; }')
            text = replace(text, '    if (xQueueSendFromISR(cam->event_queue, (void *)&cam_event, HPTaskAwoken) != pdTRUE) {',
                           '    if (xQueueSendFromISR(cam->event_queue, (void *)&cam_event, HPTaskAwoken) != pdTRUE) {\n        raw8_diag.event_overflows++;')
            text = text.replace('ESP_CAMERA_ETS_PRINTF(DRAM_STR("cam_hal: FB-OVF\\r\\n"));',
                                'raw8_diag.fb_overflows++;')
            text = replace(text, '                            if (frame_buffer_event->len != cam_obj->fb_size) {',
                           '                            raw8_diag.last_received_bytes = frame_buffer_event->len;\n'
                           '                            raw8_diag.expected_bytes = cam_obj->fb_size;\n'
                           '                            raw8_diag.last_dma_events = cnt;\n'
                           '                            if (frame_buffer_event->len != cam_obj->fb_size) {\n                                raw8_diag.short_frames++;')
            text = replace(text, '                        //send frame',
                           '                        if (!cam_obj->frames[frame_pos].en) raw8_diag.completed_frames++;\n                        //send frame')
            text += '''
void raw8_capture_start(void) {
    cam_stop();
    vTaskDelay(pdMS_TO_TICKS(20));
    xQueueReset(cam_obj->event_queue);
    xQueueReset(cam_obj->frame_buffer_queue);
    for (unsigned i = 0; i < cam_obj->frame_cnt; ++i) {
        cam_obj->frames[i].en = 1;
        cam_obj->frames[i].fb.len = 0;
    }
    cam_obj->state = CAM_STATE_IDLE;
    memset((void *)&raw8_diag, 0, sizeof(raw8_diag));
    raw8_diag.dma_bytes_per_item = cam_obj->dma_bytes_per_item;
    raw8_diag.dma_half_buffer_bytes = cam_obj->dma_half_buffer_size;
    cam_start();
}
'''
        elif source == 'target/esp32/ll_cam.c':
            text = text.replace('#include "cam_hal.h"', '#include "cam_hal.h"\n#include "raw8_port.h"')
            text = replace(text, '        ll_cam_send_event(cam, CAM_VSYNC_EVENT, &HPTaskAwoken);',
                           '        raw8_on_vsync();\n        ll_cam_send_event(cam, CAM_VSYNC_EVENT, &HPTaskAwoken);')
            text = replace(text, '    if (pix_format == PIXFORMAT_GRAYSCALE) {',
                           '    if (pix_format == PIXFORMAT_RAW8 && sensor_pid == OV2640_PID) {\n'
                           '        /* One valid RAW byte per padded 32-bit I2S word: keep every sample1. */\n'
                           '        sampling_mode = SM_0A00_0B00;\n'
                           '        dma_filter = ll_cam_dma_filter_jpeg; /* Byte unpacker only; jpeg_mode remains false. */\n'
                           '        cam->in_bytes_per_pixel = 1;\n        cam->fb_bytes_per_pixel = 1;\n'
                           '    } else if (pix_format == PIXFORMAT_GRAYSCALE) {')
        # Arduino dependency discovery does not reliably apply C extra include flags.
        # Bind includes to the project-local headers directly, also preventing SDK header shadowing.
        text = re.sub(r'#include "([^"\n]+)"',
                      lambda m: '#include "include/' + m.group(1) + '"' if (headers / m.group(1)).exists() else m.group(0), text)
        emit_change(source, DEST / Path(source).name, before, text, patches)
    raw_ref = DEST / 'raw8_reference'
    raw_ref.mkdir(exist_ok=True)
    for folder, name in [('private_include', 'ov2640_regs.h'), ('include', 'ov2640_types.h'),
                         ('private_include', 'ov2640_dvp_8bit_20Minput_1600x1200_raw8_15fps.h')]:
        shutil.copy2(NEW / folder / name, raw_ref / name)
    settings = (NEW / 'private_include/ov2640_settings.h').read_text(encoding='utf-8')
    common = re.search(r'static const ov2640_reginfo_t ov2640_settings_cif\[\] = \{.*?\n\};', settings, re.S)
    header = re.match(r'/\*.*?\*/\n', settings, re.S)
    if not common or not header or 'SPDX-FileCopyrightText:' not in header.group() or \
            'SPDX-License-Identifier: Apache-2.0' not in header.group():
        raise ValueError('Missing upstream CIF table or license header')
    write_driver(raw_ref / 'common_cif.h', header.group() +
                 '/* Modified by DiffuserCam-public for the OV2640 RAW8 driver.\n'
                 ' * Extracted ov2640_settings_cif without changing the register entries.\n'
                 ' * Source: esp-video-components/esp_cam_sensor/sensors/ov2640/private_include/ov2640_settings.h\n'
                 f' * Revision: {SENSOR_REV}\n */\n' + common.group() + '\n')
    for license_file in ('LICENSE',):
        shutil.copy2(BASE / license_file, DEST / license_file)
    (DEST.parent / 'raw8-driver.patch').write_bytes(b''.join(patches))
    manifest = {p.relative_to(DEST).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in DEST.rglob('*') if p.is_file()}
    (DEST.parent / 'local-driver-manifest.json').write_bytes(
        (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode())
    sketch = ROOT / 'firmware/Raw8Probe'
    driver = sketch / 'src/rawcam'
    tracked = {p.relative_to(driver).as_posix() for p in driver.rglob('*') if p.is_file()}
    if tracked != set(manifest):
        raise RuntimeError('Different driver file sets: ' + str(sorted(tracked ^ set(manifest))))
    for name, digest in manifest.items():
        if hashlib.sha256((driver / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError('Driver comparison failed: ' + name)
    for name in ('raw8-driver.patch', 'local-driver-manifest.json'):
        if (DEST.parent / name).read_bytes() != (ROOT / 'evidence' / name).read_bytes():
            raise RuntimeError('Driver evidence mismatch: ' + name)
    recorded = json.loads((ROOT / 'evidence/compiled-source-manifest.json').read_bytes())
    current = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
               for p in sketch.rglob('*') if p.is_file()}
    if recorded != current:
        raise RuntimeError('Raw8Probe source tree differs from the recorded build.')
    print(f'Verified {len(CHANGES)} modified files, {len(manifest)} driver files, '
          f'{len(current)} sketch files and the patch.')


if __name__ == '__main__':
    main()
