import assert from 'node:assert/strict';
import test from 'node:test';
import { analyzeKnowledgeContradictions, buildUnifiedReport, type KnowledgeFact } from '../dist/unified-compatibility.js';
function fact(id: string, family: KnowledgeFact['family'], claimValue?: string, scopeKey = 'target-a'): KnowledgeFact {
    return {
        id,
        family,
        fact: 'synthetic compatibility assertion',
        source: 'test fixture',
        license: 'test',
        retrievedAt: '2026-12-09',
        scope: 'test target',
        confidence: 0.8,
        ...(claimValue ? { claimKey: 'abi', scopeKey, claimValue } : {}),
    };
}
test('structured compatibility contradictions are advisory and never choose a winner', () => {
    const report = analyzeKnowledgeContradictions([
        fact('win-x64', 'windows', 'x64'),
        fact('linux-arm', 'linux', 'arm64'),
        fact('win-x64-copy', 'windows', 'x64'),
    ]);
    assert.equal(report.status, 'advisory');
    assert.equal(report.contradictions.length, 1);
    assert.equal(report.contradictions[0].claimKey, 'abi');
    assert.equal(report.contradictions[0].scopeKey, 'target-a');
    assert.deepEqual(report.contradictions[0].factIds, ['linux-arm', 'win-x64', 'win-x64-copy']);
    assert.deepEqual(report.contradictions[0].values.map(value => value.value), ['arm64', 'x64']);
    assert.equal('winner' in report.contradictions[0], false);
});
test('same claim values and distinct scopes are not reported as contradictions', () => {
    const report = analyzeKnowledgeContradictions([
        fact('a', 'windows', 'x64', 'target-a'),
        fact('b', 'linux', 'x64', 'target-a'),
        fact('c', 'mac', 'arm64', 'target-b'),
    ]);
    assert.equal(report.contradictions.length, 0);
});
test('built-in knowledge facts use structured scopes and remain non-contradictory', () => {
    const report = analyzeKnowledgeContradictions();
    assert.equal(report.status, 'advisory');
    assert.equal(report.examinedFacts, 4);
    assert.equal(report.unstructuredFacts, 0);
    assert.equal(report.contradictions.length, 0);
    const unstructured = analyzeKnowledgeContradictions([fact('prose-only', 'windows')]);
    assert.equal(unstructured.unstructuredFacts, 1);
    assert.ok(report.limitations.some(item => item.includes('prose is not interpreted')));
});
test('contradiction analysis rejects duplicate IDs and invalid confidence', () => {
    const duplicate = fact('same', 'windows', 'x64');
    assert.throws(() => analyzeKnowledgeContradictions([duplicate, duplicate]), /duplicate/);
    assert.throws(() => analyzeKnowledgeContradictions([{ ...duplicate, id: 'bad', confidence: 2 }]), /confidence/);
});
test('unified compatibility report fails closed without authorization or field provenance', () => {
    const authorization = {
        basis: 'open_source' as const,
        licenseOrConsentReference: 'test-license',
        declaredBy: 'unified-compatibility.test',
        declaredAt: '2026-12-01T00:00:00.000Z',
    };
    const profile: any = {
        schemaVersion: '1.0',
        osAndEra: { value: { family: 'Windows', era: 'legacy' }, evidence: ['PE header'], confidence: 0.8 },
        cpu: { value: 'x86', evidence: ['machine field'], confidence: 0.8 },
        bitness: { value: 32, evidence: ['optional header'], confidence: 0.8 },
        abi: { value: null, evidence: [], confidence: 0.2 },
        toolchainRuntimeFramework: { value: [], evidence: [], confidence: 0.2 },
        installer: { value: null, evidence: [], confidence: 0 },
        dependencies: { value: [], evidence: [], confidence: 0.2 },
    };
    assert.throws(() => buildUnifiedReport({ authorization: null as any, profile }), /authorization/i);
    assert.throws(() => buildUnifiedReport({
        authorization,
        profile: { ...profile, cpu: { ...profile.cpu, evidence: [] } },
    }), /compatibility_profile_provenance_missing:cpu/);
    assert.throws(() => buildUnifiedReport({
        authorization,
        profile: { ...profile, bitness: { ...profile.bitness, confidence: 1.5 } },
    }), /compatibility_profile_confidence_invalid:bitness/);
    const report = buildUnifiedReport({ authorization, profile });
    assert.deepEqual(report.authorization, authorization);
});
