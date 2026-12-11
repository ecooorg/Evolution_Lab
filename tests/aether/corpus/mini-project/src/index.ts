import { run } from './features/index.js';
import type { ProjectConfig } from './shared/types.js';
export const config: ProjectConfig = { mode: 'fixture' };
export function main(): string {
    return run(config);
}
