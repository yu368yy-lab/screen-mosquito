"""全局可调参数。想改手感基本都在这里。"""

# 单只蚊子所在的小窗口尺寸（像素）
WINDOW_SIZE = 150

# 速度范围（像素/秒）—— 实际值由难度覆盖
SPEED_MIN = 110
SPEED_MAX = 600

# 鼠标恐惧半径：鼠标靠近到这个距离内，蚊子会加速逃开
FEAR_RADIUS = 130
FEAR_STRENGTH = 2200.0

# 点击判定：以身体中心为圆心，这个半径内算拍中
HIT_RADIUS = 34.0

# 落脚：每次飞到落脚点后停留的概率。0 表示永不停下
LAND_CHANCE = 0.55
LAND_TIME = (0.9, 2.2)

# 拍空后受惊逃窜的时间（秒）
STARTLE_TIME = 0.6

# 拍死后到重新出现的间隔（秒）
RESPAWN_DELAY = 1.0

# 尸体：屏幕上最多留几具，超出后最早的一具被清掉
CORPSE_LIMIT = 40

# 尸体从半空掉到桌面上的动画时长（秒）
CORPSE_FALL_TIME = 0.40
CORPSE_FALL_DISTANCE = 16.0

# 渲染帧率
FPS = 60


# 四档难度。speed 是速度区间，fear 是恐惧半径与斥力强度，
# land 是落脚概率，hit 是判定半径。每档的榜单是分开的。
DIFFICULTIES = {
    "easy": {"name": "悠闲", "speed": (80, 380), "fear": (90, 1500.0), "land": 0.75, "hit": 40.0},
    "normal": {"name": "普通", "speed": (110, 600), "fear": (130, 2200.0), "land": 0.55, "hit": 34.0},
    "hard": {"name": "困难", "speed": (140, 800), "fear": (180, 3000.0), "land": 0.30, "hit": 27.0},
    "hell": {"name": "地狱", "speed": (160, 980), "fear": (240, 3800.0), "land": 0.10, "hit": 21.0},
}

DEFAULT_DIFFICULTY = "normal"