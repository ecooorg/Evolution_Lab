import assert from 'node:assert/strict';
import test from 'node:test';
import { collectEnvironmentRegistry } from '../dist/unified-environment-registry.js';
import type { ExecutionEnvironment } from '../dist/execution-environment.js';
function fakeEnvironment(input: {
    name: string;
    kind: 'wine' | 'qemu' | 'adb';
    binary: string | null;
    available: boolean;
    fail?: boolean;
}) {
    let executions = 0;
    const environment = {
        name: input.name,
        kind: input.kind,
        async available() {
            if (input.fail)
                throw new Error('probe failed');
            return input.available;
        },
        async detail() {
            return 'private path should not be returned';
        },
        async fingerprint() {
            return {
                engine: input.kind,
                binary: input.binary,
                version: 'test-version',
                imageHashes: ['rootfs-path:/private/operator/image'],
            };
        },
        async run() {
            executions++;
            throw new Error('registry must not execute targets');
        },
        executions: () => executions,
    };
    return environment as unknown as ExecutionEnvironment & {
        executions: () => number;
    };
}
test('environment registry is sorted, deterministic and redacts host paths', async () => {
    const wine = fakeEnvironment({
        name: 'wine', kind: 'wine', binary: '/usr/local/bin/wine', available: true,
    });
    const adb = fakeEnvironment({
        name: 'adb', kind: 'adb', binary: null, available: false,
    });
    const first = await collectEnvironmentRegistry([wine, adb]);
    const second = await collectEnvironmentRegistry([adb, wine]);
    assert.deepEqual(first.entries.map(entry => entry.id), ['adb', 'wine']);
    assert.equal(first.registryDigest, second.registryDigest);
    assert.equal(first.summary.available, 1);
    assert.equal(first.summary.unavailable, 1);
    assert.equal(first.entries.find(entry => entry.name === 'wine')?.family, 'windows');
    assert.equal(first.entries.find(entry => entry.name === 'adb')?.family, 'android');
    const serialized = JSON.stringify(first);
    assert.equal(serialized.includes('/usr/local/bin/wine'), false);
    assert.equal(serialized.includes('/private/operator/image'), false);
    assert.equal(wine.executions(), 0);
    assert.equal(adb.executions(), 0);
});
test('environment registry marks failed probes and rejects duplicate IDs', async () => {
    const failed = fakeEnvironment({
        name: 'qemu', kind: 'qemu', binary: null, available: false, fail: true,
    });
    const report = await collectEnvironmentRegistry([failed]);
    assert.equal(report.entries[0].availability, 'probe_failed');
    assert.equal(report.summary.probeFailed, 1);
    await assert.rejects(() => collectEnvironmentRegistry([failed, failed]), /duplicate_id/);
});
