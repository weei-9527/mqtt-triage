"""Run the same synthetic cases against either tool mode."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    cases = json.loads((root / "examples" / "expected.json").read_text())
    passed = 0
    for name, expected in cases.items():
        cmd = [sys.executable, str(root / "mqtt_triage.py"), str(root / "examples" / name)]
        if args.live:
            cmd.append("--live")
        result = subprocess.run(cmd, capture_output=True, text=True, check=False)
        actual = (json.loads(result.stdout)["cause"] if result.returncode == 0
                  else result.stderr.strip())
        ok = expected == actual
        passed += ok
        print(f"{'PASS' if ok else 'FAIL'} {name}: expected {expected}; got {actual}")
    print(f"{passed}/{len(cases)} cases passed ({'model' if args.live else 'offline'} mode)")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
