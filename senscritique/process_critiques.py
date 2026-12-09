from senscritique.api import graphql_query

PAGE_SIZE = 100

REVIEWS_QUERY = """
query UserReviews($username: String!, $limit: Int, $offset: Int) {
  user(username: $username) {
    reviews(limit: $limit, offset: $offset) {
      items { id title url }
    }
  }
}
"""

REVIEW_QUERY = """
query Review($id: Int!) {
  review(id: $id) {
    id
    title
    url
    bodyText
    rating
    dateCreation
    author { username }
    product { id title url universe rating }
  }
}
"""


def parse_critiques(user_name='wok', verbose=False):
    data = {}
    offset = 0

    while True:
        result = graphql_query(
            REVIEWS_QUERY,
            {'username': user_name, 'limit': PAGE_SIZE, 'offset': offset},
        )
        items = result['user']['reviews']['items']

        for item in items:
            review_id = str(item['id'])
            review = graphql_query(REVIEW_QUERY, {'id': item['id']})['review']
            product = review.get('product') or {}

            data[review_id] = {
                'title': review.get('title'),
                'rating': review.get('rating'),
                'link': review.get('url'),
                'date': review.get('dateCreation'),
                'content': review.get('bodyText'),
                'full_title': product.get('title'),
                'product_url': product.get('url'),
                'site_rating': product.get('rating'),
            }

            if verbose:
                print('-   review n°{}: {}'.format(review_id, data[review_id]['title']))

        if len(items) < PAGE_SIZE:
            break
        offset += PAGE_SIZE

    return data
