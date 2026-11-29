
"""Extrae el catálogo de libros de Happy Books Colombia."""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://happybooks.com.co/"
OUTPUT_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
        / "catalogo_happy_books_scraped.csv"
)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; HappyBooksAcademicProject/1.0)"
}


def convert_price(text: str | None) -> int | None:
    """Convierte un precio como '$79,000' en un número entero."""
    if not text:
        return None

    numbers = re.sub(r"[^\d]", "", text)
    return int(numbers) if numbers else None


def scrape_catalog() -> pd.DataFrame:
    """Descarga y extrae los libros publicados en la página principal."""
    response = requests.get(
        BASE_URL,
        headers=HEADERS,
        timeout=30,
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    cards = soup.select("article.hb-card")

    if not cards:
        raise ValueError(
            "No se encontraron tarjetas de libros. "
            "Es posible que la estructura de la página haya cambiado."
        )

    books = []

    for card in cards:
        title = card.select_one(".hb-card__title")
        author = card.select_one(".hb-card__author")
        original_price = card.select_one(
            ".hb-card__compare-price"
        )
        current_price = card.select_one(
            ".hb-card__current-price"
        )
        discount = card.select_one(".hb-card__discount")
        link = card.select_one("a[href*='/products/']")

        books.append({
            "titulo": (
                title.get_text(" ", strip=True) if title else None
            ),
            "autor": (
                author.get_text(" ", strip=True) if author else None
            ),
            "precio_original_cop": convert_price(
                original_price.get_text(strip=True)
                if original_price else None
            ),
            "precio_actual_cop": convert_price(
                current_price.get_text(strip=True)
                if current_price else None
            ),
            "descuento": (
                discount.get_text(strip=True)
                if discount else None
            ),
            "url": (
                urljoin(BASE_URL, link["href"])
                if link and link.get("href") else None
            ),
        })

    df = pd.DataFrame(books)

    # Conservar únicamente registros con título y URL.
    df = df.dropna(subset=["titulo", "url"])

    # Evitar registros duplicados.
    df = df.drop_duplicates(subset=["url"])

    df = df.reset_index(drop=True)

    if df.empty:
        raise ValueError("La extracción no produjo registros válidos.")

    if df["precio_actual_cop"].isna().any():
        raise ValueError(
            "Se encontraron libros sin precio actual válido."
        )

    return df


def main() -> None:
    """Ejecuta la extracción y guarda el catálogo en formato CSV."""
    print("Iniciando extracción del catálogo Happy Books...")

    df = scrape_catalog()

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    df.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8-sig",
    )

    print("Extracción completada correctamente.")
    print(f"Libros encontrados: {len(df)}")
    print(f"URLs únicas: {df['url'].nunique()}")
    print(f"Archivo generado: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
