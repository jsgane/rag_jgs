import json
from pathlib import Path
from trafilatura import fetch_url, extract, sitemap_search
from trafilatura.deduplication import Simhash

def creer_corpus_rag(
    site_url: str,
    output_dir: str = "corpus",
    max_pages: int = 100
) -> list[dict]:
    """
    Crée un corpus RAG à partir d'un site web.

    1. Découvre les URLs via le sitemap
    2. Extrait le contenu avec métadonnées
    3. Déduplique automatiquement
    4. Sauvegarde en JSON
    """
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)

    # 1. Découvrir les URLs
    print(f"Découverte des URLs de {site_url}...")
    urls = sitemap_search(site_url)
    urls = list(urls)[:max_pages]
    print(f"  {len(urls)} URLs à traiter")

    # 2. Extraire et dédupliquer
    hashes_vus = []
    documents = []
    SEUIL = 0.95

    for i, url in enumerate(urls):
        print(f"[{i+1}/{len(urls)}] {url[:60]}...")

        try:
            html = fetch_url(url)
            if not html:
                print("  ✗ Échec téléchargement")
                continue

            resultat = extract(
                html,
                output_format="json",
                with_metadata=True,
                include_links=True,
                favor_precision=True
            )

            if not resultat:
                print("  ✗ Pas de contenu")
                continue

            data = json.loads(resultat)
            texte = data.get("text", "")

            # Déduplication
            hash_contenu = Simhash(texte)
            if any(hash_contenu.similarity(h) > SEUIL for h in hashes_vus):
                print("  ✗ Doublon")
                continue

            hashes_vus.append(hash_contenu)

            # Structurer le document
            doc = {
                "id": f"doc_{i:04d}",
                "source": url,
                "title": data.get("title", "Sans titre"),
                "author": data.get("author"),
                "date": data.get("date"),
                "text": texte,
            }

            documents.append(doc)

            # Sauvegarder
            fichier = output_path / f"{doc['id']}.json"
            fichier.write_text(json.dumps(doc, ensure_ascii=False, indent=2))
            print(f"  ✓ {doc['title'][:40]}...")

        except Exception as e:
            print(f"  ✗ Erreur: {e}")

    # 3. Créer l'index
    index = {
        "site": site_url,
        "total": len(documents),
        "documents": [
            {"id": d["id"], "title": d["title"], "source": d["source"]}
            for d in documents
        ]
    }
    (output_path / "index.json").write_text(
        json.dumps(index, ensure_ascii=False, indent=2)
    )

    print(f"\n{'='*50}")
    print(f"Corpus créé: {len(documents)} documents")
    print(f"Sauvegardé dans: {output_path}")

    return documents


# Utilisation
if __name__ == "__main__":
    docs = creer_corpus_rag(
        "https://blog.stephane-robert.info",
        output_dir="corpus_devops",
        max_pages=50
    )