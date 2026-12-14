"""Motor de audio: música por CLIMA de escena + efectos de sonido.

No es una pista de fondo genérica: cada sección del video declara qué está
pasando (misterio, tensión, revelación, dato, alerta, cierre) y el motor
sintetiza la música que corresponde — escala, densidad rítmica, timbre y
brillo cambian con la narración, y los golpes caen en las transiciones.

Todo se sintetiza con numpy: cero samples de terceros, cero problemas de
derechos, y se puede monetizar sin riesgo.

Uso directo:
    python produccion/musica.py --dur 34 --bpm 120 --secciones 4.6,13.4,20.9 \
        --climas misterio,tension,revelacion,cierre --salida musica.wav
"""

import argparse
import wave

import numpy as np

SR = 44100

# ---------------------------------------------------------------- climas
# Cada clima define el color emocional de una sección:
#   acorde    - frecuencias base (Hz)
#   densidad  - cuánta percusión (0 = nada, 1 = beat completo)
#   brillo    - cuánto armónico agudo tiene el pad (0-1)
#   arpegio   - si entra el arpegio melódico
#   sub       - pulso grave continuo (tensión/misterio)
#   volumen   - ganancia relativa de la sección
CLIMAS = {
    # intriga: casi sin batería, sub grave y un pad oscuro. Deja respirar la voz
    "misterio": dict(acorde=[220.00, 261.63, 329.63], densidad=0.25,
                     brillo=0.15, arpegio=False, sub=True, volumen=0.85),
    # el problema: bombo firme, bajo insistente, sin adornos
    "tension": dict(acorde=[174.61, 207.65, 261.63], densidad=1.0,
                    brillo=0.25, arpegio=False, sub=True, volumen=1.0),
    # la solución: se abre, entra el arpegio y sube el brillo
    "revelacion": dict(acorde=[130.81, 164.81, 196.00], densidad=0.9,
                       brillo=0.85, arpegio=True, sub=False, volumen=1.0),
    # cifras y pruebas: percusivo y seco, tipo contador
    "dato": dict(acorde=[196.00, 246.94, 293.66], densidad=0.75,
                 brillo=0.55, arpegio=True, sub=False, volumen=0.95),
    # el "pero ojo": disonante, lento, incómodo a propósito
    "alerta": dict(acorde=[233.08, 277.18, 329.63], densidad=0.4,
                   brillo=0.2, arpegio=False, sub=True, volumen=0.9),
    # cierre: resolución cálida que se apaga
    "cierre": dict(acorde=[220.00, 261.63, 329.63], densidad=0.5,
                   brillo=0.6, arpegio=True, sub=False, volumen=0.8),
}

# Arco narrativo por defecto según cuántas secciones tenga el video.
# Si la línea de tiempo no declara climas, se usa el que corresponda.
ARCOS = {
    1: ["revelacion"],
    2: ["misterio", "revelacion"],
    3: ["misterio", "tension", "cierre"],
    4: ["misterio", "tension", "revelacion", "cierre"],
    5: ["misterio", "tension", "revelacion", "dato", "cierre"],
    6: ["misterio", "tension", "revelacion", "dato", "alerta", "cierre"],
}


def _n(segundos):
    return int(SR * segundos)


# ---------------------------------------------------------------- primitivas
def bombo(vol=0.9):
    """Bombo que termina en 62 Hz, no en 46: por debajo de ~60 Hz el altavoz
    del celular no da nota y solo aporta retumbe."""
    dur = 0.30
    t = np.linspace(0, dur, _n(dur), False)
    frec = 150 * np.exp(-t * 22) + 62
    fase = 2 * np.pi * np.cumsum(frec) / SR
    return np.sin(fase) * np.exp(-t * 16) * vol


def platillo(dur=0.05, vol=0.16):
    """Hi-hat metálico estilo 808: seis cuadradas inarmónicas, no ruido blanco.

    Antes era ruido blanco diferenciado. Suena bien aislado, pero repetido en
    cada tiempo del compás llena todo el espectro de siseo: la planitud del
    fondo musical se iba a 0.30 y el auditor lo marcaba como "aire en las
    transiciones" (el oído lo lee como respiración de fondo).

    El truco es el mismo de las cajas de ritmo reales: el timbre metálico no
    viene del ruido sino de varias ondas cuadradas con frecuencias que NO son
    múltiplos entre sí. Suena igual de metálico, y la planitud del fondo baja
    de 0.30 a 0.09.
    """
    n = _n(dur)
    t = np.linspace(0, dur, n, False)
    frecs = (263, 400, 421, 474, 587, 845)          # inarmónicas a propósito
    mezcla = sum(np.sign(np.sin(2 * np.pi * f * 6.0 * t)) for f in frecs)
    env = np.exp(-t * 120)
    return mezcla / len(frecs) * env * vol


def crash(dur=0.9, vol=0.28):
    """Platillo de transición: ataque inmediato y caída rápida.

    La caída corta es lo que evita que se confunda con aire/respiración: un
    ruido que se apaga lento se percibe como alguien soplando.
    """
    ruido = np.random.rand(_n(dur)) * 2 - 1
    ruido = np.diff(ruido, prepend=0.0)
    env = np.exp(-np.linspace(0, dur, len(ruido)) * 7.0)
    return ruido * env * vol


def riser(dur=1.1, vol=0.20, aire_nivel=0.22, corte=0.02):
    """Subida TONAL, no de ruido, con el aire FILTRADO paso-bajo.

    Un barrido de ruido que crece durante más de un segundo tiene exactamente
    el perfil de una inhalación: se oye como que alguien respira o va a
    estornudar. La subida la lleva un tono que sube de 180 a 900 Hz.

    Lo que NO es obvio: no basta con bajar el volumen del aire. El auditor mide
    planitud espectral (ruido blanco = 1, tono puro = 0) y el ruido blanco la
    dispara aunque esté bajito, porque ocupa TODOS los bines del espectro. Con
    aire blanco al 15 % este riser medía 0.39 de planitud.

    La solución no es menos aire sino aire OSCURO: un polo a 0.02 lo concentra
    en los graves y lo saca de la zona donde el oído lee "respiración". Con eso
    se puede subir el aire de 0.15 a 0.22 — más textura — y la planitud baja a
    ~0.08. Se agrega el 3er armónico para que la subida tenga cuerpo musical.
    """
    n = _n(dur)
    t = np.linspace(0, dur, n, False)
    frec = 180 * (900 / 180) ** (t / dur)          # barrido exponencial
    fase = 2 * np.pi * np.cumsum(frec) / SR
    tono = np.sin(fase) + 0.30 * np.sin(2 * fase) + 0.15 * np.sin(3 * fase)
    ruido = np.random.rand(n) * 2 - 1
    aire = np.zeros(n)
    estado = 0.0
    for i in range(n):                      # un polo: le quita todo el brillo
        estado += corte * (ruido[i] - estado)
        aire[i] = estado
    aire *= aire_nivel / (np.std(aire) + 1e-9) * 0.35
    env = np.linspace(0, 1, n) ** 2.0
    return (tono + aire) * env * vol


def pluck(freq, dur=0.16, vol=0.2):
    t = np.linspace(0, dur, _n(dur), False)
    onda = np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(4 * np.pi * freq * t)
    return onda * np.exp(-t * 26) * vol


# ---------------------------------------------------------------- efectos
def sfx_whoosh(dur=0.32, vol=0.16):
    """Barrido corto y OSCURO para entradas y salidas.

    Corto y filtrado a propósito: un barrido de ruido largo y brillante suena
    a exhalación. Por encima de ~0.4 s y con brillo alto, el oído lo interpreta
    como respiración humana, no como transición.
    """
    n = _n(dur)
    ruido = np.random.rand(n) * 2 - 1
    # el filtro se abre poco (0.18): mantiene el barrido grave y sordo
    corte = np.concatenate([np.linspace(0.02, 0.18, n // 2),
                            np.linspace(0.18, 0.02, n - n // 2)])
    salida = np.zeros(n)
    estado = 0.0
    for i in range(n):
        estado += corte[i] * (ruido[i] - estado)
        salida[i] = estado
    env = np.sin(np.linspace(0, np.pi, n)) ** 2.2
    return salida * env * vol * 6


def sfx_pop(freq=660, dur=0.10, vol=0.26):
    """Burbuja corta: aparición de un elemento pequeño."""
    t = np.linspace(0, dur, _n(dur), False)
    barrido = freq * np.exp(-t * 12) + 180
    fase = 2 * np.pi * np.cumsum(barrido) / SR
    return np.sin(fase) * np.exp(-t * 34) * vol


def sfx_ding(freq=1180, dur=0.7, vol=0.22):
    """Campana clara: una palomita, un acierto, un dato que cierra."""
    t = np.linspace(0, dur, _n(dur), False)
    onda = (np.sin(2 * np.pi * freq * t)
            + 0.5 * np.sin(2 * np.pi * freq * 2.01 * t)
            + 0.25 * np.sin(2 * np.pi * freq * 3.03 * t))
    return onda * np.exp(-t * 6.5) * vol


def sfx_impacto(dur=1.0, vol=0.45):
    """Golpe grave con cola: revelaciones y titulares."""
    t = np.linspace(0, dur, _n(dur), False)
    frec = 120 * np.exp(-t * 9) + 38
    fase = 2 * np.pi * np.cumsum(frec) / SR
    cuerpo = np.sin(fase) * np.exp(-t * 5)
    aire = np.diff(np.random.rand(_n(dur)) * 2 - 1, prepend=0.0)
    aire *= np.exp(-np.linspace(0, dur, _n(dur)) * 16) * 0.35
    return (cuerpo + aire) * vol


def sfx_tick(dur=0.05, vol=0.20):
    """Clic seco: conteo, números que suben, pasos de una lista."""
    t = np.linspace(0, dur, _n(dur), False)
    return np.sin(2 * np.pi * 2400 * t) * np.exp(-t * 160) * vol


def sfx_glitch(dur=0.28, vol=0.24):
    """Error/alerta: algo salió mal, un dato falso, una advertencia."""
    n = _n(dur)
    base = np.sign(np.sin(2 * np.pi * 180 * np.linspace(0, dur, n, False)))
    troceado = base * (np.random.rand(n) > 0.35)
    env = np.exp(-np.linspace(0, dur, n) * 9)
    return troceado * env * vol


def sfx_escritura(dur=0.5, vol=0.16):
    """Tecleo suave: texto que se escribe en pantalla."""
    n = _n(dur)
    salida = np.zeros(n)
    for k in range(int(dur * 22)):
        ini = int(k * n / (dur * 22))
        golpe = sfx_tick(dur=0.03, vol=1.0)
        fin = min(n, ini + len(golpe))
        salida[ini:fin] += golpe[: fin - ini] * (0.6 + 0.4 * np.random.rand())
    return salida * vol


EFECTOS = {
    "whoosh": sfx_whoosh,
    "pop": sfx_pop,
    "ding": sfx_ding,
    "impacto": sfx_impacto,
    "tick": sfx_tick,
    "glitch": sfx_glitch,
    "escritura": sfx_escritura,
}

# Qué efecto marca la ENTRADA de cada clima (se coloca en su frontera)
EFECTO_DE_CLIMA = {
    "misterio": "whoosh",
    "tension": "glitch",
    "revelacion": "impacto",
    "dato": "ding",
    "alerta": "glitch",
    "cierre": "whoosh",
}


# ---------------------------------------------------------------- montaje
def poner(pista, audio, t):
    """Suma `audio` sobre `pista` empezando en el segundo t (recorte seguro)."""
    inicio = _n(t)
    if inicio >= len(pista):
        return
    if inicio < 0:
        audio = audio[-inicio:]
        inicio = 0
    fin = min(len(pista), inicio + len(audio))
    if fin > inicio:
        pista[inicio:fin] += audio[: fin - inicio]


def climas_por_defecto(n_secciones):
    """Arco narrativo automático cuando la línea de tiempo no lo declara."""
    if n_secciones in ARCOS:
        return list(ARCOS[n_secciones])
    base = ARCOS[6]
    if n_secciones < 6:
        return base[:n_secciones]
    # más de 6: se estira repitiendo el cuerpo antes del cierre
    medio = ["tension", "revelacion", "dato"]
    extra = [medio[i % 3] for i in range(n_secciones - 3)]
    return ["misterio"] + extra + ["cierre"]


def componer(duracion, bpm, secciones, climas=None, sfx=None):
    """Sintetiza la pista completa.

    duracion  - segundos totales del video
    bpm       - pulso base
    secciones - fronteras en segundos (donde cambia la narración)
    climas    - nombre de clima por sección (len = len(secciones) + 1).
                Si es None se infiere el arco narrativo estándar.
    sfx       - lista de {"t": segundos, "tipo": nombre} adicionales
    """
    np.random.seed(7)  # reproducible: mismo video, misma música
    beat = 60.0 / bpm
    pista = np.zeros(_n(duracion + 0.5))

    fronteras = [0.0] + [s for s in secciones if 0 < s < duracion] + [duracion]
    n_sec = len(fronteras) - 1
    if not climas:
        climas = climas_por_defecto(n_sec)
    climas = (list(climas) + [climas[-1]] * n_sec)[:n_sec]

    for i in range(n_sec):
        ini, fin = fronteras[i], fronteras[i + 1]
        c = CLIMAS.get(climas[i], CLIMAS["revelacion"])
        acorde = c["acorde"]
        n = _n(fin - ini)
        if n <= 0:
            continue
        t = np.linspace(0, fin - ini, n, False)

        # --- pad: el colchón armónico del clima
        pad = sum(np.sin(2 * np.pi * (f / 2) * t) for f in acorde) / 3
        if c["brillo"] > 0:
            agudo = sum(np.sin(2 * np.pi * f * 2 * t) for f in acorde) / 3
            pad = pad + agudo * c["brillo"] * 0.35
        env_pad = np.minimum(1, t * 4) * np.minimum(1, (fin - ini - t) * 2 + 0.15)
        poner(pista, pad * env_pad * 0.16 * c["volumen"], ini)

        # --- pulso grave (misterio / tensión / alerta)
        # A 30-55 Hz un altavoz de celular no reproduce nota: vibra. Por eso el
        # grave vive en acorde[0]/2 (65-110 Hz), que sí suena, y late en vez de
        # sostenerse — un zumbido continuo se vuelve incómodo a los 10 s.
        if c["sub"]:
            sub = np.sin(2 * np.pi * (acorde[0] / 2) * t)
            pulso = 0.30 + 0.35 * (0.5 + 0.5 * np.sin(2 * np.pi * t / (beat * 2)))
            poner(pista, sub * pulso * 0.10 * c["volumen"], ini)

        # --- bajo con respiración tipo sidechain
        # Onda suave (senoidal + un toque de segundo armónico), NO cuadrada: la
        # cuadrada mete armónicos impares hasta arriba y suena a zumbador.
        raiz = acorde[0] / 2
        fase_beat = (t + ini % beat) % beat / beat
        respira = np.clip(fase_beat * 3.2, 0.15, 1.0)
        bajo = (np.sin(2 * np.pi * raiz * t)
                + 0.22 * np.sin(4 * np.pi * raiz * t))
        poner(pista, bajo * respira * 0.16 * c["densidad"] * c["volumen"], ini)

        # --- percusión según densidad del clima
        if c["densidad"] > 0.05:
            tt = ini
            while tt < fin - 0.3:
                poner(pista, bombo(vol=0.9 * c["densidad"]), tt)
                if c["densidad"] > 0.5:
                    poner(pista, platillo(vol=0.16 * c["densidad"]), tt + beat / 2)
                tt += beat

        # --- arpegio: sensación de avance, solo donde el clima lo pide
        if c["arpegio"]:
            paso = beat / 2
            k, tt = 0, ini
            while tt < fin - 0.1:
                nota = acorde[k % 3] * (2 if k % 4 == 3 else 1)
                poner(pista, pluck(nota, vol=0.2 * c["volumen"]), tt)
                k += 1
                tt += paso

    # --- transiciones: riser que muere en el efecto propio del clima entrante
    for i, s in enumerate(fronteras[1:-1], start=1):
        poner(pista, riser(), s - 1.1)
        entrante = climas[i] if i < len(climas) else "revelacion"
        efecto = EFECTOS[EFECTO_DE_CLIMA.get(entrante, "impacto")]
        poner(pista, efecto(), s)
        poner(pista, crash(vol=0.22), s)

    poner(pista, sfx_impacto(vol=0.5), 0.0)  # golpe de apertura

    # --- efectos declarados en la línea de tiempo
    for e in (sfx or []):
        generador = EFECTOS.get(e.get("tipo", ""))
        if generador:
            poner(pista, generador(), float(e["t"]))

    # --- fundido final
    n_fade = _n(1.6)
    pista[_n(duracion) - n_fade:_n(duracion)] *= np.linspace(1, 0, n_fade)
    pista[_n(duracion):] = 0

    pista = pista / (np.max(np.abs(pista)) + 1e-9) * 0.85
    return pista[:_n(duracion)]


def guardar(pista, salida):
    estereo = np.empty(len(pista) * 2)
    estereo[0::2] = pista
    estereo[1::2] = np.roll(pista, 25)  # micro-desfase: sensación estéreo
    datos = (np.clip(estereo, -1, 1) * 32767).astype(np.int16)
    with wave.open(salida, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(datos.tobytes())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dur", type=float, required=True)
    parser.add_argument("--bpm", type=float, default=122)
    parser.add_argument("--secciones", required=True)
    parser.add_argument("--climas", default="")
    parser.add_argument("--salida", required=True)
    args = parser.parse_args()

    secciones = [float(x) for x in args.secciones.split(",") if x.strip()]
    climas = [c.strip() for c in args.climas.split(",") if c.strip()] or None
    guardar(componer(args.dur, args.bpm, secciones, climas), args.salida)
    print(f"Música: {args.salida} ({args.dur:.1f} s, {args.bpm:.0f} BPM, "
          f"climas: {climas or climas_por_defecto(len(secciones) + 1)})")


if __name__ == "__main__":
    main()
