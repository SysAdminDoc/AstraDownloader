"""yt-dlp's unpacked Windows build, one folder per installed copy.

The onefile ``yt-dlp.exe`` unpacks itself to a temp folder every time it
starts, which costs about 0.7 s on each probe, download and subscription scan.
``yt-dlp_win.zip`` holds the same program already unpacked: ``yt-dlp.exe``
beside an ``_internal`` folder. It has no updater, so Astra does what yt-dlp's
own updater does (pick the release, honour the ``_update_spec`` lock lines,
check the SHA-256) and keeps two copies in the fixed folders ``a`` and ``b``.
An update replaces the folder that isn't in use and then points at it, so it
never touches files that a running probe or download has open. The two paths
never change, so a firewall or antivirus rule made for them keeps working
across updates.

``active.json`` in the root names the folder in use and the one before it,
which is the copy a rollback or self-repair goes back to. An empty name means
the onefile ``yt-dlp.exe`` an older version of Astra installed. Any other
valid name still resolves, and ages out as updates fill the two slots.
"""

import json
import os
import platform
import re
import shutil
import ssl
import uuid
from pathlib import Path

DIST_DIRNAME = 'yt-dlp'
DIST_ASSET = 'yt-dlp_win.zip'
DIST_EXE = 'yt-dlp.exe'
POINTER_NAME = 'active.json'
# yt-dlp's name for this build in its lock lines (``detect_variant()``).
DIST_VARIANT = 'win_dir'
CHANNEL_REPOS = {
    'stable': 'yt-dlp/yt-dlp',
    'nightly': 'yt-dlp/yt-dlp-nightly-builds',
}
PARTIAL_PREFIX = '.partial-'
SLOTS = ('a', 'b')

_VERSION_RE = re.compile(r'(\d+\.)*\d+')
_FOLDER_RE = re.compile(r'[0-9A-Za-z][0-9A-Za-z._-]{0,63}')


def dist_root(install_dir):
    return Path(install_dir) / DIST_DIRNAME


def _valid_folder_name(name):
    name = str(name or '')
    return bool(_FOLDER_RE.fullmatch(name)) and '..' not in name


def read_pointer(root):
    """The folder in use and the one before it, as ``{'active', 'previous'}``.

    A missing or unreadable pointer reads as two empty names, which means the
    onefile copy, so a damaged file can never point outside the root.
    """
    try:
        data = json.loads((Path(root) / POINTER_NAME).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    pointer = {}
    for key in ('active', 'previous'):
        value = str(data.get(key) or '')
        pointer[key] = value if _valid_folder_name(value) else ''
    return pointer


def has_pointer(root):
    return (Path(root) / POINTER_NAME).is_file()


def write_pointer(root, active, previous=''):
    """Point at ``active``, remembering ``previous``, in one atomic replace."""
    root = Path(root)
    for name in (active, previous):
        if name and not _valid_folder_name(name):
            raise ValueError(f'Not a yt-dlp folder name: {name!r}')
    root.mkdir(parents=True, exist_ok=True)
    payload = json.dumps({'active': active or '', 'previous': previous or ''}).encode('utf-8')
    tmp = root / f'.{POINTER_NAME}.{uuid.uuid4().hex}.tmp'
    try:
        with open(tmp, 'wb') as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, root / POINTER_NAME)
    finally:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            # reason: a leftover temp name is swept by prune()
            pass


def folder_exe(root, name):
    """The yt-dlp.exe inside one copy's folder, or the onefile copy for ''."""
    return Path(root) / name / DIST_EXE


def resolve_exe(root, legacy_path, pointer=None):
    """The yt-dlp.exe to run: the active folder's, else the onefile copy.

    A folder that lost its exe (an antivirus quarantine) still resolves to
    that path, so self-repair sees it as missing and brings back the
    previous copy, instead of this quietly running an older one.
    """
    pointer = read_pointer(root) if pointer is None else pointer
    if pointer['active']:
        return folder_exe(root, pointer['active'])
    return Path(legacy_path)


def owning_folder(root, exe_path):
    """The copy folder name an exe path sits in directly, or ''."""
    try:
        exe_path = Path(exe_path)
        if exe_path.name.casefold() != DIST_EXE:
            return ''
        if exe_path.parent.parent.resolve() != Path(root).resolve():
            return ''
    except OSError:
        return ''
    name = exe_path.parent.name
    return name if _valid_folder_name(name) else ''


def slot_for_update(keep):
    """The fixed folder a new copy goes into: the slot that isn't ``keep``.

    ``keep`` is the copy the update must leave alone, the working one in use,
    or during a repair of a broken one, the previous copy. Anything that
    isn't a slot (the onefile copy, an older folder name) keeps neither.
    """
    return SLOTS[1] if keep == SLOTS[0] else SLOTS[0]


def partial_folder(root):
    return Path(root) / f'{PARTIAL_PREFIX}{uuid.uuid4().hex}'


def prune(root, keep):
    """Delete copy folders other than ``keep``, plus leftovers of failed installs.

    Callers run this only while no yt-dlp is running: a folder two updates
    old could still be in use by a long download, and Windows lets the files
    it hasn't loaded yet be deleted from under it. Returns the names removed.
    """
    root = Path(root)
    keep = {name for name in keep if name}
    removed = []
    try:
        entries = list(root.iterdir())
    except OSError:
        return removed
    for entry in entries:
        name = entry.name
        if name == POINTER_NAME or name in keep:
            continue
        leftover = name.startswith(PARTIAL_PREFIX) or (
            name.startswith(f'.{POINTER_NAME}.') and name.endswith('.tmp')
        )
        if not (leftover or (entry.is_dir() and _valid_folder_name(name))):
            continue
        try:
            if entry.is_dir():
                shutil.rmtree(entry)
            else:
                entry.unlink()
            removed.append(name)
        except OSError:
            # reason: a file still held open is left for the next prune
            continue
    return removed


def version_at_least(a, b):
    """yt-dlp's ``_version_compare``: dotted numbers by value, else equality."""
    if _VERSION_RE.fullmatch(f'{a}.{b}'):
        return tuple(int(part) for part in a.split('.')) >= tuple(int(part) for part in b.split('.'))
    return a == b


def system_identifier(variant=DIST_VARIANT):
    """What yt-dlp's lock patterns are matched against for one build.

    yt-dlp builds it from ``detect_variant()`` and the Python and Windows it
    runs on. The zip carries its own Python, so the Python part here is an
    approximation. The lock lines that could ever apply to this build are
    the ones about the Windows version, and that part is exact.
    """
    return '%s Python %s (%s %s %s) - %s (%s)' % (
        variant,
        platform.python_version(),
        platform.python_implementation(),
        platform.machine(),
        platform.architecture()[0],
        platform.platform(),
        ssl.OPENSSL_VERSION,
    )


def apply_update_spec(spec, repo, resolved_tag, *, exact, identifier):
    """The tag yt-dlp's updater would install, or None when it would refuse.

    A port of ``Updater._process_update_spec``: lockV2 lines for ``repo``
    (or plain lock lines in an old spec) cap "latest" at the locked tag and
    refuse a named tag newer than it.
    """
    lines = str(spec or '').splitlines()
    is_version2 = any(line.startswith('lockV2 ') for line in lines)
    for line in lines:
        if is_version2:
            if not line.startswith(f'lockV2 {repo} '):
                continue
            parts = line.split(' ', 3)
            if len(parts) != 4:
                continue
            tag, pattern = parts[2], parts[3]
        else:
            if not line.startswith('lock '):
                continue
            parts = line.split(' ', 2)
            if len(parts) != 3:
                continue
            tag, pattern = parts[1], parts[2]
        try:
            matched = re.match(pattern, identifier)
        except re.error:
            continue
        if not matched:
            continue
        if _VERSION_RE.fullmatch(tag):
            if not exact:
                return tag
            if version_at_least(tag, resolved_tag):
                return resolved_tag
        elif tag != resolved_tag:
            continue
        return None
    return resolved_tag


def release_asset_url(repo, tag, name):
    return f'https://github.com/{repo}/releases/download/{tag}/{name}'


def latest_asset_url(repo, name):
    return f'https://github.com/{repo}/releases/latest/download/{name}'


def release_api_url(repo, tag='latest'):
    suffix = 'latest' if tag == 'latest' else f'tags/{tag}'
    return f'https://api.github.com/repos/{repo}/releases/{suffix}'
