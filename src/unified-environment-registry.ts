/**
 * Read-only, privacy-preserving snapshot of registered compatibility runtimes.
 * Binary paths and operator-supplied image references are hashed, never emitted.
 */
import { createHash } from 'node:crypto';
import { bootstrapExecutionEnvironments } from './execution-environment.js';
import { listExecutionEnvironments } from './execution-environment.js';
import type { EngineKind } from './execution-environment.js';
import type { ExecutionEnvironment } from './execution-environment.js';
import type { UnifiedFamily } from './unified-compatibility.js';
export type EnvironmentAvailability = 'available' | 'unavailable' | 'probe_failed';
export interface EnvironmentRegistryEntry {
    id: string;
    name: string;
    family: UnifiedFamily;
    engine: EngineKind;
    availability: EnvironmentAvailability;
    fingerprint: {
        version: string | null;
        binaryPresent: boolean;
        binaryPathDigest: string | null;
        imageReferenceDigests: string[];
        digest: string;
    };
}
export interface EnvironmentRegistryReport {
    schemaVersion: '1.0';
    status: 'completed';
    entries: EnvironmentRegistryEntry[];
    registryDigest: string;
    summary: {
        total: number;
        available: number;
        unavailable: number;
        probeFailed: number;
    };
    limitations: string[];
}
function sha256(value: string): string {
    return createHash('sha256').update(value, 'utf8').digest('hex');
}
function familyForEngine(engine: EngineKind): UnifiedFamily {
    if (engine === 'wine' || engine === 'dosbox')
        return 'windows';
    if (engine === 'qemu-user' || engine === 'chroot' || engine === 'oss-shim')
        return 'linux';
    if (engine === 'basiliskii' || engine === 'minivmac' || engine === 'sheepshaver' || engine === 'qemu-ppc')
        return 'mac';
    if (engine === 'adb' || engine === 'emulator')
        return 'android';
    return 'unknown';
}
async function inspectEnvironment(env: ExecutionEnvironment): Promise<EnvironmentRegistryEntry> {
    try {
        const available = await env.available();
        const raw = await env.fingerprint();
        const binaryPathDigest = raw.binary ? sha256(raw.binary) : null;
        const imageReferenceDigests = (raw.imageHashes ?? []).map(sha256).sort();
        const normalized = {
            version: raw.version ?? null,
            binaryPresent: Boolean(raw.binary),
            binaryPathDigest,
            imageReferenceDigests,
        };
        return {
            id: env.name,
            name: env.name,
            family: familyForEngine(env.kind),
            engine: env.kind,
            availability: available ? 'available' : 'unavailable',
            fingerprint: { ...normalized, digest: sha256(JSON.stringify(normalized)) },
        };
    }
    catch {
        const normalized = {
            version: null,
            binaryPresent: false,
            binaryPathDigest: null,
            imageReferenceDigests: [],
        };
        return {
            id: env.name,
            name: env.name,
            family: familyForEngine(env.kind),
            engine: env.kind,
            availability: 'probe_failed',
            fingerprint: { ...normalized, digest: sha256(JSON.stringify(normalized)) },
        };
    }
}
/**
 * Inventory installed compatibility adapters without running target programs.
 * An injected list is useful for deterministic tests and controlled callers.
 */
export async function collectEnvironmentRegistry(environments?: readonly ExecutionEnvironment[]): Promise<EnvironmentRegistryReport> {
    let selected = environments;
    if (!selected) {
        bootstrapExecutionEnvironments();
        selected = listExecutionEnvironments();
    }
    const entries = await Promise.all(selected.map(inspectEnvironment));
    entries.sort((left, right) => left.id.localeCompare(right.id));
    const ids = new Set<string>();
    for (const entry of entries) {
        if (ids.has(entry.id))
            throw new TypeError('environment_registry_duplicate_id');
        ids.add(entry.id);
    }
    const registryDigest = sha256(JSON.stringify(entries));
    const available = entries.filter(entry => entry.availability === 'available').length;
    const unavailable = entries.filter(entry => entry.availability === 'unavailable').length;
    const probeFailed = entries.filter(entry => entry.availability === 'probe_failed').length;
    return {
        schemaVersion: '1.0',
        status: 'completed',
        entries,
        registryDigest,
        summary: { total: entries.length, available, unavailable, probeFailed },
        limitations: [
            'Registry collection is a read-only availability probe; it does not execute target binaries.',
            'Binary paths and image references are represented by SHA-256 digests and are not disclosed.',
            'A detected engine does not prove that a particular target is compatible.',
            'Unavailable engines remain unsupported; no emulator or image is simulated.',
        ],
    };
}
