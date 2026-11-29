from importlib.metadata import version

import trip_evaluator


def test_version_is_read_from_the_package_manifest() -> None:
    assert trip_evaluator.__version__ == version("trip-evaluator")
