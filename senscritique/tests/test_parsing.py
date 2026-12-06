import re
import sys
import unittest
from unittest import mock

from bs4 import BeautifulSoup

from senscritique.__main__ import main as cli_main
from senscritique.data_utils import get_save_filename
from senscritique.parse_utils import get_item_id, get_num_pages, get_review_id
from senscritique.process_collection import get_collection_url
from senscritique.process_critiques import get_critiques_url, parse_critiques_page
from senscritique.process_listes import get_listes_url, parse_listes_page
from senscritique.utils import (
    get_base_url,
    get_url_for_liste,
    improve_readability,
    read_soup_result,
)

CRITIQUES_LIST_HTML = """
<html><body>
<article class="ere-review ere-box">
  <button class="ere-review-overview" data-sc-review-id="42"></button>
  <h3 class="d-heading2 ere-review-heading">A great game</h3>
  <p class="ere-review-excerpt">An excerpt</p>
  <span class="ere-review-gamesystem">PC</span>
  <div class="elrua-useraction-action">4</div>
  <a class="ere-review-anchor" href="/review/42"></a>
  <footer class="ere-review-details"><time>2023-01-01</time></footer>
</article>
</body></html>
"""

CRITIQUE_FULL_HTML = """
<html><body>
<h1 class="rvi-cover-title">A great game (full title)</h1>
<div class="d-grid-main">
  <div class="rvi-review-content">Full review content</div>
  <div data-rel="likebar" data-sc-positive-count="7" data-sc-negative-count="1"></div>
</div>
</body></html>
"""

LISTES_LIST_HTML = """
<html><body>
<li class="elth-thumbnail by3">
  <span class="elth-universe-label">Films</span>
  <a class="elth-thumbnail-title" href="/liste/top/123">My list</a>
</li>
</body></html>
"""

LISTE_PAGER_HTML = """
<html><body>
<a class="eipa-anchor" data-sc-pager-page="2"></a>
</body></html>
"""

LISTE_PAGE_1_HTML = """
<html><body>
<div data-rel="list-description">A description</div>
<div class="elli-content">
  <a class="elco-anchor" id="product-title-777">First item</a>
  <div class="elli-annotation-content">First comment</div>
</div>
</body></html>
"""

LISTE_PAGE_2_HTML = """
<html><body>
<div data-rel="list-description">A description</div>
<div class="elli-content">
  <a class="elco-anchor" id="product-title-888">Second item</a>
  <div class="elli-annotation-content">Second comment</div>
</div>
</body></html>
"""


def make_response(html):
    response = mock.Mock()
    response.content = html
    return response


def dispatch_critiques(url, **kwargs):
    if 'critiques/page-' in url:
        return make_response(CRITIQUES_LIST_HTML)
    return make_response(CRITIQUE_FULL_HTML)


def dispatch_listes(url, **kwargs):
    if 'listes/all/all/likes/page-' in url:
        return make_response(LISTES_LIST_HTML)
    if url.endswith('/sc2/liste/123/'):
        return make_response(LISTE_PAGER_HTML)
    if 'page-1.ajax' in url:
        return make_response(LISTE_PAGE_1_HTML)
    return make_response(LISTE_PAGE_2_HTML)


class TestUrls(unittest.TestCase):
    def test_get_base_url(self):
        self.assertEqual(get_base_url(), 'https://old.senscritique.com/')
        self.assertEqual(get_base_url(user_name='wok'), 'https://old.senscritique.com/wok/')

    def test_get_url_for_liste(self):
        self.assertEqual(
            get_url_for_liste(item_id_for_liste=123),
            'https://old.senscritique.com/sc2/liste/123/',
        )
        self.assertEqual(
            get_url_for_liste(item_id_for_liste=123, page_no_within_list=2),
            'https://old.senscritique.com/sc2/liste/123/page-2.ajax',
        )

    def test_get_collection_url(self):
        url = get_collection_url(user_name='wok', page_no=3)
        self.assertTrue(url.startswith('https://old.senscritique.com/wok/collection/'))
        self.assertTrue(url.endswith('page-3'))

    def test_get_critiques_url(self):
        self.assertEqual(
            get_critiques_url(user_name='wok', page_no=2),
            'https://old.senscritique.com/wok/critiques/page-2',
        )

    def test_get_listes_url(self):
        self.assertEqual(
            get_listes_url(user_name='wok', page_no=2),
            'https://old.senscritique.com/wok/listes/all/all/likes/page-2',
        )


class TestParseUtils(unittest.TestCase):
    def test_get_item_id(self):
        soup = BeautifulSoup('<a id="product-title-777">name</a>', 'lxml')
        self.assertEqual(get_item_id(soup.find_all('a')), '777')

    def test_get_review_id(self):
        soup = BeautifulSoup('<button data-sc-review-id="42"></button>', 'lxml')
        self.assertEqual(get_review_id(soup.find_all('button')), '42')

    def test_get_num_pages(self):
        with mock.patch('requests.get', return_value=make_response(LISTE_PAGER_HTML)):
            self.assertEqual(get_num_pages('https://example.com'), 2)

    def test_get_num_pages_without_pager(self):
        with mock.patch('requests.get', return_value=make_response('<html></html>')):
            self.assertEqual(get_num_pages('https://example.com'), 1)


class TestUtils(unittest.TestCase):
    def test_improve_readability(self):
        self.assertEqual(improve_readability('a\nb\tc'), 'abc')

    def test_read_soup_result_empty(self):
        self.assertIsNone(read_soup_result([]))

    def test_read_soup_result_single(self):
        soup = BeautifulSoup('<p>hello</p>', 'lxml')
        self.assertEqual(read_soup_result(soup.find_all('p')), 'hello')

    def test_read_soup_result_multiple(self):
        soup = BeautifulSoup('<p>a</p><p>b</p>', 'lxml')
        self.assertEqual(read_soup_result(soup.find_all('p')), ['a', 'b'])

    def test_read_soup_result_blank(self):
        soup = BeautifulSoup('<p> </p>', 'lxml')
        self.assertIsNone(read_soup_result(soup.find_all('p')))


class TestDataUtils(unittest.TestCase):
    def test_get_save_filename(self):
        filename = get_save_filename(user_name='wok', data_type='collection')
        self.assertRegex(filename, re.compile(r'^\d{8}_wok_collection\.json$'))


class TestParseCritiquesPage(unittest.TestCase):
    def test_parse_critiques_page(self):
        with mock.patch('requests.get', side_effect=dispatch_critiques):
            data = parse_critiques_page(user_name='wok', page_no=1)

        self.assertEqual(len(data), 1)
        review = data['42']
        self.assertEqual(review['title'], 'A great game')
        self.assertEqual(review['excerpt'], 'An excerpt')
        self.assertEqual(review['game_system'], 'PC')
        self.assertEqual(review['rating'], '4')
        self.assertEqual(review['link'], '/review/42')
        self.assertEqual(review['date'], '2023-01-01')
        self.assertEqual(review['full_title'], 'A great game (full title)')
        self.assertEqual(review['content'], 'Full review content')
        self.assertEqual(review['upvotes'], '7')
        self.assertEqual(review['downvotes'], '1')


class TestParseListesPage(unittest.TestCase):
    def test_parse_listes_page(self):
        with mock.patch('requests.get', side_effect=dispatch_listes):
            data = parse_listes_page(user_name='wok', page_no=1)

        self.assertEqual(len(data), 1)
        liste = data[123]
        self.assertEqual(liste['category'], 'Films')
        self.assertEqual(liste['name'], 'My list')
        self.assertEqual(liste['link'], '/liste/top/123')
        self.assertEqual(liste['description'], 'A description')
        self.assertEqual(set(liste['elements'].keys()), {'777', '888'})
        self.assertEqual(liste['elements']['777']['name'], 'First item')
        self.assertEqual(liste['elements']['777']['comment'], 'First comment')
        self.assertEqual(liste['elements']['888']['name'], 'Second item')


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


if __name__ == '__main__':
    unittest.main()
