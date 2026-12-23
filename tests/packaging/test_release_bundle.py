"""Only a complete, matching two-architecture bundle may be published."""

import io
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile


SCRIPTS = Path(__file__).resolve().parents[2] / ".github/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    from build_source import release_version
    from release import sha256, verify_bundle


class ReleaseContract(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.version = "1.0.0rc2"
        metadata = b"Name: dht-pi\nVersion: 1.0.0rc2\n"
        with tarfile.open(self.directory / f"dht_pi-{self.version}.tar.gz", "w:gz") as archive:
            member = tarfile.TarInfo(f"dht_pi-{self.version}/PKG-INFO")
            member.size = len(metadata)
            archive.addfile(member, io.BytesIO(metadata))
            archive.addfile(tarfile.TarInfo(f"dht_pi-{self.version}/dht_pi/py.typed"))
        for abi in ("311", "312", "313", "314"):
            for arch in ("aarch64", "x86_64"):
                wheel = self.directory / f"dht_pi-{self.version}-cp{abi}-cp{abi}-manylinux_2_28_{arch}.whl"
                with ZipFile(wheel, "w") as archive:
                    archive.writestr(f"dht_pi-{self.version}.dist-info/METADATA", metadata)
                    archive.writestr("dht_pi/py.typed", "")
        (self.directory / "api-reference.md").write_text("# API\n")
        self.checksums()

    def checksums(self):
        entries = [f"{sha256(path)}  {path.name}\n" for path in sorted(self.directory.iterdir())
                   if path.name != "SHA256SUMS"]
        (self.directory / "SHA256SUMS").write_text("".join(entries))

    def test_candidate_bundle_selects_only_library_distributions_for_pypi(self):
        files = verify_bundle(self.directory, self.version)
        self.assertEqual(len(files), 9)
        self.assertNotIn("api-reference.md", files)

    def test_missing_architecture_is_rejected_even_with_updated_checksums(self):
        for wheel in self.directory.glob("*x86_64.whl"):
            wheel.unlink()
        self.checksums()
        with self.assertRaises(SystemExit):
            verify_bundle(self.directory, self.version)

    def test_changed_files_and_unexpected_application_assets_are_rejected(self):
        (self.directory / "api-reference.md").write_text("changed")
        with self.assertRaises(SystemExit):
            verify_bundle(self.directory, self.version)
        self.checksums()
        (self.directory / "dht_pi_reader-0.1.0-py3-none-any.whl").touch()
        self.checksums()
        with self.assertRaises(SystemExit):
            verify_bundle(self.directory, self.version)

    def test_embedded_version_must_match_the_release_tag(self):
        path = next(self.directory.glob("*.whl"))
        with ZipFile(path, "w") as archive:
            archive.writestr(f"dht_pi-{self.version}.dist-info/METADATA",
                             "Name: dht-pi\nVersion: 1.0.0\n")
            archive.writestr("dht_pi/py.typed", "")
        self.checksums()
        with self.assertRaises(SystemExit):
            verify_bundle(self.directory, self.version)

    def test_application_code_and_missing_typing_marker_cannot_ship_in_library_wheels(self):
        path = next(self.directory.glob("*.whl"))
        with ZipFile(path, "a") as archive:
            archive.writestr("pi_reader/__init__.py", "")
        self.checksums()
        with self.assertRaises(SystemExit):
            verify_bundle(self.directory, self.version)
        with ZipFile(path, "w") as archive:
            archive.writestr(f"dht_pi-{self.version}.dist-info/METADATA",
                             f"Name: dht-pi\nVersion: {self.version}\n")
        self.checksums()
        with self.assertRaises(SystemExit):
            verify_bundle(self.directory, self.version)

    def test_library_and_application_tags_have_distinct_namespaces(self):
        for tag in ("v1.0.0", "v1.0.0rc2"):
            self.assertEqual(release_version(tag), tag[1:])
        self.assertEqual(release_version("pi-reader-v0.1.0rc1", "pi-reader-v"), "0.1.0rc1")
        for tag in ("v01.0.0", "v1.0.0rc01", "v1.0", "v1.0.0+local", "pi-reader-v1.0.0"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                release_version(tag)
