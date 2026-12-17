"""시뮬레이터에 요소를 만드는 동작의 목록.

시뮬레이터에 맞게 고치는 곳은 이 파일 하나다.
이 파일은 각 동작의 이름, 받는 값, 뜻만 정해 두고 내용은 비워 둔다.
시뮬레이터마다 이 파일을 복사해 내용을 채운다 (예: examples/mujoco_api.py).

값을 읽는 규약 (어느 시뮬레이터용으로 고치든 받는 값은 이 규약을 따른다)
    AAS 에 어떤 단위와 방향 표기로 적혀 있든 aas_reader.py 가 아래 규약으로 바꿔서 넘긴다
    길이는 m, 각도는 deg
    위쪽은 +Z, 오른손 좌표계
    방향은 쿼터니언이며 성분 순서는 [w, x, y, z]
    색은 [red, green, blue, alpha] 이고 각 성분은 0 에서 1 사이
    상자의 size 는 x, y, z 방향의 전체 길이이고, position 은 상자의 중심이다

시뮬레이터의 규약이 이와 다르면(예: 쿼터니언 순서가 x y z w, 길이 단위가 cm,
상자 크기를 절반 길이로 받음) 이 파일의 함수 안에서 바꿔 넣는다.

scene_builder.py 가 이 동작들을 부르는 순서
    begin_scene
    add_structure          (구조물마다)
    add_unit               (유닛마다)
      add_link             (그 유닛의 몸체마다)
      add_joint            (그 유닛의 관절마다)
      add_frame            (그 유닛의 기준 좌표마다)
    finish_scene
"""


def begin_scene(scene_id, metadata):
    """장면 만들기를 시작한다. metadata 에는 버전과 축 규약(up_axis, front_axis, handedness)이 들어 있다."""
    raise NotImplementedError


def add_structure(structure_id, category, shape_type, size, position, orientation):
    """움직이지 않는 구조물(바닥, 벽)을 만든다. position 과 orientation 은 World 기준이다."""
    raise NotImplementedError


def add_unit(unit_id, category, base_link, mount_type, position, orientation, max_velocity, effective_region):
    """유닛 한 대를 놓는다. position 과 orientation 은 base_link 의 World 기준 자세다.

    mount_type 이 Fixed 이면 base_link 가 그 자리에 고정된다.
    mount_type 이 Planar 이면 base_link 가 바닥 위에서 x, y 로 이동하고 z 축으로 회전할 수 있다.
    이때 max_velocity 는 이동의 최대 속도(m/s), effective_region 은 base_link 의 중심이 있을 수 있는 영역의 목록이다.
    """
    raise NotImplementedError


def add_link(unit_id, link_id, shape_type, size, position, orientation, color):
    """유닛의 몸체 하나를 만든다. position 과 orientation 은 그 몸체 자신의 좌표를 기준으로 한 형상의 자세다.

    color 가 None 이면 색이 정해지지 않은 것이다.
    """
    raise NotImplementedError


def add_joint(unit_id, joint_id, joint_type, parent_link, child_link, position, orientation, axis,
              lower, upper, max_velocity):
    """두 몸체를 관절로 잇는다.

    position 과 orientation 은 parent_link 의 좌표를 기준으로 한 child_link 좌표의 자세다.
    joint_type 이 Revolute 이면 axis 를 중심으로 회전하고 lower, upper 는 deg, max_velocity 는 deg/s 다.
    joint_type 이 Prismatic 이면 axis 방향으로 직선 이동하고 lower, upper 는 m, max_velocity 는 m/s 다.
    lower 와 upper 는 유효 가동 범위다.
    """
    raise NotImplementedError


def add_frame(unit_id, frame_id, parent_link, position, orientation):
    """몸체에 기준 좌표(예: 말단 장착면)를 붙인다. position 과 orientation 은 parent_link 기준이다."""
    raise NotImplementedError


def finish_scene():
    """장면 만들기를 마친다. 시뮬레이터가 한꺼번에 만들어야 하는 것이 있으면 여기서 만든다."""
    raise NotImplementedError
