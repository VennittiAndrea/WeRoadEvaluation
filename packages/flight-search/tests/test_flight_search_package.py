from importlib.metadata import version

import flight_search


def test_version_is_read_from_the_package_manifest() -> None:
    assert flight_search.__version__ == version("flight-search")
