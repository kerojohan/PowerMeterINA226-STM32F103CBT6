#!/usr/bin/env python3
"""Genera una captura ilustrativa del monitor sin hardware conectado.

Los valores son sintéticos y solo sirven para mostrar el diseño de la interfaz.
"""
from PIL import Image, ImageDraw, ImageFont
import math, random

W, H = 1440, 1000
BG = '#f0f1eb'; PANEL = '#fafbf6'; INK = '#17201d'; MUTED = '#69736e'; LINE = '#cbd0c8'; GREEN = '#006b4f'; LIME = '#bbd447'
im = Image.new('RGB', (W, H), BG)
d = ImageDraw.Draw(im)
base = '/usr/share/fonts/truetype/dejavu/'
def font(name, size): return ImageFont.truetype(base + name, size)
mono = lambda s: font('DejaVuSansMono.ttf', s)
sans = lambda s: font('DejaVuSans.ttf', s)
bold = lambda s: font('DejaVuSans-Bold.ttf', s)

# Header
d.line((34, 111, W-34, 111), fill=INK, width=1)
d.text((36, 24), 'BANCO DE MEDIDA / STM32', font=mono(12), fill=GREEN)
d.text((34, 45), 'INA226 Monitor', font=bold(48), fill=INK)
d.ellipse((1155, 63, 1168, 76), fill=LIME)
d.ellipse((1152, 60, 1171, 79), outline='#bbd44755', width=4)
d.text((1180, 61), '/dev/ttyACM0 · conectado', font=mono(13), fill=INK)

# Readout cards
cards = [(34, 137, 390, 263), (390, 137, 729, 263), (729, 137, 1068, 263), (1068, 137, 1406, 263)]
labels = ['CORRIENTE · MEDIA MÓVIL', 'TENSIÓN', 'MÍNIMO · VENTANA', 'MÁXIMO · VENTANA']
values = [('18.427', 'mA'), ('3.2987', 'V'), ('17.812', 'mA'), ('19.044', 'mA')]
for i,(x1,y1,x2,y2) in enumerate(cards):
    d.rectangle((x1,y1,x2,y2), fill=PANEL, outline=INK if i==0 else LINE, width=1)
    d.text((x1+18,y1+17), labels[i], font=mono(10), fill=MUTED)
    val, unit = values[i]
    size = 49 if i==0 else 41
    d.text((x1+18,y1+54), val, font=bold(size), fill=INK)
    bbox = d.textbbox((x1+18,y1+54), val, font=bold(size))
    d.text((bbox[2]+10,y1+83), unit, font=mono(13), fill=MUTED)

# Plot panel
x0,y0,x1,y1 = 34, 280, 1406, 690
d.rectangle((x0,y0,x1,y1), fill=PANEL, outline=INK, width=1)
d.text((52,297), 'CORRIENTE / mA · ARRASTRA PARA SELECCIONAR UN INTERVALO', font=mono(11), fill=GREEN)
left,right,top,bottom = 100,1380,337,646
lo,hi=16.5,20.0
for i in range(5):
    y=top+(bottom-top)*i/4
    v=hi-(hi-lo)*i/4
    d.line((left,y,right,y), fill='#d9ddd5', width=1)
    d.text((45,y-8), f'{v:.3f}', font=mono(11), fill=MUTED)
for i, label in enumerate(('−30 s', '−24 s', '−18 s', '−12 s', '−6 s', 'ahora')):
    x = left + (right-left)*i/5
    d.line((x,top,x,bottom), fill='#d9ddd5', width=1)
    box = d.textbbox((0,0), label, font=mono(11))
    tx = max(left, min(x-(box[2]-box[0])/2, right-(box[2]-box[0])))
    d.text((tx,bottom+13), label, font=mono(11), fill=INK)
# selection band around representative interval
sx, ex = 625, 1060
d.rectangle((sx,top,ex,bottom), fill='#e8efc7')
# simulated continuous consumption profile
random.seed(11)
pts=[]
for i in range(900):
    x=left+(right-left)*i/899
    t=i/899
    value=18.40 + 0.25*math.sin(t*math.pi*5) + 0.10*math.sin(t*math.pi*29) + random.gauss(0,0.055)
    y=bottom-(value-lo)/(hi-lo)*(bottom-top)
    pts.append((x,y))
d.line(pts, fill=GREEN, width=3)
d.line((sx,top,sx,bottom), fill=GREEN, width=1)
d.line((ex,top,ex,bottom), fill=GREEN, width=1)
d.text((sx-18,top-19), '−17.7 s', font=mono(11), fill=GREEN)
d.text((ex-18,top-19), '−7.5 s', font=mono(11), fill=GREEN)

# Metric strip
mx0,my0,mx1,my1=34,708,1406,813
d.rectangle((mx0,my0,mx1,my1), fill=PANEL, outline=INK, width=1)
metrics=[('ACUMULADO SESIÓN','0.084216 mAh'),('ENERGÍA SESIÓN','0.277831 mWh'),('INTERVALO','10.19 s'),('MEDIA INTERVALO','18.4312 mA'),('CARGA INTERVALO','0.0521700 mAh')]
cell=(mx1-mx0)/5
for i,(label,value) in enumerate(metrics):
    x=mx0+i*cell
    if i: d.line((x,my0,x,my1), fill=LINE, width=1)
    d.text((x+12,my0+15),label,font=mono(9),fill=MUTED)
    d.text((x+12,my0+48),value,font=bold(16),fill=INK)

# Controls
controls=[('PROMEDIO','16'),('ZONA CERO DESDE · mA','−0.025'),('ZONA CERO HASTA · mA','0.025'),('VENTANA GRÁFICA','30 segundos')]
x=34
for label,value in controls:
    d.text((x,840),label,font=mono(9),fill=MUTED)
    width=150 if 'ZONA' not in label else 172
    d.rectangle((x,858,x+width,898),fill=PANEL,outline=INK,width=1)
    d.text((x+12,870),value,font=mono(12),fill=INK)
    x+=width+12
for text,x in [('Pausar',34),('Tarar cero',111),('Limpiar',225),('Descargar CSV',1248)]:
    width={'Pausar':65,'Tarar cero':102,'Limpiar':82,'Descargar CSV':158}[text]
    d.rectangle((x,922,x+width,960),fill=PANEL,outline=INK,width=1)
    d.text((x+12,934),text,font=mono(11),fill=INK)
d.text((34,978),'20 muestras/s · Coeficiente: 0,02275 mA/LSB · Zona cero aplicada después del promedio',font=mono(10),fill=MUTED)

im.save('docs/interfaz-monitor-ejemplo.png', optimize=True)
