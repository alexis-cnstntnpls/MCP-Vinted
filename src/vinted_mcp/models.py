"""Modèles de données Pydantic pour le serveur MCP Vinted."""

from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field


class VintedSellerSummary(BaseModel):
    """Résumé du vendeur attaché à une annonce."""

    id: str = Field(description="Identifiant numérique du vendeur Vinted")
    login: Optional[str] = Field(default=None, description="Pseudonyme public du vendeur")
    avatar: Optional[str] = Field(default=None, description="URL de la photo de profil")
    rating_stars: Optional[float] = Field(default=None, description="Note moyenne convertie sur 5 étoiles")
    feedback_reputation: Optional[float] = Field(default=None, description="Score de réputation brut (0.0 à 1.0)")
    feedback_count: Optional[int] = Field(default=None, description="Nombre total d'évaluations")
    is_business: bool = Field(default=False, description="Indique si le vendeur dispose d'un compte Pro")
    profile_url: str = Field(description="URL du profil vendeur sur Vinted")


class VintedItemSummary(BaseModel):
    """Fiche synthétique d'un article dans les résultats de recherche."""

    id: str = Field(description="Identifiant unique de l'article Vinted")
    title: str = Field(description="Titre de l'annonce")
    price: float = Field(description="Prix de l'article hors frais de protection acheteurs")
    service_fee: Optional[float] = Field(default=None, description="Frais de protection acheteurs Vinted")
    total_price: Optional[float] = Field(default=None, description="Prix total incluant la protection acheteurs")
    currency: str = Field(default="EUR", description="Devise de vente (ex: EUR, GBP, PLN)")
    brand: Optional[str] = Field(default=None, description="Marque de l'article (ex: Nike, Zara)")
    size: Optional[str] = Field(default=None, description="Taille indiquée (ex: M, 40, L)")
    condition: Optional[str] = Field(default=None, description="État de l'article (ex: Neuf sans étiquette, Très bon état)")
    favourite_count: int = Field(default=0, description="Nombre d'ajouts en favoris")
    is_promoted: bool = Field(default=False, description="Annonce boostée / sponsorisée")
    is_business: bool = Field(default=False, description="Vendu par un vendeur Pro")
    seller_id: Optional[str] = Field(default=None, description="Identifiant numérique du vendeur")
    image_url: Optional[str] = Field(default=None, description="URL de l'image principale")
    images: list[str] = Field(default_factory=list, description="URLs des photos en haute résolution")
    country: str = Field(default="FR", description="Code pays du domaine Vinted interrogé")
    url: str = Field(description="Lien web direct vers l'annonce Vinted")


class VintedSearchResult(BaseModel):
    """Résultat paginé d'une recherche sur le catalogue Vinted."""

    query: str = Field(description="Mots-clés recherchés")
    country: str = Field(default="FR", description="Code pays du domaine Vinted interrogé")
    page: int = Field(default=1, description="Numéro de page actuel")
    count: int = Field(description="Nombre d'articles retournés dans cette réponse")
    total_entries: int = Field(default=0, description="Nombre total estimé d'articles correspondants")
    total_pages: int = Field(default=1, description="Nombre total de pages disponibles")
    has_next: bool = Field(default=False, description="Indique s'il existe une page suivante")
    filters_applied: dict[str, Any] = Field(default_factory=dict, description="Filtres de recherche appliqués")
    items: list[VintedItemSummary] = Field(default_factory=list, description="Liste des articles trouvés")


class VintedItemDetails(BaseModel):
    """Fiche descriptive complète d'un article Vinted."""

    id: str = Field(description="Identifiant unique de l'article")
    title: str = Field(description="Titre complet de l'annonce")
    description: Optional[str] = Field(default=None, description="Description complète rédigée par le vendeur")
    price: float = Field(description="Prix de l'article hors frais")
    currency: str = Field(default="EUR", description="Devise")
    brand: Optional[str] = Field(default=None, description="Marque")
    brand_id: Optional[str] = Field(default=None, description="Identifiant numérique de la marque sur Vinted")
    size: Optional[str] = Field(default=None, description="Taille")
    condition: Optional[str] = Field(default=None, description="État de l'article")
    color: Optional[str] = Field(default=None, description="Couleur")
    category: Optional[str] = Field(default=None, description="Catégorie (ex: Femmes Baskets)")
    catalog_id: Optional[str] = Field(default=None, description="Identifiant numérique de catégorie Vinted")
    upload_date: Optional[str] = Field(default=None, description="Date ou ancienneté de publication")
    attributes: dict[str, str] = Field(default_factory=dict, description="Attributs détaillés de l'annonce")
    images: list[str] = Field(default_factory=list, description="Galerie d'images haute résolution")
    can_buy: bool = Field(default=True, description="Indique si l'article est achetable")
    instant_buy: bool = Field(default=True, description="Achat immédiat disponible")
    is_reserved: bool = Field(default=False, description="Article réservé")
    is_business: bool = Field(default=False, description="Vendu par un compte professionnel")
    seller: Optional[VintedSellerSummary] = Field(default=None, description="Résumé du vendeur")
    country: str = Field(default="FR", description="Code pays du domaine Vinted")
    url: str = Field(description="URL web directe de l'annonce")


class VintedSellerProfile(BaseModel):
    """Profil public complet d'un membre / vendeur Vinted."""

    id: str = Field(description="Identifiant numérique du membre")
    login: str = Field(description="Pseudonyme public")
    about: Optional[str] = Field(default=None, description="Bio / présentation du membre")
    city: Optional[str] = Field(default=None, description="Ville")
    country: Optional[str] = Field(default=None, description="Pays")
    item_count: int = Field(default=0, description="Nombre d'articles actuellement dans le dressing")
    sales_count: Optional[int] = Field(default=None, description="Nombre d'articles vendus (given_item_count)")
    purchases_count: Optional[int] = Field(default=None, description="Nombre d'articles achetés (taken_item_count)")
    followers_count: int = Field(default=0, description="Nombre d'abonnés")
    following_count: int = Field(default=0, description="Nombre d'abonnements")
    feedback_count: int = Field(default=0, description="Nombre total d'évaluations reçues")
    rating_stars: Optional[float] = Field(default=None, description="Note moyenne sur 5 étoiles")
    feedback_reputation: Optional[float] = Field(default=None, description="Réputation brute (0.0 à 1.0)")
    positive_feedback_count: int = Field(default=0, description="Avis positifs")
    neutral_feedback_count: int = Field(default=0, description="Avis neutres")
    negative_feedback_count: int = Field(default=0, description="Avis négatifs")
    is_business: bool = Field(default=False, description="Compte Vinted Pro")
    is_on_holiday: bool = Field(default=False, description="Dressing actuellement en mode vacances")
    last_logged_on: Optional[str] = Field(default=None, description="Dernière connexion ISO")
    email_verified: bool = Field(default=False, description="Adresse e-mail vérifiée")
    avatar: Optional[str] = Field(default=None, description="URL de la photo de profil")
    profile_url: str = Field(description="URL publique du dressing Vinted")


class VintedSubCategory(BaseModel):
    """Sous-catégorie du catalogue Vinted."""

    id: int = Field(description="Identifiant numérique de catégorie (à passer dans catalog_ids)")
    title: str = Field(description="Nom de la sous-catégorie")


class VintedCategory(BaseModel):
    """Catégorie principale du catalogue Vinted."""

    id: int = Field(description="Identifiant numérique de catégorie (à passer dans catalog_ids)")
    title: str = Field(description="Nom de la catégorie")
    subcategories: list[VintedSubCategory] = Field(default_factory=list, description="Sous-catégories directes")
