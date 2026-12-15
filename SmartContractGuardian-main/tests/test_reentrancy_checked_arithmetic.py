from pathlib import Path
from types import SimpleNamespace

from llm_agents.agents.generator import GeneratorAgent
from llm_agents.agents.runner import ExploitRunner


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "uploads" / "4ae57ae1-5b2f-4f75-b659-8e12a611c84f_PastedContract.sol"


def target():
    source = SOURCE.read_text(encoding="utf-8")
    return {
        "filename": SOURCE.name,
        "contract_name": "ReentrancyVault",
        "functions": GeneratorAgent._source_functions(source),
        "public_members": GeneratorAgent._public_members(source),
        "pragma": GeneratorAgent._pragma(source),
        "constructor": GeneratorAgent._constructor_signature(source),
        "source": source,
    }


def finding():
    return {"vulnerability_type": "reentrancy", "affected_functions": ["withdraw(uint256)"]}


def test_checked_withdrawal_template_expects_underflow_and_reports_no_exploit():
    agent = GeneratorAgent.__new__(GeneratorAgent)
    t = target()
    code = agent._deterministic_poc(finding(), t)

    assert agent._validation_mode(finding(), t) == "regression"
    assert "target.withdraw(amount);" in code
    assert 'vm.expectRevert(abi.encodeWithSignature("Panic(uint256)", 0x11));' in code
    assert "assertEq(address(receiver).balance, receiverBalanceBefore);" in code
    assert "assertEq(address(target).balance, targetBalanceBefore);" in code
    assert "assertEq(target.balances(address(receiver)), 0);" in code
    assert agent.validate_contract(code, finding(), t) == []


def test_checked_arithmetic_revert_is_never_counted_as_exploit_success():
    runner = ExploitRunner.__new__(ExploitRunner)
    result = runner._result(
        compile_result={"compiled": True},
        execution_result={"executed": True, "success": True, "impact_verified": False},
        runner_state="NOT_DEMONSTRATED",
    )
    assert result["compiled"] is True
    assert result["executed"] is True
    assert result["success"] is False
    assert result["impact_verified"] is False
    assert result["runner_state"] == "NOT_DEMONSTRATED"


def test_runner_reports_expected_panic_as_not_demonstrated(tmp_path):
    candidate = tmp_path / "PoC.t.sol"
    candidate.write_text(
        'vm.expectRevert(abi.encodeWithSignature("Panic(uint256)", 0x11));',
        encoding="utf-8",
    )
    runner = ExploitRunner.__new__(ExploitRunner)
    runner.max_retries = 0
    runner.validator = SimpleNamespace(compile_candidate=lambda *_args, **_kwargs: {
        "compiled": True, "compile_error": "", "stdout": "", "stderr": "",
        "output": "", "compile_time": 0.01,
    })
    runner._execute_test = lambda *_args: {
        "executed": True, "success": True, "is_timeout": False,
        "runtime_error": "", "stdout": "1 passed", "stderr": "", "output": "1 passed",
        "execution_time": 0.01, "gas_used": None, "execution_trace": "1 passed",
        "returncode": 0, "failure_reason": "",
    }
    runner._cleanup_job_workspace = lambda _path: None
    result = runner.run_and_fix_exploit({
        "exploit_file": str(candidate), "poc_strategy": "regression",
        "vulnerability": {"vulnerability_type": "reentrancy"},
    })

    assert result["runner_state"] == "NOT_DEMONSTRATED"
    assert result["success"] is False and result["impact_verified"] is False
    assert "panic 0x11 confirmed" in result["runtime_error"]
    assert "transaction rolled back" in result["runtime_error"]


def test_checked_arithmetic_regression_passes_forge_without_claiming_profit(tmp_path):
    import os
    import shutil
    import subprocess

    import pytest

    forge, solc = shutil.which("forge"), shutil.which("solc")
    if not forge or not solc:
        pytest.skip("Forge and solc are required")

    root = tmp_path / "forge"
    (root / "src").mkdir(parents=True)
    (root / "test").mkdir()
    shutil.copy2(SOURCE, root / "src" / SOURCE.name)
    shutil.copy2(ROOT / "exploit" / "test" / "basetest.sol", root / "test" / "basetest.sol")
    shutil.copytree(ROOT / "exploit" / "lib", root / "lib")
    code = GeneratorAgent.__new__(GeneratorAgent)._deterministic_poc(finding(), target())
    (root / "test" / "ReentrancyVault.t.sol").write_text(code, encoding="utf-8")
    (root / "foundry.toml").write_text(
        '[profile.default]\nsrc="src"\ntest="test"\nlibs=["lib"]\n', encoding="utf-8"
    )
    result = subprocess.run(
        [forge, "test", "--no-cache", "--use", solc, "-vv"], cwd=root,
        text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=180,
        env={**os.environ, "HOME": os.environ.get("USERPROFILE", str(tmp_path))},
    )
    assert result.returncode == 0, result.stdout + (result.stderr or "")
    assert "1 passed" in result.stdout

    uncaught = code.replace(
        '        vm.expectRevert(abi.encodeWithSignature("Panic(uint256)", 0x11));\n',
        "",
    )
    (root / "test" / "ReentrancyVault.t.sol").write_text(uncaught, encoding="utf-8")
    failed = subprocess.run(
        [forge, "test", "--no-cache", "--use", solc, "-vv"], cwd=root,
        text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=180,
        env={**os.environ, "HOME": os.environ.get("USERPROFILE", str(tmp_path))},
    )
    assert failed.returncode != 0
    assert "panic: arithmetic underflow or overflow (0x11)" in failed.stdout.lower()
