from detector import scan
import sys


def report(message):
    r = scan(message)
    lines = [r["level"] + "  /  " + r["context"], "Text classifier  •  " + r["model"]]
    for h in r["hits"]:
        lines.extend([h["title"] + "  /  " + h["quote"], h["why"]])
    return "\n".join(
        lines + ["Next step", r["step"], "A scan cannot verify the sender."]
    )


if __name__ == "__main__":
    try:
        print(report(sys.stdin.read(4001)))
    except ValueError:
        sys.exit("Enter 1–4,000 characters.")
