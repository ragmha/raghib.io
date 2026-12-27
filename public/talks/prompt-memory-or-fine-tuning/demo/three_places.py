"""Put one fact in a prompt, a record, and a model's weights. Then change it, and try to forget it.

Run: python three_places.py        Standard library only.

The "model" is a tiny word counter trained on sentences: it says the word that most often followed the
last two. That is far simpler than a language model, and real fine-tuning uses gradients. It shows one
thing only: training adds to what is there, it doesn't replace a row.
"""
from collections import Counter, defaultdict

OLD, NEW = "returns close after 30 days", "returns close after 14 days"
ASK = ("close", "after")


class Weights:
    def __init__(self):
        self.next = defaultdict(Counter)

    def train(self, sentence, times):
        words = sentence.split()
        for a, b, c in zip(words, words[1:], words[2:]):
            self.next[a, b][c] += times

    def answer(self):
        counts = self.next[ASK]
        word, count = counts.most_common(1)[0]
        return word, count / counts.total()


prompt = f"You are a shop assistant. {OLD}."
record = {"returns": {"days": "30", "source": "policy v1", "readers": {"staff", "public"}}}
weights = Weights()
weights.train(OLD, 40)

print("The policy changes from 30 days to 14.\n")
prompt = prompt.replace(OLD, NEW)
record["returns"] |= {"days": "14", "source": "policy v2"}
print(f"prompt    1 edit             says {prompt.split()[-2]}")
print(f"record    1 edit             says {record['returns']['days']}, from {record['returns']['source']}")
for extra in (10, 20, 20):
    weights.train(NEW, extra)
    word, share = weights.answer()
    print(f"weights   {weights.next[ASK]['14']} new examples    says {word}, {share:.0%} sure")

print("\nNow forget the old rule.\n")
print(f"prompt    30 still there: {'30' in prompt}")
print(f"record    30 still there: {'30' in str(record)}")
print(f"weights   30 still there: {weights.next[ASK]['30'] > 0}, in {weights.next[ASK]['30'] / weights.next[ASK].total():.0%} of what it learned")
