from setuptools import setup, find_packages

setup(
    name="cashflow_predictor",
    version="0.1.0",
    description="ERPNext custom app for cashflow forecasting",
    author="cashflow_predictor",
    packages=find_packages(include=["cashflow_predictor", "cashflow_predictor.*"]),
    install_requires=[
        "frappe",
        "pandas",
        "prophet",
        "scikit-learn"
    ],
    zip_safe=False,
)
