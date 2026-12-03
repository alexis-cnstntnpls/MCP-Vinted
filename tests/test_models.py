"""Tests unitaires des modèles Pydantic pour Vinted."""

from vinted_mcp.models import (
    VintedCategory,
    VintedItemDetails,
    VintedItemSummary,
    VintedSearchResult,
    VintedSellerProfile,
    VintedSellerSummary,
    VintedSubCategory,
)


def test_vinted_item_summary():
    item = VintedItemSummary(
        id="11073186691",
        title="Air force one",
        price=50.0,
        service_fee=3.2,
        total_price=53.2,
        currency="EUR",
        brand="Nike",
        size="40",
        condition="Neuf sans étiquette",
        favourite_count=5,
        seller_id="39757216",
        url="https://www.vinted.fr/items/11073186691-air-force-one",
    )
    assert item.id == "11073186691"
    assert item.total_price == 53.2
    assert item.brand == "Nike"


def test_vinted_item_details_and_seller():
    seller = VintedSellerSummary(
        id="39757216",
        login="le.vendeur14",
        rating_stars=4.8,
        feedback_reputation=0.96,
        feedback_count=104,
        profile_url="https://www.vinted.fr/member/39757216",
    )
    details = VintedItemDetails(
        id="11073186691",
        title="Air force one",
        description="Neuf jamais porté taille 40",
        price=50.0,
        brand="Nike",
        size="40",
        condition="Neuf sans étiquette",
        color="Blanc",
        seller=seller,
        url="https://www.vinted.fr/items/11073186691-air-force-one",
    )
    assert details.seller is not None
    assert details.seller.login == "le.vendeur14"
    assert details.color == "Blanc"


def test_vinted_seller_profile_and_categories():
    profile = VintedSellerProfile(
        id="39757216",
        login="le.vendeur14",
        city="Rots",
        country="France",
        item_count=74,
        sales_count=102,
        feedback_count=104,
        rating_stars=4.8,
        positive_feedback_count=98,
        profile_url="https://www.vinted.fr/member/39757216",
    )
    assert profile.sales_count == 102

    cat = VintedCategory(
        id=2994,
        title="Électronique",
        subcategories=[VintedSubCategory(id=3026, title="Jeux vidéo et consoles")],
    )
    assert cat.id == 2994
    assert len(cat.subcategories) == 1

    res = VintedSearchResult(query="nike", count=0, items=[])
    assert res.country == "FR"
