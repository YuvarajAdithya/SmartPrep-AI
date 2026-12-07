"""Static repository checks. These do not replace Docker or infrastructure runtime checks."""

import json
from pathlib import Path

import yaml
from openapi_spec_validator import validate

ROOT = Path(__file__).resolve().parents[1]


def main():
    compose = yaml.safe_load((ROOT / "compose.yaml").read_text(encoding="utf-8"))
    services = compose["services"]
    assert compose["networks"]["data"]["internal"] is True
    assert "frontend" in services["api"]["networks"]
    assert services["web"]["networks"] == ["frontend"]
    assert services["ollama"]["environment"]["OLLAMA_NO_CLOUD"] == "1"
    for name in ["mysql", "redis", "worker", "ollama", "migrate"]:
        assert "ports" not in services[name], f"Unexpected public port on {name}"
    for name in ["api", "web"]:
        assert all(port.startswith("127.0.0.1:") for port in services[name]["ports"])
    for name in ["api", "worker", "migrate", "web", "ollama"]:
        assert services[name]["cap_drop"] == ["ALL"]
        assert services[name]["read_only"] is True
        assert len(services[name]["tmpfs"]) == 1
        assert services[name]["tmpfs"][0].startswith("/tmp:rw,noexec,nosuid,size=")
        assert "no-new-privileges:true" in services[name]["security_opt"]
    assert services["mysql"]["cap_drop"] == ["ALL"]
    assert services["mysql"]["build"] == "./infra/mysql"
    assert services["ollama"]["build"] == "./infra/ollama"
    assert "docker.sock" not in (ROOT / "compose.yaml").read_text()
    assert services["api"]["depends_on"]["migrate"]["condition"] == "service_completed_successfully"
    assert (
        services["worker"]["depends_on"]["migrate"]["condition"] == "service_completed_successfully"
    )
    print("PASS: Compose static isolation, loopback and startup assertions")
    for path in (ROOT / ".github/workflows").glob("*.yml"):
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert workflow["permissions"] == {"contents": "read"}
        assert workflow["jobs"]
        for job in workflow["jobs"].values():
            for step in job["steps"]:
                if "uses" in step:
                    revision = step["uses"].split("@", 1)[1]
                    assert len(revision) == 40, "Actions must be pinned to a reviewed commit"
        print(f"PASS: {path.name} YAML, read-only permissions and action pins")
    spec = yaml.safe_load((ROOT / "docs/openapi.yaml").read_text(encoding="utf-8"))
    from smartprep import create_app

    app = create_app({"DATABASE_URL": ""})
    routes = {
        (rule.rule.replace("<", "{").replace(">", "}"), method.lower())
        for rule in app.url_map.iter_rules()
        if rule.rule.startswith("/api/v1/")
        for method in rule.methods - {"HEAD", "OPTIONS"}
    }
    assert routes == {
        (path, method)
        for path, operations in spec["paths"].items()
        for method in operations
        if method != "parameters"
    }
    assert spec["openapi"] == "3.1.0"
    validate(spec)
    print("PASS: OpenAPI 3.1 schema validation and endpoint inventory")
    catalog = json.loads((ROOT / "catalog/sources.json").read_text(encoding="utf-8"))
    assert len(catalog["sources"]) == 4
    assert all(source["rights_status"] == "link_only" for source in catalog["sources"])
    assert {source["kind"] for source in catalog["sources"]} == {"sheet", "study_plan", "tutorial"}
    print("PASS: Catalog source types and link-only rights boundary")
    from smartprep.dsa_release import approved_release

    release = approved_release()
    assert {source["key"] for source in release["sources"]} == {
        source["key"] for source in catalog["sources"]
    }
    print("PASS: DSA release digest and reviewed link-only records")


if __name__ == "__main__":
    main()
