from ..core.base_service import BaseService
from ..models.timetable import Timetable
from .. import endpoints


class TimetableService(BaseService):

    def get(self, type_str: str = "today", date_str: str = None):

        payload = {
            "type": type_str,
            "format_2": "1"
        }
        if date_str:
            payload["date"] = date_str

        data = self._post(
            endpoints.TIMETABLE,
            data=payload
        )

        return Timetable.from_dict(data)

    def syllabus(self):
        data = self._post(endpoints.SYLLABUS_LIST)
        return data.get("data", []) if isinstance(data, dict) else data

