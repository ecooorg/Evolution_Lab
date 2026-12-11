let total = 0;
for (let i = 0; i < 250000; i += 1) total = (total + (i % 97)) % 1000003;
process.stdout.write(`${total}\n`);
