"""Read Git blobs without requiring the Git executable in the PCB image."""
import ctypes as c
import shutil
import subprocess
from contextlib import contextmanager


# The log predates the ledger and PENDING. Start at their first joint snapshot.
START = "80f9ef8a05a94d347655824375135c22333c5292"


@contextmanager
def history(root):
    # Unrelated commits share blobs. Keep one copy per object across the walk.
    blobs = {}
    if shutil.which("git"):
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.PIPE)

        base = git("merge-base", "HEAD", "origin/main").decode().strip()

        def read(path, rev=base):
            entry = git("ls-tree", rev, "--", path)
            if not entry:
                return None
            oid = entry.split()[2].decode()
            if oid not in blobs:
                blobs[oid] = git("cat-file", "blob", oid)
            return blobs[oid]

        if git("merge-base", START, "HEAD").decode().strip() != START:
            raise OSError("protected history does not reach " + START)
        rows = git("rev-list", "--parents", "--ancestry-path", START + "..HEAD").decode().splitlines()
        graph = {child: parents for child, *parents in map(str.split, rows)}
        edges = [(parent, child) for child, parents in graph.items()
                 for parent in parents if parent == START or parent in graph]
        yield read, edges
        return

    # The pinned image ships libgit2 1.9. Keep all handles local to this call.
    lib = c.CDLL("libgit2.so.1.9")
    ptr = c.c_void_p
    lib.git_commit_parent_id.restype = ptr
    lib.git_object_id.restype = ptr
    lib.git_blob_rawcontent.restype = ptr
    lib.git_blob_rawsize.restype = c.c_int64

    def check(rc, what):
        if rc < 0:
            raise OSError(f"libgit2 {what} failed ({rc})")

    repo = ptr()
    lib.git_libgit2_init()
    try:
        check(lib.git_repository_open(c.byref(repo), bytes(root)), "open")

        def lookup(spec):
            obj = ptr()
            rc = lib.git_revparse_single(c.byref(obj), repo, spec.encode())
            if rc == -3 and ":" in spec:  # GIT_ENOTFOUND for a missing path
                return None
            check(rc, spec)
            return obj

        base = c.create_string_buffer(64)
        head = lookup("HEAD")
        main = lookup("refs/remotes/origin/main")
        try:
            sha = c.string_at(lib.git_object_id(head), 20).hex()
            check(lib.git_merge_base(base, repo, ptr(lib.git_object_id(head)),
                                     ptr(lib.git_object_id(main))), "merge-base")
        finally:
            lib.git_object_free(head)
            lib.git_object_free(main)

        def read(path, rev=base.raw[:20].hex()):
            obj = lookup(f"{rev}:{path}")
            if obj is None:
                return None
            try:
                if lib.git_object_type(obj) != 3:
                    raise OSError(f"{path} is not a Git blob")
                oid = c.string_at(lib.git_object_id(obj), 20)
                if oid not in blobs:
                    blobs[oid] = c.string_at(lib.git_blob_rawcontent(obj), lib.git_blob_rawsize(obj))
                return blobs[oid]
            finally:
                lib.git_object_free(obj)

        def parents(rev):
            commit = lookup(rev)
            try:
                return [c.string_at(lib.git_commit_parent_id(commit, i), 20).hex()
                        for i in range(lib.git_commit_parentcount(commit))]
            finally:
                lib.git_object_free(commit)

        def protected(rev):
            if rev == START:
                return True
            rc = lib.git_graph_descendant_of(repo, bytes.fromhex(rev), bytes.fromhex(START))
            check(rc, "protected ancestry")
            return bool(rc)

        # At merges only parents descended from START have the contract.
        if not protected(sha):
            raise OSError("protected history does not reach " + START)
        todo, seen, edges = [sha], {START}, []
        while todo:
            child = todo.pop()
            if child in seen:
                continue
            seen.add(child)
            previous = parents(child)
            if not previous:
                raise OSError("incomplete history at " + child)
            for parent in previous:
                if len(previous) == 1 or protected(parent):
                    edges.append((parent, child))
                    todo.append(parent)
        yield read, edges
    finally:
        lib.git_repository_free(repo)
        lib.git_libgit2_shutdown()
