from setuptools import find_packages, setup

setup(
    name="orders",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    package_data={"orders": ["static/*"]},
    python_requires=">=3.12",
    entry_points={"console_scripts": ["resetdb=orders.resetdb:main"]},
)
