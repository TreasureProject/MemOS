"""Integrity verification tests."""

import os
import sys
import subprocess
import json
import pytest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"


class TestIntegrity:
    """Tests for bundle tampering detection and integrity verification."""

    def test_tampered_bundle_rejected(self, temp_dir, encrypted_bundle, test_eth_key):
        """Verify that modified ciphertext fails decryption."""
        bundle_path = encrypted_bundle["bundle"]
        manifest_path = encrypted_bundle["manifest"]
        output_dir = temp_dir / "tampered_output"

        # Read and tamper with the bundle
        bundle_data = bytearray(bundle_path.read_bytes())
        if len(bundle_data) > 20:
            # Flip a byte in the ciphertext (after the 12-byte nonce)
            bundle_data[15] ^= 0xFF
        tampered_bundle = temp_dir / "tampered.bundle"
        tampered_bundle.write_bytes(bytes(bundle_data))

        env = os.environ.copy()
        env["ETH_PRIVATE_KEY"] = test_eth_key

        # Attempt decryption - should fail
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "decrypt_unpack.py"),
                "--bundle", str(tampered_bundle),
                "--manifest", str(manifest_path),
                "--out", str(output_dir),
            ],
            env=env,
            capture_output=True,
            text=True
        )

        # Should fail due to authentication failure or checksum mismatch
        assert result.returncode != 0, "Tampered bundle should be rejected"

    def test_checksum_mismatch_rejected(self, temp_dir, encrypted_bundle, test_eth_key):
        """Verify that bundles with wrong checksum are rejected."""
        bundle_path = encrypted_bundle["bundle"]
        manifest_path = encrypted_bundle["manifest"]
        output_dir = temp_dir / "checksum_output"

        # Modify the manifest checksum
        manifest = json.loads(manifest_path.read_text())
        original_checksum = manifest.get("bundle_sha256", "")
        manifest["bundle_sha256"] = "0" * 64  # Invalid checksum
        modified_manifest = temp_dir / "modified_manifest.json"
        modified_manifest.write_text(json.dumps(manifest))

        env = os.environ.copy()
        env["ETH_PRIVATE_KEY"] = test_eth_key

        # Attempt decryption - should fail
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "decrypt_unpack.py"),
                "--bundle", str(bundle_path),
                "--manifest", str(modified_manifest),
                "--out", str(output_dir),
            ],
            env=env,
            capture_output=True,
            text=True
        )

        assert result.returncode != 0, "Checksum mismatch should be rejected"
        assert "checksum" in result.stderr.lower() or "integrity" in result.stderr.lower()

    def test_wrong_key_rejected(self, temp_dir, encrypted_bundle, test_eth_key_2):
        """Verify that decryption with wrong key fails."""
        bundle_path = encrypted_bundle["bundle"]
        manifest_path = encrypted_bundle["manifest"]
        output_dir = temp_dir / "wrong_key_output"

        env = os.environ.copy()
        env["ETH_PRIVATE_KEY"] = test_eth_key_2  # Different key!

        # Attempt decryption - should fail
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "decrypt_unpack.py"),
                "--bundle", str(bundle_path),
                "--manifest", str(manifest_path),
                "--out", str(output_dir),
            ],
            env=env,
            capture_output=True,
            text=True
        )

        # Should fail due to key mismatch
        assert result.returncode != 0, "Wrong key should be rejected"

    def test_truncated_bundle_rejected(self, temp_dir, encrypted_bundle, test_eth_key):
        """Verify that truncated bundles are rejected."""
        bundle_path = encrypted_bundle["bundle"]
        manifest_path = encrypted_bundle["manifest"]
        output_dir = temp_dir / "truncated_output"

        # Create truncated bundle
        bundle_data = bundle_path.read_bytes()
        truncated_bundle = temp_dir / "truncated.bundle"
        truncated_bundle.write_bytes(bundle_data[:len(bundle_data) // 2])

        env = os.environ.copy()
        env["ETH_PRIVATE_KEY"] = test_eth_key

        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "decrypt_unpack.py"),
                "--bundle", str(truncated_bundle),
                "--manifest", str(manifest_path),
                "--out", str(output_dir),
            ],
            env=env,
            capture_output=True,
            text=True
        )

        assert result.returncode != 0, "Truncated bundle should be rejected"

    def test_empty_bundle_rejected(self, temp_dir, test_eth_key):
        """Verify that empty bundles are rejected."""
        empty_bundle = temp_dir / "empty.bundle"
        empty_bundle.write_bytes(b"")

        manifest = {
            "bundle_sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            "eth_address": "0x0000000000000000000000000000000000000000"
        }
        manifest_path = temp_dir / "empty.manifest.json"
        manifest_path.write_text(json.dumps(manifest))

        output_dir = temp_dir / "empty_output"

        env = os.environ.copy()
        env["ETH_PRIVATE_KEY"] = test_eth_key

        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "decrypt_unpack.py"),
                "--bundle", str(empty_bundle),
                "--manifest", str(manifest_path),
                "--out", str(output_dir),
            ],
            env=env,
            capture_output=True,
            text=True
        )

        assert result.returncode != 0, "Empty bundle should be rejected"
