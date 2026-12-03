"""Serveur MCP Vinted : recherche d'articles, fiches détaillées, profils vendeurs et catégories.

Expose les outils MCP pour Claude Desktop, Cursor et agents ChatGPT :
- search_vinted_items : recherche multi-critères (prix, état, tri, catégorie, marque, taille, pays)
- get_vinted_item_details : fiche détaillée d'un article (description, attributs, photos HD, vendeur)
- get_vinted_seller_profile : profil public d'un vendeur (note sur 5, avis, ventes, localisation)
- list_vinted_categories : arborescence officielle des catégories et IDs Vinted
"""

from __future__ import annotations

import asyncio
import logging
import random
from typing import Annotated, Any, Literal

import anyio.to_thread
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from .scraper import VintedScraper

logger = logging.getLogger("vinted_mcp")
logger.setLevel(logging.INFO)

INSTRUCTIONS = """\
Serveur MCP pour Vinted (marketplace européenne de seconde main : France, Espagne, Belgique, Italie, Allemagne, etc.).

Outils disponibles :
- search_vinted_items : Recherche d'articles sur Vinted avec filtres précis (prix min/max, état, tri, catégorie, marque, taille, pays).
- get_vinted_item_details : Fiche complète d'une annonce (description, marque, taille, couleur, état, galerie photos HD et résumé vendeur).
- get_vinted_seller_profile : Profil public complet d'un vendeur (note /5, avis positifs/négatifs, nombre de ventes, dressing, ville/pays).
- list_vinted_categories : Liste les catégories principales et sous-catégories avec leurs identifiants numériques (catalog_ids).
"""

mcp = MCPServer(name="Vinted", instructions=INSTRUCTIONS)
scraper = VintedScraper()

REQUEST_QUEUE_LOCK = asyncio.Lock()
READ_ONLY = ToolAnnotations(readOnlyHint=True, openWorldHint=True)

CountryCode = Literal["fr", "es", "be", "it", "de", "nl", "pt", "pl", "uk", "at", "lu", "cz", "se", "dk"]
ConditionName = Literal[
    "new_with_tags",
    "new_without_tags",
    "very_good",
    "good",
    "satisfactory",
]


async def _human_paced_call(func, *args, **kwargs):
    """Exécute un appel bloquant de manière sérialisée avec un léger délai aléatoire."""
    async with REQUEST_QUEUE_LOCK:
        jitter = random.uniform(0.4, 0.9)
        await asyncio.sleep(jitter)
        try:
            return await anyio.to_thread.run_sync(lambda: func(*args, **kwargs))
        except Exception as exc:
            logger.error(f"Erreur d'exécution: {exc}")
            raise ToolError(f"Erreur Vinted: {exc}") from None


@mcp.tool(
    name="search_vinted_items",
    title="Rechercher des articles sur Vinted",
    annotations=READ_ONLY,
)
async def search_vinted_items(
    ctx: Context,
    query: Annotated[
        str,
        Field(description="Mots-clés de recherche (ex: 'nike air force 1', 'veste carhartt', 'nintendo switch')."),
    ],
    country: Annotated[
        CountryCode,
        Field(description="Domaine régional Vinted : 'fr' (France, défaut), 'es' (Espagne), 'be', 'it', 'de', 'nl', 'pt', 'pl', 'uk', etc."),
    ] = "fr",
    min_price: Annotated[
        float | None,
        Field(ge=0, description="Prix minimum (dans la devise du pays, EUR par défaut)."),
    ] = None,
    max_price: Annotated[
        float | None,
        Field(ge=0, description="Prix maximum (dans la devise du pays, EUR par défaut)."),
    ] = None,
    sort: Annotated[
        Literal["relevance", "newest", "price_asc", "price_desc"],
        Field(description="Ordre de tri : 'relevance' (pertinence), 'newest' (plus récent), 'price_asc' (prix croissant), 'price_desc' (prix décroissant)."),
    ] = "relevance",
    conditions: Annotated[
        list[ConditionName] | None,
        Field(description="Filtre par état : 'new_with_tags' (Neuf avec étiquette), 'new_without_tags' (Neuf sans étiquette), 'very_good' (Très bon état), 'good' (Bon état), 'satisfactory' (Satisfaisant)."),
    ] = None,
    catalog_ids: Annotated[
        list[int] | None,
        Field(description="Liste d'IDs de catégories Vinted (ex: [1904] Femmes, [5] Hommes, [2994] Électronique, [4332] Sport). Utiliser list_vinted_categories pour connaître les IDs."),
    ] = None,
    brand_ids: Annotated[
        list[int] | None,
        Field(description="Liste d'IDs numériques de marques Vinted (ex: [53] pour Nike)."),
    ] = None,
    size_ids: Annotated[
        list[int] | None,
        Field(description="Liste d'IDs numériques de tailles Vinted."),
    ] = None,
    color_ids: Annotated[
        list[int] | None,
        Field(description="Liste d'IDs numériques de couleurs Vinted."),
    ] = None,
    page: Annotated[
        int,
        Field(ge=1, le=20, description="Numéro de page de résultats (défaut: 1)."),
    ] = 1,
    limit: Annotated[
        int,
        Field(ge=1, le=96, description="Nombre maximum d'articles retournés (défaut: 24, max: 96)."),
    ] = 24,
) -> dict[str, Any]:
    """Recherche des articles d'occasion sur Vinted avec filtres de prix, état, tri, catégories et pays."""
    res = await _human_paced_call(
        scraper.search_items,
        query=query,
        country=country,
        page=page,
        limit=limit,
        sort=sort,
        min_price=min_price,
        max_price=max_price,
        conditions=conditions,
        catalog_ids=catalog_ids,
        brand_ids=brand_ids,
        size_ids=size_ids,
        color_ids=color_ids,
    )
    return res.model_dump()


@mcp.tool(
    name="get_vinted_item_details",
    title="Obtenir la fiche détaillée d'un article Vinted",
    annotations=READ_ONLY,
)
async def get_vinted_item_details(
    ctx: Context,
    item_id_or_url: Annotated[
        str,
        Field(description="Identifiant numérique de l'article (ex: '11073186691') ou URL complète (ex: 'https://www.vinted.fr/items/11073186691-air-force-one')."),
    ],
    country: Annotated[
        CountryCode | None,
        Field(description="Pays du domaine Vinted si seul l'ID numérique est fourni (détecté automatiquement depuis l'URL si omis, défaut: 'fr')."),
    ] = None,
) -> dict[str, Any]:
    """Récupère la fiche complète d'une annonce Vinted : description, prix, marque, taille, état, photos HD et vendeur."""
    res = await _human_paced_call(
        scraper.get_item_details,
        item_id_or_url=item_id_or_url,
        country=country,
    )
    return res.model_dump()


@mcp.tool(
    name="get_vinted_seller_profile",
    title="Obtenir le profil public d'un vendeur Vinted",
    annotations=READ_ONLY,
)
async def get_vinted_seller_profile(
    ctx: Context,
    user_id_or_url: Annotated[
        str,
        Field(description="Identifiant numérique du vendeur (ex: '39757216') ou URL complète de son profil (ex: 'https://www.vinted.fr/member/39757216')."),
    ],
    country: Annotated[
        CountryCode | None,
        Field(description="Pays du domaine Vinted si seul l'ID numérique est fourni (détecté automatiquement depuis l'URL si omis, défaut: 'fr')."),
    ] = None,
) -> dict[str, Any]:
    """Récupère le profil complet d'un membre Vinted : note moyenne, avis positifs/négatifs, nombre de ventes et localisation."""
    res = await _human_paced_call(
        scraper.get_seller_profile,
        user_id_or_url=user_id_or_url,
        country=country,
    )
    return res.model_dump()


@mcp.tool(
    name="list_vinted_categories",
    title="Lister les catégories du catalogue Vinted",
    annotations=READ_ONLY,
)
async def list_vinted_categories(
    ctx: Context,
    country: Annotated[
        CountryCode,
        Field(description="Domaine régional Vinted pour les libellés de catégories (défaut: 'fr')."),
    ] = "fr",
) -> dict[str, Any]:
    """Retourne les catégories principales et sous-catégories Vinted avec leurs identifiants (catalog_ids)."""
    cats = await _human_paced_call(scraper.list_categories, country=country)
    return {
        "country": country.upper(),
        "count": len(cats),
        "categories": [c.model_dump() for c in cats],
    }


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Serveur MCP Vinted")
    parser.add_argument(
        "--transport",
        choices=["stdio", "sse", "streamable-http"],
        default="stdio",
        help="Protocole de transport (stdio pour CLI/Claude Desktop, sse ou streamable-http pour HTTP)",
    )
    parser.add_argument("--host", default="0.0.0.0", help="Adresse d'écoute pour le mode HTTP/SSE")
    parser.add_argument("--port", type=int, default=8006, help="Port d'écoute HTTP/SSE (défaut: 8006)")
    args = parser.parse_args()

    if args.transport == "stdio":
        mcp.run(transport="stdio")
    else:
        mcp.run(transport=args.transport, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
