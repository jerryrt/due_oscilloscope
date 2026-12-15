"""Read Git blobs without requiring the Git executable in the PCB image."""
import ctypes as c
import shutil
import subprocess
from contextlib import contextmanager


@contextmanager
def history(root):
    if shutil.which("git"):
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=root, stderr=subprocess.PIPE)

        base = git("merge-base", "HEAD", "origin/main").decode().strip()

        def read(path, rev=base):
            if git("ls-tree", rev, "--", path):
                return git("show", f"{rev}:{path}")
            return None

        yield read
        return

    # The pinned image ships libgit2 1.9. Keep all handles local to this call.
    lib = c.CDLL("libgit2.so.1.9")
    ptr = c.c_void_p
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
                return c.string_at(lib.git_blob_rawcontent(obj), lib.git_blob_rawsize(obj))
            finally:
                lib.git_object_free(obj)

        yield read
    finally:
        lib.git_repository_free(repo)
        lib.git_libgit2_shutdown()
