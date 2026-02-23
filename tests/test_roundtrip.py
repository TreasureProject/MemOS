"""Roundtrip encryption/decryption tests."""

import os
import sys
import subprocess
import filecmp
import pytest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"


class TestRoundtrip:
    """Tests for full encryption/decryption cycles."""

    def test_encrypt_decrypt_roundtrip(self, temp_dir, sample_files, test_eth_key):
        """Verify complete encrypt/decrypt cycle preserves all files."""
        bundle_path = temp_dir / "test.bundle"
        manifest_path = temp_dir / "manifest.json"
        output_dir = temp_dir / "restored"

        env = os.environ.copy()
        env["ETH_PRIVATE_KEY"] = test_eth_key

        # Encrypt
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "encrypt_pack.py"),
                "--input", str(sample_files),
                "--out", str(bundle_path),
                "--manifest", str(manifest_path),
            ],
            env=env,
            capture_output=True,
            text=True
        )
        assert result.returncode == 0, f"Encryption failed: {result.stderr}"
        assert bundle_path.exists()
        assert manifest_path.exists()

        # Decrypt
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
        assert result.returncode == 0, f"Decryption failed: {result.stderr}"
        assert output_dir.exists()

        # Verify all files match
        for original_file in sample_files.rglob("*"):
            if original_file.is_file():
                relative = original_file.relative_to(sample_files)
                restored_file = output_dir / relative
                assert restored_file.exists(), f"Missing file: {relative}"
                assert original_file.read_bytes() == restored_file.read_bytes(), \
                    f"Content mismatch: {relative}"

    def test_empty_directory_rejected(self, temp_dir, empty_dir, test_eth_key):
        """Verify empty directories are rejected (no point backing up nothing)."""
        bundle_path = temp_dir / "empty.bundle"
        manifest_path = temp_dir / "empty.manifest.json"

        env = os.environ.copy()
        env["ETH_PRIVATE_KEY"] = test_eth_key

        # Encrypt empty directory should fail
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "encrypt_pack.py"),
                "--input", str(empty_dir),
                "--out", str(bundle_path),
                "--manifest", str(manifest_path),
            ],
            env=env,
            capture_output=True,
            text=True
        )
        assert result.returncode != 0, "Empty directory should be rejected"
        assert "empty" in result.stderr.lower() or "no files" in result.stderr.lower()
        assert not bundle_path.exists(), "No bundle should be created for empty input"

    def test_nested_directories(self, temp_dir, test_eth_key):
        """Verify deeply nested directory structures are preserved."""
        input_dir = temp_dir / "nested_input"
        deep_path = input_dir / "a" / "b" / "c" / "d" / "e"
        deep_path.mkdir(parents=True)
        (deep_path / "deep_file.txt").write_text("Deep content")

        bundle_path = temp_dir / "nested.bundle"
        manifest_path = temp_dir / "nested.manifest.json"
        output_dir = temp_dir / "nested_output"

        env = os.environ.copy()
        env["ETH_PRIVATE_KEY"] = test_eth_key

        # Encrypt
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "encrypt_pack.py"),
                "--input", str(input_dir),
                "--out", str(bundle_path),
                "--manifest", str(manifest_path),
            ],
            env=env,
            capture_output=True,
            text=True
        )
        assert result.returncode == 0

        # Decrypt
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
        assert result.returncode == 0

        # Verify nested structure
        restored_file = output_dir / "a" / "b" / "c" / "d" / "e" / "deep_file.txt"
        assert restored_file.exists()
        assert restored_file.read_text() == "Deep content"

    def test_special_characters_filename(self, temp_dir, sample_files_with_unicode, test_eth_key):
        """Verify files with special characters in names are handled."""
        bundle_path = temp_dir / "unicode.bundle"
        manifest_path = temp_dir / "unicode.manifest.json"
        output_dir = temp_dir / "unicode_output"

        env = os.environ.copy()
        env["ETH_PRIVATE_KEY"] = test_eth_key

        # Encrypt
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "encrypt_pack.py"),
                "--input", str(sample_files_with_unicode),
                "--out", str(bundle_path),
                "--manifest", str(manifest_path),
            ],
            env=env,
            capture_output=True,
            text=True
        )
        assert result.returncode == 0, f"Encryption failed: {result.stderr}"

        # Decrypt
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
        assert result.returncode == 0, f"Decryption failed: {result.stderr}"

        # Verify all files restored
        for original_file in sample_files_with_unicode.rglob("*"):
            if original_file.is_file():
                relative = original_file.relative_to(sample_files_with_unicode)
                restored_file = output_dir / relative
                assert restored_file.exists(), f"Missing unicode file: {relative}"

    def test_large_file(self, temp_dir, test_eth_key):
        """Verify large files are handled correctly."""
        input_dir = temp_dir / "large_input"
        input_dir.mkdir()

        # Create a 1MB file
        large_file = input_dir / "large.bin"
        large_file.write_bytes(os.urandom(1024 * 1024))

        bundle_path = temp_dir / "large.bundle"
        manifest_path = temp_dir / "large.manifest.json"
        output_dir = temp_dir / "large_output"

        env = os.environ.copy()
        env["ETH_PRIVATE_KEY"] = test_eth_key

        # Encrypt
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "encrypt_pack.py"),
                "--input", str(input_dir),
                "--out", str(bundle_path),
                "--manifest", str(manifest_path),
            ],
            env=env,
            capture_output=True,
            text=True
        )
        assert result.returncode == 0

        # Decrypt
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
        assert result.returncode == 0

        # Verify content
        restored_file = output_dir / "large.bin"
        assert restored_file.exists()
        assert large_file.read_bytes() == restored_file.read_bytes()
