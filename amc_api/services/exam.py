from ..core.base_service import BaseService
from ..core.response import APIResponse
from ..models.exam import InternalMark, ExamResultItem, ExamResult
from .. import endpoints
from ..utils.parser import parse_many


class ExamService(BaseService):

    def internal_marks(self, semester: str = None):
        payload = {}
        if semester:
            payload["semester"] = semester

        data = self._post(endpoints.INTERNAL_MARKS, payload if payload else None)
        response = APIResponse(data)
        marks = parse_many(InternalMark, response.data)

        if not marks:
            # Fallback to the internal-result page endpoints used by /stu/app/internal-result
            try:
                sub_data = self._post(endpoints.INT_RESULT_SUBJECTS, payload if payload else None)
                sub_resp = APIResponse(sub_data)
                subjects = sub_resp.data if isinstance(sub_resp.data, list) else []
                detailed_marks = []
                for sub in subjects:
                    if not isinstance(sub, dict):
                        continue
                    sub_id = sub.get("subject_id") or sub.get("id")
                    if sub_id:
                        m_payload = {"subject_id": sub_id}
                        if semester:
                            m_payload["semester"] = semester
                        try:
                            m_data = self._post(endpoints.INT_RESULT_SUBJECT_MARKS, m_payload)
                            m_list = m_data.get("marks") if isinstance(m_data, dict) else []
                            if isinstance(m_list, list) and m_list:
                                detailed_marks.extend(parse_many(InternalMark, m_list))
                                continue
                        except Exception:
                            pass
                    detailed_marks.append(InternalMark.from_dict(sub))
                marks = detailed_marks
            except Exception:
                pass

        return marks

    def exam_months(self):
        data = self._post(endpoints.EXAM_MONTHS_LIST)
        response = APIResponse(data)
        return response.data

    def results(self, exam_month: str = None):
        payload = {}
        if exam_month:
            payload["exam_month"] = exam_month

        data = self._post(endpoints.EXAM_RESULT_DATA, payload if payload else None)
        return ExamResult.from_dict(data if isinstance(data, dict) else {"data": data})

    def results_list(self):
        data = self._post(endpoints.EXAM_RESULTS_LIST)
        response = APIResponse(data)
        return response.data

    def all_marks(self):
        data = self._post(endpoints.ALL_MARKS_LIST)
        response = APIResponse(data)
        return response.data

