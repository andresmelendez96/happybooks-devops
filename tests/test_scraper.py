
from types import SimpleNamespace

import pytest

from happybooks import scraper


HTML_PRUEBA = """
<html>
<body>
    <article class="hb-card">
        <h2 class="hb-card__title">Hábitos Atómicos</h2>
        <p class="hb-card__author">James Clear</p>
        <span class="hb-card__compare-price">$79,000</span>
        <span class="hb-card__current-price">$59,250</span>
        <span class="hb-card__discount">25%</span>
        <a href="/products/habitos-atomicos">Ver libro</a>
    </article>
</body>
</html>
"""


def test_convert_price():
    assert scraper.convert_price("$59,250") == 59250
    assert scraper.convert_price(None) is None


def test_scrape_catalog_extrae_datos_correctamente(monkeypatch):
    respuesta = SimpleNamespace(
        text=HTML_PRUEBA,
        raise_for_status=lambda: None,
    )

    monkeypatch.setattr(
        scraper.requests,
        "get",
        lambda *args, **kwargs: respuesta,
    )

    df = scraper.scrape_catalog()

    assert len(df) == 1
    assert df.loc[0, "titulo"] == "Hábitos Atómicos"
    assert df.loc[0, "autor"] == "James Clear"
    assert df.loc[0, "precio_original_cop"] == 79000
    assert df.loc[0, "precio_actual_cop"] == 59250
    assert df.loc[0, "url"] == (
        "https://happybooks.com.co/products/habitos-atomicos"
    )


def test_scrape_catalog_sin_tarjetas_genera_error(monkeypatch):
    respuesta = SimpleNamespace(
        text="<html><body><p>Sin libros</p></body></html>",
        raise_for_status=lambda: None,
    )

    monkeypatch.setattr(
        scraper.requests,
        "get",
        lambda *args, **kwargs: respuesta,
    )

    with pytest.raises(ValueError, match="No se encontraron tarjetas"):
        scraper.scrape_catalog()
