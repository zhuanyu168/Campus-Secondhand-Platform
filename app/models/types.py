"""Unsigned MySQL INTs need BIGINT on openGauss and INTEGER for SQLite rowid."""
from sqlalchemy import BigInteger, Integer

ID_TYPE = BigInteger().with_variant(Integer, "sqlite")
