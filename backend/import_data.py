"""Replace the catalogue and all orders with the content of data/Bookshop.xlsx. User accounts are kept."""
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

from config import Config

WORKBOOK = Path(__file__).parent / "data" / "Bookshop.xlsx"


def read_tables():
    """Return {table name: DataFrame}, parents before the tables that reference them."""
    sheets = pd.read_excel(WORKBOOK, sheet_name=None)
    book, info, sales = sheets["Book"], sheets["Info"], sheets["Sales"]

    info["BookID"] = info["BookID1"].astype(str) + info["BookID2"].astype(str)
    info = info.drop(columns=["BookID1", "BookID2"])

    # The Award sheet names books by title only.
    award = sheets["Award"].merge(book[["BookID", "Title"]], on="Title", how="left")
    award = award.rename(columns={"Award Name": "AwardName", "Year Won": "YearWon"})[["BookID", "AwardName", "YearWon"]]

    sales["SaleDate"] = pd.to_datetime(sales["SaleDate"], format="%m/%d/%Y").dt.date

    # The workbook has checkouts and ratings for CH392, a book that is in no other sheet.
    for name in ("Checkouts", "Ratings"):
        known = sheets[name]["BookID"].isin(book["BookID"])
        if not known.all():
            unknown = sorted(sheets[name].loc[~known, "BookID"].unique())
            print(f"Skipped {(~known).sum()} rows of {name} for unknown books: {unknown}")
            sheets[name] = sheets[name][known]

    return {
        "author": sheets["Author"],
        "publisher": sheets["Publisher"],
        "series": sheets["Series"],
        "book": book,
        "edition": sheets["Edition"],
        "info": info,
        "checkouts": sheets["Checkouts"],
        "ratings": sheets["Ratings"],
        "award": award,
        "orders": sales[["OrderID", "SaleDate"]].drop_duplicates(),
        "orderdetails": sales[["OrderID", "ItemID", "ISBN"]],
    }


def import_data():
    tables = read_tables()
    # One transaction: any error rolls everything back instead of leaving half of the data.
    with create_engine(Config.SQLALCHEMY_DATABASE_URI).begin() as connection:
        for name in reversed(tables):
            connection.execute(text(f"DELETE FROM {name}"))
        for name, frame in tables.items():
            frame.to_sql(name, con=connection, if_exists="append", index=False, chunksize=5000, method="multi")
            print(f"Imported {len(frame):>6} rows into {name}")


if __name__ == "__main__":
    import_data()
