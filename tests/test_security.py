"""Security tests for path traversal and malicious archive protection."""

import os
import sys
import tarfile
import tempfile
import pytest
from pathlib import Path
from io import BytesIO

SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))


class TestPathTraversalProtection:
    """Tests for CVE-2007-4559 class path traversal protection."""

    def test_path_traversal_blocked(self, temp_dir, encrypted_bundle, test_eth_key):
        """Verify that tar archives with ../ paths are rejected."""
        import subprocess

        # Create a malicious tarball with path traversal
        malicious_tar = temp_dir / "malicious.tar.gz"
        with tarfile.open(malicious_tar, "w:gz") as tar:
            # Create a file that tries to escape the directory
            info = tarfile.TarInfo(name="../../../tmp/evil.txt")
            info.size = 11
            tar.addfile(info, BytesIO(b"evil content"))

        # Now we need to encrypt this malicious tar and try to decrypt it
        # For this test, we'll directly test the safe_extract function
        from decrypt_unpack import safe_extract

        out_dir = temp_dir / "output"
        out_dir.mkdir()

        with tarfile.open(malicious_tar, "r:gz") as tar:
            with pytest.raises(SystemExit) as exc_info:
                safe_extract(tar, out_dir)

        assert "traversal" in str(exc_info.value).lower() or "blocked" in str(exc_info.value).lower()

        # Verify no file was created outside the output directory
        assert not (temp_dir / "evil.txt").exists()
        assert not Path("/tmp/evil.txt").exists()

    def test_absolute_path_blocked(self, temp_dir):
        """Verify that tar archives with absolute paths are rejected."""
        from decrypt_unpack import safe_extract

        malicious_tar = temp_dir / "absolute.tar.gz"
        with tarfile.open(malicious_tar, "w:gz") as tar:
            info = tarfile.TarInfo(name="/etc/malicious.txt")
            info.size = 7
            tar.addfile(info, BytesIO(b"malicious"))

        out_dir = temp_dir / "output"
        out_dir.mkdir()

        with tarfile.open(malicious_tar, "r:gz") as tar:
            with pytest.raises(SystemExit) as exc_info:
                safe_extract(tar, out_dir)

        assert "traversal" in str(exc_info.value).lower() or "blocked" in str(exc_info.value).lower() or "absolute" in str(exc_info.value).lower()

    def test_symlink_blocked(self, temp_dir):
        """Verify that symlinks in tar archives are rejected."""
        from decrypt_unpack import safe_extract

        malicious_tar = temp_dir / "symlink.tar.gz"
        with tarfile.open(malicious_tar, "w:gz") as tar:
            info = tarfile.TarInfo(name="link_to_etc")
            info.type = tarfile.SYMTYPE
            info.linkname = "/etc/passwd"
            tar.addfile(info)

        out_dir = temp_dir / "output"
        out_dir.mkdir()

        with tarfile.open(malicious_tar, "r:gz") as tar:
            with pytest.raises(SystemExit) as exc_info:
                safe_extract(tar, out_dir)

        assert "symlink" in str(exc_info.value).lower() or "blocked" in str(exc_info.value).lower()

    def test_hardlink_blocked(self, temp_dir):
        """Verify that hardlinks in tar archives are rejected."""
        from decrypt_unpack import safe_extract

        malicious_tar = temp_dir / "hardlink.tar.gz"
        with tarfile.open(malicious_tar, "w:gz") as tar:
            # First add a normal file
            info = tarfile.TarInfo(name="normal.txt")
            info.size = 4
            tar.addfile(info, BytesIO(b"test"))

            # Then add a hardlink pointing outside
            info2 = tarfile.TarInfo(name="hardlink")
            info2.type = tarfile.LNKTYPE
            info2.linkname = "/etc/passwd"
            tar.addfile(info2)

        out_dir = temp_dir / "output"
        out_dir.mkdir()

        with tarfile.open(malicious_tar, "r:gz") as tar:
            with pytest.raises(SystemExit) as exc_info:
                safe_extract(tar, out_dir)

        assert "link" in str(exc_info.value).lower() or "blocked" in str(exc_info.value).lower()

    def test_double_dot_in_middle_blocked(self, temp_dir):
        """Verify that ../ in the middle of paths is blocked."""
        from decrypt_unpack import safe_extract

        malicious_tar = temp_dir / "middledots.tar.gz"
        with tarfile.open(malicious_tar, "w:gz") as tar:
            info = tarfile.TarInfo(name="foo/bar/../../../evil.txt")
            info.size = 4
            tar.addfile(info, BytesIO(b"evil"))

        out_dir = temp_dir / "output"
        out_dir.mkdir()

        with tarfile.open(malicious_tar, "r:gz") as tar:
            with pytest.raises(SystemExit):
                safe_extract(tar, out_dir)

    def test_valid_archive_extracts_successfully(self, temp_dir):
        """Verify that valid archives without traversal work correctly."""
        from decrypt_unpack import safe_extract

        valid_tar = temp_dir / "valid.tar.gz"
        with tarfile.open(valid_tar, "w:gz") as tar:
            info = tarfile.TarInfo(name="safe/nested/file.txt")
            content = b"safe content"
            info.size = len(content)
            tar.addfile(info, BytesIO(content))

        out_dir = temp_dir / "output"
        out_dir.mkdir()

        with tarfile.open(valid_tar, "r:gz") as tar:
            safe_extract(tar, out_dir)

        # Verify file was extracted correctly
        extracted = out_dir / "safe" / "nested" / "file.txt"
        assert extracted.exists()
        assert extracted.read_bytes() == b"safe content"
