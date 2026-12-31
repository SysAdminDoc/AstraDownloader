'use strict';

// scripts/adopt-signed-release.js rewrites the release hashes after SignPath
// signs the build, so it must refuse any signed file that changed more than
// its Authenticode signature.

const test = require('node:test');
const assert = require('node:assert/strict');
const zlib = require('zlib');

const {
    assertOnlyTheExeChanged,
    assertSignatureOnlyChange,
} = require('../scripts/adopt-signed-release');

const PE_OFFSET = 0x80;
const OPTIONAL_HEADER = PE_OFFSET + 24;
const CHECKSUM = OPTIONAL_HEADER + 64;
const CERTIFICATE_ENTRY = OPTIONAL_HEADER + 112 + 4 * 8;

function unsignedPe(bodyLength = 1021) {
    const data = Buffer.alloc(OPTIONAL_HEADER + 240 + bodyLength, 7);
    data.fill(0, 0, OPTIONAL_HEADER + 240);
    data.write('MZ', 0, 'ascii');
    data.writeUInt32LE(PE_OFFSET, 0x3c);
    data.writeUInt32LE(0x00004550, PE_OFFSET);
    data.writeUInt16LE(240, PE_OFFSET + 20);
    data.writeUInt16LE(0x20b, OPTIONAL_HEADER);
    data.writeUInt32LE(0x1234, CHECKSUM);
    data.writeUInt32LE(16, OPTIONAL_HEADER + 108);
    return data;
}

function sign(unsigned, signature = Buffer.alloc(64, 0xab)) {
    const padded = Math.ceil(unsigned.length / 8) * 8;
    const signed = Buffer.concat([unsigned, Buffer.alloc(padded - unsigned.length), signature]);
    signed.writeUInt32LE(0xbeef, CHECKSUM);
    signed.writeUInt32LE(padded, CERTIFICATE_ENTRY);
    signed.writeUInt32LE(signature.length, CERTIFICATE_ENTRY + 4);
    return signed;
}

function zip(entries, deflate = false) {
    const locals = [];
    const centrals = [];
    let offset = 0;
    for (const [name, content] of entries) {
        const nameBytes = Buffer.from(name, 'utf8');
        const raw = Buffer.from(content);
        const data = deflate ? zlib.deflateRawSync(raw) : raw;
        const method = deflate ? 8 : 0;
        const local = Buffer.alloc(30 + nameBytes.length);
        local.writeUInt32LE(0x04034b50, 0);
        local.writeUInt16LE(20, 4);
        local.writeUInt16LE(method, 8);
        local.writeUInt32LE(data.length, 18);
        local.writeUInt32LE(raw.length, 22);
        local.writeUInt16LE(nameBytes.length, 26);
        nameBytes.copy(local, 30);
        locals.push(local, data);

        const central = Buffer.alloc(46 + nameBytes.length);
        central.writeUInt32LE(0x02014b50, 0);
        central.writeUInt16LE(20, 4);
        central.writeUInt16LE(20, 6);
        central.writeUInt16LE(method, 10);
        central.writeUInt32LE(data.length, 20);
        central.writeUInt32LE(raw.length, 24);
        central.writeUInt16LE(nameBytes.length, 28);
        central.writeUInt32LE(offset, 42);
        nameBytes.copy(central, 46);
        centrals.push(central);
        offset += local.length + data.length;
    }
    const centralDirectory = Buffer.concat(centrals);
    const end = Buffer.alloc(22);
    end.writeUInt32LE(0x06054b50, 0);
    end.writeUInt16LE(entries.length, 8);
    end.writeUInt16LE(entries.length, 10);
    end.writeUInt32LE(centralDirectory.length, 12);
    end.writeUInt32LE(offset, 16);
    return Buffer.concat([...locals, centralDirectory, end]);
}

test('a signature is the only change a signed exe may carry', () => {
    const unsigned = unsignedPe();
    assert.doesNotThrow(() => assertSignatureOnlyChange(unsigned, sign(unsigned), 'exe'));

    const patched = sign(unsigned);
    patched[unsigned.length - 3] ^= 1;
    assert.throws(() => assertSignatureOnlyChange(unsigned, patched, 'exe'), /beyond its signature/);

    const trailing = Buffer.concat([sign(unsigned), Buffer.from('extra')]);
    assert.throws(() => assertSignatureOnlyChange(unsigned, trailing, 'exe'), /outside its signature/);

    const dirtyPadding = sign(unsigned);
    dirtyPadding[unsigned.length] = 1;
    assert.throws(() => assertSignatureOnlyChange(unsigned, dirtyPadding, 'exe'), /outside its signature/);
});

test('a repacked one-folder archive may differ only by the signed exe', () => {
    const exe = unsignedPe();
    const original = zip([
        ['AstraDownloader/AstraDownloader.exe', exe],
        ['AstraDownloader/_internal/python313.dll', 'runtime'],
        ['AstraDownloader/companion-build-metadata.json', '{}'],
    ]);
    // SignPath repacks the archive: other compression, other order, folder entries.
    const repacked = zip([
        ['AstraDownloader/', ''],
        ['AstraDownloader/companion-build-metadata.json', '{}'],
        ['AstraDownloader/_internal/python313.dll', 'runtime'],
        ['AstraDownloader/AstraDownloader.exe', sign(exe)],
    ], true);
    assert.doesNotThrow(() => assertOnlyTheExeChanged(original, repacked));

    const swapped = zip([
        ['AstraDownloader/AstraDownloader.exe', sign(exe)],
        ['AstraDownloader/_internal/python313.dll', 'patched'],
        ['AstraDownloader/companion-build-metadata.json', '{}'],
    ]);
    assert.throws(() => assertOnlyTheExeChanged(original, swapped), /changed AstraDownloader\/_internal\/python313\.dll/);

    const added = zip([
        ['AstraDownloader/AstraDownloader.exe', sign(exe)],
        ['AstraDownloader/_internal/python313.dll', 'runtime'],
        ['AstraDownloader/companion-build-metadata.json', '{}'],
        ['AstraDownloader/extra.dll', 'new'],
    ]);
    assert.throws(() => assertOnlyTheExeChanged(original, added), /file list/);
});
