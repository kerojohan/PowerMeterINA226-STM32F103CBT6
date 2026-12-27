#!/usr/bin/env python3
"""Monitor local para el firmware pvvx + INA226 de este proyecto."""

from __future__ import annotations

import argparse
import csv
import glob
import io
import json
import os
import signal
import subprocess
import threading
import time
import webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import serial

USB_VID = "0483"
USB_PID = "5740"
CURRENT_MA_PER_LSB = 0.02275  # Valor de trabajo documentado en HANDOFF.md.
SAMPLE_HZ = 20
samples: deque[dict] = deque(maxlen=72_000)  # Una hora a 20 muestras/s.
state = {"connected": False, "port": None, "error": "Buscando la placa…", "started": time.time(), "tare_ma": 0.0, "charge_mah": 0.0, "energy_mwh": 0.0, "last_sample": None}
lock = threading.Lock()
stopping = threading.Event()


def find_port() -> str | None:
    """Encuentra el CDC STM32 0483:5740 sin asumir ttyACM0."""
    for port in sorted(glob.glob("/dev/ttyACM*")):
        name = os.path.basename(port)
        device = os.path.realpath(f"/sys/class/tty/{name}/device")
        path = device
        for _ in range(8):
            try:
                with open(os.path.join(path, "idVendor"), encoding="ascii") as f:
                    vid = f.read().strip().lower()
                with open(os.path.join(path, "idProduct"), encoding="ascii") as f:
                    pid = f.read().strip().lower()
                if vid == USB_VID and pid == USB_PID:
                    return port
            except OSError:
                pass
            parent = os.path.dirname(path)
            if parent == path:
                break
            path = parent
    return None


def read_register(device: serial.Serial, register: int) -> int:
    device.write(bytes((2, 0x10, 0x80, register)))
    device.flush()
    response = device.read(6)
    expected = bytes((4, 0x10, 0x80, register))
    if len(response) != 6 or response[:4] != expected:
        raise OSError(f"Respuesta incorrecta: {response.hex(' ') or 'vacía'}")
    return int.from_bytes(response[4:6], "little")


def sampler() -> None:
    sequence = 0
    while not stopping.is_set():
        port = find_port()
        if not port:
            with lock:
                state.update(connected=False, port=None, error="Conecta la placa STM32 por USB")
            stopping.wait(1)
            continue
        try:
            with serial.Serial(
                port, 115200, timeout=0.35, write_timeout=0.35,
                dsrdtr=False, rtscts=False, xonxoff=False,
            ) as device:
                device.dtr = True
                device.rts = False
                device.reset_input_buffer()
                with lock:
                    state.update(connected=True, port=port, error=None)
                deadline = time.monotonic()
                while not stopping.is_set():
                    bus_raw = read_register(device, 0x02)
                    shunt_raw = read_register(device, 0x01)
                    signed = shunt_raw - 0x10000 if shunt_raw & 0x8000 else shunt_raw
                    sequence += 1
                    item = {
                        "id": sequence,
                        "t": round(time.time() * 1000),
                        "v": round(bus_raw * 0.00125, 6),
                        "ma": round(signed * CURRENT_MA_PER_LSB - state["tare_ma"], 6),
                        "raw": signed,
                    }
                    with lock:
                        previous = state["last_sample"]
                        if previous:
                            hours = max(0.0, min((item["t"] - previous["t"]) / 3_600_000, 1 / 3600))
                            avg_ma = (previous["ma"] + item["ma"]) / 2
                            avg_v = (previous["v"] + item["v"]) / 2
                            state["charge_mah"] += avg_ma * hours
                            state["energy_mwh"] += avg_ma * avg_v * hours
                        state["last_sample"] = item
                        samples.append(item)
                        state.update(connected=True, port=port, error=None)
                    deadline += 1 / SAMPLE_HZ
                    delay = deadline - time.monotonic()
                    if delay > 0:
                        stopping.wait(delay)
                    else:
                        deadline = time.monotonic()
        except (OSError, serial.SerialException) as exc:
            with lock:
                state.update(connected=False, port=port, error=str(exc))
            stopping.wait(0.75)


HTML = r'''<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>INA226 · Banco de medida</title>
<style>
:root{--ink:#17201d;--muted:#69736e;--paper:#f0f1eb;--panel:#fafbf6;--line:#cbd0c8;--green:#006b4f;--lime:#bbd447;--red:#b64032}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.35 ui-monospace,"Cascadia Code","DejaVu Sans Mono",monospace}
header{display:flex;justify-content:space-between;align-items:end;padding:28px 34px 20px;border-bottom:1px solid var(--ink)}
h1{font:700 clamp(25px,4vw,48px)/.95 system-ui,sans-serif;letter-spacing:-.055em;margin:0}h1 small{display:block;color:var(--green);font:11px/1.7 ui-monospace,monospace;letter-spacing:.18em;text-transform:uppercase}
.status{display:flex;gap:9px;align-items:center;font-size:12px}.dot{width:9px;height:9px;border-radius:50%;background:var(--red)}.online .dot{background:var(--lime);box-shadow:0 0 0 4px #bbd44735}
main{max-width:1500px;margin:auto;padding:22px 34px 40px}.readouts{display:grid;grid-template-columns:1.4fr 1fr 1fr 1fr;border:1px solid var(--ink);background:var(--panel)}
.readout{padding:18px 20px;border-right:1px solid var(--line);min-width:0}.readout:last-child{border:0}.label{color:var(--muted);font-size:10px;letter-spacing:.14em;text-transform:uppercase}.value{margin-top:7px;font:650 clamp(25px,4.4vw,64px)/1 system-ui,sans-serif;letter-spacing:-.07em;white-space:nowrap}.value span{font:500 14px ui-monospace,monospace;letter-spacing:0;color:var(--muted)}
.chart-wrap{height:430px;margin-top:18px;border:1px solid var(--ink);background:var(--panel);position:relative}canvas{width:100%;height:100%;display:block}.chart-label{position:absolute;top:13px;left:16px;font-size:10px;letter-spacing:.14em;color:var(--green);text-transform:uppercase}
.metrics{display:grid;grid-template-columns:repeat(5,1fr);margin-top:16px;border:1px solid var(--ink);background:var(--panel)}.metric{padding:13px 15px;border-right:1px solid var(--line)}.metric:last-child{border:0}.metric b{display:block;margin-top:4px;font:650 20px system-ui,sans-serif}.controls{display:flex;flex-wrap:wrap;gap:12px;align-items:end;margin-top:16px}.control{display:grid;gap:6px}.control label{font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:.1em}select,input,button{height:38px;border:1px solid var(--ink);background:var(--panel);color:var(--ink);font:inherit;padding:0 13px}input{width:125px}button{cursor:pointer}button:hover{background:var(--ink);color:var(--panel)}button.active{background:var(--lime)}.spacer{flex:1}.note{margin-top:14px;color:var(--muted);font-size:11px}.error{color:var(--red)}
@media(max-width:850px){header,main{padding-left:16px;padding-right:16px}.metrics{grid-template-columns:1fr 1fr}.metric{border-bottom:1px solid var(--line)}.readouts{grid-template-columns:1fr 1fr}.readout:nth-child(2){border-right:0}.readout:nth-child(-n+2){border-bottom:1px solid var(--line)}.chart-wrap{height:350px}.value{font-size:34px}}
</style>
</head>
<body>
<header><h1><small>Banco de medida / STM32</small>INA226 Monitor</h1><div id="status" class="status"><i class="dot"></i><span>Buscando…</span></div></header>
<main>
<section class="readouts">
 <div class="readout"><div class="label">Corriente · media móvil</div><div class="value" id="current">— <span>mA</span></div></div>
 <div class="readout"><div class="label">Tensión</div><div class="value" id="voltage">— <span>V</span></div></div>
 <div class="readout"><div class="label">Mínimo · ventana</div><div class="value" id="minimum">— <span>mA</span></div></div>
 <div class="readout"><div class="label">Máximo · ventana</div><div class="value" id="maximum">— <span>mA</span></div></div>
</section>
<section class="chart-wrap"><div class="chart-label">Corriente / mA · Arrastra para seleccionar un intervalo</div><canvas id="chart"></canvas></section>
<section class="metrics">
 <div class="metric"><div class="label">Acumulado sesión</div><b id="totalMah">0 mAh</b></div>
 <div class="metric"><div class="label">Energía sesión</div><b id="totalMwh">0 mWh</b></div>
 <div class="metric"><div class="label">Intervalo</div><b id="selTime">—</b></div>
 <div class="metric"><div class="label">Media intervalo</div><b id="selAvg">— mA</b></div>
 <div class="metric"><div class="label">Carga intervalo</div><b id="selMah">— mAh</b></div>
</section>
<section class="controls">
 <div class="control"><label for="average">Promedio</label><select id="average"><option>1</option><option>4</option><option selected>16</option><option>32</option><option>64</option><option>128</option><option>256</option></select></div>
 <div class="control"><label for="zeroMin">Zona cero desde · mA</label><input id="zeroMin" type="number" step="0.001" value="-0.025"></div>
 <div class="control"><label for="zeroMax">Zona cero hasta · mA</label><input id="zeroMax" type="number" step="0.001" value="0.025"></div>
 <div class="control"><label for="window">Ventana gráfica</label><select id="window"><option value="10">10 segundos</option><option value="30" selected>30 segundos</option><option value="60">1 minuto</option><option value="300">5 minutos</option></select></div>
 <button id="pause">Pausar</button><button id="tare">Tarar cero</button><button id="clear">Limpiar</button><span class="spacer"></span><button id="csv">Descargar CSV</button>
</section>
<div class="note">20 muestras/s · Coeficiente: 0,02275 mA/LSB · Zona cero aplicada después del promedio · Los ajustes visuales no alteran el firmware.</div>
</main>
<script>
const data=[], $=id=>document.getElementById(id); let last=0, paused=false, scaleMax=null, selection=null, dragStart=null, chartView=[], chartPad=null;
const cv=$('chart'),cx=cv.getContext('2d');
function averaged(src,n){let out=[],sum=0,q=[],zeroMin=+$('zeroMin').value,zeroMax=+$('zeroMax').value;if(!Number.isFinite(zeroMin))zeroMin=-.025;if(!Number.isFinite(zeroMax))zeroMax=.025;if(zeroMin>zeroMax)[zeroMin,zeroMax]=[zeroMax,zeroMin];for(const p of src){q.push(p.ma);sum+=p.ma;if(q.length>n)sum-=q.shift();let value=sum/q.length;out.push({...p,a:value>=zeroMin&&value<=zeroMax?0:value})}return out}
function fmt(x,d=3){return Number.isFinite(x)?x.toFixed(d):'—'}
async function update(){try{const r=await fetch('/api/samples?after='+last),j=await r.json();const s=$('status');s.className='status '+(j.state.connected?'online':'');s.querySelector('span').textContent=j.state.connected?(j.state.port+' · conectado'):(j.state.error||'Desconectado');$('totalMah').textContent=fmt(j.state.charge_mah,6)+' mAh';$('totalMwh').textContent=fmt(j.state.energy_mwh,6)+' mWh';if(!paused&&j.samples.length){data.push(...j.samples);last=j.samples[j.samples.length-1].id;const cutoff=Date.now()-310000;while(data.length&&data[0].t<cutoff)data.shift();render()}}catch(e){$('status').querySelector('span').textContent='Error: '+e.message}setTimeout(update,250)}
function render(){const seconds=+$('window').value,n=+$('average').value,cut=Date.now()-seconds*1000,view=averaged(data.filter(p=>p.t>=cut),n);if(!view.length)return;chartView=view;const now=view[view.length-1];$('current').innerHTML=fmt(now.a)+' <span>mA</span>';$('voltage').innerHTML=fmt(now.v,4)+' <span>V</span>';let vals=view.map(p=>p.a);$('minimum').innerHTML=fmt(Math.min(...vals))+' <span>mA</span>';$('maximum').innerHTML=fmt(Math.max(...vals))+' <span>mA</span>';draw(view,seconds);selectionStats()}
function timeLabel(value,seconds){if(value===0)return'ahora';if(seconds>=60){let m=Math.abs(value)/60;return'−'+(Number.isInteger(m)?m:m.toFixed(1))+' min'}return'−'+Math.abs(value).toFixed(seconds<=10?1:0)+' s'}
function draw(a,seconds){const dpr=window.devicePixelRatio||1,w=Math.max(300,cv.clientWidth),h=Math.max(200,cv.clientHeight);cv.width=Math.round(w*dpr);cv.height=Math.round(h*dpr);cx.setTransform(dpr,0,0,dpr,0,0);cx.fillStyle='#fafbf6';cx.fillRect(0,0,w,h);const pad={l:62,r:18,t:42,b:38},pw=w-pad.l-pad.r,ph=h-pad.t-pad.b,vals=a.map(p=>p.a);let observedMax=Math.max(...vals);scaleMax=scaleMax===null?observedMax:Math.max(scaleMax,observedMax);let lo=Math.min(0,...vals),hi=scaleMax,gap=Math.max((hi-lo)*.08,.025);lo-=gap;hi+=gap;cx.font='11px monospace';cx.fillStyle='#69736e';cx.strokeStyle='#d9ddd5';cx.lineWidth=1;for(let i=0;i<5;i++){let y=pad.t+ph*i/4,v=hi-(hi-lo)*i/4;cx.beginPath();cx.moveTo(pad.l,y+.5);cx.lineTo(w-pad.r,y+.5);cx.stroke();cx.fillText(v.toFixed(3),8,y+4)}for(let i=0;i<=5;i++){let x=pad.l+pw*i/5,value=-seconds+seconds*i/5;cx.beginPath();cx.moveTo(x+.5,pad.t);cx.lineTo(x+.5,pad.t+ph);cx.stroke();let label=timeLabel(value,seconds),tw=cx.measureText(label).width;cx.fillText(label,Math.max(pad.l,Math.min(x-tw/2,w-pad.r-tw)),h-11)}cx.strokeStyle='#006b4f';cx.lineWidth=2.5;cx.lineJoin='round';cx.beginPath();for(let i=0;i<a.length;i++){let x=pad.l+(a.length===1?pw:pw*i/(a.length-1)),y=pad.t+(hi-a[i].a)/(hi-lo)*ph;if(i===0)cx.moveTo(x,y);else cx.lineTo(x,y)}cx.stroke();chartPad={pad,w,h,pw};if(selection){let x1=pad.l+selection[0]*pw,x2=pad.l+selection[1]*pw;cx.fillStyle='#bbd44755';cx.fillRect(x1,pad.t,x2-x1,ph);cx.strokeStyle='#006b4f';cx.lineWidth=1;cx.strokeRect(x1,pad.t,x2-x1,ph);cx.fillStyle='#006b4f';let l1=timeLabel(-seconds+selection[0]*seconds,seconds),l2=timeLabel(-seconds+selection[1]*seconds,seconds);cx.fillText(l1,Math.max(pad.l,x1-cx.measureText(l1).width/2),pad.t-10);cx.fillText(l2,Math.min(w-pad.r-cx.measureText(l2).width,x2-cx.measureText(l2).width/2),pad.t-10)}}
function selectionStats(){if(!selection||!chartView.length){$('selTime').textContent='—';$('selAvg').textContent='— mA';$('selMah').textContent='— mAh';return}let i1=Math.floor(selection[0]*(chartView.length-1)),i2=Math.ceil(selection[1]*(chartView.length-1)),s=chartView.slice(i1,i2+1);if(s.length<2)return;let hours=0,mah=0;for(let i=1;i<s.length;i++){let dh=(s[i].t-s[i-1].t)/3600000;hours+=dh;let ma=(s[i].a+s[i-1].a)/2;mah+=ma*dh}let avg=hours?mah/hours:0;$('selTime').textContent=(hours*3600).toFixed(2)+' s';$('selAvg').textContent=fmt(avg,4)+' mA';$('selMah').textContent=fmt(mah,7)+' mAh'}
function pointerRatio(e){const r=cv.getBoundingClientRect(),p=chartPad;if(!p)return 0;return Math.max(0,Math.min(1,(e.clientX-r.left-p.pad.l)/(p.pw)))}
cv.onpointerdown=e=>{dragStart=pointerRatio(e);selection=[dragStart,dragStart];cv.setPointerCapture(e.pointerId)};cv.onpointermove=e=>{if(dragStart===null)return;let x=pointerRatio(e);selection=[Math.min(dragStart,x),Math.max(dragStart,x)];draw(chartView,+$('window').value);selectionStats()};cv.onpointerup=e=>{dragStart=null;cv.releasePointerCapture(e.pointerId)};
$('average').onchange=render;$('zeroMin').oninput=render;$('zeroMax').oninput=render;$('window').onchange=()=>{selection=null;render()};$('pause').onclick=()=>{paused=!paused;$('pause').textContent=paused?'Continuar':'Pausar';$('pause').classList.toggle('active',paused)};$('tare').onclick=async()=>{const r=await fetch('/api/tare',{method:'POST'}),j=await r.json();data.length=0;last=0;scaleMax=null;$('tare').textContent='Tara: '+j.tare_ma.toFixed(5)+' mA';setTimeout(()=>$('tare').textContent='Tarar cero',2500)};$('clear').onclick=async()=>{await fetch('/api/reset',{method:'POST'});data.length=0;last=0;scaleMax=null;selection=null;cx.clearRect(0,0,cv.width,cv.height);selectionStats()};$('csv').onclick=()=>location.href='/api/export.csv';addEventListener('resize',render);update();
</script></body></html>'''


class Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/reset":
            with lock:
                samples.clear()
                state.update(charge_mah=0.0, energy_mwh=0.0, last_sample=None, started=time.time())
            self.send(200, "application/json", b'{"ok":true}')
            return
        if path != "/api/tare":
            self.send_error(404)
            return
        with lock:
            recent = list(samples)[-600:]
            if len(recent) < 600:
                body = json.dumps({"error": "Espera 30 segundos", "samples": len(recent)}).encode()
                self.send(409, "application/json", body)
                return
            old_tare = state["tare_ma"]
            # Reconstruye la corriente bruta para que las taras sucesivas no acumulen error.
            new_tare = sum(row["ma"] + old_tare for row in recent) / len(recent)
            state["tare_ma"] = new_tare
            samples.clear()
        body = json.dumps({"tare_ma": new_tare, "samples": len(recent)}).encode()
        self.send(200, "application/json", body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            self.send(200, "text/html; charset=utf-8", HTML.encode())
        elif parsed.path == "/api/samples":
            try:
                after = int(dict(part.split("=", 1) for part in parsed.query.split("&") if "=" in part).get("after", 0))
            except ValueError:
                after = 0
            with lock:
                rows = [x for x in samples if x["id"] > after][-2000:]
                payload = {"state": dict(state), "samples": rows}
            self.send(200, "application/json", json.dumps(payload, separators=(",", ":")).encode())
        elif parsed.path == "/api/export.csv":
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(("fecha_hora", "tension_V", "corriente_mA", "shunt_raw"))
            with lock:
                rows = list(samples)
            for row in rows:
                timestamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(row["t"] / 1000)) + f".{row['t'] % 1000:03d}"
                writer.writerow((timestamp, row["v"], row["ma"], row["raw"]))
            self.send(200, "text/csv; charset=utf-8", output.getvalue().encode(), {"Content-Disposition": "attachment; filename=ina226_medidas.csv"})
        else:
            self.send_error(404)

    def send(self, status: int, content_type: str, body: bytes, headers: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, _format: str, *_args) -> None:
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description="Monitor web local para INA226")
    parser.add_argument("--port", type=int, default=8765, help="Puerto web (8765)")
    parser.add_argument("--no-browser", action="store_true", help="No abrir el navegador")
    args = parser.parse_args()
    threading.Thread(target=sampler, daemon=True).start()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{args.port}"
    print(f"INA226 Monitor: {url}  (Ctrl+C para salir)")
    if not args.no_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stopping.set()
        server.shutdown()


if __name__ == "__main__":
    main()
