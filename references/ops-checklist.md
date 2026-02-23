# Operations Checklist

## Preflight

- Confirm `ETH_PRIVATE_KEY` loaded from secure runtime only.
- Confirm AR wallet funded enough for expected write volume.
- Confirm backup scope path exists (`memory/` by default).
- Confirm no plaintext memory content is sent to logs.

## Backup run

1. Run encrypt pack script.
2. Validate manifest and checksum generation.
3. Upload encrypted bundle to Arweave.
4. Record tx id in local backup index.
5. Emit success event with tx id and bundle hash only.

## Restore run

1. Fetch ciphertext from tx id.
2. Validate bundle checksum against manifest.
3. Decrypt with ETH-derived key.
4. Extract into restore target.
5. Verify file count/inventory.

## Security audit points

- Signature challenge is domain-separated (`relay:memory:v1:<address>`).
- HKDF salt/info fixed and versioned.
- AEAD algorithm configured consistently (nonce length 12 bytes).
- Manifest never includes private secrets.
- Tags on Arweave contain no user-sensitive plaintext.

## Failure handling

- On low AR balance: fail with actionable message and no partial upload.
- On decrypt error: fail closed, keep ciphertext untouched.
- On checksum mismatch: quarantine bundle and stop restore.
- On repeated failures: open incident and rotate keys if compromise suspected.
