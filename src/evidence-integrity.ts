import { createHash, createHmac, createPrivateKey, createPublicKey } from 'node:crypto';
import { sign as cryptoSign, timingSafeEqual, verify as cryptoVerify } from 'node:crypto';
import { result } from './core-types.js';
import { EvidenceEngine, type ResearchSession } from './evidence-engine.js';
const GENESIS = '0'.repeat(64);
const SHA256_HEX = /^[a-f0-9]{64}$/;
/** Recompute and verify the hash chain via EvidenceEngine rules. */
export function verifyHashChain(session: ResearchSession) {
    return new EvidenceEngine().verifyResearchSession(session);
}
/** HMAC-SHA256 signature over the terminal chain hash using REVERSE_EVIDENCE_KEY. */
export function signSession(session: ResearchSession, key = process.env.REVERSE_EVIDENCE_KEY): ResearchSession {
    const chain = verifyHashChain(session);
    const terminal = session.entries?.length
        ? session.entries[session.entries.length - 1].hash
        : GENESIS;
    if (!key || !chain.valid) {
        return {
            ...session,
            integrity: {
                valid: chain.valid,
                checkedEntries: chain.checkedEntries,
                errors: [
                    ...chain.errors,
                    ...(!key ? ['No REVERSE_EVIDENCE_KEY set; signature omitted.'] : []),
                    ...(!chain.valid ? ['Cannot sign an invalid research-session hash chain.'] : [])
                ]
            }
        };
    }
    const sig = createHmac('sha256', key).update(terminal).digest('hex');
    return {
        ...session,
        integrity: {
            valid: chain.valid,
            checkedEntries: chain.checkedEntries,
            errors: chain.errors,
            signature: sig,
            algorithm: 'hmac-sha256',
            terminalHash: terminal
        }
    };
}
export function verifySessionSignature(session: ResearchSession, key = process.env.REVERSE_EVIDENCE_KEY) {
    if (session.integrity?.algorithm === 'ed25519')
        return verifySessionEd25519(session);
    const chain = verifyHashChain(session);
    const integrity = session.integrity;
    if (!key) {
        return result(session.session_id, 'verify_evidence_integrity', [{
                chainValid: chain.valid,
                signatureValid: false,
                signed: false
            }], {
            status: 'partial',
            limitations: [
                'REVERSE_EVIDENCE_KEY not set; cannot verify signature.',
                ...chain.errors
            ],
            coverage: {
                examined: true,
                complete: false,
                notes: [`checkedEntries=${chain.checkedEntries}`]
            }
        });
    }
    const actualTerminal = session.entries?.length
        ? session.entries[session.entries.length - 1].hash
        : GENESIS;
    const claimedTerminal = integrity?.terminalHash;
    const terminalHashMatches = claimedTerminal === undefined || claimedTerminal === actualTerminal;
    const algorithm = integrity?.algorithm ?? 'hmac-sha256';
    const algorithmValid = algorithm === 'hmac-sha256';
    const actual = integrity?.signature;
    const signatureWellFormed = typeof actual === 'string' && SHA256_HEX.test(actual);
    const expect = createHmac('sha256', key).update(actualTerminal).digest();
    let signatureValid = false;
    if (chain.valid && terminalHashMatches && algorithmValid && signatureWellFormed) {
        try {
            signatureValid = timingSafeEqual(Buffer.from(actual!, 'hex'), expect);
        }
        catch {
            signatureValid = false;
        }
    }
    const valid = chain.valid && terminalHashMatches && algorithmValid && signatureValid;
    const limitations = [
        ...(!chain.valid ? ['Research-session hash chain is invalid.'] : []),
        ...(!terminalHashMatches ? ['Signed terminal hash does not match the verified hash chain.'] : []),
        ...(!algorithmValid ? ['Unsupported evidence signature algorithm.'] : []),
        ...(!signatureValid ? ['Signature missing, malformed or mismatch.'] : []),
        ...chain.errors
    ];
    return result(session.session_id, 'verify_evidence_integrity', [{
            chainValid: chain.valid,
            terminalHashMatches,
            signatureValid,
            signed: signatureWellFormed,
            algorithm
        }], {
        status: valid ? 'completed' : 'partial',
        limitations,
        coverage: {
            examined: true,
            complete: valid,
            notes: [`checkedEntries=${chain.checkedEntries}`]
        }
    });
}
/** Domain-separated SHA-256 Merkle root over validated evidence-entry hashes. */
export function merkleRootFromHashes(hashes: string[]): string {
    if (!Array.isArray(hashes) || hashes.length > 100000
        || hashes.some(hash => typeof hash !== 'string' || !SHA256_HEX.test(hash))) {
        throw new TypeError('invalid_evidence_merkle_leaves');
    }
    const hash = (value: Buffer) => createHash('sha256').update(value).digest();
    if (hashes.length === 0)
        return hash(Buffer.from([2])).toString('hex');
    let level = hashes.map(value => hash(Buffer.concat([Buffer.from([0]), Buffer.from(value, 'hex')])));
    while (level.length > 1) {
        const next: typeof level = [];
        for (let index = 0; index < level.length; index += 2) {
            const left = level[index];
            const right = level[index + 1] ?? left;
            next.push(hash(Buffer.concat([Buffer.from([1]), left, right])));
        }
        level = next;
    }
    return level[0].toString('hex');
}
function ed25519Payload(session: ResearchSession, terminalHash: string, merkleRoot: string): Buffer {
    return Buffer.from(JSON.stringify({
        schema: 'reverse-evidence-signature@1',
        sessionId: session.session_id,
        terminalHash,
        merkleRoot
    }), 'utf8');
}
/** Sign the verified session root with Ed25519; only the public key is embedded. */
export function signSessionEd25519(session: ResearchSession, privateKeyPem: string): ResearchSession {
    const chain = verifyHashChain(session);
    const terminalHash = session.entries?.length
        ? session.entries[session.entries.length - 1].hash
        : GENESIS;
    if (!chain.valid || typeof privateKeyPem !== 'string' || !privateKeyPem.trim()) {
        return {
            ...session,
            integrity: {
                valid: false,
                checkedEntries: chain.checkedEntries,
                errors: [...chain.errors, 'Cannot sign an invalid chain or missing Ed25519 private key.']
            }
        };
    }
    try {
        const privateKey = createPrivateKey(privateKeyPem);
        const publicKey = createPublicKey(privateKey);
        const publicKeyPem = publicKey.export({ type: 'spki', format: 'pem' }).toString();
        const publicKeyDer = publicKey.export({ type: 'spki', format: 'der' });
        const merkleRoot = merkleRootFromHashes((session.entries || []).map(entry => entry.hash));
        const signature = cryptoSign(null, ed25519Payload(session, terminalHash, merkleRoot), privateKey).toString('hex');
        const keyId = createHash('sha256').update(publicKeyDer).digest('hex');
        return {
            ...session,
            integrity: {
                valid: true,
                checkedEntries: chain.checkedEntries,
                errors: chain.errors,
                algorithm: 'ed25519',
                signature,
                terminalHash,
                merkleRoot,
                publicKey: publicKeyPem,
                keyId
            }
        };
    }
    catch {
        return {
            ...session,
            integrity: {
                valid: false,
                checkedEntries: chain.checkedEntries,
                errors: [...chain.errors, 'Ed25519 signing failed; private key was not exported.']
            }
        };
    }
}
/** Verify Merkle membership root, terminal chain hash, key fingerprint and Ed25519 signature. */
export function verifySessionEd25519(session: ResearchSession) {
    const chain = verifyHashChain(session);
    const integrity = session.integrity;
    const actualTerminal = session.entries?.length
        ? session.entries[session.entries.length - 1].hash
        : GENESIS;
    const errors = [...chain.errors];
    let merkleMatches = false;
    let signatureValid = false;
    let keyIdMatches = false;
    try {
        const merkleRoot = merkleRootFromHashes((session.entries || []).map(entry => entry.hash));
        merkleMatches = integrity?.merkleRoot === merkleRoot;
        if (!merkleMatches)
            errors.push('Evidence Merkle root mismatch.');
        if (integrity?.terminalHash !== actualTerminal)
            errors.push('Signed terminal hash mismatch.');
        if (integrity?.algorithm !== 'ed25519')
            errors.push('Unsupported evidence signature algorithm.');
        const publicKey = createPublicKey(String(integrity?.publicKey || ''));
        const publicKeyDer = publicKey.export({ type: 'spki', format: 'der' });
        const expectedKeyId = createHash('sha256').update(publicKeyDer).digest('hex');
        keyIdMatches = integrity?.keyId === expectedKeyId;
        if (!keyIdMatches)
            errors.push('Ed25519 public-key fingerprint mismatch.');
        const signature = integrity?.signature;
        const wellFormed = typeof signature === 'string' && /^[a-f0-9]{128}$/.test(signature);
        if (chain.valid && merkleMatches && keyIdMatches && wellFormed
            && integrity?.terminalHash === actualTerminal) {
            const signedPayload = ed25519Payload(session, actualTerminal, merkleRoot);
            const signatureBytes = Buffer.from(signature, 'hex');
            signatureValid = cryptoVerify(null, signedPayload, publicKey, signatureBytes);
        }
        if (!signatureValid)
            errors.push('Ed25519 signature missing, malformed or invalid.');
    }
    catch {
        errors.push('Ed25519 integrity metadata is malformed.');
    }
    const valid = chain.valid && merkleMatches && keyIdMatches && signatureValid
        && integrity?.terminalHash === actualTerminal && integrity?.algorithm === 'ed25519';
    return result(session.session_id, 'verify_evidence_integrity', [{
            chainValid: chain.valid,
            merkleMatches,
            terminalHashMatches: integrity?.terminalHash === actualTerminal,
            keyIdMatches,
            signatureValid,
            algorithm: 'ed25519'
        }], {
        status: valid ? 'completed' : 'partial',
        limitations: errors,
        coverage: {
            examined: true,
            complete: valid,
            notes: [`checkedEntries=${chain.checkedEntries}`]
        }
    });
}
