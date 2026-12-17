#!/usr/bin/env python3
"""Checks the FMesh project pages against the latest FMesh release.

The pages must never contradict the latest release. A script cannot read the
prose, but it can check what is code:

  1. The quick-start sample on every page builds and runs against the latest
     released fmesh and prints the output the page shows.
  2. Every exported Go name in the pages' inline <code> (WithUnlimitedConcurrency,
     sig.As[int]() ...) is declared in the latest fmesh or fmesh-hub release.
  3. Every external link on the pages answers (no 404 after a wiki rename).

Usage: fmesh-page-check.py   (from the repo root; needs go and network)
Exit status 1 lists every problem.
"""

import html
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

PAGES = ["projects/fmesh/index.html", "projects/fmesh/mesh/index.html"]

# The sample shows no print; the page prints what the last component holds.
# Keep in step with the sample (its last component is `uppercase`, port `res`).
PRINT_RESULT = 'fmt.Println("Result:", uppercase.OutputByName("res").Signals().FirstPayloadOrDefault(""))'

IMPORTS = ["context", "fmt", "strings",
           "github.com/hovsep/fmesh",
           "github.com/hovsep/fmesh/component",
           "github.com/hovsep/fmesh/signal"]

HUB_MODULES = ["export", "plugins/autowire", "plugins/cron", "plugins/feed",
               "plugins/profiler", "plugins/statestore", "plugins/statestore-files",
               "plugins/typecheck", "tools/debugger", "tools/expr2mesh"]

problems = []


def text(fragment):
    return html.unescape(re.sub(r"<[^>]+>", "", fragment))


def go(args, cwd, check=True):
    r = subprocess.run(["go", *args], cwd=cwd, capture_output=True, text=True,
                       env={**os.environ, "GOFLAGS": "-mod=mod", "GOWORK": "off"})
    if check and r.returncode != 0:
        raise RuntimeError(f"go {' '.join(args)}:\n{r.stdout}{r.stderr}")
    return r


def check_sample(page, src, work):
    m = re.search(r'<pre class="p-code"><code>(.*?)</code></pre>', src, re.S)
    if not m:
        problems.append(f"{page}: no quick-start sample (<pre class=\"p-code\">) found")
        return
    sample = text(m.group(1))
    out = re.search(r'<p class="p-output">.*?<br>(.*?)</p>', src, re.S)
    want = text(out.group(1)).strip() if out else None

    body = "\n".join("\t" + line for line in sample.splitlines())
    imports = "\n".join(f'\t"{i}"' for i in IMPORTS)
    main = (f"package main\n\nimport (\n{imports}\n)\n\n"
            "var _ = strings.ToUpper\n\n"
            f"func main() {{\n{body}\n\t{PRINT_RESULT}\n}}\n")
    d = os.path.join(work, re.sub(r"\W", "_", page))
    os.makedirs(d)
    with open(os.path.join(d, "main.go"), "w") as f:
        f.write(main)
    go(["mod", "init", "pagecheck"], d)
    go(["get", "github.com/hovsep/fmesh@latest"], d)
    r = go(["run", "."], d, check=False)
    if r.returncode != 0:
        problems.append(f"{page}: the sample does not build or run on the latest fmesh:\n{r.stderr}")
    elif want is not None and r.stdout.strip() != want:
        problems.append(f"{page}: the sample prints {r.stdout.strip()!r}, the page shows {want!r}")


def module_dirs(work):
    d = os.path.join(work, "modules")
    os.makedirs(d)
    go(["mod", "init", "modules"], d)
    paths = ["github.com/hovsep/fmesh"] + [f"github.com/hovsep/fmesh-hub/{m}" for m in HUB_MODULES]
    dirs = []
    for p in paths:
        r = go(["mod", "download", "-json", f"{p}@latest"], d, check=False)
        info = json.loads(r.stdout or "{}")
        if info.get("Dir"):
            dirs.append(info["Dir"])
            print(f"latest {p} {info['Version']}")
        elif p == "github.com/hovsep/fmesh":
            raise RuntimeError(f"cannot download {p}@latest: {info.get('Error', r.stderr)}")
    return dirs


def declared(dirs):
    names = set()
    decl = re.compile(r"^(?:func(?: \([^)]*\))? |type |\t)?([A-Z]\w*)\b", re.M)
    for d in dirs:
        for root, _, files in os.walk(d):
            for name in files:
                if name.endswith(".go") and not name.endswith("_test.go"):
                    with open(os.path.join(root, name), errors="replace") as f:
                        names.update(decl.findall(f.read()))
    return names


def check_names(page, src, names):
    prose = re.sub(r"<pre.*?</pre>", "", src, flags=re.S)
    for code in re.findall(r"<code>(.*?)</code>", prose, re.S):
        c = text(code)
        if c.startswith("go ") or c.startswith('"'):
            continue
        for ident in re.findall(r"\b[A-Z]\w*\b", c):
            if ident not in names:
                problems.append(f"{page}: <code>{c}</code> names {ident}, which no latest fmesh or fmesh-hub release declares")


def check_links(page, src):
    for url in sorted(set(re.findall(r'<a\s[^>]*href="(https?://[^"]+)"', src))):
        url = html.unescape(url)
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "link-check"})
                with urllib.request.urlopen(req, timeout=30):
                    break
            except urllib.error.HTTPError as e:
                if e.code == 429 or e.code >= 500:
                    time.sleep(5 * (attempt + 1))
                    continue
                problems.append(f"{page}: {url} answers {e.code}")
                break
            except Exception as e:  # network trouble: retry, then report
                if attempt == 2:
                    problems.append(f"{page}: {url} failed: {e}")
                time.sleep(5)


def main():
    with tempfile.TemporaryDirectory() as work:
        names = declared(module_dirs(work))
        for page in PAGES:
            with open(page) as f:
                src = f.read()
            check_sample(page, src, work)
            check_names(page, src, names)
            check_links(page, src)
    if problems:
        for p in problems:
            print(f"::error::{p}" if os.environ.get("GITHUB_ACTIONS") else p)
        return 1
    print(f"OK: {', '.join(PAGES)} agree with the latest release")
    return 0


if __name__ == "__main__":
    sys.exit(main())
