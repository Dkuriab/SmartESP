"""Все размеры корпуса — в одном месте.

Система координат (мм): X — вправо (если смотреть на колонку спереди), центр куба
по X — ноль; Y — от лица назад (лицевая плоскость y = 0, задняя y = size);
Z — вверх (дно z = 0). Печать и сборка описаны в README.md.

Источник размера отмечен в комментарии: «замер» — владелец мерил свою деталь,
«типовой» — по документации/типовой плате, проверить по своей; «выбор» — наше
конструкторское решение.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    # --- Корпус ---
    # внешний размер куба (выбор: при 118 рама динамика не встаёт над отсеком, камера была бы ~0,7 л)
    size: float = 128.0
    wall: float = 3.0  # толщина стенок (выбор)
    r_vertical: float = 10.0  # радиус вертикальных рёбер (выбор)
    r_edge: float = 3.0  # радиус остальных наружных рёбер (выбор)
    fit: float = 0.2  # зазор посадки съёмных деталей на сторону (выбор, подбирается под принтер)

    # --- Лицо: решётка и дефлектор ---
    rim: float = 1.8  # видимый ободок корпуса вокруг решётки (выбор)
    front_opening_r: float = 6.0  # радиус углов проёма под решётку (выбор)
    grille_t: float = 2.4  # толщина лицевой пластины решётки (выбор)
    # от решётки до дефлектора: рама 1 + подвес ~3,5 + ход диффузора ~2,5 (оценка по фото)
    front_gap: float = 7.0
    baffle_t: float = 5.0  # толщина дефлектора (бриф: 4–5)
    seat_w: float = 3.2  # ширина опорного уступа корпуса под дефлектор (выбор)
    hole_d: float = 2.0  # отверстия перфорации (бриф)
    hole_pitch: float = 3.2  # шаг шестиугольной сетки, перемычка 1,2 (бриф)
    grille_border: float = 6.0  # сплошная кромка решётки без отверстий (выбор)
    perf_corner_r: float = 14.0  # скругление углов поля перфорации (выбор)
    grille_chamfer: float = 0.4  # фаска лицевой кромки решётки (выбор)
    skirt_t: float = 1.6  # толщина юбки решётки (выбор)
    skirt_inset: float = 1.2  # отступ юбки от края решётки (выбор)
    lip_depth: float = 1.5  # глубина паза в дефлекторе под губу юбки (выбор)
    magnet_d: float = 6.0  # магнит Ø6×3 (бриф)
    magnet_h: float = 3.0
    magnet_boss_d: float = 9.0  # бобышка под магнит на решётке (выбор)

    # --- Динамик 3", 8 Ом ---
    spk_frame: float = 93.0  # квадратная рама (замер)
    spk_frame_diag: float = 112.0  # диагональ по срезанным углам (замер)
    spk_frame_t: float = 1.0  # толщина рамы (оценка по фото)
    spk_slot_pitch: float = 71.0  # крепёжные прорези, квадрат центр-центр (замер)
    spk_surround_d: float = 85.0  # наружный Ø резинового подвеса (замер)
    spk_depth: float = 45.0  # полная глубина от лицевой стороны рамы (замер)
    spk_body_d: float = 75.0  # Ø цилиндра, которым считаем вытеснение объёма (бриф)
    spk_cutout_d: float = 80.0  # вырез в дефлекторе (бриф; расширить после примерки)
    gasket_w: float = 3.0  # канавка под уплотнитель под рамой: ширина (бриф)
    gasket_depth: float = 1.5  # и глубина (бриф)
    spk_screw: str = "self_tap"  # "self_tap" — M4 саморез в бобышку, "insert" — M4 вставка
    m4_tap_d: float = 3.4  # отверстие под M4 саморез (выбор)
    m4_insert_d: float = 5.6  # отверстие под M4 вставку (бриф)
    spk_boss_d: float = 11.0  # Ø бобышек динамика (выбор)
    spk_boss_len: float = 10.0  # длина бобышек за дефлектором (выбор)

    # --- Отсек электроники и винты M3 ---
    bay_h: float = 26.0  # высота отсека в свету (бриф)
    divider_t: float = 3.0  # перегородка камера/отсек (выбор)
    bottom_t: float = 3.0  # крышка дна (выбор)
    m3_insert_d: float = 4.2  # отверстие под вставку M3 (бриф)
    m3_insert_len: float = 6.0  # глубина под вставку (типовая вставка M3×5,7)
    m3_tip_d: float = 2.6  # продолжение отверстия под кончик винта (выбор)
    m3_tip_len: float = 5.0
    m3_clear_d: float = 3.4  # сквозное под M3 (выбор)
    m3_csk_d: float = 6.4  # потай под винт M3 DIN 7991 (типовой)
    baffle_screw_inset: float = 5.7  # винты дефлектора от края проёма (выбор)
    plate_screw_inset: float = 6.5  # винты дна от внутренней стенки (выбор)
    block_len: float = 16.0  # длина угловых блоков под винты (выбор)

    # --- ESP32-S3 DevKitC-1 N16R8 ---
    devkit_l: float = 57.0  # габаритная длина: плата + выступ антенны (замер, с антенной)
    devkit_w: float = 28.0  # ширина платы (замер)
    devkit_antenna_overhang: float = 6.0  # антенна модуля выступает за край платы на дальнем
    # от USB конце (замер); длина самой платы — devkit_pcb_l = 57 − 6 = 51
    module_w: float = 18.0  # ширина модуля WROOM с антенной (типовой ESP32-S3-WROOM-1)
    sd_w: float = 15.0  # гнездо microSD снизу платы: поперёк платы, по X (типовой)
    sd_l: float = 14.0  # вдоль платы, по Y (типовой)
    sd_h: float = 2.0  # высота под платой (замер)
    sd_from_end: float = 0.0  # от края платы на конце с антенной до гнезда (замер: гнездо на
    # конце с антенной; точное расстояние не измерено, по умолчанию — у самого края)
    sd_x: float = 0.0  # смещение центра гнезда от продольной оси платы по X (типовой)
    sd_margin: float = 0.5  # запас вокруг гнезда, куда стойкам нельзя (выбор)
    post_ledge: float = 1.5  # насколько полочка стойки заходит под плату от каждого края (выбор, ≤ 2,5)
    post_guide: float = 2.0  # толщина бортика стойки снаружи платы (выбор)
    pcb_t: float = 1.6  # толщина плат (типовой)
    # центр порта «USB» от продольной оси платы по X. Знак «+» — справа, если положить плату
    # компонентами вверх разъёмами от себя (= X корпуса). Сторона — замер (справа),
    # расстояние 4 мм — типовое (порты ~8 мм друг от друга)
    usb_offset: float = 4.0
    uart_offset: float = -4.0  # центр порта «UART» (остаётся внутри), тот же знак (замер: слева)
    usb_port_w: float = 8.94  # гнездо USB-C (типовой)
    usb_port_h: float = 3.26
    usb_port_above_pcb: float = 1.63  # центр гнезда над верхом платы (типовой)
    usb_x: float = 0.0  # где по X на задней стенке выход USB (выбор: по центру)
    devkit_standoff: float = 18.0  # низ платы над крышкой дна: место под дюпоны снизу (выбор)
    devkit_back_gap: float = 0.3  # от торца платы до дна паза в задней стенке (выбор)
    usb_wall_relief: float = 0.8  # паз изнутри задней стенки: торец платы заходит в стенку,
    # штекер входит глубже; у выреза остаётся 3 − 1,5 − 0,8 = 0,7 мм (выбор)
    usb_cut_w: float = 9.5  # вырез под гнездо (бриф)
    usb_cut_h: float = 3.7
    usb_recess_w: float = 12.5  # углубление под литьё штекера (бриф)
    usb_recess_h: float = 7.5
    usb_recess_depth: float = 1.5

    # --- MAX98357A и INMP441 ---
    amp_w: float = 17.8  # по X (типовой)
    amp_l: float = 19.3  # по Y (типовой)
    amp_x: float = 32.0  # центр платы усилителя (выбор)
    amp_y: float = 92.0
    amp_standoff: float = 6.0  # низ платы над дном (выбор)
    mic_d: float = 14.0  # круглая плата микрофона (типовой)
    mic_hole_d: float = 1.6  # звуковое отверстие в крыше (бриф)
    mic_pocket: float = 15.0  # карман микрофона в свету, X и Y (выбор)
    mic_pocket_h: float = 6.0  # высота кармана (выбор)
    mic_wall: float = 2.0  # стенки кармана и канала (выбор)
    foam_d: float = 11.0  # углубление под поролоновое кольцо (выбор)
    foam_depth: float = 0.8
    foam_t: float = 1.5  # толщина кольца до сжатия (выбор)
    foam_squeeze: float = 1.1  # кольцо в сжатом виде: 1,5 → 1,1 вместе с углублением (выбор)
    duct_w: float = 10.0  # канал проводов микрофона в свету (выбор)
    duct_d: float = 6.0

    # --- Камера ---
    brace_t: float = 3.0  # ребро жёсткости x = 0 (выбор)
    brace_gap: float = 8.0  # от магнита динамика до ребра (выбор)
    wire_hole_d: float = 4.0  # провод динамика в отсек (бриф)
    wire_hole_x: float = 18.0
    wire_hole_y: float = 75.0

    # --- Дно ---
    foot_d: float = 10.4  # гнездо под ножку Ø10 (бриф + зазор)
    foot_depth: float = 1.0  # ножка 2 мм выступает на 1 мм (выбор)
    vent_w: float = 2.0  # прорези вентиляции (выбор)
    vent_l: float = 16.0
    vent_count: int = 5

    # ===== Производные величины =====
    @property
    def half(self) -> float:
        return self.size / 2

    @property
    def r_inner(self) -> float:
        """Радиус вертикальных углов полости — стенка в углу не тоньше wall."""
        return self.r_vertical - self.wall

    @property
    def inner_half(self) -> float:
        """Полуширина полости по X."""
        return self.half - self.wall

    @property
    def open_half_w(self) -> float:
        """Полуширина лицевого проёма под решётку."""
        return self.half - self.r_vertical - self.rim

    @property
    def open_z0(self) -> float:
        return self.r_edge + self.rim + 0.4

    @property
    def open_z1(self) -> float:
        return self.size - self.r_edge - self.rim - 0.4

    @property
    def y_baffle(self) -> float:
        """Лицевая плоскость дефлектора."""
        return self.grille_t + self.front_gap

    @property
    def y_seat(self) -> float:
        """Тыльная плоскость дефлектора = опорный уступ корпуса."""
        return self.y_baffle + self.baffle_t

    @property
    def y_back_in(self) -> float:
        return self.size - self.wall

    @property
    def z_ceiling(self) -> float:
        return self.size - self.wall

    @property
    def z_div0(self) -> float:
        return self.bottom_t + self.bay_h

    @property
    def z_div1(self) -> float:
        return self.z_div0 + self.divider_t

    @property
    def spk_z(self) -> float:
        """Центр динамика: посередине между перегородкой и верхом проёма."""
        lo = self.z_div1 + self.spk_cutout_d / 2 + 1.5
        hi = self.open_z1 - self.fit - self.spk_frame / 2 - 0.5
        if lo > hi:
            raise ValueError(f"динамик не помещается по высоте: {lo:.1f} > {hi:.1f}")
        return (lo + hi) / 2

    @property
    def spk_rear_y(self) -> float:
        return self.y_baffle - self.spk_frame_t + self.spk_depth

    @property
    def baffle_screws(self) -> list[tuple[float, float]]:
        """(x, z) четырёх винтов дефлектора; к их шляпкам липнут магниты решётки."""
        x = self.open_half_w - self.baffle_screw_inset
        zs = (self.open_z0 + self.baffle_screw_inset, self.open_z1 - self.baffle_screw_inset)
        return [(sx * x, z) for z in zs for sx in (-1, 1)]

    @property
    def plate_screws(self) -> list[tuple[float, float]]:
        """(x, y) четырёх винтов крышки дна."""
        x = self.inner_half - self.plate_screw_inset
        ys = (self.y_seat + 9.0, self.y_back_in - 7.0)
        return [(sx * x, y) for y in ys for sx in (-1, 1)]

    @property
    def devkit_center(self) -> tuple[float, float]:
        """(x, y) центра платы DevKit: порт «USB» ровно против выреза."""
        y = self.y_back_in + self.usb_wall_relief - self.devkit_back_gap - self.devkit_l / 2
        return (self.usb_x - self.usb_offset, y)

    @property
    def devkit_pcb_l(self) -> float:
        """Длина самой платы DevKit без выступающей антенны."""
        return self.devkit_l - self.devkit_antenna_overhang

    @property
    def devkit_pcb_y0(self) -> float:
        """Передний край самой платы DevKit (без выступающей антенны)."""
        return self.devkit_center[1] - self.devkit_l / 2 + self.devkit_antenna_overhang

    @property
    def sd_keepout(self) -> tuple[float, float, float, float, float, float]:
        """(x0, x1, y0, y1, z0, z1) зоны под гнездом microSD с запасом: сюда не заходит
        ничего с крышки дна."""
        cx, _ = self.devkit_center
        x, m = cx + self.sd_x, self.sd_margin
        y0 = self.devkit_pcb_y0 + self.sd_from_end
        zb = self.bottom_t + self.devkit_standoff
        return (x - self.sd_w / 2 - m, x + self.sd_w / 2 + m, y0 - m, y0 + self.sd_l + m,
                zb - self.sd_h - m, zb)

    @property
    def usb_port_z(self) -> float:
        return self.bottom_t + self.devkit_standoff + self.pcb_t + self.usb_port_above_pcb

    @property
    def mic_center(self) -> tuple[float, float]:
        """(x, y) центра кармана микрофона и звукового отверстия."""
        return (0.0, self.y_back_in - self.mic_pocket / 2)
