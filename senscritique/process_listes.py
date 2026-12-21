from senscritique.api import graphql_query

PAGE_SIZE = 100

LISTS_QUERY = """
query UserListsCreated($username: String!, $limit: Int, $offset: Int, $productsLimit: Int, $productsOffset: Int) {
  user(username: $username) {
    listsCreated(limit: $limit, offset: $offset) {
      total
      items {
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
}
"""


def get_kind(url):
    if not url:
        return 'list'
    if '/top/resultats/' in url:
        return 'poll'
    if '/top/' in url:
        return 'top'
    return 'list'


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
    )['user']['listsCreated']


def add_products(elements, entries, verbose=False):
    for entry in entries:
        product = entry.get('product')
        if not product:
            continue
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
        result = fetch_lists_page(user_name, lists_offset)
        items = result['items']

        for item in items:
            item_id = str(item['id'])
            products = item.get('products') or []

            elements = {}
            add_products(elements, products, verbose=verbose)

            data[item_id] = {
                'name': item.get('label'),
                'link': item.get('url'),
                'kind': get_kind(item.get('url')),
                'category': item.get('listSubtype'),
                'description': item.get('description'),
                'elements': elements,
                'products_are_truncated': len(products) == PAGE_SIZE,
                'lists_offset': lists_offset,
            }

            if verbose:
                print('List n°{}: {}'.format(item_id, item.get('label')))

        total = result.get('total') or 0
        lists_offset += PAGE_SIZE
        if not items or lists_offset >= total:
            break

    for item_id in list(data.keys()):
        item = data[item_id]
        lists_offset = item.pop('lists_offset')
        truncated = item.pop('products_are_truncated')
        if not truncated:
            continue

        products_offset = PAGE_SIZE
        while True:
            page = fetch_lists_page(user_name, lists_offset, products_offset)
            page_item = next(
                (entry for entry in page['items'] if str(entry['id']) == item_id),
                None,
            )
            if page_item is None:
                raise RuntimeError(
                    f'List {item_id} disappeared while paginating its products.',
                )
            products = page_item.get('products') or []
            add_products(item['elements'], products, verbose=verbose)
            if len(products) < PAGE_SIZE:
                break
            products_offset += PAGE_SIZE

    return data
