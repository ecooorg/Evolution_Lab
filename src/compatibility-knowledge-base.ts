/** Complete built-in sourced compatibility knowledge across Windows/Linux/Mac/Android. */
import type { SourcedDataTable } from './legacy-types.js';
import { isValidIsoDate, validateSourcedDataTable } from './legacy-tables.js';
import { allBuiltinCompatTables } from './legacy-compat-tables.js';
import { allLinuxCompatTables } from './legacy-linux-tables.js';
import { allBuiltinMacCompatTables } from './legacy-mac-tables.js';
import { allAndroidCompatTables } from './legacy-android-tables.js';
import { analyzeKnowledgeContradictions, listKnowledgeFacts, type KnowledgeFact } from './unified-compatibility.js';
export type CompatibilityFamily = 'windows' | 'linux' | 'mac' | 'android';
export interface CompatibilityKnowledgeRecord {
    id: string;
    family: CompatibilityFamily;
    table: string;
    fact: string;
    source: string;
    license: string;
    retrievedAt: string;
    scope: string;
    confidence: number;
    staleness: {
        status: 'current' | 'stale' | 'unknown';
        ageDays: number | null;
        thresholdDays: number;
    };
    contradictionRefs: string[];
    contentHash?: string;
    signature?: string;
    data?: Record<string, unknown>;
}
export interface CompatibilityKnowledgeBaseReport {
    schemaVersion: '1.0';
    tableCount: number;
    entryCount: number;
    familyCounts: Record<CompatibilityFamily, number>;
    tables: Array<{
        family: CompatibilityFamily;
        name: string;
        tableVersion: string;
    }>;
    records: CompatibilityKnowledgeRecord[];
    structuredClaims: KnowledgeFact[];
    contradictions: ReturnType<typeof analyzeKnowledgeContradictions>;
    validationErrors: string[];
    limitations: string[];
}
/** Return every built-in sourced table in stable platform/table order. */
export function allSourcedCompatibilityTables(): Array<{
    family: CompatibilityFamily;
    table: SourcedDataTable;
}> {
    return [
        ...allBuiltinCompatTables().map(table => ({ family: 'windows' as const, table })),
        ...allLinuxCompatTables().map(table => ({ family: 'linux' as const, table })),
        ...allBuiltinMacCompatTables().map(table => ({ family: 'mac' as const, table })),
        ...allAndroidCompatTables().map(table => ({ family: 'android' as const, table })),
    ];
}
export const COMPATIBILITY_KNOWLEDGE_STALE_AFTER_DAYS = 365;
export interface CompatibilityKnowledgeRecordValidation {
    ok: boolean;
    errors: string[];
}
function ageInDays(retrievedAt: string, asOf: string): number | null {
    if (!isValidIsoDate(retrievedAt) || !isValidIsoDate(asOf))
        return null;
    return Math.floor((Date.parse(`${asOf}T00:00:00.000Z`) - Date.parse(`${retrievedAt}T00:00:00.000Z`)) / 86400000);
}
export function validateCompatibilityKnowledgeRecord(value: unknown, asOf?: string): CompatibilityKnowledgeRecordValidation {
    const errors: string[] = [];
    const referenceDate = asOf ?? new Date().toISOString().slice(0, 10);
    if (!isValidIsoDate(referenceDate))
        return { ok: false, errors: ['asOf must be a real YYYY-MM-DD date'] };
    if (!value || typeof value !== 'object' || Array.isArray(value))
        return { ok: false, errors: ['record must be an object'] };
    const record = value as Record<string, unknown>;
    for (const key of ['id', 'table', 'fact', 'source', 'license', 'scope']) {
        if (typeof record[key] !== 'string' || !record[key].trim() || record[key].length > 8192)
            errors.push(`record.${key} must be a non-empty string of at most 8192 characters`);
    }
    if (typeof record.id === 'string' && !/^[a-z0-9][a-z0-9_.-]{0,127}$/i.test(record.id))
        errors.push('record.id is not a valid knowledge ID');
    if (!['windows', 'linux', 'mac', 'android'].includes(String(record.family)))
        errors.push('record.family is invalid');
    if (!isValidIsoDate(record.retrievedAt))
        errors.push('record.retrievedAt must be a real YYYY-MM-DD date');
    else if (record.retrievedAt > referenceDate)
        errors.push('record.retrievedAt cannot be after asOf');
    if (typeof record.confidence !== 'number' || !Number.isFinite(record.confidence)
        || record.confidence < 0 || record.confidence > 1)
        errors.push('record.confidence must be between 0 and 1');
    const staleness = record.staleness;
    if (!staleness || typeof staleness !== 'object' || Array.isArray(staleness)) {
        errors.push('record.staleness must be an object');
    }
    else {
        const state = staleness as Record<string, unknown>;
        const age = ageInDays(String(record.retrievedAt ?? ''), referenceDate);
        const expectedStatus = age === null ? 'unknown'
            : age > COMPATIBILITY_KNOWLEDGE_STALE_AFTER_DAYS ? 'stale' : 'current';
        if (state.status !== expectedStatus)
            errors.push('record.staleness.status does not match retrieval age');
        if (state.ageDays !== age)
            errors.push('record.staleness.ageDays does not match retrieval age');
        if (state.thresholdDays !== COMPATIBILITY_KNOWLEDGE_STALE_AFTER_DAYS)
            errors.push('record.staleness.thresholdDays is invalid');
    }
    if (!Array.isArray(record.contradictionRefs)
        || record.contradictionRefs.some(ref => typeof ref !== 'string' || !/^[a-z0-9][a-z0-9_.-]{0,127}$/i.test(ref) || ref === record.id)
        || new Set(record.contradictionRefs).size !== record.contradictionRefs.length)
        errors.push('record.contradictionRefs must be unique non-empty IDs');
    return { ok: errors.length === 0, errors };
}
/**
 * Build a deterministic KB snapshot. Only explicitly structured claim keys are
 * compared for contradictions; prose is retained as source material, never parsed.
 */
export function buildCompatibilityKnowledgeBase(options: {
    asOf?: string;
} = {}): CompatibilityKnowledgeBaseReport {
    const asOf = options.asOf ?? new Date().toISOString().slice(0, 10);
    if (!isValidIsoDate(asOf))
        throw new TypeError('compatibility_knowledge_as_of_invalid');
    const sourced = allSourcedCompatibilityTables();
    const validationErrors: string[] = [];
    const ids = new Set<string>();
    const familyCounts: Record<CompatibilityFamily, number> = {
        windows: 0, linux: 0, mac: 0, android: 0,
    };
    const structuredClaims = listKnowledgeFacts();
    const staged: Array<{
        family: CompatibilityFamily;
        table: SourcedDataTable;
        entry: SourcedDataTable['entries'][number];
    }> = [];
    for (const { family, table } of sourced) {
        const validation = validateSourcedDataTable(table);
        if (!validation.ok)
            validationErrors.push(`${family}/${table.name}: ${validation.errors.join('; ')}`);
        for (const entry of table.entries) {
            if (ids.has(entry.id))
                validationErrors.push(`duplicate_knowledge_id:${entry.id}`);
            ids.add(entry.id);
            familyCounts[family]++;
            staged.push({ family, table, entry });
            const data = entry.data;
            if (data && typeof data.claimKey === 'string'
                && typeof data.scopeKey === 'string'
                && typeof data.claimValue === 'string') {
                structuredClaims.push({
                    id: entry.id, family, fact: entry.fact, source: entry.source,
                    license: entry.license, retrievedAt: entry.retrievedAt,
                    scope: typeof entry.scope === 'string' ? entry.scope : table.name,
                    confidence: typeof entry.confidence === 'number' ? entry.confidence
                        : typeof data.confidence === 'number' ? data.confidence : 0.5,
                    claimKey: data.claimKey, scopeKey: data.scopeKey, claimValue: data.claimValue,
                });
            }
        }
    }
    const contradictions = analyzeKnowledgeContradictions(structuredClaims);
    const refsById = new Map<string, Set<string>>();
    for (const contradiction of contradictions.contradictions) {
        for (const id of contradiction.factIds) {
            const refs = refsById.get(id) ?? new Set<string>();
            for (const other of contradiction.factIds)
                if (other !== id)
                    refs.add(other);
            refsById.set(id, refs);
        }
    }
    for (const { entry } of staged) {
        for (const ref of entry.contradictionRefs ?? []) {
            if (!ids.has(ref) || ref === entry.id)
                validationErrors.push(`invalid_contradiction_reference:${entry.id}:${ref}`);
        }
    }
    const records: CompatibilityKnowledgeRecord[] = staged.map(({ family, table, entry }) => {
        const ageDays = ageInDays(entry.retrievedAt, asOf);
        const record: CompatibilityKnowledgeRecord = {
            id: entry.id,
            family,
            table: table.name,
            fact: entry.fact,
            source: entry.source,
            license: entry.license,
            retrievedAt: entry.retrievedAt,
            scope: entry.scope ?? (typeof entry.data?.scopeKey === 'string' ? entry.data.scopeKey : table.name),
            confidence: entry.confidence ?? (typeof entry.data?.confidence === 'number' ? entry.data.confidence : 0.5),
            staleness: {
                status: ageDays === null ? 'unknown'
                    : ageDays > COMPATIBILITY_KNOWLEDGE_STALE_AFTER_DAYS ? 'stale' : 'current',
                ageDays,
                thresholdDays: COMPATIBILITY_KNOWLEDGE_STALE_AFTER_DAYS,
            },
            contradictionRefs: [...new Set([...(entry.contradictionRefs ?? []), ...(refsById.get(entry.id) ?? [])])].sort(),
            ...(entry.contentHash ? { contentHash: entry.contentHash } : {}),
            ...(entry.signature ? { signature: entry.signature } : {}),
            ...(entry.data ? { data: { ...entry.data } } : {}),
        };
        const validation = validateCompatibilityKnowledgeRecord(record, asOf);
        if (!validation.ok)
            validationErrors.push(`record/${record.id}: ${validation.errors.join('; ')}`);
        return record;
    });
    return {
        schemaVersion: '1.0',
        tableCount: sourced.length,
        entryCount: records.length,
        familyCounts,
        tables: sourced.map(({ family, table }) => ({
            family, name: table.name, tableVersion: table.tableVersion,
        })),
        records,
        structuredClaims,
        contradictions,
        validationErrors,
        limitations: [
            'Documentary compatibility facts are not proof that a runtime is installed or executable.',
            'Staleness is a deterministic 365-day metadata flag, not a claim that a source is invalid.',
            'Confidence defaults to 0.5 when a source table does not declare a calibrated value.',
            'Contradiction references link only explicit structured claims; prose is never interpreted.',
            'No license metadata is treated as legal approval or rights verification.',
            'Environment image provenance and real family-specific oracle trials remain separate acceptance work.',
        ],
    };
}
