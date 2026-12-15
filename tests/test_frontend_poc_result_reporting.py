import pytest

from frontend_poc import app as frontend_app


@pytest.mark.parametrize("result", [
    {
        "rechecked_vulnerabilities": [{"vulnerability_type": "business_logic"}],
        "generated_pocs": [{
            "exploit_plan": {"execution_steps": ["Reopen a milestone"]},
            "poc_status": "skipped",
            "poc_status_reason": "PoC generation was skipped by configuration.",
        }],
    },
    {
        "status": "no_vulnerability_found",
        "rechecked_vulnerabilities": [],
        "generated_pocs": [],
        "poc_status": {
            "status": "skipped",
            "reason": "PoC generation was skipped because no findings were available.",
        },
    },
    {
        "rechecked_vulnerabilities": [],
        "generated_pocs": [],
        "poc_status": {
            "status": "skipped",
            "reason": "PoC generation was skipped because no verified findings were eligible.",
        },
    },
    {
        "rechecked_vulnerabilities": [{"vulnerability_type": "access_control"}],
        "generated_pocs": [{"poc_data": {
            "exploit_code": "contract Proof {}",
            "execution_results": {
                "success": True, "impact_verified": True, "compiled": True,
                "executed": True, "execution_returncode": 0, "runner_state": "PASSED",
            },
        }}],
    },
    {
        "rechecked_vulnerabilities": [{"vulnerability_type": "business_logic"}],
        "generated_pocs": [{"exploit_plan": {"execution_steps": ["Call function"]}}],
    },
])
def test_results_endpoint_preserves_poc_reporting_for_panel(monkeypatch, result):
    job_id = "poc-reporting-status"
    monkeypatch.setitem(frontend_app.jobs, job_id, {"status": "completed", "results": result})

    response = frontend_app.app.test_client().get(f"/api/results/{job_id}")

    assert response.status_code == 200
    assert response.get_json()["results"] == result
