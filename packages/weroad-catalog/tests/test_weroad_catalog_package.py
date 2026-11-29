from importlib.metadata import version

import weroad_catalog


def test_version_is_read_from_the_package_manifest() -> None:
    assert weroad_catalog.__version__ == version("weroad-catalog")
