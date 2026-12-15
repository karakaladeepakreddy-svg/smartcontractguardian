from pathlib import Path

from llm_agents.agents.generator import GeneratorAgent


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "uploads" / "2f09201e-dfd5-4478-9136-7bad9e26ef7a_PastedContract.sol"


def target():
    source = SOURCE.read_text(encoding="utf-8")
    return {
        "filename": SOURCE.name,
        "contract_name": "ReentrancyVulnerable",
        "functions": GeneratorAgent._source_functions(source),
        "public_members": GeneratorAgent._public_members(source),
        "pragma": GeneratorAgent._pragma(source),
        "constructor": GeneratorAgent._constructor_signature(source),
        "source": source,
    }


def finding():
    return {"vulnerability_type": "REENTRANCY", "affected_functions": ["withdraw"]}


def test_exact_contract_template_reenters_withdraw_and_proves_excess_withdrawal():
    agent = GeneratorAgent.__new__(GeneratorAgent)
    code = agent._deterministic_poc(finding(), target())

    assert "target.withdraw();" in code
    assert "receive() external payable" in code
    assert "target.deposit{value: amount}();" in code
    assert "target.withdraw();" in code
    assert "vm.deal(address(target), 2 ether);" in code
    assert "uint256 receiverBalanceBefore = address(receiver).balance;" in code
    assert "uint256 seedDeposit = 1 ether;" in code
    assert "vm.prank(attacker);\n        receiver.attack{value: seedDeposit}();" in code
    assert "uint256 receiverPayout = address(receiver).balance - receiverBalanceBefore;" in code
    assert "assertGt(receiverPayout, seedDeposit);" in code
    assert "initialDeposit" not in code
    assert agent._validation_mode(finding(), target()) == "executable"
    assert agent.validate_contract(code, finding(), target()) == []


def test_rejects_single_withdraw_without_callback_reentry():
    agent = GeneratorAgent.__new__(GeneratorAgent)
    code = agent._deterministic_poc(finding(), target())
    code = code.replace("            target.withdraw();", "            // removed nested call")
    errors = agent.validate_contract(code, finding(), target())
    assert any("callback/fallback" in error for error in errors)


def test_rejects_reentrancy_candidate_without_excess_payout_oracle():
    agent = GeneratorAgent.__new__(GeneratorAgent)
    code = agent._deterministic_poc(finding(), target())
    code = code.replace("        assertGt(receiverPayout, seedDeposit);", "")
    errors = agent.validate_contract(code, finding(), target())
    assert any("payout exceeds the seed deposit" in error for error in errors)


def test_rejects_passing_test_without_excess_withdrawal_evidence():
    agent = GeneratorAgent.__new__(GeneratorAgent)
    code = agent._deterministic_poc(finding(), target())
    mutated_target = target()
    mutated_target["source"] = mutated_target["source"].replace(
        "balances[msg.sender] = 0;", "unchecked { balances[msg.sender] -= amount; }"
    )
    mutated_finding = finding()
    mutated_finding["affected_functions"] = ["withdraw()"]
    code = agent._deterministic_poc(mutated_finding, mutated_target)
    code = code.replace("        assertGt(receiverPayout, seedDeposit);", "")
    errors = agent.validate_contract(code, mutated_finding, mutated_target)
    assert any("payout exceeds the seed deposit" in error for error in errors)


def test_generated_forge_poc_executes_real_withdrawal_callback_and_gain(tmp_path):
    import shutil
    import subprocess

    import pytest

    if not shutil.which("forge"):
        pytest.skip("Forge is not installed")
    from llm_agents.agents.generator import GeneratorAgent

    root = tmp_path / "forge"
    (root / "src").mkdir(parents=True)
    (root / "test").mkdir()
    shutil.copy2(SOURCE, root / "src" / SOURCE.name)
    base = ROOT / "exploit" / "test" / "basetest.sol"
    shutil.copy2(base, root / "test" / "basetest.sol")
    t = target()
    t["filename"] = SOURCE.name
    code = GeneratorAgent.__new__(GeneratorAgent)._deterministic_poc(finding(), t)
    (root / "test" / "Reentrancy.t.sol").write_text(code, encoding="utf-8")
    (root / "foundry.toml").write_text(
        '[profile.default]\nsrc="src"\ntest="test"\nlibs=["lib"]\n', encoding="utf-8"
    )
    shutil.copytree(ROOT / "exploit" / "lib", root / "lib")
    result = subprocess.run(
        ["forge", "test", "--no-cache", "--use", shutil.which("solc"), "-vv"], cwd=root,
        text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=180,
        env={**__import__("os").environ, "HOME": __import__("os").environ.get("USERPROFILE", str(tmp_path))},
    )
    assert result.returncode == 0, result.stdout + (result.stderr or "")

    disabled_reentry = code.replace("            target.withdraw();", "            // callback deliberately does not re-enter")
    (root / "test" / "Reentrancy.t.sol").write_text(disabled_reentry, encoding="utf-8")
    failed = subprocess.run(
        ["forge", "test", "--no-cache", "--use", shutil.which("solc"), "-vv"], cwd=root,
        text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=180,
        env={**__import__("os").environ, "HOME": __import__("os").environ.get("USERPROFILE", str(tmp_path))},
    )
    assert failed.returncode != 0
    assert "assertion failed" in failed.stdout.lower()

    no_impact = code.replace(
        "uint256 receiverPayout = address(receiver).balance - receiverBalanceBefore;",
        "uint256 receiverPayout = seedDeposit;",
    )
    (root / "test" / "Reentrancy.t.sol").write_text(no_impact, encoding="utf-8")
    failed_impact = subprocess.run(
        ["forge", "test", "--no-cache", "--use", shutil.which("solc"), "-vv"], cwd=root,
        text=True, encoding="utf-8", errors="replace", capture_output=True, timeout=180,
        env={**__import__("os").environ, "HOME": __import__("os").environ.get("USERPROFILE", str(tmp_path))},
    )
    assert failed_impact.returncode != 0

