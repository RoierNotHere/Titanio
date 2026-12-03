from flask import Flask, jsonify
import cloudscraper
import requests
from bs4 import BeautifulSoup

app = Flask(__name__)

# ---- CONFIGURACIÓN ----
URL = "https://tradingeconomics.com/commodity/titanium"
MATERIAL = "Titanio (Kilogramo)"
URL_TASA = "https://open.er-api.com/v6/latest/USD"
TASA_RESPALDO = 7.2  # CNY por 1 USD, solo se usa si falla la API de tasas. Ajústala.
# -----------------------


def a_numero(texto):
    try:
        return float(texto.strip().replace(',', ''))
    except (ValueError, AttributeError):
        return None


def obtener_tasa_cny():
    """CNY por 1 USD. Si falla la consulta, usa la tasa de respaldo."""
    try:
        r = requests.get(URL_TASA, timeout=5)
        tasa = r.json()["rates"]["CNY"]
        if tasa and tasa > 0:
            return float(tasa)
    except Exception:
        pass
    return TASA_RESPALDO


def respuesta(payload, status_code=200):
    r = jsonify(payload)
    r.status_code = status_code
    r.headers['Access-Control-Allow-Origin'] = '*'
    return r


@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def precio_titanio(path):
    try:
        scraper = cloudscraper.create_scraper(
            browser={'browser': 'chrome', 'platform': 'windows', 'desktop': True}
        )
        res = scraper.get(URL, timeout=10)

        if res.status_code != 200:
            return respuesta({"material": MATERIAL, "valor": None}, 502)

        soup = BeautifulSoup(res.text, 'html.parser')
        span = soup.find('span', id='market_last')
        precio_cny = a_numero(span.get_text()) if span else None

        if precio_cny is None:
            return respuesta({"material": MATERIAL, "valor": None}, 502)

        valor_usd = round(precio_cny / obtener_tasa_cny(), 2)
        return respuesta({"material": MATERIAL, "valor": valor_usd})

    except Exception:
        return respuesta({"material": MATERIAL, "valor": None}, 502)
