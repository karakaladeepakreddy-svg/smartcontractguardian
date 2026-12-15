from pathlib import Path

from llm_agents.agents.generator import GeneratorAgent
from utils.function_identifiers import canonical_function_id, normalize_affected_functions, normalize_function_id


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "uploads" / "7f16cc9f-588e-4ae3-aad5-bccf0851b663_PastedContract.sol"


def make_target():
    source = SOURCE.read_text(encoding="utf-8")
    return {
        "filename": SOURCE.name,
        "contract_name": "UncheckedCallVulnerable",
        "functions": GeneratorAgent._source_functions(source),
        "public_members": GeneratorAgent._public_members(source),
        "pragma": GeneratorAgent._pragma(source),
        "constructor": GeneratorAgent._constructor_signature(source),
        "source": source,
    }


def finding():
    return {
        "vulnerability_type": "unchecked_low_level_calls",
        "affected_functions": ["pay(address,uint256)"],
    }


def test_payable_address_signature_uses_canonical_abi_type():
    assert canonical_function_id("pay", ["address payable", "uint256"]) == "pay(address,uint256)"
    assert "pay(address,uint256)" in make_target()["functions"]
    assert normalize_function_id("pay(address payable,uint256)") == "pay(address,uint256)"
    assert normalize_affected_functions(
        ["pay(address payable,uint256)"], {"pay(address,uint256)"}
    ) == ["pay(address,uint256)"]


def test_generator_selects_source_grounded_unchecked_pay_template():
    agent = GeneratorAgent.__new__(GeneratorAgent)
    target = make_target()
    code = agent._deterministic_poc(finding(), target)

    assert "contract RejectingRecipient" in code
    assert "receive() external payable { revert(\"reject payment\"); }" in code
    assert "target.deposit{value: seedDeposit}();" in code
    assert "target.pay(payable(address(recipient)), seedDeposit);" in code
    assert "target.call" not in code
    assert agent.validate_contract(code, finding(), target) == []


def test_unchecked_pay_validator_rejects_wrong_target_call_or_missing_pay():
    agent = GeneratorAgent.__new__(GeneratorAgent)
    target = make_target()
    code = agent._deterministic_poc(finding(), target)

    wrong_target_call = code.replace(
        "target.pay(payable(address(recipient)), seedDeposit);",
        "target.call(\"\");",
    )
    assert any("nonexistent target function or member: call" in error
               for error in agent.validate_contract(wrong_target_call, finding(), target))

    missing_pay = code.replace(
        "target.pay(payable(address(recipient)), seedDeposit);",
        "assertTrue(true);",
    )
    errors = agent.validate_contract(missing_pay, finding(), target)
    assert any("does not exercise affected function" in error for error in errors)
    assert any("unchecked pay PoC" in error for error in errors)


def test_pay_template_requires_ignored_failure_impact_assertions():
    agent = GeneratorAgent.__new__(GeneratorAgent)
    target = make_target()
    code = agent._deterministic_poc(finding(), target)
    no_credit_change = code.replace("assertEq(target.credits(caller), 0);", "assertEq(target.credits(caller), creditBefore);")
    errors = agent.validate_contract(no_credit_change, finding(), target)
    assert any("unchecked pay PoC" in error for error in errors)


def test_generated_unchecked_pay_poc_passes_real_forge(tmp_path):
    import os
    import shutil
    import subprocess

    import pytest

    forge = shutil.which("forge")
    solc = shutil.which("solc")
    if not forge or not solc:
        pytest.skip("Forge and solc are required")

    root = tmp_path / "forge"
    (root / "src").mkdir(parents=True)
    (root / "test").mkdir()
    shutil.copy2(SOURCE, root / "src" / SOURCE.name)
    shutil.copy2(ROOT / "exploit" / "test" / "basetest.sol", root / "test" / "basetest.sol")
    shutil.copytree(ROOT / "exploit" / "lib", root / "lib")
    code = GeneratorAgent.__new__(GeneratorAgent)._deterministic_poc(finding(), make_target())
    (root / "test" / "UncheckedCall.t.sol").write_text(code, encoding="utf-8")
    (root / "foundry.toml").write_text(
        '[profile.default]\nsrc="src"\ntest="test"\nlibs=["lib"]\n', encoding="utf-8"
    )
    result = subprocess.run(
        [forge, "test", "--no-cache", "--use", solc, "-vv"], cwd=root,
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
        env={**os.environ, "HOME": os.environ.get("USERPROFILE", str(tmp_path))},
    )
    assert result.returncode == 0, result.stdout + (result.stderr or "")
    assert "1 passed" in result.stdout
