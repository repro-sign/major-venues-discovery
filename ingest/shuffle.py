"""Write ingest/random_order.txt: the ids in ingest/import/papers.json in a random order (fixed seed, reproducible).
The first 100 are the random sample."""
import json, random
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 20261218  # the date the order was drawn
ids = sorted(p["id"] for p in json.load(open(HERE / "import/papers.json"))["papers"])
random.Random(SEED).shuffle(ids)
(HERE / "random_order.txt").write_text("\n".join(ids) + "\n")
print(len(ids), "ids shuffled")
