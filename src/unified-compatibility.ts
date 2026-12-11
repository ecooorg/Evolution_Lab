/**
 * Unified compatibility surface (Patch Q).
 * One report envelope across Windows / Linux / Mac / Android families.
 * Does not replace per-family analyzers; aggregates their Target Profiles.
 */
import type { LegacyAuthorization, TargetProfile, ProfileField } from './legacy-types.js';
import { assertAuthorizationPresent } from './legacy-gate.js';
import type { ReplayComparison } from './behavior-capture.js';
import { computePreservationLevel, type OracleSpec, type PreservationLevel, type PreservationReport } from './preservation-migration.js';
export type UnifiedFamily = 'windows' | 'linux' | 'mac' | 'android' | 'unknown';
export interface UnifiedProfileField<T> {
    family: UnifiedFamily;
    key: string;
    value: T;
    confidence: number;
    evidence: string[];
}
export interface UnifiedCompatibilityReport {
    authorization: LegacyAuthorization;
    family: UnifiedFamily;
    generation: 'legacy' | 'newer' | 'mixed' | 'unknown';
    /** Normalized OS / runtime era label when known. */
    eraLabel: string | null;
    fields: UnifiedProfileField<unknown>[];
    crossFamilyNotes: string[];
    limitations: string[];
    sourceProfiles: Array<{
        family: UnifiedFamily;
        present: boolean;
    }>;
}
export interface KnowledgeFact {
    id: string;
    family: UnifiedFamily;
    fact: string;
    source: string;
    license: string;
    retrievedAt: string;
    scope: string;
    confidence: number;
    /** Structured exclusive-property key; prose is never parsed for contradictions. */
    claimKey?: string;
    /** Canonical scope identifier in which claim values are mutually exclusive. */
    scopeKey?: string;
    /** Normalized asserted value for claimKey within scopeKey. */
    claimValue?: string;
}
/** In-tree knowledge facts (M–P tables summarized + Q newer-gen notes). */
const KNOWLEDGE: KnowledgeFact[] = [
    {
        id: 'win-pe-cfg',
        family: 'windows',
        fact: 'PE Control Flow Guard (CFG) is indicated by IMAGE_DLLCHARACTERISTICS_GUARD_CF (0x4000) when present.',
        source: 'PE/COFF specification / Windows mitigation docs',
        license: 'public-specification-summary',
        retrievedAt: '2026-11-13',
        scope: 'Windows 8+ PE binaries',
        confidence: 0.75,
        claimKey: 'mitigation.cfg',
        scopeKey: 'windows-8-plus-pe',
        claimValue: 'guard-cf-flag',
    },
    {
        id: 'linux-symbol-version',
        family: 'linux',
        fact: 'Older glibc binaries may require symbol versions not provided by a newer musl-only host.',
        source: 'glibc/musl compatibility practice',
        license: 'operator-knowledge-summary',
        retrievedAt: '2026-11-13',
        scope: 'Linux ELF DT_NEEDED / symbol versions',
        confidence: 0.65,
        claimKey: 'abi.symbol-versioning',
        scopeKey: 'linux-elf-glibc-musl',
        claimValue: 'glibc-versioned-symbols',
    },
    {
        id: 'mac-hardened-runtime',
        family: 'mac',
        fact: 'Hardened Runtime and notarization affect load of unsigned or legacy plug-ins on modern macOS.',
        source: 'Apple Platform Security documentation (summary)',
        license: 'public-documentation-summary',
        retrievedAt: '2026-11-13',
        scope: 'macOS 10.14+ signed apps',
        confidence: 0.7,
        claimKey: 'load-policy.hardened-runtime',
        scopeKey: 'macos-10.14-plus-signed-apps',
        claimValue: 'hardened-runtime-and-notarization',
    },
    {
        id: 'android-api23-runtime-perms',
        family: 'android',
        fact: 'Dangerous permissions are runtime-granted from API 23; install-time grant assumptions break on newer Android.',
        source: 'Android developer documentation (summary)',
        license: 'public-documentation-summary',
        retrievedAt: '2026-11-13',
        scope: 'Android API 23+',
        confidence: 0.8,
        claimKey: 'permission-grant-model',
        scopeKey: 'android-api-23-plus',
        claimValue: 'runtime-granted-dangerous-permissions',
    },
];
function fieldValue<T>(f: ProfileField<T> | undefined): T | null {
    if (!f)
        return null;
    return f.value ?? null;
}
export function detectFamilyFromProfile(profile: TargetProfile): UnifiedFamily {
    const family = profile.osAndEra?.value?.family?.toLowerCase?.() ?? '';
    if (family.includes('windows') || family.includes('dos'))
        return 'windows';
    if (family.includes('linux') || family.includes('unix'))
        return 'linux';
    if (family.includes('mac') || family.includes('darwin') || family.includes('classic'))
        return 'mac';
    if (family.includes('android'))
        return 'android';
    return 'unknown';
}
export function classifyGeneration(input: {
    family: UnifiedFamily;
    profile: TargetProfile;
    hints?: string[];
}): 'legacy' | 'newer' | 'mixed' | 'unknown' {
    const hints = (input.hints ?? []).join(' ').toLowerCase();
    const era = JSON.stringify(input.profile.osAndEra?.value ?? {}).toLowerCase();
    const blob = `${hints} ${era}`;
    const newerMarks = [
        'windows 10', 'windows 11', 'windows 8', 'net core', 'net 5', 'net 6', 'msix',
        'arm64', 'cfg', 'cet', 'glibc 2.3', 'systemd', 'wayland', 'flatpak', 'appimage',
        'hardened runtime', 'notar', 'rosetta', 'arm64e', 'api 23', 'api 24', 'api 26',
        'api 28', 'api 30', 'api 33', 'aab', 'app bundle', 'scoped storage',
    ];
    const legacyMarks = [
        'windows 95', 'windows 98', 'windows xp', 'windows 7', 'vb6', 'win16', 'ne ',
        'a.out', 'libc5', 'classic mac', 'carbon', 'dalvik', 'api 10', 'api 14', 'api 16',
        'armeabi ', 'ginger',
    ];
    const n = newerMarks.some(m => blob.includes(m));
    const l = legacyMarks.some(m => blob.includes(m));
    if (n && l)
        return 'mixed';
    if (n)
        return 'newer';
    if (l)
        return 'legacy';
    return 'unknown';
}
/** Build one unified report from a single-family Target Profile. */
export function buildUnifiedReport(input: {
    authorization: LegacyAuthorization;
    profile: TargetProfile;
    family?: UnifiedFamily;
    hints?: string[];
    extraEvidence?: string[];
}): UnifiedCompatibilityReport {
    assertAuthorizationPresent(input.authorization, 'build_unified_compatibility_report');
    const family = input.family ?? detectFamilyFromProfile(input.profile);
    const generation = classifyGeneration({ family, profile: input.profile, hints: input.hints });
    const fields: UnifiedProfileField<unknown>[] = [];
    // Reject unsupported confidence and evidence-free assertions before report serialization.
    // Preserve the evidence basis on every asserted compatibility field.
    const push = (key: string, value: unknown, confidence: number, evidence: string[]) => {
        if (!Number.isFinite(confidence) || confidence < 0 || confidence > 1)
            throw new TypeError(`compatibility_profile_confidence_invalid:${key}`);
        const sources = Array.isArray(evidence)
            ? evidence.filter(item => typeof item === 'string' && item.trim().length > 0)
            : [];
        const hasClaim = value !== null && value !== undefined
            && !(Array.isArray(value) && value.length === 0);
        if (hasClaim && sources.length === 0)
            throw new TypeError(`compatibility_profile_provenance_missing:${key}`);
        fields.push({ family, key, value, confidence, evidence: sources });
    };
    const os = fieldValue(input.profile.osAndEra);
    const osConf = input.profile.osAndEra?.confidence ?? 0.3;
    const osEv = input.profile.osAndEra?.evidence ?? [];
    push('osAndEra', os, osConf, osEv);
    const cpuVal = fieldValue(input.profile.cpu);
    const cpuConf = input.profile.cpu?.confidence ?? 0.3;
    const cpuEv = input.profile.cpu?.evidence ?? [];
    push('cpu', cpuVal, cpuConf, cpuEv);
    const bitVal = fieldValue(input.profile.bitness);
    const bitConf = input.profile.bitness?.confidence ?? 0.3;
    const bitEv = input.profile.bitness?.evidence ?? [];
    push('bitness', bitVal, bitConf, bitEv);
    const abiVal = fieldValue(input.profile.abi);
    const abiConf = input.profile.abi?.confidence ?? 0.2;
    const abiEv = input.profile.abi?.evidence ?? [];
    push('abi', abiVal, abiConf, abiEv);
    const tc = input.profile.toolchainRuntimeFramework;
    const tcVal = fieldValue(tc);
    const tcConf = tc?.confidence ?? 0.3;
    const tcEv = tc?.evidence ?? [];
    push('toolchain', tcVal, tcConf, tcEv);
    if (input.extraEvidence?.length)
        push('extraEvidence', input.extraEvidence.slice(0, 20), 0.5, input.extraEvidence.slice(0, 8));
    const eraLabel = os && typeof os === 'object' && os
        ? [(os as {
                family?: string;
            }).family, (os as {
                era?: string | null;
            }).era].filter(Boolean).join(' / ') || null
        : null;
    return {
        authorization: input.authorization,
        family,
        generation,
        eraLabel: eraLabel || null,
        fields,
        crossFamilyNotes: [
            'Unified report is an envelope over one family profile; multi-artifact merges are sequential operator steps.',
            'Confidence scores stay family-local; do not rank Windows vs Android confidence against each other.',
        ],
        limitations: [
            'Q unification does not re-run per-family parsers; feed an existing Target Profile.',
            'Newer-generation diagnosis depth is inventory-level unless a family analyzer already emitted the field.',
            'Cross-family contradiction detection is advisory only.',
        ],
        sourceProfiles: [
            { family: 'windows', present: family === 'windows' },
            { family: 'linux', present: family === 'linux' },
            { family: 'mac', present: family === 'mac' },
            { family: 'android', present: family === 'android' },
        ],
    };
}
export function queryKnowledgeBase(input: {
    family?: UnifiedFamily;
    text?: string;
}): {
    facts: KnowledgeFact[];
    limitations: string[];
} {
    const text = (input.text ?? '').toLowerCase();
    let facts = KNOWLEDGE.slice();
    if (input.family)
        facts = facts.filter(f => f.family === input.family);
    if (text)
        facts = facts.filter(f => f.fact.toLowerCase().includes(text) || f.id.includes(text) || f.scope.toLowerCase().includes(text));
    return {
        facts,
        limitations: [
            'In-tree knowledge base is a bounded summary store, not a full CVE/registry database.',
            'Each fact carries source and confidence; operator must treat summaries as non-normative.',
        ],
    };
}
export interface KnowledgeContradictionValue {
    value: string;
    factIds: string[];
    families: UnifiedFamily[];
}
export interface KnowledgeContradiction {
    claimKey: string;
    scopeKey: string;
    values: KnowledgeContradictionValue[];
    factIds: string[];
}
export interface KnowledgeContradictionReport {
    status: 'advisory';
    contradictions: KnowledgeContradiction[];
    examinedFacts: number;
    unstructuredFacts: number;
    limitations: string[];
}
interface ContradictionGroup {
    claimKey: string;
    scopeKey: string;
    values: Map<string, {
        factIds: Set<string>;
        families: Set<UnifiedFamily>;
    }>;
}
/**
 * Find conflicts only among explicitly structured, same-scope exclusive claims.
 * No natural-language inference or automatic winner selection is performed.
 */
export function analyzeKnowledgeContradictions(facts: KnowledgeFact[] = KNOWLEDGE): KnowledgeContradictionReport {
    if (!Array.isArray(facts))
        throw new TypeError('knowledge_facts_must_be_array');
    const groups = new Map<string, ContradictionGroup>();
    let unstructuredFacts = 0;
    const ids = new Set<string>();
    for (const fact of facts) {
        if (!fact || typeof fact !== 'object' || typeof fact.id !== 'string' || !fact.id.trim())
            throw new TypeError('knowledge_fact_id_invalid');
        if (ids.has(fact.id))
            throw new TypeError('knowledge_fact_id_duplicate');
        ids.add(fact.id);
        if (!Number.isFinite(fact.confidence) || fact.confidence < 0 || fact.confidence > 1)
            throw new TypeError('knowledge_fact_confidence_invalid');
        const claimKey = typeof fact.claimKey === 'string' ? fact.claimKey.trim().toLowerCase() : '';
        const scopeKey = typeof fact.scopeKey === 'string' ? fact.scopeKey.trim().toLowerCase() : '';
        const claimValue = typeof fact.claimValue === 'string' ? fact.claimValue.trim().toLowerCase() : '';
        if (!claimKey || !scopeKey || !claimValue) {
            unstructuredFacts++;
            continue;
        }
        const groupKey = JSON.stringify([claimKey, scopeKey]);
        let group = groups.get(groupKey);
        if (!group) {
            group = { claimKey, scopeKey, values: new Map() };
            groups.set(groupKey, group);
        }
        let value = group.values.get(claimValue);
        if (!value) {
            value = { factIds: new Set(), families: new Set() };
            group.values.set(claimValue, value);
        }
        value.factIds.add(fact.id);
        value.families.add(fact.family);
    }
    const contradictions: KnowledgeContradiction[] = [...groups.values()]
        .filter(group => group.values.size > 1)
        .map(group => {
        const values: KnowledgeContradictionValue[] = [...group.values.entries()]
            .sort(([left], [right]) => left.localeCompare(right))
            .map(([value, evidence]) => ({
            value,
            factIds: [...evidence.factIds].sort(),
            families: [...evidence.families].sort(),
        }));
        return {
            claimKey: group.claimKey,
            scopeKey: group.scopeKey,
            values,
            factIds: values.flatMap(value => value.factIds).sort(),
        };
    })
        .sort((left, right) => (left.claimKey.localeCompare(right.claimKey) || left.scopeKey.localeCompare(right.scopeKey)));
    return {
        status: 'advisory',
        contradictions,
        examinedFacts: facts.length,
        unstructuredFacts,
        limitations: [
            'Only explicit claimKey/scopeKey/claimValue assertions are compared; prose is not interpreted.',
            'Conflicts are reported without selecting a winner or changing confidence.',
            'A shared scopeKey must identify mutually exclusive values for the same property.',
        ],
    };
}
export function listKnowledgeFamilies(): UnifiedFamily[] {
    return ['windows', 'linux', 'mac', 'android'];
}
export type UnifiedPreservationFamily = Exclude<UnifiedFamily, 'unknown'>;
export interface UnifiedPreservationFamilyInput {
    family: UnifiedPreservationFamily;
    oracle: OracleSpec | null;
    comparisons: ReplayComparison[];
    /** Number of scenarios declared in the family scope; required to claim L3. */
    expectedScenarioCount?: number;
    environments?: string[];
}
export interface UnifiedPreservationFamilyResult {
    family: UnifiedPreservationFamily;
    assessed: boolean;
    level: PreservationLevel;
    report: PreservationReport | null;
}
export interface UnifiedPreservationReport {
    authorization: LegacyAuthorization;
    level: PreservationLevel;
    familyReports: UnifiedPreservationFamilyResult[];
    coverage: {
        familiesTotal: number;
        familiesAssessed: number;
        scenarioCount: number;
        scenariosEqual: number;
        environments: string[];
    };
    residualRisk: string[];
    limitations: string[];
}
/**
 * Aggregate preservation evidence across all supported platform families.
 * The unified level is the weakest family level; a missing family or an
 * unavailable oracle therefore caps the cross-platform claim at L0. L3 also
 * requires an explicit expectedScenarioCount for every assessed family; the
 * declared scope is never inferred from the number of observed comparisons.
 * This makes an apparently complete sample insufficient unless declared.
 */
export function buildUnifiedPreservationReport(input: {
    authorization: LegacyAuthorization;
    families: UnifiedPreservationFamilyInput[];
}): UnifiedPreservationReport {
    assertAuthorizationPresent(input.authorization, 'build_unified_preservation_report');
    if (!Array.isArray(input.families))
        throw new TypeError('unified_preservation_families_must_be_array');
    const supported: UnifiedPreservationFamily[] = ['windows', 'linux', 'mac', 'android'];
    const supplied = new Map<UnifiedPreservationFamily, UnifiedPreservationFamilyInput>();
    for (const item of input.families) {
        if (!item || !supported.includes(item.family) || !Array.isArray(item.comparisons))
            throw new TypeError('unified_preservation_family_invalid');
        if (supplied.has(item.family))
            throw new TypeError('unified_preservation_family_duplicate');
        if (item.expectedScenarioCount !== undefined
            && (!Number.isInteger(item.expectedScenarioCount) || item.expectedScenarioCount < 1))
            throw new TypeError('unified_preservation_expected_scenario_count_invalid');
        const scenarioIds = item.comparisons.map(comparison => comparison.scenarioId);
        if (scenarioIds.some(id => typeof id !== 'string' || !id.trim())
            || new Set(scenarioIds).size !== scenarioIds.length)
            throw new TypeError('unified_preservation_scenario_id_invalid_or_duplicate');
        supplied.set(item.family, item);
    }
    const rank: Record<PreservationLevel, number> = { L0: 0, L1: 1, L2: 2, L3: 3 };
    const familyReports: UnifiedPreservationFamilyResult[] = supported.map(family => {
        const item = supplied.get(family);
        if (!item)
            return { family, assessed: false, level: 'L0', report: null };
        const report = computePreservationLevel({
            authorization: input.authorization,
            oracle: item.oracle,
            comparisons: item.comparisons,
            environments: item.environments,
        });
        if (report.level === 'L3' && item.expectedScenarioCount === undefined) {
            report.level = 'L2';
            report.residualRisk.push('L3 withheld: expectedScenarioCount must declare the complete scenario scope.');
            report.limitations.push('An explicit expectedScenarioCount is required before claiming L3.');
        }
        if (item.expectedScenarioCount !== undefined
            && item.comparisons.length < item.expectedScenarioCount) {
            if (report.level === 'L3')
                report.level = 'L2';
            const coverage = item.comparisons.length + '/' + item.expectedScenarioCount;
            report.residualRisk.push('Scenario coverage incomplete: ' + coverage + ' declared scenarios.');
            report.limitations.push('L3 requires every declared scenario to be represented and equal.');
        }
        return { family, assessed: true, level: report.level, report };
    });
    const level = familyReports.reduce<PreservationLevel>((weakest, item) => rank[item.level] < rank[weakest] ? item.level : weakest, 'L3');
    const reports = familyReports.flatMap(item => item.report ? [item.report] : []);
    const residualRisk = reports.flatMap(report => report.residualRisk);
    const limitations = reports.flatMap(report => report.limitations);
    for (const item of familyReports) {
        if (!item.assessed) {
            residualRisk.push(item.family + ': no preservation evidence supplied; unified level is capped at L0.');
            limitations.push(item.family + ': family was not assessed.');
        }
    }
    return {
        authorization: input.authorization,
        level,
        familyReports,
        coverage: {
            familiesTotal: supported.length,
            familiesAssessed: reports.length,
            scenarioCount: reports.reduce((sum, report) => sum + report.coverage.scenarioCount, 0),
            scenariosEqual: reports.reduce((sum, report) => sum + report.coverage.scenariosEqual, 0),
            environments: [...new Set(reports.flatMap(report => report.coverage.environments))].sort(),
        },
        residualRisk: [...new Set(residualRisk)],
        limitations: [...new Set([
                'Unified preservation level is the minimum level across Windows, Linux, Mac and Android.',
                'No family may exceed L0 without an available, provenance-backed oracle.',
                ...limitations,
            ])],
    };
}
/** Return the reviewed structured claims without exposing mutable internal arrays. */
export function listKnowledgeFacts(): KnowledgeFact[] {
    return KNOWLEDGE.map(item => ({ ...item }));
}
