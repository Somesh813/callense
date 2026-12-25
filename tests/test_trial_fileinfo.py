from datetime import date, time

from callense.trial.fileinfo import call_info


def test_samsung_style_name_and_date_time():
    i = call_info("Call recording Rahul Sharma_231225_143022.m4a")
    assert (i.date, i.time) == (date(2023, 12, 25), time(14, 30, 22))
    assert i.name == "Rahul Sharma"
    assert i.number is None


def test_number_in_file_name_is_formatted():
    i = call_info("Call recording +919876543210_231225_143022.m4a")
    assert i.number == "+91 98765 43210"
    assert i.name is None


def test_miui_style_name_number_and_long_date():
    i = call_info("Rahul(+919876543210)_20231225143022.mp3")
    assert (i.name, i.number) == ("Rahul", "+91 98765 43210")
    assert (i.date, i.time) == (date(2023, 12, 25), time(14, 30, 22))


def test_dashed_date_and_plain_ten_digit_number():
    i = call_info("9876543210 2024-01-05 09-07-03.amr")
    assert i.number == "+91 98765 43210"
    assert (i.date, i.time) == (date(2024, 1, 5), time(9, 7, 3))


def test_devanagari_contact_name():
    i = call_info("राहुल पाटील_231225_143022.m4a")
    assert i.name == "राहुल पाटील"


def test_nothing_known_stays_empty():
    i = call_info("recording.m4a")
    assert (i.date, i.time, i.number, i.name) == (None, None, None, None)


def test_date_digits_are_not_a_phone_number():
    i = call_info("20231225143022.m4a")
    assert i.number is None
    assert i.date == date(2023, 12, 25)


def test_recording_details_used_when_name_has_no_date():
    # phones store the recording time in UTC; the office is in India (UTC+5:30)
    i = call_info("audio.m4a", {"creation_time": "2024-03-10T08:15:00.000000Z"})
    assert (i.date, i.time) == (date(2024, 3, 10), time(13, 45, 0))
    assert i.date_source == "file details"


def test_impossible_dates_are_ignored():
    i = call_info("Call_991399_256199.m4a")
    assert i.date is None


def test_plain_file_name_is_not_a_contact_name():
    assert call_info("sample call transcript.txt").name is None
    assert call_info("hindi_5min.m4a").name is None
