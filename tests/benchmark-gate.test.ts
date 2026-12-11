import assert from 'node:assert/strict';
import test from 'node:test';
import { checkCommandGate, checkExpectedFileGate, checkPathWithinRoot, operatingMode } from '../dist/benchmark-gate.js';
const root = '/workspace/tests/reverse/grounding-corpus';
const env = {
    REVERSE_MODE: 'CONTROLLED_EXECUTION',
    REVERSE_COMMAND_ALLOWLIST: 'node',
    REVERSE_CWD_ROOT: root
};
test('controlled command gate requires explicit mode and exact allowlist', () => {
    assert.equal(operatingMode(env), 'CONTROLLED_EXECUTION');
    assert.equal(checkCommandGate({ command: 'node', cwd: root }, env), null);
    assert.match(checkCommandGate({ command: 'bash', cwd: root }, env) ?? '', /not on REVERSE_COMMAND_ALLOWLIST/);
    assert.match(checkCommandGate({ command: 'node', cwd: '/workspace/outside' }, env) ?? '', /outside REVERSE_CWD_ROOT/);
    assert.match(checkCommandGate({ command: 'node', cwd: root }, {}) ?? '', /disabled/);
});
test('controlled paths and expected files stay inside the corpus root', () => {
    assert.equal(checkPathWithinRoot(root, env, 'Working directory'), null);
    assert.equal(checkExpectedFileGate(root + '/expected.json', env), null);
    assert.match(checkExpectedFileGate('/workspace/outside/expected.json', env) ?? '', /outside REVERSE_CWD_ROOT/);
    assert.match(checkExpectedFileGate(root + '/expected.json', {}) ?? '', /needs REVERSE_CWD_ROOT/);
});
