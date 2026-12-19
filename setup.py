import re

import setuptools

with open("README.md", "r") as fh:
    long_description = fh.read()

with open("senscritique/__version__.py", "r") as fh:
    version = re.search(r"__version__ = ['\"]([^'\"]+)['\"]", fh.read()).group(1)

setuptools.setup(
    name='senscritique',
    version=version,
    author='Wok',
    author_email='wok@tuta.io',
    description='SensCritique Takeout on PyPI',
    keywords=['senscritique', 'takeout', 'takeaway'],
    long_description=long_description,
    long_description_content_type="text/markdown",
    url='https://github.com/woctezuma/SensCritique-Takeout',
    download_url='https://github.com/woctezuma/SensCritique-Takeout/archive/'
    + version
    + '.tar.gz',
    packages=setuptools.find_packages(),
    entry_points={
        'console_scripts': [
            'senscritique=senscritique.__main__:main',
        ],
    },
    install_requires=[
        'requests',
    ],
    test_suite='nose.collector',
    tests_require=['nose'],
    classifiers=[
        'Development Status :: 4 - Beta',
        'Topic :: Games/Entertainment',
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.15",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        'Intended Audience :: End Users/Desktop',
        'Natural Language :: French',
    ],
    python_requires='>=3.15',
)
