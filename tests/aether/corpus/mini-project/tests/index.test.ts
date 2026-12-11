import { main } from '../src/index.js';
if (main() !== '[fixture]') {
    throw new Error('fixture mismatch');
}
