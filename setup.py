from setuptools import setup, find_packages

setup(
    name='actor-critic',
    version='0.1.0',
    packages=find_packages(),
    install_requires=[
        'torch',
        'numpy',
    ],
    test_suite='tests',
)