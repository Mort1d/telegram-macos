import argparse, json, os, re, signal, subprocess, sys, tempfile, threading, time
from pathlib import Path
import numpy as np

def readable(symbol):
    parts, index, text = [], 0, re.sub(r"^\$s", "", symbol)
    while index < len(text):
        m = re.match(r"(\d+)", text[index:])
        if m and int(m[1]) and not m[1].startswith("0"):
            start = index + len(m[1]); parts.append(text[start:start + int(m[1])]); index = start + int(m[1])
        else:
            index += 1
    return ".".join(p for p in parts if not re.fullmatch(r"_[0-9A-F]{32}", p)) or symbol

def classes(program):
    found = {}
    for line in subprocess.run(["nm", program], capture_output=True, text=True).stdout.splitlines():
        parts = line.split()
        if len(parts) == 3 and parts[2].startswith("$s") and parts[2].endswith("CN") and parts[1] in "dDbBrR":
            found[int(parts[0], 16)] = readable(parts[2][:-2])
    return found

def count_words(words, addresses):
    at = np.searchsorted(addresses, words[:-1])
    at[at == len(addresses)] = 0
    hit = (addresses[at] == words[:-1]) & (words[1:] != 0)
    return np.bincount(at[hit], minlength=len(addresses))

def census(pid, program, table):
    base = None; regions = []
    for line in open(f"/proc/{pid}/maps"):
        f = line.split(maxsplit=5); lo, hi = (int(x, 16) for x in f[0].split("-")); name = f[5].strip() if len(f) > 5 else ""
        if name == program and base is None: base = lo - int(f[2], 16)
        if f[1].startswith("rw") and (name in ("", "[heap]")): regions.append((lo, hi))
    keys = np.array(sorted(table), dtype=np.uint64); addresses = keys + np.uint64(base)
    total = np.zeros(len(keys), dtype=np.int64); touched = 0
    with open(f"/proc/{pid}/mem", "rb", 0) as mem, open(f"/proc/{pid}/pagemap", "rb", 0) as pages:
        for lo, hi in regions:
            pages.seek(lo // 4096 * 8)
            present = np.frombuffer(pages.read((hi - lo) // 4096 * 8), dtype=np.uint64) >> np.uint64(62) != 0
            edges = np.flatnonzero(np.diff(np.concatenate(([0], present.view(np.int8), [0]))))
            for a, b in zip(edges[::2], edges[1::2]):
                at, end = lo + int(a) * 4096, lo + int(b) * 4096
                touched += end - at
                while at < end:
                    size = min(end - at, 64 << 20)
                    try: mem.seek(at); data = mem.read(size)
                    except OSError: break
                    if len(data) >= 16: total += count_words(np.frombuffer(data[:len(data) // 8 * 8], dtype=np.uint64), addresses)
                    at += size
    return {table[int(k)]: int(c) for k, c in zip(keys, total) if c}, touched

def cpu(pid):
    f = open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split(); return (int(f[11]) + int(f[12])) / os.sysconf("SC_CLK_TCK")

def measure(program, table, page, flush, first, second, limit):
    order = [page] * first + [flush] * 3 + [page] * second + [flush] * 3 + [flush]
    marks = {first + 3: "first", first + second + 6: "second"}
    with tempfile.TemporaryDirectory(prefix="leak-", ignore_cleanup_errors=True) as folder:
        root = Path(folder); (root / "sample").mkdir()
        (root / "pages").write_text("".join(json.dumps(p) + "\n" for p in order))
        env = os.environ | {"SWIFT_BACKTRACE": "enable=no"} | {n: folder for n in ("HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME")}
        process = subprocess.Popen([program, "--root", root / "root", "--sample", root / "sample", "--pages", root / "pages", "--day", "--shot", root / "shot.png", "--wait", "1000000"],
                                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, errors="replace", env=env)
        timer = threading.Timer(limit, process.kill); timer.start()
        closed, seen, last = 0, {}, []
        try:
            for line in process.stderr:
                last = (last + [line.strip()[:200]])[-6:]
                if line.startswith("page-refused"): return {"page": page["id"], "end": "refused"}
                if line.startswith("page-closed"):
                    closed += 1
                    if closed in marks:
                        process.send_signal(signal.SIGSTOP); time.sleep(0.05)
                        seen[marks[closed]] = census(process.pid, program, table)
                        process.send_signal(signal.SIGCONT)
                        if marks[closed] == "second": break
        finally:
            timer.cancel(); process.kill(); process.wait()
        if "second" not in seen: return {"page": page["id"], "end": "stopped", "closed": closed, "log": last}
        (a, m0), (b, m1) = seen["first"], seen["second"]
        grown = {n: (b[n] - a.get(n, 0)) / second for n in b if b[n] - a.get(n, 0) >= second * 0.8}
        return {"page": page["id"], "end": "ok", "kb": round((m1 - m0) / second / 1024, 1), "grown": dict(sorted(grown.items(), key=lambda x: -x[1])[:60]), "classes": len(grown)}

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--program"); p.add_argument("--host"); p.add_argument("--shard", type=int, default=0); p.add_argument("--shards", type=int, default=1)
    p.add_argument("--only", nargs="*"); p.add_argument("--first", type=int, default=3); p.add_argument("--second", type=int, default=10); p.add_argument("--jobs", type=int, default=3); p.add_argument("--out", default="leaks.jsonl")
    o = p.parse_args(); sys.path.insert(0, o.host); import pages as host
    program = str(Path(o.program).resolve()); table = classes(program); print(len(table), "classes", flush=True)
    registry = host.registry(Path(program).parent); sources = {n: f.read_text(encoding="utf-8") for n, f in host.documents().items() if n in registry}
    wanted = [host.request(page, sources.get(n, "")) for n, page in registry.items()]
    flush = next(w for w in wanted if w["id"] == "settings.about") if any(w["id"] == "settings.about" for w in wanted) else wanted[0]
    wanted = [w for w in wanted if not o.only or w["id"] in o.only][o.shard::o.shards]; print(len(wanted), "pages", flush=True)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(o.jobs) as pool, open(o.out, "w") as out:
        for r in pool.map(lambda w: measure(program, table, w, flush, o.first, o.second, 240), wanted):
            out.write(json.dumps(r) + "\n"); out.flush()
            print(r["page"], r["end"], r.get("kb"), r.get("classes"), list(r.get("grown", {}).items())[:6], flush=True)
