"""로봇 한 대의 중립 모델.

AAS 의 Robot Submodel 을 읽는다. 구조는 다른 카테고리와 같으므로 unit_model.py 의 코드를 쓴다.

사용 예
    robot = read_robot("instances", "Robot_01")
"""
from aas_reader import AasStore
from unit_model import read_unit

CATEGORY = "Robot"


def read_robot(aasx_folder, unit_id):
    """aasx_folder 의 AASX 에서 이름이 unit_id 인 로봇을 읽는다."""
    return read_unit(AasStore(aasx_folder), unit_id, CATEGORY)
