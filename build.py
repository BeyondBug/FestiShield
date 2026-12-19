import subprocess, pathlib

source = (
    "\n".join(
        pathlib.Path(f).read_text()
        for f in ["features.py", "sms_model.py", "detector.py", "linked.py"]
    )
    .replace("from linked import compare", "")
    .replace("from detector import scan, instructions", "")
    .replace("from features import features", "")
    .replace("from sms_model import sms_vote", "")
)
template = (
    pathlib.Path("template.yaml")
    .read_text()
    .replace(
        "          # INSERT",
        "\n".join("          " + line for line in source.splitlines()),
    )
)
pathlib.Path("inline.yaml").write_text(template)
subprocess.run(
    [
        "aws",
        "cloudformation",
        "package",
        "--template-file",
        "inline.yaml",
        "--s3-bucket",
        "festishield-unused-inline",
        "--output-template-file",
        "packaged.json",
        "--use-json",
        "--region",
        "ap-south-1",
        "--no-sign-request",
    ],
    check=True,
)
