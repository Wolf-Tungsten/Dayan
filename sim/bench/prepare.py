import json
import re
import sys
from pathlib import Path


def inline_eru(text):
    body, count = re.subn(r"smul19b_9b_x_10b\((\w+), (\w+)\)", r"($signed(\1) * $signed(\2))", text)
    if count != 8:
        raise ValueError("unexpected ERU signed multiply implementation")
    return body


def normalize(name, text):
    if name == "dayan_fast_eru.sv":
        return inline_eru(text)
    if name == "plusarg_reader.v":
        text, count = re.subn(r"`ifdef SYNTHESIS\s+assign out = DEFAULT;.*?`endif",
                              "assign out = DEFAULT;", text, flags=re.S)
        if count != 1:
            raise ValueError("unexpected plusarg_reader")
    if name == "ClockGate.sv":
        text = re.sub(r"`ifdef SYNTHESIS.*?`else\n(.*?)`endif", r"\1", text, flags=re.S)
        text = re.sub(r"\n+", "\n", re.sub(r"//[^\n]*", "", text)).strip()
        if "assign Q = CK & EN;" not in text:
            raise ValueError("unexpected ClockGate")
    return text


def prepare_firrtl(source, output):
    output.write(source.readline())
    circuit = source.readline()
    if not circuit.endswith(":%[[\n"):
        raise ValueError("expected inline FIRRTL annotations")
    header = []
    for line in source:
        if line.strip() == "]]":
            break
        header.append(line)
    resets = set()
    keep = []
    for record in json.loads("[" + "".join(header) + "]"):
        if record["class"] == "circt.FullResetAnnotation":
            match = re.fullmatch(r"~\|(RRArbiter\w+)>reset", record["target"])
            if not match or record["resetType"] != "async":
                raise ValueError(record)
            resets.add(match[1])
            continue
        if record["class"] == "firrtl.transforms.BlackBoxInlineAnno":
            record["text"] = normalize(record["name"], record["text"])
        keep.append(record)
    output.write(circuit[:-2] + json.dumps(keep, indent=2) + "]\n")
    active = None
    for line in source:
        if line.startswith("  module "):
            active = line.split()[1]
        if active in resets and line.startswith("    input reset : Reset "):
            line = line.replace("reset : Reset ", "reset : AsyncReset ", 1)
            resets.remove(active)
        output.write(line)
    if resets:
        raise ValueError(f"unresolved asynchronous resets: {resets}")


if __name__ == "__main__":
    path = Path(sys.argv[1])
    if path.suffix == ".fir":
        with path.open() as source:
            prepare_firrtl(source, sys.stdout)
    else:
        destination = Path(sys.argv[2])
        for entry in path.read_text().splitlines():
            rtl = Path(entry)
            if rtl.suffix not in (".v", ".sv"):
                continue
            if rtl.name in ("dayan_fast_eru.sv", "plusarg_reader.v", "ClockGate.sv"):
                body = normalize(rtl.name, rtl.read_text())
                rtl = destination / rtl.name
                rtl.write_text(body)
            print(rtl)
