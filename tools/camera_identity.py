"""Explicit local identity for live operations. Archive labels are offline only."""
import os
import re

CAMERA_ENV = 'DIFFUSERCAM_CAMERA_MAC'
ARCHIVE_CAMERA = 'camera-01'
CAMERA_MODEL = 'ESP32-D0WDQ6-V3'
_MAC = re.compile(r'[0-9a-f]{2}([:-])[0-9a-f]{2}(?:\1[0-9a-f]{2}){4}', re.ASCII | re.I)


def normalize_mac(value):
    """Accept six uniformly separated hex octets, excluding zero and group addresses."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not _MAC.fullmatch(value):
        return None
    octets = bytes.fromhex(value.replace(':', '').replace('-', ''))
    if not any(octets) or octets[0] & 1:
        return None
    return octets.hex(':')


def require_camera(parser):
    expected = normalize_mac(os.environ.get(CAMERA_ENV))
    if expected is None:
        parser.error(f'Set {CAMERA_ENV} to the verified ESP32-CAM MAC '
                     '(six hex octets separated by colons or hyphens).')
    return expected


def matches_camera(value, expected):
    """A missing or anonymized identity can never authorize live operations."""
    address = normalize_mac(expected)
    return address is not None and normalize_mac(value) == address


def matches_record(value, expected=None):
    """Allow anonymized data in offline analyses, never for a live preflight."""
    if expected is None:
        if value == ARCHIVE_CAMERA:
            return True
        expected = os.environ.get(CAMERA_ENV)
    return matches_camera(value, expected)


def matches_rom(output, expected):
    """Require one unambiguous address and the classic camera MCU in esptool output."""
    addresses = re.findall(r'(?<![0-9a-f])(?:[0-9a-f]{2}:){5}[0-9a-f]{2}(?![0-9a-f])',
                           output, flags=re.I | re.ASCII)
    return (CAMERA_MODEL in output and bool(addresses)
            and all(matches_camera(address, expected) for address in addresses))
