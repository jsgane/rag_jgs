"""Étape 1 : Scraper la documentation cible"""
import trafilatura


def scraper_page(url: str) -> dict | None:
    """
    Télécharge une page et extrait son contenu textuel.
    Retourne None si l'extraction échoue.
    """
    # Télécharger le HTML
    html = trafilatura.fetch_url(url)
    if not html:
        print(f"Échec téléchargement: {url}")
        return None

    # Extraire le contenu (sans commentaires, avec tableaux)
    texte = trafilatura.extract(
        html,
        include_comments=False,
        include_tables=True,
        output_format="txt"
    )

    if not texte:
        print(f"Pas de contenu extractible: {url}")
        return None

    # Extraire un titre depuis l'URL
    titre = url.split("/")[-1].replace(".html", "").replace("-", " ")

    return {
        "url": url,
        "titre": titre,
        "texte": texte,
        "longueur": len(texte)
    }

if __name__ == "__main__":
    # Liste des pages à indexer (documentation Ansible comme exemple)
    urls_documentation = [
        "https://docs.ansible.com/ansible/latest/inventory_guide/intro_inventory.html",
        "https://docs.ansible.com/ansible/latest/playbook_guide/playbooks_intro.html",
        "https://docs.ansible.com/ansible/latest/getting_started/index.html",
    ]
    
    
    # Scraper toutes les pages
    documents_bruts = []
    for url in urls_documentation:
        print(f"Scraping: {url.split('/')[-1]}...")
        doc = scraper_page(url)
        if doc:
            documents_bruts.append(doc)
            print(f"  ✓ {doc['longueur']:,} caractères")
    
    print(f"\nTotal: {len(documents_bruts)} pages, "
          f"{sum(d['longueur'] for d in documents_bruts):,} caractères")