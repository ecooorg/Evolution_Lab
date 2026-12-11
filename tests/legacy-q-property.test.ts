import test from 'node:test';
import assert from 'node:assert/strict';
import fc from 'fast-check';
import { inventoryNewerGeneration } from '../dist/newer-generation-inventory.js';
import { validateSourcedDataTable } from '../dist/legacy-tables.js';
import { validateCompatibilityKnowledgeRecord } from '../dist/compatibility-knowledge-base.js';
const SEED = 0x0404c0de;
const AUTH = {
    basis: 'open_source' as const,
    licenseOrConsentReference: 'test',
    declaredBy: 'legacy-q-property.test',
    declaredAt: '2026-12-01T00:00:00.000Z',
};
const bytes = (max: number) => fc.uint8Array({ maxLength: max }).map(value => Buffer.from(value));
test('Q newer-generation inventory requires authorization and binds the input digest', () => {
    assert.throws(() => inventoryNewerGeneration({ buffer: Buffer.alloc(64), entryNames: [] } as any), /authorization/i);
    const report = inventoryNewerGeneration({ buffer: Buffer.from('authorized fixture'), entryNames: [], authorization: AUTH });
    assert.match(report.sourceSha256 ?? '', /^[a-f0-9]{64}$/);
    assert.deepEqual(report.authorization, AUTH);
});
test('Q inventory parser ignores malformed runtime types without throwing', () => {
    const report = inventoryNewerGeneration({
        buffer: 'not a buffer' as any,
        entryNames: [null, 42, 'AppxManifest.xml'] as any,
        authorization: AUTH,
    });
    assert.ok(report.limitations.some(item => item.includes('Non-Buffer')));
    assert.ok(report.limitations.some(item => item.includes('Non-string')));
    assert.ok(report.familyHints.includes('windows-msix'));
});
test('Q inventory parser remains bounded and total for hostile headers and archive entry names', () => {
    fc.assert(fc.property(bytes(8192), fc.array(fc.string({ maxLength: 256 }), { maxLength: 64 }), (buffer, entryNames) => {
        const report = inventoryNewerGeneration({ buffer, entryNames, authorization: AUTH });
        assert.ok(Array.isArray(report.familyHints));
        assert.ok(Array.isArray(report.evidence));
        assert.ok(Array.isArray(report.limitations));
        const knownHints = [
            'windows-msix', 'android-aab', 'android-split', 'mac-codesign',
            'windows-pe', 'linux-elf', 'mac-fat', 'mac-macho',
        ];
        assert.ok(report.familyHints.every(item => knownHints.includes(item)));
        assert.ok([...report.windows.msixMarkers, ...report.android.aabMarkers, ...report.android.splitMarkers]
            .every(item => item.length <= 120));
    }), { seed: SEED, numRuns: 160 });
});
test('Q inventory enforces explicit archive-name and header-byte limits', () => {
    const report = inventoryNewerGeneration({
        buffer: Buffer.alloc(8 * 1024 * 1024 + 1),
        entryNames: Array.from({ length: 4097 }, () => 'x'.repeat(1100)),
        authorization: AUTH,
    });
    assert.ok(report.limitations.some(item => item.includes('Entry-name list capped')));
    assert.ok(report.limitations.some(item => item.includes('Entry names capped')));
    assert.ok(report.limitations.some(item => item.includes('Header parsing capped')));
});
test('Q sourced-table validator never throws on bounded hostile JSON-like records', () => {
    fc.assert(fc.property(fc.anything({ maxDepth: 5 }), value => {
        const result = validateSourcedDataTable(value);
        assert.equal(typeof result.ok, 'boolean');
        assert.ok(Array.isArray(result.errors));
        assert.equal(result.ok, result.errors.length === 0);
    }), { seed: SEED + 1, numRuns: 300 });
});
test('Q compatibility record schema rejects missing provenance and invalid freshness metadata', () => {
    const valid = {
        id: 'fixture-fact',
        family: 'linux',
        table: 'linux-fixtures',
        fact: 'A bounded test fact.',
        source: 'test fixture',
        license: 'MIT',
        retrievedAt: '2026-01-01',
        scope: 'linux-test-target',
        confidence: 0.5,
        staleness: { status: 'current', ageDays: 100, thresholdDays: 365 },
        contradictionRefs: [],
    };
    assert.equal(validateCompatibilityKnowledgeRecord(valid, '2026-04-11').ok, true);
    assert.equal(validateCompatibilityKnowledgeRecord({ ...valid, source: '' }, '2026-04-11').ok, false);
    assert.equal(validateCompatibilityKnowledgeRecord({ ...valid, confidence: 2 }, '2026-04-11').ok, false);
    assert.equal(validateCompatibilityKnowledgeRecord({
        ...valid, staleness: { status: 'stale', ageDays: 100, thresholdDays: 365 },
    }, '2026-04-11').ok, false);
    assert.equal(validateCompatibilityKnowledgeRecord({
        ...valid, contradictionRefs: ['same', 'same'],
    }, '2026-04-11').ok, false);
});
