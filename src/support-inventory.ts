/**
 * Machine-readable support and limitation inventory derived from the existing
 * provider registry and implemented static-analysis contracts. It never
 * promotes a detector hint into runtime compatibility or enforcement proof.
 */
import { listProviders, listProvidersProbed, type ProviderListEntry } from './providers-registry.js';
export type SupportAvailability = 'built_in' | 'available' | 'unavailable' | 'not_probed' | 'extension_point';
export interface SupportInventory {
    schemaVersion: '1.0';
    host: {
        platform: string;
        arch: string;
    };
    hostPlatforms: Array<{
        platform: string;
        status: 'current_host' | 'not_verified' | 'unsupported';
    }>;
    targetFamilies: Array<{
        family: 'windows' | 'linux' | 'mac' | 'android';
        staticInventory: 'implemented';
        executionOracle: 'not_verified';
        compatibilityClaim: 'not_claimed';
    }>;
    providers: Array<{
        name: string;
        availability: SupportAvailability;
        capabilities: string[];
    }>;
    hardeningFlags: Array<{
        family: 'windows' | 'linux' | 'mac' | 'android';
        flag: string;
        evidenceMode: 'static_indicator' | 'presence_only' | 'not_implemented';
        status: 'static_indicator_available' | 'presence_only' | 'not_implemented';
        runtimeEnforcementVerified: false;
        source: string;
    }>;
    limitations: string[];
}
const HOST_PLATFORMS = ['linux', 'darwin', 'win32'];
const TARGET_FAMILIES = ['windows', 'linux', 'mac', 'android'] as const;
const HARDENING_FLAGS: SupportInventory['hardeningFlags'] = [
    {
        family: 'windows', flag: 'ASLR', evidenceMode: 'static_indicator',
        status: 'static_indicator_available', runtimeEnforcementVerified: false,
        source: 'legacy-windows.ts: PE DllCharacteristics',
    },
    {
        family: 'windows', flag: 'DEP/NX', evidenceMode: 'static_indicator',
        status: 'static_indicator_available', runtimeEnforcementVerified: false,
        source: 'legacy-windows.ts: PE DllCharacteristics',
    },
    {
        family: 'windows', flag: 'CFG', evidenceMode: 'static_indicator',
        status: 'static_indicator_available', runtimeEnforcementVerified: false,
        source: 'legacy-windows.ts: PE DllCharacteristics',
    },
    {
        family: 'windows', flag: 'SEH', evidenceMode: 'static_indicator',
        status: 'static_indicator_available', runtimeEnforcementVerified: false,
        source: 'legacy-windows.ts: PE DllCharacteristics',
    },
    {
        family: 'windows', flag: 'stack canary', evidenceMode: 'not_implemented',
        status: 'not_implemented', runtimeEnforcementVerified: false,
        source: 'not implemented by the current Windows analyzer',
    },
    {
        family: 'linux', flag: 'PIE', evidenceMode: 'static_indicator',
        status: 'static_indicator_available', runtimeEnforcementVerified: false,
        source: 'legacy-linux.ts: ELF headers',
    },
    {
        family: 'linux', flag: 'NX', evidenceMode: 'static_indicator',
        status: 'static_indicator_available', runtimeEnforcementVerified: false,
        source: 'legacy-linux.ts: PT_GNU_STACK',
    },
    {
        family: 'linux', flag: 'RELRO', evidenceMode: 'static_indicator',
        status: 'static_indicator_available', runtimeEnforcementVerified: false,
        source: 'legacy-linux.ts: PT_GNU_RELRO',
    },
    {
        family: 'linux', flag: 'stack canary', evidenceMode: 'not_implemented',
        status: 'not_implemented', runtimeEnforcementVerified: false,
        source: 'not implemented by the current Linux analyzer',
    },
    {
        family: 'linux', flag: 'runtime ASLR', evidenceMode: 'not_implemented',
        status: 'not_implemented', runtimeEnforcementVerified: false,
        source: 'runtime policy is not inspected',
    },
    {
        family: 'mac', flag: 'PIE', evidenceMode: 'static_indicator',
        status: 'static_indicator_available', runtimeEnforcementVerified: false,
        source: 'legacy-mac.ts: Mach-O flags',
    },
    {
        family: 'mac', flag: 'code-signature presence', evidenceMode: 'presence_only',
        status: 'presence_only', runtimeEnforcementVerified: false,
        source: 'legacy-mac.ts: LC_CODE_SIGNATURE; signature validity is not checked',
    },
    {
        family: 'mac', flag: 'ASLR / stack canary', evidenceMode: 'not_implemented',
        status: 'not_implemented', runtimeEnforcementVerified: false,
        source: 'not implemented by the current Mac analyzer',
    },
    {
        family: 'android', flag: 'APK signing-scheme presence', evidenceMode: 'presence_only',
        status: 'presence_only', runtimeEnforcementVerified: false,
        source: 'legacy-android-parsers.ts: signing block markers; certificate trust is not checked',
    },
    {
        family: 'android', flag: 'runtime hardening policy', evidenceMode: 'not_implemented',
        status: 'not_implemented', runtimeEnforcementVerified: false,
        source: 'runtime policy is not inspected',
    },
];
function providerAvailability(state: ProviderListEntry['state']): SupportAvailability {
    if (state === 'implemented')
        return 'built_in';
    if (state === 'available')
        return 'available';
    if (state === 'unavailable')
        return 'unavailable';
    if (state === 'extension-point')
        return 'extension_point';
    return 'not_probed';
}
export function buildSupportInventory(input: {
    providers?: readonly ProviderListEntry[];
    platform?: string;
    arch?: string;
} = {}): SupportInventory {
    const platform = input.platform ?? process.platform;
    const arch = input.arch ?? process.arch;
    const providers = input.providers ?? listProviders();
    return {
        schemaVersion: '1.0',
        host: { platform, arch },
        hostPlatforms: [
            ...HOST_PLATFORMS.map(name => ({
                platform: name,
                status: name === platform ? 'current_host' as const : 'not_verified' as const,
            })),
            ...(!HOST_PLATFORMS.some(name => name === platform) ? [{ platform, status: 'unsupported' as const }] : []),
        ],
        targetFamilies: TARGET_FAMILIES.map(family => ({
            family,
            staticInventory: 'implemented',
            executionOracle: 'not_verified',
            compatibilityClaim: 'not_claimed',
        })),
        providers: providers.map(provider => ({
            name: provider.name,
            availability: providerAvailability(provider.state),
            capabilities: provider.capabilities.slice(),
        })).sort((a, b) => a.name.localeCompare(b.name)),
        hardeningFlags: HARDENING_FLAGS.map(item => ({ ...item })),
        limitations: [
            'Only provider registrations and declared capability strings are inventoried; '
                + 'no external provider is assumed available unless its probe reports available.',
            'Host platforms other than the current host are not verified by this inventory.',
            'Target-family static inventory does not prove runtime execution or compatibility.',
            'Hardening flags distinguish implemented static indicators, presence-only checks and '
                + 'not-implemented gaps; runtime enforcement and effective policy are unverified.',
            'Android signing markers indicate scheme presence only, not certificate trust or package authenticity.',
            'No new provider, platform, corpus or external oracle is implied.',
        ],
    };
}
export async function collectSupportInventory(): Promise<SupportInventory> {
    return buildSupportInventory({ providers: await listProvidersProbed() });
}
