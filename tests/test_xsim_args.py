"""Vivado's Windows tools are .bat wrappers: cmd.exe splits arguments at '='."""

from veriloop.xsim_check import _bat_safe


def test_plusargs_with_equals_are_quoted_for_bat_wrappers():
    cmd = ["C:/AMD/Vivado/bin/xsim.bat", "vl_snap", "-R", "-testplusarg", "SEED=1", "-testplusarg", "NONCE=ab"]
    assert _bat_safe(cmd) == [
        "C:/AMD/Vivado/bin/xsim.bat",
        "vl_snap",
        "-R",
        "-testplusarg",
        '"SEED=1"',
        "-testplusarg",
        '"NONCE=ab"',
    ]


def test_real_executables_are_left_alone():
    cmd = ["/opt/Xilinx/bin/xsim", "vl_snap", "-testplusarg", "SEED=1"]
    assert _bat_safe(cmd) == cmd
