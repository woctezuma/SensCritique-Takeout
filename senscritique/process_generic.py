from senscritique.process_collection import parse_collection
from senscritique.process_critiques import parse_critiques
from senscritique.process_listes import parse_listes

PARSERS = {
    'collection': parse_collection,
    'critiques': parse_critiques,
    'listes': parse_listes,
}


def parse_keyword(user_name='wok', keyword='collection', verbose=False):
    parser = PARSERS.get(keyword)
    if parser is None:
        return {}

    print('Parsing {} by {}.'.format(keyword, user_name))

    return parser(user_name=user_name, verbose=verbose)
