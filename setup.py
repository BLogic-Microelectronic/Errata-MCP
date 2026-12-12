"""Package layout for errata-guard.

The repository keeps code in ``src/core`` and ``src/query`` (each has its own
owner). Both are shipped as sub-packages of the ``errata_guard`` namespace
package. The JSON Schemas and the YAML data are shipped inside the wheel as
``errata_guard._schema`` and ``errata_guard._data`` so an installed server works
without a checkout.

``src/query`` is optional here so the package still builds on branches where
that directory does not exist yet.
"""

from pathlib import Path

from setuptools import setup

ROOT = Path(__file__).parent

package_dir = {
    "errata_guard.core": "src/core",
    "errata_guard._schema": "schema",
    "errata_guard._data": "data",
}
if (ROOT / "src" / "query").is_dir():
    package_dir["errata_guard.query"] = "src/query"

setup(
    packages=sorted(package_dir),
    package_dir=package_dir,
    package_data={
        "errata_guard._schema": ["*.json", "*.yaml"],
        "errata_guard._data": ["LICENSE", "**/*.yaml"],
    },
    include_package_data=False,
)
