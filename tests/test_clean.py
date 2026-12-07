import pandas as pd

from ingest_data import clean


def trip(**changes):
    row = {
        "tpep_pickup_datetime": "2021-01-05 10:00:00",
        "tpep_dropoff_datetime": "2021-01-05 10:15:00",
        "PULocationID": 142,
        "DOLocationID": 43,
        "passenger_count": 1.0,
        "trip_distance": 2.1,
        "fare_amount": 8.0,
        "tip_amount": 1.0,
        "total_amount": 11.8,
    }
    return {**row, **changes}


def test_keeps_valid_trip():
    assert len(clean(pd.DataFrame([trip()]), "2021-01")) == 1


def test_drops_impossible_trips():
    bad = [
        trip(tpep_pickup_datetime="2009-01-01 00:00:00"),
        trip(tpep_dropoff_datetime="2021-01-05 09:00:00"),
        trip(trip_distance=-1),
        trip(total_amount=-11.8),
    ]
    assert clean(pd.DataFrame(bad), "2021-01").empty


def test_keeps_trip_with_unknown_passenger_count():
    df = clean(pd.DataFrame([trip(passenger_count=None), trip()]), "2021-01")
    assert len(df) == 2
