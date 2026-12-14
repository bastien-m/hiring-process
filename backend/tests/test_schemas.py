from datetime import UTC, datetime, timedelta, timezone

import pytest

from src.schemas import ApiModel


class Event(ApiModel):
    name: str
    happened_at: datetime | None


@pytest.mark.parametrize(
    "happened_at",
    [
        datetime(2026, 1, 2, 3, 4, 5, 678, tzinfo=UTC),
        datetime(2026, 1, 2, 5, 4, 5, tzinfo=timezone(timedelta(hours=2))),
        datetime(2026, 1, 2, 3, 4, 5),
    ],
)
def test_datetimes_are_written_in_utc(happened_at: datetime) -> None:
    event = Event(name="interview", happened_at=happened_at)

    assert event.model_dump_json() == '{"name":"interview","happened_at":"2026-01-02T03:04:05Z"}'


def test_field_types_are_kept_in_the_documentation() -> None:
    properties = Event.model_json_schema(mode="serialization")["properties"]

    assert properties["name"]["type"] == "string"
    assert properties["happened_at"]["anyOf"][0] == {"type": "string", "format": "date-time"}
