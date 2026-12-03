# Vinted MCP Server

Serveur [MCP (Model Context Protocol)](https://modelcontextprotocol.io) pour **Vinted** (France, Espagne, Belgique, Italie, Allemagne, Pays-Bas, Portugal, Pologne, Royaume-Uni, etc.).

Permet à **Claude Desktop**, **Cursor**, **Cline**, **Claude Code** et aux agents **ChatGPT** de rechercher des articles sur le catalogue Vinted avec filtres précis, de consulter les fiches détaillées avec photos HD, d'analyser les profils vendeurs et de parcourir l'arborescence officielle des catégories.

---

## 🌟 Fonctionnalités clés

- **Recherche multi-critères (`search_vinted_items`)** :
  - Mots-clés, pagination (jusqu'à 96 articles par page) et domaine régional (`fr`, `es`, `be`, `it`, `de`, `nl`, `pt`, `pl`, `uk`, etc.).
  - Fourchette de prix (`min_price`, `max_price`).
  - Tri natif : pertinence (`relevance`), plus récents (`newest`), prix croissant (`price_asc`), prix décroissant (`price_desc`).
  - Filtre d'état : `new_with_tags`, `new_without_tags`, `very_good`, `good`, `satisfactory`.
  - Filtres par IDs de catégories (`catalog_ids`), marques (`brand_ids`), tailles (`size_ids`) et couleurs (`color_ids`).
  - Extraction du prix vendeur, des frais de protection acheteurs et du prix total.
- **Fiche article complète (`get_vinted_item_details`)** :
  - Description complète, attributs détaillés (marque, taille, état, couleur, ancienneté), galerie d'images HD, statut d'achat/réservation et résumé vendeur.
  - Auto-détection du domaine pays directement depuis l'URL de l'annonce.
- **Profil public vendeur (`get_vinted_seller_profile`)** :
  - Note moyenne sur 5 étoiles, répartition des avis (positifs, neutres, négatifs), volume de ventes/achats, taille du dressing, ville/pays, mode vacances et compte Pro.
- **Arborescence des catégories (`list_vinted_categories`)** :
  - Liste en temps réel des catégories principales et sous-catégories avec leurs `catalog_ids`.

---

## 🛠 Catalogue des Outils MCP

| Outil | Description | Paramètres principaux |
| :--- | :--- | :--- |
| **`search_vinted_items`** | Recherche des articles sur Vinted avec filtres complets. | `query` (str), `country` (`fr`, `es`, ...), `min_price`, `max_price`, `sort`, `conditions`, `catalog_ids`, `brand_ids`, `size_ids`, `color_ids`, `page`, `limit`. |
| **`get_vinted_item_details`** | Récupère la fiche détaillée d'un article et ses photos HD. | `item_id_or_url` (str), `country` (optionnel, auto-détecté). |
| **`get_vinted_seller_profile`** | Récupère la réputation et les compteurs publics d'un vendeur. | `user_id_or_url` (str), `country` (optionnel, auto-détecté). |
| **`list_vinted_categories`** | Retourne les catégories et sous-catégories Vinted avec leurs IDs. | `country` (défaut `fr`). |

---

## 🛡 Architecture Technique

- **Extraction Next.js RSC + JSON-LD** : Parse directement les payloads structurés embarqués dans les pages SSR de Vinted (`self.__next_f.push`) ainsi que les métadonnées Schema.org `Product`, sans dépendre d'anciens endpoints privés dépréciés.
- **Empreinte TLS Chrome (`curl_cffi`)** : Sessions HTTP isolées par pays avec impersonation navigateur moderne (`chrome124`).
- **File d'attente FIFO & Jitter** : Un verrou asynchrone (`REQUEST_QUEUE_LOCK`) sérialise les requêtes avec une pause aléatoire entre 0.4s et 0.9s pour respecter la plateforme.

---

## 📦 Installation

### Prérequis
- Python 3.10+

```bash
git clone https://github.com/votre-compte/MCP-Vinted.git
cd MCP-Vinted

python3 -m venv .venv
source .venv/bin/activate

pip install --upgrade pip
pip install -e ".[dev]"
```

---

## 🚀 Modes d'Exécution & Configuration

### 1. Mode local standard (`stdio`) — Claude Desktop / Cursor

Ajoutez dans `claude_desktop_config.json` :

```json
{
  "mcpServers": {
    "vinted": {
      "command": "/chemin/absolu/vers/MCP-Vinted/.venv/bin/vinted-mcp",
      "args": ["--transport", "stdio"]
    }
  }
}
```

### 2. Mode serveur HTTP (`Streamable HTTP`)

```bash
python run_http.py
```

Par défaut, le serveur écoute sur `http://127.0.0.1:8006/mcp/vinted`.

| Variable | Défaut | Description |
| :--- | :--- | :--- |
| `MCP_HOST` | `127.0.0.1` | Adresse IP d'écoute en mode HTTP. |
| `MCP_PORT` | `8006` | Port d'écoute en mode HTTP. |
| `MCP_PATH` | `/mcp/vinted` | Chemin HTTP de l'endpoint MCP. |
| `MCP_PUBLIC_HOST` | `localhost` | Nom d'hôte public autorisé derrière un reverse-proxy. |
| `LOG_LEVEL` | `INFO` | Niveau de log (`DEBUG`, `INFO`, `WARNING`, `ERROR`). |

---

## 🧪 Tests

```bash
pytest tests/ -v
```

---

## 📚 Bibliothèques utilisées

- **[Model Context Protocol SDK (`mcp`)](https://github.com/modelcontextprotocol/python-sdk)**
- **[curl_cffi](https://github.com/yifeikong/curl_cffi)**
- **[Pydantic v2](https://github.com/pydantic/pydantic)**
- **[Uvicorn](https://www.uvicorn.org/) & [Starlette](https://www.starlette.io/)**

---

## ⚖️ Licence

Projet publié sous licence MIT. Indépendant et non affilié à Vinted.
