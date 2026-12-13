"""Configure resource limits before importing generated test modules."""
import ctypes
import errno
import resource
import sys


def restrict_syscalls() -> None:
    seccomp = ctypes.CDLL("libseccomp.so.2")
    seccomp.seccomp_init.argtypes = [ctypes.c_uint32]
    seccomp.seccomp_init.restype = ctypes.c_void_p
    seccomp.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
    seccomp.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    seccomp.seccomp_load.argtypes = [ctypes.c_void_p]
    seccomp.seccomp_release.argtypes = [ctypes.c_void_p]
    context = seccomp.seccomp_init(0x7FFF0000)
    if not context:
        raise RuntimeError("Could not initialize the worker syscall filter")
    try:
        deny = 0x00050000 | errno.EPERM
        for name in ("socket", "socketpair", "execve", "execveat", "fork", "vfork", "ptrace", "kill",
                     "tkill", "tgkill", "setsid", "setpgid", "process_vm_readv", "process_vm_writev"):
            number = seccomp.seccomp_syscall_resolve_name(name.encode())
            if number >= 0 and seccomp.seccomp_rule_add(context, deny, number, 0):
                raise RuntimeError("Could not configure the worker syscall filter")
        if seccomp.seccomp_load(context):
            raise RuntimeError("Could not enable the worker syscall filter")
    finally:
        seccomp.seccomp_release(context)


def main() -> int:
    resource.setrlimit(resource.RLIMIT_CPU, (9, 10))
    resource.setrlimit(resource.RLIMIT_FSIZE, (64 * 1024, 64 * 1024))
    resource.setrlimit(resource.RLIMIT_NOFILE, (64, 64))
    if sys.platform.startswith("linux"):
        resource.setrlimit(resource.RLIMIT_AS, (768 * 1024**2, 768 * 1024**2))
        restrict_syscalls()
    sys.path.insert(0, sys.argv[1])
    import pytest

    class RequireExecutedTests:
        def pytest_sessionfinish(self, session, exitstatus):
            reporter = session.config.pluginmanager.get_plugin("terminalreporter")
            if exitstatus == 0 and (
                not reporter.stats.get("passed")
                or any(reporter.stats.get(key) for key in ("skipped", "xfailed", "xpassed", "deselected"))
            ):
                reporter.write_line("QA requires every collected test to run and pass.")
                session.exitstatus = pytest.ExitCode.TESTS_FAILED

    return pytest.main(
        ["-q", "-rA", "--color=no", "--tb=short", "-p", "no:cacheprovider", "test_solution.py"],
        plugins=[RequireExecutedTests()],
    )


if __name__ == "__main__":
    raise SystemExit(main())
