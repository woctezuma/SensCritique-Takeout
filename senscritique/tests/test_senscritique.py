import os
import tempfile
import unittest
from unittest import mock

import senscritique
from senscritique import api
from senscritique.process_collection import COLLECTION_QUERY, PAGE_SIZE
from senscritique.tests.test_parsing import dispatch_graphql


class TestParseMocked(unittest.TestCase):
    def setUp(self):
        self.interval_patcher = mock.patch.object(api, 'MIN_REQUEST_INTERVAL_SECONDS', 0)
        self.post_patcher = mock.patch('requests.post', side_effect=dispatch_graphql)
        self.interval_patcher.start()
        self.mocked_post = self.post_patcher.start()

    def tearDown(self):
        self.post_patcher.stop()
        self.interval_patcher.stop()

    def test_parse_with_wrong_arguments(self):
        with self.assertRaises(ValueError):
            senscritique.parse(user_name='wok', data_type='wrong_argument')

    def test_parse_collection(self):
        data = senscritique.parse(user_name='wok', data_type='collection')

        self.assertEqual(len(data), PAGE_SIZE + 1)
        all_types = {element['item_type'] for element in data.values()}
        self.assertIn('Film', all_types)

    def test_parse_critiques(self):
        data = senscritique.parse(user_name='wok', data_type='critiques')

        self.assertEqual(len(data), 1)
        self.assertEqual(data['42']['full_title'], 'Fight Club')

    def test_parse_listes(self):
        data = senscritique.parse(user_name='wok', data_type='listes')

        self.assertEqual(len(data), 2)
        kinds = {element['kind'] for element in data.values()}
        self.assertIn('list', kinds)
        self.assertIn('top', kinds)

    def test_parse_and_cache(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            with mock.patch(
                'senscritique.takeout.get_data_folder',
                return_value=tmp_dir + '/',
            ):
                downloaded_data = senscritique.parse_and_cache(
                    user_name='wok',
                    data_type='collection',
                )
                calls_after_download = self.mocked_post.call_count

                loaded_data = senscritique.parse_and_cache(
                    user_name='wok',
                    data_type='collection',
                )

        self.assertDictEqual(downloaded_data, loaded_data)
        self.assertGreater(calls_after_download, 0)
        self.assertEqual(self.mocked_post.call_count, calls_after_download)


@unittest.skipUnless(
    os.environ.get('SENS_CRITIQUE_LIVE'),
    'Set SENS_CRITIQUE_LIVE=1 to run against the live SensCritique API.',
)
class TestLiveApi(unittest.TestCase):
    def test_live_collection_smoke(self):
        result = api.graphql_query(
            COLLECTION_QUERY,
            {'username': 'wok', 'limit': 1, 'offset': 0},
        )

        self.assertIn('collection', result['user'])


if __name__ == '__main__':
    unittest.main()
