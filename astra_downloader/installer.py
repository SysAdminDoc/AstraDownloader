"""Verified replacement of a managed executable without touching user data."""

import logging
import os
import threading
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class InstallResult:
    target: Path
    changed: bool = False
    stopped: bool = False
    previous_version: str = ''


class InstallationError(RuntimeError):
    def __init__(self, message, *, restart_previous=False):
        super().__init__(message)
        self.restart_previous = restart_previous


def _refresh_existing_checksum(target, checksum):
    sidecar = target.with_suffix(target.suffix + '.sha256')
    if not sidecar.exists():
        return
    text = f'{checksum}  {target.name}\n'
    if sidecar.read_text(encoding='utf-8').strip() == text.strip():
        return
    temporary = sidecar.with_name(f'.{sidecar.name}.{uuid.uuid4().hex}.tmp')
    try:
        temporary.write_text(text, encoding='utf-8')
        os.replace(temporary, sidecar)
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def installation_lock(directory, timeout=90):
    """Serialize setup processes; the OS releases the lock after a crash."""
    path = Path(directory) / '.AstraDownloader.install.lock'
    with path.open('a+b') as handle:
        if handle.seek(0, os.SEEK_END) == 0:
            handle.write(b'\0')
            handle.flush()
        deadline = time.monotonic() + timeout
        while True:
            handle.seek(0)
            try:
                if os.name == 'nt':
                    import msvcrt
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError as error:
                if time.monotonic() >= deadline:
                    raise InstallationError(
                        'Another setup is still running. Wait for it to finish, then open this file again.'
                    ) from error
                time.sleep(0.2)
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


class InstallLockHolder:
    """Keep setup out of the install folder while the installed app runs.

    Every setup since 2.0 takes ``installation_lock`` before it probes,
    copies or stops anything, and gives up after 90 seconds having changed
    nothing. Holding that lock while the app runs is the one veto an older
    setup already honours: a 2.18.1 download whose version probe timed out
    used to close a newer app and copy itself over it. A setup that isn't
    older asks for the lock first and gets it (``release_for``). An older
    one waits, says another setup is running and leaves this copy alone.
    """

    RETAKE_SECONDS = 30.0

    def __init__(self, directory, *, retake_seconds=RETAKE_SECONDS):
        self._path = Path(directory) / '.AstraDownloader.install.lock'
        self._handle = None
        self._guard = threading.Lock()
        self._retake_seconds = float(retake_seconds)
        self._timer = None
        self._closed = False

    @property
    def held(self):
        return self._handle is not None

    def acquire(self):
        """Take the lock without waiting. True once it is held."""
        with self._guard:
            if self._closed or self._handle is not None:
                return self._handle is not None
            try:
                handle = self._path.open('a+b')
            except OSError:
                return False
            try:
                if handle.seek(0, os.SEEK_END) == 0:
                    handle.write(b'\0')
                    handle.flush()
                handle.seek(0)
                if os.name == 'nt':
                    import msvcrt
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                handle.close()
                return False
            self._handle = handle
            return True

    def keep_trying(self):
        """Take the lock now, or keep retrying until it is free."""
        if not self.acquire():
            self._schedule_retake()

    def release_for(self, requester_version, running_version, compare_versions):
        """Let a setup that isn't older than this copy have the lock.

        An unreadable version counts as older. A setup that then finds
        nothing to do leaves the lock free, so this copy takes it back.
        """
        requester = str(requester_version or '').strip()
        try:
            older = not requester or compare_versions(requester, running_version) < 0
        except (TypeError, ValueError):
            older = True
        if older:
            return False
        self._release()
        self._schedule_retake()
        return True

    def close(self):
        with self._guard:
            self._closed = True
            timer, self._timer = self._timer, None
        if timer is not None:
            timer.cancel()
        self._release()

    def _release(self):
        with self._guard:
            handle, self._handle = self._handle, None
        if handle is None:
            return
        try:
            handle.seek(0)
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        except OSError:
            # reason: closing the handle drops the lock anyway
            pass
        finally:
            handle.close()

    def _schedule_retake(self):
        with self._guard:
            if self._closed:
                return
            if self._timer is not None:
                self._timer.cancel()
            self._timer = threading.Timer(self._retake_seconds, self._retake)
            self._timer.daemon = True
            self._timer.start()

    def _retake(self):
        with self._guard:
            self._timer = None
        self.keep_trying()


def install_verified_copy(source, target, version, *, probe_version, compare_versions,
                          health_check, copy_verified, digest, stop_running,
                          progress=lambda _message: None, allow_downgrade=False,
                          version_floor=lambda: ''):
    """Verify first, stop only this installation, then replace or restore it.

    ``version_floor`` names the newest version this installation is known to
    have held. It stands in for the installed version when that can't be read,
    so a slow or failed probe never lets an older copy replace a newer one.
    """
    source, target = Path(source).resolve(), Path(target).resolve()
    if source == target:
        return InstallResult(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    progress('Checking the installed version...')
    with installation_lock(target.parent):
        previous_version = probe_version(target) if target.is_file() else ''
        guard_version = previous_version
        if target.is_file() and not guard_version:
            guard_version = str(version_floor() or '')
        if (guard_version and not allow_downgrade
                and compare_versions(guard_version, version) > 0):
            return InstallResult(target, previous_version=guard_version)
        incoming_hash = digest(source)
        if not incoming_hash:
            raise InstallationError('The downloaded app could not be read. Download it again and retry.')
        if target.is_file() and digest(target) == incoming_hash:
            return InstallResult(target, previous_version=previous_version)

        stage = target.with_name(f'.AstraDownloader.install.{uuid.uuid4().hex}.exe')
        backup = target.with_name('.AstraDownloader.last-known-good.exe')
        existed = target.is_file()
        stopped = stop_failed = activated = backup_ready = False
        try:
            progress('Verifying the new app...')
            copy_verified(source, stage)
            if not health_check(stage, version):
                raise RuntimeError('The new app failed its startup check. Download the release again.')
            if existed:
                copy_verified(target, backup)
                backup_ready = True
            progress('Closing the running downloader...')
            # A stop that fails part way may already have closed the app
            # (the shutdown command goes out first), so a failure here
            # still restarts the copy it kept.
            try:
                stopped = stop_running()
            except Exception:
                stop_failed = True
                raise
            progress('Installing the update...' if existed else 'Installing Astra Downloader...')
            deadline = time.monotonic() + 5
            while True:
                try:
                    copy_verified(stage, target)
                    break
                except PermissionError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(0.2)
            activated = True
            if digest(target) != incoming_hash or not health_check(target, version):
                raise RuntimeError('The installed app failed its startup check.')
            _refresh_existing_checksum(target, incoming_hash)
            return InstallResult(target, True, stopped, previous_version)
        except Exception as error:
            restored = not activated and existed
            if activated and backup_ready:
                progress('Restoring the previous version...')
                try:
                    copy_verified(backup, target)
                    _refresh_existing_checksum(target, digest(target))
                    restored = bool(previous_version and health_check(target, previous_version))
                except Exception as rollback_error:
                    raise InstallationError(
                        f'Setup failed and the previous app could not be restored. '
                        f'Your settings and downloads are unchanged. {rollback_error}'
                    ) from rollback_error
            elif activated:
                target.unlink(missing_ok=True)
            message = (
                'Setup could not finish. The previous app was kept. '
                if restored else 'Setup could not finish. '
            )
            raise InstallationError(message + str(error), restart_previous=(stopped or stop_failed) and restored) from error
        finally:
            try:
                stage.unlink(missing_ok=True)
            except OSError as error:
                logging.getLogger(__name__).warning('Could not remove setup staging file %s: %s', stage, error)
