import argparse

from senscritique.takeout import parse_and_cache

DATA_TYPES = ['collection', 'critiques', 'listes']


def main():
    parser = argparse.ArgumentParser(
        prog='senscritique',
        description='Export your data from SensCritique.com.',
    )
    parser.add_argument('user_name', help='SensCritique user name, e.g. wok')
    parser.add_argument(
        'data_type',
        choices=DATA_TYPES,
        help='Type of data to download: collection, critiques or listes',
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Print details while parsing',
    )
    args = parser.parse_args()

    parse_and_cache(
        user_name=args.user_name,
        data_type=args.data_type,
        verbose=args.verbose,
    )


if __name__ == '__main__':
    main()
