"""A function-local ``from x import name`` makes ``name`` local to the WHOLE function: if the same name is also imported at module level
and used in another branch of ``main()``, that branch fails with UnboundLocalError.  This happened with ``load_design`` in the
``assumptions-check`` branch (2026-11-21 to 2026-11-23: bugs-check, repair-plan, equiv and others were broken until found)."""

import ast
from pathlib import Path


def test_no_local_import_shadows_a_module_level_name_in_main():
    tree = ast.parse((Path(__file__).resolve().parent.parent / "veriloop" / "__main__.py").read_text(encoding="utf-8"))
    top = {a.asname or a.name for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    shadow = sorted(
        {a.asname or a.name for n in ast.walk(main) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
        & top
    )
    assert not shadow, f"function-local imports shadow module-level names in main(): {shadow}"
