"""Tests d'intégration des outils du serveur MCP Vinted."""

import pytest

from vinted_mcp.models import (
    VintedCategory,
    VintedItemDetails,
    VintedItemSummary,
    VintedSearchResult,
    VintedSellerProfile,
    VintedSubCategory,
)
from vinted_mcp.server import (
    get_vinted_item_details,
    get_vinted_seller_profile,
    list_vinted_categories,
    search_vinted_items,
)


@pytest.mark.asyncio
async def test_search_vinted_items_tool(monkeypatch):
    mock_result = VintedSearchResult(
        query="nike air force",
        country="FR",
        page=1,
        count=1,
        total_entries=100,
        total_pages=2,
        has_next=True,
        items=[
            VintedItemSummary(
                id="11073186691",
                title="Air force one",
                price=50.0,
                brand="Nike",
                url="https://www.vinted.fr/items/11073186691",
            )
        ],
    )
    monkeypatch.setattr("vinted_mcp.server.scraper.search_items", lambda **kwargs: mock_result)

    res = await search_vinted_items(ctx=None, query="nike air force", country="fr", max_price=80)
    assert res["query"] == "nike air force"
    assert res["count"] == 1
    assert res["items"][0]["brand"] == "Nike"


@pytest.mark.asyncio
async def test_get_vinted_item_details_tool(monkeypatch):
    mock_details = VintedItemDetails(
        id="11073186691",
        title="Air force one",
        price=50.0,
        brand="Nike",
        size="40",
        url="https://www.vinted.fr/items/11073186691",
    )
    monkeypatch.setattr("vinted_mcp.server.scraper.get_item_details", lambda **kwargs: mock_details)

    res = await get_vinted_item_details(ctx=None, item_id_or_url="11073186691")
    assert res["id"] == "11073186691"
    assert res["size"] == "40"


@pytest.mark.asyncio
async def test_get_vinted_seller_profile_tool(monkeypatch):
    mock_profile = VintedSellerProfile(
        id="39757216",
        login="le.vendeur14",
        rating_stars=4.8,
        feedback_count=104,
        profile_url="https://www.vinted.fr/member/39757216",
    )
    monkeypatch.setattr("vinted_mcp.server.scraper.get_seller_profile", lambda **kwargs: mock_profile)

    res = await get_vinted_seller_profile(ctx=None, user_id_or_url="39757216")
    assert res["login"] == "le.vendeur14"
    assert res["rating_stars"] == 4.8


@pytest.mark.asyncio
async def test_list_vinted_categories_tool(monkeypatch):
    mock_cats = [
        VintedCategory(
            id=2994,
            title="Électronique",
            subcategories=[VintedSubCategory(id=3026, title="Jeux vidéo")],
        )
    ]
    monkeypatch.setattr("vinted_mcp.server.scraper.list_categories", lambda **kwargs: mock_cats)

    res = await list_vinted_categories(ctx=None, country="fr")
    assert res["country"] == "FR"
    assert res["count"] == 1
    assert res["categories"][0]["id"] == 2994
