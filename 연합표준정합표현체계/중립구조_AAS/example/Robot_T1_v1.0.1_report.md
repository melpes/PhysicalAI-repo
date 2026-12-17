# 채움 보고서: Robot_T1 (Robot) 버전 1.0.1

## 요약

| 구분 | 개수 |
|---|---|
| Mapped | 12 |
| Inferred | 9 |
| Assumed | 6 |
| 자료 간 불일치로 보고된 것 | 2 |
| 찾지 못했다고 보고되어 지금도 비어 있는 항목 | 1 |
| 찾지 못했다고 보고되었다가 뒤의 버전에서 채워진 항목 | 1 |
| 필수인데 비어 있는 항목 | 4 |
| 거부된 기록 (구조에 없는 경로, 모양이 맞지 않는 값 등) | 0 |

## 규칙별 개수

| 규칙 | 뜻 | 개수 |
|---|---|---|
| M1 | 표 대응 | 10 |
| M2 | 문장 대응 | 1 |
| M3 | 조건 선택 | 1 |
| I1 | 산술 | 1 |
| I2 | 좌표 변환 | 1 |
| I3 | 분류 | 5 |
| I4 | 후보 선택 | 1 |
| I5 | 구조 분해 | 1 |
| A1 | 이름 부여 | 5 |
| A2 | 기본값 | 1 |
| A3 | 일반 지식 | 0 |

## 늘어난 목록 항목

| 목록 | 항목 수 |
|---|---|
| `Appearance/Frames[i]` | 1 |
| `Appearance/Links[i]` | 2 |
| `DriveUnits[0]/OperatingRanges[i]` | 2 |
| `DriveUnits[i]` | 1 |

## Mapped

| 경로 | 값 | 단위 | 규칙 | 근거 | 추론 과정 | 본문 대조 |
|---|---|---|---|---|---|---|
| `Identification/ResourceCategory` | "Robot" |  | M1 | 3HAC032885-001, p.11, table, Robot family |  |  |
| `Identification/Manufacturer` | "ABB" |  | M1 | 3HAC032885-001, p.11, table, Robot family |  |  |
| `Identification/Model` | "IRB 4600-40/2.55" |  | M1 | 3HAC032885-001, p.15, table, Robot variants table |  |  |
| `Appearance/InstallationConditions/MountingType` | "Fixed" |  | M1 | 3HAC032885-001, p.21, table, Mounting positions |  |  |
| `Appearance/InstallationConditions/Weight` | 465 | kg | M2 | 3HAC032885-001, p.21, table, Weight, robot |  |  |
| `Appearance/Frames[0]/FrameId` | "ToolFlange" |  | M1 | 3HAC032885-001, p.59, table, Tool flange |  |  |
| `Appearance/Frames[0]/MaxLoad` | 40 | kg | M3 | 3HAC032885-001, p.15, table, Robot variants table, Handling capacity | Check: Matches the 40 in the variant name IRB 4600-40/2.55 |  |
| `DriveUnits[0]/Function` | "Rotation motion" |  | M1 | 3HAC032885-001, p.62, table, Type of motion |  |  |
| `DriveUnits[0]/OperatingRanges[0]/QuantityName` | "Position" |  | M1 | 3HAC032885-001, p.62, table, Range of movement table |  |  |
| `DriveUnits[0]/OperatingRanges[0]/BasicRange` | {"min": -180, "max": 180} | deg | M1 | 3HAC032885-001, p.62, table, Range of movement table |  |  |
| `DriveUnits[0]/OperatingRanges[1]/QuantityName` | "Velocity" |  | M1 | 3HAC032885-001, p.65, table, Maximum axis speed |  |  |
| `DriveUnits[0]/OperatingRanges[1]/BasicRange` | {"min": null, "max": 175} | deg/s | M1 | 3HAC032885-001, p.65, table, Maximum axis speed |  |  |

## Inferred

| 경로 | 값 | 단위 | 규칙 | 근거 | 추론 과정 | 본문 대조 |
|---|---|---|---|---|---|---|
| `Appearance/ReferencePoint` | "Centre of axis 1 on the mounting surface" |  | I3 | 3HAC032885-001, p.16, figure, Dimensions figure | Dimensions in the figure are given from the axis 1 centre line and the base plane |  |
| `DriveUnits[0]/DriveUnitName` | "Axis 1" |  | I5 | 3HAC032885-001, p.62, table, Range of movement table | Each row of the range of movement table is one drive unit |  |
| `DriveUnits[0]/Motion/MotionType` | "Revolute" |  | I3 | 3HAC032885-001, p.62, table, Type of motion | Rotation motion with a range in degrees |  |
| `DriveUnits[0]/Motion/Pose/RelativeTo` | "Base" |  | I3 | 3HAC032885-001, p.16, figure, Dimensions figure | Axis 1 is on the base |  |
| `DriveUnits[0]/Motion/Pose/Position` | [0, 0, 0] | mm | I2 | 3HAC032885-001, p.16, figure, Dimensions figure | Axis 1 passes through the unit origin |  |
| `DriveUnits[0]/Motion/Axis` | [0, 0, 1] |  | I3 | 3HAC032885-001, p.14, figure, Manipulator axes figure | Axis 1 is vertical |  |
| `ElectricalCharacteristics/PowerConsumption/RatedPower` | 1.62 | kW | I4 | 3HAC032885-001, p.15, table, Power consumption at max speed | Of the three stated values, the ISO cube value at maximum velocity is taken as power in operation | Alternatives: 0.65 kW (brakes disengaged) and 0.24 kW (brakes engaged) describe standstill |  |
| `Appearance/Links[0]/Collision/Shape/ShapeType` | "Box" |  | I3 | sample.stp, figure, part Base | Bounding box of the part |  |
| `Appearance/Links[0]/Collision/Shape/Size` | [676, 600, 300] | mm | I1 | sample.stp, figure, part Base | max minus min of the part extent |  |

## Assumed

| 경로 | 값 | 단위 | 규칙 | 근거 | 추론 과정 | 본문 대조 |
|---|---|---|---|---|---|---|
| `Appearance/InstallationConditions/BaseLink` | "Base" |  | A1 |  | Name chosen for the fixed base body |  |
| `Appearance/Links[0]/LinkId` | "Base" |  | A1 |  | Name chosen for the fixed base body |  |
| `Appearance/Links[1]/LinkId` | "Link1" |  | A1 |  | Name chosen for the body moved by axis 1 |  |
| `DriveUnits[0]/Motion/ParentLink` | "Base" |  | A1 |  | Axis 1 turns the first body on the base |  |
| `DriveUnits[0]/Motion/ChildLink` | "Link1" |  | A1 |  | Axis 1 turns the first body on the base |  |
| `DriveUnits[0]/Motion/Pose/Orientation` | {"type": "RollPitchYaw", "values": [0, 0, 0]} | deg | A2 |  | Axis frame aligned with the base |  |

## 찾지 못했다고 보고된 항목

| 경로 | 보고된 버전 | 채워진 버전 | 비고 |
|---|---|---|---|
| `Appearance/Links[i]/Collision` | 1.0.0 | 1.0.1 | Needs CAD or an outline drawing of each body |
| `ElectricalCharacteristics/PowerSupply` | 1.0.0 | (비어 있음) | Given in the controller specification |

## 자료 간 불일치

| 경로 | 내용 |
|---|---|
| `Identification/Model` | sample entry: none found |
| `Appearance/InstallationConditions/Weight` | 460 kg in the second source, 465 kg already filled |

## 근거 자료에서 읽은 부분

| 부분 | 읽음 | 이유 |
|---|---|---|

## 필수인데 비어 있는 항목

- `Appearance/Links[0]/Collision/Pose`
- `Appearance/Links[1]/Collision`
- `Appearance/Frames[0]/ParentLink`
- `Appearance/Frames[0]/Pose`

## 거부된 기록

| 경로 | 이유 |
|---|---|

## 변경 이력

| 변경 번호 | 버전 | 날짜 | 주체 | 이름 | 이유 | 경로 | 이전 값 | 이후 값 |
|---|---|---|---|---|---|---|---|---|
| Robot_T1-C0001 | 1.0.0 | 2026-12-11 | Extraction | s | Generated from the Robot template by extraction |  |  |  |
| Robot_T1-C0002 | 1.0.1 | 2026-12-11 | Extraction | s | Second pass | Appearance/Links[0]/Collision/Shape/ShapeType |  | "Box" |
| Robot_T1-C0002 | 1.0.1 | 2026-12-11 | Extraction | s | Second pass | Appearance/Links[0]/Collision/Shape/Size |  | [676, 600, 300] mm |
