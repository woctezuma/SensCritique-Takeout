from senscritique.api import graphql_query

PAGE_SIZE = 100

LISTS_QUERY = """
query UserLists($username: String!, $limit: Int, $offset: Int) {
  user(username: $username) {
    lists(limit: $limit, offset: $offset) {
      id
      label
      url
      listSubtype
      description
      products { annotation product { id title url } }
    }
  }
}
"""


def parse_listes(user_name='wok', verbose=False):
    data = {}
    offset = 0

    while True:
        result = graphql_query(
            LISTS_QUERY,
            {'username': user_name, 'limit': PAGE_SIZE, 'offset': offset},
        )
        listes = result['user']['lists']

        for liste in listes:
            liste_id = str(liste['id'])

            elements = {}
            for entry in liste.get('products') or []:
                product = entry.get('product') or {}
                elements[str(product['id'])] = {
                    'name': product.get('title'),
                    'url': product.get('url'),
                    'comment': entry.get('annotation'),
                }

            data[liste_id] = {
                'name': liste.get('label'),
                'link': liste.get('url'),
                'category': liste.get('listSubtype'),
                'description': liste.get('description'),
                'elements': elements,
            }

            if verbose:
                print('List n°{}: {}'.format(liste_id, data[liste_id]['name']))

        if len(listes) < PAGE_SIZE:
            break
        offset += PAGE_SIZE

    return data
