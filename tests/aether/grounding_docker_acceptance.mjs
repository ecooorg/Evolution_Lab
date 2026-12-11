import { execFileSync, spawnSync } from 'node:child_process';
import path from 'node:path';

const root = process.cwd();
const corpus = path.join(root, 'tests/reverse/grounding-corpus');
const cli = path.join(root, 'dist/cli-main.js');
const expected = path.join(corpus, 'expected.json');
const cwd = '/workspace/tests/reverse/grounding-corpus';

if (process.env.REVERSE_MODE !== 'CONTROLLED_EXECUTION'
    || process.env.REVERSE_COMMAND_ALLOWLIST !== 'node'
    || process.env.REVERSE_CWD_ROOT !== cwd) {
    throw new Error('Controlled Docker environment does not match the exact G0 allowlist.');
}

function invoke(args) {
    const output = execFileSync(process.execPath, [cli, ...args, '--json'], {
        cwd: root,
        env: process.env,
        encoding: 'utf8',
        maxBuffer: 1024 * 1024
    });
    return JSON.parse(output.trim());
}

function runNode(args, label) {
    const result = spawnSync(process.execPath, args, {
        cwd: root, env: process.env, encoding: 'utf8',
        maxBuffer: 1024 * 1024, timeout: 120000
    });
    if (result.error || result.status !== 0) {
        throw new Error('Sandbox ' + label + ' failed: '
            + String([result.error, result.stderr, result.stdout, result.status].filter(Boolean).join('\\n')).slice(0, 4000));
    }
}

function timedBuild() {
    const started = performance.now();
    runNode(['node_modules/typescript/bin/tsc', '-p', 'tsconfig.json'], 'build');
    return performance.now() - started;
}

const buildDurationMs = timedBuild();
const ciMetrics = { passed: true, buildDurationMs };

const benchmark = invoke([
    'benchmark', '--command', 'node', '--arg', 'stable-output.mjs',
    '--cwd', cwd, '--timeout', '5000', '--repeat', '10',
    '--label', 'G0-05-runner-noise'
]);
const stats = benchmark.findings?.[0];
if (benchmark.status !== 'completed' || !stats
    || stats.repetitionsCompleted !== 10 || stats.successfulRuns !== 10) {
    throw new Error('Controlled Docker benchmark did not complete ten successful repetitions: '
        + JSON.stringify(benchmark));
}
const cv = stats.meanDurationMs > 0
    ? (stats.stddevMs / stats.meanDurationMs) * 100
    : null;

const validation = invoke([
    'validate', '--command', 'node', '--arg', 'stable-output.mjs',
    '--cwd', cwd, '--expected', expected, '--timeout', '5000', '--repeat', '1'
]);
const validationPassed = validation.status === 'completed'
    && validation.findings?.[0]?.passed === true;
if (!validationPassed) {
    throw new Error('Controlled Docker validation failed: ' + JSON.stringify(validation));
}

let seededRegression = null;
if (process.env.AETHER_SEEDED_REGRESSION === 'true') {
    const arms = [];
    // G4-FLAKE (4.23): each of the 20+20 interleaved samples is the median of 3 back-to-back runs, so a single
    // scheduler spike on a shared runner cannot push an arm's CV above the M-03 max_cv. Thresholds are unchanged.
    const SEEDED_REPEATS = 3;
    const runOnce = (script, label) => {
        const result = invoke([
            'benchmark', '--command', 'node', '--arg', script,
            '--cwd', cwd, '--timeout', '5000', '--repeat', String(SEEDED_REPEATS), '--label', label
        ]);
        const finding = result.findings?.[0];
        if (result.status !== 'completed' || !finding
            || finding.repetitionsCompleted !== SEEDED_REPEATS || finding.successfulRuns !== SEEDED_REPEATS) {
            throw new Error('Seeded regression repetition failed: ' + JSON.stringify(result));
        }
        return finding.medianDurationMs;
    };
    for (let index = 0; index < 20; index += 1) {
        arms.push({ arm: 'baseline', value: runOnce('stable-output.mjs', 'G4-seeded-baseline-' + index) });
        arms.push({ arm: 'candidate', value: runOnce('seeded-slow-output.mjs', 'G4-seeded-candidate-' + index) });
    }
    const baseline = arms.filter(item => item.arm === 'baseline').map(item => item.value);
    const candidate = arms.filter(item => item.arm === 'candidate').map(item => item.value);
    const median = values => [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)];
    const baselineMedian = median(baseline);
    const candidateMedian = median(candidate);
    const relativeIncreasePct = baselineMedian > 0
        ? ((candidateMedian - baselineMedian) / baselineMedian) * 100 : null;
    seededRegression = {
        baseline, candidate, interleaved: true,
        baselineMedianMs: baselineMedian, candidateMedianMs: candidateMedian,
        relativeIncreasePct,
        detected: relativeIncreasePct !== null && relativeIncreasePct >= 10
    };
    if (!seededRegression.detected) {
        throw new Error('Seeded +25% regression was not detected: ' + JSON.stringify(seededRegression));
    }
}

console.log('AETHER_GROUND_CI_METRICS_RESULT=' + JSON.stringify({
    passed: true, buildDurationMs
}));
console.log('AETHER_GROUND_BENCHMARK_RESULT=' + JSON.stringify({
    repetitions: stats.repetitionsCompleted,
    successfulRuns: stats.successfulRuns,
    meanDurationMs: stats.meanDurationMs,
    medianDurationMs: stats.medianDurationMs,
    stddevMs: stats.stddevMs,
    coefficientVariationPct: cv,
    environmentNoiseDetected: stats.environmentNoiseDetected ?? null
}));
console.log('AETHER_GROUND_VALIDATE_RESULT=' + JSON.stringify({
    status: validation.status,
    passed: validationPassed,
    checks: validation.findings[0].checks
}));

if (seededRegression) {
    console.log('AETHER_GROUND_SEEDED_REGRESSION_RESULT=' + JSON.stringify(seededRegression));
}
