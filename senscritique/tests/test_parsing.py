import re
import sys
import tempfile
import unittest
import warnings
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from unittest import mock

import requests

import senscritique
from senscritique import api
from senscritique.__main__ import main as cli_main
from senscritique.data_utils import get_save_filename
from senscritique.process_collection import parse_collection
from senscritique.process_critiques import parse_critiques
from senscritique.process_generic import parse_keyword
from senscritique.process_listes import add_products, parse_listes


class FakeResponse:
    def __init__(self, payload, status_code=200, headers=None):
        self._payload = payload
        self.status_code = status_code
        self.headers = headers or {}

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError('HTTP {}'.format(self.status_code))


def make_product(product_id, title):
    return {
        'id': product_id,
        'url': '/film/{}/{}'.format(title.lower().replace(' ', '_'), product_id),
        'title': title,
        'originalTitle': None,
        'yearOfProduction': 2000 + product_id,
        'universe': 1,
        'category': 'Film',
        'rating': 7.5,
        'gameSystems': [{'id': 1, 'label': 'PC'}],
        'directors': [{'name': 'Some Director'}],
        'authors': None,
        'creators': None,
        'developers': None,
        'medias': {'picture': 'https://media.senscritique.com/pic.jpg'},
        'otherUserInfos': {
            'rating': 8,
            'dateDone': '2023-01-01T00:00:00.000Z',
            'isDone': True,
            'isWished': False,
            'review': None,
        },
    }


def make_collection_payload(products, total):
    return {
        'data': {
            'user': {
                'collection': {
                    'total': total,
                    'products': products,
                },
            },
        },
    }


def make_reviews_payload(items):
    return {'data': {'user': {'reviews': {'items': items}}}}


def make_review_payload(review_id):
    return {
        'data': {
            'review': {
                'id': review_id,
                'title': 'A review',
                'url': '/film/some_film/critique/{}'.format(review_id),
                'bodyText': '<p>Full content</p>',
                'rating': 9,
                'dateCreation': '2017-09-25T03:46:12.000Z',
                'author': {'username': 'wok'},
                'product': {
                    'id': 363185,
                    'title': 'Fight Club',
                    'url': '/film/fight_club/363185',
                    'universe': 1,
                    'rating': 8.1,
                },
            },
        },
    }


def make_lists_payload(listes, total=None):
    return {'data': {'user': {'listsCreated': {'total': total if total is not None else len(listes), 'items': listes}}}}


def dispatch_graphql(url, json=None, headers=None, **kwargs):
    query = json['query']
    if 'collection(' in query:
        from senscritique.process_collection import PAGE_SIZE

        offset = json['variables']['offset']
        total = PAGE_SIZE + 1
        if offset == 0:
            products = [
                make_product(i, 'Film {}'.format(i)) for i in range(1, PAGE_SIZE + 1)
            ]
            return FakeResponse(make_collection_payload(products, total))
        return FakeResponse(make_collection_payload([make_product(total, 'Last film')], total))
    if 'reviews(' in query:
        items = [{'id': 42, 'title': 'A review', 'url': '/film/x/critique/42'}]
        return FakeResponse(make_reviews_payload(items))
    if 'review(id' in query:
        return FakeResponse(make_review_payload(json['variables']['id']))
    if 'listsCreated(' in query:
        lists_offset = json['variables']['offset']
        products_offset = json['variables']['productsOffset']
        if lists_offset > 0:
            return FakeResponse(make_lists_payload([]))

        entries = []
        if products_offset == 0:
            entries = [
                {
                    'annotation': 'A comment',
                    'product': {'id': 777, 'title': 'First item', 'url': '/film/a/777'},
                },
            ]
        elif products_offset == 1:
            entries = [
                {
                    'annotation': None,
                    'product': {'id': 888, 'title': 'Second item', 'url': '/film/b/888'},
                },
            ]

        listes = [
            {
                'id': 123,
                'label': 'My list',
                'url': '/liste/my_list/123',
                'listSubtype': 22,
                'description': 'A description',
                'products': entries,
            },
            {
                'id': 999,
                'label': 'My top 10',
                'url': '/top/my_top_10/999',
                'listSubtype': 24,
                'description': None,
                'products': [],
            },
        ]
        return FakeResponse(make_lists_payload(listes))
    raise AssertionError('Unexpected query: ' + query)


class TestGraphqlClient(unittest.TestCase):
    def test_graphql_query_success(self):
        with mock.patch.object(api, 'MIN_REQUEST_INTERVAL_SECONDS', 0):
            with mock.patch('requests.post', return_value=FakeResponse({'data': {'ok': True}})):
                self.assertEqual(api.graphql_query('{ ok }'), {'ok': True})

    def test_graphql_query_errors(self):
        payload = {'errors': [{'message': 'boom'}]}
        with mock.patch.object(api, 'MIN_REQUEST_INTERVAL_SECONDS', 0):
            with mock.patch('requests.post', return_value=FakeResponse(payload)):
                with self.assertRaises(RuntimeError):
                    api.graphql_query('{ ok }')

    def test_graphql_query_retries_on_429(self):
        responses = [
            FakeResponse({}, status_code=429),
            FakeResponse({'data': {'ok': True}}),
        ]
        with mock.patch.object(api, 'MIN_REQUEST_INTERVAL_SECONDS', 0), mock.patch.object(
            api,
            'BASE_RETRY_DELAY_SECONDS',
            0,
        ):
            with mock.patch('requests.post', side_effect=responses) as mocked:
                self.assertEqual(api.graphql_query('{ ok }'), {'ok': True})
        self.assertEqual(mocked.call_count, 2)

    def test_graphql_query_honors_retry_after(self):
        responses = [
            FakeResponse({}, status_code=429, headers={'Retry-After': '7'}),
            FakeResponse({'data': {'ok': True}}),
        ]
        with mock.patch.object(api, 'MIN_REQUEST_INTERVAL_SECONDS', 0), mock.patch(
            'senscritique.api.time.sleep',
        ) as mocked_sleep:
            with mock.patch('requests.post', side_effect=responses):
                self.assertEqual(api.graphql_query('{ ok }'), {'ok': True})
        mocked_sleep.assert_called_once_with(7.0)

    def test_retry_delay_parses_http_date(self):
        retry_at = datetime.now(timezone.utc) + timedelta(seconds=30)
        response = FakeResponse(
            {},
            headers={'Retry-After': format_datetime(retry_at, usegmt=True)},
        )

        delay = api._get_retry_delay(1, response)

        self.assertGreater(delay, 0)
        self.assertLessEqual(delay, 30)

    def test_retry_delay_includes_jitter(self):
        with mock.patch.object(api, 'BASE_RETRY_DELAY_SECONDS', 4), mock.patch.object(
            api.random,
            'uniform',
            return_value=1.5,
        ) as mocked_uniform:
            self.assertEqual(api._get_retry_delay(2), 9.5)
        mocked_uniform.assert_called_once_with(0, 4)

    def test_graphql_query_retries_on_connection_error(self):
        responses = [
            requests.ConnectionError('connection reset'),
            FakeResponse({'data': {'ok': True}}),
        ]
        with mock.patch.object(api, 'MIN_REQUEST_INTERVAL_SECONDS', 0), mock.patch.object(
            api,
            'BASE_RETRY_DELAY_SECONDS',
            0,
        ):
            with mock.patch('requests.post', side_effect=responses) as mocked:
                self.assertEqual(api.graphql_query('{ ok }'), {'ok': True})
        self.assertEqual(mocked.call_count, 2)

    def test_graphql_query_gives_up_after_max_attempts(self):
        with mock.patch.object(api, 'MIN_REQUEST_INTERVAL_SECONDS', 0), mock.patch.object(
            api,
            'BASE_RETRY_DELAY_SECONDS',
            0,
        ):
            with mock.patch(
                'requests.post',
                side_effect=requests.ConnectionError('down'),
            ) as mocked:
                with self.assertRaises(requests.ConnectionError):
                    api.graphql_query('{ ok }')
        self.assertEqual(mocked.call_count, api.MAX_ATTEMPTS)

    def test_graphql_query_uses_timeout(self):
        with mock.patch.object(api, 'MIN_REQUEST_INTERVAL_SECONDS', 0):
            with mock.patch(
                'requests.post',
                return_value=FakeResponse({'data': {'ok': True}}),
            ) as mocked:
                api.graphql_query('{ ok }')
        self.assertEqual(mocked.call_args.kwargs['timeout'], api.REQUEST_TIMEOUT_SECONDS)


class TestParseCollection(unittest.TestCase):
    def test_parse_collection_pagination_and_fields(self):
        with mock.patch.object(api, 'MIN_REQUEST_INTERVAL_SECONDS', 0):
            with mock.patch('requests.post', side_effect=dispatch_graphql):
                data = parse_collection(user_name='wok')

        from senscritique.process_collection import PAGE_SIZE

        self.assertEqual(len(data), PAGE_SIZE + 1)
        first = data['1']
        self.assertEqual(first['name'], 'Film 1')
        self.assertEqual(first['item_type'], 'Film')
        self.assertEqual(first['release_date'], 2001)
        self.assertEqual(first['site_rating'], 7.5)
        self.assertEqual(first['user_rating'], 8)
        self.assertEqual(first['game_system'], 'PC')
        self.assertEqual(first['author'], 'Some Director')
        self.assertEqual(data[str(PAGE_SIZE + 1)]['name'], 'Last film')


class TestParseCritiques(unittest.TestCase):
    def test_parse_critiques(self):
        with mock.patch.object(api, 'MIN_REQUEST_INTERVAL_SECONDS', 0):
            with mock.patch('requests.post', side_effect=dispatch_graphql):
                data = parse_critiques(user_name='wok')

        self.assertEqual(len(data), 1)
        review = data['42']
        self.assertEqual(review['title'], 'A review')
        self.assertEqual(review['rating'], 9)
        self.assertEqual(review['link'], '/film/some_film/critique/42')
        self.assertEqual(review['date'], '2017-09-25T03:46:12.000Z')
        self.assertEqual(review['content'], '<p>Full content</p>')
        self.assertEqual(review['full_title'], 'Fight Club')


class TestParseListes(unittest.TestCase):
    def test_parse_listes(self):
        with mock.patch.object(api, 'MIN_REQUEST_INTERVAL_SECONDS', 0):
            with mock.patch('requests.post', side_effect=dispatch_graphql):
                data = parse_listes(user_name='wok')

        self.assertEqual(len(data), 2)
        liste = data['123']
        self.assertEqual(liste['name'], 'My list')
        self.assertEqual(liste['link'], '/liste/my_list/123')
        self.assertEqual(liste['kind'], 'list')
        self.assertEqual(liste['description'], 'A description')
        self.assertEqual(liste['elements']['777']['name'], 'First item')
        self.assertEqual(liste['elements']['777']['comment'], 'A comment')
        self.assertEqual(data['999']['kind'], 'top')

    def test_parse_listes_paginates_products(self):
        import senscritique.process_listes as process_listes

        with mock.patch.object(api, 'MIN_REQUEST_INTERVAL_SECONDS', 0), mock.patch.object(
            process_listes,
            'PAGE_SIZE',
            1,
        ):
            with mock.patch('requests.post', side_effect=dispatch_graphql):
                data = parse_listes(user_name='wok')

        liste = data['123']
        self.assertEqual(set(liste['elements'].keys()), {'777', '888'})
        self.assertEqual(liste['elements']['888']['name'], 'Second item')
        self.assertNotIn('products_are_truncated', liste)
        self.assertNotIn('lists_offset', liste)

    def test_parse_listes_paginates_non_first_list(self):
        import senscritique.process_listes as process_listes

        def entry(product_id):
            return {
                'annotation': None,
                'product': {
                    'id': product_id,
                    'title': product_id,
                    'url': '/film/{}'.format(product_id),
                },
            }

        def fake_fetch(user_name, lists_offset, products_offset=0):
            if products_offset == 0:
                products_by_list = [[], [entry('b0')]]
            elif products_offset == 1:
                products_by_list = [[], [entry('b1')]]
            else:
                products_by_list = [[], []]
            items = [
                {'id': item_id, 'products': products}
                for item_id, products in zip((1, 2), products_by_list)
            ]
            return {'total': 2, 'items': items}

        with mock.patch.object(process_listes, 'PAGE_SIZE', 1), mock.patch.object(
            process_listes,
            'fetch_lists_page',
            side_effect=fake_fetch,
        ):
            data = parse_listes(user_name='wok')

        self.assertEqual(data['1']['elements'], {})
        self.assertEqual(set(data['2']['elements']), {'b0', 'b1'})

    def test_add_products_skips_null_products(self):
        elements = {}
        entries = [
            {'annotation': None, 'product': None},
            {
                'annotation': None,
                'product': {'id': 1, 'title': 'One', 'url': '/film/1'},
            },
        ]

        add_products(elements, entries)

        self.assertEqual(set(elements), {'1'})

    def test_get_kind(self):
        from senscritique.process_listes import get_kind

        self.assertEqual(get_kind('/liste/foo/1'), 'list')
        self.assertEqual(get_kind('/top/foo/1'), 'top')
        self.assertEqual(get_kind('/top/resultats/foo/1'), 'poll')
        self.assertEqual(get_kind(None), 'list')


class TestParseKeyword(unittest.TestCase):
    def test_unknown_keyword(self):
        self.assertEqual(parse_keyword(user_name='wok', keyword='wrong_argument'), {})


class TestDataUtils(unittest.TestCase):
    def test_get_save_filename(self):
        filename = get_save_filename(user_name='wok', data_type='collection')
        self.assertRegex(filename, re.compile(r'^\d{8}_wok_collection\.json$'))


class TestCli(unittest.TestCase):
    def test_main(self):
        argv = ['senscritique', 'wok', 'critiques']
        with mock.patch('senscritique.__main__.parse_and_cache') as mocked, mock.patch.object(
            sys,
            'argv',
            argv,
        ):
            cli_main()

        mocked.assert_called_once_with(user_name='wok', data_type='critiques', verbose=False)

    def test_main_invalid_data_type(self):
        argv = ['senscritique', 'wok', 'wrong_argument']
        with mock.patch.object(sys, 'argv', argv):
            with self.assertRaises(SystemExit):
                cli_main()


class TestTakeout(unittest.TestCase):
    def test_version_is_exposed(self):
        self.assertRegex(senscritique.__version__, re.compile(r'^\d+\.\d+\.\d+$'))

    def test_parse_with_unknown_data_type_raises(self):
        with self.assertRaises(ValueError):
            senscritique.parse(user_name='wok', data_type='wrong_argument')

    def test_parse_and_cache_validates_data_type_on_cache_hit(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            filename = get_save_filename(
                user_name='wok',
                data_type='wrong_argument',
            )
            Path(tmp_dir, filename).write_text('{}', encoding='utf8')
            with mock.patch(
                'senscritique.takeout.get_data_folder',
                return_value=tmp_dir + '/',
            ):
                with self.assertRaises(ValueError):
                    senscritique.parse_and_cache(
                        user_name='wok',
                        data_type='wrong_argument',
                    )

    def test_print_data_creates_custom_parent(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_path = Path(tmp_dir) / 'custom' / 'nested' / 'data.json'
            default_folder = str(Path(tmp_dir) / 'default') + '/'
            with mock.patch(
                'senscritique.takeout.get_data_folder',
                return_value=default_folder,
            ):
                senscritique.print_data({'key': 'value'}, str(output_path))

            self.assertEqual(
                output_path.read_text(encoding='utf8'),
                '{"key": "value"}',
            )

    def test_parse_keyword_warns_on_empty_result(self):
        empty_parser = mock.Mock(return_value={})
        with mock.patch.dict(
            'senscritique.process_generic.PARSERS',
            {'collection': empty_parser},
        ):
            with warnings.catch_warnings(record=True) as records:
                warnings.simplefilter('always')
                data = parse_keyword(user_name='Ghost', keyword='collection')

        self.assertEqual(data, {})
        empty_parser.assert_called_once()
        self.assertTrue(
            any('No collection found' in str(record.message) for record in records),
        )


if __name__ == '__main__':
    unittest.main()
