"""ChromaDB stocke les chunks et leurs embeddings dans une base locale persistante."""
"""Étape 4 : Configurer ChromaDB"""
import chromadb
from chromadb.utils.embedding_functions import EmbeddingFunction
import time
from sentence_transformers import SentenceTransformer

class E5EmbeddingFunction(EmbeddingFunction):
    """Fonction d'embedding pour E5 avec préfixe passage."""

    def __init__(self, model_name: str = "intfloat/multilingual-e5-small"):
        self.model = SentenceTransformer(model_name)

    def __call__(self, input: list[str]) -> list[list[float]]:
        # Ajouter le préfixe "passage:" pour les documents
        texts = [f"passage: {t}" for t in input]
        return self.model.encode(texts, show_progress_bar=False).tolist()

def get_chroma_collection(db_path: str = "./rag_database", 
                          collection_name: str = "documentation"
    ) -> chromadb.api.models.Collection:
    """Crée ou récupère une collection ChromaDB avec la fonction d'embedding E5."""
    client = chromadb.PersistentClient(path=db_path)
    embedding_fn = E5EmbeddingFunction()

    # Créer ou récupérer la collection
    try:
        client.delete_collection("docs")
    except:
        pass
        
    collection = client.get_or_create_collection(
        name=collection_name,
        embedding_function=embedding_fn,
        metadata={"description": "Documentation Ansible"}
    )
    return collection


if __name__ == "__main__":
    collection = get_chroma_collection()

    print(f"Collection '{collection.name}' prête")
    print(f"Documents existants: {collection.count()}")

    """Indexer tous les chunks dans ChromaDB"""
    # Supprimer les anciens documents (optionnel, pour réindexation)
    # Utile quand vous modifiez la stratégie de chunking et voulez repartir de zéro
    if collection.count() > 0:
        collection.delete(where={})  # Vider la collection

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
