const deadline = Date.now() + 8;
while (Date.now() < deadline) {
    // Fixed, deterministic CPU delay used only by the manual seeded-regression gate.
// The workflow exercises this fixture as an isolated 20+20 interleaved experiment.
}
process.stdout.write('GROUND_SANDBOX_OK\n');
