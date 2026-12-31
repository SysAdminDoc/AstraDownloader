"""Decide whether a staged self-update may run, before anything executes it.

The updater takes the EXE and its SHA-256 from the same GitHub release, so the
hash proves only that the download matches what the release says. Signed
releases carry an Authenticode signature that needs a separate approval in
SignPath, so this module checks that signature, the signer, and the product
name and version the signed version resource records.

SignPath Foundation's certificate is shared by every project it signs, which
is why the signer name alone isn't enough and the version resource is read
too. While the running copy is itself unsigned, an unsigned update is still
accepted so the first signed release can arrive; once a signed copy runs, it
only accepts signed updates.
"""

import ctypes
import os
import re
import struct
import sys
import uuid
from pathlib import Path

# The certificate's common name. SignPath's December 2026 certificate spells it
# "SIGNPATH FOUNDATION", so the match ignores case and spacing.
SIGNPATH_SIGNER = 'SignPath Foundation'
PRODUCT_NAME = 'Astra Downloader'
ORIGINAL_FILENAME = 'AstraDownloader.exe'

TRUST_E_NOSIGNATURE = 0x800B0100
CERT_E_UNTRUSTEDROOT = 0x800B0109
CERT_E_CHAINING = 0x800B010A
# A chain Windows couldn't finish from its cache. The second attempt lets
# Windows fetch the root list it manages; revocation lookups stay off.
_CHAIN_RETRY_STATUSES = frozenset({CERT_E_UNTRUSTEDROOT, CERT_E_CHAINING})

_WINTRUST_ACTION_GENERIC_VERIFY_V2 = uuid.UUID('00AAC56B-CD44-11D0-8CC2-00C04FC295EE')
_WTD_UI_NONE = 2
_WTD_REVOKE_NONE = 0
_WTD_CHOICE_FILE = 1
_WTD_STATEACTION_VERIFY = 1
_WTD_STATEACTION_CLOSE = 2
_WTD_REVOCATION_CHECK_NONE = 0x00000010
_WTD_CACHE_ONLY_URL_RETRIEVAL = 0x00001000
_CERT_NAME_ATTR_TYPE = 3
_SZOID_COMMON_NAME = b'2.5.4.3'
_FILE_VER_GET_NEUTRAL = 0x002

_SEMVER = re.compile(r'\d+\.\d+\.\d+')
_VERSION_FIELDS = ('ProductName', 'ProductVersion', 'OriginalFilename')


class UpdateTrustError(RuntimeError):
    """A staged update failed one check; ``code`` names which."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class AuthenticodeResult:
    """``state`` is ``valid``, ``unsigned``, ``invalid`` or ``unavailable``."""

    __slots__ = ('state', 'status', 'signer')

    def __init__(self, state, status=0, signer=''):
        self.state = state
        self.status = status & 0xFFFFFFFF
        self.signer = signer

    def __repr__(self):
        return (f'AuthenticodeResult({self.state!r}, 0x{self.status:08X}, '
                f'{self.signer!r})')


# ── PE layout ──

def certificate_directory(data):
    """``(offset, size)`` of the PE certificate table, ``(0, 0)`` if none.

    Raises ValueError for anything that isn't a well-formed PE header.
    """
    if len(data) < 64 or data[:2] != b'MZ':
        raise ValueError('not a PE file')
    pe_offset = struct.unpack_from('<I', data, 0x3C)[0]
    if pe_offset + 24 > len(data) or data[pe_offset:pe_offset + 4] != b'PE\0\0':
        raise ValueError('no PE header')
    optional = pe_offset + 24
    optional_size = struct.unpack_from('<H', data, pe_offset + 20)[0]
    optional_end = optional + optional_size
    if optional_size < 2 or optional_end > len(data):
        raise ValueError('truncated optional header')
    magic = struct.unpack_from('<H', data, optional)[0]
    if magic == 0x20B:
        count_offset = optional + 108
    elif magic == 0x10B:
        count_offset = optional + 92
    else:
        raise ValueError('unknown optional header type')
    if count_offset + 4 > optional_end:
        raise ValueError('truncated optional header')
    count = struct.unpack_from('<I', data, count_offset)[0]
    entry = count_offset + 4 + 4 * 8
    if count <= 4 or entry + 8 > optional_end:
        return 0, 0
    return struct.unpack_from('<II', data, entry)


def _der_length(data, offset):
    """Total length of the DER element at ``offset`` (header included)."""
    if offset + 2 > len(data) or data[offset] != 0x30:
        raise ValueError('certificate is not a DER sequence')
    first = data[offset + 1]
    if first < 0x80:
        return 2 + first
    count = first & 0x7F
    if count == 0 or count > 4 or offset + 2 + count > len(data):
        raise ValueError('certificate has an unsupported DER length')
    return 2 + count + int.from_bytes(data[offset + 2:offset + 2 + count], 'big')


def check_certificate_table(data):
    """Refuse bytes hidden in or after the signature.

    Windows doesn't hash the certificate table, and by default it doesn't
    reject extra bytes inside it either (CVE-2013-3900). PyInstaller looks
    for its archive from the end of the file, so anything there could be
    run. A clean table holds one PKCS#7 signature, ends the file, and pads
    with fewer than eight zeros.
    """
    offset, size = certificate_directory(data)
    if not size:
        raise ValueError('no certificate table')
    if offset + size != len(data):
        raise ValueError('data follows the certificate table')
    if size < 8:
        raise ValueError('certificate table is too small')
    length, revision, kind = struct.unpack_from('<IHH', data, offset)
    if revision != 0x0200 or kind != 0x0002:
        raise ValueError('certificate table holds an unexpected entry')
    if length < 8 or (length + 7) // 8 * 8 != size:
        raise ValueError('certificate table holds more than one entry')
    signature_end = offset + 8 + _der_length(data, offset + 8)
    if signature_end > offset + length or len(data) - signature_end >= 16:
        raise ValueError('certificate table carries extra data')
    if any(data[signature_end:]):
        raise ValueError('certificate table carries extra data')


# ── Windows bindings ──

class _GUID(ctypes.Structure):
    _fields_ = [('data', ctypes.c_ubyte * 16)]


def _windows_types():
    from ctypes import wintypes

    class WintrustFileInfo(ctypes.Structure):
        _fields_ = [
            ('cbStruct', wintypes.DWORD),
            ('pcwszFilePath', wintypes.LPCWSTR),
            ('hFile', wintypes.HANDLE),
            ('pgKnownSubject', ctypes.POINTER(_GUID)),
        ]

    class WintrustData(ctypes.Structure):
        _fields_ = [
            ('cbStruct', wintypes.DWORD),
            ('pPolicyCallbackData', ctypes.c_void_p),
            ('pSIPClientData', ctypes.c_void_p),
            ('dwUIChoice', wintypes.DWORD),
            ('fdwRevocationChecks', wintypes.DWORD),
            ('dwUnionChoice', wintypes.DWORD),
            ('pFile', ctypes.POINTER(WintrustFileInfo)),
            ('dwStateAction', wintypes.DWORD),
            ('hWVTStateData', wintypes.HANDLE),
            ('pwszURLReference', wintypes.LPCWSTR),
            ('dwProvFlags', wintypes.DWORD),
            ('dwUIContext', wintypes.DWORD),
            ('pSignatureSettings', ctypes.c_void_p),
        ]

    class ProviderCertPrefix(ctypes.Structure):
        # The leading fields of CRYPT_PROVIDER_CERT; only pCert is read.
        _fields_ = [('cbStruct', wintypes.DWORD), ('pCert', ctypes.c_void_p)]

    return wintypes, WintrustFileInfo, WintrustData, ProviderCertPrefix


def _signer_common_name(wintrust, crypt32, state, cert_prefix):
    provider_from_state = wintrust.WTHelperProvDataFromStateData
    provider_from_state.argtypes = [ctypes.c_void_p]
    provider_from_state.restype = ctypes.c_void_p
    signer_from_chain = wintrust.WTHelperGetProvSignerFromChain
    signer_from_chain.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
    signer_from_chain.restype = ctypes.c_void_p
    cert_from_chain = wintrust.WTHelperGetProvCertFromChain
    cert_from_chain.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    cert_from_chain.restype = ctypes.POINTER(cert_prefix)
    name_string = crypt32.CertGetNameStringW
    name_string.argtypes = [
        ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_char_p,
        ctypes.c_wchar_p, ctypes.c_uint32,
    ]
    name_string.restype = ctypes.c_uint32

    provider = provider_from_state(state)
    if not provider:
        return ''
    signer = signer_from_chain(provider, 0, 0, 0)
    if not signer:
        return ''
    cert = cert_from_chain(signer, 0)
    if not cert or not cert.contents.pCert:
        return ''
    context = cert.contents.pCert
    needed = name_string(context, _CERT_NAME_ATTR_TYPE, 0, _SZOID_COMMON_NAME, None, 0)
    if needed <= 1:
        return ''
    buffer = ctypes.create_unicode_buffer(needed)
    written = name_string(
        context, _CERT_NAME_ATTR_TYPE, 0, _SZOID_COMMON_NAME, buffer, needed,
    )
    if written != needed:
        return ''
    return buffer.value


def _win_verify_trust(path, prov_flags):
    """``(status, signer)`` from one WinVerifyTrust pass over ``path``."""
    wintypes, file_info_type, data_type, cert_prefix = _windows_types()
    wintrust = ctypes.WinDLL('wintrust.dll', use_last_error=True)
    crypt32 = ctypes.WinDLL('crypt32.dll', use_last_error=True)
    verify = wintrust.WinVerifyTrust
    verify.argtypes = [wintypes.HWND, ctypes.POINTER(_GUID), ctypes.POINTER(data_type)]
    verify.restype = wintypes.LONG

    action = _GUID.from_buffer_copy(_WINTRUST_ACTION_GENERIC_VERIFY_V2.bytes_le)
    path_text = str(path)
    file_info = file_info_type(ctypes.sizeof(file_info_type), path_text, None, None)
    data = data_type()
    data.cbStruct = ctypes.sizeof(data_type)
    data.dwUIChoice = _WTD_UI_NONE
    data.fdwRevocationChecks = _WTD_REVOKE_NONE
    data.dwUnionChoice = _WTD_CHOICE_FILE
    data.pFile = ctypes.pointer(file_info)
    data.dwStateAction = _WTD_STATEACTION_VERIFY
    data.dwProvFlags = prov_flags
    no_window = wintypes.HWND(-1)
    status = verify(no_window, ctypes.byref(action), ctypes.byref(data)) & 0xFFFFFFFF
    try:
        signer = ''
        if status == 0:
            signer = _signer_common_name(wintrust, crypt32, data.hWVTStateData, cert_prefix)
        return status, signer
    finally:
        data.dwStateAction = _WTD_STATEACTION_CLOSE
        verify(no_window, ctypes.byref(action), ctypes.byref(data))


def verify_authenticode(path, verifier=None):
    """Classify ``path``'s embedded signature without running it.

    ``unsigned`` needs both Windows' "no signature" answer and an empty
    certificate table. Every other failure, an unreadable file included, is
    ``invalid`` or ``unavailable`` so it can never pass for unsigned.
    """
    try:
        data = Path(path).read_bytes()
        offset, size = certificate_directory(data)
    except (OSError, ValueError):
        return AuthenticodeResult('invalid')
    if verifier is None:
        if os.name != 'nt':
            return AuthenticodeResult('unavailable')
        verifier = _win_verify_trust
    try:
        status, signer = verifier(path, _WTD_REVOCATION_CHECK_NONE | _WTD_CACHE_ONLY_URL_RETRIEVAL)
        if status in _CHAIN_RETRY_STATUSES:
            status, signer = verifier(path, _WTD_REVOCATION_CHECK_NONE)
    except (OSError, AttributeError, ValueError):
        return AuthenticodeResult('unavailable')
    status &= 0xFFFFFFFF
    if status == 0:
        try:
            check_certificate_table(data)
        except ValueError:
            return AuthenticodeResult('invalid', status, signer)
        return AuthenticodeResult('valid', status, signer)
    if status == TRUST_E_NOSIGNATURE and (offset, size) == (0, 0):
        return AuthenticodeResult('unsigned', status)
    return AuthenticodeResult('invalid', status)


# ── Version resource ──

def _version_strings_windows(path):
    from ctypes import wintypes
    library = ctypes.WinDLL('version', use_last_error=True)
    size_fn = library.GetFileVersionInfoSizeExW
    size_fn.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD)]
    size_fn.restype = wintypes.DWORD
    info_fn = library.GetFileVersionInfoExW
    info_fn.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
    info_fn.restype = wintypes.BOOL
    query_fn = library.VerQueryValueW
    query_fn.argtypes = [
        ctypes.c_void_p, wintypes.LPCWSTR,
        ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.UINT),
    ]
    query_fn.restype = wintypes.BOOL
    ignored = wintypes.DWORD(0)
    # NEUTRAL reads the file's own resource, not strings a MUI file merges in.
    size = size_fn(_FILE_VER_GET_NEUTRAL, str(path), ctypes.byref(ignored))
    if not size:
        return []
    buffer = ctypes.create_string_buffer(size)
    if not info_fn(_FILE_VER_GET_NEUTRAL, str(path), 0, size, buffer):
        return []
    pointer = ctypes.c_void_p()
    length = wintypes.UINT(0)
    tables = []
    if query_fn(buffer, '\\VarFileInfo\\Translation', ctypes.byref(pointer), ctypes.byref(length)):
        words = ctypes.cast(pointer, ctypes.POINTER(ctypes.c_ushort))
        for index in range(0, length.value // 2 - 1, 2):
            tables.append(f'{words[index]:04x}{words[index + 1]:04x}')
    found = []
    for table in tables:
        values = {}
        for field in _VERSION_FIELDS:
            key = f'\\StringFileInfo\\{table}\\{field}'
            if query_fn(buffer, key, ctypes.byref(pointer), ctypes.byref(length)) and length.value:
                values[field] = ctypes.wstring_at(pointer, length.value)
        if values:
            found.append(values)
    return found


def read_version_strings(path, reader=None):
    """The product name, version and file name one version resource records.

    Every translation table has to agree. A missing field or an embedded NUL
    is an empty value, which no check below accepts.
    """
    if reader is None:
        if os.name != 'nt':
            raise UpdateTrustError(
                'trust-check-unavailable', 'Version resources can only be read on Windows.')
        reader = _version_strings_windows
    try:
        tables = reader(path)
    except (OSError, AttributeError, ValueError) as error:
        raise UpdateTrustError(
            'version-resource-unreadable', f'Could not read the version resource: {error}',
        ) from error
    if not tables:
        raise UpdateTrustError('version-resource-unreadable', 'The update has no version resource.')
    cleaned = []
    for table in tables:
        row = {}
        for field in _VERSION_FIELDS:
            value = str(table.get(field) or '')
            value = value[:-1] if value.endswith('\0') else value
            row[field] = '' if '\0' in value else value.strip()
        cleaned.append(row)
    if any(row != cleaned[0] for row in cleaned[1:]):
        raise UpdateTrustError(
            'version-resource-conflict', 'The update\'s version resource tables disagree.')
    return cleaned[0]


# ── Policy ──

def is_signpath_signer(name):
    return ' '.join(str(name or '').split()).casefold() == SIGNPATH_SIGNER.casefold()


def classify_running_copy(path, frozen, verifier=None):
    """The running copy's signature state; a source checkout counts as unsigned."""
    if not frozen:
        return AuthenticodeResult('unsigned')
    return verify_authenticode(path, verifier=verifier)


def check_update_trust(staged_path, *, expected_version, running_version,
                       compare_versions, running, verifier=None,
                       version_reader=None):
    """Raise UpdateTrustError unless the staged update may be run.

    ``running`` is the running copy's AuthenticodeResult. Returns the staged
    file's AuthenticodeResult for the log.
    """
    staged = verify_authenticode(staged_path, verifier=verifier)
    if staged.state == 'unavailable':
        raise UpdateTrustError(
            'trust-check-unavailable', 'Windows could not check the update\'s signature.')
    if staged.state == 'invalid':
        raise UpdateTrustError(
            'signature-invalid',
            f'The update\'s signature is not valid (0x{staged.status:08X}).',
        )
    if staged.state == 'valid' and not is_signpath_signer(staged.signer):
        raise UpdateTrustError(
            'signer-mismatch',
            f'The update is signed by "{staged.signer or "an unnamed signer"}", '
            f'not {SIGNPATH_SIGNER}.',
        )
    if staged.state == 'unsigned' and running.state != 'unsigned':
        # Only positive proof that the running copy is unsigned lets an
        # unsigned update through. A signed copy, or one whose signature
        # can't be checked, never falls back to accepting one.
        raise UpdateTrustError(
            'signature-required',
            'The update is not signed, and this copy of Astra Downloader only '
            'accepts signed updates.',
        )
    strings = read_version_strings(staged_path, reader=version_reader)
    if strings['ProductName'] != PRODUCT_NAME or strings['OriginalFilename'] != ORIGINAL_FILENAME:
        raise UpdateTrustError(
            'product-mismatch',
            f'The update names itself "{strings["ProductName"]}" '
            f'({strings["OriginalFilename"]}), not {PRODUCT_NAME}.',
        )
    version = strings['ProductVersion']
    if not _SEMVER.fullmatch(version) or version != str(expected_version):
        raise UpdateTrustError(
            'version-mismatch',
            f'The update says it is version "{version}", but the release is {expected_version}.',
        )
    if compare_versions(version, running_version) <= 0:
        raise UpdateTrustError(
            'version-not-newer',
            f'The update\'s version {version} is not newer than {running_version}.',
        )
    return staged


def running_copy_path():
    return Path(sys.executable).resolve()
