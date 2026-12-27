"""Plant a fake secret, ask one question, then look for the secret everywhere.
A toy assistant with a stubbed model. Nothing leaves this machine.
Run: python3 canary.py"""
import json, re, sys

CANARY = "CANARY-4532-0000-7781"

def redact(text):
    return re.sub(r"CANARY-[\d-]+", "[card]", text)

def run(careful):
    stores = {k: [] for k in ("search index", "model provider", "app log", "trace store", "chat history", "web search tool")}
    clean = redact if careful else (lambda t: t)
    doc = f"Order 1881 was paid with card {CANARY}. Delivery is on Friday."
    question = "When does order 1881 arrive?"
    stores["search index"].append(clean(doc))
    found = stores["search index"][0]
    prompt = f"Context: {found}\nQuestion: {question}"
    stores["model provider"].append(prompt)
    answer = "It arrives on Friday."  # the stub gives a perfectly safe answer
    stores["web search tool"].append(question if careful else prompt)
    stores["app log"].append(json.dumps({"q": question, "a": answer}))
    stores["trace store"].append("content capture off" if careful else prompt)
    stores["chat history"].append(f"{question} {answer}")
    return answer, stores

if __name__ == "__main__":
    for name, careful in (("As first built", False), ("After three changes", True)):
        answer, stores = run(careful)
        print(f"{name}. The user sees: {answer}")
        for place, rows in stores.items():
            hit = any(CANARY in r for r in rows)
            print(f"  {place:16} {'FOUND' if hit else 'clean'}")
