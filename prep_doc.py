from scraper import scraper_page
from chunk import decouper_en_chunks
from embedings import generer_embedding_requete
import chromadb
from chroma_db import E5EmbeddingFunction, get_chroma_collection
import time
import requests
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

print("\n\n")
for c in tous_chunks[:3]:
    print(f"[{c['id']}] {c['texte'][:100]}...")
    print()

# Test embedding
texte_test = "Comment organiser mes serveurs en groupes avec Ansible ?"
embedding = generer_embedding_requete(texte_test)
print(f"Embedding shape: {embedding.shape}")  # (384,)

collection = get_chroma_collection()

print(f"Collection '{collection.name}' prête")
print(f"Documents existants: {collection.count()}")

"""Indexer tous les chunks dans ChromaDB"""

print(f"Indexation de {len(tous_chunks)} chunks...")
start = time.time()

# Ajouter par lots de 100 pour éviter les timeouts
batch_size = 100
for i in range(0, len(tous_chunks), batch_size):
    batch = tous_chunks[i:i + batch_size]

    # collection.add() fait 3 choses :
    # 1. Appelle embedding_fn() sur chaque document
    # 2. Stocke les vecteurs dans l'index HNSW
    # 3. Stocke le texte et les métadonnées dans SQLite
    collection.add(
        documents=[c['texte'] for c in batch],
        ids=[c['id'] for c in batch],
        metadatas=[{"source": c['source'], "titre": c['titre']} for c in batch]
    )
    print(f"  Lot {i//batch_size + 1}: {len(batch)} chunks")

print(f"✓ Indexation terminée en {time.time() - start:.1f}s")
print(f"  Total: {collection.count()} documents")

"""Recherche sémantique:
La question est convertie en vecteur (avec le préfixe query:)
ChromaDB compare ce vecteur à tous les vecteurs stockés
Les n_resultats chunks les plus proches sont retournés
"""
def rechercher_doc(question: str, collection: chromadb.api.models.Collection, n_resultats: int = 3) -> list[dict]:
    """
    Recherche les chunks les plus pertinents pour une question.

    Args:
        question: La question de l'utilisateur
        n_resultats: Nombre de chunks à retourner (3 par défaut)

    Returns:
        Liste de dicts avec 'texte', 'source', 'score'
    """
    # 1. Générer l'embedding de la question
    # Le préfixe "query:" est différent de "passage:" utilisé à l'indexation
    # C'est ce qui permet à E5 de comprendre qu'on cherche, pas qu'on stocke
    # Créer l'embedding function
    embedding_fn = E5EmbeddingFunction()
    query_embedding = embedding_fn.model.encode(f"query: {question}").tolist()

    # 2. Rechercher dans ChromaDB
    # ChromaDB utilise HNSW (Hierarchical Navigable Small World)
    # pour trouver les voisins les plus proches en quelques millisecondes
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=n_resultats
    )

    # 3. Formater les résultats
    # ChromaDB retourne des distances (0 = identique), on convertit en score
    documents = []
    for doc, meta, distance in zip(
        results['documents'][0],
        results['metadatas'][0],
        results['distances'][0]
    ):
        documents.append({
            "texte": doc,
            "source": meta['source'],
            "score": 1 - distance  # Convertir distance en similarité
        })

    return documents

# Tester la recherche
question = "Comment créer des groupes de serveurs dans l'inventaire Ansible ?"
print(f"Question: {question}\n")

resultats = rechercher_doc(question, collection, n_resultats=3)

for i, r in enumerate(resultats):
    print(f"[{i+1}] Score: {r['score']:.3f}")
    print(f"    {r['texte'][:100]}...")
    print()

def generer_reponse(
    question: str,
    contexte: list[dict],
    model: str = "llama3.2:latest"
) -> str:
    """
    Génère une réponse en utilisant le contexte récupéré.

    Args:
        question: La question de l'utilisateur
        contexte: Liste de chunks pertinents
        model: Modèle Ollama à utiliser

    Returns:
        Réponse générée
    """
    # Formater le contexte
    contexte_formate = "\n\n---\n\n".join([
        f"[Source: {c['source']}]\n{c['texte']}"
        for c in contexte
    ])

    # Construire le prompt RAG
    prompt = f"""Tu es un assistant technique spécialisé dans la documentation.
Réponds à la question en te basant UNIQUEMENT sur le contexte fourni.
Si le contexte ne contient pas l'information, dis-le clairement.
Réponds en français de manière concise et précise.

CONTEXTE:
{contexte_formate}

QUESTION: {question}

RÉPONSE:"""

    # Appeler Ollama
    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.2,  # Faible pour plus de factualité
                    "num_predict": 300,  # Limiter la longueur
                }
            },
            timeout=300  # 5 minutes max (CPU peut être lent)
        )

        if response.status_code == 200:
            return response.json()["response"]
        else:
            return f"Erreur HTTP {response.status_code}: {response.text}"

    except requests.exceptions.Timeout:
        return "Erreur: Timeout - la génération a pris trop de temps"
    except Exception as e:
        return f"Erreur: {e}"

# Pipeline RAG complet
question = "Comment organiser mes serveurs en groupes avec Ansible ?"

print(f"Question: {question}")
print("-" * 50)

# 1. Rechercher le contexte
print("Recherche du contexte pertinent...")
contexte = rechercher_doc(question, collection, n_resultats=3)
print(f"  ✓ {len(contexte)} chunks trouvés")

# 2. Générer la réponse
print("Génération de la réponse (peut prendre 10-30s sur CPU)...")
reponse = generer_reponse(question, contexte)

print("\nRÉPONSE:")
print("=" * 50)
print(reponse)
print("=" * 50)