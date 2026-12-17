# 채움 보고서: Layout_T1 (Layout) 버전 1.0.0

## 요약

| 구분 | 개수 |
|---|---|
| Mapped | 2 |
| Inferred | 6 |
| Assumed | 3 |
| 자료 간 불일치로 보고된 것 | 1 |
| 찾지 못했다고 보고되어 지금도 비어 있는 항목 | 1 |
| 찾지 못했다고 보고되었다가 뒤의 버전에서 채워진 항목 | 0 |
| 필수인데 비어 있는 항목 | 2 |
| 거부된 기록 (구조에 없는 경로, 모양이 맞지 않는 값 등) | 1 |

## 규칙별 개수

| 규칙 | 뜻 | 개수 |
|---|---|---|
| M1 | 표 대응 | 0 |
| M2 | 문장 대응 | 2 |
| M3 | 조건 선택 | 0 |
| I1 | 산술 | 1 |
| I2 | 좌표 변환 | 3 |
| I3 | 분류 | 2 |
| I4 | 후보 선택 | 0 |
| I5 | 구조 분해 | 0 |
| A1 | 이름 부여 | 1 |
| A2 | 기본값 | 2 |
| A3 | 일반 지식 | 0 |

## 늘어난 목록 항목

| 목록 | 항목 수 |
|---|---|
| `Aisles[0]/Segments[i]` | 1 |
| `Aisles[i]` | 1 |
| `Zones[i]` | 2 |

## Mapped

| 경로 | 값 | 단위 | 규칙 | 근거 | 추론 과정 | 본문 대조 |
|---|---|---|---|---|---|---|
| `Zones[0]/ZoneId` | "성형동" |  | M2 | viewer.html, code, hall('성형동', ..., 0, 0, 40, HM) |  |  |
| `Zones[1]/ZoneId` | "주조동" |  | M2 | viewer.html, code, hall('주조동', ..., 46, 0, 24, HM) |  |  |

## Inferred

| 경로 | 값 | 단위 | 규칙 | 근거 | 추론 과정 | 본문 대조 |
|---|---|---|---|---|---|---|
| `ReferencePoint` | "Corner of the moulding hall floor where x0 = 0 and z0 = 0 in the source" |  | I3 | viewer.html, code, hall('성형동', ..., 0, 0, 40, HM) | The first hall starts at 0, 0 |  |
| `Zones[0]/Boundary/Shape/ShapeType` | "Box" |  | I3 | viewer.html, code, function hall(name, desc, x0, z0, w, d) | A hall is given by a corner, a width and a depth |  |
| `Zones[0]/Boundary/Shape/Size` | [40, 34, 0] |  | I2 | viewer.html, code, hall('성형동', ..., 0, 0, 40, HM); const HM = 34 | w = 40 along x, d = HM = 34 along the source z axis, which becomes y; no height is given |  |
| `Zones[0]/Boundary/Pose/Position` | [20, 17, 0] |  | I1 | viewer.html, code, hall('성형동', ..., 0, 0, 40, HM) | Centre = corner + half of width and depth |  |
| `Aisles[0]/Segments[0]/Start` | [10.5, 3, 0] |  | I2 | viewer.html, code, aisle(10.5, 3, 10.5, 30) | x1, z1 of the source become x, y |  |
| `Aisles[0]/Segments[0]/End` | [10.5, 30, 0] |  | I2 | viewer.html, code, aisle(10.5, 3, 10.5, 30) | x2, z2 of the source become x, y |  |

## Assumed

| 경로 | 값 | 단위 | 규칙 | 근거 | 추론 과정 | 본문 대조 |
|---|---|---|---|---|---|---|
| `Zones[0]/Boundary/Pose/RelativeTo` | "World" |  | A2 |  | Positions of the space refer to the origin |  |
| `Zones[0]/Boundary/Pose/Orientation` | {"type": "RollPitchYaw", "values": [0, 0, 0]} | deg | A2 |  | Halls are axis aligned |  |
| `Aisles[0]/AisleId` | "Aisle_01" |  | A1 |  | The source gives no names to aisles |  |

## 찾지 못했다고 보고된 항목

| 경로 | 보고된 버전 | 채워진 버전 | 비고 |
|---|---|---|---|
| `Structures[i]` | 1.0.0 | (비어 있음) | The source draws hall floors but gives no thickness |

## 자료 간 불일치

| 경로 | 내용 |
|---|---|
| `Zones[i]/Boundary/Shape/Size` | The source states that dimensions differ from the real factory; no unit of length is written |

## 근거 자료에서 읽은 부분

| 부분 | 읽음 | 이유 |
|---|---|---|
| viewer.html, script m-app | 예 | Holds the hall and aisle definitions of the factory |
| viewer.html, script m-core | 아니오 | Three.js library |

## 필수인데 비어 있는 항목

- `Structures`
- `Zones[1]/Boundary`

## 거부된 기록

| 경로 | 이유 |
|---|---|
| `Placements[0]/UnitCode` | 'Placements' is not in the template |

## 변경 이력

| 변경 번호 | 버전 | 날짜 | 주체 | 이름 | 이유 | 경로 | 이전 값 | 이후 값 |
|---|---|---|---|---|---|---|---|---|
| Layout_T1-C0001 | 1.0.0 | 2026-12-11 | Extraction | s | Generated from the Layout template by extraction |  |  |  |
