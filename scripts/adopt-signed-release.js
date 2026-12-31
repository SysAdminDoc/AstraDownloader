#!/usr/bin/env node
'use strict';

// Carries the SignPath-signed AstraDownloader.exe and one-folder ZIP into the
// release set the runner built. Signing changes their bytes, so the build
// metadata and both SHA-256 sidecars are rewritten here, but only after
// proving that signing added an Authenticode signature and nothing else.
//
//   node scripts/adopt-signed-release.js <unsigned-dir> <signed-dir> <out-dir>
//
// The embedded metadata inside the ZIP still describes the unsigned build.
// Staging only checks its version and buildId, which signing doesn't touch.

const fs = require('fs');
const path = require('path');
const { COMPANION_BUILD_METADATA_NAME } = require('./companion-license-inventory');
const {
    readEmbeddedBuildMetadata,
    readValidatedCompanionExe,
    readValidatedMetadata,
    readValidatedOnedirArchive,
    readValidatedSidecar,
    readValidatedZipEntries,
    readValidatedZipEntry,
    sha256,
    validateSharedBuildMetadata,
    writeValidatedSidecar,
} = require('./stage-companion-release');

const EXE_NAME = 'AstraDownloader.exe';
const ONEDIR_NAME = 'AstraDownloader-onedir.zip';
const ONEDIR_EXE = 'AstraDownloader/AstraDownloader.exe';
const CERTIFICATE_TABLE_INDEX = 4;
const PE32_MAGIC = 0x10b;
const PE32_PLUS_MAGIC = 0x20b;

function readPeLayout(data, label) {
    if (data.length < 64 || data.toString('ascii', 0, 2) !== 'MZ') {
        throw new Error(`${label} is not a PE file`);
    }
    const peOffset = data.readUInt32LE(0x3c);
    if (peOffset + 24 > data.length || data.readUInt32LE(peOffset) !== 0x00004550) {
        throw new Error(`${label} has no PE header`);
    }
    const optionalHeader = peOffset + 24;
    const optionalHeaderSize = data.readUInt16LE(peOffset + 20);
    const optionalHeaderEnd = optionalHeader + optionalHeaderSize;
    if (optionalHeaderEnd > data.length || optionalHeaderSize < 2) {
        throw new Error(`${label} has a truncated optional header`);
    }
    const magic = data.readUInt16LE(optionalHeader);
    let directoryCountOffset;
    if (magic === PE32_PLUS_MAGIC) {
        directoryCountOffset = optionalHeader + 108;
    } else if (magic === PE32_MAGIC) {
        directoryCountOffset = optionalHeader + 92;
    } else {
        throw new Error(`${label} has an unknown optional header type`);
    }
    if (directoryCountOffset + 4 > optionalHeaderEnd) {
        throw new Error(`${label} has a truncated optional header`);
    }
    const directoryCount = data.readUInt32LE(directoryCountOffset);
    const certificateEntry = directoryCountOffset + 4 + CERTIFICATE_TABLE_INDEX * 8;
    if (directoryCount <= CERTIFICATE_TABLE_INDEX || certificateEntry + 8 > optionalHeaderEnd) {
        throw new Error(`${label} has no certificate table entry`);
    }
    return {
        checksumOffset: optionalHeader + 64,
        certificateEntry,
        certificateOffset: data.readUInt32LE(certificateEntry),
        certificateSize: data.readUInt32LE(certificateEntry + 4),
    };
}

// Authenticode hashes everything but the PE checksum, the certificate table
// entry and the table itself, and signtool pads the file to an 8-byte boundary
// before the table. So a clean signature leaves every other byte alone, puts
// zeros in that padding and ends the file at the end of the table.
function assertSignatureOnlyChange(unsigned, signed, label) {
    const before = readPeLayout(unsigned, `unsigned ${label}`);
    const after = readPeLayout(signed, `signed ${label}`);
    if (before.certificateOffset !== 0 || before.certificateSize !== 0) {
        throw new Error(`unsigned ${label} already carries a certificate table`);
    }
    if (
        before.checksumOffset !== after.checksumOffset
        || before.certificateEntry !== after.certificateEntry
    ) {
        throw new Error(`signing moved the PE headers of ${label}`);
    }
    const paddedLength = Math.ceil(unsigned.length / 8) * 8;
    if (
        after.certificateSize === 0
        || after.certificateOffset !== paddedLength
        || after.certificateOffset + after.certificateSize !== signed.length
    ) {
        throw new Error(`signed ${label} has data outside its signature`);
    }
    for (let index = unsigned.length; index < paddedLength; index += 1) {
        if (signed[index] !== 0) {
            throw new Error(`signed ${label} has data outside its signature`);
        }
    }
    const ranges = [
        [0, before.checksumOffset],
        [before.checksumOffset + 4, before.certificateEntry],
        [before.certificateEntry + 8, unsigned.length],
    ];
    for (const [start, end] of ranges) {
        if (unsigned.compare(signed, start, end, start, end) !== 0) {
            throw new Error(`signing changed ${label} beyond its signature`);
        }
    }
}

function fileEntries(archive) {
    // A repacked archive may add folder entries. They carry no data.
    const files = new Map();
    for (const [name, entry] of readValidatedZipEntries(archive)) {
        if (name.endsWith('/')) {
            if (entry.uncompressedSize !== 0) {
                throw new Error(`one-folder archive folder entry carries data: ${name}`);
            }
            continue;
        }
        files.set(name, entry);
    }
    return files;
}

function assertOnlyTheExeChanged(unsignedArchive, signedArchive) {
    const before = fileEntries(unsignedArchive);
    const after = fileEntries(signedArchive);
    const beforeNames = [...before.keys()].sort();
    const afterNames = [...after.keys()].sort();
    if (
        beforeNames.length !== afterNames.length
        || beforeNames.some((name, index) => name !== afterNames[index])
    ) {
        throw new Error('signing changed the file list of the one-folder archive');
    }
    if (!before.has(ONEDIR_EXE)) {
        throw new Error(`one-folder archive is missing ${ONEDIR_EXE}`);
    }
    for (const name of beforeNames) {
        const original = readValidatedZipEntry(unsignedArchive, before.get(name));
        const signed = readValidatedZipEntry(signedArchive, after.get(name));
        if (name === ONEDIR_EXE) {
            assertSignatureOnlyChange(original, signed, `one-folder ${EXE_NAME}`);
        } else if (!original.equals(signed)) {
            throw new Error(`signing changed ${name} in the one-folder archive`);
        }
    }
}

function prepareOutputDirectory(outDir) {
    fs.mkdirSync(outDir, { recursive: true });
    if (fs.readdirSync(outDir).length) {
        throw new Error(`output folder is not empty: ${outDir}`);
    }
}

function adoptSignedRelease(unsignedDir, signedDir, outDir) {
    const unsignedExe = readValidatedCompanionExe(path.join(unsignedDir, EXE_NAME));
    const metadata = readValidatedMetadata(
        path.join(unsignedDir, COMPANION_BUILD_METADATA_NAME),
        unsignedExe,
    );
    readValidatedSidecar(path.join(unsignedDir, `${EXE_NAME}.sha256`), unsignedExe);
    const unsignedArchive = readValidatedOnedirArchive(path.join(unsignedDir, ONEDIR_NAME));
    readValidatedSidecar(
        path.join(unsignedDir, `${ONEDIR_NAME}.sha256`),
        unsignedArchive,
        ONEDIR_NAME,
    );

    const signedExe = readValidatedCompanionExe(path.join(signedDir, EXE_NAME));
    const signedArchive = readValidatedOnedirArchive(path.join(signedDir, ONEDIR_NAME));
    assertSignatureOnlyChange(unsignedExe, signedExe, EXE_NAME);
    assertOnlyTheExeChanged(unsignedArchive, signedArchive);
    validateSharedBuildMetadata(metadata, readEmbeddedBuildMetadata(signedArchive), ONEDIR_NAME);

    const artifact = { name: EXE_NAME, size: signedExe.length, sha256: sha256(signedExe) };
    const adopted = {
        ...metadata,
        artifact,
        artifacts: { ...metadata.artifacts, onefile: { ...artifact } },
    };

    prepareOutputDirectory(outDir);
    fs.writeFileSync(path.join(outDir, EXE_NAME), signedExe);
    fs.writeFileSync(path.join(outDir, ONEDIR_NAME), signedArchive);
    const metadataPath = path.join(outDir, COMPANION_BUILD_METADATA_NAME);
    fs.writeFileSync(metadataPath, `${JSON.stringify(adopted, null, 2)}\n`, 'utf8');
    const exeDigest = writeValidatedSidecar(path.join(outDir, `${EXE_NAME}.sha256`), signedExe);
    const onedirDigest = writeValidatedSidecar(
        path.join(outDir, `${ONEDIR_NAME}.sha256`),
        signedArchive,
        ONEDIR_NAME,
    );
    readValidatedMetadata(metadataPath, signedExe);
    return { exeDigest, onedirDigest, version: adopted.version };
}

if (require.main === module) {
    const [unsignedDir, signedDir, outDir] = process.argv.slice(2);
    if (!unsignedDir || !signedDir || !outDir) {
        console.error('usage: node scripts/adopt-signed-release.js <unsigned-dir> <signed-dir> <out-dir>');
        process.exitCode = 2;
    } else {
        try {
            const result = adoptSignedRelease(
                path.resolve(unsignedDir),
                path.resolve(signedDir),
                path.resolve(outDir),
            );
            console.log(`Adopted signed ${EXE_NAME} ${result.exeDigest}`);
            console.log(`Adopted signed ${ONEDIR_NAME} ${result.onedirDigest}`);
        } catch (err) {
            console.error(`[adopt-signed-release] ${err.message}`);
            process.exitCode = 1;
        }
    }
}

module.exports = {
    adoptSignedRelease,
    assertOnlyTheExeChanged,
    assertSignatureOnlyChange,
    readPeLayout,
};
