
"""
regadera_hortalizas.py
Simulación visual de una regadera para hortalizas usando tkinter.
- Interfaz con Canvas donde aparecen hortalizas (macetas)
- Animación de gotas de agua
- Controles: Iniciar/Detener, Intensidad (velocidad/numero de gotas), Radio de riego, Modo Auto
- Estado de humedad/vida de cada planta (colores)
"""

import tkinter as tk
from tkinter import ttk
import random
import time


WIDTH, HEIGHT = 900, 600
ROWS, COLS = 3, 6                  
POT_W, POT_H = 100, 80
LEFT_MARGIN = 40
TOP_MARGIN = 70
UPDATE_MS = 30                       
AUTO_INTERVAL_MS = 7000              


class Planta:
    def __init__(self, row, col, x, y, w, h):
        self.row = row
        self.col = col
        self.x, self.y = x, y
        self.w, self.h = w, h
        self.moisture = random.uniform(0.2, 0.7)  
        self.health = 1.0  
        self.last_watered = time.time()

    def apply_water(self, amount):
        """Aumenta humedad y mejora salud."""
        self.moisture = min(1.0, self.moisture + amount)
        self.health = min(1.0, self.health + amount * 0.5)
        self.last_watered = time.time()

    def evaporate(self, dt):
        """La humedad baja con el tiempo; salud baja si muy seca."""
        evap_rate = 0.01 * dt
        self.moisture = max(0.0, self.moisture - evap_rate)
        if self.moisture < 0.2:
            self.health = max(0.0, self.health - 0.002 * dt)
        else:
            
            self.health = min(1.0, self.health + 0.0005 * dt)

    def color_by_health(self):
        """Devuelve color verde/dorado/marrón según health y moisture."""
        
        g = int(80 + 175 * self.health)        
        r = int(160 - 120 * self.health)      
        b = int(30 + 80 * self.moisture)      
        return f'#{r:02x}{g:02x}{b:02x}'


class Gota:
    def __init__(self, x, y, tx, ty, speed, amount):
        self.x = x
        self.y = y
        self.tx = tx
        self.ty = ty
        self.speed = speed
        self.amount = amount
        self.dead = False

    def step(self, dt):
        dx = self.tx - self.x
        dy = self.ty - self.y
        dist = (dx*dx + dy*dy) ** 0.5
        if dist < 4:
            self.dead = True
            return
        
        vx = self.speed * dx / (dist + 1e-6)
        vy = self.speed * dy / (dist + 1e-6)
        self.x += vx * dt
        self.y += vy * dt

class RegaderaApp:
    def __init__(self, root):
        self.root = root
        root.title("Regadera de Hortalizas 🌱💧")
        root.geometry(f"{WIDTH}x{HEIGHT}")
        root.resizable(False, False)

      
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg='#E9F7EF')
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH)

        self.panel = ttk.Frame(root, width=250)
        self.panel.pack(side=tk.RIGHT, fill=tk.Y, padx=10, pady=10)

      
        ttk.Label(self.panel, text="Controles de Regadera", font=("Helvetica", 12, "bold")).pack(pady=6)
        self.btn_start = ttk.Button(self.panel, text="Iniciar", command=self.toggle_running)
        self.btn_start.pack(fill=tk.X, pady=4)

        ttk.Label(self.panel, text="Intensidad (gotas/s)").pack(anchor='w', pady=(8,0))
        self.intensity = tk.DoubleVar(value=1.8)
        ttk.Scale(self.panel, from_=0.2, to=6.0, variable=self.intensity, orient=tk.HORIZONTAL).pack(fill=tk.X)

        ttk.Label(self.panel, text="Velocidad de gotas").pack(anchor='w', pady=(8,0))
        self.speed = tk.DoubleVar(value=0.5)
        ttk.Scale(self.panel, from_=0.1, to=1.5, variable=self.speed, orient=tk.HORIZONTAL).pack(fill=tk.X)

        ttk.Label(self.panel, text="Radio de riego (px)").pack(anchor='w', pady=(8,0))
        self.radius = tk.IntVar(value=110)
        ttk.Scale(self.panel, from_=40, to=260, variable=self.radius, orient=tk.HORIZONTAL).pack(fill=tk.X)

        self.auto_mode = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.panel, text="Modo Automático", variable=self.auto_mode).pack(anchor='w', pady=8)

        ttk.Label(self.panel, text="Estado:").pack(anchor='w', pady=(12,0))
        self.status_label = ttk.Label(self.panel, text="Detenido", foreground="red")
        self.status_label.pack(anchor='w')

        ttk.Separator(self.panel).pack(fill=tk.X, pady=10)
        ttk.Label(self.panel, text="Consejos:", font=("Helvetica", 10, "bold")).pack(anchor='w', pady=(6,0))
        ttk.Label(self.panel, text="- Riega en intensidad baja para hortalizas jóvenes.\n- Evita saturación constante.\n- Modo auto riega cada pocos segundos.", wraplength=220).pack(anchor='w')

       
        self.plantas = []
        self._create_plants()

        self.running = False
        self.drops = []
        self.last_time = time.time()
        self.last_auto = time.time()

      
        self.pointer_x = WIDTH//3
        self.pointer_y = 60
        self.canvas.bind("<Motion>", self.on_mouse_move)
        self.canvas.bind("<Button-1>", self.on_click)

       
        self.redraw()
        self.root.after(UPDATE_MS, self.update_loop)

    def _create_plants(self):
        space_x = (WIDTH - LEFT_MARGIN*2 - COLS*POT_W) // max(1, COLS-1)
        space_y = 30
        for r in range(ROWS):
            for c in range(COLS):
                x = LEFT_MARGIN + c * (POT_W + space_x)
                y = TOP_MARGIN + r * (POT_H + space_y + 20)
                p = Planta(r, c, x, y, POT_W, POT_H)
                self.plantas.append(p)

    def on_mouse_move(self, evt):
        self.pointer_x, self.pointer_y = evt.x, evt.y

    def on_click(self, evt):
      
        if not self.running:
            return
        for _ in range(8):
            tx, ty, _ = self._pick_target()
            g = Gota(self.pointer_x, self.pointer_y, tx, ty, speed=self.speed.get()*1.6, amount=0.06)
            self.drops.append(g)

    def toggle_running(self):
        self.running = not self.running
        self.status_label.config(text="Riego activo" if self.running else "Detenido",
                                 foreground="green" if self.running else "red")
        self.btn_start.config(text="Detener" if self.running else "Iniciar")
       
        self.last_auto = time.time()

    def _pick_target(self):
   
        weights = [max(0.01, 1.0 - p.moisture) for p in self.plantas]
        total = sum(weights)
        r = random.random() * total
        cum = 0
        for p, w in zip(self.plantas, weights):
            cum += w
            if r <= cum:
               
                tx = p.x + p.w * 0.5 + random.uniform(-18, 18)
                ty = p.y + p.h * 0.45 + random.uniform(-10, 10)
                return tx, ty, p
        
        p = random.choice(self.plantas)
        return p.x + p.w//2, p.y + p.h//2, p

    def emit_drops(self, dt):
        
        rate = self.intensity.get() 
      
        expected = rate * (dt / 1000.0)
       
        n = int(expected)
        if random.random() < (expected - n):
            n += 1
        for _ in range(n):
            tx, ty, target = self._pick_target()
           
            speed = self.speed.get() * random.uniform(0.9, 1.4)
            g = Gota(self.pointer_x, self.pointer_y, tx, ty, speed=speed, amount=0.03 + random.random()*0.03)
            self.drops.append(g)

    def update_loop(self):
        now = time.time()
        dt_sec = (now - self.last_time)
        dt_ms = UPDATE_MS
        self.last_time = now

       
        for p in self.plantas:
            p.evaporate(dt_sec * 1.0)

        if self.running and self.auto_mode.get():
            if (now - self.last_auto) * 1000.0 >= AUTO_INTERVAL_MS:
                
                n = 18
                for _ in range(n):
                    tx, ty, _ = self._pick_target()
                    g = Gota(random.randint(80, WIDTH-80), 30, tx, ty, speed=self.speed.get()*1.0 + random.random()*0.6, amount=0.04)
                    self.drops.append(g)
                self.last_auto = now

       
        if self.running:
            self.emit_drops(dt_ms)

        
        for g in self.drops:
            g.step(dt_sec * 40) 
           
            if g.dead:

                closest = None
                dist_min = 1e9
                for p in self.plantas:
                    cx = p.x + p.w*0.5
                    cy = p.y + p.h*0.45
                    d = ((g.x-cx)**2 + (g.y-cy)**2) ** 0.5
                    if d < dist_min:
                        dist_min = d
                        closest = p
               
                if closest and dist_min <= self.radius.get():
                    closest.apply_water(g.amount)
     
        self.drops = [d for d in self.drops if not d.dead]

        self.redraw()
        self.root.after(UPDATE_MS, self.update_loop)

    def redraw(self):
        self.canvas.delete("all")
        
        self._draw_sky()

        
        for p in self.plantas:
            
            mx1 = p.x
            my1 = p.y + p.h*0.6
            mx2 = p.x + p.w
            my2 = p.y + p.h
            self.canvas.create_rectangle(mx1, my1, mx2, my2, fill="#7a5330", outline="#5b3f2a", width=2, tags="pot")
            
            leaf_color = p.color_by_health()
            cx = p.x + p.w*0.5
            cy = p.y + p.h*0.45
           
            self.canvas.create_oval(cx-38, cy-18, cx-8, cy+18, fill=leaf_color, outline="")
            self.canvas.create_oval(cx-8, cy-26, cx+22, cy+10, fill=leaf_color, outline="")
            self.canvas.create_oval(cx-30, cy-6, cx+14, cy+22, fill=leaf_color, outline="")
         
            moist_pct = int(p.moisture * 100)
            self.canvas.create_text(p.x+p.w-8, p.y+8, text=f"{moist_pct}%", anchor='ne', font=("Helvetica", 9, "bold"))

            
            bar_w = p.w - 12
            bx = p.x + 6
            by = p.y + p.h + 6
            self.canvas.create_rectangle(bx, by, bx+bar_w, by+8, fill="#ddd", outline="")
            self.canvas.create_rectangle(bx, by, bx + bar_w * p.health, by+8, fill="#3cb371", outline="")

       
        for g in self.drops:
            r = 4 + (g.amount*20)
            self.canvas.create_oval(g.x-r, g.y-r, g.x+r, g.y+r, fill="#7fcfff", outline="")

       
        self.canvas.create_oval(self.pointer_x-24, self.pointer_y-18, self.pointer_x+24, self.pointer_y+18, fill="#2b6fa6", outline="")
        self.canvas.create_rectangle(self.pointer_x-34, self.pointer_y+10, self.pointer_x+34, self.pointer_y+18, fill="#134a67", outline="")

       
        r = self.radius.get()
        self.canvas.create_oval(self.pointer_x-r, self.pointer_y-r, self.pointer_x+r, self.pointer_y+r, outline="#2b6fa6", width=1, dash=(3,4))

        
        self.canvas.create_text(20, 16, anchor='w', text="Regadera de Hortalizas — Simulación", font=("Helvetica", 14, "bold"), fill="#274a2e")
        self.canvas.create_text(20, 36, anchor='w', text=f"Hortalizas: {len(self.plantas)}  •  Gotas en vuelo: {len(self.drops)}", font=("Helvetica", 10), fill="#274a2e")

        
        for i in range(6):
            px = 40 + i*120
            py = HEIGHT - 24
            self.canvas.create_oval(px-6, py-6, px+6, py+6, fill="#ffdf5c", outline="")

    def _draw_sky(self):
        
        for i in range(0, 60):
            c = int(230 - i*1.6)
            self.canvas.create_rectangle(0, i*6, WIDTH, (i+1)*6, fill=f'#{c:02x}{248:02x}{236:02x}', outline="")

      
        self.canvas.create_oval(WIDTH-110, 10, WIDTH-40, 70, fill="#ffd662", outline="")


if __name__ == "__main__":
    root = tk.Tk()
    app = RegaderaApp(root)
    root.mainloop()
