from app.core.ids import encode_reservation_code, uuid7


def test_reservation_codes_are_unique_for_same_timestamp(clock):  # UC4-BR4.5
    sample_size = 1000
    timestamp = clock()

    codes = {encode_reservation_code(uuid7(timestamp)) for _ in range(sample_size)}

    assert len(codes) == sample_size
