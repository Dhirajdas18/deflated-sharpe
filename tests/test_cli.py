from dsr import cli


def test_cli_imports():
    assert callable(cli.main)
