"""The self-update trust gate: Windows' own signature checks and the policy."""

import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import astra_downloader as ad
import update_trust as ut


def _strings(name='Astra Downloader', version='9.9.9', filename='AstraDownloader.exe'):
    return lambda _path: [{
        'ProductName': name, 'ProductVersion': version, 'OriginalFilename': filename,
    }]


def _certificate_entry(data):
    pe = struct.unpack_from('<I', data, 0x3C)[0]
    optional = pe + 24
    magic = struct.unpack_from('<H', data, optional)[0]
    return optional + (112 if magic == 0x20B else 96) + 4 * 8


@unittest.skipUnless(os.name == 'nt', 'WinVerifyTrust is Windows only')
class UpdateTrustPolicyTests(unittest.TestCase):
    """Python's own launcher carries a real Authenticode signature to cut up."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        data = Path(getattr(sys, '_base_executable', sys.executable)).read_bytes()
        offset, size = ut.certificate_directory(data)
        if not size:
            cls.tmp.cleanup()
            raise unittest.SkipTest('this Python launcher is not signed')
        flipped = bytearray(data)
        flipped[0x400] ^= 0xFF
        stripped = bytearray(data[:offset])
        struct.pack_into('<II', stripped, _certificate_entry(stripped), 0, 0)
        # CVE-2013-3900: bytes added inside the certificate table leave the
        # signature valid to Windows' default policy.
        extra = b'PYZ-HIDDEN' + b'\x01' * 6
        padded = bytearray(data) + extra
        struct.pack_into('<II', padded, _certificate_entry(padded), offset, size + len(extra))
        length = struct.unpack_from('<I', padded, offset)[0]
        struct.pack_into('<I', padded, offset, length + len(extra))
        cls.files = {}
        for name, body in (('signed', data), ('flipped', flipped),
                           ('stripped', stripped), ('padded', padded)):
            path = root / f'{name}.exe'
            path.write_bytes(bytes(body))
            cls.files[name] = path

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def check(self, name, running, verifier=None, strings=None, expected='9.9.9'):
        return ut.check_update_trust(
            self.files[name], expected_version=expected, running_version='2.20.0',
            compare_versions=ad._compare_semver, running=running,
            verifier=verifier, version_reader=strings or _strings(),
        )

    def test_windows_classifies_signed_unsigned_and_tampered_copies(self):
        signed = ut.verify_authenticode(self.files['signed'])
        self.assertEqual((signed.state, signed.signer), ('valid', 'Python Software Foundation'))
        self.assertEqual(ut.verify_authenticode(self.files['stripped']).state, 'unsigned')
        self.assertEqual(ut.verify_authenticode(self.files['flipped']).state, 'invalid')
        self.assertEqual(ut.verify_authenticode(self.files['padded']).state, 'invalid')

    def test_only_a_signpath_signed_or_migrating_unsigned_update_passes(self):
        unsigned = ut.AuthenticodeResult('unsigned', ut.TRUST_E_NOSIGNATURE)
        signed = ut.AuthenticodeResult('valid', 0, ut.SIGNPATH_SIGNER)
        broken = ut.AuthenticodeResult('invalid', 0x80096010)
        unknown = ut.AuthenticodeResult('unavailable')
        as_signpath = lambda _path, _flags: (0, ut.SIGNPATH_SIGNER)  # noqa: E731
        self.assertEqual(self.check('signed', unsigned, verifier=as_signpath).state, 'valid')
        self.assertEqual(self.check('signed', signed, verifier=as_signpath).state, 'valid')
        # SignPath's December 2026 certificate, read from a release it signed.
        as_signpath_2026 = lambda _path, _flags: (0, 'SIGNPATH FOUNDATION')  # noqa: E731
        self.assertEqual(self.check('signed', signed, verifier=as_signpath_2026).state, 'valid')
        # Until the first signed release, an unsigned copy takes an unsigned update.
        self.assertEqual(self.check('stripped', unsigned).state, 'unsigned')
        refused = (
            ('stripped', signed, None, None, 'signature-required'),
            ('stripped', broken, None, None, 'signature-required'),
            ('stripped', unknown, None, None, 'signature-required'),
            ('signed', unsigned, None, None, 'signer-mismatch'),
            ('flipped', unsigned, None, None, 'signature-invalid'),
            ('padded', unsigned, as_signpath, None, 'signature-invalid'),
            ('signed', unsigned, as_signpath, _strings(name='Other App'), 'product-mismatch'),
            ('signed', unsigned, as_signpath, _strings(filename='Other.exe'), 'product-mismatch'),
            ('signed', unsigned, as_signpath, _strings(version='9.9.8'), 'version-mismatch'),
            ('signed', unsigned, as_signpath, lambda _p: [], 'version-resource-unreadable'),
            ('signed', unsigned, as_signpath,
             lambda _p: _strings()(_p) + _strings(version='9.9.8')(_p), 'version-resource-conflict'),
        )
        for name, running, verifier, strings, code in refused:
            with self.subTest(name=name, running=running.state, code=code), \
                    self.assertRaises(ut.UpdateTrustError) as caught:
                self.check(name, running, verifier=verifier, strings=strings)
            self.assertEqual(caught.exception.code, code)
        with self.assertRaises(ut.UpdateTrustError) as caught:
            self.check('signed', unsigned, verifier=as_signpath,
                       strings=_strings(version='2.20.0'), expected='2.20.0')
        self.assertEqual(caught.exception.code, 'version-not-newer')


class UpdateTrustFlowTests(unittest.TestCase):
    def test_a_refused_update_is_deleted_and_never_run(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        with mock.patch.object(ad, 'INSTALL_DIR', root), \
                mock.patch.object(ad, 'fetch_latest_companion_version', return_value='99.0.0'), \
                mock.patch.object(ad, 'download_file_atomic',
                                  side_effect=lambda _url, path, **_kw: Path(path).write_bytes(b'MZ')), \
                mock.patch.object(ad, 'validate_companion_update_binary', return_value=True), \
                mock.patch.object(ad, 'fetch_expected_sha256', return_value='d' * 64), \
                mock.patch.object(ad, 'verify_file_sha256'), \
                mock.patch.object(ad, 'is_frozen_app', return_value=False), \
                mock.patch.object(ad, 'is_portable_mode', return_value=False), \
                mock.patch.object(ad, 'probe_companion_update_binary') as probe, \
                mock.patch.object(ad, 'schedule_companion_update_restart') as schedule, \
                mock.patch.object(ad, 'write_persistent_log') as log:
            result = ad._run_companion_self_update_unlocked(restart=False)
        self.assertFalse(result['ok'])
        self.assertEqual(result['error_code'], 'signature-invalid')
        probe.assert_not_called()
        schedule.assert_not_called()
        self.assertEqual(list(root.iterdir()), [])
        self.assertIn('signature-invalid', str(log.call_args))


if __name__ == '__main__':
    unittest.main()
