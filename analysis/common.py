"""Shared helpers: config, paths, database engine."""
import os, pathlib, yaml
from dotenv import load_dotenv
from sqlalchemy import create_engine

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "analysis" / "output"
EXPORT = ROOT / "data" / "export"
for p in (RAW, OUT, EXPORT):
    p.mkdir(parents=True, exist_ok=True)


def cfg():
    return yaml.safe_load(open(ROOT / "config.yaml", encoding="utf-8"))


def engine():
    load_dotenv(ROOT / ".env")
    e = os.environ
    url = (f"postgresql+psycopg2://{e['POSTGRES_USER']}:{e['POSTGRES_PASSWORD']}"
           f"@{e.get('POSTGRES_HOST', 'localhost')}:{e.get('POSTGRES_HOST_PORT', '5433')}/{e['POSTGRES_DB']}")
    return create_engine(url)


def threshold_m(speed_kmh, minutes):
    """distance = speed x time.  4.8 km/h x 15 min = 1200 m."""
    return speed_kmh * 1000 / 60 * minutes
