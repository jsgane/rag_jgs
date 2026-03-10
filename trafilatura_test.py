import json
from trafilatura import fetch_url, extract
from trafilatura.downloads import (
    add_to_compressed_dict,
    buffered_downloads,
    load_download_buffer,
)
from trafilatura.sitemaps import sitemap_search 
from trafilatura import feeds
from trafilatura.spider import focused_crawler
from trafilatura.deduplication import Simhash
#1 Download the HTML content of the page


url = "https://www.ibm.com/think/topics/arima-model/"
html = fetch_url(url)
#print(html[:300])  # Print the first 500 characters of the HTML to verify it was downloaded correctly

#2 Extract the text content from the HTML
content = extract(
    html, 
    output_format="json", #"markdown",
    with_metadata=True,
    include_links=True,
    include_tables=True,
    favor_precision=True, # Mode précision : moins de bruit, idéal pour RAG
    include_comments=False,  
    favor_recall=True # Mode rappel : plus de contenu, risque de bruit
)

### Pour RAG
resultat = extract(
    html,
    output_format="json",    # Format structuré
    with_metadata=True,      # Titre, date, source
    include_links=True,      # Conserver les références
    include_tables=True,     # Inclure les tableaux
    favor_precision=True     # Minimiser le bruit
)

#3 Print the extracted text
#print(f"Longueur du texte extrait: {len(content):,} caractères")
#print(content[:700])  # Affiche les 1000 premiers caractères pour vérification

#for ligne in content.split('\n')[:20]:
#    print(ligne)

data = json.loads(content)
print(f"Titre: {data['title']}")
print(f"Auteur: {data['author']}")
print(f"Date de publication: {data['date']}")
print(f"Source: {data['source']}")
print(f"Catégories: {data['categories']}")
print(f"Tags: {data['tags']}")
#print(f"Texte extrait: {data['text'][:5000]}...")  # Affiche les 500 premiers caractères du texte extrait pour vérification  

###### Using Batch Downloading for Multiple URLs
# Liste des URLs à traiter
urls = [
    "https://fr.wikipedia.org/wiki/Python_(langage)",
    "https://fr.wikipedia.org/wiki/JavaScript",
    "https://fr.wikipedia.org/wiki/Rust_(langage)",
]

# Prépared the url manager
url_store = add_to_compressed_dict(urls)
bufferlist, url_store = load_download_buffer(url_store, sleep_time=1)

# Download the pages in parallel
copus = []
for url, html_content in buffered_downloads(bufferlist, download_threads=4):
    if html_content:
        result = extract(html_content, output_format="json", with_metadata=True)
        if result:
            copus.append(json.loads(result))
            #print(f"✓ {url} ({len(result):,} caractères)")

print(f"\n{len(copus)} documents extraits")

print("*" * 10, "Récupérer toutes les URLs du sitemap", "*" * 10)
# Récupérer toutes les URLs du sitemap
urls= sitemap_search("https://blog.stephane-robert.info")
print(f"{len(urls)} URLs trouvées dans le sitemap")

print("*" * 10, "Récupérer les URLs des flux RSS", "*" * 10)
urls = feeds.find_feed_urls("https://blog.stephane-robert.info")
print(f"{len(urls)} URLs trouvées dans les flux RSS")

print("*" * 10, "Via le crawler", "*" * 10)
urls_trouvees = focused_crawler(
    "https://blog.stephane-robert.info",
    max_seen_urls=50,
    max_known_urls=100
)
print(f"{len(urls_trouvees)} URLs découvertes par le crawler")


print("*" * 10, "Éviter les doublons avec Simhash", "*" * 10)
# Créer des empreintes
texte1 = "Python est un langage de programmation interprété"
texte2 = "Python est un langage de programmation interprété"  # Identique
texte3 = "JavaScript est un langage de programmation"         # Différent

hash1 = Simhash(texte1)
hash2 = Simhash(texte2)
hash3 = Simhash(texte3)

# Comparer les similarités
print(f"Similarité 1-2: {hash1.similarity(hash2)}")  # 1.0 (identique)
print(f"Similarité 1-3: {hash1.similarity(hash3)}")  # ~0.6 (différent)