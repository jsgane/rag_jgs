"""Étape 2 : Découper les documents en chunks"""
import re
import unicodedata


def nettoyer_texte(texte: str) -> str:
    """Normalise le texte avant découpage."""
    texte = unicodedata.normalize("NFC", texte)
    texte = re.sub(r'[ \t]+', ' ', texte)  # Espaces multiples
    texte = re.sub(r'\n{3,}', '\n\n', texte)  # Lignes vides excessives
    return texte.strip()


def decouper_en_chunks(
    texte: str,
    taille_cible: int = 400,
    taille_max: int = 600
) -> list[str]:
    """
    Découpe le texte en chunks intelligents.

    - Coupe sur les phrases (pas au milieu d'une phrase)
    - Respecte la taille cible
    - Gère les phrases très longues
    """
    texte = nettoyer_texte(texte)

    # Découper en phrases (regex robuste)
    phrases = re.split(r'(?<=[.!?])\s+', texte)
    phrases = [p.strip() for p in phrases if p.strip() and len(p) > 20]

    chunks = []
    chunk_actuel = []
    taille_actuelle = 0

    for phrase in phrases:
        # Cas spécial : phrase plus longue que taille_max
        if len(phrase) > taille_max:
            # Sauvegarder le chunk en cours
            if chunk_actuel:
                chunks.append(" ".join(chunk_actuel))
                chunk_actuel = []
                taille_actuelle = 0

            # Découper la phrase longue par mots
            mots = phrase.split()
            sous_chunk = []
            for mot in mots:
                sous_chunk.append(mot)
                if len(" ".join(sous_chunk)) > taille_cible:
                    chunks.append(" ".join(sous_chunk))
                    sous_chunk = []
            if sous_chunk:
                chunks.append(" ".join(sous_chunk))
            continue

        # Cas normal : ajouter au chunk si ça rentre
        if taille_actuelle + len(phrase) > taille_cible:
            # Sauvegarder le chunk actuel
            if chunk_actuel:
                chunks.append(" ".join(chunk_actuel))
            chunk_actuel = [phrase]
            taille_actuelle = len(phrase)
        else:
            chunk_actuel.append(phrase)
            taille_actuelle += len(phrase) + 1

    # Dernier chunk
    if chunk_actuel:
        chunks.append(" ".join(chunk_actuel))

    # Filtrer les chunks trop petits (< 50 caractères)
    return [c for c in chunks if len(c) > 50]

if __name__ == "__main__":
    from scraper import scraper_page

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
    # Appliquer le chunking à tous les documents
    tous_chunks = []
    for doc in documents_bruts:
        chunks = decouper_en_chunks(doc['texte'])
        for i, chunk in enumerate(chunks):
            tous_chunks.append({
                "id": f"{doc['titre'].replace(' ', '_')}_{i:03d}",
                "texte": chunk,
                "source": doc['url'],
                "titre": doc['titre']
            })
    
    # Statistiques
    tailles = [len(c['texte']) for c in tous_chunks]
    print(f"Chunks créés: {len(tous_chunks)}")
    print(f"Taille: min={min(tailles)}, moy={sum(tailles)//len(tailles)}, max={max(tailles)}")