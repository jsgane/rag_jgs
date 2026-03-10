from trafilatura import fetch_url, extract
from trafilatura.deduplication import Simhash

SEUIL_DOUBLON = 0.95  # 95% de similarité = doublon

urls = [
    "https://example.com/article-v1",
    "https://example.com/article-v2",  # Peut être un doublon
    "https://example.com/autre-article",
]

hashes_vus = []
corpus = []

for url in urls:
    html = fetch_url(url)
    text = extract(html)
    if text:
        # Calcul du hash de l'article
        hash_contenu = Simhash(text)

        # vérifier si c'est un doublon
        est_doublon = any(
            hash_contenu.similarity(h) > SEUIL_DOUBLON for h in hashes_vus
        )

        if not est_doublon:
            hashes_vus.append(hash_contenu)
            corpus.append({"url": url, "texte": text})
            print(f" Article ajouté avec succès : {url}")
        else:
            print(f" Doublon détecté, article ignoré : {url}")
            
print(f"Nombre total d'articles uniques dans le corpus : {len(corpus)}")