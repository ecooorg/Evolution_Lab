import type { ProjectConfig } from '../shared/types.js';
import { format } from '../utils/format.js';
export function run(config: ProjectConfig): string {
    return format(config.mode);
}
