"""Read-only Git evidence for Phase 29 scheduling preflight.

The existing 29.2.R authorisation pins scientific evidence and the historical
Git baseline. A human review supplies the digest of a *separate*, local
receipt for descendants. A digest verifies bytes, never a person's identity.
This module cannot create approvals, change refs, or authorise experiments.
"""
import hashlib
import json
import subprocess
from functools import lru_cache
from pathlib import Path


REMEDIATION_SHA = "b557d8e174e502c24c210bd6ff542d5d0c1e1c68c7d012d51d78d7408835cdac"
STATE_SHA = "73c2934a6a551ff9d63895c634fce8a875d39f86354e6a08147dc14919af2c7d"
FRAMEWORK = Path("Unified_Dataset/outputs/scheduling/phase29_framework")
SOURCE = "Unified_Dataset/scripts/"
REPORT = "Unified_Dataset/reports/phase29_scheduling/"
G_CODE = {SOURCE + name + ".py" for name in (
    "29_prediction_to_scheduling", "29_validate_prediction_to_scheduling", "29_repository_continuity")}
G_REPORT = REPORT + "Phase_29_2_git_version_continuity_report.md"


def check(valid, message):
    if not valid:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(root, name):
    file = root / name
    check(file.is_file() and not file.is_symlink() and file.resolve() == file,
          "missing or redirected local asset: " + name)
    h = hashlib.sha256()
    with file.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def sealed(path, expected):
    check(path and expected and path.is_file() and not path.is_symlink(), "missing continuity evidence")
    data = path.read_bytes()
    check(digest(data) == expected, "continuity fingerprint")
    return json.loads(data)


class Repository:
    """Inspect a complete local Git DAG. Compare every edge, including merge parents."""
    def __init__(self, root):
        self.root = root.resolve()

    def git(self, *args):
        proc = subprocess.run(["git", "--no-optional-locks", "--no-replace-objects", "--no-lazy-fetch",
                               "-C", str(self.root), *args], capture_output=True)
        check(proc.returncode == 0, "unverifiable git " + args[0])
        return proc.stdout

    def text(self, *args):
        return self.git(*args).decode().rstrip("\r\n")

    def scope(self, baseline):
        check(self.text("rev-parse", "--is-shallow-repository") == "false"
              and not self.text("for-each-ref", "refs/replace")
              and not (self.root / self.text("rev-parse", "--git-path", "info/grafts")).exists(),
              "incomplete or substituted history")
        head = self.text("rev-parse", "--verify", "HEAD^{commit}")
        check(self.text("rev-parse", "--verify", baseline+"^{commit}") == baseline, "baseline object")
        self.git("merge-base", "--is-ancestor", baseline, head)
        check(not self.git("diff", "--no-ext-diff", "--raw", "--ignore-submodules=none")
              and not self.git("diff", "--cached", "--raw", "--ignore-submodules=none")
              and all(entry.startswith(b"H ") for entry in self.git("ls-files", "-v", "-z").split(b"\0") if entry),
              "dirty worktree or index")
        return head

    def untracked(self):
        return set(self.text("ls-files", "--others", "--exclude-standard", "-z").split("\0")) - {""}

    def inventory(self, baseline, head):
        @lru_cache(maxsize=None)
        def blob(oid):
            return None if not oid.strip("0") else digest(self.git("cat-file", "blob", oid))

        def changes(parent, child):
            raw = self.text("diff-tree", "-r", "--no-commit-id", "--no-abbrev", "--no-renames",
                            "--raw", "-z", parent, child).split("\0")
            result = []
            for header, name in zip(raw[0::2], raw[1::2]):
                old, new, previous, current, kind = header[1:].split()
                check(kind in ("A", "M") and new == "100644" and old in ("000000", new),
                      "unsupported file transition")
                result.append(dict(path=name, change=kind, before_sha256=blob(previous),
                                   after_sha256=blob(current), mode=new))
            return result

        commits = {}
        for line in self.text("rev-list", "--parents", baseline+".."+head).splitlines():
            commit, *parents = line.split()
            check(parents, "unrelated root")
            commits[commit] = {p: changes(p, commit) for p in parents}
        check((head == baseline) == (not commits), "incomplete range")
        return dict(commits=commits, final_tree=changes(baseline, head))


def permitted(item, frozen, aggregates):
    name = item["path"]
    path = Path(name)
    check(not path.is_absolute() and not path.drive and path.as_posix() == name
          and ".." not in path.parts and not any(k.startswith(".") for k in path.parts), "invalid path")
    if name in frozen:
        # Some 29.2 reports were protected locally before their initial addition to Git.
        check(item["change"] == "A" and name.startswith(REPORT) and item["after_sha256"] == frozen[name],
              "frozen asset")
    lower = name.casefold()
    check(not any(x in lower for x in ("private", "manifest", "credential", "secret", "/outputs/", "/data/"))
          and (path.suffix in (".py", ".md") or
               (path.suffix == ".csv" and aggregates.get(name) == item["after_sha256"])),
          "controlled or unreviewed file")


def verify_version(repo, baseline, record, record_sha, frozen, exclusions, receipt=None):
    """Verify a pending baseline workspace or an independently reviewed descendant."""
    head = repo.scope(baseline)
    check(record["historical_baseline_head"] == record["current_verified_head"] == baseline
          and record["schema_version"] == 1 and record["verification_status"] == "PASS_ORIGINAL_BASELINE"
          and record["version_approval"] == "PENDING_VERSION_APPROVAL"
          and record["research_execution_authorised"] is False and record["test_execution_authorised"] is False,
          "continuity scope")
    pending = record["changed_file_inventory"]
    allowed = {x["path"]: x for x in pending}
    check(len(allowed) == len(pending) and not allowed.keys() & exclusions.keys(), "ambiguous registration")
    for item in pending:
        permitted(item, frozen, {})
        check(item["change"] == "A" and item["mode"] == "100644" and item["before_sha256"] is None,
              "pending change type")
    loose = repo.untracked()
    for name in exclusions:
        if (repo.root / name).exists():
            check(name in loose and fingerprint(repo.root, name) == exclusions[name], "local exclusion changed")
    check(loose - exclusions.keys() == (allowed.keys() if head == baseline else set()), "unregistered workspace")
    result = dict(historical_baseline_head=baseline, verified_head=head, ancestry_verified=True,
                  research_execution_authorised=False, test_execution_authorised=False,
                  record_sha256=record_sha, checked_commits=0, parent_edges=0)
    if head == baseline:
        check(receipt is None, "unexpected descendant receipt")
        for name, item in allowed.items():
            check(fingerprint(repo.root, name) == item["worktree_sha256"] == item["after_sha256"],
                  "pending bytes changed")
        return dict(result, status="PASS_ORIGINAL_BASELINE", approval="PENDING_VERSION_APPROVAL")

    check(receipt is not None, "missing version approval")
    check(receipt["schema_version"] == 1 and receipt["approval_status"] == "APPROVED"
          and receipt["authorising_researcher"] == "Peter" and receipt["approval_evidence"].strip()
          and receipt["scope"] == "reviewed-version/preflight-only"
          and receipt["historical_baseline_head"] == baseline and receipt["verified_head"] == head
          and receipt["continuity_sha256"] == record_sha and receipt["test_execution_authorised"] is False
          and receipt["research_execution_authorised"] is False, "version approval scope")
    inventory = repo.inventory(baseline, head)
    check(inventory == receipt["reviewed_range"], "unregistered commit or file transition")
    # A merge can hide a reverted or side-branch edit in its final tree.
    edges = [changes for parents in inventory["commits"].values() for changes in parents.values()]
    additions = set()
    for changes in [*edges, inventory["final_tree"]]:
        for item in changes:
            name = item["path"]
            check(name not in exclusions, "local file tracked")
            permitted(item, frozen, receipt["reviewed_aggregate_sha256"])
            if name in allowed and item["change"] == "A":
                check(item["after_sha256"] == allowed[name]["after_sha256"], "first submission changed")
                additions.add(name)
    check(additions == set(allowed), "missing submission")
    final = {x["path"] for x in inventory["final_tree"]}
    check(receipt["worktree_sha256"].keys() == final and
          all(fingerprint(repo.root, name) == value for name, value in receipt["worktree_sha256"].items()),
          "reviewed worktree bytes")
    return dict(result, status="PASS_VERIFIED_DESCENDANT", approval="PASS_AUTHORISED_CHANGE",
                checked_commits=len(inventory["commits"]), parent_edges=len(edges))


def verify(root, change, options):
    """Keep both historical script revisions without rebasing any source manifest."""
    folder = root / FRAMEWORK
    local = folder / "git_continuity_01"
    parent = sealed(folder/"remediation_01/manifest.json", REMEDIATION_SHA)
    state = sealed(local/"repository_state.json", STATE_SHA)
    record = sealed(options.version_continuity, options.continuity_sha256)
    approved = change["current_verified_git_head"]
    check(record["parent_approval_ref"] == change["change_id"]
          and record["parent_approval_sha256"] == parent["approval_sha256"]
          and record["authorised_tracked_assets"] == change["registered_private_files"]
          and record["remediation_manifest_sha256"] == REMEDIATION_SHA
          and state["head"] == parent["git_head"] == approved, "continuity parent")
    original = {**parent["input_sha256"], **parent["output_sha256"]}
    original[(FRAMEWORK/"remediation_01/manifest.json").as_posix()] = REMEDIATION_SHA
    check({k:v["sha256"] for k,v in state["snapshot"].items()} == original, "historical snapshot")
    for name, value in original.items():
        source = (local/(Path(name).name+".before")).relative_to(root).as_posix() if name in G_CODE else name
        check(fingerprint(root, source) == value, "historical asset changed: " + source)
    initial = set(state["untracked"]) - state["excluded_local_only"].keys()
    check({x["path"] for x in record["changed_file_inventory"]} in
          (initial | G_CODE, initial | G_CODE | {G_REPORT}), "unregistered preparation path")
    exclusions = {k:v["sha256"] for k,v in state["excluded_local_only"].items()}
    receipt = sealed(options.version_approval, options.version_approval_sha256) if options.version_approval else None
    frozen = {k:v for k,v in original.items() if k not in G_CODE}
    result = verify_version(Repository(root), approved, record, options.continuity_sha256,
                            frozen, exclusions, receipt)
    return dict(result, historical_assets=len(original), remediation_manifest_sha256=REMEDIATION_SHA,
                approval_sha256=options.version_approval_sha256)
