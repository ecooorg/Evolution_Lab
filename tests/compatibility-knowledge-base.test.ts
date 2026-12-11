import test from 'node:test';
import assert from 'node:assert/strict';
import { buildCompatibilityKnowledgeBase, allSourcedCompatibilityTables } from '../dist/compatibility-knowledge-base.js';
import { validateCompatibilityKnowledgeRecord } from '../dist/compatibility-knowledge-base.js';
test('compatibility knowledge base includes sourced tables from all four platform families', () => {
    const report = buildCompatibilityKnowledgeBase();
    assert.equal(report.schemaVersion, '1.0');
    assert.deepEqual(Object.keys(report.familyCounts).sort(), ['android', 'linux', 'mac', 'windows']);
    assert.ok(report.tableCount >= 8);
    assert.ok(report.entryCount >= 20);
    assert.equal(allSourcedCompatibilityTables().length, report.tableCount);
    assert.deepEqual(report.validationErrors, []);
    assert.ok(report.records.every(item => item.id && item.fact && item.source && item.license && item.retrievedAt
        && item.scope && item.confidence >= 0 && item.confidence <= 1
        && ['current', 'stale', 'unknown'].includes(item.staleness.status)
        && Array.isArray(item.contradictionRefs)));
    assert.ok(report.records.every(item => validateCompatibilityKnowledgeRecord(item, new Date().toISOString().slice(0, 10)).ok));
});
test('compatibility contradictions are based on explicit structured claims', () => {
    const report = buildCompatibilityKnowledgeBase();
    assert.ok(report.structuredClaims.every(item => typeof item.claimKey === 'string'
        && typeof item.scopeKey === 'string'
        && typeof item.claimValue === 'string'));
    assert.ok(Array.isArray(report.contradictions.contradictions));
    assert.ok(report.limitations.some(item => item.includes('prose is never interpreted')));
});
test('compatibility knowledge staleness and contradiction references are deterministic for an explicit date', () => {
    const recent = buildCompatibilityKnowledgeBase({ asOf: '2026-12-10' });
    const future = buildCompatibilityKnowledgeBase({ asOf: '2028-12-10' });
    assert.equal(recent.validationErrors.length, 0, recent.validationErrors.join('; '));
    assert.equal(future.validationErrors.length, 0, future.validationErrors.join('; '));
    assert.ok(recent.records.every(item => item.staleness.status === 'current'));
    assert.ok(future.records.every(item => item.staleness.status === 'stale'));
    assert.throws(() => buildCompatibilityKnowledgeBase({ asOf: '2026-99-99' }), /as_of_invalid/);
});
test('compatibility record validator requires source, license, valid dates, scope and bounded confidence', () => {
    const valid = {
        id: 'record-1', family: 'linux', table: 'linux-table',
        fact: 'fixture fact', source: 'fixture source', license: 'MIT',
        retrievedAt: '2026-01-01', scope: 'linux-test', confidence: 0.5,
        staleness: { status: 'current', ageDays: 100, thresholdDays: 365 },
        contradictionRefs: [],
    };
    assert.equal(validateCompatibilityKnowledgeRecord(valid, '2026-04-11').ok, true);
    for (const patch of [
        { source: '' }, { license: '' }, { retrievedAt: '2026-99-99' },
        { retrievedAt: '2026-04-12' }, { scope: '' }, { confidence: 1.01 },
        { contradictionRefs: ['record-1'] }, { contradictionRefs: ['other', 'other'] },
    ]) {
        assert.equal(validateCompatibilityKnowledgeRecord({ ...valid, ...patch }, '2026-04-11').ok, false);
    }
});
