from setuptools import setup, find_packages

setup(
    name="ai-trading-system",
    version="1.0.0",
    description="Multi-Agent AI Trading Decision System for Indian Stock Markets",
    packages=find_packages(exclude=["tests*"]),
    python_requires=">=3.11",
    install_requires=[
        "pyyaml>=6.0.1",
        "fastapi>=0.115.0",
        "uvicorn[standard]>=0.30.0",
        "pydantic>=2.7.0",
        "streamlit>=1.36.0",
        "streamlit-option-menu>=0.3.12",
        "pandas>=2.2.0",
    ],
    entry_points={
        "console_scripts": [
            "trading-system=main:main",
        ],
    },
)
