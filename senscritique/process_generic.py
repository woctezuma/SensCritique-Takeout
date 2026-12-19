import warnings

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

    data = parser(user_name=user_name, verbose=verbose)

    if not data:
        warnings.warn(
            f'No {keyword} found for user {user_name!r}. The website may have '
            f'changed, or the user has no public {keyword}.',
        )

    return data
