// ──────────────────────────────────────────────────────────────────────────
//  ХРОНОЛИТ — параметрический корпус для 7.5" e-paper + ESP32-C6
//  Печать на Bambu Lab A1 mini (180 × 180 × 180 мм). Все размеры — параметры.
//  ⚠️  Когда приедет ТВОЯ плата — измерь и впиши реальные panel_*/board_t.
//      Сейчас стоят размеры эталонной панели Waveshare 7.5" V2.
// ──────────────────────────────────────────────────────────────────────────

part = "assembly";   // [front, back, stand, assembly]

/* [Экран / панель] */
panel_w  = 170.2;    // ширина модуля панели (со стеклом и рамкой)
panel_h  = 111.2;    // высота модуля панели
panel_t  = 4.5;      // толщина панели (стекло + своя плата/рамка)
active_w = 163.2;    // видимая (активная) область — ширина
active_h = 97.9;     // видимая область — высота
act_dx   = 0;        // сдвиг центра активной зоны по X (если несимметрично)
act_dy   = 0;        // сдвиг по Y

/* [Плата за панелью — ИЗМЕРИТЬ] */
board_t  = 9;        // глубина платы ESP32-C6 с разъёмами/деталями
ribbon   = 5;        // запас под шлейф и провода

/* [Корпус] */
wall     = 2.4;      // толщина стенок
inner    = 1.0;      // зазор вокруг панели
front_t  = 3.0;      // толщина лицевой рамки
back_t   = 2.2;      // толщина задней крышки
roundr   = 4;        // радиус скругления углов
glass_r  = 1.2;      // на сколько утопить стекло в рамку
ledge    = 1.6;      // полка-уступ под заднюю крышку

/* [USB-C] */
usb_w = 12; usb_h = 6.8; usb_dz = 7;   // вырез в нижней стенке, dz — от низа полости

/* [Магниты 6×2 мм] */
mag_d = 6.4; mag_h = 2.2;

/* [Подставка] */
tilt   = 12;         // наклон, градусов
stand_depth = 78;    // глубина (вынос) подставки

eps = 0.05; $fn = 64;

// ── производные размеры ──
inner_w = panel_w + 2*inner;
inner_h = panel_h + 2*inner;
out_w   = inner_w + 2*wall;          // ≈177 < 180 → влезает на A1 mini
out_h   = inner_h + 2*wall;
cav_d   = panel_t + board_t + ribbon;
depth   = front_t + cav_d;           // полная толщина короба
win_w   = active_w + 1.0;            // окно чуть больше активной зоны
win_h   = active_h + 1.0;

assert(out_w <= 178, "Шире 178 мм — не влезет на A1 mini. Уменьши зазоры или дели рамку.");

// ── примитивы ──
module rrect(w,h,r) hull() for(x=[-1,1],y=[-1,1]) translate([x*(w/2-r),y*(h/2-r)]) circle(r);
module rbox(w,h,d,r) linear_extrude(d) rrect(w,h,r);

module mag_pockets(z)
  for(x=[-1,1],y=[-1,1])
    translate([x*(inner_w/2 - mag_d/2 - 1.2), y*(inner_h/2 - mag_d/2 - 1.2), z])
      cylinder(d=mag_d, h=mag_h+eps);

// ── КОРОБ: лицевая рамка + стенки (печатать лицом вниз) ──
module front_shell(){
  difference(){
    rbox(out_w, out_h, depth, roundr);

    // полость под панель и плату (с тыла)
    translate([0,0,front_t]) rbox(inner_w, inner_h, depth, max(roundr-1,0.5));

    // сквозное окно в лицевой рамке
    translate([act_dx, act_dy, -eps]) rbox(win_w, win_h, front_t+2*eps, max(roundr-2,0.5));

    // утопление стекла спереди (панель ложится заподлицо)
    translate([0,0,-eps]) rbox(panel_w+0.8, panel_h+0.8, glass_r+eps, max(roundr-1,0.5));

    // ребат-полка под заднюю крышку (расширяем тыльную часть полости)
    translate([0,0,depth-back_t]) rbox(inner_w+2*ledge, inner_h+2*ledge, back_t+eps, roundr);

    // вырез USB-C в нижней стенке
    translate([-usb_w/2, -out_h/2-eps, front_t+usb_dz])
      cube([usb_w, wall+2*eps, usb_h]);

    // карманы магнитов в тыльной кромке
    translate([0,0,depth-mag_h]) mag_pockets(0);

    // вентиляция снизу (несколько щелей)
    for(i=[-2:2]) translate([i*9, -out_h/2-eps, depth-12])
      cube([3, wall+2*eps, 7]);
  }
}

// ── ЗАДНЯЯ КРЫШКА (на магнитах, в ребат-полку) ──
module back_cover(){
  difference(){
    union(){
      rbox(inner_w+2*ledge-0.4, inner_h+2*ledge-0.4, back_t, roundr);          // в полку
      translate([0,0,-1.2]) rbox(inner_w-0.6, inner_h-0.6, 1.2+eps, roundr-1); // язычок внутрь
    }
    // магниты
    translate([0,0,back_t-mag_h]) mag_pockets(0);
    // полукруглая выемка-«ноготь», чтобы снять крышку
    translate([0, (inner_h)/2-3, -1.5]) cylinder(d=14, h=back_t+3);
  }
}

// ── ПОДСТАВКА-клин (hull → всегда корректный manifold) ──
module wedge(w,d,h)
  hull(){
    translate([-w/2, 0,      0]) cube([w, d,   0.6]);   // основание
    translate([-w/2, d-0.6,  0]) cube([w, 0.6, h  ]);   // заднее верхнее ребро
  }

module stand(){
  bw = out_w*0.62; bd = stand_depth; bh = tan(tilt)*bd + 4;
  difference(){
    wedge(bw, bd, bh);
    // наклонный паз: в него опирается нижняя кромка корпуса
    translate([0, bd*0.58, tan(tilt)*bd*0.58])
      rotate([tilt,0,0]) translate([-bw/2-1, -depth/2-0.3, 0])
        cube([bw+2, depth+1.4, 30]);
  }
}

// ── сборка/выбор детали ──
if (part=="front")  front_shell();
else if (part=="back")  back_cover();
else if (part=="stand") stand();
else { // assembly (короб + крышка; подставка — отдельной деталью part="stand")
  color("WhiteSmoke") front_shell();
  color("Gainsboro")  translate([0,0,depth-back_t]) back_cover();
}
