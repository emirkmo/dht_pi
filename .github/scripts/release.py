"""Stage tested artifacts and reconcile the GitHub and PyPI releases."""

import argparse
from email.parser import BytesParser
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from zipfile import ZipFile

from build_source import release_version


CHECKSUMS = "SHA256SUMS"
REFERENCE = "api-reference.md"


def gh(*args):
    return subprocess.check_output(["gh", *args])


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def sha256(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def verify_bundle(directory, version):
    archive = f"dht_pi-{version}.tar.gz"
    wheel_pattern = re.compile(
        rf"dht_pi-{re.escape(version)}-cp(31[1-4])-cp\1-manylinux[\w.]+_(aarch64|x86_64)\.whl"
    )
    hashes = {}
    abis = set()
    for line in (directory / CHECKSUMS).read_text().splitlines():
        digest, name = line.split("  ", 1)
        wheel = wheel_pattern.fullmatch(name)
        require(
            re.fullmatch(r"[a-f0-9]{64}", digest)
            and name not in hashes
            and (name in (REFERENCE, archive) or wheel),
            f"Unexpected checksum entry: {line}",
        )
        hashes[name] = digest
        if wheel:
            abis.add((wheel[1], wheel[2]))

    require(
        len(hashes) == 10 and abis == {
            (abi, arch) for abi in ("311", "312", "313", "314")
            for arch in ("aarch64", "x86_64")
        }
        and {REFERENCE, archive} <= hashes.keys(),
        "Expected the source distribution, eight ARM64/x86-64 wheels, and API reference",
    )
    require(
        {entry.name for entry in directory.iterdir()} == hashes.keys() | {CHECKSUMS},
        "The release bundle does not match the checksum file",
    )
    for name, digest in hashes.items():
        path = directory / name
        require(sha256(path) == digest, f"Checksum mismatch: {name}")
        if name == archive:
            with tarfile.open(path) as source:
                names = source.getnames()
                require(f"dht_pi-{version}/dht_pi/py.typed" in names,
                        "The source distribution is missing py.typed")
                require(not any(name.startswith(f"dht_pi-{version}/applications/") for name in names),
                        "Application source must not be in the library distribution")
                metadata = source.extractfile(f"dht_pi-{version}/PKG-INFO").read()
        elif name.endswith(".whl"):
            with ZipFile(path) as wheel:
                require("dht_pi/py.typed" in wheel.namelist(), "The wheel is missing py.typed")
                require(not any(name.startswith(("applications/", "pi_reader/")) for name in wheel.namelist()),
                        "Application files must not be in library wheels")
                metadata = wheel.read(f"dht_pi-{version}.dist-info/METADATA")
        else:
            continue
        fields = BytesParser().parsebytes(metadata)
        require(
            fields["Name"] == "dht-pi" and fields["Version"] == version,
            f"Unexpected package metadata in {name}",
        )
    return {name: digest for name, digest in hashes.items() if name != REFERENCE}


def find_release(repo, tag):
    matches = gh(
        "api", "--paginate", f"repos/{repo}/releases?per_page=100",
        "--jq", f".[] | select(.tag_name == {json.dumps(tag)}) | @json",
    ).splitlines()
    return json.loads(matches[0]) if matches else None


def download_release(repo, tag, directory):
    directory.mkdir()
    gh("release", "download", tag, "--repo", repo, "--pattern", "*", "--dir", str(directory))


def stage(repo, tag, commit, artifact_id, staged):
    require(
        json.loads(gh("api", f"repos/{repo}/immutable-releases"))["enabled"],
        "Enable immutable releases before staging a release",
    )
    remote_commit = json.loads(gh("api", f"repos/{repo}/commits/{tag}"))["sha"]
    require(remote_commit == commit, "The release tag no longer points at the tested commit")
    release = find_release(repo, tag)
    if release is None:
        require(artifact_id.isdecimal(), "Missing tested build artifact ID")
        marker = f"<!-- tested-build: {commit} {artifact_id} -->"
        gh(
            "release", "create", tag, "--repo", repo, "--draft", "--verify-tag",
            "--title", tag, "--generate-notes", "--notes", marker,
            *(["--prerelease"] if "rc" in tag else []),
        )
        release = find_release(repo, tag)
    marker = re.search(r"<!-- tested-build: ([a-f0-9]{40}) ([0-9]+) -->", release["body"] or "")
    require(marker and marker[1] == commit, "The existing release has no matching tested build")
    require(release["draft"] or release["immutable"], "The existing release is mutable")
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        assets = {asset["name"]: asset for asset in release["assets"]}
        if len(assets) == 11 and all(asset["state"] == "uploaded" for asset in assets.values()):
            download_release(repo, tag, staged)
            verify_bundle(staged, tag[1:])
            return
        require(release["draft"], "The published release is missing assets")
        # A partial draft always resumes from the original build artifact ID.
        bundle_zip = work / "bundle.zip"
        with bundle_zip.open("wb") as file:
            subprocess.run(
                ["gh", "api", f"repos/{repo}/actions/artifacts/{marker[2]}/zip"],
                stdout=file, check=True,
            )
        directory = work / "bundle"
        with ZipFile(bundle_zip) as bundle:
            bundle.extractall(directory)
        verify_bundle(directory, tag[1:])
        files = {path.name: path for path in directory.iterdir()}
        require(assets.keys() <= files.keys(), "The draft contains unexpected assets")
        for name, asset in assets.items():
            if asset["state"] == "starter":
                gh("api", "--method", "DELETE", f"repos/{repo}/releases/assets/{asset['id']}")
            else:
                require(
                    asset["state"] == "uploaded" and asset["digest"] == f"sha256:{sha256(files[name])}",
                    f"The draft asset differs from the tested build: {name}",
                )
                del files[name]
        if files:
            gh("release", "upload", tag, "--repo", repo, *(str(path) for path in files.values()))
        download_release(repo, tag, staged)
        verify_bundle(staged, tag[1:])


def pypi_missing(version, expected):
    request = Request(
        f"https://pypi.org/pypi/dht-pi/{version}/json", headers={"Cache-Control": "no-cache"}
    )
    try:
        with urlopen(request, timeout=30) as response:
            files = json.load(response)["urls"]
    except HTTPError as error:
        if error.code == 404:
            return sorted(expected)
        raise
    for file in files:
        name = file["filename"]
        require(
            name in expected and file["digests"]["sha256"] == expected[name],
            f"PyPI has an unexpected file or checksum for {name}",
        )
        require(not file["yanked"], f"PyPI file is yanked: {name}")
    return sorted(expected.keys() - {file["filename"] for file in files})


def verify_pypi(version, expected):
    for attempt in range(12):
        missing = pypi_missing(version, expected)
        if not missing:
            return
        if attempt < 11:
            time.sleep(5)
    raise SystemExit(f"PyPI is missing {', '.join(missing)}")


def publish_pypi(directory, version):
    expected = verify_bundle(directory, version)
    missing = pypi_missing(version, expected)
    if missing:
        subprocess.run(
            ["uv", "publish", "--trusted-publishing", "always",
             *(str(directory / name) for name in missing)],
            check=True,
        )
    verify_pypi(version, expected)


def publish_github(repo, tag, commit):
    with tempfile.TemporaryDirectory() as work:
        directory = Path(work) / "staged"
        download_release(repo, tag, directory)
        verify_pypi(tag[1:], verify_bundle(directory, tag[1:]))
    require(
        json.loads(gh("api", f"repos/{repo}/commits/{tag}"))["sha"] == commit,
        "The release tag no longer points at the tested commit",
    )
    release = find_release(repo, tag)
    if release["draft"]:
        require(
            json.loads(gh("api", f"repos/{repo}/immutable-releases"))["enabled"],
            "Enable immutable releases before publishing the draft",
        )
        gh("release", "edit", tag, "--repo", repo, "--draft=false")
        release = find_release(repo, tag)
    require(release["immutable"] and not release["draft"], "The GitHub release is not immutable")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("stage", "pypi", "github"))
    parser.add_argument("repo")
    parser.add_argument("tag")
    parser.add_argument("commit")
    parser.add_argument("--artifact-id", default="")
    parser.add_argument("--staged", type=Path, default=Path("staged"))
    args = parser.parse_args()
    release_version(args.tag)
    if args.step == "stage":
        stage(args.repo, args.tag, args.commit, args.artifact_id, args.staged)
    elif args.step == "pypi":
        publish_pypi(args.staged, args.tag[1:])
    else:
        publish_github(args.repo, args.tag, args.commit)


if __name__ == "__main__":
    main()
