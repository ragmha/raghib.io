"""Exact words, meaning, or both? Search Python's own standard library.

Needs: pip install onnxruntime "tokenizers<1" numpy
Model: all-MiniLM-L6-v2 (small, general, not made for code). Pass its folder:
  python search_three_ways.py /path/to/onnx
Each function or method with a docstring is one document. Every question has one
right answer, fixed in questions.csv before the first run.
"""
import ast, csv, math, pathlib, re, sys, collections
import numpy as np, onnxruntime, tokenizers

HERE = pathlib.Path(__file__).parent
MODULES = """argparse ast base64 bisect calendar codecs collections configparser contextlib copy csv
datetime difflib fnmatch fractions functools getpass gettext glob gzip hashlib heapq hmac inspect io
ipaddress linecache locale mimetypes operator pathlib pprint queue random sched secrets shelve shlex
shutil signal socket statistics string subprocess tempfile textwrap threading timeit tokenize traceback
types uuid warnings weakref zipfile""".split()

def documents():
    lib = pathlib.Path(ast.__file__).parent
    for name in MODULES:
        folder = lib / name
        files = [lib / f"{name}.py"] if (lib / f"{name}.py").exists() else sorted(folder.glob("*.py"))
        for file in files:
            tree = ast.parse(file.read_text())
            for node in tree.body:
                inside = node.body if isinstance(node, ast.ClassDef) else [node]
                for f in inside:
                    if isinstance(f, ast.FunctionDef) and ast.get_docstring(f):
                        owner = f"{node.name}." if f is not node else ""
                        yield f"{name}.{owner}{f.name}", f"def {f.name}: {ast.get_docstring(f)}"

def words(text):
    """Split snake_case and CamelCase too, and drop very common words."""
    text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
    stop = set("a an the of to in is and or for it be if as by on with that this from i how do my".split())
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in stop]

class BM25:
    def __init__(self, texts, k=1.5, b=0.75):
        self.tf = [collections.Counter(words(t)) for t in texts]
        self.len = [sum(t.values()) for t in self.tf]; self.avg = sum(self.len) / len(texts)
        self.df = collections.Counter(w for t in self.tf for w in t); self.k, self.b = k, b
    def scores(self, q):
        n = len(self.tf); out = np.zeros(n)
        for w in words(q):
            if w not in self.df: continue
            idf = math.log(1 + (n - self.df[w] + .5) / (self.df[w] + .5))
            for i, t in enumerate(self.tf):
                if w in t: out[i] += idf * t[w] * (self.k + 1) / (t[w] + self.k * (1 - self.b + self.b * self.len[i] / self.avg))
        return out

class Meaning:
    def __init__(self, folder, texts):
        self.tok = tokenizers.Tokenizer.from_file(f"{folder}/tokenizer.json")
        self.tok.enable_truncation(256); self.tok.enable_padding()
        self.net = onnxruntime.InferenceSession(f"{folder}/model.onnx"); self.vec = self.embed(texts)
    def embed(self, texts):
        out = []
        for i in range(0, len(texts), 64):
            e = self.tok.encode_batch(texts[i:i + 64])
            ids = np.array([x.ids for x in e]); mask = np.array([x.attention_mask for x in e])
            h = self.net.run(None, dict(input_ids=ids, attention_mask=mask, token_type_ids=np.zeros_like(ids)))[0]
            v = (h * mask[..., None]).sum(1) / mask.sum(1, keepdims=True)
            out.append(v / np.linalg.norm(v, axis=1, keepdims=True))
        return np.concatenate(out)
    def scores(self, q): return self.vec @ self.embed([q])[0]

def order(scores): return list(np.argsort(-scores, kind="stable"))

def fuse(*orders):
    """Reciprocal rank fusion: near the top of either list is good."""
    total = collections.Counter()
    for o in orders:
        for rank, doc in enumerate(o): total[doc] += 1 / (60 + rank + 1)
    return [d for d, _ in total.most_common()]

if __name__ == "__main__":
    names, texts = zip(*documents())
    bm, me = BM25(texts), Meaning(sys.argv[1], list(texts))
    hits = collections.defaultdict(collections.Counter); count = collections.Counter()
    print(f"{len(names)} functions, Python {sys.version.split()[0]}\n")
    for r in csv.DictReader(open(HERE / "questions.csv")):
        right = {names.index(a) for a in r["answer"].split("|")}
        w, m = order(bm.scores(r["question"])), order(me.scores(r["question"]))
        ranks = {k: min(o.index(x) for x in right) + 1 for k, o in dict(words=w, meaning=m, both=fuse(w, m)).items()}
        count[r["kind"]] += 1
        for k, v in ranks.items(): hits[r["kind"]][k] += v <= 5
        print(f'{r["kind"]:8}{r["question"][:52]:54}' + "  ".join(f"{k} {v}" for k, v in ranks.items()))
    print("\nRight answer in the first five")
    for kind, n in count.items(): print(f"{kind:8}" + "  ".join(f"{k} {hits[kind][k]}/{n}" for k in ("words", "meaning", "both")))
    print("all     " + "  ".join(f"{k} {sum(h[k] for h in hits.values())}/{sum(count.values())}" for k in ("words", "meaning", "both")))
