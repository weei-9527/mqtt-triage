# MQTT Triage

A read-only, evidence-grounded CLI for the moment Home Assistant cannot connect to its MQTT broker. It distinguishes broker downtime, a network path issue, authentication rejection, and cases where evidence is insufficient.

It does not connect to MQTT, run commands on hosts, make repairs, or ingest raw logs. A successful CONNECT does not prove topic access or message delivery.

## Try it in 30 seconds

Python 3.10+, standard library only. No account or network needed for the offline demo.

~~~sh
python3 mqtt_triage.py examples/auth_rejected.json
python3 eval_cases.py
python3 -m unittest -v
~~~

~~~json
{
  "mode": "offline",
  "cause": "authentication",
  "evidence": {
    "tcp_from_client": "reachable",
    "mqtt_connect": "auth_rejected"
  },
  "next_check": "Verify the Home Assistant MQTT credentials and the broker's listener/auth settings locally."
}
~~~

The offline path is a deterministic baseline, not AI. To compare the same cases against a configured model, run the commands below.

## Model mode

Set `MQTT_TRIAGE_BASE_URL` to a trusted Chat Completions-compatible base URL (usually ending in `/v1`) and `MQTT_TRIAGE_MODEL` to a model that endpoint serves. Set `MQTT_TRIAGE_API_KEY` in the shell environment if the endpoint requires authentication. Never commit a key. HTTP is allowed only on loopback; other hosts require HTTPS. Requests don't follow redirects. The provider needs to return plain JSON, not a fenced Markdown block.

~~~sh
export MQTT_TRIAGE_BASE_URL='http://127.0.0.1:8080/v1'
export MQTT_TRIAGE_MODEL='replace-with-your-model'
python3 mqtt_triage.py examples/auth_rejected.json --live
python3 eval_cases.py --live  # one request per fixture, may incur costs
~~~

The example URL is a placeholder for your own running server. `--live` sends the enum-valued observations and the classification prompt to the configured provider; malformed inputs are rejected before any request. Provider failures and unsupported answers return a nonzero exit status, not a fabricated diagnosis.

## Gather observations

Use observations from the **same incident, client, broker and listener**. Missing fields are `unknown`. Don't use an MQTT timeout alone as proof of failed TCP. Don't identify an arbitrary application error as `auth_rejected`: use an explicit broker/CONNECT authentication rejection.

| Field | Allowed values | Where to check |
| --- | --- | --- |
| `broker_process` | `running`, `stopped`, `unknown` | Broker container or service status |
| `tcp_from_client` | `reachable`, `unreachable`, `unknown` | TCP reachability from Home Assistant's network context |
| `mqtt_connect` | `accepted`, `auth_rejected`, `no_response`, `unknown` | The client's connection result or broker's corresponding log entry |

## How it works

1. Represent observations as a strict whitelist of fields and values. No arbitrary strings, hostnames, usernames or log lines enter the prompt.
2. Ask the model for a cause and the names of the observations it relied on. Compare its answers against the offline baseline on the same fixtures.
3. Validate every reference and the required evidence for the cause. Contradictory observations cannot support a positive diagnosis. The CLI renders an allowlisted next check; the model never issues commands.

These small synthetic fixtures smoke-test the contract and abstention behavior; they do not establish accuracy on production incidents or show that a model beats rules. For this small signal set, rules are usually the right default. The next experiment is to add more ambiguous, labeled incident fixtures and see if a model improves triage before adding any read-only collectors.

[中文快速开始](README.zh-CN.md) · MIT License
