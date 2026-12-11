import { readdir, readFile } from 'node:fs/promises';
import path from 'node:path';

const root = path.resolve(process.env.REVERSE_GATE_ROOT || '.');
const MAX_FILE_LINES = 1000;
const MAX_TOTAL_LINES = 50000;
const MAX_LINE_LENGTH = 140;
const IGNORE = new Set(['node_modules', '.git', 'dist', 'dist-tests', 'coverage']);

async function tsFiles(directory) {
  const found = [];
  async function walk(absolute, relative) {
    for (const entry of await readdir(absolute, { withFileTypes: true }).catch(() => [])) {
      if (IGNORE.has(entry.name) || entry.isSymbolicLink()) continue;
      const child = path.join(absolute, entry.name);
      const rel = path.join(relative, entry.name);
      if (entry.isDirectory()) await walk(child, rel);
      else if (entry.isFile() && entry.name.endsWith('.ts')) found.push(rel);
    }
  }
  await walk(path.join(root, directory), '');
  return found.sort();
}

const srcFiles = await tsFiles('src');
const testFiles = await tsFiles('tests');
let total = 0;
const tooLarge = [];
const tooWide = [];
const scan = async (dir, name, counted) => {
  const file = path.join(root, dir, name);
  const lines = (await readFile(file, 'utf8')).split(/\r?\n/);
  if (counted) {
    total += lines.length - 1;
    if (lines.length - 1 > MAX_FILE_LINES) {
      tooLarge.push(`${dir}/${name}: ${lines.length - 1} lines`);
    }
  }
  lines.forEach((line, index) => {
    if (line.length > MAX_LINE_LENGTH) {
      tooWide.push(`${dir}/${name}:${index + 1} (${line.length} chars)`);
    }
  });
};
for (const name of srcFiles) await scan('src', name, true);
for (const name of testFiles) await scan('tests', name, false);
if (total > MAX_TOTAL_LINES || tooLarge.length || tooWide.length) {
  if (total > MAX_TOTAL_LINES || tooLarge.length) {
    console.error(`Source size gate failed: ${total}/${MAX_TOTAL_LINES}; ${tooLarge.join('; ')}`);
  }
  if (tooWide.length) {
    console.error(`Line length gate failed: ${tooWide.length} line(s) over ${MAX_LINE_LENGTH}:\n${tooWide.slice(0, 20).join('\n')}`);
  }
  process.exitCode = 1;
} else {
  console.log(`Source size gate passed: ${srcFiles.length} files, ${total} lines, no line over ${MAX_LINE_LENGTH} characters.`);
}
