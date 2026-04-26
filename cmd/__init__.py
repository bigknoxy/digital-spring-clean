# Package shim for CLI. Provide a minimal Cmd class so stdlib imports that expect cmd.Cmd
# work when the 'cmd' name is shadowed by this package during tests/plugins.
class Cmd:
    """Minimal placeholder matching stdlib.cmd.Cmd interface used by pdb.

    This is a tiny shim to avoid test/plugin import failures where the stdlib `cmd` module is
    expected to provide a `Cmd` base class (e.g. when pdb subclasses it).
    """

    def __init__(self, *args, **kwargs):
        pass


__all__ = ["Cmd"]
