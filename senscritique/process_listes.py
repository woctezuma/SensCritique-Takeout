from senscritique.api import graphql_query

PAGE_SIZE = 100

LISTS_QUERY = """
query UserLists($username: String!, $limit: Int, $offset: Int, $productsLimit: Int, $productsOffset: Int) {
  user(username: $username) {
    lists(limit: $limit, offset: $offset) {
      id
      label
      url
      listSubtype
      description
      products(limit: $productsLimit, offset: $productsOffset) {
        annotation
        product { id title url }
      }
    }
  }
}
"""


def fetch_lists_page(user_name, lists_offset, products_offset=0):
    return graphql_query(
        LISTS_QUERY,
        {
            'username': user_name,
            'limit': PAGE_SIZE,
            'offset': lists_offset,
            'productsLimit': PAGE_SIZE,
            'productsOffset': products_offset,
        },
    )['user']['lists']


def add_products(elements, entries, verbose=False):
    for entry in entries:
        product = entry.get('product') or {}
        elements[str(product['id'])] = {
            'name': product.get('title'),
            'url': product.get('url'),
            'comment': entry.get('annotation'),
        }
        if verbose:
            print('-   item n°{}: {}'.format(product['id'], product.get('title')))


def parse_listes(user_name='wok', verbose=False):
    data = {}
    lists_offset = 0

    while True:
        listes = fetch_lists_page(user_name, lists_offset)

        for liste in listes:
            liste_id = str(liste['id'])
            products = liste.get('products') or []

            elements = {}
            add_products(elements, products, verbose=verbose)

            data[liste_id] = {
                'name': liste.get('label'),
                'link': liste.get('url'),
                'category': liste.get('listSubtype'),
                'description': liste.get('description'),
                'elements': elements,
                'products_are_truncated': len(products) == PAGE_SIZE,
                'lists_offset': lists_offset,
            }

            if verbose:
                print('List n°{}: {}'.format(liste_id, liste.get('label')))

        if len(listes) < PAGE_SIZE:
            break
        lists_offset += PAGE_SIZE

    for liste_id in list(data.keys()):
        liste = data[liste_id]
        lists_offset = liste.pop('lists_offset')
        truncated = liste.pop('products_are_truncated')
        if not truncated:
            continue

        products_offset = PAGE_SIZE
        while True:
            page = fetch_lists_page(user_name, lists_offset, products_offset)
            products = page[0].get('products') or []
            add_products(liste['elements'], products, verbose=verbose)
            if len(products) < PAGE_SIZE:
                break
            products_offset += PAGE_SIZE

    return data
