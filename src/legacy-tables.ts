/**
 * Sourced, versioned data tables for compatibility and detection facts (Patch M step 1).
 * Format: one entry per fact with source, license, retrieval date; hashes and signatures only.
 */
import type { SourcedDataTable, TableValidationResult } from './legacy-types.js';
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;
export function isValidIsoDate(value: unknown): value is string {
    if (typeof value !== 'string' || !DATE_RE.test(value))
        return false;
    const date = new Date(value + 'T00:00:00.000Z');
    return !Number.isNaN(date.getTime()) && date.toISOString().slice(0, 10) === value;
}
const ID_RE = /^[a-z0-9][a-z0-9_.-]{0,127}$/i;
const MAX_TABLE_ENTRIES = 10000;
const MAX_METADATA_TEXT = 8192;
/**
 * Validate a sourced data table. Returns structured errors; never throws for bad input.
 * A failing fixture must produce ok: false (capability check requirement).
 */
export function validateSourcedDataTable(table: unknown): TableValidationResult {
    const errors: string[] = [];
    if (!table || typeof table !== 'object')
        return { ok: false, errors: ['table must be an object'] };
    const t = table as Record<string, unknown>;
    if (t.schemaVersion !== '1.0')
        errors.push('schemaVersion must be "1.0"');
    if (typeof t.name !== 'string' || !t.name.trim() || t.name.length > MAX_METADATA_TEXT)
        errors.push('name must be a non-empty string');
    if (typeof t.description !== 'string' || !t.description.trim() || t.description.length > MAX_METADATA_TEXT)
        errors.push('description must be a non-empty string');
    if (typeof t.tableVersion !== 'string' || !t.tableVersion.trim() || t.tableVersion.length > MAX_METADATA_TEXT)
        errors.push('tableVersion must be a non-empty string');
    if (!Array.isArray(t.entries))
        errors.push('entries must be an array');
    else {
        const ids = new Set<string>();
        if (t.entries.length > MAX_TABLE_ENTRIES)
            errors.push(`entries exceeds maximum of ${MAX_TABLE_ENTRIES}`);
        t.entries.slice(0, MAX_TABLE_ENTRIES).forEach((raw, i) => {
            const prefix = `entries[${i}]`;
            if (!raw || typeof raw !== 'object') {
                errors.push(`${prefix} must be an object`);
                return;
            }
            const e = raw as Record<string, unknown>;
            if (typeof e.id !== 'string' || !ID_RE.test(e.id))
                errors.push(`${prefix}.id must match ${ID_RE}`);
            else if (ids.has(e.id))
                errors.push(`${prefix}.id duplicate: ${e.id}`);
            else
                ids.add(e.id);
            if (typeof e.fact !== 'string' || !e.fact.trim() || e.fact.length > MAX_METADATA_TEXT)
                errors.push(`${prefix}.fact must be a non-empty string`);
            if (typeof e.source !== 'string' || !e.source.trim() || e.source.length > MAX_METADATA_TEXT)
                errors.push(`${prefix}.source must be a non-empty string`);
            if (typeof e.license !== 'string' || !e.license.trim() || e.license.length > MAX_METADATA_TEXT)
                errors.push(`${prefix}.license must be a non-empty string`);
            if (!isValidIsoDate(e.retrievedAt))
                errors.push(`${prefix}.retrievedAt must be YYYY-MM-DD`);
            if (e.scope !== undefined && (typeof e.scope !== 'string' || !e.scope.trim() || e.scope.length > MAX_METADATA_TEXT))
                errors.push(`${prefix}.scope must be a non-empty string when present`);
            if (e.confidence !== undefined && (typeof e.confidence !== 'number' || !Number.isFinite(e.confidence)
                || e.confidence < 0 || e.confidence > 1))
                errors.push(`${prefix}.confidence must be between 0 and 1 when present`);
            if (e.contradictionRefs !== undefined && (!Array.isArray(e.contradictionRefs)
                || e.contradictionRefs.some(ref => typeof ref !== 'string' || !ID_RE.test(ref))
                || new Set(e.contradictionRefs).size !== e.contradictionRefs.length))
                errors.push(`${prefix}.contradictionRefs must be unique knowledge IDs when present`);
            if (e.contentHash !== undefined && (typeof e.contentHash !== 'string' || !/^[0-9a-f]{64}$/i.test(e.contentHash)))
                errors.push(`${prefix}.contentHash must be a 64-char hex SHA-256 when present`);
            if (e.signature !== undefined && (typeof e.signature !== 'string' || e.signature.length > MAX_METADATA_TEXT))
                errors.push(`${prefix}.signature must be a string when present`);
            if (e.data !== undefined && (typeof e.data !== 'object' || e.data === null || Array.isArray(e.data)))
                errors.push(`${prefix}.data must be a plain object when present`);
        });
    }
    return { ok: errors.length === 0, errors };
}
/** Build a minimal valid table (for tests and as a template). */
export function exampleSourcedTable(): SourcedDataTable {
    return {
        schemaVersion: '1.0',
        name: 'windows-vb6-runtime',
        description: 'Facts about Visual Basic 6 runtime availability and common failure modes.',
        tableVersion: '2026-11-11',
        entries: [
            {
                id: 'msvbvm60-required',
                fact: 'VB6 executables typically require MSVBVM60.DLL at runtime.',
                source: 'Microsoft Visual Basic 6.0 documentation (public)',
                license: 'CC-BY-4.0-doc-excerpt',
                retrievedAt: '2026-11-11',
                signature: 'MSVBVM60.DLL'
            }
        ]
    };
}
/** Intentionally invalid table used as a failing fixture in capability checks. */
export function invalidSourcedTableFixture(): Record<string, unknown> {
    return {
        schemaVersion: '0.9',
        name: '',
        description: 'bad',
        tableVersion: '1',
        entries: [
            {
                id: 'Bad Id!',
                fact: '',
                source: '',
                license: '',
                retrievedAt: 'not-a-date',
                contentHash: 'too-short'
            }
        ]
    };
}
