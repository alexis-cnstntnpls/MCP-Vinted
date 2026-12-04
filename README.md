# Vinted MCP Server

Serveur [MCP (Model Context Protocol)](https://modelcontextprotocol.io) haute performance et résistant aux blocages pour **Vinted**, la marketplace européenne leader de seconde main (France, Espagne, Belgique, Italie, Allemagne, Pays-Bas, Portugal, Pologne, Royaume-Uni, etc.).

Permet à **Claude Desktop**, **Cursor**, **Cline**, **Claude Code** et aux agents **ChatGPT** d'effectuer des recherches multi-critères sur le catalogue Vinted, de consulter les fiches détaillées d'articles avec photos HD, d'analyser les profils vendeurs et de parcourir l'arborescence officielle des catégories.

---

## Sommaire

- [Fonctionnalités clés](#-fonctionnalités-clés)
- [Catalogue des Outils MCP](#-catalogue-des-outils-mcp)
- [Architecture & Résilience Anti-Bot](#-architecture--résilience-anti-bot)
- [Prérequis & Installation](#-prérequis--installation)
- [Modes d'Exécution & Configuration](#-modes-dexécution--configuration)
  - [1. Mode local standard : stdio (Claude Desktop / Cursor)](#1-mode-local-standard--stdio-claude-desktop--cursor)
  - [2. Mode serveur HTTP : Streamable HTTP / SSE (ChatGPT / Accès distant)](#2-mode-serveur-http--streamable-http--sse-chatgpt--accès-distant)
- [Variables d'Environnement](#-variables-denvironnement)
- [Tests & Validation](#-tests--validation)
- [Bibliothèques & Références](#-bibliothèques--références)
- [Licence & Avertissement](#-licence--avertissement)

---

## 🌟 Fonctionnalités clés

1. **Recherche sur le Catalogue Multicritères & Multi-Pays :**
   - Mots-clés libres avec ciblage par domaine régional Vinted (`fr` par défaut, `es`, `be`, `it`, `de`, `nl`, `pt`, `pl`, `uk`, `at`, `lu`, `cz`, `se`, `dk`).
   - Fourchette de prix (`min_price`, `max_price`) avec extraction du prix article, des frais de protection acheteurs (`service_fee`) et du prix total (`total_price`).
   - Tris natifs : pertinence (`relevance`), plus récents (`newest`), prix croissant (`price_asc`) et prix décroissant (`price_desc`).
   - Filtre d'état cumulable : `new_with_tags` (neuf avec étiquette), `new_without_tags` (neuf sans étiquette), `very_good` (très bon état), `good` (bon état) et `satisfactory` (satisfaisant).
   - Filtres avancés par identifiants Vinted : catégories (`catalog_ids`), marques (`brand_ids`), tailles (`size_ids`) et couleurs (`color_ids`).
   - Pagination jusqu'à 96 articles par page avec métadonnées complètes (`total_entries`, `total_pages`, `has_next`).

2. **Fiches Articles Exhaustives :**
   - Récupération complète via identifiant numérique (ex : `11073186691`) ou URL complète (ex : `https://www.vinted.fr/items/...`), avec auto-détection du domaine pays depuis l'URL.
   - Titre, description complète rédigée par le vendeur, marque (`brand` + `brand_id`), taille, état, couleur, catégorie et ancienneté de publication.
   - Galerie d'images haute résolution (`f800` / `full_size_url`).
   - Indicateurs de disponibilité en temps réel (`can_buy`, `instant_buy`, `is_reserved`, `is_business`) et résumé du vendeur (pseudo, note sur 5, nombre d'avis).

3. **Profils et Réputation des Vendeurs :**
   - Consultation par identifiant numérique ou URL de profil (`/member/...`).
   - Note moyenne sur 5 étoiles, répartition détaillée des avis (positifs, neutres, négatifs), nombre total de ventes (`sales_count`) et d'achats (`purchases_count`).
   - Taille du dressing (`item_count`), abonnés/abonnements, ville/pays, mode vacances (`is_on_holiday`), vérification e-mail et statut Vinted Pro (`is_business`).

4. **Arborescence Officielle des Catégories :**
   - Extraction en temps réel et mise en cache mémoire du `catalogTree` Vinted (catégories principales et sous-catégories avec leurs `catalog_ids` utilisables dans `search_vinted_items`).

5. **Résilience Anti-Bot & Empreinte Navigateur :**
   - Extraction directe des payloads structurés Next.js SSR (`self.__next_f.push`) et des métadonnées Schema.org `Product` (JSON-LD), sans dépendre d'anciens endpoints privés dépréciés.
   - Émulation cryptographique TLS/JA3/JA4 et HTTP/2 de Chrome moderne via `curl_cffi` avec sessions HTTP isolées par domaine pays.
   - File d'attente asynchrone FIFO sérialisée avec temporisation humaine aléatoire (`jitter` entre 0.4s et 0.9s).

---

## 🛠 Catalogue des Outils MCP

| Outil | Description | Paramètres principaux |
| :--- | :--- | :--- |
| **`search_vinted_items`** | Recherche des articles sur Vinted avec filtres de prix, état, tri, catégories, marques et domaine pays. | `query` (str, obligatoire), `country` (`fr`, `es`, `be`, `it`, `de`, ...), `min_price` (float), `max_price` (float), `sort` (`relevance`, `newest`, `price_asc`, `price_desc`), `conditions` (list), `catalog_ids` (list[int]), `brand_ids` (list[int]), `size_ids` (list[int]), `color_ids` (list[int]), `page` (int, 1-20), `limit` (int, 1-96). |
| **`get_vinted_item_details`** | Récupère la fiche complète d'un article : description, attributs, galerie photos HD et résumé vendeur. | `item_id_or_url` (str, ID numérique ou URL complète), `country` (optionnel, auto-détecté depuis l'URL). |
| **`get_vinted_seller_profile`** | Récupère le profil public d'un vendeur : note /5, répartition des avis, ventes, dressing et localisation. | `user_id_or_url` (str, ID numérique ou URL du profil), `country` (optionnel, auto-détecté depuis l'URL). |
| **`list_vinted_categories`** | Retourne les catégories principales et sous-catégories Vinted avec leurs identifiants (`catalog_ids`). | `country` (str, défaut `'fr'`). |

---

## 🏗 Architecture & Résilience Anti-Bot

L'architecture du projet isole rigoureusement l'extraction réseau, la modélisation typée et l'exposition MCP :

```text
MCP-Vinted/
├── src/
│   └── vinted_mcp/
│       ├── __init__.py       # Métadonnées du package
│       ├── models.py         # Modèles Pydantic v2 typés (VintedItemDetails, VintedSellerProfile, etc.)
│       ├── scraper.py        # Client HTTP curl_cffi + parseur Next.js RSC & JSON-LD multi-pays
│       └── server.py         # Définition du serveur MCP et des outils asynchrones sérialisés
├── tests/
│   ├── test_models.py        # Tests unitaires des schémas Pydantic
│   ├── test_scraper.py       # Tests unitaires du parseur RSC/JSON-LD et de la détection pays
│   └── test_server.py        # Tests asynchrones des outils MCP
├── run_http.py               # Serveur Streamable HTTP (port 8006) pour reverse proxies et agents distants
├── pyproject.toml            # Déclaration du projet et dépendances
└── README.md                 # Documentation complète
```

### Extraction Next.js RSC & JSON-LD
Vinted s'appuie sur Next.js App Router et protège ses routes internes historiques. Le connecteur récupère directement les pages SSR avec une empreinte Chrome authentique (`curl_cffi`) et décode :
- Les segments `self.__next_f.push` embarquant le catalogue (`items`, `pagination`, `catalogTree`), les plugins produit (`attributes`, `description`, `user_info_header`) et le profil membre (`user`).
- Les blocs `application/ld+json` (`@type: Product`) pour enrichir la catégorie, la couleur et l'URL canonique.

---

## 🚀 Prérequis & Installation

- **Python 3.10** ou supérieur.
- Accès réseau standard vers `www.vinted.fr` (ou tout autre domaine régional Vinted).

### 1. Cloner et préparer l'environnement

```bash
git clone https://github.com/alexis-cnstntnpls/MCP-Vinted.git
cd MCP-Vinted

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev]"
```

---

## 🔌 Modes d'Exécution & Configuration

Le serveur supporte deux protocoles de transport :

### 1. Mode local standard : stdio (Claude Desktop / Cursor)

Ce mode lance le serveur sous forme de sous-processus géré directement par votre assistant local.

#### Configuration pour Claude Desktop (`claude_desktop_config.json`)

- **Linux :** `~/.config/Claude/claude_desktop_config.json`
- **macOS :** `~/Library/Application Support/Claude/claude_desktop_config.json`
- **Windows :** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "vinted": {
      "command": "/chemin/absolu/vers/MCP-Vinted/.venv/bin/python",
      "args": [
        "-m",
        "vinted_mcp.server",
        "--transport",
        "stdio"
      ]
    }
  }
}
```

#### Configuration pour Cursor (`.cursor/mcp.json`)

```json
{
  "mcpServers": {
    "vinted": {
      "command": "/chemin/absolu/vers/MCP-Vinted/.venv/bin/python",
      "args": ["-m", "vinted_mcp.server", "--transport", "stdio"]
    }
  }
}
```

#### Configuration pour Claude Code (CLI)

```bash
claude mcp add vinted -- /chemin/absolu/vers/MCP-Vinted/.venv/bin/vinted-mcp --transport stdio
```

---

### 2. Mode serveur HTTP : Streamable HTTP / SSE (ChatGPT / Accès distant)

Pour connecter des agents externes (ChatGPT via reverse proxy HTTPS, instances distantes ou intégrations web), lancez le script `run_http.py` :

```bash
/chemin/absolu/vers/MCP-Vinted/.venv/bin/python run_http.py
```

Le serveur écoute par défaut sur le port **8006** au point de terminaison :
```text
http://127.0.0.1:8006/mcp/vinted
```

Pour exposer le serveur derrière un reverse proxy HTTPS (Nginx, Caddy, Cloudflare Tunnel), configurez les variables d'environnement suivantes :

```bash
export MCP_HOST="127.0.0.1"
export MCP_PORT="8006"
export MCP_PATH="/mcp/vinted"
export MCP_PUBLIC_HOST="mon-serveur-mcp.exemple.com"

python3 run_http.py
```

#### Exemple de service systemd (Linux)

```ini
[Unit]
Description=Serveur MCP Vinted
After=network.target

[Service]
Type=simple
User=votre_utilisateur
WorkingDirectory=/chemin/vers/MCP-Vinted
Environment="MCP_HOST=127.0.0.1"
Environment="MCP_PORT=8006"
Environment="MCP_PATH=/mcp/vinted"
Environment="MCP_PUBLIC_HOST=localhost"
ExecStart=/chemin/vers/MCP-Vinted/.venv/bin/python /chemin/vers/MCP-Vinted/run_http.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

---

## ⚙️ Variables d'Environnement

| Variable | Valeur par défaut | Description |
| :--- | :--- | :--- |
| `MCP_HOST` | `127.0.0.1` | Adresse IP d'écoute HTTP |
| `MCP_PORT` | `8006` | Port d'écoute HTTP |
| `MCP_PATH` | `/mcp/vinted` | Chemin du point d'accès Streamable HTTP |
| `MCP_PUBLIC_HOST` | `localhost` | Nom d'hôte public autorisé (en-tête Host) |
| `LOG_LEVEL` | `INFO` | Niveau de journalisation (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |

---

## 🧪 Tests & Validation

La suite de tests automatisée valide les modèles Pydantic, le décodage des payloads Next.js RSC / JSON-LD, l'auto-détection de domaine pays et l'exécution asynchrone des outils MCP :

```bash
.venv/bin/pytest tests -v
```

---

## 📚 Bibliothèques & Références

Ce projet s'appuie sur les bibliothèques et standards open-source suivants :
- **[Model Context Protocol (MCP)](https://github.com/modelcontextprotocol/python-sdk)** : SDK officiel Python pour l'interfaçage d'agents d'intelligence artificielle avec des outils tiers.
- **[curl_cffi](https://github.com/yifeikong/curl_cffi)** : Client HTTP Python basé sur libcurl avec support natif des empreintes TLS/JA3/JA4 et HTTP/2 pour contourner les protections anti-bot.
- **[Pydantic](https://github.com/pydantic/pydantic)** : Validation des structures de données et sérialisation JSON typée.
- **[Starlette](https://www.starlette.io/) & [Uvicorn](https://www.uvicorn.org/)** : Serveur ASGI asynchrone pour le transport Streamable HTTP.

---

## ⚖️ Licence & Avertissement

Ce projet est distribué sous licence open-source **MIT**.

Il s'agit d'un projet indépendant et non officiel développé à des fins de recherche et d'interfaçage avec des agents d'intelligence artificielle. Vinted est une marque déposée de Vinted, UAB. Ce projet n'est ni affilié, ni approuvé par Vinted.
