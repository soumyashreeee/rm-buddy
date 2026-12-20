from callprep.engine import analyse_book, analyse_customer
from callprep.grok_client import FixtureGrokClient
from callprep.pipeline import build_brief


def fact_for(sources, customer_id):
    return analyse_customer(sources, customer_id)


def ranked(sources):
    return analyse_book(sources)


def brief_for(sources, customer_id, tmp_path, override=None):
    client = FixtureGrokClient(override=override)
    return build_brief(sources, customer_id, client, out_dir=tmp_path)
