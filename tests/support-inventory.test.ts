import test from 'node:test';
import assert from 'node:assert/strict';
import { buildSupportInventory } from '../dist/support-inventory.js';
test('support inventory distinguishes built-ins, unavailable providers and unverified hosts', () => {
    const report = buildSupportInventory({
        platform: 'linux',
        arch: 'x64',
        providers: [
            { name: 'builtin-native-header', state: 'implemented', capabilities: ['PE/ELF headers'] },
            { name: 'optional-ghidra', state: 'unavailable', capabilities: ['disassembly'] },
            { name: 'future-adapter', state: 'extension-point', capabilities: [] },
            { name: 'unprobed-adapter', state: 'registered', capabilities: ['not yet probed'] },
        ],
    });
    assert.equal(report.schemaVersion, '1.0');
    assert.equal(report.host.platform, 'linux');
    assert.equal(report.hostPlatforms.find(item => item.platform === 'linux')?.status, 'current_host');
    assert.ok(report.hostPlatforms.filter(item => item.platform !== 'linux').every(item => item.status === 'not_verified'));
    assert.equal(report.providers.find(item => item.name === 'builtin-native-header')?.availability, 'built_in');
    assert.equal(report.providers.find(item => item.name === 'optional-ghidra')?.availability, 'unavailable');
    assert.equal(report.providers.find(item => item.name === 'future-adapter')?.availability, 'extension_point');
    assert.equal(report.providers.find(item => item.name === 'unprobed-adapter')?.availability, 'not_probed');
    assert.ok(report.targetFamilies.every(item => item.executionOracle === 'not_verified'));
    assert.ok(report.hardeningFlags.every(item => item.runtimeEnforcementVerified === false));
    assert.ok(report.hardeningFlags.some(item => item.status === 'not_implemented'));
    assert.ok(report.hardeningFlags.some(item => item.status === 'presence_only'));
    assert.ok(report.limitations.some(item => item.includes('not verified')));
});
test('support inventory explicitly marks an unknown host platform unsupported', () => {
    const report = buildSupportInventory({ platform: 'freebsd', arch: 'x64', providers: [] });
    assert.equal(report.hostPlatforms.find(item => item.platform === 'freebsd')?.status, 'unsupported');
});
