"""Find the parts of the guides that answer a question."""

from pathlib import Path

import chromadb
from chromadb.config import Settings
from sklearn.feature_extraction.text import TfidfVectorizer

GUIDE_FOLDER = Path("guides")


def read_chunks():
    """Cut every guide at its '## ' headings. One heading is one chunk."""
    chunks = []
    for path in sorted(GUIDE_FOLDER.glob("*.md")):
        title, *sections = path.read_text(encoding="utf-8").split("\n## ")
        reason = title.removeprefix("# ").strip()
        for section in sections:
            heading, body = section.split("\n", 1)
            chunks.append({"reason": reason, "section": heading.strip(), "text": body.strip()})
    return chunks


class GuideSearch:
    """Searches by words and by meaning. There are few chunks, so all stay in memory."""

    def __init__(self):
        self.chunks = read_chunks()
        # The reason and heading are added, so each chunk makes sense alone.
        texts = [f"{c['reason']}. {c['section']}. {c['text']}" for c in self.chunks]

        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.word_table = self.vectorizer.fit_transform(texts)

        client = chromadb.EphemeralClient(Settings(anonymized_telemetry=False))
        self.collection = client.get_or_create_collection("guides", metadata={"hnsw:space": "cosine"})
        self.collection.upsert(ids=[str(number) for number in range(len(texts))], documents=texts)

    def by_words(self, question):
        """All chunk numbers, the most shared words first."""
        scores = (self.vectorizer.transform([question]) @ self.word_table.T).toarray()[0]
        return sorted(range(len(self.chunks)), key=lambda number: -scores[number])

    def by_meaning(self, question):
        """All chunk numbers, the closest embedding first."""
        found = self.collection.query(query_texts=[question], n_results=len(self.chunks))
        return [int(number) for number in found["ids"][0]]

    def by_both(self, question):
        """Add the two rankings together. A chunk that is high in both comes first."""
        points = dict.fromkeys(range(len(self.chunks)), 0.0)
        for ranking in (self.by_words(question), self.by_meaning(question)):
            for place, number in enumerate(ranking, start=1):
                points[number] += 1 / (60 + place)
        return sorted(points, key=lambda number: -points[number])

    def find(self, question, count=3, reason=None):
        """Return the best chunks. When the reason is known, only its guide is used."""
        chunks = [self.chunks[number] for number in self.by_both(question)]
        return [chunk for chunk in chunks if reason in (None, chunk["reason"])][:count]

    def is_close(self, question, chunk, limit=0.60):
        """False when the best chunk is about something else. Distance 0 is the same meaning."""
        found = self.collection.query(query_texts=[question], n_results=len(self.chunks))
        place = found["ids"][0].index(str(self.chunks.index(chunk)))
        return found["distances"][0][place] <= limit
