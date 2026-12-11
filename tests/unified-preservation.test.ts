import assert from 'node:assert/strict';
import test from 'node:test';
import { buildUnifiedPreservationReport } from '../dist/unified-compatibility.js';
import type { ReplayComparison } from '../dist/behavior-capture.js';
const authorization = {
    basis: 'open_source' as const,
    licenseOrConsentReference: 'test-license',
    declaredBy: 'unified-preservation.test',
    declaredAt: '2026-12-09T00:00:00.000Z',
};
const oracle = {
    description: 'independent reference fixture',
    provenance: 'lawful test fixture',
    available: true,
};
function comparison(scenarioId: string): ReplayComparison {
    return {
        scenarioId,
        captureAuthorization: authorization,
        replayAuthorization: authorization,
        equal: true,
        differences: [],
        limitations: [],
        expected: {
            exitCode: 0, signal: null, stdout: 'ok', stderr: '',
            outputFiles: {}, durationMs: 1, limitations: [],
        },
        actual: {
            exitCode: 0, signal: null, stdout: 'ok', stderr: '',
            outputFiles: {}, durationMs: 1, limitations: [],
        },
    };
}
const families = ['windows', 'linux', 'mac', 'android'] as const;
function fullCoverage() {
    return families.map(family => ({
        family,
        oracle,
        comparisons: [comparison(family + '-a'), comparison(family + '-b')],
        expectedScenarioCount: 2,
        environments: [family + '-reference'],
    }));
}
test('unified preservation reaches L3 only when all four families have oracle-backed coverage', () => {
    const report = buildUnifiedPreservationReport({
        authorization,
        families: fullCoverage(),
    });
    assert.equal(report.level, 'L3');
    assert.equal(report.coverage.familiesTotal, 4);
    assert.equal(report.coverage.familiesAssessed, 4);
    assert.equal(report.coverage.scenarioCount, 8);
    assert.equal(report.coverage.scenariosEqual, 8);
    assert.deepEqual(report.coverage.environments, ['android-reference', 'linux-reference', 'mac-reference', 'windows-reference']);
});
test('missing family or unavailable oracle caps unified preservation at L0', () => {
    const missing = buildUnifiedPreservationReport({
        authorization,
        families: fullCoverage().filter(item => item.family !== 'android'),
    });
    assert.equal(missing.level, 'L0');
    assert.equal(missing.familyReports.find(item => item.family === 'android')?.assessed, false);
    const noOracle = fullCoverage();
    noOracle[2] = { ...noOracle[2], oracle: { ...oracle, available: false } };
    const unavailable = buildUnifiedPreservationReport({ authorization, families: noOracle });
    assert.equal(unavailable.level, 'L0');
    assert.equal(unavailable.familyReports.find(item => item.family === 'mac')?.level, 'L0');
});
test('unified preservation uses the weakest assessed family level', () => {
    const inputs = fullCoverage();
    inputs[0] = { ...inputs[0], comparisons: [comparison('windows-one')] };
    const report = buildUnifiedPreservationReport({ authorization, families: inputs });
    assert.equal(report.level, 'L2');
});
test('unified preservation rejects duplicate family rows and missing authorization', () => {
    const row = fullCoverage()[0];
    assert.throws(() => buildUnifiedPreservationReport({ authorization, families: [row, row] }), /family_duplicate/);
    assert.throws(() => buildUnifiedPreservationReport({ authorization: null as never, families: fullCoverage() }), /authorization/i);
});
test('unified L3 requires an explicit complete scenario scope', () => {
    const undeclared = fullCoverage().map(item => ({
        family: item.family,
        oracle: item.oracle,
        comparisons: item.comparisons,
        environments: item.environments,
    }));
    const report = buildUnifiedPreservationReport({ authorization, families: undeclared });
    assert.equal(report.level, 'L2');
    assert.ok(report.familyReports.every(item => item.level === 'L2'));
    const incomplete = fullCoverage();
    incomplete[1] = { ...incomplete[1], expectedScenarioCount: 3 };
    const partial = buildUnifiedPreservationReport({ authorization, families: incomplete });
    assert.equal(partial.level, 'L2');
    assert.ok(partial.familyReports.find(item => item.family === 'linux')?.report?.residualRisk.some(item => item.includes('2/3')));
});
