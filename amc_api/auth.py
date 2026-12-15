from .session import AMCSession
from .exceptions import LoginError
from . import endpoints


class AMCAuth:

    def __init__(self, session: AMCSession):

        self.session = session

    def login(self, reg_no: str, dob: str):

        payload = {
            "student_status": "admitted",
            "fgh_dkv": "",
            "registerno": reg_no.strip().upper(),
            "dob": dob.strip(),
            "password": dob.strip()
        }

        response = self.session.post(
            self.session.config.base_url + endpoints.LOGIN,
            data=payload
        )
        if response.status_code != 200:
            raise LoginError(f"HTTP {response.status_code}: Login failed")

        data = response.json()

        if str(data.get("errorcode")) != "200":
            msg = data.get("message") or "Invalid Register Number or Password/DOB"
            raise LoginError(msg)

        token = data["api"]

        self.session.set_token(token)

        return data
