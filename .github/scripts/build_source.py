"""Build a clean source distribution, taking a release version from its tag."""

import argparse
import io
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import tomllib


def release_version(tag: str, prefix: str = "v") -> str:
    number = r"(?:0|[1-9][0-9]*)"
    pattern = rf"{re.escape(prefix)}({number}\.{number}\.{number}(?:rc{number})?)"
    match = re.fullmatch(pattern, tag)
    if match is None:
        raise ValueError(f"Expected {prefix}X.Y.Z or {prefix}X.Y.ZrcN, got {tag!r}")
    return match[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path("."))
    parser.add_argument("--out-dir", type=Path, default=Path("dist"))
    parser.add_argument("--tag")
    parser.add_argument("--tag-prefix", default="v")
    args = parser.parse_args()
    output = args.out_dir.resolve()
    # Archive tracked files so untracked builds, environments and local patches stay out.
    archive = subprocess.check_output(["git", "archive", "HEAD"])
    with tempfile.TemporaryDirectory() as work:
        with tarfile.open(fileobj=io.BytesIO(archive)) as source:
            source.extractall(work, filter="data")
        project = Path(work) / args.project
        metadata = project / "pyproject.toml"
        version = tomllib.loads(metadata.read_text())["project"]["version"]
        if args.tag:
            version = release_version(args.tag, args.tag_prefix)
            contents, count = re.subn(
                r'^version = "[^"]+"$', f'version = "{version}"',
                metadata.read_text(), flags=re.MULTILINE,
            )
            if count != 1:
                raise ValueError("Expected one project version in pyproject.toml")
            metadata.write_text(contents)
        subprocess.run([
            "uv", "build", "--sdist", "--out-dir", str(output), str(project),
        ], check=True)
    print(f"Built source version {version}")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as outputs:
            outputs.write(f"version={version}\n")


if __name__ == "__main__":
    main()
