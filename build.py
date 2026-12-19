import subprocess, pathlib, os, json

source = (
    "\n".join(
        pathlib.Path(f).read_text(encoding="utf-8")
        for f in ["features.py", "sms_model.py", "multilingual.py", "language_weights.py", "detector.py", "linked.py", "watch.py"]
    )
    .replace("from watch import watch_request", "")
    .replace("from linked import compare", "")
    .replace("from detector import scan, credit_claim", "")
    .replace("from features import features", "")
    .replace("from multilingual import lang_features", "")
    .replace("from language_weights import language_score", "")
    .replace("from sms_model import sms_vote", "")
)
template = (
    pathlib.Path("template.yaml")
    .read_text(encoding="utf-8")
    .replace(
        "          # INSERT",
        "\n".join("          " + line for line in source.splitlines()),
    )
)
pathlib.Path("inline.yaml").write_text(template, encoding="utf-8")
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
    env={
        "PATH": os.environ["PATH"],
        "LANG": "C.UTF-8",
        "AWS_CONFIG_FILE": os.devnull,
        "AWS_SHARED_CREDENTIALS_FILE": os.devnull,
        "AWS_EC2_METADATA_DISABLED": "true",
    },
    stdout=subprocess.PIPE,
    check=True,
)

package = json.loads(pathlib.Path("packaged.json").read_text(encoding="utf-8"))
bundled = package["Resources"]["Detector"]["Properties"]["Code"]["ZipFile"]
compile(bundled, "index.py", "exec")
pathlib.Path(".runtime").mkdir(exist_ok=True)
pathlib.Path(".runtime/index.py").write_text(bundled, encoding="utf-8")

print("Packaged the Lambda handler locally in .runtime/index.py.")
