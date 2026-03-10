"""Les embeddings transforment le texte en vecteurs numériques 
qui capturent le sens sémantique. 
Deux textes avec un sens proche auront des vecteurs proches.

Le modèle E5 utilise des préfixes pour distinguer les passages des requêtes :

"passage: " : pour les documents (chunks)
"query: " : pour les questions
"""
"""Étape 3 : Générer les embeddings"""
from sentence_transformers import SentenceTransformer

# Charger le modèle (téléchargement automatique au premier lancement)
print("Chargement du modèle d'embeddings...")
model = SentenceTransformer("intfloat/multilingual-e5-small")
print(f"✓ Modèle chargé ({model.get_sentence_embedding_dimension()} dimensions)")


def generer_embedding_passage(texte: str):
    """Génère un embedding pour un document/passage."""
    return model.encode(f"passage: {texte}")


def generer_embedding_requete(texte: str):
    """Génère un embedding pour une question/requête."""
    return model.encode(f"query: {texte}")


# Test rapide
texte_test = "Comment organiser mes serveurs en groupes avec Ansible ?"
embedding = generer_embedding_requete(texte_test)
print(f"Embedding shape: {embedding.shape}")  # (384,)