import ts from 'typescript-api';
import { readdir, readFile } from 'node:fs/promises';
import path from 'node:path';

const root = path.resolve(process.env.REVERSE_FORMAT_ROOT || process.cwd());
const files = [];
const IGNORE = new Set(['node_modules', '.git', 'dist', 'dist-tests', 'coverage']);

async function walk(dir, relative = '') {
    for (const entry of await readdir(dir, { withFileTypes: true })) {
        if (IGNORE.has(entry.name) || entry.isSymbolicLink()) continue;
        const child = path.join(dir, entry.name);
        const rel = path.join(relative, entry.name);
        if (entry.isDirectory()) await walk(child, rel);
        else if (entry.isFile() && entry.name.endsWith('.ts')) files.push(rel);
    }
}
for (const dir of ['src', 'tests']) {
    await walk(path.join(root, dir), dir);
}
files.sort();
const printer = ts.createPrinter({
    newLine: ts.NewLineKind.LineFeed,
    removeComments: false
});
const problems = [];
const formattedOutputs = [];
for (const relative of files) {
    const file = path.join(root, relative);
    const text = await readFile(file, 'utf8');
    const source = ts.createSourceFile(
        file, text, ts.ScriptTarget.Latest, true, ts.ScriptKind.TS
    );
    const formatted = printer.printFile(source);
    const normalized = formatted.endsWith('\n') ? formatted : `${formatted}\n`;
    if (text !== normalized) {
        problems.push(relative);
        formattedOutputs.push({ relative, normalized });
    }
}
if (problems.length) {
    console.error(`TypeScript formatting drift in ${problems.length} file(s):\n${problems.join('\n')}`);
    for (const item of formattedOutputs) {
        console.error(`FORMAT_BASE64 ${item.relative} ${Buffer.from(item.normalized, 'utf8').toString('base64')}`);
    }
    process.exitCode = 1;
} else {
    console.log(`TypeScript format check passed (${files.length} files).`);
}
