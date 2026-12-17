# 중립 파이썬 모델

AAS(AASX 파일)를 읽어 시뮬레이터 안에서 쓸 수 있는 파이썬 자료로 만드는 공통 읽기 코드다.
파이썬 기본 기능만 쓰므로 별도 라이브러리 설치가 필요 없다 (Python 3).

값은 AAS 에만 있다. 이 코드에는 값이 들어 있지 않고, 실행할 때마다 AAS 에서 읽는다.

## 읽는 순서

출발점은 Simulation 이다. Layout 은 공간만 담고, 누가 어디에 놓이는지는 Simulation 이 정한다.

1. Simulation 의 SourceModels 에서 Layout 과 Resource 풀의 주소를 읽어 따라간다.
2. Simulation 의 배치(Relations/Placements)에서 유닛 코드와 놓인 자리를 읽는다.
3. 풀에서 그 코드(예: `RobotUnitCode = Robot_01`)를 찾아 주소(예: `RobotRef`)를 읽는다.
4. 주소를 따라가 그 유닛의 Submodel(Machine, Robot, Transport, Worker)에서 세부 내용을 읽는다.
5. 읽는 동안 단위를 중립 단위(m, deg, kg)로, 방향을 쿼터니언으로 바꾼다.

## 파일

| 파일 | 하는 일 | 시뮬레이터에 맞게 고치는가 |
|---|---|---|
| `aas_reader.py` | AASX 열기, 공통 묶음(Shape, Pose, Metadata) 읽기, 참조 따라가기, 단위와 방향 환산 | 아니오 |
| `resource_model.py` | Resource 풀 읽기 (`read_resource`) | 아니오 |
| `unit_model.py` | 유닛 한 대의 공통 구조 읽기 | 아니오 |
| `machine_model.py`, `robot_model.py`, `transport_model.py`, `worker_model.py` | 카테고리별 유닛 읽기 | 아니오 |
| `simulation_model.py` | Simulation 과 그것이 잇는 Layout, 풀, 유닛 읽기 (`read_simulation`) | 아니오 |
| `layout_model.py` | Layout 의 구조물, 구역, 복도 읽기 (`read_layout`) | 아니오 |
| `scene_builder.py` | 읽은 Simulation 을 정해진 순서로 시뮬레이터에 만들기 (`build_scene`) | 아니오 |
| `export_model.py` | 읽은 내용을 JSON 파일 하나로 내보내기 | 아니오 |
| `simulator_api.py` | 시뮬레이터에 요소를 만드는 동작 7개의 이름, 받는 값, 뜻 | **예. 이 파일만 고친다** |
| `examples/mujoco_api.py` | `simulator_api.py` 를 MuJoCo 용으로 채운 예시 | 참고용 |

## 쓰는 방법 1: 시뮬레이터 안에서 파이썬으로 바로 읽기

```python
from simulation_model import read_simulation
from scene_builder import build_scene
import mujoco_api                      # simulator_api.py 를 시뮬레이터용으로 채운 것

simulation = read_simulation("instances", "Simulation_01")
build_scene(simulation, mujoco_api)
```

## 쓰는 방법 2: JSON 으로 내보낸 뒤 읽기

파이썬을 쓰지 못하거나 내장 파이썬의 버전이 맞지 않는 시뮬레이터에서 쓴다.

```
python export_model.py instances Simulation_01 Simulation_01.json
```

JSON 의 구성은 AAS 와 같다: `simulation`(범위, 시뮬레이터, 배치. 배치는 유닛을 코드로 가리킨다), `layout`(구조물, 구역, 복도), `resource`(풀, 가용한 유닛의 코드), `units`(코드마다 세부 내용).
JSON 은 AAS 에서 다시 만들 수 있는 사본이다. 값을 고칠 때는 AAS 를 고치고 다시 내보낸다.

## 확인한 것

- 기준 파일(`Simulation_01`: 바닥, IRB 4600, MiR250)을 읽어 만든 MuJoCo 장면이, 배치가 Layout 에 있던 때의 장면과 같다 (장면 이름 한 줄만 다르다).
- 형상이나 위치가 아직 채워지지 않은 몸체, 좌표, 구조물과 풀에 등록되지 않은 코드의 배치는 건너뛴다.
- mm 로 적힌 치수가 m 로, min 이 h 로, rev 가 deg 로 바뀌어 읽힌다.
- RollPitchYaw 를 쿼터니언으로 바꾸는 계산이 다른 라이브러리(scipy)의 결과와 일치한다(세 가지 각도 조합).
- MuJoCo 외의 시뮬레이터에서는 확인하지 않았다. 메시(`visuals` 의 `mesh`)는 읽기만 하고 아직 시뮬레이터에 넘기지 않는다.
