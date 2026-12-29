"""A small practice version of Git for the sandbox.

Learners type git commands into a file. Each command is carried out on an
in-memory repository, and exercise checks inspect the final state.
"""

import hashlib
import shlex
import sys
from pathlib import Path

CHECKING = len(sys.argv) > 1 and sys.argv[1] == "check"

START_FILES = {
    "README.md": "# Notes app\n",
    "app.py": "def greet(name):\n    return f'Hello, {name}'\n",
    ".env": "API_KEY=demo-key\n",
}
class GitError(Exception):
    pass


class Repo:
    def __init__(self):
        self.work = dict(START_FILES)
        self.index = {}
        self.commits = {}
        self.branches = {}
        self.branch = "main"
        self.ready = False
        self.remotes = {}
        self.pushed = {}
        self.merged = []
        self.used = []

    def help(self):
        return ("Try git init, config, status, add, restore --staged, commit, diff, log, branch, "
                "switch, checkout, merge, remote or push, or use: edit FILE TEXT")

    # -- state ---------------------------------------------------------
    @property
    def head(self):
        return self.branches.get(self.branch)

    @property
    def tree(self):
        return self.commits[self.head]["tree"] if self.head else {}

    def ancestors(self, commit):
        seen, stack = [], [commit] if commit else []
        while stack:
            c = stack.pop()
            if c not in seen:
                seen.append(c)
                stack.extend(self.commits[c]["parents"])
        return seen

    def history(self, branch=None):
        return [self.commits[c] for c in self.ancestors(self.branches.get(branch or self.branch))]

    def _commit(self, message, parents):
        cid = hashlib.sha1(f"{len(self.commits)}{message}".encode()).hexdigest()
        self.commits[cid] = {"id": cid, "message": message, "parents": parents,
                             "tree": dict(self.index), "branch": self.branch}
        self.branches[self.branch] = cid
        return cid

    def changed(self, old, new):
        return sorted(n for n in set(old) | set(new) if old.get(n) != new.get(n))

    # -- dispatch ------------------------------------------------------
    def run(self, line):
        try:
            words = shlex.split(line)
        except ValueError:
            raise GitError("a quote is not closed")
        if not words:
            return ""
        cmd, args = words[0], words[1:]
        if cmd == "edit":
            if len(args) < 2:
                raise GitError("usage: edit FILE TEXT")
            self.work[args[0]] = self.work.get(args[0], "") + " ".join(args[1:]) + "\n"
            return f"Edited {args[0]}"
        if cmd != "git" or not args:
            raise GitError(f"'{cmd}' is not available here. {self.help()}")
        sub, args = args[0], args[1:]
        handler = getattr(self, "git_" + sub, None) if sub.isalpha() else None
        if handler is None:
            raise GitError(f"'git {sub}' is not available in this practice shell. {self.help()}")
        if sub != "init" and not self.ready:
            raise GitError("not a git repository. Run 'git init' first.")
        out = handler(args)
        self.used.append(sub)
        return out

    # -- commands ------------------------------------------------------
    def git_init(self, args):
        if self.ready:
            return "This is already a repository"
        if args:
            if len(args) == 2 and args[0] in ("-b", "--initial-branch"):
                self.branch = args[1]
            else:
                raise GitError("use 'git init' on its own here")
        self.ready = True
        return f"Initialized empty repository on branch {self.branch}"

    def git_config(self, args):
        return "Configuration noted"

    def git_status(self, args):
        staged = self.changed(self.tree, self.index)
        unstaged = [n for n in self.changed(self.index, self.work) if n in self.index]
        untracked = sorted(n for n in self.work if n not in self.index)
        if "-s" in args or "--short" in args:
            rows = [f"A  {n}" if n not in self.tree else f"M  {n}" for n in staged]
            rows += [f" M {n}" for n in unstaged] + [f"?? {n}" for n in untracked]
            return "\n".join(rows)
        rows = [f"On branch {self.branch}"]
        if not self.head:
            rows.append("No commits yet")
        for title, names in (("Staged", staged), ("Not staged", unstaged), ("Untracked", untracked)):
            if names:
                rows.append(f"{title}: {', '.join(names)}")
        if not (staged or unstaged or untracked):
            rows.append("Nothing to commit, working tree clean")
        return "\n".join(rows)

    def git_add(self, args):
        if not args:
            raise GitError("nothing specified. Try 'git add FILE'.")
        if set(args) & {".", "-A", "--all", "*"}:
            self.index = dict(self.work)
            return ""
        for name in args:
            if name not in self.work:
                raise GitError(f"'{name}' did not match any files")
            self.index[name] = self.work[name]
        return ""

    def git_restore(self, args):
        if not args or args[0] != "--staged":
            raise GitError("this practice shell supports 'git restore --staged FILE'")
        for name in args[1:]:
            if name in self.tree:
                self.index[name] = self.tree[name]
            else:
                self.index.pop(name, None)
        return ""

    def git_commit(self, args):
        auto = False
        if args and args[0] == "-a":
            auto, args = True, args[1:]
        if args and args[0] == "-am":
            auto, args = True, ["-m", *args[1:]]
        if len(args) != 2 or args[0] != "-m" or not args[1].strip():
            raise GitError('use git commit -m "Your message"')
        if auto:
            self.index = {n: self.work[n] for n in self.index if n in self.work}
        if self.index == self.tree:
            raise GitError("nothing to commit. Stage changes with 'git add' first.")
        self._commit(args[1].strip(), [self.head] if self.head else [])
        return f"[{self.branch}] {args[1].strip()}"

    def git_log(self, args):
        if not self.head:
            raise GitError(f"branch '{self.branch}' has no commits yet")
        return "\n".join(c["message"] for c in self.history())

    def git_diff(self, args):
        if "--staged" in args or "--cached" in args:
            names = self.changed(self.tree, self.index)
        else:
            names = [n for n in self.changed(self.index, self.work) if n in self.index]
        return "\n".join(f"Changed: {n}" for n in names)

    def _new_branch(self, name):
        if not self.head:
            raise GitError("make a first commit before creating a branch")
        if name in self.branches:
            raise GitError(f"a branch named '{name}' already exists")
        self.branches[name] = self.head

    def _switch(self, name):
        if name == self.branch:
            return f"Already on '{name}'"
        if name not in self.branches:
            raise GitError(f"no branch named '{name}'. Create it with 'git switch -c {name}'.")
        if self.index != self.tree or any(self.work.get(n) != v for n, v in self.tree.items()):
            raise GitError("commit your changes before switching branches here")
        self.work = {n: v for n, v in self.work.items() if n not in self.tree}
        self.branch = name
        self.index = dict(self.tree)
        self.work.update(self.tree)
        return f"Switched to branch '{name}'"

    def _create_and_switch(self, args):
        if len(args) != 1:
            raise GitError("give one branch name")
        self._new_branch(args[0])
        self.branch = args[0]
        return f"Switched to a new branch '{args[0]}'"

    def git_branch(self, args):
        names = [a for a in args if not a.startswith("-")]
        if names:
            self._new_branch(names[0])
            return ""
        return "\n".join(("* " if b == self.branch else "  ") + b for b in sorted(self.branches))

    def git_switch(self, args):
        if args and args[0] in ("-c", "--create"):
            return self._create_and_switch(args[1:])
        if len(args) != 1:
            raise GitError("usage: git switch BRANCH")
        return self._switch(args[0])

    def git_checkout(self, args):
        if args and args[0] == "-b":
            return self._create_and_switch(args[1:])
        return self.git_switch(args)

    def git_merge(self, args):
        names = [a for a in args if not a.startswith("-")]
        if "-m" in args:
            names = [a for i, a in enumerate(args) if not a.startswith("-") and args[i - 1] != "-m"]
        if len(names) != 1 or names[0] not in self.branches:
            raise GitError("name an existing branch to merge into the current one")
        other = self.branches[names[0]]
        if self.index != self.tree or any(self.work.get(n) != v for n, v in self.tree.items()):
            raise GitError("commit your changes before merging")
        if other in self.ancestors(self.head):
            return "Already up to date."
        theirs = self.commits[other]["tree"]
        self.merged.append((names[0], self.branch))
        if self.head in self.ancestors(other):
            self.branches[self.branch] = other
            message = f"Updated {self.branch} with the commits from {names[0]}"
        else:
            base_id = next((c for c in self.ancestors(other) if c in self.ancestors(self.head)), None)
            base = self.commits[base_id]["tree"] if base_id else {}
            mine_changed = set(self.changed(base, self.tree))
            for n in self.changed(base, theirs):
                if n in mine_changed and theirs.get(n) != self.tree.get(n):
                    raise GitError(f"merge conflict in {n}. Both branches changed that file.")
                self.index[n] = theirs[n]
            self._commit(f"Merge branch '{names[0]}'", [self.head, other])
            message = f"Merged {names[0]} into {self.branch}"
        self.index = dict(self.tree)
        self.work.update(self.tree)
        return message

    def git_remote(self, args):
        if len(args) == 3 and args[0] == "add":
            self.remotes[args[1]] = args[2]
            return ""
        if args in ([], ["-v"]):
            return "\n".join(f"{k} {v}" for k, v in self.remotes.items())
        raise GitError("usage: git remote add NAME URL")

    def git_push(self, args):
        names = [a for a in args if not a.startswith("-")]
        remote = names[0] if names else "origin"
        branch = names[1] if len(names) > 1 else self.branch
        if remote not in self.remotes:
            raise GitError(f"'{remote}' is not a remote. Add it with 'git remote add'.")
        if branch not in self.branches:
            raise GitError(f"no branch named '{branch}'")
        self.pushed[branch] = self.branches[branch]
        return f"Pushed {branch} to {remote}"


def load(path="commands.txt", echo=False):
    repo = Repo()
    for number, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip().removeprefix("$ ")
        if not line or line.startswith("#"):
            continue
        if echo:
            print(f"$ {line}")
        try:
            out = repo.run(line)
        except GitError as exc:
            raise GitError(f"line {number}: {exc}")
        if out and echo:
            print(out)
    return repo


def preview(path="commands.txt"):
    if CHECKING:
        return
    try:
        load(path, echo=True)
    except GitError as exc:
        sys.stdout.flush()
        sys.stderr.write(f"Error on {exc}\n")
        sys.exit(1)
