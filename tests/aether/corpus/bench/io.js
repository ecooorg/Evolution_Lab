const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "aether-corpus-"));
const file = path.join(dir, "sample.txt");
fs.writeFileSync(file, "aether-corpus-io\n".repeat(128));
const bytes = fs.statSync(file).size;
fs.rmSync(dir, { recursive: true, force: true });
process.stdout.write(`${bytes}\n`);
