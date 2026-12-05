from app.services.screening_admin import screening_end_time


def test_end_time_is_start_plus_duration_and_cleaning_buffer():  # UC9-BR9.1
    assert (
        screening_end_time(1_000, duration_min=150, cleaning_buffer_min=20)
        == 1_000 + (150 + 20) * 60
    )


def test_end_time_without_cleaning_buffer():  # UC9-BR9.1
    assert screening_end_time(1_000, duration_min=150, cleaning_buffer_min=0) == 1_000 + 150 * 60
