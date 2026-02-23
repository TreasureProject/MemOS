"""Pytest fixtures for OpenClaw Arweave Vault tests."""

import os
import sys
import pytest
import tempfile
import json
from pathlib import Path

# Add scripts directory to path for imports
SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

# Hardhat test account #0 - ONLY for testing, never use in production
TEST_ETH_KEY = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
TEST_ETH_KEY_2 = "0x59c6995e998f97a5a0044966f0945389dc9e86dae88c7a8412f4603b6b78690d"  # Account #1


@pytest.fixture
def test_eth_key():
    """Return test ETH private key."""
    return TEST_ETH_KEY


@pytest.fixture
def test_eth_key_2():
    """Return second test ETH private key."""
    return TEST_ETH_KEY_2


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test artifacts."""
    with tempfile.TemporaryDirectory() as td:
        yield Path(td)


@pytest.fixture
def sample_files(temp_dir):
    """Create sample files for testing."""
    input_dir = temp_dir / "input"
    input_dir.mkdir()

    # Create various test files
    (input_dir / "file1.txt").write_text("Test content for file 1")
    (input_dir / "file2.md").write_text("# Markdown\n\nTest content")
    (input_dir / "nested").mkdir()
    (input_dir / "nested" / "deep.txt").write_text("Nested file content")

    return input_dir


@pytest.fixture
def sample_files_with_unicode(temp_dir):
    """Create sample files with unicode characters in names."""
    input_dir = temp_dir / "input_unicode"
    input_dir.mkdir()

    (input_dir / "file with spaces.txt").write_text("Spaces in name")
    (input_dir / "unicode_\u00e9\u00e8\u00ea.txt").write_text("Unicode accents")
    (input_dir / "emoji_test.txt").write_text("Regular name, emoji content")

    return input_dir


@pytest.fixture
def empty_dir(temp_dir):
    """Create an empty directory for edge case testing."""
    input_dir = temp_dir / "empty"
    input_dir.mkdir()
    return input_dir


@pytest.fixture
def encrypted_bundle(temp_dir, sample_files, test_eth_key):
    """Create an encrypted bundle for testing decryption."""
    import subprocess

    bundle_path = temp_dir / "test.bundle"
    manifest_path = temp_dir / "test.manifest.json"

    env = os.environ.copy()
    env["ETH_PRIVATE_KEY"] = test_eth_key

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

    if result.returncode != 0:
        pytest.fail(f"encrypt_pack.py failed: {result.stderr}")

    return {
        "bundle": bundle_path,
        "manifest": manifest_path,
        "input_dir": sample_files,
    }
