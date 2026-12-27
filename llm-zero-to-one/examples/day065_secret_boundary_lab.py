"""In-memory classroom only: no real environment read, secret store or network."""
import json

KEY_NAME = "DEMO_SERVICE_KEY"


def prepare_request(environment):
    value = environment.get(KEY_NAME)
    if value is None:
        raise ValueError("missing_configuration")
    # This is a classroom token-shape policy, not provider authentication.
    if (not isinstance(value, str) or not 1 <= len(value) <= 4096
            or any(not 33 <= ord(ch) <= 126 for ch in value)
            or value in {"REPLACE_ME", "YOUR_API_KEY"}):
        raise ValueError("invalid_configuration")
    private_headers = {"X-API-Key": value}
    public = {"configured": True, "transport": "header_only", "actions_executed": False}
    return private_headers, public


def main():
    fake = "CLASSROOM-ONLY-NOT-A-SECRET"
    headers, status = prepare_request({KEY_NAME: fake})
    assert headers["X-API-Key"] == fake
    assert fake not in json.dumps(status)
    print("public:", json.dumps(status, sort_keys=True))
    for label, env in [
        ("missing", {}), ("blank", {KEY_NAME: ""}),
        ("whitespace", {KEY_NAME: " fake "}),
        ("placeholder", {KEY_NAME: "REPLACE_ME"})]:
        try:
            prepare_request(env)
        except ValueError as error:
            print(label + ":", str(error))


if __name__ == "__main__":
    main()
