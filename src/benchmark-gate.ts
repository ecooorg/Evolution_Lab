import path from 'node:path';
import { existsSync, realpathSync } from 'node:fs';
export type GateEnv = Record<string, string | undefined>;
/** Mode selected by the operator through REVERSE_MODE; anything unknown falls back to READ_ONLY. */
export function operatingMode(env: GateEnv = process.env): 'READ_ONLY' | 'OBSERVE' | 'CONTROLLED_EXECUTION' {
    const m = (env.REVERSE_MODE ?? '').toUpperCase();
    return m === 'CONTROLLED_EXECUTION' || m === 'OBSERVE' ? m : 'READ_ONLY';
}
const list = (v?: string) => (v ?? '').split(',').map(s => s.trim()).filter(Boolean);
const canonical = (value: string) => {
    const absolute = path.resolve(value);
    return existsSync(absolute) ? realpathSync(absolute) : absolute;
};
const inside = (root: string, dir: string) => {
    const r = path.relative(canonical(root), canonical(dir));
    return r === '' || (!r.startsWith('..') && !path.isAbsolute(r));
};
/**
 * Gate for MCP tools that run a command (AUDIT F-01). Returns an error message, or null when the call may proceed.
 * Needs REVERSE_MODE=CONTROLLED_EXECUTION and a command allowlist (REVERSE_COMMAND_ALLOWLIST: names or absolute paths,
 * separated by ","; "*" allows any command and must be chosen on purpose). REVERSE_CWD_ROOT, when set, confines cwd.
 */
export function checkCommandGate(spec: {
    command?: string;
    cwd?: string;
}, env: GateEnv = process.env): string | null {
    if (operatingMode(env) !== 'CONTROLLED_EXECUTION')
        return 'Command execution is disabled: the operator must start Reverse with REVERSE_MODE=CONTROLLED_EXECUTION '
            + 'and REVERSE_COMMAND_ALLOWLIST.';
    const allow = list(env.REVERSE_COMMAND_ALLOWLIST);
    if (!allow.length)
        return 'Command execution needs REVERSE_COMMAND_ALLOWLIST (command names or absolute paths; "*" to allow any).';
    const command = spec.command ?? '';
    if (!allow.includes('*') && !allow.some(a => (path.isAbsolute(a) ? path.resolve(a) === path.resolve(command) : a === command)))
        return `Command is not on REVERSE_COMMAND_ALLOWLIST: ${path.basename(command)}`;
    if (env.REVERSE_CWD_ROOT && !inside(env.REVERSE_CWD_ROOT, spec.cwd ?? process.cwd()))
        return 'cwd is outside REVERSE_CWD_ROOT.';
    return null;
}
/** Confine a file or directory to the explicitly configured controlled-execution root. */
export function checkPathWithinRoot(candidate: string, env: GateEnv = process.env, label = 'Path'): string | null {
    if (!env.REVERSE_CWD_ROOT)
        return label + ' access needs REVERSE_CWD_ROOT.';
    if (!candidate || !inside(env.REVERSE_CWD_ROOT, candidate))
        return label + ' is outside REVERSE_CWD_ROOT.';
    return null;
}
/** Expected-output files are data inputs and must be inside the same controlled corpus root. */
export function checkExpectedFileGate(expected: string, env: GateEnv = process.env): string | null {
    return checkPathWithinRoot(expected, env, 'Expected file');
}
