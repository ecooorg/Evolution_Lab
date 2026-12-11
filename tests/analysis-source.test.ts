import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtemp, mkdir, writeFile, rm } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { analyzeSource } from '../dist/analysis-source.js';
// Behaviour pins for the source inventory analyzer. Every case runs the real analyzer on a real temporary tree.
async function withTree(files: Record<string, string>, run: (dir: string) => Promise<void>) {
    const dir = await mkdtemp(path.join(os.tmpdir(), 'analysis-source-'));
    try {
        for (const [rel, text] of Object.entries(files)) {
            await mkdir(path.dirname(path.join(dir, rel)), { recursive: true });
            await writeFile(path.join(dir, rel), text);
        }
        await run(dir);
    }
    finally {
        await rm(dir, { recursive: true, force: true });
    }
}
test('source inventory counts files, bytes, lines and extensions', async () => {
    await withTree({
        'src/a.ts': "import fs from 'node:fs';\nexport const a = 1;\n",
        'src/b.py': 'import os\nprint(os.name)\n',
        'notes.md': '# not a source file\n'
    }, async (dir) => {
        const r: any = await analyzeSource(dir);
        const f = r.findings[0];
        assert.equal(r.status, 'completed');
        assert.equal(f.fileCount, 2);
        assert.equal(f.totalBytes, "import fs from 'node:fs';\nexport const a = 1;\n".length + 'import os\nprint(os.name)\n'.length);
        assert.equal(f.approximateLines, 6);
        assert.deepEqual(f.filesByExtension, { '.ts': 1, '.py': 1 });
    });
});
test('source inventory skips excluded directories and hidden folders', async () => {
    await withTree({
        'src/keep.ts': 'export const keep = 1;\n',
        'node_modules/pkg/index.js': 'module.exports = 1;\n',
        'dist/out.js': 'module.exports = 2;\n',
        '.hidden/secret.ts': 'export const hidden = 1;\n'
    }, async (dir) => {
        const r: any = await analyzeSource(dir);
        assert.equal(r.findings[0].fileCount, 1);
        assert.deepEqual(r.findings[0].filesByExtension, { '.ts': 1 });
    });
});
test('import extraction ignores comments, keeps string paths and ranks by frequency', async () => {
    await withTree({
        'one.ts': "import a from 'alpha/sub';\n// import ghost from 'ghost';\nimport b from './local.js';\n",
        'two.ts': "import a from 'alpha';\nconst s = \"import x from 'inside-string'\";\n",
        'three.py': 'import json\nfrom os import path\n# import hidden\n'
    }, async (dir) => {
        const r: any = await analyzeSource(dir);
        const refs: [
            string,
            number
        ][] = r.findings[0].externalImportReferences;
        const byName = Object.fromEntries(refs);
        assert.equal(byName.alpha, 2);
        assert.equal(byName.json, 1);
        assert.equal(byName.os, 1);
        assert.equal(byName.ghost, undefined);
        assert.equal(byName.hidden, undefined);
        assert.equal(byName['./local.js'], undefined);
        assert.equal(refs[0][0], 'alpha');
    });
});
test('package manifest is read when present and tolerated when missing', async () => {
    await withTree({ 'package.json': '{"name":"demo","version":"1.2.3"}', 'x.ts': 'export {};\n' }, async (dir) => {
        const r: any = await analyzeSource(dir);
        assert.deepEqual(r.findings[0].packageManifest, { name: 'demo', version: '1.2.3' });
    });
    await withTree({ 'x.ts': 'export {};\n' }, async (dir) => {
        const r: any = await analyzeSource(dir);
        assert.deepEqual(r.findings[0].packageManifest, {});
    });
});
test('files over the size limit are counted but not read', async () => {
    const big = `import huge from 'huge-pkg';\n${'x'.repeat(2 * 1024 * 1024 + 1)}\n`;
    await withTree({ 'big.ts': big, 'small.ts': "import tiny from 'tiny-pkg';\n" }, async (dir) => {
        const r: any = await analyzeSource(dir);
        const f = r.findings[0];
        assert.equal(f.fileCount, 2);
        assert.equal(Object.fromEntries(f.externalImportReferences)['huge-pkg'], undefined);
        assert.equal(Object.fromEntries(f.externalImportReferences)['tiny-pkg'], 1);
        assert.ok(r.coverage.notes.some((n: string) => n.includes('larger than')));
    });
});
test('result carries evidence and honest limitations', async () => {
    await withTree({ 'x.ts': 'export {};\n' }, async (dir) => {
        const r: any = await analyzeSource(dir);
        assert.equal(r.operation, 'source_inventory');
        assert.ok(Array.isArray(r.evidence) && r.evidence.length === 1);
        assert.ok(r.limitations.some((l: string) => l.includes('No call graph')));
        assert.equal(r.coverage.complete, true);
    });
});
