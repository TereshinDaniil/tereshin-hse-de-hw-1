"""Parquet-выгрузка витрины для выборок по стране."""
from argparse import ArgumentParser
from pathlib import Path

import duckdb

from mart import database_path


def export(connection, directory):
    # Новый каталог исключает примесь файлов от предыдущей выгрузки.
    directory.mkdir(parents=True, exist_ok=False)
    connection.sql("select * from mart.population_year").write_parquet(
        str(directory), partition_by=["country_code"], write_partition_columns=True
    )


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    with duckdb.connect(str(database_path()), read_only=True) as db:
        export(db, args.directory)
    print(args.directory.resolve())
