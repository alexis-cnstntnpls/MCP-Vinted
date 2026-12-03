"""Tests du scraper et du parser RSC/JSON-LD Vinted."""

import json
import pytest

from vinted_mcp.scraper import VintedScraper


def _wrap_next_f(payload: str) -> str:
    escaped = json.dumps(payload)
    return f"<html><body><script>self.__next_f.push([1,{escaped}])</script></body></html>"


def test_resolve_country_and_extract_id():
    scraper = VintedScraper()
    code, cfg = scraper._resolve_country(None, url="https://www.vinted.es/items/12345678-zapatillas")
    assert code == "es"
    assert cfg["domain"] == "www.vinted.es"

    code_uk, cfg_uk = scraper._resolve_country(None, url="https://www.vinted.co.uk/member/987654")
    assert code_uk == "uk"
    assert cfg_uk["currency"] == "GBP"

    assert scraper._extract_numeric_id("https://www.vinted.fr/items/11073186691-air-force-one", "item") == "11073186691"
    assert scraper._extract_numeric_id("https://www.vinted.fr/member/39757216-levendeur14", "user") == "39757216"
    assert scraper._extract_numeric_id("11073186691", "item") == "11073186691"

    with pytest.raises(ValueError):
        scraper._resolve_country("invalid_country")


def test_parse_catalog_html():
    rsc_inner = json.dumps(
        {
            "pagination": {"current_page": 1, "per_page": 96, "total_entries": 240, "total_pages": 3},
            "items": [
                {
                    "id": 11073186691,
                    "productItem": {
                        "id": 11073186691,
                        "title": "Air force one",
                        "url": "/items/11073186691-air-force-one",
                        "favouriteCount": 4,
                        "price": {"amount": "50.00", "currencyCode": "EUR"},
                        "serviceFee": {"amount": "3.20", "currencyCode": "EUR"},
                        "totalItemPrice": {"amount": "53.20", "currencyCode": "EUR"},
                        "isPromoted": False,
                        "thumbnailUrl": "https://images1.vinted.net/thumb.webp",
                        "user": {"id": 39757216, "isBusiness": False},
                        "photos": [{"url": "https://images1.vinted.net/f800.webp"}],
                        "itemBox": {
                            "firstLine": "Nike",
                            "secondLine": "40 · Neuf sans étiquette",
                            "accessibilityLabel": "Air force one, marque: Nike, état: Neuf sans étiquette, taille: 40, 50.00 €",
                        },
                    },
                }
            ],
        },
        ensure_ascii=False,
    )
    html = _wrap_next_f(rsc_inner)
    scraper = VintedScraper()
    res = scraper._parse_catalog_html(
        html,
        query="nike air force",
        country_code="fr",
        domain="www.vinted.fr",
        default_currency="EUR",
        page=1,
        limit=24,
        filters_applied={"country": "FR"},
    )
    assert res.count == 1
    assert res.total_entries == 240
    assert res.total_pages == 3
    assert res.has_next is True
    it = res.items[0]
    assert it.id == "11073186691"
    assert it.price == 50.0
    assert it.service_fee == 3.2
    assert it.total_price == 53.2
    assert it.brand == "Nike"
    assert it.size == "40"
    assert it.condition == "Neuf sans étiquette"
    assert it.seller_id == "39757216"
    assert it.url == "https://www.vinted.fr/items/11073186691-air-force-one"


def test_parse_item_html():
    rsc_inner = json.dumps(
        {
            "item": {
                "id": "11073186691",
                "title": "Air force one",
                "brand_dto": {"id": "53", "title": "Nike"},
                "catalog_id": "2632",
                "currency": "EUR",
                "price": {"amount": "50", "currency_code": "EUR"},
                "can_buy": True,
                "instant_buy": True,
                "is_reserved": False,
                "business": False,
                "seller_id": "39757216",
                "photos": [{"url": "https://images1.vinted.net/f800.webp"}],
            },
            "plugins": [
                {
                    "name": "description",
                    "data": {"description": "Vend Nike air force one neuf taille 40"},
                },
                {
                    "name": "attributes",
                    "data": {
                        "attributes": [
                            {"code": "brand", "data": {"id": "53", "title": "Marque", "value": "Nike"}},
                            {"code": "size", "data": {"title": "Taille", "value": "40"}},
                            {"code": "status", "data": {"title": "État", "value": "Neuf sans étiquette"}},
                            {"code": "color", "data": {"title": "Couleur", "value": "Blanc"}},
                            {"code": "upload_date", "data": {"title": "Ajouté", "value": "Il y a 4 minutes"}},
                        ]
                    },
                },
                {
                    "name": "user_info_header",
                    "data": {
                        "seller_id": 39757216,
                        "name": "le.vendeur14",
                        "feedback_count": 104,
                        "feedback_reputation": 0.96,
                        "business": False,
                        "photo": {"thumbnails": [{"url": "https://images1.vinted.net/avatar.webp"}]},
                    },
                },
            ],
        },
        ensure_ascii=False,
    )
    ld = json.dumps(
        {
            "@type": "Product",
            "category": "Femmes Baskets",
            "offers": {"url": "https://www.vinted.fr/items/11073186691-air-force-one", "price": 50, "priceCurrency": "EUR"},
        }
    )
    html = _wrap_next_f(rsc_inner).replace(
        "</body>", f'<script type="application/ld+json">{ld}</script></body>'
    )
    scraper = VintedScraper()
    details = scraper._parse_item_html(
        html,
        item_id="11073186691",
        country_code="fr",
        domain="www.vinted.fr",
        default_currency="EUR",
        fallback_url="https://www.vinted.fr/items/11073186691",
    )
    assert details.title == "Air force one"
    assert details.description == "Vend Nike air force one neuf taille 40"
    assert details.brand == "Nike"
    assert details.brand_id == "53"
    assert details.size == "40"
    assert details.condition == "Neuf sans étiquette"
    assert details.color == "Blanc"
    assert details.category == "Femmes Baskets"
    assert details.seller is not None
    assert details.seller.login == "le.vendeur14"
    assert details.seller.rating_stars == 4.8


def test_parse_member_html():
    rsc_inner = json.dumps(
        {
            "user": {
                "id": 39757216,
                "login": "le.vendeur14",
                "about": "Vêtements à bas prix",
                "city": "Rots",
                "country_title_local": "France",
                "item_count": 74,
                "given_item_count": 102,
                "taken_item_count": 44,
                "followers_count": 19,
                "following_count": 11,
                "feedback_count": 104,
                "feedback_reputation": 0.96,
                "positive_feedback_count": 98,
                "neutral_feedback_count": 1,
                "negative_feedback_count": 5,
                "business": False,
                "is_on_holiday": False,
                "last_loged_on_ts": "2026-12-03T17:02:10+01:00",
                "verification": {"email": {"valid": True}},
                "photo": {"url": "https://images1.vinted.net/avatar.jpeg"},
                "profile_url": "https://www.vinted.fr/member/39757216-levendeur14",
            }
        },
        ensure_ascii=False,
    )
    html = _wrap_next_f(rsc_inner)
    scraper = VintedScraper()
    profile = scraper._parse_member_html(
        html, user_id="39757216", fallback_url="https://www.vinted.fr/member/39757216"
    )
    assert profile.login == "le.vendeur14"
    assert profile.city == "Rots"
    assert profile.rating_stars == 4.8
    assert profile.sales_count == 102
    assert profile.email_verified is True
