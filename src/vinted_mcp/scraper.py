"""Moteur d'extraction et client HTTP pour Vinted (Next.js RSC + JSON-LD via curl_cffi)."""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Optional

from curl_cffi import requests

from .models import (
    VintedCategory,
    VintedItemDetails,
    VintedItemSummary,
    VintedSearchResult,
    VintedSellerProfile,
    VintedSellerSummary,
    VintedSubCategory,
)

logger = logging.getLogger("vinted_mcp.scraper")

VINTED_DOMAINS: dict[str, dict[str, str]] = {
    "fr": {"domain": "www.vinted.fr", "lang": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7", "currency": "EUR"},
    "es": {"domain": "www.vinted.es", "lang": "es-ES,es;q=0.9,en-US;q=0.8,en;q=0.7", "currency": "EUR"},
    "be": {"domain": "www.vinted.be", "lang": "fr-BE,fr;q=0.9,nl-BE;q=0.8,en;q=0.7", "currency": "EUR"},
    "it": {"domain": "www.vinted.it", "lang": "it-IT,it;q=0.9,en-US;q=0.8,en;q=0.7", "currency": "EUR"},
    "de": {"domain": "www.vinted.de", "lang": "de-DE,de;q=0.9,en-US;q=0.8,en;q=0.7", "currency": "EUR"},
    "nl": {"domain": "www.vinted.nl", "lang": "nl-NL,nl;q=0.9,en-US;q=0.8,en;q=0.7", "currency": "EUR"},
    "pt": {"domain": "www.vinted.pt", "lang": "pt-PT,pt;q=0.9,en-US;q=0.8,en;q=0.7", "currency": "EUR"},
    "pl": {"domain": "www.vinted.pl", "lang": "pl-PL,pl;q=0.9,en-US;q=0.8,en;q=0.7", "currency": "PLN"},
    "uk": {"domain": "www.vinted.co.uk", "lang": "en-GB,en;q=0.9", "currency": "GBP"},
    "at": {"domain": "www.vinted.at", "lang": "de-AT,de;q=0.9,en;q=0.7", "currency": "EUR"},
    "lu": {"domain": "www.vinted.lu", "lang": "fr-LU,fr;q=0.9,de;q=0.8,en;q=0.7", "currency": "EUR"},
    "cz": {"domain": "www.vinted.cz", "lang": "cs-CZ,cs;q=0.9,en;q=0.7", "currency": "CZK"},
    "se": {"domain": "www.vinted.se", "lang": "sv-SE,sv;q=0.9,en;q=0.7", "currency": "SEK"},
    "dk": {"domain": "www.vinted.dk", "lang": "da-DK,da;q=0.9,en;q=0.7", "currency": "DKK"},
}

ORDER_MAP: dict[str, str] = {
    "relevance": "relevance",
    "newest": "newest_first",
    "newest_first": "newest_first",
    "price_asc": "price_low_to_high",
    "price_low_to_high": "price_low_to_high",
    "price_desc": "price_high_to_low",
    "price_high_to_low": "price_high_to_low",
}

CONDITION_MAP: dict[str, int] = {
    "new_with_tags": 6,
    "neuf_avec_etiquette": 6,
    "new_without_tags": 1,
    "neuf_sans_etiquette": 1,
    "very_good": 2,
    "tres_bon_etat": 2,
    "good": 3,
    "bon_etat": 3,
    "satisfactory": 4,
    "satisfaisant": 4,
}


def _safe_float(val: Any) -> Optional[float]:
    if val is None:
        return None
    if isinstance(val, dict):
        val = val.get("amount")
    try:
        return float(str(val).replace(",", ".").strip())
    except (ValueError, TypeError):
        return None


def _extract_rsc_payload(html: str) -> str:
    """Concatène les flux Next.js App Router (self.__next_f.push) présents dans le HTML."""
    chunks: list[str] = []
    for match in re.finditer(r'self\.__next_f\.push\(\[1,"((?:\\.|[^"\\])*)"\]\)', html):
        try:
            chunks.append(json.loads('"' + match.group(1) + '"'))
        except Exception:
            continue
    return "".join(chunks)


def _extract_json_at(text: str, key: str, start_from: int = 0) -> Any:
    """Extrait un objet ou tableau JSON complet commençant à la clé donnée (tolère espaces après ':')."""
    open_ch = key[-1]
    if open_ch not in ("{", "["):
        return None
    close_ch = "}" if open_ch == "{" else "]"
    key_prefix = key[:-1]

    pos = start_from
    while True:
        idx = text.find(key_prefix, pos)
        if idx == -1:
            return None
        start = idx + len(key_prefix)
        while start < len(text) and text[start] in (" ", "\t", "\n", "\r"):
            start += 1
        if start >= len(text) or text[start] != open_ch:
            pos = idx + len(key_prefix)
            continue
        depth = 0
        in_str = False
        esc = False
        end = -1
        for i in range(start, len(text)):
            ch = text[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == open_ch:
                    depth += 1
                elif ch == close_ch:
                    depth -= 1
                    if depth == 0:
                        end = i + 1
                        break
        if end != -1:
            try:
                return json.loads(text[start:end])
            except json.JSONDecodeError:
                pass
        pos = idx + len(key_prefix)


def _extract_json_ld_product(html: str) -> Optional[dict[str, Any]]:
    """Extrait le bloc Schema.org Product JSON-LD s'il est présent dans le HTML."""
    for match in re.finditer(
        r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html,
        re.DOTALL | re.IGNORECASE,
    ):
        try:
            data = json.loads(match.group(1))
            if isinstance(data, dict) and data.get("@type") == "Product":
                return data
            if isinstance(data, list):
                for entry in data:
                    if isinstance(entry, dict) and entry.get("@type") == "Product":
                        return entry
        except Exception:
            continue
    return None


def _parse_item_box_lines(item_box: dict[str, Any]) -> tuple[Optional[str], Optional[str], Optional[str]]:
    """Extrait marque, taille et état depuis l'objet itemBox d'une carte catalogue Vinted."""
    if not isinstance(item_box, dict):
        return None, None, None

    brand = item_box.get("firstLine")
    if brand == "$undefined":
        brand = None

    size: Optional[str] = None
    condition: Optional[str] = None
    second_line = item_box.get("secondLine")
    if isinstance(second_line, str) and second_line != "$undefined":
        parts = [p.strip() for p in second_line.split("·") if p.strip()]
        if len(parts) >= 2:
            size = parts[0]
            condition = parts[1]
        elif len(parts) == 1:
            # S'il n'y a qu'un segment, vérifier dans accessibilityLabel si c'est l'état ou la taille
            acc = str(item_box.get("accessibilityLabel") or "").lower()
            if f"état: {parts[0].lower()}" in acc or f"estado: {parts[0].lower()}" in acc or f"condition: {parts[0].lower()}" in acc:
                condition = parts[0]
            else:
                size = parts[0]

    # Compléter depuis accessibilityLabel si manquant
    acc_label = item_box.get("accessibilityLabel")
    if isinstance(acc_label, str):
        if not brand:
            m = re.search(r"(?:marque|marca|brand)\s*:\s*([^,]+)", acc_label, re.IGNORECASE)
            if m:
                brand = m.group(1).strip()
        if not condition:
            m = re.search(r"(?:état|estado|condition)\s*:\s*([^,]+)", acc_label, re.IGNORECASE)
            if m:
                condition = m.group(1).strip()
        if not size:
            m = re.search(r"(?:taille|talla|size)\s*:\s*([^,]+)", acc_label, re.IGNORECASE)
            if m:
                size = m.group(1).strip()

    return brand, size, condition


class VintedScraper:
    """Client de scraping Vinted multi-pays basé sur Next.js SSR + curl_cffi."""

    def __init__(self, timeout: int = 15):
        self.timeout = timeout
        self._sessions: dict[str, requests.Session] = {}
        self._categories_cache: dict[str, list[VintedCategory]] = {}

    def _resolve_country(
        self, country: Optional[str] = None, url: Optional[str] = None
    ) -> tuple[str, dict[str, str]]:
        """Résout le code pays et la configuration domaine Vinted."""
        if country:
            code = country.strip().lower()
            if code in ("co.uk", "gb"):
                code = "uk"
            if code not in VINTED_DOMAINS:
                supported = ", ".join(sorted(VINTED_DOMAINS.keys()))
                raise ValueError(f"Domaine Vinted non supporté : '{country}'. Disponibles : {supported}")
            return code, VINTED_DOMAINS[code]

        if url:
            low = url.lower()
            if "vinted.co.uk" in low:
                return "uk", VINTED_DOMAINS["uk"]
            match = re.search(r"vinted\.([a-z]{2})(?:/|$)", low)
            if match and match.group(1) in VINTED_DOMAINS:
                code = match.group(1)
                return code, VINTED_DOMAINS[code]

        return "fr", VINTED_DOMAINS["fr"]

    def _get_session(self, country_code: str) -> requests.Session:
        if country_code not in self._sessions:
            self._sessions[country_code] = requests.Session(impersonate="chrome124")
        return self._sessions[country_code]

    def _headers(self, cfg: dict[str, str]) -> dict[str, str]:
        return {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": cfg["lang"],
        }

    def _extract_numeric_id(self, id_or_url: str, entity: str = "item") -> str:
        raw = id_or_url.strip()
        if raw.isdigit():
            return raw
        if entity == "item":
            m = re.search(r"/items/(\d+)", raw)
        else:
            m = re.search(r"/member/(\d+)", raw)
        if m:
            return m.group(1)
        m_any = re.search(r"(\d{5,15})", raw)
        if m_any:
            return m_any.group(1)
        raise ValueError(f"Impossible d'extraire un identifiant Vinted valide depuis : '{id_or_url}'")

    # -------------------------------------------------------------------------
    # Recherche catalogue
    # -------------------------------------------------------------------------
    def search_items(
        self,
        query: str,
        country: str = "fr",
        page: int = 1,
        limit: int = 24,
        sort: str = "relevance",
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        conditions: Optional[list[str]] = None,
        catalog_ids: Optional[list[int]] = None,
        brand_ids: Optional[list[int]] = None,
        size_ids: Optional[list[int]] = None,
        color_ids: Optional[list[int]] = None,
    ) -> VintedSearchResult:
        """Recherche des articles sur le catalogue Vinted avec filtres natifs."""
        code, cfg = self._resolve_country(country)
        domain = cfg["domain"]
        session = self._get_session(code)

        params: list[tuple[str, Any]] = [
            ("search_text", query),
            ("page", max(1, page)),
            ("order", ORDER_MAP.get(sort.lower(), "relevance")),
        ]
        filters_applied: dict[str, Any] = {
            "country": code.upper(),
            "sort": ORDER_MAP.get(sort.lower(), "relevance"),
        }

        if min_price is not None:
            params.append(("price_from", min_price))
            filters_applied["min_price"] = min_price
        if max_price is not None:
            params.append(("price_to", max_price))
            filters_applied["max_price"] = max_price

        if conditions:
            status_ids: list[int] = []
            for cond in conditions:
                c_key = str(cond).strip().lower()
                if c_key.isdigit():
                    status_ids.append(int(c_key))
                elif c_key in CONDITION_MAP:
                    status_ids.append(CONDITION_MAP[c_key])
            for sid in dict.fromkeys(status_ids):
                params.append(("status_ids[]", sid))
            if status_ids:
                filters_applied["status_ids"] = list(dict.fromkeys(status_ids))

        if catalog_ids:
            for cid in catalog_ids:
                params.append(("catalog[]", int(cid)))
            filters_applied["catalog_ids"] = [int(c) for c in catalog_ids]

        if brand_ids:
            for bid in brand_ids:
                params.append(("brand_ids[]", int(bid)))
            filters_applied["brand_ids"] = [int(b) for b in brand_ids]

        if size_ids:
            for szid in size_ids:
                params.append(("size_ids[]", int(szid)))
            filters_applied["size_ids"] = [int(s) for s in size_ids]

        if color_ids:
            for clid in color_ids:
                params.append(("color_ids[]", int(clid)))
            filters_applied["color_ids"] = [int(c) for c in color_ids]

        url = f"https://{domain}/catalog"
        resp = session.get(url, params=params, headers=self._headers(cfg), timeout=self.timeout)
        if resp.status_code != 200:
            raise RuntimeError(f"Échec de la recherche sur {domain} (HTTP {resp.status_code})")

        return self._parse_catalog_html(
            resp.text,
            query=query,
            country_code=code,
            domain=domain,
            default_currency=cfg["currency"],
            page=page,
            limit=limit,
            filters_applied=filters_applied,
        )

    def _parse_catalog_html(
        self,
        html: str,
        query: str,
        country_code: str,
        domain: str,
        default_currency: str,
        page: int,
        limit: int,
        filters_applied: dict[str, Any],
    ) -> VintedSearchResult:
        rsc = _extract_rsc_payload(html)
        raw_items = _extract_json_at(rsc, '"items":[') or []
        pagination = _extract_json_at(rsc, '"pagination":{') or {}

        items: list[VintedItemSummary] = []
        seen_ids: set[str] = set()

        for entry in raw_items:
            if not isinstance(entry, dict):
                continue
            pi = entry.get("productItem") if isinstance(entry.get("productItem"), dict) else entry
            raw_id = pi.get("id") or entry.get("id")
            if raw_id is None:
                continue
            item_id = str(raw_id)
            if item_id in seen_ids:
                continue
            seen_ids.add(item_id)

            title = str(pi.get("title") or "Article Vinted").strip()
            price_obj = pi.get("price") or {}
            price_val = _safe_float(price_obj) or 0.0
            currency = (
                price_obj.get("currencyCode")
                or price_obj.get("currency_code")
                if isinstance(price_obj, dict)
                else None
            ) or default_currency

            service_fee = _safe_float(pi.get("serviceFee"))
            total_price = _safe_float(pi.get("totalItemPrice"))

            brand, size, condition = _parse_item_box_lines(pi.get("itemBox") or {})

            # Images HD
            images: list[str] = []
            for ph in pi.get("photos") or []:
                if isinstance(ph, dict):
                    u = ph.get("full_size_url") or ph.get("url")
                    if u and u not in images:
                        images.append(u)
            thumb = pi.get("thumbnailUrl")
            if not images and isinstance(thumb, str) and thumb != "$undefined":
                images.append(thumb)
            image_url = images[0] if images else (thumb if isinstance(thumb, str) else None)

            # Lien complet
            raw_url = pi.get("url") or f"/items/{item_id}"
            full_url = raw_url if str(raw_url).startswith("http") else f"https://{domain}{raw_url}"

            # Vendeur
            user_obj = pi.get("user") if isinstance(pi.get("user"), dict) else {}
            seller_id = str(user_obj["id"]) if user_obj.get("id") is not None else None
            is_business = bool(user_obj.get("isBusiness") or user_obj.get("business"))

            items.append(
                VintedItemSummary(
                    id=item_id,
                    title=title,
                    price=price_val,
                    service_fee=service_fee,
                    total_price=total_price,
                    currency=currency,
                    brand=brand,
                    size=size,
                    condition=condition,
                    favourite_count=int(pi.get("favouriteCount") or 0),
                    is_promoted=bool(pi.get("isPromoted")),
                    is_business=is_business,
                    seller_id=seller_id,
                    image_url=image_url,
                    images=images,
                    country=country_code.upper(),
                    url=full_url,
                )
            )
            if len(items) >= limit:
                break

        current_page = int(pagination.get("current_page") or page)
        total_entries = int(pagination.get("total_entries") or len(items))
        total_pages = int(pagination.get("total_pages") or (1 if items else 0))

        return VintedSearchResult(
            query=query,
            country=country_code.upper(),
            page=current_page,
            count=len(items),
            total_entries=total_entries,
            total_pages=total_pages,
            has_next=current_page < total_pages,
            filters_applied=filters_applied,
            items=items,
        )

    # -------------------------------------------------------------------------
    # Détails d'un article
    # -------------------------------------------------------------------------
    def get_item_details(
        self, item_id_or_url: str, country: Optional[str] = None
    ) -> VintedItemDetails:
        """Récupère la fiche détaillée complète d'un article Vinted."""
        code, cfg = self._resolve_country(country, url=item_id_or_url)
        domain = cfg["domain"]
        item_id = self._extract_numeric_id(item_id_or_url, entity="item")

        url = f"https://{domain}/items/{item_id}"
        session = self._get_session(code)
        resp = session.get(url, headers=self._headers(cfg), timeout=self.timeout)
        if resp.status_code != 200:
            raise RuntimeError(f"Échec d'accès à l'article {item_id} sur {domain} (HTTP {resp.status_code})")

        return self._parse_item_html(
            resp.text,
            item_id=item_id,
            country_code=code,
            domain=domain,
            default_currency=cfg["currency"],
            fallback_url=url,
        )

    def _parse_item_html(
        self,
        html: str,
        item_id: str,
        country_code: str,
        domain: str,
        default_currency: str,
        fallback_url: str,
    ) -> VintedItemDetails:
        rsc = _extract_rsc_payload(html)
        item_obj = _extract_json_at(rsc, '"item":{') or {}
        plugins = _extract_json_at(rsc, '"plugins":[') or []
        ld_product = _extract_json_ld_product(html) or {}

        # Indexer les plugins utiles
        plugin_map: dict[str, dict[str, Any]] = {}
        for pl in plugins:
            if isinstance(pl, dict) and pl.get("name") and isinstance(pl.get("data"), dict):
                plugin_map[str(pl["name"])] = pl["data"]

        # Titre & prix
        title = (
            item_obj.get("title")
            or ld_product.get("name")
            or f"Article Vinted {item_id}"
        )
        price_val = _safe_float(item_obj.get("price"))
        if price_val is None and isinstance(ld_product.get("offers"), dict):
            price_val = _safe_float(ld_product["offers"].get("price"))
        price_val = price_val if price_val is not None else 0.0

        currency = (
            item_obj.get("currency")
            or (
                item_obj.get("price", {}).get("currency_code")
                if isinstance(item_obj.get("price"), dict)
                else None
            )
            or (
                ld_product.get("offers", {}).get("priceCurrency")
                if isinstance(ld_product.get("offers"), dict)
                else None
            )
            or default_currency
        )

        # Description
        description = None
        if "description" in plugin_map:
            description = plugin_map["description"].get("description")
        if not description:
            description = ld_product.get("description")

        # Attributs structurés (marque, taille, état, couleur, date...)
        attributes: dict[str, str] = {}
        brand: Optional[str] = None
        brand_id: Optional[str] = None
        size: Optional[str] = None
        condition: Optional[str] = None
        color: Optional[str] = None
        upload_date: Optional[str] = None

        brand_dto = item_obj.get("brand_dto")
        if isinstance(brand_dto, dict):
            brand = brand_dto.get("title")
            if brand_dto.get("id") is not None:
                brand_id = str(brand_dto["id"])

        for attr in plugin_map.get("attributes", {}).get("attributes", []):
            if not isinstance(attr, dict):
                continue
            attr_code = str(attr.get("code") or "")
            attr_data = attr.get("data") or {}
            if not isinstance(attr_data, dict):
                continue
            label = str(attr_data.get("title") or attr_code)
            val = attr_data.get("value")
            if val is not None and str(val).strip():
                val_str = str(val).strip()
                attributes[label] = val_str
                if attr_code == "brand":
                    brand = brand or val_str
                    if attr_data.get("id") is not None:
                        brand_id = brand_id or str(attr_data["id"])
                elif attr_code == "size":
                    size = val_str
                elif attr_code == "status":
                    condition = val_str
                elif attr_code == "color":
                    color = val_str
                elif attr_code == "upload_date":
                    upload_date = val_str

        if not brand and isinstance(ld_product.get("brand"), dict):
            brand = ld_product["brand"].get("name")
        if not color and ld_product.get("color"):
            color = str(ld_product["color"])
        category = str(ld_product["category"]) if ld_product.get("category") else None
        catalog_id = str(item_obj["catalog_id"]) if item_obj.get("catalog_id") is not None else None

        # Galerie photos HD
        images: list[str] = []
        raw_photos = item_obj.get("photos")
        if not isinstance(raw_photos, list):
            raw_photos = _extract_json_at(rsc, '"photos":[') or []
        for ph in raw_photos:
            if isinstance(ph, dict):
                u = ph.get("full_size_url") or ph.get("url")
                if u and u not in images:
                    images.append(u)
        if not images and ld_product.get("image"):
            ld_img = ld_product["image"]
            if isinstance(ld_img, str):
                images.append(ld_img)
            elif isinstance(ld_img, list):
                images.extend([str(i) for i in ld_img if i])

        # Vendeur
        seller: Optional[VintedSellerSummary] = None
        user_hdr = plugin_map.get("user_info_header") or {}
        seller_id = (
            str(user_hdr["seller_id"])
            if user_hdr.get("seller_id") is not None
            else (str(item_obj["seller_id"]) if item_obj.get("seller_id") is not None else None)
        )
        if seller_id:
            rep = _safe_float(user_hdr.get("feedback_reputation"))
            rating_stars = round(rep * 5.0, 2) if rep is not None else None
            photo_obj = user_hdr.get("photo")
            avatar = None
            if isinstance(photo_obj, dict):
                avatar = photo_obj.get("full_size_url") or photo_obj.get("url")
                if not avatar and isinstance(photo_obj.get("thumbnails"), list) and photo_obj["thumbnails"]:
                    avatar = photo_obj["thumbnails"][0].get("url")
            seller = VintedSellerSummary(
                id=seller_id,
                login=user_hdr.get("name"),
                avatar=avatar,
                rating_stars=rating_stars,
                feedback_reputation=rep,
                feedback_count=int(user_hdr["feedback_count"]) if user_hdr.get("feedback_count") is not None else None,
                is_business=bool(user_hdr.get("business") or item_obj.get("business")),
                profile_url=f"https://{domain}/member/{seller_id}",
            )

        canonical_url = (
            ld_product.get("offers", {}).get("url")
            if isinstance(ld_product.get("offers"), dict)
            else None
        ) or fallback_url

        return VintedItemDetails(
            id=str(item_obj.get("id") or item_id),
            title=str(title),
            description=description,
            price=price_val,
            currency=str(currency),
            brand=brand,
            brand_id=brand_id,
            size=size,
            condition=condition,
            color=color,
            category=category,
            catalog_id=catalog_id,
            upload_date=upload_date,
            attributes=attributes,
            images=images,
            can_buy=bool(item_obj.get("can_buy", True)),
            instant_buy=bool(item_obj.get("instant_buy", True)),
            is_reserved=bool(item_obj.get("is_reserved", False)),
            is_business=bool(item_obj.get("business", False)),
            seller=seller,
            country=country_code.upper(),
            url=str(canonical_url),
        )

    # -------------------------------------------------------------------------
    # Profil membre / vendeur
    # -------------------------------------------------------------------------
    def get_seller_profile(
        self, user_id_or_url: str, country: Optional[str] = None
    ) -> VintedSellerProfile:
        """Récupère le profil public complet d'un membre Vinted."""
        code, cfg = self._resolve_country(country, url=user_id_or_url)
        domain = cfg["domain"]
        user_id = self._extract_numeric_id(user_id_or_url, entity="user")

        url = f"https://{domain}/member/{user_id}"
        session = self._get_session(code)
        resp = session.get(url, headers=self._headers(cfg), timeout=self.timeout)
        if resp.status_code != 200:
            raise RuntimeError(f"Profil vendeur {user_id} introuvable sur {domain} (HTTP {resp.status_code})")

        return self._parse_member_html(resp.text, user_id=user_id, fallback_url=url)

    def _parse_member_html(
        self, html: str, user_id: str, fallback_url: str
    ) -> VintedSellerProfile:
        rsc = _extract_rsc_payload(html)
        user_obj = _extract_json_at(rsc, '"user":{')
        if not isinstance(user_obj, dict) or not user_obj.get("login"):
            raise RuntimeError(f"Impossible d'extraire les données du profil Vinted {user_id}")

        rep = _safe_float(user_obj.get("feedback_reputation"))
        rating_stars = round(rep * 5.0, 2) if rep is not None else None

        photo = user_obj.get("photo")
        avatar = None
        if isinstance(photo, dict):
            avatar = photo.get("full_size_url") or photo.get("url")
        elif isinstance(photo, str):
            avatar = photo

        verification = user_obj.get("verification") or {}
        email_verified = bool(
            isinstance(verification, dict)
            and isinstance(verification.get("email"), dict)
            and verification["email"].get("valid")
        )

        return VintedSellerProfile(
            id=str(user_obj.get("id") or user_id),
            login=str(user_obj["login"]),
            about=user_obj.get("about") or None,
            city=user_obj.get("city") or None,
            country=user_obj.get("country_title_local") or user_obj.get("country_title") or None,
            item_count=int(user_obj.get("item_count") or 0),
            sales_count=int(user_obj["given_item_count"]) if user_obj.get("given_item_count") is not None else None,
            purchases_count=int(user_obj["taken_item_count"]) if user_obj.get("taken_item_count") is not None else None,
            followers_count=int(user_obj.get("followers_count") or 0),
            following_count=int(user_obj.get("following_count") or 0),
            feedback_count=int(user_obj.get("feedback_count") or 0),
            rating_stars=rating_stars,
            feedback_reputation=rep,
            positive_feedback_count=int(user_obj.get("positive_feedback_count") or 0),
            neutral_feedback_count=int(user_obj.get("neutral_feedback_count") or 0),
            negative_feedback_count=int(user_obj.get("negative_feedback_count") or 0),
            is_business=bool(user_obj.get("business")),
            is_on_holiday=bool(user_obj.get("is_on_holiday")),
            last_logged_on=user_obj.get("last_loged_on_ts") or None,
            email_verified=email_verified,
            avatar=avatar,
            profile_url=str(user_obj.get("profile_url") or fallback_url),
        )

    # -------------------------------------------------------------------------
    # Catégories du catalogue
    # -------------------------------------------------------------------------
    def list_categories(self, country: str = "fr") -> list[VintedCategory]:
        """Retourne l'arborescence des catégories principales et sous-catégories Vinted."""
        code, cfg = self._resolve_country(country)
        if code in self._categories_cache:
            return self._categories_cache[code]

        domain = cfg["domain"]
        session = self._get_session(code)
        resp = session.get(
            f"https://{domain}/catalog",
            headers=self._headers(cfg),
            timeout=self.timeout,
        )
        if resp.status_code != 200:
            raise RuntimeError(f"Échec de récupération des catégories sur {domain} (HTTP {resp.status_code})")

        rsc = _extract_rsc_payload(resp.text)
        tree = _extract_json_at(rsc, '"catalogTree":[') or []

        categories: list[VintedCategory] = []
        for node in tree:
            if not isinstance(node, dict) or node.get("id") is None:
                continue
            subs: list[VintedSubCategory] = []
            for child in node.get("catalogs") or []:
                if isinstance(child, dict) and child.get("id") is not None and child.get("title"):
                    subs.append(VintedSubCategory(id=int(child["id"]), title=str(child["title"])))
            categories.append(
                VintedCategory(
                    id=int(node["id"]),
                    title=str(node.get("title") or ""),
                    subcategories=subs,
                )
            )

        if categories:
            self._categories_cache[code] = categories
        return categories
