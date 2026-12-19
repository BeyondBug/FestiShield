"""Build the Lambda bundle, start AWS local tools and serve FestiShield on Linux."""

import os
import sys
import subprocess
from pathlib import Path
from ipaddress import ip_address


def local_endpoint():
    container = subprocess.check_output(
        ["docker", "compose", "ps", "-q", "detector"], text=True
    ).strip()
    if not container:
        raise RuntimeError("Start the stack with python3 local_stack.py")
    address = ip_address(
        subprocess.check_output(
            [
                "docker",
                "inspect",
                container,
                "--format",
                '{{(index .NetworkSettings.Networks "festishield_private").IPAddress}}',
            ],
            text=True,
        ).strip()
    )
    if address.version != 4 or not address.is_private:
        raise RuntimeError("Expected a private IPv4 Docker network")
    return f"http://{address}:8080"


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent)
    subprocess.run([sys.executable, "build.py"], check=True)
    subprocess.run(
        [
            "docker",
            "compose",
            "up",
            "-d",
            "--wait",
            "--wait-timeout",
            "90",
            "--force-recreate",
            "detector",
        ],
        check=True,
    )
    print("Private Docker bridge:", local_endpoint(), flush=True)
    if "--build-only" not in sys.argv:
        os.execv(sys.executable, [sys.executable, "app.py", "--aws-local"])
