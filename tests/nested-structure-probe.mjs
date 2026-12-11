import { execFileSync } from 'node:child_process';
import { mkdtemp, mkdir, writeFile, symlink, rm } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const sourceRoot = await mkdtemp(path.join(ROOT, 'src', 'nested-probe-'));
const testRoot = await mkdtemp(path.join(ROOT, 'tests', 'nested-probe-'));
const configFile = path.join(ROOT, `knip.nested-probe-${path.basename(sourceRoot)}.json`);
const run = (label, command, args, options = {}) => {
    try {
        execFileSync(command, args, { cwd: ROOT, stdio: 'inherit', ...options });
    } catch (error) {
        throw new Error(`${label} failed: ${error.message}`);
    }
};
const write = async (base, relative, content) => {
    const file = path.join(base, relative);
    await mkdir(path.dirname(file), { recursive: true });
    await writeFile(file, content);
    return path.relative(ROOT, file).split(path.sep).join('/');
};
try {
    const sourcePaths = [];
    sourcePaths.push(await write(
        sourceRoot, 'main.ts',
        'import { answer } from "./nested/index.js";\nexport const result = answer;\n'
    ));
    sourcePaths.push(await write(sourceRoot, 'nested/index.ts', [
        'import { left } from "../alpha/shared.js";',
        'import { right } from "../beta/shared.js";',
        'import { deep } from "./deep/value.js";',
        'export const answer = left + right + deep;',
        ''
    ].join('\n')));
    sourcePaths.push(await write(
        sourceRoot, 'nested/deep/value.ts', 'export const deep = 39;\n'
    ));
    sourcePaths.push(await write(
        sourceRoot, 'alpha/shared.ts', 'export const left = 1;\n'
    ));
    sourcePaths.push(await write(
        sourceRoot, 'beta/shared.ts', 'export const right = 2;\n'
    ));
    const testPath = await write(
        testRoot, 'check.ts', 'export const checkValue: number = 1;\n'
    );
    const sourcePrefix = path.relative(ROOT, sourceRoot).split(path.sep).join('/');
    const testPrefix = path.relative(ROOT, testRoot).split(path.sep).join('/');
    const config = {
        entry: [sourcePaths[0], testPath],
        project: [
            sourcePrefix + '/*.ts', sourcePrefix + '/**/*.ts',
            testPrefix + '/*.ts', testPrefix + '/**/*.ts'
        ],
        ignoreDependencies: ['@stryker-mutator/command-runner'],
        ignoreBinaries: ['reverse']
    };
    await writeFile(configFile, JSON.stringify(config, null, 2));

    const requireTools = process.env.REVERSE_NESTED_REQUIRE_TOOLCHAIN === '1';
    const bin = name => path.join(ROOT, 'node_modules', '.bin', name);
    if (requireTools) {
        run('TypeScript recursive include', bin('tsc'), ['--noEmit']);
        run('Biome recursive include', bin('biome'), [
            'check', ...sourcePaths, testPath
        ]);
        run('Knip recursive project', bin('knip'), [
            '--config', path.relative(ROOT, configFile)
        ]);
        run('Recursive size gate', process.execPath, [
            path.join(ROOT, 'tests/size-gate.mjs')
        ], { env: { ...process.env, REVERSE_GATE_ROOT: ROOT } });
        run('Recursive format gate', process.execPath, [
            path.join(ROOT, 'tests/format-check.mjs')
        ], { env: { ...process.env, REVERSE_FORMAT_ROOT: ROOT } });
    }

    await symlink(sourceRoot, path.join(sourceRoot, 'nested/deep/cycle'), 'dir');
    run('Nested structure/import checker', process.execPath, [
        path.join(ROOT, 'tests/check-structure.mjs')
    ]);
    console.log(requireTools
        ? 'nested source fixture passed: tsc, Biome, Knip, size, format, structure'
        : 'nested source fixture passed: structure');
} finally {
    await rm(sourceRoot, { recursive: true, force: true });
    await rm(testRoot, { recursive: true, force: true });
    await rm(configFile, { force: true });
}
