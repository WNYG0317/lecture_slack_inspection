"""Keep the Lambda lock aligned with its inputs and development environment."""

from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parents[2]


def pinned_versions(path):
    versions = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "--")):
            continue
        requirement = Requirement(line.removesuffix("\\").strip())
        specs = list(requirement.specifier)
        assert len(specs) == 1 and specs[0].operator == "==", line
        versions[canonicalize_name(requirement.name)] = specs[0].version
    return versions


def test_lambda_lock_matches_inputs_and_development():
    inputs = pinned_versions(ROOT / "lambda" / "requirements.in")
    lock = pinned_versions(ROOT / "lambda" / "requirements.txt")
    development = pinned_versions(ROOT / "requirements.txt")

    assert inputs.items() <= lock.items()
    assert all(lock[name] == development[name] for name in lock.keys() & development.keys())
