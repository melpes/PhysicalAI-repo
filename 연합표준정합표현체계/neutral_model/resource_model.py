"""Resource 풀의 중립 모델.

풀은 시뮬레이션에서 가용한 자원의 목록만 관리한다.
유닛 항목에는 코드와 그 유닛의 Submodel 을 가리키는 주소(참조)만 있고,
세부 내용은 그 주소를 따라간 Machine, Robot, Transport, Worker Submodel 에 있다.

돌려주는 자료의 모양
    id
    categories : 카테고리 이름마다 유닛의 목록. 유닛마다 code (유닛 코드), address (세부 내용이 있는 곳을 가리키는 참조 경로)

사용 예
    pool = read_resource("instances", "Resource_01")
"""
from aas_reader import AasStore, child, children, entries, reference_keys, text_of, value


def read_pool_submodel(submodel, pool_id):
    """풀의 Submodel 을 중립 모델로 바꾼다."""
    categories = {}
    for category in children(child(submodel, "ResourceCategories")):
        name = text_of(category, "idShort")
        categories[name] = [{"code": value(unit, name + "UnitCode"), "address": reference_keys(unit, name + "Ref")}
                            for unit in entries(category, name + "Unit")]
    return {"id": pool_id, "categories": categories}


def find_unit(pool, unit_code):
    """풀에서 코드가 unit_code 인 유닛을 찾아 (카테고리 이름, 주소) 를 돌려준다. 풀에 없으면 (None, None) 이다."""
    for category, units in pool["categories"].items():
        for unit in units:
            if unit["code"] == unit_code:
                return category, unit["address"]
    return None, None


def read_resource(aasx_folder, pool_id):
    """aasx_folder 의 AASX 에서 이름이 pool_id 인 Resource 풀을 읽는다."""
    return read_pool_submodel(AasStore(aasx_folder).submodel_named(pool_id, "Resource"), pool_id)
