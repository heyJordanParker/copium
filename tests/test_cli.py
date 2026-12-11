import subprocess


def test_console_script_prints_help():
    result = subprocess.run(["copium", "--help"], capture_output=True, text=True)
    assert result.returncode == 0
    assert "usage: copium" in result.stdout
