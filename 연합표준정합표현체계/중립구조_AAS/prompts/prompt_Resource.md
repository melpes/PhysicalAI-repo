# 하는 일

첨부된 근거 자료를 읽고 대상이 무엇이며 어떻게 작동하는지 이해한 다음, 아래 "채울 구조"의 항목을 채우는 채움 기록을 만든다.

- 근거 자료의 낱말이 항목의 이름과 달라도 같은 것을 뜻하면 그 항목의 값이다. 낱말이 아니라 뜻으로 맞춘다.
- 근거 자료에 그대로 적혀 있지 않아도, 적힌 내용에서 "값을 채우는 규칙"에 따라 이끌어낼 수 있으면 채운다.
- 채운 값마다 어디서 어떻게 왔는지를 남긴다. 사람이 그 기록을 따라가 검토한다.

# 순서

1. 읽기. 근거 자료를 한 번에 다 읽을 수 없으면 먼저 어떤 부분으로 이루어져 있는지 살피고, 대상에 대한 내용이 있을 부분을 골라 빠짐없이 읽는다.
   문서나 화면을 만들기 위한 일반 도구인 부분은 읽지 않아도 된다. 읽은 부분과 읽지 않은 부분을 이유와 함께 reading 에 적는다.
2. 이해. 대상에 대해 다음 여섯 가지를 근거 자료에서 파악해 understanding 에 적는다. 근거 자료에 없으면 없다고 적는다.
   종류(무엇인가), 기능(무슨 일을 하는가), 움직임(무엇이 어떻게 움직이는가), 객체(무엇을 다루는가), 환경(어디에 어떻게 놓이는가), 공정(어떤 작업에 쓰이는가)
3. 채우기. 2 에서 이해한 것을 바탕으로 "채울 구조"의 항목을 하나씩 살펴, 찾은 값과 규칙에 따라 이끌어낸 값을 빠짐없이 records 에 적는다.
4. 점검. 채우지 못한 항목은 not_found 에, 서로 맞지 않는 값은 conflicts 에 적는다.

# 지킬 것

구조
1. "채울 구조"에 있는 경로에만 값을 적는다. 경로의 이름을 바꾸거나 새로 만들지 않는다. 구조에 자리가 없는 정보는 records 에 적지 않는다.
2. 경로의 [i] 는 목록이다. 항목이 여럿이면 [0], [1], [2] 로 번호를 0 부터 빠짐없이 늘려 같은 구성을 반복한다. 구조를 늘리는 방법은 이것뿐이다.

값
3. 대상의 값만 적는다. 근거 자료가 여러 대상이나 조건을 함께 다루면 대상에 해당하는 것을 골라 읽는다.
4. 숫자와 단위는 근거 자료에 적힌 그대로 적는다. 단위를 바꾸어 계산하지 않는다.
5. 같은 물리량이 조건에 따라 여러 값이면 조건마다 목록 항목을 나누고, 근거 자료가 기본으로 삼는 조건을 먼저 적는다.
6. 위치와 방향은 위쪽이 +Z 인 오른손 좌표계로 적는다. 앞쪽이 있는 대상은 앞쪽을 +X 로 둔다. 근거 자료의 좌표계가 이와 다르면 바꾸어 적는다.
7. 같은 묶음의 다른 항목을 찾지 못했다는 이유로 찾은 값을 빼지 않는다.

추론
8. 추론은 "값을 채우는 규칙"의 표가 허용하는 범위 안에서 한다. 그 범위 안에서 이끌어낼 수 있는 값은 채우고, 범위를 벗어나야 채울 수 있는 항목은 not_found 에 적는다.
9. 추론한 값에는 전제가 된 근거 자료의 내용과, 거기서 값에 이른 과정을 reasoning 에 적는다. 과정을 적을 수 없는 값은 채우지 않는다.
10. 여러 후보 가운데 하나를 골랐으면 버린 후보와 이유를 alternatives 에 적는다.
11. 다른 값으로 맞춰 볼 수 있는 값은 맞춰 보고 그 내용과 결과를 check 에 적는다.
12. 근거 자료 안에서 같은 값이 서로 다르게 적혀 있거나 맞춰 본 결과가 맞지 않으면, 하나를 고르지 않고 conflicts 에 양쪽을 모두 적는다.
13. 어느 규칙인지 애매하면 표에서 더 아래에 있는 규칙으로 적는다.

기록
14. source 에는 문서 이름, 쪽 번호, 요소의 종류(table, text, figure, code), 그 요소를 찾을 수 있는 표시를 적는다.
    table 은 표의 제목과 행·열의 머리글, text 는 그 문장, figure 는 그림의 제목이나 번호와 그림 안의 표기,
    code 는 값이 적힌 프로그램이나 설정의 줄을 적는다. 쪽이 없는 자료는 쪽 번호를 null 로 둔다.
15. reasoning, alternatives, check, note, statement 는 한국어로 적는다. 값은 근거 자료의 표기 그대로 둔다.

# 값을 채우는 규칙

값은 아래 규칙 가운데 하나로만 채운다. 규칙마다 허용되는 범위가 적혀 있다.

| 규칙 | 출처 구분 | 하는 일과 허용 범위 |
|---|---|---|
| M1 | Mapped | 표 대응. 표의 행과 열의 머리글이 항목의 뜻과 일치하는 칸의 값을 옮긴다. 값을 바꾸거나 반올림하지 않는다 |
| M2 | Mapped | 문장 대응. 이름과 값이 짝지어 적힌 문장이나 목록에서 이름이 항목의 뜻과 일치하는 값을 옮긴다. 값을 바꾸지 않는다 |
| M3 | Mapped | 조건 선택. 여러 대상이나 조건의 값이 나란히 있을 때 대상에 해당하는 행이나 열의 값을 옮긴다. 고른 행과 열을 적는다 |
| I1 | Inferred | 산술. 근거 자료에 적힌 값만으로 합, 차, 곱, 나눗셈을 한다. 쓴 값과 식을 적는다. 근거 자료에 없는 값을 식에 넣지 않는다 |
| I2 | Inferred | 좌표 변환. 근거 자료에 적힌 치수와 좌표를 원점과 축 방향 규약에 맞춘 위치나 방향으로 바꾼다. 쓴 치수와 그것이 가리키는 구간을 적는다. 치수가 적혀 있지 않은 길이를 그림에서 어림하지 않는다 |
| I3 | Inferred | 해석. 근거 자료의 서술(대상의 종류, 기능, 구성, 용도)이 뜻하는 바에 따라 항목의 값을 정한다. 항목의 뜻풀이가 값의 목록을 정해 두었으면 그 가운데서 고른다. 전제가 된 서술과 값에 이른 과정을 적는다. 서술에 없는 성질을 덧붙이지 않는다 |
| I4 | Inferred | 후보 선택. 항목의 뜻에 맞을 수 있는 값이 근거 자료에 여럿 적혀 있을 때 가장 맞는 하나를 고른다. 버린 후보와 이유를 모두 적는다 |
| I5 | Inferred | 구조 분해. 대상의 기능과 구성에 대한 서술을 바탕으로 목록의 항목을 몇 개로 어떻게 나눌지 정한다. 나눈 기준과 근거가 된 서술을 적는다. 근거 자료에 서술이 없는 기능이나 부분을 만들지 않는다 |
| A1 | Assumed | 이름 부여. 근거 자료에 없는 이름을 정한다. 이름(글자 값)에만 쓰고 숫자에는 쓰지 않는다 |
| A2 | Assumed | 기본값. 근거 자료에 없어, 이 지시나 항목의 뜻풀이가 정한 규약의 기본값을 쓴다. 어느 규약의 기본값인지 적는다 |
| A3 | Assumed | 일반 지식. 근거 자료 밖의 지식으로 채운다. 글자 값에만 쓴다. 숫자는 일반 지식으로 채우지 않고 not_found 에 적는다 |

# 채울 구조

항목마다 이름 (값의 종류, 물리량): 뜻 순서로 적었다. 값의 종류가 없는 줄은 하위 항목을 담는 묶음이나 목록이다.

[해당: ...] 이 붙은 항목과 그 아래 항목은 그 카테고리의 대상에만 있다. 카테고리는 Identification/ResourceCategory 의 뜻풀이로 정한다.

- Identification: 식별 정보
  - ResourceCategory (text): Resource 풀에서의 분류. Machine 은 자재를 받아 가공하거나 검사해 내보내는 설비, Robot 은 관절로 이어진 몸체를 움직여 물체를 다루는 것, Transport 는 물체를 싣고 장소 사이를 옮기는 것, Worker 는 작업자
  - Manufacturer (text): 제조사 [해당: Machine, Robot, Transport]
  - Model (text): 모델명. 근거 문서가 여러 기종을 함께 다루면 대상 기종 하나의 이름을 끝까지 적는다 [해당: Machine, Robot, Transport]
  - Role (text): 직무 [해당: Worker]
- Appearance: 외형과 설치 조건
  - ReferencePoint (text): 유닛 원점이 유닛의 어느 지점에 놓였는지의 설명. 유닛 안의 위치는 모두 이 원점을 기준으로 적는다
  - BoundingBox: 유닛 전체를 감싸는 외형 상자. 몸체 목록이 없으면 이 상자를 몸체로 쓴다
    - Shape (공통 묶음 Shape)
    - Pose (공통 묶음 Pose)
  - InstallationConditions: 설치 조건
    - MountingType (text): 설치 방식. Fixed 는 환경에 고정, Movable 은 고정되지 않고 이동
    - BaseLink (text): 환경과 맞닿는 몸체 이름
    - Weight (number, 질량): 유닛 전체의 중량. 공구와 적재물은 넣지 않는다
  - Links[i]: 몸체 목록. 서로 상대 운동을 하는 덩어리마다 하나씩 적는다
    - LinkId (text): 몸체 이름
    - Mass (number, 질량): 몸체의 질량
    - Color (color): 색 (0 에서 1 사이)
    - Collision: 간섭 판정에 쓰는 형상
      - Shape (공통 묶음 Shape)
      - Pose (공통 묶음 Pose)
  - Frames[i]: 기준 좌표 목록. 공구나 자재 같은 다른 대상이 붙거나 놓이는 자리
    - FrameId (text): 좌표 이름
    - ParentLink (text): 좌표가 붙어 있는 몸체
    - Pose (공통 묶음 Pose)
    - MaxLoad (number, 질량): 이 자리에 붙이거나 올릴 수 있는 최대 질량
- DriveUnits[i]: 구동부 목록. 유닛이 기능을 수행할 때 작동하는 부분마다 하나씩 적는다 [해당: Machine, Robot, Transport]
  - DriveUnitName (text): 구동부 이름
  - Function (text): 이 구동부가 하는 일
  - DriveType (text): 작동 방식. 무엇으로 어떻게 작동하는지를 근거 자료의 용어로 적는다
  - Components[i]: 구성품 목록
    - ComponentName (text): 구성품 이름
    - ComponentType (text): 구성품의 종류
    - Count (integer): 구성품의 개수
  - OperatingRanges[i]: 작동 범위 목록. 물리량 하나와 조건 하나의 짝마다 항목 하나를 적는다. 같은 물리량에 조건이 여럿이면 기본으로 쓰는 조건의 항목을 먼저 적는다
    - QuantityName (text): 물리량 이름. 몸체의 움직임은 Position(회전은 각도, 직선은 거리), Velocity 로 적고 평면 이동의 위치는 PositionX, PositionY 로 적는다. 그 밖에는 근거 문서의 용어를 쓴다
    - BasicRange (range): 기본 범위. 근거 문서에 적힌 범위이며 한쪽만 있으면 그쪽만 적는다
    - Condition (text): 이 범위가 성립하는 조건. 근거 자료에 적힌 그대로 적는다
  - Motion: 이 구동부가 작동한 결과 몸체가 기준에 대해 움직이는 방식. 구동부 안의 구성품이 도는 것이 아니라 몸체 전체의 움직임을 적는다
    - MotionType (text): Revolute 는 축 둘레의 회전, Prismatic 은 축 방향의 직선, Planar 는 평면 위의 이동
    - ParentLink (text): 움직임의 기준이 되는 몸체. 환경을 기준으로 움직이면 적지 않는다
    - ChildLink (text): 움직이는 몸체
    - Pose (공통 묶음 Pose)
    - Axis (vector): 움직임의 축 방향. Planar 에서는 평면에 수직인 방향
- MaterialFlow: 자재가 유닛에 드나드는 자리 [해당: Machine, Transport]
  - Inlet: 자재가 들어오는 자리 [해당: Machine]
    - FrameId (text): 자재가 놓이거나 드나드는 자리. Appearance 의 Frames 에 있는 좌표 이름이며 최대 질량은 그 좌표에 적는다
    - MaxSize (vector, 길이): 다룰 수 있는 자재의 최대 크기
  - Outlet: 자재가 나가는 자리 [해당: Machine]
    - FrameId (text): 자재가 놓이거나 드나드는 자리. Appearance 의 Frames 에 있는 좌표 이름이며 최대 질량은 그 좌표에 적는다
    - MaxSize (vector, 길이): 다룰 수 있는 자재의 최대 크기
  - Load: 자재를 싣는 자리 [해당: Transport]
    - FrameId (text): 자재가 놓이거나 드나드는 자리. Appearance 의 Frames 에 있는 좌표 이름이며 최대 질량은 그 좌표에 적는다
    - MaxSize (vector, 길이): 다룰 수 있는 자재의 최대 크기
  - Unload: 자재를 내리는 자리 [해당: Transport]
    - FrameId (text): 자재가 놓이거나 드나드는 자리. Appearance 의 Frames 에 있는 좌표 이름이며 최대 질량은 그 좌표에 적는다
    - MaxSize (vector, 길이): 다룰 수 있는 자재의 최대 크기
- ElectricalCharacteristics: 전기 특성 [해당: Machine, Robot, Transport]
  - PowerSupply: 전원
    - SupplyType (text): 전원의 종류. Mains 는 외부 전원, Battery 는 내장 배터리
    - RatedVoltage (number, 전압): 정격 전압
    - RatedCurrent (number, 전류): 정격 전류
    - Frequency (number, 주파수): 전원 주파수
  - PowerConsumption: 소비 전력
    - RatedPower (number, 전력): 작동 중의 소비 전력
    - StandbyPower (number, 전력): 작동하지 않고 대기할 때의 소비 전력
  - Battery: 내장 배터리. SupplyType 이 Battery 일 때 적는다
    - BatteryType (text): 배터리의 종류
    - Capacity (number, 에너지): 배터리 용량
    - ChargingTime (number, 시간): 충전에 걸리는 시간
    - OperatingTime (number, 시간): 한 번 충전으로 작동하는 시간

공통 묶음 Shape
  - ShapeType (text): 형상의 종류 (Box)
  - Size (vector, 길이): 형상의 크기. 상자는 x, y, z 방향의 전체 길이

공통 묶음 Pose
  - RelativeTo (text): 위치와 방향의 기준 대상 (World, 유닛 원점을 뜻하는 Unit, 또는 몸체 이름)
  - Position (vector, 길이): 위치
  - Orientation (orientation): 방향

값의 종류에 따라 value 를 적는 모양
- text : 글자
- number : 숫자 하나
- integer : 정수 하나
- range : {"min": 숫자 또는 null, "max": 숫자 또는 null}. 한쪽만 있으면 없는 쪽이 null
- vector : [x, y, z] 숫자 셋
- color : [red, green, blue, alpha] 0 에서 1 사이 숫자 넷
- orientation : {"type": "Quaternion", "values": [w, x, y, z]} 또는 {"type": "RollPitchYaw", "values": [x, y, z]}. RollPitchYaw 는 고정된 x, y, z 축 둘레로 x, y, z 순서로 돌린 각도(도)

# 출력 형식

설명 없이 JSON 하나만 낸다. 최상위에 reading, understanding, records, not_found, conflicts 다섯 목록을 둔다.

reading 의 항목 하나
- part : 근거 자료의 부분 (파일 이름과 그 안의 위치)
- read : 읽었으면 true, 읽지 않았으면 false
- reason : 읽거나 읽지 않은 이유

understanding 의 항목 하나 (여섯 가지 각각 하나씩)
- aspect : 종류, 기능, 움직임, 객체, 환경, 공정 가운데 하나
- statement : 파악한 내용. 근거 자료에 없으면 null
- source : {document, page, element, locator}. statement 가 null 이면 null

records 의 기록 하나
- path : 채울 구조의 경로. 이름을 / 로 잇고 [i] 는 실제 번호로 바꾼다
- value : 항목의 종류에 맞는 값
- unit : 근거 자료의 단위. 단위가 없는 값이면 null
- rule : 값을 채우는 규칙의 이름
- origin : rule 의 첫 글자가 M 이면 Mapped, I 이면 Inferred, A 이면 Assumed
- source : {document, page, element, locator}. Mapped 와 Inferred 에서 필수, 없으면 null
- reasoning : 어떤 값으로 무엇을 했는지. Inferred 와 Assumed 에서 필수, 없으면 null
- alternatives : 버린 후보와 이유. 규칙 I4 에서 필수, 없으면 null
- check : 맞춰 본 내용과 결과. 없으면 null

not_found 와 conflicts 의 항목 하나
- path : 항목의 경로
- note : not_found 는 어떤 자료가 있으면 채울 수 있는지, conflicts 는 서로 다른 값과 각각의 위치

# 대상

- 채울 구조: Resource
- 대상: 이 지시와 함께 따로 알려 준다. 근거 자료가 여러 대상이나 조건을 다루면 알려 준 대상만 채운다
- 근거 자료: 이 지시와 함께 첨부된 파일
