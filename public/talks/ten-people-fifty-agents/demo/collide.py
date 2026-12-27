"""Two agents, two branches, no merge conflict, and a broken main.

Run: python collide.py        Needs Python and git. Works in a temporary folder and deletes it.

The two agents are scripted. The git merges and the test runs are real.
"""
import pathlib, subprocess, sys, tempfile

PRICE = "def price(item):\n    return {'pen': 2, 'book': 10}[item]\n"
SHOP = "from price import price\n\n\ndef total(items):\n    return sum(price(i) for i in items)\n"
TEST = "from shop import total\n\nassert total(['pen', 'book']) == 12\n"
# Agent one adds a currency to price() and updates the caller it can see.
PRICE_1 = "def price(item, currency):\n    rate = {'EUR': 1, 'USD': 1.1}[currency]\n    return {'pen': 2, 'book': 10}[item] * rate\n"
SHOP_1 = SHOP.replace("price(i)", "price(i, 'EUR')")
# Agent two adds a new file that calls price() the old way.
GIFT = "from price import price\n\n\ndef gift(item):\n    return price(item) + 1\n"
TEST_GIFT = "from gift import gift\n\nassert gift('pen') == 3\n"
GIFT_TOLD = GIFT.replace("price(item)", "price(item, 'EUR')")


def scenario(label, gift, note=None):
    with tempfile.TemporaryDirectory() as folder:
        root = pathlib.Path(folder)

        def git(*args):
            who = ["-c", "user.name=demo", "-c", "user.email=demo@example.com", "-c", "commit.gpgsign=false"]
            return subprocess.run(["git", *who, *args], cwd=root, capture_output=True, text=True).returncode == 0

        def save(message, **files):
            for name, text in files.items():
                (root / f"{name}.py").write_text(text)
            git("add", "."), git("commit", "-qm", message)

        def tests():
            runs = [subprocess.run([sys.executable, "-B", t.name], cwd=root, capture_output=True) for t in sorted(root.glob("test_*.py"))]
            return "pass" if all(r.returncode == 0 for r in runs) else "FAIL"

        git("init", "-q", "-b", "main")
        save("start", price=PRICE, shop=SHOP, test_shop=TEST)
        git("switch", "-qc", "one"), save("currency", price=PRICE_1, shop=SHOP_1)
        one = tests()
        git("switch", "-q", "main"), git("switch", "-qc", "two")
        save("gift", gift=gift, test_gift=TEST_GIFT)
        two = tests() if note is None else "not run"
        git("switch", "-q", "main"), git("merge", "-q", "--no-edit", "one")
        clean = git("merge", "-q", "--no-edit", "two")
        print(f"\n{label}\n  agent one alone   {one}\n  agent two alone   {two}")
        print(f"  git merge         {'no conflict' if clean else 'CONFLICT'}\n  tests on main     {tests()}")


scenario("Nobody told anybody", GIFT)
scenario("Agent two was told: price() now needs a currency", GIFT_TOLD, note="price(item, currency)")
