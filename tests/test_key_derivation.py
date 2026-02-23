"""Key derivation tests."""

import os
import sys
import pytest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))


class TestKeyDerivation:
    """Tests for ETH-based key derivation."""

    def test_key_derivation_deterministic(self, test_eth_key):
        """Verify same key produces same derived key."""
        from encrypt_pack import derive_key

        key1, addr1, owner_hash1 = derive_key(test_eth_key)
        key2, addr2, owner_hash2 = derive_key(test_eth_key)

        assert key1 == key2, "Key derivation should be deterministic"
        assert addr1 == addr2, "Address derivation should be deterministic"
        assert owner_hash1 == owner_hash2, "Owner hash derivation should be deterministic"
        assert len(key1) == 32, "Derived key should be 32 bytes"

    def test_different_keys_different_output(self, test_eth_key, test_eth_key_2):
        """Verify different ETH keys produce different derived keys."""
        from encrypt_pack import derive_key

        key1, addr1, owner_hash1 = derive_key(test_eth_key)
        key2, addr2, owner_hash2 = derive_key(test_eth_key_2)

        assert key1 != key2, "Different ETH keys should produce different derived keys"
        assert addr1 != addr2, "Different ETH keys should have different addresses"
        assert owner_hash1 != owner_hash2, "Different ETH keys should have different owner hashes"

    def test_key_derivation_consistency_across_scripts(self, test_eth_key):
        """Verify encrypt and decrypt scripts derive the same key."""
        from encrypt_pack import derive_key as encrypt_derive
        from decrypt_unpack import derive_key as decrypt_derive

        enc_key, enc_addr, enc_owner_hash = encrypt_derive(test_eth_key)
        dec_key, dec_addr, dec_owner_hash = decrypt_derive(test_eth_key)

        assert enc_key == dec_key, "Encrypt and decrypt should derive same key"
        assert enc_addr == dec_addr, "Encrypt and decrypt should derive same address"
        assert enc_owner_hash == dec_owner_hash, "Encrypt and decrypt should derive same owner hash"

    def test_invalid_key_format_rejected(self):
        """Verify invalid key formats are rejected."""
        from encrypt_pack import derive_key

        invalid_keys = [
            "",
            "not_a_hex_key",
            "0x",
            "0x123",  # Too short
            "0x" + "g" * 64,  # Invalid hex
        ]

        for invalid_key in invalid_keys:
            with pytest.raises(Exception):
                derive_key(invalid_key)

    def test_key_with_or_without_0x_prefix(self, test_eth_key):
        """Verify keys work with or without 0x prefix."""
        from encrypt_pack import derive_key

        # With 0x prefix
        key_with_prefix, addr1, owner_hash1 = derive_key(test_eth_key)

        # Without 0x prefix
        key_without_prefix = test_eth_key[2:] if test_eth_key.startswith("0x") else test_eth_key
        key2, addr2, owner_hash2 = derive_key(key_without_prefix)

        # Both should work and produce the same result
        assert key_with_prefix == key2
        assert addr1 == addr2
        assert owner_hash1 == owner_hash2

    def test_address_is_checksummed(self, test_eth_key):
        """Verify derived address is properly formatted."""
        from encrypt_pack import derive_key

        _, address, _ = derive_key(test_eth_key)

        # Address should start with 0x
        assert address.startswith("0x"), "Address should start with 0x"

        # Address should be 42 characters (0x + 40 hex chars)
        assert len(address) == 42, "Address should be 42 characters"

        # Address should be valid hex
        int(address, 16)  # This will raise if not valid hex
