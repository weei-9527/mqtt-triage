# MQTT Triage

[中文快速开始](README.zh-CN.md) · [MIT License](LICENSE)

**Home Assistant can't connect to MQTT. Is the broker down, is the port unreachable, or did the broker reject authentication?**

MQTT Triage is a read-only Python CLI. Give it three observations from the same connection attempt; it tells you what they support and what to check next. No credentials, raw logs, or access to your Home Assistant instance required.

## Run the demo

Requires Python 3.10+. No packages to install, no API key, and no network calls after cloning in offline mode.

~~~sh
git clone https://github.com/weei-9527/mqtt-triage.git
cd mqtt-triage
python3 mqtt_triage.py examples/auth_rejected.json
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

TCP reached the broker and MQTT returned an authentication rejection. Check the credentials and listener settings before restarting anything.

| Try another example | What it shows |
| --- | --- |
| [Broker stopped](examples/broker_stopped.json) | The broker process is stopped. Start by checking service state and startup logs. |
| [Network path](examples/network_path.json) | The broker is running, but the client can't reach its TCP port. |
| [TCP works, MQTT times out](examples/tcp_ok_mqtt_times_out.json) | A timeout alone doesn't prove a network or authentication problem. |
| [Contradictory observations](examples/contradiction.json) | The tool answers `insufficient` rather than forcing a diagnosis. |

The CLI doesn't connect to a broker, run host commands, or perform repairs. It only covers the connection step: a successful CONNECT does not prove topic access or message delivery.

## Optional model mode

The default mode is a deterministic rules baseline, not AI. Use model mode to compare a model with that baseline on the same inputs.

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

## Run the checks

~~~sh
python3 -m unittest -v
python3 eval_cases.py
~~~

## Contribute a missing case

Found a connection failure this tool can't distinguish? [Open an issue](https://github.com/weei-9527/mqtt-triage/issues) with the three observation values, the expected result, and how you confirmed it. Please don't include real hostnames, credentials, IP addresses or raw logs.

If it helped you narrow down an MQTT failure, a Star helps other Home Assistant users find the project.
