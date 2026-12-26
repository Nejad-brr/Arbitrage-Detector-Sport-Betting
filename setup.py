from pathlib import Path

from setuptools import setup

setup(
    name="sports-arbitrage-detector",
    version="0.2.0",
    packages=["Arbitrage", "Scrapers"],
    py_modules=["pipeline"],
    python_requires=">=3.12",
    install_requires=Path("requirements.txt").read_text().split(),
    entry_points={"console_scripts": ["run-arb = Arbitrage.main:main"]},
)
