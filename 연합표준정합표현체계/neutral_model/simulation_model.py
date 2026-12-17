"""Simulation 의 중립 모델. 읽기의 출발점이다.

Simulation 은 값을 직접 갖지 않고 다른 모델을 잇는다. 읽는 순서는 다음과 같다.
    1. Simulation 의 SourceModels 에서 Layout 과 Resource 풀의 주소를 읽어 따라간다.
    2. Simulation 의 Relations/Placements 에서 유닛 코드와 놓인 자리를 읽는다.
    3. 풀에서 그 코드를 찾아, 풀에 적힌 주소를 따라가 유닛의 세부 내용(Machine, Robot, Transport, Worker)을 읽는다.

돌려주는 자료의 모양
    id, metadata
    scope      : level (범위의 수준)
    layout     : Layout 의 중립 모델 (layout_model.py). 가리키는 Layout 이 없으면 None
    resource   : Resource 풀의 중립 모델 (resource_model.py). 가리키는 풀이 없으면 None
    placements : 배치마다 unit_code, zone, relative_to, position, orientation,
                 unit (유닛의 중립 모델. 풀에 그 코드가 없으면 None)
    tools      : 시뮬레이터마다 name, version, file_extension

사용 예
    simulation = read_simulation("instances", "Simulation_01")
"""
from aas_reader import AasStore, child, entries, read_metadata, read_pose, reference_keys, value
from layout_model import read_layout_submodel
from resource_model import find_unit, read_pool_submodel
from unit_model import read_unit_submodel


def source_model(store, sources, reference_name):
    """SourceModels 의 참조가 가리키는 Submodel 과 그 Instance 이름을 돌려준다. 참조가 비어 있으면 (None, None) 이다."""
    keys = reference_keys(sources, reference_name)
    if keys is None:
        return None, None
    return store.resolve(keys), keys[0][1].split("/")[-2]


def read_placements(store, relations, pool):
    placements = []
    for placement in entries(relations, "Placements"):
        pose = read_pose(placement)
        unit_code = value(placement, "UnitCode")
        _category, address = (None, None) if pool is None else find_unit(pool, unit_code)
        unit = None if address is None else read_unit_submodel(store.resolve(address), unit_code)
        placements.append({"unit_code": unit_code, "zone": value(placement, "ZoneId"), "relative_to": pose["relative_to"],
                           "position": pose["position"], "orientation": pose["orientation"], "unit": unit})
    return placements


def read_simulation(aasx_folder, simulation_id):
    """aasx_folder 의 AASX 에서 이름이 simulation_id 인 Simulation 과 그것이 잇는 Layout, 풀, 유닛을 모두 읽는다."""
    store = AasStore(aasx_folder)
    submodel = store.submodel_named(simulation_id, "Simulation")
    connector = child(submodel, "SimConnector")
    sources = child(connector, "SourceModels")
    layout_submodel, layout_id = source_model(store, sources, "LayoutModelRef")
    pool_submodel, pool_id = source_model(store, sources, "ResourceModelRef")
    pool = None if pool_submodel is None else read_pool_submodel(pool_submodel, pool_id)
    tools = [{"name": value(tool, "ToolName"), "version": value(tool, "ToolVersion"),
              "file_extension": value(tool, "FileExtension")} for tool in entries(submodel, "SimulationTools")]
    return {
        "id": simulation_id,
        "metadata": read_metadata(submodel),
        "scope": {"level": value(child(submodel, "Scope"), "ScopeLevel")},
        "layout": None if layout_submodel is None else read_layout_submodel(layout_submodel, layout_id),
        "resource": pool,
        "placements": read_placements(store, child(connector, "Relations"), pool),
        "tools": tools,
    }
