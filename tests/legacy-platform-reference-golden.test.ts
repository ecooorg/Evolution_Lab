import assert from 'node:assert/strict';
import test from 'node:test';
import { readFile } from 'node:fs/promises';
import { runLegacyReferenceTrials } from '../dist/legacy-reference-trials.js';
import { runLegacyLinuxReferenceTrials } from '../dist/legacy-linux-reference-trials.js';
import { runLegacyMacReferenceTrials } from '../dist/legacy-mac-reference-trials.js';
import { runAndroidReferenceTrials } from '../dist/legacy-android-reference-trials.js';
const golden = JSON.parse(await readFile(new URL('../tests/legacy-platform-reference-golden.json', import.meta.url), 'utf8'));
test('M-P platform reference trials match the manual golden-result matrix', async () => {
    const reports = {
        windows: await runLegacyReferenceTrials(),
        linux: await runLegacyLinuxReferenceTrials(),
        mac: await runLegacyMacReferenceTrials(),
        android: await runAndroidReferenceTrials()
    };
    for (const [family, expected] of Object.entries(golden.families) as [
        string,
        any
    ][]) {
        const report: any = reports[family as keyof typeof reports];
        assert.ok(report, `missing reference report for ${family}`);
        assert.equal(report.ok, true, `${family}: ${JSON.stringify(report.trials)}`);
        assert.deepEqual(report.trials.map((trial: any) => trial.id), expected.trialIds, family);
        if (family === 'android') {
            assert.ok(report.trials.every((trial: any) => trial.ok && trial.level === expected.level), family);
        }
        else {
            assert.deepEqual(report.trials.map((trial: any) => trial.status), expected.trialStatuses, family);
            assert.equal(report.preservation.level, expected.preservationLevel, family);
        }
        assert.ok(report.limitations.length > 0, `${family} must retain its L0/oracle limitations`);
    }
});
