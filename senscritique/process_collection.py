from senscritique.api import graphql_query

PAGE_SIZE = 100

COLLECTION_QUERY = """
query UserCollection($username: String!, $limit: Int, $offset: Int) {
  user(username: $username) {
    collection(limit: $limit, offset: $offset) {
      total
      products {
        id
        url
        title
        originalTitle
        yearOfProduction
        universe
        category
        rating
        gameSystems { id label }
        directors { name }
        authors { name }
        creators { name }
        developers { name }
        medias { picture }
        otherUserInfos(username: $username) {
          rating
          dateDone
          isDone
          isWished
          review { id }
        }
      }
    }
  }
}
"""


def get_author(product):
    persons = (
        product.get('directors')
        or product.get('authors')
        or product.get('creators')
        or product.get('developers')
    )
    if not persons:
        return None
    return ', '.join(person['name'] for person in persons)


def parse_collection(user_name='wok', verbose=False):
    data = {}
    offset = 0

    while True:
        result = graphql_query(
            COLLECTION_QUERY,
            {'username': user_name, 'limit': PAGE_SIZE, 'offset': offset},
        )
        collection = result['user']['collection']
        products = collection['products']

        for product in products:
            item_id = str(product['id'])
            user_infos = product.get('otherUserInfos') or {}
            game_systems = product.get('gameSystems') or []
            medias = product.get('medias') or {}

            data[item_id] = {
                'name': product.get('title'),
                'url': product.get('url'),
                'item_type': product.get('category'),
                'universe': product.get('universe'),
                'release_date': product.get('yearOfProduction'),
                'site_rating': product.get('rating'),
                'user_rating': user_infos.get('rating'),
                'date_done': user_infos.get('dateDone'),
                'is_done': user_infos.get('isDone'),
                'is_wished': user_infos.get('isWished'),
                'game_system': ', '.join(gs['label'] for gs in game_systems) or None,
                'author': get_author(product),
                'picture': medias.get('picture'),
            }

            if verbose:
                print('-   item n°{}: {}'.format(item_id, data[item_id]['name']))

        offset += PAGE_SIZE
        total = collection.get('total') or 0
        if not products or offset >= total:
            break

    return data
