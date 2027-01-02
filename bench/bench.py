#!/usr/bin/env python3
"""Compare adoc's size, speed and memory use with other converters and write the README section.

    bench.py run --adoc ./adoc --tools DIR --release v1.2.3 --out section.md
    bench.py splice section.md [README.md]
"""
import argparse
import json
import os
import platform
import shlex
import shutil
import statistics
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

START = "<!-- benchmarks:start -->"
END = "<!-- benchmarks:end -->"
SECTIONS = 400
SMALL_RUNS = 50
LARGE_RUNS = 10

# Only syntax that every converter here supports, so they all do the same work.
SECTION = """== Section {n}

A paragraph with *bold*, _italic_, `monospace` and a https://example.com/{n}[link].
It continues on a second line with #highlighted# text, H~2~O and x^2^.

* first item
* second item with *emphasis*
** nested item

. step one
. step two

NOTE: Admonition number {n}.

[options="header"]
|===
|Name |Value
|one  |{n}
|two  |{n}
|===

----
echo "section {n}" <1>
----
<1> Print the number.

"""


def size_of(path):
    path = Path(path)
    if path.is_file():
        return path.stat().st_size
    return sum(
        f.stat().st_size
        for f in path.rglob("*")
        if f.is_file() and not f.is_symlink() and "__pycache__" not in f.parts
    )


def one(pattern, root):
    found = sorted(root.glob(pattern))
    if len(found) != 1:
        sys.exit(f"expected one match for {root}/{pattern}, found {len(found)}")
    return found[0]


def output_of(cmd, env=None):
    return subprocess.run(cmd, env=env, check=True, capture_output=True, text=True).stdout


def converters(adoc, tools):
    """Each command converts {src} to body-only HTML in the file {out}.

    adoc reads standard input and writes standard output; the others are given
    file names. Output goes to a file because the Asciidoctor.js CLI truncates large output
    when it is piped.
    """
    gem = one("ruby/gems/asciidoctor-*", tools)
    node = tools / "node/node_modules"
    py = tools / "python"
    asciidork = tools / "rust/bin/asciidork"
    py_env = {**os.environ, "PYTHONPATH": str(py)}
    npm_version = json.loads((node / "asciidoctor/package.json").read_text())["version"]
    return [
        {
            "name": "adoc",
            "runtime": "native",
            "cmd": [str(adoc)],
            "stdio": True,
            "size": size_of(adoc),
        },
        {
            "name": "Asciidork " + output_of([str(asciidork), "--version"]).split()[-1],
            "runtime": "native",
            "cmd": [str(asciidork), "-e", "-i", "{src}", "-o", "{out}"],
            "size": size_of(asciidork),
        },
        {
            "name": "Asciidoctor " + gem.name.removeprefix("asciidoctor-"),
            "runtime": "Ruby " + output_of(["ruby", "-e", "print RUBY_VERSION"]),
            "cmd": ["ruby", "-I", str(gem / "lib"), str(gem / "bin/asciidoctor"), "-e", "-o", "{out}", "{src}"],
            "size": size_of(gem),
        },
        {
            "name": "Asciidoctor.js " + npm_version,
            "runtime": "Node.js " + output_of(["node", "--version"]).strip().lstrip("v"),
            "cmd": ["node", str(node / "asciidoctor/bin/asciidoctor"), "-e", "-o", "{out}", "{src}"],
            "size": size_of(node),
        },
        {
            "name": "AsciiDoc.py "
            + output_of(
                ["python3", "-c", "import asciidoc; print(asciidoc.__version__)"], py_env
            ).strip(),
            "runtime": "Python " + platform.python_version(),
            "cmd": ["python3", "-m", "asciidoc", "-s", "-o", "{out}", "{src}"],
            "env": {"PYTHONPATH": str(py)},
            "size": size_of(py),
        },
    ]


def command_line(tool, source, out):
    env = [f"{k}={v}" for k, v in tool.get("env", {}).items()]
    prefix = ["env", *env] if env else []
    cmd = [a.replace("{src}", str(source)).replace("{out}", str(out)) for a in tool["cmd"]]
    return shlex.join([*prefix, *cmd])


def convert_once(tool, source, out):
    cmd = shlex.split(command_line(tool, source, out))
    if not tool.get("stdio"):
        return subprocess.run(cmd, capture_output=True, text=True)
    with source.open("rb") as src, out.open("wb") as dst:
        return subprocess.run(cmd, stdin=src, stdout=dst, stderr=subprocess.PIPE, text=True)


def median_seconds(tools, source, runs, work):
    report = work / "hyperfine.json"
    subprocess.run(
        ["hyperfine", "--shell=none", "--warmup=3", f"--runs={runs}", f"--export-json={report}",
         f"--input={source}", f"--output={work / 'stdout.html'}"]
        + [command_line(t, source, work / "out.html") for t in tools],
        check=True,
    )
    return [r["median"] for r in json.loads(report.read_text())["results"]]


def median_peak_bytes(tool, source, runs, work):
    """Median peak resident set size of one conversion, as reported by GNU time.

    os.wait4 would not do: on Linux a child's peak includes what it inherited from
    its parent before exec, and this Python process is bigger than adoc.
    """
    gnu_time = shutil.which("time")
    if not gnu_time:
        sys.exit("GNU time is required to measure memory (apt-get install time)")
    report = work / "time.txt"
    peaks = []
    for _ in range(runs):
        timed = {**tool, "cmd": [gnu_time, "-f", "%M", "-o", str(report), *tool["cmd"]]}
        done = convert_once(timed, source, work / "out.html")
        if done.returncode:
            sys.exit(f"{tool['name']} failed while measuring memory:\n{done.stderr[:2000]}")
        peaks.append(int(report.read_text()) * 1024)  # %M is in KiB
    return statistics.median(peaks)


def fmt_size(n):
    return f"{n / 1e6:.1f} MB" if n >= 1e6 else f"{n / 1e3:.0f} kB"


def fmt_time(s):
    if s >= 1:
        return f"{s:.2f} s"
    return f"{s * 1e3:.1f} ms" if s < 0.1 else f"{s * 1e3:.0f} ms"


def cpu_name():
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.machine()


def run(args):
    adoc = Path(args.adoc).resolve()
    tools = converters(adoc, Path(args.tools).resolve())
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        small = work / "small.adoc"
        large = work / "large.adoc"
        small.write_text("= Small\n\n" + SECTION.format(n=1))
        large.write_text("= Large\n\n" + "".join(SECTION.format(n=n) for n in range(1, SECTIONS + 1)))

        # A converter that stops early or drops content would look fast.
        for tool in tools:
            out = work / "check.html"
            out.unlink(missing_ok=True)
            done = convert_once(tool, large, out)
            if done.returncode or done.stderr:
                sys.exit(f"{tool['name']} reported a problem:\n{done.stderr[:2000]}")
            html = out.read_text()
            if (
                f"Admonition number {SECTIONS}." not in html
                or f"section {SECTIONS}" not in html
                or html.count("<thead") != SECTIONS
            ):
                sys.exit(f"{tool['name']} did not convert the whole document correctly")

        small_times = median_seconds(tools, small, SMALL_RUNS, work)
        large_times = median_seconds(tools, large, LARGE_RUNS, work)
        small_peaks = [median_peak_bytes(t, small, SMALL_RUNS, work) for t in tools]
        large_peaks = [median_peak_bytes(t, large, LARGE_RUNS, work) for t in tools]
        small_kb = small.stat().st_size / 1e3
        large_kb = large.stat().st_size / 1e3

    today = datetime.now(timezone.utc).date().isoformat()
    lines = [
        f"| Converter | Runs on | Installed size | {small_kb:.1f} kB file | {large_kb:.0f} kB file "
        f"| {small_kb:.1f} kB peak memory | {large_kb:.0f} kB peak memory |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for tool, s, l, sm, lm in zip(tools, small_times, large_times, small_peaks, large_peaks):
        lines.append(
            f"| {tool['name']} | {tool['runtime']} | {fmt_size(tool['size'])} "
            f"| {fmt_time(s)} | {fmt_time(l)} | {fmt_size(sm)} | {fmt_size(lm)} |"
        )
    lines += [
        "",
        f"Measured for {args.release} on {today} on {platform.system()} {platform.machine()} "
        f"({cpu_name()}). Times are median wall-clock time for one body-only conversion, "
        f"including process startup ({SMALL_RUNS} runs for the small file, {LARGE_RUNS} for the large). "
        "Peak memory is the median maximum resident set size of the whole process, runtime "
        "included, over the same number of runs. "
        "Sizes cover the converter and its library dependencies, **not** Ruby, Node.js, Python "
        "or system libraries. The converters do not support the same features: adoc implements "
        "a subset of AsciiDoc, and the benchmark uses only syntax that all of them accept. "
        "Reproduce with [`bench/`](bench/).",
    ]
    Path(args.out).write_text("\n".join(lines) + "\n")


def splice(args):
    readme = Path(args.readme)
    text = readme.read_text()
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        sys.exit(f"{readme} needs exactly one {START} followed by one {END}")
    head = text[: text.index(START) + len(START)]
    tail = text[text.index(END) :]
    readme.write_text(f"{head}\n{Path(args.section).read_text()}{tail}")


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(required=True)
    r = sub.add_parser("run")
    r.add_argument("--adoc", required=True)
    r.add_argument("--tools", required=True)
    r.add_argument("--release", required=True)
    r.add_argument("--out", required=True)
    r.set_defaults(func=run)
    s = sub.add_parser("splice")
    s.add_argument("section")
    s.add_argument("readme", nargs="?", default="README.md")
    s.set_defaults(func=splice)
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
